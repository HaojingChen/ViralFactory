---
name: vf-tech-decoded
description: "硬核科技拆解（ViralFactory 技能）：把一个技术拆开，看清里面的原理。黑底网格、霓虹光和数据图表，讲清一项技术是怎么工作的。适合芯片、AI、互联网、日常科技。 Makes a voice-over explainer video (9:16/16:9, MP4, about a minute) from a topic or the user's own script: a local TTS voice, real pictures, code-drawn shots and subtitles. Use it when the user asks for a 硬核科技拆解 video, a video like its examples, or names this skill. Needs the ViralFactory runtime (vf)."
---

# 硬核科技拆解 (tech-decoded) — a ViralFactory skill

把一个技术拆开，看清里面的原理。黑底网格、霓虹光和数据图表，讲清一项技术是怎么工作的。适合芯片、AI、互联网、日常科技。

## Make a video with it

The runtime is `vf`: `python3 <viralfactory>/scripts/vf.py`, where `<viralfactory>` is the
`viralfactory` skill (installed beside this one, or wherever `$VF_ROOT` points). If it is
missing, tell the user this skill needs ViralFactory installed; do not imitate it by hand.

1. Start: `vf new DIR --skill tech-decoded` with `--topic "…"` (you write the script) or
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

Open up one piece of technology and show the mechanism, with numbers and a short history.
Tone: confident and fast, geeky but plain; every term explained in the same breath.

Structure (10–15 lines):
1. Hook (1 line): an everyday scene or a big number (`keyword`, `number`, `cover`).
2. The one-sentence principle (1 line): `quote` or `qa`.
3. The mechanism (4–6 lines): parts on `list` / `grid`, before/after on `compare`,
   sizes and speeds on `chart` / `number`.
4. History (1–2 lines): `timeline` with 3–5 dated steps.
5. Why it matters / what's next (1–2 lines) and the takeaway (`keyword`).

Rules:
- Specs, dates and inventors must be right; say "约" for rounded figures; name a product
  only when the fact is about it.
- Pictures: real hardware and diagrams from Wikimedia Commons (credit them), or code-drawn
  layouts (`chart`, `compare`, `timeline`) — this style looks best with few photos.
- 16:9 works well for this template (desktop and Bilibili viewers).

## Look and voice (already set by `vf new`)

- style `neon` (霓虹)
- voice Dylan: 年轻男声，语速稍快，干脆利落，带一点极客的兴奋
- subtitles at most 15 characters a line

## Examples

Finished scripts made with this skill: follow their rhythm and layouts, not their words.

- `examples/gpu.json` — AI 为什么离不开显卡 (8 shots)
- `examples/qrcode.json` — 二维码是怎么工作的 (9 shots)
