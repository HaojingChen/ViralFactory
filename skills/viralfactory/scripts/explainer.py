#!/usr/bin/env python3
"""The explainer type (口播讲解): a script read by a voice, one shot per line, each shot a
code-drawn layout over a picture, subtitles on top. Built from PROJECT/explainer.json.

  explainer.py new PROJECT_DIR [--skill ID|DIR] [--topic TEXT] [--script SCRIPT.txt]
                              [--recording FILE] [--ratio 9:16|16:9|1:1|3:4] [--size WxH] [--speaker Serena]
                              [--language English]
                                         a starting explainer.json (the skill's style, voice and
                                         ratio; one shot per sentence of the script) and an empty
                                         project.json so the editor can open at once. --recording:
                                         the user's own voice (audio or video) is the narration,
                                         heard into one shot per sentence (needs the study environment).
                                         --media FILES/FOLDERS: the user's own pictures and clips
                                         --language English: an English film (below)
  explainer.py reframe PROJECT_DIR NEW_DIR --ratio 16:9
                                         the same film in another shape (lines, voice, pictures, clips,
                                         music, look copied; every shot drawn again, nothing re-voiced)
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
                                         and the shot's `credit` (non-public-domain) filled in;
                                         s03=mine:2 (or mine:2@12.5, a clip from 12.5 s) puts the
                                         user's own picture or clip number 2 there (no credit)
  explainer.py review PROJECT_DIR s03=ok s05=cut:0.3,0.4[,1.2] s07=alt:2 s09=search:WORDS
                                         a verdict on each picture picked from a search, after looking at
                                         it in its shot; plan waits for them (alone: lists the picks)
  explainer.py mine PROJECT_DIR [FILES or FOLDERS...]
                                         the user's own pictures and clips: copied to media/mine/,
                                         numbered in "mine", one sheet media/mine/sheet.jpg to look at
                                         (new --media FILES does the same when the project starts)
  explainer.py music PROJECT_DIR QUERY [--n 6]
                                         search music under a free licence (Wikimedia Commons):
                                         length, loudness, a rough tempo, media/search/music/sheet.jpg
  explainer.py music PROJECT_DIR --pick N
                                         use candidate N under the voice: copied to media/music/,
                                         `music.src`, `credit` and `source` set (`under` kept)
  explainer.py check PROJECT_DIR         every shot has what its layout needs, and the skill's own checks
                                         (skill.json "checks": shots, line length, story.md, briefs)
  explainer.py voice PROJECT_DIR [--via PREFIX]
                                         synthesize the lines (voice.py), cached per line
  explainer.py render PROJECT_DIR [--only s01,s02] [--jobs 2]
                                         draw each shot to fit its line, with its voice
  explainer.py still PROJECT_DIR SHOT [--at S|WORDS]
                                         one frame of a shot as a JPG, to look at
  explainer.py plan PROJECT_DIR          the creation plan: a still per shot, storyboard sheets, a card
                                         (waits for check, the skill's checks and the picture verdicts)
  explainer.py apply-plan PROJECT_DIR [CARD] [--force]
                                         the user's edits on the plan card into explainer.json
  explainer.py qa PROJECT_DIR [--only s01,s02]
                                         measure the text of drawn shots (cut, out of frame, under the
                                         subtitles, covered, overlapping) into render/qa.json
  explainer.py build PROJECT_DIR [--via PREFIX]
                                         check, voice, render, then write project.json; a shot
                                         is drawn as soon as its line is voiced, and gets its
                                         sound when every line is in

explainer.json (format and layouts: types/explainer/README.md):
  {"schema": "viralfactory/explainer/v1", "title": "…",
   "canvas": {"w": 1080, "h": 1920, "fps": 30},
   "style": "pop" | "news" | "paper" | "neon" | "bold" | "minimal",
   "theme": {"accent": "#ff5a1f"},          optional: override the style's colours (bg, fg, accent, accent2)
   "brand": "每日快报", "date": "3月8日",    shown by the news style's header (no date unless set)
   "language": "English",                   optional, the film's language: "Chinese" (default) or "English": an English
                                            voice (Aiden unless voice.speaker says), subtitles cut between words
                                            (max_chars 26, spaces counted), shown as written; reading speed 14 letters
                                            a second without a voice; items found by whole words; Latin type
   "voice": {"mode": "preset", "speaker": "Serena", "instruct": "", "language": "Chinese"},
                                            "off": true: no voice; the subtitles carry the script over
                                            the music, each line up for as long as it takes to read
                                            (read_cps 5.5 characters a second, read_min 1.6 s)
                                            the voice is levelled to -14 LUFS unless voice.loudness says otherwise
   "song": {"src": "media/song/song.mp3", "start": 55, "end": 135, "title": "…", "artist": "…", "times": "…"},
                                            a lyric video (lyrics.py writes it): the song is the sound, no voice;
                                            each shot sits in the song by its "cut" / "sung" / "words" (README)
   "gap": 0.25,
   "subtitles": {"on": true, "max_chars": 14, "digits": true, "style": {...editor text style...}},
                                            digits: numbers the voice says in words show as digits
                                            (cn_digits.py: 二〇〇〇年 → 2000年); false: as said
   "sfx": {"on": true, "volume": 1.0},     sound effects on their own track (音效): a whoosh at every cut, a
                                            sound where a shot reveals something; volume scales them all
   "export": {"ai_mark": true, "loudness": -14, "subtitles": {"box": "auto"}},
                                            copied into project.json: the 「ViralFactory」 mark, the loudness it lands at,
                                            a plate behind subtitles (auto: over a light or busy picture; true; false)
   "shots": [{"id": "s01", "line": "what the voice says", "layout": "cover",
              "kicker": "", "title": "", "number": "", "label": "", "bullets": [],
              "image": "media/s01.jpg", "focus": [0.5, 0.5], "motion": "push", "credit": "",
              "items": [{"label": "", "text": "", "value": 0, "image": ""}], "rank": 3, "active": 1, "unit": "",
              "search": "the query used for the picture", "pause_after": 0.25,
              "tone": "压低声音，像在讲一个秘密",  how this line and the ones after it are said, until a shot
                                            sets another ("" back to the voice's own): the story's beats
              "beat": "payoff",          where the shot stands in story.md: hook, payoff (the first surprise:
                                            checked to start early), turn, wall, ending
              "show": {"三分之一": "1/3"},       a piece of the line its subtitle shows as written here
              "cue": {"title": "哈利法塔"},      the words of the line a text waits for, when its own are not
                                            in it; false: the shot's texts keep the layout's own time
              "sfx": [{"at": "words of the line, or seconds", "kind": "pop"}]}]}
                                            a shot's own sounds (seconds into the shot): tick, pop, ding,
                                            whoosh, hit, for what the page cannot tell (a clip drawn by code)

The items of steps, line, route, chart, timeline and the bullets of a list come up as the voice names
them (their label, text or value heard in the line; speech_times), the rest spread between; an item's
"at" (seconds into the shot) puts it there instead. Their sounds land on the same moments. The number
layout's figure counts up as the voice says it (its value heard in the line), or from the shot's own "at".
A shot's kicker, title, number and label come in at their own words in the line (cues.py), and with them the
layout's sound; "cues": false at the top leaves the whole film on the layouts' own time.

A shot lasts as long as its line plus its pause; a shot without a line needs "duration".
Renders are cached by everything that shapes them, so a rebuild redoes only what changed; when
only the sound changed (a line's level, say), the shot's pictures are reused and only the sound
is put on again.
project.json gets one segment per shot (voice inside), and subtitle texts tied to their
shot; texts and audio the user added in the editor are kept, and so is a subtitle the user
rewrote.

Python standard library, ffmpeg, and node for the renderer (runners/render_html).
"""
from __future__ import annotations

import argparse
import array
import concurrent.futures as cf
import difflib
import hashlib
import json
import math
import os
import re
import subprocess
import shutil
import sys
import threading
import time
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
LAYOUT = SKILL / "types" / "explainer" / "layout.html"
SCENE_JS = SKILL / "types" / "explainer" / "scene.js"
RENDER = SKILL / "runners" / "render_html" / "render.cjs"
TRANSCRIBE = SKILL / "runners" / "transcribe.py"
SPEECH_TIMES = SKILL / "runners" / "speech_times.py"
SUB_LEAD = 0.08    # a subtitle comes up this long before its first word is heard
SUB_MIN = 0.3      # and stays at least this long
sys.path.insert(0, str(HERE))
import _compat as C  # noqa: E402
import project as P  # noqa: E402
import skills as K  # noqa: E402
import voice as V  # noqa: E402
import cn_digits as CN  # noqa: E402
import icons as IC  # noqa: E402
import case_board  # noqa: E402
import components as MG  # noqa: E402
import cues as CUE  # noqa: E402
import said as SAID  # noqa: E402
import clips as CLIP  # noqa: E402

SCHEMA = "viralfactory/explainer/v1"
NEEDS = {"cover": ["title"], "photo": ["image"], "number": ["number"], "quote": ["title"],
         "list": ["title", "bullets"], "split": ["image", "title"], "headline": ["title"],
         "compare": ["items"], "rank": ["rank", "title"], "timeline": ["items"], "chart": ["items"],
         "keyword": ["title"], "grid": ["items"], "qa": ["title", "label"], "tier": ["items"],
         "line": ["items"], "steps": [], "route": ["items"], "scene": [], "lyric": [],
         "table": ["items"], "banner": ["title"], "map": ["items"]}
COMPONENTS = MG.discover()
for name in COMPONENTS:
    if name in NEEDS:
        raise ValueError(f"component {name} shadows a layout")
    NEEDS[name] = []   # the declaration checks required fields, including zero values
MOST_ITEMS = {"timeline": 6, "chart": 6, "steps": 6, "line": 8, "route": 10, "table": 5, "map": 6}   # what fits on one page
STYLES = ("pop", "news", "paper", "neon", "bold", "minimal", "cinema", "gold", "navy",
          "hand", "terminal", "dossier", "ink", "glass", "graphite", "lime", "night", "pixel", "chalk")
# the deep-dive looks: their own cover, quote card, tilted chart, table, banner and map (layout.html premium.*):
# 黑金, 科技蓝, 手写, 终端绿, 档案, 水墨, 玻璃紫, 石墨, 荧光绿, 夜色插画, 像素, 黑板
PREMIUM = ("gold", "navy", "hand", "terminal", "dossier", "ink", "glass", "graphite", "lime", "night", "pixel", "chalk")
# subtitle look per style (editor text style; size is set by sub_style)
STYLE_SUBS = {"pop": {"color": "#ffffff", "stroke": "#000000"},
              "news": {"color": "#ffffff", "stroke": "#000000", "box": True, "boxColor": "#111318", "y": 0.84, "_stroke": 0},
              "paper": {"color": "#2b2620", "stroke": "#fff8ec", "y": 0.84},
              "neon": {"color": "#eaf6ff", "stroke": "#05060b"},
              "bold": {"color": "#ffffff", "stroke": "#111111", "_stroke": 2.0},
              "minimal": {"color": "#111111", "stroke": "#fafaf7", "y": 0.85},
              "cinema": {"color": "#f3ead8", "stroke": "#000000", "y": 0.83},
              "gold": {"color": "#ffffff", "stroke": "#0a0806", "y": 0.86, "_stroke": 0.8, "shadow": True},
              "navy": {"color": "#ffffff", "stroke": "#020a1c", "y": 0.86, "_stroke": 0.8, "shadow": True},
              "hand": {"color": "#ffffff", "stroke": "#0c0c0c", "y": 0.86, "_stroke": 0.9, "shadow": True, "font": "LXGW WenKai"},
              "terminal": {"color": "#d2ffe3", "stroke": "#02140a", "y": 0.86, "_stroke": 0.8, "shadow": True},
              "dossier": {"color": "#f3e9d3", "stroke": "#120d08", "y": 0.86, "_stroke": 0.8, "shadow": True, "font": "Noto Serif CJK SC"},
              "ink": {"color": "#1d1b17", "stroke": "#f3ecdc", "y": 0.86, "_stroke": 1.0, "font": "LXGW WenKai"},
              "glass": {"color": "#ffffff", "stroke": "#1a0b44", "y": 0.86, "_stroke": 0.8, "shadow": True},
              "graphite": {"color": "#ffffff", "stroke": "#0d0e10", "y": 0.86, "_stroke": 0.8, "shadow": True},
              "lime": {"color": "#0a0a0a", "stroke": "#c8ff1a", "y": 0.86, "_stroke": 0, "box": True, "boxColor": "#c8ff1a", "boxOpacity": 1.0},
              "night": {"color": "#fff7ec", "stroke": "#2a1650", "y": 0.86, "_stroke": 0.9, "shadow": True, "font": "ZCOOL KuaiLe"},
              "pixel": {"color": "#ffffff", "stroke": "#0a0f2c", "y": 0.86, "_stroke": 0, "box": True, "boxColor": "#0a0f2c", "boxOpacity": 0.85},
              "chalk": {"color": "#f4f2ea", "stroke": "#1c2d25", "y": 0.86, "_stroke": 0.9, "shadow": True, "font": "LXGW WenKai"}}
# fontSize and strokeWidth are in pixels of a 1080-high frame (the editor's unit); sub_style()
# scales them so a subtitle is about 5.8% of the frame's short side whatever its shape.
SUB_STYLE = {"color": "#ffffff", "stroke": "#000000", "bold": True, "box": False, "x": 0.5, "y": 0.80}
SUB_THIN = 0.4   # a look that gives its subtitles neither an outline nor a box gets this thin one (× the usual) and a shadow


def base_style(doc: dict) -> str:
    return ((doc.get("look") or {}).get("base") or doc.get("style") or "pop")


def sub_style(doc: dict) -> dict:
    w, h = doc["canvas"]["w"], doc["canvas"]["h"]
    k = 1080 / h
    look = dict(STYLE_SUBS.get(base_style(doc), {}))
    sw = look.pop("_stroke", 1.0)
    st = {**SUB_STYLE, "fontSize": round(0.058 * min(w, h) * k, 1), "strokeWidth": round(0.005 * min(w, h) * k * sw, 1), **look}
    # a skill's look: size as a share of the frame's short side, stroke as a multiple of the usual
    ls = (doc.get("look") or {}).get("subtitles") or {}
    for key in ("x", "y", "color", "stroke", "box", "boxColor", "boxOpacity", "bold"):
        if key in ls:
            st[key] = ls[key]
    if ls.get("size"):
        st["fontSize"] = round(float(ls["size"]) * min(w, h) * k, 1)
    if "strokeWidth" in ls:
        st["strokeWidth"] = round(0.005 * min(w, h) * k * float(ls["strokeWidth"]), 1)
    if ls.get("font") in LOOK_FONT_FAMILY:
        st["font"] = LOOK_FONT_FAMILY[ls["font"]]
    if not st.get("box") and float(st.get("strokeWidth") or 0) <= 0:
        # a clean look (no outline, no box) loses its words over a bright picture: a thin edge and a soft shadow,
        # dark under light words and light under dark ones
        st["strokeWidth"] = round(0.005 * min(w, h) * k * SUB_THIN, 1)
        st["shadow"] = True
        dark = is_dark(st.get("color"))
        if dark is not None and dark == is_dark(st.get("stroke")):
            st["stroke"] = "#ffffff" if dark else "#000000"
    return {**st, **(doc["subtitles"].get("style") or {})}


def is_dark(c) -> bool | None:
    """Whether a #rgb / #rrggbb colour is darker than mid-grey (None: not such a colour)."""
    c = str(c or "").lstrip("#")
    c = "".join(x * 2 for x in c) if len(c) == 3 else c
    if not re.fullmatch(r"[0-9a-fA-F]{6}", c):
        return None
    return 0.2126 * int(c[0:2], 16) + 0.7152 * int(c[2:4], 16) + 0.0722 * int(c[4:6], 16) < 128


# ---------------------------------------------------------------- a skill's look (data the layout page draws)

LOOK_FONT_FAMILY = {"sans": "Noto Sans CJK SC", "serif": "Noto Serif CJK SC", "kai": "LXGW WenKai", "smiley": "Smiley Sans",
                    "mono": "Noto Sans Mono CJK SC", "brush": "Ma Shan Zheng", "round": "ZCOOL KuaiLe", "block": "ZCOOL QingKe HuangYou",
                    "script": "Pacifico", "caps": "Bebas Neue"}
LOOK_ENUMS = {
    "enter": ("rise", "slide", "soft", "wipe", "pop", "fade", "cine", "zoom", "type", "none"),
    "transition": ("cut", "flash", "dip", "zoom", "slide", "push", "blur", "dissolve"),
    "mark": ("color", "marker", "underline", "box"),
    "kicker": ("pill", "box", "outline", "tag", "plain", "label"),
}
LOOK_BG = ("solid", "gradient", "radial", "dots", "grid", "lines", "stripes", "crumple", "paper", "noise", "image")
LOOK_DECOR = ("rect", "image", "bar", "text", "frame", "letterbox", "progress", "page", "film")
LOOK_KEYS = {"base", "colors", "fonts", "title", "number", "keyword", "mark", "kicker", "picture", "background", "window", "decor",
             "enter", "speed", "transition", "subtitles", "keep_decor", "note", "name", "lyric"}
LOOK_COLOR = re.compile(r"^(#[0-9a-fA-F]{3}|#[0-9a-fA-F]{6}|#[0-9a-fA-F]{8}|rgba?\([0-9., %]+\)|var\(--[a-z0-9]+\)|transparent)$")
LOOK_ASSET = {".jpg", ".jpeg", ".png", ".webp"}


def look_files(look: dict | None) -> list[str]:
    """The picture files a look draws (relative to the project or skill folder)."""
    look = look or {}
    out = [(look.get("background") or {}).get("image")] + [d.get("src") for d in look.get("decor") or [] if isinstance(d, dict)]
    return [f for f in out if f]


def look_problems(look, base: Path | None = None) -> list[str]:
    """What is wrong with a look; empty when the page can draw it. `base`: the folder its files are relative to."""
    if look in (None, {}):
        return []
    if not isinstance(look, dict):
        return ["look must be an object"]
    probs = []
    for k in look:
        if k not in LOOK_KEYS:
            probs.append(f"look: unknown key {k!r} (keys: {', '.join(sorted(LOOK_KEYS))})")
    if "name" in look and not (isinstance(look["name"], str) and 0 < len(look["name"].strip()) <= 12):
        probs.append("look.name must be a short name (1–12 characters), e.g. 黑底皱纸")
    if look.get("base") and look["base"] not in STYLES:
        probs.append(f"look.base must be one of {', '.join(STYLES)}")
    for k, allowed in LOOK_ENUMS.items():
        if look.get(k) and look[k] not in allowed:
            probs.append(f"look.{k} must be one of {', '.join(allowed)}")

    def colour(where, v):
        if v is not None and not (isinstance(v, str) and LOOK_COLOR.match(v.strip())):
            probs.append(f"{where}: {v!r} is not a colour (#rrggbb, rgba(...), var(--accent) or transparent)")

    def frac(where, v, lo=0.0, hi=1.0):
        if v is not None and not (isinstance(v, (int, float)) and lo <= v <= hi):
            probs.append(f"{where}: {v!r} must be a number from {lo} to {hi} (a share of the frame)")

    for k, v in (look.get("colors") or {}).items():
        if k not in ("bg", "fg", "accent", "accent2", "muted", "card", "line"):
            probs.append(f"look.colors: unknown colour {k!r}")
        colour(f"look.colors.{k}", v)
    for k, v in (look.get("fonts") or {}).items():
        if k not in ("title", "body", "number") or v not in LOOK_FONT_FAMILY:
            probs.append(f"look.fonts.{k}: must be one of {', '.join(LOOK_FONT_FAMILY)}")
    t = look.get("title") or {}
    colour("look.title.stroke", t.get("stroke"))
    colour("look.title.color", t.get("color"))
    colour("look.title.shadowColor", t.get("shadowColor"))
    if t.get("shadow") and t["shadow"] not in ("soft", "hard", "glow", "none"):
        probs.append("look.title.shadow must be soft, hard, glow or none")
    if t.get("align") and t["align"] not in ("left", "center"):
        probs.append("look.title.align must be left or center")
    if t.get("valign") and t["valign"] not in ("top", "middle"):
        probs.append("look.title.valign must be top or middle")
    if "bar" in t and not isinstance(t["bar"], bool):
        probs.append("look.title.bar must be true or false")
    frac("look.title.scale", t.get("scale"), 0.5, 2.5)
    frac("look.number.scale", (look.get("number") or {}).get("scale"), 0.5, 2.5)
    frac("look.keyword.scale", (look.get("keyword") or {}).get("scale"), 0.3, 2.5)
    colour("look.number.color", (look.get("number") or {}).get("color"))
    frac("look.speed", look.get("speed"), 0.25, 4.0)
    pc = look.get("picture") or {}
    frac("look.picture.radius", pc.get("radius"), 0, 0.5)
    frac("look.picture.border", pc.get("border"), 0, 0.1)
    colour("look.picture.borderColor", pc.get("borderColor"))
    frac("look.picture.dim", pc.get("dim"), 0, 0.95)
    frac("look.picture.saturate", pc.get("saturate"), 0, 2)
    frac("look.picture.warm", pc.get("warm"), 0, 1)
    frac("look.picture.blur", pc.get("blur"), 0, 0.05)
    frac("look.picture.shade", pc.get("shade"), 0, 1)
    if pc.get("layout") and pc["layout"] not in ("full", "framed"):
        probs.append("look.picture.layout must be full or framed")
    bg = look.get("background") or {}
    if bg:
        if bg.get("kind", "solid") not in LOOK_BG:
            probs.append(f"look.background.kind must be one of {', '.join(LOOK_BG)}")
        for c in bg.get("colors") or []:
            colour("look.background.colors", c)
        colour("look.background.color", bg.get("color"))
        if bg.get("kind") == "image" and not bg.get("image"):
            probs.append("look.background: kind image needs image (a picture file of the skill)")
        for k in ("dim", "vignette", "grain", "amount"):
            frac(f"look.background.{k}", bg.get(k))
        frac("look.background.drift", bg.get("drift"), 0, 0.15)
        if "vary" in bg and not isinstance(bg["vary"], bool):
            probs.append("look.background.vary must be true or false")
    w = look.get("window")
    if w:
        for k in ("x", "y", "w", "h"):
            frac(f"look.window.{k}", w.get(k))
        if (w.get("x") or 0) + (w.get("w") if w.get("w") is not None else 1) > 1.001 or (w.get("y") or 0) + (w.get("h") if w.get("h") is not None else 1) > 1.001:
            probs.append("look.window: it must fit inside the frame (x + w <= 1, y + h <= 1)")
        if w.get("subs") and w["subs"] not in ("below", "inside"):
            probs.append("look.window.subs must be below or inside")
        colour("look.window.borderColor", w.get("borderColor"))
    for n, d in enumerate(look.get("decor") or []):
        where = f"look.decor[{n}]"
        if not isinstance(d, dict) or d.get("kind") not in LOOK_DECOR:
            probs.append(f"{where}: kind must be one of {', '.join(LOOK_DECOR)}")
            continue
        for k in ("x", "y", "w", "h", "opacity", "top", "bottom"):
            frac(f"{where}.{k}", d.get(k))
        if "numbers" in d and not isinstance(d["numbers"], bool):
            probs.append(f"{where}.numbers must be true or false")
        for k in ("color", "textColor", "bg", "stroke", "hole", "track", "borderColor"):
            colour(f"{where}.{k}", d.get(k))
        if d["kind"] == "image" and not d.get("src"):
            probs.append(f"{where}: an image needs src")
        if d["kind"] in ("bar", "text") and not str(d.get("text", "")).strip() and d["kind"] == "text":
            probs.append(f"{where}: a text needs text")
        if d.get("font") and d["font"] not in LOOK_FONT_FAMILY:
            probs.append(f"{where}.font must be one of {', '.join(LOOK_FONT_FAMILY)}")
        if d["kind"] == "film" and not look.get("window"):
            probs.append(f"{where}: film runs along the window's edges; the look has no window")
    sb = look.get("subtitles") or {}
    for k in ("color", "stroke", "boxColor"):
        colour(f"look.subtitles.{k}", sb.get(k))
    frac("look.subtitles.y", sb.get("y"))
    frac("look.subtitles.size", sb.get("size"), 0.02, 0.12)
    frac("look.subtitles.strokeWidth", sb.get("strokeWidth"), 0, 4)
    if sb.get("font") and sb["font"] not in LOOK_FONT_FAMILY:
        probs.append(f"look.subtitles.font must be one of {', '.join(LOOK_FONT_FAMILY)}")
    probs += lyric_look_problems(look.get("lyric"), colour, frac)
    for f in look_files(look):
        fp = Path(f)
        if fp.is_absolute() or ".." in fp.parts or fp.suffix.lower() not in LOOK_ASSET:
            probs.append(f"look file {f!r}: a .jpg, .png or .webp inside the folder, by a relative path")
        elif base is not None and not (base / fp).is_file():
            probs.append(f"look file {f!r} not found in {base}")
    return probs


LYRIC_FORMS = ("mix", "stack", "spaced", "vertical", "script", "quote", "title")
LYRIC_DECO = ("bars", "dots", "chevrons", "none")
LYRIC_BACKDROPS = ("stars", "bokeh", "aurora", "dust")


def lyric_look_problems(ly, colour, frac) -> list[str]:
    """look.lyric: how the lyric layout sets a song's words (README, "Lyric videos")."""
    if ly in (None, {}):
        return []
    if not isinstance(ly, dict):
        return ["look.lyric must be an object"]
    probs = []
    for k in ly:
        if k not in ("card", "fonts", "glow", "blur", "dim", "tint", "region", "forms", "deco", "backdrop", "size"):
            probs.append(f"look.lyric: unknown key {k!r}")
    if ly.get("card") not in (None, False, "left", "top", "none"):
        probs.append("look.lyric.card must be left, top or none (the now-playing card: the cover, the title and a progress line)")
    for k, v in (ly.get("fonts") or {}).items():
        if k not in ("big", "small", "latin", "caps") or v not in LOOK_FONT_FAMILY:
            probs.append(f"look.lyric.fonts.{k}: keys big, small, latin, caps; fonts {', '.join(LOOK_FONT_FAMILY)}")
    colour("look.lyric.glow", ly.get("glow"))
    frac("look.lyric.blur", ly.get("blur"), 0, 0.05)
    frac("look.lyric.dim", ly.get("dim"), 0, 0.95)
    frac("look.lyric.tint", ly.get("tint"), 0, 1)
    frac("look.lyric.size", ly.get("size"), 0.5, 2.0)
    r = ly.get("region")
    if r is not None and not (isinstance(r, list) and len(r) == 2 and all(isinstance(x, (int, float)) and 0 <= x <= 1 for x in r) and r[0] < r[1]):
        probs.append("look.lyric.region is [x0, x1]: where the words go across the frame (shares)")
    if any(f not in LYRIC_FORMS for f in ly.get("forms") or []):
        probs.append(f"look.lyric.forms: the forms the shots take in turn, from {', '.join(LYRIC_FORMS)}")
    if any(d not in LYRIC_DECO for d in ly.get("deco") or []):
        probs.append(f"look.lyric.deco: from {', '.join(LYRIC_DECO)}")
    if ly.get("backdrop") and ly["backdrop"] not in LYRIC_BACKDROPS:
        probs.append(f"look.lyric.backdrop must be one of {', '.join(LYRIC_BACKDROPS)}")
    return probs


def resolved_look(root: Path, doc: dict) -> dict | None:
    """The look with its files as file:// addresses the page can load."""
    look = doc.get("look")
    if not look:
        return None
    look = json.loads(json.dumps(look))
    bg = look.get("background") or {}
    if bg.get("image"):
        bg["image"] = (root / bg["image"]).resolve().as_uri()
    for d in look.get("decor") or []:
        if d.get("src"):
            d["src"] = (root / d["src"]).resolve().as_uri()
    return look


def copy_look_files(src: Path, root: Path, look: dict | None, music: dict | None = None) -> None:
    """A skill's look files (and its music) into the project, at the same relative paths."""
    for f in look_files(look) + ([music["src"]] if (music or {}).get("src") else []):
        a, b = src / f, root / f
        if a.is_file() and (not b.exists() or b.stat().st_size != a.stat().st_size):
            b.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(a, b)
DEFAULT = {"canvas": {"w": 1080, "h": 1920, "fps": 30}, "style": "pop", "theme": {},
           "voice": {"mode": "preset", "speaker": "Serena", "language": "Chinese"}, "gap": 0.25,
           "subtitles": {"on": True, "max_chars": 14}, "sfx": {"on": True, "volume": 1.0}}
VOICE_LOUDNESS = -14   # LUFS the voice is levelled to when voice.loudness is not given (short videos play at about -14)

# The film's language: explainer.json "language", "Chinese" (the default) or "English". It sets the voice's language, how
# subtitles are cut (Chinese by characters; English by words, never inside one), how long a line stays up without a
# voice, how items are found in a line, and the page's defaults (fonts, the news header, a tier board's rows).
LANGUAGES = {"chinese": "Chinese", "zh": "Chinese", "english": "English", "en": "English"}
EN_SPEAKER = "Aiden"    # an English film's voice when the skill gives none in English (Ryan and Aiden are native English)
EN_MAX_CHARS = 26       # an English subtitle line: at most this many characters, spaces counted (about as wide as 14 Chinese)
EN_READ_CPS = 14        # no voice: letters and digits read a second in English (Chinese: 5.5 characters)
EN_TIERS = ["S", "A", "B", "C", "D"]   # an English tier board's rows when the shot names none (layout.html: the same)
EN_DEFAULT = {"voice": {"speaker": EN_SPEAKER, "language": "English"}, "subtitles": {"max_chars": EN_MAX_CHARS}}


def language(doc: dict) -> str:
    """The film's language: "Chinese" (default) or "English" (explainer.json "language"; "zh" and "en" too); an
    unknown one as given (check says so)."""
    v = doc.get("language")
    return LANGUAGES.get(str(v).strip().lower(), str(v)) if v else "Chinese"


def english(doc: dict) -> bool:
    return language(doc) == "English"


def defaults(en: bool = False) -> dict:
    """A new explainer.json's settings (DEFAULT), with an English voice and subtitle lines for an English film."""
    d = json.loads(json.dumps(DEFAULT))
    for k, v in EN_DEFAULT.items() if en else ():
        d[k].update(v)
    return d


def skill_explainer(tpl: dict, en: bool = False) -> dict:
    """A skill's explainer settings (skill.json "explainer") for a new film. Chinese: as written. English: the skill's
    `languages.English` settings over them when it has some (its voice, `instruct` in English, subtitle lines), and
    whatever was tuned for Chinese made English: an English voice (the skill's speaker if a native English one, else
    EN_SPEAKER; a preset voice's Chinese `instruct` left out; its natural pace, as a `rate` set for Chinese speech would
    rush it), subtitle lines of English length, English reading speed."""
    exp = json.loads(json.dumps(tpl.get("explainer") or {}))
    own = (exp.pop("languages", None) or {}).get("English") or {}
    if not en:
        return exp
    v = exp.get("voice") or {}
    if v and v.get("mode", "preset") == "preset":
        native = {name for name, _, lang in V.SPEAKERS if lang == "English"}
        v = {**{k: x for k, x in v.items() if k not in ("speaker", "instruct")},
             "speaker": v["speaker"] if v.get("speaker") in native else EN_SPEAKER}
    if v:
        v = {**{k: x for k, x in v.items() if k not in ("read_cps", "rate")}, "language": "English"}
        exp["voice"] = v
    if isinstance(exp.get("subtitles"), dict):
        exp["subtitles"].pop("max_chars", None)
    for k, x in own.items():
        exp[k] = {**exp[k], **x} if isinstance(exp.get(k), dict) and isinstance(x, dict) else x
    exp["language"] = "English"
    return exp


class Doc(dict):
    """explainer.json as loaded, with the project folder it came from (`root`): what a shot's length needs to look up
    when its line's words are said (reading_hold)."""
    root: Path | None = None


def load(root: Path) -> dict:
    f = root / "explainer.json"
    if not f.exists():
        sys.exit(f"error: {f} not found (explainer.py new makes one)")
    doc = Doc(json.loads(f.read_text(encoding="utf-8")))
    doc.root = Path(root)
    for k, v in DEFAULT.items():
        if english(doc) and k in EN_DEFAULT:      # an English film: an English voice and subtitle lines unless it says otherwise
            v = {**v, **EN_DEFAULT[k]}
        if isinstance(v, dict):
            given = {"on": False} if doc.get(k) is False and "on" in v else doc.get(k) or {}   # "sfx": false is off
            doc[k] = {**v, **given}
        else:
            doc.setdefault(k, v)
    return doc


def save(root: Path, doc: dict) -> None:
    P.write_json(root / "explainer.json", doc)


