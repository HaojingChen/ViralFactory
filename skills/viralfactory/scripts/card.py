#!/usr/bin/env python3
"""Decision cards: ask the user to decide something with several parts in the editor's chat.

  card.py new PROJECT_DIR CARD.json      check a card and show it (prints its id)
  card.py show PROJECT_DIR [ID]          one card with its decision (default: the newest)
  card.py list PROJECT_DIR               all cards and their state
  card.py decide PROJECT_DIR ID --action confirm|change [--values JSON] [--note TEXT]
                                         record a decision the user gave in words
  card.py models PROJECT_DIR [--strategy S] [--seconds N]
                                         the video-model choice as a card item, from models/*.json
  card.py ask PROJECT_DIR --question Q --option A --option B [--option …] [--why TEXT] [--no-free]
                                         one question with answers to click (and a box to write another);
                                         the click sends the answer as the user's chat message

A card is a JSON file (format: references/cards.md): a title, an intro, sections (cast,
shots, choices, options, gallery, storyboard, facts, text) and actions. `new` checks it first: every
picture must exist (pictures outside the project are copied into .editor/cards/assets/),
every shot must be in shots.json, every value must be one of its options. Only a card
that passes is shown. An options item {"id": "model", "kind": "select", "from": "models"}
is filled from the model cards (every model and channel the skill knows; those without
their key are shown but cannot be picked). An item with "replan": true that the user
changes is called out in the message: the plan was made for the old value. A newer card of the same kind replaces an open older one.
A storyboard with "edit": true lets the user change each shot's line, delete it, merge it with the next and ask
for another picture; the edits come back in the values and the decision's "edits", are listed in the message, and
make the decision a change (a 开始制作 with edits is held: status "changes", "held": true). explainer.py apply-plan
writes them into the film.

In the editor the user picks, ticks and clicks; the decision is written into the card
(.editor/cards/<id>.json, "decision") and sent to the agent as one chat message starting
with [卡片 <id> …]. A card is decided once: a second decision, or one made on an older
revision, is refused.

Python standard library only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path

CARDS = Path(".editor") / "cards"
TYPES = ("text", "facts", "gallery", "storyboard", "cast", "shots", "choices", "options", "ask")
ASK_MOST = 6     # answers on one question card; more is two questions
IMAGE_EXT = (".jpg", ".jpeg", ".png", ".webp", ".gif")
DEFAULT_ACTIONS = [{"id": "confirm", "label": "确认", "primary": True},
                   {"id": "change", "label": "要改", "note": True}]
SHOT_OPTIONS = [{"id": "replace", "label": "换"}, {"id": "keep", "label": "保留原片", "short": "保留"}]
STATUS = {"open": "待确认", "confirmed": "已确认", "changes": "要改", "superseded": "已过期"}


class CardError(Exception):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def card_dir(root: Path) -> Path:
    return root / CARDS


def load(root: Path, cid: str) -> dict:
    f = card_dir(root) / f"{cid}.json"
    if not f.exists():
        raise CardError(f"no card {cid}", 404)
    return json.loads(f.read_text(encoding="utf-8"))


def save(root: Path, card: dict) -> None:
    d = card_dir(root)
    d.mkdir(parents=True, exist_ok=True)
    tmp = d / f".{card['id']}.json.tmp"
    tmp.write_text(json.dumps(card, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, d / f"{card['id']}.json")


def all_cards(root: Path) -> list[dict]:
    out = []
    for f in sorted(card_dir(root).glob("c*.json")):
        try:
            out.append(json.loads(f.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            continue
    return out


# ---------------------------------------------------------------- checking a new card

def _image(root: Path, value, where: str, problems: list[str]) -> str | None:
    """A picture's path relative to the project; one outside it is copied into the cards' assets."""
    if not value:
        return None
    p = Path(value)
    p = p if p.is_absolute() else (root / p)
    p = p.resolve()
    if not p.is_file():
        problems.append(f"{where}: picture not found: {value}")
        return None
    if p.suffix.lower() not in IMAGE_EXT:
        problems.append(f"{where}: not a picture ({p.suffix}): {value}")
        return None
    try:
        return str(p.relative_to(root.resolve()))
    except ValueError:
        assets = card_dir(root) / "assets"
        assets.mkdir(parents=True, exist_ok=True)
        digest = hashlib.sha1(p.read_bytes()).hexdigest()[:10]
        dst = assets / f"{digest}{p.suffix.lower()}"
        if not dst.exists():
            shutil.copyfile(p, dst)
        return str(dst.relative_to(root))


# ---------------------------------------------------------------- the video-model choice

KIND_ZH = {"local": "本机", "official": "官方接口", "relay": "中转站"}
EVIDENCE_ZH = {"tested": "实测可用", "reported": "别人实测过，要先试跑一次",
               "docs": "只有文档，要先试跑一次", "unknown": "能力未知，要先试跑一次"}
STRATEGY_ZH = {"control": "深度图带动作", "edit": "直接改原片", "animate": "原片驱动角色图",
               "keyframes": "只给首尾帧", "refine": "在已有结果上精修"}
CURRENCY = {"USD": "$", "CNY": "¥", "RMB": "¥"}
SENT_ZH = {"control": "照片和深度图（不传原片）", "edit": "原片和照片", "animate": "原片和角色图",
           "keyframes": "照片和重画的首尾帧（不传原片）", "refine": "上一版结果和照片"}


def project_video(root: Path) -> dict:
    for name in ("viralfactory.json", "clipanyvideo.json"):
        f = root / name
        if f.exists():
            try:
                return json.loads(f.read_text(encoding="utf-8")).get("video") or {}
            except ValueError:
                return {}
    return {}


def planned_seconds(root: Path) -> float | None:
    f = root / "plan.json"
    if not f.exists():
        return None
    try:
        wins = json.loads(f.read_text(encoding="utf-8")).get("windows") or []
    except ValueError:
        return None
    total = 0.0
    for w in wins:
        c = w.get("computed") or {}
        total += float((c.get("request") or {}).get("seconds") or c.get("seconds") or 0)
    return total or None


def _price_zh(price: dict | None, seconds: float | None, local: bool = False) -> str:
    if local and (not isinstance(price, dict) or not price.get("per_output_s")):
        m = isinstance(price, dict) and price.get("minutes_per_request")
        return "不收费，用本机 GPU" + (f"，每次请求约 {m} 分钟" if m else "")
    if not isinstance(price, dict) or price.get("status") == "unknown" or price.get("per_output_s") is None:
        return "价格未知，先查价目表"
    per = float(price.get("per_output_s") or 0)
    if per == 0:
        m = price.get("minutes_per_request")
        return "不收费" + (f"，每次请求约 {m} 分钟 GPU" if m else "")
    sym = CURRENCY.get(price.get("currency", ""), price.get("currency", "") + " ")
    return f"约 {sym}{per:g}/秒" + (f"，本片约 {sym}{per * seconds:.0f}" if seconds else "")


def model_item(root: Path, strategy: str | None = None, seconds: float | None = None, base: dict | None = None) -> dict:
    """One `select` item offering every model and channel, one option per model and channel."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import models as MODELS  # noqa: E402  (same folder)
    current = project_video(root)
    seconds = seconds if seconds is not None else planned_seconds(root)
    rows = [r for r in MODELS.rows(root if (root / "models").is_dir() else None, strategy) if r["evidence"] != "avoid"]
    picked: dict[tuple, dict] = {}
    for r in rows:  # best evidence first; the project's own strategy wins for its model and channel
        key = (r["model"], r["channel"])
        mine = current.get("model") == r["model"] and current.get("channel") == r["channel"]
        if key not in picked or (mine and r["strategy"] == current.get("strategy")):
            picked[key] = r
    kinds: dict[tuple, int] = {}
    for r in picked.values():
        kinds[(r["model"], r["kind"])] = kinds.get((r["model"], r["kind"]), 0) + 1
    opts = []
    for r in sorted(picked.values(), key=lambda r: (not r["key_ok"], MODELS.RANK.get(r["evidence"], 3), r["model"], r["channel"])):
        label = f"{r['model_name']} · {KIND_ZH.get(r['kind'], r['kind'])}"
        if kinds[(r["model"], r["kind"])] > 1:
            label += f"（{r['channel']}）"
        local = r["kind"] == "local"
        where = "原片不出本机" if local else "会上传" + SENT_ZH.get(r["strategy"], "所需素材")
        o = {"id": f"{r['model']}/{r['channel']}/{r['strategy']}", "label": label,
             "text": " · ".join([EVIDENCE_ZH.get(r["evidence"], r["evidence"]),
                                 STRATEGY_ZH.get(r["strategy"], r["strategy"]), where,
                                 _price_zh(r["price"], seconds, local)])}
        if not r["key_ok"]:
            o.update(disabled=True, text=f"未配置 {r['key_env']} · " + o["text"])
        opts.append(o)
    item = {"id": "model", "label": "视频模型", "kind": "select", "replan": True,
            "hint": "换模型要按新模型重新规划和报价", **(base or {})}
    item.pop("from", None)
    item["options"] = opts
    ids = {o["id"]: o for o in opts}
    cur = f"{current.get('model')}/{current.get('channel')}/{current.get('strategy')}"
    if item.get("value") not in ids or ids[item["value"]].get("disabled"):
        item["value"] = cur if cur in ids and not ids[cur].get("disabled") else next(
            (o["id"] for o in opts if not o.get("disabled")), opts[0]["id"] if opts else None)
    return item


