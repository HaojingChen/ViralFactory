#!/usr/bin/env python3
"""A clip drawn by code, timed by the words of its shot's line.

  clips.py draw PROJECT SHOT PAGE [OUT.mp4] [--seconds S] [--width W --height H] [--data D.json]
                                 the clip (default media/<shot>-<page>.mp4, the film's size, half a second longer than
                                 its shot), and a sheet of its moments just before and at each word to look at
  clips.py still PROJECT SHOT PAGE WHEN OUT.jpg [--width W --height H] [--data D.json]
                                 one moment: a phrase of the line (“二十五”), or seconds into the shot
  clips.py check PROJECT         every such clip against the voice as it is now (exit 1 when one is off)

PAGE is an HTML page whose window.renderAt(t) sets the whole picture for any moment t (from the project's own files, no
network), or a Python script, called with the file to write. Neither writes a word's second down; it asks:

  cue('二十五')      seconds into the clip when the line starts to say it. The phrase as the line is written (二十五) or
                     as its subtitle shows it (25); '番茄#2': the second time it is said; '番茄+0.2s', '番茄-0.1s': that
                     much after or before it. A phrase the line does not say is an error, with the line.
  shotSeconds        the shot's length
  <g data-cue="二十五">            in an HTML page: this thing belongs to that word. When it is first half visible is
                                   measured frame by frame and set against the word.
  <div data-cue="二十五" data-in="pop">   …and it is brought in for you, half visible on the word: fade, pop or rise.
                                   A page of such things needs no renderAt; beside a renderAt it works as well (the
                                   thing's opacity is its own then; an SVG thing only fades, its transform is yours).
  font-family: "LXGW WenKai"       the library's own faces (types/explainer/fonts) are there by name, no @font-face needed
  Python:            import clips; C = clips.mine(); C.cue("二十五"), C.seconds

Beside the clip stands <clip>.clip.json: the page and the words it was drawn to. When the voice changes, vf.py make
draws an HTML clip again by itself (a Python one: it says so, with the command). Needs the study environment, which
hears when each word is said.
"""
from __future__ import annotations

import atexit
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

SPARE = 0.5         # a clip is drawn this much longer than its shot (s), so that it never runs out
MOVED = 0.05        # a word that moved by more than this (s) since the clip was drawn: the clip is out of date
OFF = 0.2           # a thing seen this far (s) from its word is off
SIDE = ".clip.json"


# ---------------------------------------------------------------- the words of a shot, and a phrase among them

def table(doc: dict, s: dict, heard: dict | None, dur: float) -> dict | None:
    """What a page is given: the shot's line letter by letter with the second each is said, as written ("chars") and
    with its numbers as digits ("form"): [letter, seconds into the clip, whether a word starts there]."""
    import cues
    X = cues._x()
    said = cues.line_form(doc, s, heard, dur)
    if not said:
        return None
    line = re.sub(r"\*\*", "", X.spoken(s.get("line", "")))
    times = X.char_times(line, heard, float((heard or {}).get("duration") or dur))
    start, speed = float(s.get("video_start") or 0), float(s.get("video_speed") or 1)
    at = lambda t: round(start + t * speed, 3)
    chars, k = [], 0
    for i, c in enumerate(line):
        if re.match(r"\w", c):
            low = c.lower() if len(c.lower()) == 1 else c
            chars.append([low, at(times[k]), not (i and _latin(line[i - 1]) and _latin(c))])
            k += 1
    form, t, first = said[0], said[1], said[2]
    return {"line": line, "seconds": round(dur, 3), "chars": chars,
            "form": [[c, at(t[i]), first[i] or not _latin(c) or not _latin(form[i - 1])] for i, c in enumerate(form)]}      # 到30: the 3 starts a word


def _latin(c: str) -> bool:
    return bool(re.match(r"[A-Za-z0-9_\u00c0-\u024f]", c))


