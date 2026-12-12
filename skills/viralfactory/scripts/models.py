#!/usr/bin/env python3
"""Model cards: what each video model accepts and how each channel reaches it.

  models.py list                        every card: strategies, channels, evidence, whether a key is set
  models.py show ID [--channel C]       one card in plain words
  models.py resolve [--project DIR]     the effective profile of the project's choice, as JSON
  models.py resolve --model ID --channel C
  models.py check [FILE ...]            validate cards (all cards when no file is given)

A card (models/<id>.json) describes a model by what it accepts: input slots with
their limits, the rules between slots, how output length is counted, how the prompt
refers to inputs, which strategies it serves, and what was measured about its
behaviour. A channel inside the card says how one service or local setup reaches
the model and where that service differs from the model's own limits. Every claim
carries its evidence: tested (we ran it and looked), reported (another project's
write-up), docs (the vendor's documentation), unknown, or avoid (measured to fail).

The effective profile is the card, patched by the chosen channel's "overrides",
patched by the project's video.overrides (viralfactory.json). Patches follow JSON
merge-patch rules: objects merge, null deletes, anything else replaces.

Cards are looked for in <project>/models/, then next to these scripts, then in the
skill's models/ folder. A project can therefore carry a card the skill does not have.
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCHEMA = "viralfactory/model/v1"
EVIDENCE = ("tested", "reported", "docs", "unknown", "avoid")
RANK = {"tested": 0, "reported": 1, "docs": 2, "unknown": 3, "avoid": 9}
# What each strategy must and may send, by model-neutral role (references/method.md).
STRATEGIES = {
    "control":   {"needs": ["motion"], "may": ["scene", "identity", "anchor"], "sends_source": False,
                  "plain": "a structure video (depth by default) carries the motion; the model never sees the original people"},
    "edit":      {"needs": ["source"], "may": ["identity", "anchor"], "sends_source": True,
                  "plain": "the window's own footage is edited; the model sees the original people"},
    "animate":   {"needs": ["source"], "may": ["identity", "anchor"], "sends_source": True,
                  "plain": "the footage drives one character picture; one performer per request"},
    "keyframes": {"needs": ["anchor"], "may": ["identity"], "sends_source": False,
                  "plain": "only repainted first/last frames; the prompt has to describe the motion"},
    "refine":    {"needs": ["first_pass"], "may": ["identity", "motion"], "sends_source": False,
                  "plain": "an earlier result is passed through again to fix appearance only"},
}
ROLES = ("motion", "source", "scene", "identity", "anchor", "first_pass")
PLACES = ("first", "last", "frame", "seconds", "fraction")
MEDIA = ("inline", "url", "upload", "path")


def card_dirs(project: Path | None = None) -> list[Path]:
    dirs = []
    if project:
        dirs.append(Path(project) / "models")
    dirs += [HERE / "models", HERE.parent / "models"]
    return [d for d in dirs if d.is_dir()]


def card_files(project: Path | None = None) -> dict[str, Path]:
    found: dict[str, Path] = {}
    for d in card_dirs(project):
        for f in sorted(d.glob("*.json")):
            if f.name.startswith("_"):
                continue
            found.setdefault(f.stem, f)
    return found


def load_card(model_id: str, project: Path | None = None) -> dict:
    files = card_files(project)
    if model_id not in files:
        known = ", ".join(sorted(files)) or "(none found)"
        sys.exit(f"error: no card for model '{model_id}'. Known: {known}. "
                 "To add one, copy models/_template.json (references/models.md).")
    card = json.loads(files[model_id].read_text(encoding="utf-8"))
    card["_file"] = str(files[model_id])
    return card


def merge(base, patch):
    """JSON merge patch: objects merge key by key, null deletes, other values replace."""
    if not isinstance(patch, dict) or not isinstance(base, dict):
        return copy.deepcopy(patch)
    out = copy.deepcopy(base)
    for k, v in patch.items():
        if v is None:
            out.pop(k, None)
        else:
            out[k] = merge(out.get(k), v) if isinstance(v, dict) and isinstance(out.get(k), dict) else copy.deepcopy(v)
    return out


def resolve(model_id: str, channel_id: str, project: Path | None = None, overrides: dict | None = None) -> dict:
    """The effective profile: card + channel overrides + project overrides, with one channel."""
    card = load_card(model_id, project)
    channels = card.get("channels") or {}
    if channel_id not in channels:
        sys.exit(f"error: model '{model_id}' has no channel '{channel_id}'. Channels: {', '.join(channels) or '(none)'}")
    channel = copy.deepcopy(channels[channel_id])
    profile = {k: v for k, v in card.items() if k not in ("channels", "_file", "schema")}
    profile = merge(profile, channel.pop("overrides", None) or {})
    profile["model"] = card["id"]
    profile["channel"] = dict(channel, id=channel_id)
    if overrides:
        profile = merge(profile, overrides)
    return profile


def project_choice(root: Path) -> dict:
    cfg_path = Path(root) / "viralfactory.json"
    if not cfg_path.exists():
        sys.exit(f"error: {cfg_path} not found")
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    if cfg.get("schema") != "viralfactory/v2":
        sys.exit(f"error: {cfg_path} has schema {cfg.get('schema')!r}. These scripts read viralfactory/v2. "
                 "A project made by an earlier version keeps working with the scripts in its own scripts/ folder.")
    video = cfg.get("video") or {}
    missing = [k for k in ("model", "channel", "strategy") if not video.get(k)]
    if missing:
        sys.exit("error: viralfactory.json video lacks " + ", ".join(missing) +
                 ". Choose them with `models.py list` (references/models.md).")
    return video


def project_profile(root: Path) -> tuple[dict, str]:
    """(effective profile, strategy) for the project's choice."""
    video = project_choice(root)
    profile = resolve(video["model"], video["channel"], Path(root), video.get("overrides") or {})
    if video["strategy"] not in profile.get("strategies", {}):
        sys.exit(f"error: model '{video['model']}' on channel '{video['channel']}' does not list strategy "
                 f"'{video['strategy']}'. It lists: {', '.join(profile.get('strategies', {}))}")
    return profile, video["strategy"]


