"""Channel adapters: one module per wire protocol. See references/adapters.md.

An adapter turns a model-neutral request (gen/<window>/<attempt>/request.json) into
one service's own request, sends it, asks for its state and fetches the result:

    build(req, ctx)   -> the wire body (media already turned into data URIs, URLs or paths)
    submit(wire, req, ctx) -> {"task_id": "..."}        one call that may cost money
    poll(req, ctx)    -> {"state": "pending" | "done" | "failed", "url": "...", "detail": "..."}
    collect(req, ctx, out_path)                         save the result video

Adapters hold no model knowledge beyond the wire format: limits, labels and prices
live in the model cards.
"""
from __future__ import annotations

import importlib


def load(name: str):
    if not name or not name.replace("_", "").isalnum():
        raise SystemExit(f"error: bad adapter name {name!r}")
    try:
        return importlib.import_module(f"adapters.{name}")
    except ModuleNotFoundError:
        raise SystemExit(f"error: no adapter '{name}' in scripts/adapters/. To add one, copy _template.py (references/adapters.md).")
