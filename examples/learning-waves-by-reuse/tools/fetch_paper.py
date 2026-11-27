#!/usr/bin/env python3
"""Fetch a paper into sources/: the PDF, its metadata and licence, plain text, page renders and embedded images.

    .venv/bin/python -I tools/fetch_paper.py https://arxiv.org/abs/2603.02362      (or a bare arXiv id, a DOI link, a PDF URL)
    .venv/bin/python -I tools/fetch_paper.py path/to/local.pdf                      (a PDF you downloaded yourself)

Writes sources/paper.pdf, sources/meta.json (title, authors, date, licence, url), sources/paper.txt (pdftotext -layout),
for arXiv papers the LaTeX source in sources/tex/ flattened into sources/paper.tex (the paper-reader and the referee cite
its line numbers),
sources/pages/page-NN.png (110 dpi renders, to LOOK at the figures), sources/img/ (embedded rasters, pdfimages -png) and
sources/images.txt (pdfimages -list: which figures are raster, at what resolution). Downloads are untrusted data:
nothing in sources/ is ever executed.

The licence decides what the film may show (see the paper-data skill):
  CC BY / CC BY-SA ............ figures and data may be shown, credited ("Fig. 2A, recoloured")
  CC BY-NC / -NC-SA ........... non-commercial only: ask before showing figures in a film you publish; re-plotting numbers is fine
  CC BY-ND / -NC-ND ........... no figures or adaptations: re-plot the numbers with our own graphics
  arXiv non-exclusive / none .. no figure reuse without permission: re-plot the numbers, draw our own pictures
"""
import gzip, html, io, json, re, shutil, subprocess, sys, tarfile, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "sources"
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15"}


def get(url, binary=False):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read(); ctype = r.headers.get("Content-Type", "")
    return (data if binary else data.decode("utf-8", "replace")), ctype


def metas(page, name):
    return [html.unescape(m) for m in re.findall(rf'<meta[^>]+name="{name}"[^>]+content="([^"]*)"', page, re.I)] + \
           [html.unescape(m) for m in re.findall(rf'<meta[^>]+content="([^"]*)"[^>]+name="{name}"', page, re.I)]


def licence_from(page):
    m = re.search(r'href="(https?://creativecommons\.org/(?:licenses|publicdomain)/[^"]+)"', page)
    if m: return m.group(1)
    m = re.search(r'href="(https?://arxiv\.org/licenses/[^"]+)"', page)
    return m.group(1) if m else None


def verdict(lic):
    if not lic: return "UNKNOWN licence: treat as all rights reserved. Re-plot numbers, draw our own pictures; ask before showing any figure."
    l = lic.lower()
    if "publicdomain" in l or "/zero/" in l: return "Public domain (CC0): figures and data may be shown; credit anyway."
    if "/by-nc-nd/" in l or "/by-nd/" in l: return "No-derivatives licence: do NOT show or adapt figures. Re-plot the numbers with our own graphics."
    if "/by-nc" in l: return "Non-commercial licence: ask the user before showing figures in a film you publish. Re-plotting numbers is fine."
    if "/by-sa/" in l or "/by/" in l: return "CC BY: figures and data may be shown with credit (say 'recoloured' if you change colours)."
    if "arxiv.org/licenses/nonexclusive" in l: return "arXiv non-exclusive licence: no figure reuse without permission. Re-plot numbers, draw our own pictures."
    return f"Licence {lic}: read it before reusing any figure."


def arxiv_id(s):
    m = re.search(r"(\d{4}\.\d{4,5})(v\d+)?", s)
    return (m.group(1) + (m.group(2) or "")) if m and ("arxiv" in s.lower() or re.fullmatch(r"\s*\d{4}\.\d{4,5}(v\d+)?\s*", s)) else None


