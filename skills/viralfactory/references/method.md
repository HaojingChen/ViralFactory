# The method, and what varies

Read this once per job, before choosing a model. It explains why the skill is split the way
it is, so that you can make a sound choice on a model or a shot nobody has tried yet.

## Constants and variables

A recast is the same job on every model: find the shots, decide who becomes whom, give the
new people a look that holds, tell the model when and how everything moves, check every
second, and put the result back under the original sound. What differs between models is
only *how the model is told*. So the skill keeps the two apart.

| Constant: the method (these documents, the scripts) | Variable: data (a card, a channel, a plan) |
| --- | --- |
| Shots are measured, not guessed. Every boundary sits on the frame where the picture changes. | How long one request may be, and whether it can hold a cut. |
| Every input does one job, and the prompt says which. | Which slot an input goes into, how many fit, how the prompt names it. |
| The new character is judged against the user's picture, every second. | Whether identity comes from sheets, from repainted frames, or from one picture. |
| Nothing is sent that the user did not agree to. Nothing is paid twice. | The service, its endpoint, its price, how files reach it. |
| A request never changes speed. The original sound stays. | Whether length is asked in seconds, in frames, or follows the input. |
| A claim about a model is only as good as its evidence. | What was measured on this model, on this channel. |

Three pieces of data describe a model to the scripts:

- **The model card** (`models/<id>.json`) says what the model accepts: input slots with
  their limits, the rules between slots, how length is counted, how the prompt refers to an
  input, and what was measured about its behaviour. What a model accepts is a property of
  the model, not of the service that resells it.
- **A channel** inside the card says how one service or one local setup reaches the model,
  and where it differs: a relay that refuses a parameter, a local runner that can pin a frame
  at any position, a price.
- **A strategy** inside the card says which input carries timing and motion, and which of
  the model's slots each role uses.

`plan.py` and `run.py` read these and nothing else. No count, length, label or price is
written into the method. Change the model, the channel or the strategy and the same shots
give a different plan. That is the test of whether a rule belongs here or in a card: if it
would be false on another model, it is data.

## Roles: what an input is for

Every file a request sends has one role. The role is model-neutral; the card maps it to a
slot.

| Role | Carries | Must not carry | Where it lives |
| --- | --- | --- | --- |
| `motion` | Timing, movement, camera, blocking and who is in front of whom, as a structure video (a depth map). | The original's look. Outlines of parts the new character does not have. | `depth/<window>.mp4` |
| `source` | The window's own footage, for a model that edits a video or follows a performance. | Anything added to it. A mark in the footage comes back in the result ([workflow §1](workflow.md#1-shots)). | `windows/<window>.mp4` |
| `scene` | Background, effects and people who stay, with every replaced person hidden under a flat grey shape. | Any uncovered frame of a replaced person. | `masked/<window>.mp4` |
| `identity` | Who a new character is: face, hair, clothes, build, drawing style. | A scene, a pose to copy, text, labels. | `sheets/<id>-…` |
| `anchor` | What the picture looks like at one known moment: a frame of the result, repainted. | Any part of a replaced person. Text, a mark or a border the still does not have. | `guides/<shot>-f<frame>-guide.png` |
| `first_pass` | An earlier result whose motion is right and whose look is not. | — | `gen/<window>/<attempt>/output.mp4` |

Sound is not a role. The result always gets the original soundtrack back, and whatever a
model generates is thrown away.

## Strategies: what carries the timing

A model has to learn when things happen from somewhere. Where it learns it from is the
strategy, and it decides what you prepare, what the user is asked to agree to, and what
can go wrong.

| Strategy | Timing and motion come from | The model sees the original people | One request can hold | Read |
| --- | --- | --- | --- | --- |
| `control` | A structure video (depth map). | No. | Several shots, if the card says cuts hold. | [strategies/control.md](strategies/control.md) |
| `edit` | The source footage itself, which the model changes. | Yes. | What the card says; often one continuous stretch. | [strategies/edit.md](strategies/edit.md) |
| `animate` | The source footage as a performance for one character. | Yes, as the performer. | One shot, one performer. | [strategies/animate.md](strategies/animate.md) |
| `keyframes` | The prompt, between a first and a last picture. | No. | One shot. | [strategies/keyframes.md](strategies/keyframes.md) |
| `refine` | A first-pass result. | No. | The first pass's length. | [strategies/refine.md](strategies/refine.md) |

