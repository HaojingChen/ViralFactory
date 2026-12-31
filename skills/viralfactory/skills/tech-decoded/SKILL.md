---
name: vf-tech-decoded
description: "硬核科技拆解（ViralFactory 技能）：把一个技术拆开，看清里面的原理。黑底网格、霓虹光，真实硬件画面配代码画的原理动画，讲清一项技术是怎么工作的。适合芯片、AI、互联网、日常科技。 Makes a voice-over explainer video (9:16/16:9, MP4, about a minute) from a topic or the user's own script: a local TTS voice, real pictures, code-drawn shots and subtitles. Use it when the user asks for a 硬核科技拆解 video, a video like its examples, or names this skill. Needs the ViralFactory runtime (vf)."
---

# 硬核科技拆解 (tech-decoded) — a ViralFactory skill

把一个技术拆开，看清里面的原理。黑底网格、霓虹光，真实硬件画面配代码画的原理动画，讲清一项技术是怎么工作的。适合芯片、AI、互联网、日常科技。

## Make a video with it

The runtime is `vf`: `python3 <viralfactory>/scripts/vf.py`, where `<viralfactory>` is the
`viralfactory` skill (installed beside this one, or wherever `$VF_ROOT` points). If it is
missing, tell the user this skill needs ViralFactory installed; do not imitate it by hand.

1. Start: `vf new --skill tech-decoded` with `--topic "…"` (you write the script) or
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
3. Pictures: `vf pictures DIR` (add `--videos` for clips), look at `DIR/media/search/sheet.jpg`,
   then `vf pick DIR s01=2 …`.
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
5. Drawn clips (below): give their shots a stand-in still for now and run `vf make DIR
   --no-export` once, so the voice exists and its word times are known; then draw each clip to
   those times and set the shot's `video`, `image` (a poster frame), `source` and `sfx`.
6. Make it: `vf make DIR` → `DIR/final.mp4` (voice, render, subtitles, export; a few minutes).
   `vf open DIR` is the editor: preview, change any shot, chat, export again. Look at a frame
   of every shot before you hand it over.

Nothing costs money; only picture searches leave the machine. Show the user the film and the
script shot by shot when done.

## How to write it

Open up one piece of technology and show how it works: real hardware on screen, and the
mechanism drawn so the viewer watches it happen. A film runs 40–50 seconds in 14–20 lines.
Tone: confident and fast, geeky but plain. Explain each term in the line that uses it, and
use one everyday analogy that the ending comes back to.

**The story** (`<viralfactory>/references/story.md`): a magic trick, explained. The hook is the feat
that sounds impossible ("撕掉三成，照样能扫"); then the obvious guess and why it is wrong; the
mechanism as a chase, each step solving the problem the last one left; the turn: the trick is
simpler or stranger than anyone expected; the ending comes back to the analogy and to the viewer's
own hand ("你每扫一次码，它都在偷偷纠错").

Structure (beats, 14–24 shots in all). A new picture every 2–3 seconds (`<viralfactory>/references/story.md`, "Pace"): a beat below is one to three shots, each a clause of 8–16 characters with its own picture; mark the shot where the first surprise lands `"beat": "payoff"` (it starts by 8 s):

1. Hook (1 line): the question as a `cover` title over moving footage or a photo of the real
   thing (a graphics card sliding into view; a QR-code wall with a scanner locking on).
2. The idea in one picture (1 line): the analogy on `compare` with two real pictures (CPU vs
   GPU die shots), or where it came from on `headline` (kicker `1994 · 日本`).
3. The mechanism (3–5 lines): one drawn clip a shot (below), on `photo` (full frame, the
   clip holding `kicker` and `title`) or `split` (the clip framed, `title` and `kicker` under
   it). The one figure that matters goes on `number` over a darkened photo of the hardware
   (`**16,384个**` counts up). A procedure may go on `steps`, sizes side by side on `chart`:
   the page draws them item by item as the voice names each one, so name them in order.
4. History or scale (1–2 lines): one real photo with the facts, on `split` (kicker
   `2012 · AlexNet`, the figures in `label`) or full-frame `photo` (kicker `Summit 超算 ·
   27,648 张 GPU`).
5. Takeaway (1 line): `headline` or `photo` over a picture that says it without words (ants
   carrying leaves: 人多力量大), with a recap or the analogy again in `label` or `kicker`.
   Give it `pause_after` 0.5 so the last frame holds through the music's fade. No "关注我",
   no channel name.

Drawn clips (most of the mechanism):

