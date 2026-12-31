---
name: vf-history-story
description: "人文历史解说（ViralFactory 技能）：用电影感的画面，讲一段历史或一个地方的故事。黑边银幕、胶片颗粒和衬线字，用老照片和文物讲一个人、一处古迹、一段往事。 Makes a voice-over explainer video (9:16/16:9, MP4, about a minute) from a topic or the user's own script: a local TTS voice, real pictures, code-drawn shots and subtitles. Use it when the user asks for a 人文历史解说 video, a video like its examples, or names this skill. Needs the ViralFactory runtime (vf)."
---

# 人文历史解说 (history-story) — a ViralFactory skill

用电影感的画面，讲一段历史或一个地方的故事。黑边银幕、胶片颗粒和衬线字，用老照片和文物讲一个人、一处古迹、一段往事。

## Make a video with it

The runtime is `vf`: `python3 <viralfactory>/scripts/vf.py`, where `<viralfactory>` is the
`viralfactory` skill (installed beside this one, or wherever `$VF_ROOT` points). If it is
missing, tell the user this skill needs ViralFactory installed; do not imitate it by hand.

The work goes as in "The order of work" of the explainer guide (`<viralfactory>/types/explainer/README.md`): read
that page first. Where a rule below differs from it, the rule below wins. For this skill:

1. Start: `vf new --skill history-story` with `--topic "…"` or `--script FILE`; `--ratio` one of 9:16, 16:9. Not
   installed? Pass this folder's path to `--skill` instead of the id.
2. With `--topic`: the angle, `DIR/story.md` and its checks (`<viralfactory>/references/topics.md`,
   `story.md`), then `DIR/explainer.json` by the rules below. Facts must be right.
3. Pictures: `vf pictures DIR`, the sheet, `vf pick`, a verdict for every pick (`vf review`).
4. Plan: `vf plan DIR --draft` and a fresh viewer, then `vf plan DIR`; make nothing before the user's yes.
5. Make: `vf make DIR`, fix what it reports, and look at a frame of every shot before you hand it over.

## How to write it

A documentary-style story: a place, a person or an event, told with real old pictures, period
art, maps and a few moving clips under a deep narrator. About a minute: 16–24 lines, 50–65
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
- About 5 characters a second over the film with the default voice, its pauses included: 250–320 characters make
  50–63 seconds. Lines are 8–20 characters, 0.35 s between them.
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

**In English** (`vf new --skill history-story --language English …`; the rules are in
`<viralfactory>/types/explainer/guides/english.md`). A `kicker` dates or places a shot ("1908, Pelliot in the Library Cave"); names in their usual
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
- the export brings the finished mix to -14 LUFS with peaks at or under -1 dBTP, and puts a see-through plate under the subtitles over light or busy pictures
- subtitles at most 14 characters a line
- 0.35 s between lines

## Motion-graphics components

Any shot can use a motion-graphics component ([catalog](../../types/explainer/components/CATALOG.md),
[how](../../types/explainer/guides/components.md)): its name in `layout`, its fields on the shot. Pick one when it says the
beat better than a photo (a share, a ranking, a before/after, a conversation, a document), none more than twice in a film.

## Examples

Finished scripts made with this skill: learn their look, their layouts and how a shot is built, never their words. One marked *older* was made before the opening and pace rules of references/story.md (its first seconds and its pace are slower than they now ask): take only its look.

- `examples/dunhuang.json` — 敦煌莫高窟 (11 shots) *older*
- `examples/zhenghe.json` — 郑和下西洋 (11 shots) *older*
- `examples/apollo11.json` — 阿波罗11号（横屏，用自己的素材） (11 shots) *older*