def split_sentences(text: str, en: bool = False) -> list[str]:
    """A script as its sentences. English (en): at . ! ? ; … followed by a space, so 3.9 and 1,300 stay whole."""
    pat = r"(?<=[。！？；…])\s*|(?<=[.!?;…])\s+|\n+" if en else r"(?<=[。！？!?；;…])\s*|\n+"
    parts = re.split(pat, text.strip())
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
    probs += look_problems(doc.get("look"), root)
    if language(doc) not in ("Chinese", "English"):
        probs.append('language must be "Chinese" (the default) or "English"')
    vlang = (doc.get("voice") or {}).get("language")
    if english(doc) and vlang and vlang != "English" and (doc.get("voice") or {}).get("mode") != "recording":
        probs.append(f'voice.language is {vlang!r} but the film is in English: give "English" (or leave it out)')
    rate = (doc.get("voice") or {}).get("rate")
    if rate is not None and not (isinstance(rate, (int, float)) and not isinstance(rate, bool) and 0.7 <= rate <= 1.5):
        probs.append("voice.rate must be a number from 0.7 to 1.5 (1.15 = 15% faster)")
    if "trim" in (doc.get("voice") or {}) and not isinstance(doc["voice"]["trim"], bool):
        probs.append("voice.trim must be true or false")
    if "flow" in (doc.get("voice") or {}) and not isinstance(doc["voice"]["flow"], bool):
        probs.append("voice.flow must be true or false (true: a few lines said at a time, as one passage)")
    long_tone = [str(s.get("id")) for s in doc.get("shots", []) if "tone" in s and not (isinstance(s["tone"], str) and len(s["tone"]) <= 60)]
    if long_tone:
        probs.append(f"tone is a few words on how the line is said (at most 60 characters): {', '.join(long_tone)}")
    odd_beat = [str(s.get("id")) for s in doc.get("shots", []) if "beat" in s and s["beat"] not in BEATS]
    if odd_beat:
        probs.append(f"beat is one of {', '.join(BEATS)}: {', '.join(odd_beat)}")
    loud = (doc.get("voice") or {}).get("loudness")
    if loud is not None and not (isinstance(loud, (int, float)) and not isinstance(loud, bool) and -30 <= loud <= -8):
        probs.append("voice.loudness must be LUFS from -30 to -8 (short videos play at about -14)")
    if "off" in (doc.get("voice") or {}) and not isinstance(doc["voice"]["off"], bool):
        probs.append("voice.off must be true or false (true: no voice; the subtitles carry the words, over the music)")
    if silent(doc) and not (doc.get("music") or {}).get("src") and doc.get("song") is None:
        probs.append("voice.off: a video without a voice needs music (vf music DIR QUERY, then --pick N)")
    probs += song_problems(root, doc)
    if not isinstance(doc["subtitles"].get("digits", True), bool):
        probs.append("subtitles.digits must be true or false (false: numbers in the subtitles as the voice says them)")
    probs += music_problems(root, doc.get("music"))
    probs += sfx_problems(doc.get("sfx"))
    probs += P.export_problems(doc.get("export"))
    probs += recording_problems(root, doc)
    probs += presenter_problems(root, doc)
    for s in doc.get("shots", []):
        w = f"shot {s.get('id')}"
        lay = s.get("layout", "photo")
        if lay not in NEEDS:
            probs.append(f"{w}: layout must be one of {', '.join(NEEDS)}")
            continue
        if lay in COMPONENTS:
            errors = MG.problems(COMPONENTS[lay]["fields"], s, f"{w}: {lay}.")
            if errors:
                probs.extend(errors)
                continue    # invalid items cannot be checked for pictures
        for k in NEEDS[lay]:
            if not s.get(k):
                probs.append(f"{w}: layout {lay} needs {k}")
        for im in shot_images(s):
            if not (root / im).is_file():
                probs.append(f"{w}: image {im} not found")
        if s.get("video"):
            if not (root / s["video"]).is_file():
                probs.append(f"{w}: video {s['video']} not found")
            elif not s.get("image"):
                probs.append(f"{w}: a video needs its poster as `image` (pick sets both)")
            if not isinstance(s.get("video_start", 0), (int, float)) or s.get("video_start", 0) < 0:
                probs.append(f"{w}: video_start is the second of the clip the shot starts at (0 or more)")
            vsp = s.get("video_speed")
            if vsp is not None and not (isinstance(vsp, (int, float)) and not isinstance(vsp, bool) and 0.25 <= vsp <= 4):
                probs.append(f"{w}: video_speed is how fast the clip plays (0.25–4; 1.2 = 20% faster)")
        if s.get("shade") is not None and not (isinstance(s["shade"], (int, float)) and not isinstance(s["shade"], bool)
                                               and 0 <= s["shade"] <= 1):
            probs.append(f"{w}: shade is how dark a photo's shade is (0 none … 1 the usual)")
        if any(it.get("video") for it in s.get("items") or []):
            probs.append(f"{w}: items show pictures only; a moving clip goes in the shot's own `video`")
        n = len(s.get("items") or [])
        if lay == "compare" and n != 2:
            probs.append(f"{w}: compare needs exactly 2 items")
        if lay in ("grid",) and not 2 <= n <= 4:
            probs.append(f"{w}: grid needs 2 to 4 items")
        if lay == "grid" and any(not it.get("image") for it in s.get("items") or []):
            probs.append(f"{w}: every grid item needs an image")
        if lay in ("chart", "line") and any(not isinstance(it.get("value"), (int, float)) or isinstance(it.get("value"), bool)
                                             for it in s.get("items") or []):
            probs.append(f"{w}: every {lay} item needs a numeric value")
        if lay == "route" and any(not all(isinstance(it.get(c), (int, float)) and not isinstance(it.get(c), bool)
                                          and 0 <= it[c] <= 1 for c in "xy") for it in s.get("items") or []):
            probs.append(f"{w}: every route item needs x and y, where it is on the map (shares of it, 0–1; 0 0 its top left)")
        if lay == "map" and any(not all(isinstance(it.get(c), (int, float)) and not isinstance(it.get(c), bool)
                                        and 0 <= it[c] <= 1 for c in "xy") for it in s.get("items") or []):
            probs.append(f"{w}: every map item needs x and y, where its point is on the map (shares of it, 0–1; 0 0 its top left)")
        if lay == "map" and any(it.get("value") in (None, "") and not it.get("label") for it in s.get("items") or []):
            probs.append(f"{w}: every map item needs a value (the bubble's big number) or a label")
        if lay == "table":
            cols = s.get("cols") or []
            if not (isinstance(cols, list) and 2 <= len(cols) <= 4):
                probs.append(f"{w}: table needs cols, 2 to 4 column heads (the first heads the row names; may be \"\")")
            elif any(not isinstance(it.get("cells"), list) or len(it["cells"]) != len(cols) - 1 for it in s.get("items") or []):
                probs.append(f"{w}: every table item needs `cells`, one per column after the first ({len(cols) - 1})")
        if lay == "quote" and n > 1:
            probs.append(f"{w}: a quote has at most one item: who said it ({{\"image\", \"label\": name, \"en\", \"text\": title}})")
        if s.get("cite") is not None and not isinstance(s["cite"], str):
            probs.append(f"{w}: cite is one short line: where the figures come from (数据来源：…)")
        if "presenter" in s and s["presenter"] is not False:
            probs.append(f"{w}: presenter on a shot can only be false (no avatar on this shot)")
        if lay == "steps":
            n = len(s.get("items") or s.get("bullets") or [])
            if not n:
                probs.append(f"{w}: layout steps needs items (or bullets)")
        if lay in ("line", "steps", "route") and n == 1:
            probs.append(f"{w}: {lay} needs 2 or more items")
        if n > MOST_ITEMS.get(lay, n):
            probs.append(f"{w}: at most {MOST_ITEMS[lay]} items fit")
        if lay == "tier":
            names = s.get("tiers") or (EN_TIERS if english(doc) else ["夯", "顶级", "人上人", "NPC", "拉完了"])
            for it in s.get("items") or []:
                tv = it.get("tier")
                if not (isinstance(tv, int) and 0 <= tv < len(names) or tv in names):
                    probs.append(f"{w}: tier item {it.get('label')!r} needs a tier (one of {names} or its index)")
        if not str(s.get("line", "")).strip() and not s.get("duration") and not song_of(doc):
            probs.append(f"{w}: no line, so it needs a duration")
        if lay == "lyric" and not song_of(doc):
            probs.append(f"{w}: the lyric layout sets a song's words; it needs a song (lyrics.py PROJECT --song FILE)")
        if lay == "scene":
            probs += scene_problems(root, s, w)
        if s.get("hud") not in (None, False) and not hud_rows(s.get("hud")):
            probs.append(f'{w}: hud is a list of rows, [["第 3 天"…]] as [label, value] or {{"label", "value"}}; false hides it')
        sec = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and x >= 0
        if any(isinstance(it, dict) and "at" in it and not sec(it["at"]) for it in s.get("items") or []):
            probs.append(f"{w}: an item's `at` is when it comes up, in seconds into the shot (0 or more)")
        sx = s.get("sfx")
        if sx is not None and not (isinstance(sx, list) and all(isinstance(x, dict) and (sec(x.get("at")) or isinstance(x.get("at"), str))
                                                              and x.get("kind") in SFX_NAMES for x in sx)):
            probs.append(f'{w}: sfx is a list of sounds, [{{"at": seconds into the shot or words of its line, "kind": "{"|".join(SFX_NAMES)}"}}]')
        else:
            probs += [f"{w}: a sound waits for “{x['at']}”, which its line does not say" for x in sx or []
                      if isinstance(x["at"], str) and CLIP.when(doc, s, None, 1.0, x["at"]) is None]
        if s.get("transition") and s["transition"] not in LOOK_ENUMS["transition"]:
            probs.append(f"{w}: transition must be one of {', '.join(LOOK_ENUMS['transition'])}")
        z = s.get("zoom")
        if z is not None and not (isinstance(z, (int, float)) and not isinstance(z, bool) and 1 <= z <= 4):
            probs.append(f"{w}: zoom must be a number from 1 to 4 (2 = a detail twice as large, around focus)")
        if "subtitles" in s and not isinstance(s["subtitles"], bool):
            probs.append(f"{w}: subtitles must be true or false (false: no subtitles for this line)")
        show = s.get("show")
        if show is not None and not (isinstance(show, dict) and all(isinstance(k, str) and k and isinstance(v, str)
                                                                    for k, v in show.items())):
            probs.append(f'{w}: show must be {{"<words of the line>": "<as its subtitle shows them>"}}')
        elif show:
            said = re.sub(r"\*\*", "", spoken(s.get("line", "")))
            probs += [f"{w}: show {k!r} is not in its line" for k in show if k not in said]
        title = re.sub(r"\*\*", "", str(s.get("title", "")))
        limit = 10 if lay in ("cover", "split") else 14
        if english(doc):
            # English rows wrap between words by themselves: what does not fit is a title that is a sentence, or one
            # word too long for a row of the big type (about as wide as `limit` Chinese characters)
            words = title.split()
            longest = max(words, key=text_em, default="")
            if doc["canvas"]["h"] >= doc["canvas"]["w"] and text_em(title.replace("\n", " ")) > limit * 2:
                probs.append(f"{w}: a title of {len(words)} words is too long for a portrait frame; keep it to a few "
                             "words (the line says the rest)")
            elif lay in ("cover", "split", "keyword") and text_em(longest) > limit * 1.1:
                probs.append(f"{w}: the word {longest!r} is too long for a row of the title; say it in shorter words")
        else:
            longest = max((len(x) for x in title.split("\n")), default=0)
            if doc["canvas"]["h"] >= doc["canvas"]["w"] and longest > limit * 2:
                probs.append(f"{w}: title line of {longest} characters is too long for a portrait frame; break it with \\n")
    if not probs and any(s.get("layout") == "board" for s in doc["shots"]):
        probs += case_board.problems(doc["shots"])
    return probs


# ---------------------------------------------------------------- the skill's own checks (skill.json "checks")
# A skill states the shape of a good script of its kind: how many shots, how long a line (in characters as said:
# a line under the least is merged with a neighbour, one over the most is split in two; the last line, an ending
# beat, may be short), whether the story is outlined in story.md first and whether every shot has its `brief`;
# and the opening and the pace (references/story.md): the first line's length (hook_chars), when the shot marked
# "beat": "payoff" starts (payoff_by, seconds), and the middle shot's length (median_shot, seconds), as estimated
# before the voice is made; and how long the film is (seconds), which a film's own "seconds": [least, most] in
# explainer.json replaces when the user asked for another length.
# `vf plan` shows no card while one fails; `explainer.py check` reports them. Shots and the story count only for a
# script you write from a topic (a user's own script keeps its sentences); line lengths not for a recording, a song
# or an English film (its words wrap by themselves).

CHECK_KEYS = {"shots": "a range [least, most]", "line_chars": "a range [least, most]", "story": "true or false",
              "brief": "true or false", "hook_chars": "a whole number of characters", "payoff_by": "seconds",
              "median_shot": "seconds", "seconds": "a range [least, most]"}
BEATS = ("hook", "payoff", "turn", "wall", "ending")   # a shot's "beat": where it stands in the story outline


def checks_problems(checks) -> list[str]:
    """What is wrong with a skill's `checks` block itself (skills.py check)."""
    if checks is None:
        return []
    if not isinstance(checks, dict):
        return ['checks must be an object: {"shots": [least, most], "line_chars": [least, most], "story": true, "brief": true}']
    out = []
    for k, v in checks.items():
        if k not in CHECK_KEYS:
            out.append(f"checks.{k}: not a check (one of {', '.join(CHECK_KEYS)})")
        elif k == "hook_chars":
            if not (isinstance(v, int) and not isinstance(v, bool) and v >= 4):
                out.append(f"checks.{k}: {CHECK_KEYS[k]}, at least 4")
        elif k in ("payoff_by", "median_shot"):
            if not (isinstance(v, (int, float)) and not isinstance(v, bool) and 1 <= v <= 60):
                out.append(f"checks.{k}: {CHECK_KEYS[k]}, 1–60")
        elif k in ("shots", "line_chars", "seconds"):
            if not (isinstance(v, list) and len(v) == 2 and all(isinstance(x, int) and not isinstance(x, bool) and x >= 1 for x in v)
                    and v[0] <= v[1]):
                out.append(f"checks.{k}: {CHECK_KEYS[k]} of whole numbers from 1, the least first")
        elif not isinstance(v, bool):
            out.append(f"checks.{k}: {CHECK_KEYS[k]}")
    return out


def line_chars(line) -> int:
    """A line's length for the skill's checks: its characters as said (no punctuation, spaces or **marks**)."""
    return len(re.sub(r"\W", "", re.sub(r"\*\*", "", spoken(line or ""))))


def shape_problems(doc: dict, checks: dict, wrote: bool = True) -> list[str]:
    """The script against a skill's shape checks (shots, line_chars), each with what to do. `wrote`: the script was
    written from a topic (a user's own script keeps its number of sentences)."""
    probs = []
    shots = doc.get("shots") or []
    rng = checks.get("shots")
    if rng and wrote and not rng[0] <= len(shots) <= rng[1]:
        probs.append(f"{len(shots)} shots; this kind of film has {rng[0]}–{rng[1]}: "
                     + ("merge or cut lines that repeat a beat" if len(shots) > rng[1]
                        else "the story needs more of its beats (the structure in the skill's SKILL.md): add lines"))
    rng = checks.get("line_chars")
    if rng and not english(doc) and (doc.get("voice") or {}).get("mode") != "recording" and not song_of(doc):
        lined = [s for s in shots if str(s.get("line", "")).strip()]
        for k, s in enumerate(lined):
            n = line_chars(s["line"])
            if n > rng[1]:
                probs.append(f"shot {s.get('id')}: its line has {n} characters, more than {rng[1]}: split it into two shots "
                             "at a natural pause")
            elif n < rng[0] and k < len(lined) - 1:
                probs.append(f"shot {s.get('id')}: its line has {n} characters, fewer than {rng[0]}: merge it with the shot "
                             "before or after (only the last line may be this short)")
    if wrote and not english(doc) and (doc.get("voice") or {}).get("mode") != "recording" and not song_of(doc):
        probs += pace_problems(doc, checks)
    if wrote and (doc.get("voice") or {}).get("mode") != "recording" and not song_of(doc):
        probs += length_problems(doc, checks)
    return probs


def film_seconds(doc: dict) -> float:
    """How long the whole film will be, before the voice is made."""
    return sum(est_seconds(doc, s) for s in doc.get("shots") or [])


def film_size(doc: dict) -> str:
    """The script's length in plain numbers, counted (a writer's own count is often out by a fifth)."""
    lines = [spoken(s.get("line") or "") for s in doc.get("shots") or []]
    n = sum(len(x.split()) for x in lines) if english(doc) else sum(line_chars(x) for x in lines)
    return f"{len(lines)} shots, {n} {'words' if english(doc) else 'characters'}, about {film_seconds(doc):.0f} seconds"


def length_problems(doc: dict, checks: dict) -> list[str]:
    """The film's length against the skill's range, or the film's own `seconds` when the user asked for another."""
    rng = doc.get("seconds") or checks.get("seconds")
    if not (isinstance(rng, list) and len(rng) == 2 and all(isinstance(x, (int, float)) for x in rng) and doc.get("shots")):
        return []
    t = film_seconds(doc)
    if rng[0] <= t <= rng[1]:
        return []
    lines = [spoken(s.get("line") or "") for s in doc["shots"]]
    n = sum(len(x.split()) for x in lines) if english(doc) else sum(line_chars(x) for x in lines)
    unit = "words" if english(doc) else "characters"
    aim = rng[0] + (rng[1] - rng[0]) * (0.25 if t < rng[0] else 0.75)      # well inside: writers stop at the first pass
    by = max(1, round(abs(aim / t - 1) * n)) if t else 0
    own = "the length asked for" if doc.get("seconds") else "this kind of film"
    return [f"about {t:.0f} seconds ({n} {unit}); {own} is {rng[0]:g}–{rng[1]:g}: "
            + (f"about {by} {unit} more, as new shots that each add a fact, a consequence or an example (never padding)"
               if t < rng[0] else f"about {by} {unit} fewer: cut the shots the story does without")
            + ("" if doc.get("seconds") else '; if the user wants another length (or cut shots on the card), put it in explainer.json as '
               '"seconds": [least, most]')]


