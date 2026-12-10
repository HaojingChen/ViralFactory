"""Runway API.

  POST {endpoint}/v1/video_to_video          Aleph 2.0: {model, videoUri, promptText, keyframes: [{uri, seconds}]}
  POST {endpoint}/v1/character_performance   Act-Two:   {model, character: {type, uri}, reference: {type: video, uri}, ...}
  POST {endpoint}/v1/image_to_video          Gen-4.5 / Gen-4 Turbo: {model, promptImage: [{uri, position: first}], promptText, ratio, duration}
  GET  {endpoint}/v1/tasks/{id}              status PENDING | THROTTLED | RUNNING | SUCCEEDED | FAILED | CANCELLED; output[0]
  POST {endpoint}/v1/uploads                 {filename, type: ephemeral} -> {uploadUrl, fields, runwayUri}

Every call carries X-Runway-Version. A data URI may hold at most 5 MB, so larger files are
uploaded first and sent as their runway:// address. Written from the published OpenAPI
description; not run against the service by this skill. The same API also serves other
makers' models (Seedance, Wan, H3) with bodies of their own; add a mode here when you need one.
"""
from __future__ import annotations

from pathlib import Path

from .base import DONE, FAILED, PENDING, ApiError, auth, by_slot, download, http, http_json, multipart, whole_seconds

VERSION = "2024-11-06"
STATES = {"PENDING": PENDING, "THROTTLED": PENDING, "RUNNING": PENDING, "SUCCEEDED": DONE,
          "FAILED": FAILED, "CANCELLED": FAILED, "CANCELED": FAILED}
ROUTES = {"video_to_video": "/v1/video_to_video", "character_performance": "/v1/character_performance",
          "image_to_video": "/v1/image_to_video"}


def headers(ctx) -> dict:
    return {**auth(ctx), "X-Runway-Version": VERSION}


def upload(ctx, path: Path) -> str:
    slot = http_json("POST", ctx.endpoint() + "/v1/uploads", {"filename": path.name, "type": "ephemeral"}, headers(ctx))
    body, kind = multipart(slot.get("fields") or {}, "file", path)
    http("POST", slot["uploadUrl"], body, {"Content-Type": kind}, timeout=600)
    return slot["runwayUri"]


def build(req: dict, ctx) -> dict:
    ctx.uploader = lambda p: upload(ctx, p)
    mode, params = req["mode"], dict(req.get("params") or {})
    if mode not in ROUTES:
        raise SystemExit(f"error: the runway adapter has no mode '{mode}' (it has {', '.join(ROUTES)})")
    body: dict = {"model": req["wire_model"]}
    if mode == "video_to_video":
        source = by_slot(req, "source_video")
        if len(source) != 1:
            raise SystemExit("error: an Aleph edit needs exactly one source video")
        body["videoUri"] = ctx.media(req, source[0])
        text = ctx.prompt(req)
        if text:
            body["promptText"] = text
        frames = [{"uri": ctx.media(req, k), "seconds": k["at"]["seconds"]} for k in by_slot(req, "keyframe")]
        if frames:
            body["keyframes"] = frames
    elif mode == "character_performance":
        driving, character = by_slot(req, "driving"), by_slot(req, "character")
        if len(driving) != 1 or len(character) != 1:
            raise SystemExit("error: Act-Two needs one driving video and one character picture")
        body["character"] = {"type": character[0]["kind"], "uri": ctx.media(req, character[0])}
        body["reference"] = {"type": "video", "uri": ctx.media(req, driving[0])}
        body["ratio"] = req["size"]
    else:
        first = by_slot(req, "first_frame")
        if len(first) != 1:
            raise SystemExit("error: image-to-video needs exactly one first frame")
        body["promptImage"] = [{"uri": ctx.media(req, first[0]), "position": "first"}]
        body["promptText"] = ctx.prompt(req)
        body["ratio"] = req["size"]
        body["duration"] = whole_seconds(req)
    if req.get("seed") is not None:
        body["seed"] = req["seed"]
    body.update(params)
    return body


def submit(wire: dict, req: dict, ctx) -> dict:
    out = http_json("POST", ctx.endpoint() + ROUTES[req["mode"]], wire, headers(ctx), timeout=120)
    if not out.get("id"):
        raise ApiError(f"no task id in the answer: {str(out)[:500]}")
    return {"task_id": out["id"]}


def poll(req: dict, ctx) -> dict:
    out = http_json("GET", f"{ctx.endpoint()}/v1/tasks/{req['task']['task_id']}", headers=headers(ctx))
    status = out.get("status", "")
    output = out.get("output") or []
    return {"state": STATES.get(status, PENDING), "url": output[0] if output else "",
            "detail": out.get("failure") or out.get("failureCode") or status, "status": status,
            "cost": out.get("cost")}


def collect(req: dict, ctx, out) -> None:
    download(req["result"]["url"], out)
