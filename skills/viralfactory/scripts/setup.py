#!/usr/bin/env python3
"""Get one computer (Linux, macOS or Windows) ready to make videos with ViralFactory.

  setup.py                       check only: what is there, what is missing, how to get it
  setup.py --install             also do what can be done without admin rights:
                                   the renderer's browser driver (npm install in runners/render_html),
                                   the two display fonts (SIL OFL, from GitHub)
  setup.py --install --tts       also make the voice environment: a Python venv with torch (CPU) and
                                   qwen-tts in $VF_HOME/tts (default ~/.viralfactory/tts), about 2 GB;
                                   the voice models (about 4 GB each) download on first use
  setup.py --install --study     also make the study environment, which hears when each word is said: in an
                                   explainer, words and figures come on screen as the voice names them and
                                   subtitles follow it; also for making skills from a reference video:
                                   a Python venv with OpenCV, onnxruntime, sherpa-onnx and RapidOCR in
                                   $VF_HOME/study, about 500 MB; the speech models (about 230 MB) download
                                   on the first study
  setup.py --install --agent claude|codex|agents [--copy]
                                 also put this skill where that agent looks
                                 (a link on Linux/macOS; a copy on Windows or with --copy)

System programs it cannot install for you (it prints the command for your system):
Python 3.10+, ffmpeg 6+ (with drawtext), Node.js 18+, and Chrome, Chromium or Edge.
"""
from __future__ import annotations

import argparse
import io
import os
import re
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
sys.path.insert(0, str(HERE))
import _compat as C  # noqa: E402

RENDER = SKILL / "runners" / "render_html"
FONTS = SKILL / "types" / "explainer" / "fonts"
FONT_FILES = {
    "SmileySans-Oblique.ttf": ("https://github.com/atelier-anchor/smiley-sans/releases/download/v2.0.1/smiley-sans-v2.0.1.zip",
                               "OFL-SmileySans.txt", "https://raw.githubusercontent.com/atelier-anchor/smiley-sans/main/LICENSE"),
    "LXGWWenKai-Medium.ttf": ("https://github.com/lxgw/LxgwWenKai/releases/download/v1.530/LXGWWenKai-Medium.ttf",
                              "OFL-LXGWWenKai.txt", "https://raw.githubusercontent.com/lxgw/LxgwWenKai/main/OFL.txt"),
    # display faces a skill's look can ask for (brush, round, block); Google Fonts' copies, SIL OFL
    "MaShanZheng-Regular.ttf": ("https://github.com/google/fonts/raw/main/ofl/mashanzheng/MaShanZheng-Regular.ttf",
                                "OFL-MaShanZheng.txt", "https://github.com/google/fonts/raw/main/ofl/mashanzheng/OFL.txt"),
    "ZCOOLKuaiLe-Regular.ttf": ("https://github.com/google/fonts/raw/main/ofl/zcoolkuaile/ZCOOLKuaiLe-Regular.ttf",
                                "OFL-ZCOOLKuaiLe.txt", "https://github.com/google/fonts/raw/main/ofl/zcoolkuaile/OFL.txt"),
    "ZCOOLQingKeHuangYou-Regular.ttf": ("https://github.com/google/fonts/raw/main/ofl/zcoolqingkehuangyou/ZCOOLQingKeHuangYou-Regular.ttf",
                                        "OFL-ZCOOLQingKeHuangYou.txt", "https://github.com/google/fonts/raw/main/ofl/zcoolqingkehuangyou/OFL.txt"),
    # Latin faces of the lyric layout (a script and condensed caps)
    "Pacifico-Regular.ttf": ("https://github.com/google/fonts/raw/main/ofl/pacifico/Pacifico-Regular.ttf",
                             "OFL-Pacifico.txt", "https://github.com/google/fonts/raw/main/ofl/pacifico/OFL.txt"),
    "BebasNeue-Regular.ttf": ("https://github.com/google/fonts/raw/main/ofl/bebasneue/BebasNeue-Regular.ttf",
                              "OFL-BebasNeue.txt", "https://github.com/google/fonts/raw/main/ofl/bebasneue/OFL.txt"),
    # the deep-dive themes' faces: hand (龙藏体), terminal (VT323), dossier (Courier Prime), pixel (缝合像素 Fusion Pixel)
    "LongCang-Regular.ttf": ("https://github.com/google/fonts/raw/main/ofl/longcang/LongCang-Regular.ttf",
                             "OFL-LongCang.txt", "https://github.com/google/fonts/raw/main/ofl/longcang/OFL.txt"),
    "VT323-Regular.ttf": ("https://github.com/google/fonts/raw/main/ofl/vt323/VT323-Regular.ttf",
                          "OFL-VT323.txt", "https://github.com/google/fonts/raw/main/ofl/vt323/OFL.txt"),
    "CourierPrime-Regular.ttf": ("https://github.com/google/fonts/raw/main/ofl/courierprime/CourierPrime-Regular.ttf",
                                 "OFL-CourierPrime.txt", "https://github.com/google/fonts/raw/main/ofl/courierprime/OFL.txt"),
    "CourierPrime-Bold.ttf": ("https://github.com/google/fonts/raw/main/ofl/courierprime/CourierPrime-Bold.ttf",
                              "OFL-CourierPrime.txt", "https://github.com/google/fonts/raw/main/ofl/courierprime/OFL.txt"),
    "fusion-pixel-12px-proportional-zh_hans.ttf.woff2": (
        "https://github.com/TakWolf/fusion-pixel-font/releases/download/2026.11.10/fusion-pixel-font-12px-proportional-ttf.woff2-v2026.11.10.zip",
        "OFL-FusionPixel.txt", "https://raw.githubusercontent.com/TakWolf/fusion-pixel-font/master/LICENSE-OFL"),
}
AGENT_DIRS = {"claude": Path.home() / ".claude" / "skills",
              "codex": Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "skills",
              "agents": Path.home() / ".agents" / "skills"}

