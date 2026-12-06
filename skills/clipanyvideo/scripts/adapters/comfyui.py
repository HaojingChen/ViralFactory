"""A headless ComfyUI server: any local model that has an API-format workflow.

  POST {endpoint}/prompt          {"prompt": <workflow>}  -> prompt_id
  GET  {endpoint}/history/{id}    status and the saved files
  GET  {endpoint}/view?...        fetch a saved file

The channel's "comfy" block names the workflow template and how to fill it in:

  "builder": "h3_ref2va"   MiniMax H3 Ref2VA (tested): reference pictures, reference videos and
                           pinned frames are wired in by node class, so node ids do not matter.
  "bind": {...}            any other workflow: where each value goes, as [node id, input name]:
                           "prompt", "width", "height", "frames", "seed", "steps", "save_prefix",
                           and "slots": {"<slot>": [[node id, input name], ...]} for file inputs.

Input files are copied into ComfyUI's input folder (COMFYUI_INPUT_DIR, or the folder named by
the channel's input_dir_env) under names that belong to this attempt. Without that folder
they are sent through POST /upload/image. The result is read from the history, or, when the
history does not list it, from the output folder by its file-name prefix.
"""
from __future__ import annotations

import copy
import json
import os
import re
import shutil
import urllib.parse
from pathlib import Path

from .base import DONE, FAILED, PENDING, ApiError, by_slot, download, http, http_json, multipart

HERE = Path(__file__).resolve().parent
VIDEO_EXT = (".mp4", ".webm", ".mov", ".mkv")


def folder(ctx, which: str) -> Path | None:
    comfy = ctx.channel.get("comfy") or {}
    env = comfy.get(f"{which}_dir_env") or f"COMFYUI_{which.upper()}_DIR"
    return Path(os.environ[env]) if os.environ.get(env) else None


def stage(ctx, req: dict, inp: dict) -> str:
    """Make one input readable by the server and return the name the workflow uses for it."""
    src = ctx.root / (inp.get("sent") or inp["path"])
    name = f"cav_{tag(ctx)}_{req['window']}_{req['attempt']}_{inp['slot']}{inp['n']}{src.suffix.lower()}"
    if ctx.dry:
        return name
    target = folder(ctx, "input")
    if target:
        shutil.copyfile(src, target / name)
        return name
    body, kind = multipart({"overwrite": "true"}, "image", src, filename=name)
    _, raw = http("POST", ctx.endpoint() + "/upload/image", body, {"Content-Type": kind}, timeout=600)
    return json.loads(raw).get("name", name)


def first(wf: dict, class_type: str) -> str:
    for nid, node in wf.items():
        if node.get("class_type") == class_type:
            return nid
    raise SystemExit(f"error: the workflow has no {class_type} node")


def new_id(wf: dict, start: int) -> str:
    n = start
    while str(n) in wf:
        n += 1
    return str(n)


def build_h3_ref2va(wf: dict, req: dict, ctx) -> dict:
    main = first(wf, "MiniMaxH3ReferenceToVideo")
    node = wf[main]["inputs"]
    width, height = (int(x) for x in str(req["size"]).lower().split("x"))
    node.update(prompt=ctx.prompt(req), width=width, height=height, length=req["length"]["frames"])
    old_refs = [v[0] for k, v in node.items() if k.startswith(("ref_images.", "ref_videos.")) and isinstance(v, list)]
    for k in [k for k in node if k.startswith(("ref_images.", "ref_videos."))]:
        del node[k]
    guide_template = None
    for nid in [n for n, x in wf.items() if x.get("class_type") == "MiniMaxH3AddGuide"]:
        guide_template = guide_template or copy.deepcopy(wf[nid])
        del wf[nid]
    # Loader nodes of the template that nothing uses any more.
    for nid in [n for n, x in wf.items() if x.get("class_type") in ("LoadImage", "LoadVideo", "GetVideoComponents")]:
        del wf[nid]
    for i, inp in enumerate(by_slot(req, "image")):
        nid = new_id(wf, 400)
        wf[nid] = {"class_type": "LoadImage", "inputs": {"image": stage(ctx, req, inp)}}
        node[f"ref_images.ref_image_{i}"] = [nid, 0]
    for i, inp in enumerate(by_slot(req, "video")):
        lid = new_id(wf, 420)
        wf[lid] = {"class_type": "LoadVideo", "inputs": {"file": stage(ctx, req, inp)}}
        cid = new_id(wf, 430)
        wf[cid] = {"class_type": "GetVideoComponents", "inputs": {"video": [lid, 0]}}
        node[f"ref_videos.ref_video_{i}"] = [cid, 0]
    cond = [main, 0]
    pins = sorted(by_slot(req, "pin"), key=lambda p: p["at"]["frame"])
    if pins and guide_template is None:
        raise SystemExit("error: the workflow has no MiniMaxH3AddGuide node to copy for pinned frames")
    for inp in pins:
        lid = new_id(wf, 450)
        wf[lid] = {"class_type": "LoadImage", "inputs": {"image": stage(ctx, req, inp)}}
        gid = new_id(wf, 500)
        wf[gid] = copy.deepcopy(guide_template)
        wf[gid]["inputs"].update(positive=cond, image=[lid, 0], frame_idx=inp["at"]["frame"])
        cond = [gid, 0]
    wf[first(wf, "BasicGuider")]["inputs"]["conditioning"] = cond
    params = req.get("params") or {}
    if "steps" in params:
        wf[first(wf, "BasicScheduler")]["inputs"]["steps"] = params["steps"]
    if req.get("seed") is not None:
        wf[first(wf, "RandomNoise")]["inputs"]["noise_seed"] = req["seed"]
    wf[first(wf, "SaveVideo")]["inputs"]["filename_prefix"] = prefix(req, ctx)
    return wf


