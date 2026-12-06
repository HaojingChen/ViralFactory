"""Template for a new channel adapter. Copy it to <name>.py and name it in the card's channel.

Write it from the service's own API reference, not from another adapter that looks similar:
"compatible" services differ in how media are sent, how a task is named and where the result
is. Keep model knowledge out: limits, labels and prices belong in the model card.

The request (gen/<window>/<attempt>/request.json) gives you, among others:
  req["wire_model"], req["mode"], req["task"], req["size"], req["ratio"], req["seed"], req["params"]
  req["length"]   {"unit": "seconds"|"frames"|"input", "seconds": ..., "frames": ..., "fps": ...}
  req["inputs"]   rows with "slot", "n", "kind" (image/video/audio), "role", "at" (for placed frames)
and ctx gives you ctx.endpoint(), ctx.key(), ctx.prompt(req), ctx.media(req, inp), ctx.limit(name, default).
ctx.media returns a data URI, a hosted address from the request's locators, or a local path,
by the channel's "media" setting. In a dry run it returns a short placeholder: build() must
then make no network call.
"""
from __future__ import annotations

from .base import DONE, FAILED, PENDING, ApiError, auth, body_size_check, download, http_json, whole_seconds

STATES = {"queued": PENDING, "running": PENDING, "succeeded": DONE, "failed": FAILED}


def build(req: dict, ctx) -> dict:
    body = {"model": req["wire_model"], "prompt": ctx.prompt(req), "duration": whole_seconds(req),
            "inputs": [{"kind": i["kind"], "url": ctx.media(req, i)} for i in req["inputs"]]}
    body_size_check(body, ctx)
    return body


def submit(wire: dict, req: dict, ctx) -> dict:
    out = http_json("POST", ctx.endpoint() + "/tasks", wire, auth(ctx), timeout=120)
    if not out.get("id"):
        raise ApiError(f"no task id in the answer: {str(out)[:500]}")
    return {"task_id": out["id"]}          # run.py saves this before it asks for the state


def poll(req: dict, ctx) -> dict:
    out = http_json("GET", f"{ctx.endpoint()}/tasks/{req['task']['task_id']}", headers=auth(ctx))
    return {"state": STATES.get(out.get("status"), PENDING), "url": out.get("video_url", ""), "detail": out.get("error") or out.get("status")}


def collect(req: dict, ctx, out) -> None:
    download(req["result"]["url"], out)    # result links are not sent the API key
