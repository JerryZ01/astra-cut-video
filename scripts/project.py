"""Shared timeline checks. Relative paths belong to the media project, not the skill."""

import json
import subprocess as sp
from itertools import pairwise
from pathlib import Path

import cv2 as cv
import numpy as np
from imageio_ffmpeg import get_ffmpeg_exe
from looks import LOOKS

FF = get_ffmpeg_exe()
RATE = 48000


def load(plan, root=None, check_media=True):
    p = json.loads(Path(plan).read_text(encoding="utf-8-sig"))
    if p.get("format") == "astra-paper/1":
        raise ValueError("Paper edit only: use inspect_plan.py, not the 11:8 renderer")
    root = (Path(root) if root else Path(plan).parent).resolve()
    fps, n = p["fps"], p["frames"]
    if (
        not isinstance(fps, int)
        or not 1 <= fps <= 120
        or not isinstance(n, int)
        or n < 2
    ):
        raise ValueError("Use integer CFR and a positive frame count")
    for s in p["sources"].values():
        path = (root / s["file"]).resolve(strict=check_media)
        if Path(s["file"]).is_absolute() or not path.is_relative_to(root):
            raise ValueError("Keep media beneath the project root")
        s["file"] = str(path)
    v = p["video"]
    if not v or v[0]["start"] != 0 or v[-1]["end"] != n:
        raise ValueError("Video must cover [0,frames)")
    lengths = {}
    for i, a in enumerate(v + p.get("audio", [])):
        s, b, k, u = (a[f] for f in ("start", "end", "clip", "in_frame"))
        if not all(type(j) == int for j in (s, b, u)) or not 0 <= s < b <= n or u < 0:
            raise ValueError(a)
        src = p["sources"][k]["file"]
        if i >= len(v):
            if a["role"] not in ("同期", "对白", "环境"):
                raise ValueError("Unexpected audio role")
            if min(a.get("fade_in", 0), a.get("fade_out", 0)) < 0:
                raise ValueError("Negative fade")
            continue
        if check_media and k not in lengths:
            cap = cv.VideoCapture(src)
            if not cap.isOpened() or abs(cap.get(5) - fps) > 0.001:
                raise ValueError("Conform source to timeline CFR: " + src)
            if abs(cap.get(3) / cap.get(4) - 640 / 348) > 0.004:
                raise ValueError(
                    "Prepare a 640:348 aspect ratio mezzanine first: " + src
                )
            lengths[k] = round(cap.get(7))
            cap.release()
        if check_media and u + b - s > lengths[k]:
            raise ValueError(("Source too short", a))
        d = a.get("dissolve", 0)
        if (
            type(d) != int
            or not 0 <= d < b - s
            or (i == 0 and d)
            or (i and (s + d != v[i - 1]["end"] or s <= v[i - 1]["start"]))
            or (i > 1 and s < v[i - 2]["end"])
        ):
            raise ValueError(("Check overlap", a))
        if not (
            0 < a["height"] <= 348
            and 0 <= a["top"] <= 348 - a["height"]
            and 0 <= a["center"] <= 640
            and a.get("look", "none") in (*LOOKS, "none")
        ):
            raise ValueError(("Invalid crop/look", a))
    for key, size in [("dialogue", 3), ("quotes", 6)]:
        last = 0
        for row in p.get(key, []):
            if (
                len(row) != size
                or not last <= row[0] < row[1] <= n
                or any(type(x) != int for x in row[:2])
            ):
                raise ValueError((key, row))
            last = row[1]
    points = p.get("music_curve", [[0, 0]])
    if (
        not points
        or any(
            type(t) != int or not 0 <= t < n or not np.isfinite(g) for t, g in points
        )
        or any(u[0] >= v[0] for u, v in pairwise(points))
    ):
        raise ValueError("Expected ordered music curve frame / dB pairs")
    return p


def sample(frame, fps):
    return round(frame * RATE / fps)


def audio(path, start=0, count=None):
    cmd = [
        FF,
        "-nostdin",
        "-v",
        "error",
        "-ss",
        f"{start / RATE:.9f}",
        "-i",
        str(path),
        "-map",
        "0:a:0",
    ]
    if count is not None:
        cmd += ["-t", f"{(count + 2400) / RATE:.9f}"]
    raw = sp.check_output(cmd + ["-ac", "2", "-ar", str(RATE), "-f", "f32le", "-"])
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def srt(p):
    def ts(i):
        ms = round(i * 1000 / p["fps"])
        return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"

    return "\n".join(
        f"{i + 1}\n{ts(a)} --> {ts(b)}\n{w}\n"
        for i, (a, b, w) in enumerate(p.get("dialogue", []))
    )
