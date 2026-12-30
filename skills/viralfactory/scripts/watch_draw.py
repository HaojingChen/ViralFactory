"""What watch.py draws: the film picture with its ring, and the live panel under it (or beside it, 16:9).
Used by watch.py; needs numpy, OpenCV and Pillow (the watch environment)."""
from __future__ import annotations

import json
import math
import shutil
import subprocess
import sys
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import _compat as C  # noqa: E402
from _media import THREADS, fps_str, need, probe  # noqa: E402

# ten states a scene can start from; a film sets its own words and colours in watch.json "states"
STATES = [("平静", "#8EC5B0"), ("警觉", "#6C9BD2"), ("疑惑", "#B49BE0"), ("盘算", "#F0C05A"), ("震惊", "#F47C5D"),
          ("慌张", "#E9729C"), ("愤怒", "#D9483B"), ("难过", "#5FC3CB"), ("得意", "#C3D36B"), ("克制", "#D8C7AE")]
LOOK = {"ground": "#14110F", "ink": "#F5EEE3", "mute": "#80776C", "line": "#332D28", "dark": "#1A1512", "key": "#F0C05A"}
NOTE = "状态和占比是 {reader} 对这段表演的解读，不是测量"
REGIONS = ("auto", "head", "eyes", "brows", "mouth")
PAGES = {
    "9:16": {"size": (1080, 1920), "film": (0, 0, 1080, 810), "meter": (48, 838, 1032, 900), "grid": (40, 922, 1040, 1150),
             "cols": 5, "who": 1182, "chart": (112, 1222, 1040, 1784), "note": (540, 1862)},
    "16:9": {"size": (1920, 1080), "film": (0, 0, 1240, 930), "meter": (40, 966, 1200, 1030), "grid": (1280, 40, 1880, 420),
             "cols": 2, "who": 452, "chart": (1344, 492, 1880, 936), "note": (1580, 1006)},
}


# ------------------------------------------------------------------ type and small helpers

def rgb(c: str) -> tuple[int, int, int]:
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, k):
    return tuple(int(round(x + (y - x) * k)) for x, y in zip(a, b))


@lru_cache(None)
def face_file(bold: bool = True) -> tuple[str, int]:
    if shutil.which("fc-match"):
        out = subprocess.run(["fc-match", "-f", "%{file}\t%{index}", "Noto Sans CJK SC" + (":weight=bold" if bold else "")],
                             capture_output=True, text=True).stdout.split("\t")
        if len(out) == 2 and Path(out[0]).is_file():
            return out[0], int(out[1] or 0)
    f = C.font_file("", bold)
    if not f:
        sys.exit("error: no font with Chinese characters (set VF_FONT_FILE to a .ttf/.otf/.ttc)")
    return f, 0


@lru_cache(None)
def font(size: int, bold: bool = True):
    f, i = face_file(bold)
    return ImageFont.truetype(f, size, index=i)


@lru_cache(None)
def digits(size: int):
    f = HERE.parent / "types" / "explainer" / "fonts" / "BebasNeue-Regular.ttf"
    return ImageFont.truetype(str(f), size) if f.is_file() else font(int(size * 0.8))


def smooth(a: np.ndarray, sigma: float) -> np.ndarray:
    """Gaussian smoothing along axis 0, no delay, ends held."""
    if sigma < 0.2 or len(a) < 3:
        return a
    r = max(1, int(3 * sigma))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    p = np.concatenate([np.repeat(a[:1], r, 0), a, np.repeat(a[-1:], r, 0)])
    return np.stack([np.convolve(p[:, j], k, "valid") for j in range(a.shape[1])], 1)


def median5(a: np.ndarray) -> np.ndarray:
    if len(a) < 5:
        return a
    p = np.concatenate([a[:1], a[:1], a, a[-1:], a[-1:]])
    return np.median(np.stack([p[i:len(a) + i] for i in range(5)]), 0)


def curve(xs, ys, x):
    """Through the points without overshoot (monotone cubic); held before the first and after the last."""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    if len(xs) == 1:
        return np.full(len(x), ys[0])
    h, d = np.diff(xs), np.diff(ys) / np.maximum(np.diff(xs), 1e-6)
    m = np.zeros(len(xs))
    for i in range(1, len(xs) - 1):
        if d[i - 1] * d[i] > 0:
            a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (a + b) / (a / d[i - 1] + b / d[i])
    x = np.clip(x, xs[0], xs[-1])
    i = np.clip(np.searchsorted(xs, x, "right") - 1, 0, len(h) - 1)
    t = (x - xs[i]) / np.maximum(h[i], 1e-6)
    return ((1 + 2 * t) * (1 - t) ** 2 * ys[i] + t * (1 - t) ** 2 * h[i] * m[i]
            + t * t * (3 - 2 * t) * ys[i + 1] + t * t * (t - 1) * h[i] * m[i + 1])


def wobble(n: int, fps: float, rng, every: float = 0.13) -> np.ndarray:
    k = int(n / fps / every) + 3
    return np.interp(np.arange(n) / fps / every, np.arange(k), rng.uniform(-1, 1, k))


def whole(p: np.ndarray, lead: int) -> np.ndarray:
    """Shares as whole numbers that sum to 100, the leading state never below another."""
    f = np.floor(p).astype(int)
    f[np.argsort(-(p - f), kind="stable")[:100 - f.sum()]] += 1
    top = int(np.argmax(f))
    while f[lead] < f[top] or (f[lead] == f[top] and top != lead):
        f[lead] += 1
        f[top] -= 1
        top = int(np.argmax(f))
    return f


# ------------------------------------------------------------------ the film: everything known before drawing

