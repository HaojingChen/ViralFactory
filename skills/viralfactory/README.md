# ViralFactory skill

Short videos from skills, made on your own computer by a coding agent. A skill is one kind
of video (its look, voice, pacing and structure, with example films). Pick one, give it a
topic, a script, a clip or pictures, and you get a finished film you can keep editing.

| Skill | What it makes | Needs |
| --- | --- | --- |
| Quick Science, One-Minute Brief, Rankings, History Stories, Study Notes, Tech Decoded | A voiced explainer from a topic or your script: a local voice, real pictures, code-drawn shots, subtitles | CPU only |
| Recast | Your clip with your own people or characters in it; background, motion, camera and sound stay | A video model (local GPU or a hosted API) |
| Yours | Made from a video you like, a description, or a video you finished | Same as the kind it is |

**Two outputs.** Every job ends in a video: an MP4, plus a project you keep editing in the web
editor. And the way a video was made can be the output too: a **skill** in a folder of its own
that you pack into one .zip and give to someone, who imports it and makes videos like it. A
skill holds no code, only text, data, pictures and films, so importing one is safe. See
[skills/README.md](skills/README.md) and, for making one, [skills/MAKING.md](skills/MAKING.md).

The recast skill is not built around one model. The method (how to cut, what each input is
for, how to check, when to ask) is the same everywhere; what a model accepts lives in a
**model card**, and the planner reads the card to decide how long a request is, how many
pictures fit, where a frame can be placed and how the prompt names each input. The procedure:
[types/recast/README.md](types/recast/README.md).

```bash
python3 scripts/vf.py skills                                   # what there is
python3 scripts/vf.py new my-video --skill quick-science --topic "章鱼为什么有三颗心"   # no folder: one in the studio's works/
python3 scripts/vf.py pictures my-video && python3 scripts/vf.py make my-video   # → my-video/final.mp4
python3 scripts/vf.py skill from-work my-video --id octopus-style --name 章鱼同款
python3 scripts/vf.py skill pack octopus-style -o octopus-style.zip              # give it away
python3 scripts/vf.py skill install octopus-style.zip                            # on the other side
python3 scripts/vf.py studio                                                    # the same on a web page (~/.viralfactory/studio)
```

The skill uses the open [Agent Skills](https://agentskills.io) layout (a `SKILL.md` with
`references/` and `scripts/`), so the same folder works in Claude Code, Codex and other
agents that read skills.

## Install

