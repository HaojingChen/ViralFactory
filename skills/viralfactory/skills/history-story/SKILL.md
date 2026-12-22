---
name: vf-history-story
description: "人文历史解说（ViralFactory 技能）：电影感的旁白，讲一段历史或一个地方的故事。黑边银幕、胶片颗粒、衬线字和低沉旁白，用老照片和文物讲一个人、一处古迹、一段往事。 Makes a voice-over explainer video (9:16/16:9, MP4, about a minute) from a topic or the user's own script: a local TTS voice, real pictures, code-drawn shots and subtitles. Use it when the user asks for a 人文历史解说 video, a video like its examples, or names this skill. Needs the ViralFactory runtime (vf)."
---

# 人文历史解说 (history-story) — a ViralFactory skill

电影感的旁白，讲一段历史或一个地方的故事。黑边银幕、胶片颗粒、衬线字和低沉旁白，用老照片和文物讲一个人、一处古迹、一段往事。

## Make a video with it

The runtime is `vf`: `python3 <viralfactory>/scripts/vf.py`, where `<viralfactory>` is the
`viralfactory` skill (installed beside this one, or wherever `$VF_ROOT` points). If it is
missing, tell the user this skill needs ViralFactory installed; do not imitate it by hand.

1. Start: `vf new --skill history-story` with `--topic "…"` (you write the script) or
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

A documentary-style story: a place, a person or an event, told with real old pictures, period
art, maps and a few moving clips under a deep narrator. About a minute: 14–20 lines, 50–65
seconds. Tone: calm, vivid, respectful; history over legend.

**The story** (`<viralfactory>/references/story.md`): open on the most dramatic moment (a sealed door
opened after 900 years, a fleet of 200 ships leaving port), then go back; a person who wants
something and what stands in the way; a decision and its cost; one turn the viewer did not know
(what was lost, who took it, what it led to); the ending is what it changed, and one human detail
that calls back the opening picture.

Every shot shows a picture or a clip; no shot is words on the bare dark page. The layouts:
- `photo` (most shots): a full-screen picture with a short `title` (2–8 characters a row, one
  `**…**` word in gold) and often a `kicker` that dates or places it ("1908 年，伯希和在藏经洞").
  `motion` push, pull, left or right; a clip (`video`) where something moves.
