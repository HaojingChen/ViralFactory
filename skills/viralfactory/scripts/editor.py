#!/usr/bin/env python3
"""Open a project in the ViralFactory editor (a web page served from this machine).

  editor.py PROJECT_DIR [--port 8770] [--host 127.0.0.1]

PROJECT_DIR must hold project.json (make it with `project.py init`). Open the
printed address in a browser; on a remote machine, forward the port first (VS
Code: Ports panel → Forward a Port). The page previews the whole film, lets you
change each segment (version, trims, order), add text, set volumes, and export
an MP4 that the browser then downloads.

The chat panel talks to a coding agent (Codex CLI by default) running in
PROJECT_DIR: one thread per project, resumed for every message. Its command
comes from PROJECT_DIR/.editor/agent.json when present ("env" adds environment variables for it,
e.g. VF_TTS_PYTHON for the explainer's voice):
  {"command": ["codex", "exec", ...flags...], "resume": ["codex", "exec", "resume", ...flags...]}
(the thread id and the message are appended). Without that file the editor runs Codex with
its own defaults; set VF_CODEX_MODEL to choose the model (`codex exec -m`).

The server watches final-shots/ and gen/ (every few seconds) and runs `project.py sync`
when something there changes, and again after each agent turn: a shot still being made
shows its original cut marked 生成中, and switches to its result as soon as it arrives.
Every write of project.json takes the project lock; a save from the page that was made
before a background sync is merged with it instead of refused.

Python standard library and ffmpeg only. The server listens on 127.0.0.1 by
default and serves nothing outside PROJECT_DIR and the editor's own files.
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
import traceback
import urllib.parse
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import card as CARD  # noqa: E402
import _compat as C  # noqa: E402
import project as P  # noqa: E402

SKILL = Path(__file__).resolve().parent.parent
STATIC = SKILL / "editor"
CODEX_FLAGS = ["-c", 'sandbox_mode="workspace-write"', "-c", "sandbox_workspace_write.network_access=true",
               "--skip-git-repo-check", "--json"]
CHAT_KEEP_OUTPUT = 4000

PREAMBLE = """You are the agent behind the ViralFactory editor for the project in {root}.
The person talks to you from the editor's chat panel; they watch the film and edit the timeline there.

- Method and scripts: {skill}/SKILL.md (read it first). The project's own notes, if present:
  report.md, progress.md, brief.md, notes/ in {root}.
- {root}/project.json is the editable timeline (schema viralfactory/project/v1): segments of the main
  track with their versions, redo marks ("redo": {{"note": ...}}), text and audio tracks. Read it for the
  current state. Do not edit it yourself: the person may be editing at the same time.
- The project's type: explainer.json in {root} means an explainer (a voice-over with code-drawn
  shots): read {skill}/types/explainer/README.md (and the skill's SKILL.md when explainer.json
  names one in "template": `python3 {skill}/scripts/vf.py skill show ID` finds it), change explainer.json and run
  `python3 {skill}/scripts/explainer.py build {root}`; only what changed is made again and the
  editor reloads by itself. Otherwise it is a recast ({skill}/types/recast/README.md), and what follows applies.
- New clips show up in the editor by themselves: it watches final-shots/ and gen/ and adds a new
  final shot or attempt as a version within seconds; a shot still being made switches to its result,
  and a shot marked for redo switches to the first clip made after the mark. Write a finished shot to
  final-shots/<shot>.mp4 in one step (render to a temporary name, then move it into place).
- Before anything that costs money or GPU time, say what you will run and what it costs, and wait for a yes.
- When the person has to decide something with several parts (the confirmation before generating:
  who becomes whom, which shots, options, cost; or a choice between takes), make a card instead of
  asking in text: write the card JSON (format: {skill}/references/cards.md) and run
  `python3 {skill}/scripts/card.py new {root} card.json`, then end your turn. Their decision comes back
  as a message starting with [卡片 …]; the full decision is in .editor/cards/<id>.json. If they answer
  in words instead, record it with `card.py decide` before acting on it.
- When you need one answer before you can go on (no topic, which direction, which ratio or voice), ask
  it with answers to click, not a paragraph: `python3 {skill}/scripts/card.py ask {root} --question "…"
  --option "…" --option "…"` (2 to 6 answers, your pick first; they can also write their own), then end
  your turn. Their answer comes back as their next message. One question at a time.
