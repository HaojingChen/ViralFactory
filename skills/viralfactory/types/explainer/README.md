# Type: explainer (口播讲解)

A voice reads a script; every line is one shot; each shot is a code-drawn layout (a big title, a
figure, a quote, a chart, steps, a map, a picture…) over the shot's picture or clip, with subtitles
along the bottom, sound effects where things land and the sound levelled to -14 LUFS. No video model
is needed, and every word stays editable. Use it for knowledge and news explainers, 冷知识, lists and
rankings, product explainers, a reading of the user's own text.

**When two rules disagree**, the first of these wins: what the user asked for; the skill's own SKILL.md
(`skills/<id>/`, or `$VF_HOME/skills`; it knows its kind of film); this guide; the pages in
`references/`. A skill's rule replaces the general one, it does not add to it: a skill that says "no
`cover`" has none, whatever is written here. Four things no skill or page switches off: facts are true
and sourced, a real person or event is shown with real pictures, licences are kept, a voice is cloned
only with its owner's consent.

This page is all an ordinary film needs. Open another only when its case comes up:

| Case | Page |
|---|---|
| a flat drawn scene with people and things (`scene`), a counter in the corner (`hud`) | [guides/scenes.md](guides/scenes.md) |
| a motion-graphics component as a layout (ring, race, gauge, chat, calendar, flow…) | [guides/components.md](guides/components.md), [the catalog](components/CATALOG.md) |
| a reasoning board (`board`) | [guides/board.md](guides/board.md) |
| a clip you draw by code for a shot | [guides/drawn-clips.md](guides/drawn-clips.md) |
| a song's lyrics (`lyric`) | [guides/lyrics.md](guides/lyrics.md) |
| an English film | [guides/english.md](guides/english.md) |
| the user's own pictures, clips or recorded voice | [guides/own-media.md](guides/own-media.md) |
| another look than the skill's, brand colours, a look of your own | [guides/looks.md](guides/looks.md) |
| another voice, its pace or feeling, music, sound effects | [guides/sound.md](guides/sound.md) |
| a subtitle that breaks badly or shows a number the wrong way | [guides/subtitles.md](guides/subtitles.md) |
| `vf plan` shows no card, the user edited the card, a text check fails | [guides/plan.md](guides/plan.md) |
| words over the whole film, a presenter's picture, export settings, the film in another shape | [guides/extras.md](guides/extras.md) |

## The order of work

`vf` is `python3 scripts/vf.py`; DIR is the project folder that `vf new` prints.

