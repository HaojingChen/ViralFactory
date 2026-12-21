#!/usr/bin/env python3
"""Search stock pictures and clips, download the candidates, and lay them out for a look.

  search_media.py images QUERY --out DIR [--n 8] [--orientation portrait|landscape|square]
                                       [--locale zh-CN] [--size large|medium|small]
                                       [--provider auto|pexels|wikimedia]
  search_media.py videos QUERY --out DIR [--n 6] [--orientation ...] [--max-s 30]
                                       [--provider auto|pexels|wikimedia]
  search_media.py music QUERY --out DIR [--n 6] [--min-s 40] [--max-s 600]
                                       music under a free licence (Wikimedia Commons)
  search_media.py providers            which providers are set up

Each candidate is downloaded to DIR as <provider>-<id>.jpg (a clip: .mp4 or .webm plus a
.jpg poster), and DIR/results.json lists them with size, credit and source page, newest
search last. DIR/sheet.jpg puts the candidates side by side with their numbers, so the
agent (and the user) can look before picking: a picture is used only after it has been
looked at (watermarks, text, the wrong subject, faces of real people).

Providers:
- Pexels (free; key in the environment variable PEXELS_API_KEY, or a file named by
  PEXELS_API_KEY_FILE; get one at https://www.pexels.com/api/). Stock photos and clips of
  everyday things. The Pexels license allows free use and changes without credit, but not
  selling unaltered copies, implying endorsement, or showing identifiable people in a bad
  light.
- Wikimedia Commons (free, no key; pictures, clips and music). Real things, places, animals,
  artworks, historical pictures, space images; nature and science footage, old newsreels (clips
  only under a free licence, at most 90 seconds unless --max-s says otherwise); recordings and
  pieces (Kevin MacLeod's library is there, CC BY). Every file has its own license (public domain, CC BY, CC BY-SA…): CC BY and CC BY-SA
  need the credit shown with the video (results.json's credit text: a picture's goes into the
  shot's `credit`, a piece's into `music.credit`). Music search keeps only free licences
  (public domain, CC0, CC BY, CC BY-SA; never NC or ND) and measures each piece: loudness and a
  rough tempo, with a waveform sheet.
`--provider auto` (the default) uses Pexels when its key is set, else Wikimedia Commons.
Queries in English find the most on both.

Python standard library plus ffmpeg (for the sheet and video posters).
"""
from __future__ import annotations

import argparse
import array
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

UA = "viralfactory-search/1.0"


class SearchError(Exception):
    pass


def pexels_key() -> str:
    key = os.environ.get("PEXELS_API_KEY", "").strip()
    if not key and os.environ.get("PEXELS_API_KEY_FILE"):
        f = Path(os.environ["PEXELS_API_KEY_FILE"]).expanduser()
        if f.is_file():
            key = f.read_text(encoding="utf-8").strip()
    if not key:
        raise SearchError("no Pexels key: set PEXELS_API_KEY (or PEXELS_API_KEY_FILE to a file holding it). "
                          "A free key comes from https://www.pexels.com/api/")
    return key


def get_json(url: str, headers: dict, tries: int = 5) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": UA, **headers})
    try:
        for k in range(tries):
            with urllib.request.urlopen(req, timeout=30) as r:
                data = json.loads(r.read().decode("utf-8"))
            # Wikimedia answers a busy search with HTTP 200 and an error body: wait and ask again
            # rather than read it as "no results"
            err = data.get("error") if isinstance(data, dict) else None
            if not (isinstance(err, dict) and "too-busy" in str(err.get("code", ""))):
                return data
            if k == tries - 1:
                raise SearchError("the provider's search is too busy; try again in a minute")
            time.sleep(3 * 2 ** k)
    except urllib.error.HTTPError as e:
        body = e.read()[:300].decode("utf-8", "replace")
        if e.code in (401, 403):
            raise SearchError(f"the provider refused the key (HTTP {e.code})")
        if e.code == 429:
            raise SearchError("rate limit reached (Pexels: 200 requests an hour); wait and try again")
        raise SearchError(f"HTTP {e.code}: {body}")
    except urllib.error.URLError as e:
        raise SearchError(f"could not reach the provider: {e.reason}")


