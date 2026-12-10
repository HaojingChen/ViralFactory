"""MiniMax platform, the official H3 video API.

  POST {endpoint}/v2/video_generation               {model, content: [...], duration, resolution, ratio}
  GET  {endpoint}/v2/query/video_generation/{id}    task.status, task.content.url

content[] starts with the text, then one entry per input:
  {type: "image_url" | "video_url" | "audio_url", <type>: {url}, role}
with role first_frame, last_frame, reference_image, reference_video or reference_audio.
Local files go as data URIs. Written from the vendor's reference and Viscraft's mapping;
not run against the service by this skill. No seed and no pinned frames on this API.
"""
from __future__ import annotations

from .base import DONE, FAILED, PENDING, ApiError, auth, body_size_check, download, http_json, whole_seconds

STATES = {"queued": PENDING, "running": PENDING, "succeeded": DONE, "failed": FAILED, "cancelled": FAILED}


def content(req: dict, ctx) -> list[dict]:
    items = [{"type": "text", "text": ctx.prompt(req)}]
    for inp in req["inputs"]:
        kind = f"{inp['kind']}_url"
        role = inp["slot"] if inp["slot"] in ("first_frame", "last_frame") else f"reference_{inp['kind']}"
        items.append({"type": kind, kind: {"url": ctx.media(req, inp)}, "role": role})
    return items


def build(req: dict, ctx) -> dict:
    body = {"model": req["wire_model"], "content": content(req, ctx), "duration": whole_seconds(req),
            "resolution": req["size"], "ratio": "adaptive" if req["mode"] == "frames" else req["ratio"]}
    body_size_check(body, ctx)
    return body


def submit(wire: dict, req: dict, ctx) -> dict:
    out = http_json("POST", ctx.endpoint() + "/v2/video_generation", wire, auth(ctx), timeout=300)
    if not out.get("task_id"):
        raise ApiError(f"no task id in the answer: {str(out)[:500]}")
    return {"task_id": out["task_id"]}


def poll(req: dict, ctx) -> dict:
    out = http_json("GET", f"{ctx.endpoint()}/v2/query/video_generation/{req['task']['task_id']}", headers=auth(ctx))
    task = out.get("task") or {}
    status = task.get("status", "")
    return {"state": STATES.get(status, PENDING), "url": (task.get("content") or {}).get("url", ""),
            "detail": task.get("error") or status, "status": status}


def collect(req: dict, ctx, out) -> None:
    download(req["result"]["url"], out)
