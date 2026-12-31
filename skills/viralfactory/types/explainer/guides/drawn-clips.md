# A clip drawn by code

Part of the explainer guide ([README.md](../README.md)). Read it before drawing a clip for a shot.

**A clip drawn by code** for a shot (`video`) is a page `media/<name>.html`, drawn once the line is voiced:
`python3 scripts/clips.py draw PROJECT s03 media/focus.html` writes `media/s03-focus.mp4` (the film's size, half a second
longer than the shot). The page has no second of a word in it; it asks for them:

```html
<div data-cue="二十五" data-in="pop">25:00</div>      <!-- comes in by itself, half visible on the word (fade, pop, rise) -->
<div data-cue="番茄+0.2s" data-in="pop">🍅</div>      <!-- a little after a word: things that come one after another -->
<g data-cue="任何">…</g>                              <!-- the page moves it itself; measured against the word -->
<script>
  const a = cue('专注'), b = cue('番茄#2');           // seconds into the clip; #2: the second time it is said
  window.renderAt = (t) => { … };                     // the whole picture for any moment, from t alone (shotSeconds: the shot's length)
</script>
```

A phrase is written as the line has it (二十五) or as its subtitle shows it (25, or what the shot's `show` says);
the same phrase works in a sound's `at`, `explainer.py still --at` and `cues.py at PROJECT s03 番茄#2` (prints its second).
The library's typefaces are there by name (`font-family: "LXGW WenKai"`, "Smiley Sans"…; the list is at the top of
layout.html), pictures by a path from the page. `data-in` also works beside a `renderAt`: it sets that thing's opacity (and
size or place, but not in an SVG, where a thing only fades).

It prints how far each marked thing is from its word, makes `review/clip-s03-focus.jpg` (the picture 0.2 s before and
0.25 s after every word: look at it), and warns when the page draws one moment two ways (state kept from frame to frame,
Math.random()). A phrase the line does not say is an error. Then give it to the shot: `video`, `drawn` (a few words: what it
shows), `image` (`clips.py still`, below), and take the `credit` and `source` of an earlier clip away. **Look at it in the
shot too** (`explainer.py still PROJECT s03 --at 4.5`, a second or a phrase): the layout lies over it. A clip that is the whole
picture wants `cover` (title below the middle: draw in the upper 44% of the frame) or `photo` (title at the top); `cycle`
and other card layouts cover it with their cards. A Python script does the same with `import clips;
C = clips.mine(); C.cue("二十五"), C.seconds`. When the voice or the line changes, `vf.py make` draws an HTML clip
again; for a script it prints the command. `clips.py still PROJECT s03 PAGE 二十五+0.6s OUT.jpg`: one picture of it (on the
word itself its thing is only half there). `cues.py check PROJECT` lists the second each of a shot's own sounds lands on.
