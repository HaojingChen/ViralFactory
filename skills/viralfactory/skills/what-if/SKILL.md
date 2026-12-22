---
name: vf-what-if
description: "假如推演（ViralFactory 技能）：一个“假如”的设定，推成一场天马行空的冒险：有对手、有倒计时、有反转。把一个“假如”的设定推成一个故事：一条规则，加上让它要命的东西（对手、倒计时、连锁反应、一个两难的选择），一路升级到天马行空的尺度，中间撞墙，再被规则本身带出的反转翻盘。开头一秒就抛出赌注，角落里的计数器一直在跳，扁平卡通场景（代码画的房间、商店、城市、太空，简笔小人、图标、价签）讲每一步。没有配音，字幕讲故事，配欢快的放克音乐。适合脑洞推演、反转故事、科技与生活的连锁反应。 Makes a video told in subtitles over music, no voice (16:9, MP4, two to three and a half minutes; or a voiced 9:16 cut of about 90–110 seconds for phones) from a topic or the user's own script: flat scenes drawn by code, a counter, subtitles and music. Use it when the user asks for a 假如推演 video, a video like its examples, or names this skill. Needs the ViralFactory runtime (vf)."
---

# 假如推演 (what-if) — a ViralFactory skill

一个“假如”的设定，推成一场天马行空的冒险：有对手、有倒计时、有反转。把一个“假如”的设定推成一个故事：一条规则，加上让它要命的东西（对手、倒计时、连锁反应、一个两难的选择），一路升级到天马行空的尺度，中间撞墙，再被规则本身带出的反转翻盘。开头一秒就抛出赌注，角落里的计数器一直在跳，扁平卡通场景（代码画的房间、商店、城市、太空，简笔小人、图标、价签）讲每一步。没有配音，字幕讲故事，配欢快的放克音乐。适合脑洞推演、反转故事、科技与生活的连锁反应。

## Make a video with it

The runtime is `vf`: `python3 <viralfactory>/scripts/vf.py`, where `<viralfactory>` is the
`viralfactory` skill (installed beside this one, or wherever `$VF_ROOT` points). If it is
missing, tell the user this skill needs ViralFactory installed; do not imitate it by hand.

