---
name: vf-deep-dive
description: "深度解读（ViralFactory 技能）：财经科技深度解读，把一件大事讲透。黑金或科技蓝的高级质感：金属大标题、3D 倾斜的数据图、对比表、透视横幅、带数据气泡的地图和名人引语卡，沉稳男声。适合财经、科技、产业链、商业故事。 Makes a voice-over deep-dive explainer video (16:9 first, 9:16 too, MP4, 60–90 s) from a topic or the user's own script: a local TTS voice, real pictures, code-drawn premium shots and subtitles. Use it when the user asks for a 深度解读, 财经/科技解读, 高端大气的口播 or 知识讲解 video, a video like its examples, or names this skill. Needs the ViralFactory runtime (vf)."
---

# 深度解读 (deep-dive) — a ViralFactory skill

财经科技深度解读，把一件大事讲透。黑金（默认）或科技蓝的高级质感：金属大标题、3D 倾斜的数据图、对比表、透视横幅、
带数据气泡的地图和名人引语卡。适合财经、科技、产业链、商业故事。

## Make a video with it

The runtime is `vf`: `python3 <viralfactory>/scripts/vf.py`, where `<viralfactory>` is the
`viralfactory` skill (installed beside this one, or wherever `$VF_ROOT` points). If it is
missing, tell the user this skill needs ViralFactory installed; do not imitate it by hand.

