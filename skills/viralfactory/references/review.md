# Reviews

Read this before the first review of a job, and whenever you are about to call something
checked. Every verdict is backed by an image saved in `review/`. Open images at full
size; a thumbnail only tells you where to look.

Contents: [Review passes](#review-passes) · [Two severity levels](#two-severity-levels) ·
[Who is this?](#who-is-this) · [Anchor review](#anchor-review) · [Video QC](#video-qc) ·
[The exported file](#the-exported-file) · [Redo or refine?](#redo-or-refine)

## Review passes

Write every review as numbered passes in one Markdown file per subject: `review/sheets.md`,
`review/guides/<shot>.md`, `review/probe.md`, `review/<shot>.md` (or `review/<window>.md`
for a window's shots together, naming each shot), `review/cross-shot.md`, `review/final.md`.
Append a pass for each real round; never rewrite an earlier one.

```markdown
# shot-03 QC

## Pass 01 · attempt w02/a1

![motion strip](shot-03/strip-a1.jpg)

### Findings
- [必须修] 2.5 s: the blue character's left hand is still the original's sleeve (crop below).

### Changes
- Redo from 2.0 s with a new anchor at 2.5 s (attempt w02/a2).

### Result
redo
```

- **Findings:** only what you can point at in a saved image, with the time or frame. No
  taste notes. A clean pass says `none`. Each finding starts with `[必须修]` (must fix) or
  `[记录]` (log only). Keep what the image shows apart from what you think caused it: write
  a cause as your reading ("likely because the hat brim is still in the depth map"). When
  the saved images cannot answer a question (motion blur or a ghost?), write it as unknown
  and make the view that would settle it before you act on it.
- **Changes:** the concrete change made because of the findings, or `none`.
- **Result:** the first line is one of `pass`, `redo`, `refine`, `fail`,
  `accepted-with-issues`. Use `accepted-with-issues` when only log-only findings remain.
  `check_project.py` and the replay page read this line.
- Embed images with paths relative to the review file.
- If the same problem survives two fixes, your diagnosis is wrong. Look at the frames
  again and change your assumption about which input caused it, not the wording of the
  prompt.

## Two severity levels

Sort every finding about a generated video, or about the final file, into one of two
levels. The question is: would an ordinary viewer notice it while watching once at normal
speed?

**Must fix (`必须修`).** These stop the shot:
- The new character is not recognisable as the person in the user's picture, or is the
  wrong person. Likeness is always this level.
- The original character is clearly back: a readable face, hair, a whole outfit or body,
  or any part of it that stays on screen long enough to register.
- Left and right are swapped, or the wrong person performs an action or holds the story
  prop.
- A shot is missing or swallowed, a cut lands visibly wrong, the picture freezes, or a
  seam visibly jumps.
- An extra person appears, or a body or face breaks badly (melting, extra limbs).
- Motion is clearly out of sync with the original sound (lips, beats, hits).

**Log only (`记录`).** Write these down with the image, then move on. No paid redo:
- Small leftovers a viewer is unlikely to catch: a tail tip behind someone, a fragment of
  a hair ornament, a few frames at the frame edge, a tiny distant figure.
- Small differences in motion and timing: an action a few frames early or late, a hand a
  little higher, an effect arriving slightly early, a weaker push-in.
- Small differences in background, lighting or colour that keep the scene readable.

A free local fix (a quick touch-up of a small leftover of the original character, or an
original frame where no replaced character is visible) is fine for a log-only item when it
takes minutes. The final report lists every log-only item, so the user can promote one.
When unsure, view the stretch at playback size (a 4 fps sheet, not a full-size crop) and
judge by what is noticeable there. The user can move the bar either way at any time; what
they say outranks this list.

## Who is this?

Every likeness check comes down to this question, asked of a frame at full size next to
the user's own picture.

- "Short hair and glasses" is not an answer. Someone who knows the person or character
  would have to name them from this frame, at the size the face appears.
- Compare with the user's picture first and with the sheet second, and use the sheet that
  was really sent in that request, not a later version.
- Tell figures apart by design: ornaments, accessories, the cut of hair and clothes.
  Colour and rendering shift with light and scene, and two characters in one video often
  share a palette. Compare against every character in the video, those that stay included.
- With subagents, have one that did not make the picture answer blind: give it the frame,
  the cast pictures and a still of the original, and ask who this is and what of the
  original is left.
- Never call a recast good from a thumbnail.

## Anchor review

One image per anchor: original still | repaint | user's picture | sheets (`frames.py pair`).
Answer every item and record the round as a pass in `review/guides/<shot>.md`, with the
pair images and crops.

- **Mapping:** each original person became the right new character; left and right match
  the original; nobody was swapped. The positions written in the prompt are correct and
  not mirrored.
- **Complete replacement:** no part of an original person remains: face, hair, limbs,
  clothes, accessories, bare skin. Check the frame edges and half-hidden areas.
- **Head count:** the same number of people as the original; nobody added or missing; no
  background extra turned into a new character.
- **Identity:** [who is this?](#who-is-this) The face matches the sheet; clothes follow the
  wardrobe table; every "must show" item is visible and uncovered; no "must go" item of
  the original is there (headwear, eye colour or glow, ornaments, the original's fixed
  expression).
- **Pose:** stance, limbs, hands, head direction, gaze and eye openness match the
  original. Contact points (a hand on a prop, on another person) are right.
- **Props:** story props are in the right hand or place and match the continuity list.
- **Scene:** background, lighting, composition, framing, occlusion and the people's size
  in frame match the original; nothing added or lost.
- **Nothing added:** no text, subtitle, label, border or mark that the still does not
  have; not a mix of two shots.

On failure, fix the filled-in fields and generate again (at most 3 times), then try a
neighbouring frame.

## Video QC

`conform.py split` has already fitted each shot. Check the frame count first, then:

- **Likeness, every second:** `frames.py likeness` rows (result | user's picture | sheet),
  plus rows at the largest face and at every head turn. For each row:
  [who is this?](#who-is-this) A row that shows the original character or a stranger fails
  the shot.
- **Face:** full-size face crops from at least three frames per shot (largest face, a
  profile, smallest face) next to the sheet (`frames.py grab` + `frames.py pair`).
- **Motion:** an original-over-result strip, at most 0.5 s apart
  (`frames.py strip ORIGINAL RESULT --every 0.5`). For each pair: who performs the action,
  positions and occlusion, who holds what, and when. "The action happens" is not enough:
  the right person, place and time.
- **Leftovers and props:** at least 4 frames per second (`frames.py sheet --fps 4`). Any
  remaining part of an original person, props against the continuity list, extra people,
  and layout or background from a reference picture painted into the frame.
- **Cuts:** 2 frames either side of every cut `conform.py split` found, at full size; any
  jump it reported that the source does not have.
- **What the strategy tends to get wrong:** the table at the end of its page
  ([control](strategies/control.md), [edit](strategies/edit.md),
  [animate](strategies/animate.md), [keyframes](strategies/keyframes.md),
  [refine](strategies/refine.md)).

**Across shots.** Per character, one full-size face crop per shot in a row next to the
sheet. Face shape, eye colour, hair, accessories and clothes stay the same.

## The exported file

Check the exported file, not only its parts:

- Every frame `audit.py final` flagged, with its neighbours, at full size: a finding for
  each in `review/final.md`.
- Contact sheets at 4 fps or more and at least 640 px wide
  (`frames.py sheet final.mp4 --fps 4 --width 640`), and 2 frames either side of every cut
  at full size. Continuity of people, clothes and props across cuts; motion against the
  original sound; no original person left; no extra person.
- Every rebuilt dissolve (`final.assembly.json` lists them): the frame a kept shot is held
  on shows nothing of the other shot, and no original character shows through the mix.
- Every original frame used in the final video, frame by frame at full size. Any part of a
  replaced character there is a finding: clearly visible is must fix (replace that
  stretch); tiny, distant or reflected and gone within a few frames is log only.

Say what you did. "Checked 4 fps sheets and every flagged frame" is a statement about
frames; "watched" is not something you can do.

## Redo or refine?

Only for must-fix findings.

- Appearance only (face, original features or make-up remaining, wrong clothes or
  accessories) → refine, where the model has that strategy
  ([strategies/refine.md](strategies/refine.md)); otherwise redo with the cause fixed
  upstream.
- Anything else (motion, position, timing, occlusion, leftovers, body shape, extra people)
  → redo ([workflow §7](workflow.md#7-redo-and-refine)).
- Both → redo first, refine if the look still fails.
