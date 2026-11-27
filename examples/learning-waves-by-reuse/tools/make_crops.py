#!/usr/bin/env python3
"""Rebuild the paper panels that act D shows (sources/crops/*.png) from the paper's own figure files.

The paper (arXiv:2609.38023, CC BY-NC-SA 4.0) is never committed. tools/fetch_paper.py downloads its LaTeX source into
sources/tex/; this script renders the three result figures at 400 dpi with pdftoppm (poppler) and cuts out the panels
listed in tools/crops.json. The licence is non-commercial and share-alike: a film you publish with these panels must
credit the authors and may not be used commercially.

    .venv/bin/python -I tools/fetch_paper.py 2609.38023
    .venv/bin/python -I tools/make_crops.py
"""
import json, shutil, subprocess, sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "sources"
SPEC = json.loads((Path(__file__).with_name("crops.json")).read_text())


def figure(name):
    """The figure PDF from the paper's LaTeX source, rendered once to sources/figures/<name>_hi.png."""
    out = SRC / "figures" / f"{name}_hi.png"
    if out.exists():
        return Image.open(out)
    pdfs = sorted((SRC / "tex").rglob(f"{name}.pdf"))
    if not pdfs:
        sys.exit(f"no {name}.pdf under sources/tex/: run  .venv/bin/python -I tools/fetch_paper.py 2609.38023  first")
    if not shutil.which("pdftoppm"):
        sys.exit("pdftoppm not found: install poppler (brew install poppler / apt install poppler-utils)")
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["pdftoppm", "-r", str(SPEC["dpi"]), "-png", "-singlefile", str(pdfs[0]), str(out.with_suffix(""))],
                   check=True)
    return Image.open(out)


def main():
    crops = SRC / "crops"
    crops.mkdir(parents=True, exist_ok=True)
    cache = {}
    for name, c in SPEC["crops"].items():
        img = cache.setdefault(c["figure"], figure(c["figure"]))
        img.crop(tuple(c["box"])).save(crops / f"{name}.png")
    print(f"{len(SPEC['crops'])} panels -> sources/crops/  (CC BY-NC-SA 4.0: credit the authors, non-commercial use)")


if __name__ == "__main__":
    main()
