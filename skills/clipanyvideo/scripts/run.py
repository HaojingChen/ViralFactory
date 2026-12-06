#!/usr/bin/env python3
"""Send a window's request to the chosen model: the same steps for every model and service.

  run.py prepare WINDOW ATTEMPT [--seed N] [--again "what changed"]
        Write gen/<window>/<attempt>/request.json from the checked plan: every input with its
        slot, label and SHA-256, the copies that are really sent (carriers conformed to the
        request length), the prompt, the length to ask for and the cost estimate.
  run.py prepare WINDOW ATTEMPT --refine gen/<window>/<earlier>/output.mp4 [--with-motion] [--prompt FILE]
        A refinement pass: the earlier result goes back in with the character pictures.
  run.py locator REQUEST FILE URL      give an input the hosted address a channel needs
  run.py dry-run REQUEST               show what would be sent. No network call, no key needed.
  run.py submit REQUEST [REQUEST ...] [--no-wait] [--timeout MIN]
        Check the agreement, send, wait, and save the result as output.mp4 in the attempt folder.
        Several requests are sent a few at a time, as many as the channel's card allows.
  run.py wait REQUEST [...]            pick up requests that are still running
  run.py poll REQUEST                  ask once
  run.py collect REQUEST               fetch a finished result again
  run.py status                        every attempt, and the money spent against the cap
  run.py settle REQUEST --actual COST [--note "..."]    replace the estimate with the real charge
  run.py reset REQUEST --because "how you know the service did not take it"

REQUEST is an attempt folder, its request.json, or WINDOW/ATTEMPT (w03/a1).

An attempt is one request and is never overwritten: a redo gets the next attempt name.
The request is saved before the call goes out and the task id the moment it comes back,
so a crash never loses a paid task. When a call goes out and no answer comes back the
attempt is marked submit-unknown and is NOT sent again by this script: the service may
have taken it and charged for it. Look at the service's task list or usage log first.

Nothing is sent that agreement.json does not cover (agreement.py). Keys are read from the
environment variable the channel names and are never written anywhere.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import hashlib
import json
import math
import re
import sys
import time
from pathlib import Path

import adapters
from _media import fps_str, probe
from adapters.base import DONE, FAILED, ApiError, Ctx, Unknown, elide
from agreement import endpoint_ok, load_agreement, need_endpoint, problems_for
from conform import make_carrier
from models import STRATEGIES, merge
from plan import assign, blocking, check_plan, lint_prompt, load_shots, project_root

SCHEMA = "clipanyvideo/request/v1"
CHANNEL_KEYS = ("id", "name", "kind", "adapter", "endpoint", "endpoint_env", "wire_model", "key_env", "media",
                "limits", "refuses", "comfy", "command", "carrier")
OPEN = ("submitting", "submitted", "submit-unknown")


def now() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def save(path: Path, req: dict) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(req, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def move(req: dict, state: str, note: str = "") -> None:
    req["state"] = state
    req.setdefault("history", []).append({"at": now(), "state": state, **({"note": note} if note else {})})


def open_request(arg: str, project: str = ".") -> tuple[Path, dict, Path]:
    p = Path(arg)
    if not p.exists() and re.fullmatch(r"[^/\\]+/[^/\\]+", arg):
        p = project_root(Path(project)) / "gen" / arg
    if p.is_dir():
        p = p / "request.json"
    if not p.is_file():
        sys.exit(f"error: no request at {arg} (give an attempt folder, its request.json, or WINDOW/ATTEMPT)")
    p = p.resolve()
    req = json.loads(p.read_text(encoding="utf-8"))
    if req.get("schema") != SCHEMA:
        sys.exit(f"error: {p} is not a {SCHEMA} request (schema {req.get('schema')!r})")
    return p, req, project_root(p.parent)


@contextlib.contextmanager
def locked(root: Path):
    """One process at a time changes the budget, so parallel submissions cannot pass the cap together."""
    f = open(root / ".clipanyvideo.lock", "w")
    try:
        try:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX)
        except ImportError:
            pass
        yield
    finally:
        f.close()


def change_spent(root: Path, delta: float) -> float:
    with locked(root):
        path = root / "clipanyvideo.json"
        cfg = json.loads(path.read_text(encoding="utf-8"))
        budget = cfg.setdefault("budget", {})
        budget["spent"] = round(float(budget.get("spent") or 0) + delta, 4)
        path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return budget["spent"]


def log_event(root: Path, text: str) -> None:
    events = root / ".trace" / "events.jsonl"
    if events.exists():
        seq = sum(1 for _ in events.open(encoding="utf-8")) + 1
        with events.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"seq": seq, "ts": now(), "type": "note", "stage": "S6_generate", "text": text}, ensure_ascii=False) + "\n")


def context(req: dict, path: Path, root: Path, dry: bool = False):
    return adapters.load(req["adapter"]), Ctx(root, path.parent, req["channel_profile"], dry)


# ---------------------------------------------------------------- prepare

def ratio_of(profile: dict, strategy: str, shots: dict) -> str:
    own = profile["strategies"][strategy].get("aspect")
    if own:
        return own
    options = [a for a in profile["output"].get("aspects") or [] if re.fullmatch(r"\d+:\d+", str(a))]
    if not options:
        return ""
    src = shots["width"] / shots["height"]
    return min(options, key=lambda a: abs(math.log(int(a.split(":")[0]) / int(a.split(":")[1]) / src)))


def conform_for(row: dict, slot: dict, ask: dict, channel: dict, info: dict) -> dict:
    """How a carrier must change before it is sent: {} means it goes as it is."""
    how: dict = {}
    fps_now = float(info["fps"])
    if ask["unit"] == "frames":
        how["frames"] = ask["frames"]
        if abs(fps_now - ask["fps"]) > 1e-6:
            how["fps"] = ask["fps"]
    else:
        if slot.get("min_fps") and fps_now < slot["min_fps"] - 1e-6:
            how["fps"] = slot["min_fps"]
        if slot.get("max_fps") and fps_now > slot["max_fps"] + 1e-6:
            how["fps"] = slot["max_fps"]
        have = info["frames"] / fps_now
        if (ask["unit"] == "seconds" or ask.get("pad_s", 0) > 0) and abs(ask["seconds"] - have) > 0.5 / fps_now:
            how["seconds"] = ask["seconds"]
    size = (channel.get("carrier") or {}).get("size")
    if size and size.lower() != f"{info['width']}x{info['height']}":
        how["size"] = size
    return how


def fingerprint(req: dict) -> str:
    core = {k: req.get(k) for k in ("model", "channel", "wire_model", "strategy", "mode", "task", "size", "ratio",
                                    "seed", "params", "length", "prompt_sha256")}
    core["inputs"] = [[i["slot"], i["n"], i["sha256"], i.get("at"), i.get("conform")] for i in req["inputs"]]
    return hashlib.sha256(json.dumps(core, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def cmd_prepare(args) -> None:
    root = project_root(Path(args.project))
    plan, problems, _ = check_plan(root)
    profile, strategy, shots = plan["profile"], plan["strategy"], load_shots(root)
    window = next((w for w in plan["windows"] if w["id"] == args.window), None)
    if window is None:
        sys.exit(f"error: no window {args.window} in plan.json (it has {', '.join(w['id'] for w in plan['windows'])})")
    wid = window["id"]
    stop = blocking(problems, [wid])
    computed = window["computed"]
    if args.refine:
        if "refine" not in profile["strategies"]:
            sys.exit(f"error: {profile['name']} has no refine strategy on its card; redo the window instead")
        if profile["strategies"]["refine"].get("status") == "avoid":
            sys.exit(f"error: refine is marked avoid on this model: {profile['strategies']['refine'].get('note', '')}")
        first = Path(args.refine).resolve()
        if not first.is_file():
            sys.exit(f"error: no such first-pass video: {args.refine}")
        strategy = "refine"
        keep = ("identity", "motion") if args.with_motion else ("identity",)
        inputs = [{"role": "first_pass", "path": str(first.relative_to(root)), "seconds": round(probe(first)["duration"], 3)}]
        inputs += [{k: v for k, v in i.items()} for i in window.get("inputs", []) if i.get("role") in keep]
        window = dict(window, inputs=inputs, prompt=args.prompt or f"prompts/video/{wid}-refine.md")
        computed, own, _ = assign(profile, "refine", window, shots, plan.get("language") or None)
        own += [f"{i['path']} does not exist" for i in computed["inputs"] if not (root / i["path"]).exists()]
        stop = [p for p in stop if p.startswith("plan: ")] + [f"{wid}: {x}" for x in own]
    elif args.prompt:
        window = dict(window, prompt=args.prompt)
    if stop:
        for x in stop:
            print("FAIL  " + x)
        sys.exit("The plan does not pass for this window: fix it and run `plan.py check` (nothing was written).")

    adir = root / "gen" / wid / args.attempt
    req_path = adir / "request.json"
    if req_path.exists():
        old = json.loads(req_path.read_text(encoding="utf-8"))
        if old.get("state") != "prepared":
            sys.exit(f"error: gen/{wid}/{args.attempt} already holds a request in state '{old.get('state')}'. "
                     "An attempt is never overwritten: use the next attempt name.")
    channel, st, ask = profile["channel"], profile["strategies"][strategy], computed["request"]

    takes_text = (profile.get("prompt") or {}).get("max_chars") != 0
    prompt_rel, prompt_hash = None, ""
    if takes_text:
        prompt_rel = window.get("prompt") or f"prompts/video/{wid}.md"
        pf = root / prompt_rel
        if not pf.is_file():
            sys.exit(f"error: {prompt_rel} is missing. Write the prompt first. " + (
                "In a refinement pass the earlier result is the first video, followed by the character pictures in the plan's order."
                if args.refine else f"`plan.py labels {wid}` shows how it must name each input."))
        bad = lint_prompt(pf.read_text(encoding="utf-8"), computed, profile)
        if bad:
            for x in bad:
                print(f"FAIL  {prompt_rel}: {x}")
            sys.exit("The prompt does not match what the request sends (nothing was written).")
        prompt_hash = sha256(pf)

    adir.mkdir(parents=True, exist_ok=True)
    order = {name: k for k, name in enumerate(profile["slots"])}
    rows, lines = [], []
    for r in sorted(computed["inputs"], key=lambda r: (order[r["slot"]], r["n"])):
        slot = profile["slots"][r["slot"]]
        src = root / r["path"]
        row = {"role": r["role"], "slot": r["slot"], "n": r["n"], "label": r.get("label", ""), "kind": slot["takes"],
               "path": r["path"], "sha256": sha256(src)}
        for k in ("character", "part", "shot", "shot_frame", "window_frame", "second", "at", "original"):
            if k in r:
                row[k] = r[k]
        note = ""
        if slot["takes"] == "video":
            info = probe(src, count_frames=True)
            how = conform_for(r, slot, ask, channel, info) if r["role"] != "first_pass" else {}
            if how:
                out = adir / "in" / f"{r['slot']}{r['n']}.mp4"
                got = make_carrier(str(src), str(out), how.get("fps"), how.get("frames"), how.get("seconds"), how.get("size"))
                row.update(sent=str(out.relative_to(root)), sent_sha256=sha256(out), conform=how)
                info = got
                note = f" -> {row['sent']}" + (f", last frame held {got['held_s']:.2f} s" if got.get("held_s") else "")
            secs = float(info["frames"] / info["fps"])
            row["sent"] = row.get("sent") or r["path"]
            row["sent_seconds"] = round(secs, 3)
            note += f" ({info['frames']} frames at {fps_str(info['fps'])} fps, {info['width']}x{info['height']})"
            if "each_s" in slot and not slot["each_s"][0] - 0.05 <= secs <= slot["each_s"][1] + 0.05:
                sys.exit(f"error: {r['path']} would be sent as {secs:.2f} s; this model takes {slot['each_s'][0]:g}-{slot['each_s'][1]:g} s per video")
        else:
            cap = (channel.get("limits") or {}).get(f"{slot['takes']}_mib")
            if cap and src.stat().st_size > cap * 1048576 and slot["takes"] == "image":
                from PIL import Image
                out = adir / "in" / f"{r['slot']}{r['n']}.jpg"
                out.parent.mkdir(parents=True, exist_ok=True)
                Image.open(src).convert("RGB").save(out, quality=92)
                row.update(sent=str(out.relative_to(root)), sent_sha256=sha256(out), conform={"jpeg": 92})
                note = f" -> {row['sent']} (over the channel's {cap} MiB per image)"
        rows.append(row)
        who = row.get("character") or row.get("shot") or ""
        lines.append(f"  {row['label'] or row['slot'] + ' ' + str(row['n']):14} {row['role']:10} {who:10} {row['path']}{note}")

    refuses = set(channel.get("refuses") or [])
    seed = args.seed if args.seed is not None else window.get("seed")
    params = merge(merge(channel.get("params") or {}, plan.get("params") or {}), window.get("params") or {})
    req = {
        "schema": SCHEMA, "window": wid, "attempt": args.attempt, "created": now(),
        "model": profile["model"], "channel": channel["id"], "strategy": strategy,
        "mode": st.get("mode", ""), "task": st.get("task"), "format": st.get("format", ""),
        "adapter": channel["adapter"], "endpoint": need_endpoint(channel), "wire_model": channel.get("wire_model", ""),
        "size": plan["size"], "ratio": ratio_of(profile, strategy, shots),
        "seed": None if "seed" in refuses else seed,
        "params": {k: v for k, v in params.items() if k not in refuses},
        "length": ask, "source_seconds": computed["seconds"], "source_frames": computed["frames"],
        "shots": window["shots"], "characters": computed["characters"],
        "inputs": rows, "prompt": prompt_rel, "prompt_sha256": prompt_hash,
        "sends_source": any(r["role"] == "source" for r in rows),
        "cost_estimate": computed["cost_estimate"], "currency": computed["currency"],
        "locators": {}, "channel_profile": {k: channel[k] for k in CHANNEL_KEYS if k in channel},
    }
    if window.get("reduced"):
        req["reduced"] = window["reduced"]
    if args.refine:
        req["refines"] = str(Path(args.refine).resolve().relative_to(root))
    req["fingerprint"] = fingerprint(req)
    for other in sorted((root / "gen" / wid).glob("*/request.json")):
        if other == req_path:
            continue
        o = json.loads(other.read_text(encoding="utf-8"))
        if o.get("fingerprint") == req["fingerprint"] and o.get("state") != "prepared":
            if not args.again:
                sys.exit(f"error: this is the same request as {other.parent.name} ({o.get('state')}): same inputs, prompt, seed and settings.\n"
                         "The same request tends to fail the same way. Change what the review found, or, when a new draw is what you want\n"
                         "(a model without a seed, a random failure), say so: --again \"why\".")
            req["repeat_of"], req["repeat_why"] = other.parent.name, args.again
    move(req, "prepared")
    save(req_path, req)

    length = f"{ask['frames']} frames at {ask['fps']:g} fps" if ask["unit"] == "frames" else (
        f"{ask['seconds']:g} s" if ask["unit"] == "seconds" else "as long as the input")
    print(f"{req_path.relative_to(root)}  prepared")
    print(f"  {profile['name']} via {channel['id']} ({strategy}), {' '.join(x for x in (str(req['size']), req['ratio']) if x)}, asks for {length}; "
          f"the window is {computed['seconds']:.2f} s")
    print("\n".join(lines))
    cost = "price unknown" if req["cost_estimate"] is None else f"{req['cost_estimate']:g} {req['currency']}".strip()
    print(f"  estimate: {cost}" + (f"; seed {req['seed']}" if req["seed"] is not None else "; no seed on this channel"))
    if (root / "agreement.json").exists():
        cfg = json.loads((root / "clipanyvideo.json").read_text(encoding="utf-8"))
        outside = problems_for(req, root, load_agreement(root), cfg)
        print("  agreement: " + ("WITHIN" if not outside else "OUTSIDE - " + "; ".join(outside)))
    else:
        print("  agreement: none yet (agreement.py draft, then the user's confirmation)")
    print(f"next: run.py dry-run {wid}/{args.attempt}   then   run.py submit {wid}/{args.attempt}")


def cmd_locator(args) -> None:
    path, req, root = open_request(args.request, args.project)
    if req["state"] != "prepared":
        sys.exit(f"error: the request is {req['state']}; addresses can only be added before it is sent")
    if not re.match(r"(https?|oss|asset|runway)://", args.url):
        sys.exit("error: the address must start with https://, oss://, asset:// or runway://")
    target = str(Path(args.file))
    hit = next((i for i in req["inputs"] if target in (i["path"], i.get("sent"))
                or (root / i["path"]).resolve() == Path(args.file).resolve()), None)
    if hit is None:
        sys.exit(f"error: {args.file} is not an input of this request")
    req["locators"][hit.get("sent_sha256") or hit["sha256"]] = args.url
    save(path, req)
    print(f"{hit.get('sent') or hit['path']} will be sent as {args.url}\n"
          "Hosting a file is an upload: the host must be one the user agreed to, and the link should expire.")


# ---------------------------------------------------------------- send

def verify_unchanged(req: dict, root: Path) -> None:
    changed = []
    for i in req["inputs"]:
        f = root / (i.get("sent") or i["path"])
        if not f.is_file() or sha256(f) != (i.get("sent_sha256") or i["sha256"]):
            changed.append(str(f.relative_to(root)))
    if req.get("prompt"):
        f = root / req["prompt"]
        if not f.is_file() or sha256(f) != req["prompt_sha256"]:
            changed.append(req["prompt"])
    if changed:
        sys.exit("error: changed or missing since the request was prepared: " + ", ".join(changed) +
                 "\nPrepare the request again so the record matches what is sent.")


def cmd_dry(args) -> None:
    path, req, root = open_request(args.request, args.project)
    adapter, ctx = context(req, path, root, dry=True)
    wire = adapter.build(req, ctx)
    text = json.dumps(elide(wire), ensure_ascii=False, indent=2)
    (path.parent / "wire-dry.json").write_text(text + "\n", encoding="utf-8")
    lines = text.splitlines()
    print("\n".join(lines[:160]) + (f"\n... {len(lines) - 160} more lines in {path.parent.name}/wire-dry.json" if len(lines) > 160 else ""))
    print(f"\n{req['adapter']} -> {ctx.endpoint() or '(local)'}; nothing was sent.")
    for w in ctx.warnings:
        print("WARN  " + w)
    if (root / "agreement.json").exists():
        cfg = json.loads((root / "clipanyvideo.json").read_text(encoding="utf-8"))
        outside = problems_for(req, root, load_agreement(root), cfg)
        print("agreement: " + ("WITHIN" if not outside else "OUTSIDE\n  - " + "\n  - ".join(outside)))
    else:
        print("agreement: none yet; `run.py submit` will refuse until the user has confirmed (agreement.py)")


def submit_one(path: Path) -> dict:
    req = json.loads(path.read_text(encoding="utf-8"))
    root = project_root(path.parent)
    name = f"{req['window']}/{req['attempt']}"
    if req["state"] != "prepared":
        sys.exit(f"error: {name} is {req['state']}, not prepared. " + (
            "It may have reached the service: see `run.py status` and the service's task list before anything else."
            if req["state"] in OPEN else "Prepare a new attempt for a redo."))
    verify_unchanged(req, root)
    adapter, ctx = context(req, path, root)
    ctx.key()                                   # stops here, before anything is reserved, when the key is not set
    agreement = load_agreement(root)
    with locked(root):
        cfg_path = root / "clipanyvideo.json"
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        outside = problems_for(req, root, agreement, cfg)
        used = ctx.endpoint()                   # what the adapter will really call, after endpoint_env
        if not endpoint_ok(used, agreement.get("endpoint", ""), agreement.get("kind") == "local"):
            outside.append(f"the endpoint in use, {used or '(none)'}, differs from the agreed {agreement.get('endpoint')}"
                           + (f" (it comes from ${req['channel_profile']['endpoint_env']})" if req["channel_profile"].get("endpoint_env") else ""))
        if outside:
            print(f"OUTSIDE  {name}")
            for x in outside:
                print("  - " + x)
            sys.exit("Not sent. Tell the user what changed and why, with the new cost, and wait for their answer.")
        cost = float(req.get("cost_estimate") or 0)
        cfg.setdefault("budget", {})["spent"] = round(float(cfg["budget"].get("spent") or 0) + cost, 4)
        cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    req["charged"] = cost                       # held now, given back below if the service does not take the request

    def give_back(state: str, note: str) -> dict:
        change_spent(root, -req["charged"])
        req["charged"] = 0
        move(req, state, note)
        save(path, req)
        return req

    try:
        wire = adapter.build(req, ctx)
    except (ApiError, Unknown) as e:
        print(f"{name}  not sent: {e}")
        return give_back("prepared", f"not sent: {e}")
    except BaseException:
        give_back("prepared", "not sent: stopped while the request was being built")
        raise
    (path.parent / "wire.json").write_text(json.dumps(elide(wire), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    move(req, "submitting")
    save(path, req)
    local = req["channel_profile"].get("kind") == "local"
    try:
        task = adapter.submit(wire, req, ctx)
    except Unknown as e:
        move(req, "submit-unknown", str(e))
        save(path, req)
        print(f"{name}  SUBMIT-UNKNOWN: {e}\n  The service may have taken it. Do not send it again: look at the service's task list or usage log.\n"
              f"  Taken: put the task id into request.json (\"task\": {{\"task_id\": ...}}, \"state\": \"submitted\") and `run.py wait`.\n"
              f"  Not taken: run.py reset {name} --because \"...\"")
        return req
    except ApiError as e:
        if local or (e.status and 400 <= e.status < 500 and e.status not in (408, 429)):
            req["error"] = str(e)[:2000]
            print(f"{name}  refused: {e}")
            return give_back("failed", "the local run failed" if local else "the service refused the request; nothing was charged")
        if not e.sent or e.status == 429:
            print(f"{name}  not sent: {e}")
            return give_back("prepared", f"not sent: {e}")
        move(req, "submit-unknown", str(e)[:2000])
        save(path, req)
        print(f"{name}  SUBMIT-UNKNOWN: {e}\n  The request went out and the answer was neither a task id nor a clear refusal. Check the service's task list\n"
              f"  or usage log before sending anything again; then put the task id into request.json, or run.py reset {name} --because \"...\"")
        return req
    except KeyboardInterrupt:
        move(req, "submit-unknown", "interrupted while the request was going out")
        save(path, req)
        raise
    except Exception as e:                      # an adapter fault: say where the request stands, never leave it half-way
        if local:
            req["error"] = f"{type(e).__name__}: {e}"[:2000]
            print(f"{name}  failed: {req['error']}")
            return give_back("failed", "the local run could not start")
        move(req, "submit-unknown", f"{type(e).__name__}: {e}"[:2000])
        save(path, req)
        print(f"{name}  SUBMIT-UNKNOWN: the adapter stopped with {type(e).__name__}: {e}\n  The request may have gone out. Check the service's task list before sending anything again.")
        return req
    req["task"] = task
    move(req, "submitted")
    save(path, req)
    log_event(root, f"{name} sent to {req['channel']} ({req['model']}), task {task.get('task_id')}, estimate {cost:g} {req.get('currency', '')}")
    print(f"{name}  submitted, task {task.get('task_id')}")
    return req


def collect_one(path: Path, req: dict, root: Path) -> bool:
    adapter, ctx = context(req, path, root)
    out = path.parent / "output.mp4"
    try:
        adapter.collect(req, ctx, out)
    except (ApiError, Unknown) as e:
        print(f"{req['window']}/{req['attempt']}  finished, but the result could not be fetched: {e}\n  Try `run.py collect` soon: result links expire.")
        return False
    info = probe(out, count_frames=True)
    secs = float(info["frames"] / info["fps"])
    req["output"] = {"path": str(out.relative_to(root)), "sha256": sha256(out), "frames": info["frames"], "fps": fps_str(info["fps"]),
                     "width": info["width"], "height": info["height"], "seconds": round(secs, 3)}
    save(path, req)
    short = secs + 0.5 / float(info["fps"]) < req.get("source_seconds", 0)
    print(f"{req['window']}/{req['attempt']}  done: {req['output']['path']}  {info['frames']} frames at {fps_str(info['fps'])} fps, "
          f"{info['width']}x{info['height']}" + (f"   SHORT: the window needs {req['source_seconds']:.2f} s" if short else ""))
    log_event(root, f"{req['window']}/{req['attempt']} finished: {req['output']['path']}")
    return True


def poll_one(path: Path, quiet: bool = False) -> str:
    req = json.loads(path.read_text(encoding="utf-8"))
    root = project_root(path.parent)
    if req["state"] != "submitted":
        return req["state"]
    adapter, ctx = context(req, path, root)
    try:
        res = adapter.poll(req, ctx)
    except (ApiError, Unknown) as e:
        if not quiet:
            print(f"{req['window']}/{req['attempt']}  could not ask for the state ({e}); will ask again")
        return "submitted"
    req["last_poll"] = {"at": now(), "status": res.get("status"), "detail": str(res.get("detail"))[:500]}
    if res["state"] == DONE:
        req["result"] = {"url": res.get("url", "")}
        if res.get("cost") is not None:
            req["reported_cost"] = res["cost"]
        move(req, "done")
        save(path, req)
        collect_one(path, req, root)
    elif res["state"] == FAILED:
        req["error"] = str(res.get("detail"))[:2000]
        move(req, "failed", "the generation failed")
        save(path, req)
        print(f"{req['window']}/{req['attempt']}  FAILED: {req['error']}\n  Whether a failed task is charged differs by service: check the bill, then `run.py settle`.")
        log_event(root, f"{req['window']}/{req['attempt']} failed: {req['error'][:200]}")
    else:
        save(path, req)
    return req["state"]


def run_queue(paths: list[Path], send: bool, wait: bool, timeout_min: float) -> int:
    first = json.loads(paths[0].read_text(encoding="utf-8"))
    limits = first["channel_profile"].get("limits") or {}
    cap, pause = max(1, int(limits.get("concurrency", 1))), float(limits.get("poll_s", 15))
    queue = list(paths) if send else []
    flying = [] if send else list(paths)
    states: dict[Path, str] = {}
    deadline = time.time() + timeout_min * 60
    while queue or flying:
        while queue and len(flying) < cap:
            p = queue.pop(0)
            req = submit_one(p)
            states[p] = req["state"]
            if req["state"] == "submitted":
                flying.append(p)
        if not wait:
            break
        for p in list(flying):
            states[p] = poll_one(p)
            if states[p] != "submitted":
                flying.remove(p)
        if flying:
            if time.time() > deadline:
                print(f"still running after {timeout_min:g} minutes: " + ", ".join(p.parent.parent.name + "/" + p.parent.name for p in flying)
                      + "\nPick them up later with `run.py wait`.")
                return 3
            time.sleep(pause)
    for p in queue:
        print(f"{p.parent.parent.name}/{p.parent.name}  not sent yet: the channel takes {cap} at a time; submit it when one finishes")
    values = set(states.values())
    return 2 if "submit-unknown" in values else 1 if values & {"failed", "prepared"} else 3 if "submitted" in values or queue else 0


def cmd_submit(args) -> None:
    paths = [open_request(r, args.project)[0] for r in args.requests]
    sys.exit(run_queue(paths, send=True, wait=not args.no_wait, timeout_min=args.timeout))


def cmd_wait(args) -> None:
    paths = [open_request(r, args.project)[0] for r in args.requests]
    sys.exit(run_queue(paths, send=False, wait=True, timeout_min=args.timeout))


def cmd_poll(args) -> None:
    path, req, _ = open_request(args.request, args.project)
    state = poll_one(path)
    req = json.loads(path.read_text(encoding="utf-8"))
    print(f"{req['window']}/{req['attempt']}  {state}" + (f"  ({req['last_poll']['status']})" if req.get("last_poll") else ""))


def cmd_collect(args) -> None:
    path, req, root = open_request(args.request, args.project)
    if req["state"] != "done":
        sys.exit(f"error: the request is {req['state']}; only a finished one has a result")
    sys.exit(0 if collect_one(path, req, root) else 1)


# ---------------------------------------------------------------- bookkeeping

def cmd_status(args) -> None:
    root = project_root(Path(args.project))
    cfg = json.loads((root / "clipanyvideo.json").read_text(encoding="utf-8"))
    rows = sorted((root / "gen").glob("*/*/request.json"))
    print(f"{'window':8} {'attempt':8} {'state':15} {'asked':>8} {'estimate':>9} {'charged':>8}  task / output")
    for f in rows:
        r = json.loads(f.read_text(encoding="utf-8"))
        if r.get("schema") != SCHEMA:
            continue
        tail = (r.get("output") or {}).get("path") or (r.get("task") or {}).get("task_id") or r.get("error", "")[:60]
        if r["state"] == "done" and not r.get("output"):
            tail = "finished, result not fetched: run.py collect"
        est = "?" if r.get("cost_estimate") is None else f"{r['cost_estimate']:g}"
        print(f"{r['window']:8} {r['attempt']:8} {r['state']:15} {r['length']['seconds']:7.2f}s {est:>9} {r.get('charged', 0):>8g}  {tail}")
    budget = cfg.get("budget") or {}
    cap = json.loads((root / "agreement.json").read_text(encoding="utf-8")).get("cap") if (root / "agreement.json").exists() else None
    print(f"\nspent {float(budget.get('spent') or 0):g} {budget.get('currency') or ''}".rstrip()
          + (f" of the agreed cap {cap:g}" if cap is not None else " (no agreement yet)"))


def cmd_settle(args) -> None:
    path, req, root = open_request(args.request, args.project)
    if req["state"] == "prepared":
        sys.exit("error: the request was never sent; there is nothing to settle")
    before = float(req.get("charged") or 0)
    spent = change_spent(root, args.actual - before)
    req["charged"] = args.actual
    req["settled"] = {"at": now(), "actual": args.actual, "estimate": req.get("cost_estimate"), "note": args.note or ""}
    save(path, req)
    print(f"{req['window']}/{req['attempt']}  charged {before:g} -> {args.actual:g}; spent is now {spent:g}")


def cmd_reset(args) -> None:
    path, req, root = open_request(args.request, args.project)
    if req["state"] not in ("submit-unknown", "submitting"):
        sys.exit(f"error: the request is {req['state']}; only one whose submission is unknown can be reset")
    if not args.because.strip():
        sys.exit("error: say how you know the service did not take it")
    change_spent(root, -float(req.get("charged") or 0))
    req["charged"] = 0
    move(req, "prepared", "reset: " + args.because)
    save(path, req)
    print(f"{req['window']}/{req['attempt']}  back to prepared. It can be submitted again.")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--project", default=".")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("prepare"); a.add_argument("window"); a.add_argument("attempt"); a.add_argument("--seed", type=int)
    a.add_argument("--again", default="", help="why an identical request is wanted"); a.add_argument("--refine", help="an earlier output.mp4 to refine")
    a.add_argument("--with-motion", action="store_true", help="with --refine: also send the structure video")
    a.add_argument("--prompt", help="a prompt file other than the plan's"); a.set_defaults(fn=cmd_prepare)
    a = sub.add_parser("locator"); a.add_argument("request"); a.add_argument("file"); a.add_argument("url"); a.set_defaults(fn=cmd_locator)
    a = sub.add_parser("dry-run"); a.add_argument("request"); a.set_defaults(fn=cmd_dry)
    a = sub.add_parser("submit"); a.add_argument("requests", nargs="+"); a.add_argument("--no-wait", action="store_true")
    a.add_argument("--timeout", type=float, default=180, help="minutes to wait before giving the prompt back (default 180)"); a.set_defaults(fn=cmd_submit)
    a = sub.add_parser("wait"); a.add_argument("requests", nargs="+"); a.add_argument("--timeout", type=float, default=180); a.set_defaults(fn=cmd_wait)
    a = sub.add_parser("poll"); a.add_argument("request"); a.set_defaults(fn=cmd_poll)
    a = sub.add_parser("collect"); a.add_argument("request"); a.set_defaults(fn=cmd_collect)
    a = sub.add_parser("status"); a.set_defaults(fn=cmd_status)
    a = sub.add_parser("settle"); a.add_argument("request"); a.add_argument("--actual", type=float, required=True); a.add_argument("--note"); a.set_defaults(fn=cmd_settle)
    a = sub.add_parser("reset"); a.add_argument("request"); a.add_argument("--because", required=True); a.set_defaults(fn=cmd_reset)
    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
