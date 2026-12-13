#!/usr/bin/env python3
"""When each spoken character of a voice line is said, for subtitles that change as their first word is
heard. Runs in the study environment (numpy + sherpa-onnx; `vf.py setup --install --study`) with its
SenseVoice model, whose CTC output carries a time for every token (60 ms steps).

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
        toks = [[t, round(float(s), 3)] for t, s in zip(r.tokens, r.timestamps)]
        out = Path(it["out"])
        tmp = out.with_name(out.name + ".part")
        tmp.write_text(json.dumps({"engine": "SenseVoice small int8 (sherpa-onnx)", "duration": round(len(x) / SR, 3),
                                   "text": r.text, "tokens": toks}, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, out)
        print(json.dumps({"out": str(out), "tokens": len(toks)}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
