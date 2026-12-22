<div align="center">

<a href="https://haojingchen.github.io/ViralFactory/"><img src="../assets/banner.jpg" alt="ViralFactory：挑一个技能，出一条视频" width="100%"></a>

给编程 Agent 用的爆款视频技能库：给一个题目，在你自己的电脑上出一条成片。<br>
看到喜欢的视频？把它的做法变成技能，分享给别人。

<p>
  <a href="https://haojingchen.github.io/ViralFactory/"><b>看示例片</b></a>
  &nbsp;&bull;&nbsp;
  <a href="#快速开始"><b>快速开始</b></a>
  &nbsp;&bull;&nbsp;
  <a href="#技能"><b>技能</b></a>
  &nbsp;&bull;&nbsp;
  <a href="#做自己的技能"><b>做技能</b></a>
  &nbsp;&bull;&nbsp;
  <a href="https://haojingchen.github.io/ViralFactory/#trending"><b>本周爆款</b></a>
  &nbsp;&bull;&nbsp;
  <a href="../../README.md"><b>English</b></a>
</p>

<p>
  <a href="https://github.com/HaojingChen/ViralFactory/stargazers"><img alt="Stars" src="https://img.shields.io/github/stars/HaojingChen/ViralFactory?style=flat-square&color=FFD700&logo=github&logoColor=white&label=Stars"></a>
  <a href="../../LICENSE"><img alt="MIT 协议" src="https://img.shields.io/badge/协议-MIT-ff7a45?style=flat-square"></a>
  <a href="#快速开始"><img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white"></a>
  <a href="#快速开始"><img alt="Node.js 18+" src="https://img.shields.io/badge/Node.js-18%2B-5FA04E?style=flat-square&logo=nodedotjs&logoColor=white"></a>
  <a href="#快速开始"><img alt="ffmpeg" src="https://img.shields.io/badge/ffmpeg-6%2B-007808?style=flat-square&logo=ffmpeg&logoColor=white"></a>
  <a href="#快速开始"><img alt="在 Codex 或 Claude Code 里用" src="https://img.shields.io/badge/Agent-Codex%20%7C%20Claude%20Code-6c5cff?style=flat-square"></a>
</p>

<p>
  <a href="https://haojingchen.github.io/ViralFactory/"><img alt="看示例片" src="https://img.shields.io/badge/看示例片-ff3d8b?style=for-the-badge&logo=youtube&logoColor=white"></a>
  <a href="#做自己的技能"><img alt="从视频做技能" src="https://img.shields.io/badge/从视频做技能-6c5cff?style=for-the-badge&logo=githubcopilot&logoColor=white"></a>
</p>

⭐ <em>觉得有用的话，点个 Star，让更多人看到 ViralFactory！</em>

</div>

<a href="https://haojingchen.github.io/ViralFactory/"><img src="../assets/readme/reel.webp" alt="示例片混剪：图表、地图、排行和历史故事，竖屏和横屏都有" width="100%"></a>
<p align="center"><sub>剪自示例片，全部由内置技能做成。<a href="https://haojingchen.github.io/ViralFactory/">到项目主页带声音看完整版。</a></sub></p>

## ViralFactory

ViralFactory（爆款工厂）给你的编程 Agent（Codex、Claude Code）一套**做视频的技能**。选一个技能，交给它一个题目、一份稿子、一段你的录音，或者一文件夹照片和视频，Agent 就在你自己的电脑上写稿、找图、配音，把每个镜头画出来。你拿到的是一条竖屏或横屏的 MP4，外加一个随时能接着改的工程。

<table>
<tr>
<td width="33%" valign="top"><h3>🖥️ 本机运行，零成本</h3>讲解类视频在无头浏览器里画、用本地模型配音。不要显卡，不要账号，每条视频不花钱。</td>
<td width="33%" valign="top"><h3>📦 技能就是数据</h3>一个技能是一个文件夹：JSON、Markdown 和示例片。导入别人的技能，不会在你的电脑上运行他们的任何代码。</td>
<td width="33%" valign="top"><h3>📏 量出来，不是看出来</h3>从视频做出的技能要和原片对比：二十多项测量，原片和新片并排，直到看起来是同一个系列。</td>
</tr>
</table>

## 更新

