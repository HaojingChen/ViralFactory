#!/usr/bin/env python3
"""Detect shots, cut them frame-accurately, and extract the matching audio.

  shots.py detect SOURCE [--start S] [--end S] [--threshold 0.3] [--min-shot 0.4] -o shots.json
  shots.py split  shots.json --out-dir shots/ [--short-side 720]
  shots.py audio  shots.json -o original-audio.wav

Frame ranges in shots.json are half-open [start, end) in source frames.
Review the detected cuts on a contact sheet before relying on them: fades,
flashes and fast pans can add or hide cuts. Edit shots.json by hand if needed.
"""
from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path

from _media import H264, ffmpeg, fps_str, need, probe, run, short_side_scale
from fractions import Fraction


def detect(args: argparse.Namespace) -> None:
    info = probe(args.source, count_frames=False)
    fps: Fraction = info["fps"]
    start_f = round(args.start * fps) if args.start else 0
    end_f = min(round(args.end * fps), info["frames"]) if args.end else info["frames"]
    vf = (f"trim=start_frame={start_f}:end_frame={end_f},setpts=PTS-STARTPTS,"
          f"scale=320:-2,select='gt(scene,{args.threshold})',showinfo")
    log = run([need("ffmpeg"), "-nostdin", "-hide_banner", "-i", args.source, "-an",
               "-vf", vf, "-f", "null", "-"])
    cuts = sorted({start_f + round(float(t) * fps)
                   for t in re.findall(r"pts_time:([0-9.]+)", log)})
    min_len = max(1, round(args.min_shot * fps))
    bounds = [start_f]
    for c in cuts:
        if c - bounds[-1] >= min_len and end_f - c >= min_len:
            bounds.append(c)
    bounds.append(end_f)
    shots = []
    for i, (a, b) in enumerate(zip(bounds, bounds[1:]), 1):
        shots.append({
            "id": f"shot-{i:02d}",
            "start": a, "end": b, "frames": b - a,
            "start_time": round(float(a / fps), 3),
            "duration": round(float((b - a) / fps), 3),
            "action": "replace",          # replace | still (source never moves: hold one reference frame) | keep (no replaced character visible at all)
            "characters": [],             # filled in by the agent
            "note": "",
        })
    data = {
        "source": source_path(args.source, args.out),
        "fps": fps_str(fps), "width": info["width"], "height": info["height"],
        "range": [start_f, end_f], "threshold": args.threshold, "shots": shots,
    }
    Path(args.out).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(shots)} shots in frames [{start_f}, {end_f}) at {fps_str(fps)} fps -> {args.out}")
    for s in shots:
        print(f"  {s['id']}  [{s['start']}, {s['end']})  {s['duration']:.3f}s")


def split(args: argparse.Namespace) -> None:
    data = json.loads(Path(args.shots).read_text(encoding="utf-8"))
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    fps = Fraction(data["fps"])
    for s in data["shots"]:
        # Seek roughly 2 s before the shot, then trim exact frames relative to the seek point.
        seek_f = max(0, s["start"] - int(2 * fps))
        seek_t = float(seek_f / fps)
        a, b = s["start"] - seek_f, s["end"] - seek_f
        target = out / f"{s['id']}.mp4"
        ffmpeg("-ss", f"{seek_t:.6f}", "-i", source_of(args.shots, data), "-an",
               "-vf", f"trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS,{short_side_scale(args.short_side)}",
               "-r", data["fps"], *H264, str(target))
        got = probe(target, count_frames=True)["frames"]
        flag = "" if got == s["frames"] else f"  MISMATCH expected {s['frames']}"
        print(f"{target}  {got} frames{flag}")


def source_path(source: str, shots_file: str) -> str:
    """Relative to the shot list when the file lies under its folder (a link counts as where it is), else absolute."""
    here = Path(shots_file).absolute().parent
    src = Path(os.path.abspath(source))
    try:
        return str(src.relative_to(here))
    except ValueError:
        return str(src)


def source_of(shots_file: str, data: dict) -> str:
    return str(Path(shots_file).absolute().parent / data["source"])


def audio(args: argparse.Namespace) -> None:
    data = json.loads(Path(args.shots).read_text(encoding="utf-8"))
    fps = Fraction(data["fps"])
    a, b = data["range"]
    src = source_of(args.shots, data)
    if not probe(src)["has_audio"]:
        print("The source has no audio track: nothing written. Assemble without --audio; the result is silent like the source.")
        return
    ffmpeg("-ss", f"{float(a / fps):.6f}", "-t", f"{float((b - a) / fps):.6f}", "-i", src,
           "-vn", "-c:a", "pcm_s16le", args.out)
    print(f"audio for frames [{a}, {b}) -> {args.out}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("detect")
    d.add_argument("source")
    d.add_argument("--start", type=float, default=0.0, help="seconds")
    d.add_argument("--end", type=float, default=0.0, help="seconds (0 = end of video)")
    d.add_argument("--threshold", type=float, default=0.3, help="ffmpeg scene score, 0.2-0.4 typical")
    d.add_argument("--min-shot", type=float, default=0.4, help="merge cuts closer than this (s)")
    d.add_argument("-o", "--out", default="shots.json")
    d.set_defaults(fn=detect)
    s = sub.add_parser("split")
    s.add_argument("shots")
    s.add_argument("--out-dir", default="shots")
    s.add_argument("--short-side", type=int, default=720, help="0 keeps source size")
    s.set_defaults(fn=split)
    a = sub.add_parser("audio")
    a.add_argument("shots")
    a.add_argument("-o", "--out", default="original-audio.wav")
    a.set_defaults(fn=audio)
    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
