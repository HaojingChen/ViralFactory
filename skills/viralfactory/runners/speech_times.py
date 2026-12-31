#!/usr/bin/env python3
"""When each spoken character of a voice line is said, for subtitles that change as their first word is
heard. Runs in the study environment (numpy + sherpa-onnx; `vf.py setup --install --study`) with its
SenseVoice model, whose CTC output carries a time for every token (60 ms steps). A word at the start of the line or
after a pause then takes the moment its sound really starts (snap): the model tends to report the first word late and
one after a pause early, by up to 0.15 s.

  python speech_times.py REQUEST.json

REQUEST: {"items": [{"wav": "/abs/line.wav", "out": "/abs/line.times.json"}, ...]}
Each out gets {"engine": ..., "duration": s, "text": heard, "tokens": [[token, seconds], ...]}, written whole
(a rename); one JSON line per item is printed. The caller lines the tokens up with the script it knows.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import study_media as M  # noqa: E402  (its model files and their checks)

SR = 16000


def pcm(f: str) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-threads", "1", "-i", f, "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768


HOP = 80            # 5 ms
PAUSE, EARLY, LATE = 0.12, 0.2, 0.12        # seconds: a pause that counts, and how far a word is moved to the sound's start


def starts(x: np.ndarray) -> list[tuple[float, float]]:
    """Where the voice starts: (since when it was quiet, when the sound starts), the line's own start first."""
    n = len(x) // HOP
    if n < 20:
        return []
    c = np.concatenate([[0.0], np.cumsum(x.astype(np.float64) ** 2)])
    a = np.arange(n) * HOP
    lo, hi = np.maximum(0, a - HOP // 2), np.minimum(len(x), a + HOP + HOP // 2)
    db = 10 * np.log10((c[hi] - c[lo]) / (hi - lo) + 1e-12)
    on = db > max(-55.0, float(np.percentile(db, 95)) - 30)
    out, quiet = [], 0
    for i in range(n):
        if on[i]:
            if i and not on[i - 1] and (not out or (i - quiet) * HOP / SR >= PAUSE):
                out.append((quiet * HOP / SR, i * HOP / SR))
            elif i == 0:
                out.append((0.0, 0.0))
            quiet = i + 1
    return out


def snap(times: list[float], x: np.ndarray) -> list[float]:
    """The token times with the first one after each pause (and the line's first) moved to where its sound starts."""
    t = list(times)
    for k, (quiet, on) in enumerate(starts(x)):
        near = [i for i, v in enumerate(t) if (v >= quiet + 0.03 or k == 0) and on - EARLY <= v <= on + (0.2 if k == 0 else LATE)]
        if near:
            t[near[0]] = on
    for i in range(1, len(t)):
        t[i] = max(t[i], t[i - 1])
    return t


def main() -> None:
    req = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    import sherpa_onnx
    model, tokens, _ = M.ensure_models()
    rec = sherpa_onnx.OfflineRecognizer.from_sense_voice(model=str(model), tokens=str(tokens), num_threads=2,
                                                         use_itn=False, language="")
    for it in req["items"]:
        x = pcm(it["wav"])
        st = rec.create_stream()
        st.accept_waveform(SR, x)
        rec.decode_stream(st)
        r = st.result
        toks = [[t, round(float(s), 3)] for t, s in zip(r.tokens, snap(list(r.timestamps), x))]
        out = Path(it["out"])
        tmp = out.with_name(out.name + ".part")
        tmp.write_text(json.dumps({"engine": "SenseVoice small int8 (sherpa-onnx)", "duration": round(len(x) / SR, 3),
                                   "text": r.text, "tokens": toks}, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, out)
        print(json.dumps({"out": str(out), "tokens": len(toks)}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
