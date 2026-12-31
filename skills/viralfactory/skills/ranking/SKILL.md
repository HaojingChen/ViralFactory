---
name: vf-ranking
description: "排行盘点（ViralFactory 技能）：TOP 榜和从夯到拉，一个一个砸进去。撞色大字、贴纸和排名动画，倒数揭晓或按档位一个个砸进榜单。适合盘点、对比、谁最强。 Makes a voice-over explainer video (9:16/16:9, MP4, under a minute) from a topic or the user's own script: a local TTS voice, real pictures, code-drawn shots and subtitles. Use it when the user asks for a 排行盘点 video, a video like its examples, or names this skill. Needs the ViralFactory runtime (vf)."
---

# 排行盘点 (ranking) — a ViralFactory skill

TOP 榜和从夯到拉，一个一个砸进去。撞色大字、贴纸和排名动画，倒数揭晓或按档位一个个砸进榜单。适合盘点、对比、谁最强。

## Make a video with it

The runtime is `vf`: `python3 <viralfactory>/scripts/vf.py`, where `<viralfactory>` is the
`viralfactory` skill (installed beside this one, or wherever `$VF_ROOT` points). If it is
missing, tell the user this skill needs ViralFactory installed; do not imitate it by hand.

1. Start: `vf new --skill ranking` with `--topic "…"` (you write the script) or
   `--script FILE` (the user's own words, kept word for word). `--ratio` one of
   9:16, 16:9; `--speaker` one of `vf voices`. Not installed? Pass this folder's path to
   `--skill` instead of the id.
2. With `--topic`, choose the angle first (`<viralfactory>/references/topics.md`; propose a few when the
   topic is broad), then outline the story in `DIR/story.md` by `<viralfactory>/references/story.md` (the
   hook and frame 0, the first payoff by 8 s, what pushes back, the turn, the ending) and pass its checks. Then
   write `DIR/explainer.json` by the rules below and the explainer guide
   (`<viralfactory>/types/explainer/README.md`): one shot per spoken line, its layout, the
   words on screen and a picture search, and a `tone` at each beat of the story (how the voice
   says it: the hook, each turn, the twist, the ending). Facts must be right.
3. Pictures: `vf pictures DIR`, look at `DIR/media/search/sheet.jpg`, then `vf pick DIR s01=2 …`.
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
   `vf open DIR` is the editor: preview, change any shot, chat, export again.

Nothing costs money; only picture searches leave the machine. Show the user the film and the
script shot by shot when done.

## How to write it

A ranking by one measurable standard, revealed one entry at a time: 12–18 lines (one line a
shot), 35–45 seconds. Fast and punchy, like a countdown show: the voice is played at 1.24× with
its pauses cut, so keep lines to 8–16 characters and say each entry's figure in its own line. A new picture every 2–3 seconds (`<viralfactory>/references/story.md`, "Pace"): a beat below is one to three shots, each a clause of 8–16 characters with its own picture; mark the shot where the first surprise lands `"beat": "payoff"` (it starts by 8 s).

**The story** (`<viralfactory>/references/story.md`): a countdown in which each entry outdoes the last
and the viewer keeps guessing No. 1; one entry breaks the pattern (the smallest is the deadliest);
No. 1 is beyond the guess; the payoff puts the viewer, or the earth, on the same scale ("而地球，
连榜都上不了").

Use only these layouts: `cover`, `photo`, `rank`, `tier`, `chart`, `split`. Leave `theme` empty:
in `bold` every shot takes the next bright page colour, and a fixed `bg` or `accent` turns every
page one colour or hides the `**…**` mark on a page of its own colour.

Two shapes:

**TOP N** (3–7 entries; `examples/planets.json`, 8 shots, 39 s): a `cover` hook → one `rank`
shot per entry, from the last place up to No. 1 → a `chart` of all of them → a payoff `cover`.
1. Hook: the `cover` names the list (`kicker` "TOP 5", `title` "太阳系\n最大的**5**颗行星") and the
   line teases No. 1 with a figure ("第一名大到能装下一千多个地球"). Give it a moving clip of No. 1.
2. Each entry: `rank` (5 … 1), `title` the name, `label` its figure as printed, the number
   marked ("约 **4.95 万** 公里，地球的近 4 倍"). The line says rank, name, figure:
   "第四名，海王星，直径大约四万九千五百公里，是地球的近四倍。" Each comes on screen at its word, so
   say in the line every figure the `label` prints. The picture sits in a frame, so a
   wide clip fits (a planet turning beats a still).
3. No. 1: `pause_after` 0.45 on the shot before it (a beat) and `transition: "flash"` on it.
4. `chart`: the entries in the same countdown order, `active` = No. 1 (its bar fills last and
   glows), one `unit` for all, `pause_after` 0.5. Bars come up as the line names them; a line
   that names only one or two ("放在一起比一比，木星有地球的十一倍多宽") fills the others in order
   before them. No picture behind it: in `bold` it is blurred under the page colour and only
   muddies it.
5. Payoff: one more surprise that calls back to the hook ("但一个太阳，就能装下一百三十万个地球！"),
   a `cover` (`kicker` 彩蛋) over a full-frame moving clip (cut upright for 9:16),
   `transition: "zoom"`, `pause_after` 0.8 so the music closes it.

**Tier board (从夯到拉)** (5–8 entries; `examples/vitamin-c.json`, 9 shots, 35 s): a `photo`
hook → one `tier` shot per entry → a `split` payoff.
1. Hook: a question the ending answers ("想补维C，只知道吃橙子？常见水果的维C含量，从夯到拉排一排！")
   over a `photo` of the whole subject, the standard as `kicker` ("每 100 克").
2. Each `tier` shot lists *all* entries placed so far in `items` [{`label`, `tier`, `image`}],
   the new one last: it lands this shot (shown big in a free part of the board, its name on a
   pill, then dropped into its row with a ding). `label` is name and figure ("番石榴 228mg"); `tier`
   0 (夯) … 4 (拉完了); `tiers` only for other row names (S/A/B/C/D). The same `title` on every
   tier shot. The tile drops at about half the shot (2.2 s in at most) whatever the line says,
   so keep the line short and in this order, name, figure, verdict: "猕猴桃，九十三毫克，顶级！".
   A line under 3 s gets `pause_after` 0.3 so the tile settles before the cut.
3. Keep the best for last: the top entry lands in the last tier shot, with `pause_after` 0.45
   on the shot before it and `transition: "flash"`; its full board is the summary. Its verdict
   word may get a shot's own sound: `"sfx": [{"at": "夯爆", "kind": "hit"}]` on "直接夯爆！"
   (words of the line, or seconds into the shot).
4. Payoff: a `split` with a clip, the title answering the hook ("补维C\n别只盯着**橙子**"), the
   data source as `kicker` ("数据：美国农业部"), `pause_after` 0.8.

Rules:
- One clear, measurable standard, with its source on screen or in the line ("按赤道直径",
  "数据：美国农业部"). Every number right and comparable (same unit, same source); check the
  ratios the lines claim ("四倍多", "十一倍多").
- Write numbers in the line as they are said (一万两千七百多公里); the subtitle shows digits
  (12700多公里). Where a subtitle and the words on screen would show one figure two ways, add
  `show` ({"近四倍": "近4倍"}, {"五颗": "5颗"}). A subtitle holding both the name and its figure
  shows the figure early: `"subtitles": {"max_chars": 9}` gives the figure a subtitle of its own.
- End on the payoff, never on "评论区告诉我" or "关注我".
- Pictures are real: NASA (images.nasa.gov, public domain) for space, Wikimedia Commons for food,
  animals and places. Give the hook, No. 1 and the payoff a clip where the thing moves (a planet
  turning, the Sun). Tier tiles: the thing alone, cut out on a transparent square PNG, with
  "（抠图）" in its credit. Credit every CC BY / BY-SA picture or clip in the shot's `credit` (a
  tier shot lists the credits of all its tiles); public domain needs none on screen but keeps its
  `source`. No living people.
- Sound comes by itself: a ding as a rank is shown or a tile lands, a whoosh into each cut, a hit
  on a cover title, music 22 dB under the voice. The export is levelled to about -14 LUFS
  with 「ViralFactory」 in the corner; `vf status DIR` lists the credits (the music's CC BY too) for the post.

**In English** (`vf new --skill ranking --language English …`): the voice, the subtitle lines
and the timing switch to English by themselves; the rules above hold, counted in words ("English
films" in `types/explainer/README.md`): a count of Chinese characters is about two-thirds as many
English words (a line of 15 characters ≈ 10 words), a title row of 2–8 characters ≈ 1–4 words. Write
plain spoken English, numbers in digits as they should be shown (500 million, 1,300, 3.9%), units as
words (kilometers, not km); `kicker`, `title`, `label` and item names in English too. Say rank,
name, figure: "Number 4: Neptune, about 49,500 kilometers across, nearly 4 times as wide as Earth."
`kicker` "TOP 5", payoff `kicker` "Bonus"; a tier board's rows default to S A B C D (give `tiers`
for others, the same on every tier shot). Voice Ryan (skill.json `languages.English`).

## Look and voice (already set by `vf new`)

- style `bold` (撞色)
- voice: 曼波, the default of every skill (a new project already has it: leave `--speaker` out; it is said one way, so `instruct` and `tone` do nothing). This skill's own voice, when the user asks for it: Vivian: 热情有活力，像在主持盘点节目，揭晓时加重语气; played at 1.24× (keep it); silence around lines cut (trim); loudness -14 LUFS
- music under the voice: Voice Over Under — Kevin MacLeod (incompetech.com), CC BY 4.0, 22 dB under it (keep it, or `vf music` for another piece of the same kind)
- subtitles at most 13 characters a line
- 0.15 s between lines


## Motion-graphics components

Besides the layouts above, any shot can use one of the 41 motion-graphics components (number roll, ring, pie, race, gauge, VS, before/after, funnel, clock, calendar, relation map, flow, mind map, flight map, chat, post, news card, document, search box, danmaku, name card, split screen, checklist, highlight, photo callout, phone frame and more). Each has its own landscape and portrait design and follows the film's look. Put the component name in the shot's `layout` and fill its fields; the [component catalog](../../types/explainer/components/CATALOG.md) lists every one with its fields and limits. Preview with `python3 scripts/components.py sheet --style <look> --ratio <16:9|9:16> --only <names> -o sheet.jpg`. Pick a component when it says the beat better than a photo: a share, a ranking, a before/after, a conversation, a document. Don't use the same one more than twice in a film.

## Examples

Finished scripts made with this skill: learn their look, their layouts and how a shot is built, never their words. One marked *older* was made before the opening and pace rules of references/story.md (its first seconds and its pace are slower than they now ask): take only its look.

- `examples/planets.json` — 太阳系最大的五颗行星 (8 shots) *older*
- `examples/planets-wide.json` — 太阳系最大的五颗行星（横屏） (8 shots) *older*
- `examples/vitamin-c.json` — 水果维C从夯到拉 (9 shots) *older*
- `examples/deep-divers.json` — 一口气，谁潜得最深？ (21 shots)
