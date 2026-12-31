#!/usr/bin/env python3
"""Voice-over: synthesize a project's lines with one voice and lay them out on a timeline.

  voice.py speakers                          the preset voices, and your own
  voice.py add NAME --audio FILE --text "WHAT IT SAYS" [--about "…"] [--rate 1.15] [--language Chinese]
                                             keep a recording as a voice of your own: from then on NAME is
                                             a speaker like the presets, in every skill (kept in
                                             $VF_HOME/voices/NAME on this computer, never in a skill
                                             package). Only a voice you own or may use.
  voice.py remove NAME                       forget it
  voice.py default [NAME|none]               the speaker every new Chinese film on this computer starts with
                                             (曼波 until you choose; none: each skill's own; --speaker picks
                                             another for one film)
  voice.py make PROJECT_DIR [--via "PREFIX"] [--dry-run]
                                             synthesize what is missing, then lay out
                                             with the study environment every new line is listened to, and one
                                             that does not say what is written (a syllable twice, a word dropped)
                                             is said again, twice at most, the best take kept (said.py)
  voice.py make PROJECT_DIR --again s03,s07  say these lines anew (a take you do not like), then lay out
  voice.py layout PROJECT_DIR                lay out again (after changing pauses)

PROJECT_DIR/voice/voice.json (written by the agent or the editor):
  {"voice": {"mode": "preset", "speaker": "Serena", "instruct": "语速稍快，亲切", "language": "Chinese"},
   "gap": 0.25,                                   pause between lines, seconds
   "lines": [{"id": "l01", "text": "…", "tone": "好奇，放慢", "pause_after": 0.6}, …]}

  "rate": 1.15  optional, in "voice": every line played faster (or slower, below 1), pitch kept;
               0.7–1.5. For matching a reference's pace when `instruct` alone is not enough.
  "loudness": -14  optional, in "voice": every line raised (or lowered) by one gain so the whole
               voice-over measures this many LUFS (platforms play short videos around -14), peaks
               held under -1 dBFS.
  "trim": true optional, in "voice": cut the silence the voice leaves before and after each line
               and shorten its pauses inside a line (at commas, colons) that run longer than
               `inner_pause` (default 0.3 s) to that, as heard; the pause between lines is then
               `gap`, `pause_after`, or with `flow` the voice's own.
  "flow": true optional, in "voice": say a few lines at a time as one passage (up to 3 lines of
               about 60 syllables, in one tone), so the voice's tune and pace run on from line to
               line as a person reads a paragraph, instead of every line starting afresh. Each
               passage is cut at the pauses between its lines; the pause after a line is then the
               voice's own (shortened to 0.12–0.6 s), unless the line sets `pause_after`.
  a line's "tone": how this line and the ones after it are said, until a line sets another
               ("压低声音，像在讲一个秘密", "突然提高音量，难以置信", "" back to the voice's own): added
               to the voice's `instruct`. Preset voices only (a designed or cloned voice keeps one
               delivery).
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
import io
import json
import os
import shlex
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import wave
import zipfile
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


def voices_dir() -> Path:
    return Path(os.environ.get("VF_HOME") or Path.home() / ".viralfactory") / "voices"


def my_voices() -> dict:
    """The user's own voices: name -> {about, language, ref_text, ref_audio, rate}."""
    out = {}
    for f in sorted(voices_dir().glob("*/voice.json")):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        ref = f.parent / "ref.wav"
        if isinstance(d, dict) and ref.exists():
            out[f.parent.name] = {**d, "ref_audio": str(ref)}
    return out


# The speaker every new Chinese film starts with. Its recording is not in this repository: it is fetched once, on
# first use, from the project that publishes it, checked, and kept with the user's own voices.
HOUSE = "曼波"
HOUSE_ABOUT, HOUSE_RATE = "网上流行的曼波二创音，又尖又糯，搞笑解说", 1.15
HOUSE_URL = "https://github.com/Tsukimisaka/MamboTTS/releases/download/v2.0.0/MamboTTS-v2.0.0-portable.zip"
HOUSE_FILE = "MamboTTS/models/refer.wav"
HOUSE_SHA = "bf34dc297248302d93f80371ac4b8e5973de07073c37b53a82062efa7bf727a2"
HOUSE_TEXT = "有些人，见了面也不知该说些什么"

