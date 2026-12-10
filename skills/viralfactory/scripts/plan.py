#!/usr/bin/env python3
"""Plan the generation requests from the shot list and the model's profile.

  plan.py windows [--max-s S] [--gap 1.5] [--force]   propose windows and write plan.json
  plan.py fill [WINDOW ...] [--refill]                list each window's inputs from the project's files, fitted to the model
  plan.py check                                       check every window against the profile and write the computed values
  plan.py labels WINDOW                               how the prompt must name each input, and each shot's times

Nothing here is a fixed number. Window length, how many pictures fit, where a frame can
be placed, how the prompt names an input and what a request costs are all read from the
model's profile (models.py resolve). Change the model or the channel and the same shots
give a different plan.

plan.json is yours to edit between the steps: move a window boundary, add or remove an
anchor, point an input at another file. `check` then verifies the arithmetic and the
model's limits; it cannot tell whether an anchor shows the right moment.

Roles (references/method.md): motion = the structure video that carries timing and
movement; source = the window's own footage (edit and animate strategies); scene =
optional footage with the replaced people hidden; identity = a picture of a new
character; anchor = a repainted frame of the result at a known source frame;
first_pass = an earlier result to refine.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import re
import sys
from fractions import Fraction
from pathlib import Path

from models import STRATEGIES, merge, project_profile, slots_for

SCHEMA = "viralfactory/plan/v1"
IMG = (".png", ".jpg", ".jpeg", ".webp")
CARRIER_DIR = {"motion": "depth", "scene": "masked", "source": "windows"}
ORDER = {"motion": 0, "source": 0, "first_pass": 0, "scene": 1, "identity": 2, "anchor": 3}


def project_root(start: Path) -> Path:
    for d in [start.resolve(), *start.resolve().parents]:
        if (d / "viralfactory.json").exists():
            return d
    sys.exit("error: no viralfactory.json here or above; run this inside a project folder")


def load_shots(root: Path) -> dict:
    f = root / "shots.json"
    if not f.exists():
        sys.exit("error: shots.json missing (scripts/shots.py detect)")
    return json.loads(f.read_text(encoding="utf-8"))


def load_plan(root: Path) -> dict:
    f = root / "plan.json"
    if not f.exists():
        sys.exit("error: plan.json missing (scripts/plan.py windows)")
    return json.loads(f.read_text(encoding="utf-8"))


def save_plan(root: Path, plan: dict) -> None:
    (root / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- length and limits

def length_rule(profile: dict, strategy: str) -> dict:
    """How this strategy's output length is counted: the strategy's own rule, else the model's."""
    own = profile["strategies"][strategy].get("length")
    return dict(own) if own else dict(profile["output"]["length"])


def carrier_role(strategy: str) -> str | None:
    needs = STRATEGIES[strategy]["needs"]
    return next((r for r in ("motion", "source", "first_pass") if r in needs), None)


def window_limits(profile: dict, strategy: str, src_fps: Fraction) -> tuple[float, float, list[str]]:
    """(shortest, longest) window in seconds for this model and strategy, with the reasons for the cap."""
    rule = length_rule(profile, strategy)
    fps = profile["output"].get("fps") or float(src_fps)
    lo, caps = 0.0, []
    if rule["unit"] == "seconds":
        lo = float(rule.get("min", 0))
        if rule.get("max"):
            caps.append((float(rule["max"]), "the model's longest output"))
    elif rule["unit"] == "frames":
        lo = (rule.get("min") or 0) / fps
        if rule.get("max"):
            caps.append((rule["max"] / fps, "the model's longest output"))
    else:
        lo = float(rule.get("min_s") or 0)
        if rule.get("max_s"):
            caps.append((float(rule["max_s"]), "the longest input video"))
    role = carrier_role(strategy)
    for name in slots_for(profile, strategy, role)[:1] if role else []:
        slot = profile["slots"][name]
        if "each_s" in slot:
            lo = max(lo, float(slot["each_s"][0]))
            caps.append((float(slot["each_s"][1]), f"one {name} input"))
        if "total_s" in slot:
            caps.append((float(slot["total_s"]), f"the {name} inputs together"))
    practical = (profile.get("practical") or {}).get("max_s")
    if practical:
        caps.append((float(practical), "the practical cap: " + (profile["practical"].get("note") or "")))
    if not caps:
        return lo, float("inf"), ["no stated maximum"]
    hi = min(c for c, _ in caps)
    return lo, hi, [why for c, why in caps if c == hi]


def request_length(profile: dict, strategy: str, seconds: float, src_fps: Fraction) -> tuple[dict, list[str]]:
    """What to ask the model for so the output covers `seconds` of source, and what goes wrong."""
    rule, problems = length_rule(profile, strategy), []
    fps = profile["output"].get("fps")
    if rule["unit"] == "seconds":
        step = rule.get("step") or 1
        ask = max(float(rule.get("min", 0)), math.ceil(seconds / step - 1e-9) * step)
        if rule.get("max") and ask > rule["max"] + 1e-9:
            problems.append(f"needs {ask:g} s, the model makes at most {rule['max']:g} s")
        out = {"unit": "seconds", "seconds": ask, "pad_s": round(ask - seconds, 4)}
    elif rule["unit"] == "frames":
        need = math.ceil(seconds * fps - 1e-6)
        mult, off = rule["multiple"], rule.get("offset", 0)
        frames = mult * max(0, math.ceil((need - off) / mult)) + off
        while rule.get("min") and frames < rule["min"]:
            frames += mult
        if rule.get("max") and frames > rule["max"]:
            problems.append(f"needs {frames} frames, the model makes at most {rule['max']}")
        out = {"unit": "frames", "frames": frames, "fps": fps, "seconds": round(frames / fps, 4),
               "real_frames": need, "pad_frames": frames - need}
    else:
        # The output is as long as the video sent. A window under the minimum is sent with its last
        # frame held up to the minimum, and the extra output is cut off afterwards.
        ask = max(seconds, float(rule.get("min_s") or 0))
        if rule.get("max_s") and seconds > rule["max_s"] + 1e-9:
            problems.append(f"the input is {seconds:.2f} s, longer than the model's {rule['max_s']:g} s")
        out = {"unit": "input", "seconds": round(ask, 4), "pad_s": round(ask - seconds, 4)}
    practical = (profile.get("practical") or {}).get("max_s")
    if practical and seconds > practical + 1e-9:
        problems.append(f"{seconds:.2f} s is over the practical cap of {practical:g} s ({profile['practical'].get('note', '')})")
    return out, problems


