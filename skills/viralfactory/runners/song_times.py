#!/usr/bin/env python3
"""A song, measured for a lyric video: its beats, where a voice sings, and what the voice is heard to sing.
Runs in the study environment (numpy; sherpa-onnx with SenseVoice for `--listen`), called by scripts/lyrics.py;
not meant to be run by hand.

  song_times.py SONG -o OUT.json [--listen] [--language zh|en|yue|ja|ko] [--threads 2]

OUT.json:
  {"duration": s, "bpm": 98.2, "beats": [s, ...], "downbeats": [s, ...],
   "vocal": [[t, level 0–1], ...]        every 0.1 s: how much the voice band stands out (a rough guide)
   "heard": [[token, s], ...]}           --listen: SenseVoice over 8 s windows (4 s apart), each token
                                          kept from the window whose middle it is nearest; times in the song

Beats: an onset envelope (log spectral flux, 10 ms), the tempo from its autocorrelation (weighted towards
70–160 bpm), then the beats by dynamic programming (Ellis 2007), each nudged to the strongest onset within 30 ms.
Downbeats: of the four phases of a bar, the one whose beats carry the most low-band onset.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

SR = 16000
HOP = 160            # 10 ms
NFFT = 1024


def pcm(f: str, threads: int = 2) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-threads", str(threads), "-i", f, "-ac", "1", "-ar", str(SR),
                          "-f", "s16le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768


def spectrogram(x: np.ndarray) -> np.ndarray:
    """|STFT| (frames × bins), 10 ms hop."""
    n = 1 + max(0, (len(x) - NFFT) // HOP)
    win = np.hanning(NFFT).astype(np.float32)
    out = np.empty((n, NFFT // 2 + 1), dtype=np.float32)
    for a in range(0, n, 2048):                      # in blocks: a long song stays within memory
        b = min(n, a + 2048)
        idx = np.arange(a, b)[:, None] * HOP + np.arange(NFFT)[None, :]
        out[a:b] = np.abs(np.fft.rfft(x[idx] * win, axis=1))
    return out


def onset_env(S: np.ndarray, lo: float = 0, hi: float = SR / 2) -> np.ndarray:
    f = np.fft.rfftfreq(NFFT, 1 / SR)
    band = (f >= lo) & (f < hi)
    L = np.log1p(100 * S[:, band])
    d = np.maximum(0.0, np.diff(L, axis=0, prepend=L[:1])).sum(axis=1)
    k = 41                                            # take away the local mean (0.4 s), keep the rises
    m = np.convolve(d, np.ones(k) / k, mode="same")
    e = np.maximum(0.0, d - m)
    return e / (e.std() + 1e-9)


def tempo(env: np.ndarray, fps: float = SR / HOP) -> float:
    n = len(env)
    e = env - env.mean()
    ac = np.fft.irfft(np.abs(np.fft.rfft(e, 2 * n)) ** 2)[:n]
    bpms = np.arange(60.0, 200.0, 0.25)
    lags = fps * 60 / bpms
    vals = np.interp(lags, np.arange(n), ac)
    prior = np.exp(-0.5 * (np.log2(bpms / 110.0) / 0.9) ** 2)   # most songs sit between 70 and 160
    # a beat also has a strong double lag: count it, so the tempo does not drop an octave on a sparse onset
    vals2 = np.interp(2 * lags, np.arange(n), ac)
    score = (vals + 0.5 * vals2) * prior
    return float(bpms[int(np.argmax(score))])


def beat_track(env: np.ndarray, bpm: float, fps: float = SR / HOP, tight: float = 100.0) -> np.ndarray:
    period = fps * 60 / bpm
    n = len(env)
    score = env.astype(np.float64).copy()
    back = -np.ones(n, dtype=np.int64)
    lo, hi = int(round(period / 2)), int(round(period * 2))
    offs = np.arange(-hi, -lo + 1)
    pen = -tight * np.log(-offs / period) ** 2
    for t in range(hi, n):
        cand = score[t + offs] + pen
        k = int(np.argmax(cand))
        score[t] = env[t] + cand[k]
        back[t] = t + offs[k]
    # end on the best score in the last beat period
    t = int(n - hi + np.argmax(score[n - hi:])) if n > hi else int(np.argmax(score))
    beats = []
    while t >= 0:
        beats.append(t)
        t = int(back[t])
    beats = np.array(beats[::-1])
    # nudge each to the strongest onset within 30 ms
    w = 3
    beats = np.array([b - w + int(np.argmax(env[max(0, b - w):b + w + 1])) if b - w >= 0 else b for b in beats])
    # drop a leading run of beats in silence
    th = 0.15 * np.median(env[beats]) if len(beats) else 0
    keep = np.where(np.convolve(env, np.ones(int(period)) / period, "same")[beats] > th)[0]
    return beats[keep[0]:] / fps if len(keep) else beats / fps


def downbeats(beats: np.ndarray, low_env: np.ndarray, fps: float = SR / HOP) -> np.ndarray:
    if len(beats) < 8:
        return beats[:1]
    idx = np.clip((beats * fps).astype(int), 0, len(low_env) - 1)
    strength = np.array([low_env[max(0, i - 2):i + 3].max() for i in idx])
    phase = int(np.argmax([strength[k::4].sum() for k in range(4)]))
    return beats[phase::4]


def vocal_curve(S: np.ndarray, step: int = 10) -> list:
    """How much the voice band (300–3400 Hz, its middle) stands out over the rest, every 0.1 s, 0–1."""
    f = np.fft.rfftfreq(NFFT, 1 / SR)
    v = S[:, (f >= 300) & (f < 3400)].sum(axis=1)
    rest = S[:, (f < 150) | (f >= 5000)].sum(axis=1) + 1e-6
    r = np.log(v / rest + 1e-6)
    lvl = np.log(v + 1e-6)
    n = len(r) // step
    r = r[: n * step].reshape(n, step).mean(axis=1)
    lvl = lvl[: n * step].reshape(n, step).mean(axis=1)
    z = (r - np.percentile(r, 10)) / (np.percentile(r, 95) - np.percentile(r, 10) + 1e-9)
    loud = (lvl - np.percentile(lvl, 5)) / (np.percentile(lvl, 95) - np.percentile(lvl, 5) + 1e-9)
    c = np.clip(0.6 * z + 0.4 * loud, 0, 1)
    return [[round(k * step * HOP / SR, 2), round(float(x), 3)] for k, x in enumerate(c)]


def listen(x: np.ndarray, threads: int, language: str = "") -> list:
    import sherpa_onnx
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    import study_media as M
    model, tokens, _ = M.ensure_models()
    rec = sherpa_onnx.OfflineRecognizer.from_sense_voice(model=str(model), tokens=str(tokens), num_threads=threads,
                                                         use_itn=False, language=language)
    win, hop = 8.0, 4.0           # short windows: over music, SenseVoice hears far more in 8 s than in 24
    out, t0, dur = [], 0.0, len(x) / SR
    while t0 < dur:
        a, b = int(t0 * SR), int(min(dur, t0 + win) * SR)
        st = rec.create_stream()
        st.accept_waveform(SR, x[a:b])
        rec.decode_stream(st)
        r = st.result
        mid = t0 + (b - a) / SR / 2
        for tok, ts in zip(r.tokens, r.timestamps):
            t = t0 + float(ts)
            out.append((abs(t - mid), round(t, 3), tok, t0))
        if b >= len(x):
            break
        t0 += hop
    # each moment from the window whose middle is nearest: a window's edges hear words cut in half
    starts = sorted({o[3] for o in out})
    keep = []
    for d, t, tok, w0 in out:
        best = min(starts, key=lambda w: abs(t - (w + min(win, dur - w) / 2)))
        if w0 == best:
            keep.append([tok, t])
    keep.sort(key=lambda z: z[1])
    return keep


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("song")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--listen", action="store_true")
    ap.add_argument("--threads", type=int, default=2)
    ap.add_argument("--language", default="", help="the song's language for SenseVoice (zh, en, yue, ja, ko); empty: it guesses")
    a = ap.parse_args()
    x = pcm(a.song, a.threads)
    S = spectrogram(x)
    env = onset_env(S)
    bpm = tempo(env)
    beats = beat_track(env, bpm)
    low = onset_env(S, 0, 200)
    res = {"duration": round(len(x) / SR, 3), "bpm": round(bpm, 2),
           "beats": [round(float(b), 3) for b in beats],
           "downbeats": [round(float(b), 3) for b in downbeats(beats, low)],
           "vocal": vocal_curve(S)}
    if a.listen:
        res["heard"] = listen(x, a.threads, a.language)
    out = Path(a.out)
    tmp = out.with_name(out.name + ".part")
    tmp.write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, out)
    print(json.dumps({"out": str(out), "bpm": res["bpm"], "beats": len(res["beats"]),
                      "heard": len(res.get("heard", []))}))


if __name__ == "__main__":
    main()
