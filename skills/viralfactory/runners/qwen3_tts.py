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
   "items": [{"id": "abc123", "text": "…", "out": "voice/cache/abc123.wav",
              "instruct": "…"},              preset: this line's own style (else the voice's)
             {"group": [{"id", "text", "out"}, …], "instruct": "…"}],
   "models": {"preset": "Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice", ...}   optional
   "design_ref": "voice/design-ref.wav"}    design: where the designed reference is kept

A group is a few lines said in one breath, as one passage: the voice hears where each sentence
goes, so its tune and pace run on from line to line instead of starting afresh every time. The
passage is then cut at the pauses between its lines (the pause nearest where each line should
end by its length); each line gets its own file and `<out>.json` with "gap_after", the pause
the voice made after it. When no clean cut is found, its lines are said one by one instead.

design = VoiceDesign makes one reference sentence in the described voice (kept in
design_ref and reused), then Base clones it for every line, so all lines share one voice.
Prints one JSON line per line ({"id", "out", "seconds"}) and a final {"done": n}.
"""
import json
import os
import re
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel

MODELS = {"preset": "Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice",
          "design": "Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign",
          "clone": "Qwen/Qwen3-TTS-12Hz-1.7B-Base"}
DESIGN_REF_TEXT = {"Chinese": "大家好，今天我们用三分钟，把这件事从头到尾讲清楚。",
                   "English": "Hi everyone, today we will walk through this story from start to finish in three minutes."}
BATCH = int(os.environ.get("TTS_BATCH", "8"))
END = "。！？!?…."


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


def write(item, wav, sr, gap_after=None):
    out = Path(item["out"])
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".part.wav")
    sf.write(str(tmp), wav, sr)
    os.replace(tmp, out)
    side = out.with_suffix(".json")
    if gap_after is not None:
        side.write_text(json.dumps({"gap_after": round(float(gap_after), 3)}), encoding="utf-8")
    elif side.exists():
        side.unlink()
    print(json.dumps({"id": item["id"], "out": str(out), "seconds": round(len(wav) / sr, 3)}, ensure_ascii=False), flush=True)


def joined(texts):
    """The lines as one passage: each ends a sentence, so the voice pauses between them."""
    return "".join(t.strip() if t.strip()[-1:] in END + "，,；;：:" else t.strip() + "。" for t in texts)


def weight(text):
    """About how long a line takes to say, in syllables: a Chinese character one, a digit one, a Latin word one
    and a half; a pause mark inside the line a little."""
    t = re.sub(r"\*\*|[|｜]", "", text)
    cjk = len(re.findall(r"[\u3400-\u9fff]", t))
    digits = len(re.findall(r"[0-9]", t))
    words = len(re.findall(r"[A-Za-z]+", t))
    marks = len(re.findall(r"[，,、；;：:]", t))
    return max(1.0, cjk + digits + 1.5 * words + 0.6 * marks)


def split(wav, sr, texts):
    """Cut a passage of len(texts) lines at the pauses between them: [(segment, gap_after), …] or None.

    The pauses are the stretches of 80 ms or more at least 32 dB under the loudest part. The cut after line k is
    the pause nearest where line k should end by its share of the syllables, the pauses taken in order, a longer
    pause slightly preferred; a cut that would leave a line far shorter or longer than its share fails."""
    n = len(texts)
    hop = max(1, int(0.01 * sr))
    x = np.asarray(wav, dtype=np.float32)
    if x.ndim > 1:
        x = x.mean(axis=1)
    frames = len(x) // hop
    if frames < 10:
        return None
    rms = np.sqrt(np.mean(x[:frames * hop].reshape(frames, hop) ** 2, axis=1) + 1e-12)
    db = 20 * np.log10(rms + 1e-9)
    quiet = db < db.max() - 32
    voiced = np.flatnonzero(~quiet)
    if len(voiced) < 2:
        return None
    a, b = voiced[0], voiced[-1] + 1
    runs, k = [], a
    while k < b:
        if quiet[k]:
            j = k
            while j < b and quiet[j]:
                j += 1
            if j - k >= 8:
                runs.append((k, j))
            k = j
        else:
            k += 1
    if len(runs) < n - 1:
        return None
    w = np.array([weight(t) for t in texts])
    cum = np.cumsum(w)[:-1] / w.sum()
    span = b - a
    want = a + cum * span
    # the best increasing choice of n-1 pauses: cost = distance from where the line should end (in shares of the
    # passage), less a little for a longer pause
    m = len(runs)
    centre = np.array([(p + q) / 2 for p, q in runs])
    length = np.array([q - p for p, q in runs])
    cost = np.abs(centre[None, :] - want[:, None]) / span - 0.002 * np.minimum(length, 60)[None, :]
    inf = 1e9
    best = np.full((n - 1, m), inf)
    back = np.zeros((n - 1, m), dtype=int)
    best[0] = cost[0]
    for i in range(1, n - 1):
        run_min, arg = inf, -1
        for j in range(m):
            if j - 1 >= 0 and best[i - 1, j - 1] < run_min:
                run_min, arg = best[i - 1, j - 1], j - 1
            if arg >= 0:
                best[i, j] = run_min + cost[i, j]
                back[i, j] = arg
    j = int(np.argmin(best[n - 2]))
    if best[n - 2, j] >= inf / 2:
        return None
    pick = [j]
    for i in range(n - 2, 0, -1):
        j = int(back[i, j])
        pick.append(j)
    pick = pick[::-1]
    # each cut near its place, each line about as long as its share
    if any(abs(centre[j] - want[i]) > 0.12 * span + 60 for i, j in enumerate(pick)):
        return None
    cuts = [a] + [int(centre[j]) for j in pick] + [b]
    share = w / w.sum() * span
    for i in range(n):
        got = cuts[i + 1] - cuts[i]
        if not 0.5 * share[i] <= got <= 1.8 * share[i] + 40:
            return None
    edge = int(0.05 * sr)
    out = []
    for i in range(n):
        s0 = max(0, cuts[i] * hop - (edge if i == 0 else 0))
        s1 = min(len(x), cuts[i + 1] * hop + (edge if i == n - 1 else 0))
        gap = (length[pick[i]] * hop / sr) if i < n - 1 else None
        out.append((x[s0:s1], gap))
    return out


def run(m, mode, lang, v, prompt, utts):
    """Say each utterance ({"text", "instruct"}): the waveforms, in order, and the sample rate."""
    wavs_all, sr = [], 24000
    for k in range(0, len(utts), BATCH):
        part = utts[k:k + BATCH]
        if mode == "preset":
            wavs, sr = m.generate_custom_voice(text=[u["text"] for u in part], language=[lang] * len(part),
                                               speaker=[v.get("speaker", "Vivian")] * len(part),
                                               instruct=[u.get("instruct", v.get("instruct", "")) for u in part])
        else:
            wavs, sr = m.generate_voice_clone(text=[u["text"] for u in part], language=[lang] * len(part),
                                              voice_clone_prompt=prompt)
        wavs_all += list(wavs)
    return wavs_all, sr


def main():
    req = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    v, items = req["voice"], req["items"]
    models = {**MODELS, **(req.get("models") or {})}
    lang = v.get("language") or "Chinese"
    mode = v.get("mode", "preset")
    if not items:
        print(json.dumps({"done": 0}))
        return
    prompt = None
    if mode == "preset":
        m = load(models["preset"])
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
    utts = []
    for it in items:
        lines = it["group"] if "group" in it else [it]
        text = joined([ln["text"] for ln in lines]) if len(lines) > 1 else lines[0]["text"]
        utts.append({"text": text, "instruct": it.get("instruct", v.get("instruct", "")), "lines": lines})
    wavs, sr = run(m, mode, lang, v, prompt, utts)
    done, again = 0, []
    for u, w in zip(utts, wavs):
        if len(u["lines"]) == 1:
            write(u["lines"][0], w, sr)
            done += 1
            continue
        parts = split(w, sr, [ln["text"] for ln in u["lines"]])
        if parts is None:
            print(json.dumps({"group": [ln["id"] for ln in u["lines"]], "split": "failed, saying them one by one"}), flush=True)
            again += [{"text": ln["text"], "instruct": u["instruct"], "lines": [ln]} for ln in u["lines"]]
            continue
        for ln, (seg, gap) in zip(u["lines"], parts):
            write(ln, seg, sr, gap)
            done += 1
    if again:
        wavs, sr = run(m, mode, lang, v, prompt, again)
        for u, w in zip(again, wavs):
            write(u["lines"][0], w, sr)
            done += 1
    print(json.dumps({"done": done}), flush=True)


if __name__ == "__main__":
    main()
