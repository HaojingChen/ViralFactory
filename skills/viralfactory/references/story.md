# The story: what makes a hit hold

A hit short video is not information handed over. It opens a question the viewer cannot leave
unanswered in the first second, takes them somewhere bigger or stranger every few seconds, turns at
least once where they did not see it coming, and ends on a picture that pays the opening off. The
look makes a video recognisable; the story makes it watched to the end and sent to a friend.

The commonest failure is a tidy list: "第30天…、第70天…、第100天…" or "首先…其次…最后…", each line
one mild, believable fact of the same size, no one pushing back, no turn, an ending that just
stops. Every line is true and nobody watches past the third second. Avoid that before anything else.

Every skill that writes its own script (`--topic`) follows this page. A user's own script
(`--script`, a recording, a song's lyrics, the user's own clips) is kept as they wrote it: there,
use only what they ask for (a sharper hook, a better order).

Before the story comes the topic and its angle: [topics.md](topics.md). A worn-out topic told the
usual way loses before the first line; the angle is half the hit.

## The first three seconds

In a feed, the viewer decides in one or two seconds. Whatever else the film does, its opening does
all of this:

- **Frame 0 is a finished picture.** The first frame is the cover the platform shows and the first
  thing a scrolling thumb sees: the hook's words and its picture are already on screen, not fading
  in. (The renderer draws the first shot with its entrance already played; do not hide the hook
  behind a slow reveal.)
- **The first line is the hook, not the topic.** A claim that sounds wrong, a number that does not
  fit, a stake for "你", a conflict: "3000年前的蜂蜜，现在还能吃", "撕掉三成，二维码照样能扫",
  "楼下的猫，在等人类变得比老鼠还小". Not "今天我们来聊聊……", not a date, not a definition
  ("苏轼，字子瞻"), not "据报道". At most 16 characters as said, so it is over in about three
  seconds.
- **Something moves within 1.5 s**: a cut, a number counting, an object arriving. A still frame for
  three seconds is a swipe.
- **The best picture early.** A cold open may start on the film's most outrageous image (the payoff
  of a later rung) and then go back: "一粒米，够一家人吃三天。这事要从人类开始缩小说起。"
- **The first payoff by 8 seconds**: the first surprising fact, the first consequence, the first
  number that lands. A set-up longer than that loses the room.

## Pace

- **A new picture every 2–3 seconds** in a voiced film. A shot is one picture, so a line is one
  clause, not a paragraph: most lines 8–16 characters (about 2–3 s said), none over the skill's
  limit. When a thought needs more words, split it into two shots, each with its own picture.
- **Speech of about 5 characters a second** in Chinese explainers: put the pace in the voice's
  instruct ("语速偏快，口语化") and keep `rate` near 1.0–1.1; leave pauses only before a reveal.
- **Neighbouring shots do different jobs** (a claim, then a picture of it, then a number, then a
  reaction); the same background or layout three times running reads as a slideshow.
- **Words on screen add, they do not repeat.** The title on a shot is the number, the contrast or
  the reaction the subtitle does not say; never the subtitle again in bigger letters.

`vf plan` measures what can be counted (the first line's length, the lines' lengths, the time to
the shot you mark as the first payoff) and shows no card while one fails; the rest is for your
eyes and the fresh viewer's.

## Before the lines: `DIR/story.md`

Outline the story first, in `DIR/story.md`, under these headings, in a page or less. Lines come
after, written from it.

- **角度** (the angle): the topic, and the one way of telling it that is not the usual one
  ([topics.md](topics.md)).
- **一句话** (the logline): who or what, what impossible or surprising thing, what is at stake, in one
  sentence. "撕掉三成，二维码照样能扫：它是怎么做到的？"
- **钩子** (the hook): the first line and what frame 0 shows.
- **问题** (the question): what keeps the viewer watching. In a 科普 the strange fact can be said at
  once; the question is then why, or how far it goes, and the ending answers that.
- **对手 / 倒计时** (what pushes back): an opponent, a deadline, a lock, a rule of nature, or the
  viewer's own wrong intuition. Without something that pushes back there is no story, only facts.
  Say how the viewer sees it: a counter, a character who reacts, a wall, the wrong answer on screen.
