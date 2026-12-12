#!/usr/bin/env python3
"""Make, look at and check a remake template (template.json).

A template describes one source video once: its shots, the things in it that can be
replaced (slots), and the marks burned into it (a logo, a watermark, a handle). Marks are
found so the user can be told the source carries them and the result will too; nothing
here removes them.
Each remake then fills the slots (remake.json) and reuses everything else.

  template.py init      DIR --source VIDEO
  template.py from-rea  DIR REA_OUT [--merge-below 0.5]     # shots from a rea-video breakdown
  template.py watermark DIR [--every 0.5] [--threshold 4]    # find marks that stay put across cuts, to tell the user
  template.py sheet     DIR                                  # one review JPG per shot + pages
  template.py check     DIR [--min-window 2.0]

Frame ranges are half-open [start, end) in source frames. Boxes are [x0, y0, x1, y1] in
source pixels. The agent fills slots and each shot's slots_on_screen / action / touches /
keep_exact by looking at the review pictures; this script never guesses who is on screen.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import textwrap
from fractions import Fraction
from pathlib import Path

from _media import ffmpeg, fps_str, need, probe, run

SCHEMA = "viralfactory/template/v0"
FONT_CANDIDATES = [
    "~/.local/share/fonts/tango-cjk/NotoSansCJK-Regular.ttc",
    "~/.local/share/fonts/tango-cjk/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
]


# ----------------------------------------------------------------------------- io
def load(d: Path) -> dict:
    p = d / "template.json"
    if not p.exists():
        sys.exit(f"error: {p} not found (run: template.py init {d} --source VIDEO)")
    return json.loads(p.read_text(encoding="utf-8"))


def save(d: Path, t: dict) -> None:
    (d / "template.json").write_text(json.dumps(t, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def fps_of(t: dict) -> Fraction:
    return Fraction(t["source"]["fps"])


def sec(t: dict, frame: int) -> float:
    return round(float(frame / fps_of(t)), 3)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


# ----------------------------------------------------------------------------- init
def cmd_init(a: argparse.Namespace) -> None:
    d = Path(a.dir)
    if (d / "template.json").exists():
        sys.exit(f"error: {d}/template.json already exists")
    src = Path(a.source)
    (d / "refs").mkdir(parents=True, exist_ok=True)
    dst = d / "refs" / ("source" + src.suffix.lower())
    if not dst.exists():
        shutil.copyfile(src, dst)
    info = probe(dst, count_frames=True)
    t = {
        "schema": SCHEMA,
        "source": {
            "file": str(dst.relative_to(d)), "original_name": src.name, "sha256": sha256(dst),
            "fps": fps_str(info["fps"]), "frames": info["frames"],
            "size": [info["width"], info["height"]], "duration": round(info["duration"], 3),
            "has_audio": info["has_audio"],
        },
        "style": "",            # 3d-animation | 2d-animation | live-action | mixed
        "cleanup": [],          # marks found by `watermark`: reported to the user, never removed
        "slots": [],
        "shots": [],
        "audio": {"music": "keep", "voice": "keep"},
        "review": {"checked_by": "", "checked": "", "unsure": []},
    }
    save(d, t)
    print(f"{d}/template.json: {info['frames']} frames at {fps_str(info['fps'])} fps, "
          f"{info['width']}x{info['height']}, {info['duration']:.2f}s")


def new_shot(i: int, a: int, b: int, cut_in: str) -> dict:
    return {
        "id": f"shot-{i:02d}", "frames": [a, b], "cut_in": cut_in,
        "method": "generate",       # generate | keep | text-only
        "slots_on_screen": [],      # [{"slot": "A", "where": "...", "size": "..."}]
        "action": "", "touches": [], "keep_exact": [], "camera": "", "notes": [],
    }


# ----------------------------------------------------------------------------- from-rea
def cmd_from_rea(a: argparse.Namespace) -> None:
    d = Path(a.dir)
    t = load(d)
    b = json.loads((Path(a.rea) / "breakdown.json").read_text(encoding="utf-8"))
    if abs(float(b["source"]["fps"]) - float(fps_of(t))) > 0.01:
        sys.exit("error: the rea-video breakdown was made at a different frame rate")
    raw = [(s["start_frame"], s["end_frame"], s.get("transition_in") or "cut", s["id"]) for s in b["shots"]]
    min_len = round(a.merge_below * fps_of(t))
    merged: list[list] = []
    carry = None
    for s0, s1, tr, rid in raw:
        if carry is not None:            # a fragment waiting to join this shot
            s0, note = carry
            carry = None
            merged.append([s0, s1, "wipe", rid, note])
            continue
        if s1 - s0 < min_len and (s0, s1) != raw[-1][:2]:
            carry = (s0, f"merged {rid} ({s1 - s0} frames) as the transition into this shot")
            continue
        merged.append([s0, s1, "hard" if tr in ("cut", "jump") else tr, rid, ""])
    t["shots"] = []
    for i, (s0, s1, cut_in, rid, note) in enumerate(merged, 1):
        shot = new_shot(i, s0, s1, cut_in)
        shot["notes"] = [f"rea-video {rid}"] + ([note] if note else [])
        t["shots"].append(shot)
    t["source"]["rea_video"] = str(Path(a.rea).resolve())
    save(d, t)
    print(f"{len(t['shots'])} shots from {len(raw)} rea-video shots "
          f"(fragments under {a.merge_below}s merged into the next shot as its transition)")
    for s in t["shots"]:
        print(f"  {s['id']}  [{s['frames'][0]}, {s['frames'][1]})  "
              f"{sec(t, s['frames'][0]):.2f}-{sec(t, s['frames'][1]):.2f}s  {s['cut_in']}  {' / '.join(s['notes'][1:])}")


# ----------------------------------------------------------------------------- watermark
def gray_frames(path: Path, every: float, w: int, h: int, edges: bool) -> list[bytes]:
    vf = f"fps=1/{every},scale={w}:{h}:flags=area,format=gray" + (",edgedetect=low=0.08:high=0.2" if edges else "")
    proc = __import__("subprocess").run(
        [need("ffmpeg"), "-nostdin", "-v", "error", "-i", str(path), "-an", "-vf", vf,
         "-f", "rawvideo", "-pix_fmt", "gray", "-"], stdout=-1, stderr=-1)
    if proc.returncode != 0:
        sys.exit(f"error: ffmpeg failed: {proc.stderr.decode()[-800:]}")
    n = w * h
    return [proc.stdout[i:i + n] for i in range(0, len(proc.stdout) - n + 1, n)]


def components(mask: list[bool], w: int, h: int) -> list[list[int]]:
    seen = [False] * (w * h)
    boxes = []
    for start in range(w * h):
        if not mask[start] or seen[start]:
            continue
        stack = [start]
        seen[start] = True
        x0 = x1 = start % w
        y0 = y1 = start // w
        area = 0
        while stack:
            p = stack.pop()
            area += 1
            x, y = p % w, p // w
            x0, x1, y0, y1 = min(x0, x), max(x1, x), min(y0, y), max(y1, y)
            for q in (p - 1 if x > 0 else -1, p + 1 if x < w - 1 else -1, p - w, p + w):
                if 0 <= q < w * h and mask[q] and not seen[q]:
                    seen[q] = True
                    stack.append(q)
        boxes.append([x0, y0, x1 + 1, y1 + 1, area])
    return boxes


def merge_close(boxes: list[list[int]], gap: int) -> list[list[int]]:
    boxes = [b[:] for b in boxes]
    changed = True
    while changed:
        changed = False
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                a, b = boxes[i], boxes[j]
                if a[0] - gap <= b[2] and b[0] - gap <= a[2] and a[1] - gap <= b[3] and b[1] - gap <= a[3]:
                    boxes[i] = [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]), a[4] + b[4]]
                    del boxes[j]
                    changed = True
                    break
            if changed:
                break
    return boxes


def cmd_watermark(a: argparse.Namespace) -> None:
    """Find the marks burned into the source, so the user can be told the result will carry
    them too; nothing here removes them. A burned-in mark adds the same edges to every
    frame while the picture under it changes. Per pixel, the median of the signed
    brightness gradient over many frames is near zero for the moving picture and keeps the
    mark's edges, even for faint, semi-transparent marks (the idea behind multi-image
    watermark estimation)."""
    d = Path(a.dir)
    t = load(d)
    src = d / t["source"]["file"]
    W, H = t["source"]["size"]
    w = 480
    h = round(H * w / W / 2) * 2
    frames = gray_frames(src, a.every, w, h, edges=False)
    if len(frames) < 20:
        sys.exit("error: too few sampled frames; lower --every")
    mid_k = len(frames) // 2
    cols = list(zip(*frames))                      # per pixel: its value in every sampled frame
    score = [0] * (w * h)
    gsign = [(0, 0)] * (w * h)
    for i in range(w * h):
        x, y = i % w, i // w
        gx = gy = 0
        if x < w - 1:
            gx = sorted(q - p for p, q in zip(cols[i], cols[i + 1]))[len(frames) // 2]
        if y < h - 1:
            gy = sorted(q - p for p, q in zip(cols[i], cols[i + w]))[len(frames) // 2]
        score[i] = abs(gx) + abs(gy)
        gsign[i] = (gx, gy)
    mask = [v >= a.threshold for v in score]
    grown = mask[:]
    for i, m in enumerate(mask):
        if m:
            x, y = i % w, i // w
            for dy in (-2, -1, 0, 1, 2):
                for dx in (-2, -1, 0, 1, 2):
                    if 0 <= x + dx < w and 0 <= y + dy < h:
                        grown[(y + dy) * w + x + dx] = True
    boxes = [b for b in merge_close(components(grown, w, h), 6) if b[4] >= 20]
    sx, sy = W / w, H / h
    found = []
    shot_ranges = [(s["id"], s["frames"]) for s in t["shots"]]
    for x0, y0, x1, y1, area in boxes:
        if (x1 - x0) > 0.6 * w or (y1 - y0) > 0.6 * h:
            print(f"  skipped a {x1 - x0}x{y1 - y0} region: too large for a mark (static border or frame?)")
            continue
        box = [max(0, round(x0 * sx) - a.pad), max(0, round(y0 * sy) - a.pad),
               min(W, round(x1 * sx) + a.pad), min(H, round(y1 * sy) + a.pad)]
        core = [i for i in range(w * h) if mask[i] and x0 <= i % w < x1 and y0 <= i // w < y1]
        seen_at = []                               # does frame k carry the mark's gradient pattern?
        for k, f in enumerate(frames):
            agree = 0
            for i in core:
                gx, gy = gsign[i]
                fx = f[i + 1] - f[i] if i % w < w - 1 else 0
                fy = f[i + w] - f[i] if i // w < h - 1 else 0
                if (gx * fx > 0 and abs(fx) >= 2) or (gy * fy > 0 and abs(fy) >= 2):
                    agree += 1
            seen_at.append(agree >= 0.5 * len(core))
        share = sum(seen_at) / len(seen_at)
        shots_seen = []
        for sid, (f0, f1) in shot_ranges:
            ks = [k for k in range(len(frames)) if f0 <= round(k * a.every * fps_of(t)) < f1]
            if ks and sum(seen_at[k] for k in ks) / len(ks) >= 0.5:
                shots_seen.append(sid)
        found.append({
            "kind": "watermark", "box": box,
            "time": "all" if not shot_ranges or len(shots_seen) >= 0.8 * len(shot_ranges) else shots_seen,
            "found_by": "gradient median", "seen_share": round(share, 2),
            "shots_seen": len(shots_seen), "what": "",
        })
    t["cleanup"] = [c for c in t["cleanup"] if c.get("found_by") not in ("gradient median", "edge persistence")] + found
    save(d, t)
    print(f"{len(frames)} frames sampled every {a.every}s; {len(found)} persistent mark(s):")
    for c in found:
        when = "all shots" if c["time"] == "all" else f"{len(c['time'])} shots"
        print(f"  box {c['box']}  pattern present in {c['seen_share']:.0%} of samples, "
              f"{c['shots_seen']}/{len(shot_ranges)} shots -> {when}")
    if found:
        print("these stay in the result (ViralFactory does not remove marks): tell the user the source carries them")
    (d / "review").mkdir(exist_ok=True)
    mid = round(mid_k * a.every * fps_of(t))
    draws = ",".join(f"drawbox=x={c['box'][0]}:y={c['box'][1]}:w={c['box'][2] - c['box'][0]}:h={c['box'][3] - c['box'][1]}:color=red:t=6"
                     for c in t["cleanup"]) or "null"
    with tempfile.TemporaryDirectory() as tmp:
        pgm = Path(tmp) / "map.pgm"
        pgm.write_bytes(f"P5 {w} {h} 255\n".encode() + bytes(min(255, v * 20) for v in score))
        ffmpeg("-i", str(src), "-i", str(pgm), "-filter_complex",
               f"[0:v]select='eq(n\\,{mid})',{draws},scale=960:-2[a];[1:v]scale=960:-2,format=yuv420p[b];[a][b]hstack",
               "-frames:v", "1", "-update", "1", str(d / "review" / "watermark.jpg"))
    print(f"review: {d}/review/watermark.jpg (left: a frame with the boxes; right: the median gradient, bright = stays put)")


# ----------------------------------------------------------------------------- sheet
def font_file() -> str:
    for c in FONT_CANDIDATES:
        p = Path(c).expanduser()
        if p.exists():
            return str(p)
    import _compat
    hit = _compat.font_file() or subprocess.run(["fc-match", "-f", "%{file}", "Noto Sans CJK SC"], capture_output=True, text=True).stdout.strip()
    if hit:
        return _compat.drawtext_path(hit)
    sys.exit("error: no CJK font found for the captions; set VF_FONT_FILE to one")


def caption(t: dict, s: dict) -> str:
    slots = {x["id"]: x for x in t["slots"]}
    on = "、".join(f"{o['slot']}（{slots.get(o['slot'], {}).get('name') or o['slot']}，{o.get('where', '')} {o.get('size', '')}）".replace(" ）", "）")
                  for o in s["slots_on_screen"]) or "无可替换项"
    head = f"{s['id']}  {sec(t, s['frames'][0]):.2f}–{sec(t, s['frames'][1]):.2f}s  {s['frames'][1] - s['frames'][0]} 帧  入:{s['cut_in']}  方法:{s['method']}"
    lines = [head, "画面上：" + on]
    if s["action"]:
        lines += textwrap.wrap("动作：" + s["action"], 70)
    if s["touches"]:
        lines += textwrap.wrap("接触：" + "；".join(f"{x['slot']} {x['does']}" for x in s["touches"]), 70)
    if s["keep_exact"]:
        lines += textwrap.wrap("必须保留：" + "、".join(s["keep_exact"]), 70)
    return "\n".join(lines[:7])


def cmd_sheet(a: argparse.Namespace) -> None:
    d = Path(a.dir)
    t = load(d)
    if not t["shots"]:
        sys.exit("error: no shots yet (template.py from-rea ...)")
    src = d / t["source"]["file"]
    out = d / "review" / "shots"
    out.mkdir(parents=True, exist_ok=True)
    font = font_file()
    draws = ",".join(f"drawbox=x={c['box'][0]}:y={c['box'][1]}:w={c['box'][2] - c['box'][0]}:h={c['box'][3] - c['box'][1]}:color=red@0.9:t=5"
                     for c in t["cleanup"]) or "null"
    made = []
    with tempfile.TemporaryDirectory() as tmp:
        for s in t["shots"]:
            f0, f1 = s["frames"]
            picks = sorted({min(f1 - 1, f0 + 1), (f0 + f1) // 2, max(f0, f1 - 2)})
            txt = Path(tmp) / f"{s['id']}.txt"
            txt.write_text(caption(t, s), encoding="utf-8")
            sel = "+".join(f"eq(n\\,{p})" for p in picks)
            ffmpeg("-i", str(src), "-vf",
                   f"select='{sel}',{draws},scale=640:-2,tile={len(picks)}x1,"
                   f"pad=iw:ih+170:0:0:color=0x202020,"
                   f"drawtext=fontfile='{font}':textfile='{txt}':x=14:y=h-160:fontsize=21:fontcolor=white:line_spacing=4",
                   "-frames:v", "1", "-update", "1", "-q:v", "3", str(out / f"{s['id']}.jpg"))
            made.append(out / f"{s['id']}.jpg")
        per = 5
        for p in range(0, len(made), per):
            group = made[p:p + per]
            ins = sum((["-i", str(g)] for g in group), [])
            vs = "".join(f"[{i}:v]scale=1920:-2[v{i}];" for i in range(len(group)))
            vs += "".join(f"[v{i}]" for i in range(len(group))) + f"vstack=inputs={len(group)}" if len(group) > 1 else "[v0]null"
            ffmpeg(*ins, "-filter_complex", vs, "-frames:v", "1", "-update", "1", "-q:v", "4",
                   str(d / "review" / f"shots_{p // per + 1:02d}.jpg"))
    print(f"{len(made)} shot pictures in {out}/ and {(len(made) + per - 1) // per} pages in {d}/review/shots_NN.jpg")


# ----------------------------------------------------------------------------- check
def cmd_check(a: argparse.Namespace) -> int:
    d = Path(a.dir)
    t = load(d)
    problems, notes = [], []
    if t.get("schema") != SCHEMA:
        problems.append(f"schema is {t.get('schema')!r}, expected {SCHEMA}")
    n = t["source"]["frames"]
    W, H = t["source"]["size"]
    prev = 0
    for s in t["shots"]:
        f0, f1 = s["frames"]
        if f0 != prev:
            problems.append(f"{s['id']} starts at frame {f0}; the previous shot ended at {prev}")
        if f1 <= f0:
            problems.append(f"{s['id']} is empty")
        prev = f1
        if s["method"] not in ("generate", "keep", "text-only"):
            problems.append(f"{s['id']}: method {s['method']!r} is not generate | keep | text-only")
        if s["method"] == "generate" and not s["slots_on_screen"]:
            notes.append(f"{s['id']}: method generate but no slot on screen — keep it instead?")
        if s["method"] == "generate" and (f1 - f0) / fps_of(t) < a.min_window:
            notes.append(f"{s['id']}: {float((f1 - f0) / fps_of(t)):.2f}s is shorter than the model's {a.min_window}s minimum; "
                         "it will be generated together with a neighbour")
    if t["shots"] and prev != n:
        problems.append(f"shots end at frame {prev}; the source has {n} frames")
    ids = {x["id"] for x in t["slots"]}
    for x in t["slots"]:
        if x.get("kind") not in ("character", "object", "text", "voice"):
            problems.append(f"slot {x['id']}: kind {x.get('kind')!r} is not character | object | text | voice")
        used = [s["id"] for s in t["shots"] if any(o["slot"] == x["id"] for o in s["slots_on_screen"])]
        if x.get("kind") in ("character", "object") and not used:
            notes.append(f"slot {x['id']} is not on screen in any shot")
        for r in x.get("refs", []):
            if not (d / r).exists():
                problems.append(f"slot {x['id']}: reference {r} is missing")
    for s in t["shots"]:
        for o in s["slots_on_screen"] + s["touches"]:
            if o["slot"] not in ids:
                problems.append(f"{s['id']}: slot {o['slot']!r} is not defined in slots")
    for c in t["cleanup"]:
        x0, y0, x1, y1 = c["box"]
        if not (0 <= x0 < x1 <= W and 0 <= y0 < y1 <= H):
            problems.append(f"mark box {c['box']} is outside the {W}x{H} frame")
    for p in problems:
        print("PROBLEM", p)
    for p in notes:
        print("note   ", p)
    print(f"{len(t['shots'])} shots, {len(t['slots'])} slots, {len(t['cleanup'])} marks: "
          f"{len(problems)} problem(s), {len(notes)} note(s)")
    return 1 if problems else 0


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init"); p.add_argument("dir"); p.add_argument("--source", required=True)
    p = sub.add_parser("from-rea"); p.add_argument("dir"); p.add_argument("rea")
    p.add_argument("--merge-below", type=float, default=0.5)
    p = sub.add_parser("watermark"); p.add_argument("dir")
    p.add_argument("--every", type=float, default=0.5); p.add_argument("--threshold", type=int, default=4)
    p.add_argument("--pad", type=int, default=8)
    p = sub.add_parser("sheet"); p.add_argument("dir")
    p = sub.add_parser("check"); p.add_argument("dir"); p.add_argument("--min-window", type=float, default=2.0)
    a = ap.parse_args()
    rc = {"init": cmd_init, "from-rea": cmd_from_rea, "watermark": cmd_watermark,
          "sheet": cmd_sheet, "check": cmd_check}[a.cmd](a)
    sys.exit(rc or 0)


if __name__ == "__main__":
    main()
