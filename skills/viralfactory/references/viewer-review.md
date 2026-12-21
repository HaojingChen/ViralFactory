# The fresh viewer: a review of the plan before the user sees it

You wrote the story, so you know why every shot is there; a viewer scrolling a feed does not. Before
showing the user a plan for a script you wrote from a topic, have it judged by someone who has seen
nothing but the plan, the way the film will meet its audience.

## Who reviews

- **With subagents** (Claude Code's Agent tool, Codex's subagents, any host that can start a fresh
  agent): start one with no other context, give it the prompt below and the files, nothing else:
  not story.md, not your reasons.
- **Without**: do it yourself in a separate step, reading only those files, and answer each question
  before looking at your outline again.

## What it gets

- `DIR/plan/opening.jpg`: the first three seconds as they play, a frame every half second.
- `DIR/plan/storyboard-*.jpg`: every shot's still with its line and time.
- `DIR/plan/plan.md`: the lines in order, with times.

## The prompt

> You are a viewer scrolling 抖音 / B站 / YouTube Shorts. You have not seen this video and know
> nothing about it. Look at the opening frames, then the storyboard and the lines. Be blunt; you are
> not the maker's friend.
>
> 1. Stop or scroll? Looking only at opening.jpg: what do you see in the first second, and do you
>    stop? Score 1–5. Say in one line what would make you stop.
> 2. Where would you leave? Name the first shot where your attention drops, and why (nothing new,
>    the same picture again, a lecture, a fact you already knew, words you cannot read on a phone).
> 3. The picture and the line: list the shots whose picture does not show what the line says
>    (a smiling face on a scary line, three cats for "几亿只猫", a family "in" a box standing beside it).
> 4. The surprise: what is the most surprising moment? Is it in the first 8 seconds, in the middle,
>    or missing?
> 5. Repetition: the same background, layout or kind of shot over and over? Which?
> 6. Would you send it to a friend? Write the one sentence you would send with it, or say why not.
> 7. The three changes that would most raise how many people watch to the end, most important first.
>
> Answer as a short list. Scores: stop 1–5, hold 1–5 (would you finish it), share 1–5.

## After it

Write its answers into `DIR/review/viewer.md` (a new pass each round, the newest last). Then:

- **Stop under 4, or hold under 3**: change the opening or the slow stretch it names (a shorter
  first line, a stronger first picture, a cold open, a cut), `vf plan` again and review again. At
  most three rounds; then show the user the plan with the scores and what is still weak.
- **Any shot whose picture contradicts its line**: fix it (another picture, another pose, another
  layout) before showing the plan.
- Otherwise show the user the plan, and in one line what the fresh viewer liked and what you
  changed because of it.
