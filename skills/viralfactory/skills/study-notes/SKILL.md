---
name: vf-study-notes
description: "手账知识笔记（ViralFactory 技能）：像翻一本手账，把方法讲得温柔又好记。点阵纸、荧光笔、拍立得相片、手绘小动画和手写感字体，适合学习方法、效率技巧、生活小知识。 Makes a voice-over explainer video (9:16/3:4, MP4, 40–50 seconds) from a topic or the user's own script: a local TTS voice, real pictures, code-drawn shots and subtitles. Use it when the user asks for a 手账知识笔记 video, a video like its examples, or names this skill. Needs the ViralFactory runtime (vf)."
---

# 手账知识笔记 (study-notes) — a ViralFactory skill

像翻一本手账，把方法讲得温柔又好记。点阵纸、荧光笔、拍立得相片、手绘小动画和手写感字体，适合学习方法、效率技巧、生活小知识。

## Make a video with it

The runtime is `vf`: `python3 <viralfactory>/scripts/vf.py`, where `<viralfactory>` is the
`viralfactory` skill (installed beside this one, or wherever `$VF_ROOT` points). If it is
missing, tell the user this skill needs ViralFactory installed; do not imitate it by hand.

1. Start: `vf new --skill study-notes` with `--topic "…"` (you write the script) or
   `--script FILE` (the user's own words, kept word for word). `--ratio` one of
   9:16, 3:4; `--speaker` one of `vf voices`. Not installed? Pass this folder's path to
   `--skill` instead of the id.
2. With `--topic`, choose the angle first (`<viralfactory>/references/topics.md`; propose a few when the
   topic is broad), then outline the story in `DIR/story.md` by `<viralfactory>/references/story.md` (the
   hook and frame 0, the first payoff by 8 s, what pushes back, the turn, the ending) and pass its checks. Then
   write `DIR/explainer.json` by the rules below and the explainer guide
   (`<viralfactory>/types/explainer/README.md`): one shot per spoken line, its layout, the
   words on screen and a picture search, and a `tone` at each beat of the story (how the voice
   says it: the hook, each turn, the twist, the ending). Facts must be right.
3. Pictures: `vf pictures DIR`, look at `DIR/media/search/sheet.jpg`, then `vf pick DIR s01=2 …`.
   Clips: `vf pictures DIR --videos --only s03,s05`, look at the sheet, pick the same way.
   Draw the clips that no search finds (see "How to write it").
   Then look at each pick in its shot (`python3 <viralfactory>/scripts/explainer.py still DIR sNN`) and
   record a verdict: `vf review DIR s01=ok s03=cut:0.4,0.3 s05=alt:2 s07=search:"…"` (fits / frame it on
   its subject / another candidate / search again with these words); `vf plan` waits for every pick's verdict.
4. Plan: give each shot a `brief` (one plain sentence in the user's language: what is on screen and what
   happens), then `vf plan DIR`: a still of every shot, storyboard sheets in `DIR/plan/`, the first three
   seconds (`DIR/plan/opening.jpg`) and a 创作规划 card in the editor's chat. With a script you wrote, first
   `vf plan DIR --draft` and have a fresh viewer judge it (`<viralfactory>/references/viewer-review.md`); fix
   what it flags, then plan. Show the user the storyboard (outside the editor, the sheets' paths) and end your
   turn: make nothing before their yes (the card's 开始制作, or yes in words, recorded with `card.py decide`).
   On 要改, change what they asked and plan again. On 按修改重出规划 (their edits on the shots), run
   `vf apply-plan DIR`, give the changed shots their briefs and pictures, and plan again.
5. Make it: `vf make DIR` → `DIR/final.mp4` (voice, render, subtitles, export; a few minutes).
   `vf open DIR` is the editor: preview, change any shot, chat, export again. Look at a frame
   of every shot before you hand it over (the checks at the end of "How to write it").

Nothing costs money; only picture searches leave the machine. Show the user the film and the
script shot by shot when done.

## How to write it

A warm, notebook-like explainer of one method or one piece of knowledge, ending with
something the viewer can do today. Tone: gentle, encouraging, second person (你), like a
senior student sharing her notes. 12–18 lines, about 180–230 characters: 40–50 seconds.

**The story** (`<viralfactory>/references/story.md`): the pain first, sharp enough that the viewer
nods; the wrong fix everyone tries (what pushes back); where the real answer came from, as a small
story of a discovery; the turn: it is easier than they thought; the ending keeps the hook's promise
with one thing to try today.

Structure (beats, 12–22 shots in all). A new picture every 2–3 seconds (`<viralfactory>/references/story.md`, "Pace"): a beat below is one to three shots, each a clause of 8–16 characters with its own picture; mark the shot where the first surprise lands `"beat": "payoff"` (it starts by 8 s); a gentle film may hold a picture to 3–4 s:
1. Hook (1 line): a pain the viewer knows, as a question ("为什么昨天背的单词，今天就忘了一大半？").
   `cover` over a drawn clip that shows it happening (a phone that keeps buzzing, a word list
   whose meanings blur into ??); the title is the promise (背了就忘 / **不是你笨**).
2. Where it comes from (1–2 lines): who found it and when. `split` with a public-domain
   portrait of that person, or a clip of the thing itself; name and year in `label`.
3. How it works (3–4 lines), each drawn while the voice says it:
   - the one rule: `cover` over a drawn clip (a timer wound to 25:00 that runs down);
   - a procedure or a schedule: `steps`, 2–4 cards (`label` a few words, `text` one short line);
   - figures that change over time: `line` with the source's numbers, `active` on the one the
     line stresses, the takeaway in `label`; amounts side by side: `chart`;
   - the idea in motion: `split` with a real clip (an eraser rubbing a pencil circle out).
4. Why it works, or how to start (1–2 lines): `split` or `photo`, a real photo or a clip.
5. Ending (1 line): back to the hook, with one thing to do today ("下次再想刷手机，就先定一个
   番茄钟，二十五分钟后再看吧。"): `cover` over a drawn clip that answers the hook's, or `photo`,
   with `"pause_after": 0.6`. The film ends there: no 关注 or 收藏 card.

Rules:
- The method must be real and correctly attributed; give its numbers as the source gives
  them, rounded. A drawn sketch that is not measured data says 示意 on it. Advice stays
  practical and safe; no medical claims.
- Motion carries this look: at least half the shots carry a clip, and no two shots use the
  same picture. Use a free clip where one fits; draw the rest.
- A drawn clip is a page `media/<name>.html` whose `window.renderAt(t)` sets the whole picture
  for any moment (no timers or CSS animations), drawn after the voice is made with `python3
  <viralfactory>/scripts/clips.py draw DIR sNN media/<name>.html` (→ media/sNN-<name>.mp4);
  `clips.py still DIR sNN media/<name>.html "LAST WORD+0.6s" media/sNN-<name>.jpg` makes its `image`. Draw it like the page:
  #f6efe1 with a dot grid, ink #2b2620, orange #d9480f, 霞鹜文楷 (`font-family: "LXGW WenKai"`, there by name).
  Under a `cover`, keep it above y 840 of 1920 and 60 px from the sides and the top (the cover shows the clip 4% larger,
  its title starts at y 1040, and the paper comes in between), and set the shot's `drawn`: without it the paper starts at y 390.
  Look at the shot, not only at the clip: `explainer.py still DIR sNN --at 4.5`. Its key moment lands as the line says
  it: the page asks `cue('二十五')` for the second, or marks the thing `data-cue="二十五"` (types/explainer/README.md,
  "A clip drawn by code"), so the clip follows when the voice changes; after that something keeps moving (a pulse, a tick) until the cut. Say what it shows in
  the shot's `drawn`, and give its moments sounds with the shot's `sfx`
  (`[{"at": "二十五", "kind": "tick"}]`, words of the line or seconds; tick, pop, ding, whoosh).
- Pictures: real study and daily-life photos (desks, notebooks, hands, timers) and
  public-domain portraits of the people named, from Wikimedia Commons: CC0, public domain,
  CC BY or CC BY-SA, each with the `credit` and `source` that `vf pick` writes (a picture or
  clip added by hand also keeps a `search` line, or `vf status` leaves its credit out). No
  faces of living people. The page frames pictures as taped polaroids; behind `steps`, `line`
  and `chart` it frosts them to a faint texture.
- No word-only cards: `keyword`, `number`, `qa`, `list` and `quote` come out as a nearly empty
  page in this look. Say a question, a figure or a rule as a `cover` title over a clip.
- `steps`, `line` and `chart` bring each item up as the voice names it (its label, text or
  value heard in the line). Name the items in the line, in their order, the first one early,
  or give an item `"at"` (seconds into the shot). A card whose `text` is said before its
  `label` comes up on the `text`.
- Titles: 2 rows of 2–8 characters, the one word to remember in `**…**` (a highlighter); a
  `label` adds a fact, it does not repeat the line. Put a `|` in a long line where its subtitle
  may break (用番茄形状的|厨房定时器逼自己学习).
- Listen for misread characters (长休息 came out zhǎng): write a homophone the voice gets right
  in `line` and show the real word with `"show": {"常休息": "长休息"}`.
- Before handing over, look at a frame of every shot: each item up when it is named, nothing
  cut at an edge, subtitles clear of titles and labels, no stretch where nothing moves.

**In English** (`vf new --skill study-notes --language English …`): the voice, the subtitle
lines and the timing switch to English by themselves; the rules above hold, counted in words
("English films" in `types/explainer/README.md`): a count of Chinese characters is about two-thirds
as many English words (a line of 15 characters ≈ 10 words), a title row of 2–8 characters ≈ 1–4
words. Write plain spoken English, numbers in digits as they should be shown (500 million, 1,300,
3.9%), units as words (kilometers, not km); `kicker`, `title`, `label` and item names in English
too. Titles of 1–4 words a row, the word to remember in `**…**`.

## Look and voice (already set by `vf new`)

- style `paper` (手账): dotted paper, 霞鹜文楷, highlighter marks, pictures as taped polaroids
- voice: 曼波, the default of every skill (a new project already has it: leave `--speaker` out; it is said one way, so `instruct` and `tone` do nothing). This skill's own voice, when the user asks for it: Serena: 温柔亲切，像学姐在分享自己的笔记，语速适中; played at 1.07× (keep it); `trim` on
  (pauses inside a line 0.15 s); 0.25 s between lines: about 4.5 characters a second
- subtitles at most 14 characters a line; a see-through plate comes behind them by itself over
  light or busy pictures
- music: Study And Relax — Kevin MacLeod (incompetech.com), CC BY 4.0, 18 dB under the voice,
  fading out over the last 1.2 s, credited in the post's description (`vf status` lists every
  credit the film owes); another piece only if it is CC0, public domain or CC BY, with its `credit`
- sound effects on: a whoosh into each cut, a soft hit under each cover title, a tick as each
  item comes up, and each shot's own `sfx`
- the export is levelled to -14 LUFS (true peak at most -1 dBTP) and carries 「ViralFactory」 top right


## Motion-graphics components

Besides the layouts above, any shot can use one of the 41 motion-graphics components (number roll, ring, pie, race, gauge, VS, before/after, funnel, clock, calendar, relation map, flow, mind map, flight map, chat, post, news card, document, search box, danmaku, name card, split screen, checklist, highlight, photo callout, phone frame and more). Each has its own landscape and portrait design and follows the film's look. Put the component name in the shot's `layout` and fill its fields; the [component catalog](../../types/explainer/components/CATALOG.md) lists every one with its fields and limits. Preview with `python3 scripts/components.py sheet --style <look> --ratio <16:9|9:16> --only <names> -o sheet.jpg`. Pick a component when it says the beat better than a photo: a share, a ranking, a before/after, a conversation, a document. Don't use the same one more than twice in a film.

## Examples

Finished scripts made with this skill: learn their look, their layouts and how a shot is built, never their words. One marked *older* was made before the opening and pace rules of references/story.md (its first seconds and its pace are slower than they now ask): take only its look.

- `examples/forgetting-curve.json` — 艾宾浩斯遗忘曲线 (8 shots) *older*
- `examples/pomodoro.json` — 番茄工作法 (8 shots) *older*
