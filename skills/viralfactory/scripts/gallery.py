#!/usr/bin/env python3
"""The gallery: browse skills and their example videos, make a video with one, share one.

  gallery.py prepare STUDIO_DIR [--voices]       posters, durations, the films' previews for skill packages
                                                 (and voice samples) → STUDIO_DIR/_gallery/
  gallery.py serve STUDIO_DIR [--port 8780] [--editor-port 8770] [--host 127.0.0.1]

STUDIO_DIR holds the example projects, one folder each, and the person's own videos in works/.
An example is a folder with explainer.json whose "showcase" is true (its template in "template",
its film final.mp4), or with showcase.json for a film made another way, e.g. a recast:
  {"template": "recast", "title": "…", "video": "/abs/path/final.mp4", "poster_at": 6.5,
   "note": "what was swapped for what"}
Skills are skills.py's: the built-in skills/<id>/ and yours in $VF_HOME/skills (made from a
work or imported from a package); a skill of yours shows the examples it carries.

The page (gallery/ in the skill) lists the skills by category, plays their examples, and
"用这个技能做视频" makes works/<yyyymmdd-hhmmss>/ with `explainer.py new --skill --topic --ratio
--speaker`, writes .editor/agent.json (the agent's environment: VF_TTS_PYTHON, OMP_NUM_THREADS),
opens it in the editor (editor.py on --editor-port, started and stopped by this server, one
project at a time) and sends the agent its first message: make the film with the skill.
"我的作品" lists works/, reopens any of them (or an example) in the editor, downloads the MP4
and turns a finished one into a new skill. A skill's page downloads it as a package (.zip) to
give to someone; "导入技能包" installs one (checked: text, data, pictures and films only).

Python standard library and ffmpeg only. The editor needs that port forwarded too.
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
STATIC = SKILL / "gallery"
EXPLAINER = HERE / "explainer.py"
EDITOR = HERE / "editor.py"
sys.path.insert(0, str(HERE))
import _compat as C  # noqa: E402
import skills as K  # noqa: E402
import voice as V  # noqa: E402
import explainer as X  # noqa: E402

VOICE_LINE = "你好，我是{name}。给我一个题目，我用一分钟把它讲清楚。"
STATE_NAMES = {"new": "刚开始", "writing": "写稿中", "making": "制作中", "ready": "可以预览", "exported": "已导出"}


def ffprobe(path: Path) -> dict:
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height:format=duration", "-of", "json", str(path)], capture_output=True, text=True)
    try:
        d = json.loads(r.stdout)
        st = d["streams"][0]
        return {"w": int(st["width"]), "h": int(st["height"]), "duration": round(float(d["format"]["duration"]), 2)}
    except (KeyError, IndexError, ValueError):
        return {}


def grab(video: Path, at: float, out: Path, width: int = 720) -> bool:
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".part.jpg")
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(0.0, at):.2f}", "-i", str(video), "-frames:v", "1",
                        "-vf", f"scale={width}:-2", "-q:v", "3", str(tmp)], capture_output=True)
    if r.returncode == 0 and tmp.exists():
        os.replace(tmp, out)
        return True
    return False


def before_after(before: Path, after: Path, at: float, out: Path) -> bool:
    """A 9:16 card for a landscape recast: the original frame above, the result below, labelled."""
    font = C.any_font_file()
    half = "crop=ih*9/8:ih,scale=720:640"
    lab = (f"drawtext={font}text='{{t}}':x=22:y=20:fontsize=34:fontcolor=white:"
           "box=1:boxcolor=black@0.55:boxborderw=10")
    fc = (f"[0:v]{half},{lab.format(t='原片')}[a];[1:v]{half},{lab.format(t='换角后')}[b];"
          "[a][b]vstack,drawbox=x=0:y=638:w=iw:h=4:color=white@0.9:t=fill")
    out.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{at:.2f}", "-i", str(before), "-ss", f"{at:.2f}", "-i", str(after),
                        "-filter_complex", fc, "-frames:v", "1", "-q:v", "3", str(out)], capture_output=True, text=True)
    return r.returncode == 0 and out.exists()


def storyboard(video: Path, duration: float, first: float, out: Path) -> bool:
    """A 9:16 card for a landscape film: three of its moments stacked, like a strip of storyboard."""
    times = [first, duration * 0.4, duration * 0.72]
    ins, fc = [], []
    for k, t in enumerate(times):
        ins += ["-ss", f"{max(0.0, min(t, duration - 0.2)):.2f}", "-i", str(video)]
        fc.append(f"[{k}:v]scale=720:405,setsar=1,pad=720:411:0:0:color=0x111318[f{k}]")
    fc.append("[f0][f1][f2]vstack=inputs=3,crop=720:1227:0:0")
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".part.jpg")
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(fc), "-frames:v", "1", "-q:v", "3", str(tmp)],
                       capture_output=True)
    if r.returncode == 0 and tmp.exists():
        os.replace(tmp, out)
        return True
    return False


# ------------------------------------------------------------------ catalog

class Studio:
    def __init__(self, root: Path):
        self.root = root
        self.g = root / "_gallery"
        self.works = root / "works"
        self.meta_f = self.g / "meta.json"
        self.lock = threading.Lock()

    def skills(self) -> list[dict]:
        return K.all_skills()

    def _meta(self) -> dict:
        try:
            return json.loads(self.meta_f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def _save_meta(self, m: dict) -> None:
        self.g.mkdir(parents=True, exist_ok=True)
        tmp = self.meta_f.with_suffix(".tmp")
        tmp.write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, self.meta_f)

    def examples(self) -> list[dict]:
        """Every example folder: (id, template, title, video path, poster time, …)."""
        out = []
        for d in sorted(p for p in self.root.iterdir() if p.is_dir() and not p.name.startswith(("_", ".")) and p.name != "works"):
            ex = None
            if (d / "showcase.json").is_file():
                s = json.loads((d / "showcase.json").read_text(encoding="utf-8"))
                ex = {"id": d.name, "template": s["template"], "title": s.get("title", d.name), "video": Path(s["video"]),
                      "poster_at": float(s.get("poster_at", 2.0)), "note": s.get("note", ""), "dir": d, "shots": s.get("shots"),
                      "before": Path(s["before"]) if s.get("before") else None}
            elif (d / "explainer.json").is_file():
                doc = json.loads((d / "explainer.json").read_text(encoding="utf-8"))
                if not doc.get("showcase") or not doc.get("template"):
                    continue
                ex = {"id": d.name, "template": doc["template"], "title": doc.get("title", d.name), "video": d / "final.mp4",
                      "poster_at": self._cover_time(d), "note": doc.get("request", ""), "dir": d, "shots": len(doc.get("shots", [])),
                      "style": doc.get("style"), "speaker": (doc.get("voice") or {}).get("speaker")}
            if ex:
                out.append(ex)
        # a built-in skill's examples whose films are not in this studio (a fresh install: the skill folder has
        # their posters and scripts; the films play from the published copy, film_url)
        have = {ex["id"] for ex in out if ex["video"].is_file()}
        for sk in self.skills():
            if sk["origin"] != "built-in":
                continue
            for e in sk["examples"]:
                eid = e.get("studio") or f"{sk['id']}~{e['slug']}"
                if eid in have or not e.get("film_url") or not e.get("poster_path"):
                    continue
                out = [x for x in out if x["id"] != eid]
                out.append({"id": eid, "template": sk["id"], "title": e.get("title", e["slug"]), "video": None,
                            "remote": e["film_url"], "poster_file": Path(e["poster_path"]),
                            "poster_url": f"/s/{sk['id']}/{e['poster']}", "duration": e.get("duration"),
                            "poster_at": 2.0, "note": "", "dir": Path(sk["dir"]), "shots": e.get("shots"),
                            "timeline": e.get("timeline") or []})
        # a skill of yours carries its own examples (its film, its poster, its script and timeline)
        for sk in self.skills():
            if sk["origin"] == "built-in":
                continue
            for e in sk["examples"]:
                if e.get("video_path"):
                    out.append({"id": f"{sk['id']}~{e['slug']}", "template": sk["id"], "title": e.get("title", e["slug"]),
                                "video": Path(e["video_path"]), "poster_at": float(e.get("poster_at", 2.0)), "note": "",
                                "dir": Path(sk["dir"]), "shots": e.get("shots"), "timeline": e.get("timeline") or []})
        return out

    @staticmethod
    def _cover_time(d: Path) -> float:
        """A moment in the first shot after its entrance has settled."""
        try:
            lines = json.loads((d / "voice" / "lines.json").read_text(encoding="utf-8"))
            first = (lines.get("lines") or lines)[0]
            end = float(first.get("end", 2.6))
            return max(0.8, min(end - 0.3, 2.4))
        except (OSError, ValueError, IndexError, KeyError, TypeError, AttributeError):
            return 2.0

    def ensure(self, ex: dict, meta: dict) -> dict:
        """Duration, size and poster of one example (made once; again when the film changes)."""
        if ex.get("remote"):           # played from its published copy: the size from its poster
            pf = ex["poster_file"]
            st = pf.stat()
            stamp = f"remote:{st.st_size}:{int(st.st_mtime)}"
            m = meta.get(ex["id"]) or {}
            if m.get("stamp") != stamp:
                r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                                    "-of", "csv=p=0", str(pf)], capture_output=True, text=True)
                try:
                    w, h = (int(x) for x in r.stdout.strip().split(",")[:2])
                except ValueError:
                    return {}
                m = {"stamp": stamp, "w": w, "h": h}
                meta[ex["id"]] = m
            tl = ex.get("timeline") or []
            dur = ex.get("duration") or ((tl[-1]["t"] + 3.0) if tl else 0.0)
            return {**m, "duration": round(float(dur), 2)}
        v = ex["video"]
        if not v.is_file():
            return {}
        st = v.stat()
        stamp = f"{st.st_size}:{int(st.st_mtime)}"
        m = meta.get(ex["id"]) or {}
        poster = self.g / "posters" / f"{ex['id']}.jpg"
        pair = self.g / "posters" / f"{ex['id']}-pair.jpg"
        stack = self.g / "posters" / f"{ex['id']}-stack.jpg"
        before = ex.get("before")
        has_before = bool(before and before.is_file())
        wide = m.get("w", 0) > m.get("h", 0) and not has_before
        if m.get("stamp") != stamp or not poster.exists() or (has_before and not pair.exists()) or (wide and not stack.exists()):
            info = ffprobe(v)
            if not info:
                return {}
            grab(v, ex["poster_at"], poster, 720)
            m = {"stamp": stamp, **info}
            if has_before and before_after(before, v, ex["poster_at"], pair):
                m["pair"] = True
            elif not has_before and info["w"] > info["h"] and storyboard(v, info["duration"], ex["poster_at"], stack):
                m["stack"] = True
            meta[ex["id"]] = m
        return m

    def voices(self) -> list[dict]:
        vd = self.g / "voices"
        return [{"id": n, "desc": desc, "lang": lang, "sample": f"/g/voices/{n}.wav" if (vd / f"{n}.wav").exists() else None}
                for n, desc, lang in V.SPEAKERS]

    def work_list(self, open_root: Path | None) -> list[dict]:
        out = []
        if not self.works.is_dir():
            return out
        for d in sorted(self.works.iterdir(), reverse=True):
            f = d / "explainer.json"
            if not f.is_file():
                continue
            try:
                doc = json.loads(f.read_text(encoding="utf-8"))
            except ValueError:
                continue
            shots = doc.get("shots") or []
            state = "new"
            if shots:
                state = "writing"
                if (d / "voice" / "narration.wav").exists():
                    state = "making"
                try:
                    proj = json.loads((d / "project.json").read_text(encoding="utf-8"))
                    if proj.get("live"):          # being made: the timeline shows the plan's stills, shot by shot replaced
                        state = "making"
                    elif len(proj["tracks"]["main"]["elements"]) >= len(shots):
                        state = "ready"
                except (OSError, ValueError, KeyError):
                    pass
            fin = d / "final.mp4"
            poster = None
            if fin.exists():
                state = "exported"
                p = self.g / "works" / f"{d.name}.jpg"
                if not p.exists() or p.stat().st_mtime < fin.stat().st_mtime:
                    grab(fin, self._cover_time(d), p, 540)
                poster = f"/g/works/{d.name}.jpg" if p.exists() else None
            elif (doc.get("making") or {}).get("reference"):       # a skill being made: its reference video
                ref = d / doc["making"]["reference"]
                p = self.g / "works" / f"{d.name}-ref.jpg"
                if ref.is_file() and not p.exists():
                    grab(ref, min(1.5, float(doc["making"].get("duration") or 3) / 2), p, 360)
                poster = f"/g/works/{d.name}-ref.jpg" if p.exists() else None
            w, h = (doc.get("canvas") or {}).get("w", 1080), (doc.get("canvas") or {}).get("h", 1920)
            out.append({"id": d.name, "title": doc.get("title") or d.name, "template": doc.get("template"),
                        "made_skill": doc.get("made_skill"),
                        "making": {k: (doc.get("making") or {}).get(k) for k in ("from", "name", "reference_name")}
                        if doc.get("making") else None,
                        "topic": doc.get("request", ""), "shots": len(shots), "state": state, "state_name": STATE_NAMES[state],
                        "created": d.stat().st_ctime, "ratio": f"{w}:{h}", "w": w, "h": h, "poster": poster,
                        "video": f"/w/{d.name}/final.mp4" if fin.exists() else None,
                        "open": open_root is not None and open_root == d.resolve()})
        return out

    def catalog(self, editor: "Editor") -> dict:
        with self.lock:
            meta = self._meta()
            before = json.dumps(meta, sort_keys=True)
            exs = self.examples()
            by_t: dict[str, list] = {}
            for ex in exs:
                m = self.ensure(ex, meta)
                if not m:
                    continue
                remote = bool(ex.get("remote"))
                by_t.setdefault(ex["template"], []).append({
                    "id": ex["id"], "title": ex["title"], "note": ex["note"], "shots": ex["shots"],
                    "video": ex["remote"] if remote else f"/v/{ex['id']}",
                    "poster": ex["poster_url"] if remote else f"/g/posters/{ex['id']}.jpg", "online": remote,
                    "duration": m["duration"], "w": m["w"], "h": m["h"],
                    "pair": f"/g/posters/{ex['id']}-pair.jpg" if m.get("pair") else None,
                    "stack": f"/g/posters/{ex['id']}-stack.jpg" if m.get("stack") else None,
                    "before": f"/v/{ex['id']}/before" if ex.get("before") and ex["before"].is_file() else None,
                    "editable": (ex["dir"] / "project.json").exists() and (ex["dir"] / "explainer.json").exists(),
                    "script": ex.get("timeline") or script_of(ex)})
            if json.dumps(meta, sort_keys=True) != before:
                self._save_meta(meta)
        tpls = []
        for t in self.skills():
            # in the skill's own order (skill.json "examples"); studio films it does not list come last
            order = {e["studio"]: i for i, e in enumerate(t.get("examples") or []) if e.get("studio")}
            ex = sorted(by_t.get(t["id"], []), key=lambda e: order.get(e["id"], len(order)))
            # the cover: the first portrait example's first shot (a real frame, in the template's look)
            cover = next((e for e in ex if e["h"] > e["w"]), None)
            pair = next((e for e in ex if e.get("pair")), None)
            if cover:
                art, film = cover["poster"], cover["video"]
            elif pair:   # a landscape recast: original above, result below
                art, film = pair["pair"], None
            elif (sb := next((e for e in ex if e.get("stack")), None)):   # a landscape film: three moments stacked
                art, film = sb["stack"], None
            else:
                art, film = (ex[0]["poster"], None) if ex else (None, None)
            if not art:      # a skill shared without films: its first poster
                pe = next((e for e in t["examples"] if e.get("poster_path")), None)
                art = f"/s/{t['id']}/{pe['poster']}" if pe else None
            if not art and (Path(t["dir"]) / "cover.jpg").is_file():     # no examples at all: the skill's cover
                art = f"/s/{t['id']}/cover.jpg"
            tpls.append({k: v for k, v in t.items() if k not in ("dir", "examples")}
                        | {"examples": ex, "cover": art, "cover_video": film, "mine": t["origin"] != "built-in",
                           "pack_mb": round(self.pack_size(t) / 1e6, 1)})
        return {"skills": tpls, "voices": self.voices(), "default_voice": V.default_speaker(), "works": self.work_list(editor.root),
                "editor": editor.status(), "recording": bool(K.study_python())}

    def pack_size(self, t: dict) -> int:
        """About how big its package is: the skill's files and the examples' films."""
        d = Path(t["dir"])
        n = sum(p.stat().st_size for p in d.rglob("*") if p.is_file() and not p.is_symlink())
        for e in t["examples"]:
            if not e.get("video_path") and e.get("studio"):
                f = K.studio_film(self.root / e["studio"])
                if f:    # the package ships the preview (made by `prepare` or the first download), else the film
                    f = K.preview_cached(f, self.g / "previews" / f"{e['studio']}.mp4") or f
                n += f.stat().st_size if f else 0
        return n

    def pack(self, sid: str) -> Path:
        """The skill as a package, cached in _gallery/packs until a file it holds changes."""
        t = K.resolve(sid)
        d = Path(t["dir"])
        srcs = [p for p in d.rglob("*") if p.is_file()]
        srcs += [f for e in t["examples"] if e.get("studio") and (f := K.studio_film(self.root / e["studio"]))]
        stamp = max((p.stat().st_mtime for p in srcs), default=0)
        out = self.g / "packs" / f"{t['id']}.vf-skill.zip"
        with self.lock:
            if not out.exists() or out.stat().st_mtime < stamp:
                K.pack(str(d), out, self.root, True)
        return out

    def resolve_example(self, eid: str) -> dict | None:
        return next((e for e in self.examples() if e["id"] == eid), None)


def script_of(ex: dict) -> list[dict]:
    """The film shot by shot, for the detail page: when it starts, what is said (or shown), its layout."""
    pj = ex["dir"] / "project.json"
    if not pj.exists():
        if not ex.get("video"):
            return []
        pj = ex["video"].parent / "project.json"      # a recast showcase points at its project's film
    try:
        els = json.loads(pj.read_text(encoding="utf-8"))["tracks"]["main"]["elements"]
    except (OSError, ValueError, KeyError, TypeError):
        return []
    out = []
    for e in els:
        o = e.get("origin") or {}
        text = o.get("line") or o.get("summary") or ""
        if text:
            out.append({"t": round(float(e.get("startTime", 0)), 2), "text": text, "layout": o.get("layout")})
    return out


# ------------------------------------------------------------------ editor (one at a time)

def port_busy(port: int, host: str = "127.0.0.1") -> bool:
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex((host, port)) == 0


class Editor:
    """The editor for one project at a time, as a child process of this server."""

    def __init__(self, port: int, host: str, log: Path):
        self.port, self.host, self.log = port, host, log
        self.proc: subprocess.Popen | None = None
        self.root: Path | None = None
        self.lock = threading.Lock()

    def status(self) -> dict:
        alive = self.proc is not None and self.proc.poll() is None
        return {"port": self.port, "running": alive, "project": str(self.root) if alive and self.root else None,
                "name": self.root.name if alive and self.root else None}

    def open(self, root: Path) -> None:
        with self.lock:
            root = root.resolve()
            if self.proc is not None and self.proc.poll() is None and self.root == root:
                return
            self._close()
            if port_busy(self.port):
                raise RuntimeError(f"端口 {self.port} 已被别的程序占用（不是画廊打开的编辑器），关掉它再试")
            self.log.parent.mkdir(parents=True, exist_ok=True)
            lf = open(self.log, "a", encoding="utf-8")
            self.proc = subprocess.Popen([sys.executable, str(EDITOR), str(root), "--port", str(self.port), "--host", self.host],
                                         stdout=lf, stderr=lf, stdin=subprocess.DEVNULL, **C.group_kwargs())
            self.root = root
            for _ in range(60):
                if self.proc.poll() is not None:
                    raise RuntimeError(f"编辑器没能启动，看 {self.log}")
                try:
                    with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/api/project", timeout=2):
                        return
                except (urllib.error.URLError, OSError):
                    time.sleep(0.5)
            raise RuntimeError("编辑器 30 秒内没有响应")

    def _close(self) -> None:
        if self.proc is not None and self.proc.poll() is None:
            C.kill_group(self.proc)
            try:
                self.proc.wait(5)
            except subprocess.TimeoutExpired:
                C.kill_group(self.proc, hard=True)
        self.proc, self.root = None, None

    def close(self) -> None:
        with self.lock:
            self._close()

    def chat(self, text: str, context: str, display: str = "") -> None:
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}/api/chat", method="POST",
                                     data=json.dumps({"text": text, "context": context, "display": display}, ensure_ascii=False).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=15) as r:
            r.read()


# ------------------------------------------------------------------ create

def first_message(t: dict, topic: str, ratio: str, speaker: str, root: Path, kind: str, rec: dict | None = None,
                  mine: list | None = None, handoff: bool = False) -> str:
    """The message that starts the agent on a new work. handoff: the user switched on 你定，直接做 (no plan to wait
    for, no questions; it says at the end what it decided)."""
    # a script the agent writes starts as a story outline (references/story.md); not for a skill that takes a song or clips
    story = kind not in ("script", "recording") and "topic" in ((t.get("input") or {}).get("accepts") or ["topic"])
    if kind == "recording":
        what = (f"用户上传了自己的录音「{rec['name']}」（{rec['duration']:.0f} 秒），旁白就用这段录音，不配音。"
                f"录音已听写成 {rec['lines']} 句、一句一个镜头，写在 explainer.json 里（每镜的 span 是这句在录音里的起止秒数）。\n"
                "先对照听写改正听错的字（同音字最多），span 不要动；句子太碎就把相邻两镜合成一镜"
                "（文字接起来，span 取前一句的开始到后一句的结束）。")
        doing = "改字、分镜、找图、出片"
    elif kind == "script":
        what = "用户给了现成的稿子（script.txt，已按句分进 explainer.json）：一字不改，只分镜、选版式、找图。"
        doing = "分镜、配音、找图、出片"
    elif topic:
        what = f"题目：{topic}\n" + ("先写故事大纲，再按技能的写法写稿。" if story else "先按技能的写法写稿。")
        doing = "写故事大纲、写稿、配音、找图、出片" if story else "写稿、配音、找图、出片"
    else:
        what = ("用户没写题目，只给了自己的图片和视频：先看素材，定一个适合这个技能的题目，"
                + ("写故事大纲，" if story else "") + "再按技能的写法写稿。")
        doing = "定题、写故事大纲、写稿、配音、补图、出片" if story else "定题、写稿、配音、补图、出片"
    if mine:
        pics = sum(1 for m in mine if m["kind"] == "image")
        what += (f"\n用户附上了自己的 {pics} 张图片、{len(mine) - pics} 段视频（已放进 media/mine/，编号见 explainer.json 的 mine，"
                 "总览图 media/mine/sheet.jpg）。先看总览图，围绕这些素材分镜：能用用户素材的镜头优先用"
                 "（vf.py pick 项目 s03=mine:2；视频可以写 mine:4@12.5，从第 12.5 秒开始），素材不够的镜头再搜图。"
                 "用户的素材不用署名；画面里的事实以素材为准，不要编造素材里没有的东西。")
    mute = ((t.get("explainer") or {}).get("voice") or {}).get("off") is True
    voice = "旁白是用户的录音" if kind == "recording" else "没有配音（字幕讲故事，配音乐）" if mute else f"音色 {speaker}"
    return (f"用「{t['name']}」技能做一条视频。\n{what}\n比例 {ratio}，{voice}。\n\n"
            f"先读 {Path(t['dir']) / 'SKILL.md'}（这个技能的写法）和 {SKILL / 'types' / 'explainer' / 'README.md'}，"
            f"然后在 {root} 里{doing}（explainer.json 已建好）。"
            + (f"先按 {SKILL / 'references' / 'topics.md'} 想好角度（题目太宽就先给我几个候选标题挑），"
               f"故事大纲写在 {root / 'story.md'}，按 {SKILL / 'references' / 'story.md'}：开头 3 秒的钩子（第一句不超过 16 个字，"
               "第 0 帧就是完整画面）、8 秒内第一个爆点（那一镜标 \"beat\": \"payoff\"）、对手或倒计时、反转、呼应开头的结局；"
               "每 2–3 秒换一个画面，一句台词一个画面。过完检查再写台词，平淡的就重写。"
               if story else "")
            + "事实要准确，图片用真实来源并按许可署名。"
            + (f"我选了「你定，直接做」：所有决定都交给你，不要出创作规划等我确认，也不要问我问题，题目方向、分镜、画面都由你定。"
               f"有配音的片子，在故事的每个节拍给那一镜写 tone（这几句怎么说）。台词和图片定好后直接运行 python3 {SKILL / 'scripts' / 'vf.py'} make {root} --yes，一口气做完。"
               "做完告诉我你替我定了什么（方向、标题、每镜画面的取舍）、片长、一句话转述和每镜内容。"
               if handoff else
               f"开始前如果缺一个只有我能回答的问题（比如题目太宽、要选一个方向），用 python3 {SKILL / 'scripts' / 'card.py'} ask {root} "
               "--question … --option … --option … 出一张选择卡片问我，一次只问一件事，然后停下等我点；能自己定的就自己定，不要问。"
               f"有配音的片子，在故事的每个节拍（开头钩子、追问、升级、低谷、反转、结尾）给那一镜写 tone（这几句怎么说，比如「压低声音，卖个关子」「惊讶，加重语气」）。"
               f"台词和图片定好后，先给每镜写一句 brief（画面里是什么、发生什么）"
               + (f"，运行 python3 {SKILL / 'scripts' / 'vf.py'} plan {root} --draft，按 {SKILL / 'references' / 'viewer-review.md'} "
                  "让一个没看过故事的新观众只看开头 3 秒和分镜打分，按它的意见改好" if story else "")
               + f"，再运行 python3 {SKILL / 'scripts' / 'vf.py'} plan {root}，"
               "出一份创作规划（每镜一张预览图、台词和说明，对话里会出现「创作规划」卡片），然后停下来等我确认；"
               "我点「开始制作」或说可以之后才配音、渲染、出片（编辑器里会先放出整条片子的预览图，做好一镜换一镜）。"
               "做完告诉我片长、一句话转述和每镜内容。"))


def new_work_dir(studio: Studio) -> Path:
    studio.works.mkdir(parents=True, exist_ok=True)
    name = time.strftime("%Y%m%d-%H%M%S")
    root = studio.works / name
    k = 1
    while root.exists():
        k += 1
        root = studio.works / f"{name}-{k}"
    return root


def write_agent_cfg(root: Path, agent_cmd: list | None) -> None:
    """How the editor starts the agent for this project (the TTS env, and a test agent if given)."""
    cfg = {"env": {k: v for k, v in {"VF_TTS_PYTHON": os.environ.get("VF_TTS_PYTHON"),
                                     "OMP_NUM_THREADS": os.environ.get("OMP_NUM_THREADS", "4"),
                                     "VF_FFMPEG_THREADS": os.environ.get("VF_FFMPEG_THREADS", "4")}.items() if v}}
    if agent_cmd:
        cfg.update(command=agent_cmd, resume=agent_cmd)
    (root / ".editor").mkdir(parents=True, exist_ok=True)
    (root / ".editor" / "agent.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")


def create(studio: Studio, editor: Editor, body: dict, agent_cmd: list | None) -> dict:
    tid = str(body.get("skill") or body.get("template") or "")
    t = next((x for x in studio.skills() if x["id"] == tid), None)
    if not t:
        raise ValueError("没有这个技能")
    if t.get("type", "explainer") != "explainer":
        raise ValueError("这个技能要上传原视频和照片，还不能在这里直接开始")
    kind = body.get("kind") if body.get("kind") in ("script", "recording") else "topic"
    script = kind == "script"
    handoff = body.get("handoff") is True      # 你定，直接做: no plan to confirm, no questions
    raw = str(body.get("topic", "")).strip()
    topic = re.sub(r"\s+", " ", raw)
    rec = up = None
    toks = body.get("media") or []
    if not isinstance(toks, list) or len(toks) > MAX_MINE:
        raise ValueError(f"图片和视频一次最多 {MAX_MINE} 个")
    mine = []
    for tok in toks:
        f = studio.g / "uploads" / str(tok)
        if not re.fullmatch(r"[\w.-]+", str(tok)) or not f.is_file() or f.suffix.lower() not in IMAGE_EXT | VIDEO_EXT:
            raise ValueError("有一个图片或视频没传上来，删掉它再传一次")
        mine.append(f)
    if kind == "recording":
        tok = str(body.get("upload") or "")
        up = studio.g / "uploads" / tok
        if not re.fullmatch(r"[\w.-]+", tok) or not up.is_file() or up.suffix.lower() not in AUDIO_EXT | VIDEO_EXT:
            raise ValueError("先上传录音")
        if not K.study_python():
            raise ValueError("用录音要先装听写环境：python3 scripts/vf.py setup --install --study")
        rec = json.loads(up.with_suffix(".json").read_text(encoding="utf-8"))
    elif len(topic) < 2 and not (mine and not script):
        raise ValueError("先贴上稿子" if script else "先写一个题目，或者放几张图片、视频进来")
    if len(raw) > (8000 if script else 500):
        raise ValueError("稿子太长了（8000 字以内）" if script else "题目太长了（500 字以内）；有现成的稿子就选「贴稿子」")
    ratio = str(body.get("ratio") or (t.get("ratios") or ["9:16"])[0])
    if ratio not in (t.get("ratios") or ["9:16"]):
        raise ValueError(f"这个技能支持的比例：{'、'.join(t.get('ratios') or [])}")
    speaker = str(body.get("voice") or V.house_voice((t.get("explainer") or {}).get("voice") or {}).get("speaker") or ((t.get("explainer") or {}).get("voice") or {}).get("speaker") or "Serena")
    if speaker not in {n for n, _d, _l in V.SPEAKERS}:
        raise ValueError("没有这个音色")
    root = new_work_dir(studio)
    cmd = [sys.executable, str(EXPLAINER), "new", str(root), "--skill", t["dir"], "--ratio", ratio, "--speaker", speaker]
    if script:
        root.mkdir(parents=True)
        (root / "script.txt").write_text(raw + "\n", encoding="utf-8")
        cmd += ["--script", str(root / "script.txt")]
    elif rec:
        cmd += ["--recording", str(up)]
    elif topic:
        cmd += ["--topic", topic, "--title", topic[:20]]
    names, held = {}, studio.g / "uploads" / f"{root.name}-in"
    if mine:              # under the user's own file names, so the agent and the work show them
        held.mkdir(parents=True, exist_ok=True)
        for f in mine:
            meta = f.with_suffix(".json")
            nm = (json.loads(meta.read_text(encoding="utf-8")).get("name") if meta.exists() else "") or f.name
            stem = re.sub(r"[\\/:*?\"<>|\x00-\x1f]+", "-", Path(nm).stem).strip(" .-")[:60] or f.stem
            named, k = held / f"{stem}{f.suffix}", 1
            while named.exists():
                k += 1
                named = held / f"{stem} ({k}){f.suffix}"
            os.replace(f, named)
            names[named] = f
        cmd += ["--media", *[str(f) for f in names]]
    r = subprocess.run(cmd, capture_output=True, text=True)
    for named, f in names.items():        # back where they were, for a retry; dropped below once the work has them
        if named.exists():
            os.replace(named, f)
    shutil.rmtree(held, ignore_errors=True)
    if r.returncode != 0:
        shutil.rmtree(root, ignore_errors=True)
        msg = (r.stderr or r.stdout).strip()
        if rec and "no speech heard" in msg:
            raise ValueError("这段录音里没听到说话")
        raise RuntimeError(msg[-400:])
    if rec:
        rec["lines"] = len(json.loads((root / "explainer.json").read_text(encoding="utf-8")).get("shots") or [])
        for f in (up, up.with_suffix(".json")):        # the project keeps its own copy
            f.unlink(missing_ok=True)
    have = json.loads((root / "explainer.json").read_text(encoding="utf-8")).get("mine") or []
    for f in mine:                                     # copied into media/mine/
        for x in (f, f.with_suffix(".json"), f.with_name(f"{f.stem}-thumb.jpg")):
            x.unlink(missing_ok=True)
    write_agent_cfg(root, agent_cmd)
    editor.open(root)
    sent = True
    sound = "无配音" if ((t.get("explainer") or {}).get("voice") or {}).get("off") is True else f"音色 {speaker}"
    if script:
        shown = f"用「{t['name']}」技能，把我的稿子做成视频（{len(raw)} 字，{ratio}，{sound}）"
    elif rec:
        shown = f"用「{t['name']}」技能，把我的录音「{rec['name']}」做成视频（{rec['duration']:.0f} 秒，{rec['lines']} 句，{ratio}）"
    elif topic:
        shown = f"用「{t['name']}」技能做一条视频：{topic}（{ratio}，{sound}）"
    else:
        shown = f"用「{t['name']}」技能，拿我的素材做一条视频（{ratio}，{sound}）"
    if have:
        pics = sum(1 for m in have if m["kind"] == "image")
        got = "、".join(x for x in (f"{pics} 张图片" if pics else "", f"{len(have) - pics} 段视频" if len(have) > pics else "") if x)
        shown += f"，附上 {got}"
    if handoff:
        shown += "。你定，直接做"
    try:
        editor.chat(first_message(t, topic, ratio, speaker, root, kind, rec, have, handoff), "从技能页新建", display=shown)
    except (urllib.error.URLError, OSError):
        sent = False
    return {"work": root.name, "editor": editor.status(), "sent": sent, "handoff": handoff}


# ------------------------------------------------------------------ skills: make one from a work, import one

def skill_from_work(studio: Studio, body: dict) -> dict:
    """A finished work → a new skill of yours (its look, voice and shot structure; the film as its example)."""
    wid = str(body.get("work", ""))
    root = studio.works / wid
    if not re.fullmatch(r"[\w-]+", wid) or not (root / "explainer.json").is_file():
        raise ValueError("找不到这个作品")
    if not (root / "final.mp4").is_file():
        raise ValueError("先导出成片，再把它做成技能")
    name = re.sub(r"\s+", " ", str(body.get("name", ""))).strip()
    if not 2 <= len(name) <= 16:
        raise ValueError("技能名字写 2–16 个字")
    tagline = re.sub(r"\s+", " ", str(body.get("tagline", ""))).strip()[:40]
    sid = "my-" + re.sub(r"[^a-z0-9-]+", "-", wid.lower()).strip("-")
    k = 1
    base = sid
    while (K.BUILTIN / sid).exists() or (K.user_root() / sid).exists():
        k += 1
        sid = f"{base}-{k}"
    with studio.lock:
        try:
            s = K.from_work(root, sid, name, tagline)
        except SystemExit as e:
            raise ValueError(str(e).removeprefix("error: "))
        doc = json.loads((root / "explainer.json").read_text(encoding="utf-8"))
        doc["made_skill"] = sid
        tmp = root / "explainer.json.tmp"
        tmp.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        os.replace(tmp, root / "explainer.json")
    return {"skill": s["id"], "name": s["name"]}


def skill_install(studio: Studio, data_path: Path, force: bool) -> dict:
    """An uploaded package into your skills. A built-in id is kept apart as <id>-mine; yours is replaced only with force."""
    import zipfile
    try:
        with zipfile.ZipFile(data_path) as z:
            top = {i.filename.split("/")[0] for i in z.infolist() if i.filename.strip("/")}
            meta_name = next((i.filename for i in z.infolist() if i.filename.count("/") == 1 and i.filename.endswith("/skill.json")), None)
            meta = json.loads(z.read(meta_name)) if meta_name and len(top) == 1 else {}
    except (zipfile.BadZipFile, ValueError, KeyError):
        raise ValueError("这不是一个技能包（.zip）")
    sid = str(meta.get("id", ""))
    if not K.ID_RE.match(sid):
        raise ValueError("技能包里没有有效的 skill.json")
    as_id = None
    if (K.BUILTIN / sid).exists():
        as_id = f"{sid}-mine"
        k = 1
        while (K.user_root() / as_id).exists() and not force:
            k += 1
            as_id = f"{sid}-mine-{k}"
    elif (K.user_root() / sid).exists() and not force:
        raise FileExistsError(f"你已经有「{meta.get('name', sid)}」这个技能了")
    try:
        s = K.install(data_path, as_id, force, None)
    except SystemExit as e:
        raise ValueError(str(e).removeprefix("error: "))
    return {"skill": s["id"], "name": s["name"], "notes": s["warnings"]}


# ------------------------------------------------------------------ make a skill: from a reference video or a description

VIDEO_EXT = {".mp4", ".mov", ".m4v", ".webm", ".mkv"}
MAX_REFERENCE = 800 << 20          # bytes
MAX_REF_SECONDS = 600


AUDIO_EXT = {".mp3", ".m4a", ".wav", ".aac", ".flac", ".ogg", ".opus"}
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".tif", ".tiff", ".heic", ".heif", ".avif"}
MAX_PICTURE = 40 << 20             # bytes, one of the user's own pictures
MAX_CLIP = 600 << 20               # one of the user's own clips
MAX_MINE = 40                      # pictures and clips in one new work
MAX_RECORDING = 400 << 20


def _audio_seconds(f: Path) -> float | None:
    """How long the file's sound is, or None if it has none."""
    r = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(f)],
                       capture_output=True, text=True)
    if r.returncode != 0:
        return None
    j = json.loads(r.stdout or "{}")
    if not any(x.get("codec_type") == "audio" for x in j.get("streams", [])):
        return None
    try:
        return float((j.get("format") or {}).get("duration") or 0)
    except ValueError:
        return None


