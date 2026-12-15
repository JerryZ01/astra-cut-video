"""Flag score dropouts and abrupt level changes on the music stem, not on the master."""

import json
from argparse import ArgumentParser
from pathlib import Path

import numpy as np
from project import RATE, audio, load, sample


def db(x):
    return float(10 * np.log10(1.0e-12 + np.mean(np.square(x, dtype=np.float64))))


def inspect(x, rate=RATE):
    if len(x) < 1 or not np.isfinite(x).all():
        raise ValueError("Invalid music samples")
    step = round(rate * 0.25)
    windows = [db(x[j : j + step]) for j in range(0, len(x), step)]
    typical = float(np.median(windows))
    seconds = len(x) / rate
    events = []
    for name, ceiling, span in [("gap", -50, 0.5), ("low", max(-34, typical - 8), 1)]:
        start = None
        for k, level in enumerate(windows + [999]):
            if level < ceiling:
                if start is None:
                    start = k
            elif start is not None:
                a = start * step / rate
                b = min(k * step / rate, seconds)
                # Only the last 400 ms may be a routine final release.
                if b - a >= span and (b < seconds or b - a >= max(0.6, span)):
                    events.append([name, round(a, 3), round(b, 3)])
                start = None
    for k in range(1, len(windows)):
        if abs(windows[k] - windows[k - 1]) >= 10 and k * step / rate < seconds - 0.55:
            events.append(
                [
                    "jump",
                    round(k * step / rate, 3),
                    round(windows[k] - windows[k - 1], 2),
                ]
            )
    last = db(x[-2 * rate :])
    if last < max(typical - 6, -33):
        events.append(["tail", round(seconds, 3), round(last, 2)])
    return {
        "seconds": round(seconds, 5),
        "median_db": round(typical, 2),
        "last_2s_db": round(last, 2),
        "events": events,
    }


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("music", type=Path)
    parser.add_argument("--voice", type=Path)
    parser.add_argument("--strict", action="store_true")
    a = parser.parse_args()
    p = load(a.plan, check_media=False)
    n = sample(p["frames"], p["fps"])
    music = audio(a.music)
    if len(music) != n:
        raise ValueError(f"Expected {n} aligned stereo samples; received {len(music)}")
    result = inspect(music)
    if a.voice:
        v = audio(a.voice)
        if len(v) != n:
            raise ValueError("Unaligned dialogue stem")
        for start, end, _ in p.get("dialogue", []):
            sec = slice(sample(start, p["fps"]), sample(end, p["fps"]))
            delta = db(v[sec]) - db(music[sec])
            if delta < 1.5 or delta > 13:
                result["events"].append(
                    ["voice_minus_music", start / p["fps"], round(delta, 1)]
                )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if a.strict and result["events"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
