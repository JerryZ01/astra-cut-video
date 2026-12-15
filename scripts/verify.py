"""Decode-test, check delivery frame count, loudness, and optional stream preservation."""

import argparse
import json
import re
import subprocess as sp
from pathlib import Path

from project import FF


def digest(path, kind):
    return (
        sp.check_output(
            [
                FF,
                "-v",
                "error",
                "-i",
                str(path),
                "-map",
                f"0:{kind}:0",
                "-c",
                "copy",
                "-f",
                "hash",
                "-",
            ]
        )
        .decode()
        .strip()
    )


p = argparse.ArgumentParser(description=__doc__)
p.add_argument("movie", type=Path)
p.add_argument("--plan", type=Path)
p.add_argument("--same-audio", type=Path)
p.add_argument("--same-video", type=Path)
args = p.parse_args()
cmd = [
    FF,
    "-xerror",
    "-nostats",
    "-hide_banner",
    "-i",
    str(args.movie),
    "-map",
    "0:v:0",
    "-map",
    "0:a:0",
    "-af",
    "ebur128=peak=true:framelog=verbose",
    "-fps_mode",
    "passthrough",
    "-f",
    "null",
    "-",
]
r = sp.run(cmd, stderr=sp.PIPE, check=False)
log = r.stderr.decode("utf8", "replace").replace("\r", "")
if r.returncode:
    raise RuntimeError(log[-2000:])
matches = re.findall(r"frame=\s*(\d+)", log)
if not matches:
    raise RuntimeError(log[-2000:])
count = int(matches[-1])
print(
    log.split("Stream mapping:")[0].strip(),
    log[log.rfind("Summary:") :].strip(),
    sep="\n",
)
if args.plan:
    plan = json.loads(args.plan.read_text(encoding="utf-8-sig"))
    if count != plan["frames"]:
        raise ValueError("Frame count mismatch")
    expected = plan["frames"] / plan["fps"]
    for track in ["v", "a"]:
        # Count decoded PCM samples for audio; derive picture duration from output frames/fps.
        if track == "v":
            fps = float(re.search(r"([0-9.]+) fps,", log).group(1))
            duration = count / fps
            if abs(fps - plan["fps"]) > 0.001:
                raise ValueError("FPS mismatch")
        else:
            with sp.Popen(
                [
                    FF,
                    "-v",
                    "error",
                    "-xerror",
                    "-i",
                    str(args.movie),
                    "-map",
                    "0:a:0",
                    "-ar",
                    "48000",
                    "-ac",
                    "1",
                    "-f",
                    "s16le",
                    "-",
                ],
                stdout=sp.PIPE,
            ) as proc:
                total = sum(len(x) for x in iter(lambda: proc.stdout.read(262144), b""))
                if proc.wait() != 0:
                    raise RuntimeError("Audio decode error")
                duration = total / 96000
        print(track, round(duration, 5))
        if abs(duration - expected) > 1024 / 48000 + 0.0001:
            raise ValueError("Duration mismatch")
for kind, path in [("a", args.same_audio), ("v", args.same_video)]:
    if path:
        result = digest(args.movie, kind)
        if result != digest(path, kind):
            raise ValueError(f"{kind} stream changed")
        print(kind, "identical:", result)
