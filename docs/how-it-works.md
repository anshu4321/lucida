# How it works

A Lucida film is made in fourteen stages. Each one writes files into `films/<slug>/`. Any session or agent can stop
after a stage and another can pick up from the files. The runbook that agents follow is
[`.claude/skills/paper-film/SKILL.md`](../.claude/skills/paper-film/SKILL.md); this page explains the design.

| # | stage | who | writes |
|---|---|---|---|
| 0 | intake | `scripts/new_film.sh` + `tools/fetch_paper.py` | `sources/` (PDF, flattened LaTeX, text, page renders, images, licence verdict) and a draft timeline |
| 1 | reading | **paper-reader** (most capable model) | `READING.md`, `reading.json`; `script.json["tier"]` |
| 2 | facts | director | `FACTS.md`: every claim with a source line, what not to say, soft spots |
| 3 | script | director + film-script skill | `script.json`, checked by `tools/tiers.py` and the lint |
| 4 | gates | **first-viewer** + **referee**, fresh, in parallel | `critic/gate_N.md`, `critic/referee_N.md`; fixes to the script |
| 5 | voice | `voice.py`, `asr_check.py` | `voice/`, `timeline.json` (every word's time) |
| 6 | score | `make_music_plan.py`, film-music skill (background) | `music_plan.json`, `audio/music.wav` |
| 7 | data | paper-data skill | `data/`, "Our checks" in FACTS.md |
| 8 | kit | director | the film's signature visuals in `kit.py` |
| 9 | storyboard | director + `tools/make_storyboard.py` | `STORYBOARD.md` with exact cue times |
| 10 | acts | **act-builder** per act, in parallel | `acts/actX.py`, `build/actX.mp4` |
| 11 | review | director | fixes sent back to builders |
| 12 | assembly + QA | `assemble.sh`, film-critic skill, **sync-reviewer** per span | the two masters, `.srt`/`.vtt`, `critic/report.md` |
| 13 | delivery | director | the report to the user |

## Why the reader comes first, and why it gets the best model
Explainer films usually fail in one of two ways. Either they skip a step the viewer needed, so the viewer is lost by
minute three. Or they simplify a claim into something the paper does not say. Both are decided before any animation
exists, at the moment someone decides what the film must teach. So the reader:
- reads the actual source, cited by LaTeX line, rather than the abstract
- separates what the paper *shows* from what it *argues* or *conjectures*
- writes the **concept ladder**: the ideas, in order, from where a curious non-specialist starts to the result, each
  needed by a later one, each with a picture and a source

The ladder's length decides the film's length. Most other decisions follow from it: the act plan, the budget, how many
review rounds to run.

## The tiers
`tiers.json` is the single source for the three lengths:
- **The rule.** About 40 s of film per rung plus 60 s of overhead; the tier is the shortest one that holds the ladder.
  The reader may go one tier longer for unusually deep mathematics, with a reason. If a ladder is longer than 20 rungs,
  the least load-bearing ideas move to `left_out`.
- **Measured budgets.** Each tier carries budgets measured on finished films: words, lines, acts, music cues, TTS
  characters. Each also sets the QA intensity: comprehension-gate rounds, referee passes, sync reviewers and
  contact-sheet spacing.
- **The checker.** `tools/tiers.py` validates `reading.json` (every rung placed in an act, a result rung present, tier
  consistent with the ladder) and compares `script.json` with its budget.

The budgets come from films we finished with this pipeline (narrator James, Eleven v4):

| finished film | length | words | lines | acts |
|---|---|---|---|---|
| A Ripple Tank for Light (`examples/`) | 5:11 | 659 | 22 | 6 |
| two other short films | 5:17 · 5:22 | 639 · 681 | 20 · 22 | 6 · 7 |
| two mid-length films | 8:57 · 11:10 | 1,196 · 1,486 | 42 · 40 | 8 · 6 |
| A Clock Made of Light (`examples/`) | 12:59 | 1,777 | 62 | 9 |
| a long film | 13:40 | 1,846 | 66 | 12 |
| Learning Waves by Reuse (`examples/`) | 16:28 | 2,133 | 70 | 10 chapters (4 act files) |

Across all of them, the narration averages about 130 words per minute of finished film, pauses and end card included.

## Calibration: does the reader choose the right length?
Before release we checked the reader on two of the papers in `examples/`. We had already made and reviewed films of both,
so we knew roughly how long each needed.

**How it was run:**
- the reader's instructions (`.claude/agents/paper-reader.md`) in a fresh agent on Claude Fable 5.2
- a fresh clone, with the films in neutral folders (`paper-a`, `paper-b`)
- a `tiers.json` holding only the budgets
- an instruction not to open `examples/`, `docs/` or the README

| paper | pages | reader's ladder | reader's tier | our finished film |
|---|---|---|---|---|
| Electric-field-resolved microscope (arXiv:2603.02362) | 10, no LaTeX | 6 rungs | **5 min** | 5:11 |
| Quantization of gravity from the null cone (arXiv:2611.34924) | 83, LaTeX | 19 rungs | **15 min** | 12:59 |

**An earlier run.** Before this one, `tiers.json` still named our two films and their lengths, and the folders had
telling names. That run chose the same tiers (6 and 20 rungs).

**Unprompted findings.** Both readers flagged, without being asked, the conditions the film must state. For the gravity
paper:
- the headline fraction holds only at fixed mass
- the finite count is argued, not proved
- the acknowledgements name an AI collaborator

**Cost.** Each reading took 25–40 minutes: 450k–550k tokens for the 83-page paper, and 240k–290k for the 10-page one.

**The readings.** An excerpt of each (question, aha, tier, ladder, act plan) is in the example's
`READING.excerpt.md`.

**Limits.** This is a sanity check on two papers we had already filmed, not a benchmark. The 10-minute tier has not
been exercised yet. When you make a film, please tell us the reader's choice and your final length.

## Why two gates before voicing
Voicing costs money, and every later stage is timed to the voice, so the words must be right first.
- **The comprehension gate.** The **first-viewer** sees only the narration and a note of each line's picture. It has no
  paper and no facts, which is what a viewer has. It reports where it got lost, then retells the film from memory.
- **The referee.** It sees the paper's LaTeX and judges every line: OK, OVERCLAIM, WRONG, MISLEADING or UNSUPPORTED,
  each with the paper's own words and a replacement.

Both run as **fresh** agents, so they are not anchored on the writer's intentions. Conditions the referee insists on
appear on screen at a readable size. On the 13-minute example, three rounds of each produced twelve corrections, for example:
- "the author chooses the angle", not "the clock sets it"
- "the first correction", not "the third"
- "at fixed mass, all rotations counted" next to the headline fraction

## Why every cue is a spoken word
`timeline.json` stores the start and end of every word. Storyboard directions mark cue words (`«clock»`), and
`tools/make_storyboard.py` prints their exact times. Act code waits for words, not seconds:
`self.at(W("C5", "clock") - 0.2, FadeIn(label))`. When a line is re-voiced, you re-run the generator and the cues
follow. This is how labels land within ~0.3 s of their words in a 13-minute film built by nine agents in parallel.

## QA
The critic measures what a script can measure:
- format, loudness and true peak, clipping
- the voice-over-music margin during speech
- word error rate against the script (ASR on the final file)
- black frames, dead air and frozen holds

Then reviewers look at what only eyes can judge:
- contact sheets every 2–6 s, each frame paired with the words being spoken
- a half-second sync pass, split across parallel reviewers, which catches the late, swapped, duplicated and colliding
  labels that coarse sheets miss

`tools/scan_white.py` and `deadair.py` run per act before assembly. The verdict is SHIP or FIX. An accepted FAIL needs
a written reason. Only the latest report counts.

## Resuming
Every stage is a file, so a film can be resumed from any point. `./lucida status <slug>` reads the folder and prints
which stages are done and the exact next step (`--json` for scripts and agents). In Claude Code, `/lucida films/<slug>`
picks the film up from there. The session reads `READING.md`, `FACTS.md`, `STORYBOARD.md`, the critic reports and the state of
`build/`, and carries on.
