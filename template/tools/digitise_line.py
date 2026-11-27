#!/usr/bin/env python3
"""Digitise a curve from a RASTER line plot: for each pixel column inside the axes, the median row of pixels close to the
curve's colour, mapped to data units through two calibrated ticks per axis.

    .venv/bin/python -I tools/digitise_line.py sources/img/fig-002.png --box 486 510 843 620 --color 110 110 110 --tol 40 \
        --x 482 -10 846 10 --y 516 0.025 616 -0.025 [--skip-sat 45] --out data/trace.json

--box x0 y0 x1 y1   pixel box inside the axes (exclude the frame)
--x px1 v1 px2 v2   two x pixel positions and their values (from tick marks); --y likewise (rows)
--color R G B --tol  the curve's colour and tolerance (Euclidean, 0-441)
--skip-sat S         skip columns crossed by strongly coloured overlays (marker lines) with saturation > S
Writes {"x": [...], "y": [...]} and prints the point count. ALWAYS re-plot the result over the figure to check it.
"""
import argparse, json
import numpy as np
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("img"); ap.add_argument("--box", type=int, nargs=4, required=True)
ap.add_argument("--x", type=float, nargs=4, required=True); ap.add_argument("--y", type=float, nargs=4, required=True)
ap.add_argument("--color", type=float, nargs=3, required=True); ap.add_argument("--tol", type=float, default=40)
ap.add_argument("--skip-sat", type=float, default=None); ap.add_argument("--out", required=True)
a = ap.parse_args()
im = np.asarray(Image.open(a.img).convert("RGB")).astype(float)
x0, y0, x1, y1 = a.box
fx = lambda px: a.x[1] + (px - a.x[0]) * (a.x[3] - a.x[1]) / (a.x[2] - a.x[0])
fy = lambda py: a.y[1] + (py - a.y[0]) * (a.y[3] - a.y[1]) / (a.y[2] - a.y[0])
sat = im.max(-1) - im.min(-1)
xs, ys = [], []
for x in range(x0, x1):
    if a.skip_sat is not None and (sat[y0:y1, max(0, x - 2):x + 3] > a.skip_sat).sum() > 0.2 * (y1 - y0): continue
    col = im[y0:y1, x]
    hit = np.nonzero(np.sqrt(((col - np.array(a.color)) ** 2).sum(-1)) < a.tol)[0]
    if hit.size == 0: continue
    xs.append(round(fx(x), 5)); ys.append(round(fy(y0 + float(np.median(hit))), 6))
json.dump({"x": xs, "y": ys, "source": a.img}, open(a.out, "w"))
print(f"{len(xs)} points -> {a.out}")
