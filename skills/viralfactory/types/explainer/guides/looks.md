# Looks: styles, theme and look keys

Part of the explainer guide ([README.md](../README.md)). Read it to choose another look than the skill's, or to write one.

## Styles

`style`, for the whole video (one look; do not mix):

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

In the twelve deep-dive looks (`gold` to `chalk`) `chart` sits on a tilted card (give the key bars a `tag` and the
chart a `cite`), `quote` can show who said it (`items`: their photo, name, title), and three more layouts are there:
`table` (then vs now, the last column lit), `banner` (a chapter card) and `map` (data bubbles on a dark map). Pictures
with a dark area behind the words suit them best.

A film takes its skill's style; `vf.py new … --style navy` starts it in another one (a skill lists the other looks it
offers in skill.json `styles`, e.g. `["gold", "navy", "ink"]`; the skill's own `look`, if any, is then left out), and
changing `style` in explainer.json later redraws every shot with the voice kept.
`brand` and `date` (top level, e.g. "3月8日"; no date unless set) fill the `news` header. `theme` overrides the style's
colours: `bg`, `fg`, `accent`, `accent2`, `muted` (e.g. the user's brand colour as
`accent`). The style also sets the subtitles' look; `subtitles.style` overrides it.
`paper`, `bold` and the deep-dive themes need the fonts: `vf.py setup --install` once (or `types/explainer/fonts/get-fonts.sh`).

## The `look` block

`look` (top level, optional): a skill's own look, as data. It starts from a style (`base`)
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
| `lyric` | how the `lyric` layout sets a song's words ([lyrics](lyrics.md)) | `card`, `fonts`, `glow`, `blur`, `dim`, `tint`, `size`, `region`, `forms`, `deco`, `backdrop` |

`vf skill study` measures a reference and writes the measurable part (`look-draft.json`:
colours, subtitle place and size, background kind, a window, bars); `explainer.py check`
validates a look; `vf skill compare` puts a trial beside its reference.
