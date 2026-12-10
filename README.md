<div align="center">

**English** · [简体中文](docs/readme/README_zh.md)

<img src="docs/assets/logo.svg" alt="ViralFactory logo" width="96">

# ViralFactory

### A viral video factory, run by agents.

**Hand your coding agent a video and a character. It recasts every shot, while the motion, camera and scene stay exactly as filmed.**

[![MIT license](https://img.shields.io/badge/license-MIT-ff3d8b?style=flat-square)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/HaojingChen/ViralFactory?style=flat-square&logo=github&color=ff7a45)](https://github.com/HaojingChen/ViralFactory/stargazers)
[![Agent](https://img.shields.io/badge/agent-Codex%20%C2%B7%20Claude%20Code-6c5cff?style=flat-square)](#-works-with-your-agent)
[![Model](https://img.shields.io/badge/model-Wan%203.0-0ea5e9?style=flat-square)](#-bring-your-provider)

<a href="https://haojingchen.github.io/ViralFactory/"><img alt="Watch the demos" src="https://img.shields.io/badge/%E2%96%B6%20Watch%20the%20demos-ff3d8b?style=for-the-badge" height="40"></a>
<a href="https://github.com/HaojingChen/ViralFactory/subscription"><img alt="Watch for release" src="https://img.shields.io/badge/Watch%20for%20release-24292f?style=for-the-badge&logo=github&logoColor=white" height="40"></a>

[Showcase](#-showcase) · [How it works](#-how-it-works) · [Why agents](#-why-an-agent) · [Roadmap](#-roadmap) · [FAQ](#-faq)

<br>

<a href="https://haojingchen.github.io/ViralFactory/#showcase"><img src="docs/assets/readme/duel.gif" alt="Original clip on the left, the agent's recast on the right" width="440"></a>

<sub>Left: original · Right: recast by the agent · <a href="https://haojingchen.github.io/ViralFactory/">Drag-to-compare player with sound →</a></sub>

</div>

---

The first workflow in ViralFactory is character recasting, a procedure a coding agent follows from start to finish: cut the video into shots, draw character sheets, paint reference frames, generate each shot with a video model, review its own results and redo what fails. You approve a plan and a budget once; the agent does the rest and hands back a finished clip on the original timeline, with the original sound.

> [!NOTE]
> **The agent skill is here:** [`skills/viralfactory`](skills/viralfactory) (Codex, Claude Code, or any agent that reads Agent Skills folders). It is an early version: see its README for which models have run real jobs and which are written from vendor docs only.
>
> ```text
> Install the viralfactory skill from:
> https://github.com/HaojingChen/ViralFactory/tree/main/skills/viralfactory
> ```

## 🎬 Showcase

Every result below came from the same written procedure. GIFs are trimmed and compressed; the **[project page](https://haojingchen.github.io/ViralFactory/)** has full-length, full-quality clips with a drag-to-compare slider and sound.

<table>
<tr>
<th width="50%">Fated Duel</th>
<th width="50%">Stage &amp; Interview</th>
</tr>
<tr>
<td align="center"><a href="https://haojingchen.github.io/ViralFactory/#showcase"><img src="docs/assets/readme/duel.gif" alt="Club clip: balcony spectator and dancer recast as two characters"></a></td>
<td align="center"><a href="https://haojingchen.github.io/ViralFactory/#showcase"><img src="docs/assets/readme/cxk.gif" alt="Trainee dance video recast"></a></td>
</tr>
<tr>
<td><sub>15 s · 9:16 · 3 shots · 2 characters. Close-up, wide shot and spotlight keep their own depth, blur and light.</sub></td>
<td><sub>59 s · 16:9 · 9 shots. Interview, dance with a coat taken off mid-move, basketball; costume and props tracked across shots.</sub></td>
</tr>
<tr>
<th width="50%">Live Concert</th>
<th width="50%">No Ordinary Love</th>
</tr>
<tr>
<td align="center"><a href="https://haojingchen.github.io/ViralFactory/#showcase"><img src="docs/assets/readme/mj.gif" alt="Concert footage recast"></a></td>
<td align="center"><a href="https://haojingchen.github.io/ViralFactory/#showcase"><img src="docs/assets/readme/nol.gif" alt="Animated short: two characters recast"></a></td>
</tr>
<tr>
<td><sub>50 s · 4:3 · 27 shots. Pyrotechnics, rain lights, crowd cutaways; only the performer is recast.</sub></td>
<td><sub>15 s · 16:9 · 4 shots · 2 characters. A hand-drawn animated opening; each scene keeps its painted backgrounds and layout.</sub></td>
</tr>
</table>

## 🧩 How it works

One shot from *Fated Duel*, with the files the agent actually produced:

<table>
<tr>
<th>1 · Source shot</th>
<th colspan="2">2 · Character sheets</th>
<th colspan="3">3 · Reference frames</th>
<th>4 · Depth</th>
<th>5 · Result</th>
</tr>
<tr>
<td><img src="docs/assets/pipeline/source.jpg" width="90"></td>
<td><img src="docs/assets/pipeline/blue-head.jpg" width="170"></td>
<td><img src="docs/assets/pipeline/blue-turnaround.jpg" width="170"></td>
<td><img src="docs/assets/pipeline/guide-1.jpg" width="80"></td>
<td><img src="docs/assets/pipeline/guide-2.jpg" width="80"></td>
<td><img src="docs/assets/pipeline/guide-3.jpg" width="80"></td>
<td><img src="docs/assets/pipeline/depth.jpg" width="90"></td>
<td><img src="docs/assets/pipeline/result.jpg" width="90"></td>
</tr>
</table>

```mermaid
flowchart LR
    V[🎞️ Video] --> S[✂️ Cut into shots]
    C[🧑‍🎨 Character picture] --> K[Head sheet + four-view turnaround]
    S --> R[🖼️ 3 reference frames per shot]
    K --> R
    R --> Q1{Self-review}
    Q1 -- fail --> R
    Q1 -- pass --> OK([👤 One confirmation: plan + cost])
    OK --> G[🎬 Generate each shot]
    S --> D[Depth video] --> G
    G --> Q2{Self-review}
    Q2 -- fail --> X[Re-cut the segment & redo] --> G
    Q2 -- pass --> A[🎧 Assemble on the original timeline + sound]
```

Each input gets exactly **one job** in the generation prompt:

| Input | Used for | Never used for |
| --- | --- | --- |
| Original clip | motion, blocking, camera, framing, background | the character's look |
| Depth video | who is in front of whom | silhouette, body shape |
| Head sheet + turnaround | face, hair, outfit, body, art style | — |
| Reference frames | composition and pose at their timestamps | overriding the sheets |

## 🤖 Why an agent

🧾 **One confirmation.** Before spending anything, the agent shows the shot list, character sheets, reference frames and a cost estimate. After that it only stops for real blockers.

🔍 **Self-review, written down.** Full-size face crops, motion timelines, residue and head-count checks are recorded per shot, not judged from thumbnails.

♻️ **Targeted redo.** When a segment fails, only that segment is re-cut, re-referenced and regenerated, out of a reserved budget. Every version is kept.

<a id="-bring-your-provider"></a>🔌 **Bring your provider.** Wan 3.0 through Alibaba Cloud DashScope or any OpenAI-compatible `/v1/videos` relay. Jobs are recorded and resumed, never blindly resubmitted.

<a id="-works-with-your-agent"></a>🧠 **Works with your agent.** Built and tested with Codex. The procedure is plain Markdown, so Claude Code or any agent that can run shell commands can follow it.

🎧 **Keeps the film.** Original cuts, timing and sound are kept. Only the people change.

## 🗺️ Roadmap

- [x] End-to-end procedure: shots → sheets → reference frames → generation → self-review → redo
- [x] Wan 3.0 via DashScope and OpenAI-compatible relays
- [x] Project page with drag-to-compare demos
- [ ] Publish the workflow spec
- [x] Publish the agent skill (Codex / Claude Code)
- [x] MiniMax H3 run locally (ComfyUI), whole films end to end
- [ ] More video models and providers

## ❓ FAQ

<details>
<summary><b>Do I need a GPU?</b></summary>

Generation runs on a hosted video model, so no. A local GPU only speeds up the depth pass.
</details>

<details>
<summary><b>How much does a clip cost?</b></summary>

It depends on the provider and the number of shots. The agent prices the whole plan, including a reserve for redos, and asks you before it spends anything.
</details>

<details>
<summary><b>Does it keep the original audio?</b></summary>

Yes. Shots are placed back on the original timeline and the original sound track is muxed in unchanged.
</details>

<details>
<summary><b>Can it recast real people?</b></summary>

Use characters you own or have permission to use, and don't use it to impersonate real people or mislead viewers. See the disclaimer below.
</details>

## ⚖️ Disclaimer

The original clips in the demos are shown for research and demonstration only; all rights remain with their owners. If you own one and want it removed, open an issue and it will be taken down.

## 📄 License

[MIT](LICENSE) © 2026 HaojingChen
