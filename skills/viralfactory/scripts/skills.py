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

  skills.py study VIDEO -o DIR [--threshold 0.3] [--min-shot 0.5] [--no-media]
                                            a reference video measured: its cuts, one row of frames per
                                            shot (sheet-NN.jpg), how each shot comes in (strips-NN.jpg),
                                            rhythm and colours; with the study environment also what is
                                            said, the subtitles and titles on screen (place, size,
                                            colour), per-shot colour and texture, template frames and
                                            bars (study.md → timeline.md, script.md, look.md,
                                            look-draft.json)
  skills.py new ID --name NAME [--base REF] [--tagline T] [--summary S] [--style S] [--speaker V]
                [--instruct "how the voice speaks"] [--ratio R]... [--made-from TEXT]
                                            a draft skill in your skills: the base's look and voice,
                                            no examples yet, "How to write it" left for you to write
  skills.py look REF --from LOOK.json|WORK_DIR
                                            give a skill its look: a look file, or the look you tuned in a
                                            project (its explainer.json); the pictures it names come along
  skills.py compare REFERENCE TRIAL -o DIR  a trial video (or work folder) beside its reference: matched
                                            moments side by side (DIR/compare-NN.jpg) and the measured
                                            differences (DIR/compare.md)
  skills.py add-example REF WORK_DIR [--slug S] [--no-video] [--replace]
                                            a finished video made with the skill becomes one of its
                                            examples (script, poster, film); SKILL.md and DESCRIPTION.md follow

Python standard library and ffmpeg only; the study's speech and text reading runs study_media.py in
the study environment (`vf.py setup --install --study`) when it is there.
"""
from __future__ import annotations

import argparse
import html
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
# what a skill package may hold: words, data, pictures, music, films — nothing that runs
ALLOWED = {".md", ".json", ".txt", ".jpg", ".jpeg", ".png", ".webp", ".mp4",
           ".mp3", ".m4a", ".ogg"}   # a skill's music under the voice (explainer.music)
MAX_PACKAGE = 400 << 20          # bytes, unpacked
MAX_FILES = 400
AGENT_DIRS = {"claude": Path.home() / ".claude" / "skills",
              "codex": Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "skills",
              "agents": Path.home() / ".agents" / "skills"}


def user_root() -> Path:
    return Path(os.environ.get("VF_HOME") or Path.home() / ".viralfactory") / "skills"


def vf_home() -> Path:
    return Path(os.environ.get("VF_HOME") or Path.home() / ".viralfactory")


def studio_root() -> Path:
    """The user's studio (the web page's folder: examples and works/): the one `vf studio` last served,
    else $VF_HOME/studio. Videos started without a folder go in its works/, so they show in 我的作品."""
    try:
        last = (vf_home() / "studio.txt").read_text(encoding="utf-8").strip()
        if last and Path(last).is_dir():
            return Path(last)
    except OSError:
        pass
    return vf_home() / "studio"


def remember_studio(d: Path) -> None:
    try:
        vf_home().mkdir(parents=True, exist_ok=True)
        (vf_home() / "studio.txt").write_text(str(d.resolve()) + "\n", encoding="utf-8")
    except OSError:
        pass


def new_work_dir() -> Path:
    """A fresh folder in the studio's works/, named like the ones the web page makes."""
    w = studio_root() / "works"
    w.mkdir(parents=True, exist_ok=True)
    base = time.strftime("%Y%m%d-%H%M%S")
    d, k = w / base, 2
    while d.exists():
        d, k = w / f"{base}-{k}", k + 1
    return d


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
    if s.get("type") not in ("explainer", "recast", "watch"):
        errs.append("skill.json type: explainer, recast or watch")
    if s.get("type") == "explainer":
        bad = [r for r in s.get("ratios") or [] if r not in RATIOS]
        if not s.get("ratios") or bad:
            errs.append(f"skill.json ratios: some of {', '.join(RATIOS)}")
        if not (s.get("explainer") or {}).get("style"):
            warns.append("skill.json explainer.style missing: the default look (pop) is used")
        offered = s.get("styles")
        if offered is not None and not (isinstance(offered, list) and all(x in STYLE_NAMES for x in offered)):
            errs.append(f"skill.json styles: the other looks the skill offers (vf new --style S), some of {', '.join(STYLE_NAMES)}")
        look = (s.get("explainer") or {}).get("look")
        if look:
            sys.path.insert(0, str(HERE))
            import explainer as X   # noqa: E402  (the page's own rules for a look)
            errs += [f"skill.json explainer.{p}" for p in X.look_problems(look, d)]
        mus = (s.get("explainer") or {}).get("music")
        if mus:
            sys.path.insert(0, str(HERE))
            import explainer as X   # noqa: E402
            errs += [f"skill.json explainer.{p}" for p in X.music_problems(d, mus)]
            if not mus.get("credit") and X.needs_credit({"license": (mus.get("source") or {}).get("license") or "cc by"}):
                warns.append("skill.json explainer.music has no credit: a CC BY piece must be credited")
        # the skill's own checks (vf plan refuses a card while they fail): the block itself, then its examples' shape
        sys.path.insert(0, str(HERE))
        import explainer as X   # noqa: E402
        chk = s.get("checks")
        bad = X.checks_problems(chk)
        errs += [f"skill.json {p}" for p in bad]
        if chk is None and "topic" in ((s.get("input") or {}).get("accepts") or []):
            warns.append('skill.json has no checks: state the shape of a good script of this kind, e.g. "checks": '
                         '{"shots": [14, 24], "line_chars": [6, 22], "story": true, "brief": true, "hook_chars": 16, "payoff_by": 8, '
                         '"median_shot": 3.2} (skills/README.md)')
        elif isinstance(chk, dict) and not bad:
            for e in s.get("examples") or []:
                p = (d / e["script"]).resolve() if e.get("script") else None
                if not p or not p.is_file() or d.resolve() not in p.parents:
                    continue
                try:
                    ex = json.loads(p.read_text(encoding="utf-8"))
                    ex.setdefault("subtitles", {})
                except ValueError:
                    errs.append(f"example {e.get('title', '?')}: {e['script']} is not JSON")
                    continue
                if e.get("checks") is False:      # an older example kept for its look, made before these rules
                    continue
                errs += [f"example {e.get('slug') or e.get('title', '?')} fails the skill's checks: {x}" for x in X.shape_problems(ex, chk)]
    md = d / "SKILL.md"
    if not md.is_file():
        errs.append("no SKILL.md (the agent's instructions)")
    else:
        fm = frontmatter(md.read_text(encoding="utf-8"))
        if not fm.get("name") or not fm.get("description"):
            errs.append("SKILL.md: front matter needs name and description")
        elif fm["name"] != f"vf-{sid}":
            warns.append(f"SKILL.md name is {fm['name']!r}; vf-{sid} keeps it apart from other skills")
        mdt = md.read_text(encoding="utf-8")
        if WRITE_ME in mdt:
            warns.append("SKILL.md \"How to write it\" is still the draft (write it, then remove the vf:write-me line)")
        accepts = (s.get("input") or {}).get("accepts") or []
        if s.get("type", "explainer") == "explainer" and "topic" in accepts and "story.md" not in mdt:
            warns.append("SKILL.md has no story part: open \"How to write it\" with **The story** (the story engine, "
                         "references/story.md) and have step 2 outline DIR/story.md first")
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
        if e.get("film_url") and not str(e["film_url"]).startswith("https://"):
            warns.append(f"example {e.get('title', '?')}: film_url should be an https:// address")
        elif (e.get("film_url") and e.get("poster") and desc.is_file()
              and html.escape(e["film_url"]) not in desc.read_text(encoding="utf-8")):
            warns.append(f"example {e.get('title', '?')}: its poster in DESCRIPTION.md does not open its film_url; "
                         "write the 效果展示 section again (add-example does it)")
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
                # the master can be large (fine silk, grain): ship a preview, kept in the studio's cache
                film = preview_film(film, studio / "_gallery" / "previews" / f"{e['studio']}.mp4")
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


def preview_cached(src: Path, dst: Path) -> Path | None:
    """The film preview_film would give, when it is already made (no work): dst or src; None when not made yet."""
    if dst.is_file() and dst.stat().st_mtime >= src.stat().st_mtime:
        return dst if dst.stat().st_size < src.stat().st_size else src
    return None


def preview_film(src: Path, dst: Path) -> Path:
    """A preview of a finished film for sharing (a few MB a minute): dst, or src when that is not smaller."""
    if (have := preview_cached(src, dst)) is not None:
        return have
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(f".{dst.stem}.part.mp4")
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-threads", "4", "-i", str(src), "-vf", "scale='min(1080,iw)':-2",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "26", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(tmp)], capture_output=True)
    if r.returncode == 0 and tmp.is_file() and tmp.stat().st_size < src.stat().st_size:
        os.replace(tmp, dst)
        return dst
    tmp.unlink(missing_ok=True)
    return src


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
STYLE_NAMES = {"pop": "波普", "news": "新闻", "paper": "手账", "neon": "霓虹", "bold": "撞色", "minimal": "极简", "cinema": "电影感", "gold": "黑金", "navy": "科技蓝",
               "hand": "手写", "terminal": "终端绿", "dossier": "档案", "ink": "水墨", "glass": "玻璃紫", "graphite": "石墨", "lime": "荧光绿",
               "night": "夜色插画", "pixel": "像素", "chalk": "黑板"}


WRITE_ME = "<!-- vf:write-me -->"
EXAMPLES_INTRO = ("Finished scripts made with this skill: learn their look, their layouts and how a shot is built, never "
                  "their words. One marked *older* was made before the opening and pace rules of references/story.md "
                  "(its first seconds and its pace are slower than they now ask): take only its look.")


def _example_lines(exs: list) -> str:
    return "\n".join(f"- `{x['script']}` — {x.get('title', '')}" + (f" ({x['shots']} shots)" if x.get("shots") else "")
                     + (" *older*" if x.get("checks") is False else "")
                     for x in exs if x.get("script")) or "- (none yet)"


