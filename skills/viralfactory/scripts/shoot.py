#!/usr/bin/env python3
"""照着拍 (shoot-along): a live-action template learned from a reference video. The user films the shots on a
phone; this edits their clips to the template: each clip trimmed to its best stretch, fitted to its shot with a
small speed change, cut on the music's beats, the template's words laid on top as a layer of their own, the
template's music under it. The film is then made by the explainer engine (`vf make`), so the editor, the
export and the loudness work as for every other film. No generation model; free and local.

  shoot.py study VIDEO -o DIR [--sizes 近,近,中…]
                       the live-action measurements of a reference, beside `vf skill study` (run first, same DIR):
                       per shot its camera support and move (from the motion between frames), how much moves,
                       how sharp it is; the motion over the whole video; the music's tempo and beats and how the
                       cuts sit on them; the text layers (place, size, colour). DIR/shoot.md, shoot.json, motion.jpg.
                       --sizes: the shot sizes read off the sheets (远 全 中 近 特写), one per shot
  shoot.py beats AUDIO [--json]   a piece's tempo and beat times
  shoot.py card REF [-o FILE.jpg] [--html FILE.html]
                       the shooting card: numbered shots, each with a drawn pictogram of its shot size and how the
                       phone is held, its length, what to film, the action and a tip. REF: a skill (id or folder)
                       or a project made with one (its shots marked as filmed or still missing)
  shoot.py fit DIR [CLIPS…] [--skill REF] [--map FILE] [--order name|look] [--text ID=TEXT]… [--title T]
               [--credits FILE]
                       the user's clips into the template: DIR/explainer.json (one shot per template shot: the clip,
                       its in-point, its speed; a placeholder for a shot not filmed), DIR/status.md (what is missing
                       or too short), DIR/media/shoot/fit.json and match.jpg. Then `vf make DIR`.

How clips are matched to shots:
  - by name (default): the clips sorted by their file names. As many clips as shots: one each. As many as the
    template's setups (机位): each clip is one setup filmed in one take, cut into that setup's shots. Otherwise
    one each in order, the rest left as placeholders.
  - --map FILE: what goes where, one per line or a JSON object: `s03 = 2` (clip 2), `s05 = 4@3.5` (from 3.5 s),
    `A = 1` (setup A, one take), `s12-s17 = 5` (a run of shots from one take). Clips by their number in
    `vf mine DIR`, or by file name.
  - --order look: the clips measured (still or handheld, how much moves) and matched to the setups' way of
    filming; writes DIR/media/shoot/match.jpg and status.md with a map to confirm (or correct) and pass back
    with --map.

How a clip is fitted: each moment of the clip is scored by how much moves in it (action), how sharp it is and how
steady the phone is; the first 0.3 s (the tap on record), the last 0.15 s and dark or letterboxed frames count
against it. A clip much longer than its shot keeps its best stretch at its own speed, or, when one distinct action
(a pour, a cut) is a little longer than the shot, that whole action played up to 1.5× fast; one about as long as
the shot plays whole at 0.8–1.5×; a shorter one plays at 0.8× and its shot is cut to the beats it fills. A take
covering several shots gives each its own stretch, in order (the jumps between them are the template's jump
cuts); a shot also named on its own in the map (`s08 = 1@36`) takes that moment, and the take's other shots
keep their order around it. Cuts land on the music's beats, each on the frame nearest its beat: shot lengths
are counted in beats of the piece the film plays.

The ideas of grouping shots into setups (place, shot size, camera support), of fitting filmed clips into a
template's shots with a limited speed change, and of placeholders with a status list come from rea-video
(Apache-2.0, https://github.com/JuneYaooo/rea-video: rea_video/production.py, rea_video/remake.py); the code is our own.

Python 3 with numpy, and ffmpeg. The card needs Node and a Chrome (runners/render_html).
"""
from __future__ import annotations

import argparse
import html
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

try:
    import numpy as np
except ImportError:              # numpy lives in the study environment when the system Python has none
    py = os.environ.get("VF_STUDY_PYTHON")
    if py and Path(py).is_file() and Path(sys.executable).resolve() != Path(py).resolve():
        os.execv(py, [py, *sys.argv])
    sys.exit("error: shoot.py needs numpy (pip install numpy, or `vf setup --install --study`)")

HERE = Path(__file__).resolve().parent
VF = HERE.parent
sys.path.insert(0, str(HERE))
RENDER = VF / "runners" / "render_html" / "render.cjs"
THREADS = os.environ.get("VF_FFMPEG_THREADS", "4")

MIN_SPEED, MAX_SPEED = 0.8, 1.5      # how far a clip's speed may move to fit its shot; past that it is trimmed
ROLL_IN, ROLL_OUT = 0.3, 0.15        # the tap on record and the reach for stop: kept out of a stretch when possible
STEP = 0.1                           # seconds between the moments a clip is measured at
SIZES = ("远景", "全景", "中景", "近景", "特写")
SIZE_WORD = {"远": "远景", "全": "全景", "中": "中景", "近": "近景", "特": "特写", "特写": "特写",
             "wide": "远景", "full": "全景", "medium": "中景", "close": "近景", "closeup": "特写"}
SUPPORT_ZH = {"tripod": "三脚架/支架固定", "handheld": "手持", "selfie": "自拍（前置镜头）", "overhead": "俯拍支架",
              "gimbal": "稳定器"}
MOVE_ZH = {"static": "固定", "pan": "摇/移", "push": "推近", "pull": "拉远", "follow": "跟拍", "handheld": "手持晃动"}


# ---------------------------------------------------------------- reading media

def probe(path: Path) -> dict:
    """Duration, the picture's size as shown (a phone's rotation applied) and frame rate."""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height,r_frame_rate:stream_side_data=rotation:stream_tags=rotate:format=duration",
                        "-of", "json", str(path)], capture_output=True, text=True)
    try:
        d = json.loads(r.stdout or "{}")
        st = (d.get("streams") or [{}])[0]
        w, h = int(st["width"]), int(st["height"])
    except (ValueError, KeyError, IndexError):
        raise SystemExit(f"error: cannot read {path}")
    rot = 0
    for sd in st.get("side_data_list") or []:
        if "rotation" in sd:
            rot = int(float(sd["rotation"]))
    rot = rot or int(float((st.get("tags") or {}).get("rotate", 0) or 0))
    if abs(rot) % 180 == 90:
        w, h = h, w
    num, _, den = str(st.get("r_frame_rate", "30/1")).partition("/")
    fps = float(num) / float(den or 1) if float(den or 1) else 30.0
    audio = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=index", "-of", "csv=p=0",
                            str(path)], capture_output=True, text=True).stdout.strip() != ""
    return {"duration": float((d.get("format") or {}).get("duration") or 0), "w": w, "h": h, "fps": fps, "audio": audio}


