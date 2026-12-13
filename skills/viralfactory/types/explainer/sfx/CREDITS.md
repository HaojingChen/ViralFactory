# Sound effects

Short sounds for explainer shots. All are CC0 or public domain, so they ship inside this MIT repository with no
attribution required; the authors are credited here anyway.

Every file is 48 kHz stereo Ogg Vorbis with its sample peak normalised to -3 dBFS and under 20 ms of silence before
the sound starts. Peak normalising does not make them equally loud: "loudness" below is the loudest 400 ms
(max momentary, LUFS), so set each one's volume from that, not from the peak. "Loudest at" is where the sound is
strongest: start a whoosh that many seconds before the cut so its peak lands on the cut, and start the riser so it
ends where the reveal begins.

| file | use | length | loudest at | loudness |
|---|---|---|---|---|
| whoosh.ogg | soft transition between shots | 1.00 s | 0.32 s | -17.2 |
| swish.ogg | quick slide-in of a card, line or label | 0.50 s | 0.10 s | -18.7 |
| pop.ogg | an element appearing | 0.10 s | 0.00 s | -20.8 |
| tick.ogg | counting, list items, clock steps | 0.09 s | 0.00 s | -26.7 |
| ding.ogg | key fact, right answer (bright, short) | 0.60 s | 0.01 s | -20.4 |
| hit.ogg | soft impact under a big number or title | 1.01 s | 0.01 s | -15.9 |
| riser.ogg | build-up into a reveal (ends at its peak) | 1.00 s | 0.97 s | -14.1 |

## Sources

| file | source | author | licence | changes |
|---|---|---|---|---|
| whoosh.ogg | "Air Woosh Move" (air_move.wav), OpenGameArt: https://opengameart.org/content/air-woosh-move | Almitory | CC0 1.0 | 160 Hz high-pass (removes mic rumble), trimmed, faded out, normalised |
| swish.ogg | "Air Woosh Move" (air_move.wav), OpenGameArt: https://opengameart.org/content/air-woosh-move | Almitory | CC0 1.0 | played 1.7x faster (higher, shorter), 150 Hz high-pass, start of the swell cut, faded, normalised |
| pop.ogg | "Mouth pop" (Mouth pop.ogg, PDSounds.org record 509), Wikimedia Commons: https://commons.wikimedia.org/wiki/File:Mouth_pop.ogg | cori | public domain | one cheek pop (at 8.4 s) cut out, 100 Hz high-pass, normalised |
| tick.ogg | tick_002.ogg from "Interface Sounds" 1.0: https://kenney.nl/assets/interface-sounds | Kenney (www.kenney.nl) | CC0 1.0 | DC offset removed (40 Hz high-pass), silence padded to 0.09 s, normalised |
| ding.ogg | bell_ding1.wav from "Bell dings/chimes", OpenGameArt: https://opengameart.org/content/bell-dingschimes | PWL | CC0 1.0 | 300 Hz high-pass, played 1.5x faster (a fifth higher: brighter, shorter), strike transient limited about 9 dB so the ring carries, trimmed, faded, normalised |
| hit.ogg | "Timpani 64-c-p5.wav" (Freesound 24820), Wikimedia Commons: https://commons.wikimedia.org/wiki/File:Timpani_64-c-p5.wav | spt3125 | CC0 1.0 | first strike only (yarn mallet, centre of the head), 35 Hz high-pass, cut to 1 s with a fade, normalised |
| riser.ogg | made for ViralFactory from generated noise, no recording | ViralFactory | CC0 1.0 | noise band sweeping 350 Hz to 4 kHz while rising from -30 dB to 0 dB over 1 s, slightly wide stereo, 12 ms fade at the end |

CC0 1.0: https://creativecommons.org/publicdomain/zero/1.0/
