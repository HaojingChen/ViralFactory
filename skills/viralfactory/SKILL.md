---
name: viralfactory
description: Short videos made with skills on the user's machine, a skill per kind of video. Explainer skills (冷知识科普, 一分钟看懂, 排行盘点, 人文历史解说, 手账知识笔记, 硬核科技拆解, 谬误拆解, 胶片冷知识, 深度解读, 推理画板, 假如推演, or the user's own) turn a topic, a script, the user's recorded voice, or their own photos and clips into a voiced portrait or landscape video: local voice, real pictures, code-drawn shots, subtitles, music. 歌词MV sets the user's own song and lyrics as moving type; 照着拍 gives a shooting card and cuts the user's phone clips into a beat-synced vlog. AI 看戏 (表情状态实时监测) puts a live panel of what the characters feel on a scene with faces. The recast skill (真人换角) puts the user's characters into an existing clip, keeping its motion and camera, on a model they choose. It also turns a video the user likes into a new skill (拆解爆款, 做同款) and packs skills to share. Videos stay editable in a web editor. Use it for any short video, explainer, 口播, 科普, 冷知识, 假如 / what-if, 财经 or 科技 deep dive, ranking or 从夯到拉 video, a lyric video (歌词MV) or a vlog from their phone clips (照着拍); choosing a topic or an angle (选题); a video from the user's script, voice, photos or clips (用我的素材做视频); a 横屏版 or 竖屏版; swapping people in a clip (视频换人); copying a viral video's form; sharing a skill; setting up ViralFactory; and whenever the folder holds ViralFactory's explainer.json, viralfactory.json or project.json. Not for lip-sync alone or editing a still.
---

# ViralFactory: one skill per kind of video

ViralFactory makes short videos the way a small studio would: pick a skill (one kind of
video, with its look, voice, pacing and examples), give it a topic, a script, a clip or
pictures, and get back a finished film. Everything runs on the user's computer.

**Two outputs.** Every job ends in a **video**: `final.mp4` and `project.json`, an editable
project the user keeps changing in the web editor. And the way a video was made can be the
output too: a **skill** (`skills/<id>/`: SKILL.md, skill.json, DESCRIPTION.md, examples/;
format in [skills/README.md](skills/README.md)) that the user keeps, packs into one .zip
(`vf skill pack`) and gives to someone, who imports it (`vf skill install`: checked; text,
data, pictures and films only, never code).