def check(root: Path, card: dict) -> list[str]:
    """Problems with a new card (fixes picture paths in place); empty when it can be shown."""
    problems: list[str] = []
    shots = set()
    if (root / "shots.json").exists():
        shots = {s["id"] for s in json.loads((root / "shots.json").read_text(encoding="utf-8"))["shots"]}
    if not str(card.get("title", "")).strip():
        problems.append("title: missing")
    sections = card.get("sections")
    if not isinstance(sections, list) or not sections:
        problems.append("sections: need at least one")
        sections = []
    seen = set()
    for n, sec in enumerate(sections, 1):
        sid, typ = sec.get("id") or f"s{n}", sec.get("type")
        sec["id"] = sid
        where = f"section {sid}"
        if sid in seen:
            problems.append(f"{where}: id used twice")
        seen.add(sid)
        if typ not in TYPES:
            problems.append(f"{where}: type must be one of {', '.join(TYPES)}")
            continue
        if typ == "text":
            if not str(sec.get("text", "")).strip():
                problems.append(f"{where}: text is empty")
            continue
        if typ == "ask":          # one question: its answers are clicked (the click is the decision), or written
            opts = sec.get("options") if isinstance(sec.get("options"), list) else []
            sec["free"] = sec.get("free", True) is not False
            if len(opts) < (1 if sec["free"] else 2) or len(opts) > ASK_MOST:
                problems.append(f"{where}: an ask has 2 to {ASK_MOST} options (1 when the user may also write an answer)")
            for k, o in enumerate(opts, 1):
                o["id"] = str(o.get("id") or k)
                if not str(o.get("label", "")).strip():
                    problems.append(f"{where} option {o['id']}: needs a label")
            if len({o["id"] for o in opts}) != len(opts):
                problems.append(f"{where}: option ids used twice")
            continue
        items = sec.get("items")
        if not isinstance(items, list) or not items:
            problems.append(f"{where}: needs items")
            continue
        ids = set()
        for k, it in enumerate(items, 1):
            iid = it.get("id") or (it.get("shot") if typ == "shots" else None) or f"i{k}"
            it["id"] = iid
            w = f"{where} item {iid}"
            if typ not in ("facts", "gallery", "storyboard"):
                if iid in ids:
                    problems.append(f"{w}: id used twice")
                ids.add(iid)
            for key in ("image", "original"):
                if key in it:
                    src = it[key]
                    it[key] = _image(root, src, w, problems)
                    if it[key] and it[key].startswith(str(CARDS)):
                        it[f"{key}Source"] = str(src)
            if typ == "facts":
                if "label" not in it or "value" not in it:
                    problems.append(f"{w}: needs label and value")
            elif typ in ("gallery", "storyboard"):
                if not it.get("image"):
                    problems.append(f"{w}: needs an image")
                if typ == "storyboard" and "edit" in sec and not isinstance(sec["edit"], bool):
                    problems.append(f"{where}: edit is true or false (true: the user can change, delete and merge shots)")
            elif typ == "cast":
                choices = it.get("choices") or []
                if not choices:
                    problems.append(f"{w}: needs choices (the pictures the user can pick)")
                cids = set()
                for c in choices:
                    src = c.get("image")
                    c["image"] = _image(root, src, f"{w} choice {c.get('id')}", problems)
                    if c["image"] and c["image"].startswith(str(CARDS)):
                        c["source"] = str(src)
                    if not c.get("id"):
                        problems.append(f"{w}: a choice has no id")
                    cids.add(c.get("id"))
                if it.get("value") not in cids:
                    problems.append(f"{w}: value must be one of its choices ({', '.join(map(str, cids))})")
            elif typ in ("shots", "choices"):
                if typ == "shots" and it.get("shot") and shots and it["shot"] not in shots:
                    problems.append(f"{w}: shot {it['shot']} is not in shots.json")
                opts = it.get("options") or sec.get("options") or (SHOT_OPTIONS if typ == "shots" else None)
                if not opts:
                    problems.append(f"{w}: needs options (here or on the section)")
                    continue
                if typ == "shots" and not sec.get("options"):
                    sec["options"] = SHOT_OPTIONS
                if it.get("value") not in {o["id"] for o in opts}:
                    problems.append(f"{w}: value must be one of {', '.join(o['id'] for o in opts)}")
            elif typ == "options":
                if it.get("from") == "models":
                    it.update(model_item(root, it.get("strategy"), None, it))
                kind = it.get("kind", "toggle")
                it["kind"] = kind
                if kind == "toggle" and not isinstance(it.get("value"), bool):
                    problems.append(f"{w}: a toggle's value is true or false")
                elif kind == "select" and it.get("value") not in {o["id"] for o in it.get("options") or [] if not o.get("disabled")}:
                    problems.append(f"{w}: value must be one of its options that can be picked")
                elif kind == "text" and not isinstance(it.get("value", ""), str):
                    problems.append(f"{w}: a text value is a string")
                elif kind not in ("toggle", "select", "text"):
                    problems.append(f"{w}: kind must be toggle, select or text")
    acts = card.get("actions") or DEFAULT_ACTIONS
    if not any(a.get("id") == "confirm" for a in acts):
        problems.append("actions: need one with id confirm")
    card["actions"] = acts
    return problems


