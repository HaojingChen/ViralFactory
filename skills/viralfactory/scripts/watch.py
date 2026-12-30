#!/usr/bin/env python3
"""AI 看戏 (state-watch): a scene with faces, and a live panel under it that reads what the character feels.

The film picture sits on top with a ring on the face being read; the panel below shows how strong the feeling is,
the shares of up to ten states, and a chart of those shares drawn as the scene plays. The program finds and follows
the faces and draws; the agent looks at the frames and writes the reading (watch.json). The shares are the agent's
reading of the acting, not a measurement, and the film says so in its fine print. One number is measured:
"表情变化", how far brows, lids and lips have moved from where they were when the shot began.

  watch.py setup [--install]        the Python environment ($VF_HOME/watch) and the two face models (4 MB)
  watch.py new DIR CLIP [CLIP@FROM-TO …] [--ratio 9:16|16:9]
                                    DIR/watch.json with the clips, in film order; then cut and track run
  watch.py cut DIR                  the clips of watch.json joined frame-accurately: DIR/media/clip.mp4
  watch.py track DIR                cuts, faces and landmarks of clip.mp4: DIR/track/ (track.json, track.npz) and the
                                    sheets to read from: shots.jpg (every shot, faces with their ids), face-<id>.jpg
                                    (one face every half second, with the measured brow, eye and mouth values)
  watch.py check DIR                what is wrong with watch.json, in words
  watch.py still DIR T [T …]        DIR/review/still-<t>.jpg, frames of the finished page
  watch.py sheet DIR --from A --to B [--every 1]
                                    frames of final.mp4 in a row (every Nth), to check how the ring follows
  watch.py make DIR [--from A --to B]
                                    check, draw, original sound at -14 LUFS: DIR/final.mp4, DIR/preview.jpg,
                                    DIR/review/qa.json

watch.json is documented in skills/state-watch/SKILL.md. Runs on the CPU; nothing leaves the machine.
Models, fetched on first use: YuNet face detector (MIT, OpenCV Zoo) and MediaPipe Face Landmarker (Apache-2.0).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import _compat as C  # noqa: E402
from _media import THREADS, need, probe, run  # noqa: E402

HOME = Path(os.environ.get("VF_HOME") or Path.home() / ".viralfactory")
ENV = HOME / "watch"
MODELS = {
    "yunet": ("face_detection_yunet_2023mar.onnx",
              "https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx",
              "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4", "MIT"),
    "mesh": ("face_landmarker.task",
             "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task",
             "64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff", "Apache-2.0"),
}
PACKAGES = ["mediapipe", "pillow", "numpy"]
PROBE = "import cv2, mediapipe, numpy, PIL; print('ok')"


# ------------------------------------------------------------------ environment

def env_python() -> Path:
    e = os.environ.get("VF_WATCH_PYTHON")
    return Path(e) if e else ENV / ("Scripts/python.exe" if C.WINDOWS else "bin/python")


def works(py) -> bool:
    try:
        return subprocess.run([str(py), "-c", PROBE], capture_output=True, text=True, timeout=120).stdout.strip() == "ok"
    except (OSError, subprocess.TimeoutExpired):
        return False


def need_env() -> None:
    """Go on in the watch environment when this Python lacks the packages."""
    try:
        import cv2, mediapipe, numpy, PIL  # noqa: F401,E401
        return
    except ImportError:
        pass
    py = env_python()
    if os.environ.get("VF_WATCH_CHILD") or not py.is_file():
        sys.exit("error: the face-tracking environment is missing (mediapipe, opencv, pillow, numpy)\n"
                 "  → python scripts/vf.py watch setup --install   (about 500 MB in " + str(ENV) + ")\n"
                 "  or set VF_WATCH_PYTHON to a Python that has them")
    sys.exit(subprocess.call([str(py), str(Path(__file__).resolve()), *sys.argv[1:]], env={**os.environ, "VF_WATCH_CHILD": "1"}))


def model(key: str) -> str:
    name, url, sha, lic = MODELS[key]
    f = Path(os.environ.get("VF_WATCH_MODELS") or ENV / "models") / name
    if not f.is_file():
        print(f"downloading {name} ({lic})", flush=True)
        f.parent.mkdir(parents=True, exist_ok=True)
        data = urllib.request.urlopen(url, timeout=120).read()
        if hashlib.sha256(data).hexdigest() != sha:
            sys.exit(f"error: {url} is not the file expected (checksum differs); nothing was saved")
        f.write_bytes(data)
    return str(f)


def setup(install: bool) -> int:
    py = env_python()
    if install and not os.environ.get("VF_WATCH_PYTHON") and not works(py):
        if not py.is_file():
            print(f"  ...      making the face-tracking environment in {ENV}")
            subprocess.run([sys.executable, "-m", "venv", str(ENV)], check=True)
        pip = [str(py), "-m", "pip"]
        subprocess.run([*pip, "install", "--upgrade", "pip"], check=True)
        subprocess.run([*pip, "install", *PACKAGES], check=True)
        # mediapipe brings the desktop OpenCV, which needs a display library on servers
        subprocess.run([*pip, "uninstall", "-y", "opencv-contrib-python"], check=False)
        subprocess.run([*pip, "install", "opencv-contrib-python-headless"], check=True)
    ok = works(py)
    print(f"  ok       face tracking (mediapipe, opencv)  ({py})" if ok else
          "  MISSING  face tracking (mediapipe, opencv)\n           → python scripts/vf.py watch setup --install   (about 500 MB)")
    if ok and install:
        for k in MODELS:
            model(k)
    for k, (name, _, _, lic) in MODELS.items():
        have = (Path(os.environ.get("VF_WATCH_MODELS") or ENV / "models") / name).is_file()
        print(f"  {'ok      ' if have else 'optional'} {name} ({lic})" + ("" if have else "  → comes down on first use"))
    return 0 if ok else 1


# ------------------------------------------------------------------ watch.json

def load(root: Path) -> dict:
    f = root / "watch.json"
    if not f.is_file():
        sys.exit(f"error: no {f} (start with: vf watch new DIR CLIP)")
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except ValueError as e:
        sys.exit(f"error: {f} is not JSON: {e}")


def save(root: Path, doc: dict) -> None:
    (root / "watch.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def new(root: Path, clips: list[str], ratio: str) -> None:
    if (root / "watch.json").exists():
        sys.exit(f"error: {root}/watch.json exists")
    import watch_draw as D
    rows = []
    for c in clips:
        m = re.match(r"^(.*)@([\d.]+)-([\d.]+)$", c)
        src, a, b = (m.group(1), float(m.group(2)), float(m.group(3))) if m else (c, None, None)
        if not Path(src).is_file():
            sys.exit(f"error: no file {src}")
        p = Path(src).resolve()
        rows.append({"src": str(p.relative_to(root)) if root in p.parents else str(p),
                     **({"from": a, "to": b} if m else {})})
    root.mkdir(parents=True, exist_ok=True)
    save(root, {"version": 1, "template": "state-watch", "title": "", "ratio": ratio, "clips": rows,
                "states": [{"name": n, "color": c} for n, c in D.STATES],
                "people": {}, "shots": [], "captions": [], "cards": [], "subtitles": []})
    cut(root)
    track(root)


def cut(root: Path) -> None:
    """Join the clips of watch.json, frame-accurate, at the first one's size and rate."""
    doc = load(root)
    clips = doc.get("clips") or []
    if not clips:
        sys.exit("error: watch.json has no clips")
    out = root / "media" / "clip.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    infos = [probe((root / c["src"]) if not Path(c["src"]).is_absolute() else c["src"]) for c in clips]
    fps = infos[0]["fps"]
    if not infos[0]["cfr"] or fps > 60:
        from fractions import Fraction
        fps = Fraction(30)
    w, h = infos[0]["width"] // 2 * 2, infos[0]["height"] // 2 * 2
    args, extra, fc, joins, t = [], [], [], [], 0
    for i, (c, inf) in enumerate(zip(clips, infos)):
        a = float(c.get("from") or 0)
        b = float(c.get("to") or inf["duration"])
        if not 0 <= a < b <= inf["duration"] + 0.1:
            sys.exit(f"error: clip {i + 1}: {a}–{b} s is outside {c['src']} ({inf['duration']:.1f} s)")
        n = max(1, round((b - a) * fps))
        d = float(n / fps)
        src = str((root / c["src"]) if not Path(c["src"]).is_absolute() else c["src"])
        args += ["-ss", f"{a:.4f}", "-t", f"{d + 0.5:.4f}", "-i", src]
        fc.append(f"[{i}:v:0]fps={fps},scale={w}:{h}:force_original_aspect_ratio=decrease:flags=lanczos,"
                  f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,trim=end_frame={n},setpts=PTS-STARTPTS,format=yuv420p[v{i}]")
        gain = f",volume={c['gain']}dB" if c.get("gain") else ""
        if inf["has_audio"]:
            # "sound_from": the sound from another moment of the same file (a narrator's line over a silent face)
            snd = f"{i}:a:0"
            if c.get("sound_from") is not None:
                extra += ["-ss", f"{float(c['sound_from']):.4f}", "-t", f"{d + 0.5:.4f}", "-i", src]
                snd = f"{len(clips) + len(extra) // 6 - 1}:a:0"
            fc.append(f"[{snd}]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=0:{d:.5f},asetpts=PTS-STARTPTS{gain},"
                      f"afade=t=in:d=0.02,afade=t=out:st={max(0, d - 0.03):.4f}:d=0.03[a{i}]")
        else:
            fc.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{d:.5f}[a{i}]")
        t += n
        joins.append(t)
    fc.append("".join(f"[v{i}][a{i}]" for i in range(len(clips))) + f"concat=n={len(clips)}:v=1:a=1[v][a]")
    run([need("ffmpeg"), "-nostdin", "-hide_banner", "-loglevel", "error", "-y", *args, *extra, "-filter_complex", ";".join(fc),
         "-map", "[v]", "-map", "[a]", "-r", str(fps), "-c:v", "libx264", "-preset", "fast", "-crf", "12", *THREADS,
         "-c:a", "pcm_s16le", "-f", "mov", str(out)])
    (root / "media" / "joins.json").write_text(json.dumps(joins[:-1]), encoding="utf-8")
    print(f"{out}  {t} frames at {float(fps):.3f} fps, {t / float(fps):.2f} s, {w}x{h}")


# ------------------------------------------------------------------ faces

def frames(path: Path, w: int, h: int, first: int = 0, count: int | None = None, fps: float = 0):
    """Decoded frames (BGR), starting at frame `first`."""
    import numpy as np
    cmd = [need("ffmpeg"), "-nostdin", "-v", "error", "-threads", "4"]
    if first:
        cmd += ["-ss", f"{(first - 0.4) / fps:.5f}"]
    cmd += ["-i", str(path), *(["-frames:v", str(count)] if count else []), "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=w * h * 3)
    try:
        while True:
            b = p.stdout.read(w * h * 3)
            if len(b) < w * h * 3:
                break
            yield np.frombuffer(b, np.uint8).reshape(h, w, 3)
    finally:
        p.stdout.close()
        p.kill()
        p.wait()


def find_cuts(small, joins) -> list[int]:
    """Frame numbers where a new shot starts: the picture changes far more than around it."""
    import numpy as np
    s = np.asarray(small, np.float32)
    d = np.r_[0, np.abs(s[1:] - s[:-1]).mean((1, 2))]
    hist = np.array([np.histogram(x, 24, (0, 256))[0] for x in s]) / s[0].size
    hd = np.r_[0, np.abs(hist[1:] - hist[:-1]).sum(1)]
    cuts = set(joins)
    for i in range(1, len(d)):
        near = np.r_[d[max(1, i - 10):i], d[i + 1:i + 11]]
        base = np.median(near) if len(near) else 0
        if d[i] == d[max(1, i - 4):i + 5].max() and d[i] > max(9, 4 * base) and (hd[i] > 0.25 or d[i] > 28):
            cuts.add(i)
    out = []
    for c in sorted(cuts):
        if not out or c - out[-1] > 3 or c in joins:
            out.append(c)
    return out


# face-model points kept per frame: the bony ones that only move with the head, then brows, lids and lips
STILL = [10, 151, 9, 8, 168, 6, 197, 195, 5, 4, 1, 67, 297, 103, 332, 54, 284, 21, 251, 127, 356, 234, 454, 93, 323, 116, 345, 50, 280]
MOVE = [70, 63, 105, 66, 107, 55, 65, 52, 53, 46, 300, 293, 334, 296, 336, 285, 295, 282, 283, 276,
        159, 145, 158, 153, 386, 374, 385, 380, 61, 291, 0, 17, 13, 14, 37, 267, 39, 269, 40, 270, 84, 314, 181, 405, 91, 321, 78, 308, 82, 312, 87, 317]


def look(clip: str, w: int, h: int, fps: float, first: int, count: int):
    """Faces and landmarks of frames first … first+count-1 (runs in a process of its own)."""
    os.dup2(os.open(os.devnull, os.O_WRONLY), 2)          # the model runtimes log every start; errors still come back
    import cv2
    import numpy as np
    import mediapipe as mp
    from mediapipe.tasks.python import vision
    from mediapipe.tasks.python.core.base_options import BaseOptions
    cv2.setNumThreads(1)
    det = cv2.FaceDetectorYN.create(model("yunet"), "", (320, 320), 0.55, 0.3, 200)
    mesh = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=model("mesh")), running_mode=vision.RunningMode.IMAGE,
        num_faces=1, min_face_detection_confidence=0.35, min_face_presence_confidence=0.35, output_face_blendshapes=True))
    small, found, names = [], [], None
    for f in frames(Path(clip), w, h, first, count, fps):
        small.append(cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (64, 48), interpolation=cv2.INTER_AREA))
        boxes = []
        for side in (1100, 420):          # small faces, then faces that fill the frame
            k = min(1.0, side / max(w, h))
            g = cv2.resize(f, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else f
            det.setInputSize((g.shape[1], g.shape[0]))
            _, r = det.detect(g)
            for x in (r if r is not None else []):
                b = np.r_[x[:14] / k, x[14]]
                if b[3] >= h * 0.045 and all(iou(b, o) < 0.35 for o in boxes):
                    boxes.append(b)
        row = []
        for b in boxes:
            cx, cy, s = b[0] + b[2] / 2, b[1] + b[3] / 2, max(b[2], b[3]) * 0.95
            crop = cv2.warpAffine(f, np.float32([[192 / s, 0, 192 - cx * 192 / s], [0, 192 / s, 192 - cy * 192 / s]]), (384, 384),
                                  flags=cv2.INTER_AREA if s > 192 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            r = mesh.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(crop, cv2.COLOR_BGR2RGB)))
            bl, oval, pts = None, None, None
            if r.face_landmarks:
                p = (np.array([(q.x, q.y) for q in r.face_landmarks[0]]) - 0.5) * 2 * s + (cx, cy)
                oval = [*p[:468].min(0), *p[:468].max(0)]
                q3 = [r.face_landmarks[0][k] for k in STILL + MOVE]
                pts = np.array([((q.x - .5) * 2 * s + cx, (q.y - .5) * 2 * s + cy, q.z * 2 * s) for q in q3], np.float32)
                bl = [c.score for c in r.face_blendshapes[0]]
                names = names or [c.category_name for c in r.face_blendshapes[0]]
            row.append((b, bl, oval, pts))
        found.append(row)
    mesh.close()
    return small, found, names