def gray_frames(path: Path, fps: float = 10.0, width: int = 160, start: float = 0.0, dur: float | None = None,
                info: dict | None = None) -> np.ndarray:
    """The clip as small grey frames (n, h, w) uint8, `fps` a second."""
    info = info or probe(path)
    h = max(2, int(round(width * info["h"] / max(1, info["w"]) / 2)) * 2)
    cmd = ["ffmpeg", "-v", "error", "-threads", THREADS]
    if start > 0:
        cmd += ["-ss", f"{start:.3f}"]
    cmd += ["-i", str(path)]
    if dur:
        cmd += ["-t", f"{dur:.3f}"]
    cmd += ["-an", "-vf", (f"fps={fps}," if fps else "") + f"scale={width}:{h}:flags=area,format=gray", "-f", "rawvideo",
            "-pix_fmt", "gray", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    n = len(raw) // (width * h)
    return np.frombuffer(raw[:n * width * h], np.uint8).reshape(n, h, width)


def audio_mono(path: Path, sr: int = 22050, start: float = 0.0, dur: float | None = None) -> np.ndarray:
    cmd = ["ffmpeg", "-v", "error", "-threads", THREADS] + (["-ss", f"{start:.3f}"] if start > 0 else []) + ["-i", str(path)]
    cmd += (["-t", f"{dur:.3f}"] if dur else []) + ["-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    return np.frombuffer(raw[:len(raw) // 4 * 4], np.float32).copy()


# ---------------------------------------------------------------- motion, sharpness, the camera

def _shift(a: np.ndarray, b: np.ndarray) -> tuple[float, float, float]:
    """How far the picture moved from a to b (dx, dy in pixels; + right, down), by phase correlation, and how sure."""
    win = np.outer(np.hanning(a.shape[0]), np.hanning(a.shape[1])).astype(np.float32)
    fa, fb = np.fft.fft2((a - a.mean()) * win), np.fft.fft2((b - b.mean()) * win)
    r = fb * np.conj(fa)
    r /= np.abs(r) + 1e-6
    c = np.fft.ifft2(r).real
    y, x = np.unravel_index(int(np.argmax(c)), c.shape)
    peak = float(c[y, x])
    h, w = c.shape

    def sub(m1, m0, p1):        # a parabola through the peak and its neighbours: a fraction of a pixel
        d = m1 - 2 * m0 + p1
        return 0.0 if abs(d) < 1e-9 else 0.5 * (m1 - p1) / d
    dy = y + sub(c[(y - 1) % h, x], c[y, x], c[(y + 1) % h, x])
    dx = x + sub(c[y, (x - 1) % w], c[y, x], c[y, (x + 1) % w])
    dy = dy - h if dy > h / 2 else dy
    dx = dx - w if dx > w / 2 else dx
    return float(dx), float(dy), peak


def camera_steps(fr: np.ndarray) -> np.ndarray:
    """For each pair of frames: [dx, dy, zoom, energy, sharpness] (dx, dy, zoom as shares of the width a frame;
    energy: how much the picture changed, 0–1). The camera's move is read from the four corners (the subject,
    usually in the middle, moves by itself), its zoom from how the corners spread apart."""
    n, h, w = fr.shape
    out = np.zeros((n, 5), np.float32)
    bh, bw = int(h * 0.42), int(w * 0.42)
    corners = [(0, 0, -1, -1), (0, w - bw, 1, -1), (h - bh, 0, -1, 1), (h - bh, w - bw, 1, 1)]
    f = fr.astype(np.float32)
    for i in range(n):
        g = f[i]
        lap = 4 * g[1:-1, 1:-1] - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]
        out[i, 4] = float(lap.var())
        if i == 0:
            continue
        a = f[i - 1]
        out[i, 3] = float(np.abs(g - a).mean()) / 255.0
        sh = []
        for y0, x0, sx, sy in corners:
            dx, dy, _ = _shift(a[y0:y0 + bh, x0:x0 + bw], g[y0:y0 + bh, x0:x0 + bw])
            sh.append((dx, dy, sx, sy))
        dxs, dys = [s[0] for s in sh], [s[1] for s in sh]
        # the camera: the two corners that moved least (hands and the subject reach into one or two corners; a
        # pan or a shaking hand moves all four)
        calm = sorted(range(4), key=lambda j: math.hypot(dxs[j], dys[j]))[:2]
        out[i, 0] = float(np.mean([dxs[j] for j in calm])) / w
        out[i, 1] = float(np.mean([dys[j] for j in calm])) / w
        # spreading apart (each corner moving away from the middle) is a push-in
        out[i, 2] = float(np.mean([(s[0] - np.median(dxs)) * s[2] + (s[1] - np.median(dys)) * s[3] for s in sh])) / w
    return out


def camera_of(steps: np.ndarray, fps: float) -> dict:
    """How the camera was held and moved over a run of frame steps (from camera_steps)."""
    if len(steps) < 4:
        return {"support": "tripod", "move": "static", "pan_s": 0.0, "zoom_s": 0.0, "shake": 0.0, "steady": 0.0,
                "energy": round(float(np.mean(steps[1:, 3])), 4) if len(steps) > 1 else 0.0, "measured": False}
    dx, dy, z, e = steps[1:, 0], steps[1:, 1], steps[1:, 2], steps[1:, 3]
    mv = np.hypot(dx, dy)
    k = np.ones(3) / 3
    smooth_x, smooth_y = np.convolve(dx, k, "same"), np.convolve(dy, k, "same")
    shake = float(np.median(np.hypot(dx - smooth_x, dy - smooth_y)))     # the jitter of a hand, share of width a step
    pan = float(abs(np.mean(dx)) + abs(np.mean(dy))) * fps               # a steady drift, share of the width a second
    zoom = float(np.mean(z)) * fps
    steady = float(np.median(mv))
    support = "tripod" if steady < 0.0015 and shake < 0.0012 else "handheld"
    move = "static"
    if abs(zoom) > 0.02 and support == "handheld":     # on a stand the corners only "spread" when hands cross them
        move = "push" if zoom > 0 else "pull"
    elif pan > 0.04:
        move = "pan"
    elif support == "handheld":
        move = "handheld"
    return {"support": support, "move": move, "pan_s": round(pan, 4), "zoom_s": round(zoom, 4),
            "shake": round(shake * 1000, 2), "steady": round(steady * 1000, 2), "energy": round(float(np.mean(e)), 4)}


# ---------------------------------------------------------------- the music's beats

def onset_envelope(y: np.ndarray, sr: int, hop: int = 512, n_fft: int = 2048) -> tuple[np.ndarray, float]:
    """Spectral flux: how much new sound starts at each moment (hop / sr seconds apart)."""
    if len(y) < n_fft:
        return np.zeros(1), sr / hop
    n = 1 + (len(y) - n_fft) // hop
    idx = np.arange(n_fft)[None, :] + hop * np.arange(n)[:, None]
    spec = np.abs(np.fft.rfft(y[idx] * np.hanning(n_fft).astype(np.float32), axis=1))
    spec = np.log1p(100 * spec[:, :n_fft // 4])          # up to about 5.5 kHz, where the drums and the chords are
    flux = np.maximum(0, np.diff(spec, axis=0)).sum(axis=1)
    flux = np.concatenate([[0], flux])
    win = max(1, int(0.5 * sr / hop))
    flux = np.maximum(0, flux - np.convolve(flux, np.ones(win) / win, "same"))
    sd = flux.std()
    return (flux / sd if sd > 0 else flux), sr / hop


def tempo_of(env: np.ndarray, fr: float, lo: float = 60, hi: float = 190) -> float:
    """Beats a minute: the strongest periodicity of the onsets, leaning to about 120 (a log-normal prior)."""
    e = env - env.mean()
    ac = np.correlate(e, e, "full")[len(e) - 1:]
    best, bpm = -1e18, 120.0
    for lag in range(max(1, int(fr * 60 / hi)), min(len(ac) - 1, int(fr * 60 / lo)) + 1):
        b = 60 * fr / lag
        # a beat also lines up with its double: give the lag credit for the onsets at twice it
        v = ac[lag] + 0.5 * (ac[2 * lag] if 2 * lag < len(ac) else 0)
        v *= math.exp(-0.5 * (math.log2(b / 120) / 0.9) ** 2)
        if v > best:
            best, bpm = v, b
    return float(bpm)


def track_beats(env: np.ndarray, fr: float, bpm: float, tight: float = 100.0) -> np.ndarray:
    """Beat times (s) by dynamic programming (Ellis 2007): beats on strong onsets, spaced close to the tempo."""
    period = 60 * fr / bpm
    n = len(env)
    score, back = env.astype(np.float64).copy(), -np.ones(n, int)
    lo, hi = int(round(period / 2)), int(round(period * 2))
    for t in range(n):
        a, b = max(0, t - hi), t - lo
        if b <= a:
            continue
        prev = np.arange(a, b)
        cand = score[prev] - tight * np.log((t - prev) / period) ** 2
        k = int(np.argmax(cand))
        score[t] += cand[k]
        back[t] = prev[k]
    last = n - 1 - int(np.argmax(score[::-1][:int(period) + 1])) if n else 0
    beats = []
    while last >= 0:
        beats.append(last)
        last = back[last]
    return np.array(beats[::-1], float) / fr


def beats_of(path: Path, start: float = 0.0, dur: float | None = None) -> dict:
    y = audio_mono(path, start=start, dur=dur)
    env, fr = onset_envelope(y, 22050)
    if len(env) < 10 or not env.any():
        return {"bpm": None, "beats": [], "period": None}
    bpm = tempo_of(env, fr)
    bt = track_beats(env, fr, bpm)
    period = float(np.median(np.diff(bt))) if len(bt) > 2 else 60 / bpm
    return {"bpm": round(60 / period, 2), "beats": [round(float(x) + start, 3) for x in bt], "period": round(period, 4),
            "strength": [round(float(env[min(len(env) - 1, int(x * fr))]), 2) for x in bt]}


def on_beat(cuts: list[float], beats: list[float], period: float, tol: float = 0.07) -> dict:
    """How the cuts sit on the beats: the share within `tol` s of a beat (and of a half beat), against chance."""
    if not cuts or not beats:
        return {}
    b = np.array(beats)
    half = np.sort(np.concatenate([b, b[:-1] + np.diff(b) / 2]))
    off = [float(np.min(np.abs(b - c))) for c in cuts]
    off_h = [float(np.min(np.abs(half - c))) for c in cuts]
    return {"cuts": len(cuts), "on_beat": round(sum(o <= tol for o in off) / len(cuts), 3),
            "on_half_beat": round(sum(o <= tol for o in off_h) / len(cuts), 3),
            "chance": round(min(1.0, 2 * tol / period), 3), "chance_half": round(min(1.0, 4 * tol / period), 3),
            "median_offset": round(float(np.median(off)), 3)}


# ---------------------------------------------------------------- study: a reference's live-action form

def _chart(path: Path, t: np.ndarray, e: np.ndarray, cuts: list[float], beats: list[float], dur: float) -> None:
    """motion.jpg: the motion over time (white), cuts (red), beats (blue ticks)."""
    W, H = 1600, 360
    img = np.full((H, W, 3), 18, np.uint8)
    x = lambda s: int(min(W - 1, max(0, s / max(dur, 1e-6) * (W - 1))))
    for bt in beats:
        img[H - 40:H - 10, x(bt)] = (90, 150, 255)
    top = float(np.percentile(e, 98)) or 1.0
    prev = None
    for ti, ei in zip(t, e):
        px, py = x(ti), int(H - 50 - min(1.0, ei / top) * (H - 80))
        if prev:
            for k in range(min(prev[0], px), max(prev[0], px) + 1):
                lo, hi = sorted((prev[1], py))
                img[lo:hi + 1, k] = 235
        prev = (px, py)
    for c in cuts:
        img[10:H - 45, x(c)] = (230, 60, 60)
    ppm = path.with_suffix(".ppm")
    ppm.write_bytes(f"P6 {W} {H} 255\n".encode() + img.tobytes())
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(ppm), "-q:v", "3", str(path)], check=True)
    ppm.unlink()


def study(video: Path, out: Path, sizes: list[str] | None = None) -> dict:
    sj = out / "study.json"
    if not sj.is_file():
        subprocess.run([sys.executable, str(HERE / "skills.py"), "study", str(video), "-o", str(out)], check=True)
    st = json.loads(sj.read_text(encoding="utf-8"))
    info = probe(video)
    fps = 10.0
    fr = gray_frames(video, fps=fps, width=160, info=info)
    steps = camera_steps(fr)
    t = np.arange(len(steps)) / fps
    shots = st["shots"]
    cuts = [s["start"] for s in shots[1:]]
    bt = beats_of(video) if info["audio"] else {"bpm": None, "beats": [], "period": None}
    rows = []
    for k, s in enumerate(shots):
        a, b = int(math.ceil(s["start"] * fps)) + 1, int(s["end"] * fps)   # steps inside the shot (none across a cut)
        cam = camera_of(steps[a:b], fps)
        seg = steps[a:b] if b > a else steps[max(0, a - 1):a + 1]
        beats_n = (s["end"] - s["start"]) / bt["period"] if bt.get("period") else None
        rows.append({"id": s["id"], "start": s["start"], "end": s["end"], "length": round(s["end"] - s["start"], 2),
                     "beats": round(beats_n, 2) if beats_n else None, **cam,
                     "sharpness": round(float(np.median(seg[:, 4])) if len(seg) else 0, 1),
                     "size": (SIZE_WORD.get(sizes[k], sizes[k]) if sizes and k < len(sizes) else None)})
    mj = out / "media.json"
    layers = []
    if mj.is_file():
        media = json.loads(mj.read_text(encoding="utf-8"))
        for c in (media.get("text") or {}).get("cues") or []:
            if c.get("kind") == "subtitle":
                continue
            x0, y0, x1, y1 = c["box"]
            over = [r["id"] for r in rows if r["start"] < c["end"] - 0.05 and r["end"] > c["start"] + 0.05]
            layers.append({"text": c["text"], "start": c["start"], "end": c["end"], "x": round((x0 + x1) / 2, 3),
                           "y": round((y0 + y1) / 2, 3), "size": c.get("em"), "color": (c.get("style") or {}).get("fill"),
                           "behind": (c.get("style") or {}).get("behind"), "kind": c.get("kind"),
                           "shots": f"{over[0]}–{over[-1]}" if over else ""})
    sup = {}
    for r in rows:
        sup[r["support"]] = sup.get(r["support"], 0) + r["length"]
    doc = {"schema": "vf-shoot-study/1", "video": str(video), "duration": info["duration"], "fps": fps,
           "shots": rows, "support_seconds": {k: round(v, 2) for k, v in sup.items()},
           "music": {k: bt.get(k) for k in ("bpm", "period", "beats")},
           "cuts_on_beat": on_beat(cuts, bt.get("beats") or [], bt.get("period") or 0.5) if bt.get("beats") else {},
           "motion": {"t": [round(float(x), 2) for x in t], "energy": [round(float(x), 4) for x in steps[:, 3]]},
           "text_layers": layers}
    (out / "shoot.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    _chart(out / "motion.jpg", t, steps[:, 3], cuts, bt.get("beats") or [], info["duration"])
    write_study_md(out, doc)
    return doc


def write_study_md(out: Path, d: dict) -> None:
    rows = d["shots"]
    lens = sorted(r["length"] for r in rows)
    m = d["music"]
    cb = d["cuts_on_beat"]
    tot = sum(r["length"] for r in rows) or 1
    L = ["# Live-action study (shoot.py)", "",
         "Measured beside `study.md`: read it with the sheets. Numbers are evidence; where they and the frames disagree, "
         "the frames win (write it in notes.md).", "",
         f"- {len(rows)} shots, median {lens[len(lens) // 2]:.2f} s (shortest {lens[0]:.2f}, longest {lens[-1]:.2f})",
         "- camera support (by the motion of the frame's corners): " + ", ".join(
             f"{SUPPORT_ZH.get(k, k)} {v / tot:.0%}" for k, v in sorted(d["support_seconds"].items(), key=lambda kv: -kv[1])),
         f"- music: {m['bpm']} beats a minute (a beat every {m['period']} s); {len(m.get('beats') or [])} beats found"
         if m.get("bpm") else "- music: no beat found",
         (f"- cuts on the beat: {cb['on_beat']:.0%} within 0.07 s of a beat (chance {cb['chance']:.0%}), "
          f"{cb['on_half_beat']:.0%} on a half beat (chance {cb['chance_half']:.0%}); median offset {cb['median_offset']} s. "
          "The beats are found in the mixed sound (voice, sounds and music), so a voice over the music blurs them."
          if cb else "- cuts on the beat: not measured"),
         "- `motion.jpg`: how much the picture changes over time (white), the cuts (red), the beats (blue).", "",
         "## Shots", "",
         "| shot | time (s) | length | beats | size (by eye) | support | move | motion | steady / shake (‰ of width a step) | sharpness |",
         "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in rows:
        L.append(f"| {r['id']} | {r['start']:.2f}–{r['end']:.2f} | {r['length']:.2f} | {r['beats'] or ''} | {r['size'] or '?'} | "
                 f"{SUPPORT_ZH.get(r['support'], r['support'])} | {MOVE_ZH.get(r['move'], r['move'])} | {r['energy']:.3f} | "
                 f"{r['steady']} / {r['shake']} | {r['sharpness']} |")
    L += ["", "## Text layers (words that are not subtitles)", "",
          "Place is the centre (shares of the frame), size a share of the frame's short side; the colours are the letters' "
          "and what is behind them. These become the template's `texts`, laid over the footage, never into it.", "",
          "| words | time (s) | shots | x, y | size | colour | behind |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for x in d["text_layers"]:
        L.append(f"| {x['text']} | {x['start']:.1f}–{x['end']:.1f} | {x['shots']} | {x['x']}, {x['y']} | {x['size']} | "
                 f"{x['color']} | {x['behind']} |")
    (out / "shoot.md").write_text("\n".join(L) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- the template

def skill_of(ref: str) -> dict:
    import skills as K
    return K.resolve(ref)


def template_of(s: dict) -> dict:
    t = s.get("shoot")
    if not t or not t.get("shots"):
        raise SystemExit(f"error: skill {s.get('id')} has no shoot template (skill.json \"shoot\")")
    return t


def setups_order(tpl: dict) -> list[str]:
    seen = []
    for sh in tpl["shots"]:
        if sh.get("setup") and sh["setup"] not in seen:
            seen.append(sh["setup"])
    return seen


def shot_seconds(tpl: dict, sh: dict) -> float:
    return float(sh.get("beats", 2)) * 60.0 / float(tpl.get("bpm") or 120)


# ---------------------------------------------------------------- the shooting card

_P = "#4a4f5c"
PERSON_AT = {   # a person as the phone's frame shows them at each shot size (on a 100 x 178 portrait frame)
    "远景": (f"<rect x='0' y='120' width='100' height='58' fill='#cfc6b6'/><g fill='{_P}'><circle cx='50' cy='103' r='4'/>"
           f"<rect x='46' y='108' width='8' height='14' rx='3'/><rect x='46' y='121' width='3' height='9'/><rect x='51' y='121' width='3' height='9'/></g>"),
    "全景": (f"<g fill='{_P}'><circle cx='50' cy='34' r='10'/><rect x='38' y='46' width='24' height='58' rx='9'/>"
           f"<rect x='40' y='100' width='8' height='58' rx='3'/><rect x='52' y='100' width='8' height='58' rx='3'/>"
           f"<rect x='30' y='50' width='7' height='44' rx='3'/><rect x='63' y='50' width='7' height='44' rx='3'/></g>"),
    "中景": (f"<g fill='{_P}'><circle cx='50' cy='52' r='19'/><path d='M14 120 Q14 80 50 80 Q86 80 86 120 L88 178 L12 178 Z'/></g>"),
    "近景": (f"<g fill='{_P}'><circle cx='50' cy='70' r='29'/><path d='M0 150 Q4 112 50 112 Q96 112 100 150 L100 178 L0 178 Z'/></g>"),
    "特写": (f"<g fill='{_P}'><circle cx='50' cy='92' r='52'/></g><g fill='#e9e4da'><circle cx='32' cy='86' r='5'/><circle cx='68' cy='86' r='5'/>"
           f"<rect x='38' y='118' width='24' height='5' rx='2'/></g>"),
}


def pictogram(sh: dict, setup: dict | None = None) -> str:
    """A drawn picture of the shot: the phone's frame with what fills it at this shot size, and how it is held."""
    size = SIZE_WORD.get(sh.get("size", ""), sh.get("size") or "中景")
    subj = sh.get("subject", "person")
    # the subject drawn on a 100 x 178 portrait frame: bigger as the shot gets closer
    inner = ""
    if subj in ("hands", "object", "food"):
        # a bowl, with a hand reaching in (hands at work), scaled by the shot size
        sc = {"远景": 0.35, "全景": 0.5, "中景": 0.7, "近景": 1.0, "特写": 1.45}.get(size, 0.8)
        inner = (f"<g transform='translate(50 112) scale({sc}) translate(-50 -112)'>"
                 "<ellipse cx='50' cy='126' rx='40' ry='9' fill='#cdb79a'/>"
                 "<path d='M12 112 Q50 150 88 112 Z' fill='#f2efe8' stroke='#9a8a74' stroke-width='2'/>"
                 "<circle cx='40' cy='108' r='7' fill='#e7b04a'/><circle cx='55' cy='106' r='6' fill='#7fb069'/><circle cx='64' cy='110' r='5' fill='#d9634f'/>"
                 + ("<path d='M70 60 q8 -6 14 4 l-6 40 q-4 8 -12 2 l-6 -30 z' fill='#e9b99a' stroke='#b98463' stroke-width='1.5'/>"
                    if subj == "hands" else "") + "</g>")
        if sh.get("face"):
            inner = (f"<g transform='translate(50 40) scale({sc * 0.8}) translate(-50 -40)'><circle cx='50' cy='40' r='18' fill='#4a4f5c'/>"
                     "<path d='M22 78 Q50 52 78 78 L80 100 L20 100 Z' fill='#4a4f5c'/></g>") + inner
    else:
        inner = PERSON_AT.get(size, PERSON_AT["中景"])
    frame = (f"<svg viewBox='0 0 100 178' width='86' height='153'><defs><clipPath id='c{sh['id']}'><rect x='2' y='2' width='96' height='174' rx='9'/></clipPath></defs>"
             f"<rect x='2' y='2' width='96' height='174' rx='9' fill='#e9e4da'/>"
             f"<g clip-path='url(#c{sh['id']})'>{inner}</g>"
             f"<rect x='2' y='2' width='96' height='174' rx='9' fill='none' stroke='#22252c' stroke-width='3'/></svg>")
    support = sh.get("support") or (setup or {}).get("support") or "tripod"
    move = sh.get("move", "static")
    return frame + support_icon(support) + move_icon(move)


def support_icon(kind: str) -> str:
    c = "#22252c"
    body = {
        "tripod": (f"<rect x='34' y='8' width='32' height='20' rx='4' fill='{c}'/><line x1='50' y1='28' x2='50' y2='44' stroke='{c}' stroke-width='4'/>"
                   f"<line x1='50' y1='44' x2='30' y2='86' stroke='{c}' stroke-width='4'/><line x1='50' y1='44' x2='70' y2='86' stroke='{c}' stroke-width='4'/>"
                   f"<line x1='50' y1='44' x2='50' y2='86' stroke='{c}' stroke-width='4'/>"),
        "handheld": (f"<rect x='38' y='6' width='26' height='44' rx='5' fill='{c}'/>"
                     f"<path d='M28 40 q-2 30 22 46 h18 q8 -18 2 -38 l-8 -6 v10 l-6 -2 v-14 z' fill='#e9b99a' stroke='#b98463' stroke-width='2'/>"),
        "selfie": (f"<circle cx='34' cy='30' r='12' fill='#4a4f5c'/><path d='M14 70 Q34 44 54 70 Z' fill='#4a4f5c'/>"
                   f"<rect x='66' y='18' width='18' height='32' rx='4' fill='{c}'/><path d='M54 58 L72 46' stroke='#e9b99a' stroke-width='6' stroke-linecap='round'/>"
                   f"<path d='M62 32 l-10 0' stroke='#d9485f' stroke-width='3' marker-end='none'/>"),
        "overhead": (f"<rect x='34' y='8' width='32' height='14' rx='3' fill='{c}'/><line x1='50' y1='22' x2='50' y2='30' stroke='{c}' stroke-width='3'/>"
                     f"<path d='M50 30 L36 70 M50 30 L64 70' stroke='#d9485f' stroke-width='2' stroke-dasharray='4 3'/>"
                     f"<rect x='18' y='72' width='64' height='12' rx='3' fill='#cdb79a'/>"),
        "gimbal": (f"<rect x='38' y='6' width='26' height='18' rx='3' fill='{c}'/><path d='M51 24 v10 h-12 v12' stroke='{c}' stroke-width='4' fill='none'/>"
                   f"<rect x='33' y='46' width='12' height='38' rx='5' fill='{c}'/>"),
    }.get(kind, "")
    label = SUPPORT_ZH.get(kind, kind)
    return (f"<div class='ic'><svg viewBox='0 0 100 92' width='70' height='64'>{body}</svg>"
            f"<span>{html.escape(label.split('（')[0].split('/')[0])}</span></div>")


def move_icon(kind: str) -> str:
    c = "#d9485f"
    body = {
        "static": "<rect x='30' y='30' width='40' height='30' rx='4' fill='none' stroke='#22252c' stroke-width='4'/><circle cx='50' cy='45' r='4' fill='#22252c'/>",
        "pan": f"<path d='M14 46 H86 M72 34 L86 46 L72 58 M28 34 L14 46 L28 58' stroke='{c}' stroke-width='6' fill='none' stroke-linecap='round'/>",
        "push": f"<rect x='18' y='18' width='64' height='54' rx='4' fill='none' stroke='#22252c' stroke-width='3'/><rect x='36' y='33' width='28' height='24' rx='3' fill='none' stroke='{c}' stroke-width='5'/><path d='M22 22 L34 31 M78 22 L66 31 M22 68 L34 59 M78 68 L66 59' stroke='{c}' stroke-width='3'/>",
        "pull": f"<rect x='36' y='33' width='28' height='24' rx='3' fill='none' stroke='#22252c' stroke-width='3'/><rect x='18' y='18' width='64' height='54' rx='4' fill='none' stroke='{c}' stroke-width='5'/>",
        "follow": f"<circle cx='34' cy='46' r='10' fill='#4a4f5c'/><path d='M50 46 H86 M74 36 L86 46 L74 56' stroke='{c}' stroke-width='6' fill='none' stroke-linecap='round'/>",
        "handheld": f"<path d='M14 50 q10 -14 20 0 t20 0 t20 0 t14 -4' stroke='{c}' stroke-width='5' fill='none'/>",
    }.get(kind, "")
    return (f"<div class='ic'><svg viewBox='0 0 100 92' width='70' height='64'>{body}</svg>"
            f"<span>{html.escape(MOVE_ZH.get(kind, kind))}</span></div>")


CARD_CSS = """
*{box-sizing:border-box;margin:0;padding:0}
body{width:%(W)dpx;background:#f4f1ea;font-family:"Noto Sans CJK SC","PingFang SC","Microsoft YaHei",sans-serif;color:#22252c}
.head{padding:44px 48px 26px;background:#22252c;color:#f4f1ea}
.head h1{font-size:54px;font-weight:900;letter-spacing:.02em}
.head .sub{font-size:25px;opacity:.82;margin-top:10px;line-height:1.45}
.facts{display:flex;gap:12px;flex-wrap:wrap;margin-top:20px}
.facts span{background:#3a3f4b;border-radius:10px;padding:7px 16px;font-size:23px}
.setups{padding:22px 48px 8px;display:flex;flex-direction:column;gap:12px}
.setup{background:#fff;border-radius:16px;padding:16px 22px;border-left:10px solid var(--c);font-size:23px;line-height:1.45}
.setup b{font-size:27px}
.beat{padding:22px 48px 6px;font-size:28px;font-weight:900;color:#6b5f4f;display:flex;align-items:baseline;gap:14px}
.beat small{font-size:21px;font-weight:400;color:#8b8172}
.row{margin:10px 48px;background:#fff;border-radius:18px;display:flex;gap:16px;padding:14px 18px;align-items:center;position:relative}
.row.done{opacity:.55}
.row .n{width:62px;height:62px;border-radius:50%%;background:var(--c);color:#fff;font-size:30px;font-weight:900;display:flex;
  align-items:center;justify-content:center;flex:none}
.row .pics{display:flex;align-items:center;gap:4px;flex:none}
.ic{display:flex;flex-direction:column;align-items:center;font-size:17px;color:#55504a;width:72px}
.ic span{white-space:nowrap}
.row .txt{flex:1;min-width:0}
.row .what{font-size:29px;font-weight:800;line-height:1.3}
.row .meta{font-size:20px;color:#6b6358;margin-top:4px}
.row .act{font-size:21px;color:#22252c;margin-top:6px;line-height:1.4}
.row .act i{font-style:normal;background:#f1e7d6;border-radius:6px;padding:1px 8px;margin-right:6px;font-size:19px}
.row .tip{font-size:20px;color:#a14d2a;margin-top:5px}
.row .dur{flex:none;width:96px;text-align:center;font-size:34px;font-weight:900}
.row .dur small{display:block;font-size:18px;font-weight:400;color:#8b8172}
.row .tag{position:absolute;right:16px;top:10px;font-size:18px;border-radius:8px;padding:2px 10px;color:#fff;background:#2f7d5b}
.row .tag.miss{background:#d9485f}
.texts{margin:18px 48px;background:#fff7e8;border-radius:16px;padding:16px 22px;font-size:22px;line-height:1.5}
.foot{padding:18px 48px 40px;font-size:20px;color:#7a7266;line-height:1.5}
"""
COLORS = ["#2f7d5b", "#d9485f", "#3a6ea5", "#b7791f", "#7b4bb7", "#1f8a8a"]


def card_html(s: dict, tpl: dict, project: dict | None = None, width: int = 1080) -> str:
    setups = {x["id"]: x for x in tpl.get("setups") or []}
    col = {sid: COLORS[k % len(COLORS)] for k, sid in enumerate(setups_order(tpl))}
    by_shot = {}
    if project:
        for x in project.get("shots") or []:
            by_shot[x["id"]] = x
    total = sum(shot_seconds(tpl, sh) for sh in tpl["shots"])
    title = (project or {}).get("title") or tpl.get("name") or s.get("name")
    H = []
    H.append(f"<div class='head'><h1>{html.escape(str(title))} · 拍摄卡</h1>"
             f"<div class='sub'>{html.escape(tpl.get('intro', ''))}</div><div class='facts'>"
             f"<span>{len(tpl['shots'])} 个镜头</span><span>成片约 {total:.0f} 秒</span>"
             f"<span>{len(setups)} 个机位</span><span>竖拍 {html.escape(tpl.get('ratio', '9:16'))}</span>"
             f"<span>每镜多拍 2–3 秒</span></div></div>")
    H.append("<div class='setups'>")
    for sid in setups_order(tpl):
        st = setups.get(sid, {"id": sid})
        nums = [k for k, sh in enumerate(tpl["shots"], 1) if sh.get("setup") == sid]
        H.append(f"<div class='setup' style='--c:{col[sid]}'><b>机位 {html.escape(sid)}：{html.escape(st.get('name', ''))}</b>"
                 f"（第 {_ranges(nums)} 镜）<br>{html.escape(st.get('how', ''))}</div>")
    H.append("</div>")
    beats = {b["id"]: b for b in tpl.get("beats") or []}
    cur = None
    for k, sh in enumerate(tpl["shots"], 1):
        if sh.get("beat") != cur:
            cur = sh.get("beat")
            b = beats.get(cur, {})
            if b:
                H.append(f"<div class='beat'>{html.escape(b.get('name', ''))}<small>{html.escape(b.get('what', ''))}</small></div>")
        secs = shot_seconds(tpl, sh)
        acts = "".join(f"<span><i>{a[0]:.1f}s</i>{html.escape(a[1])}</span> " for a in sh.get("action") or [])
        tag = ""
        if project:
            ps = by_shot.get(sh["id"]) or {}
            meta = ps.get("shoot") or {}
            if meta.get("missing"):
                tag = "<span class='tag miss'>还没拍</span>"
            elif ps.get("video"):
                tag = f"<span class='tag'>已拍 · 素材 {html.escape(str(meta.get('clip', '')))}</span>"
        size = SIZE_WORD.get(sh.get("size", ""), sh.get("size", ""))
        H.append(f"<div class='row' style='--c:{col.get(sh.get('setup'), '#555')}'>{tag}<div class='n'>{k}</div>"
                 f"<div class='pics'>{pictogram(sh, setups.get(sh.get('setup')))}</div>"
                 f"<div class='txt'><div class='what'>{html.escape(sh.get('what', ''))}</div>"
                 f"<div class='meta'>{html.escape(size)} · 机位 {html.escape(str(sh.get('setup', '')))} · "
                 f"{html.escape(sh.get('angle', ''))}</div>"
                 f"<div class='act'>{acts}</div>"
                 + (f"<div class='tip'>{html.escape(sh['tip'])}</div>" if sh.get("tip") else "")
                 + f"</div><div class='dur'>{secs:.1f}s<small>{_beats_word(sh.get('beats', 2))}</small></div></div>")
    texts = (project or {}).get("texts") or tpl.get("texts") or []
    if texts:
        lines = "".join(f"<br>· {html.escape(str(x.get('role') or x.get('id')))}（第 {_shot_no(tpl, x.get('from'))}–"
                        f"{_shot_no(tpl, x.get('to'))} 镜）：「{html.escape(str(x.get('text') or x.get('example', '')).replace(chr(10), ' / '))}」"
                        for x in texts)
        H.append(f"<div class='texts'><b>字是后期叠上去的，拍的时候不用管。</b>画面上方三分之一留出空，字会放在那里。{lines}</div>")
    mus = tpl.get("music") or {}
    H.append(f"<div class='foot'>拍完把视频按镜号命名（01.mp4、02.mp4…），或者一个机位拍成一条长视频（A.mp4、B.mp4），交给"
             f"「照着拍」：它会挑出每条里最好的一段、按音乐的节拍剪好、叠上字和音乐。"
             + (f"<br>音乐：{html.escape(mus.get('credit', ''))}" if mus.get("credit") else "") + "</div>")
    css = CARD_CSS % {"W": width}
    return (f"<!doctype html><html lang='zh'><head><meta charset='utf-8'><style>{css}</style></head><body>{''.join(H)}"
            "<script>window.renderAt = () => {};</script></body></html>")


def _beats_word(b) -> str:
    b = float(b)
    return f"{b:g} 拍"


def _shot_no(tpl: dict, sid) -> str:
    for k, sh in enumerate(tpl["shots"], 1):
        if sh["id"] == sid:
            return str(k)
    return "?"


def _ranges(nums: list[int]) -> str:
    out, i = [], 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        out.append(f"{nums[i]}–{nums[j]}" if j > i else str(nums[i]))
        i = j + 1
    return "、".join(out)


def card(ref: str, out: Path | None, html_out: Path | None = None) -> Path:
    p = Path(ref)
    project = None
    if (p / "explainer.json").is_file():
        project = json.loads((p / "explainer.json").read_text(encoding="utf-8"))
        s = skill_of(project.get("template") or "")
        out = out or p / "media" / "shoot" / "card.jpg"
    else:
        s = skill_of(ref)
        out = out or Path.cwd() / f"{s['id']}-card.jpg"
    tpl = template_of(s)
    page = card_html(s, tpl, project)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="vf-card-") as tmp:
        f = Path(tmp) / "card.html"
        f.write_text(page, encoding="utf-8")
        if html_out:
            html_out.parent.mkdir(parents=True, exist_ok=True)
            html_out.write_text(page, encoding="utf-8")
        # the page's height: rendered once tall, then cropped to where the content ends
        H = 380 + 150 * len(tpl.get("setups") or []) + 196 * len(tpl["shots"]) + 90 * len(tpl.get("beats") or []) + 420
        big = Path(tmp) / "card-full.jpg"
        r = subprocess.run(["node", str(RENDER), str(f), "--still", "0", "--jpg", str(big), "--width", "1080",
                            "--height", str(H)], capture_output=True, text=True)
        if r.returncode != 0 or not big.is_file():
            raise SystemExit(f"error: the card did not render: {r.stderr.strip()[-400:]}")
        # crop the empty page below the content
        fr = gray_frames(big, fps=0, width=270, info={"w": 1080, "h": H})[0]
        rows = np.where(np.abs(fr.astype(int) - int(fr[-1, 5])).max(axis=1) > 12)[0]
        end = min(H, int((rows[-1] + 1) * 1080 / 270) + 30) if len(rows) else H
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(big), "-vf", f"crop=1080:{end}:0:0", "-q:v", "3", str(out)],
                       check=True)
    print(f"card: {out}" + (f" (and {html_out})" if html_out else ""))
    return out


# ---------------------------------------------------------------- fit: the user's clips into the template

def clip_curves(root: Path, rel: str) -> dict:
    """A clip measured every STEP s (cached next to the project's fit): score parts and the camera."""
    path = root / rel
    cache = root / "media" / "shoot" / "measured" / (re.sub(r"[^\w-]+", "-", rel) + ".json")
    st = path.stat()
    key = f"3:{st.st_size}:{st.st_mtime_ns}"
    if cache.is_file():
        c = json.loads(cache.read_text(encoding="utf-8"))
        if c.get("key") == key:
            return c
    info = probe(path)
    fr = gray_frames(path, fps=1 / STEP, width=160, info=info)
    steps = camera_steps(fr) if len(fr) else np.zeros((0, 5), np.float32)
    n = len(steps)
    # where things move across the frame (a wide clip in a tall frame keeps its subject by this)
    cx = []
    for i in range(1, len(fr)):
        d = np.abs(fr[i].astype(np.int16) - fr[i - 1].astype(np.int16)).sum(axis=0).astype(np.float64)
        cx.append(float((d * np.arange(len(d))).sum() / d.sum() / len(d)) if d.sum() > 0 else 0.5)
    cam = camera_of(steps, 1 / STEP)
    # black bars (a letterboxed edit) or a dark, blank frame: never the moment to use
    def dark(f: np.ndarray) -> float:
        b = max(2, len(f) // 16)
        return 1.0 if f.mean() < 20 or f[:b].mean() < 14 or f[-b:].mean() < 14 else 0.0
    c = {"key": key, "duration": info["duration"], "w": info["w"], "h": info["h"], "n": n,
         "energy": [round(float(x), 5) for x in steps[:, 3]], "sharp": [round(float(x), 2) for x in steps[:, 4]],
         "move": [round(float(math.hypot(a, b)), 5) for a, b in steps[:, :2]], "cx": [0.5] + [round(x, 3) for x in cx],
         "dark": [dark(f) for f in fr[:n]], "camera": cam}
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(c), encoding="utf-8")
    return c


def moment_scores(c: dict) -> np.ndarray:
    """A score for each STEP of the clip: action (things moving), sharpness, a steady phone; the edges count against."""
    e, sh, mv = (np.array(c[k], float) for k in ("energy", "sharp", "move"))
    if not len(e):
        return np.zeros(0)
    norm = lambda x: np.clip(x / (np.percentile(x, 90) + 1e-9), 0, 1.2)
    e[0] = e[1] if len(e) > 1 else 0
    k = np.ones(5) / 5
    score = 0.55 * np.convolve(norm(e), k, "same") + 0.35 * norm(sh) - 0.4 * np.clip(norm(mv) - 0.6, 0, None)
    t = np.arange(len(e)) * STEP
    if c.get("dark"):
        dk = np.zeros(len(score))
        dk[:min(len(score), len(c["dark"]))] = c["dark"][:len(score)]
        score -= 1.5 * dk
    score[t < ROLL_IN] -= 0.6
    score[t > c["duration"] - ROLL_OUT] -= 0.6
    return score


def window_sum(score: np.ndarray) -> np.ndarray:
    return np.concatenate([[0], np.cumsum(score)])


def best_window(c: dict, need: float, lo: float = 0.0, hi: float | None = None) -> tuple[float, float]:
    """The best stretch of `need` seconds of the clip between lo and hi: (start, its mean score)."""
    sc = moment_scores(c)
    hi = c["duration"] if hi is None else hi
    cs = window_sum(sc)
    w = max(1, int(round(need / STEP)))
    best, at = -1e9, lo
    for i in range(int(lo / STEP), max(int(lo / STEP), int((hi - need) / STEP)) + 1):
        if i + w > len(sc):
            break
        v = (cs[i + w] - cs[i]) / w
        if v > best:
            best, at = v, i * STEP
    return round(at, 2), float(best)


def active_span(c: dict) -> float:
    """How long the clip's action lasts: the longest run where things move (gaps under 0.3 s bridged)."""
    e = np.array(c["energy"], float)
    if not len(e):
        return 0.0
    on = e > 0.35 * (np.percentile(e, 90) + 1e-9)
    best = run = gap = 0
    for v in on:
        if v:
            run += 1 + gap
            gap = 0
        elif run:
            gap += 1
            if gap > 3:
                best, run, gap = max(best, run), 0, 0
        best = max(best, run)
    return best * STEP


def fit_one(c: dict, dur: float, forced: float | None = None) -> dict:
    """One clip into one shot of `dur` s: where it starts, how fast it plays, and how it went."""
    L = c["duration"]
    if forced is not None:
        left = L - forced
        sp = 1.0 if left >= dur else max(MIN_SPEED, left / dur)
        return {"start": forced, "speed": round(sp, 3), "how": "given", "covers": min(left, dur * sp)}
    head = ROLL_IN if L - ROLL_IN - ROLL_OUT >= dur * MIN_SPEED else 0.0
    tail = ROLL_OUT if L - head - ROLL_OUT >= dur * MIN_SPEED else 0.0
    usable = L - head - tail
    if usable >= dur * MAX_SPEED:
        # speed up only to fit one whole action that is a little longer than the shot (a pour, a cut);
        # footage that moves all the way through plays at its own speed and is simply trimmed
        span = active_span(c)
        sp = span / dur if span < 0.75 * usable and dur * 1.05 < span <= dur * MAX_SPEED else 1.0
        st, _ = best_window(c, dur * sp, head, L - tail)
        return {"start": st, "speed": round(sp, 3), "how": "trimmed" if sp == 1 else "trimmed, faster", "covers": dur * sp}
    if usable >= dur:
        sp = usable / dur                     # whole, a little faster
        return {"start": round(head, 2), "speed": round(sp, 3), "how": "whole, faster" if sp > 1.02 else "whole", "covers": usable}
    if usable >= dur * MIN_SPEED:
        return {"start": round(head, 2), "speed": round(usable / dur, 3), "how": "whole, slower", "covers": usable}
    return {"start": round(head, 2), "speed": MIN_SPEED, "how": "too short", "covers": usable}


def fit_take(c: dict, durs: list[float], avoid: list[tuple[float, float]] | None = None,
             bounds: list[tuple[float, float]] | None = None) -> list[dict]:
    """One take covering several shots in order: each its own stretch, chosen together (dynamic programming).
    avoid: stretches of the take already given to other shots (a map's `s08 = 1@36`), not used again;
    bounds: for each shot, the part of the take it must come from (after the shots given before it, before
    the ones given after it), so the film keeps the take's order."""
    L = c["duration"]
    total = sum(durs)
    head = ROLL_IN if L - ROLL_IN > total * MIN_SPEED else 0.0
    sp = 1.0 if L - head >= total else max(MIN_SPEED, (L - head) / total)
    lens = [max(1, int(round(d * sp / STEP))) for d in durs]
    sc = moment_scores(c)
    for a, b in avoid or []:
        sc[max(0, int(a / STEP)):int(math.ceil(b / STEP))] -= 50.0
    cs = window_sum(sc)
    N, k = len(sc), len(durs)
    if sum(lens) > N - int(head / STEP):
        return [{"start": round(head + sum(lens[:i]) * STEP, 2), "speed": round(sp, 3), "how": "take, too short",
                 "covers": d * sp} for i, d in enumerate(durs)]
    first = int(head / STEP)
    # a take is filmed in the template's order, roughly evenly: each shot leans to its share of the take (a soft
    # pull, so an action done late or early is still found)
    room = max(1, N - first - sum(lens))
    expect = [first + room * (i + 0.5) / k + sum(lens[:i]) for i in range(k)]
    slot = max(1.0, (N - first) / k)
    NEG = -1e18
    # best[i][p]: the best total for shots 0..i with shot i starting at p
    best = np.full((k, N + 1), NEG)
    arg = np.zeros((k, N + 1), int)
    for i in range(k):
        w = lens[i]
        val = np.full(N + 1, NEG)
        lo, hi = (bounds[i] if bounds else (0.0, L))
        for p in range(max(first, int(math.ceil(lo / STEP - 1e-6))), min(N - w, int(hi / STEP + 1e-6) - w) + 1):
            # a longer shot weighs more; a start far from its share of the take costs a little
            val[p] = (cs[p + w] - cs[p]) - 0.3 * w * min(2.0, abs(p - expect[i]) / slot)
        if i == 0:
            best[0] = val
            continue
        # the shot before must end by p: its start q ≤ p - lens[i-1]
        run = np.full(N + 1, NEG)
        ra = np.zeros(N + 1, int)
        m, mi = NEG, 0
        for p in range(N + 1):
            q = p - lens[i - 1]
            if q >= 0 and best[i - 1][q] > m:
                m, mi = best[i - 1][q], q
            run[p], ra[p] = m, mi
        best[i] = np.where(val > NEG / 2, val + run, NEG)
        arg[i] = ra
    p = int(np.argmax(best[k - 1]))
    starts = [0] * k
    for i in range(k - 1, -1, -1):
        starts[i] = p
        p = arg[i][p]
    return [{"start": round(s * STEP, 2), "speed": round(sp, 3), "how": "take" + (", slower" if sp < 1 else ""),
             "covers": durs[i] * sp} for i, s in enumerate(starts)]


def beat_grid(root: Path, doc: dict, tpl: dict) -> dict:
    """The beats of the film's music, from where it starts playing; cached by file."""
    m = doc.get("music") or {}
    src = root / m["src"] if m.get("src") else None
    if not src or not src.is_file():
        p = 60.0 / float(tpl.get("bpm") or 120)
        return {"beats": [round(i * p, 4) for i in range(400)], "period": p, "start": 0.0, "bpm": 60 / p, "from": "template"}
    cache = root / "media" / "shoot" / "beats.json"
    st = src.stat()
    key = f"{m['src']}:{st.st_size}:{st.st_mtime_ns}"
    if cache.is_file():
        c = json.loads(cache.read_text(encoding="utf-8"))
        if c.get("key") == key:
            return c
    b = beats_of(src)
    c = {"key": key, **b, "from": m["src"]}
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(c), encoding="utf-8")
    return c


def times_on_beats(grid: dict, music_start: float, counts: list[float], fps: float = 30) -> list[float]:
    """Shot lengths for these beat counts, on the music's own beats from music_start (half beats between two).
    Each cut is put on the frame nearest its beat, so lengths are whole frames and no rounding drifts."""
    b = np.array([x for x in grid["beats"] if x >= music_start - 1e-6], float)
    p = float(grid.get("period") or 0.5)
    need = int(sum(counts)) + 4
    if len(b) < need:
        tail = b[-1] if len(b) else music_start
        b = np.concatenate([b, tail + p * np.arange(1, need - len(b) + 1)])
    if not len(b) or abs(b[0] - music_start) > 1e-3:
        b = np.concatenate([[music_start], b[b > music_start + 0.05]])

    def at(x: float) -> float:
        i = int(math.floor(x))
        f = x - i
        return float(b[i] + f * (b[i + 1] - b[i])) if f else float(b[i])
    out, acc = [], 0.0
    fr = lambda x: round((at(x) - music_start) * fps)
    for c in counts:
        out.append(round((fr(acc + c) - fr(acc)) / fps, 4))
        acc += c
    return out


def parse_map(text: str) -> dict:
    """`s03 = 2`, `A = 1`, `s12-s17 = 5@1.5` (one per line), or a JSON object of the same."""
    text = text.strip()
    if text.startswith("{"):
        return {str(k): str(v) for k, v in json.loads(text).items()}
    out = {}
    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        k, sep, v = line.partition("=") if "=" in line else line.partition(":")
        if sep:
            out[k.strip()] = v.strip()
    return out


def clip_ref(doc: dict, v: str) -> tuple[dict | None, float | None]:
    v = v.strip()
    at = None
    if "@" in v:
        v, a = v.rsplit("@", 1)
        at = float(a)
    v = v.removeprefix("mine:")
    vids = [m for m in doc.get("mine") or [] if m["kind"] == "video"]
    for m in vids:
        if v.isdigit() and m["n"] == int(v) or v in (m.get("name"), Path(m["file"]).name, Path(m.get("name", "")).stem):
            return m, at
    return None, at


def expand_key(tpl: dict, k: str) -> list[str]:
    ids = [s["id"] for s in tpl["shots"]]
    if k in setups_order(tpl):
        return [s["id"] for s in tpl["shots"] if s.get("setup") == k]
    if "-" in k:
        a, b = (x.strip() for x in k.split("-", 1))
        if a in ids and b in ids:
            return ids[ids.index(a):ids.index(b) + 1]
    return [k] if k in ids else []


def assign(doc: dict, tpl: dict, mapping: dict | None, order: str) -> tuple[list[tuple[dict, list[str], float | None]], list[str]]:
    """[(clip, its shots in order, a given start)], and notes. One clip with several shots is a take."""
    vids = sorted([m for m in doc.get("mine") or [] if m["kind"] == "video"], key=lambda m: (m.get("name") or m["file"]).lower())
    ids = [s["id"] for s in tpl["shots"]]
    notes = []
    if mapping:
        got: list[tuple[dict, list[str], float | None]] = []
        for k, v in mapping.items():
            shots = expand_key(tpl, k)
            m, at = clip_ref(doc, v)
            if not shots:
                notes.append(f"map: {k} is not a shot, a run of shots or a setup; skipped")
            elif not m:
                notes.append(f"map: no clip {v!r} (vf mine DIR lists them); {k} stays a placeholder")
            else:
                got.append((m, shots, at))
        # a shot named on its own wins over the run or setup it is in (`B = 2` then `s14 = 2@31` fixes one moment)
        alone = {s for _, shots, _ in got if len(shots) == 1 for s in shots}
        got = [(m, shots if len(shots) == 1 else [s for s in shots if s not in alone], at) for m, shots, at in got]
        return [g for g in got if g[1]], notes
    setups = setups_order(tpl)
    if len(vids) == len(ids):
        return [(m, [i], None) for m, i in zip(vids, ids)], notes
    if setups and len(vids) == len(setups) and order == "name":
        notes.append(f"{len(vids)} clips for {len(setups)} setups: each clip is one setup's take, cut into its shots")
        return [(m, [s["id"] for s in tpl["shots"] if s.get("setup") == st], None) for m, st in zip(vids, setups)], notes
    if order == "look" and setups:
        return assign_by_look(doc, tpl, vids, notes)
    if len(vids) != len(ids):
        notes.append(f"{len(vids)} clips for {len(ids)} shots: one each in name order"
                     + (f"; shots {', '.join(ids[len(vids):])} stay placeholders" if len(vids) < len(ids) else
                        f"; clips {', '.join(str(m['n']) for m in vids[len(ids):])} are not used"))
    return [(m, [i], None) for m, i in zip(vids, ids)], notes


def assign_by_look(doc: dict, tpl: dict, vids: list[dict], notes: list[str]) -> tuple[list, list[str]]:
    """Clips to setups by how they were filmed (a still phone or a hand-held one), in name order inside each."""
    root = Path(doc["_root"])
    setups = {x["id"]: x for x in tpl.get("setups") or []}
    want = {sid: ("tripod" if setups.get(sid, {}).get("support", "tripod") in ("tripod", "overhead") else "handheld")
            for sid in setups_order(tpl)}
    pools = {sid: [] for sid in want}
    for m in vids:
        cam = clip_curves(root, m["file"])["camera"]
        fits = [sid for sid, w in want.items() if w == cam["support"]] or list(want)
        sid = min(fits, key=lambda x: len(pools[x]))
        pools[sid].append(m)
    out = []
    for sid, ms in pools.items():
        shots = [s["id"] for s in tpl["shots"] if s.get("setup") == sid]
        if len(ms) == 1:
            out.append((ms[0], shots, None))
        else:
            out += [(m, [i], None) for m, i in zip(ms, shots)]
    notes.append("matched by how each clip was filmed (still or hand-held); confirm with media/shoot/match.jpg, "
                 "then pass a corrected map with --map")
    return out, notes


def poster(root: Path, rel: str, at: float, out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-threads", THREADS, "-ss", f"{max(0.0, at):.3f}", "-i", str(root / rel),
                    "-frames:v", "1", "-vf", "scale='min(1080,iw)':-2", "-q:v", "3", str(out)], check=True)


