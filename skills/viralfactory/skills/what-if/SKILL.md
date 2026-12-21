---
name: vf-what-if
description: "假如推演（ViralFactory 技能）：一个“假如”的设定，推成一场天马行空的冒险：有对手、有倒计时、有反转。把一个“假如……每天……”的设定推成一个故事：一条规则加一个倒计时，一个对手每次登场都更慌，从你的房间一路升级到城市、全人类和太空，中间撞墙，再被规则本身带出的反转翻盘。角落里的计数器一直在跳，扁平卡通场景（代码画的房间、商店、城市、太空，简笔小人、图标、价签）讲每一步。没有配音，字幕讲故事，配欢快的放克音乐。适合脑洞推演、反转故事、科技与生活的连锁反应。 Makes a video told in subtitles over music, no voice (16:9, MP4, two to three and a half minutes) from a topic or the user's own script: flat scenes drawn by code, a counter, subtitles and music. Use it when the user asks for a 假如推演 video, a video like its examples, or names this skill. Needs the ViralFactory runtime (vf)."
---

# 假如推演 (what-if) — a ViralFactory skill

一个“假如”的设定，按天推演下去，扁平动画讲完一个世界的变化。把一个“假如……每天……”的设定一天天推下去：角落里的计数器一直在跳，扁平卡通场景（代码画的房间、商店、城市、太空，简笔小人、图标、价签）讲每一步后果，一个收“日报”的旁观者反复登场。没有配音，字幕讲故事，配欢快的放克音乐。适合脑洞推演、经济常识、科技与生活的连锁反应。

## Make a video with it

The runtime is `vf`: `python3 <viralfactory>/scripts/vf.py`, where `<viralfactory>` is the
`viralfactory` skill (installed beside this one, or wherever `$VF_ROOT` points). If it is
missing, tell the user this skill needs ViralFactory installed; do not imitate it by hand.

1. Start: `vf new --skill what-if` with `--topic "…"` (you write the script) or
   `--script FILE` (the user's own words, kept word for word). `--ratio` one of
   16:9. Not installed? Pass this folder's path to `--skill` instead of the id.
2. With `--topic`, outline the story first in `DIR/story.md` by `<viralfactory>/references/story.md`
   (the question, what pushes back, the ladder, the turns, the ending) and pass its ten checks. Then
   write `DIR/explainer.json` by the rules below and the explainer guide
   (`<viralfactory>/types/explainer/README.md`, "Scenes"): one shot per subtitle line, its
   scene (set, people, props, tags) or layout, the counter. Facts must be right.
3. Check it: `python3 <viralfactory>/scripts/explainer.py check DIR`, and look at a few shots:
   `python3 <viralfactory>/scripts/explainer.py still DIR s05` (a JPG in `DIR/render/`).
4. Plan: give each shot a `brief` (one plain sentence in the user's language: what is on screen and what
   happens), then `vf plan DIR`: a still of every shot, storyboard sheets in `DIR/plan/` and a 创作规划 card
   in the editor's chat. Show the user the storyboard (outside the editor, the sheets' paths) and end your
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

The premise must be the user's (or one you propose and they accept). Never reuse a premise, a
script, characters, an opponent or counters from a video you were shown as a reference.
Of this skill's examples, 假如人类每天缩小1% shows the story to aim for; 每天少睡1% and 电池每天进步1%
are older and flat (consequences without an opponent or a turn): take only their layouts.

**The story** (`<viralfactory>/references/story.md`; outline it in `DIR/story.md` first). A 假如
video is watched to the end for one reason: the viewer wants to know how far it goes and who wins.
A list of sensible consequences, each the size of the last, inside one year of daily life, is the
failure to avoid. Build it like this:
- **A rule and a clock.** The rule changes one thing (每天进步1%、每天缩小1%、每天远离1公里). The
  clock is what makes it matter: an opponent on its way (an invented alien fleet, an asteroid, an
  ice age, a giant monopoly), a deadline, a danger that grows with the rule itself (人越来越小，
  楼下的猫越来越大). The hook names both: "假如从今天起，人类每天缩小1%\n楼下的猫，还能忍几天？".
- **The observer is the opponent's face.** Someone who receives the daily report and reacts, more
  strongly at each milestone (看了一眼 → 皱起眉头 → 坐不住了 → 吓出一身汗 → 认输): the running gag. The
  counter shows the clock beside the rule (时间 / the rule's number / 倒计时 or the opponent's view).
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

Structure (45–70 lines, one line a shot):
1. Hook (1–2 lines): the rule and the clock as a `scene` `title` in two lines, the change marked
   (`假如人类每天\n**缩小 1%**`), over a big set (`space` with `planet: earth`, `night`, `city`).
   The counter (`hud`) starts here at day 0, with the clock's row.
2. Set-up (3–6 lines): the opponent and its clock; who "你" are (age, job, where), in one or two
   scenes with the same person (`k`); the one rule as two `tag` cards around a prop; the maths
   once, as a `line` or `chart` (1% a day doubles in 70 days, ×37.8 in a year, ×1428 in two;
   −1% a day halves in 69 days, leaves 2.6% after a year).
3. The observer (1–2 lines): in `control` with a `screen` (`title`: 「…日报」, `note`: the day,
   `value`: the number they watch). It comes back at every milestone, reacting more each time,
   in its pose and a speech bubble.
4. The first rungs (8–12 lines): time stamps in order (第7天, 第30天, 第70天 …), each line one
   concrete consequence a viewer can picture: a price, a queue, a job, a law, a new habit. 你
   loses something here. Alternate the big world (city, office, lab, shop) with 你.
5. Getting big (8–14 lines): the years; the rule reaches energy, cities, countries, space.
6. The wall (4–8 lines): what the rule cannot fix; the opponent seems to win; the observer at ease.
7. The turn (6–10 lines): the planted thing pays off; the opponent panics; the biggest numbers.
8. The ending (5–10 lines): the clever or kind resolution at the largest scale, then 你 in one small
   moment that calls back the opening; the old plan or the old fear as a `strike` tag.

Lines and pace:
- 8–22 characters a line (most 10–16), one fact or one event each. A line stays up as long as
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

## Examples

Finished scripts made with this skill: follow their rhythm and layouts, not their words.

- `examples/shrink.json` — 假如人类每天缩小1% (62 shots)
- `examples/sleep.json` — 假如人类每天少睡1% (27 shots)
- `examples/battery.json` — 假如电池每天进步1% (35 shots)
