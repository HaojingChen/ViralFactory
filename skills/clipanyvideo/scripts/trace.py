#!/usr/bin/env python3
"""Append-only run log for one ClipAnyVideo project.

  trace.py init "<one line about this job>"
  trace.py decision KEY VALUE "WHY" [--stage S2_shots]
  trace.py note "TEXT" [--stage S7_review]
  trace.py artifact PATH [PATH ...] --stage S3_sheets
  trace.py run S6_generate -- COMMAND ...
  trace.py finish ok|partial|fail
  trace.py status

Everything goes to .trace/ in the project root (the folder that holds
clipanyvideo.json; found from the current directory upward). Artifacts are
recorded by path, size and SHA-256 rather than copied, because videos are
large and the project never overwrites a version anyway.

Stages, used by build_replay.py to group the record:
  S1_input  S2_shots  S3_sheets  S4_guides  S5_confirm  S6_generate  S7_review  S8_final
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

STAGES = ["S1_input", "S2_shots", "S3_sheets", "S4_guides",
          "S5_confirm", "S6_generate", "S7_review", "S8_final"]


def project_root() -> Path:
    here = Path.cwd().resolve()
    for d in [here, *here.parents]:
        if (d / "clipanyvideo.json").exists():
            return d
    sys.exit("trace: no clipanyvideo.json here or above; run init_project.py first")


def now() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def check_stage(stage: str | None) -> str:
    if stage and stage not in STAGES:
        sys.exit(f"trace: unknown stage {stage}; use one of {', '.join(STAGES)}")
    return stage or ""


def append(root: Path, event: dict) -> None:
    events = root / ".trace" / "events.jsonl"
    if not events.exists():
        sys.exit("trace: no active trace; run trace.py init first")
    seq = sum(1 for _ in events.open(encoding="utf-8")) + 1
    with events.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"seq": seq, "ts": now(), **event}, ensure_ascii=False) + "\n")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("init"); a.add_argument("label", nargs="?", default="")
    a = sub.add_parser("decision"); a.add_argument("key"); a.add_argument("value"); a.add_argument("why")
    a.add_argument("--stage")
    a = sub.add_parser("note"); a.add_argument("text"); a.add_argument("--stage")
    a = sub.add_parser("artifact"); a.add_argument("paths", nargs="+"); a.add_argument("--stage", required=True)
    a = sub.add_parser("run"); a.add_argument("stage"); a.add_argument("command", nargs=argparse.REMAINDER)
    a = sub.add_parser("finish"); a.add_argument("status", nargs="?", default="ok", choices=["ok", "partial", "fail"])
    sub.add_parser("status")
    args = p.parse_args()

    root = project_root()
    tdir = root / ".trace"

    if args.cmd == "init":
        (tdir / "steps").mkdir(parents=True, exist_ok=True)
        (tdir / "events.jsonl").write_text("", encoding="utf-8")
        (tdir / "manifest.json").write_text(json.dumps({
            "schema": "clipanyvideo-trace/v1", "run_id": dt.datetime.now().strftime("%Y%m%d-%H%M%S"),
            "created_at": now(), "label": args.label, "status": "running"}, ensure_ascii=False, indent=2),
            encoding="utf-8")
        append(root, {"type": "run_start", "label": args.label})
        print(tdir)

    elif args.cmd == "decision":
        if not args.why.strip():
            sys.exit("trace: a decision needs a reason")
        append(root, {"type": "decision", "stage": check_stage(args.stage), "key": args.key,
                      "value": args.value, "why": args.why})

    elif args.cmd == "note":
        append(root, {"type": "note", "stage": check_stage(args.stage), "text": args.text})

    elif args.cmd == "artifact":
        stage = check_stage(args.stage)
        for raw in args.paths:
            path = Path(raw).resolve()
            if not path.exists():
                sys.exit(f"trace: no such path: {raw}")
            try:
                rel = path.relative_to(root).as_posix()
            except ValueError:
                sys.exit(f"trace: {raw} is outside the project; copy it in first")
            files = [path] if path.is_file() else sorted(q for q in path.rglob("*") if q.is_file())
            for f in files:
                append(root, {"type": "artifact", "stage": stage, "path": f.relative_to(root).as_posix(),
                              "bytes": f.stat().st_size, "sha256": sha256(f)})
            if path.is_dir():
                print(f"{rel}/ ({len(files)} files)")

    elif args.cmd == "run":
        stage = check_stage(args.stage)
        cmd = args.command[1:] if args.command[:1] == ["--"] else args.command
        if not cmd:
            sys.exit("trace: no command given")
        sdir = tdir / "steps" / stage
        sdir.mkdir(parents=True, exist_ok=True)
        stem = f"exec-{len(list(sdir.glob('exec-*.json'))) + 1:02d}"
        append(root, {"type": "exec_start", "stage": stage, "label": stem, "command": " ".join(cmd)})
        t0 = time.time()
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        (sdir / f"{stem}.stdout").write_text(proc.stdout, encoding="utf-8")
        (sdir / f"{stem}.stderr").write_text(proc.stderr, encoding="utf-8")
        took = round(time.time() - t0, 1)
        (sdir / f"{stem}.json").write_text(json.dumps({"command": cmd, "exit_code": proc.returncode,
                                                       "duration_s": took}, indent=2), encoding="utf-8")
        append(root, {"type": "exec_done", "stage": stage, "label": stem,
                      "exit_code": proc.returncode, "duration_s": took})
        sys.stdout.write(proc.stdout)
        sys.stderr.write(proc.stderr)
        sys.exit(proc.returncode)

    elif args.cmd == "finish":
        append(root, {"type": "run_finish", "status": args.status})
        m = json.loads((tdir / "manifest.json").read_text(encoding="utf-8"))
        m.update(status=args.status, finished_at=now())
        (tdir / "manifest.json").write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf-8")
        print(tdir)

    elif args.cmd == "status":
        events = [json.loads(l) for l in (tdir / "events.jsonl").open(encoding="utf-8") if l.strip()]
        for s in STAGES:
            n = sum(1 for e in events if e.get("stage") == s)
            print(f"{s:12} {n} events")


if __name__ == "__main__":
    main()
