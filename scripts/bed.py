"""Extend a prepared score with a matched phrase, retaining its original tempo."""

from argparse import ArgumentParser
from pathlib import Path

import numpy as np
from project import RATE, audio, load, sample
from scipy.io import wavfile


def extend(x, n, start, period, fade):
    """All indices are samples. start and start+period must be the same musical beat."""
    if n <= 0 or start < 0 or not 1 <= fade < period or start + period + fade > len(x):
        raise ValueError("Provide a full loop plus a matching handle after its end")
    out = np.empty((n, x.shape[1]), dtype=np.float32)
    end = start + period
    out[: min(n, end)] = x[: min(n, end)]
    weight = (0.5 - 0.5 * np.cos(np.linspace(0, np.pi, fade)))[:, None]
    for pos in range(end, n, period):
        count = min(period, n - pos)
        k = min(fade, count)
        out[pos : pos + count] = x[start : start + count]
        out[pos : pos + k] = (
            x[end : end + k] * (1 - weight[:k]) + x[start : start + k] * weight[:k]
        )
    return out


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("plan", type=Path)
    p.add_argument("source", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument(
        "--start", type=float, required=True, help="First downbeat in seconds"
    )
    p.add_argument(
        "--period", type=float, required=True, help="Seconds between matching downbeats"
    )
    p.add_argument(
        "--fade", type=float, default=0.24, help="Overlap after the seam, in seconds"
    )
    a = p.parse_args()
    if a.out.exists() or a.out.suffix.lower() != ".wav":
        raise ValueError("Choose a new .wav output")
    plan = load(a.plan, check_media=False)
    x = audio(a.source)
    n = sample(plan["frames"], plan["fps"])
    bed = extend(x, n, *[round(t * RATE) for t in (a.start, a.period, a.fade)])
    wavfile.write(a.out, RATE, bed)
    print(
        "Seams (s):",
        [
            (round(a.start + i * a.period, 4))
            for i in range(1, int(n / RATE / a.period) + 1)
            if a.start + i * a.period < n / RATE
        ],
    )
    print("Check seams and the final cadence by ear. The mixer applies the last fade.")


if __name__ == "__main__":
    main()
