#!/usr/bin/env python3
"""Skills: packaged ways of making one kind of video, to use and to hand to someone else.

A skill is a folder (the Agent Skills layout, so Claude Code, Codex and other agents can load it):

  <id>/
    SKILL.md          for the agent: when to use it, how to make a video with it, how to write
    skill.json        for the machine: name, type, look, voice, ratios, input, examples
    DESCRIPTION.md    for people: what it makes, examples, how to use it, limits
    examples/         finished scripts (<slug>.json), their posters (.jpg) and, if shipped, films (.mp4)

It holds no code: only text, JSON, pictures and video. The ViralFactory runtime (vf) makes the
video; a skill only says how. So a skill from someone else cannot run anything on this machine.

Where skills live: the built-in ones in the skill's skills/, and yours (made from a work or
installed from a package) in $VF_HOME/skills (default ~/.viralfactory/skills).

  skills.py list [--json]
  skills.py show REF                        REF: an id or a folder
  skills.py check DIR                       what is wrong with a skill folder (errors stop pack and install)
  skills.py pack REF [-o FILE.zip] [--studio DIR] [--no-video]
                                            a .zip to give to someone (examples' films from the studio)
  skills.py install FILE.zip|DIR [--as ID] [--force] [--agent claude|codex|agents]...
                                            into $VF_HOME/skills; --agent also links it where that agent looks
  skills.py from-work WORK_DIR --id ID --name NAME [--tagline T] [--summary S] [--no-video]
                                            a new skill from a finished video: its look, voice and
                                            structure, with the video as the example

Making a skill from scratch (the steps are in skills/MAKING.md):

  skills.py study VIDEO -o DIR [--threshold 0.3] [--min-shot 0.5]
                                            a reference video measured: its cuts, one row of frames
                                            per shot (DIR/sheet-NN.jpg), full-size frames to read the
                                            words, rhythm, sound and colours (DIR/study.md, study.json)
  skills.py new ID --name NAME [--base REF] [--tagline T] [--summary S] [--style S] [--speaker V]
                [--instruct "how the voice speaks"] [--ratio R]... [--made-from TEXT]
                                            a draft skill in your skills: the base's look and voice,
                                            no examples yet, "How to write it" left for you to write
  skills.py add-example REF WORK_DIR [--slug S] [--no-video] [--replace]
                                            a finished video made with the skill becomes one of its
                                            examples (script, poster, film); SKILL.md and DESCRIPTION.md follow

Python standard library and ffmpeg only.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
VF = HERE.parent                                   # the viralfactory skill folder
BUILTIN = VF / "skills"
EXPLAINER_GUIDE = VF / "types" / "explainer" / "README.md"
RATIOS = ("9:16", "16:9", "1:1", "3:4", "4:3")
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,40}$")
# what a skill package may hold: words, data, pictures, films — nothing that runs
ALLOWED = {".md", ".json", ".txt", ".jpg", ".jpeg", ".png", ".webp", ".mp4"}
MAX_PACKAGE = 400 << 20          # bytes, unpacked
MAX_FILES = 400
AGENT_DIRS = {"claude": Path.home() / ".claude" / "skills",
              "codex": Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "skills",
              "agents": Path.home() / ".agents" / "skills"}


def user_root() -> Path:
    return Path(os.environ.get("VF_HOME") or Path.home() / ".viralfactory") / "skills"


def roots() -> list[tuple[Path, str]]:
    return [(BUILTIN, "built-in"), (user_root(), "yours")]


# ------------------------------------------------------------------ reading

def load(d: Path, origin: str = "") -> dict:
    """skill.json of a folder, with where it is and which files it has."""
    f = d / "skill.json"
    s = json.loads(f.read_text(encoding="utf-8"))
    s["dir"] = str(d.resolve())
    s["origin"] = origin or ("built-in" if d.resolve().parent == BUILTIN.resolve() else "yours")
    exs = []
    for e in s.get("examples") or []:
        e = dict(e)
        for k in ("script", "poster", "video"):
            if e.get(k):
                p = (d / e[k]).resolve()
                e[k + "_path"] = str(p) if p.is_file() else None
        exs.append(e)
    s["examples"] = exs
    return s


def all_skills() -> list[dict]:
    out, seen = [], set()
    for root, origin in roots():
        if not root.is_dir():
            continue
        for d in sorted(root.iterdir()):
            if not (d / "skill.json").is_file():
                continue
            try:
                s = load(d, origin)
            except (ValueError, OSError):
                continue
            if s.get("id") in seen:        # a built-in id wins; installs are refused that id anyway
                continue
            seen.add(s.get("id"))
            out.append(s)
    return out


def resolve(ref: str) -> dict:
    """A skill by folder path or id."""
    p = Path(ref).expanduser()
    if (p / "skill.json").is_file():
        return load(p)
    for s in all_skills():
        if s.get("id") == ref:
            return s
    have = ", ".join(s["id"] for s in all_skills())
    raise SystemExit(f"error: no skill {ref!r} (have: {have}; or give a skill folder)")


# ------------------------------------------------------------------ checking

def frontmatter(md: str) -> dict:
    m = re.match(r"^---\n(.*?)\n---\n", md, re.S)
    if not m:
        return {}
    out = {}
    for line in m.group(1).splitlines():
        k, sep, v = line.partition(":")
        if sep and not line.startswith((" ", "\t")):
            out[k.strip()] = v.strip().strip('"')
    return out


def check(d: Path) -> tuple[list[str], list[str]]:
    """(errors, warnings) for a skill folder. Errors stop pack and install."""
    errs, warns = [], []
    f = d / "skill.json"
    if not f.is_file():
        return [f"{d}: no skill.json"], []
    try:
        s = json.loads(f.read_text(encoding="utf-8"))
    except ValueError as e:
        return [f"skill.json: not JSON ({e})"], []
    sid = s.get("id", "")
    if not ID_RE.match(str(sid)):
        errs.append("skill.json id: lowercase letters, digits and -, 2–41 characters")
    for k in ("name", "type", "tagline"):
        if not s.get(k):
            errs.append(f"skill.json: no {k}")
    if s.get("type") not in ("explainer", "recast"):
        errs.append("skill.json type: explainer or recast")
    if s.get("type") == "explainer":
        bad = [r for r in s.get("ratios") or [] if r not in RATIOS]
        if not s.get("ratios") or bad:
            errs.append(f"skill.json ratios: some of {', '.join(RATIOS)}")
        if not (s.get("explainer") or {}).get("style"):
            warns.append("skill.json explainer.style missing: the default look (pop) is used")
    md = d / "SKILL.md"
    if not md.is_file():
        errs.append("no SKILL.md (the agent's instructions)")
    else:
        fm = frontmatter(md.read_text(encoding="utf-8"))
        if not fm.get("name") or not fm.get("description"):
            errs.append("SKILL.md: front matter needs name and description")
        elif fm["name"] != f"vf-{sid}":
            warns.append(f"SKILL.md name is {fm['name']!r}; vf-{sid} keeps it apart from other skills")
        if WRITE_ME in md.read_text(encoding="utf-8"):
            warns.append("SKILL.md \"How to write it\" is still the draft (write it, then remove the vf:write-me line)")
    desc = d / "DESCRIPTION.md"
    if not desc.is_file():
        warns.append("no DESCRIPTION.md: people only see the one-line tagline")
    elif "<!-- vf:description-template -->" in desc.read_text(encoding="utf-8"):
        warns.append("DESCRIPTION.md is still the generated draft (remove the marker once read)")
    for e in s.get("examples") or []:
        for k in ("script", "poster", "video"):
            if e.get(k):
                p = (d / e[k]).resolve()
                if d.resolve() not in p.parents:
                    errs.append(f"example {e.get('title', '?')}: {k} points outside the skill")
                elif not p.is_file() and k != "video":
                    errs.append(f"example {e.get('title', '?')}: no {e[k]}")
    if not s.get("examples"):
        warns.append("no examples: an agent writes better with one finished script to follow")
    total, n = 0, 0
    for p in d.rglob("*"):
        rel = p.relative_to(d)
        if p.is_symlink():
            errs.append(f"{rel}: a link (copy the file in instead)")
            continue
        if p.is_dir() or rel.parts[0].startswith("."):
            continue
        n += 1
        total += p.stat().st_size
        if p.suffix.lower() not in ALLOWED:
            errs.append(f"{rel}: {p.suffix or 'no extension'} is not allowed in a skill (only {' '.join(sorted(ALLOWED))})")
    for p in d.rglob("*.json"):
        if re.search(r'"(/(home|node-shared|Users|tmp)/[^"]*)"', p.read_text(encoding="utf-8", errors="ignore")):
            warns.append(f"{p.relative_to(d)}: holds an absolute path from this machine")
    if n > MAX_FILES:
        errs.append(f"{n} files (at most {MAX_FILES})")
    if total > MAX_PACKAGE:
        errs.append(f"{total >> 20} MiB (at most {MAX_PACKAGE >> 20})")
    return errs, warns


# ------------------------------------------------------------------ packing and installing

def pack(ref: str, out: Path | None = None, studio: Path | None = None, video: bool = True) -> Path:
    """A zip of the skill, ready to hand over. Films of built-in examples come from the studio."""
    s = resolve(ref)
    d = Path(s["dir"])
    errs, warns = check(d)
    if errs:
        raise SystemExit("error: the skill has problems:\n  " + "\n  ".join(errs))
    out = out or Path.cwd() / f"{s['id']}-{s.get('version', '1')}.vf-skill.zip"
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".part")
    meta = json.loads((d / "skill.json").read_text(encoding="utf-8"))
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(d.rglob("*")):
            rel = p.relative_to(d)
            if p.is_dir() or rel.parts[0].startswith(".") or p.suffix.lower() not in ALLOWED:
                continue
            if p.suffix.lower() == ".mp4" and not video:
                continue
            if rel.as_posix() == "skill.json":
                continue
            z.write(p, f"{s['id']}/{rel.as_posix()}",
                    compress_type=zipfile.ZIP_STORED if p.suffix.lower() in (".mp4", ".jpg", ".jpeg", ".png", ".webp") else zipfile.ZIP_DEFLATED)
        # a built-in example's film sits in the studio, not in the skill: ship it as examples/<slug>.mp4
        for e in meta.get("examples") or []:
            film = None
            if video and not e.get("video") and studio and e.get("studio"):
                film = studio_film(studio / e["studio"])
            if film:
                e["video"] = f"examples/{e['slug']}.mp4"
                z.write(film, f"{s['id']}/{e['video']}", compress_type=zipfile.ZIP_STORED)
            if not video:
                e.pop("video", None)
            e.pop("studio", None)
        meta["packed"] = time.strftime("%Y-%m-%d")
        z.writestr(f"{s['id']}/skill.json", json.dumps(meta, ensure_ascii=False, indent=1) + "\n")
    os.replace(tmp, out)
    for w in warns:
        print(f"note: {w}", file=sys.stderr)
    return out


def studio_film(d: Path) -> Path | None:
    """The finished film of a studio example folder (a recast showcase names its film in showcase.json)."""
    f = d / "final.mp4"
    if f.is_file():
        return f
    try:
        v = Path(json.loads((d / "showcase.json").read_text(encoding="utf-8"))["video"])
        return v if v.is_file() else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _safe_extract(zf: Path, dest: Path) -> Path:
    """Unpack a skill zip into dest, refusing anything but plain files of the allowed kinds."""
    with zipfile.ZipFile(zf) as z:
        infos = z.infolist()
        if len(infos) > MAX_FILES:
            raise SystemExit(f"error: {len(infos)} entries (at most {MAX_FILES})")
        if sum(i.file_size for i in infos) > MAX_PACKAGE:
            raise SystemExit(f"error: more than {MAX_PACKAGE >> 20} MiB unpacked")
        tops = {i.filename.split("/")[0] for i in infos if i.filename.strip("/")}
        if len(tops) != 1:
            raise SystemExit("error: a skill package holds one folder")
        for i in infos:
            name = i.filename
            if name.endswith("/"):
                continue
            mode = (i.external_attr >> 16) & 0o170000
            if mode and mode != stat.S_IFREG:
                raise SystemExit(f"error: {name}: not a plain file")
            parts = Path(name).parts
            if name.startswith("/") or ".." in parts or "\\" in name or any(p.startswith(".") for p in parts):
                raise SystemExit(f"error: {name}: an unsafe path")
            if Path(name).suffix.lower() not in ALLOWED:
                raise SystemExit(f"error: {name}: {Path(name).suffix or 'no extension'} is not allowed in a skill")
            target = (dest / name).resolve()
            if dest.resolve() not in target.parents:
                raise SystemExit(f"error: {name}: an unsafe path")
            target.parent.mkdir(parents=True, exist_ok=True)
            with z.open(i) as src, open(target, "wb") as dst:
                shutil.copyfileobj(src, dst)
        return dest / tops.pop()


def install(src: Path, as_id: str | None = None, force: bool = False, agents: list[str] | None = None) -> dict:
    """A package (zip) or folder into your skills; checked first."""
    with tempfile.TemporaryDirectory(prefix="vf-skill-") as td:
        if src.is_dir():
            stage = Path(td) / src.name
            shutil.copytree(src, stage, symlinks=True)
        elif zipfile.is_zipfile(src):
            stage = _safe_extract(src, Path(td))
        else:
            raise SystemExit(f"error: {src} is neither a skill folder nor a .zip")
        meta = json.loads((stage / "skill.json").read_text(encoding="utf-8")) if (stage / "skill.json").is_file() else {}
        sid = as_id or meta.get("id", "")
        if as_id and as_id != meta.get("id"):
            old = str(meta.get("id", ""))
            meta["id"] = as_id
            (stage / "skill.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            md = stage / "SKILL.md"
            if md.is_file():
                t = re.sub(r"^name:.*$", f"name: vf-{as_id}", md.read_text(encoding="utf-8"), count=1, flags=re.M)
                if old:      # the id where the instructions use it: `--skill old`, "(old)" in the heading
                    t = re.sub(rf"(--skill\s+){re.escape(old)}\b", rf"\g<1>{as_id}", t)
                    t = t.replace(f"({old})", f"({as_id})")
                md.write_text(t, encoding="utf-8")
        errs, warns = check(stage)
        if errs:
            raise SystemExit("error: not installed, the skill has problems:\n  " + "\n  ".join(errs))
        if (BUILTIN / sid).exists():
            raise SystemExit(f"error: {sid!r} is a built-in skill; install it under another id with --as")
        dest = user_root() / sid
        if dest.exists():
            if not force:
                raise SystemExit(f"error: you already have a skill {sid!r} ({dest}); --force replaces it, --as installs it as another")
            shutil.rmtree(dest)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(stage, dest)
    s = load(dest, "yours")
    s["warnings"] = warns
    s["linked"] = [str(link(s, a)) for a in agents or []]
    return s


def link(s: dict, agent: str) -> Path:
    """Make the skill visible to an agent: <agent skills dir>/vf-<id> → the skill folder."""
    base = AGENT_DIRS[agent]
    base.mkdir(parents=True, exist_ok=True)
    dest = base / f"vf-{s['id']}"
    if dest.is_symlink() or dest.exists():
        if dest.is_symlink() and dest.resolve() == Path(s["dir"]).resolve():
            return dest
        raise SystemExit(f"error: {dest} exists; remove it first")
    dest.symlink_to(Path(s["dir"]).resolve(), target_is_directory=True)
    return dest


# ------------------------------------------------------------------ writing SKILL.md and DESCRIPTION.md

LAYOUT_NAMES = {"cover": "封面", "photo": "全屏图", "number": "数字", "quote": "金句", "list": "要点", "split": "上图下文",
                "headline": "头条", "compare": "对比", "rank": "排行", "timeline": "时间线", "chart": "柱状图",
                "keyword": "关键词", "grid": "拼图", "qa": "问答", "tier": "分档"}
STYLE_NAMES = {"pop": "波普", "news": "新闻", "paper": "手账", "neon": "霓虹", "bold": "撞色", "minimal": "极简", "cinema": "电影感"}


WRITE_ME = "<!-- vf:write-me -->"
EXAMPLES_INTRO = "Finished scripts made with this skill: follow their rhythm and layouts, not their words."


def _example_lines(exs: list) -> str:
    return "\n".join(f"- `{x['script']}` — {x.get('title', '')}" + (f" ({x['shots']} shots)" if x.get("shots") else "")
                     for x in exs if x.get("script")) or "- (none yet)"


def _shows(exs: list) -> str:
    return "\n".join(f"![{x.get('title', '')}]({x['poster']})" for x in exs if x.get("poster")) or "（还没有示例）"


def _set_section(md: str, heading: str, body: str) -> str:
    """Replace the body under '## heading' (up to the next '## ' or the end), or add the section."""
    pat = re.compile(rf"(^## {re.escape(heading)}\n)(.*?)(?=^## |\Z)", re.S | re.M)
    if pat.search(md):
        return pat.sub(lambda m: m.group(1) + "\n" + body.strip() + "\n\n", md, count=1).rstrip() + "\n"
    return md.rstrip() + f"\n\n## {heading}\n\n{body.strip()}\n"


def skill_md(s: dict, how_to_write: str) -> str:
    """The agent's instructions for an explainer skill (the recast one is written by hand)."""
    e = s.get("explainer") or {}
    v = e.get("voice") or {}
    ratios = s.get("ratios") or ["9:16"]
    exs = s.get("examples") or []
    desc = (f"{s['name']}（ViralFactory 技能）：{s['tagline']}。{s.get('summary', '')} Makes a voice-over explainer video "
            f"({'/'.join(ratios)}, MP4, about a minute) from a topic or the user's own script: a local TTS voice, real "
            f"pictures, code-drawn shots and subtitles. Use it when the user asks for a {s['name']} video, a video like "
            f"its examples, or names this skill. Needs the ViralFactory runtime (vf).").replace('"', "'")
    ex_lines = _example_lines(exs)
    look = [f"style `{e.get('style', 'pop')}` ({STYLE_NAMES.get(e.get('style', 'pop'), '')})"]
    if e.get("theme"):
        look.append("theme " + ", ".join(f"{k} {val}" for k, val in e["theme"].items()))
    look.append(f"voice {v.get('speaker', 'Serena')}" + (f": {v['instruct']}" if v.get("instruct") else ""))
    if (e.get("subtitles") or {}).get("max_chars"):
        look.append(f"subtitles at most {e['subtitles']['max_chars']} characters a line")
    return f"""---
name: vf-{s['id']}
description: "{desc}"
---

# {s['name']} ({s['id']}) — a ViralFactory skill

{s['tagline']}。{s.get('summary', '')}

## Make a video with it

The runtime is `vf`: `python3 <viralfactory>/scripts/vf.py`, where `<viralfactory>` is the
`viralfactory` skill (installed beside this one, or wherever `$VF_ROOT` points). If it is
missing, tell the user this skill needs ViralFactory installed; do not imitate it by hand.

1. Start: `vf new DIR --skill {s['id']}` with `--topic "…"` (you write the script) or
   `--script FILE` (the user's own words, kept word for word). `--ratio` one of
   {', '.join(ratios)}; `--speaker` one of `vf voices`. Not installed? Pass this folder's path to
   `--skill` instead of the id.
2. Write `DIR/explainer.json` by the rules below and the explainer guide
   (`<viralfactory>/types/explainer/README.md`): one shot per spoken line, its layout, the
   words on screen and a picture search. Facts must be right.
3. Pictures: `vf pictures DIR`, look at `DIR/media/search/sheet.jpg`, then `vf pick DIR s01=2 …`.
4. Make it: `vf make DIR` → `DIR/final.mp4` (voice, render, subtitles, export; a few minutes).
   `vf open DIR` is the editor: preview, change any shot, chat, export again.

Nothing costs money; only picture searches leave the machine. Show the user the film and the
script shot by shot when done.

## How to write it

{how_to_write.strip()}

## Look and voice (already set by `vf new`)

{chr(10).join('- ' + x for x in look)}

## Examples

{EXAMPLES_INTRO}

{ex_lines}
"""