- **2026-12-21**：按新的开头和节奏规则重做两条示例片：**硬核科技拆解**「撕掉三成，二维码照样能扫」、**冷知识科普**「3000年前的蜂蜜，现在还能吃吗？」，替换同题的老片。
- **2026-12-21**：**假如推演**可以做带配音的竖屏版，适合手机；新增示例片《假如人类每天缩小1%》竖屏配音版（91 秒）。
- **2026-12-21**：**深度解读**新增示例片《为什么芯片这么贵》（黑金风格）。配音改为按故事节拍给语气（`tone`）；几句连读（`flow`）默认关闭，测试表明它只会让语速变慢。
- **2026-12-21**：爆款赢在前 3 秒。每条片子的第 0 帧都是完整画面（刷到时看到的封面），出规划前自动检查**开头和节奏**：钩子不超过 16 个字、8 秒内出第一个爆点、每 2–3 秒换一个画面。规划里附上开头 3 秒的连拍，并先让一个只看分镜的**新观众**（另一个 agent）打分。新增**选题和角度**：让它出点子，就给你几个候选标题挑。
- **2026-12-21**：`vf publish` 一键出**发布包**：3 个封面候选（3:4 和视频比例）、5 个标题、简介和话题、SRT 字幕，以及不带配乐的版本，方便在平台上配热门音乐。
- **2026-12-21**：新增两套高端风格**黑金**和**科技蓝**，配新版式（3D 图表、对比表、横幅标题、数据地图、带头像的引语卡），以及新技能**深度解读**（财经、科技深度讲解）。所有成片的字幕改用正确的简体字形和真正的粗体。
- **2026-12-21**：开始做视频前，agent 先给一份**创作规划书**：每一镜的画面预览、台词和说明。卡片上可以直接改台词、删镜并镜、要求换图，你点“开始制作”（或勾上“你定，直接做”）才开工；确认后编辑器里边渲染边出画面。每个技能自带检查规则，成片还会自动检查文字溢出和出画。
- **2026-12-21**：所有自己写稿的技能，动笔前先写**故事大纲**（悬念、对手或倒计时、升级、低谷、提前埋好的反转、结局），过完检查再写台词；从视频做技能时，也要学原片“为什么爆”。假如推演新增示例片《假如人类每天缩小1%》。
- **2026-12-13**：新技能：**歌词 MV**（歌词随唱逐字出现，卡在节拍上）、**照着拍**（手机看的拍摄卡，拍完按节拍剪好）、**假如推演**（按天推进的扁平卡通故事）。支持横屏成片、用自己的照片和视频做片子，每个技能都有自己的介绍页。
- **2026-12-12**：以 ViralFactory 首次发布：讲解类视频引擎、技能体系、技能广场和编辑器。

## 技能

一个技能就是一类视频：画面、声音、节奏、结构，再加几条示例片，都装在一个文件夹里。除了真人换角，其余都在普通电脑上就能跑。点技能名或图，可以打开它的介绍页和示例片。

<table>
<tr>
<td valign="top"><a href="../../skills/viralfactory/skills/recast/DESCRIPTION.md"><img src="../assets/readme/skills/recast.webp" alt="真人换角：原片、两个角色和换角后的成片并排" width="100%"></a>
<h3><a href="../../skills/viralfactory/skills/recast/DESCRIPTION.md">🎭 真人换角</a></h3>
保留原片的镜头、节奏、运镜和声音，把里面的人换成你的角色。交给它一段视频和每个角色的图，Agent 逐镜排方案，用视频模型生成（自己的显卡或云端都行），再和原片对照检查，观众看得出的问题就重做。花钱之前，会先给你看方案和报价。<a href="../../skills/viralfactory/types/recast/README.md">换角是怎么做出来的</a>。带声音的完整对比：<a href="https://haojingchen.github.io/ViralFactory/media/films/recast-duel.mp4">上面这条</a>，或点下面任意一条。<br><sub>任意比例 · 需要视频模型 · 只用你有权使用的视频</sub></td>
</tr>
</table>