def count_problems(profile: dict, counts: dict[str, int]) -> list[str]:
    """Slot maxima and the rules between slots, for a count of inputs per slot."""
    problems, slots = [], profile["slots"]
    for name, n in counts.items():
        if n and "max" in slots[name] and n > slots[name]["max"]:
            problems.append(f"{n} inputs for '{name}', the model takes {slots[name]['max']}")
    for rule in profile.get("rules") or []:
        if "total" in rule:
            n = sum(counts.get(s, 0) for s in rule["total"])
            if n > rule["max"]:
                problems.append(f"{n} inputs across {'+'.join(rule['total'])}, the model takes {rule['max']} together")
        elif "exclusive" in rule:
            used = [g for g in rule["exclusive"] if any(counts.get(s, 0) for s in g)]
            if len(used) > 1:
                problems.append("cannot mix " + " with ".join("/".join(g) for g in used))
        elif "needs" in rule and counts.get(rule["needs"], 0) and not counts.get(rule["with"], 0):
            problems.append(f"'{rule['needs']}' needs '{rule['with']}'")
    return problems


def label_for(profile: dict, slot: str, n: int, language: str | None) -> str:
    labels = profile["slots"][slot].get("label") or {}
    if not labels or (profile.get("prompt") or {}).get("numbering") == "none":
        return ""
    text = labels.get(language) if language in labels else next(iter(labels.values()))
    return text.format(n=n)


# ---------------------------------------------------------------- assignment

def window_shots(window: dict, shots: dict) -> list[dict]:
    by_id = {s["id"]: s for s in shots["shots"]}
    missing = [i for i in window["shots"] if i not in by_id]
    if missing:
        sys.exit(f"error: window {window['id']} names shots that are not in shots.json: {', '.join(missing)}")
    return [by_id[i] for i in window["shots"]]


def anchor_frame(inp: dict, window: dict, shots: dict) -> int:
    """An anchor's frame counted from the window's first frame."""
    shot = next(s for s in shots["shots"] if s["id"] == inp["shot"])
    return shot["start"] - window["start"] + int(inp.get("shot_frame", 0))


