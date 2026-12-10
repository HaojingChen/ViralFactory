# Sending requests: `run.py`, channels and adapters

Read this before the first request of a job, when a request fails, when a channel needs a
hosted file, when you set up a local model, or when a service is new to the skill.

Contents: [One way in](#one-way-in) · [The steps](#the-steps) · [States](#states) ·
[When no answer comes back](#when-no-answer-comes-back) · [Hosted files](#hosted-files-locators) ·
[Adapters](#adapters) · [Keys and variables](#keys-and-variables) ·
[Local runners](#local-runners) · [A new adapter](#a-new-adapter) · [What was run for real](#what-was-run-for-real)

## One way in

Every video request goes through `scripts/run.py`. Do not write a request script of your
own, and do not call a service's API by hand, even for one retry. `run.py` is what keeps
the promises the user was given: nothing outside the agreement is sent, nothing is paid
twice, every attempt can be reproduced, and no key touches a file.

If a service cannot be reached through a shipped adapter, write an adapter
([below](#a-new-adapter)), not a way around `run.py`.

## The steps

```bash
python3 scripts/run.py prepare w03 a1            # write gen/w03/a1/request.json from the checked plan
python3 scripts/run.py dry-run w03/a1            # what would be sent: no network call, no key needed
python3 scripts/run.py submit w03/a1             # check the agreement, send, wait, save output.mp4
python3 scripts/run.py submit w04/a1 w05/a1 w06/a1   # several, as many at a time as the channel allows
python3 scripts/run.py status                    # every attempt, and the money spent against the cap
```

`prepare` reads `plan.json` (run `plan.py check` first; it refuses a window with open
problems) and writes the whole request: the model and channel, every input with its role,
slot, label and SHA-256, the copy that is really sent (a carrier converted to the request's
frame rate and length), the prompt file and its hash, the length asked for, and the cost
estimate. Options:

- `--seed N`: a seed, on channels that take one.
- `--again "what changed"`: `prepare` refuses a request identical to an earlier one,
  because that is usually an accident. Say why you want it again (a new seed is a reason).
- `--refine gen/w03/a1/output.mp4 [--with-motion] [--prompt FILE]`: a refinement pass
  ([strategies/refine.md](strategies/refine.md)).

Running `prepare` again on an attempt that was never sent rewrites it (you corrected the
plan or the prompt). An attempt that was sent is never rewritten: use the next name.

`dry-run` builds the service's request body and prints it with media shortened. Read it
before the first real request on a channel: it shows whether each input landed where the
service expects it.

`submit` runs `agreement.py check` first and stops when the request is outside. Then it
saves the state, sends, saves the task id the moment it comes back, polls, downloads the
result to `output.mp4` in the attempt folder and adds the estimate to the money spent.
`--no-wait` returns after sending; `wait` picks such requests up later; `--timeout MIN`
bounds the wait (the request keeps running at the service; `wait` again).

An attempt folder is never reused. A redo is the next attempt (`a2`), with its own record.
Afterwards the folder holds `request.json`, the body that was sent (`wire.json`, media
shortened), `output.mp4`, and what `conform.py split` wrote.

When the real charge is known, record it: `run.py settle w03/a1 --actual 2.40 --note "usage log"`.

## States

| State | Means | Next |
| --- | --- | --- |
| `prepared` | Written, not sent. | `dry-run`, `submit` |
| `submitting` | The call is going out. | — |
| `submitted` | The service took it; the task id is saved. | `wait`, `poll` |
| `done` | `output.mp4` is in the attempt folder. | `conform.py split` |
| `failed` | The service refused it or the task failed. The error is in the record. | Read the error, fix the cause, new attempt. |
| `submit-unknown` | The call went out and no answer came back. | [See below](#when-no-answer-comes-back). |

A refusal before the task starts (a 4xx answer) is normally not charged; the channel's
notes say what was seen. A failed task may be.

## When no answer comes back

A create call that times out is the dangerous case: the service may have taken the request
and charged for it. `run.py` marks the attempt `submit-unknown` and will not send it again.
Neither do you.

1. Look at the service's task list or usage log (the channel's notes say where).
2. If the task is there, put its id into `request.json` (`"task": {"task_id": "…"}`, `"state": "submitted"`) and `run.py wait`.
3. If it is certainly not there, release the attempt:
   `run.py reset w03/a1 --because "usage log shows no entry between 14:02 and 14:20"`,
   then `submit` again.

Never start a new attempt to get around an unknown one.

## Hosted files (locators)

A channel's `media` setting says how each kind of file travels: `inline` (inside the
request), `upload` (the adapter uploads it to the service first), `path` (a local runner
reads it from disk), or `url`: the service fetches it from an address, and you have to put
the file somewhere it can reach.

For `url`, upload the file to storage the user has agreed to (the service's own temporary
upload space where it has one), then tell the request:

```bash
python3 scripts/run.py locator w03/a1 depth/w03.mp4 "https://…/w03-depth.mp4"
```

The file named is the project file; `run.py` matches it to the copy it would have sent.
Where the file is hosted is part of the upload scope in the agreement: say it in the pack.
A public link is public, so do not put footage the user would not publish on one, and
remove it when the job is done.

## Adapters

An adapter is the code for one wire protocol: how a body is built, how a task is created,
polled and collected. It knows nothing about limits, labels or prices: those are in the
card.

| Adapter | Protocol | Used by |
| --- | --- | --- |
| `openai_videos` | OpenAI-compatible Videos API as relays serve it; the body is Wan's. | `wan-3.0` / `openai-compatible` |
| `dashscope` | Alibaba Cloud Model Studio video synthesis. | `wan-3.0` / `dashscope` |
| `minimax` | MiniMax platform video generation. | `minimax-h3` / `minimax` |
| `ark` | Volcengine Ark and BytePlus ModelArk content generation tasks. | `seedance-2.5`, `seedance-2.0` |
| `runway` | Runway API: video-to-video, character performance, image-to-video. | `runway-*` |
| `comfyui` | A headless ComfyUI server. | `minimax-h3` / `comfyui-local` |
| `command` | A local command line. | `wan-animate` / `local-cli` |

A relay that speaks one of these protocols for another model is a new channel in that
model's card with the same adapter, plus `refuses` and `overrides` for where it differs.
Do not assume it differs nowhere: "compatible" services differ in how media are sent, how
a task is named and where the result is.

## Keys and variables

Keys are read from the environment variable the channel names, at the moment of the call.
They are never written to a file, a record or a log, and `doctor.py` only says whether a
variable is set. If a user pastes a key into the chat, put it into the environment for
this session, and tell them it is now in the chat history and should be replaced.

| Variable | For |
| --- | --- |
| `OPENAI_VIDEOS_API_KEY`, `OPENAI_VIDEOS_URL` | Any OpenAI-compatible video site: its key, and its `.../v1/videos` URL (or set `endpoint` in the project's overrides) |
| `DASHSCOPE_API_KEY` | Alibaba Cloud Model Studio |
| `MINIMAX_API_KEY` | MiniMax platform |
| `ARK_API_KEY` | Volcengine Ark, BytePlus ModelArk |
| `RUNWAYML_API_SECRET` | Runway |
| `COMFYUI_INPUT_DIR`, `COMFYUI_OUTPUT_DIR` | The local ComfyUI's input and output folders |
| `VIRALFACTORY_COMFY_WORKFLOW` | Another API-format workflow file than the channel's |
| `WAN22_REPO`, `WAN22_CKPT` | The Wan 2.2 checkout and weights, for Wan Animate |
| `VIRALFACTORY_DEPTH_CMD` | Optional: your depth command, so `doctor.py` can say it is there |

A channel may name its endpoint in a variable too (`endpoint_env`), for a server whose
address changes with every job. `run.py submit` checks the address really called against
the agreement. For a local channel any port on this machine (127.0.0.1, localhost) counts
as the agreed one, so one server per GPU, each on its own port, needs no new agreement; a
different host never does. The ComfyUI adapter puts the project's folder name into its
staged input names and output prefix, so projects sharing one server cannot collide.

## Local runners

A local model has no bill and no upload, and everything else stays: the plan, the
agreement (with cap 0), the record of every attempt, the reviews.

**ComfyUI** (`comfyui` adapter). The server runs headless; `run.py` posts an API-format
workflow to `/prompt`, polls `/history` and reads the result. The channel's `comfy` block
names the workflow and how to fill it:

- `"builder": "h3_ref2va"` fills the shipped MiniMax H3 workflow: reference pictures,
  reference videos and pinned frames are wired in by node class.
- `"bind": {...}` fits any other workflow: where each value goes, as `[node id, input name]`,
  for `prompt`, `width`, `height`, `frames`, `seed`, `steps`, `save_prefix`, and
  `"slots": {"<slot>": [[node id, input name], …]}` for the files.

Input files are copied into ComfyUI's input folder under names that belong to the attempt
(set `COMFYUI_INPUT_DIR`; without it they go through `/upload/image`). Set
`COMFYUI_OUTPUT_DIR` so a result the history does not list can still be found. Export the
workflow from the ComfyUI you will run it on (API format), so node names match its version.

**Command line** (`command` adapter). The channel's `command` block lists steps, each an
argument list with placeholders: `{slot:<name>:<n>}` (the n-th input of a slot), `{prompt}`,
`{prompt_file}`, `{out}` (where the result must be written), `{work}` (a scratch folder in
the attempt), `{width}`, `{height}`, `{frames}`, `{seconds}`, `{seed}`, `{env:NAME}`.
`cwd_env` names the variable holding the folder to run in. The steps run when the request
is submitted, and their output goes to `run.log` in the attempt folder. Check the steps
against the checkout you have before the first run.

**On a shared machine or cluster:** take GPUs through the scheduler, one model server per
GPU, never touch anyone else's job, and release the GPUs when the batch ends. A request
takes minutes and costs nothing but time, so queue a second seed for a window you expect
to be difficult rather than waiting to find out.

## A new adapter

Copy `scripts/adapters/_template.py` to `<name>.py` and name it in the card's channel.
Write it from the service's own API reference. It needs four functions:

- `build(req, ctx)` returns the body. In a dry run it makes no network call.
- `submit(wire, req, ctx)` creates the task and returns `{"task_id": …}`.
- `poll(req, ctx)` returns `{"state": pending|done|failed, "url": …, "detail": …}`.
- `collect(req, ctx, out)` writes the result to `out`.

`ctx` gives the endpoint, the key, the prompt text, each input as the channel's `media`
setting wants it (`ctx.media`), and the channel's limits. Raise `ApiError` for an answer
that is an error, and let `Unknown` through when no answer came: `run.py` turns it into
`submit-unknown`. The key goes into the request header and nowhere else; a result link is
downloaded without it.

Test with `run.py dry-run`, then with one probe.

## What was run for real

| Adapter | Against the real service or program |
| --- | --- |
| `openai_videos` | The wire shape ran against an OpenAI-compatible relay site in December 2026 (by this skill's earlier request tool). This adapter itself: a local stand-in server only. |
| `comfyui` | Ran for real on 2026-12-06: one 141-frame MiniMax H3 window at 1920x1088 through `run.py` on a headless ComfyUI, files staged through `COMFYUI_INPUT_DIR`. The workflow it sent was node for node the one an earlier runner used for a 141-shot film. Upload through `/upload/image` and the `bind` form: a stand-in only. |
| `dashscope`, `minimax`, `ark`, `runway` | Written from the vendor's reference. A stand-in only. |
| `command` | A stand-in command only. Wan Animate itself was not run. |

So the first request through any adapter is a probe of the adapter too. Read its `dry-run`
against the vendor's reference before sending, and expect to fix a field name.
