"""Estimate dialogue from a stereo mix and a compatible local *instrumental* MDX model.

No weights are bundled. A vocals-output model would invert the intended result.
Keep both renders for a human listening comparison before using the dialogue.
"""

from argparse import ArgumentParser
from pathlib import Path

import numpy as np
from project import RATE, audio
from scipy import signal
from scipy.io import wavfile

SR = 44100
FFT = 6144
HOP = 1024
WINDOW = HOP * 255
STRIDE = HOP * 128


def separate(y, model, multiplier, dual):
    import onnxruntime as ort

    opt = ort.SessionOptions()
    opt.intra_op_num_threads = 4
    session = ort.InferenceSession(
        str(model), sess_options=opt, providers=["CPUExecutionProvider"]
    )
    inp = session.get_inputs()[0]
    if inp.shape[-3:] != [4, 3072, 256]:
        raise ValueError(
            "Need MDX instrumental model [batch,4,3072,256], not " + str(inp.shape)
        )
    w = signal.windows.hann(FFT, sym=False).astype(np.float32)
    x = np.pad(y, ((0, 0), (STRIDE, WINDOW)))
    out = np.zeros_like(x)
    norm = np.zeros(x.shape[1], np.float32)
    fade = np.hanning(WINDOW).astype(np.float32)
    for i in range(0, x.shape[1] - WINDOW + 1, STRIDE):
        sl = slice(i, i + WINDOW)
        z = (
            signal.stft(x[:, sl], nperseg=FFT, noverlap=FFT - HOP, window=w)[2]
            * w.sum()
        )
        a = (
            np.stack([z.real, z.imag], axis=1)
            .reshape(1, 4, -1, 256)[:, :, :3072, :]
            .copy()
        )
        a[:, :, :3] = 0
        b = session.run(None, {inp.name: a})[0]
        if dual:
            b = (b - session.run(None, {inp.name: -a})[0]) * 0.5
        b = b.reshape(2, 2, 3072, 256)
        z[:, :3072] = (b[:, 0] + 1j * b[:, 1]) * multiplier
        z[:, 3072] = 0
        f = signal.istft(z / w.sum(), nperseg=FFT, noverlap=FFT - HOP, window=w)[1]
        out[:, sl] += f * fade
        norm[sl] += fade
        print(f"Processed {min(y.shape[1], i + STRIDE) / SR:.1f}s", flush=True)
    use = slice(STRIDE, STRIDE + y.shape[1])
    return out[:, use] / norm[use]


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    p.add_argument("model", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument(
        "--dual",
        action="store_true",
        help="Average positive and negative polarity passes",
    )
    p.add_argument(
        "--gain",
        type=float,
        default=1.0,
        help="Model-specific instrumental output multiplier",
    )
    a = p.parse_args()
    if a.out.exists():
        raise FileExistsError(a.out)
    original = audio(a.input.resolve(strict=True))
    amount = max(float(abs(original).max()), 0.01)
    x = signal.resample_poly(original / amount, 147, 160, axis=0).T
    inst = separate(x, a.model.resolve(strict=True), a.gain, a.dual)
    bed = signal.resample_poly(inst.T, 160, 147, axis=0)[: len(original)] * amount
    voice = original - bed
    if not np.isfinite(voice).all():
        raise ValueError("Invalid model output")
    a.out.mkdir(parents=True)
    for k, z in [("dialogue", voice), ("removed", bed)]:
        wavfile.write(a.out / (k + ".wav"), RATE, z.astype(np.float32))


if __name__ == "__main__":
    main()
