"""Find colourbars (narrow framed rectangles) and their tick marks: python find_bars.py fig.png"""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
im = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(int)
dark = (im.max(-1) < 90)
lab, n = ndi.label(dark)
for i, sl in enumerate(ndi.find_objects(lab), 1):
    h = sl[0].stop - sl[0].start; w = sl[1].stop - sl[1].start
    if h < 80 or not (8 <= w <= 60): continue
    y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
    # the frame's left/right columns: columns where most rows are dark
    colfrac = dark[y0:y1, x0:x1].mean(0)
    edges = [x0 + j for j, f in enumerate(colfrac) if f > 0.8]
    # tick marks: short dark runs just outside the left or right frame edge
    L, R = (edges[0], edges[-1]) if edges else (x0, x1 - 1)
    tl = [y for y in range(y0, y1) if dark[y, max(0, L - 5):L - 1].sum() >= 3]
    tr = [y for y in range(y0, y1) if dark[y, R + 2:R + 6].sum() >= 3]
    def runs(ys):
        out = []
        for y in ys:
            if out and y - out[-1][-1] <= 1: out[-1].append(y)
            else: out.append([y])
        return [round(np.mean(r), 1) for r in out]
    print(f"bar y={y0}-{y1} x={x0}-{x1} frameL={L} frameR={R}  ticksL={runs(tl)}  ticksR={runs(tr)}")