def pace_problems(doc: dict, checks: dict) -> list[str]:
    """The opening and the pace of a script written from a topic (references/story.md, "The first three seconds",
    "Pace"), as far as they can be counted before the voice is made."""
    probs = []
    shots = [s for s in doc.get("shots") or []]
    lined = [s for s in shots if str(s.get("line", "")).strip()]
    hc = checks.get("hook_chars")
    if hc and lined and (n := line_chars(lined[0]["line"])) > hc:
        probs.append(f"shot {lined[0].get('id')}: the hook has {n} characters, more than {hc}: the first line is a claim, a "
                     "number or a stake said in about three seconds; move the rest to the next shot")
    by = checks.get("payoff_by")
    if by and shots:
        t, at = 0.0, None
        for s in shots:
            if s.get("beat") == "payoff":
                at = t
                break
            t += est_seconds(doc, s)
        if at is None:
            probs.append('no shot is marked "beat": "payoff": mark the shot where the first surprise lands (the first '
                         'fact that sounds wrong, the first consequence, the first number that hits)')
        elif at > by:
            probs.append(f"the first payoff (shot {s.get('id')}) starts at about {at:.0f} s, later than {by:g} s: cut the "
                         "set-up, or open cold on it and go back")
    med = checks.get("median_shot")
    if med and len(shots) >= 3:
        d = sorted(est_seconds(doc, s) for s in shots)
        m = d[len(d) // 2] if len(d) % 2 else (d[len(d) // 2 - 1] + d[len(d) // 2]) / 2
        if m > med:
            probs.append(f"the middle shot lasts about {m:.1f} s, longer than {med:g} s: a new picture every 2–3 seconds; "
                         "split long lines into two shots, each with its own picture")
    return probs


def skill_problems(root: Path, doc: dict, skill: dict | None = None) -> list[str]:
    """What the project's skill checks (skill.json "checks") find: its shape, the story outline, the briefs."""
    sk = skill
    if sk is None and doc.get("template"):
        try:
            sk = load_skill(doc["template"])
        except SystemExit:
            sk = None
    checks = (sk or {}).get("checks")
    if not isinstance(checks, dict) or checks_problems(checks):
        return []
    wrote = wants_story(doc, sk)
    probs = shape_problems(doc, checks, wrote)
    story = root / "story.md"
    if checks.get("story") and wrote and not (story.is_file() and story.read_text(encoding="utf-8").strip()):
        probs.append(f"no story.md: outline the story first ({HERE.parent / 'references' / 'story.md'}), run its "
                     "checks on the lines and rewrite what fails")
    if checks.get("brief"):
        bare = [str(s.get("id")) for s in doc.get("shots") or [] if not str(s.get("brief", "")).strip()]
        if bare:
            probs.append(f"{len(bare)} shots have no brief ({', '.join(bare[:10])}{' …' if len(bare) > 10 else ''}): give each "
                         "one plain sentence in the user's language, what is on screen and what happens")
    return [f"skill {sk.get('id')}: {p}" for p in probs]


# ---------------------------------------------------------------- voice

def voice_cfg(root: Path, doc: dict) -> dict:
    """voice/voice.json (the lines with the voice and the pauses), read back as the voice step reads it."""
    vdir = root / "voice"
    vdir.mkdir(exist_ok=True)
    lines = [{"id": s["id"], "text": spoken(s["line"]), **({"pause_after": s["pause_after"]} if "pause_after" in s else {}),
              **({"tone": str(s["tone"])} if "tone" in s else {}), **({"span": s["span"]} if s.get("span") else {})}
             for s in doc["shots"] if str(s.get("line", "")).strip() and not silent(doc)]
    v = dict(doc["voice"])
    if v.get("loudness") is None:     # levelled anyway: a voice-over as made plays far too quiet (-20 to -26 LUFS)
        v["loudness"] = VOICE_LOUDNESS
    cfg = {"voice": v, "gap": doc["gap"], "lines": lines}
    (vdir / "voice.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")
    return V.load(root) if lines else cfg


def silent(doc: dict) -> bool:
    """voice.off: no voice at all; each line is shown as subtitles for as long as it takes to read, over the music.
    A lyric video (`song`) has no voice either: the song is the sound, its lines are timed by the singing."""
    return (doc.get("voice") or {}).get("off") is True or song_of(doc) is not None


# ---------------------------------------------------------------- a song: lyric videos

SONG_LEAD = 0.25   # a lyric shot without its own `cut` starts this long before its line is sung
SONG_MIN = 0.4     # seconds a shot lasts at least
LYRIC_UNIT = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uf900-\ufaff\uac00-\ud7af]|[0-9A-Za-z\u00c0-\u024f'\u2019]+")


def song_of(doc: dict) -> dict | None:
    """The song of a lyric video (`song`: {src, start, end, …}), or None."""
    s = doc.get("song")
    return s if isinstance(s, dict) and s.get("src") else None


def lyric_units(line: str) -> list[str]:
    """What is sung one at a time in a lyric line, as layout.html counts it: each Chinese (Japanese, Korean)
    character, each word of letters or digits; `**`, `|` and punctuation are not."""
    return LYRIC_UNIT.findall(re.sub(r"\*\*|[|｜]", "", str(line or "")))


def song_spans(doc: dict) -> dict:
    """Where every shot sits in the song, {id: (start, end)} in the song's seconds: the first at `song.start`; each
    other at its `cut` (lyrics.py puts it on a beat just before the line), else SONG_LEAD before its `sung`, else
    right after the shot before it (its `duration`); each ends where the next starts, the last at `song.end`."""
    sg = song_of(doc) or {}
    shots = doc.get("shots") or []
    start = float(sg.get("start") or 0)
    end = float(sg.get("end") or 0)
    starts = []
    for k, s in enumerate(shots):
        if k == 0:
            t = start
        elif isinstance(s.get("cut"), (int, float)) and not isinstance(s.get("cut"), bool):
            t = float(s["cut"])
        elif isinstance(s.get("sung"), list) and s["sung"] and isinstance(s["sung"][0], (int, float)):
            t = float(s["sung"][0]) - SONG_LEAD
        else:
            t = starts[-1] + float(shots[k - 1].get("duration") or 3)
        starts.append(round(t, 3))
    if not end:
        end = starts[-1] + float((shots[-1] if shots else {}).get("duration") or 4) if starts else start
    ends = starts[1:] + [round(end, 3)]
    return {s["id"]: (a, b) for s, a, b in zip(shots, starts, ends)}


def song_problems(root: Path, doc: dict) -> list[str]:
    sg = doc.get("song")
    if sg is None:
        return []
    if not isinstance(sg, dict) or not sg.get("src"):
        return ['song must be {"src": "media/song/x.mp3", "start": 0, "end": 90, …} (lyrics.py PROJECT --song FILE makes it)']
    probs, fp = [], Path(str(sg["src"]))
    if fp.is_absolute() or ".." in fp.parts or fp.suffix.lower() not in MUSIC_ASSET:
        probs.append(f"song.src {sg['src']!r}: an audio file inside the project, by a relative path")
    elif not (root / fp).is_file():
        probs.append(f"song.src {sg['src']!r} not found")
    num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
    for k, lo, hi in (("start", 0, 3600), ("end", 0, 3600), ("fade", 0, 10), ("fade_in", 0, 10)):
        if sg.get(k) is not None and not (num(sg[k]) and lo <= sg[k] <= hi):
            probs.append(f"song.{k} must be a number of seconds from {lo} to {hi}")
    if not num(sg.get("end")):
        probs.append("song.end: where the film stops in the song (seconds); the last shot runs to it")
    elif num(sg.get("start") or 0) and sg["end"] <= (sg.get("start") or 0) + 3:
        probs.append("song.end must come after song.start")
    if sg.get("times") and not (root / str(sg["times"])).is_file():
        probs.append(f"song.times {sg['times']!r} not found (lyrics.py writes it: the song's beats)")
    if sg.get("cover") and not (root / str(sg["cover"])).is_file():
        probs.append(f"song.cover {sg['cover']!r} not found")
    if probs or not doc.get("shots"):
        return probs
    spans = song_spans(doc)
    for s in doc["shots"]:
        w = f"shot {s.get('id')}"
        a, b = spans[s["id"]]
        if b - a < SONG_MIN:
            probs.append(f"{w}: lasts {b - a:.2f} s in the song ({a:.2f}–{b:.2f}); a shot needs {SONG_MIN} s at least "
                         "(its cut, or its sung, is at or before the shot before it)")
        sung = s.get("sung")
        if sung is not None:
            if not (isinstance(sung, list) and len(sung) == 2 and all(num(x) for x in sung) and sung[0] < sung[1]):
                probs.append(f"{w}: sung is [start, end], the seconds of the song the line is sung in")
            elif not (a - 0.05 <= sung[0] < b):
                probs.append(f"{w}: sung starts at {sung[0]} but the shot runs {a:.2f}–{b:.2f} in the song")
        words = s.get("words")
        if words is not None:
            n = len(lyric_units(s.get("line", "")))
            if not (isinstance(words, list) and all(num(x) for x in words)):
                probs.append(f"{w}: words is a list of seconds in the song, when each character (or word of letters) is sung")
            elif len(words) != n:
                probs.append(f"{w}: words has {len(words)} times but its line has {n} sung characters or words")
            elif any(y < x for x, y in zip(words, words[1:])):
                probs.append(f"{w}: words must not go back in time")
        if s.get("layout") == "lyric":
            if s.get("form") and s["form"] not in LYRIC_FORMS:
                probs.append(f"{w}: form must be one of {', '.join(LYRIC_FORMS)}")
            if s.get("deco") and s["deco"] not in LYRIC_DECO:
                probs.append(f"{w}: deco must be one of {', '.join(LYRIC_DECO)}")
            if s.get("backdrop") and s["backdrop"] not in LYRIC_BACKDROPS:
                probs.append(f"{w}: backdrop must be one of {', '.join(LYRIC_BACKDROPS)}")
            if not str(s.get("line", "")).strip() and not s.get("title") and not (s.get("image") or s.get("backdrop") or sg.get("cover")):
                probs.append(f"{w}: a lyric shot needs its line (the words sung), a title (an intro card), or a picture "
                             "(an instrumental stretch)")
    if doc["shots"][0].get("cut") not in (None, sg.get("start") or 0):
        probs.append("the first shot starts at song.start: leave its cut out")
    return probs


def song_beats(root: Path, doc: dict) -> tuple[list, list]:
    """The song's beats and downbeats (seconds in the song), from song.times (lyrics.py); empty without one."""
    sg = song_of(doc) or {}
    try:
        t = json.loads((root / str(sg["times"])).read_text(encoding="utf-8")) if sg.get("times") else {}
    except (OSError, ValueError):
        t = {}
    return [float(x) for x in t.get("beats") or []], [float(x) for x in t.get("downbeats") or []]


def song_shot(root: Path, doc: dict, s: dict, t0: float, t1: float) -> dict:
    """What the lyric layout needs to know of the song for one shot: where the shot is in it (so the background,
    the clip and the card's progress line run on across cuts), when each character is sung (seconds into the shot:
    `words`, else spread evenly over `sung`), and the beats inside the shot."""
    sg = song_of(doc) or {}
    out = {"song_t0": round(t0, 3), "song_film": [float(sg.get("start") or 0), float(sg.get("end") or t1)]}
    units = lyric_units(s.get("line", ""))
    sung = s.get("sung") if isinstance(s.get("sung"), list) and len(s["sung"]) == 2 else None
    words = s.get("words") if isinstance(s.get("words"), list) and len(s["words"]) == len(units) else None
    if units:
        if words:
            times = [float(x) for x in words]
        else:
            a, b = (float(sung[0]), float(sung[1])) if sung else (t0 + SONG_LEAD, t0 + SONG_LEAD + 0.28 * len(units))
            step = (b - a) * 0.8 / max(1, len(units))     # the last held note takes the rest of the line
            times = [a + k * step for k in range(len(units))]
        out["times"] = [round(x - t0, 3) for x in times]
    if sung:
        out["sung"] = [round(float(sung[0]) - t0, 3), round(float(sung[1]) - t0, 3)]
    beats, downs = song_beats(root, doc)
    dset = {round(x, 3) for x in downs}
    out["beats"] = [[round(b - t0, 3), 1 if round(b, 3) in dset else 0] for b in beats if t0 - 0.5 <= b <= t1 + 0.1]
    if sg.get("title"):
        out["song_title"] = str(sg["title"])
    if sg.get("artist"):
        out["song_artist"] = str(sg["artist"])
    if sg.get("cover"):
        out["song_cover"] = str((root / str(sg["cover"])).resolve())
    if sg.get("license"):
        out["song_license"] = str(sg["license"])
    return out


def music_of(doc: dict) -> dict:
    """The music track: a lyric video's song (whole, at its own level), else `music`."""
    sg = song_of(doc)
    if not sg:
        return doc.get("music") or {}
    return {"src": sg["src"], "start": float(sg.get("start") or 0), "fade": float(sg.get("fade", 3)),
            "fade_in": float(sg.get("fade_in", 0.3 if sg.get("start") else 0)), "volume": 1.0,
            **({"credit": sg["credit"]} if sg.get("credit") else {}), **({"source": sg["source"]} if sg.get("source") else {})}


def read_time(doc: dict, line: str) -> float:
    """How long a line stays up without a voice: its characters at voice.read_cps a second (default 5.5; in English
    its letters and digits, default 14: about 170 words a minute), plus 0.4 s, at least voice.read_min (1.6)."""
    v = doc.get("voice") or {}
    n = len(re.sub(r"\W", "", re.sub(r"\*\*", "", spoken(line))))
    cps = float(v.get("read_cps", EN_READ_CPS if english(doc) else 5.5))
    return round(max(float(v.get("read_min", 1.6)), n / cps + 0.4), 3)


def voice(root: Path, doc: dict, via: str | None) -> None:
    if silent(doc):
        return
    if voice_cfg(root, doc)["lines"]:
        V.make(root, via, False)


def line_audio(root: Path) -> dict:
    f = root / "voice" / "lines.json"
    if not f.exists():
        return {}
    return {ln["id"]: ln for ln in json.loads(f.read_text(encoding="utf-8"))["lines"]}


# ---------------------------------------------------------------- render

def shot_timing(doc: dict, s: dict, audio: dict) -> tuple[float, dict | None]:
    if song_of(doc):       # a lyric video: the shot lasts from its place in the song to the next shot's
        t0, t1 = song_spans(doc).get(s["id"], (0.0, float(s.get("duration", 3))))
        d = round(max(SONG_MIN, t1 - t0), 3)
        return d, {"id": s["id"], "text": spoken(s.get("line", "")), "duration": d, "file": None, "song": [t0, t1]}
    if silent(doc):
        line = spoken(s.get("line", ""))
        if not line.strip():
            return float(s.get("duration", 3)), None
        d = float(s["duration"]) if s.get("duration") else read_time(doc, s["line"])
        return round(d, 3), {"id": s["id"], "text": line, "duration": d, "file": None}
    a = audio.get(s["id"])
    if a and a["text"].strip() == spoken(s.get("line", "")).strip():   # the pause after it as the voice step laid it
        d = a["duration"] + float(a["pause"] if "pause" in a else s.get("pause_after", doc["gap"]))
        return round(d + reading_hold(doc, s, a, d), 3), a
    if str(s.get("line", "")).strip():
        sys.exit(f"error: shot {s['id']} has no voice for its current line; run explainer.py voice")
    return float(s.get("duration", 3)), None


HOLD_MAX = 0.6      # seconds at most that a shot waits for a text that came in with its last words


def reading_need(text: str, said: bool, en: bool = False) -> float:
    """How long a text must stand to be read: one the voice says as it comes in is heard too, and needs less."""
    n = len(re.sub(r"\W", "", text)) / (2.4 if en else 1)
    return max(0.6, 0.25 + n / 12) if said else max(0.8, 0.3 + n / 9)


def reading_hold(doc: dict, s: dict, a: dict, dur: float) -> float:
    """How much longer than its line and pause (`dur`) a shot stays, so that a text bound to one of the last words is
    not cut away before it is read: up to HOLD_MAX. 0 without word times, or with the binding off."""
    root = getattr(doc, "root", None)
    heard = heard_of(root, a) if root and a.get("file") else None
    if not heard or s.get("layout") == "lyric":
        return 0.0
    late = [c["t"] + c["need"] for c in CUE.reads(doc, s, dur, heard)]
    return round(min(HOLD_MAX, max(0.0, max(late, default=0.0) - dur)), 3)


def shot_images(s: dict) -> list[str]:
    return [p for p in [s.get("image")] + [it.get("image") for it in s.get("items") or []] if p]


def shot_files(s: dict) -> list[str]:
    """Every file the shot's pictures come from: its pictures and its moving clip."""
    return shot_images(s) + ([s["video"]] if s.get("video") else [])


# ---------------------------------------------------------------- when a layout's items come up

REVEAL_LAYOUTS = ("list", "timeline", "chart", "line", "steps", "route", "table", "map") + tuple(COMPONENTS)   # the ones that bring their items up one by one
REVEAL_LEAD = 0.1        # an item comes up this long before its first word is heard (a subtitle: SUB_LEAD)
REVEAL_LAND = {"chart": 0.4, "map": 0.4}   # a figure that grows starts this long before its word, so that it stands when it is said
REVEAL_GAP = 0.25        # seconds at least between two items coming up where there is room…
REVEAL_TIGHT = 0.15      # …and where unnamed ones must squeeze in before a named one (their ticks thin out: SFX_TICK_GAP)
REVEAL_SLACK = 0.2       # a named item may come up this much after its word, to make room for the ones before it
REVEAL_SPREAD = (0.08, 0.85)   # items the voice does not name: between the ones it does, or over this share of the shot
REVEAL_REST = 0.8        # the last item the voice does not name is in, and stays on screen this long, before the shot ends (short shots: from 60%)
REVEAL_LAST = 0.88       # no item comes up later than this share of the shot, nor so late that it is not in by its end:
REVEAL_SETTLE = {"chart": 0.8, "number": 1.2}   # how long an item takes to come in (a chart's bar grows; the others: 0.45 s), at the look's speed
REVEAL_SETTLE.update({name: spec.get("settle", 0.6) for name, spec in COMPONENTS.items()})
NUMERALS = re.compile(f"[{CN.N}]+")


def finite(v) -> bool:
    """A number as layout.html takes one (isFinite(+v)): a number or a numeric string, not empty."""
    if v is None or v == "" or isinstance(v, (list, dict)):
        return False
    try:
        return math.isfinite(float(v))
    except (TypeError, ValueError):
        return False


def reveal_things(s: dict) -> list:
    """What a layout brings up one by one, in its order and as layout.html picks them: the steps (items, else
    bullets; six at most), the points of a line (with a value), the stops of a route (with x and y), the bars of a
    chart, the dates of a timeline, the points of a list (bullets)."""
    lay, items = s.get("layout"), s.get("items") or []
    if lay in COMPONENTS:
        field = COMPONENTS[lay].get("reveal", "items")
        if field == "items":
            return list(items)
        if field not in s:
            return []
        return [{"value" if finite(s[field]) else "text": s[field], "at": s.get("at")}]
    if lay == "number":     # the figure, when it counts up (number_figure); the shot's own `at` is its time
        v = number_figure(s)
        return [] if v is None else [{"value": v[0], **({"at": s["at"]} if "at" in s else {})}]
    if lay == "steps":
        return list(items or [{"label": b} for b in s.get("bullets") or []])[:6]
    if lay == "line":
        return [it for it in items if isinstance(it, dict) and finite(it.get("value"))]
    if lay == "route":
        return [it for it in items if isinstance(it, dict) and finite(it.get("x")) and finite(it.get("y"))]
    if lay in ("chart", "timeline", "table"):
        return list(items)
    if lay == "map":
        return [it for it in items if isinstance(it, dict) and finite(it.get("x")) and finite(it.get("y"))]
    return list(s.get("bullets") or []) if lay == "list" else []


def said_form(text: str, show: dict | None = None) -> tuple[str, list[int]]:
    """`text` as items are looked for in it, and where in `text` each of its characters comes from: numbers as digits
    (as the subtitle shows them, cn_digits, and the ones it keeps as words too, so 一天 meets 1天, 第二天 第2天),
    without punctuation, spaces or **, lower case."""
    out: list[tuple[str, int]] = []

    def plain(a: int, b: int) -> None:          # text[a:b] as it stands, its numerals as digits
        k = a
        for m in NUMERALS.finditer(text, a, b):
            out.extend((text[c], c) for c in range(k, m.start()))
            w, v = m.group(), CN._int(m.group())
            d = str(v) if v is not None else "".join(str(CN.DIG[c]) for c in w) if all(c in CN.DIGITS for c in w) else None
            out.extend([(c, m.start()) for c in d] if d else [(text[c], c) for c in range(m.start(), m.end())])
            k = m.end()
        out.extend((text[c], c) for c in range(k, b))

    at = 0
    for a, b, shown_ in CN.changes(text, show):
        plain(at, a)
        out.extend((c, a) for c in shown_)
        at = b
    plain(at, len(text))
    kept = [(c.lower() if len(c.lower()) == 1 else c, i) for c, i in out if re.match(r"\w", c)]
    return "".join(c for c, _ in kept), [i for _, i in kept]


# words that name nothing on their own in an English line: an item is not named by "the" or "of" in its label
EN_SMALL = set("a an the of to in on at by for from with and or but is are was its it this that as".split())


def reveal_keys(thing, en: bool = False) -> list[str]:
    """The words an item may be named by in its line (in said_form): its label and its text, whole and cut at
    punctuation and spaces, the numbers of two or more digits in them, and its value. A one-character label counts
    whole; other keys need two characters, and a unit or measure word alone (分钟, 天) is none; in English (en) nor
    a small word alone (the, of)."""
    it = thing if isinstance(thing, dict) else {"label": thing}
    keys: list[str] = []
    for f in ("label", "text"):
        raw = re.sub(r"\*\*", "", str(it.get(f) or ""))
        if en:      # 143,000 is one number, as the line is heard
            raw = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", raw)
        pieces = [said_form(p)[0] for p in re.split(r"[^\w.]+", raw)]
        # whole, unless that runs two numbers together (1/2, 12:14)
        parts = ([] if re.search(r"\d[^\w.]+\d", raw) else [said_form(raw)[0]]) + pieces
        parts += [d for p in pieces for d in re.findall(r"\d{2,}", p)]
        for k, p in enumerate(parts):
            if p and p not in keys and not CN.MEASURE.fullmatch(p) and not (en and p in EN_SMALL) and (
                    len(p) >= 2 or (k == 0 and f == "label" and re.fullmatch("[㐀-鿿]", p))):
                keys.append(p)
    v = it.get("value")
    if finite(v) and not isinstance(v, bool):
        v = said_form(f"{float(v):.6f}".rstrip("0").rstrip("."))[0]
        if len(v) >= 2 and v not in keys:
            keys.append(v)
    return keys


def named_spans(things: list, form: str, en: bool = False) -> list[list[tuple[int, int]]]:
    """Every place in a line (in said_form) where each item is named by one of its reveal_keys, (start, end)."""
    out = []
    for th in things:
        spans = set()
        for key in reveal_keys(th, en):
            pat = (r"(?<!\d)" if key[0].isdigit() else "") + re.escape(key) + (r"(?!\d)" if key[-1].isdigit() else "")
            spans.update((m.start(), m.end()) for m in re.finditer(pat, form))
        out.append(sorted(spans))
    return out


def reveal_pick(opts: list, own: list, gap: float, last: float, worth=None) -> list:
    """Which naming each item comes up at, of opts[i] = [(seconds, start, end)] (None: not named; spread later).
    own[i]: the item's own `at`, kept. In the line's order, each named after the one before, and with room for the
    items around it (`gap` apart from the shot's start, the last by `last`, give or take REVEAL_SLACK); as much named,
    by as long words, as can be (a word counts up to four characters; `worth(start, end)` counts otherwise); of equal
    choices the earliest."""
    worth = worth or (lambda a, b: min(4, b - a))
    states = {(-gap, -1, 0): (0, 0.0, [])}     # (when the last one came up, which, where its name ends): the best so far
    for i, opt in enumerate(opts):
        new: dict = {}

        def put(k, v):
            if k not in new or v[:2] > new[k][:2]:
                new[k] = v
        for (tp, ip, pos), (sc, early, ch) in states.items():
            room = tp + gap * (i - ip)
            if own[i] is not None:
                if own[i] >= room - REVEAL_SLACK:
                    put((max(own[i], room), i, pos), (sc, early, ch + [None]))
                continue
            put((tp, ip, pos), (sc, early, ch + [None]))
            for t, a, b in opt:
                if a >= pos and t >= room - REVEAL_SLACK:
                    put((max(t, room), i, b), (sc + worth(a, b), early - t, ch + [(t, a, b)]))
        states = new
    done = [v for (tp, ip, _), v in states.items() if tp + gap * (len(opts) - 1 - ip) <= last + REVEAL_SLACK]
    return max(done, key=lambda v: v[:2])[2] if done else [None] * len(opts)


def reveal_times(doc: dict, s: dict, dur: float, heard: dict | None = None) -> list[float] | None:
    """When a one-by-one layout (REVEAL_LAYOUTS) brings up each of its items, seconds into the shot: layout.html draws
    them then (shot.reveal) and the sound effects land on them. An item comes up as the voice names it (its label,
    text or value heard in the line, numbers as digits; REVEAL_LEAD before the word), or at its own `at` when it
    has one; the items the voice does not name are spread between their neighbours (a route's stops by the length
    of their legs, a line's points by their x), over 8–85% of the shot when none is named or the voice was not
    timed, and early enough that the last one is in and rests REVEAL_REST before the shot ends. REVEAL_GAP apart where there is room (REVEAL_TIGHT where unnamed ones squeeze in around a named one),
    none after REVEAL_LAST of the shot. None: not such a layout."""
    things = reveal_things(s) if s.get("layout") in REVEAL_LAYOUTS + ("number",) else []
    n = len(things)
    if not n or dur <= 0:
        return None
    spd = max(0.25, min(4.0, float((doc.get("look") or {}).get("speed") or 1)))
    last = max(0.0, min(dur * REVEAL_LAST, dur - REVEAL_SETTLE.get(s.get("layout"), 0.45) / spd))
    gap, tight = min(REVEAL_GAP, last / max(1, n - 1)), min(REVEAL_TIGHT, last / max(1, n - 1))
    own = [isinstance(th, dict) and finite(th.get("at")) and not isinstance(th.get("at"), bool) for th in things]
    t: list = [min(last, max(0.0, float(th["at"]))) if own[i] else None for i, th in enumerate(things)]
    line = re.sub(r"\*\*", "", spoken(s.get("line", "")))
    times = char_times(line, heard, float((heard or {}).get("duration") or dur)) if heard and line.strip() else None
    lead = REVEAL_LAND.get(s.get("layout"), REVEAL_LEAD) if CUE.on(doc, s) else REVEAL_LEAD
    if times:
        form, src = said_form(line, s.get("show") if isinstance(s.get("show"), dict) else None)
        core = [0]                      # how many word characters (char_times) come before each place of the line
        for c in line:
            core.append(core[-1] + bool(re.match(r"\w", c)))
        en, worth = english(doc), None
        if en:      # English: an item is named by whole words (Earth, Earths, Earth's; not the earth in earthquake),
            # and a name of two words or more counts more than one of one (gill hearts over hearts)
            edge = lambda a, b: ((src[a] == 0 or not line[src[a] - 1].isalnum())
                                 and re.match(r"(?:['’]?s|es)?(?![^\W_])", line[src[b - 1] + 1:]) is not None)
            worth = lambda a, b: min(4, 2 + 2 * bool(re.search(r"\s", line[src[a]:src[b - 1] + 1])))
        opts = [[(min(last, max(0.0, times[core[src[a]]] - lead)), a, b) for a, b in spans if core[src[a]] < len(times)
                 and (not en or edge(a, b))]
                for spans in named_spans(things, form, en)]
        for i, got in enumerate(reveal_pick(opts, t, tight, last, worth)):
            if got:
                t[i] = got[0]
    if s.get("layout") == "number" and t[0] is None:
        return None             # not heard: the figure counts up on the layout's own clock
    w = [1.0] * n                      # how far each item is from the one before: the unnamed ones are spread by it
    if s.get("layout") == "route":
        ar = 1.45 if doc["canvas"]["w"] / doc["canvas"]["h"] > 1.25 else 1.15     # the map panel's shape, as pen_cues
        w = [1.0] + [max(1.0, 1000 * math.hypot((float(b["x"]) - float(a["x"])) * ar, float(b["y"]) - float(a["y"]))) ** 0.75
                     for a, b in zip(things, things[1:])]
    elif s.get("layout") == "line" and all(finite(th.get("x")) for th in things):
        xs = [float(th["x"]) for th in things]
        if max(xs) > min(xs):
            w = [1.0] + [max(1e-6, abs(b - a)) for a, b in zip(xs, xs[1:])]
    cw = [0.0]
    for x in w[1:]:
        cw.append(cw[-1] + x)

    def between(i: int, a: int, b: int, ta: float, tb: float) -> float:
        return ta + (tb - ta) * ((cw[i] - cw[a]) / (cw[b] - cw[a]) if cw[b] > cw[a] else (i - a) / max(1, b - a))

    rest = max(dur * 0.6, dur - REVEAL_SETTLE.get(s.get("layout"), 0.45) / spd - REVEAL_REST)
    lo, hi = dur * REVEAL_SPREAD[0], min(last, dur * REVEAL_SPREAD[1], rest)
    known = [i for i in range(n) if t[i] is not None]
    if not known:
        t = [lo if n == 1 else between(i, 0, n - 1, lo, hi) for i in range(n)]
    else:
        a0, a1 = known[0], known[-1]
        start = min(lo, max(0.0, t[a0] - gap * a0))          # before the first named one: from about 8% up to it
        for i in range(a0):
            t[i] = between(i, 0, a0, start, t[a0])
        for a, b in zip(known, known[1:]):
            for i in range(a + 1, b):
                t[i] = between(i, a, b, t[a], t[b])
        end = min(last, max(hi, t[a1] + gap * (n - 1 - a1)))  # after the last named one: on to about 85%
        for i in range(a1 + 1, n):
            t[i] = between(i, a1, n - 1, t[a1], end)
    for i in range(1, n):
        t[i] = max(t[i], t[i - 1] + tight)
    if t[-1] > last:
        t[-1] = last
        for i in range(n - 2, -1, -1):
            t[i] = min(t[i], t[i + 1] - tight)
    return [round(max(0.0, x), 2) for x in t]


SCENE_SETS = ("plain", "room", "shop", "office", "lab", "city", "street", "field", "sea", "night", "sunset", "space", "control")
SCENE_POSES = ("stand", "walk", "run", "point", "cheer", "think", "phone", "wave", "shrug", "sit", "sad", "carry")
SCENE_TAGS = ("tag", "price", "sticker", "label", "sign", "badge", "big", "strike")


def doc_voice_off(root: Path) -> bool:
    try:
        return silent(json.loads((root / "explainer.json").read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return False


def prop_file(root: Path, pr: dict) -> Path | None:
    """A scene prop's picture: a file in the project (`image`), or a flat icon by name (`icon`, written to
    media/icons/ the first time)."""
    if pr.get("image"):
        f = root / pr["image"]
        return f if f.is_file() else None
    try:
        return IC.get(str(pr.get("icon", "")), root)
    except (KeyError, OSError, ValueError):
        return None


def scene_problems(root: Path, s: dict, w: str) -> list[str]:
    probs = []
    num = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool)
    if s.get("set", "plain") not in SCENE_SETS:
        probs.append(f"{w}: set must be one of {', '.join(SCENE_SETS)}")
    for p in s.get("people") or []:
        if not isinstance(p, dict) or not num(p.get("x", 0.5)) and "x0" not in p:
            probs.append(f"{w}: every person needs x (0–1, where they stand)")
        elif p.get("pose", "stand") not in SCENE_POSES:
            probs.append(f"{w}: pose {p.get('pose')!r} must be one of {', '.join(SCENE_POSES)}")
    for pr in s.get("props") or []:
        if not isinstance(pr, dict) or not (pr.get("icon") or pr.get("image")):
            probs.append(f"{w}: a prop needs an icon (icons.py search WORD) or an image")
        elif pr.get("icon"):
            try:
                ok = IC.exists(str(pr["icon"]))
            except Exception as e:          # no network the first time
                probs.append(f"{w}: the icon set is not here yet ({e}); it is fetched once, online")
                break
            if not ok:
                hint = IC.search(str(pr["icon"]).split("-")[:1], 6)
                probs.append(f"{w}: no icon {pr['icon']!r}" + (f"; near: {', '.join(hint)}" if hint else "; icons.py search WORD"))
        elif not (root / pr["image"]).is_file():
            probs.append(f"{w}: prop image {pr['image']} not found")
    for t in s.get("tags") or []:
        if not isinstance(t, dict) or t.get("kind", "tag") not in SCENE_TAGS:
            probs.append(f"{w}: a tag's kind must be one of {', '.join(SCENE_TAGS)}")
    sc = s.get("screen")
    if sc is not None and not isinstance(sc, dict):
        probs.append(f'{w}: screen is {{"title", "note", "value", "from", "label"}}')
    if not any(s.get(k) for k in ("people", "props", "tags", "screen", "title")) and s.get("set", "plain") == "plain":
        probs.append(f"{w}: an empty scene; give it a set, people, props, tags, a screen or a title")
    return probs


def hud_rows(h) -> list[list]:
    if not isinstance(h, list):
        return []
    rows = []
    for r in h:
        if isinstance(r, (list, tuple)) and len(r) >= 2:
            rows.append([str(r[0]), str(r[1])] + ([str(r[2])] if len(r) > 2 and r[2] else []))
        elif isinstance(r, dict) and r.get("value") not in (None, ""):
            rows.append([str(r.get("label", "")), str(r["value"])] + ([str(r["color"])] if r.get("color") else []))
    return rows


def hud_of(doc: dict, s: dict) -> tuple[list, list]:
    """The counter panel a shot shows: its own `hud`, else the last one before it (it stays up until a shot says
    `"hud": false`); and each row's value in the shot before, for the number to count up from."""
    shots = doc["shots"]
    k = next((i for i, x in enumerate(shots) if x["id"] == s["id"]), 0)
    def at(i):
        for j in range(i, -1, -1):
            h = shots[j].get("hud")
            if h is False:
                return []
            if h:
                return hud_rows(h)
        return []
    cur = at(k)
    if not cur:
        return [], []
    prev = {r[0]: r[1] for r in at(k - 1)} if k else {}
    return cur, [prev.get(r[0]) for r in cur] if prev else []


def shot_data(root: Path, doc: dict, s: dict, dur: float, heard: dict | None = None) -> dict:
    """What layout.html draws the shot from; `heard`: its line's speech times (speech_times), for when its items come up."""
    keys = ("layout", "kicker", "title", "number", "label", "bullets", "focus", "motion", "credit", "size",
            "items", "rank", "active", "unit", "tiers", "transition", "zoom",
            "set", "sign", "planet", "people", "tags", "screen", "title_y", "title_at", "shade",
            "form", "deco", "backdrop", "pos", "cols", "cite")
    shot = {k: json.loads(json.dumps(s[k])) for k in keys if s.get(k) not in (None, "", [])}
    shot["layout"] = s.get("layout", "photo")
    if shot["layout"] in COMPONENTS:
        for k in COMPONENTS[shot["layout"]]["fields"]:
            if k in s:
                shot[k] = json.loads(json.dumps(s[k]))
    shot["duration"] = dur
    shot["index"] = next((k for k, x in enumerate(doc["shots"]) if x["id"] == s["id"]), 0)
    if shot["layout"] == "compare" and isinstance(s.get("vs"), str):
        shot["vs"] = s["vs"]                   # what stands between the two; "" for nothing
    if shot["layout"] == "board":
        shot.update(case_board.context(root, doc["shots"], shot["index"]))
    reveal = reveal_times(doc, s, dur, heard)
    if reveal:
        shot["reveal"] = reveal
    cues = CUE.cues_of(doc, s, dur, heard)       # when the words that name each text are said: the page brings it in then
    if cues:
        shot["cues"] = cues
    if heard and CUE.on(doc, s):
        shot["cued"] = True
    if s.get("image"):
        shot["image"] = str((root / s["image"]).resolve())
    if s.get("video"):
        if s.get("drawn") and shot["layout"] == "cover":
            shot["drawn"] = True               # a clip drawn for it: the cover's paper stays off it, down to the title
        shot["video"] = {"src": s["video"], "start": float(s.get("video_start") or 0)}
        if s.get("video_speed") is not None:   # a set speed (shoot.py fit); without it the clip plays as before
            shot["video"]["speed"] = float(s["video_speed"])
        shot.setdefault("motion", "none")      # the footage moves by itself
    if doc.get("credits") != "screen":     # credits go in cite.md, not on the picture, unless the film asks for them
        shot.pop("credit", None)
    for it in shot.get("items") or []:
        if it.get("image"):
            it["image"] = str((root / it["image"]).resolve())
    if shot["layout"] == "scene" and s.get("props"):
        shot["props"] = [{**pr, "src": str(prop_file(root, pr).resolve())} for pr in s["props"] if isinstance(pr, dict) and prop_file(root, pr)]
    if song_of(doc) and shot["layout"] == "lyric":
        t0, t1 = song_spans(doc).get(s["id"], (0.0, dur))
        shot.update(song_shot(root, doc, s, t0, t1))
        shot["line"] = str(s.get("line", ""))
    hud, hud_from = hud_of(doc, s)
    if hud:
        shot["hud"] = hud
        if hud_from:
            shot["hud_from"] = hud_from
    data = {"w": doc["canvas"]["w"], "h": doc["canvas"]["h"], "style": base_style(doc), "theme": doc.get("theme") or {},
            "brand": doc.get("brand", ""), "date": doc.get("date", ""), "count": len(doc["shots"]), "shot": shot}
    if shot["layout"] in COMPONENTS:
        data["components"] = list(COMPONENTS)
    if english(doc):
        data["lang"] = "en"           # the page sets English: Latin type first, English defaults
    pr = presenter_of(root, doc, s)
    if pr:
        data["presenter"] = pr        # the presenter's round picture in a corner (README "presenter")
    look = resolved_look(root, doc)
    if look:
        data["look"] = look
        data["title"] = doc.get("title", "")
        if any(d.get("kind") == "progress" for d in look.get("decor") or []):
            # a progress line across the whole video: where this shot starts and how long the video is
            audio, t, total = line_audio(root), 0.0, 0.0
            for x in doc["shots"]:
                try:
                    d = shot_timing(doc, x, audio)[0]
                except SystemExit:
                    d = float(x.get("duration", 3))
                if x["id"] == s["id"]:
                    t = total
                total += d
            shot["before"], data["total"] = round(t, 3), round(total, 3)
    return data


PRESENTER_CORNERS = ("br", "bl", "tr", "tl")


def presenter_of(root: Path, doc: dict, s: dict) -> dict | None:
    """The presenter's avatar for this shot (top-level `presenter`: the user's own picture in a round frame in a
    corner), its picture as a path the page loads; none on a shot with `"presenter": false` or with no picture."""
    pr = doc.get("presenter")
    if not isinstance(pr, dict) or not pr.get("image") or s.get("presenter") is False:
        return None
    if pr.get("on") and s.get("layout", "photo") not in pr["on"]:
        return None
    out = {k: pr[k] for k in ("corner", "size", "name", "focus") if pr.get(k) not in (None, "")}
    out["image"] = str((root / pr["image"]).resolve())
    return out


def presenter_problems(root: Path, doc: dict) -> list[str]:
    pr = doc.get("presenter")
    if pr is None or pr is False:
        return []
    if not isinstance(pr, dict) or not pr.get("image"):
        return ['presenter is {"image": "media/me.png", "corner": "br"}: the user\'s own picture, in a round frame in a corner']
    probs = []
    if not (root / pr["image"]).is_file():
        probs.append(f"presenter.image {pr['image']} not found")
    if pr.get("corner") and pr["corner"] not in PRESENTER_CORNERS:
        probs.append(f"presenter.corner must be one of {', '.join(PRESENTER_CORNERS)}")
    sz = pr.get("size")
    if sz is not None and not (isinstance(sz, (int, float)) and not isinstance(sz, bool) and 0.08 <= sz <= 0.3):
        probs.append("presenter.size is its width as a share of the frame's short side (0.08–0.3; 0.16 by default)")
    if pr.get("on") is not None and not (isinstance(pr["on"], list) and all(x in NEEDS for x in pr["on"])):
        probs.append("presenter.on is a list of layouts it shows on (all by default)")
    return probs


def clip_seconds(f: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def clip_frames(root: Path, doc: dict, s: dict, dur: float, dest: Path, at: float | None = None) -> dict:
    """The shot's clip as numbered JPEGs (dest/00001.jpg …) at the video's frame rate, scaled to cover the
    canvas; the page shows frame k at k / fps. A clip shorter than the shot plays a little slower (down to
    0.6x), then holds its last frame. `at`: only the frame of that moment (a still). A shot's `video_speed`
    sets the speed instead (0.25–4: 1.2 plays it 20% faster), still holding the last frame if the clip runs out."""
    W, H, fps = doc["canvas"]["w"], doc["canvas"]["h"], int(doc["canvas"].get("fps", 30))
    src, start = root / s["video"], float(s.get("video_start") or 0)
    left = clip_seconds(src) - start
    speed = 1.0 if left >= dur or left <= 0 else max(0.6, left / dur)
    if s.get("video_speed") is not None:
        speed = min(4.0, max(0.25, float(s["video_speed"])))
    if song_of(doc):      # a lyric video plays its clips at their own speed, on from shot to shot (song_clip_offset)
        speed = min(4.0, max(0.25, float(s.get("video_speed") or 1.0)))
        start += song_clip_offset(doc, s) * speed
    shutil.rmtree(dest, ignore_errors=True)
    dest.mkdir(parents=True)
    first = 0 if at is None else int(at * fps)
    seek = start + first / fps * speed
    vf = (f"setpts=(PTS-STARTPTS)/{speed:.4f},fps={fps},"
          f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=bicubic")
    n = 1 if at is not None else max(1, round(dur * fps))
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{seek:.3f}", "-i", str(src), "-an", "-vf", vf,
                        "-frames:v", str(n), "-q:v", "3", "-threads", os.environ.get("VF_FFMPEG_THREADS", "4"),
                        str(dest / "%05d.jpg")], capture_output=True, text=True)
    got = len(list(dest.glob("*.jpg")))
    if r.returncode != 0 or not got:
        raise RuntimeError(f"shot {s['id']}: could not read the clip {s['video']}: {r.stderr.strip()[-300:]}")
    return {"dir": dest.resolve().as_uri(), "n": got, "fps": fps, "first": first}


def song_clip_offset(doc: dict, s: dict) -> float:
    """In a lyric video, shots in a row with the same clip play it on, as one take across their cuts: this shot's
    clip starts where the shot before it left off (seconds since the first of them)."""
    shots, spans = doc["shots"], song_spans(doc)
    k = next((i for i, x in enumerate(shots) if x["id"] == s["id"]), 0)
    j = k
    while j > 0 and shots[j - 1].get("video") == s.get("video") and float(shots[j - 1].get("video_start") or 0) == float(s.get("video_start") or 0):
        j -= 1
    return round(spans[s["id"]][0] - spans[shots[j]["id"]][0], 3)


def render_key(data: dict, files: list[Path], fps: int) -> str:
    h = hashlib.sha1()
    h.update(LAYOUT.read_bytes())
    if (data.get("shot") or {}).get("layout") == "scene":
        h.update(SCENE_JS.read_bytes())
    layout = (data.get("shot") or {}).get("layout")
    if layout in COMPONENTS:
        h.update(MG.API.read_bytes())
        h.update((MG.DIR / (layout + ".js")).read_bytes())
        data = {k: v for k, v in data.items() if k != "components"}   # unrelated additions
    h.update(json.dumps([data, fps], sort_keys=True, ensure_ascii=False).encode())
    for f in files:
        if f and f.exists():
            st = f.stat()
            h.update(f"{f}:{st.st_size}:{st.st_mtime_ns}".encode())
    return h.hexdigest()[:12]


OPEN_LEAD = 0.7    # seconds into its own time the film's first shot starts: frame 0 is settled (the cover a feed shows)


def open_lead(doc: dict, s: dict) -> float:
    """How far into its page time a shot's video starts: the first shot of a film, so its first frame is a finished
    picture and not a fade-in (not a lyric video, timed to the song, nor a shot of footage, timed to its clip)."""
    shots = doc.get("shots") or []
    if not shots or shots[0].get("id") != s.get("id") or song_of(doc) or s.get("video") or doc.get("open_lead") is False:
        return 0.0
    return OPEN_LEAD


def shot_keys(root: Path, doc: dict, s: dict, dur: float, afile: Path | None,
              heard: dict | None = None) -> tuple[dict, str, str]:
    """The shot's page data; the key of its finished file (pictures and sound) and of its pictures alone."""
    data = shot_data(root, doc, s, dur, heard)
    if lead := open_lead(doc, s):       # render.cjs starts the video this far in
        data = {**data, "lead": lead}
    fps = int(doc["canvas"].get("fps", 30))
    files = [root / p for p in shot_files(s) + look_files(doc.get("look"))]
    files.extend(Path(it["image"]) for it in data["shot"].get("previous", []) if it.get("image"))
    return data, render_key(data, files + ([afile] if afile else []), fps), render_key(data, files, fps)


def pictures_of(rdir: Path, sid: str, vkey: str) -> Path | None:
    """A file that already holds these pictures: drawn earlier in this build, or a finished shot whose sound
    alone differs (the voice levelled another dB, say). Finished shots note theirs as "_pictures"."""
    silent = rdir / f"{sid}-{vkey}.video.mp4"
    if silent.exists():
        return silent
    for j in rdir.glob(f"{sid}-*.json"):
        if re.fullmatch(r"[\w-]+-[0-9a-f]{12}\.json", j.name) and j.with_suffix(".mp4").exists():
            try:
                if json.loads(j.read_text(encoding="utf-8")).get("_pictures") == vkey:
                    return j.with_suffix(".mp4")
            except (OSError, ValueError):
                pass
    return None


def draw(root: Path, doc: dict, s: dict, dur: float, heard: dict | None = None) -> tuple[Path, str, bool]:
    """A shot's pictures (the slow part: the page drawn frame by frame), keyed by all but the voice, so they
    can be drawn as soon as the line's length is known: render/<id>-<key>.video.mp4, without sound.
    Returns the file, the key and whether it was drawn now. `heard`: the line's speech times (its items come up
    as they are said)."""
    CLIP.refresh(root, doc, s, dur, heard)          # a clip drawn to the words of a voice since changed
    data, _, vkey = shot_keys(root, doc, s, dur, None, heard)
    rdir = root / "render"
    rdir.mkdir(exist_ok=True)
    if have := pictures_of(rdir, s["id"], vkey):
        return have, vkey, False
    silent = rdir / f"{s['id']}-{vkey}.video.mp4"
    dfile, part = rdir / f"{s['id']}-{vkey}.video.json", rdir / f"{s['id']}-{vkey}.video.part.mp4"
    frames = rdir / f"{s['id']}-{vkey}.frames" if s.get("video") else None
    try:
        if frames:
            data = {**data, "shot": {**data["shot"], "frames": clip_frames(root, doc, s, dur, frames)}}
        dfile.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        W, H, fps = doc["canvas"]["w"], doc["canvas"]["h"], int(doc["canvas"].get("fps", 30))
        r = subprocess.run(["node", str(RENDER), str(LAYOUT), str(part), "--data", str(dfile), "--duration", f"{dur}",
                            "--width", str(W), "--height", str(H), "--fps", str(fps),
                            "--qa", str(qa_raw(rdir, s["id"], vkey))], capture_output=True, text=True)
    finally:
        dfile.unlink(missing_ok=True)
        if frames:
            shutil.rmtree(frames, ignore_errors=True)
    if r.returncode != 0:
        part.unlink(missing_ok=True)
        qa_raw(rdir, s["id"], vkey).unlink(missing_ok=True)
        raise RuntimeError(f"shot {s['id']}: render failed: {r.stderr.strip()[-400:]}")
    info = json.loads(r.stdout.strip().splitlines()[-1])
    if info.get("errors"):
        part.unlink(missing_ok=True)
        raise RuntimeError(f"shot {s['id']}: page errors: {info['errors']}")
    os.replace(part, silent)
    return silent, vkey, True


def render_one(root: Path, doc: dict, s: dict, audio: dict, heard: dict | None = None) -> tuple[str, str, bool]:
    dur, a = shot_timing(doc, s, audio)
    afile = root / a["file"] if a and a.get("file") else None
    heard = heard if heard is not None else heard_of(root, a)
    CLIP.refresh(root, doc, s, dur, heard)
    data, key, vkey = shot_keys(root, doc, s, dur, afile, heard)
    rdir = root / "render"
    rdir.mkdir(exist_ok=True)
    out, side = rdir / f"{s['id']}-{key}.mp4", rdir / f"{s['id']}-{key}.json"
    if out.exists():
        note_pictures(side, data, vkey)
        return s["id"], str(out.relative_to(root)), False
    src, vkey, _ = draw(root, doc, s, dur, heard)
    side.write_text(json.dumps({**data, "_pictures": vkey}, ensure_ascii=False), encoding="utf-8")
    tmp = rdir / f"{s['id']}-{key}.part.mp4"
    if afile:
        P.ffmpeg("-i", str(src), "-i", str(afile), "-filter_complex", f"[1:a]aresample=48000,apad=whole_dur={dur}[a]",
                 "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-ac", "2",
                 "-t", f"{dur}", "-movflags", "+faststart", str(tmp))
    else:
        P.ffmpeg("-i", str(src), "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-map", "0:v", "-map", "1:a",
                 "-c:v", "copy", "-c:a", "aac", "-t", f"{dur}", "-movflags", "+faststart", str(tmp))
    os.replace(tmp, out)
    if src.name.endswith(".video.mp4"):
        src.unlink(missing_ok=True)
    return s["id"], str(out.relative_to(root)), True


def note_pictures(side: Path, data: dict, vkey: str) -> None:
    """Add "_pictures" to a finished shot made before it was noted (its key matched, so its pictures are these)."""
    try:
        cur = json.loads(side.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cur = data
    if cur.get("_pictures") != vkey:
        tmp = side.with_name(side.stem + ".part.json")
        tmp.write_text(json.dumps({**cur, "_pictures": vkey}, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, side)


def note_finished(root: Path, doc: dict) -> None:
    """Before a build: note the pictures of the shots finished last time, so the early drawing reuses them."""
    audio = line_audio(root)
    for s in doc["shots"]:
        a = audio.get(s["id"])
        if str(s.get("line", "")).strip() and not (a and a["text"].strip() == spoken(s["line"]).strip()):
            continue
        dur, a = shot_timing(doc, s, audio)
        data, key, vkey = shot_keys(root, doc, s, dur, root / a["file"] if a and a.get("file") else None, heard_of(root, a))
        if (root / "render" / f"{s['id']}-{key}.mp4").exists():
            note_pictures(root / "render" / f"{s['id']}-{key}.json", data, vkey)


def resounded(root: Path, doc: dict, s: dict, audio: dict) -> bool:
    """Whether a shot's finished file is out of date in its sound alone (the whole voice levelled by another gain
    after a line changed): it keeps its pictures and gets the new sound in about a second."""
    try:
        dur, a = shot_timing(doc, s, audio)
    except SystemExit:
        return False
    if not a or not a.get("file"):
        return False
    _, key, vkey = shot_keys(root, doc, s, dur, root / a["file"], heard_of(root, a))
    rdir = root / "render"
    return not (rdir / f"{s['id']}-{key}.mp4").exists() and pictures_of(rdir, s["id"], vkey) is not None


def render(root: Path, doc: dict, only: set[str] | None, jobs: int, live: "Live | None" = None) -> dict:
    audio = line_audio(root)
    shots = [s for s in doc["shots"] if not only or s["id"] in only]
    if only:    # the others too when only their sound is new, so the voice keeps one loudness across the cuts
        more = [s for s in doc["shots"] if s["id"] not in only and resounded(root, doc, s, audio)]
        if more:
            print(f"  the voice was levelled again: {', '.join(s['id'] for s in more)} get the new sound too")
        shots += more
    heard = speech_times(root, {s["id"]: audio[s["id"]] for s in shots if s["id"] in audio}, note=False)
    done, made = {}, 0
    with cf.ThreadPoolExecutor(max_workers=max(1, jobs)) as ex:
        futs = [ex.submit(render_one, root, doc, s, audio, heard.get(s["id"])) for s in shots]
        for f in cf.as_completed(futs):
            sid, rel, new = f.result()
            done[sid] = rel
            made += new
            if live:
                live.done(sid, rel)
            if new:
                print(f"  {sid}: {rel}")
    print(f"{len(shots)} shots, {made} rendered, {len(shots) - made} unchanged")
    idx = root / "render" / "index.json"
    cur = json.loads(idx.read_text(encoding="utf-8")) if idx.exists() else {}
    cur.update(done)
    P.write_json(idx, cur)
    try:
        print(qa_summary(qa_collect(root, doc)))
    except (OSError, ValueError, KeyError) as e:      # the check of the text never stops a film
        print(f"qa: not measured ({e})")
    return dissolves(root, doc, cur, jobs)


def said_wav(root: Path, s: dict, v: dict) -> Path | None:
    """A shot's line as voiced so far, as the timeline will play it but before the one gain that levels the whole
    voice (None: no line, or not voiced yet)."""
    line = spoken(s.get("line", ""))
    if not line.strip():
        return None
    f = root / "voice" / "cache" / f"{V.line_key(v, line, s.get('span'))}.wav"
    if not f.exists():          # the runner writes each line whole (a rename), so there means finished
        return None
    return V.rated(f, float(v.get("rate") or 1), bool(v.get("trim")), float(v.get("inner_pause") or V.INNER_PAUSE))


def early_duration(root: Path, doc: dict, s: dict, v: dict) -> float | None:
    """A shot's length from its line as voiced so far (None: not voiced yet). It is what the timeline will
    say: the levelling that comes after changes the loudness, not the length."""
    line = spoken(s.get("line", ""))
    if not line.strip() or silent(doc):
        return shot_timing(doc, s, {})[0]
    said = said_wav(root, s, v)
    if said is None:
        return None
    return shot_timing(doc, s, {s["id"]: {"text": line, "duration": V.seconds(said), "file": str(said.relative_to(root))}})[0]


def build(root: Path, doc: dict, via: str | None, only: set[str] | None, jobs: int) -> dict:
    """Voice and pictures at once: a shot's pictures are drawn as soon as its line is voiced (they need its length,
    and when each word is said: speech_times on the line before levelling); when every line is in, the voice is
    levelled and each shot gets its sound (a second each). While it runs, a film not made before is on the editor's
    timeline from the start (Live)."""
    live = Live(root, doc)
    live.start()
    try:
        return _build(root, doc, via, only, jobs, live)
    except BaseException:
        live.stopped = True       # the timeline says so, with what was finished
        raise
    finally:
        live.close()


def _build(root: Path, doc: dict, via: str | None, only: set[str] | None, jobs: int, live: "Live") -> dict:
    note_finished(root, doc)
    cfg = voice_cfg(root, doc)
    v, speaking = cfg["voice"], bool(cfg["lines"])
    failed: list[BaseException] = []

    def speak():
        try:
            V.make(root, via, False, then_layout=False)
        except BaseException as e:      # the voice step exits on errors: report it once the drawing has stopped
            failed.append(e)

    th = threading.Thread(target=speak, daemon=True)
    if speaking:
        th.start()
    waiting = [s for s in doc["shots"] if not only or s["id"] in only]
    futs = []
    with cf.ThreadPoolExecutor(max_workers=max(1, jobs)) as ex:
        while waiting:
            finished = not th.is_alive()      # read before the look, so the last lines are not missed
            ready = []
            for s in list(waiting):
                dur = early_duration(root, doc, s, v)
                if dur is not None:
                    ready.append((s, dur))
                    waiting.remove(s)
            if ready:     # when their words are said, timed together (one start of the listener)
                with V.SWAP:
                    said = {s["id"]: said_wav(root, s, v) for s, _ in ready}
                    heard = speech_times(root, {sid: {"file": str(f.relative_to(root))} for sid, f in said.items() if f})
                for s, dur in ready:
                    if not finished and V.line_key(v, spoken(s.get("line", "")), s.get("span")) in V.TRIAL and SAID.doubts(spoken(s["line"]), heard.get(s["id"])):
                        waiting.append(s)       # this take is about to be said again (voice.listen)
                        continue
                    dur = early_duration(root, doc, s, v) or dur       # its words are timed now: with its reading hold
                    live.voiced(s["id"], dur, heard.get(s["id"]))
                    futs.append(ex.submit(draw, root, doc, s, dur, heard.get(s["id"])))
                    futs[-1].add_done_callback(lambda f, sid=s["id"]: f.exception() or live.drawn(sid, f.result()[0]))
            if finished or failed:
                break
            time.sleep(1)
        if speaking:
            th.join()
        errs = [f.exception() for f in futs]
        drawn = sum(f.result()[2] for f, e in zip(futs, errs) if not e)
    if failed:
        raise failed[0]
    if errs := [e for e in errs if e]:
        raise errs[0]
    if speaking:
        V.layout(root)
    if drawn:
        print(f"{drawn} shots drawn while the voice was made")
    return render(root, doc, only, jobs, live)


# ---------------------------------------------------------------- the film while it is made

def live_ok(root: Path) -> bool:
    """Whether project.json may show the film being made: there is none yet, it has no shots (new made it empty), or
    it is a live one. A film made before (and maybe edited since) is never touched."""
    try:
        cur = json.loads((root / "project.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        return True
    except (OSError, ValueError):
        return False
    return bool(cur.get("live")) or not ((cur.get("tracks") or {}).get("main") or {}).get("elements")


class Live:
    """The film as it is being made, in project.json, so the editor has the whole film to watch from the user's yes
    on: each shot first its plan still (plan/<id>.jpg; else its picture, else a blank) for its estimated length with
    the subtitles of its line; its real length once the line is voiced; its pictures once drawn; the finished shot
    once it has its sound. The editor reloads each new revision by itself. The file is marked "live" (the editor
    keeps the user from editing it, vf status does not count it as made) until write_project writes the real one,
    which keeps nothing of it. Never stops the making: a write that fails is noted and skipped."""

    EVERY = 1.5     # seconds at least between two writes (the editor looks every 1.5 s while the agent works)

    def __init__(self, root: Path, doc: dict):
        self.root, self.doc = root, doc
        self.on = bool(doc.get("shots")) and live_ok(root)
        self.state: dict[str, dict] = {s["id"]: {} for s in doc.get("shots", [])}
        self.stills: dict[str, dict] = {}
        self.lock, self.wlock = threading.Lock(), threading.Lock()
        self.timer, self.last, self.dirty, self.fresh, self.stopped = None, 0.0, False, None, False
        self.pool = cf.ThreadPoolExecutor(max_workers=2) if self.on else None

    def start(self) -> None:
        if self.on:
            self.dirty = True
            self.flush()

    def voiced(self, sid: str, dur: float, heard: dict | None = None) -> None:
        """The shot's length is known (its line is voiced, or it needs no voice)."""
        if self.on and sid in self.state:
            with self.lock:
                self.state[sid].update(dur=dur, heard=heard)
            self.touch()

    def drawn(self, sid: str, path: Path) -> None:
        """Its pictures are drawn (render/<id>-<key>.video.mp4, no sound yet)."""
        self._add(sid, "draft", Path(path))

    def done(self, sid: str, rel: str) -> None:
        """It is finished, pictures and sound (render/<id>-<key>.mp4)."""
        self._add(sid, "done", self.root / rel)

    def _add(self, sid: str, stage: str, f: Path) -> None:
        if self.on and sid in self.state:
            try:
                self.pool.submit(self._prepare, sid, stage, f)
            except RuntimeError:     # closed
                pass

    def _prepare(self, sid: str, stage: str, f: Path) -> None:
        """The editor's small copies first (the same write_project makes), then the timeline points at the file."""
        n = next(i for i, s in enumerate(self.doc["shots"], 1) if s["id"] == sid)
        try:
            rel = str(f.relative_to(self.root))
            if stage == "done":
                mid, entry = f"{sid}.render", P.describe(self.root, rel, f"第 {n} 镜", shot=sid, variant="render",
                                                         fingerprint=P.fingerprint(f))
            else:
                mid, entry = f"{sid}.draft", P.describe(self.root, rel, f"第 {n} 镜 · 画面", variant="draft",
                                                        fingerprint=P.fingerprint(f))
            P.make_preview(self.root, mid, entry)
        except (SystemExit, Exception):     # a draft gone as its sound went on, say: the finished shot follows
            return
        with self.lock:
            self.state[sid][stage] = (mid, entry)
        self.touch()

    def touch(self) -> None:
        with self.lock:
            self.dirty = True
            if self.timer is not None or not self.on:
                return
            self.timer = threading.Timer(max(0.0, self.EVERY - (time.time() - self.last)), self.flush)
            self.timer.daemon = True
            self.timer.start()

    def flush(self) -> None:
        with self.wlock:
            with self.lock:
                self.timer = None
                if not (self.on and self.dirty):
                    return
                self.dirty = False
                state = {k: dict(v) for k, v in self.state.items()}
            try:
                self.on = self._write(state)
            except Exception as e:      # noqa: BLE001  the preview is a courtesy: never stop the making
                print(f"note: the editor's timeline was not updated: {e}", file=sys.stderr)
            self.last = time.time()

    def close(self) -> None:
        """Wait for the copies being made, write what is new, and stop (before write_project)."""
        if self.pool:
            self.pool.shutdown(wait=True)
        with self.lock:
            if self.timer is not None:
                self.timer.cancel()
                self.timer = None
            self.dirty = self.dirty or self.stopped
        self.flush()
        self.on = False

    def still(self, s: dict, n: int) -> dict:
        """The picture that stands for a shot not drawn yet: its plan still, else its own picture, else a blank."""
        if s["id"] in self.stills:
            return self.stills[s["id"]]
        root, W, H = self.root, self.doc["canvas"]["w"], self.doc["canvas"]["h"]
        f = root / PLAN_DIR / f"{s['id']}.jpg"
        entry = None
        if f.is_file():
            entry = {"path": str(f.relative_to(root)), "kind": "image", "label": f"第 {n} 镜 · 分镜预览", "width": W,
                     "height": H, "variant": "plan", "fingerprint": P.fingerprint(f)}
        else:
            pic = next((p for p in shot_images(s) if (root / p).is_file()
                        and Path(p).suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")), None)
            try:
                entry = P.describe(root, pic, f"第 {n} 镜 · 配图", variant="plan") if pic else None
            except (SystemExit, Exception):
                entry = None
        if entry is None:
            blank = root / P.EDITOR_DIR / "live" / f"blank-{W}x{H}.jpg"
            if not blank.exists():
                blank.parent.mkdir(parents=True, exist_ok=True)
                P.ffmpeg("-f", "lavfi", "-i", f"color=c=0x24262c:s={W}x{H}", "-frames:v", "1", str(blank))
            entry = {"path": str(blank.relative_to(root)), "kind": "image", "label": f"第 {n} 镜 · 还没有画面",
                     "width": W, "height": H, "variant": "plan"}
        self.stills[s["id"]] = entry
        return entry

    def _write(self, state: dict) -> bool:
        """project.json from the state; False when a made film is there instead (then it stops)."""
        root, doc = self.root, self.doc
        audio = line_audio(root)
        media, elements, subs, spans, t = {}, [], [], {}, 0.0
        made = drawn = 0
        for n, s in enumerate(doc["shots"], 1):
            sid, st = s["id"], state.get(s["id"], {})
            line = spoken(s.get("line", ""))
            if st.get("done"):
                (mid, entry), status = st["done"], "done"
                dur = round(entry["duration"], 4)
                made += 1
            elif st.get("draft"):
                (mid, entry), status = st["draft"], "generating"
                dur = round(st.get("dur") or entry["duration"], 4)
                drawn += 1
            else:
                mid, entry = f"{sid}.plan", self.still(s, n)
                status = "generating" if st.get("dur") else "pending"
                dur = round(st.get("dur") or est_seconds(doc, s), 4)
            media[mid] = entry
            elements.append({"id": sid, "type": "video", "name": f"第 {n} 镜", "mediaId": mid, "startTime": round(t, 4),
                             "duration": dur, "trimStart": 0.0, "trimEnd": 0.0, "volume": 1.0,
                             "origin": {"shot": sid, "type": "explainer", "layout": s.get("layout", "photo"),
                                        "summary": shown_line(doc, s) or s.get("title", ""), "line": shown_line(doc, s),
                                        "search": s.get("search", ""), "image": s.get("image", "")},
                             "versions": [mid], "status": status, "redo": None})
            said = audio.get(sid)
            if silent(doc):
                a = shot_timing(doc, s, {})[1]
            elif status == "done" and said and said["text"].strip() == line.strip():
                a = said
            else:
                a = {"duration": max(0.3, dur - float(s.get("pause_after", doc.get("gap", 0.3))))} if line.strip() else None
            subs += subtitle_elements(doc, s, t, a, st.get("heard"))
            spans[sid] = (t, t + dur)
            t += dur
        layers = text_layer_elements(doc, spans, t) if doc.get("texts") else []
        with P.project_lock(root):
            try:
                old = json.loads((root / "project.json").read_text(encoding="utf-8"))
            except FileNotFoundError:
                old = None
            if old is not None and not (old.get("live") or not old["tracks"]["main"]["elements"]):
                return False      # a made film is there now
            if self.fresh is None:    # write_project then starts project.json as it would have
                self.fresh = old is None or bool((old.get("live") or {}).get("fresh"))
            doc_p = {k: v for k, v in (old or {"schema": P.SCHEMA, "revision": 0}).items() if k not in ("media", "tracks", "live")}
            doc_p.update({
                "name": doc.get("title") or root.name, "type": "explainer",
                "settings": {"fps": str(doc["canvas"].get("fps", 30)), "width": doc["canvas"]["w"], "height": doc["canvas"]["h"],
                             "background": "#000000", "font": doc["subtitles"].get("font", P.DEFAULT_FONT)},
                "live": {"shots": len(elements), "done": made, "drawn": drawn, "fresh": self.fresh,
                         **({"stopped": True} if self.stopped else {})},
                "media": media,
                "tracks": {"main": {"id": "main", "name": "主视频", "type": "video", "muted": False, "hidden": False, "elements": elements},
                           "overlay": [{"id": "text-1", "name": "字幕", "type": "text", "hidden": False, "elements": subs + layers}],
                           "audio": []}})
            P.commit_project(root, doc_p, "live")
        return True


def live_start(root: Path) -> bool:
    """The plan's stills on the editor's timeline right on the user's yes (the editor calls it on 开始制作; build then
    carries it on). False when there is a made film already, or nothing to show."""
    doc = load(root)
    if plan_state(root, doc) != "confirmed":
        return False
    live = Live(root, doc)
    ok = live.on
    live.start()
    live.close()
    return ok


# ---------------------------------------------------------------- dissolves

DISSOLVE = 0.5   # seconds in which the last frame of the shot before fades into a `dissolve` shot


def shot_transition(doc: dict, s: dict) -> str:
    return s.get("transition") or (doc.get("look") or {}).get("transition") or "cut"


def dissolves(root: Path, doc: dict, plain: dict, jobs: int = 1) -> dict:
    """The shots to put in project.json: each `dissolve` shot with the last frame of the shot before it
    fading into its start. Shots are rendered one by one, so the fade is made here, from the two files;
    index.json keeps the plain renders (the next shot's fade needs only the last frame, which is the same)."""
    out, prev, pairs = dict(plain), None, []
    fps = int(doc["canvas"].get("fps", 30))
    for s in doc["shots"]:
        rel = plain.get(s["id"])
        if rel and prev and shot_transition(doc, s) == "dissolve":
            pairs.append((s["id"], prev, rel))
        prev = rel
    with cf.ThreadPoolExecutor(max_workers=max(1, jobs)) as ex:   # each one encodes its shot again: a few seconds
        made = {sid: ex.submit(dissolve_one, root, root / a, root / b, sid, fps) for sid, a, b in pairs}
        for sid, f in made.items():
            out[sid] = str(f.result().relative_to(root))
    return out


def dissolve_one(root: Path, prev: Path, cur: Path, sid: str, fps: int) -> Path:
    dur = P.probe(cur)["duration"]
    T = round(min(DISSOLVE, max(0.1, dur * 0.4)), 3)
    key = hashlib.sha1(f"{prev.name}|{cur.name}|{T}|{fps}|dissolve".encode()).hexdigest()[:12]
    out = cur.parent / f"{sid}-{key}.mp4"
    if out.exists():
        return out
    last, tmp = cur.parent / f"{sid}-{key}.last.png", cur.parent / f"{sid}-{key}.part.mp4"
    P.ffmpeg("-sseof", "-0.5", "-i", str(prev), "-update", "1", "-q:v", "1", str(last))
    info = P.probe(cur)
    W, H = info["width"], info["height"]
    graph = (f"[0:v]scale={W}:{H},setsar=1,format=yuv420p,fps={fps},settb=AVTB[a];"
             f"[1:v]setsar=1,format=yuv420p,fps={fps},settb=AVTB[b];"
             f"[a][b]xfade=transition=fade:duration={T}:offset=0,format=yuv420p[v]")
    P.ffmpeg("-loop", "1", "-framerate", str(fps), "-t", f"{T}", "-i", str(last), "-i", str(cur),
             "-filter_complex", graph, "-map", "[v]", "-map", "1:a?", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
             "-pix_fmt", "yuv420p", "-r", str(fps), *P.THREADS, "-c:a", "copy", "-t", f"{dur}", "-movflags", "+faststart", str(tmp))
    os.replace(tmp, out)
    last.unlink(missing_ok=True)
    print(f"  {sid}: dissolve from the shot before ({T} s)")
    return out


# ---------------------------------------------------------------- music under the voice

MUSIC_ASSET = P.AUDIO_EXT
MUSIC_UNDER = 18  # dB under the voice when the script gives neither `volume` nor `under`


def music_problems(root: Path, m) -> list[str]:
    if m in (None, {}, ""):
        return []
    if not isinstance(m, dict) or not m.get("src"):
        return ["music must be an object with src (an audio file in the project), e.g. {\"src\": \"media/music/bed.mp3\", \"volume\": 0.25}"]
    probs, fp = [], Path(str(m["src"]))
    if fp.is_absolute() or ".." in fp.parts or fp.suffix.lower() not in MUSIC_ASSET:
        probs.append(f"music.src {m['src']!r}: an audio file ({', '.join(sorted(MUSIC_ASSET))}) inside the project, by a relative path")
    elif not (root / fp).is_file():
        probs.append(f"music.src {m['src']!r} not found")
    for k, lo, hi in (("volume", 0.0, 2.0), ("under", 3.0, 40.0), ("start", 0.0, 3600.0), ("fade", 0.0, 10.0), ("fade_in", 0.0, 10.0)):
        v = m.get(k)
        if v is not None and not (isinstance(v, (int, float)) and not isinstance(v, bool) and lo <= v <= hi):
            probs.append(f"music.{k} must be a number from {lo:g} to {hi:g}")
    return probs


def level_frames(path: Path, start: float = 0.0, dur: float | None = None, sr: int = 16000, step: float = 0.05,
                 ch: int = 1) -> list[float]:
    """The level (dB) of every 50 ms (`step`) of a sound file, the way `vf skill study` measures a reference.
    `ch` 2: as played in stereo, both channels' power added (a mono file counts as it does under a mono voice)."""
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{start:.3f}", *(["-t", f"{dur:.3f}"] if dur else []), "-i", str(path),
           "-ac", str(ch), "-ar", str(sr), "-f", "s16le", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    a = array.array("h")
    a.frombytes(raw[: len(raw) // 2 * 2])
    hop = int(step * sr)
    return [10 * math.log10(sum(x * x for x in a[i:i + hop * ch]) / hop / 1073741824.0 + 1e-12)
            for i in range(0, len(a) - hop * ch + 1, hop * ch)]


def said_levels(root: Path) -> list[float]:
    """The levels (dB, sorted) of the voice's 50 ms frames while it speaks (voice/narration.wav, its lines' spans)."""
    try:
        lines = json.loads((root / "voice" / "lines.json").read_text(encoding="utf-8"))
        lines = lines.get("lines", lines) if isinstance(lines, dict) else lines
        spans = [(float(ln["start"]), float(ln["end"])) for ln in lines if "start" in ln and "end" in ln]
    except (OSError, ValueError, KeyError, TypeError):
        spans = []
    voice = level_frames(root / "voice" / "narration.wav")
    return sorted(db for k, db in enumerate(voice) if any(a <= (k + 0.5) * 0.05 <= b for a, b in spans)) or sorted(voice)


def music_volume(root: Path, m: dict, entry: dict, total: float = 0.0) -> float:
    """`volume` as given; else from `under` (default MUSIC_UNDER): the music's quieter moments this many dB
    under the voice while it speaks, measured as `vf skill study` measures a reference (the median 50 ms
    level of the voice, against the 30th percentile of the music's), so a study's suggestion lands."""
    if m.get("volume") is not None:
        return round(float(m["volume"]), 3)
    if (doc_voice_off(root)):
        return 1.0                 # no voice: the music is the sound; the export levels the whole film
    said = said_levels(root)
    start = float(m.get("start", 0))
    music = sorted(level_frames(root / entry["path"], start, total or None))
    if not said or not music:
        return 0.25
    voice_db, music_db = said[len(said) // 2], music[int(len(music) * 0.3)]
    return round(max(0.01, min(2.0, 10 ** ((voice_db - float(m.get("under", MUSIC_UNDER)) - music_db) / 20))), 3)


def music_track(root: Path, doc: dict, total: float, old_tracks: list) -> tuple[dict, list]:
    """(media entries, audio tracks): the user's own audio kept, the music under the voice (re)placed;
    a volume the user changed in the editor is kept while the music stays the same file."""
    m = music_of(doc)
    keep = [{**tr, "elements": [e for e in tr.get("elements", []) if e.get("auto") != "music"]} for tr in old_tracks]
    keep = [tr for tr in keep if tr["elements"] or tr.get("id") != "music"]
    if not m.get("src") or total <= 0:
        return {}, keep
    old = next((e for tr in old_tracks for e in tr.get("elements", []) if e.get("auto") == "music"), None)
    entry = P.describe(root, m["src"], "歌曲" if song_of(doc) else "配乐")
    start = float(m.get("start", 0))
    dur = round(max(0.0, min(entry["duration"] - start, total)), 4)
    vol = music_volume(root, m, entry, dur)
    el = {"id": "music-bed", "type": "audio", "name": "配乐", "mediaId": "music.bed", "auto": "music",
          "startTime": 0.0, "duration": dur, "trimStart": round(start, 4), "trimEnd": round(max(0.0, entry["duration"] - start - dur), 4),
          "volume": vol, "autoVolume": vol, "fadeIn": float(m.get("fade_in", 0.5)), "fadeOut": float(m.get("fade", 2.0))}
    if old and old.get("autoVolume") == vol and old.get("volume") != old.get("autoVolume") and old.get("mediaId") == "music.bed":
        el["volume"] = old["volume"]
    if m.get("credit"):
        el["credit"] = str(m["credit"])
    track = next((tr for tr in keep if tr.get("id") == "music"), None)
    if track:
        track["elements"].insert(0, el)
    else:
        keep.insert(0, {"id": "music", "name": "配乐", "type": "audio", "muted": False, "elements": [el]})
    return {"music.bed": entry}, keep


# ---------------------------------------------------------------- sound effects

SFX_DIR = SKILL / "types" / "explainer" / "sfx"     # one file per sound, named for it: whoosh.wav, pop.ogg, …
SFX_NAMES = {"whoosh": "嗖", "pop": "啵", "tick": "嗒", "ding": "叮", "hit": "咚"}
SFX_RANK = ("hit", "ding", "pop", "whoosh", "tick")   # of two sounds too close together, the one first here stays
SFX_GAP = 0.6       # seconds: at most one sound in this time…
SFX_TICK_GAP = 0.25  # …but a tick (an item coming up) may come this close to another sound
SFX_UNDER = 16      # dB: a sound's loudest 50 ms this far under the voice's median 50 ms while it speaks
SFX_QUIETER = {"tick": 3}   # dB further under: the small, frequent ones
SFX_VOICE = -20.0   # dB: the voice's median 50 ms when there is no voice to measure (a -14 LUFS voice-over)
# the whoosh into a cut swells up to its loudest this long before the cut, then fades out so it is silent this long
# after it: the next line's first word (it starts about there) is heard clean, by a listener and by speech recognition
WHOOSH_EARLY, WHOOSH_AFTER = 0.15, 0.03
SFX_EXT = P.AUDIO_EXT | {".oga", ".opus", ".aif", ".aiff"}


def sfx_problems(x) -> list[str]:
    if x in (None, {}):
        return []
    if not isinstance(x, dict):
        return ['sfx must be an object, e.g. {"on": true, "volume": 1.0}']
    probs = []
    if "on" in x and not isinstance(x["on"], bool):
        probs.append("sfx.on must be true or false")
    v = x.get("volume")
    if v is not None and not (isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 4):
        probs.append("sfx.volume must be a number from 0 to 4 (1: about 16 dB under the voice; 0.5: 6 dB quieter)")
    return probs


def sfx_library() -> dict[str, Path]:
    """The sounds there are, {kind: file}; a kind with no file is left out (its moments stay silent)."""
    out = {}
    for kind in SFX_NAMES:
        files = sorted(f for f in SFX_DIR.glob(f"{kind}.*") if f.is_file() and f.suffix.lower() in SFX_EXT)
        if files:
            out[kind] = files[0]
    return out


def sfx_copy(root: Path, kind: str, src: Path) -> str:
    """The sound in the project, media/sfx/<kind>.<ext> (again when the library's file is newer); one the editor
    and the export cannot take as it is becomes a .wav."""
    ext = src.suffix.lower() if src.suffix.lower() in P.AUDIO_EXT else ".wav"
    dest = root / "media" / "sfx" / f"{kind}{ext}"
    if not dest.exists() or dest.stat().st_mtime < src.stat().st_mtime or (
            ext == src.suffix.lower() and dest.stat().st_size != src.stat().st_size):
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_name(f"{kind}.part{ext}")
        if ext == src.suffix.lower():
            shutil.copy2(src, tmp)
        else:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vn", "-ar", "48000", "-c:a", "pcm_s16le", str(tmp)],
                           check=True, capture_output=True)
        os.replace(tmp, dest)
    return str(dest.relative_to(root))


def sfx_shape(path: Path, swell: bool) -> tuple[float, float] | None:
    """(lead, level) of a sound: how long it plays before the moment it marks (a whoosh swells into the cut: up to
    the middle of its loudest 50 ms; the others land as they start: up to their first sound), and its loudest
    50 ms in dB, as it plays in the stereo export next to the mono voice. None when it cannot be read."""
    p = [10 ** (db / 10) for db in level_frames(path, sr=48000, step=0.01, ch=2)]
    if not p:
        return None
    w = [sum(p[i:i + 5]) / len(p[i:i + 5]) for i in range(len(p))]
    top = max(range(len(w)), key=w.__getitem__)
    first = next(i for i, x in enumerate(p) if x >= max(p) / 100)    # within 20 dB of its loudest 10 ms
    return round((top + 2.5) * 0.01 if swell else first * 0.01, 3), 10 * math.log10(w[top] + 1e-12)


def number_figure(s: dict) -> tuple[float, float] | None:
    """The number layout's figure as layout.html counts it up, and the step of its last digit (1, 0.1 …); None when
    it is shown whole (a formula, a repeating decimal, a marked part)."""
    raw = str(s.get("number") or "")
    wm = re.fullmatch(r"\*\*([^*]+)\*\*", raw)
    fig = wm.group(1) if wm else raw
    m = re.match(r"([^0-9\-+]*)([-+]?[0-9][0-9,]*\.?[0-9]*)(.*)$", fig)
    if not m or "**" in fig or re.search(r"[0-9=×÷+\-*/<>≈≠…]", m.group(3)) or re.search(r"[=×÷<>≈≠]", m.group(1)):
        return None
    return float(m.group(2).replace(",", "")), 10.0 ** -(len(m.group(2).split(".")[1]) if "." in m.group(2) else 0)


def number_lands(s: dict, dur: float, reveal: list | None = None, spd: float = 1.0, count: float = 1.2) -> float:
    """When the number layout's figure stops changing: layout.html counts it up for min(`count` s, 45% of the shot) at the
    look's speed, easing out, from when the voice says it (reveal_times: shot.reveal), else from 0.1 s, so its last
    digit settles before the end. A figure shown whole is in by 0.3 s."""
    got = number_figure(s)
    if got is None:
        return 0.3
    target, step = abs(got[0]), got[1]
    if target <= 0:
        return 0.3
    start = reveal[0] * spd if reveal and len(reveal) == 1 else 0.1        # in the look's time, as layout.html
    # ease(x) = 1 - (1 - x)^3 comes within half a step of the last digit at this x
    return (start + min(count, dur * 0.45) * (1 - min(1.0, step / 2 / target) ** (1 / 3))) / spd


CUE_SOUND = {"cover": ("title", "hit"), "headline": ("title", "hit"), "keyword": ("title", "pop"), "number": ("number", "pop"),
             "rank": ("title", "ding"), "qa": ("label", "ding")}      # the text a layout's sound belongs to


def shot_cues(doc: dict, s: dict, dur: float, reveal: list | None = None, said: dict | None = None) -> list[tuple[float, str]]:
    """(seconds into the shot, sound) for what the shot's page reveals, timed as layout.html draws it (an entrance
    at `start` comes in at start / the look's speed): the title of a cover or a headline comes in (hit); a keyword
    lands, a figure stops counting, the chart's highlighted bar is full, the VS of a compare (pop); a ranking
    entry is named, a tier tile drops into its row, the answer comes (ding); each point of a list, timeline or
    grid, each card of steps (tick); the drawn line or route reaches a point (pen_cues). `reveal`: when a one-by-one
    layout brings up its items (reveal_times, as the page has them): its sounds land on those (reveal_cues). `said`: when
    the voice names each text of the shot (cues.said_at; None: not timed): a text's sound comes with it, at its word."""
    spd = max(0.25, min(4.0, float((doc.get("look") or {}).get("speed") or 1)))
    lay, items = s.get("layout", "photo"), s.get("items") or []
    n = len(items)
    field, kind = CUE_SOUND.get(lay, (None, None))
    if said and field in said:
        return [(round(said[field], 3), kind)]
    if reveal and lay in REVEAL_LAYOUTS:
        return [(round(t, 3), kind) for t, kind in reveal_cues(s, reveal, spd, 0.45 if said is not None else 0.8)]
    if lay in ("cover", "headline", "banner"):
        out = [(0.2, "hit")]
    elif lay == "keyword":
        out = [(0.22, "pop")]          # the word first reaches its size (then overshoots and shakes)
    elif lay == "number":
        out = [(number_lands(s, dur, reveal, spd, 0.45 if said is not None else 1.2), "pop")]
    elif lay == "chart" and n:
        a, vals = s.get("active"), [float(it.get("value") or 0) for it in items]
        hi = int(a) if isinstance(a, (int, float)) and not isinstance(a, bool) and 0 <= int(a) < n else vals.index(max(vals))
        out = [(0.4 + hi * min(0.5, (dur - 1.2) / n) + 0.6, "pop")]
    elif lay == "rank":
        out = [(0.6, "ding")]          # TOP n comes with the cut; the name is in at 0.6 s
    elif lay == "tier":
        out = [(max(0.9, min(dur * 0.55, 2.2)) + 0.45, "ding")]
    elif lay == "qa":
        out = [(max(0.8, dur * 0.42), "ding")]
    elif lay == "compare":
        out = [(0.8, "pop")]
    elif lay == "list":
        k = len(s.get("bullets") or [])
        out = [(0.45 + i * min(0.9, (dur - 0.8) / max(1, k)), "tick") for i in range(k)]
    elif lay == "timeline":
        out = [(0.35 + i * min(0.8, (dur - 0.9) / max(1, n)), "tick") for i in range(n)]
    elif lay == "grid":
        out = [(0.2 + i * min(0.6, (dur - 0.8) / max(1, n)), "tick") for i in range(min(n, 4))]
    elif lay == "steps":
        k, ds = min(6, len(items or s.get("bullets") or [])), dur * spd
        gap = min(1.2, max(0.2, (ds - 1.2) / max(1, k)))
        out = [(min(0.4, ds * 0.1) + i * gap, "tick") for i in range(k)]
    elif lay in ("line", "route"):
        out = pen_cues(doc, s, dur * spd)
    else:
        out = []
    return [(round(t / spd, 3), kind) for t, kind in out]


def reveal_cues(s: dict, rv: list[float], spd: float, grow: float = 0.8) -> list[tuple[float, str]]:
    """The sounds of a one-by-one layout whose items come up at `rv` (seconds into the shot), as layout.html draws
    them: a tick as each step, date, point of a list or bar of a chart comes up, and a pop when the chart's
    highlighted bar is full (`active`, else the largest); a line's value as the pen reaches it (tick; the `active`
    one: pop); a route's stop as the pen reaches it (the start a moment before the pen sets off; the `active` stop,
    by default the last: ding)."""
    lay, n, a = s.get("layout"), len(rv), s.get("active")
    act = int(a) if isinstance(a, (int, float)) and not isinstance(a, bool) and 0 <= int(a) < n else None
    if lay == "line":       # (one point is no line: the page draws none)
        return [(t + 0.05 / spd, "pop" if i == act else "tick") for i, t in enumerate(rv)] if n > 1 else []
    if lay == "route":
        act = n - 1 if act is None else act
        return [(max(0.0, t - (0.2 / spd if i == 0 else 0.0)), "ding" if i == act else "tick") for i, t in enumerate(rv)]
    if lay == "board":
        return [(t + 0.18 / spd, "hit") if it["kind"] == "stamp" else (t, "tick")
                for it, t in zip(s["items"], rv)]
    out = [(t, "tick") for t in rv]
    if lay == "chart":
        vals = [float(it.get("value") or 0) if isinstance(it, dict) and finite(it.get("value")) else 0.0 for it in reveal_things(s)]
        hi = act if act is not None else vals.index(max(vals))
        out.append((rv[hi] + 0.75 * grow / spd, "pop"))       # its bar grows over `grow` s at the look's speed, eased: all but full
    return out


def shot_sfx(s: dict, when=None) -> list[tuple[float, str]]:
    """A shot's own sounds, its `sfx` [{"at": seconds into the shot, "kind": "tick"}]: for what the page cannot tell,
    such as the moments of a clip drawn by code. `at` may be words of the line instead ("二十五"; "番茄#2" the second
    time they are said): `when` gives their second, so the sound stays on them when the voice changes."""
    out = []
    for x in s.get("sfx") or []:
        if not isinstance(x, dict) or x.get("kind") not in SFX_NAMES:
            continue
        t = when(x["at"]) if when and isinstance(x.get("at"), str) else x.get("at")
        if finite(t) and not isinstance(t, (bool, str)) and float(t) >= 0:
            out.append((float(t), x["kind"]))
    return out


def pen_cues(doc: dict, s: dict, ds: float) -> list[tuple[float, str]]:
    """When layout.html's pen reaches each point of a `line` (its value comes up: tick; the `active` one's callout:
    pop) or each stop of a `route` (its name comes up: tick; the `active` stop, by default the last: ding). `ds`:
    the shot's length times the look's speed. The pen eases over the whole curve; along a route it spends longer
    on a longer leg (measured here on a map panel of about the usual shape)."""
    num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
    items = [it for it in s.get("items") or [] if isinstance(it, dict)]
    act = s.get("active") if num(s.get("active")) else None
    if s.get("layout") == "line":
        pts = [it for it in items if num(it.get("value"))]
        n = len(pts)
        if n < 2:
            return []
        xs = [float(it["x"]) for it in pts] if all(num(it.get("x")) for it in pts) else []
        xs = xs if xs and max(xs) > min(xs) else list(range(n))
        t0, dr = min(0.6, ds * 0.15), min(3.4, max(0.6, ds * 0.5))
        fr = [min(1.0, max(0.0, (x - xs[0]) / (xs[-1] - xs[0] or 1))) for x in xs]
        # smooth(b) = 3b² - 2b³ reaches fr at b = 1/2 - sin(asin(1 - 2 fr) / 3)
        return [(t0 + dr * (0.5 - math.sin(math.asin(1 - 2 * f) / 3)) + 0.05, "pop" if act is not None and i == int(act) else "tick")
                for i, f in enumerate(fr)]
    stops = [it for it in items if num(it.get("x")) and num(it.get("y"))]
    n = len(stops)
    if n < 2:
        return []
    ar = 1.45 if doc["canvas"]["w"] / doc["canvas"]["h"] > 1.25 else 1.15    # the map panel's width / height
    legs = [max(1.0, 1000 * math.hypot((b["x"] - a["x"]) * ar, b["y"] - a["y"])) ** 0.75 for a, b in zip(stops, stops[1:])]
    t0, dr = min(0.6, ds * 0.15), min(5.5, max(0.8, ds * 0.6))
    at = [t0]
    for w in legs:
        at.append(at[-1] + dr * w / sum(legs))
    act = int(act) if act is not None and 0 <= int(act) < n else n - 1
    return [(t - (0.2 if i == 0 else 0.0), "ding" if i == act else "tick") for i, t in enumerate(at)]


def sfx_track(root: Path, doc: dict, placed: list, total: float, old_tracks: list) -> tuple[dict, list, int]:
    """(media entries, audio tracks, how many sounds): sound effects on their own track (音效), placed anew at every
    build: a soft whoosh into every cut, a sound where a shot reveals something (shot_cues) and the shot's own
    (shot_sfx), at most one in SFX_GAP seconds but ticks SFX_TICK_GAP apart (a shot's own sounds all stay),
    levelled under the voice. `placed`: (shot, start, duration, reveal times, when its texts are said, its line's speech times) on the timeline. The user's own
    audio stays, and so do their changes to a placed sound: its volume (as a share of the level it was given),
    a move (the same nudge from its moment) and a delete (it stays gone)."""
    cfg = doc.get("sfx") or {}
    old = {e["id"]: e for tr in old_tracks for e in tr.get("elements", []) if e.get("auto") == "sfx"}
    keep = [{**tr, "elements": [e for e in tr.get("elements", []) if e.get("auto") != "sfx"]} for tr in old_tracks]
    track = next((tr for tr in keep if tr.get("id") == "sfx"), None)
    lib = sfx_library() if cfg.get("on", True) and total > 0 else {}
    cues = []
    for k, (s, start, dur, reveal, texts_said, h) in enumerate(placed):
        count, timed = {}, (reveal, texts_said)
        mine = [(off, kind, "own-") for off, kind in shot_sfx(s, lambda w: CLIP.when(doc, s, h, dur, w))]
        auto = [] if song_of(doc) else ([(0.0, "whoosh")] if k else []) + shot_cues(doc, s, dur, *timed)
        for off, kind, own in sorted([(off, kind, "") for off, kind in auto] + mine):
            count[own + kind] = count.get(own + kind, 0) + 1
            if kind in lib and 0 <= off < dur:
                cues.append((round(start + off, 4), kind, f"sfx-{s['id']}-{own}{kind}{count[own + kind]}", bool(own)))
    kept = []
    for c in sorted(cues, key=lambda c: (not c[3], SFX_RANK.index(c[1]), c[0])):
        if c[3] or all(abs(c[0] - x[0]) >= (SFX_TICK_GAP if "tick" in (c[1], x[1]) else SFX_GAP) - 1e-6 for x in kept):
            kept.append(c)
    media, shape = {}, {}
    for kind in sorted({c[1] for c in kept}):
        try:
            rel = sfx_copy(root, kind, lib[kind])
            media[f"sfx.{kind}"] = P.describe(root, rel, f"音效·{SFX_NAMES[kind]}")
            shape[kind] = sfx_shape(root / rel, kind == "whoosh")
        except (OSError, ValueError, subprocess.CalledProcessError) as e:
            print(f"note: the sound {lib[kind].name} is left out ({e})")
    said = said_levels(root) if any(shape.values()) else []
    voice_db = said[len(said) // 2] if said else SFX_VOICE
    gone = set((track or {}).get("autoCues") or []) - set(old)     # placed before, deleted in the editor since
    els, ids = [], []
    for t, kind, cid, its_own in sorted(kept):
        if not shape.get(kind):
            continue
        if cid in gone:
            ids.append(cid)
            continue
        lead, level = shape[kind]
        length = float(media[f"sfx.{kind}"]["duration"])
        cut = kind == "whoosh" and not its_own      # the one into the cut (a shot's own whooshes keep their tails)
        if cut:
            lead += WHOOSH_EARLY
        auto = round(min(4.0, 10 ** ((voice_db - SFX_UNDER - SFX_QUIETER.get(kind, 0) - level) / 20)
                         * float(cfg.get("volume", 1.0))), 4)
        vol, nudge, o = auto, 0.0, old.get(cid)
        if o and o.get("mediaId") == f"sfx.{kind}":
            if o.get("autoVolume") and abs(float(o.get("volume", 0)) - float(o["autoVolume"])) > 1e-6:
                vol = round(min(4.0, auto * float(o["volume"]) / float(o["autoVolume"])), 4)
            if o.get("autoStart") is not None and abs(float(o["startTime"]) - float(o["autoStart"])) > 1e-3:
                nudge = float(o["startTime"]) - float(o["autoStart"])
        want = t - lead + nudge
        at, trim = max(0.0, want), max(0.0, -want)
        d = round(min(length - trim, total - at, (t + nudge + WHOOSH_AFTER - at) if cut else length), 4)
        if d < 0.05:
            continue
        ids.append(cid)
        els.append({"id": cid, "type": "audio", "name": f"音效·{SFX_NAMES[kind]}", "mediaId": f"sfx.{kind}", "auto": "sfx",
                    "startTime": round(at, 4), "duration": d, "trimStart": round(trim, 4),
                    "trimEnd": round(max(0.0, length - trim - d), 4), "volume": vol, "autoVolume": auto,
                    "autoStart": round(max(0.0, t - lead), 4),
                    **({"fadeOut": round(min(d, WHOOSH_EARLY + WHOOSH_AFTER), 4)} if cut else {})})
    if track is None and els:
        track = {"id": "sfx", "name": "音效", "type": "audio", "muted": False, "elements": []}
        keep.insert(1 if keep and keep[0].get("id") == "music" else 0, track)
    if track is not None:
        track["elements"] = els + track["elements"]
        track["autoCues"] = ids
        if not track["elements"]:
            keep = [tr for tr in keep if tr is not track]
    used = {e["mediaId"] for e in els}
    return {mid: m for mid, m in media.items() if mid in used}, keep, len(els)


def still_data(root: Path, doc: dict, s: dict, at: float | None, frames_dir: Path) -> tuple[dict, float, Path | None]:
    """What one still of a shot needs: the page data, the moment, and the clip's frames folder (to remove after)."""
    sid = s["id"]
    if song_of(doc) or str(s.get("line", "")).strip() and (line_audio(root) or silent(doc)):
        dur, a = shot_timing(doc, s, line_audio(root))
    else:
        dur, a = float(s.get("duration", 3)), None
    data = shot_data(root, doc, s, dur, speech_times(root, {sid: a}, note=False).get(sid) if a and a.get("file") else None)
    said = max((p["t"] for c in data["shot"].get("cues") or [] for p in c["parts"]), default=-1.0)
    t = at if at is not None else min(dur - 0.05, max(1.5, dur * 0.6, said + 0.5))      # with all its words on screen
    if at is None and s.get("layout") in COMPONENTS:
        data["still"] = True
        t = max(0.0, dur - 1 / doc["canvas"].get("fps", 30)) if s.get("video") else dur
    frames = None
    if s.get("video"):
        frames = frames_dir / f"still-{sid}.frames"
        data["shot"]["frames"] = clip_frames(root, doc, s, dur, frames, at=t)
    return data, t, frames


def still(root: Path, doc: dict, sid: str, at: float | None) -> Path:
    s = next((x for x in doc["shots"] if x["id"] == sid), None)
    if not s:
        sys.exit(f"error: no shot {sid}")
    rdir = root / "render"
    rdir.mkdir(exist_ok=True)
    dfile, out = rdir / f"still-{sid}.json", rdir / f"still-{sid}.jpg"
    frames = None
    try:
        data, t, frames = still_data(root, doc, s, at, rdir)
        dfile.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        r = subprocess.run(["node", str(RENDER), str(LAYOUT), "--data", str(dfile), "--still", f"{t}", "--jpg", str(out),
                            "--width", str(doc["canvas"]["w"]), "--height", str(doc["canvas"]["h"])], capture_output=True, text=True)
    finally:
        if frames:
            shutil.rmtree(frames, ignore_errors=True)
    if r.returncode != 0:
        sys.exit(f"error: {r.stderr.strip()[-400:]}")
    return out


# ---------------------------------------------------------------- QA: the words on screen, measured in the page
# While a shot is drawn (and for the plan's stills) the renderer measures every piece of text on the page as the shot
# settles (its last frame; a plan still at its own moment): where it is, whether the box it sits in cuts it, whether a
# picture or a filled box covers it, whether it runs into another text (render.cjs qaMeasure; reading only, the frames
# stay the same). render/<id>-<pictures key>.qa.json keeps that per drawing; here it is judged against the frame and against
# where the subtitles will go, into render/qa.json: per shot, what is wrong, with the text and where.

QA_FILE = "qa.json"
QA_KINDS = {"cut": "cut off", "frame": "out of the frame", "subtitles": "under the subtitles", "covered": "covered",
            "overlap": "runs into other text"}


def qa_raw(rdir: Path, sid: str, vkey: str) -> Path:
    return rdir / f"{sid}-{vkey}.qa.json"


def qa_subtitle_box(doc: dict, s: dict) -> tuple[float, float, float, float] | None:
    """Where the shot's subtitles will be drawn (x0, y0, x1, y1 in the frame's pixels), None when it has none."""
    if not doc["subtitles"].get("on", True) or s.get("subtitles") is False or s.get("layout") == "lyric" \
            or not str(s.get("line", "")).strip():
        return None
    w, h = doc["canvas"]["w"], doc["canvas"]["h"]
    st = sub_style(doc)
    fs = float(st.get("fontSize") or 60) * h / 1080
    x, y = float(st.get("x", 0.5)) * w, float(st.get("y", 0.8)) * h
    longest = max((text_em(p) for p in chunks(s["line"], int(doc["subtitles"].get("max_chars", 14)), sub_fit(doc))), default=0) \
        if not english(doc) else int(doc["subtitles"].get("max_chars", 14)) * 0.56
    half = min(0.46 * w, max(2.0, longest) * fs / 2 + 0.3 * fs)
    return (x - half, y - 0.72 * fs, x + half, y + 0.72 * fs)


def qa_findings(doc: dict, s: dict, raw: dict) -> list[dict]:
    """What a viewer would notice in the text of one shot, from the page's measurements."""
    w, h = doc["canvas"]["w"], doc["canvas"]["h"]
    sub = qa_subtitle_box(doc, s)
    found: dict = {}
    # what the shot settles into counts (its last moment): text passing over another while it moves in is no fault
    for m in (raw.get("moments") or [])[-1:]:
        for x in m.get("texts") or []:
            if re.search(r"\bcredit\b", x.get("cls", "")):
                continue            # the picture's credit line sits small at the bottom on purpose
            b, text = x["box"], x.get("text", "")

            def add(kind, what):
                found.setdefault((kind, text), {"shot": s["id"], "kind": kind, "text": text, "what": what, "at": m.get("t"),
                                                "where": [round(b[0] / w, 3), round(b[1] / h, 3), round(b[2] / w, 3), round(b[3] / h, 3)]})
            if x.get("cut"):
                c = x["cut"]
                add("cut", f"「{text}」 is cut off at its {'/'.join(c['sides'])} by the box it is in ({c['by']}, {c['px']} px)")
            out = {"left": -b[0], "top": -b[1], "right": b[2] - w, "bottom": b[3] - h}
            # a hair of a letter at the edge as the shot pushes in is not noticed: a fifth of the text's height is
            off = [k for k, v in out.items() if v > max(3.0, 0.2 * (b[3] - b[1]))]
            if off:
                add("frame", f"「{text}」 runs out of the frame at the {'/'.join(off)} ({round(max(out[k] for k in off))} px)")
            if sub:
                iw = min(b[2], sub[2]) - max(b[0], sub[0])
                ih = min(b[3], sub[3]) - max(b[1], sub[1])
                if iw > 0 and ih > max(4.0, 0.25 * min(b[3] - b[1], sub[3] - sub[1])):
                    add("subtitles", f"「{text}」 is where the subtitles go (from {sub[1] / h:.0%} of the height down): they will cover it")
            if x.get("covered"):
                add("covered", f"「{text}」 is covered by {x['covered']['by']} drawn over it")
            for o in x.get("over") or []:
                add("overlap", f"「{text}」 runs into 「{o['text']}」")
    return list(found.values())


def qa_collect(root: Path, doc: dict) -> dict:
    """render/qa.json from the measurements of the shots' current drawings."""
    rdir = root / "render"
    idx = json.loads((rdir / "index.json").read_text(encoding="utf-8")) if (rdir / "index.json").exists() else {}
    shots, unmeasured = {}, []
    for s in doc["shots"]:
        raw = None
        rel = idx.get(s["id"])
        try:
            vkey = json.loads((root / rel).with_suffix(".json").read_text(encoding="utf-8")).get("_pictures") if rel else None
            raw = json.loads(qa_raw(rdir, s["id"], vkey).read_text(encoding="utf-8")) if vkey else None
        except (OSError, ValueError):
            raw = None
        if raw is None:
            unmeasured.append(s["id"])
            continue
        got = qa_findings(doc, s, raw)
        if got:
            shots[s["id"]] = got
    rep = {"checked": len(doc["shots"]) - len(unmeasured), "flagged": list(shots), "shots": shots,
           "unmeasured": unmeasured, "at": time.strftime("%Y-%m-%dT%H:%M:%S")}
    rdir.mkdir(exist_ok=True)
    P.write_json(rdir / QA_FILE, rep)
    return rep


def qa_summary(rep: dict, what: str = "render/qa.json", again: str = "re-render just those (vf make DIR --only {ids})") -> str:
    """A few lines for the agent: the flagged shots, what is wrong with each, what to do."""
    if not rep.get("flagged"):
        tail = f"; {len(rep['unmeasured'])} drawn before the check ({', '.join(rep['unmeasured'][:6])}"
        tail += " …" if len(rep["unmeasured"]) > 6 else ""
        return f"qa: the text of {rep['checked']} shots is clear" + (tail + "; explainer.py qa DIR measures them)"
                                                                      if rep.get("unmeasured") else "")
    lines = [f"qa: {len(rep['flagged'])} of {rep['checked']} shots have text a viewer would notice ({what}):"]
    for sid in rep["flagged"][:12]:
        fs = rep["shots"][sid]
        lines.append(f"  {sid}: " + "; ".join(f["what"] for f in fs[:3]) + (f" (+{len(fs) - 3})" if len(fs) > 3 else ""))
    if len(rep["flagged"]) > 12:
        lines.append(f"  … and {len(rep['flagged']) - 12} more")
    lines.append(f"  fix the words (shorter) or the layout, then {again.format(ids=','.join(rep['flagged'][:12]))}; "
                 "look at a still of each before handing over")
    return "\n".join(lines)


def qa_measure(root: Path, doc: dict, only: set[str] | None = None) -> dict:
    """Measure the text of shots already drawn without drawing them again (their last frame, as a render does), for
    films made before the check; then render/qa.json."""
    rdir = root / "render"
    idx = json.loads((rdir / "index.json").read_text(encoding="utf-8")) if (rdir / "index.json").exists() else {}
    jobs, framed, parts = [], [], {}
    W, H, fps = doc["canvas"]["w"], doc["canvas"]["h"], int(doc["canvas"].get("fps", 30))
    try:
        for s in doc["shots"]:
            if only and s["id"] not in only or not idx.get(s["id"]):
                continue
            try:    # the page data the shot was drawn from, as its finished file notes it
                data = json.loads((root / idx[s["id"]]).with_suffix(".json").read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            vkey = data.pop("_pictures", None)
            if not vkey or not only and qa_raw(rdir, s["id"], vkey).exists():
                continue
            dur = float(data["shot"]["duration"])
            n = max(1, round(dur * fps))
            for k, i in enumerate([n - 1]):          # the last frame, as a render measures it
                t, d = i / fps, data
                if s.get("video"):
                    fr = rdir / f"qa-{s['id']}-{k}.frames"
                    framed.append(fr)
                    try:
                        got = clip_frames(root, doc, s, dur, fr, at=t)
                    except RuntimeError:     # a clip that holds its last frame ends before the shot: any frame
                        got = clip_frames(root, doc, s, dur, fr, at=0)      # places the words the same
                        got["first"] = int(t * fps)
                    d = {**data, "shot": {**data["shot"], "frames": got}}
                part = rdir / f"qa-{s['id']}-{k}.json"
                parts.setdefault((s["id"], vkey), []).append(part)
                jobs.append({"page": str(LAYOUT), "data": d, "t": t, "qa": str(part)})
        if jobs:
            lst = rdir / "qa-list.json"
            lst.write_text(json.dumps(jobs, ensure_ascii=False), encoding="utf-8")
            r = subprocess.run(["node", str(RENDER), "--batch", str(lst), "--width", str(W), "--height", str(H)],
                               capture_output=True, text=True)
            lst.unlink(missing_ok=True)
            if r.returncode != 0:
                sys.exit(f"error: the text was not measured: {r.stderr.strip()[-400:]}")
            for (sid, vkey), fs in parts.items():
                moments = [m for f in fs if f.exists() for m in json.loads(f.read_text(encoding="utf-8"))["moments"]]
                qa_raw(rdir, sid, vkey).write_text(json.dumps({"moments": moments}), encoding="utf-8")
    finally:
        for f in [p for fs in parts.values() for p in fs]:
            f.unlink(missing_ok=True)
        for f in framed:
            shutil.rmtree(f, ignore_errors=True)
    return qa_collect(root, doc)


# ---------------------------------------------------------------- the plan: a storyboard to say yes to

PLAN_DIR = "plan"
SPEAK_CPS = 4.6        # Chinese characters a second the voice reads, about (English: EN_SPEAK_CPS letters)
SPEAK_CPS_OF = {"曼波": 5.05}      # measured: 24 films made with the default voice (at the rate each was made with)
EN_SPEAK_CPS = 14


def est_seconds(doc: dict, s: dict) -> float:
    """How long a shot will last, before the voice is made (the made voice decides it later)."""
    if song_of(doc):
        t0, t1 = song_spans(doc).get(s["id"], (0.0, float(s.get("duration", 3))))
        return max(SONG_MIN, t1 - t0)
    line = spoken(s.get("line", ""))
    if not line.strip():
        return float(s.get("duration", 3))
    if silent(doc):
        return float(s["duration"]) if s.get("duration") else read_time(doc, line)
    if s.get("span"):          # the user's recording: its own seconds
        a, b = s["span"]
        return max(0.5, float(b) - float(a))
    n = len(re.sub(r"\W", "", re.sub(r"\*\*", "", line)))
    rate = float((doc.get("voice") or {}).get("rate") or 1) or 1.0
    cps = EN_SPEAK_CPS if english(doc) else SPEAK_CPS_OF.get((doc.get("voice") or {}).get("speaker"), SPEAK_CPS)
    return n / (cps * rate) + float(s.get("pause_after", doc.get("gap", 0.3)))


SET_ZH = {"plain": "空白", "room": "房间", "shop": "商店", "office": "办公室", "lab": "实验室", "city": "城市",
          "street": "街道", "field": "田野", "sea": "海边", "night": "夜晚", "sunset": "黄昏", "space": "太空", "control": "控制室"}
LAYOUT_ZH = {"cover": "封面", "photo": "整幅图片", "number": "大数字", "quote": "引语", "split": "左右对照", "headline": "标题",
             "rank": "排名", "keyword": "关键词", "qa": "问答", "list": "清单", "timeline": "时间线", "lyric": "歌词",
             "chart": "图表", "compare": "对比", "line": "曲线", "steps": "步骤", "route": "路线图",
             "table": "对比表", "banner": "横幅标题", "map": "数据地图"}

LAYOUT_ZH.update({name: spec["zh"] for name, spec in COMPONENTS.items()})


def shot_brief(s: dict) -> str:
    """What the shot shows, in a few words: the writer's `brief`, else read off the shot."""
    if str(s.get("brief", "")).strip():
        return str(s["brief"]).strip()
    texts = [str(s[k]) for k in ("title", "text", "number", "label", "sub", "caption", "quote", "big")
             if isinstance(s.get(k), (str, int, float)) and str(s.get(k)).strip()]
    texts += [str(t.get("text")) for t in s.get("tags") or [] if isinstance(t, dict) and t.get("text")]
    texts += [str(it.get("text") or it.get("label") or it.get("name")) for it in s.get("items") or []
              if isinstance(it, dict) and (it.get("text") or it.get("label") or it.get("name"))]
    lay = s.get("layout", "photo")
    parts = [f"{SET_ZH.get(s.get('set'), '')}场景" if lay == "scene" else LAYOUT_ZH.get(lay, f"版式 {lay}")]
    if s.get("people"):
        parts.append(f"{len(s['people'])} 个人物")
    if s.get("props"):
        parts.append(f"{len(s['props'])} 个道具图标")
    if s.get("video"):
        parts.append("视频素材")
    elif s.get("image"):
        parts.append("配图")
    if texts:
        parts.append("画面文字 " + "、".join(re.sub(r"\*\*|\|", "", x) for x in texts[:4]))
    return "；".join(parts)


def story_bits(root: Path) -> dict:
    """The logline and the retell from story.md, when there is one."""
    f = root / "story.md"
    if not f.is_file():
        return {}
    out = {}
    for line in f.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\s*\*\*(一句话|一句转述|问题)\*\*\s*[:：]\s*(.+)", line)
        if m:
            out[m.group(1)] = m.group(2).strip()
    return out


def mmss(t: float) -> str:
    r = int(round(t))      # rounded once: 59.6 s is 1:00, not 0:00
    return f"{r // 60}:{r % 60:02d}" if t < 3600 else f"{t / 60:.0f} 分钟"


def _plan_sound(doc: dict) -> str:
    v = doc.get("voice") or {}
    if song_of(doc):
        return "用户的歌，歌词随唱出现"
    if v.get("mode") == "recording":
        return "用户自己的录音"
    if v.get("off") is True:
        music = (doc.get("music") or {}).get("credit") or "音乐"
        return f"没有配音，字幕讲故事；配乐 {music.split(' — ')[0]}"
    return f"本地配音（{v.get('speaker') or v.get('voice') or '默认音色'}）加字幕"


OPENING_AT = (0.0, 0.5, 1.0, 1.5, 2.0, 3.0)    # seconds of the film shown in plan/opening.jpg


def _opening_html(doc: dict, frames: list[dict]) -> str:
    """plan/opening.jpg: the film's first three seconds, a frame every half second, each with its time and shot."""
    w, h = doc["canvas"]["w"], doc["canvas"]["h"]
    cols = len(frames) if w < h else 3
    cells = "\n".join(f'<figure><img src="{f["img"]}" style="aspect-ratio:{w}/{h}"><figcaption>{f["t"]:.1f} s · 镜 {f["n"]:02d}'
                       '</figcaption></figure>' for f in frames)
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
body {{ margin:0; padding:28px 32px; width:1680px; box-sizing:border-box; background:#16171b; color:#e8e8ea;
  font-family:"Noto Sans CJK SC","Noto Sans SC","Source Han Sans SC","PingFang SC","Microsoft YaHei",sans-serif; }}
h1 {{ font-size:26px; margin:0 0 18px; font-weight:600; }}
.g {{ display:grid; grid-template-columns:repeat({cols}, 1fr); gap:14px; }}
figure {{ margin:0; }} img {{ width:100%; display:block; border-radius:6px; }}
figcaption {{ font-size:20px; margin-top:6px; color:#b9bac2; }}
</style></head><body><h1>开头 3 秒（每 0.5 秒一帧，像刷到时那样）</h1><div class="g">{cells}</div></body></html>"""


def _sheet_html(doc: dict, title: str, head: list[str], cells: list[dict], page: int, pages: int) -> str:
    """One page of the storyboard: a header and a grid of shots, each with its time, line and what it shows."""
    w, h = doc["canvas"]["w"], doc["canvas"]["h"]
    cols = 4 if w >= h else 6
    esc = lambda x: (str(x).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))  # noqa: E731
    items = "\n".join(
        f'<figure><img src="{esc(c["img"])}" style="aspect-ratio:{w}/{h}"><figcaption>'
        f'<b>{c["n"]:02d}</b><span class="t">{c["t"]}</span><p class="l">{esc(c["line"]) or "（无台词）"}</p>'
        f'<p class="b">{esc(c["brief"])}</p></figcaption></figure>' for c in cells)
    heads = "".join(f"<p>{esc(x)}</p>" for x in head) if page == 1 else ""
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
body {{ margin:0; padding:36px 40px 44px; width:1680px; box-sizing:border-box; background:#f4f2ee; color:#22242c;
  font-family:"Noto Sans CJK SC","Noto Sans SC","Source Han Sans SC","PingFang SC","Microsoft YaHei",sans-serif; }}
header {{ display:flex; align-items:baseline; gap:18px; border-bottom:2px solid #22242c; padding-bottom:12px; margin-bottom:6px; }}
h1 {{ font-size:34px; margin:0; font-weight:800; }}
header span {{ color:#6b6d76; font-size:18px; }}
.head p {{ margin:6px 0; font-size:19px; line-height:1.5; max-width:1500px; }}
.grid {{ display:grid; grid-template-columns:repeat({cols},1fr); gap:22px 18px; margin-top:20px; }}
figure {{ margin:0; }}
img {{ width:100%; display:block; border-radius:8px; object-fit:cover; box-shadow:0 1px 0 rgba(0,0,0,.12), 0 0 0 1px rgba(0,0,0,.08); }}
figcaption {{ margin-top:8px; font-size:16px; line-height:1.45; }}
figcaption b {{ font-size:17px; margin-right:8px; }}
.t {{ color:#6b6d76; font-variant-numeric:tabular-nums; }}
.l {{ margin:3px 0 0; font-weight:600; }}
.b {{ margin:3px 0 0; color:#5d606b; font-size:14.5px; }}
</style></head><body>
<header><h1>{esc(title)}</h1><span>创作规划 · 分镜预览{f" · 第 {page}/{pages} 页" if pages > 1 else ""}</span></header>
<div class="head">{heads}</div>
<div class="grid">{items}</div>
</body></html>"""


def plan(root: Path, doc: dict, draft: bool = False) -> dict:
    """The storyboard to show before making: one still per shot (plan/sNN.jpg), the sheets (plan/storyboard-N.jpg),
    the first three seconds (plan/opening.jpg), plan.md, and a decision card (kind "film-plan") in the editor's chat.
    `vf make` waits for its yes. `draft`: everything but the card (for the fresh viewer's review first)."""
    import card as CARD
    need = [k for k, _, _ in picture_slots(doc)]
    if need:
        sys.exit(f"error: pick pictures first ({', '.join(need[:8])}{' …' if len(need) > 8 else ''}): "
                 "vf pictures DIR, then vf pick DIR s01=2 …")
    pdir = root / PLAN_DIR
    if pdir.exists():
        for f in list(pdir.glob("*.jpg")) + list(pdir.glob("*.html")) + list(pdir.glob("*.json")) + list(pdir.glob("*.md")):
            f.unlink()
    pdir.mkdir(exist_ok=True)
    w, h = doc["canvas"]["w"], doc["canvas"]["h"]
    jobs, framed, cells, t = [], [], [], 0.0
    try:
        for n, s in enumerate(doc["shots"], 1):
            data, at, frames = still_data(root, doc, s, None, pdir)
            if frames:
                framed.append(frames)
            img = pdir / f"{s['id']}.jpg"
            jobs.append({"page": str(LAYOUT), "data": data, "t": at, "jpg": str(img), "qa": str(pdir / f"{s['id']}.qa.json")})
            d = est_seconds(doc, s)
            cells.append({"n": n, "id": s["id"], "img": img.as_uri(), "t": mmss(t), "seconds": round(d, 1),
                          "line": re.sub(r"\*\*|\|", "", spoken(s.get("line", ""))).strip(), "brief": shot_brief(s)})
            t += d
        opening = []        # the first three seconds as they play, for the fresh viewer (references/viewer-review.md)
        for T in OPENING_AT:
            start = 0.0
            for s, c in zip(doc["shots"], cells):
                if T < start + c["seconds"] or c is cells[-1]:
                    break
                start += c["seconds"]
            else:
                continue
            local = max(0.0, T - start) + open_lead(doc, s)
            data, at, frames = still_data(root, doc, s, local, pdir)
            if frames:
                framed.append(frames)
            img = pdir / f"open-{len(opening)}.jpg"
            jobs.append({"page": str(LAYOUT), "data": data, "t": at, "jpg": str(img)})
            opening.append({"img": img.as_uri(), "t": T, "n": c["n"]})
        if opening:
            html_f = pdir / "opening.html"
            html_f.write_text(_opening_html(doc, opening), encoding="utf-8")
            jobs.append({"page": str(html_f), "jpg": str(pdir / "opening.jpg"), "width": 1680, "height": 900, "full": True})
        bits = story_bits(root)
        req = doc.get("request")
        title = doc.get("title") or (req if isinstance(req, str) else (req or {}).get("topic")) or root.name
        head = [f"{k}：{bits[k]}" for k in ("一句话", "一句转述") if bits.get(k)]
        head.append(f"片长约 {mmss(t)}，{len(cells)} 个镜头，{w}×{h}；{_plan_sound(doc)}。")
        per = (4 if w >= h else 6) * 5
        pages = [cells[i:i + per] for i in range(0, len(cells), per)] or [[]]
        sheets = []
        for k, chunk in enumerate(pages, 1):
            html_f = pdir / f"storyboard-{k}.html"
            html_f.write_text(_sheet_html(doc, title, head, chunk, k, len(pages)), encoding="utf-8")
            sheets.append(pdir / f"storyboard-{k}.jpg")
            jobs.append({"page": str(html_f), "jpg": str(sheets[-1]), "width": 1680, "height": 900, "full": True})
        lst = pdir / "stills.json"
        # the stills first, then the pages made of them (sheets, the opening): a batch draws two at a time, so a page
        # in the same batch could be shot before the last still it shows was written (a broken picture)
        for part in ([j for j in jobs if not j.get("full")], [j for j in jobs if j.get("full")]):
            if not part:
                continue
            lst.write_text(json.dumps(part, ensure_ascii=False), encoding="utf-8")
            for attempt in (1, 2):      # a busy machine can make the browser time out once
                r = subprocess.run(["node", str(RENDER), "--batch", str(lst), "--width", str(w), "--height", str(h)],
                                   capture_output=True, text=True)
                if r.returncode == 0:
                    break
            if r.returncode != 0:
                sys.exit(f"error: the stills were not drawn: {r.stderr.strip().removeprefix('error: ')[-400:]}")
    finally:
        for f in framed:
            shutil.rmtree(f, ignore_errors=True)
    for f in list(pdir.glob("*.html")) + list(pdir.glob("open-*.jpg")) + [pdir / "stills.json"]:
        f.unlink(missing_ok=True)
    qa = {"checked": 0, "flagged": [], "shots": {}, "unmeasured": [], "at": time.strftime("%Y-%m-%dT%H:%M:%S")}
    for s in doc["shots"]:      # the text of each still, as a render measures it (QA)
        f = pdir / f"{s['id']}.qa.json"
        try:
            got = qa_findings(doc, s, json.loads(f.read_text(encoding="utf-8")))
            qa["checked"] += 1
        except (OSError, ValueError):
            qa["unmeasured"].append(s["id"])
            continue
        finally:
            f.unlink(missing_ok=True)
        if got:
            qa["flagged"].append(s["id"])
            qa["shots"][s["id"]] = got
    P.write_json(pdir / QA_FILE, qa)
    md = [f"# {title} · 创作规划", ""] + [f"- {x}" for x in head] + ["", "| 镜 | 时间 | 台词 | 画面 |", "|---|---|---|---|"]
    md += [f"| {c['n']:02d} | {c['t']} | {c['line'].replace('|', '/') or '（无台词）'} | {c['brief'].replace('|', '/')} |" for c in cells]
    (pdir / "plan.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    editable = (doc.get("voice") or {}).get("mode") != "recording" and not song_of(doc)   # their words stay theirs
    card = {"kind": "film-plan", "planHash": plan_hash(doc), "title": "创作规划", "intro": "开始制作前，先看一眼故事和每个镜头。满意就点「开始制作」。"
            + ("每个镜头都可以直接改台词、删掉、和下一镜合并，或者给画面留一句话（比如：换一张图，要夜景），改完点「按修改重出规划」；" if editable else "")
            + "别的要改，点「要改」写下来（比如：结局再反转一次）。",
            "sections": ([{"id": "story", "type": "text", "title": "故事", "text": "\n".join(head[:-1])}] if len(head) > 1 else [])
            + [{"id": "facts", "type": "facts", "title": "这条片子",
                "items": [{"label": "题目", "value": title},
                          {"label": "片长", "value": f"约 {mmss(t)}，{len(cells)} 个镜头"},
                          {"label": "画面", "value": f"{w}×{h}"},
                          {"label": "声音", "value": _plan_sound(doc)},
                          {"label": "制作", "value": "本机渲染，不花钱；确认后开始，需要几分钟到十几分钟"}]},
               {"id": "board", "type": "storyboard", "title": "分镜预览", "edit": editable,
                "items": [{"id": c["id"], "image": str(Path(PLAN_DIR) / f"{c['id']}.jpg"),
                           "label": f"{c['n']:02d} · {c['t']}", "text": c["line"], "brief": c["brief"]} for c in cells]}],
            "actions": [{"id": "confirm", "label": "开始制作", "primary": True}]
            + ([{"id": "replan", "label": "按修改重出规划", "edits": True}] if editable else [])
            + [{"id": "change", "label": "要改", "note": True}]}
    made = {"id": None}
    if not draft:
        try:
            made = CARD.new(root, card)
        except CARD.CardError as e:
            sys.exit(f"error: {e}")
    return {"card": made["id"], "sheets": [str(x) for x in sheets], "plan": str(pdir / "plan.md"),
            "opening": str(pdir / "opening.jpg") if (pdir / "opening.jpg").is_file() else None,
            "shots": len(cells), "seconds": round(t, 1), "qa": qa}


def plan_hash(doc: dict) -> str:
    """What the user says yes to: the shots and their lines, in order (a changed line needs a new yes)."""
    rows = [[s.get("id"), re.sub(r"\s+", "", spoken(s.get("line", "")))] for s in doc.get("shots", [])]
    return hashlib.sha1(json.dumps(rows, ensure_ascii=False).encode("utf-8")).hexdigest()[:12]


def plan_state(root: Path, doc: dict | None = None) -> str:
    """The newest plan card's state: none, open, confirmed, changes; with the doc, also stale (confirmed, but the
    shots or lines changed since: an old yes does not start a new film)."""
    import card as CARD
    cards = [c for c in CARD.all_cards(root) if c.get("kind") == "film-plan" and c.get("status") != "superseded"]
    if not cards:
        return "none"
    st = cards[-1]["status"]
    if st == "confirmed" and doc is not None and cards[-1].get("planHash") not in (None, plan_hash(doc)):
        return "stale"
    return st


# ---------------------------------------------------------------- the user's edits on the plan card
# On the plan card the user can change a shot's line, delete a shot, merge it with the next and leave a note for its
# picture. They come back in the decision ("edits"); apply-plan writes the lines, deletions and merges into
# explainer.json (a merge joins the lines and keeps the first shot's picture and layout) and leaves each picture note
# on its shot as `picture_note` for the agent; the next `vf plan` makes a new card. A start with edits on the card
# does not start the old plan (card.py holds it as a change).

def pending_edits(root: Path) -> dict | None:
    """The newest plan card when the user's edits on it are not in explainer.json yet."""
    import card as CARD
    cards = [c for c in CARD.all_cards(root) if c.get("kind") == "film-plan" and c.get("status") != "superseded"]
    c = cards[-1] if cards else None
    return c if c and (c.get("decision") or {}).get("edits") and not c.get("applied") else None


def join_lines(a: str, b: str, en: bool = False) -> str:
    a, b = str(a or "").rstrip(), str(b or "").strip()
    if not a or not b:
        return a or b
    if en:
        return f"{a} {b}"
    return a + b if a[-1] in "，。！？；：、…,.!?;:—”’」』）)" else f"{a}，{b}"


def apply_plan(root: Path, doc: dict, cid: str | None = None, force: bool = False) -> None:
    import card as CARD
    cards = [c for c in CARD.all_cards(root) if c.get("kind") == "film-plan"]
    card = next((c for c in cards if c["id"] == cid), None) if cid else next((c for c in reversed(cards) if c.get("decision")), None)
    if not card:
        sys.exit(f"error: no plan card {cid}" if cid else "error: no plan card the user has answered")
    d = card.get("decision") or {}
    edits = d.get("edits") or []
    if not d:
        sys.exit(f"error: card {card['id']} still waits for the user")
    if not edits:
        sys.exit(f"error: card {card['id']} has no edits on its shots" + (f" (the user's note: {d['note']})" if d.get("note") else ""))
    if card.get("applied") and not force:
        sys.exit(f"error: the edits of card {card['id']} are in explainer.json already ({card['applied'].get('at')}); "
                 "run vf plan DIR for a new card")
    if card.get("planHash") and card["planHash"] != plan_hash(doc) and not force:
        sys.exit(f"error: the shots or lines changed after card {card['id']} was made; its edits may no longer fit. Look at "
                 f"them (card.py show DIR {card['id']}) and make them by hand, or --force")
    shots, en = doc["shots"], english(doc)
    ids = [s["id"] for s in shots]
    if missing := [e["id"] for e in edits if e["id"] not in ids]:
        sys.exit(f"error: no shot {', '.join(missing)} in explainer.json any more")
    E = {e["id"]: e for e in edits}
    done = []
    for s in shots:                        # the lines first, so a merge joins the new words
        e = E.get(s["id"]) or {}
        if "line" in e and not e.get("drop"):
            s["line"] = e["line"]
            if isinstance(s.get("show"), dict):
                said = re.sub(r"\*\*", "", spoken(s["line"]))
                s["show"] = {k: v for k, v in s["show"].items() if k in said}
                if not s["show"]:
                    s.pop("show")
            done.append(f"{s['id']}: line → {e['line']}")
    out, into, i = [], {}, 0
    while i < len(shots):
        s = shots[i]
        if (E.get(s["id"]) or {}).get("drop"):
            done.append(f"{s['id']}: deleted")
            i += 1
            continue
        j = i
        while (E.get(shots[j]["id"]) or {}).get("merge") and j + 1 < len(shots) and not (E.get(shots[j + 1]["id"]) or {}).get("drop"):
            nxt = shots[j + 1]
            s["line"] = join_lines(s.get("line", ""), nxt.get("line", ""), en)
            if s.get("duration") and nxt.get("duration"):
                s["duration"] = round(float(s["duration"]) + float(nxt["duration"]), 2)
            if "pause_after" in nxt:
                s["pause_after"] = nxt["pause_after"]
            else:
                s.pop("pause_after", None)
            if isinstance(nxt.get("show"), dict):
                s["show"] = {**(s.get("show") or {}), **nxt["show"]}
            into[nxt["id"]] = s["id"]
            done.append(f"{s['id']}+{nxt['id']}: merged into {s['id']} (its picture and layout)")
            j += 1
        out.append(s)
        i = j + 1
    notes = []
    for e in edits:
        if e.get("picture") and not e.get("drop"):
            s = next(x for x in out if x["id"] == into.get(e["id"], e["id"]))
            s["picture_note"] = join_lines(s.get("picture_note", ""), e["picture"], en) if s.get("picture_note") else e["picture"]
            s.pop("review", None)
            notes.append(f"{s['id']}: {e['picture']}")
    if not out:
        sys.exit("error: the edits delete every shot; nothing written")
    before = len(shots)
    doc["shots"] = out
    refresh_credits(doc)
    save(root, doc)
    card["applied"] = {"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "shots": [before, len(out)], "hash": plan_hash(doc)}
    CARD.save(root, card)
    print(f"card {card['id']}: {len(done)} changes written into explainer.json ({before} → {len(out)} shots)")
    for x in done:
        print(f"  {x}")
    if notes:
        print("picture notes (on the shots as picture_note): find what the user asked for, by searching again "
              "(set `search`, vf pictures DIR --only …, vf pick, vf review) or by changing what the shot draws, then "
              "delete its picture_note:")
        for x in notes:
            print(f"  {x}")
    print("next: give the changed and merged shots a fitting `brief` (and title or layout if the words changed), "
          "explainer.py check DIR, then vf plan DIR for a new card; make nothing before the user's yes on it")


def plan_problems(root: Path, doc: dict) -> list[str]:
    """What stops a plan card besides check(): the user's unapplied edits, the skill's own checks, picked pictures
    without a verdict, picture notes not dealt with."""
    probs = []
    if c := pending_edits(root):
        probs.append(f"the user's edits on plan card {c['id']} are not in explainer.json yet: vf apply-plan DIR {c['id']}")
    probs += skill_problems(root, doc)
    if left := unreviewed(doc):
        probs.append(f"{len(left)} picked pictures have no verdict ({', '.join(left[:10])}{' …' if len(left) > 10 else ''}): "
                     f"look at each in its shot (explainer.py still DIR sNN), then vf review DIR KEY=VERDICT … ({REVIEW_HOW})")
    notes = [f"{s['id']} ({s['picture_note']})" for s in doc.get("shots") or [] if str(s.get("picture_note", "")).strip()]
    if notes:
        probs.append("the user asked for other pictures on the plan: " + "; ".join(notes[:8])
                     + ": pick one that fits (vf pick clears the note) or change what the shot draws and delete its picture_note")
    return probs


# ---------------------------------------------------------------- subtitles and project.json

# Places that are almost always between words: before these, or after those. A short list on purpose:
# most single characters (会, 要, 都, 才 …) also sit inside common words (会议, 重要, 首都, 人才).
CUT_BEFORE = set("把被但而却并")
CUT_AFTER = set("了着")          # not 的: it binds to the noun after it (今天保存下来的壁画 / 有…)
SOFT_AFTER = set("的")           # between two equally good cuts, the one after 的: …米长的 / 千里江山图
# two- and three-character words that end a phrase (cut after) or start one (cut before)
CUT_AFTER2 = {"年前", "年后", "以前", "以后", "之前", "之后", "以来", "时候", "之间", "左右", "为止", "当中"}
CUT_AFTER3 = {"历史上", "世界上", "事实上", "实际上", "基本上", "一辈子"}
CUT_BEFORE2 = {"就是", "但是", "可是", "而且", "所以", "因为", "如果", "于是", "只是", "还是", "正是", "直到", "甚至"}
NO_START = set("的了着过们地得吧呢吗啊之")   # a subtitle line never starts with these
NO_END = set("最很太更越不没从在向往给对比跟与其这那每各该此")  # nor ends with these: they bind to what follows (最 / 高)
NUMERAL = set("0123456789零一二三四五六七八九十百千万亿两几半")
OPENERS = set("“‘《（「『〈【([{")    # a line never ends with an opening quote or bracket…
CLOSERS = set("”’》）」』〉】)]}")    # …nor starts with a closing one: 称为 / “天下第三行书”
BREAK = re.compile(r"[|｜]")  # a break the writer allows in a line: not spoken, not shown


def text_em(s: str) -> float:
    """How wide a line is, in font sizes: a Chinese character or full-width mark is one, a Latin
    letter, digit or space a bit over half."""
    return sum(1.0 if ord(c) > 0x2E7F else 0.56 for c in s)


def sub_fit(doc: dict) -> float:
    """How many font sizes of subtitle fit across 90% of the frame: export draws a line at its
    size and never shrinks it, so a longer line runs off both edges."""
    w, h = doc["canvas"]["w"], doc["canvas"]["h"]
    px = float(sub_style(doc)["fontSize"]) * h / 1080
    return 0.9 * w / max(1.0, px)


def cut_long(core: str, n: int, fit: float | None = None) -> list[str]:
    """`core` (no punctuation) in about equal pieces of at most n, each cut moved to the nearest
    word gap when there is one in reach; else the nearest cut that does not split a number from
    what it counts (二十 / 只, 一 / 船) or start a line with a particle (… / 的); else the equal cut.
    A line a little over n stays whole when there is no word gap to cut at, if it still fits (fit)."""
    k = -(-len(core) // n)
    good_at = lambda i: (core[i] in CUT_BEFORE or core[i - 1] in CUT_AFTER
                         or core[max(0, i - 2):i] in CUT_AFTER2 or core[max(0, i - 3):i] in CUT_AFTER3
                         or core[i:i + 2] in CUT_BEFORE2 or core[i] in OPENERS or core[i - 1] in CLOSERS)
    bad_at = lambda i: (core[i] in NO_START or core[i - 1] in NUMERAL or core[i - 1] in NO_END
                        or core[i - 1] in OPENERS or core[i] in CLOSERS)
    if (len(core) <= n + 3 and (fit is None or text_em(core) <= fit)
            and not any(good_at(i) and not bad_at(i) for i in range(len(core) - n, n + 1))):
        return [core]   # a little long reads better than 能装 / 下一千多个地球
    out, start = [], 0
    for j in range(1, k):
        target = round(len(core) * j / k)
        lo, hi = max(start + 1, len(core) - n * (k - j)), min(start + n, len(core) - 1)
        cands = range(lo, hi + 1)
        good = [i for i in cands if good_at(i) and not bad_at(i)]
        fair = [i for i in cands if not bad_at(i)]
        # a cut after 的 one step further from the middle still wins: 电装公司的 / 工程师, not 的工 / 程师
        i = min(good or fair or cands, key=lambda i: (abs(i - target) - (core[i - 1] in SOFT_AFTER),
                                                      core[i - 1] not in SOFT_AFTER, i))
        out.append(core[start:i])
        start = i
    return out + [core[start:]]


def spoken(line: str) -> str:
    """A line as the voice reads it: the writer's subtitle breaks (|) taken out."""
    return BREAK.sub("", str(line))


def chunks(text: str, n: int, fit: float | None = None) -> list[str]:
    """Subtitle pieces of at most n characters, cut at punctuation where possible; with `fit`
    (sub_fit), never more than fits across the frame."""
    if fit:
        n = max(2, min(n, int(fit)))
    text = re.sub(r"\*\*", "", text).strip()
    pieces = [p for p in re.split(r"(?<=[，。！？；：、,.!?;:…])|[|｜]", text) if p and p.strip()]
    out = []
    tail = r"[，。、；：,.;:]+$"
    for p in pieces:
        p = p.strip()
        core = re.sub(tail, "", p)
        if len(core) > n:  # too long: about equal pieces (not n + a stub), cut between words where we can tell
            parts = cut_long(core, n, fit)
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
    # a stub of one or two characters (诗、词、文章 / 书法 / 绘画…) reads badly alone: join it to a
    # neighbour when that is still a little line (at most n + 3 characters, and fits across the frame)
    bare = lambda c: re.sub(r"[，。、；：,.;:]+$", "", c)
    k = 0
    while len(out) > 1 and k < len(out):
        words = len(re.sub(r"\W", "", out[k]))
        # only a fragment: punctuation alone (… / …), or a word or two ending a list item (书法、) or
        # cut from a longer run; a short clause the writer closed with a comma (等等，) stays its own beat
        if words == 0 or (words <= 2 and not re.search(r"[，,；;：:。！？!?]$", out[k])):
            cands = []
            if k > 0 and not re.search(r"[。！？!?]$", out[k - 1]):
                cands.append((len(bare(out[k - 1] + out[k])), k - 1))
            if k + 1 < len(out) and not re.search(r"[。！？!?]$", out[k]):
                cands.append((len(bare(out[k] + out[k + 1])), k + 1))
            cands = [(m, j) for m, j in cands if m <= n + 3 and (fit is None or text_em(
                bare(out[j] + out[k] if j < k else out[k] + out[j])) <= fit)]
            if cands:
                _, j = min(cands)
                out[j] = out[j] + out[k] if j < k else out[k] + out[j]
                del out[k]
                continue
        k += 1
    return [bare(c) for c in out if bare(c)]


# English subtitles are cut between words, never inside one: at punctuation first, then into about equal lines whose
# cuts avoid leaving these at a line's end (they bind to the word after them: of / the water) …
EN_NO_END = set("a an the of to in on at by for from with into onto about over under than as and or but nor if "
                "my your his her its our their this these those every each no not very more most much many some any "
                "who whose which where is are was were be been has have had can could will would just only".split())
# … and prefer them at a line's start (a new clause: …three hearts / because its blood is blue)
EN_CUT_BEFORE = set("and but or so because which who that when while where if though although until since unless "
                    "than whose instead then".split())
EN_PIECES = re.compile(r"(?<=[,.!?;:…])\s+|(?<=—)\s*|\s*[|｜]\s*")   # where a line may break: after punctuation and a
# space (3.9 and 1,300 stay whole), after a dash, at the writer's |


def latin_em(s: str) -> float:
    """How wide a line of English is, in font sizes, closer than text_em (measured on the subtitle font, Noto Sans CJK
    SC Bold: about 0.49 a character on average, a space 0.23)."""
    return sum(1.0 if ord(c) > 0x2E7F else 0.23 if c == " " else 0.36 if c in "iljtfr.,:;'’!|()" else 0.9 if c in "mwMW"
               else 0.68 if c.isupper() else 0.59 for c in s)


def chunks_en(text: str, n: int, fit: float | None = None) -> list[str]:
    """English subtitle pieces of at most about n characters (spaces counted), cut at punctuation where possible,
    else between words into lines of about equal length (a number stays with the word after it: 500 million, 3 hearts);
    with `fit` (sub_fit), never wider than fits across the frame, but never inside a word."""
    text = re.sub(r"\*\*", "", text).strip()
    fits = lambda s: fit is None or latin_em(s) <= fit
    final = re.compile(r"[.!?…]['’\"”)]*$")             # a sentence ends here: the next one starts its own line

    def split(words: list[str]) -> list[str]:
        """words in k lines of about equal length (k as few as fit), each cut at the best word gap."""
        whole = " ".join(words)
        best = None
        for k in range(max(2, -(-len(whole) // n)), len(words) + 1):
            target = len(whole) / k
            # cost[j][i]: the best way to put words[:i] in j lines
            cost = [[(math.inf, [])] * (len(words) + 1) for _ in range(k + 1)]
            cost[0][0] = (0.0, [])
            for j in range(1, k + 1):
                for i in range(j, len(words) + 1):
                    for a in range(j - 1, i):
                        if cost[j - 1][a][0] == math.inf:
                            continue
                        ln = " ".join(words[a:i])
                        if i - a > 1 and not fits(ln):
                            continue
                        c = (len(ln) - target) ** 2 / max(4.0, target) + max(0, len(ln) - n) * 4
                        if i < len(words):           # what this cut leaves at the end of the line and the start of the next
                            last, nxt = words[i - 1].lower().strip("“\"'("), words[i].lower().strip("“\"'(")
                            c += 6 * (last in EN_NO_END) + 8 * bool(re.fullmatch(r"[\d.,]+%?", last) and not
                                                                     re.fullmatch(r"[\d.,]+%?", nxt)) - 3 * (nxt in EN_CUT_BEFORE)
                        got = cost[j - 1][a][0] + c
                        if got < cost[j][i][0]:
                            cost[j][i] = (got, cost[j - 1][a][1] + [" ".join(words[a:i])])
            c, lines = cost[k][len(words)]
            if c < math.inf:
                best = lines
                break
        return best or words

    out: list[str] = []
    for p in [x.strip() for x in EN_PIECES.split(text) if x and x.strip()]:
        lines = [p] if len(p) <= n + 2 and fits(p) or " " not in p else split(p.split())
        for q in lines:
            if out and len(out[-1]) + 1 + len(q) <= n and fits(out[-1] + " " + q) and not final.search(out[-1]):
                out[-1] += " " + q
            else:
                out.append(q)
    # a word alone (143,000 kilometers / across, / big enough…) reads badly: join it to a neighbour when that is still
    # a little line; one closed by a comma, to the line before it (its clause)
    bare = lambda c: re.sub(r"[,.;:—]+$", "", c).strip()
    k = 0
    while len(out) > 1 and k < len(out):
        if len(out[k].split()) == 1:
            cands = []
            if k > 0 and not final.search(out[k - 1]):
                cands.append((len(out[k - 1]) + 1 + len(out[k]), k - 1))
            if k + 1 < len(out) and not final.search(out[k]) and not re.search(r"[,;:—]$", out[k]):
                cands.append((len(out[k]) + 1 + len(out[k + 1]), k + 1))
            cands = [(m, j) for m, j in cands if m <= n + 6 and fits(out[j] + " " + out[k] if j < k else out[k] + " " + out[j])]
            if cands:
                _, j = min(cands)
                out[j] = out[j] + " " + out[k] if j < k else out[k] + " " + out[j]
                del out[k]
                continue
        k += 1
    return [bare(c) for c in out if bare(c)]


def times_file(f: Path) -> tuple[Path, Path]:
    """(where a line's speech times are kept, the audio they are heard from): the line as the timeline plays it, but
    before the one gain that levels the whole voice (voice.py gained: <audio>-g+3.wav), so that its shot can be
    drawn on them before that gain is known; a gain moves no word."""
    m = re.fullmatch(r"(.+)-g[+-]\d+", f.stem)
    src = f.with_name(m.group(1) + f.suffix) if m else f
    src = src if src.exists() else f
    return src.with_name(src.stem + ".times.json"), src


def heard_of(root: Path, a: dict | None) -> dict | None:
    """A line's speech times as speech_times left them (None: not timed)."""
    tj = times_file(root / a["file"])[0] if a and a.get("file") else None
    try:
        return json.loads(tj.read_text(encoding="utf-8")) if tj and tj.exists() else None
    except (OSError, ValueError):
        return None


UNTIMED = ("note: words and figures come on screen by the layout's own clock, maybe before the voice says them, and subtitles "
           "are timed by their share of each line: ")
_noted: set[str] = set()


def note_once(text: str) -> None:
    if text not in _noted:
        _noted.add(text)
        print(text, flush=True)


def speech_times(root: Path, audio: dict, note: bool = True) -> dict:
    """Per line: when the voice says each token (runners/speech_times.py in the study environment), cached
    next to the line's audio as <audio>.times.json (times_file). {} for the lines it cannot time: their subtitles
    are then timed by their share of the characters, the words on screen keep the layout's own clock, and a layout's
    items are spread over the shot. `note`: say so, once a run."""
    have, want = {}, []
    for lid, a in audio.items():
        tj, f = times_file(root / a["file"])
        if tj.exists():
            have[lid] = tj
        elif f.exists():
            want.append((lid, {"wav": str(f), "out": str(tj)}))
    if want:
        py = K.study_python()
        if not py:
            if note:
                note_once(UNTIMED + "the study environment, which hears when each word is said, is not installed "
                          "(python3 scripts/vf.py setup --install --study, then make the film again)")
        else:
            rf = root / "voice" / "times-request.json"
            rf.write_text(json.dumps({"items": [w for _, w in want]}, ensure_ascii=False), encoding="utf-8")
            r = subprocess.run([str(py), str(SPEECH_TIMES), str(rf)], capture_output=True, text=True)
            rf.unlink(missing_ok=True)
            if r.returncode != 0:
                note_once(UNTIMED + f"the voice could not be timed ({(r.stderr.strip().splitlines() or ['?'])[-1][:200]})")
            have.update({lid: Path(w["out"]) for lid, w in want if Path(w["out"]).exists()})
    out = {}
    for lid, tj in have.items():
        try:
            out[lid] = json.loads(tj.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass
    return out


def char_times(line: str, heard: dict | None, dur: float) -> list[float] | None:
    """When each character of the line (no punctuation) is said: the heard tokens lined up with the script
    (difflib). A character heard as another in its place (a homophone) takes that one's time; one with no
    counterpart (1000 heard as 一千) a time between its neighbours'. None when too little of the line was
    heard as written to trust."""
    core = re.sub(r"\W", "", spoken(line)).lower()
    if not heard or not core:
        return None
    hc, ht = [], []
    for tok, t in heard.get("tokens") or []:
        for ch in re.sub(r"\W", "", str(tok).replace("▁", "")).lower():   # a word piece: its letters share its time
            hc.append(ch)
            ht.append(float(t))
    known, same = {}, 0
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, core, "".join(hc), autojunk=False).get_opcodes():
        if op == "equal" or (op == "replace" and i2 - i1 == j2 - j1):   # 祭侄 heard as 计值: same place, same time
            for k in range(i2 - i1):
                known[i1 + k] = ht[j1 + k]
            same += (i2 - i1) if op == "equal" else 0
    if same < max(2, 0.6 * len(core)):
        return None
    pts = [(-1, 0.0)] + sorted(known.items()) + [(len(core), dur)]
    times, last = [], 0.0
    for (i0, t0), (i1, t1) in zip(pts, pts[1:]):
        for i in range(max(i0, 0), i1):
            t = known[i] if i in known else t0 + (t1 - t0) * (i - i0) / (i1 - i0)
            last = max(last, min(t, dur))
            times.append(last)
    return times if len(times) == len(core) else None


def shown(doc: dict, s: dict, parts: list[str]) -> list[str]:
    """The subtitle pieces as shown: the numbers the voice says in words as the digits a reader expects (cn_digits:
    二〇〇〇年 → 2000年, 百分之五十点七 → 50.7%; `subtitles.digits` false: as said), and the shot's own `show`
    pieces exactly as written. Each piece is still cut and timed by the line as said."""
    show = s.get("show") if isinstance(s.get("show"), dict) else None
    digits = doc["subtitles"].get("digits", True) is not False and not english(doc)   # English is written with its digits
    if not (digits or show):
        return parts
    return CN.display_pieces(re.sub(r"\*\*", "", spoken(s["line"])), parts, show, digits)


def shown_line(doc: dict, s: dict) -> str:
    """The whole line as its subtitles show it (shown(): the shot's `show` pieces as written, numbers as digits), for
    what people read about the shot (project.json origin: the editor, the gallery's script, a skill's example timeline);
    the line as said stays in explainer.json."""
    line = re.sub(r"\*\*", "", spoken(s.get("line", "")))
    return "".join(shown(doc, s, [line])) if line.strip() else line


SUB_AHEAD = 0.35    # seconds a subtitle may show a word the screen keeps for its moment before that word is said
_ABOUT = "(?:大约|大概|差不多|将近|接近|超过|多达|高达|不到|不足|足足|整整|只有|约|近|达|共|仅|才|就|有)+"
ABOUT, ABOUT_ON = re.compile(_ABOUT + "$"), re.compile(_ABOUT)
SUB_BEAT = 0.45     # and the least each half of a piece cut for it stays


def cut_at_cues(parts: list[str], times: list[float], cues: list[tuple[float, bool]]) -> list[str]:
    """The subtitle pieces, a piece cut in two where it would give away a word the screen brings in later (第五名，帝企鹅:
    the name is read before it is said): after the punctuation before that word, or right before a figure. `times`:
    when each character of the line is said (no punctuation), `cues`: (when a text comes in, whether it is a figure)."""
    out, at = [], 0
    for p in parts:
        n = len(re.sub(r"\W", "", p))
        ts = times[at:at + n]
        at += n
        if len(ts) < n or n < 4:
            out.append(p)
            continue
        rest, first, end = p, 0, (times[at] if at < len(times) else times[-1] + 0.25)
        while True:
            # where each of its characters stands in the piece; a cut is before a character
            pos = [m.start() for m in re.finditer(r"\w", rest)]
            t0, best = ts[first], None
            for t, figure in sorted(cues):
                k = next((i for i in range(len(pos)) if ts[first + i] >= t - 0.02), None)      # the character it comes in at
                if k is None or t < t0 or t - t0 <= SUB_AHEAD:
                    continue
                marks = [i for i in range(1, k + 1) if re.search(r"[，。！？；：、,.!?;:…—]", rest[pos[i - 1] + 1:pos[i]])]
                cut = marks[-1] if marks else None
                j = k + len(m.group()) if (m := ABOUT_ON.match(rest[pos[k]:])) else k
                if cut is None and figure and j < len(pos) and rest[pos[j]] in NUMERAL and rest[pos[k] - 1] not in NUMERAL:   # right before the figure…
                    m = ABOUT.search(rest[:pos[k]])         # … with its 大约, 近, 不到
                    cut = k - len(re.sub(r"\W", "", m.group())) if m else k
                    if cut < 3 or rest[pos[cut] - 1] in NO_END or rest[pos[cut] - 1] == "第":
                        cut = None
                if cut and ts[first + cut] - t0 >= SUB_BEAT and end - ts[first + cut] >= SUB_BEAT and len(pos) - cut >= 2:
                    best = cut
                    break
            if best is None:
                out.append(rest)
                break
            head = rest[:pos[best]]
            keep = re.search(r"[“‘《「（(\"']+$", head.rstrip())      # an opening quote goes with what it opens
            if keep:
                head, tail = head[:keep.start()], head[keep.start():] + rest[pos[best]:]
            else:
                tail = rest[pos[best]:]
            out.append(re.sub(r"[，。、；：,.;:\s]+$", "", head))
            rest, first = tail, first + best
    return out


def subtitle_elements(doc: dict, s: dict, start: float, a: dict | None, heard: dict | None = None) -> list[dict]:
    if not a or not doc["subtitles"].get("on", True) or s.get("subtitles") is False or s.get("layout") == "lyric":
        return []     # a lyric shot sets its words itself
    parts = (chunks_en if english(doc) else chunks)(s["line"], int(doc["subtitles"].get("max_chars", 14)), sub_fit(doc))
    if not parts:
        return []
    times = char_times(s["line"], heard, a["duration"]) if heard else None
    if times and CUE.on(doc, s):
        parts = cut_at_cues(parts, times, [(c["t"], c["figure"]) for c in CUE.reads(doc, s, a["duration"], heard) if c["said"]])
    weights = [max(1, len(re.sub(r"\W", "", p))) for p in parts]
    total, dur = sum(weights), a["duration"]
    # each piece from its share of the characters; with the voice timed, from when its first word is heard
    bounds = [dur * sum(weights[:k]) / total for k in range(len(parts))] + [dur]
    if times and len(times) == total:
        heard_b = [0.0] + [max(0.0, times[sum(weights[:k])] - SUB_LEAD) for k in range(1, len(parts))] + [dur]
        if all(y - x >= SUB_MIN for x, y in zip(heard_b, heard_b[1:])):
            bounds = heard_b
    els = []
    for k, (p, q) in enumerate(zip(parts, shown(doc, s, parts))):
        t, d = bounds[k], bounds[k + 1] - bounds[k]
        if not q.strip():
            continue      # `show` hides this piece
        els.append({"id": f"sub-{s['id']}-{k + 1}", "type": "text", "name": "字幕", "text": q, "autoText": q,
                    **({"spoken": p} if q != p else {}),
                    "auto": "subtitle", "attach": {"shot": s["id"], "offset": round(t, 4)},
                    "startTime": round(start + t, 4), "duration": round(d, 4), "style": sub_style(doc), "autoStyle": sub_style(doc)})
    return els


def text_layer_elements(doc: dict, starts: dict, total: float) -> list[dict]:
    """explainer.json "texts": words laid over the film on their own layer (the editor's text track), never drawn into
    a shot: a filmed template's title and sign-off (shoot.py fit). Each: `text`, `from` / `to` (shot ids, the first
    and last shot it stays over; default the first and the last shot) or `start` / `end` (seconds), and `style`:
    `size` (share of the frame's short side), `x`, `y` (centre, shares), `color`, `stroke`, `strokeWidth` (× the
    usual edge), `shadow`, `bold`, `font` (a look font: sans, serif, kai, round…), `box`, `boxColor`, `boxOpacity`."""
    w, h = doc["canvas"]["w"], doc["canvas"]["h"]
    k = 1080 / h
    ends = {sid: t1 for sid, (t0, t1) in starts.items()}
    order = list(starts)
    out = []
    for n, x in enumerate(doc.get("texts") or [], 1):
        if not isinstance(x, dict) or not str(x.get("text", "")).strip():
            continue
        t0 = starts[x["from"]][0] if x.get("from") in starts else float(x.get("start", 0))
        t1 = ends[x["to"]] if x.get("to") in ends else float(x.get("end", ends[order[-1]] if order else total))
        if t1 <= t0:
            continue
        st = x.get("style") or {}
        style = {"fontSize": round(float(st.get("size", 0.05)) * min(w, h) * k, 1), "x": float(st.get("x", 0.5)),
                 "y": float(st.get("y", 0.2)), "color": st.get("color", "#ffffff"), "stroke": st.get("stroke", "#000000"),
                 "strokeWidth": round(0.005 * min(w, h) * k * float(st.get("strokeWidth", 0)), 1),
                 "bold": st.get("bold", True), "box": bool(st.get("box", False))}
        for key in ("shadow", "boxColor", "boxOpacity"):
            if key in st:
                style[key] = st[key]
        if st.get("font") in LOOK_FONT_FAMILY:
            style["font"] = LOOK_FONT_FAMILY[st["font"]]
        tid = str(x.get("id") or n)
        out.append({"id": f"layer-{tid}", "type": "text", "name": x.get("name") or "文字", "text": x["text"],
                    "autoText": x["text"], "auto": "layer", "startTime": round(t0, 4), "duration": round(t1 - t0, 4),
                    "style": style, "autoStyle": style})
    return out


def write_project(root: Path, doc: dict, rendered: dict, jobs: int = 3) -> Path:
    audio = line_audio(root)
    heard = speech_times(root, audio)   # the subtitles and the reveals' sounds
    media, elements, subs, t, placed = {}, [], [], 0.0, []
    for n, s in enumerate(doc["shots"], 1):
        rel = rendered.get(s["id"])
        if not rel:
            sys.exit(f"error: shot {s['id']} is not rendered; run explainer.py render")
        mid = f"{s['id']}.render"
        media[mid] = P.describe(root, rel, f"第 {n} 镜", shot=s["id"], variant="render", fingerprint=P.fingerprint(root / rel))
        dur = round(media[mid]["duration"], 4)
        try:
            drawn = shot_timing(doc, s, audio)[0]      # the length the shot was drawn for: its items came up by it
        except SystemExit:
            drawn = dur
        h = heard.get(s["id"])
        placed.append((s, round(t, 4), dur, reveal_times(doc, s, drawn, h), CUE.said_at(doc, s, drawn, h), h))
        a = shot_timing(doc, s, audio)[1] if silent(doc) else audio.get(s["id"])
        elements.append({"id": s["id"], "type": "video", "name": f"第 {n} 镜", "mediaId": mid, "startTime": round(t, 4),
                         "duration": dur, "trimStart": 0.0, "trimEnd": 0.0, "volume": 1.0,
                         "origin": {"shot": s["id"], "type": "explainer", "layout": s.get("layout", "photo"),
                                    "summary": shown_line(doc, s) or s.get("title", ""), "line": shown_line(doc, s),
                                    "search": s.get("search", ""), "image": s.get("image", "")},
                         "versions": [mid], "status": "done", "redo": None})
        subs += subtitle_elements(doc, s, t, a, heard.get(s["id"]))
        t += dur
    # words over the film on their own layer ("texts"; none in most films)
    layers = text_layer_elements(doc, {x["id"]: (t0, t0 + d) for x, t0, d, *_ in placed}, t) if doc.get("texts") else []
    out = root / "project.json"
    with P.project_lock(root):
        old = json.loads(out.read_text(encoding="utf-8")) if out.exists() else None
        if old and old.get("live"):     # the film while it was made (Live): nothing of it is kept
            old = None if old["live"].get("fresh") else {**{k: v for k, v in old.items() if k != "live"}, "media": {},
                                                         "tracks": {"main": {"elements": []}, "overlay": [], "audio": []}}
        if old:
            # keep what the user added or rewrote
            o_sub = {e["id"]: e for tr in old["tracks"].get("overlay", []) for e in tr.get("elements", []) if e.get("auto") in ("subtitle", "layer")}
            said = lambda e: e.get("spoken", e.get("autoText"))     # a subtitle's words as the voice says them
            for e in subs + layers:
                prev = o_sub.get(e["id"])
                if not prev:
                    continue
                if prev.get("text") != prev.get("autoText") and (prev.get("autoText") == e["autoText"] or said(prev) == said(e)):
                    e["text"] = prev["text"]             # the user rewrote it; the line is unchanged
                if prev.get("style") != prev.get("autoStyle"):
                    e["style"] = prev.get("style", e["style"])   # the user restyled it
            user_texts = [e for tr in old["tracks"].get("overlay", []) for e in tr.get("elements", []) if e.get("auto") not in ("subtitle", "layer")]
            for mid, m in old.get("media", {}).items():
                if mid not in media and not mid.endswith(".render") and mid != "music.bed" and not mid.startswith("sfx."):
                    media[mid] = m
            audio_tracks = old["tracks"].get("audio", [])
            doc_p = old
        else:
            user_texts, audio_tracks, doc_p = [], [], {"schema": P.SCHEMA, "revision": 0}
        media.pop("music.bed", None)
        music_media, audio_tracks = music_track(root, doc, t, audio_tracks)
        media.update(music_media)
        sfx_media, audio_tracks, n_sfx = sfx_track(root, doc, placed, t, audio_tracks)
        media.update(sfx_media)
        # the export's settings: explainer.json's win; one set in project.json by hand stays; one explainer.json
        # gave before and dropped since goes back to its default
        was = doc_p.pop("autoExport", None) or {}
        given = doc["export"] if isinstance(doc.get("export"), dict) else {}
        export = {**{k: v for k, v in (doc_p.pop("export", None) or {}).items() if k not in was}, **given}
        if export:
            doc_p["export"] = export
        if given:
            doc_p["autoExport"] = given
        doc_p.update({
            "name": doc.get("title") or root.name,
            "type": "explainer",
            "settings": {"fps": str(doc["canvas"].get("fps", 30)), "width": doc["canvas"]["w"], "height": doc["canvas"]["h"],
                         "background": "#000000", "font": doc["subtitles"].get("font", P.DEFAULT_FONT)},
            "media": media,
            "tracks": {"main": {"id": "main", "name": "主视频", "type": "video", "muted": False, "hidden": False, "elements": elements},
                       "overlay": [{"id": "text-1", "name": "字幕", "type": "text", "hidden": False, "elements": subs + layers + user_texts}],
                       "audio": audio_tracks}})
        with cf.ThreadPoolExecutor(max_workers=max(1, jobs)) as ex:   # the editor's small copies, made once per file
            for f in [ex.submit(P.make_preview, root, mid, entry) for mid, entry in media.items()]:
                f.result()
        P.commit_project(root, doc_p, "init" if not old else "sync")
    gone = prune_renders(root)
    print(f"project.json: {len(elements)} shots, {len(subs)} subtitles, {t:.1f} s"
          + ("; the song" if song_of(doc) else "; music under the voice" if (doc.get("music") or {}).get("src") else "")
          + (f"; {n_sfx} sound effects" if n_sfx else "")
          + (f"; removed {gone} old shot renders" if gone else ""))
    return out


def prune_renders(root: Path) -> int:
    """Delete shot renders that neither project.json nor the editor's last few undo steps point at;
    every rebuild of a changed shot otherwise leaves its old file behind."""
    keep = set()
    for f in [root / "project.json", root / "render" / "index.json", *sorted((root / P.EDITOR_DIR / "history").glob("*.json"))[-3:]]:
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
    # pictures drawn for a build that stopped before their sound went on (a finished shot deletes its own);
    # only old ones, so a build still running elsewhere keeps what it drew
    old = time.time() - 6 * 3600
    for f in (root / "render").glob("*.video*"):
        if re.fullmatch(r"[\w-]+-[0-9a-f]{12}\.video[.\w]*", f.name) and f.stat().st_mtime < old:
            f.unlink(missing_ok=True)
    for f in (root / "render").glob("*.frames"):     # a clip's frames, left by a build that stopped
        if f.is_dir() and f.stat().st_mtime < old:
            shutil.rmtree(f, ignore_errors=True)
    drawn = set()       # the text measured for drawings no finished shot uses any more (QA)
    for j in (root / "render").glob("*.json"):
        if re.fullmatch(r"[\w-]+-[0-9a-f]{12}\.json", j.name):
            try:
                drawn.add(f"{j.name.rsplit('-', 1)[0]}-{json.loads(j.read_text(encoding='utf-8')).get('_pictures')}")
            except (OSError, ValueError):
                pass
    for f in (root / "render").glob("*.qa.json"):
        if f.name[:-len(".qa.json")] not in drawn and f.stat().st_mtime < old:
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


# the layouts that show the shot's own picture (or clip): as the shot, beside the words, behind them, or as the map
IMAGE_LAYOUTS = {"cover", "photo", "number", "quote", "split", "headline", "rank", "keyword", "qa", "list", "timeline", "lyric",
                 "chart", "compare", "line", "steps", "route", "table", "banner", "map"}


def pictures(root: Path, doc: dict, n: int, provider: str, only: set | None, videos: bool = False) -> Path | None:
    import search_media as SM
    rows = []
    used = used_pictures(doc)
    for key, obj, _s in picture_slots(doc, all_=bool(only)):
        if only and key not in only or videos and "." in key:     # items hold pictures, not clips
            continue
        out = root / "media" / "search" / key
        try:
            e = SM.run("videos" if videos else "images", obj["search"], out, n, None, None, "large", 90 if videos else None, provider)
        except SM.SearchError as err:
            print(f"{key}: {err}")
            continue
        got = [it for it in e["items"] if it.get("file")]
        for it in got:
            other = used.get(it.get("page"))
            if other and other != key:
                it["used_by"] = other
        hint = ("  (nothing usable: try other words" + ("; two English words find more, e.g. \"mathematics blackboard\""
                                                      if len(str(obj["search"]).split()) >= 3 else "") + ")")
        print(f"{key}: {len(got)} for {obj['search']!r}" + (hint if not got else "")
              + "".join(f"; {it['n']} is already {it['used_by']}'s picture" for it in got if it.get("used_by")))
        rows.append((key, obj["search"], got))
    if not rows:
        print("nothing to search: give shots (or items) a `search` and no `image`"
              + ("; clips go in a shot's own picture, so --videos skips items" if videos else ""))
        return None
    if not any(r[2] for r in rows):
        return None
    return pictures_sheet(root, rows)


def used_pictures(doc: dict) -> dict:
    """{source page: slot key} of the pictures already picked, to keep one picture to one shot."""
    return {obj["source"]["page"]: key for key, obj, _s in picture_slots(doc, all_=True)
            if obj.get("image") and (obj.get("source") or {}).get("page")}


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
            inputs += ["-i", it.get("thumb") or it["file"]]
            tag = f"{it['n']}  in {it['used_by']}" if it.get("used_by") else f"{it['n']}"
            if it.get("kind") == "video":
                tag += f"  {float(it.get('duration') or 0):.0f}s"
            dim = ",eq=brightness=-0.35:saturation=0.3" if it.get("used_by") else ""
            parts.append(f"[{k}:v]scale={sz}:{sz}:force_original_aspect_ratio=increase,crop={sz}:{sz}{dim},"
                         f"drawtext={font}text='{tag}':x=8:y=6:fontsize=34:fontcolor=white:box=1:boxcolor=black@0.6[c{k}]")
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
    chosen, bad, mine = [], [], []
    for p in picks:  # check every pick first, so one bad pick changes nothing
        key, _, num = p.partition("=")
        if num.startswith("mine:"):
            got = mine_pick_check(doc, key, num)
            if isinstance(got, str):
                bad.append(got)
            else:
                mine.append(got)
            continue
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
        if item.get("kind") == "video" and "." in key:
            bad.append(f"{key}={num}: a clip goes in a shot's own picture, not in an item")
            continue
        other = used_pictures(doc).get(item.get("page")) or next((k for k, it in chosen if it.get("page") == item.get("page")), None)
        if other and other != key:
            print(f"note: {key}={num} is the picture {other} already shows; pick another unless you mean it")
        chosen.append((key, item))
    if bad:
        sys.exit("error: nothing picked:\n  " + "\n  ".join(bad))
    for got in mine:
        mine_put(root, *got)
    for key, item in chosen:
        src = Path(item["file"])
        dest = root / "media" / f"{key}{src.suffix.lower()}"
        shutil.copyfile(src, dest)
        obj, shot = slots[key]
        obj.pop("video_start", None)
        if item.get("kind") == "video":
            poster = root / "media" / f"{key}.jpg"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{min(1.0, float(item.get('duration') or 2) / 3):.2f}",
                            "-i", str(dest), "-frames:v", "1", "-q:v", "2", str(poster)], check=True)
            obj["video"] = str(dest.relative_to(root))
            dest = poster
        else:
            obj.pop("video", None)
        obj["image"] = str(dest.relative_to(root))
        obj["source"] = {"page": item.get("page"), "license": item.get("license"), "credit": item["credit"]["text"]}
        print(f"{key} ← {src.name}  ({item['credit']['text']})" + ("  (needs its verdict: vf review)" if item.get("page") else ""))
    for key, shot in [(k, slots[k][1]) for k, _ in chosen] + [(g[0], g[2]) for g in mine]:
        if "." not in key and shot.pop("picture_note", None):     # the user's note on the plan asked for this one
            print(f"  {key}: the user's picture note is answered")
    refresh_credits(doc)
    save(root, doc)


# ---------------------------------------------------------------- the review of each picked picture
# A picture picked from a search is looked at before the plan, at full size in its shot (`explainer.py still`), and
# gets a verdict: ok; cut:X,Y[,Z] (right picture, framed on X,Y, shares of it, zoomed Z times: sets `focus` and
# `zoom`); alt:N (candidate N of the same search instead; it then needs its own verdict); search:WORDS (none fits:
# the slot searches again with these words). The verdict holds for that picture (its source page): a new pick needs a
# new one. `vf plan` waits while a picked picture has none; the user's own pictures need none.

REVIEW_HOW = "ok | cut:X,Y[,ZOOM] | alt:N | search:WORDS"


def searched_picks(doc: dict) -> list[tuple[str, dict]]:
    """(key, object) of every picture picked from a search: the ones that need a look."""
    return [(k, o) for k, o, _s in picture_slots(doc, all_=True)
            if o.get("image") and (o.get("source") or {}).get("page") and (o.get("source") or {}).get("license") != OWN]


def reviewed(obj: dict) -> bool:
    r = obj.get("review") or {}
    return r.get("verdict") in ("ok", "cut") and r.get("page") == (obj.get("source") or {}).get("page")


def unreviewed(doc: dict) -> list[str]:
    return [k for k, o in searched_picks(doc) if not reviewed(o)]


def review(root: Path, doc: dict, verdicts: list[str]) -> None:
    """Record a verdict per picked picture (see above); with none, list the picks and their verdicts."""
    picks = dict(searched_picks(doc))
    if not verdicts:
        if not picks:
            print("no pictures picked from a search: nothing to review")
        for k, o in picks.items():
            r = o.get("review") or {}
            print(f"{k:7} {o['image']:28} {r.get('verdict') if reviewed(o) else 'needs a verdict'}")
        if unreviewed(doc):
            print(f"look at each one in its shot (explainer.py still DIR sNN), then: vf review DIR KEY=VERDICT … ({REVIEW_HOW})")
        return
    bad, plan_, alts = [], [], []
    for v in verdicts:
        key, _, what = v.partition("=")
        kind, _, arg = what.partition(":")
        if key not in picks:
            bad.append(f"{v!r}: {key} is not a picture picked from a search ({', '.join(picks) or 'none'})")
        elif kind == "ok" and not arg:
            plan_.append((key, "ok", None))
        elif kind == "cut":
            nums = [x.strip() for x in arg.split(",") if x.strip()]
            try:
                f = [float(x) for x in nums]
            except ValueError:
                f = []
            if len(f) not in (2, 3) or not all(0 <= x <= 1 for x in f[:2]) or len(f) == 3 and not 1 <= f[2] <= 4:
                bad.append(f"{v!r}: cut:X,Y[,ZOOM] — where the subject is (shares of the picture, 0–1; 0,0 its top left) "
                           "and how much closer (1–4)")
            elif len(f) == 3 and "." in key:
                bad.append(f"{v!r}: an item's picture takes cut:X,Y (a zoom is for a shot's own picture)")
            else:
                plan_.append((key, "cut", f))
        elif kind == "alt" and arg.isdigit():
            alts.append(f"{key}={arg}")
            plan_.append((key, "alt", int(arg)))
        elif kind == "search" and arg.strip():
            plan_.append((key, "search", arg.strip()))
        else:
            bad.append(f"{v!r}: give KEY={REVIEW_HOW.replace(' | ', ' or KEY=')}")
    if bad:
        sys.exit("error: nothing recorded:\n  " + "\n  ".join(bad))
    if alts:     # pick checks them all first and changes nothing when one is wrong
        pick(root, doc, alts)
        picks = dict(searched_picks(doc))
    stamp = time.strftime("%Y-%m-%dT%H:%M:%S")
    for key, kind, arg in plan_:
        o = picks[key]
        page = (o.get("source") or {}).get("page")
        if kind in ("ok", "cut"):
            if kind == "cut":
                o["focus"] = [round(arg[0], 3), round(arg[1], 3)]
                if len(arg) == 3:
                    o["zoom"] = round(arg[2], 2)
            o["review"] = {"verdict": kind, "page": page, "at": stamp}
            print(f"{key}: {kind}" + (f" (focus {o['focus']}{', zoom ' + str(o['zoom']) if len(arg) == 3 else ''})" if kind == "cut" else ""))
        elif kind == "alt":
            o.pop("review", None)
            print(f"{key}: now candidate {arg}; look at it in its shot and give it a verdict")
        else:
            for k in ("image", "video", "video_start", "source", "focus", "zoom"):
                o.pop(k, None)
            o["search"] = arg
            o["review"] = {"verdict": "search", "page": page, "words": arg, "at": stamp}
            print(f"{key}: searches again for {arg!r}: vf pictures DIR --only {key}, then pick and review it")
    refresh_credits(doc)
    save(root, doc)
    left = unreviewed(doc)
    need = [k for k, _, _ in picture_slots(doc)]
    print(f"{len(picks) - len(left)} of {len(picks)} picked pictures have their verdict"
          + (f"; still to look at: {', '.join(left)}" if left else "") + (f"; to search again: {', '.join(need)}" if need else ""))


# ---------------------------------------------------------------- the user's own pictures and clips
# The user can bring pictures and clips of their own (`new --media`, `mine`): they are copied into media/mine/,
# listed in explainer.json "mine" ({n, file, kind, w, h, name; a clip also seconds, poster, sound}) and shown on one
# numbered sheet, media/mine/sheet.jpg. `pick PROJECT s03=mine:2` puts number 2 in shot s03 (a clip from its start,
# or `mine:2@12.5` from 12.5 s; an item gets a still of it). They are the user's: no credit line.

MINE_IMAGES = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".tif", ".tiff", ".heic", ".heif", ".avif"}
MINE_VIDEOS = {".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi"}
MINE_KEEP = {".jpg", ".jpeg", ".png", ".webp"}     # pictures kept as they are (when not too big); the rest become JPEGs
MINE_PLAY = {".mp4", ".mov", ".m4v", ".webm"}      # clips kept as they are (when not too big); the rest become MP4s
MINE_LONG = 3840                                   # a bigger picture is made this size on its long side
MINE_CLIP_LONG = 2560                              # a bigger clip is made 1920 on its long side
OWN = "own"                                        # source.license of the user's own: no credit


def mine_files(paths: list[Path]) -> tuple[list[Path], list[str]]:
    """The pictures and clips among paths (a folder gives what is in it, by name), and what was skipped."""
    out, skipped = [], []
    for p in paths:
        if p.is_dir():
            got, sk = mine_files(sorted((k for k in p.iterdir() if k.is_file() and not k.name.startswith(".")),
                                        key=lambda k: k.name.lower()))
            out += got
            skipped += sk
        elif not p.is_file():
            skipped.append(f"{p}: not found")
        elif p.suffix.lower() in MINE_IMAGES | MINE_VIDEOS:
            out.append(p)
        else:
            skipped.append(f"{p.name}: not a picture or a clip")
    return out, skipped


def jpeg_orientation(f: Path) -> int:
    """A JPEG's EXIF orientation, 1–8 (1: upright; 5–8 turn it a quarter), read without Pillow."""
    try:
        with open(f, "rb") as fh:
            if fh.read(2) != b"\xff\xd8":
                return 1
            while True:
                m = fh.read(4)
                if len(m) < 4 or m[0] != 0xFF or m[1] in (0xDA, 0xD9):
                    return 1
                size = int.from_bytes(m[2:4], "big")
                if m[1] != 0xE1:
                    fh.seek(size - 2, 1)
                    continue
                t = fh.read(size - 2)
                if t[:6] != b"Exif\x00\x00":
                    continue
                t = t[6:]
                end = "little" if t[:2] == b"II" else "big"
                ifd = int.from_bytes(t[4:8], end)
                for k in range(int.from_bytes(t[ifd:ifd + 2], end)):
                    e = t[ifd + 2 + 12 * k: ifd + 14 + 12 * k]
                    if int.from_bytes(e[:2], end) == 0x0112:
                        v = int.from_bytes(e[8:10], end)
                        return v if 1 <= v <= 8 else 1
                return 1
    except (OSError, ValueError):
        return 1


def picture_size(f: Path) -> tuple[int, int] | None:
    """A picture's width and height as it is seen (a phone photo's EXIF turn applied)."""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                        "-of", "csv=p=0", str(f)], capture_output=True, text=True)
    try:
        w, h = (int(x) for x in r.stdout.strip().split(",")[:2])
    except ValueError:
        return None
    return (h, w) if f.suffix.lower() in (".jpg", ".jpeg") and jpeg_orientation(f) >= 5 else (w, h)


def mine_picture(src: Path, dest: Path) -> Path:
    """src as a picture the browser shows upright: kept when it is a JPEG, PNG or WebP no bigger than MINE_LONG,
    else made a JPEG (upright, MINE_LONG at most). Returns the file written."""
    size = picture_size(src)
    if not size:
        raise ValueError(f"{src.name}: cannot read this picture (convert it to JPG first)")
    ext = src.suffix.lower()
    if ext in MINE_KEEP and max(size) <= MINE_LONG:
        out = dest.with_suffix(".jpg" if ext == ".jpeg" else ext)
        shutil.copyfile(src, out)
        return out
    out = dest.with_suffix(".jpg")
    try:                                    # Pillow when it is there: turns a phone photo upright, exactly
        from PIL import Image, ImageOps
        with Image.open(src) as im:
            im = ImageOps.exif_transpose(im)
            im.thumbnail((MINE_LONG, MINE_LONG))
            im.convert("RGB").save(out, "JPEG", quality=92)
        return out
    except Exception:  # noqa: BLE001 — no Pillow, or a format it does not read: ffmpeg
        pass
    turn = jpeg_orientation(src) if ext in (".jpg", ".jpeg") else 1
    fit = f"scale='min({MINE_LONG},iw)':'min({MINE_LONG},ih)':force_original_aspect_ratio=decrease"
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vf", fit, "-frames:v", "1", "-q:v", "2",
                        str(out)], capture_output=True, text=True)
    if r.returncode != 0 or not out.exists():
        raise ValueError(f"{src.name}: cannot read this picture (convert it to JPG first)")
    got = picture_size(out)
    if turn >= 5 and got and (got[0] > got[1]) == (size[0] > size[1]) and got[0] != got[1]:
        # this ffmpeg kept the EXIF turn out of the pixels: turn them
        tr = {5: "transpose=0", 6: "transpose=1", 7: "transpose=3", 8: "transpose=2"}[turn]
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vf", f"{tr},{fit}", "-frames:v", "1", "-q:v", "2",
                        str(out)], check=True)
    return out


def mine_clip(src: Path, dest: Path, info: dict) -> Path:
    """src as a clip: kept when the browser plays it and it is no bigger than MINE_CLIP_LONG, else an MP4 1920 long."""
    ext = src.suffix.lower()
    if ext in MINE_PLAY and max(info["w"], info["h"]) <= MINE_CLIP_LONG:
        out = dest.with_suffix(ext)
        shutil.copyfile(src, out)
        return out
    out = dest.with_suffix(".mp4")
    fit = "scale='if(gte(iw,ih),min(1920,iw),-2)':'if(gte(iw,ih),-2,min(1920,ih))'"
    print(f"  {src.name}: making a lighter copy ({info['w']}x{info['h']}, {info['duration']:.0f} s)…", flush=True)
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vf", fit, "-c:v", "libx264", "-preset", "veryfast",
                        "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
                        "-threads", os.environ.get("VF_FFMPEG_THREADS", "4"), str(out)], capture_output=True, text=True)
    if r.returncode != 0:
        raise ValueError(f"{src.name}: cannot read this clip: {r.stderr.strip()[-200:]}")
    return out


def add_mine(root: Path, doc: dict, paths: list[Path]) -> list[dict]:
    """Copy the user's pictures and clips into media/mine/ and list them in doc["mine"] (numbered on from the ones
    already there; a file already in is not added twice). Returns the new entries; the sheet is made by mine_sheet."""
    files, skipped = mine_files(paths)
    for x in skipped:
        print(f"skipped {x}")
    have = doc.setdefault("mine", [])
    seen = {m.get("sha1"): m["n"] for m in have if m.get("sha1")}
    folder = root / "media" / "mine"
    folder.mkdir(parents=True, exist_ok=True)
    added = []
    for src in files:
        digest = hashlib.sha1()
        with open(src, "rb") as f:
            for b in iter(lambda: f.read(1 << 20), b""):
                digest.update(b)
        sha = digest.hexdigest()
        if sha in seen:
            print(f"{src.name} is already number {seen[sha]}")
            continue
        n = max((m["n"] for m in have), default=0) + 1
        stem = re.sub(r"[^\w-]+", "-", src.stem, flags=re.UNICODE).strip("-")[:32] or "file"
        dest = folder / f"{n:02d}-{stem}"
        try:
            if src.suffix.lower() in MINE_VIDEOS:
                try:
                    info = K._probe(src)
                except SystemExit as e:
                    raise ValueError(f"{src.name}: {str(e).removeprefix('error: ')}")
                if info["duration"] < 0.5:
                    raise ValueError(f"{src.name}: too short to use as a clip")
                out = mine_clip(src, dest, info)
                if out.suffix.lower() == ".mp4" and src.suffix.lower() != ".mp4" or max(info["w"], info["h"]) > MINE_CLIP_LONG:
                    info = {**info, **{k: v for k, v in K._probe(out).items() if k in ("w", "h", "duration")}}
                poster = dest.with_name(dest.name + "-poster.jpg")
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{min(1.0, info['duration'] / 3):.2f}", "-i", str(out),
                                "-frames:v", "1", "-q:v", "2", str(poster)], check=True)
                e = {"n": n, "file": str(out.relative_to(root)), "kind": "video", "w": info["w"], "h": info["h"],
                     "seconds": round(info["duration"], 2), "sound": bool(info.get("audio")),
                     "poster": str(poster.relative_to(root))}
            else:
                out = mine_picture(src, dest)
                w, h = picture_size(out) or (0, 0)
                e = {"n": n, "file": str(out.relative_to(root)), "kind": "image", "w": w, "h": h}
        except (ValueError, subprocess.CalledProcessError) as err:
            print(f"skipped {err}")
            continue
        e.update(name=src.name[:80], sha1=sha)
        have.append(e)
        added.append(e)
        seen[e["sha1"]] = n
    return added


def mine_moments(m: dict) -> list[float]:
    """Where a clip is shown on the sheet: up to 6 moments across it, a few seconds in from either end."""
    d = float(m.get("seconds") or 0)
    k = 3 if d < 15 else 4 if d < 60 else 6
    return [round(min(d - 0.3, max(0.0, d * (i + 0.5) / k)), 1) for i in range(k)]


def mine_sheet(root: Path, doc: dict) -> Path | None:
    """media/mine/sheet.jpg: the user's pictures six to a row, numbered; each clip on a row of its own, a few
    moments across it, each labelled with its number and second (what `mine:N@S` takes)."""
    ms = doc.get("mine") or []
    if not ms:
        return None
    font, sz = C.any_font_file(), 240
    tiles = root / "media" / "mine" / ".sheet"
    shutil.rmtree(tiles, ignore_errors=True)
    tiles.mkdir(parents=True)

    def tile(src: Path, label: str, out: Path, at: float | None = None) -> None:
        lab = label.replace(":", "\\:").replace("'", "")
        vf = (f"scale={sz}:{sz}:force_original_aspect_ratio=decrease,pad={sz}:{sz}:(ow-iw)/2:(oh-ih)/2:color=0x1d1f24,"
              f"drawtext={font}text='{lab}':x=8:y=6:fontsize=30:fontcolor=white:box=1:boxcolor=black@0.65:boxborderw=6")
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", *(["-ss", f"{at:.2f}"] if at is not None else []), "-i", str(src),
                            "-vf", vf, "-frames:v", "1", "-q:v", "4", str(out)], capture_output=True, text=True)
        if r.returncode != 0 or not out.exists():   # an unreadable moment: a blank tile with its label
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=0x1d1f24:s={sz}x{sz}:d=1",
                            "-vf", vf.split(",", 2)[2], "-frames:v", "1", str(out)], capture_output=True)

    rows, pics = [], [m for m in ms if m["kind"] == "image"]
    for i in range(0, len(pics), 6):
        rows.append([])
        for m in pics[i:i + 6]:
            out = tiles / f"{m['n']:03d}.jpg"
            tile(root / m["file"], str(m["n"]), out)
            rows[-1].append(out)
    for m in (m for m in ms if m["kind"] == "video"):
        rows.append([])
        for j, t in enumerate(mine_moments(m)):
            out = tiles / f"{m['n']:03d}-{j}.jpg"
            tile(root / m["file"], f"{m['n']} @{t:g}s", out, t)
            rows[-1].append(out)
    names, lay, inputs = [], [], []
    for ri, row in enumerate(rows):
        for ci, f in enumerate(row):
            inputs += ["-i", str(f)]
            names.append(f"[{len(names)}:v]")
            lay.append(f"{ci * sz}_{ri * sz}")
    out = root / "media" / "mine" / "sheet.jpg"
    if len(names) == 1:
        shutil.copyfile(inputs[1], out)
    else:
        fc = "".join(names) + f"xstack=inputs={len(names)}:layout={'|'.join(lay)}:fill=0x111111"
        subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", fc, "-frames:v", "1", "-q:v", "4", str(out)],
                       check=True)
    shutil.rmtree(tiles, ignore_errors=True)
    return out


def mine_used(doc: dict) -> set[int]:
    """The numbers of the user's pictures and clips some shot (or item) shows."""
    files = {}
    for m in doc.get("mine") or []:
        for k in ("file", "poster"):
            if m.get(k):
                files[m[k]] = m["n"]
    used = set()
    for s in doc.get("shots") or []:
        for o in [s] + list(s.get("items") or []):
            for k in ("image", "video"):
                v = str(o.get(k) or "")
                if v in files:
                    used.add(files[v])
                elif v.startswith("media/mine/") and (m := re.match(r"media/mine/(\d+)-", v)):
                    used.add(int(m.group(1)))
    return used


def mine_print(root: Path, doc: dict, sheet: Path | None) -> None:
    used = mine_used(doc)
    for m in doc.get("mine") or []:
        what = (f"clip {m['seconds']:.1f} s{', with sound' if m.get('sound') else ''}" if m["kind"] == "video" else "picture")
        shape = "upright" if m["h"] > m["w"] * 1.05 else "wide" if m["w"] > m["h"] * 1.05 else "square"
        print(f"{m['n']:3}  {what}, {m['w']}x{m['h']} {shape}  {m.get('name', '')}{'  (in a shot)' if m['n'] in used else ''}")
    if sheet:
        print(f"look at {sheet}; then put them in shots: pick {root} s02=mine:1 s05=mine:3@4.5 (a clip from 4.5 s)")


def mine_pick_check(doc: dict, key: str, val: str):
    """(key, object, shot, entry, start) for `KEY=mine:N[@S]`, or a sentence saying what is wrong."""
    m = re.fullmatch(r"mine:(\d+)(?:@(\d+(?:\.\d+)?))?", val)
    if not m:
        return f"{key}={val}: use mine:N (your picture or clip number N), or mine:N@S for a clip from second S"
    entry = next((x for x in doc.get("mine") or [] if x["n"] == int(m.group(1))), None)
    if not entry:
        have = ", ".join(str(x["n"]) for x in doc.get("mine") or []) or "none yet: add them with `mine PROJECT FILES`"
        return f"{key}={val}: there is no number {m.group(1)} among the user's pictures and clips ({have})"
    sid, _, k = key.partition(".")
    shot = next((s for s in doc.get("shots") or [] if s.get("id") == sid), None)
    if not shot:
        return f"{key}={val}: no shot {sid}"
    if k:
        items = shot.get("items") or []
        if not k.isdigit() or not 1 <= int(k) <= len(items):
            return f"{key}={val}: shot {sid} has {len(items)} items (keys {sid}.1 to {sid}.{len(items)})"
        obj = items[int(k) - 1]
    else:
        if shot.get("layout", "photo") not in IMAGE_LAYOUTS:
            return f"{key}={val}: layout {shot.get('layout')} does not show the shot's own picture (put it in an item, {sid}.1)"
        obj = shot
    start = float(m.group(2)) if m.group(2) else None
    if start is not None and entry["kind"] != "video":
        return f"{key}={val}: @{m.group(2)} is for clips; number {entry['n']} is a picture"
    if start is not None and start > float(entry["seconds"]) - 0.5:
        return f"{key}={val}: the clip is {entry['seconds']:.1f} s long"
    return key, obj, shot, entry, start


def mine_put(root: Path, key: str, obj: dict, shot: dict, entry: dict, start: float | None) -> None:
    """The user's picture or clip into a shot (a clip in an item becomes a still of it, at `start` or its poster)."""
    for k in ("video", "video_start", "search"):
        obj.pop(k, None)
    if entry["kind"] == "video" and "." not in key:
        obj["video"] = entry["file"]
        obj["image"] = entry["poster"]
        if start:
            obj["video_start"] = start
    elif entry["kind"] == "video":
        at = start if start is not None else min(1.0, float(entry["seconds"]) / 3)
        still = root / "media" / "mine" / f"{Path(entry['file']).stem}-at{at:g}.jpg"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{at:.2f}", "-i", str(root / entry["file"]),
                        "-frames:v", "1", "-q:v", "2", str(still)], check=True)
        obj["image"] = str(still.relative_to(root))
    else:
        obj["image"] = entry["file"]
    obj["source"] = {"license": OWN, "credit": "", "file": entry.get("name", "")}
    print(f"{key} ← the user's {'clip' if entry['kind'] == 'video' else 'picture'} {entry['n']} ({entry.get('name', '')})"
          + (f" from {start:g} s" if start else ""))