def assign(profile: dict, strategy: str, window: dict, shots: dict, language: str | None = None) -> tuple[dict, list[str], list[str]]:
    """Put every input of a window into a slot of the model. Returns (computed, problems, warnings)."""
    fps = Fraction(shots["fps"])
    members = window_shots(window, shots)
    frames = sum(s["frames"] for s in members)
    seconds = float(frames / fps)
    problems, warnings = [], []
    if [s["id"] for s in members] != [s["id"] for s in shots["shots"]][shots["shots"].index(members[0]):shots["shots"].index(members[0]) + len(members)]:
        problems.append("its shots are not consecutive in shots.json: a window is one continuous stretch of the source")
    if window.get("start") != members[0]["start"] or window.get("end") != members[-1]["end"]:
        problems.append(f"start/end {window.get('start')}-{window.get('end')} do not match its shots "
                        f"({members[0]['start']}-{members[-1]['end']})")
    ask, length_problems = request_length(profile, strategy, seconds, fps)
    problems += length_problems
    model_fps = ask.get("fps") or profile["output"].get("fps") or float(fps)
    out_seconds = ask["seconds"]

    spec = STRATEGIES[strategy]
    slots = profile["slots"]
    used: dict[str, list[dict]] = {name: [] for name in slots}
    rows, unplaced, over_seconds = [], [], False
    inputs = sorted(enumerate(window.get("inputs") or []), key=lambda p: (
        ORDER.get(p[1].get("role"), 9),
        anchor_frame(p[1], window, shots) if p[1].get("role") == "anchor" and p[1].get("shot") else p[0]))
    roles_present = {i.get("role") for _, i in inputs}
    for need in spec["needs"]:
        if need not in roles_present:
            problems.append(f"the {strategy} strategy needs a '{need}' input and the window has none")
    for _, inp in inputs:
        role = inp.get("role")
        if role not in spec["needs"] + spec["may"]:
            problems.append(f"'{role}' is not an input of the {strategy} strategy ({inp.get('path')})")
            continue
        targets = slots_for(profile, strategy, role)
        if not targets:
            problems.append(f"this model has no slot for '{role}' under {strategy} ({inp.get('path')}); drop it or change the plan")
            continue
        row = dict(inp)
        chosen = None
        if role == "anchor":
            if not inp.get("shot"):
                problems.append(f"anchor {inp.get('path')} names no shot")
                continue
            wf = anchor_frame(inp, window, shots)
            if not 0 <= wf < frames:
                problems.append(f"anchor {inp.get('path')} sits at frame {wf}, outside the window's {frames} frames")
                continue
            action = next((s.get("action", "replace") for s in members if s["id"] == inp["shot"]), None)
            if inp.get("original") and action != "keep":
                problems.append(f"anchor {inp.get('path')} is an original still, and {inp['shot']} is not a kept shot: "
                                "an original frame of a replaced shot shows the person being replaced")
                continue
            t = float(wf / fps)
            row["window_frame"], row["second"] = wf, round(t, 3)
            for name in targets:
                at = slots[name].get("at")
                if "max" in slots[name] and len(used[name]) >= slots[name]["max"]:
                    continue
                if at == "first" and wf != 0:
                    continue
                if at == "last" and wf < frames - 2:
                    continue
                chosen = name
                break
            if chosen is None:
                why = "every slot that takes anchors is full" if any(not slots[n].get("at") or slots[n].get("at") in ("frame", "seconds", "fraction")
                                                                       for n in targets) else "this model only takes the window's first (or last) frame"
                problems.append(f"no room for anchor {inp.get('path')} at {t:.2f} s: {why}")
                unplaced.append("anchor")
                continue
            at = slots[chosen].get("at")
            if at == "frame":
                last = (ask.get("frames") or round(out_seconds * model_fps)) - 1
                row["at"] = {"frame": min(last, round(t * model_fps))}
            elif at == "seconds":
                row["at"] = {"seconds": round(t, 3)}
            elif at == "fraction":
                row["at"] = {"fraction": round(t / seconds, 4)}
            elif at in ("first", "last"):
                row["at"] = {at: True}
        else:
            chosen = next((n for n in targets if "max" not in slots[n] or len(used[n]) < slots[n]["max"]), None)
            if chosen is None:
                problems.append(f"no room for {role} {inp.get('path')}: slot '{targets[0]}' takes {slots[targets[0]].get('max')}")
                unplaced.append(role)
                continue
        row["slot"] = chosen
        used[chosen].append(row)
        rows.append(row)

    counts = {name: len(v) for name, v in used.items()}
    over_rules = count_problems(profile, counts)
    problems += over_rules

    # Numbering and labels. Per slot, in the order sent; or one running number for all labelled inputs.
    numbering = (profile.get("prompt") or {}).get("numbering", "per_slot")
    running = 0
    for name in slots:
        for i, row in enumerate(used[name], 1):
            running += 1
            row["n"] = i
            row["label"] = label_for(profile, name, running if numbering == "global" else i, language)

    # Video inputs: carriers are conformed to the request length, a first pass keeps its own.
    for name, items in used.items():
        slot = slots[name]
        if slot["takes"] != "video" or not items:
            continue
        total = 0.0
        for row in items:
            secs = float(row.get("seconds") or out_seconds) if row["role"] == "first_pass" else out_seconds
            row["sent_seconds"] = round(secs, 3)
            total += secs
            if "each_s" in slot and not slot["each_s"][0] - 1e-6 <= secs <= slot["each_s"][1] + 1e-6:
                problems.append(f"{row['role']} video would be {secs:.2f} s; '{name}' takes {slot['each_s'][0]:g}-{slot['each_s'][1]:g} s each")
        if "total_s" in slot and total > slot["total_s"] + 1e-6:
            over_seconds = True
            problems.append(f"the '{name}' videos add up to {total:.2f} s; the model takes {slot['total_s']:g} s together"
                            + (" (drop the scene video or shorten the window)" if any(r["role"] == "scene" for r in items) else ""))

    # Coverage: who is on screen, and does every replaced shot have a picture of the result.
    replaced = [s for s in members if s.get("action", "replace") == "replace"]
    on_screen = list(dict.fromkeys(c for s in replaced for c in s.get("characters", [])))
    have_identity = {r.get("character") for r in rows if r["role"] == "identity"}
    anchored = {r["shot"] for r in rows if r["role"] == "anchor"}
    identity_slots = slots_for(profile, strategy, "identity")
    for c in on_screen:
        if identity_slots and c not in have_identity:
            problems.append(f"character {c} is on screen and has no identity input")
    if strategy == "animate" and len(on_screen) > 1:
        problems.append(f"the animate strategy carries one performer per request and this window shows {len(on_screen)} "
                        f"({', '.join(on_screen)}): use another strategy for these shots, or make one pass per performer by hand")
    if not identity_slots and on_screen:
        warnings.append("this model has no slot for character pictures here: identity rests on the anchors alone, "
                        "so every character needs a clear anchor of their face")
    if slots_for(profile, strategy, "anchor"):
        one_only = all(slots[n].get("at") in ("first", "last") for n in slots_for(profile, strategy, "anchor"))
        for s in replaced:
            if s["id"] not in anchored and not (one_only and s is not replaced[0]):
                (problems if strategy in ("control", "keyframes") else warnings).append(
                    f"{s['id']} is replaced and has no anchor in this window")
    if not replaced:
        warnings.append("no replaced shot in this window")

    timeline, at = [], 0
    for s in members:
        a, b = float(at / fps), float((at + s["frames"]) / fps)
        timeline.append({"id": s["id"], "action": s.get("action", "replace"), "characters": s.get("characters", []),
                         "from_s": round(a, 3), "to_s": round(b, 3), "frames": s["frames"],
                         "from_frame": round(a * model_fps), "to_frame": round(b * model_fps)})
        at += s["frames"]

    price = (profile["channel"].get("price") or {})
    cost = None
    if profile["channel"].get("kind") == "local" or price.get("per_output_s") is not None:
        cost = float(price.get("per_output_s") or 0) * out_seconds + float(price.get("per_request") or 0)
        if price.get("per_input_video_s"):
            for name, items in used.items():
                if slots[name]["takes"] == "video":
                    for row in items:
                        secs = row["sent_seconds"]
                        cost += price["per_input_video_s"] * (math.ceil(secs - 1e-9) if price.get("round_up_each_input") else secs)
        cost = round(cost, 4)
    else:
        warnings.append("the channel's price is not known; put it into video.overrides (channel.price) before asking for a budget")

    computed = {"frames": frames, "seconds": round(seconds, 4), "request": ask, "model_fps": model_fps,
                "inputs": rows, "counts": {k: v for k, v in counts.items() if v}, "shots": timeline,
                "characters": on_screen, "cost_estimate": cost, "currency": price.get("currency", ""),
                "minutes_estimate": price.get("minutes_per_request")}
    if unplaced or over_rules or over_seconds:
        computed["does_not_fit"] = {"unplaced": sorted(set(unplaced)), "rules": bool(over_rules), "video_seconds": over_seconds}
    return computed, problems, warnings


