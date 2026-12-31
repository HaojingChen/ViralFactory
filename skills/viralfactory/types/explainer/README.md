# Type: explainer (口播讲解)

A voice reads a script; every line is one shot; each shot is a code-drawn layout (a big
title, a figure, a quote, a list, a chart, a curve, steps, a route on a map, a tier board, a picture…)
in one of nineteen looks (styles), over the shot's picture or clip, with subtitles along the bottom, sound
effects where things land and the sound levelled to -14 LUFS. Pictures and clips come from a stock
search, from the user, or from an image model. No video model is needed, so a minute of video takes
minutes, not hours, and every word stays editable.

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
| a recording of their own voice (audio, or a video whose sound is it) | `vf.py new PROJECT --skill … --recording FILE`: their voice becomes the narration, heard into one shot per sentence (each with its `span`, seconds in the recording). Fix what was misheard in each `line` (homophones: 乌台失案 → 乌台诗案; it is the subtitle), keep the spans, then choose layouts and pictures as usual. To join two shots, join their lines and give the first the range of both spans. Needs the study environment |
| their own pictures and clips (photos from a trip, a product, screen recordings, a clip they filmed), with or without a topic | `vf.py new PROJECT --skill … [--topic …] --media FILES_OR_FOLDERS` (or `vf.py mine PROJECT FILES` later): copied to `media/mine/`, numbered in `"mine"`, one sheet `media/mine/sheet.jpg`. Look at the sheet first and build the film around them (section 3b); with no topic, the pictures are the topic |
| a reference video of this kind | watch it; pick the closest `style`, set its colours in `theme`, copy its rhythm (seconds per shot) and layouts, not its words |
| a finished film, wanted in another shape (a landscape version of a portrait one, or the reverse) | `vf.py reframe PROJECT NEW_PROJECT --ratio 16:9`, then `vf.py make NEW_PROJECT` (section 4) |

## 1. The script

- From a topic, the script starts as a story outline in `story.md` ([references/story.md](../../references/story.md)):
  the angle ([references/topics.md](../../references/topics.md)), the hook and frame 0, the first payoff by 8 s, what
  pushes back, the turn, the ending; then the lines, checked against its checks. Facts stay right; what is built from
  them is told to be watched to the end.
- The words on a shot come in as its line says them (§2, "Words on cue"), so the line names what the shot shows.
- One line = one shot = one picture: mostly 8–16 Chinese characters (2–3 s said), a new picture every 2–3 seconds.
  Split longer sentences, each half with its own picture. Mark the shot where the first surprise lands
  `"beat": "payoff"` (vf plan checks it starts early; the skill's `checks` say how early).
- The first shot starts already settled (its entrance played before frame 0), so frame 0 is the cover a feed shows:
  put the hook's words and picture there.
- Voiced: give the story's beats a `tone` (how the voice says them: "压低声音，卖个关子", "惊讶，加重语气",
  "放慢，语气笃定"), at the hook, each turn, the low point, the twist and the ending; see `voice` in §2.
- The first line is the hook (a question, a surprising number, a claim); the last line a
  call to action or a one-line takeaway. About 3.5–4.5 characters a second when read: a
  60-second video is about 220–260 characters.
- Numbers in the line as they are said (五百克, 一九〇〇年, 百分之五十点七): the voice reads the line and
  its subtitle shows digits (500克, 1900年, 50.7%; see "Numbers in subtitles" below). In the layout, figures (500克).

## 1b. English films

`vf.py new PROJECT --skill … --language English …` (or `"language": "English"` at the top of explainer.json;
without it a film is Chinese and nothing changes). The one setting switches:

- **the voice**: `voice.language` English; the skill's English voice when its skill.json has one
  (`explainer.languages.English`: speaker, an English `instruct`, `rate`), else Aiden (Ryan and Aiden are the
  native English speakers; `--speaker` picks another) at its natural pace, the Chinese `instruct` left out;
- **subtitles**: cut at punctuation, then between words into lines of about equal length, never inside a word, a
  number kept with the word after it (500 million), no line ending on "the" or "of" where another cut is near;
  `subtitles.max_chars` 26 (characters, spaces counted: about as wide as 14 Chinese); shown as written (no
  number conversion: write the digits you want shown). Each comes up as its first word is heard (SenseVoice
  hears English too);