class Film:
    def __init__(self, root: Path, doc: dict):
        self.root, self.doc = root, doc
        self.info = json.loads((root / "track" / "track.json").read_text(encoding="utf-8"))
        self.npz = np.load(root / "track" / "track.npz")
        self.fps, self.n = self.info["fps"], self.info["frames"]
        self.w, self.h = self.info["width"], self.info["height"]
        self.page = PAGES[doc.get("ratio", "9:16")]
        self.look = {k: rgb(v) for k, v in {**LOOK, **(doc.get("look") or {})}.items() if str(v).startswith("#")}
        self.names = [s["name"] for s in doc["states"]]
        self.colors = [rgb(s.get("color") or STATES[i % 10][1]) for i, s in enumerate(doc["states"])]
        fx, fy, fx2, fy2 = self.page["film"]
        self.fw, self.fh = fx2 - fx, fy2 - fy
        self.shots = [dict(s) for s in doc["shots"]]
        cf = self.info["cut_frames"]
        for s in self.shots:
            for k in ("from", "to"):
                f = int(round(s[k] * self.fps))
                near = [c for c in [0, *cf, self.n] if abs(c - f) <= 3]
                s["f" if k == "from" else "g"] = min(near, key=lambda c: abs(c - f)) if near else f
        self.at = np.full(self.n, -1)
        for i, s in enumerate(self.shots):
            self.at[s["f"]:s["g"]] = i
        self.readings()
        self.ring = np.full((self.n, 3), np.nan)          # in film-picture pixels
        self.facebox = np.full((self.n, 4), np.nan)
        self.change = np.full(self.n, np.nan)
        self.win = np.zeros((self.n, 4))
        for s in self.shots:
            self.aim(s)
        for s in self.shots:
            self.place(s)

    # ---- the reading
    def readings(self):
        K, n = len(self.names), self.n
        self.clean, self.power = np.zeros((n, K)), np.zeros(n)
        self.runs = []                                     # stretches without a break: (first, last+1, who)
        groups = []
        for s in self.shots:
            if groups and s.get("join") and s.get("who") == groups[-1][-1].get("who"):
                groups[-1].append(s)
            else:
                groups.append([s])
        for g in groups:
            keys = sorted((k for s in g for k in s.get("read") or []), key=lambda k: k["t"])
            f0, f1 = g[0]["f"], g[-1]["g"]
            if not keys or f1 <= f0:
                continue
            ts = [k["t"] for k in keys]
            x = np.arange(f0, f1) / self.fps
            for j, nm in enumerate(self.names):
                tot = [max(1e-6, sum(k["shares"].values())) for k in keys]
                self.clean[f0:f1, j] = curve(ts, [100 * k["shares"].get(nm, 0) / q for k, q in zip(keys, tot)], x)
            self.power[f0:f1] = curve(ts, [k["intensity"] for k in keys], x)
            self.runs.append((f0, f1, g[0].get("who")))
        c = np.where(self.clean < 0.5, 0, self.clean)
        self.clean = c / np.maximum(c.sum(1, keepdims=True), 1e-6) * 100
        self.lead = self.clean.argmax(1)
        rng = np.random.default_rng(int(self.doc.get("seed", 7)))
        amp = float(self.doc.get("noise", 1.0))
        v = self.clean.copy()
        for j in range(K):
            v[:, j] += amp * 1.3 * np.minimum(1, v[:, j] / 8) * wobble(n, self.fps, rng)
        v = np.maximum(v, 0)
        self.shares = v / np.maximum(v.sum(1, keepdims=True), 1e-6) * 100
        self.power = np.clip(self.power + amp * 0.9 * wobble(n, self.fps, rng), 0, 100)

    # ---- which face, where the picture is cropped, where the ring goes
    def faces_of(self, s) -> list[str]:
        f = s.get("face", "auto")
        if f is None or s.get("ring") is False:
            return []
        if f != "auto":
            return [f] if isinstance(f, str) else list(f)
        out = []
        cuts = [0, *self.info["cut_frames"], self.n]
        for a, b in zip(cuts, cuts[1:]):
            best, score = None, 0
            for m in self.info["faces"]:
                fr = self.npz[m["id"] + ".f"]
                k = ((fr >= max(a, s["f"])) & (fr < min(b, s["g"]))).sum() * m["height"]
                if a <= fr[0] < b and k > score:
                    best, score = m["id"], k
            if best:
                out.append(best)
        return out

    def path(self, tid):
        """One face on every frame it lives: box and five points, smoothed without delay; gaps bridged."""
        fr = self.npz[tid + ".f"]
        b = median5(self.npz[tid + ".box"].astype(float)[:, :14])
        full = np.arange(fr[0], fr[-1] + 1)
        b = np.stack([np.interp(full, fr, b[:, j]) for j in range(14)], 1)
        centre = smooth(np.c_[b[:, 0] + b[:, 2] / 2, b[:, 1] + b[:, 3] / 2, b[:, 4:]], 0.075 * self.fps)
        size = smooth(b[:, 2:4], 0.3 * self.fps)
        lo, hi = int(fr[0]), int(fr[-1]) + 1            # held for a few frames where the detector starts late or stops early
        cuts = [0, *self.info["cut_frames"], self.n]
        sh = max(c for c in cuts if c <= fr[0])
        en = min(c for c in cuts if c > fr[0])
        pad = int(0.35 * self.fps)
        a, z = max(sh, lo - pad), min(en, hi + pad)
        idx = np.clip(np.arange(a, z), lo, hi - 1) - lo
        return np.arange(a, z), centre[idx], size[idx]

    def aim(self, s):
        """The part of the film picture shown in this shot, and the ring in it."""
        f0, f1 = s["f"], s["g"]
        if f1 <= f0:
            return
        pos = np.full((self.n, 14), np.nan)             # cx, cy, 5 points, w, h  in source pixels
        for tid in self.faces_of(s):
            if tid + ".f" not in self.npz:
                continue
            fr, c, z = self.path(tid)
            k = (fr >= f0) & (fr < f1)
            pos[fr[k]] = np.c_[c[k], z[k]]
        hand = isinstance(s.get("region"), dict) and s["region"].get("at")
        if hand:                                         # an object, a hand, a face the detector cannot see
            ks = np.array(hand, float)
            t = np.arange(f0, f1) / self.fps
            m = (t >= ks[0, 0] - 1e-3) & (t <= ks[-1, 0] + 1e-3) if s["region"].get("only") else np.ones(len(t), bool)
            v = np.stack([curve(ks[:, 0], ks[:, j], t) for j in (1, 2, 3)], 1) * (self.w, self.h, self.h)
        ratio = self.fw / self.fh
        bw, bh = (self.h * ratio, self.h) if self.w / self.h > ratio else (self.w, self.w / ratio)
        z = max(1.0, float(s.get("zoom") or 1))
        bw, bh = bw / z, bh / z
        seen = np.isfinite(pos[f0:f1, 0])
        if s.get("center"):
            cx, cy = np.full(f1 - f0, s["center"][0] * self.w), np.full(f1 - f0, s["center"][1] * self.h)
        elif seen.any():
            side = {"left": 0.07, "right": -0.07}.get(s.get("box") if isinstance(s.get("box"), str) else "", 0)
            p = pos[f0:f1]
            if s.get("pan"):
                i = np.arange(f1 - f0)
                q = np.stack([np.interp(i, i[seen], p[seen, j]) for j in (0, 1)], 1)
                q = smooth(q, 0.9 * self.fps)
                cx, cy = q[:, 0] - side * bw, q[:, 1] + 0.06 * bh
            else:
                cx = np.full(f1 - f0, (np.nanmin(p[:, 0]) + np.nanmax(p[:, 0])) / 2 - side * bw)
                cy = np.full(f1 - f0, (np.nanmin(p[:, 1]) + np.nanmax(p[:, 1])) / 2 + 0.06 * bh)
        else:
            cx, cy = np.full(f1 - f0, self.w / 2), np.full(f1 - f0, self.h / 2)
        x0 = np.clip(cx - bw / 2, 0, self.w - bw)
        y0 = np.clip(cy - bh / 2, 0, self.h - bh)
        self.win[f0:f1] = np.c_[x0, y0, np.full(f1 - f0, bw), np.full(f1 - f0, bh)]
        k = self.fw / bw
        if hand:
            r = np.c_[(v[:, 0] - x0) * k, (v[:, 1] - y0) * k, v[:, 2] * k]
            r[~m] = np.nan
            self.ring[f0:f1] = r
            self.facebox[f0:f1] = np.c_[r[:, 0] - r[:, 2] * .7, r[:, 1] - r[:, 2] * .7, r[:, 2] * 1.4, r[:, 2] * 1.4]
        elif seen.any():
            p = pos[f0:f1]
            cx, cy, W, H = p[:, 0], p[:, 1], p[:, 12], p[:, 13]
            pts = p[:, 2:12].reshape(-1, 5, 2)
            eyes, nose, mouth = pts[:, :2].mean(1), pts[:, 2], pts[:, 3:].mean(1)
            reg = s.get("region") or "auto"
            if reg == "auto":
                reg = "head" if np.nanmedian(H) * 0.7 * k * 2 <= 0.94 * self.fh else "eyes"
            s["_region"] = reg
            up = eyes - mouth                              # a tilted or lying head: its own upward, not the picture's
            up = up / np.maximum(np.linalg.norm(up, axis=1, keepdims=True), 1e-6)
            tilt = np.clip(1.5 * np.abs(up[:, :1]) - 0.15, 0, 1)
            middle = np.c_[cx, cy] * (1 - tilt) + (eyes + mouth) / 2 * tilt + up * 0.06 * H[:, None]
            c, r = {"head": (middle, 0.70 * H), "eyes": (eyes * 0.62 + nose * 0.38, 0.41 * H),
                    "brows": (eyes - np.c_[0 * H, 0.10 * H], 0.34 * H), "mouth": (mouth, 0.25 * H)}[reg]
            self.ring[f0:f1] = np.c_[(c[:, 0] - x0) * k, (c[:, 1] - y0) * k, r * k]
            self.facebox[f0:f1] = np.c_[(cx - W / 2 - x0) * k, (cy - H / 2 - y0) * k, W * k, H * k]
        if s.get("change"):
            self.measure(s)

    def measure(self, s):
        """How far brows, lids and lips have moved from where they were in the shot's first third of a second:
        the mean distance over 52 points, in percent of the distance between the eyes, once the turning, nearing
        and tilting of the head is taken out (each frame's bony points fitted to the first ones, in 3D)."""
        from watch import STILL
        m = len(STILL)
        for tid in self.faces_of(s):
            fr, has = self.npz[tid + ".f"], self.npz[tid + ".has"]
            k = has & (fr >= s["f"]) & (fr < s["g"])
            if k.sum() < 8:
                continue
            p, f = self.npz[tid + ".pts"][k].astype(float), fr[k]
            base = np.median(p[f < f[0] + 0.35 * self.fps], 0)
            eyes = np.linalg.norm(base[m + 20:m + 24, :2].mean(0) - base[m + 24:m + 28, :2].mean(0))
            X = np.c_[base, np.ones(len(base))]
            gone = []
            for q in p:
                A = np.linalg.lstsq(X[:m], q[:m, :2], rcond=None)[0]           # the head's own movement, to this frame
                size = math.sqrt(abs(np.linalg.det(A[:2])))
                gone.append((q[m:, :2] - X[m:] @ A) / max(size, 1e-6) / eyes)
            gone = smooth(np.reshape(gone, (len(p), -1)), 0.1 * self.fps).reshape(len(p), -1, 2)   # the model's own tremble
            gone -= np.median(gone[f < f[0] + 0.35 * self.fps], 0)
            d = np.linalg.norm(gone, axis=2).mean(1) * 100
            x = np.arange(max(s["f"], f[0] - 9), min(s["g"], f[-1] + 10))
            self.change[x] = np.interp(x, f, d)

    # ---- the box beside the face: one place for the whole shot
    def box_size(self, s):
        who = (self.doc.get("people") or {}).get(s.get("who") or "", {}).get("name", "")
        names = {self.names[i] for i in self.lead[s["f"]:s["g"]]}
        w1 = max(font(46).getlength(n) for n in names)
        s["_name"], s["_w1"] = who, w1
        return int(w1 + digits(58).getlength("100%") + 74), 84, 38 if who else 0, 54 if s.get("change") else 0

    def place(self, s):
        s["_box"] = None
        f0, f1 = s["f"], s["g"]
        ok = np.isfinite(self.ring[f0:f1, 0]) if f1 > f0 else np.zeros(0, bool)
        if not ok.any():
            return
        bw, bh, tag, extra = self.box_size(s)
        H = bh + tag + extra
        fr = np.arange(f0, f1)[ok][:: max(1, int(self.fps / 6))]
        ring, face = self.ring[fr], self.facebox[fr]
        want = s.get("box")
        m = 28
        if isinstance(want, (list, tuple)):
            spots = [(want[0] * self.fw, want[1] * self.fh)]
        else:
            xs = np.linspace(m, self.fw - bw - m, 25)
            if want in ("left", "right"):
                xs = [m, m + 20, m + 50] if want == "left" else [self.fw - bw - m - d for d in (0, 20, 50)]
            low = self.fh - H - (150 if self.doc.get("subtitles") or self.doc.get("captions") else m)
            spots = [(x, y) for x in xs for y in np.linspace(m, max(m, low), 22)]
        best = None
        for x, y in spots:
            ix = np.clip(np.minimum(x + bw, face[:, 0] + face[:, 2]) - np.maximum(x, face[:, 0]), 0, None)
            iy = np.clip(np.minimum(y + H, face[:, 1] + face[:, 3]) - np.maximum(y, face[:, 1]), 0, None)
            over = ix * iy / (bw * H)
            dx = np.maximum(0, np.maximum(x - ring[:, 0], ring[:, 0] - x - bw))
            dy = np.maximum(0, np.maximum(y - ring[:, 1], ring[:, 1] - y - H))
            gap = np.hypot(dx, dy) - ring[:, 2]
            cost = (60 * over.max() + 30 * over.mean() + 5 * np.clip(-gap / 60, 0, 3).max()
                    + 0.6 * np.abs(np.clip(gap, 0, None) - 60).mean() / 100 + 0.35 * abs(y + H / 2 - ring[:, 1].mean() - ring[:, 2].mean() * .5) / self.fh)
            if best is None or cost < best[0]:
                best = (cost, x, y, float(over.max()))
        s["_box"] = (int(best[1]), int(best[2]), bw, bh, tag, extra)
        s["_over"] = best[3]