**No strategy is the default.** Choose by what the model can take and by what was measured,
in this order:

1. **What the user named.** A model or a service the user asked for is the choice, with
   its best-evidenced strategy. Say so if that evidence is thin.
2. **What you can reach.** `models.py list` shows every model, channel and strategy with
   its evidence and whether its key or its local runner is there.
3. **Evidence first, then exposure.** Among what you can reach, take the highest evidence
   (`tested` over `reported` over `docs`). Between equals, prefer the strategy where the
   model never sees the original people: what a model sees, it tends to keep.
4. **Fit to the footage.** A structure video carries bodies, camera and cuts well and
   carries lips and fingers badly. An edit carries fine motion and brings the risk that the
   original comes back. A performance transfer handles one person in a steady frame. First
   and last frames carry no timing at all. If the footage needs what the chosen strategy is
   weak at, say it in the confirmation pack rather than discovering it in review.
5. **Anything below `tested` gets a probe** before it carries the job
   ([models.md](models.md#the-probe)).

A project is planned for one model, channel and strategy at a time. To change it mid-job,
record why, plan again, re-check what was made the old way, and get the change agreed
([workflow §7](workflow.md#7-redo-and-refine)).

## Evidence

Every claim in a card carries its evidence, and so does every row of `models.py list`.

| Label | Means | You may |
| --- | --- | --- |
| `tested` | This skill ran it and looked at the frames. | Plan a job on it. |
| `reported` | Another project's write-up says so. | Plan a probe on it. |
| `docs` | The vendor's documentation says so. | Plan a probe on it. |
| `unknown` | Nobody checked. | Treat it as the less convenient answer until probed. |
| `avoid` | Measured to fail. The note says how. | Not use it. |

A strategy on a channel is as good as the weaker of the two. A prompt technique, a demo
video or a key that happens to work is not evidence of a capability. When a job measures
something new, write it into the card ([models.md](models.md#writing-back-what-you-measure)).

## What a script can decide, and what only you can

The scripts are exact about what can be counted. They are blind to pictures.

| A script decides | Only looking decides |
| --- | --- |
| Whether inputs fit the slots and rules, and what to give up first. | Whether an anchor shows the right moment, with the right people on the right side. |
| Frame counts, request length, padding, labels, the price estimate. | Who a figure is. Whether a face is recognisable as the person in the user's picture. |
| Whether a prompt names exactly the inputs that are sent. | Whether the prompt describes the right thing. |
| Whether a request is inside the agreement. | Whether the user would agree, when it is not. |
| Where the picture jumps, freezes or mixes; where a cut landed in an output. | Whether that is a cut, a flash, a dissolve or an effect, and whether it matters. |
| Whether every review ends in a verdict. | Whether the verdict is right. |

When a script and your eyes disagree, the frames win, and the disagreement goes into the
review as a finding.

## Giving things up in order

When a window's inputs do not fit the model, `plan.py fill` reduces them, cheapest loss
first, and records each step in the plan so the confirmation pack can say what was given
up:

1. the scene video, when the videos together are too long or too many;
2. the stills of kept shots (`guides/<shot>-f<frame>-keep.png`);
3. each character's two sheets merged into one picture (`sheets/<id>-sheet.png`);
4. anchors beyond one per replaced shot.

Before those, do by hand what a script cannot judge: a character whose face is never
readable in the window (far away, from behind) needs only the body sheet. After those, the
window is split at a cut. The carrier (`motion` or `source`) and one picture of every
character on screen are never given up: without them the request is a different job.

## What never changes

These hold on every model. They are the reason the method works, and a card cannot
override them.

- The user confirms once, after seeing the faces and before anything is generated, and
  the agreement written from that confirmation is the only authority to send or to spend.
- An input that shows a replaced person goes to a model only when the strategy is built on
  it (`edit`, `animate`), the user agreed to that upload, and every second of the result is
  then checked for the original coming back.
- A request is never stretched or squeezed in time.
- Every shot in which any part of a replaced character appears is replaced.
- A result is judged from frames at full size, next to the user's own picture, and every
  judgement leaves an image and a written pass.
- A paid request is recorded before it is sent and is never sent twice.