MINE = my_voices()
if HOUSE not in MINE:
    SPEAKERS.append((HOUSE, HOUSE_ABOUT, "Chinese"))
SPEAKERS += [(n, d.get("about") or "自己的声音", d.get("language") or "Chinese") for n, d in MINE.items()
             if n.lower() not in {s[0].lower() for s in SPEAKERS}]


class _Remote(io.RawIOBase):
    """A file on the web read in pieces (HTTP ranges), so one small member of a large zip costs only itself."""
    def __init__(self, url: str):
        with self._get(url, "bytes=0-0") as r:
            self.url, self.size, self.pos = r.geturl(), int(r.headers["Content-Range"].rsplit("/", 1)[1]), 0

    @staticmethod
    def _get(url: str, span: str):
        r = urllib.request.urlopen(urllib.request.Request(url, headers={"Range": span}), timeout=30)
        if r.status != 206:
            r.close()
            raise OSError("the server sends only the whole file")
        return r

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, off, whence=0):
        self.pos = (0, self.pos, self.size)[whence] + off
        return self.pos

    def readinto(self, b):
        if self.pos >= self.size or not len(b):
            return 0
        with self._get(self.url, f"bytes={self.pos}-{min(self.pos + len(b), self.size) - 1}") as r:
            data = r.read()
        b[:len(data)] = data
        self.pos += len(data)
        return len(data)


_house_failed = False      # not tried again within one run


def fetch_house() -> bool:
    """Fetch the house voice's recording if it is not here yet. False (and why, printed) when it cannot be had."""
    global _house_failed
    if HOUSE in MINE:
        return True
    if _house_failed:
        return False
    try:
        with zipfile.ZipFile(io.BufferedReader(_Remote(HOUSE_URL), 65536)) as z:
            data = z.read(HOUSE_FILE)
        if hashlib.sha256(data).hexdigest() != HOUSE_SHA:
            raise OSError("the recording is not the expected one")
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "ref.wav"
            f.write_bytes(data)
            add_voice(HOUSE, f, HOUSE_TEXT, HOUSE_ABOUT, HOUSE_RATE, "Chinese")
    except (OSError, KeyError, ValueError, TypeError, zipfile.BadZipFile) as e:
        print(f"note: the voice {HOUSE} could not be fetched ({e})", file=sys.stderr)
        _house_failed = True
        return False
    print(f"voice {HOUSE}: from github.com/Tsukimisaka/MamboTTS, whose README asks users to make sure their use is "
          "authorized; `voice.py default none` gives each skill its own voice back")
    MINE.update(my_voices())
    return HOUSE in MINE


def default_speaker() -> str:
    """The speaker all new films start with: the user's choice (voice.py default), else the house voice;
    "" (voice.py default none) for each skill's own."""
    try:
        name = (voices_dir() / "default").read_text(encoding="utf-8").strip()
    except OSError:
        return HOUSE
    return name if name in {s[0] for s in SPEAKERS} else ""


def house_voice(v: dict, speaker: str = "") -> dict:
    """A new film's voice settings with the default speaker (or `speaker`, a cloned one) in them: only over a
    Chinese preset voice."""
    d = speaker or default_speaker()
    if not d or v.get("mode", "preset") != "preset" or v.get("off") or v.get("language", "Chinese") != "Chinese" or v.get("speaker") == d:
        return v
    out = {**{k: x for k, x in v.items() if k != "instruct"}, "speaker": d}   # the skill's instruct describes its own voice
    pace = MINE[d].get("rate") if d in MINE else HOUSE_RATE if d == HOUSE else None
    if pace:      # and its rate suits its own voice: a cloned voice has its own pace
        out["rate"] = pace
    if d == HOUSE:      # said instead if the recording cannot be fetched
        out["fallback"] = {k: v[k] for k in ("speaker", "instruct", "rate") if v.get(k)}
    return out


def resolve(v: dict) -> dict:
    """A voice of the user's own, named as a speaker, is a clone of its recording (one delivery: no instruct)."""
    if v.get("mode") != "preset":
        return v
    if v.get("speaker") == HOUSE and not fetch_house():
        own = {"speaker": "Serena", **(v.get("fallback") or {})}
        print(f"note: the skill's own voice, {own['speaker']}, speaks instead", file=sys.stderr)
        return {**{k: x for k, x in v.items() if k not in ("instruct", "rate", "fallback")}, **own}
    d = MINE.get(v.get("speaker", ""))
    if not d:
        return v
    out = {k: x for k, x in v.items() if k not in ("speaker", "instruct", "fallback")}
    out.update(mode="clone", ref_audio=d["ref_audio"], ref_text=d.get("ref_text", ""))
    if d.get("rate"):
        out.setdefault("rate", d["rate"])
    return out


