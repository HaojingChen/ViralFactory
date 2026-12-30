---
name: vf-state-watch
description: "AI 看戏（ViralFactory 技能）：给一段戏装上表情状态实时监测。Puts live state monitoring on a scene with faces: a ring and a label that follow the character's face, and under the picture a panel with the intensity, the shares of ten states and a chart drawn as the scene plays, read by the agent from the acting. Use it for 表情状态实时监测, 让 AI 看某段戏, AI 看名场面, 角色心理实时分析, 情绪曲线, or a video like its examples. Input: a clip with visible faces that the user may use, or a public-domain film scene. Needs the ViralFactory runtime (vf)."
---

# AI 看戏 (state-watch) — a ViralFactory skill

A scene plays at the top. A ring sits on the face being read, an arrow ties it to a label: the state that leads and
its percentage. Under the picture a panel runs live: how strong the feeling is, the shares of up to ten states, and a
100 % area chart that grows to the right and breaks at every change of person. The program follows the faces and draws;
**you read the acting**. That reading is the film.

`vf` is `python3 <viralfactory>/scripts/vf.py`; `<viralfactory>` is the `viralfactory` skill, installed beside this
one or at `$VF_ROOT`. Without it, say this skill needs ViralFactory; do not imitate it by hand.

## Make a video with it

0. **Once per computer**: `vf watch setup --install` (about 500 MB: MediaPipe, OpenCV; two face models of 4 MB come
   from their makers, MIT and Apache-2.0). CPU only, nothing leaves the machine.
1. **The scene.** 25–60 s with faces large enough to read (a face at least a fifth of the picture's height; the
   picture can be zoomed 2× per shot). Use what the user filmed, holds permission for, or a film in the public domain
   (Wikimedia Commons and the Internet Archive state it on the page; save the page's address and licence in
   `DIR/cite.md`). The scene needs a **secret or a turn**: someone knows more than the other, or hides what they feel.
2. **Start.** `vf watch new DIR film.mp4@2137-2155.7 film.mp4@2214-2219` joins the pieces (seconds of the source) into
   `DIR/media/clip.mp4`, finds the cuts and follows every face. Cut on pauses in the speech. After changing `clips` in
   watch.json: `vf watch cut DIR` and `vf watch track DIR`; every time in watch.json is a time in clip.mp4,
   and face ids are numbered by shot, so look at them again when a piece was added.
3. **Look.** `DIR/track/shots.jpg` (every shot, each face with its id: `3b` is the second face of shot 3), then every
   `face-<id>.jpg` (the face up close twice a second, with the four strongest measured brow, eye and mouth values).
   Take down the dialogue with its times. Do not write a reading for a face you have not looked at.
4. **Write `DIR/watch.json`** (format and rules below).
5. **Check.** `vf watch check DIR` until it has nothing left you cannot justify; `vf watch still DIR 1 6.5 12` for
   finished pages at those seconds. Look at them full size.
6. **Make.** `vf watch make DIR` → `DIR/final.mp4`, `DIR/preview.jpg`, `DIR/review/qa.json` (about a minute for 40 s).
   `--from 10 --to 14` renders a part to `DIR/review/part.mp4`.
7. **Watch it.** preview.jpg, and `vf watch sheet DIR --from 4.2 --to 5.4` wherever a head moves fast, at every cut and
   at every change of the leading state: the ring must sit on the right face, the word must fit what the face does then.

## How to write it

**The story engine.** The viewer watches faces every day and is never told if they read them right. This film gives
them the answer out loud, and the pleasure is the gap: what the face shows against what the panel says. So the scene is
chosen and cut for one gap that widens. Set-up line (who hides what) → the calm face, low intensity → the blow, one
hard jump → the two sides read in turn, one gaining as the other loses → what the viewer has to know, on one card → the
last face, almost still, with the panel at its highest.

- **First 3 seconds**: a face with its ring from frame 0, and one caption that hands the viewer the secret
  (「他顶着死人的名字开车，捎上一个陌生女人」, under 20 characters). Without the secret the numbers mean nothing.
- **Cut to whoever is worth reading**, not to whoever speaks. The listener's face is usually the better one. In a
  two-shot, change person inside the shot: each `shots` entry has its own `who`, `face` and `zoom`, so one long take
  becomes a duel of close-ups. 1.2 s at the least, 2–5 s usual, the last face 5 s or more.
- **The card** (`cards`, once, 3–6 s): over a flashback or a shot without a ring, two lines, the second is the one fact
  that makes the ending land. For viewers who never saw the film.
- **The last face** has `change: true` and hides something: intensity above 90, 表情变化 (measured) near 1–3 %. If the
  face does move there, choose another ending; the number is real and will show it.

**State words.** Up to ten, two characters each, chosen for this scene, not a list of basic emotions. 高兴, 难过, 生气 say
what anyone sees. Good words name what the character is *doing* with the feeling: 硬撑, 心虚, 试探, 拿捏, 装傻, 盘算, 嘴硬,
松懈, 后悔, 认命, 冷眼, 笃定, 不甘, 心软. Give each side of the scene its own words (one row of the panel for the hunter,
one for the hunted), so that a glance at the colours tells who is on. Order: related states side by side, since neighbours
touch in the chart. A state that never passes 8 % gives up its place.

