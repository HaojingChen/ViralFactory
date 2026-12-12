# Making a skill

A skill is one way of making one kind of video (see [README.md](README.md)). Making one is the
second thing ViralFactory does, beside making videos: the user brings a video they like, or
describes a kind of video, and leaves with a skill that makes more like it on any topic, plus
one finished trial video that proves it.

`vf` below is `python3 <viralfactory>/scripts/vf.py`. Three ways in:

| The user has | Do |
|---|---|
| a finished video made here (我的作品) | `vf skill from-work DIR --id ID --name NAME`: done in seconds; then sharpen its "How to write it" (step 5) before it is shared |
| **a reference video** (a hit they want to copy the form of) | the whole of this guide |
| a description ("像发布会一样的极简科技讲解", "每条三个反常识") | skip steps 1–2; take the look and the shape from their words and the closest skill, then steps 3–7 |

The gallery's 做技能 page starts the last two as a project open in the editor, with you
started in its chat: `explainer.json` exists (a placeholder skill, a trial topic or none), the
reference is in `reference/` and in the editor's 素材, and the user's note is in your first
message. From the command line: `vf new DIR --skill <closest> --topic "<trial topic>"` and put the
reference in `DIR/reference/`.

## What a skill may take from a reference

The form, never the content. A skill copies the look (style, colours, type weight, boxes), the
voice's manner, the rhythm (seconds per shot, lines per video) and the shape (the hook, where the
numbers and lists fall, the ending), and it is written for any topic. It never copies the
reference's script, pictures, logo, brand name, presenter or music, and no frame of the
reference goes into the skill folder: the study stays in the project.

## 1. Study the reference

    vf skill study DIR/reference/<file> -o DIR/reference/study

Read `study.md`, then every `sheet-NN.jpg` (one row per cut: the first, middle and last moment),
then the full-size `frames/<row>-2.jpg` of each row to read the words. A "weak" cut is either a
real cut between similar backgrounds or an animation inside one shot: decide from the pictures
and merge rows that are one shot. A dissolve can hide a cut. You cannot hear the video: the
subtitles are the script; the voice's manner comes from the user's note, or ask on the card.

Write `DIR/reference/study/notes.md`:

