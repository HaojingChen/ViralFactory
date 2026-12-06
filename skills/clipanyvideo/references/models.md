# Models: cards, channels, the probe

Read this when you choose a model, when `models.py` or `plan.py` says something about a
card, when a model is new to the skill, or when a job measured something a card should
know.

Contents: [What ships](#what-ships) · [Reading a card](#reading-a-card) ·
[Choosing](#choosing) · [Overrides](#overrides-the-effective-profile) ·
[The probe](#the-probe) · [Writing back](#writing-back-what-you-measure) ·
[Adding a model](#adding-a-model) · [Card reference](#card-reference) ·
[Prices](#prices) · [Image and depth models](#image-and-depth-models)

## What ships

`python3 scripts/models.py list` is the truth: it prints every model, channel and strategy
with its evidence and whether its key is set. This table is a reading aid, as of December
2026.

| Card | What the model is | Strategies | Channels |
| --- | --- | --- | --- |
| `wan-3.0` | Reference-to-video: several videos, images, audio. | `control` tested, `refine` tested, `keyframes` docs, `edit` **avoid** | `openai-compatible` (any OpenAI-compatible video site; tested on one relay), `dashscope` (official, docs) |
| `minimax-h3` | Reference-to-video with a structured prompt. Run locally it can pin a frame at any position. | `control` tested, `edit` reported, `keyframes` docs | `comfyui-local` (local, tested), `minimax` (official, docs) |
| `seedance-2.5` | Reference-to-video with a large reference budget and a documented video-edit task. | `edit` docs, `keyframes` docs, `control` unknown | `ark`, `byteplus` (official, docs) |
| `seedance-2.0` | The earlier generation, smaller budget. | `edit` docs, `keyframes` docs, `control` unknown | `ark` (official, docs) |
| `runway-aleph-2` | Video-to-video editing with guidance images placed at times. | `edit` docs | `runway` (official, docs) |
| `runway-act-two` | Performance transfer: one performer drives one character. | `animate` docs | `runway` (official, docs) |
| `runway-gen-4.5` | Image-to-video from a first frame. | `keyframes` docs | `runway` (official, docs) |
| `wan-animate` | Open-weights character replacement for one performer. | `animate` docs | `local-cli` (local, docs) |

Only two routes have carried a real job: Wan 3.0 through an OpenAI-compatible relay site
with a depth map, and MiniMax H3 run locally with a depth map and pinned frames. Of the two,
only the local H3 route has run through this skill's own `run.py` and adapter (whole films,
December 2026); the relay jobs went through an earlier request tool. Everything else was written
from the vendor's documentation and checked against a local stand-in server, not against
the service. Treat those cards as a careful first reading of the docs: they will be mostly
right, and the first probe will show where they are not.

## Reading a card

```bash
python3 scripts/models.py show wan-3.0 --channel openai-compatible   # one card in plain words
python3 scripts/models.py resolve                          # the project's effective profile, as JSON
```

`show` prints, for the chosen channel: every input slot with its limits and how the prompt
names it, the rules between slots, how output length is counted, each strategy with the
slots it uses and its note, what was measured, the price, the policy and the channel's
notes. Read all of it before planning. The notes hold what cost somebody a failed run.

## Choosing

Set the choice in `clipanyvideo.json`:

```json
"video": {"model": "wan-3.0", "channel": "openai-compatible", "strategy": "control",
          "size": "720P", "language": "zh",
          "overrides": {"channel": {"endpoint": "https://<your site>/v1/videos",
                                    "price": {"currency": "CNY", "per_output_s": 0.3}}}}
```

`size` is one of the profile's sizes at or above the source (the channel's `default_size`
when left empty). `language` picks which of the card's label spellings the prompt uses.
How to choose between models and strategies is in [method.md](method.md#strategies-what-carries-the-timing);
record the choice and its reason with `trace.py decision`.

## Overrides: the effective profile

The scripts never read a card directly. They read the **effective profile**: the card,
patched by the channel's `overrides`, patched by the project's `video.overrides`. Patches
follow JSON merge-patch rules: objects merge, `null` deletes, anything else replaces.

Use the project's overrides for facts that belong to this account or this machine, not to
the model:

```json
"overrides": {
  "channel": {"wire_model": "ep-20261201-xxxx",
              "price": {"per_output_s": 0.9, "status": "docs", "note": "price page, 2026-12-10"}},
  "practical": {"max_s": 8, "note": "this GPU runs out of memory past 8 s at 1080p"}
}
```

Typical cases: the account's own model or endpoint id, a price read from the price page
today, a lower practical cap on smaller hardware, a different endpoint region. If the
override would be true for everyone, it belongs in the card instead.

Cards are looked for in `<project>/models/`, then `<project>/scripts/models/`, then the
skill's `models/`. A project can therefore carry a card the skill does not have, or its own
copy of one. Files whose name starts with `_` are skipped.

## The probe

A probe is one real request that answers the questions the card cannot. Run one whenever
the route you chose is below `tested`, and whenever you depend on a behaviour the card
marks `unknown`. `check_project.py prep` asks for it.

1. **Pick the window that asks the most.** It should have what the plan relies on: a cut,
   if windows hold several shots; the largest face and the smallest; whatever the strategy
   is weak at (fast hands, a turn away from camera, a person entering). One window, the
   model's shortest practical length.
2. **Prepare it fully**, as for the job: carrier, sheets, anchors, prompt, `plan.py check`.
3. **Get it agreed.** A probe on a paid service spends money and uploads material, so ask
   first: one short message with the service, what is sent, and the cost
   (`agreement.py draft --only <window>`), then `agreement.py write --cap N --only <window>`.
   A probe on a local model sends nothing out and costs nothing: write the agreement with
   `--cap 0 --only <window>` and run it before the confirmation pack, so the pack can show
   a generated sample.
4. **Run it** through `run.py` like any request, split it, and look at the frames.
5. **Answer in `review/probe.md`**, as review passes ending in a verdict
   ([review.md](review.md#review-passes)):

| Question | Card key it settles |
| --- | --- |
| Did the structure video drive motion, camera and blocking? | `structure_video_drives_motion` |
| Did every cut land where the source has it? Was a short shot swallowed? | `keeps_cuts` |
| Did anything from a reference picture come through as a picture: a mark, a border, a sheet's background, a grid? | `copies_marks`, `copies_grids` |
| Did an outline that only the original has come back as an object? | `silhouette_leak` |
| (`edit`, `animate`) Did the original person come back: in the first seconds, at the end, on small or half-hidden figures, after a dark frame? | `source_leak` |
| Did the model take each named input as the thing the prompt said it was? | the strategy's `status` |
| Is the largest face the person in the user's picture? The smallest? | — |
| What length, frame rate and size came back? What did it cost, and how long did it take? | `output`, `price`, `practical` |

`pass` means the plan can rest on this route as planned. Anything else changes the plan
first: another strategy, shorter windows, more anchors, a different model. If the user
decides to go ahead without a probe, record it:
`trace.py decision probe skipped "the user's reason" --stage S1_input`.

## Writing back what you measure

When a probe or a job shows how a model behaves, the card should say so, with the
evidence. Copy the card into `<project>/models/`, change the `behaviour` entry or the
strategy's `status`, and write in its `note` what was run and what was seen:

```json
"keeps_cuts": {"value": "with help", "status": "tested",
  "note": "One 9 s window of three shots, an anchor per shot: both cuts within 2 frames (review/probe.md, 2026-12-10)."}
```

Set `tested` only for what you ran and looked at, on the channel you ran it on. Mention
the changed card in the final report, so the skill's own copy can be updated.

## Adding a model

1. Copy `models/_template.json` to `<project>/models/<id>.json` (or into the skill's
   `models/` when you maintain the skill).
2. Fill it **from the vendor's own reference**, not from memory and not from a card that
   looks similar. Put the pages you read into `sources`. Write each slot with its real
   limits and the exact way the vendor's prompt guide refers to an input.
3. Say what each strategy uses. A strategy exists for a model only if the model has an
   input for the role that carries the timing: a video the docs call a reference, control
   or structure video (`control`), an input video the model edits (`edit`), a driving
   video for a character (`animate`), first and last frame inputs (`keyframes`).
4. Mark evidence honestly: `docs` for what the documentation states, `unknown` for what it
   does not, `reported` with a link for another project's result. Nothing is `tested`
   until you ran it.
5. Add a channel for the service you will use. If its API is one of the shipped protocols
   ([adapters.md](adapters.md#adapters)), name that adapter. Otherwise write one from
   `scripts/adapters/_template.py`.
6. `python3 scripts/models.py check <file>`, then `models.py show <id>` and read it as a
   stranger would.
7. If the model's prompt format is new, write `references/formats/<name>.md` by the
   contract in [prompts.md](prompts.md#the-prompt-contract) and name it in the strategy's
   `format`.
8. Probe it.

## Card reference

| Field | Meaning |
| --- | --- |
| `id`, `name`, `maker`, `summary`, `checked`, `sources` | Identity, the date the facts were last read, and where from. |
| `slots.<name>` | One kind of input. `takes`: `image`, `video` or `audio`. Limits: `max` (how many), `each_s` ([min, max] seconds each), `total_s`, `min_fps`, `max_fps`. `at` for a picture with a position: `first`, `last`, `frame` (any output frame), `seconds`, `fraction`. `label`: how the prompt names the n-th one, per language, e.g. `{"zh": "图{n}", "en": "image {n}"}`; empty when the prompt cannot name inputs. |
| `rules` | Between slots: `{"total": [slots], "max": N}`, `{"exclusive": [[slots], [slots]]}` (the two groups cannot be mixed), `{"needs": slot, "with": slot}`. |
| `output.length` | `unit` `seconds` (`min`, `max`, `step`, `auto` when a value means "follow the input"), `frames` (`multiple`, `offset`, `min`, `max`: 17k+5 is multiple 17, offset 5), or `input` (the output follows the input video; `min_s`, `max_s`). |
| `output.fps`, `sizes`, `aspects`, `size_multiple`, `audio` | What comes back. `fps` null means not stated. |
| `prompt` | `max_chars` (0: the model takes no text), `languages`, `numbering`: `per_slot` (pictures and videos count separately), `global`, or `none`. |
| `strategies.<id>` | `status`, `mode` and optional `task` (passed to the adapter), `inputs` (role → slot, or a list of slots tried in order), optional `length` and `aspect` that replace the model's for this strategy, `format` (which prompt format document applies), `note`. |
| `behaviour.<key>` | `value`, `status`, `note`. Keys the scripts read: `keeps_cuts` (false means one shot per window). Keys you read: `structure_video_drives_motion`, `copies_grids`, `copies_marks`, `silhouette_leak`, `source_leak`, and any other a run adds. |
| `practical` | `max_s` and why: the longest window that works in practice, when shorter than the documented one. |
| `policy` | What the service says about real people and other limits that can refuse a request. |
| `channels.<id>` | `name`, `kind` (`official`, `relay`, `aggregator`, `local`), `adapter`, `endpoint` (or `endpoint_env`), `wire_model`, `key_env`, `media` (how each kind of file travels: `inline`, `url`, `upload`, `path`), `status`, `checked`, `overrides`, `params` (sent with every request), `default_size`, `refuses` (parameters this channel rejects), `price`, `limits` (`body_mib`, `poll_s`, `submit_timeout_s`, `concurrency`, …), `notes`, and for local runners `comfy` or `command` ([adapters.md](adapters.md#local-runners)). |

## Prices

A channel's `price` drives the estimate in the plan, the agreement and every request:
`currency`, `per_output_s`, `per_input_video_s`, `round_up_each_input`, a `size` it applies
to, `status` and a `note`. A price with `status: unknown` gives no estimate: read the
service's price page, put today's numbers into the project's overrides, and say in the
pack where they came from.

After a request settles, compare the real charge with the estimate
(`run.py settle REQUEST --actual COST`). If they differ by more than a fifth, find out why
before sending more: a relay may count the input videos, round every clip up, or hold a
deposit per request. The card's price note says what was seen on that channel.

A local model costs GPU time. Its price is 0 with `minutes_per_request`, and the pack
quotes time instead of money.

## Image and depth models

The skill does not choose these for you, and it does not need to know them.

- **Image model** (sheets and anchors): anything that takes several reference pictures and
  repaints while keeping a composition: the host agent's image tool, an image API, a local
  model. Write what yours can take into `clipanyvideo.json` (`image_model.name`,
  `max_reference_images`); the sheet and anchor steps adapt to it
  ([workflow §3](workflow.md#3-character-sheets)). A paid image API is quoted to the user
  before the first call.
- **Depth model** (`control` only): any monocular *video* depth model with temporal
  consistency, run locally. Per-frame image depth flickers and makes the motion unstable.
  The output is grey, near is bright, with the shot's own frame rate, frame count and size.
- **Segmentation** (optional): a video segmentation model, for the scene video and for
  painting original-only parts out of a depth map.
