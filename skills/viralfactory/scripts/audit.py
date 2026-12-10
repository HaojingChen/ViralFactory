#!/usr/bin/env python3
"""Measure the source and the result so you know where to look.

  audit.py cuts  [--shots shots.json] [-o review/cuts]
        After shots.py detect. For every shot boundary and every other sharp change
        in the range: is it really a new drawing, or the same drawing zoomed or
        panned (then it is not a cut)? Does the boundary sit on the biggest jump
        within +-4 frames? Is there a flash, a black frame or a fade? Is a 1-2
        frame insert hiding between boundaries? Also flags shots whose picture
        never moves (candidates for "action": "still"), and measures every
        boundary where the two shots mix: which frames, and whether it is a plain
        dissolve or something that needs a look (a mix with a lot of motion, a fade
        through black or white, a wipe, a cut between two moving shots).
        Writes cuts.json and one strip per switch point: the frames around it, the
        mix frames marked.

  audit.py transitions [--shots shots.json] [--cuts review/cuts/cuts.json] [--write] [--force]
        Before assembling. From the measured dissolves and the shot list: which
        ones the assembly must rebuild as a cross-fade, because the source's own
        mix frames show the original character, or because a model answers a
        dissolve with a hard cut. Plain dissolves are proposed as they are. Where a
        kept shot meets a replaced one and the measurement is not sure, the entry is
        written with "skip": "not decided ...": look at its strip and decide.
        Prints the list; --write puts it into shots.json under "transitions"
        (entries already there are kept unless --force). assemble.py applies it.

  audit.py final [--shots shots.json] [--final final.mp4] [-o review/final]
        Before delivery, on the exported file against the source at the same
        frame: frames where the result jumps and the source does not, runs where
        the result freezes while the source moves, single repeated frames inside
        motion, and original frames inside replaced shots. Writes audit.json and
        contact sheets of every 4th frame, source above result, flagged frames
        outlined in red.

Numbers only point at frames; open the frames to decide. Needs numpy, Pillow
and ffmpeg 6+. Values are mean absolute differences on 0-255 grey at 320 px.
"""
from __future__ import annotations

import argparse
import json
import sys
from fractions import Fraction
from pathlib import Path

try:
    import numpy as np
except ImportError:
    sys.exit("error: audit.py needs numpy (python3 -m pip install numpy)")
try:
    from PIL import Image, ImageDraw, ImageOps
except ImportError:
    sys.exit("error: audit.py needs Pillow (python3 -m pip install pillow)")

from _media import need, probe

W = 320


_INFO: dict = {}


def decode(path: Path, start: int, count: int, w: int, h: int, gray: bool = True) -> np.ndarray:
    """Frames [start, start+count) of the video, scaled to w x h.

    A constant-frame-rate video is entered about two seconds before `start` and the
    frames are picked by their own timestamps, so a strip deep in a long film does not
    decode the film from its first frame. A variable-rate video is decoded from the
    start and picked by count, which is exact but slow.
    """
    ch = 1 if gray else 3
    key = str(path)
    if key not in _INFO:
        _INFO[key] = probe(path)
    info, seek = _INFO[key], []
    trim = f"trim=start_frame={start}:end_frame={start + count}"
    if start > 0 and info.get("cfr"):
        fps, t0 = float(info["fps"]), info.get("start_time", 0.0)
        seek = ["-ss", f"{max(0.0, t0 + (start - 2 * fps) / fps):.6f}", "-copyts"]
        trim = f"trim=start={t0 + (start - 0.5) / fps:.6f}:end={t0 + (start + count - 0.5) / fps:.6f}"
    vf = f"{trim},setpts=PTS-STARTPTS,scale={w}:{h}"
    import subprocess
    raw = subprocess.run([need("ffmpeg"), "-v", "error", "-nostdin", *seek, "-i", str(path), "-vf", vf, "-fps_mode", "passthrough",
                          "-f", "rawvideo", "-pix_fmt", "gray" if gray else "rgb24", "-"],
                         stdout=subprocess.PIPE, check=True).stdout
    a = np.frombuffer(raw, np.uint8)
    n = a.size // (w * h * ch)
    a = a[: n * w * h * ch].reshape((n, h, w) if gray else (n, h, w, 3))
    return a.astype(np.float32) if gray else a