def add_voice(name: str, audio: Path, text: str, about: str, rate: float | None, language: str) -> None:
    if not name.strip() or name != name.strip() or name.startswith(".") or any(c in name for c in '/\\:*?"<>|'):
        sys.exit("error: the name is a folder name: no / \\ : * ? \" < > |, no dot first")
    if name.lower() in {s[0].lower() for s in SPEAKERS if s[0] not in MINE and s[0] != HOUSE}:
        sys.exit(f"error: {name} is a preset voice; pick another name")
    if not audio.is_file():
        sys.exit(f"error: {audio} not found")
    if not text.strip():
        sys.exit("error: --text: the words the recording says")
    if rate is not None and not 0.7 <= rate <= 1.5:
        sys.exit("error: --rate from 0.7 to 1.5")
    d = voices_dir() / name
    d.mkdir(parents=True, exist_ok=True)
    tmp = d / "ref.new.wav"
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(audio), "-vn", "-t", "30", "-ac", "1", "-ar", "24000", str(tmp)],
                       capture_output=True, text=True)
    if r.returncode or not tmp.exists():
        sys.exit(f"error: cannot read {audio}: {r.stderr.strip()[-200:]}")
    with wave.open(str(tmp)) as w:
        sec = w.getnframes() / w.getframerate()
    if sec < 2.5:
        tmp.unlink()
        sys.exit(f"error: {sec:.1f} s is too short: 3 to 15 seconds of the voice alone")
    os.replace(tmp, d / "ref.wav")
    cfg = {"about": about, "language": language, "ref_text": text.strip(), **({"rate": rate} if rate else {})}
    (d / "voice.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"voice {name}: {sec:.1f} s kept in {d}; use it with --speaker {name}")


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
            sys.exit(f"error: unknown speaker {v['speaker']!r}; see voice.py speakers (a voice of your own: voice.py add)")
        v = cfg["voice"] = resolve(v)
    elif v["mode"] == "design" and not v.get("instruct"):
        sys.exit("error: mode design needs instruct (the voice described in words)")
    elif v["mode"] == "clone" and not v.get("ref_audio"):
        sys.exit("error: mode clone needs ref_audio")
    elif v["mode"] == "recording":
        if not v.get("src"):
            sys.exit("error: mode recording needs src (the recording, relative to the project)")
        bad = [ln.get("id") for ln in cfg.get("lines", []) if ln.get("text", "").strip() and not (
            isinstance(ln.get("span"), list) and len(ln["span"]) == 2 and 0 <= ln["span"][0] < ln["span"][1])]
        if bad:
            sys.exit(f"error: in a recorded voice every line needs span [start, end] in seconds: {', '.join(map(str, bad))}")
    if "loudness" in v and not (isinstance(v["loudness"], (int, float)) and -30 <= v["loudness"] <= -8):
        sys.exit(f"error: voice loudness {v['loudness']!r}: LUFS from -30 to -8 (short videos: about -14)")
    if "rate" in v:
        try:
            ok = 0.7 <= float(v["rate"]) <= 1.5
        except (TypeError, ValueError):
            ok = False
        if not ok:
            sys.exit(f"error: voice rate {v['rate']!r}: a number from 0.7 to 1.5")
    if "flow" in v and not isinstance(v["flow"], bool):
        sys.exit("error: voice flow: true or false")
    if "inner_pause" in v:
        try:
            ok = 0.12 <= float(v["inner_pause"]) <= 1.0
        except (TypeError, ValueError):
            ok = False
        if not ok:
            sys.exit(f"error: voice inner_pause {v['inner_pause']!r}: seconds from 0.12 to 1")
    bad = [str(ln.get("id")) for ln in cfg.get("lines", []) if "tone" in ln and not (isinstance(ln["tone"], str) and len(ln["tone"]) <= 60)]
    if bad:
        sys.exit(f"error: a line's tone is a few words (at most 60 characters): {', '.join(bad)}")
    ids = [ln.get("id") for ln in cfg.get("lines", [])]
    if len(ids) != len(set(ids)) or not all(ids):
        sys.exit("error: every line needs a unique id")
    return cfg


def line_key(voice: dict, text: str, span: list | None = None, tone: str = "", ctx: list | None = None) -> str:
    """A line's cache name: its words and the voice; its tone; and, said within a passage (flow), the passage."""
    if voice.get("mode") == "recording":   # a piece of the user's recording: where it is, not what it says
        return hashlib.sha1(json.dumps(["recording", voice.get("src"), span]).encode()).hexdigest()[:14]
    v = {k: voice.get(k) for k in VOICE_KEYS if voice.get(k)}
    if v.get("ref_audio"):  # a changed recording is a new voice
        p = Path(v["ref_audio"])
        v["ref_audio"] = hashlib.sha1(p.read_bytes()).hexdigest()[:12] if p.exists() else v["ref_audio"]
    key = [v, text.strip()] + ([tone] if tone else []) + ([ctx] if ctx and len(ctx) > 1 else [])
    return hashlib.sha1(json.dumps(key, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:14]


def tones(cfg: dict) -> list[str]:
    """Each line's tone: the last one set, at this line or before (a line's "" goes back to the voice's own).
    Preset voices only: a designed or cloned voice is said one way."""
    if cfg["voice"].get("mode", "preset") != "preset":
        return [""] * len(cfg["lines"])
    out, cur = [], ""
    for ln in cfg["lines"]:
        if "tone" in ln:
            cur = str(ln["tone"]).strip()
        out.append(cur)
    return out


def instruct_for(voice: dict, tone: str) -> str:
    base = str(voice.get("instruct") or "").strip().rstrip("。；;")
    return f"{base}；{tone}" if base and tone else (tone or base)


FLOW_LINES, FLOW_WEIGHT = 3, 60   # a passage: at most this many lines, about this many syllables


def weight(text: str) -> float:
    import re
    t = re.sub(r"\*\*|[|｜]", "", text)
    return (len(re.findall(r"[\u3400-\u9fff0-9]", t)) + 1.5 * len(re.findall(r"[A-Za-z]+", t))) or 1.0


def passages(cfg: dict) -> list[list[int]]:
    """The lines (indexes) said together: with `flow`, runs of up to FLOW_LINES lines in one tone, broken where a
    line asks for a long pause (pause_after 0.5 s or more) or has no words; else every line alone."""
    lines, tn = cfg["lines"], tones(cfg)
    if not cfg["voice"].get("flow"):
        return [[k] for k, ln in enumerate(lines) if ln["text"].strip()]
    out, cur, w = [], [], 0.0
    for k, ln in enumerate(lines):
        if not ln["text"].strip():
            if cur:
                out.append(cur)
            cur, w = [], 0.0
            continue
        lw = weight(ln["text"])
        if cur and (len(cur) >= FLOW_LINES or w + lw > FLOW_WEIGHT or tn[k] != tn[cur[-1]]
                    or float(lines[cur[-1]].get("pause_after", 0)) >= 0.5):
            out.append(cur)
            cur, w = [], 0.0
        cur.append(k)
        w += lw
    if cur:
        out.append(cur)
    return out


def keys(cfg: dict) -> list[str]:
    """Every line's cache name, as make() voices it (its passage and tone in it)."""
    v, tn, out = cfg["voice"], tones(cfg), [""] * len(cfg["lines"])
    for group in passages(cfg) if v.get("mode") != "recording" else [[k] for k in range(len(cfg["lines"]))]:
        ctx = [cfg["lines"][k]["text"].strip() for k in group]
        for k in group:
            ln = cfg["lines"][k]
            out[k] = line_key(v, ln["text"], ln.get("span"), tn[k], ctx)
    for k, ln in enumerate(cfg["lines"]):
        out[k] = out[k] or line_key(v, ln["text"], ln.get("span"), tn[k])
    return out


TRIM = "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.03:detection=peak"
INNER_PAUSE = 0.3   # seconds a longer pause inside a line (a comma, a colon) is shortened to, as heard (after `rate`)


def inner(rate: float, cap: float = INNER_PAUSE) -> str:
    """The filter that shortens every pause inside a line longer than `cap` to `cap` as heard: the line is trimmed
    before atempo plays it `rate` times faster, so it keeps cap × rate. Shorter pauses stay as the voice made them."""
    return (f"silenceremove=stop_periods=-1:stop_duration={cap * rate:.3f}:stop_threshold=-45dB:"
            f"stop_silence={cap * rate:.3f}:detection=peak")


def rated(f: Path, rate: float, trim: bool = False, cap: float = INNER_PAUSE) -> Path:
    """The line with its edge silence cut and its inner pauses shortened (trim) and played at `rate` (ffmpeg atempo,
    pitch kept), made once next to the original (voice/cache/<key>.wav, which stays: a changed trim re-trims it,
    it does not voice the line again). The name carries the rate and a short hash of the trim, so a new trim
    makes new files."""
    if abs(rate - 1) < 1e-3 and not trim:
        return f
    cut = [TRIM, "areverse", TRIM, "areverse", inner(rate, cap)] if trim else []
    chain = cut + ([f"atempo={rate:g}"] if abs(rate - 1) >= 1e-3 else [])
    tag = f"-t{hashlib.sha1(','.join(cut).encode()).hexdigest()[:6]}" if trim else ""
    out = f.with_name(f"{f.stem}-r{rate:g}{tag}.wav")
    if not out.exists():
        with wave.open(str(f), "rb") as w:
            p = w.getparams()
        tmp = out.with_name(out.stem + ".part.wav")
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-threads", "1", "-i", str(f), "-filter:a", ",".join(chain),
                            "-ar", str(p.framerate), "-ac", str(p.nchannels), "-c:a", {1: "pcm_u8", 2: "pcm_s16le", 3: "pcm_s24le"}.get(p.sampwidth, "pcm_s32le"), str(tmp)])
        if r.returncode != 0 or not tmp.exists():
            sys.exit(f"error: ffmpeg could not change the pace of {f.name}")
        os.replace(tmp, out)
    return out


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


