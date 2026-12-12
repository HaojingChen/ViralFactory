# Strategy `animate`: the footage is a performance for one character

A performance-transfer model takes a driving video of one performer and one picture of a
character, and makes the character perform it. Some keep the driving video's background
and swap the performer in place ("replacement"); some keep the picture's surroundings
instead. Either way: one performer, one character, one continuous take per request.

**Shipped:** Wan Animate (open weights, replacement mode, `docs`), Runway Act-Two (`docs`).
Neither was run by this skill.

## When it fits

- Shots with one replaced person whose body or face drives the shot.
- Lip, face and body performance matter more than anything else in the frame.

It does not fit a shot with two replaced people (it needs one pass per person, each
keeping the other intact, and the bundled tools of the open model handle one person only),
and it is a poor fit where the camera moves a lot and the model keeps the *picture's*
surroundings.

## What the user agrees to

As with `edit`, **the original footage is uploaded** when the model runs at a service.
The pack says so. A local model sends nothing out.

## Inputs

| Role | What you prepare | Notes |
| --- | --- | --- |
| `source` | `windows/<window>.mp4`, one shot per window. | The driving video, as it is: a mark in it stays in the result. |
| `identity` or `anchor` | **One** picture: who the character is. | Which of the two the card asks for decides what the picture is, below. |

**Read the card's note for which picture.** It differs by model, and it changes what you
make:

- A model that **keeps the driving video's background** and fills the performer's region
  (Wan Animate) wants a clean picture of the character alone: one full figure, front,
  neutral pose, plain background. Make it as `sheets/<id>-sheet.png`: a single figure,
  not a multi-panel sheet. A model that is handed one picture to become a person reads
  four panels as four people.
- A model that **keeps the picture's surroundings** (Act-Two with an image) wants the
  shot itself with the new character in it: the shot's repainted first frame
  (`guides/<shot>-f00000-guide.png`). The surroundings will not move, so it suits a
  locked-off shot, and the face must be visible in that frame and stay in frame.

A large difference in body proportions between the picture and the performer deforms the
result: match the framing and build where you can.

## Windows

One shot per window (`plan.py windows` does this on its own for `animate`). Length follows
the driving video, within the card's range; a shot under the minimum takes in neighbouring
frames or is not a candidate.

## Prompt

Most of these models take no text (`prompt.max_chars` is 0): there is no prompt file, and
everything you would have said has to be in the picture. Where one does take text, keep to
the contract: the performance is in the video, so do not retell it.

## Local preprocessing

An open model run from the command line usually has a preprocessing step that extracts a
skeleton, a face track, a mask and the background from the driving video. Look at what it
produced before generating: a mask that misses a hand or covers a neighbour is the cause
of most bad results, and it costs nothing to check. A tight mask keeps more of the
background and can leak the performer's outline; a loose one frees the character and
repaints more background.

## What to check, beyond the usual

| Look for | Where |
| --- | --- |
| The performer's look carried over with the performance: hair shape, outfit outline, a hat. | The silhouette, every second. |
| The character's proportions bent toward the performer's. | Shoulders, head size, limbs. |
| A seam around the replaced region; background repainted where it should be original. | The mask's edge, against the source frame. |
| Other people in the shot altered. | Anyone near the performer. |
| The background frozen where the source moves (image-driven models). | A strip, original over result. |
