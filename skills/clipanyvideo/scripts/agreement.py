#!/usr/bin/env python3
"""The agreement: what the user confirmed, and a check that every request stays inside it.

  agreement.py draft [--reserve 0.5] [--only WINDOW ...]
                                         the terms to put in the confirmation pack, worked out from plan.json
  agreement.py write --cap N [--confirmed ISO-TIME] [--only WINDOW ...]
                                         save them as agreement.json once the user has said yes
  agreement.py check gen/<window>/<attempt>/request.json     before a request is sent; exit 1 when outside
  agreement.py show                      the current agreement in plain words

The agreement is the only spending and upload authority for the job: which service
and endpoint, which model, strategy and size, what kinds of material are sent there,
whether the original footage itself is sent, which shots, and the cost cap. It is
written from the plan, not by hand, so it says what the plan will really send.

`check` compares one request with it. Outside the agreement means: another service,
endpoint, model, strategy or size; a kind of material the user did not agree to send;
the original footage when the agreed strategy does not send it; a shot nobody
confirmed; a character sent without their picture; fewer anchors than agreed; a longer
request; or a cost that would pass the cap. Exit 1 means do not send it and do not
look for a way around it: tell the user what changed, why, and what it costs, and wait.

When the user approves a change, run `write` again: the old terms move into "previous",
so requests sent under them still count as agreed at the final check. A probe is agreed
the same way, for its one window (--only), before the job itself is.
"""
from __future__ import annotations

import argparse
import os
import datetime as dt
import hashlib
import json
import urllib.parse
import sys
from pathlib import Path

SCHEMA = "clipanyvideo/agreement/v2"
RAW_DIRS = ("shots", "source", "windows")
PLAIN = {"motion": "structure videos (depth maps or the like)", "scene": "footage with the replaced people hidden",
         "source": "the original footage itself", "identity": "pictures of the new characters",
         "anchor": "repainted frames", "first_pass": "earlier results, for a refinement pass",
         "kept_still": "single frames of kept shots, as in the original (no replaced character in them)"}


def kinds(inputs: list[dict]) -> set[str]:
    """The kinds of material among some inputs. An original still of a kept shot is its own kind, not a repainted frame."""
    return {"kept_still" if i.get("original") else i["role"] for i in inputs}


def project_root(start: Path) -> Path:
    for d in [start.resolve(), *start.resolve().parents]:
        if (d / "clipanyvideo.json").exists():
            return d
    sys.exit("error: no clipanyvideo.json above " + str(start))


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def raw_hashes(root: Path) -> dict[str, str]:
    out = {}
    for d in RAW_DIRS:
        for f in (root / d).glob("*") if (root / d).is_dir() else []:
            if f.is_file() and f.suffix.lower() in (".mp4", ".mov", ".mkv", ".webm"):
                out[sha256(f)] = str(f.relative_to(root))
    return out


def is_raw_path(path: str) -> bool:
    p = path.replace("\\", "/")
    return any(p.startswith(d + "/") or f"/{d}/" in p for d in RAW_DIRS)


def terms_from_plan(root: Path, reserve: float, only: list[str] | None = None) -> dict:
    from plan import blocking, check_plan
    plan, problems, _ = check_plan(root)
    known = [w["id"] for w in plan["windows"]]
    for wid in only or []:
        if wid not in known:
            sys.exit(f"error: no window {wid} in plan.json (it has {', '.join(known)})")
    problems = blocking(problems, only or None)
    if problems:
        sys.exit("error: plan.json has problems; fix them first (`plan.py check`):\n  " + "\n  ".join(problems[:8]))
    profile, ch = plan["profile"], plan["profile"]["channel"]
    windows, roles, total, unknown = {}, set(), 0.0, False
    for w in plan["windows"]:
        if only and w["id"] not in only:
            continue
        c = w["computed"]
        count = {}
        for i in c["inputs"]:
            count[i["role"]] = count.get(i["role"], 0) + 1
        roles |= kinds(c["inputs"])
        windows[w["id"]] = {"shots": w["shots"], "seconds": c["request"]["seconds"], "characters": c["characters"],
                            "inputs": count, "estimate": c["cost_estimate"]}
        unknown |= c["cost_estimate"] is None
        total += c["cost_estimate"] or 0
    if unknown:
        sys.exit("error: this channel's price is not known, so no budget can be agreed. Read the service's price page and put "
                 "the numbers into clipanyvideo.json video.overrides: {\"channel\": {\"price\": {\"currency\": ..., \"per_output_s\": ...}}}")
    return {"schema": SCHEMA, "service": ch.get("name", ch["id"]), "kind": ch.get("kind"),
            "model": profile["model"], "channel": ch["id"], "endpoint": need_endpoint(ch),
            "wire_model": ch.get("wire_model", ""), "strategy": plan["strategy"], "size": plan["size"],
            "upload": {"roles": sorted(roles), "sends_source": "source" in roles},
            "currency": (ch.get("price") or {}).get("currency", ""), "estimate": round(total, 2),
            "cap": round(total * (1 + reserve), 2), "windows": windows}