def new(root: Path, card: dict) -> dict:
    problems = check(root, card)
    if problems:
        raise CardError("the card was not shown:\n  " + "\n  ".join(problems))
    existing = all_cards(root)
    n = max((int(c["id"][1:]) for c in existing if c.get("id", "c")[1:].isdigit()), default=0) + 1
    card.update(id=f"c{n:03d}", kind=card.get("kind") or "plan", revision=1, status="open",
                createdAt=now(), created=time.time(), decision=None)
    for old in existing:
        if old.get("status") == "open" and old.get("kind") == card["kind"]:
            old.update(status="superseded", supersededBy=card["id"])
            save(root, old)
    save(root, card)
    return card


# ---------------------------------------------------------------- deciding

def defaults(card: dict) -> dict:
    vals = {}
    for sec in card.get("sections", []):
        if sec.get("type") in ("cast", "shots", "choices", "options"):
            vals[sec["id"]] = {it["id"]: it.get("value") for it in sec["items"]}
        elif sec.get("type") == "ask":
            vals[sec["id"]] = {"choice": None, "text": ""}
        elif sec.get("type") == "storyboard" and sec.get("edit"):
            vals[sec["id"]] = {}          # the user's edits, by shot: {"s05": {"line": "…"}, "s07": {"drop": true}}
    return vals