# ------------------------------------------------------------------ the state names inside the chart

def chart_axis(f: Film, i: int):
    x0, _, x1, _ = f.page["chart"]
    T = max(10.0, (i + 1) / f.fps)
    return T, (x1 - x0) / T


def name_tracks(f: Film) -> dict:
    """Where each state's name sits inside its area on every frame: {(run, state): (at, height, size, alpha)}.
    A name goes where a box of its width fits between the area's edges, as near the middle as it can, and moves
    slowly as the chart is squeezed; it is left out while nothing fits."""
    x0, y0, x1, y1 = f.page["chart"]
    tall = y1 - y0
    out = {}
    step = max(1, int(round(f.fps / 8)))
    ns = np.unique(np.r_[np.arange(0, f.n, step), f.n - 1])
    view = np.lib.stride_tricks.sliding_window_view
    for r, (a, b, _) in enumerate(f.runs):
        cum = np.cumsum(f.shares[a:b], 1) / 100 * tall
        for j in range(len(f.names)):
            up, lb = cum[:, j], cum[:, j - 1] if j else np.zeros(b - a)
            if (up - lb).max() < 45:
                continue
            em = font(100).getlength(f.names[j]) / 100
            v, prev = np.zeros((len(ns), 4)), None
            for u, n in enumerate(ns):
                m = min(b, n + 1) - a
                if m < 3:
                    continue
                k = chart_axis(f, n)[1] / f.fps
                free = m - (int(18 / k) if n < b else 0)              # clear of the dot on the front edge
                for fs in (40, 36, 32, 28, 25):
                    wide = int(math.ceil((fs * em + 12) / k))
                    if wide >= free or wide < 1:
                        continue
                    hi, lo = view(up[:free], wide).min(1), view(lb[:free], wide).max(1)
                    room = hi - lo
                    c = np.arange(len(room)) + wide / 2
                    pick = np.minimum(room, 3 * fs) - 0.35 * np.abs(c - m / 2) * k - (0.12 * np.abs(c - prev) * k if prev is not None else 0)
                    pick[room < fs * 1.25] = -1e6
                    w = int(np.argmax(pick))
                    if pick[w] > -1e5:
                        v[u] = c[w], (hi[w] + lo[w]) / 2 / tall, fs, 1
                        prev = c[w]
                        break
            on = np.flatnonzero(v[:, 3])
            if not len(on):
                continue
            for c in range(3):
                v[:, c] = np.interp(np.arange(len(ns)), on, v[on, c])
            v = smooth(v, 1.6)
            v[:, 3] = np.clip(2 * v[:, 3] - 1, 0, 1)
            out[(r, j)] = np.stack([np.interp(np.arange(f.n), ns, v[:, c]) for c in range(4)], 1)
    return out


