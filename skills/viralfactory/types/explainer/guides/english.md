# English films

Part of the explainer guide ([README.md](../README.md)). Read it when the film's language is English.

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
in a skill's rules is about two-thirds as many words: a line of 15 characters ≈ 10 words; a title row of 2–8
characters ≈ 1–4 words); the voice reads about
170 words a minute, so a 60-second film is about 150–170 words. Titles 1–4 words a row, `\n` between rows, the key
word in `**…**`. `kicker`, `title`, `label` and item names are in English too. Numbers in digits as they should be shown (500 million, 1,300, 3.9%, 1969); units as words
(kilometers, not km) so the voice says them right; `|` still marks where a subtitle may break. Read what the voice
was heard to say (`voice/cache/*.times.json`, "text") for a word it got wrong.
