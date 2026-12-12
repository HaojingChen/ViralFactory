#!/usr/bin/env python3
"""Voice-over: synthesize a project's lines with one voice and lay them out on a timeline.

  voice.py speakers                          the preset voices
  voice.py make PROJECT_DIR [--via "PREFIX"] [--dry-run]
                                             synthesize what is missing, then lay out
  voice.py layout PROJECT_DIR                lay out again (after changing pauses)

PROJECT_DIR/voice/voice.json (written by the agent or the editor):
  {"voice": {"mode": "preset", "speaker": "Serena", "instruct": "语速稍快，亲切", "language": "Chinese"},
   "gap": 0.25,                                   pause between lines, seconds
   "lines": [{"id": "l01", "text": "…", "pause_after": 0.6}, …]}

  mode preset  one of the speakers below, `instruct` optional (emotion, pace)
  mode design  `instruct` describes the voice ("30岁男声，低沉，新闻播报感"); one reference
               sentence is made in that voice and every line is cloned from it
  mode clone   `ref_audio` a recording (3 s or more) of the voice, `ref_text` what it says

Every line is cached by its text and the voice (voice/cache/<key>.wav), so changing one
line, or a pause, redoes only that line, or nothing. After synthesis:
  voice/lines.json     each line with its file, start, end and duration on the timeline
  voice/narration.wav  all lines with their pauses, one track

The runner (runners/qwen3_tts.py) needs the TTS environment: `vf.py setup --install --tts`
makes one in $VF_HOME/tts and it is found by itself; otherwise set VF_TTS_PYTHON to its
python (or VF_TTS_CMD to a whole command that takes the request file). --via puts a
prefix in front, e.g. a scheduler's "srun -p gpu --gres=gpu:1 --time=00:30:00".

Python standard library only (the runner is separate).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shlex
import subprocess
import sys
import time
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNNER = HERE.parent / "runners" / "qwen3_tts.py"
SPEAKERS = [  # Qwen3-TTS CustomVoice
    ("Vivian", "年轻女声，明亮、略带个性", "Chinese"),
    ("Serena", "年轻女声，温暖、温柔", "Chinese"),
    ("Uncle_Fu", "成熟男声，低沉、醇厚", "Chinese"),
    ("Dylan", "年轻北京男声，清亮自然", "Chinese (Beijing)"),
    ("Eric", "成都男声，活泼、略沙哑", "Chinese (Sichuan)"),
    ("Ryan", "男声，节奏感强", "English"),
    ("Aiden", "美式男声，阳光、清晰", "English"),
    ("Ono_Anna", "日语女声，俏皮轻快", "Japanese"),
    ("Sohee", "韩语女声，温暖、富有感情", "Korean"),
]
VOICE_KEYS = ("mode", "speaker", "instruct", "language", "ref_audio", "ref_text")


def load(root: Path) -> dict:
    f = root / "voice" / "voice.json"
    if not f.exists():
        sys.exit(f"error: {f} not found (see voice.py --help for its format)")
    cfg = json.loads(f.read_text(encoding="utf-8"))
    v = cfg.setdefault("voice", {})
    v.setdefault("mode", "preset")
    v.setdefault("language", "Chinese")
    if v["mode"] == "preset":
        v.setdefault("speaker", "Serena")
        if v["speaker"].lower() not in {s[0].lower() for s in SPEAKERS}:
            sys.exit(f"error: unknown speaker {v['speaker']!r}; see voice.py speakers")
    elif v["mode"] == "design" and not v.get("instruct"):
        sys.exit("error: mode design needs instruct (the voice described in words)")
    elif v["mode"] == "clone" and not v.get("ref_audio"):
        sys.exit("error: mode clone needs ref_audio")
    ids = [ln.get("id") for ln in cfg.get("lines", [])]
    if len(ids) != len(set(ids)) or not all(ids):
        sys.exit("error: every line needs a unique id")
    return cfg


def line_key(voice: dict, text: str) -> str:
    v = {k: voice.get(k) for k in VOICE_KEYS if voice.get(k)}
    if v.get("ref_audio"):  # a changed recording is a new voice
        p = Path(v["ref_audio"])
        v["ref_audio"] = hashlib.sha1(p.read_bytes()).hexdigest()[:12] if p.exists() else v["ref_audio"]
    return hashlib.sha1(json.dumps([v, text.strip()], ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:14]


def default_tts_python() -> Path:
    base = Path(os.environ.get("VF_HOME") or Path.home() / ".viralfactory") / "tts"
    return base / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def runner_cmd(via: str | None) -> list[str]:
    if os.environ.get("VF_TTS_CMD"):
        cmd = shlex.split(os.environ["VF_TTS_CMD"])
    elif os.environ.get("VF_TTS_PYTHON"):
        cmd = [os.environ["VF_TTS_PYTHON"], str(RUNNER)]
    elif default_tts_python().is_file():     # made by `vf setup --install --tts`
        cmd = [str(default_tts_python()), str(RUNNER)]
    else:
        sys.exit("error: no voice environment. Run `python scripts/vf.py setup --install --tts`, or set VF_TTS_PYTHON "
                 "to the python of a TTS environment (torch + qwen-tts), or VF_TTS_CMD to a command that takes the request file")
    return (shlex.split(via) if via else []) + cmd


def make(root: Path, via: str | None, dry: bool) -> None:
    cfg = load(root)
    v = cfg["voice"]
    vdir = root / "voice"
    todo = []
    for ln in cfg["lines"]:
        key = line_key(v, ln["text"])
        out = vdir / "cache" / f"{key}.wav"
        ln["_file"] = out
        if not out.exists() and ln["text"].strip():
            todo.append({"id": key, "text": ln["text"].strip(), "out": str(out)})
    uniq = list({t["id"]: t for t in todo}.values())
    print(f"{len(cfg['lines'])} lines, {len(uniq)} to synthesize ({v['mode']}"
          + (f", {v.get('speaker')}" if v["mode"] == "preset" else "") + ")")
    if uniq and not dry:
        req = {"voice": v, "items": uniq}
        if v["mode"] == "design":
            dk = hashlib.sha1(json.dumps([v.get("instruct"), v.get("language"), v.get("ref_text")],
                                         ensure_ascii=False).encode()).hexdigest()[:10]
            req["design_ref"] = str(vdir / f"design-{dk}.wav")
        rf = vdir / "request.json"
        rf.write_text(json.dumps(req, ensure_ascii=False, indent=1), encoding="utf-8")
        t = time.time()
        r = subprocess.run(runner_cmd(via) + [str(rf)], cwd=str(root))
        if r.returncode != 0:
            sys.exit(f"error: the runner failed (exit {r.returncode})")
        missing = [u["id"] for u in uniq if not Path(u["out"]).exists()]
        if missing:
            sys.exit(f"error: the runner made no file for {len(missing)} lines")
        print(f"synthesized {len(uniq)} lines in {time.time() - t:.0f} s")
    if not dry:
        layout(root, cfg)


def layout(root: Path, cfg: dict | None = None) -> None:
    cfg = cfg or load(root)
    v, vdir = cfg["voice"], root / "voice"
    gap = float(cfg.get("gap", 0.25))
    t, rows, frames, params = 0.0, [], [], None
    for k, ln in enumerate(cfg["lines"]):
        f = ln.get("_file") or vdir / "cache" / f"{line_key(v, ln['text'])}.wav"
        if not ln["text"].strip():
            continue
        if not Path(f).exists():
            sys.exit(f"error: line {ln['id']} has no audio yet; run voice.py make")
        with wave.open(str(f), "rb") as w:
            p = w.getparams()
            if params and (p.framerate, p.sampwidth, p.nchannels) != (params.framerate, params.sampwidth, params.nchannels):
                sys.exit(f"error: line {ln['id']} has another audio format")
            params = params or p
            data = w.readframes(p.nframes)
        dur = p.nframes / p.framerate
        rows.append({"id": ln["id"], "text": ln["text"], "file": str(Path(f).relative_to(root)),
                     "start": round(t, 3), "end": round(t + dur, 3), "duration": round(dur, 3)})
        frames.append(data)
        pause = float(ln.get("pause_after", gap)) if k < len(cfg["lines"]) - 1 else 0.0
        if pause > 0:
            frames.append(b"\0" * (int(round(pause * p.framerate)) * p.sampwidth * p.nchannels))
        t += dur + pause
    if params is None:
        sys.exit("error: no lines")
    out = vdir / "narration.wav"
    tmp = vdir / "narration.part.wav"
    with wave.open(str(tmp), "wb") as w:
        w.setparams(params)
        for d in frames:
            w.writeframes(d)
    os.replace(tmp, out)
    (vdir / "lines.json").write_text(json.dumps({"voice": v, "total": round(t, 3), "lines": rows},
                                                ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(rows)} lines, {t:.1f} s → voice/narration.wav, voice/lines.json")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("speakers")
    a = sub.add_parser("make")
    a.add_argument("project_dir")
    a.add_argument("--via", help='prefix for the runner, e.g. "srun -p gpu --gres=gpu:1 --time=00:30:00"')
    a.add_argument("--dry-run", action="store_true")
    b = sub.add_parser("layout")
    b.add_argument("project_dir")
    args = p.parse_args()
    if args.cmd == "speakers":
        for name, desc, lang in SPEAKERS:
            print(f"{name:9} {desc}（{lang}）")
        print("Any speaker can speak any of the 10 languages; their own sounds best. "
              "Other voices: mode design (described in words) or clone (a recording).")
    elif args.cmd == "make":
        make(Path(args.project_dir).resolve(), args.via, args.dry_run)
    else:
        layout(Path(args.project_dir).resolve())


if __name__ == "__main__":
    main()