**Where a video lives, and where the user edits it.** Start a video with `vf.py new --skill …` and no
folder: it is made in the user's studio (`~/.viralfactory/studio/works/<date-time>/`, or the studio
`vf.py studio` last served) and the command prints `project: DIR`; use that DIR for the rest. Then the
video is in 我的作品 on the web page (`vf.py studio`, http://localhost:8780), and 「在编辑器打开」 there
opens the editor (http://localhost:8770: script on the left, video in the middle, the agent on the
right, the shots along the bottom). When the film is done, say so in those words: where to watch it,
and that 我的作品 → 在编辑器打开 is where they change it. If the web page is not running, start it in
the background (`vf.py studio`); or open the editor on the project directly (`vf.py open DIR`). Use
a folder of the user's only when they name one, and then point them to `vf.py open DIR`.

## Choose the route

| The user wants | Type | Follow |
| --- | --- | --- |
| A video from a topic, a script, their recorded voice or their own pictures and clips: explainers, 冷知识, news, rankings, history, study notes, tech breakdowns | explainer | [types/explainer/README.md](types/explainer/README.md), then the skill's own SKILL.md |
| The same video in another shape (横屏版 / 竖屏版) | explainer | `vf.py reframe` ([types/explainer/README.md](types/explainer/README.md), section 4) |
| The same video with other people or characters | recast | [types/recast/README.md](types/recast/README.md) |
| A scene with live state monitoring on the faces (AI 看戏, 表情状态实时监测) | watch | [skills/state-watch/SKILL.md](skills/state-watch/SKILL.md) |
| A new skill: from a video they like (拆解爆款, 做同款), a description, or one of their own videos | making a skill | [skills/MAKING.md](skills/MAKING.md) |
| To share or import a skill | packages | [skills/README.md](skills/README.md) |
| To get a computer ready, or a tool is missing | setup | `python3 scripts/vf.py setup` (below) |

**A script you write is a story first.** Choose the angle ([references/topics.md](references/topics.md): when the
user asks for ideas or gives a broad area, propose a few titles to pick from), then outline it in the project's
`story.md` by [references/story.md](references/story.md) (the hook and frame 0, the first payoff by 8 s, what pushes
back, where it turns, how it ends) and run its checks before writing the lines: a hit is watched for its first three
seconds and its story, a list of true facts is not. A new picture every 2–3 seconds. Before the user sees the plan,
a fresh viewer judges it ([references/viewer-review.md](references/viewer-review.md)): `vf.py plan DIR --draft`,
the review into `review/viewer.md`, fixes, then `vf.py plan DIR`. The user's own script, recording, lyrics or clips
stay as they gave them.

**Show the plan before making.** When the lines and pictures are set, give each shot a `brief` and run
`vf.py plan DIR`: a still of every shot, storyboard sheets in `DIR/plan/` and a 创作规划 card (the story, the
length, the sound, every shot with its line and what it shows). Show it to the user and end your turn; make the
film only after their yes. From the yes on, the editor holds the whole film as the plan's stills and replaces each
shot as it is made: tell the user they can watch it fill in. `vf.py make` refuses until the plan is confirmed, and again when the lines changed
after it (plan again). When the user hands it all over (你定、不用问我、直接做), do not wait: `vf.py make --yes`,
then tell them what you decided. A film cut from the user's own filmed clips needs no plan: its shooting card was one.

**What the plan checks, and the user's edits.** `vf.py plan` shows no card while something is open, and says what:
the skill's own checks (how many shots, how long a line, story.md, a `brief` on every shot: skill.json `checks`),
and a verdict for every picture picked from a search (look at each pick in its shot, then `vf.py review DIR s01=ok
s03=cut:0.4,0.3 s05=alt:2 s07=search:"night city"`). On the card the user can change a line, delete a shot, merge
it with the next or ask for another picture, and send 「按修改重出规划」: run `vf.py apply-plan DIR` (it writes the
lines, deletes and merges into explainer.json and leaves each picture request on its shot as `picture_note`),
fix the briefs and pictures of those shots, and `vf.py plan DIR` again for a new card.

**A thing comes on screen when the voice names it.** A viewer who has read the answer has no reason to wait for it. With
the study environment (`vf.py setup`) the layouts see to this: each phrase of a shot's title, kicker, label and number
comes in at its own word in the shot's line, and a figure that counts or a bar that grows stands at its value on that
word. So let the line say what the shot shows, and voice it early (`explainer.py voice DIR`): `cues.py check DIR` then
lists what comes in at which second and what the line never says (put it in the line, or name the words it waits for:
`"cue": {"title": "哈利法塔"}`). A clip you draw never has a word's second written in it: draw it with
`clips.py draw DIR SHOT PAGE`, and the page asks `cue('二十五')`, or marks a thing `data-cue="二十五"` (`"二十五+0.2s"` a little later; with `data-in="pop"` it
comes in by itself). It measures each marked thing against its word, makes a sheet of the picture just before and at
every word (look at it), and when the voice changes `vf.py make` draws the clip again. A sound of the shot's own waits
for words too: `"sfx": [{"at": "二十五", "kind": "pop"}]`. A shot that names something late opens on what is known already, not on a bare page. A picture gives
an answer away as well: keep it for the shot whose line says it. After making, `cues.py verify DIR` lists what is more
than 0.2 s from its word. `"cue": false` on a shot, or `"cues": false` for the film, leaves the timing to the layout.

**The voice is listened to.** With the study environment `voice.py make` compares every new line with what was heard of
it; a line with a syllable twice or a word dropped is said again (twice at most, the best take kept), and what is still
doubtful is printed: listen to it, or change its wording. A take you or the user do not like: `voice.py make DIR --again s03`.

**Check the words on screen after making.** Making measures every shot's text (cut off, out of the frame, under the
subtitles, covered, running into other text) into `DIR/render/qa.json`; `vf.py make` prints it and `vf.py status`
lists the shots. Fix each (shorter words or another layout), `vf.py make DIR --only s03,s07`, and look at a still of
each before handing the film over. The exported film is then looked over once from end to end (`finished.py DIR`): an
empty first frame, a black or stuck stretch, a flash at a cut, a silence, sound and picture of two lengths.

