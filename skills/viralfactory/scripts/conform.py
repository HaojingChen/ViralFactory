#!/usr/bin/env python3
"""Make generation inputs and outputs line up with the original shots, without retiming.

  conform.py join plan.json [--role motion|scene|source] [--window W ...]
        Build each window's carrier by joining its shots' files back to back:
        depth/<shot>.mp4 -> depth/<window>.mp4 (motion), masked/<shot>.mp4 ->
        masked/<window>.mp4 (scene), shots/<shot>.mp4 -> windows/<window>.mp4 (source).

  conform.py carrier IN -o OUT [--fps F] [--frames N | --seconds S] [--size WxH]
        The copy of a carrier that a request sends: frame rate changed by picking
        frames (no blending), last frame held up to the asked length, optional scale.
        `run.py prepare` calls this; the project's own files stay at the source rate.

  conform.py fit GENERATED --like SHOT.mp4 [--offset 0.0] [--no-crop] -o fitted.mp4
        Take the generated clip from --offset seconds, convert it to the shot's frame
        rate and size, and keep exactly the shot's frame count. If the model's size
        has another aspect (1920x1088 for a 16:9 source), the extra rows are cropped
        from the centre first. Never stretches time: that would change motion speed
        and break sync with the original audio.

  conform.py split GENERATED --window W [--plan plan.json] [--out-dir final-shots] [--search 0.5]
                   [--all] [--only SHOT ...] [--cut SHOT=FRAME ...]
        Cut one window's output back into its shots. The output is fitted to the
        window's length, then each source cut is looked for in the output within
        --search seconds. Every shot keeps its own frame numbers, so timing never
        shifts; where the output cuts a few frames early or late, the frames that
        show the neighbouring shot are replaced by holding this shot's nearest frame.
        Writes final-shots/<shot>.mp4 for the replaced shots (every shot with --all,
        only the named ones with --only, which is how one shot is taken from another
        attempt) and a record of what it did next to the output. It also reports jumps
        inside a shot that the source does not have. Look at every cut it reports;
        --cut sets where a shot begins in the output when the search chose wrongly.

  conform.py pad SHOT.mp4 [...] --seconds 5 --out-dir padded/     hold the last frame up to a length
  conform.py still IMAGE --like SHOT.mp4 -o final-shots/<shot>.mp4   hold one picture for a shot that never moves
  conform.py check A.mp4 B.mp4 [...]                               exit 1 unless all the files given have the same frame
                                                                   count, rate and size (a shot and its result, not a list of shots)
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from fractions import Fraction
from pathlib import Path

from _media import H264, THREADS, ffmpeg, fps_str, need, probe

FINE = ["-c:v", "libx264", "-preset", "slow", "-crf", "14", "-pix_fmt", "yuv420p", *THREADS, "-movflags", "+faststart"]
SOURCES = {"motion": ("depth", "depth"), "scene": ("masked", "masked"), "source": ("shots", "windows")}


def pad(args):
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for src in args.videos:
        info = probe(src)
        extra = max(0.0, args.seconds - info["duration"])
        target = out / Path(src).name
        ffmpeg("-i", src, "-an", "-vf", f"tpad=stop_mode=clone:stop_duration={extra:.6f}", *H264, str(target))
        got = probe(target, count_frames=True)
        print(f"{target}  {got['frames']} frames, {float(got['frames'] / got['fps']):.3f}s (padded {extra:.3f}s)")


def make_carrier(src: str, out: str, fps: float | None = None, frames: int | None = None,
                 seconds: float | None = None, size: str | None = None) -> dict:
    """Request copy of a carrier video. Returns the probe of what was written."""
    info = probe(src, count_frames=True)
    rate = Fraction(fps).limit_denominator(1001) if fps else info["fps"]
    vf = []
    if fps and abs(float(rate) - float(info["fps"])) > 1e-6:
        # eof_action=pass: without it the fps filter drops the last source frame when the rate goes down (168 at 30 -> 134 at 24)
        vf.append(f"fps={fps_str(rate)}:round=near:eof_action=pass")
    if size:
        w, h = (int(x) for x in size.lower().split("x"))
        vf.append(f"scale={w}:{h}:flags=lanczos,setsar=1")
    have = info["frames"] / info["fps"]
    want = frames if frames else (round(seconds * float(rate)) if seconds else None)
    if want:
        vf.append("tpad=stop_mode=clone:stop_duration=600")
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    cmd = ["-i", src, "-an"] + (["-vf", ",".join(vf)] if vf else []) + (["-frames:v", str(want)] if want else []) + FINE + [out]
    ffmpeg(*cmd)
    got = probe(out, count_frames=True)
    got["held_s"] = round(max(0.0, float(got["frames"] / got["fps"]) - float(have)), 3)
    return got


def carrier(args):
    got = make_carrier(args.video, args.out, args.fps, args.frames, args.seconds, args.size)
    print(f"{args.out}  {got['frames']} frames at {fps_str(got['fps'])} fps, {got['width']}x{got['height']}"
          + (f", last frame held {got['held_s']:.3f}s" if got["held_s"] else ""))


def join(args):
    plan_path = Path(args.plan).resolve()
    root = plan_path.parent
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    src_dir, out_dir = SOURCES[args.role]
    failed = 0
    for w in plan["windows"]:
        if args.window and w["id"] not in args.window:
            continue
        parts = [root / src_dir / f"{sid}.mp4" for sid in w["shots"]]
        missing = [str(p.relative_to(root)) for p in parts if not p.exists()]
        if missing:
            print(f"{w['id']}  MISSING {', '.join(missing)}")
            failed += 1
            continue
        target = root / out_dir / f"{w['id']}.mp4"
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as lst:
            for p in parts:
                lst.write(f"file '{p}'\n")
        ffmpeg("-f", "concat", "-safe", "0", "-i", lst.name, "-an", *FINE, str(target))
        Path(lst.name).unlink()
        want = sum(probe(p, count_frames=True)["frames"] for p in parts)
        got = probe(target, count_frames=True)["frames"]
        state = "ok" if got == want else "MISMATCH"
        failed += state != "ok"
        print(f"{target.relative_to(root)}  {got}/{want} frames from {len(parts)} shots  {state}")
    sys.exit(1 if failed else 0)


def fit_file(generated: str, like: dict, out: str, offset: float = 0.0, crop: bool = True) -> str:
    """Fit a generated clip to a reference's rate, size and frame count. Returns a note on any crop."""
    gen = probe(generated)
    want = like["frames"] / like["fps"]
    if gen["duration"] - offset + 1e-3 < float(want):
        sys.exit(f"error: generated clip ({gen['duration']:.3f}s from offset {offset}) is shorter than needed ({float(want):.3f}s)")
    vf, note = [f"fps={fps_str(like['fps'])}:eof_action=pass"], ""
    ga, ra = gen["width"] / gen["height"], like["width"] / like["height"]
    if crop and abs(ga - ra) / ra > 0.004:
        if ga > ra:
            cw, ch = int(round(gen["height"] * ra / 2)) * 2, gen["height"]
        else:
            cw, ch = gen["width"], int(round(gen["width"] / ra / 2)) * 2
        vf.append(f"crop={cw}:{ch}")
        note = f"centre-cropped {gen['width']}x{gen['height']} to {cw}x{ch}"
    vf.append(f"scale={like['width']}:{like['height']}:flags=lanczos,setsar=1")
    ffmpeg("-ss", f"{offset:.6f}", "-i", generated, "-an", "-vf", ",".join(vf), "-frames:v", str(like["frames"]), *FINE, out)
    return note


