<div align="center">

**English** · [简体中文](docs/readme/README_zh.md)

<img src="docs/assets/logo.svg" alt="ViralFactory logo" width="88">

# ViralFactory

### Short videos from skills, made on your own computer by your coding agent.

Pick a skill, give it a topic, a script or a clip, and get a finished video you can keep editing.<br>
Like a video you saw? Turn its form into a skill of your own and share it.

[![MIT license](https://img.shields.io/badge/license-MIT-ff3d8b?style=flat-square)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/HaojingChen/ViralFactory?style=flat-square&logo=github&color=ff7a45)](https://github.com/HaojingChen/ViralFactory/stargazers)
[![Agents](https://img.shields.io/badge/agents-Codex%20%7C%20Claude%20Code-6c5cff?style=flat-square)](#-quick-start)
[![Runs on](https://img.shields.io/badge/runs%20on-Linux%20%7C%20macOS%20%7C%20Windows-0ea5e9?style=flat-square)](#-quick-start)

[Skills](#-skills) · [How it works](#%EF%B8%8F-how-it-works) · [Quick start](#-quick-start) · [Make your own skill](#-make-your-own-skill) · [Roadmap](#%EF%B8%8F-roadmap) · [FAQ](#-faq)

</div>

---

## 🧩 Skills

A skill is one kind of video: its look, voice, pacing, structure and example films, in a folder of its own. ViralFactory comes with seven. Six are explainers that need nothing but a CPU; one recasts the people in a clip and needs a video model. The examples are in Chinese.

<table>
<tr>
<td align="center" valign="top" width="25%"><img src="docs/assets/skills/quick-science.gif" width="180"><br><b>Quick Science</b><br><sub>One curious question, answered in a minute</sub></td>
<td align="center" valign="top" width="25%"><img src="docs/assets/skills/ranking.gif" width="180"><br><b>Rankings</b><br><sub>Top-5 lists and tier boards, one item at a time</sub></td>
<td align="center" valign="top" width="25%"><img src="docs/assets/skills/study-notes.gif" width="180"><br><b>Study Notes</b><br><sub>A method, explained like a page of a notebook</sub></td>
<td align="center" valign="top" width="25%"><img src="docs/assets/skills/tech-decoded.gif" width="180"><br><b>Tech Decoded</b><br><sub>One technology, taken apart</sub></td>
</tr>
<tr>
<td align="center" valign="top"><img src="docs/assets/skills/history-story.gif" width="180"><br><b>History Stories</b><br><sub>A cinematic narration of a place or an era</sub></td>
<td align="center" valign="top"><img src="docs/assets/skills/one-minute.gif" width="180"><br><b>One-Minute Brief</b><br><sub>The background of one story, at a news pace</sub></td>
<td align="center" valign="top"><img src="docs/assets/skills/recast-en.gif" width="180"><br><b>Recast</b><br><sub>Your clip, with your own characters in it</sub></td>
<td align="center" valign="top"><a href="#-make-your-own-skill"><img src="docs/assets/skills/yours-en.svg" width="180"></a><br><b>Your own</b><br><sub>Made from any video you like</sub></td>
</tr>
</table>

## ⚙️ How it works

Every job has two possible outputs: a **video**, and a **skill** that makes more videos like it. A new skill joins your list next to the built-in ones.

```mermaid
flowchart LR
    A["Topic, script,<br>or clip + pictures"] --> S(["A skill"]) --> V["🎬 Video<br>MP4 + editable project"]
    R["A video you like,<br>or one you made"] --> M(["Make a skill"]) --> K["📦 New skill<br>one .zip to share"]
```

**Explainer skills.** The agent writes the script line by line. A local voice reads it (Qwen3-TTS, on the CPU). Pictures come from Wikimedia Commons or Pexels, with their credits. Each line becomes one shot drawn by code, in one of 15 layouts and 7 styles, with subtitles that follow the voice. A one-minute video takes a few minutes and costs nothing.

**Recast.** The agent cuts the clip into shots, draws character sheets and reference frames, generates each stretch with the video model you choose (local or hosted), reviews every shot and redoes what fails. Background, camera, cuts and sound stay as filmed. You confirm the plan and the cost once, before anything is generated. [More below](#-the-recast-skill).

**The editor.** Every video opens in a web editor: preview it, swap a shot, change a picture or a line, change the voice, or ask the agent in the chat beside it, then export again.

## 🚀 Quick start

Explainers run on one ordinary Linux, macOS or Windows computer. Install these with your system's package manager first: Python 3.10+, ffmpeg 6+, Node.js 18+, and Chrome (or Edge on Windows). Then:

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/HaojingChen/ViralFactory.git
cd ViralFactory && git sparse-checkout set skills/viralfactory && cd skills/viralfactory

python3 scripts/vf.py setup                                  # checks what is there and what is missing
python3 scripts/vf.py setup --install --tts --agent codex     # downloads the rest and installs the skill
python3 scripts/vf.py studio ~/my-videos                     # opens the gallery at http://localhost:8780
```

On Windows, type `py` instead of `python3`, or run everything inside WSL2. `setup` prints the install command for your system when something is missing. The voice environment takes about 2 GB, and each voice model about 4 GB on first use.

You can also just ask your agent: *"Make a one-minute Quick Science video: why do octopuses have three hearts?"*

<sub>Tested on Linux. macOS and Windows are supported in the code but have not been run yet; please open an issue if something breaks. Full install notes: [skills/viralfactory/README.md](skills/viralfactory/README.md#install).</sub>

## 📦 Make your own skill

Found a video whose style works? Give it to the agent. It measures the cuts, rhythm, colours and sound, maps them onto layouts, a style and a voice, shows you one plan to confirm, and then writes the skill and makes a trial video on a different topic. It copies the form only, never the original's words, pictures or people. You can also start from a description, or from a video you already made.

A skill is a folder of text, data, pictures and films, with no code, so it is safe to import. Pack it into one .zip and send it; the other person imports it and makes videos like yours.

```bash
python3 scripts/vf.py skill pack my-style -o my-style.zip    # give it away
python3 scripts/vf.py skill install my-style.zip              # on the other side
```

## 🎭 The recast skill

<p align="center"><img src="docs/assets/readme/duel.gif" width="400"><br><sub><b>Fated Duel</b> · 15 s · 3 shots · 2 characters</sub></p>

<p align="center"><img src="docs/assets/readme/nol.gif" width="600"><br><sub><b>No Ordinary Love</b> · 15 s · 4 shots · the hand-drawn backgrounds kept</sub></p>

<p align="center"><img src="docs/assets/readme/cxk.gif" width="600"><br><sub><b>Stage &amp; Interview</b> · 59 s · 9 shots · the costume tracked across shots</sub></p>

<p align="center"><img src="docs/assets/readme/mj.gif" width="600"><br><sub><b>Live Concert</b> · 50 s · 27 shots · only the performer recast</sub></p>

<p align="center"><a href="https://haojingchen.github.io/ViralFactory/">Full-length clips with sound and a drag-to-compare slider</a></p>

<details>
<summary><b>How a recast is made</b></summary>
<br>

One shot from *Fated Duel*, with the files the agent produced:

<table>
<tr>
<th>Source shot</th>
<th colspan="2">Character sheets</th>
<th colspan="3">Reference frames</th>
<th>Depth</th>
<th>Result</th>
</tr>
<tr>
<td><img src="docs/assets/pipeline/source.jpg" width="90"></td>
<td><img src="docs/assets/pipeline/blue-head.jpg" width="170"></td>
<td><img src="docs/assets/pipeline/blue-turnaround.jpg" width="170"></td>
<td><img src="docs/assets/pipeline/guide-1.jpg" width="80"></td>
<td><img src="docs/assets/pipeline/guide-2.jpg" width="80"></td>
<td><img src="docs/assets/pipeline/guide-3.jpg" width="80"></td>
<td><img src="docs/assets/pipeline/depth.jpg" width="90"></td>
<td><img src="docs/assets/pipeline/result.jpg" width="90"></td>
</tr>
</table>

Each input has exactly one job in the generation prompt:

| Input | Used for | Never used for |
| --- | --- | --- |
| Original clip | motion, blocking, camera, framing, background | the character's look |
| Depth video | who is in front of whom | silhouette, body shape |
| Head sheet and turnaround | face, hair, outfit, body, art style | — |
| Reference frames | composition and pose at their timestamps | overriding the sheets |

The method is the same on every model; what a model accepts lives in a model card. Wan 3.0 and a locally run MiniMax H3 have carried real jobs; Seedance, Runway and Wan Animate are written from their documentation. The full procedure: [types/recast](skills/viralfactory/types/recast/README.md).

</details>

## 🗺️ Roadmap

- [x] Recast: shots, sheets, reference frames, generation, self-review, redo
- [x] Wan 3.0 through DashScope and OpenAI-compatible relays; MiniMax H3 run locally
- [x] Six explainer skills: local voice, picture search, code-drawn shots, subtitles
- [x] Web gallery and editor with the agent in a chat beside the video
- [x] Skills as a second output: make one from a video, pack it, share it
- [x] One-computer setup for Linux, macOS and Windows
- [ ] Tested on macOS and Windows
- [ ] Music and sound-effect tracks
- [ ] Skills for English videos
- [ ] More video models and providers

## ❓ FAQ

<details>
<summary><b>Do I need a GPU?</b></summary>
<br>
Not for explainers: the voice runs on the CPU and the shots are drawn in a browser. Recasting needs a video model, either hosted (no GPU) or run on your own GPU.
</details>

<details>
<summary><b>What does a video cost?</b></summary>
<br>
Explainers cost nothing beyond your agent's usage. A recast depends on the video model and the number of shots; the agent prices the whole plan, with a reserve for redos, and asks before it spends anything.
</details>

<details>
<summary><b>Can it make English videos?</b></summary>
<br>
The built-in skills are written for Chinese videos. The voice model also speaks English, but English skills have not been made or tested yet.
</details>

<details>
<summary><b>Can it recast real people?</b></summary>
<br>
Use characters you own or have permission to use, and don't use it to impersonate real people or mislead viewers. See the disclaimer below.
</details>

## ⚖️ Disclaimer

The original clips in the recast demos are shown for research and demonstration only; all rights remain with their owners. If you own one and want it removed, open an issue and it will be taken down. Pictures in the explainer examples come from Wikimedia Commons under their stated licences, credited in each video.

## 📄 License

[MIT](LICENSE) © 2026 HaojingChen
