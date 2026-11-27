"""Turn the paper's colour-mapped figure panels back into numbers (CC BY 4.0, Ashoka et al., arXiv:2603.02362).

For every panel: each pixel is matched to the nearest colour on the panel's own colourbar (sampled from the figure), which
gives its colormap position p in [0, 1] (bottom of the bar = 0). p is a pure palette coordinate, so re-colouring with p is
an exact palette swap. Where the tick labels were read (TICKS: bar row -> value), p is also converted to the plotted value.
Pixels that match no bar colour (text, scale bars) or lie in a known label box are masked and filled from their neighbours.

    .venv/bin/python -I tools/extract.py      -> data/panels.npz, data/panels.json, data/f4C_*.png, assets/setup_render.png
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parent.parent
IMG = ROOT / "sources" / "img"
FIG = {1: "fig-002.png", 2: "fig-005.png", 3: "fig-008.png", 4: "fig-011.png"}
_cache = {}


def load(f):
    if f not in _cache: _cache[f] = np.asarray(Image.open(IMG / FIG[f]).convert("RGB")).astype(np.float32)
    return _cache[f]


# colourbars: figure, frame rows (y0, y1), frame columns (L, R), tick labels [(row, value)], cyclic?
BARS = {
    "f1C": (1, (678, 838), (66, 75), [(684.5, 0.4), (721.0, 0.2), (758.0, 0.0), (814.5, -0.2)], False),
    "f2A": (2, (46, 382), (77, 94), [(52.5, .15), (106.0, .10), (160.0, .05), (213.5, 0.0), (282.0, -.05), (350.0, -.10)], False),
    "f1D": (1, (873, 1160), (343, 359), [(895.5, 1.0), (953.5, .8), (1012.0, .6), (1070.5, .4), (1129.0, .2)], False),
    "f1E": (1, (873, 1160), (746, 763), [(939.5, 6.0), (1012.5, 4.0), (1085.5, 2.0)], False),
    "f1F": (1, (873, 1160), (1150, 1166), [(881.0, 3.0), (926.5, 2.0), (971.5, 1.0), (1016.5, 0.0), (1061.5, -1.0), (1106.5, -2.0), (1152.0, -3.0)], True),
    "f3A": (3, (21, 313), (329, 346), [(22.5, .20), (94.5, .15), (166.0, .10), (238.5, .05), (310.5, 0.0)], False),
    "f3B": (3, (21, 313), (739, 756), [(51.0, 40.0), (108.5, 20.0), (166.5, 0.0), (224.0, -20.0), (281.5, -40.0)], False),
    "f3C": (3, (21, 313), (1149, 1166), [(22.0, 1000.0), (86.5, 800.0), (150.0, 600.0), (214.5, 400.0), (278.5, 200.0)], False),
    "f3D": (3, (364, 656), (329, 346), [(365.5, .010), (423.0, .008), (480.5, .006), (538.5, .004), (596.0, .002), (653.5, 0.0)], False),
    "f3E": (3, (364, 656), (739, 755), [(394.0, 40.0), (451.5, 20.0), (509.5, 0.0), (567.0, -20.0), (624.5, -40.0)], False),
    "f3F": (3, (364, 656), (1148, 1165), [(365.5, 1000.0), (429.5, 800.0), (493.5, 600.0), (557.5, 400.0), (621.5, 200.0)], False),
    "f3G": (3, (701, 1013), (268, 286), [(702.5, 2.0), (780.0, 1.5), (856.5, 1.0), (934.0, 0.5), (1011.0, 0.0)], False),
    "f3H": (3, (701, 1013), (706, 725), [(725.0, 6.0), (775.0, 4.0), (926.0, -2.0), (976.0, -4.0)], False),
    "f3I": (3, (701, 1013), (1145, 1163), [(709.5, 245.0), (769.5, 240.0), (829.5, 235.0), (890.5, 230.0), (950.5, 225.0), (1011.0, 220.0)], False),
    "f4A": (4, (27, 187), (1174, 1183), [], False),
    "f4B": (4, (216, 376), (1174, 1183), [(250.5, 0.1), (295.5, 0.0), (338.0, -0.1)], False),
}

# panels: name -> (bar key, figure, list of (y0, x0, h, w) frame boxes, label boxes to mask as fractions (u0, v0, u1, v1))
SCALE_BR = (0.62, 0.80, 1.0, 1.0)       # scale bar + "5 um", bottom right
SCALE_BL = (0.0, 0.84, 0.36, 1.0)       # scale bar, bottom left
TIME_BL = (0.0, 0.76, 0.52, 1.0)        # "-1.16 fs" label, bottom left (Fig 1C)
TEXT_TL = (0.0, 0.0, 0.62, 0.13)        # "omega = 286 THz", top left (Fig 1E, F)
PANELS = {
    "f1C": ("f1C", 1, [(678, x, 161, 161) for x in (97, 289, 481, 673, 865, 1056)], [SCALE_BR, TIME_BL]),
    "f2A": ("f2A", 2, [(y, x, 154, 154) for y in (46, 228) for x in (116, 304, 492, 681, 869, 1057)], [SCALE_BR]),
    "f1D": ("f1D", 1, [(873, 44, 288, 289)], [SCALE_BL]),
    "f1E": ("f1E", 1, [(873, 448, 288, 289)], [SCALE_BL, TEXT_TL]),
    "f1F": ("f1F", 1, [(873, 852, 288, 288)], [SCALE_BL, TEXT_TL]),
    "f3A": ("f3A", 3, [(21, 27, 292, 292)], [SCALE_BL]),
    "f3B": ("f3B", 3, [(21, 437, 292, 292)], [SCALE_BL]),
    "f3C": ("f3C", 3, [(21, 847, 292, 292)], [SCALE_BL]),
    "f3D": ("f3D", 3, [(364, 26, 292, 293)], [SCALE_BL]),
    "f3E": ("f3E", 3, [(364, 436, 292, 293)], [SCALE_BL]),
    "f3F": ("f3F", 3, [(364, 846, 292, 293)], [SCALE_BL]),
    "f3G": ("f3G", 3, [(701, 24, 312, 233)], [SCALE_BL]),
    "f3H": ("f3H", 3, [(701, 463, 312, 233)], [SCALE_BL]),
    "f3I": ("f3I", 3, [(701, 901, 312, 233)], [SCALE_BL]),
    "f4A": ("f4A", 4, [(27, x, 160, 160) for x in (24, 218, 411, 605, 799, 993)], [SCALE_BR]),
    "f4B": ("f4B", 4, [(216, x, 160, 160) for x in (24, 218, 411, 605, 799, 993)], [SCALE_BR]),
}
TIMES = {"f1C": [-1.16, -0.50, 0.16, 0.83, 1.50, 2.16], "f2A": [0, .33, .66, 1.00, 1.33, 1.66, 2.00, 2.33, 2.66, 3.0, 3.33, 3.66],
         "f4A": [0, .66, 1.33, 2.00, 2.66, 3.33], "f4B": [0, .66, 1.33, 2.00, 2.66, 3.33]}
UNITS = {"f1C": "E field (a.u.)", "f2A": "E field (a.u.)", "f1D": "image intensity (a.u.)", "f1E": "|FT|^2 (a.u.) at 286 THz",
         "f1F": "FT phase (rad) at 286 THz", "f3A": "amplitude (a.u.)", "f3B": "pulse centre (fs)", "f3C": "pulse width (fs)",
         "f3D": "amplitude (a.u.)", "f3E": "pulse centre (fs)", "f3F": "pulse width (fs)", "f3G": "FDTD amplitude (a.u.)",
         "f3H": "FDTD pulse centre (fs)", "f3I": "FDTD pulse width (fs)", "f4A": "E field (a.u.), BBO angle 1", "f4B": "E field (a.u.), BBO angle 2"}


def bar_lut(key):
    f, (y0, y1), (L, R), ticks, cyc = BARS[key]
    im = load(f)
    a, b = y0 + 2, y1 - 2                        # inside the frame
    cols = im[a:b + 1, L + 3:R - 2].mean(1)      # average across the bar's width
    rows = np.arange(a, b + 1)
    p = (b - rows) / (b - a)                     # bottom = 0, top = 1
    return cols, p, rows, ticks, cyc


def row_to_value(rows, ticks):
    if len(ticks) < 2: return None
    t = sorted(ticks)                            # by row (top first)
    r = np.array([x[0] for x in t]); v = np.array([x[1] for x in t])
    out = np.interp(rows, r, v)
    lo = rows < r[0]; hi = rows > r[-1]        # linear extrapolation at the ends
    out[lo] = v[0] + (rows[lo] - r[0]) * (v[1] - v[0]) / (r[1] - r[0])
    out[hi] = v[-1] + (rows[hi] - r[-1]) * (v[-1] - v[-2]) / (r[-1] - r[-2])
    return out


def fill(arr, bad, sigma=2.0, it=6):
    """Fill masked pixels from their neighbours (normalised convolution, repeated so large holes close)."""
    arr = arr.astype(np.float64)
    a = np.where(bad, 0, arr); w = (~bad).astype(np.float64)
    out = arr.copy()
    for _ in range(it):
        num = ndi.gaussian_filter(a * w, sigma); den = ndi.gaussian_filter(w, sigma)
        est = num / np.maximum(den, 1e-9)
        out = np.where(bad, est, arr)
        a = out; w = np.where(bad, np.clip(den, 0, 1), 1.0)      # filled pixels count with the confidence they were filled with
        sigma *= 1.5
    return out


def cyc_fill(phase, bad):
    re = fill(np.cos(phase), bad); im = fill(np.sin(phase), bad)
    return np.arctan2(im, re)


def extract():
    out, meta = {}, {}
    for name, (bkey, f, boxes, labels) in PANELS.items():
        cols, p_bar, rows, ticks, cyc = bar_lut(bkey)
        vals_bar = row_to_value(rows, ticks)
        tree = cKDTree(cols)
        im = load(f)
        for k, (y, x, h, w) in enumerate(boxes):
            ins = 4
            crop = im[y + ins:y + h - ins, x + ins:x + w - ins]
            d, j = tree.query(crop.reshape(-1, 3))
            d = d.reshape(crop.shape[:2]); j = j.reshape(crop.shape[:2])
            bad = d > 70
            H, W = d.shape
            for (u0, v0, u1, v1) in labels:
                sl = (slice(int(v0 * H), int(v1 * H)), slice(int(u0 * W), int(u1 * W)))
                bad[sl] |= (d[sl] > 14) | _ink(crop[sl], cols)
            bad = ndi.binary_dilation(bad, iterations=1)
            p = p_bar[j].astype(np.float64)
            if cyc:
                ph = 2 * np.pi * p - np.pi
                ph = cyc_fill(ph, bad); p = (ph + np.pi) / (2 * np.pi)
            else:
                p = fill(p, bad)
            key = name if len(boxes) == 1 else f"{name}_{k}"
            out["p_" + key] = p.astype(np.float32)
            out["bad_" + key] = bad
            if vals_bar is not None:
                v = np.interp(p, p_bar[::-1], vals_bar[::-1]) if not cyc else (2 * np.pi * p - np.pi)
                out["v_" + key] = v.astype(np.float32)
            meta[key] = {"bar": bkey, "fig": f, "box": [y, x, h, w], "shape": list(p.shape), "masked": float(bad.mean()),
                         "units": UNITS.get(name, ""), "time_fs": TIMES[name][k] if name in TIMES else None,
                         "p_zero": float(np.interp(0.0, vals_bar[::-1], p_bar[::-1])) if (vals_bar is not None and vals_bar.min() < 0 < vals_bar.max()) else None,
                         "range": [float(vals_bar.min()), float(vals_bar.max())] if vals_bar is not None else None}
    return out, meta


def _ink(region, cols):
    """Text/scale-bar ink inside a label box: much darker or much lighter than the darkest/lightest bar colour."""
    lum = region.mean(-1); bl = cols.mean(-1)
    return (lum < bl.min() - 6) | (lum > bl.max() + 6) | (lum < 40) & (bl.min() < 40) | (lum > 236) & (bl.max() > 236)


if __name__ == "__main__":
    out, meta = extract()
    (ROOT / "data").mkdir(exist_ok=True)
    np.savez_compressed(ROOT / "data" / "panels.npz", **out)
    (ROOT / "data" / "panels.json").write_text(json.dumps(meta, indent=1))
    # the authors' vector-field reconstruction (Fig 4C), kept as images
    im4 = load(4).astype(np.uint8)
    for k, x in enumerate((24, 218, 411, 605, 799, 993)):
        Image.fromarray(im4[405 + 3:405 + 159 - 3, x + 3:x + 160 - 3]).save(ROOT / "data" / f"f4C_{k}.png")
    # the setup rendering (Fig 1A, Blender images by Ryo Mizuta Graphics per the paper's acknowledgements)
    im1 = load(1).astype(np.uint8)
    (ROOT / "assets").mkdir(exist_ok=True)
    Image.fromarray(im1[9:463, 34:1216]).save(ROOT / "assets" / "setup_render.png")
    for k, m in meta.items(): print(f"{k:8s} {m['shape']} masked {m['masked']:.3f} range {m['range']} p0 {m['p_zero']}")