- Draw the mechanism in code (Python with PIL or OpenCV, frames piped to `ffmpeg -threads 4`,
  H.264, the film's size, 30 fps): matrix cells multiplied one by one, a CPU's 4 rounds beside
  a GPU's 1, finder patterns locked at any angle, modules read as 1 and 0, dirt over 30% of a
  code that still reads. Same look as the page: near-black `#05060b`, cyan `#3cf0ff`, pink
  `#ff3cac`, Noto Sans CJK, a glow on what is lit, the grid faint.
- Real content only: a QR code that really decodes, sums that are right, counts as published.
- Time each event to its words. In the script `import clips; C = clips.mine()`, then `C.cue("二十五")` is the second the
  line says it and `C.seconds` the shot's length; after step 5 `python3 <viralfactory>/scripts/clips.py draw DIR sNN
  draw.py media/sNN-name.mp4` runs it with the file to write. A thing is half visible on its word and not in the picture
  before it: start a fade about 0.15 s ahead, a count so that it arrives. When the voice changes, `vf.py make` says which
  clips to draw again.
- Make the clip 0.3 s or more longer than its shot (the line's voice plus its `pause_after`, or
  plus the 0.2 s gap): then it plays at 1x and ends on a settled frame. A clip shorter than its
  shot is slowed down, then frozen.
- Keep the layout's places free: the top left for `kicker` and `title` on `photo`, the
  subtitle band at the bottom (about the lowest fifth).
- The page cannot see inside a clip: give the shot its own sounds at the clip's events,
  `"sfx": [{"at": "四轮", "kind": "pop"}, {"at": "一轮", "kind": "ding"}]` (words of the line, or seconds into the shot;
  tick a step, pop a result, ding "done", whoosh a sweep; 0.6 s apart or more).
- `source`: `"license": "public domain (own work: drawn by code for this film, no outside
  material)"`, an empty `credit`, and a `note` that says what the clip shows.

Pictures and clips:

- Real hardware, die shots and places from Wikimedia Commons (`vf pictures`; Fritzchens
  Fritz's die shots are CC0), or NASA. CC BY and CC BY-SA need a `credit` ("Author /
  Wikimedia Commons / CC BY 3.0", listed in cite.md beside the film); CC0 and public domain need
  none but keep `source.page`.
- The credit is small grey text: over a bright or busy bottom edge it cannot be read. Darken
  that picture's lowest sixth with a soft black gradient (as gpu s08 does for its sunlit
  soil) and say so in `source.note`.
- Name a product only when the fact is about it. No faces of living people (a hand holding a
  phone, or passers-by too small to recognise, are fine).
- 16:9 suits desktop and Bilibili viewers, 9:16 phones; a wide clip in 9:16 belongs in a
  framed layout (`split`, `headline`). A 9:16 `headline` picture drifts a little past the bottom
  of its shade: if that edge is bright, fade the picture's lowest tenth into `#05060b` (as
  qrcode s02 does), or a bright strip shows above the kicker.
- Leave out word-only cards (`quote`, `qa`, `list`, `keyword` with no picture) and
  `timeline`: neon dims the picture behind a word card by a fixed amount, so they look dark
  and empty. One dated fact on a `split` with a picture beats a timeline.

Lines and facts:

- About 5 characters a second as heard, so 8–16 characters a line; 14–20 lines make 40–50 s.
- Specs, dates and inventors must be right; write where a figure comes from in
  `source.note`; say 多 or 约 for a rounded figure (一万六千多 for 16,384).
- Write numbers as said (一九九四年); the subtitle shows digits (1994年). Use `show` where it
  should read otherwise (`{"一百七十七乘一百七十七": "177×177"}`, `{"一万六千多": "1.6万多"}`), and
  `|` where a long line should break (最大的版本|有一百七十七乘…).
- Read the recogniser's "text" in each line's `.times.json` after a build: a term it hears
  wrong is often voiced wrong (里德-所罗门 heard as 李德锁了门). Write it another way so the line is
  voiced again (里德所罗门, with `show` {"里德所罗门": "里德-所罗门"} keeping the subtitle), and
  check the new take the same way.
- Titles 2–12 characters a row, `\n` between rows, one or two words marked `**…**` (they
  turn into the cyan-to-pink gradient); a figure on screen keeps its comma (27,648).

**In English** (`vf new --skill tech-decoded --language English …`): the voice, the subtitle
lines and the timing switch to English by themselves; the rules above hold, counted in words
("English films" in `types/explainer/README.md`): a count of Chinese characters is about two-thirds
as many English words (a line of 15 characters ≈ 10 words), a title row of 2–8 characters ≈ 1–4
words. Write plain spoken English, numbers in digits as they should be shown (500 million, 1,300,
3.9%), units as words (kilometers, not km); `kicker`, `title`, `label` and item names in English
too. Kickers as `1994 · Japan`, `2012 · AlexNet`; spell out an acronym the first time it is said if
the voice might read it as a word.