<table>
<tr>
<td width="33%" align="center" valign="top"><a href="https://haojingchen.github.io/ViralFactory/media/films/recast-nol.mp4"><img src="../assets/readme/skills/recast-nol.webp" alt="动画短片：上为原片，下为换角后" width="100%"></a><br><b>动画短片</b><br><sub>22 秒 · 5 个镜头 · 2 个角色</sub></td>
<td width="33%" align="center" valign="top"><a href="https://haojingchen.github.io/ViralFactory/media/films/recast-cxk.mp4"><img src="../assets/readme/skills/recast-cxk.webp" alt="舞台与采访：上为原片，下为换角后" width="100%"></a><br><b>舞台与采访</b><br><sub>59 秒 · 9 个镜头 · 1 个角色</sub></td>
<td width="33%" align="center" valign="top"><a href="https://haojingchen.github.io/ViralFactory/media/films/recast-mj.mp4"><img src="../assets/readme/skills/recast-mj.webp" alt="演唱会：上为原片，下为换角后" width="100%"></a><br><b>演唱会</b><br><sub>50 秒 · 27 个镜头 · 1 个角色</sub></td>
</tr>
</table>

<table>
<tr>
<td width="50%" valign="top"><a href="../../skills/viralfactory/skills/quick-science/DESCRIPTION.md"><img src="../assets/readme/skills/quick-science.webp" alt="冷知识科普示例" width="100%"></a><br><b><a href="../../skills/viralfactory/skills/quick-science/DESCRIPTION.md">冷知识科普</a></b><br>一个好奇的问题，一分钟内讲明白。<br><sub>竖屏或横屏</sub></td>
<td width="50%" valign="top"><a href="../../skills/viralfactory/skills/ranking/DESCRIPTION.md"><img src="../assets/readme/skills/ranking.webp" alt="排行盘点示例" width="100%"></a><br><b><a href="../../skills/viralfactory/skills/ranking/DESCRIPTION.md">排行盘点</a></b><br>TOP 榜和从夯到拉，一个一个揭晓。<br><sub>竖屏或横屏</sub></td>
</tr>
<tr>
<td width="50%" valign="top"><a href="../../skills/viralfactory/skills/one-minute/DESCRIPTION.md"><img src="../assets/readme/skills/one-minute.webp" alt="一分钟看懂示例" width="100%"></a><br><b><a href="../../skills/viralfactory/skills/one-minute/DESCRIPTION.md">一分钟看懂</a></b><br>新闻快报的节奏，讲清一件事的来龙去脉。<br><sub>竖屏或横屏</sub></td>
<td width="50%" valign="top"><a href="../../skills/viralfactory/skills/tech-decoded/DESCRIPTION.md"><img src="../assets/readme/skills/tech-decoded.webp" alt="硬核科技拆解示例" width="100%"></a><br><b><a href="../../skills/viralfactory/skills/tech-decoded/DESCRIPTION.md">硬核科技拆解</a></b><br>把一个技术拆开，讲清里面的原理。<br><sub>竖屏或横屏</sub></td>
</tr>
<tr>
<td width="50%" valign="top"><a href="../../skills/viralfactory/skills/history-story/DESCRIPTION.md"><img src="../assets/readme/skills/history-story.webp" alt="人文历史解说示例" width="100%"></a><br><b><a href="../../skills/viralfactory/skills/history-story/DESCRIPTION.md">人文历史解说</a></b><br>用电影感的画面，讲一个地方、一段航程或一个时代。<br><sub>竖屏或横屏</sub></td>
<td width="50%" valign="top"><a href="../../skills/viralfactory/skills/fallacy-debunk/DESCRIPTION.md"><img src="../assets/readme/skills/fallacy-debunk.webp" alt="谬误拆解示例" width="100%"></a><br><b><a href="../../skills/viralfactory/skills/fallacy-debunk/DESCRIPTION.md">谬误拆解</a></b><br>一个看似成立的结论，用数字一步步推翻。<br><sub>横屏</sub></td>
</tr>
<tr>
<td width="50%" valign="top"><a href="../../skills/viralfactory/skills/history-film/DESCRIPTION.md"><img src="../assets/readme/skills/history-film.webp" alt="胶片冷知识示例" width="100%"></a><br><b><a href="../../skills/viralfactory/skills/history-film/DESCRIPTION.md">胶片冷知识</a></b><br>历史人物的冷知识，配上古画，装进一格木纹胶片。<br><sub>竖屏</sub></td>
<td width="50%" valign="top"><a href="../../skills/viralfactory/skills/study-notes/DESCRIPTION.md"><img src="../assets/readme/skills/study-notes.webp" alt="手账知识笔记示例" width="100%"></a><br><b><a href="../../skills/viralfactory/skills/study-notes/DESCRIPTION.md">手账知识笔记</a></b><br>像翻一页手账，把方法讲得好懂又好记。<br><sub>竖屏或 3:4</sub></td>
</tr>
<tr>
<td width="50%" valign="top"><a href="../../skills/viralfactory/skills/what-if/DESCRIPTION.md"><img src="../assets/readme/skills/what-if.webp" alt="假如推演示例" width="100%"></a><br><b><a href="../../skills/viralfactory/skills/what-if/DESCRIPTION.md">假如推演</a></b><br>一个“假如”的设定，推成一场天马行空的冒险：有对手、有倒计时、从你的房间一路升级到太空，最后反转。扁平动画：横屏字幕配音乐，或者竖屏加配音。<br><sub>横屏或竖屏</sub></td>
<td width="50%" valign="top"><a href="../../skills/viralfactory/skills/lyric-mv/DESCRIPTION.md"><img src="../assets/readme/skills/lyric-mv.webp" alt="歌词MV示例" width="100%"></a><br><b><a href="../../skills/viralfactory/skills/lyric-mv/DESCRIPTION.md">歌词MV</a></b><br>你的歌和歌词，做成逐字跟唱、大小混排的动态歌词 MV。整首歌就是声音。<br><sub>横屏或竖屏</sub></td>
</tr>
<tr>
<td width="50%" valign="top"><a href="../../skills/viralfactory/skills/shoot-along/DESCRIPTION.md"><img src="../assets/readme/skills/shoot-along.webp" alt="照着拍示例" width="100%"></a><br><b><a href="../../skills/viralfactory/skills/shoot-along/DESCRIPTION.md">照着拍</a></b><br>照着拍摄卡用手机拍几段，自动剪成一条卡点 vlog：每段挑最好的一截、切点对上节拍、叠上字和配乐。<br><sub>竖屏</sub></td>
<td width="50%" valign="top"><a href="../../skills/viralfactory/skills/deep-dive/DESCRIPTION.md"><img src="../assets/readme/skills/deep-dive.webp" alt="深度解读示例" width="100%"></a><br><b><a href="../../skills/viralfactory/skills/deep-dive/DESCRIPTION.md">深度解读</a></b><br>财经科技深度解读，把一件大事讲透：金色大数字、倾斜图表、对比表和地图，十二种风格可选，从黑金、水墨到黑板、像素。<br><sub>横屏或竖屏</sub></td>
</tr>
<tr>
<td width="50%" valign="top"><a href="../../skills/viralfactory/skills/case-board/DESCRIPTION.md"><img src="../assets/readme/skills/case-board.webp" alt="推理画板示例" width="100%"></a><br><b><a href="../../skills/viralfactory/skills/case-board/DESCRIPTION.md">推理画板</a></b><br>照片、票据、便签和小图表钉在同一块板上，用红线连起来，镜头跟着线索走。适合复盘事件、追踪一笔钱、讲清一个原理。<br><sub>横屏或竖屏</sub></td>
<td width="50%" valign="top"><h3>＋ 你自己的技能</h3>做好后和这些内置技能放在一起用。见<a href="#做自己的技能">做自己的技能</a>。<h3>🧩 通用组件</h3>讲解类技能都能调用同一套<a href="../../skills/viralfactory/types/explainer/components/CATALOG.md">动态图形组件</a>：排名赛跑、仪表盘、关系图、飞线地图、聊天记录、文件、倒计时等，每个都有单独设计的横屏和竖屏版。</td>
</tr>
</table>

