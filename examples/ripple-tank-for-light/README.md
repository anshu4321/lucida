> **Lucida example (5-minute tier, the paper's real data).** This folder is the complete source of a finished film: 5:11 at 1080p60,
> −16 LUFS, Scribe WER 1.2 %, critic verdict SHIP (`critic/report.md`). It was made in one session from the arXiv link,
> following `CLAUDE.md` and the `paper-film` skill. Read `STORYBOARD.md` and one act file (`acts/actB.py` is the method
> act) to see the level of detail expected.
>
> **Rebuild it.** The media, paper downloads and extracted arrays are not in git.
> ```sh
> cd examples/ripple-tank-for-light            # scripts/setup.sh links the shared .venv here
> .venv/bin/python -I tools/fetch_paper.py 2603.02362                          # sources/ (PDF, figures; CC BY 4.0)
> .venv/bin/python -I tools/extract.py && .venv/bin/python -I tools/trace1b.py  # data/panels.npz, figure crops, assets/
> ./render.sh B -q                                                           # any act renders now (timeline.json is included)
> .venv/bin/python voice.py                                                  # re-record the narration (ElevenLabs credits)
> .venv/bin/python make_music_plan.py && python3 ../../.claude/skills/film-music/scripts/compose.py music_plan.json
> for a in A B C D E F; do ./render.sh $a; done && ./assemble.sh             # "A Ripple Tank for Light.mp4" + captioned
> ```
> This example predates the lumen light renderer and `template/`, so its `kit.py` holds the film-specific helpers (WaveSim ripple tank with the real flake
> outline, optics glyphs, data loaders) and its acts use the window names A–F directly.

# A Ripple Tank for Light

A 3Blue1Brown-style explainer (Manim CE, 1080p60, about 5 minutes) of
**Electric Field Resolved Image Formation in a Widefield Optical Microscope** by Arjun Ashoka, Juhwan Lim, Akshay Rao
and Dmitry A. Zimin (Cavendish Laboratory, University of Cambridge; ETH Zürich), arXiv:2603.02362 (2026), CC BY 4.0.
The paper's own one-sentence summary, "an all-optical ripple-tank", is the film's frame.

The film builds the idea from its pieces: a school ripple tank; light as a wave far too fast for any camera; why a pixel
reports the average of the field squared (losing sign and timing), and why simulations do the same; the cross term that
lets a slow camera see a field's sign; sliding the delay to trace the oscillation; the real setup (two copies of one
laser pulse meeting in a 5 µm crystal, two greens interfering, the laser's phase drift cancelling); the MoTe₂ flake as an
ordinary image and as a recorded field; the phase map; filtering out the straight-through light; standing waves; ripples
that build up later; the pulse width that varies in the measurement but not in the simulation, with the authors'
hypothesis and caveat; vector field lines; and the ripple tank of light.

Narration: ElevenLabs "James" (Eleven v4), professor voice, linted (`film-script`). Score: ElevenLabs Music, three cues
timed to the narration (`music_plan.json`).

## What is real on screen
- **Measured data** from the paper's figures (Figs 1B, 1C, 1D, 1F, 2A, 3B, 3C, 3H, 3I, 4A, 4B), turned back into numbers
  from each panel's own colour bar (`tools/extract.py`, `tools/trace1b.py`) and recoloured in the film's palette (blue =
  positive field, as in the paper; orange = negative; black = zero). Fig 4C (the authors' field-line reconstruction) and
  Fig 1A (setup rendering by Ryo Mizuta Graphics) are shown as published. All credited on screen.
- **Illustrations** (labelled): the ripple tank (a real-time 2D wave simulation whose obstacle is the real flake's outline
  from Fig 1D), the waves-as-curves of the interference argument, the apparatus line-art, the dispersion and dipole sketches.
- `FACTS.md` lists every claim with its source, what the film must not say, and the paper's small inconsistencies.

## Pipeline
```sh
python3 ../.claude/skills/film-script/scripts/lint_script.py script.json --wpm 138   # professor voice
.venv/bin/python voice.py                  # narration -> timeline.json, voice/narration.wav
.venv/bin/python asr_check.py              # Scribe ASR diff of the narration vs the script
.venv/bin/python -I tools/extract.py       # figure panels -> data/panels.npz (+ tools/trace1b.py)
.venv/bin/python make_music_plan.py && python3 ../.claude/skills/film-music/scripts/compose.py music_plan.json
./render.sh A -q                           # 480p15 preview of an act;  ./render.sh A -> build/actA.mp4 (acts A-F)
.venv/bin/python sheet.py build/actA_preview.mp4 --every 2 build/sheetA.jpg 4 --act A
.venv/bin/python deadair.py build/actA.mp4 --act A
./assemble.sh                              # concat -> mix -> captions (burned + SRT) -> deliverables
```
`kit.py` holds the palette (one meaning per colour), the word-cue helpers, the data loaders (`field_frames`, `Flipbook`,
`seq_rgba`, `trace_f1B`, `contour_lines`), the wave simulator (`WaveSim`, `ripple_tank`, `SimImage`) and the optics
glyphs; `acts/actA.py` … `actF.py` are the six acts, each rendering its window of the timeline.