OS = "windows" if C.WINDOWS else "mac" if C.MAC else "linux"
HINT = {
    "python": {"windows": "winget install Python.Python.3.12", "mac": "brew install python@3.12",
               "linux": "sudo apt install python3 python3-venv   (or your distribution's package)"},
    "ffmpeg": {"windows": "winget install Gyan.FFmpeg   (then open a new terminal)", "mac": "brew install ffmpeg",
               "linux": "sudo apt install ffmpeg   (needs version 6 or newer; or a static build from ffmpeg.org)"},
    "node": {"windows": "winget install OpenJS.NodeJS.LTS", "mac": "brew install node",
             "linux": "install Node.js 18+ from nodejs.org or with nvm"},
    "chrome": {"windows": "Edge is already there on Windows 10/11; or install Google Chrome",
               "mac": "install Google Chrome (or set VF_CHROME to another Chromium-based browser)",
               "linux": "sudo apt install chromium   (or install Google Chrome; or set VF_CHROME)"},
}


def tts_dir() -> Path:
    return Path(os.environ.get("VF_HOME") or Path.home() / ".viralfactory") / "tts"


def tts_python(base: Path | None = None) -> Path:
    base = base or tts_dir()
    return base / ("Scripts/python.exe" if C.WINDOWS else "bin/python")


class Report:
    def __init__(self):
        self.missing = 0

    def ok(self, what, detail=""):
        print(f"  ok       {what}" + (f"  ({detail})" if detail else ""))

    def miss(self, what, how, required=True, mark="optional"):
        if required:
            self.missing += 1
        print(f"  {'MISSING ' if required else mark} {what}\n           → {how}")


def version(cmd: list[str]) -> str:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=30).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


def check_python(r: Report):
    v = sys.version_info
    if v >= (3, 10):
        r.ok("Python", f"{v.major}.{v.minor}.{v.micro}")
    else:
        r.miss(f"Python 3.10+ (this is {v.major}.{v.minor})", HINT["python"][OS])


def check_ffmpeg(r: Report):
    ff, fp = shutil.which("ffmpeg"), shutil.which("ffprobe")
    if not ff or not fp:
        return r.miss("ffmpeg and ffprobe", HINT["ffmpeg"][OS])
    first = version([ff, "-hide_banner", "-version"]).splitlines()[:1]
    m = re.search(r"version n?(\d+)", first[0] if first else "")
    major = int(m.group(1)) if m else 0
    filters = version([ff, "-hide_banner", "-filters"])
    if m and major < 6:
        r.miss(f"ffmpeg 6+ (found {major})", HINT["ffmpeg"][OS])
    elif "drawtext" not in filters:
        r.miss("ffmpeg with the drawtext filter (subtitles)", HINT["ffmpeg"][OS] + "  — this build lacks libfreetype")
    else:
        r.ok("ffmpeg", (first[0][:60] if first else ff))
    if not C.font_file() and not shutil.which("fc-match"):
        r.miss("a Chinese font for burned-in subtitles", "set VF_FONT_FILE to a .ttf/.ttc/.otf with Chinese characters", required=False)


