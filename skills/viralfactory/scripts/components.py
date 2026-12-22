#!/usr/bin/env python3
"""Discover, check and preview motion graphics for explainer shots."""
from __future__ import annotations

import argparse
import html
import json
import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HOME = Path(__file__).resolve().parents[1] / "types" / "explainer"
DIR = HOME / "components"
API = HOME / "components.js"


def discover() -> dict:
    """Read only the JSON argument of each registration, without executing JS."""
    specs = {}
    for path in sorted(DIR.glob("*.js")):
        src = path.read_text(encoding="utf-8")
        match = re.match(r'\s*MG\.register\(\s*', src)
        if not match:
            raise ValueError(f"{path}: start with MG.register(JSON, draw)")
        try:
            spec, end = json.JSONDecoder().raw_decode(src, match.end())
            if not src[end:].lstrip().startswith(",") or not isinstance(spec, dict):
                raise ValueError("expected JSON object followed by a comma")
            name = spec["name"]
            if not re.fullmatch("[a-z][a-z0-9_]*", name) or name != path.stem or spec["example"]["layout"] != name:
                raise ValueError("filename, name and example layout must match")
            if "settle" in spec and (type(spec["settle"]) not in (float, int) or not 0 < spec["settle"] < math.inf):
                raise ValueError("settle must be a positive duration")
            if "reveal" in spec and spec["reveal"] not in spec["fields"]:
                raise ValueError("reveal must name a declared field")
            if not spec["zh"] or not spec["purpose"] or not isinstance(spec["fields"], dict):
                raise ValueError("supply zh, purpose and fields")
            specs[name] = spec
        except (KeyError, TypeError, ValueError) as err:
            raise ValueError(f"{path}: invalid component declaration ({err})") from err
    return specs


def problems(fields: dict, shot: dict, prefix: str) -> list[str]:
    """Check declared fields, including each item of an array."""
    errors = []

    def check(v, f, key):
        kind = f["type"]
        valid = {"array": isinstance(v, list), "string": isinstance(v, str) and bool(v.strip()),
                 "object": isinstance(v, dict), "boolean": isinstance(v, bool),
                 "number": type(v) in (int, float) and abs(v) <= sys.float_info.max}
        if not valid[kind]:
            expected = {"object": "an object", "array": "an array", "string": "a nonempty string"}
            errors.append(f"{key} must be {expected.get(kind, 'a ' + kind)}")
            return
        if "enum" in f and v not in f["enum"]:
            errors.append(f"{key} must be one of {', '.join(map(str, f['enum']))}")
        n = len(v) if kind in ("array", "string") else v
        unit = {"array": " items", "string": " characters"}.get(kind, "")
        for limit, words in (("min", "at least"), ("max", "at most")):
            if limit in f and (n < f[limit] if limit == "min" else n > f[limit]):
                errors.append(f"{key} must be {words} {f[limit]}{unit}")
        if kind == "object":
            fields = f["fields"]
            if variants := f.get("kinds"):
                tag = v.get("kind")
                if not isinstance(tag, str) or tag not in variants:
                    errors.append(f"{key}.kind must be one of {', '.join(variants)}")
                    return
                fields = {**fields, **variants[tag]}
                # Picture picking and review attach their own metadata.
                extra = v.keys() - fields.keys() - {"kind", "source", "review"}
                if extra:
                    errors.append(f"{key}: unknown fields for {tag}: {', '.join(sorted(extra))}")
            errors.extend(problems(fields, v, key + "."))
        if kind == "array":
            start = len(errors)
            for i, item in enumerate(v):
                check(item, f["of"], f"{key}[{i}]")
            if len(errors) == start and "descending" in f:
                k = f["descending"]
                if any(a[k] < b[k] for a, b in zip(v, v[1:])):
                    errors.append(f"{key} must have non-increasing {k}")

    for k, f in fields.items():
        if k in shot:
            check(shot[k], f, prefix + k)
        elif not f.get("optional"):
            errors.append(f"{prefix}{k} is required")
    return errors


def describe(fields, prefix=""):
    for k, f in fields.items():
        kind = f["type"]
        unit = {"array": " items", "string": " characters"}.get(kind, "")
        parts = [kind, "optional" if f.get("optional") else "required"]
        for limit in ("min", "max"):
            if limit in f:
                parts.append(f"{limit} {f[limit]}{unit}")
        if "enum" in f:
            parts.append(" / ".join(map(str, f["enum"])))
        if "descending" in f:
            parts.append("non-increasing " + f["descending"])
        if f.get("note"):
            parts.append(f["note"])
        yield f"- `{prefix}{k}` ({', '.join(parts)})"
        if kind == "object":
            yield from describe(f["fields"], prefix + k + ".")
            for tag, fields in f.get("kinds", {}).items():
                yield f"\n**`{prefix}{k}.kind` = `{tag}`**\n"
                yield from describe(fields, prefix + k + ".")
        if kind == "array":
            yield from describe({"[]": f["of"]}, prefix + k)


