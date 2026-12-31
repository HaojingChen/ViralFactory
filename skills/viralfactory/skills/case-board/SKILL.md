---
name: vf-case-board
description: "推理画板（ViralFactory 技能）。把一件事的来龙去脉、钱的去向或一个原理拍成有红线和证据的讲解短片。Use for a narrated case review, visual investigation or business explainer where clues accumulate on a desk, corkboard or glass wall. Accepts a topic or script, 16:9 or 9:16. Requires ViralFactory with the board component."
---

# 推理画板 (case-board)

## Make a video with it

Use `vf` for `python3 <viralfactory>/scripts/vf.py`. Find the ViralFactory installation beside this skill or at `$VF_ROOT`. The work goes as in "The order of work" of the explainer guide (`<viralfactory>/types/explainer/README.md`): read that page first, then the board guide (`<viralfactory>/types/explainer/guides/board.md`). Where a rule below differs, the rule below wins.

1. Run `vf new DIR --skill case-board --topic "…"` or use `--script FILE` to preserve the user's words in order. Default 16:9, or add `--ratio 9:16`. If this skill is outside the installation, pass its path to `--skill`.
2. For a topic, choose the angle using `<viralfactory>/references/topics.md`, then outline `DIR/story.md` and run the checks in `<viralfactory>/references/story.md`. Under the outline record each source, date, unit, assumption and calculation. Use the board rules below to write `DIR/explainer.json`. Give each shot a spoken `line` and a `brief` describing what the viewer sees.
3. For prints use the user's local photos or an item-level `search`. Run `vf pictures DIR`, examine `DIR/media/search/sheet.jpg`, then `vf pick DIR s01.1=2` for candidate 2 on the first item. Keep source and credit. Inspect the crop with `python3 <viralfactory>/scripts/explainer.py still DIR s01` and record `vf review DIR s01.1=ok` or e.g. `s01.1=cut:0.45,0.6`. Check the whole project with `python3 <viralfactory>/scripts/explainer.py check DIR`.
4. For a script you wrote, run `vf plan DIR --draft`, follow `<viralfactory>/references/viewer-review.md` for fresh eyes, and fix unclear clues. Run `vf plan DIR`. Inspect the opening and board overviews, show the storyboard, and wait for the user's go-ahead. Apply card edits with `vf apply-plan DIR` and plan again.
5. After approval, `vf make DIR` creates `DIR/final.mp4`. Watch each board change, check the arithmetic, timing and subtitles, then share the film and script. Use `vf open DIR` to edit.

## How to write it

**The story** follows one question from a guess to a test to a turn. Give the viewer something small to track, such as one ticket, a parcel or a drop of water. Each new board answers one part and leaves a reason to examine the next.

- **Open the case.** Put the object and a surprising discrepancy on screen in frame zero. Reveal a consequence by second eight (`"beat":"payoff"`). Plant a detail the viewer can overlook, such as a ticket that includes transport.
- **Test the guess.** Give the obvious explanation a fair chance. Compare like periods or quantities. Show the missing constraint on a second board. A clipping quotes an actual document with its source. A sticky records a hypothesis. Attach a red line only when you can name the relationship in one to four characters.
- **Turn and close.** Revisit the planted detail (`"beat":"turn"`). Show the calculation or mechanism that changes the answer. Pull back to the connecting line, then close on the object from frame zero. Reserve a stamp for a verdict the evidence warrants.

Possible questions include 多卖一张票怎么少赚了, 一件退货为什么绕城三次, 雨停后水位怎么还在涨 and 书全还了为什么书架还是空的. Verify real claims, mark estimates, and distinguish a sequence from a cause. Label invented cases and figures on each board. Keep an unresolved link visibly uncertain.

Write 8–24 shots for a topic. Aim for 8–14 spoken Chinese characters per line at about five per second, with a 16-character hook at most and a median shot no longer than 3.2 s. A supplied script keeps its wording. Group **2–5 consecutive lines per board**. One clue or one action per line usually suffices. Three clear objects read well on a phone. Spend a fourth line connecting them or crossing out the guess.

## Board directions

Use `"layout":"board"` on every shot. Name the board once per shot with the same `board` id. Write only the arrivals in `items`. Set `surface` and `camera` on the first shot of the film. Pick a new id when the question changes.

- `desk` suits accounts, documents and side-by-side receipts. `cork` suits an investigation with physical prints and red thread. `glass` suits a mechanism or feedback loop drawn with arrows.
- `front` gives the clearest figures. `oblique` lends depth to a tabletop or wall. Set `move` on the first shot of the next board. Use `pan` to continue a thought, `cut` for a clean break, `whip` for the turn.
- Name the item's `label`, `text` or `value` in the line in order. Use `at` in seconds for a pause or an exact pen cue. Put opening artwork at zero. Give marks and links earlier targets. Use `aim` to hold on a detail and `"aim":"all"` for a reveal.
- Use `receipts` for a difference, `merge` for two premises, `loop` for a cycle and `metaphor` for a shared property. The [board guide](../../types/explainer/guides/board.md) and `python3 <viralfactory>/scripts/components.py show board` give the schema and limits.

## Look and voice

The voice is 曼波, the default of every skill (leave `--speaker` out; `instruct` and `tone` do nothing to it); the skill's own is Serena, conversational and slightly quick. Keep a 0.15 s gap, short subtitles and light effects. Slow down before the clue that resolves the opening. Check the first and last frame of each board in the delivery ratio. The vertical camera reads down the board.

## Example

[第五十一张票](examples/night-ticket.json) is a ten-line fictional calculation. The ticket includes a ride. One extra passenger makes a second bus necessary. Follow the three boards from sales to seats to the difference in earnings.
