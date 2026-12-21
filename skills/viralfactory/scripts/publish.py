#!/usr/bin/env python3
"""publish: a finished film into a package ready to post (DIR/publish/).

  publish.py DIR [--only post,covers,srt,audio]

Needs DIR/final.mp4 (vf.py make, or 导出 in the editor) and DIR/publish.json, the post's words, which the agent
writes: without it the command prints what to write and a skeleton, and stops (exit 2).

DIR/publish/ then holds:
  post.md, post.txt       5 titles (the one on the cover marked), the description, the hashtags, the credits
  cover-N-3x4.jpg         3 cover candidates at 1080x1440, each also in the film's own shape
  cover-N-9x16.jpg / cover-N-16x9.jpg
  covers.jpg              every candidate on one sheet, to pick from
  covers.json             which shot and moment each candidate came from
  subtitles.srt           the subtitles, timed as the export drew them (project.json, laid out as export lays it)
  no-music.mp4            the same picture with the voice (and sound effects) but no music, for a platform's own
                          music; a film without a voice gets no-audio.mp4 (the picture alone) instead
  cite.md                 where every picture, clip and piece of music came from, shot by shot (also DIR/cite.md)
  README.txt              what each file is (Chinese), and the reminder to declare AI-generated content

publish.json:
  {"titles": [5 titles], "cover": 1, "cover_text": "optional, the cover's words: \\n breaks, **word** coloured",
   "description": "2-4 sentences ending with a question", "tags": ["#tag", …3-8],
   "cover_shots": ["s05", "s09@2.0"] (optional: shots for the covers; @S: that moment of the shot, a frame),
   "accent": "#FFD23F" (optional: the colour of **words** on the covers)}

The video is never rendered again: the version without music copies final.mp4's picture and mixes the sound from
project.json exactly as the export placed it; covers come from the shots' own pictures or a frame of their render.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import _compat as C  # noqa: E402
import project as P  # noqa: E402
from _media import THREADS, need  # noqa: E402

try:
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
except ImportError:      # covers are then drawn by ffmpeg (plainer: no coloured words)
    Image = None

try:
    import explainer as X
except Exception:        # a recast project, or explainer.py mid-edit: no shots' pictures, no credits
    X = None

OUT = "publish"
STAMP = ".made.json"
PARTS = ("post", "covers", "srt", "audio")
N_TITLES = 5
TITLE_MAX = {"zh": 20, "en": 70}            # characters per title
COVER_TEXT_MAX = {"zh": 20, "en": 60}
DESC_SENTENCES = (2, 4)
DESC_MAX = {"zh": 300, "en": 700}
TAGS = (3, 8)
TAG_MAX = 20
N_COVERS = 3
COVER_34 = (1080, 1440)
ACCENT = "#FFD23F"
TEXTY = {"chart", "line", "table", "steps", "list", "timeline", "tier", "compare", "grid", "banner", "qa", "route",
         "map", "end", "quote"}      # layouts that are mostly words or a diagram: weak cover pictures
MAX_GRABS = 30                       # frames looked at when picking covers (shots spread over the film)
PLACEHOLDER = "…"


def count(text: str, lang: str) -> float:
    """A title's length as the limits mean it: in Chinese a letter, digit or space is half a character."""
    return float(len(text)) if lang == "en" else sum(0.5 if ord(c) < 0x2E80 else 1.0 for c in text)


def ff(args: list[str]) -> None:
    nice = ["nice", "-n", "19"] if shutil.which("nice") else []
    r = subprocess.run([*nice, need("ffmpeg"), "-nostdin", *THREADS, "-hide_banner", "-loglevel", "error", "-y", *args],
                       capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"ffmpeg failed: {r.stderr.strip()[-1200:]}")


def ff_err(args: list[str]) -> str:
    nice = ["nice", "-n", "19"] if shutil.which("nice") else []
    return subprocess.run([*nice, need("ffmpeg"), "-nostdin", *THREADS, "-hide_banner", "-nostats", *args],
                          capture_output=True, text=True).stderr