**After export: the post.** When the user is happy with the film, `vf.py publish DIR`. The first run prints what to
write into `DIR/publish.json` (5 titles, which one goes on the cover, a 简介 ending with a question, 3-8 hashtags): write
it from the film's own lines and run it again. `DIR/publish/` then holds the post to copy, 3 covers (3:4 and the film's
shape; look at `covers.jpg` and name other shots in `cover_shots` if none is strong), `subtitles.srt`, a version without
music for a platform's own, and a README; tell the user to tick the platform's AI-generated declaration when posting.

**English videos.** Chinese is the default. For an English one, start it with `vf.py new … --language English`
(explainer.json `"language": "English"`): an English voice, subtitles cut between words, English reading speed and
page defaults; write the script in English by the rules of [types/explainer/README.md](types/explainer/README.md)
section 1b and the skill's own "In English" note.

Continuing a job: a folder with `explainer.json` is an explainer (its `"template"` is the
skill's id: read that skill's SKILL.md first; when it has `"making"`, follow MAKING.md); a
folder with `viralfactory.json` is a recast. A request that is neither (lip-sync only, a
single still) is out of scope: say so.

## Skills

`vf.py skills` lists them: the built-in ones in `skills/`, the user's in `$VF_HOME/skills`
(default `~/.viralfactory/skills`). `vf.py skill show ID` prints one.

| Skill | Kind of video |
| --- | --- |
| `quick-science` 冷知识科普 | one question, answered in a minute |
| `one-minute` 一分钟看懂 | the background of one piece of news, at a news pace |
| `ranking` 排行盘点 | a TOP list or a tier board, one item at a time |
| `history-story` 人文历史解说 | a cinematic narration of a place or a moment in history |
| `study-notes` 手账知识笔记 | a method explained gently, like leafing through a notebook |
| `tech-decoded` 硬核科技拆解 | one technology taken apart |
| `fallacy-debunk` 谬误拆解 | a belief that feels right, tested with numbers until it falls |
| `history-film` 胶片冷知识 | a historical figure's lesser-known facts, in a carved-wood film frame |
| `deep-dive` 深度解读 | an industry, a price or a company explained, in a premium black-gold or tech-blue look |
| `case-board` 推理画板 | follow clues, receipts and arrows across a moving board to explain a case, a cost or a mechanism |
| `what-if` 假如推演 | a "what if" premise pushed into an adventure, told in subtitles over music |
| `lyric-mv` 歌词MV | the user's own song and lyrics as moving type |
| `shoot-along` 照着拍 | a shooting card for the user's phone, then their clips cut into a beat-synced vlog |
| `state-watch` AI 看戏 | a film scene or the user's own clip, with a ring on the face and a live panel of what the character feels |
| `recast` 真人换角 | the user's clip with their own people in it |

When none fits, use the closest and say what differs, or make a new one (MAKING.md).

## Shared by every type