def lint_prompt(text: str, computed: dict, profile: dict) -> list[str]:
    """Labels the prompt uses must be inputs that are really sent, and every labelled input must be named."""
    problems = []
    max_chars = (profile.get("prompt") or {}).get("max_chars")
    if max_chars and len(text) > max_chars:
        problems.append(f"{len(text)} characters, the model reads at most {max_chars}")
    if max_chars == 0 and text.strip():
        problems.append("this model takes no text prompt: remove the file, or it will be mistaken for something that was sent")
    if re.search(r"【[^】]*】", text):
        problems.append("unfilled template fields: " + " ".join(sorted(set(re.findall(r"【[^】]*】", text)))[:4]))
    if re.search(r"sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}|Bearer\s+[A-Za-z0-9._-]{16,}", text):
        problems.append("looks like it contains a credential")
    sent: dict[str, set[int]] = {}
    for row in computed["inputs"]:
        if row.get("label"):
            sent.setdefault(row["slot"], set()).add(row["n"])
    for name, slot in profile["slots"].items():
        for template in (slot.get("label") or {}).values():
            pattern = re.escape(template).replace(r"\{n\}", r"\s*(\d+)").replace(r"\ ", r"\s*")
            named = {int(m) for m in re.findall(pattern, text, flags=re.I)}
            if (profile.get("prompt") or {}).get("numbering") == "global":
                continue
            extra = sorted(named - sent.get(name, set()))
            if extra:
                problems.append("names " + ", ".join(template.format(n=n) for n in extra) + f" but the request sends {len(sent.get(name, set()))} of that kind")
    for row in computed["inputs"]:
        if row.get("label") and row["label"].replace(" ", "").lower() not in text.replace(" ", "").lower():
            problems.append(f"never names {row['label']} ({row['role']}: {row.get('path')}); every input needs its job stated once")
    return problems


# ---------------------------------------------------------------- windows

def minimal_counts(profile: dict, strategy: str, replaced: int, characters: int) -> list[str]:
    """Would the smallest sensible packing fit: one carrier, one picture per character, one anchor per replaced shot?"""
    counts = {name: 0 for name in profile["slots"]}
    role = carrier_role(strategy)
    for name in slots_for(profile, strategy, role)[:1] if role else []:
        counts[name] += 1
    for name in slots_for(profile, strategy, "identity")[:1]:
        counts[name] += characters
    left = replaced
    targets = slots_for(profile, strategy, "anchor")
    for name in targets:
        slot = profile["slots"][name]
        room = max(0, slot["max"] - counts[name]) if "max" in slot else left
        take = min(left, room)
        counts[name] += take
        left -= take
    problems = count_problems(profile, counts)
    if left and targets and strategy in ("control", "keyframes"):
        problems.append(f"{left} replaced shots would have no anchor")
    return problems


SHORT_EDGE_S = 0.5   # a shot shorter than this at a window's edge tends to come out frozen or swallowed