1. **Start.** `vf new --skill ID` with one of:

   | The user gives | Start with |
   |---|---|
   | a topic or a question | `--topic "…"`; you write the script |
   | a script | `--script FILE`: their words kept, only split into lines |
   | a recording of their voice | `--recording FILE` ([own-media](guides/own-media.md)) |
   | their own pictures and clips, with or without a topic | `--media FILES_OR_FOLDERS` ([own-media](guides/own-media.md)): look at the sheet first, build the film around them |
   | a reference video of this kind | the closest `style`, its colours in `theme`, its rhythm and layouts, not its words; to keep the form for more films, make a skill ([skills/MAKING.md](../../skills/MAKING.md)) |
   | a finished film, wanted in another shape | `vf reframe DIR NEW_DIR --ratio 16:9`, then `vf make NEW_DIR` ([extras](guides/extras.md#another-shape)) |

   `--ratio` one of the skill's, `--style` another of its looks, `--language English`. Read the skill's
   SKILL.md now (`"template"` in explainer.json is its id).
2. **Story and script** (section 1): the angle, `DIR/story.md` (the facts and where each comes from under the outline),
   then the lines.
3. **Shots** (section 2): in `DIR/explainer.json` each line gets its layout, its words on screen, a
   `search` for its picture and a `brief` (one plain sentence in the user's language: what is on screen
   and what happens). `python3 scripts/explainer.py check DIR` lists what is missing.
4. **Pictures** (section 3): search, look at the sheet, pick, look at each pick in its shot, record a verdict.
5. **Plan**, the one confirmation. For a script you wrote, `vf plan DIR --draft` first: a fresh viewer judges
   it ([references/viewer-review.md](../../references/viewer-review.md)), you fix what they flag. Then
   `vf plan DIR`: stills, storyboard sheets in `DIR/plan/`, `plan/opening.jpg` (the first three seconds) and a
   创作规划 card. Show it and end your turn; make nothing before the user's yes (the card's 开始制作, or yes
   in words, recorded with `card.py decide`). 要改: change it, plan again. 按修改重出规划: `vf apply-plan
   DIR`, give the changed shots their brief and picture, plan again. When the user handed it all over
   (你定、直接做), do not wait: `vf make DIR --yes`.
6. **Make**: `vf make DIR` → `DIR/final.mp4`: voice, render, subtitles, sound, export. Then section 4: read what
   it prints, look at a frame of every shot, fix, and only then hand it over.
7. **Hand over**: the film, where to change it (`vf open DIR`, or 我的作品 → 在编辑器打开), and the script
   shot by shot. Changes afterwards: section 5.

Nothing here costs money; only picture searches leave the machine.

## 1. The script

- From a topic, the script starts as a story outline in `story.md` ([references/story.md](../../references/story.md)):
  the angle ([references/topics.md](../../references/topics.md)), the hook and frame 0, the first payoff by 8 s, what
  pushes back, the turn, the ending; then the lines, checked against its checks. Facts stay right; what is built from
  them is told to be watched to the end.
- One line = one shot = one picture: mostly 8–16 Chinese characters (2–3 s said), a new picture every 2–3 seconds.
  Split longer sentences, each half with its own picture. Mark the shot where the first surprise lands
  `"beat": "payoff"` (`vf plan` checks it starts early; the skill's `checks` say how early).
- **Length.** The default voice (曼波, at the rate `vf new` sets) reads about 5 characters a second over a whole film,
  pauses included (measured on 24 films: 4.7–5.6). So 45 seconds is about 230 characters, 60 seconds about 300,
  90 seconds about 460. `explainer.py check` counts the script and says how long it will be and how much is missing: go by it, not by your
  own count. Only when the user asked for another length does `"seconds": [least, most]` in explainer.json replace
  the skill's range.
- The first line is the hook (a question, a surprising number, a claim); the last line a call to action or a one-line
  takeaway. The first shot starts already settled (its entrance played before frame 0), so frame 0 is the cover a feed
  shows: put the hook's words and picture there.
- The words on a shot come in as its line says them (section 2, "Words on cue"), so the line names what the shot shows.
- The default voice says every line one way: feeling comes from the words, the punctuation, short lines and
  `pause_after`. A preset voice can also be told how to say a beat (a shot's `tone`): [sound](guides/sound.md#voice).
- Numbers in the line as they are said (五百克, 一九〇〇年, 百分之五十点七): the voice reads the line and its subtitle
  shows digits (500克, 1900年, 50.7%). In the layout, figures (500克).

## 2. explainer.json

`vf new` writes a starting file, one shot per sentence. Fill every shot (format in
`python3 scripts/explainer.py --help`):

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
| `scene` | a flat (MG) illustration of a moment: a place, people doing something, the things in it, prices and signs; for 假如 / what-if stories, everyday-life explainers, any shot a photo cannot show | any of `set`, `people`, `props`, `tags`, `screen`, `title` | `kicker` (a topic tag, top left), `sign` (the shop's sign), `planet`; [scenes](guides/scenes.md) |
| `lyric` | one sung line of a song as moving type (a lyric video; needs `song`, [lyrics](guides/lyrics.md)) | `line` (the words as sung), or `title` (an intro or outro card), or neither (an instrumental stretch: the picture alone) | `sung`, `words`, `cut`, `form`, `deco`, `label` (a translation), `pos`, `image` or `video`, `backdrop` |

Any [component](components/CATALOG.md) is a layout too: its name in `layout`, its fields on the shot.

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
  A shot that names something late opens on what is known already, not on a bare page. A picture gives an answer away as
  well: keep it for the shot whose line says it.
- **Subtitles** are cut at punctuation, so a long `line` reads better with a comma where a viewer would pause; where
  none belongs, a `|` in the line marks the break (not read aloud, not shown). `"show": {"三分之一": "1/3"}` on a shot
  shows that piece of its line as written there. `subtitles: false` on a shot leaves its line without subtitles (a hook
  whose title already shows the same words).
- Vary the layouts: no two `quote` or two `list` shots next to each other. Unless the skill says otherwise, most
  shots are `photo` or `split`: people want to see the thing.
- `motion` for pictures: `push` (default), `pull`, `left`, `right`, `up`, `down`, `none`. Every picture
  drifts so, eased and at the look's `speed`: full-frame, in a `split`, `grid`, `compare`, `rank`, `headline`, behind words.
  `focus` [x, y] (0–1) keeps a face or the subject in frame on a portrait crop. `zoom` (1–4)
  shows a detail: the picture that many times larger around `focus` (a seal, a few characters of
  a calligraphy, a face in a crowd), so one picture can give a wide shot and then a close one.
- `transition` on a shot: how it comes in (overrides the look's), e.g. `dissolve` inside a topic and `cut` where a new
  point starts. `pause_after` lengthens the silence after a line (a beat before a reveal).
- **No voice** (`"voice": {"off": true}`): the subtitles carry the script over the music (music is needed:
  `vf music`). A shot stays up as long as its line takes to read: `read_cps` characters a second (5.5; in English letters and digits, 14) plus
  0.4 s, at least `read_min` (1.6 s), or its own `duration`. Write the line as it should be read, numbers in
  digits; keep a line to 8–22 characters, one point each.
- `style` is one look for the whole film, set by the skill (`vf new … --style ID` for another it offers): `pop`, `news`,
  `paper`, `neon`, `bold`, `minimal`, `cinema`, and the deep-dive looks `gold`, `navy`, `hand`, `terminal`, `dossier`,
  `ink`, `glass`, `graphite`, `lime`, `night`, `pixel`, `chalk` ([looks](guides/looks.md)). Voice, music and sound
  effects are set too ([sound](guides/sound.md)); leave them unless the user asks.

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

## 4. Look, fix, deliver

- **What `vf make` prints.** The page measures every piece of text on each shot (cut off, out of the frame, under the
  subtitles, covered, running into other text; `DIR/render/qa.json`); the voice is listened to (a take that is wrong or that nobody
  likes: `python3 scripts/voice.py make DIR --again s03`); the finished film is
  looked over from end to end. Fix each finding (shorter words, another layout), `vf make DIR --only s03,s07`, and look
  at a still of each. `vf status DIR` lists what is open and what comes next.
- **What only eyes see.** Before making: a still of every new layout or look (`python3 scripts/explainer.py still DIR
  s03`, `--at 4.5` for a second or a phrase). After: a frame of every shot (`frames.py board`, or the editor's strip): a
  face cut off, a picture that does not match its line, a panel that stays bare.
- **Timing.** `python3 scripts/cues.py verify DIR` lists the words on screen more than 0.2 s from the voice.
- While it is being made, the editor holds the whole film as the plan's stills and replaces each shot as it is done: tell
  the user they can watch it fill in.
- The voice is made by `vf make`, after the yes. Making it earlier (`python3 scripts/explainer.py voice DIR`) is only worth
  it to check the cues or to draw a clip to its words; later only the lines that changed are said again.
- The voice needs its environment (`vf setup --install --tts`); on a CPU a line takes about 5–10 seconds, so `--via` (a GPU
  through a scheduler) only pays for long scripts. Every encoder runs with 4 threads (VF_FFMPEG_THREADS), which is far
  faster on a shared machine than ffmpeg's default.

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
