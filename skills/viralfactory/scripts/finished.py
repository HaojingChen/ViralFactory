#!/usr/bin/env python3
"""A look over the finished film, start to end, for what goes wrong between good shots and a good file.

  finished.py PROJECT [FILM]      PROJECT/final.mp4 (or FILM) decoded once; prints only what to look at (exit 1 when there is any)

frames     as many as the timeline has; picture and sound as long as each other
black      a black stretch, or an empty first frame (it is the cover a feed shows)
a flash    one or two frames that belong to neither the picture before nor the one after
still      a picture that stands without any movement for more than 3 seconds
silence    more than 1.5 seconds without a sound before the last second
sound      far from the loudness short videos play at, or clipped
vf.py make runs it after the export. Needs ffmpeg only.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from array import array
from pathlib import Path

SW, SH = 32, 32         # each frame is looked at this small, in grey
STILL, SILENT, BLACK = 3.0, 1.5, 0.07


def probe(film: Path) -> dict:
    r = subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-show_entries",
                        "stream=codec_type,duration,nb_read_packets,avg_frame_rate", "-of", "json", str(film)], capture_output=True, text=True)
    out = {}
    for st in json.loads(r.stdout or "{}").get("streams", []):
        out.setdefault(st["codec_type"], st)
    return out


def frames(film: Path) -> tuple[list[bytes], str]:
    """Every frame at SW x SH in grey, and what ffmpeg's own detectors said meanwhile."""
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-nostats", "-threads", "4", "-i", str(film),
                        "-filter_complex", f"[0:v]split[a][b];[a]blackdetect=d={BLACK}:pic_th=0.985:pix_th=0.06,freezedetect=n=0.0006:d={STILL},nullsink;"
                                           f"[b]scale={SW}:{SH}:flags=area,format=gray[v]",
                        "-map", "[v]", "-fps_mode", "passthrough", "-f", "rawvideo", "-",
                        "-map", "0:a?", "-af", f"silencedetect=n=-50dB:d={SILENT},ebur128=peak=true:framelog=quiet", "-f", "null", "-"], capture_output=True)
    n = SW * SH
    return [p.stdout[i:i + n] for i in range(0, len(p.stdout) - n + 1, n)], p.stderr.decode("utf-8", "replace")


def far(a: bytes, b: bytes) -> float:
    return sum(abs(x - y) for x, y in zip(a, b)) / len(a)


def flashes(fr: list[bytes]) -> list[int]:
    """Frames (one, or two in a row) unlike both sides while the two sides are alike."""
    step = [far(a, b) for a, b in zip(fr, fr[1:])]
    out = []
    for i in range(1, len(fr) - 1):
        if step[i - 1] < 14:
            continue
        for w in (1, 2):
            if i + w < len(fr) and step[i + w - 1] >= 14 and far(fr[i - 1], fr[i + w]) < 0.35 * min(step[i - 1], step[i + w - 1]):
                if not out or i - out[-1] > 2:
                    out.append(i)
                break
    return out


def openings(fr: list[bytes], cuts: list[int]) -> list[int]:
    """Cuts whose first frames are one flat colour though the shot is not: its picture came in late."""
    def spread(f):
        a = array("B", f)
        m = sum(a) / len(a)
        return (sum((x - m) ** 2 for x in a) / len(a)) ** 0.5
    return [c for c in cuts if c + 12 < len(fr) and spread(fr[c]) < 1.2 and spread(fr[c + 1]) < 1.2 and spread(fr[c + 12]) > 6]


def look(root: Path, film: Path) -> tuple[list[str], str]:
    info, doc = probe(film), {}
    v, a = info.get("video"), info.get("audio")
    if not v:
        return ["it has no picture"], ""
    num, _, den = v["avg_frame_rate"].partition("/")
    fps = float(num) / float(den or 1)
    try:
        doc = json.loads((root / "project.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pass
    els = ((doc.get("tracks") or {}).get("main") or {}).get("elements") or []
    fr, log = frames(film)
    end = len(fr) / fps
    where = lambda t: next((f"{e['id']}, " for e in reversed(els) if e["startTime"] <= t + 0.5 / fps), "") + f"{t:.2f} s"
    out = []
    if els:
        want = round(max(e["startTime"] + e["duration"] for e in els) * fps)
        if abs(want - len(fr)) > 2:
            out.append(f"{len(fr)} frames, the timeline has {want}: export it again")
    if a and a.get("duration") and abs(float(a["duration"]) - end) > 0.12:
        out.append(f"the sound lasts {float(a['duration']):.2f} s, the picture {end:.2f} s")
    flat = openings(fr, [0] + [round(e["startTime"] * fps) for e in els[1:]])
    if 0 in flat:
        out.append("the first frame is an empty picture; it is the cover a feed shows")
    out += [f"{where(c / fps)}: the shot opens on an empty picture" for c in flat if c]
    for m in re.finditer(r"black_start:([\d.]+) black_end:([\d.]+)", log):
        x, y = float(m[1]), float(m[2])
        if y < end - 0.6:                   # a film may end on black
            out.append(f"{where(x)}: black for {y - x:.2f} s")
    out += [f"{where(i / fps)}: a frame that belongs to neither side (a flash)" for i in flashes(fr)]
    begun = None
    for m in re.finditer(r"freeze_(start|end): ([\d.]+)|freeze_(duration): ([\d.]+)", log):
        if m[1] == "start":
            begun = float(m[2])
        elif m[1] == "end" and begun is not None:
            out.append(f"{where(begun)}: the picture stands still for {float(m[2]) - begun:.1f} s")
            begun = None
    if begun is not None:
        out.append(f"{where(begun)}: the picture stands still for {end - begun:.1f} s")
    for m in re.finditer(r"silence_start: (-?[\d.]+)(?:.*?silence_end: ([\d.]+))?", log, re.S):
        x, y = max(0.0, float(m[1])), float(m[2]) if m[2] else end
        if x < end - 1.0 and min(y, end) - x > SILENT:
            out.append(f"{where(x)}: no sound for {min(y, end) - x:.1f} s")
    tail = log[log.rfind("Summary:"):] if "Summary:" in log else ""
    lufs, peak = re.search(r"I:\s+(-?[\d.]+) LUFS", tail), re.search(r"Peak:\s+(-?[\d.]+) dBFS", tail)
    if lufs and not -19 <= float(lufs[1]) <= -10:
        out.append(f"the whole film measures {lufs[1]} LUFS; short videos play at about -14 (export.loudness)")
    if peak and float(peak[1]) > -0.3:
        out.append(f"its sound peaks at {peak[1]} dBFS: it may clip")
    return out, f"{len(fr)} frames, {end:.1f} s" + (f", {lufs[1]} LUFS" if lufs else "")


def main() -> int:
    if len(sys.argv) not in (2, 3) or sys.argv[1].startswith("-"):
        sys.exit(__doc__)
    root = Path(sys.argv[1]).resolve()
    film = Path(sys.argv[2]).resolve() if len(sys.argv) == 3 else root / "final.mp4"
    if not film.is_file():
        sys.exit(f"error: no film {film}")
    out, what = look(root, film)
    print(f"film: {what}; " + ("nothing out of place" if not out else f"{len(out)} to look at:"))
    for x in out:
        print("  " + x)
    return 1 if out else 0


if __name__ == "__main__":
    sys.exit(main())
