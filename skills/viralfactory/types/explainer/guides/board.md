# Reasoning board

Part of the explainer guide ([README.md](../README.md)). Read it for `layout: "board"` (the `case-board` skill).

A `board` shot adds to the last shot with the same `board` id. Put **only new arrivals**
in `items`, in spoken order. The renderer rebuilds the earlier pieces and the camera pose
even when you preview one shot out of sequence. The following fictional shots form one board.

```json
[
  {"id":"s01","layout":"board","board":"班车","surface":"cork","camera":"oblique",
   "heading":"虚构算例 · 座位","line":"昨晚五十人，刚好一车。",
   "items":[{"kind":"number","id":"seats","label":"每车座位","value":50,"unit":"座","at":0}]},
  {"id":"s02","layout":"board","board":"班车","line":"今晚多一人，却得加一辆车。",
   "items":[{"kind":"sticky","id":"extra","text":"多一人\n加一辆车"},
            {"kind":"link","from":"seats","to":"extra","style":"string","label":"坐满"},
            {"kind":"mark","target":"extra","style":"circle","at":1.7}],
   "aim":"all"}
]
```

Use 2–5 consecutive lines per board. A single shot also works for previews. Start a new
board with a new id. Pick the film's `surface` (`desk`, `cork`, `glass`) and `camera`
(`front`, `oblique`) on the **first** board shot. They default to cork and front. On
the first shot of each board, optionally add a short `heading` and set `move` to `cut`
(default), `pan` or `whip` from the previous board. Leave the normal layout transition
at cut. The camera follows the items, then settles on `aim` (a visible piece id) or
pulls back (`all`, the default). Portrait can keep a neighbouring premise in view.

One shot accepts 1–5 items. Each physical piece has a unique `id` within its board
(`all` is reserved) and takes the first free `slot` unless specified. Six fit on one
board. For legibility, aim for two or three and use the others for short labels.
The same slots read across in landscape and down in portrait.

```text
16:9         9:16
1  2  3      1  6
6  5  4      2  5
             3  4
```

| Item kind | Fields besides id, slot and timing |
| --- | --- |
| `photo` | Local `image`, caption `label`, optional crop `focus` [x,y]. An item's `search` can be filled by `pick` before checking. |
| `sticky`, `tape` | `text`. A note can split with a newline or wrap automatically. |
| `clipping` | `text` and `sourceLine` |
| `number` | `label`, `value`, `unit` |
| `bar`, `line`, `radar` | `label`, parallel `labels` and `values` arrays. Radar axes range from 0 to 100. |
| `gauge` | `label` and `value` in percent |
| `receipts` | Two `labels`, two `values`, one `unit`. The signed difference is right minus left. |
| `merge`, `metaphor` | Two strings in `parts` and `text` for the conclusion or shared property |
| `loop` | Three strings in `parts`, in cycle order |

Annotations occupy no slot and have no id. A `stamp` needs `target` and `text`. A `mark`
needs `target` and `style` (`circle`, `underline`, `cross`, `tick`, `arrow`). Use at most
one of each per target. A `link` needs `from`, `to`, `style` (`string` or `arrow`) and
a short `label`. Refer to earlier pieces, once per pair. Prefer neighbouring slots.
Long links share the aisle between rows, so inspect an overview before adding another.
Give figures at most two decimal places. Every item can take `at` in seconds. Otherwise
the spoken `label`, `text` or `value` sets the cue when word timing is available.

See [field limits](../components/CATALOG.md#board--推理画板) and the
[ten-line example](../../../skills/case-board/examples/night-ticket.json).
To declare mixed items in another component, use an object with shared `fields` and
a `kinds` mapping from each allowed `kind` to that kind's additional field declarations.