SHIFT = re.compile(r"\s*([+-]\d*\.?\d+)s$")          # "番茄+0.2s"


def find(tab: dict, phrase: str) -> tuple[str, int, float] | None:
    """(list, place in it, second) of a phrase, "番茄#2" its second time, "番茄+0.2s" a little after it (the page's cue()
    does the same: render.cjs)."""
    m = SHIFT.search(str(phrase))
    if m:
        hit = find(tab, str(phrase)[:m.start()])
        return hit and (hit[0], hit[1], round(max(0.0, hit[2] + float(m.group(1))), 3))
    w, _, n = str(phrase).partition("#")
    want, n = [c for c in w.lower() if re.match(r"\w", c) and c != "_"], int(n) if n.isdigit() else 1
    for name in ("chars", "form") if want else ():
        rows, seen = tab[name], 0
        for i in range(len(rows) - len(want) + 1):
            if not rows[i][2] or any(rows[i + j][0] != c for j, c in enumerate(want)):
                continue
            end = i + len(want)
            if want[0].isdigit() and i and rows[i - 1][0].isdigit() or want[-1].isdigit() and end < len(rows) and rows[end][0].isdigit():
                continue            # part of a longer number
            seen += 1
            if seen == n:
                return name, i, rows[i][1]
    return None


def when(doc: dict, s: dict, heard: dict | None, dur: float, phrase: str) -> float | None:
    """The second of its shot a phrase of the line is said at; not timed: by its share of the line; None: not said."""
    X = __import__("explainer")
    tab = table(doc, {k: v for k, v in s.items() if k not in ("video_start", "video_speed")}, heard, dur) if heard else None
    if tab:
        hit = find(tab, phrase)
        return hit[2] if hit else None
    line = re.sub(r"\*\*", "", X.spoken(s.get("line", "")))
    core = [c.lower() for c in line if re.match(r"\w", c)]
    rough = {"chars": [[c, round(dur * i / max(1, len(core)), 3), True] for i, c in enumerate(core)]}
    form = X.said_form(line, s.get("show") if isinstance(s.get("show"), dict) else None)[0]
    rough["form"] = [[c, round(dur * i / max(1, len(form)), 3), True] for i, c in enumerate(form)]
    hit = find(rough, phrase)
    return hit[2] if hit else None


# ---------------------------------------------------------------- inside a Python script that draws a clip

class Mine:
    def __init__(self, tab: dict):
        self.tab, self.seconds, self.line, self.asked = tab, tab["seconds"], tab["line"], []

    def cue(self, phrase: str) -> float:
        hit = find(self.tab, phrase)
        if not hit:
            sys.exit(f"the line does not say “{phrase}”: {self.line}")
        if phrase not in [a["w"] for a in self.asked]:
            self.asked.append({"w": phrase, "list": hit[0], "i": hit[1], "t": hit[2]})
        return hit[2]


def mine() -> Mine:
    """The words of the shot this script draws for (clips.py draw runs it)."""
    f = os.environ.get("VF_CLIP")
    if not f:
        sys.exit("run it with clips.py draw PROJECT SHOT THIS_SCRIPT.py: it needs the words of its shot")
    m = Mine(json.loads(Path(f).read_text(encoding="utf-8")))
    atexit.register(lambda: Path(f + ".asked").write_text(json.dumps({"cues": m.asked}, ensure_ascii=False), encoding="utf-8"))
    return m


# ---------------------------------------------------------------- drawing

def faces() -> list[dict]:
    """The library's own typefaces (the @font-face rules of layout.html), for a page to use by name."""
    X = __import__("explainer")
    out = []
    for rule in re.findall(r"@font-face\s*\{([^}]*)\}", X.LAYOUT.read_text(encoding="utf-8")):
        name, url = re.search(r'font-family:\s*"([^"]+)"', rule), re.search(r'url\("([^"]+)"\)', rule)
        f = X.LAYOUT.parent / url.group(1) if url else None
        if name and f and f.is_file():
            more = {k: m.group(1).strip() for k, r in (("weight", r"font-weight:\s*([^;]+);"), ("unicodeRange", r"unicode-range:\s*([^;]+);")) if (m := re.search(r, rule))}
            out.append({"name": name.group(1), "url": f.resolve().as_uri(), "more": more})
    return out


