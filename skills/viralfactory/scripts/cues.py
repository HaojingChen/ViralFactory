#!/usr/bin/env python3
"""Cue binding: every piece of text on the screen comes in at the word that names it.

  cues.py sheet PROJECT [--json]     when each phrase of each line is said, seconds into its shot: the times to draw to
  cues.py check PROJECT              what each shot's text is bound to, and what is bound to nothing
  cues.py verify PROJECT             in the pictures as drawn: how far each bound text is from its word (exit 1 when one is over 0.2 s)
  cues.py at PROJECT SHOT PHRASE     one phrase's time in one shot (“二十五”, “番茄#2”, “番茄+0.2s”: as cue() in a drawn clip and
                                     the `at` of a sound; exit 1 when the line does not say it)

A shot's text fields (title, kicker, label, number, an item's text) are cut into phrases, each phrase is matched with
the words of the shot's own line, and the page (layout.html, shot.cues) makes it half visible at the first of them.
Text the line does not say comes with the phrase next to it; a field none of which is said keeps the layout's own
time, and so does one of which the line says less than half (a heading of its own), and the title the film opens with.
A label the line does not say (a fact added under the title) waits for the title or figure it stands under.
A shot may name the words itself: "cue": {"title": "哈利法塔", "label": "828米"} (or a list, one entry per line
of the field); "cue": false leaves the shot on the layout's clock.

The page counts from the shot's first frame, which is also where its line's sound starts.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

FIELDS = ("kicker", "title", "number", "label")
ITEM_FIELDS = ("label", "text", "when", "value")
JOIN = 0.7          # phrases of one line said closer together than this (s) come in as one
LAND = 0.35         # a figure that counts up starts this long before its word, so that it stands when it is said
SIGNS = {"cn": [("÷", "除以"), ("×", "乘"), ("+", "加"), ("＋", "加"), ("=", "等于"), ("＝", "等于"), ("㎡", "平方米"), ("m²", "平方米"), ("km", "公里"), ("°C", "摄氏度"), ("℃", "度")],
         "en": [("÷", " divided by "), ("×", " times "), ("+", " plus "), ("=", " equals "), ("%", " percent "), ("&", " and "), ("km²", " square kilometers "),
                ("km", " kilometers "), ("nm", " nanometers "), ("µs", " microseconds "), ("μs", " microseconds ")]}
HALF = 0.5          # a field is bound when the line says at least this share of its words, or a figure in it; else it is a heading of its own
WEAK = set("的 了 是 在 有 和 就 都 也 把 被 这 那 一 个 不 它 我 你 他 们 到 去 来 上 下 里".split())


def _x():
    import explainer
    return explainer


def spell(text: str, en: bool) -> tuple[str, list[int]]:
    """The field with its signs as they are said (÷ as 除以), and where in `text` each character comes from."""
    out: list[tuple[str, int]] = []
    i, signs = 0, sorted(SIGNS["en" if en else "cn"], key=lambda p: -len(p[0]))
    while i < len(text):
        for a, b in signs:
            if text.startswith(a, i) and not (a.isalpha() and (i + len(a) < len(text) and text[i + len(a)].isalpha())):
                out.extend((c, i) for c in b)
                i += len(a)
                break
        else:
            out.append((text[i], i))
            i += 1
    return "".join(c for c, _ in out), [k for _, k in out]


def field_form(raw: str, en: bool) -> tuple[str, list[int]]:
    """The field in the form lines are searched in (explainer.said_form), and each character's place in `raw`."""
    said, at = spell(raw, en)
    if en:          # 143,000 is one number, as the line is heard
        keep = [k for k in range(len(said)) if not (said[k] == "," and re.match(r"\d", said[k - 1:k] or "") and re.match(r"\d{3}(?!\d)", said[k + 1:]))]
        said, at = "".join(said[k] for k in keep), [at[k] for k in keep]
    form, src = _x().said_form(said)
    return form, [at[k] for k in src]


