"""Continuity for board shots. A render can start anywhere, including on a transition."""
from pathlib import Path


def problems(shots):
    """The component declaration has already checked individual items."""
    errors, seen, settings = [], set(), {}
    current = None
    for s in shots:
        if s.get("layout") != "board":
            current = None
            continue
        name, prefix = s["board"], f"shot {s['id']}: board {s['board']}"
        if name != current:
            if name in seen:
                errors.append(f"{prefix} must be consecutive")
            seen.add(name)
            current, heading, lines = name, s.get("heading"), 0
            slots, annotations, links = {}, set(), set()
        elif "move" in s or s.get("heading", heading) != heading:
            errors.append(f"{prefix}: move and heading belong on the first shot of a board")
        lines += 1
        if lines > 5:
            errors.append(f"{prefix}: start a new board after five shots")
        for k, default in (("surface", "cork"), ("camera", "front")):
            settings.setdefault(k, s.get(k, default))
            if s.get(k, settings[k]) != settings[k]:
                errors.append(f"{prefix}: use one {k} per film")
        for i, it in enumerate(s["items"]):
            kind = it["kind"]
            where = f"{prefix} items[{i}]"
            if kind in ("mark", "stamp", "link"):
                targets = [it["from"], it["to"]] if kind == "link" else [it["target"]]
                for target in targets:
                    if target not in slots:
                        errors.append(f"{where}: unknown or later piece {target}")
                if kind == "link":
                    pair = frozenset(targets)
                    if len(pair) < 2 or pair in links:
                        errors.append(f"{where}: link two different pieces once")
                    links.add(pair)
                else:
                    key = (kind, it["target"])
                    if key in annotations:
                        errors.append(f"{where}: one {kind} per target")
                    annotations.add(key)
                continue
            key = it["id"]
            if key == "all" or key in slots:
                errors.append(f"{where}: reserved or duplicate piece id {key}")
            free = set(range(1, 7)) - set(slots.values())
            slot = it.get("slot", min(free, default=None))
            if slot not in free:
                errors.append(f"{where}: slot taken or more than six pieces")
            slots[key] = slot
            if kind in ("bar", "line", "radar") and len(it["labels"]) != len(it["values"]):
                errors.append(f"{where}: one label per value")
            figures = it.get("values", [it.get("value", 0)])
            if any(round(v, 2) != v for v in figures):
                errors.append(f"{where}: figures display at most two decimal places")
            if kind == "clipping" and "\n" in it["text"]:
                errors.append(f"{where}: clippings wrap automatically, omit line breaks")
            if kind == "sticky" and "\n" in it["text"]:
                rows = it["text"].split("\n")
                if len(rows) != 2 or any(not x.strip() or len(x) > 8 for x in rows):
                    errors.append(f"{where}: use one line or two rows of 1–8 characters")
        if s.get("aim", "all") != "all" and s["aim"] not in slots:
            errors.append(f"{prefix}: aim at a visible piece or all")
    return errors


def context(root: Path, shots: list, index: int) -> dict:
    """Replay only the settled pieces of this board, or the outgoing board on a move."""
    first = next(s for s in shots if s.get("layout") == "board")
    s = shots[index]
    result = {"surface": first.get("surface", "cork"), "camera": first.get("camera", "front")}
    i = index
    while i and shots[i-1].get("layout") == "board" and shots[i-1]["board"] == s["board"]:
        i -= 1
    result["heading"] = shots[i].get("heading", "")
    result["boardIndex"] = 1 + sum(x.get("layout") == "board" and
                                    (j == 0 or shots[j-1].get("board") != x["board"])
                                    for j, x in enumerate(shots[:i]))
    leaving = i == index and i and shots[i-1].get("layout") == "board" and s.get("move", "cut") != "cut"
    if leaving:
        i -= 1
        while i and shots[i-1].get("layout") == "board" and shots[i-1]["board"] == shots[i]["board"]:
            i -= 1
        result["departing"] = True
        result["oldHeading"] = shots[i].get("heading", "")
    if i < index:
        result["oldAim"] = shots[index-1].get("aim", "all")
        previous = result["previous"] = []
        for shot in shots[i:index]:
            for item in shot["items"]:
                saved = dict(item)
                if item.get("image"):
                    saved["image"] = str((root / item["image"]).resolve())
                previous.append(saved)
    return result