def track(root: Path, jobs: int = 0) -> None:
    import numpy as np
    from concurrent.futures import ProcessPoolExecutor
    clip = root / "media" / "clip.mp4"
    inf = probe(clip)
    fps, w, h, total = float(inf["fps"]), inf["width"], inf["height"], inf["frames"]
    joins = json.loads((root / "media" / "joins.json").read_text()) if (root / "media" / "joins.json").is_file() else []
    for k in MODELS:
        model(k)
    jobs = jobs or max(1, min(6, (os.cpu_count() or 2) - 1))
    size = max(24, math.ceil(total / jobs))
    parts = [(str(clip), w, h, fps, a, min(size, total - a)) for a in range(0, total, size)]
    small, found, names = [], [], None
    with ProcessPoolExecutor(jobs) as ex:
        for sm, fo, nm in ex.map(look, *zip(*parts)):
            small += sm
            found += fo
            names = names or nm
    if len(small) != total:
        sys.exit(f"error: {len(small)} of {total} frames were read from {clip}")
    n = len(small)
    cuts = find_cuts(small, joins)
    tracks = link(found, cuts, fps)
    starts = [0, *cuts]
    by_shot: dict[int, int] = {}
    data, meta = {}, []
    tracks = [t for t in tracks if len(t) >= max(4, 0.3 * fps) and len(t) > 0.4 * (t[-1][0] - t[0][0] + 1)]
    tracks.sort(key=lambda t: (max(i for i, s in enumerate(starts) if s <= t[0][0]), -sum(b[0][3] for _, b in t)))
    for t in tracks:
        sh = max(i for i, s in enumerate(starts) if s <= t[0][0])
        k = by_shot[sh] = by_shot.get(sh, -1) + 1
        tid = f"{sh + 1}{chr(97 + k) if k < 26 else k}"
        fr = np.array([i for i, _ in t])
        data[tid + ".f"] = fr
        data[tid + ".box"] = np.array([b[0] for _, b in t], np.float32)
        data[tid + ".has"] = np.array([b[1] is not None for _, b in t])
        data[tid + ".blend"] = np.array([b[1] or [0] * 52 for _, b in t], np.float32)
        data[tid + ".oval"] = np.array([b[2] or [0] * 4 for _, b in t], np.float32)
        none = np.zeros((len(STILL) + len(MOVE), 3), np.float32)
        data[tid + ".pts"] = np.array([b[3] if b[3] is not None else none for _, b in t], np.float32)
        gaps = int(fr[-1] - fr[0] + 1 - len(fr))
        meta.append({"id": tid, "shot": sh + 1, "from": round(fr[0] / fps, 2), "to": round((fr[-1] + 1) / fps, 2),
                     "frames": len(fr), "gaps_filled": gaps, "height": round(float(np.median(data[tid + ".box"][:, 3]) / h), 3),
                     "at": [round(float(np.median(data[tid + ".box"][:, 0] + data[tid + ".box"][:, 2] / 2) / w), 3),
                            round(float(np.median(data[tid + ".box"][:, 1] + data[tid + ".box"][:, 3] / 2) / h), 3)]})
    td = root / "track"
    td.mkdir(exist_ok=True)
    for old in td.glob("face-*.jpg"):
        old.unlink()
    np.savez_compressed(td / "track.npz", **data)
    info = {"fps": fps, "frames": n, "width": w, "height": h, "cuts": [round(c / fps, 3) for c in cuts], "cut_frames": cuts,
            "blend_names": names or [], "faces": meta,
            "frames_with_a_face": int(sum(1 for r in found if r)), "frames_without": int(sum(1 for r in found if not r))}
    (td / "track.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    import watch_draw as D
    D.track_sheets(root, info, data)
    print(f"{n} frames, {len(cuts) + 1} shots (cuts at {', '.join(f'{c / fps:.2f}' for c in cuts) or 'none'}), "
          f"a face in {info['frames_with_a_face']} frames")
    for m in meta:
        print(f"  {m['id']:4} {m['from']:6.2f}–{m['to']:6.2f} s  at {m['at'][0]:.2f},{m['at'][1]:.2f}  height {m['height']:.0%} of the picture"
              + (f"  ({m['gaps_filled']} missed frames bridged)" if m["gaps_filled"] else ""))
    print(f"look at {td}/shots.jpg and {td}/face-*.jpg")


def iou(a, b) -> float:
    x = max(0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]))
    y = max(0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
    return x * y / max(1e-6, a[2] * a[3] + b[2] * b[3] - x * y)


def link(found, cuts, fps) -> list[list]:
    """Boxes of one face through a shot. A face lost for up to a second is taken up again near where it was."""
    done, live, cutset = [], [], set(cuts)
    for i, row in enumerate(found):
        if i in cutset:
            done += live
            live = []
        pairs = []
        for ti, t in enumerate(live):
            j, (b, *_) = t[-1]
            for ri, (c, *_) in enumerate(row):
                gap = i - j
                dist = math.hypot(b[0] + b[2] / 2 - c[0] - c[2] / 2, b[1] + b[3] / 2 - c[1] - c[3] / 2) / max(b[3], c[3])
                ratio = max(b[3], c[3]) / max(1, min(b[3], c[3]))
                if dist < min(0.9, 0.45 + 0.05 * gap) and ratio < 1.7:
                    pairs.append((dist + 0.3 * (ratio - 1), ti, ri))
        ut, ur = set(), set()
        for _, ti, ri in sorted(pairs):
            if ti not in ut and ri not in ur:
                live[ti].append((i, row[ri]))
                ut.add(ti)
                ur.add(ri)
        for ri, r in enumerate(row):
            if ri not in ur and r[0][14] > 0.65:
                live.append([(i, r)])
        old = [t for t in live if i - t[-1][0] > fps]
        done += old
        live = [t for t in live if i - t[-1][0] <= fps]
    return done + live


# ------------------------------------------------------------------ main

def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    a = s.add_parser("setup"); a.add_argument("--install", action="store_true")
    a = s.add_parser("new"); a.add_argument("dir"); a.add_argument("clips", nargs="+"); a.add_argument("--ratio", choices=("9:16", "16:9"), default="9:16")
    for c in ("cut", "track", "check"):
        s.add_parser(c).add_argument("dir")
    a = s.add_parser("still"); a.add_argument("dir"); a.add_argument("at", nargs="+", type=float)
    a = s.add_parser("sheet"); a.add_argument("dir"); a.add_argument("--from", dest="a", type=float, required=True)
    a.add_argument("--to", dest="b", type=float, required=True); a.add_argument("--every", type=int, default=1)
    a = s.add_parser("make"); a.add_argument("dir"); a.add_argument("--from", dest="a", type=float); a.add_argument("--to", dest="b", type=float)
    a.add_argument("--jobs", type=int, default=max(1, min(6, (os.cpu_count() or 2) - 1)))
    args = p.parse_args()
    if args.cmd == "setup":
        sys.exit(setup(args.install))
    need_env()
    root = Path(args.dir).resolve()
    if args.cmd == "new":
        return new(root, args.clips, args.ratio)
    if args.cmd == "cut":
        return cut(root)
    if args.cmd == "track":
        return track(root)
    import watch_draw as D
    if args.cmd == "sheet":
        return D.film_sheet(root, args.a, args.b, args.every)
    doc = load(root)
    errs, warns = D.check(root, doc)
    if args.cmd in ("check", "make"):
        for e in errs:
            print(f"error: {e}")
        for w in warns:
            print(f"look at: {w}")
        if args.cmd == "check":
            print("nothing to fix" if not errs and not warns else f"{len(errs)} to fix, {len(warns)} to look at")
    if errs:
        sys.exit(1)
    if args.cmd == "still":
        D.stills(root, doc, args.at)
    if args.cmd == "make":
        D.make(root, doc, args.a, args.b, args.jobs)


if __name__ == "__main__":
    main()