- Answer in the person's language, briefly. Each message starts with the editor's state in brackets:
  where the playhead is, the shot under it (its id and line) and the shot they selected, so "这里" or
  "12 秒那张图" means that shot.
"""
WATCH_EVERY = 4.0
LIVE_BUSY = "片子正在制作，时间轴会一镜一镜自己更新；做完以后才能修改和导出"
LIVE_STOPPED = "片子还没做完（制作中途停下了）；让 agent 接着做完，才能修改和导出"


def live_busy(doc: dict) -> str | None:
    """Why the page may not change or export the project: it is the film while it is made (explainer.py Live)."""
    lv = doc.get("live")
    return (LIVE_STOPPED if lv.get("stopped") else LIVE_BUSY) if isinstance(lv, dict) else None
UPLOAD_MAX = 4 * 1024 ** 3


def live_start(root: Path) -> None:
    """On the user's yes to the creation plan: the plan's stills on the timeline at once (explainer.live_start),
    so there is the whole film to watch before the agent has even started making it."""
    try:
        import explainer as X      # only explainer projects have a creation plan
        if X.live_start(root):
            print("live: the plan's stills are on the timeline", flush=True)
    except (SystemExit, Exception) as e:    # noqa: BLE001  a courtesy; the making shows it anyway
        print(f"live: not shown: {e}", file=sys.stderr, flush=True)


class State:
    def __init__(self, root: Path):
        self.root = root
        self.lock = threading.Lock()
        self.preview_lock = threading.Lock()
        self.export = {"state": "idle"}
        self.uploads_file = root / P.EDITOR_DIR / "uploads.json"

    # project file ---------------------------------------------------------
    def load(self) -> dict:
        return json.loads((self.root / "project.json").read_text(encoding="utf-8"))

    def save(self, doc: dict, base: int) -> tuple[dict, bool]:
        """Write the page's document as the next revision. Returns (saved, fresh): fresh is True
        when the saved document differs from what the page sent (merged with a background sync,
        or reconciled), so the page should take it."""
        with self.lock, P.project_lock(self.root):
            cur = P.read_project(self.root)
            if live_busy(cur):
                raise Conflict(cur.get("revision", 0), live_busy(cur))
            merged = int(cur.get("revision", 0)) != int(base)
            if merged and not P.only_synced_since(self.root, int(base), cur):
                raise Conflict(cur.get("revision", 0))
            # Media entries are written by the server (init, sync, uploads); its copy wins.
            media = dict(self.uploads())
            media.update(doc.get("media", {}))
            media.update(cur.get("media", {}))
            doc["media"] = media
            changed = P.reconcile(self.root, doc)
            P.commit_project(self.root, doc, "editor")
            return doc, merged or bool(changed)

    # media ----------------------------------------------------------------
    def uploads(self) -> dict:
        try:
            return json.loads(self.uploads_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def media(self, mid: str) -> dict | None:
        m = self.load().get("media", {}).get(mid)
        return m or self.uploads().get(mid)

    def ensure_preview(self, mid: str, m: dict, f: Path) -> None:
        """Build a missing preview on first request: a project copied without its hidden
        .editor folder still opens, the pictures just arrive a moment later."""
        if f.exists():
            return
        with self.preview_lock:              # one ffmpeg at a time; the rest find the file made
            if not f.exists():
                try:
                    P.make_preview(self.root, mid, m)
                except (SystemExit, OSError, ValueError) as e:
                    print(f"preview for {mid} failed: {e}", file=sys.stderr, flush=True)

    def add_upload(self, name: str, body_reader, length: int) -> tuple[str, dict]:
        stem = re.sub(r"[^\w.\-]+", "_", Path(name).stem, flags=re.UNICODE)[:60] or "file"
        ext = Path(name).suffix.lower()
        P.media_kind(Path("x" + ext))  # raises on an unsupported type
        up = self.root / "uploads"
        up.mkdir(exist_ok=True)
        dest = up / f"{stem}{ext}"
        n = 1
        while dest.exists():
            n += 1
            dest = up / f"{stem}-{n}{ext}"
        with open(dest, "wb") as f:
            left = length
            while left > 0:
                chunk = body_reader(min(left, 1 << 20))
                if not chunk:
                    break
                f.write(chunk)
                left -= len(chunk)
        if left:
            dest.unlink(missing_ok=True)
            raise ValueError("upload was cut off")
        rel = str(dest.relative_to(self.root))
        mid = f"upload.{dest.stem}{ext.replace('.', '-')}"
        try:
            entry = P.describe(self.root, rel, dest.name, variant="upload")
            P.make_preview(self.root, mid, entry)
        except (SystemExit, ValueError) as e:
            dest.unlink(missing_ok=True)
            raise ValueError(f"cannot read {name}: {e}")
        with self.lock:
            ups = self.uploads()
            ups[mid] = entry
            self.uploads_file.parent.mkdir(exist_ok=True)
            P.write_json(self.uploads_file, ups)
        return mid, entry

    # export ---------------------------------------------------------------
    def start_export(self) -> dict:
        with self.lock:
            if self.export.get("state") == "running":
                return self.export
            name = f"export-{time.strftime('%Y%m%d-%H%M%S')}.mp4"
            self.export = {"state": "running", "progress": 0.0, "file": name, "started": time.time()}
        doc = self.load()

        def work():
            try:
                P.export(self.root, self.root / "exports" / name,
                         progress=lambda f: self.export.update(progress=round(f, 3)), doc=doc)
                self.export.update(state="done", progress=1.0, seconds=round(time.time() - self.export["started"], 1))
            except Exception as e:  # report any failure to the page
                traceback.print_exc()
                self.export.update(state="error", error=str(e)[-800:])

        threading.Thread(target=work, daemon=True).start()
        return self.export


    # sync -----------------------------------------------------------------
    def sync(self) -> list[str]:
        return P.sync_file(self.root)      # takes the project lock itself

    def watch(self):
        """Run sync whenever final-shots/ or gen/ change; wait until files stop changing first."""
        last = None
        while True:
            try:
                sig, newest = [], 0.0
                for pat in ("final-shots/*.mp4", "gen/*/*/output.mp4", "gen/*/*/request.json"):
                    for f in sorted(self.root.glob(pat)):
                        try:
                            st = f.stat()
                        except OSError:
                            continue
                        sig.append((str(f), st.st_size, st.st_mtime_ns))
                        newest = max(newest, st.st_mtime)
                if sig != last and time.time() - newest > 3:
                    changes = self.sync()
                    if changes:
                        print("sync: " + "; ".join(changes), flush=True)
                    last = sig
            except Exception:  # keep watching
                traceback.print_exc()
            time.sleep(WATCH_EVERY)


class Agent:
    """One chat thread with a coding agent, one turn at a time, kept in .editor/chat.json."""

    def __init__(self, state: State):
        self.state = state
        self.root = state.root
        self.file = self.root / P.EDITOR_DIR / "chat.json"
        self.lock = threading.Lock()
        self.proc: subprocess.Popen | None = None
        try:
            self.data = json.loads(self.file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.data = {}
        if not isinstance(self.data, dict):
            self.data = {}
        self.data.setdefault("thread", None)
        if not isinstance(self.data.get("messages"), list):
            self.data["messages"] = []
        for m in self.data["messages"]:          # a server restart ends any turn that was running
            if m.get("status") == "running":
                m["status"] = "stopped"
        self.seq = len(self.data["messages"])

    def config(self) -> dict:
        f = self.root / P.EDITOR_DIR / "agent.json"
        # VF_CODEX_MODEL picks the Codex model when the one in ~/.codex/config.toml is not available
        # to this account ("model is not supported when using Codex with a ChatGPT account").
        flags = [*(["-m", os.environ["VF_CODEX_MODEL"]] if os.environ.get("VF_CODEX_MODEL") else []), *CODEX_FLAGS]
        cfg = {"command": ["codex", "exec", *flags], "resume": ["codex", "exec", "resume", *flags]}
        if f.exists():
            cfg.update(json.loads(f.read_text(encoding="utf-8")))
        return cfg

    def save(self):
        self.file.parent.mkdir(exist_ok=True)
        P.write_json(self.file, self.data)

    def busy(self) -> bool:
        return self.proc is not None and self.proc.poll() is None

    def snapshot(self) -> dict:
        with self.lock:
            return {"thread": self.data["thread"], "running": self.busy(),
                    "messages": self.data["messages"], "revision": self.state.load().get("revision"),
                    "cards": {c["id"]: c for c in CARD.all_cards(self.root)}}

    def attach_cards(self, reply: dict) -> None:
        """Show the cards made during this turn after what the agent has said so far."""
        shown = {it.get("card") for m in self.data["messages"] for it in m.get("items", []) if it.get("type") == "card"}
        for c in CARD.all_cards(self.root):
            if c["id"] not in shown and c.get("created", 0) >= reply["at"] - 1:
                reply["items"].append({"id": f"card-{c['id']}", "type": "card", "card": c["id"]})

    def send(self, text: str, context: str, display: str | None = None) -> dict:
        """Start a turn with text; display, when given, is what the chat shows instead (the full
        text still goes to the agent and is kept as "sent")."""
        with self.lock:
            if self.proc is not None and self.proc.poll() is None:
                raise RuntimeError("the agent is still working on the previous message")
            cfg = self.config()
            msg = f"[{context}]\n{text}" if context else text
            if self.data["thread"]:
                cmd = [*cfg["resume"], self.data["thread"], msg]
            else:
                cmd = [*cfg["command"], "-C", str(self.root),
                       PREAMBLE.format(root=self.root, skill=SKILL) + "\n---\n" + msg]
            self.data["messages"].append({"role": "user", "text": display or text, "context": context, "at": time.time(),
                                          **({"sent": text, "card": display and True} if display else {})})
            reply = {"role": "agent", "items": [], "status": "running", "at": time.time()}
            self.data["messages"].append(reply)
            self.save()
            log = open(self.root / P.EDITOR_DIR / "chat-agent.log", "a", encoding="utf-8")
            env = {**os.environ, **{k: str(v) for k, v in (cfg.get("env") or {}).items()}}
            cmd = [shutil.which(cmd[0]) or cmd[0], *cmd[1:]]   # Windows: codex / claude are .cmd shims
            self.proc = subprocess.Popen(cmd, cwd=self.root, stdout=subprocess.PIPE, stderr=log, stdin=subprocess.DEVNULL,
                                         text=True, encoding="utf-8", errors="replace", bufsize=1, env=env, **C.group_kwargs())
            threading.Thread(target=self.pump, args=(self.proc, reply, log), daemon=True).start()
            return reply

    def pump(self, proc, reply, log):
        items = {}
        for line in proc.stdout:
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            with self.lock:
                t = ev.get("type")
                if t == "thread.started":
                    self.data["thread"] = ev.get("thread_id")
                elif t in ("item.started", "item.updated", "item.completed"):
                    it = ev.get("item") or {}
                    if it.get("type") == "reasoning":
                        continue
                    if isinstance(it.get("aggregated_output"), str) and len(it["aggregated_output"]) > CHAT_KEEP_OUTPUT:
                        it["aggregated_output"] = "…" + it["aggregated_output"][-CHAT_KEEP_OUTPUT:]
                    if it.get("id") in items:
                        items[it["id"]].clear()
                        items[it["id"]].update(it)
                    else:
                        items[it.get("id")] = it
                        reply["items"].append(it)
                elif t == "turn.completed":
                    reply["usage"] = ev.get("usage")
                elif t in ("turn.failed", "error"):
                    reply["error"] = (ev.get("error") or {}).get("message") or ev.get("message")
                self.attach_cards(reply)
                self.save()
        code = proc.wait()
        log.close()
        try:
            changes = self.state.sync()
        except Exception as e:  # report, keep the chat usable
            changes = [f"sync failed: {e}"]
        with self.lock:
            self.attach_cards(reply)
            if reply["status"] == "running":
                reply["status"] = "done" if code == 0 and not reply.get("error") else "failed"
            if code and not reply.get("error") and reply["status"] == "failed":
                reply["error"] = f"agent exited with code {code} (see .editor/chat-agent.log)"
            reply["synced"] = changes
            reply["finished"] = time.time()
            self.save()

    def stop(self):
        with self.lock:
            p = self.proc
            if p is None or p.poll() is not None:
                return
            for m in reversed(self.data["messages"]):
                if m.get("role") == "agent":
                    m["status"] = "stopped"
                    break
        C.kill_group(p)


class Conflict(Exception):
    def __init__(self, revision, message: str | None = None):
        self.revision = revision
        self.message = message


def make_handler(state: State, agent: Agent):
    class H(BaseHTTPRequestHandler):
        server_version = "ViralFactoryEditor/1"

        def log_message(self, fmt, *args):  # quieter log: only errors
            if args and str(args[1])[:1] in "45":
                sys.stderr.write("%s %s\n" % (self.address_string(), fmt % args))

        # helpers ------------------------------------------------------------
        def send_json(self, obj, code=200):
            body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def fail(self, code, msg):
            self.send_json({"error": msg}, code)

        def send_file(self, path: Path, download: str | None = None, cache=True):
            if not path.is_file():
                return self.fail(404, "not found")
            size = path.stat().st_size
            ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
            start, end = 0, size - 1
            rng = self.headers.get("Range")
            partial = False
            if rng:
                m = re.match(r"bytes=(\d*)-(\d*)$", rng.strip())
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
            if download:
                q = urllib.parse.quote(download)
                self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{q}")
            self.send_header("Cache-Control", "max-age=3600" if cache else "no-store")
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

        def body_json(self):
            n = int(self.headers.get("Content-Length") or 0)
            return json.loads(self.rfile.read(n).decode("utf-8")) if n else {}

        # routes ---------------------------------------------------------------
        def do_HEAD(self):
            self.do_GET()

        def do_GET(self):
            url = urllib.parse.urlparse(self.path)
            path = urllib.parse.unquote(url.path)
            q = urllib.parse.parse_qs(url.query)
            try:
                if path == "/favicon.ico":
                    self.send_response(204)
                    self.end_headers()
                    return
                if path in ("/", "/index.html"):
                    return self.send_file(STATIC / "index.html", cache=False)
                if path.startswith("/static/"):
                    f = (STATIC / path[len("/static/"):]).resolve()
                    if STATIC.resolve() not in f.parents:
                        return self.fail(404, "not found")
                    return self.send_file(f, cache=False)
                if path == "/api/project":
                    return self.send_json(state.load())
                if path == "/api/uploads":
                    return self.send_json(state.uploads())
                if path == "/api/export":
                    return self.send_json(state.export)
                if path == "/api/chat":
                    return self.send_json(agent.snapshot())
                if path.startswith("/media/"):
                    mid = path[len("/media/"):]
                    m = state.media(mid)
                    if not m:
                        return self.fail(404, "unknown media")
                    want = (q.get("q") or ["proxy"])[0]
                    ed = state.root / P.EDITOR_DIR
                    if want == "proxy" and m["kind"] == "video":
                        f = ed / "proxy" / f"{P.safe_name(mid)}.mp4"
                    elif want == "proxy" and m["kind"] == "audio":
                        f = ed / "proxy" / f"{P.safe_name(mid)}.m4a"
                    else:
                        f = (state.root / m["path"]).resolve()
                    if want == "proxy":
                        state.ensure_preview(mid, m, f)
                    return self.send_file(f)
                if path.startswith("/thumb/"):
                    mid = path[len("/thumb/"):]
                    kind = (q.get("k") or [""])[0]
                    name = {"strip": "-strip.jpg", "wave": "-wave.png"}.get(kind, ".jpg")
                    f = state.root / P.EDITOR_DIR / "thumbs" / f"{P.safe_name(mid)}{name}"
                    m = state.media(mid)
                    if m:
                        state.ensure_preview(mid, m, f)
                    return self.send_file(f)
                if path.startswith("/file/"):
                    # Pictures inside the project (cards, review pages, uploads), nothing else.
                    f = (state.root / path[len("/file/"):]).resolve()
                    if state.root.resolve() not in f.parents or f.suffix.lower() not in CARD.IMAGE_EXT:
                        return self.fail(404, "not found")
                    return self.send_file(f)
                if path.startswith("/exports/"):
                    name = Path(path).name
                    f = state.root / "exports" / name
                    doc = state.load()
                    nice = re.sub(r"[\\/:*?\"<>|]+", "_", doc.get("name") or "video")
                    return self.send_file(f, download=f"{nice}.mp4", cache=False)
                return self.fail(404, "not found")
            except (BrokenPipeError, ConnectionResetError):
                pass

        def do_PUT(self):
            if urllib.parse.urlparse(self.path).path != "/api/project":
                return self.fail(404, "not found")
            try:
                payload = self.body_json()
                doc, base = payload["project"], payload["baseRevision"]
                if doc.get("schema") != P.SCHEMA:
                    return self.fail(400, f"not a {P.SCHEMA} document")
                saved, fresh = state.save(doc, base)
                self.send_json({"revision": saved["revision"], "problems": P.check(saved),
                                **({"project": saved} if fresh else {})})
            except Conflict as c:
                self.fail(409, c.message or f"the project changed elsewhere (now revision {c.revision}); reload the page")
            except (KeyError, ValueError, TypeError) as e:
                self.fail(400, f"bad request: {e}")

        def do_POST(self):
            url = urllib.parse.urlparse(self.path)
            q = urllib.parse.parse_qs(url.query)
            if url.path == "/api/export":
                if busy := live_busy(state.load()):
                    return self.fail(409, busy)
                problems = P.check(P.relayout(state.load()))
                if problems:
                    return self.fail(400, "; ".join(problems))
                return self.send_json(state.start_export())
            if url.path.startswith("/api/cards/"):
                cid = url.path.rsplit("/", 1)[-1]
                try:
                    body = self.body_json()
                    if agent.busy():
                        return self.fail(409, "agent 还在处理上一条消息，等它说完再点")
                    card = CARD.decide(state.root, cid, str(body.get("action")), body.get("values") or {},
                                       str(body.get("note") or ""), by="card", revision=body.get("revision"))
                except CARD.CardError as e:
                    return self.fail(e.status, str(e))
                except (ValueError, TypeError) as e:
                    return self.fail(400, f"bad request: {e}")
                if card.get("kind") == "film-plan" and card.get("status") == "confirmed":   # not a yes held back by edits
                    threading.Thread(target=live_start, args=(state.root,), daemon=True).start()
                try:
                    d = card["decision"]
                    agent.send(CARD.message(card, state.root), "",      # a question's answer reads as the user's own words
                               display=CARD.answer(card) if card.get("kind") == "ask" else
                               f"{d['label']}「{card['title']}」" + (f"：{d['note']}" if d.get("note") else ""))
                except RuntimeError as e:
                    return self.fail(409, f"决定已保存，但没能发给 agent：{e}")
                return self.send_json({"card": card})
            if url.path == "/api/chat":
                try:
                    body = self.body_json()
                    text = str(body.get("text", "")).strip()
                    if not text:
                        return self.fail(400, "empty message")
                    display = str(body.get("display", "")).strip()[:500] or None   # what the chat shows, when shorter
                    return self.send_json(agent.send(text, str(body.get("context", ""))[:500], display=display))
                except RuntimeError as e:
                    return self.fail(409, str(e))
                except (OSError, ValueError) as e:
                    return self.fail(500, f"cannot start the agent: {e}")
            if url.path == "/api/chat/stop":
                agent.stop()
                return self.send_json({"ok": True})
            if url.path == "/api/sync":
                return self.send_json({"changes": state.sync(), "revision": state.load().get("revision")})
            if url.path == "/api/upload":
                name = (q.get("name") or [""])[0]
                length = int(self.headers.get("Content-Length") or 0)
                if not name or length <= 0:
                    return self.fail(400, "missing file name or body")
                if length > UPLOAD_MAX:
                    return self.fail(413, "file too large (4 GB at most)")
                try:
                    mid, entry = state.add_upload(name, self.rfile.read, length)
                except ValueError as e:
                    return self.fail(400, str(e))
                return self.send_json({"id": mid, "media": entry})
            return self.fail(404, "not found")

    return H


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("project_dir")
    p.add_argument("--port", type=int, default=8770)
    p.add_argument("--host", default="127.0.0.1")
    args = p.parse_args()
    root = Path(args.project_dir).resolve()
    if not (root / "project.json").exists():
        sys.exit(f"error: {root}/project.json not found (run: project.py init {root})")
    doc = json.loads((root / "project.json").read_text(encoding="utf-8"))
    if doc.get("schema") != P.SCHEMA:
        sys.exit(f"error: project.json is not {P.SCHEMA}")
    state = State(root)
    threading.Thread(target=state.watch, daemon=True).start()
    srv = ThreadingHTTPServer((args.host, args.port), make_handler(state, Agent(state)))
    print(f"ViralFactory editor: http://{'localhost' if args.host == '127.0.0.1' else args.host}:{args.port}/"
          f"  ({doc.get('name')}, {root})", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
