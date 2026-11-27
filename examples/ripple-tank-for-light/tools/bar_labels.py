"""Tick-label rows beside a colourbar: python bar_labels.py fig.png y0 y1 L R side(l|r) [width]"""
import sys
import numpy as np
from PIL import Image
im = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(int)
y0, y1, L, R = map(int, sys.argv[2:6]); side = sys.argv[6]; wd = int(sys.argv[7]) if len(sys.argv) > 7 else 40
dark = im.max(-1) < 120
strip = dark[y0 - 12:y1 + 12, L - wd:L - 2] if side == "l" else dark[y0 - 12:y1 + 12, R + 3:R + 3 + wd]
rows = [y0 - 12 + i for i, r in enumerate(strip) if r.sum() > 0]
runs = []
for y in rows:
    if runs and y - runs[-1][-1] <= 1: runs[-1].append(y)
    else: runs.append([y])
print([(round((r[0] + r[-1]) / 2, 1), len(r)) for r in runs])
# colour samples down the bar's centre column
xc = (L + R) // 2
print("bar top colour", im[y0 + 3, xc], "bottom", im[y1 - 4, xc])