## 手里有什么，就从什么开始

| 交给它 | 会怎样 |
| --- | --- |
| **一个题目** | 「章鱼为什么有三颗心？」Agent 查资料、写稿。 |
| **一份稿子** | 你自己写的稿子，一句一个镜头，一字不改。 |
| **你的录音** | 你自己录的旁白，转写成分镜，原声留作配音。 |
| **照片和视频** | 一文件夹你自己的图片和视频，先用在镜头里，缺的再去搜；你自己的素材不加署名。 |

<table>
<tr>
<td width="50%" valign="top"><img src="../media/apollo-in.jpg" alt="放进去的照片和视频" width="100%"><br><sub>放进去的：一文件夹阿波罗 11 号的素材，10 张 NASA 照片和 2 段 NASA 视频。</sub></td>
<td width="50%" valign="top"><img src="../assets/readme/apollo11.webp" alt="做出来的人文历史解说" width="100%"><br><sub>做出来的：围绕这些素材的一条横屏人文历史解说。</sub></td>
</tr>
</table>

## 能得到什么

**一条视频，要什么比例出什么比例**。可以直接发布的 MP4，连同背后的工程文件。要另一种比例？一条命令就能用同一份稿子和配音，把它重做一遍：

```bash
python3 scripts/vf.py reframe octopus octopus-wide --ratio 16:9
```