def check_node(r: Report, install: bool):
    node, npm = shutil.which("node"), shutil.which("npm")
    if not node or not npm:
        return r.miss("Node.js 18+ and npm (draws the explainer pictures)", HINT["node"][OS])
    v = version([node, "--version"])
    m = re.match(r"v(\d+)", v)
    if m and int(m.group(1)) < 18:
        return r.miss(f"Node.js 18+ (found {v})", HINT["node"][OS])
    r.ok("Node.js", v)
    if not (RENDER / "node_modules" / "puppeteer-core").is_dir():
        if install:
            print("  ...      npm install in runners/render_html")
            subprocess.run([npm, "install", "--omit=dev", "--no-audit", "--no-fund"], cwd=RENDER, check=True)
        else:
            return r.miss("the renderer's browser driver (puppeteer-core)", "run: python scripts/vf.py setup --install")
    r.ok("renderer driver", "puppeteer-core")


def check_chrome(r: Report):
    hit = next((c for c in C.chrome_candidates() if Path(c).is_file()), None)
    if hit:
        r.ok("browser for drawing", hit)
    else:
        r.miss("Chrome, Chromium or Edge (draws the explainer pictures)", HINT["chrome"][OS])


def get_fonts(r: Report, install: bool):
    FONTS.mkdir(parents=True, exist_ok=True)
    for name, (url, lic, lic_url) in FONT_FILES.items():
        f = FONTS / name
        if not f.is_file() and install:
            print(f"  ...      downloading {name}")
            data = urllib.request.urlopen(url, timeout=300).read()
            if url.endswith(".zip"):
                z = zipfile.ZipFile(io.BytesIO(data))
                data = next(z.read(n) for n in z.namelist() if n.endswith(name))
            f.write_bytes(data)
            (FONTS / lic).write_bytes(urllib.request.urlopen(lic_url, timeout=60).read())
        if f.is_file():
            r.ok(f"font {name}")
        else:
            r.miss(f"font {name} (some explainer styles use it; others fall back)", "run: python scripts/vf.py setup --install",
                   required=False)


def make_tts(base: Path):
    py = tts_python(base)
    if not py.is_file():
        print(f"  ...      making the voice environment in {base}")
        subprocess.run([sys.executable, "-m", "venv", str(base)], check=True)
    pip = [str(py), "-m", "pip", "install", "--upgrade"]
    subprocess.run(pip + ["pip"], check=True)
    torch = ["torch", "torchaudio"]
    if not C.MAC:   # the CPU-only wheels are a fraction of the CUDA ones; macOS wheels are CPU/Metal already
        torch += ["--index-url", "https://download.pytorch.org/whl/cpu"]
    subprocess.run(pip + torch, check=True)
    subprocess.run(pip + ["qwen-tts"], check=True)


def check_tts(r: Report, install: bool, want: bool):
    env = os.environ.get("VF_TTS_PYTHON")
    py = Path(env) if env else tts_python()
    if install and want and not env:
        make_tts(tts_dir())
    if install and want and shutil.which("ffmpeg"):
        import voice as V
        V.fetch_house()      # the default voice's recording (under 1 MB)
    if py.is_file() and version([str(py), "-c", "import qwen_tts, torch; print(torch.__version__)"]):
        r.ok("voice environment", str(py) + ("" if env else "  (found without VF_TTS_PYTHON)"))
    else:
        r.miss("voice environment (Qwen3-TTS, runs on the CPU)", "run: python scripts/vf.py setup --install --tts   (about 2 GB, "
               "plus about 4 GB per voice model on first use)")


def study_dir() -> Path:
    return Path(os.environ.get("VF_HOME") or Path.home() / ".viralfactory") / "study"


STUDY_CHECK = "import cv2, numpy, sherpa_onnx; from rapidocr_onnxruntime import RapidOCR; print('ok')"


def make_study(base: Path):
    py = tts_python(base)
    if not py.is_file():
        print(f"  ...      making the study environment in {base}")
        subprocess.run([sys.executable, "-m", "venv", str(base)], check=True)
    pip = [str(py), "-m", "pip", "install", "--upgrade"]
    subprocess.run(pip + ["pip"], check=True)
    subprocess.run(pip + ["numpy", "onnxruntime", "opencv-python-headless", "sherpa-onnx", "rapidocr-onnxruntime"], check=True)
    # RapidOCR asks for the desktop OpenCV, which needs a display library on servers: keep only the headless one
    subprocess.run([str(py), "-m", "pip", "uninstall", "-y", "opencv-python"], check=False)
    subprocess.run(pip + ["--force-reinstall", "--no-deps", "opencv-python-headless"], check=True)