ViralFactory runs on one ordinary computer: Linux, macOS or Windows. Explainer videos need no
GPU (the voice runs on the CPU, the pictures are drawn by a browser). Recasting people needs a
video model: a GPU machine you can reach, or a paid API (see [Video models](#video-models-recast)).

**1. Programs from your system's package manager** (`vf setup` prints the right command if one
is missing):

| | Linux | macOS | Windows |
| --- | --- | --- | --- |
| Python 3.10+ | `sudo apt install python3 python3-venv` | `brew install python@3.12` | `winget install Python.Python.3.12` |
| ffmpeg 6+ | `sudo apt install ffmpeg` (or a static build) | `brew install ffmpeg` | `winget install Gyan.FFmpeg` |
| Node.js 18+ | nodejs.org or nvm | `brew install node` | `winget install OpenJS.NodeJS.LTS` |
| A browser | Chrome or `sudo apt install chromium` | Chrome | Edge (already there) or Chrome |
| An agent | Codex CLI or Claude Code | same | same (native, or inside WSL2) |

**2. The skill and the rest**:

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/HaojingChen/ViralFactory.git
cd ViralFactory && git sparse-checkout set skills/viralfactory
cd skills/viralfactory
python3 scripts/vf.py setup                              # check only: what is there, what is missing
python3 scripts/vf.py setup --install --tts --study --agent codex   # browser driver, fonts, voice and study env, skill for Codex
```

On Windows type `py` instead of `python3`. `--install` downloads the renderer's driver
(`npm install`, about 60 MB), two display fonts (SIL OFL, about 28 MB) and, with `--tts`, a
Python environment with CPU PyTorch and Qwen3-TTS in `~/.viralfactory/tts` (about 2 GB). The
voice models (about 4 GB each, from Hugging Face) download the first time a voice is used.
`--study` adds the environment that hears when each word is said (about 500 MB, in
`~/.viralfactory/study`), so that names and figures come on screen as the voice says them; films are
made without it too, on the page's own timing.
`--agent claude|codex|agents` puts the skill where that agent looks (a link on Linux and
macOS, a copy on Windows or with `--copy`).

**3. Make something**:

```bash
python3 scripts/vf.py studio      # the web page: http://localhost:8780 (the editor opens on 8770)
```

or ask the agent in plain words ("用冷知识科普做一条：章鱼为什么有三颗心"). Videos go in the studio
(`~/.viralfactory/studio`, or the folder you give `vf.py studio`), so whatever the agent makes shows
up in 我的作品; 「在编辑器打开」 there opens the editor. The skills' example films play from the project
page until you make your own.

**Codex, in one request** (installs the skill only; run `vf setup` afterwards):

```text
Install the viralfactory skill from:
https://github.com/HaojingChen/ViralFactory/tree/main/skills/viralfactory
```

| Agent | Where the skill goes | How to use it |
| --- | --- | --- |
| Claude Code | `~/.claude/skills/viralfactory` or `<repo>/.claude/skills/viralfactory` | Ask in plain words, or type `/viralfactory` |
| Codex | `~/.codex/skills/viralfactory`, `~/.agents/skills/viralfactory` or `<repo>/.agents/skills/viralfactory` | Ask in plain words, or type `$viralfactory` |
| Other agents | Any folder | Add to the project's `AGENTS.md` (or `GEMINI.md`, `.cursor/rules`): *"For video requests (explainers, recasting characters, making a skill from a video), read `<path>/viralfactory/SKILL.md` and follow it."* |

Restart the agent after installing so it picks the skill up. The editor's chat runs Codex with
the model from `~/.codex/config.toml`; if Codex answers that the model is not supported for your
account, start the studio with `VF_CODEX_MODEL=<a model you have>` set. `install.sh` (Linux and macOS)
still works for linking the skill alone.

**Tested on**: Linux (a clean install, an explainer made from scratch, the web page and the
editor). macOS and Windows are supported by the code (font, browser, file-lock and process
handling for each) but have not been run yet; please open an issue if something breaks.

## Requirements

- Explainers: what `vf setup` checks (Python, ffmpeg with drawtext, Node.js, a browser, the
  voice environment). Pictures come from Wikimedia Commons, or Pexels with a free key in
  `PEXELS_API_KEY_FILE`.
- Recasting, in addition: Pillow and numpy (`pip install pillow numpy`); a video model you can
  reach, from the table below or one you add a card for; an image model for character sheets
  and repainted frames (the agent's built-in image tool, an API, or a local model); for the
  `control` strategy, a video depth model run locally (for example Video Depth Anything).
- API keys in environment variables or files. Do not paste them into the chat.

## Video models (recast)

Explainers need none. For recasting, `python3 scripts/models.py list` prints every model, service and strategy with its
evidence and whether its key is set.

| Model | Reached through | How it is driven | Evidence |
| --- | --- | --- | --- |
| Wan 3.0 | any OpenAI-compatible video site · DashScope | depth map + character sheets + repainted frames; refinement pass | **tested** through an OpenAI-compatible relay · docs on DashScope |
| MiniMax H3 | local ComfyUI · MiniMax API | depth map + sheets + frames pinned at their time | **tested** locally · docs on the API |
| Seedance 2.5 / 2.0 | Volcengine Ark · BytePlus | video edit with reference pictures; first and last frame | docs |
| Runway Aleph 2 | Runway API | video edit with guidance pictures | docs |
| Runway Act-Two | Runway API | performance transfer for one character | docs |
| Runway Gen-4.5 | Runway API | first frame to video | docs |
| Wan Animate | local command | open-weights replacement for one performer | docs |

**What "tested" and "docs" mean here.** Two routes have carried real jobs: Wan 3.0 through
an OpenAI-compatible relay site, and MiniMax H3 run locally. The local H3 route has also run
whole films end to end through this skill's own request code; the relay jobs used an earlier
tool with the same request shape. Every other card and adapter was written from
the vendor's documentation and exercised against a local stand-in server, not against the
service. The skill treats them accordingly: a route below `tested` runs one short probe
window before it carries a job, and what the probe shows is written back into the card.

**Another model** needs a card, not a new method: copy `models/_template.json`, fill it
from the model's documentation, and probe it
([references/models.md](references/models.md#adding-a-model)). A service with a protocol
of its own needs a small adapter ([references/adapters.md](references/adapters.md#a-new-adapter)).

## Example requests

> Make a one-minute Quick Science video: why do octopuses have three hearts? A calm female voice.

> Here is a video I like (`ref.mp4`). Turn its form into a skill of mine and make one about
> the Pomodoro technique with it.

> Replace the two leads in `input/clip.mp4` with `cast/blue.png` and `cast/orange.png`.
> Cut 15 seconds, use Wan 3.0 at 720P, and put everything in `projects/rainy-day/`.

For a recast, leaving the model out is fine: the agent picks the best-evidenced route it can
reach and says which. Recast footage you own or have permission to use. ViralFactory does
not remove watermarks, logos or platform marks: a mark in the clip stays in the result, and
the agent tells you so before anything is generated.

## What you get

Each job is one folder with `final.mp4` and `project.json`, which opens in the web editor:
preview, change a shot, a picture or a line, change the voice, talk to the agent, export
again. An explainer also keeps its script (`explainer.json`), the voice per line and every
drawn shot, so a change remakes only what changed. A recast also keeps the plan, every prompt, every request
as it was sent, and every review pass, and `replay/index.html` shows the run stage by
stage: request, shots, character sheets, repainted frames, confirmation, generation
attempts, review and the final video. The replay contains the brief, prompts and file
names; check it before sharing.

## Contents

```text
SKILL.md                    entry point: the routes, the skills, setup
types/recast/README.md      the recast procedure: principles, stages, what to read when, deliverables
types/explainer/README.md   the explainer type, all an ordinary film needs: the order of work, script, layouts, pictures
types/explainer/guides/     one page per special case: scenes, looks, sound, drawn clips, English, lyrics, board…
references/scripts.md       every command, one line each
references/method.md        what is constant and what is data: roles, strategies, evidence
references/models.md        cards and channels, choosing, the probe, adding a model
references/workflow.md      the full procedure, stage by stage
references/strategies/      control, edit, animate, keyframes, refine
references/prompts.md       the prompt contract; sheet and repaint templates
references/formats/         video prompt formats per model family: wan, h3, seedance, runway
references/adapters.md      sending requests: steps, states, keys, local runners, a new adapter
references/review.md        review passes, severity, checklists
references/troubleshooting.md   symptom, cause, fix, and where each was seen
models/                     one card per model, plus _template.json
skills/                     the built-in skills (one kind of video each); README.md: the format;
                            MAKING.md: making a new skill from a reference video
types/explainer/            the explainer type's layouts, styles and fonts
editor/, gallery/           the web editor and the skills gallery
scripts/                    init_project, doctor, models, shots, audit, frames, plan, conform,
                            agreement, run, assemble, check_project, build_replay, trace;
                            vf (one command), skills, explainer, voice, search_media, project,
                            editor, gallery, card; setup (one computer, any OS); docs_check (the guides themselves); _compat
runners/                    qwen3_tts.py (the voice), render_html/ (draws pages into video)
scripts/adapters/           openai_videos, dashscope, minimax, ark, runway, comfyui, command
agents/openai.yaml          Codex display metadata
install.sh, pack.sh         install into agents; build a clean archive
```

## Licence and credits

MIT (see `LICENSE`). The ComfyUI workflow in `scripts/adapters/workflows/` is the MiniMax
H3 Ref2VA API workflow from
[codex-pv-character-replacement-skill](https://github.com/CXP-2024/codex-pv-character-replacement-skill)
(MIT, Copyright (c) 2026 CXP-2024), unchanged. The split between a model, the service that
reaches it and the request plan follows ideas from
[hypit](https://github.com/hypit-ai/hypit), [Viscraft](https://github.com/yunncheng/Viscraft)
and [Editable-Design](https://github.com/yejy53/Editable-Design).

The editor's look follows [OpenCut](https://github.com/OpenCut-app/opencut-classic) (MIT) and
uses [Hugeicons](https://hugeicons.com) (MIT) and Inter (SIL OFL); see `editor/THIRD_PARTY.md`.
`vf setup --install` downloads 得意黑 Smiley Sans and 霞鹜文楷 LXGW WenKai (both SIL OFL 1.1) and
[Qwen3-TTS](https://github.com/QwenLM/Qwen3-TTS) (Apache-2.0); they are not shipped here.