- **主角** (the viewer's stand-in): a person with a small, concrete life (28 岁，在城里送外卖), or,
  where the kind has no person (a ranking, a mechanism), the thing the viewer roots for.
- **升级** (the climb): how it gets bigger or stranger: rungs of scale (一个人 → 一座城 → 全人类 →
  太空), of strangeness (normal → odd → absurd), or of stakes. The last third is far bigger than the
  first.
- **反转** (the turn): the moment the obvious flips, with the shot that sets it up and the shot that
  pays it off. The best turn uses the story's own rule or fact against the viewer's expectation. A
  turn that comes from nowhere is a cheat; plant it early, in a line that seems to be about
  something else.
- **结局** (the ending): answers the question, bigger or kinder or cleverer than expected, then calls
  back the opening in one small image. The last line is short. A question to the viewer is welcome
  ("你猜第一名是谁？" "你最想先试哪一个？"): it is what fills the comments. No channel name, no "关注我".
- **一句转述** (the retell): how a viewer would tell a friend about it in one breath. If you cannot
  write this line, the story has no centre yet.

A long film (over about 90 seconds) adds:

- **墙** (the low point): what the change cannot fix, so that for a while the other side seems to
  win, at about 55–70% of the film.
- **回旋梗** (the running gag): a character or an object that comes back at each milestone with a
  stronger reaction. It keeps the pace and gives the viewer a face to read.
- **More turns**: 2–3, the second flipping the first.

## Imagination is the point

- Push the premise to where it gets wild: ask "然后呢？" three more times than feels safe.
- The rule is strict, its consequences are free. The starting world (today's numbers, the science
  as it stands) and any arithmetic are right; what follows may be invented, exaggerated and funny,
  as long as it follows. Wrong facts break trust; tame consequences break attention.
- Concrete beats abstract: "一张纸对折42次，能碰到月亮", not "指数增长非常惊人". Every line is a picture.
- Every line should make the viewer pull a face: wonder, fear, a laugh, relief. A line that only
  informs is a line to cut or to sharpen.
- The most counter-intuitive fact you have goes first or into the hook, never the middle; a strong
  fact in the middle of the film is a strong fact few will see.
- Kind, clever and surprising beats cruel. The clever way out is the one people share.

## By kind

- **推演 / 假如** (what-if): a rule changes one thing; something makes the change matter (an
  opponent, a clock, a danger that grows with the rule); the climb reaches the scale of the world;
  the rule itself makes the turn. The skill lists several engines; do not tell every 假如 the same way.
- **科普 / 讲解** (why something is so, how something works): a mystery. The strange fact first, as a
  claim that sounds wrong ("章鱼，有三颗心，一颗还会在游泳时停跳"); the answer the viewer would give,
  and why it fails (that wrong intuition is the opponent); the clue; the reveal that flips the
  obvious; then the viewer's own life, bigger than they thought (你每次扫码，都在做一次纠错).
- **辟谣 / 悖论** (a myth or a fallacy): state the trap as convincingly as you can, so the viewer falls
  for it; work it like a detective; the catch is the turn; end on why so many fall for it.
- **历史故事** (a person, a place, an event): open on the most dramatic moment (a sealed door opens, a
  fleet burns), then go back; a person who wants something and an obstacle; a decision with a cost;
  the ending is what it changed, and one human detail. The textbook facts are the background, not
  the story; the loss, the theft, the gamble are the story.
- **榜单** (a ranking): a countdown where each entry outdoes the last; invite a guess before No. 1
  ("先猜猜第一是谁"); one entry breaks the pattern; No. 1 is beyond what the viewer guessed; the ending
  puts the viewer on the same scale.
- **学习 / 方法** (a method, a habit): a pain the viewer knows, a promise, a payoff that comes faster
  than they expect, and one thing to try today.
- **资讯 / 一分钟看懂** (news, a rule): the question everyone is asking, the hidden turning point, what
  it means for "你".
- **深度解读** (an industry, a price, a company): a figure that does not fit ("一片指甲盖大的芯片，比同等
  重量的黄金贵一千倍"), the obvious explanation and why it is not enough, the hidden machine behind
  it, and what it means for the viewer's money or job.

## The checks

Read `story.md`, then the finished lines, against these. Rewrite until every answer is yes; say in
your reply to the user which one was hardest. Then have the storyboard looked at by a fresh viewer
([viewer-review.md](viewer-review.md)): your own yes is not enough.

**Every film** (the short checks):

1. **Hook**: is the first line, at most 16 characters, a claim, a number or a stake (not a topic, a
   date or a definition), and is frame 0 a finished picture of it?
2. **First payoff**: does the first surprise land within about 8 seconds?
3. **Pushback**: is there something the viewer wants beaten or proved wrong (an opponent, a clock,
   their own wrong guess), and do they see it on screen?
4. **Turn**: is there at least one moment the obvious flips, set up earlier?
5. **Pace**: a new picture every 2–3 seconds; no two neighbouring shots doing the same job; the words
   on screen adding to the subtitles, not repeating them?
6. **Ending and retell**: does the ending answer the hook and call back an early image, with a short
   last line; can you write the one-breath retell, and would you send it to a friend?

**A film over about 90 seconds** also:

7. Does the scale grow: is the last third far bigger, stranger or higher-stakes than the first?
8. Is there a low point, where it looks lost or wrong, before the turn?
9. Does the 主角 (or the thing the viewer roots for) end somewhere different from where it began?
10. Does a character or an object come back with a stronger reaction each time?