def _shows(exs: list) -> str:
    """The examples as rows of posters with their titles; a poster opens its film when the skill has one to open
    (film_url: a published copy, for the built-in skills; video: the preview a shared skill carries)."""
    cells = []
    for x in exs:
        if not x.get("poster"):
            continue
        t = html.escape(str(x.get("title", "")))
        img = f'<img src="{html.escape(x["poster"])}" height="200" alt="{t}">'
        film = x.get("film_url") or x.get("video")
        if film:
            img = f'<a href="{html.escape(film)}">{img}</a>'
        cells.append(f'<td align="center" valign="top">{img}<br><sub>{t}</sub></td>')
    if not cells:
        return "（还没有示例）"
    rows = ["<tr>\n" + "\n".join(cells[i:i + 4]) + "\n</tr>" for i in range(0, len(cells), 4)]
    playable = any(x.get("poster") and (x.get("film_url") or x.get("video")) for x in exs)
    return ("点海报可以有声播放示例片。\n\n" if playable else "") + "<table>\n" + "\n".join(rows) + "\n</table>"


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
    mute = v.get("off") is True        # no voice: the subtitles carry the script over the music
    song = "song" in ((s.get("input") or {}).get("accepts") or [])     # a lyric video of the user's own song
    what = (f"a lyric video ({'/'.join(ratios)}, MP4, the length of the stretch of the song) from the user's own song "
            "and its lyrics: the words set as moving type, each character in as it is sung, cut on the beat, over "
            "pictures, footage or backdrops drawn by code") if song else ("a video told in subtitles over music, no voice "
            f"({'/'.join(ratios)}, MP4, one to three minutes) from a topic or the user's own script: flat scenes drawn by code, "
            "a counter, subtitles and music") if mute else (
            f"a voice-over explainer video ({'/'.join(ratios)}, MP4, about a minute) from a topic or the user's own script: "
            "a local TTS voice, real pictures, code-drawn shots and subtitles")
    desc = (f"{s['name']}（ViralFactory 技能）：{s['tagline']}。{s.get('summary', '')} Makes {what}. Use it when the user asks "
            f"for a {s['name']} video, a video like its examples, or names this skill. Needs the ViralFactory runtime (vf).").replace('"', "'")
    steps = (f"""1. Start: `vf new --skill {s['id']} --song SONG --lyrics LYRICS.txt` (or `--lrc FILE.lrc`)
   `--title "…" --artist "…"`, and `--start S --end S` for the stretch of the song (seconds). `--ratio` one of
   {', '.join(ratios)}. Not installed? Pass this folder's path to `--skill` instead of the id. It copies the song
   in, measures it (beats; with the study environment, what is sung) and writes one timed `lyric` shot per line.
2. Check the timing: `python3 <viralfactory>/scripts/lyrics.py DIR --check`, line by line (below).
3. Set each shot by the rules below and the explainer guide (`<viralfactory>/types/explainer/README.md`,
   "Lyric videos"): its key words (`**…**`), `form`, `label`, picture, clip or backdrop.
4. Check it: `python3 <viralfactory>/scripts/explainer.py check DIR`, and look at a few shots:
   `python3 <viralfactory>/scripts/explainer.py still DIR s05 --at 3` (a JPG in `DIR/render/`).
5. Plan: give each shot a `brief` (one plain sentence in the user's language: what is on screen and what
   happens), then `vf plan DIR`: a still of every shot, storyboard sheets in `DIR/plan/` and a 创作规划 card
   in the editor's chat. Show the user the storyboard (outside the editor, the sheets' paths) and end your
   turn: make nothing before their yes (the card's 开始制作, or yes in words, recorded with `card.py decide`).
   On 要改, change what they asked and plan again.
6. Make it: `vf make DIR` → `DIR/final.mp4` (render, the song, export; a few minutes).
   `vf open DIR` is the editor: preview, change any shot, chat, export again.

Nothing costs money; only picture searches leave the machine, never the song. Show the user the film and the
timing table when done.""" if song else f"""1. Start: `vf new --skill {s['id']}` with `--topic "…"` (you write the script) or
   `--script FILE` (the user's own words, kept word for word). `--ratio` one of
   {', '.join(ratios)}. Not installed? Pass this folder's path to `--skill` instead of the id.
2. With `--topic`, choose the angle first (`<viralfactory>/references/topics.md`; propose a few when the
   topic is broad), then outline the story in `DIR/story.md` by `<viralfactory>/references/story.md` (the
   hook and frame 0, the first payoff by 8 s, what pushes back, the turn, the ending) and pass its checks. Then
   write `DIR/explainer.json` by the rules below and the explainer guide
   (`<viralfactory>/types/explainer/README.md`, "Scenes"): one shot per subtitle line, its
   scene (set, people, props, tags) or layout, the counter. Facts must be right.
3. Check it: `python3 <viralfactory>/scripts/explainer.py check DIR`, and look at a few shots:
   `python3 <viralfactory>/scripts/explainer.py still DIR s05` (a JPG in `DIR/render/`).
4. Plan: give each shot a `brief` (one plain sentence in the user's language: what is on screen and what
   happens), then `vf plan DIR`: a still of every shot, storyboard sheets in `DIR/plan/`, the first three
   seconds (`DIR/plan/opening.jpg`) and a 创作规划 card in the editor's chat. With a script you wrote, first
   `vf plan DIR --draft` and have a fresh viewer judge it (`<viralfactory>/references/viewer-review.md`); fix
   what it flags, then plan. Show the user the storyboard (outside the editor, the sheets' paths) and end your
   turn: make nothing before their yes (the card's 开始制作, or yes in words, recorded with `card.py decide`).
   On 要改, change what they asked and plan again. On 按修改重出规划 (their edits on the shots), run
   `vf apply-plan DIR`, give the changed shots their briefs and pictures, and plan again.
5. Make it: `vf make DIR` → `DIR/final.mp4` (render, subtitles, music, export; a few minutes).
   `vf open DIR` is the editor: preview, change any shot, chat, export again.

Nothing costs money and nothing leaves the machine (the flat icon set is fetched once). Show the
user the film and the script shot by shot when done.""" if mute else f"""1. Start: `vf new --skill {s['id']}` with `--topic "…"` (you write the script) or
   `--script FILE` (the user's own words, kept word for word). `--ratio` one of
   {', '.join(ratios)}; `--speaker` one of `vf voices`. Not installed? Pass this folder's path to
   `--skill` instead of the id.
2. With `--topic`, choose the angle first (`<viralfactory>/references/topics.md`; propose a few when the
   topic is broad), then outline the story in `DIR/story.md` by `<viralfactory>/references/story.md` (the
   hook and frame 0, the first payoff by 8 s, what pushes back, the turn, the ending) and pass its checks. Then
   write `DIR/explainer.json` by the rules below and the explainer guide
   (`<viralfactory>/types/explainer/README.md`): one shot per spoken line, its layout, the
   words on screen and a picture search. Facts must be right.
3. Pictures: `vf pictures DIR`, look at `DIR/media/search/sheet.jpg`, then `vf pick DIR s01=2 …`.
   Then look at each pick in its shot (`python3 <viralfactory>/scripts/explainer.py still DIR sNN`) and
   record a verdict: `vf review DIR s01=ok s03=cut:0.4,0.3 s05=alt:2 s07=search:"…"` (fits / frame it on
   its subject / another candidate / search again with these words); `vf plan` waits for every pick's verdict.
4. Plan: give each shot a `brief` (one plain sentence in the user's language: what is on screen and what
   happens), then `vf plan DIR`: a still of every shot, storyboard sheets in `DIR/plan/`, the first three
   seconds (`DIR/plan/opening.jpg`) and a 创作规划 card in the editor's chat. With a script you wrote, first
   `vf plan DIR --draft` and have a fresh viewer judge it (`<viralfactory>/references/viewer-review.md`); fix
   what it flags, then plan. Show the user the storyboard (outside the editor, the sheets' paths) and end your
   turn: make nothing before their yes (the card's 开始制作, or yes in words, recorded with `card.py decide`).
   On 要改, change what they asked and plan again. On 按修改重出规划 (their edits on the shots), run
   `vf apply-plan DIR`, give the changed shots their briefs and pictures, and plan again.
5. Make it: `vf make DIR` → `DIR/final.mp4` (voice, render, subtitles, export; a few minutes).
   `vf open DIR` is the editor: preview, change any shot, chat, export again.

Nothing costs money; only picture searches leave the machine. Show the user the film and the
script shot by shot when done.""")
    ex_lines = _example_lines(exs)
    look = _look_lines(e)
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

{steps}

## How to write it

{how_to_write.strip()}

## Look and voice (already set by `vf new`)

{chr(10).join('- ' + x for x in look)}

## Examples

{EXAMPLES_INTRO}

{ex_lines}
"""


def _look_lines(e: dict) -> list[str]:
    """The "Look and voice" lines of SKILL.md, from skill.json's explainer part."""
    v = e.get("voice") or {}
    lk = e.get("look") or {}
    if lk:
        bg = lk.get("background") or {}
        fonts = lk.get("fonts") or {}
        parts = [f"its own look (`explainer.look` in skill.json), from style `{lk.get('base', e.get('style', 'pop'))}`"]
        if bg:
            parts.append(f"background {bg.get('kind', 'solid')} {bg.get('color') or ', '.join(bg.get('colors') or [])}".rstrip())
        if fonts:
            parts.append("fonts " + ", ".join(f"{k} {f}" for k, f in fonts.items()))
        if (lk.get("colors") or {}).get("accent"):
            parts.append(f"accent {lk['colors']['accent']}")
        if lk.get("window"):
            parts.append("a picture window")
        out = ["; ".join(parts)]
    else:
        out = [f"style `{e.get('style', 'pop')}` ({STYLE_NAMES.get(e.get('style', 'pop'), '')})"]
        if e.get("theme"):
            out.append("theme " + ", ".join(f"{k} {val}" for k, val in e["theme"].items()))
    if (lk.get("lyric") or {}) or e.get("song"):
        out.append("no voice, no subtitles, no sound effects: the user's song is the sound (`song`, at full level; the "
                   "export levels the film to -14 LUFS); each line is timed by the singing")
    elif v.get("off") is True:
        out.append(f"no voice (voice.off): each line stays up {v.get('read_cps', 5.5)} characters a second, at least "
                   f"{v.get('read_min', 1.6)} s; music at full level")
    else:
      import voice as V
      out.append((f"voice: {V.HOUSE}, the default of every skill (a new project already has it: leave `--speaker` out; it is "
                  "said one way, so `instruct` and `tone` do nothing). This skill's own voice, when the user asks for it: "
                  if v.get("mode", "preset") == "preset" and v.get("language", "Chinese") == "Chinese" and v.get("speaker") != V.HOUSE
                  else "voice ")
                 + f"{v.get('speaker', 'Serena')}" + (f": {v['instruct']}" if v.get("instruct") else "")
                 + (f"; played at {v['rate']}× (keep it)" if v.get("rate") and float(v["rate"]) != 1 else "")
                 + ("; silence around lines cut (trim)" if v.get("trim") else "")
                 + (f"; loudness {v['loudness']} LUFS" if v.get("loudness") is not None else ""))
    m = e.get("music") or {}
    if m.get("src"):
        out.append(f"music{'' if v.get('off') is True else ' under the voice'}: {m.get('credit') or Path(m['src']).name}"
                   + (f", {m['under']} dB under it" if m.get("under") is not None and m.get("volume") is None else "")
                   + " (keep it, or `vf music` for another piece of the same kind)")
    if (e.get("subtitles") or {}).get("max_chars"):
        out.append(f"subtitles at most {e['subtitles']['max_chars']} characters a line")
    if e.get("gap") is not None:
        out.append(f"{e['gap']} s between lines")
    return out


