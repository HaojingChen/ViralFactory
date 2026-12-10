<div align="center">

[English](../../README.md) · **简体中文**

<img src="../assets/logo.svg" alt="ViralFactory logo" width="96">

# ViralFactory

### 爆款工厂，交给 Agent 运转。

**把一段视频和一个角色交给你的编程 Agent，它会替换每个镜头里的人物，动作、运镜和场景都和原片保持一致。**

[![MIT license](https://img.shields.io/badge/license-MIT-ff3d8b?style=flat-square)](../../LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/HaojingChen/ViralFactory?style=flat-square&logo=github&color=ff7a45)](https://github.com/HaojingChen/ViralFactory/stargazers)
[![Agent](https://img.shields.io/badge/agent-Codex%20%C2%B7%20Claude%20Code-6c5cff?style=flat-square)](#-为什么交给-agent)
[![Model](https://img.shields.io/badge/model-Wan%203.0-0ea5e9?style=flat-square)](#-为什么交给-agent)

<a href="https://haojingchen.github.io/ViralFactory/"><img alt="观看演示" src="https://img.shields.io/badge/%E2%96%B6%20%E8%A7%82%E7%9C%8B%E6%BC%94%E7%A4%BA-ff3d8b?style=for-the-badge" height="40"></a>
<a href="https://github.com/HaojingChen/ViralFactory/subscription"><img alt="关注发布" src="https://img.shields.io/badge/%E5%85%B3%E6%B3%A8%E5%8F%91%E5%B8%83-24292f?style=for-the-badge&logo=github&logoColor=white" height="40"></a>

[效果展示](#-效果展示) · [工作原理](#-工作原理) · [为什么交给 Agent](#-为什么交给-agent) · [路线图](#️-路线图) · [常见问题](#-常见问题)

<br>

<a href="https://haojingchen.github.io/ViralFactory/#showcase"><img src="../assets/readme/duel.gif" alt="左边是原片，右边是 Agent 替换后的结果" width="440"></a>

<sub>左：原片 · 右：Agent 替换结果 · <a href="https://haojingchen.github.io/ViralFactory/">带声音的拖动对比播放器 →</a></sub>

</div>

---

ViralFactory 的第一条流水线是角色替换。这是一套让编程 Agent 从头做到尾的流程：切分镜头、画角色设定图、画参考单帧、用视频模型逐镜生成、自己质检、重做不合格的部分。你只需要确认一次方案和预算，剩下的交给 Agent，它会把成片按原时间线拼好，并配上原声交给你。

> [!NOTE]
> **仓库刚刚开放。** 目前包含项目主页和演示，流程文档和 Agent Skill 接下来会发布在这里。关注仓库即可收到通知。

## 🎬 效果展示

下面的结果都出自同一份流程文档。动图经过裁剪和压缩；**[项目主页](https://haojingchen.github.io/ViralFactory/)** 上有完整、高清、带声音的版本，并且可以拖动对比。

<table>
<tr>
<th width="50%">宿命对决</th>
<th width="50%">舞台与采访</th>
</tr>
<tr>
<td align="center"><a href="https://haojingchen.github.io/ViralFactory/#showcase"><img src="../assets/readme/duel.gif" alt="夜店片段，二楼观众和舞者换成两个角色"></a></td>
<td align="center"><a href="https://haojingchen.github.io/ViralFactory/#showcase"><img src="../assets/readme/cxk.gif" alt="练习生舞蹈视频替换"></a></td>
</tr>
<tr>
<td><sub>15 秒 · 9:16 · 3 个镜头 · 2 个角色。近景、远景和聚光镜头各自保留原有的景深、虚化和光线。</sub></td>
<td><sub>59 秒 · 16:9 · 9 个镜头。采访、中途脱外套的舞蹈和篮球，服装和道具状态在各镜头间保持连贯。</sub></td>
</tr>
<tr>
<th width="50%">演唱会</th>
<th width="50%">非凡之爱</th>
</tr>
<tr>
<td align="center"><a href="https://haojingchen.github.io/ViralFactory/#showcase"><img src="../assets/readme/mj.gif" alt="演唱会片段替换"></a></td>
<td align="center"><a href="https://haojingchen.github.io/ViralFactory/#showcase"><img src="../assets/readme/nol.gif" alt="动画短片，两个角色替换"></a></td>
</tr>
<tr>
<td><sub>50 秒 · 4:3 · 27 个镜头。烟火、雨幕灯光、观众镜头，只替换表演者。</sub></td>
<td><sub>15 秒 · 16:9 · 4 个镜头 · 2 个角色。手绘动画的开场，每个场景保留原有的手绘背景和构图。</sub></td>
</tr>
</table>

## 🧩 工作原理

以「宿命对决」的一个镜头为例，下面都是 Agent 实际产出的文件：

<table>
<tr>
<th>1 · 原镜头</th>
<th colspan="2">2 · 角色设定图</th>
<th colspan="3">3 · 参考单帧</th>
<th>4 · 深度图</th>
<th>5 · 结果</th>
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

```mermaid
flowchart LR
    V[🎞️ 视频] --> S[✂️ 切分镜头]
    C[🧑‍🎨 角色图] --> K[头部设定图 + 四视图]
    S --> R[🖼️ 每镜 3 张参考单帧]
    K --> R
    R --> Q1{自查}
    Q1 -- 不通过 --> R
    Q1 -- 通过 --> OK([👤 确认一次：方案 + 费用])
    OK --> G[🎬 逐镜生成]
    S --> D[深度视频] --> G
    G --> Q2{自查}
    Q2 -- 不通过 --> X[重新截取该段并重做] --> G
    Q2 -- 通过 --> A[🎧 按原时间线拼接 + 原声]
```

生成提示词里，每项素材**只负责一件事**：

| 素材 | 负责 | 不负责 |
| --- | --- | --- |
| 原视频 | 动作、站位、运镜、景别、背景 | 人物外观 |
| 深度视频 | 前后遮挡关系 | 轮廓、体型 |
| 头部设定图 + 四视图 | 脸、发型、服装、体型、画风 | — |
| 参考单帧 | 对应时间点的构图和姿态 | 覆盖设定图 |

## 🤖 为什么交给 Agent

🧾 **只确认一次。** 花钱之前，Agent 会一次性给你看镜头清单、设定图、参考单帧和费用估算，之后只有真正卡住时才会找你。

🔍 **自己质检，并写成记录。** 每个镜头都按原尺寸裁脸、看动作时间轴、查原角色残留和人数，不靠缩略图凭感觉判断。

♻️ **只重做坏的部分。** 某一段不合格时，只重新截取、重新生成参考图并重做这一段，费用从预留额度里出，所有版本都会保留。

🔌 **渠道可选。** 通过阿里云 DashScope 或任何 OpenAI 兼容的 `/v1/videos` 中转调用 Wan 3.0。任务会被记录并可恢复，不会盲目重复提交。

🧠 **适配你的 Agent。** 用 Codex 开发和测试。流程是纯 Markdown，Claude Code 或任何能执行命令的 Agent 都能照着做。

🎧 **保留原片。** 保留原片的切镜、节奏和声音，只换人。

## 🗺️ 路线图

- [x] 完整流程：镜头 → 设定图 → 参考单帧 → 生成 → 自查 → 重做
- [x] 通过 DashScope 和 OpenAI 兼容中转调用 Wan 3.0
- [x] 带拖动对比演示的项目主页
- [ ] 发布流程文档
- [ ] 发布 Agent Skill（Codex / Claude Code）
- [ ] 支持更多视频模型和渠道

## ❓ 常见问题

<details>
<summary><b>需要显卡吗？</b></summary>

不需要，视频生成调用的是云端模型。本地显卡只会让深度图那一步更快。
</details>

<details>
<summary><b>一段视频要花多少钱？</b></summary>

取决于渠道和镜头数量。Agent 会给整个方案报价（含重做的预留额度），在花钱之前先问你。
</details>

<details>
<summary><b>会保留原声吗？</b></summary>

会。镜头按原时间线放回，原片音轨原样封装进成片。
</details>

<details>
<summary><b>可以替换真人吗？</b></summary>

请使用你拥有或已获授权的角色，不要用来冒充真人或误导观众。另见下方免责声明。
</details>

## ⚖️ 免责声明

演示中的原片仅用于研究和效果演示，版权归原作者所有。如果你是版权方并希望删除，请提交 issue，我们会尽快处理。

## 📄 开源协议

[MIT](../../LICENSE) © 2026 HaojingChen
