#!/usr/bin/env python3
"""The editable project: one project.json that the editor opens and that export turns into an MP4.

  project.py init PROJECT_DIR [--name NAME] [--force]
        Build PROJECT_DIR/project.json from a finished recast project (shots.json,
        plan.json, final-shots/, shots/, gen/<window>/<attempt>/, original-audio.wav).
        Every shot becomes one segment on the main track. Its versions are the
        current result, every other generation attempt of its window (fitted to the
        shot with conform.py), and the original cut. Also makes the small preview
        copies and thumbnails the editor plays (PROJECT_DIR/.editor/).

  project.py previews PROJECT_DIR
        Make any missing preview files (after an upgrade or a manual edit of media).

  project.py sync PROJECT_DIR
        Pick up clips made after init (a redone shot, a new generation attempt)
        without touching the person's edits: new clips become versions of their
        shot, and a shot marked for redo switches to its new clip and has its
        mark cleared. Run it after every regeneration; the open editor reloads.

  project.py export PROJECT_DIR [-o OUT.mp4]
        Render project.json to an MP4 at the project's full size (ffmpeg only).

project.json (schema viralfactory/project/v1) follows the track model of video
editors such as OpenCut: a magnetic main video track, overlay text tracks and
audio tracks. Every element has startTime, duration, trimStart and trimEnd in
seconds (trimStart/trimEnd: how much of the source is cut from its start/end).
A main-track element also records where it came from ("origin"), which media it
may switch between ("versions"), its "status" and an optional "redo" request.
Media live in "media", keyed by id, with paths relative to PROJECT_DIR.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from datetime import datetime
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _media import THREADS, ffmpeg, need, probe  # noqa: E402
import _compat as C  # noqa: E402

SCHEMA = "viralfactory/project/v1"
EDITOR_DIR = ".editor"
HISTORY_KEEP = 50
OPEN_STATES = ("submitting", "submitted", "submit-unknown")   # run.py: a request that is out
STATUS_LABEL = {"pending": "排队中", "generating": "生成中", "failed": "生成失败", "done": "生成完成"}
PROXY_WIDTH = 640
THUMB_WIDTH = 320
STRIP_FRAMES = 10
STRIP_HEIGHT = 72
DEFAULT_FONT = "Noto Sans CJK SC"
VIDEO_EXT = {".mp4", ".mov", ".m4v", ".webm", ".mkv"}
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp"}
AUDIO_EXT = {".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg"}


# ---------------------------------------------------------------- media helpers

def media_kind(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in VIDEO_EXT:
        return "video"
    if ext in IMAGE_EXT:
        return "image"
    if ext in AUDIO_EXT:
        return "audio"
    raise ValueError(f"unsupported file type: {path.name}")


def audio_duration(path: Path) -> float:
    out = subprocess.run([need("ffprobe"), "-v", "error", "-show_entries", "format=duration",
                          "-of", "default=nw=1:nk=1", str(path)], capture_output=True, text=True)
    try:
        return float(out.stdout.strip())
    except ValueError:
        raise ValueError(f"cannot read the length of {path.name}")


def describe(root: Path, rel: str, label: str, **extra) -> dict:
    """A media entry for a file inside the project (kind, duration, size, audio)."""
    path = root / rel
    kind = media_kind(path)
    entry = {"path": rel, "kind": kind, "label": label}
    if kind == "video":
        info = probe(path)
        entry.update(duration=round(info["duration"], 4), width=info["width"], height=info["height"],
                     hasAudio=bool(info["has_audio"]))
    elif kind == "image":
        info = probe(path)
        entry.update(width=info["width"], height=info["height"])
    else:
        entry.update(duration=round(audio_duration(path), 4), hasAudio=True)
    entry.update(extra)
    return entry


def make_preview(root: Path, mid: str, entry: dict) -> None:
    """Small copies the browser can play and seek quickly, plus one thumbnail."""
    src = root / entry["path"]
    ed = root / EDITOR_DIR
    (ed / "proxy").mkdir(parents=True, exist_ok=True)
    (ed / "thumbs").mkdir(parents=True, exist_ok=True)
    safe = safe_name(mid)
    # the same media id can point at a new file (a shot drawn again): then the old previews go
    stamp, want = ed / "thumbs" / f"{safe}.src", f"{entry['path']} {fingerprint(src)}"
    if stamp.exists() and stamp.read_text(encoding="utf-8") != want:
        drop_previews(root, mid)
    stamp.write_text(want, encoding="utf-8")
    if entry["kind"] == "video":
        proxy = ed / "proxy" / f"{safe}.mp4"
        if not proxy.exists():
            audio = ["-c:a", "aac", "-b:a", "96k"] if entry.get("hasAudio") else ["-an"]
            ffmpeg("-i", str(src), "-vf", f"scale={PROXY_WIDTH}:-2,setsar=1", "-c:v", "libx264", "-preset", "veryfast",
                   "-crf", "28", "-g", "6", "-pix_fmt", "yuv420p", *THREADS, *audio, "-movflags", "+faststart", str(proxy))
        thumb = ed / "thumbs" / f"{safe}.jpg"
        if not thumb.exists():
            at = max(0.0, min(entry.get("duration", 0) / 2, entry.get("duration", 0) - 0.05))
            ffmpeg("-ss", f"{at:.3f}", "-i", str(src), "-frames:v", "1", "-vf", f"scale={THUMB_WIDTH}:-2", "-q:v", "4",
                   str(thumb))
        strip = ed / "thumbs" / f"{safe}-strip.jpg"
        if not strip.exists():
            # Film strip for the timeline: STRIP_FRAMES frames evenly over the clip, side by side.
            dur = max(0.05, float(entry.get("duration", 0)))
            ffmpeg("-i", str(src), "-vf", f"fps={STRIP_FRAMES / dur:.6f},scale=-2:{STRIP_HEIGHT},tile={STRIP_FRAMES}x1",
                   "-frames:v", "1", "-q:v", "5", str(strip))
    elif entry["kind"] == "image":
        thumb = ed / "thumbs" / f"{safe}.jpg"
        if not thumb.exists():
            ffmpeg("-i", str(src), "-frames:v", "1", "-vf", f"scale={THUMB_WIDTH}:-2", "-q:v", "4", str(thumb))
    else:
        proxy = ed / "proxy" / f"{safe}.m4a"
        if not proxy.exists():
            ffmpeg("-i", str(src), "-vn", "-c:a", "aac", "-b:a", "128k", str(proxy))
        wave = ed / "thumbs" / f"{safe}-wave.png"
        if not wave.exists():
            w = max(400, min(8000, round(float(entry.get("duration", 10)) * 40)))
            ffmpeg("-i", str(src), "-filter_complex",
                   f"aformat=channel_layouts=mono,showwavespic=s={w}x96:colors=0x6ee7b7:scale=sqrt",
                   "-frames:v", "1", str(wave))


def safe_name(mid: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]", "_", mid)


# ---------------------------------------------------------------- init

def current_attempt(window_dir: Path, shot: str) -> str | None:
    """The attempt whose split wrote final-shots/<shot>.mp4 (newest record wins)."""
    best, best_t = None, -1.0
    for rec in window_dir.glob("*/output-split.json"):
        try:
            data = json.loads(rec.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if any(Path(w).name == f"{shot}.mp4" for w in data.get("written", [])):
            t = rec.stat().st_mtime
            if t > best_t:
                best, best_t = rec.parent.name, t
    return best


def init(root: Path, name: str, force: bool) -> Path:
    out = root / "project.json"
    if out.exists() and not force:
        sys.exit(f"error: {out} already exists (use --force to rebuild it; your edits in it would be lost)")
    shots_doc = json.loads((root / "shots.json").read_text(encoding="utf-8"))
    fps = Fraction(shots_doc["fps"])
    plan = json.loads((root / "plan.json").read_text(encoding="utf-8")) if (root / "plan.json").exists() else {}
    window_of = {s: w for w in plan.get("windows", []) for s in w.get("shots", [])}
    conform = Path(__file__).resolve().parent / "conform.py"

    media: dict[str, dict] = {}
    elements = []
    t = 0.0
    for n, s in enumerate(shots_doc["shots"], 1):
        sid = s["id"]
        length = round(float(Fraction(s["frames"]) / fps), 4)
        versions = []
        result = root / "final-shots" / f"{sid}.mp4"
        window = window_of.get(sid)
        if result.exists():
            mid = f"{sid}.result"
            media[mid] = describe(root, f"final-shots/{sid}.mp4", "换角版（当前）", shot=sid, variant="result",
                                  fingerprint=fingerprint(result), made=result.stat().st_mtime)
            versions.append(mid)
        if window and len(window["shots"]) == 1 and (root / "gen" / window["id"]).is_dir():
            wdir = root / "gen" / window["id"]
            cur = current_attempt(wdir, sid)
            attempts = sorted(d.name for d in wdir.iterdir() if (d / "output.mp4").exists())
            if cur is None and len(attempts) == 1:
                cur = attempts[0]
            for a in attempts:
                if a == cur and result.exists():
                    continue
                rel = f"{EDITOR_DIR}/takes/{sid}-{a}.mp4"
                if not (root / rel).exists():
                    (root / EDITOR_DIR / "takes").mkdir(parents=True, exist_ok=True)
                    r = subprocess.run([sys.executable, str(conform), "fit", str(wdir / a / "output.mp4"),
                                        "--like", str(root / "shots" / f"{sid}.mp4"), "-o", str(root / rel)],
                                       capture_output=True, text=True)
                    if r.returncode:
                        print(f"warning: could not fit {window['id']}/{a} to {sid}: {r.stderr.strip()[-300:]}")
                        continue
                mid = f"{sid}.{a}"
                media[mid] = describe(root, rel, f"换角版·尝试 {a}", shot=sid, variant="attempt",
                                      attempt=f"{window['id']}/{a}", made=(wdir / a / "output.mp4").stat().st_mtime)
                versions.append(mid)
        source = root / "shots" / f"{sid}.mp4"
        if source.exists():
            mid = f"{sid}.source"
            media[mid] = describe(root, f"shots/{sid}.mp4", "原片", shot=sid, variant="source")
            versions.append(mid)
        if not versions:
            sys.exit(f"error: no clip for {sid} (expected final-shots/{sid}.mp4 or shots/{sid}.mp4)")
        # A shot still being made shows its original cut until its result arrives (see reconcile).
        if result.exists() or s.get("action") == "keep":
            status = "done"
        else:
            status = window_state(root, window["id"]) if window else "pending"
        chosen = versions[0] if status == "done" or f"{sid}.source" not in media else f"{sid}.source"
        src_len = media[chosen].get("duration", length)
        dur = min(length, src_len)
        elements.append({
            "id": sid, "type": "video", "name": f"第 {n} 镜", "mediaId": chosen,
            "startTime": round(t, 4), "duration": dur, "trimStart": 0.0,
            "trimEnd": round(max(0.0, src_len - dur), 4), "volume": 1.0,
            "origin": {"shot": sid, "window": window["id"] if window else None,
                       "sourceStart": round(float(Fraction(s["start"]) / fps), 4),
                       "characters": s.get("characters", []), "action": s.get("action", "replace"),
                       "note": s.get("note", ""), "summary": s.get("summary_zh") or s.get("summary", "")},
            "versions": versions, "status": status, "redo": None,
        })
        t += dur

    audio_tracks = []
    audio = root / "original-audio.wav"
    if not audio.exists():
        src = root / shots_doc["source"]
        if src.exists() and probe(src)["has_audio"]:
            (root / EDITOR_DIR).mkdir(exist_ok=True)
            audio = root / EDITOR_DIR / "original-audio.m4a"
            a0 = float(Fraction(shots_doc["range"][0]) / fps)
            ffmpeg("-ss", f"{a0:.6f}", "-t", f"{t:.6f}", "-i", str(src), "-vn", "-c:a", "aac", "-b:a", "192k", str(audio))
    if audio.exists():
        rel = str(audio.relative_to(root))
        media["audio.original"] = describe(root, rel, "原片音轨")
        alen = media["audio.original"]["duration"]
        dur = round(min(alen, t), 4)
        audio_tracks.append({"id": "audio-1", "name": "音频", "type": "audio", "muted": False, "elements": [
            {"id": "audio-original", "type": "audio", "name": "原片音轨", "mediaId": "audio.original",
             "startTime": 0.0, "duration": dur, "trimStart": 0.0, "trimEnd": round(max(0.0, alen - dur), 4),
             "volume": 1.0}]})

    doc = {
        "schema": SCHEMA, "revision": 1, "writer": "init",
        "name": name or Path(shots_doc["source"]).stem,
        "settings": {"fps": str(fps), "width": shots_doc["width"], "height": shots_doc["height"],
                     "background": "#000000", "font": DEFAULT_FONT},
        "media": media,
        "tracks": {
            # The recast clips are silent and the original sound is on its own track,
            # so the main track starts muted (a kept original cut would double it).
            "main": {"id": "main", "name": "主视频", "type": "video", "muted": True, "hidden": False,
                     "elements": elements},
            "overlay": [{"id": "text-1", "name": "文字", "type": "text", "hidden": False, "elements": []}],
            "audio": audio_tracks,
        },
    }
    for mid, entry in media.items():
        make_preview(root, mid, entry)
    with project_lock(root):
        if out.exists() and not force:
            sys.exit(f"error: {out} appeared while building it; run init again with --force to replace it")
        commit_project(root, doc, "init")
    pending = sum(1 for e in elements if e["status"] != "done")
    print(f"{out}: {len(elements)} segments ({pending} still being made), {len(media)} media, {t:.2f}s")
    return out


# ---------------------------------------------------------------- sync

def fingerprint(path: Path) -> str:
    st = path.stat()
    return f"{st.st_size}-{int(st.st_mtime)}"


def drop_previews(root: Path, mid: str) -> None:
    safe = safe_name(mid)
    for f in [root / EDITOR_DIR / "proxy" / f"{safe}.mp4", root / EDITOR_DIR / "proxy" / f"{safe}.m4a",
              *(root / EDITOR_DIR / "thumbs" / f"{safe}{x}" for x in (".jpg", "-strip.jpg", "-wave.png"))]:
        f.unlink(missing_ok=True)


def window_state(root: Path, wid: str) -> str:
    """Where a window's generation stands: 'generating' while an attempt is out or its output is
    still being checked and split, 'failed' when the latest attempt failed, else 'pending'."""
    reqs = []
    for rq in (root / "gen" / wid).glob("*/request.json"):
        try:
            reqs.append((rq.stat().st_mtime, json.loads(rq.read_text(encoding="utf-8")).get("state")))
        except (OSError, ValueError):
            continue
    if not reqs:
        return "pending"
    if any(st in OPEN_STATES for _, st in reqs):
        return "generating"
    latest = max(reqs)[1]
    return "failed" if latest == "failed" else "generating" if latest == "done" else "pending"


def refresh_media(root: Path, doc: dict) -> tuple[dict, list[str]]:
    """Media entries for clips made since doc was written (new or rewritten final shots, new
    single-shot attempts), with their previews. Slow (ffmpeg); touches no segment."""
    media = doc["media"]
    plan = json.loads((root / "plan.json").read_text(encoding="utf-8")) if (root / "plan.json").exists() else {}
    window_of = {s: w for w in plan.get("windows", []) for s in w.get("shots", [])}
    conform = Path(__file__).resolve().parent / "conform.py"
    shots = dict.fromkeys((el.get("origin") or {}).get("shot") for el in doc["tracks"]["main"]["elements"])
    updates, changes = {}, []
    for sid in filter(None, shots):
        result = root / "final-shots" / f"{sid}.mp4"
        rid = f"{sid}.result"
        if result.exists():
            fp = fingerprint(result)
            old = media.get(rid)
            proxy = root / EDITOR_DIR / "proxy" / f"{safe_name(rid)}.mp4"
            changed = old is None or (old.get("fingerprint") != fp if old.get("fingerprint")
                                      else (proxy.exists() and result.stat().st_mtime > proxy.stat().st_mtime))
            if changed:
                drop_previews(root, rid)
                updates[rid] = describe(root, f"final-shots/{sid}.mp4", "换角版（当前）", shot=sid, variant="result",
                                        fingerprint=fp, made=result.stat().st_mtime)
                make_preview(root, rid, updates[rid])
                changes.append(f"{sid}: new current clip")
            elif not old.get("fingerprint"):
                updates[rid] = {**old, "fingerprint": fp}
        window = window_of.get(sid)
        wdir = root / "gen" / window["id"] if window else None
        if window and len(window["shots"]) == 1 and wdir.is_dir():
            cur = current_attempt(wdir, sid)
            for a in sorted(d.name for d in wdir.iterdir() if (d / "output.mp4").exists()):
                mid = f"{sid}.{a}"
                if mid in media or (a == cur and result.exists()):
                    continue
                rel = f"{EDITOR_DIR}/takes/{sid}-{a}.mp4"
                (root / EDITOR_DIR / "takes").mkdir(parents=True, exist_ok=True)
                r = subprocess.run([sys.executable, str(conform), "fit", str(wdir / a / "output.mp4"),
                                    "--like", str(root / "shots" / f"{sid}.mp4"), "-o", str(root / rel)],
                                   capture_output=True, text=True)
                if r.returncode:
                    print(f"warning: could not fit {window['id']}/{a} to {sid}: {r.stderr.strip()[-300:]}")
                    continue
                updates[mid] = describe(root, rel, f"换角版·尝试 {a}", shot=sid, variant="attempt",
                                        attempt=f"{window['id']}/{a}", made=(wdir / a / "output.mp4").stat().st_mtime)
                make_preview(root, mid, updates[mid])
                changes.append(f"{sid}: new attempt {a}")
    return updates, changes


def _when(stamp) -> float:
    try:
        return datetime.fromisoformat(str(stamp).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return float("inf")     # unreadable: never resolve the mark by itself


def _use(el: dict, media: dict, mid: str) -> None:
    m = media[mid]
    el["mediaId"] = mid
    if m.get("kind") != "image" and m.get("duration"):
        el["trimStart"] = round(min(float(el.get("trimStart", 0)), max(0.0, m["duration"] - 0.05)), 4)
        el["duration"] = round(min(float(el["duration"]), m["duration"] - el["trimStart"]), 4)


def reconcile(root: Path, doc: dict) -> list[str]:
    """Bring the segments in line with the media entries (in place); return what changed.

    Depends only on the document and the gen/ folders, so it can run on every save:
    - every clip of a shot is offered as a version of its segments;
    - a segment still being made follows its window's state, and when its result arrives it
      switches to it (unless the person picked another take meanwhile) and becomes done;
    - a segment marked for redo switches to the first clip of its shot made after the mark."""
    media = doc["media"]
    plan = json.loads((root / "plan.json").read_text(encoding="utf-8")) if (root / "plan.json").exists() else {}
    window_of = {s: w["id"] for w in plan.get("windows", []) for s in w.get("shots", [])}
    clips: dict[str, list[str]] = {}
    for mid, m in media.items():
        if m.get("shot"):
            clips.setdefault(m["shot"], []).append(mid)
    states: dict[str, str] = {}
    changes = []
    for el in doc["tracks"]["main"]["elements"]:
        sid = (el.get("origin") or {}).get("shot")
        if not sid:
            continue
        name, mine, rid = el.get("name", sid), clips.get(sid, []), f"{sid}.result"
        vers = [v for v in el.get("versions", []) if v in media]
        missing = sorted((m for m in mine if m not in vers),
                         key=lambda m: (media[m].get("variant") != "result", -(media[m].get("made") or 0)))
        if missing:
            src = [m for m in missing if media[m].get("variant") == "source"]
            vers = [m for m in missing if m not in src] + vers + src
        if vers != el.get("versions"):
            el["versions"] = vers
        status = el.get("status", "done")
        if status != "done":
            if rid in media:
                if media.get(el.get("mediaId"), {}).get("variant") in ("source", None):
                    _use(el, media, rid)
                el["status"] = "done"
                changes.append(f"{name}: {STATUS_LABEL['done']}")
            else:
                wid = window_of.get(sid)
                now = states.setdefault(wid, window_state(root, wid)) if wid else "pending"
                if now != status:
                    el["status"] = now
                    changes.append(f"{name}: {STATUS_LABEL[now]}")
        mark = el.get("redo")
        if mark:
            t0 = _when(mark.get("requestedAt"))
            newer = [m for m in mine if media[m].get("variant") != "source" and (media[m].get("made") or 0) > t0]
            if newer:
                pick = rid if rid in newer else max(newer, key=lambda m: media[m]["made"])
                _use(el, media, pick)
                el.setdefault("redoHistory", []).append({**mark, "status": "done", "result": pick,
                                                         "doneAt": time.strftime("%Y-%m-%dT%H:%M:%S")})
                el["redo"] = None
                el["status"] = "done"
                changes.append(f"{name}: redo done, now showing {pick}")
    return changes


def sync(root: Path, doc: dict) -> list[str]:
    """refresh_media + reconcile on doc (in place)."""
    updates, changes = refresh_media(root, doc)
    doc["media"].update(updates)
    return changes + reconcile(root, doc)


def sync_file(root: Path) -> list[str]:
    """sync() on PROJECT_DIR/project.json, saved as the next revision when anything changed.
    The previews are made before taking the lock, so the editor is not held up."""
    updates, changes = refresh_media(root, read_project(root))
    with project_lock(root):
        doc = read_project(root)
        doc["media"].update(updates)
        changes += reconcile(root, doc)
        if changes or updates:
            commit_project(root, doc, "sync")
    return changes


# ---------------------------------------------------------------- the project file

@contextmanager
def project_lock(root: Path):
    """Exclusive lock around read-modify-write of project.json. The editor's saves, sync (from
    the editor or the command line) and init all take it, so no write is lost."""
    (root / EDITOR_DIR).mkdir(exist_ok=True)
    with open(root / EDITOR_DIR / "project.lock", "a+") as f:
        C.lock(f)
        try:
            yield
        finally:
            C.unlock(f)


def read_project(root: Path) -> dict:
    return json.loads((root / "project.json").read_text(encoding="utf-8"))


def commit_project(root: Path, doc: dict, writer: str) -> dict:
    """Write doc as the next revision; the previous file is kept in .editor/history.
    Call inside project_lock. writer records who wrote it ("editor", "sync", "init")."""
    path = root / "project.json"
    prev = None
    if path.exists():
        text = path.read_text(encoding="utf-8")
        prev = json.loads(text)
        hist = root / EDITOR_DIR / "history"
        hist.mkdir(parents=True, exist_ok=True)
        (hist / f"project-{int(prev.get('revision', 0)):05d}.json").write_text(text, encoding="utf-8")
        for old in sorted(hist.glob("project-*.json"))[:-HISTORY_KEEP]:
            old.unlink()
    doc["revision"] = int(prev.get("revision", 0)) + 1 if prev else 1
    doc["writer"] = writer
    relayout(doc)
    for el in doc["tracks"]["main"]["elements"]:
        m = doc["media"].get(el["mediaId"], {})
        if m.get("kind") != "image" and "duration" in m:
            el["trimEnd"] = round(max(0.0, m["duration"] - float(el.get("trimStart", 0)) - float(el["duration"])), 4)
    write_json(path, doc)
    return doc


def only_synced_since(root: Path, base: int, cur: dict) -> bool:
    """True when every revision after base was written by sync, so a save made on base can be
    merged instead of refused."""
    rev = int(cur.get("revision", 0))
    if rev <= base:
        return True
    if cur.get("writer") != "sync":
        return False
    for r in range(base + 1, rev):
        try:
            w = json.loads((root / EDITOR_DIR / "history" / f"project-{r:05d}.json").read_text(encoding="utf-8")).get("writer")
        except (OSError, ValueError):
            return False
        if w != "sync":
            return False
    return True


# ---------------------------------------------------------------- shared rules

def relayout(doc: dict) -> dict:
    """The main track is magnetic: each segment starts where the previous one ends. A text
    tied to a shot ("attach": {"shot", "offset"}, e.g. a subtitle) moves with that shot."""
    t, at = 0.0, {}
    for el in doc["tracks"]["main"]["elements"]:
        el["startTime"] = round(t, 4)
        at.setdefault((el.get("origin") or {}).get("shot") or el.get("id"), el)
        t += float(el["duration"])
    for tr in doc["tracks"].get("overlay", []):
        for el in tr.get("elements", []):
            a = el.get("attach")
            seg = a and at.get(a.get("shot"))
            if seg:
                el["startTime"] = round(float(seg["startTime"]) + float(a.get("offset", 0)) - float(seg.get("trimStart", 0)), 4)
    return doc


def total_duration(doc: dict) -> float:
    return round(sum(float(e["duration"]) for e in doc["tracks"]["main"]["elements"]), 4)


def write_json(path: Path, doc: dict) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def check(doc: dict) -> list[str]:
    """Problems that would make export fail or mislead (empty list: fine)."""
    errs = []
    if doc.get("schema") != SCHEMA:
        errs.append(f"schema is not {SCHEMA}")
    media = doc.get("media", {})
    tracks = doc.get("tracks", {})
    if not tracks.get("main", {}).get("elements"):
        errs.append("the main track is empty")
    groups = [tracks.get("main", {})] + tracks.get("overlay", []) + tracks.get("audio", [])
    for tr in groups:
        for el in tr.get("elements", []):
            where = f"{tr.get('name', tr.get('id'))}/{el.get('name', el.get('id'))}"
            if float(el.get("duration", 0)) <= 0:
                errs.append(f"{where}: duration must be positive")
            if el.get("type") == "text":
                continue
            m = media.get(el.get("mediaId"))
            if m is None:
                errs.append(f"{where}: unknown media {el.get('mediaId')}")
                continue
            if float(el.get("trimStart", 0)) < 0 or float(el.get("trimEnd", 0)) < 0:
                errs.append(f"{where}: trims cannot be negative")
            if m["kind"] != "image" and "duration" in m:
                need_len = float(el["trimStart"]) + float(el["duration"])
                if need_len > m["duration"] + 0.05:
                    errs.append(f"{where}: uses {need_len:.2f}s of a {m['duration']:.2f}s clip")
    return errs


# ---------------------------------------------------------------- export

def ffcolor(c: str) -> str:
    c = (c or "#ffffff").lstrip("#")
    return "0x" + (c if re.fullmatch(r"[0-9a-fA-F]{6}", c) else "ffffff")


def export(root: Path, out: Path, progress=None, doc: dict | None = None) -> Path:
    """Render the project to `out`. `progress(fraction)` is called while ffmpeg runs."""
    doc = relayout(doc or json.loads((root / "project.json").read_text(encoding="utf-8")))
    errs = check(doc)
    if errs:
        raise ValueError("; ".join(errs))
    st = doc["settings"]
    W, H, fps = int(st["width"]), int(st["height"]), Fraction(st["fps"])
    bg = ffcolor(st.get("background", "#000000"))
    font = st.get("font") or DEFAULT_FONT
    media = doc["media"]
    total = total_duration(doc)
    total_frames = max(1, round(total * fps))
    tmpdir = Path(tempfile.mkdtemp(prefix="export-", dir=root / EDITOR_DIR))

    inputs: list[str] = []
    chains: list[str] = []
    n_in = 0

    def add_input(args: list[str]) -> int:
        nonlocal n_in
        inputs.extend(args)
        n_in += 1
        return n_in - 1

    main = doc["tracks"]["main"]
    vlabels, audio_parts = [], []
    for k, el in enumerate(main["elements"]):
        m = media[el["mediaId"]]
        path = str(root / m["path"])
        dur = float(el["duration"])
        frames = max(1, round(dur * fps))
        fit = (f"scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos,"
               f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color={bg},setsar=1")
        if m["kind"] == "image":
            i = add_input(["-loop", "1", "-framerate", str(fps), "-t", f"{dur + 1:.6f}", "-i", path])
            chains.append(f"[{i}:v]{fit},fps={fps},trim=end_frame={frames},setpts=PTS-STARTPTS,format=yuv420p[v{k}]")
        else:
            i = add_input(["-ss", f"{float(el['trimStart']):.6f}", "-t", f"{dur + 0.5:.6f}", "-i", path])
            chains.append(f"[{i}:v]fps={fps},trim=end_frame={frames},setpts=PTS-STARTPTS,{fit},format=yuv420p[v{k}]")
            if not main.get("muted") and m.get("hasAudio") and float(el.get("volume", 1)) > 0:
                audio_parts.append((i, float(el["startTime"]), dur, float(el.get("volume", 1))))
        vlabels.append(f"[v{k}]")
    chains.append("".join(vlabels) + f"concat=n={len(vlabels)}:v=1:a=0[base]")

    last = "base"
    if main.get("hidden"):
        chains.append(f"[base]drawbox=c={bg}:t=fill[hid]")
        last = "hid"
    t_idx = 0
    for tr in doc["tracks"].get("overlay", []):
        if tr.get("hidden"):
            continue
        for el in tr.get("elements", []):
            text = el.get("text", "")
            if not text.strip():
                continue
            s = el.get("style", {})
            scale = H / 1080
            size = max(4, round(float(s.get("fontSize", 64)) * scale))
            tf = tmpdir / f"text-{t_idx}.txt"
            tf.write_text(text, encoding="utf-8")
            # Linux: a fontconfig pattern (inside the quotes only ':' needs a backslash). macOS and
            # Windows have no fontconfig setup for ffmpeg, so there drawtext gets a font file.
            ffile = C.font_file(font, bool(s.get("bold", True)))
            face = (f"fontfile='{C.drawtext_path(ffile)}'" if ffile else
                    "font='" + font.replace("'", "").replace(":", "\\:") + ("\\:style=Bold" if s.get("bold", True) else "") + "'")
            x, y = float(s.get("x", 0.5)), float(s.get("y", 0.85))
            t0 = float(el["startTime"])
            t1 = t0 + float(el["duration"])
            parts = [face, f"textfile='{C.drawtext_path(str(tf))}'", f"fontsize={size}", f"fontcolor={ffcolor(s.get('color'))}",
                     "text_align=C", f"x=({W}*{x:.4f})-text_w/2", f"y=({H}*{y:.4f})-text_h/2",
                     f"line_spacing={round(size * 0.2)}", f"enable='between(t,{t0:.4f},{t1:.4f})'"]
            bw = float(s.get("strokeWidth", 4))
            if bw > 0:
                parts += [f"borderw={max(1, round(bw * scale))}", f"bordercolor={ffcolor(s.get('stroke', '#000000'))}"]
            if s.get("box"):
                parts += ["box=1", f"boxcolor={ffcolor(s.get('boxColor', '#000000'))}@0.55",
                          f"boxborderw={round(size * 0.35)}"]
            chains.append(f"[{last}]drawtext=" + ":".join(parts) + f"[t{t_idx}]")
            last = f"t{t_idx}"
            t_idx += 1

    for tr in doc["tracks"].get("audio", []):
        if tr.get("muted"):
            continue
        for el in tr.get("elements", []):
            vol = float(el.get("volume", 1))
            if vol <= 0 or float(el["startTime"]) >= total:
                continue
            m = media[el["mediaId"]]
            i = add_input(["-ss", f"{float(el['trimStart']):.6f}", "-t", f"{float(el['duration']):.6f}",
                           "-i", str(root / m["path"])])
            audio_parts.append((i, float(el["startTime"]), float(el["duration"]), vol))
    alabels = []
    for k, (i, start, dur, vol) in enumerate(audio_parts):
        ms = round(start * 1000)
        chains.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{dur:.6f},"
                      f"asetpts=PTS-STARTPTS,volume={vol:.3f},adelay=delays={ms}:all=1[a{k}]")
        alabels.append(f"[a{k}]")
    if alabels:
        chains.append("".join(alabels) + f"amix=inputs={len(alabels)}:normalize=0:duration=longest,"
                      f"apad,atrim=0:{total:.6f}[aout]")
    else:
        i = add_input(["-f", "lavfi", "-t", f"{total:.6f}", "-i", "anullsrc=r=48000:cl=stereo"])
        chains.append(f"[{i}:a]anull[aout]")

    script = tmpdir / "graph.txt"
    script.write_text(";\n".join(chains), encoding="utf-8")
    out.parent.mkdir(parents=True, exist_ok=True)
    part = out.with_name(out.stem + ".part.mp4")
    cmd = [need("ffmpeg"), "-nostdin", "-hide_banner", "-y", *inputs, "-filter_complex_script", str(script),
           "-map", f"[{last}]", "-map", "[aout]", "-frames:v", str(total_frames), "-r", str(fps),
           "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", *THREADS,
           "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
           "-progress", "pipe:1", "-nostats", "-loglevel", "error", str(part)]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    for line in proc.stdout:
        if line.startswith("out_time_us=") and progress:
            try:
                progress(min(0.999, int(line.split("=")[1]) / 1e6 / max(total, 0.001)))
            except ValueError:
                pass
    err = proc.stderr.read()
    if proc.wait():
        raise RuntimeError(f"ffmpeg failed: {err.strip()[-1500:]}")
    os.replace(part, out)
    for f in tmpdir.iterdir():
        f.unlink()
    tmpdir.rmdir()
    if progress:
        progress(1.0)
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("init")
    a.add_argument("project_dir")
    a.add_argument("--name", default="")
    a.add_argument("--force", action="store_true")
    c = sub.add_parser("previews", help="make any missing preview copies, thumbnails, film strips and waveforms")
    c.add_argument("project_dir")
    d = sub.add_parser("sync", help="pick up clips made since init: new versions, finished redos")
    d.add_argument("project_dir")
    b = sub.add_parser("export")
    b.add_argument("project_dir")
    b.add_argument("-o", "--out", default="")
    args = p.parse_args()
    root = Path(args.project_dir).resolve()
    if args.cmd == "init":
        init(root, args.name, args.force)
    elif args.cmd == "previews":
        doc = json.loads((root / "project.json").read_text(encoding="utf-8"))
        ups = root / EDITOR_DIR / "uploads.json"
        media = {**(json.loads(ups.read_text(encoding="utf-8")) if ups.exists() else {}), **doc["media"]}
        for mid, entry in media.items():
            make_preview(root, mid, entry)
        print(f"previews ready for {len(media)} media")
    elif args.cmd == "sync":
        changes = sync_file(root)
        print("\n".join(changes) if changes else "nothing new")
    else:
        out = Path(args.out).resolve() if args.out else root / "exports" / f"export-{time.strftime('%Y%m%d-%H%M%S')}.mp4"
        t0 = time.time()
        try:
            export(root, out, progress=None)
        except (ValueError, RuntimeError) as e:
            sys.exit(f"error: {e}")
        print(f"{out}  ({time.time() - t0:.1f}s)")


if __name__ == "__main__":
    main()