**Percentages.** Each reading is the whole mind at that moment: 2–4 states above zero, summing to 100. Two that
contradict each other (硬撑 60 / 心慌 30) are better than one at 95. Keep 80 and over for one or two moments. A reading at
the start and the end of each shot and at every beat of the face between them; the program moves the numbers smoothly
from one to the next, adds about 1 % of life, and breaks at a change of person. Let the lead change hands inside a shot
where you see the thought arrive (a blink, a swallow, the eyes leaving), not on the line of dialogue. Every leading
state stays at least 0.7 s, better 1.5 s.

**Intensity** is a second line of story: low before the blow (15–30), a jump at it, and it need not fall when the face
goes quiet.

**Honest.** The states describe the character as acted. Nothing about the actor's real mind, health or worth, nothing
that mocks a face. The panel's fine print says the shares are a reading, not a measurement; keep it (`note` changes the
words, `reader` names the AI). Name the AI that really did the reading, in the film and in the title. No psychological
diagnosis. Do not use it to judge a real person in private or news footage.

**Subtitles.** The film's lines in Chinese, the original under them, each up while it is said. Translate what is said;
a line you cannot make out is left out.

## watch.json

```json
{"title": "让 Claude 看《绕道》：她睁眼第一句话，他就露馅了", "reader": "Claude", "ratio": "9:16",
 "clips": [{"src": "media/source/film.webm", "from": 7.4, "to": 26.2}],
 "states": [{"name": "松懈", "color": "#8EC5B0"}, {"name": "硬撑", "color": "#DD5F45"}],
 "people": {"al": {"name": "艾尔"}},
 "shots": [
  {"from": 0, "to": 3.3, "who": "al", "face": "1a", "zoom": 1.75, "box": "left",
   "read": [{"t": 0, "intensity": 24, "shares": {"松懈": 60, "硬撑": 40}}, {"t": 3.2, "intensity": 15, "shares": {"松懈": 85, "硬撑": 15}}]}],
 "captions": [{"from": 0, "to": 3, "text": "…", "at": "top"}],
 "chapters": [{"from": 19, "to": 24, "text": "死者生前", "name": "哈斯克尔"}],
 "cards": [{"from": 19, "to": 24, "text": "第一行\n关键的第二行", "key": 2}],
 "subtitles": [{"from": 6.1, "to": 7.6, "zh": "你把他的尸体扔哪儿了？", "en": "Where did you leave his body?"}]}
```

- `clips`: `gain` (dB) evens out a quiet piece; `sound_from` (source seconds) takes the sound from another moment of
  the file, only for a narrator's line over a silent face.
- `shots`: one after another without holes, from 0 to the end. `face`: an id, a list of ids (a stretch over several cuts),
  or left out for the largest face. `region`: `head` or `eyes` (chosen by size when left out), `brows`, `mouth`, or for a hand, an object or a face
  the program cannot find `{"at": [[t, x, y, r], …]}` (x of the width, y and r of the height, 0–1; the ring glides between them).
  `zoom` 1–2.4; `center` [x, y] when the automatic framing is wrong; `pan: true` follows a face that crosses the picture.
  `box`: `left`, `right`, or [x, y]; stays put for the shot, clear of the face. `ring: false`: no ring (flashback, nobody to read); it still takes a `read`, since meter and chart go on.
  `change: true`: the measured 表情变化 under the label. `join: true`: same person as the shot before, no break in the chart.
- `key` in a card: which line is coloured. `captions`: at the bottom, or `"at": "top"` when a line is spoken under it.
- Optional: `meter` (the word for 情绪强度), `note`, `seed`, `noise` (1; 0 for none), `sound.loudness` (-14, or false),
  `look` (`ground`, `ink`, `mute`, `line`, `dark`, `key` colours).

## What is measured and what is read

Read by you: states, shares, intensity. Measured: where the face is, and 表情变化, the mean distance that 52 points on brows, lids
and lips have moved since the shot's first third of a second, in percent of the distance between the eyes, with the head's own
turning taken out. Talking gives about 2–8, a face held still about 1. Profiles and small faces measure worse: use it on a
near-frontal close-up.

## Look

- 9:16: film 1080×810 (4:3) on top, the panel below. A wide film is cropped to 4:3 around the face being read: in a phone's
  width a full 16:9 picture would leave the face a third smaller, and black bars would take the panel's room. 16:9
  (`"ratio": "16:9"`): film 1240×930 on the left with the meter under it, states and chart on the right.
- One colour per state everywhere: ring, arrow, tag, label, cell, area. It changes the moment the lead changes. No entrance
  animation: at a cut the ring is on the new face in the first frame.
- Film picture otherwise untouched, original sound brought to -14 LUFS, no music, no voice-over, no logo or credits.

## Examples

- `examples/detour.json` — 让 Claude 看《绕道》 (1945, public domain): learn how the two sides get their own words and how one
  two-shot becomes a duel, not its words.
