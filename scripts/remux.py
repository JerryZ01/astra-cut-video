"""Replace a soundtrack without recompressing the picture. Run verify.py --same-video afterwards."""

import argparse
import subprocess as sp
from pathlib import Path

from project import FF, audio, load, sample


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan", type=Path)
    p.add_argument("movie", type=Path)
    p.add_argument("mix", type=Path)
    p.add_argument("out", type=Path)
    args = p.parse_args()
    plan = load(args.plan, check_media=False)
    if args.out.exists() or args.out.suffix.lower() != ".mp4":
        raise ValueError("Choose a new MP4 output")
    if len(audio(args.mix)) != sample(plan["frames"], plan["fps"]):
        raise ValueError("Use the exact full-duration WAV")
    sp.run(
        [
            FF,
            "-v",
            "error",
            "-nostdin",
            "-n",
            "-i",
            str(args.movie),
            "-i",
            str(args.mix),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-ar",
            "48000",
            "-b:a",
            "256k",
            "-movflags",
            "+faststart",
            str(args.out),
        ],
        check=True,
    )


if __name__ == "__main__":
    main()
