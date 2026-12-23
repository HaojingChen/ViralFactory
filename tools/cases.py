#!/usr/bin/env python3
"""The finished videos on the project page: docs/cases.json, and their covers in docs/media/cases/.

    python3 tools/cases.py                     # needs yt-dlp and ffmpeg
    python3 tools/cases.py BV1xxxx BV1yyyy     # also add these, when the list of uploads can't be read

Reads the public uploads of the project's Bilibili account, one page at a time with a pause between them. Bilibili
refuses readers that ask too fast (412): the script then stops, keeps what the page already shows, and can be run later. When only the list of uploads
is refused, it still refreshes the videos already on the page and those named on the command line.
The numbers on the page are those of the day it was run.
"""
import json
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

SPACE = "https://space.bilibili.com/484004020/upload/video"
DOCS = Path(__file__).resolve().parent.parent / "docs"
OUT, COVERS = DOCS / "cases.json", DOCS / "media" / "cases"
PAUSE = 6


def ytdlp(*args):
    r = subprocess.run(["yt-dlp", "--no-warnings", *args], capture_output=True, text=True, timeout=90)
    if not r.stdout.strip() or r.stdout.strip() == "null":
        raise RuntimeError((r.stderr.strip().splitlines() or ["no answer"])[-1])
    return json.loads(r.stdout)


def cover(url, to, had):
    """Fetch the cover, unless the page already has this one; a changed cover has a new file name on Bilibili."""
    name = url.rsplit("/", 1)[-1]
    if to.exists() and name == had:
        return name
    raw = urllib.request.urlopen(urllib.request.Request(url.replace("http://", "https://"), headers={
        "User-Agent": "Mozilla/5.0", "Referer": "https://www.bilibili.com/"}), timeout=30).read()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "pipe:0", "-frames:v", "1", "-q:v", "4", "-vf",
                    "scale=640:360:force_original_aspect_ratio=increase,crop=640:360", str(to)], input=raw, check=True)
    return name


def main():
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"by": "", "videos": []}
    known = {v["id"]: v for v in old["videos"]}
    COVERS.mkdir(parents=True, exist_ok=True)
    named = [m for a in sys.argv[1:] for m in re.findall(r"BV[0-9A-Za-z]{10}", a)]
    listed = True
    try:
        ids = [e["id"] for e in ytdlp("--flat-playlist", "-J", SPACE)["entries"]]
    except (RuntimeError, subprocess.SubprocessError) as e:
        print(f"the list of uploads can't be read, new videos may be missing: {e}", file=sys.stderr)
        listed, ids = False, list(known)
    ids = list(dict.fromkeys(named + ids))
    by, rows, stopped = old["by"], [], False
    for i in ids:
        if not stopped:
            time.sleep(PAUSE)
            try:
                v = ytdlp("--skip-download", "--ignore-no-formats-error", "-J", f"https://www.bilibili.com/video/{i}")
                src = cover(v["thumbnail"], COVERS / f"{i}.jpg", known.get(i, {}).get("src"))
                by = v.get("uploader") or by
                known[i] = {"id": i, "url": f"https://www.bilibili.com/video/{i}", "title": v["title"],
                            "views": v.get("view_count"), "seconds": round(v["duration"]), "cover": f"media/cases/{i}.jpg", "src": src}
            except (RuntimeError, OSError, subprocess.SubprocessError) as e:
                print(f"stopped at {i}: {e}", file=sys.stderr)
                stopped = True
        if i in known:
            rows.append(known[i])
    rows.sort(key=lambda v: -(v["views"] or 0))          # the most played first
    OUT.write_text(json.dumps({"by": by, "videos": rows}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(rows)} of {len(ids)} videos")
    return 0 if listed and not stopped else 1


if __name__ == "__main__":
    sys.exit(main())
