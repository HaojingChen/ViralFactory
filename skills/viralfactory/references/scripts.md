# Scripts

Every command, for the few times the guides do not name the one you need. `vf` is `python3 scripts/vf.py`.

Python 3.10+ and `ffmpeg`/`ffprobe` 6 or newer (`vf.py setup` checks the rest; recasting also
needs Pillow and numpy). Each script has `--help`.
The scripts are exact about what can be counted and blind to pictures: when a script and
your eyes disagree, the frames win and the disagreement becomes a finding.

| Script | Use |
| --- | --- |
| `vf.py setup / skills / voices / new / mine / pictures / pick / review / plan / apply-plan / make / qa / reframe / status / publish / open / studio / skill …` | One command over the others, for people and agents (`--json` on the read commands): `setup` checks and prepares this computer (Linux, macOS, Windows); list skills and voices, start with a skill (from a topic, a script, a recording, the user's own pictures and clips), find pictures and record a verdict on each pick, show the plan and write the user's edits on it back, make the film and measure its words on screen, the same film in another shape, see where a project stands and what is next, open the editor or the gallery; `skill show / check / pack / install / from-work` for the second output |
| `skills.py list / show / check / pack / install / from-work` | Skills: list built-in and yours, check a folder, pack one .zip to share, install a package (refuses anything but text, data, pictures and films), turn a finished explainer into a skill |
| `init_project.py` | New project: layout, inputs, project-local scripts and cards, run log, doctor |
| `doctor.py` | Python, Pillow, numpy, ffmpeg, and whether each channel's key is set (never prints one) |
| `models.py list / show / resolve / check` | Every model, channel and strategy with its evidence; one card in plain words; the project's effective profile; validate a card |
| `shots.py detect / split / audio` | Find cuts, write `shots.json`, cut frame-accurate shots, extract the sound |
| `audit.py cuts / transitions / final` | Measure every switch point and dissolve; propose the dissolves to rebuild; compare the export with the source frame by frame |
| `frames.py grab / sheet / strip / pair / likeness / board` | Exact stills; contact sheets; original-over-result strips; side-by-side pictures; one row per second next to the user's picture; a labelled page of pictures for the pack |
| `plan.py windows / fill / check / labels` | Windows from the shots and the card; each window's inputs fitted to the model; arithmetic, limits and prompt lint; how the prompt names each input |
| `conform.py join / split / fit / still / pad / check` | Join per-shot files into a window's carrier; cut an output back into its shots; fit without retiming; hold a still; verify alignment |
| `agreement.py draft / write / check / show` | The terms from the plan; save them on the user's yes; test one request; print them |
| `run.py prepare / dry-run / submit / wait / poll / collect / status / settle / reset / locator` | One request per attempt folder, the same steps on every model and service |
| `assemble.py` | Join the final shots, rebuild the listed dissolves, lay the original sound back |
| `project.py init / sync / export` | The editable project: `project.json` (segments with their versions, text and audio tracks) from the finished shots; pick up new attempts and redone shots; render it to MP4 (H.264 in TV range, BT.709; -14 LUFS; a plate behind subtitles over light or busy pictures) |
| `card.py new / decide / show / list / models / ask` | Decision cards in the editor's chat: check and show one, record a decision given in words, read it back; the video-model choice built from the model cards; one question with answers to click |
| `editor.py` | The web editor on `project.json`: script column, storyboard, preview, versions, trim, text, volume, redo marks, export, and a chat with the agent (`.editor/agent.json`) |
| `voice.py speakers / make / layout` | Voice-over: preset, described or cloned voice (Qwen3-TTS, local), each line cached; `voice/lines.json` (timings) and `voice/narration.wav` |
| `search_media.py images / videos / providers` | Stock pictures and clips (Pexels with a key in PEXELS_API_KEY_FILE; pictures also from Wikimedia Commons, no key), downloaded with their credit and license, and a numbered sheet to look at before picking |
| `explainer.py new / skills / mine / reframe / check / pictures / pick / review / voice / render / still / plan / apply-plan / qa / build` | The explainer type: start with a skill (`--skill ID|DIR`; `--media` the user's own pictures and clips), search and pick pictures for every slot at once (`s03=mine:2` puts the user's own), then from `explainer.json` to rendered shots with their voice (a drawn chart, curve, list, steps, route or timeline brings each item up as the voice names it) and a `project.json` with subtitles and sound effects |
| `cues.py sheet / check / verify / at` | When each word of each line is said; which text on screen is bound to which word; after making, how far each is from it |
| `clips.py draw / still / check` | A clip drawn by code (an HTML page or a Python script) timed by the words of its shot's line; one moment of it, named by a word; which clips are off their words or older than the voice |
| `said.py PROJECT` | Lines the voice does not say as written (`voice.py make` runs it on new lines) |
| `finished.py PROJECT` | The exported film looked over from end to end (`vf.py make` runs it) |
| `cn_digits.py PROJECT` | The explainer's subtitles show numbers as digits (一九〇〇年 → 1900年, 百分之五十点七 → 50.7%) while the voice says them: every line whose subtitle changes, and the numerals kept as words; `--test` checks the rules |
| `gallery.py prepare / serve` | The gallery: skills by category with their example films, "用这个技能做视频" → a new project open in the editor with the agent started; download a skill as a package, import one, download a work's MP4, turn a work into a skill |
| `check_project.py prep / final` | Files, frame counts, the plan, prompts against inputs, the agreement, review verdicts; exit 1 on any FAIL |
| `build_replay.py` | `replay/index.html`, the visual record of the run |
| `trace.py init / decision / note / artifact / run / finish / status` | Append-only run log in `.trace/` |
| `docs_check.py` | The guides themselves: links and anchors that go nowhere, commands and flags that do not exist, how much an agent must read for one film, passages written twice |
