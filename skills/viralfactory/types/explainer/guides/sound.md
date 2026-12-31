# Sound: voice, music, effects

Part of the explainer guide ([README.md](../README.md)). Read it to change the voice, its pace or feeling, the music or the sound effects.

## Voice

`voice`: `voice.py speakers` lists the preset voices; `mode design` describes a new
voice in words; `mode clone` copies a recording the user owns or has the right to use.
`voice.py add NAME --audio FILE --text "WHAT IT SAYS"` keeps such a recording as a speaker of the user's own,
picked by name like a preset (`--speaker NAME`, any skill); it stays on their computer. Every new
Chinese film starts with the speaker `曼波` (the high, soft meme voice popular online), whatever the skill: keep
it unless the user asks for another voice. Its 3-second recording is not in this repository: the first narration
fetches it from the MamboTTS project's release, and if that fails the skill's own voice speaks. Who may use that
voice for what is not stated there, so tell the user before they publish commercially. `voice.py default NAME`
sets another speaker for all new films, `voice.py default none` gives each skill its own back.
Never clone a real person's voice without their consent. `voice.rate` (0.7–1.5) plays every
line faster or slower with the pitch kept, for when `instruct` ("语速偏快") is not enough to
match a pace; changing it re-times every shot but synthesizes nothing again. Leave the default voice
at the rate `vf new` sets (1.15). Keep a preset voice near 1 (at most about 1.1): played much faster it sounds
machine-made; ask for the pace in `instruct` instead ("语速快"). `voice.trim: true` cuts the silence the voice leaves around each
line and shortens its longer pauses at commas to 0.3 s as heard (`inner_pause`).
**The default voice says every line one way.** 曼波 is a copied voice, and a copied or designed voice ignores
`instruct` and `tone`: write none for it. Its feeling comes from the words, the punctuation, short lines and
`pause_after`; its pace from `rate`. The two rules below are for a preset speaker (`voice.py speakers`).

**Make a preset voice act, not read.** A shot's `tone` does most of it (measured 2026-12-21 on
three films: the pitch moves more and words are misheard no more often than without it):
- a shot's `tone`: how its line and the following ones are said, until a shot sets another, in
  a few words: "压低声音，像在讲一个秘密", "惊讶，加重语气", "放慢，总结，语气笃定". Write one at every
  beat of the story outline (the hook, the question, each escalation, the low point, the
  twist, the ending), not on every shot: the beats are what the listener should feel change.
  It is added to the voice's own `instruct` (which stays the overall voice: who speaks, how
  fast).
- `voice.flow: true` (off by default) says a few lines at a time as one passage (up to 3 lines
  in one tone), so the tune runs on from sentence to sentence. In the same test it made the
  voice about 15% slower and moved the pitch no more than `tone` alone, so leave it off for
  fast short videos; try it for a calm, long narration. The pause after a line is then the
  voice's own; a shot's `pause_after` still sets one where the story needs a beat.
`voice.loudness` (LUFS) levels the whole voice-over to that loudness with its peaks held under
-1 dB; without it the voice is levelled to -14 LUFS, where short videos play (a voice as
synthesized is -20 to -26). Changing it synthesizes and draws nothing again: each shot only
gets its sound anew.

## Music

`music` (top level, optional): music under the voice, on its own track in the editor:
`{"src": "media/music/x.mp3", "under": 19, "fade": 1.5, "credit": "…"}`. `under` puts the
music's quieter moments that many dB under the voice while it speaks, both measured at build
the way `vf skill study` measures a reference (so the number its script.md suggests lands);
or give `volume` (0–2) instead. A music-only ending wants a short `fade` (1–1.5 s). `start` skips into the piece, `fade` / `fade_in` are
seconds. Only music the user owns or may use: their own, or a free licence (CC0, public domain,
CC BY with `credit`); never the reference video's music. `vf music DIR "guzheng"` searches
Wikimedia Commons for free pieces (length, loudness, a rough tempo, a waveform sheet) and
`vf music DIR --pick N` sets `src`, `credit` and `source`; with neither `volume` nor `under` the
music plays 18 dB under the voice. `vf status DIR` lists the credits the film owes.

## Sound effects

`sfx` (top level, on by default): sound effects on their own editor track, 音效, placed at every build
where layout.html reveals something: a soft whoosh into every cut (loudest just before it, silent 0.03 s
after it, so the next line's first word is heard clean); a hit when a `cover` or `headline`
title comes in; a pop when a `keyword` lands, a `number` stops counting, a `chart`'s highlighted bar is
full, a `compare`'s VS appears or a `line` reaches its `active` point; a ding when a `rank` entry is named,
a `tier` tile lands, a `qa` answer comes or a `route` reaches its `active` stop (by default the last); a
tick for each point of a `list`, `timeline` or `grid`, each card of `steps` and each value or stop of a
`line` or `route`, on the moments those come up. At most one sound in 0.6 s, but a tick may come 0.25 s
after another (of two closer than that, the first in hit, ding, pop, whoosh, tick stays), each about 16 dB
under the voice (ticks 19). A shot's own `"sfx": [{"at": "二十五", "kind": "pop"}]` (words of its line, "番茄#2" the second time they are said, or seconds into the shot;
`tick`, `pop`, `ding`, `whoosh`, `hit`) adds sounds the page cannot know of, such as the moments of a
clip drawn by code; those always stay. `{"volume": 0.5}` makes them all 6 dB
quieter (0–4); `"sfx": false` leaves them out (a skill can say either in its `explainer` block). A
rebuild keeps what the user did to them in the editor: a volume, a move, a deletion, the track muted.
The sounds are `types/explainer/sfx/<kind>.ogg` (CC0, see CREDITS.md there).
