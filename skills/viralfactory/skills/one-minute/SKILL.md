---
name: vf-one-minute
description: "一分钟看懂（ViralFactory 技能）：新闻快报的节奏，讲清一件事的来龙去脉。红色栏目条、进度线，真实的老照片、地图和影像，图表跟着解说一项项出来，像资讯快报一样干脆。适合讲一个规则、一个制度、一件事的由来。 Makes a voice-over explainer video (9:16/16:9, MP4, about a minute) from a topic or the user's own script: a local TTS voice, real pictures, code-drawn shots and subtitles. Use it when the user asks for a 一分钟看懂 video, a video like its examples, or names this skill. Needs the ViralFactory runtime (vf)."
---

# 一分钟看懂 (one-minute) — a ViralFactory skill

新闻快报的节奏，讲清一件事的来龙去脉。红色栏目条、进度线，真实的老照片、地图和影像，图表跟着解说一项项出来，像资讯快报一样干脆。适合讲一个规则、一个制度、一件事的由来。

## Make a video with it

The runtime is `vf`: `python3 <viralfactory>/scripts/vf.py`, where `<viralfactory>` is the
`viralfactory` skill (installed beside this one, or wherever `$VF_ROOT` points). If it is
missing, tell the user this skill needs ViralFactory installed; do not imitate it by hand.

The work goes as in "The order of work" of the explainer guide (`<viralfactory>/types/explainer/README.md`): read
that page first. Where a rule below differs from it, the rule below wins. For this skill:

1. Start: `vf new --skill one-minute` with `--topic "…"` or `--script FILE`; `--ratio` one of 9:16, 16:9. Not
   installed? Pass this folder's path to `--skill` instead of the id.
2. With `--topic`: the angle, `DIR/story.md` and its checks (`<viralfactory>/references/topics.md`,
   `story.md`), then `DIR/explainer.json` by the rules below. Facts must be right.
3. Pictures: `vf pictures DIR`, the sheet, `vf pick`, a verdict for every pick (`vf review`). Clips the same way:
   `vf pictures DIR --videos --only s02,s04`.
4. Plan: `vf plan DIR --draft` and a fresh viewer, then `vf plan DIR`; make nothing before the user's yes.
5. Make: `vf make DIR`, fix what it reports, and look at a frame of every shot before you hand it over.

## How to write it

A news-bulletin explainer: one question, the history or the rule behind it, in 35–45
seconds. Tone: crisp and neutral, like an anchor; dates and names exact.

**The story** (`<viralfactory>/references/story.md`): the question everyone is asking; the hidden
turning point behind it, told as a moment (a date, a decision, who and why); one fact that turns the
obvious reading; the ending is what it means for "你", in one line.

Set `brand` (the bar's name; default 一分钟看懂, or the user's column name) in explainer.json.
Set `date` (e.g. 3月8日) only when the film is news of that day; without it the bar shows none.

Structure (beats, 14–24 shots in all, about 190–230 characters). A new picture every 2–3 seconds (`<viralfactory>/references/story.md`, "Pace"): a beat below is one to three shots, each a clause of 8–16 characters with its own picture; mark the shot where the first surprise lands `"beat": "payoff"` (it starts by 8 s):
1. Hook (1 line): the question, over a real picture of the subject: `photo` (full frame) or
   `headline` with a clip. The title is the question, its key figure in `**…**`.
2. Background (2–3 lines): where it started, each over a real picture or clip: `photo`,
   `split` (a picture with its explanation in `label`), `headline`.
3. The rule or the turning point (2–4 lines), drawn while the voice speaks: `chart` (a few
   quantities), `steps` (a rule in 2–4 parts), `timeline` (2–5 dates), `route` (stops on a
   map), `line` (a value that changes). Give each an `image` of the period (a document, a map,
   an object): the news look frosts it behind the drawing.
4. Proof or today (1–2 lines): a real document, place or map (`split`, `photo`).
5. Payoff (1 line): the answer in one line over a picture (`photo`), with the kicker
   `关注<brand>` (关注一分钟看懂) and `"pause_after": 0.6`. The film ends there: no separate
   关注 card or `cover` after it.

Rules:
- Only things that are well documented; when a popular story is a legend or a myth, say so
  (传说…). Every date, number and name must be checkable. No made-up news: if the user asks
  for current news, work only from sources they give or that you can read and cite.
- Every shot shows something real: a picture, a clip, or a drawn chart, steps, timeline, route
  or line. Word cards (`qa`, `quote`, `list`, `keyword`, `number`, `compare`) come out as grey
  text pages in this look; do not use them. No `cover` either: the hook is a `photo` or
  `headline`, the payoff a `photo`.
