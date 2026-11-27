"""Fig 1B (the spatially integrated field of the oscillator pulse) -> data/trace_f1B.json: the carrier in the zoomed
middle axes (-10..10 fs) and the envelope from the dense left/right axes (-500..-10, 10..500 fs).
Axis calibration from the figure: zero line at row 566, 0.025 a.u. per 50 px; axes breaks at x = 478 and 850."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
ROOT = Path(__file__).resolve().parent.parent
im = np.asarray(Image.open(ROOT / "sources/img/fig-002.png").convert("RGB")).astype(int)
lum = im.mean(-1); sat = im.max(-1) - im.min(-1)
Y0, PX = 566.0, 50.0 / 0.025
grey = (lum > 40) & (lum < 185) & (sat < 28)
mid_t, mid_E = [], []
colored = (sat[512:618] > 45).sum(0) > 20                     # the six vertical delay markers of Fig 1C
for x in range(486, 843):
    if colored[x - 2:x + 3].any(): continue                    # skip marker columns (and their antialiased edges)
    ys = [y for y in range(510, 620) if grey[y, x] and abs(y - Y0) > 1.2]
    if not ys: continue
    t = -10 + (x - 482) / (846 - 482) * 20
    mid_t.append(round(t, 3)); mid_E.append(round((Y0 - float(np.median(ys))) / PX, 5))
env_t, env_A = [], []
for (x0, x1, t0, t1) in ((114, 474, -500, -10), (856, 1213, 10, 500)):
    for x in range(x0, x1):
        ys = [y for y in range(510, 620) if lum[y, x] < 170 and abs(y - Y0) > 1.2]
        if not ys: continue
        A = (max(Y0 - min(ys), max(ys) - Y0)) / PX
        env_t.append(round(t0 + (x - x0) / (x1 - x0) * (t1 - t0), 2)); env_A.append(round(A, 5))
(ROOT / "data" / "trace_f1B.json").write_text(json.dumps({"mid_t": mid_t, "mid_E": mid_E, "env_t": env_t, "env_A": env_A,
    "note": "Fig. 1B of arXiv:2603.02362, digitised from the raster; field in a.u.; spatially integrated over the image"}))
print(len(mid_t), "carrier points;", len(env_t), "envelope points; carrier range", min(mid_E), max(mid_E), "env max", max(env_A))
# zero crossings of the carrier -> period
E = np.array(mid_E); t = np.array(mid_t)
zc = [t[i] - E[i] * (t[i + 1] - t[i]) / (E[i + 1] - E[i]) for i in range(len(E) - 1) if E[i] < 0 <= E[i + 1]]
print("upward zero crossings", np.round(zc, 2), "periods", np.round(np.diff(zc), 2))
