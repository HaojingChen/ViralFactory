"""Shared pieces for channel adapters (stdlib only)."""
from __future__ import annotations

import base64
import json
import mimetypes
import os
import shutil
import ssl
import urllib.error
import urllib.request
import uuid
from pathlib import Path

PENDING, DONE, FAILED = "pending", "done", "failed"


class ApiError(Exception):
    """The service answered with an error. `sent` is False when nothing reached it."""

    def __init__(self, message: str, status: int | None = None, body: str = "", sent: bool = True):
        super().__init__(message)
        self.status, self.body, self.sent = status, body, sent


class Unknown(Exception):
    """The request went out and no answer came back: it may or may not have been accepted."""


def mime(path: str | Path) -> str:
    kind = mimetypes.guess_type(str(path))[0]
    return kind or {".mp4": "video/mp4", ".mov": "video/quicktime", ".webp": "image/webp"}.get(Path(path).suffix.lower(), "application/octet-stream")


def elide(obj, keep: int = 48):
    """A copy that is safe to print and store: long data URIs are shortened, nothing else changes."""
    if isinstance(obj, dict):
        return {k: elide(v, keep) for k, v in obj.items()}
    if isinstance(obj, list):
        return [elide(v, keep) for v in obj]
    if isinstance(obj, str) and obj.startswith("data:") and len(obj) > keep + 40:
        head = obj[:obj.index(",") + 1]
        return f"{head}<{len(obj) - len(head)} base64 characters>"
    return obj


def http(method: str, url: str, body: bytes | None = None, headers: dict | None = None, timeout: float = 60) -> tuple[int, bytes]:
    req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ssl.create_default_context()) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        text = e.read().decode("utf-8", "replace")
        raise ApiError(f"HTTP {e.code} from {url.split('?')[0]}: {text[:2000]}", e.code, text)
    except (urllib.error.URLError, ConnectionError) as e:
        reason = getattr(e, "reason", e)
        if isinstance(reason, (TimeoutError,)) or "timed out" in str(reason):
            raise Unknown(f"no answer from {url.split('?')[0]} within {timeout:g} s")
        raise ApiError(f"could not reach {url.split('?')[0]}: {reason}", sent=False)
    except TimeoutError:
        raise Unknown(f"no answer from {url.split('?')[0]} within {timeout:g} s")


def http_json(method: str, url: str, body: dict | None = None, headers: dict | None = None, timeout: float = 60) -> dict:
    h = {"Accept": "application/json", **(headers or {})}
    data = None
    if body is not None:
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        h["Content-Type"] = "application/json"
    status, raw = http(method, url, data, h, timeout)
    try:
        return json.loads(raw.decode("utf-8")) if raw else {}
    except json.JSONDecodeError:
        raise ApiError(f"{url.split('?')[0]} answered {status} with something that is not JSON: {raw[:300]!r}", status, raw.decode("utf-8", "replace"))


def multipart(fields: dict, file_field: str, path: Path, filename: str | None = None) -> tuple[bytes, str]:
    boundary = uuid.uuid4().hex
    parts = []
    for k, v in fields.items():
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{file_field}"; filename="{filename or path.name}"\r\n'
                 f'Content-Type: {mime(path)}\r\n\r\n'.encode() + path.read_bytes() + b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def download(url: str, out: Path, headers: dict | None = None, timeout: float = 600) -> None:
    """Fetch a result. The API key is not sent unless the caller passes it on purpose."""
    req = urllib.request.Request(url, headers=headers or {})
    tmp = out.with_suffix(out.suffix + ".part")
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ssl.create_default_context()) as r, open(tmp, "wb") as f:
            shutil.copyfileobj(r, f)
    except urllib.error.HTTPError as e:
        raise ApiError(f"HTTP {e.code} while downloading the result", e.code, e.read().decode("utf-8", "replace"))
    except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
        raise ApiError(f"could not download the result: {getattr(e, 'reason', e)}", sent=False)
    tmp.replace(out)


class Ctx:
    """What an adapter may know: the project, the attempt folder, the channel and the key."""

    def __init__(self, root: Path, attempt: Path, channel: dict, dry: bool = False):
        self.root, self.attempt, self.channel, self.dry = Path(root), Path(attempt), channel, dry
        self.uploader = None   # an adapter may set this: callable(Path) -> str
        self.warnings: list[str] = []

    def key(self) -> str:
        env = self.channel.get("key_env")
        if not env:
            return ""
        value = os.environ.get(env, "")
        if not value and not self.dry:
            raise SystemExit(f"error: {env} is not set. Put the key in the environment (never in a file) and run again.")
        return value or "<key>"

    def endpoint(self) -> str:
        env = self.channel.get("endpoint_env")
        return (os.environ.get(env) if env and os.environ.get(env) else self.channel.get("endpoint", "")).rstrip("/")

    def prompt(self, req: dict) -> str:
        p = req.get("prompt")
        return (self.root / p).read_text(encoding="utf-8").strip() if p else ""

    def limit(self, name: str, default):
        return (self.channel.get("limits") or {}).get(name, default)

    def media(self, req: dict, inp: dict) -> str:
        """The string that stands for one input on the wire, by the channel's transport for its kind."""
        how = (self.channel.get("media") or {}).get(inp["kind"], "inline")
        path = self.root / (inp.get("sent") or inp["path"])
        locator = (req.get("locators") or {}).get(inp.get("sent_sha256") or inp["sha256"])
        if locator:
            return locator
        if how == "path":
            return str(path)
        if how == "url" and self.dry:
            self.warnings.append(f"{inp.get('sent') or inp['path']} needs a hosted address on this channel: "
                                 "run.py locator REQUEST FILE URL (hosting is an upload, so it must be inside the agreement)")
            return f"<hosted address needed for {inp.get('sent') or inp['path']}>"
        if how == "url":
            raise SystemExit(
                f"error: this channel takes a {inp['kind']} only as a hosted address, and {inp.get('sent') or inp['path']} has none.\n"
                "Host the file where the service can fetch it (the user's own bucket or the service's upload space), then\n"
                f"  run.py locator {req['window']}/{req['attempt']} {inp.get('sent') or inp['path']} https://...\n"
                "Hosting a file is an upload: it must be inside the agreement.")
        size = path.stat().st_size
        cap = self.limit("inline_mib", None)
        if how == "upload" or (cap and size > cap * 1024 * 1024 * 0.74):
            if self.uploader is None:
                raise SystemExit(f"error: {path.name} is {size / 1048576:.1f} MiB, too large to send inline on this channel, "
                                 "and the adapter has no upload. Add a hosted address to the request's locators.")
            return f"<uploaded {path.name}>" if self.dry else self.uploader(path)
        if self.dry:
            return f"data:{mime(path)};base64,<{size} bytes of {inp.get('sent') or inp['path']}>"
        return f"data:{mime(path)};base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def auth(ctx: Ctx) -> dict:
    return {"Authorization": f"Bearer {ctx.key()}"}


def body_size_check(wire: dict, ctx: Ctx) -> None:
    cap = ctx.limit("body_mib", None)
    if cap and not ctx.dry:
        size = len(json.dumps(wire, ensure_ascii=False).encode("utf-8"))
        if size > cap * 1024 * 1024:
            raise SystemExit(f"error: the request body is {size / 1048576:.1f} MiB, over this channel's {cap} MiB. "
                             "Host the largest inputs and add their addresses to the request's locators.")


def by_slot(req: dict, *slots: str) -> list[dict]:
    return [i for i in req["inputs"] if i["slot"] in slots]


def whole_seconds(req: dict) -> int:
    return int(round(req["length"]["seconds"]))