def fit(args):
    ref = probe(args.like, count_frames=True)
    note = fit_file(args.generated, ref, args.out, args.offset, not args.no_crop)
    got = probe(args.out, count_frames=True)
    status = "ok" if got["frames"] == ref["frames"] else "MISMATCH"
    print(f"{args.out}  {got['frames']}/{ref['frames']} frames at {fps_str(got['fps'])} fps, "
          f"{got['width']}x{got['height']}  {status}" + (f"  ({note})" if note else ""))
    if status != "ok":
        sys.exit(1)


def still(args):
    ref = probe(args.like, count_frames=True)
    vf = f"scale={ref['width']}:{ref['height']}:flags=lanczos,setsar=1,fps={fps_str(ref['fps'])}"
    ffmpeg("-loop", "1", "-framerate", fps_str(ref["fps"]), "-i", args.image, "-an", "-vf", vf,
           "-frames:v", str(ref["frames"]), *H264, args.out)
    got = probe(args.out, count_frames=True)
    status = "ok" if got["frames"] == ref["frames"] else "MISMATCH"
    print(f"{args.out}  {got['frames']}/{ref['frames']} frames held from {args.image}  {status}")
    if status != "ok":
        sys.exit(1)


def check(args):
    rows = [(v, probe(v, count_frames=True)) for v in args.videos]
    keys = {(r["frames"], r["fps"], r["width"], r["height"]) for _, r in rows}
    for v, r in rows:
        print(f"{r['frames']:>6} frames  {fps_str(r['fps']):>8} fps  {r['width']}x{r['height']}  {v}")
    if len(keys) != 1:
        sys.exit("NOT aligned")
    print("aligned")