def duration(path: Path) -> float:
    r = subprocess.run([need("ffprobe"), "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def state(root: Path) -> str | None:
    """For vf.py status: None (no final.mp4), "none" (not published), "done", or "stale" (final.mp4 changed since)."""
    fin = root / "final.mp4"
    if not fin.is_file():
        return None
    try:
        made = json.loads((root / OUT / STAMP).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "none"
    s = fin.stat()
    return "done" if made.get("final") == [s.st_size, int(s.st_mtime)] else "stale"


# ---------------------------------------------------------------- the film

def load_film(root: Path) -> dict:
    """What publishing needs: project.json laid out as export lays it, explainer.json when there is one."""
    doc = P.relayout(json.loads((root / "project.json").read_text(encoding="utf-8")))
    exp = None
    if (root / "explainer.json").is_file():
        exp = X.load(root) if X else json.loads((root / "explainer.json").read_text(encoding="utf-8"))
    lang = "en" if (exp or {}).get("language") == "English" else "zh"
    st = doc["settings"]
    return {"root": root, "doc": doc, "exp": exp, "lang": lang, "W": int(st["width"]), "H": int(st["height"]),
            "fps": Fraction(st["fps"]), "total": P.total_duration(doc),
            "title": (exp or {}).get("title") or doc.get("name") or root.name}


def shots(film: dict) -> list[dict]:
    """Every shot on the main track: its id, where it is in the film, its render, and its explainer entry."""
    doc, root = film["doc"], film["root"]
    by_id = {s["id"]: s for s in ((film["exp"] or {}).get("shots") or [])}
    out = []
    for el in doc["tracks"]["main"]["elements"]:
        sid = (el.get("origin") or {}).get("shot") or el.get("id")
        m = doc["media"].get(el.get("mediaId")) or {}
        out.append({"id": sid, "start": float(el["startTime"]), "dur": float(el["duration"]),
                    "trim": float(el.get("trimStart", 0)), "path": root / m["path"] if m.get("path") else None,
                    "kind": m.get("kind"), "shot": by_id.get(sid) or {}})
    return out


def voiced(film: dict) -> bool:
    exp = film["exp"]
    if exp is not None:
        return not ((exp.get("voice") or {}).get("off") is True or exp.get("song"))
    doc = film["doc"]       # not an explainer: the main track's own sound is the voice
    main = doc["tracks"]["main"]
    return not main.get("muted") and any((doc["media"].get(e["mediaId"]) or {}).get("hasAudio") for e in main["elements"])


def is_music(tr: dict, el: dict) -> bool:
    return el.get("auto") == "music" or tr.get("id") == "music"


# ---------------------------------------------------------------- publish.json

def visible(text: str) -> str:
    return text.replace("**", "").replace("\n", "")


def sentences(text: str, lang: str) -> list[str]:
    pat = r"[^。！？!?…]+[。！？!?…]+|[^。！？!?…]+$" if lang == "zh" else r"[^.!?…]+[.!?…]+|[^.!?…]+$"
    return [s for s in (x.strip() for x in re.findall(pat, text.strip())) if s.strip("。！？!?….\"”」 ")]


def skeleton(lang: str) -> dict:
    return {"titles": [PLACEHOLDER] * N_TITLES, "cover": 1, "cover_text": PLACEHOLDER, "description": PLACEHOLDER,
            "tags": ["#" + PLACEHOLDER] * 4, "cover_shots": []}


def instructions(film: dict) -> str:
    root, lang = film["root"], film["lang"]
    hook = next((s["shot"].get("line") for s in shots(film) if s["shot"].get("line")), "")
    n = len(film["doc"]["tracks"]["main"]["elements"])
    where = "Chinese" if lang == "zh" else "English (the film's language)"
    tmax = TITLE_MAX[lang]
    unit = "characters"
    ex_title = "你以为章鱼只有一颗心？它有三颗" if lang == "zh" else "Your heart is one. An octopus has three."
    return "\n".join([
        f"publish.json is missing: write {root / 'publish.json'} (the post's words), then run vf.py publish {root} again.",
        "",
        f"Write it in {where}, from the film's own script (explainer.json lines), nothing the film does not say:",
        f"  titles       {N_TITLES} candidate titles, each at most {tmax} {unit}. Build each on the film's most counter-",
        "               intuitive fact, a conflict, or speak to 你 (a surprising number, 你以为…其实…, a question the",
        f"               film answers). Five different angles, not one title reworded. e.g. \"{ex_title}\"",
        f"  cover        which title goes on the cover (1-{N_TITLES})",
        f"  cover_text   optional: that title as the cover shows it, at most {COVER_TEXT_MAX[lang]} {unit}, \\n where a line",
        "               breaks, **word** for the one or two words in the accent colour (default: the title as is)",
        f"  description  the 简介: {DESC_SENTENCES[0]}-{DESC_SENTENCES[1]} sentences: what the viewer finds out, then a "
        "question that invites a",
        "               comment (they answer from their own life: 你家…？你猜…？), ending with ？",
        f"  tags         {TAGS[0]}-{TAGS[1]} hashtags: one or two broad (#冷知识 #科普), the rest about this film's subject",
        "  cover_shots  optional: up to 3 shots for the cover pictures (\"s05\", or \"s05@2.0\": the frame 2.0 s into it);",
        "               default: the strongest pictures (big, colourful, few words), the hook shot favoured",
        "",
        f"The film: 「{film['title']}」, {n} shots, {film['total']:.0f} s" + (f"; its first line: {hook}" if hook else ""),
        "",
        json.dumps(skeleton(lang), ensure_ascii=False, indent=1),
    ])


def validate(pj: dict, film: dict) -> tuple[dict, list[str]]:
    """The post's words checked and tidied (tags with one #), and every problem in plain words."""
    lang, errs = film["lang"], []
    if not isinstance(pj, dict):
        return {}, ["publish.json must be a JSON object"]
    if PLACEHOLDER in json.dumps(pj, ensure_ascii=False):
        errs.append(f"still has the skeleton's {PLACEHOLDER}: write every field (or remove cover_text to use the title)")
    titles = pj.get("titles")
    if not isinstance(titles, list) or len(titles) != N_TITLES or not all(isinstance(t, str) and t.strip() for t in titles):
        errs.append(f"titles: exactly {N_TITLES} non-empty titles")
        titles = [t for t in (titles or []) if isinstance(t, str)] if isinstance(titles, list) else []
    titles = [t.strip() for t in titles]
    for i, t in enumerate(titles, 1):
        if count(t, lang) > TITLE_MAX[lang]:
            errs.append(f"titles[{i}] is {count(t, lang):g} characters long, at most {TITLE_MAX[lang]}: {t}")
    if len(set(titles)) < len(titles):
        errs.append("titles: two are the same; give five different angles")
    cover = pj.get("cover")
    if not isinstance(cover, int) or isinstance(cover, bool) or not 1 <= cover <= max(1, len(titles)):
        errs.append(f"cover: the number (1-{N_TITLES}) of the title that goes on the cover")
        cover = 1
    ct = pj.get("cover_text")
    if ct is not None:
        if not isinstance(ct, str) or not visible(ct).strip():
            errs.append("cover_text: the cover's words as a string (or leave it out)")
            ct = None
        else:
            if count(visible(ct), lang) > COVER_TEXT_MAX[lang]:
                errs.append(f"cover_text is {count(visible(ct), lang):g} characters long, at most {COVER_TEXT_MAX[lang]}")
            if ct.count("\n") > 2:
                errs.append("cover_text: at most 3 lines")
            if ct.count("**") % 2:
                errs.append("cover_text: a ** without its pair")
    desc = pj.get("description")
    if not isinstance(desc, str) or not desc.strip():
        errs.append("description: the 简介, 2-4 sentences ending with a question")
        desc = ""
    desc = desc.strip()
    if desc:
        n = len(sentences(desc, lang))
        if not DESC_SENTENCES[0] <= n <= DESC_SENTENCES[1]:
            errs.append(f"description: {n} sentences, write {DESC_SENTENCES[0]}-{DESC_SENTENCES[1]}")
        if not desc.endswith(("？", "?")):
            errs.append("description: end it with a question that invites comments (？)")
        if len(desc) > DESC_MAX[lang]:
            errs.append(f"description: {len(desc)} characters, keep it under {DESC_MAX[lang]}")
    tags = pj.get("tags")
    if not isinstance(tags, list) or not all(isinstance(t, str) and t.strip("# ") for t in tags):
        errs.append(f"tags: a list of {TAGS[0]}-{TAGS[1]} hashtags")
        tags = []
    tags = list(dict.fromkeys("#" + t.strip().lstrip("#").strip() for t in tags))
    if tags and not TAGS[0] <= len(tags) <= TAGS[1]:
        errs.append(f"tags: {len(tags)} different ones, give {TAGS[0]}-{TAGS[1]}")
    for t in tags:
        if re.search(r"\s", t) or len(t) > TAG_MAX + 1:
            errs.append(f"tags: {t} must be one word without spaces, at most {TAG_MAX} characters")
    ids = {s["id"] for s in shots(film)}
    picks = []
    for c in pj.get("cover_shots") or []:
        m = re.fullmatch(r"\s*([\w-]+)(?:@(\d+(?:\.\d+)?))?\s*", str(c))
        if not m or m.group(1) not in ids:
            errs.append(f"cover_shots: {c} is not a shot of the film (s01…, or s05@2.0)")
        else:
            picks.append((m.group(1), float(m.group(2)) if m.group(2) else None))
    if len(picks) > N_COVERS:
        errs.append(f"cover_shots: at most {N_COVERS}")
    accent = pj.get("accent") or ACCENT
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", str(accent)):
        errs.append("accent: a colour like #FFD23F")
        accent = ACCENT
    return {"titles": titles, "cover": cover, "cover_text": ct or (titles[cover - 1] if titles else ""),
            "description": desc, "tags": tags, "cover_shots": picks[:N_COVERS], "accent": accent}, errs


# ---------------------------------------------------------------- post.md / post.txt

def credits(film: dict) -> list[str]:
    if film["exp"] is not None and X:
        try:
            return X.credits(film["exp"])
        except Exception:
            return []
    return []


def write_post(film: dict, pj: dict, out: Path) -> None:
    zh = film["lang"] == "zh"
    cr = credits(film)
    tags = " ".join(pj["tags"])
    star = "  ← 封面" if zh else "  <- on the cover"
    md = [f"# {'发布文案' if zh else 'Post'}：{film['title']}", "",
          f"## {'标题（5 选 1，推荐用封面上那个）' if zh else 'Titles (pick one; the cover one is suggested)'}", ""]
    md += [f"{i}. {t}{star if i == pj['cover'] else ''}" for i, t in enumerate(pj["titles"], 1)]
    md += ["", f"## {'简介' if zh else 'Description'}", "", pj["description"], "", tags, ""]
    if cr:
        md += [f"## {'素材署名（CC 协议要求：贴在简介末尾或置顶评论）' if zh else 'Credits (the licences ask for them)'}", ""]
        md += [f"- {c}" for c in cr] + [""]
    md += [f"## {'发布时' if zh else 'When posting'}", ""]
    md += (["- 勾选平台的「AI 生成内容」/「作者声明：内容由 AI 生成」", "- 封面：在 covers.jpg 里挑一张（cover-N-3x4.jpg 或同视频比例那张）",
            "- 想换平台热门音乐：用 " + ("no-music.mp4" if (out / "no-music.mp4").exists() else "no-audio.mp4" if (out / "no-audio.mp4").exists()
                                  else "final.mp4") + "，再在平台里加 BGM"] if zh else
           ["- Tick the platform's \"AI-generated content\" declaration", "- Cover: pick one from covers.jpg"])
    (out / "post.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    txt = [f"{'标题' if zh else 'Title'}：{pj['titles'][pj['cover'] - 1]}", "",
           f"{'备选标题' if zh else 'Other titles'}：", *[t for i, t in enumerate(pj["titles"], 1) if i != pj["cover"]], "",
           f"{'简介' if zh else 'Description'}：", pj["description"], tags]
    if cr:
        txt += ["", f"{'素材' if zh else 'Credits'}：" + "；".join(cr)]
    (out / "post.txt").write_text("\n".join(txt) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- subtitles.srt

def srt_time(t: float) -> str:
    ms = max(0, round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def subtitle_cues(film: dict) -> list[tuple[float, float, str]]:
    """The subtitles export draws: project.json's overlay texts marked subtitle, at their laid-out times, as written."""
    cues = []
    for tr in film["doc"]["tracks"].get("overlay", []):
        if tr.get("hidden"):
            continue
        for el in tr.get("elements", []):
            if el.get("auto") == "subtitle" and str(el.get("text", "")).strip():
                t0 = float(el["startTime"])
                t1 = min(film["total"], t0 + float(el["duration"]))
                if t1 > t0:
                    cues.append((t0, t1, el["text"].strip()))
    return sorted(cues)


def write_srt(cues, path: Path) -> None:
    rows = [f"{i}\n{srt_time(a)} --> {srt_time(b)}\n{t}\n" for i, (a, b, t) in enumerate(cues, 1)]
    path.write_text("\n".join(rows), encoding="utf-8")


# ---------------------------------------------------------------- the version without music

def mix_without_music(film: dict, final: Path, out: Path, tmp: Path) -> None:
    """final.mp4's picture as it is, and the sound export mixed minus the music: the same parts, at the same places,
    volumes and fades (project.py export), brought to the same loudness."""
    doc, root, total = film["doc"], film["root"], film["total"]
    inputs, parts = [], []

    def add(args: list[str]) -> int:
        inputs.extend(args)
        return sum(1 for a in inputs if a == "-i") - 1
    main = doc["tracks"]["main"]
    for el in main["elements"]:
        m = doc["media"][el["mediaId"]]
        if m["kind"] != "image" and not main.get("muted") and m.get("hasAudio") and float(el.get("volume", 1)) > 0:
            i = add(["-ss", f"{float(el['trimStart']):.6f}", "-t", f"{float(el['duration']) + 0.5:.6f}", "-i", str(root / m["path"])])
            parts.append((i, float(el["startTime"]), float(el["duration"]), float(el.get("volume", 1)), 0.0, 0.0))
    for tr in doc["tracks"].get("audio", []):
        if tr.get("muted"):
            continue
        for el in tr.get("elements", []):
            vol = float(el.get("volume", 1))
            if is_music(tr, el) or vol <= 0 or float(el["startTime"]) >= total:
                continue
            i = add(["-ss", f"{float(el['trimStart']):.6f}", "-t", f"{float(el['duration']):.6f}", "-i",
                     str(root / doc["media"][el["mediaId"]]["path"])])
            parts.append((i, float(el["startTime"]), float(el["duration"]), vol,
                          float(el.get("fadeIn") or 0), float(el.get("fadeOut") or 0)))
    chains, labels = [], []
    for k, (i, start, dur, vol, fade_in, fade_out) in enumerate(parts):
        end = max(0.0, min(dur, total - start))
        fades = (f",afade=t=in:st=0:d={min(fade_in, end):.3f}" if fade_in > 0 else "") + \
                (f",afade=t=out:st={max(0.0, end - fade_out):.3f}:d={min(fade_out, end):.3f}" if fade_out > 0 else "")
        chains.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{dur:.6f},"
                      f"asetpts=PTS-STARTPTS{fades},volume={vol:.3f},adelay=delays={round(start * 1000)}:all=1[a{k}]")
        labels.append(f"[a{k}]")
    chains.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0:duration=longest,"
                  f"apad=whole_dur={total:.6f},atrim=0:{total:.6f}[aout]")   # a bare apad before atrim can spin forever (ffmpeg 7.1)
    graph = tmp / "mix.txt"
    graph.write_text(";\n".join(chains), encoding="utf-8")
    wav = tmp / "voice.wav"
    ff([*inputs, "-filter_complex_script", str(graph), "-map", "[aout]", "-c:a", "pcm_s16le", str(wav)])
    target = (doc.get("export") or {}).get("loudness", P.LOUDNESS)
    af = "anull"
    if target is not False and target is not None:      # export's two-pass loudnorm, one gain where the peaks allow
        err = ff_err(["-i", str(wav), "-af", f"loudnorm=I={float(target):g}:TP=-1.5:LRA=20:print_format=json", "-f", "null", "-"])
        m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", err)
        got = json.loads(m.group(0)) if m else None
        if got and -70 < float(got["input_i"]) < 0:
            af = (f"loudnorm=I={float(target):g}:TP=-1.5:LRA=20:measured_I={got['input_i']}:measured_TP={got['input_tp']}:"
                  f"measured_LRA={got['input_lra']}:measured_thresh={got['input_thresh']}:offset={got['target_offset']}:"
                  "linear=true,aresample=48000")
    part = out.with_name(out.stem + ".part.mp4")
    ff(["-i", str(final), "-i", str(wav), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-af", af, "-c:a", "aac",
        "-b:a", "192k", "-t", f"{total:.6f}", "-metadata", f"comment={P.AIGC_COMMENT}", "-movflags", "+faststart", str(part)])
    os.replace(part, out)


def picture_only(final: Path, out: Path) -> None:
    part = out.with_name(out.stem + ".part.mp4")
    ff(["-i", str(final), "-map", "0:v:0", "-c:v", "copy", "-an", "-metadata", f"comment={P.AIGC_COMMENT}",
        "-movflags", "+faststart", str(part)])
    os.replace(part, out)


# ---------------------------------------------------------------- covers: which pictures

def cover_source(film: dict, s: dict, at: float | None) -> dict:
    """Where a shot's cover picture comes from: the picture the shot shows (no words drawn on it) when it is big
    enough and no moment was named, else a frame of the shot's render (its layout's words, no subtitles), else of
    final.mp4."""
    root = film["root"]
    img = s["shot"].get("image")
    if at is None and img and Image is not None and (root / img).suffix.lower() in P.IMAGE_EXT and (root / img).is_file():
        try:
            with Image.open(root / img) as im:
                if min(im.size) >= 0.6 * min(film["W"], film["H"]):
                    return {"shot": s["id"], "from": "picture", "path": root / img, "t": None,
                            "focus": s["shot"].get("focus")}
        except OSError:
            pass
    off = min(max(0.0, at if at is not None else 0.6 * s["dur"]), max(0.0, s["dur"] - 0.05))
    if s["path"] and s["path"].is_file() and s["kind"] == "image":
        return {"shot": s["id"], "from": "picture", "path": s["path"], "t": None, "focus": None}
    if s["path"] and s["path"].is_file() and s["kind"] == "video":
        return {"shot": s["id"], "from": "frame", "path": s["path"], "t": s["trim"] + off, "focus": None}
    return {"shot": s["id"], "from": "frame", "path": root / "final.mp4", "t": s["start"] + off, "focus": None}


def fetch(src: dict, tmp: Path) -> Path:
    """The source as a still file (a frame grabbed once)."""
    if src["from"] == "picture":
        return src["path"]
    f = tmp / f"grab-{src['shot']}-{src['t']:.2f}.jpg"
    if not f.exists():
        ff(["-ss", f"{src['t']:.3f}", "-i", str(src["path"]), "-frames:v", "1", "-q:v", "2", str(f)])
    return f


def pixels(im) -> list:
    return list(im.get_flattened_data() if hasattr(im, "get_flattened_data") else im.getdata())


def look(im) -> tuple[float, object]:
    """How strong a picture is as a cover (colour, contrast, detail; too dark or too bright loses), and a tiny grey
    copy to tell near-same pictures apart."""
    sm = im.convert("RGB").resize((96, max(1, round(96 * im.height / im.width))))
    px = pixels(sm)
    rg = [r - g for r, g, b in px]
    yb = [(r + g) / 2 - b for r, g, b in px]

    def ms(v):
        m = sum(v) / len(v)
        return m, (sum((x - m) ** 2 for x in v) / len(v)) ** 0.5
    (mrg, srg), (myb, syb) = ms(rg), ms(yb)
    colour = ((srg ** 2 + syb ** 2) ** 0.5 + 0.3 * (mrg ** 2 + myb ** 2) ** 0.5) / 60
    grey = sm.convert("L")
    gm, gs = ms(pixels(grey))
    edges = pixels(grey.filter(ImageFilter.FIND_EDGES))
    detail = sum(edges) / len(edges) / 40
    score = 0.4 * min(colour, 1.5) / 1.5 + 0.3 * min(gs / 64, 1.0) + 0.3 * min(detail, 1.5) / 1.5 \
        - (0.3 if gm < 35 or gm > 225 else 0)       # 0-1: the picture-only bonuses of pick_covers weigh against it
    return score, grey.resize((16, 16))


def same(a, b) -> bool:
    pa, pb = pixels(a), pixels(b)
    return sum(abs(x - y) for x, y in zip(pa, pb)) / len(pa) < 12


def pick_covers(film: dict, pj: dict, tmp: Path) -> list[dict]:
    """The cover pictures: the shots publish.json names, then the strongest of the rest (different pictures)."""
    all_shots = shots(film)
    by_id = {s["id"]: s for s in all_shots}
    chosen = [cover_source(film, by_id[sid], at) for sid, at in pj["cover_shots"]]
    if len(chosen) >= N_COVERS:
        return chosen[:N_COVERS]
    named = {c["shot"] for c in chosen}
    pool = [s for s in all_shots if s["id"] not in named]
    if len(pool) > MAX_GRABS:            # spread the frames looked at over the film, keeping the hook shot
        step = len(pool) / MAX_GRABS
        pool = [pool[int(i * step)] for i in range(MAX_GRABS)]
    first, last = all_shots[0]["id"], all_shots[-1]["id"]
    scored = []
    for s in pool:
        src = cover_source(film, s, None)
        lay = s["shot"].get("layout")
        bonus = (0.25 if src["from"] == "picture" else 0) + (0.15 if s["id"] == first else 0) \
            - (0.4 if lay in TEXTY else 0) - (0.15 if s["id"] == last and len(all_shots) > 3 else 0)
        if Image is None:
            scored.append((bonus, src, None, s))
            continue
        try:
            with Image.open(fetch(src, tmp)) as im:
                sc, thumb = look(im)
        except (OSError, RuntimeError):
            continue
        scored.append((sc + bonus, src, thumb, s))
    scored.sort(key=lambda r: -r[0])     # without Pillow only the bonuses count: pictures first, words last
    thumbs = []
    for c in chosen:
        if Image is not None:
            try:
                with Image.open(fetch(c, tmp)) as im:
                    thumbs.append(look(im)[1])
            except (OSError, RuntimeError):
                pass
    paths = {str(c["path"]) for c in chosen if c["from"] == "picture"}
    for sc, src, thumb, s in scored:
        if len(chosen) >= N_COVERS:
            break
        if src["from"] == "picture" and str(src["path"]) in paths:
            continue
        if thumb is not None and any(same(thumb, t) for t in thumbs):
            continue
        chosen.append(src)
        if thumb is not None:
            thumbs.append(thumb)
        if src["from"] == "picture":
            paths.add(str(src["path"]))
    for s in all_shots:            # a film of near-same pictures: fill up with the remaining shots in order
        if len(chosen) >= N_COVERS:
            break
        if s["id"] not in {c["shot"] for c in chosen}:
            chosen.append(cover_source(film, s, None))
    return chosen


# ---------------------------------------------------------------- covers: drawing (Pillow)

STYLES = ("glow", "band", "sticker")
# where each style puts the middle of its words, a share of the height (tall covers; wide ones): a 9:16 cover keeps
# them inside its middle 3:4, which a profile grid shows, and above the bottom fifth the app's buttons cover
PLACE = {"glow": (0.30, 0.70), "band": (0.66, 0.78), "sticker": (0.42, 0.32)}


def font_path() -> str | None:
    f = C.font_file("Noto Sans CJK SC", True)
    if f and Path(f).is_file():
        return f
    if shutil.which("fc-match"):
        hit = subprocess.run(["fc-match", "-f", "%{file}", "Noto Sans CJK SC:bold"], capture_output=True, text=True).stdout.strip()
        return hit or None
    return None


def load_font(size: int):
    f = font_path()
    try:
        return ImageFont.truetype(f, size) if f else ImageFont.load_default(size)
    except OSError:
        return ImageFont.load_default(size)


def runs(text: str) -> list[list[tuple[str, bool]]]:
    """Lines of (words, coloured) runs from text with \\n breaks and **coloured** words."""
    out, hl = [], False
    for line in text.split("\n"):
        cur = []
        for i, piece in enumerate(line.split("**")):
            if i:
                hl = not hl
            if piece:
                cur.append((piece, hl))
        out.append(cur)
    return [ln for ln in out if ln]


def wrap(text: str, per_line: int, lang: str) -> str:
    """Break a cover title without breaks of its own into 2 (or 3) even lines, after punctuation where it can."""
    if "\n" in text or len(visible(text)) <= per_line:
        return text
    chars, hl, flags = [], False, []
    for i, piece in enumerate(text.split("**")):
        if i:
            hl = not hl
        for ch in piece:
            chars.append(ch)
            flags.append(hl)
    n = len(chars)
    k = 3 if n > per_line * 2 else 2
    if lang == "en":
        words, lines, cur = "".join(chars).split(" "), [], ""
        target = n / k
        for w in words:
            if cur and len(cur) + 1 + len(w) > max(target, per_line):
                lines.append(cur)
                cur = w
            else:
                cur = f"{cur} {w}".strip()
        lines.append(cur)
        return "\n".join(lines) if "**" not in text else text
    cuts, prev = [], 0
    for j in range(1, k):
        ideal = round(n * j / k)
        best = min(range(max(prev + 1, ideal - 4), min(n - 1, ideal + 4) + 1),
                   key=lambda c: abs(c - ideal) + (0 if chars[c - 1] in "，、：；？！,:;?! " else 4)
                   + (6 if chars[c] in "，、。：；？！,.:;?!%）」" else 0)
                   + (6 if (chars[c - 1].isascii() and chars[c - 1].isalnum() and chars[c].isascii() and chars[c].isalnum())
                      else 0))
        cuts.append(best)
        prev = best
    out, last_hl = "", False
    for idx, ch in enumerate(chars):
        if flags[idx] != last_hl:
            out += "**"
            last_hl = flags[idx]
        if idx in cuts:
            if last_hl:
                out += "**"
            out = out.rstrip("，、 ") + "\n" + ("**" if last_hl else "")
        out += ch
    return out + ("**" if last_hl else "")


def crop_to(im, W: int, H: int, focus=None):
    """The picture cut to W:H around where its detail is (or the shot's focus), then sized to W x H."""
    im = im.convert("RGB")
    w, h = im.size
    if w / h > W / H:          # too wide: choose the columns
        cw, ch = round(h * W / H), h
    else:
        cw, ch = w, round(w * H / W)
    small = im.convert("L").resize((120, max(1, round(120 * h / w)))).filter(ImageFilter.FIND_EDGES)
    sw, sh = small.size
    px = small.load()
    if cw < w:
        prof = [sum(px[x, y] for y in range(sh)) for x in range(sw)]
        win = max(1, round(sw * cw / w))
        best = max(range(sw - win + 1), key=lambda a: sum(prof[a:a + win]))
        centre = (best + win / 2) / sw
        centre = 0.6 * centre + 0.4 * 0.5 if not focus else float(focus[0])
        x0 = min(max(0, round(centre * w - cw / 2)), w - cw)
        box = (x0, 0, x0 + cw, ch)
    else:
        prof = [sum(px[x, y] for x in range(sw)) for y in range(sh)]
        win = max(1, round(sh * ch / h))
        best = max(range(sh - win + 1), key=lambda a: sum(prof[a:a + win]))
        centre = (best + win / 2) / sh
        centre = 0.6 * centre + 0.4 * 0.45 if not focus else float(focus[1])
        y0 = min(max(0, round(centre * h - ch / 2)), h - ch)
        box = (0, y0, cw, y0 + ch)
    return im.crop(box).resize((W, H), Image.LANCZOS)


def rgb(c: str) -> tuple[int, int, int]:
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def draw_cover(base, text: str, style: str, accent: str, lang: str, frame: bool = False):
    """The cover's words on the picture in one of STYLES. `frame`: the picture is a frame of a drawn shot, which has
    words of its own: the glow behind the cover's words is darker so those stay in the background."""
    W, H = base.size
    tall = H > W
    per_line = (10 if tall else 13) if lang == "zh" else (16 if tall else 22)
    lines = runs(wrap(text, per_line, lang))
    short = min(W, H)
    size = round(short * (0.15 if tall else 0.16))
    maxw = W * (0.86 if tall else 0.80)
    while True:
        font = load_font(size)
        stroke = max(2, round(size * (0.09 if style == "glow" else 0.0)))
        widths = [sum(font.getlength(t) for t, _ in ln) for ln in lines]
        if max(widths) + 2 * stroke + (size * 0.6 if style == "sticker" else 0) <= maxw or size <= short * 0.05:
            break
        size -= 4
    lh = round(size * (1.34 if style == "sticker" else 1.24))
    block = lh * len(lines)
    cy = PLACE[style][0 if tall else 1] * H
    top = round(min(max(cy - block / 2, H * 0.08), H * 0.92 - block))
    img = base.convert("RGBA")
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    acc = rgb(accent)
    if style == "glow":        # a soft dark fall-off behind the words
        pad = size * 1.1
        y0, y1 = max(0, round(top - pad)), min(H, round(top + block + pad))
        grad = Image.new("L", (1, y1 - y0))
        for y in range(y1 - y0):
            u = 1 - abs((y + 0.5) / (y1 - y0) * 2 - 1)
            grad.putpixel((0, y), round((215 if frame else 170) * min(1.0, u * 1.8)))
        layer.paste((0, 0, 0, 255), (0, y0, W, y1), grad.resize((W, y1 - y0)))
    elif style == "band":      # a dark band across, an accent line on its top edge
        pad = round(size * 0.45)
        d.rectangle((0, top - pad, W, top + block + pad), fill=(12, 12, 14, 200))
        d.rectangle((0, top - pad, W, top - pad + max(6, round(size * 0.07))), fill=(*acc, 255))
    img = Image.alpha_composite(img, layer)
    shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    plates = Image.new("RGBA", img.size, (0, 0, 0, 0))      # the sticker's blocks, under every line's words
    words = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ds, dp, dw = ImageDraw.Draw(shadow), ImageDraw.Draw(plates), ImageDraw.Draw(words)
    for k, ln in enumerate(lines):
        w = widths[k]
        x = (W - w) / 2
        y = top + k * lh + (lh - size) / 2 - size * 0.08
        if style == "sticker":
            px_, py_ = size * 0.3, size * 0.1
            dp.rounded_rectangle((x - px_, y - py_ + size * 0.08, x + w + px_, y + size * 1.1 + py_),
                                 radius=round(size * 0.14), fill=(*acc, 255))
            ds.rounded_rectangle((x - px_ + size * 0.06, y - py_ + size * 0.16, x + w + px_ + size * 0.06, y + size * 1.18 + py_),
                                 radius=round(size * 0.14), fill=(0, 0, 0, 120))
        for t, hl in ln:
            if style == "sticker":
                fill, sw_, sc = ((200, 30, 30, 255) if hl else (17, 17, 17, 255)), 0, None
            else:
                fill = (*acc, 255) if hl else (255, 255, 255, 255)
                sw_, sc = (stroke, (0, 0, 0, 255)) if style == "glow" else (0, None)
            if style != "sticker":
                ds.text((x + size * 0.04, y + size * 0.06), t, font=font, fill=(0, 0, 0, 150),
                        stroke_width=sw_, stroke_fill=(0, 0, 0, 150))
            dw.text((x, y), t, font=font, fill=fill, stroke_width=sw_, stroke_fill=sc)
            x += font.getlength(t)
    img = Image.alpha_composite(img, shadow.filter(ImageFilter.GaussianBlur(max(2, size * 0.05))))
    img = Image.alpha_composite(Image.alpha_composite(img, plates), words)
    return img.convert("RGB")


def sheet(rows: list[tuple[str, list]], path: Path, row_h: int) -> None:
    """Every candidate on one picture: a row each (3:4, then the film's own shape), its label above."""
    gap, lab = 24, 56
    width = max(sum(round(im.width * row_h / im.height) for im in ims) + gap * (len(ims) + 1) for _, ims in rows)
    out = Image.new("RGB", (width, len(rows) * (row_h + lab + gap) + gap), (28, 28, 30))
    d = ImageDraw.Draw(out)
    font = load_font(32)
    y = gap
    for label, ims in rows:
        d.text((gap, y + 8), label, font=font, fill=(235, 235, 235))
        x = gap
        for im in ims:
            t = im.resize((round(im.width * row_h / im.height), row_h), Image.LANCZOS)
            out.paste(t, (x, y + lab))
            x += t.width + gap
        y += row_h + lab + gap
    out.save(path, quality=88)


# ---------------------------------------------------------------- covers: drawing (ffmpeg, without Pillow)

def ff_cover(src: Path, W: int, H: int, text: str, path: Path, tmp: Path, style: str, lang: str) -> None:
    lines = runs(wrap(text, 10 if H > W else 13, lang))
    plain = ["".join(t for t, _ in ln) for ln in lines]
    size = round(min(W, H) * (0.125 if H > W else 0.15))
    while max(P.text_extent(t, size)[0] for t in plain) > W * 0.84 and size > 30:
        size -= 4
    lh = round(size * 1.24)
    cy = PLACE[style][0 if H > W else 1] * H
    top = round(min(max(cy - lh * len(plain) / 2, H * 0.08), H * 0.92 - lh * len(plain)))
    face = C.any_font_file(True)
    vf = [f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}",
          f"drawbox=x=0:y={top - size // 2}:w=iw:h={lh * len(plain) + size}:color=black@0.55:t=fill"]
    for k, t in enumerate(plain):
        tf = tmp / f"cover-text-{path.stem}-{k}.txt"
        tf.write_text(t, encoding="utf-8")
        vf.append(f"drawtext={face}textfile='{C.drawtext_path(str(tf))}':expansion=none:fontsize={size}:fontcolor=white:"
                  f"borderw={max(2, size // 12)}:bordercolor=black:x=(w-text_w)/2:y={top + k * lh}")
    ff(["-i", str(src), "-frames:v", "1", "-vf", ",".join(vf), "-q:v", "2", str(path)])


def ff_sheet(rows: list[list[Path]], path: Path, row_h: int) -> None:
    args, chains, rlabels, n = [], [], [], 0
    for r, files in enumerate(rows):
        labs = []
        for f in files:
            args += ["-i", str(f)]
            chains.append(f"[{n}:v]scale=-2:{row_h},pad=iw+24:ih+24:12:12:color=0x1c1c1e[c{n}]")
            labs.append(f"[c{n}]")
            n += 1
        chains.append("".join(labs) + f"hstack=inputs={len(labs)}[r{r}]" if len(labs) > 1 else f"{labs[0]}null[r{r}]")
        rlabels.append(f"[r{r}]")
    chains.append("".join(rlabels) + f"vstack=inputs={len(rlabels)}[out]" if len(rlabels) > 1 else f"{rlabels[0]}null[out]")
    ff([*args, "-filter_complex", ";".join(chains), "-map", "[out]", "-frames:v", "1", "-q:v", "3", str(path)])


def make_covers(film: dict, pj: dict, out: Path, tmp: Path) -> list[dict]:
    W, H = film["W"], film["H"]
    own = "9x16" if H > W else "16x9" if W > H else "1x1"
    sizes = [("3x4", COVER_34)] + ([(own, (1080, 1920) if H > W else (1920, 1080))] if W != H else [])
    srcs = pick_covers(film, pj, tmp)
    shown = wrap(pj["cover_text"], 10 if H > W else 13, film["lang"])
    if shown != pj["cover_text"]:
        print(f"covers: the cover words were broken as 「{visible(shown.replace(chr(10), ' / '))}」; to break them elsewhere, "
              "give cover_text with \\n in publish.json")
    made, rows = [], []
    for n, src in enumerate(srcs, 1):
        style = STYLES[(n - 1) % len(STYLES)]
        files = []
        still = fetch(src, tmp)
        for tag, (cw, ch) in sizes:
            f = out / f"cover-{n}-{tag}.jpg"
            if Image is not None:
                with Image.open(still) as im:
                    cover = draw_cover(crop_to(im, cw, ch, src["focus"]), pj["cover_text"], style, pj["accent"],
                                       film["lang"], src["from"] == "frame")
                cover.save(f, quality=92)
            else:
                ff_cover(still, cw, ch, pj["cover_text"], f, tmp, style, film["lang"])
            files.append(f)
        made.append({"n": n, "shot": src["shot"], "from": src["from"], "at": None if src["t"] is None else round(src["t"], 2),
                     "style": style, "files": [f.name for f in files]})
        rows.append((f"{n}   {src['shot']} · {'画面原图' if src['from'] == 'picture' else '镜头画面'} · {style}", files))
    if Image is not None:
        ims = []
        for label, files in rows:
            ims.append((label, [Image.open(f) for f in files]))
        sheet(ims, out / "covers.jpg", 720 if H >= W else 480)
        for _, l in ims:
            for im in l:
                im.close()
    else:
        ff_sheet([f for _, f in rows], out / "covers.jpg", 720 if H >= W else 480)
    (out / "covers.json").write_text(json.dumps(made, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return made


# ---------------------------------------------------------------- README.txt

def write_readme(film: dict, out: Path, notes: dict) -> None:
    own = "9x16" if film["H"] > film["W"] else "16x9"
    own_txt = "9:16（1080×1920）" if own == "9x16" else "16:9（1920×1080）"
    rows = [f"发布包：{film['title']}（vf.py publish，{time.strftime('%Y-%m-%d %H:%M')}）", "",
            "成片：上一层的 final.mp4", "",
            "post.md / post.txt    标题（5 个备选，标「封面」的是封面上那个）、简介、话题标签、素材署名，直接复制",
            f"cover-N-3x4.jpg       封面候选，3:4（1080×1440，主页和小红书用）",
            f"cover-N-{own}.jpg      同一张封面，视频比例 {own_txt}",
            "covers.jpg            所有封面候选拼在一张图上，看这一张挑"]
    if notes.get("srt"):
        rows.append("subtitles.srt         字幕文件，时间和成片里烧进去的字幕完全一致（外挂字幕、B站/YouTube 上传字幕用）")
    if notes.get("audio") == "no-music":
        rows.append("no-music.mp4          同样的画面，只有旁白和音效、没有配乐：想用平台热门音乐时发这个，在平台里加 BGM")
    elif notes.get("audio") == "no-audio":
        rows.append("no-audio.mp4          同样的画面，没有声音（这条片子没有旁白，只有音乐）：想用平台热门音乐时发这个，在平台里加 BGM")
    rows += ["", "发布时注意：按平台规定，AI 生成的内容要声明。发布页里勾选「AI 生成内容」/「作者声明：内容由 AI 生成」。",
             "文件里的 AIGC 标记请保留。"]
    if notes.get("cite"):
        rows.append("cite.md               片中每张图片、每段视频和配乐的出处（作者、协议、原页面），按镜头列出")
    if credits(film):
        rows.append("用到的图片和音乐要署名（CC 协议）：署名在 post.md 末尾，贴进简介或置顶评论。")
    (out / "README.txt").write_text("\n".join(rows) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- main

def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dir")
    ap.add_argument("--only", help=f"comma-separated: {','.join(PARTS)} (default: all)")
    args = ap.parse_args()
    root = Path(args.dir).resolve()
    only = set((args.only or ",".join(PARTS)).split(","))
    if only - set(PARTS):
        sys.exit(f"error: --only takes {', '.join(PARTS)}")
    final = root / "final.mp4"
    if not final.is_file():
        sys.exit(f"error: {root} has no final.mp4 yet: make and export the film first (vf.py make {root}), then publish")
    if not (root / "project.json").is_file():
        sys.exit(f"error: {root} has no project.json: publish needs the project the film was exported from")
    film = load_film(root)
    got = duration(final)
    if abs(got - film["total"]) > 2 / float(film["fps"]) + 0.05:
        sys.exit(f"error: final.mp4 ({got:.2f} s) is not the film project.json describes ({film['total']:.2f} s): the "
                 f"project changed after the export. Export again (vf.py make {root}, or 导出 in the editor), then publish")
    if (root / "project.json").stat().st_mtime > final.stat().st_mtime:
        print("note: project.json changed after final.mp4 was exported; if those edits belong in the film, export again "
              "first (the subtitles and the version without music follow project.json)")
    pjf = root / "publish.json"
    if not pjf.is_file():
        print(instructions(film))
        sys.exit(2)
    try:
        raw = json.loads(pjf.read_text(encoding="utf-8"))
    except ValueError as e:
        sys.exit(f"error: publish.json is not valid JSON: {e}")
    pj, errs = validate(raw, film)
    if errs:
        sys.exit("error: publish.json needs fixing:\n  " + "\n  ".join(errs))
    out = root / OUT
    out.mkdir(exist_ok=True)
    tmp = out / ".work"
    tmp.mkdir(exist_ok=True)
    notes: dict = {}
    try:
        exp = film["exp"] or {}
        if "audio" in only:
            for old in ("no-music.mp4", "no-audio.mp4"):
                (out / old).unlink(missing_ok=True)
            has_music = any(is_music(tr, el) for tr in film["doc"]["tracks"].get("audio", []) if not tr.get("muted")
                            for el in tr.get("elements", []))
            if exp.get("song"):
                print("sound: a lyric video: the song is the film, no version without it")
            elif voiced(film) and has_music:
                mix_without_music(film, final, out / "no-music.mp4", tmp)
                notes["audio"] = "no-music"
                print(f"sound: {out / 'no-music.mp4'}  (the voice and sound effects, no music; final.mp4's picture copied)")
            elif not voiced(film):
                picture_only(final, out / "no-audio.mp4")
                notes["audio"] = "no-audio"
                print(f"sound: the film has no voice: {out / 'no-audio.mp4'} is the picture with no sound, for a platform's own music")
            else:
                print("sound: the film has no music track: final.mp4 is already the voice without music")
        else:
            notes["audio"] = "no-music" if (out / "no-music.mp4").exists() else "no-audio" if (out / "no-audio.mp4").exists() else None
        if "srt" in only:
            cues = subtitle_cues(film)
            if cues:
                write_srt(cues, out / "subtitles.srt")
                print(f"subtitles: {out / 'subtitles.srt'}  ({len(cues)} cues, as the export drew them)")
            else:
                (out / "subtitles.srt").unlink(missing_ok=True)
                print("subtitles: the film draws none (its words are in the picture); no subtitles.srt")
        notes["srt"] = (out / "subtitles.srt").exists()
        if "covers" in only:
            made = make_covers(film, pj, out, tmp)
            print(f"covers: {out / 'covers.jpg'}  ({len(made)} candidates: "
                  + ", ".join(f"{m['n']} {m['shot']} {m['from']}" for m in made) + "; look at it, and name other shots "
                  "in publish.json cover_shots if none is strong)")
        if "post" in only:
            write_post(film, pj, out)
            print(f"post: {out / 'post.md'} (and post.txt)")
        if X is not None and film.get("exp"):
            notes["cite"] = X.write_cite(film["root"], film["exp"])
            shutil.copyfile(notes["cite"], out / "cite.md")
        write_readme(film, out, notes)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    s = final.stat()
    (out / STAMP).write_text(json.dumps({"final": [s.st_size, int(s.st_mtime)], "made": time.strftime("%Y-%m-%d %H:%M:%S")})
                             + "\n", encoding="utf-8")
    print(f"publish: {out}  (README.txt says what each file is; remind the user to tick the platform's AI-generated "
          "declaration when posting)")


if __name__ == "__main__":
    main()