def save_recording(studio: Studio, read, n: int, name: str) -> dict:
    """The user's own narration (audio, or a video with sound), kept in _gallery/uploads until create() takes it."""
    ext = Path(name).suffix.lower()
    if ext not in AUDIO_EXT | VIDEO_EXT:
        raise ValueError("录音要是 mp3、m4a、wav、aac、flac、ogg，或者带声音的 mp4、mov 视频")
    if n > MAX_RECORDING:
        raise ValueError(f"文件太大了（最多 {MAX_RECORDING >> 20} MB）")
    dest = _receive(studio, read, n, ext)
    dur = _audio_seconds(dest)
    if dur is None:
        dest.unlink(missing_ok=True)
        raise ValueError("这个文件里没有声音")
    if dur < 3 or dur > MAX_REF_SECONDS:
        dest.unlink(missing_ok=True)
        raise ValueError("录音要在 3 秒到 10 分钟之间")
    meta = {"name": Path(name).name[:80], "duration": round(dur, 2)}
    dest.with_suffix(".json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    return {"upload": dest.name, **meta}


def save_media(studio: Studio, read, n: int, name: str) -> dict:
    """One of the user's own pictures or clips for a new work, kept in _gallery/uploads until create() takes it."""
    ext = Path(name).suffix.lower()
    if ext not in IMAGE_EXT | VIDEO_EXT:
        raise ValueError("图片要是 jpg、png、webp、heic，视频要是 mp4、mov、webm、mkv")
    clip = ext in VIDEO_EXT
    if n > (MAX_CLIP if clip else MAX_PICTURE):
        raise ValueError(f"{Path(name).name} 太大了（视频最多 {MAX_CLIP >> 20} MB，图片最多 {MAX_PICTURE >> 20} MB）")
    dest = _receive(studio, read, n, ext)
    up, token = dest.parent, dest.stem
    if clip:
        try:
            info = K._probe(dest)
        except SystemExit:
            dest.unlink(missing_ok=True)
            raise ValueError(f"读不出 {Path(name).name} 的画面")
        if info["duration"] > MAX_REF_SECONDS:
            dest.unlink(missing_ok=True)
            raise ValueError(f"{Path(name).name} 超过 10 分钟了，剪出要用的那一段再传")
        meta = {"kind": "video", "duration": info["duration"], "w": info["w"], "h": info["h"]}
        ok = grab(dest, min(1.0, info["duration"] / 3), up / f"{token}-thumb.jpg", 320)
    else:
        sz = X.picture_size(dest)
        if not sz:
            dest.unlink(missing_ok=True)
            raise ValueError(f"读不出 {Path(name).name}（先转成 JPG 再传）")
        meta = {"kind": "image", "w": sz[0], "h": sz[1]}
        th = up / f"{token}-thumb.jpg"      # no -ss: a seek on a still picture gives no frame
        ok = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(dest), "-frames:v", "1", "-vf", "scale=320:-2",
                             "-q:v", "3", str(th)], capture_output=True).returncode == 0 and th.exists()
    meta["name"] = Path(name).name[:80]
    (up / f"{token}.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    return {"upload": dest.name, **meta, "thumb": f"/g/uploads/{token}-thumb.jpg" if ok else None}


def _receive(studio: Studio, read, n: int, ext: str) -> Path:
    """The request body into _gallery/uploads/<token><ext> (uploads nobody used within a day are dropped)."""
    if n <= 0:
        raise ValueError("没有收到文件")
    up = studio.g / "uploads"
    up.mkdir(parents=True, exist_ok=True)
    for old in up.iterdir():
        if old.is_file() and time.time() - old.stat().st_mtime > 86400:
            old.unlink(missing_ok=True)
    dest = up / (time.strftime("%Y%m%d-%H%M%S") + "-" + os.urandom(3).hex() + ext)
    left = n
    with open(dest, "wb") as f:
        while left > 0:
            chunk = read(min(left, 1 << 20))
            if not chunk:
                break
            f.write(chunk)
            left -= len(chunk)
    if left:
        dest.unlink(missing_ok=True)
        raise ValueError("文件没传完整")
    return dest


def save_reference(studio: Studio, read, n: int, name: str) -> dict:
    """An uploaded reference video, kept in _gallery/uploads until a session takes it."""
    ext = Path(name).suffix.lower()
    if ext not in VIDEO_EXT:
        raise ValueError("参考视频要是 mp4、mov、webm 或 mkv 文件")
    if n > MAX_REFERENCE:
        raise ValueError(f"视频太大了（最多 {MAX_REFERENCE >> 20} MB）")
    dest = _receive(studio, read, n, ext)
    up, token = dest.parent, dest.stem
    try:
        info = K._probe(dest)
    except SystemExit:
        dest.unlink(missing_ok=True)
        raise ValueError("读不出这个视频的画面")
    if info["duration"] > MAX_REF_SECONDS:
        dest.unlink(missing_ok=True)
        raise ValueError("参考视频最长 10 分钟；剪出想学的那一段再传")
    grab(dest, min(1.5, info["duration"] / 2), up / f"{token}.jpg", 360)
    meta = {"name": Path(name).name[:80], "duration": info["duration"], "w": info["w"], "h": info["h"],
            "ratio": K._nearest_ratio(info["w"], info["h"])}
    (up / f"{token}.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    return {"upload": dest.name, **meta, "still": f"/g/uploads/{token}.jpg" if (up / f"{token}.jpg").exists() else None}


def _register_upload(root: Path, rel: str, name: str) -> None:
    """Show a file in the editor's 素材 (what its upload button would do)."""
    import project as P
    mid = f"upload.{Path(rel).stem}{Path(rel).suffix.replace('.', '-')}"
    entry = P.describe(root, rel, name, variant="upload")
    P.make_preview(root, mid, entry)
    f = root / P.EDITOR_DIR / "uploads.json"
    ups = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    ups[mid] = entry
    f.parent.mkdir(exist_ok=True)
    P.write_json(f, ups)


def make_message(kind: str, root: Path, m: dict) -> str:
    guide = SKILL / "skills" / "MAKING.md"
    who = f"「{m['name']}」" if m.get("name") else ""
    if kind == "video":
        head = (f"把一条参考视频做成一个新技能{who}。\n参考视频：{root / m['reference']}（用户上传的「{m['reference_name']}」，"
                f"{m['duration']:.0f} 秒，{m['w']}×{m['h']}；也在编辑器的素材里）。\n"
                f"用户说它好在哪、想学什么：{m.get('note') or '（没写）'}\n")
        steps = "照它从第 1 步做：拆参考视频（vf skill study），判断它是哪一类、能不能做，"
    else:
        head = (f"按描述做一个新技能{who}。\n用户想要的视频：{m['describe']}\n"
                + (f"补充：{m['note']}\n" if m.get("note") else ""))
        steps = "没有参考视频，从第 3 步开始：选最接近的技能做底，"
    topic = m.get("topic") or ("你来选一个适合这个技能、和参考视频不同的题目" if kind == "video" else "你来选一个适合这个技能的题目")
    return (head + f"试做题目：{topic}\n\n先读 {guide}。{steps}出一张「确认技能方案」卡片后停下，等用户确认。"
            f"确认后写技能（vf skill new），在这个项目（{root}）里试做一条（vf use、写稿、找图、vf make），"
            "加为示例（vf skill add-example），写好 DESCRIPTION.md，最后用几句话告诉用户结果。"
            "只学形式（画面、节奏、结构、音色的感觉），更要学它为什么爆（故事引擎：问题、对手、升级、反转、结局），"
            "不搬原片的剧情、文字、图片、品牌和人。")


def make_session(studio: Studio, editor: Editor, body: dict, agent_cmd: list | None) -> dict:
    """做技能: a project with the reference (or the description), the editor open, the agent started on MAKING.md."""
    kind = body.get("from")
    if kind not in ("video", "describe"):
        raise ValueError("从参考视频还是从描述开始？")
    clean = lambda k, n: re.sub(r"\s+", " ", str(body.get(k) or "")).strip()[:n]   # noqa: E731
    m = {"from": kind, "name": clean("name", 16), "note": clean("note", 600), "topic": clean("topic", 200),
         "at": time.strftime("%Y-%m-%d %H:%M")}
    up = None
    if kind == "video":
        tok = str(body.get("upload") or "")
        up = studio.g / "uploads" / tok
        if not re.fullmatch(r"[\w.-]+", tok) or not up.is_file() or up.suffix.lower() not in VIDEO_EXT:
            raise ValueError("先上传参考视频")
        meta = json.loads((up.with_suffix(".json")).read_text(encoding="utf-8"))
        m.update(reference_name=meta["name"], duration=meta["duration"], w=meta["w"], h=meta["h"])
        title = f"做技能：{m['name'] or Path(meta['name']).stem}"[:24]
        ratio = meta["ratio"]
    else:
        m["describe"] = str(body.get("describe") or "").strip()[:2000]
        if len(m["describe"]) < 6:
            raise ValueError("写几句你想要的视频是什么样的")
        title = f"做技能：{m['name'] or m['describe']}"[:24]
        ratio = "9:16"
    root = new_work_dir(studio)
    cmd = [sys.executable, str(EXPLAINER), "new", str(root), "--title", title, "--ratio", ratio]
    if m["topic"]:
        cmd += ["--topic", m["topic"]]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        shutil.rmtree(root, ignore_errors=True)
        raise RuntimeError((r.stderr or r.stdout).strip()[-400:])
    if up is not None:
        (root / "reference").mkdir()
        dest = root / "reference" / f"reference{up.suffix.lower()}"
        shutil.move(str(up), dest)
        for extra in (up.with_suffix(".json"), up.with_suffix(".jpg")):
            extra.unlink(missing_ok=True)
        m["reference"] = str(dest.relative_to(root))
        try:
            _register_upload(root, m["reference"], m["reference_name"])
        except Exception:  # noqa: BLE001 — the agent has the file either way
            traceback.print_exc()
    f = root / "explainer.json"
    doc = json.loads(f.read_text(encoding="utf-8"))
    doc["making"] = {k: v for k, v in m.items() if v not in (None, "")}
    tmp = f.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, f)
    write_agent_cfg(root, agent_cmd)
    editor.open(root)
    sent = True
    shown = (f"把「{m['reference_name']}」做成技能" + (f"：{m['note']}" if m["note"] else "") if kind == "video"
             else f"做一个技能：{m['describe'][:80]}")
    try:
        editor.chat(make_message(kind, root, m), "从做技能页新建", display=shown)
    except (urllib.error.URLError, OSError):
        sent = False
    return {"work": root.name, "editor": editor.status(), "sent": sent}


# ------------------------------------------------------------------ http

def make_handler(studio: Studio, editor: Editor, agent_cmd: list | None):
    class H(BaseHTTPRequestHandler):
        server_version = "ViralFactoryGallery/1"

        def log_message(self, fmt, *args):
            pass

        def send_json(self, obj, code=200):
            data = json.dumps(obj, ensure_ascii=False).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def fail(self, code, msg):
            return self.send_json({"error": msg}, code)

        def send_file(self, path: Path, cache=True, download: str | None = None):
            if not path.is_file():
                return self.fail(404, "not found")
            size = path.stat().st_size
            ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
            if ctype.startswith("text/") or ctype in ("application/javascript",):
                ctype += "; charset=utf-8"
            start, end, partial = 0, size - 1, False
            m = re.match(r"bytes=(\d*)-(\d*)$", (self.headers.get("Range") or "").strip())
            if m and (m.group(1) or m.group(2)):
                if m.group(1):
                    start = int(m.group(1))
                    end = int(m.group(2)) if m.group(2) else size - 1
                else:
                    start = max(0, size - int(m.group(2)))
                end = min(end, size - 1)
                if start > end:
                    self.send_response(HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE)
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.end_headers()
                    return
                partial = True
            self.send_response(206 if partial else 200)
            self.send_header("Content-Type", ctype)
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(end - start + 1))
            if partial:
                self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            self.send_header("Cache-Control", "max-age=600" if cache else "no-store")
            if download:
                stem = re.sub(r"[^A-Za-z0-9.-]+", "_", Path(download).stem.encode("ascii", "ignore").decode()).strip("_.")
                ascii_name = (stem or "video") + Path(download).suffix
                self.send_header("Content-Disposition", f"attachment; filename=\"{ascii_name}\"; "
                                 f"filename*=UTF-8''{urllib.parse.quote(download)}")
            self.end_headers()
            if self.command == "HEAD":
                return
            with open(path, "rb") as f:
                f.seek(start)
                left = end - start + 1
                try:
                    while left > 0:
                        chunk = f.read(min(left, 1 << 18))
                        if not chunk:
                            break
                        self.wfile.write(chunk)
                        left -= len(chunk)
                except (BrokenPipeError, ConnectionResetError):
                    pass

        def body_json(self) -> dict:
            n = int(self.headers.get("Content-Length") or 0)
            if n > 1 << 20:
                raise ValueError("request too large")
            return json.loads(self.rfile.read(n) or b"{}")

        def do_HEAD(self):
            self.do_GET()

        def do_GET(self):
            try:
                path = urllib.parse.unquote(urllib.parse.urlparse(self.path).path)
                if path in ("/", "/index.html"):
                    return self.send_file(STATIC / "index.html", cache=False)
                if path.startswith("/static/"):
                    f = (STATIC / path[len("/static/"):]).resolve()
                    if STATIC.resolve() not in f.parents:
                        return self.fail(404, "not found")
                    return self.send_file(f, cache=False)
                if path.startswith("/fonts/"):
                    fd = (SKILL / "types" / "explainer" / "fonts").resolve()
                    f = (fd / path[len("/fonts/"):]).resolve()
                    if f.parent != fd:
                        return self.fail(404, "not found")
                    return self.send_file(f)
                if path == "/api/catalog":
                    return self.send_json(studio.catalog(editor))
                m = re.fullmatch(r"/api/skill/([a-z0-9][a-z0-9-]{1,40})\.zip", path)
                if m:
                    try:
                        z = studio.pack(m.group(1))
                    except SystemExit as e:
                        return self.fail(404, str(e).removeprefix("error: "))
                    return self.send_file(z, cache=False, download=z.name)
                m = re.fullmatch(r"/s/([a-z0-9][a-z0-9-]{1,40})/(.+)", path)
                if m:        # a skill's own pictures (a shared skill without films shows its posters)
                    t = next((x for x in studio.skills() if x["id"] == m.group(1)), None)
                    if not t:
                        return self.fail(404, "not found")
                    d = Path(t["dir"]).resolve()
                    f = (d / m.group(2)).resolve()
                    if d not in f.parents or f.suffix.lower() not in (".jpg", ".jpeg", ".png", ".webp", ".mp4"):
                        return self.fail(404, "not found")
                    return self.send_file(f)
                if path.startswith("/g/"):
                    f = (studio.g / path[len("/g/"):]).resolve()
                    if studio.g.resolve() not in f.parents:
                        return self.fail(404, "not found")
                    return self.send_file(f, cache=False)
                if path.startswith("/v/"):
                    eid, _, what = path[len("/v/"):].strip("/").partition("/")
                    ex = studio.resolve_example(eid)
                    if not ex:
                        return self.fail(404, "no such example")
                    if what == "before":
                        return self.send_file(ex["before"]) if ex.get("before") else self.fail(404, "no original")
                    return self.send_file(ex["video"])
                if path.startswith("/w/"):
                    parts = path[len("/w/"):].split("/")
                    if len(parts) == 2 and parts[1] == "final.mp4" and re.fullmatch(r"[\w-]+", parts[0]):
                        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
                        dl = None
                        if q.get("download"):
                            try:
                                title = json.loads((studio.works / parts[0] / "explainer.json").read_text(encoding="utf-8")).get("title")
                            except (OSError, ValueError):
                                title = None
                            dl = re.sub(r'[\\/:*?"<>|\s]+', "_", title or parts[0]).strip("_")[:40] + ".mp4"
                        return self.send_file(studio.works / parts[0] / "final.mp4", cache=False, download=dl)
                    return self.fail(404, "not found")
                return self.fail(404, "not found")
            except Exception as e:  # noqa: BLE001 — keep serving; say what broke
                traceback.print_exc()
                return self.fail(500, f"{type(e).__name__}: {e}")

        def do_POST(self):
            path = urllib.parse.urlparse(self.path).path
            if path == "/api/skill/install":
                return self.post_install()
            if path in ("/api/make/upload", "/api/create/upload", "/api/create/media"):
                q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
                save = {"/api/make/upload": save_reference, "/api/create/upload": save_recording,
                        "/api/create/media": save_media}[path]
                try:
                    return self.send_json(save(studio, self.rfile.read, int(self.headers.get("Content-Length") or 0),
                                               (q.get("name") or ["video.mp4"])[0]))
                except ValueError as e:
                    self.close_connection = True       # the rest of the body was not read
                    return self.fail(400, str(e))
                except Exception as e:  # noqa: BLE001
                    traceback.print_exc()
                    self.close_connection = True
                    return self.fail(500, f"{type(e).__name__}: {e}")
            try:
                body = self.body_json()
            except ValueError as e:
                return self.fail(400, str(e))
            try:
                if path == "/api/create":
                    return self.send_json(create(studio, editor, body, agent_cmd))
                if path == "/api/open":
                    kind, ident = body.get("kind"), str(body.get("id", ""))
                    if kind == "work" and re.fullmatch(r"[\w-]+", ident) and (studio.works / ident / "project.json").exists():
                        root = studio.works / ident
                    elif kind == "example" and (ex := studio.resolve_example(ident)) and (ex["dir"] / "project.json").exists():
                        root = ex["dir"]
                    else:
                        return self.fail(404, "找不到这个作品")
                    editor.open(root)
                    return self.send_json({"editor": editor.status()})
                if path == "/api/skill/from-work":
                    return self.send_json(skill_from_work(studio, body))
                if path == "/api/make":
                    return self.send_json(make_session(studio, editor, body, agent_cmd))
                return self.fail(404, "not found")
            except ValueError as e:
                return self.fail(400, str(e))
            except RuntimeError as e:
                return self.fail(409, str(e))
            except Exception as e:  # noqa: BLE001
                traceback.print_exc()
                return self.fail(500, f"{type(e).__name__}: {e}")

        def post_install(self):
            """The body is the package itself (a .zip), streamed to a temporary file, then checked and installed."""
            import tempfile
            n = int(self.headers.get("Content-Length") or 0)
            if n <= 0:
                return self.fail(400, "没有收到文件")
            if n > K.MAX_PACKAGE:
                return self.fail(413, f"技能包太大了（最多 {K.MAX_PACKAGE >> 20} MB）")
            force = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query).get("force") == ["1"]
            studio.g.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=studio.g, prefix="upload-", suffix=".zip", delete=False) as f:
                tmp = Path(f.name)
                left = n
                while left > 0:
                    chunk = self.rfile.read(min(left, 1 << 20))
                    if not chunk:
                        break
                    f.write(chunk)
                    left -= len(chunk)
            try:
                if left:
                    return self.fail(400, "文件没传完整")
                return self.send_json(skill_install(studio, tmp, force))
            except FileExistsError as e:
                return self.send_json({"error": str(e), "exists": True}, 409)
            except ValueError as e:
                return self.fail(400, str(e))
            except Exception as e:  # noqa: BLE001
                traceback.print_exc()
                return self.fail(500, f"{type(e).__name__}: {e}")
            finally:
                tmp.unlink(missing_ok=True)

    return H


