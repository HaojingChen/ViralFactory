#!/usr/bin/env python3
"""vf: one command for ViralFactory, for people and for agents (`--json` on the read commands).

Two things come out of it: a video (an MP4, editable as a project), and a skill (a package
that makes that kind of video, to keep or to give to someone else).

  vf.py setup [--install] [--tts] [--study] [--agent claude|codex|agents]
                                            get this computer ready (Linux, macOS, Windows): checks
                                            ffmpeg, Node, a browser, fonts, the voice environment and
                                            the one that hears when each word is said (--study)
  vf.py skills [--json]                     the skills, built-in and yours: id, name, type, ratios, voice
  vf.py voices [--json]                     the preset voices
  vf.py new [DIR] --skill ID|DIR (--topic TEXT [--title T] | --script FILE | --recording FILE) [--media FILES…]
                [--ratio 9:16] [--speaker NAME] [--language English] [--style gold|navy|…]
                                            --language English: an English film (English voice, subtitles cut
                                            between words; the skill's English settings when it has them)
  vf.py new DIR --skill lyric-mv --song FILE (--lyrics FILE | --lrc FILE) [--title T --artist A] [--start S --end S]
                                            a lyric video of the user's song: timed shots, one per sung line
                                            (lyrics.py; check them with lyrics.py DIR --check)
                                            start a video with a skill (explainer skills; a recast
                                            starts from a reference video, see types/recast/README.md);
                                            --media: the user's own pictures and clips (files or folders),
                                            with or without a topic; without DIR the video goes in the
                                            studio's works/ (the web page's 我的作品, editor one click away)
  vf.py mine DIR [FILES…]                   the user's own pictures and clips in a project: add more, list
                                            them, one numbered sheet (media/mine/sheet.jpg); pick s03=mine:2
  vf.py reframe DIR NEW_DIR --ratio 16:9    the same film in another shape (landscape, portrait, square):
                                            nothing re-voiced, every shot drawn again for the new frame
  vf.py pictures DIR [--n 6] [--only s03,s05.2] [--provider auto|pexels|wikimedia] [--videos]
  vf.py pick DIR s01=3 s05.2=1 s07=mine:2   search and choose pictures (explainer.py pictures / pick);
                                            mine:N is the user's own picture or clip N (mine:N@S: from S s)
  vf.py review DIR s03=ok s05=cut:0.3,0.4 s07=alt:2 s09=search:"night city"
                                            a verdict on every picked picture, after looking at its shot;
                                            plan waits for them (alone: the picks and their verdicts)
  vf.py music DIR QUERY [--n 6]             music under a free licence; then vf.py music DIR --pick N
  vf.py plan DIR                            the creation plan to show the user before making: a still of
                                            every shot (DIR/plan/), storyboard sheets, plan.md, and a card
                                            in the editor's chat; make waits for the user's yes on it.
                                            It waits itself for the skill's checks and the picture verdicts
  vf.py apply-plan DIR [CARD] [--force]     the user's edits on the plan card (lines, deleted and merged
                                            shots, picture notes) into explainer.json; then plan again
  vf.py make DIR [--jobs 3] [--only s02,s05] [--no-export] [--yes]
                                            check, voice, render, write project.json, export final.mp4
                                            (needs the plan confirmed; --yes: the user asked to skip it);
                                            prints the text found cut, covered or out of frame (render/qa.json)
  vf.py qa DIR [--only s02,s05]             measure the text of shots drawn before that check
  vf.py status DIR [--json]                 where a project stands and what is missing
  vf.py publish DIR [--only post,covers,srt,audio]
                                            after export: the post's titles, description and tags (from the
                                            agent's DIR/publish.json), 3 covers, subtitles.srt, a version without
                                            music, in DIR/publish/ (scripts/publish.py)
  vf.py open DIR [--port 8770]              the editor for one project (preview, change shots, chat)

Filmed templates (照着拍: the user films, the template edits; scripts/shoot.py):

  vf.py shoot card REF [-o FILE.jpg] [--html FILE]
                                            the shooting card of a shoot-along skill (or of a project made
                                            with one: which shots are filmed): what to film, shot size,
                                            how the phone is held, seconds, action, tips
  vf.py shoot fit DIR [CLIPS…] [--skill REF] [--map FILE] [--order name|look] [--text ID=TEXT]…
                                            the user's clips into the template's shots (best stretch, speed
                                            0.8–1.5×, cuts on the music's beats, words as a layer on top):
                                            DIR/explainer.json and DIR/status.md; then vf.py make DIR
  vf.py shoot study VIDEO -o DIR [--sizes …] a reference's live-action form: camera support and moves, motion,
                                            the music's beats and the cuts on them, text layers
Reading faces (AI 看戏, the state-watch skill: a scene with a live panel of what the character feels):

  vf.py watch new DIR CLIP[@FROM-TO] … | check DIR | still DIR T … | make DIR | setup [--install]
                                            scripts/watch.py: follows the faces, draws the agent's reading
                                            (DIR/watch.json); see skills/state-watch/SKILL.md

  vf.py studio [STUDIO] [--port 8780]       the gallery: skills with examples, "make one", my works
                                            (default STUDIO: the last one served, else ~/.viralfactory/studio)

  vf.py skill show REF                      a skill's page (REF: an id or a folder)
  vf.py skill check DIR|ID                  what is wrong with a skill folder
  vf.py skill pack REF [-o FILE.zip] [--studio DIR] [--no-video]
                                            a package to give to someone (one .zip)
  vf.py skill install FILE.zip|DIR [--as ID] [--force] [--agent claude|codex|agents]
                                            add someone's skill to yours (checked first; it holds
                                            no code); --agent also lets that agent find it
  vf.py skill from-work DIR --id ID --name NAME [--tagline T] [--no-video]
                                            turn a finished video into a new skill: its look, voice
                                            and shot structure, with the video as its example

Making a new skill (from a reference video or a description; the steps: skills/MAKING.md):

  vf.py skill study VIDEO -o DIR            measure a reference video: cuts, frames per shot, how shots
                                            come in, rhythm, colours; with the study environment also
                                            speech, subtitles and titles, template frames (DIR/study.md)
  vf.py skill compare REF TRIAL -o DIR      a trial beside its reference: side by side and the differences
  vf.py skill look ID --from FILE|DIR       give your skill a look (a look file, or a project's tuned look)
  vf.py skill new ID --name NAME [--base REF] [--style S] [--speaker V] [--instruct T] [--ratio R] [--tagline T]
                                            a draft skill of yours, starting from the closest one
  vf.py use DIR --skill REF [--speaker V]   give a project that skill's look and voice (shots stay; the
                                            project's own theme and look stay when the skill has none)
  vf.py skill add-example REF DIR [--slug S] [--no-video] [--replace] [--showcase]
                                            a finished trial video becomes one of the skill's examples

The commands wrap explainer.py, project.py, editor.py and gallery.py; those stay the reference
for every option. Nothing here leaves the machine except picture searches (Pexels with
PEXELS_API_KEY_FILE, else Wikimedia Commons).
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import explainer as X  # noqa: E402
import skills as K     # noqa: E402
import voice as V      # noqa: E402

PY = sys.executable


def run(script: str, *args: str) -> int:
    return subprocess.call([PY, str(HERE / script), *args])


def skills() -> list[dict]:
    return [K.summary_row(s) for s in K.all_skills()]


def duration(path: Path) -> float | None:
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                            str(path)], capture_output=True, text=True, timeout=30)
        return round(float(r.stdout.strip()), 2)
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def use(root: Path, skill: str, speaker: str | None = None) -> int:
    """explainer.py use (the skill's style, voice, subtitles, look…), except that the project's own theme and look
    stay when the skill brings none (explainer.py would put the defaults in their place)."""
    f = root / "explainer.json"
    try:
        before = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        before = {}
    rc = run("explainer.py", "use", str(root), "--skill", skill, *(["--speaker", speaker] if speaker else []))
    if rc != 0:
        return rc
    exp = K.resolve(skill).get("explainer") or {}
    keep = [k for k in ("theme", "look") if before.get(k) and not exp.get(k)]
    if keep:
        doc = json.loads(f.read_text(encoding="utf-8"))
        for k in keep:
            doc[k] = before[k]
        X.save(root, doc)
        print(f"kept the project's own {' and '.join(keep)} (skill {skill} has none)")
    return rc


def status(root: Path) -> dict:
    st: dict = {"dir": str(root)}
    if (root / "explainer.json").is_file():
        doc = X.load(root)
        shots = doc.get("shots") or []
        st.update(type="explainer", title=doc.get("title", ""), template=doc.get("template"),
                  style=doc.get("style"), canvas=doc.get("canvas"), shots=len(shots),
                  voice=(doc.get("voice") or {}).get("speaker"))
        st["need_pictures"] = [k for k, _, _ in X.picture_slots(doc)]
        if doc.get("mine"):
            used = X.mine_used(doc)
            st["mine"] = len(doc["mine"])
            st["mine_unused"] = [m["n"] for m in doc["mine"] if m["n"] not in used]
        st["problems"] = X.check(root, doc) if shots else []
        st["credits"] = X.credits(doc)  # for the post's description
        try:
            proj = json.loads((root / "project.json").read_text(encoding="utf-8"))
            # while it is made, the timeline holds every shot (the plan's stills first): only the finished count
            st["built_shots"] = proj["live"]["done"] if proj.get("live") else len(proj["tracks"]["main"]["elements"])
        except (OSError, ValueError, KeyError):
            st["built_shots"] = 0
        if not shots:
            st["state"], st["next"] = "new", "write the script into explainer.json (see the skill's SKILL.md)"
        elif st["need_pictures"]:
            st["state"], st["next"] = "writing", f"vf.py pictures {root} then vf.py pick"
        elif st["problems"]:
            st["state"], st["next"] = "writing", "fix the problems listed, then vf.py plan"
        elif st["built_shots"] < len(shots):
            st["plan"] = X.plan_state(root, doc) if X.wants_plan(doc) else "not needed"
            if st["plan"] not in ("confirmed", "not needed", "open"):
                # what vf plan refuses on: the user's edits not in yet, the skill's checks, pictures without a verdict
                st["before_plan"] = X.plan_problems(root, doc)
            if X.pending_edits(root):
                st["state"], st["next"] = "writing", (f"the user edited shots on the plan card: vf.py apply-plan {root}, then "
                                                      f"vf.py plan {root} again")
            elif st.get("before_plan"):
                st["state"], st["next"] = "writing", f"fix what stops the plan (listed under before plan), then vf.py plan {root}"
            elif st["plan"] in ("confirmed", "not needed"):
                st["state"], st["next"] = "ready to make", f"vf.py make {root}"
            elif st["plan"] == "open":
                st["state"], st["next"] = "waiting for the user", "the plan card waits for the user's yes; then vf.py make"
            elif st["plan"] == "changes":
                st["state"], st["next"] = "writing", f"change what the user asked on the plan card, then vf.py plan {root} again"
            elif st["plan"] == "stale":
                st["state"], st["next"] = "writing", f"the lines changed after the user's yes: vf.py plan {root} again"
            else:
                st["state"], st["next"] = "ready to plan", f"vf.py plan {root}, show the user the storyboard, wait for their yes"
        else:
            st["state"], st["next"] = "made", f"vf.py open {root} to look and change"
            if X.pending_edits(root):     # the user edited the plan card after the film was made
                st["state"], st["next"] = "writing", (f"the user edited shots on the plan card: vf.py apply-plan {root}, then "
                                                      f"vf.py plan {root} again")
        try:    # the text of every shot as the render measured it (explainer.py QA)
            qa = json.loads((root / "render" / X.QA_FILE).read_text(encoding="utf-8"))
            st["qa"] = {"flagged": qa.get("flagged") or [], "unmeasured": qa.get("unmeasured") or [],
                        "shots": {k: [f["what"] for f in v] for k, v in (qa.get("shots") or {}).items()}}
            if st["qa"]["flagged"] and st["state"] == "made":
                st["next"] = (f"fix the text the check flagged (shorter words or another layout), then vf.py make {root} --only "
                              f"{','.join(st['qa']['flagged'])}; look at those shots before handing the film over")
        except (OSError, ValueError):
            pass
    elif (root / "viralfactory.json").is_file() or (root / "shots.json").is_file():
        st.update(type="recast", state="recast project",
                  next="follow the recast stages in types/recast/README.md (plan, confirm, generate, assemble)")
        try:
            proj = json.loads((root / "project.json").read_text(encoding="utf-8"))
            st["built_shots"] = len(proj["tracks"]["main"]["elements"])
        except (OSError, ValueError, KeyError):
            pass
    elif (root / "watch.json").is_file():
        st.update(type="watch", template="state-watch", state="made" if (root / "final.mp4").is_file() else "writing",
                  next=f"vf.py watch check {root}, then vf.py watch make {root} (skills/state-watch/SKILL.md)")
    else:
        sys.exit(f"error: {root} is not a ViralFactory project (no explainer.json, watch.json or shots.json)")
    fin = root / "final.mp4"
    if fin.exists():
        st["final"] = {"path": str(fin), "seconds": duration(fin)}
        try:
            if (root / "project.json").stat().st_mtime > fin.stat().st_mtime:
                st["final"]["stale"] = True      # changed in the editor after the last export
        except OSError:
            pass
        if st.get("type") == "watch":                # no project.json to publish from: final.mp4 is what to post
            return st
        import publish as PB
        st["final"]["publish"] = PB.state(root)      # none / done / stale: the package to post (vf.py publish)
    return st


def where_to_edit(root: Path) -> str:
    """How the user opens this video in the editor: from 我的作品 when it is in the studio, else vf open."""
    works = (K.studio_root() / "works").resolve()
    if works in root.resolve().parents:
        return ("edit: on the web page (vf.py studio, http://localhost:8780) it is in 我的作品; "
                "「在编辑器打开」 opens the editor (http://localhost:8770)")
    return f"edit: vf.py open {root}  (the editor at http://localhost:8770)"


def main() -> None:
    if sys.argv[1:2] == ["watch"]:       # scripts/watch.py has its own options and Python environment
        sys.exit(run("watch.py", *sys.argv[2:]))
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("setup"); a.add_argument("--install", action="store_true"); a.add_argument("--tts", action="store_true")
    a.add_argument("--study", action="store_true")
    a.add_argument("--agent", action="append", choices=["agents", "claude", "codex"]); a.add_argument("--copy", action="store_true")
    sub.add_parser("skills", aliases=["templates"]).add_argument("--json", action="store_true")
    sub.add_parser("voices").add_argument("--json", action="store_true")
    a = sub.add_parser("new"); a.add_argument("dir", nargs="?", help="the project folder (default: a new one in the studio's works/, shown in 我的作品)")
    a.add_argument("--skill", "--template", dest="skill", required=True, help="a skill id or a skill folder")
    g = a.add_mutually_exclusive_group(); g.add_argument("--topic"); g.add_argument("--script")
    g.add_argument("--recording", help="your own voice (audio or video) as the narration")
    a.add_argument("--media", nargs="+", help="your own pictures and clips (files or folders) for the shots")
    a.add_argument("--title"); a.add_argument("--ratio"); a.add_argument("--speaker")
    a.add_argument("--language", help="the film's language: Chinese (default) or English")
    a.add_argument("--style", help="another look than the skill's own, e.g. gold (黑金), navy (科技蓝), or a deep-dive theme: "
                   "hand (手写), terminal (终端绿), dossier (档案), ink (水墨), glass (玻璃紫), graphite (石墨), lime (荧光绿), "
                   "night (夜色插画), pixel (像素), chalk (黑板)")
    a.add_argument("--song", help="a lyric video: the user's song (then --lyrics FILE or --lrc FILE; lyrics.py)")
    a.add_argument("--lyrics"); a.add_argument("--lrc"); a.add_argument("--artist")
    a.add_argument("--start", help="seconds of the song where the film starts"); a.add_argument("--end")
    a = sub.add_parser("mine"); a.add_argument("dir"); a.add_argument("files", nargs="*")
    a = sub.add_parser("reframe"); a.add_argument("dir"); a.add_argument("to_dir"); a.add_argument("--ratio", required=True)
    a = sub.add_parser("pictures"); a.add_argument("dir"); a.add_argument("--n", default="6")
    a.add_argument("--only"); a.add_argument("--provider", default="auto")
    a.add_argument("--videos", action="store_true", help="moving clips for a shot's own picture")
    a = sub.add_parser("pick"); a.add_argument("dir"); a.add_argument("picks", nargs="+")
    a = sub.add_parser("review", help="a verdict per picked picture: s03=ok s05=alt:2 s07=search:WORDS s09=cut:0.3,0.4")
    a.add_argument("dir"); a.add_argument("verdicts", nargs="*")
    a = sub.add_parser("apply-plan", help="the user's edits on the plan card into explainer.json")
    a.add_argument("dir"); a.add_argument("card", nargs="?"); a.add_argument("--force", action="store_true")
    a = sub.add_parser("qa", help="measure the text of shots drawn before the check (render/qa.json)")
    a.add_argument("dir"); a.add_argument("--only")
    a = sub.add_parser("music"); a.add_argument("dir"); a.add_argument("query", nargs="?")
    a.add_argument("--n", default="6"); a.add_argument("--pick")
    a = sub.add_parser("plan", help="the storyboard to show the user before making: a still per shot, the sheets, a card")
    a.add_argument("dir"); a.add_argument("--draft", action="store_true", help="no card yet: for the fresh viewer's review first")
    a = sub.add_parser("make"); a.add_argument("dir"); a.add_argument("--jobs", default="3")
    a.add_argument("--only"); a.add_argument("--no-export", action="store_true")
    a.add_argument("--yes", action="store_true", help="make without a confirmed plan: only when the user asked to skip it (你定 / 不用问我 / 直接做)")
    a = sub.add_parser("status"); a.add_argument("dir"); a.add_argument("--json", action="store_true")
    a = sub.add_parser("publish", help="after export: titles, covers, subtitles.srt, a version without music (DIR/publish/)")
    a.add_argument("dir"); a.add_argument("--only")
    a = sub.add_parser("open"); a.add_argument("dir"); a.add_argument("--port", default="8770")
    a = sub.add_parser("studio"); a.add_argument("studio", nargs="?", help="default: the last studio served, else ~/.viralfactory/studio")
    a.add_argument("--port", default="8780"); a.add_argument("--editor-port", default="8770")
    sk = sub.add_parser("skill").add_subparsers(dest="action", required=True)
    sk.add_parser("show").add_argument("ref")
    sk.add_parser("check").add_argument("dir")
    a = sk.add_parser("pack"); a.add_argument("ref"); a.add_argument("-o", "--out"); a.add_argument("--studio")
    a.add_argument("--no-video", action="store_true")
    a = sk.add_parser("install"); a.add_argument("src"); a.add_argument("--as", dest="as_id")
    a.add_argument("--force", action="store_true"); a.add_argument("--agent", action="append", choices=sorted(K.AGENT_DIRS))
    a = sk.add_parser("from-work"); a.add_argument("dir"); a.add_argument("--id", required=True)
    a.add_argument("--name", required=True); a.add_argument("--tagline", default=""); a.add_argument("--summary", default="")
    a.add_argument("--no-video", action="store_true")
    a = sk.add_parser("study"); a.add_argument("video"); a.add_argument("-o", "--out", required=True)
    a.add_argument("--threshold", default="0.3"); a.add_argument("--no-media", action="store_true")
    a = sk.add_parser("new"); a.add_argument("id"); a.add_argument("--name", required=True); a.add_argument("--base")
    for o in ("--tagline", "--summary", "--style", "--speaker", "--instruct", "--made-from", "--look"):
        a.add_argument(o)
    a.add_argument("--ratio", action="append")
    a = sk.add_parser("look"); a.add_argument("ref"); a.add_argument("--from", dest="src", required=True)
    a = sk.add_parser("compare"); a.add_argument("reference"); a.add_argument("trial"); a.add_argument("-o", "--out", required=True)
    a.add_argument("--no-media", action="store_true")
    a = sk.add_parser("add-example"); a.add_argument("ref"); a.add_argument("dir"); a.add_argument("--slug")
    a.add_argument("--no-video", action="store_true"); a.add_argument("--replace", action="store_true")
    a.add_argument("--showcase", action="store_true")
    a = sub.add_parser("use"); a.add_argument("dir"); a.add_argument("--skill", required=True); a.add_argument("--speaker")
    sh = sub.add_parser("shoot").add_subparsers(dest="action", required=True)
    a = sh.add_parser("card"); a.add_argument("ref"); a.add_argument("-o", "--out"); a.add_argument("--html")
    a = sh.add_parser("fit"); a.add_argument("dir"); a.add_argument("clips", nargs="*"); a.add_argument("--skill")
    a.add_argument("--map"); a.add_argument("--order", default="name"); a.add_argument("--text", action="append", default=[])
    a.add_argument("--title"); a.add_argument("--credits")
    a = sh.add_parser("study"); a.add_argument("video"); a.add_argument("-o", "--out", required=True); a.add_argument("--sizes")
    args = p.parse_args()

    if args.cmd == "setup":
        sys.exit(run("setup.py", *(["--install"] if args.install else []), *(["--tts"] if args.tts else []),
                     *(["--study"] if args.study else []),
                     *[x for g in (args.agent or []) for x in ("--agent", g)], *(["--copy"] if args.copy else [])))
    if args.cmd in ("skills", "templates"):
        ts = skills()
        if args.json:
            print(json.dumps(ts, ensure_ascii=False, indent=1))
        else:
            for t in ts:
                mine = "" if t["origin"] == "built-in" else "  (yours)"
                print(f"{t['id']:16} {t['name']:8} {t['type']:9} {'/'.join(t['ratios']):11} {t['tagline']}{mine}")
        return
    if args.cmd == "skill":
        a = args.action
        if a == "show":
            sys.exit(run("skills.py", "show", args.ref))
        if a == "check":
            sys.exit(run("skills.py", "check", args.dir))
        if a == "pack":
            sys.exit(run("skills.py", "pack", args.ref, *(["-o", args.out] if args.out else []),
                         *(["--studio", args.studio] if args.studio else []), *(["--no-video"] if args.no_video else [])))
        if a == "install":
            sys.exit(run("skills.py", "install", args.src, *(["--as", args.as_id] if args.as_id else []),
                         *(["--force"] if args.force else []), *[x for g in (args.agent or []) for x in ("--agent", g)]))
        if a == "from-work":
            sys.exit(run("skills.py", "from-work", str(Path(args.dir).resolve()), "--id", args.id, "--name", args.name,
                         "--tagline", args.tagline, "--summary", args.summary, *(["--no-video"] if args.no_video else [])))
        if a == "study":
            sys.exit(run("skills.py", "study", args.video, "-o", args.out, "--threshold", args.threshold,
                         *(["--no-media"] if args.no_media else [])))
        if a == "look":
            sys.exit(run("skills.py", "look", args.ref, "--from", args.src))
        if a == "compare":
            sys.exit(run("skills.py", "compare", args.reference, args.trial, "-o", args.out,
                         *(["--no-media"] if args.no_media else [])))
        if a == "new":
            opt = [x for o in ("tagline", "summary", "style", "speaker", "instruct", "made_from", "look") if getattr(args, o)
                   for x in (f"--{o.replace('_', '-')}", getattr(args, o))]
            sys.exit(run("skills.py", "new", args.id, "--name", args.name, *(["--base", args.base] if args.base else []),
                         *opt, *[x for r in (args.ratio or []) for x in ("--ratio", r)]))
        if a == "add-example":
            sys.exit(run("skills.py", "add-example", args.ref, str(Path(args.dir).resolve()),
                         *(["--slug", args.slug] if args.slug else []), *(["--no-video"] if args.no_video else []),
                         *(["--replace"] if args.replace else []), *(["--showcase"] if args.showcase else [])))
    if args.cmd == "voices":
        vs = [{"speaker": n, "about": d, "language": lang} for n, d, lang in V.SPEAKERS]
        if args.json:
            print(json.dumps(vs, ensure_ascii=False, indent=1))
        else:
            for v in vs:
                print(f"{v['speaker']:10} {v['about']}")
        return
    if args.cmd == "shoot":       # filmed templates: scripts/shoot.py
        a = args.action
        if a == "card":
            sys.exit(run("shoot.py", "card", args.ref, *(["-o", args.out] if args.out else []),
                         *(["--html", args.html] if args.html else [])))
        if a == "fit":
            sys.exit(run("shoot.py", "fit", args.dir, *args.clips, *(["--skill", args.skill] if args.skill else []),
                         *(["--map", args.map] if args.map else []), "--order", args.order,
                         *[x for t in args.text for x in ("--text", t)], *(["--title", args.title] if args.title else []),
                         *(["--credits", args.credits] if args.credits else [])))
        if a == "study":
            sys.exit(run("shoot.py", "study", args.video, "-o", args.out, *(["--sizes", args.sizes] if args.sizes else [])))
    if args.cmd == "studio":
        sd = Path(args.studio).expanduser().resolve() if args.studio else K.studio_root()
        sd.mkdir(parents=True, exist_ok=True)
        K.remember_studio(sd)
        print(f"studio: {sd}  (web page http://localhost:{args.port}; the editor opens on {args.editor_port})", flush=True)
        sys.exit(run("gallery.py", "serve", str(sd), "--port", args.port, "--editor-port", args.editor_port))

    if args.cmd == "new" and not args.dir:
        args.dir = str(K.new_work_dir())
    root = Path(args.dir).resolve()
    if args.cmd == "use":
        sys.exit(use(root, args.skill, args.speaker))
    if args.cmd == "new":
        t = K.resolve(args.skill)
        if t.get("type", "explainer") != "explainer":
            sys.exit(f"error: {t['name']} starts from a reference video, not a topic; see types/recast/README.md")
        if not (args.topic or args.script or args.recording or args.media or args.song):
            sys.exit("error: give --topic, --script, --recording, --media (your own pictures and clips) or --song")
        if args.song and not (args.lyrics or args.lrc):
            sys.exit("error: a song needs its lyrics: --lyrics FILE (one sung line per line) or --lrc FILE")
        cmd = ["new", str(root), "--skill", t["dir"]]
        if args.topic:
            cmd += ["--topic", args.topic] + (["--title", args.title] if args.title else [])
        elif args.recording:
            cmd += ["--recording", str(Path(args.recording).resolve())] + (["--title", args.title] if args.title else [])
        elif args.script:
            cmd += ["--script", args.script]
        elif args.title:
            cmd += ["--title", args.title]
        if args.media:
            cmd += ["--media", *[str(Path(x).resolve()) for x in args.media]]
        cmd += (["--ratio", args.ratio] if args.ratio else []) + (["--speaker", args.speaker] if args.speaker else [])
        cmd += ["--language", args.language] if args.language else []
        cmd += ["--style", args.style] if args.style else []
        rc = run("explainer.py", *cmd)
        if rc == 0 and args.song:      # a lyric video: the song and its lyrics into timed shots
            rc = run("lyrics.py", str(root), "--song", str(Path(args.song).resolve()),
                     *(["--lyrics", str(Path(args.lyrics).resolve())] if args.lyrics else ["--lrc", str(Path(args.lrc).resolve())]),
                     *(["--title", args.title] if args.title else []), *(["--artist", args.artist] if args.artist else []),
                     *(["--start", args.start] if args.start else []), *(["--end", args.end] if args.end else []))
        if rc == 0:
            print(f"project: {root}")
            print(f"next: write the script following {Path(t['dir']) / 'SKILL.md'}, then vf.py pictures / pick / make")
        sys.exit(rc)
    if args.cmd == "mine":
        sys.exit(run("explainer.py", "mine", str(root), *[str(Path(x).resolve()) for x in args.files]))
    if args.cmd == "reframe":
        sys.exit(run("explainer.py", "reframe", str(root), str(Path(args.to_dir).resolve()), "--ratio", args.ratio))
    if args.cmd == "pictures":
        sys.exit(run("explainer.py", "pictures", str(root), "--n", args.n, "--provider", args.provider,
                     *(["--only", args.only] if args.only else []), *(["--videos"] if args.videos else [])))
    if args.cmd == "pick":
        sys.exit(run("explainer.py", "pick", str(root), *args.picks))
    if args.cmd == "music":
        sys.exit(run("explainer.py", "music", str(root), *([args.query] if args.query else []), "--n", args.n,
                     *(["--pick", args.pick] if args.pick else [])))
    if args.cmd == "review":
        sys.exit(run("explainer.py", "review", str(root), *args.verdicts))
    if args.cmd == "apply-plan":
        sys.exit(run("explainer.py", "apply-plan", str(root), *([args.card] if args.card else []), *(["--force"] if args.force else [])))
    if args.cmd == "qa":
        sys.exit(run("explainer.py", "qa", str(root), *(["--only", args.only] if args.only else [])))
    if args.cmd == "plan":
        sys.exit(run("explainer.py", "plan", str(root), *(["--draft"] if args.draft else [])))
    if args.cmd == "make":
        if (root / "explainer.json").is_file() and not (args.yes or args.only or (root / "final.mp4").is_file()) \
                and X.wants_plan(X.load(root)):
            st = X.plan_state(root, X.load(root))
            if st != "confirmed":
                sys.exit({"none": f"error: no plan yet. Run `vf.py plan {root}`, show the user the storyboard and wait for "
                                  "their yes (`--yes` only if the user asked to skip the plan)",
                          "open": "error: the plan is waiting for the user's yes (the card in the editor, or yes in words: "
                                  "card.py decide DIR ID --action confirm)",
                          "changes": (f"error: the user edited shots on the plan card: `vf.py apply-plan {root}`, then `vf.py plan "
                                      f"{root}` again and wait for a new yes") if X.pending_edits(root) else
                                     f"error: the user asked for changes on the plan: make them, then `vf.py plan {root}` again",
                          "stale": f"error: the shots or lines changed after the user's yes: `vf.py plan {root}` again and wait "
                                   "for a new yes"}
                         .get(st, f"error: the plan is {st}"))
        vo = (json.loads((root / "explainer.json").read_text(encoding="utf-8")).get("voice") or {}) if (root / "explainer.json").exists() else {}
        recorded = vo.get("mode") == "recording" or vo.get("off") is True     # the user's own voice, or none at all
        if not recorded and not (os.environ.get("VF_TTS_PYTHON") or os.environ.get("VF_TTS_CMD") or V.default_tts_python().is_file()):
            print("note: no voice environment yet; run `vf.py setup --install --tts` first", file=sys.stderr)
        rc = run("explainer.py", "build", str(root), "--jobs", args.jobs, *(["--only", args.only] if args.only else []))
        if rc == 0 and not args.no_export:
            rc = run("project.py", "export", str(root), "-o", str(root / "final.mp4"))
        if rc == 0 and (root / "explainer.json").is_file():
            try:
                X.write_cite(root, X.load(root))
            except (OSError, ValueError, KeyError) as e:
                print(f"note: cite.md not written: {e}", file=sys.stderr)
        if rc == 0 and (root / "render" / X.QA_FILE).is_file():
            try:     # the words on screen, as the render measured them: what to fix before handing over
                print(X.qa_summary(json.loads((root / "render" / X.QA_FILE).read_text(encoding="utf-8"))).replace("DIR", str(root)))
            except (OSError, ValueError, KeyError):
                pass
        if rc == 0 and not args.no_export and (root / "explainer.json").is_file():
            run("finished.py", str(root))       # the film itself, decoded once: a black or stuck stretch, a flash, a silence
        if rc == 0:
            print(where_to_edit(root))
        sys.exit(rc)
    if args.cmd == "publish":
        sys.exit(run("publish.py", str(root), *(["--only", args.only] if args.only else [])))
    if args.cmd == "status":
        st = status(root)
        if args.json:
            print(json.dumps(st, ensure_ascii=False, indent=1))
            return
        print(f"{st.get('title') or root.name}  [{st['type']}]  {st['state']}")
        if st.get("shots") is not None:
            print(f"  shots {st['shots']}, built {st.get('built_shots', 0)}, voice {st.get('voice')}, style {st.get('style')}")
        for k in ("need_pictures", "problems"):
            if st.get(k):
                print(f"  {k.replace('_', ' ')}: {', '.join(st[k])}")
        if st.get("before_plan"):
            print("  before plan:\n    " + "\n    ".join(st["before_plan"]))
        if (st.get("qa") or {}).get("flagged"):
            print(f"  text to fix ({len(st['qa']['flagged'])} shots, render/qa.json):")
            for sid in st["qa"]["flagged"]:
                print(f"    {sid}: " + "; ".join(st["qa"]["shots"].get(sid, [])[:3]))
        if st.get("mine"):
            left = st["mine_unused"]
            print(f"  the user's pictures and clips: {st['mine']}" + (f"; not in a shot yet: {', '.join(map(str, left))}"
                                                                    " (media/mine/sheet.jpg)" if left else ", all in shots"))
        if st.get("final"):
            f = st["final"]
            print(f"  final.mp4 {f['seconds']} s{' (project.json changed after it; export again if those edits should be in it)' if f.get('stale') else ''}")
            if "publish" in f:
                print({"done": f"  publish: {root / 'publish'} (titles, covers, subtitles, no-music version)",
                       "stale": f"  publish: final.mp4 changed since; vf.py publish {root} again"}.get(
                    f.get("publish"), f"  publish: when the film is right, vf.py publish {root} (titles, covers, subtitles, no-music version)"))
        if st.get("credits"):
            print("  credits (put them in the post's description):\n    " + "\n    ".join(st["credits"]))
        print(f"  next: {st['next']}")
        return
    if args.cmd == "open":
        sys.exit(run("editor.py", str(root), "--port", args.port))


if __name__ == "__main__":
    main()