**一个别人也能用的技能**。一类视频的做法，装在一个只有文字、数据、图片和视频的文件夹里，不含代码。打包成一个 .zip 发给别人，对方导入后，就能用自己的题目做出同款。

```bash
python3 scripts/vf.py skill pack my-style -o my-style.zip    # 打包发出去
python3 scripts/vf.py skill install my-style.zip              # 对方导入
```

**一个浏览器里的编辑器**。每条视频都在编辑器里打开：左边文稿，中间视频，右边 Agent，下面一排分镜。开始制作前，Agent 先在对话里给一份**创作规划**（见下图）：每一镜的画面预览、台词和说明，可以直接改台词、删镜并镜、要求换图，点「开始制作」才开工，之后边渲染边出画面。改一句字幕，镜头跟着变；可以换图、剪头尾、调顺序；也可以直接对 Agent 说「第 3 镜换一张图」。只重做改到的部分。打开方式：在网页（`vf.py studio`，http://localhost:8780）的「我的作品」里点「在编辑器打开」，编辑器在 http://localhost:8770。Agent 在聊天里做的视频也会出现在「我的作品」里。

<img src="../assets/editor.jpg" alt="编辑器：右边 Agent 对话里是创作规划，每一镜有画面预览、台词和说明，下方是「要改」和「开始制作」" width="100%">

## 快速开始

**让 Agent 帮你装。** 在 Codex 或 Claude Code 里说：

```text
按 https://github.com/HaojingChen/ViralFactory 的快速开始装好 ViralFactory，
然后用冷知识科普做一条：章鱼为什么有三颗心？
```

**或者自己装。** 做讲解视频，一台普通的 Linux、macOS 或 Windows 电脑就够。先装好 Python 3.10+、ffmpeg 6+、Node.js 18+ 和 Chrome（Windows 上用自带的 Edge 也行），然后：

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/HaojingChen/ViralFactory.git
cd ViralFactory && git sparse-checkout set skills/viralfactory && cd skills/viralfactory

