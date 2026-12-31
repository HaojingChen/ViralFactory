# Words on their own layer, a presenter, the export, another shape

Part of the explainer guide ([README.md](../README.md)). Read the part you need.

## `texts`

`texts` (top level, optional): words laid over the film on their own layer (the editor's text track), never
into a shot, as a filmed template's title and sign-off (`vf shoot fit` writes them). Each: `id`, `text`, `from`/`to`
(the first and last shot it stays over) or `start`/`end` (seconds), `style`: `size` (share of the short side),
`x`, `y`, `color`, `stroke`, `strokeWidth` (× the usual edge), `shadow`, `bold`, `font`, `box`, `boxColor`, `boxOpacity`.

## `presenter`

`presenter` (top level, optional): the user's own picture (a presenter's avatar; never someone else's face) in a
round frame in a corner of every shot: `{"image": "media/me.png", "corner": "br", "name": "主讲 · 小陈", "size": 0.16,
"on": ["cover", "photo"]}`. `corner` `br` (default), `bl`, `tl`, `tr`; `size` its
width as a share of the frame's short side (0.08–0.3); `name` a small tag under it; `on` only these layouts. It keeps
clear of the subtitles (in a tall frame it sits above them). A shot's `"presenter": false` leaves it out there. The
ring is the look's metal in the deep-dive looks, else its accent. None by default.

## `export`

`export` (top level, optional; copied into project.json): every export carries an AIGC note in the file's
comment, as platforms ask of AI-made videos; the picture itself is clean (`"ai_mark": true` adds a small
「ViralFactory」 on a see-through plate in the top-right corner). The picture is H.264 in TV range, tagged BT.709, as phones and platforms
expect. The finished mix is brought to -14 LUFS unless it is within 0.5 LU already with its peaks at or
under -1 dBTP (`"loudness": -16` another level, `false` the sound as mixed). A subtitle over a light or
busy picture gets a see-through rounded plate behind it (all of a shot's subtitles alike; calm dark
pictures stay bare): `"subtitles": {"box": "auto"}` is the default, `true` puts one behind every
subtitle, `false` none (a subtitle style's own `box` is drawn either way).

## Another shape

**Another shape.** `vf.py reframe PROJECT NEW_PROJECT --ratio 16:9` (or 9:16, 1:1, 3:4, 4:3) copies
the film (lines, voice, pictures, clips, music, look) into a new project at the new size; `vf.py make
NEW_PROJECT` draws every shot again for it and says nothing again (the voice is reused). Then look at
a frame of every shot: a title broken with `\n` for a narrow frame, or a `focus` set for a tall crop,
may want changing in the new one. A skill written for one shape (its `ratios`) may need its look
adjusted for the other.
