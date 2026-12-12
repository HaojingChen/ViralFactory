#!/usr/bin/env python3
"""Qwen3-TTS runner: synthesize a batch of lines with one voice. Runs in the TTS environment
(torch + qwen-tts), on the CPU unless VF_TTS_DEVICE=cuda (set it only where the GPU is yours,
e.g. inside a cluster job: a shared machine's GPUs belong to its scheduler); scripts/voice.py
prepares the request.

  python qwen3_tts.py REQUEST.json

REQUEST.json:
  {"voice": {"mode": "preset" | "design" | "clone",
             "speaker": "Vivian",            preset: one of the CustomVoice speakers
             "instruct": "语速稍快，轻松",       preset: optional style; design: the voice described
             "language": "Chinese",
             "ref_audio": "voice/ref.wav",   clone: a recording of the voice (3 s or more)
             "ref_text": "…"},               clone: what it says (optional, better with it)
   "items": [{"id": "abc123", "text": "…", "out": "voice/cache/abc123.wav"}],
   "models": {"preset": "Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice", ...}   optional
   "design_ref": "voice/design-ref.wav"}    design: where the designed reference is kept

design = VoiceDesign makes one reference sentence in the described voice (kept in
design_ref and reused), then Base clones it for every line, so all lines share one voice.
Prints one JSON line per item ({"id", "out", "seconds"}) and a final {"done": n}.
"""
import json
import os
import sys
import time
from pathlib import Path

import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel

MODELS = {"preset": "Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice",
          "design": "Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign",
          "clone": "Qwen/Qwen3-TTS-12Hz-1.7B-Base"}
DESIGN_REF_TEXT = {"Chinese": "大家好，今天我们用三分钟，把这件事从头到尾讲清楚。",
                   "English": "Hi everyone, today we will walk through this story from start to finish in three minutes."}
BATCH = int(os.environ.get("TTS_BATCH", "8"))


CUDA = os.environ.get("VF_TTS_DEVICE", "cpu").startswith("cuda") and torch.cuda.is_available()


def load(name: str):
    cuda = CUDA
    kw = {"device_map": os.environ.get("VF_TTS_DEVICE", "cuda:0") if cuda else "cpu", "dtype": torch.bfloat16 if cuda else torch.float32}
    try:
        import flash_attn  # noqa: F401
        if cuda:
            kw["attn_implementation"] = "flash_attention_2"
    except ImportError:
        pass
    t = time.time()
    m = Qwen3TTSModel.from_pretrained(name, **kw)
    print(json.dumps({"loaded": name, "device": kw["device_map"], "seconds": round(time.time() - t, 1)}), flush=True)
    return m


def write(item, wav, sr):
    out = Path(item["out"])
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".part.wav")
    sf.write(str(tmp), wav, sr)
    os.replace(tmp, out)
    print(json.dumps({"id": item["id"], "out": str(out), "seconds": round(len(wav) / sr, 3)}, ensure_ascii=False), flush=True)


def main():
    req = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    v, items = req["voice"], req["items"]
    models = {**MODELS, **(req.get("models") or {})}
    lang = v.get("language") or "Chinese"
    mode = v.get("mode", "preset")
    if not items:
        print(json.dumps({"done": 0}))
        return
    if mode == "preset":
        m = load(models["preset"])
        for k in range(0, len(items), BATCH):
            part = items[k:k + BATCH]
            wavs, sr = m.generate_custom_voice(text=[i["text"] for i in part], language=[lang] * len(part),
                                               speaker=[v.get("speaker", "Vivian")] * len(part),
                                               instruct=[v.get("instruct", "")] * len(part))
            for i, w in zip(part, wavs):
                write(i, w, sr)
    else:
        if mode == "design":
            ref = Path(req.get("design_ref") or "design-ref.wav")
            ref_text = v.get("ref_text") or DESIGN_REF_TEXT.get(lang, DESIGN_REF_TEXT["English"])
            if not ref.exists():
                d = load(models["design"])
                wavs, sr = d.generate_voice_design(text=ref_text, language=lang, instruct=v["instruct"])
                write({"id": "design-ref", "out": str(ref)}, wavs[0], sr)
                del d
                if CUDA:
                    torch.cuda.empty_cache()
            ref_audio = str(ref)
        else:
            ref_audio, ref_text = v["ref_audio"], v.get("ref_text")
        m = load(models["clone"])
        prompt = m.create_voice_clone_prompt(ref_audio=ref_audio, ref_text=ref_text,
                                             x_vector_only_mode=not ref_text)
        for k in range(0, len(items), BATCH):
            part = items[k:k + BATCH]
            wavs, sr = m.generate_voice_clone(text=[i["text"] for i in part], language=[lang] * len(part),
                                              voice_clone_prompt=prompt)
            for i, w in zip(part, wavs):
                write(i, w, sr)
    print(json.dumps({"done": len(items)}), flush=True)


if __name__ == "__main__":
    main()