def propose(shots: dict, profile: dict, strategy: str, max_s: float | None, gap_s: float) -> tuple[list[dict], list[str]]:
    fps = Fraction(shots["fps"])
    lo, hi, why = window_limits(profile, strategy, fps)
    if max_s:
        hi = min(hi, max_s)
    keeps_cuts = (profile.get("behaviour") or {}).get("keeps_cuts", {}).get("value")
    anchor_slots = slots_for(profile, strategy, "anchor")
    one_shot = keeps_cuts is False or strategy in ("keyframes", "animate") or (
        anchor_slots and strategy != "edit" and all(profile["slots"][n].get("at") in ("first", "last") for n in anchor_slots))
    items = shots["shots"]
    is_rep = lambda s: s.get("action", "replace") == "replace"
    notes = []
    # Choose all window boundaries together (not greedily): as few windows as possible, then no window that ends or
    # starts on a very short shot (the model settles late at a window's edge, so a short shot there comes out
    # frozen or swallowed), no window under the model's minimum, and windows of similar length.
    reps = [k for k, s in enumerate(items) if is_rep(s)]
    short = lambda s: float(s["frames"] / fps) < SHORT_EDGE_S
    def cost(p: int, q: int, secs: float) -> float:
        first, last = items[reps[p]], items[reps[q]]
        return (1.0 + 0.6 * short(last) + 0.3 * short(first) + (2.0 if secs < lo - 1e-9 else 0.0)
                + (0.05 * (secs / hi) ** 2 if hi != float("inf") else 0.0))
    best = [(0.0, -1)] + [(float("inf"), -1)] * len(reps)
    for q in range(len(reps)):
        frames, chars = 0, set()
        for p in range(q, -1, -1):
            if p < q:
                gap = sum(items[m]["frames"] for m in range(reps[p] + 1, reps[p + 1]))
                if one_shot or float(gap / fps) > gap_s:
                    break
                frames += gap
            frames += items[reps[p]]["frames"]
            chars |= set(items[reps[p]].get("characters", []))
            secs = float(frames / fps)
            if p < q and (secs > hi + 1e-9 or minimal_counts(profile, strategy, q - p + 1, len(chars))):
                break
            c = best[p][0] + cost(p, q, secs)
            if c < best[q + 1][0]:
                best[q + 1] = (c, p)
    spans, q = [], len(reps)
    while q > 0:
        p = best[q][1]
        spans.append([reps[p], reps[q - 1]])
        q = p
    spans.reverse()
    # A window shorter than the model's minimum takes neighbouring kept shots before it is padded.
    for k, (a, b) in enumerate(spans):
        total = lambda a, b: float(sum(s["frames"] for s in items[a:b + 1]) / fps)
        right = spans[k + 1][0] if k + 1 < len(spans) else len(items)
        left = spans[k - 1][1] if k else -1
        while total(a, b) < lo - 1e-9 and b + 1 < right and total(a, b + 1) <= hi + 1e-9:
            b += 1
        while total(a, b) < lo - 1e-9 and a - 1 > left and total(a - 1, b) <= hi + 1e-9:
            a -= 1
        # A short replaced shot at the edge gets a kept neighbour as a buffer, so it is not the window's first or last
        # shot (the kept frames are generated too, then replaced by the original at assembly).
        if is_rep(items[b]) and short(items[b]):
            m = b
            while m + 1 < right and not is_rep(items[m + 1]) and total(a, m + 1) <= hi + 1e-9 and total(b + 1, m) < SHORT_EDGE_S:
                m += 1
            b = m
        if is_rep(items[a]) and short(items[a]):
            m = a
            while m - 1 > left and not is_rep(items[m - 1]) and total(m - 1, b) <= hi + 1e-9 and total(m, a - 1) < SHORT_EDGE_S:
                m -= 1
            a = m
        spans[k] = [a, b]
    edges = [items[x]["id"] for a, b in spans for x in (a, b) if is_rep(items[x]) and short(items[x])]
    if edges:
        notes.append("short replaced shots still at a window's edge (no better split within the limits): "
                     + ", ".join(dict.fromkeys(edges)) + "; pin them and check their cuts first")
    windows = []
    for n, (a, b) in enumerate(spans, 1):
        members = items[a:b + 1]
        secs = float(sum(s["frames"] for s in members) / fps)
        w = {"id": f"w{n:02d}", "shots": [s["id"] for s in members], "start": members[0]["start"], "end": members[-1]["end"],
             "inputs": [], "prompt": f"prompts/video/w{n:02d}.md", "seed": 1}
        if secs > hi + 1e-9:
            notes.append(f"{w['id']}: {members[0]['id']} alone is {secs:.2f} s, over the {hi:g} s this model can do in one request "
                         f"({'; '.join(why)}). Split the shot at a pause in shots.json, or use a model with a longer output.")
        elif secs < lo - 1e-9:
            notes.append(f"{w['id']}: {secs:.2f} s is under the model's {lo:g} s minimum and has no neighbouring footage to take in; "
                         "its carrier will be padded with the last frame and the prompt must say the action ends early.")
        windows.append(w)
    if one_shot:
        notes.append("one shot per window: this model or strategy does not carry a cut inside one request")
    if hi == float("inf"):
        notes.append("the card states no maximum length: keep windows short until a probe shows what the model holds (plan.py windows --max-s)")
    else:
        notes.append(f"window length {lo:g}-{hi:g} s; the cap comes from " + "; ".join(why))
    return windows, notes


# ---------------------------------------------------------------- fill

def find_image(folder: Path, stems: list[str]) -> Path | None:
    for stem in stems:
        for ext in IMG:
            f = folder / f"{stem}{ext}"
            if f.exists():
                return f
    return None


def discover_anchors(root: Path, shot: str) -> tuple[list[tuple[int, Path]], str]:
    """Repainted anchors of one shot as (frame within the shot, file). Two naming styles are read."""
    g = root / "guides"
    found: dict[int, tuple[int, Path]] = {}
    for f in sorted(g.glob(f"{shot}-f*-guide*")) if g.is_dir() else []:
        m = re.fullmatch(rf"{re.escape(shot)}-f(\d+)-guide(?:-v(\d+))?", f.stem)
        if m and f.suffix.lower() in IMG:
            frame, version = int(m.group(1)), int(m.group(2) or 1)
            if frame not in found or version > found[frame][0]:
                found[frame] = (version, f)
    if found:
        return [(frame, f) for frame, (_, f) in sorted(found.items())], ""
    old = sorted(f for f in (g.glob(f"{shot}-guide-*") if g.is_dir() else []) if f.suffix.lower() in IMG and re.fullmatch(rf"{re.escape(shot)}-guide-\d+", f.stem))
    stills = sorted(int(m.group(1)) for f in (g.glob(f"{shot}-f*") if g.is_dir() else [])
                    if (m := re.fullmatch(rf"{re.escape(shot)}-f(\d+)", f.stem)) and f.suffix.lower() in IMG)
    if old and len(old) == len(stills):
        return list(zip(stills, old)), ""
    if old:
        return [], (f"{shot}: {len(old)} repainted frames named {shot}-guide-N but {len(stills)} original stills; "
                    f"name each repaint after its still ({shot}-f00069-guide.png) or set shot_frame by hand in plan.json")
    return [], ""


