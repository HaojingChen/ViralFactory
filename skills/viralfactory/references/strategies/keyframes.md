# Strategy `keyframes`: a first picture, maybe a last, and words

The model gets the first frame of the shot (and, where it takes one, the last) and a
prompt. Nothing carries the motion: the model invents it from the words. This is the
loosest way to recast, and the one almost every video model supports.

**Shipped:** Wan 3.0, MiniMax H3, Seedance 2.5 and 2.0, Runway Gen-4.5 (all `docs`). None
was run by this skill for a recast.

## When to use it

- No model with a motion input can be reached.
- Shots where exact timing does not matter: a slow push-in on a still figure, a held
  reaction, an establishing shot with a small person in it.

Not for shots with speech (lips will not match the sound), choreography, hits on a beat,
or interaction between people. Say in the confirmation pack that timing will follow the
original only loosely, and which shots that affects. If the picture truly never moves, it
is a `still` shot and needs no model at all.

## Inputs

| Role | What you prepare | Notes |
| --- | --- | --- |
| `anchor` | The shot's first frame, repainted. Where the model has a last-frame input, also the shot's last frame, repainted. | `guides/<shot>-f00000-guide.png` and `guides/<shot>-f<last>-guide.png`. |

On most models first/last-frame mode cannot be combined with reference pictures or videos
(the card's `rules` say). Then there is no character picture in the request: identity is
whatever the two anchors show, so they must be the best frames you can paint, and the
face in them must be large enough to read.

A last frame is worth its cost: it pins where the motion has to arrive, which is the
only timing constraint this strategy has.

## Windows

One shot per request. A shot longer than the model's maximum is split at a pause, each
part with its own first (and last) frame; the last frame of one part is the first frame
of the next, so the seam matches.

The model returns whole seconds or its own frame count, rarely the shot's length:
`conform.py` takes the start of the output for the shot's length and never stretches it.
An action that arrives late is cut off; ask for it to finish early ("within the first
2 seconds, then holds").

## Prompt

Here, and only here, the prompt describes motion: it is the only carrier. Keep it to what
the original shot does, in order, with rough timing: who moves how, and what the camera
does. The contract still holds: no description of the original people, and nothing about
the new character's look, which the first frame already shows.

```text
【主体的动作，按先后顺序：谁在哪里做什么，约在第几秒】。【镜头运动：固定 / 缓慢推近 / 向右平移…】。动作在【X】秒内完成，之后保持结束姿势。画面中不新增人物。
```

```text
【What the subject does, in order: who, where, what, at about which second】. 【Camera: locked off / slow push-in / pan right …】. The action completes within 【X】 seconds, then holds the final pose. No one is added.
```

Refer to people by position ("the person on the left") or by what the first frame shows
of the new character. Check the card's `prompt.max_chars`: some of these models read only
a short prompt.

## What to check, beyond the usual

| Look for | Where |
| --- | --- |
| Motion that differs from the original in kind, not just timing: the wrong hand, the wrong direction. | A strip, original over result, every 0.5 s. |
| Sync with the sound: steps, impacts, any open mouth. | Against the original at the same frames. |
| Identity drifting away from the first frame as the shot goes on. | Likeness rows, the last second most of all. |
| A jump at a seam between two parts of a split shot. | 2 frames either side. |
| Text or a mark that is not in the source. | The first frame: it is reproduced as given, so whatever the repaint added runs through the shot. |