def fit(root: Path, clips: list[Path], skill: str | None = None, mapping: dict | None = None, order: str = "name",
        texts: dict | None = None, title: str | None = None, credits: dict | None = None) -> dict:
    root = root.resolve()
    f = root / "explainer.json"
    if not f.is_file():
        if not skill:
            raise SystemExit("error: a new project needs --skill (the template to fit the clips to)")
        cmd = [sys.executable, str(HERE / "explainer.py"), "new", str(root), "--skill", skill]
        if clips:
            cmd += ["--media", *[str(Path(c).resolve()) for c in clips]]
        subprocess.run(cmd, check=True)
    elif clips:
        subprocess.run([sys.executable, str(HERE / "explainer.py"), "mine", str(root), *[str(Path(c).resolve()) for c in clips]],
                       check=True)
    import explainer as X
    doc = json.loads(f.read_text(encoding="utf-8"))
    s = skill_of(skill or doc.get("template") or "")
    tpl = template_of(s)
    doc["template"] = s["id"]
    doc["_root"] = str(root)
    exp = s.get("explainer") or {}
    # the template's settings: no voice, the music, no sound effects (a filmed vlog cuts clean on its music)
    doc["voice"] = {**(doc.get("voice") or {}), **(exp.get("voice") or {}), "off": True}
    doc.setdefault("music", json.loads(json.dumps(exp.get("music") or {})))
    if exp.get("music") and not (root / doc["music"].get("src", "")).is_file():
        X.copy_look_files(Path(s["dir"]), root, None, doc["music"])
    doc["sfx"] = False
    doc.setdefault("look", json.loads(json.dumps(exp.get("look") or {})))
    # the skill's export settings (a filmed vlog carries no "AI生成" mark: the pictures are the user's own)
    doc.setdefault("export", json.loads(json.dumps(exp.get("export") or {})))
    doc.setdefault("subtitles", {"on": False})
    doc["subtitles"]["on"] = False
    grid = beat_grid(root, doc, tpl)
    # the film starts on a strong beat near the start of the piece
    mstart = float((doc.get("music") or {}).get("start") or 0)
    if grid.get("from") != "template" and grid["beats"]:
        cand = [(b, st) for b, st in zip(grid["beats"], grid.get("strength") or [1] * len(grid["beats"])) if 0.1 <= b <= 4.0]
        if cand and "start" not in (doc.get("music") or {}):
            mstart = max(cand, key=lambda x: x[1])[0] if max(x[1] for x in cand) > 1.5 else cand[0][0]
        if not cand:
            mstart = grid["beats"][0]
    if doc.get("music"):
        doc["music"]["start"] = round(mstart, 3)
        doc["music"].setdefault("fade", 1.2)
    beats = [float(sh.get("beats", 2)) for sh in tpl["shots"]]
    lens = times_on_beats(grid, mstart, beats, float((doc.get("canvas") or {}).get("fps") or 30))
    got, notes = assign(doc, tpl, mapping, order)
    plan: dict[str, dict] = {}
    used: dict[str, list] = {}               # stretches of a clip already given to a shot of its own
    ids_all = [x["id"] for x in tpl["shots"]]
    given: dict[str, list] = {}              # (shot index, start, end) of those, to keep a take in order around them
    for m, shot_ids, at in sorted(got, key=lambda g: len(g[1]) > 1):
        c = clip_curves(root, m["file"])
        durs = [lens[[x["id"] for x in tpl["shots"]].index(i)] for i in shot_ids]
        if len(shot_ids) == 1:
            fits = [fit_one(c, durs[0], at)]
            used.setdefault(m["file"], []).append((fits[0]["start"], fits[0]["start"] + fits[0]["covers"]))
            given.setdefault(m["file"], []).append((ids_all.index(shot_ids[0]), *used[m["file"]][-1]))
        else:
            g = given.get(m["file"]) or []
            bounds = [(max([b for k, a, b in g if k < ids_all.index(i)], default=0.0),
                       min([a for k, a, b in g if k > ids_all.index(i)], default=c["duration"])) for i in shot_ids]
            fits = fit_take(c, durs, used.get(m["file"]), bounds if g else None)
        for i, ft, d in zip(shot_ids, fits, durs):
            plan[i] = {"clip": m, "fit": ft, "dur": d, "curves": c}
    # a clip that cannot fill its shot even slowed: the shot gets the beats it fills, so cuts stay on beats
    period = float(grid.get("period") or 0.5)
    for k, sh in enumerate(tpl["shots"]):
        p = plan.get(sh["id"])
        if p and p["fit"]["how"].endswith("too short"):
            fill = p["fit"]["covers"] / MIN_SPEED
            nb = max(0.5, math.floor(fill / period * 2) / 2)
            if nb < beats[k]:
                notes.append(f"{sh['id']}: its clip fills {fill:.1f} s at {MIN_SPEED}×; cut from {beats[k]:g} to {nb:g} beats")
                beats[k] = nb
                p["shortened"] = True
    lens = times_on_beats(grid, mstart, beats, float((doc.get("canvas") or {}).get("fps") or 30))
    shots, rows = [], []
    old = {x["id"]: x for x in doc.get("shots") or []}
    for k, (sh, d) in enumerate(zip(tpl["shots"], lens), 1):
        p = plan.get(sh["id"])
        base = {"id": sh["id"], "line": "", "duration": d, "transition": tpl.get("transition", "cut")}
        if not p:
            shots.append({**base, "layout": "cover", "kicker": f"第 {k} 镜 · 还没拍",
                          "title": sh.get("what", ""), "shoot": {"missing": True, "what": sh.get("what", ""), "beats": beats[k - 1]}})
            rows.append((k, sh, None, None, d, "missing"))
            continue
        m, ft = p["clip"], p["fit"]
        if p.get("shortened"):
            ft = {**ft, "speed": round(max(MIN_SPEED, min(1.0, ft["covers"] / d)), 3)}
        img = f"media/shoot/{sh['id']}.jpg"
        poster(root, m["file"], ft["start"] + d * ft["speed"] / 2, root / img)
        c = p["curves"]
        shot = {**base, "layout": "photo", "video": m["file"], "video_start": ft["start"], "video_speed": ft["speed"],
                "image": img, "shade": 0, "motion": "none",
                "shoot": {"clip": m["n"], "what": sh.get("what", ""), "beats": beats[k - 1], "fit": ft["how"]}}
        if c["w"] > c["h"] * 1.05 and doc["canvas"]["h"] > doc["canvas"]["w"]:
            a, b = int(ft["start"] / STEP), int((ft["start"] + d * ft["speed"]) / STEP)
            xs = c["cx"][a:b] or [0.5]
            shot["focus"] = [round(float(np.clip(np.median(xs), 0.2, 0.8)), 3), 0.5]   # where things move, kept in frame
        prev = old.get(sh["id"]) or {}
        if prev.get("focus") and prev.get("video") == m["file"]:
            shot["focus"] = prev["focus"]                       # one set by hand stays
        cr = (credits or {}).get(m.get("name")) or (credits or {}).get(Path(m.get("name", "")).stem)
        if cr:
            shot["credit"] = cr
        shots.append(shot)
        rows.append((k, sh, m, ft, d, ft["how"] + (", shot cut to its beats" if p.get("shortened") else "")))
    doc["shots"] = shots
    # the words on their own layer: the user's (--text), else the ones already there, else the template's examples
    have = {x.get("id"): x for x in doc.get("texts") or []}
    out_texts = []
    for t in tpl.get("texts") or []:
        txt = (texts or {}).get(t["id"]) or (have.get(t["id"]) or {}).get("text") or t.get("example", "")
        out_texts.append({"id": t["id"], "name": t.get("role", t["id"]), "text": txt.replace("\\n", "\n"),
                          "from": t.get("from"), "to": t.get("to"), "style": t.get("style") or {}})
    doc["texts"] = out_texts
    if title:
        doc["title"] = title
    elif not doc.get("title") or doc["title"] == root.name:
        doc["title"] = (out_texts[0]["text"].split("\n")[0] if out_texts else tpl.get("name", root.name))[:20]
    doc.pop("_root", None)
    X.save(root, doc)
    used = {m["n"] for m, _, _ in got}
    unused = [m for m in doc.get("mine") or [] if m["kind"] == "video" and m["n"] not in used]
    report = write_status(root, doc, tpl, rows, notes, unused, grid, mstart)
    match_sheet(root, doc, tpl, rows)
    print(report)
    return doc


