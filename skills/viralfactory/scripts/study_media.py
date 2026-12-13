#!/usr/bin/env python3
"""Listen to a reference video and read it: what is said, what is written on the screen and how, and the colours,
texture and fixed layers of every shot. Measurements only; the agent looks at the pictures and judges.

Runs in the study environment (`vf.py setup --install --study`: numpy, OpenCV, onnxruntime, sherpa-onnx, RapidOCR),
called by `skills.py study`; not meant to be run by hand.

  study_media.py VIDEO --shots SHOTS.json -o MEDIA.json [--no-speech] [--no-text] [--threads 4]

SHOTS.json: [{"id": "s01", "start": 0.0, "end": 2.4}, ...] (the cuts skills.py found).

Speech: SenseVoice small (int8) with a Silero voice-activity model through sherpa-onnx: Mandarin, English,
Japanese, Korean, Cantonese. Both models (about 230 MB) are downloaded on first use into the environment
($VF_STUDY_MODELS overrides) and checked against fixed SHA-256 sums. Text: RapidOCR (PP-OCRv4, bundled).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import time
import urllib.request
from difflib import SequenceMatcher
from pathlib import Path

import cv2
import numpy as np

SR = 16000
ASR_BASE = "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models"
SV_NAME = "sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17"
SV_SHA256 = "7d1efa2138a65b0b488df37f8b89e3d91a60676e416f515b952358d83dfd347e"
VAD_NAME = "silero_vad.onnx"
VAD_SHA256 = "9e2449e1087496d8d4caba907f23e0bd3f78d91fa552479bb9c23ac09cbb1fd6"
MAX_STRETCH_S = 12.0
OCR_FPS = 2.0
OCR_MAX = 220          # text-recognition calls per video, about 0.2–0.5 s each on a CPU
OCR_SHORT = 720        # frames are read with their short side at most this
MIN_CONF = 0.6
# OCR boxes are taller than the font size: box height ≈ BOX_PER_EM × font size (measured on our own renders,
# Noto Sans CJK Bold, 3 px stroke: two of our films read 0.0521 and 0.0546 at 1.12 for a true 0.0579)
BOX_PER_EM = 1.03
CJK = re.compile(r"[㐀-鿿豈-﫿]")


# ------------------------------------------------------------------ models

def models_dir() -> Path:
    return Path(os.environ.get("VF_STUDY_MODELS") or Path(sys.prefix) / "vf-models")


def _sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _fetch(url: str, dest: Path, sha: str) -> None:
    part = dest.with_name(dest.name + ".part")
    print(f"  downloading {url.rsplit('/', 1)[-1]} ...", file=sys.stderr, flush=True)
    with urllib.request.urlopen(url, timeout=60) as r, open(part, "wb") as f:
        shutil.copyfileobj(r, f, 1 << 20)
    if _sha256(part) != sha:
        part.unlink(missing_ok=True)
        raise OSError(f"checksum mismatch for {url}")
    os.replace(part, dest)


def ensure_models() -> tuple[Path, Path, Path]:
    d = models_dir()
    d.mkdir(parents=True, exist_ok=True)
    vad = d / VAD_NAME
    if not (vad.is_file() and _sha256(vad) == VAD_SHA256):
        _fetch(f"{ASR_BASE}/{VAD_NAME}", vad, VAD_SHA256)
    sv = d / "sense-voice"
    want = ("model.int8.onnx", "tokens.txt")
    if not all((sv / n).is_file() for n in want):
        sv.mkdir(exist_ok=True)
        arc = d / f"{SV_NAME}.tar.bz2"
        if not (arc.is_file() and _sha256(arc) == SV_SHA256):
            _fetch(f"{ASR_BASE}/{SV_NAME}.tar.bz2", arc, SV_SHA256)
        with tarfile.open(arc, "r:bz2") as tf:      # only the two files, by name: nothing else leaves the archive
            for m in tf.getmembers():
                name = Path(m.name).name
                if m.isfile() and name in want:
                    src = tf.extractfile(m)
                    if src is None:
                        continue
                    with src, open(sv / (name + ".part"), "wb") as out:
                        shutil.copyfileobj(src, out, 1 << 20)
                    os.replace(sv / (name + ".part"), sv / name)
        arc.unlink(missing_ok=True)
        if not all((sv / n).is_file() for n in want):
            raise OSError(f"{SV_NAME}: model files missing from the archive")
    return sv / "model.int8.onnx", sv / "tokens.txt", vad


# ------------------------------------------------------------------ sound

def lufs(video: Path) -> float | None:
    """Integrated loudness of the sound track (EBU R128, LUFS), as a platform measures it."""
    r = subprocess.run(["ffmpeg", "-v", "info", "-nostats", "-threads", "4", "-i", str(video), "-vn", "-af", "ebur128",
                        "-f", "null", "-"], capture_output=True, text=True)
    m = re.findall(r"I:\s+(-?[0-9.]+) LUFS", r.stderr)
    return float(m[-1]) if m else None


def read_audio(video: Path) -> np.ndarray | None:
    r = subprocess.run(["ffmpeg", "-v", "error", "-threads", "4", "-i", str(video), "-vn", "-ac", "1", "-ar", str(SR),
                        "-f", "f32le", "-"], capture_output=True)
    if r.returncode or len(r.stdout) < SR * 2:
        return None
    return np.frombuffer(r.stdout, dtype=np.float32).copy()


def stretches(x: np.ndarray, vad_model: Path) -> list[tuple[float, np.ndarray]]:
    import sherpa_onnx
    cfg = sherpa_onnx.VadModelConfig()
    cfg.silero_vad.model = str(vad_model)
    cfg.silero_vad.min_silence_duration = 0.25
    cfg.silero_vad.min_speech_duration = 0.2
    cfg.silero_vad.max_speech_duration = MAX_STRETCH_S
    cfg.sample_rate = SR
    vad = sherpa_onnx.VoiceActivityDetector(cfg, buffer_size_in_seconds=120)
    win = cfg.silero_vad.window_size
    out = []

    def drain():
        while not vad.empty():
            seg = vad.front
            out.append((seg.start / SR, np.array(seg.samples, dtype=np.float32)))
            vad.pop()

    for i in range(0, len(x) - win + 1, win):
        vad.accept_waveform(x[i:i + win])
        drain()
    vad.flush()
    drain()
    return out


def _tag(v) -> str:
    return str(v or "").strip("<|>").lower()


def _sentences(start: float, end: float, text: str) -> list[dict]:
    """A spoken stretch as sentences; inside a stretch the times are shared out by length (estimated)."""
    parts = [p.strip() for p in re.split(r"(?<=[。！？!?；;])", text) if p.strip()]
    if len(parts) < 2 or end - start < 3.5:
        return [{"start": round(start, 2), "end": round(end, 2), "text": text}]
    total = sum(len(p) for p in parts)
    out, t = [], start
    for p in parts:
        z = t + (end - start) * len(p) / total
        out.append({"start": round(t, 2), "end": round(z, 2), "text": p, "timing": "estimated"})
        t = z
    return out


def size_of(text: str) -> int:
    """How much is said: CJK characters plus Latin words."""
    return len(CJK.findall(text)) + len(re.findall(r"[A-Za-z0-9]+", CJK.sub(" ", text)))


def transcribe(x: np.ndarray, threads: int) -> tuple[dict, list[tuple[float, np.ndarray]]]:
    import sherpa_onnx
    model, tokens, vad_model = ensure_models()
    rec = sherpa_onnx.OfflineRecognizer.from_sense_voice(model=str(model), tokens=str(tokens), num_threads=threads,
                                                         use_itn=True, language="")   # "" lets it detect the language
    parts = stretches(x, vad_model)
    lines, langs = [], []
    for start, samples in parts:
        st = rec.create_stream()
        st.accept_waveform(SR, samples)
        rec.decode_stream(st)
        text = (st.result.text or "").strip()
        if size_of(text) < 1:
            continue
        lang = _tag(getattr(st.result, "lang", ""))
        emo = _tag(getattr(st.result, "emotion", ""))
        got = _sentences(start, start + len(samples) / SR, text)
        for ln in got:
            if lang:
                ln["lang"] = lang
            if emo and emo not in ("neutral", "emo_unknown"):
                ln["emotion"] = emo
        lines += got
        if lang:
            langs.append(lang)
    lang = max(set(langs), key=langs.count) if langs else ""
    return {"ok": True, "engine": "SenseVoice small int8 (sherpa-onnx)", "language": lang, "lines": lines}, parts


def pitch(parts: list[tuple[float, np.ndarray]]) -> dict | None:
    """Median voice pitch over the spoken stretches (autocorrelation, 70–400 Hz): a hint at the voice, not a verdict."""
    frame, hop = int(0.04 * SR), int(0.02 * SR)
    lo, hi = int(SR / 400), int(SR / 70)
    win = np.hanning(frame).astype(np.float32)
    f0s = []
    for _, seg in parts:
        if len(seg) < frame * 2:
            continue
        idx = np.arange(0, len(seg) - frame, hop)
        fr = np.stack([seg[i:i + frame] for i in idx]) * win
        fr = fr - fr.mean(axis=1, keepdims=True)
        energy = (fr ** 2).sum(axis=1)
        keep = energy > max(1e-6, np.percentile(energy, 40))
        fr = fr[keep]
        if not len(fr):
            continue
        spec = np.fft.rfft(fr, n=2 * frame, axis=1)
        ac = np.fft.irfft(np.abs(spec) ** 2, axis=1)[:, :frame]
        ac = ac / np.maximum(ac[:, :1], 1e-9)
        band = ac[:, lo:hi + 1]
        k = band.argmax(axis=1)
        good = band[np.arange(len(k)), k] > 0.45
        f0s += list(SR / (lo + k[good]))
    if len(f0s) < 30:
        return None
    f = np.array(f0s)
    med = float(np.median(f))
    hint = "low (usually a male voice)" if med < 150 else "high (usually a female or child's voice)" if med > 190 else "in between"
    return {"median_hz": round(med, 1), "range_hz": [round(float(np.percentile(f, 20)), 1), round(float(np.percentile(f, 80)), 1)],
            "hint": hint}


def loudness(x: np.ndarray, spans: list[tuple[float, float]]) -> dict:
    """Level of the voice and of what plays between the voice: a music or sound bed shows as loud gaps."""
    hop = int(0.05 * SR)
    n = len(x) // hop
    if n < 4:
        return {}
    rms = np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(axis=1) + 1e-12)
    db = 20 * np.log10(rms)
    t = (np.arange(n) + 0.5) * 0.05
    speech = np.zeros(n, bool)
    near = np.zeros(n, bool)
    for a, b in spans:
        speech |= (t >= a) & (t <= b)
        near |= (t >= a - 0.2) & (t <= b + 0.2)
    gaps = ~near
    # 1.5 s of pauses in all before judging what plays under the voice; the quieter part of them, as
    # speech the voice detector missed sits in the pauses too and is loud
    out = {"speech_db": round(float(np.median(db[speech])), 1) if speech.any() else None,
           "gap_db": round(float(np.percentile(db[gaps], 30)), 1) if gaps.sum() >= 30 else None,
           "gap_seconds": round(float(gaps.sum() * 0.05), 1)}
    if out["gap_db"] is None:
        out["bed"] = "not heard (the voice hardly pauses, so what plays under it cannot be heard)"
    elif out["gap_db"] > -42 and (out["speech_db"] is None or out["gap_db"] > out["speech_db"] - 22):
        out["bed"] = "music or a sound bed plays under the voice"
    else:
        out["bed"] = "quiet between sentences (little or no music)"
    return out


# ------------------------------------------------------------------ pictures

def frames(video: Path, w: int, h: int, fps: float, threads: int):
    """(time, BGR frame) at `fps`, short side at most OCR_SHORT."""
    k = min(1.0, OCR_SHORT / min(w, h))
    fw, fh = int(round(w * k / 2) * 2), int(round(h * k / 2) * 2)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-threads", str(threads), "-i", str(video), "-an", "-vf",
                          f"fps={fps:.4f},scale={fw}:{fh}:flags=area", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                         stdout=subprocess.PIPE)
    size = fw * fh * 3
    i = 0
    try:
        while True:
            b = p.stdout.read(size)
            if len(b) < size:
                break
            yield (i + 0.5) / fps, np.frombuffer(b, np.uint8).reshape(fh, fw, 3)
            i += 1
    finally:
        p.stdout.close()
        p.wait()


def hexc(lab) -> str:
    px = cv2.cvtColor(np.uint8([[np.clip(lab, 0, 255)]]), cv2.COLOR_LAB2BGR)[0, 0]
    return "#%02x%02x%02x" % (int(px[2]), int(px[1]), int(px[0]))


def de(a, b) -> float:
    """Colour distance in OpenCV's 8-bit Lab (L scaled to 0–255): roughly 2.5 × ΔE76 on L, 1 × on a/b."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    return float(np.sqrt(((a[0] - b[0]) / 2.55) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2))


