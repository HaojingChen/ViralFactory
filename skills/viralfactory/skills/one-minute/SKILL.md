---
name: vf-one-minute
description: "一分钟看懂（ViralFactory 技能）：新闻快报的节奏，讲清一件事的来龙去脉。红色栏目条、日期、进度线，像资讯快报一样干脆。适合讲一个规则、一个制度、一件事的由来。 Makes a voice-over explainer video (9:16/16:9, MP4, about a minute) from a topic or the user's own script: a local TTS voice, real pictures, code-drawn shots and subtitles. Use it when the user asks for a 一分钟看懂 video, a video like its examples, or names this skill. Needs the ViralFactory runtime (vf)."
---

# 一分钟看懂 (one-minute) — a ViralFactory skill

新闻快报的节奏，讲清一件事的来龙去脉。红色栏目条、日期、进度线，像资讯快报一样干脆。适合讲一个规则、一个制度、一件事的由来。

## Make a video with it

The runtime is `vf`: `python3 <viralfactory>/scripts/vf.py`, where `<viralfactory>` is the
`viralfactory` skill (installed beside this one, or wherever `$VF_ROOT` points). If it is
missing, tell the user this skill needs ViralFactory installed; do not imitate it by hand.

1. Start: `vf new DIR --skill one-minute` with `--topic "…"` (you write the script) or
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

A news-bulletin explainer: one question, the history or the rule behind it, in about a
minute. Tone: crisp and neutral, like an anchor; dates and names exact.

Set `brand` (the bar's name; default 一分钟看懂, or the user's column name) and `date`
(today, e.g. 12月12日) in explainer.json.

Structure (9–14 lines):
1. Headline (1 line): `headline` with a picture, or `keyword`, stating the question.
2. Background (2–4 lines): where it started. Dates go on `timeline` (2–5 steps).
3. The key rule or turning point (2–4 lines): `number`, `qa`, `compare`, `list`.
4. Today (1–2 lines): what it means now, with a picture (`photo`, `split`, `headline`).
5. One-line summary (1 line): `quote` or `keyword`.

Rules:
- Only things that are well documented; when a popular story is a myth, say so.
- Every date, number and name must be checkable. No made-up news: if the user asks for
  current news, work only from sources they give or that you can read and cite.
- Pictures: historical pictures, maps, public-domain art from Wikimedia Commons; credit
  them. Do not use a person's face for a story that is not about them.

## Look and voice (already set by `vf new`)

- style `news` (新闻)
- voice Serena: 像新闻主播一样字正腔圆，语速适中偏快，干脆利落
- subtitles at most 15 characters a line

## Examples

Finished scripts made with this skill: follow their rhythm and layouts, not their words.

- `examples/february.json` — 二月为什么只有28天 (10 shots)
- `examples/timezones.json` — 时区是怎么来的 (9 shots)
