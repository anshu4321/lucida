"""List black-framed panels (rectangles) in a figure raster: python find_panels.py fig.png"""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
im = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(int)
dark = (im.max(-1) < 90)
lab, n = ndi.label(dark)
out = []
for i, sl in enumerate(ndi.find_objects(lab), 1):
    h = sl[0].stop - sl[0].start; w = sl[1].stop - sl[1].start
    if h < 60 or w < 60: continue
    cnt = (lab[sl] == i).sum()
    per = 2 * (h + w)
    if cnt < per * 1.2 or cnt > per * 8: continue   # frame-like: pixel count ~ perimeter x thickness
    out.append((sl[0].start, sl[1].start, h, w, cnt / per))
for y, x, h, w, t in sorted(out):
    print(f"y={y:4d} x={x:4d} h={h:4d} w={w:4d} thick~{t:.1f}")
