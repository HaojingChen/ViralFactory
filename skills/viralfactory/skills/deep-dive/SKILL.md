---
name: vf-deep-dive
description: "深度解读（ViralFactory 技能）：财经科技深度解读，把一件大事讲透。黑金、科技蓝等十二种高级画面风格（手写、终端绿、档案、水墨、玻璃紫、石墨、荧光绿、夜色插画、像素、黑板）：金属大标题、3D 倾斜的数据图、对比表、透视横幅、带数据气泡的地图和名人引语卡。适合财经、科技、产业链、商业故事。 Makes a voice-over deep-dive explainer video (16:9 first, 9:16 too, MP4, 60–90 s) from a topic or the user's own script: a local TTS voice, real pictures, code-drawn premium shots and subtitles. Use it when the user asks for a 深度解读, 财经/科技解读, 高端大气的口播 or 知识讲解 video, a video like its examples, or names this skill. Needs the ViralFactory runtime (vf)."
---

# 深度解读 (deep-dive) — a ViralFactory skill

财经科技深度解读，把一件大事讲透。黑金（默认）、科技蓝和另外十种画面风格：大标题封面、3D 倾斜的数据图、对比表、透视横幅、
带数据气泡的地图和名人引语卡。适合财经、科技、产业链、商业故事，也能讲调查、历史、教学、游戏和潮流话题。

## Make a video with it

The runtime is `vf`: `python3 <viralfactory>/scripts/vf.py`, where `<viralfactory>` is the
`viralfactory` skill (installed beside this one, or wherever `$VF_ROOT` points). If it is
missing, tell the user this skill needs ViralFactory installed; do not imitate it by hand.

The work goes as in "The order of work" of the explainer guide (`<viralfactory>/types/explainer/README.md`): read
that page first. Where a rule below differs from it, the rule below wins. For this skill:

1. Start: `vf new --skill deep-dive` with `--topic "…"` or `--script FILE`; `--ratio` one of 16:9 (default), 9:16;
   `--style ID` for another look than 黑金 (`gold`): one of "The looks" below, chosen for the topic, or the one the user
   names (用水墨 → `ink`). Not
   installed? Pass this folder's path to `--skill` instead of the id.
2. With `--topic`: the angle, `DIR/story.md` and its checks (`<viralfactory>/references/topics.md`,
   `story.md`), then `DIR/explainer.json` by the rules below. Facts must be right.
3. Pictures: `vf pictures DIR`, the sheet, `vf pick`, a verdict for every pick (`vf review`).
4. Plan: `vf plan DIR --draft` and a fresh viewer, then `vf plan DIR`; make nothing before the user's yes.
5. Make: `vf make DIR`, fix what it reports, and look at a frame of every shot before you hand it over.

## How to write it

A deep dive takes one big question from money or technology (why is X so expensive, where does the money
of Y go, how did Z win) and answers it the way a good financial documentary does: a figure that sounds
wrong, then the bill, item by item, each bigger than the last, then the turn that reframes the whole bill.
60–80 seconds: 300–400 characters in 22–30 lines, the default voice (曼波). Every number on screen is real and sourced.

