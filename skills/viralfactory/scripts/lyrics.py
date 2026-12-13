#!/usr/bin/env python3
"""Lyric videos: a song and its lyrics into timed shots of explainer.json, one shot per sung line.

  lyrics.py PROJECT --song FILE (--lyrics FILE | --lrc FILE) [--start S] [--end S] [--language zh|en|yue|ja|ko]
            [--title T] [--artist A] [--license L] [--page URL] [--credit TEXT]
                         copy the song into media/song/, measure it (beats; with the study environment also what
                         the voice is heard to sing) and write `song` and one `lyric` shot per line between
                         --start and --end (seconds of the song; default the whole song): `sung` [start, end] and
                         `words` (when each character, or word of letters, is sung) from the LRC, else heard
                         (SenseVoice, lined up with the lyrics you give: the lyrics are the words, the hearing
                         only says when); `cut` on a beat just before each line. An intro card when the singing
                         starts late. Shots already there keep their other fields (form, image, label …).
  lyrics.py PROJECT --retime       time the shots again (the same song and lyrics, after changing --start/--end
                                   or the lyrics file); their other fields stay
  lyrics.py PROJECT --cuts         after changing a shot's `sung` by hand: every `cut` again (on a beat 0.1–0.45 s
                                   before the line, else 0.25 s before it)
  lyrics.py PROJECT --check        a table: each shot's place in the song, its line and what is heard sung
                                   there, with how well they agree; read it before rendering
  lyrics.py PROJECT --lrc-out FILE the shots' timing as an LRC (line and word times), for the user to keep

The study environment (`vf.py setup --install --study`) hears the song; without it, give an LRC (any lyrics site or
player exports one; [mm:ss.xx] per line, <mm:ss.xx> per word if it has them). Beats need numpy (the study
environment has it). Nothing leaves the machine.
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import explainer as X  # noqa: E402
import skills as K     # noqa: E402

RUNNER = HERE.parent / "runners" / "song_times.py"
CJK = re.compile(r"[぀-ヿ㐀-鿿豈-﫿가-힯]")
INTRO_MIN = 2.5        # seconds before the first sung line that get a title card
OUTRO_MIN = 5.0        # seconds after the last line that get one too
CUT_WINDOW = (0.1, 0.45)   # a cut lands on a beat this long before the line, if one falls there
HOLD_MAX = 2.5         # a line's last sound is held at most this long (sung[1])


# ---------------------------------------------------------------- reading lyrics

def read_lines(f: Path) -> list[str]:
    out = []
    for ln in f.read_text(encoding="utf-8-sig").splitlines():
        ln = re.sub(r"\s+", " ", ln).strip().lstrip("—–-").strip()
        if ln and not re.fullmatch(r"\[[^\]]*\]", ln):       # [Chorus] and the like are not sung words
            out.append(ln)
    return out


TAG = re.compile(r"\[(\d+):(\d+(?:\.\d+)?)\]")
WTAG = re.compile(r"<(\d+):(\d+(?:\.\d+)?)>")


def read_lrc(f: Path) -> list[dict]:
    """[{line, start, words or None, end or None}] from an LRC: [mm:ss.xx] per line (several tags: the line again at
    each), <mm:ss.xx> per word (enhanced LRC), [offset:±ms]; an empty timed line ends the one before it."""
    offset, rows = 0.0, []
    for raw in f.read_text(encoding="utf-8-sig").splitlines():
        m = re.match(r"\[offset:\s*([+-]?\d+)\]", raw.strip(), re.I)
        if m:
            offset = int(m.group(1)) / 1000
            continue
        stamps = [int(a) * 60 + float(b) for a, b in TAG.findall(raw)]
        if not stamps:
            continue
        body = TAG.sub("", raw).strip()
        for t in stamps:
            rows.append((t, body))
    rows.sort(key=lambda r: r[0])
    out = []
    for k, (t, body) in enumerate(rows):
        if not WTAG.sub("", body).strip():
            if out and out[-1]["end"] is None:
                out[-1]["end"] = t - offset
            continue
        words = None
        if WTAG.search(body):
            pieces = WTAG.split(body)      # text, m, s, text, m, s, text …
            chunks = [(t, pieces[0])] + [(int(pieces[i]) * 60 + float(pieces[i + 1]), pieces[i + 2]) for i in range(1, len(pieces) - 2, 3)]
            words, text = [], ""
            for c, (at, chunk) in enumerate(chunks):     # a chunk's first unit at its time, the others spread to the next
                text += chunk
                us = X.lyric_units(chunk)
                nxt = chunks[c + 1][0] if c + 1 < len(chunks) else None
                words += [round(at - offset + ((nxt - at) * m / len(us) if nxt else 0.25 * m), 3) for m in range(len(us))]
            body = text.strip()
        nxt = next((r[0] for r in rows[k + 1:] if r[0] > t), None)
        out.append({"line": re.sub(r"\s+", " ", body), "start": t - offset, "words": words,
                    "end": None, "next": None if nxt is None else nxt - offset})
    return out


# ---------------------------------------------------------------- measuring the song

def measure(root: Path, song: Path, out: Path, listen: bool, language: str) -> dict:
    """runners/song_times.py in the study environment (beats, and what is sung), else in this Python if it has
    numpy (beats only)."""
    py = K.study_python()
    tries = ([[str(py), "--listen", "--language", language] if listen else [str(py)]] if py else []) + [[sys.executable]]
    err = "?"
    for exe, *more in tries:
        cmd = [exe, str(RUNNER), str(song), "-o", str(out), "--threads", "2", *more]
        r = subprocess.run((["nice", "-n", "19"] if shutil.which("nice") else []) + cmd, capture_output=True, text=True)
        if r.returncode == 0 and out.exists():
            return json.loads(out.read_text(encoding="utf-8"))
        err = (r.stderr.strip().splitlines() or ["?"])[-1][:200]
    print(f"note: could not measure the song ({err}); no beats, and the timing must come from an LRC")
    return {}


# ---------------------------------------------------------------- lining the lyrics up with what is heard

def norm(u: str) -> str:
    return re.sub(r"[^0-9a-zÀ-ɏ぀-ヿ㐀-鿿豈-﫿가-힯]", "", u.lower().replace("’", "'"))


def heard_units(tokens: list) -> list[tuple[str, float]]:
    """SenseVoice's tokens as units: each CJK character; a word of letters from its pieces (a piece that starts with
    a space or ▁ starts a word)."""
    out: list[list] = []
    last = -9.0
    for tok, t in tokens:
        tok = str(tok).replace("▁", " ")
        gap, last = float(t) - last, float(t)
        for ch in [tok] if not CJK.search(tok) else list(tok):
            if CJK.match(ch):
                out.append([ch, float(t)])
                continue
            # a word also starts after a pause (a window's first piece comes without its space)
            starts = ch.startswith(" ") or not out or CJK.match(out[-1][0] or "") or out[-1][0] == "" or gap > 0.45
            w = norm(ch)
            if not w:
                continue
            if starts:
                out.append([w, float(t)])
            else:
                out[-1][0] += w
    return [(norm(a), b) for a, b in out if norm(a)]


def unit_score(a: str, b: str) -> tuple[float, str]:
    """How well a lyric unit and a heard one agree: the same (+3); two Chinese characters in the same place (a
    homophone, 繁/简: -0.3, and still timed); two words of letters by their spelling; else a miss (-1.2)."""
    if a == b:
        return 3.0, "same"
    if CJK.match(a) and CJK.match(b):
        return -0.3, "near"
    if not CJK.match(a) and not CJK.match(b):
        r = difflib.SequenceMatcher(None, a, b).ratio()
        if r >= 0.75:
            return 2.0, "near"
        if r >= 0.5:
            return 0.3, "near"
    return -1.2, "miss"


def dp_align(A: list[str], B: list[str], gap: float = -1.0) -> list[tuple[int, int, str]]:
    """A global alignment of the lyrics' units with the heard ones (Needleman–Wunsch): in order, so a verse that
    comes twice lines up with its own singing; returns (lyric index, heard index, same|near) for each pair kept."""
    n, m = len(A), len(B)
    if not n or not m:
        return []
    prev = [j * gap for j in range(m + 1)]
    back = [bytearray(m + 1) for _ in range(n + 1)]     # 1 diagonal, 2 up (a lyric unit not heard), 3 left (heard, not in the lyrics)
    for j in range(1, m + 1):
        back[0][j] = 3
    cache: dict[tuple[str, str], tuple[float, str]] = {}
    for i in range(1, n + 1):
        cur = [i * gap] + [0.0] * m
        back[i][0] = 2
        a = A[i - 1]
        for j in range(1, m + 1):
            k = (a, B[j - 1])
            sc = cache.get(k) or cache.setdefault(k, unit_score(*k))
            d, u, l = prev[j - 1] + sc[0], prev[j] + gap, cur[j - 1] + gap
            if d >= u and d >= l:
                cur[j], back[i][j] = d, 1
            elif u >= l:
                cur[j], back[i][j] = u, 2
            else:
                cur[j], back[i][j] = l, 3
        prev = cur
    out, i, j = [], n, m
    while i > 0 and j > 0:
        b = back[i][j]
        if b == 1:
            kind = (cache.get((A[i - 1], B[j - 1])) or unit_score(A[i - 1], B[j - 1]))[1]
            if kind != "miss":
                out.append((i - 1, j - 1, kind))
            i, j = i - 1, j - 1
        elif b == 2:
            i -= 1
        else:
            j -= 1
    return out[::-1]


def align(lines: list[str], heard: list, vocal: list) -> list[dict]:
    """Each line's units timed by the heard units they match (difflib over the whole song, in order; a unit heard
    as another in its place, a homophone or 繁/简, counts as there); the rest between their neighbours in the line,
    at the line's own pace. Lines with nothing matched get a share of the gap they sit in, flagged."""
    lu = [[norm(u) for u in X.lyric_units(ln)] for ln in lines]
    flat = [(i, j, u) for i, us in enumerate(lu) for j, u in enumerate(us)]
    hu = heard_units(heard)
    known: dict[tuple[int, int], float] = {}
    exact: dict[int, int] = {}
    pairs = dp_align([u for _, _, u in flat], [h for h, _ in hu])
    used = {b for _, b, _ in pairs}
    for a, b, kind in pairs:
        i, j, w = flat[a]
        # an English word heard in pieces ("afterglow" as "out" "er" "glow"): it starts at its first piece
        k, got = b, hu[b][0]
        if not CJK.match(w):
            best = difflib.SequenceMatcher(None, w, got).ratio()
            while k > 0 and k - 1 not in used and hu[b][1] - hu[k - 1][1] < 2.5:
                r = difflib.SequenceMatcher(None, w, hu[k - 1][0] + got).ratio()
                if r < best - 0.06:      # a piece that does not belong ("out" for "after" still does)
                    break
                best, k, got = max(best, r), k - 1, hu[k - 1][0] + got
        known[(i, j)] = hu[k][1]
        exact[i] = exact.get(i, 0) + (kind == "same")
    rows = []
    for i, us in enumerate(lu):
        n = len(us)
        ks = sorted((j, t) for (ii, j), t in known.items() if ii == i)
        # drop matches that go back in time or jump far (a word matched in another place of the song)
        clean = []
        for j, t in ks:
            if clean and (t < clean[-1][1] or t - clean[-1][1] > 1.6 * (j - clean[-1][0]) + 1.5):
                continue
            clean.append((j, t))
        rows.append({"line": lines[i], "n": n, "known": clean, "exact": exact.get(i, 0)})
    # the median pace of sung units (seconds a unit) where two neighbours are known
    gaps = [(b[1] - a[1]) / (b[0] - a[0]) for r in rows for a, b in zip(r["known"], r["known"][1:]) if b[0] > a[0]]
    pace = sorted(gaps)[len(gaps) // 2] if gaps else 0.35
    pace = min(0.8, max(0.15, pace))
    for r in rows:
        n, kn = r["n"], r["known"]
        if not kn:
            r["times"] = None
            continue
        times = []
        for j in range(n):
            before = [x for x in kn if x[0] <= j]
            after = [x for x in kn if x[0] >= j]
            if before and after and before[-1][0] != after[0][0]:
                (j0, t0), (j1, t1) = before[-1], after[0]
                times.append(t0 + (t1 - t0) * (j - j0) / (j1 - j0))
            elif before and before[-1][0] == j:
                times.append(before[-1][1])
            elif before:
                times.append(before[-1][1] + pace * (j - before[-1][0]))
            else:
                times.append(after[0][1] - pace * (after[0][0] - j))
        r["times"] = [round(x, 3) for x in times]
    # lines with nothing heard: between their neighbours
    for i, r in enumerate(rows):
        if r["times"] is not None:
            continue
        prev = next((rows[k]["times"][-1] for k in range(i - 1, -1, -1) if rows[k]["times"]), None)
        nxt = next((rows[k]["times"][0] for k in range(i + 1, len(rows)) if rows[k]["times"]), None)
        if prev is None and nxt is None:
            continue
        a = (prev + 0.6) if prev is not None else max(0.0, nxt - pace * r["n"] - 1.0)
        b = (nxt - 0.6) if nxt is not None else a + pace * r["n"]
        if b <= a:
            b = a + pace * max(1, r["n"])
        r["times"] = [round(a + (b - a) * 0.8 * j / max(1, r["n"]), 3) for j in range(r["n"])]
        r["guessed"] = True
    # where each line ends: its last unit held while the voice band stays up
    vt = [v[0] for v in vocal]
    for i, r in enumerate(rows):
        if not r["times"]:
            continue
        last = r["times"][-1]
        nxt = next((rows[k]["times"][0] for k in range(i + 1, len(rows)) if rows[k]["times"]), None)
        cap = min(last + HOLD_MAX, (nxt - 0.15) if nxt is not None else last + HOLD_MAX)
        end = last + 0.35
        if vocal:
            k0 = min(range(len(vt)), key=lambda k: abs(vt[k] - last))
            lvl = max(v[1] for v in vocal[max(0, k0 - 3):k0 + 2])
            k = k0
            while k + 1 < len(vocal) and vocal[k + 1][0] <= cap and vocal[k + 1][1] >= 0.55 * lvl:
                k += 1
            end = max(end, vocal[k][0] + 0.1)
        r["end"] = round(max(last + 0.2, min(end, cap)), 3)
        r["conf"] = round(len(r["known"]) / max(1, r["n"]), 2)
    return rows


# ---------------------------------------------------------------- shots

def place_cuts(doc: dict, beats: list[float]) -> int:
    """Every shot after the first starts on a beat 0.1–0.45 s before its line (the one nearest 0.25 s before), else
    0.25 s before it; never before the line before it has been sung (its last unit + 0.2 s)."""
    n, prev_last = 0, None
    for k, s in enumerate(doc["shots"]):
        sung = s.get("sung")
        if k == 0:
            s.pop("cut", None)
        elif isinstance(sung, list) and len(sung) == 2:
            a = float(sung[0])
            want = a - X.SONG_LEAD
            near = [b for b in beats if a - CUT_WINDOW[1] <= b <= a - CUT_WINDOW[0]]
            cut = min(near, key=lambda b: abs(b - want)) if near else want
            if prev_last is not None and cut < prev_last + 0.2:
                cut = min(a - 0.05, prev_last + 0.2)
            s["cut"] = round(cut, 3)
            n += bool(near)
        words = s.get("words") or []
        if isinstance(sung, list) and len(sung) == 2:
            prev_last = float(words[-1]) if words else float(sung[0])
    return n


def write_shots(doc: dict, timed: list[dict], start: float, end: float, keep: bool) -> list[dict]:
    """The shots: the timed lines that start inside [start, end), an intro card when the singing starts late, an
    outro card when it ends early. Shots already there (by order of their lines) keep their other fields."""
    old = [s for s in doc.get("shots") or [] if s.get("layout") == "lyric" and str(s.get("line", "")).strip()]
    old_cards = [s for s in doc.get("shots") or [] if not str(s.get("line", "")).strip()]
    inside = [r for r in timed if r.get("start") is not None and start <= r["start"] < end - 0.5]
    shots = []
    sg = doc.get("song") or {}
    if not inside or inside[0]["start"] - start >= INTRO_MIN:
        card = old_cards[0] if keep and old_cards else {"layout": "lyric", "form": "title"}
        card = {**card, "title": card.get("title") or sg.get("title") or "", "label": card.get("label") or sg.get("artist") or ""}
        for k in ("cut", "sung", "words", "line"):
            card.pop(k, None)
        shots.append(card)
    used = 0
    for r in inside:
        o = None
        if keep:        # the old shot of this line: the next one in order with the same words
            for j in range(used, len(old)):
                if norm("".join(X.lyric_units(old[j]["line"]))) == norm("".join(X.lyric_units(r["line"]))):
                    o, used = old[j], j + 1
                    break
        shot = dict(o) if o else {"layout": "lyric", "line": r["line"]}
        shot["sung"] = [round(r["start"], 3), round(min(r["end"], end), 3)]
        if r.get("words"):
            shot["words"] = r["words"]
        else:
            shot.pop("words", None)
        shot.pop("cut", None)
        shots.append(shot)
    if inside and end - inside[-1]["end"] >= OUTRO_MIN:
        card = old_cards[-1] if keep and len(old_cards) > 1 else {"layout": "lyric", "form": "title"}
        card = {**card, "title": card.get("title") or sg.get("title") or "", "label": card.get("label") or sg.get("artist") or "",
                "cut": round(inside[-1]["end"] + 1.2, 3)}
        shots.append(card)
    for k, s in enumerate(shots, 1):
        s["id"] = f"s{k:02d}"
        s = {"id": s.pop("id"), **s}
        shots[k - 1] = s
    return shots


def timed_lines(root: Path, doc: dict, meas: dict) -> list[dict]:
    sg = doc["song"]
    if sg.get("lrc"):
        rows = read_lrc(root / sg["lrc"])
        vocal = meas.get("vocal") or []
        out = []
        for i, r in enumerate(rows):
            n = len(X.lyric_units(r["line"]))
            words = r["words"] if r["words"] and len(r["words"]) == n else None
            last = words[-1] if words else r["start"] + 0.3 * n
            nxt = r["next"]
            end = r["end"] if r["end"] is not None else min(last + HOLD_MAX, (nxt - 0.15) if nxt else last + HOLD_MAX)
            if not words and nxt:
                end = min(end, nxt - 0.15)
            out.append({"line": r["line"], "start": r["start"], "end": max(r["start"] + 0.3, end), "words": words, "conf": 1.0})
        return out
    if not sg.get("lyrics"):
        sys.exit("error: give the lyrics (--lyrics FILE: one sung line per line) or an LRC (--lrc FILE)")
    lines = read_lines(root / sg["lyrics"])
    if not meas.get("heard"):
        sys.exit("error: the song could not be heard (the study environment: vf.py setup --install --study); "
                 "give an LRC instead (--lrc FILE)")
    rows = align(lines, meas["heard"], meas.get("vocal") or [])
    return [{"line": r["line"], "start": r["times"][0] if r.get("times") else None, "end": r.get("end"),
             "words": r["times"] if r.get("times") and r.get("conf", 0) >= 0.25 else None,
             "conf": r.get("conf", 0.0), "guessed": r.get("guessed", False)} for r in rows]


# ---------------------------------------------------------------- the check

def check_table(root: Path, doc: dict) -> list[dict]:
    sg = doc.get("song") or {}
    try:
        meas = json.loads((root / sg["times"]).read_text(encoding="utf-8")) if sg.get("times") else {}
    except (OSError, ValueError):
        meas = {}
    hu = heard_units(meas.get("heard") or [])
    spans = X.song_spans(doc)
    rows = []
    for s in doc["shots"]:
        a, b = spans[s["id"]]
        sung = s.get("sung")
        heard = ""
        score = None
        if isinstance(sung, list) and len(sung) == 2 and hu:
            heard = "".join(u if CJK.match(u) else " " + u for u, t in hu if sung[0] - 0.15 <= t <= sung[1] + 0.05).strip()
            want = [norm(u) for u in X.lyric_units(s.get("line", ""))]
            got = [u for u, t in hu if sung[0] - 0.15 <= t <= sung[1] + 0.05]
            sm = difflib.SequenceMatcher(None, want, got, autojunk=False)
            same = sum(bl.size for bl in sm.get_matching_blocks())
            near = sum(i2 - i1 for op, i1, i2, j1, j2 in sm.get_opcodes() if op == "replace" and i2 - i1 == j2 - j1)
            score = round((same + 0.5 * near) / max(1, len(want)), 2)
        rows.append({"id": s["id"], "start": a, "end": b, "sung": sung, "line": s.get("line") or f"[{s.get('title', '')}]",
                     "heard": heard, "agree": score})
    return rows


def print_check(root: Path, doc: dict) -> None:
    rows = check_table(root, doc)
    print(f"{'shot':5} {'in the song':>13}  {'sung':>13}  agree  line  /  heard")
    low = []
    for r in rows:
        sung = f"{r['sung'][0]:6.2f}–{r['sung'][1]:6.2f}" if r["sung"] else " " * 13
        ag = "  -  " if r["agree"] is None else f"{r['agree']:.2f}" + (" !" if r["agree"] < 0.5 else "  ")
        print(f"{r['id']:5} {r['start']:6.2f}–{r['end']:6.2f}  {sung}  {ag} {r['line']}")
        if r["heard"]:
            print(f"{'':42}↳ {r['heard']}")
        if r["agree"] is not None and r["agree"] < 0.5:
            low.append(r["id"])
    if low:
        print(f"\ncheck by ear: {', '.join(low)} (what is heard in their `sung` agrees little with the line: a wrong "
              "time, or a line sung unclearly; play the song from `sung[0]`, fix sung/words, then lyrics.py --cuts)")
    else:
        print("\nevery timed line agrees with what is heard in it")


def lrc_out(doc: dict, f: Path) -> None:
    def ts(t: float) -> str:
        return f"{int(t // 60):02d}:{t % 60:05.2f}"
    sg = doc.get("song") or {}
    out = [f"[ti:{sg.get('title', '')}]", f"[ar:{sg.get('artist', '')}]"]
    for s in doc["shots"]:
        if not s.get("sung"):
            continue
        units, words = X.lyric_units(s["line"]), s.get("words")
        text = re.sub(r"\*\*|[|｜]", "", s["line"])
        if words and len(words) == len(units):
            parts, pos = [], 0
            for u, t in zip(units, words):
                k = text.index(u, pos)
                parts.append(text[pos:k] + f"<{ts(t)}>" + u)
                pos = k + len(u)
            text = "".join(parts) + text[pos:]
        out.append(f"[{ts(s['sung'][0])}]{text}")
        out.append(f"[{ts(s['sung'][1])}]")
    f.write_text("\n".join(out) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- main

def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("project")
    ap.add_argument("--song")
    ap.add_argument("--lyrics")
    ap.add_argument("--lrc")
    ap.add_argument("--start", type=float)
    ap.add_argument("--end", type=float)
    ap.add_argument("--language", default="")
    for k in ("title", "artist", "license", "page", "credit"):
        ap.add_argument(f"--{k}")
    ap.add_argument("--retime", action="store_true")
    ap.add_argument("--cuts", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--lrc-out")
    a = ap.parse_args()
    root = Path(a.project).resolve()
    doc = X.load(root)
    sg = dict(doc.get("song") or {})
    sdir = root / "media" / "song"

    def inside(f: str, name: str | None = None) -> str:
        src = Path(f).resolve()
        if root in src.parents:
            return str(src.relative_to(root))
        sdir.mkdir(parents=True, exist_ok=True)
        dest = sdir / (name or re.sub(r"[^\w.-]+", "-", src.name))
        shutil.copyfile(src, dest)
        return str(dest.relative_to(root))

    if a.check or a.lrc_out or a.cuts and not (a.song or a.retime):
        if not X.song_of(doc):
            sys.exit("error: no song yet: lyrics.py PROJECT --song FILE --lyrics FILE")
        if a.cuts:
            beats = X.song_beats(root, doc)[0]
            n = place_cuts(doc, beats)
            X.save(root, doc)
            print(f"cuts placed: {n} of {len(doc['shots']) - 1} on a beat")
        if a.lrc_out:
            lrc_out(doc, Path(a.lrc_out))
            print(f"wrote {a.lrc_out}")
        if a.check:
            print_check(root, doc)
        return
    if not (a.song or sg.get("src")):
        sys.exit("error: --song FILE (the user's song: mp3, m4a, wav, flac, ogg)")
    if a.song:
        sg["src"] = inside(a.song, "song" + Path(a.song).suffix.lower())
    if a.lyrics:
        sg["lyrics"] = inside(a.lyrics, "lyrics.txt")
        sg.pop("lrc", None)
    if a.lrc:
        sg["lrc"] = inside(a.lrc, "lyrics.lrc")
    for k in ("title", "artist", "license", "credit"):
        if getattr(a, k):
            sg[k] = getattr(a, k)
    if a.page:
        sg["source"] = {**(sg.get("source") or {}), "page": a.page}
    if sg.get("license"):
        sg["source"] = {**(sg.get("source") or {}), "license": sg["license"]}
    if not sg.get("credit") and sg.get("title"):
        sg["credit"] = " — ".join(x for x in (f"《{sg['title']}》", sg.get("artist"), sg.get("license")) if x)
    if not (sg.get("lyrics") or sg.get("lrc")):
        sys.exit("error: --lyrics FILE (one sung line per line, exactly as the song has them) or --lrc FILE")
    doc["song"] = sg
    song = root / sg["src"]
    if not song.is_file():
        sys.exit(f"error: {song} not found")
    texts = read_lines(root / sg["lyrics"]) if sg.get("lyrics") else [r["line"] for r in read_lrc(root / sg["lrc"])]
    lang = a.language or ("zh" if any(CJK.search(t) for t in texts) else "en")
    tfile = sdir / (Path(sg["src"]).stem + ".times.json")
    sdir.mkdir(parents=True, exist_ok=True)
    print(f"measuring {sg['src']} (beats{'' if sg.get('lrc') else ', and what is sung'}) …", flush=True)
    meas = measure(root, song, tfile, listen=True, language=lang)
    if meas:
        sg["times"] = str(tfile.relative_to(root))
        sg["bpm"] = meas.get("bpm")
    dur = float(meas.get("duration") or X.clip_seconds(song))
    if a.start is not None:
        sg["start"] = round(max(0.0, a.start), 3)
    if a.end is not None:
        sg["end"] = round(min(dur, a.end), 3)
    sg.setdefault("start", 0.0)
    sg.setdefault("end", round(dur, 3))
    sg.setdefault("fade", 3.0)
    timed = timed_lines(root, doc, meas)
    doc["shots"] = write_shots(doc, timed, float(sg["start"]), float(sg["end"]), keep=True)
    doc.setdefault("voice", {})["off"] = True
    doc.setdefault("subtitles", {})["on"] = False
    if sg.get("title") and (not doc.get("title") or doc.get("title") == root.name):
        doc["title"] = sg["title"]
    n = place_cuts(doc, (meas or {}).get("beats") or [])
    X.save(root, doc)
    lyr = [s for s in doc["shots"] if s.get("sung")]
    weak = [s["id"] for s, r in zip(lyr, [r for r in timed if r.get("start") is not None and sg["start"] <= r["start"] < sg["end"] - 0.5])
            if r.get("conf", 1) < 0.4 or r.get("guessed")]
    print(f"{len(doc['shots'])} shots ({len(lyr)} lines) over {sg['start']:.1f}–{sg['end']:.1f} s of the song"
          + (f", {meas.get('bpm')} bpm, {n} cuts on a beat" if meas else ""))
    if weak:
        print(f"timed by little that was heard: {', '.join(weak)}; check them (lyrics.py {a.project} --check)")
    print(f"next: lyrics.py {a.project} --check; then each shot's form, key words (**…**), label and picture (SKILL.md)")


if __name__ == "__main__":
    main()
