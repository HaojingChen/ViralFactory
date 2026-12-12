---
name: vf-history-story
description: "人文历史解说（ViralFactory 技能）：电影感的旁白，讲一段历史或一个地方的故事。黑边银幕、胶片颗粒、衬线字和低沉旁白，用老照片和文物讲一个人、一处古迹、一段往事。 Makes a voice-over explainer video (9:16/16:9, MP4, about a minute) from a topic or the user's own script: a local TTS voice, real pictures, code-drawn shots and subtitles. Use it when the user asks for a 人文历史解说 video, a video like its examples, or names this skill. Needs the ViralFactory runtime (vf)."
---

# 人文历史解说 (history-story) — a ViralFactory skill

电影感的旁白，讲一段历史或一个地方的故事。黑边银幕、胶片颗粒、衬线字和低沉旁白，用老照片和文物讲一个人、一处古迹、一段往事。

## Make a video with it

The runtime is `vf`: `python3 <viralfactory>/scripts/vf.py`, where `<viralfactory>` is the
`viralfactory` skill (installed beside this one, or wherever `$VF_ROOT` points). If it is
missing, tell the user this skill needs ViralFactory installed; do not imitate it by hand.

1. Start: `vf new DIR --skill history-story` with `--topic "…"` (you write the script) or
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

A documentary-style story: a place, a person or an event, told with old pictures and a
slow narrator. Tone: calm, vivid, respectful; history over legend.

Structure (10–16 lines):
1. Cold open (1–2 lines): a scene or a striking number (`photo` full screen, `number`).
2. Title card (1 line): `cover` with the subject's name.
3. The story in order (5–9 lines): mostly full-screen `photo` with slow `motion`; dates
   on `timeline`; a saying from the period on `quote` (only real, sourced quotes).
4. What remains today (1–2 lines): a present-day picture (`split`, `photo`).
5. Closing thought (1 line): `quote` or `cover`.

Rules:
- Historical facts as the sources state them; where historians disagree (sizes of fleets,
  dates of legends), say "据史书记载" or "学界仍有争议". No invented dialogue.
- Pictures: museum objects, period art, archive photos and present-day photos from
  Wikimedia Commons, credited. Never a generated picture of a historical person or event
  presented as real; generated scenes, if any, are marked "AI 示意".
- Slow pacing: `gap` 0.35 s, `pause_after` 0.6–1.0 before a reveal.

## Look and voice (already set by `vf new`)

- style `cinema` (电影感)
- voice Uncle_Fu: 低沉醇厚，语速舒缓，像纪录片旁白一样有故事感
- subtitles at most 14 characters a line

## Examples

Finished scripts made with this skill: follow their rhythm and layouts, not their words.

- `examples/dunhuang.json` — 敦煌莫高窟 (11 shots)
- `examples/zhenghe.json` — 郑和下西洋 (9 shots)