def slots_for(profile: dict, strategy: str, role: str) -> list[str]:
    """Slot names a role may go to under a strategy, in order of preference."""
    target = (profile["strategies"][strategy].get("inputs") or {}).get(role)
    if target is None:
        return []
    return [target] if isinstance(target, str) else list(target)


def validate(card: dict) -> list[str]:
    """Problems in a card. An empty list means it can be planned with."""
    p: list[str] = []
    if card.get("schema") != SCHEMA:
        p.append(f"schema is {card.get('schema')!r}, expected {SCHEMA!r}")
    for key in ("id", "name", "slots", "output", "strategies", "channels"):
        if not card.get(key):
            p.append(f"missing '{key}'")
    if p:
        return p

    def check_profile(prof: dict, where: str) -> None:
        slots = prof.get("slots") or {}
        for name, s in slots.items():
            if s.get("takes") not in ("image", "video", "audio"):
                p.append(f"{where}: slot '{name}' takes {s.get('takes')!r}; use image, video or audio")
            if "max" in s and (not isinstance(s["max"], int) or s["max"] < 1):
                p.append(f"{where}: slot '{name}' max must be a positive whole number")
            if "at" in s and s["at"] not in PLACES:
                p.append(f"{where}: slot '{name}' at={s['at']!r}; use one of {', '.join(PLACES)}")
            if "each_s" in s and not (isinstance(s["each_s"], list) and len(s["each_s"]) == 2):
                p.append(f"{where}: slot '{name}' each_s must be [min, max] seconds")
        for r in prof.get("rules") or []:
            if "total" in r:
                names = r["total"]
                if "max" not in r:
                    p.append(f"{where}: a 'total' rule needs 'max'")
            elif "exclusive" in r:
                names = [n for group in r["exclusive"] for n in group]
            elif "needs" in r:
                names = [r["needs"], r.get("with", "")]
            else:
                p.append(f"{where}: unknown rule {json.dumps(r)}")
                continue
            for n in names:
                if n not in slots:
                    p.append(f"{where}: a rule names slot '{n}', which does not exist")
        length = (prof.get("output") or {}).get("length") or {}
        if length.get("unit") not in ("seconds", "frames", "input"):
            p.append(f"{where}: output.length.unit must be seconds, frames or input")
        if length.get("unit") == "frames" and not (prof["output"].get("fps") and "multiple" in length):
            p.append(f"{where}: a frame-counted length needs output.fps and length.multiple/offset")
        for sid, st in (prof.get("strategies") or {}).items():
            if sid not in STRATEGIES:
                p.append(f"{where}: unknown strategy '{sid}'; known: {', '.join(STRATEGIES)}")
                continue
            if st.get("status") not in EVIDENCE:
                p.append(f"{where}: strategy '{sid}' status {st.get('status')!r}; use one of {', '.join(EVIDENCE)}")
            inputs = st.get("inputs") or {}
            for need in STRATEGIES[sid]["needs"]:
                if need not in inputs:
                    p.append(f"{where}: strategy '{sid}' must say which slot takes '{need}'")
            for role, target in inputs.items():
                if role not in ROLES:
                    p.append(f"{where}: strategy '{sid}' maps unknown role '{role}'")
                elif role not in STRATEGIES[sid]["needs"] + STRATEGIES[sid]["may"]:
                    p.append(f"{where}: strategy '{sid}' does not use role '{role}'")
                for t in ([target] if isinstance(target, str) else target):
                    if t not in slots:
                        p.append(f"{where}: strategy '{sid}' sends '{role}' to slot '{t}', which does not exist")
            if "length" in st and st["length"].get("unit") not in ("seconds", "frames", "input"):
                p.append(f"{where}: strategy '{sid}' length.unit must be seconds, frames or input")
        for key, b in (prof.get("behaviour") or {}).items():
            if not isinstance(b, dict) or b.get("status") not in EVIDENCE:
                p.append(f"{where}: behaviour '{key}' needs a value and a status ({', '.join(EVIDENCE)})")

    adapters = {f.stem for f in (HERE / "adapters").glob("*.py") if not f.stem.startswith("_")} if (HERE / "adapters").is_dir() else None
    for cid, ch in card["channels"].items():
        where = f"channel '{cid}'"
        for key in ("adapter", "kind", "status"):
            if not ch.get(key):
                p.append(f"{where}: missing '{key}'")
        if ch.get("status") not in EVIDENCE:
            p.append(f"{where}: status {ch.get('status')!r}; use one of {', '.join(EVIDENCE)}")
        if ch.get("kind") not in ("official", "relay", "aggregator", "local"):
            p.append(f"{where}: kind must be official, relay, aggregator or local")
        if adapters is not None and ch.get("adapter") not in adapters:
            p.append(f"{where}: no adapter '{ch.get('adapter')}' in scripts/adapters/ (have: {', '.join(sorted(adapters))})")
        for kind, how in (ch.get("media") or {}).items():
            if how not in MEDIA:
                p.append(f"{where}: media.{kind} is {how!r}; use one of {', '.join(MEDIA)}")
        prof = merge({k: v for k, v in card.items() if k != "channels"}, ch.get("overrides") or {})
        check_profile(prof, where)
    return list(dict.fromkeys(p))