def build_bound(wf: dict, req: dict, ctx, bind: dict) -> dict:
    size = str(req["size"]).lower().split("x")
    values = {"prompt": ctx.prompt(req), "seed": req.get("seed"), "save_prefix": prefix(req, ctx),
              "frames": req["length"].get("frames"), "steps": (req.get("params") or {}).get("steps"),
              "width": int(size[0]) if len(size) == 2 else None, "height": int(size[1]) if len(size) == 2 else None}
    for key, where in bind.items():
        if key == "slots":
            continue
        if values.get(key) is None:
            continue
        nid, name = where
        wf[str(nid)]["inputs"][name] = values[key]
    for slot, places in (bind.get("slots") or {}).items():
        items = by_slot(req, slot)
        if len(items) > len(places):
            raise SystemExit(f"error: the workflow binds {len(places)} '{slot}' inputs and the request has {len(items)}")
        for inp, (nid, name) in zip(items, places):
            wf[str(nid)]["inputs"][name] = stage(ctx, req, inp)
    return wf


def tag(ctx) -> str:
    """The project's folder name, so two projects sharing one ComfyUI never pick up each other's files."""
    return re.sub(r"[^A-Za-z0-9_-]+", "-", Path(ctx.root).resolve().name)[:40] or "project"


def prefix(req: dict, ctx) -> str:
    return f"clipanyvideo/{tag(ctx)}/{req['window']}-{req['attempt']}"


def build(req: dict, ctx) -> dict:
    comfy = ctx.channel.get("comfy") or {}
    path = Path(os.environ.get("CLIPANYVIDEO_COMFY_WORKFLOW") or comfy.get("workflow") or "")
    if not path.is_absolute():
        path = next((p for p in (ctx.root / path, HERE.parent / path, HERE / path) if p.is_file()), path)
    if not path.is_file():
        raise SystemExit(f"error: workflow template not found: {path}")
    wf = json.loads(path.read_text(encoding="utf-8"))
    if comfy.get("builder") == "h3_ref2va":
        wf = build_h3_ref2va(wf, req, ctx)
    elif comfy.get("bind"):
        wf = build_bound(wf, req, ctx, comfy["bind"])
    else:
        raise SystemExit("error: the channel's comfy block needs a builder or a bind map (references/adapters.md)")
    return {"prompt": wf}


def submit(wire: dict, req: dict, ctx) -> dict:
    out = http_json("POST", ctx.endpoint() + "/prompt", wire, timeout=60)
    if out.get("node_errors"):
        raise ApiError(f"the server rejected the workflow: {json.dumps(out['node_errors'])[:1500]}")
    if not out.get("prompt_id"):
        raise ApiError(f"no prompt id in the answer: {str(out)[:500]}")
    return {"task_id": out["prompt_id"]}


def poll(req: dict, ctx) -> dict:
    pid = req["task"]["task_id"]
    out = http_json("GET", f"{ctx.endpoint()}/history/{pid}", timeout=60)
    if pid not in out:
        return {"state": PENDING, "detail": "queued or running", "status": "running"}
    status = out[pid].get("status") or {}
    if status.get("status_str") == "error" or status.get("completed") is False:
        errs = [m for m in status.get("messages", []) if m and m[0] == "execution_error"]
        return {"state": FAILED, "detail": json.dumps(errs or status, default=str)[:1500], "status": "error"}
    files = [f for node in (out[pid].get("outputs") or {}).values() for items in node.values() if isinstance(items, list)
             for f in items if isinstance(f, dict) and str(f.get("filename", "")).lower().endswith(VIDEO_EXT)]
    if status.get("completed") is None and not files:
        return {"state": PENDING, "detail": "in the history without a result yet", "status": "running"}
    url = ""
    if files:
        f = files[-1]
        url = f"{ctx.endpoint()}/view?" + urllib.parse.urlencode({"filename": f["filename"], "subfolder": f.get("subfolder", ""), "type": f.get("type", "output")})
    return {"state": DONE, "url": url, "detail": "completed", "status": "completed"}


def collect(req: dict, ctx, out) -> None:
    url = (req.get("result") or {}).get("url")
    if url:
        download(url, out)
        return
    target = folder(ctx, "output")
    if not target:
        raise ApiError("the history lists no video and COMFYUI_OUTPUT_DIR is not set, so the result cannot be found")
    found = sorted((p for p in target.glob(prefix(req, ctx) + "*") if p.suffix.lower() in VIDEO_EXT), key=lambda p: p.stat().st_mtime)
    if not found:
        raise ApiError(f"no file starting with {prefix(req, ctx)} in {target}")
    shutil.copyfile(found[-1], out)