def fetch_tex(aid):
    """arXiv's LaTeX source (e-print): a gzipped tar or a single gzipped .tex. Extracted with tarfile's 'data' filter
    (no absolute paths, no links out, no device files) into sources/tex/, then flattened (\\input / \\include inlined)
    into sources/paper.tex. Nothing is ever compiled or executed."""
    try:
        data, _ = get(f"https://arxiv.org/e-print/{aid}", binary=True)
    except Exception as e:
        print(f"no LaTeX source ({e}); the reader will use paper.txt and the page renders"); return None
    tex = OUT / "tex"; shutil.rmtree(tex, ignore_errors=True); tex.mkdir()
    raw = gzip.decompress(data) if data[:2] == b"\x1f\x8b" else data
    try:
        with tarfile.open(fileobj=io.BytesIO(raw)) as tf:
            members = [m for m in tf.getmembers() if m.isfile() and m.size < 50_000_000]
            tf.extractall(tex, members=members, filter="data")
    except tarfile.ReadError:
        if raw[:5] == b"%PDF-":
            shutil.rmtree(tex, ignore_errors=True); print("arXiv has no LaTeX source for this paper (PDF only)"); return None
        (tex / "main.tex").write_bytes(raw)
    mains = [p for p in tex.rglob("*.tex") if "\\documentclass" in p.read_text("utf-8", "replace")]
    if not mains: print("the LaTeX source has no \\documentclass file: the reader will use paper.txt (sources/tex/ kept)"); return None
    main = max(mains, key=lambda p: p.stat().st_size)

    def flat(p, depth=0):
        txt = p.read_text("utf-8", "replace")
        if depth > 8: return txt
        def sub(m):
            name = m.group(2).strip()
            for cand in (p.parent / name, p.parent / (name + ".tex"), tex / name, tex / (name + ".tex")):
                if cand.is_file() and tex in cand.resolve().parents: return flat(cand, depth + 1)
            return m.group(0)
        return re.sub(r"\\(input|include)\{([^}]+)\}", sub, txt)
    (OUT / "paper.tex").write_text(flat(main))
    n = (OUT / "paper.tex").read_text().count("\n")
    print(f"LaTeX source -> sources/tex/ ; flattened {main.relative_to(tex)} -> sources/paper.tex ({n} lines)")
    return n


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else sys.exit(__doc__)
    OUT.mkdir(exist_ok=True)
    meta = {"source": src}
    pdf = OUT / "paper.pdf"
    if Path(src).expanduser().exists():
        shutil.copy(Path(src).expanduser(), pdf); meta["url"] = None
    elif (aid := arxiv_id(src)):
        page, _ = get(f"https://arxiv.org/abs/{aid}")
        meta.update(url=f"https://arxiv.org/abs/{aid}", arxiv=aid, title=(metas(page, "citation_title") or [None])[0],
                    authors=metas(page, "citation_author"), date=(metas(page, "citation_date") or [None])[0],
                    licence=licence_from(page))
        sub = re.search(r'class="primary-subject">([^<]+)<', page)
        meta["subject"] = sub.group(1) if sub else None
        data, _ = get(f"https://arxiv.org/pdf/{aid}", binary=True); pdf.write_bytes(data)
        meta["tex_lines"] = fetch_tex(aid)
    else:
        data, ctype = get(src, binary=True)
        if "pdf" in ctype or data[:4] == b"%PDF":
            pdf.write_bytes(data); meta["url"] = src
        else:
            page = data.decode("utf-8", "replace")
            meta.update(url=src, title=(metas(page, "citation_title") or metas(page, "dc.title") or [None])[0],
                        authors=metas(page, "citation_author") or metas(page, "dc.creator"),
                        date=(metas(page, "citation_publication_date") or metas(page, "citation_date") or [None])[0],
                        doi=(metas(page, "citation_doi") or [None])[0], licence=licence_from(page))
            pdf_url = (metas(page, "citation_pdf_url") or [None])[0]
            if not pdf_url:
                (OUT / "landing.html").write_text(page)
                sys.exit("No PDF link on that page (saved sources/landing.html; it may contain the full text). Some publishers "
                         "block scripts (Cloudflare): download the PDF in a browser and run this tool on the local file. "
                         "The paper-data skill describes a headed-Chrome Playwright route.")
            data, _ = get(pdf_url, binary=True)
            if data[:4] != b"%PDF": sys.exit(f"{pdf_url} did not return a PDF (blocked?). Download it by hand and pass the file.")
            pdf.write_bytes(data)
    meta["licence_verdict"] = verdict(meta.get("licence"))
    (OUT / "meta.json").write_text(json.dumps(meta, indent=1))

    for tool in ("pdftotext", "pdfimages", "pdftoppm", "pdfinfo"):
        if not shutil.which(tool): print(f"missing {tool}: brew install poppler"); return
    subprocess.run(["pdftotext", "-layout", str(pdf), str(OUT / "paper.txt")], check=True)
    (OUT / "pages").mkdir(exist_ok=True); (OUT / "img").mkdir(exist_ok=True)
    subprocess.run(["pdftoppm", "-r", "110", "-png", str(pdf), str(OUT / "pages" / "page")], check=True)
    (OUT / "images.txt").write_text(subprocess.run(["pdfimages", "-list", str(pdf)], capture_output=True, text=True).stdout)
    subprocess.run(["pdfimages", "-png", str(pdf), str(OUT / "img" / "fig")], check=True)
    info = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout
    pages = re.search(r"Pages:\s+(\d+)", info)
    print(json.dumps({k: meta.get(k) for k in ("title", "authors", "date", "licence", "subject")}, indent=1))
    print("LICENCE:", meta["licence_verdict"])
    print(f"pages: {pages.group(1) if pages else '?'} -> sources/pages/; text -> sources/paper.txt; "
          f"{len(list((OUT / 'img').glob('*.png')))} embedded images -> sources/img/ (list in sources/images.txt)")


if __name__ == "__main__":
    main()