def key_state(channel: dict) -> str:
    env = channel.get("key_env")
    if not env:
        return "no key needed"
    return f"{env} set" if os.environ.get(env) else f"{env} not set"


def rows(project: Path | None = None, strategy: str | None = None) -> list[dict]:
    """Every model x channel x strategy, weakest evidence of strategy and channel, best first."""
    files = card_files(project)
    out = []
    for mid in sorted(files):
        card = json.loads(files[mid].read_text(encoding="utf-8"))
        for cid, ch in (card.get("channels") or {}).items():
            prof = resolve(mid, cid, project)
            pch = prof.get("channel") or ch
            for sid, st in prof["strategies"].items():
                if strategy and sid != strategy:
                    continue
                worst = max(RANK.get(st.get("status"), 3), RANK.get(ch.get("status"), 3))
                env = ch.get("key_env")
                out.append({"rank": worst, "model": mid, "model_name": card.get("name", mid),
                            "channel": cid, "channel_name": ch.get("name", cid), "strategy": sid,
                            "evidence": next(k for k, v in RANK.items() if v == worst),
                            "kind": ch.get("kind", ""), "key_env": env,
                            "key_ok": (not env) or bool(os.environ.get(env)), "key": key_state(ch),
                            "price": pch.get("price") if isinstance(pch, dict) else ch.get("price")})
    out.sort(key=lambda r: (r["rank"], r["model"], r["channel"], r["strategy"]))
    return out


def cmd_list(args) -> None:
    print(f"{'model':18} {'channel':15} {'strategy':10} {'evidence':9} {'kind':10} key")
    for r in rows(Path(args.project) if args.project else None, args.strategy):
        print(f"{r['model']:18} {r['channel']:15} {r['strategy']:10} {r['evidence']:9} {r['kind']:10} {r['key']}")
    print("\nevidence is the weaker of the strategy's and the channel's: tested > reported > docs > unknown; "
          "'avoid' was measured to fail.\nAnything below 'tested' gets a probe before it carries a job (references/models.md).")