def seconds(f: Path) -> float:
    """A line's length as the timeline counts it (lines.json "duration")."""
    with wave.open(str(f), "rb") as w:
        p = w.getparams()
    return round(p.nframes / p.framerate, 3)


def cut_recording(root: Path, cfg: dict, dry: bool) -> None:
    """Mode recording: each line is its span of the user's recording (the voice was recorded, not made)."""
    v, cache = cfg["voice"], root / "voice" / "cache"
    src = root / v["src"]
    if not src.is_file():
        sys.exit(f"error: the recording {v['src']} is not in the project")
    cache.mkdir(parents=True, exist_ok=True)
    made = 0
    for ln in cfg["lines"]:
        out = cache / f"{line_key(v, ln['text'], ln.get('span'))}.wav"
        ln["_file"] = out
        if out.exists() or dry or not ln["text"].strip():
            continue
        a, b = (float(x) for x in ln["span"])
        tmp = out.with_name(out.stem + ".part.wav")
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-threads", "1", "-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", str(src),
                            "-vn", "-ac", "1", "-ar", "24000", "-c:a", "pcm_s16le", str(tmp)])
        if r.returncode != 0 or not tmp.exists():
            sys.exit(f"error: could not cut line {ln['id']} ({a}–{b} s) from the recording")
        os.replace(tmp, out)
        made += 1
    print(f"{len(cfg['lines'])} lines from the recording, {made} cut now")


