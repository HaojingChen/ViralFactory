<div align="center">

<a href="https://haojingchen.github.io/ViralFactory/"><img src="docs/assets/banner.jpg" alt="ViralFactory: pick a skill, get a video" width="100%"></a>

Viral-video skills for your coding agent: a topic in, a finished MP4 out, made on your own computer.<br>
Saw a video you like? Turn its form into a skill and share it.

<p>
  <a href="https://haojingchen.github.io/ViralFactory/"><b>Watch the films</b></a>
  &nbsp;&bull;&nbsp;
  <a href="#quick-start"><b>Quick start</b></a>
  &nbsp;&bull;&nbsp;
  <a href="#skills"><b>Skills</b></a>
  &nbsp;&bull;&nbsp;
  <a href="#make-your-own-skill"><b>Make a skill</b></a>
  &nbsp;&bull;&nbsp;
  <a href="https://haojingchen.github.io/ViralFactory/#trending"><b>This week’s hits</b></a>
  &nbsp;&bull;&nbsp;
  <a href="docs/readme/README_zh.md"><b>简体中文</b></a>
</p>

<p>
  <a href="https://github.com/HaojingChen/ViralFactory/stargazers"><img alt="Stars" src="https://img.shields.io/github/stars/HaojingChen/ViralFactory?style=flat-square&color=FFD700&logo=github&logoColor=white&label=Stars"></a>
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/License-MIT-ff7a45?style=flat-square"></a>
  <a href="#quick-start"><img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white"></a>
  <a href="#quick-start"><img alt="Node.js 18+" src="https://img.shields.io/badge/Node.js-18%2B-5FA04E?style=flat-square&logo=nodedotjs&logoColor=white"></a>
  <a href="#quick-start"><img alt="ffmpeg" src="https://img.shields.io/badge/ffmpeg-6%2B-007808?style=flat-square&logo=ffmpeg&logoColor=white"></a>
  <a href="#quick-start"><img alt="Runs in Codex or Claude Code" src="https://img.shields.io/badge/runs%20in-Codex%20%7C%20Claude%20Code-6c5cff?style=flat-square"></a>
</p>

<p>
  <a href="https://haojingchen.github.io/ViralFactory/"><img alt="Watch the films" src="https://img.shields.io/badge/Watch%20the%20films-ff3d8b?style=for-the-badge&logo=youtube&logoColor=white"></a>
  <a href="#make-your-own-skill"><img alt="Make a skill from a video" src="https://img.shields.io/badge/Make%20a%20skill%20from%20a%20video-6c5cff?style=for-the-badge&logo=githubcopilot&logoColor=white"></a>
</p>

⭐ <em>Help more people find ViralFactory. Star this repo!</em>

</div>

<a href="https://haojingchen.github.io/ViralFactory/"><img src="docs/assets/readme/reel.webp" alt="A cut from the example films: charts, maps, rankings and history stories in portrait and landscape" width="100%"></a>
<p align="center"><sub>A cut from the example films, all made by the built-in skills and narrated in Chinese. <a href="https://haojingchen.github.io/ViralFactory/">Watch them with sound on the project page.</a></sub></p>

## ViralFactory

ViralFactory gives your coding agent (Codex, Claude Code) a set of **video skills**. Pick one, hand it a topic, a script, your own voice or a folder of photos and clips, and the agent writes, finds pictures, narrates and draws every shot on your own computer. You get an MP4 in portrait or landscape, and a project you can keep editing.

<table>
<tr>
<td width="33%" valign="top"><h3>🖥️ Your computer, $0</h3>Explainers are drawn in a headless browser and narrated by a local voice model. No GPU, no account, no fee per video.</td>
<td width="33%" valign="top"><h3>📦 Skills are data</h3>A skill is a folder of JSON, Markdown and example films. Import someone else's and no code of theirs runs on your machine.</td>
<td width="33%" valign="top"><h3>📏 Measured, not eyeballed</h3>A skill made from a video is tested against it: twenty-odd measurements of the original and a new film side by side, until they read as one series.</td>
</tr>
</table>