def size_of(path: Path) -> tuple[int, int]:
    info = probe(path)
    h = max(2, round(W * info["height"] / info["width"] / 2) * 2)
    return W, h


def diffs(frames: np.ndarray) -> np.ndarray:
    """d[i] = difference between frame i-1 and frame i (d[0] = 0)."""
    d = np.zeros(len(frames), np.float32)
    if len(frames) > 1:
        d[1:] = np.abs(frames[1:] - frames[:-1]).mean(axis=(1, 2))
    return d


def block_max(frames: np.ndarray, grid: int = 4) -> float:
    """Largest neighbour difference of any grid block over the clip."""
    if len(frames) < 2:
        return 0.0
    h, w = frames.shape[1:]
    best = 0.0
    for by in range(grid):
        for bx in range(grid):
            blk = frames[:, by * h // grid:(by + 1) * h // grid, bx * w // grid:(bx + 1) * w // grid]
            best = max(best, float(np.abs(blk[1:] - blk[:-1]).mean(axis=(1, 2)).max()))
    return best


def _ncc(a: np.ndarray, b: np.ndarray) -> float:
    a = a - a.mean()
    b = b - b.mean()
    den = float(np.sqrt((a * a).sum() * (b * b).sum()))
    return float((a * b).sum() / den) if den > 1e-6 else 0.0


def same_drawing(a: np.ndarray, b: np.ndarray) -> dict:
    """Best match of b onto a over zoom 0.77-1.3 and any shift (phase correlation).
    High similarity after alignment means one drawing zoomed or panned, not a cut."""
    h, w = a.shape
    win = np.outer(np.hanning(h), np.hanning(w)).astype(np.float32)
    fa = np.fft.fft2((a - a.mean()) * win)
    best = {"similarity": -1.0, "zoom": 1.0, "dx": 0, "dy": 0}
    for z in np.geomspace(0.77, 1.3, 21):
        zw, zh = max(8, round(w * z)), max(8, round(h * z))
        img = np.asarray(Image.fromarray(b.astype(np.uint8)).resize((zw, zh), Image.BILINEAR), np.float32)
        bz = np.full((h, w), float(b.mean()), np.float32)
        mask = np.zeros((h, w), bool)
        if z < 1:  # shrunk: paste in the middle, only that area holds content
            y, x = (h - zh) // 2, (w - zw) // 2
            bz[y:y + zh, x:x + zw] = img
            mask[y:y + zh, x:x + zw] = True
        else:      # enlarged: keep the middle
            y, x = (zh - h) // 2, (zw - w) // 2
            bz = img[y:y + h, x:x + w]
            mask[:] = True
        fb = np.fft.fft2((bz - bz.mean()) * win)
        r = fa * np.conj(fb)
        r /= np.abs(r) + 1e-6
        corr = np.fft.ifft2(r).real
        dy, dx = np.unravel_index(int(corr.argmax()), corr.shape)
        dy = dy - h if dy > h // 2 else dy
        dx = dx - w if dx > w // 2 else dx
        ys, xs = slice(max(0, dy), h + min(0, dy)), slice(max(0, dx), w + min(0, dx))
        yb, xb = slice(max(0, -dy), h + min(0, -dy)), slice(max(0, -dx), w + min(0, -dx))
        m = mask[yb, xb]
        if m.sum() < 0.3 * a.size:
            continue
        sim = _ncc(a[ys, xs][m], bz[yb, xb][m])
        if sim > best["similarity"]:
            best = {"similarity": round(sim, 3), "zoom": round(float(z), 3), "dx": int(dx), "dy": int(dy)}
    best["same"] = best["similarity"] >= 0.8
    return best


def strip(path: Path, start: int, count: int, out: Path, mark: int | None, label: str, mix: list[int] | None = None) -> None:
    """Frames start..start+count-1 in rows of nine; the boundary frame outlined in red, mix frames marked orange."""
    info = probe(path)
    w = 480
    h = max(2, round(w * info["height"] / info["width"] / 2) * 2)
    start = max(0, start)
    rgb = decode(path, start, count, w, h, gray=False)
    cols = min(9, max(1, len(rgb)))
    rows = max(1, -(-len(rgb) // cols))
    sheet = Image.new("RGB", (w * cols, (h + 22) * rows), "white")
    d = ImageDraw.Draw(sheet)
    for i, fr in enumerate(rgb):
        x, y = (i % cols) * w, (i // cols) * (h + 22)
        sheet.paste(Image.fromarray(fr), (x, y + 22))
        n = start + i
        mixed = bool(mix) and mix[0] <= n <= mix[1]
        d.text((x + 6, y + 4), f"{label}{n}" + (" mix" if mixed else ""), fill="red" if n == mark else "#c05a00" if mixed else "black")
        if mixed:
            d.rectangle([x, y + 18, x + w - 1, y + 21], fill="#f08a00")
        if n == mark:
            d.rectangle([x, y + 22, x + w - 1, y + 22 + h - 1], outline="red", width=3)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, quality=88)


def ramp_fit(y: np.ndarray) -> dict | None:
    """Fit "flat, one straight rise, flat" to a profile and say where the rise starts and ends.

    Returns None when a plain step explains the profile about as well, which is what a cut
    looks like even with movement on both sides of it."""
    n = len(y)
    if n < 3:
        return None
    x = np.arange(n, dtype=np.float64)
    s, e = np.triu_indices(n, 1)
    r = np.clip((x[None, :] - s[:, None]) / (e - s)[:, None], 0.0, 1.0)
    u = 1.0 - r
    a11, a12, a22 = (u * u).sum(1), (u * r).sum(1), (r * r).sum(1)
    b1, b2 = u @ y, r @ y
    det = a11 * a22 - a12 * a12
    low, high = (b1 * a22 - b2 * a12) / det, (a11 * b2 - a12 * b1) / det
    miss = ((low[:, None] * u + high[:, None] * r - y[None, :]) ** 2).sum(1)
    step = (e - s) == 1
    k = int(np.flatnonzero(~step)[miss[~step].argmin()])
    if miss[k] > 0.4 * miss[step].min() or high[k] - low[k] < 0.5:
        return None
    return {"s": int(s[k]), "e": int(e[k])}


def blend(g: np.ndarray, lo: int, n: int, a: int, b: int, reach: int = 12) -> dict | None:
    """Is the change at boundary n a mix of the two shots, and over which frames?

    a is the first frame of the outgoing shot and b the end of the incoming one. Every frame is
    placed on the line between a clean frame of each shot, taken `reach` frames from the
    boundary: 0 is the outgoing shot, 1 the incoming one. A cut has no frame in the middle of
    that line; a dissolve has. Two readings give the range. A straight rise with a flat stretch
    on each side is an even dissolve and its ends are exact. Otherwise the range is every frame
    around the middle ones that is past 8% and short of 92%, which also covers a dissolve that
    eases in or out.

    Movement inside a shot drifts the profile, so a cut between two moving shots can pass for a
    slow rise. The answer therefore says how sure it is. "blend_fit" is how well a plain blend of
    the frames just outside the range explains the frames inside: 0 is exactly, 0.5 and more
    means something else is going on (motion, a fade through black, a wipe). "biggest_step" is
    the largest share of the change that one frame carries. "plain" is true when the fit is
    good and no single step stands out: those are dissolves. The others need a look."""

    def profile(i: int, j: int, first: int, last: int) -> np.ndarray | None:
        p = g[i - lo].reshape(-1).astype(np.float64)
        v = g[j - lo].reshape(-1).astype(np.float64) - p
        vv = float((v * v).sum())
        if vv < 1.0 * v.size:              # the two "shots" are the same picture
            return None
        rows = g[first - lo:last + 1 - lo].reshape(last + 1 - first, -1)
        return ((rows - p) * v).sum(axis=1) / vv   # no BLAS call: threads stall on a busy machine

    left, right = max(a, n - reach), min(b - 1, n + reach - 1)
    if n - left < 1 or right - n < 1:
        return None
    y = far = profile(left, right, left, right)
    if y is None:
        return None
    middle = [left + k for k, v in enumerate(y) if 0.25 <= v <= 0.75 and 0 < k < len(y) - 1]
    if not middle:
        return None                         # nothing in between: a cut
    got, l2, r2 = None, left, right
    for _ in range(4):                      # an even dissolve; it may fill the window: look wider on that side
        fit = ramp_fit(y)
        if not fit:
            break
        got = (l2 + fit["s"] + 1, l2 + fit["e"] - 1)
        slope = (y[fit["e"]] - y[fit["s"]]) / (fit["e"] - fit["s"])
        grow_left = fit["s"] == 0 and l2 > a and y[1] - y[0] > 0.6 * slope
        grow_right = fit["e"] == len(y) - 1 and r2 < b - 1 and y[-1] - y[-2] > 0.6 * slope
        if not (grow_left or grow_right):
            break
        l2 = max(a, l2 - reach) if grow_left else l2
        r2 = min(b - 1, r2 + reach) if grow_right else r2
        y = profile(l2, r2, l2, r2)
        if y is None:
            break
    if not got or got[1] < got[0]:          # any other shape: outward from the middle frames
        m0 = m1 = min(middle, key=lambda f: abs(f - n))
        while m0 - 1 > left and far[m0 - 1 - left] > 0.08:
            m0 -= 1
        while m1 + 1 < right and far[m1 + 1 - left] < 0.92:
            m1 += 1
        got = (m0, m1)
    m0, m1 = got
    frames = m1 - m0 + 1
    if not m0 - 3 <= n <= m1 + 4:
        return None                         # not at this boundary
    t = profile(m0 - 1, m1 + 1, m0 - 1, m1 + 1)
    if t is None:
        return None
    biggest = float(np.diff(t).max())
    if biggest > 0.6:
        return None                         # one step carries the change: a cut next to drift
    p, q = g[m0 - 1 - lo], g[m1 + 1 - lo]
    span = float(np.abs(q - p).mean()) + 1e-6
    rest = [float(np.abs(g[f - lo] - ((1 - v) * p + v * q)).mean()) / span
            for f, v in zip(range(m0, m1 + 1), np.clip(t[1:-1], 0, 1))]
    fit_q = round(float(np.mean(rest)), 3)
    if frames < 3 and fit_q >= 0.5:
        return None
    plain = fit_q < 0.45 and (frames < 3 or biggest * (frames + 1) <= 4.2)
    return {"mix": [int(m0), int(m1)], "frames": frames, "blend_fit": fit_q,
            "biggest_step": round(biggest, 2), "plain": bool(plain)}


def luma_events(lum: np.ndarray, i: int) -> list[str]:
    ev = []
    lo, hi = max(0, i - 4), min(len(lum), i + 5)
    win = lum[lo:hi]
    med = float(np.median(win))
    if (win > 235).any() or (win - med > 45).any():
        ev.append("flash")
    if (win < 18).any():
        ev.append("black")
    seg = lum[max(0, i - 8):min(len(lum), i + 9)]
    if len(seg) >= 6 and (seg.max() - seg.min()) > 60:
        steps = np.diff(seg)
        if (steps < 0).sum() >= 5 or (steps > 0).sum() >= 5:
            if not (np.abs(steps) > 45).any():
                ev.append("fade")
    return ev


def cuts(args: argparse.Namespace) -> None:
    root = Path(args.shots).resolve().parent
    data = json.loads(Path(args.shots).read_text(encoding="utf-8"))
    src = root / data["source"]
    r0, r1 = data["range"]
    lo, hi = max(0, r0 - 4), r1 + 4
    w, h = size_of(src)
    g = decode(src, lo, hi - lo, w, h)
    hi = lo + len(g)
    d = diffs(g)
    lum = g.mean(axis=(1, 2))
    at = lambda n: n - lo  # noqa: E731  source frame -> index in g
    bounds = sorted({s["start"] for s in data["shots"]} | {s["end"] for s in data["shots"]})
    med = float(np.median(d[1:])) if len(d) > 1 else 0.0
    jump_thr = max(12.0, 4 * med)
    jumps = [lo + i for i in range(1, len(d)) if d[i] >= jump_thr and r0 < lo + i < r1]
    report = {"source": data["source"], "range": [r0, r1], "jump_threshold": round(jump_thr, 2), "points": [], "shots": []}
    out = Path(args.out)
    dissolves = {}
    for before, after in zip(data["shots"], data["shots"][1:]):
        if before["end"] == after["start"]:
            soft = blend(g, lo, after["start"], before["start"], after["end"])
            if soft:
                dissolves[after["start"]] = soft
    inside = lambda n: any(x["mix"][0] - 1 <= n <= x["mix"][1] + 1 for x in dissolves.values())
    points = sorted(set(bounds) | {j for j in jumps if not inside(j)})
    for n in points:
        if not (lo < n < hi):
            continue
        i = at(n)
        win = range(max(1, i - 4), min(len(d), i + 5))
        biggest = lo + max(win, key=lambda k: d[k])
        sd = same_drawing(g[i - 1], g[i])
        p = {"frame": n, "is_boundary": n in bounds, "jump": round(float(d[i]), 2),
             "biggest_jump_within_4": biggest, "on_biggest": biggest == n, **{"same_drawing": sd},
             "light": luma_events(lum, i)}
        near = [b for b in bounds if b != n and abs(b - n) <= 3 and b not in (r0, r1)]
        if near:
            p["short_gap_to"] = near
        notes = []
        edge = n in (r0, r1)
        if edge and biggest != n and d[at(biggest)] >= jump_thr:
            notes.append(f"the range edge is {abs(biggest - n)} frame(s) from a cut at {biggest}: "
                         "move the edge onto the cut, or those frames belong to another shot")
        elif edge:
            pass
        elif n in bounds and sd["same"] and n not in dissolves:
            notes.append("same drawing on both sides: probably not a cut (zoom/pan); merge the shots")
        if n in bounds and not edge and biggest != n and n not in dissolves:
            notes.append(f"boundary is not on the biggest jump; the jump is at {biggest}")
        if n not in bounds and not sd["same"]:
            notes.append("new drawing but no boundary here: a short insert, a flash, or a missed cut")
        if near:
            notes.append("boundaries 1-3 frames apart: a short insert between them")
        if p["light"]:
            notes.append("light change (" + ", ".join(p["light"]) + "): note it in the switch-point list")
        if n in dissolves:
            soft = dissolves[n]
            p["dissolve"] = soft
            span = f"frames {soft['mix'][0]}-{soft['mix'][1]}"
            notes.append((f"dissolve over {span}" if soft["plain"] else
                          f"soft change over {span}, not a plain dissolve (blend fit {soft['blend_fit']}, biggest step "
                          f"{soft['biggest_step']}): a mix with a lot of motion, a fade through black or white, a wipe, "
                          "or a cut between two moving shots. Look at the strip")
                         + ("; the boundary sits outside it" if not soft["mix"][0] <= n <= soft["mix"][1] + 1 else ""))
        p["look"] = notes
        img = out / f"f{n:05d}.jpg"
        mix = dissolves[n]["mix"] if n in dissolves else None
        first = min(n - 4, mix[0] - 2) if mix else n - 4
        last = max(n + 4, mix[1] + 2) if mix else n + 4
        strip(src, first, min(36, last - first + 1), img, n, "f", mix)
        p["strip"] = img.as_posix()
        report["points"].append(p)
    fps = Fraction(data["fps"])
    for s in data["shots"]:
        a, b = at(s["start"]), at(s["end"])
        clip = g[a:b]
        bm = block_max(clip)
        report["shots"].append({"id": s["id"], "frames": s["frames"], "max_block_change": round(bm, 2),
                                "still": bm < 1.5, "action": s.get("action", "replace")})
    out.mkdir(parents=True, exist_ok=True)
    (out / "cuts.json").write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(report['points'])} switch points, threshold {jump_thr:.1f}, fps {fps}")
    for p in report["points"]:
        tag = "boundary" if p["is_boundary"] else "jump    "
        print(f"  f{p['frame']:<6} {tag} jump {p['jump']:6.1f}  same-drawing {p['same_drawing']['similarity']:.2f}"
              + (f"  -> {'; '.join(p['look'])}" if p["look"] else ""))
    for s in report["shots"]:
        if s["still"]:
            print(f"  {s['id']}: the picture never moves (max block change {s['max_block_change']}): candidate for \"action\": \"still\"")
    print(out / "cuts.json")


def transitions(args: argparse.Namespace) -> None:
    shots_path = Path(args.shots)
    data = json.loads(shots_path.read_text(encoding="utf-8"))
    cuts_path = Path(args.cuts)
    if not cuts_path.exists():
        sys.exit(f"error: {cuts_path} missing: run audit.py cuts first (it measures the dissolves)")
    points = {p["frame"]: p for p in json.loads(cuts_path.read_text(encoding="utf-8"))["points"]}
    made = lambda s: s.get("action", "replace") != "keep"
    proposed = []
    for a, b in zip(data["shots"], data["shots"][1:]):
        d = (points.get(b["start"]) or {}).get("dissolve")
        if not d or not (made(a) or made(b)):
            continue
        entry = {"cut": b["start"], "from": a["id"], "to": b["id"], "mix": d["mix"], "blend_fit": d["blend_fit"]}
        strip_at = (points.get(b["start"]) or {}).get("strip", "the strip")
        if made(a) != made(b):
            kept = b["id"] if made(a) else a["id"]
            entry["why"] = f"{kept} is original footage: its mix frames show the original character through it"
            if not d.get("plain", d["blend_fit"] < 0.45):
                entry["skip"] = (f"not decided: the measurement cannot tell a mix from movement here (blend fit {d['blend_fit']}). "
                                 f"Look at {strip_at}: if {kept}'s frames show the other shot through them, correct \"mix\" and "
                                 "delete this line; if it is a cut, a wipe or a fade through black or white, say so here")
        elif d.get("plain", d["blend_fit"] < 0.45) and d["frames"] >= 3:
            entry["why"] = "a clear dissolve in the source; a model usually answers one with a hard cut"
            entry["check"] = "if the output already dissolves here, give this entry \"skip\": \"why\""
        else:
            continue
        proposed.append(entry)
    have = {t["cut"]: t for t in data.get("transitions") or []}
    final_list = proposed if args.force else sorted(
        list(have.values()) + [t for t in proposed if t["cut"] not in have], key=lambda t: t["cut"])
    for t in final_list:
        tag = "kept " if t["cut"] in have and not args.force else "new  "
        print(f"{tag}cut {t['cut']:6} {t['from']} -> {t['to']}  mix {t['mix'][0]}-{t['mix'][1]}  fit {t.get('blend_fit')}"
              + (f"  SKIP: {t['skip']}" if t.get("skip") else "") + (f"  ({t['check']})" if t.get("check") else ""))
    skipped = sum(1 for t in final_list if t.get("skip"))
    open_ = sum(1 for t in final_list if str(t.get("skip", "")).startswith("not decided"))
    print(f"{len(final_list) - skipped} dissolves to rebuild at assembly" + (f", {skipped} skipped" if skipped else "")
          + (f" ({open_} of them not decided: look at each strip)" if open_ else "")
          + ("" if args.write else "; nothing written (use --write)"))
    if args.write:
        data["transitions"] = final_list
        shots_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {shots_path}. The held frame of a kept shot is the one before the mix; open it at full size, and if the\n"
              "original character already shows there, set \"hold_from\" (outgoing shot) or \"hold_to\" (incoming) to a clean frame.")


def tiles(src: np.ndarray, fin: np.ndarray, idx: list[int], labels: list[str], flagged: set[int], path: Path, cols: int = 8) -> None:
    h, w = src.shape[1:3]
    rows = (len(idx) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (w + 4), rows * (2 * h + 24)), "white")
    d = ImageDraw.Draw(sheet)
    for k, (i, lab) in enumerate(zip(idx, labels)):
        x, y = (k % cols) * (w + 4), (k // cols) * (2 * h + 24)
        d.text((x + 4, y + 4), lab, fill="red" if i in flagged else "black")
        sheet.paste(Image.fromarray(src[i]), (x, y + 20))
        sheet.paste(Image.fromarray(fin[i]), (x, y + 21 + h))
        if i in flagged:
            d.rectangle([x, y + 20, x + w - 1, y + 21 + 2 * h], outline="red", width=3)
    sheet.save(path, quality=86)


def final(args: argparse.Namespace) -> None:
    root = Path(args.shots).resolve().parent
    data = json.loads(Path(args.shots).read_text(encoding="utf-8"))
    src = root / data["source"]
    fin = Path(args.final)
    r0, r1 = data["range"]
    n = r1 - r0
    w, h = size_of(fin)
    gs, gf = decode(src, r0, n, w, h), decode(fin, 0, n, w, h)
    n = min(len(gs), len(gf))
    gs, gf = gs[:n], gf[:n]
    ds, df = diffs(gs), diffs(gf)
    fps = Fraction(data["fps"])
    owner, kind = [""] * n, [""] * n
    starts = set()
    for s in data["shots"]:
        starts.add(s["start"] - r0)
        for k in range(s["start"] - r0, min(n, s["end"] - r0)):
            owner[k], kind[k] = s["id"], s.get("action", "replace")
    flags: list[dict] = []
    for i in range(1, n):
        if df[i] > max(2 * ds[i], ds[i] + 8) and df[i] > 6:
            flags.append({"frame": i, "kind": "jump", "shot": owner[i], "ours": round(float(df[i]), 2),
                          "source": round(float(ds[i]), 2), "at_shot_start": i in starts})
        if 0 < i < n - 1 and df[i] < 0.3 and df[i - 1] > 2 and df[i + 1] > 2 and ds[i] > 1:
            flags.append({"frame": i, "kind": "repeated frame in motion", "shot": owner[i]})
    run_start = None
    min_run = max(2, int(round(float(fps) / 2)))  # half a second
    for i in range(1, n + 1):
        still = i < n and df[i] < 0.3 and ds[i] > 1.0
        if still and run_start is None:
            run_start = i
        if not still and run_start is not None:
            if i - run_start >= min_run:
                flags.append({"frame": run_start, "kind": "frozen while the source moves",
                              "frames": i - run_start, "shot": owner[run_start]})
            run_start = None
    same = np.abs(gs - gf).mean(axis=(1, 2))
    for i in range(n):
        if kind[i] in ("replace", "still") and same[i] < 2.0:
            flags.append({"frame": i, "kind": "original frame inside a replaced shot", "shot": owner[i],
                          "difference": round(float(same[i]), 2)})
    flags.sort(key=lambda f: f["frame"])
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    rs, rf = decode(src, r0, n, w, h, gray=False), decode(fin, 0, n, w, h, gray=False)
    flagged = {f["frame"] for f in flags}
    idx = sorted(set(range(0, n, 4)) | flagged | {n - 1})
    sheets = []
    per = 48
    for p in range(0, len(idx), per):
        part = idx[p:p + per]
        path = out / f"every-4-frames-{p // per + 1:02d}.jpg"
        tiles(rs, rf, part, [f"{i} {owner[i]} {i / float(fps):.2f}s" for i in part], flagged, path)
        sheets.append(path.as_posix())
    report = {"final": str(fin), "frames": n, "fps": str(fps), "flags": flags, "sheets": sheets,
              "checked": ["jumps vs source", "frozen runs", "repeated frames in motion", "original frames in replaced shots"],
              "not_checked": ["appearance and identity", "lip sync", "camera direction", "colour"]}
    (out / "audit.json").write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{n} frames checked, {len(flags)} flagged")
    for f in flags:
        print(f"  frame {f['frame']:>5} ({f['frame'] / float(fps):.2f}s, {f['shot']}): {f['kind']}"
              + (f"  ours {f['ours']} vs source {f['source']}" if f["kind"] == "jump" else ""))
    for s in sheets:
        print("  sheet", s)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("cuts")
    c.add_argument("--shots", default="shots.json")
    c.add_argument("-o", "--out", default="review/cuts")
    t = sub.add_parser("transitions")
    t.add_argument("--shots", default="shots.json")
    t.add_argument("--cuts", default="review/cuts/cuts.json")
    t.add_argument("--write", action="store_true")
    t.add_argument("--force", action="store_true")
    f = sub.add_parser("final")
    f.add_argument("--shots", default="shots.json")
    f.add_argument("--final", default="final.mp4")
    f.add_argument("-o", "--out", default="review/final")
    args = p.parse_args()
    {"cuts": cuts, "transitions": transitions, "final": final}[args.cmd](args)


if __name__ == "__main__":
    main()