def description_md(s: dict, draft: bool = False) -> str:
    """The page people read before they use the skill."""
    exs = s.get("examples") or []
    m = (s.get("minute") or {}).get("minutes") or [3, 5]
    shows = _shows(exs)
    ratios = "、".join({"9:16": "9:16 竖屏", "16:9": "16:9 横屏", "1:1": "1:1 方形", "3:4": "3:4 竖版", "4:3": "4:3 横版"}.get(r, r)
                      for r in s.get("ratios") or [])
    hint = (s.get("input") or {}).get("hint", "一个题目，或者你自己的稿子")
    mark = "<!-- vf:description-template -->\n" if draft else ""
    cover = f"![{s['name']}](cover.jpg)\n\n" if s.get("dir") and (Path(s["dir"]) / "cover.jpg").is_file() else ""
    return f"""{mark}# {s['name']}

> {s['tagline']}

{cover}## 能做什么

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
        line = re.sub(r"[|｜]", "", _plain(sh.get("line")))   # a subtitle break mark is not said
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


def work_checks(doc: dict, parent: dict | None) -> dict:
    """A skill made from a work checks for its shape: about as many shots (a third either way) and lines about as long
    as the work's (a quarter either way, or the parent's range when it is wider), the parent's story and brief rules."""
    sys.path.insert(0, str(HERE))
    import explainer as X   # noqa: E402
    pc = (parent or {}).get("checks") or {}
    n = len(doc.get("shots") or [])
    out = {"shots": [max(1, int(n * 0.67)), max(1, int(n * 0.67), round(n * 1.33 + 0.5))]}
    lens = [X.line_chars(s["line"]) for s in doc.get("shots") or [] if str(s.get("line", "")).strip()]
    if lens and not X.english(doc) and (doc.get("voice") or {}).get("mode") != "recording" and not X.song_of(doc):
        lo, hi = int(min(lens[:-1] or lens) * 0.75), -(-max(lens) * 5 // 4)     # a quarter either way: one film is narrow
        if pc.get("line_chars"):
            lo, hi = min(lo, pc["line_chars"][0]), max(hi, pc["line_chars"][1])
        out["line_chars"] = [max(1, lo), max(1, lo, hi)]
    out["story"] = pc.get("story", True)
    out["brief"] = pc.get("brief", True)
    out.update({k: pc[k] for k in ("hook_chars", "payoff_by", "median_shot")      # the parent's opening and pace,
                if k in pc and not X.pace_problems(doc, {k: pc[k]})})                # where the work itself meets them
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
             "checks": work_checks(doc, parent), "explainer": explainer, "accent": (parent or {}).get("accent") or (doc.get("theme") or {}).get("accent") or "#888888",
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
        # repeated frames (a 30 fps film in a 60 fps file) score 0 between the moving ones: a spike must also
        # stand out from the frames that move
        moving = sorted(x for _, x in sc[max(0, i - 12):i] + sc[i + 1:i + 13] if x > 0.002)
        mmed = moving[len(moving) // 2] if moving else 0.0
        if (v >= threshold or (v >= 0.025 and v >= 5 * med + 0.02 and v >= 2.5 * mmed)) and t - last >= min_shot and dur - t >= min_shot:
            cuts.append((round(t, 3), round(v, 3)))
            last = t
    return cuts


def _frame(video: Path, at: float, out: Path, width: int = 720) -> bool:
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-threads", "4", "-ss", f"{max(at, 0):.3f}", "-i", str(video),
                        "-frames:v", "1", "-vf", f"scale={width}:-2", "-q:v", "3", str(out)], capture_output=True)
    return r.returncode == 0 and out.is_file()


def _title_block(m: dict) -> tuple[float, list[float]] | None:
    """The first title on screen with all its rows: a moment inside it and the box around them (frame shares)."""
    cues = [c for c in ((m or {}).get("text") or {}).get("cues") or [] if c.get("kind") == "title" and not c.get("vertical")]
    if not cues:
        return None
    first = min(cues, key=lambda c: (c["start"], c["box"][1]))
    rows = [c for c in cues if c["start"] < first["end"] and c["end"] > first["start"]]
    box = [min(c["box"][0] for c in rows), min(c["box"][1] for c in rows),
           max(c["box"][2] for c in rows), max(c["box"][3] for c in rows)]
    return (max(c["start"] for c in rows) + min(c["end"] for c in rows)) / 2, box


def _title_close(video: Path, at: float, box: list[float], out: Path, width: int = 960) -> bool:
    """The title at full size (a little around it), `width` pixels wide."""
    x0, y0, x1, y1 = max(0.0, box[0] - 0.04), max(0.0, box[1] - 0.025), min(1.0, box[2] + 0.04), min(1.0, box[3] + 0.025)
    vf = f"crop=iw*{x1 - x0:.4f}:ih*{y1 - y0:.4f}:iw*{x0:.4f}:ih*{y0:.4f},scale={width}:-2"
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-threads", "4", "-ss", f"{max(at, 0):.3f}", "-i", str(video),
                        "-frames:v", "1", "-vf", vf, "-q:v", "2", str(out)], capture_output=True)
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


STUDY_RUNNER = HERE / "study_media.py"
STRIP_OFFSETS = (0.04, 0.12, 0.24, 0.4, 0.6, 0.9)


def study_python() -> Path | None:
    """The study environment's Python (speech and on-screen text): $VF_STUDY_PYTHON, else $VF_HOME/study."""
    env = os.environ.get("VF_STUDY_PYTHON")
    if env:
        return Path(env) if Path(env).is_file() else None
    base = Path(os.environ.get("VF_HOME") or Path.home() / ".viralfactory") / "study"
    py = base / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    return py if py.is_file() else None


def _strips(video: Path, shots: list[dict], out: Path, portrait: bool) -> list[str]:
    """How each shot comes in: frames 0.04 … 0.9 s after its cut, one row per shot, six rows a sheet."""
    from concurrent.futures import ThreadPoolExecutor
    (out / "strips").mkdir(exist_ok=True)

    def grab(s):
        ts = [s["start"] + o for o in STRIP_OFFSETS if s["start"] + o < s["end"] - 0.02]
        fs = []
        for j, t in enumerate(ts):
            f = out / "strips" / f"{s['id']}-{j}.jpg"
            if _frame(video, t, f, width=240 if portrait else 360):
                fs.append(f)
        return s, fs
    if len(shots) > 24:    # entrances repeat: the first eight, then sixteen spread over the rest
        rest = shots[8:]
        shots = shots[:8] + [rest[round(i * (len(rest) - 1) / 15)] for i in range(16)]
    with ThreadPoolExecutor(2) as ex:
        rows = [r for r in ex.map(grab, shots) if len(r[1]) >= 3]
    names = []
    fw = 150 if portrait else 240
    per = 4 if portrait else 6
    for p in range(0, len(rows), per):
        page = rows[p:p + per]
        width = len(STRIP_OFFSETS)
        frames = [fs + [fs[-1]] * (width - len(fs)) for _, fs in page]
        labels = [f"{s['id']}  +0.04 … +{STRIP_OFFSETS[len(fs) - 1]:g}s" for s, fs in page]
        first = page[0][1][0]
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                            "-of", "csv=p=0", str(first)], capture_output=True, text=True)
        try:
            w0, h0 = (int(v) for v in r.stdout.strip().split(",")[:2])
        except ValueError:
            w0, h0 = (9, 16) if portrait else (16, 9)
        fh = int(round(fw * h0 / w0 / 2) * 2)
        f = out / f"strips-{p // per + 1:02d}.jpg"
        if _sheet(frames, labels, f, fw, fh):
            names.append(f.name)
    return names


def _media(video: Path, out: Path, shots: list[dict], info: dict) -> dict | None:
    """Speech and on-screen text from the study environment, or None when it is not installed."""
    py = study_python()
    if not py:
        return None
    sj = out / "_shots.json"
    sj.write_text(json.dumps([{k: s[k] for k in ("id", "start", "end")} for s in shots]), encoding="utf-8")
    env = {**os.environ, "OMP_NUM_THREADS": os.environ.get("OMP_NUM_THREADS", "4")}
    r = subprocess.run([str(py), "-I", str(STUDY_RUNNER), str(video), "--shots", str(sj), "-o", str(out / "media.json"),
                        "--size", f"{info['w']}x{info['h']}", "--threads", "4"], env=env)
    sj.unlink(missing_ok=True)
    if r.returncode or not (out / "media.json").is_file():
        return {"failed": f"study_media.py exited with {r.returncode}"}
    return json.loads((out / "media.json").read_text(encoding="utf-8"))


def _lab(hexc: str) -> tuple[float, float, float]:
    """CIE Lab (D65) of a #rrggbb colour."""
    rgb = [int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    x = (0.4124 * lin[0] + 0.3576 * lin[1] + 0.1805 * lin[2]) / 0.95047
    y = 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    z = (0.0193 * lin[0] + 0.1192 * lin[1] + 0.9505 * lin[2]) / 1.08883
    f = [v ** (1 / 3) if v > 0.008856 else 7.787 * v + 16 / 116 for v in (x, y, z)]
    return 116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])