def write_status(root: Path, doc: dict, tpl: dict, rows: list, notes: list[str], unused: list[dict], grid: dict,
                 mstart: float) -> str:
    total = sum(r[4] for r in rows)
    miss = [r for r in rows if r[5] == "missing"]
    short = [r for r in rows if r[5] and "too short" in r[5]]
    L = [f"# {doc.get('title', '')} — 照着拍：素材对位", "",
         f"- {len(rows)} 镜，{total:.1f} 秒；音乐 {grid.get('bpm') and round(grid['bpm'])} 拍/分，从 {mstart:.2f} 秒起，"
         f"每个切点落在节拍上",
         f"- 已拍 {len(rows) - len(miss)} 镜，还缺 {len(miss)} 镜" + (f"，素材太短 {len(short)} 镜" if short else ""), ""]
    if notes:
        L += ["## 说明", ""] + [f"- {n}" for n in notes] + [""]
    L += ["## 逐镜", "", "| 镜 | 要拍 | 长度 | 素材 | 用的那段 | 速度 | 状态 |", "| --- | --- | --- | --- | --- | --- | --- |"]
    word = {"trimmed": "剪出最好的一段", "trimmed, faster": "剪出最好的一段，加快", "whole": "整段", "whole, faster": "整段，略加快",
            "whole, slower": "整段，略放慢", "too short": "太短（放慢到 0.8× 仍不够）", "take": "长镜头里的一段",
            "take, slower": "长镜头里的一段，略放慢", "take, too short": "长镜头太短", "given": "按指定起点", "missing": "还没拍（占位）"}
    for k, sh, m, ft, d, how in rows:
        base_how = how.split(", shot cut")[0]
        st = word.get(base_how, base_how) + ("；这一镜按素材缩短到整拍" if "shot cut" in how else "")
        if m:
            L.append(f"| {k} | {sh.get('what', '')} | {d:.2f}s | {m['n']} {m.get('name', '')} | {ft['start']:.1f}–"
                     f"{ft['start'] + d * ft['speed']:.1f}s | {ft['speed']:.2f}× | {st} |")
        else:
            L.append(f"| {k} | {sh.get('what', '')} | {d:.2f}s | — | — | — | **{st}** |")
    if miss or short or unused:
        L += ["", "## 还要做的", ""]
        for k, sh, *_ in miss:
            L.append(f"- 补拍第 {k} 镜：{sh.get('what', '')}（{SIZE_WORD.get(sh.get('size', ''), sh.get('size', ''))}，"
                     f"{SUPPORT_ZH.get(sh.get('support', 'tripod'), '')}，至少 {shot_seconds(tpl, sh) + 2:.0f} 秒）")
        for k, sh, m, ft, d, how in short:
            L.append(f"- 第 {k} 镜的素材 {m['n']} 只有 {m.get('seconds', 0):.1f} 秒：重拍长一点（至少 {shot_seconds(tpl, sh) + 2:.0f} 秒）")
        for m in unused:
            L.append(f"- 素材 {m['n']} {m.get('name', '')} 没用上：要用就写进 --map")
    L += ["", "补好素材后再跑一次 `vf shoot fit DIR 新素材…`，然后 `vf make DIR`。"]
    text = "\n".join(L) + "\n"
    (root / "status.md").write_text(text, encoding="utf-8")
    fitj = {"music_start": mstart, "bpm": grid.get("bpm"),
            "shots": [{"id": sh["id"], "n": k, "clip": m["n"] if m else None, "start": ft["start"] if ft else None,
                       "speed": ft["speed"] if ft else None, "seconds": d, "how": how} for k, sh, m, ft, d, how in rows]}
    (root / "media" / "shoot").mkdir(parents=True, exist_ok=True)
    (root / "media" / "shoot" / "fit.json").write_text(json.dumps(fitj, ensure_ascii=False, indent=1), encoding="utf-8")
    return f"{root / 'status.md'}: {len(rows) - len(miss)} of {len(rows)} shots filmed, {total:.1f} s" + (
        f"; missing {', '.join(str(r[0]) for r in miss)}" if miss else "") + (f"; too short {', '.join(str(r[0]) for r in short)}" if short else "")


