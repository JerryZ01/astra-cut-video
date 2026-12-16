"""Validate either a rendering plan or an astra-paper edit; print a shot list."""

from argparse import ArgumentParser
import json
import math
from pathlib import Path

from project import load


def read_plan(path, root=None):
    p = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    if p.get("format") != "astra-paper/1":
        return load(path, root, check_media=root is not None)
    if root:
        raise ValueError("Paper edit: --root only applies to a render plan")
    for key in ("fps", "frames"):
        if type(p[key]) is not int or p[key] <= 0:
            raise ValueError(key)
    # Paper cuts give absolute source times; retiming and freeze frames are legal.
    last = 0
    for v in p["video"]:
        if not (type(v["start"]) is int and type(v["end"]) is int
                and last == v["start"] < v["end"] <= p["frames"]):
            raise ValueError("Gap or overlap in paper edit")
        if (not v["note"].strip() or v["clip"] not in p["sources"]
                or not 0 <= v["in_seconds"] < math.inf
                or not 0 <= v.get("rate", 1) < math.inf):
            raise ValueError("Check shot source, note and speed")
        if "last_frame" in v and not (
            0 <= v["in_frame"] <= v["last_frame"] and v["source_fps"] > 0
            and abs(v["in_seconds"] - v["in_frame"] / v["source_fps"]) < 1e-5
        ):
            raise ValueError("Check source frames")
        last = v["end"]
    if last != p["frames"]:
        raise ValueError("Timeline does not cover film")
    for s in p.get("sound", []):
        if (s["clip"] not in p["sources"] or not 0 <= s["in_seconds"] < s["out_seconds"]
                or not 0 <= s["start_seconds"] < p["frames"] / p["fps"]):
            raise ValueError("Check sound cue")
    return p


def shot_info(p, i):
    v = p["video"][i]
    src = p["sources"][v["clip"]]
    if p.get("format") == "astra-paper/1":
        label = src["label"]
        ts = v["in_seconds"]
        change = v.get("effect") or ("起" if i == 0 else "切")
        if v.get("rate") == 0:
            change = "定格"
        elif v.get("rate", 1) != 1:
            change = f"{v['rate']:g}×"
    else:
        label = src.get("episode", v["clip"])
        ts = src.get("offset_seconds", 0) + v["in_frame"] / p["fps"]
        change = f"叠 {v['dissolve']} 帧" if v.get("dissolve") else ("起" if i == 0 else "切")
    return label, ts, change


def render(p):
    fps = p["fps"]
    paper = p.get("format") == "astra-paper/1"
    yield f"# 《{p['title']}》逐镜表"
    yield ""
    stats = f"{p['frames'] / fps:.2f} 秒 · {fps} fps · {len(p['video'])} 镜"
    if paper:
        yield stats + " · 纸面剪辑"
        yield ""
        yield "成片入、出点为秒，含入点不含出点；JSON 另记源帧、变速或构图。源入点相对以下片段，不是整集时间。"
        yield ""
        for src in p["sources"].values():
            yield f"- **{src['label']}**：{src['description']}"
    else:
        yield stats + f" · {len(p.get('dialogue', []))} 条对白 · {len(p.get('quotes', []))} 张字卡"
        yield ""
        yield "时间均为秒，区间左闭右开。源入点按本工程版本换算，不同片头时长需重新找帧。叠化的入点含过渡。"
    yield ""
    yield "|镜|成片入–出|片段 / 源入点|处理|画面意图|" if paper else "|镜|成片入–出|集 / 源入点|转场|画面意图|"
    yield "|---:|---:|:---|:---|:---|"
    for i, v in enumerate(p["video"]):
        label, ts, change = shot_info(p, i)
        note = v.get("note", "").replace("|", r"\|").replace("\n", " ")
        yield f"|{i+1}|{v['start'] / fps:.2f}–{v['end'] / fps:.2f}|{label} / {ts:.2f}|{change}|{note}|"


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("plan", type=Path)
    cli.add_argument("--root", type=Path, help="Check against media for render plans")
    cli.add_argument("--out", type=Path)
    args = cli.parse_args()
    p = read_plan(args.plan, args.root)
    body = "\n".join(render(p)) + "\n"
    if args.out:
        with args.out.open("x", encoding="utf8") as f:
            f.write(body)
    else:
        print(body, end="")


if __name__ == "__main__":
    main()
