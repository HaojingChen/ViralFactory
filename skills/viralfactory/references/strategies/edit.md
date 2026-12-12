# Strategy `edit`: the model changes the footage itself

The window's own footage goes to the model, and the prompt (with pictures) says which
people become whom. Timing, fine motion, camera and background are all in the footage, so
nothing has to be reconstructed. The price is that the model sees the original people:
what a model sees, it tends to keep.

**Shipped:** Seedance 2.5 (a documented editing task, `docs`), Seedance 2.0 (`docs`),
Runway Aleph 2.0 (`docs`), MiniMax H3 (`reported`: another project's method), Wan 3.0
(**`avoid`**: measured to fail).

None of these was run by this skill. The one measurement it has says the risk is real: on
Wan 3.0, with the raw shot among the reference videos, the original character stayed for
the first 2 s and the source's dissolve was copied. A model with a real editing task may
behave differently; the probe has to show it.

## When it is the better choice

- The model documents editing a supplied video, and your reachable `control` routes are
  weaker or absent.
- The footage depends on fine motion a depth map carries badly: lips, fingers, cloth,
  small props changing hands.
- No depth model is available.

## What the user agrees to

**The original footage is uploaded to the service.** With `control` it never leaves the
machine; here it does, every replaced window of it. The confirmation pack says so in plain
words, and `agreement.json` records `sends_source: true`. If the user agreed to a
`control` job, an `edit` request is outside the agreement.

Check the card's `policy` before planning: some services refuse reference videos that
show a real person's face unless the account holds authorised portrait assets. Live-action
footage or a real person's photo may be refused at input review.

## Inputs

| Role | What you prepare | Notes |
| --- | --- | --- |
| `source` | `windows/<window>.mp4`: the window's shots joined (`conform.py join plan.json --role source`). | The shots as they are: a mark in them comes back in the result. Some services want a hosted address: [adapters.md](../adapters.md#hosted-files-locators). |
| `identity` | Each character's sheets, where the model has a slot for character pictures. | On a model without one (Runway Aleph), identity rides on the anchors. |
| `anchor` | A repainted frame, placed at its time where the model can place one. | Optional where character pictures exist; required where they do not: one per shot at least. |

No depth map and no scene video.

## Windows

- Length follows the input on most editing models: the output is as long as the footage
  sent, and the card gives the range.
- Whether one request holds a cut is rarely documented. Plan one continuous stretch per
  window until a probe shows that cuts survive (`plan.py windows --max-s`, or the card's
  `keeps_cuts`).
- Dissolves: the model may copy the source's dissolve, original people included. Start
  and end windows on clean frames where you can, and expect to rebuild dissolves at
  assembly either way.

## Prompt

Say what is edited and what stays: who becomes whom, by position only, and that camera,
background, lighting, the other people and the timing of every action stay as they are.
Never describe the original person, here least of all: the model is looking at them, and
naming a trait anchors it. Format: the card's `format` →
[prompts.md §5](../prompts.md#5-video-prompts).

## What to check, beyond the usual

The original coming back is this strategy's own failure. It is rarely the whole shot.
Another project's notes on H3 name the places, and they are where to look on any model:

| Look for | Where |
| --- | --- |
| The original's face, hair or outfit, whole or in part. | The first seconds and the last second of every window; the end of a chain of segments. |
| A figure that was never replaced. | Small, distant or half-hidden people; people who enter late. |
| The original returning after a break in the picture. | The frames after a black frame, a flash or a fast pan. |
| Traits that blend rather than replace: the original's eye colour, hat or hair on the new face. | Every likeness row, next to the keep-and-remove list. |
| Text or a mark that is not in the source. | Corners and edges of every window. A mark that is in the source stays. |

Check every second, not samples. Record what you find in the card (`source_leak`).
