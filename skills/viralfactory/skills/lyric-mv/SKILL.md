---
name: vf-lyric-mv
description: "歌词MV（ViralFactory 技能）：你的歌和歌词，做成一条动态歌词排版的 MV。把你的一首歌和它的歌词做成动态歌词排版 MV：歌词跟着演唱一个字一个字出现，关键词毛笔大字发光，其余小字大小混排、错落、竖排；左边是“正在播放”唱片卡，背后是模糊的封面、图片、视频或代码画的星空，切镜落在节拍上。整首歌就是声音，没有配音和字幕条。适合原创歌曲和 CC 授权歌曲。 Makes a lyric video (16:9/9:16, MP4, the length of the stretch of the song) from the user's own song and its lyrics: the words set as moving type, each character in as it is sung, cut on the beat, over pictures, footage or backdrops drawn by code. Use it when the user asks for a 歌词MV video, a video like its examples, or names this skill. Needs the ViralFactory runtime (vf)."
---

# 歌词MV (lyric-mv) — a ViralFactory skill

你的歌和歌词，做成一条动态歌词排版的 MV。把你的一首歌和它的歌词做成动态歌词排版 MV：歌词跟着演唱一个字一个字出现，关键词毛笔大字发光，其余小字大小混排、错落、竖排；左边是“正在播放”唱片卡，背后是模糊的封面、图片、视频或代码画的星空，切镜落在节拍上。整首歌就是声音，没有配音和字幕条。适合原创歌曲和 CC 授权歌曲。

## Make a video with it

The runtime is `vf`: `python3 <viralfactory>/scripts/vf.py`, where `<viralfactory>` is the
`viralfactory` skill (installed beside this one, or wherever `$VF_ROOT` points). If it is
missing, tell the user this skill needs ViralFactory installed; do not imitate it by hand.

1. Start: `vf new --skill lyric-mv --song SONG --lyrics LYRICS.txt` (or `--lrc FILE.lrc`)
   `--title "…" --artist "…"`, and `--start S --end S` for the stretch of the song (seconds). `--ratio` one of
   16:9, 9:16. Not installed? Pass this folder's path to `--skill` instead of the id. It copies the song
   in, measures it (beats; with the study environment, what is sung) and writes one timed `lyric` shot per line.
2. Check the timing: `python3 <viralfactory>/scripts/lyrics.py DIR --check`, line by line (below).
3. Set each shot by the rules below and the explainer guide (`<viralfactory>/types/explainer/README.md`,
   "Lyric videos"): its key words (`**…**`), `form`, `label`, picture, clip or backdrop.
4. Check it: `python3 <viralfactory>/scripts/explainer.py check DIR`, and look at a few shots:
   `python3 <viralfactory>/scripts/explainer.py still DIR s05 --at 3` (a JPG in `DIR/render/`).
5. Plan: give each shot a `brief` (one plain sentence in the user's language: what is on screen and what
   happens), then `vf plan DIR`: a still of every shot, storyboard sheets in `DIR/plan/` and a 创作规划 card
   in the editor's chat. Show the user the storyboard (outside the editor, the sheets' paths) and end your
   turn: make nothing before their yes (the card's 开始制作, or yes in words, recorded with `card.py decide`).
   On 要改, change what they asked and plan again.
6. Make it: `vf make DIR` → `DIR/final.mp4` (render, the song, export; a few minutes).
   `vf open DIR` is the editor: preview, change any shot, chat, export again.

Nothing costs money; only picture searches leave the machine, never the song. Show the user the film and the
timing table when done.

## How to write it

A lyric video (动态歌词排版) of **the user's own song**: the song is the whole sound track, and its lyrics come
in on screen character by character as they are sung, set as moving type — one or two key words big in a brush
(a script for English), the rest small in a serif — beside a now-playing card (the cover, the title, the artist,
a progress line), over a blurred picture, a clip, or a backdrop drawn by code. No voice, no subtitles, no sound
effects. 16:9 (or 9:16), as long as the stretch of the song: 60–90 s (a verse and a chorus) is the usual cut.

What the user brings, and what must be true:
- **The song file** and **its lyrics** (one sung line per line, exactly as the song has them; or an LRC). The
  lyrics on screen are always the song's own words: never rewrite, translate into, shorten or "improve" them, and
  never add words the song does not sing. You may break a long line into two at a phrase (`|`, or a new line in
  the lyrics file) and fix an obvious typo of the published lyrics to what is sung.
- **The right to use the song**: the user's own, or one under a licence that allows it (CC BY, CC BY-SA, CC0,
  public domain), with its credit. Ask when it is not clear. A commercial song the user does not own: say that
  publishing it needs the rights holder's permission, and make it only for their private use if they insist. Put
  the artist, title and licence in `song` (`title`, `artist`, `license`, `credit`, `source.page`); the card shows
  title and artist, and the credit goes in the post's description (`vf status DIR` lists it).
- Which part of the song: a verse and a chorus are best (`--start` a second or two before the verse's first
  word, so the intro card has time; `--end` after the chorus's last held note; the song fades out over
  `song.fade`, 3 s). Never end in the middle of a sung word.

Timing (check every line; this is what makes or breaks the film):
1. `vf new … --song … --lyrics …` times the lines by ear (SenseVoice) and lines them up with the lyrics; with an
   LRC it takes the LRC's times. Then run `lyrics.py DIR --check`: every shot, its place in the song, its line and
   what was heard sung in it, with an agreement score.
