# Strategy `control`: a structure video carries the timing

The model is given a video that shows only structure, a depth map, and follows it for
movement, camera, blocking and cuts. Who the people are comes from pictures. The model
never sees the original people, which is why this strategy is the cleanest when a model
supports it: what a model is not shown, it cannot bring back.

**Shipped:** Wan 3.0 (`tested` through an OpenAI-compatible relay), MiniMax H3 (`tested` locally, with pinned
frames), Seedance (`unknown`: the docs describe a reference video for motion, nobody tried
a depth map).

## What it needs from the model

A video input the model treats as a guide for motion rather than as content to show, and
picture inputs for identity. Whether a given model reads a depth map that way is exactly
the kind of fact a card must hold with evidence (`structure_video_drives_motion`). If it
is `unknown`, the probe's first question is: did the output follow the depth map, or did
it show a grey video?

## Inputs

| Role | What you prepare | Notes |
| --- | --- | --- |
| `motion` | `depth/<shot>.mp4` for every generated shot, joined per window. | Never given up. |
| `scene` | Optional: `masked/<shot>.mp4`, the shot with every replaced person under a flat grey shape. | Only where the model has a second video slot and the background needs it. |
| `identity` | Each character's sheets. | Two pictures, or the merged one when room is short. |
| `anchor` | A repainted frame per replaced shot, more where there is room. | Placed at its frame where the model can place a picture; listed and named by second where it cannot. |

## The depth map

Run a monocular *video* depth model (one with temporal consistency) on every shot that
will be generated. Output: grey, near is bright, with the shot's own frame rate, frame
count and size. `conform.py check shots/<shot>.mp4 depth/<shot>.mp4` verifies that.
Per-frame image depth flickers and makes the motion unstable.

### Clean the depth map

A depth map carries outlines. A part of the original character that the new character
does not have (a tail, horns, a hat brim, cat ears, long hair, a wide skirt outside the new
body) comes back as an object or a dark shape behind the new character. Measured on both
tested models.

For each replaced character, list such parts from the keep-and-remove list. In every shot
where one appears, fill its area in the depth map with the depth of what is behind it,
frame by frame, using a segmentation mask or a tracked hand mask grown by a few pixels.
Check the result on a 4 fps sheet. Keep the untouched file as `depth/<shot>-raw.mp4`.

### The scene video (optional)

When the background moves or carries effects an anchor cannot hold (sparks, light trails,
crowds, a camera move revealing new scenery), the model has a second video slot, and you
have a video segmentation model: make `masked/<shot>.mp4`, the shot with every replaced
person, including hats, hair and held props that will change, covered by a flat mid-grey
shape grown by a few pixels. Check the mask at 4 fps: one uncovered frame lets the
original back in. The prompt says the grey shape marks where a character is and is not
the character's look. It is the first thing given up when inputs do not fit.

## Windows and anchors

- Several shots per request where the card's `keeps_cuts` says cuts hold, and how: "with
  pins", "with help" (an anchor per shot and every cut named in the prompt). One shot per
  request where it says they do not.
- The window's length is capped by what the model accepts as reference video, which can
  be shorter than what it can output. `plan.py windows` says which limit applied.
- Every replaced shot has an anchor, and the window's first frame has one. Where frames
  can be placed, place each shot's anchor at the shot's first clean frame: this keeps cuts
  on time and stops a long window from swallowing a short shot.
- Storyboard grids only on a model where `copies_grids` is `false` and `tested`. One
  tested model copies a grid into the video as a collage; on the others nobody looked.

## Prompt

The depth map drives motion, camera and occlusion; it is not an outline to fill. Say that
once, say what each picture is for, map positions to characters, name every cut. Do not
retell the action. Format: the card's `format` → [prompts.md §5](../prompts.md#5-video-prompts).

## What to check, beyond the usual

| Look for | Where | Usual cause |
| --- | --- | --- |
| A dark shape or object behind a new character. | Around the head and hips, every shot. | An original-only outline left in the depth map. |
| A short shot missing, or its content merged into a neighbour. | Compare cuts in the output with the source (`conform.py split` reports them). | A long window, no anchor on that shot, or the cut not named. |
| A cut a few frames late. | 2 frames either side of every cut. | Normal for some models: `split` leaves it between replaced shots and holds a frame next to kept ones. More than that: an anchor is missing, or a short shot sits at a window's edge. |
| Flat, sliding or mis-timed hands, lips, fingers. | Close-ups. | Depth carries large motion, not fine motion. Say so in the pack if the footage depends on it; an `edit` strategy may suit it better. |
| A reference picture's layout or background painted into the scene. | First second, and shots with small figures. | A sheet with a busy background, or a grid. |
