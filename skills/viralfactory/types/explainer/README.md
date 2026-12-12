# Type: explainer (口播讲解)

A voice reads a script; every line is one shot; each shot is a code-drawn layout (a big
title, a figure, a quote, a list, a chart, a tier board, a picture…) in one of seven looks (styles), and
subtitles run along the bottom. Pictures
come from a stock search, from the user, or from an image model. No video model is
needed, so a minute of video takes minutes, not hours, and every word stays editable.

Use it for: knowledge and news explainers, "冷知识", lists and rankings, product
explainers, a reading of the user's own text.

**Skills** (`skills/<id>/` and yours in `$VF_HOME/skills`, listed by `vf.py skills`) are
ready-made explainer settings with their own writing rules: style, voice, pace, which layouts
carry the film. `vf.py new PROJECT --skill quick-science --topic "…"` starts with one (an id or
a skill folder); when explainer.json has `"template"` (the skill's id), read that skill's
SKILL.md before writing. A finished film can become a skill of its own (`vf.py skill
from-work`), see [skills/README.md](../../skills/README.md). The gallery (`gallery.py serve
STUDIO`) shows every skill with example films and starts a project with one in the editor.

Starting points:

| The user gives | You do first |
|---|---|
| a script | keep their words; only split it into lines |
| a topic or a question | write the script (below), show it, and wait for a yes before the voice |
| a recording of their own voice | (not yet: transcription and timing from a recording are still to come) |
| a reference video of this kind | watch it; pick the closest `style`, set its colours in `theme`, copy its rhythm (seconds per shot) and layouts, not its words |

## 1. The script

- One line = one shot = one breath: 8–30 Chinese characters. Split longer sentences.
- The first line is the hook (a question, a surprising number, a claim); the last line a
  call to action or a one-line takeaway. About 3.5–4.5 characters a second when read: a
  60-second video is about 220–260 characters.
- Numbers in the line as they are said (五百克); in the layout as figures (500克).

## 2. explainer.json

`explainer.py new PROJECT --script script.txt` makes a starting file, one shot per
sentence. Then fill every shot (format in `scripts/explainer.py --help`):

| layout | for | needs | optional |
|---|---|---|---|
| `cover` | the hook, the ending, a chapter title | `title` | `kicker`, `label`, `image` (darkened behind) |
| `photo` | showing the thing being said | `image` | `kicker`, `title`, `motion` |
| `split` | a picture with its explanation | `image`, `title` | `kicker`, `label` |
| `headline` | a news item: picture on top, headline under it | `title` | `image`, `kicker` (快讯), `label` (one line of detail) |
| `number` | one figure that matters | `number` ("500克", "2,250,000,000杯", "37%") | `kicker`, `label`, `image` (blurred) |
| `keyword` | one word or term that lands with a punch | `title` (1–4 characters is best) | `kicker`, `label` (what it means) |
| `quote` | a saying, a punchline, a definition | `title` (the quote) | `label` (who said it), `image` |
| `qa` | a question, then its answer | `title` (the question), `label` (the answer) | |
| `list` | two to four points | `title`, `bullets` | |
| `timeline` | dated steps, a history, a process | `items` [{`label` (when), `text`}], 2–6 | `title`, `active` (index to keep bright) |
| `chart` | a few quantities side by side | `items` [{`label`, `value` (a number), `unit`}], 2–6 | `title`, `unit` (for all), `active` (index of the bar in colour; default the largest) |
| `compare` | A vs B | `items`, exactly 2 [{`label`, `text`, `image`, `focus`}] | `title` |
| `rank` | one entry of a top-N | `rank` (3), `title` (the entry) | `image`, `label` |
| `grid` | two to four pictures at once | `items` [{`image`, `label`, `focus`}] | `title` |
| `tier` | a tier board (夯 / 顶级 / 人上人 / NPC / 拉完了): one entry lands per shot | `items` [{`label`, `tier` (0 = top row), `image`}]: every entry placed so far, the new one last | `title`, `tiers` (row names), `active` (index of the entry that lands; default the last) |

- `title` is the few words on screen, not the line: 2–12 characters a row, `\n` between
  rows, `**…**` for the one or two words in the accent colour. On screen a title or label
  breaks only after punctuation or at a `**…**` edge, unless one phrase is too wide for a
  line; inside a phrase the page cannot see words (it will happily split 罗马 / 人). So put
  a comma, or the `\n` yourself, at the word boundary where a long phrase should break.
  Subtitles are cut at punctuation first too, so a long `line` reads better with a comma
  where a viewer would pause.
- Vary the layouts; do not put two `quote` or two `list` shots next to each other. Most
  shots are `photo` or `split`: people want to see the thing.
- `motion` for pictures: `push` (default), `pull`, `left`, `right`, `up`, `down`, `none`.
  `focus` [x, y] (0–1) keeps a face or the subject in frame on a portrait crop.
- `style`, for the whole video (one look; do not mix):

  | style | look | fits |
  |---|---|---|
  | `pop` (default) | dark, yellow accent, bold sans | 冷知识, general explainers |
  | `news` | light page, red header bar with `brand` and `date`, a progress line | news, 资讯快报, briefings |
  | `paper` | paper with dots, 霞鹜文楷 handwriting-like type, highlighter, polaroids with tape | stories, study notes, life tips, warm topics |
  | `neon` | black grid, cyan/pink glow, gradient figures, mono numbers | tech, AI, games, data |
  | `bold` | a new bright colour every shot, 得意黑 stroked titles, stickers, comic shadows | entertainment, rankings, 盘点, youth topics |
  | `minimal` | white page, serif titles, hairline frame, page numbers | brands, culture, calm long reads |
  | `cinema` | near-black, letterbox bars, still film grain, vignette, serif type, gold accent, soft focus-pull entrances | history, places, biographies, narrated stories |

  `brand` and `date` (top level) fill the `news` header. `theme` overrides the style's
  colours: `bg`, `fg`, `accent`, `accent2`, `muted` (e.g. the user's brand colour as
  `accent`). The style also sets the subtitles' look; `subtitles.style` overrides it.
  `paper` and `bold` need the fonts: `vf.py setup --install` once (or `types/explainer/fonts/get-fonts.sh`).
- `voice`: `voice.py speakers` lists the preset voices; `mode design` describes a new
  voice in words; `mode clone` copies a recording the user owns or has the right to use.
  Never clone a real person's voice without their consent.
- `pause_after` lengthens the silence after a line (a beat before a reveal).

## 3. Pictures

Give each shot (or `items` entry) that needs a picture a `search` (English finds more),
then:

1. `explainer.py pictures PROJECT` searches every slot that has a `search` and no `image`
   (Pexels when PEXELS_API_KEY_FILE is set, else Wikimedia Commons: free, no key, each file
   with its own license) and writes one sheet, `media/search/sheet.jpg`: a row per slot
   (`s03`, or `s03.2` for the second item of s03), candidates numbered. `--only s03,s05`
   searches again after you change a query.
2. **Look at the sheet** before picking. Reject: text or watermarks, the wrong subject, a
   modern copy passed off as the original, a famous person or brand that the line is not
   about, anything that misleads.
3. `explainer.py pick PROJECT s01=2 s03.1=4 …` copies the picks to `media/`, sets `image`
   and `source`, and rebuilds each shot's `credit` line from the licenses that ask for one
   (CC BY, CC BY-SA…; public domain and CC0 need none). Set `focus` if the subject is
   off-centre. A pick that does not exist changes nothing and says which ones do.

Single searches by hand: `search_media.py images "<query>" --out media/search/<shot>`.

If nothing fits after two or three queries, make one with the image model (say so in the
credit: "AI 生成") or ask the user for theirs. A picture of a real event or person must be
real, not generated.

## 4. Build, look, deliver

```
explainer.py check PROJECT                    what is missing
explainer.py still PROJECT s03                one frame to look at (render/still-s03.jpg)
explainer.py build PROJECT [--via PREFIX]     voice + render + project.json
editor.py PROJECT                             the editable result
```

Look at a still of every new layout, style or theme before building everything. After `build`,
look at a frame of each shot (the editor's strip, or `frames.py board`): text that
overflows, a face cut off, a picture that does not match the line.

The voice runs where the TTS environment is (`vf.py setup --install --tts` makes one and it is found by itself; or VF_TTS_PYTHON); on a CPU a line takes about
5–10 seconds, so `--via` (a GPU through a scheduler) only pays for long scripts. Every encoder
runs with 4 threads (VF_FFMPEG_THREADS): ffmpeg's default of about 1.5 per core spends its time
in the kernel on a busy shared machine (measured: 100 times slower). A rebuild deletes shot
renders that neither project.json nor the editor's undo history points at.

## 5. Changes from the editor

The user changes things in the editor or asks in the chat. Change `explainer.json`, then
`explainer.py build`: only the shots whose line, layout, text, picture or voice changed are
made again, and the editor reloads by itself.

| The user asks | Change |
|---|---|
| another voice, faster, more cheerful | `voice` (all lines again) |
| say this line differently | that shot's `line` (its voice and its shot again) |
| another picture | search again, replace the shot's `image` |
| bigger title, other colours | `title`, `size`, `theme` |
| another look for the whole video | `style` (every shot again; the voice is kept) |
| a subtitle's wording only | nothing: the user edits it in the editor; a rebuild keeps it |

A rebuild replaces the main track (trims and version picks made in the editor on the
shots); texts and music the user added are kept, and so are subtitles they rewrote.