- `voice.py`: the voice-over (Qwen3-TTS on the CPU; preset, described or cloned voice; `flow` says a few lines as one passage, a shot's `tone` sets how a beat is said),
  cached per line.
- `search_media.py`: stock pictures and clips (Wikimedia Commons; Pexels with a key in
  `PEXELS_API_KEY_FILE`), with their credit and licence.
- `runners/render_html`: shots drawn by code in a browser.
- `project.py` and `editor.py`: the editable result and its web editor (port 8770). The
  editor's chat runs the agent in the project folder; `card.py` shows decisions there as
  cards the user clicks.
- `gallery.py serve STUDIO` (= `vf.py studio`): the web page for all of it (port 8780):
  skills with their example films, "用这个技能做视频", 做技能 (from a reference video, a
  description or a work), 导入技能包 / 下载技能包, and 我的作品 with 下载 MP4 and 做成技能.

## Set up this computer

`python3 scripts/vf.py setup` checks Python, ffmpeg (with drawtext), Node.js, a Chromium
browser, the fonts, the voice environment and the agent's skill folder, and prints the
install command for this system (Linux, macOS or Windows) for anything missing.
`--install` does what needs no admin rights (the renderer's driver, the fonts); `--tts` adds
the voice environment in `$VF_HOME/tts`, found without any variable; `--study` adds the study
environment, which hears when each word is said (words and figures come in as the voice names
them, subtitles follow it; also needed to make a skill from a video); `--agent codex|claude|
agents` puts the skill where that agent looks. On Windows use `py` for `python3`. A missing
system program is the one thing to stop and ask the user about; say what to install in one
plain sentence.

## Talk like a producer

Assume the user is not technical. Talk about their video, its shots, its voice, progress
and cost. Keep commands, paths and tool names out of messages unless the user asks or must
act on them. Decide what you can see for yourself; ask only about facts you cannot infer,
and put those questions in one confirmation (a card when the user is in the editor). When you
cannot start without one answer (no topic, which direction, the ratio or the voice not chosen),
ask it as one question with answers to click, not a paragraph: `card.py ask DIR --question …
--option … --option …` ([references/cards.md](references/cards.md#asking-one-question)), one
question at a time, and end your turn; the answer comes back as the user's next message. Never
spend money, upload the user's files or use a GPU outside the machine's scheduler without
that confirmation. Before calling anything done, look at the frames you are describing.

## Scripts

Python 3.10+ and `ffmpeg`/`ffprobe` 6 or newer (`vf.py setup` checks the rest; recasting also
needs Pillow and numpy). Each script has `--help`.
The scripts are exact about what can be counted and blind to pictures: when a script and
your eyes disagree, the frames win and the disagreement becomes a finding.

| Script | Use |
| --- | --- |
| `vf.py setup / skills / voices / new / mine / pictures / pick / review / plan / apply-plan / make / qa / reframe / status / publish / open / studio / skill …` | One command over the others, for people and agents (`--json` on the read commands): `setup` checks and prepares this computer (Linux, macOS, Windows); list skills and voices, start with a skill (from a topic, a script, a recording, the user's own pictures and clips), find pictures and record a verdict on each pick, show the plan and write the user's edits on it back, make the film and measure its words on screen, the same film in another shape, see where a project stands and what is next, open the editor or the gallery; `skill show / check / pack / install / from-work` for the second output |
| `skills.py list / show / check / pack / install / from-work` | Skills: list built-in and yours, check a folder, pack one .zip to share, install a package (refuses anything but text, data, pictures and films), turn a finished explainer into a skill |
| `init_project.py` | New project: layout, inputs, project-local scripts and cards, run log, doctor |
| `doctor.py` | Python, Pillow, numpy, ffmpeg, and whether each channel's key is set (never prints one) |
| `models.py list / show / resolve / check` | Every model, channel and strategy with its evidence; one card in plain words; the project's effective profile; validate a card |
| `shots.py detect / split / audio` | Find cuts, write `shots.json`, cut frame-accurate shots, extract the sound |
| `audit.py cuts / transitions / final` | Measure every switch point and dissolve; propose the dissolves to rebuild; compare the export with the source frame by frame |
| `frames.py grab / sheet / strip / pair / likeness / board` | Exact stills; contact sheets; original-over-result strips; side-by-side pictures; one row per second next to the user's picture; a labelled page of pictures for the pack |
| `plan.py windows / fill / check / labels` | Windows from the shots and the card; each window's inputs fitted to the model; arithmetic, limits and prompt lint; how the prompt names each input |
| `conform.py join / split / fit / still / pad / check` | Join per-shot files into a window's carrier; cut an output back into its shots; fit without retiming; hold a still; verify alignment |
| `agreement.py draft / write / check / show` | The terms from the plan; save them on the user's yes; test one request; print them |
| `run.py prepare / dry-run / submit / wait / poll / collect / status / settle / reset / locator` | One request per attempt folder, the same steps on every model and service |
| `assemble.py` | Join the final shots, rebuild the listed dissolves, lay the original sound back |
| `project.py init / sync / export` | The editable project: `project.json` (segments with their versions, text and audio tracks) from the finished shots; pick up new attempts and redone shots; render it to MP4 (H.264 in TV range, BT.709; -14 LUFS; a small 「ViralFactory」 on a see-through plate; a plate behind subtitles over light or busy pictures) |
| `card.py new / decide / show / list / models / ask` | Decision cards in the editor's chat: check and show one, record a decision given in words, read it back; the video-model choice built from the model cards; one question with answers to click |
| `editor.py` | The web editor on `project.json`: script column, storyboard, preview, versions, trim, text, volume, redo marks, export, and a chat with the agent (`.editor/agent.json`) |
| `voice.py speakers / make / layout` | Voice-over: preset, described or cloned voice (Qwen3-TTS, local), each line cached; `voice/lines.json` (timings) and `voice/narration.wav` |
| `search_media.py images / videos / providers` | Stock pictures and clips (Pexels with a key in PEXELS_API_KEY_FILE; pictures also from Wikimedia Commons, no key), downloaded with their credit and license, and a numbered sheet to look at before picking |
| `explainer.py new / skills / mine / reframe / check / pictures / pick / review / voice / render / still / plan / apply-plan / qa / build` | The explainer type: start with a skill (`--skill ID|DIR`; `--media` the user's own pictures and clips), search and pick pictures for every slot at once (`s03=mine:2` puts the user's own), then from `explainer.json` to rendered shots with their voice (a drawn chart, curve, list, steps, route or timeline brings each item up as the voice names it) and a `project.json` with subtitles and sound effects |
| `cues.py sheet / check / verify / at` | When each word of each line is said; which text on screen is bound to which word; after making, how far each is from it |
| `clips.py draw / still / check` | A clip drawn by code (an HTML page or a Python script) timed by the words of its shot's line; one moment of it, named by a word; which clips are off their words or older than the voice |
| `said.py PROJECT` | Lines the voice does not say as written (`voice.py make` runs it on new lines) |
| `finished.py PROJECT` | The exported film looked over from end to end (`vf.py make` runs it) |
| `cn_digits.py PROJECT` | The explainer's subtitles show numbers as digits (一九〇〇年 → 1900年, 百分之五十点七 → 50.7%) while the voice says them: every line whose subtitle changes, and the numerals kept as words; `--test` checks the rules |
| `gallery.py prepare / serve` | The gallery: skills by category with their example films, "用这个技能做视频" → a new project open in the editor with the agent started; download a skill as a package, import one, download a work's MP4, turn a work into a skill |
| `check_project.py prep / final` | Files, frame counts, the plan, prompts against inputs, the agreement, review verdicts; exit 1 on any FAIL |
| `build_replay.py` | `replay/index.html`, the visual record of the run |
| `trace.py init / decision / note / artifact / run / finish / status` | Append-only run log in `.trace/` |