def description_md(s: dict, draft: bool = False) -> str:
    """The page people read before they use the skill."""
    exs = s.get("examples") or []
    m = (s.get("minute") or {}).get("minutes") or [3, 5]
    shows = _shows(exs)
    ratios = "、".join({"9:16": "9:16 竖屏", "16:9": "16:9 横屏", "1:1": "1:1 方形", "3:4": "3:4 竖版", "4:3": "4:3 横版"}.get(r, r)
                      for r in s.get("ratios") or [])
    hint = (s.get("input") or {}).get("hint", "一个题目，或者你自己的稿子")
    mark = "<!-- vf:description-template -->\n" if draft else ""
    return f"""{mark}# {s['name']}

> {s['tagline']}

## 能做什么

- 输入：{hint}
- 产出：{ratios}讲解短片，1 分钟左右，本地配音、真实图片、代码排版的画面和字幕
- 适合：{s.get('summary', '')}

## 效果展示

{shows}

## 如何使用

1. 在 ViralFactory 网页上选这个技能，写下题目或贴上稿子；或者在 Codex / Claude Code 里说
   「用{s['name']}技能做一条视频：……」。
2. agent 写稿、找图，本机配音和渲染；编辑器里能边做边看，逐镜修改。
3. 满意后导出 MP4。也可以把这个技能打包发给别人，对方导入后就能做同款。

## 注意事项

- 渲染约 {m[0]}–{m[1]} 分钟（本机）；agent 写稿、找图的时间另算。
- 本地运行，不花钱；找图会访问 Wikimedia Commons 或 Pexels，图片按许可署名。
- 需要先装好 ViralFactory。
"""


