#!/usr/bin/env python3
"""Build replay/index.html: a visual record of one ViralFactory run.

  build_replay.py [PROJECT]          default: current folder
  build_replay.py [PROJECT] --open   also print a file:// URL

The page is generated from the project's real files (brief, shots, sheets,
anchors, the plan, prompts, request records, review passes, final video) and the
run log in .trace/. It does not invent anything: missing evidence is shown as
missing. Media are linked, not copied, so the page works inside the project
folder. It contains the user's brief, prompts and file names, so check it
before sharing. Credentials are masked, but never put them in files anyway.

Run it at the confirmation step (the page doubles as the confirmation pack
overview) and again at delivery.
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

IMG = (".png", ".jpg", ".jpeg", ".webp", ".gif")
SECRET = re.compile(r"(sk-[A-Za-z0-9_-]{12,}|ghp_[A-Za-z0-9]{20,}|Bearer\s+[A-Za-z0-9._-]{12,})")
STAGES = [
    ("S1_input", "Input", "需求"), ("S2_shots", "Shots", "镜头"), ("S3_sheets", "Character sheets", "设定图"),
    ("S4_guides", "Reference frames", "参考单帧"), ("S5_confirm", "Confirmation", "确认"),
    ("S6_generate", "Generation", "生成"), ("S7_review", "Review", "质检"), ("S8_final", "Final", "成片"),
]

root: Path
out: Path


def esc(s: str) -> str:
    return html.escape(SECRET.sub("***", s))


def rel(p: Path) -> str:
    a = Path(os.path.abspath(p))
    try:
        return "../" + a.relative_to(root).as_posix()
    except ValueError:
        return a.as_uri()


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8", errors="replace") if p.exists() else ""


def scrub_json(obj):
    if isinstance(obj, dict):
        return {k: ("***" if re.search(r"key|token|secret|authorization|password", k, re.I) else scrub_json(v))
                for k, v in obj.items()}
    if isinstance(obj, list):
        return [scrub_json(v) for v in obj]
    if isinstance(obj, str):
        return SECRET.sub("***", obj)
    return obj


def inline(s: str, base: Path) -> str:
    s = esc(s)

    def img(m):
        target = Path(os.path.normpath(base / html.unescape(m.group(2))))
        if not target.exists():
            return f'<span class="missing">missing image: {m.group(2)}</span>'
        return f'<a href="{rel(target)}"><img class="md-img" loading="lazy" src="{rel(target)}" alt="{m.group(1)}"></a>'

    s = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", img, s)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", lambda m: f'<a href="{m.group(2)}">{m.group(1)}</a>', s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
    return s


def md(text: str, base: Path) -> str:
    """A small Markdown subset: headings, lists, images, code fences, paragraphs."""
    outl, para, in_list, in_code = [], [], False, False

    def flush():
        nonlocal para
        if para:
            outl.append("<p>" + "<br>".join(inline(x, base) for x in para) + "</p>")
            para = []

    for line in text.splitlines():
        if line.strip().startswith("```"):
            flush()
            if in_list:
                outl.append("</ul>"); in_list = False
            outl.append("</pre>" if in_code else "<pre>")
            in_code = not in_code
            continue
        if in_code:
            outl.append(esc(line)); continue
        m = re.match(r"^(#{1,4})\s+(.*)", line)
        if m:
            flush()
            if in_list:
                outl.append("</ul>"); in_list = False
            lvl = min(len(m.group(1)) + 2, 6)
            outl.append(f"<h{lvl}>{inline(m.group(2), base)}</h{lvl}>")
        elif re.match(r"^\s*[-*]\s+", line):
            flush()
            if not in_list:
                outl.append("<ul>"); in_list = True
            outl.append("<li>" + inline(re.sub(r"^\s*[-*]\s+", "", line), base) + "</li>")
        elif not line.strip():
            flush()
            if in_list:
                outl.append("</ul>"); in_list = False
        else:
            para.append(line)
    flush()
    if in_list:
        outl.append("</ul>")
    if in_code:
        outl.append("</pre>")
    return "\n".join(outl)


def verdict(text: str) -> str:
    parts = re.split(r"^###\s+Result\s*$", text, flags=re.M)
    if len(parts) < 2:
        return ""
    for raw in parts[-1].splitlines():
        s = raw.strip().lstrip("-* ").strip()
        if s.startswith("#"):
            break
        if s:
            return s
    return ""


def badge(v: str) -> str:
    if not v:
        return '<span class="badge none">no verdict</span>'
    low = v.lower()
    cls = "ok" if low.startswith("pass") else "warn" if low.startswith(("accepted", "refine", "redo")) else "bad"
    return f'<span class="badge {cls}">{esc(v[:60])}</span>'


def missing(what: str) -> str:
    return f'<div class="missing">missing: {esc(what)}</div>'


def media(p: Path, cls: str = "") -> str:
    if not p.exists():
        return missing(rel(p).removeprefix("../"))
    if p.suffix.lower() in IMG:
        return f'<a href="{rel(p)}"><img class="{cls}" loading="lazy" src="{rel(p)}" alt=""></a>'
    poster = thumb(p, "poster-" + re.sub(r"[^A-Za-z0-9_-]+", "_", rel(p).removeprefix("../")), 0.3)
    pa = f' poster="{poster}"' if poster else ""
    return f'<video class="{cls}" src="{rel(p)}"{pa} controls muted loop playsinline preload="none"></video>'


def thumb(video: Path, name: str, at: float) -> str:
    """Write one still into replay/media/ and return its relative URL, or '' if ffmpeg is missing."""
    ff = shutil.which("ffmpeg")
    if not ff or not video.exists():
        return ""
    dst = out / "media" / f"{name}.jpg"
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not dst.exists() or dst.stat().st_mtime < video.stat().st_mtime:
        subprocess.run([ff, "-nostdin", "-v", "error", "-y", "-ss", f"{at:.3f}", "-i", str(video),
                        "-frames:v", "1", "-vf", "scale='min(720,iw)':-2", "-q:v", "4", str(dst)],
                       stderr=subprocess.DEVNULL)
        if not dst.exists() and at > 0:  # a clip shorter than the seek point: take its first frame
            subprocess.run([ff, "-nostdin", "-v", "error", "-y", "-i", str(video),
                            "-frames:v", "1", "-vf", "scale='min(720,iw)':-2", "-q:v", "4", str(dst)])
    return f"media/{dst.name}" if dst.exists() else ""


def details(summary: str, body: str, open_: bool = False) -> str:
    return f'<details{" open" if open_ else ""}><summary>{summary}</summary><div class="det">{body}</div></details>'


def prompt_block(p: Path, label: str = "Prompt") -> str:
    t = read(p)
    return details(f"{label} · <code>{esc(p.relative_to(root).as_posix())}</code>", f"<pre>{esc(t)}</pre>") if t else missing(p.relative_to(root).as_posix())


def section(sid: str, en: str, zh: str, body: str, log: str) -> str:
    n = sid[1]
    return (f'<section id="{sid}"><div class="sh"><span class="num">{n}</span><h2>{en} <small>{zh}</small></h2></div>'
            f'{body}{log}</section>')


def stage_log(events: list[dict], sid: str) -> str:
    rows = []
    for e in events:
        if e.get("stage") != sid:
            continue
        if e["type"] == "decision":
            rows.append(f'<li><b>{esc(e["key"])}</b> = {esc(e["value"])} <span class="why">— {esc(e["why"])}</span></li>')
        elif e["type"] == "note":
            rows.append(f'<li class="note">{esc(e["text"])}</li>')
        elif e["type"] == "exec_done":
            rows.append(f'<li class="cmd">{esc(e["label"])} exit {e["exit_code"]} · {e["duration_s"]} s</li>')
    return f'<div class="log"><h4>Decisions &amp; notes</h4><ul>{"".join(rows)}</ul></div>' if rows else ""


def main() -> None:
    global root, out
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("project", nargs="?", default=".")
    p.add_argument("--open", action="store_true")
    args = p.parse_args()
    root = Path(args.project).resolve()
    out = root / "replay"
    cfgp = root / "viralfactory.json"
    if not cfgp.exists():
        sys.exit(f"error: {cfgp} not found")
    cfg = json.loads(cfgp.read_text(encoding="utf-8"))
    shots = json.loads(read(root / "shots.json") or '{"shots": [], "fps": "24"}')
    fps = Fraction(shots.get("fps", "24"))
    ev_path = root / ".trace" / "events.jsonl"
    events = [json.loads(l) for l in read(ev_path).splitlines() if l.strip()]
    manifest = json.loads(read(root / ".trace" / "manifest.json") or "{}")
    out.mkdir(exist_ok=True)
    cast = cfg.get("cast", [])
    replaced = [s for s in shots["shots"] if s.get("action", "replace") in ("replace", "still")]
    shots_all = shots["shots"]
    S = {}

    # 1 Input
    brief = read(root / "brief.md")
    cards = "".join(
        f'<figure class="cast">{media(root / c["image"], "sq")}<figcaption><b>{esc(c["id"])}</b> {esc(c.get("name", ""))}'
        f'<br><span>replaces: {esc(c.get("replaces") or "—")}</span></figcaption></figure>' for c in cast)
    S["S1_input"] = (f'<div class="two"><div class="card"><h4>Brief</h4>{md(brief, root) if brief else missing("brief.md")}</div>'
                     f'<div class="card"><h4>Source</h4>{media(root / cfg.get("source", "source"), "wide")}</div></div>'
                     f'<div class="row">{cards or missing("cast pictures")}</div>')

    # 2 Shots
    tiles = []
    for s in shots["shots"]:
        clip = root / "shots" / f"{s['id']}.mp4"
        t = thumb(clip, f"{s['id']}-thumb", s["frames"] / 2 / float(fps))
        img = f'<img src="{t}" alt="">' if t else '<div class="ph"></div>'
        keep = s.get("action", "replace") == "keep"
        tiles.append(f'<figure class="shot{" keep" if keep else ""}"><a href="{rel(clip) if clip.exists() else "#"}">{img}</a>'
                     f'<figcaption><b>{esc(s["id"])}</b> · {s.get("start_time", 0):.2f}–{s.get("start_time", 0) + s.get("duration", 0):.2f} s'
                     f'<br>{"keep original" if keep else ("still, held frame: " if s.get("action") == "still" else "replace: ") + esc(", ".join(s.get("characters", [])) or "?")}'
                     f'{"<br><span>" + esc(s["note"]) + "</span>" if s.get("note") else ""}</figcaption></figure>')
    S["S2_shots"] = f'<div class="grid">{"".join(tiles)}</div>' if tiles else missing("shots.json")
    prep = root / "review" / "prep.md"
    if prep.exists():
        S["S2_shots"] += details("Preparation notes", md(read(prep), prep.parent))

    # 3 Sheets
    blocks = []
    for c in cast:
        cid = c["id"]
        files = sorted(q for q in (root / "sheets").glob(f"{cid}-*") if q.suffix.lower() in IMG) if (root / "sheets").is_dir() else []
        imgs = "".join(f'<figure>{media(f, "sheet")}<figcaption>{esc(f.stem)}</figcaption>'
                       f'{prompt_block(root / "prompts" / "sheets" / f"{f.stem}.md")}</figure>' for f in files)
        blocks.append(f'<div class="card"><h4>{esc(cid)} {esc(c.get("name", ""))}</h4><div class="sheets">{imgs or missing(f"sheets/{cid}-*")}</div></div>')
    S["S3_sheets"] = "".join(blocks) or missing("cast in viralfactory.json")
    sheet_review = root / "review" / "sheets.md"
    if sheet_review.exists():
        S["S3_sheets"] += details("Sheet review passes", md(read(sheet_review), sheet_review.parent))

    # 4 Reference frames
    rows = []
    for s in replaced:
        sid = s["id"]
        every = sorted(q for q in (root / "guides").glob(f"{sid}-*") if q.suffix.lower() in IMG) if (root / "guides").is_dir() else []
        origs = [q for q in every if re.fullmatch(rf"{re.escape(sid)}-f\d+", q.stem)]
        guides = [q for q in every if "guide" in q.stem[len(sid):]]
        rv = root / "review" / "guides" / f"{sid}.md"
        rt = read(rv)
        top = "".join(f'<figure>{media(q, "frame")}<figcaption>{esc(q.stem.split("-")[-1])}</figcaption></figure>' for q in origs)
        bot = "".join(f'<figure>{media(q, "frame")}<figcaption>{esc(q.stem.split("-", 2)[-1])}</figcaption>'
                      f'{prompt_block(root / "prompts" / "guides" / f"{q.stem}.md")}</figure>' for q in guides)
        rows.append(f'<div class="card"><h4>{esc(sid)} {badge(verdict(rt))}</h4>'
                    f'<div class="label">original</div><div class="frames">{top or missing(f"guides/{sid}-f*.png")}</div>'
                    f'<div class="label">repainted</div><div class="frames">{bot or missing(f"guides/{sid}-f*-guide.png")}</div>'
                    f'{details("Review passes", md(rt, rv.parent)) if rt else missing(f"review/guides/{sid}.md")}</div>')
    S["S4_guides"] = "".join(rows) or '<div class="missing">no replaced shots yet</div>'

    # 5 Confirmation
    cp = root / "review" / "confirm.md"
    S["S5_confirm"] = f'<div class="card">{md(read(cp), cp.parent)}</div>' if cp.exists() else missing("review/confirm.md")
    ag = root / "agreement.json"
    if ag.exists():
        try:
            a = json.loads(read(ag))
            rows = "".join(f'<li><b>{esc(wid)}</b>: {esc(", ".join(v.get("shots", [])))} · {v.get("seconds", 0):g} s · '
                           f'{esc(", ".join(f"{n} {r}" for r, n in v.get("inputs", {}).items()))}</li>'
                           for wid, v in a.get("windows", {}).items())
            up = a.get("upload", {})
            S["S5_confirm"] += (f'<div class="card"><h4>Agreement · 约定</h4><p>{esc(str(a.get("service", "")))} · '
                                f'<code>{esc(str(a.get("endpoint", "")))}</code> · {esc(str(a.get("model", "")))} ({esc(str(a.get("strategy", "")))}) '
                                f'{esc(str(a.get("size", "")))} · cap {esc(str(a.get("cap", "")))} {esc(str(a.get("currency", "")))}'
                                f' · confirmed {esc(str(a.get("confirmed_at", "")))}</p>'
                                f'<p>sent: {esc(", ".join(up.get("roles", [])))} · original footage '
                                f'{"<b>is sent</b>" if up.get("sends_source") else "is not sent"}</p><ul>{rows}</ul></div>')
        except ValueError:
            S["S5_confirm"] += missing("agreement.json is not valid JSON")
    else:
        S["S5_confirm"] += missing("agreement.json (written when the user confirms)")

    # 6 Generation: one card per window of the plan
    plan = json.loads(read(root / "plan.json") or '{"windows": []}')
    window_of = {sid: w["id"] for w in plan.get("windows", []) for sid in w.get("shots", [])}
    rows = []
    for w in plan.get("windows", []):
        wid = w["id"]
        atts = []
        gdir = root / "gen" / wid
        for a in sorted(d for d in gdir.iterdir() if d.is_dir()) if gdir.exists() else []:
            req = a / "request.json"
            body, state = "", ""
            if req.exists():
                try:
                    data = json.loads(read(req))
                    state = str(data.get("state", ""))
                    data.pop("channel_profile", None)
                    body = json.dumps(scrub_json(data), ensure_ascii=False, indent=2)
                except json.JSONDecodeError:
                    body = SECRET.sub("***", read(req))
            raw = a / "output.mp4"
            vids = [raw] if raw.exists() else []
            atts.append(f'<div class="att"><b>{esc(a.name)}</b> {esc(state)}{"".join(media(v, "tall") for v in vids) or missing(f"gen/{wid}/{a.name}/output.mp4")}'
                        f'{details("Request record", "<pre>" + esc(body) + "</pre>") if body else missing("request.json")}</div>')
        members = w.get("shots", [])
        carriers = [i for i in w.get("inputs", []) if i.get("role") in ("motion", "scene", "source")]
        figs = "".join(f'<figure>{media(root / i["path"], "tall")}<figcaption>{esc(i["role"])}: {esc(i["path"])}</figcaption></figure>' for i in carriers)
        finals = "".join(f'<figure>{media(root / "final-shots" / f"{m}.mp4", "tall")}<figcaption>final {esc(m)}</figcaption></figure>' for m in members)
        rows.append(f'<div class="card"><h4>{esc(wid)} <small>{esc(", ".join(members))}</small></h4>'
                    f'{prompt_block(root / (w.get("prompt") or f"prompts/video/{wid}.md"), "Video prompt")}'
                    f'<div class="pair">{figs}</div><div class="label">attempts</div><div class="atts">{"".join(atts) or missing(f"gen/{wid}/")}</div>'
                    f'<div class="label">final shots</div><div class="pair">{finals}</div></div>')
    S["S6_generate"] = "".join(rows) or '<div class="missing">no plan yet (plan.py windows)</div>'

    # 7 Review
    rows, shown = [], set()
    for s in replaced:
        rv = root / "review" / f"{s['id']}.md"
        if not rv.exists() and s["id"] in window_of:
            rv = root / "review" / f"{window_of[s['id']]}.md"
        if rv in shown:
            continue
        shown.add(rv)
        rt = read(rv)
        rows.append(f'<div class="card"><h4>{esc(rv.stem)} {badge(verdict(rt))}</h4>{md(rt, rv.parent) if rt else missing("review/" + s["id"] + ".md")}</div>')
    S["S7_review"] = "".join(rows) or '<div class="missing">no replaced shots yet</div>'

    # 8 Final
    fr = root / "review" / "final.md"
    frt = read(fr)
    S["S8_final"] = (f'<div class="card">{media(root / "final.mp4", "wide")}</div>'
                     f'<div class="card"><h4>Final check {badge(verdict(frt))}</h4>{md(frt, fr.parent) if frt else missing("review/final.md")}</div>')

    nav = "".join(f'<a href="#{sid}"><span>{sid[1]}</span>{zh}</a>' for sid, en, zh in STAGES)
    body = "".join(section(sid, en, zh, S[sid], stage_log(events, sid)) for sid, en, zh in STAGES)
    prog = root / "progress.md"
    if prog.exists():
        body = f'<section id="progress"><div class="card"><h4>Where it stands · 当前进度</h4>{md(read(prog), root)}</div></section>' + body
    status = manifest.get("status", "no run log")
    video = cfg.get("video") or {}
    meta = (f'{len(shots["shots"])} shots · {len(replaced)} replaced · {len(cast)} characters · '
            f'{esc(str(video.get("model", "")))} via {esc(str(video.get("channel", "")))} ({esc(str(video.get("strategy", "")))}) · '
            f'{esc(str(video.get("size", "")))} · status: {esc(status)}')
    page = TEMPLATE.replace("{{title}}", esc(cfg.get("title", root.name))).replace("{{meta}}", meta) \
        .replace("{{nav}}", nav).replace("{{body}}", body)
    (out / "index.html").write_text(page, encoding="utf-8")
    print(out / "index.html")
    if args.open:
        print((out / "index.html").as_uri())


TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{{title}} · ViralFactory replay</title>
<style>
:root{--bg:#f6f6f9;--card:#fff;--line:#16162a17;--text:#17171f;--mute:#6c6c7c;--acc:#f0307f;--ok:#11804a;--warn:#b26200;--bad:#c22}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:15px/1.55 Inter,system-ui,-apple-system,"PingFang SC","Microsoft YaHei",sans-serif}
header{padding:28px clamp(16px,4vw,48px) 18px;border-bottom:1px solid var(--line);background:#fff}
header h1{margin:0 0 4px;font-size:26px;letter-spacing:-.02em}header p{margin:0;color:var(--mute)}
.warn-share{margin-top:10px;font-size:13px;color:var(--warn)}
nav{position:sticky;top:0;z-index:5;display:flex;gap:6px;flex-wrap:wrap;padding:10px clamp(16px,4vw,48px);background:#f6f6f9e8;backdrop-filter:blur(8px);border-bottom:1px solid var(--line)}
nav a{font-size:13px;color:var(--text);text-decoration:none;padding:5px 12px;border:1px solid var(--line);border-radius:999px;background:#fff}
nav a span{color:var(--acc);font-weight:700;margin-right:6px}
main{max-width:1240px;margin:0 auto;padding:10px clamp(16px,4vw,48px) 80px}
section{padding-top:34px}.sh{display:flex;align-items:center;gap:12px;margin-bottom:14px}
.num{display:grid;place-items:center;width:30px;height:30px;border-radius:50%;background:var(--acc);color:#fff;font-weight:700}
h2{margin:0;font-size:22px}h2 small{color:var(--mute);font-weight:500;margin-left:6px}
.card{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:18px;margin-bottom:14px;box-shadow:0 1px 2px #16162a08}
.card h4{margin:0 0 10px;font-size:16px;display:flex;gap:10px;align-items:center}
.two{display:grid;grid-template-columns:1fr 1fr;gap:14px}.two .card{margin:0}
.row,.grid,.frames,.pair,.atts,.sheets{display:flex;gap:12px;flex-wrap:wrap}
.row{margin-top:14px}
figure{margin:0}figcaption{font-size:12px;color:var(--mute);margin-top:5px}figcaption span{color:var(--mute)}
img,video{display:block;max-width:100%;border-radius:10px;background:#000}
.wide{width:100%;max-height:520px;object-fit:contain}.sq{width:150px;height:150px;object-fit:cover;background:#eee}
.cast{background:#fff;border:1px solid var(--line);border-radius:14px;padding:10px}
.shot{width:150px}.shot img,.ph{width:150px;aspect-ratio:9/16;object-fit:cover;border-radius:10px;background:#ddd}
.shot.keep img{opacity:.5}
.sheet{width:420px;background:#e9e9ef}.frames figure{width:210px}.frame{width:100%;max-height:300px;object-fit:contain}
.tall{width:auto;height:auto;max-width:360px;max-height:300px}.pair figure{max-width:360px}
summary{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.label{font-size:12px;font-weight:600;color:var(--mute);text-transform:uppercase;letter-spacing:.06em;margin:12px 0 6px}
.att{border:1px dashed var(--line);border-radius:12px;padding:8px;max-width:380px}
details{margin-top:8px;font-size:13px}summary{cursor:pointer;color:var(--mute)}
.det{margin-top:6px}pre{white-space:pre-wrap;word-break:break-word;background:#f3f3f7;border-radius:8px;padding:10px;font:12.5px/1.5 "JetBrains Mono",ui-monospace,monospace;max-height:420px;overflow:auto}
code{font-family:"JetBrains Mono",ui-monospace,monospace;font-size:.9em}
.md-img{max-width:100%;max-height:420px;margin:6px 0;background:#eee}
.badge{font-size:12px;font-weight:600;padding:2px 10px;border-radius:999px;border:1px solid}
.badge.ok{color:var(--ok)}.badge.warn{color:var(--warn)}.badge.bad{color:var(--bad)}.badge.none{color:var(--mute)}
.missing{font-size:13px;color:var(--bad);border:1px dashed #c2222255;border-radius:10px;padding:8px 12px;margin:6px 0;background:#fff}
.log{margin-top:4px;font-size:13px;color:var(--mute)}.log h4{margin:8px 0 4px;font-size:13px}.log ul{margin:0;padding-left:18px}
.log .why{color:var(--mute)}.log .cmd{font-family:ui-monospace,monospace}
@media(max-width:800px){.two{grid-template-columns:1fr}.sheet{width:100%}}
</style></head><body>
<header><h1>{{title}}</h1><p>{{meta}}</p>
<p class="warn-share">This page shows the original brief, prompts and file names. Check it before sharing. · 本页包含原始需求、提示词和文件名，分享前请先检查。</p></header>
<nav>{{nav}}</nav>
<main>{{body}}</main>
</body></html>
"""

if __name__ == "__main__":
    main()
