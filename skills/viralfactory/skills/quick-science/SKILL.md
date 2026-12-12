---
name: vf-quick-science
description: "冷知识科普（ViralFactory 技能）：一个问题，一分钟讲明白。抛出一个反常识的问题，用真实图片、关键数字和一句话结论讲透。适合动物、人体、生活里的为什么。 Makes a voice-over explainer video (9:16/16:9, MP4, about a minute) from a topic or the user's own script: a local TTS voice, real pictures, code-drawn shots and subtitles. Use it when the user asks for a 冷知识科普 video, a video like its examples, or names this skill. Needs the ViralFactory runtime (vf)."
---

# 冷知识科普 (quick-science) — a ViralFactory skill

一个问题，一分钟讲明白。抛出一个反常识的问题，用真实图片、关键数字和一句话结论讲透。适合动物、人体、生活里的为什么。

## Make a video with it

The runtime is `vf`: `python3 <viralfactory>/scripts/vf.py`, where `<viralfactory>` is the
`viralfactory` skill (installed beside this one, or wherever `$VF_ROOT` points). If it is
missing, tell the user this skill needs ViralFactory installed; do not imitate it by hand.

1. Start: `vf new DIR --skill quick-science` with `--topic "…"` (you write the script) or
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

One surprising question, answered in 40–70 seconds with real pictures and one or two
numbers. Tone: curious, a little playful, never sloppy with facts.

Structure (8–14 lines):
1. Hook (1 line): the question or the surprising claim. `cover` with a real picture of the
   subject, or `keyword` / `number` when the surprise is a word or a figure.
2. The answer in short (1 line): say the answer early; people stay for the why.
3. The why (4–8 lines): one idea per line. Show the thing (`photo`, `split`), put any
   figure on `number`, two things side by side on `compare`, steps on `list`.
4. A twist or a "by the way" (1–2 lines): a second surprising fact (`qa`, `number`).
5. Takeaway + call to action (1–2 lines): `cover` or `keyword`.

Rules:
- Facts must be right. Prefer well-established numbers; round them ("约 3 万", "17% 左右")
  and say "大约", "通常" where sources vary. No invented studies or quotes.
- Real subjects get real photos (`search_media.py`, Wikimedia Commons for animals,
  plants, places; credit CC pictures in the shot's `credit`). Never a generated picture of
  a real animal or object presented as a photo.
- At least half of the shots show a picture; no more than two text-only shots in a row.
- Titles on screen are 2–10 characters a row; highlight the one surprising word with **…**.

## Look and voice (already set by `vf new`)

- style `pop` (波普)
- voice Vivian: 语速稍快，带着好奇和惊喜，像在给朋友讲一个有趣的发现
- subtitles at most 14 characters a line

## Examples

Finished scripts made with this skill: follow their rhythm and layouts, not their words.

- `examples/honey.json` — 蜂蜜为什么放不坏 (9 shots)
- `examples/octopus.json` — 章鱼为什么有三颗心 (10 shots)
