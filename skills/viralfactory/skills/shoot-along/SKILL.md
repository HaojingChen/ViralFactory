---
name: vf-shoot-along
description: "照着拍（ViralFactory 技能）：照着拍摄卡用手机拍几段，自动剪成一条卡点 vlog：挑好每段、对上节拍、叠字配乐。Makes a 20 s vertical live-action vlog (MP4) from the user's own phone clips: gives a shooting card (what to film shot by shot), then trims each clip to its best stretch, fits it to its shot (0.8–1.5×), cuts on the music's beats and lays the title and sign-off on top as text layers. Use it when the user wants a 照着拍 / 实拍模板 / 卡点 vlog of something they make, a video like its examples, or names this skill. Needs the ViralFactory runtime (vf)."
---

# 照着拍 (shoot-along) — a ViralFactory skill

照着拍摄卡用手机拍几段，自动剪成一条卡点 vlog：挑好每段、对上节拍、叠字配乐。实拍模板，像剪映模板一样用，但模板是从一条爆款视频里学来的：先给一张拍摄卡（每镜拍什么、景别、机位、手机怎么放、几秒、动作节点），用户用手机照着拍；再把拍好的素材对到镜头上，每段挑动作最足、最清楚的一截，速度只在 0.8–1.5 倍之间微调，切点全部落在音乐的节拍上，开头标题和结尾一句作为单独的文字层叠在上面，配上轻快的尤克里里。这一套是“给自己做一顿饭”的节奏：备料一样一样举到镜头前、台面上成型切开、举给镜头看、咬一口收尾。适合早餐、便当、饮品、甜点、手作，任何“做一样东西给你看”的生活 vlog。

## Make a video with it

The runtime is `vf`: `python3 <viralfactory>/scripts/vf.py`, where `<viralfactory>` is the
`viralfactory` skill (installed beside this one, or wherever `$VF_ROOT` points). If it is
missing, tell the user this skill needs ViralFactory installed; do not imitate it by hand.

1. **The shooting card.** `vf shoot card shoot-along -o card.jpg` (a tall JPG: every shot numbered,
   with a drawn picture of the shot size and how the phone stands, its length, what to film, the action and a
   tip). Give it to the user, with the two setups explained in one line each. Not installed? Pass this
   folder's path instead of the id.
2. **Collect the clips.** Either one clip per shot, named in shot order (`01.mp4` … `23.mp4`), or one long
   take per setup (A, then B), or anything in between with a map file. Fewer clips is fine: the shots without
   one stay placeholders.
3. **Fit.** `vf shoot fit DIR CLIPS… --skill shoot-along --text "title=…\n…" --text "bye=…"`
   (`--map FILE` for takes or a hand-made order: `s01-s11 = 1`, `B = 2`, `s08 = 1@36`; `--order look` to sort
   clips into setups by how they were filmed; `--credits FILE`, a JSON of clip name → credit line, for footage
   that is not the user's own). It writes `DIR/explainer.json` (one shot per template shot: the clip, its
   in-point, its speed; words as a layer; the template's music, no voice), `DIR/status.md` (what is filmed,
   too short or missing) and `DIR/media/shoot/match.jpg` (each shot's chosen frame).
4. **Check.** Read status.md and look at match.jpg; for a single shot,
   `python3 <viralfactory>/scripts/explainer.py still DIR s05 --at 0.3`. Fix with `--map` and run fit again
   (it keeps the clips already in the project; new clips can be added on the same command), or ask the user to
   refilm the shots status.md lists. `vf shoot card DIR` prints the card again with each shot marked 已拍 / 还没拍.
5. **Make it.** `vf make DIR` → `DIR/final.mp4` (render, music, words, export; a minute or two).
   `vf open DIR` is the editor: the title and sign-off are on the text track, movable and restylable.

Nothing costs money and nothing leaves the machine. Show the user the film, status.md and match.jpg.

## How to write it

This skill does not write a script: the user films, the template edits. Your work is to guide the
user, put their clips on the right shots and check the result.

- **The template** is `shoot` in this folder's skill.json: 23 shots in four beats (① 一样一样加进去 — each
  ingredient held to the lens, then put in; ② 台面上做成型 — overhead on the board, ending on a 特写;
  ③ 举给镜头看 — the result to the lens, sauces; ④ 咬一口收尾). Two setups (机位): A, the phone fixed at the
  counter at eye level; B, the phone looking down at the board. Shot lengths are beats of the template's music
  (95.7 bpm): 0.6–1.6 s each, about 20 s in all. Every cut is a hard cut on a beat.
- **The words** are two text layers laid over the footage, never into it: the title, two short lines
  (≤10 characters each) over shots 1–11 —「什么时候的哪一顿 / 但是不想……」, a small twist on a routine — and the
  sign-off, one line over the last two shots, a warm wish ending in `<3`. Write them for the user's own dish,
  in their voice; pass them with `--text "title=第一行\n第二行" --text "bye=…"`. No other words, no subtitles,
  no voice.
- **Any dish or drink works** when it is made of a few things put together: breakfast, a lunch box, a drink,
  a dessert, a sandwich, a salad. Read the shot list to the user in terms of their dish: shot 3 is "the second
  thing, its whole pack held up" — for a smoothie that is the milk carton turned so no brand shows.
- **Filming advice** (the card says it shot by shot): vertical; start each action already in frame and hold
  half a second after it; film 2–3 s more than the shot; the phone still on its stand for setup A; bright
  window or lamp light; brands turned away; only the user's own face, or none.
- **What to fix after `fit`**: a shot whose clip is missing or too short (status.md, and placeholders that say
  「第 N 镜 · 还没拍」); a clip on the wrong shot (match.jpg); a moment that shows something unwanted (a
  label, a stranger, a black frame): move it with a map line `s08 = 3@2.5`. Do not slow clips below 0.8× or
  speed them past 1.5× by hand; refilm instead.

**In English**: set `"language": "English"` in explainer.json after `vf shoot fit` (no voice; the words
laid over the film, `texts`, in English, a few words each, at most 5).

## Look and sound (already set by `vf shoot fit`)

- the footage full frame, no shade over it, a light warm grade (`look.picture.warm` 0.5), hard cuts only
- the title (0.062 of the frame's short side, a third of the way down, two tight lines) and the sign-off
  (0.072, in the middle): warm white letters, a thin dark-brown edge and a soft shadow, on the text layer
- music: Carefree — Kevin MacLeod (incompetech.com) / Wikimedia Commons / CC BY 3.0, 95.7 bpm; the film starts
  on a strong beat. Another piece: `vf music DIR …`, then `vf shoot fit DIR` again (the cuts follow its beats)
- no voice, no subtitles; the clips' own sound is not used; the export is brought to -14 LUFS

## Examples

Finished scripts made with this skill: learn their look, their layouts and how a shot is built, never their words. One marked *older* was made before the opening and pace rules of references/story.md (its first seconds and its pace are slower than they now ask): take only its look.

- `examples/weekend-cooking.json` — 周末自己做饭 (23 shots)
- `examples/prep-day.json` — 一次备好一周的菜 (23 shots)
