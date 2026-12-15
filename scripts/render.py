"""Wenjun 11:8 template. Render from clean local sources and one finished soundtrack."""

import argparse
import functools
import os
import subprocess as sp
import tempfile
from pathlib import Path

import cv2 as cv
import numpy as np
from looks import lut
from PIL import Image, ImageDraw, ImageFont
from project import FF, audio, load, sample, srt

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("plan", type=Path)
parser.add_argument("output", type=Path)
parser.add_argument("--root", type=Path)
parser.add_argument("--audio", type=Path, required=True)
parser.add_argument(
    "--fonts", type=Path, default=Path(os.getenv("WINDIR", ".")) / "Fonts"
)
parser.add_argument("--copy-audio", action="store_true")
parser.add_argument(
    "--font",
    type=Path,
    help="Use one CJK font file instead of a collection of typefaces",
)
parser.add_argument(
    "--no-text",
    action="store_true",
    help="Uncaptioned picture, still export sidecar SRT",
)
parser.add_argument(
    "--watermark", type=Path, help="Your own transparent PNG, fitted within 256 x 128"
)
parser.add_argument("--preview", action="store_true")
args = parser.parse_args()
cv.setNumThreads(4)
P = load(args.plan, args.root)
n, fps = P["frames"], P["fps"]
D, Q, V, src = P.get("dialogue", []), P.get("quotes", []), P["video"], P["sources"]
pack = P["pack"]
if len(pack["seal"]) != 2:
    raise ValueError("Use a two-character seal")
S = 1 if args.preview else 2
W, H, AH = 990 * S, 720 * S, 578 * S
out = args.output.resolve()
track = args.audio.resolve(strict=True)
if out.suffix.lower() != ".mp4" or out.exists() or out.with_suffix(".srt").exists():
    raise ValueError("Choose an unused .mp4 and .srt name")
if abs(len(audio(track)) - sample(n, fps)) > 1024:
    raise ValueError("Audio length does not match cut")
out.parent.mkdir(exist_ok=True, parents=True)
# All lettering is typeset here, at double the 990 x 720 design grid.
K = "simkai.ttf"
X = "STXINGKA.TTF"
E = "georgiaz.ttf"
B = "calibriz.ttf"
warm = "#fff9ec"
gold = "#ffe04f"
red = "#ed8585"
black = "#130d0a"


@functools.lru_cache(None)
def font(name, size):
    return ImageFont.truetype(str(args.font or args.fonts / name), int(size * 2))


def txt(d, xy, words, face, size, color=warm, edge=0, weight=0, align="l", step=0):
    f = font(face, size)
    w = f.getlength(words) + step * 2 * (len(words) - 1)
    x = round(xy[0] * 2 - (w / 2 if align == "c" else w if align == "r" else 0))
    y = int(xy[1] * 2)
    if x < 0 or x + w > 1980 or (xy[1] in (404, 459, 528, 586) and x + w > 1570):
        raise ValueError("Shorten text to fit safe area: " + words)
    for st, col in [(weight + edge, black), (weight, color)]:
        if st == 0 and col == black:
            continue
        dx = x
        for ch in words if step else [words]:
            d.text(
                (dx, y),
                ch,
                font=f,
                fill=col,
                stroke_width=round(st * 2),
                stroke_fill=col,
                anchor="lm",
            )
            dx += f.getlength(ch) + 2 * step