EDIT_KEYS = {"line", "drop", "merge", "picture"}


def board_edits(sec: dict, got) -> dict:
    """The user's edits on an editable storyboard, checked and cleaned: per shot id, any of line (the new words),
    drop (true), merge (true: with the next shot) and picture (a note for its picture). Unchanged lines are left out."""
    if not isinstance(got, dict):
        raise CardError(f"{sec['id']}: edits are {{shot: {{line, drop, merge, picture}}}}")
    items = sec.get("items") or []
    ids = [it["id"] for it in items]
    clean = {}
    for iid, e in got.items():
        if iid not in ids:
            raise CardError(f"{sec['id']}: no shot {iid}")
        it = items[ids.index(iid)]
        name = (it.get("label") or iid).split(" · ")[0]
        if not isinstance(e, dict) or set(e) - EDIT_KEYS:
            raise CardError(f"{sec['id']}.{iid}: an edit has only {', '.join(sorted(EDIT_KEYS))}")
        c = {}
        if e.get("drop") is True:
            c["drop"] = True
        if "line" in e and not c.get("drop"):
            if not isinstance(e["line"], str):
                raise CardError(f"{sec['id']}.{iid}: line is text")
            ln = re.sub(r"\s+", " ", e["line"]).strip()
            if not ln:
                raise CardError(f"第 {name} 镜的台词是空的：不要这一镜就点「删掉」")
            if ln != str(it.get("text") or "").strip():
                c["line"] = ln[:400]
        if e.get("merge") is True and not c.get("drop"):
            if iid == ids[-1]:
                raise CardError(f"第 {name} 镜是最后一镜，后面没有镜头可以合并")
            c["merge"] = True
        pic = e.get("picture")
        if isinstance(pic, str) and pic.strip():
            c["picture"] = pic.strip()[:200]
        elif pic not in (None, "", False):
            raise CardError(f"{sec['id']}.{iid}: picture is a note in words")
        if c:
            clean[iid] = c
    for iid, c in clean.items():
        nxt = ids[ids.index(iid) + 1] if c.get("merge") else None
        if nxt and clean.get(nxt, {}).get("drop"):
            name = (items[ids.index(iid)].get("label") or iid).split(" · ")[0]
            raise CardError(f"第 {name} 镜要和下一镜合并，可下一镜删掉了：二选一")
    return {iid: clean[iid] for iid in ids if iid in clean}


