# Scenes and the corner counter

Part of the explainer guide ([README.md](../README.md)). Read it when a shot uses `layout: "scene"` or a `hud`.

## Scenes

**Scenes** (`layout: "scene"`, drawn by code in `scene.js`; no picture to search). Places are shares of the frame
(x from the left, y from the top; a person's `y` is where their feet are, default the floor):

| field | what | values |
|---|---|---|
| `set` | the place, drawn | `plain`, `room`, `shop` (with `sign`), `office`, `lab`, `city`, `street`, `field`, `sea`, `night`, `sunset`, `space` (with `planet`: `earth`, `moon`, `mars`, `sun`), `control` (a dark room with a window on space, for a report `screen`) |
| `people` | flat figures, 1–8 | [{`x`, `pose` (`stand`, `walk`, `run`, `point`, `cheer`, `think`, `phone`, `wave`, `shrug`, `sit`, `sad`, `carry`), `to` (walks there over the shot), `flip` (faces left), `role` (`office`, `scientist`, `worker`, `kid`, `elder`), `size` (height, share of the frame; 0.46), `say` (a speech bubble; `think: true` for a thought), `k` (a number: the same k, the same person across shots), `at`}]; a crowd: {`n`: 4, `x0`, `x1`, `pose`} |
| `props` | things, as flat icons (Fluent Emoji, MIT) or a picture of the project | [{`icon` (`python3 scripts/icons.py search WORD`: rocket, mobile-phone, money-bag, robot …), or `image`, `x`, `y`, `size` (0.14), `n` (a row of them), `rot`, `spin`, `to` [x, y] (moves there), `float`: false (stays still), `at`}] |
| `tags` | words on things | [{`kind`, `text`, `sub`, `x`, `y`, `color`, `size`, `rot`, `at`}]: `tag` (a price-tag card), `price` (`old` struck through, then `text`; `label` above), `sticker` (yellow, tilted), `label` (a dark word: 工资), `sign` (`rows` [[name, value]…]: a timetable, a price list), `badge` (a round dial: `sub` over `text`), `big` (a big word with an edge), `strike` (a big phrase struck through in red: the old plan) |
| `screen` | a report board: its number counts up and its curve draws | {`title` (地球科技日报), `note` (第 30 天), `value` ("×1.35", "销量 ×0.49"), `from` (the number it counts from), `label` (red, at the right), `down`: true (a falling curve), `curve`: false, `x`, `y`, `w`, `h`} |
| `title` | the premise or a chapter, big at the top | `**…**` in teal; `size`, `title_y` |

In a tall frame (9:16) a scene is composed for the phone by itself: the floor at 0.76 of the height (the subtitles
sit on it), each set's furniture, windows and report `screen` laid out for the narrow frame, the words of tags,
bubbles, titles and screens sized from the width (1.25 × it) rather than the height, and tags and bubbles moved
inside the frame; sizes and places are still shares of the frame. A wide frame is drawn as before.

Keep a scene to one idea: one or two people, two or three props, one or two tags. Use the same `k` for the
same person across shots ("你", the boss), and the same set for a place you come back to. The picture comes
slowly closer, people breathe and walk, props float a little; the first things come up in the first half
second, tags a moment later, so a short shot still reads.

## The counter in the corner

**A counter in the corner** (any layout): `"hud": [["时间", "第 30 天"], ["地球科技", "×1.35"]]`, rows of
[label, value] (or {`label`, `value`, `color`}). It stays on every shot after it until a shot gives a new one
(its numbers count up from the old) or `"hud": false`. Use it for what the story counts: days, a multiplier,
a countdown, money. In a tall frame the panel is 1.3 × larger and a little lower (under a phone app's top bar).