def delta_e(a: str | None, b: str | None) -> float | None:
    if not a or not b:
        return None
    la, lb = _lab(a), _lab(b)
    return round(sum((p - q) ** 2 for p, q in zip(la, lb)) ** 0.5, 1)


def _weighted_mode(pairs: list[tuple[str, float]], tol: float = 12.0) -> list[tuple[str, float]]:
    """Colours grouped when closer than `tol` ΔE, heaviest group first: [(colour, weight)]."""
    groups: list[list] = []
    for c, w in pairs:
        if not c:
            continue
        for g in groups:
            if delta_e(g[0], c) < tol:
                g[1] += w
                break
        else:
            groups.append([c, w])
    return [(g[0], g[1]) for g in sorted(groups, key=lambda g: -g[1])]


def _vivid_mode(rows: list[tuple[dict, float]]) -> list[str]:
    """The bright colours the drawn shots use most (lines, figures, marked words), most first; distinct hues only."""
    got = _weighted_mode([(v["hex"], l * v["share"]) for r, l in rows for v in (r.get("vivid") or [])], tol=25)
    out: list[str] = []
    for c, _ in got:
        if all(delta_e(c, o) >= 30 for o in out):
            out.append(c)
    return out[:4]


def _window_consensus(rows: list[dict], shots: list[dict]) -> dict | None:
    """A picture window that most shots share (a template's video or photo window)."""
    wins = [(r["window"], s["length"]) for r, s in zip(rows, shots) if r.get("window")]
    if not wins:
        return None
    total = sum(s["length"] for s in shots) or 1

    def iou(a, b):
        x0, y0 = max(a["x"], b["x"]), max(a["y"], b["y"])
        x1, y1 = min(a["x"] + a["w"], b["x"] + b["w"]), min(a["y"] + a["h"], b["y"] + b["h"])
        inter = max(0, x1 - x0) * max(0, y1 - y0)
        return inter / (a["w"] * a["h"] + b["w"] * b["h"] - inter + 1e-9)
    best = max(wins, key=lambda w: sum(l for v, l in wins if iou(w[0], v) > 0.7))
    share = sum(l for v, l in wins if iou(best[0], v) > 0.7) / total
    return {**best[0], "shots_share": round(share, 2)} if share >= 0.4 else None


def _on_screen(cues: list[dict], a: float, b: float, kinds=("title", "label", "persistent")) -> list[dict]:
    got = [c for c in cues if c["kind"] in kinds and c["start"] < b and c["end"] > a and c.get("conf", 1) >= 0.75
           and (len(re.sub(r"\W", "", c["text"])) >= 2 or re.search(r"\d", c["text"]))]
    return sorted(got, key=lambda c: (c["box"][1], c["box"][0]))


def _said(media: dict, a: float, b: float) -> str:
    cues = ((media.get("text") or {}).get("cues") or [])
    subs = [c["text"] for c in cues if c["kind"] == "subtitle" and c["start"] < b - 0.15 and c["end"] > a + 0.15]
    if subs:
        return " / ".join(subs)
    lines = ((media.get("speech") or {}).get("lines") or [])
    return " ".join(ln["text"] for ln in lines if ln["start"] < b and ln["end"] > a)


