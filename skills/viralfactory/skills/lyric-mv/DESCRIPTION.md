# 歌词MV

> 你的歌和歌词，做成一条动态歌词排版的 MV

![歌词MV](cover.jpg)

## 能做什么

- 输入：你的一首歌（音频文件）和它的歌词（每行一句；有 LRC 更好）。可以是你自己写的歌，也可以是允许使用的 CC 授权歌曲。
- 产出：一条动态歌词排版 MV，16:9 横屏或 9:16 竖屏，长度就是你选的那一段歌（一段主歌加一段副歌，60–90 秒最常见）。歌词跟着演唱一个字一个字出现：一两个关键词用毛笔字（英文用手写体）放大发光，其余用小号宋体或大写字母，大小混排、上下错落、竖排、引号、字距拉开轮流出现；左边一张“正在播放”卡片（封面、歌名、歌手、进度条），背后是模糊变暗的封面、图片、视频或代码画的星空和光斑，跟着歌慢慢移动。切镜落在节拍上，整首歌就是声音：没有配音、没有字幕条、没有音效。
- 适合：原创歌曲、翻唱（有授权的）、CC 授权歌曲的歌词视频，中文和英文都可以。

## 效果展示

点海报可以有声播放示例片。

<table>
<tr>
<td align="center" valign="top"><a href="https://haojingchen.github.io/ViralFactory/media/films/every-planet.mp4"><img src="examples/every-planet.jpg" height="200" alt="每顆星球都在加速離去"></a><br><sub>每顆星球都在加速離去</sub></td>
<td align="center" valign="top"><a href="https://haojingchen.github.io/ViralFactory/media/films/afterglow.mp4"><img src="examples/afterglow.jpg" height="200" alt="Afterglow"></a><br><sub>Afterglow</sub></td>
</tr>
</table>

## 如何使用

1. 在 ViralFactory 网页上选这个技能，放进歌曲文件和歌词；或者在 Codex / Claude Code 里说
   「用歌词MV技能给这首歌做一条 MV：song.mp3，歌词在 lyrics.txt」。
2. agent 先在本机听歌：找出节拍和每一句歌词是什么时候唱的（有 LRC 就直接用 LRC 的时间），逐句核对时间；再给每句挑关键词、排版和背景图，本机渲染。编辑器里能边做边看，逐镜修改。
3. 满意后导出 MP4。也可以把这个技能打包发给别人，对方导入后就能做同款。

## 注意事项

- 渲染约 4–8 分钟（本机，不用显卡）；听歌对时间约 1–3 分钟。时间是自动对出来的，agent 会逐句检查，但人声被乐器盖住的地方偶尔会差半拍，导出前最好自己看一遍。
- 本地运行，不花钱。示例片的歌和歌词：zonble 的《每顆星球都在加速離去》（CC BY 3.0，Internet Archive）和 Josh Woodward 的 Afterglow（CC BY 4.0，joshwoodward.com），画面来自 Wikimedia Commons，署名在片子里。
- 歌词只用歌曲本身的歌词，不改写、不增删。歌要有使用权：你自己的歌，或 CC BY / CC BY-SA / CC0 / 公有领域的歌，署名写在 `song` 里，发布时放进简介。没有授权的商业歌曲只能自己看，不能发布。
- 照着一条参考视频的样子做的：学的是版式和节奏（左边唱片卡、右边大小混排逐字出现的歌词、模糊封面做底），不含原片的歌、歌词、画面和频道标识。原片一首歌只有一个画面；这里每一句是一个镜头，换段落时换图或换视频。
- 不用真人照片做主画面，不用品牌。
- 需要先装好 ViralFactory；听歌对时间要装好学习环境（SenseVoice）。
