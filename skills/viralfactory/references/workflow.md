# ViralFactory workflow

The full procedure, stage by stage. [types/recast/README.md](../types/recast/README.md) is the summary; this is what
you follow. It is the same on every model. Wherever a step depends on the model, it says
"the profile" (what `models.py resolve` prints) or "the plan" (what `plan.py` wrote), and
you read the number there instead of here.

Contents: [0 Ground rules](#0-ground-rules) · [1 Shots](#1-shots) ·
[2 Preparation](#2-preparation) · [3 Character sheets](#3-character-sheets) ·
[4 Anchors](#4-anchors) · [5 Plan and generate](#5-plan-and-generate) ·
[6 Quality checks](#6-quality-checks) · [7 Redo and refine](#7-redo-and-refine) ·
[8 Assembly](#8-assembly) · [9 Rules for anything you build yourself](#9-rules-for-anything-you-build-yourself)

## 0. Ground rules

The user usually gives a short instruction: "replace these characters in this video with
these pictures, cut N seconds, use model X, put it in folder Y". You
expand it into the whole job, run it on your own and make it look good. The user confirms
once, before video generation (§0.3). Where this skill disagrees with general advice from
a tool you use, this skill wins; the tool's own rules on credentials and data safety
still apply.

### 0.1 Parse the instruction

| Item | Meaning and default |
| --- | --- |
| Source video | The path the user gave. |
| Who becomes whom | Which original character becomes which picture. Look through the whole video, identify the original characters, and put a frame of each in the confirmation pack. |
| Range | With a duration given, one continuous range cut at shot boundaries, preferring the part where the replaced characters appear most and the story is most complete. Otherwise the whole video. |
| Which shots | Every shot in the range where a replaced character appears (§2.1). A limit such as "where both are on screen" is a preference for choosing the range, not a reason to skip shots inside it. |
| Video model | The user's choice. Otherwise choose by [method.md](method.md#strategies-what-carries-the-timing): what you can reach, by evidence. Write it into `viralfactory.json` (`video`) before planning. A route below `tested` gets a probe ([models.md](models.md#the-probe)). |
| Size | Deliver at the source's size; generate at the profile's closest size at or above it. |
| Marks | Never removed: ViralFactory does not remove watermarks, logos or platform marks. A mark in the source stays in the result, and the pack says so (§1). |
| Sound | The result keeps the original soundtrack. Whatever a model generates is discarded. |
| Project folder | The name the user gave. Reuse nothing from folders the user says to ignore. |

### 0.2 Services and credentials

- If the endpoint the user gave is not that model's video endpoint (a chat-compatible
  URL, say), use the provider's video endpoint in the same account and region, as its
  documentation describes, and say so.
- Keys live in environment variables only ([adapters.md](adapters.md#keys-and-variables)).
  If the user put a key in the instruction, use it from the environment, and tell them at
  the start that it is now in the chat history and should be revoked and replaced.
- A relay or aggregator is a third party: the pack names it and what is uploaded to it.
- Changing the model, the channel or the strategy mid-job changes the plan, the cost and
  what is uploaded. Plan again and confirm again (§7).

### 0.3 The single confirmation

You complete §1–§5.3 on your own (shots, preparation, sheets, anchors, the plan, the
prompts). Then, before any video request, you write the pack to `review/confirm.md`,
pass `check_project.py prep`, build the replay page, and send the user the pack in one go.
A budget approved in advance answers the cost question only: the user still has to see the
faces before anything is generated.

Lead with pictures and keep the text short. Build each page as an image with
`frames.py board` when the user cannot open a local HTML page. When the user works in the
editor, make the pack a card as well ([cards.md](cards.md)): the cast with the user's
pictures to pick from, every shot set to replace or keep, each other person with its
choice, the options, the video model (`"from": "models"`: every model and channel the
skill has a card for, with what each sends and costs), the likeness pages as a gallery,
and what is sent where with the cost as facts. Set every value to what you recommend; the
card's confirm is the yes, unless the user changed the model: then plan for that model and
show a new card ([cards.md](cards.md#the-video-model)).

- **Likeness page, first.** Per new character, in one row at a size where the face reads:
  the user's picture, the character's sheet, and a face crop from every anchor the
  character appears in. Under it the keep-and-remove list (§2.4) and the wardrobe table
  (§2.2). A user judges a face in a second; this page is where a wrong-looking character
  is stopped, not after generation.
- **The range and a shot overview**: one thumbnail per shot with its number, length,
  replace / still / keep, and who. Under each, one line on how the original does it and
  how you will: "one continuous camera move → one generation", "a still drawing → one
  repainted frame held for 1.2 s", "a 2-frame close-up insert → a repainted still",
  "dissolves into the next shot → rebuilt at assembly".
- **Every other person** in the range (family, passers-by, background figures), each with a
  frame and the question: keep as in the original, or replace, and with whom? Ask in every
  job. Users who said "keep" in words have objected on seeing the original people in the
  result. A figure you could not identify goes here too, with a crop (§2.1).
- **Original footage used**: every stretch of original frames in the final video (whole
  kept shots and partial use), with frame range, reason, and thumbnails at 4 frames per
  second, so the user can see that no replaced character is in them.
- **Cast map**: each original character's frame next to the new character's picture.
- **Sheets**, with the result of the feature check; the **anchor overview** (original
  stills above the repainted frames); the props and costume list, if any.
- **What the model was given up for**, if the plan reduced anything (`plan.py fill` says):
  what was dropped and the expected effect.
- **What is sent where.** `agreement.py draft` prints it from the plan: the service, the
  model, and the kinds of material by role. Say in plain words whether the original
  footage itself is uploaded. It is not with `control`, `keyframes` and `refine`; it is
  with `edit` and `animate`, and then the user is agreeing to exactly that. Name any place
  a file is hosted for the service to fetch. New material of the same kinds made during
  redos is covered; a new kind or another service is not.
- **Marks in the source**, if any (§1): a frame showing each one, the plain fact that it
  stays in the result, and that recasting someone else's video needs the owner's
  permission.
- **Cost**: image generation already spent; for video the number of requests, their
  length and size, the unit price and the total, plus a reserve for retries and redos
  (`agreement.py draft --reserve 0.5`). For a local model, GPU time instead of money.

Record the answer and write the agreement from the plan:

```bash
python3 scripts/trace.py decision confirmation yes "the user's words" --stage S5_confirm
python3 scripts/agreement.py write --cap 40 --confirmed 2026-12-10T21:16:00+09:00
python3 scripts/agreement.py show
```

`agreement.json` is the only authority to send or to spend for the rest of the job.
`run.py submit` checks every request against it and stops when a request is outside:
another service, endpoint, model, strategy or size; a kind of material the user did not
agree to send; the original footage when the agreed strategy does not send it; a shot
nobody confirmed; a character without their picture; fewer anchors than agreed; a longer
request; a cost past the cap. Then do not send it and do not look for a way around it,
even when an API error forces the change and the change looks harmless. Tell the user
what changed, why, what it does to the result and what it costs, and wait. On a yes, run
`agreement.py write` again: the old terms move into `previous`.

A local model sends nothing out and bills nothing. The pack is still sent once, and the
agreement is written with `--cap 0`; it still guards what goes into each request.

If §1–§4 need a paid image API, quote that cost at the start and wait for a yes.

### 0.4 Self-review and the pilot

After each step, check it against that step's requirements. If it fails, fix it and run it
again; if it passes, move on without asking. Every check leaves its images and a written
pass in `review/` ([review.md](review.md)).

After confirmation, generate one window first: the one with the hardest faces (a close-up
and a small or dark face). Check it by §6. If it fails, fix the cause before generating
the rest. When a recast character is a real person, send the user the pilot's likeness
rows (§6.1) and wait for a yes: a face that looks right to you can still look like a
stranger to someone who knows the person.

### 0.5 When to contact the user mid-job

Only when: a request would fall outside the agreement; a probe on a paid service needs its
own yes ([models.md](models.md#the-probe)); the pilot of a recast real person is ready; an
account error (balance, permission) blocks progress; a step still fails after its retries
and the failure affects the whole film; or you need to change the sheets, the cast or the
shot list the user confirmed. A problem in one shot does not stop the job: carry on with
the rest and report it at the end.

### 0.6 Final report

Pass `check_project.py final`, rebuild the replay page, then report as in types/recast/README.md
"Deliver". After export, `vf.py publish DIR` makes the package to post (titles, covers, subtitles, a version without
music; it says what to write into `publish.json` first).

## 1. Shots

Stage `S2_shots`. Everything later rests on the shot list being true to the picture.

```bash
python3 scripts/shots.py detect source/clip.mp4 [--start S --end S] -o shots.json
python3 scripts/audit.py cuts          # measures every switch point; writes review/cuts/
```

Open every strip in `review/cuts/` (the frames around each switch point, the boundary
outlined, mix frames marked). A contact sheet is not enough: it hides 1–2 frame inserts
and boundaries that are a few frames off. Then edit `shots.json` by hand.

- **Same drawing is not a cut.** When both sides are the same drawing zoomed or panned
  (`same_drawing`), merge the two shots. Two generations across one drawing make the
  character's look and position jump at the seam.
- **Boundaries sit on the jump.** Every boundary, including the range edges, is the frame
  where the picture changes. A boundary a few frames off pulls the next shot's people into
  this one.
- **Short inserts.** A new drawing that lasts 1–2 frames between boundaries is its own
  shot. `shots.py detect` merges shots shorter than `--min-shot`, so look for them in the
  strips. With a replaced character in it, make it a `still` shot; otherwise keep it.
- **Dissolves.** The audit measures every boundary where the two shots mix, and says
  whether it is a plain dissolve or a soft change that needs a look (a mix with a lot of
  motion, a fade through black or white, a wipe, a cut between two moving shots). Put the
  boundary inside the mix. Models answer a dissolve badly, so the mix is rebuilt at
  assembly from the two shots (§8.1); nothing has to be decided yet, except that no anchor
  is ever taken from a mix frame (§4.1).
- **Light changes.** For a flash, a black frame or a fade the audit reports, write how it
  will come out: carried by the generated shot (check it in §6), re-applied to the result
  (§8.1), or original frames where no replaced character is visible at all.

Write every switch point that needs a decision under `## Switch points` in
`review/prep.md`: frame, what happens, how it is handled.

**Still shots.** When the picture never moves (the audit marks the shot: no block of the
frame changes), set `"action": "still"`. Such a shot is not generated: its anchor is made
by §4 and held for the shot's length
(`conform.py still guides/<shot>-f00000-guide.png --like shots/<shot>.mp4 -o final-shots/<shot>.mp4`).
A video model would add motion the original does not have, and it costs a request. If
anything moves (a blink, the mouth, hair, rain, a light), it is not still.

Then cut the shots and the sound:

```bash
python3 scripts/shots.py split shots.json --out-dir shots/     # frame-accurate, for analysis and for kept shots
python3 scripts/shots.py audio shots.json -o original-audio.wav
```

A source without a sound track gives a silent result: `shots.py audio` says so and
writes nothing, and the film is assembled without `--audio`. When the picture you work
from has lost its sound, take the sound from the user's original file,
cut to the same range.

**Marks in the source.** ViralFactory does not remove watermarks, logos or platform marks
from footage, and a mark in the footage or pictures sent to a video model comes back in the
result. Check sampled frames for burned-in text, station logos and platform marks, and look
again where they are hard to see: bright or busy backgrounds, the first and last frames of
a shot. When the source carries one, write it in `review/prep.md` and tell the user in the
pack (§0.3) that it will stay in the result, and that recasting someone else's video needs
the owner's permission. If the user asked for a mark to be removed, say that ViralFactory
does not do that.

## 2. Preparation

Still `S2_shots`. Look at every shot in the range and write four lists into
`review/prep.md`. Later steps read them.

### 2.1 Shot list

List every shot: replaced, still or kept, and who is replaced (`shots.json`: `action`,
`characters`, `note`, and `outfits` where a character changes clothes). Every shot in
which any part of a replaced character appears is replaced: a hand, a sleeve, a shoulder,
a back, a distant figure, an entry or exit, a half-hidden body. A shot is not kept because
it is short, shows no face or barely moves. Only a shot with no part of any replaced
character (props, scenery, other people) uses the original, with the reason written down.

- **Look at every kept shot at full size before generating anything.** A replaced
  character hides in kept shots as an overlay, a silhouette, a reflection or a figure in a
  crowd. Found after assembly, it costs a second round.
- **Identify every figure by its design, not its colours.** Ornaments, accessories, the
  cut of the hair and the clothes say who someone is; colour and rendering change with the
  lighting and the scene. Compare against every character in the video, the ones that
  stay included. A decision already written in `review/prep.md` binds later steps: change
  it there first, with the reason, or follow it.
- **A figure you cannot settle goes to the user**, with a crop, in the confirmation pack.
  Who becomes whom is the user's casting. Do not cast a new character onto an extra figure
  on your own.

The same holds inside a replaced shot: frames are not swapped back to the original to fix
a problem unless no part of a replaced character is visible in them. The shot list records
every stretch of original frames used in the final video, with frame range and reason.

### 2.2 Props, costume and wardrobe

List props and costumes gained, exchanged or changed during the story (an object picked up
or handed over, clothing put on or taken off, a new mark), and the shots where each state
starts and ends. Anchor and video prompts for those shots state the current state.

When the range starts mid-story, people may already carry or wear something from an
earlier scene: a flower someone pinned on, a jacket someone lent, a bandage. Inside the
range it looks like part of the costume, and replacing it with the new character's outfit
silently drops a story beat. For every accessory or garment on a replaced person, look at
the source for 10–20 s before the range. If it was given, put on or exchanged there, it is
a story prop: list it and keep it on the new character. If you cannot tell, show the frame
in the pack and ask.

**Wardrobe table.** Under `## Wardrobe` in `review/prep.md`, each new character's outfit
per scene: the outfit in the user's picture, the outfit the person usually wears (a real
person), or the original character's costume, and the story props they carry. Default to
the user's picture or the person's usual look; take over the original costume only when
the user asks. A hat, hood or headpiece from the original costume is never carried over
onto a real person. Each distinct outfit gets its own body sheet (§3).

### 2.3 Head angles

For each shot, the head angles each new character shows (3/4, profile, looking down,
looking up, from above, back three-quarter) and where. §3 uses the most frequent ones.

### 2.4 Signature features, keep and remove

From each new character's pictures, list every distinctive feature: face (eye colour and
shape, moles, scars, fringe), hair and hair accessories with their side, non-human
features, accessories, clothing patterns. Choose 3–5 face features and 2–3 clothing or
signature points; anchor and refinement prompts name them.

Under `## Keep and remove` in `review/prep.md`, per original → new character:

- **Must show** (identity, highest priority): what makes the new character recognisable.
  For a real person: hairline and hairstyle, face shape, glasses, facial hair, age. Nothing
  covers these unless the person's own pictures show it.
- **Must go**: every visible trait of the original character that is not a story prop:
  headwear, eye colour or glow, hair colour and ornaments, ears, tails, make-up, quirks
  that belong to the original's design rather than to the moment (a fixed smirk, fangs, a
  mark under the eye), costume pieces the wardrobe table does not keep. The emotion of
  each moment still follows the original, played with the new character's own face. List
  them from the original's frames even if you expect the model not to keep them.
- **Keeps**: story props and whatever the wardrobe table keeps.

This list is the checklist for §3, §4.3 and §6. In prompts, write only the new character's
look, positively; never name what must go.

## 3. Character sheets

Stage `S3_sheets`. Sheets fix who a new character is. They serve three readers: the image
model that repaints anchors, the video model where the strategy has a slot for character
pictures, and you, as the yardstick in every review. So they are made on every model,
including those that take no character picture at all.

**What to make** follows from the image model you have and the profile, not from a fixed
layout:

- **A face reference from several angles and a body reference**, per character. The tested
  form is two pictures: a head sheet (the front and the three most frequent other angles
  from §2.3) and a turnaround (front, 3/4 and back, one per outfit in the wardrobe table).
  Templates: [prompts.md §3](prompts.md#3-character-sheets). Save them as
  `sheets/<id>-head.png` and `sheets/<id>-turnaround.png` (or `-turnaround-<outfit>.png`).
- **A merged picture** (`sheets/<id>-sheet.png`: head sheet left, turnaround right, same
  height, pasted together, nothing generated) for a model with little room for pictures.
  `plan.py fill` uses the two separate pictures when they fit and the merged one when they
  do not, so make it whenever a window is tight.
- **A single figure** instead of a sheet, where the strategy hands the model one picture
  to become the character (`animate`): [strategies/animate.md](strategies/animate.md).
- A character whose face is never seen sets `"faceless": true` in `viralfactory.json` and
  gets no head sheet.

If the image model takes fewer reference pictures than a template uses
(`image_model.max_reference_images` in `viralfactory.json`), give it the pictures that
carry identity and describe the rest in words: style in a phrase instead of style frames.

**Requirements.**

- **Identity before style.** The face reference must be recognisable next to the user's
  picture before anything else is made from it. For a real person, keep real face
  proportions (semi-realistic) and their own hair and glasses; only line work, shading and
  palette move toward the video. Do not redraw them with the source's face conventions
  (large eyes, tiny nose) or the original character's headwear.
- Style frames are for drawing style only. Pick frames from different scenes, preferably
  where the original characters are small or absent.
- If the user's face picture is under 512 px on its short side, upscale it first (an anime
  upscaler for drawings, a general one for photos). Never feed a stretched image.
- Front faces are calm or slightly smiling. An exaggerated expression gets locked into the
  whole video.
- Plain background, no text, no labels: models copy what is in a reference picture.

Save each exact prompt to `prompts/sheets/<id>-<kind>.md` before the call. Check every
sheet against the feature list and the keep-and-remove list, side by side with the user's
picture (`frames.py pair`), and record the passes in `review/sheets.md`. Nothing is made
from a sheet that has not passed.

## 4. Anchors

Stage `S4_guides`. An anchor is a frame of the result, painted before the result exists:
the original still with its people replaced. It shows the model (or the image-to-video
step) what a given moment looks like, and it is where identity is first won or lost.

### 4.1 How many, and where

Not a fixed number. Read it from the plan (§5.2 comes first for this reason):

- Every replaced shot gets one. For a `still` shot it is the shot.
- The first one of a shot is taken where the shot is first clean. Usually that is the
  shot's first frame. **Never from a mix frame**: a shot that begins inside a dissolve
  (`review/cuts/cuts.json` gives the range) takes its anchor from the first frame after
  the mix, and a still that shows two pictures is not repainted.
- More where the model has room, and only there. `models.py show` gives the room: a slot
  with no maximum that places a picture at a frame takes as many as the shot needs; a slot
  shared with the character pictures takes what is left after them; a model with one
  picture per request gets one. Spend extra anchors, in this order, on: a big change of
  pose, the largest face, the clearest head turn in a long shot.
- A kept shot inside a window gets an anchor too, where frames can be placed: its own
  frame as it is, not repainted, saved as `guides/<shot>-f<frame>-keep.png`.
  It holds the cut and the kept picture in place (the tested local runs pinned one per
  kept shot). `plan.py fill` adds it, marked as an original still. It must show no
  replaced character: review it like any anchor (`review/guides/<shot>.md`); it has no
  prompt record, because nothing made it. The agreement names these frames as their own
  kind of material, and they are the first thing given up when pictures do not fit.

Take the stills with `frames.py grab shots/<shot>.mp4 --frames 0 60 --out-dir guides`
(giving `guides/<shot>-f00000.png`; the frame number counts from the shot's start) and
save each repaint as `guides/<shot>-f00000-guide.png`. A later version is `-guide-v2`;
the highest version is used.

### 4.2 Repainting

For each still, repaint it from the still plus the sheets of every character in it, with
the template in [prompts.md §4](prompts.md#4-anchor-repaint), word for word. Fill in only
names, positions, features and props. Positions only: never describe the original person.
If a new character is absent from a still, replace only those present.

**Add nothing to an anchor.** Models copy what is in their reference pictures: text,
labels, panel borders and marks come back in the video. A repaint must not add any that
the still does not have (a sheet's label or border, a caption, a signature); if it does,
repaint it. Nothing is ever written into a picture that goes to a video model. A mark that
is already in the source is not removed: it stays, as the user was told (§1).

### 4.3 Review each anchor

Review every anchor before it goes anywhere, by the checklist in
[review.md](review.md#anchor-review). Put the original still, the repaint, the user's
picture and the sheets side by side at full size (`frames.py pair`). A frame where the
face is small, dark or turned must still read as the person. If it does not, add a closer
anchor of that moment or brighten the face in the repaint; do not hope the video model
will fix it. With subagents, give one that did not draw the frame only the frame, the
cast pictures and a still of the original, and ask blind: who is this, and what of the
original is left? Record each round as a pass in `review/guides/<shot>.md`.

On a failure, correct the filled-in fields and generate again; if the fields were right,
just generate again. At most 3 retries, then a neighbouring frame. If that fails too, hold
the shot back, report why with crops, and continue with the others.

## 5. Plan and generate

### 5.1 Carriers

What carries the timing depends on the strategy
([method.md](method.md#strategies-what-carries-the-timing)). Read the strategy's page
before building anything: [control](strategies/control.md) (a depth map per generated
shot, cleaned of original-only shapes), [edit](strategies/edit.md) and
[animate](strategies/animate.md) (the window's own footage), [keyframes](strategies/keyframes.md)
(nothing: the prompt carries the motion). The per-shot files are joined into one carrier
per window:

```bash
python3 scripts/conform.py join plan.json --role motion     # depth/<shot>.mp4  -> depth/<window>.mp4
python3 scripts/conform.py join plan.json --role source     # shots/<shot>.mp4  -> windows/<window>.mp4
python3 scripts/conform.py join plan.json --role scene      # masked/<shot>.mp4 -> masked/<window>.mp4
```

The project's files stay at the source's frame rate and size. The copy a request sends is
made by `run.py prepare`: frame rate changed by picking frames, never by blending or
stretching.

### 5.2 Windows

One request covers a **window**: a run of consecutive shots, from one cut to a later cut,
generated in one piece and cut back into its shots afterwards.

```bash
python3 scripts/plan.py windows            # propose windows from the shot list and the profile
python3 scripts/plan.py fill               # list each window's inputs from the files you made
python3 scripts/plan.py check              # verify counts, lengths and rules; compute what is sent
python3 scripts/plan.py labels w03         # how the prompt must name each input; each shot's times
```

`windows` chooses all boundaries together: as few windows as the profile's cap allows (its
notes say which limit set it), one shot per window where the card says a request cannot
hold a cut, windows of similar length, and no window that starts or ends on a replaced shot
shorter than 0.5 s. A model settles late at a window's edge, so a short shot there comes
out frozen or swallowed; where it cannot be avoided, the planner takes a kept neighbour in
as a buffer, or names the shot in its notes so you pin it and check its cut first. `plan.json` is yours to edit between steps: move a boundary,
add or remove an anchor, point an input at another file; `check` then verifies the
arithmetic. What it cannot tell is whether an anchor shows the right moment.

- **Continuous stretches, not short pieces.** Do not shrink a window to only the shots
  with a replaced character when that leaves pieces under the model's minimum: the planner
  takes in neighbouring kept shots instead, and their original frames are used in the
  final video. Do not pack non-adjacent pieces into one request, and do not pad 1–2 s
  pieces and splice them back. Every seam and every pad truncates motion: actions start
  at the wrong pose and effects arrive early.
- **Longer windows usually cost less** where a service bills per request or rounds every
  clip up.
- **Do not end a window on a very short shot** where the card says the last shot gets
  squeezed: take the next shot in, or give that shot an anchor placed at its own frame.
- **Split only where the source does**: a scene change, a long stretch with no replaced
  character, or a point where the inputs no longer fit.
- When inputs do not fit, `fill` gives things up in a fixed order and says so
  ([method.md](method.md#giving-things-up-in-order)). What was given up goes into the pack.

### 5.3 Prompts

One prompt per window, in `prompts/video/<window>.md`, written in the format the
strategy names (`format` in the card → [prompts.md](prompts.md#5-video-prompts)), with the
labels and times `plan.py labels` prints. `plan.py check` lints it: every input that is
sent is named once, nothing is named that is not sent, no field is left unfilled, and the
length fits the model. The rules that hold in every format are in
[prompts.md](prompts.md#the-prompt-contract).

### 5.4 Check, confirm

Write the pack (`review/confirm.md`, §0.3; `agreement.py draft` gives its terms), then:

```bash
python3 scripts/check_project.py prep
python3 scripts/build_replay.py
```

Fix every FAIL. Then send the pack, and nothing is generated before the yes.

### 5.5 Generate

Stage `S6_generate`. Every request goes through `run.py`
([adapters.md](adapters.md#the-steps)).

```bash
python3 scripts/run.py prepare w03 a1 && python3 scripts/run.py dry-run w03/a1
python3 scripts/run.py submit w03/a1                    # the pilot (§0.4)
python3 scripts/run.py submit w01/a1 w02/a1 w04/a1      # then the rest, together
```

After the pilot passes, send the remaining windows together, within the cap and the
channel's concurrency. Keep `progress.md` current before every wait: which attempts are
running, what was spent.

Where a request is free and takes minutes (a local model), queue a second seed for every
window you expect to be difficult (many short shots, small faces, a shot the pilot showed
to be fragile): `run.py prepare w07 a2 --seed 2 --again "spare seed"`. Where a request is
paid, a second seed is a redo and follows §7.

### 5.6 Back into shots

```bash
python3 scripts/conform.py split gen/w03/a1/output.mp4 --window w03
```

The output is fitted to the window's length without retiming, the source's cuts are matched
to the output's jumps all together and in order (so a 3-frame black or flash insert cannot
take the next cut's place), and every replaced shot is written to `final-shots/<shot>.mp4`
with exactly its own frame count. Timing never shifts: output frame k stays at source frame
k. Where the model cut a few frames early or late:

- **Between two replaced shots** the output passes as it is: the cut lands where the model
  put it and nothing freezes (the record says "starts with N frames of the previous shot").
- **Next to a kept shot** the frames that show the kept shot are replaced by holding this
  shot's nearest frame, because the kept side is the original. A hold of more than a few
  frames shows as a freeze.

A cut that is soft in the source (fade, dissolve) is matched only when the output has a
clear cut near it; otherwise it stays at the source frame. Read what it prints, and look at
2 frames either side of every cut it found, at full size:

- **A cut it placed on a flash or an in-between frame.** The frames on both sides must be
  different shots, and the earlier scene must not come back afterwards. Set it by hand:
  `--cut shot-07=212` (the output frame, from the window's start, where that shot begins).
- **Jumps the source does not have** (`jumps_not_in_source` in the record): an extra cut
  inside a shot, often back to an earlier anchor. That shot needs another attempt.
- **One good shot from another attempt:** `conform.py split gen/w03/a2/output.mp4 --window w03 --only shot-09`
  writes only that shot. Record in the review which attempt each shot came from.

## 6. Quality checks

Stage `S7_review`. You cannot watch a video; you see sampled frames. This section fixes
how densely to sample and what to keep. Every check leaves images and a verdict in
`review/`; a check without an image was not done. The item lists are in
[review.md](review.md#video-qc). A window's shots may share one review file
(`review/<window>.md`) as long as it says what was checked in each shot.

- **6.1 Per shot.** Frame count first. Then the likeness rows:
  `frames.py likeness final-shots/<shot>.mp4 --refs cast/<picture> sheets/<id>-head.png --every 1 --at <times of the largest face and every turn>`.
  Read every row at full size and answer: who is this? Compare against the user's picture
  and against the sheet that was really sent in that request, not a later version. Any
  second that shows the original character, or someone who is not recognisably the person,
  fails the shot. Then face, motion and leftovers, by the checklist. Never judge from a
  small contact sheet, and never check only some shots.
- **6.2 Across shots.** Per character, one full-size face crop per shot in a row next to
  the sheet: face shape, eye colour, hair, accessories and clothes stay the same.
- **6.3 The exported file**, after assembly (§8): the file itself, not its parts.
- **What the strategy adds.** Each strategy page lists what its kind of input tends to get
  wrong (the original coming back where the model saw it; an outline returning as an
  object; timing drifting where nothing carried it). Check those in every shot.
- **Severity.** Every finding is must fix or log only
  ([review.md](review.md#two-severity-levels)): would an ordinary viewer notice it at
  normal speed? Look at full size to find problems; judge severity at playback size.
  Likeness is always must fix.

## 7. Redo and refine

Only must-fix findings lead to a redo or a refinement. Log-only findings are written
down, may get a free local fix that takes minutes, and are listed in the report.

**Find the cause before anything else.** Compare against the §6 images and decide which
input caused it: the shot boundary, the carrier, an anchor, a filled-in field (a number, a
position, a time, a prop), or an input that never arrived (read the attempt's sent body).
Fix that. If the same problem survives two fixes, the diagnosis is wrong: look again and
change your assumption about which input caused it, not the wording of the prompt.
[troubleshooting.md](troubleshooting.md) lists symptoms with their usual causes.

- **A retry with unchanged inputs** (a new seed only) is allowed once per window on a paid
  service. On a model where seeds were measured to matter and requests are free, it is the
  first thing to try (§5.5).
- **Redo** for anything that is not appearance alone: motion, position or timing differ
  from the original, occlusion is wrong, the original remains, the body shape is wrong, an
  extra person appears. A likeness failure goes back to the earliest layer that lost the
  face: the sheet, then the anchor, then the video.
- **Re-cut** when only part of a shot failed: cut a new range from the source around the
  problem, starting and ending on pauses, with about 0.5 s of overlap on each side;
  extend it into neighbouring frames when it is under the model's minimum. Rebuild the
  carrier, the anchors and the prompt for the new range (times count from its start), keep
  the confirmed sheets, and splice the result into the shot's generated frames: never fill
  with original frames. Look at 2 frames either side of each splice.
- **Refine** when the only problem is appearance (the face does not match the sheet, the
  original's features or make-up remain, clothes are clearly wrong) and the model has a
  `refine` strategy ([strategies/refine.md](strategies/refine.md)). It cannot fix a body
  shape. Without one, an appearance failure is a redo with the cause fixed upstream.
- **Limits.** At most 2 paid redos per shot, from the reserve. If the reserve runs out,
  contact the user. If a shot still fails, use the version with the fewest problems and
  report them with crops. Keep every attempt.

**When the approach changes mid-job** (another strategy or model, an input added or
dropped, a new prompt rule), list every shot made the old way and re-check or redo each
against the new one. To change the model, channel or strategy: record why
(`trace.py decision`), change `video` in `viralfactory.json`, run `plan.py windows --force`,
`fill` and `check`, rewrite the prompts in the new format, confirm again and
`agreement.py write`. Window names start over, so give the new attempts names the old
plan did not use (`b1`, `b2`). Finished shots in `final-shots/` stay.

**When the user asks for changes**, place each point at the earliest step that caused it
(shot list, sheets, anchors, prompt fields, generation, assembly), fix it there, and write
the lesson into the file that step reads, so it does not come back in the next shot.
Collect all feedback on a hard shot before redoing it.

## 8. Assembly

Stage `S8_final`.

### 8.1 Dissolves and fades

Where the source dissolves between two shots, the joined result is wrong in one of two
ways: a model's output has a hard cut there, or, when one of the shots is kept, the kept
shot's own mix frames still show the original character through them. Both are repaired
the same way: the mix is rebuilt as a cross-fade between the two shots.

```bash
python3 scripts/audit.py transitions --write     # proposes the list into shots.json
```

- A plain dissolve between a kept and a replaced shot is always rebuilt. A plain dissolve
  between two replaced shots is proposed with a note: look at the output first, and give
  the entry `"skip": "the output already dissolves here"` if it does.
- Where the measurement could not tell a mix from movement, the entry is written with
  `"skip": "not decided: …"`. Open its strip (`review/cuts/f<cut>.jpg`, mix frames
  marked). If the kept shot's frames show the other shot through them, correct `"mix"` to
  the first and last such frame and delete the `skip` line. If it is a cut, a wipe or a
  fade through black, write that as the reason. `check_project.py final` fails while one
  is undecided.
- A kept shot is held at its last frame before the mix (its first frame after, when it is
  the incoming shot). Open that frame at full size: if the other shot already shows in it,
  set `"hold_from"` (outgoing) or `"hold_to"` (incoming) to a clean frame.
- **Mix frames can be as few as one.** A hard-looking cut between a kept and a replaced
  shot may carry one or two blended frames; the audit lists them as short dissolves, and
  they are rebuilt like the long ones.
- **A kept shot whose last or first frames show a replaced character without being a
  dissolve** (a wipe, a shatter or a flash that reveals the next shot early): list those
  frames as the `"mix"` and set `"hold_from"` or `"hold_to"` to the nearest clean frame.
  The few frames become a short cross-fade from the held frame; leaving them with a
  `skip` would leave the original character in the film.
- **Only plain cross-fades are rebuilt.** A fade through black or white, or a wipe, is not
  a mix of two shots. When a replaced shot fades in or out, the generation usually carries
  it; check it in the strip, and when it does not, apply the same fade to
  `final-shots/<shot>.mp4` (ffmpeg `fade`, the source's frames) and note it in the review.

### 8.2 Join, audit, check

```bash
python3 scripts/assemble.py shots.json --clips-dir final-shots/ -o final.mp4 --audio original-audio.wav
python3 scripts/audit.py final
python3 scripts/check_project.py final
python3 scripts/build_replay.py && python3 scripts/trace.py finish ok
```

`assemble.py` stops if a clip does not have exactly its shot's frame count, and writes
`final.assembly.json`: which clip every shot came from and which frames were rebuilt.

`audit.py final` compares every frame of the export with the source at the same frame and
flags jumps the source does not have (seams, glitches), runs where the result freezes
while the source moves, single repeated frames inside motion, and original frames inside
replaced shots. Open every flagged frame and its neighbours at full size and write a
finding for each in `review/final.md`. The numbers only point: a quiet audit does not
prove the picture is right. Its sheets (every 4th frame, source above result) are where to
look for a character turning back into the original; look hardest at shot ends, small or
partly hidden characters, several people in one frame, and frames after a black frame.
Repeated frames that come from converting a model's frame rate to the source's are
flagged and are not visible. Run the audit again after every new export.

Then the whole-file check ([review.md](review.md#the-exported-file)): contact sheets at
4 fps or more and at least 640 px wide; 2 frames either side of every cut and every
rebuilt dissolve at full size; continuity of people, clothes and props across cuts; every
original frame used, frame by frame at full size.

## 9. Rules for anything you build yourself

- **Size.** Generate at the profile's size closest to the source at or above it and pass
  it explicitly. Deliver at the source's size: crop padding rows first (1088 → 1080), then
  scale. Encode intermediate clips at high quality (x264 CRF 18 or lower).
- **Frame rate and length.** A request's carrier is converted to the model's rate by
  picking frames and held on its last frame up to a valid length; the output is converted
  back by time and the padding dropped. Never stretch or squeeze a clip to a frame count.
- **Minimum length.** Widen the window to neighbouring shots first. Only when the whole
  continuous stretch is still under the model's minimum is the carrier padded with its
  last frame, and the prompt says so: 「原镜头的动作在前 X 秒内按原速完成，之后保持结束姿势」
  ("the original action completes at original speed within the first X seconds, then holds
  the final pose").
- **No second way to send.** Requests go through `run.py`. A tool that wraps a provider
  for you is used through an adapter, not beside it.
- **Waiting.** A background loop that waits for a process must not match itself
  (`pgrep -f '[r]un.py'`, or a PID), and a long wait runs detached so it survives the
  session.