def download(url: str, dest: Path, tries: int = 4) -> Path:
    """Fetch once into dest. A "too many requests" answer is waited out and retried (the
    provider's Retry-After, else 2, 4, 8 s), so a burst of downloads slows down instead of failing."""
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    tmp = dest.with_suffix(dest.suffix + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for k in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=120) as r, open(tmp, "wb") as f:
                shutil.copyfileobj(r, f)
            break
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503) or k == tries - 1:
                raise
            wait = e.headers.get("Retry-After", "")
            time.sleep(min(30, int(wait)) if wait.isdigit() else 2 ** (k + 1))
    os.replace(tmp, dest)
    return dest


# Wikimedia serves pre-made thumbnails at these widths; asking for one of them (not the original
# file, and not an odd width) is what its rules ask of automated clients (https://w.wiki/GHai).
WM_STEPS = (250, 330, 500, 960, 1280, 1920, 3840)   # 2560 is refused (HTTP 400)


def _wm_thumb(url: str, thumb: str | None, orig_w: int, want: int) -> str:
    if thumb and "/thumb/" in thumb:
        return thumb
    # the smallest listed width that is at least `want`; the original when none is below its own width
    step = next((s for s in WM_STEPS if s >= want and s < orig_w), None)
    m = re.match(r"(https://upload\.wikimedia\.org/wikipedia/commons)/([0-9a-f]/[0-9a-f]{2})/([^?]+)", url or "")
    if not step or not m:
        return url or thumb
    name = m.group(3)
    return f"{m.group(1)}/thumb/{m.group(2)}/{name}/{step}px-{name}"


# ---------------------------------------------------------------- Pexels

def pexels_images(query: str, n: int, orientation: str | None, locale: str | None, size: str) -> list[dict]:
    q = {"query": query, "per_page": max(1, min(80, n))}
    if orientation:
        q["orientation"] = orientation
    if locale:
        q["locale"] = locale
    data = get_json("https://api.pexels.com/v1/search?" + urllib.parse.urlencode(q), {"Authorization": pexels_key()})
    out = []
    for p in (data.get("photos") or [])[:n]:
        src = p.get("src") or {}
        out.append({"provider": "pexels", "kind": "image", "id": str(p["id"]), "width": p.get("width"),
                    "height": p.get("height"), "alt": p.get("alt") or "", "avg_color": p.get("avg_color"),
                    # large: the original scaled to fit 2560 px (large2x is 1880 wide at most, soft when a
                    # landscape photo fills a portrait frame)
                    "download": (src["original"] + "?auto=compress&cs=tinysrgb&w=2560&h=2560" if size == "large" and src.get("original")
                                 else src.get(size) or src.get("large2x") or src.get("large")),
                    "original": src.get("original"), "page": p.get("url"),
                    "credit": {"name": p.get("photographer"), "url": p.get("photographer_url"),
                               "text": f"Photo by {p.get('photographer')} on Pexels"},
                    "license": "Pexels License (https://www.pexels.com/license/)"})
    return out


def pexels_videos(query: str, n: int, orientation: str | None, locale: str | None, max_s: float | None) -> list[dict]:
    q = {"query": query, "per_page": max(1, min(80, n * 2))}
    if orientation:
        q["orientation"] = orientation
    if locale:
        q["locale"] = locale
    data = get_json("https://api.pexels.com/videos/search?" + urllib.parse.urlencode(q), {"Authorization": pexels_key()})
    out = []
    for v in data.get("videos") or []:
        if max_s and (v.get("duration") or 0) > max_s:
            continue
        files = [f for f in v.get("video_files") or [] if f.get("file_type") == "video/mp4" and f.get("width")]
        if not files:
            continue
        # the smallest file that is at least 1080 on its short side, else the largest
        files.sort(key=lambda f: min(f["width"], f["height"]))
        best = next((f for f in files if min(f["width"], f["height"]) >= 1080), files[-1])
        user = v.get("user") or {}
        out.append({"provider": "pexels", "kind": "video", "id": str(v["id"]), "width": best["width"],
                    "height": best["height"], "duration": v.get("duration"), "fps": best.get("fps"),
                    "download": best["link"], "poster": v.get("image"), "page": v.get("url"),
                    "credit": {"name": user.get("name"), "url": user.get("url"),
                               "text": f"Video by {user.get('name')} on Pexels"},
                    "license": "Pexels License (https://www.pexels.com/license/)"})
        if len(out) >= n:
            break
    return out