- every shot (after merging): time, what is said (the subtitle), the words on screen, what the
  picture is (photo, drawn graphic, chart, a face talking, text on a plain page), the closest
  layout from [the explainer guide](../types/explainer/README.md#2-explainerjson);
- the look: background, title colour and weight, accent colour, boxes, stickers, a header or
  brand bar that repeats, how the subtitles look and how long their lines are;
- the shape: the hook (first 3 s), where numbers, comparisons, lists and pictures fall, how it
  ends; the number of shots and seconds per shot.

## 2. Decide what it is, and say so

- **Voice or subtitles over pictures, figures, charts, lists, text cards** (讲解, 科普, 资讯, 榜单,
  金句, 知识卡片, 盘点): an explainer skill. Go on.
- **People or characters performing, where the performance is the point** (剧情, 舞蹈, 角色短片):
  that is the recast type: the reference itself becomes the template the user's people go into
  (types/recast/README.md). Tell the user; do not imitate it with layouts.
- **Real footage cut to music, a talking head with no graphics, a screen or game recording**:
  ViralFactory cannot make that kind yet. Say so plainly, in one or two sentences, and stop.
- **Mixed**: make the explainer part; say what is left out and why.

## 3. Map the reference onto what we have

- **Style**: the closest of the seven (the table in the explainer guide). Then `theme` for the
  colours that matter (`bg`, `fg`, `accent`, `accent2`, `muted`) from `study.md`'s colours and
  what you saw: the accent is the colour of the highlighted words. `brand` only for a header bar,
  never the reference's own brand.
- **Layouts**: each shot of the notes → one of the 15 layouts. Where none fits, take the closest
  and write down what is lost; do not invent a layout.
- **Rhythm**: seconds per shot after merging → lines per minute and the length of a line
  (a 1.5 s shot holds about 6–8 characters of speech); subtitle line length → `subtitles.max_chars`.
- **Voice**: a preset from `vf voices`, chosen by the manner (calm, fast, warm, a news reader) and
  `instruct` in a few words of how it speaks.
- **Base**: the built-in skill whose rules are closest; its "How to write it" is your start.

## 4. Show the plan on one card

Before making anything, one card (format: [references/cards.md](../references/cards.md)) with
what you found and what the skill will be, and what the user can still change:

```json
{"kind": "skill-plan", "title": "确认技能方案",
 "intro": "照这条视频的样子做一个技能，再用它试做一条。确认后大约 10 分钟，本地运行，不花钱。",
 "sections": [
  {"id": "ref", "type": "gallery", "title": "参考视频",
   "items": [{"image": "reference/study/sheet-01.jpg", "caption": "前 5 个镜头"}]},
  {"id": "found", "type": "facts", "title": "拆出来的样子",
   "items": [{"label": "类型", "value": "口播讲解：字幕 + 数字卡片 + 实拍图"},
             {"label": "节奏", "value": "14 个镜头，每个约 2.3 秒，32 秒"},
             {"label": "结构", "value": "开头抛问题 → 3 个数字 → 对比 → 一句金句收尾"},
             {"label": "画面", "value": "白底、黑色粗标题、蓝色强调字、细线框"}]},
  {"id": "plan", "type": "options", "title": "技能",
   "items": [{"id": "name", "label": "名字", "kind": "text", "value": "极简科技"},
             {"id": "style", "label": "画面风格", "kind": "select", "value": "minimal",
              "options": [{"id": "minimal", "label": "极简（最接近）"}, {"id": "news", "label": "新闻"}]},
             {"id": "voice", "label": "音色", "kind": "select", "value": "Uncle_Fu",
              "options": [{"id": "Uncle_Fu", "label": "Uncle_Fu 沉稳男声"}, {"id": "Serena", "label": "Serena 温柔女声"}]},
             {"id": "topic", "label": "试做的题目", "kind": "text", "value": "二维码是怎么工作的"}]},
  {"id": "lost", "type": "text", "text": "原片里的 3D 产品转台做不了，用全屏图代替。"}],
 "actions": [{"id": "confirm", "label": "做这个技能", "primary": true},
             {"id": "change", "label": "要改", "note": true}]}
```

`vf voices` gives the voices; offer two or three that fit, not all nine. End your turn after
`card.py new`. If the user answers in words instead, record it (`card.py decide`).

## 5. Write the skill

    vf skill new ID --name NAME --base <closest> --style S --speaker V --instruct "…" \
        --ratio 9:16 --tagline "…" --made-from "<what the reference is, in a few words>"

It lands in the user's skills (`$VF_HOME/skills/ID`). Then:

- `skill.json`: `summary` (one or two sentences: what it makes, for what topics), `tags`,
  `input.hint` (an example topic that fits), `explainer.theme` / `subtitles.max_chars` / `gap`
  from step 3, `accent` (the gallery card's colour: the theme's accent).
- `SKILL.md` "How to write it", for the kind of video, never the reference's topic. Delete the
  `vf:write-me` lines. Write: what the video does for the viewer; the arc as beats, each with its
  layouts (from notes.md); how many lines and how long a line is; the hook and the ending as
  patterns; the tone; what must be true (facts, numbers with sources); what to avoid. The
  built-in skills' sections are the model: short, concrete, about any topic.
- The front matter `description` is already written from skill.json; regenerate nothing by hand.

## 6. Make the trial video

    vf use DIR --skill ID              # this project now has the skill's look and voice
    # write the trial topic's script in DIR/explainer.json by the new SKILL.md
    vf pictures DIR; vf pick DIR s01=2 …; vf make DIR

The trial topic must differ from the reference's: the point is that the skill works on other
topics. Look at a still of every shot (`explainer.py still DIR sNN`) beside the reference's
sheet. Where it does not feel like the reference, fix the **skill** (theme, rules, rhythm), then
the script, and make it again. Two rounds is normal.

## 7. Finish

    vf skill add-example ID DIR        # the trial becomes the first example (script, poster, film)
    vf skill check $VF_HOME/skills/ID  # no errors; deal with every warning

Write `DESCRIPTION.md` for people (能做什么 / 效果展示 / 如何使用 / 注意事项: how long a minute takes,
that it is free and local, what it cannot do) and delete its `vf:description-template` line.
Tell the user, in a few lines: what the skill makes, the trial video (片长, shots), what was left
out from the reference, and that it is in 技能 marked 我的, where 下载技能包 gives it to someone else.
