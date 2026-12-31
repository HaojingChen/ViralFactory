# Making a skill

A skill is one way of making one kind of video (see [README.md](README.md)). Making one is the
second thing ViralFactory does, beside making videos: the user brings a video they like, or
describes a kind of video, and leaves with a skill that makes more like it on any topic, plus one
finished trial video that proves it looks and moves like the reference.

`vf` below is `python3 <viralfactory>/scripts/vf.py`. Four ways in:

| The user has | Do |
|---|---|
| a finished video made here (我的作品) | `vf skill from-work DIR --id ID --name NAME`: done in seconds; then sharpen its "How to write it" (step 6) before it is shared |
| **a reference video** (a hit they want the form of) | the whole of this guide |
| **a link** ("做同款", "make one like this": YouTube, Bilibili, TikTok, X, Instagram, Facebook) | fetch it for study only: `yt-dlp -f "bv*[height<=1080]+ba/b" --merge-output-format mp4 -o "DIR/reference/reference.%(ext)s" URL`. No `yt-dlp`, or the site refuses: ask the user for the file, and do not sign in or work around the refusal. If a built-in skill already makes this kind of video, say so and offer it, with this video's hook and pace; otherwise steps 1–8, with the user's topic as the trial |
| a description ("像发布会一样的极简科技讲解", "每条三个反常识") | skip steps 1–3; take the look and the beats from their words and the closest skill, then steps 4–8 |

The gallery's 做技能 page starts the last two as a project open in the editor, with you started in
its chat: `explainer.json` exists (a placeholder skill, a trial topic or none), the reference is in
`reference/` and in the editor's 素材, and the user's note is in your first message. From the
command line: `vf new DIR --skill <closest> --topic "<trial topic>"`, reference in `DIR/reference/`.

## The rule: the form, never the content

A skill takes the reference's look (background, palette, type, how titles and subtitles are set,
frames and bands, how things come in), its rhythm (seconds per shot, characters a second, line
length), its beats (the hook, where numbers, lists and pictures fall, the ending) and the voice's
manner, and it is written for any topic. Above all it takes the reference's **story engine**:
why people watch it to the end (the question it opens, what pushes back, how the stakes climb,
where it turns, how it ends; [references/story.md](../references/story.md)), as a pattern any
topic can fill. A skill that copies the look and loses the story makes films that look right and
that nobody finishes. It never takes the reference's plot, premise or characters, and never its
script, pictures, logo, brand, presenter, handle, watermark or music. No frame, crop or texture cut from the reference goes
into the skill or the trial: a background or decoration picture is drawn by the look itself
(`background.kind`: crumple, paper, grid, gradient, …), found under a free licence
(`vf pictures`, Wikimedia / Pexels, credited), or made: drawn by a short script, or traced from a
public-domain or CC0 work (an old woodblock page turned into ink lines). Music the same way: a
piece under a free licence of the same kind and pace (`vf music`), credited, never the
reference's own. The study stays in the project.

## The steps

| step | what | tools | about |
|---|---|---|---|
| 1 | study the reference | `vf skill study` | 1 min per minute of video |
| 2 | notes: the recipe in words, and why it is a hit (the story engine) | you | |
| 3 | decide what it is | you | |
| 4 | draft the look in the project, three stills | `explainer.json`, `explainer.py still` | |
| 5 | one card: what you found, the draft beside the reference | `card.py new` | then wait |
| 6 | write the skill | `vf skill new … --look DIR` | |
| 7 | the trial: its story outlined and checked, then compared until it reads as the same series | `story.md`, `vf use`, `vf make`, `vf skill compare`, `vf skill look` | 2–4 rounds |
| 8 | finish and tell the user | `vf skill add-example`, `vf skill check` | |

Say in a sentence when you start a step that takes more than a minute.

## 1. Study the reference

    vf skill study DIR/reference/<file> -o DIR/reference/study

With the study environment (`vf setup --install --study`; `vf setup` says whether it is there)
this also hears the voice (transcript, characters a second, pitch, whether music plays under it),
reads every word on screen (subtitles, titles, labels, things that never leave: a handle or
watermark) with its place, size and colours, and measures each shot's colours, texture and
picture kind, and the frame the template keeps (bars, bands, a picture window). Without it you get
the cuts, frames, strips and colours, and you read the words off the frames yourself.

Read, in the order `study.md` gives: every `sheet-NN.jpg`, `timeline.md`, `script.md`, `look.md`
with `look-draft.json`, every `strips-NN.jpg` (how each shot comes in), `fixed-layers.jpg` when
there is one, and full-size `frames/` where words are small.

