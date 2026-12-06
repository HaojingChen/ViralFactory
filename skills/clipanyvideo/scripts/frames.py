#!/usr/bin/env python3
"""Frame tools for reference frames and visual QC (ffmpeg + Pillow).

  frames.py grab   VIDEO --frames 0 69 140 --out-dir stills/        exact frames as PNG, full size
  frames.py sheet  VIDEO --fps 4 --width 320 --cols 6 -o review/x.jpg   labelled contact sheet(s)
  frames.py strip  ORIGINAL GENERATED --every 0.5 --width 320 -o review/x-strip.jpg
                                                                    original over generated, same timestamps
  frames.py pair   A.png B.png [C.png ...] -o review/x.jpg            side by side at full size (e.g. frame | guide | sheet)
  frames.py likeness VIDEO --refs cast/A.jpg sheets/A-head.png --every 1 -o review/x-likeness.jpg
                                                                    one row per second: frame | user's picture | sheets

  frames.py board --title "Shot 12" --row "original=guides/s12-f00000.png" --row "repainted=guides/s12-f00000-guide.png,sheets/A-sheet.png"
                  [--note "one line under the title"] [--height 360] -o review/pack/s12.jpg
                                                                    a labelled page of pictures: one row per --row, for the
                                                                    confirmation pack or a report the user reads as an image

Agents review frames, not motion, so these images are the evidence for every
QC claim. Open them at full size; never judge from a thumbnail alone.
"""
from __future__ import annotations

import argparse
import math
import tempfile
from pathlib import Path

from _media import ffmpeg, probe

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:  # pragma: no cover
    raise SystemExit("error: Pillow is required (pip install pillow)")


