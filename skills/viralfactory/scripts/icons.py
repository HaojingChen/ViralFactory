#!/usr/bin/env python3
"""Flat icons for the `scene` layout: Microsoft's Fluent Emoji, flat style (MIT licence; no credit needed on screen).

The set (about 3,200 icons, 9 MB) is fetched once from the npm registry (@iconify-json/fluent-emoji-flat) into
$VF_HOME/cache/icons and read from there; a project gets only the icons it uses, as SVG files in media/icons/.

  icons.py search WORDS...      names that contain all the words (English: rocket, mobile phone, money bag, robot)
  icons.py get NAME PROJECT_DIR  write media/icons/NAME.svg into the project (explainer.py does this by itself)

Python standard library only.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import re
import sys
import tarfile
import urllib.request
from pathlib import Path

PACKAGE = "@iconify-json/fluent-emoji-flat"
VERSION = "1.2.6"
TARBALL = f"https://registry.npmjs.org/{PACKAGE}/-/fluent-emoji-flat-{VERSION}.tgz"
LICENCE = "Fluent Emoji (flat) © Microsoft, MIT licence"


def cache() -> Path:
    return Path(os.environ.get("VF_HOME") or Path.home() / ".viralfactory") / "cache" / "icons"


def _fetch() -> Path:
    """Download the set once (about 2 MB packed) and keep its icons.json; checks npm's sha512 integrity."""
    out = cache() / f"fluent-emoji-flat-{VERSION}.json"
    if out.exists():
        return out
    out.parent.mkdir(parents=True, exist_ok=True)
    print(f"fetching the flat icon set ({PACKAGE} {VERSION}, MIT) once …", file=sys.stderr)
    meta = json.load(urllib.request.urlopen(f"https://registry.npmjs.org/{PACKAGE}/{VERSION}", timeout=60))
    want = meta["dist"]["integrity"]
    data = urllib.request.urlopen(meta["dist"]["tarball"], timeout=120).read()
    import base64
    got = "sha512-" + base64.b64encode(hashlib.sha512(data).digest()).decode()
    if got != want:
        sys.exit("error: the icon set downloaded does not match the registry's checksum; try again later")
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tf:
        member = tf.getmember("package/icons.json")
        raw = tf.extractfile(member).read()
    json.loads(raw)                       # it parses
    tmp = out.with_suffix(".part")
    tmp.write_bytes(raw)
    os.replace(tmp, out)
    return out


_SET = None


def _set() -> dict:
    global _SET
    if _SET is None:
        _SET = json.loads(_fetch().read_text(encoding="utf-8"))
    return _SET


def names() -> list[str]:
    d = _set()
    return sorted(set(d["icons"]) | set(d.get("aliases", {})))


def exists(name: str) -> bool:
    d = _set()
    return name in d["icons"] or name in d.get("aliases", {})


def search(words: list[str], n: int = 40) -> list[str]:
    ws = [w.lower() for w in " ".join(words).replace("_", "-").split() if w]
    hits = [x for x in names() if all(w in x for w in ws)]
    # plain names first (no skin tones), shorter first
    tone = re.compile(r"-(light|medium-light|medium|medium-dark|dark)$")
    hits.sort(key=lambda x: (bool(tone.search(x)), len(x), x))
    return hits[:n]


def svg(name: str) -> str:
    d = _set()
    al = d.get("aliases", {})
    seen = 0
    while name in al and seen < 5:
        name, seen = al[name]["parent"], seen + 1
    ic = d["icons"].get(name)
    if not ic:
        raise KeyError(name)
    w, h = ic.get("width", d.get("width", 32)), ic.get("height", d.get("height", 32))
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="256" height="256">{ic["body"]}</svg>'


SAFE = re.compile(r"^[a-z0-9][a-z0-9-]{0,80}$")


def get(name: str, root: Path) -> Path:
    """media/icons/NAME.svg in the project (written once)."""
    if not SAFE.match(name or ""):
        raise KeyError(name)
    f = root / "media" / "icons" / f"{name}.svg"
    if not f.exists():
        body = svg(name)
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(body, encoding="utf-8")
    return f


def main() -> None:
    a = sys.argv[1:]
    if not a or a[0] not in ("search", "get"):
        sys.exit(__doc__)
    if a[0] == "search":
        hits = search(a[1:])
        print("\n".join(hits) if hits else "no icon by those words; try one English word (car, phone, money, house, robot, rocket)")
    else:
        if len(a) != 3:
            sys.exit("usage: icons.py get NAME PROJECT_DIR")
        try:
            print(get(a[1], Path(a[2])))
        except KeyError:
            sys.exit(f"error: no icon {a[1]!r}; icons.py search WORD")


if __name__ == "__main__":
    main()