def match_sheet(root: Path, doc: dict, tpl: dict, rows: list) -> None:
    """media/shoot/match.jpg: each shot's poster (the moment used), numbered, to look at the matching at a glance."""
    out = root / "media" / "shoot" / "match.jpg"
    imgs = []
    for k, sh, m, ft, d, how in rows:
        p = root / "media" / "shoot" / f"{sh['id']}.jpg"
        imgs.append((k, p if m and p.is_file() else None))
    cols = 8
    tw, th = 180, 320
    args, filt = [], []
    for i, (k, p) in enumerate(imgs):
        if p:
            args += ["-i", str(p)]
            j = len(args) // 2 - 1
            filt.append(f"[{j}:v]scale={tw}:{th}:force_original_aspect_ratio=increase,crop={tw}:{th},"
                        f"drawtext=text='{k}':x=6:y=6:fontsize=30:fontcolor=white:borderw=3[v{i}]")
        else:
            filt.append(f"color=c=0x553333:s={tw}x{th}:d=1,drawtext=text='{k} ?':x=6:y=6:fontsize=30:fontcolor=white[v{i}]")
    n = len(imgs)
    rws = (n + cols - 1) // cols
    for i in range(n, rws * cols):
        filt.append(f"color=c=black:s={tw}x{th}:d=1[v{i}]")
    lay = "|".join(f"{(i % cols) * tw}_{(i // cols) * th}" for i in range(rws * cols))
    fc = ";".join(filt) + ";" + "".join(f"[v{i}]" for i in range(rws * cols)) + f"xstack=inputs={rws * cols}:layout={lay}[o]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args, "-filter_complex", fc, "-map", "[o]", "-frames:v", "1", "-q:v", "3",
                    str(out)], check=True)


