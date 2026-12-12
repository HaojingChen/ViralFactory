---
name: vf-ranking
description: "排行盘点（ViralFactory 技能）：TOP 榜和从夯到拉，一个一个砸进去。撞色大字、贴纸和排名动画，倒数揭晓或按档位一个个砸进榜单。适合盘点、对比、谁最强。 Makes a voice-over explainer video (9:16/16:9, MP4, about a minute) from a topic or the user's own script: a local TTS voice, real pictures, code-drawn shots and subtitles. Use it when the user asks for a 排行盘点 video, a video like its examples, or names this skill. Needs the ViralFactory runtime (vf)."
---

# 排行盘点 (ranking) — a ViralFactory skill

TOP 榜和从夯到拉，一个一个砸进去。撞色大字、贴纸和排名动画，倒数揭晓或按档位一个个砸进榜单。适合盘点、对比、谁最强。

## Make a video with it

The runtime is `vf`: `python3 <viralfactory>/scripts/vf.py`, where `<viralfactory>` is the
`viralfactory` skill (installed beside this one, or wherever `$VF_ROOT` points). If it is
missing, tell the user this skill needs ViralFactory installed; do not imitate it by hand.

1. Start: `vf new DIR --skill ranking` with `--topic "…"` (you write the script) or
   `--script FILE` (the user's own words, kept word for word). `--ratio` one of
   9:16, 16:9; `--speaker` one of `vf voices`. Not installed? Pass this folder's path to
   `--skill` instead of the id.
2. Write `DIR/explainer.json` by the rules below and the explainer guide
   (`<viralfactory>/types/explainer/README.md`): one shot per spoken line, its layout, the
   words on screen and a picture search. Facts must be right.
3. Pictures: `vf pictures DIR`, look at `DIR/media/search/sheet.jpg`, then `vf pick DIR s01=2 …`.
4. Make it: `vf make DIR` → `DIR/final.mp4` (voice, render, subtitles, export; a few minutes).
   `vf open DIR` is the editor: preview, change any shot, chat, export again.

Nothing costs money; only picture searches leave the machine. Show the user the film and the
script shot by shot when done.

## How to write it

A ranking by one measurable standard, revealed one entry at a time. Two shapes:

- **TOP N** (3–7 entries): count down from the last place to No. 1. Each entry is a `rank`
  shot (`rank`, `title` = the name, `label` = its figure, `image`); the figure may also get
  a `number` shot. End with a `chart` of all entries.
- **Tier board (从夯到拉)**: every entry is a `tier` shot. `tiers` are the tier names (default
  夯 / 顶级 / 人上人 / NPC / 拉完了; S/A/B/C/D also fine). Each shot lists *all* entries placed so
  far in `items` [{label, image, tier}], the new one last: it lands this shot. Say the
  entry's figure in the line ("番石榴，每一百克 228 毫克，直接夯！").

Structure: hook with the standard and a teaser (`cover` / `keyword`) → the entries → a
summary (`chart` or the full board) → call to action.

Rules:
- One clear, measurable standard, and say where the numbers come from (in the line or the
  `credit`): e.g. "按平均直径", "每百克含量（美国农业部数据）".
- Every number must be right and comparable (same unit, same source).
- A picture for every entry (Wikimedia Commons for planets, mountains, animals, food).

## Look and voice (already set by `vf new`)

- style `bold` (撞色)
- voice Vivian: 热情有活力，像在主持盘点节目，揭晓时加重语气
- subtitles at most 13 characters a line

## Examples

Finished scripts made with this skill: follow their rhythm and layouts, not their words.

- `examples/planets.json` — 太阳系最大的五颗行星 (8 shots)
- `examples/vitamin-c.json` — 水果维C从夯到拉 (9 shots)