# ------------------------------------------------------------------ prepare

def prepare(studio: Studio, voices: bool) -> None:
    meta = studio._meta()
    for ex in studio.examples():
        m = studio.ensure(ex, meta)
        where = " (plays online)" if ex.get("remote") else ""
        print(f"{ex['id']}: " + (f"{m['duration']} s, {m['w']}x{m['h']}{where}" if m else f"no film yet ({ex['video']})"))
    studio._save_meta(meta)
    # the previews a skill package ships (so the first download does not wait, and the page shows its real size)
    listed = {e["studio"] for t in studio.skills() for e in t.get("examples") or [] if e.get("studio")}
    for sid in sorted(listed):
        f = K.studio_film(studio.root / sid)
        if f:
            pv = K.preview_film(f, studio.g / "previews" / f"{sid}.mp4")
            print(f"preview {sid}: {pv.stat().st_size / 1e6:.1f} MB" + (" (the film itself)" if pv == f else ""))
    if voices:
        make_voice_samples(studio)
    have = sum(1 for v in studio.voices() if v["sample"])
    print(f"voice samples: {have}/{len(V.SPEAKERS)}" + ("" if voices or have == len(V.SPEAKERS) else "  (--voices makes the rest)"))


def make_voice_samples(studio: Studio) -> None:
    """One short sentence per preset voice, made with the project's own voice tool."""
    vd = studio.g / "voices"
    vd.mkdir(parents=True, exist_ok=True)
    for n, desc, lang in V.SPEAKERS:
        out = vd / f"{n}.wav"
        if out.exists():
            continue
        tmp = studio.g / "_voice-tmp" / n
        if tmp.exists():
            shutil.rmtree(tmp)
        (tmp / "voice").mkdir(parents=True)
        language = "Chinese" if lang.startswith("Chinese") else lang
        text = VOICE_LINE.format(name=n.replace("_", " ")) if language == "Chinese" else {
            "English": "Hi, give me a topic and I will explain it in one minute.",
            "Japanese": "こんにちは。テーマをくれたら、一分で分かりやすく説明します。",
            "Korean": "안녕하세요. 주제를 주시면 1분 안에 쉽게 설명해 드릴게요."}[language]
        (tmp / "voice" / "voice.json").write_text(json.dumps(
            {"voice": {"mode": "preset", "speaker": n, "language": language}, "gap": 0.2,
             "lines": [{"id": "l01", "text": text}]}, ensure_ascii=False), encoding="utf-8")
        r = subprocess.run([sys.executable, str(HERE / "voice.py"), "make", str(tmp)], capture_output=True, text=True)
        wav = tmp / "voice" / "narration.wav"
        if r.returncode == 0 and wav.exists():
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(wav), "-af", "loudnorm=I=-16:TP=-1.5", str(out)], check=False)
            print(f"voice {n}: {out}")
        else:
            print(f"voice {n}: failed: {(r.stderr or r.stdout).strip()[-300:]}")
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("prepare")
    a.add_argument("studio_dir")
    a.add_argument("--voices", action="store_true", help="make the missing voice samples (local TTS; needs VF_TTS_PYTHON)")
    b = sub.add_parser("serve")
    b.add_argument("studio_dir")
    b.add_argument("--port", type=int, default=8780)
    b.add_argument("--editor-port", type=int, default=8770)
    b.add_argument("--host", default="127.0.0.1")
    b.add_argument("--agent-command", help="JSON list: the agent command for new works (testing); default Codex")
    args = p.parse_args()
    studio = Studio(Path(args.studio_dir).resolve())
    if args.cmd == "prepare":
        return prepare(studio, args.voices)
    editor = Editor(args.editor_port, args.host, studio.g / "editor.log")
    agent_cmd = json.loads(args.agent_command) if args.agent_command else None
    srv = ThreadingHTTPServer((args.host, args.port), make_handler(studio, editor, agent_cmd))
    if not os.environ.get("VF_TTS_PYTHON") and not V.default_tts_python().is_file() and not agent_cmd:
        print("note: no voice environment (run `vf.py setup --install --tts`, or set VF_TTS_PYTHON); new works cannot be voiced", flush=True)
    print(f"gallery: http://{'localhost' if args.host == '127.0.0.1' else args.host}:{args.port}  "
          f"(editor opens on port {args.editor_port}; forward both)", flush=True)
    def stop(*_):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, stop)   # the editor it started goes too
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        editor.close()


if __name__ == "__main__":
    main()
