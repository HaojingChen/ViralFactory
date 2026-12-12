#!/usr/bin/env python3
"""The explainer type (口播讲解): a script read by a voice, one shot per line, each shot a
code-drawn layout over a picture, subtitles on top. Built from PROJECT/explainer.json.

  explainer.py new PROJECT_DIR [--skill ID|DIR] [--topic TEXT] [--script SCRIPT.txt]
                              [--ratio 9:16|16:9|1:1|3:4] [--size WxH] [--speaker Serena]
                                         a starting explainer.json (the skill's style, voice and
                                         ratio; one shot per sentence of the script) and an empty
                                         project.json so the editor can open at once
  explainer.py use PROJECT_DIR --skill ID|DIR [--speaker NAME]
                                         switch a project to another skill's look and voice (its
                                         style, theme, voice, subtitles, pace); the shots stay
  explainer.py skills                    the skills (built-in skills/ and yours; see skills/README.md)
  explainer.py pictures PROJECT_DIR [--n 6] [--provider auto|pexels|wikimedia] [--only s03,s05.2]
                                         search a picture for every shot (or item: KEY s05.2 = shot
                                         s05's 2nd item) that has `search` but no `image`; one sheet
                                         media/search/sheet.jpg to look at before picking
  explainer.py pick PROJECT_DIR s01=3 s05.2=1 ...
                                         use those candidates: copied to media/, `image`, `source`
                                         and the shot's `credit` (non-public-domain) filled in
  explainer.py check PROJECT_DIR         every shot has what its layout needs
  explainer.py voice PROJECT_DIR [--via PREFIX]
                                         synthesize the lines (voice.py), cached per line
  explainer.py render PROJECT_DIR [--only s01,s02] [--jobs 2]
                                         draw each shot to fit its line, with its voice
  explainer.py still PROJECT_DIR SHOT [--at S]
                                         one frame of a shot as a JPG, to look at
  explainer.py build PROJECT_DIR [--via PREFIX]
                                         check, voice, render, then write project.json

explainer.json (format and layouts: types/explainer/README.md):
  {"schema": "viralfactory/explainer/v1", "title": "…",
   "canvas": {"w": 1080, "h": 1920, "fps": 30},
   "style": "pop" | "news" | "paper" | "neon" | "bold" | "minimal",
   "theme": {"accent": "#ff5a1f"},          optional: override the style's colours (bg, fg, accent, accent2)
   "brand": "每日快报", "date": "12月12日",  shown by the news style's header
   "voice": {"mode": "preset", "speaker": "Serena", "instruct": "", "language": "Chinese"},
   "gap": 0.25,
   "subtitles": {"on": true, "max_chars": 14, "style": {...editor text style...}},
   "shots": [{"id": "s01", "line": "what the voice says", "layout": "cover",
              "kicker": "", "title": "", "number": "", "label": "", "bullets": [],
              "image": "media/s01.jpg", "focus": [0.5, 0.5], "motion": "push", "credit": "",
              "items": [{"label": "", "text": "", "value": 0, "image": ""}], "rank": 3, "active": 1, "unit": "",
              "search": "the query used for the picture", "pause_after": 0.25}]}

A shot lasts as long as its line plus its pause; a shot without a line needs "duration".
Renders are cached by everything that shapes them, so a rebuild redoes only what changed.
project.json gets one segment per shot (voice inside), and subtitle texts tied to their
shot; texts and audio the user added in the editor are kept, and so is a subtitle the user
rewrote.

Python standard library, ffmpeg, and node for the renderer (runners/render_html).
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import hashlib
import json
import os
import re
import subprocess
import shutil
import sys
import time
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
LAYOUT = SKILL / "types" / "explainer" / "layout.html"
RENDER = SKILL / "runners" / "render_html" / "render.cjs"
sys.path.insert(0, str(HERE))
import _compat as C  # noqa: E402
import project as P  # noqa: E402
import skills as K  # noqa: E402
import voice as V  # noqa: E402

SCHEMA = "viralfactory/explainer/v1"
NEEDS = {"cover": ["title"], "photo": ["image"], "number": ["number"], "quote": ["title"],
         "list": ["title", "bullets"], "split": ["image", "title"], "headline": ["title"],
         "compare": ["items"], "rank": ["rank", "title"], "timeline": ["items"], "chart": ["items"],
         "keyword": ["title"], "grid": ["items"], "qa": ["title", "label"], "tier": ["items"]}
STYLES = ("pop", "news", "paper", "neon", "bold", "minimal", "cinema")
# subtitle look per style (editor text style; size is set by sub_style)
STYLE_SUBS = {"pop": {"color": "#ffffff", "stroke": "#000000"},
              "news": {"color": "#ffffff", "stroke": "#000000", "box": True, "boxColor": "#111318", "y": 0.84, "_stroke": 0},
              "paper": {"color": "#2b2620", "stroke": "#fff8ec", "y": 0.84},
              "neon": {"color": "#eaf6ff", "stroke": "#05060b"},
              "bold": {"color": "#ffffff", "stroke": "#111111", "_stroke": 2.0},
              "minimal": {"color": "#111111", "stroke": "#fafaf7", "y": 0.85},
              "cinema": {"color": "#f3ead8", "stroke": "#000000", "y": 0.83}}
# fontSize and strokeWidth are in pixels of a 1080-high frame (the editor's unit); sub_style()
# scales them so a subtitle is about 5.8% of the frame's short side whatever its shape.
SUB_STYLE = {"color": "#ffffff", "stroke": "#000000", "bold": True, "box": False, "x": 0.5, "y": 0.80}


def sub_style(doc: dict) -> dict:
    w, h = doc["canvas"]["w"], doc["canvas"]["h"]
    k = 1080 / h
    look = dict(STYLE_SUBS.get(doc.get("style", "pop"), {}))
    sw = look.pop("_stroke", 1.0)
    st = {**SUB_STYLE, "fontSize": round(0.058 * min(w, h) * k, 1), "strokeWidth": round(0.005 * min(w, h) * k * sw, 1), **look}
    return {**st, **(doc["subtitles"].get("style") or {})}
DEFAULT = {"canvas": {"w": 1080, "h": 1920, "fps": 30}, "style": "pop", "theme": {},
           "voice": {"mode": "preset", "speaker": "Serena", "language": "Chinese"}, "gap": 0.25,
           "subtitles": {"on": True, "max_chars": 14}}


def load(root: Path) -> dict:
    f = root / "explainer.json"
    if not f.exists():
        sys.exit(f"error: {f} not found (explainer.py new makes one)")
    doc = json.loads(f.read_text(encoding="utf-8"))
    for k, v in DEFAULT.items():
        if isinstance(v, dict):
            doc[k] = {**v, **(doc.get(k) or {})}
        else:
            doc.setdefault(k, v)
    return doc


def save(root: Path, doc: dict) -> None:
    P.write_json(root / "explainer.json", doc)


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[。！？!?；;…])\s*|\n+", text.strip())
    return [p.strip() for p in parts if p and p.strip()]


# ---------------------------------------------------------------- check

def check(root: Path, doc: dict) -> list[str]:
    probs = []
    ids = [s.get("id") for s in doc.get("shots", [])]
    if not ids:
        probs.append("no shots")
    if len(ids) != len(set(ids)) or not all(ids):
        probs.append("every shot needs a unique id")
    if doc.get("style", "pop") not in STYLES:
        probs.append(f"style must be one of {', '.join(STYLES)}")
    for s in doc.get("shots", []):
        w = f"shot {s.get('id')}"
        lay = s.get("layout", "photo")
        if lay not in NEEDS:
            probs.append(f"{w}: layout must be one of {', '.join(NEEDS)}")
            continue
        for k in NEEDS[lay]:
            if not s.get(k):
                probs.append(f"{w}: layout {lay} needs {k}")
        for im in shot_images(s):
            if not (root / im).is_file():
                probs.append(f"{w}: image {im} not found")
        n = len(s.get("items") or [])
        if lay == "compare" and n != 2:
            probs.append(f"{w}: compare needs exactly 2 items")
        if lay in ("grid",) and not 2 <= n <= 4:
            probs.append(f"{w}: grid needs 2 to 4 items")
        if lay == "grid" and any(not it.get("image") for it in s.get("items") or []):
            probs.append(f"{w}: every grid item needs an image")
        if lay == "chart" and any(not isinstance(it.get("value"), (int, float)) for it in s.get("items") or []):
            probs.append(f"{w}: every chart item needs a numeric value")
        if lay in ("timeline", "chart") and n > 6:
            probs.append(f"{w}: at most 6 items fit")
        if lay == "tier":
            names = s.get("tiers") or ["夯", "顶级", "人上人", "NPC", "拉完了"]
            for it in s.get("items") or []:
                tv = it.get("tier")
                if not (isinstance(tv, int) and 0 <= tv < len(names) or tv in names):
                    probs.append(f"{w}: tier item {it.get('label')!r} needs a tier (one of {names} or its index)")
        if not str(s.get("line", "")).strip() and not s.get("duration"):
            probs.append(f"{w}: no line, so it needs a duration")
        title = re.sub(r"\*\*", "", str(s.get("title", "")))
        longest = max((len(x) for x in title.split("\n")), default=0)
        limit = 10 if lay in ("cover", "split") else 14
        if doc["canvas"]["h"] >= doc["canvas"]["w"] and longest > limit * 2:
            probs.append(f"{w}: title line of {longest} characters is too long for a portrait frame; break it with \\n")
    return probs


# ---------------------------------------------------------------- voice

def voice(root: Path, doc: dict, via: str | None) -> None:
    vdir = root / "voice"
    vdir.mkdir(exist_ok=True)
    lines = [{"id": s["id"], "text": s["line"], "pause_after": s.get("pause_after", doc["gap"])}
             for s in doc["shots"] if str(s.get("line", "")).strip()]
    cfg = {"voice": doc["voice"], "gap": doc["gap"], "lines": lines}
    (vdir / "voice.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")
    if lines:
        V.make(root, via, False)


def line_audio(root: Path) -> dict:
    f = root / "voice" / "lines.json"
    if not f.exists():
        return {}
    return {ln["id"]: ln for ln in json.loads(f.read_text(encoding="utf-8"))["lines"]}


# ---------------------------------------------------------------- render

def shot_timing(doc: dict, s: dict, audio: dict) -> tuple[float, dict | None]:
    a = audio.get(s["id"])
    if a and a["text"].strip() == str(s.get("line", "")).strip():
        return round(a["duration"] + float(s.get("pause_after", doc["gap"])), 3), a
    if str(s.get("line", "")).strip():
        sys.exit(f"error: shot {s['id']} has no voice for its current line; run explainer.py voice")
    return float(s.get("duration", 3)), None


def shot_images(s: dict) -> list[str]:
    return [p for p in [s.get("image")] + [it.get("image") for it in s.get("items") or []] if p]


def shot_data(root: Path, doc: dict, s: dict, dur: float) -> dict:
    keys = ("layout", "kicker", "title", "number", "label", "bullets", "focus", "motion", "credit", "size",
            "items", "rank", "active", "unit", "tiers")
    shot = {k: json.loads(json.dumps(s[k])) for k in keys if s.get(k) not in (None, "", [])}
    shot["layout"] = s.get("layout", "photo")
    shot["duration"] = dur
    shot["index"] = next((k for k, x in enumerate(doc["shots"]) if x["id"] == s["id"]), 0)
    if s.get("image"):
        shot["image"] = str((root / s["image"]).resolve())
    for it in shot.get("items") or []:
        if it.get("image"):
            it["image"] = str((root / it["image"]).resolve())
    return {"w": doc["canvas"]["w"], "h": doc["canvas"]["h"], "style": doc.get("style", "pop"), "theme": doc.get("theme") or {},
            "brand": doc.get("brand", ""), "date": doc.get("date", ""), "count": len(doc["shots"]), "shot": shot}


def render_key(data: dict, files: list[Path], fps: int) -> str:
    h = hashlib.sha1()
    h.update(LAYOUT.read_bytes())
    h.update(json.dumps([data, fps], sort_keys=True, ensure_ascii=False).encode())
    for f in files:
        if f and f.exists():
            st = f.stat()
            h.update(f"{f}:{st.st_size}:{st.st_mtime_ns}".encode())
    return h.hexdigest()[:12]


def render_one(root: Path, doc: dict, s: dict, audio: dict) -> tuple[str, str, bool]:
    dur, a = shot_timing(doc, s, audio)
    data = shot_data(root, doc, s, dur)
    fps = int(doc["canvas"].get("fps", 30))
    afile = root / a["file"] if a else None
    key = render_key(data, [root / p for p in shot_images(s)] + ([afile] if afile else []), fps)
    rdir = root / "render"
    rdir.mkdir(exist_ok=True)
    out = rdir / f"{s['id']}-{key}.mp4"
    if out.exists():
        return s["id"], str(out.relative_to(root)), False
    dfile = rdir / f"{s['id']}-{key}.json"
    dfile.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    silent = rdir / f"{s['id']}-{key}.video.mp4"
    W, H = doc["canvas"]["w"], doc["canvas"]["h"]
    r = subprocess.run(["node", str(RENDER), str(LAYOUT), str(silent), "--data", str(dfile), "--duration", f"{dur}",
                        "--width", str(W), "--height", str(H), "--fps", str(fps)], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"shot {s['id']}: render failed: {r.stderr.strip()[-400:]}")
    info = json.loads(r.stdout.strip().splitlines()[-1])
    if info.get("errors"):
        raise RuntimeError(f"shot {s['id']}: page errors: {info['errors']}")
    tmp = rdir / f"{s['id']}-{key}.part.mp4"
    if afile:
        P.ffmpeg("-i", str(silent), "-i", str(afile), "-filter_complex", f"[1:a]aresample=48000,apad=whole_dur={dur}[a]",
                 "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-ac", "2",
                 "-t", f"{dur}", "-movflags", "+faststart", str(tmp))
    else:
        P.ffmpeg("-i", str(silent), "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-map", "0:v", "-map", "1:a",
                 "-c:v", "copy", "-c:a", "aac", "-t", f"{dur}", "-movflags", "+faststart", str(tmp))
    os.replace(tmp, out)
    silent.unlink(missing_ok=True)
    return s["id"], str(out.relative_to(root)), True


def render(root: Path, doc: dict, only: set[str] | None, jobs: int) -> dict:
    audio = line_audio(root)
    shots = [s for s in doc["shots"] if not only or s["id"] in only]
    done, made = {}, 0
    with cf.ThreadPoolExecutor(max_workers=max(1, jobs)) as ex:
        futs = [ex.submit(render_one, root, doc, s, audio) for s in shots]
        for f in cf.as_completed(futs):
            sid, rel, new = f.result()
            done[sid] = rel
            made += new
            if new:
                print(f"  {sid}: {rel}")
    print(f"{len(shots)} shots, {made} rendered, {len(shots) - made} unchanged")
    idx = root / "render" / "index.json"
    cur = json.loads(idx.read_text(encoding="utf-8")) if idx.exists() else {}
    cur.update(done)
    P.write_json(idx, cur)
    return cur


def still(root: Path, doc: dict, sid: str, at: float | None) -> Path:
    s = next((x for x in doc["shots"] if x["id"] == sid), None)
    if not s:
        sys.exit(f"error: no shot {sid}")
    dur, _ = shot_timing(doc, s, line_audio(root)) if str(s.get("line", "")).strip() and line_audio(root) else (float(s.get("duration", 3)), None)
    data = shot_data(root, doc, s, dur)
    rdir = root / "render"
    rdir.mkdir(exist_ok=True)
    dfile, out = rdir / f"still-{sid}.json", rdir / f"still-{sid}.jpg"
    dfile.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    t = at if at is not None else min(dur - 0.05, max(1.5, dur * 0.6))
    r = subprocess.run(["node", str(RENDER), str(LAYOUT), "--data", str(dfile), "--still", f"{t}", "--jpg", str(out),
                        "--width", str(doc["canvas"]["w"]), "--height", str(doc["canvas"]["h"])], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"error: {r.stderr.strip()[-400:]}")
    return out


# ---------------------------------------------------------------- subtitles and project.json

# Places that are almost always between words: before these, or after those. A short list on purpose:
# most single characters (会, 要, 都, 才 …) also sit inside common words (会议, 重要, 首都, 人才).
CUT_BEFORE = set("把被但而却并")
CUT_AFTER = set("了着")          # not 的: it binds to the noun after it
# two-character words that end a phrase (cut after) or start one (cut before)
CUT_AFTER2 = {"年前", "年后", "以前", "以后", "之前", "之后", "以来", "时候", "之间", "左右", "为止", "当中"}
CUT_BEFORE2 = {"就是", "但是", "可是", "而且", "所以", "因为", "如果", "于是", "只是", "还是", "正是", "直到", "甚至"}


def cut_long(core: str, n: int) -> list[str]:
    """`core` (no punctuation) in about equal pieces of at most n, each cut moved to the nearest
    word gap when there is one in reach; else the exact equal cut."""
    k = -(-len(core) // n)
    good_at = lambda i: (core[i] in CUT_BEFORE or core[i - 1] in CUT_AFTER
                         or core[max(0, i - 2):i] in CUT_AFTER2 or core[i:i + 2] in CUT_BEFORE2)
    if len(core) <= n + 3 and not any(good_at(i) for i in range(len(core) - n, n + 1)):
        return [core]   # a little long reads better than 能装 / 下一千多个地球
    out, start = [], 0
    for j in range(1, k):
        target = round(len(core) * j / k)
        lo, hi = max(start + 1, len(core) - n * (k - j)), min(start + n, len(core) - 1)
        cands = range(lo, hi + 1)
        good = [i for i in cands if good_at(i)]
        i = min(good or cands, key=lambda i: (abs(i - target), i))
        out.append(core[start:i])
        start = i
    return out + [core[start:]]


def chunks(text: str, n: int) -> list[str]:
    """Subtitle pieces of at most n characters, cut at punctuation where possible."""
    text = re.sub(r"\*\*", "", text).strip()
    pieces = [p for p in re.split(r"(?<=[，。！？；：、,.!?;:…])", text) if p.strip()]
    out = []
    tail = r"[，。、；：,.;:]+$"
    for p in pieces:
        p = p.strip()
        core = re.sub(tail, "", p)
        if len(core) > n:  # too long: about equal pieces (not n + a stub), cut between words where we can tell
            parts = cut_long(core, n)
            for q in parts[:-1]:
                if out and len(out[-1]) + len(q) <= n and not re.search(r"[。！？!?]$", out[-1]):
                    out[-1] += q
                else:
                    out.append(q)
            p = parts[-1] + p[len(core):]
        if p:
            if out and len(out[-1]) + len(p) <= n and not re.search(r"[。！？!?]$", out[-1]):
                out[-1] += p
            else:
                out.append(p)
    return [re.sub(r"[，。、；：,.;:]+$", "", c) for c in out if re.sub(r"[，。、；：,.;:]+$", "", c)]


def subtitle_elements(doc: dict, s: dict, start: float, a: dict | None) -> list[dict]:
    if not a or not doc["subtitles"].get("on", True):
        return []
    parts = chunks(s["line"], int(doc["subtitles"].get("max_chars", 14)))
    if not parts:
        return []
    weights = [max(1, len(re.sub(r"\W", "", p))) for p in parts]
    total, t, els = sum(weights), 0.0, []
    for k, (p, w) in enumerate(zip(parts, weights)):
        d = a["duration"] * w / total
        els.append({"id": f"sub-{s['id']}-{k + 1}", "type": "text", "name": "字幕", "text": p, "autoText": p,
                    "auto": "subtitle", "attach": {"shot": s["id"], "offset": round(t, 4)},
                    "startTime": round(start + t, 4), "duration": round(d, 4), "style": sub_style(doc), "autoStyle": sub_style(doc)})
        t += d
    return els


def write_project(root: Path, doc: dict, rendered: dict) -> Path:
    audio = line_audio(root)
    media, elements, subs, t = {}, [], [], 0.0
    for n, s in enumerate(doc["shots"], 1):
        rel = rendered.get(s["id"])
        if not rel:
            sys.exit(f"error: shot {s['id']} is not rendered; run explainer.py render")
        mid = f"{s['id']}.render"
        media[mid] = P.describe(root, rel, f"第 {n} 镜", shot=s["id"], variant="render", fingerprint=P.fingerprint(root / rel))
        dur = round(media[mid]["duration"], 4)
        a = audio.get(s["id"])
        elements.append({"id": s["id"], "type": "video", "name": f"第 {n} 镜", "mediaId": mid, "startTime": round(t, 4),
                         "duration": dur, "trimStart": 0.0, "trimEnd": 0.0, "volume": 1.0,
                         "origin": {"shot": s["id"], "type": "explainer", "layout": s.get("layout", "photo"),
                                    "summary": s.get("line", "") or s.get("title", ""), "line": s.get("line", ""),
                                    "search": s.get("search", ""), "image": s.get("image", "")},
                         "versions": [mid], "status": "done", "redo": None})
        subs += subtitle_elements(doc, s, t, a)
        t += dur
    out = root / "project.json"
    with P.project_lock(root):
        old = json.loads(out.read_text(encoding="utf-8")) if out.exists() else None
        if old:
            # keep what the user added or rewrote
            o_sub = {e["id"]: e for tr in old["tracks"].get("overlay", []) for e in tr.get("elements", []) if e.get("auto") == "subtitle"}
            for e in subs:
                prev = o_sub.get(e["id"])
                if not prev:
                    continue
                if prev.get("text") != prev.get("autoText") and prev.get("autoText") == e["autoText"]:
                    e["text"] = prev["text"]             # the user rewrote it; the line is unchanged
                if prev.get("style") != prev.get("autoStyle"):
                    e["style"] = prev.get("style", e["style"])   # the user restyled it
            user_texts = [e for tr in old["tracks"].get("overlay", []) for e in tr.get("elements", []) if e.get("auto") != "subtitle"]
            for mid, m in old.get("media", {}).items():
                if mid not in media and not mid.endswith(".render"):
                    media[mid] = m
            audio_tracks = old["tracks"].get("audio", [])
            doc_p = old
        else:
            user_texts, audio_tracks, doc_p = [], [], {"schema": P.SCHEMA, "revision": 0}
        doc_p.update({
            "name": doc.get("title") or root.name,
            "type": "explainer",
            "settings": {"fps": str(doc["canvas"].get("fps", 30)), "width": doc["canvas"]["w"], "height": doc["canvas"]["h"],
                         "background": "#000000", "font": doc["subtitles"].get("font", P.DEFAULT_FONT)},
            "media": media,
            "tracks": {"main": {"id": "main", "name": "主视频", "type": "video", "muted": False, "hidden": False, "elements": elements},
                       "overlay": [{"id": "text-1", "name": "字幕", "type": "text", "hidden": False, "elements": subs + user_texts}],
                       "audio": audio_tracks}})
        for mid, entry in media.items():
            P.make_preview(root, mid, entry)
        P.commit_project(root, doc_p, "init" if not old else "sync")
    gone = prune_renders(root)
    print(f"project.json: {len(elements)} shots, {len(subs)} subtitles, {t:.1f} s"
          + (f"; removed {gone} old shot renders" if gone else ""))
    return out


def prune_renders(root: Path) -> int:
    """Delete shot renders that neither project.json nor the editor's last few undo steps point at;
    every rebuild of a changed shot otherwise leaves its old file behind."""
    keep = set()
    for f in [root / "project.json", *sorted((root / P.EDITOR_DIR / "history").glob("*.json"))[-3:]]:
        try:
            keep.update(re.findall(r"render/[\w.-]+?\.mp4", f.read_text(encoding="utf-8")))
        except OSError:
            pass
    gone = 0
    for f in (root / "render").glob("*.mp4"):
        if re.fullmatch(r"[\w-]+-[0-9a-f]{12}\.mp4", f.name) and f"render/{f.name}" not in keep:
            f.unlink(missing_ok=True)
            f.with_suffix(".json").unlink(missing_ok=True)
            gone += 1
    for f in (root / "render").glob("*.json"):   # the data of a render that never finished
        if re.fullmatch(r"[\w-]+-[0-9a-f]{12}\.json", f.name) and not f.with_suffix(".mp4").exists():
            f.unlink(missing_ok=True)
    return gone


# ---------------------------------------------------------------- new

# ---------------------------------------------------------------- pictures

def picture_slots(doc: dict, all_: bool = False):
    """(key, the dict that gets `image`, its shot) for every `search` without a picture yet."""
    for s in doc["shots"]:
        if s.get("search") and (all_ or not s.get("image")) and s.get("layout") in IMAGE_LAYOUTS:
            yield s["id"], s, s
        for k, it in enumerate(s.get("items") or [], 1):
            if it.get("search") and (all_ or not it.get("image")):
                yield f"{s['id']}.{k}", it, s


IMAGE_LAYOUTS = {"cover", "photo", "number", "quote", "split", "headline", "rank"}


def pictures(root: Path, doc: dict, n: int, provider: str, only: set | None) -> Path | None:
    import search_media as SM
    rows = []
    for key, obj, _s in picture_slots(doc, all_=bool(only)):
        if only and key not in only:
            continue
        out = root / "media" / "search" / key
        try:
            e = SM.run("images", obj["search"], out, n, None, None, "large", None, provider)
        except SM.SearchError as err:
            print(f"{key}: {err}")
            continue
        got = [it for it in e["items"] if it.get("file")]
        print(f"{key}: {len(got)} for {obj['search']!r}" + ("  (nothing usable: try other words)" if not got else ""))
        rows.append((key, obj["search"], got))
    if not rows:
        print("nothing to search: give shots (or items) a `search` and no `image`")
        return None
    if not any(r[2] for r in rows):
        return None
    return pictures_sheet(root, rows)


def pictures_sheet(root: Path, rows: list) -> Path:
    """One row per slot: its key and query, then the numbered candidates."""
    font = C.any_font_file()
    sz, lw, per = 220, 300, max(len(r[2]) for r in rows) or 1
    inputs, parts, k = [], [], 0
    for ri, (key, q, items) in enumerate(rows):
        y = ri * sz
        label = f"{key}\n{q[:28]}".replace(":", "\\:").replace("'", "")
        parts.append(f"color=c=0x1d1f24:s={lw}x{sz}:d=1,drawtext={font}text='{label}':x=14:y=70:fontsize=26:fontcolor=white:line_spacing=10[l{ri}]")
        for j, it in enumerate(items):
            inputs += ["-i", it["file"]]
            parts.append(f"[{k}:v]scale={sz}:{sz}:force_original_aspect_ratio=increase,crop={sz}:{sz},"
                         f"drawtext={font}text='{it['n']}':x=8:y=6:fontsize=34:fontcolor=white:box=1:boxcolor=black@0.6[c{k}]")
            k += 1
    # stack: each row = label + its thumbs padded to `per`
    lay, names, idx = [], [], 0
    for ri, (key, q, items) in enumerate(rows):
        names.append(f"[l{ri}]"); lay.append(f"0_{ri * sz}")
        for j in range(len(items)):
            names.append(f"[c{idx}]"); lay.append(f"{lw + j * sz}_{ri * sz}"); idx += 1
    out = root / "media" / "search" / "sheet.jpg"
    if len(names) == 1:  # xstack needs two inputs
        parts.append("color=c=0x111111:s=2x2:d=1[pad]"); names.append("[pad]"); lay.append(f"{lw}_0")
    fc = ";".join(parts) + ";" + "".join(names) + f"xstack=inputs={len(names)}:layout={'|'.join(lay)}:fill=0x111111"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", fc, "-frames:v", "1", "-q:v", "4", str(out)], check=True)
    print(f"look at {out}")
    return out


def pick(root: Path, doc: dict, picks: list[str]) -> None:
    slots = {k: (o, s) for k, o, s in picture_slots(doc, all_=True)}
    chosen, bad = [], []
    for p in picks:  # check every pick first, so one bad pick changes nothing
        key, _, num = p.partition("=")
        if key not in slots or not num.isdigit():
            bad.append(f"{p!r}: use KEY=N with KEY one of {', '.join(slots) or '(none: shots need a search)'}")
            continue
        rf = root / "media" / "search" / key / "results.json"
        res = json.loads(rf.read_text(encoding="utf-8")) if rf.exists() else {"searches": [{"items": []}]}
        items = res["searches"][-1]["items"]
        item = next((it for it in items if it.get("n") == int(num) and it.get("file")), None)
        if not item:
            have = [str(it["n"]) for it in items if it.get("file")]
            bad.append(f"{key} has no candidate {num} (downloaded: {', '.join(have) or 'none'})")
            continue
        chosen.append((key, item))
    if bad:
        sys.exit("error: nothing picked:\n  " + "\n  ".join(bad))
    for key, item in chosen:
        src = Path(item["file"])
        dest = root / "media" / f"{key}{src.suffix.lower()}"
        shutil.copyfile(src, dest)
        obj, shot = slots[key]
        obj["image"] = str(dest.relative_to(root))
        obj["source"] = {"page": item.get("page"), "license": item.get("license"), "credit": item["credit"]["text"]}
        print(f"{key} ← {src.name}  ({item['credit']['text']})")
    refresh_credits(doc)
    save(root, doc)


def needs_credit(source: dict | None) -> bool:
    lic = ((source or {}).get("license") or "").lower()
    return bool(source) and not lic.startswith(("public domain", "pexels", "cc0", "pd"))


def refresh_credits(doc: dict) -> None:
    """A shot's `credit` line names every picture it shows whose license asks for it (the shot's own
    picture and its items' pictures, e.g. every tile on a tier board), so swapping a picture also
    swaps its credit. Shots with no searched pictures keep a hand-written credit."""
    for shot in doc["shots"]:
        objs = [shot] + list(shot.get("items") or [])
        if not any(o.get("source") for o in objs):
            continue
        names = [o["source"]["credit"] for o in objs if o.get("image") and needs_credit(o.get("source"))]
        if names:
            shot["credit"] = "；".join(dict.fromkeys(names))
        else:
            shot.pop("credit", None)


RATIOS = {"9:16": (1080, 1920), "16:9": (1920, 1080), "1:1": (1080, 1080), "3:4": (1080, 1440), "4:3": (1440, 1080)}


def load_skill(ref: str) -> dict:
    """A skill by id (built-in or yours) or by folder."""
    return K.resolve(ref)


def empty_project(root: Path, doc: dict) -> None:
    """A project.json with no shots yet, so the editor can open while the agent works."""
    if (root / "project.json").exists():
        return
    doc_p = {"schema": P.SCHEMA, "revision": 0, "name": doc.get("title") or root.name, "type": "explainer",
             "settings": {"fps": str(doc["canvas"].get("fps", 30)), "width": doc["canvas"]["w"], "height": doc["canvas"]["h"],
                          "background": "#000000", "font": P.DEFAULT_FONT},
             "media": {}, "tracks": {"main": {"id": "main", "name": "主视频", "type": "video", "muted": False, "hidden": False, "elements": []},
                                     "overlay": [{"id": "text-1", "name": "字幕", "type": "text", "hidden": False, "elements": []}],
                                     "audio": []}}
    with P.project_lock(root):
        P.commit_project(root, doc_p, "init")


def new(root: Path, script: Path | None, size: str | None, speaker: str | None, skill: str | None = None,
        topic: str | None = None, ratio: str | None = None, title: str | None = None) -> None:
    f = root / "explainer.json"
    if f.exists():
        sys.exit(f"error: {f} exists")
    root.mkdir(parents=True, exist_ok=True)
    doc = json.loads(json.dumps(DEFAULT))
    tpl = load_skill(skill) if skill else None
    if tpl:
        if tpl.get("type", "explainer") != "explainer":
            sys.exit(f"error: skill {skill!r} makes {tpl.get('type')} videos, not explainers")
        for k, v in (tpl.get("explainer") or {}).items():
            doc[k] = {**doc[k], **v} if isinstance(doc.get(k), dict) and isinstance(v, dict) else json.loads(json.dumps(v))
        doc["template"] = tpl["id"]          # the skill's id (the key keeps its old name)
        ratio = ratio or (tpl.get("ratios") or ["9:16"])[0]
    if ratio:
        if ratio not in RATIOS:
            sys.exit(f"error: ratio must be one of {', '.join(RATIOS)}")
        w, h = RATIOS[ratio]
    else:
        w, h = (int(x) for x in (size or "1080x1920").lower().split("x"))
    lines = split_sentences(script.read_text(encoding="utf-8")) if script else []
    doc.update(schema=SCHEMA, title=title or (lines[0][:20] if lines else (topic or root.name)[:20]))
    if topic:
        doc["request"] = topic
    if doc.get("style") == "news" and not doc.get("date"):
        doc["date"] = f"{time.localtime().tm_mon}月{time.localtime().tm_mday}日"
    doc["canvas"].update(w=w, h=h)
    if speaker:
        doc["voice"]["speaker"] = speaker
    doc["shots"] = [{"id": f"s{k:02d}", "line": ln, "layout": "cover" if k == 1 else "photo", "title": "",
                     "image": "", "search": ""} for k, ln in enumerate(lines, 1)]
    save(root, doc)
    empty_project(root, doc)
    what = f"{len(lines)} shots" if lines else "no shots yet"
    print(f"{f}: {what}" + (f", skill {tpl['id']} (follow {Path(tpl['dir']) / 'SKILL.md'})" if tpl else "")
          + "; now write the lines and choose each shot's layout, text and picture")


def use(root: Path, skill: str, speaker: str | None = None) -> None:
    """Give a project another skill's look and voice; the shots, lines and pictures stay."""
    doc = load(root)
    tpl = load_skill(skill)
    if tpl.get("type", "explainer") != "explainer":
        sys.exit(f"error: skill {skill!r} makes {tpl.get('type')} videos, not explainers")
    exp = tpl.get("explainer") or {}
    for k in ("style", "brand", "theme", "voice", "gap", "subtitles"):
        if k in exp:
            v = json.loads(json.dumps(exp[k]))
            doc[k] = {**DEFAULT[k], **v} if isinstance(DEFAULT.get(k), dict) and isinstance(v, dict) else v
        elif k in DEFAULT:
            doc[k] = json.loads(json.dumps(DEFAULT[k]))
        else:
            doc.pop(k, None)
    if speaker:
        doc["voice"]["speaker"] = speaker
    doc["template"] = tpl["id"]
    if doc.get("style") == "news" and not doc.get("date"):
        doc["date"] = f"{time.localtime().tm_mon}月{time.localtime().tm_mday}日"
    save(root, doc)
    print(f"{root / 'explainer.json'}: now skill {tpl['id']} (style {doc.get('style')}, voice "
          f"{doc['voice'].get('speaker')}); `explainer.py build` re-voices only lines whose voice changed")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("new"); a.add_argument("project_dir"); a.add_argument("--script")
    a.add_argument("--skill", "--template", dest="skill", help="a skill id or folder"); a.add_argument("--topic"); a.add_argument("--title")
    a.add_argument("--ratio", help="9:16, 16:9, 1:1, 3:4, 4:3 (default: the skill's first, else --size)")
    a.add_argument("--size", help="WxH, e.g. 1080x1920"); a.add_argument("--speaker")
    sub.add_parser("skills", aliases=["templates"])
    a = sub.add_parser("use"); a.add_argument("project_dir"); a.add_argument("--skill", required=True); a.add_argument("--speaker")
    a = sub.add_parser("pictures"); a.add_argument("project_dir"); a.add_argument("--n", type=int, default=6)
    a.add_argument("--provider", default="auto", choices=["auto", "pexels", "wikimedia"]); a.add_argument("--only")
    a = sub.add_parser("pick"); a.add_argument("project_dir"); a.add_argument("picks", nargs="+")
    for c in ("check", "voice", "render", "build", "still"):
        b = sub.add_parser(c); b.add_argument("project_dir")
        if c in ("voice", "build"):
            b.add_argument("--via")
        if c in ("render", "build"):
            b.add_argument("--only"); b.add_argument("--jobs", type=int, default=2)
        if c == "still":
            b.add_argument("shot"); b.add_argument("--at", type=float)
    args = p.parse_args()
    if args.cmd in ("skills", "templates"):
        for t in K.all_skills():
            print(f"{t['id']:15} {t.get('type', 'explainer'):9} {t['origin']:8} {t['name']}  — {t.get('tagline', '')}")
        return
    root = Path(args.project_dir).resolve()
    if args.cmd == "new":
        if not (args.script or args.topic or args.skill or args.title):
            sys.exit("error: give --script, --topic, --skill or --title")
        new(root, Path(args.script) if args.script else None, args.size, args.speaker, args.skill, args.topic,
            args.ratio, args.title)
        return
    if args.cmd == "use":
        use(root, args.skill, args.speaker)
        return
    doc = load(root)
    if args.cmd == "pictures":
        pictures(root, doc, args.n, args.provider, set(args.only.split(",")) if args.only else None)
        return
    if args.cmd == "pick":
        pick(root, doc, args.picks)
        return
    if args.cmd == "still":
        print(still(root, doc, args.shot, args.at))
        return
    probs = check(root, doc)
    if args.cmd == "voice":      # the voice needs only the lines
        probs = [p for p in probs if p in ("no shots", "every shot needs a unique id") or "no line" in p]
    if probs:
        sys.exit("error:\n  " + "\n  ".join(probs))
    if args.cmd == "check":
        print(f"{len(doc['shots'])} shots, fine")
        return
    if args.cmd in ("voice", "build"):
        voice(root, doc, args.via)
    if args.cmd in ("render", "build"):
        only = set(args.only.split(",")) if args.only else None
        try:
            rendered = render(root, doc, only, args.jobs)
        except RuntimeError as e:
            sys.exit(f"error: {e}")
        if args.cmd == "build":
            write_project(root, doc, rendered)


if __name__ == "__main__":
    main()
