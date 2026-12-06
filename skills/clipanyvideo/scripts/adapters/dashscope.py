"""Alibaba Cloud Model Studio (DashScope) video synthesis, the official Wan API.

  POST {endpoint}/api/v1/services/aigc/video-generation/video-synthesis   (header X-DashScope-Async: enable)
       {model, input: {prompt, media: [{type, url}]}, parameters: {resolution, ratio, duration, ...}}
  GET  {endpoint}/api/v1/tasks/{task_id}      output.task_status, output.video_url

Written from the vendor's reference and Viscraft's mapping; not run against the service
by this skill. Images may go inline. A reference video or audio must be a hosted address:
an HTTPS URL or an oss://dashscope-instant/... address, given in the request's locators.
"""
from __future__ import annotations

from .base import DONE, FAILED, PENDING, ApiError, auth, body_size_check, download, http_json, whole_seconds

PATH = "/api/v1/services/aigc/video-generation/video-synthesis"
STATES = {"PENDING": PENDING, "RUNNING": PENDING, "SUCCEEDED": DONE, "FAILED": FAILED, "CANCELED": FAILED, "UNKNOWN": FAILED}


def base(ctx) -> str:
    url = ctx.endpoint()
    for tail in (PATH, "/api/v1"):
        if url.endswith(tail):
            url = url[: -len(tail)]
    return url


def build(req: dict, ctx) -> dict:
    media = []
    for inp in req["inputs"]:
        kind = inp["slot"] if inp["slot"] in ("first_frame", "last_frame") else f"reference_{inp['kind']}"
        media.append({"type": kind, "url": ctx.media(req, inp)})
    params = {"resolution": req["size"], "ratio": req["ratio"],
              "duration": -1 if req["length"]["unit"] == "input" else whole_seconds(req)}
    for k in ("audio", "prompt_extend", "watermark"):
        if k in (req.get("params") or {}):
            params[k] = req["params"][k]
    if req.get("seed") is not None:
        params["seed"] = req["seed"]
    body = {"model": req["wire_model"], "input": {"prompt": ctx.prompt(req), **({"media": media} if media else {})},
            "parameters": params}
    body_size_check(body, ctx)
    return body


def submit(wire: dict, req: dict, ctx) -> dict:
    headers = {**auth(ctx), "X-DashScope-Async": "enable"}
    if any(str(m.get("url", "")).startswith("oss://") for m in wire["input"].get("media", [])):
        headers["X-DashScope-OssResourceResolve"] = "enable"
    out = http_json("POST", base(ctx) + PATH, wire, headers, timeout=120)
    task = (out.get("output") or {}).get("task_id")
    if not task:
        raise ApiError(f"no task id in the answer: {str(out)[:500]}")
    return {"task_id": task, "status": (out.get("output") or {}).get("task_status")}


def poll(req: dict, ctx) -> dict:
    out = http_json("GET", f"{base(ctx)}/api/v1/tasks/{req['task']['task_id']}", headers=auth(ctx))
    o = out.get("output") or {}
    status = o.get("task_status", "")
    return {"state": STATES.get(status, PENDING), "url": o.get("video_url", ""),
            "detail": o.get("message") or o.get("code") or status, "status": status}


def collect(req: dict, ctx, out) -> None:
    download(req["result"]["url"], out)
