# Astra Cut · 影视原声剪辑

**一个问题，一段原声，一组能改变答案的画面。** 用 Python 和 FFmpeg 把剪辑决策写进时间线，保留人来决定的部分：从谁的眼睛看，在谁的脸上停，哪一句话应该留到最后。

## 《问君》｜62 秒看懂一次跨集剪辑

[![《问君》播放入口：大明王朝1566，嘉靖与海瑞的君臣问答](docs/media/poster.jpg)](docs/media/wenjun.mp4)

[完整 MP4 · 9.55 MB](docs/media/wenjun.mp4)　·　[逐镜表](docs/wenjun.md)　·　[27 镜时间线](examples/wenjun.json)　·　[带章节播放器源码](docs/index.html)

试着看两遍。第一遍听嘉靖和海瑞谈江山；第二遍看 **26.36 秒**：殿里的话没停，画面却换成了堤上拉绳的人。直到这里，观众才知道这一句比方有多重。

| 成片位置 | 画面怎么切 | 为什么切 |
| :-- | :-- | :-- |
| 07.04 → 08.36 → 09.52 | 嘉靖、裕王、世子 | 让称呼和脸对齐，先立住三代人的位置。 |
| 26.36 → 28.28 → 30.12 | 入水、绳索、俯拍 | 用动作方向串起三镜。声音在第 46 集，画面到了第 3 集。 |
| 39.92 → 42.44 → 44.44 | 病榻上的手、诏书、病容 | 不补解释，让后来的事回答当下的问题。 |
| 54.76 → 57.20 | 白衣世子、雪中仰头的人 | 最后一句仍在殿里，观众已看到送别。 |

## 一部剧，三种剪法

| 作品 | 叙事起点 | 成片数据 | 可复用文件 |
| :-- | :-- | :-- | :-- |
| 问君 | 嘉靖问的是谁能留下 | 62.72 s · 27 镜 · 26 条对白 | [逐镜表](docs/wenjun.md) / [JSON](examples/wenjun.json) |
| 两难 | 胡宗宪曾是追问者，如今成了被问的人 | 62.72 s · 34 镜 · 22 条对白 | [逐镜表](docs/liangnan.md) / [JSON](examples/liangnan.json) |
| 孤臣 | 海瑞问百姓住哪儿，最后问到自己的家人 | 92.64 s · 54 镜 · 37 条对白 | [逐镜表](docs/guchen.md) / [JSON](examples/guchen.json) |

这里有 **115 个带动机的剪点和镜头**。示例 JSON 是剪辑决策表，不是自动下载器。只有《问君》附完整观看版；另外两部提供纸面剪辑和复盘。

## 跑一次全流程

需要 Python 3.10+。建议使用虚拟环境。测试片自动生成两张测试卡、两路不同音高的提示音和一条配乐，不需要剧集、网盘或商用字体。

```bash
git clone https://github.com/JerryZ01/astra-cut-video.git
cd astra-cut-video
python -m pip install -r requirements.txt
python scripts/demo.py work/first
python -m unittest discover -s tests -v
```

打开 `work/first/demo.mp4`。第 2 秒先换画面，过 12 帧再换声音；最后用 8 帧叠化返回。目录内还有 JSON、SRT 和 48 kHz 分轨。重跑请用新目录。要看完整成片，打开仓库里的 `docs/index.html`，点章节即可跳到相应剪点。

## 用自己的素材

1. **定视角**：写出第一问和最后一个画面，按人物关系挑候选对白。见 [剪辑手册](docs/workflow.md)。
2. **先剪声音**：原剧台词、环境和新配乐分开处理。见 [配乐与返修](docs/audio.md)，包括《孤臣》约 80 秒处的断乐复盘。
3. **再排画面**：用 [时间线规范](docs/timeline.md) 编辑 JSON，检查源帧、叠化、硬字幕和口型。
4. **交付**：先预览再渲染，用 [命令清单](docs/commands.md) 全片解码；只改声音就验证画面码流没变。

| 想做的事 | 工具 |
|---|---|
| 半秒联系表、候选切点、纸面剪辑 | `contact.py` · `inspect_plan.py` |
| 可选的本地分离、乐句衔接、初混与断乐检查 | `separate.py` · `bed.py` · `mix.py` · `audit.py` |
| 分镜调色、双语字卡、原话字幕、可选自有水印 | `looks.py` · `render.py` |
| 锁画换声、响度和时长、视频流哈希 | `remux.py` · `verify.py` |

脚本在 [scripts/](scripts/)。也可以把 [SKILL.md](SKILL.md) 交给支持本地技能的剪辑助手。工具不会代写人物台词，不会自动辨认说话人、判断版权或发布作品。

**许可**：[MIT](LICENSE) 覆盖原创代码、文档和剪辑决策。示例视频、剧集台词、配乐及其他第三方素材不随代码授权，详见 [NOTICE](NOTICE.md)。