- **items** of `chart`, `steps`, `line`, `route`, `timeline`, `list` come up when the voice says their name as
  whole words (Earth, Earths, Earth's; not "earth" in "earthquake"; "the" or "of" alone names nothing);
- **no voice**: a line stays up for its letters and digits at 14 a second (`voice.read_cps`) plus 0.4 s;
- **the page**: English (lines break between words; every look's fonts carry Latin letters, and one a font lacks
  falls to the next in the look's stack), the news header's default brand "Daily Brief", a tier board's default
  rows S A B C D, a quote's "— name";
- `check` measures English titles in words: a title that is a sentence, or a word too long for a row of big type.

Writing in English: the same rules, counted in words. A line is about 8–25 words (a count of Chinese characters
in a skill's rules is about two-thirds as many words: a line of 15 characters ≈ 10 words); the voice reads about
170 words a minute, so a 60-second film is about 150–170 words. Titles 1–4 words a row, `\n` between rows, the key
word in `**…**`. Numbers in digits as they should be shown (500 million, 1,300, 3.9%, 1969); units as words
(kilometers, not km) so the voice says them right; `|` still marks where a subtitle may break. Read what the voice
was heard to say (`voice/cache/*.times.json`, "text") for a word it got wrong.

## 2. explainer.json

`explainer.py new PROJECT --script script.txt` makes a starting file, one shot per
sentence. Then fill every shot (format in `scripts/explainer.py --help`):

See also [motion graphics components](#motion-graphics-components) for additional layouts.

| layout | for | needs | optional |
|---|---|---|---|
| `cover` | the hook, the ending, a chapter title | `title` | `kicker`, `label`, `image` (behind; shaded where the title sits: dark, or paper in a light look, which leaves a clip marked `drawn` clear down to the title) |
| `photo` | showing the thing being said | `image` | `kicker`, `title`, `motion` |
| `split` | a picture with its explanation | `image`, `title` | `kicker`, `label` |
| `headline` | a news item: picture on top, headline under it | `title` | `image`, `kicker` (快讯), `label` (one line of detail) |
| `number` | one figure that matters | `number` ("500克", "2,250,000,000杯", "37%"; a formula or "0.333…" is shown whole, without counting up; `**50.7%**` counts up in the mark's colour, `**1** − 0.493` marks a part; it stands at its value as the voice says it (heard in the line as digits), else counts up from the start; the shot's `"at": 3.1` sets when; a figure said later than 0.6 s in stays hidden until then, so no "0" waits on screen) | `kicker`, `label`, `image` or `video` (behind the figure), `at` |
| `keyword` | one word or term that lands with a punch | `title` (1–4 characters is best) | `kicker`, `label` (what it means), `image` or `video` (behind) |
| `quote` | a saying, a punchline, a definition | `title` (the quote) | `label` (who said it), `image` or `video` (behind); in the deep-dive looks (`gold`, `navy` and the ten after them in the style table) also `items` [{`image` (their photo), `label` (name), `en` (the name in Latin letters), `text` (title · year)}], one: the quote on a framed glass card beside their picture in a metal ring and a name tag |
| `qa` | a question, then its answer | `title` (the question), `label` (the answer) | `image` or `video` (behind) |
| `list` | two to four points | `title`, `bullets` | `image` or `video` (behind) |
| `timeline` | dated steps, a history | `items` [{`label` (when), `text`}], 2–6 | `title`, `active` (index to keep bright), `image` or `video` (behind); in a wide frame the line runs across |
| `chart` | a few quantities side by side: the bars grow and their values count up | `items` [{`label`, `value` (a number), `unit`}], 2–6 | `title`, `unit` (for all), `active` (index of the bar in colour; default the largest), `image` or `video` (behind); columns in a wide frame. In the deep-dive looks: columns on a glass card tilted in perspective, `tag` on an item (a chip over its bar: 历史新高, the product that used it), `cite` (one line under the plot: where the figures come from) |
| `line` | a quantity that changes along something: a forgetting curve, a chance that grows with a group, a price over the years | `items` [{`label` (under the axis), `value` (a number)}], 2–8, in order | `title`, `kicker`, `label` (the takeaway, under the chart), `unit` (for all, or on one item), `x` on every item (places the points by that number, e.g. people or years; else evenly), `active` (index of the point that gets the big callout), `image` or `video` (behind) |
| `steps` | how something works, a procedure, a recipe | `items` [{`label` (the step, a few words), `text` (one short line under it)}] or `bullets`, 2–6 | `title`, `kicker`, `active` (index lit at the end), `image` or `video` (behind) |
| `route` | a journey: a voyage, a trade route, a march, a migration | `items` [{`label` (the place), `x`, `y` (where it is: shares of the map, 0 0 its top left)}], 2–10, in travel order | `title`, `kicker`, `label` (one line under the map), `text` on an item (a second line under its name), `side` on an item (`left`, `right`, `above`, `below`: where its name goes), `active` (the stop in colour; default the last), `image` (the map to draw on, filling a look's `window`; without one, a chart grid with a compass) |
| `compare` | A vs B | `items`, exactly 2 [{`label`, `text`, `image`, `focus`}] | `title`, `image` or `video` (behind both cards, when the items have no pictures), `vs` (what stands between the two: default VS; "+" when both are on the same side, "" for nothing), `tag` on an item (a small note in its picture's corner: 资料图) |
| `table` | then and now, two or three options compared on a few counts: rows × columns, the last column lit (the deep-dive looks; in another look its rows become a list) | `cols` (2–4 heads; the first heads the row names, may be ""), `items` [{`label` (the row), `cells` (one per column after the first)}], 1–5 | `title`, `image` or `video` (behind, dimmed); `**…**` in a cell turns metallic; rows come up as the voice names them |
| `banner` | a chapter card: PART 01 and what it is about | `title` (2–6 characters) | `kicker` (PART 01), `label` (a short phrase beside the title), `image` (a small picture pinned above the ribbon on a thin line, its pin a target ring); in the deep-dive looks a long ribbon in perspective over a dark grid floor (another look: a cover) |
| `map` | who holds what, where: data bubbles on a map | `items` [{`label` (the place), `x`, `y` (its point on the map: shares, 0 0 the top left), `value` (the bubble's big figure, "70%", "约90%": its number counts up), `text` (what it counts)}], 1–6 | `title`, `kicker`, `cite`, `image` (the map: a dark one, e.g. NASA's night lights; it is scaled so the points spread over the frame), `active` (the bubble in the highlight colour), an item's `image` (a picture inside its bubble); bubbles come up as the voice names their places (another look: a route) |
| `rank` | one entry of a top-N | `rank` (3), `title` (the entry) | `image`, `label` |
| `grid` | two to four pictures at once | `items` [{`image`, `label`, `focus`}] | `title` |
| `tier` | a tier board (夯 / 顶级 / 人上人 / NPC / 拉完了): one entry lands per shot (shown big in a free part of the board, its name on a pill under it, then dropped into its row) | `items` [{`label`, `tier` (0 = top row), `image`}]: every entry placed so far, the new one last | `title`, `tiers` (row names), `active` (index of the entry that lands; default the last) |
| `scene` | a flat (MG) illustration of a moment: a place, people doing something, the things in it, prices and signs; for 假如 / what-if stories, everyday-life explainers, any shot a photo cannot show | any of `set`, `people`, `props`, `tags`, `screen`, `title` | `kicker` (a topic tag, top left), `sign` (the shop's sign), `planet`; see "Scenes" below |
| `lyric` | one sung line of a song as moving type (a lyric video; needs `song`, see "Lyric videos" below) | `line` (the words as sung), or `title` (an intro or outro card), or neither (an instrumental stretch: the picture alone) | `sung`, `words`, `cut`, `form`, `deco`, `label` (a translation), `pos`, `image` or `video`, `backdrop` |

- **Scenes** (`layout: "scene"`, drawn by code in `scene.js`; no picture to search). Places are shares of the frame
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
- **A counter in the corner** (any layout): `"hud": [["时间", "第 30 天"], ["地球科技", "×1.35"]]`, rows of
  [label, value] (or {`label`, `value`, `color`}). It stays on every shot after it until a shot gives a new one
  (its numbers count up from the old) or `"hud": false`. Use it for what the story counts: days, a multiplier,
  a countdown, money. In a tall frame the panel is 1.3 × larger and a little lower (under a phone app's top bar).
- **Lyric videos** (`song`; the skill `lyric-mv`). The user's own song is the sound, and its lyrics come in on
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
- **No voice** (`"voice": {"off": true}`): the subtitles carry the script over the music (music is needed:
  `vf music`). A shot stays up as long as its line takes to read: `read_cps` characters a second (5.5; in English letters and digits, 14) plus
  0.4 s, at least `read_min` (1.6 s), or its own `duration`. Write the line as it should be read, numbers in
  digits; keep a line to 8–22 characters, one point each.
- **Words over a picture.** A word layout (`number`, `keyword`, `quote`, `qa`, `list`, `timeline`, `chart`,
  `compare`, `line`, `steps`) with an `image` or `video` shows it full-frame behind the words, drifting slowly
  (a clip plays): darkened with a vignette in `pop`, `neon`, `cinema` and the deep-dive looks (`ink`: lightened, as ink on paper), frosted in `news`, `paper` and
  `minimal`, blurred under the colour in `bold`. Without one the page itself moves a little in the style's
  colours (a skill's `look.background` replaces that). A plain page is the weakest shot: give most word shots
  a picture or clip of what the line is about (`search`, section 3).
- **Drawn explanations.** `chart`, `line`, `steps`, `route` and `timeline` are drawn while the voice speaks,
  each item (and each point of a `list`) coming up as the voice names it: its `label`, `text` or `value`
  heard in the line (numbers as digits: 二十分钟 meets 20分钟); the items it does not name are spread between
  the ones it does (a route's stops by the length of their legs), and an item's `"at": 2.4` (seconds into the
  shot) puts it there. So name the items in the line, in their order, the first one early: a first item
  named late leaves the panel bare until then (or give it an `at`). The drawing comes slowly closer the
  whole shot (a route's map drifts), and the item in focus breathes, so a long shot never stands still. Prefer
  them to a `list` when the point is a change, a process or a journey:

  ```json
  {"id": "s04", "layout": "line", "line": "二十分钟后就忘了四成…", "title": "遗忘曲线", "unit": "%", "active": 1,
   "label": "**一天**就忘掉大半", "items": [{"label": "刚学完", "value": 100}, {"label": "20分钟", "value": 58},
   {"label": "1天", "value": 34}, {"label": "6天", "value": 25}]}
  {"id": "s05", "layout": "steps", "line": "…", "title": "一个番茄钟", "items": [{"label": "定25分钟", "text": "只做一件事"},
   {"label": "专心做", "text": "不看手机"}, {"label": "休息5分钟"}]}
  {"id": "s06", "layout": "route", "line": "…", "title": "郑和下西洋", "image": "media/s06-map.jpg", "items": [
   {"label": "南京", "x": 0.82, "y": 0.28}, {"label": "占城", "x": 0.66, "y": 0.55}, {"label": "古里", "x": 0.22, "y": 0.6, "text": "印度西南岸"}]}
  ```

  A `line` with `x` on every item spaces its points by that number (people in a room: 10, 23, 50, 70). A
  `route`'s `x`, `y` are measured on its map picture (the map keeps its shape), so look at the map and read
  them off; without a map the stops sit on a chart grid.
- `title` is the few words on screen, not the line: 2–12 characters a row, `\n` between
  rows, `**…**` for the one or two words in the accent colour. On screen a title or label
  breaks only after punctuation, unless a clause is too wide for a line (then at a `**…**`
  edge, then anywhere); a line a little too wide gets up to 14% smaller rather than break.
  Inside a phrase the page cannot see words (it will happily split 罗马 / 人), so put
  a comma, or the `\n` yourself, at the word boundary where a long phrase should break.
- **Words on cue.** Each phrase of a shot's `kicker`, `title`, `number` and `label` comes in at its own word in the
  shot's line, matched like the items below (numbers as digits): a name and its figure at two moments when they are
  said at two. What the line does not say keeps the layout's time; a `label` it does not say waits for its title. The
  film's opening title stands from frame 0. `python3 scripts/cues.py check PROJECT` (after `explainer.py voice`) lists
  it all. `"cue": {"title": "哈利法塔"}` on a shot names the words a field waits for (a list: one per row of it);
  `"cue": false` on a shot, or `"cues": false` at the top, leaves the timing to the layout. A text bound to the last
  words of a line keeps its shot up to 0.6 s longer, so that it can be read; a `rank` shot's picture is out of focus until
  the name is said, and a subtitle is cut so that it does not give a figure away before its moment. All this needs the study
  environment (`vf.py setup --install --study`); without it every text comes in by the layout's own clock, maybe before
  it is said.
  Subtitles are cut at punctuation first too, so a long `line` reads better with a comma
  where a viewer would pause. Where no comma belongs, a `|` in the line marks where its
  subtitle may break; it is not read aloud and not shown ("派人从江南|一船一船往京城运"). With short
  subtitle lines (`subtitles.max_chars` 8–10) check the breaks in the editor. A subtitle line
  is never wider than 90% of the frame: with big subtitles (`look.subtitles.size`) the build
  cuts lines shorter than `max_chars`, so an idiom may land across a break — put a `|` before it.
  The build keeps quotes and book-title marks with their words (称为 / “天下第三行书”) and joins a
  stray word or two to its neighbour (诗、词、文章、书法 / 绘画样样精通). Each piece comes up as its
  first word is heard: with the study environment the build listens to every line (cached next to
  its audio); without it a piece gets its share of the line by character count.
- **Numbers in subtitles.** Write `line` the way the voice should say it (一九〇〇年, 百分之五十点七,
  一万两千七百多公里); its subtitle shows the digits a reader expects (1900年, 50.7%, 12700多公里), the way
  Chinese text is usually printed: years digit by digit; a quantity with a unit or measure word (三百六十五天 →
  365天; a big round number keeps 万/亿: 三亿 → 3亿, 十四万三千 → 14.3万); decimals and percentages; ordinals
  from ten (第二十三 → 第23); months and dates (二月 → 2月); a unit of measurement from two (五分钟 → 5分钟);
  both ends of a range (十五到三十分钟 → 15到30分钟); the numbers of a sum (一加一等于二 → 1加1等于2). Words stay
  words: a count or ordinal under ten with a measure word (一个, 两种, 第五名), 一 as a word (一生, 一直),
  idioms (十分, 万一, 四年一闰), fractions (三分之一), vague numbers (几十, 三五天), lunar dates (正月十五) and
  anything in quotes or 《》 (a quoted poem keeps its 三百颗). In one line a measure word keeps one form
  (十个人里有九个 → 10个人里有9个). The pieces are still cut and timed by the line as said.
  `python3 scripts/cn_digits.py PROJECT` lists every line whose subtitle changes (before → after) and the
  numerals each keeps as words, in [brackets]: read it before a build. `"show": {"三分之一": "1/3"}` on a shot
  shows that piece of its line exactly as written (`{"一千六百年": "一千六百年"}` keeps one in words; a piece
  across a subtitle break is not used); the voice still reads the line. `"subtitles": {"digits": false}` shows
  every number as said.
- Vary the layouts; do not put two `quote` or two `list` shots next to each other. Most
  shots are `photo` or `split`: people want to see the thing.
- `motion` for pictures: `push` (default), `pull`, `left`, `right`, `up`, `down`, `none`. Every picture
  drifts so, eased and at the look's `speed`: full-frame, in a `split`, `grid`, `compare`, `rank`, `headline`, behind words.
  `focus` [x, y] (0–1) keeps a face or the subject in frame on a portrait crop. `zoom` (1–4)
  shows a detail: the picture that many times larger around `focus` (a seal, a few characters of
  a calligraphy, a face in a crowd), so one picture can give a wide shot and then a close one.
- `transition` on a shot: how it comes in (overrides the look's; see `look.transition`), e.g.
  `dissolve` inside a topic and `cut` where a new point starts. `subtitles: false` on a shot
  leaves its line without subtitles (a hook whose title already shows the same words).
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
  | `gold` (黑金) | near-black with faint HUD lines and a vignette, a hairline frame with corner brackets, metallic gold titles and figures, serif display type, glass-dark panels with corner brackets; its own `cover`, `photo` (a deep shade on the title's side, marked words in metal), `keyword`, `quote` (glass card with the speaker's portrait and name tag), `chart` (tilted card, tags, source line), and the `table`, `banner`, `map` layouts | 财经 / 科技 deep dives, industry stories, business, money (the `deep-dive` skill) |
  | `navy` (科技蓝) | deep navy, a perspective grid floor to a glowing horizon, cyan and white chrome type, the same glass panels and layouts as `gold`, warm orange for what is highlighted (the lit column, the key bar) | technology, AI, space, data deep dives |
  | `hand` (手写) | the deep-dive layouts on black: white handwriting (龙藏体) for titles and figures, 霞鹜文楷 for the rest, white paper cards in a hand-drawn outline with a red offset, hatched bars, red for marked words, a pencil frame that boils, doodles that draw themselves | opinion, a personal take, what went wrong, a person's story |
  | `terminal` (终端绿) | phosphor green on black: a HUD grid, scanlines, a radar sweeping at the edge, a REC clock and a cursor, green-tinted pictures, VT323 figures, amber for what is highlighted | cyber security, hacking, chips and compute, intelligence |
  | `dossier` (档案) | a dark desk under a lamp, a typed sheet and a folder at the edges, dust in the light; typed paper cards with a clip and a red 已存档 stamp, sepia pictures, Courier Prime figures, case numbers | investigations, scandals, court cases, hidden history |
  | `ink` (水墨) | a light page: rice paper, ink-wash mountains in drifting mist, birds, a red seal with the shot's number, 马善政 brush titles, pictures turned to ink on paper, a brush-stroke banner, the map's lights as ink dots, vermilion for what is highlighted | Chinese history and culture, traditional trades |
  | `glass` (玻璃紫) | violet light, soft orbs and frosted tiles drifting, frosted-glass panels, sparkles, a violet-to-pink highlight | consumer tech, AI products, the internet |
  | `graphite` (石墨) | quiet graphite with a fading dot grid, black-and-white pictures, one blue-violet-orange gradient for what matters (marked words, the key bar, the banner) | product launches, design, sober analysis |
  | `lime` (荧光绿) | black and acid lime: 站酷庆科黄油体 poster titles with hard shadows, halftone pictures, hazard stripes, a ticker of the film's title up the left edge, Bebas Neue figures, black subtitles on a lime band | youth culture, sport, trends, hot takes |
  | `night` (夜色插画) | a flat night illustration: twinkling stars, a crescent moon, a shooting star, hills, round trees, a little town with lit windows, big leaves; cream cards, warm orange, 站酷快乐体 | lifestyle, cities, gentle science, warm stories |
  | `pixel` (像素) | a retro game screen: 缝合像素 pixel type, pixelated pictures, pixel stars blinking, pixel hills scrolling, scanlines, STAGE and SCORE, hearts, stepped panels, a dark band under the subtitles | games, esports, internet culture, nostalgia |
  | `chalk` (黑板) | a green chalkboard in a wooden frame with a chalk tray, eraser smudges, chalk type (霞鹜文楷) with dust, hatched chalk bars, a circled column, chalk drawings that draw themselves | teaching, how something works, study methods |

  A film takes its skill's style; `vf.py new … --style navy` starts it in another one (a skill lists the other looks it
  offers in skill.json `styles`, e.g. `["gold", "navy", "ink"]`; the skill's own `look`, if any, is then left out), and
  changing `style` in explainer.json later redraws every shot with the voice kept.
  `brand` and `date` (top level, e.g. "3月8日"; no date unless set) fill the `news` header. `theme` overrides the style's
  colours: `bg`, `fg`, `accent`, `accent2`, `muted` (e.g. the user's brand colour as
  `accent`). The style also sets the subtitles' look; `subtitles.style` overrides it.
  `paper`, `bold` and the deep-dive themes need the fonts: `vf.py setup --install` once (or `types/explainer/fonts/get-fonts.sh`).
- `look` (top level, optional): a skill's own look, as data. It starts from a style (`base`)
  and changes only what you give; a skill made from a reference video carries one in
  `skill.json` (`explainer.look`), and `vf use` / `explainer.py new --skill` copy it in.
  Picture files it names live in the skill (or project) folder, e.g. `look/paper.jpg`.
  Without `look` nothing changes. Every key is optional:

  | key | what | values |
  |---|---|---|
  | `name` | what the look is called where people choose skills (the gallery's 画面风格) | a few characters, e.g. `黑底皱纸`; without it the gallery says 自定（以 base 为底） |
  | `base` | the style it starts from | a style above |
  | `colors` | the palette | `bg`, `fg`, `accent`, `accent2`, `muted`, `card`, `line` (#hex or rgba) |
  | `fonts` | `title`, `body`, `number` | `sans`, `serif`, `kai` (霞鹜文楷), `smiley` (得意黑), `mono`, `brush` (马善政毛笔), `round` (站酷快乐体), `block` (站酷庆科黄油体), `script` (Pacifico, Latin), `caps` (Bebas Neue, Latin capitals) |
  | `title` | how titles and big numbers are set | `weight` (100–900), `italic`, `stroke` (colour) + `strokeWidth` (em, 0.06), `shadow` (`soft`, `hard`, `glow`, `none`) + `shadowColor`, `spacing` (em), `color`, `align: "center"`, `valign: "middle"` (a cover's title in the middle of the frame), `bar: false` (no line under a cover's title), `scale` (size × this) |
  | `number` | big figures | `scale`, `color` (default: the accent) |
  | `keyword` | the keyword layout's word | `scale` (default: `title.scale`) |
  | `mark` | the `**…**` words | `color`, `marker` (highlighter), `underline`, `box` |
  | `kicker` | the small tag over a title | `pill`, `box`, `outline`, `tag`, `plain`, `label` (a bold line in the text colour, like "总长度：" over a figure) |
  | `picture` | photos | `radius`, `border` (shares of the short side), `borderColor`, `shadow` (`soft`/`hard`/`glow`/`none`), `layout` (`framed`, `full`), `dim` (0–0.95 darker), `saturate` (0 grey … 1 as is … 2), `blur` (share of the short side), `warm` (0–1, a warm grade for filmed footage), `shade` (0–1: how dark the cover's shade behind its title is; 1 the usual; a low one still keeps a soft dark pool behind the title) |
  | `background` | behind everything | `kind`: `solid`, `gradient`, `radial`, `dots`, `grid`, `lines`, `stripes`, `crumple` (crumpled paper: a new sheet each shot, drifting; `vary: false` keeps one sheet, `drift: 0` stills it), `paper`, `noise`, `image`; `color` (or `colors`, a list: base first, then the pattern's colour), `angle`, `size`, `amount`, `seed`; `image` + `fit` (`cover`/`contain`/`tile`) + `position`; extras on any kind: `dim`, `tint`, `vignette`, `grain` (0–1) |
  | `window` | the layouts draw inside this rectangle (a template's picture window) | `x`, `y`, `w`, `h` (shares of the frame), `radius`, `border`, `borderColor`, `shadow`, `bg`, `subs` (`below` default, or `inside`) |
  | `decor` | things drawn on every shot (list) | `kind`: `rect`, `image` (`src`), `bar`, `text`, `frame`, `letterbox`, `progress`, `page`, `film` (sprocket bands around the window, or at `top` and `bottom`: the y of each band's top edge; `numbers: true` prints film edge numbers under the bottom band's holes; `hole` the holes' colour); `x`, `y`, `w`, `h` (shares), `color`, `opacity`, `z` (`under`/`over` the layout), `on` (only these layouts); `text` may hold `{brand}`, `{date}`, `{title}`, `{n}`, `{count}`, with `size` (share of the short side), `font`, `color`, `stroke`, `weight`, `align` |
  | `enter` | how words and pictures come in | `rise`, `slide`, `soft`, `wipe`, `pop`, `fade`, `cine`, `zoom`, `type` (typed on), `none` |
  | `speed` | entrances faster (>1) or slower | 0.25–4 |
  | `transition` | between shots | `cut`, `flash`, `dip`, `zoom`, `slide`, `push`, `blur`, `dissolve` (the last frame of the shot before fades into this one, 0.5 s) |
  | `subtitles` | the burned-in lines | `x`, `y` (centre, shares), `size` (font size as a share of the short side), `color`, `stroke`, `strokeWidth` (× the usual), `box` + `boxColor` + `boxOpacity`, `bold`, `font` |
  | `keep_decor` | keep the base style's own header, grid or bars as well | `true` |
  | `lyric` | how the `lyric` layout sets a song's words ("Lyric videos" above) | `card`, `fonts`, `glow`, `blur`, `dim`, `tint`, `size`, `region`, `forms`, `deco`, `backdrop` |

  `vf skill study` measures a reference and writes the measurable part (`look-draft.json`:
  colours, subtitle place and size, background kind, a window, bars); `explainer.py check`
  validates a look; `vf skill compare` puts a trial beside its reference.
- `voice`: `voice.py speakers` lists the preset voices; `mode design` describes a new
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
  match a pace; changing it re-times every shot but synthesizes nothing again. Keep it near 1
  (at most about 1.1): a voice played much faster sounds machine-made; ask for the pace in
  `instruct` instead ("语速快"). `voice.trim: true` cuts the silence the voice leaves around each
  line and shortens its longer pauses at commas to 0.3 s as heard (`inner_pause`).
  **Make the voice act, not read.** A shot's `tone` does most of it (measured 2026-12-21 on
  three films: the pitch moves more and words are misheard no more often than without it):
  - a shot's `tone`: how its line and the following ones are said, until a shot sets another, in
    a few words: "压低声音，像在讲一个秘密", "惊讶，加重语气", "放慢，总结，语气笃定". Write one at every
    beat of the story outline (the hook, the question, each escalation, the low point, the
    twist, the ending), not on every shot: the beats are what the listener should feel change.
    It is added to the voice's own `instruct` (which stays the overall voice: who speaks, how
    fast). Preset voices only.
  - `voice.flow: true` (off by default) says a few lines at a time as one passage (up to 3 lines
    in one tone), so the tune runs on from sentence to sentence. In the same test it made the
    voice about 15% slower and moved the pitch no more than `tone` alone, so leave it off for
    fast short videos; try it for a calm, long narration. The pause after a line is then the
    voice's own; a shot's `pause_after` still sets one where the story needs a beat.
  `voice.loudness` (LUFS) levels the whole voice-over to that loudness with its peaks held under
  -1 dB; without it the voice is levelled to -14 LUFS, where short videos play (a voice as
  synthesized is -20 to -26). Changing it synthesizes and draws nothing again: each shot only
  gets its sound anew.
- `music` (top level, optional): music under the voice, on its own track in the editor:
  `{"src": "media/music/x.mp3", "under": 19, "fade": 1.5, "credit": "…"}`. `under` puts the
  music's quieter moments that many dB under the voice while it speaks, both measured at build
  the way `vf skill study` measures a reference (so the number its script.md suggests lands);
  or give `volume` (0–2) instead. A music-only ending wants a short `fade` (1–1.5 s). `start` skips into the piece, `fade` / `fade_in` are
  seconds. Only music the user owns or may use: their own, or a free licence (CC0, public domain,
  CC BY with `credit`); never the reference video's music. `vf music DIR "guzheng"` searches
  Wikimedia Commons for free pieces (length, loudness, a rough tempo, a waveform sheet) and
  `vf music DIR --pick N` sets `src`, `credit` and `source`; with neither `volume` nor `under` the
  music plays 18 dB under the voice. `vf status DIR` lists the credits the film owes.
- `sfx` (top level, on by default): sound effects on their own editor track, 音效, placed at every build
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
- `texts` (top level, optional): words laid over the film on their own layer (the editor's text track), never
  into a shot, as a filmed template's title and sign-off (`vf shoot fit` writes them). Each: `id`, `text`, `from`/`to`
  (the first and last shot it stays over) or `start`/`end` (seconds), `style`: `size` (share of the short side),
  `x`, `y`, `color`, `stroke`, `strokeWidth` (× the usual edge), `shadow`, `bold`, `font`, `box`, `boxColor`, `boxOpacity`.
- `export` (top level, optional; copied into project.json): every export carries an AIGC note in the file's
  comment, as platforms ask of AI-made videos; the picture itself is clean (`"ai_mark": true` adds a small
  「ViralFactory」 on a see-through plate in the top-right corner). The picture is H.264 in TV range, tagged BT.709, as phones and platforms
  expect. The finished mix is brought to -14 LUFS unless it is within 0.5 LU already with its peaks at or
  under -1 dBTP (`"loudness": -16` another level, `false` the sound as mixed). A subtitle over a light or
  busy picture gets a see-through rounded plate behind it (all of a shot's subtitles alike; calm dark
  pictures stay bare): `"subtitles": {"box": "auto"}` is the default, `true` puts one behind every
  subtitle, `false` none (a subtitle style's own `box` is drawn either way).
- `pause_after` lengthens the silence after a line (a beat before a reveal).
- `presenter` (top level, optional): the user's own picture (a presenter's avatar; never someone else's face) in a
  round frame in a corner of every shot: `{"image": "media/me.png", "corner": "br", "name": "主讲 · 小陈", "size": 0.16,
  "on": ["cover", "photo"]}`. `corner` `br` (default), `bl`, `tl`, `tr` (below the 「ViralFactory」 mark); `size` its
  width as a share of the frame's short side (0.08–0.3); `name` a small tag under it; `on` only these layouts. It keeps
  clear of the subtitles (in a tall frame it sits above them). A shot's `"presenter": false` leaves it out there. The
  ring is the look's metal in the deep-dive looks, else its accent. None by default.

### Motion graphics components

Pick a shot from the [component catalog](components/CATALOG.md). Use its name as the layout
and put the fields directly on the shot, for example
`{"id":"s02","line":"骑行占了四分之三。","layout":"donut","title":"骑行占比","value":75,"label":"每四次出行就有三次骑车"}`.
The usual image, theme, speech and subtitle settings apply. A shot's picture or clip keeps showing (a clip keeps
playing) behind the graphic, which then sits on a frosted card. Use plain text. A default still
shows the settled design. Give `still` an explicit time to inspect an entrance.

From the ViralFactory root, run `python3 scripts/components.py list` or `python3 scripts/components.py show flow`.
Preview with `python3 scripts/components.py sheet --style gold --ratio 16:9 --only flow,chat -o sheet.jpg`
(omit `--only` for all) or `python3 scripts/components.py clip flow --ratio 9:16 -o flow.mp4`.

**Adding one**. Create `components/name.js` starting with `MG.register(declaration, build)`.
Use [flow.js](components/flow.js) as an example. The first argument is strict JSON with
`name` (filename stem, lowercase letters, digits and underscores, starting with a letter),
`zh`, `purpose`, `fields`, `example` (a full shot), and optionally `reveal` and `settle`.
Fields require a `type` of `string`, `number`, `boolean`, `array` (with `of`) or `object` (with
`fields`). Use `optional:true`, `min` and `max` (value, characters or item count), `enum`,
`note` and, for arrays, `descending` (numeric field name). Run `python3 scripts/components.py catalog`
to refresh the index. Discovery, validation and render keys need no edits.

**Drawing**. The builder receives one object. Compose the `wide` and `tall` views separately.
Use `S` for the shot, `D` for the film and `svg` for a subtitle-safe area of `w × h`
(1600 × 640 wide, 900 × 1200 portrait). [components.js](components.js) supplies `group`,
`rect`, `dot`, `path`, `text(parent, value, x, y, size, maxWidth)` and `count`. Use theme
colours `fg`, `bg`, `a`, `b`, `on` (text over a), and fonts `var(--ft)`, `var(--fb)`, `var(--fn)`.
The page helpers `el`, `sv`, `img`, `px`, `W`, `H`, `ease`, `back`, `clamp` and `prog` are also available.

**Timing**. With `"reveal":"items"` (default), each item's `label`, `text` or `value` cues its
entrance. Alternatively name one shot field, e.g. `"reveal":"value"`. Declare `at` in the
item or shot for manual seconds. Allow `settle` seconds for the final entrance. Call
`enter(node, at(i))`, `trace(path, at(i))` or `tween(at(i), seconds, (progress, t) => …)`.
Indices start at zero. These handle look speed, short shots and stills. An optional returned
function receives shot seconds on every seek (`dur` when `still`). Keep drawing deterministic.

#### Reasoning board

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

See [field limits](components/CATALOG.md#board--推理画板) and the
[ten-line example](../../skills/case-board/examples/night-ticket.json).
To declare mixed items in another component, use an object with shared `fields` and
a `kinds` mapping from each allowed `kind` to that kind's additional field declarations.

## 3. Pictures

Give each shot (or `items` entry) that needs a picture a `search` (English finds more; a word
layout's picture goes behind its words, a `route`'s is its map), then:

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
   (CC BY, CC BY-SA…; public domain and CC0 need none). The credits stay off the picture: `vf make` writes
   them all, shot by shot with each page, to `cite.md` beside the film, and `vf publish` puts it in the
   package (`"credits": "screen"` at the top of explainer.json draws the line small at the bottom right, over a
   look's bars). Set `focus` if the subject is off-centre. A pick that does not exist changes nothing
   and says which ones do.
4. **Review every pick in its shot** (`explainer.py still PROJECT s03`, at full size: the subject, the crop,
   the words over it) and record a verdict for each: `vf.py review PROJECT s03=ok s05=cut:0.3,0.4
   s07=alt:2 s09=search:"night city skyline"`. `ok`: it fits. `cut:X,Y[,ZOOM]`: the right picture, framed on
   its subject (X,Y shares of the picture, 0,0 its top left; ZOOM 1–4 for a shot's own picture): sets `focus`
   and `zoom`. `alt:N`: candidate N of the same search instead (it then needs its own verdict). `search:WORDS`:
   nothing fits; the slot searches again with these words (`vf.py pictures PROJECT --only s09`, pick, review).
   A verdict belongs to that picture: a new pick needs a new one. `vf.py review PROJECT` alone lists the picks
   and their verdicts. `vf.py plan` shows no card while a picture picked from a search has none; the user's own
   pictures and clips need none.

Single searches by hand: `search_media.py images "<query>" --out media/search/<shot>`.

**Moving clips.** A shot's own picture can be a clip instead (an animal moving, a machine
working, waves, a street, a rocket leaving): a few per video lift it a lot, where the line is
about something that moves. `explainer.py pictures PROJECT --videos --only s04,s07` searches
clips with each shot's `search` (Pexels with its key, else Wikimedia Commons: free licences
only, 90 s at most); the sheet shows each clip's poster and length. Look at it the same way,
then `pick` as usual: a clip sets `video` (the clip) and `image` (its poster, for previews),
with the credit. The clip plays from its start, or from `video_start` (seconds) if the good
part comes later; one shorter than the shot plays a little slower, then holds its last frame.
`video_speed` (0.25–4) plays it faster or slower than that (a filmed template's fit sets it).
A shot's `shade` (0–1) sets the dark shade over a photo or clip (0 none: filmed footage as it is).
Items cannot hold clips. The footage moves by itself, so the shot's `motion` defaults to
`none` (a framed clip, in a `split` or `headline`, still drifts a little). Upright and square clips fill a portrait frame; a wide clip fills it only by cropping to
its middle third (set `focus`), so give a wide clip a layout with a framed picture (`split`,
`headline`, `number`) or a landscape video. Picking a picture for the shot again drops the
clip. Clips are big (5–50 MB each): search only the shots that need one.

If nothing fits after two or three queries, make one with the image model (say so in the
credit: "AI 生成") or ask the user for theirs. A picture of a real event or person must be
real, not generated.

## 3b. The user's own pictures and clips

When the user gives pictures or clips of their own, they are the film's best material: they show
the real thing, and nobody else has them. `vf.py new … --media FILES_OR_FOLDERS` (a folder gives the
files in it, by name) or `vf.py mine PROJECT FILES` copies them into `media/mine/` (a phone photo
turned upright; a picture over 3840 px, a clip over 2560 px or one the browser cannot play made
lighter), lists them in explainer.json `"mine"` (`n`, `file`, `kind`, `w`, `h`, `name`; a clip also
`seconds`, `poster`, `sound`) and makes one sheet, `media/mine/sheet.jpg`: pictures numbered, six to
a row; each clip on a row of its own, a few moments across it labelled `N @12s`.

1. **Look at the sheet** (and at any picture you need closer) before writing. Note what each one
   shows, where its subject is, and whether it is upright or wide. The facts come from them: do not
   write what the pictures do not show or the user did not say.
2. **Write around them.** With a topic, give the user's pictures the shots they fit; with none,
   find the story the pictures tell and make that the topic, in the skill's way of telling it. Use
   every one that serves the film, in an order that tells it; leave out a blurred or repeated one and
   say so.
3. **Put them in.** `vf.py pick PROJECT s03=mine:2 s05=mine:4@12.5 s07.2=mine:1`: number 2 as shot
   s03's picture, clip 4 from 12.5 s (it plays from its start without `@`), picture 1 as the 2nd item
   of s07 (a clip in an item becomes a still of it). The user's own need no credit line. Any shot
   whose layout shows a picture can take one; `search` is not needed.
4. **Frame them.** An upright picture in a landscape film, or a wide one in a portrait film, is
   cropped hard when it fills the frame: give it a framed layout (`split`, `headline`, `number`,
   `grid`) or set `focus` on its subject. Clips play muted under the voice.
5. **Fill the rest** with searched pictures (section 3) only where the user's do not cover a line.
   `vf.py status` lists the user's pictures and clips no shot shows yet.

## 4. Build, look, deliver

```
explainer.py check PROJECT                    what is missing
cn_digits.py PROJECT                          the subtitles whose numbers show as digits
explainer.py still PROJECT s03                one frame to look at (render/still-s03.jpg)
explainer.py plan PROJECT                     the creation plan: a still per shot, storyboard sheets, a card
explainer.py apply-plan PROJECT [CARD]        the user's edits on the plan card into explainer.json
explainer.py build PROJECT [--via PREFIX]     voice + render + project.json
explainer.py qa PROJECT [--only s03]          measure the words of shots drawn before the check (render/qa.json)
editor.py PROJECT                             the editable result
```

Before building, show the user the plan (`vf.py plan`): every shot as a still with its time, its line and its
`brief` (one plain sentence a shot may carry: what is on screen and what happens), the story's logline and
retell from story.md, the length and the sound, as storyboard sheets in `plan/`, the film's first three seconds
as `plan/opening.jpg` (a frame every half second), and a 创作规划 card in the editor. Build only after the user's
yes; `vf.py make` waits for it. For a script you wrote, `vf.py plan --draft` first (no card) and have a fresh
viewer judge the opening and the sheets ([references/viewer-review.md](../../references/viewer-review.md)).

**What the plan waits for.** `vf.py plan` shows no card, and lists what to fix, while `check` finds a problem,
the skill's own checks fail (skill.json `checks`: how many shots, how long a line, story.md first, a `brief` on
every shot, the hook's length `hook_chars`, the first `"beat": "payoff"` starting by `payoff_by` seconds, the
middle shot's length `median_shot`; `explainer.py check` reports them too; [skills/README.md](../../skills/README.md)), a picture picked
from a search has no verdict (section 3, step 4), a shot still carries the user's `picture_note`, or the user's
edits on the last card are not in yet. A line too long for the skill is split into two shots at a natural pause,
one too short merged with its neighbour (only the last line, an ending beat, may be short).

**The user edits the plan on the card.** On each shot of the 创作规划 card the user can change the line in place,
delete the shot, merge it with the next one, or leave a note for its picture (换一张图：要夜景); then
「按修改重出规划」. The edits come back in the decision's `edits` and in the message, listed shot by shot (开始制作
with edits on the board starts nothing: it is held as a change). Run `vf.py apply-plan PROJECT`: it writes the
new lines, deletes and merges into explainer.json (a merge joins the two lines and keeps the first shot's picture
and layout; a merged silent shot's `duration` is the sum) and puts each picture note on its shot as `picture_note`.
Then give the changed shots a fitting `brief` (and title, if the words changed), answer each picture note (search
and pick again, which clears it, or change what the shot draws and delete the note), check, and `vf.py plan` again:
the old card's yes is gone (the lines changed), and the new card waits for a new one.

**The words on screen are measured.** While a shot is drawn, and for every plan still, the page measures each piece
of text on the shot's last frame (or the still's moment): cut off by the box it sits in, running out of the frame,
where the subtitles will go, covered by a picture or a filled box, or running into other text. Reading the page
changes no pixel and adds well under a second a shot. The findings (shot, kind, the words, where as shares of the
frame) go to `render/qa.json` (`plan/qa.json` for the plan); `vf.py make` and `vf.py plan` print them, `vf.py
status` lists the flagged shots. Fix each before handing over: shorter words or another layout, then `vf.py make
PROJECT --only s03,s07` and a still of each. A film drawn before the check: `vf.py qa PROJECT` measures it without
drawing it again.

From the yes on, the editor already holds the whole film: each shot its plan still for its estimated length, with
the subtitles of its line (the "live" project.json: written on the card's 开始制作, then kept up by the build). As
the voice comes in a shot takes its real length, as its pictures are drawn they replace the still, and as it gets
its sound it is finished; the editor shows each step by itself. Tell the user they can watch it fill in. While it
is live the editor takes no edits and no export; the build's last step writes the real project.json, which keeps
nothing of it. A film made before is never shown this way: a rebuild leaves the timeline as the user left it.

Look at a still of every new layout, style or theme before building everything. After `build`,
look at a frame of each shot (the editor's strip, or `frames.py board`): text that
overflows, a face cut off, a picture that does not match the line. `cues.py verify PROJECT` lists the words
on screen that came more than 0.2 s from the voice, those in clips drawn with `clips.py` included.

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

The voice runs where the TTS environment is (`vf.py setup --install --tts` makes one and it is found by itself; or VF_TTS_PYTHON); on a CPU a line takes about
5–10 seconds, so `--via` (a GPU through a scheduler) only pays for long scripts. Every encoder
runs with 4 threads (VF_FFMPEG_THREADS): ffmpeg's default of about 1.5 per core spends its time
in the kernel on a busy shared machine (measured: 100 times slower). A rebuild deletes shot
renders that neither project.json nor the editor's undo history points at.

**Another shape.** `vf.py reframe PROJECT NEW_PROJECT --ratio 16:9` (or 9:16, 1:1, 3:4, 4:3) copies
the film (lines, voice, pictures, clips, music, look) into a new project at the new size; `vf.py make
NEW_PROJECT` draws every shot again for it and says nothing again (the voice is reused). Then look at
a frame of every shot: a title broken with `\n` for a narrow frame, or a `focus` set for a tall crop,
may want changing in the new one. A skill written for one shape (its `ratios`) may need its look
adjusted for the other.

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
| a number shown wrong in a subtitle | that shot's `show` ({"<as said>": "<as shown>"}) |

A rebuild replaces the main track (trims and version picks made in the editor on the
shots); texts and music the user added are kept, and so are subtitles they rewrote.