def entry(spec):
    example = json.dumps(spec["example"], ensure_ascii=False, indent=2)
    fields = "\n".join(describe(spec["fields"]))
    return f"## {spec['name']} · {spec['zh']}\n\n{spec['purpose']}\n\n{fields}\n\n```json\n{example}\n```\n"


def render(runner, *args):
    """A JS page error can leave a file even when rendering failed."""
    result = subprocess.run(["node", str(runner), *args], text=True, stdout=subprocess.PIPE, check=True)
    report = json.loads(result.stdout)
    if report["errors"]:
        sys.exit("render errors\n" + "\n".join(report["errors"]))
    print(result.stdout.strip())


def preview(e, args, selected):
    """Draw examples through the same page and timing code as a film."""
    tall = args.ratio == "9:16"
    w, h = (432, 768) if tall else (768, 432)
    dur = 3.0
    out = args.output.resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        jobs, cells = [], []
        for spec in selected:
            shot = spec["example"]
            doc = {**e.defaults(), "canvas": {"w": w, "h": h, "fps": 24}, "shots": [shot], "style": args.style}
            data = e.shot_data(DIR, doc, shot, dur)
            name = spec["name"]
            if args.command == "clip":
                source = base / "shot.json"
                source.write_text(json.dumps(data), encoding="utf-8")
                render(e.RENDER, str(e.LAYOUT), str(out), "--data", str(source), "--duration", str(dur),
                       "--width", str(w), "--height", str(h), "--fps", "24")
                return
            jpg = base / f"{name}.jpg"
            data["still"] = True
            jobs.append(dict(page=str(e.LAYOUT), data=data, t=dur, width=w, height=h, jpg=str(jpg)))
            cells.append(f'<div><img src="{jpg.name}">{name}　{html.escape(spec["zh"])}</div>')

        cols = min(len(cells), 5 if tall else 2)
        tw, th = (288, 512) if tall else (576, 324)
        page = base / "sheet.html"
        font = (HOME / "fonts" / "LXGWWenKai-Medium.ttf").as_uri()
        page.write_text(f"""<!doctype html><meta charset="utf-8"><style>
        @font-face{{font-family:sheet;src:url('{font}')}}
        body{{margin:16px;background:#161922;color:white;display:grid;gap:16px;
        grid-template-columns:repeat({cols},{tw}px);text-align:center;font:700 21px/42px sheet}}
        img{{width:{tw}px;height:{th}px;display:block}}</style>{''.join(cells)}""", encoding="utf-8")
        batch = base / "list.json"
        for group in (jobs, [dict(page=str(page), jpg=str(out), width=16 + cols * (tw + 16),
                                  height=16 + math.ceil(len(cells) / cols) * (th + 58))]):
            batch.write_text(json.dumps(group), encoding="utf-8")
            render(e.RENDER, "--batch", str(batch))


def main():
    import explainer as e
    specs = e.COMPONENTS
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list")
    commands.add_parser("catalog")
    commands.add_parser("show").add_argument("name", choices=specs)
    for cmd in ("sheet", "clip"):
        p = commands.add_parser(cmd)
        if cmd == "clip":
            p.add_argument("name", choices=specs)
        else:
            p.add_argument("--only", help="comma-separated component names")
        p.add_argument("--style", default="pop", choices=e.STYLES)
        p.add_argument("--ratio", default="16:9", choices=["16:9", "9:16"])
        p.add_argument("-o", "--output", type=Path, required=True)
    args = parser.parse_args()
    names = [args.name] if hasattr(args, "name") else list(specs)
    if getattr(args, "only", None):
        names = [n.strip() for n in args.only.split(",")]
    for name in names:
        if name not in specs:
            parser.error(f"unknown component {name!r}")
        errors = e.check(DIR, {**e.defaults(), "shots": [specs[name]["example"]]})
        if errors:
            parser.error(f"{name} example: " + ", ".join(errors))
    selected = [specs[n] for n in names]
    if args.command == "list":
        for s in selected:
            print(s["name"], s["zh"], s["purpose"], sep="\t")
    elif args.command == "show":
        print(entry(selected[0]))
    elif args.command == "catalog":
        header = "# Motion graphics\n\nGenerated by `python3 scripts/components.py catalog`. See [the guide](../README.md) for timing and previews.\n\n"
        (DIR / "CATALOG.md").write_text(header + "\n".join(map(entry, selected)), encoding="utf-8")
    else:
        preview(e, args, selected)


if __name__ == "__main__":
    main()
