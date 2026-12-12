"""Small ffmpeg/ffprobe helpers shared by the ViralFactory scripts (stdlib only)."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from fractions import Fraction
from pathlib import Path


_checked: dict[str, str] = {}


def need(tool: str) -> str:
    """Path of ffmpeg/ffprobe, refusing versions older than 6 (older builds lack
    options these scripts use and can silently write a truncated audio track)."""
    if tool in _checked:
        return _checked[tool]
    path = shutil.which(tool)
    if not path:
        sys.exit(f"error: {tool} not found on PATH (install ffmpeg >= 6)")
    out = subprocess.run([path, "-version"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True).stdout
    m = re.search(r"version\s+n?(\d+)\.", out)
    if m and int(m.group(1)) < 6:
        sys.exit(f"error: {path} is {tool} {m.group(1)}; these scripts need 6 or newer. "
                 "Put a newer ffmpeg first on PATH.")
    _checked[tool] = path
    return path


def run(cmd: list[str], capture: bool = False) -> str:
    proc = subprocess.run(cmd, stdout=subprocess.PIPE if capture else None,
                          stderr=subprocess.PIPE, text=True)
    if proc.returncode != 0:
        sys.exit(f"error: command failed ({proc.returncode}): {' '.join(cmd[:6])} ...\n{proc.stderr[-2000:]}")
    return proc.stdout if capture else proc.stderr


def ffmpeg(*args: str) -> str:
    return run([need("ffmpeg"), "-nostdin", "-hide_banner", "-y", *args])


def probe(path: str | Path, count_frames: bool = False) -> dict:
    """Return fps (Fraction), frames, width, height, duration, has_audio."""
    args = [need("ffprobe"), "-v", "error", "-print_format", "json", "-show_streams", "-show_format"]
    if count_frames:
        args += ["-count_frames"]
    out = json.loads(run(args + [str(path)], capture=True))
    video = next((s for s in out["streams"] if s["codec_type"] == "video"), None)
    if video is None:
        sys.exit(f"error: no video stream in {path}")
    nominal = Fraction(video["r_frame_rate"])
    avg = Fraction(video.get("avg_frame_rate") or "0/1")
    # Prefer the nominal rate unless the stream is clearly variable-frame-rate.
    fps = nominal if avg == 0 or abs(avg - nominal) / nominal < 0.01 else avg
    duration = float(video.get("duration") or out["format"].get("duration") or 0)
    audio = next((s for s in out["streams"] if s["codec_type"] == "audio"), None)
    audio_duration = float(audio.get("duration") or 0) if audio else 0.0
    frames = video.get("nb_read_frames") if count_frames else video.get("nb_frames")
    frames = int(frames) if frames not in (None, "N/A") else round(duration * fps)
    return {
        "fps": fps,
        "frames": frames,
        "width": int(video["width"]),
        "height": int(video["height"]),
        "duration": duration,
        "has_audio": audio is not None,
        "audio_duration": audio_duration,
        "cfr": avg == 0 or abs(avg - nominal) / nominal < 0.01,
        "start_time": float(video.get("start_time") or 0),
    }


def fps_str(fps: Fraction) -> str:
    return f"{fps.numerator}/{fps.denominator}" if fps.denominator != 1 else str(fps.numerator)


def short_side_scale(short_side: int | None) -> str:
    """Scale filter so the short side equals `short_side` (never upscales)."""
    if not short_side:
        return "null"
    s = short_side
    return (f"scale='if(gt(iw,ih),-2,min({s},iw))':'if(gt(iw,ih),min({s},ih),-2)':flags=lanczos")


# x264 starts ~1.5 threads per core; on a loaded shared machine they spend their time in the kernel
# (measured: 3 s of 1080x1920 took 163 s with the default, 1.6 s with 4). VF_FFMPEG_THREADS overrides.
THREADS = ["-threads", os.environ.get("VF_FFMPEG_THREADS", "4")]
H264 = ["-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p", *THREADS, "-movflags", "+faststart"]