- `cover`: the title card (`kicker` 人文历史, the subject's name as `title`) and the ending.
- `number`: one figure that matters ("27,800多人", "45,000多㎡"), counting up over a clip or
  picture of the subject, with a `kicker` that says what it counts and `show` mapping the
  spoken figure to the digits (`"show": {"两万七千八百多人": "27,800多人"}`).
- `grid`: two or three period pictures at once, each `label` naming its period and place
  ("北魏 · 第 435 窟").
- `route`: a voyage or a march on a real map (`image`: a free map, recoloured to the dark
  palette and cropped to the voyage), stops in travel order. A stop comes up as the line names
  it; the stops it does not name are spread between the named ones.
- `compare`: two things side by side, each card with its own picture.
- `split`: an artwork or object with its caption in `label` ("明代沈度《瑞应麒麟图》").
- Not `list`, `steps`, `qa`, `chart`, `line`, `keyword`, `quote` or `timeline`: cards without
  a picture read as slides in this look. Put a date in a `kicker` or a title instead.

Structure (beats, 14–24 shots in all). A new picture every 2–3 seconds (`<viralfactory>/references/story.md`, "Pace"): a beat below is one to three shots, each a clause of 8–16 characters with its own picture; mark the shot where the first surprise lands `"beat": "payoff"` (it starts by 8 s); a cinematic film may hold a picture to 3–4 s:
1. Cold open (1 line): a scene or a striking number on a full-screen moving `photo`.
2. Title card (1 line): "这里，是敦煌莫高窟。" / "这，就是郑和下西洋。" on `cover`.
3. The story in order (6–8 lines): mostly `photo`, with one `number` and one or two of `grid`,
   `route`, `compare` or `split` where they fit.
4. What remains today (1 line): a present-day photo.
5. Ending (1 line): a callback to the hook ("一千六百年的风沙，没能抹去这些颜色。") as a `cover`
   over a picture or clip, `subtitles: false` (its title shows the words), `pause_after` 1.4.
   No channel name, no "关注".

Lines and pace:
- The voice plays at 1.2× with the pauses inside a line cut to 0.15 s: about 4.1–4.6 spoken
  characters a second, and 0.35 s between lines. Lines are 8–20 characters; 15–18 lines of 200–260
  characters make 55–61 seconds.
- Numbers as they are said (一千六百多米, 两万七千八百多人, 公元三六六年); the subtitle shows
  digits. Write years with 零, not 〇 (一四零五年, 一九零零年): this voice misreads 〇.
- A rare character the voice misreads: write a common one that sounds the same and keep the
  right one in the subtitle with `show` (乐僔 is said from 乐尊: `"show": {"乐尊": "乐僔"}`).
  The subtitles come from the script, so they hide a misread: listen to names and years after
  the build.
- Facts as the sources state them; where historians disagree (sizes of fleets, dates of
  legends), say "据史书记载" or "学界仍有争议". No invented dialogue or quotes.
- `transition: "dissolve"` into every `grid`, `compare`, `split` and `route` (their cards and
  pictures fade in on the dark page, so a plain cut lands on a near-black frame) and into the
  ending `cover`.

Pictures and clips:
- Museum objects, period art, archive photos, old maps and present-day photos from Wikimedia
  Commons (NASA and other public-domain sources are fine). Look at the sheet before picking: no
  text or watermarks, no modern copy passed off as the original (a replica cave is not the cave),
  no identifiable living people.
- Two to four moving clips a film: `vf pictures DIR --videos --only sNN` (waves, an animal, a
  timelapse), with `video_start` at the good part; a clip at least as long as its shot. Every
  still drifts by itself.
- A small picture (under about 900 px on its long side) goes on `split`, or is framed as a
  print over a blurred copy of itself (dunhuang s08), never stretched to fill the frame.
- Never a generated picture of a historical person or event presented as real; a generated
  scene, if any, is marked "AI 示意".
- Licences: CC0 and public-domain pictures need no credit but keep their `source`; CC BY and
  CC BY-SA pictures, clips, maps and music need their credit in `source.credit` and in the
  shot's `credit` (`vf pick` writes both; listed in cite.md beside the film). Say when you
  changed a picture ("（改色裁切）"). Never anything without a free licence.

**In English** (`vf new --skill history-story --language English …`): the voice, the subtitle
lines and the timing switch to English by themselves; the rules above hold, counted in words
("English films" in `types/explainer/README.md`): a count of Chinese characters is about two-thirds
as many English words (a line of 15 characters ≈ 10 words), a title row of 2–8 characters ≈ 1–4
words. Write plain spoken English, numbers in digits as they should be shown (500 million, 1,300,
3.9%), units as words (kilometers, not km); `kicker`, `title`, `label` and item names in English
too. A `kicker` dates or places a shot ("1908, Pelliot in the Library Cave"); names in their usual
English spelling (Zheng He, Dunhuang).

## Look and voice (already set by `vf new`)

- style `cinema` (电影感): near-black, letterbox bars, film grain, serif type, gold accent
- voice: 曼波, the default of every skill (a new project already has it: leave `--speaker` out; it is said one way, so `instruct` and `tone` do nothing). This skill's own voice, when the user asks for it: Uncle_Fu: 低沉醇厚，语速稍快，像纪录片旁白一样有故事感; played at 1.2× (keep it); the
  silence around lines cut and pauses inside a line shortened (trim); the voice levelled to
  -14 LUFS
- music: Finding Movement by Kevin MacLeod (incompetech.com, CC BY 4.0, credited), 20 dB under
  the voice, fading out over the last 1.2 s
- sound effects on: a whoosh into cuts, a hit when a cover title lands, a pop when a number
  stops, a tick as each grid picture or route stop comes up and a ding at the last stop
- the export brings the finished mix to -14 LUFS with peaks at or under -1 dBTP, puts 「ViralFactory」
  at the top right, and a see-through plate under the subtitles over light or busy pictures
- subtitles at most 14 characters a line
- 0.35 s between lines


## Motion-graphics components

Besides the layouts above, any shot can use one of the 41 motion-graphics components (number roll, ring, pie, race, gauge, VS, before/after, funnel, clock, calendar, relation map, flow, mind map, flight map, chat, post, news card, document, search box, danmaku, name card, split screen, checklist, highlight, photo callout, phone frame and more). Each has its own landscape and portrait design and follows the film's look. Put the component name in the shot's `layout` and fill its fields; the [component catalog](../../types/explainer/components/CATALOG.md) lists every one with its fields and limits. Preview with `python3 scripts/components.py sheet --style <look> --ratio <16:9|9:16> --only <names> -o sheet.jpg`. Pick a component when it says the beat better than a photo: a share, a ranking, a before/after, a conversation, a document. Don't use the same one more than twice in a film.

## Examples

Finished scripts made with this skill: learn their look, their layouts and how a shot is built, never their words. One marked *older* was made before the opening and pace rules of references/story.md (its first seconds and its pace are slower than they now ask): take only its look.

- `examples/dunhuang.json` — 敦煌莫高窟 (11 shots) *older*
- `examples/zhenghe.json` — 郑和下西洋 (11 shots) *older*
- `examples/apollo11.json` — 阿波罗11号（横屏，用自己的素材） (11 shots) *older*
