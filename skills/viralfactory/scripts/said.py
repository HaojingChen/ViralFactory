#!/usr/bin/env python3
"""Did the voice say the line? A made voice now and then repeats a syllable (越越厚), adds one (高管啊), or drops a word.

  said.py PROJECT            every line whose voice does not seem to say it as written (exit 1 when there is one)

The line is compared with what was heard of it (explainer.speech_times). Only a different number of syllables counts:
a character heard as another in its place is most often the listener's spelling (柯氏喙鲸 heard as 科室汇金), and Latin
words, digits and long runs of zeros are left out, because the listener writes them its own way. voice.py make uses
this on every new line and says a doubtful one again. Needs the study environment; without it nothing is checked.
"""
from __future__ import annotations

import difflib
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

EN_NUMBER = re.compile(r"\d|^(zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|\w+teen|twenty|thirty|forty|"
                       r"fifty|sixty|seventy|eighty|ninety|hundred|thousand|million|billion|trillion|and|point|percent|first|"
                       r"second|third|\w+th|\w+ty-\w+)$")


def _zh(text: str, heard: str) -> list[str]:
    flat = lambda x: re.sub(r"[零〇]+", "零", re.sub(r"\W", "", x.replace("〇", "零")).lower())
    a, b = flat(text), flat(heard)
    odd = lambda x: re.search(r"[a-z0-9]", x)
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal" or i2 - i1 == j2 - j1 or odd(a[max(0, i1 - 1):i2 + 1]) or odd(b[max(0, j1 - 1):j2 + 1]):
            continue
        near = a[max(0, i1 - 3):i2 + 3]
        more = (j2 - j1) - (i2 - i1)
        out.append(f"“{b[j1:j2]}” for “{a[i1:i2]}” near “{near}”" if i2 > i1 and j2 > j1 else
                   f"“{b[j1:j2]}” added near “{near}”" if more > 0 else f"“{a[i1:i2]}” left out near “{near}”")
    return out


def _en(text: str, heard: str) -> list[str]:
    words = lambda x: re.findall(r"[a-z0-9]+(?:['’-][a-z0-9]+)*", x.lower())
    a, b = words(text), words(heard)
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal" or any(EN_NUMBER.search(w) for w in a[max(0, i1 - 1):i2 + 1] + b[max(0, j1 - 1):j2 + 1]):
            continue
        la, lb = len("".join(a[i1:i2])), len("".join(b[j1:j2]))
        if abs(la - lb) >= 5 and abs((i2 - i1) - (j2 - j1)) >= 2 or op == "insert" and b[j1:j2] == b[j1 - (j2 - j1):j1]:
            out.append(f"“{' '.join(b[j1:j2])}” for “{' '.join(a[i1:i2])}”")
    return out


def doubts(text: str, heard: dict | None) -> list[str]:
    """What the voice seems to have said otherwise than `text`; [] when it sounds right or was not heard."""
    if not heard or not heard.get("tokens"):
        return []
    if re.search(r"[\u3400-\u9fff]", text):
        return _zh(text, "".join(str(t).replace("▁", "") for t, _ in heard["tokens"]))
    return _en(text, heard.get("text") or "")


def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1].startswith("-"):
        sys.exit(__doc__)
    import explainer as X
    root = Path(sys.argv[1]).resolve()
    audio = {k: a for k, a in X.line_audio(root).items() if a.get("file")}
    heard, bad = X.speech_times(root, audio), 0
    for lid, a in audio.items():
        for d in doubts(a["text"], heard.get(lid)):
            print(f"{lid}: {d}")
            bad += 1
    print(f"{len(heard)} of {len(audio)} lines heard" + (f"; {bad} to listen to; say one again: voice.py make DIR --again ID" if bad else ", all as written"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