# ---------------------------------------------------------------- cli

def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("study"); a.add_argument("video"); a.add_argument("-o", "--out", required=True)
    a.add_argument("--sizes", help="shot sizes by eye, comma-separated (远 全 中 近 特写)")
    a = sub.add_parser("beats"); a.add_argument("audio"); a.add_argument("--json", action="store_true")
    a = sub.add_parser("card"); a.add_argument("ref"); a.add_argument("-o", "--out"); a.add_argument("--html")
    a = sub.add_parser("fit"); a.add_argument("dir"); a.add_argument("clips", nargs="*")
    a.add_argument("--skill"); a.add_argument("--map"); a.add_argument("--order", choices=["name", "look"], default="name")
    a.add_argument("--text", action="append", default=[], help="ID=TEXT: a text layer's words (\\n for a new line)")
    a.add_argument("--title"); a.add_argument("--credits", help="JSON {clip file name: credit line} for clips that need one")
    args = p.parse_args()
    if args.cmd == "study":
        d = study(Path(args.video).resolve(), Path(args.out).resolve(),
                  [x.strip() for x in args.sizes.split(",")] if args.sizes else None)
        print(f"{Path(args.out) / 'shoot.md'}: {len(d['shots'])} shots; music {d['music'].get('bpm')} bpm; "
              f"cuts on the beat {d['cuts_on_beat'].get('on_beat')}")
    elif args.cmd == "beats":
        b = beats_of(Path(args.audio))
        print(json.dumps(b) if args.json else f"{b['bpm']} bpm, {len(b['beats'])} beats, first {b['beats'][:6]}")
    elif args.cmd == "card":
        card(args.ref, Path(args.out).resolve() if args.out else None, Path(args.html).resolve() if args.html else None)
    elif args.cmd == "fit":
        mapping = parse_map(Path(args.map).read_text(encoding="utf-8")) if args.map else None
        texts = dict(x.split("=", 1) for x in args.text if "=" in x)
        credits = json.loads(Path(args.credits).read_text(encoding="utf-8")) if args.credits else None
        fit(Path(args.dir), [Path(c) for c in args.clips], args.skill, mapping, args.order, texts, args.title, credits)


if __name__ == "__main__":
    main()
