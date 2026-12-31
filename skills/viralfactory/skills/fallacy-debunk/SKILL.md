---
name: vf-fallacy-debunk
description: "谬误拆解（ViralFactory 技能）：一个看似成立的错误结论，一步步推给你看，再揭穿漏洞。 Makes a voice-over explainer video (16:9, MP4, about a minute) from a topic or the user's own script: a local TTS voice, real pictures, code-drawn shots and subtitles. Use it when the user asks for a 谬误拆解 video, a video like its examples, or names this skill. Needs the ViralFactory runtime (vf)."
---

# 谬误拆解 (fallacy-debunk) — a ViralFactory skill

一个看似成立的错误结论，一步步推给你看，再揭穿漏洞。

## Make a video with it

The runtime is `vf`: `python3 <viralfactory>/scripts/vf.py`, where `<viralfactory>` is the
`viralfactory` skill (installed beside this one, or wherever `$VF_ROOT` points). If it is
missing, tell the user this skill needs ViralFactory installed; do not imitate it by hand.

The work goes as in "The order of work" of the explainer guide (`<viralfactory>/types/explainer/README.md`): read
that page first. Where a rule below differs from it, the rule below wins. For this skill:

1. Start: `vf new --skill fallacy-debunk` with `--topic "…"` or `--script FILE`; `--ratio` one of 16:9. Not
   installed? Pass this folder's path to `--skill` instead of the id.
2. With `--topic`: the angle, `DIR/story.md` and its checks (`<viralfactory>/references/topics.md`,
   `story.md`), then `DIR/explainer.json` by the rules below. Facts must be right.
3. Pictures: `vf pictures DIR`, the sheet, `vf pick`, a verdict for every pick (`vf review`).
4. Plan: `vf plan DIR --draft` and a fresh viewer, then `vf plan DIR`; make nothing before the user's yes.
5. Make: `vf make DIR`, fix what it reports, and look at a frame of every shot before you hand it over.

## How to write it

A claim that looks true but is wrong (or looks wrong but is true), worked out on screen step
by step, then the catch shown plainly. 45–55 seconds, fast and cocky, like exposing a magic
trick. Math and logic first: 0.999…=1, 1=2 的"证明", 蒙提霍尔三门问题, 生日悖论, 芝诺悖论, 赌徒谬误.

**The story** (`<viralfactory>/references/story.md`): the trap first, so convincing that the viewer
falls in (their own intuition is what pushes back); the working as a chase where every step looks
airtight; the low point, "看起来，数学坏了"; the catch is the turn, shown plainly; the ending is why
so many fall for it, or where the same trap hides in daily life.

Big bold italic words and formulas in white, almost always over something that moves: a clip,
a drifting picture, or a clip drawn in code. Use only these layouts:
- `cover`: the claim, the doubt, the last line; a huge title over a picture or clip.
- `photo` and `split`: pictures. A `split` keeps a `label`, for a relative of the fallacy or a caveat.
- `number` and `keyword`: one figure, formula or term, with a short `kicker` that names it.
- `line`, `chart` and `steps`: the working, drawn as the voice names each item. Use `line` for a
  value that changes with a count, `chart` for two counts side by side, `steps` for the moves of an
  algebra trick.
- No others (`qa`, `quote`, `list`, `compare`, `timeline`, `grid`, `rank`, …): those cards look
  small and busy in this style. Say a question, a rule or a list as a `cover` or `keyword` instead.

Structure (beats, 18–30 shots in all). A new picture every 2–3 seconds (`<viralfactory>/references/story.md`, "Pace"): a beat below is one to three shots, each a clause of 8–16 characters with its own picture; mark the shot where the first surprise lands `"beat": "payoff"` (it starts by 8 s):
1. Hook (3 lines, 2–3 s each):
   - the claim itself as a huge `cover` title (2–8 characters, `size` 230, ending in ？ or ！) over
     a picture or clip of the subject, such as a cake with 23 on it, or a Mandelbrot zoom for an
     endless decimal;
   - a gut reaction ("不可能！", "才23人？") on a `photo` or `split`;
   - what you are about to do ("给我10秒", "算给你看").
   Write a title's numbers as its subtitle will show them ("给我10秒" over "给我十秒钟").
2. Set-up (2–3 lines): one premise a shot, as a figure or formula on `number` with a short
   `kicker` that names it ("1/3 写成小数："), or a term on `keyword`.
3. The "proof" (3–4 lines): one step a shot, the formula growing (`number`, `keyword`, `steps`;
   a `line` when a value shrinks or grows step by step). Mark only the surprising result with
   **…** (it turns red), and never more than one mark a shot.
4. The turn (2–3 lines): the doubt as a `cover` or `photo` ("哪里不对？", "直觉错了？"), then
   "很多人觉得……" on a `photo` that shows the wrong intuition. Examples: a conjurer's trick, two
   fingers that never touch, one child picked out of a class photo.
5. The catch (5–7 lines, fast): what the trick hides. Use short lines on `keyword` / `number`,
   the comparison on a `chart` or `line`, and the rule behind it once, with a `label` that says it
   in full.
6. Ending (2–3 lines): one or two relatives of the fallacy (`split` or `photo`: title = its name,
   `label` = the one-line version), then a last line that calls back to the opening: the same
   picture again, or the opening question answered. No channel name, no "关注我".

