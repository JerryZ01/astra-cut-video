"""Contact sheets and tentative adjacent-frame changes for a short CFR clip."""

import argparse
import csv
from pathlib import Path

import cv2 as cv
import numpy as np


def scan(src, out, step, threshold):
    v = cv.VideoCapture(str(src.resolve(strict=True)))
    fps = v.get(cv.CAP_PROP_FPS)
    if not v.isOpened() or fps <= 0 or step <= 0:
        raise ValueError("Check input, fps and interval")
    out.mkdir(parents=True, exist_ok=False)
    i = 0
    prev = None
    sheet = np.zeros((6 * 196, 5 * 306, 3), np.uint8)
    stride = max(1, round(fps * step))
    with (out / "changes.csv").open("w", encoding="utf-8-sig", newline="") as fp:
        w = csv.writer(fp)
        w.writerow(["frame", "seconds", "delta", "candidate"])
        while True:
            ok, a = v.read()
            if not ok:
                break
            h, b = a.shape[:2]
            patch = cv.resize(
                a[int(h * 0.15) : int(h * 0.83), :],
                (96, 54),
                interpolation=cv.INTER_AREA,
            )
            delta = 0 if prev is None else float(cv.absdiff(patch, prev).mean())
            prev = patch
            w.writerow([i, round(i / fps, 4), round(delta, 3), int(delta >= threshold)])
            if not i % stride:
                k = i // stride
                page = k // 30
                row, col = divmod(k % 30, 5)
                if k % 30 == 0:
                    sheet.fill(12)
                cell = sheet[row * 196 : (row + 1) * 196, col * 306 : (col + 1) * 306]
                s = min(302 / b, 170 / h)
                tile = cv.resize(
                    a,
                    (max(1, round(b * s)), max(1, round(h * s))),
                    interpolation=cv.INTER_AREA,
                )
                x, y = (306 - tile.shape[1]) // 2, (170 - tile.shape[0]) // 2
                cell[y : y + len(tile), x : x + tile.shape[1]] = tile
                cv.putText(
                    cell,
                    f"{i / fps:06.2f}s   f{i}",
                    (9, 187),
                    0,
                    0.49,
                    (185, 223, 246),
                    1,
                    cv.LINE_AA,
                )
                if k % 30 == 29:
                    cv.imencode(".jpg", sheet, [1, 94])[1].tofile(
                        out / f"{page:03}.jpg"
                    )
            i += 1
    v.release()
    if not i:
        raise ValueError("No decoded frames")
    if k % 30 != 29:
        cv.imencode(".jpg", sheet[: (row + 1) * 196], [1, 94])[1].tofile(
            out / f"{page:03}.jpg"
        )
    print(f"{i} frames | nominal {fps} fps | {i / fps:.3f}s | {page + 1} sheets")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("src", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--step", type=float, default=0.5)
    p.add_argument("--threshold", type=float, default=16)
    scan(**vars(p.parse_args()))
