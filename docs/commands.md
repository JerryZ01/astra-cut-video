# 命令清单

在仓库根目录运行。Python 3.10+；`imageio-ffmpeg` 提供 FFmpeg 可执行文件。依赖放在自己的虚拟环境，演示输出放在忽略的 `work/` 下。用 `python scripts/脚本名.py --help` 看选项。

## 1. 无片源也能做的三件事

```bash
python -m pip install -r requirements.txt
python scripts/inspect_plan.py examples/wenjun.json
python scripts/verify.py docs/media/wenjun.mp4 --plan examples/wenjun.json
python scripts/demo.py work/first
```

最后一条从测试卡和音调生成 150 帧视频。默认不烧字，但会生成 SRT。若有中文字体，可以用 `python scripts/demo.py work/font-test --font /path/to/CJK.ttf`。目录必须是新的。另可直接双击 `docs/index.html`，无需服务器。

## 2. 准备自己的片段

以下均为**自备素材示例**。把授权片段放入 `work/myfilm/clips/`，在 `work/myfilm/plan.json` 内记录对应路径。以演示的 `plan.json` 为起点，逐条改写内容、时间、声音与构图；不要直接指向整集。独立配乐为 `work/myfilm/score.wav`。

```bash
python scripts/contact.py work/myfilm/clips/a.mp4 work/myfilm/sheet --step 0.5
python scripts/inspect_plan.py work/myfilm/plan.json --root work/myfilm --out work/myfilm/cuts.md
```

`changes.csv` 的候选切点来自相邻画面的亮色变化。雪、闪光和快速运动会误报；叠化会漏报。源文件时间戳不稳时，请先按真实时间转恒帧率再处理。

## 3. 分开对白、配乐和动作

若已有足长、干净的独立配乐，跳过 `bed.py`。否则需要自己先确认同一乐句的拍点，下面的 32 秒只是示例。

```bash
python scripts/bed.py work/myfilm/plan.json work/myfilm/short.wav work/myfilm/score.wav --start 0 --period 32 --fade 0.45
python scripts/mix.py work/myfilm/plan.json work/myfilm/pass1 --bgm work/myfilm/score.wav
python scripts/audit.py work/myfilm/plan.json work/myfilm/pass1/music.wav --voice work/myfilm/pass1/voice.wav
```

单听 `voice.wav`，如果能听见剧内配乐，不能直接用这一版。可自行准备干净的 48 kHz 立体声 WAV，或选择下面的本地分离流程。额外依赖只在运行 `separate.py` 时需要。模型须为你有权使用的 **44.1 kHz MDX 伴奏输出**模型，输入 `[batch,4,3072,256]`、FFT 6144、hop 1024；形状相同并不保证模型语义相同。

```bash
python -m pip install onnxruntime
python scripts/separate.py work/myfilm/pass1/voice.wav work/model.onnx work/myfilm/split --dual
python scripts/mix.py work/myfilm/plan.json work/myfilm/pass2 --bgm work/myfilm/score.wav --voice work/myfilm/split/dialogue.wav
python scripts/audit.py work/myfilm/plan.json work/myfilm/pass2/music.wav --voice work/myfilm/pass2/voice.wav --strict
```

`--voice` 跳过全部源音，`--fx` 可另加完整等长的干净效果轨。分轨为 32 位浮点，峰值可能超过 1，不能直接强转整数。时间线里有意留白时，用不带 `--strict` 的报告逐条人工决定。参见 [配乐手册](audio.md)。

## 4. 渲染与锁画返修

以下以确认过的 `pass2/mix.wav` 为例。`--font` 接收一个本地 CJK 字体文件；也可用 `--fonts` 提供原模板字体目录，需 simkai.ttf、STXINGKA.TTF、georgiaz.ttf、georgiab.ttf、calibriz.ttf。不附带字体。无烧字渲染请用 `--no-text`。署名可选，默认无水印。

```bash
python scripts/render.py work/myfilm/plan.json work/myfilm/preview.mp4 --audio work/myfilm/pass2/mix.wav --font work/myfilm/font.ttf --preview
python scripts/render.py work/myfilm/plan.json work/myfilm/master.mp4 --audio work/myfilm/pass2/mix.wav --font work/myfilm/font.ttf
python scripts/render.py work/myfilm/plan.json work/myfilm/release.mp4 --audio work/myfilm/master.mp4 --copy-audio --font work/myfilm/font.ttf --watermark work/myfilm/signature.png
python scripts/verify.py work/myfilm/release.mp4 --plan work/myfilm/plan.json --same-audio work/myfilm/master.mp4
```

如果只改声音，使用新 WAV 更换音轨，不重新编码画面：

```bash
python scripts/remux.py work/myfilm/plan.json work/myfilm/release.mp4 work/myfilm/final.wav work/myfilm/remix.mp4
python scripts/verify.py work/myfilm/remix.mp4 --plan work/myfilm/plan.json --same-video work/myfilm/release.mp4
```

`verify.py` 做全长解码，报告帧数、音频采样时长、综合响度、真峰和指定压缩流的 SHA-256。视频帧数必须与 JSON 一致，允许 AAC 编码一帧量级的音长误差。哈希验证特定码流不变，不代表整份文件二进制相同，也不代表已做人工审听。
