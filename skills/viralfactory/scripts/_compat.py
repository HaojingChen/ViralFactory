"""What differs between Linux, macOS and Windows, in one place (Python standard library only).

  lock(f) / unlock(f)       an exclusive lock on an open file (fcntl, or msvcrt on Windows)
  group_kwargs()            Popen arguments that start a child in its own process group
  kill_group(proc, hard)    stop that child and everything it started
  font_file(family, bold)   a CJK font file for ffmpeg's drawtext (on Linux the exact face fontconfig picks,
                            so a collection's Japanese first face is not used for Chinese), or None to use the family name
  chrome_candidates()       where Chrome, Chromium or Edge usually is on this system
"""
from __future__ import annotations

import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

WINDOWS = os.name == "nt"
MAC = sys.platform == "darwin"


def lock(f) -> None:
    if WINDOWS:
        import msvcrt
        f.seek(0)
        while True:
            try:
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                return
            except OSError:
                time.sleep(0.05)
    import fcntl
    fcntl.flock(f, fcntl.LOCK_EX)


def unlock(f) -> None:
    if WINDOWS:
        import msvcrt
        f.seek(0)
        try:
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
        except OSError:
            pass
        return
    import fcntl
    fcntl.flock(f, fcntl.LOCK_UN)


def group_kwargs() -> dict:
    return {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if WINDOWS else {"start_new_session": True}


def kill_group(proc: subprocess.Popen, hard: bool = False) -> None:
    """Stop a child started with group_kwargs(), and its children. Quiet if it is already gone."""
    if proc.poll() is not None:
        return
    if WINDOWS:
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
        return
    try:
        os.killpg(proc.pid, signal.SIGKILL if hard else signal.SIGTERM)
    except ProcessLookupError:
        pass


def font_file(family: str = "", bold: bool = False) -> str | None:
    """A font file for drawtext. $VF_FONT_FILE wins; on Linux None (fontconfig finds the family)."""
    if os.environ.get("VF_FONT_FILE"):
        return os.environ["VF_FONT_FILE"]
    if not (WINDOWS or MAC):
        return linux_face(family or "Noto Sans CJK SC", bold)
    if WINDOWS:
        fonts = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
        names = (["msyhbd.ttc"] if bold else []) + ["msyh.ttc", "msyh.ttf", "simhei.ttf", "simsun.ttc"]
        cands = [fonts / n for n in names]
        local = os.environ.get("LOCALAPPDATA")
        if local:
            cands += [Path(local) / "Microsoft" / "Windows" / "Fonts" / n for n in names]
    else:
        cands = [Path(p) for p in ("/System/Library/Fonts/PingFang.ttc", "/System/Library/Fonts/STHeiti Medium.ttc",
                                   "/System/Library/Fonts/Hiragino Sans GB.ttc", "/Library/Fonts/Arial Unicode.ttf",
                                   "/System/Library/Fonts/Supplemental/Arial Unicode.ttf")]
    hit = next((p for p in cands if p.is_file()), None)
    return str(hit) if hit else None


def linux_face(family: str, bold: bool = False) -> str | None:
    """The font file fontconfig picks for `family`, as a file drawtext reads the right face of.

    drawtext cannot choose a face inside a font collection (.ttc): it always draws face 0. In Noto Sans CJK's
    collection face 0 is Japanese, so a Chinese 门 came out in its Japanese shape. When the match is not face 0,
    use a single-face file of the same family if there is one, or else copy that face once into
    ~/.cache/viralfactory/fonts (needs fontTools). None when neither works (drawtext then uses the family name)."""
    if not shutil.which("fc-match"):
        return None
    pat = family + (":weight=bold" if bold else "")
    got = subprocess.run(["fc-match", "-f", "%{file}\t%{index}", pat], capture_output=True, text=True).stdout.strip()
    path, _, idx = got.partition("\t")
    if not path:
        return None
    idx = int(idx or 0) if (idx or "0").isdigit() else 0
    if idx == 0:
        return path
    style = "Bold" if bold else "Regular"
    lst = subprocess.run(["fc-list", f"{family}:style={style}", "-f", "%{file}\t%{index}\n"], capture_output=True, text=True).stdout
    for row in lst.splitlines():
        f, _, i = row.partition("\t")
        if f and (i or "0") == "0":
            return f
    out = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "viralfactory" / "fonts" / f"{Path(path).stem}-{idx}.otf"
    if out.is_file():
        return str(out)
    try:
        from fontTools.ttLib import TTCollection
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_suffix(f".{os.getpid()}.tmp")
        TTCollection(path).fonts[idx].save(str(tmp))
        os.replace(tmp, out)
        return str(out)
    except Exception:
        return None


def drawtext_path(p: str) -> str:
    """A path inside drawtext's quotes: forward slashes, ':' escaped (C:/… → C\\:/…)."""
    return p.replace("\\", "/").replace("'", "").replace(":", "\\:")


def chrome_candidates() -> list[str]:
    home = Path.home()
    out = [os.environ.get("VF_CHROME", "")]
    if WINDOWS:
        for base in (os.environ.get("PROGRAMFILES", r"C:\Program Files"), os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)"),
                     os.environ.get("LOCALAPPDATA", "")):
            if base:
                out += [str(Path(base) / "Google" / "Chrome" / "Application" / "chrome.exe"),
                        str(Path(base) / "Microsoft" / "Edge" / "Application" / "msedge.exe")]
    elif MAC:
        out += ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                "/Applications/Chromium.app/Contents/MacOS/Chromium",
                "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"]
    else:
        out += ["/usr/bin/google-chrome", "/usr/bin/google-chrome-stable", "/usr/bin/chromium", "/usr/bin/chromium-browser",
                "/snap/bin/chromium", "/usr/bin/microsoft-edge"]
    for cache in (home / ".cache" / "ms-playwright", home / "Library" / "Caches" / "ms-playwright",
                  Path(os.environ.get("LOCALAPPDATA", "")) / "ms-playwright", home / ".cache" / "puppeteer" / "chrome"):
        if cache.is_dir():
            for exe in ("chrome", "chrome.exe", "Chromium", "Google Chrome for Testing"):
                out += sorted((str(p) for p in cache.rglob(exe) if p.is_file()), reverse=True)
    return [c for c in out if c]


def any_font_file(bold: bool = True) -> str:
    """drawtext's font option for a CJK font on any system: "fontfile='…':" ready to put right after
    "drawtext=", or "" when none was found (drawtext then uses its default). Linux asks fontconfig."""
    hit = font_file("", bold)
    if not hit and shutil.which("fc-match"):
        hit = subprocess.run(["fc-match", "-f", "%{file}", "Noto Sans CJK SC" + (":bold" if bold else "")],
                             capture_output=True, text=True).stdout.strip() or None
    return f"fontfile='{drawtext_path(hit)}':" if hit else ""