def answer(card: dict) -> str:
    """An ask card's answer in words: the answer clicked, what the user wrote, or both."""
    d = card.get("decision") or {}
    parts = []
    for sec in card.get("sections", []):
        if sec.get("type") == "ask":
            v = (d.get("values") or {}).get(sec["id"]) or {}
            if v.get("choice"):
                parts.append(_label(sec.get("options"), v["choice"]))
            if v.get("text"):
                parts.append(v["text"])
    return "；".join(parts)


def ask_card(question: str, options: list[str], why: str = "", free: bool = True) -> dict:
    """A one-question card: each option "label" or "label | a line under it"."""
    opts = []
    for k, o in enumerate(options, 1):
        label, _, text = str(o).partition("|")
        opts.append({"id": str(k), "label": label.strip(), **({"text": text.strip()} if text.strip() else {})})
    return {"kind": "ask", "title": question.strip(), **({"intro": why.strip()} if why.strip() else {}),
            "sections": [{"id": "answer", "type": "ask", "options": opts, "free": free}],
            "actions": [{"id": "confirm", "label": "回答", "primary": True}]}


def decide(root: Path, cid: str, action: str, values: dict | None, note: str = "", by: str = "card",
           revision: int | None = None) -> dict:
    card = load(root, cid)
    if card.get("status") != "open":
        raise CardError(f"card {cid} is {STATUS.get(card.get('status'), card.get('status'))}; it can be decided only once", 409)
    if revision is not None and int(revision) != int(card.get("revision", 1)):
        raise CardError(f"card {cid} changed since it was shown (revision {card.get('revision')})", 409)
    act = next((a for a in card.get("actions", []) if a.get("id") == action), None)
    if not act:
        raise CardError(f"card {cid} has no action {action}")
    if act.get("note") and action != "confirm" and not str(note or "").strip():
        raise CardError("say what should change")
    vals = defaults(card)
    edits = []
    for sec in card.get("sections", []):
        got = (values or {}).get(sec["id"]) or {}
        if sec.get("type") == "storyboard":      # an editable board: the user's edits on its shots
            if sec.get("edit"):
                vals[sec["id"]] = board_edits(sec, got)
                edits += [{"section": sec["id"], "id": it["id"], "label": it.get("label") or it["id"],
                           **({"old": it.get("text", "")} if "line" in vals[sec["id"]][it["id"]] else {}), **vals[sec["id"]][it["id"]]}
                          for it in sec["items"] if it["id"] in vals[sec["id"]]]
            continue
        if sec.get("type") == "ask" and action == "confirm":
            choice, text = got.get("choice"), str(got.get("text") or "").strip()
            if choice not in {o["id"] for o in sec.get("options") or []}:
                choice = None
            if not (choice or (sec.get("free", True) and text)):
                raise CardError("pick an answer" + (" or write one" if sec.get("free", True) else ""))
            vals[sec["id"]] = {"choice": choice, "text": text[:1000]}
            continue
        for it in sec.get("items", []):
            if it["id"] not in got:
                continue
            v = got[it["id"]]
            typ = sec["type"]
            if typ == "cast":
                ok = v in {c["id"] for c in it["choices"]}
                if not ok and isinstance(v, str) and v.startswith("uploads/") and (root / v).is_file():
                    it["choices"].append({"id": v, "label": Path(v).name, "image": v, "uploaded": True})
                    ok = True
            elif typ in ("shots", "choices"):
                ok = v in {o["id"] for o in (it.get("options") or sec.get("options") or [])}
            else:
                kind = it.get("kind", "toggle")
                ok = (isinstance(v, bool) if kind == "toggle" else
                      v in {o["id"] for o in it.get("options") or [] if not o.get("disabled")} if kind == "select"
                      else isinstance(v, str))
            if not ok:
                off = next((o for o in it.get("options") or [] if o["id"] == v and o.get("disabled")), None)
                if off:
                    raise CardError(f"{sec['id']}.{it['id']}: {v!r} cannot be picked ({off.get('text', '').split(' · ')[0]})")
                raise CardError(f"{sec['id']}.{it['id']}: {v!r} is not one of its options")
            vals[sec["id"]][it["id"]] = v
    replan = [f"{sec['id']}.{it['id']}" for sec in card.get("sections", []) if sec.get("type") == "options"
              for it in sec.get("items", []) if it.get("replan") and vals[sec["id"]].get(it["id"]) != it.get("value")]
    if act.get("edits") and not edits:
        raise CardError("分镜上还没有修改；满意就点「开始制作」")
    # a start with edits on the board is not a yes to the old plan: it is held as a change (the edits first)
    card["status"] = "confirmed" if action == "confirm" and not edits else "changes"
    card["decision"] = {"action": action, "label": act.get("label", action), "values": vals,
                        "note": str(note or "").strip(), "by": by, "at": now()}
    if replan:
        card["decision"]["replan"] = replan
    if edits:
        card["decision"]["edits"] = edits
        if action == "confirm":
            card["decision"]["held"] = True
    save(root, card)
    return card