def look_draft(info: dict, media: dict | None, shots: list[dict]) -> dict:
    """A first `look` for the skill from what was measured; the agent finishes it from the pictures."""
    look: dict = {}
    if not media or media.get("failed"):
        return look
    rows = {r["id"]: r for r in media.get("shots") or []}
    graphic = [(rows.get(s["id"]) or {}, s["length"]) for s in shots]
    calm = [(r, l) for r, l in graphic if r.get("picture") != "photo or footage"] or graphic
    bg = _weighted_mode([(r.get("bg"), l) for r, l in calm])
    fg = _weighted_mode([(r.get("fg"), l) for r, l in calm])
    acc = _vivid_mode(calm) or [c for c, _ in _weighted_mode([(r.get("accent"), l) for r, l in graphic])]
    colors = {}
    if bg:
        colors["bg"] = bg[0][0]
    if fg:
        colors["fg"] = fg[0][0]
    if acc:
        colors["accent"] = acc[0]
        if len(acc) > 1:
            colors["accent2"] = acc[1]
    fx = media.get("fixed") or {}
    edges = fx.get("edges") or []
    if edges and fx.get("window") and not fx.get("bars"):
        # a template frame around a picture window: the frame is the page
        colors["bg"] = max(edges, key=lambda e: e["h"])["colour"]
    if colors:
        look["colors"] = colors
    tx = media.get("text") or {}
    sub = tx.get("subtitle")
    if sub:
        st = sub.get("style") or {}
        ls: dict = {"y": round(sub["y"], 3), "size": round(sub["size"], 4)}
        if sub.get("align") == "centre":
            ls["x"] = 0.5
        else:
            ls["x"] = round(sub["x"], 3)
        if st.get("fill"):
            ls["color"] = st["fill"]
        if st.get("stroke"):
            ls["stroke"] = st["stroke"]
            if st.get("stroke_em"):
                ls["strokeWidth"] = round(st["stroke_em"] * sub["size"] / 0.005, 2)
        else:
            ls["strokeWidth"] = 0
        if st.get("box"):
            ls.update(box=True, boxColor=st["box"], boxOpacity=0.85)
        look["subtitles"] = ls
    tex = [(rows.get(s["id"]) or {}).get("texture") for s in shots]
    det = sorted(t["detail"] for t in tex if t)
    if colors.get("bg"):
        lum = _lab(colors["bg"])[0]
        textured = bool(det) and det[len(det) // 2] >= 1.2
        kind = ("crumple" if lum < 40 else "paper") if textured else "solid"
        if edges and fx.get("window") and not fx.get("bars"):
            kind = "solid"     # the frame's own texture (wood, film, a pattern) is a picture to find or make
        look["background"] = {"kind": kind, "color": colors["bg"]}
    win = fx.get("window") if fx.get("window") and not fx.get("bars") else None
    win = win or _window_consensus([rows.get(s["id"]) or {} for s in shots], shots)
    if win:
        look["window"] = {k: win[k] for k in ("x", "y", "w", "h")}
    decor = []
    if fx.get("bars"):
        b = fx["bars"]
        if b["y"] > 0.005:
            decor.append({"kind": "rect", "x": 0, "y": 0, "w": 1, "h": b["y"], "color": b["colour"], "z": "over"})
        if b["y"] + b["h"] < 0.995:
            decor.append({"kind": "rect", "x": 0, "y": round(b["y"] + b["h"], 3), "w": 1, "h": round(1 - b["y"] - b["h"], 3),
                          "color": b["colour"], "z": "over"})
    if edges and not win:
        # a static strip along an edge (a caption band, a template's footer): a flat stand-in; its texture by eye
        decor += [{"kind": "rect", "x": 0, "y": e["y"], "w": 1, "h": e["h"], "color": e["colour"], "z": "over"} for e in edges]
    if decor:
        look["decor"] = decor
    return look


def _fmt_style(st: dict) -> str:
    if not st:
        return "colour not read"
    parts = [f"fill {st.get('fill')}"]
    if st.get("stroke"):
        parts.append(f"outline {st['stroke']}" + (f" ({st['stroke_em']:.2f} em)" if st.get("stroke_em") else ""))
    if st.get("box"):
        parts.append(f"on a box {st['box']}")
    elif st.get("behind"):
        parts.append(f"over {st['behind']}")
    return ", ".join(parts)


def study(video: Path, out: Path, threshold: float = 0.3, min_shot: float = 0.5, media: bool = True) -> dict:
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
    shots = [{"id": f"s{i:02d}", "start": round(a, 2), "end": round(b, 2), "length": round(b - a, 2), "cut": strength[i - 1]}
             for i, (a, b) in enumerate(zip(edges, edges[1:]), 1)]
    md_ = _media(video, out, shots, info) if media else None
    if md_ and not md_.get("failed") and md_.get("merged_shots") and \
            [(m["start"], m["end"]) for m in md_["merged_shots"]] != [(s["start"], s["end"]) for s in shots]:
        # cuts where only the subtitle changed are not cuts (those rows are one shot); a picture fading into the next
        # is one (a dissolve has no one-frame jump for the cut detector)
        shots = [{"id": m["id"], "start": round(m["start"], 2), "end": round(m["end"], 2), "length": round(m["end"] - m["start"], 2),
                  "cut": m.get("cut", 1.0), **({"rows": m["rows"]} if m.get("rows", 1) > 1 else {}),
                  **({"dissolve": True} if m.get("dissolve") else {})} for m in md_["merged_shots"]]
    for s in shots:
        a, b = s["start"], s["end"]
        e = min(0.12, (b - a) * 0.15)
        fs = []
        for j, t in enumerate((a + e, (a + b) / 2, b - e - 0.04), 1):
            f = out / "frames" / f"{s['id']}-{j}.jpg"
            if _frame(video, t, f):
                fs.append(f)
        s["frames"] = [str(f.relative_to(out)) for f in fs]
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
        labels = [f"{s['id']}  {s['start']:.1f}-{s['end']:.1f}s" + ("  dissolve" if s.get("dissolve") else "  weak cut" if s["cut"] < 0.1 else "")
                  for s in page]
        if _sheet(frames, labels, f, fw, fh):
            sheets.append(f.name)
    strips = _strips(video, shots, out, portrait)
    lengths = sorted(s["length"] for s in shots)
    rhythm = {"shots": len(shots), "average": round(dur / len(shots), 2), "median": lengths[len(lengths) // 2],
              "shortest": lengths[0], "longest": lengths[-1], "cuts_per_minute": round(60 * (len(shots) - 1) / dur, 1)}
    sound = _sound(video, dur) if info["audio"] else None
    colours = _palette(video)
    draft = look_draft(info, md_, shots)
    doc = {"schema": "viralfactory/study/v2", "source": str(video), "duration": dur, "size": [info["w"], info["h"]],
           "ratio": _nearest_ratio(info["w"], info["h"]), "fps": info["fps"], "rhythm": rhythm, "sound": sound,
           "colours": colours, "sheets": sheets, "strips": strips, "shots": shots, "threshold": threshold,
           "media": "media.json" if md_ and not md_.get("failed") else None, "look_draft": draft,
           "subtitle_only_cuts": sum(1 for s in shots for _ in range(s.get("rows", 1) - 1)),
           "dissolves": sum(1 for s in shots if s.get("dissolve"))}
    (out / "study.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if draft:
        (out / "look-draft.json").write_text(json.dumps(draft, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    write_study_md(out, video, info, doc, md_)
    return doc


def write_study_md(out: Path, video: Path, info: dict, doc: dict, media: dict | None) -> None:
    dur, rhythm, shots, sound = doc["duration"], doc["rhythm"], doc["shots"], doc["sound"]
    ok = bool(media) and not media.get("failed")
    sp = (media or {}).get("speech") or {}
    tx = (media or {}).get("text") or {}
    cues = tx.get("cues") or []
    rows = {r["id"]: r for r in (media or {}).get("shots") or []}
    fixed = (media or {}).get("fixed") or {}
    # ---------------------------------------------------------------- timeline.md: one line per shot
    lines = []
    for s in shots:
        r = rows.get(s["id"]) or {}
        words = "; ".join(f"「{c['text']}」{c['kind']} {c['em']:.3f}" for c in _on_screen(cues, s["start"], s["end"])[:6])
        col = " / ".join(x for x in (r.get("bg"), r.get("fg"), r.get("accent")) if x)
        tex = (r.get("texture") or {}).get("kind", "")
        lines.append(f"| {s['id']} | {s['start']:.1f}–{s['end']:.1f} | {s['length']:.1f} | "
                     f"{'dissolve' if s.get('dissolve') else 'weak' if s['cut'] < 0.1 else ''} | "
                     f"{r.get('picture', '')} | {col} | {tex} | {words} | {_said(media or {}, s['start'], s['end'])[:80]} |")
    (out / "timeline.md").write_text(
        f"# Timeline of {video.name}\n\nOne row per shot. picture: drawn graphic or text / graphic with pictures / photo or footage "
        "(photo or footage also covers a painting or a detailed drawing: the sheet tells them apart); "
        "colours: background / main / accent; on screen: words that are not subtitles, with their kind and size "
        "(font size as a share of the frame's short side); said: the subtitles (or speech) during the shot.\n"
        "A \"weak\" cut may be an animation inside one shot: check the sheet before counting it. A \"dissolve\" is one "
        "picture fading into the next.\n\n"
        "| shot | time (s) | length | cut | picture | colours | texture | on screen | said |\n"
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |\n" + "\n".join(lines) + "\n", encoding="utf-8")
    # ---------------------------------------------------------------- script.md: what is said and written
    subs = [c for c in cues if c["kind"] == "subtitle"]
    head = []
    if sp.get("ok"):
        v = sp.get("voice") or {}
        snd = sp.get("sound") or {}
        head.append(f"- speech ({sp.get('language') or '?'}): {sp.get('chars')} characters in {sp.get('speech_seconds')} s of speech: "
                    f"**{sp.get('chars_per_second')} characters a second**; the first word at {sp.get('first_word')} s.")
        if v:
            head.append(f"- voice pitch {v['median_hz']} Hz (middle 60%: {v['range_hz'][0]}–{v['range_hz'][1]}): {v['hint']}. A hint only.")
        if snd.get("bed"):
            head.append(f"- under the voice: {snd['bed']} (voice {snd.get('speech_db')} dB, gaps {snd.get('gap_db')} dB).")
        if snd.get("lufs") is not None:
            head.append(f"- loudness {snd['lufs']} LUFS (ours plays at about -20 unless `voice.loudness` is set).")
        sug = []
        if snd.get("lufs") is not None:
            sug.append(f'"loudness": {max(-16, min(-11, round(snd["lufs"])))}')
        if (snd.get("gap_seconds") or 0) < 1.5 and (sp.get("speech_seconds") or 0) > 10:
            sug.append('"trim": true (the voice hardly pauses; with a `gap` of 0.05–0.1)')
        if sug:
            head.append("- for the skill's `voice`: " + ", ".join(sug) + "; `rate` comes from the first trial.")
        if str(snd.get("bed") or "").startswith("music") and snd.get("speech_db") is not None and snd.get("gap_db") is not None:
            under = max(6, min(30, round(snd["speech_db"] - snd["gap_db"])))
            head.append(f'- for the film\'s `music`: {{"src": "<a piece you may use>", "under": {under}}} (the music about {under} dB '
                        "under the voice; never the reference's own music).")
    elif sp:
        head.append(f"- speech recognition did not run: {sp.get('reason')}.")
    else:
        head.append("- no speech recognition (install the study environment: `vf.py setup --install --study`).")
    said = "\n".join(f"- [{ln['start']:.1f}–{ln['end']:.1f}] {ln['text']}" for ln in sp.get("lines") or []) or "(none)"
    shown = "\n".join(f"- [{c['start']:.1f}–{c['end']:.1f}] {c['text']}" for c in subs) or "(no subtitle lane found)"
    hook_said = _said(media or {}, 0, 3.0)
    hook_shown = "; ".join(f"「{c['text']}」" for c in _on_screen(cues, 0, 3.0)[:6])
    end_said = _said(media or {}, max(0, dur - 5), dur)
    (out / "script.md").write_text(
        f"# Script of {video.name}\n\nThe words are the reference's own: read them for the shape (the hook, how a point is set up and "
        "paid off, sentence length, where numbers fall). Never copy them into a skill or a video.\n\n" + "\n".join(head) +
        f"\n\n## The hook (first 3 s)\n\n- said: {hook_said or '(nothing)'}\n- on screen: {hook_shown or '(no words)'}\n\n"
        f"## The ending (last 5 s)\n\n- said: {end_said or '(nothing)'}\n\n## What is said (speech recognition; times inside a long "
        f"stretch are estimated)\n\n{said}\n\n## Subtitles on screen (text recognition)\n\n{shown}\n", encoding="utf-8")
    # ---------------------------------------------------------------- look.md: measured look and the draft
    lk = []
    graphic_share = sum(s["length"] for s in shots if (rows.get(s["id"]) or {}).get("picture") == "drawn graphic or text") / dur
    photo_share = sum(s["length"] for s in shots if (rows.get(s["id"]) or {}).get("picture") == "photo or footage") / dur
    if ok:
        lk.append(f"- pictures: drawn graphics or text {graphic_share * 100:.0f}% of the time, photos or footage {photo_share * 100:.0f}%, "
                  f"graphics with pictures the rest.")
        bgs = _weighted_mode([((rows.get(s["id"]) or {}).get("bg"), s["length"]) for s in shots])
        lk.append("- backgrounds (share of time): " + ", ".join(f"{c} {w / dur * 100:.0f}%" for c, w in bgs[:4]))
        viv = _vivid_mode([(rows.get(s["id"]) or {}, s["length"]) for s in shots
                           if (rows.get(s["id"]) or {}).get("picture") != "photo or footage"])
        if viv:
            lk.append("- bright colours (lines, figures, marked words; most used first): " + ", ".join(viv)
                      + ". Which one marks what (the key figure, a highlighted word, an axis), tell from the frames.")
        accs = _weighted_mode([((rows.get(s["id"]) or {}).get("accent"), s["length"]) for s in shots])
        if accs:
            lk.append("- accents of the palette (averaged; thin lines come out duller): " + ", ".join(c for c, _ in accs[:4]))
        det = sorted(((rows.get(s["id"]) or {}).get("texture") or {}).get("detail", 0) for s in shots if (rows.get(s["id"]) or {}).get("texture"))
        if det:
            lk.append(f"- texture on the calm parts: detail {det[len(det) // 2]} (under 1.2 flat; 1.2–6 fine texture such as paper, "
                      "crumpled paper or grain; over 6 strong). Name it from the frames.")
        sub = tx.get("subtitle")
        if sub:
            lk.append(f"- subtitles ({sub['count']} lines): centre at y {sub['y']}, x {sub['x']} ({sub['align']}), font size "
                      f"{sub['size']} of the short side, {_fmt_style(sub.get('style') or {})}; {sub['chars'][0]} characters a line "
                      f"(at most {sub['chars'][1]}), {sub['seconds']} s each.")
        else:
            lk.append("- no subtitle lane found (no subtitles, or words that never repeat in one place).")
        ti = tx.get("title")
        if ti:
            lk.append(f"- titles and big words ({ti['count']}): font size {ti['size'][0]} of the short side (largest {ti['size'][1]}), "
                      f"{ti['align']}, {_fmt_style(ti.get('style') or {})}; tilted {ti['tilted']}, typed on {ti['grows']}.")
        for p in tx.get("persistent") or []:
            lk.append(f"- always on screen: 「{p['text']}」 at the {p['corner']} (size {p['size']:.3f}): a brand, series name, handle "
                      "or watermark. Never copy it; a skill may put its own `{brand}` there, or nothing.")
        if fixed.get("bars"):
            b = fixed["bars"]
            lk.append(f"- bars: the picture sits inside {b['colour']} bars (picture area x {b['x']} y {b['y']} w {b['w']} h {b['h']}).")
        if fixed.get("window"):
            w = fixed["window"]
            lk.append(f"- a template frame around a picture window: the window x {w['x']} y {w['y']} w {w['w']} h {w['h']} changes "
                      f"(change {w['change']}) while the bands around it stay (at most {w['around']}): a `window` in the look, "
                      "with `decor` for the frame. Every band: " + "; ".join(
                          f"y {bd['y']}–{bd['y'] + bd['h']:.3f} {bd['colour']} change {bd['change']}" for bd in fixed.get("bands") or []))
        if fixed.get("edges"):
            def _tex(d):
                return "plain" if d < 4 else "textured (a picture: wood, film, a pattern)" if d >= 8 else "some texture or small text"
            lk.append("- strips along the edges that never change, each unlike what is next to it: " + "; ".join(
                f"{e['side']} y {e['y']}–{e['y'] + e['h']:.3f} {e['colour']}, {_tex(e['detail'])}" for e in fixed["edges"])
                + ". The shots are measured inside them. With a window they are the template's frame (`background`, "
                  "`decor`); without, a caption band or footer (`decor`), or a platform's strip around a watermark: "
                  "keep it only if it is part of the design.")
        if fixed.get("share", 0) > 0.5 and not fixed.get("window"):
            lk.append(f"- {fixed['share'] * 100:.0f}% of the picture never changes: one background picture for the whole video. "
                      "Find or make a similar one of your own (never the reference's picture) for `background: image`.")
        if fixed.get("share", 0) > 0.05 or fixed.get("marks"):
            fx = [f"{fixed['share'] * 100:.0f}% of the picture never changes"]
            if fixed.get("top_band"):
                fx.append(f"a fixed band at the top ({fixed['top_band']:.2f} of the height)")
            if fixed.get("bottom_band"):
                fx.append(f"a fixed band at the bottom ({fixed['bottom_band']:.2f})")
            if fixed.get("marks"):
                fx.append(f"{len(fixed['marks'])} small fixed mark(s) (a logo or watermark) at " +
                          ", ".join(f"x {m['x']} y {m['y']}" for m in fixed["marks"]))
            lk.append("- fixed layers: " + "; ".join(fx) + (f" — see {fixed['picture']} (the average frame)" if fixed.get("picture") else ""))
        win = (doc.get("look_draft") or {}).get("window")
        if win:
            lk.append(f"- a picture window most shots share: x {win['x']} y {win['y']} w {win['w']} h {win['h']}.")
    else:
        lk.append("- only colours and cuts were measured: " + ("the study environment failed (" + media["failed"] + ")" if media else
                  "install the study environment (`vf.py setup --install --study`) to read speech, subtitles and per-shot colour."))
    lk.append("- whole-video colours (share of the picture): " + ", ".join(f"{c['hex']} {c['share'] * 100:.0f}%" for c in doc["colours"]))
    draft = doc.get("look_draft") or {}
    (out / "look.md").write_text(
        f"# Look of {video.name}\n\n## Measured\n\n" + "\n".join(lk) +
        "\n\n## A first look (look-draft.json)\n\nThe measured part of a `look` for the skill (types/explainer/README.md, \"A skill's own "
        "look\"). Background kind is a guess from the texture: check it against the frames.\n\n```json\n" +
        json.dumps(draft, ensure_ascii=False, indent=1) + "\n```\n\nWhat numbers cannot tell, decide from the sheets and strips: the fonts "
        "(sans, serif, kai, brush, round, block, smiley, mono), the title's treatment (italic, outline, shadow, alignment), kicker "
        "and marks, pictures' frames, decor (bands, a logo place, a progress bar, film edges), how things enter (`enter`, from "
        "strips-NN.jpg) and the transitions.\n", encoding="utf-8")
    # ---------------------------------------------------------------- study.md: the card and the map
    snd = ("no sound track" if not sound else f"sound {sound['present'] * 100:.0f}% of the time")
    summary = [f"{dur:.1f} s, {info['w']}×{info['h']} (closest ratio {doc['ratio']}), {info['fps']:g} fps",
               f"{rhythm['shots']} shots, {rhythm['average']} s each on average (median {rhythm['median']}, {rhythm['shortest']}–"
               f"{rhythm['longest']}), {rhythm['cuts_per_minute']} cuts a minute"
               + (f" ({doc['subtitle_only_cuts']} jumps where only the subtitle or nothing visible changed are not counted)" if doc.get("subtitle_only_cuts") else "")
               + (f"; {doc['dissolves']} of the cuts are dissolves (one picture fading into the next)" if doc.get("dissolves") else ""),
               snd]
    if sp.get("ok"):
        if sp.get("narration") is False:
            summary.append("no narration: music or sounds only; the words on screen carry the script")
        else:
            summary.append(f"speech {sp.get('chars_per_second')} characters a second; under the voice: "
                           f"{((sp.get('sound') or {}).get('bed') or 'not measured').split(' (')[0]}")
    if tx.get("subtitle"):
        s_ = tx["subtitle"]
        summary.append(f"subtitles at y {s_['y']}, size {s_['size']}, {_fmt_style(s_.get('style') or {})}")
    if ok:
        summary.append(f"pictures: {graphic_share * 100:.0f}% drawn graphic or text, {photo_share * 100:.0f}% photo or footage")
    files = [f"1. `{', '.join(doc['sheets'])}`: one row per shot, its first, middle and last moment. Look at every one.",
             "2. `timeline.md`: per shot: time, picture kind, colours, texture, the words on screen, what is said.",
             "3. `script.md`: what is said and the subtitles, with times; the hook and the ending.",
             "4. `look.md` and `look-draft.json`: the measured look and a first `look` for the skill.",
             f"5. `{', '.join(doc['strips']) or '(no strips)'}`: how each shot comes in (frames 0.04 … 0.9 s after the cut): pick `enter`.",
             "6. `frames/<shot>-1/2/3.jpg`: full-size frames, to read small words." +
             (f"\n7. `{fixed['picture']}`: the average frame: what never changes (template frame, bands, watermark)." if fixed.get("picture") else "")]
    (out / "study.md").write_text(
        f"# Study of {video.name}\n\n" + "\n".join(f"- {x}" for x in summary) +
        "\n\nRead in this order:\n\n" + "\n".join(files) +
        "\n\nThen write notes.md beside this file (skills/MAKING.md, step 2).\n", encoding="utf-8")

# ---------------------------------------------------------------- a trial beside its reference

def _studied(src: Path, out: Path, media: bool) -> tuple[dict, dict]:
    """(study.json, media.json) of a study folder, or of a video / work folder (studied into `out`, reused while fresh)."""
    src = src.resolve()
    if src.is_dir() and (src / "study.json").is_file():
        d = src
    else:
        video = src / "final.mp4" if src.is_dir() else src
        if not video.is_file():
            raise SystemExit(f"error: {src}: not a video, a work folder with final.mp4, or a study folder")
        sj = out / "study.json"
        fresh = sj.is_file() and sj.stat().st_mtime > video.stat().st_mtime and \
            json.loads(sj.read_text(encoding="utf-8")).get("source") == str(video.resolve())
        if not fresh:
            study(video, out, media=media)
        d = out
    s = json.loads((d / "study.json").read_text(encoding="utf-8"))
    m = json.loads((d / "media.json").read_text(encoding="utf-8")) if (d / "media.json").is_file() else {}
    return s, m


def _measures(s: dict, m: dict) -> dict:
    sp = m.get("speech") or {}
    tx = m.get("text") or {}
    sub = tx.get("subtitle") or {}
    sst = sub.get("style") or {}
    ti = tx.get("title") or {}
    rows = {r["id"]: r for r in m.get("shots") or []}
    look = s.get("look_draft") or {}
    col = look.get("colors") or {}
    dur = s["duration"] or 1
    det = sorted(((rows.get(x["id"]) or {}).get("texture") or {}).get("detail", 0) for x in s["shots"] if (rows.get(x["id"]) or {}).get("texture"))
    kind = lambda k: round(sum(x["length"] for x in s["shots"] if (rows.get(x["id"]) or {}).get("picture") == k) / dur, 2)  # noqa: E731
    return {"duration": s["duration"], "ratio": s["ratio"], "shot_seconds": s["rhythm"]["average"],
            "cuts_per_minute": s["rhythm"].get("cuts_per_minute"),
            "dissolve_share": round((s.get("dissolves") or 0) / max(1, len(s["shots"]) - 1), 2) if "dissolves" in s else None,
            "chars_per_second": sp.get("chars_per_second"), "voice_hz": (sp.get("voice") or {}).get("median_hz"),
            "bed": ((sp.get("sound") or {}).get("bed") or "").split(" (")[0] or None,
            "bed_db": (round((sp.get("sound") or {})["gap_db"] - (sp.get("sound") or {})["speech_db"], 1)
                       if (sp.get("sound") or {}).get("gap_db") is not None and (sp.get("sound") or {}).get("speech_db") is not None else None),
            "lufs": (sp.get("sound") or {}).get("lufs"),
            "subtitle_y": sub.get("y"), "subtitle_size": sub.get("size"), "subtitle_fill": sst.get("fill"),
            "subtitle_outline": sst.get("stroke"), "subtitle_box": sst.get("box"),
            "subtitle_chars": (sub.get("chars") or [None])[0], "subtitle_seconds": sub.get("seconds"),
            "title_size": (ti.get("size") or [None])[0], "title_fill": (ti.get("style") or {}).get("fill"),
            "bg": col.get("bg"), "fg": col.get("fg"), "accent": col.get("accent"),
            "texture": det[len(det) // 2] if det else None,
            "graphic_share": kind("drawn graphic or text") if rows else None,
            "photo_share": kind("photo or footage") if rows else None,
            "fixed_share": (m.get("fixed") or {}).get("share"), "window": bool(look.get("window")) if rows else None,
            "bright": _vivid_mode([(rows.get(x["id"]) or {}, x["length"]) for x in s["shots"]
                                   if (rows.get(x["id"]) or {}).get("picture") != "photo or footage"]) if rows else []}


COMPARE_ROWS = [  # (key, label, kind, tolerance)
    ("ratio", "frame ratio", "same", None),
    ("bg", "background colour", "colour", None),
    ("texture", "background texture (detail)", "num", 0.5),
    ("fg", "main colour (text, lines)", "colour", None),
    ("accent", "bright colours (most used first)", "palette", None),
    ("graphic_share", "time on drawn graphics or text", "share", 0.2),
    ("photo_share", "time on photos or footage", "share", 0.2),
    ("fixed_share", "picture that never changes", "share", 0.12),
    ("window", "a shared picture window", "same", None),
    ("subtitle_y", "subtitle place (centre y)", "abs", 0.025),
    ("subtitle_size", "subtitle font size (share of short side)", "num", 0.15),
    ("subtitle_fill", "subtitle colour", "colour", None),
    ("subtitle_outline", "subtitle outline", "presence", None),
    ("subtitle_box", "subtitle box", "presence", None),
    ("subtitle_chars", "characters per subtitle line", "num", 0.3),
    ("title_size", "title font size (median)", "num", 0.25),
    ("title_fill", "title colour", "colour", None),
    ("shot_seconds", "seconds per shot", "num", 0.3),
    ("dissolve_share", "cuts that are dissolves", "share", 0.2),
    ("chars_per_second", "speech, characters a second", "num", 0.15),
    ("voice_hz", "voice pitch (Hz)", "num", 0.2),
    ("bed", "under the voice", "same", None),
    ("bed_db", "between sentences, against the voice (dB)", "db", 3.0),
    ("lufs", "loudness (LUFS)", "db", 3.0),
    ("duration", "length (s)", "info", None),
]


def _palette_verdict(ref: list[str], trial: list[str]) -> str:
    """The trial's bright colours against the reference's: the same set, or the reference's colours used another way."""
    if not ref and not trial:
        return "–"
    if not ref or not trial:
        return "missing" if ref else "extra"
    near = lambda c, cs: min(delta_e(c, o) for o in cs)  # noqa: E731
    if delta_e(ref[0], trial[0]) < 20:
        return "same"
    if near(trial[0], ref) < 25:
        k = min(range(len(ref)), key=lambda i: delta_e(trial[0], ref[i]))
        lost = [c for c in ref[:2] if near(c, trial) >= 25]
        return (f"close: {trial[0]} is the reference's bright colour {k + 1}, used most"
                + (f"; {', '.join(lost)} not used" if lost else ""))
    return f"different (ΔE {near(trial[0], ref):.0f} to the nearest)"


def _verdict(kind: str, a, b, tol) -> str:
    if kind == "info":
        return ""
    if a is None and b is None:
        return "–"
    if kind == "presence":
        return "same" if bool(a) == bool(b) else ("missing" if a else "extra")
    if a is None or b is None:
        return "not measured" if kind != "colour" else ("missing" if a else "extra")
    if kind == "same":
        return "same" if a == b else "different"
    if kind == "colour":
        d = delta_e(a, b)
        return "same" if d < 10 else "close" if d < 20 else f"different (ΔE {d:.0f})"
    if kind == "db":
        d = b - a
        return "same" if abs(d) <= tol else ("louder" if d > 0 else "quieter") + f" by {abs(d):.1f} dB"
    if kind == "abs":
        d = b - a
        return "same" if abs(d) <= tol else ("lower" if d > 0 else "higher") + f" by {abs(d):.2f}"
    if kind == "share":
        d = b - a
        return "same" if abs(d) <= tol else ("more" if d > 0 else "less") + f" ({b * 100:.0f}% vs {a * 100:.0f}%)"
    if a == 0:
        return "same" if abs(b) <= tol else "different"
    r = b / a - 1
    return "same" if abs(r) <= tol else ("bigger" if r > 0 else "smaller") + f" by {abs(r) * 100:.0f}%"


def compare(ref: Path, trial: Path, out: Path, media: bool = True) -> dict:
    """A trial video beside its reference: matched moments side by side and the measured differences."""
    out.mkdir(parents=True, exist_ok=True)
    rs, rm = _studied(ref, out / "ref", media)
    ts, tm = _studied(trial, out / "trial", media)
    ra, ta = _measures(rs, rm), _measures(ts, tm)
    rows, todo = [], []
    for key, label, kind, tol in COMPARE_ROWS:
        fa = lambda x: "–" if x is None else (f"{x:.3f}" if isinstance(x, float) and x < 1 else str(x))  # noqa: E731
        if kind == "palette":
            v = _palette_verdict(ra.get("bright") or ([ra["accent"]] if ra.get("accent") else []),
                                 ta.get("bright") or ([ta["accent"]] if ta.get("accent") else []))
            rows.append(f"| {label} | {', '.join(ra.get('bright') or []) or fa(ra.get(key))} | "
                        f"{', '.join(ta.get('bright') or []) or fa(ta.get(key))} | {v} |")
        else:
            v = _verdict(kind, ra.get(key), ta.get(key), tol)
            rows.append(f"| {label} | {fa(ra.get(key))} | {fa(ta.get(key))} | {v} |")
        if v and v not in ("same", "close", "–", "not measured") and not v.startswith("close:"):
            todo.append(f"{label}: {v}")
        elif v.startswith("close:") and "not used" in v:
            todo.append(f"{label}: {v} (fine when the reference used them for something this skill does not draw)")
    scored = [r for r in rows if not r.endswith("|  |")]
    close = sum(1 for r in scored if r.rsplit("|", 2)[1].strip().split(":")[0] in ("same", "close", "–"))
    # matched moments: the hook at fixed seconds, then the same share of each video's length
    rv, tv = Path(rs["source"]), Path(ts["source"])
    pts = [("hook", 0.4, 0.4), ("hook", 1.5, 1.5), ("hook", 2.8, 2.8)]
    for p in (0.12, 0.25, 0.38, 0.5, 0.62, 0.75, 0.88, 0.97):
        pts.append((f"{p * 100:.0f}%", p * rs["duration"], p * ts["duration"]))
    (out / "pairs").mkdir(exist_ok=True)
    pairs = []
    for i, (lab, a, b) in enumerate(pts):
        fa_, fb_ = out / "pairs" / f"{i:02d}-ref.jpg", out / "pairs" / f"{i:02d}-trial.jpg"
        if a < rs["duration"] and b < ts["duration"] and _frame(rv, a, fa_, 640) and _frame(tv, b, fb_, 640):
            pairs.append(([fa_, fb_], f"{lab}  ref {a:.1f}s | trial {b:.1f}s"))
    portrait = rs["size"][1] > rs["size"][0]
    fw = 300 if portrait else 480
    fh = int(round(fw * rs["size"][1] / rs["size"][0] / 2) * 2)
    per = 3 if portrait else 6
    sheets = []
    for p in range(0, len(pairs), per):
        page = pairs[p:p + per]
        f = out / f"compare-{p // per + 1:02d}.jpg"
        if _sheet([fs for fs, _ in page], [l for _, l in page], f, fw, fh):
            sheets.append(f.name)
    # the first title of each, at full size, one above the other: small pairs hide the colour of the letters
    # against their outline or shadow, the weight of the type and the shadow itself
    title_note = ""
    rb, tb = _title_block(rm), _title_block(tm)
    if rb and tb:
        fa_, fb_ = out / "pairs" / "title-ref.jpg", out / "pairs" / "title-trial.jpg"
        if _title_close(rv, rb[0], rb[1], fa_) and _title_close(tv, tb[0], tb[1], fb_):
            r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-threads", "4", "-i", str(fa_), "-i", str(fb_),
                                "-filter_complex", "[0][1]vstack", "-q:v", "2", str(out / "compare-title.jpg")], capture_output=True)
            if r.returncode == 0:
                sheets.append("compare-title.jpg")
                title_note = ("The first title of each at full size, reference above, trial below: compare-title.jpg. Check what "
                              "the numbers cannot: which colour the letters are and which is their outline or shadow, how heavy "
                              "the type is, how soft the shadow.\n\n")
    md = (f"# {tv.name} beside {rv.name}\n\nSide by side, reference left, trial right: {', '.join(s for s in sheets if s != 'compare-title.jpg')}. "
          "Look at every pair: do they read as the same series (background, type, colour, framing, how busy)? The numbers "
          "below only point at what to check.\n\n" + title_note +
          f"{close} of {len(scored)} measures are the same or close.\n\n| measure | reference | trial | |\n| --- | --- | --- | --- |\n"
          + "\n".join(rows) + "\n\n## Differences to look at\n\n" + ("\n".join(f"- {t}" for t in todo) or "- none measured") +
          "\n\nSome differences are intended (a different topic has different words and pictures); fix the ones that are "
          "the look or the pacing, re-render, compare again.\n")
    (out / "compare.md").write_text(md, encoding="utf-8")
    res = {"reference": str(rv), "trial": str(tv), "close": close, "measures": len(scored), "sheets": sheets,
           "differences": todo, "ref": ra, "trial_measures": ta}
    (out / "compare.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return res

def new_skill(sid: str, name: str, base: str | None = None, tagline: str = "", summary: str = "", style: str | None = None,
              speaker: str | None = None, ratios: list[str] | None = None, made_from: str = "",
              instruct: str | None = None, look: Path | None = None) -> dict:
    """A draft explainer skill in your skills: the base's look and voice, no examples, "How to write it" to write.
    `look`: a look file (e.g. the study's look-draft.json, finished) or a project folder to take the look from."""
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
         **({"checks": json.loads(json.dumps(b["checks"]))} if (b or {}).get("checks") else {}),   # the base's, to adjust
         "explainer": exp, "accent": (exp.get("theme") or {}).get("accent") or (b or {}).get("accent") or "#888888",
         "parent": (b or {}).get("id"), "made_from": made_from, "examples": []}
    inherited = rules_of(b)
    how = (f"{WRITE_ME}\n(Draft. Write here how to make this kind of video, for any topic. Start with **The story**: the\n"
           "story engine of the reference (notes.md) as a pattern any topic can fill, by references/story.md. Then the arc,\n"
           "how many lines, which layout carries which beat, the tone, the fact rules. Then delete these lines.)")
    if inherited:
        how += f"\n\nStarting point, the rules of 「{b['name']}」:\n\n{inherited}"
    d = user_root() / sid
    d.mkdir(parents=True)
    (d / "examples").mkdir()
    (d / "skill.json").write_text(json.dumps(s, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (d / "SKILL.md").write_text(skill_md(s, how), encoding="utf-8")
    (d / "DESCRIPTION.md").write_text(description_md(s, draft=True), encoding="utf-8")
    if look:
        try:
            return set_look(sid, look)
        except SystemExit:
            shutil.rmtree(d)
            raise
    return load(d, "yours")


def set_look(ref: str, src: Path) -> dict:
    """Give a skill its look: from a look file (look-draft.json or your own), or from a project you tuned it in
    (its explainer.json: `look`, and the subtitle style). The picture files the look names come along."""
    sys.path.insert(0, str(HERE))
    import explainer as X   # noqa: E402
    s = resolve(ref)
    if s["origin"] == "built-in":
        raise SystemExit(f"error: {s['id']} is built in; make your own skill (vf skill new) and give it the look")
    d = Path(s["dir"])
    src = src.resolve()
    if src.is_dir():
        f = src / "explainer.json"
        if not f.is_file():
            raise SystemExit(f"error: {src}: no explainer.json")
        doc = json.loads(f.read_text(encoding="utf-8"))
        look, base = doc.get("look") or {}, src
        extra = {k: doc[k] for k in ("style", "theme", "gap") if k in doc}
        v = doc.get("voice") or {}
        if v.get("mode", "preset") in ("preset", "design"):   # the voice itself (a clone's recording stays with its project)
            extra["voice_base"] = {k: v[k] for k in ("mode", "speaker", "instruct", "language") if v.get(k)}
        if (doc.get("voice") or {}).get("rate"):   # the pace tuned against the reference
            extra["voice_rate"] = doc["voice"]["rate"]
        if "trim" in (doc.get("voice") or {}):
            extra["voice_trim"] = doc["voice"]["trim"]
        if (doc.get("voice") or {}).get("loudness") is not None:
            extra["voice_loudness"] = doc["voice"]["loudness"]
        sub = (doc.get("subtitles") or {})
        extra_sub = {k: sub[k] for k in ("max_chars", "style") if k in sub}
        if (doc.get("music") or {}).get("src"):   # the music under the voice is part of how it sounds
            extra["music"] = json.loads(json.dumps(doc["music"]))
    else:
        look, base = json.loads(src.read_text(encoding="utf-8")), src.parent
        extra, extra_sub = {}, {}
    probs = X.look_problems(look, base)
    if probs:
        raise SystemExit("error: the look has problems:\n  " + "\n  ".join(probs))
    raw = json.loads((d / "skill.json").read_text(encoding="utf-8"))
    exp = raw.setdefault("explainer", {})
    if look:
        exp["look"] = look
        if look.get("base"):
            exp["style"] = look["base"]
    else:
        exp.pop("look", None)
    rate, trim, loud = extra.pop("voice_rate", None), extra.pop("voice_trim", None), extra.pop("voice_loudness", None)
    vbase = extra.pop("voice_base", None)
    exp.update(extra)
    if vbase:
        keep = {k: x for k, x in (exp.get("voice") or {}).items() if k not in ("mode", "speaker", "instruct", "language")}
        exp["voice"] = {**vbase, **keep}
    if loud is not None:
        exp.setdefault("voice", {})["loudness"] = loud
    if rate:
        exp.setdefault("voice", {})["rate"] = rate
    if trim is not None:
        exp.setdefault("voice", {})["trim"] = trim
    if extra_sub:
        exp.setdefault("subtitles", {}).update(extra_sub)
    acc = (look.get("colors") or {}).get("accent") or (exp.get("theme") or {}).get("accent")
    if acc and str(acc).startswith("#"):
        raw["accent"] = acc
    for rel in X.look_files(look) + ([exp["music"]["src"]] if (exp.get("music") or {}).get("src") and "music" in extra else []):
        a, b = base / rel, d / rel
        if a.resolve() != b.resolve():
            b.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(a, b)
    (d / "skill.json").write_text(json.dumps(raw, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    md_file = d / "SKILL.md"
    if md_file.is_file():
        md = md_file.read_text(encoding="utf-8")
        md_file.write_text(_set_section(md, "Look and voice (already set by `vf new`)",
                                        "\n".join("- " + x for x in _look_lines(exp))), encoding="utf-8")
    return load(d, s["origin"])


def add_example(ref: str, work: Path, slug: str | None = None, video: bool = True, replace: bool = False,
                showcase: bool = False) -> dict:
    """A finished work made with the skill → one of its examples; SKILL.md and DESCRIPTION.md list it.
    showcase: a built-in skill's example, a film in the gallery's studio folder (folder name `<skill>--<slug>`);
    the entry points at that folder ("studio") and no preview is copied into the skill."""
    s = resolve(ref)
    if s["origin"] == "built-in" and not showcase:
        raise SystemExit(f"error: {s['id']} is built in; its examples are films in the studio folder: "
                         "add one with --showcase (for people who maintain ViralFactory)")
    if showcase and s["origin"] != "built-in":
        raise SystemExit(f"error: --showcase is for built-in skills; {s['id']} carries its examples itself")
    d = Path(s["dir"])
    work = work.resolve()
    if showcase:
        video = False
    f, fin = work / "explainer.json", work / "final.mp4"
    if not f.is_file():
        raise SystemExit(f"error: {work} is not an explainer work (no explainer.json)")
    if not fin.is_file():
        raise SystemExit(f"error: {work} has no final.mp4 yet (vf make it first)")
    doc = json.loads(f.read_text(encoding="utf-8"))
    if not doc.get("shots"):
        raise SystemExit("error: the work has no shots")
    base = re.sub(r"[^a-z0-9-]+", "-", (slug or work.name.split("--")[-1]).lower()).strip("-") or "example"
    # the examples as written in skill.json (load() adds this machine's *_path keys; they must not go back in)
    exs = list(json.loads((d / "skill.json").read_text(encoding="utf-8")).get("examples") or [])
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
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(fin)],
                       capture_output=True, text=True)
    try:                                     # the page shows it before the film is here (a published copy plays)
        ex["duration"] = round(float(r.stdout.strip()), 2)
    except ValueError:
        pass
    if showcase:
        ex["studio"] = work.name
    tl = timeline_of(work)
    if tl:
        ex["timeline"] = tl
    if _grab(fin, 2.0, d / "examples" / f"{sl}.jpg"):
        ex["poster"] = f"examples/{sl}.jpg"
    if video:
        # a preview, not the master: a skill is shared as a folder, so keep its examples a few MB a minute
        dst = d / "examples" / f"{sl}.mp4"
        dst.unlink(missing_ok=True)
        if preview_film(fin, dst) != dst:
            shutil.copy2(fin, dst)
        ex["video"] = f"examples/{sl}.mp4"
    elif (d / "examples" / f"{sl}.mp4").exists():
        (d / "examples" / f"{sl}.mp4").unlink()
    old = next((i for i, x in enumerate(exs) if x.get("slug") == sl), None)
    if old is None:
        exs.append(ex)
    else:                                    # made again: same place in the list, and its published copy stays linked
        if exs[old].get("film_url"):
            ex["film_url"] = exs[old]["film_url"]
        exs[old] = ex
    meta = json.loads((d / "skill.json").read_text(encoding="utf-8"))
    meta["examples"] = exs
    (d / "skill.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    before = dict(doc)
    if showcase:
        doc.pop("made_skill", None)          # the gallery shows it as the skill's example, not as someone's work
        doc["showcase"], doc["template"] = True, s["id"]
    elif doc.get("template") == s["id"] and not doc.get("made_skill"):
        doc["made_skill"] = s["id"]          # the trial video of this skill: the gallery links the work to it
    if doc != before:
        tmp = f.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        os.replace(tmp, f)
    md = (d / "SKILL.md").read_text(encoding="utf-8")
    (d / "SKILL.md").write_text(_set_section(md, "Examples", f"{EXAMPLES_INTRO}\n\n{_example_lines(exs)}"), encoding="utf-8")
    if (d / "DESCRIPTION.md").is_file():
        dm = (d / "DESCRIPTION.md").read_text(encoding="utf-8")
        if dm.startswith("<!-- vf:description-template -->"):   # still the draft: write it again from skill.json as it is now
            dm = description_md(meta, draft=True)
        (d / "DESCRIPTION.md").write_text(_set_section(dm, "效果展示", _shows(exs)), encoding="utf-8")
    out = load(d, s.get("origin", ""))
    out["added"], out["replaced"] = sl, old is not None
    return out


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
    a.add_argument("--no-media", action="store_true", help="skip speech and on-screen text (the study environment)")
    a = sub.add_parser("compare"); a.add_argument("reference"); a.add_argument("trial"); a.add_argument("-o", "--out", required=True)
    a.add_argument("--no-media", action="store_true")
    a = sub.add_parser("look"); a.add_argument("ref"); a.add_argument("--from", dest="src", required=True,
                                                                        help="a look .json file, or a project folder")
    a = sub.add_parser("new"); a.add_argument("id"); a.add_argument("--name", required=True); a.add_argument("--base")
    a.add_argument("--look", help="a look .json file (the study's look-draft.json, finished) or a project folder")
    a.add_argument("--tagline", default=""); a.add_argument("--summary", default=""); a.add_argument("--style")
    a.add_argument("--speaker"); a.add_argument("--instruct"); a.add_argument("--ratio", action="append")
    a.add_argument("--made-from", default="")
    a = sub.add_parser("add-example"); a.add_argument("ref"); a.add_argument("work"); a.add_argument("--slug")
    a.add_argument("--no-video", action="store_true"); a.add_argument("--replace", action="store_true")
    a.add_argument("--showcase", action="store_true")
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
        d = Path(args.dir).expanduser()
        if not (d / "skill.json").is_file():          # an id works too
            d = next((Path(x["dir"]) for x in all_skills() if x.get("id") == args.dir), d)
        errs, warns = check(d)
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
    if args.cmd == "compare":
        out = Path(args.out).resolve()
        res = compare(Path(args.reference), Path(args.trial), out, media=not args.no_media)
        print(f"{res['close']} of {res['measures']} measures same or close → {out / 'compare.md'}; side by side: {', '.join(res['sheets'])}")
        for d in res["differences"]:
            print(f"  - {d}")
        return
    if args.cmd == "study":
        out = Path(args.out).resolve()
        doc = study(Path(args.video), out, args.threshold, args.min_shot, media=not args.no_media)
        r = doc["rhythm"]
        print(f"{doc['duration']:.1f} s {doc['ratio']}, {r['shots']} shots ({r['average']} s each) → {out / 'study.md'}; "
              f"sheets: {', '.join(doc['sheets'])}; strips: {', '.join(doc['strips'])}"
              + ("" if doc.get("media") else "; no speech or on-screen text (no study environment: vf.py setup --install --study)"))
        return
    if args.cmd == "new":
        s = new_skill(args.id, args.name, args.base, args.tagline, args.summary, args.style, args.speaker, args.ratio,
                      args.made_from, args.instruct, Path(args.look) if args.look else None)
        print(f"draft {s['name']} ({s['id']}) → {s['dir']}\nwrite \"How to write it\" in its SKILL.md; make a trial video "
              f"with `vf new --skill {s['id']}` (it prints the project folder, DIR), then `skills.py add-example {s['id']} DIR`")
        return
    if args.cmd == "look":
        s = set_look(args.ref, Path(args.src))
        lk = (s.get("explainer") or {}).get("look") or {}
        print(f"{s['name']} ({s['id']}): look with {', '.join(sorted(lk)) or 'nothing'} → {s['dir']}/skill.json")
        return
    if args.cmd == "add-example":
        s = add_example(args.ref, Path(args.work), args.slug, not args.no_video, args.replace, args.showcase)
        print(f"{s['name']} ({s['id']}): example {s['added']} {'replaced' if s['replaced'] else 'added'} "
              f"({len(s.get('examples') or [])} in all)")
        errs, warns = check(Path(s["dir"]))
        for w in warns:
            print(f"warning: {w}")
        for e in errs:
            print(f"error: {e}")


if __name__ == "__main__":
    main()