def line_form(doc: dict, s: dict, heard: dict | None, dur: float):
    """The shot's line as searched, the time of each of its characters, and which of them start or end a word."""
    X = _x()
    line = re.sub(r"\*\*", "", X.spoken(s.get("line", "")))
    times = X.char_times(line, heard, float((heard or {}).get("duration") or dur)) if heard and line.strip() else None
    if not times:
        return None
    text = line
    if X.english(doc):
        text = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", line)
        times = X.char_times(text, heard, float((heard or {}).get("duration") or dur)) or times
    form, src = X.said_form(text, s.get("show") if isinstance(s.get("show"), dict) else None)
    core = [0]
    for c in text:
        core.append(core[-1] + bool(re.match(r"\w", c)))
    t = [times[min(core[k], len(times) - 1)] for k in src]
    first = [k == 0 or not text[src[k] - 1].isalnum() for k in range(len(src))]
    last = [src[k] + 1 >= len(text) or not text[src[k] + 1].isalnum() for k in range(len(src))]
    # a digit goes on the number before it: spelt by the same word, or the next digit of the line (118，679 are two numbers)
    goes = [k > 0 and form[k].isdigit() and form[k - 1].isdigit() and (src[k] == src[k - 1] or src[k] == src[k - 1] + 1 and text[src[k]].isdigit())
            for k in range(len(src))] + [False]
    return form, t, first, last, goes


def matches(f: str, l: str, first: list[bool], last: list[bool], goes: list[bool], edge_f, en: bool) -> list[tuple[int, int, list[int]]]:
    """The field's phrases that the line says: (start, end, every place in the line), longest first, none overlapping."""
    found, n = [], len(f)
    taken = [False] * n
    for size in range(n, 0, -1):
        for a in range(0, n - size + 1):
            b = a + size
            if any(taken[a:b]):
                continue
            w = f[a:b]
            if en:
                if not (edge_f(a, True) and edge_f(b - 1, False)) or w in _x().EN_SMALL:
                    continue
            elif size < 2 or all(c in WEAK for c in w) or (size == 2 and any(c in WEAK for c in w) and not w[0].isdigit()):      # “4个” is a figure
                if not (size == 1 and n == 1):
                    continue
            if (w[0].isdigit() and a and f[a - 1].isdigit()) or (w[-1].isdigit() and b < n and f[b].isdigit()):
                continue        # part of a longer number on the screen
            at = []
            for m in re.finditer(f"(?={re.escape(w)})", l):
                i, j = m.start(), m.start() + size
                if goes[i] or goes[j]:
                    continue        # part of a longer number in the line
                if en and not (first[i] and (last[j - 1] or l[j:j + 1] in ("s", "e"))):
                    continue
                at.append(i)
            if at:
                found.append((a, b, at))
                for k in range(a, b):
                    taken[k] = True
    return sorted(found)