def _run(root: Path, page: Path, out: Path, tab: dict, seconds: float, size: tuple[int, int], fps: int, data: Path | None,
         still: float | None = None, sheet: Path | None = None) -> dict:
    X = __import__("explainer")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        words, got = Path(td) / "words.json", Path(td) / "got.json"
        words.write_text(json.dumps({**tab, "fonts": faces()} if page.suffix != ".py" else tab, ensure_ascii=False), encoding="utf-8")
        if page.suffix == ".py":
            if still is not None:
                sys.exit("still is for HTML pages; a Python script draws its clip whole")
            part = out.with_name(out.stem + ".part" + out.suffix)
            env = {**os.environ, "VF_CLIP": str(words), "PYTHONPATH": os.pathsep.join([str(Path(__file__).resolve().parent), os.environ.get("PYTHONPATH", "")])}
            r = subprocess.run([sys.executable, str(page), str(part)], cwd=str(root), env=env, capture_output=True, text=True)
            if r.returncode or not part.exists():
                part.unlink(missing_ok=True)
                raise RuntimeError(f"{page.name}: {(r.stderr or r.stdout).strip()[-600:] or 'it wrote no file'}")
            os.replace(part, out)
            asked = Path(str(words) + ".asked")
            return json.loads(asked.read_text(encoding="utf-8")) if asked.exists() else {"cues": []}
        cmd = ["node", str(X.RENDER), str(page), str(out), "--width", str(size[0]), "--height", str(size[1]), "--fps", str(fps),
               "--words", str(words), "--cues", str(got)]
        cmd += ["--data", str(data)] if data else []
        cmd += ["--still", f"{still}", "--jpg", str(out)] if still is not None else ["--duration", f"{seconds}"]
        cmd += ["--sheet", str(sheet)] if sheet else []
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode:
            said = [x for x in r.stderr.strip().splitlines() if "(<anonymous>" not in x]
            raise RuntimeError(f"{page.name}: " + re.sub(r"^error: ", "", "\n".join(said)[-600:]))
        res = json.loads(got.read_text(encoding="utf-8")) if got.exists() else {"cues": []}
        if res.get("errors"):
            raise RuntimeError(f"{page.name}: " + "; ".join(res["errors"])[:600])
        return res


def side_of(clip: Path) -> Path:
    return clip.with_name(clip.stem + SIDE)


def shot(root: Path, sid: str) -> tuple[dict, dict, float, dict | None]:
    import cues
    for doc, s, dur, heard, _ in cues.shots_of(root):
        if s["id"] == sid:
            return doc, s, dur, heard
    sys.exit(f"no shot {sid}")


def _words(doc: dict, s: dict, heard: dict | None, dur: float) -> dict:
    import cues
    tab = table(doc, s, heard, dur)
    if not tab:
        raise RuntimeError(f"shot {s['id']}: {cues.untimed(doc, s, heard, dur) or 'its words could not be timed'}")
    return tab