def discover_kept(root: Path, shot: str) -> list[tuple[int, Path]]:
    """Original stills of a kept shot, cleaned of marks and not repainted: guides/<shot>-f<frame>-keep[-vN].<ext>."""
    g = root / "guides"
    found: dict[int, tuple[int, Path]] = {}
    for f in sorted(g.glob(f"{shot}-f*-keep*")) if g.is_dir() else []:
        m = re.fullmatch(rf"{re.escape(shot)}-f(\d+)-keep(?:-v(\d+))?", f.stem)
        if m and f.suffix.lower() in IMG:
            frame, version = int(m.group(1)), int(m.group(2) or 1)
            if frame not in found or version > found[frame][0]:
                found[frame] = (version, f)
    return [(frame, f) for frame, (_, f) in sorted(found.items())]


def identity_files(root: Path, cid: str, faceless: bool, outfit: str | None) -> dict[str, Path | None]:
    s = root / "sheets"
    body = [f"{cid}-turnaround-{outfit}"] if outfit else []
    return {
        "both": find_image(s, ([f"{cid}-sheet-{outfit}"] if outfit else []) + [f"{cid}-sheet", f"{cid}-head-with-turnaround"]),
        "face": None if faceless else find_image(s, [f"{cid}-head"]),
        "body": find_image(s, body + [f"{cid}-turnaround"]),
    }


def fill_window(root: Path, cfg: dict, profile: dict, strategy: str, window: dict, shots: dict) -> list[str]:
    """Write the window's inputs from the project's files, reduced step by step until the model takes them."""
    members = window_shots(window, shots)
    replaced = [s for s in members if s.get("action", "replace") == "replace"]
    notes: list[str] = []
    rel = lambda p: str(p.relative_to(root))
    carriers = []
    role = carrier_role(strategy)
    if role in CARRIER_DIR:
        f = root / CARRIER_DIR[role] / f"{window['id']}.mp4"
        carriers.append({"role": role, "path": rel(f)})
        if not f.exists():
            notes.append(f"{rel(f)} does not exist yet: build it with `conform.py join plan.json --role {role}`")
    scene = root / "masked" / f"{window['id']}.mp4"
    want_scene = scene.exists() and bool(slots_for(profile, strategy, "scene"))

    cast = {c["id"]: c for c in cfg.get("cast", [])}
    on_screen = list(dict.fromkeys(c for s in replaced for c in s.get("characters", [])))
    files = {}
    for cid in on_screen:
        outfits = {(s.get("outfits") or {}).get(cid) for s in replaced if cid in s.get("characters", [])} - {None}
        files[cid] = identity_files(root, cid, bool(cast.get(cid, {}).get("faceless")), outfits.pop() if len(outfits) == 1 else None)
        if len(outfits) > 0:
            notes.append(f"{cid} wears more than one outfit in this window; one body sheet was taken, check it")

    anchors_all = []
    for s in replaced:
        found, complaint = discover_anchors(root, s["id"])
        if complaint:
            notes.append(complaint)
        anchors_all += [{"role": "anchor", "shot": s["id"], "shot_frame": frame, "path": rel(f)} for frame, f in found]
    for s in members:
        if s.get("action") == "keep":         # a kept shot may be anchored with its own frame, so the model holds the cut
            anchors_all += [{"role": "anchor", "shot": s["id"], "shot_frame": frame, "path": rel(f), "original": True}
                            for frame, f in discover_kept(root, s["id"])]

    def identity(merged: bool) -> list[dict]:
        out = []
        for cid in on_screen:
            f = files[cid]
            if merged and f["both"]:
                out.append({"role": "identity", "character": cid, "part": "both", "path": rel(f["both"])})
            elif not merged and (f["face"] or f["body"]):
                out += [{"role": "identity", "character": cid, "part": part, "path": rel(f[part])} for part in ("face", "body") if f[part]]
            elif f["both"]:
                out.append({"role": "identity", "character": cid, "part": "both", "path": rel(f["both"])})
            elif f["face"] or f["body"]:
                out += [{"role": "identity", "character": cid, "part": part, "path": rel(f[part])} for part in ("face", "body") if f[part]]
            else:
                notes.append(f"no sheet found for {cid} in sheets/ ({cid}-sheet, {cid}-head, {cid}-turnaround)")
        return out

    def first_per_shot(anchors: list[dict]) -> list[dict]:
        seen, keep = set(), []
        for a in sorted(anchors, key=lambda a: (a["shot"], a["shot_frame"])):
            if a["shot"] not in seen:
                seen.add(a["shot"])
                keep.append(a)
        return keep

    has_identity_slot = bool(slots_for(profile, strategy, "identity"))
    has_anchor_slot = bool(slots_for(profile, strategy, "anchor"))
    merged, with_scene, anchors, reduced, fits = False, want_scene, anchors_all, [], False
    can_merge = has_identity_slot and identity(True) != identity(False)
    while True:
        seen = len(notes)
        inputs = list(carriers)
        if with_scene:
            inputs.append({"role": "scene", "path": rel(scene)})
        if has_identity_slot:
            inputs += identity(merged)
        del notes[seen:]                      # identity() repeats its "no sheet found" note on every pass
        if has_anchor_slot:
            inputs += anchors
        computed, _, _ = assign(profile, strategy, dict(window, inputs=inputs), shots)
        bad = computed.get("does_not_fit")
        if not bad:
            fits = True
            break
        left = set(bad["unplaced"])
        # Each step answers a cause, cheapest loss first: a second video when the videos are too long together,
        # then the stills of kept shots, two sheets per character, the scene video, anchors beyond one per shot.
        if with_scene and (bad["video_seconds"] or left & {"scene", "motion", "source"}):
            with_scene = False
            reduced.append("the scene video dropped")
        elif any(a.get("original") for a in anchors) and (left & {"identity", "anchor"} or bad["rules"]):
            anchors = [a for a in anchors if not a.get("original")]
            reduced.append("the stills of kept shots dropped")
        elif can_merge and not merged and (left & {"identity", "anchor"} or bad["rules"]):
            merged = True
            reduced.append("each character's sheets merged into one picture")
        elif with_scene and bad["rules"]:
            with_scene = False
            reduced.append("the scene video dropped")
        elif len(first_per_shot(anchors)) < len(anchors) and (left & {"identity", "anchor"} or bad["rules"]):
            anchors = first_per_shot(anchors)
            reduced.append("extra anchors dropped, one per replaced shot kept")
        else:
            break
    if has_identity_slot:
        identity(merged)                      # once more, for its notes
    if not fits:
        notes.append("the inputs still do not fit after every reduction: " + (
            "split this window at a cut (edit plan.json or rerun `plan.py windows --max-s`)" if len(replaced) > 1 else
            "this model cannot take what this one shot needs; `plan.py check` says what is over"))
    if not has_identity_slot and on_screen:
        notes.append("no slot for character pictures on this model: identity rests on the anchors")
    window["inputs"] = inputs
    window["reduced"] = reduced
    notes[:] = list(dict.fromkeys(notes))
    if window["reduced"]:
        notes.append("reduced to fit the model: " + "; ".join(window["reduced"]) + " (say so in the confirmation pack)")
    return notes