1. Start: `vf new --skill deep-dive` with `--topic "…"` (you write the script) or `--script FILE`
   (the user's own words, kept word for word). `--ratio 16:9` (default) or `9:16`; `--style navy` for the
   科技蓝 look instead of 黑金 (`gold`, the default); `--speaker` one of `vf voices`. Not installed? Pass this
   folder's path to `--skill` instead of the id.
2. With `--topic`, choose the angle first (`<viralfactory>/references/topics.md`; propose a few when the
   topic is broad), then outline the story in `DIR/story.md` by `<viralfactory>/references/story.md` (the
   hook and frame 0, the first payoff by 8 s, what pushes back, the turn, the ending) and pass its checks; put the facts
   and where each comes from under it. Then write `DIR/explainer.json` by the rules below and the explainer
   guide (`<viralfactory>/types/explainer/README.md`): one shot per spoken line, its layout, the words on
   screen, a picture search, and a `tone` at each beat of the story. Facts must be right.
3. Pictures: `vf pictures DIR`, look at `DIR/media/search/sheet.jpg`, then `vf pick DIR s01=2 …`. Look at
   each pick in its shot (`python3 <viralfactory>/scripts/explainer.py still DIR sNN`) and record a verdict:
   `vf review DIR s01=ok s03=cut:0.4,0.3 s05=alt:2 s07=search:"…"`; `vf plan` waits for every verdict.
4. Plan: give each shot a `brief` (one plain sentence in the user's language: what is on screen and what
   happens), then `vf plan DIR`: a still of every shot, storyboard sheets in `DIR/plan/`, the first three
   seconds (`DIR/plan/opening.jpg`) and a 创作规划 card in the editor's chat. With a script you wrote, first
   `vf plan DIR --draft` and have a fresh viewer judge it (`<viralfactory>/references/viewer-review.md`); fix
   what it flags, then plan. Show the user the storyboard and end your turn: make nothing before their yes. On 要改,
   change what they asked and plan again; on 按修改重出规划, `vf apply-plan DIR`, then plan again.
5. Make it: `vf make DIR` → `DIR/final.mp4`. `vf open DIR` is the editor. Look at a frame of every shot
   (the text QA list `vf make` prints, then the frames) before you hand it over.

Nothing costs money; only picture searches leave the machine.

## How to write it

A deep dive takes one big question from money or technology (why is X so expensive, where does the money
of Y go, how did Z win) and answers it the way a good financial documentary does: a figure that sounds
wrong, then the bill, item by item, each bigger than the last, then the turn that reframes the whole bill.
60–90 seconds in 20–28 lines, a calm, confident male voice. Every number on screen is real and sourced.

**The story** (`<viralfactory>/references/story.md`, kind 科普 / 讲解): the hook is a price or a figure
that sounds absurd next to something everyday ("指甲盖大的芯片卖两三万美元"); the obvious answer and why it
fails (the material is cheap: it's sand); then the bill in two or three **parts**, each opened by a banner,
each bigger in scale (one machine → one factory → the whole world); the wall: a rule nobody can escape
(Moore's law, a monopoly, a law of physics), said by the person who named it on a quote card; the turn:
what you are really paying for; the ending comes back to the hook's object in one short line.

Structure (beats, 18–30 shots in all; ~4.4 characters a second as heard, so 8–16 characters a line, a new picture
every 2–3 seconds, `<viralfactory>/references/story.md` "Pace"; mark the shot where the first surprise lands
`"beat": "payoff"`, starting by 8 s):

1. **Hook** (1 line): `cover`, the question as a huge metallic title (2 short rows, `**…**` on the key
   words) over a darkened full-frame photo or clip of the thing; `kicker` 深度解读 or the series name.
2. **The obvious answer** (1 line): `photo` of the everyday material, a short `title`.
3. **Each part of the bill** (2–4 lines a part, 2–3 parts):
   - opens with `banner` (`kicker` `PART 01`, `title` the part in 2–5 characters, `label` one short phrase,
     `image` a small photo pinned above the ribbon): the chapter card that tells the viewer where they are
     (a short part can open on a `photo` instead, its `kicker` `PART 02 · 晶圆厂` carrying the number);
   - the one figure that matters on `number` (`**2亿**美元+` counts up) over a darkened photo, a second figure
     in `label`;
   - a monopoly or a single fact that lands on `keyword` (4 characters: 独此一家, 赢家通吃);
   - a price or a share over time on `chart` (tilted card; 3–6 bars; `tag` on the one or two bars that carry
     the story: 历史新高, the product that used it; `cite` the source in one line; `unit` once for all);
   - then and now, or two options, on `table` (`cols` ["", "then", "now"], 2–4 rows; the last column is the
     one lit, so put the answer there; `**…**` the figure that matters);
   - who holds what, around the world, on `map` (a dark world map, `vf pictures` with search
     "Earth's City Lights DMSP" finds NASA's public-domain night map; 3–5 places with `value` 70%, `text`
     what it counts, `label` the place; x and y measured on the map; `cite`).
4. **The wall** (1–2 lines): `quote` of the person who named the rule, word for word as published
   (translated faithfully), with `items`: [{`image` their photo, `label` name, `en` their name in Latin
   letters, `text` title · year}], over a darkened picture of the thing.
5. **The turn and the ending** (2 lines): `photo` for the consequence, then a closing `cover` with the
   answer as the title and the reframing in `label`; `pause_after` 0.6 on the last line.

Vary the layouts: never two `banner`, `chart` or `table` side by side; at most one `quote` and one `map`.
Most lines name what the next shot shows, so items come up as the voice names them (chart bars, table
rows, map bubbles: write their `label` in the line).

Lines and facts:

- Every figure from a source you can name: put the source in `story.md` and on screen in `cite` for a
  chart or map. Say 约, 近, 多 for a rounded figure; give estimates as estimates (业内估算).
- Numbers in the line as said (两亿多, 二〇一一年); `show` where the subtitle should read otherwise.
- A quote is exact: the person's published words, a faithful translation, with the year.
- Real people: only the person a fact or a quote is about, in a photo with a free licence; no famous face
  as decoration.
- Titles 2–8 characters a row, one or two `**…**` words (they turn metallic). Banner titles 2–6 characters.

Pictures: real products, factories, places and people from Wikimedia Commons (CC BY and CC BY-SA need
their `credit`, set by `pick`). Prefer dark or night pictures, or pictures with a dark area where the words
go: the look darkens every picture behind words, but a bright sky still flattens the gold.

## The two looks

- `gold` (黑金, default): near-black with faint HUD lines and a vignette, warm metallic gold on titles,
  figures and the key bar, serif display type (Noto Serif CJK), glass-dark panels in hairline frames with
  corner brackets. For money, power, history of an industry.
- `navy` (科技蓝): deep navy, a perspective grid floor to a glowing horizon, cyan and white chrome type, glass
  panels, warm orange for the highlight (the lit column, the key bar). For technology, AI, space, data.

Choose with `vf new … --style navy` (or set `"style": "navy"` in explainer.json and make again: the voice is
kept). Both work in 16:9 and 9:16. A presenter avatar (the user's own picture, never anyone else's) can sit in
a corner of every shot: `"presenter": {"image": "media/me.png", "corner": "br", "name": "主讲 · 名字"}`
(types/explainer/README.md); none by default.

## Look and voice (already set by `vf new`)

- style `gold` (黑金); offers `navy` (科技蓝)
- voice Uncle_Fu: 成熟男声，沉稳有力，语速适中，像财经纪录片的解说，关键数字加重语气; lines said a few at a time
  as one passage (`flow`); silence around lines cut (trim); loudness -14 LUFS
- music under the voice: Finding Movement — Kevin MacLeod (incompetech.com), CC BY 4.0, 20 dB under it,
  faded out over the last 1.2 s
- subtitles at most 16 characters a line, bold white with a soft shadow, low and centred
- 0.2 s between lines; sound effects on (a hit on cover and banner titles, ticks as bars, rows and bubbles come up)

## Examples

Finished scripts made with this skill: learn their look, their layouts and how a shot is built, never their words. One marked *older* was made before the opening and pace rules of references/story.md (its first seconds and its pace are slower than they now ask): take only its look.

- `examples/chip-price.json` — 为什么芯片这么贵 (14 shots) *older*
