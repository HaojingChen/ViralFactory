"""Volcengine Ark / BytePlus ModelArk video generation, the official Seedance API.

  POST {endpoint}/contents/generations/tasks        {model, content: [...], duration, resolution, ratio, ...}
  GET  {endpoint}/contents/generations/tasks/{id}   status, content.video_url

content[] is the text plus one entry per input, as on the MiniMax API:
  {type: "image_url" | "video_url" | "audio_url", <type>: {url}, role}
Images and audio may go inline. A reference video must be a public URL or an asset:// id,
given in the request's locators. An edit sends omni_reference_task_type "edit" with
duration -1 and ratio "adaptive". Written from the vendor's reference and Viscraft's
mapping; not run against the service by this skill.
"""
from __future__ import annotations

from .base import DONE, FAILED, PENDING, ApiError, auth, body_size_check, download, http_json, whole_seconds
from .minimax import content

STATES = {"queued": PENDING, "running": PENDING, "succeeded": DONE, "failed": FAILED, "cancelled": FAILED, "expired": FAILED}


def build(req: dict, ctx) -> dict:
    params = req.get("params") or {}
    body = {"model": req["wire_model"], "content": content(req, ctx),
            "duration": -1 if req["length"]["unit"] == "input" else whole_seconds(req),
            "resolution": req["size"], "ratio": req["ratio"]}
    for k in ("generate_audio", "watermark"):
        if k in params:
            body[k] = params[k]
    if req.get("task"):
        body["omni_reference_task_type"] = req["task"]
    if req.get("seed") is not None:
        body["seed"] = req["seed"]
    body_size_check(body, ctx)
    return body


def submit(wire: dict, req: dict, ctx) -> dict:
    out = http_json("POST", ctx.endpoint() + "/contents/generations/tasks", wire, auth(ctx), timeout=120)
    if not out.get("id"):
        raise ApiError(f"no task id in the answer: {str(out)[:500]}")
    return {"task_id": out["id"]}


def poll(req: dict, ctx) -> dict:
    out = http_json("GET", f"{ctx.endpoint()}/contents/generations/tasks/{req['task']['task_id']}", headers=auth(ctx))
    status = out.get("status", "")
    err = out.get("error") or {}
    return {"state": STATES.get(status, PENDING), "url": (out.get("content") or {}).get("video_url", ""),
            "detail": (err.get("message") if isinstance(err, dict) else str(err)) or status, "status": status}


def collect(req: dict, ctx, out) -> None:
    download(req["result"]["url"], out)