def _label(opts, v):
    return next((o.get("label", o["id"]) for o in opts or [] if o["id"] == v), v)


def message(card: dict, root: Path | None = None) -> str:
    """The decision as one chat message for the agent (in the user's language)."""
    d = card["decision"]
    lines = [f"[卡片 {card['id']}「{card['title']}」· {d['label']}]"]
    if card.get("kind") == "ask":       # the answer, as if the user had typed it
        return "\n".join(lines + [answer(card)])
    for sec in card.get("sections", []):
        typ, vals = sec["type"], d["values"].get(sec["id"], {})
        title = re.sub(r"（.*?）|\(.*?\)", "", sec.get("title") or sec["id"]).strip()
        if typ == "cast":
            parts = []
            for it in sec["items"]:
                c = next((c for c in it["choices"] if c["id"] == vals.get(it["id"])), None)
                pic = c and (c.get("source") or c.get("image"))
                parts.append(f"{it.get('label', it['id'])} → {(c or {}).get('label') or vals.get(it['id'])}"
                             + (f"（{pic}）" if pic else ""))
            lines.append(f"{title}：" + "；".join(parts))
        elif typ in ("shots", "choices"):
            opts = sec.get("options")
            groups: dict[str, list[str]] = {}
            for it in sec["items"]:
                groups.setdefault(_label(it.get("options") or opts, vals.get(it["id"])), []).append(it.get("label", it["id"]))
            if typ == "shots":
                # The largest group by count only, the exceptions by name.
                big = max(groups, key=lambda k: len(groups[k]))
                rest = [f"{k} {len(v)}：{'、'.join(v)}" for k, v in groups.items() if k != big]
                lines.append(f"{title}：" + (f"全部{big}（{len(groups[big])} 镜）" if not rest
                                            else f"{big} {len(groups[big])} 镜；" + "；".join(rest)))
            else:
                lines.append(f"{title}：" + "；".join(f"{k} {len(v)}：{'、'.join(v)}" for k, v in groups.items()))
        elif typ == "options":
            parts = []
            for it in sec["items"]:
                v = vals.get(it["id"])
                if it.get("kind") == "toggle":
                    v = "是" if v else "否"
                elif it.get("kind") == "select":
                    v = _label(it.get("options"), v)
                elif not v:
                    continue
                parts.append(f"{it.get('label', it['id'])}：{v}")
            if parts:
                lines.append(f"{title}：" + "；".join(parts))
    if d.get("edits"):
        lines.append(f"分镜修改（{len(d['edits'])} 处）：")
        for e in d["edits"]:
            name = f"第 {str(e.get('label') or e['id']).split(' · ')[0]} 镜（{e['id']}）"
            if e.get("drop"):
                lines.append(f"- {name}：删掉")
                continue
            if "line" in e:
                lines.append(f"- {name}：台词「{e.get('old', '')}」改成「{e['line']}」")
            if e.get("merge"):
                lines.append(f"- {name}：和下一镜合并（留这一镜的画面）")
            if e.get("picture"):
                lines.append(f"- {name}：画面要改：{e['picture']}")
        if d.get("held"):
            lines.append("注意：用户点了「开始制作」，但分镜上还有没写进去的修改，所以这次不开始制作。")
        if card.get("kind") == "film-plan":
            where = str(root) if root else "DIR"
            lines.append(f"先运行 vf.py apply-plan {where} {card['id']}：改的台词、删掉和合并的镜头会写进 explainer.json，"
                         "画面要改的留在那一镜的 picture_note 里，由你重新找图或改画面。然后补好这几镜的 brief，"
                         "vf.py plan 出一张新的创作规划卡片，等用户确认；在那之前不要开始制作。")
        else:
            lines.append("按这些修改改好，再出一张新卡片，等用户确认。")
    if d.get("note"):
        lines.append(f"备注：{d['note']}")
    for ref in d.get("replan") or []:
        sid, iid = ref.split(".", 1)
        sec = next(x for x in card["sections"] if x["id"] == sid)
        it = next(x for x in sec["items"] if x["id"] == iid)
        def shown(v):
            if it.get("kind") == "select":
                return _label(it.get("options"), v)
            return ("是" if v else "否") if isinstance(v, bool) else v
        old_v, new_v = shown(it.get("value")), shown(d["values"][sid][iid])
        lines.append(f"注意：{it.get('label', iid)}从「{old_v}」改成了「{new_v}」，这次的计划和报价是按原来的做的。"
                     "先按新的重新规划、重新报价，再出一张新卡片；在那之前不要生成。")
    lines.append(f"完整决定在 {CARDS}/{card['id']}.json 的 decision 里。")
    return "\n".join(lines)