# ------------------------------------------------------------------ a skill from a finished work

def _grab(video: Path, at: float, out: Path) -> bool:
    out.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-threads", "4", "-ss", f"{at:.2f}", "-i", str(video), "-frames:v", "1",
                        "-vf", "scale=540:-2", "-q:v", "3", str(out)], capture_output=True)
    return r.returncode == 0 and out.exists()


def rules_of(parent: dict | None) -> str:
    """The parent skill's "How to write it" section, to inherit."""
    if not parent:
        return ""
    md = (Path(parent["dir"]) / "SKILL.md").read_text(encoding="utf-8")
    m = re.search(r"^## How to write it\n(.*?)(?=^## )", md, re.S | re.M)
    return m.group(1).strip() if m else ""


def _plain(x) -> str:
    return re.sub(r"\s+", " ", re.sub(r"\*\*", "", str(x or ""))).strip()


def structure_of(doc: dict) -> str:
    """The work shot by shot: layout, what it adds on screen, what is said."""
    rows, last_title = [], None
    for k, sh in enumerate(doc.get("shots") or [], 1):
        lay = sh.get("layout", "photo")
        title = _plain(sh.get("title"))
        seen = []
        if title and title != last_title:
            seen.append(title)
        last_title = title or last_title
        items = sh.get("items") or []
        if lay == "tier" and items:
            it, tiers = items[-1], sh.get("tiers") or ["夯", "顶级", "人上人", "NPC", "拉完了"]
            t = it.get("tier")
            name = tiers[t] if isinstance(t, int) and 0 <= t < len(tiers) else _plain(t)
            seen.append(f"lands {_plain(it.get('label'))} → {name}")
        elif items:
            seen.append(" / ".join(_plain(it.get("label") or it.get("title") or it.get("value")) for it in items[:6]))
        elif sh.get("label") and not title:
            seen.append(_plain(sh["label"]))
        line = _plain(sh.get("line"))
        rows.append(f"{k}. `{lay}`" + (f" — on screen: {'; '.join(x for x in seen if x)}" if any(seen) else "")
                    + (f" — said: {line}" if line else ""))
    return "\n".join(rows)