def music_search(root: Path, query: str, n: int) -> None:
    import search_media as SM
    try:
        e = SM.run_music(query, root / "media" / "search" / "music", n, 40.0, 600.0)
    except SM.SearchError as err:
        sys.exit(f"error: {err}")
    for it in e["items"]:
        about = f"  — {it['alt'][:100]}" if it.get("alt") and it["alt"] != it["title"] else ""
        print(f"{it['n']:2}  {SM.describe_piece(it)}  {it['credit']['text']}{about}"
              + (f"  (download failed: {it['error'][:60]})" if it.get("error") else ""))
    if not e["items"]:
        print(f"nothing under a free licence for {query!r}: try an instrument, a kind or a composer in English "
              "(guzheng, erhu, flute, piano, ambient, Kevin MacLeod)")
    elif e.get("sheet"):
        print(f"look at {e['sheet']} (steady or swelling, sparse or busy); then vf.py music DIR --pick N")


def music_pick(root: Path, doc: dict, num: int) -> None:
    rf = root / "media" / "search" / "music" / "results.json"
    res = json.loads(rf.read_text(encoding="utf-8")) if rf.exists() else {"searches": [{"items": []}]}
    items = res["searches"][-1]["items"]
    item = next((it for it in items if it.get("n") == num and it.get("file")), None)
    if not item:
        have = [str(it["n"]) for it in items if it.get("file")]
        sys.exit(f"error: the last music search has no candidate {num} (downloaded: {', '.join(have) or 'none'}); "
                 "search first: vf.py music DIR QUERY")
    src = Path(item["file"])
    (root / "media" / "music").mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^a-z0-9]+", "-", item["title"].lower()).strip("-")[:40] or f"piece-{item['id']}"
    if src.suffix.lower() in MUSIC_ASSET:
        dest = root / "media" / "music" / f"{slug}{src.suffix.lower()}"
        shutil.copyfile(src, dest)
    else:  # .oga, .opus, .webm: one the editor and the export both take
        dest = root / "media" / "music" / f"{slug}.m4a"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vn", "-c:a", "aac", "-b:a", "192k", str(dest)], check=True)
    m = dict(doc.get("music") or {})
    m.update({"src": str(dest.relative_to(root)), "credit": item["credit"]["text"],
              "source": {"page": item.get("page"), "license": item.get("license")}})
    doc["music"] = m
    save(root, doc)
    print(f"music ← {src.name}  ({item['credit']['text']}); "
          + (f"{m['under']} dB under the voice" if m.get("under") is not None and m.get("volume") is None
             else f"volume {m['volume']}" if m.get("volume") is not None else f"{MUSIC_UNDER} dB under the voice (set `under` to change)"))