def describe(a: dict) -> str:
    local = a.get("kind") == "local"
    lines = [f"Service: {a['service']} ({a['endpoint']})" + (", on this machine: nothing is uploaded" if local else ""),
             f"Model: {a['model']} as {a['wire_model'] or '(set the wire model)'}, strategy {a['strategy']}, size {a['size']}",
             ("Used by the model: " if local else "Sent to the service: ") + "; ".join(PLAIN.get(r, r) for r in a["upload"]["roles"])]
    lines.append("The original footage IS " + ("read by the model" if local else "uploaded") + ": the model sees the original people."
                 if a["upload"]["sends_source"] else
                 "The original footage is not " + ("given to the model" if local else "uploaded") + (
                     " as video; single frames of kept shots are." if "kept_still" in a["upload"]["roles"] else "."))
    for wid, w in a["windows"].items():
        ins = ", ".join(f"{n} {r}" for r, n in w["inputs"].items())
        lines.append(f"  {wid}: {len(w['shots'])} shots, {w['seconds']:g} s, {ins}" + (f", about {w['estimate']:g} {a['currency']}" if w.get("estimate") else ""))
    if local:
        lines.append("Cost: none (local model).")
    else:
        lines.append(f"Cost: one attempt per window comes to {a['estimate']:g} {a['currency']}; cap {a['cap']:g} {a['currency']} "
                     "including the reserve for retries, redos and refinement.")
    return "\n".join(lines)


def load_agreement(root: Path) -> dict:
    f = root / "agreement.json"
    if not f.exists():
        sys.exit("OUTSIDE  no agreement.json: the user has not confirmed any generation yet (references/workflow.md §0.3)")
    a = json.loads(f.read_text(encoding="utf-8"))
    if a.get("schema") != SCHEMA:
        sys.exit(f"error: agreement.json has schema {a.get('schema')!r}; write it with `agreement.py write`")
    return a


LOOPBACK = {"127.0.0.1", "localhost", "::1", "[::1]"}


def channel_endpoint(ch: dict) -> str:
    """The address the adapter will call: $endpoint_env when set, else the channel's endpoint."""
    env = ch.get("endpoint_env")
    return str((os.environ.get(env) if env and os.environ.get(env) else ch.get("endpoint", "")) or "").rstrip("/")


def need_endpoint(ch: dict) -> str:
    url = channel_endpoint(ch)
    if not url:
        env = ch.get("endpoint_env")
        sys.exit(f"error: channel {ch.get('id')} has no address. Put the site's URL in clipanyvideo.json "
                 "video.overrides {\"channel\": {\"endpoint\": ...}}" + (f" or in ${env}" if env else "") + ".")
    return url


def endpoint_ok(used: str, agreed: str, local: bool) -> bool:
    """The same address; for a local channel, any port on this machine (one server per GPU, each on its own port)."""
    used, agreed = str(used or "").rstrip("/"), str(agreed or "").rstrip("/")
    if used == agreed:
        return True
    if not local:
        return False
    u, g = urllib.parse.urlsplit(used), urllib.parse.urlsplit(agreed)
    return u.scheme == g.scheme and (u.hostname or "") in LOOPBACK and (g.hostname or "") in LOOPBACK and u.path.rstrip("/") == g.path.rstrip("/")


def problems_for(req: dict, root: Path, a: dict, cfg: dict, with_cost: bool = True, raw: dict | None = None) -> list[str]:
    """Everything about one request that is outside the agreement."""
    p: list[str] = []
    for key, name in (("model", "model"), ("channel", "channel"), ("wire_model", "model name on the wire"), ("size", "size")):
        if str(req.get(key, "")).lower() != str(a.get(key, "")).lower():
            p.append(f"{name} {req.get(key) or '(none)'} differs from the agreed {a.get(key)}")
    if not endpoint_ok(req.get("endpoint", ""), a.get("endpoint", ""), a.get("kind") == "local"):
        p.append(f"endpoint {req.get('endpoint') or '(none)'} differs from the agreed {a.get('endpoint')}")
    refine = req.get("strategy") == "refine"
    if req.get("strategy") != a.get("strategy") and not refine:
        p.append(f"strategy {req.get('strategy')} differs from the agreed {a.get('strategy')}")

    agreed_shots = {s for w in a["windows"].values() for s in w["shots"]}
    extra = [s for s in req.get("shots", []) if s not in agreed_shots]
    if extra or not req.get("shots"):
        p.append("shots nobody confirmed: " + (", ".join(extra) or "(the request names none)"))

    roles = {i["role"] for i in req.get("inputs", [])}
    allowed = set(a["upload"]["roles"]) | ({"first_pass"} if refine else set())
    for r in sorted(kinds(req.get("inputs", [])) - allowed):
        p.append(f"sends {PLAIN.get(r, r)}, which the user did not agree to send")
    raw = raw_hashes(root) if raw is None else raw
    for i in req.get("inputs", []):
        hit = i["role"] == "source" or is_raw_path(i.get("path", "")) or i.get("sha256") in raw
        if hit and not a["upload"]["sends_source"]:
            p.append(f"{i.get('path')} is original footage ({raw.get(i.get('sha256'), i['role'])}). The agreed strategy does not "
                     "send it: the model would see the original people, who then come back in the result")
    if not refine:
        from models import STRATEGIES
        for need in STRATEGIES.get(req.get("strategy"), {}).get("needs", []):
            if need not in roles:
                p.append(f"the '{need}' input was dropped")
    if "identity" in a["upload"]["roles"]:
        have = {i.get("character") for i in req.get("inputs", []) if i["role"] == "identity"}
        lost = [c for c in req.get("characters", []) if c not in have]
        if lost:
            p.append("characters sent without their picture: " + ", ".join(lost))
    same = a["windows"].get(req.get("window"))
    if same and not refine:
        got = sum(1 for i in req.get("inputs", []) if i["role"] == "anchor")
        if got < same["inputs"].get("anchor", 0):
            p.append(f"{got} anchors, the agreement has {same['inputs'].get('anchor', 0)} for this window")
        if float(req.get("length", {}).get("seconds", 0)) > float(same["seconds"]) + 1.0:
            p.append(f"{req['length']['seconds']:g} s requested, the agreement has {same['seconds']:g} s for this window")

    if with_cost:
        cost = req.get("cost_estimate")
        spent = float(cfg.get("budget", {}).get("spent") or 0)
        if cost is None:
            p.append("the request has no cost estimate")
        elif spent + float(cost) > float(a["cap"]) + 1e-9:
            p.append(f"spent {spent:g} + this request {float(cost):g} would pass the cap {a['cap']:g} {a.get('currency', '')}")
    return p


