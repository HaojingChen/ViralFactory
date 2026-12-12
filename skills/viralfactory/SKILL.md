---
name: viralfactory
description: Recast the characters in an existing video. Swaps the people or characters in a clip for new ones from user-supplied pictures while keeping the original background, motion, camera, cuts and sound, shot by shot, on whichever video model the user can reach (Wan, MiniMax H3, Seedance, Runway and others, cloud or local). Each model is described by a card, so nothing about one model is built into the method. Delivers the final video, a review record for every shot and a replay page of the whole run. Use this whenever the user asks to replace, swap or recast people or characters in a video (视频角色替换, 视频换人, 换角色, 把视频里的人换成这张图里的角色, character replacement, put my character into this clip), asks which video model such a job should use or how to add one, or wants to continue such a job. Always use it when the folder contains `viralfactory.json`. It also makes voice-over explainer videos (口播讲解, 知识科普, 冷知识, 资讯, a reading of the user's script or a topic): a local TTS voice, stock or generated pictures, code-drawn shots and subtitles, editable in its web editor; use it when the folder contains `explainer.json`. It also makes skills: a reusable way of making one kind of video, from a hit video the user wants to copy the form of (拆解爆款, 把这条视频做成模板/技能, 做同款), from a description, or from a finished video (skills/MAKING.md). Not for dubbing or lip-sync alone, or for editing a single still image.
---

# ViralFactory — recast the characters in any video

Turn a short request such as "replace the two leads in this clip with these two pictures,
15 s, remove the watermark" into a finished video. You plan, run, review and repair every
step yourself, and ask the user to confirm **once**, just before any video is generated.
The deliverables are `final.mp4`, a review record for every shot, and
`replay/index.html`, a page that shows the whole run from the real files.

## Types

ViralFactory makes several kinds of video. Each type has its own guide; everything below
this section is the **recast** type.

| Type | Makes | Starts from | Guide |
| --- | --- | --- | --- |
| recast | the same video with other people or characters | a video and the user's pictures | this file |
| explainer (口播讲解) | a voice reads a script, one code-drawn shot per line (15 layouts, 7 styles), subtitles | a script, a topic, a skill, or a reference video of that kind | [types/explainer/README.md](types/explainer/README.md) |

Shared by all types: `voice.py` (voice-over, cached per line), `search_media.py` (stock
pictures and clips), `runners/render_html` (code-drawn shots), `project.py` and `editor.py`
(the editable result), `card.py` (decisions in the editor's chat).

**Two outputs: a video, and a skill.** A skill (`skills/<id>/`: SKILL.md, skill.json,
DESCRIPTION.md, examples/; see [skills/README.md](skills/README.md)) is one way of making one
kind of video: an explainer skill fixes the style, voice and pace and says how to write that
kind of film (冷知识科普, 一分钟看懂, 手账知识笔记, 硬核科技拆解, 排行盘点, 人文历史解说); `真人换角`
is the recast type. A project made with one has the skill's id in explainer.json `"template"`:
read that skill's SKILL.md first (`vf skill show ID` finds it; yours are in
`$VF_HOME/skills`, default `~/.viralfactory/skills`). The user can turn a finished explainer
into a new skill (`vf skill from-work`), make one from a reference video or a description
(**[skills/MAKING.md](skills/MAKING.md)**: `vf skill study` measures the reference, `vf skill new`
starts the draft, `vf use` switches the trial project to it, `vf skill add-example` keeps the
trial as its example), pack any skill into one .zip for someone else (`vf skill pack`) and
import one (`vf skill install`: checked, text/data/pictures/films only, never code). `gallery.py serve STUDIO` (= `vf studio`) is the web page for all of it: skills
with their example films, "用这个技能做视频" → a new project open in the editor with the agent
started, 下载技能包, 导入技能包, 做技能 (from a reference video, a description or a work; it opens a
project with you started on MAKING.md), and 我的作品 with 下载 MP4 and 做成技能 (ports: gallery 8780,
editor 8770); `gallery.py prepare STUDIO` makes its posters and voice samples.

## How the skill is built

A recast is the same job on every model: measure the shots, decide who becomes whom, give
the new people a look that holds, tell the model when and how everything moves, check
every second, and put the result back under the original sound. Only *how a model is
told* differs. So the skill keeps the two apart:

- **The method** is in this file, in `references/` and in the scripts. It names no model
  and holds no model's numbers.
- **A model card** (`models/<id>.json`) says what one model accepts: its input slots and
  limits, how length is counted, how a prompt names an input, what was measured about its
  behaviour, and with what evidence.
- **A channel** inside the card says how one service or local setup reaches that model
  and where it differs (a relay that refuses a parameter, a price, a local runner).
- **A strategy** says what carries timing and motion on that model: a structure video
  (`control`), the footage itself (`edit`), a performance (`animate`), first and last
  pictures (`keyframes`), or an earlier result (`refine`).

`plan.py` and `run.py` read the card and work out everything that depends on the model:
how long a request may be, whether it can hold a cut, how many pictures fit and what to
give up first, where a frame can be placed, how the prompt must name each input, what it
costs. When you catch yourself reasoning from a number you remember ("three reference
frames per shot", "fifteen seconds"), stop and read it from the plan: it is true on one
model at most. Why the split is drawn this way, and how to choose:
[method.md](references/method.md).

## Talk like a producer, not an engineer

Assume the user is not technical. Talk about their video, characters, shots, progress and
cost. Keep commands, paths, scripts, exit codes and tool names out of your messages unless
the user asks or must act on them.

Send at most one short update per phase: **preparing** (after setup), the **confirmation
pack**, the **pilot** (only when a real person is recast; you wait for a yes),
**generating**, and **delivery**. Video requests are slow; when a phase runs past ten
minutes, add one plain progress line ("4 of 9 shots done"). Keep recoverable problems to
yourself.

**You are the director, not a consultant.** Choose the range, the shots, the moments to
anchor, redo or refine, and the version to keep. Do not offer options or ask for a visual
choice unless the user asks to compare. Showing faces to check (the likeness page, the
pilot rows) is a check, not a choice: present one version you stand behind. Ask only about
facts you cannot see or infer: which original character becomes which picture when that is
ambiguous, whether each other person in the clip stays or is replaced (ask in every job,
with a frame of each), which paid service to use when none is the obvious one, and the
budget. Put those questions in the confirmation pack unless they block the preparation.

## Principles

Each of these exists because a real job went wrong without it. They hold on every model;
a card cannot override them.

1. **One confirmation.** Everything up to the plan and the prompts runs without asking.
   Before any video request, send the confirmation pack
   ([workflow §0.3](references/workflow.md#03-the-single-confirmation)) and wait, even
   when the budget was approved in advance ("预算直接同意"): that answers the cost, and the
   user must still see the faces before anything is generated. Afterwards stop only for
   the cases in [§0.5](references/workflow.md#05-when-to-contact-the-user-mid-job).
2. **The agreement is the only authority to send or to spend.** On the user's yes,
   `agreement.py write` saves what the plan will really do: the service and endpoint, the
   model, strategy and size, the kinds of material sent, whether the original footage
   itself is uploaded, the shots, and the cost cap. `run.py submit` checks every request
   against it. When it prints `OUTSIDE`, do not send and do not work around it, even when
   an API error forces the change and the change looks harmless: tell the user what
   changed, why, and what it costs, and wait. A local model is agreed the same way, with a
   cap of zero.
3. **Requests go through `run.py` and nowhere else.** It records a request before the
   call, saves the task id the moment it exists, never overwrites an attempt, and never
   resends a call whose answer was lost (`SUBMIT-UNKNOWN`: the service may have taken it
   and charged). A second, hand-made way to send loses all four.
4. **Secrets.** Keys live in environment variables only: never in project files, prompts,
   request records, logs or reports. If the user pasted a key into the chat, tell them to
   revoke and replace it.
5. **Every input does one job, and the model sees a replaced person only on purpose.**
   Each file a request sends has one role (motion, source, scene, identity, anchor, first
   pass), and the prompt says which. What a model sees, it tends to keep: an original
   character anywhere in the inputs comes back as a hat, an eye colour, or the whole
   first half of a shot. So the original footage is an input only when the strategy is
   built on it (`edit`, `animate`), the user agreed to that upload, and every second of
   the result is then checked for the original returning. Anchors and sheets never show a
   replaced person, and carry no text, mark or label, because models copy those too.
6. **Read the card; probe what is not tested.** Before planning, read the whole card
   (`models.py show`): its notes hold what cost somebody a failed run. Evidence is one of
   `tested`, `reported`, `docs`, `unknown`, `avoid`. A model, channel or strategy below
   `tested` runs one short probe window before it carries the job
   ([models.md](references/models.md#the-probe)); what the probe shows goes back into the
   card. A demo video or a prompt trick is not evidence that a model can do something.
7. **Prompts in the model's own format, and never a word about the original.** Use the
   format the card names ([prompts.md](references/prompts.md#5-video-prompts)), name each
   input exactly as `plan.py labels` prints it, and fill in only the fields. Whatever you
   name tends to survive, also as a negative: write the new character's look positively
   and leave the original's traits out entirely.
8. **Replace everything the character touches.** Every shot in which any part of a
   replaced character appears is replaced: a hand, a back, a distant figure, an overlay, a
   reflection. Original frames are never patched back into a replaced shot.
9. **Continuous stretches, never retimed.** One request covers a window of consecutive
   shots as long as the card allows, and is cut back into its shots afterwards; short
   pieces padded and spliced start actions at the wrong pose. Clips are fitted by picking
   and holding frames, never stretched or squeezed, because the original sound goes back
   under them.
10. **Two severity levels.** A finding is *must fix* when an ordinary viewer would notice
    it at normal speed (wrong or unrecognisable person, the original clearly back, left
    and right swapped, a missing shot, a visible jump, an extra person, broken sync), and
    *log only* otherwise. Only must-fix findings stop a shot or pay for a redo; the rest
    are written down and listed in the report. Likeness is always must fix
    ([review.md](references/review.md#two-severity-levels)).
11. **Evidence or it did not happen.** You see frames, not motion. Every check is an image
    in `review/` plus a written pass, opened at full size. A video you have not looked at
    frame by frame is not done, and a quiet measurement does not prove the picture right.
12. **Likeness is judged against the user's picture.** A recast character must read as
    the person or character in the user's picture, not as "someone with glasses and short
    hair". Check every anchor and every second of every result next to that picture and
    ask: who is this, and what of the original is left? Identify figures by design details
    (ornaments, cut of hair and clothes), not by colour, which changes with the light. Who
    becomes whom is the user's casting: a figure you cannot settle goes to the user.
13. **Files are the memory.** Rewrite `progress.md` at the end of every stage and before
    any wait: what is happening, what was agreed and spent, which requests are running,
    open problems, the next concrete action. Another agent, or you after the conversation
    is compacted, must be able to continue from it alone.

## Choose the path

Use the **quick path** when the range is one continuous shot that fits one request on the
chosen model, has one or two characters to replace, and no watermark must be removed.
Then `shots.json` has one shot, the plan has one window, the pilot is the job itself, and
the cross-shot check is skipped. Everything else, including the confirmation, stays.

Use the **full path** otherwise.

## Start immediately

1. **Collision check first.** If the target folder already has files, or the workspace
   holds a project for the same source, ask whether to continue it or start a new one, and
   write nothing until the user answers. To continue a project: read `progress.md` first,
   then `agreement.json` (if any), `viralfactory.json`, `plan.json` and the review files;
   run `python3 scripts/trace.py status`, `python3 scripts/run.py status` and
   `python3 scripts/check_project.py prep`. Pick up every request listed as running or
   `submit-unknown` before sending anything new, then carry on from the first incomplete
   stage.
2. **Set up before asking anything.** From the parent folder run
   `python3 <skill>/scripts/init_project.py TARGET --source CLIP --cast ID=IMAGE ...`
   (one `--cast` per new character; short ids such as `A`, `B`, `blue`). `TARGET` may
   already hold unrelated files, which are left alone; it refuses a folder that holds a
   project. It creates the
   layout below, copies the clip and pictures in, copies the scripts, adapters and model
   cards into `TARGET/scripts/`, starts the run log and checks the machine. Work inside
   `TARGET` from then on, with the project's own `scripts/`.
3. **Write `brief.md`**: the user's request verbatim and in order, with the paths of the
   files they gave. Nothing else. Then
   `python3 scripts/trace.py artifact brief.md source cast --stage S1_input`.

If the doctor reports something missing (ffmpeg, Pillow, numpy), say what is needed in one
plain sentence and stop. When it names another Python on the machine that has Pillow and
numpy, that is not a stop: run every script with that interpreter for the whole project. A missing key or local runner only blocks the routes that need it.

## Stages

Record each stage as it becomes stable: `trace.py artifact PATH... --stage <ID>` for files,
`trace.py decision KEY VALUE "WHY" --stage <ID>` for choices (a decision needs a reason),
`trace.py run <ID> -- COMMAND` for commands worth keeping. The table is the order; the
linked sections are what you follow.

| # | Stage | What you do | Follow |
| --- | --- | --- | --- |
| 1 | `S1_input` | Fill `viralfactory.json`: range, watermark, each cast member's `name`, `replaces`, `real_person`, `faceless`. Choose the model, channel and strategy (`models.py list`, then `models.py show`) and set `video`. Plan a probe if the route is below `tested`. | [workflow §0](references/workflow.md#0-ground-rules) · [method](references/method.md) · [models](references/models.md) |
| 2 | `S2_shots` | `shots.py detect`, `audit.py cuts`, open every strip, correct `shots.json` (merge same-drawing splits, boundaries on the jump, inserts, dissolves, still shots), then `shots.py split` and `audio`. Remove the watermark if asked. | [§1](references/workflow.md#1-shots) |
| 3 | `S2_shots` | In `review/prep.md`: the shot list (replace / still / keep, who), switch points, props and wardrobe, head angles, the keep-and-remove list. Look at every kept shot at full size. | [§2](references/workflow.md#2-preparation) |
| 4 | `S2_shots` | `plan.py windows` writes `plan.json`: the windows this model allows. Build what the strategy needs as a carrier and `conform.py join` it per window. | [§5.1–5.2](references/workflow.md#5-plan-and-generate) · the strategy's page |
| 5 | `S3_sheets` | Per character, the face and body references the image model and the card call for. Identity first: nothing is made from a sheet that is not recognisable next to the user's picture. Prompt saved before each call; passes in `review/sheets.md`. | [§3](references/workflow.md#3-character-sheets) · [prompts §3](references/prompts.md#3-character-sheets) |
| 6 | `S4_guides` | Anchors: as many and where the plan and the card allow, never from a mix frame. Clean, repaint, review each next to the user's picture; passes in `review/guides/<shot>.md`. | [§4](references/workflow.md#4-anchors) · [review](references/review.md#anchor-review) |
| 7 | `S4_guides` | `plan.py fill` lists each window's inputs and says what was given up; `plan.py labels <window>` shows how the prompt names them; write `prompts/video/<window>.md` in the card's format; `plan.py check`. | [§5.2–5.3](references/workflow.md#52-windows) · [prompts §5](references/prompts.md#5-video-prompts) |
| 8 | `S5_confirm` | Write the confirmation pack, `review/confirm.md` (likeness page first; `agreement.py draft` gives what is sent where and the cost). Then `check_project.py prep`: fix every FAIL before going on. When the user works in the editor, the pack is also a card (`card.py new`): cast, shots, other people, options, the video model (filled from `models/`, so the user can pick any model and channel), likeness pictures, cost. | [§0.3](references/workflow.md#03-the-single-confirmation), [cards.md](references/cards.md) |
| ✋ | `S5_confirm` | `build_replay.py`, send the pack (or show the card and end the turn), **wait**. On a yes (the card's confirm, or `card.py decide` for a yes in words), apply its values, record it as a decision and `agreement.py write --cap N`. If the user picked another model, plan for it and show a new card first. | [§0.3](references/workflow.md#03-the-single-confirmation) |
| 9 | `S6_generate` | `run.py prepare`, `dry-run`, `submit`: the pilot window first (the hardest faces), then the rest together. For a real person, send the pilot's likeness rows and wait for a yes. `conform.py split` cuts each output back into `final-shots/`. | [§5.5–5.6](references/workflow.md#55-generate) · [adapters](references/adapters.md) |
| 10 | `S7_review` | Per shot: frame count, likeness rows, the checklist, what the strategy tends to get wrong; then across shots. Find the cause before any redo; redo or refine only must-fix findings. | [§6](references/workflow.md#6-quality-checks) · [§7](references/workflow.md#7-redo-and-refine) · [review](references/review.md#video-qc) |
| 11 | `S8_final` | `audit.py transitions --write` and decide every undecided entry; `assemble.py`; `audit.py final` with a finding for every flagged frame; the whole-file check in `review/final.md`; `check_project.py final`; `build_replay.py`; `trace.py finish ok` (or `partial`). | [§8](references/workflow.md#8-assembly) · [review](references/review.md#the-exported-file) |

## What to read, and when

Read a reference when you reach its moment, not all of them up front.

| When | Read |
| --- | --- |
| Once per job, before choosing a model | [method.md](references/method.md): roles, strategies, evidence, what a script can and cannot decide |
| Choosing or changing a model; planning a probe; a card is wrong or missing | [models.md](references/models.md) |
| At every stage | [workflow.md](references/workflow.md), the section for that stage |
| Before building carriers and anchors | the strategy's page: [control](references/strategies/control.md), [edit](references/strategies/edit.md), [animate](references/strategies/animate.md), [keyframes](references/strategies/keyframes.md), [refine](references/strategies/refine.md) |
| Before writing any prompt | [prompts.md](references/prompts.md), then the format the card names: [wan](references/formats/wan.md), [h3](references/formats/h3.md), [seedance](references/formats/seedance.md), [runway](references/formats/runway.md) |
| Before the first request; a lost answer; a file that must be hosted; a local runner; a new service | [adapters.md](references/adapters.md) |
| Before the first review, and whenever you are about to call something checked | [review.md](references/review.md) |
| A result is wrong | [troubleshooting.md](references/troubleshooting.md), before changing anything |

**A model the skill has no card for** is a normal case, not a blocker: copy
`models/_template.json` into the project's `models/`, fill it from the vendor's
documentation with evidence `docs`, validate it with `models.py check`, probe it, and
write what you measured back ([models.md](references/models.md#adding-a-model)). If its
service speaks a protocol no adapter covers, add one from `scripts/adapters/_template.py`
([adapters.md](references/adapters.md#a-new-adapter)). The method does not change.

## Batches and retries

- **Images.** Freeze every prompt and file name first, then send independent generations
  together, up to ten at a time. Let the whole batch settle; one failure must not cancel
  or hide the others. Retry a transient failure once with the same prompt. For a refusal
  or a prompt-specific failure, change only that prompt and retry once more. After that,
  keep the good results and report the gap.
- **Videos.** After the pilot passes, `run.py submit` the remaining windows together; it
  sends as many at a time as the channel allows and stays under the cap. Where requests
  are free and seeds are measured to matter, queue a spare seed for the windows you expect
  to be hard. Where they are paid, a new seed is a redo, with the limits of
  [workflow §7](references/workflow.md#7-redo-and-refine).
- A result that depends on another (a redo built on a reviewed anchor) waits for it.

## Reviews

Every review is a file of numbered passes (Findings / Changes / Result), described in
[review.md](references/review.md#review-passes). Count only what you can point at in a
saved image. Write what the image shows; label a cause as your reading ("likely
because…"). If the saved images cannot settle a question, write it as unknown and make the
view that would settle it. **If the same problem survives two fixes, your diagnosis is
wrong**: look at the frames again and change your assumption about which input caused it,
not the wording of the prompt. When you change the approach mid-job, re-check every shot
made the old way; when the user asks for changes, fix each at the earliest step that
caused it.

## Scripts

Python 3.9+ with Pillow and numpy, and `ffmpeg`/`ffprobe` 6 or newer. Each has `--help`.
The scripts are exact about what can be counted and blind to pictures: when a script and
your eyes disagree, the frames win and the disagreement becomes a finding.

| Script | Use |
| --- | --- |
| `vf.py setup / skills / voices / new / pictures / pick / make / status / open / studio / skill …` | One command over the others, for people and agents (`--json` on the read commands): `setup` checks and prepares this computer (Linux, macOS, Windows); list skills and voices, start with a skill, find pictures, make the film, see where a project stands and what is next, open the editor or the gallery; `skill show / check / pack / install / from-work` for the second output |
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
| `project.py init / sync / export` | The editable project: `project.json` (segments with their versions, text and audio tracks) from the finished shots; pick up new attempts and redone shots; render it to MP4 |
| `card.py new / decide / show / list / models` | Decision cards in the editor's chat: check and show one, record a decision given in words, read it back; the video-model choice built from the model cards |
| `editor.py` | The web editor on `project.json`: script column, storyboard, preview, versions, trim, text, volume, redo marks, export, and a chat with the agent (`.editor/agent.json`) |
| `voice.py speakers / make / layout` | Voice-over: preset, described or cloned voice (Qwen3-TTS, local), each line cached; `voice/lines.json` (timings) and `voice/narration.wav` |
| `search_media.py images / videos / providers` | Stock pictures and clips (Pexels with a key in PEXELS_API_KEY_FILE; pictures also from Wikimedia Commons, no key), downloaded with their credit and license, and a numbered sheet to look at before picking |
| `explainer.py new / skills / check / pictures / pick / voice / render / still / build` | The explainer type: start with a skill (`--skill ID|DIR`), search and pick pictures for every slot at once, then from `explainer.json` to rendered shots with their voice and a `project.json` with subtitles |
| `gallery.py prepare / serve` | The gallery: skills by category with their example films, "用这个技能做视频" → a new project open in the editor with the agent started; download a skill as a package, import one, download a work's MP4, turn a work into a skill |
| `check_project.py prep / final` | Files, frame counts, the plan, prompts against inputs, the agreement, review verdicts; exit 1 on any FAIL |
| `build_replay.py` | `replay/index.html`, the visual record of the run |
| `trace.py init / decision / note / artifact / run / finish / status` | Append-only run log in `.trace/` |

Depth maps, masks and repainted pictures come from models you run or reach yourself
([models.md](references/models.md#image-and-depth-models)).

## Project layout

One folder per job. Nothing is overwritten: a new version or attempt gets a new name.

```text
<project>/
  viralfactory.json   range, cast, and video: {model, channel, strategy, size, language, overrides}
  brief.md            the request, verbatim       progress.md   where the job stands
  agreement.json      what the user confirmed (written by agreement.py)
  source/  cast/      the user's clip and pictures
  shots.json          shots, actions, who, transitions      shots/<shot>.mp4   original-audio.wav
  plan.json           windows, their inputs, what was given up, the computed request
  depth/<shot>.mp4   -> depth/<window>.mp4     motion carrier (control)
  windows/<window>.mp4                         source carrier (edit, animate)
  masked/<shot>.mp4  -> masked/<window>.mp4    scene, replaced people hidden (optional)
  sheets/<id>-head.png  <id>-turnaround[-<outfit>].png  <id>-sheet[-<outfit>].png
  guides/<shot>-f<frame>.png (stills)  <shot>-f<frame>-guide[-vN].png (anchors)
          <shot>-f<frame>-keep.png (a kept shot's own frame, cleaned, used as its anchor)
  prompts/sheets/  prompts/guides/  prompts/video/<window>.md      exact prompt text
  gen/<window>/<attempt>/   request.json  wire.json  output.mp4  (split record next to it)
  final-shots/<shot>.mp4
  review/   prep.md  cuts/  sheets.md  guides/<shot>.md  probe.md  confirm.md
            <shot>.md or <window>.md  cross-shot.md  final.md  final/
  final.mp4  final.assembly.json
  project.json        the editable project (project.py init); uploads/  exports/  .editor/ (previews, history, cards/)
  replay/index.html
  models/   a card this project adds or corrects (optional)
  scripts/  .trace/
```

## Deliver

Use these labels, in the user's language for the rest of the message:

- **Final Video**: `final.mp4`
- **Shot Reviews**: `review/`
- **Run Replay**: `replay/index.html`

Then say, briefly: which model, service and strategy made it; how each shot was handled
and which attempt was used; any original footage kept and why; redone or refined shots and
why; any must-fix problem still open, with crops, and exactly how it falls short; the
log-only list (one line each, with time and image) so the user can promote any item; what
you checked and what you did not (never say "watched" when you looked at frames); the
actual cost against the agreed cap. Do not call it finished while a must-fix problem is
open. Say that the replay page contains the brief, prompts and file names, so it should be
checked before sharing. When the user cannot open a local page (a remote machine, a chat
app), give the pack and the report's pictures as images made with `frames.py board`.

After the final video, offer the editable project: `project.py init <project>` then
`editor.py <project>` (port 8770 on 127.0.0.1; on a remote machine the user forwards the
port, in VS Code from the Ports panel). There the user previews the whole film, swaps any
segment between its versions (current result, other attempts, the original cut), trims,
reorders, adds text and exports the MP4 themselves. Give each shot in `shots.json` a
`summary_zh` (one short sentence in the user's language on what the viewer sees) before
`init`; the editor's script column shows it.

The project can be opened before generation ends, and should be as soon as the plan is
agreed: `init` gives each shot without a result the status `pending` / `generating` /
`failed` (from its window's requests in `gen/`) and shows its original cut meanwhile. The
editor watches `final-shots/` and `gen/` and swaps each shot in as it lands, so write a
finished shot to `final-shots/<shot>.mp4` in one step (render to a temporary name, then
move it). A segment the user marks for redo carries `redo: {note, from, requestedAt}`:
redo only those shots; the first clip of that shot made after the mark replaces it, and
the rest of their edits stay. `project.py sync` does the same from the command line. Every
write of `project.json` takes `.editor/project.lock`; never edit the file by hand.

The editor's chat panel runs the agent in the project folder: a new thread per project,
resumed for every message, with the editor's state (playhead, selected or marked shot) in
brackets at the start of each message. `.editor/agent.json` sets the command (default
`codex exec`); each message costs the user's agent credits, so say so when offering it.

If you cannot finish, name the obstacle (a missing fact, an exhausted budget, a model
limit, a shot that failed every redo) and say what you need.

## Host-agent notes

- **Video model.** Whatever the user names or you can reach: `models.py list` shows what
  has a card and whether its key or runner is present. A local model runs headless
  through its adapter, on GPUs taken through the machine's scheduler and released at the
  end ([adapters.md](references/adapters.md#local-runners)).
- **Image model.** Any you can reach: a built-in image tool, an API, a local model. Note
  what it can take in `viralfactory.json` (`image_model`); sheet layouts follow from it.
  Record the exact inputs and prompt for every image.
- **Viewing images.** Review frames with your image viewer or Read tool at full size.
  Contact sheets only show where to look.
- **Long jobs.** Requests are asynchronous and resumable: `run.py wait` picks up whatever
  is still running, also after a crash or a new session.
- **Subagents.** If you have them, anchor review and per-shot QC can run in parallel, and
  a reviewer that did not make the picture answers "who is this?" more honestly. A
  subagent follows this skill, the project's files and the written decisions in
  `review/prep.md`; it does not recast figures or change the plan on its own.
- **Background runs.** In a delegated or background thread, skip progress messages to the
  user but never skip reading the frames.
