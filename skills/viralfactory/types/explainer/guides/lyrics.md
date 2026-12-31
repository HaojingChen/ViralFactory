# Lyric videos

Part of the explainer guide ([README.md](../README.md)). Read it when the film is a song (the `lyric` layout; the `lyric-mv` skill).

**Lyric videos** (`song`; the skill `lyric-mv`). The user's own song is the sound, and its lyrics come in on
screen as they are sung: one `lyric` shot per sung line, no voice, no subtitles, no sound effects. Start with
`vf.py new DIR --skill lyric-mv --song FILE --lyrics FILE` (or `--lrc FILE`), or `scripts/lyrics.py DIR --song FILE
--lyrics FILE` in a project: it copies the song to `media/song/`, measures it (`runners/song_times.py` in the
study environment: the beats, and what the voice is heard to sing, SenseVoice over 8 s windows) and writes
`song` and the shots. Top level:

| key | what |
|---|---|
| `song.src` | the song (an audio file in the project) |
| `song.start`, `song.end` | the stretch of the song the film is (seconds); the film is exactly this long, its first shot at `start`, its last running to `end` |
| `song.fade`, `song.fade_in` | seconds the song fades out at `end` (3) and in at `start` |
| `song.title`, `song.artist`, `song.license`, `song.credit`, `song.source` | the now-playing card shows title and artist (and the licence, small); `credit` goes in the film's credits (`vf status`) |
| `song.cover` | a picture for the card's cover; a shot with no picture of its own shows it blurred, filling the frame |
| `song.times` | the measurements (`media/song/<name>.times.json`: `bpm`, `beats`, `downbeats`, the voice band, what was heard) |
| `song.lyrics` / `song.lrc` | where the timing came from |

On each shot, in the song's seconds: `sung` [start, end] (when its line is sung), `words` (when each sung unit
starts: a Chinese, Japanese or Korean character, or a word of letters; punctuation and `**` are not units),
`cut` (when the shot starts: `lyrics.py` puts it on a beat 0.1–0.45 s before the line, else 0.25 s before it;
the first shot starts at `song.start`). A shot lasts until the next one's `cut`, so shots never leave a gap. An
LRC gives `sung` from its `[mm:ss.xx]` and `words` from its `<mm:ss.xx>` (enhanced LRC); without word times a line's
units are spread over 80% of `sung`. Without an LRC the lyrics you give are lined up with what is heard (a global
alignment, so a verse sung twice lines up with each singing; a homophone or a 繁/简 character still gives its
time): the lyrics are always the words on screen, the hearing only says when. Then **check**: `lyrics.py DIR
--check` prints every shot's place in the song, its line and what is heard sung in its `sung`, with an agreement
score; a line under 0.5 wants a look (by ear: play the song from `sung[0]`). After moving a `sung` by hand,
`lyrics.py DIR --cuts` places every `cut` again. `lyrics.py DIR --lrc-out FILE` writes the timing as an LRC.

The `lyric` layout sets the line in the look's `lyric` fonts: `**key words**` big (a brush for Chinese, a script
for Latin, in the accent with a glow that breathes on the beats), the rest small (a bold serif; Latin words in
condensed caps). Each unit comes in at its `words` time (a quick fade with a little rise and blur; a key word
lands from larger); the line leaves as one block, blurred, 1.2 s after it is sung or at the cut. A line breaks into
two rows at a `|`, else at a comma near its middle when it is long; commas inside a row show as a space.
`form` (else the look's `lyric.forms` in turn): `mix` (big and small characters staggered), `stack` (a small row
over a big one), `spaced` (one letter-spaced row after a ›), `vertical` (columns, right to left; wide frames),
`script` (Latin: a big script word and caps), `quote` (in 「」), `title` (an intro or outro card: `title` big,
`label` under it). With no `**` in a `mix` or `script` line its first unit is the big one. `deco`: `bars` (accent
bars wipe in after the line), `dots`, `chevrons` (one more on each beat), `none`. `label`: a second line in the
accent (a translation). `pos` [x, y]: the words' centre (shares of the frame). Behind the words: the shot's
`image` or `video` (blurred and dimmed by `look.lyric.blur` and `dim`), else its `backdrop` (drawn by code:
`stars`, `bokeh`, `aurora`, `dust`), else `song.cover`. Everything behind moves by the song's clock, not the shot's: shots
in a row with the same picture, clip or backdrop run on across their cuts as one take (a clip plays on where the
shot before left it). The beats in the shot (`song.times`) pulse the picture and the glows. `look.lyric`:

| key | what | values |
|---|---|---|
| `card` | the now-playing card (cover, title, artist, player icons, a progress line that fills over the film) | `left` (the words go right of it; a tall frame always puts the card on top), `top`, `none` |
| `fonts` | `big`, `small`, `latin`, `caps` | any font above (default `brush`, `serif`, `script`, `caps`) |
| `glow` | the colour behind key words | a colour (default the accent) |
| `blur`, `dim`, `tint` | the picture behind: its blur (share of the short side), how much darker (0–0.95), how much of the look's `bg` colour lies over it (0–1) | 0.014, 0.35, 0.3 |
| `size` | the words × this | 0.5–2 |
| `region` | [x0, x1]: where the words go across the frame | shares |
| `forms`, `deco` | the forms and decorations the shots take in turn | lists of the above |
| `backdrop` | the drawn backdrop of shots without a picture | `stars`, `bokeh`, `aurora`, `dust` |

Two more fonts for it, fetched with the others (`vf.py setup --install`): `script` (Pacifico) and `caps`
(Bebas Neue), both SIL OFL.