def within_any(req: dict, root: Path, a: dict, cfg: dict, with_cost: bool, raw: dict | None = None) -> list[str]:
    """Problems against the current terms, or [] when the request fits them or terms they replaced."""
    versions = [a] + [dict(a, **old) for old in a.get("previous", [])]
    results = [problems_for(req, root, v, cfg, with_cost and v is a, raw) for v in versions]
    return [] if any(not r for r in results) else results[0]


def cmd_check(args) -> None:
    req_path = Path(args.request).resolve()
    if req_path.is_dir():
        req_path = req_path / "request.json"
    root = project_root(req_path.parent)
    a = load_agreement(root)
    cfg = json.loads((root / "clipanyvideo.json").read_text(encoding="utf-8"))
    req = json.loads(req_path.read_text(encoding="utf-8"))
    problems = problems_for(req, root, a, cfg)
    spent = float(cfg.get("budget", {}).get("spent") or 0)
    if problems:
        print(f"OUTSIDE  {req_path.relative_to(root)}")
        for x in problems:
            print("  - " + x)
        print("Do not send it. Tell the user what changed and why, with the new cost, and wait (references/workflow.md §0.3).")
        sys.exit(1)
    print(f"WITHIN   {req_path.relative_to(root)}: {req.get('window')}, {a['service']}, spent {spent:g} of {a['cap']:g} {a.get('currency', '')}")


def cmd_draft(args) -> None:
    root = project_root(Path(args.project))
    print(describe(terms_from_plan(root, args.reserve, args.only)))
    print("\nPut this into review/confirm.md in the user's words. After the user says yes: agreement.py write --cap N")


def cmd_write(args) -> None:
    root = project_root(Path(args.project))
    terms = terms_from_plan(root, args.reserve, args.only)
    if args.cap is not None:
        terms["cap"] = args.cap
    if terms["cap"] + 1e-9 < terms["estimate"]:
        sys.exit(f"error: the cap {terms['cap']:g} is below one attempt per window ({terms['estimate']:g})")
    terms["confirmed_at"] = args.confirmed or dt.datetime.now().astimezone().isoformat(timespec="seconds")
    f = root / "agreement.json"
    previous = []
    if f.exists():
        old = json.loads(f.read_text(encoding="utf-8"))
        previous = old.pop("previous", []) + [old]
    terms["previous"] = previous
    f.write_text(json.dumps(terms, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    cfg_path = root / "clipanyvideo.json"
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    cfg.setdefault("budget", {}).update(currency=terms["currency"], confirmed=terms["cap"])
    cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"agreement.json written ({len(previous)} earlier version(s) kept).\n" + describe(terms))
    print("\nRecord it: trace.py decision confirmation yes \"<the user's words>\" --stage S5_confirm")


def cmd_show(args) -> None:
    a = load_agreement(project_root(Path(args.project)))
    print(f"Confirmed {a.get('confirmed_at')}\n" + describe(a))


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check"); c.add_argument("request"); c.set_defaults(fn=cmd_check)
    for name, fn in (("draft", cmd_draft), ("write", cmd_write), ("show", cmd_show)):
        s = sub.add_parser(name); s.add_argument("--project", default="."); s.set_defaults(fn=fn)
        if name != "show":
            s.add_argument("--reserve", type=float, default=0.5, help="share of the estimate kept for retries and redos (default 0.5)")
            s.add_argument("--only", nargs="+", metavar="WINDOW", help="terms for these windows only, as for a probe")
        if name == "write":
            s.add_argument("--cap", type=float); s.add_argument("--confirmed", help="when the user confirmed, ISO time")
    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