Measurements are evidence, not verdicts: a "weak" cut can be an animation inside one shot (merge
it), the background colour of a photo shot means little, a pitch is only a hint, OCR misreads
formulas and handwriting. Where a number and the pictures disagree, the pictures win; say so in
the notes.

**Done when** you have looked at every sheet and strip and read the four files.

## 2. Notes: the recipe in words

Write `DIR/reference/study/notes.md` with exactly these sections:

- **What it is**: one line (e.g. "数学冷知识，黑色皱纸底，白线手绘图解，一镜一个推理步骤").
- **Story engine**: why this video is a hit, in the terms of [references/story.md](../references/story.md),
  each with the shots and times it happens at: the question the hook opens (and where it is
  answered); what pushes back (an opponent, a clock, a lock, a wrong intuition) and how the viewer
  sees it; the 主角 and how they change; the ladder, rung by rung, with the scale of each (a shop →
  a county → the earth → another star); the low point; every turn, with the shot that plants it and
  the shot that pays it off; the running gag and its steps; the ending and what it calls back; the
  one-breath retell. Then, in two or three lines, the engine as a pattern any topic can fill
  ("一个不可能的规则 + 一个带倒计时的对手；规则先看似没用，再被规则自己反转；尺度从小店爬到星系").
  This is the most important section: the look makes the skill recognisable, this makes it watched.