def parts_of(raw: str, said, en: bool, own=None) -> list[dict] | None:
    """The field cut into parts [{"a", "b", "t"}] (character ranges of the field without blanks) and when each is said."""
    form, t, first, last, goes = said
    clean = re.sub(r"\*\*", "", raw)
    kept = [k for k, c in enumerate(clean) if not c.isspace()]       # what the page compares: no blanks
    rows, pos = [], 0
    for r in clean.split("\n"):
        rows.append((pos, pos + len(r)))
        pos += len(r) + 1
    own = own if isinstance(own, list) else [own] * len(rows) if own else [None] * len(rows)
    out: list[list] = []                                             # [start in clean, end, time]
    named = whole = figure = 0                                       # how much of the field the line says
    for ri, (p, q) in enumerate(rows):
        row = clean[p:q]
        if not row.strip():
            continue
        word = own[ri] if ri < len(own) else None
        f, src = field_form(str(word) if word else row, en)
        text = str(word) if word else row

        def edge_f(k, start, src=src, text=text):
            i = src[k]
            return (i == 0 or not text[i - 1].isalnum()) if start else (i + 1 >= len(text) or not text[i + 1].isalnum())
        got = matches(f, form, first, last, goes, edge_f, en)
        small = _x().EN_SMALL if en else ()
        core = lambda w: sum(len(x) for x in re.findall(r"[a-z0-9.]+", w) if x not in small) if en else sum(c not in WEAK for c in w)
        whole += sum(core(m.group().lower()) for m in re.finditer(r"[A-Za-z0-9.]+", text)) if en else core(f)
        named += sum(core(text[src[a]:src[b - 1] + 1].lower()) if en else core(f[a:b]) for a, b, _ in got)
        figure += any(c.isdigit() for a, b, _ in got for c in f[a:b])
        if word:
            if got:
                out.append([p, q, min(t[at[0]] for _, _, at in got[:1])])
            continue
        if not got:
            continue
        # which saying of each phrase: in the field's order where the line has it so, else its first
        cur, chosen = -1.0, []
        for a, b, at in got:
            later = [i for i in at if t[i] >= cur]
            i = later[0] if later else at[0]
            cur = t[i]
            chosen.append((a, b, t[i], t[min(i + b - a - 1, len(t) - 1)]))
        groups: list[list] = []
        for a, b, x, y in chosen:                                    # said right on: one piece
            if groups and 0 <= x - groups[-1][3] < 0.35 or groups and 0 <= x - groups[-1][2] < JOIN:
                groups[-1][1], groups[-1][3] = b, max(y, groups[-1][3])
            else:
                groups.append([a, b, x, y])
        if any(g[2] < groups[k][2] for k, g in enumerate(groups[1:])):   # said in another order than written (23 ÷ 365 for "365 days, 23 people"): whole, once all is said
            out.append([p, q, max(g[2] for g in groups)])
            continue

        def after(k, q=q):                                           # a comma or full stop stays with the words before it
            while k < q and clean[k] in "，。、；：！？）」』”’,.;:!?)":
                k += 1
            return k
        for gi, (a, b, x, _) in enumerate(groups):                   # what is not said comes with the phrase after it; the tail with the last
            start = p if gi == 0 else after(p + src[groups[gi - 1][1] - 1] + 1)
            end = q if gi == len(groups) - 1 else after(p + src[b - 1] + 1)
            out.append([start, end, x])
    if not out or not any(own) and not figure and named < HALF * whole:
        return None
    out.sort()
    full: list[list] = []                                            # rows none of which is said: with the row before, else the next
    for ri, (p, q) in enumerate(rows):
        if clean[p:q].strip() and not any(a < q and b > p for a, b, _ in out):
            before = [o for o in out if o[1] <= p]
            after = [o for o in out if o[0] >= q]
            full.append([p, q, before[-1][2] if before else after[0][2]])
    rows_out = sorted(out + full)
    for k in range(1, len(rows_out)):                                # a name broken over two lines is still one name
        gap, row = rows_out[k][2] - rows_out[k - 1][2], next(i for i, (p, q) in enumerate(rows) if rows_out[k][0] < q)
        apart = row < len(own) and own[row] or gap >= 0.25 and any(c.isdigit() for c in clean[rows_out[k][0]:rows_out[k][1]])
        if 0 <= gap < JOIN and not apart:                            # but a figure, or a row given its own words, waits for its word
            rows_out[k][2] = rows_out[k - 1][2]
    idx = {k: i for i, k in enumerate(kept)}
    res = []
    for a, b, x in rows_out:
        ks = [idx[k] for k in range(a, b) if k in idx]
        if ks:
            res.append({"a": ks[0], "b": ks[-1] + 1, "t": round(x, 3)})
    return res


def texts(s: dict) -> list[tuple[str, str, object]]:
    """The shot's text fields: (name, text as written, the words the shot itself names for it)."""
    own = s.get("cue") if isinstance(s.get("cue"), dict) else {}
    out = [(f, str(s[f]), own.get(f)) for f in FIELDS if s.get(f) not in (None, "", [])]
    if s.get("layout") == "rank" and s.get("rank") is not None:
        out.append(("rank", str(s["rank"]), own.get("rank")))
    return out


def squeeze(raw) -> str:
    return re.sub(r"\s|\*\*", "", str(raw or ""))


def on(doc: dict, s: dict) -> bool:
    """Neither the film nor the shot opted out ("cues": false, "cue": false)."""
    return doc.get("cues") is not False and s.get("cue") is not False


def opens(doc: dict, s: dict) -> bool:
    """The film's own title (its first shot, a cover or a headline) stands from the first frame."""
    return bool(doc.get("shots")) and s.get("id") == doc["shots"][0].get("id") and s.get("layout") in ("cover", "headline")


def cues_of(doc: dict, s: dict, dur: float, heard: dict | None) -> list[dict]:
    """shot.cues for layout.html: [{"f": field, "text": the field without blanks or **, "parts": [{"a","b","t"}], "count": true}].
    "after": the line does not say this one; it comes in on the layout's time, but not before t."""
    if not on(doc, s) or s.get("layout") == "lyric":
        return []
    said = line_form(doc, s, heard, dur)
    if not said:
        return []
    en, out = _x().english(doc), []
    for f, raw, own in texts(s):
        if opens(doc, s) and not own:
            continue
        if f == "rank":
            n = _x().said_form(raw)[0]
            keys = [f"number {n}", f"number{n}", n] if en else [f"第{n}"]
            hit = next((k for k in keys for k in [_x().said_form(k)[0]] if k in said[0]), None)
            if hit:
                out.append({"f": f, "rank": raw, "text": "", "parts": [{"a": 0, "b": 1, "t": round(said[1][said[0].index(hit)], 3)}]})
            continue
        parts = parts_of(raw, said, en, own)
        if parts:
            out.append({"f": f, "text": squeeze(raw), "parts": parts, **({"count": True} if f == "number" else {})})
    label, over = squeeze(s.get("label")), [p["t"] for c in out if c["f"] in ("title", "number") for p in c["parts"]]
    if label and over and not any(c["f"] == "label" for c in out):
        out.append({"f": "label", "text": label, "after": True, "parts": [{"a": 0, "b": len(label), "t": max(over)}]})
    return out