- Two or three moving clips a film, where the line is about something that moves (old film
  footage, the Earth turning, snow falling). A wide clip goes in `split` or `headline`; full
  frame (`photo`) only for an upright clip, or a 4K one cropped to 1080×1920. A `headline`
  picture or clip also gets `"zoom": 1.001, "focus": [0.5, 1]`: its slow push then grows
  upward, under the red bar, and never shows a hard edge above the title.
- Drawn layouts bring each item up as the voice names it (its label, text or value heard in
  the line). Name the items in the line, in their order, the first one early. An item the
  line does not name gets `"at"` (seconds into the shot, e.g. `{"label": "二月", "value": 28,
  "at": 3.8}`); without it the item comes late and the panel stays half empty.
- `label` adds a fact (a reason, a number, who someone was); never repeat the spoken line:
  the subtitle already shows it. Titles 2–12 characters a row, no full stop at the end; break
  a long phrase yourself with `\n`.
- Numbers: write the line as said (一九〇〇年); the subtitle shows digits (1900年). When a title
  shows a month in words (二月), add `"show": {"二月": "二月"}` so the subtitle matches it.
- Pictures and clips: Wikimedia Commons, NASA and NOAA (public domain), museum open access
  (CC0). Credit every CC BY / CC BY-SA file in the shot's `credit` (it is listed in `cite.md`,
  never on the picture) and keep its `source` (page, license) for every file, public domain too. Public-domain
  historical portraits are fine; no living person's likeness, and no face in a story that is
  not about that person.
- Before handing over, look at a frame of each shot and at the drawn shots while they come
  up: every item up by the time the voice names it, nothing cut off, subtitles not splitting a
  word, the payoff title clear of the subtitles.

**In English** (`vf new --skill one-minute --language English …`; the rules are in
`<viralfactory>/types/explainer/guides/english.md`). News pace:
lines of 8–20 words; `brand` in English (the news header says "Daily Brief" when it has none).

## Look and voice (already set by `vf new`)

- style `news` (新闻): light page, red bar with `brand`, a progress line; drawn layouts over
  a frosted picture
- voice: 曼波, the default of every skill (a new project already has it: leave `--speaker` out; it is said one way, so `instruct` and `tone` do nothing). This skill's own voice, when the user asks for it: Serena: 像新闻主播一样字正腔圆，语速适中偏快，干脆利落; `rate` 1.0, `trim` on (pauses
  inside a line 0.15 s), `gap` 0.15 between lines: about 5 characters a second
- subtitles at most 15 characters a line; a see-through plate comes behind them by itself over
  light or busy pictures
- music: Easy Lemon (Kevin MacLeod, CC BY 3.0, from Wikimedia Commons), 20 dB under the voice
  while it speaks, fading out over the film's last 1.2 s, credited in the film; another piece
  only if it is CC0, public domain or CC BY, with its `credit`
- sound effects on: a whoosh into each cut, a tick as each item comes up, a pop or a ding when
  the key one lands
- the export is levelled to -14 LUFS (true peak at most -1 dBTP)

## Other looks

This skill's look is `news` (above, and its examples). It also offers twelve premium looks (`gold` 黑金, `navy` 科技蓝, `ink` 水墨, `terminal` 终端绿 …), for a 财经 or 科技 topic told as a briefing (a price, a market, a company's rise), or when the user asks for 高端 / 高级感 / 大气. What each looks like and fits, and the layouts they add (`table`, `banner`, `map`):
[looks](../../types/explainer/guides/looks.md). Start with `vf new --skill one-minute --style gold …`; everything in "How to
write it" holds.

## Motion-graphics components

Any shot can use a motion-graphics component ([catalog](../../types/explainer/components/CATALOG.md),
[how](../../types/explainer/guides/components.md)): its name in `layout`, its fields on the shot. Pick one when it says the
beat better than a photo (a share, a ranking, a before/after, a conversation, a document), none more than twice in a film.

## Examples

Finished scripts made with this skill: learn their look, their layouts and how a shot is built, never their words. One marked *older* was made before the opening and pace rules of references/story.md (its first seconds and its pace are slower than they now ask): take only its look.

- `examples/february.json` — 二月为什么只有28天 (9 shots) *older*
- `examples/timezones.json` — 时区是怎么来的 (9 shots) *older*
- `examples/timezones-wide.json` — 时区是怎么来的（横屏） (9 shots) *older*