TAKES = 2           # how often a line that does not say what is written is said again
TRIAL: set[str] = set()     # the lines (line_key) made in this run and not yet heard through: a take may still change
SWAP = threading.RLock()    # held while a line's files are read into word times, or replaced by a better take


def rows_of(item: dict) -> list[dict]:
    return item.get("group", [item])


def _doubts(root: Path, cfg: dict, rows: list[dict]) -> int:
    """How many things in these takes were not said as written (said.doubts); 0 when nobody can listen."""
    import explainer as X
    import said
    v = cfg["voice"]
    rate, trim, cap = float(v.get("rate") or 1), bool(v.get("trim")), float(v.get("inner_pause") or INNER_PAUSE)
    with SWAP:
        files = {r["id"]: {"file": str(rated(Path(r["out"]), rate, trim, cap).relative_to(root))} for r in rows}
        heard = X.speech_times(root, files, note=False)
    return sum(len(said.doubts(r["text"], heard.get(r["id"]))) for r in rows)


def _swap(take: Path, line: Path) -> None:
    """A better take in a line's place; what was made from the old one (its pace, its level, its word times) goes."""
    for f in line.parent.glob(f"{line.stem}-*"):
        f.unlink(missing_ok=True)
    line.with_suffix(".times.json").unlink(missing_ok=True)
    side, new = line.with_suffix(".json"), take.with_suffix(".json")
    if new.exists():
        os.replace(new, side)
    else:
        side.unlink(missing_ok=True)
    os.replace(take, line)


