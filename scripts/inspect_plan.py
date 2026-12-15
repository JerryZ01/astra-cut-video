"""Validate editing decisions and print a seekable paper edit; no media required."""

from argparse import ArgumentParser
from pathlib import Path

from project import load


def render(p):
    fps = p["fps"]
    yield f"# 《{p['title']}》逐镜表"
    yield ""
    yield f"{p['frames'] / fps:.2f} 秒 · {fps} fps · {len(p['video'])} 镜 · {len(p.get('dialogue', []))} 条对白 · {len(p.get('quotes', []))} 张字卡"
    yield ""
    yield "时间均为秒，区间左闭右开。源入点按本工程版本换算，不同片头时长需重新找帧。叠化的入点含过渡。"
    yield ""
    yield "|镜|成片入–出|集 / 源入点|转场|画面意图|"
    yield "|---:|---:|:---|:---|:---|"
    for i, v in enumerate(p["video"], 1):
        src = p["sources"][v["clip"]]
        ts = src.get("offset_seconds", 0) + v["in_frame"] / fps
        change = (
            f"叠 {v['dissolve']} 帧"
            if v.get("dissolve")
            else ("起" if i == 1 else "切")
        )
        note = v.get("note", "").replace("|", r"\|").replace("\n", " ")
        yield f"|{i}|{v['start'] / fps:.2f}–{v['end'] / fps:.2f}|{src.get('episode', v['clip'])} / {ts:.2f}|{change}|{note}|"


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("plan", type=Path)
    cli.add_argument(
        "--root", type=Path, help="Check against media under this directory"
    )
    cli.add_argument("--out", type=Path)
    args = cli.parse_args()
    p = load(args.plan, args.root, check_media=args.root is not None)
    body = "\n".join(render(p)) + "\n"
    if args.out:
        with args.out.open("x", encoding="utf8") as f:
            f.write(body)
    else:
        print(body, end="")


if __name__ == "__main__":
    main()
