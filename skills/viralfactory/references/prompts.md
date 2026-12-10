# Prompts

Read this before writing any prompt: for a sheet, for an anchor, or for a video request.

Contents: [The prompt contract](#the-prompt-contract) · [3 Character sheets](#3-character-sheets) ·
[4 Anchor repaint](#4-anchor-repaint) · [5 Video prompts](#5-video-prompts)

Fill only the `【…】` fields of a template. The anchor template (§4) and the video
templates (§5) are used word for word: what they leave out is left out on purpose. The
Chinese versions of §3 and §4 are the ones that were run; use the English versions with an
image model that does better in English.

Labels such as `@四视图` / `@turnaround` in the image templates are names for the inputs.
Keep them, and make sure the `【素材用途】` / `[Inputs]` lines map each name to the picture
number the image model really receives, in upload order.

## The prompt contract

These hold for every video model and every format. A format document applies them to one
model's way of writing; it cannot waive them.

1. **Name every input once, by the label the plan gives it, and say its one job.**
   `plan.py labels <window>` prints each input with the exact label this model's prompt
   uses, in the order sent. `plan.py check` fails a prompt that names an input that is not
   sent or leaves a sent one unnamed. Never mix two inputs' jobs in one sentence. An input
   the model cannot name (a frame placed at a position, a model with no labels) is
   described by what it is: "the pinned keyframes", "the guidance frames".
2. **Never describe the original people.** Not their hair, clothes, skin, gender,
   identity or what they do. Say who is replaced by position only: left, right, centre,
   foreground, background, with start and end positions when someone crosses the frame.
   With one person replaced, "the person in the frame" is enough. Whatever you name about
   the original tends to stay, and a negative ("do not keep the white shirt") names it
   just the same.
3. **Describe the new character only where the format needs a subject, and positively.**
   Their look is in the pictures. A free-text format does not repeat it in words. A format
   with subject definitions describes the new character's own look ("head uncovered, hair
   as in the sheet") and points at the picture.
4. **Do not narrate what an input already carries.** With a structure video, an edited
   source, a performance or a first pass, the motion and timing are in that input: the
   prompt says so and does not retell the action. **Where no input carries motion**
   (`keyframes`), the prompt is the only carrier: describe the movement and its timing
   plainly, of bodies and camera, still without describing the original people.
5. **Name every cut** in a window of several shots: its time from the window's start and
   who is where in the shot that follows. This is how a long window keeps a short shot.
6. **Times count from the window's start**, in the notation the format uses (seconds, or
   `00:01.033`). `plan.py labels` prints each shot's times.
7. **State props and costume state** where the continuity list has one for these shots.
8. **Stay inside the model's limits**: the card's `prompt.max_chars` and languages. A
   model that takes no text gets no prompt file.
9. **When a carrier was padded to the model's minimum**, add the one sentence
   「原镜头的动作在前 X 秒内按原速完成，之后保持结束姿势。」 / "The original action completes at
   original speed within the first X seconds, then holds the final pose."
10. **Nothing else.** No added paragraphs, no style adjectives the pictures already show,
    no quality boilerplate. Never ask a character to follow a depth silhouette, and never
    ask for the original's drawing style, line work or colouring.

For a real person, sheet and anchor prompts add: 「脸部保持真人比例和五官，半写实画法，只在线条、明暗和配色上贴近视频画风。」 /
"Keep the face's real proportions and features, semi-realistic; only line work, shading and
palette move toward the video's style." The outfit comes from the wardrobe table, not from
the original character.

## 3. Character sheets

These are the tested layouts: a turnaround with a face panel, and a head sheet from four
angles. They work with any image model that edits from several reference pictures. Another
layout is fine when your image model draws it more reliably; what must hold is in
[workflow §3](workflow.md#3-character-sheets).

### 3.1 Turnaround

Inputs: @视频画风帧 / @style-frames (2–3 stills from the video), @全身照片 / @full-body, @脸部特写照片 / @face-closeup.

中文（已实测）:

```text
同一人物四联角色设定图，1x4非等宽排版。第1格为2:3竖幅人像，宽度明显大于后3格；第2至第4格等宽排列。使用中性灰纯色背景，无文字、无标注。
画风轻度参考 @视频画风帧：只借鉴其色调、阴影明暗方式和线条粗细，让角色与视频画面协调。角色的脸型、五官、瞳色、发型、发饰、服装设计、配色和身体比例保持 @全身照片 和 @脸部特写照片 原样，不改变角色设计。@视频画风帧 中的原有角色不作为任何外形参考。
第1格：正面脸部大特写，2:3竖幅，直视镜头；裁切至锁骨位置，脸部占画面主要面积。
第2格：全身正面视图， A - POSE ，正面面对镜头；头部完全裁出画面，禁止出现脸部。
第3格：全身3/4前侧视图， A - POSE ，身体转向约45度；头部完全裁出画面，禁止出现脸部。
第4格：全身背面视图， A - POSE ，完整保留头部至脚部；人物背对镜头
正面大特写的脸部特征与后三格人物保持一致，构图干净、比例准确。
发型、服装和身体比例参考 @全身照片，脸型和五官参考 @脸部特写照片；表情为平静或轻微微笑，即使 @脸部特写照片 是大笑或其他夸张表情，也不沿用其表情。
```

English:

```text
Four-panel character sheet of one character, 1x4 layout with unequal widths. Panel 1 is a 2:3 portrait, clearly wider than the other three; panels 2-4 are equal width. Plain neutral grey background, no text, no labels.
Lightly follow the art style of @style-frames: borrow only their palette, shading and line weight so the character fits the video. Keep the face shape, features, eye colour, hairstyle, hair accessories, clothing design, colours and body proportions exactly as in @full-body and @face-closeup; do not change the character design. The original characters in @style-frames are not a reference for anything.
Panel 1: front face close-up, 2:3 portrait, looking at the camera; cropped at the collarbones, the face fills most of the panel.
Panel 2: full body, front view, A-pose, facing the camera; the head is fully cropped out of frame, no face.
Panel 3: full body, 3/4 front view, A-pose, body turned about 45 degrees; the head is fully cropped out of frame, no face.
Panel 4: full body, back view, A-pose, head to feet fully visible; the character faces away.
The face in panel 1 matches the character in the other panels; clean composition, accurate proportions.
Hairstyle, clothing and body proportions follow @full-body; face shape and features follow @face-closeup. Calm or slightly smiling expression, even if @face-closeup is laughing or exaggerated.
```

When the wardrobe table gives an outfit other than the one in @全身照片 / @full-body, replace
the clothing part with that outfit in a few words (「服装：白衬衫，深海军蓝休闲外套」) and make one
turnaround per outfit.

### 3.2 Head sheet

Inputs: @脸部特写照片 / @face-closeup and @四视图 / @turnaround. Replace the three angle fields
with the most frequent, most different head angles of this video
([workflow §2.3](workflow.md#23-head-angles)).

中文（已实测）:

```text
同一人物头部多角度设定图，1x4等宽排版，每格为2:3竖幅头肩像，裁切至锁骨位置，头部大小在四格中一致。使用中性灰纯色背景，无文字、无标注。
画风与 @四视图 完全一致。
第1格：正面，直视镜头。
第2格：【视频角度1，默认：3/4侧面，头部向右转约45度】。
第3格：【视频角度2，默认：正侧面，头部向右转90度】。
第4格：【视频角度3，默认：正面微低头约20度，视线向下】。
四格均为平静或轻微微笑的表情，嘴唇自然闭合，不使用大笑、张大嘴等夸张表情。
四格的脸型、眉眼形状、瞳色、鼻形、唇形、五官比例、发型和发饰完全一致，并与 @四视图 第1格的正脸特写保持一致。
脸型、五官参考 @脸部特写照片，发型和发饰参考 @四视图。
```

English:

```text
Multi-angle head sheet of one character, 1x4 equal panels, each a 2:3 head-and-shoulders portrait cropped at the collarbones, same head size in all four. Plain neutral grey background, no text, no labels.
Art style exactly as @turnaround.
Panel 1: front, looking at the camera.
Panel 2: 【video angle 1; default: 3/4 view, head turned about 45 degrees to the right】.
Panel 3: 【video angle 2; default: profile, head turned 90 degrees to the right】.
Panel 4: 【video angle 3; default: front, head tilted down about 20 degrees, eyes down】.
Calm or slightly smiling expression in all four, lips naturally closed; no laughing or wide-open mouth.
Face shape, eyes and brows, eye colour, nose, lips, proportions, hairstyle and hair accessories are identical in all four panels and match the front face in panel 1 of @turnaround.
Face shape and features follow @face-closeup; hairstyle and hair accessories follow @turnaround.
```

## 4. Anchor repaint

Inputs: the still (picture 1), then the head sheet and turnaround of each character in it.
One character: delete the 角色B parts. Three: add 角色C and renumber. With a merged sheet,
write 「图2是【角色A】的设定图，左为 @头部设定图，右为 @四视图」 / "Picture 2 is 【Character A】's
sheet: @head-sheet on the left, @turnaround on the right".

中文（已实测）:

```text
将 @单帧图片 中的人物严格替换为设定图中的角色。背景、光线和构图保持 @单帧图片 原样，人物姿势参考 @单帧图片，脸和身材严格参考设定图。
【素材用途】
图1是 @单帧图片：提供背景、场景、光线、构图，以及人物的站位、姿势、手的位置、头部朝向、视线、表情和前后遮挡。人物的脸型、五官和其他外观不参考图1。
图2、图3是【角色A】的 @头部设定图 和 @四视图；图4、图5是【角色B】的 @头部设定图 和 @四视图：必须严格参考。脸以 @头部设定图 中角度相同的视图为准，发型、服装、身材和身高比例以 @四视图 为准，画风以这两张图为准。
【对应关系】画面【位置】的人物替换为【角色A】，画面【位置】的人物替换为【角色B】。露出的局部（肢体、背影等）也属于对应角色，同样替换。
【角色特征】【角色A】：【3–5 个脸部特征，以及 2–3 个服装和标志性特征要点，只写特征词】；【角色B】：【同上】。
【身份】【角色A】的【保留与去除清单中“必须露出”的特征，正面写法，如“头部无遮挡，发型、发际线和眼镜同头部设定图”】；【角色B】：【同上】。
【道具状态】【按道具连续性清单写明本帧中各角色持有或佩戴的剧情道具及位置；没有则删去此行】
画面中不得残留被替换人物的任何部分，也不得新增人物。
```

English:

```text
Strictly replace the people in @still with the characters from the sheets. Keep the background, lighting and composition of @still unchanged; take the poses from @still; follow the sheets strictly for faces and bodies.
[Inputs]
Image 1 is @still: it provides the background, scene, lighting and composition, and each person's position, pose, hand placement, head direction, gaze, expression and occlusion. The people's face shape, features and any other appearance do not come from image 1.
Images 2 and 3 are the @head-sheet and @turnaround of 【Character A】; images 4 and 5 are the @head-sheet and @turnaround of 【Character B】. Follow them strictly: the face follows the view of @head-sheet with the same angle; hair, clothes, build and height follow @turnaround; the art style follows both sheets.
[Mapping] The person 【position】 in the frame becomes 【Character A】; the person 【position】 becomes 【Character B】. Visible parts (limbs, a back) belong to the same character and are replaced too.
[Features] 【Character A】: 【3-5 face features and 2-3 clothing or signature points, keywords only】; 【Character B】: 【same】.
[Identity] 【Character A】: 【the "must show" items of the keep-and-remove list, written positively, e.g. "head uncovered; hairstyle, hairline and glasses as in the head sheet"】; 【Character B】: 【same】.
[Props] 【story props each character holds or wears in this frame and where, from the continuity list; delete this line if none】
No part of the replaced people may remain, and no person may be added.
```

## 5. Video prompts

The strategy in the card names a `format`. Use that format's document:

| `format` | Document | Run by this skill |
| --- | --- | --- |
| `wan` | [formats/wan.md](formats/wan.md) | Yes: `control` and `refine` through an OpenAI-compatible relay, Chinese template. |
| `h3` | [formats/h3.md](formats/h3.md) | Yes: `control` on the local channel, with pinned frames. |
| `seedance` | [formats/seedance.md](formats/seedance.md) | No: a draft from the vendor's guide. |
| `runway` | [formats/runway.md](formats/runway.md) | No: a draft from the vendor's guide. |
| `none` | The model takes no text. | — |

What changes with the strategy (which inputs exist, what the prompt must and must not
say about motion) is on the strategy's page: [control](strategies/control.md),
[edit](strategies/edit.md), [animate](strategies/animate.md),
[keyframes](strategies/keyframes.md), [refine](strategies/refine.md).

**A format without a document.** Start from the vendor's own prompt guide: how it refers
to an input, whether it wants free text or named sections, what length it reads. Then
write the template so that each rule of the contract has a place in it: one line per
input with its job; one line per replaced person with a position and a character; one
line per cut with its time; a props line. Keep it as short as the vendor's own examples.
Save it as `references/formats/<name>.md`, mark it as a draft, and let the probe decide
([models.md](models.md#the-probe)).
