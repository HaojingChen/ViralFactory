# 假如推演

> 一个“假如”的设定，推成一场天马行空的冒险：有对手、有倒计时、有反转

![假如推演](cover.jpg)

## 能做什么

- 输入：一个“假如”的设定，越敢想越好，比如：假如人类每天缩小 1%？假如重力每天减弱 1%？假如人每天需要的睡眠少 1%？假如月亮消失了？
- 产出：16:9 横屏动画短片，2–3.5 分钟，讲一个完整的冒险故事：开头抛出一个带悬念的问题，一个对手和一个倒计时，从你的房间一路升级到城市、全人类和太空，中间撞墙，最后被设定本身带出的反转翻盘。全部由代码画成的扁平卡通场景（房间、商店、办公室、城市、太空、控制室……），简笔小人、图标、价签、招牌和“日报”屏幕；左上角的计数器随天数一路跳动；对手（比如楼下的猫）收着“日报”反复登场，反应一次比一次大。没有配音，底部白字黑边字幕讲故事，配欢快的放克音乐和音效。也能做 9:16 竖屏配音版（约 90–110 秒，本地配音，字幕放大，适合手机刷到）。
- 适合：脑洞推演、反转故事、科技和生活的连锁反应。一句一镜，硬切为主，节奏快。

## 效果展示

点海报可以有声播放示例片。

<table>
<tr>
<td align="center" valign="top"><a href="https://haojingchen.github.io/ViralFactory/media/films/shrink-tall.mp4"><img src="examples/shrink-tall.jpg" height="200" alt="假如人类每天缩小1%（竖屏配音版）"></a><br><sub>假如人类每天缩小1%（竖屏配音版）</sub></td>
<td align="center" valign="top"><a href="https://haojingchen.github.io/ViralFactory/media/films/shrink.mp4"><img src="examples/shrink.jpg" height="200" alt="假如人类每天缩小1%"></a><br><sub>假如人类每天缩小1%</sub></td>
<td align="center" valign="top"><a href="https://haojingchen.github.io/ViralFactory/media/films/sleep.mp4"><img src="examples/sleep.jpg" height="200" alt="假如人类每天少睡1%"></a><br><sub>假如人类每天少睡1%</sub></td>
<td align="center" valign="top"><a href="https://haojingchen.github.io/ViralFactory/media/films/battery.mp4"><img src="examples/battery.jpg" height="200" alt="假如电池每天进步1%"></a><br><sub>假如电池每天进步1%</sub></td>
</tr>
</table>

## 如何使用

1. 在 ViralFactory 网页上选这个技能，写下你的“假如”；或者在 Codex / Claude Code 里说
   「用假如推演技能做一条视频：假如人每天少睡 1%」。
2. agent 先算好数字（每天 1% 的复利、翻倍要多少天），再写一份故事大纲（问题、对手、升级阶梯、低谷、反转、结局），过完十条检查，才写 45–70 句字幕；每句配一个场景，本机渲染。编辑器里能边做边看，逐镜修改。
3. 满意后导出 MP4。也可以把这个技能打包发给别人，对方导入后就能做同款。

## 注意事项

- 渲染约 5–10 分钟（本机，不用显卡）；agent 写稿的时间另算。不用搜图，画面全部是代码画的，每一期风格都一样。
- 本地运行，不花钱。图标来自 Microsoft Fluent Emoji（MIT 许可），第一次用时下载一次；配乐是 Kevin MacLeod 的 Got Funk（CC BY 3.0），片尾署名。
- 照着一条参考视频的样子做的：学的是画面、节奏和结构（计数器、日报、按天推进），不含原片的设定、文字、角色和音乐。原片是手绘动画，人物有表演；这里的人物是代码画的简笔小人，用姿势和对话气泡表达情绪。
- 设定可以是假的，推出来的后果尽管天马行空；但起点的事实和算术要对：人口、价格、需要多久、科学上怎么说。数字前后要一致。
- 不用真实的品牌、公司或人物当旁观者或“你”。
- 需要先装好 ViralFactory。
