#!/usr/bin/env python3
"""Create a new ViralFactory project folder.

  init_project.py TARGET --source clip.mp4 --cast A=blue.png --cast B=orange.png [--title "..."] [--link]

TARGET may be new, empty, or hold unrelated files (a launcher, notes, an agent's
own folder): those are left alone and listed. It refuses a folder that already
holds anything this script writes, so an existing project is never overwritten. It creates the layout, copies the source clip and cast
pictures in (symlinks them with --link), copies this skill's scripts and model
cards into TARGET/scripts so the project does not depend on where the skill is
installed, writes viralfactory.json, starts the run log, and runs the doctor.

Write the user's request verbatim to TARGET/brief.md yourself afterwards.
Keep TARGET/progress.md current from then on.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DIRS = ["source", "cast", "shots", "depth", "sheets", "guides", "prompts/sheets", "prompts/guides",
        "prompts/video", "gen", "final-shots", "review/guides", "replay", "scripts", "models"]
PROGRESS = """# Progress

Rewrite this file (do not append) at the end of every stage and before any wait.
Another agent must be able to pick up the job from this file alone.

- **Now:** setting up the project.
- **Model:** not chosen yet.
- **Agreed:** nothing yet. No generation is confirmed.
- **Running:** none.
- **Open:** none.
- **Next:** fill viralfactory.json, then cut and measure the shots.
"""


def place(src: Path, dst: Path, link: bool) -> None:
    if link:
        os.symlink(src.resolve(), dst)
    else:
        shutil.copy2(src, dst)


def copy_runtime(target: Path) -> None:
    """Scripts, adapters and model cards, so the project runs on its own."""
    scripts = target / "scripts"
    for f in HERE.glob("*.py"):
        shutil.copy2(f, scripts / f.name)
    if (HERE / "adapters").is_dir():
        shutil.copytree(HERE / "adapters", scripts / "adapters", dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("__pycache__"))
    cards = next((d for d in (HERE / "models", HERE.parent / "models") if d.is_dir()), None)
    if cards:
        shutil.copytree(cards, scripts / "models", dirs_exist_ok=True)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("target")
    p.add_argument("--source", required=True, help="the original video")
    p.add_argument("--cast", action="append", default=[], metavar="ID=IMAGE",
                   help="a new character: short id (A, B, hero...) and its picture; repeat per character")
    p.add_argument("--title", default="")
    p.add_argument("--link", action="store_true", help="symlink source and cast files instead of copying")
    args = p.parse_args()

    target = Path(args.target).resolve()
    ours = {d.split("/")[0] for d in DIRS} | {"viralfactory.json", "progress.md", "brief.md", ".gitignore", ".trace"}
    present = sorted(x.name for x in target.iterdir()) if target.exists() else []
    clash = [n for n in present if n in ours]
    if clash:
        sys.exit(f"Target already holds project files ({', '.join(clash[:6])}): {target}\n"
                 "Ask the user whether to continue that project or pick a new folder.")
    others = [n for n in present if n not in (".git", ".DS_Store")]
    source = Path(args.source)
    if not source.is_file():
        sys.exit(f"error: no such video: {source}")
    cast = []
    for item in args.cast:
        if "=" not in item:
            sys.exit(f"error: --cast needs ID=IMAGE, got {item}")
        cid, img = item.split("=", 1)
        if not re.fullmatch(r"[A-Za-z0-9_]{1,24}", cid):
            sys.exit(f"error: cast id must be letters, digits or _ (file names are built from it): {cid}")
        if not Path(img).is_file():
            sys.exit(f"error: no such image: {img}")
        cast.append((cid, Path(img)))

    for d in DIRS:
        (target / d).mkdir(parents=True, exist_ok=True)
    place(source, target / "source" / source.name, args.link)
    cast_json = []
    for cid, img in cast:
        dst = target / "cast" / f"{cid}{img.suffix.lower()}"
        place(img, dst, args.link)
        cast_json.append({"id": cid, "name": "", "image": f"cast/{dst.name}", "replaces": "",
                          "real_person": False, "faceless": False})
    copy_runtime(target)

    config = {
        "schema": "viralfactory/v2",
        "title": args.title or target.name,
        "created": dt.date.today().isoformat(),
        "source": f"source/{source.name}",
        "range": None,
        # Which model, through which channel, with which strategy (references/models.md).
        # overrides is a merge patch on the model's card: put probe results and prices here.
        "video": {"model": "", "channel": "", "strategy": "", "size": "", "language": "", "overrides": {}},
        # What the image model you use can do; sheet layouts follow from it (references/workflow.md §3).
        "image_model": {"name": "", "max_reference_images": None, "note": ""},
        "style": "match-source",
        "remove_watermark": False,
        "confirm": "once",
        "cast": cast_json,
        "budget": {"currency": "", "confirmed": None, "spent": 0},
        "status": "preparing",
    }
    (target / "viralfactory.json").write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (target / "progress.md").write_text(PROGRESS, encoding="utf-8")
    (target / ".gitignore").write_text(".trace/steps/\ngen/*/*/in/\n__pycache__/\n", encoding="utf-8")

    subprocess.run([sys.executable, str(target / "scripts" / "trace.py"), "init", config["title"]],
                   cwd=target, check=True, stdout=subprocess.DEVNULL)
    doctor = subprocess.run([sys.executable, str(target / "scripts" / "doctor.py"), "--quiet"], cwd=target)

    print(f"project     {target}")
    if others:
        print(f"left alone  {', '.join(others[:8])}{' ...' if len(others) > 8 else ''}")
    print(f"source      {config['source']}")
    print(f"cast        {', '.join(c['id'] for c in cast_json) or '(none yet)'}")
    print("next        write brief.md verbatim, then: python3 scripts/trace.py artifact brief.md source cast --stage S1_input")
    print("            choose the model: python3 scripts/models.py list")
    if doctor.returncode:
        print("doctor      something required is missing (see above)")


if __name__ == "__main__":
    main()
