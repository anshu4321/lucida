#!/usr/bin/env python3
"""Turn colour-mapped RASTER figure panels (heat maps, field maps) back into numbers, driven by data/extract_config.json.

Each pixel is matched to the nearest colour on the panel's own colour bar (sampled from the figure itself), which gives its
colour-map position p in [0, 1] (bottom of the bar = 0). p is an exact palette coordinate, so re-colouring with p is a
pure palette swap. Where the colour bar's tick labels are given (bar row -> value), p is also converted to the plotted
value (piecewise-linear through the ticks, so two-slope / diverging norms come out right: check the tick spacing!).
Pixels that match no bar colour (text, scale bars) or lie in a label box are masked and filled from their neighbours.

    .venv/bin/python -I tools/find_panels.py sources/img/fig-005.png        # framed panels: y x h w
    .venv/bin/python -I tools/find_bars.py   sources/img/fig-005.png        # colour bars: rows, frame columns
    .venv/bin/python -I tools/bar_labels.py  sources/img/fig-005.png y0 y1 L R l|r [width]   # tick-label rows
    (look at the figure to read the tick values; write data/extract_config.json; then:)
    .venv/bin/python -I tools/extract_raster.py      -> data/panels.npz, data/panels.json (+ a check sheet build/extract_check.jpg)

data/extract_config.json:
{ "figures": {"2": "sources/img/fig-005.png"},
  "bars":   {"f2A": {"fig": "2", "rows": [46, 382], "cols": [77, 94],
                     "ticks": [[52.5, 0.15], [106, 0.10], [160, 0.05], [213.5, 0.0], [282, -0.05], [350, -0.10]], "cyclic": false}},
  "panels": {"f2A": {"bar": "f2A", "fig": "2", "boxes": [[46, 116, 154, 154], [46, 304, 154, 154]],
                     "labels": [[0.62, 0.80, 1.0, 1.0]], "times": [0, 0.33], "units": "E field (a.u.)"}} }
boxes: [y, x, h, w] of each panel's frame (several boxes = a sequence, saved as f2A_0, f2A_1, ...); labels: boxes (fractions
u0, v0, u1, v1 of the panel) holding the paper's own text or scale bar; ticks: [bar row, value] pairs read off the figure.
ALWAYS check build/extract_check.jpg: original | re-mapped with the original cmap (should look identical) | mask.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "data" / "extract_config.json").read_text())
_cache = {}


def load(fig):
    if fig not in _cache: _cache[fig] = np.asarray(Image.open(ROOT / CFG["figures"][fig]).convert("RGB")).astype(np.float32)
    return _cache[fig]


def bar_lut(b):
    im = load(b["fig"]); (y0, y1), (L, R) = b["rows"], b["cols"]
    a, z = y0 + 2, y1 - 2                                   # inside the frame
    cols = im[a:z + 1, L + 3:R - 2].mean(1)                 # average across the bar's width
    rows = np.arange(a, z + 1)
    p = (z - rows) / (z - a)                                # bottom = 0, top = 1
    return cols, p, rows


def row_to_value(rows, ticks):
    if len(ticks) < 2: return None
    t = sorted(ticks); r = np.array([x[0] for x in t]); v = np.array([x[1] for x in t])
    out = np.interp(rows, r, v)
    lo = rows < r[0]; hi = rows > r[-1]
    out[lo] = v[0] + (rows[lo] - r[0]) * (v[1] - v[0]) / (r[1] - r[0])
    out[hi] = v[-1] + (rows[hi] - r[-1]) * (v[-1] - v[-2]) / (r[-1] - r[-2])
    return out


def fill(arr, bad, sigma=2.0, it=6):
    """Fill masked pixels from their neighbours (normalised convolution, repeated so large holes close)."""
    arr = arr.astype(np.float64)
    a = np.where(bad, 0, arr); w = (~bad).astype(np.float64); out = arr.copy()
    for _ in range(it):
        num = ndi.gaussian_filter(a * w, sigma); den = ndi.gaussian_filter(w, sigma)
        est = num / np.maximum(den, 1e-9)
        out = np.where(bad, est, arr)
        a = out; w = np.where(bad, np.clip(den, 0, 1), 1.0)
        sigma *= 1.5
    return out


def ink(region, cols):
    lum = region.mean(-1); bl = cols.mean(-1)
    return (lum < bl.min() - 6) | (lum > bl.max() + 6) | ((lum < 40) & (bl.min() < 40)) | ((lum > 236) & (bl.max() > 236))


def main():
    out, meta = {}, {}
    for name, P in CFG["panels"].items():
        b = CFG["bars"][P["bar"]]
        cols, p_bar, rows = bar_lut(b)
        vals_bar = row_to_value(rows, b.get("ticks", []))
        tree = cKDTree(cols); im = load(P["fig"]); cyc = b.get("cyclic", False)
        for k, (y, x, h, w) in enumerate(P["boxes"]):
            ins = P.get("inset", 4)
            crop = im[y + ins:y + h - ins, x + ins:x + w - ins]
            d, j = tree.query(crop.reshape(-1, 3))
            d = d.reshape(crop.shape[:2]); j = j.reshape(crop.shape[:2])
            bad = d > P.get("max_dist", 70)
            H, W = d.shape
            for (u0, v0, u1, v1) in P.get("labels", []):
                sl = (slice(int(v0 * H), int(v1 * H)), slice(int(u0 * W), int(u1 * W)))
                bad[sl] |= (d[sl] > 14) | ink(crop[sl], cols)
            bad = ndi.binary_dilation(bad, iterations=1)
            p = p_bar[j].astype(np.float64)
            if cyc:
                ph = 2 * np.pi * p - np.pi
                p = (np.arctan2(fill(np.sin(ph), bad), fill(np.cos(ph), bad)) + np.pi) / (2 * np.pi)
            else:
                p = fill(p, bad)
            key = name if len(P["boxes"]) == 1 else f"{name}_{k}"
            out["p_" + key] = p.astype(np.float32); out["bad_" + key] = bad
            m = {"bar": P["bar"], "fig": P["fig"], "box": [y, x, h, w], "shape": list(p.shape), "masked": float(bad.mean()),
                 "units": P.get("units", ""), "time": (P.get("times") or [None] * len(P["boxes"]))[k], "p_zero": None, "range": None}
            if vals_bar is not None:
                v = (2 * np.pi * p - np.pi) if cyc else np.interp(p, p_bar[::-1], vals_bar[::-1])
                out["v_" + key] = v.astype(np.float32)
                m["range"] = [float(vals_bar.min()), float(vals_bar.max())]
                if vals_bar.min() < 0 < vals_bar.max(): m["p_zero"] = float(np.interp(0.0, vals_bar[::-1], p_bar[::-1]))
            meta[key] = m
    (ROOT / "data").mkdir(exist_ok=True)
    np.savez_compressed(ROOT / "data" / "panels.npz", **out)
    (ROOT / "data" / "panels.json").write_text(json.dumps(meta, indent=1))
    for k, m in meta.items(): print(f"{k:10s} {m['shape']} masked {m['masked']:.3f} range {m['range']} p0 {m['p_zero']}")
    check_sheet(out, meta)


def check_sheet(out, meta, n=10):
    """original | p re-mapped through the bar's own colours (must match the original) | mask, for up to n panels."""
    keys = list(meta)[:n]
    tiles = []
    for k in keys:
        m = meta[k]; y, x, h, w = m["box"]; ins = CFG["panels"][k.rsplit("_", 1)[0] if k not in CFG["panels"] else k].get("inset", 4)
        orig = load(m["fig"])[y + ins:y + h - ins, x + ins:x + w - ins].astype(np.uint8)
        cols, p_bar, _ = bar_lut(CFG["bars"][m["bar"]])
        idx = np.clip(np.searchsorted(p_bar[::-1], out["p_" + k]), 0, len(p_bar) - 1)
        rem = cols[::-1][idx].astype(np.uint8)
        mask = np.repeat((out["bad_" + k] * 255).astype(np.uint8)[..., None], 3, -1)
        row = np.concatenate([orig, rem, mask], 1)
        tiles.append(np.asarray(Image.fromarray(row).resize((600, int(600 * row.shape[0] / row.shape[1])))))
    if tiles:
        (ROOT / "build").mkdir(exist_ok=True)
        Image.fromarray(np.concatenate(tiles, 0)).save(ROOT / "build" / "extract_check.jpg", quality=85)
        print("check: build/extract_check.jpg (original | re-mapped | mask)")


if __name__ == "__main__":
    main()