# ---------------------------------------------------------------- commands

def cmd_windows(args) -> None:
    root = project_root(Path(args.project))
    if (root / "plan.json").exists() and not args.force:
        sys.exit("plan.json exists. It may hold your edits; pass --force to replace it, or edit it and run `plan.py check`.")
    profile, strategy = project_profile(root)
    shots = load_shots(root)
    windows, notes = propose(shots, profile, strategy, args.max_s, args.gap)
    video = json.loads((root / "viralfactory.json").read_text(encoding="utf-8"))["video"]
    plan = {"schema": SCHEMA, "made": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
            "model": profile["model"], "channel": profile["channel"]["id"], "strategy": strategy,
            "size": video.get("size") or profile["channel"].get("default_size") or "", "language": video.get("language") or "", "params": {},
            "windows": windows}
    save_plan(root, plan)
    fps = Fraction(shots["fps"])
    by_id = {s["id"]: s for s in shots["shots"]}
    for w in windows:
        members = [by_id[i] for i in w["shots"]]
        secs = float(sum(s["frames"] for s in members) / fps)
        rep = sum(1 for s in members if s.get("action", "replace") == "replace")
        print(f"{w['id']}  {secs:6.2f} s  {len(members)} shots ({rep} replaced)  {members[0]['id']}..{members[-1]['id']}")
    for n in notes:
        print("note: " + n)
    print(f"\n{len(windows)} windows -> plan.json ({profile['name']} via {profile['channel']['id']}, {strategy}). "
          "Next: build the carriers, then `plan.py fill` and `plan.py check`.")


def cmd_fill(args) -> None:
    root = project_root(Path(args.project))
    profile, strategy = project_profile(root)
    shots, plan = load_shots(root), load_plan(root)
    cfg = json.loads((root / "viralfactory.json").read_text(encoding="utf-8"))
    for w in plan["windows"]:
        if args.windows and w["id"] not in args.windows:
            continue
        if w.get("inputs") and not args.refill:
            print(f"{w['id']}  kept as written ({len(w['inputs'])} inputs); --refill replaces them")
            continue
        notes = fill_window(root, cfg, profile, strategy, w, shots)
        kinds = {}
        for i in w["inputs"]:
            kinds[i["role"]] = kinds.get(i["role"], 0) + 1
        print(f"{w['id']}  " + ", ".join(f"{n} {r}" for r, n in kinds.items()))
        for n in notes:
            print("  note: " + n)
    save_plan(root, plan)


def check_plan(root: Path) -> tuple[dict, list[str], list[str]]:
    """Validate plan.json and return (plan with computed values, problems, warnings)."""
    profile, strategy = project_profile(root)
    shots, plan = load_shots(root), load_plan(root)
    problems, warnings = [], []
    if (plan.get("model"), plan.get("channel"), plan.get("strategy")) != (profile["model"], profile["channel"]["id"], strategy):
        problems.append(f"plan: plan.json was made for {plan.get('model')}/{plan.get('channel')}/{plan.get('strategy')} but the project now "
                        f"uses {profile['model']}/{profile['channel']['id']}/{strategy}: plan again (`plan.py windows --force`)")
    status = profile["strategies"][strategy].get("status")
    if status == "avoid":
        problems.append(f"plan: strategy '{strategy}' is marked avoid on this model: {profile['strategies'][strategy].get('note', '')}")
    sizes = [str(s) for s in profile["output"].get("sizes", [])]
    if not plan.get("size"):
        problems.append(f"plan: plan.json has no size; choose one of {', '.join(sizes)} (closest to the source at or above it)")
    elif sizes and "input" not in sizes and str(plan["size"]).lower() not in [x.lower() for x in sizes]:
        problems.append(f"plan: size {plan['size']} is not one this model makes: {', '.join(sizes)}")
    seen_shots: dict[str, str] = {}
    for w in plan["windows"]:
        for sid in w["shots"]:
            if sid in seen_shots:
                problems.append(f"plan: {sid} is in two windows ({seen_shots[sid]} and {w['id']})")
            seen_shots[sid] = w["id"]
        computed, p, wn = assign(profile, strategy, w, shots, plan.get("language") or None)
        for inp in computed["inputs"]:
            if inp.get("path") and not (root / inp["path"]).exists():
                p.append(f"{inp['path']} does not exist")
        prompt = root / (w.get("prompt") or "")
        if w.get("prompt") and prompt.is_file():
            p += [f"{w['prompt']}: {x}" for x in lint_prompt(prompt.read_text(encoding="utf-8"), computed, profile)]
        w["computed"] = computed
        problems += [f"{w['id']}: {x}" for x in p]
        warnings += [f"{w['id']}: {x}" for x in wn]
    for s in shots["shots"]:
        if s.get("action", "replace") == "replace" and s["id"] not in seen_shots:
            problems.append(f"coverage: {s['id']} is replaced and is in no window")
    price = profile["channel"].get("price") or {}
    if price.get("size") and plan.get("size") and str(price["size"]).lower() != str(plan["size"]).lower():
        warnings.append(f"plan: the price on the card is for {price['size']}; at {plan['size']} it may differ. "
                        "Read the service's price and put it into video.overrides (channel.price)")
    plan["profile"] = profile
    return plan, problems, warnings