python3 scripts/vf.py setup                                  # 检查已经有什么、还缺什么
python3 scripts/vf.py setup --install --tts --agent codex     # 装好其余部分，并把技能装进 Codex（或者 --agent claude）
python3 scripts/vf.py studio                                # 打开网页 http://localhost:8780
```

Windows 上把 `python3` 换成 `py`，或者在 WSL2 里运行。缺什么，`setup` 会给出你这个系统的安装命令。配音环境约 2 GB，每个配音模型第一次使用时再下载约 4 GB。

然后对 Agent 说：

- 「用冷知识科普做一条：章鱼为什么有三颗心？」
- 「用 ~/apollo 里的照片和视频，做一条横屏的人文历史解说」
- 「把这条视频做成技能：~/Downloads/liked.mp4」

做好的视频会出现在网页的「我的作品」里，点「在编辑器打开」就能继续改。

<sub>目前只在 Linux 上实测过；macOS 和 Windows 代码已支持，但还没有实际跑过，遇到问题欢迎提 issue。完整安装说明：[skills/viralfactory/README.md](../../skills/viralfactory/README.md#install)。</sub>

## 做自己的技能

交给 Agent 一条喜欢的视频、一段描述，或者一条你已经做好的视频。它拆解这条视频、写成技能，换一个题目试做，再和原片对比，直到看起来是同一个系列。

<img src="../assets/readme/make-skill-zh.png" alt="一条喜欢的视频，经过拆解、对应、写技能、试做、和原片对比；不一致就回到写技能，是同一系列就得到你的技能：一个能分享的文件夹。" width="100%">

技能只学形式，不搬原片的文字、图片、音乐、品牌和人。

## 常见问题

<details>
<summary><b>需要显卡吗？</b></summary>
<br>
讲解类视频不需要：配音在 CPU 上跑，画面在浏览器里画。真人换角需要视频模型，可以用云端的（不需要显卡），也可以用自己的显卡。
</details>

<details>
<summary><b>做一条要花多少钱？</b></summary>
<br>
讲解类视频除了 Agent 本身的用量，不花别的钱：配音、配乐、音效和搜图都是免费的。真人换角的费用取决于视频模型和镜头数；Agent 会先给整个方案报价（含重做的预留），得到你同意才花钱。
</details>

<details>
<summary><b>竖屏还是横屏？</b></summary>
<br>
每个技能都写明了适合的比例：手机用 9:16，其他地方用 16:9，有的技能还支持 3:4。开始时选一个；已经做好的片子，也可以用 <code>vf reframe</code> 换个比例重做。
</details>

<details>
<summary><b>能做英文视频吗？</b></summary>
<br>
能。开始时加 `--language English`（或在 `explainer.json` 里写 `"language": "English"`），用英文写脚本，配音、字幕和时间轴就会换成英文。默认仍是中文。
</details>

<details>
<summary><b>用的是什么配音？能换吗？</b></summary>
<br>
中文视频默认用网上流行的<b>曼波</b>配音。第一次配音时会自动获取，出处见 <a href="../../cite.md">cite.md</a>。想换声音，在 <code>skills/viralfactory</code> 里运行：<code>python3 scripts/voice.py speakers</code> 列出所有声音，<code>voice.py default 名字</code> 设为所有新视频的默认，<code>voice.py default none</code> 恢复每个技能自己的声音，<code>voice.py add</code> 加入你自己的录音。
</details>

<details>
<summary><b>图片从哪里来？</b></summary>
<br>
先用你自己的。不够再从 Wikimedia Commons 搜（NASA 的公有领域档案也在里面，不需要 key），或者用免费 key 接入 Pexels。每张图都记下出处和许可：每条片子旁边会生成一份 `cite.md`，按镜头列出所有出处；画面上不放署名，需要署名的写进发布说明。
</details>

## 出处和协议

示例片中的图片和视频片段来自 Wikimedia Commons 和 NASA，按各自的许可使用；配乐来自 Kevin MacLeod（incompetech.com，CC BY），音效为 CC0；歌词MV的示例片用的是 zonble 的[《每顆星球都在加速離去》](https://archive.org/details/every_planet_Is_leaving)（CC BY 3.0）和 Josh Woodward 的 [Afterglow](https://www.joshwoodward.com/song/Afterglow)（CC BY 4.0），歌词是歌曲本身的歌词；照着拍的示例片用 Wikimedia Commons 上的手机实拍片段（Wiki Loves Africa，大多为 CC BY-SA 4.0）代替用户自己拍的素材，因此这两条片子也按 CC BY-SA 4.0 发布；假如推演的场景用了 [Fluent Emoji](https://github.com/microsoft/fluentui-emoji) 图标（Microsoft，MIT 许可）。所有出处都列在[项目主页](https://haojingchen.github.io/ViralFactory/)，并按片子逐条列在 [cite.md](../../cite.md) 里。项目主页的标题字体取自[得意黑 Smiley Sans](https://github.com/atelier-anchor/smiley-sans)（SIL OFL 1.1）的子集；片子里用到的字体和许可见 [types/explainer/fonts](../../skills/viralfactory/types/explainer/fonts)。

请只对你拥有或已获授权的视频换角。ViralFactory 不去除水印、台标或平台标识：原片里有的，成片里也会有。

[MIT](../../LICENSE) © 2026 HaojingChen

## ⭐ Star 趋势

<a href="https://www.star-history.com/#HaojingChen/ViralFactory&Date">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=HaojingChen/ViralFactory&type=Date&theme=dark">
    <img alt="Star 趋势" src="https://api.star-history.com/svg?repos=HaojingChen/ViralFactory&type=Date" width="600">
  </picture>
</a>