def credits(doc: dict) -> list[str]:
    """Every credit the film owes, for the post's description: pictures whose licence asks for it (the shot's own,
    when its layout shows it, and its items'; searched or picked by hand), and the music. A shot whose pictures name
    no source, or whose source has no credit line, gives its hand-written `credit`."""
    out = []
    for s in doc.get("shots") or []:
        items = list(s.get("items") or [])
        objs = ([s] if s.get("layout", "photo") in IMAGE_LAYOUTS else []) + items
        owed = [o for o in objs if o.get("image") and needs_credit(o.get("source"))]
        names = [str(o["source"]["credit"]) for o in owed if o["source"].get("credit")]
        out += names
        if s.get("credit") and not names and (owed or not any(o.get("source") for o in [s] + items)):
            out.append(str(s["credit"]))
    m = music_of(doc)
    if m.get("src") and m.get("credit") and needs_credit({"license": (m.get("source") or {}).get("license") or "cc by"}):
        out.append(f"{'歌曲' if song_of(doc) else '音乐'}：{m['credit']}")
    return list(dict.fromkeys(out))


def write_cite(root: Path, doc: dict) -> Path:
    """cite.md beside the film: every picture, clip and piece of music it uses, with its author, licence and page,
    shot by shot (the credits stay off the picture unless explainer.json says "credits": "screen")."""
    def row(o: dict) -> str | None:
        src = o.get("source") or {}
        if not (o.get("image") or o.get("video")) or not src or str(src.get("license", "")).lower().startswith(OWN):
            return None
        who = str(src.get("credit") or o.get("credit") or "").strip() or "（未注明作者）"
        lic = str(src.get("license") or "").strip()
        page = str(src.get("page") or "").strip()
        need = "" if needs_credit(src) else "（无需署名）"
        return f"- {who}" + (f"，{lic}" if lic and lic not in who else "") + need + (f"：<{page}>" if page else "")
    out = [f"# 素材出处：{doc.get('title') or root.name}", "",
           "片中用到的图片、视频片段和配乐，按镜头列出。发布时可以把需要署名的几条贴进简介。", ""]
    for s in doc.get("shots") or []:
        rows = [r for r in (row(o) for o in [s] + list(s.get("items") or [])) if r]
        if not rows and s.get("credit") and not any(o.get("source") for o in [s] + list(s.get("items") or [])):
            rows = [f"- {s['credit']}"]
        if rows:
            line = re.sub(r"\s+", " ", str(s.get("line") or s.get("title") or "")).strip()
            out += [f"**{s['id']}** {line[:30]}", *dict.fromkeys(rows), ""]
    m = music_of(doc)
    if m.get("src") and (m.get("credit") or m.get("source")):
        page = str((m.get("source") or {}).get("page") or "").strip()
        out += [f"**{'歌曲' if song_of(doc) else '配乐'}**", f"- {m.get('credit') or m['src']}" + (f"：<{page}>" if page else ""), ""]
    if len(out) == 4:
        out.append("这条片子没有用到需要列出的外部素材。")
    f = root / "cite.md"
    f.write_text("\n".join(out).rstrip() + "\n", encoding="utf-8")
    return f