def blocking(problems: list[str], window_ids: list[str] | None = None) -> list[str]:
    """The problems that stop these windows from being sent (every problem when no window is named).
    A problem starts with its scope: a window id, "plan" (stops every window) or "coverage"."""
    if window_ids is None:
        return list(problems)
    keep = tuple(f"{w}: " for w in window_ids) + ("plan: ",)
    return [x for x in problems if x.startswith(keep)]


def cmd_check(args) -> None:
    root = project_root(Path(args.project))
    plan, problems, warnings = check_plan(root)
    total, minutes, unknown = 0.0, 0.0, False
    for w in plan["windows"]:
        c = w["computed"]
        ask = c["request"]
        length = f"{ask['frames']} frames at {ask['fps']:g} fps" if ask["unit"] == "frames" else (
            f"{ask['seconds']:g} s" if ask["unit"] == "seconds" else "follows the input")
        counts = ", ".join(f"{n} {k}" for k, n in c["counts"].items())
        cost = "price unknown" if c["cost_estimate"] is None else f"{c['cost_estimate']:g} {c['currency']}".strip()
        print(f"{w['id']}  {c['seconds']:6.2f} s -> {length:28} {counts:36} {cost}")
        unknown |= c["cost_estimate"] is None
        total += c["cost_estimate"] or 0
        minutes += c.get("minutes_estimate") or 0
    for x in warnings:
        print("WARN  " + x)
    for x in problems:
        print("FAIL  " + x)
    save_plan(root, plan)
    currency = plan["windows"][0]["computed"]["currency"] if plan["windows"] else ""
    print(f"\n{len(plan['windows'])} windows, one attempt each: " + ("price unknown" if unknown else f"{total:g} {currency}".strip())
          + (f", about {minutes:g} minutes of generation" if minutes else "") + f". {len(problems)} fail, {len(warnings)} warn")
    sys.exit(1 if problems else 0)


def cmd_labels(args) -> None:
    root = project_root(Path(args.project))
    plan, problems, _ = check_plan(root)
    w = next((w for w in plan["windows"] if w["id"] == args.window), None)
    if w is None:
        sys.exit(f"error: no window {args.window} in plan.json")
    c = w["computed"]
    ask = c["request"]
    print(f"{w['id']}: {c['seconds']:.3f} s of source ({c['frames']} frames at {load_shots(root)['fps']} fps)")
    if ask["unit"] == "frames":
        print(f"request: {ask['frames']} frames at {ask['fps']:g} fps = {ask['seconds']:.3f} s (the last {ask['pad_frames']} frames are padding)")
    elif ask["unit"] == "seconds":
        print(f"request: {ask['seconds']:g} s" + (f" (the last {ask['pad_s']:.2f} s are padding)" if ask["pad_s"] > 0.01 else ""))
    else:
        print("request: the output follows the input video" + (f" (sent with its last frame held for {ask['pad_s']:.2f} s to reach the model's minimum)" if ask.get("pad_s", 0) > 0.01 else ""))
    print("\ninputs, as the prompt must name them:")
    for r in c["inputs"]:
        where = ""
        if r["role"] == "anchor":
            at = r.get("at") or {}
            where = (f"placed at output frame {at['frame']}" if "frame" in at else f"placed at {at['seconds']:.3f} s" if "seconds" in at
                     else f"placed at {at['fraction']:.3f} of the length" if "fraction" in at else "the first frame" if at.get("first")
                     else "the last frame" if at.get("last") else f"listed; belongs to second {r['second']:.2f}") + (
                         f" ({r['shot']}, kept: its own frame)" if r.get("original") else f" ({r['shot']})")
        who = f"character {r['character']}" + (f" ({r['part']})" if r.get("part") else "") if r["role"] == "identity" else ""
        print(f"  {r.get('label') or '(no label)':14} {r['role']:10} {who or where:44} {r.get('path')}")
    print("\nshots, timed from the window's start:")
    for s in c["shots"]:
        frames = f"output frames {s['from_frame']}-{s['to_frame']}" if ask["unit"] == "frames" else ""
        print(f"  {s['id']:10} {s['action']:8} {s['from_s']:7.3f}-{s['to_s']:.3f} s  {frames:24} {', '.join(s['characters'])}")
    for x in problems:
        if x.startswith(w["id"] + ":"):
            print("FAIL  " + x)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--project", default=".")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("windows"); a.add_argument("--max-s", type=float); a.add_argument("--gap", type=float, default=1.5)
    a.add_argument("--force", action="store_true"); a.set_defaults(fn=cmd_windows)
    a = sub.add_parser("fill"); a.add_argument("windows", nargs="*"); a.add_argument("--refill", action="store_true"); a.set_defaults(fn=cmd_fill)
    a = sub.add_parser("check"); a.set_defaults(fn=cmd_check)
    a = sub.add_parser("labels"); a.add_argument("window"); a.set_defaults(fn=cmd_labels)
    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
