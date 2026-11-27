---
name: paper-data
description: Get real, honest numbers and images out of a paper for a film - licence decisions, tables from text, exact values from vector PDF figures (PyMuPDF), heat maps and field maps from raster figures (colour-bar inversion), line plots (digitising), verification checks, recolouring rules, and fetching PDFs from publishers that block scripts. Use it whenever a film or explainer needs the paper's data, figures, plots or measured values on screen.
---

# Real data from papers

The films show **the paper's own data** wherever the licence allows. A measured movie or a re-plotted curve is worth more
than any illustration, and it is what the authors will look for. Everything extracted is checked before it is shown.

## 1. What may be shown (licence)
`tools/fetch_paper.py` writes `sources/meta.json` with the licence and a verdict.

| Licence | Show their figures? | Re-plot their numbers? |
|---|---|---|
| CC BY, CC BY-SA, CC0 | yes, credited ("Fig. 2A, recoloured") | yes |
| CC BY-NC(-SA) | ask the user first (for a published film) | yes |
| CC BY-ND, CC BY-NC-ND | **no** | yes, with our own graphics |
| arXiv non-exclusive / none / unknown | **no** | yes, with our own graphics |

Facts and numbers aren't copyrightable, so re-plotting values from tables and figures is always fine. Always credit the
paper on screen.

## 2. Tables and numbers in text
`sources/paper.txt` (pdftotext `-layout`) keeps table columns aligned. Copy values exactly and keep their units and
uncertainties. Cite the table in FACTS.md.

## 3. Vector figures (exact values)
Many arXiv plots are vector graphics. Check whether the figure in `sources/pages/page-NN.png` has a raster
counterpart in `sources/images.txt`. If not, it is vector.
```sh
uv run --with pymupdf python -I tools/extract_vector.py sources/paper.pdf --page 5 --clip x0 y0 x1 y1 --out data/vec_p5.json
```
Then, in a small film-specific script:
1. **Axis maps:** fit `np.polyfit(tick_centres, tick_values, 1)` per axis from the numeric spans. Residuals must be
   < 0.5 pt. For log axes, fit against log10(value).
2. **Curves:** take the polyline points of drawings with the series' stroke colour and width. Thin (~1.2 pt) coloured
   strokes are usually data lines.
3. **Markers:** use the centres of small filled drawings. **Bars:** use the top edge of filled rectangles.
4. **Verify:** re-plot over the page render and compare by eye.

## 4. Raster heat maps and field maps (colour-bar inversion)
Every pixel is matched to the nearest colour on the panel's **own** colour bar, which gives its colour-map position p.
The tick labels convert p to values.
```sh
.venv/bin/python -I tools/find_panels.py sources/img/fig-005.png      # framed panels → y x h w
.venv/bin/python -I tools/find_bars.py   sources/img/fig-005.png      # colour bars → rows, frame columns
.venv/bin/python -I tools/bar_labels.py  sources/img/fig-005.png 46 382 77 94 l 36    # tick-label rows
```
- Read the tick **values** off the figure (Read tool on the image) and pair them with the rows. **Uneven tick spacing
  means a two-slope or diverging norm** (white = 0 at the bar's centre). Include every tick, because the tool
  interpolates through them.
- Write `data/extract_config.json` (format in the tool's docstring), then run `tools/extract_raster.py`. Look at
  `build/extract_check.jpg`: the re-mapped column must look identical to the original.
- Panels from Word/JPEG figures are small (~150 px) and noisy. For display, use `smooth_up` (σ ≈ 1.2 px, ×4) and
  `field_rgba` with gamma ≈ 2.2.
- **Label boxes** (the paper's scale bars and time stamps inside panels) are masked. Black them out for display
  (`field_frames(..., blank=[...])`) and draw **our own** labels and scale bars in their place. Get the scale from the
  panel's own scale-bar length in pixels.
- Cyclic maps (phase) are handled with `"cyclic": true` in the bar config.

## 5. Raster line plots
```sh
.venv/bin/python -I tools/digitise_line.py sources/img/fig-002.png --box x0 y0 x1 y1 --color R G B --tol 40 \
    --x px1 v1 px2 v2 --y py1 v1 py2 v2 [--skip-sat 45] --out data/trace.json
```
Skip columns crossed by coloured marker lines (`--skip-sat`). Re-plot the result to check it.

## 6. Verify before you narrate
- Run your own checks and record them in FACTS.md ("Our checks"). For example:
  - fit an oscillation period to a frame sequence (it should match the stated wavelength)
  - correlate frames half a cycle apart (a standing wave flips sign)
  - compare ranges against the paper's statements
- **If a number can't be calibrated, don't say it.** Examples: a non-linear colour norm, a phase known only modulo a
  cycle, registration between different figures. Prefer "later" to "tens of femtoseconds".
- Different panels of one figure are often **not co-registered**. Never draw an outline from one panel over another
  unless you have shown they align.
- Note the paper's inconsistencies for the user: text versus figure, captions, units, placeholder DOIs, a missing
  supplement.

## 7. Showing it
- Keep the paper's sign convention when you recolour. If their blue means positive, keep blue for positive.
- Put a one-line credit under every data image: `credit("Fig. 2A, recoloured")`. Add a `measured_tag()` where useful.
- Compare like with like: put measured and simulated maps on **one common scale** (re-plot both), and keep each map's
  own scale bar.
- Never draw hand-placed geometry (edges, contours) over data. Use data-derived contours (`contour_lines`) or a neutral
  highlight (a halo around the panel).
- Figures you can't recolour cleanly (light backgrounds, vector overlays) are shown as published, credited.

## 8. PDFs that scripts can't download
Some publishers block curl and headless browsers (ACM DL via Cloudflare).
- Download the PDF in a browser and run `tools/fetch_paper.py path/to/file.pdf`.
- Or use Playwright with **headed real Chrome** (`channel: 'chrome'`, `headless: false`) and a persistent profile with
  `plugins.always_open_pdf_externally: true`. The PDF then arrives as a download event.
- The landing page's HTML often carries the full text too (`sources/landing.html`).