# ---------------------------------------------------------------- Wikimedia Commons

def _plain(html: str) -> str:
    import html as H
    import re
    text = H.unescape(re.sub(r"<[^>]+>", " ", html or ""))
    text = re.sub(r"\[\d+\]", "", text)          # footnote marks like "[1]"
    return re.sub(r"\s+", " ", text).strip()


def want_w(w: int, h: int, width: int) -> int:
    return width if h <= 0 else max(width, int(1700 * w / h))


def wikimedia_images(query: str, n: int, orientation: str | None, size: str) -> list[dict]:
    width = {"large": 1600, "medium": 1024, "small": 640}[size]
    q = {"action": "query", "format": "json", "generator": "search", "gsrnamespace": 6,
         "gsrsearch": f"{query} filetype:bitmap", "gsrlimit": max(1, min(50, n * 3)),
         "prop": "imageinfo", "iiprop": "url|size|extmetadata|mime", "iiurlwidth": width}
    data = get_json("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(q), {})
    pages = sorted((data.get("query") or {}).get("pages", {}).values(), key=lambda p: p.get("index", 0))
    out = []
    for p in pages:
        ii = (p.get("imageinfo") or [{}])[0]
        w, h = ii.get("width") or 0, ii.get("height") or 0
        if ii.get("mime") not in ("image/jpeg", "image/png", "image/webp") or min(w, h) < 600:
            continue
        if orientation == "portrait" and w > h * 1.05 or orientation == "landscape" and h > w * 1.05 \
                or orientation == "square" and not 0.8 < w / max(h, 1) < 1.25:
            continue
        md = ii.get("extmetadata") or {}
        lic = _plain((md.get("LicenseShortName") or {}).get("value", "")) or "see source page"
        artist = re.sub(r"^(.+?) \1$", r"\1", _plain((md.get("Artist") or {}).get("value", "")))[:80] or "unknown author"
        title = p["title"].removeprefix("File:")
        out.append({"provider": "wikimedia", "kind": "image", "id": str(p["pageid"]), "width": w, "height": h,
                    "alt": _plain((md.get("ImageDescription") or {}).get("value", ""))[:160] or title,
                    # a wide picture (a handscroll) is shown cropped to the frame's height: ask for a
                    # thumbnail tall enough for that (about 1700 px, a portrait frame's height), not just the usual width
                    "download": _wm_thumb(ii.get("url"), ii.get("thumburl") if want_w(w, h, width) <= width else None, w, want_w(w, h, width)),
                    "original": ii.get("url"),
                    "page": ii.get("descriptionurl"),
                    "credit": {"name": artist, "url": ii.get("descriptionurl"),
                               "text": f"{artist} / Wikimedia Commons / {lic}"},
                    "license": lic})
        if len(out) >= n:
            break
    return out


VIDEO_MIME = {"video/webm", "video/ogg", "application/ogg", "video/mp4"}


def wikimedia_videos(query: str, n: int, orientation: str | None, max_s: float | None) -> list[dict]:
    """Moving clips under a free licence. The download is the original when it is small (often the only file
    at full size), else Commons' own 1080p or 720p transcode; the poster is Commons' still of the clip."""
    q = {"action": "query", "format": "json", "generator": "search", "gsrnamespace": 6,
         "gsrsearch": f"{query} filetype:video", "gsrlimit": max(1, min(50, n * 4)),
         "prop": "imageinfo|videoinfo", "iiprop": "url|size|extmetadata|mime|mediatype", "iiurlwidth": 640,
         "viprop": "derivatives"}
    data = get_json("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(q), {})
    pages = sorted((data.get("query") or {}).get("pages", {}).values(), key=lambda p: p.get("index", 0))
    out = []
    for p in pages:
        ii = (p.get("imageinfo") or [{}])[0]
        w, h, dur = ii.get("width") or 0, ii.get("height") or 0, float(ii.get("duration") or 0)
        if ii.get("mediatype") != "VIDEO" or min(w, h) < 480 or dur < 2 or dur > (max_s or 90):
            continue
        if orientation == "portrait" and w > h * 1.05 or orientation == "landscape" and h > w * 1.05:
            continue
        md = ii.get("extmetadata") or {}
        lic = _plain((md.get("LicenseShortName") or {}).get("value", ""))
        if not free_audio(lic):
            continue
        der = {d.get("transcodekey"): d.get("src") for d in (p.get("videoinfo") or [{}])[0].get("derivatives") or []}
        urls = ([ii["url"]] if ii.get("url") and ii.get("mime") in VIDEO_MIME and (ii.get("size") or 0) <= 80e6 else [])
        urls += [der[k] for k in ("1080p.vp9.webm", "720p.vp9.webm", "1080p.webm", "720p.webm") if der.get(k)]
        if not urls or not ii.get("thumburl"):
            continue
        artist = re.sub(r"^(.+?) \1$", r"\1", _plain((md.get("Artist") or {}).get("value", "")))
        artist = re.split(r"\s\d{3,}\s", artist)[0].strip(" ,")[:80] or "unknown author"
        title = p["title"].removeprefix("File:")
        out.append({"provider": "wikimedia", "kind": "video", "id": str(p["pageid"]), "width": w, "height": h,
                    "duration": round(dur, 1), "alt": _plain((md.get("ImageDescription") or {}).get("value", ""))[:160] or title,
                    "download": urls[0], "fallbacks": urls[1:], "poster": ii["thumburl"], "original": ii.get("url"),
                    "page": ii.get("descriptionurl"),
                    "credit": {"name": artist, "url": ii.get("descriptionurl"),
                               "text": f"{artist} / Wikimedia Commons / {lic}"},
                    "license": lic})
        if len(out) >= n:
            break
    return out


AUDIO_MIME = {"audio/ogg", "application/ogg", "audio/mpeg", "audio/flac", "audio/x-flac", "audio/wav",
              "audio/x-wav", "audio/webm", "audio/opus"}


def free_audio(lic: str) -> bool:
    """A licence that lets a piece go under a video anyone may post: public domain, CC0, CC BY, CC BY-SA."""
    low = lic.lower()
    if re.search(r"\bnc\b|\bnd\b|noncommercial|non-commercial|noderiv|gfdl", low):
        return False
    return low.startswith(("public domain", "pd", "cc0", "cc-zero", "cc by", "cc-by", "attribution"))


def wikimedia_audio(query: str, n: int, min_s: float = 40.0, max_s: float = 600.0) -> list[dict]:
    q = {"action": "query", "format": "json", "generator": "search", "gsrnamespace": 6,
         "gsrsearch": f"{query} filetype:audio", "gsrlimit": max(1, min(50, n * 5)),
         "prop": "imageinfo|videoinfo", "iiprop": "url|size|extmetadata|mime|mediatype", "viprop": "derivatives"}
    data = get_json("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(q), {})
    pages = sorted((data.get("query") or {}).get("pages", {}).values(), key=lambda p: p.get("index", 0))
    out = []
    for p in pages:
        ii = (p.get("imageinfo") or [{}])[0]
        dur = float(ii.get("duration") or 0)
        if ii.get("mediatype") != "AUDIO" or ii.get("mime") not in AUDIO_MIME or not min_s <= dur <= max_s:
            continue
        md = ii.get("extmetadata") or {}
        lic = _plain((md.get("LicenseShortName") or {}).get("value", ""))
        if not free_audio(lic):
            continue
        artist = re.sub(r"^(.+?) \1$", r"\1", _plain((md.get("Artist") or {}).get("value", "")))
        artist = re.split(r"\s\d{3,}\s", artist)[0].strip(" ,")[:80] or "unknown author"  # a name, not a postal address
        title = p["title"].removeprefix("File:")
        name = title.rsplit(".", 1)[0]
        # Commons' own transcodes (made in advance, like thumbnails) rather than the original file: what
        # its rules ask of automated clients, and an original is often refused with "too many requests"
        der = {d.get("transcodekey"): d.get("src") for d in (p.get("videoinfo") or [{}])[0].get("derivatives") or []}
        url = der.get("mp3") or der.get("ogg") or ii.get("url") or ""
        ext = Path(urllib.parse.urlparse(url).path).suffix.lower() or ".ogg"
        out.append({"provider": "wikimedia", "kind": "audio", "id": str(p["pageid"]), "duration": round(dur, 1),
                    "ext": ext, "title": name,
                    "alt": _plain((md.get("ImageDescription") or {}).get("value", ""))[:200] or name,
                    "download": url, "original": ii.get("url"), "page": ii.get("descriptionurl"),
                    "credit": {"name": artist, "url": ii.get("descriptionurl"),
                               "text": f"{name} — {artist} / Wikimedia Commons / {lic}"},
                    "license": lic})
        if len(out) >= n:
            break
    return out


def audio_measure(f: Path, duration: float) -> dict:
    """Loudness (integrated LUFS) and a rough tempo with how busy the piece is (onsets a second),
    from a minute in its middle. ffmpeg and the standard library only; a hint for picking."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(f), "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True)
    lufs = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    start = max(0.0, min(duration * 0.25, duration - 60))
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{start:.2f}", "-t", "60", "-i", str(f), "-ac", "1",
                          "-ar", "8000", "-f", "s16le", "-"], capture_output=True).stdout
    a = array.array("h")
    a.frombytes(raw[: len(raw) // 2 * 2])
    hop = 80  # 10 ms
    env = [math.log10(sum(x * x for x in a[i:i + hop]) / hop + 1.0) for i in range(0, len(a) - hop, hop)]
    out = {"lufs": float(lufs[-1]) if lufs else None, "bpm": None, "onsets": None}
    if len(env) < 600:
        return out
    on = [max(0.0, env[i] - env[i - 1]) for i in range(1, len(env))]
    mean = sum(on) / len(on)
    sd = math.sqrt(sum((x - mean) ** 2 for x in on) / len(on)) or 1.0
    peaks = [i for i in range(1, len(on) - 1) if on[i] > mean + 1.5 * sd and on[i] >= on[i - 1] and on[i] >= on[i + 1]]
    kept = []
    for i in peaks:
        if not kept or i - kept[-1] >= 10:
            kept.append(i)
    c = [x - mean for x in on]
    best, best_lag = None, None
    for lag in range(33, 134):  # 180 down to 45 beats a minute
        v = sum(c[i] * c[i + lag] for i in range(len(c) - lag)) / (len(c) - lag)
        v *= 1.0 - 0.12 * abs(math.log2(6000 / lag / 90))  # lean towards a walking tempo
        if best is None or v > best:
            best, best_lag = v, lag
    out["bpm"] = round(6000 / best_lag) if best and best > 0 else None
    out["onsets"] = round(len(kept) / (len(on) / 100), 2)
    return out


def audio_sheet(items: list[dict], out: Path) -> Path | None:
    """One waveform strip per piece with its number, length, loudness and tempo, for looking before
    listening: steady or swelling, sparse or busy."""
    got = [it for it in items if it.get("file")]
    if not got or not shutil.which("ffmpeg"):
        return None
    args, chains = [], []
    for k, it in enumerate(got):
        args += ["-i", it["file"]]
        m = it.get("measure") or {}
        label = (f"{it['n']}   {int(it['duration'] // 60)}\\:{int(it['duration'] % 60):02d}"
                 + (f"   {m['lufs']:g} LUFS" if m.get("lufs") is not None else "")
                 + (f"   ~{m['bpm']} bpm" if m.get("bpm") else "")
                 + (f"   {m['onsets']:g} onsets/s" if m.get("onsets") is not None else ""))
        chains.append(f"[{k}:a]aformat=channel_layouts=mono,showwavespic=s=1200x84:colors=0xd9d4c7:scale=sqrt[w{k}];"
                      f"color=c=0x1d1f24:s=1200x124:d=1[b{k}];[b{k}][w{k}]overlay=0:36,"
                      f"drawtext=text='{label}':x=12:y=8:fontsize=22:fontcolor=white[s{k}]")
    graph = ";".join(chains) + ";" + ("".join(f"[s{k}]" for k in range(len(got))) + f"vstack=inputs={len(got)}"
                                      if len(got) > 1 else "[s0]null")
    dest = out / "sheet.jpg"
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", *args, "-filter_complex", graph, "-frames:v", "1", "-q:v", "3", str(dest)],
                       capture_output=True, text=True)
    return dest if r.returncode == 0 else None


def provider_for(kind: str, want: str) -> str:
    if want != "auto":
        return want
    try:
        pexels_key()
        return "pexels"
    except SearchError:
        return "wikimedia"


# ---------------------------------------------------------------- output

def sheet(items: list[dict], out: Path) -> Path | None:
    """Numbered thumbnails side by side (ffmpeg), for looking before picking."""
    pics = [it["thumb"] for it in items if it.get("thumb")]
    if not pics or not shutil.which("ffmpeg"):
        return None
    cols = min(4, len(pics))
    rows = (len(pics) + cols - 1) // cols
    args, chains = [], []
    for k, p in enumerate(pics):
        args += ["-i", p]
        chains.append(f"[{k}:v]scale=360:360:force_original_aspect_ratio=decrease,pad=360:360:(ow-iw)/2:(oh-ih)/2:color=0x202020,"
                      f"drawbox=x=0:y=0:w=46:h=34:color=black@0.7:t=fill,"
                      f"drawtext=text='{k + 1}':x=12:y=6:fontsize=24:fontcolor=white[t{k}]")
    for k in range(len(pics), rows * cols):
        chains.append(f"color=c=0x202020:s=360x360:d=1[t{k}]")
    layout = "|".join(f"{(k % cols) * 360}_{(k // cols) * 360}" for k in range(rows * cols))
    graph = ";".join(chains) + ";" + "".join(f"[t{k}]" for k in range(rows * cols)) + \
        f"xstack=inputs={rows * cols}:layout={layout}:fill=0x202020"
    dest = out / "sheet.jpg"
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", *args, "-filter_complex", graph, "-frames:v", "1", "-q:v", "3", str(dest)],
                       capture_output=True, text=True)
    return dest if r.returncode == 0 else None


def run(kind: str, query: str, out: Path, n: int, orientation: str | None, locale: str | None,
        size: str = "large", max_s: float | None = None, provider: str = "auto", min_s: float | None = None) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    if kind == "music":
        return run_music(query, out, n, min_s or 40.0, max_s or 600.0)
    prov = provider_for(kind, provider)
    if prov == "wikimedia":
        items = (wikimedia_images(query, n, orientation, size) if kind == "images"
                 else wikimedia_videos(query, n, orientation, max_s))
    else:
        items = (pexels_images(query, n, orientation, locale, size) if kind == "images"
                 else pexels_videos(query, n, orientation, locale, max_s))
    for k, it in enumerate(items, 1):
        it["n"] = k
        base = f"{it['provider']}-{it['id']}"
        if prov == "wikimedia" and k > 1:
            time.sleep(0.5)
        try:
            if it["kind"] == "image":
                it["file"] = str(download(it["download"], out / f"{base}.jpg"))
                it["thumb"] = it["file"]
            else:
                for url in [it["download"]] + it.get("fallbacks", []):
                    ext = Path(urllib.parse.urlparse(url).path).suffix.lower() or ".mp4"
                    try:
                        it["file"] = str(download(url, out / f"{base}{ext}"))
                        break
                    except (urllib.error.URLError, OSError):
                        if url == ([it["download"]] + it.get("fallbacks", []))[-1]:
                            raise
                        time.sleep(1)
                if it.get("poster"):
                    it["thumb"] = str(download(it["poster"], out / f"{base}.jpg"))
        except (urllib.error.URLError, OSError) as e:
            it["error"] = str(e)
    res_f = out / "results.json"
    hist = json.loads(res_f.read_text(encoding="utf-8")) if res_f.exists() else {"searches": []}
    entry = {"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "kind": kind, "query": query, "provider": prov,
             "orientation": orientation, "locale": locale, "items": items}
    sh = sheet(items, out)
    if sh:
        entry["sheet"] = str(sh)
    hist["searches"].append(entry)
    res_f.write_text(json.dumps(hist, ensure_ascii=False, indent=1), encoding="utf-8")
    return entry


def run_music(query: str, out: Path, n: int, min_s: float, max_s: float) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    items = wikimedia_audio(query, n, min_s, max_s)
    for k, it in enumerate(items, 1):
        it["n"] = k
        if k > 1:
            time.sleep(1)
        try:
            it["file"] = str(download(it["download"], out / f"{it['provider']}-{it['id']}{it['ext']}"))
            it["measure"] = audio_measure(Path(it["file"]), it["duration"])
        except (urllib.error.URLError, OSError) as e:
            it["error"] = str(e)
    res_f = out / "results.json"
    hist = json.loads(res_f.read_text(encoding="utf-8")) if res_f.exists() else {"searches": []}
    entry = {"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "kind": "music", "query": query, "provider": "wikimedia", "items": items}
    sh = audio_sheet(items, out)
    if sh:
        entry["sheet"] = str(sh)
    hist["searches"].append(entry)
    res_f.write_text(json.dumps(hist, ensure_ascii=False, indent=1), encoding="utf-8")
    return entry


def describe_piece(it: dict) -> str:
    m = it.get("measure") or {}
    bits = [f"{int(it['duration'] // 60)}:{int(it['duration'] % 60):02d}"]
    if m.get("lufs") is not None:
        bits.append(f"{m['lufs']:g} LUFS")
    if m.get("bpm"):
        bits.append(f"~{m['bpm']} bpm")
    if m.get("onsets") is not None:
        bits.append(f"{m['onsets']:g} onsets/s")
    return "  ".join(bits)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    for kind in ("images", "videos"):
        a = sub.add_parser(kind)
        a.add_argument("query")
        a.add_argument("--out", required=True)
        a.add_argument("--n", type=int, default=8 if kind == "images" else 6)
        a.add_argument("--orientation", choices=["portrait", "landscape", "square"])
        a.add_argument("--locale", help="the query's language, e.g. zh-CN, en-US")
        a.add_argument("--provider", default="auto", choices=["auto", "pexels", "wikimedia"])
        if kind == "images":
            a.add_argument("--size", default="large", choices=["large", "medium", "small"])
        else:
            a.add_argument("--max-s", type=float, help="skip clips longer than this")
    a = sub.add_parser("music")
    a.add_argument("query")
    a.add_argument("--out", required=True)
    a.add_argument("--n", type=int, default=6)
    a.add_argument("--min-s", type=float, default=40.0, help="skip pieces shorter than this")
    a.add_argument("--max-s", type=float, default=600.0, help="skip pieces longer than this")
    sub.add_parser("providers")
    args = p.parse_args()
    try:
        if args.cmd == "providers":
            try:
                pexels_key()
                print("pexels  ready (images, videos)")
            except SearchError as e:
                print(f"pexels  not set up: {e}")
            print("wikimedia  ready (images, clips, music; no key; each file has its own license)")
            return
        if args.cmd == "music":
            e = run_music(args.query, Path(args.out), args.n, args.min_s, args.max_s)
            for it in e["items"]:
                print(f"{it['n']:2}  {it.get('file', '(failed: ' + it.get('error', '') + ')')}  {describe_piece(it)}  "
                      f"{it['credit']['text']}" + (f"  — {it['alt'][:90]}" if it.get("alt") and it["alt"] != it["title"] else ""))
            print(f"{len(e['items'])} pieces for {args.query!r}" + (f"; look at {e['sheet']}" if e.get("sheet") else ""))
            return
        e = run(args.cmd, args.query, Path(args.out), args.n, args.orientation, args.locale,
                getattr(args, "size", "large"), getattr(args, "max_s", None), args.provider)
        for it in e["items"]:
            dim = f"{it.get('width')}x{it.get('height')}" + (f" {it.get('duration')}s" if it["kind"] == "video" else "")
            print(f"{it['n']:2}  {it.get('file', '(failed: ' + it.get('error', '') + ')')}  {dim}  {it['credit']['text']}"
                  + (f"  — {it['alt']}" if it.get("alt") else ""))
        print(f"{len(e['items'])} {args.cmd} for {args.query!r}" + (f"; look at {e['sheet']}" if e.get("sheet") else ""))
    except SearchError as e:
        sys.exit(f"error: {e}")


if __name__ == "__main__":
    main()
