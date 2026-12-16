"""Build separate speech, effects and music stems; use a pre-edited, cleared music bed."""

import argparse
from pathlib import Path

import numpy as np
from project import RATE, audio, load, sample
from scipy import ndimage as nd
from scipy import signal
from scipy.io import wavfile


def gain(x):
    return 10 ** (x / 20)


def level(x):
    return 10 * np.log10(1e-12 + np.mean(x * x))


def main():
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("plan", type=Path)
    a.add_argument("folder", type=Path)
    a.add_argument("--root", type=Path)
    a.add_argument("--bgm", type=Path, required=True)
    a.add_argument("--offset", type=float, default=0)
    a.add_argument("--music-db", type=float, default=-20)
    a.add_argument("--duck-db", type=float, default=2.2)
    a.add_argument(
        "--voice",
        type=Path,
        help="Full-cut dialogue only. When set, all original audio is bypassed.",
    )
    a.add_argument("--fx", type=Path, help="Full-cut clean effects, with --voice only.")
    args = a.parse_args()
    if args.fx and not args.voice:
        a.error("--fx requires --voice")
    if args.duck_db < 0:
        a.error("Use a nonnegative duck amount")
    p = load(args.plan, args.root, check_media=args.voice is None)
    if p.get("mix_notes", {}).get("mode") == "separated_dialogue_and_new_score" and not args.voice:
        a.error("This cut requires --voice with clean, aligned dialogue to avoid doubling the score")
    fps = p["fps"]

    def at(i):
        return sample(i, fps)

    n = at(p["frames"])
    if args.offset < 0:
        raise ValueError("negative offset")
    m = audio(args.bgm, round(args.offset * RATE), n)[:n]
    if len(m) < n or level(m) < -65:
        raise ValueError("Prepare a full-length non-silent music bed")
    voice = np.zeros_like(m)
    fx = np.zeros_like(m)
    if args.voice:
        voice = audio(args.voice)
        if args.fx:
            fx = audio(args.fx)
        if len(voice) != n or len(fx) != n:
            raise ValueError("Use sample-aligned full-cut WAV stems")
    else:
        print("Original audio enabled: check for score bleed before publishing.")
    for a in [] if args.voice else p.get("audio", []):
        s, e = at(a["start"]), at(a["end"])
        role = a["role"]
        if role not in ["同期", "环境", "对白"]:
            raise ValueError("Remove any old music bed. Unknown role: " + role)
        z = audio(p["sources"][a["clip"]]["file"], at(a["in_frame"]), e - s)[: e - s]
        if len(z) < e - s:
            raise ValueError(("Short audio", a))
        for key, buf in [("fade_in", z), ("fade_out", z[::-1])]:
            d = min(len(z) // 2, round(a.get(key, 0.05) * RATE))
            if d > 0:
                buf[:d] *= np.sin(np.linspace(0, np.pi * 0.5, d))[:, None] ** 2
        dst = fx if role == "环境" else voice
        dst[s:e] += z * gain(a.get("db", 0))
    if level(voice) < -65:
        raise ValueError("No usable dialogue")
    voice = signal.sosfilt(
        signal.butter(2, 62, btype="highpass", fs=RATE, output="sos"), voice, axis=0
    ).astype("float32")
    voice *= gain(np.clip(-17.5 - level(voice), -12, 12))
    energy = nd.uniform_filter1d(np.mean(voice**2, 1), int(0.1 * RATE))
    talk = nd.uniform_filter1d(
        np.clip((energy - 0.0004) / 0.006, 0, 1), int(0.18 * RATE)
    )
    points = p.get("music_curve", [[0, 0]])
    curve = np.interp(np.arange(n), [at(i) for i, g in points], [g for i, g in points])
    m *= gain(args.music_db - level(m) + curve - args.duck_db * talk)[:, None]
    for buf, d in [(m, 0.035), (m[::-1], 0.6)]:
        k = min(n // 2, round(d * RATE))
        buf[:k] *= np.sin(np.linspace(0, np.pi * 0.5, k))[:, None] ** 2
    x = voice + m + fx
    limit = np.minimum(
        1, 0.82 / (1e-8 + nd.maximum_filter1d(abs(x).max(1), int(0.032 * RATE)))
    )
    x *= nd.uniform_filter1d(limit, int(0.012 * RATE))[:, None]
    args.folder.mkdir(parents=True, exist_ok=False)
    for name, z in [("voice", voice), ("music", m), ("fx", fx), ("mix", x)]:
        wavfile.write(args.folder / (name + ".wav"), RATE, z.astype("float32"))
        print(name, round(level(z), 1), "dB RMS | peak", round(float(abs(z).max()), 3))


if __name__ == "__main__":
    main()
