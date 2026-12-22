#!/usr/bin/env python3
"""The week's hit videos for the project page: docs/trending.json.

    python3 tools/trending.py            # needs yt-dlp; writes docs/trending.json

Bilibili: its public ranking of all categories (播放 as Bilibili reports it), videos up to 7 days old.
YouTube:  it has no public chart of all videos any more, so this runs a fixed set of searches (several
          languages, "uploaded this week", most viewed first), puts the results together, and checks each
          leading video on its own page. A hit none of the searches turns up is missing from the list.
Both leave out livestreams, trailers and adverts, videos over 30 minutes and age-restricted ones: this is
a list of videos to make one like. Only titles, counts and links are kept; pictures stay on the platform.
A platform that cannot be read keeps the list it had, with that list's own dates.
"""
import datetime as dt
import json
import re
import subprocess
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "docs" / "trending.json"
TOP, DAYS, LONGEST = 10, 7, 30 * 60
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
SEARCHES = ["the", "a", "#shorts", "#fyp", "funny", "challenge", "how", "i", "my", "vs", "story", "animals", "cooking",
            "diy", "science", "experiment", "magic", "prank", "football", "ai", "搞笑", "挑战", "科普", "おもしろ",
            "हिन्दी", "en español", "한국", "em português"]
WEEK = ["CAMSBAgDEAE%3D", "CAMSAggD"]      # YouTube's own filters: this week, by views (videos; everything)
NOT_THESE = re.compile(r"trailer|teaser|\bcm\b|\bpv\b|\bpromo\b|official (music )?video|full (match|replay|episode)|\blive\b"
                       r"|预告|先导|概念片|宣传片|直播|(?<![a-z])(PV|CM)(?![a-z])|予告|티저|예고", re.I)


def day(t):
    return dt.datetime.fromtimestamp(t, dt.timezone.utc).date().isoformat()


def bilibili(now):
    q = urllib.request.Request("https://api.bilibili.com/x/web-interface/ranking/v2?rid=0&type=all",
                               headers={"User-Agent": UA, "Referer": "https://www.bilibili.com/"})
    d = json.load(urllib.request.urlopen(q, timeout=30))
    if d.get("code") != 0:
        raise RuntimeError(f"Bilibili answered {d.get('code')} {d.get('message')}")
    rows = []
    for v in d["data"]["list"]:
        if now - v["pubdate"] > DAYS * 86400 or v["duration"] > LONGEST or NOT_THESE.search(v["title"]):
            continue
        w, h = v["dimension"]["width"], v["dimension"]["height"]
        if v["dimension"].get("rotate"):
            w, h = h, w
        rows.append({"url": f"https://www.bilibili.com/video/{v['bvid']}", "title": v["title"], "by": v["owner"]["name"],
                     "views": v["stat"]["view"], "seconds": v["duration"], "date": day(v["pubdate"]), "tall": h > w,
                     "thumb": v["pic"].replace("http://", "https://") + "@480w_270h_1c.webp"})
    return rows


def ytdlp(*args, timeout=60):
    r = subprocess.run(["yt-dlp", "--no-warnings", *args], capture_output=True, text=True, timeout=timeout)
    return json.loads(r.stdout) if r.stdout.strip() else None


def youtube(now):
    def search(job):
        word, sp = job
        try:
            q = urllib.request.quote(word)
            d = ytdlp("--flat-playlist", "--playlist-end", "20", "-J",
                      f"https://www.youtube.com/results?search_query={q}&sp={sp}")
            return (d or {}).get("entries") or []
        except (subprocess.TimeoutExpired, ValueError):
            return []

    def look(i):
        try:
            return ytdlp("--skip-download", "--ignore-no-formats-error", "-J", f"https://www.youtube.com/watch?v={i}")
        except (subprocess.TimeoutExpired, ValueError):
            return None

    seen = {}
    with ThreadPoolExecutor(8) as ex:
        for got in ex.map(search, [(w, sp) for w in SEARCHES for sp in WEEK]):
            for e in got:
                if e and len(e.get("id") or "") == 11 and e.get("view_count") and not e.get("live_status") \
                        and 0 < (e.get("duration") or 0) <= LONGEST and not NOT_THESE.search(e.get("title") or ""):
                    seen[e["id"]] = e["view_count"]
        first = sorted(seen, key=lambda i: -seen[i])[:TOP * 2 + 4]
        pages = [p for p in ex.map(look, first) if p]
    print(f"YouTube: {len(seen)} candidates, {len(pages)} of the first {len(first)} checked", file=sys.stderr)
    rows = []
    for p in pages:
        when = p.get("timestamp") or dt.datetime.strptime(p["upload_date"], "%Y%m%d").replace(tzinfo=dt.timezone.utc).timestamp()
        if now - when > (DAYS + 1) * 86400 or p.get("age_limit") or p.get("was_live") or NOT_THESE.search(p["title"]):
            continue
        tall = (p.get("height") or 0) > (p.get("width") or 1)
        rows.append({"url": f"https://www.youtube.com/{'shorts/' if tall else 'watch?v='}{p['id']}", "title": p["title"],
                     "by": p.get("channel") or p.get("uploader") or "", "views": p["view_count"], "seconds": p["duration"],
                     "date": day(when), "tall": tall,
                     "thumb": f"https://i.ytimg.com/vi/{p['id']}/{'oardefault' if tall else 'mqdefault'}.jpg"})
    return rows


def main():
    now = time.time()
    doc = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    lists, bad = doc.get("lists", {}), 0
    for name, get in (("youtube", youtube), ("bilibili", bilibili)):
        try:
            rows = sorted(get(now), key=lambda r: -r["views"])[:TOP]
            if len(rows) < TOP:
                raise RuntimeError(f"only {len(rows)} videos found")
        except Exception as e:                      # keep last week's list rather than show half of one
            print(f"{name}: not updated ({e})", file=sys.stderr); bad += 1
            continue
        lists[name] = {"from": day(now - DAYS * 86400), "to": day(now), "videos": rows}
        print(f"{name}: {rows[0]['views']:,} to {rows[-1]['views']:,} views")
    OUT.write_text(json.dumps({"lists": lists}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