def reads(doc: dict, s: dict, dur: float, heard: dict | None) -> list[dict]:
    """What a viewer has to read of a shot's bound texts: [{"f", "text", "t" (it comes in), "said" (by the voice then),
    "need" (seconds to read it), "figure"}]."""
    X, out = _x(), []
    for c in cues_of(doc, s, dur, heard):
        for p in c["parts"]:
            text, said = c["text"][p["a"]:p["b"]] or str(c.get("rank", "")), not c.get("after")
            out.append({"f": c["f"], "text": text, "t": p["t"], "said": said, "figure": any(ch.isdigit() for ch in text),
                        "need": round(X.reading_need(text, said, X.english(doc)), 3)})
    return out


def said_at(doc: dict, s: dict, dur: float, heard: dict | None) -> dict | None:
    """When each bound text of a shot is first said, by field (None: the page draws the shot on the layout's clock):
    where the sounds that belong to those texts land (explainer.shot_cues)."""
    if not heard or not on(doc, s):
        return None
    return {c["f"]: min(p["t"] for p in c["parts"]) for c in cues_of(doc, s, dur, heard) if not c.get("after")}


def untimed(doc: dict, s: dict, heard: dict | None, dur: float) -> str:
    """Why a shot has no word times, or "" when it has them or needs none."""
    if not _x().spoken(s.get("line", "")).strip():
        return "it has no line"
    if line_form(doc, s, heard, dur):
        return ""
    if heard:
        return "the voice was not heard as the line is written (voice/cache/*.times.json, \"text\")"
    if not _x().K.study_python():
        return "word times need the study environment: python3 scripts/vf.py setup --install --study"
    return "its words could not be timed"


def shots_of(root: Path):
    X = _x()
    doc = X.load(root)
    audio = X.line_audio(root)
    heard = X.speech_times(root, {k: a for k, a in audio.items() if a.get("file")}, note=False)
    t0 = 0.0
    for s in doc["shots"]:
        dur, a = X.shot_timing(doc, s, audio)
        yield doc, s, dur, heard.get(s["id"]), t0
        t0 += dur


