# Prompt format `wan`: Wan 3.0

Free text with labelled lines. The model names its inputs by kind and number: `视频1`,
`图1` (Chinese) or `video 1`, `image 1` (English); videos and pictures count separately.
`plan.py labels <window>` prints the labels of the window at hand: use those, in that
order.

**Evidence.** The Chinese `control` template below ran on real jobs through an OpenAI-compatible relay site
(December 2026): one and several shots per window, one to three characters, with and
without a scene video. The English one is its translation and was not run. For `keyframes`
see [strategies/keyframes.md](../strategies/keyframes.md); for `refine`,
[strategies/refine.md](../strategies/refine.md).

## `control`

Inputs as planned: the depth map (`motion`) is video 1; a scene video, when the plan has
one, is video 2; then each character's sheets; then the anchors in time order. Adjust the
numbers to what `plan.py labels` prints. The source footage is never sent on this
strategy: measured, a raw shot among the reference videos kept the original character for
the first 2 s and copied the source's dissolve.

- Without a scene video, delete the 视频2 / Video 2 line.
- With a merged sheet: 「图1是【角色A】的设定图，左为 @头部设定图，右为 @四视图」 / "Image 1 is
  【Character A】's sheet: @head-sheet on the left, @turnaround on the right".
- **Several shots in the window**: one 【对应关系】 per shot that shows a replaced character,
  with its times from the window's start: 「第【N】镜（第【a】–【b】秒）：画面【位置】的人物是【角色A】…」 /
  "Shot 【N】 (seconds 【a】–【b】): the person 【position】 is 【Character A】…". This model can
  swallow a short shot in a long window; an anchor per shot and a line per cut are what
  hold it.
- Anchors are listed pictures here, so the prompt gives the second each belongs to.
- Storyboard grids were never tried on this model. Do not use one.

中文（已实测）:

```text
生成一段视频：人物是设定图中的角色，动作、站位、运镜和节奏严格跟随 @深度图，画面在参考单帧的时间点与 @参考单帧 一致。
【素材用途】
视频1是 @深度图：提供人物的动作、站位、走位、镜头运动、景别和每个动作的时机，以及人物之间、人物与场景的前后遮挡。人物的轮廓、体型和外观不参考视频1。
视频2是 @场景视频，与视频1逐帧对齐：提供背景、特效、光线和不需要替换的其他人物；灰色剪影的位置是角色所在的位置，剪影本身不是角色的外观。
图1、图2是【角色A】的 @头部设定图 和 @四视图；图3、图4是【角色B】的 @头部设定图 和 @四视图：必须严格参考。脸以 @头部设定图 为准，发型、服装、身材和身高比例以 @四视图 为准，从第一帧到最后一帧保持不变。
图5、图6、图7依次是第 0 秒、第【X】秒、第【Y】秒的 @参考单帧，必须严格参考：视频到这些时间点时，画面（人物、背景、特效和光线）与对应的参考单帧一致，第 0 秒的参考单帧就是开场画面。
【对应关系】画面【位置】的人物是【角色A】，画面【位置】的人物是【角色B】。
【道具状态】【按道具连续性清单写明本镜头中角色持有或佩戴的剧情道具；没有则删去此行】
画面中只有以上角色和场景视频中保留的人物，不新增人物。
```

English:

```text
Generate a video: the people are the characters from the sheets; motion, positions, camera and timing strictly follow @depth; at the reference-frame times the picture matches @reference-frames.
[Inputs]
Video 1 is @depth: it provides the people's motion, position, movement, camera movement, framing and the timing of every action, and the occlusion between people and between people and the scene. The people's outline, body shape and appearance do not come from video 1.
Video 2 is @scene, frame-aligned with video 1: it provides the background, effects, lighting and people who are not replaced; a grey silhouette marks where a character is and is not the character's appearance.
Images 1 and 2 are the @head-sheet and @turnaround of 【Character A】; images 3 and 4 are the @head-sheet and @turnaround of 【Character B】. Follow them strictly: the face follows @head-sheet; hair, clothes, build and height follow @turnaround; unchanged from the first frame to the last.
Images 5, 6 and 7 are the @reference-frames for second 0, second 【X】 and second 【Y】. Follow them strictly: at those moments the picture (people, background, effects, lighting) matches the corresponding reference frame; the second-0 frame is the opening picture.
[Mapping] The person 【position】 in the frame is 【Character A】; the person 【position】 is 【Character B】.
[Props] 【story props each character holds or wears in this shot, from the continuity list; delete this line if none】
Only these characters and the people kept in the scene video appear; add no one.
```

## Notes from real runs (Wan 3.0 through an OpenAI-compatible relay)

- Watermarks, subtitles and labels in a reference picture come back in the video.
- A large shape that only the original has (a tail, a wide hat) in the depth map returns
  as an object behind the new character. Paint it out of the depth map
  ([strategies/control.md](../strategies/control.md#clean-the-depth-map)).
- The relay we used refused a seed and an adaptive ratio, and had a 4 s minimum; other
  sites may differ (`models.py show wan-3.0 --channel openai-compatible`).