def needs_credit(source: dict | None) -> bool:
    lic = ((source or {}).get("license") or "").lower()
    return bool(source) and not lic.startswith(("public domain", "pexels", "cc0", "pd", OWN))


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


RECORDING_HELP = ("a recorded voice: each shot with a line keeps its span [start, end] (seconds in the recording); "
                  "fix what was misheard in `line` (it is the subtitle), but keep the spans")


def recording_problems(root: Path, doc: dict) -> list[str]:
    vo = doc.get("voice") or {}
    if vo.get("mode") != "recording":
        return []
    if not (root / str(vo.get("src", ""))).is_file():
        return [f"voice.src {vo.get('src')!r}: the recording is not in the project"]
    probs, last = [], 0.0
    for s in doc.get("shots", []):
        if not str(s.get("line", "")).strip():
            continue
        sp = s.get("span")
        if not (isinstance(sp, list) and len(sp) == 2 and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in sp)
                and 0 <= sp[0] < sp[1]):
            probs.append(f"shot {s.get('id')}: {RECORDING_HELP}")
            continue
        if sp[0] < last - 0.01:
            probs.append(f"shot {s.get('id')}: its span starts before the shot before ends (spans go in order; "
                         "to join two shots, join their lines and give the first one both spans' range)")
        last = sp[1]
    return probs


