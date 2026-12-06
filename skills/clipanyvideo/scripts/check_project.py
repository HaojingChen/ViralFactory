#!/usr/bin/env python3
"""Deterministic contract check for a ClipAnyVideo project.

  check_project.py prep     before the confirmation pack goes to the user
  check_project.py final    before delivery

Run it from the project folder (or pass --project). It reads the plan, so it checks
what this model and strategy need and nothing a different model would need. It checks
files, frame counts, the plan's arithmetic, prompts against the inputs really sent,
the agreement, and that every review ends in a verdict. It cannot judge how anything
looks: that is your review. Exit code 1 means at least one FAIL.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from fractions import Fraction
from pathlib import Path

from _media import need, probe
from agreement import SCHEMA as AGREEMENT_SCHEMA, raw_hashes, within_any
from models import RANK, project_profile, slots_for
from plan import CARRIER_DIR, check_plan

PASS = ("pass", "accepted-with-issues")
CREDENTIAL = re.compile(r"sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}|Bearer\s+[A-Za-z0-9._-]{16,}")
REQUEST_SCHEMA = "clipanyvideo/request/v1"
fails = 0
warns = 0


def ok(msg: str) -> None:
    print(f"OK    {msg}")


def fail(msg: str) -> None:
    global fails
    fails += 1
    print(f"FAIL  {msg}")


def warn(msg: str) -> None:
    global warns
    warns += 1
    print(f"WARN  {msg}")


def verdict(md: Path) -> str:
    """The first line under the last '### Result' heading, lower-cased."""
    parts = re.split(r"^###\s+Result\s*$", md.read_text(encoding="utf-8"), flags=re.M)
    if len(parts) < 2:
        return ""
    for raw in parts[-1].splitlines():
        s = raw.strip().lstrip("-* ").strip()
        if s.startswith("#"):
            break
        if s:
            return s.lower()
    return ""


def info_of(path: Path) -> dict | None:
    try:
        return probe(path, count_frames=True)
    except SystemExit:
        return None


def trace_events(root: Path) -> list[dict]:
    f = root / ".trace" / "events.jsonl"
    if not f.exists():
        return []
    return [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]


def shot_files(root: Path, shots: dict) -> None:
    before = fails
    for s in shots["shots"]:
        sid, action = s["id"], s.get("action", "replace")
        clip = root / "shots" / f"{sid}.mp4"
        info = info_of(clip) if clip.exists() else None
        if not info:
            fail(f"shots/{sid}.mp4 missing or unreadable")
        elif info["frames"] != s["frames"]:
            fail(f"shots/{sid}.mp4 has {info['frames']} frames, shots.json says {s['frames']}")
        if action not in ("replace", "still", "keep"):
            fail(f"{sid}: action '{action}' is not replace, still or keep")
        elif action == "keep" and not s.get("note"):
            warn(f"{sid} is kept as original but has no note saying why")
        elif action != "keep" and not s.get("characters"):
            fail(f"{sid}: shots.json lists no characters for a replaced shot")
    if fails == before:
        replaced = sum(1 for s in shots["shots"] if s.get("action", "replace") != "keep")
        ok(f"{len(shots['shots'])} shots cut and counted ({replaced} replaced) at {shots['fps']} fps")


def check_prep(root: Path, cfg: dict, shots: dict) -> None:
    brief = root / "brief.md"
    (ok if brief.exists() and brief.read_text(encoding="utf-8").strip() else fail)("brief.md holds the user's request")

    profile, strategy = project_profile(root)
    st, ch = profile["strategies"][strategy], profile["channel"]
    worst = max(RANK.get(st.get("status"), 3), RANK.get(ch.get("status"), 3))
    evidence = next(k for k, v in RANK.items() if v == worst)
    line = f"{profile['name']} via {ch['id']}, strategy {strategy} [{evidence}]"
    events = trace_events(root)
    if evidence == "tested":
        ok(line)
    elif (root / "review" / "probe.md").exists() and verdict(root / "review" / "probe.md").startswith(PASS):
        ok(line + "; probe passed (review/probe.md)")
    elif any(e.get("type") == "decision" and e.get("key") == "probe" for e in events):
        warn(line + "; no probe, by a recorded decision")
    else:
        fail(line + ": this combination has not been run by this skill. Probe it on one short window first and record what "
             "you saw in review/probe.md, ending in a verdict (references/models.md), or record the user's decision to skip: "
             "trace.py decision probe skipped \"why\"")

    shot_files(root, shots)
    if not (root / "plan.json").exists():
        fail("plan.json missing (plan.py windows, fill, check)")
        return
    plan, problems, warnings = check_plan(root)
    for x in problems:
        fail("plan: " + x if not x.startswith("plan: ") else x)
    for x in warnings:
        warn(x)
    by_id = {s["id"]: s for s in shots["shots"]}
    fps = Fraction(shots["fps"])
    takes_text = (profile.get("prompt") or {}).get("max_chars") != 0
    seen_images: dict[str, str] = {}
    reviewed: set[Path] = set()
    for w in plan["windows"]:
        frames = sum(by_id[i]["frames"] for i in w["shots"] if i in by_id)
        for inp in w.get("inputs") or []:
            role, path = inp.get("role"), root / str(inp.get("path"))
            if role in CARRIER_DIR and path.exists():
                got = info_of(path)
                if not got:
                    fail(f"{inp['path']} is unreadable")
                elif got["frames"] != frames or got["fps"] != fps:
                    fail(f"{inp['path']} has {got['frames']} frames at {got['fps']} fps; window {w['id']} is {frames} frames at {fps} fps. "
                         "A carrier must match its window frame for frame (conform.py join)")
            if role == "anchor" and path.exists():
                if not inp.get("original"):   # an original still of a kept shot was not generated: no prompt to record
                    seen_images[inp["path"]] = "guides"
                rv = root / "review" / "guides" / f"{inp.get('shot')}.md"
                if rv in reviewed:
                    continue
                reviewed.add(rv)
                if not rv.exists():
                    fail(f"review/guides/{inp.get('shot')}.md missing (the review of this shot's anchors)")
                elif not verdict(rv).startswith(PASS):
                    fail(f"review/guides/{inp.get('shot')}.md last verdict is '{verdict(rv) or 'none'}', not pass")
            if role == "identity" and path.exists():
                seen_images[inp["path"]] = "sheets"
        if takes_text and not (root / (w.get("prompt") or f"prompts/video/{w['id']}.md")).is_file():
            fail(f"{w.get('prompt')} missing (the exact prompt for window {w['id']}; `plan.py labels {w['id']}` shows how to name the inputs)")
    for path, kind in sorted(seen_images.items()):
        record = root / "prompts" / kind / f"{Path(path).stem}.md"
        if not record.exists():
            fail(f"{record.relative_to(root)} missing (the exact prompt that made {path})")
    if any(k == "sheets" for k in seen_images.values()):
        rv = root / "review" / "sheets.md"
        if not rv.exists():
            fail("review/sheets.md missing (the review of the character sheets against the user's pictures)")
        elif not verdict(rv).startswith(PASS):
            fail(f"review/sheets.md last verdict is '{verdict(rv) or 'none'}', not pass")
    for s in shots["shots"]:
        if s.get("action") == "still":
            g = root / "review" / "guides" / f"{s['id']}.md"
            if not g.exists() or not verdict(g).startswith(PASS):
                fail(f"{s['id']} is held as a still: review/guides/{s['id']}.md must end in a pass for the picture that is held")
    if not problems:
        ok(f"plan: {len(plan['windows'])} windows fit {profile['name']} ({strategy})")

    cj = root / "review" / "cuts" / "cuts.json"
    prep_md = root / "review" / "prep.md"
    prep_text = prep_md.read_text(encoding="utf-8") if prep_md.exists() else ""
    if not cj.exists():
        fail("review/cuts/cuts.json missing (run scripts/audit.py cuts after splitting the shots)")
    else:
        cuts = json.loads(cj.read_text(encoding="utf-8"))
        open_points = [p for p in cuts.get("points", []) if p.get("look")]
        if open_points and not re.search(r"(?im)^#+.*(switch points|切换点)", prep_text):
            fail(f"{len(open_points)} switch points need a decision; list them under a 'Switch points' heading in review/prep.md")
        else:
            ok(f"switch points checked ({len(cuts.get('points', []))}, {len(open_points)} needing a decision)")
        acts = {s["id"]: s.get("action", "replace") for s in shots["shots"]}
        for s in cuts.get("shots", []):
            if s.get("still") and acts.get(s["id"]) == "replace":
                warn(f"{s['id']}: the source picture never moves; consider \"action\": \"still\"")
    if not re.search(r"(?im)^#+.*(keep and remove|保留与去除)", prep_text):
        fail("review/prep.md has no 'Keep and remove' list: per new character, the identity features that must show and "
             "every trait of the original that must go")
    if not re.search(r"(?im)^#+.*(wardrobe|服装表)", prep_text):
        fail("review/prep.md has no 'Wardrobe' table: each new character's outfit per scene")

    used = {c for s in shots["shots"] if s.get("action", "replace") != "keep" for c in s.get("characters", [])}
    known = {c["id"] for c in cfg.get("cast", [])}
    for c in sorted(known - used):
        warn(f"cast {c} appears in no replaced shot")
    if used - known:
        fail(f"shots.json uses cast ids not in clipanyvideo.json: {', '.join(sorted(used - known))}")
    (ok if (root / "review" / "confirm.md").exists() else fail)("review/confirm.md (the confirmation pack)")


def check_final(root: Path, cfg: dict, shots: dict) -> None:
    events = trace_events(root)
    if any(e.get("type") == "decision" and e.get("stage") == "S5_confirm" for e in events):
        ok("user confirmation recorded in the run log")
    else:
        fail("no S5_confirm decision in the run log (record the user's confirmation)")
    agreement = None
    af = root / "agreement.json"
    if not af.exists():
        fail("agreement.json missing (what the user confirmed: service, inputs, cap)")
    else:
        agreement = json.loads(af.read_text(encoding="utf-8"))
        if agreement.get("schema") != AGREEMENT_SCHEMA:
            fail(f"agreement.json has schema {agreement.get('schema')!r}; write it with agreement.py")
            agreement = None
        else:
            spent, cap = float(cfg.get("budget", {}).get("spent") or 0), float(agreement.get("cap", 0))
            (fail if spent > cap + 1e-9 else ok)(f"spent {spent:g} of the agreed {cap:g} {agreement.get('currency', '')}".rstrip())

    plan = json.loads((root / "plan.json").read_text(encoding="utf-8")) if (root / "plan.json").exists() else None
    if plan is None:
        fail("plan.json missing")
    window_of: dict[str, str] = {}
    raw = raw_hashes(root) if agreement else {}
    unsettled = 0
    for w in (plan or {}).get("windows", []):
        for sid in w["shots"]:
            window_of[sid] = w["id"]
        requests = sorted((root / "gen" / w["id"]).glob("*/request.json"))
        done = 0
        for f in requests:
            text = f.read_text(encoding="utf-8")
            name = str(f.parent.relative_to(root))
            for extra in (f, f.parent / "wire.json"):
                if extra.exists() and CREDENTIAL.search(extra.read_text(encoding="utf-8", errors="replace")):
                    fail(f"{extra.relative_to(root)} looks like it contains a credential")
            req = json.loads(text)
            if req.get("schema") != REQUEST_SCHEMA:
                fail(f"{name}/request.json was not written by run.py (schema {req.get('schema')!r})")
                continue
            state = req.get("state")
            if state in ("submitting", "submitted", "submit-unknown"):
                fail(f"{name} is still '{state}': find out what happened to it (run.py wait / reset / settle) before delivery")
            if state == "done":
                done += 1
                if not (root / (req.get("output") or {}).get("path", "?")).exists():
                    fail(f"{name} finished but its output file is missing (run.py collect)")
            if state != "prepared" and agreement:
                for x in within_any(req, root, agreement, cfg, with_cost=False, raw=raw):
                    fail(f"{name} was sent outside the agreement: {x}")
            if state in ("done", "failed") and req.get("charged") and not req.get("settled") \
                    and (req.get("channel_profile") or {}).get("kind") != "local":
                unsettled += 1
        if not done and any(s.get("action", "replace") == "replace" for s in shots["shots"] if s["id"] in w["shots"]):
            fail(f"window {w['id']} has no finished request in gen/{w['id']}/")
    if unsettled:
        warn(f"{unsettled} paid request(s) still carry the estimate: compare with the service's bill and `run.py settle`")

    total = 0
    for s in shots["shots"]:
        sid, action = s["id"], s.get("action", "replace")
        total += s["frames"]
        if action == "keep":
            continue
        clip = root / "final-shots" / f"{sid}.mp4"
        info = info_of(clip) if clip.exists() else None
        if not info:
            fail(f"final-shots/{sid}.mp4 missing")
        elif info["frames"] != s["frames"]:
            fail(f"final-shots/{sid}.mp4 has {info['frames']} frames, needs {s['frames']}")
        if action == "still":
            rv = root / "review" / "guides" / f"{sid}.md"
        else:
            rv = root / "review" / f"{sid}.md"
            if not rv.exists() and sid in window_of:
                rv = root / "review" / f"{window_of[sid]}.md"
        if not rv.exists():
            fail(f"no review for {sid}: review/{sid}.md, or review/{window_of.get(sid, '<window>')}.md covering it")
            continue
        text = rv.read_text(encoding="utf-8")
        where = str(rv.relative_to(root))
        if action == "replace" and "likeness" not in text:
            fail(f"{where} embeds no likeness rows (frames.py likeness against the user's picture)")
        elif action == "replace" and rv.stem != sid and sid not in text:
            fail(f"{where} never mentions {sid}: a window's review states what was checked in each of its shots")
        elif not verdict(rv).startswith(PASS):
            fail(f"{where} last verdict is '{verdict(rv) or 'none'}'")
        elif verdict(rv).startswith("accepted-with-issues"):
            warn(f"{sid} accepted with issues ({where}); name them in the handoff")

    final = root / "final.mp4"
    info = info_of(final) if final.exists() else None
    if not info:
        fail("final.mp4 missing")
    else:
        before = fails
        if info["frames"] != total:
            fail(f"final.mp4 has {info['frames']} frames, the shots add up to {total}")
        if info["fps"] != Fraction(shots["fps"]):
            fail(f"final.mp4 runs at {info['fps']} fps, source at {shots['fps']}")
        source = info_of(root / str(shots.get("source", "")))
        if not info["has_audio"] and source and not source["has_audio"]:
            pass                                  # a silent source gives a silent result
        elif not info["has_audio"]:
            fail("final.mp4 has no audio track")
        elif info["audio_duration"] < info["duration"] - 2 / float(info["fps"]):
            fail(f"final.mp4 audio lasts {info['audio_duration']:.3f}s, the picture {info['duration']:.3f}s")
        if fails == before:
            ok(f"final.mp4: {info['frames']} frames, {info['width']}x{info['height']}, "
               + ("with audio" if info["has_audio"] else "silent like the source"))
    # dissolves: every one where a kept shot meets a replaced one needs a decision before the join
    made = lambda s: s.get("action", "replace") != "keep"  # noqa: E731
    trans = {t.get("cut"): t for t in shots.get("transitions") or []}
    open_ = [t for t in trans.values() if str(t.get("skip", "")).startswith("not decided")]
    if open_:
        fail(f"{len(open_)} transition(s) in shots.json are not decided (cut {', '.join(str(t['cut']) for t in open_[:8])}"
             f"{', ...' if len(open_) > 8 else ''}): look at each strip, then delete the skip line to rebuild the mix or say why not")
    cj = root / "review" / "cuts" / "cuts.json"
    if cj.exists():
        soft = {p["frame"] for p in json.loads(cj.read_text(encoding="utf-8")).get("points", []) if p.get("dissolve")}
        missing = [b["start"] for a, b in zip(shots["shots"], shots["shots"][1:])
                   if b["start"] in soft and made(a) != made(b) and b["start"] not in trans]
        if missing:
            fail(f"{len(missing)} dissolve(s) between a kept and a replaced shot have no entry in shots.json \"transitions\" "
                 f"(cut {', '.join(map(str, missing[:8]))}{', ...' if len(missing) > 8 else ''}): run scripts/audit.py transitions --write")
        elif trans:
            done = sum(1 for t in trans.values() if not t.get("skip"))
            ok(f"transitions: {done} rebuilt at assembly, {len(trans) - done} left alone with a reason")
    record = root / "final.assembly.json"
    if trans and final.exists() and record.exists():
        applied = {t["cut"] for t in json.loads(record.read_text(encoding="utf-8")).get("transitions", [])}
        want = {c for c, t in trans.items() if not t.get("skip")}
        if applied != want:
            fail(f"final.mp4 was assembled with other transitions than shots.json now lists "
                 f"({len(applied)} applied, {len(want)} listed): run scripts/assemble.py again")
    aj = root / "review" / "final" / "audit.json"
    if not aj.exists():
        fail("review/final/audit.json missing (run scripts/audit.py final on the exported file)")
    elif final.exists() and aj.stat().st_mtime < final.stat().st_mtime:
        fail("review/final/audit.json is older than final.mp4; run scripts/audit.py final again")
    else:
        flags = json.loads(aj.read_text(encoding="utf-8")).get("flags", [])
        (warn if flags else ok)(f"full-film audit flagged {len(flags)} frame(s)" + ("; each needs a finding in review/final.md" if flags else ""))
    rv = root / "review" / "final.md"
    if not rv.exists():
        fail("review/final.md missing (whole-file QC)")
    elif not verdict(rv).startswith(PASS):
        fail(f"review/final.md last verdict is '{verdict(rv) or 'none'}'")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("stage", choices=["prep", "final"])
    p.add_argument("--project", default=".")
    args = p.parse_args()
    root = Path(args.project).resolve()
    need("ffprobe")  # exits on a missing or too-old ffprobe instead of reporting files as missing
    cfg_path = root / "clipanyvideo.json"
    if not cfg_path.exists():
        sys.exit(f"error: {cfg_path} not found")
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    if cfg.get("schema") != "clipanyvideo/v2":
        sys.exit(f"error: this project has schema {cfg.get('schema')!r}; check it with the scripts in its own scripts/ folder")
    sj = root / "shots.json"
    if not sj.exists():
        fail("shots.json missing")
        sys.exit(1)
    shots = json.loads(sj.read_text(encoding="utf-8"))
    (check_prep if args.stage == "prep" else check_final)(root, cfg, shots)
    progress = root / "progress.md"
    if not progress.exists():
        warn("progress.md missing (where the job stands, so another agent can continue)")
    elif "setting up the project" in progress.read_text(encoding="utf-8"):
        warn("progress.md was never updated after setup")
    print(f"\n{fails} fail, {warns} warn")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