# ---------------------------------------------------------------- command line

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("new")
    a.add_argument("project_dir")
    a.add_argument("card", help="card JSON file, or - for standard input")
    b = sub.add_parser("show")
    b.add_argument("project_dir")
    b.add_argument("id", nargs="?")
    c = sub.add_parser("list")
    c.add_argument("project_dir")
    d = sub.add_parser("decide")
    d.add_argument("project_dir")
    d.add_argument("id")
    d.add_argument("--action", required=True)
    d.add_argument("--values", default="{}", help='JSON {section: {item: value}}; unnamed items keep the card\'s value')
    d.add_argument("--note", default="")
    e = sub.add_parser("models")
    e.add_argument("project_dir")
    e.add_argument("--strategy", help="only this strategy (control, edit, animate, keyframes, refine)")
    e.add_argument("--seconds", type=float, help="seconds to be generated, for the cost (default: from plan.json)")
    f = sub.add_parser("ask", help="one question with answers to click")
    f.add_argument("project_dir")
    f.add_argument("--question", required=True, help="one question, in the user's words (it is the card's title)")
    f.add_argument("--option", action="append", default=[], help='an answer: "label" or "label | a line under it"')
    f.add_argument("--why", default="", help="one sentence under the question: why you ask, what each answer leads to")
    f.add_argument("--no-free", action="store_true", help="no box to write another answer")
    args = p.parse_args()
    root = Path(args.project_dir).resolve()
    try:
        if args.cmd == "new":
            text = sys.stdin.read() if args.card == "-" else Path(args.card).read_text(encoding="utf-8")
            try:
                card = json.loads(text)
            except ValueError as e:
                raise CardError(f"the card is not JSON: {e}")
            card = new(root, card)
            print(f"card {card['id']} is shown in the editor's chat: {card['title']}\n"
                  f"End your turn now; the decision arrives as a message starting with [卡片 {card['id']} …].")
        elif args.cmd == "show":
            cards = all_cards(root)
            card = load(root, args.id) if args.id else (cards[-1] if cards else None)
            if not card:
                sys.exit("no cards")
            print(json.dumps(card, ensure_ascii=False, indent=1))
        elif args.cmd == "models":
            print(json.dumps(model_item(root, args.strategy, args.seconds), ensure_ascii=False, indent=1))
        elif args.cmd == "ask":
            card = new(root, ask_card(args.question, args.option, args.why, not args.no_free))
            print(f"card {card['id']} asks in the editor's chat: {card['title']}\n"
                  f"End your turn now; the answer arrives as a message starting with [卡片 {card['id']} …].")
        elif args.cmd == "list":
            for card in all_cards(root):
                d = card.get("decision") or {}
                print(f"{card['id']}  {STATUS.get(card['status'], card['status']):4}  {card.get('kind', ''):12} "
                      f"{card['title']}" + (f"  — {d.get('label')} {d.get('at')}" if d else ""))
        else:
            try:
                values = json.loads(args.values)
            except ValueError as e:
                raise CardError(f"--values is not JSON: {e}")
            card = decide(root, args.id, args.action, values, args.note, by="chat")
            print(message(card, root))
    except CardError as e:
        sys.exit(f"error: {e}")


if __name__ == "__main__":
    main()