def kmeans(pts: np.ndarray, k: int) -> tuple[np.ndarray, np.ndarray]:
    pts = pts.astype(np.float32)
    k = max(1, min(k, len(pts)))
    cv2.setRNGSeed(7)
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 25, 0.5)
    _, lbl, cen = cv2.kmeans(pts, k, None, crit, 2, cv2.KMEANS_PP_CENTERS)
    return lbl.ravel(), cen


def text_style(frame: np.ndarray, box: tuple[int, int, int, int]) -> dict | None:
    """Fill, outline and box of one line of text. The letters are the colour that forms closed shapes inside the
    box without touching the margin around it; an outline is the colour hugging the letters that is neither the
    letters nor what lies around the line; a box is an even colour all round the line that differs from the
    picture further out."""
    H, W = frame.shape[:2]
    x0, y0, x1, y1 = box
    lh = max(6, y1 - y0)
    pad = max(3, int(0.3 * lh))
    X0, Y0, X1, Y1 = max(0, x0 - pad), max(0, y0 - pad), min(W, x1 + pad), min(H, y1 + pad)
    crop = frame[Y0:Y1, X0:X1]
    if crop.shape[0] < 8 or crop.shape[1] < 8:
        return None
    lab = cv2.cvtColor(crop, cv2.COLOR_BGR2LAB)
    ch, cw = lab.shape[:2]
    inner = np.zeros((ch, cw), bool)
    inner[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0] = True
    ring = ~inner
    if ring.sum() < 20:
        return None
    flat = lab.reshape(-1, 3)
    rng = np.random.default_rng(0)
    sel = rng.choice(len(flat), min(len(flat), 5000), replace=False)
    _, cen = kmeans(flat[sel], 5)
    lbl = np.argmin(((flat[:, None, :].astype(np.float32) - cen[None]) ** 2).sum(-1), axis=1).reshape(ch, cw)
    k = len(cen)
    ring_share = np.bincount(lbl[ring], minlength=k) / max(1, ring.sum())
    enclosed = np.zeros(k)
    enc = np.full((ch, cw), -1)
    for c in range(k):
        m = (lbl == c).astype(np.uint8)
        n, cc, stats, _ = cv2.connectedComponentsWithStats(m, connectivity=4)
        touch = set(np.unique(cc[ring & (m > 0)]).tolist())
        for j in range(1, n):
            if j in touch or stats[j, cv2.CC_STAT_AREA] < 4:
                continue
            enclosed[c] += stats[j, cv2.CC_STAT_AREA]
            enc[cc == j] = c
    if enclosed.sum() < 0.03 * inner.sum():
        return None
    around = int(np.argmax(ring_share))
    cands = [c for c in range(k) if enclosed[c] >= 0.15 * enclosed.max() and de(cen[c], cen[around]) > 18]
    if not cands:
        return None
    # the letters: of the well-enclosed colours, the one whose pixels sit deepest inside the glyphs and whose
    # strokes keep one width (a pen's): an outline, a halo, a marker band or the counters of letters vary more
    def shape(c):
        m = (enc == c).astype(np.uint8)
        if m.sum() < 4:
            return 0.0, 1.0
        dt = cv2.distanceTransform(m, cv2.DIST_L2, 3)
        ridge = (dt > 0) & (dt >= cv2.dilate(dt, np.ones((3, 3), np.uint8)))
        hw = dt[ridge]
        spread = float(hw.std() / hw.mean()) if hw.size > 5 and hw.mean() > 0 else 1.0
        return float(dt[m > 0].mean()), spread
    shapes = {c: shape(c) for c in cands}
    # a one-pixel fringe (anti-aliasing between two colours) is not a colour of the text
    cands = [c for c in cands if shapes[c][0] >= 1.2] or cands
    fill = max(cands, key=lambda c: enclosed[c] * (0.6 + shapes[c][0]) * float(np.exp(-4 * shapes[c][1])))
    fm = (lbl == fill) & inner
    out = {"fill": hexc(cen[fill])}
    # outline: the colour in a thin band just outside the letters
    band = cv2.dilate(fm.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & ~fm
    if band.sum() > 10:
        bc = np.bincount(lbl[band], minlength=k) / band.sum()
        s = int(np.argmax(bc))
        if s != fill and s != around and bc[s] > 0.35 and de(cen[s], cen[fill]) > 30:
            out["stroke"] = hexc(cen[s])
            thick = (lbl == s) & cv2.dilate(fm.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool) & ~fm
            per = max(1.0, cv2.Canny(fm.astype(np.uint8) * 255, 50, 150).astype(bool).sum())
            out["stroke_em"] = round(float(thick.sum() / per) / (lh / BOX_PER_EM), 3)
        elif s == around and around != fill and de(cen[around], cen[fill]) > 30 and ring_share[around] > 0.7:
            pass
    # a box behind the line: the margin is one even colour and differs from what lies further out
    far = frame[max(0, y0 - 2 * lh):min(H, y1 + 2 * lh), max(0, x0 - lh):min(W, x1 + lh)]
    if far.size and ring_share[around] > 0.75:
        fl = cv2.cvtColor(far, cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32)
        ring_px = flat[ring.ravel()].astype(np.float32)
        spread = float(np.median(np.abs(ring_px - np.median(ring_px, axis=0)).sum(axis=1)))
        if spread < 10 and de(np.median(fl, axis=0), cen[around]) > 25:
            out["box"] = hexc(cen[around])
    out["behind"] = hexc(cen[around])
    return out


def norm_text(s: str) -> str:
    return re.sub(r"[\s，。,.!！?？:：;；、\"'“”‘’()（）《》<>\[\]【】\-—_·…]", "", s)


def covered(a: str, b: str) -> float:
    """Share of a's characters found, in order, in b."""
    a, b = norm_text(a), norm_text(b)
    if not a or not b:
        return 0.0
    return sum(m.size for m in SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks()) / len(a)


def same_line(a: dict, b: dict) -> bool:
    ax0, ay0, ax1, ay1 = a["box"]
    bx0, by0, bx1, by1 = b["box"]
    h = max(ay1 - ay0, by1 - by0, 1e-6)
    if abs((ay0 + ay1) / 2 - (by0 + by1) / 2) > 0.6 * h:
        return False
    if min(ax1, bx1) - max(ax0, bx0) < -0.5 * h:
        return False
    ta, tb = norm_text(a["text"]), norm_text(b["text"])
    if not ta or not tb:
        return False
    if ta in tb or tb in ta:
        return True
    return SequenceMatcher(None, ta, tb, autojunk=False).ratio() >= 0.6


def read_text(video: Path, info: dict, threads: int, want_text: bool) -> tuple[list[dict], list, dict]:
    """OCR cues over the video and, from the same frames, per-shot colour and texture and the fixed layers."""
    W, H = info["w"], info["h"]
    dur = info["duration"]
    fps = min(OCR_FPS, OCR_MAX / max(dur, 1.0))
    ocr = None
    if want_text:
        from rapidocr_onnxruntime import RapidOCR
        ocr = RapidOCR(intra_op_num_threads=threads, inter_op_num_threads=1)
    cues: list[dict] = []
    open_: list[dict] = []
    small = []           # (t, 160-wide frame) for the fixed-layer and per-shot measures
    samples = []         # (t, frame with its short side 360, text boxes) for the per-shot measures
    step = 1.0 / fps
    t_ocr = 0.0
    for t, fr in frames(video, W, H, fps, threads):
        fh, fw = fr.shape[:2]
        short = min(fh, fw)
        lines = []
        if ocr is not None:
            t1 = time.time()
            res, _ = ocr(fr)
            t_ocr += time.time() - t1
            for pts, text, score in res or []:
                if float(score) < MIN_CONF or not norm_text(text):
                    continue
                p = np.array(pts, float)
                x0, y0 = p[:, 0].min(), p[:, 1].min()
                x1, y1 = p[:, 0].max(), p[:, 1].max()
                if y1 - y0 < 6:
                    continue
                st = text_style(fr, (int(x0), int(y0), int(x1), int(y1)))
                # a column of characters (calligraphy in a painting, a sign): its size is its width, not its length
                vertical = (y1 - y0) > 1.5 * (x1 - x0) and len(norm_text(text)) >= 2
                lines.append({"text": text.strip(), "conf": float(score), "box": [x0 / fw, y0 / fh, x1 / fw, y1 / fh],
                              "em": ((x1 - x0) if vertical else (y1 - y0)) / BOX_PER_EM / short, "style": st,
                              "vertical": vertical,
                              "tilt": float(np.degrees(np.arctan2(p[1, 1] - p[0, 1], max(1.0, p[1, 0] - p[0, 0]))))})
        # track lines into cues: same place, same or growing words, seen again within two samples
        still = []
        for c in open_:
            if c["last"] < t - 2.01 * step:
                cues.append(c)
            else:
                still.append(c)
        open_ = still
        for ln in lines:
            hit = next((c for c in open_ if c["last"] < t and same_line(c["obs"][-1], ln)), None)
            if hit:
                hit["obs"].append(ln)
                hit["last"] = t
            else:
                open_.append({"first": t, "last": t, "obs": [ln]})
        sm = cv2.resize(fr, (240, max(2, int(round(240 * fh / fw)))), interpolation=cv2.INTER_AREA)
        small.append((t, sm, [ln["box"] for ln in lines]))
        k = 360 / min(fh, fw)
        samples.append((t, cv2.resize(fr, (int(round(fw * k)), int(round(fh * k))), interpolation=cv2.INTER_AREA),
                        [ln["box"] for ln in lines]))
    cues += open_
    out = []
    for c in cues:
        obs = c["obs"]
        texts = [norm_text(o["text"]) for o in obs]
        longest = max(obs, key=lambda o: (len(norm_text(o["text"])), o["conf"]))
        grows = len(set(texts)) > 1 and all(a in b for a, b in zip(texts, texts[1:])) and len(texts[0]) < len(texts[-1])
        mode = max(set(texts), key=lambda x: (texts.count(x), len(x)))
        pick = longest if grows else next(o for o in obs if norm_text(o["text"]) == mode)
        box = np.median(np.array([o["box"] for o in obs]), axis=0)
        styles = [o["style"] for o in obs if o.get("style")]
        out.append({"start": round(c["first"] - step / 2, 2), "end": round(c["last"] + step / 2, 2), "text": pick["text"],
                    "box": [round(float(v), 4) for v in box], "em": round(float(np.median([o["em"] for o in obs])), 4),
                    "conf": round(float(np.mean([o["conf"] for o in obs])), 3), "seen": len(obs),
                    "grows": grows, "tilt": round(float(np.median([o["tilt"] for o in obs])), 1),
                    "vertical": 2 * sum(bool(o.get("vertical")) for o in obs) > len(obs),
                    "style": _vote(styles)})
    out.sort(key=lambda c: (c["start"], c["box"][1]))
    for i, c in enumerate(out, 1):
        c["id"] = f"t{i:03d}"
    fixed = fixed_layers(small, W, H)
    return out, samples, {"fps": round(fps, 3), "frames": len(small), "ocr_seconds": round(t_ocr, 1), "fixed": fixed}


def _vote(styles: list[dict]) -> dict:
    if not styles:
        return {}
    out = {}
    for key in ("fill", "stroke", "box", "behind"):
        vals = [s[key] for s in styles if s.get(key)]
        if key in ("stroke", "box") and len(vals) < 0.5 * len(styles):
            continue
        if vals:
            out[key] = _median_hex(vals)
    sw = [s["stroke_em"] for s in styles if s.get("stroke_em")]
    if "stroke" in out and sw:
        out["stroke_em"] = round(float(np.median(sw)), 3)
    return out


def _median_hex(vals: list[str]) -> str:
    lab = cv2.cvtColor(np.uint8([[[int(v[5:7], 16), int(v[3:5], 16), int(v[1:3], 16)] for v in vals]]), cv2.COLOR_BGR2LAB)[0].astype(float)
    # the colour group most lines agree on, then its median
    groups: list[list[int]] = []
    for i, c in enumerate(lab):
        for g in groups:
            if de(lab[g[0]], c) < 20:
                g.append(i)
                break
        else:
            groups.append([i])
    best = max(groups, key=len)
    return hexc(np.median(lab[best], axis=0))


def check_cuts(video: Path, info: dict, shots: list[dict], cues: list[dict], threads: int) -> tuple[list[dict], list[dict]]:
    """Which cuts only change the subtitle (a still template, a new line), or nothing visible: the shots on both
    sides are one.
    Compares the frames just before and after each cut outside the subtitle (and fixed-text) boxes."""
    if len(shots) < 2:
        return shots, []
    w, h = info["w"], info["h"]
    k = 160 / max(w, h)
    fw, fh = max(2, int(round(w * k / 2) * 2)), max(2, int(round(h * k / 2) * 2))
    r = subprocess.run(["ffmpeg", "-v", "error", "-threads", str(threads), "-i", str(video), "-an", "-vf",
                        f"scale={fw}:{fh}:flags=area,format=gray", "-f", "rawvideo", "-"], capture_output=True)
    n = len(r.stdout) // (fw * fh)
    if n < 4 or not info["duration"]:
        return shots, []
    g = np.frombuffer(r.stdout[:n * fw * fh], np.uint8).reshape(n, fh, fw)
    fps = n / info["duration"]
    texts = [c for c in cues if c["kind"] in ("subtitle", "persistent")]
    step = np.concatenate([np.abs(np.diff(g[k:k + 501].astype(np.int16), axis=0)).mean(axis=(1, 2))
                           for k in range(0, n - 1, 500)])                  # step[j]: frame j → j+1
    near = max(3, int(round(0.12 * fps)))
    wide = max(2, int(round(0.25 * fps)))
    rows = []
    for s in shots[1:]:
        t = s["start"]
        i = int(round(t * fps))
        # the detector's time and the decoded frame index can be a frame or two apart: find the frame where the
        # picture actually changes, and compare one frame before it with one frame after it
        lo, hi = max(0, i - near), min(n - 2, i + near)
        j = lo + int(np.argmax(step[lo:hi + 1])) if hi >= lo else min(max(i, 0), n - 2)
        mask = np.zeros((fh, fw), bool)
        for c in texts:
            if c["start"] <= t + 0.75 and c["end"] >= t - 0.75:
                x0, y0, x1, y1 = c["box"]
                ph = (y1 - y0) * 0.5
                mask[max(0, int((y0 - ph) * fh)):int((y1 + ph) * fh) + 1, max(0, int((x0 - 0.03) * fw)):int((x1 + 0.03) * fw) + 1] = True

        def diff(p: int, q: int):
            d = np.abs(g[max(0, p)].astype(np.int16) - g[min(n - 1, q)].astype(np.int16))
            out, ins = d[~mask], d[mask]
            return out, ins, (float((out > 25).mean()) if out.size else 0.0)

        outside, inside, moved = diff(j - 1, j + 2)
        kind = "picture"
        if inside.size and moved < 0.02 and float(outside.mean()) < 3 and float(inside.mean()) > 4:
            kind = "subtitle"
        elif moved < 0.01 and float(outside.mean()) < 2 and (not inside.size or float(inside.mean()) < 4):
            # nothing changes from frame to frame: a spike in the detector, or a slow dissolve; a quarter of a
            # second either side tells them apart
            w_out, _, w_moved = diff(j - wide, j + wide)
            kind = "none" if w_moved < 0.02 and float(w_out.mean()) < 4 else "picture"
        rows.append({"t": t, "at": round(j / fps, 3), "kind": kind, "outside": round(float(outside.mean()), 1),
                     "moved": round(moved, 3), "inside": round(float(inside.mean()), 1) if inside.size else None})
    merged: list[dict] = []
    for s, row in zip(shots, [None] + rows):
        if row and row["kind"] in ("subtitle", "none") and merged:
            merged[-1]["end"] = s["end"]
            merged[-1]["rows"] += 1
        else:
            merged.append({"start": s["start"], "end": s["end"], "rows": 1, "cut": s.get("cut", 1.0)})
    # one picture fading into the next has no one-frame jump for the cut detector: find those inside the shots
    hard = [m["start"] for m in merged[1:]]
    for d in dissolves(g, fps, hard):
        for k, m in enumerate(merged):
            if m["start"] + 0.5 <= d["t"] <= m["end"] - 0.5:
                merged[k:k + 1] = [{**m, "end": d["t"]}, {"start": d["t"], "end": m["end"], "rows": 1, "cut": 0.0, "dissolve": True}]
                rows.append({"t": d["t"], "at": d["t"], "kind": "dissolve", "moved": d["moved"], "blend": d["res"]})
                break
    rows.sort(key=lambda r: r["t"])
    for i, m in enumerate(merged, 1):
        m["id"] = f"s{i:02d}"
    return merged, rows


def dissolves(g: np.ndarray, fps: float, cuts: list[float], lag_s: float = 0.3) -> list[dict]:
    """Times where one picture fades into another: the frame in the middle is a blend of the frames a moment
    before and after it, and a large part of the picture changes. A pan or a zoom is not a blend; a title
    fading in changes too little of the picture."""
    n = len(g)
    lag = max(2, int(round(lag_s * fps)))
    st = max(1, int(round(fps / 30)))
    hits = []
    for t in range(lag, n - lag, st):
        if any(abs(t / fps - c) < lag_s + 0.1 for c in cuts):
            continue
        a, m, b = g[t - lag].astype(np.float32), g[t].astype(np.float32), g[t + lag].astype(np.float32)
        d = a - b
        moved = float((np.abs(d) > 25).mean())
        if moved < 0.2:
            continue
        alpha = float(((m - b) * d).sum() / max(float((d * d).sum()), 1.0))
        if not 0.2 < alpha < 0.8:
            continue
        dm = float(np.abs(d).mean())
        res = float(np.abs(m - (alpha * a + (1 - alpha) * b)).mean())
        near_end = min(float(np.abs(m - a).mean()), float(np.abs(m - b).mean()))
        if res < 0.3 * dm and res < 0.6 * near_end:
            hits.append((t, alpha, moved, res / dm))
    out: list[dict] = []
    run: list[tuple] = []
    for h in hits + [(10 ** 9, 0.0, 0.0, 0.0)]:
        if run and h[0] - run[-1][0] > 2 * st:
            best = min(run, key=lambda x: abs(x[1] - 0.5))
            t = round(best[0] / fps, 3)
            if out and t - out[-1]["t"] < 2 * lag_s + 0.15:     # one dissolve seen twice
                if abs(best[1] - 0.5) < out[-1]["_a"]:
                    out[-1].update(t=t, moved=round(best[2], 2), res=round(best[3], 2), _a=abs(best[1] - 0.5))
            else:
                out.append({"t": t, "moved": round(best[2], 2), "res": round(best[3], 2), "_a": abs(best[1] - 0.5)})
            run = []
        run.append(h)
    for o in out:
        o.pop("_a")
    return out


def _crop(fr: np.ndarray, boxes: list, bars: dict | None) -> tuple[np.ndarray, list]:
    """The picture inside black bars, with the text boxes moved into it."""
    if not bars:
        return fr, boxes
    fh, fw = fr.shape[:2]
    x, y, w, h = bars["x"], bars["y"], bars["w"], bars["h"]
    crop = fr[int(y * fh):int((y + h) * fh), int(x * fw):int((x + w) * fw)]
    moved = [((b[0] - x) / w, (b[1] - y) / h, (b[2] - x) / w, (b[3] - y) / h) for b in boxes]
    return crop, [b for b in moved if b[2] > 0 and b[3] > 0 and b[0] < 1 and b[1] < 1]


def shot_visuals(shots: list[dict], shot_frames: dict, bars: dict | None = None) -> list[dict]:
    out = []
    for s in shots:
        fs = shot_frames.get(s["id"]) or []
        if not fs:
            out.append({"id": s["id"]})
            continue
        pick = [fs[0], fs[len(fs) // 2], fs[-1]] if len(fs) >= 3 else fs
        labs, borders, busy, motion, textures, windows = [], [], [], [], [], []
        natural, tones, chromas, vivid = [], [], [], []
        for _, fr, boxes in pick:
            fr, boxes = _crop(fr, boxes, bars)
            fh, fw = fr.shape[:2]
            n_, r_, c_ = _naturalness(fr, boxes)
            natural.append(n_)
            tones.append(r_)
            chromas.append(c_)
            vivid.append(_vivid_pixels(fr))
            sm = cv2.resize(fr, (192, max(2, int(round(192 * fh / fw)))), interpolation=cv2.INTER_AREA)
            sh, sw_ = sm.shape[:2]
            mask = np.ones((sh, sw_), bool)
            for x0, y0, x1, y1 in boxes:
                mask[max(0, int(y0 * sh) - 1):int(y1 * sh) + 2, max(0, int(x0 * sw_) - 1):int(x1 * sw_) + 2] = False
            lab = cv2.cvtColor(sm, cv2.COLOR_BGR2LAB)
            labs.append(lab.reshape(-1, 3))
            bm = np.zeros((sh, sw_), bool)
            e = max(2, int(0.08 * min(sh, sw_)))
            bm[:e, :] = bm[-e:, :] = True
            bm[:, :e] = bm[:, -e:] = True
            borders.append(lab[bm & mask])
            # busy blocks: photo or footage has detail and many colours everywhere; a drawn graphic is mostly flat
            g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY).astype(np.float32)
            bs = max(8, int(min(fh, fw) / 24))
            gh, gw = fh // bs, fw // bs
            blk = g[:gh * bs, :gw * bs].reshape(gh, bs, gw, bs).std(axis=(1, 3))
            tmask = np.ones((gh, gw), bool)
            for x0, y0, x1, y1 in boxes:
                tmask[max(0, int(y0 * gh) - 1):int(y1 * gh) + 2, max(0, int(x0 * gw) - 1):int(x1 * gw) + 2] = False
            b = (blk > 14) & tmask
            busy.append(float(b.sum() / max(1, tmask.sum())))
            windows.append(_window(b))
            # texture of the calm part: fine detail on what is otherwise flat (paper, crumple, grain)
            lap = np.abs(cv2.Laplacian(g, cv2.CV_32F, ksize=3))
            calm = cv2.resize(((blk < 14) & tmask).astype(np.uint8), (gw * bs, gh * bs), interpolation=cv2.INTER_NEAREST).astype(bool)
            if calm.sum() > 0.1 * calm.size:
                textures.append(float(np.median(lap[:gh * bs, :gw * bs][calm])))
        for (_, a, _), (_, b, _) in zip(pick, pick[1:]):
            if a.shape == b.shape:
                motion.append(float(np.abs(a.astype(np.int16) - b.astype(np.int16)).mean()))
        allpx = np.concatenate(labs)
        rng = np.random.default_rng(1)
        lbl, cen = kmeans(allpx[rng.choice(len(allpx), min(len(allpx), 6000), replace=False)], 6)
        share = np.bincount(lbl, minlength=len(cen)) / len(lbl)
        bpx = np.concatenate(borders) if borders and sum(len(b) for b in borders) else allpx
        bl = np.argmin(((bpx[:, None, :].astype(np.float32) - cen[None]) ** 2).sum(-1), axis=1)
        bshare = np.bincount(bl, minlength=len(cen)) / max(1, len(bl))
        bg = int(np.argmax(share * 0.65 + bshare * 0.35))   # the colour of most of the picture, edges counting extra
        chroma = np.sqrt((cen[:, 1] - 128) ** 2 + (cen[:, 2] - 128) ** 2)
        far = [c for c in range(len(cen)) if c != bg and share[c] > 0.015 and de(cen[c], cen[bg]) > 35]
        fg = max(far, key=lambda c: share[c] * de(cen[c], cen[bg])) if far else None
        acc = [c for c in far if c != fg and chroma[c] > 22 and share[c] > 0.008]
        accent = max(acc, key=lambda c: chroma[c] * (share[c] ** 0.5)) if acc else None
        b = float(np.median(busy))
        tex = float(np.median(textures)) if textures else None
        nat, tone, chroma90 = float(np.median(natural)), float(np.median(tones)), float(np.median(chromas))
        if tone < 80 and chroma90 < 12:
            pic = "drawn graphic or text"        # marks on one plain or textured surface (paper, crumple, a board)
        elif nat >= 0.5:
            pic = "photo or footage"             # also a painting or a detailed drawing: the eye tells them apart
        elif nat < 0.2:
            pic = "drawn graphic or text"
        else:
            pic = "graphic with pictures"
        win = next((w for w in windows if w), None) if b <= 0.75 else None
        row = {"id": s["id"], "picture": pic, "busy": round(b, 2), "natural": round(nat, 2),
               "colors": [{"hex": hexc(cen[c]), "share": round(float(share[c]), 3)} for c in np.argsort(-share)],
               "bg": hexc(cen[bg]), "fg": hexc(cen[fg]) if fg is not None else None,
               "accent": hexc(cen[accent]) if accent is not None else None,
               "motion": round(float(np.mean(motion)), 1) if motion else None}
        vc = _vivid_colours(vivid)
        if vc:
            row["vivid"] = vc
        if tex is not None:
            row["texture"] = {"detail": round(tex, 2),
                              "kind": "flat" if tex < 1.2 else "fine texture (paper, crumple, grain)" if tex < 6 else "strong texture"}
        if win:
            row["window"] = win
        out.append(row)
    return out


def _vivid_pixels(fr: np.ndarray) -> tuple[np.ndarray, int]:
    """The strongly coloured pixels of a frame (Lab, 0–255 scale), and how many pixels it has."""
    fh, fw = fr.shape[:2]
    W = 384
    sm = cv2.resize(fr, (W, max(2, int(round(W * fh / fw)))), interpolation=cv2.INTER_AREA)
    lab = cv2.cvtColor(sm, cv2.COLOR_BGR2LAB).astype(np.float32).reshape(-1, 3)
    light = lab[:, 0] * 100 / 255
    chroma = np.sqrt((lab[:, 1] - 128) ** 2 + (lab[:, 2] - 128) ** 2)
    return lab[(chroma > 32) & (light > 25) & (light < 97)], lab.shape[0]


def _vivid_colours(parts: list[tuple[np.ndarray, int]], top: int = 3) -> list[dict]:
    """The bright colours a shot uses, however thin: a red figure, yellow and blue lines, a marked word. The
    k-means palette averages a thin line into the background; these are measured on the vivid pixels alone,
    grouped by hue. share: of the whole picture."""
    total = sum(n for _, n in parts)
    lab = np.concatenate([p for p, _ in parts]) if parts else np.zeros((0, 3), np.float32)
    if not total or len(lab) < 0.0005 * total:
        return []
    a, b = lab[:, 1] - 128, lab[:, 2] - 128
    chroma = np.sqrt(a * a + b * b)
    bins = (np.degrees(np.arctan2(b, a)) % 360 // 30).astype(int)
    cnt = np.bincount(bins, minlength=12)
    out = []
    for k in np.argsort(-cnt)[:top + 1]:
        if cnt[k] < max(0.0003 * total, 0.12 * len(lab)):
            continue
        sel = bins == k
        strong = sel & (chroma >= np.median(chroma[sel]))
        out.append({"hex": hexc(np.median(lab[strong], axis=0)), "share": round(float(cnt[k] / total), 4)})
    return out[:top]


def _naturalness(fr: np.ndarray, boxes: list) -> tuple[float, float, float]:
    """(natural, tonal range, chroma) of a frame outside its text boxes. natural: the share of small blocks whose
    pixels vary continuously (shading, grain, blur: a photo, footage or a painting), not just between two flat
    colours (a drawn line, a letter, a cartoon's fill). Dark, soft footage has little contrast but is natural."""
    fh, fw = fr.shape[:2]
    W, bs = 256, 8
    sm = cv2.resize(fr, (W, max(bs, int(round(W * fh / fw)))), interpolation=cv2.INTER_AREA)
    g = cv2.cvtColor(sm, cv2.COLOR_BGR2GRAY).astype(np.float32)
    gh, gw = g.shape[0] // bs, g.shape[1] // bs
    blk = g[:gh * bs, :gw * bs].reshape(gh, bs, gw, bs).transpose(0, 2, 1, 3).reshape(gh, gw, bs * bs)
    std = blk.std(-1)
    below = blk <= blk.mean(-1, keepdims=True)
    res = np.zeros((gh, gw), np.float32)
    for part in (below, ~below):
        cnt = part.sum(-1)
        s1 = np.where(part, blk, 0).sum(-1)
        s2 = np.where(part, blk * blk, 0).sum(-1)
        res += np.maximum(s2 - s1 * s1 / np.maximum(cnt, 1), 0)
    res = np.sqrt(res / (bs * bs))          # what is left after splitting each block into two flat colours
    keep = np.ones((gh, gw), bool)
    pix = np.ones(g.shape, bool)
    for x0, y0, x1, y1 in boxes:
        keep[max(0, int(y0 * gh)):int(np.ceil(y1 * gh)), max(0, int(x0 * gw)):int(np.ceil(x1 * gw))] = False
        pix[max(0, int(y0 * g.shape[0])):int(np.ceil(y1 * g.shape[0])),
            max(0, int(x0 * g.shape[1])):int(np.ceil(x1 * g.shape[1]))] = False
    if keep.sum() < 0.2 * keep.size:
        keep[:] = True
        pix[:] = True
    natural = float(((res > 3.0) & (std > 4) & keep).sum() / keep.sum())
    lum = g[pix]
    p5, p95 = np.percentile(lum, [5, 95])
    lab = cv2.cvtColor(sm, cv2.COLOR_BGR2LAB).astype(np.float32)
    chroma = np.sqrt((lab[..., 1] - 128) ** 2 + (lab[..., 2] - 128) ** 2)[pix]
    return natural, float(p95 - p5), float(np.percentile(chroma, 90))


def _window(b: np.ndarray) -> dict | None:
    """A rectangle of picture inside a calm frame (a photo or video window in a template)."""
    gh, gw = b.shape
    m = cv2.morphologyEx(b.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    n, cc, stats, _ = cv2.connectedComponentsWithStats(m, connectivity=4)
    if n <= 1:
        return None
    j = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    x, y, w, h, area = stats[j]
    frac = (w * h) / (gw * gh)
    if not (0.12 <= frac <= 0.8) or area < 0.6 * w * h:
        return None
    return {"x": round(x / gw, 3), "y": round(y / gh, 3), "w": round(w / gw, 3), "h": round(h / gh, 3)}


def _lines(prof: np.ndarray, min_strength: float) -> list[int]:
    """Peaks of an edge profile: positions where an edge runs across most of the frame in most frames."""
    out = []
    for i in range(1, len(prof) - 1):
        if prof[i] >= min_strength and prof[i] >= prof[i - 1] and prof[i] >= prof[i + 1]:
            if out and i - out[-1] <= 2:
                if prof[i] > prof[out[-1]]:
                    out[-1] = i
                continue
            out.append(i)
    return out


def fixed_layers(small: list, W: int, H: int) -> dict:
    """What never changes: black bars, a template frame around a picture window, bands, a logo or watermark.
    Template edges are lines that run across the frame in most samples; between them a band either stays
    (part of the template) or changes (the content)."""
    if len(small) < 6:
        return {}
    stack = np.stack([f.astype(np.float32) for _, f, _ in small])
    n, gh, gw = stack.shape[:3]
    gray = stack.mean(axis=3)
    sd = stack.std(axis=0).mean(axis=2)
    fixed = sd < 6
    out: dict = {"share": round(float(fixed.mean()), 3)}
    # lines across the frame (template edges, bar edges), present in most samples
    dy = np.abs(np.diff(gray, axis=1)) > 14            # n × gh-1 × gw
    dx = np.abs(np.diff(gray, axis=2)) > 14            # n × gh × gw-1
    hprof = np.median(dy.mean(axis=2), axis=0)          # share of the width the edge covers, typical frame
    vprof = np.median(dx.mean(axis=1), axis=0)
    hl = [y + 1 for y in _lines(hprof, 0.55)]
    vl = [x + 1 for x in _lines(vprof, 0.55)]
    cuts_y = [0] + hl + [gh]
    cuts_x = [0] + vl + [gw]

    def change(y0, y1, x0, x1):
        """How much a region changes over the video (mean distance from its median frame)."""
        reg = gray[:, y0:y1, x0:x1]
        if reg.size == 0:
            return 0.0
        return float(np.abs(reg - np.median(reg, axis=0)).mean())
    bands = []
    for y0, y1 in zip(cuts_y, cuts_y[1:]):
        if y1 - y0 < 2:
            continue
        mean = stack[:, y0:y1].mean(axis=(0, 1, 2))
        bands.append({"y": round(y0 / gh, 3), "h": round((y1 - y0) / gh, 3), "change": round(change(y0, y1, 0, gw), 1),
                      "colour": "#%02x%02x%02x" % (int(mean[2]), int(mean[1]), int(mean[0])),
                      "detail": round(float(np.abs(np.diff(gray[:, y0:y1], axis=2)).mean()), 1)})
    if len(bands) > 1:
        out["bands"] = bands
    # bars: an even, unchanging band along an edge (black bars, a plain strip); the picture is inside them
    def even(y0, y1, x0, x1):
        reg = stack[:, y0:y1, x0:x1]
        return reg.size > 0 and float(reg.std()) < 6 and change(y0, y1, x0, x1) < 2
    content = [0, 0, gw, gh]
    if hl and hl[0] <= 0.3 * gh and even(0, hl[0], 0, gw):
        content[1] = hl[0]
    if hl and gh - hl[-1] <= 0.3 * gh and even(hl[-1], gh, 0, gw):
        content[3] = hl[-1]
    if vl and vl[0] <= 0.3 * gw and even(0, gh, 0, vl[0]):
        content[0] = vl[0]
    if vl and gw - vl[-1] <= 0.3 * gw and even(0, gh, vl[-1], gw):
        content[2] = vl[-1]
    if content != [0, 0, gw, gh]:
        parts = [stack[:, :content[1]], stack[:, content[3]:], stack[:, :, :content[0]], stack[:, :, content[2]:]]
        px = np.concatenate([q.reshape(-1, 3) for q in parts if q.size])
        c = px.mean(axis=0)
        out["bars"] = {"x": round(content[0] / gw, 3), "y": round(content[1] / gh, 3), "w": round((content[2] - content[0]) / gw, 3),
                       "h": round((content[3] - content[1]) / gh, 3), "colour": "#%02x%02x%02x" % (int(c[2]), int(c[1]), int(c[0]))}
    # static bands along the top and bottom edge, each unlike the band next to it: a template's frame or a caption
    # strip (a still picture filling the frame changes as little, but it is not cut off by a line in another
    # colour). The shots are measured inside them.
    def lab_of(hexs: str) -> np.ndarray:
        rgb = [int(hexs[i:i + 2], 16) for i in (1, 3, 5)]
        return cv2.cvtColor(np.uint8([[rgb[::-1]]]), cv2.COLOR_BGR2LAB)[0, 0].astype(np.float32)
    lo_y, hi_y = content[1] / gh, content[3] / gh
    edges: list[dict] = []
    inside = [b for b in bands if b["y"] + b["h"] > lo_y + 0.005 and b["y"] < hi_y - 0.005]
    for order in (inside, inside[::-1]):
        took = 0.0
        for i, b in enumerate(order):
            nxt = order[i + 1] if i + 1 < len(order) else None
            if (b["change"] >= 4 or took + b["h"] > 0.35 or nxt is None
                    or (nxt["change"] < 4 and de(lab_of(b["colour"]), lab_of(nxt["colour"])) < 20)):
                break
            if b in edges:
                break
            edges.append({**b, "side": "top" if order is inside else "bottom"})
            took += b["h"]
    if edges:
        top_e = max([b["y"] + b["h"] for b in edges if b["side"] == "top"], default=lo_y)
        bot_e = min([b["y"] for b in edges if b["side"] == "bottom"], default=hi_y)
        if bot_e - top_e >= 0.3:
            out["edges"] = edges
            out["inner"] = {"x": round(content[0] / gw, 3), "y": round(top_e, 3), "w": round((content[2] - content[0]) / gw, 3),
                            "h": round(bot_e - top_e, 3)}
    # a window: inside the picture, the band between two template lines that changes most while the bands
    # around it stay (a template's video or photo window)
    inner = [y for y in hl if content[1] < y < content[3]]
    ys = [content[1]] + inner + [content[3]]
    if len(ys) >= 3:
        segs = [(a, b, change(a, b, content[0], content[2])) for a, b in zip(ys, ys[1:]) if b - a >= 0.08 * gh]
        if len(segs) >= 2:
            a, b, ch = max(segs, key=lambda s: s[2] * (s[1] - s[0]))
            rest = [s[2] for s in segs if s[0] != a]
            if ch > 8 and ch > 1.5 * max(rest) and ch > 2 * float(np.median(rest)) and (b - a) < 0.9 * (content[3] - content[1]):
                xs = [content[0]] + [x for x in vl if content[0] < x < content[2]] + [content[2]]
                x0, x1 = content[0], content[2]
                if len(xs) >= 3:   # a window narrower than the frame: the widest changing column span
                    cols = [(p, q, change(a, b, p, q)) for p, q in zip(xs, xs[1:]) if q - p >= 0.08 * gw]
                    if cols:
                        p, q, _ = max(cols, key=lambda s: s[2] * (s[1] - s[0]))
                        x0, x1 = p, q
                out["window"] = {"x": round(x0 / gw, 3), "y": round(a / gh, 3), "w": round((x1 - x0) / gw, 3),
                                 "h": round((b - a) / gh, 3), "change": round(ch, 1), "around": round(max(rest), 1)}
    rows = fixed.mean(axis=1)
    top = 0
    while top < gh and rows[top] > 0.85:
        top += 1
    bot = gh
    while bot > 0 and rows[bot - 1] > 0.85:
        bot -= 1
    if top >= 0.04 * gh:
        out["top_band"] = round(top / gh, 3)
    if bot <= 0.96 * gh:
        out["bottom_band"] = round(1 - bot / gh, 3)
    if out.get("top_band") or out.get("bottom_band") or out.get("window") or out.get("bars") or out["share"] > 0.2:
        out["mean_frame"] = np.median(stack, axis=0).astype(np.uint8)   # written by the caller as a picture, then dropped
    # small fixed islands inside what moves: a logo or watermark
    core = fixed.copy()
    core[:max(top, content[1])] = False
    core[min(bot, content[3]):] = False
    moving = ~fixed
    if moving.mean() > 0.3:
        k, cc, stats, _ = cv2.connectedComponentsWithStats(core.astype(np.uint8), connectivity=8)
        marks = []
        for j in range(1, k):
            x, y, w, h, area = stats[j]
            if 6 <= area <= 0.04 * gh * gw and w < 0.4 * gw:
                ring = cv2.dilate((cc == j).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & (cc != j)
                if moving[ring].mean() > 0.6:
                    marks.append({"x": round(x / gw, 3), "y": round(y / gh, 3), "w": round(w / gw, 3), "h": round(h / gh, 3)})
        if marks:
            out["marks"] = sorted(marks, key=lambda m: -m["w"] * m["h"])[:4]
    return out


# ------------------------------------------------------------------ what the text is

def classify(cues: list[dict], lines: list[dict], dur: float, portrait: bool) -> dict:
    """subtitle: the lane of changing lines that carries the words (matched against what is said when there is
    speech); persistent: on screen most of the time (a brand, a series title, a handle or watermark);
    title: large text; label: the rest."""
    for c in cues:
        c["kind"] = "label"
        said = " ".join(ln["text"] for ln in lines if ln["end"] >= c["start"] - 0.6 and ln["start"] <= c["end"] + 0.6)
        c["heard"] = round(covered(c["text"], said), 2) if said else 0.0
    for c in cues:
        if c["end"] - c["start"] >= max(0.55 * dur, 6.0) or (c["end"] - c["start"] >= 0.35 * dur and c["seen"] >= 8):
            c["kind"] = "persistent"
    free = [c for c in cues if c["kind"] != "persistent" and c["end"] - c["start"] <= 9]
    lanes: list[list[dict]] = []
    for c in sorted(free, key=lambda c: (c["box"][1] + c["box"][3]) / 2):
        cy = (c["box"][1] + c["box"][3]) / 2
        for lane in lanes:
            ly = np.median([(x["box"][1] + x["box"][3]) / 2 for x in lane])
            lem = np.median([x["em"] for x in lane])
            if abs(cy - ly) < 0.03 and abs(c["em"] - lem) < 0.45 * lem:
                lane.append(c)
                break
        else:
            lanes.append([c])
    have_speech = bool(lines)

    def score(lane):
        distinct = len({norm_text(c["text"]) for c in lane})
        heard = float(np.mean([c["heard"] for c in lane])) if have_speech else 0.0
        span = sum(c["end"] - c["start"] for c in lane) / max(dur, 1e-6)
        return distinct * (0.3 + heard * 2 if have_speech else 1.0) + 3 * span
    sub_lane = []
    good = [ln for ln in lanes if len({norm_text(c["text"]) for c in ln}) >= (3 if dur > 12 else 2)]
    if good:
        best = max(good, key=score)
        if not have_speech or np.mean([c["heard"] for c in best]) >= 0.35:
            sub_lane = best
    for c in sub_lane:
        # with a voice, a line in the lane that says none of it is something else passing through (a formula, a sign)
        c["kind"] = "subtitle" if not have_speech or c["heard"] >= 0.25 else "label"
    # two-line subtitles: a lane right above the subtitle lane, starting together with it
    if sub_lane:
        sy = np.median([c["box"][1] for c in sub_lane])
        sem = np.median([c["em"] for c in sub_lane])
        for lane in lanes:
            if lane is sub_lane:
                continue
            ly = np.median([(x["box"][1] + x["box"][3]) / 2 for x in lane])
            if 0 < sy - ly < 2.2 * sem * (16 / 9 if portrait else 1) and abs(np.median([x["em"] for x in lane]) - sem) < 0.3 * sem:
                together = sum(any(abs(c["start"] - s["start"]) < 0.6 for s in sub_lane) for c in lane)
                if together >= 0.6 * len(lane):
                    for c in lane:
                        c["kind"] = "subtitle"
    sub = [c for c in cues if c["kind"] == "subtitle"]
    sub_em = float(np.median([c["em"] for c in sub])) if sub else None
    for c in cues:
        # a title is set across the frame; a column of characters is writing inside a picture (or a sign)
        # and has two characters or more: one big character alone is a seal, a sign or calligraphy in the picture
        if (c["kind"] == "label" and not c.get("vertical") and len(norm_text(c["text"])) >= 2
                and (c["em"] >= (1.45 * sub_em if sub_em else 0.075) or c["em"] >= 0.1)):
            c["kind"] = "title"
    return summarize(cues, sub_em)


def _align(cs: list[dict]) -> str:
    cx = [(c["box"][0] + c["box"][2]) / 2 for c in cs]
    x0 = [c["box"][0] for c in cs]
    if np.mean([abs(v - 0.5) < 0.06 for v in cx]) >= 0.6:
        return "centre"
    if np.std(x0) < 0.03:
        return "left" if np.median(x0) < 0.5 else "right"
    return "mixed"


def summarize(cues: list[dict], sub_em: float | None) -> dict:
    def style_of(cs):
        st = _vote([c["style"] for c in cs if c.get("style")])
        return st
    out: dict = {}
    sub = [c for c in cues if c["kind"] == "subtitle"]
    if sub:
        chars = [size_of(c["text"]) for c in sub]
        durs = [c["end"] - c["start"] for c in sub]
        out["subtitle"] = {"count": len(sub), "y": round(float(np.median([(c["box"][1] + c["box"][3]) / 2 for c in sub])), 3),
                           "x": round(float(np.median([(c["box"][0] + c["box"][2]) / 2 for c in sub])), 3),
                           "size": round(sub_em, 4), "align": _align(sub),
                           "chars": [int(np.median(chars)), int(max(chars))], "seconds": round(float(np.median(durs)), 2),
                           "style": style_of(sub)}
    titles = [c for c in cues if c["kind"] == "title"]
    if titles:
        out["title"] = {"count": len(titles), "size": [round(float(np.median([c["em"] for c in titles])), 4),
                                                       round(float(max(c["em"] for c in titles)), 4)],
                        "align": _align(titles), "tilted": int(sum(abs(c["tilt"]) > 3 for c in titles)),
                        "grows": int(sum(c["grows"] for c in titles)), "style": style_of(titles)}
    pers = [c for c in cues if c["kind"] == "persistent"]
    if pers:
        out["persistent"] = [{"text": c["text"], "box": c["box"], "size": c["em"], "style": c.get("style", {}),
                              "corner": _corner(c["box"])} for c in pers]
    labels = [c for c in cues if c["kind"] == "label"]
    if labels:
        out["label"] = {"count": len(labels), "size": round(float(np.median([c["em"] for c in labels])), 4),
                        "style": style_of(labels)}
    return out


def _corner(b) -> str:
    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    v = "top" if cy < 0.2 else "bottom" if cy > 0.8 else "middle"
    h = "left" if cx < 0.3 else "right" if cx > 0.7 else "centre"
    return f"{v} {h}"


# ------------------------------------------------------------------ main

def probe(video: Path) -> dict:
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:format=duration",
                        "-of", "json", str(video)], capture_output=True, text=True)
    j = json.loads(r.stdout or "{}")
    s = (j.get("streams") or [{}])[0]
    return {"w": int(s.get("width") or 0), "h": int(s.get("height") or 0), "duration": float((j.get("format") or {}).get("duration") or 0)}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("video")
    p.add_argument("--shots", required=True)
    p.add_argument("-o", "--out", required=True)
    p.add_argument("--size", help="WxH after rotation (from skills.py); else probed")
    p.add_argument("--no-speech", action="store_true")
    p.add_argument("--no-text", action="store_true")
    p.add_argument("--threads", type=int, default=4)
    a = p.parse_args()
    video = Path(a.video)
    shots = json.loads(Path(a.shots).read_text(encoding="utf-8"))
    info = probe(video)
    if a.size:
        info["w"], info["h"] = (int(v) for v in a.size.lower().split("x"))
    cv2.setNumThreads(a.threads)
    t0 = time.time()
    doc: dict = {"schema": "viralfactory/study-media/v1", "video": str(video)}
    speech_spans = []
    lines: list[dict] = []
    if not a.no_speech:
        x = read_audio(video)
        if x is None:
            doc["speech"] = {"ok": False, "reason": "no sound track"}
        else:
            try:
                heard, parts = transcribe(x, a.threads)
                lines = heard["lines"]
                speech_spans = [(s, s + len(v) / SR) for s, v in parts]
                spoken = sum(b - a_ for a_, b in speech_spans)
                chars = sum(size_of(ln["text"]) for ln in lines)
                heard.update({"speech_seconds": round(spoken, 1), "chars": chars,
                              "chars_per_second": round(chars / spoken, 2) if spoken else None,
                              "first_word": round(lines[0]["start"], 2) if lines else None,
                              "voice": pitch(parts), "sound": {**loudness(x, speech_spans), "lufs": lufs(video)}})
                # a narrated video says something most of the time; a few words over music are not narration
                heard["narration"] = chars >= 10 and chars / max(info["duration"], 1.0) >= 0.8
                if not heard["narration"]:
                    heard["voice"] = None
                    heard["note"] = "almost nothing is said (music or sounds): the words on screen carry the script"
                doc["speech"] = heard
            except Exception as exc:   # offline on first use, a broken wheel: the study goes on without the words
                doc["speech"] = {"ok": False, "reason": f"{type(exc).__name__}: {str(exc)[:160]}"}
                print(f"  speech recognition failed: {doc['speech']['reason']}", file=sys.stderr)
    t1 = time.time()
    cues, samples, meta = read_text(video, info, a.threads, not a.no_text)
    fixed = meta.pop("fixed", {})
    mean = fixed.pop("mean_frame", None)
    out = Path(a.out)
    if mean is not None:
        big = cv2.resize(mean, (480, max(2, int(round(480 * mean.shape[0] / mean.shape[1])))), interpolation=cv2.INTER_NEAREST)
        cv2.imwrite(str(out.with_name("fixed-layers.jpg")), big)
        fixed["picture"] = "fixed-layers.jpg"
    portrait = info["h"] > info["w"]
    narrated = lines if (doc.get("speech") or {}).get("narration") else []
    doc["text"] = {"cues": cues, **(classify(cues, narrated, info["duration"], portrait) if cues else {}), **meta}
    merged, cut_rows = check_cuts(video, info, shots, cues, a.threads)
    groups = {}
    for m in merged:
        got = [x for x in samples if m["start"] <= x[0] < m["end"]]
        if not got and samples:     # a shot shorter than the sampling step: its nearest sample
            got = [min(samples, key=lambda x: abs(x[0] - (m["start"] + m["end"]) / 2))]
        if len(got) > 9:
            got = [got[round(i * (len(got) - 1) / 8)] for i in range(9)]
        groups[m["id"]] = got
    doc["shots"] = shot_visuals(merged, groups, fixed.get("inner") or fixed.get("bars"))
    doc["cuts"] = cut_rows
    doc["merged_shots"] = merged
    doc["fixed"] = fixed
    doc["seconds"] = {"speech": round(t1 - t0, 1), "pictures": round(time.time() - t1, 1)}
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
