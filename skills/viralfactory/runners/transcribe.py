#!/usr/bin/env python3
"""What a recording says and when each word is said, for a film narrated by the user's own voice. Runs in
the study environment (`vf.py setup --install --study`): Silero VAD finds where the voice speaks,
SenseVoice (sherpa-onnx, punctuation on) hears each stretch with a time for every token.

  python transcribe.py RECORDING OUT.json        RECORDING: any audio or video file ffmpeg reads

OUT: {"engine": ..., "duration": s, "stretches": [[start, end], ...],
      "tokens": [[token, seconds], ...]}  (the whole recording; punctuation tokens included)
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import study_media as M  # noqa: E402  (its audio reader, voice finder and model files)


def main() -> None:
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    x = M.read_audio(src)
    if x is None:
        sys.exit(f"error: no sound in {src} (or shorter than 2 s)")
    import sherpa_onnx
    model, tokens, vad = M.ensure_models()
    rec = sherpa_onnx.OfflineRecognizer.from_sense_voice(model=str(model), tokens=str(tokens), num_threads=2,
                                                         use_itn=True, language="")
    toks, spans = [], []
    for start, samples in M.stretches(x, vad):
        st = rec.create_stream()
        st.accept_waveform(M.SR, samples)
        rec.decode_stream(st)
        r = st.result
        spans.append([round(start, 3), round(start + len(samples) / M.SR, 3)])
        toks += [[t, round(start + float(s), 3)] for t, s in zip(r.tokens, r.timestamps) if not t.startswith("<|")]
    tmp = out.with_name(out.name + ".part")
    tmp.write_text(json.dumps({"engine": "Silero VAD + SenseVoice small int8 (sherpa-onnx)", "duration": round(len(x) / M.SR, 3),
                               "stretches": spans, "tokens": toks}, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, out)
    print(json.dumps({"out": str(out), "stretches": len(spans), "tokens": len(toks)}))


if __name__ == "__main__":
    main()