# ------------------------------------------------------------------ drawing one page

def put(img: Image.Image, xy, text, fnt, fill, anchor="lm", alpha=1.0, stroke=0, shade=(0, 0, 0)):
    d = ImageDraw.Draw(img)
    if alpha >= 0.99:
        d.text(xy, text, font=fnt, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=shade)
        return
    l, t, r, b = d.textbbox(xy, text, font=fnt, anchor=anchor, stroke_width=stroke)
    box = (int(l) - 2, int(t) - 2, int(r) + 3, int(b) + 3)
    under = img.crop(box)
    over = under.copy()
    ImageDraw.Draw(over).text((xy[0] - box[0], xy[1] - box[1]), text, font=fnt, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=shade)
    img.paste(Image.blend(under, over, max(0.0, alpha)), box[:2])


@lru_cache(256)
def plate(w, h, r, fill, edge, lw, corners=(True, True, True, True)):
    """A rounded box with smooth edges, as (colour, coverage)."""
    k = 4
    m = Image.new("L", (w * k, h * k), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w * k - 1, h * k - 1), r * k, fill=255, corners=corners)
    c = Image.new("RGB", (w * k, h * k), edge)
    if lw:
        ImageDraw.Draw(c).rounded_rectangle((lw * k, lw * k, (w - lw) * k - 1, (h - lw) * k - 1), max(0, r - lw) * k, fill=fill, corners=corners)
    else:
        c.paste(fill, (0, 0, w * k, h * k))
    return c.resize((w, h), Image.LANCZOS), m.resize((w, h), Image.LANCZOS)


def lay(img, x, y, *a, alpha=1.0):
    c, m = plate(*a)
    img.paste(c, (int(x), int(y)), m if alpha >= 1 else m.point(lambda v: int(v * alpha)))


def fade(t, a, b, d=0.18):
    return max(0.0, min(1.0, (t - a) / d if d else 1, (b - t) / d))


def clock(t):
    return f"{int(t) // 60:02d}:{int(t) % 60:02d}"


SH = 6          # fractional bits for OpenCV's shapes: the ring moves by fractions of a pixel


def q(v):
    return int(round(v * (1 << SH)))


