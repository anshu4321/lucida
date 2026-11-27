#!/usr/bin/env python3
"""Dump a VECTOR figure from the PDF (text spans + drawings), so exact plot values can be recovered. Many arXiv papers
have vector plots: tick labels give the axis maps, filled drawings give markers and bars, thin polylines give curves.

    uv run --with pymupdf python -I tools/extract_vector.py sources/paper.pdf --page 5 [--clip x0 y0 x1 y1] --out data/vec_p5.json

Coordinates are PDF points (origin top-left). Look at sources/pages/page-05.png first, then pass --clip around one plot.
The dump lists: spans (text, bbox, size), numeric tick candidates, and drawings (stroke/fill colour, width, rect,
points). It also prints a census of drawing styles (colour x width x kind) so you can tell the series apart.

Turning it into data (do this in a small film-specific script, not here):
  1. x ticks = numeric spans in a row under the axis; y ticks = numeric spans in a column left of it. Fit a linear map
     pixel->value per axis from the tick CENTRES (np.polyfit(centres, values, 1)); check residuals < 0.5 pt.
     (Log axes: fit against log10(value).)
  2. A curve = the polyline points of drawings with that series' stroke colour/width -> map through the axis fits.
  3. Markers = small filled drawings: take each rect's centre. Bars = filled rects: top edge = value.
  4. Re-plot and overlay on the page render to verify before using any number.
"""
import argparse, json, re
from collections import Counter


def main():
    try:
        import pymupdf as fitz          # PyMuPDF >= 1.24
    except ImportError:
        import fitz
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf"); ap.add_argument("--page", type=int, required=True, help="1-based page number")
    ap.add_argument("--clip", type=float, nargs=4); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    doc = fitz.open(a.pdf); pg = doc[a.page - 1]
    clip = fitz.Rect(*a.clip) if a.clip else pg.rect
    spans, ticks = [], []
    for b in pg.get_text("dict", clip=clip)["blocks"]:
        for l in b.get("lines", []):
            for s in l["spans"]:
                t = s["text"].strip()
                if not t: continue
                bb = [round(v, 2) for v in s["bbox"]]
                spans.append({"text": t, "bbox": bb, "size": round(s["size"], 2)})
                num = t.replace("−", "-").replace("–", "-")
                if re.fullmatch(r"-?\d+(\.\d+)?([eE]-?\d+)?", num):
                    ticks.append({"value": float(num), "cx": round((bb[0] + bb[2]) / 2, 2), "cy": round((bb[1] + bb[3]) / 2, 2)})
    drawings, census = [], Counter()
    for d in pg.get_drawings():
        r = d.get("rect")
        if r is None or not fitz.Rect(r).intersects(clip): continue
        pts = []
        for it in d["items"]:
            if it[0] == "l": pts += [[round(it[1].x, 2), round(it[1].y, 2)], [round(it[2].x, 2), round(it[2].y, 2)]]
            elif it[0] == "c": pts += [[round(p.x, 2), round(p.y, 2)] for p in it[1:5]]
            elif it[0] == "re": q = it[1]; pts += [[round(q.x0, 2), round(q.y0, 2)], [round(q.x1, 2), round(q.y1, 2)]]
        col = lambda c: None if c is None else [round(v, 3) for v in c]
        dd = {"kind": d.get("type"), "stroke": col(d.get("color")), "fill": col(d.get("fill")),
              "width": round(d.get("width") or 0, 2), "rect": [round(v, 2) for v in fitz.Rect(r)], "points": pts}
        drawings.append(dd)
        census[(str(dd["stroke"]), str(dd["fill"]), dd["width"], dd["kind"])] += 1
    json.dump({"page": a.page, "clip": list(clip), "spans": spans, "ticks": ticks, "drawings": drawings}, open(a.out, "w"))
    print(f"{len(spans)} spans, {len(ticks)} numeric tick candidates, {len(drawings)} drawings -> {a.out}")
    print("drawing styles (stroke, fill, width, kind): count")
    for k, n in census.most_common(25): print("  ", k, n)


if __name__ == "__main__":
    main()
