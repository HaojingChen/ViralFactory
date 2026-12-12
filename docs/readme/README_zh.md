<div align="center">

[English](../../README.md) · **简体中文**

<img src="../assets/logo.svg" alt="ViralFactory 图标" width="88">

# ViralFactory 爆款工厂

### 选一个技能，交给你的编程 Agent，在自己的电脑上出片。

给一个题目、一段稿子或一段视频，就能得到一条做好的视频，之后还能接着改。<br>
看到喜欢的视频？把它的做法变成你自己的技能，再分享给别人。

[![MIT 协议](https://img.shields.io/badge/协议-MIT-ff3d8b?style=flat-square)](../../LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/HaojingChen/ViralFactory?style=flat-square&logo=github&color=ff7a45)](https://github.com/HaojingChen/ViralFactory/stargazers)
[![Agent](https://img.shields.io/badge/Agent-Codex%20%7C%20Claude%20Code-6c5cff?style=flat-square)](#-快速开始)
[![系统](https://img.shields.io/badge/系统-Linux%20%7C%20macOS%20%7C%20Windows-0ea5e9?style=flat-square)](#-快速开始)

[技能](#-技能) · [怎么做的](#️-怎么做的) · [快速开始](#-快速开始) · [做自己的技能](#-做自己的技能) · [路线图](#️-路线图) · [常见问题](#-常见问题)

</div>

---

## 🧩 技能

一个技能就是一类视频：画面风格、音色、节奏、结构和示例片，都装在一个文件夹里。内置 7 个：6 个讲解类，只用 CPU 就能做；1 个真人换角，需要视频模型。

<table>
<tr>
<td align="center" valign="top" width="25%"><img src="../assets/skills/quick-science.gif" width="180"><br><b>冷知识科普</b><br><sub>一个问题，一分钟讲明白</sub></td>
<td align="center" valign="top" width="25%"><img src="../assets/skills/ranking.gif" width="180"><br><b>排行盘点</b><br><sub>TOP 榜和从夯到拉，一个一个砸进去</sub></td>
<td align="center" valign="top" width="25%"><img src="../assets/skills/study-notes.gif" width="180"><br><b>手账知识笔记</b><br><sub>像翻一本手账，把方法讲得好记</sub></td>
<td align="center" valign="top" width="25%"><img src="../assets/skills/tech-decoded.gif" width="180"><br><b>硬核科技拆解</b><br><sub>把一个技术拆开，看清里面的原理</sub></td>
</tr>
<tr>
<td align="center" valign="top"><img src="../assets/skills/history-story.gif" width="180"><br><b>人文历史解说</b><br><sub>电影感的旁白，讲一个地方的故事</sub></td>
<td align="center" valign="top"><img src="../assets/skills/one-minute.gif" width="180"><br><b>一分钟看懂</b><br><sub>新闻快报的节奏，讲清来龙去脉</sub></td>
<td align="center" valign="top"><img src="../assets/skills/recast-zh.gif" width="180"><br><b>真人换角</b><br><sub>保留原片动作和镜头，换成你的角色</sub></td>
<td align="center" valign="top"><a href="#-做自己的技能"><img src="../assets/skills/yours-zh.svg" width="180"></a><br><b>你的技能</b><br><sub>从任何一条喜欢的视频做出来</sub></td>
</tr>
</table>

## ⚙️ 怎么做的

每次都有两种产出：一条**视频**，或者一个能做出同类视频的**技能**。新做的技能会和内置技能排在一起。

```mermaid
flowchart LR
    A["题目、稿子，<br>或原视频 + 角色图"] --> S(["一个技能"]) --> V["🎬 视频<br>MP4 + 可编辑工程"]
    R["一条喜欢的视频，<br>或自己的作品"] --> M(["做技能"]) --> K["📦 新技能<br>一个 .zip 发给别人"]
```

**讲解类技能。** Agent 一句一句写稿，本地配音模型朗读（Qwen3-TTS，在 CPU 上跑），配图来自 Wikimedia Commons 或 Pexels 并标注出处。每句话是一个镜头，用代码画出来：15 种版式、7 种风格，字幕跟着配音走。一分钟的视频几分钟做完，不花钱。

**真人换角。** Agent 把原片切成镜头，画角色设定图和参考帧，用你选的视频模型（本地或云端）逐段生成，逐镜质检，不合格的重做。背景、运镜、剪辑和声音都保留原片的。生成之前，方案和费用只需要你确认一次。[详见下文](#-真人换角)。

**编辑器。** 每条视频都能在网页编辑器里打开：预览，换某一镜，改图、改字、换音色，或者在旁边的对话框里直接让 Agent 改，然后重新导出。

## 🚀 快速开始

做讲解视频，一台普通的 Linux、macOS 或 Windows 电脑就够。先用系统的包管理器装好 Python 3.10+、ffmpeg 6+、Node.js 18+ 和 Chrome（Windows 自带的 Edge 也可以），然后：

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/HaojingChen/ViralFactory.git
cd ViralFactory && git sparse-checkout set skills/viralfactory && cd skills/viralfactory

python3 scripts/vf.py setup                                  # 检查缺什么
python3 scripts/vf.py setup --install --tts --agent codex     # 装好其余部分，并把技能装进 Codex
python3 scripts/vf.py studio ~/my-videos                     # 打开网页：http://localhost:8780
```

Windows 上把 `python3` 换成 `py`，也可以全部放在 WSL2 里跑。缺什么，`setup` 会给出你这个系统的安装命令。配音环境约 2 GB，每个配音模型第一次使用时再下载约 4 GB。

也可以直接对 Agent 说：「用冷知识科普做一条：章鱼为什么有三颗心？」

<sub>目前只在 Linux 上实测过。macOS 和 Windows 代码已支持，但还没有实际跑过，遇到问题欢迎提 issue。完整安装说明见 [skills/viralfactory/README.md](../../skills/viralfactory/README.md#install)。</sub>

## 📦 做自己的技能

看到一条风格很对的视频？交给 Agent。它会测出剪辑点、节奏、配色和声音，对应到版式、风格和音色，给你看一个方案确认，然后写好技能，再换一个题目试做一条。只学形式，不搬原片的文字、图片和人物。也可以从一段描述、或者你自己做过的视频开始。

技能是一个只有文字、数据、图片和视频的文件夹，不含代码，导入是安全的。打包成一个 .zip 发给别人，对方导入后就能做出和你同款的视频。

```bash
python3 scripts/vf.py skill pack my-style -o my-style.zip    # 打包
python3 scripts/vf.py skill install my-style.zip              # 对方导入
```

## 🎭 真人换角

<p align="center"><img src="../assets/readme/duel.gif" width="400"><br><sub><b>宿命对决</b> · 15 秒 · 3 个镜头 · 2 个角色</sub></p>

<p align="center"><img src="../assets/readme/nol.gif" width="600"><br><sub><b>非凡之爱</b> · 15 秒 · 4 个镜头 · 保留手绘背景</sub></p>

<p align="center"><img src="../assets/readme/cxk.gif" width="600"><br><sub><b>舞台与采访</b> · 59 秒 · 9 个镜头 · 服装跨镜头一致</sub></p>

<p align="center"><img src="../assets/readme/mj.gif" width="600"><br><sub><b>演唱会现场</b> · 50 秒 · 27 个镜头 · 只换表演者</sub></p>

<p align="center"><a href="https://haojingchen.github.io/ViralFactory/">带声音的完整视频，可拖动对比原片</a></p>

<details>
<summary><b>换角是怎么做出来的</b></summary>
<br>

《宿命对决》中的一个镜头，以及 Agent 实际生成的文件：

<table>
<tr>
<th>原镜头</th>
<th colspan="2">角色设定图</th>
<th colspan="3">参考帧</th>
<th>深度图</th>
<th>结果</th>
</tr>
<tr>
<td><img src="../assets/pipeline/source.jpg" width="90"></td>
<td><img src="../assets/pipeline/blue-head.jpg" width="170"></td>
<td><img src="../assets/pipeline/blue-turnaround.jpg" width="170"></td>
<td><img src="../assets/pipeline/guide-1.jpg" width="80"></td>
<td><img src="../assets/pipeline/guide-2.jpg" width="80"></td>
<td><img src="../assets/pipeline/guide-3.jpg" width="80"></td>
<td><img src="../assets/pipeline/depth.jpg" width="90"></td>
<td><img src="../assets/pipeline/result.jpg" width="90"></td>
</tr>
</table>

每种输入在生成提示里只负责一件事：

| 输入 | 用来决定 | 不用来决定 |
| --- | --- | --- |
| 原片 | 动作、走位、运镜、构图、背景 | 角色长相 |
| 深度视频 | 谁在前、谁在后 | 轮廓和体型 |
| 头部设定图和四视图 | 脸、发型、服装、身材、画风 | — |
| 参考帧 | 对应时间点的构图和姿势 | 不能盖过设定图 |

方法在所有模型上都一样，每个模型能接受什么写在各自的模型卡里。Wan 3.0 和本地运行的 MiniMax H3 已经跑过真实任务；Seedance、Runway 和 Wan Animate 目前是按官方文档写的。完整流程见 [types/recast](../../skills/viralfactory/types/recast/README.md)。

</details>

## 🗺️ 路线图

- [x] 真人换角：切镜、设定图、参考帧、生成、自查、重做
- [x] 通过 DashScope 和 OpenAI 兼容中转调用 Wan 3.0；本地运行 MiniMax H3
- [x] 6 个讲解类技能：本地配音、找图、代码画镜头、字幕
- [x] 网页画廊和编辑器，旁边就能和 Agent 对话
- [x] 技能作为第二种产出：从视频做技能、打包、分享
- [x] Linux、macOS、Windows 单机安装
- [ ] 在 macOS 和 Windows 上实测
- [ ] 配乐和音效轨
- [ ] 英文视频的技能
- [ ] 支持更多视频模型和渠道

## ❓ 常见问题

<details>
<summary><b>需要显卡吗？</b></summary>
<br>
做讲解视频不需要：配音在 CPU 上跑，镜头在浏览器里画。真人换角需要视频模型，可以用云端的（不需要显卡），也可以用自己的显卡在本地跑。
</details>

<details>
<summary><b>做一条视频要花多少钱？</b></summary>
<br>
讲解视频除了 Agent 本身的用量，不花别的钱。真人换角的费用取决于视频模型和镜头数；Agent 会先给整个方案报价（含重做的预留），你同意之后才会花钱。
</details>

<details>
<summary><b>能做英文视频吗？</b></summary>
<br>
内置技能是为中文视频写的。配音模型也能说英文，但英文技能还没有做，也没有测过。
</details>

<details>
<summary><b>能换成真人吗？</b></summary>
<br>
请使用你拥有或获得授权的角色形象，不要用来冒充真人或误导观众。见下方免责声明。
</details>

## ⚖️ 免责声明

换角演示中的原片仅用于研究和效果演示，版权归原作者所有。如果你是版权方并希望删除，请提交 issue，我们会尽快处理。讲解示例中的图片来自 Wikimedia Commons，按各自的许可使用，并在视频中注明出处。

## 📄 开源协议

[MIT](../../LICENSE) © 2026 HaojingChen