2. Read every row. Heard text that matches the line (homophones and 繁/简 differences are fine: 理想城 for 不相稱
   is the same singing) means the time is right. A row under 0.5, a line whose heard text belongs to the line
   before or after, or a `sung` longer than about 1 s per character: fix it. Play the song from `sung[0]`
   (`ffplay -ss 61.2 media/song/song.mp3`) if you can hear it; otherwise use the heard text of the rows around it
   and the song's structure (a repeated chorus is sung at the same pace).
3. Fix by hand in `explainer.json`: `sung` [start, end] and, if wrong, `words` (one time per sung character or
   English word; delete `words` to spread the characters evenly over `sung`). Then `lyrics.py DIR --cuts` places
   every cut on a beat again. Run `--check` once more.
4. A first word heard as nonsense (Rainbow heard as "ri ple" a second before "went by the window"): the line
   starts there, not at the first word that matched. Compare a line with its twin (a repeated phrase is sung the
   same length): a line much shorter than its twin has lost its first word.
5. Lines sung over each other (a backing voice): keep the lead line; leave the echo out.
6. A long instrumental stretch (more than about 4 s between lines): give it a shot of its own with no line
   (`{"layout": "lyric", "cut": 98.0, "video": …}`), so it is a picture moment and not an empty frame; it can
   bring in the next section's picture or clip.

Shots and type (one shot per sung line; the intro card is made for you):
- **Key words** (`**…**`): one or two per line, the words that carry the line's image or feeling (星球, 電子,
  afterglow, rainbow) — never a function word (的, 在, the, and). A line without one shows its first character big.
  A key word of four characters or more is too wide: mark two.
- **Forms** turn by themselves (`mix`, `stack`, `spaced`, `mix`, `vertical`, `quote` for Chinese; `script`, `mix`,
  `spaced`, `stack` for English). Set `form` by hand where the line asks for it: `stack` for a line with a short
  setup and a big payoff (如果只剩下 / **一個願**); `spaced` for a quiet, whispered line; `vertical` for a short
  Chinese line of 4–8 characters at a calm moment; `quote` for something said to someone; `script` for an
  English hook. Do not give two lines in a row the same form, except in a chorus that repeats a line.
- **Rows**: a Chinese line of more than about 10 characters breaks into two rows at its comma (or put `|` where it
  should break); an English line of more than about 30 letters, the same. Never more than two rows.
- `deco` (bars, dots, chevrons, none) turns by itself; leave it unless two neighbours look alike.
- `label`: a second line in the accent, only for a translation the user gives or asks for (an English line under
  a Chinese one). Not for decoration.
- `pos` [x, y]: only to move a line off something in its picture.

Pictures (the film's mood; one picture or clip a section, not a new one every line):
- The reference look: the song's cover (`song.cover`), blurred and darkened, behind every line, beside the card.
  Give `song.cover` a picture that fits the song (the user's own artwork first; else a free picture, credited).
- Sections change the picture: the verse on the cover, the chorus on a clip (`vf pictures DIR --videos --only s09`,
  then `pick`) or a drawn `backdrop` (`stars` for night and space, `bokeh` for warm city lights or love songs,
  `aurora` for dreamy songs, `dust` for quiet ones). Shots in a row with the same picture, clip or backdrop run on
  as one take across their cuts, so give a whole section the same one.
- Pictures follow the song's images (rain, sea, a window, stars), never a real person's face as the main
  picture, never a brand, never the reference video's or any music video's frames.
- `look.lyric.blur` and `dim` keep the words readable; a bright, busy picture needs `dim` 0.45 or more. A dark
  picture (space, night) needs the look's colour over it (`tint` about 0.6) so the frame stays a soft dusky
  colour and not black.
- A clip shorter than its section: `video_speed` 0.5–0.6 on every shot of the section, so it runs on and does not
  freeze; `video_start` picks its best stretch (the minute a time-lapse turns pink, not its grey start).

Before you make it: `explainer.py check DIR`; a still of the intro card, one `mix`, one `vertical` or `stack`,
and one chorus line (`explainer.py still DIR s05 --at <a second after its last character>`): no word cut off
or running into the card, every key word readable. After `vf make`: look at a frame at the start and at the end
of a few lines (the line should be fully in while it is still being sung, and gone before the next one).

What to avoid: lyrics that are not the song's; words on screen before they are sung or after the next line
starts; three big words in one line; a white, busy picture under white words; a film that ends mid-word.

**In English**: an English song needs no switch: its sung words are timed and set as they are (Latin
words in the look's `script` and `caps` fonts). Set `"language": "English"` only so the shots' own text
(an intro card's `label`) follows English defaults.

## Look and voice (already set by `vf new`)

- its own look (`explainer.look` in skill.json), from style `pop`; background solid #3c394c; fonts title brush, body serif, number serif; accent #f4a6c9
- no voice, no subtitles, no sound effects: the user's song is the sound (`song`, at full level; the export levels the film to -14 LUFS); each line is timed by the singing
- subtitles at most 14 characters a line
- 0 s between lines

## Examples

Finished scripts made with this skill: learn their look, their layouts and how a shot is built, never their words. One marked *older* was made before the opening and pace rules of references/story.md (its first seconds and its pace are slower than they now ask): take only its look.

- `examples/every-planet.json` — 每顆星球都在加速離去 (15 shots)
- `examples/afterglow.json` — Afterglow (10 shots)