def draw(root: Path, doc: dict, s: dict, dur: float, heard: dict | None, page: Path, out: Path, size=None, data: Path | None = None,
         seconds: float | None = None, sheet: Path | None = None) -> dict:
    """The clip and its side file; what the side file says."""
    size = size or (doc["canvas"]["w"], doc["canvas"]["h"])
    tab = _words(doc, s, heard, dur)
    speed = float(s.get("video_speed") or 1)
    length = seconds or round(float(s.get("video_start") or 0) + dur * speed + SPARE, 3)
    res = _run(root, page, out, tab, length, size, int(doc["canvas"].get("fps", 30)), data, sheet=sheet)
    rel = lambda p: os.path.relpath(p, root)
    side = {"shot": s["id"], "page": rel(page), **({"data": rel(data)} if data else {}), "size": list(size), "line": tab["line"],
            "seconds": length, **({"fixed": True} if seconds else {}), "cues": res.get("cues") or [], **({"impure": True} if res.get("impure") else {})}
    f = side_of(out)
    tmp = f.with_name(f.name + ".part")
    tmp.write_text(json.dumps(side, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, f)
    return side


def side(root: Path, s: dict) -> dict | None:
    """What the shot's clip was drawn to, when clips.py drew it for this shot."""
    if not s.get("video"):
        return None
    try:
        d = json.loads(side_of(root / s["video"]).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return d if d.get("shot") == s["id"] and (root / s["video"]).exists() else None


def moved(doc: dict, s: dict, dur: float, heard: dict | None, d: dict) -> list[str]:
    """What has changed since the clip was drawn: a word's second, or a shot now longer than the clip."""
    tab, out = table(doc, s, heard, dur), []
    if not tab:
        return []
    for c in d.get("cues") or []:
        hit = find(tab, c["w"])
        if not hit:
            out.append(f"“{c['w']}” is no longer said")
        elif abs(hit[2] - c["t"]) > MOVED:
            out.append(f"“{c['w']}” {c['t']:.2f} → {hit[2]:.2f} s")
    need = float(s.get("video_start") or 0) + dur * float(s.get("video_speed") or 1)
    if need > d["seconds"] + 0.02 and not d.get("fixed"):
        out.append(f"the shot is {dur:.2f} s now")
    return out


def refresh(root: Path, doc: dict, s: dict, dur: float, heard: dict | None) -> bool:
    """Before a shot is drawn: its clip drawn again when the voice it was timed by has changed. An HTML page only."""
    d = side(root, s)
    if not d or not heard:
        return False
    was = moved(doc, s, dur, heard, d)
    page = root / d["page"]
    if not was:
        return False
    X = __import__("explainer")
    if page.suffix != ".html" or not page.is_file() or not page.resolve().is_relative_to(root.resolve()):   # nothing from elsewhere is run by itself
        X.note_once(f"{s['id']}: the voice changed under its drawn clip ({'; '.join(was[:3])}); draw it again: "
                    f"python3 scripts/clips.py draw {root} {s['id']} {page} {root / s['video']}")
        return False
    try:
        draw(root, doc, s, dur, heard, page, root / s["video"], tuple(d["size"]), root / d["data"] if d.get("data") else None)
    except (RuntimeError, OSError) as e:
        X.note_once(f"{s['id']}: its drawn clip no longer fits its line and stays as it was: {e}")
        return False
    print(f"  {s['id']}: its drawn clip follows the voice again ({'; '.join(was[:3])})", flush=True)
    return True


def report(d: dict) -> list[str]:
    """The things of a clip that are off their words."""
    return [f"“{c['w']}” " + ("never seen" if c["seen"] is None else f"seen {c['seen'] - c['t']:+.2f} s from its word")
            for c in d.get("cues") or [] if "seen" in c and (c["seen"] is None or abs(c["seen"] - c["t"]) > OFF)]


def check(root: Path) -> int:
    import cues
    bad = n = 0
    for doc, s, dur, heard, _ in cues.shots_of(root):
        d = side(root, s)
        if not d:
            if s.get("video") and s.get("drawn"):
                print(f"{s['id']}: {s['video']} is not bound to the words (drawn without clips.py)")
            continue
        n += 1
        out = report(d) + [f"out of date: {x}" for x in moved(doc, s, dur, heard, d)]
        bad += bool(out)
        print(f"{s['id']} {s['video']}: " + ("; ".join(out) if out else f"on its words ({', '.join(c['w'] for c in d['cues']) or 'none asked for'})"))
    print(f"{n} clips drawn to their words, {bad} off")
    return 1 if bad else 0


def main() -> int:
    import argparse
    if len(sys.argv) < 2 or sys.argv[1] not in ("draw", "still", "check"):
        sys.exit(__doc__)
    ap = argparse.ArgumentParser(prog="clips.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("draw", "still"):
        a = sub.add_parser(name)
        a.add_argument("project"), a.add_argument("shot"), a.add_argument("page")
        if name == "still":
            a.add_argument("when")
        a.add_argument("out", nargs="?" if name == "draw" else None)
        a.add_argument("--width", type=int), a.add_argument("--height", type=int), a.add_argument("--data")
        if name == "draw":
            a.add_argument("--seconds", type=float)
    sub.add_parser("check").add_argument("project")
    o = ap.parse_args()
    root = Path(o.project).resolve()
    if o.cmd == "check":
        return check(root)
    here = lambda p: next((q for q in (Path(p).resolve(), (root / p).resolve()) if q.exists()), None)
    page, data = here(o.page), here(o.data) if o.data else None
    if not page or o.data and not data:
        sys.exit(f"error: no file {o.page if not page else o.data}")
    doc, s, dur, heard = shot(root, o.shot)
    size = (o.width or doc["canvas"]["w"], o.height or doc["canvas"]["h"])
    try:
        if o.cmd == "still":
            tab = _words(doc, s, heard, dur)
            if re.fullmatch(r"\d+(\.\d+)?", o.when) and float(o.when) <= dur + SPARE:
                t = float(o.when)
            elif hit := find(tab, o.when):
                t = hit[2]
            else:
                sys.exit(f"the line does not say “{o.when}”: {tab['line']}")
            _run(root, page, Path(o.out).resolve(), tab, 0, size, 30, data, still=t)
            print(f"{o.out}: {t:.2f} s into the shot")
            return 0
        out = Path(o.out) if o.out else root / "media" / f"{s['id']}-{page.stem}.mp4"
        out = out if out.is_absolute() else (root / out if o.out and not out.parent.exists() or o.out and o.out.startswith("media/") else out.resolve())
        sheet = root / "review" / f"clip-{out.stem}.jpg"
        sheet.parent.mkdir(exist_ok=True)
        d = draw(root, doc, s, dur, heard, page, out, size, data, o.seconds, sheet if page.suffix == ".html" else None)
    except RuntimeError as e:
        sys.exit(f"error: {e}")
    print(f"{os.path.relpath(out, root)}: {d['seconds']:.2f} s" + (f", {size[0]}x{size[1]}" if page.suffix != ".py" else "") + (f"; its moments: {os.path.relpath(sheet, root)}" if sheet.exists() and page.suffix == ".html" else ""))
    for c in d["cues"]:
        print(f"  “{c['w']}” said at {c['t']:.2f}" + ("" if "seen" not in c else ", never half visible" if c["seen"] is None else f", seen at {c['seen']:.2f}"))
    if not d["cues"]:
        print("  it asked for no word: use cue('…') or data-cue so that it follows the voice")
    if d.get("impure"):
        print("  drawing a moment a second time gave another picture: renderAt(t) must set everything from t alone (no state kept "
              "from the frame before, no Math.random(), no Date)")
    if s.get("video") != os.path.relpath(out, root):
        print(f'  give it to the shot: "video": "{os.path.relpath(out, root)}", "drawn": "what it shows"; and take the "credit" and "source" of an earlier clip away')
    end = max([c["t"] for c in d["cues"]], default=0) + 0.6
    print(f"  then look at it in its shot, where the layout lies over it: explainer.py still {o.project} {s['id']} --at {min(end, dur - 0.05):.2f}")
    off = report(d)
    for x in off:
        print(f"  off: {x}")
    return 1 if off else 0


if __name__ == "__main__":
    sys.exit(main())
