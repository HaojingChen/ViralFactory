---
name: vf-study-notes
description: "手账知识笔记（ViralFactory 技能）：像翻一本手账，把方法讲得温柔又好记。点阵纸、荧光笔、拍立得相片和手写感字体，适合学习方法、效率技巧、生活小知识。 Makes a voice-over explainer video (9:16/3:4, MP4, about a minute) from a topic or the user's own script: a local TTS voice, real pictures, code-drawn shots and subtitles. Use it when the user asks for a 手账知识笔记 video, a video like its examples, or names this skill. Needs the ViralFactory runtime (vf)."
---

# 手账知识笔记 (study-notes) — a ViralFactory skill

像翻一本手账，把方法讲得温柔又好记。点阵纸、荧光笔、拍立得相片和手写感字体，适合学习方法、效率技巧、生活小知识。

## Make a video with it

The runtime is `vf`: `python3 <viralfactory>/scripts/vf.py`, where `<viralfactory>` is the
`viralfactory` skill (installed beside this one, or wherever `$VF_ROOT` points). If it is
missing, tell the user this skill needs ViralFactory installed; do not imitate it by hand.

1. Start: `vf new DIR --skill study-notes` with `--topic "…"` (you write the script) or
   `--script FILE` (the user's own words, kept word for word). `--ratio` one of
   9:16, 3:4; `--speaker` one of `vf voices`. Not installed? Pass this folder's path to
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

A warm, notebook-like explainer of one method or one piece of knowledge, ending with
something the viewer can do today. Tone: gentle, encouraging, second person (你).

Structure (9–14 lines):
1. A relatable pain (1 line): "背了就忘？" `cover` or `qa`.
2. The idea and where it comes from (1–2 lines): who found it, when (`split` with a
   picture, or `quote`).
3. How it works (3–5 lines): the core numbers on `chart` or `number`, the steps on `list`
   or `timeline`.
4. How to use it (2–4 lines): concrete steps (`list`), an example (`photo`, `split`).
5. Encouragement + call to action (1–2 lines): `cover` or `keyword`.

Rules:
- The method must be real and correctly attributed; give its numbers as the source gives
  them, rounded. Advice stays practical and safe; no medical claims.
- Pictures: real study or daily-life photos, or public-domain portraits of the people
  named; the paper style frames them as polaroids. Text-only shots are fine here, but
  not three in a row.
- Highlight the one word to remember in each title with **…** (it becomes a highlighter).

## Look and voice (already set by `vf new`)

- style `paper` (手账)
- voice Serena: 温柔亲切，像学姐在分享自己的笔记，语速适中
- subtitles at most 14 characters a line

## Examples

Finished scripts made with this skill: follow their rhythm and layouts, not their words.

- `examples/forgetting-curve.json` — 艾宾浩斯遗忘曲线 (8 shots)
- `examples/pomodoro.json` — 番茄工作法 (8 shots)
