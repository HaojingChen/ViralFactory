# 真人换角

> 保留原片的动作和镜头，把角色换成你的人

![真人换角](cover.jpg)

## 能做什么

- 输入：一段原视频，加上每个角色一张照片，说清谁换成谁
- 产出：和原片同样长度、同样镜头的视频，角色换成你的人；背景、运镜、剪辑、配乐都保留
- 视频模型可选：本机量化模型，或者 Wan、Seedance、Runway 等云端模型（按所选模型计费）

## 效果展示

点图可以有声播放完整对比，原片和换角后同步播放。

<table>
<tr>
<td width="50%" align="center" valign="top"><a href="https://haojingchen.github.io/ViralFactory/media/films/recast-duel.mp4"><img src="examples/duel.jpg" height="200" alt="宿命对决"></a><br><sub>宿命对决<br>15 秒 · 3 个镜头 · 2 个角色</sub></td>
<td width="50%" align="center" valign="top"><a href="https://haojingchen.github.io/ViralFactory/media/films/recast-cxk.mp4"><img src="examples/cxk.jpg" height="200" alt="舞台与采访"></a><br><sub>舞台与采访<br>59 秒 · 9 个镜头 · 1 个角色</sub></td>
</tr>
<tr>
<td width="50%" align="center" valign="top"><a href="https://haojingchen.github.io/ViralFactory/media/films/recast-nol-full.mp4"><img src="examples/nol-full.jpg" height="200" alt="非凡之爱：双人动漫版"></a><br><sub>非凡之爱：双人动漫版<br>65 秒 · 20 个镜头 · 2 个角色</sub></td>
<td width="50%" align="center" valign="top"><a href="https://haojingchen.github.io/ViralFactory/media/films/recast-nol-duo.mp4"><img src="examples/nol-duo.jpg" height="200" alt="非凡之爱：真人版"></a><br><sub>非凡之爱：真人版<br>65 秒 · 19 个镜头 · 2 个角色</sub></td>
</tr>
<tr>
<td width="50%" align="center" valign="top"><a href="https://haojingchen.github.io/ViralFactory/media/films/recast-nol-suit.mp4"><img src="examples/nol-suit.jpg" height="200" alt="非凡之爱：西装男与女仆版"></a><br><sub>非凡之爱：西装男与女仆版<br>65 秒 · 19 个镜头 · 2 个角色</sub></td>
<td width="50%" align="center" valign="top"><a href="https://haojingchen.github.io/ViralFactory/media/films/recast-nol.mp4"><img src="examples/nol.jpg" height="200" alt="非凡之爱：开场片段"></a><br><sub>非凡之爱：开场片段<br>22 秒 · 5 个镜头 · 2 个角色</sub></td>
</tr>
<tr>
<td width="50%" align="center" valign="top"><a href="https://haojingchen.github.io/ViralFactory/media/films/recast-mathematicians.mp4"><img src="examples/mathematicians.jpg" height="200" alt="新宿决战：数学家版"></a><br><sub>新宿决战：数学家版<br>96 秒 · 142 个镜头，换了 91 个 · 7 个角色</sub></td>
<td width="50%" align="center" valign="top"><a href="https://haojingchen.github.io/ViralFactory/media/films/recast-mj.mp4"><img src="examples/mj.jpg" height="200" alt="演唱会"></a><br><sub>演唱会<br>50 秒 · 27 个镜头 · 1 个角色</sub></td>
</tr>
</table>

换角后的画面都由 AI 生成，出现的真人形象没有本人参与，也不代表本人观点。有几条是早期试验，成片里没有保留原片的水印。

原片版权归各自的权利人，只用来演示换角效果，出处见仓库的 [cite.md](https://github.com/HaojingChen/ViralFactory/blob/main/cite.md)。

## 如何使用

1. 在 ViralFactory 网页上选这个技能，上传原视频和角色照片；或者在 Codex / Claude Code 里说「用真人换角技能，把这段视频的女主换成这张图」。
2. agent 切镜、认角色、规划生成窗口，出一张确认卡片：用哪个模型、换哪些镜头、花多少。
3. 你确认后才开始生成。编辑器里一镜一镜换上，坏的镜头单独重做。

## 注意事项

- 生成按小时算：本机 GPU 要排队，云端模型按秒计费，卡片上会写清楚。
- 只换你有权使用的人像；真人照片尽量正脸、清晰、全身或半身。
- 原视频请用你自己拥有或已获授权的。ViralFactory 不去除水印、台标或平台标识：原片里有的，成片里也会有。
- 需要先装好 ViralFactory。