def check_study(r: Report, install: bool, want: bool) -> bool:
    env = os.environ.get("VF_STUDY_PYTHON")
    py = Path(env) if env else tts_python(study_dir())
    if install and want and not env:
        make_study(study_dir())
    if py.is_file() and version([str(py), "-I", "-c", STUDY_CHECK]):
        r.ok("study environment (hears when each word is said: words and figures come on screen as the voice names them)",
             str(py) + ("" if env else "  (found without VF_STUDY_PYTHON)"))
        return True
    r.miss("study environment (hears when each word is said). Films are still made without it, but names and\n"
           "           figures can show before the voice says them, and subtitles only roughly follow it",
           "run: python scripts/vf.py setup --install --study   (about 500 MB, plus 230 MB of speech models on first use)",
           required=False, mark="ADVISED ")
    return False


def install_agent(agent: str, copy: bool):
    base = AGENT_DIRS[agent]
    base.mkdir(parents=True, exist_ok=True)
    dest = base / "viralfactory"
    if dest.is_symlink() or dest.exists():
        if dest.resolve() == SKILL:
            print(f"  ok       skill already in {dest}")
            return
        sys.exit(f"error: {dest} exists; remove it first")
    if copy or C.WINDOWS:
        shutil.copytree(SKILL, dest, ignore=shutil.ignore_patterns("node_modules", "__pycache__", "*.ttf", ".git"))
        print(f"  ok       skill copied to {dest}  (run setup again from there)")
    else:
        dest.symlink_to(SKILL, target_is_directory=True)
        print(f"  ok       skill linked at {dest}")


def check_agents(r: Report):
    found = [n for n in ("codex", "claude") if shutil.which(n)]
    if found:
        r.ok("agent", ", ".join(found))
    else:
        r.miss("an agent: Codex CLI or Claude Code (writes the scripts, picks pictures, answers in the editor)",
               "npm install -g @openai/codex   or   npm install -g @anthropic-ai/claude-code", required=False)
    have = [n for n, d in AGENT_DIRS.items() if (d / "viralfactory").exists()]
    if have:
        r.ok("skill installed for", ", ".join(have))
    else:
        r.miss("the skill in an agent's folder", "python scripts/vf.py setup --install --agent codex   (or claude, agents)", required=False)
    if os.environ.get("PEXELS_API_KEY") or os.environ.get("PEXELS_API_KEY_FILE"):
        r.ok("Pexels key", "set")
    else:
        r.miss("Pexels key (free stock photos; Wikimedia Commons works without one)",
               "get a free key at pexels.com/api and set PEXELS_API_KEY_FILE to a file holding it", required=False)
    gpu = shutil.which("nvidia-smi")
    r.ok("recasting people", "NVIDIA GPU tools found" if gpu else
         "no local GPU tools; recasting needs a video model: a GPU machine or a paid API (see models/)")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--install", action="store_true", help="also install what can be installed without admin rights")
    p.add_argument("--tts", action="store_true", help="with --install: make the voice environment")
    p.add_argument("--study", action="store_true", help="with --install: make the study environment (words on screen as they are said; making skills from videos)")
    p.add_argument("--agent", choices=sorted(AGENT_DIRS), action="append", default=[], help="with --install: put the skill here")
    p.add_argument("--copy", action="store_true", help="copy the skill instead of linking it")
    a = p.parse_args()
    r = Report()
    print(f"ViralFactory setup on {OS} ({SKILL})\n")
    print("Needed for every video:")
    check_python(r)
    check_ffmpeg(r)
    print("\nExplainer videos (drawn in a browser, voiced on the CPU):")
    check_node(r, a.install)
    check_chrome(r)
    get_fonts(r, a.install)
    check_tts(r, a.install, a.tts)
    study = check_study(r, a.install, a.study)
    print("\nMaking skills from a reference video:")
    if study:
        r.ok("the study environment above", "reads the video's speech and on-screen text")
    else:
        r.miss("the study environment above (reads the video's speech and on-screen text)",
               "without it you get the cuts, the frames and the colours", required=False)
    print("\nReading faces in a scene (AI 看戏, optional):")
    sys.stdout.flush()
    subprocess.run([sys.executable, str(HERE / "watch.py"), "setup"])   # its own small environment
    print("\nAgent and extras:")
    if a.install:
        for ag in a.agent:
            install_agent(ag, a.copy)
    check_agents(r)
    print("\n" + ("Ready." if not r.missing else f"{r.missing} required item(s) missing; see the arrows above."))
    if not r.missing:
        print("Start the gallery:  python scripts/vf.py studio <a folder for your videos>")
    sys.exit(1 if r.missing else 0)


if __name__ == "__main__":
    main()
