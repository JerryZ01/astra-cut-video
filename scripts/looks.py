"""Generate the seven Wenjun SDR/BT.709 looks, without applying them to text."""

import numpy as np
from scipy.interpolate import PchipInterpolator

LOOKS = ("hall", "gate", "red", "edict", "river", "foam", "snow")


def lut(name, path):
    s = 49
    b, g, r = np.meshgrid(*[np.linspace(0, 1, s)] * 3, indexing="ij")
    rgb = np.stack([r, g, b], axis=-1)
    rgb = np.clip(((rgb**0.93 - 0.4) * 1.038 + 0.406), 0.012, 0.992)
    r, g, b = rgb.transpose(3, 0, 1, 2)
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    c = rgb.max(-1) - rgb.min(-1)
    hue = np.arctan2((g - b) * 0.866, r - 0.5 * (g + b)) * 180 / np.pi

    def bell(center, width):
        return np.exp(-0.5 * ((hue - center) / width) ** 2)

    def smooth(lo, hi, x):
        u = np.clip((x - lo) / (hi - lo), 0, 1)
        return u * u * (3 - 2 * u)

    chrom = smooth(0.035, 0.125, c)
    skin = bell(24, 13) * chrom * (1 - smooth(0.33, 0.56, c))
    gold = bell(48, 17) * chrom
    red = bell(3, 11) * chrom
    shadows = np.exp(-(((y - 0.17) / 0.19) ** 2)) * smooth(0, 0.125, y)
    lights = np.exp(-(((y - 0.72) / 0.24) ** 2)) * (1 - smooth(0.8, 0.98, y))
    mid = np.exp(-(((y - 0.42) / 0.29) ** 2))
    neutral = 1 - smooth(0.035, 0.27, c)
    base = [0, 16, 36, 65, 100, 145, 185, 220, 244, 255]
    if name in ("river", "foam"):
        tone = (
            [2, 17, 44, 80, 122, 167, 197, 224, 242, 252]
            if name == "river"
            else [2, 14, 32, 63, 110, 163, 202, 232, 247, 253]
        )
        sat = 1.31 - 0.14 * smooth(0.24, 0.64, c)
        cold = [-5.0, 4.4, 6.4]
        warm = [-5.0, 5, 5.2]
    elif name == "snow":
        tone = [2, 13, 32, 65, 107, 156, 196, 228, 246, 253]
        sat = 1.24 - 0.12 * skin - 0.09 * smooth(0.35, 0.68, c)
        cold = [-4.1, 3.5, 4.4]
        warm = [1.0, 1.7, -2.1]
    else:
        tone = [2, 13, 31, 66, 110, 157, 197, 228, 245, 252]
        if name == "gate":
            tone = [2, 14, 34, 71, 116, 160, 197, 227, 244, 252]
        if name == "edict":
            tone = [2, 13, 32, 66, 110, 156, 192, 224, 242, 251]
        sat = (
            1.31 + 0.13 * gold + 0.10 * red - 0.26 * skin - 0.18 * smooth(0.34, 0.75, c)
        )
        if name == "red":
            sat -= 0.14 * smooth(0.38, 0.72, c)
        cold = [-6.4, 3.8, 5.1]
        warm = [3.3, 1.45, -3.4]
    tone = PchipInterpolator(base, tone)(y * 255) / 255
    sat = 1 + (sat - 1) * smooth(0.016, 0.135, y) * (1 - 0.5 * smooth(0.79, 0.98, y))
    tint = (
        np.array(cold)
        * (shadows * (0.52 + 0.48 * neutral) * (1 - 0.54 * skin))[..., None]
        + np.array(warm) * (lights * (1 - 0.54 * skin))[..., None]
    ) / 255
    if name == "river":
        tint[..., 1] += 0.027 * mid
    if name == "foam":
        tint[..., 1] += 0.012 * mid
    if name == "snow":
        tint += np.array([0.013, 0.003, -0.007]) * (mid * skin)[..., None]
    if name not in ["river", "foam", "snow"]:
        tint[..., 1] += 0.016 * mid * gold - 0.011 * mid * red
        tint[..., 2] -= 0.009 * mid * gold
        tint[..., 1] += 0.009 * mid * neutral
        tone += 0.023 * skin * mid + 0.019 * skin * shadows
    # Compress out-of-gamut colours toward the luminance axis with a soft knee.
    delta = (rgb - y[..., None]) * sat[..., None] + tint
    mx = delta.max(-1)
    mn = delta.min(-1)
    extent = np.maximum(mx / (1.0 - tone), -mn / tone)
    knee = 0.81
    fac = np.where(
        extent < knee,
        1,
        (knee + (1 - knee) * np.tanh((extent - knee) / (1 - knee)))
        / np.maximum(extent, 0.0001),
    )
    out = np.clip(tone[..., None] + delta * fac[..., None], 0, 1)
    np.savetxt(
        str(path),
        out.reshape(-1, 3),
        fmt="%.6f",
        header="LUT_3D_SIZE " + str(s),
        comments="",
    )
