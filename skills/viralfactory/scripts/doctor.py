#!/usr/bin/env python3
"""Check that this machine can run the ViralFactory workflow.

  doctor.py            full report, exit 1 if something required is missing
  doctor.py --quiet    print only problems

Never prints credential values; for API keys it only says whether a variable is set.
The key names come from the model cards, so a new card's channel shows up here.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

problems = 0
quiet = False


def line(name: str, state: str, detail: str) -> None:
    if not quiet or state in ("MISSING", "FOUND"):
        print(f"{name:22} {state:9} {detail}")


def ffmpeg_major(tool: str) -> tuple[str, int]:
    path = shutil.which(tool)
    if not path:
        return "", 0
    out = subprocess.run([path, "-version"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True).stdout
    m = re.search(r"version\s+n?(\d+)\.", out)
    return path, int(m.group(1)) if m else 0


def other_python() -> str:
    """A Python on this machine that has Pillow and numpy, when this one lacks them."""
    seen, names = set(), []
    for env in ("VIRALFACTORY_PYTHON", "VIRTUAL_ENV", "CONDA_PREFIX"):
        v = os.environ.get(env)
        if v:
            names.append(v if env == "VIRALFACTORY_PYTHON" else str(Path(v) / "bin" / "python"))
    names += ["python3"] + [f"python3.{n}" for n in range(14, 8, -1)] + ["python"]
    for name in names:
        path = shutil.which(name) or (name if Path(name).is_file() else None)
        if not path or os.path.realpath(path) in seen or os.path.realpath(path) == os.path.realpath(sys.executable):
            continue
        seen.add(os.path.realpath(path))
        try:
            if subprocess.run([path, "-c", "import PIL, numpy"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                              timeout=20).returncode == 0:
                return path
        except (OSError, subprocess.TimeoutExpired):
            pass
    return ""


def channels() -> list[tuple[str, str, dict]]:
    here = Path(__file__).resolve().parent
    out = []
    for d in (Path.cwd() / "models", here / "models", here.parent / "models"):
        if not d.is_dir():
            continue
        for f in sorted(d.glob("*.json")):
            if f.name.startswith("_"):
                continue
            try:
                card = json.loads(f.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                line(f.name, "MISSING", "model card is not valid JSON")
                continue
            for cid, ch in (card.get("channels") or {}).items():
                if (card.get("id"), cid) not in [(m, c) for m, c, _ in out]:
                    out.append((card.get("id", f.stem), cid, ch))
    return out


def main() -> None:
    global problems, quiet
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--quiet", action="store_true")
    quiet = p.parse_args().quiet
    if not quiet:
        print("ViralFactory doctor\n")

    v = sys.version_info
    if v >= (3, 9):
        line("Python", "OK", f"{v.major}.{v.minor}.{v.micro}")
    else:
        line("Python", "MISSING", f"{v.major}.{v.minor}; need 3.9+"); problems += 1
    missing = []
    for mod, pkg in (("PIL", "pillow"), ("numpy", "numpy")):
        try:
            m = __import__(mod)
            line("Pillow" if mod == "PIL" else mod, "OK", getattr(m, "__version__", ""))
        except ImportError:
            line("Pillow" if mod == "PIL" else mod, "MISSING", f"{sys.executable} -m pip install {pkg}"); problems += 1
            missing.append(pkg)
    if missing:
        other = other_python()
        if other:
            line("Another Python", "FOUND", f"{other} has Pillow and numpy: run every script with it")
    for tool in ("ffmpeg", "ffprobe"):
        path, major = ffmpeg_major(tool)
        if not path:
            line(tool, "MISSING", "install ffmpeg 6 or newer"); problems += 1
        elif major and major < 6:
            line(tool, "MISSING", f"version {major} at {path}; need 6 or newer"); problems += 1
        else:
            line(tool, "OK", f"{major or '?'} at {path}")

    study = Path(os.environ.get("VF_STUDY_PYTHON") or Path(os.environ.get("VF_HOME") or Path.home() / ".viralfactory") / "study"
                 / ("Scripts/python.exe" if os.name == "nt" else "bin/python"))
    line("Explainer word times", "OK" if study.is_file() else "ADVISED",
         f"{study} hears when each word is said" if study.is_file() else
         "without the study environment names and figures can show before the voice says them, and subtitles only "
         "roughly follow it: python3 scripts/vf.py setup --install --study")
    depth = os.environ.get("VIRALFACTORY_DEPTH_CMD", "")
    line("Structure video", "OPTIONAL", "VIRALFACTORY_DEPTH_CMD is set" if depth else
         "the control strategy needs a local video depth model such as Video Depth Anything")
    line("Image generation", "OPTIONAL", "host-dependent: a built-in image tool, an API or a local model")
    if not quiet:
        print("\nVideo channels (models.py list shows what each can do):")
        for mid, cid, ch in channels():
            env = ch.get("key_env")
            state = "local, no key" if ch.get("kind") == "local" else (f"{env} is set" if env and os.environ.get(env) else f"{env} is not set")
            print(f"  {mid:18} {cid:15} {ch.get('status', '?'):9} {state}")
        print()
    if problems:
        print(f"{problems} required item(s) missing.")
        sys.exit(1)
    if not quiet:
        print("Core workflow ready. A channel needs its key (or its local server) only when you choose it.")


if __name__ == "__main__":
    main()
