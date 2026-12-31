# Skills

A skill is one way of making one kind of video: the look, the voice, the pacing and the
structure, but not the topic. ViralFactory has two outputs, and a skill is the second:

- **a video**: pick a skill, give a topic or a script; the agent follows the skill, the result
  is a project you can edit and export as an MP4;
- **a skill**: turn a video you like (yours, or one of the built-in examples) into a skill,
  and pack it into one `.zip` for someone else, who imports it and makes videos like it.

A skill folder uses the Agent Skills layout, so Claude Code, Codex and other agents can load it
like any other skill:

    <id>/
      SKILL.md          for the agent: when to use it, the vf steps, how to write this kind of video
      skill.json        for the machine: name, type, look, voice, ratios, checks, input, examples
      DESCRIPTION.md    for people: 能做什么 / 效果展示 / 如何使用 / 注意事项
      examples/         finished scripts (<slug>.json), their posters (.jpg), films (.mp4) if shipped

A skill holds **no code**: only `.md .json .txt .jpg .jpeg .png .webp .mp4`. The ViralFactory
runtime (`vf`, this skill's scripts) makes the video; a skill only says how. So a skill from
someone else cannot run anything on your machine, and `vf skill install` refuses any other
file, links, hidden files and paths that leave the folder.

Where skills live: the built-in ones here (`skills/<id>/`), yours in `$VF_HOME/skills`
(default `~/.viralfactory/skills`): the ones you made from a work and the ones you imported.
A skill of yours cannot take a built-in id; an imported one that clashes is kept as `<id>-mine`
in the gallery, or under the id you give with `--as`.

## skill.json

    id          lowercase letters, digits and -, 2–41 characters (the folder's name)
    name, version, type ("explainer" | "recast" | "watch"), tagline, summary, tags [..], author
    input       {"hint": shown in the box, "accepts": ["topic", "script", "video", "pictures"]}
    ratios      ["9:16", "16:9"]           the first is the default
    styles      ["gold", "navy"]           optional: other looks the skill offers besides explainer.style
                                           (vf new --style S; the gallery and SKILL.md name them)
    checks      {"shots": [14, 24], "line_chars": [6, 22], "story": true, "brief": true,
                 "hook_chars": 16, "payoff_by": 8, "median_shot": 3.2,
                 "seconds": [40, 60]}
                the shape of a good script of this kind, enforced: `vf plan` shows no creation-plan card
                while one fails, and lists what to fix; `explainer.py check` reports them. Each is optional:
                shots     how many shots, for a script written from a topic (a user's own script keeps its own)
                line_chars  how long a line, in characters as said (no punctuation or spaces); a longer
                          line is split at a natural pause, a shorter one merged with its neighbour (the
                          last line may be short). Not for English, a recording or a song
                story     a story.md outline first (references/story.md), for a script written from a topic
                brief     a `brief` on every shot (what is on screen and what happens), for the plan card
                hook_chars  the first line at most this many characters (references/story.md: the hook)
                payoff_by   the shot marked "beat": "payoff" (the first surprise) starts by this many seconds
                median_shot the middle shot lasts at most this many seconds (a new picture every 2–3 s)
                seconds     how long the film is, [least, most]: the outer limits, a little wider than the length the
                          skill aims at. A film's own `"seconds"` in explainer.json goes before it (the user asked
                          for another length)
                          (the last four: for a script written from a topic, estimated before the voice)
                `vf skill check` refuses a block whose examples fail it: fit the values to good scripts, or
                mark an older example "checks": false in its examples entry (kept for its look)
    minute      {"minutes": [3, 5], "cost": "本地运行，免费"}   minutes to voice and render one
                minute of film on this machine (the agent's writing and pictures come on top)
    explainer   {"style", "theme", "voice", "subtitles", "gap"}   copied into a new explainer.json;
                "languages": {"English": {"voice": {…}, …}} what changes for an English film (vf new --language English)
    accent      a colour for the gallery card when there is no poster
    examples    [{"slug", "title", "shots", "script": "examples/<slug>.json",
                  "poster": "examples/<slug>.jpg", "video": "examples/<slug>.mp4" (optional),
                  "timeline": [{"t", "text", "layout"}] (optional), "studio": "<folder>" (built-in only)}]
    parent, made_from   for a skill made from a work: the skill the work used, the work's title

A new project made with a skill has the skill's id in explainer.json `"template"` (the key keeps
its old name).

## SKILL.md

Front matter `name: vf-<id>` and a description that says what it makes and when to use it.
The body: the `vf` steps (start, write, pictures, make, edit), **How to write it** (the arc, how
many lines, which layout carries which beat, the tone, the fact rules; never one topic), the
look and voice, and the examples. `skills.py` writes this for a skill made from a work; read it
and sharpen "How to write it" before you share the skill.

## Commands (`vf` = `python3 <viralfactory>/scripts/vf.py`)

    vf skills                                         every skill, built-in and yours
    vf skill show REF                                 its page (REF: id or folder)
    vf new DIR --skill quick-science --topic "章鱼为什么有三颗心"
    vf new DIR --skill ./someone-elses-skill --script script.txt --ratio 16:9
    vf pictures DIR; vf pick DIR s01=3 …; vf make DIR; vf open DIR

    vf skill from-work DIR --id my-style --name 我的风格 [--tagline "…"] [--no-video]
                                                      a finished explainer → a skill of yours
    vf skill study VIDEO -o DIR                       a reference video measured: cuts, frames per
                                                      shot, rhythm, sound, colours (MAKING.md step 1)
    vf skill new ID --name N --base REF [--style S] [--speaker V] [--instruct T] [--ratio R]
                                                      a draft skill of yours from the closest one
    vf use DIR --skill ID                             a project takes that skill's look and voice
    vf skill add-example ID DIR                       a finished trial video → one of its examples
    vf skill add-example ID STUDIO/ID--SLUG --showcase
                                                      a built-in skill's example: a film in the studio
                                                      folder (marked showcase; no copy in the skill)
    vf skill check DIR|ID                             what is wrong with a skill folder
    vf skill pack REF [-o x.zip] [--studio STUDIO] [--no-video]
                                                      one .zip to give away (a built-in example's
                                                      film comes from the studio folder)
    vf skill install x.zip [--as ID] [--force] [--agent claude|codex|agents]
                                                      checked, then into your skills; --agent also
                                                      links it as vf-<id> where that agent looks

The gallery (`vf studio`) does the same on a page: a skill's page has 用这个技能做视频 and
下载技能包; 做技能 starts a new skill from a reference video, a description or a work (the agent
follows [MAKING.md](MAKING.md)); 我的作品 has 下载 MP4 and 做成技能; 导入技能包 is in the top bar.

## Making a good skill by hand

The full method, from a reference video or a description, is [MAKING.md](MAKING.md). In short:

1. Copy the closest skill to `skills/<new-id>/` (or `$VF_HOME/skills/<new-id>/`); set `id`,
   `name`, `tagline`, `summary`, `tags`, `input.hint`, and in `explainer` the style (or a
   `theme` on top of one), the voice and the subtitle length; change `name:` in SKILL.md.
2. Write "How to write it" for the kind of video, not for one topic.
3. Make two examples on different topics with `vf`, look at every shot, put their
   explainer.json in `examples/` with a poster. If the rules needed a topic-specific hint to
   get them right, they are not general yet.
4. `vf skill check` it; write DESCRIPTION.md for people (what it makes, the examples, how to use
   it, how long and what it costs).