def listen(root: Path, cfg: dict, items: list[dict], say) -> None:
    """Every new line heard once; a passage with a doubtful line is said again (TAKES times at most), the take with
    the fewest doubts kept. `say(items)` voices request items. Without the study environment: nothing."""
    import skills as K
    if not K.study_python():
        return
    bad = {k: n for k, it in enumerate(items) if (n := _doubts(root, cfg, rows_of(it)))}
    for turn in range(1, TAKES + 1):
        if not bad:
            return
        names = [r["text"][:18] for k in bad for r in rows_of(items[k])]
        print(f"not said as written, said again ({turn}/{TAKES}): " + " / ".join(names[:6]) + (" …" if len(names) > 6 else ""), flush=True)
        takes = {}
        for k in bad:
            it = json.loads(json.dumps(items[k]))
            for r in rows_of(it):
                r["id"] = f"{r['id']}.take{turn}"
                r["out"] = str(Path(r["out"]).with_name(f"{Path(r['out']).stem}.take{turn}.wav"))
            takes[k] = it
        say(list(takes.values()))
        for k, it in takes.items():
            if not all(Path(r["out"]).exists() for r in rows_of(it)):
                continue
            n = _doubts(root, cfg, rows_of(it))
            if n < bad[k]:
                with SWAP:
                    for r, old in zip(rows_of(it), rows_of(items[k])):
                        _swap(Path(r["out"]), Path(old["out"]))
                bad[k] = n
            for r in rows_of(it):
                for f in Path(r["out"]).parent.glob(f"{Path(r['out']).stem}*"):
                    f.unlink(missing_ok=True)
        bad = {k: n for k, n in bad.items() if n}
    if bad:
        print("listen to these, the voice may still not say them as written (said.py lists it; another wording often "
              "helps): " + " / ".join(r["text"][:24] for k in bad for r in rows_of(items[k])), flush=True)


def make(root: Path, via: str | None, dry: bool, then_layout: bool = True, again: set[str] | None = None) -> None:
    """Voice the lines not voiced yet; then (then_layout) the timeline: voice/narration.wav and lines.json. `again`: ids
    of lines to say anew though they are voiced."""
    cfg = load(root)
    v = cfg["voice"]
    vdir = root / "voice"
    if v["mode"] == "recording":
        cut_recording(root, cfg, dry)
        if not dry and then_layout:
            layout(root, cfg)
        return
    ks, tn = keys(cfg), tones(cfg)
    for ln, key in zip(cfg["lines"], ks):
        ln["_file"] = vdir / "cache" / f"{key}.wav"
    if again:
        if unknown := again - {str(ln["id"]) for ln in cfg["lines"]}:
            sys.exit(f"error: no line {', '.join(sorted(unknown))} in this project")
        for ln in cfg["lines"]:
            if str(ln["id"]) in again and not dry:      # its old take goes, with all made from it
                for f in ln["_file"].parent.glob(f"{ln['_file'].stem}[.-]*"):
                    f.unlink(missing_ok=True)
    uniq, seen, n_lines = [], set(), 0
    for group in passages(cfg):
        if all(cfg["lines"][k]["_file"].exists() for k in group) or ks[group[0]] in seen:
            continue
        seen.add(ks[group[0]])
        rows = [{"id": ks[k], "text": cfg["lines"][k]["text"].strip(), "out": str(cfg["lines"][k]["_file"])} for k in group]
        n_lines += len(rows)
        it = {"group": rows} if len(rows) > 1 else rows[0]
        if v["mode"] == "preset":
            it["instruct"] = instruct_for(v, tn[group[0]])
        uniq.append(it)
    if any("tone" in ln for ln in cfg["lines"]) and v["mode"] != "preset":
        print("note: a designed or cloned voice says every line one way; the lines' tones are left out")
    print(f"{len(cfg['lines'])} lines, {n_lines} to synthesize ({v['mode']}"
          + (f", {v.get('speaker')}" if v["mode"] == "preset" else "")
          + (f", in {len(uniq)} passages" if v.get("flow") and n_lines else "") + ")")
    if uniq and not dry:
        req = {"voice": v}
        if v["mode"] == "design":
            dk = hashlib.sha1(json.dumps([v.get("instruct"), v.get("language"), v.get("ref_text")],
                                         ensure_ascii=False).encode()).hexdigest()[:10]
            req["design_ref"] = str(vdir / f"design-{dk}.wav")
        rf = vdir / "request.json"

        def say(items: list[dict]) -> None:
            rf.write_text(json.dumps({**req, "items": items}, ensure_ascii=False, indent=1), encoding="utf-8")
            r = subprocess.run(runner_cmd(via) + [str(rf)], cwd=str(root))
            if r.returncode != 0:
                sys.exit(f"error: the runner failed (exit {r.returncode})")
        t = time.time()
        TRIAL.update(r["id"] for u in uniq for r in rows_of(u))
        say(uniq)
        missing = [r["id"] for u in uniq for r in u.get("group", [u]) if not Path(r["out"]).exists()]
        if missing:
            sys.exit(f"error: the runner made no file for {len(missing)} lines")
        print(f"synthesized {n_lines} lines in {time.time() - t:.0f} s")
        listen(root, cfg, uniq, say)
        TRIAL.clear()
    if not dry and then_layout:
        layout(root, cfg)


