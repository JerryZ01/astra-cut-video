"""Run a six-second end-to-end check using two generated test cards and tones only."""

import argparse
import json
import subprocess as sp
import sys
from pathlib import Path

import cv2 as cv
import numpy as np
from project import FF, RATE
from scipy.io import wavfile


def source(dest, label, color, pitch):
    y, x = np.mgrid[0:348, 0:640]
    light = np.clip(1 - ((x - 480) / 640) ** 2 - ((y - 120) / 480) ** 2, 0.16, 0.95)
    img = (light[:, :, None] * np.array(color)).astype(np.uint8)
    cv.line(img, (34, 40), (86, 40), (215, 215, 220), 3)
    cv.putText(
        img,
        "ASTRA  /  CUT      01:02",
        (34, 66),
        cv.FONT_HERSHEY_SIMPLEX,
        0.42,
        (220, 220, 220),
        1,
        cv.LINE_AA,
    )
    cv.putText(
        img,
        label,
        (34, 168),
        cv.FONT_HERSHEY_DUPLEX,
        1.36,
        (240, 248, 249),
        2,
        cv.LINE_AA,
    )
    cv.putText(
        img,
        "25 FPS     |     48 kHz",
        (34, 268),
        cv.FONT_HERSHEY_SIMPLEX,
        0.54,
        (231, 221, 201),
        1,
        cv.LINE_AA,
    )
    cv.circle(img, (505, 141), 83, (235, 229, 204), 2, cv.LINE_AA)
    t = np.arange(RATE * 4) / RATE
    tone = 0.13 * np.sin(2 * np.pi * pitch * t) * np.sin(np.pi * 2 * t) ** 4
    wavfile.write(dest.with_suffix(".wav"), RATE, tone.astype("float32"))
    cmd = [
        FF,
        "-v",
        "error",
        "-n",
        "-f",
        "rawvideo",
        "-s",
        "640x348",
        "-pix_fmt",
        "bgr24",
        "-r",
        "25",
        "-i",
        "-",
        "-i",
        str(dest.with_suffix(".wav")),
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        str(dest),
    ]
    with sp.Popen(cmd, stdin=sp.PIPE) as proc:
        for i in range(100):
            frame = img.copy()
            cv.line(frame, (35, 291), (35 + round(i * 5.7), 291), (208, 224, 233), 2)
            proc.stdin.write(frame.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Failed to create test source")


def example():
    def shot(s, e, k, local, why, d=0):
        return {
            "start": s,
            "end": e,
            "clip": k,
            "in_frame": local,
            "center": 320,
            "height": 340,
            "top": 0,
            "dissolve": d,
            "look": "gate",
            "note": why,
        }

    return {
        "title": "回声",
        "fps": 25,
        "frames": 150,
        "pack": {
            "series": "试镜",
            "series_en": "ASTRA CUT",
            "seal": "测试",
            "title_en": "ECHO",
        },
        "sources": {"a": {"file": "a.mp4"}, "b": {"file": "b.mp4"}},
        "video": [
            shot(0, 50, "a", 0, "发问"),
            shot(50, 106, "b", 5, "先见听者，12 帧后换声"),
            shot(98, 150, "a", 40, "八帧叠回第一张测试卡", 8),
        ],
        "audio": [
            {"start": 0, "end": 62, "clip": "a", "in_frame": 0, "role": "对白"},
            {"start": 62, "end": 150, "clip": "b", "in_frame": 0, "role": "对白"},
        ],
        "dialogue": [[2, 58, "第一段测试音"], [65, 142, "第二段测试音"]],
        "quotes": [
            [54, 122, "先见听者", "再听他开口", "A reaction", "before the reply."]
        ],
        "music_curve": [[0, 0], [60, -1], [100, 1], [140, 0]],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument(
        "--font", type=Path, help="Optional CJK font file to enable typography"
    )
    a = parser.parse_args()
    a.out.mkdir(exist_ok=False, parents=True)
    source(a.out / "a.mp4", "QUESTION", (86, 68, 188), 440)
    source(a.out / "b.mp4", "REACTION", (151, 116, 53), 554.37)
    t = np.arange(RATE * 6) / RATE
    music = (
        0.055
        * (np.sin(2 * np.pi * 110 * t) + 0.54 * np.sin(2 * np.pi * 165 * t))
        * (1 + 0.2 * np.cos(2 * np.pi * t))
    )
    wavfile.write(a.out / "score.wav", RATE, music.astype("float32"))
    plan = a.out / "plan.json"
    plan.write_text(
        json.dumps(example(), ensure_ascii=False, indent=2) + "\n", encoding="utf8"
    )

    def call(tool, *args):
        sp.run(
            [
                sys.executable,
                "-B",
                "-X",
                "utf8",
                str(Path(__file__).with_name(tool + ".py")),
                *map(str, args),
            ],
            check=True,
        )

    stems = a.out / "stems"
    call("mix", plan, stems, "--bgm", a.out / "score.wav")
    call("audit", plan, stems / "music.wav", "--strict")
    movie = a.out / "demo.mp4"
    opt = ["--font", a.font] if a.font else ["--no-text"]
    call("render", plan, movie, "--audio", stems / "mix.wav", "--preview", *opt)
    call("verify", movie, "--plan", plan)
    print(movie.resolve())


if __name__ == "__main__":
    main()
