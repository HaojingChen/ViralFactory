#!/usr/bin/env python3
"""Check the guides an agent works from: SKILL.md, types/, references/, skills/.

  docs_check.py              links, anchors, commands, flags; how much one film makes an agent read; repeated passages
  docs_check.py --sizes      only the reading table

Exit 1 when a link or an anchor goes nowhere, or a command or a flag named in a guide does not exist. A guide over its
size or a passage written in several places is only reported: the page wants shortening (skills/MAKING.md, "Changing a
skill that already works").
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

VF = Path(__file__).resolve().parent.parent
CORE = ["SKILL.md", "types/explainer/README.md", "references/story.md", "references/topics.md",
        "references/viewer-review.md"]        # what every explainer film reads, beside its skill's own page
LIMIT = {"SKILL.md": 13000, "types/explainer/README.md": 32000, "skill": 19000, "film": 75000}     # characters
SPECIAL = ("scenes", "board", "lyrics", "drawn-clips")      # guides a skill that names them cannot do without
REPEAT = 200           # a paragraph this long (characters) in three files or more is reported


def pages() -> list[Path]:
    return sorted(p for p in VF.rglob("*.md") if "node_modules" not in p.parts)


def prose(text: str) -> str:
    return re.sub(r"^```.*?^```", "", text, flags=re.S | re.M)


def slugs(text: str) -> set[str]:
    """The anchors GitHub gives a page's headings."""
    out: dict[str, int] = {}
    for h in re.findall(r"^#{1,6} +(.+?) *$", prose(text), re.M):
        h = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", h).replace("`", "").replace("*", "")
        s = re.sub(r"[^\w\- ]", "", h.lower()).replace(" ", "-")
        out[s] = out.get(s, -1) + 1
        if out[s]:
            out[f"{s}-{out[s]}"] = 0
    return set(out)


def links(page: Path, text: str) -> list[str]:
    bad = []
    for target in re.findall(r"\]\(([^)\s]+)\)", re.sub(r"`[^`\n]*`", "", prose(text))):
        if re.match(r"[a-z]+:|//", target):
            continue
        path, _, anchor = target.partition("#")
        to = (page.parent / path).resolve() if path else page
        if not to.exists():
            bad.append(f"no such file: {target}")
        elif anchor and to.suffix == ".md" and anchor not in slugs(to.read_text(encoding="utf-8")):
            bad.append(f"no such heading: {target}")
    return bad


def commands(text: str, src: dict[str, str]) -> list[str]:
    """`vf X`, `vf.py X` and `name.py …` in code: does the subcommand, the script and each flag exist?"""
    bad = []
    code = re.findall(r"`([^`\n]+)`", re.sub(r"`([^`]*)\n *([^`]*)`", r"`\1 \2`", prose(text)))
    code += [line for block in re.findall(r"^```(?:sh|bash)?\n(.*?)^```", text, re.S | re.M) for line in block.splitlines()]
    for c in code:
        for part in re.split(r"\s*(?:;|&&|\|\|)\s*", c):
            m = re.match(r"(?:python3 +)?(?:<viralfactory>/|\S*/)?(?:scripts/)?(vf|[a-z_]+\.py)\b *(.*)", part.strip())
            if not m or (m[1] == "vf" and not m[2]):
                continue
            name = "vf.py" if m[1] == "vf" else m[1]
            if name not in src:
                at = re.search(r"scripts/\S+", part)
                if at and not (VF / at[0]).exists():
                    bad.append(f"no such script: {at[0]}")
                continue
            words = m[2].split()
            sub = words[0] if words else ""
            if name == "vf.py" and re.fullmatch(r"[a-z][a-z-]+", sub) and f'"{sub}"' not in src[name]:
                bad.append(f"no such command: vf {sub}")
            everywhere = "".join(src.values()) if name == "vf.py" else src[name]      # vf hands its flags on
            for flag in re.findall(r"(?<!\S)(--[a-z][a-z-]+)", m[2]):
                if flag != "--help" and f'"{flag}"' not in everywhere and f"'{flag}'" not in everywhere:
                    bad.append(f"no such flag: {name} {sub} {flag}")
    return bad


def sizes() -> list[str]:
    n = {p: len((VF / p).read_text(encoding="utf-8")) for p in CORE}
    base, out = sum(n.values()), []
    for p in CORE:
        over = "  over its size" if n[p] > LIMIT.get(p, 10 ** 9) else ""
        out.append(f"  {n[p]:>7,}  {p}{over}")
    for d in sorted((VF / "skills").glob("*/SKILL.md")):
        if "types/explainer/README.md" not in d.read_text(encoding="utf-8"):
            continue
        text = d.read_text(encoding="utf-8")
        k = len(text) + sum(len(g.read_text(encoding="utf-8")) for g in (VF / "types/explainer/guides").glob("*.md")
                            if g.stem in SPECIAL and f"guides/{g.name}" in text)
        over = "  over its size" if k > LIMIT["skill"] or base + k > LIMIT["film"] else ""
        out.append(f"  {base + k:>7,}  one {d.parent.name} film (its own pages {k:,}){over}")
    return out


def repeated(texts: dict[Path, str]) -> list[str]:
    seen: dict[str, set[str]] = {}
    for p, t in texts.items():
        for para in re.split(r"\n\s*\n", prose(t)):
            k = re.sub(r"\s+", " ", para).strip()
            if len(k) >= REPEAT:
                seen.setdefault(k, set()).add(str(p.relative_to(VF)))
    return [f"  {len(k)} characters in {len(f)} files ({', '.join(sorted(f)[:3])} …): {k[:70]}…"
            for k, f in sorted(seen.items(), key=lambda x: -len(x[0]) * len(x[1])) if len(f) >= 3]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sizes", action="store_true", help="only how much there is to read")
    a = ap.parse_args()
    texts = {p: p.read_text(encoding="utf-8") for p in pages()}
    wrong = 0
    if not a.sizes:
        src = {p.name: p.read_text(encoding="utf-8") for p in (VF / "scripts").glob("*.py")}
        for p, t in texts.items():
            for b in dict.fromkeys(links(p, t) + commands(t, src)):
                print(f"{p.relative_to(VF)}: {b}")
                wrong += 1
        print(f"{len(texts)} pages, {wrong} wrong" if wrong else f"{len(texts)} pages: every link, command and flag exists")
    print("characters to read:")
    print("\n".join(sizes()))
    if not a.sizes:
        rep = repeated(texts)
        print("written in three places or more:" if rep else "nothing long is written in three places")
        print("\n".join(rep))
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