def _font(size: int):
    for name in ("DejaVuSans.ttf", "Arial.ttf", "Helvetica.ttc"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _label(img: Image.Image, text: str) -> Image.Image:
    d = ImageDraw.Draw(img)
    f = _font(min(40, max(12, img.width // 22)))
    box = d.textbbox((0, 0), text, font=f)
    d.rectangle((0, 0, box[2] + 10, box[3] + 8), fill=(0, 0, 0))
    d.text((5, 3), text, fill=(255, 255, 255), font=f)
    return img


def _extract(video: str, times: list[float], width: int | None, tmp: Path) -> list[Image.Image]:
    imgs = []
    for i, t in enumerate(times):
        out = tmp / f"f{i:05d}.png"
        vf = f"scale={width}:-2" if width else "null"
        ffmpeg("-ss", f"{t:.4f}", "-i", video, "-frames:v", "1", "-vf", vf, str(out))
        imgs.append(Image.open(out).convert("RGB"))
    return imgs


def grab(args):
    info = probe(args.video)
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    stem = Path(args.video).stem
    for n in args.frames:
        target = out / f"{stem}-f{n:05d}.png"
        ffmpeg("-i", args.video, "-vf", f"select=eq(n\\,{n})", "-fps_mode", "passthrough",
               "-frames:v", "1", str(target))
        print(f"{target}  (t = {float(n / info['fps']):.3f}s)")


def _pages(tiles: list[Image.Image], cols: int, rows: int, out: Path) -> list[Path]:
    per = cols * rows
    w, h = tiles[0].size
    paths = []
    for p in range(math.ceil(len(tiles) / per)):
        chunk = tiles[p * per:(p + 1) * per]
        r = math.ceil(len(chunk) / cols)
        page = Image.new("RGB", (min(cols, len(chunk)) * w, r * h), (20, 20, 20))
        for i, t in enumerate(chunk):
            page.paste(t, ((i % cols) * w, (i // cols) * h))
        target = out if p == 0 and len(tiles) <= per else out.with_name(f"{out.stem}-{p + 1:02d}{out.suffix}")
        page.save(target, quality=90)
        paths.append(target)
    return paths


def sheet(args):
    step = 1.0 / args.fps
    with tempfile.TemporaryDirectory() as tmp:
        tmpdir = Path(tmp)
        vf = f"fps={args.fps},scale={args.width}:-2"
        ffmpeg("-i", args.video, "-vf", vf, str(tmpdir / "t%05d.png"))
        files = sorted(tmpdir.glob("t*.png"))
        if not files:  # a clip shorter than one sampling step: show every frame it has
            ffmpeg("-i", args.video, "-vf", f"scale={args.width}:-2", str(tmpdir / "t%05d.png"))
            files = sorted(tmpdir.glob("t*.png"))
            step = 1.0 / float(probe(args.video)["fps"])
        tiles = [_label(Image.open(f).convert("RGB"), f"{i * step:.2f}s") for i, f in enumerate(files)]
    for p in _pages(tiles, args.cols, args.rows, Path(args.out)):
        print(p)


def sample_times(dur: float, every: float, fps) -> list[float]:
    """Times 0, every, 2*every ... that still land on a frame: the last frame starts one frame before the end."""
    last = dur - 1.0 / float(fps) if fps else dur
    times = [round(i * every, 4) for i in range(int(dur / every + 1e-6) + 1)]
    return [t for t in times if t <= last + 1e-6] or [0.0]


def strip(args):
    a, b = probe(args.original), probe(args.generated)
    dur = min(a["duration"], b["duration"])
    times = sample_times(dur, args.every, a["fps"])
    with tempfile.TemporaryDirectory() as tmp:
        da, db = Path(tmp) / "a", Path(tmp) / "b"
        da.mkdir(); db.mkdir()
        top = _extract(args.original, times, args.width, da)
        bot = _extract(args.generated, times, args.width, db)
    tiles = []
    for t, x, y in zip(times, top, bot):
        y = y.resize(x.size)
        col = Image.new("RGB", (x.width, x.height * 2 + 4), (255, 64, 128))
        col.paste(_label(x, f"{t:.2f}s original"), (0, 0))
        col.paste(_label(y, f"{t:.2f}s generated"), (0, x.height + 4))
        tiles.append(col)
    for p in _pages(tiles, args.cols, 1 if args.rows <= 0 else args.rows, Path(args.out)):
        print(p)


def pair(args):
    imgs = [Image.open(p).convert("RGB") for p in args.images]
    h = max(i.height for i in imgs) if not args.height else args.height
    imgs = [i.resize((round(i.width * h / i.height), h)) for i in imgs]
    page = Image.new("RGB", (sum(i.width for i in imgs) + 8 * (len(imgs) - 1), h), (255, 64, 128))
    x = 0
    for path, i in zip(args.images, imgs):
        page.paste(_label(i, Path(path).stem), (x, 0))
        x += i.width + 8
    page.save(args.out, quality=92)
    print(args.out)


def likeness(args):
    """One row per sampled second: the frame at full width, then the user's
    picture(s) and sheets at the same height. Read each row as "who is this?"
    against the user's picture, not only the sheet; a row that shows the
    original character instead is a leak."""
    info = probe(args.video)
    dur = info["duration"]
    times = sample_times(dur, args.every, info["fps"])
    if args.at:
        times = sorted(set(times + args.at))
    refs = [Image.open(p).convert("RGB") for p in args.refs]
    with tempfile.TemporaryDirectory() as tmp:
        shots = _extract(args.video, times, args.width, Path(tmp))
    rows = []
    for t, f in zip(times, shots):
        h = f.height
        rs = [r.resize((round(r.width * h / r.height), h)) for r in refs]
        row = Image.new("RGB", (f.width + sum(r.width + 8 for r in rs), h), (255, 64, 128))
        row.paste(_label(f, f"{t:.2f}s"), (0, 0))
        x = f.width + 8
        for path, r in zip(args.refs, rs):
            row.paste(_label(r.copy(), Path(path).stem), (x, 0))
            x += r.width + 8
        rows.append(row)
    for p in _pages(rows, 1, args.rows, Path(args.out)):
        print(p)


def board(args):
    """Rows of labelled pictures under a title. Every picture in a row gets the same height."""
    margin, gap = 24, 10
    title_font, text_font = _font(34), _font(20)
    rows = []
    for spec in args.row:
        label, _, files = spec.partition("=")
        paths = [f.strip() for f in files.split(",") if f.strip()]
        if not paths:
            raise SystemExit(f"error: --row needs LABEL=FILE[,FILE...], got {spec}")
        imgs = [Image.open(f).convert("RGB") for f in paths]
        imgs = [i.resize((max(1, round(i.width * args.height / i.height)), args.height)) for i in imgs]
        rows.append((label, [_label(i, Path(f).stem) for f, i in zip(paths, imgs)]))
    width = max(args.min_width, max(sum(i.width + gap for i in imgs) - gap for _, imgs in rows) + 2 * margin)
    head = margin + 44 + (30 * len(args.note))
    height = head + sum(30 + args.height + gap * 2 for _ in rows) + margin
    page = Image.new("RGB", (width, height), (250, 250, 250))
    d = ImageDraw.Draw(page)
    d.text((margin, margin - 6), args.title, fill=(20, 20, 20), font=title_font)
    for k, line in enumerate(args.note):
        d.text((margin, margin + 40 + 30 * k), line, fill=(70, 70, 70), font=text_font)
    y = head + gap
    for label, imgs in rows:
        d.text((margin, y), label, fill=(20, 20, 20), font=text_font)
        y += 30
        x = margin
        for i in imgs:
            page.paste(i, (x, y))
            x += i.width + gap
        y += args.height + gap * 2
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    page.save(args.out, quality=90)
    print(f"{args.out}  {width}x{height}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("board"); b.add_argument("--title", required=True); b.add_argument("--note", action="append", default=[])
    b.add_argument("--row", action="append", required=True, metavar="LABEL=FILE[,FILE...]")
    b.add_argument("--height", type=int, default=360); b.add_argument("--min-width", type=int, default=1200)
    b.add_argument("-o", "--out", required=True); b.set_defaults(fn=board)
    g = sub.add_parser("grab"); g.add_argument("video"); g.add_argument("--frames", type=int, nargs="+", required=True)
    g.add_argument("--out-dir", default="stills"); g.set_defaults(fn=grab)
    s = sub.add_parser("sheet"); s.add_argument("video"); s.add_argument("--fps", type=float, default=4)
    s.add_argument("--width", type=int, default=320); s.add_argument("--cols", type=int, default=6)
    s.add_argument("--rows", type=int, default=8); s.add_argument("-o", "--out", required=True); s.set_defaults(fn=sheet)
    t = sub.add_parser("strip"); t.add_argument("original"); t.add_argument("generated")
    t.add_argument("--every", type=float, default=0.5); t.add_argument("--width", type=int, default=320)
    t.add_argument("--cols", type=int, default=8); t.add_argument("--rows", type=int, default=2)
    t.add_argument("-o", "--out", required=True); t.set_defaults(fn=strip)
    r = sub.add_parser("pair"); r.add_argument("images", nargs="+"); r.add_argument("--height", type=int, default=0)
    r.add_argument("-o", "--out", required=True); r.set_defaults(fn=pair)
    k = sub.add_parser("likeness"); k.add_argument("video"); k.add_argument("--refs", nargs="+", required=True)
    k.add_argument("--every", type=float, default=1.0); k.add_argument("--at", type=float, nargs="*", default=[])
    k.add_argument("--width", type=int, default=640); k.add_argument("--rows", type=int, default=4)
    k.add_argument("-o", "--out", required=True); k.set_defaults(fn=likeness)
    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