def recording_lines(tr: dict, soft_at: int = 10, most: int = 24, en: bool = False) -> list[dict]:
    """A recording's words as lines of a shot each, [{"line", "span": [start, end]}]: a line ends at a full
    stop (when it has 4+ characters; a shorter one joins the next), at a comma once it has soft_at+, or, past
    `most` with no punctuation, at its longest pause. Cuts fall in the silence between lines. English (en): counted
    in letters, about three times as many (a word is heard in pieces, " oct" "op" "us"; a full stop ends a line too)."""
    if en:
        soft_at, most = soft_at * 3, most * 3
    size = lambda ts: len(re.sub(r"\W", "", "".join(t for t, _ in ts)))
    ends, soft = "。！？!?…" + ("." if en else ""), "，、；：,;:"
    groups, cur = [], []
    for tok, t in tr["tokens"]:
        cur.append((tok, t))
        if tok in ends and size(cur) >= 4 or tok in soft and size(cur) >= soft_at:
            groups.append(cur)
            cur = []
        elif size(cur) > most:      # heard without punctuation: cut at the longest gap between words
            words = [(k, t) for k, (x, t) in enumerate(cur) if re.sub(r"\W", "", x)]
            k = max(range(1, len(words)), key=lambda i: words[i][1] - words[i - 1][1])
            groups.append(cur[:words[k][0]])
            cur = cur[words[k][0]:]
    if cur and size(cur):
        if groups and size(cur) < 4:
            groups[-1] += cur
        else:
            groups.append(cur)
    if not groups:
        return []
    said = lambda g: [t for x, t in g if re.sub(r"\W", "", x)]
    gaps = list(zip([e for _, e in tr["stretches"]], [s for s, _ in tr["stretches"]][1:]))
    cuts = []
    for a_g, b_g in zip(groups, groups[1:]):
        a, b = said(a_g)[-1], said(b_g)[0]
        hole = [(g0 + g1) / 2 for g0, g1 in gaps if a < g0 and g1 <= b + 0.1]
        cuts.append(round(hole[0] if hole else max(min(a + 0.15, b - 0.04), b - 0.08), 3))
    end = min(tr["duration"], max(e for _, e in tr["stretches"]) + 0.25)
    edges = [0.0] + cuts + [round(end, 3)]
    text = lambda g: re.sub(r"\s+", " ", re.sub(r"\s+(?=[,.!?;:])", "", "".join(x for x, _ in g))).strip()
    return [{"line": text(g) if en else "".join(x for x, _ in g).strip(), "span": [edges[k], edges[k + 1]]}
            for k, g in enumerate(groups)]