## Updates

- **2026-12-21**: New examples made under the new opening and pace rules: **Tech Decoded** 「撕掉三成，二维码照样能扫」 and **Quick Science** 「3000年前的蜂蜜，现在还能吃吗？」, each replacing the older film on the same topic.
- **2026-12-21**: **What If** can now make a portrait cut with a voice for phones; new example: the vertical, voiced 《假如人类每天缩小1%》 (91 s).
- **2026-12-21**: New example for **Deep Dive**: 《为什么芯片这么贵》 in black-gold. Voices now act each beat of the story (`tone`); saying lines a few at a time (`flow`) is off by default, as tests showed it only slowed the voice.
- **2026-12-21**: Hits are won in the first three seconds. Every film's first frame is now a finished picture (the cover a feed shows), and the skills check the **opening and the pace** before the plan: a hook of at most 16 characters, the first surprise within 8 seconds, a new picture every 2–3 seconds. The plan shows the first three seconds as they play, and a **fresh viewer** (a second agent that has seen only the storyboard) scores it before you do. New **topic and angle** step: ask for ideas and get titles to pick from.
- **2026-12-21**: `vf publish` makes the **post**: 3 cover candidates (3:4 and the video's ratio), 5 titles, a description and hashtags, an SRT subtitle file, and a version without music so you can add a trending track on the platform.
- **2026-12-21**: Two premium looks, **黑金** (black gold) and **科技蓝** (tech blue), with new layouts (a 3D chart, a comparison table, a ribbon heading, a data map, a quote card with a portrait), and a new skill, **深度解读**, for finance and tech deep dives. Subtitles now use the right simplified-Chinese glyphs and real bold on every film.
- **2026-12-21**: Before any video is made, the agent now shows a **creation plan**: a still of every shot with its line and what happens. You can change lines, delete or merge shots, or ask for another picture right on the card, and nothing is made until you say yes (or tick "you decide, just make it"). After the yes the editor fills in shot by shot as it renders. Each skill now carries its own checks, and every film gets an automatic check for text that overflows or leaves the frame.
- **2026-12-21**: Every skill that writes its own script now outlines a **story** first (a question, an opponent or a clock, an escalation, a low point, a planted twist, an ending) and checks it before writing a line; making a skill learns *why* the reference is a hit. New What If example: *If people shrank 1% every day* (假如人类每天缩小1%).
- **2026-12-13**: New skills: **Lyric MV** (word-by-word lyrics on the beat), **Shoot Along** (a shooting card for your phone, cut to the beat), **What If** (day-by-day flat cartoon stories). Landscape films, your own photos and clips as input, and a skill page for every skill.
- **2026-12-12**: First release as ViralFactory: the explainer engine, skills, the gallery and the editor.

## Skills

A skill is one kind of video: its look, voice, pace and structure, with example films, in a folder of its own. All but Recast need nothing but an ordinary computer. Click a skill's name or picture to open its page and example films.

<table>
<tr>
<td valign="top"><a href="skills/viralfactory/skills/recast/DESCRIPTION.md"><img src="docs/assets/readme/skills/recast.webp" alt="Recast: the original clip, the two characters, and the recast result side by side" width="100%"></a>
<h3><a href="skills/viralfactory/skills/recast/DESCRIPTION.md">🎭 Recast</a></h3>
Keep a clip's shots, timing, camera and sound, and put your own characters in it. Give it a clip and a picture of each character; the agent plans every shot, generates it with a video model (on your own GPU or hosted), checks it against the original and redoes what a viewer would notice. It shows you the plan and the price before anything is spent. <a href="skills/viralfactory/types/recast/README.md">How a recast is made</a>. Full clips with sound, original and recast side by side: <a href="https://haojingchen.github.io/ViralFactory/media/films/recast-duel.mp4">the one above</a>, or click one below.<br><sub>Any shape · needs a video model · use footage you own or may use</sub></td>
</tr>
</table>

<table>
<tr>
<td width="33%" align="center" valign="top"><a href="https://haojingchen.github.io/ViralFactory/media/films/recast-nol.mp4"><img src="docs/assets/readme/skills/recast-nol.webp" alt="Animated short: original above, recast below" width="100%"></a><br><b>Animated short</b><br><sub>22 s · 5 shots · 2 characters</sub></td>
<td width="33%" align="center" valign="top"><a href="https://haojingchen.github.io/ViralFactory/media/films/recast-cxk.mp4"><img src="docs/assets/readme/skills/recast-cxk.webp" alt="Stage and interview: original above, recast below" width="100%"></a><br><b>Stage and interview</b><br><sub>59 s · 9 shots · 1 character</sub></td>
<td width="33%" align="center" valign="top"><a href="https://haojingchen.github.io/ViralFactory/media/films/recast-mj.mp4"><img src="docs/assets/readme/skills/recast-mj.webp" alt="Live concert: original above, recast below" width="100%"></a><br><b>Live concert</b><br><sub>50 s · 27 shots · 1 character</sub></td>
</tr>
</table>

<table>
<tr>
<td width="50%" valign="top"><a href="skills/viralfactory/skills/quick-science/DESCRIPTION.md"><img src="docs/assets/readme/skills/quick-science.webp" alt="Quick Science examples" width="100%"></a><br><b><a href="skills/viralfactory/skills/quick-science/DESCRIPTION.md">Quick Science</a></b><br>One curious question, answered in under a minute.<br><sub>Portrait or landscape</sub></td>
<td width="50%" valign="top"><a href="skills/viralfactory/skills/ranking/DESCRIPTION.md"><img src="docs/assets/readme/skills/ranking.webp" alt="Rankings examples" width="100%"></a><br><b><a href="skills/viralfactory/skills/ranking/DESCRIPTION.md">Rankings</a></b><br>Top lists and tier boards, revealed one entry at a time.<br><sub>Portrait or landscape</sub></td>
</tr>
<tr>
<td width="50%" valign="top"><a href="skills/viralfactory/skills/one-minute/DESCRIPTION.md"><img src="docs/assets/readme/skills/one-minute.webp" alt="One-Minute Brief examples" width="100%"></a><br><b><a href="skills/viralfactory/skills/one-minute/DESCRIPTION.md">One-Minute Brief</a></b><br>The background of one story, at a news pace.<br><sub>Portrait or landscape</sub></td>
<td width="50%" valign="top"><a href="skills/viralfactory/skills/tech-decoded/DESCRIPTION.md"><img src="docs/assets/readme/skills/tech-decoded.webp" alt="Tech Decoded examples" width="100%"></a><br><b><a href="skills/viralfactory/skills/tech-decoded/DESCRIPTION.md">Tech Decoded</a></b><br>One technology, taken apart and explained.<br><sub>Portrait or landscape</sub></td>
</tr>
<tr>
<td width="50%" valign="top"><a href="skills/viralfactory/skills/history-story/DESCRIPTION.md"><img src="docs/assets/readme/skills/history-story.webp" alt="History Stories examples" width="100%"></a><br><b><a href="skills/viralfactory/skills/history-story/DESCRIPTION.md">History Stories</a></b><br>A cinematic narration of a place, a voyage or an era.<br><sub>Portrait or landscape</sub></td>
<td width="50%" valign="top"><a href="skills/viralfactory/skills/fallacy-debunk/DESCRIPTION.md"><img src="docs/assets/readme/skills/fallacy-debunk.webp" alt="Fallacy Debunk examples" width="100%"></a><br><b><a href="skills/viralfactory/skills/fallacy-debunk/DESCRIPTION.md">Fallacy Debunk</a></b><br>A belief that feels right, taken apart with numbers.<br><sub>Landscape</sub></td>
</tr>
<tr>
<td width="50%" valign="top"><a href="skills/viralfactory/skills/history-film/DESCRIPTION.md"><img src="docs/assets/readme/skills/history-film.webp" alt="History Film examples" width="100%"></a><br><b><a href="skills/viralfactory/skills/history-film/DESCRIPTION.md">History Film</a></b><br>Little-known facts about a historical figure, over classical paintings in a carved-wood film frame.<br><sub>Portrait</sub></td>
<td width="50%" valign="top"><a href="skills/viralfactory/skills/study-notes/DESCRIPTION.md"><img src="docs/assets/readme/skills/study-notes.webp" alt="Study Notes examples" width="100%"></a><br><b><a href="skills/viralfactory/skills/study-notes/DESCRIPTION.md">Study Notes</a></b><br>A method, explained like a page from a notebook.<br><sub>Portrait or 3:4</sub></td>
</tr>
<tr>
<td width="50%" valign="top"><a href="skills/viralfactory/skills/what-if/DESCRIPTION.md"><img src="docs/assets/readme/skills/what-if.webp" alt="What If examples" width="100%"></a><br><b><a href="skills/viralfactory/skills/what-if/DESCRIPTION.md">What If</a></b><br>One impossible change turned into an adventure: a rival, a countdown, a climb from your room to outer space, and a twist. Flat cartoon scenes; landscape with captions over music, or a portrait cut with a voice.<br><sub>Landscape or portrait</sub></td>
<td width="50%" valign="top"><a href="skills/viralfactory/skills/lyric-mv/DESCRIPTION.md"><img src="docs/assets/readme/skills/lyric-mv.webp" alt="Lyric MV examples" width="100%"></a><br><b><a href="skills/viralfactory/skills/lyric-mv/DESCRIPTION.md">Lyric MV</a></b><br>Your song and its lyrics, set as moving type that comes in word by word as it is sung. The song is the whole sound.<br><sub>Landscape or portrait</sub></td>
</tr>
<tr>
<td width="50%" valign="top"><a href="skills/viralfactory/skills/shoot-along/DESCRIPTION.md"><img src="docs/assets/readme/skills/shoot-along.webp" alt="Shoot Along examples" width="100%"></a><br><b><a href="skills/viralfactory/skills/shoot-along/DESCRIPTION.md">Shoot Along</a></b><br>Film a few clips from the shooting card; they are cut into a beat-synced vlog: the best moment of each, on the beat, with titles and music on top.<br><sub>Portrait</sub></td>
<td width="50%" valign="top"><a href="skills/viralfactory/skills/deep-dive/DESCRIPTION.md"><img src="docs/assets/readme/skills/deep-dive.webp" alt="Deep Dive examples" width="100%"></a><br><b><a href="skills/viralfactory/skills/deep-dive/DESCRIPTION.md">Deep Dive</a></b><br>One big business or tech story, explained in depth: big gold numbers, tilted charts, comparison tables and maps. Twelve looks, from black-gold and ink wash to chalkboard and pixel.<br><sub>Landscape or portrait</sub></td>
</tr>
<tr>
<td width="50%" valign="top"><a href="skills/viralfactory/skills/case-board/DESCRIPTION.md"><img src="docs/assets/readme/skills/case-board.webp" alt="Case Board example" width="100%"></a><br><b><a href="skills/viralfactory/skills/case-board/DESCRIPTION.md">Case Board</a></b><br>Photos, receipts, notes and small charts pinned to one board and joined with red string, while the camera follows the clues. For untangling an event, a bill or a mechanism.<br><sub>Landscape or portrait</sub></td>
<td width="50%" valign="top"><h3>＋ Your own</h3>Any skill you make sits in the list beside these. See <a href="#make-your-own-skill">Make your own skill</a>.<h3>🧩 Shared components</h3>Every explainer skill can also use the <a href="skills/viralfactory/types/explainer/components/CATALOG.md">motion-graphics components</a>: races, gauges, relation maps, flight maps, chats, documents, countdowns and more, each designed for landscape and for portrait.</td>
</tr>
</table>

## Start from what you have

| You give it | What happens |
| --- | --- |
| **A topic** | "Why does an octopus have three hearts?" The agent looks it up and writes the script. |
| **A script** | Your own words. Each line becomes a shot, as written. |
| **Your voice** | A recording of you reading the narration. It is transcribed into shots and stays as the soundtrack. |
| **Photos and clips** | A folder of your own pictures and videos. They go into the shots first; the agent searches only for what is missing, and adds no credit line for your own. |

<table>
<tr>
<td width="50%" valign="top"><img src="docs/media/apollo-in.jpg" alt="The photos and clips that went in" width="100%"><br><sub>In: a folder of ten NASA photos and two NASA clips from Apollo 11.</sub></td>
<td width="50%" valign="top"><img src="docs/assets/readme/apollo11.webp" alt="The History Stories film that came out" width="100%"><br><sub>Out: a landscape History Stories film built around them.</sub></td>
</tr>
</table>

## What you get

**A video, in the shape you need.** An MP4 ready to post, plus the project behind it. Need the other shape? One command makes the same film again with the same script and voice:

```bash
python3 scripts/vf.py reframe octopus octopus-wide --ratio 16:9
```

**A skill other people can use.** The recipe for a kind of video, in a folder of text, data, pictures and films, with no code. Pack it into one .zip and send it; whoever imports it makes the same kind of video about their own topic.

```bash
python3 scripts/vf.py skill pack my-style -o my-style.zip    # give it away
python3 scripts/vf.py skill install my-style.zip              # on the other side
```

**An editor in your browser.** Every video opens with the script on the left, the video in the middle, the agent on the right and the shots along the bottom. Before anything is made, the agent puts a **creation plan** in the chat (below): a still of every shot with its line and what happens. Change a line, delete or merge shots, or ask for another picture right there, then click 开始制作; the shots fill in as they render. Edit a line and its shot follows; swap a picture, trim, reorder; or ask the agent, "use another picture in shot 3". Only what changed is made again. To open it: on the web page (`vf.py studio`, http://localhost:8780) go to 我的作品 and click 在编辑器打开; it opens at http://localhost:8770. Videos your agent makes land in 我的作品 too.

<img src="docs/assets/editor.jpg" alt="The editor with a creation plan in the agent chat: a still, line and note for every shot, with 要改 and 开始制作" width="100%">

## Quick start

**Let your agent do it.** In Codex or Claude Code, say:

```text
Install ViralFactory from https://github.com/HaojingChen/ViralFactory following its Quick start,
then make a Quick Science video: why does an octopus have three hearts?
```

**Or by hand.** Explainers run on one ordinary Linux, macOS or Windows computer. Install Python 3.10+, ffmpeg 6+, Node.js 18+ and Chrome (or Edge on Windows), then:

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/HaojingChen/ViralFactory.git
cd ViralFactory && git sparse-checkout set skills/viralfactory && cd skills/viralfactory

python3 scripts/vf.py setup                                  # checks what is there and what is missing
python3 scripts/vf.py setup --install --tts --agent codex     # the rest, and the skill for Codex (or --agent claude)
python3 scripts/vf.py studio                                # the web page at http://localhost:8780
```

On Windows, type `py` instead of `python3`, or use WSL2. If something is missing, `setup` prints the install command for your system. The voice environment is about 2 GB, and each voice model downloads about 4 GB the first time it is used.

Then ask your agent:

- *"Make a Quick Science video: why does an octopus have three hearts?"*
- *"Make a landscape History Stories video from the photos and clips in ~/apollo."*
- *"Turn this video into a skill: ~/Downloads/liked.mp4"*

What it makes shows up on the web page under 我的作品, where 在编辑器打开 opens the editor.

<sub>Tested on Linux so far. macOS and Windows are supported in the code but have not been run yet; please open an issue if something breaks. Full install notes: [skills/viralfactory/README.md](skills/viralfactory/README.md#install).</sub>

## Make your own skill

Give the agent a video you like, a description, or a video you already made. It studies the video, writes a skill, tries it on a new topic and compares the result with the original until they read as one series.

<img src="docs/assets/readme/make-skill-en.png" alt="A video you like, then Study, Match, Write the skill, Try, Compare with the original; if it differs, back to Write; if it reads as the same series, Your skill: a folder you can share." width="100%">

A skill learns the form, not the content: no words, pictures, music, brands or people are copied from the original.

## FAQ

<details>
<summary><b>Do I need a GPU?</b></summary>
<br>
Not for explainers: the voice runs on the CPU and the shots are drawn in a browser. Recast needs a video model, either hosted (no GPU) or on your own GPU.
</details>

<details>
<summary><b>What does a video cost?</b></summary>
<br>
Explainers cost nothing beyond your agent's usage: the voice, music, sound effects and picture search are free. A recast depends on the video model and the number of shots; the agent prices the whole plan, with a reserve for redos, and asks before it spends anything.
</details>

<details>
<summary><b>Portrait or landscape?</b></summary>
<br>
Each skill lists the shapes it is designed for: 9:16 for phones, 16:9 for everything else, 3:4 for some. Pick one when you start, or make an existing film again in another shape with <code>vf reframe</code>.
</details>

<details>
<summary><b>Can it make English videos?</b></summary>
<br>
Yes. Start a video with `--language English` (or set `"language": "English"` in `explainer.json`) and write the script in English: the voice, subtitles and timing switch to English. Chinese stays the default.
</details>

<details>
<summary><b>Which voice does it use? Can I change it?</b></summary>
<br>
Chinese videos use <b>曼波</b>, the meme voice popular on Chinese social media. It is fetched the first time you make a video; <a href="cite.md">cite.md</a> says where from. For another voice, run these in <code>skills/viralfactory</code>: <code>python3 scripts/voice.py speakers</code> lists them, <code>voice.py default NAME</code> sets one for all new videos, <code>voice.py default none</code> gives each skill its own, and <code>voice.py add</code> keeps a recording of your own.
</details>

<details>
<summary><b>Where do the pictures come from?</b></summary>
<br>
Your own first. Then Wikimedia Commons, which also holds NASA's public-domain archive (no key needed), or Pexels with a free key. Every picture keeps its source and licence, and every film gets a `cite.md` beside it that lists them shot by shot; the picture itself stays clean, and the text to post with it carries the credits that are needed.
</details>

## Credits and licence

The example films use pictures and clips from Wikimedia Commons and NASA under their stated licences, music by Kevin MacLeod (incompetech.com, CC BY) and CC0 sound effects; the Lyric MV films use the songs [每顆星球都在加速離去](https://archive.org/details/every_planet_Is_leaving) by zonble (CC BY 3.0) and [Afterglow](https://www.joshwoodward.com/song/Afterglow) by Josh Woodward (CC BY 4.0), with their own lyrics; the Shoot Along films stand in for a user's own footage with phone clips from Wikimedia Commons (Wiki Loves Africa, mostly CC BY-SA 4.0, so those two films are CC BY-SA 4.0 too); the What If scenes use icons from [Fluent Emoji](https://github.com/microsoft/fluentui-emoji) (Microsoft, MIT); every source is listed on the [project page](https://haojingchen.github.io/ViralFactory/) and, film by film, in [cite.md](cite.md). Headings on the project page use a subset of [Smiley Sans](https://github.com/atelier-anchor/smiley-sans) (SIL OFL 1.1); the fonts in the films are listed with their licences in [types/explainer/fonts](skills/viralfactory/types/explainer/fonts).

Recast only footage you own or have permission to use. ViralFactory does not remove watermarks, logos or platform marks: a mark in a clip stays in the result.

[MIT](LICENSE) © 2026 HaojingChen

## ⭐ Star History

<a href="https://www.star-history.com/#HaojingChen/ViralFactory&Date">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=HaojingChen/ViralFactory&type=Date&theme=dark">
    <img alt="Star history" src="https://api.star-history.com/svg?repos=HaojingChen/ViralFactory&type=Date" width="600">
  </picture>
</a>
