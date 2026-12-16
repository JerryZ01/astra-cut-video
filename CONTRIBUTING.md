# 贡献一种剪法

我们收的是**剪辑决策**。即使没有权利公开素材，也欢迎单独写一篇带时间码的研究笔记。请先在 [风格索引](catalog.json) 查重：同一场戏可以剪出不同逻辑，单纯换 BGM 或滤镜不是另一种剪法。

## 先提一个可验证的剪点

复制下面的卡片，在 PR 中填写。请不要在议题或分支里上传未获授权的样片。

> **剪法、片名、视角**：
> **一句话问题**：
> **成片的第几镜、哪几帧**：
> **听到什么 / 看到什么**：
> **如果不切，观众会少明白什么**：
> **用自有素材能做的十秒练习**：
> **来源、署名、可公开与可再用范围**：

## 上架播放页

1. 选短英文 ID，如 `late-train`。写 `examples/late-train.json`，不要写绝对路径。可选 [通用纸剪](examples/ring.json) 或 [11:8 原声渲染计划](examples/wenjun.json)。字段见[时间线规范](docs/timeline.md)。所有镜头都要有具体的 `note`。
2. 只放有权公开的完整观看版 `docs/media/late-train.mp4` 及 16:9 封面 `late-train.jpg`。使用 H.264、yuv420p、AAC、faststart；给这一支 MP4 单独增加 .gitignore 例外。不要把整集、母版、模型、字体或私有链接纳入 Git。
3. 复制 [catalog.json](catalog.json) 的一项。填写 `id / category / style / source / en / hook / method / sound / color / exercise` 及 `chapters`。每章是 **[从 1 起的镜号, 标题, 说明]**，首章从 1 开始，后续严格递增。网页据此换算真实帧，勿手填显示秒数。
4. 可选 `attachment`：仅在有权公开且已拿到真实的 GitHub 视频附件 URL 时填写。普通文件路径不是附件。没有该字段仍能在 Pages 播放，不会生成 README 原生播放器。请勿沿用其他作品的附件。
5. 在 [NOTICE](NOTICE.md) 补充来源和权利范围，执行下面的命令。提交生成的逐镜表、`docs/library.js`、README 自动生成区及源文件；不要手改生成区。

```bash
python -m pip install -r requirements.txt
python scripts/inspect_plan.py examples/late-train.json
python scripts/verify.py docs/media/late-train.mp4 --plan examples/late-train.json
python scripts/gallery.py
python scripts/gallery.py --check
python -m unittest discover -s tests -v
```

## 验收

- 双击 `docs/index.html`，检查完整起播、切换风格、首尾两镜、跨时空接点、半速和 CSV。重新打开带 `#作品ID/镜号` 的链接，检查定位。每镜切点以新镜头的入点为准，包含叠化。
- 可选浏览器测试：另装 Python 版 Playwright，在已安装 Edge 的机器执行 `python tests/check_player.py --channel msedge`，或使用支持 H.264 的 Chromium。加 `--site https://jerryz01.github.io/astra-cut-video/` 验收已部署的网站。
- [声音验收](docs/audio.md) 要听人声、音乐分轨和最后两秒。标明哪些是原场混音、哪些是另配或重组；不要把重组的台词当作纪实引语。
- 如果你部署自己的分支，请替换 `scripts/gallery.py` 的站点根路径、`docs/index.html` 和 `docs/studio.js` 中的仓库地址，再生成索引。
