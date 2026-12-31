# The plan: what it waits for, the card, the live editor

Part of the explainer guide ([README.md](../README.md)). Read it when `vf plan` shows no card, when the user edits the card, or when a text check fails.

**What the plan waits for.** `vf.py plan` shows no card, and lists what to fix, while `check` finds a problem,
the skill's own checks fail (skill.json `checks`: how many shots, how long a line, story.md first, a `brief` on
every shot, the hook's length `hook_chars`, the first `"beat": "payoff"` starting by `payoff_by` seconds, the
middle shot's length `median_shot`, the film's length `seconds`; `explainer.py check` reports them too; [skills/README.md](../../../skills/README.md)), a picture picked
from a search has no verdict ([README.md](../README.md#3-pictures), section 3, step 4), a shot still carries the user's `picture_note`, or the user's
edits on the last card are not in yet. A line too long for the skill is split into two shots at a natural pause,
one too short merged with its neighbour (only the last line, an ending beat, may be short).

**The user edits the plan on the card.** On each shot of the 创作规划 card the user can change the line in place,
delete the shot, merge it with the next one, or leave a note for its picture (换一张图：要夜景); then
「按修改重出规划」. The edits come back in the decision's `edits` and in the message, listed shot by shot (开始制作
with edits on the board starts nothing: it is held as a change). Run `vf.py apply-plan PROJECT`: it writes the
new lines, deletes and merges into explainer.json (a merge joins the two lines and keeps the first shot's picture
and layout; a merged silent shot's `duration` is the sum) and puts each picture note on its shot as `picture_note`.
Then give the changed shots a fitting `brief` (and title, if the words changed), answer each picture note (search
and pick again, which clears it, or change what the shot draws and delete the note), check, and `vf.py plan` again:
the old card's yes is gone (the lines changed), and the new card waits for a new one.

**The words on screen are measured.** While a shot is drawn, and for every plan still, the page measures each piece
of text on the shot's last frame (or the still's moment): cut off by the box it sits in, running out of the frame,
where the subtitles will go, covered by a picture or a filled box, or running into other text. Reading the page
changes no pixel and adds well under a second a shot. The findings (shot, kind, the words, where as shares of the
frame) go to `render/qa.json` (`plan/qa.json` for the plan); `vf.py make` and `vf.py plan` print them, `vf.py
status` lists the flagged shots. Fix each before handing over: shorter words or another layout, then `vf.py make
PROJECT --only s03,s07` and a still of each. A film drawn before the check: `vf.py qa PROJECT` measures it without
drawing it again.

From the yes on, the editor already holds the whole film: each shot its plan still for its estimated length, with
the subtitles of its line (the "live" project.json: written on the card's 开始制作, then kept up by the build). As
the voice comes in a shot takes its real length, as its pictures are drawn they replace the still, and as it gets
its sound it is finished; the editor shows each step by itself. Tell the user they can watch it fill in. While it
is live the editor takes no edits and no export; the build's last step writes the real project.json, which keeps
nothing of it. A film made before is never shown this way: a rebuild leaves the timeline as the user left it.