def _gray(path: Path, np, w: int = 160) -> "np.ndarray":
    info = probe(path)
    h = max(2, round(info["height"] * w / info["width"] / 2) * 2)
    raw = subprocess.run([need("ffmpeg"), "-nostdin", "-v", "error", "-i", str(path), "-an", "-vf", f"scale={w}:{h}",
                          "-f", "rawvideo", "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.float32)


def split(args):
    try:
        import numpy as np
    except ImportError:
        sys.exit("error: conform.py split needs numpy (python3 -m pip install numpy)")
    plan_path = Path(args.plan).resolve()
    root = plan_path.parent
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    shots = json.loads((root / "shots.json").read_text(encoding="utf-8"))
    w = next((x for x in plan["windows"] if x["id"] == args.window), None)
    if w is None:
        sys.exit(f"error: no window {args.window} in {plan_path}")
    by_id = {s["id"]: s for s in shots["shots"]}
    members = [by_id[i] for i in w["shots"]]
    fps = Fraction(shots["fps"])
    n = sum(s["frames"] for s in members)
    first = probe(root / "shots" / f"{members[0]['id']}.mp4")
    like = {"fps": fps, "frames": n, "width": first["width"], "height": first["height"]}
    gen = Path(args.generated).resolve()
    fitted = gen.with_name(gen.stem + "-fit.mp4")
    note = fit_file(str(gen), like, str(fitted), args.offset, True)

    src = np.concatenate([_gray(root / "shots" / f"{s['id']}.mp4", np) for s in members])
    out = _gray(fitted, np)
    if len(src) != n or len(out) != n:
        sys.exit(f"error: expected {n} frames, the shots have {len(src)} and the fitted output {len(out)}")
    jump = lambda x: np.r_[0.0, np.abs(np.diff(x, axis=0)).mean(axis=(1, 2))]
    ds, do = jump(src), jump(out)
    local = lambda d, k: float(np.median(d[max(0, k - 8):k + 9]))
    reach = max(1, round(args.search * float(fps)))

    forced = {}
    for item in args.cut or []:
        sid, _, frame = item.partition("=")
        if sid not in w["shots"][1:] or not frame.isdigit():
            sys.exit(f"error: --cut takes SHOT=FRAME, the output frame (from the window's start) where SHOT begins; "
                     f"SHOT is one of {', '.join(w['shots'][1:]) or '(this window has one shot)'}")
        forced[sid] = int(frame)

    def stays(k: int) -> bool:
        """A cut stays changed; a one-frame flash comes back to the picture it left."""
        after = min(n - 1, k + 2)
        return after <= k or float(np.abs(out[after] - out[k - 1]).mean()) > 0.5 * do[k]

    # Every jump in the output that could be a cut, then one order-keeping match of the source's cuts to them.
    # Matching all cuts together stops a cut from taking the jump that belongs to the next one (a 3-frame black
    # insert, a flash). A hard cut left unmatched costs more than any match; a soft one (fade, dissolve) less, so it
    # takes a nearby cut the model made but gives way when a hard cut needs that jump.
    def src_stays(k: int) -> bool:
        after = min(n - 1, k + 2)
        return after <= k or float(np.abs(src[after] - src[k - 1]).mean()) > 0.5 * ds[k]

    jumps = [k for k in range(1, n) if do[k] > max(12.0, 3 * local(do, k))]
    peaks = [k for k in jumps if stays(k)]
    plan_cuts, at = [], 0
    for s, nxt in zip(members[:-1], members[1:]):
        at += s["frames"]
        hard = bool(ds[at] > max(12.0, 3 * local(ds, at)))
        insert = not src_stays(at) or s["frames"] <= 4 or nxt["frames"] <= 4
        pool = jumps if insert else peaks           # a cut into or out of a flash, strobe or black insert may match one in the output
        ok = [k for k in pool if abs(k - at) <= reach and (not hard or do[k] > 0.35 * ds[at])]
        plan_cuts.append({"s": s, "nxt": nxt, "at": at, "hard": hard, "ok": ok})
    miss = lambda c: (reach + 1.0) if c["hard"] else 0.6 * reach
    # best[i][p]: least cost for cuts[:i] when the last matched frame is p (-1: none yet)
    best = [{-1: (0.0, [])}]
    for c in plan_cuts:
        step = {}
        for last, (cost, path) in best[-1].items():
            options = [(None, miss(c))]
            if c["nxt"]["id"] in forced:
                options = [(forced[c["nxt"]["id"]], 0.0)]
            else:
                options += [(k, abs(k - c["at"]) - 0.001 * float(do[k])) for k in c["ok"]]
            for k, add in options:
                if k is not None and k <= last:
                    continue
                key = last if k is None else k
                cand = (cost + add, path + [k])
                if key not in step or cand[0] < step[key][0]:
                    step[key] = cand
        if not step:
            sys.exit(f"error: --cut {c['nxt']['id']}={forced.get(c['nxt']['id'])} does not come after the cut before it")
        best.append(step)
    chosen = min(best[-1].values(), key=lambda v: v[0])[1]

    cuts, starts = [], [0]
    for i, (c, got) in enumerate(zip(plan_cuts, chosen)):
        s, nxt, at, hard = c["s"], c["nxt"], c["at"], c["hard"]
        if nxt["id"] in forced:
            if not starts[-1] < got < n:
                sys.exit(f"error: --cut {nxt['id']}={got} is outside this window ({starts[-1] + 1}-{n - 1} is possible here)")
            what = f"set by hand to output frame {got} ({got - at:+d} frames)"
        elif got is not None:
            what = "on the frame" if got == at else f"{got - at:+d} frames"
        else:
            later = next((k for k in chosen[i + 1:] if k is not None), n)
            got = min(max(at, starts[-1] + 1), later - 1)
            what = "no clear cut found in the output: look at it" if hard else "soft in the source (fade or dissolve): left where it is"
        matched = c["nxt"]["id"] in forced or chosen[i] is not None
        cuts.append({"before": s["id"], "source_frame": at, "output_frame": int(got), "offset": int(got - at),
                     "hard_in_source": hard, "note": what, "by_hand": nxt["id"] in forced,
                     "look": bool((hard and not matched) or abs(got - at) > max(2, round(0.1 * float(fps))))})
        starts.append(int(got))
    starts.append(n)

    # Jumps the output has inside a shot where the source has none: a cut the model added, or a flash.
    near = lambda k: any(abs(k - c) <= 2 for c in starts[1:-1]) or any(abs(k - c["source_frame"]) <= 2 for c in cuts)
    extra = [{"output_frame": k, "jump": round(float(do[k]), 1), "source_jump": round(float(ds[k]), 1),
              "shot": next(m["id"] for m, a, b in zip(members, starts, starts[1:]) if a <= k < b)}
             for k in range(1, n) if not near(k) and do[k] > max(20.0, 4 * local(do, k)) and ds[k] < 0.35 * do[k]]

    # Output frame k belongs to source frame k: the carrier drives the timing, so sound and action stay in sync.
    # Between two replaced shots the output passes as it is: a cut the model put late or early stays there, and
    # nothing freezes. Next to a kept shot (or the window's edge) the frames the output gave to that shot are
    # replaced by holding the nearest frame of this shot, because the kept side is the original.
    replaced = lambda m: m.get("action", "replace") == "replace"
    index, rows, at = [], [], 0
    for k, s in enumerate(members):
        g0, g1 = starts[k], starts[k + 1]
        want = s["frames"]
        open_left = k > 0 and replaced(s) and replaced(members[k - 1])
        open_right = k + 1 < len(members) and replaced(s) and replaced(members[k + 1])
        lo_ok = at if open_left else g0
        hi_ok = at + want if open_right else g1
        picks = [min(max(f, lo_ok), max(lo_ok, hi_ok - 1)) for f in range(at, at + want)]
        index.append(picks)
        rows.append({"shot": s["id"], "frames": want, "from": g0, "to": g1,
                     "held_at_start": max(0, g0 - at) if not open_left else 0,
                     "held_at_end": max(0, at + want - g1) if not open_right else 0,
                     "previous_shot_frames": max(0, g0 - at) if open_left else 0,
                     "next_shot_frames": max(0, at + want - g1) if open_right else 0})
        at += want

    outdir = root / args.out_dir
    outdir.mkdir(parents=True, exist_ok=True)
    width, height = like["width"], like["height"]
    size = width * height * 3
    dec = subprocess.Popen([need("ffmpeg"), "-nostdin", "-v", "error", "-i", str(fitted), "-an", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                           stdout=subprocess.PIPE)
    cur, frame = -1, b""
    written = []
    for s, picks in zip(members, index):
        keep = (args.all or s.get("action", "replace") == "replace") and (not args.only or s["id"] in args.only)
        enc = None
        if keep:
            target = outdir / f"{s['id']}.mp4"
            enc = subprocess.Popen([need("ffmpeg"), "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                                    "-s", f"{width}x{height}", "-r", fps_str(fps), "-i", "-", "-an", *FINE, str(target)],
                                   stdin=subprocess.PIPE)
        for want in picks:
            while cur < want:
                frame = dec.stdout.read(size)
                cur += 1
                if len(frame) != size:
                    sys.exit(f"error: the fitted output ended at frame {cur}")
            if enc:
                enc.stdin.write(frame)
        if enc:
            enc.stdin.close()
            if enc.wait():
                sys.exit(f"error: could not write {target}")
            written.append(str(target.relative_to(root)))
    dec.stdout.close()
    dec.wait()

    record = {"window": w["id"], "generated": str(gen), "fitted": str(fitted), "fit_note": note,
              "cuts": cuts, "shots": rows, "jumps_not_in_source": extra, "written": written}
    rec_path = gen.with_name(gen.stem + "-split.json")
    rec_path.write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for c in cuts:
        print(f"cut after {c['before']:10} source frame {c['source_frame']:5}  {c['note']}" + ("   <- LOOK" if c["look"] else ""))
    for r in rows:
        held = (f", first frame held {r['held_at_start']}" if r["held_at_start"] else "") + (f", last frame held {r['held_at_end']}" if r["held_at_end"] else "")
        held += (f", starts with {r['previous_shot_frames']} frames of the previous shot (the output cuts late; nothing held)" if r["previous_shot_frames"] else "")
        held += (f", ends with {r['next_shot_frames']} frames of the next shot (the output cuts early; nothing held)" if r["next_shot_frames"] else "")
        print(f"{r['shot']:10} {r['frames']} frames; the output shows it in {r['from']}-{r['to']}{held}")
    for e in extra:
        print(f"{e['shot']:10} the output jumps at frame {e['output_frame']} ({e['jump']}) and the source does not ({e['source_jump']})   <- LOOK")
    print(f"wrote {len(written)} shots to {args.out_dir}/; record {rec_path.name}" + (f"; {note}" if note else ""))
    if any(c["look"] for c in cuts):
        print("Open 2 frames either side of every cut marked LOOK at full size before using these shots: the frames on the two\n"
              "sides must show different shots and the earlier one must not come back. If the cut was put on a flash or a\n"
              "half-blended frame, set it yourself with --cut SHOT=FRAME. A hold of more than a few frames shows as a freeze:\n"
              "redo the window with an anchor at that cut rather than accept it.")
    if extra:
        print("A jump inside a shot that the source does not have is a cut the model added or a flash. Look at the frames\n"
              "around it; a real extra cut means another attempt for this shot (run.py prepare --again, a new seed).")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("pad"); a.add_argument("videos", nargs="+"); a.add_argument("--seconds", type=float, required=True)
    a.add_argument("--out-dir", default="padded"); a.set_defaults(fn=pad)
    a = sub.add_parser("join"); a.add_argument("plan"); a.add_argument("--role", choices=list(SOURCES), default="motion")
    a.add_argument("--window", nargs="*"); a.set_defaults(fn=join)
    a = sub.add_parser("carrier"); a.add_argument("video"); a.add_argument("-o", "--out", required=True)
    a.add_argument("--fps", type=float); a.add_argument("--frames", type=int); a.add_argument("--seconds", type=float)
    a.add_argument("--size"); a.set_defaults(fn=carrier)
    a = sub.add_parser("fit"); a.add_argument("generated"); a.add_argument("--like", required=True)
    a.add_argument("--offset", type=float, default=0.0); a.add_argument("--no-crop", action="store_true")
    a.add_argument("-o", "--out", required=True); a.set_defaults(fn=fit)
    a = sub.add_parser("split"); a.add_argument("generated"); a.add_argument("--window", required=True)
    a.add_argument("--plan", default="plan.json"); a.add_argument("--out-dir", default="final-shots")
    a.add_argument("--search", type=float, default=0.5); a.add_argument("--offset", type=float, default=0.0)
    a.add_argument("--all", action="store_true"); a.add_argument("--only", nargs="*", metavar="SHOT")
    a.add_argument("--cut", action="append", metavar="SHOT=FRAME"); a.set_defaults(fn=split)
    a = sub.add_parser("still"); a.add_argument("image"); a.add_argument("--like", required=True)
    a.add_argument("-o", "--out", required=True); a.set_defaults(fn=still)
    a = sub.add_parser("check"); a.add_argument("videos", nargs="+"); a.set_defaults(fn=check)
    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