def layer(im, region):
    z = im.crop(tuple(round(t * 2) for t in region))
    z = (
        z.resize((z.width // 2, z.height // 2), Image.Resampling.LANCZOS)
        if S == 1
        else z
    )
    rgba = np.asarray(z)
    alpha = rgba[:, :, 3:4].astype("float32") / 255
    return (
        region[0] * S,
        region[1] * S,
        rgba[:, :, 2::-1].astype("float32") * alpha,
        alpha,
    )


def blank():
    im = Image.new("RGBA", (1980, 1440))
    return im, ImageDraw.Draw(im)


def logo():
    im, d = blank()
    txt(d, (25, 29), pack["series"], K, 46, weight=1.8, step=2)
    txt(d, (29, 57), pack["series_en"], E, 15, "#e9daba", step=0.6)
    txt(d, (929, 30), P["title"], X, 46, weight=0.55, step=4, align="r")
    txt(d, (954, 56), pack["title_en"], B, 13, "#e9daba", align="r", step=1.9)
    d.rounded_rectangle((1878, 25, 1930, 88), radius=4, fill="#b84132")
    txt(d, (952, 20), pack["seal"][0], K, 13, weight=0.4, align="c")
    txt(d, (952, 35), pack["seal"][1], K, 13, weight=0.4, align="c")
    return layer(im, (0, 0, 990, 71))


logoimg = None if args.no_text else logo()
watermark = None
if args.watermark:
    wm = Image.open(args.watermark).convert("RGBA")
    wm.thumbnail((256, 128), Image.Resampling.LANCZOS)
    pos = (1856 - wm.width, 1232 - wm.height)
    canvas, _ = blank()
    canvas.alpha_composite(wm, pos)
    watermark = layer(canvas, (800, 552, 928, 616))
if args.no_text:
    Q = []
    D = []


@functools.lru_cache(None)
def dialog(words):
    im, d = blank()
    txt(d, (495, 682), words, K, 45, warm, weight=1.6, align="c", step=1)
    return layer(im, (0, 649, 990, 720))


@functools.lru_cache(None)
def quote(i):
    _, _, q, r, en, eng = Q[i]
    im, d = blank()
    txt(d, (32, 393), "“", "georgiab.ttf", 82, warm, 3)
    txt(d, (92, 404), en, B, 23.5, gold, 1.5, 0.25)
    txt(d, (88, 459), q, K, 53.5, warm, 3, 1.6, step=2)
    txt(d, (87, 528), r, K, 53.5, red, 3, 1.55, step=1)
    txt(d, (92, 586), eng, B, 24, gold, 1.65, 0.2)
    return layer(im, (12, 334, 914, 614))


def put(frame, asset, opacity, dy=0):
    x, y, rgb, alpha = asset
    y += dy
    v = frame[y : y + len(rgb), x : x + rgb.shape[1]]
    v[:] = np.clip(v * (1 - opacity * alpha) + rgb * opacity + 0.5, 0, 255).astype(
        "uint8"
    )


def ease(u):
    u = min(1, max(0, u))
    return u * u * (3 - 2 * u)


def reader(a, tmp):
    h = a["height"]
    w = round(h * 990 / 578)
    left = max(0, min(640 - w, a["center"] - w / 2))
    even = lambda j: round(j * 3 / 2) * 2
    vf = (
        f"scale=1920:1044:flags=bicubic,crop={even(w)}:{even(h)}:{even(left)}:{even(a['top'])},"
        f"scale={W}:{AH}:flags=bicubic:in_color_matrix=bt709,setsar=1,format=bgr24"
    )
    look = a.get("look", "none")
    if look != "none":
        vf += f",lut3d=file={look}.cube:interp=tetrahedral"
    count = a["end"] - a["start"]
    cmd = [
        FF,
        "-nostdin",
        "-v",
        "error",
        "-threads",
        "5",
        "-ss",
        str(a["in_frame"] / fps),
        "-i",
        src[a["clip"]]["file"],
        "-an",
        "-frames:v",
        str(count),
        "-filter_threads",
        "3",
        "-vf",
        vf,
        "-pix_fmt",
        "bgr24",
        "-f",
        "rawvideo",
        "-",
    ]
    proc = sp.Popen(cmd, cwd=tmp, stdout=sp.PIPE)
    try:
        for _ in range(count):
            buf = proc.stdout.read(W * AH * 3)
            if len(buf) != W * AH * 3:
                raise RuntimeError(("Decode failed", a))
            yield np.frombuffer(buf, np.uint8).reshape(AH, W, 3)
    finally:
        proc.stdout.close()
        if proc.wait() != 0:
            raise RuntimeError(("Source reader failed", a))


def render(tmp):
    for name in {v.get("look", "none") for v in V} - {"none"}:
        lut(name, Path(tmp) / (name + ".cube"))
    for i in range(len(Q)):
        quote(i)
    for _, _, text in D:
        dialog(text)
    ac = ["-c:a", "copy"] if args.copy_audio else ["-c:a", "aac", "-b:a", "288k"]
    cmd = [
        FF,
        "-v",
        "error",
        "-n",
        "-f",
        "rawvideo",
        "-s",
        f"{W}x{H}",
        "-pix_fmt",
        "bgr24",
        "-r",
        str(fps),
        "-i",
        "-",
        "-i",
        str(track),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-vf",
        "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast" if S == 1 else "fast",
        "-crf",
        "19" if S == 1 else "15.5",
        "-threads",
        "7",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        *ac,
        "-movflags",
        "+faststart",
        "-metadata",
        "title=" + P["title"],
    ]

    temp = Path(tmp) / "render.mp4"
    enc = sp.Popen(cmd + [str(temp)], stdin=sp.PIPE)
    streams = {}
    y, x = np.mgrid[:AH, :W].astype("float32")
    shade = (
        0.34 * np.clip((y / AH - 0.32) / 0.65, 0, 1) * np.clip(1.16 - x / W, 0, 1)
    )[:, :, None]
    tail = min(round(0.56 * fps), n // 3)
    try:
        for i in range(n):
            frame = np.zeros((H, W, 3), np.uint8)
            roi = frame[71 * S : 649 * S]
            for ix, a in enumerate(V):
                if i == a["start"]:
                    streams[ix] = reader(a, tmp)
                if a["start"] <= i < a["end"]:
                    z = next(streams[ix])
                    d = a.get("dissolve", 0)
                    u = (i - a["start"] + 0.5) / d if d else 1
                    if u >= 1:
                        roi[:] = z
                    else:
                        cv.addWeighted(roi, 1 - u, z, u, 0, dst=roi)
                if i + 1 == a["end"]:
                    streams.pop(ix).close()
            if logoimg:
                put(frame, logoimg, 1)
            for j, (t, b, *_) in enumerate(Q):
                if t <= i < b:
                    u = ease((i - t) / (0.48 * fps)) * ease((b - i) / (1.2 * fps))
                    roi[:] = np.clip(roi * (1 - shade * u), 0, 255).astype("uint8")
                    put(frame, quote(j), u)
            for t, b, words in D:
                if t <= i < b:
                    put(frame, dialog(words), min(1, (i - t + 1) / 2, (b - i) / 3))
            if watermark:
                put(frame, watermark, 1)
            if i >= n - tail:
                frame = cv.convertScaleAbs(
                    frame, alpha=ease((n - 1 - i) / max(1, tail - 1))
                )
            enc.stdin.write(frame.tobytes())
            if not i % 250:
                print(i, n, flush=True)
    finally:
        enc.stdin.close()
        code = enc.wait()
        for stream in streams.values():
            stream.close()
    if code:
        raise RuntimeError("Encoder failed")
    temp.rename(out)
    out.with_suffix(".srt").write_text(srt(P), encoding="utf-8-sig")


with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
    render(tmp)
