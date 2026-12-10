# Prompt format `runway`: Runway models

Short English text, at most 1000 characters, and **no way to name an input**: the models
take their inputs in fixed places (the video to edit, guidance images at times, a first
frame) and the prompt cannot refer to "image 2". So the prompt describes the change or the
motion, and each input's job is fixed by where it was put.

**Evidence: none of ours.** Drafts from the vendor's documentation and the contract in
[prompts.md](../prompts.md#the-prompt-contract). The first job on any of these is a probe.

## Aleph 2.0, `edit` (docs)

The window's footage is the video to edit. Up to five guidance images are placed at
seconds in it; `plan.py labels` prints "placed at N s" for each. There is no slot for
character pictures: **identity rides on the guidance images**, so each one is a repainted
frame of that moment, and a shot without one has nothing to tell the model who the new
person is. Spend them on the largest faces.

```text
Replace the person 【position】 with the character shown in the guidance frames, and the person 【position】 with the other character shown there. Keep the camera movement, framing, background, lighting, everyone else, and the timing of every action exactly as in the input video. 【Props: what each character holds or wears; delete if none.】 Do not add anyone.
```

With one person replaced: "Replace the person in the frame with the character shown in the
guidance frames." Positions only; never describe the person being replaced.

## Act-Two, `animate`

No text. There is no prompt file; see [strategies/animate.md](../strategies/animate.md).

## Gen-4.5 and Gen-4 Turbo, `keyframes` (docs)

One first frame and a short prompt. The frame shows who and where; the prompt says only
what moves. Use the template in
[strategies/keyframes.md](../strategies/keyframes.md#prompt), in English, well under the
limit: one sentence for the subject's motion, one for the camera.
