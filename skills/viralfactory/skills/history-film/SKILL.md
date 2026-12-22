---
name: vf-history-film
description: "胶片冷知识（ViralFactory 技能）：历史人物的冷知识，装进一格胶片里，像讲故事一样讲给你听。 Makes a voice-over explainer video (9:16, MP4, about a minute) from a topic or the user's own script: a local TTS voice, real pictures, code-drawn shots and subtitles. Use it when the user asks for a 胶片冷知识 video, a video like its examples, or names this skill. Needs the ViralFactory runtime (vf)."
---

# 胶片冷知识 (history-film) — a ViralFactory skill

历史人物的冷知识，装进一格胶片里，像讲故事一样讲给你听。

## Make a video with it

The runtime is `vf`: `python3 <viralfactory>/scripts/vf.py`, where `<viralfactory>` is the
`viralfactory` skill (installed beside this one, or wherever `$VF_ROOT` points). If it is
missing, tell the user this skill needs ViralFactory installed; do not imitate it by hand.

1. Start: `vf new --skill history-film` with `--topic "…"` (you write the script) or
   `--script FILE` (the user's own words, kept word for word). `--ratio` one of
   9:16; `--speaker` one of `vf voices`. Not installed? Pass this folder's path to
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

A historical figure's (or object's, or place's) cold facts, told like a story to a friend over
tea: a question in big letters, who it is in a line or two, then two or three surprising facts,
each shown with its proof (a painting, a piece of writing, a seal, a map), and an ending that
lands on one spoken line: what later ages said of the person, or their own words about their
life. 50–60 seconds; calm, even and warm, never shouting. It fits emperors, poets, painters,
inventors, an old object or a city.

**The story** (`<viralfactory>/references/story.md`): the question in big letters is one a friend would
ask back ("一个皇帝，怎么能把国家玩没了？"); each surprising fact climbs over the last (a hobby → an
obsession → a lost empire); one fact turns how the viewer saw the person; the closing line (what
later ages said, or their own words) answers the question and calls back the first picture.

Everything sits in the film frame (wood, film bands, the picture window, the black subtitle band,
the ink landscape at the bottom), and every layout draws inside the window. Layouts:
- `photo` for most shots (10–12 of 16): the painting, calligraphy, seal or place the line is about.
- `cover` twice: the hook and the ending.
- `keyword` (2–3 a film) for the name a fact turns on, said in its line: 瘦金体, 花石纲, 东坡居士,
  苏堤, 靖康之变. `title` 2–4 characters, `label` what it means or where (纲：成批运货的船队,
  东坡：黄州城东的坡地), over a picture or clip of the thing.
- `route` (at most one) for an exile, a capture or a journey, drawn on a map (see Pictures):
  `title` (贬谪黄州, 被掳北上), `label` with its year in `**…**`, which shows in a red box
  (**1080年**到此，一住四年多), each stop's `text` its name today (今开封). A stop named in the line
  comes up as it is said; when the line names none ("他被掳到北方，再也没能回来"), give each stop
  an `at` (seconds into the shot, about 0.6 s apart) so the last one and the label stand a
  second or more before the cut.
- `grid` (at most one) for two works the line names together (《兰亭序》和《祭侄文稿》), each with a
  short `label` (第一 · 兰亭序).
No lists, charts, timelines or counting numbers: the pictures carry the story.

Structure (beats, 16–26 shots in all). A new picture every 2–3 seconds (`<viralfactory>/references/story.md`, "Pace"): a beat below is one to three shots, each a clause of 8–16 characters with its own picture; mark the shot where the first surprise lands `"beat": "payoff"` (it starts by 8 s):
1. Hook (1 shot, about 3 s): the question as a `cover` `title` in three short lines of at most 6
   characters (`\n` between): "宋徽宗有哪些\n让你意想不到\n的冷知识？", over the person's best-known
   picture; `subtitles: false` (the words are already on screen) and `transition: "cut"`.
2. Who (2–3 lines): the name, when they lived or reigned, what they are known for; portraits or
   their own work.
3. Fact one (2–4 lines): the surprise in the first line, the proof in the next: the work itself,
   then its name as a `keyword` or a closer look at it.
4. Fact two, the strongest (4–6 lines): shorter lines, faster; each a new picture or a closer
   look at the same one.
5. What it led to (1–3 lines), said plainly ("最后……", "1127年……"); a `route` if it is a journey.
6. Ending (1 shot, spoken): a `cover` over a wide painting, its line the verdict or the person's
   own words, its `title` the same words in two short lines, a `kicker` saying whose words they
   are, `subtitles: false`, and `pause_after: 1.8` so the music plays on under the title before
   it fades: `{"layout": "cover", "line": "后人评他：诸事皆能，独不能为君。", "title":
   "诸事皆能\n独不能为君", "kicker": "后人评宋徽宗", "subtitles": false, "pause_after": 1.8}`.
   Best when it calls back to the film: 苏东坡's "问汝平生功业？黄州惠州儋州。" after 黄州 and 惠州
   were both in it. No channel name, no "关注我".

Transitions: `dissolve` (the skill's default) inside one fact, when the next shot looks closer at
the same thing or stays on the same subject; `"transition": "cut"` on the shot where a new fact
starts. About half the cuts dissolve.

Lines and pace:
- The voice runs about 4.2 characters a second while it speaks (about 3.7 over the film, gaps
  and pauses included): lines of 8–14 characters, about 200 characters in all; 18–22 lines make
  50–60 seconds. Subtitles carry at most 8 characters a line, so give a long line a comma where a
  viewer would pause, or a `|` where it may break without one (not read, not shown):
  "派人从江南|一船一船往京城运".
- A long shot is fine where the picture deserves it (a scroll travelled with `motion: "left"`),
  but no line over 22 characters.
- The voice misreads rare characters in names (佶, 瞻, 儋) and may read 为 as wèi. Write the line
  with a common character of the same sound and give the shot `show` with the real one:
  `"line": "宋徽宗赵吉，是北宋的第八位皇帝，", "show": {"赵吉": "赵佶"}` (also 子沾 → 子瞻, 丹州 → 儋州,
  独不能维君 → 为君); the subtitle shows the real name, and a `title` simply uses it. After the
  build, check every name: with the study environment, speech recognition's reading of each
  line is in `DIR/voice/cache/*.times.json` ("text").

Pictures:
- Public-domain paintings, portraits, calligraphy, rubbings, seals, maps and old photographs
  from Wikimedia Commons. Search a work by its Chinese title (瑞鹤图, 千里江山图, 瘦金体) and a person
  by name; things in English (bronze ding, Forbidden City). `vf pick` fills in the credit of
  CC BY / CC BY-SA pictures (listed in cite.md beside the film; public domain and CC0 need
  none); one picture to one shot unless the next shot looks closer at it.
- Take the largest file there is: the window is 1080 px wide and about 1030 px tall, and a
  picture blown up more than about 1.3× looks soft in it. `zoom` on a detail (`focus` on it) only
  when the file is big enough for that.
- Every picture drifts slowly by itself; `motion` picks the way: `left` or `right` along a wide
  handscroll, `down` a hanging scroll, `push` into a face, a seal or a few characters. `focus`
  keeps the subject in the window.
- A clip beats a still where a free one shows the thing (water, a place as it is today), but
  never with recognisable people in it.
- A `route`'s map: NASA's Blue Marble (Commons "Whole world - land and oceans 12000.jpg", public
  domain) cropped to the region, squeezed to true proportions and toned sepia; read each stop's
  `x`, `y` off that picture and say what was done in the source's `what`.
- Never stills from films or TV series, actors, or generated pictures passed off as historical;
  no identifiable living people.

Facts:
- Every date, number, title and claim as standard histories and museum records give them. Where
  it is a legend or disputed, say "相传" / "据说" / "有一种说法"; never a legend as fact.
- A picture named in a line ("他画的瑞鹤图") must really be that work; a verdict or a poem in the
  ending must be quoted as written and said whose it is.

Music and sound: the skill brings a calm piece, "Shenyang" by Kevin MacLeod (CC BY 4.0: its credit
is already set and must stay), 16 dB under the voice; the export levels the film to -14 LUFS. For
another, `vf music DIR "guzheng"` (or erhu, xiao flute, ambient): a steady piece without long
silences, under a free licence, credited; keep `under`. Leave the sound effects on (a soft whoosh
into a cut, a hit when a cover's title lands, a pop on a keyword, a ding at a route's last stop).

**In English** (`vf new --skill history-film --language English …`): the voice, the subtitle
lines and the timing switch to English by themselves; the rules above hold, counted in words
("English films" in `types/explainer/README.md`): a count of Chinese characters is about two-thirds
as many English words (a line of 15 characters ≈ 10 words), a title row of 2–8 characters ≈ 1–4
words. Write plain spoken English, numbers in digits as they should be shown (500 million, 1,300,
3.9%), units as words (kilometers, not km); `kicker`, `title`, `label` and item names in English
too. Facts and names stay in their own language where they are terms (the Su Causeway, the Jingkang
Incident); a `title` of 1–3 words, `label` what it means.

## Look and voice (already set by `vf new`)

- its own look (`explainer.look` in skill.json), from style `cinema`; background image; fonts title sans, body sans, number sans; accent #c8102e; a picture window
- voice: 曼波, the default of every skill (a new project already has it: leave `--speaker` out; it is said one way, so `instruct` and `tone` do nothing). This skill's own voice, when the user asks for it: Uncle_Fu: 嗓音低沉浑厚的中年男声，语气平稳，像在给朋友讲历史故事; played at 1.3× (keep it); silence around lines cut (trim); loudness -14 LUFS
- music under the voice: Shenyang — Kevin MacLeod (incompetech.com), CC BY 4.0, 16 dB under it (keep it, or `vf music` for another piece of the same kind)
- subtitles at most 8 characters a line
- 0.25 s between lines


## Motion-graphics components

Besides the layouts above, any shot can use one of the 41 motion-graphics components (number roll, ring, pie, race, gauge, VS, before/after, funnel, clock, calendar, relation map, flow, mind map, flight map, chat, post, news card, document, search box, danmaku, name card, split screen, checklist, highlight, photo callout, phone frame and more). Each has its own landscape and portrait design and follows the film's look. Put the component name in the shot's `layout` and fill its fields; the [component catalog](../../types/explainer/components/CATALOG.md) lists every one with its fields and limits. Preview with `python3 scripts/components.py sheet --style <look> --ratio <16:9|9:16> --only <names> -o sheet.jpg`. Pick a component when it says the beat better than a photo: a share, a ranking, a before/after, a conversation, a document. Don't use the same one more than twice in a film.

## Examples

Finished scripts made with this skill: learn their look, their layouts and how a shot is built, never their words. One marked *older* was made before the opening and pace rules of references/story.md (its first seconds and its pace are slower than they now ask): take only its look.

- `examples/song-huizong.json` — 宋徽宗的冷知识 (16 shots) *older*
- `examples/su-dongpo.json` — 苏东坡的冷知识 (16 shots) *older*