def from_recording(root: Path, rec: Path, en: bool = False) -> tuple[str, list[dict]]:
    """The user's recording copied into the project (media/voice/rec-<hash>.<ext>) and heard, as lines of a shot each."""
    if not rec.is_file():
        sys.exit(f"error: {rec} not found")
    py = K.study_python()
    if not py:
        sys.exit("error: a recording is heard by the study environment; run `python scripts/vf.py setup --install --study`")
    h = hashlib.sha1()
    with open(rec, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    dst = root / "media" / "voice" / f"rec-{h.hexdigest()[:12]}{rec.suffix.lower()}"
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not dst.exists():
        shutil.copy2(rec, dst)
    tj = root / "voice" / "recording.json"
    tj.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run([str(py), str(TRANSCRIBE), str(dst), str(tj)], capture_output=True, text=True)
    if r.returncode != 0 or not tj.exists():
        sys.exit(f"error: could not hear the recording: {(r.stderr.strip().splitlines() or ['?'])[-1][:300]}")
    lines = recording_lines(json.loads(tj.read_text(encoding="utf-8")), en=en)
    if not lines:
        sys.exit("error: no speech heard in the recording")
    return str(dst.relative_to(root)), lines


def wants_story(doc: dict, tpl: dict | None = None) -> bool:
    """A script the agent writes from a topic starts as a story outline (references/story.md); not a recording, and
    not a skill that takes a song or the user's clips instead of a topic."""
    if not doc.get("request") or (doc.get("voice") or {}).get("mode") == "recording":
        return False
    if tpl is None and doc.get("template"):
        try:
            tpl = load_skill(doc["template"])
        except SystemExit:
            tpl = None
    return "topic" in (((tpl or {}).get("input") or {}).get("accepts") or ["topic"])


def wants_plan(doc: dict) -> bool:
    """A film is planned (vf plan) and the user says yes before it is made; not one cut from the user's own
    filmed clips (shoot-along: its shooting card was the plan)."""
    try:
        tpl = load_skill(doc["template"]) if doc.get("template") else None
    except SystemExit:
        tpl = None
    return "clips" not in (((tpl or {}).get("input") or {}).get("accepts") or [])


def new(root: Path, script: Path | None, size: str | None, speaker: str | None, skill: str | None = None,
        topic: str | None = None, ratio: str | None = None, title: str | None = None, recording: Path | None = None,
        media: list[Path] | None = None, lang: str | None = None, style: str | None = None) -> None:
    f = root / "explainer.json"
    if style and style not in STYLES:
        sys.exit(f"error: --style must be one of {', '.join(STYLES)}")
    if f.exists():
        sys.exit(f"error: {f} exists")
    lang = LANGUAGES.get(str(lang).strip().lower()) if lang else "Chinese"
    if not lang:
        sys.exit('error: --language must be Chinese or English')
    en = lang == "English"
    root.mkdir(parents=True, exist_ok=True)
    doc = defaults(en)
    if en:
        doc["language"] = "English"
    tpl = load_skill(skill) if skill else None
    if tpl:
        if tpl.get("type", "explainer") != "explainer":
            sys.exit(f"error: skill {skill!r} makes {tpl.get('type')} videos, not explainers")
        for k, v in skill_explainer(tpl, en).items():
            doc[k] = {**doc[k], **v} if isinstance(doc.get(k), dict) and isinstance(v, dict) else json.loads(json.dumps(v))
        copy_look_files(Path(tpl["dir"]), root, doc.get("look"), doc.get("music"))
        doc["template"] = tpl["id"]          # the skill's id (the key keeps its old name)
        ratio = ratio or (tpl.get("ratios") or ["9:16"])[0]
    if style:      # another look than the skill's own: a style (the skill's `styles` lists the ones it offers)
        offered = [(tpl or {}).get("explainer", {}).get("style")] + list((tpl or {}).get("styles") or [])
        if tpl and style not in offered:
            print(f"note: skill {tpl['id']} offers {', '.join(x for x in offered if x)}; {style} is used as asked")
        doc["style"] = style
        doc.pop("look", None)                # a skill's own look is drawn over its style: the chosen style replaces it
    if ratio:
        if ratio not in RATIOS:
            sys.exit(f"error: ratio must be one of {', '.join(RATIOS)}")
        w, h = RATIOS[ratio]
    else:
        w, h = (int(x) for x in (size or "1080x1920").lower().split("x"))
    spans = []
    if recording:
        src, heard = from_recording(root, recording, en)
        lines, spans = [x["line"] for x in heard], [x["span"] for x in heard]
        doc["voice"] = {"mode": "recording", "src": src, "loudness": (doc.get("voice") or {}).get("loudness", -14)}
        doc["gap"] = 0            # the speaker's own pauses are inside the spans
    else:
        lines = split_sentences(script.read_text(encoding="utf-8"), en) if script else []
    first = lines[0] if lines else (topic or root.name)
    # a title from the first line: 20 characters, or in English its words up to about 40 characters
    doc.update(schema=SCHEMA, title=title or (re.sub(r"\s+\S*$", "", first[:41]) if en and len(first) > 40 else first[:20]))
    if topic:
        doc["request"] = topic
    doc["canvas"].update(w=w, h=h)
    if speaker and not recording:
        if speaker == V.HOUSE or speaker in V.MINE:      # a cloned voice: its own pace, no instruct
            doc["voice"] = V.house_voice(doc["voice"], speaker)
        doc["voice"]["speaker"] = speaker
    elif not recording:
        doc["voice"] = V.house_voice(doc["voice"])      # the user's own default speaker, when they set one
    doc["shots"] = [{"id": f"s{k:02d}", "line": ln, **({"span": spans[k - 1]} if spans else {}),
                     "layout": "cover" if k == 1 else "photo", "title": "", "image": "", "search": ""}
                    for k, ln in enumerate(lines, 1)]
    save(root, doc)
    empty_project(root, doc)
    if media:
        add_mine(root, doc, media)
        save(root, doc)
        mine_print(root, doc, mine_sheet(root, doc))
    what = f"{len(lines)} shots" if lines else "no shots yet"
    print(f"{f}: {what}" + (f", skill {tpl['id']} (follow {Path(tpl['dir']) / 'SKILL.md'})" if tpl else "")
          + ("; the voice is the recording: fix what was misheard in each line (keep its span), then choose each "
             "shot's layout, text and picture" if recording else (
                 f"; first outline the story in {root / 'story.md'} ({HERE.parent / 'references' / 'story.md'}: the question, "
                 "what pushes back, the ladder, the turns, the ending), then write the lines from it" if not lines and wants_story(doc, tpl)
                 else "; now write the lines and choose each shot's layout, text and picture"))
          + ("; the user's pictures and clips come first: build the shots around them" if doc.get("mine") else ""))


def reframe(src: Path, dst: Path, ratio: str) -> None:
    """The same film in another shape: its lines, voice, pictures, clips, music and look copied into dst with the
    new canvas. Every shot is drawn again for the new frame; the voice is reused (voice/cache), nothing said again."""
    if not (src / "explainer.json").is_file():
        sys.exit(f"error: {src} is not an explainer project (no explainer.json)")
    if (dst / "explainer.json").exists():
        sys.exit(f"error: {dst / 'explainer.json'} exists")
    if ratio not in RATIOS:
        sys.exit(f"error: ratio must be one of {', '.join(RATIOS)}")
    doc = load(src)
    w, h = RATIOS[ratio]
    if (doc["canvas"]["w"], doc["canvas"]["h"]) == (w, h):
        sys.exit(f"error: {src.name} is already {ratio}")
    dst.mkdir(parents=True, exist_ok=True)
    skip = shutil.ignore_patterns("search", ".sheet", "*.part.*")
    for sub in ("media", "voice", "look"):
        if (src / sub).is_dir():
            shutil.copytree(src / sub, dst / sub, ignore=skip, dirs_exist_ok=True)
    for f in look_files(doc.get("look")):       # look files kept elsewhere in the project
        if (src / f).is_file() and not (dst / f).exists():
            (dst / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src / f, dst / f)
    doc["canvas"].update(w=w, h=h)
    for k in ("made_skill", "making"):
        doc.pop(k, None)
    save(dst, doc)
    empty_project(dst, doc)
    tpl = None
    try:
        tpl = load_skill(doc["template"]) if doc.get("template") else None
    except SystemExit:
        pass
    probs = check(dst, doc)
    print(f"{dst / 'explainer.json'}: {src.name} at {ratio} ({w}x{h}), {len(doc.get('shots') or [])} shots; "
          "make it to draw every shot for the new frame (the voice is reused)")
    if tpl and ratio not in (tpl.get("ratios") or []):
        print(f"note: skill {tpl['id']} is written for {', '.join(tpl.get('ratios') or [])}; look at the frames")
    if probs:
        print("to fix first:\n  " + "\n  ".join(probs))


def use(root: Path, skill: str, speaker: str | None = None) -> None:
    """Give a project another skill's look and voice; the shots, lines and pictures stay."""
    doc = load(root)
    tpl = load_skill(skill)
    if tpl.get("type", "explainer") != "explainer":
        sys.exit(f"error: skill {skill!r} makes {tpl.get('type')} videos, not explainers")
    en = english(doc)
    exp, base = skill_explainer(tpl, en), defaults(en)    # an English film stays English: the skill's English settings
    recorded = (doc.get("voice") or {}).get("mode") == "recording"
    for k in ("style", "brand", "theme", "voice", "gap", "subtitles", "look", "sfx"):
        if recorded and k in ("voice", "gap"):     # the user's own voice stays
            continue
        if k in exp:
            v = json.loads(json.dumps(exp[k]))
            doc[k] = {**base[k], **v} if isinstance(base.get(k), dict) and isinstance(v, dict) else v
        elif k in base:
            doc[k] = json.loads(json.dumps(base[k]))
        else:
            doc.pop(k, None)
    if exp.get("music"):   # the skill's music under the voice; a project's own music stays when the skill has none
        doc["music"] = json.loads(json.dumps(exp["music"]))
    if speaker and not recorded:
        if speaker == V.HOUSE or speaker in V.MINE:      # a cloned voice: its own pace, no instruct
            doc["voice"] = V.house_voice(doc["voice"], speaker)
        doc["voice"]["speaker"] = speaker
    elif not recorded:
        doc["voice"] = V.house_voice(doc["voice"])
    copy_look_files(Path(tpl["dir"]), root, doc.get("look"), exp.get("music"))
    doc["template"] = tpl["id"]
    save(root, doc)
    print(f"{root / 'explainer.json'}: now skill {tpl['id']} (style {doc.get('style')}, voice "
          f"{'the recording' if recorded else doc['voice'].get('speaker')}); `explainer.py build` re-voices only lines whose voice changed")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("new"); a.add_argument("project_dir"); a.add_argument("--script")
    a.add_argument("--skill", "--template", dest="skill", help="a skill id or folder"); a.add_argument("--topic"); a.add_argument("--title")
    a.add_argument("--ratio", help="9:16, 16:9, 1:1, 3:4, 4:3 (default: the skill's first, else --size)")
    a.add_argument("--size", help="WxH, e.g. 1080x1920"); a.add_argument("--speaker")
    a.add_argument("--recording", help="the user's own voice (audio or video): the narration, heard into lines")
    a.add_argument("--media", nargs="+", help="the user's own pictures and clips (files or folders): media/mine/")
    a.add_argument("--language", help="the film's language: Chinese (default) or English")
    a.add_argument("--style", help=f"another look than the skill's: {', '.join(STYLES)} (gold 黑金, navy 科技蓝, hand 手写, terminal 终端绿, "
                   "dossier 档案, ink 水墨, glass 玻璃紫, graphite 石墨, lime 荧光绿, night 夜色插画, pixel 像素, chalk 黑板)")
    a = sub.add_parser("mine"); a.add_argument("project_dir"); a.add_argument("files", nargs="*")
    a = sub.add_parser("reframe"); a.add_argument("project_dir"); a.add_argument("to_dir"); a.add_argument("--ratio", required=True)
    sub.add_parser("skills", aliases=["templates"])
    a = sub.add_parser("use"); a.add_argument("project_dir"); a.add_argument("--skill", required=True); a.add_argument("--speaker")
    a = sub.add_parser("pictures"); a.add_argument("project_dir"); a.add_argument("--n", type=int, default=6)
    a.add_argument("--provider", default="auto", choices=["auto", "pexels", "wikimedia"]); a.add_argument("--only")
    a.add_argument("--videos", action="store_true", help="moving clips instead of pictures (a shot's own picture only)")
    a = sub.add_parser("pick"); a.add_argument("project_dir"); a.add_argument("picks", nargs="+")
    a = sub.add_parser("music"); a.add_argument("project_dir"); a.add_argument("query", nargs="?")
    a.add_argument("--n", type=int, default=6); a.add_argument("--pick", type=int)
    for c in ("check", "voice", "render", "build", "still", "plan"):
        b = sub.add_parser(c); b.add_argument("project_dir")
        if c in ("voice", "build"):
            b.add_argument("--via")
        if c in ("render", "build"):
            b.add_argument("--only"); b.add_argument("--jobs", type=int, default=2)
        if c == "still":
            b.add_argument("shot"); b.add_argument("--at", help="seconds into the shot, or words of its line: the picture as they are said")
        if c == "plan":
            b.add_argument("--draft", action="store_true", help="the stills, the sheets and the opening, no card yet")
    a = sub.add_parser("qa", help="measure the text of the shots drawn before the check (render/qa.json)")
    a.add_argument("project_dir"); a.add_argument("--only", help="measure these shots again")
    a = sub.add_parser("apply-plan", help="write the user's edits on the plan card into explainer.json")
    a.add_argument("project_dir"); a.add_argument("card", nargs="?"); a.add_argument("--force", action="store_true")
    a = sub.add_parser("review", help="a verdict per picked picture: s03=ok s05=alt:2 s07=search:WORDS s09=cut:0.3,0.4")
    a.add_argument("project_dir"); a.add_argument("verdicts", nargs="*")
    args = p.parse_args()
    if args.cmd in ("skills", "templates"):
        for t in K.all_skills():
            print(f"{t['id']:15} {t.get('type', 'explainer'):9} {t['origin']:8} {t['name']}  — {t.get('tagline', '')}")
        return
    root = Path(args.project_dir).resolve()
    if args.cmd == "new":
        if not (args.script or args.topic or args.skill or args.title or args.recording or args.media):
            sys.exit("error: give --script, --topic, --recording, --media, --skill or --title")
        new(root, Path(args.script) if args.script else None, args.size, args.speaker, args.skill, args.topic,
            args.ratio, args.title, Path(args.recording).resolve() if args.recording else None,
            [Path(x).resolve() for x in args.media or []], args.language, args.style)
        return
    if args.cmd == "use":
        use(root, args.skill, args.speaker)
        return
    if args.cmd == "reframe":
        reframe(root, Path(args.to_dir).resolve(), args.ratio)
        return
    doc = load(root)
    if args.cmd == "mine":
        if args.files:
            added = add_mine(root, doc, [Path(x).resolve() for x in args.files])
            save(root, doc)
            print(f"added {len(added)}")
        mine_print(root, doc, mine_sheet(root, doc))
        return
    if args.cmd == "pictures":
        pictures(root, doc, args.n, args.provider, set(args.only.split(",")) if args.only else None, args.videos)
        return
    if args.cmd == "pick":
        pick(root, doc, args.picks)
        return
    if args.cmd == "music":
        if args.pick is not None:
            music_pick(root, doc, args.pick)
        elif args.query:
            music_search(root, args.query, args.n)
        else:
            sys.exit("error: give a QUERY to search, or --pick N")
        return
    if args.cmd == "still":
        at = args.at
        if at is not None and not re.fullmatch(r"\d+(\.\d+)?", at):
            s = next((x for x in doc["shots"] if x["id"] == args.shot), None) or sys.exit(f"error: no shot {args.shot}")
            dur, a = shot_timing(doc, s, line_audio(root))
            at = CLIP.when(doc, s, heard_of(root, a), dur, at)
            if at is None:
                sys.exit(f"error: shot {args.shot} does not say “{args.at}”")
            at = min(dur - 0.04, at + 0.05)
        print(still(root, doc, args.shot, None if at is None else float(at)))
        return
    if args.cmd == "qa":
        print(qa_summary(qa_measure(root, doc, set(args.only.split(",")) if args.only else None)))
        return
    if args.cmd == "apply-plan":
        apply_plan(root, doc, args.card, args.force)
        return
    if args.cmd == "review":
        review(root, doc, args.verdicts)
        return
    probs = check(root, doc)
    if args.cmd == "voice":      # the voice needs only the lines
        probs = [p for p in probs if p in ("no shots", "every shot needs a unique id") or "no line" in p]
    if args.cmd == "check":      # the skill's own checks (skill.json "checks") too: vf plan refuses on them
        probs += skill_problems(root, doc)
    if args.cmd == "plan":       # no card while the skill's checks fail, a picked picture has no verdict, or the
        probs += plan_problems(root, doc)       # user's edits on the last card are not in yet
    if args.cmd == "check" and doc.get("shots"):
        print(film_size(doc) + ("" if probs else ", fine"), flush=True)
    if probs:
        sys.exit("error:\n  " + "\n  ".join(probs))
    if args.cmd == "plan":
        r = plan(root, doc, draft=args.draft)
        print(f"plan: {r['shots']} shots, about {mmss(r['seconds'])}; "
              + (f"card {r['card']} is in the editor's chat" if r["card"] else "a draft, no card yet"))
        if r["qa"]["flagged"]:
            print(qa_summary(r["qa"], f"{PLAN_DIR}/{QA_FILE}", "plan again (vf plan DIR); the stills of {ids} show them"))
        bare = [s["id"] for s in doc["shots"] if not str(s.get("brief", "")).strip()]
        if bare:
            print(f"note: {len(bare)} shots have no `brief`, so the plan reads what they show off the shot; give each shot "
                  "a `brief` (one plain sentence in the user's language: what is on screen and what happens) and plan again")
        print("  storyboard: " + "  ".join(r["sheets"]))
        if r.get("opening"):
            print(f"  the first three seconds: {r['opening']}")
        print(f"  shot list: {r['plan']}")
        fresh = wants_story(doc) and not (root / "review" / "viewer.md").is_file()
        if args.draft or fresh:
            print(f"A script you wrote: have a fresh viewer judge the opening and the storyboard first "
                  f"({HERE.parent / 'references' / 'viewer-review.md'}), into {root / 'review' / 'viewer.md'}; fix what it "
                  "flags and plan again" + ("." if args.draft else " before showing the user."))
            if args.draft:
                return
        print("Show the user the storyboard (the sheets, or the card in the editor) and end your turn. On their yes "
              f"(the card's 开始制作, or yes in words: card.py decide {root} {r['card']} --action confirm --note '…'), "
              "run vf make. On 要改: change explainer.json and run plan again.")
        return
    if args.cmd == "check":
        for p in plan_problems(root, doc):
            if not p.startswith("skill "):
                print(f"note: before the plan: {p}")
        if not (root / "story.md").is_file() and wants_story(doc):
            print(f"note: no story.md: a script you write starts as a story outline ({HERE.parent / 'references' / 'story.md'}); "
                  "write it, run its checks on the lines, and rewrite what fails")
        return
    only = set(args.only.split(",")) if getattr(args, "only", None) else None
    if args.cmd == "voice":
        voice(root, doc, args.via)
    if args.cmd in ("render", "build"):
        try:
            rendered = build(root, doc, args.via, only, args.jobs) if args.cmd == "build" else render(root, doc, only, args.jobs)
        except RuntimeError as e:
            sys.exit(f"error: {e}")
        if args.cmd == "build":
            write_project(root, doc, rendered, args.jobs)


if __name__ == "__main__":
    main()