1. Start: `vf new --skill what-if` with `--topic "…"` (you write the script) or
   `--script FILE` (the user's own words, kept word for word). `--ratio` one of
   16:9 (the default: silent, landscape) or 9:16 (a voiced, vertical cut for phones; "A vertical, voiced cut" below).
   Not installed? Pass this folder's path to `--skill` instead of the id.
2. With `--topic`, choose the angle first (`<viralfactory>/references/topics.md`; propose a few when the
   topic is broad), then outline the story in `DIR/story.md` by `<viralfactory>/references/story.md` (the
   hook and frame 0, the first payoff by 8 s, what pushes back, the turn, the ending) and pass its checks. Then
   write `DIR/explainer.json` by the rules below and the explainer guide
   (`<viralfactory>/types/explainer/README.md`, "Scenes"): one shot per subtitle line, its
   scene (set, people, props, tags) or layout, the counter. Facts must be right.
3. Check it: `python3 <viralfactory>/scripts/explainer.py check DIR`, and look at a few shots:
   `python3 <viralfactory>/scripts/explainer.py still DIR s05` (a JPG in `DIR/render/`).
4. Plan: give each shot a `brief` (one plain sentence in the user's language: what is on screen and what
   happens), then `vf plan DIR`: a still of every shot, storyboard sheets in `DIR/plan/`, the first three
   seconds (`DIR/plan/opening.jpg`) and a 创作规划 card in the editor's chat. With a script you wrote, first
   `vf plan DIR --draft` and have a fresh viewer judge it (`<viralfactory>/references/viewer-review.md`); fix
   what it flags, then plan. Show the user the storyboard (outside the editor, the sheets' paths) and end your
   turn: make nothing before their yes (the card's 开始制作, or yes in words, recorded with `card.py decide`).
   On 要改, change what they asked and plan again. On 按修改重出规划 (their edits on the shots), run
   `vf apply-plan DIR`, give the changed shots their briefs and pictures, and plan again.
5. Make it: `vf make DIR` → `DIR/final.mp4` (render, subtitles, music, export; a few minutes).
   `vf open DIR` is the editor: preview, change any shot, chat, export again.

Nothing costs money and nothing leaves the machine (the flat icon set is fetched once). Show the
user the film and the script shot by shot when done.

## How to write it

A "假如" adventure told over time: one impossible rule, something at stake with a clock on it,
followed through months and years until the world, and whoever was against it, is unrecognisable.
Flat cartoon scenes drawn by code, a counter in the corner that keeps ticking, no voice: the
subtitles carry the script over bright funk music. 16:9, 2–3.5 minutes.

**A vertical, voiced cut** (`--ratio 9:16`). Choose it when the film is for a phone feed (抖音, 视频号, 小红书,
Shorts), when the user asks for 竖屏 or 配音, or for a premise that wants a fast telling: a voice holds a scrolling
viewer where words alone do not. The story rules below all hold, tighter: 40–45 lines, 90–110 seconds, the
first payoff by about 5 s. What changes:
- **Voice on, for this project** (explainer.json `voice`, not the skill): drop `off`, `read_cps` and `read_min`; speaker
  曼波, the default of every skill (`rate` 1.15, `trim: true`; it is said one way, so no `instruct` or `tone`). When the
  user asks for another voice: a preset speaker who can tell a tall tale (Dylan, young and clear; or Vivian), `instruct` for the overall voice
  ("年轻男声，语速偏快，口语化，像在给朋友讲一个离谱又好玩的脑洞"), `rate` about 1.05–1.1, `trim: true`, `flow` left off
  (it slows a fast film), and a `tone` at each beat (the hook, the first payoff, the opponent's plan, the climb, the wall, each turn, the
  ending). Lines are written as said (百分之一, 第三百零四天); the subtitles show digits (`cn_digits.py`).
  `music.under` about 18 instead of `volume`.
- **Subtitles for a phone**: `subtitles.max_chars` about 13 and the look's `subtitles` at `y` 0.8, `size` about
  0.064, so they sit on the drawn floor under the action, clear of the platform's own text at the bottom.
- **Scenes in portrait** are composed for the tall frame by themselves (floor at 0.76, sets, report screens and
  text sized for the width, tags kept inside the frame; the counter a little larger and lower). Sizes are still
  shares of the height: "你" at `size` 0.2–0.42 reads a face on a phone; props 0.1–0.4; keep words away from the
  top-left counter (y < 0.16) and the subtitle band (y 0.74–0.86).
- **Each rung its own spectacle shot**, low and close where the premise allows (你 beside a mouse taller than you,
  a raindrop as tall as you), and every count drawn as a count (几亿只猫: rows of cats; 18只猫: 18 cats).
- The 16:9 film and the vertical cut are separate projects; a reframed 16:9 film (`vf reframe --ratio 9:16`) is a
  start, but a vertical cut is written again for its pace, not only redrawn.

The premise must be the user's (or one you propose and they accept). Never reuse a premise, a
script, characters, an opponent or counters from a video you were shown as a reference.
Of this skill's examples, 假如人类每天缩小1% shows a story that climbs and turns (but opens slowly: its
first consequence comes at 27 s, where the rules below ask for 10); 每天少睡1% and 电池每天进步1% are older
and flat (consequences without an opponent or a turn): take only their layouts. Do not make every 假如
the shrink film with another noun: choose the engine for the premise.

**The story** (`<viralfactory>/references/story.md`; outline it in `DIR/story.md` first). A 假如
video is watched to the end for one reason: the viewer wants to know how far it goes and who wins.
A list of sensible consequences, each the size of the last, inside one year of daily life, is the
failure to avoid.

**Choose an engine** for the premise, and say which in `story.md`:
- **对手 + 倒计时** (a rival and a clock): something that wins when the rule runs its course (楼下的猫等着
  人类变得比老鼠还小); a counter counts down to it; the rule itself turns it. The shrink film.
- **连锁反应** (dominoes): one change topples one part of life after another, each rung a new world
  (电价 → 工厂 → 城市 → 国界 → 星际航行); no villain, the danger is the last domino; the turn is a domino that
  comes back around and saves the first.
- **换个视角** (the other side): told by whoever the rule hits hardest or helps most (a cat, a mosquito,
  the moon, an alien inspector), who thinks it is winning; the turn is the moment it finds out it needs us.
- **两难 / 赌局** (a deal): the viewer is offered the rule as a bargain (每天多活1小时，代价是……) and the
  film plays out what they would win and lose; the turn shows the price was the gift, or the reverse;
  end on the question back to the viewer ("你换不换？").

Whatever the engine:
- **A rule and a clock.** The rule changes one thing (每天进步1%、每天缩小1%、每天远离1公里). The
  clock is what makes it matter: an opponent on its way (an invented alien fleet, an asteroid, an
  ice age, a giant monopoly), a deadline, a danger that grows with the rule itself (人越来越小，
  楼下的猫越来越大). The hook names both: "假如从今天起，人类每天缩小1%\n楼下的猫，还能忍几天？".
- **Someone reacts.** A face the viewer reads at each milestone, more strongly each time (看了一眼 →
  皱起眉头 → 坐不住了 → 吓出一身汗 → 认输): the running gag. A daily report in a `control` room is one way
  (the shrink film's); a neighbour, a pet, a news anchor, the moon itself are others. The counter shows
  the clock beside the rule (时间 / the rule's number / 倒计时 or the opponent's view).
- **Its own spectacle.** Every premise has a picture only it can make (人比猫爪还小，站在猫爪边上;
  整座城市搬进一个鞋盒); build two or three shots around it, low and close, "你" big enough to read a face.
- **The ladder climbs to the sky.** Months, then years. 你的生活 → 你的街 → 整座城 → 全国 →
  全人类 → 地球 → 太空、另一颗星. Each rung one picture nobody has seen (一栋楼住下整座城、
  一粒米够一家人吃三天、整个城市搬进一个鞋盒). The last third is the biggest.
- **The wall.** Somewhere past the middle, what the rule cannot reach (a law of physics, a lock the
  opponent holds, the one thing that does not change) and the opponent seems to win: the low point.
  The observer relaxes; the viewer worries.
- **The turn comes from the rule.** Something small, planted early in a line that seemed to be
  about something else, also follows the rule, and it breaks the wall (人越小，火箭越轻：一枚
  烟花大的火箭，就能送一百人上太空). Two turns are better than one; the second can flip who needs whom.
- **"你" is in the middle of it.** A small, concrete life (28岁，在城里送外卖); the rule costs
  you something early (电动车骑不动了，你丢了工作), gives it back bigger later, and you have a hand
  in the turn (the key idea is yours, the first ship leaves from your town, your kid finds it).
- **The ending is clever or kind, not only a win.** The opponent's own problem solved, a truce, a
  joke on the old world; then back to 你 in one small image that calls back the opening, and a
  short last line. No channel name, no "关注我".

Structure (45–70 lines, one line a shot). The opening is held to `references/story.md`: the hook
line at most 16 characters with its picture already on screen at frame 0, and the first payoff
(`"beat": "payoff"`) starting by 10 s:
1. Hook (1–2 lines): the rule and the stake as a `scene` `title` in two lines, the change marked
   (`假如人类每天\n**缩小 1%**`), over a big set (`space` with `planet: earth`, `night`, `city`),
   or a cold open on the film's wildest picture ("一粒米，够一家人吃三天") before going back.
   The counter (`hud`) starts here at day 0, with the clock's row.
2. The first payoff (1–2 lines, by 10 s): the rule's first visible effect, the first jump of the
   counter or the cold open's picture. Mark it `"beat": "payoff"`.
3. Set-up, folded in fast (2–4 lines): the opponent or the danger and its clock; who "你" are (age,
   job, where), in one or two scenes with the same person (`k`); the maths once, as a `line` or
   `chart` (1% a day doubles in 70 days, ×37.8 in a year, ×1428 in two; −1% a day halves in 69 days,
   leaves 2.6% after a year). Whoever reacts appears here, and comes back at every milestone.
4. The first rungs (8–12 lines): time stamps in order (第7天, 第30天, 第70天 …), each line one
   concrete consequence a viewer can picture: a price, a queue, a job, a law, a new habit. 你
   loses something here. Alternate the big world (city, office, lab, shop) with 你.
5. Getting big (8–14 lines): the years; the rule reaches energy, cities, countries, space.
6. The wall (4–8 lines): what the rule cannot fix; the opponent seems to win; the observer at ease.
7. The turn (6–10 lines): the planted thing pays off; the opponent panics; the biggest numbers.
8. The ending (5–10 lines): the clever or kind resolution at the largest scale, then 你 in one small
   moment that calls back the opening; the old plan or the old fear as a `strike` tag.

Lines and pace:
- 8–22 characters a line (most 10–16), one fact or one event each. The picture shows what the line
  says, never against it: a scary line gets a scared pose and a dark set, not a smiling face; "几亿只猫"
  is a crowd or a number shot, not three cats; a family "in" a box is drawn inside it. A line stays up as long as
  it takes to read (6.5 characters a second, at least 1.6 s): 45 lines make about 2 minutes,
  65 lines about 3.
- Write numbers in digits (第70天, 307亿, ×0.49). Keep units the same all through.
- The counter: 2–3 rows, `[label, value]`: the time (第 N 天), the changing quantity, and one
  consequence (a total, a countdown). Give a new `hud` whenever the time stamp moves; leave it
  out to keep the last one; `"hud": false` on the very last shot.

Scenes (types/explainer/README.md, "Scenes"):
- Almost every shot is a `scene`. One idea a scene: one or two people, two or three props,
  one or two tags. A crowd (`n`: 3–5) for "everyone".
- Sets: home moments in `room`; work in `office`; science in `lab`; buying and selling in `shop`
  (`sign`: the shop's name); public life in `city` or `street`; night life in `night`; nature in
  `field` or `sea`; the big picture in `space`; the observer in `control`.
- People: give "你" and the observer a fixed `k` and `hair` so they are the same person in every
  shot. Poses tell the feeling: `cheer`, `shrug`, `think`, `sad`, `point`, `phone`, `walk`.
- Props: flat icons (`python3 <viralfactory>/scripts/icons.py search WORD`, English words:
  bed, alarm-clock, laptop, money-bag, rocket, robot, house). Put them where they would be
  (a bed on the floor: `y` 0.75–0.8 and `float: false`), not in a row in the air.
- Tags: `price` for a price that changed, `sticker` for a time or a slogan, `label` for a word,
  `sign` for a list of rules or fares, `badge` for one round figure, `strike` for an old plan.
- Shots change with a hard cut; give `"transition": "dissolve"` only to a shot where the story
  moves to a new place or a new phase (2–4 in a film). A `line`, `chart` or `number` shot every 6–8 scenes gives
  the maths a place.

Facts and imagination:
- The rule is invented; the world it starts from is today's (population, prices, how long things
  take, what the science says), and the arithmetic of the rule ((1.01)^n) is worked out and kept
  the same from shot to shot and in the counter.
- Everything that follows may be wild, as long as it follows from the rule: invent, exaggerate,
  make it visual and funny. It is told as a story, never as a forecast with fake statistics.
- The opponent is invented (or an archetype: 外星舰队, 小行星, 冰河期), never a real brand, company,
  person or another work's characters; so is "你".

**In English** (`vf new --skill what-if --language English …`): the voice, the subtitle lines
and the timing switch to English by themselves; the rules above hold, counted in words ("English
films" in `types/explainer/README.md`): a count of Chinese characters is about two-thirds as many
English words (a line of 15 characters ≈ 10 words), a title row of 2–8 characters ≈ 1–4 words. Write
plain spoken English, numbers in digits as they should be shown (500 million, 1,300, 3.9%), units as
words (kilometers, not km); `kicker`, `title`, `label` and item names in English too. No voice: a
line stays up as long as it takes to read, 14 letters a second plus 0.4 s (at least 1.6 s), so keep
lines to 5–14 words, numbers in digits; the premise as "What if you slept\n**1% less** every day?".

## Look and voice (already set by `vf new`)

- its own look (`explainer.look` in skill.json), from style `pop`; background solid #ece9e2; fonts title sans, body sans, number sans; accent #d9485f
- no voice (voice.off): each line stays up 6.5 characters a second, at least 1.6 s; music at full level
- music: Got Funk — Kevin MacLeod (incompetech.com) / Wikimedia Commons / CC BY 3.0 (keep it, or `vf music` for another piece of the same kind)
- subtitles at most 22 characters a line
- 0 s between lines


## Motion-graphics components

Besides the layouts above, any shot can use one of the 41 motion-graphics components (number roll, ring, pie, race, gauge, VS, before/after, funnel, clock, calendar, relation map, flow, mind map, flight map, chat, post, news card, document, search box, danmaku, name card, split screen, checklist, highlight, photo callout, phone frame and more). Each has its own landscape and portrait design and follows the film's look. Put the component name in the shot's `layout` and fill its fields; the [component catalog](../../types/explainer/components/CATALOG.md) lists every one with its fields and limits. Preview with `python3 scripts/components.py sheet --style <look> --ratio <16:9|9:16> --only <names> -o sheet.jpg`. Pick a component when it says the beat better than a photo: a share, a ranking, a before/after, a conversation, a document. Don't use the same one more than twice in a film.

## Examples

Finished scripts made with this skill: learn their look, their layouts and how a shot is built, never their words. One marked *older* was made before the opening and pace rules of references/story.md (its first seconds and its pace are slower than they now ask): take only its look.

- `examples/shrink-tall.json` — 假如人类每天缩小1%（竖屏配音版） (41 shots)
- `examples/shrink.json` — 假如人类每天缩小1% (62 shots) *older*
- `examples/sleep.json` — 假如人类每天少睡1% (27 shots) *older*
- `examples/battery.json` — 假如电池每天进步1% (35 shots) *older*