def gained(f: Path, gain: int) -> Path:
    """The line `gain` dB louder (or quieter), its peaks held under -1 dBFS by a limiter; made once."""
    if not gain:
        return f
    out = f.with_name(f"{f.stem}-g{gain:+d}.wav")
    if not out.exists():
        with wave.open(str(f), "rb") as w:
            p = w.getparams()
        tmp = out.with_name(out.stem + ".part.wav")
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-threads", "1", "-i", str(f), "-filter:a",
                            f"volume={gain}dB,alimiter=limit=0.89:attack=3:release=40:level=0:latency=1",
                            "-ar", str(p.framerate), "-ac", str(p.nchannels),
                            "-c:a", {1: "pcm_u8", 2: "pcm_s16le", 3: "pcm_s24le"}.get(p.sampwidth, "pcm_s32le"), str(tmp)])
        if r.returncode != 0 or not tmp.exists():
            sys.exit(f"error: ffmpeg could not change the level of {f.name}")
        os.replace(tmp, out)
    return out


def measure_lufs(f: Path) -> float | None:
    r = subprocess.run(["ffmpeg", "-v", "info", "-nostats", "-threads", "1", "-i", str(f), "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True)
    import re
    m = re.findall(r"I:\s+(-?[0-9.]+) LUFS", r.stderr)
    return float(m[-1]) if m else None


def _narration(root: Path, cfg: dict, files: list[tuple[int, dict, Path]], gap: float) -> tuple[float, list[dict]]:
    """All lines with their pauses into voice/narration.wav; each line's place on the timeline."""
    t, rows, frames, params = 0.0, [], [], None
    for k, ln, f in files:
        with wave.open(str(f), "rb") as w:
            p = w.getparams()
            if params and (p.framerate, p.sampwidth, p.nchannels) != (params.framerate, params.sampwidth, params.nchannels):
                sys.exit(f"error: line {ln['id']} has another audio format")
            params = params or p
            data = w.readframes(p.nframes)
        dur = p.nframes / p.framerate
        last = k == files[-1][0]
        pause = 0.0 if last else float(ln.get("_pause", ln.get("pause_after", gap)))
        rows.append({"id": ln["id"], "text": ln["text"], "file": str(Path(f).relative_to(root)),
                     "start": round(t, 3), "end": round(t + dur, 3), "duration": round(dur, 3),
                     **({} if last else {"pause": round(pause, 3)})})
        frames.append(data)
        if pause > 0:
            frames.append(b"\0" * (int(round(pause * p.framerate)) * p.sampwidth * p.nchannels))
        t += dur + pause
    if params is None:
        sys.exit("error: no lines")
    out, tmp = root / "voice" / "narration.wav", root / "voice" / "narration.part.wav"
    with wave.open(str(tmp), "wb") as w:
        w.setparams(params)
        for d in frames:
            w.writeframes(d)
    os.replace(tmp, out)
    return t, rows


def layout(root: Path, cfg: dict | None = None) -> None:
    cfg = cfg or load(root)
    v, vdir = cfg["voice"], root / "voice"
    gap = float(cfg.get("gap", 0.25))
    rate, trim = float(v.get("rate") or 1), bool(v.get("trim"))
    cap = float(v.get("inner_pause") or INNER_PAUSE)
    ks = keys(cfg) if v.get("mode") != "recording" else None
    files = []
    for k, ln in enumerate(cfg["lines"]):
        f = ln.get("_file") or vdir / "cache" / f"{ks[k] if ks else line_key(v, ln['text'], ln.get('span'))}.wav"
        if not ln["text"].strip():
            continue
        if not Path(f).exists():
            sys.exit(f"error: line {ln['id']} has no audio yet; run voice.py make")
        side = Path(f).with_suffix(".json")
        if "pause_after" not in ln and side.exists():    # said within a passage: the pause the voice made after it
            natural = float(json.loads(side.read_text(encoding="utf-8")).get("gap_after") or 0)
            ln["_pause"] = min(0.6, max(0.12, natural / rate)) if trim else 0.0
        files.append((k, ln, rated(Path(f), rate, trim, cap)))
    t, rows = _narration(root, cfg, files, gap)
    note = ""
    if v.get("loudness") is not None:   # one gain for every line, in whole dB, so one changed line rarely moves it
        got = measure_lufs(vdir / "narration.wav")
        gain = max(-12, min(15, round(float(v["loudness"]) - got))) if got is not None else 0
        if gain:
            t, rows = _narration(root, cfg, [(k, ln, gained(f, gain)) for k, ln, f in files], gap)
            note = f"; {got:.1f} LUFS {gain:+d} dB"
    (vdir / "lines.json").write_text(json.dumps({"voice": v, "total": round(t, 3), "lines": rows},
                                                ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(rows)} lines, {t:.1f} s{note} → voice/narration.wav, voice/lines.json")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("speakers")
    a = sub.add_parser("make")
    a.add_argument("project_dir")
    a.add_argument("--via", help='prefix for the runner, e.g. "srun -p gpu --gres=gpu:1 --time=00:30:00"')
    a.add_argument("--dry-run", action="store_true")
    a.add_argument("--again", help="ids of lines to say anew, e.g. s03,s07")
    b = sub.add_parser("layout")
    b.add_argument("project_dir")
    c = sub.add_parser("add")
    c.add_argument("name")
    c.add_argument("--audio", required=True, help="3 to 15 seconds of the voice alone")
    c.add_argument("--text", required=True, help="the words it says")
    c.add_argument("--about", default="")
    c.add_argument("--rate", type=float)
    c.add_argument("--language", default="Chinese")
    sub.add_parser("remove").add_argument("name")
    sub.add_parser("default").add_argument("name", nargs="?")
    args = p.parse_args()
    if args.cmd == "speakers":
        for name, desc, lang in SPEAKERS:
            print(f"{name:9} {desc}（{lang}）" + ("  ← default" if name == default_speaker() else ""))
        print("Any speaker can speak any of the 10 languages; their own sounds best. "
              "Other voices: mode design (described in words) or clone (a recording); "
              "voice.py add keeps a recording as a speaker of your own.")
    elif args.cmd == "add":
        add_voice(args.name, Path(args.audio), args.text, args.about, args.rate, args.language)
    elif args.cmd == "default":
        f = voices_dir() / "default"
        if args.name == "none":
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text("none\n", encoding="utf-8")
        elif args.name:
            if args.name not in {s[0] for s in SPEAKERS}:
                sys.exit(f"error: unknown speaker {args.name}; see voice.py speakers")
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(args.name + "\n", encoding="utf-8")
        print(f"default speaker: {default_speaker() or 'none (each skill keeps its own)'}")
    elif args.cmd == "remove":
        if args.name not in MINE:
            sys.exit(f"error: no voice of your own called {args.name}")
        for f in ("ref.wav", "voice.json"):
            (voices_dir() / args.name / f).unlink(missing_ok=True)
        try:
            (voices_dir() / args.name).rmdir()
        except OSError:
            pass
        print(f"voice {args.name}: removed")
    elif args.cmd == "make":
        make(Path(args.project_dir).resolve(), args.via, args.dry_run,
             again={x.strip() for x in args.again.split(",") if x.strip()} if args.again else None)
    else:
        layout(Path(args.project_dir).resolve())


if __name__ == "__main__":
    main()
