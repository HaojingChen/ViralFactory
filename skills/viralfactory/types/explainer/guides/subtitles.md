# Subtitles: breaks and digits

Part of the explainer guide ([README.md](../README.md)). Read it when a subtitle breaks badly or shows a number the wrong way.

## Where a subtitle breaks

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

## Numbers

**Numbers in subtitles.** Write `line` the way the voice should say it (一九〇〇年, 百分之五十点七,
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
