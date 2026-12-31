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
| A video from a topic, a script, their recorded voice or their own pictures and clips: explainers, 冷知识, news, rankings, history, study notes, tech breakdowns | explainer | [types/explainer/README.md](types/explainer/README.md), then the skill's own SKILL.md, which wins where the two differ |
| The same video in another shape (横屏版 / 竖屏版) | explainer | `vf.py reframe` ([types/explainer/guides/extras.md](types/explainer/guides/extras.md#another-shape)) |
| The same video with other people or characters | recast | [types/recast/README.md](types/recast/README.md) |
| A scene with live state monitoring on the faces (AI 看戏, 表情状态实时监测) | watch | [skills/state-watch/SKILL.md](skills/state-watch/SKILL.md) |
| A new skill: from a video they like (拆解爆款, 做同款), a description, or one of their own videos | making a skill | [skills/MAKING.md](skills/MAKING.md) |
| To share or import a skill | packages | [skills/README.md](skills/README.md) |
| To get a computer ready, or a tool is missing | setup | `python3 scripts/vf.py setup` (below) |

**What every explainer keeps to** (how, step by step: "The order of work" in
[types/explainer/README.md](types/explainer/README.md)):

- **A script you write is a story first.** The angle ([references/topics.md](references/topics.md): when the user asks
  for ideas or gives a broad area, propose a few titles to pick from), then the project's `story.md` by
  [references/story.md](references/story.md) and its checks, then the lines. A list of true facts is not watched to the
  end. The user's own script, recording, lyrics or clips stay as they gave them.
- **One confirmation, before making.** A fresh viewer judges your draft
  ([references/viewer-review.md](references/viewer-review.md)), then `vf.py plan DIR` makes the storyboard and a 创作规划
  card. Show it and end your turn; make the film only after the user's yes. `vf.py make` refuses without it, and again
  when the lines changed after it. When the user hands it all over (你定、不用问我、直接做), do not wait: `vf.py make DIR
  --yes`, then tell them what you decided. A film cut from the user's own filmed clips needs no plan: its shooting card
  was one.
- **A thing comes on screen when the voice names it.** So the line says what the shot shows. The layouts see to the
  timing, given the study environment (`vf.py setup --install --study`).
- **What the tools report is fixed before the film is handed over**: the plan's findings, the words measured on each
  shot, the voice heard back, the finished film looked over. And look at the frames yourself.

**After export: the post.** When the user is happy with the film, `vf.py publish DIR`. The first run prints what to
write into `DIR/publish.json` (5 titles, which one goes on the cover, a 简介 ending with a question, 3-8 hashtags): write
it from the film's own lines and run it again. `DIR/publish/` then holds the post to copy, 3 covers (3:4 and the film's
shape; look at `covers.jpg` and name other shots in `cover_shots` if none is strong), `subtitles.srt`, a version without
music for a platform's own, and a README; tell the user to tick the platform's AI-generated declaration when posting.

**English videos.** Chinese is the default. For an English one, `vf.py new … --language English`, and
[types/explainer/guides/english.md](types/explainer/guides/english.md).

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

- `voice.py`: the voice-over (Qwen3-TTS on the CPU; preset, described or cloned voice), cached per line.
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

Python 3.10+ and `ffmpeg`/`ffprobe` 6 or newer (`vf.py setup` checks the rest; recasting also needs Pillow and
numpy). `vf.py` runs nearly everything; the others, one line each, are in [references/scripts.md](references/scripts.md),
and each has `--help`. The scripts are exact about what can be counted and blind to pictures: when a script and your
eyes disagree, the frames win and the disagreement becomes a finding.
