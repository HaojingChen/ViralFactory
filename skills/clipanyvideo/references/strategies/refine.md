# Strategy `refine`: fix the look of a first pass

A model with a `refine` strategy takes a finished result back in, with the character
pictures, and changes only how the people look. Motion, camera, timing and background are
already in the first pass and stay.

**Shipped:** Wan 3.0 (`tested` through an OpenAI-compatible relay; `docs` on the official API).

## When

Only for a shot whose sole must-fix problem is appearance: the face does not match the
sheet, features or make-up of the original remain, clothes or accessories are clearly
wrong. Everything else is a redo ([workflow §7](../workflow.md#7-redo-and-refine)): motion,
position, timing, occlusion, the original person still there, an extra person. With both
kinds of problem, redo first and refine if the look still fails.

Refinement keeps the first pass's outlines, so it cannot fix a body shape that is already
wrong.

## Inputs

| Role | What |
| --- | --- |
| `first_pass` | The attempt's `output.mp4`, as it came back. |
| `identity` | Each character's sheets. |
| `motion` | Only when occlusion breaks after a refinement: the depth map, for who is in front. |

No source footage and no anchors: they bring the original look back.

```bash
python3 scripts/run.py prepare w03 a2 --refine gen/w03/a1/output.mp4 --prompt prompts/video/w03-refine.md
python3 scripts/run.py submit w03/a2
```

Add `--with-motion` to send the depth map too. A refinement is a paid request like any
other: it is checked against the agreement and comes out of the reserve. Keep the first
pass's length and size, compare the two results at full size, and use the better one.

## Prompt

Write it to `prompts/video/<window>-refine.md`. The template below is in Wan's format and
is the one that ran; on another model keep its lines and change the labels. Fill the
labels from what `run.py prepare` lists for the request, and open the prompt with one line
that ties the template's names to them: 「视频1是 @初版视频；图1、图2是【角色A】的 @头部设定图A 和 @四视图A；图3、图4是【角色B】的 @头部设定图B 和 @四视图B。」 /
"Video 1 is @first-pass; images 1 and 2 are 【Character A】's @head-sheet-A and @turnaround-A; …"

中文（已实测）:

```text
编辑 @初版视频。保持 @初版视频 的镜头运动、构图、景别、背景、光线、人物站位、动作轨迹、前后遮挡和每一帧的时间节奏不变，只修正人物的外观。
@初版视频 中画面【位置】的人物对应 @头部设定图A 和 @四视图A；画面【位置】的人物对应 @头部设定图B 和 @四视图B。
【角色特征】【角色A】：【3–5 个脸部特征，以及 2–3 个服装和标志性特征要点】；【角色B】：【同上】。
每个人物的脸型、眉眼形状、瞳色、鼻形、唇形和五官比例以对应 @头部设定图 为准，正脸、3/4侧脸、侧脸和低头分别参照其中相同角度的视图；转头、眨眼、张嘴和微笑的时机与幅度保持 @初版视频 不变。
发型、发饰、服装结构和身体比例以对应 @四视图 为准，修正 @初版视频 中走形、变胖、变矮或细节丢失的部分。
人物的线条与上色保持 @四视图 的画风。背景和场景保持 @初版视频 原样，不新增人物、道具或文字。
```

English:

```text
Edit @first-pass. Keep the camera movement, composition, framing, background, lighting, positions, motion paths, occlusion and the timing of every frame of @first-pass unchanged; fix only the people's appearance.
In @first-pass, the person 【position】 corresponds to @head-sheet-A and @turnaround-A; the person 【position】 corresponds to @head-sheet-B and @turnaround-B.
[Features] 【Character A】: 【3-5 face features and 2-3 clothing or signature points】; 【Character B】: 【same】.
Each person's face shape, eyes and brows, eye colour, nose, lips and proportions follow the matching @head-sheet, using the view with the same angle for front, 3/4, profile and looking down; keep the timing and size of head turns, blinks, mouth movement and smiles from @first-pass.
Hairstyle, hair accessories, clothing structure and body proportions follow the matching @turnaround; fix anything in @first-pass that is distorted, heavier, shorter or missing detail.
Line work and colouring follow the style of @turnaround. Background and scene stay exactly as in @first-pass; add no people, props or text.
```

If occlusion breaks after refinement, add the depth map as the second video and append:
「视频2是与视频1时间对齐的灰度深度图，只用于前后遮挡。」 / "Video 2 is a grayscale depth map
time-aligned with video 1, used only for occlusion."

## Check

The same per-shot checks as any result ([review.md](../review.md#video-qc)), plus a
full-size face crop before and after for every refined shot. Look for what a second pass
can break: timing of blinks and mouth, hands in front of the body, small props.
