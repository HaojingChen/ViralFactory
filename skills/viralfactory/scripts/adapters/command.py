"""A local command line: any model you run with a script instead of a server.

The channel's "command" block lists the steps, each an argument list with placeholders:

  {slot:<name>:<n>}   the n-th input of that slot (absolute path of the copy this request sends)
  {prompt}            the prompt text            {prompt_file}   its file
  {out}               where the result must be written (the attempt's output.mp4)
  {work}              a scratch folder inside the attempt
  {width} {height}    from a WIDTHxHEIGHT size   {frames} {seconds} {seed}
  {env:NAME}          an environment variable

"cwd_env" names the variable that holds the folder to run in. The steps run one after the
other when the request is submitted; output goes to run.log in the attempt folder. Nothing
is sent anywhere, so there is no task to poll.
"""
from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

from .base import DONE, FAILED, ApiError, by_slot


def fill(arg: str, req: dict, ctx) -> str:
    size = str(req.get("size", "")).lower().split("x")
    plain = {"prompt": ctx.prompt(req), "prompt_file": str(ctx.root / req["prompt"]) if req.get("prompt") else "",
             "out": str(ctx.attempt / "output.mp4"), "work": str(ctx.attempt / "work"),
             "width": size[0] if len(size) == 2 else "", "height": size[1] if len(size) == 2 else "",
             "frames": str(req["length"].get("frames", "")), "seconds": str(req["length"].get("seconds", "")),
             "seed": str(req.get("seed", ""))}

    def sub(m: re.Match) -> str:
        key = m.group(1)
        if key.startswith("env:"):
            if key[4:] not in os.environ and not ctx.dry:
                raise SystemExit(f"error: {key[4:]} is not set")
            return os.environ.get(key[4:], f"<{key[4:]}>")
        if key.startswith("slot:"):
            _, slot, n = key.split(":")
            items = by_slot(req, slot)
            if int(n) > len(items):
                raise SystemExit(f"error: the command asks for {slot} input {n} and the request has {len(items)}")
            inp = items[int(n) - 1]
            return str(ctx.root / (inp.get("sent") or inp["path"]))
        if key in plain:
            return plain[key]
        raise SystemExit(f"error: unknown placeholder {{{key}}} in the channel's command")
    return re.sub(r"\{([A-Za-z_:0-9]+)\}", sub, arg)


def build(req: dict, ctx) -> dict:
    block = ctx.channel.get("command") or {}
    if not block.get("steps"):
        raise SystemExit("error: the channel's command block has no steps (references/adapters.md)")
    cwd = os.environ.get(block.get("cwd_env", ""), "") if block.get("cwd_env") else ""
    return {"cwd": cwd or (f"<{block['cwd_env']}>" if block.get("cwd_env") else str(ctx.root)),
            "steps": [[fill(a, req, ctx) for a in step] for step in block["steps"]]}


def submit(wire: dict, req: dict, ctx) -> dict:
    (ctx.attempt / "work").mkdir(parents=True, exist_ok=True)
    log = ctx.attempt / "run.log"
    with open(log, "a", encoding="utf-8") as f:
        for step in wire["steps"]:
            f.write("$ " + " ".join(step) + "\n")
            f.flush()
            try:
                done = subprocess.run(step, cwd=wire["cwd"], stdout=f, stderr=subprocess.STDOUT)
            except OSError as e:
                raise ApiError(f"could not start {step[0]} in {wire['cwd']}: {e}", sent=False)
            if done.returncode:
                raise ApiError(f"step failed with exit code {done.returncode}: {' '.join(step[:4])} ... (see {log.name})")
    return {"task_id": "local"}


def poll(req: dict, ctx) -> dict:
    ok = (ctx.attempt / "output.mp4").exists()
    return {"state": DONE if ok else FAILED, "url": "", "detail": "finished" if ok else "the command wrote no output.mp4", "status": "local"}


def collect(req: dict, ctx, out) -> None:
    if not Path(out).exists():
        raise ApiError("the command wrote no output.mp4")