- **Beats**: the arc as 3–7 beats. For each: its time span, what happens for the viewer (hook,
  set-up, proof, twist, pay-off, call to action), which shots, the words-on-screen pattern
  ("问题本身做标题", "一个数字", "公式逐步写出"), and the layout(s) of ours that carry it
  ([layouts](../types/explainer/README.md#2-explainerjson)).
- **Rhythm**: shots after merging, seconds per shot (median, the hook's), characters a second of
  speech, characters per subtitle line, how many lines in all; pauses before reveals.
- **Look**: background (colour, texture, a template frame, bars), palette (bg, main, accent, what
  the accent marks), type (by eye: sans / serif / kai / brush / round / block / smiley; weight;
  italic; outline or shadow; centred or left; how big against the frame), subtitles (place, size,
  colour, outline or box, line length), pictures (full frame or framed, border, corners), decor
  (bands, a logo place, a progress line, film edges, stickers), how things come in (from the
  strips: rise, pop, zoom, type-on, wipe…), transitions.
- **Voice**: manner (calm, fast, warm, a news reader), pitch hint, speed, whether music plays
  under it.
- **What we cannot do**: anything the reference has that our layouts cannot make, and what
  stands in for it (e.g. "手绘角色动画 → 用照片和图标代替").

**Done when** every section is filled, every shot of `timeline.md` belongs to a beat, and the
story engine names at least the question, what pushes back, the turns and the ending (a reference
without one of them: say so; the skill can still add it).

## 3. Decide what it is, and say so

- **Voice or subtitles over pictures, figures, charts, lists, text cards** (讲解, 科普, 资讯, 榜单,
  金句, 知识卡片, 盘点), or text cards over music: an explainer skill. Go on.
- **People or characters performing, where the performance is the point** (剧情, 舞蹈, 角色短片):
  the recast type: the reference itself becomes the template the user's people go into
  (types/recast/README.md). Tell the user; do not imitate it with layouts.
- **Real footage cut to music, a talking head with no graphics, a screen or game recording, a
  hand-drawn cartoon whose drawing is the point**: we cannot make that kind. Say so in one or two
  sentences, offer the closest explainer form if there is one, and stop unless the user wants it.
- **Mixed**: make the explainer part; say what is left out and why.

The study's signals help: `photo or footage` most of the time with no words on screen leans to
"cannot"; a template window with footage in it is an explainer whose pictures go in the window.
An explainer with stock footage under its words (a bee on a flower, a street at night) is ours:
its shots get moving clips (types/explainer/README.md, "Moving clips"); say in the plan which
shots get one.

## 4. Draft the look in the project

The project is the workbench; the skill gets the look once it works.

1. Start from `look-draft.json`: it holds what was measured (colours, subtitles' place, size,
   colour and outline, background kind, a window, bars). Check each value against the frames.
2. Add what only the eye can tell, from the [look table](../types/explainer/guides/looks.md#the-look-block):
   `base` (the closest style), `fonts`, `title` (weight, italic, stroke, shadow, align, valign,
   scale), `number`, `keyword`, `mark`, `kicker`, `picture` (dim, saturate, shade: keep photos as
   bright as the reference's), `decor`, `enter` (from the strips), `speed`, `transition`. Keep what the reference does not have out: a look with fewer things is closer.
3. Put it in `DIR/explainer.json` as `look`, with a `name` people will recognise (what the
   frame looks like in a few characters: 黑底皱纸, 胶片木框), `subtitles.max_chars` from the line length,
   and set `voice`: a `speaker` by the pitch and manner, an `instruct` for the manner and pace
   (it moves the pitch too: 低沉、浑厚 lowers a voice by a tenth or more), and what `script.md`
   suggests for `loudness` and `trim` (a `gap` of 0.05–0.1 with trim); `flow: true` (lines said a few
   at a time) only for a calm, slow narrator, since it slows the voice. How the reference's voice
   changes at its beats (it whispers the hook, shouts the reveal) goes in the skill's writing rules as
   the `tone` to give those beats.
4. Make what the reference frames itself with, as our own, in `DIR/look/` (the skill carries
   that folder): a texture for `look.background.image` (wood, cloth, paper: a short script drawing
   it is best, it has no licence to carry; match the reference's warmth, grain direction, how
   dark its edges are and how busy it is, side by side at full size), bands, film edges and boxes as `decor` (`bar`, `rect`,
   `film`), and a drawn ornament as a `decor` `image` (a public-domain print traced into a
   transparent PNG). When `study.md` hears music under the voice, find a piece of the same kind and
   pace: `vf music DIR "guzheng"` (an instrument, a kind or a composer, in English), look at the
   sheet, listen, then `vf music DIR --pick N`, and set `music.under` as `script.md` suggests (how
   many dB under the voice). When the study counts dissolves, set `look.transition: "dissolve"`
   (or per shot: a dissolve inside one point, a cut where a new point starts).
5. Write three shots that use the reference's main layouts (the hook, a middle beat, the most
   characteristic one) on the trial topic, then `explainer.py check DIR` and
   `explainer.py still DIR sNN` for each. Look at each still beside the reference's frame of the
   same beat; adjust until they read as the same series.

**Done when** the three stills and the reference frames, side by side, share background, type,
colour, framing and how busy the picture is.

## 5. Show the plan on one card

Before making the skill and the trial, one card (format: [references/cards.md](../references/cards.md)):

```json
{"kind": "skill-plan", "title": "确认技能方案",
 "intro": "照这条视频的样子做一个技能，再用它试做一条。确认后大约 15 分钟，本地运行，不花钱。",
 "sections": [
  {"id": "side", "type": "gallery", "title": "参考（左）和草稿（右）",
   "items": [{"image": "reference/study/frames/s01-2.jpg", "caption": "参考 · 开头"},
             {"image": "stills/s01.jpg", "caption": "草稿 · 开头"},
             {"image": "reference/study/frames/s06-2.jpg", "caption": "参考 · 图解"},
             {"image": "stills/s03.jpg", "caption": "草稿 · 图解"}]},
  {"id": "found", "type": "facts", "title": "拆出来的样子",
   "items": [{"label": "类型", "value": "口播讲解：字幕 + 手绘图解"},
             {"label": "节奏", "value": "21 个镜头，开头每镜不到 1 秒，讲解每镜 10 秒以上；每秒 5 个字"},
             {"label": "结构", "value": "反常识结论开场 → 逐步推导 → 揭穿漏洞 → 一句总结"},
             {"label": "为什么爆", "value": "先让你信了一个错的结论，推导看起来天衣无缝，最后一步翻盘：观众会想转给朋友考考他"},
             {"label": "画面", "value": "黑色皱纸底、白色粗斜体标题带阴影、底部白字字幕"}]},
  {"id": "plan", "type": "options", "title": "技能",
   "items": [{"id": "name", "label": "名字", "kind": "text", "value": "黑板推理"},
             {"id": "voice", "label": "音色", "kind": "select", "value": "Serena",
              "options": [{"id": "Serena", "label": "Serena 温柔女声（最接近）"}, {"id": "Vivian", "label": "Vivian 明快女声"}]},
             {"id": "topic", "label": "试做的题目", "kind": "text", "value": "0.999… 为什么等于 1"}]},
  {"id": "lost", "type": "text", "text": "原片的手绘线条动画做不了：用图解版式和逐步出现的文字代替。"}],
 "actions": [{"id": "confirm", "label": "做这个技能", "primary": true},
             {"id": "change", "label": "要改", "note": true}]}
```

Offer two or three voices that fit (`vf voices`), not all. End your turn after `card.py new`. If
the user answers in words instead, record it (`card.py decide`).

## 6. Write the skill

    vf skill new ID --name NAME --base <closest> --look DIR --speaker V --instruct "…" \
        --ratio 16:9 --tagline "…" --made-from "<what the reference is, in a few words>"

`--look DIR` takes the look (and the pictures it names, and the subtitle settings) from the
project. It lands in the user's skills (`$VF_HOME/skills/ID`). Then:

- `skill.json`: `summary` (what it makes, for what topics), `tags`, `input.hint` (a topic that
  fits), `gap`, `accent` (set from the look's accent), and `checks`, the shape of a good script of this kind
  ([README.md](README.md#skilljson)): `shots` from the reference's count of shots for its length, `line_chars`
  from its lines (about 10–30 characters a line is usual; under 8 merge, over 40 split), `story` and `brief`
  true. `vf skill new` copies the base's; change them to the reference's. `vf plan` holds the card while they fail.
- `SKILL.md` "How to write it", from notes.md, for the kind of video, never the reference's
  topic. Delete the `vf:write-me` lines. Open it with **The story**: the story engine of notes.md
  as a pattern for any topic (what pushes back in this kind, how the ladder climbs, where the low
  point and the turns fall, how it ends, what the running gag is), the rule that the script starts
  as `DIR/story.md` by `<viralfactory>/references/story.md` and passes its checks, and three to
  six topics or premises that leave room to climb (wild, not tame: 假如月亮每天远离地球1公里 rather
  than 假如手机每天便宜1元). Then write: what the video does for the viewer; the beats, each
  with its layouts and its words-on-screen pattern; how many lines, how long a line, characters a
  second; the hook and the ending as patterns; the tone; what must be true (facts, numbers with
  sources); what to avoid. The built-in skills are the model: short, concrete, about any topic.

## 7. The trial, compared until it reads as the same series

    vf use DIR --skill ID          # the project takes the skill's look and voice
    # DIR/story.md first (references/story.md), checked; then the whole trial script in
    # DIR/explainer.json, by the new SKILL.md
    vf pictures DIR; vf pick DIR s01=2 …; vf make DIR --yes   # a trial is yours to judge: no plan card
    vf skill compare DIR/reference/<file> DIR -o DIR/reference/compare-1

`compare-NN.jpg` puts the reference (left) beside the trial (right) at the hook and at the same
share of each video; `compare-title.jpg` puts the first title of each at full size, reference
above. `compare.md` lists the measured differences (background colour and texture, subtitle
place, size and colour, title size, how much is photo, seconds per shot, characters a second).
A different topic changes the words and pictures; the look and the pacing should not.

Read `compare-title.jpg` yourself: which colour the letters are and which is only their outline
or shadow, how heavy the type is, how soft the shadow. The measured title colour can be the
outline's or the shadow's (white letters with a dark halo on a light picture measure as dark
letters), and at the size of the pairs a black word with a white outline looks like a white word
with a black one.

Fix in the project, in this order: the look (`look` in `explainer.json`), the pacing (lines,
`gap`, `max_chars`, the voice), the script. `vf make DIR` again (only changed shots render again),
compare again into `compare-2`, and so on. What to change for each row of `compare.md`:

| row says | change |
| --- | --- |
| background colour / texture | `look.background` (`color`, `kind`, `amount`) |
| picture that never changes: more | a still background: `crumple` gives each shot its own drifting sheet; other kinds: fewer text-only shots in a row, or pictures. A fixed frame (a template's border) in both is no difference: a re-encoded reference measures low here from its noise alone (look at `fixed-layers.jpg`) |
| bright colours | `look.colors.accent` / `accent2`, `look.number.color`; a colour the reference spends on drawings we cannot make may go unused (say so in notes.md) |
| time on photos: less | more `photo` / picture shots, photographs rather than flat boards or pages, or `look.picture.dim` / `saturate` / `shade` too strong (a darkened grey photo measures as a drawing) |
| title font size | `look.title.scale` (cover and other titles), `look.keyword.scale`, `look.number.scale`, a cover's `size` |
| subtitle place / size / colour | `look.subtitles` (`y`, `size`, `color`, `stroke`, `box`) |
| characters per subtitle line | `subtitles.max_chars` (big subtitles hold fewer: a line never gets wider than 90% of the frame) |
| seconds per shot | shorter or longer lines; split a long line into two shots |
| cuts that are dissolves | `look.transition: "dissolve"`, or `transition` per shot (`cut` where a new point starts) |
| characters a second | `instruct` ("语速快", "语速偏慢") first; then `voice.rate` = reference ÷ trial, kept within 0.9–1.1 (faster than that sounds machine-made) |
| under the voice: not heard (reference) vs quiet between sentences (trial) | the reference never pauses: `voice.trim: true` and a `gap` of 0.05–0.1 |
| under the voice: music (reference) vs anything else (trial) | `vf music DIR QUERY`, `--pick N`, and `music.under` from `script.md`; a piece with long silences or a loud start does not fit (look at the sheet) |
| between sentences, against the voice: quieter / louder by N dB | `music.under` N lower / higher; a long `fade` over a music-only ending also measures quieter (1–1.5 s) |
| voice pitch | another `speaker` |
| loudness: quieter | `voice.loudness` = the reference's LUFS (short videos: about -14 to -11) |

When it holds, put the tuned look and voice back into the skill (`look`, the subtitle style,
`gap`, and the voice's `rate`, `trim`, `flow` and `loudness`) and fix the skill's rules if the script
needed them:

    vf skill look ID --from DIR

Read the trial's lines from start to end as a viewer would, before any look tuning, and hold them
beside the story engine of notes.md: as many rungs, a turn as sharp, an ending as good. A tame
script (a list of consequences of the same size, nothing pushing back, no turn) is rewritten
before the look is tuned: no look saves it.

**Done when** all four hold:
- the trial's `story.md` and its lines pass the checks of references/story.md, its plan passes the fresh viewer
  (references/viewer-review.md), and the story climbs and turns at least as much as the reference's;
- every look row of `compare.md` (colours, texture, subtitles, title size, picture kind, window)
  is same or close, or the difference is deliberate and written in notes.md;
- seconds per shot is within 30%, characters a second within 15% and loudness within 3 dB of the
  reference;
- at every pair of `compare-NN.jpg` you would say the two frames are from the same series, and in
  `compare-title.jpg` the letters, their outline and their shadow have the same colours and weight.

Four rounds without getting there: stop, and tell the user what is still different and why.

**Then the reuse check**, so the skill is a way of making a series and not one film. Take a second
topic of a different kind and a short script of the user's kind (two or three plain sentences), and
for each make a project with the new skill up to its plan only (`vf new … --topic` / `--script`, the
story and lines by SKILL.md, `vf plan DIR`; no voice, no render). The second topic's storyboard must
read as the same series as the trial (same story engine, same counter, same kinds of shot); the
script must come through word for word, in as many shots as its sentences need. What fails is a rule
SKILL.md does not state yet: write it there and check again.

## 8. Finish

    vf skill add-example ID DIR        # the trial becomes the first example (script, poster, film)
    vf skill check $VF_HOME/skills/ID  # no errors (the examples pass the skill's checks); deal with every warning

Write `DESCRIPTION.md` for people (能做什么 / 效果展示 / 如何使用 / 注意事项: how long a minute takes,
that it is free and local, what it cannot do) and delete its `vf:description-template` line.
Tell the user, in a few lines: what the skill makes, the story engine it learned (in a sentence), the trial (片长,
shots, and its one-breath retell), the last
`compare-01.jpg` (reference left, trial right), what was left out from the reference, the credits
the trial owes (`vf status DIR` lists them), and that it is in 技能 marked 我的, where 下载技能包
gives it to someone else.

## Changing a skill that already works

A rule added because one film went wrong can spoil the films that were right. The writer of a rule cannot tell
which: guesses about one's own change run high every time. So measure it.

1. **Is it the skill?** One bad film is chance until it happens again: the same model on the same topic writes a
   different script each time. Make the plan again twice (up to `vf plan`, no voice, no render). What goes wrong in at
   least two of the three is a fault of the rules; what goes wrong once is not a reason to change them.
2. **What kind of fault?** A step in the wrong order: move it. Two rules that ask for different things: keep one. A
   rule for one layout or one look that is written as a rule for all: name what it is for. A rule that is missing: only
   then add one. Look first whether the page already says it somewhere it is not seen.
3. **One change at a time**, and the smallest that could do it.
4. **Count both ways.** Plan the topics that failed and two that were right before, by the old text and the new. Write
   down what got fixed and what got broken, for each thing you check by itself (length, layouts, items named in the
   line, the turn): a total hides that one went up and another down. More than about one broken for five fixed: make
   the change narrower, or take it back.
5. **Then shorten.** Rules pile up at the end of a page; once the change holds, fold it into the place where the rule
   belongs, cut what now says it twice, and run `python3 scripts/docs_check.py`. Shortened text is a change too: step 4
   once more.