def cmd_show(args) -> None:
    card = load_card(args.id, Path(args.project) if args.project else None)
    channels = [args.channel] if args.channel else list(card["channels"])
    print(f"{card['name']} ({card['id']}), {card.get('maker', '')}. Checked {card.get('checked', '?')}.")
    print(card.get("summary", ""))
    for cid in channels:
        prof = resolve(args.id, cid, Path(args.project) if args.project else None)
        ch = prof["channel"]
        print(f"\n== channel {cid}: {ch.get('name', '')} [{ch.get('kind')}, {ch.get('status')}], adapter {ch.get('adapter')}, {key_state(ch)}")
        print("  inputs:")
        for name, s in prof["slots"].items():
            bits = [s["takes"], f"up to {s['max']}" if "max" in s else "no stated maximum"]
            if "each_s" in s:
                bits.append(f"{s['each_s'][0]}-{s['each_s'][1]} s each")
            if "total_s" in s:
                bits.append(f"{s['total_s']} s in total")
            if "at" in s:
                bits.append({"first": "the first frame", "last": "the last frame", "frame": "placed at a frame",
                             "seconds": "placed at a time", "fraction": "placed at a fraction of the length"}[s["at"]])
            label = next(iter((s.get("label") or {}).values()), "")
            print(f"    {name:13} {', '.join(bits)}" + (f"; written {label}" if label else ""))
        for r in prof.get("rules") or []:
            if "total" in r:
                print(f"    rule: {' + '.join(r['total'])} together at most {r['max']}")
            elif "exclusive" in r:
                print("    rule: " + " cannot be mixed with ".join("/".join(g) for g in r["exclusive"]))
            elif "needs" in r:
                print(f"    rule: {r['needs']} needs {r['with']}")
        ln = prof["output"]["length"]
        if ln["unit"] == "seconds":
            print(f"  output: {ln.get('min', '?')}-{ln.get('max', '?')} s in steps of {ln.get('step', 1)} s", end="")
        elif ln["unit"] == "frames":
            print(f"  output: {ln['multiple']}k+{ln.get('offset', 0)} frames at {prof['output'].get('fps')} fps "
                  f"({ln.get('min', '?')}-{ln.get('max', '?')})", end="")
        else:
            print("  output: as long as the input video", end="")
        print(f"; sizes {', '.join(map(str, prof['output'].get('sizes', [])))}; practical cap "
              f"{(prof.get('practical') or {}).get('max_s')} s")
        print(f"  prompt: up to {prof['prompt'].get('max_chars')} characters, {'/'.join(prof['prompt'].get('languages', [])) or 'none'}")
        print("  strategies:")
        for sid, st in prof["strategies"].items():
            ins = ", ".join(f"{r}->{t if isinstance(t, str) else '/'.join(t)}" for r, t in (st.get("inputs") or {}).items())
            print(f"    {sid:10} [{st.get('status')}] {ins}\n               {st.get('note', '')}")
        print("  measured behaviour:")
        for key, b in (prof.get("behaviour") or {}).items():
            print(f"    {key:30} {str(b.get('value')):12} [{b.get('status')}] {b.get('note', '')}")
        price = ch.get("price") or {}
        print(f"  price: {json.dumps({k: v for k, v in price.items() if k != 'note'}, ensure_ascii=False)} {price.get('note', '')}")
        if prof.get("policy"):
            print(f"  policy: {prof['policy']}")
        for n in ch.get("notes") or []:
            print(f"  note: {n}")


def cmd_resolve(args) -> None:
    if args.model:
        if not args.channel:
            sys.exit("error: --model needs --channel")
        prof = resolve(args.model, args.channel, Path(args.project) if args.project else None)
    else:
        prof, strategy = project_profile(Path(args.project or "."))
        prof["strategy"] = strategy
    print(json.dumps(prof, ensure_ascii=False, indent=2))


def cmd_check(args) -> None:
    files = [Path(f) for f in args.files] or list(card_files(Path(args.project) if args.project else None).values())
    bad = 0
    for f in files:
        try:
            problems = validate(json.loads(f.read_text(encoding="utf-8")))
        except json.JSONDecodeError as e:
            problems = [f"not valid JSON: {e}"]
        if problems:
            bad += 1
            print(f"FAIL  {f}")
            for x in problems:
                print("  - " + x)
        else:
            print(f"OK    {f}")
    sys.exit(1 if bad else 0)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("list"); a.add_argument("--strategy", choices=list(STRATEGIES)); a.add_argument("--project"); a.set_defaults(fn=cmd_list)
    a = sub.add_parser("show"); a.add_argument("id"); a.add_argument("--channel"); a.add_argument("--project"); a.set_defaults(fn=cmd_show)
    a = sub.add_parser("resolve"); a.add_argument("--model"); a.add_argument("--channel"); a.add_argument("--project"); a.set_defaults(fn=cmd_resolve)
    a = sub.add_parser("check"); a.add_argument("files", nargs="*"); a.add_argument("--project"); a.set_defaults(fn=cmd_check)
    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
