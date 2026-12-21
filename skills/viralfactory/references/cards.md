# Decision cards

A card asks the user to decide something with several parts, in the editor's chat, with
pictures and controls instead of a block of text. Use one for the single confirmation
before generating ([workflow §0.3](workflow.md#03-the-single-confirmation)) when the user
works in the editor, and for any later choice with more than one part (which take to keep
for several shots, how to handle the other people in the frame).

```
card.py new <project> card.json     check it and show it; prints the id; end your turn
card.py decide <project> <id> --action confirm --values '{...}' --note '...'
                                    the user answered in words: record it before acting
card.py show <project> [<id>]       the card and its decision
card.py models <project> [--strategy S] [--seconds N]
                                    the video-model choice as a card item (see below)
card.py ask <project> --question Q --option A --option B [--option …] [--why TEXT] [--no-free]
                                    one question, answered with a click (see below); end your turn
```

`new` refuses a card with a missing picture, a shot that is not in `shots.json`, or a
value that is not one of its options, and lists every problem; fix them and run it again.
Pictures outside the project are copied into `.editor/cards/assets/`. A newer card of the
same `kind` replaces an older one that is still open.

The user's click writes the decision into `.editor/cards/<id>.json` and sends you one
message starting with `[卡片 <id>「title」· <action label>]`, with every value in words.
`confirm` is the user's yes (record it as a decision, then `agreement.py write`); `change`
comes with a note saying what to change: change it and make a new card.

## Format

```json
{
  "kind": "confirm",
  "title": "确认换角方案",
  "intro": "One or two sentences: what happens after the yes, and what it costs.",
  "sections": [
    {"id": "cast", "type": "cast", "title": "角色",
     "items": [{"id": "A", "label": "片中女主", "original": "review/orig-A.jpg",
                "choices": [{"id": "photo", "label": "女主照片.jpg", "image": "cast/A.jpg"},
                            {"id": "sheet", "label": "角色设定图", "image": "sheets/A-sheet.jpg"}],
                "value": "photo", "upload": true}]},
    {"id": "shots", "type": "shots", "title": "镜头",
     "items": [{"shot": "shot-01", "label": "分镜01", "text": "一次生成", "value": "replace"},
               {"shot": "shot-03", "label": "分镜03", "text": "俯拍，鸽子保留", "value": "keep"}]},
    {"id": "people", "type": "choices", "title": "其他人",
     "options": [{"id": "keep", "label": "保留"}, {"id": "A", "label": "换成女主"}],
     "items": [{"id": "barista", "label": "咖啡店店员", "image": "review/barista.jpg", "value": "keep"}]},
    {"id": "options", "type": "options", "title": "选项",
     "items": [{"id": "first15", "label": "只做前 15 秒", "kind": "toggle", "value": false, "replan": true,
                "hint": "整段约 75 秒；只做前 15 秒，花费约为五分之一"},
               {"id": "model", "kind": "select", "from": "models"},
               {"id": "extra", "label": "补充要求", "kind": "text", "value": ""}]},
    {"id": "likeness", "type": "gallery", "title": "相像度检查",
     "items": [{"image": "review/cast-A.jpg", "caption": "女主：照片、设定图、各镜脸部"}]},
    {"id": "cost", "type": "facts", "title": "发送和花费",
     "items": [{"label": "发送", "value": "What leaves the machine, and to whom (agreement.py draft)"},
               {"label": "生成", "value": "19 次，约 75 秒视频"},
               {"label": "花费", "value": "The planned model's cost: money, GPU hours, or both"}]},
    {"id": "notes", "type": "text", "text": "Anything else the user should know, in plain words."}
  ],
  "actions": [{"id": "confirm", "label": "开始制作", "primary": true},
              {"id": "change", "label": "要改", "note": true}]
}
```

| Section type | Shows | The user can |
|---|---|---|
| `cast` | per character: the original (`original`) next to the picked picture | pick one of `choices`; upload another when `upload` is true |
| `shots` | a grid of shot thumbnails (from the project, or `image`) with `label` and `text` | set each to one of `options` (default 换 / 保留原片) |
| `choices` | rows with a picture, `label`, `text` | set each to one of `options` (on the section or the item) |
| `options` | `toggle` (true/false), `select` (one of `options`), `text` | change them |
| `gallery` | pictures with captions; a click opens one full size | look |
| `storyboard` | the plan's shots: still, `label` (number and time), `text` (the line), `brief`; long boards fold | look; with `"edit": true`, per shot: change the line, delete it, merge it with the next, ask for another picture (the value is `{"s05": {"line": "…"}, "s07": {"drop": true}, "s09": {"merge": true}, "s12": {"picture": "要夜景"}}`, only the changed shots) |
| `facts` | label and value rows (what is sent where, cost) | read |
| `text` | a paragraph | read |
| `ask` | one question's answers (`options`: `id`, `label`, `text`), and a box to write another unless `free` is false | click one, which sends it (card.py ask makes it) |

Keep it to what the user decides or must see before saying yes; the likeness page goes
first in a gallery. Write every label in the user's language. Pictures are paths in the
project (or absolute paths, which are copied in). Values the user does not touch keep the
`value` you set, so set the one you recommend.

## Asking one question

When you need one answer before you can go on — no topic, which of two directions, the ratio or the voice
when the user has not said — ask it as a card with answers to click, not as a paragraph:

```
card.py ask DIR --question "这条片子先做成什么比例？" \
    --option "竖屏 9:16 | 手机上看，抖音、小红书" --option "横屏 16:9 | 电脑上看，B 站、YouTube" \
    --why "两种都能做，先定一种，另一种之后一键改。"
```

One question per card, 2 to 6 answers, the one you would pick first; `label | text` puts a short line under an
answer. The user clicks an answer, or writes their own in the box under them (`--no-free` takes the box away);
either way it arrives as their next chat message, `[卡片 <id>「question」· 回答]` and then the answer in words.
A newer question replaces one still open. Ask only what you cannot decide yourself; when the user handed it all
over (你定、直接做), ask nothing. Outside the editor, ask the same question in one line with numbered answers.

## The video model

The skill is not tied to one model: the confirmation card offers every model and channel
that has a card in `models/` (the skill's and the project's own), and the user picks.
Write the item as `{"id": "model", "kind": "select", "from": "models"}` and `card.py new`
fills it (`card.py models` prints the same item, to look at or edit first):

- one option per model and channel, id `model/channel/strategy`. The strategy is the one
  the project chose for that model and channel, else the one with the best evidence;
- each option says in words how well it is known (`tested` 实测可用; anything weaker: 要先
  试跑一次, the probe of [models.md](models.md#the-probe)), how it carries the motion, what
  leaves the machine, and the price per second with this film's total from `plan.json`;
- a channel whose key is not set is shown but cannot be picked (未配置 `ARK_API_KEY` …),
  so the user sees what another key would open; `avoid` is left out;
- the value is the project's current choice (`viralfactory.json` `video`).

The item carries `"replan": true`. The plan, the prompts' format, the inputs and the cost
were made for the planned model, so a user who picks another one has not said yes to
generating: the decision gets `"replan": ["options.model"]` and the message says so in a
line starting with 注意. Change `viralfactory.json` `video`, run the steps the model
decides again (`plan.py windows`, inputs, prompts in its format, `agreement.py draft`), and
show a new card. Any other item whose change invalidates the plan can carry `replan` too.

Select options may carry `text` (a line under the label) and `disabled`. A select with
more than three options, or with any `text` or `disabled`, is shown as a list.

## The creation plan

`vf.py plan DIR` (explainer.py plan) writes the card for an explainer film itself: kind `film-plan`, titled
创作规划, with the story (from story.md), the facts (length, shots, size, sound) and a `storyboard` of every
shot, actions 开始制作 / 按修改重出规划 / 要改. `vf.py make` refuses until the newest one is confirmed.

The storyboard is editable (not for a recording or a song: their words are fixed). An action with `"edits": true`
(按修改重出规划) is offered only once the board has edits, and 开始制作 is held back while it has some; a decision
made with edits gets status `changes`, the edits in `decision.edits` (one per changed shot: `section`, `id`, `label`,
and any of `line` with the `old` one, `drop`, `merge`, `picture`) and, when it was 开始制作, `"held": true`; the message lists them shot by
shot (第 5 镜 台词「…」改成「…」, 删掉, 和下一镜合并, 画面要改：…) and says what to run. `vf.py apply-plan DIR [CARD]`
writes them into explainer.json: new lines (a changed line drops its `show` marks), deleted shots, merges (the
lines joined, the first shot's picture and layout kept, silent durations added), and each picture request as the
shot's `picture_note`, which `vf.py plan` waits on until a new pick or the agent clears it. It marks the card
`applied` and refuses a card already applied or one made for an older plan (`--force` anyway). `vf.py make` and
`vf.py plan` refuse while a card's edits are not applied; the changed lines make the old yes stale, so the next
`vf.py plan` gives a new card for a new yes.