def sheet(root: Path, as_json: bool) -> None:
    X, rows = _x(), []
    for doc, s, dur, heard, t0 in shots_of(root):
        line = re.sub(r"\*\*", "", X.spoken(s.get("line", "")))
        times = X.char_times(line, heard, float((heard or {}).get("duration") or dur)) if heard and line.strip() else None
        words = []
        if times:
            pat = r"[A-Za-z0-9][\w'’.,%-]*" if X.english(doc) else r"[^\W_]+"
            core = [0]
            for c in line:
                core.append(core[-1] + bool(re.match(r"\w", c)))
            if X.english(doc):
                words = [[m.group().rstrip(".,"), round(times[min(core[m.start()], len(times) - 1)], 2)] for m in re.finditer(pat, line)]
            else:
                words = [[c, round(times[core[k]], 2)] for k, c in enumerate(line) if re.match(r"\w", c)]
        rows.append({"id": s["id"], "starts": round(t0, 3), "seconds": round(dur, 3), "line": line, "words": words})
    (root / "voice").mkdir(exist_ok=True)
    (root / "voice" / "cues.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    if as_json:
        print(json.dumps(rows, ensure_ascii=False))
        return
    for r in rows:
        print(f"{r['id']}  {r['seconds']:.2f} s  " + (" ".join(f"{w}@{t:.2f}" for w, t in r["words"]) or "(not timed) " + r["line"]))
    print("times are seconds into the shot; also in voice/cues.json")


def check(root: Path) -> None:
    import clips as CLIPS
    why: dict[str, list[str]] = {}
    for doc, s, dur, heard, _ in shots_of(root):
        own = [(x, CLIPS.when(doc, s, heard, dur, x["at"]) if isinstance(x.get("at"), str) else x.get("at")) for x in s.get("sfx") or [] if isinstance(x, dict)]
        if own:
            print(f"{s['id']} sounds: " + ", ".join(f"{x.get('kind')} at " + ("nothing: “" + x["at"] + "” is not said" if t is None else f"{t:.2f}" + (f" (“{x['at']}”)" if isinstance(x.get("at"), str) else ""))
                                                   for x, t in own))
        if not on(doc, s):
            print(f"{s['id']}: keeps the layout's time (\"{'cue' if s.get('cue') is False else 'cues'}\": false)")
            continue
        no = untimed(doc, s, heard, dur)
        if no:
            why.setdefault(no, []).append(s["id"])
            continue
        got = {c["f"]: c for c in cues_of(doc, s, dur, heard)}
        if opens(doc, s) and not got:
            print(f"{s['id']}: the film opens on its title: it stands from the first frame")
            continue
        for f, raw, _own in texts(s):
            if f in got:
                c = got[f]
                if c.get("after"):
                    print(f"{s['id']} {f}: “{c['text']}” is not said in “{s.get('line', '')}”; it waits for the "
                          f"{'number' if 'number' in got else 'title'} at {c['parts'][0]['t']:.2f}")
                    continue
                show = [f"“{c['text'][p['a']:p['b']] or raw}” at {p['t']:.2f}" for p in c["parts"]]
                print(f"{s['id']} {f}: " + ", ".join(show))
            elif opens(doc, s) and f == "title":
                print(f"{s['id']} title: the film opens on it: it stands from the first frame")
            else:
                print(f"{s['id']} {f}: “{raw.replace(chr(10), ' / ')}” is not said in “{s.get('line', '')}”; it keeps the layout's time")
    for no, ids in why.items():
        print(f"{', '.join(ids)}: on the layout's clock; {no}")


def verify(root: Path) -> int:
    """What the page itself measured while the shot was drawn (render/<shot>.qa.json), against the words."""
    import clips as CLIPS
    X, off, late = _x(), [], []
    rdir = root / "render"
    doc = X.load(root)
    for s in doc["shots"]:
        files = sorted(rdir.glob(f"{s['id']}-*.qa.json"), key=lambda f: f.stat().st_mtime)
        if not files:
            continue
        m = json.loads(files[-1].read_text(encoding="utf-8"))["moments"]
        for c in (m[-1].get("cues") or []) if m else []:
            d = None if c["seen"] is None else c["seen"] - c["word"]
            off.append(d)
            if d is None or abs(d) > 0.2:
                late.append(f"{s['id']} “{c['text']}”: " + ("never seen" if d is None else f"{d:+.2f} s from its word"))
        clip = CLIPS.side(root, s)
        for c in (clip or {}).get("cues") or []:            # what a clip drawn to the words marked with them (clips.py)
            if "seen" in c:
                off.append(None if c["seen"] is None else c["seen"] - c["t"])
        late += [f"{s['id']} clip: {x}" for x in CLIPS.report(clip or {})]
    got = sorted(abs(d) for d in off if d is not None)
    print(f"{len(off)} texts bound to a word" + (f"; from the word: median {got[len(got) // 2]:.3f} s, most {got[-1]:.3f} s" if got else ""))
    for x in late:
        print("  " + x)
    return 1 if late else 0


def at(root: Path, sid: str, phrase: str) -> None:
    import clips as CLIPS
    for doc, s, dur, heard, _ in shots_of(root):
        if s["id"] == sid:
            if not line_form(doc, s, heard, dur):
                sys.exit(f"shot {sid}: {untimed(doc, s, heard, dur)}")
            t = CLIPS.when(doc, s, heard, dur, phrase)
            if t is None:
                sys.exit(f"shot {sid} does not say “{phrase}”: {s.get('line', '')}")
            print(t)
            return
    sys.exit(f"no shot {sid}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if "-h" in a or "--help" in a:
        print(__doc__)
    elif len(a) >= 2 and a[0] == "sheet":
        sheet(Path(a[1]), "--json" in a)
    elif len(a) == 2 and a[0] == "check":
        check(Path(a[1]))
    elif len(a) == 2 and a[0] == "verify":
        sys.exit(verify(Path(a[1])))
    elif len(a) == 4 and a[0] == "at":
        at(Path(a[1]), a[2], a[3])
    else:
        sys.exit(__doc__)
