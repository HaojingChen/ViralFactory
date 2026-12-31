# Motion graphics components

Part of the explainer guide ([README.md](../README.md)). Read it to use a component well, or to add one.

Pick a component when it says the beat better than a photo: a share, a ranking, a before/after, a conversation, a
document. Each has its own landscape and portrait design and follows the film's look; none more than twice in a film.

Pick a shot from the [component catalog](../components/CATALOG.md). Use its name as the layout
and put the fields directly on the shot, for example
`{"id":"s02","line":"骑行占了四分之三。","layout":"donut","title":"骑行占比","value":75,"label":"每四次出行就有三次骑车"}`.
The usual image, theme, speech and subtitle settings apply. A shot's picture or clip keeps showing (a clip keeps
playing) behind the graphic, which then sits on a frosted card. Use plain text. A default still
shows the settled design. Give `still` an explicit time to inspect an entrance.

From the ViralFactory root, run `python3 scripts/components.py list` or `python3 scripts/components.py show flow`.
Preview with `python3 scripts/components.py sheet --style gold --ratio 16:9 --only flow,chat -o sheet.jpg`
(omit `--only` for all) or `python3 scripts/components.py clip flow --ratio 9:16 -o flow.mp4`.

**Adding one**. Create `components/name.js` starting with `MG.register(declaration, build)`.
Use [flow.js](../components/flow.js) as an example. The first argument is strict JSON with
`name` (filename stem, lowercase letters, digits and underscores, starting with a letter),
`zh`, `purpose`, `fields`, `example` (a full shot), and optionally `reveal` and `settle`.
Fields require a `type` of `string`, `number`, `boolean`, `array` (with `of`) or `object` (with
`fields`). Use `optional:true`, `min` and `max` (value, characters or item count), `enum`,
`note` and, for arrays, `descending` (numeric field name). Run `python3 scripts/components.py catalog`
to refresh the index. Discovery, validation and render keys need no edits.

**Drawing**. The builder receives one object. Compose the `wide` and `tall` views separately.
Use `S` for the shot, `D` for the film and `svg` for a subtitle-safe area of `w × h`
(1600 × 640 wide, 900 × 1200 portrait). [components.js](../components.js) supplies `group`,
`rect`, `dot`, `path`, `text(parent, value, x, y, size, maxWidth)` and `count`. Use theme
colours `fg`, `bg`, `a`, `b`, `on` (text over a), and fonts `var(--ft)`, `var(--fb)`, `var(--fn)`.
The page helpers `el`, `sv`, `img`, `px`, `W`, `H`, `ease`, `back`, `clamp` and `prog` are also available.

**Timing**. With `"reveal":"items"` (default), each item's `label`, `text` or `value` cues its
entrance. Alternatively name one shot field, e.g. `"reveal":"value"`. Declare `at` in the
item or shot for manual seconds. Allow `settle` seconds for the final entrance. Call
`enter(node, at(i))`, `trace(path, at(i))` or `tween(at(i), seconds, (progress, t) => …)`.
Indices start at zero. These handle look speed, short shots and stills. An optional returned
function receives shot seconds on every seek (`dur` when `still`). Keep drawing deterministic.