def film_picture(f: Film, i: int, bgr: np.ndarray) -> np.ndarray:
    x, y, w, h = f.win[i] if f.at[i] >= 0 else (0, 0, f.w, f.h)
    k = f.fw / w
    if k < 0.95:                                      # shrink: average, so fine lines do not shimmer
        a, b = int(round(x)), int(round(y))
        return cv2.resize(bgr[b:b + int(round(h)), a:a + int(round(w))], (f.fw, f.fh), interpolation=cv2.INTER_AREA)
    m = np.float32([[k, 0, -(x - 0.5) * k - 0.5], [0, k, -(y - 0.5) * k - 0.5]])
    return cv2.warpAffine(bgr, m, (f.fw, f.fh), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def draw(f: Film, names: dict, i: int, bgr: np.ndarray) -> np.ndarray:
    """The whole page for frame i, RGB."""
    W, H = f.page["size"]
    L, t = f.look, (i + 0.5) / f.fps    # the middle of the frame, so a rounded time still falls on the right side of a cut
    s = f.shots[f.at[i]] if f.at[i] >= 0 else None
    lead = int(f.lead[i])
    col = f.colors[lead]
    # -- the film picture and the ring on it
    pic = film_picture(f, i, bgr)
    ring = f.ring[i]
    shown = s is not None and np.isfinite(ring[0]) and s["_box"]
    if shown:
        cx, cy, r = ring
        bx, by, bw, bh, tag, extra = s["_box"]
        c = col[::-1]
        for color, th in (((20, 16, 14), 9), (c, 5)):
            cv2.circle(pic, (q(cx), q(cy)), q(r), color, th, cv2.LINE_AA, SH)
        # the arrow: from the box's nearest edge to the ring
        px, py = min(max(cx, bx + 24), bx + bw - 24), min(max(cy, by), by + bh + tag)
        if by <= cy <= by + bh + tag:
            px = bx if cx < bx else bx + bw
        else:
            px, py = (px, by + tag if cy < by else by + tag + bh) if bx - 10 < cx < bx + bw + 10 else (bx if cx < bx else bx + bw, by + tag + bh / 2)
        dx, dy = cx - px, cy - py
        d = math.hypot(dx, dy)
        gap = d - r
        if gap > 16:
            ux, uy = dx / d, dy / d
            tx, ty = px + ux * (gap - 3), py + uy * (gap - 3)
            hl = min(26, gap * 0.8)
            head = [(tx, ty), (tx - ux * hl - uy * hl * .46, ty - uy * hl + ux * hl * .46), (tx - ux * hl + uy * hl * .46, ty - uy * hl - ux * hl * .46)]
            poly = np.array([[q(a), q(b)] for a, b in head], np.int32)
            for color, th in (((20, 16, 14), 8), (c, 4)):
                cv2.line(pic, (q(px), q(py)), (q(tx - ux * hl * .8), q(ty - uy * hl * .8)), color, th, cv2.LINE_AA, SH)
                if th == 8:
                    cv2.polylines(pic, [poly], True, color, 5, cv2.LINE_AA, SH)
            cv2.fillPoly(pic, [poly], c, cv2.LINE_AA, SH)
    page = np.empty((H, W, 3), np.uint8)
    page[:] = L["ground"]
    fx, fy, fx2, fy2 = f.page["film"]
    page[fy:fy2, fx:fx2] = pic[:, :, ::-1]
    chart(f, i, page)
    img = Image.fromarray(page)
    ints = whole(f.shares[i], lead) if s is not None and f.shares[i].sum() > 1 else np.zeros(len(f.names), int)
    # -- the box
    if shown:
        x, y = fx + bx, fy + by
        lay(img, x, y + tag, bw, bh, 14, L["dark"], col, 4, (not tag, True, True, True))
        put(img, (x + 24, y + tag + bh / 2 - 1), f.names[lead], font(46), L["ink"])
        put(img, (x + bw - 24, y + tag + bh / 2 + 3), f"{ints[lead]}%", digits(58), col, "rm")
        if tag:
            tw = int(font(27).getlength(s["_name"]) + 30)
            lay(img, x, y, tw, tag + 6, 12, col, col, 0, (True, True, False, False))
            put(img, (x + 15, y + tag / 2), s["_name"], font(27), L["dark"])
        if extra and np.isfinite(f.change[i]):
            lay(img, x, y + tag + bh + 8, bw, extra - 8, 10, L["dark"], L["line"], 2)
            put(img, (x + 18, y + tag + bh + 8 + (extra - 8) / 2 - 1), "表情变化", font(26), L["ink"])
            put(img, (x + bw - 20, y + tag + bh + 8 + (extra - 8) / 2 + 2), f"{f.change[i]:.0f}%", digits(35), L["ink"], "rm")
    words(f, t, img)
    panel(f, i, t, img, ints, lead)
    # -- names in the chart
    x0, y0, x1, y1 = f.page["chart"]
    T, k = chart_axis(f, i)
    for (r, j), v in names.items():
        at, up, size, a = v[i]
        if a < 0.05 or i < f.runs[r][0]:
            continue
        put(img, (x0 + (f.runs[r][0] + at) / f.fps * k, y1 - up * (y1 - y0) - 1), f.names[j], font(int(round(size))), L["dark"], "mm", a)
    # whose reading it is, over the chart
    for a, b, who in f.runs:
        if a > i:
            break
        nm = (f.doc.get("people") or {}).get(who or "", {}).get("name", "")
        xa, xb = x0 + a / f.fps * k, x0 + min(b, i + 1) / f.fps * k
        ImageDraw.Draw(img).rectangle((round(xa) + (2 if a else 0), y0 - 10, max(round(xa) + 2, round(xb) - 1), y0 - 7), fill=L["mute"] if b <= i else L["ink"])
        for fs in (26, 22):
            if nm and font(fs).getlength(nm) <= xb - xa - 4:
                put(img, ((xa + xb) / 2, y0 - 27), nm, font(fs), L["mute"] if b <= i else L["ink"], "mm")
                break
    return np.asarray(img)


def chart(f: Film, i: int, page: np.ndarray):
    x0, y0, x1, y1 = f.page["chart"]
    L = f.look
    T, k = chart_axis(f, i)
    w, h, z = x1 - x0, y1 - y0, 2
    c = np.empty((h * z, (w + 12) * z, 3), np.uint8)
    c[:] = L["ground"]
    for g in range(5):
        yy = min(h * z - 1, int(g / 4 * h * z))
        cv2.line(c, (0, yy), (w * z, yy), L["line"], 2)
    for a, b, _ in f.runs:
        if a > i:
            break
        e = min(b, i + 1)
        step = max(1, int(f.fps * 0.75 / k))
        ix = np.unique(np.r_[np.arange(a, e, step), e - 1])
        X = np.r_[a, ix + 0.5, e] / f.fps * k * z
        cum = np.cumsum(f.shares[np.r_[a, ix, e - 1]], 1) / 100
        low = np.zeros(len(X))
        for j, color in enumerate(f.colors):
            up = cum[:, j]
            if (up - low).max() > 0.001:
                pts = np.r_[np.c_[X, (1 - up) * h * z], np.c_[X, (1 - low) * h * z][::-1]]
                cv2.fillPoly(c, [np.round(pts * 64).astype(np.int32)], color, cv2.LINE_AA, 6)
            low = up
        low = np.zeros(len(X))
        for j in range(len(f.colors) - 1):               # a dark hairline between the areas
            if (cum[:, j] - low).max() > 0.001:
                cv2.polylines(c, [np.round(np.c_[X, (1 - cum[:, j]) * h * z] * 64).astype(np.int32)], False, L["ground"], 3, cv2.LINE_AA, 6)
            low = cum[:, j]
        if a:
            cv2.line(c, (int(a / f.fps * k * z),) + (0,), (int(a / f.fps * k * z), h * z), L["ground"], 5)
    xn = (i + 1) / f.fps * k * z
    cv2.line(c, (int(xn), 0), (int(xn), h * z), L["ink"], 5)
    small = cv2.resize(c, (w + 12, h), interpolation=cv2.INTER_AREA)
    page[y0:y1, x0:x1 + 12] = small
    if f.at[i] >= 0:
        j = int(f.lead[i])
        yc = y1 - (f.shares[i, :j + 1].sum() - f.shares[i, j] / 2) / 100 * h
        xc = x0 + xn / z
        cv2.circle(page, (q(xc), q(yc)), q(13), L["ink"], -1, cv2.LINE_AA, SH)
        cv2.circle(page, (q(xc), q(yc)), q(8.5), f.colors[j], -1, cv2.LINE_AA, SH)


def words(f: Film, t: float, img):
    """What is written on the film picture: a set-up line, a chapter tag, the film's subtitles."""
    L = f.look
    fx, fy, fx2, fy2 = f.page["film"]
    mid = (fx + fx2) / 2
    for c in f.doc.get("captions") or []:
        if c["from"] <= t < c["to"]:
            a = fade(t, c["from"] - 0.2 if c["from"] == 0 else c["from"], c["to"])
            rows = c["text"].split("\n")
            hh = 58 * len(rows) + 34
            yy = fy if c.get("at") == "top" else fy2 - hh
            lay(img, fx, yy, fx2 - fx, hh, 0, L["ground"], L["ground"], 0, alpha=0.78 * a)
            for n, r in enumerate(rows):
                put(img, (mid, yy + 17 + 58 * n + 29), r, font(42), L["ink"], "mm", a)
    for c in f.doc.get("chapters") or []:
        if c["from"] <= t < c["to"]:
            w = int(font(40).getlength(c["text"]) + 56)
            lay(img, fx + 28, fy + 30, w, 68, 10, L["key"], L["key"], 0)
            put(img, (fx + 28 + w / 2, fy + 63), c["text"], font(40), L["dark"], "mm")
            if c.get("name"):
                w = int(font(32).getlength(c["name"]) + 40)
                lay(img, fx + 28, fy + 110, w, 54, 10, L["dark"], L["dark"], 0, alpha=.9)
                put(img, (fx + 28 + w / 2, fy + 136), c["name"], font(32), L["ink"], "mm")
    for c in f.doc.get("subtitles") or []:
        if c["from"] <= t < c["to"]:
            y = fy2 - (88 if c.get("en") else 56)
            put(img, (mid, y), c["zh"], font(43), (255, 255, 255), "mm", stroke=4, shade=(16, 12, 10))
            if c.get("en"):
                put(img, (mid, y + 42), c["en"].replace(" ", " \u2009"), font(26, False), (240, 234, 224), "mm", stroke=2, shade=(16, 12, 10))


def panel(f: Film, i: int, t: float, img, ints, lead):
    L = f.look
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = f.page["meter"]
    ym = (y0 + y1) / 2
    lab = f.doc.get("meter", "情绪强度")
    put(img, (x0, ym - 2), lab, font(36), L["ink"])
    xa = x0 + font(36).getlength(lab) + 24
    put(img, (xa, ym + 4), f"{f.power[i]:.0f}%", digits(62), L["ink"])
    end = f"{clock(t)} / {clock(f.n / f.fps)}"
    put(img, (x1, ym + 3), end, digits(40), L["mute"], "rm")
    a, b = xa + digits(62).getlength("100%") + 22, x1 - digits(40).getlength("00:00 / 00:00") - 28
    n = int((b - a) // 13)
    on = f.power[i] / 100 * n                               # the meter: one tick per few percent
    stops = [f.colors[0], L["key"], rgb("#F47C5D"), rgb("#D9483B")]
    for u in range(n):
        p = u / max(1, n - 1) * 3
        c = mix(stops[int(min(2, p))], stops[int(min(2, p)) + 1], p - int(min(2, p)))
        lit = max(0.0, min(1.0, on - u))
        tall = 15 + 7 * lit
        d.rectangle((a + u * 13, ym - tall, a + u * 13 + 8, ym + tall), fill=mix(L["line"], c, lit))
    # the ten states, or a card that explains
    x0, y0, x1, y1 = f.page["grid"]
    card = next((c for c in f.doc.get("cards") or [] if c["from"] <= t < c["to"]), None)
    if card:
        al = fade(t, card["from"] - 0.2, card["to"], 0.2)    # there on the first frame, like everything at a cut
        rows = card["text"].split("\n")
        hi = card.get("key", len(rows))
        size = 58
        while size > 30 and max(font(size).getlength(r) for r in rows) > x1 - x0 - 60:
            size -= 2
        lh = size * 1.5
        top = (y0 + y1) / 2 - lh * len(rows) / 2
        d.rectangle((x0 + 8, top + 8, x0 + 15, top + lh * len(rows) - 8), fill=mix(L["ground"], L["key"], al))
        for n, r in enumerate(rows):
            put(img, (x0 + 40, top + lh * (n + .5)), r, font(size), L["key"] if n + 1 == hi else L["ink"], "lm", al)
    else:
        cols = f.page["cols"]
        rows = math.ceil(len(f.names) / cols)
        cw, ch = (x1 - x0) / cols, (y1 - y0) / rows
        for j, nm in enumerate(f.names):
            cx, cy = x0 + cw * (j % cols), y0 + ch * (j // cols)
            v, c = int(ints[j]), f.colors[j]
            top = j == lead and v > 0
            w, h = int(cw - 10), int(ch - 10)
            if top:
                lay(img, cx + 5, cy + 5, w, h, 12, c, c, 0)
            ink = L["dark"] if top else L["ink"] if v else L["mute"]
            wide = w > 230
            put(img, (cx + 21, cy + (ch / 2 - 1 if wide else 36)), nm, font(34 if len(nm) < 4 else 30), ink)
            if wide:
                put(img, (cx + w - 14, cy + ch / 2 + 3), f"{v}%", digits(50), ink if top else c if v else L["mute"], "rm")
            else:
                put(img, (cx + 20, cy + ch - 34), f"{v}%", digits(46), ink if top else c if v else L["mute"])
            if not top:                                       # the share again as a line under the cell
                by = cy + ch - 9
                d.rectangle((cx + 21, by, cx + w - 12, by + 2), fill=L["line"])
                if v:
                    d.rectangle((cx + 21, by, cx + 21 + (w - 33) * f.shares[i, j] / 100, by + 2), fill=c)
    # the chart's scale
    x0, y0, x1, y1 = f.page["chart"]
    for g in range(5):
        put(img, (x0 - 14, y1 - g / 4 * (y1 - y0) + 2), f"{g * 25}%", digits(27), L["mute"], "rm")
    T, k = chart_axis(f, i)
    st = 2 if T <= 12 else 5 if T <= 45 else 10 if T <= 120 else 30
    for u in range(0, int(T) + 1, st):
        x = x0 + u * k
        if x <= x1 - 8 or T == 10:
            put(img, (x, y1 + 24), f"{u // 60}:{u % 60:02d}", digits(27), L["mute"], "mm")
    note = f.doc.get("note") or NOTE.format(reader=f.doc.get("reader") or "AI")
    if any(s.get("change") for s in f.shots) and not f.doc.get("note"):
        note += "；表情变化由程序实测"
    small, room = font(24 if f.page["size"][0] == 1080 else 21, False), f.page["size"][0] - 80 if f.page["size"][0] == 1080 else 600
    rows = [note] if small.getlength(note) <= room else note.split("；")
    for n, row in enumerate(rows):
        put(img, (f.page["note"][0], f.page["note"][1] + 32 * n), row, small, L["mute"], "mm")


# ------------------------------------------------------------------ checking the script

def check(root: Path, doc: dict) -> tuple[list[str], list[str]]:
    errs, warns = [], []
    if not (root / "track" / "track.json").is_file():
        return ["no track/ yet: vf watch track DIR"], []
    info = json.loads((root / "track" / "track.json").read_text(encoding="utf-8"))
    end = info["frames"] / info["fps"]
    if doc.get("ratio", "9:16") not in PAGES:
        errs.append(f"ratio: {' or '.join(PAGES)}")
    names = [s.get("name") for s in doc.get("states") or []]
    if not 2 <= len(names) <= 10 or len(set(names)) != len(names):
        errs.append("states: 2 to 10 different ones")
    for n in names:
        if len(n or "") > 4:
            errs.append(f"state 「{n}」: at most 4 characters")
    shots = doc.get("shots") or []
    if not shots:
        return errs + ["no shots: write whose face is read when, and the readings (SKILL.md)"], warns
    ids = {f["id"] for f in info["faces"]}
    last = 0.0
    for n, s in enumerate(shots):
        w = f"shot {n + 1} ({s.get('from')}–{s.get('to')} s)"
        try:
            a, b = float(s["from"]), float(s["to"])
        except (KeyError, TypeError, ValueError):
            errs.append(f"{w}: needs from and to")
            continue
        if a >= b or a < 0 or b > end + 0.1:
            errs.append(f"{w}: outside the film (0–{end:.2f} s)")
        if abs(a - last) > 0.13:
            errs.append(f"{w}: {'overlaps' if a < last else 'leaves a hole after'} the shot before it (which ends at {last:.2f})")
        last = b
        if s.get("who") and s["who"] not in (doc.get("people") or {}):
            errs.append(f"{w}: who 「{s['who']}」 is not in people")
        fs = s.get("face")
        for t in ([fs] if isinstance(fs, str) else fs or []):
            if t != "auto" and t not in ids:
                errs.append(f"{w}: no face {t} (track/track.json has {', '.join(sorted(ids))})")
        if isinstance(s.get("region"), str) and s["region"] not in REGIONS:
            errs.append(f"{w}: region is one of {', '.join(REGIONS)}, or {{\"at\": [[t, x, y, r], …]}}")
        rd = s.get("read") or []
        if not rd and not (s.get("join") and n):
            errs.append(f"{w}: no read (at least one reading per shot)")
        for k in rd:
            if not isinstance(k.get("t"), (int, float)) or not a - 0.05 <= k["t"] <= b + 0.05:
                errs.append(f"{w}: a reading at t {k.get('t')} is outside the shot")
            if not 0 <= k.get("intensity", -1) <= 100:
                errs.append(f"{w}: reading at {k.get('t')}: intensity 0–100")
            bad = [x for x in k.get("shares") or {} if x not in names]
            if bad or not k.get("shares"):
                errs.append(f"{w}: reading at {k.get('t')}: " + (f"unknown state {'、'.join(bad)}" if bad else "no shares"))
            elif abs(sum(k["shares"].values()) - 100) > 1:
                warns.append(f"{w}: the shares at {k['t']} s sum to {sum(k['shares'].values())}, drawn as if they were 100")
    if shots and abs(last - end) > 0.13 and not errs:
        errs.append(f"the last shot ends at {last:.2f} s, the film at {end:.2f} s")
    for kind in ("captions", "chapters", "cards", "subtitles"):
        prev = 0
        for c in doc.get(kind) or []:
            txt = c.get("zh") if kind == "subtitles" else c.get("text")
            if not txt or not 0 <= c.get("from", -1) < c.get("to", -1) <= end + 0.1:
                errs.append(f"{kind}: 「{txt}」 needs a text and a time inside the film")
                continue
            d = c["to"] - c["from"]
            if c["from"] < prev - 0.01:
                warns.append(f"{kind}: 「{txt}」 starts before the one before it ends")
            prev = c["to"]
            chars = sum(1 for x in txt if not x.isspace())
            if chars / d > (9 if kind == "subtitles" else 7) or d < 0.7:
                warns.append(f"{kind}: 「{txt}」 is up {d:.1f} s for {chars} characters, too short to read")
            if font(43 if kind == "subtitles" else 42).getlength(max(txt.split("\n"), key=len)) > PAGES[doc.get("ratio", "9:16")]["film"][2] - 60:
                errs.append(f"{kind}: 「{txt}」 is wider than the picture; split it")
    for c in [c for c in doc.get("captions") or [] if c.get("at") != "top"]:
        for u in doc.get("subtitles") or []:
            if c["from"] < u["to"] and u["from"] < c["to"]:
                warns.append(f"the set-up line 「{c['text'][:8]}…」 and the subtitle 「{u['zh'][:8]}」 are up together, in the same place")
    if errs:
        return errs, warns
    # ---- as drawn
    f = Film(root, doc)
    for n, s in enumerate(f.shots):
        w = f"shot {n + 1} ({s['from']:g}–{s['to']:g} s)"
        a, b = s["f"], s["g"]
        if s.get("ring") is not False and s.get("face", "auto") is not None:
            on = np.isfinite(f.ring[a:b, 0])
            if not on.all():
                miss = np.flatnonzero(~on) + a
                warns.append(f"{w}: no ring on {len(miss)} of {b - a} frames ({miss[0] / f.fps:.2f}–{(miss[-1] + 1) / f.fps:.2f} s): "
                             "no face found there; name another face, give region.at, or ring: false")
            if s["_box"]:
                if s["_over"] > 0.04:
                    warns.append(f"{w}: the box covers part of the face ({s['_over']:.0%} of the box); set box left/right, or less zoom")
                x, y, bw, bh, tag, ex = s["_box"]
                if x < 0 or y < 0 or x + bw > f.fw or y + bh + tag + ex > f.fh:
                    errs.append(f"{w}: the box runs off the picture")
            r = f.ring[a:b][on]
            if len(r):
                out = ((r[:, 0] < 0) | (r[:, 0] > f.fw) | (r[:, 1] < 0) | (r[:, 1] > f.fh)).mean()
                if out > 0:
                    warns.append(f"{w}: the face leaves the cropped picture on {out:.0%} of its frames; less zoom, or pan: true")
        if s.get("change") and not np.isfinite(f.change[a:b]).any():
            warns.append(f"{w}: change asked for, but the face model found no landmarks here")
        ld = f.clean[a:b].max(1)
        if (b - a) / f.fps > 2.5 and ld.max() - ld.min() < 4 and len(set(f.lead[a:b])) == 1:
            warns.append(f"{w}: the numbers hardly move for {(b - a) / f.fps:.1f} s; add a reading")
        i = a
        while i < b:
            j = i
            while j < b and f.lead[j] == f.lead[i]:
                j += 1
            if (j - i) / f.fps < 0.7 and s.get("ring") is not False:
                warns.append(f"{w}: 「{f.names[f.lead[i]]}」 leads for only {(j - i) / f.fps:.1f} s at {i / f.fps:.1f} s, too short to read")
            i = j
    seen = [f.names[k] for k in dict.fromkeys(f.lead.tolist())]
    if len(seen) < 4 and end > 15:
        warns.append(f"only {len(seen)} states ever lead ({'、'.join(seen)}): the reading has no turn")
    never = [n for j, n in enumerate(f.names) if f.clean[:, j].max() < 8]
    if never:
        warns.append(f"states that never matter: {'、'.join(never)} (another word may serve the scene better)")
    if f.power.max() - f.power.min() < 35:
        warns.append("the intensity hardly moves over the film")
    return errs, warns


# ------------------------------------------------------------------ output

_F = None


def _start(root, doc):
    global _F
    cv2.setNumThreads(1)
    f = Film(Path(root), doc)
    _F = (f, name_tracks(f))


def _one(i, raw):
    f, names = _F
    return draw(f, names, i, np.frombuffer(raw, np.uint8).reshape(f.h, f.w, 3)).tobytes()


def make(root: Path, doc: dict, a, b, jobs: int) -> None:
    import watch as M
    import project as P
    f = Film(root, doc)
    clip = root / "media" / "clip.mp4"
    i0 = int(round((a or 0) * f.fps))
    i1 = min(f.n, int(round(b * f.fps))) if b else f.n
    part = i0 > 0 or i1 < f.n
    out = root / ("review/part.mp4" if part else "final.mp4")
    out.parent.mkdir(exist_ok=True)
    tmp = out.with_name(out.stem + ".part.mp4")
    W, H = f.page["size"]
    enc = subprocess.Popen(
        [need("ffmpeg"), "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", fps_str(probe(clip)["fps"]),
         "-i", "-", "-ss", f"{i0 / f.fps:.5f}", "-t", f"{(i1 - i0) / f.fps:.5f}", "-i", str(clip), "-map", "0:v", "-map", "1:a",
         "-vf", "scale=out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd,format=yuv420p",
         "-c:v", "libx264", "-preset", "medium", "-crf", "17", *THREADS, "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
         "-c:a", "aac", "-b:a", "192k", "-metadata", f"comment={P.AIGC_COMMENT}", "-movflags", "+faststart", str(tmp)],
        stdin=subprocess.PIPE)
    done = 0
    with ProcessPoolExecutor(jobs, initializer=_start, initargs=(str(root), doc)) as ex:
        wait = deque()
        for k, fr in enumerate(M.frames(clip, f.w, f.h, i0, i1 - i0, f.fps)):
            wait.append(ex.submit(_one, i0 + k, fr.tobytes()))
            if len(wait) >= jobs * 3:
                enc.stdin.write(wait.popleft().result())
                done += 1
                if done % 240 == 0:
                    print(f"  {done}/{i1 - i0} frames", flush=True)
        while wait:
            enc.stdin.write(wait.popleft().result())
            done += 1
    enc.stdin.close()
    if enc.wait() or done != i1 - i0:
        sys.exit(f"error: the film was not written ({done} of {i1 - i0} frames)")
    level = (doc.get("sound") or {}).get("loudness", -14)
    if level is not False and not part:
        print(P.level_sound(tmp, float(level)))
    tmp.replace(out)
    print(out)
    if not part:
        qa = {"frames": f.n, "seconds": round(f.n / f.fps, 2), "shots": []}
        for s in f.shots:
            on = np.isfinite(f.ring[s["f"]:s["g"], 0])
            lead = f.lead[s["f"]:s["g"]]
            row = {"from": s["from"], "to": s["to"], "who": s.get("who"), "ring_frames": int(on.sum()), "frames": len(on),
                   "region": s.get("_region"), "leads": [f.names[k] for k, p in zip(lead, np.r_[-1, lead[:-1]]) if k != p]}
            if s["_box"]:
                row["box_over_face"] = round(s["_over"], 3)
            c = f.change[s["f"]:s["g"]]
            if np.isfinite(c).any():
                row["change_max"] = round(float(np.nanmax(c)), 1)
            qa["shots"].append(row)
        (root / "review").mkdir(exist_ok=True)
        (root / "review" / "qa.json").write_text(json.dumps(qa, ensure_ascii=False, indent=1), encoding="utf-8")
        ts = sorted({0.5, *[(s["from"] + s["to"]) / 2 for s in f.shots], f.n / f.fps - 0.3})
        while len(ts) < 12:                                 # and the middles of the longest waits between them
            g = max(range(len(ts) - 1), key=lambda k: ts[k + 1] - ts[k])
            ts.insert(g + 1, (ts[g] + ts[g + 1]) / 2)
        if len(ts) > 18:
            ts = [ts[round(k * (len(ts) - 1) / 17)] for k in range(18)]
        grid(root / "final.mp4", ts, root / "preview.jpg", 6 if W < H else 3, 360 if W < H else 640)
        print(root / "preview.jpg")


def grab(video: Path, t: float, width: int) -> Image.Image:
    r = subprocess.run([need("ffmpeg"), "-nostdin", "-v", "error", "-threads", "4", "-ss", f"{max(0, t):.4f}", "-i", str(video), "-frames:v", "1",
                        "-vf", f"scale={width}:-2:flags=area", "-f", "image2pipe", "-c:v", "bmp", "-"], capture_output=True)
    import io
    return Image.open(io.BytesIO(r.stdout)).convert("RGB")


def grid(video, ts, out, cols, width):
    ims = [grab(video, t, width) for t in ts]
    w, h = ims[0].size
    s = Image.new("RGB", (cols * (w + 8), math.ceil(len(ims) / cols) * (h + 8)), (0, 0, 0))
    for k, m in enumerate(ims):
        s.paste(m, (k % cols * (w + 8) + 4, k // cols * (h + 8) + 4))
    s.save(out, quality=90)


def film_sheet(root: Path, a: float, b: float, every: int):
    v = root / "final.mp4"
    fps = float(probe(v)["fps"])
    ts = [(k + 0.3) / fps for k in range(int(round(a * fps)), int(round(b * fps)), every)][:48]
    wide = probe(v)["width"] > probe(v)["height"]
    out = root / "review" / f"sheet-{a:g}-{b:g}.jpg"
    ims = [grab(v, t, 640 if wide else 360) for t in ts]
    if not wide:
        ims = [m.crop((0, 0, 360, 380)) for m in ims]
    w, h = ims[0].size
    s = Image.new("RGB", (6 * (w + 6), math.ceil(len(ims) / 6) * (h + 6)))
    for k, m in enumerate(ims):
        ImageDraw.Draw(m).text((4, 2), f"{ts[k]:.2f}", font=font(18), fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
        s.paste(m, (k % 6 * (w + 6), k // 6 * (h + 6)))
    s.save(out, quality=88)
    print(out)


def stills(root: Path, doc: dict, ts):
    import watch as M
    f = Film(root, doc)
    names = name_tracks(f)
    (root / "review").mkdir(exist_ok=True)
    for t in ts:
        i = min(f.n - 1, max(0, int(round(t * f.fps))))
        fr = next(iter(M.frames(root / "media" / "clip.mp4", f.w, f.h, i, 1, f.fps)))
        out = root / "review" / f"still-{t:g}.jpg"
        Image.fromarray(draw(f, names, i, fr)).save(out, quality=93)
        print(out)


def track_sheets(root: Path, info: dict, data: dict):
    """The sheets the agent reads from: every shot with its faces named, then each face up close twice a second."""
    import watch as M
    fps, n, w, h = info["fps"], info["frames"], info["width"], info["height"]
    starts = [0, *info["cut_frames"], n]
    want = {}
    for a, b in zip(starts, starts[1:]):
        for k in range(max(1, min(8, round((b - a) / fps / 1.2)))):
            want[int(a + (k + .5) * (b - a) / max(1, min(8, round((b - a) / fps / 1.2))))] = a
    ids = [m["id"] for m in info["faces"]]
    near = {t: set(range(int(data[t + ".f"][0]), int(data[t + ".f"][-1]) + 1, max(1, int(fps / 2)))) for t in ids}
    shots, faces = [], {t: [] for t in ids}
    bn = info["blend_names"]
    show = [("眉压", ("browDownLeft", "browDownRight")), ("眉心抬", ("browInnerUp",)), ("眼睁", ("eyeWideLeft", "eyeWideRight")),
            ("眯眼", ("eyeSquintLeft", "eyeSquintRight")), ("张嘴", ("jawOpen",)), ("嘴角上", ("mouthSmileLeft", "mouthSmileRight")),
            ("嘴角下", ("mouthFrownLeft", "mouthFrownRight")), ("抿嘴", ("mouthPressLeft", "mouthPressRight"))]
    for i, fr in enumerate(M.frames(root / "media" / "clip.mp4", w, h)):
        if i in want:
            m = Image.fromarray(fr[:, :, ::-1]).resize((480, int(480 * h / w)))
            d = ImageDraw.Draw(m)
            for t in ids:
                k = np.flatnonzero(np.abs(data[t + ".f"] - i) <= 2)
                if len(k):
                    x, y, bw, bh = data[t + ".box"][k[0]][:4] * 480 / w
                    d.rectangle((x, y, x + bw, y + bh), outline=(255, 210, 60), width=2)
                    d.text((x, y - 22), t, font=font(20), fill=(255, 210, 60), stroke_width=2, stroke_fill=(0, 0, 0))
            d.text((6, 4), f"{i / fps:.2f}s" + ("  新镜头" if want[i] == i or i - want[i] < fps else ""), font=font(20), fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
            shots.append(m)
        for t in ids:
            if i in near[t]:
                k = int(np.argmin(np.abs(data[t + ".f"] - i)))
                x, y, bw, bh = data[t + ".box"][k][:4]
                r = max(bw, bh) * 0.75
                cx, cy = x + bw / 2, y + bh / 2
                m = Image.fromarray(fr[:, :, ::-1]).crop((int(cx - r), int(cy - r), int(cx + r), int(cy + r))).resize((330, 330))
                c = Image.new("RGB", (330, 400), (20, 18, 16))
                c.paste(m, (0, 0))
                d = ImageDraw.Draw(c)
                d.text((6, 4), f"{i / fps:.2f}s", font=font(22), fill=(255, 210, 60), stroke_width=2, stroke_fill=(0, 0, 0))
                if data[t + ".has"][k]:
                    v = [(nm, max(data[t + ".blend"][k][bn.index(q_)] for q_ in q)) for nm, q in show if q[0] in bn]
                    v = sorted(v, key=lambda e: -e[1])[:4]
                    for u, (nm, z) in enumerate(v):
                        d.text((8 + 160 * (u % 2), 338 + 28 * (u // 2)), f"{nm} {z * 100:.0f}", font=font(20), fill=(230, 224, 214))
                faces[t].append(c)

    def sheet(ims, cols, out):
        a, b = ims[0].size
        s = Image.new("RGB", (cols * (a + 6), math.ceil(len(ims) / cols) * (b + 6)))
        for k, m in enumerate(ims):
            s.paste(m, (k % cols * (a + 6), k // cols * (b + 6)))
        s.save(out, quality=88)
    if shots:
        sheet(shots, 4, root / "track" / "shots.jpg")
    for t, ims in faces.items():
        if ims:
            sheet(ims[:48], 6, root / "track" / f"face-{t}.jpg")