**The story** (`<viralfactory>/references/story.md`, kind 科普 / 讲解): the hook is a price or a figure
that sounds absurd next to something everyday ("指甲盖大的芯片卖两三万美元"); the obvious answer and why it
fails (the material is cheap: it's sand); then the bill in two or three **parts**, each opened by a banner,
each bigger in scale (one machine → one factory → the whole world); the wall: a rule nobody can escape
(Moore's law, a monopoly, a law of physics), said by the person who named it on a quote card; the turn:
what you are really paying for; the ending comes back to the hook's object in one short line.

Structure (beats, 18–30 shots in all; 8–16 characters a line, a new picture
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

## The looks

Twelve looks, each with the same layouts drawn its own way (cover, photo, keyword, number, quote card, tilted
chart, table, banner, map with bubbles), its own type, panels, furniture, chart colours, subtitles and a light
motion; all work in 16:9 and 9:16. Pick the one whose mood fits the story (one look for the whole film):

| style | 名字 | what it looks like | fits |
|---|---|---|---|
| `gold` (default) | 黑金 | near-black, faint HUD lines, metallic gold serif titles and figures, glass-dark panels with corner brackets | money, power, business, the history of an industry |
| `navy` | 科技蓝 | deep navy, a grid floor to a glowing horizon, cyan-white chrome type, orange for the highlight | technology, AI, space, data |
| `hand` | 手写 | black page, white handwriting (龙藏体), white paper cards in a hand-drawn line with a red offset, hatched bars, red for the key words, doodles that draw themselves | opinion, a personal take, a review of what went wrong, a person's story |
| `terminal` | 终端绿 | phosphor green on black: HUD grid, scanlines, a radar sweeping at the edge, a running REC clock, green-tinted pictures, amber for the highlight, VT323 figures | cyber security, hacking, chips and compute, surveillance, intelligence |
| `dossier` | 档案 | a dark desk under a lamp; typed paper cards with a clip and a red 已存档 stamp, sepia pictures, typewriter figures, case numbers | investigations, scandals, court cases, business secrets, hidden history |
| `ink` | 水墨 | light rice paper, brush titles (马善政), ink-wash mountains in mist, birds, a red seal with the shot's number, pictures turned to ink; a brush-stroke banner | Chinese history and culture, traditional trades, then and now in China |
| `glass` | 玻璃紫 | violet light with drifting orbs, frosted-glass panels and tiles, violet-to-pink highlight | consumer tech, AI products, the internet, brands |
| `graphite` | 石墨 | quiet graphite grey, black-and-white pictures, one blue-violet-orange gradient for what matters | product launches, design, sober business and data analysis |
| `lime` | 荧光绿 | black and acid lime: heavy poster type (站酷庆科黄油体), hard offset shadows, halftone pictures, hazard stripes, a ticker up the left edge, black subtitles on lime | youth culture, sport, trends, hot takes and controversies |
| `night` | 夜色插画 | a flat night illustration: stars, a crescent moon, hills, a little town with lit windows; cream cards, warm orange, round type (站酷快乐体) | lifestyle, cities, the night economy, gentle science, warm stories |
| `pixel` | 像素 | a retro game screen: pixel type (缝合像素), pixelated pictures, blinking pixel stars, scrolling pixel hills, STAGE and SCORE, hearts | games, esports, internet culture, nostalgia |
| `chalk` | 黑板 | a green chalkboard in a wooden frame with a chalk tray: chalk type (霞鹜文楷) with dust, hatched chalk bars, a circled column, chalk drawings | teaching, how something works, study methods, exams |

Choose with `vf new … --style ink` (or set `"style": "ink"` in explainer.json and make again: the voice is
kept). Pictures: `terminal`, `graphite` and `lime` show them in one colour, `ink` as ink on paper, `pixel`
pixelated, `dossier` in sepia; every look darkens them behind words (`ink` lightens them: its words are ink on
paper). The map: a dark one (NASA's night lights) in every look; `ink` turns it into ink dots on paper. A presenter avatar (the user's own picture, never anyone else's) can sit in
a corner of every shot: `"presenter": {"image": "media/me.png", "corner": "br", "name": "主讲 · 名字"}`
(types/explainer/guides/extras.md); none by default.

## Look and voice (already set by `vf new`)

- style `gold` (黑金); offers `navy` (科技蓝), `hand` (手写), `terminal` (终端绿), `dossier` (档案), `ink` (水墨),
  `glass` (玻璃紫), `graphite` (石墨), `lime` (荧光绿), `night` (夜色插画), `pixel` (像素), `chalk` (黑板)
- voice: 曼波, the default of every skill (a new project already has it: leave `--speaker` out; it is said one way, so `instruct` and `tone` do nothing). This skill's own voice, when the user asks for it: Uncle_Fu: 成熟男声，沉稳有力，语速适中，像财经纪录片的解说，关键数字加重语气; silence around lines cut (trim); loudness -14 LUFS
- music under the voice: Finding Movement — Kevin MacLeod (incompetech.com), CC BY 4.0, 20 dB under it,
  faded out over the last 1.2 s
- subtitles at most 16 characters a line, low and centred, in the look's own colours (bold white with a soft shadow
  in 黑金; ink on paper in 水墨, black on a lime band in 荧光绿, a dark band in 像素, 霞鹜文楷 in 手写 and 黑板)
- 0.2 s between lines; sound effects on (a hit on cover and banner titles, ticks as bars, rows and bubbles come up)

## Motion-graphics components

Any shot can use a motion-graphics component ([catalog](../../types/explainer/components/CATALOG.md),
[how](../../types/explainer/guides/components.md)): its name in `layout`, its fields on the shot. Pick one when it says the
beat better than a photo (a share, a ranking, a before/after, a conversation, a document), none more than twice in a film.

## Examples

Finished scripts made with this skill: learn their look, their layouts and how a shot is built, never their words. One marked *older* was made before the opening and pace rules of references/story.md (its first seconds and its pace are slower than they now ask): take only its look.

- `examples/chip-price.json` — 为什么芯片这么贵 (14 shots) *older*
- `examples/huang-hearing.json` — 辞职11天，他又回来了 (20 shots)