def timeline_of(work: Path) -> list[dict]:
    """When each shot starts in the finished film and what is said there (from project.json)."""
    try:
        els = json.loads((work / "project.json").read_text(encoding="utf-8"))["tracks"]["main"]["elements"]
    except (OSError, ValueError, KeyError, TypeError):
        return []
    out = []
    for e in els:
        o = e.get("origin") or {}
        text = o.get("line") or o.get("summary") or ""
        if text:
            out.append({"t": round(float(e.get("startTime", 0)), 2), "text": text, "layout": o.get("layout")})
    return out


def from_work(work: Path, sid: str, name: str, tagline: str = "", summary: str = "", video: bool = True) -> dict:
    """A new skill (in your skills) that makes videos like this one: its look, voice, ratio and structure."""
    work = work.resolve()
    f = work / "explainer.json"
    if not f.is_file():
        raise SystemExit("error: only an explainer work can become a skill for now (no explainer.json)")
    if not ID_RE.match(sid):
        raise SystemExit("error: id: lowercase letters, digits and -, 2–41 characters")
    if (BUILTIN / sid).exists() or (user_root() / sid).exists():
        raise SystemExit(f"error: a skill {sid!r} exists; choose another id")
    doc = json.loads(f.read_text(encoding="utf-8"))
    shots = doc.get("shots") or []
    if not shots:
        raise SystemExit("error: the work has no shots yet")
    parent = None
    if doc.get("template"):
        try:
            parent = resolve(doc["template"])
        except SystemExit:
            parent = None
    cw, ch = (doc.get("canvas") or {}).get("w", 1080), (doc.get("canvas") or {}).get("h", 1920)
    ratio = next((r for r, (a, b) in {"9:16": (9, 16), "16:9": (16, 9), "1:1": (1, 1), "3:4": (3, 4), "4:3": (4, 3)}.items()
                  if abs(cw / ch - a / b) < 0.01), "9:16")
    ratios = [ratio] + [r for r in (parent or {}).get("ratios", []) if r != ratio]
    explainer = {k: doc[k] for k in ("style", "theme", "voice", "gap", "subtitles") if doc.get(k) not in (None, {}, "")}
    title = doc.get("title") or work.name
    slug = re.sub(r"[^a-z0-9-]+", "-", work.name.split("--")[-1].lower()).strip("-") or "example"
    d = user_root() / sid
    stage = Path(tempfile.mkdtemp(prefix=f"vf-{sid}-", dir=user_root().parent if user_root().parent.exists() else None))
    try:
        (stage / "examples").mkdir(parents=True)
        ex_doc = {k: v for k, v in doc.items() if k not in ("showcase",)}
        (stage / "examples" / f"{slug}.json").write_text(json.dumps(ex_doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        ex = {"slug": slug, "title": title, "script": f"examples/{slug}.json", "shots": len(shots)}
        if timeline_of(work):
            ex["timeline"] = timeline_of(work)
        fin = work / "final.mp4"
        if fin.is_file():
            if _grab(fin, 2.0, stage / "examples" / f"{slug}.jpg"):
                ex["poster"] = f"examples/{slug}.jpg"
            if video:
                shutil.copy2(fin, stage / "examples" / f"{slug}.mp4")
                ex["video"] = f"examples/{slug}.mp4"
        s = {"id": sid, "name": name, "version": "1.0.0", "type": "explainer",
             "tagline": tagline or f"照着「{title}」的样子做",
             "summary": summary or (f"和「{title}」一样的画面风格、音色和节奏：{len(shots)} 个镜头，"
                                    f"{'、'.join(dict.fromkeys(LAYOUT_NAMES.get(sh.get('layout', 'photo'), sh.get('layout', 'photo')) for sh in shots))}等版式。"),
             "tags": (parent or {}).get("tags", []) + ["我的"], "author": os.environ.get("VF_AUTHOR", "我"),
             "input": (parent or {}).get("input") or {"hint": "写一个题目，或者贴上你的稿子", "accepts": ["topic", "script"]},
             "ratios": ratios, "minute": (parent or {}).get("minute") or {"minutes": [3, 5], "cost": "本地运行，免费"},
             "explainer": explainer, "accent": (parent or {}).get("accent") or (doc.get("theme") or {}).get("accent") or "#888888",
             "parent": (parent or {}).get("id"), "made_from": title, "examples": [ex]}
        (stage / "skill.json").write_text(json.dumps(s, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        inherited = rules_of(parent)
        how = (f"This skill was made from the video 「{title}」. Make new videos that feel like it: the same\n"
               f"look and voice (set by `vf new`), about the same length ({len(shots)} shots), and the same\n"
               f"shape, shot by shot:\n\n{structure_of(doc)}\n\n"
               "Keep the shape (where the hook, the numbers, the pictures and the ending fall) and the kinds\n"
               "of layout; write new words and find new pictures for the new topic. The full script is in\n"
               f"`examples/{slug}.json`.")
        if inherited:
            how += f"\n\nThe rules of the skill it came from ({parent['name']}):\n\n{inherited}"
        (stage / "SKILL.md").write_text(skill_md(s, how), encoding="utf-8")
        (stage / "DESCRIPTION.md").write_text(description_md(s), encoding="utf-8")
        errs, _ = check(stage)
        if errs:
            raise SystemExit("error: " + "; ".join(errs))
        d.parent.mkdir(parents=True, exist_ok=True)
        stage.chmod(0o755)
        shutil.move(str(stage), str(d))
    finally:
        if stage.exists():
            shutil.rmtree(stage, ignore_errors=True)
    return load(d, "yours")


# ------------------------------------------------------------------ making a skill: study a reference, start a draft, add examples

def _probe(video: Path) -> dict:
    r = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(video)],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"error: cannot read {video}: {r.stderr.strip()[-200:]}")
    j = json.loads(r.stdout)
    v = next((x for x in j.get("streams", []) if x.get("codec_type") == "video"), None)
    if not v:
        raise SystemExit(f"error: {video} has no picture")
    num, _, den = (v.get("avg_frame_rate") or "30/1").partition("/")
    try:
        fps = float(num) / float(den or 1)
    except (ValueError, ZeroDivisionError):
        fps = 30.0
    w, h = int(v["width"]), int(v["height"])
    rot = 0
    for sd in v.get("side_data_list") or []:
        if "rotation" in sd:
            rot = int(float(sd["rotation"]))
    rot = rot or int(float((v.get("tags") or {}).get("rotate", 0)))
    if abs(rot) % 180 == 90:
        w, h = h, w
    dur = float((j.get("format") or {}).get("duration") or v.get("duration") or 0)
    return {"duration": round(dur, 3), "w": w, "h": h, "fps": round(fps or 30.0, 3),
            "audio": any(x.get("codec_type") == "audio" for x in j.get("streams", []))}


def _nearest_ratio(w: int, h: int) -> str:
    return min(RATIOS, key=lambda r: abs(w / h - int(r.split(":")[0]) / int(r.split(":")[1])))


def _cuts(video: Path, threshold: float, dur: float, min_shot: float) -> list[tuple[float, float]]:
    """(time, strength) of each cut. A cut is a one-frame spike in picture change: above `threshold`, or a
    smaller spike well above the frames around it (a cut between two dark or paper backgrounds). An
    animation changes the picture over many frames, so it rarely spikes; when it does, it adds a row."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-threads", "4", "-i", str(video), "-an", "-threads", "4",
                        "-vf", "scale=320:-2,select='gte(scene,0)',metadata=print:key=lavfi.scene_score",
                        "-f", "null", "-"], capture_output=True, text=True)
    ts = [float(x) for x in re.findall(r"pts_time:([0-9.]+)", r.stderr)]
    ss = [float(x) for x in re.findall(r"scene_score=([0-9.]+)", r.stderr)]
    sc = list(zip(ts, ss))
    cuts, last = [], 0.0
    for i, (t, v) in enumerate(sc):
        around = sorted(x for _, x in sc[max(0, i - 8):i] + sc[i + 1:i + 9])
        med = around[len(around) // 2] if around else 0.0
        if (v >= threshold or (v >= 0.025 and v >= 5 * med + 0.02)) and t - last >= min_shot and dur - t >= min_shot:
            cuts.append((round(t, 3), round(v, 3)))
            last = t
    return cuts


def _frame(video: Path, at: float, out: Path, width: int = 720) -> bool:
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-threads", "4", "-ss", f"{max(at, 0):.3f}", "-i", str(video),
                        "-frames:v", "1", "-vf", f"scale={width}:-2", "-q:v", "3", str(out)], capture_output=True)
    return r.returncode == 0 and out.is_file()


def _sound(video: Path, dur: float) -> dict:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-vn",
                        "-af", "silencedetect=noise=-35dB:d=0.35,volumedetect", "-f", "null", "-"],
                       capture_output=True, text=True)
    starts = [float(x) for x in re.findall(r"silence_start: (-?[0-9.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([0-9.]+)", r.stderr)]
    quiet = [(max(a, 0.0), ends[k] if k < len(ends) else dur) for k, a in enumerate(starts)]
    heard = sum(b - a for a, b in quiet)
    mean = re.search(r"mean_volume: (-?[0-9.]+) dB", r.stderr)
    return {"present": round(max(0.0, 1 - heard / dur), 3) if dur else 0.0,
            "quiet": [[round(a, 2), round(b, 2)] for a, b in quiet if b - a >= 0.35][:40],
            "mean_db": float(mean.group(1)) if mean else None}


def _palette(video: Path, n: int = 6) -> list[dict]:
    r = subprocess.run(["ffmpeg", "-v", "error", "-threads", "4", "-i", str(video), "-an", "-vf", "fps=1,scale=24:24:flags=area",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    px = r.stdout
    pts = [tuple(px[i:i + 3]) for i in range(0, len(px) - 2, 3)]
    if not pts:
        return []
    bins: dict = {}
    for c in pts:
        k = (c[0] >> 4, c[1] >> 4, c[2] >> 4)
        bins[k] = bins.get(k, 0) + 1
    chosen: list = []
    for k, _ in sorted(bins.items(), key=lambda kv: -kv[1]):
        c = tuple(v * 16 + 8 for v in k)
        if all(sum((a - b) ** 2 for a, b in zip(c, o)) > 56 ** 2 for o in chosen):
            chosen.append(c)
        if len(chosen) == n:
            break
    share = [0] * len(chosen)
    for c in pts[::2]:
        share[min(range(len(chosen)), key=lambda i: sum((a - b) ** 2 for a, b in zip(c, chosen[i])))] += 1
    tot = sum(share) or 1
    rows = [{"hex": "#%02x%02x%02x" % c, "share": round(sh / tot, 3)} for c, sh in zip(chosen, share)]
    return sorted(rows, key=lambda x: -x["share"])


def _sheet(frames: list[list[Path]], labels: list[str], out: Path, w: int, h: int) -> bool:
    """One row per shot (its frames side by side, labelled), rows stacked."""
    args, parts, rows = [], [], []
    k = 0
    for r, (fs, lab) in enumerate(zip(frames, labels)):
        names = []
        for j, f in enumerate(fs):
            args += ["-i", str(f)]
            tag = f"f{k}"
            flt = f"[{k}:v]scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=0x222222"
            if j == 0:
                flt += (f",drawtext=text='{lab}':x=8:y=8:fontsize={max(16, w // 14)}:fontcolor=white"
                        ":box=1:boxcolor=black@0.65:boxborderw=6")
            parts.append(flt + f"[{tag}]")
            names.append(f"[{tag}]")
            k += 1
        parts.append("".join(names) + f"hstack=inputs={len(names)}[r{r}]" if len(names) > 1 else f"{names[0]}null[r{r}]")
        rows.append(f"[r{r}]")
    parts.append("".join(rows) + f"vstack=inputs={len(rows)}[out]" if len(rows) > 1 else f"{rows[0]}null[out]")
    out.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-threads", "4", *args, "-filter_complex", ";".join(parts),
                        "-map", "[out]", "-frames:v", "1", "-q:v", "4", str(out)], capture_output=True, text=True)
    return r.returncode == 0 and out.is_file()


def study(video: Path, out: Path, threshold: float = 0.3, min_shot: float = 0.5) -> dict:
    """Measure a reference video for making a skill like it. The agent reads the pictures; this only measures."""
    video = video.resolve()
    info = _probe(video)
    dur = info["duration"]
    if dur <= 0:
        raise SystemExit(f"error: {video}: no length")
    out.mkdir(parents=True, exist_ok=True)
    (out / "frames").mkdir(exist_ok=True)
    cuts = _cuts(video, threshold, dur, min_shot)
    edges = [0.0] + [t for t, _ in cuts] + [dur]
    strength = [1.0] + [v for _, v in cuts]
    shots = []
    for i, (a, b) in enumerate(zip(edges, edges[1:]), 1):
        sid = f"s{i:02d}"
        e = min(0.12, (b - a) * 0.15)
        fs = []
        for j, t in enumerate((a + e, (a + b) / 2, b - e - 0.04), 1):
            f = out / "frames" / f"{sid}-{j}.jpg"
            if _frame(video, t, f):
                fs.append(f)
        shots.append({"id": sid, "start": round(a, 2), "end": round(b, 2), "length": round(b - a, 2),
                      "cut": strength[i - 1], "frames": [str(f.relative_to(out)) for f in fs]})
    portrait = info["h"] > info["w"]
    fw = 240 if portrait else 400
    fh = int(round(fw * info["h"] / info["w"] / 2) * 2)
    sheets, per = [], (5 if portrait else 8)
    for p in range(0, len(shots), per):
        page = [s for s in shots[p:p + per] if s["frames"]]
        if not page:
            continue
        f = out / f"sheet-{p // per + 1:02d}.jpg"
        width = max(len(s["frames"]) for s in page)
        frames = [[out / x for x in s["frames"]] + [out / s["frames"][-1]] * (width - len(s["frames"])) for s in page]
        labels = [f"{s['id']}  {s['start']:.1f}-{s['end']:.1f}s" + ("  weak cut" if s["cut"] < 0.1 else "") for s in page]
        if _sheet(frames, labels, f, fw, fh):
            sheets.append(f.name)
    lengths = sorted(s["length"] for s in shots)
    rhythm = {"shots": len(shots), "average": round(dur / len(shots), 2), "median": lengths[len(lengths) // 2],
              "shortest": lengths[0], "longest": lengths[-1]}
    sound = _sound(video, dur) if info["audio"] else None
    colours = _palette(video)
    doc = {"schema": "viralfactory/study/v1", "source": str(video), "duration": dur, "size": [info["w"], info["h"]],
           "ratio": _nearest_ratio(info["w"], info["h"]), "fps": info["fps"], "rhythm": rhythm, "sound": sound,
           "colours": colours, "sheets": sheets, "shots": shots, "threshold": threshold}
    (out / "study.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    snd = ("no sound track" if not sound else
           f"sound present {sound['present'] * 100:.0f}% of the time, mean loudness {sound['mean_db']} dB"
           + (f"; quiet at {', '.join(f'{a:.1f}–{b:.1f}' for a, b in sound['quiet'][:8])}" if sound["quiet"] else ""))
    rows = "\n".join(f"| {s['id']} | {s['start']:.1f}–{s['end']:.1f} | {s['length']:.1f} | "
                     + ("weak" if s["cut"] < 0.1 else "") + " | " + " ".join(s["frames"]) + " |" for s in shots)
    md = f"""# Study of {video.name}

- {dur:.1f} s, {info['w']}×{info['h']} (closest ratio {doc['ratio']}), {info['fps']:g} fps
- {rhythm['shots']} rows: {rhythm['average']} s each on average (median {rhythm['median']}, shortest
  {rhythm['shortest']}, longest {rhythm['longest']}). A row starts at a one-frame jump in the picture.
  A "weak" cut is a small jump: often a real cut between two similar backgrounds, sometimes an
  animation inside one shot (an item flying in). Look at the sheets and merge rows that are one
  shot before you count the rhythm; a dissolve can hide a cut, so look for that too.
- {snd}. Near 100% means talking or music all the way through; you cannot hear it, so take the
  script from the subtitles on screen and ask the user about the voice if it matters.
- colours (share of the picture): {', '.join(f"{c['hex']} {c['share'] * 100:.0f}%" for c in colours)}

Sheets (one row per shot: its first, middle and last moment): {', '.join(sheets)}.
Full-size frames to read the words: `frames/<shot>-1/2/3.jpg`.

| row | time (s) | length | cut | frames |
| --- | --- | --- | --- | --- |
{rows}

## Read off the pictures (write it in notes.md beside this file)

1. Every shot: the words on screen (the subtitles are the script; titles and labels are the
   layout's text), what the picture is (photo, drawn graphic, chart, a face talking, text only),
   and the closest explainer layout.
2. The look: background, title colour and weight, boxes, stickers, a header or brand that
   repeats, how subtitles look.
3. The shape: the hook in the first 3 s, where numbers, comparisons and lists fall, the ending.
4. What kind of video it is, and whether ViralFactory can make it (skills/MAKING.md).
"""
    (out / "study.md").write_text(md, encoding="utf-8")
    return doc


def new_skill(sid: str, name: str, base: str | None = None, tagline: str = "", summary: str = "", style: str | None = None,
              speaker: str | None = None, ratios: list[str] | None = None, made_from: str = "",
              instruct: str | None = None) -> dict:
    """A draft explainer skill in your skills: the base's look and voice, no examples, "How to write it" to write."""
    if not ID_RE.match(sid):
        raise SystemExit("error: id: lowercase letters, digits and -, 2–41 characters")
    if (BUILTIN / sid).exists() or (user_root() / sid).exists():
        raise SystemExit(f"error: a skill {sid!r} exists; choose another id")
    b = resolve(base) if base else None
    if b and b.get("type", "explainer") != "explainer":
        raise SystemExit(f"error: {b['id']} makes {b.get('type')} videos; --base must be an explainer skill")
    exp = json.loads(json.dumps((b or {}).get("explainer") or
                                {"style": "pop", "voice": {"mode": "preset", "speaker": "Serena", "language": "Chinese"},
                                 "gap": 0.2, "subtitles": {"on": True, "max_chars": 14}}))
    if style:
        if style not in STYLE_NAMES:
            raise SystemExit(f"error: style is one of {', '.join(STYLE_NAMES)}")
        if style != exp.get("style"):
            exp.pop("theme", None)
            exp.pop("brand", None)
        exp["style"] = style
    if speaker:
        import voice as V
        if speaker not in {n for n, _d, _l in V.SPEAKERS}:
            raise SystemExit(f"error: speaker is one of {', '.join(n for n, _d, _l in V.SPEAKERS)}")
        v = exp.setdefault("voice", {"mode": "preset", "language": "Chinese"})
        if v.get("speaker") != speaker:
            v.pop("instruct", None)          # the base's delivery was written for its own voice
        v.update(speaker=speaker, mode="preset")
    if instruct is not None:
        v = exp.setdefault("voice", {"mode": "preset", "speaker": "Serena", "language": "Chinese"})
        if instruct.strip():
            v["instruct"] = instruct.strip()
        else:
            v.pop("instruct", None)
    ratios = ratios or (b or {}).get("ratios") or ["9:16"]
    bad = [r for r in ratios if r not in RATIOS]
    if bad:
        raise SystemExit(f"error: ratio is one of {', '.join(RATIOS)}")
    s = {"id": sid, "name": name, "version": "0.1.0", "type": "explainer",
         "tagline": tagline or "（一句话：做什么样的视频）", "summary": summary,
         "tags": [t for t in (b or {}).get("tags", []) if t != "我的"] + ["我的"], "author": os.environ.get("VF_AUTHOR", "我"),
         "input": (b or {}).get("input") or {"hint": "写一个题目，或者贴上你的稿子", "accepts": ["topic", "script"]},
         "ratios": ratios, "minute": (b or {}).get("minute") or {"minutes": [3, 5], "cost": "本地运行，免费"},
         "explainer": exp, "accent": (exp.get("theme") or {}).get("accent") or (b or {}).get("accent") or "#888888",
         "parent": (b or {}).get("id"), "made_from": made_from, "examples": []}
    inherited = rules_of(b)
    how = (f"{WRITE_ME}\n(Draft. Write here how to make this kind of video, for any topic: the arc, how many lines,\n"
           "which layout carries which beat, the tone, the fact rules. Then delete these two lines.)")
    if inherited:
        how += f"\n\nStarting point, the rules of 「{b['name']}」:\n\n{inherited}"
    d = user_root() / sid
    d.mkdir(parents=True)
    (d / "examples").mkdir()
    (d / "skill.json").write_text(json.dumps(s, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (d / "SKILL.md").write_text(skill_md(s, how), encoding="utf-8")
    (d / "DESCRIPTION.md").write_text(description_md(s, draft=True), encoding="utf-8")
    return load(d, "yours")


def add_example(ref: str, work: Path, slug: str | None = None, video: bool = True, replace: bool = False) -> dict:
    """A finished work made with the skill → one of its examples; SKILL.md and DESCRIPTION.md list it."""
    s = resolve(ref)
    d = Path(s["dir"])
    work = work.resolve()
    f, fin = work / "explainer.json", work / "final.mp4"
    if not f.is_file():
        raise SystemExit(f"error: {work} is not an explainer work (no explainer.json)")
    if not fin.is_file():
        raise SystemExit(f"error: {work} has no final.mp4 yet (vf make it first)")
    doc = json.loads(f.read_text(encoding="utf-8"))
    if not doc.get("shots"):
        raise SystemExit("error: the work has no shots")
    base = re.sub(r"[^a-z0-9-]+", "-", (slug or work.name.split("--")[-1]).lower()).strip("-") or "example"
    exs = [x for x in s.get("examples") or []]
    taken = {x.get("slug") for x in exs}
    sl = base
    if base in taken and not replace:
        k = 2
        while f"{base}-{k}" in taken:
            k += 1
        sl = f"{base}-{k}"
    (d / "examples").mkdir(exist_ok=True)
    ex_doc = {k: v for k, v in doc.items() if k not in ("showcase", "making", "made_skill")}
    ex_doc["template"] = s["id"]
    (d / "examples" / f"{sl}.json").write_text(json.dumps(ex_doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    ex = {"slug": sl, "title": doc.get("title") or work.name, "script": f"examples/{sl}.json", "shots": len(doc["shots"])}
    tl = timeline_of(work)
    if tl:
        ex["timeline"] = tl
    if _grab(fin, 2.0, d / "examples" / f"{sl}.jpg"):
        ex["poster"] = f"examples/{sl}.jpg"
    if video:
        shutil.copy2(fin, d / "examples" / f"{sl}.mp4")
        ex["video"] = f"examples/{sl}.mp4"
    elif (d / "examples" / f"{sl}.mp4").exists():
        (d / "examples" / f"{sl}.mp4").unlink()
    exs = [x for x in exs if x.get("slug") != sl] + [ex]
    meta = json.loads((d / "skill.json").read_text(encoding="utf-8"))
    meta["examples"] = exs
    (d / "skill.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if doc.get("template") == s["id"] and not doc.get("made_skill"):
        doc["made_skill"] = s["id"]          # the trial video of this skill: the gallery links the work to it
        tmp = f.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        os.replace(tmp, f)
    md = (d / "SKILL.md").read_text(encoding="utf-8")
    (d / "SKILL.md").write_text(_set_section(md, "Examples", f"{EXAMPLES_INTRO}\n\n{_example_lines(exs)}"), encoding="utf-8")
    if (d / "DESCRIPTION.md").is_file():
        dm = (d / "DESCRIPTION.md").read_text(encoding="utf-8")
        (d / "DESCRIPTION.md").write_text(_set_section(dm, "效果展示", _shows(exs)), encoding="utf-8")
    return load(d, s.get("origin", ""))


# ------------------------------------------------------------------ cli

def summary_row(s: dict) -> dict:
    e = s.get("explainer") or {}
    return {"id": s["id"], "name": s["name"], "type": s.get("type", "explainer"), "version": s.get("version", "1"),
            "origin": s["origin"], "tagline": s.get("tagline", ""), "tags": s.get("tags", []),
            "ratios": s.get("ratios", []), "style": e.get("style"), "voice": (e.get("voice") or {}).get("speaker"),
            "accepts": (s.get("input") or {}).get("accepts", []), "hint": (s.get("input") or {}).get("hint", ""),
            "dir": s["dir"], "skill_md": str(Path(s["dir"]) / "SKILL.md")}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list").add_argument("--json", action="store_true")
    sub.add_parser("show").add_argument("ref")
    sub.add_parser("check").add_argument("dir")
    a = sub.add_parser("pack"); a.add_argument("ref"); a.add_argument("-o", "--out")
    a.add_argument("--studio"); a.add_argument("--no-video", action="store_true")
    a = sub.add_parser("install"); a.add_argument("src"); a.add_argument("--as", dest="as_id")
    a.add_argument("--force", action="store_true"); a.add_argument("--agent", action="append", choices=sorted(AGENT_DIRS))
    a = sub.add_parser("from-work"); a.add_argument("work"); a.add_argument("--id", required=True)
    a.add_argument("--name", required=True); a.add_argument("--tagline", default=""); a.add_argument("--summary", default="")
    a.add_argument("--no-video", action="store_true")
    a = sub.add_parser("study"); a.add_argument("video"); a.add_argument("-o", "--out", required=True)
    a.add_argument("--threshold", type=float, default=0.3); a.add_argument("--min-shot", type=float, default=0.5)
    a = sub.add_parser("new"); a.add_argument("id"); a.add_argument("--name", required=True); a.add_argument("--base")
    a.add_argument("--tagline", default=""); a.add_argument("--summary", default=""); a.add_argument("--style")
    a.add_argument("--speaker"); a.add_argument("--instruct"); a.add_argument("--ratio", action="append")
    a.add_argument("--made-from", default="")
    a = sub.add_parser("add-example"); a.add_argument("ref"); a.add_argument("work"); a.add_argument("--slug")
    a.add_argument("--no-video", action="store_true"); a.add_argument("--replace", action="store_true")
    args = p.parse_args()
    if args.cmd == "list":
        rows = [summary_row(s) for s in all_skills()]
        if args.json:
            print(json.dumps(rows, ensure_ascii=False, indent=1))
        else:
            for r in rows:
                print(f"{r['id']:16} {r['name']:8} {r['type']:9} {'/'.join(r['ratios']) or '-':11} {r['origin']:8} {r['tagline']}")
        return
    if args.cmd == "show":
        s = resolve(args.ref)
        d = Path(s["dir"])
        print(f"{s['name']} ({s['id']} {s.get('version', '')}, {s['origin']})  {d}")
        print((d / "DESCRIPTION.md").read_text(encoding="utf-8") if (d / "DESCRIPTION.md").is_file() else s.get("tagline", ""))
        return
    if args.cmd == "check":
        errs, warns = check(Path(args.dir))
        for w in warns:
            print(f"warning: {w}")
        for e in errs:
            print(f"error: {e}")
        if errs:
            sys.exit(1)
        print("fine" if not warns else "fine, with the warnings above")
        return
    if args.cmd == "pack":
        print(pack(args.ref, Path(args.out).resolve() if args.out else None,
                   Path(args.studio).resolve() if args.studio else None, not args.no_video))
        return
    if args.cmd == "install":
        s = install(Path(args.src).resolve(), args.as_id, args.force, args.agent)
        print(f"installed {s['name']} ({s['id']}) → {s['dir']}")
        for w in s["warnings"]:
            print(f"note: {w}")
        for ln in s["linked"]:
            print(f"linked for the agent: {ln}")
        return
    if args.cmd == "from-work":
        s = from_work(Path(args.work), args.id, args.name, args.tagline, args.summary, not args.no_video)
        print(f"made {s['name']} ({s['id']}) → {s['dir']}\nread and adjust its SKILL.md, then `vf skill pack {s['id']}` to share it")
        return
    if args.cmd == "study":
        out = Path(args.out).resolve()
        doc = study(Path(args.video), out, args.threshold, args.min_shot)
        r = doc["rhythm"]
        print(f"{doc['duration']:.1f} s {doc['ratio']}, {r['shots']} shots ({r['average']} s each) → {out / 'study.md'}; "
              f"sheets: {', '.join(doc['sheets'])}")
        return
    if args.cmd == "new":
        s = new_skill(args.id, args.name, args.base, args.tagline, args.summary, args.style, args.speaker, args.ratio,
                      args.made_from, args.instruct)
        print(f"draft {s['name']} ({s['id']}) → {s['dir']}\nwrite \"How to write it\" in its SKILL.md; make a trial video "
              f"with `vf new DIR --skill {s['id']}`, then `skills.py add-example {s['id']} DIR`")
        return
    if args.cmd == "add-example":
        s = add_example(args.ref, Path(args.work), args.slug, not args.no_video, args.replace)
        ex = s["examples"][-1] if s.get("examples") else {}
        print(f"{s['name']} ({s['id']}): example {ex.get('slug')} added ({len(s.get('examples') or [])} in all)")
        errs, warns = check(Path(s["dir"]))
        for w in warns:
            print(f"warning: {w}")
        for e in errs:
            print(f"error: {e}")


if __name__ == "__main__":
    main()
