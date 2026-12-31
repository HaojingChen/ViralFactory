---
name: vf-quick-science
description: "冷知识科普（ViralFactory 技能）：一个问题，一分钟讲明白。抛出一个反常识的问题，用真实图片和视频片段、关键数字和一句话结论讲透。适合动物、人体、生活里的为什么。 Makes a voice-over explainer video (9:16/16:9, MP4, about a minute) from a topic or the user's own script: a local TTS voice, real pictures, code-drawn shots and subtitles. Use it when the user asks for a 冷知识科普 video, a video like its examples, or names this skill. Needs the ViralFactory runtime (vf)."
---

# 冷知识科普 (quick-science) — a ViralFactory skill

一个问题，一分钟讲明白。抛出一个反常识的问题，用真实图片和视频片段、关键数字和一句话结论讲透。适合动物、人体、生活里的为什么。

## Make a video with it

The runtime is `vf`: `python3 <viralfactory>/scripts/vf.py`, where `<viralfactory>` is the
`viralfactory` skill (installed beside this one, or wherever `$VF_ROOT` points). If it is
missing, tell the user this skill needs ViralFactory installed; do not imitate it by hand.

The work goes as in "The order of work" of the explainer guide (`<viralfactory>/types/explainer/README.md`): read
that page first. Where a rule below differs from it, the rule below wins. For this skill:

1. Start: `vf new --skill quick-science` with `--topic "…"` or `--script FILE`; `--ratio` one of 9:16, 16:9. Not
   installed? Pass this folder's path to `--skill` instead of the id.
2. With `--topic`: the angle, `DIR/story.md` and its checks (`<viralfactory>/references/topics.md`,
   `story.md`), then `DIR/explainer.json` by the rules below. Facts must be right.
3. Pictures: `vf pictures DIR`, the sheet, `vf pick`, a verdict for every pick (`vf review`). Clips the same way:
   `vf pictures DIR --videos --only s04,s07`.
4. Plan: `vf plan DIR --draft` and a fresh viewer, then `vf plan DIR`; make nothing before the user's yes.
5. Make: `vf make DIR`, fix what it reports, and look at a frame of every shot before you hand it over.

## How to write it

One surprising question, answered in 45–55 seconds with real pictures, moving clips and one or
two numbers. Tone: curious, a little playful, never sloppy with facts.

**The story** (`<viralfactory>/references/story.md`): a mystery in under a minute. The hook is a
claim that sounds wrong; soon after, the answer the viewer would guess and why it fails (that wrong
guess is what pushes back); the why climbs from the thing itself to something much bigger (one bee →
the hive → a jar sealed in a tomb for 3,000 years); one line turns it, set up earlier; the ending puts
it in the viewer's own hand, bigger than they thought. Every line is a picture and a reaction, never
a textbook sentence.

Structure (beats, 14–24 shots in all). A new picture every 2–3 seconds (`<viralfactory>/references/story.md`, "Pace"): a beat below is one to three shots, each a clause of 8–16 characters with its own picture; mark the shot where the first surprise lands `"beat": "payoff"` (it starts by 8 s):

1. Hook (1 line): the surprising claim as a `cover` (`kicker` 冷知识) over a real picture or
   clip of the subject: "几千年的蜂蜜\n居然**没坏**", "章鱼有\n**三颗心**".
2. The question and the short answer (1 line): `steps` when the answer has parts ("三道防线",
   one card a part), `qa` when it is one sentence. Say the answer early; people stay for the why.
3. The why (5–7 lines), one idea a line:
   - a quantity: `chart` (2–4 bars; `active` lights the one the line is about) or `number`;
   - a chain or a mechanism: `steps` (2–4 cards);
   - the thing itself: `split` with a clip, `photo` with a sharp still, `headline` for a wide clip;
   - two things side by side: `compare`, a picture on each card;
   - two things to remember: `grid` with two pictures;
   - the one word the line turns on: `keyword` over a clip.
4. The turn (1–2 lines): the fact that flips what the viewer just learned, on the same thread (never a
   "顺便一提" that leaves it): `number`, `split` or `headline`.
5. Payoff (1 line): answer the hook in one sentence ("水少、够酸、还会自己杀菌，难怪几千年都放不坏",
   "三颗心是被蓝血逼出来的"), as a `cover` or `headline` over a picture, with `"pause_after": 0.6`
   so the music closes the film. No "关注我" or "每天一个冷知识" card: the payoff is the ending; a question
   back to the viewer may close it ("你还知道哪种动物有不止一颗心？").

Layouts: only `cover`, `photo`, `split`, `headline`, `number`, `keyword`, `qa`, `chart`,
`steps`, `compare` and `grid`; never the same one twice in a row. (`list`, `quote`, `timeline`,
`line`, `route`, `rank` and `tier` belong to other skills.)

Rules:

- Facts must be right. Prefer well-established numbers; round them ("约 5 亿", "不到 18%")
  and say "大约", "通常" where sources vary. No invented studies or quotes. A figure on screen
  that the voice does not say (a chart's second bar) is a fact too: check it the same way.
- Every shot shows something real; no bare text page. Word layouts (`number`, `keyword`, `qa`,
  `chart`, `steps`) get a picture or clip of the line's subject behind the words (`image` or
  `video`); `compare` and `grid` carry a picture on each item.
- Moving clips on 4–6 shots (Wikimedia Commons, NASA): an animal moving, bees fanning, an
  anatomy animation. Wide clips go in framed layouts (`split`, `headline`) or behind a `number`
  or `keyword` (darkened there, so the words stay readable); start at the seconds that show the line
  (`video_start`). Reject footage that is soft where people look at it (a framed or full-frame
  clip enlarged more than about 1.3×), colour casts, burned-in text and channel logos (crop them
  out), and the faces of real living people. A moment inside a clip that the line points at
  (the gill hearts lighting up) can get its own sound, at the words that point at it or at a second of the shot:
  `"sfx": [{"at": "三颗心脏", "kind": "pop"}]`.
- A `headline` picture or clip: give the shot `"focus": [x, 1.0]` and `"zoom": 1.01`, so it grows
  upward as it drifts; otherwise a thin strip of it shows under its shade.
- Licences: only CC0, public domain, CC BY and CC BY-SA. Every picture and clip keeps its
  `source` (page, license, credit); CC BY and CC BY-SA ones also go in the shot's `credit`
  ("author / Wikimedia Commons / licence"), listed in cite.md beside the film. Never a generated
  picture of a real animal or object presented as a photo.
- Drawn layouts (`chart`, `steps`) bring up each item as the voice names it: name the items in
  the line, in order, the first one early, or give each an `"at"` (seconds into the shot). An
  overview the line does not name item by item ("三道防线") needs `at`s in the first half, or
  its last card shows for a moment only.
- Words on screen: titles 2–10 characters a row, `\n` between rows, the one surprising word in
  `**…**`. A `label` adds a fact the title does not hold, in one short row; never repeat the line.
- Numbers in the line as said (百分之十八, 三点九, 五亿); the subtitles show digits (18%, 3.9, 5亿).
- Words the voice may blur: prefer common words to rare ones (供血, not 泵血) and give a short
  word room (三颗心脏, not 三颗心 at the end of a question). With the study environment the build
  writes what its recogniser heard next to each line (`voice/cache/*.times.json`, "text"); a
  wrong word there (三颗心 → 三颗星) means: say it another way.

**In English** (`vf new --skill quick-science --language English …`; the rules are in
`<viralfactory>/types/explainer/guides/english.md`). Hook: "An octopus has\n**three hearts**" (`kicker` "Fun fact"); payoff in one sentence ("Blue
blood\n**needs** three hearts"). Voice Aiden (skill.json `languages.English`).

## Look and voice (already set by `vf new`)

- style `pop` (波普)
- voice: 曼波, the default of every skill (a new project already has it: leave `--speaker` out; it is said one way, so `instruct` and `tone` do nothing). This skill's own voice, when the user asks for it: Vivian: 语速稍快，带着好奇和惊喜，像在给朋友讲一个有趣的发现; played at 1.12× (keep it); silence around lines cut (trim); loudness -14 LUFS
- music under the voice: Doobly Doo — Kevin MacLeod (incompetech.com), CC BY 4.0, 19 dB under it (keep it, or `vf music` for another piece of the same kind)
- subtitles at most 14 characters a line
- 0.2 s between lines
- sound effects on (a whoosh into each cut, ticks and pops where things land); the export brings
  the mix to -14 LUFS with peaks at or under -1 dBTP

## Other looks

This skill's look is `pop` (above, and its examples). It also offers twelve premium looks (`gold` 黑金, `navy` 科技蓝, `ink` 水墨, `terminal` 终端绿 …), for a 冷知识 about money, industry or technology, or when the user asks for 高端 / 高级感 / 大气. What each looks like and fits, and the layouts they add (`table`, `banner`, `map`):
[looks](../../types/explainer/guides/looks.md). Start with `vf new --skill quick-science --style gold …`; everything in "How to
write it" holds.

## Motion-graphics components

Any shot can use a motion-graphics component ([catalog](../../types/explainer/components/CATALOG.md),
[how](../../types/explainer/guides/components.md)): its name in `layout`, its fields on the shot. Pick one when it says the
beat better than a photo (a share, a ranking, a before/after, a conversation, a document), none more than twice in a film.

## Examples

Finished scripts made with this skill: learn their look, their layouts and how a shot is built, never their words. One marked *older* was made before the opening and pace rules of references/story.md (its first seconds and its pace are slower than they now ask): take only its look.

- `examples/honey-3000.json` — 3000年前的蜂蜜，现在还能吃吗？ (20 shots)
- `examples/octopus.json` — 章鱼为什么有三颗心 (10 shots) *older*
- `examples/octopus-wide.json` — 章鱼为什么有三颗心（横屏） (10 shots) *older*
