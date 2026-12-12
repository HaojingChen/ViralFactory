# Troubleshooting

Read this when a result is wrong and before you change anything. Find the row, check
that its cause is really yours by looking at the frames and at what was sent
(`gen/<window>/<attempt>/wire.json`), then fix the cause at the earliest step that
produced it.

Each row says where it was seen. "General" means it follows from how the method works and
holds on any model. A model's name means it was measured there and may or may not hold
elsewhere: a rule learned from one failure has the scope of that failure.

Contents: [The original comes back](#the-original-comes-back) · [Shots and cuts](#shots-and-cuts) ·
[Identity](#identity) · [Motion and timing](#motion-and-timing) · [Assembly](#assembly) ·
[Requests and money](#requests-and-money) · [Environment](#environment)

## The original comes back

| Symptom | Usual cause | Fix | Seen on |
| --- | --- | --- | --- |
| The original character for the first seconds of a shot, or the whole shot. | The model was shown the original: the source footage among the inputs. | On a `control` plan the source is never an input. On an `edit` plan this is the strategy's own risk: more anchors, shorter windows, or another strategy. | Wan 3.0: raw shot as a reference video kept the original for 2 s and copied the dissolve. |
| The original in one shot only, the rest fine. | An anchor or placed frame that still shows an original character, often on a kept shot. | Never place a still with an original character in it. Repaint or drop it. | H3, local: 141-shot film. |
| A dark shape or an object behind the new character (a tail, a sleeve, a brim). | An outline only the original has is still in the depth map. | Paint it out of the depth map ([control](strategies/control.md#clean-the-depth-map)). | Wan 3.0 and H3. |
| The original's hat, eye colour or hair on the new face. | The trait was named in a prompt (also as a negative), or is in an anchor. | Remove the words; check the anchor against the keep-and-remove list. | General. |
| The original shows through a kept shot near a transition. | A dissolve was not rebuilt, or its `mix` range is too short. | [workflow §8.1](workflow.md#81-dissolves-and-fades): widen `mix`, or set `hold_from` / `hold_to` to a clean frame. | 141-shot film: the held frame had to move one frame earlier. |
| A replaced character inside a kept shot: an overlay, a silhouette, a reflection. | The shot was listed as kept from a small thumbnail. | Make it a replaced shot. Look at every kept shot at full size before generating. | 141-shot film: three shots, found only after the first assembly. |
| One uncovered frame of the original in the background. | The scene video's mask missed a frame. | Check the mask at 4 fps; regenerate the mask. | General. |
| A watermark, subtitle or label in the result that the source does not have. | A repaint or a sheet added it, and the model copied it. | Make that picture again without it. A mark that is in the source stays: ViralFactory does not remove marks ([workflow §1](workflow.md#1-shots)). | Wan 3.0 and H3. |

## Shots and cuts

| Symptom | Usual cause | Fix | Seen on |
| --- | --- | --- | --- |
| Detection finds far fewer shots than you can see. | Dissolves, dark frames and fast montage hide cuts from a single threshold. | Lower `--threshold`, then take the boundaries from the audit strips and write them into `shots.json` by hand. | A film's opening: 2 of 6 shots found at the default 0.3. |
| A short shot is missing or merged into its neighbour. | A long window; no anchor on that shot; the cut not named in the prompt. | An anchor per shot, placed at its frame where the model can; a line per cut; then a new seed; then split the window. | Wan 3.0 (long windows). H3: one unplaced 12-frame shot, fixed by a new seed. |
| Cuts land 1–3 frames late. | Normal on some models. | Nothing: `conform.py split` leaves it between replaced shots and holds a frame next to kept ones. Look at the frames either side. | H3, local. |
| The last shot of a window is squeezed. | A short shot at the end of a request. | `plan.py windows` avoids it, or takes a kept neighbour in as a buffer; where its notes still name a short shot at an edge, pin it and check that cut first. | H3: 9 of 15 frames, 4 of 8; whole film: three windows ending on 7–15-frame shots before the planner chose boundaries together. |
| An extra cut inside a shot, back to an earlier picture. | The model reused an earlier anchor. | A new seed; or take that shot from another attempt (`conform.py split … --only <shot>`). | H3: twice in 22 windows. |
| A hard cut where the source dissolves. | Models answer a dissolve with a cut. | Rebuild the dissolve at assembly; do not ask for it in the prompt. | H3. Expect it anywhere. |
| A dissolve where the source cuts. | The model softened a cut. | If visible: a new seed, or set the cut by hand (`--cut`) so the soft frames fall to the holds. | H3: three times in 22 windows. |
| `conform.py split` put a cut on a flash or an in-between frame. | The nearest big change was not the cut. | `--cut <shot>=<output frame>`. Frames on both sides must be different shots, and the earlier scene must not return. | General. |
| A shot frozen on one frame for most of its length, next to a black or flash insert. | Before 2026-12-06 `split` matched each cut on its own, so a cut could take the next one's jump. | Split again with the current script (it matches all cuts in order); if it still happens, `--cut <shot>=<output frame>`. | Whole film on H3: five windows needed hand cuts. |
| The look and position jump in the middle of one drawing. | One drawing was split into two shots. | Merge them in `shots.json` (`same_drawing` in the cut audit). | General. |
| People from the next shot in the last frames of this one. | A boundary a few frames off the jump. | Move the boundary onto the jump and split again. | General. |
| A window opens dark or on a wrong picture. | No anchor at the window's first frame. | Place one at frame 0; then a new seed. | H3: once. |

## Identity

| Symptom | Usual cause | Fix | Seen on |
| --- | --- | --- | --- |
| "Someone with glasses and short hair", not the person. | Identity was lost in the sheet, and everything after copied it. | Go back to the sheet: real proportions, own hair, calm face. Then the anchors, then the video. | General. |
| Right in close-ups, a stranger when small or dark. | No anchor where the face is small; or the anchor itself does not read. | A closer or brighter anchor of that moment. | General. |
| The face drifts over a shot or at a shot's start. | A weak anchor at that point; chance. | Check the anchor; a new seed where seeds are known to matter. | H3: one shot start, fixed by a new seed. |
| An expression frozen through the whole video. | The sheet's front face is laughing or exaggerated. | Remake the sheet with a calm face. | General. |
| Left and right swapped. | Positions in the prompt are mirrored, or the anchor is. | Fix the positions; check the anchor's mapping. | General. |
| A figure recast as the wrong character, or one who should have stayed. | Figures were told apart by colour; or a decision in `review/prep.md` was not followed. | Identify by design details; follow the written decision; ask the user when unsure. Casting is the user's. | 141-shot film: one background figure. |
| A reference sheet's panels or background appear in the picture. | A storyboard grid, or a sheet with a busy background. | No grids unless tested safe on this model; plain backgrounds. | H3: grids copied as collages. |
| The same problem after two fixes. | The diagnosis is wrong. | Change the assumption about which input caused it, not the prompt's wording. | General. |

## Motion and timing

| Symptom | Usual cause | Fix | Seen on |
| --- | --- | --- | --- |
| Motion ends early, or actions start at the wrong pose. | A short piece padded to the minimum, or pieces spliced together. | One continuous window, widened to neighbouring shots; pad only as a last resort, with the sentence that says so. | Wan 3.0. |
| Everything a little fast or slow; sound out of step. | A clip was stretched to a frame count. | Never retime. `conform.py` only picks and holds frames. | General. |
| Fingers, lips or cloth slide or lag. | A depth map carries large motion, not fine motion. | Log it, or say it in the pack; an `edit` or `animate` route if one is reachable. | General. |
| A pinned shot of a few frames barely moves. | The placed frame holds it. | Usually log only. | H3: shots under about 0.5 s. |
| Fast motion blurred on long windows. | Aggressive sparse attention. | Keep the workflow's defaults. | H3, local. |
| Timing differs in kind from the original. | `keyframes`: nothing carries the timing. | A last-frame anchor; say when the action completes; or another strategy. | General. |

## Assembly

| Symptom | Usual cause | Fix | Seen on |
| --- | --- | --- | --- |
| `assemble.py` stops on a frame count. | A clip was not made by `conform.py`, or the shot list changed after the split. | Split again. Do not pad by hand. | General. |
| A kept shot freezes for a few frames before a dissolve. | The `mix` range is too long: movement was measured as mix. | Shorten `mix` to the frames that really show two pictures. | 141-shot film. |
| A cut turned into a cross-fade. | A doubtful transition was applied without a look. | Give it `"skip"` with the reason. Undecided entries are written skipped for this reason. | General. |
| The audit flags many single repeated frames. | The model's frame rate converted to the source's (24 to 30). | Nothing; note it in `review/final.md`. | H3 on a 30 fps source. |
| The audit is quiet and the film is still wrong. | Numbers only point. | The 4 fps sheets, every cut, every rebuilt dissolve, every original frame. | General. |

## Requests and money

| Symptom | Usual cause | Fix | Seen on |
| --- | --- | --- | --- |
| `OUTSIDE` from the agreement check. | The request differs from what the user confirmed. | Do not send it and do not work around it. Tell the user what changed and wait. | General. |
| `SUBMIT-UNKNOWN`. | The call went out and no answer came back. | [adapters.md](adapters.md#when-no-answer-comes-back). Never a new attempt around it. | OpenAI-compatible relays: create calls can take minutes. |
| A 4xx naming a parameter. | The channel refuses something the model takes. | Put it in the channel's `refuses` (your project's card copy) and prepare again. | The relay we used: seed, audio, adaptive ratio. |
| A refusal about a face or a real person. | The service's policy. | Not a prompt problem. Tell the user; another service or a local model. | From vendors' documentation. |
| Balance errors while under the cap. | The service holds a deposit per request until it settles. | Fewer at a time, or more balance. | Relays: a deposit of a few times the estimate held per request. |
| The charge is not the estimate. | Input videos are billed, each rounded up; or the price changed. | `run.py settle`; correct the price in the project's overrides; re-estimate before sending more. | A relay that bills input videos: 4 s out + 4 s depth settled as 8 s. |
| The result link is dead. | Links expire in hours. | `run.py` downloads at once; `run.py collect` soon after, not the next day. | From vendors' documentation. |
| The service says the video must be a URL. | That channel fetches files by address. | [adapters.md](adapters.md#hosted-files-locators). | Ark, DashScope (documentation). |
| The inputs do not fit. | More pictures or seconds than the model takes. | `plan.py fill` reduces in order; then split the window. | General. |

## Environment

| Symptom | Usual cause | Fix | Seen on |
| --- | --- | --- | --- |
| The first local request takes far longer than the rest. | Loading the model. | Expected; keep the server running between requests. | H3, local: about 5 minutes. |
| "The history lists no video" from the ComfyUI adapter. | The result node saves where the history does not report. | Set `COMFYUI_OUTPUT_DIR`. | ComfyUI. |
| A waiting loop never ends. | `pgrep -f pattern` matches the loop itself. | `pgrep -f '[p]attern'`, or wait on a PID. | A shell fact. |
| A long wait dies with the session. | It ran attached. | Run it detached, and let `run.py wait` pick up. | General. |
| Depth flickers frame to frame. | A per-image depth model. | A video depth model with temporal consistency. | General. |
