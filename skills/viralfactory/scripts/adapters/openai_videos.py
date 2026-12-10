"""OpenAI-compatible Videos API, as relay sites serve it.

  POST {endpoint}                 {model, prompt, resolution, ratio, duration, media: [{type, url}]}
  GET  {endpoint}/{id}            status; the finished video is at metadata.url
  GET  {endpoint}/{id}/content    the video itself, on services that do not return a URL

The envelope is OpenAI's; the body is the model's own and the relay passes it through.
This body is Wan 3.0's. Tested through one such relay in December 2026 with one or two reference
videos and up to seven images sent inline. `endpoint` is the full .../v1/videos URL.
"""
from __future__ import annotations

from .base import DONE, FAILED, PENDING, ApiError, auth, body_size_check, download, http_json, whole_seconds

STATES = {**dict.fromkeys(["queued", "in_progress", "processing", "pending", "running"], PENDING),
          **dict.fromkeys(["completed", "succeeded"], DONE),
          **dict.fromkeys(["failed", "cancelled", "canceled", "expired", "error"], FAILED)}


def build(req: dict, ctx) -> dict:
    media = []
    for inp in req["inputs"]:
        kind = inp["slot"] if inp["slot"] in ("first_frame", "last_frame") else f"reference_{inp['kind']}"
        media.append({"type": kind, "url": ctx.media(req, inp)})
    body = {"model": req["wire_model"], "prompt": ctx.prompt(req), "resolution": req["size"],
            "ratio": req["ratio"], "duration": whole_seconds(req)}
    if media:
        body["media"] = media
    refused = set(ctx.channel.get("refuses") or [])
    if req.get("seed") is not None and "seed" not in refused:
        body["seed"] = req["seed"]
    for k, v in (req.get("params") or {}).items():
        if k not in ("resolution",) and k not in refused:
            body[k] = v
    body_size_check(body, ctx)
    return body


def submit(wire: dict, req: dict, ctx) -> dict:
    out = http_json("POST", ctx.endpoint(), wire, auth(ctx), timeout=ctx.limit("submit_timeout_s", 600))
    if not out.get("id"):
        raise ApiError(f"the service accepted the request but returned no task id: {str(out)[:500]}")
    return {"task_id": out["id"], "status": out.get("status")}


def poll(req: dict, ctx) -> dict:
    out = http_json("GET", f"{ctx.endpoint()}/{req['task']['task_id']}", headers=auth(ctx))
    status = str(out.get("status", "")).lower()
    state = STATES.get(status, PENDING)
    url = (out.get("metadata") or {}).get("url") or out.get("url") or ""
    detail = out.get("error") or (out.get("metadata") or {}).get("error") or status
    return {"state": state, "url": url, "detail": detail if isinstance(detail, str) else str(detail), "status": status}


def collect(req: dict, ctx, out) -> None:
    url = (req.get("result") or {}).get("url")
    if url:
        download(url, out)
    else:
        download(f"{ctx.endpoint()}/{req['task']['task_id']}/content", out, headers=auth(ctx))