## Look and voice (already set by `vf new`)

- style `neon` (霓虹)
- voice: 曼波, the default of every skill (a new project already has it: leave `--speaker` out; it is said one way, so `instruct` and `tone` do nothing). This skill's own voice, when the user asks for it: Dylan: 年轻男声，语速稍快，干脆利落，带一点极客的兴奋; played at 1.01× (keep it); silence around lines cut (trim); loudness -14 LUFS
- music under the voice: Brain Dance — Kevin MacLeod (incompetech.com), CC BY 4.0, 18 dB under it, faded out over the last 1.2 s (keep it, or `vf music` for another piece of the same kind)
- subtitles at most 15 characters a line
- 0.2 s between lines
- sound effects on: the page's own (a whoosh into each cut, a hit on `cover` and `headline` titles, a pop when a figure stops) plus each drawn clip's `sfx`
- the export: 「ViralFactory」 in the top right, the mix at -14 LUFS (a mix within 0.5 LU of it is left alone) with true peaks at most -1 dBTP, H.264 BT.709

## Other looks: 黑金, 科技蓝 and the other deep-dive looks

This skill's look is `neon` (above, and its examples). It also offers the premium deep-dive looks, for
a 硬核 topic with an industry or money side (what a chip costs, who makes the machines), or when the user asks for 高端 / 高级感 / 大气:

- `gold` (黑金): near-black, metallic gold serif titles and figures, glass-dark panels in hairline frames
  with corner brackets, a tilted chart card;
- `navy` (科技蓝): deep navy, a perspective grid floor, cyan-white chrome type, orange for the highlight.
- and ten more with the same layouts: `hand` (手写: white handwriting on black, paper cards, red; opinion, a
  person's story), `terminal` (终端绿: phosphor HUD, scanlines, radar; security, chips, intelligence), `dossier` (档案:
  typed paper on a dark desk, a red stamp; investigations, scandals), `ink` (水墨: rice paper, brush titles, ink
  mountains; Chinese history and culture), `glass` (玻璃紫: frosted glass over violet light; consumer tech, AI
  products), `graphite` (石墨: quiet grey, one gradient; product launches, sober analysis), `lime` (荧光绿: black and
  acid lime poster type; youth, sport, hot takes), `night` (夜色插画: a flat night illustration, cream cards; lifestyle,
  gentle topics), `pixel` (像素: a retro game screen; games, internet culture), `chalk` (黑板: a chalkboard; teaching).
  The `deep-dive` skill's SKILL.md has the full table.

Start with `vf new --skill tech-decoded --style gold …` (or `--style navy`, `--style ink`, …), or set `"style": "gold"` in an existing
project's explainer.json and make it again (the voice is kept). Everything in "How to write it" holds; in these
looks `chart` sits on a tilted card (give the key bars a `tag` and the chart a `cite`), `quote` can show who said
it (`items`: their photo, name, title), and three more layouts are there: `table` (then vs now, the last column
lit), `banner` (a chapter card) and `map` (data bubbles on a dark map); see `types/explainer/README.md` and the
`deep-dive` skill. Pictures with a dark area behind the words suit these looks best.


## Motion-graphics components

Besides the layouts above, any shot can use one of the 41 motion-graphics components (number roll, ring, pie, race, gauge, VS, before/after, funnel, clock, calendar, relation map, flow, mind map, flight map, chat, post, news card, document, search box, danmaku, name card, split screen, checklist, highlight, photo callout, phone frame and more). Each has its own landscape and portrait design and follows the film's look. Put the component name in the shot's `layout` and fill its fields; the [component catalog](../../types/explainer/components/CATALOG.md) lists every one with its fields and limits. Preview with `python3 scripts/components.py sheet --style <look> --ratio <16:9|9:16> --only <names> -o sheet.jpg`. Pick a component when it says the beat better than a photo: a share, a ranking, a before/after, a conversation, a document. Don't use the same one more than twice in a film.

## Examples

Finished scripts made with this skill: learn their look, their layouts and how a shot is built, never their words. One marked *older* was made before the opening and pace rules of references/story.md (its first seconds and its pace are slower than they now ask): take only its look.

- `examples/qrcode-tear.json` — 撕掉三成，二维码照样能扫 (16 shots)
- `examples/gpu.json` — AI 为什么离不开显卡 (8 shots) *older*