Lines and pace:
- About 5 characters a second over the film, the voice's pauses cut: 230–280 characters. Lines are 8–16
  characters, a few hook lines shorter. 20–26 lines make 45–55 seconds.
- Start the first line with a word, not a number. A numeral at the very start was misheard
  (二十三 → 十三), so write "只要二十三个人，…".
- The items of a `line`, `chart` or `steps` come up as the voice names them (numbers match as
  digits). Name them in the line, in order, with the first one early. An item the voice never
  names is spread between the named ones, and after the last named one it can come as late as
  85% of the shot: a second bar left unnamed came up 0.5 s before the cut and left half the frame
  empty. Give such an item `"at"` (seconds into the shot). Do the same for a fraction ("1/3"
  never matches 三分之一).
- Write formulas as people read them on screen: "0.999…", "1/3", "10x = 9.999…", "x = **1**".
  Keep each under 14 characters. A formula on `number` is shown whole, not counted up; `**50.7%**`
  counts up in red.

Pictures and clips (nearly every shot has one; only a beat of 1.5 s or less stays on the
crumpled black):
- Photos lead the hook, the turn and the ending. Use real photographs with depth and light, or old
  paintings and prints in the public domain (The Scream for "不可能！", Bosch's Conjurer for
  "偷换概念", a bust of Zeno). Search Wikimedia Commons with two-word English queries and look
  at the sheet before picking:
  - no text or watermarks, and no identifiable living people (a class photo from around 1900 is
    fine);
  - no generated "photos";
  - a flat dark chalkboard reads as a drawing, not a photo;
  - one picture to one shot, except a deliberate callback at the end.
- Use real clips where something moves: `vf pictures DIR --videos --only sNN` (a Mandelbrot zoom,
  falling dominoes, a walking tortoise, sparklers). Start at the good part with `video_start`, or
  cut it and re-encode at 1080p with `-threads 4`. Keep a clip at least as long as its shot: a
  shorter one is slowed (to 0.6× at most), then holds its last frame.
- Behind most `number` and `keyword` cards, put a clip drawn in code that acts out the line:
  - examples: a year of day cells filling up, 23 dots joined by 253 lines, a long division writing
    itself, zeros streaming past;
  - 1920×1080, 30 fps, a little longer than the shot;
  - bright and simple (the page darkens it), calm in the middle and under the subtitles.
  The other option is a darkened picture: a balance scale behind "0.999… = 1", a calculator
  behind "10x = 9.999…". A drawn clip needs no credit. Give the moments in it a sound with the
  shot's `"sfx": [{"at": "等于一", "kind": "ding"}]` (words of its line, or seconds into the shot).
- Licences: CC0 and public domain need no credit. CC BY and CC BY-SA pictures, clips and music
  need their credit in `source.credit` and in the shot's `credit`, which goes in cite.md beside the film
  (`vf pick` writes both). Never use anything without a free licence.

Facts:
- The maths must be right, and the catch must be the real one (a limit, a hidden division by
  zero, a conditional probability). Say "严格来说" where a step is only informally true.
- No made-up history or quotes. A named mathematician or a date needs a source you are sure of.

**In English** (`vf new --skill fallacy-debunk --language English …`; the rules are in
`<viralfactory>/types/explainer/guides/english.md`). The claim as a short question or exclamation ("0.999… = 1?"); a `kicker` names what follows
("1/3 as a decimal:").

## Look and voice (already set by `vf new`)

- its own look (`explainer.look` in skill.json), from style `pop`; background crumple #0b0c0e; fonts title block, number block; accent #e3242b ('.' and '%' come from Noto, since the block font's are tiny)
- voice: 曼波, the default of every skill (a new project already has it: leave `--speaker` out; it is said one way, so `instruct` and `tone` do nothing). This skill's own voice, when the user asks for it: Vivian: 语速偏快，俏皮又自信，像在当众揭穿一个数学魔术; played at 1.14× (keep it); silence around lines cut and pauses inside a line shortened to 0.15 s (trim); the voice is levelled to -13 LUFS
- music: Half Mystery by Kevin MacLeod (incompetech.com, CC BY 4.0, credited), 19 dB under the voice, fading out over the last 1.2 s
- sound effects on: the page places them where things land, and a shot's own `sfx` adds the moments inside a drawn clip
- the export brings the finished mix to -14 LUFS with peaks at or under -1 dBTP (left as mixed when it is already within 0.5 LU), and puts a see-through plate under subtitles over light or busy pictures
- subtitles at most 12 characters a line
- 0.1 s between lines

## Motion-graphics components

Any shot can use a motion-graphics component ([catalog](../../types/explainer/components/CATALOG.md),
[how](../../types/explainer/guides/components.md)): its name in `layout`, its fields on the shot. Pick one when it says the
beat better than a photo (a share, a ranking, a before/after, a conversation, a document), none more than twice in a film.

## Examples

Finished scripts made with this skill: learn their look, their layouts and how a shot is built, never their words. One marked *older* was made before the opening and pace rules of references/story.md (its first seconds and its pace are slower than they now ask): take only its look.

- `examples/point-nine.json` — 0.999… 为什么等于 1 (19 shots) *older*
- `examples/birthday.json` — 23 个人里，有人同一天生日？ (19 shots) *older*
