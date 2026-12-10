# Prompt format `seedance`: Seedance 2.x

Free text. An input is referred to by kind and number with an `@`: `@图片1`, `@视频1`,
`@音频1` in Chinese; `@image1`, `@video1` in English. Pictures and videos count
separately. `plan.py labels <window>` prints the labels of the window at hand.

**Evidence: none of ours.** These are drafts written from the vendor's prompt guide and
the contract in [prompts.md](../prompts.md#the-prompt-contract). The model was not run by
this skill on any strategy. The first job on it is a probe
([models.md](../models.md#the-probe)): expect to adjust the wording, and write what you
learn back into this page and the card.

Before planning, read the card's `policy`: the service does not accept reference pictures
or videos with a real person's face unless they are authorised portrait assets.

## `edit` (docs)

The window's footage is `@视频1`. Seedance 2.5 has an editing task (the adapter sends it;
the output follows the input's length). Seedance 2.0 has no such field: the prompt alone
asks for the edit, so its first line matters more.

```text
编辑 @视频1：把画面【位置】的人物替换为【角色A】，把画面【位置】的人物替换为【角色B】。@视频1 的镜头运动、构图、背景、光线、其他人物，以及每个动作和它发生的时间保持不变。
@图片1、@图片2 是【角色A】的头部设定图和全身设定图；@图片3、@图片4 是【角色B】的头部设定图和全身设定图：脸以头部设定图为准，发型、服装、身材以全身设定图为准，从第一帧到最后一帧保持不变。
@图片5 是第【X】秒的画面：视频到这一时间点时，人物和画面与它一致。
【道具状态】【按道具连续性清单写明角色持有或佩戴的剧情道具；没有则删去此行】
画面中不新增人物。
```

```text
Edit @video1: the person 【position】 becomes 【Character A】; the person 【position】 becomes 【Character B】. Keep the camera movement, composition, background, lighting, the other people, and every action and its timing of @video1 unchanged.
@image1 and @image2 are 【Character A】's head sheet and body sheet; @image3 and @image4 are 【Character B】's: the face follows the head sheet; hair, clothes and build follow the body sheet; unchanged from the first frame to the last.
@image5 is the picture at second 【X】: at that moment the people and the picture match it.
[Props] 【story props each character holds or wears, from the continuity list; delete this line if none】
No one is added.
```

Delete the anchor line when the window sends none; repeat it per anchor. With a merged
sheet, one picture per character: "@图片1 是【角色A】的设定图，左为头部，右为全身".

## `control` (unknown)

Whether this model follows a depth map as a reference video is not known. To probe it, use
the Wan `control` template ([wan.md](wan.md#control)) with this format's labels (`@视频1`
for the depth map, `@图片n` for the pictures), and answer first: did the output follow the
depth map's motion and cuts, or did it show a grey video?

## `keyframes` (docs)

First frame, or first and last. This mode takes no reference pictures or videos, so no
label appears in the prompt. Use the template in
[strategies/keyframes.md](../strategies/keyframes.md#prompt).
