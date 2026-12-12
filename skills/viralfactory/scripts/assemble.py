#!/usr/bin/env python3
"""Join the final shots in order and lay the original audio back under them.

  assemble.py shots.json --clips-dir final-shots/ -o final.mp4 [--audio original-audio.wav]

For every shot in shots.json the script uses final-shots/<id>.mp4 (cut from a
window's output by conform.py split, or a held still) and, for shots with
"action": "keep", falls back to the original cut in --keep-dir (default shots/).
Each clip must have exactly the shot's frame count; the script stops if one does not.

Dissolves. A model usually answers a dissolve in the source with a hard cut, and
where a kept shot dissolves into a replaced one the source's own mix frames show
the original character. shots.json may therefore carry a list, proposed by
`audit.py transitions --write` and yours to edit:

  "transitions": [{"cut": 1736, "mix": [1733, 1743], "hold_from": 1732}]

"cut" is the first frame of the incoming shot and "mix" the first and last frame
that are a mix of the two, both in source frames. Every frame of the mix is rebuilt
as a cross-fade from the outgoing shot to the incoming one. A replaced shot plays up
to the cut and is held beyond it. A kept shot is held at its last frame before the
mix (the first frame after it, when it is the incoming shot), because its frames
inside the mix show the other shot's original. "hold_from" (outgoing shot) and
"hold_to" (incoming) set that frame by hand when the original already shows in it.
An entry with "skip": "why" is left alone. Dissolves between two kept shots are
never touched: the source frames are already right.

Writes <out>.assembly.json next to the video: which clip every shot came from and
which frames were rebuilt.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

from _media import THREADS, ffmpeg, fps_str, need, probe

ENCODE = ["-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p", *THREADS,
          "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart"]


def plan_transitions(data: dict) -> tuple[dict[int, tuple], list[dict]]:
    """For each frame a transition changes: ("J", i) one frame of the joined result, ("S", i) one
    frame of the source cut, or ("mix", a, b, alpha). Indices count from the start of the range."""
    r0 = data["range"][0]
    by_start = {s["start"]: s for s in data["shots"]}
    by_end = {s["end"]: s for s in data["shots"]}
    kept = lambda s: s.get("action", "replace") == "keep"
    recipe: dict[int, tuple] = {}
    applied = []
    for t in data.get("transitions") or []:
        if t.get("skip"):
            continue
        c = t.get("cut")
        a, b = by_end.get(c), by_start.get(c)
        if not a or not b:
            sys.exit(f"error: transitions: no shot boundary at frame {c}")
        if kept(a) and kept(b):
            continue
        try:
            m0, m1 = (int(x) for x in t["mix"])
        except (KeyError, TypeError, ValueError):
            sys.exit(f"error: transitions: the entry at cut {c} needs \"mix\": [first frame, last frame]")
        m0, m1 = max(m0, a["start"] + 1), min(m1, b["end"] - 2)
        if m1 < m0:
            continue
        hold_a = int(t["hold_from"]) if t.get("hold_from") is not None else (m0 - 1 if kept(a) else c - 1)
        hold_b = int(t["hold_to"]) if t.get("hold_to") is not None else (m1 + 1 if kept(b) else c)
        last_a = m0 if kept(a) else c            # a kept shot may be held anywhere before the mix,
        first_b = m1 + 1 if kept(b) else c       # a replaced one only inside its own frames
        if not a["start"] <= hold_a < last_a:
            sys.exit(f"error: transitions: hold_from {hold_a} at cut {c} must be in {a['start']}-{last_a - 1} ({a['id']}, before the mix)")
        if not first_b <= hold_b < b["end"]:
            sys.exit(f"error: transitions: hold_to {hold_b} at cut {c} must be in {first_b}-{b['end'] - 1} ({b['id']}, after the mix)")
        # A kept shot comes from the source cut, also past its own boundary; a replaced one from the result.
        a_at = lambda f: ("S" if kept(a) else "J", min(f, hold_a) - r0)
        b_at = lambda f: ("S" if kept(b) else "J", max(f, hold_b) - r0)
        for f in range(m0, m1 + 1):
            recipe[f - r0] = ("mix", a_at(f), b_at(f), (f - m0 + 1) / (m1 - m0 + 2))
        for f in range(m1 + 1, c):          # the mix ended before the boundary: these already show the incoming shot
            recipe[f - r0] = b_at(f)
        for f in range(c, m0):              # the mix starts after the boundary: these still show the outgoing shot
            recipe[f - r0] = a_at(f)
        applied.append({"cut": c, "from": a["id"], "to": b["id"], "mix": [m0, m1],
                        "outgoing": "source held at %d" % hold_a if kept(a) else "result",
                        "incoming": "source held at %d" % hold_b if kept(b) else "result",
                        "frames_rebuilt": m1 - m0 + 1})
    return recipe, applied


class Frames:
    """Raw frames of an ffmpeg pipe, read in order and kept only as long as a recipe may look back."""

    def __init__(self, cmd: list[str], size: int, what: str):
        self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE)
        self.size, self.what, self.next, self.floor, self.buf = size, what, 0, 0, {}

    def get(self, i: int) -> bytes:
        while self.next <= i:
            raw = self.proc.stdout.read(self.size)
            if len(raw) != self.size:
                sys.exit(f"error: {self.what} ended at frame {self.next}, frame {i} was needed")
            if self.next >= self.floor:
                self.buf[self.next] = raw
            self.next += 1
        return self.buf[i]

    def forget(self, below: int) -> None:
        self.floor = max(self.floor, below)
        for k in [k for k in self.buf if k < self.floor]:
            del self.buf[k]

    def close(self) -> None:
        if self.proc.poll() is None:      # frames past the last one needed are not decoded
            self.proc.kill()
        self.proc.stdout.close()
        self.proc.wait()


def joined(clips: list[Path], size: tuple[int, int], fps: str) -> list[str]:
    """ffmpeg arguments that decode the clips back to back as raw yuv420p frames on stdout."""
    inputs, chains = [], []
    for i, c in enumerate(clips):
        inputs += ["-i", str(c)]
        chains.append(f"[{i}:v]scale={size[0]}:{size[1]}:flags=lanczos,setsar=1,fps={fps}[v{i}]")
    concat = "".join(f"[v{i}]" for i in range(len(clips))) + f"concat=n={len(clips)}:v=1:a=0[v]"
    return [need("ffmpeg"), "-nostdin", "-v", "error", *inputs, "-filter_complex", ";".join(chains + [concat]),
            "-map", "[v]", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("shots")
    p.add_argument("--clips-dir", default="final-shots")
    p.add_argument("--keep-dir", default="shots")
    p.add_argument("--audio", default="", help="audio for the whole range (default: cut it from the source)")
    p.add_argument("-o", "--out", required=True)
    args = p.parse_args()

    data = json.loads(Path(args.shots).read_text(encoding="utf-8"))
    fps = Fraction(data["fps"])
    clips, originals, used, size, total = [], [], [], None, 0
    for s in data["shots"]:
        clip = Path(args.clips_dir) / f"{s['id']}.mp4"
        from_source = not clip.exists() and s.get("action") == "keep"
        if from_source:
            clip = Path(args.keep_dir) / f"{s['id']}.mp4"
        if not clip.exists():
            sys.exit(f"error: missing clip for {s['id']} ({clip})")
        info = probe(clip, count_frames=True)
        if info["frames"] != s["frames"]:
            sys.exit(f"error: {clip} has {info['frames']} frames, shot needs {s['frames']} (run conform.py split or fit)")
        size = size or (info["width"], info["height"])
        clips.append(clip)
        originals.append(Path(args.keep_dir) / f"{s['id']}.mp4")
        used.append({"id": s["id"], "action": s.get("action", "replace"), "clip": str(clip), "frames": s["frames"],
                     "from": "source" if from_source else "result"})
        total += s["frames"]

    recipe, applied = plan_transitions(data)
    a0, _ = data["range"]
    source = str(Path(args.shots).absolute().parent / data["source"])
    audio = ["-i", args.audio] if args.audio else ["-ss", f"{float(a0 / fps):.6f}", "-i", source]
    length = ["-frames:v", str(total), "-t", f"{float(total / fps):.6f}"]

    if not recipe:
        inputs, chains = [], []
        for i, c in enumerate(clips):
            inputs += ["-i", str(c)]
            chains.append(f"[{i}:v]scale={size[0]}:{size[1]}:flags=lanczos,setsar=1,fps={data['fps']}[v{i}]")
        concat = "".join(f"[v{i}]" for i in range(len(clips))) + f"concat=n={len(clips)}:v=1:a=0[v]"
        ffmpeg(*inputs, *audio, "-filter_complex", ";".join(chains + [concat]),
               "-map", "[v]", "-map", f"{len(clips)}:a:0?", *length, *ENCODE, args.out)
    else:
        try:
            import numpy as np
        except ImportError:
            sys.exit("error: rebuilding dissolves needs numpy (python3 -m pip install numpy)")
        if size[0] % 2 or size[1] % 2:
            sys.exit(f"error: the clips are {size[0]}x{size[1]}; both sides must be even to rebuild dissolves")
        need_source = any(x[0] == "S" for r in recipe.values() for x in (r[1:3] if r[0] == "mix" else [r]))
        missing = [str(o) for o in originals if not o.exists()] if need_source else []
        if missing:
            sys.exit(f"error: a kept shot's dissolve needs the source cut of every shot; missing {missing[0]} (shots.py split)")
        nbytes = size[0] * size[1] * 3 // 2
        res = Frames(joined(clips, size, data["fps"]), nbytes, "the joined result")
        src = Frames(joined(originals, size, data["fps"]), nbytes, "the source cut") if need_source else None
        refs = lambda r: list(r[1:3]) if r[0] == "mix" else [r]
        back = max([i - x[1] for i, r in recipe.items() for x in refs(r)] + [0])
        enc = subprocess.Popen([need("ffmpeg"), "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "yuv420p",
                                "-s", f"{size[0]}x{size[1]}", "-r", fps_str(fps), "-i", "-", *audio,
                                "-map", "0:v", "-map", "1:a:0?", *length, *ENCODE, args.out], stdin=subprocess.PIPE)
        pick = lambda x: (src if x[0] == "S" else res).get(x[1])
        for i in range(total):
            res.forget(i - back)
            if src:
                src.forget(i - back)
            r = recipe.get(i)
            if r is None:
                frame = res.get(i)
            elif r[0] == "mix":
                a = np.frombuffer(pick(r[1]), np.uint8).astype(np.float32)
                b = np.frombuffer(pick(r[2]), np.uint8).astype(np.float32)
                frame = (a * (1 - r[3]) + b * r[3]).round().astype(np.uint8).tobytes()
            else:
                frame = pick(r)
            enc.stdin.write(frame)
        enc.stdin.close()
        if enc.wait():
            sys.exit("error: encoding failed")
        res.close()
        if src:
            src.close()

    got = probe(args.out, count_frames=True)
    short = got["has_audio"] and got["audio_duration"] < got["duration"] - 2 / float(fps)
    rebuilt = sum(1 for r in recipe.values() if r[0] == "mix")
    record = {"out": args.out, "frames": got["frames"], "shots": used, "transitions": applied,
              "counts": {"result": sum(u["frames"] for u in used if u["from"] == "result"),
                         "source": sum(u["frames"] for u in used if u["from"] == "source"),
                         "rebuilt_as_cross_fade": rebuilt, "moved_across_a_boundary": len(recipe) - rebuilt}}
    Path(str(Path(args.out).with_suffix("")) + ".assembly.json").write_text(
        json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{args.out}  {got['frames']}/{total} frames, {got['width']}x{got['height']}, "
          f"audio {got['audio_duration']:.3f}s of {got['duration']:.3f}s"
          + (f"; {len(applied)} dissolves rebuilt ({rebuilt} frames)" if applied else ""))
    if got["frames"] != total or short:
        if short:
            print("error: the audio track is shorter than the picture")
        sys.exit(1)


if __name__ == "__main__":
    main()
