---
name: vf-what-if
description: "假如推演（ViralFactory 技能）：一个“假如”的设定，按天推演下去，扁平动画讲完一个世界的变化。把一个“假如……每天……”的设定一天天推下去：角落里的计数器一直在跳，扁平卡通场景（代码画的房间、商店、城市、太空，简笔小人、图标、价签）讲每一步后果，一个收“日报”的旁观者反复登场。没有配音，字幕讲故事，配欢快的放克音乐。适合脑洞推演、经济常识、科技与生活的连锁反应。 Makes a video told in subtitles over music, no voice (16:9, MP4, one to three minutes) from a topic or the user's own script: flat scenes drawn by code, a counter, subtitles and music. Use it when the user asks for a 假如推演 video, a video like its examples, or names this skill. Needs the ViralFactory runtime (vf)."
---

# 假如推演 (what-if) — a ViralFactory skill

一个“假如”的设定，按天推演下去，扁平动画讲完一个世界的变化。把一个“假如……每天……”的设定一天天推下去：角落里的计数器一直在跳，扁平卡通场景（代码画的房间、商店、城市、太空，简笔小人、图标、价签）讲每一步后果，一个收“日报”的旁观者反复登场。没有配音，字幕讲故事，配欢快的放克音乐。适合脑洞推演、经济常识、科技与生活的连锁反应。

## Make a video with it

The runtime is `vf`: `python3 <viralfactory>/scripts/vf.py`, where `<viralfactory>` is the
`viralfactory` skill (installed beside this one, or wherever `$VF_ROOT` points). If it is
missing, tell the user this skill needs ViralFactory installed; do not imitate it by hand.

1. Start: `vf new DIR --skill what-if` with `--topic "…"` (you write the script) or
   `--script FILE` (the user's own words, kept word for word). `--ratio` one of
   16:9. Not installed? Pass this folder's path to `--skill` instead of the id.
2. Write `DIR/explainer.json` by the rules below and the explainer guide
   (`<viralfactory>/types/explainer/README.md`, "Scenes"): one shot per subtitle line, its
   scene (set, people, props, tags) or layout, the counter. Facts must be right.
3. Check it: `python3 <viralfactory>/scripts/explainer.py check DIR`, and look at a few shots:
   `python3 <viralfactory>/scripts/explainer.py still DIR s05` (a JPG in `DIR/render/`).
4. Make it: `vf make DIR` → `DIR/final.mp4` (render, subtitles, music, export; a few minutes).
   `vf open DIR` is the editor: preview, change any shot, chat, export again.

Nothing costs money and nothing leaves the machine (the flat icon set is fetched once). Show the
user the film and the script shot by shot when done.

## How to write it

A "假如" story told day by day: one impossible change, followed through until the world looks
different, in flat cartoon scenes drawn by code, with a counter in the corner that keeps ticking.
No voice: the subtitles carry the script over bright funk music. 16:9, 1.5–3 minutes. Good
premises change one thing and leave the rest alone: 假如人每天少睡1%、假如电池每天进步1%、假如
地球每天变暖0.1度、假如钱每天贬值1%、假如所有人突然能听懂动物说话、假如月亮消失了.

The premise must be the user's (or one you propose and they accept). Never reuse a premise, a
script, characters or counters from a video you were shown as a reference.

Structure (30–50 lines, one line a shot):
1. Hook (1–2 lines): the premise as a `scene` `title` in two lines, the change marked
   (`假如人类的睡眠\n每天**少 1%**`), over a big set (`space` with `planet: earth`, `night`,
   `city`). The counter (`hud`) starts here at day 0.
2. Set-up (3–5 lines): who "你" are in this world (age, job, where), in one or two scenes with
   the same person (`k`); the one rule, as two `tag` cards around a prop (`少睡 1%` / `照样精神`);
   the maths once, as a `line` or `chart` (1% a day doubles in 70 days, ×37.8 in a year;
   −1% a day halves in 69 days, leaves 2.6% after a year).
3. The observer (1–2 lines): someone who receives a daily report on the change and reacts to
   it: a company whose business depends on the old world, an institute, an alien fleet. Show
   them in `control` with a `screen` (`title`: 「…日报」, `note`: the day, `value`: the
   number they watch, counting from the last report). They come back at every milestone with
   a stronger reaction in their pose and a speech bubble (看了一眼 → 皱眉 → 坐不住 → 改行 /
   求和): the running gag that keeps the pace.
4. Escalation (15–25 lines): time stamps in order (第7天, 第30天, 第70天, 第1年 …), each line
   one concrete consequence a viewer can picture: a price, a queue, a job, a law, a new habit.
   Alternate the big world (city, office, lab, shop) with "你". Put the day in the line
   ("第30天：…") and in the counter. Prices as `price` tags (old struck through), rules as a
   `sign`, a topic word as the `kicker`, one big figure as `number`.
5. The "but" (2–3 lines, somewhere in the middle): what does not speed up with the change and
   holds it back (attention, factories, laws, physics). It makes the story believable.
6. The turn (3–5 lines): the balance flips; the observer's last report, its biggest number.
7. Ending (2–3 lines): back to "你" in a small personal moment that the change could not touch,
   and a last line that lands softly or as a joke; the old plan as a `strike` tag. No channel
   name, no "关注我".

Lines and pace:
- 8–22 characters a line (most 10–16), one fact or one event each. A line stays up as long as
  it takes to read (6.5 characters a second, at least 1.6 s): 30 lines make about 90 seconds,
  45 lines about 2 minutes.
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

Facts:
- The premise is invented; everything around it must be true today: population, prices, how
  long things take, what the science says. Work the numbers out (compound growth: (1.01)^n) and
  keep them consistent from shot to shot and in the counter.
- Speculation stays plausible and is told as a story, never as a forecast with fake statistics.
- No real brand, company or person as the observer or as "你".

**In English** (`vf new DIR --skill what-if --language English …`): the voice, the subtitle lines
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

- `examples/sleep.json` — 假如人类每天少睡1% (27 shots)
- `examples/battery.json` — 假如电池每天进步1% (35 shots)
