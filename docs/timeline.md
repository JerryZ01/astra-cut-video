# 时间线契约

六部的 `video` 均使用 **从 0 开始、含入不含出** 的成片帧区间。`catalog.json` 的章节则按人读的第几镜编号，从 **1** 开始。下方第一种时间线用于原声模板，第二种保留其他工程的剪辑信息。两种均可交给 `scripts/inspect_plan.py` 或在浏览器导出 CSV。

## A · 原声混剪渲染计划

可从 [《问君》](../examples/wenjun.json) 的一个镜头看起，也可运行 `python scripts/demo.py work/first` 后修改更短的 `work/first/plan.json`。

## 时间和路径

- `fps` 为整数恒帧率，`frames` 为总帧数，时长是二者之商。全部入出点都是整数帧，区间左闭右开。每个边界分别按 `round(frame × 48000 / fps)` 转成采样，禁止逐镜四舍五入后累加。
- `sources` 以片段 ID 为键，`file` 相对 JSON 目录或 `--root`，不允许绝对路径或跳出工程目录。`episode` 和 `offset_seconds` 仅用于人工找片。节目秒数 = 窗口起始秒 + `in_frame / fps`。不同发行版的片头、删减和码率可能不同。
- 比如《问君》首镜取自 E46：窗口从 1055 秒开始，局部入点第 1112 帧，25 fps，节目入点为 1099.48 秒。不要把整集简单改名为片段文件，否则时间不对。

## 图片与包装

`video` 按入画顺序覆盖全部帧。`clip` 指片段，`in_frame` 为局部源入点，`start`、`end` 为成片区间。`note` 必须能回答“为什么在这里切”。

```json
{
  "start": 154, "end": 176, "clip": "1120", "in_frame": 12,
  "center": 320, "top": 0, "height": 286,
  "dissolve": 12, "look": "gate", "note": "先看听者，再听回答"
}
```

此段仅示意字段，不是完整计划。`dissolve` 是入镜叠化帧数，前一镜的 `end` 必须等于当前 `start + dissolve`；0 是硬切。禁止三镜同叠，首镜不能叠入。按过渡中心设计时，入点前移半个叠化长度，源画面也要留足余量。

当前渲染模板接收等帧率、方像素、640:348、SDR 的窗口，如 1920×1044。`center`、`top`、`height` 用 640×348 参考格表示水平中心、顶边和高度，宽度由 990:578 画窗决定。先在素材层构图和套 LUT，再叠字。16:9、竖屏、HDR 等请先自行按构图转换，不要拉伸。输出固定 11:8，预览 990×720，正式 1980×1440。

`look` 可用 `none`（默认）、`hall`（暖殿）、`gate`（逆光）、`red`（红袍）、`edict`（纸张）、`river`（暗水）、`foam`（浪花）、`snow`（冷雪）。字体不套 LUT。

`title` 为片名；`pack` 提供 `series`、`series_en`、`title_en`、双字 `seal`。`dialogue` 的每行是 `[起帧,止帧,原话]`；`quotes` 是 `[起帧,止帧,白字,红字,英文上,英文下]`。同类互不重叠。观点卡不读、不进入 SRT。字体字宽不同，超出安全区应缩句或改模板。

## 声音

`audio` 的时间字段和视频相同，但允许跨镜。`role` 可选 `对白`、`同期`、`环境`，`db` 为相对增益，`fade_in`、`fade_out` 以秒计。`music_curve` 按帧号递增给出 `[帧,相对dB]`，线性插值。乐曲不嵌入 JSON，每次初混用 `--bgm` 明确指定。

《问君》《两难》《孤臣》的渲染计划，不包含分离模型、原片或商业音乐。其音频切点记录的是**终混前**的素材关系，而非终混本身。重做需重新对齐和监听；仅回放已有终混时直接给 `render.py --audio` 音轨即可。

## B · 跨风格纸面剪辑

`"format": "astra-paper/1"` 保留剪辑决策，不假设所有源片同帧率，也不捏造能自动重建的 11:8 工程。示例：[迟到的戒指](../examples/ring.json) / [算不清的账](../examples/ledger.json) / [抉择](../examples/wyd.json)。

- `sources` 用片段 ID 映射到 `label`、`description`；不记录下载路径。每个 `video` 项含 `start, end, clip, in_seconds, note`。成片入出帧必须连续，`in_seconds` 按原栏目的片段或预告计秒，不能当作剧集时间。
- 《迟到的戒指》：30 fps，`rate` 是倍速，`crop` 记裁切倍率、横向中心比例及顶部像素。最后的黑场边界只作为出点，不计第 30 镜。
- 《算不清的账》：成片 25 fps，片源有 24、25、30 fps。`source_fps, in_frame, last_frame` 为**源片**帧率、起帧和末帧（末帧含）。`effect` 是原工程标记，ink1–4 为墨窗；`move` 与 `top_px` 记运镜和取景。时间码可复用，特效不是随 JSON 提供的素材。
- 《抉择》：`match` 从 1 开始索引 `matches`，0 为叙事穿插。源入点直接基于原文件。每组 `keys` 是 960×540 取景格下的 [横向中心, 顶部, 宽度]，`rate: 0` 表示定格。
- `sound` 为可选原声取段，起点及源入出点用秒，增益单位 dB；`captions` 为可选字幕，时间单位秒。没有的轨道不能当成静音，也不能由源画面自动推断。

## 在库里复用

先用 `python scripts/inspect_plan.py examples/ring.json` 看逐镜时间，再用 `python scripts/verify.py docs/media/ring.mp4 --plan examples/ring.json` 验证观看版。播放器可把六部逐镜表导成 UTF-8 CSV。CSV 便于对照和再排，完整取景参数见 JSON；它们都不是剪映、Premiere 或达芬奇的原生项目文件。

《孤臣》例外：渲染计划的 `mix_notes` 对应 1566 重混版。保留的 `audio` 用于定位源对白，不能当干净人声。混音时必须提供经分离和对齐的 `--voice`，独立配乐另备，勿重用首版的增益曲线。
