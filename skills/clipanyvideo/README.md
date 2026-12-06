# ClipAnyVideo skill

Recast the characters in any video with a coding agent. You give the agent a clip and
pictures of the new characters. It measures the shots, makes character sheets and
repainted frames, generates each stretch with the video model you choose, checks the
result frame by frame and puts it back together under the original sound. It asks you to
confirm once, before any video is generated.

The skill is not built around one model. The method (how to cut, what each input is for,
how to check, when to ask) is the same everywhere; what a model accepts lives in a **model
card**, and the planner reads the card to decide how long a request is, how many pictures
fit, where a frame can be placed and how the prompt names each input.

The skill uses the open [Agent Skills](https://agentskills.io) layout (a `SKILL.md` with
`references/` and `scripts/`), so the same folder works in Claude Code, Codex and other
agents that read skills.

## Install

**Codex, in one request:**

```text
Install the clipanyvideo skill from:
https://github.com/HaojingChen/ClipAnyVideo/tree/main/skills/clipanyvideo
```

**By hand** (sparse clone, so the demo videos are not downloaded):

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/HaojingChen/ClipAnyVideo.git
cd ClipAnyVideo && git sparse-checkout set skills/clipanyvideo
skills/clipanyvideo/install.sh            # symlink into ~/.claude/skills and ~/.codex/skills (whichever exist)
python3 skills/clipanyvideo/scripts/doctor.py
```

`install.sh` also takes `claude codex agents`, `--project /path/to/repo` (repo-local
`.claude/skills` and `.agents/skills`) and `--copy`.

| Agent | Where the skill goes | How to use it |
| --- | --- | --- |
| Claude Code | `~/.claude/skills/clipanyvideo` or `<repo>/.claude/skills/clipanyvideo` | Ask in plain words, or type `/clipanyvideo` |
| Codex | `~/.codex/skills/clipanyvideo`, `~/.agents/skills/clipanyvideo` or `<repo>/.agents/skills/clipanyvideo` | Ask in plain words, or type `$clipanyvideo` |
| Other agents | Any folder | Add to the project's `AGENTS.md` (or `GEMINI.md`, `.cursor/rules`): *"For requests to replace or recast characters in a video, read `<path>/clipanyvideo/SKILL.md` and follow it."* |

Restart the agent after installing so it picks the skill up.

## Requirements

- `ffmpeg` and `ffprobe` 6 or newer on PATH; Python 3.9+ with Pillow and numpy
  (`pip install pillow numpy`). The scripts use nothing else: no vendor SDK.
- A video model you can reach, from the table below or one you add a card for.
- An image model for character sheets and repainted frames (the agent's built-in image
  tool, an API, or a local model).
- For the `control` strategy, a video depth model run locally (for example Video Depth
  Anything).
- API keys in environment variables. Do not paste them into the chat.

## Models

`python3 scripts/models.py list` prints every model, service and strategy with its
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

## Example request

> Replace the two leads in `input/clip.mp4` with `cast/blue.png` and `cast/orange.png`.
> Cut 15 seconds, remove the watermark, use Wan 3.0 at 720P, and put everything in
> `projects/rainy-day/`.

Leaving the model out is fine: the agent picks the best-evidenced route it can reach and
says which.

## What you get

Each job is one folder. Besides `final.mp4` it keeps the plan, every prompt, every request
as it was sent, and every review pass, and `replay/index.html` shows the run stage by
stage: request, shots, character sheets, repainted frames, confirmation, generation
attempts, review and the final video. The replay contains the brief, prompts and file
names; check it before sharing.

## Contents

```text
SKILL.md                    entry point: principles, stages, what to read when, deliverables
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
scripts/                    init_project, doctor, models, shots, audit, frames, plan, conform,
                            agreement, run, assemble, check_project, build_replay, trace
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
