> **Lucida example (a long film in classic Manim, physics-informed machine learning).** The complete source of a
> finished 16:28 film: 1080p60, −16 LUFS, Scribe WER 1.0 %, critic verdict SHIP (`critic/report.md`). It was made before
> the reader stage, the tiers and the lumen renderer existed, so its `kit.py` holds the film's own helpers (the wave-field
> renderer, glyphs, charts) and its four acts are long. Read `STORYBOARD.md` and `acts/actC.py` (the evolved-kernel act)
> to see the level of detail expected.
>
> **Rebuild it.** Media, the paper and the computed field arrays are not in git.
> ```sh
> cd examples/learning-waves-by-reuse          # scripts/setup.sh links the shared .venv here
> .venv/bin/python data/fields.py && .venv/bin/python data/make_wide.py       # exact fields, ~2 min → data/*.npy
> ./render.sh A -q                                                           # acts A–C render now
> .venv/bin/python -I tools/fetch_paper.py 2609.38023                        # the paper and its LaTeX source → sources/
> .venv/bin/python -I tools/make_crops.py                                    # the paper's result panels act D shows
> ./render.sh D -q
> ```
> `data/toy.json` (the two small training runs) is included; `data/toy.py` regenerates it and needs PyTorch.
> **Licence.** The paper is CC BY-NC-SA 4.0. Act D shows the authors' own result panels, credited on screen, which that
> licence allows only for non-commercial use, with the same licence on the result. The panels are rebuilt on your
> machine from the paper's own figure files; they are never stored in this repo.

# Learning Waves by Reuse

A 3Blue1Brown-style explainer (Manim CE, 1080p60, 16:28) of
**PE-EK-PINN: Physics Embedding with Evolving Kernel for Scalable Physics-Informed Neural Networks**
by Huiwen Zhang, Feng Ye and Chu Ma (University of Wisconsin–Madison, Electrical and Computer Engineering),
arXiv:2609.38023 (2026), CC BY-NC-SA 4.0.

The film builds the paper up from first principles: wave fields and the Helmholtz equation; physics-informed neural
networks (PINNs) and why they fail on real waves (spectral bias); PE-PINN's known carrier times a learned envelope; the
cost of one kernel per antenna; evolved kernels that are learned once, frozen and reused; why the number of kernels
falls from growing with the array to growing with its logarithm; the results; and the paper's own limits.

Narration: ElevenLabs "James" (Eleven v4), in the professor voice and linted (`film-script`). Score: ElevenLabs Music,
seven cues timed to the narration (`music_plan.json`).

## What is real on screen
- **Exact fields** (`data/fields.py`): the paper's own closed forms (Appendix A), computed for this film with SciPy
  Hankel functions on the paper's 40-wavelength square. Arrays are summed from pixel-shifted copies of one dipole.
- **Network results** (field panels labelled PE-EK-PINN, error numbers, training times) are the paper's own, from its
  figures and tables, with on-screen credit. Extrapolated times are marked "estimated".
- **Toy demos** (`data/toy.py`): two small 1D training runs done for this film (spectral bias; an ordinary network
  against a carrier × envelope network), labelled as ours.

## Files
| file | what |
|---|---|
| `script.json`, `timeline.json` | the narration and every spoken word's time |
| `FACTS.md` | every claim with its line in the paper's LaTeX, and what the film must not say |
| `STORYBOARD.md` | line by line: picture, cue words, timing |
| `kit.py`, `acts/actA–D.py` | the film's helpers and its four acts, each rendering its window of the global timeline (`kit.ACTS`) |
| `data/` | the field and toy-run scripts (`fields.json` and `toy.json` included) |
| `tools/` | `fetch_paper.py`, and `make_crops.py` + `crops.json` for the paper's result panels |
| `voice.py`, `asr_check.py`, `make_music_plan.py`, `assemble.sh` | narration, ASR check, score plan, final assembly |
| `deadair.py`, `sheet.py` | picture checks: empty frames while words are spoken; contact sheets with the words |
| `critic/report.md`, `Learning Waves by Reuse.srt` | the final QA report and the subtitles |

## The whole pipeline
```sh
.venv/bin/python voice.py && .venv/bin/python asr_check.py               # narration → timeline.json (ElevenLabs credits)
.venv/bin/python make_music_plan.py && python3 ../../.claude/skills/film-music/scripts/compose.py music_plan.json
for a in A B C D; do ./render.sh $a; done && ./assemble.sh               # "Learning Waves by Reuse.mp4" + captioned
.venv/bin/python deadair.py build/actA.mp4 --act A --min 0.008             # optional: empty picture while words are spoken
```
