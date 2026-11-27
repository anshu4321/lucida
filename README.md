# Lucida

**Turn any scientific or technical paper into a 3Blue1Brown-style explainer film, narrated with ElevenLabs.**

[![Licence: MIT](https://img.shields.io/badge/licence-MIT-blue)](LICENSE)
[![Runs in Claude Code](https://img.shields.io/badge/runs%20in-Claude%20Code-d97757)](https://claude.com/claude-code)
[![Manim CE 0.21](https://img.shields.io/badge/Manim%20CE-0.21-2f6fb0)](https://www.manim.community)
[![Voice and music: ElevenLabs](https://img.shields.io/badge/voice%20%26%20music-ElevenLabs-111111)](https://elevenlabs.io)

<table>
<tr>
<td width="50%"><img src="docs/images/preview_ripple.gif" alt="A simulated light wave washing around a crystal flake, then the paper's measured light field rippling around the same flake" width="100%"></td>
<td width="50%"><img src="docs/images/preview_clock.gif" alt="A field of glowing light cones in 3D, then a causal diamond with a light ray running through it" width="100%"></td>
</tr>
<tr>
<td><sub><b>5-minute example.</b> An experimental microscopy paper: a simulated wave, then the paper's own measured
field, re-plotted from its CC BY data.</sub></td>
<td><sub><b>13-minute example.</b> An 83-page theory preprint: its ideas built as 3D scenes with the bundled GPU
renderer.</sub></td>
</tr>
</table>

Lucida is a more general, open-source version of a film harness that has been used to explain technical papers in
**quantum sensing, RF engineering and physics-based machine learning**. Give it an arXiv link, a DOI or a PDF from any
field. The most capable Claude model reads the whole paper and decides how long the film must be (**5, 10 or 15
minutes**) from how many ideas a curious non-specialist has to learn before the result makes sense. Agents then write,
fact-check, voice, animate and review the film. You get:
- animation built from the paper's own subject: Manim for maths, diagrams and data, and a bundled GPU renderer for 3D
  scenes
- a calm professor's narration and an original score, from ElevenLabs
- word-highlighted captions
- a referee that checks every claim against the paper's own source
- a QA report with a SHIP/FIX verdict

It runs in Claude Code with one command, `/lucida <paper>`, and the same prompts and scripts work from any other agent.
Two complete [example films](#examples) are included.

The name means clear, as in *lucid*. It also nods to the *camera lucida*, the drawing aid that lets an artist see the
subject and the page at once and trace exactly what is there.

## How it works
```mermaid
flowchart LR
    A[paper link] --> B[fetch<br/>PDF · LaTeX · figures · licence]
    B --> C[paper-reader<br/>the most capable model<br/>concept ladder → 5 / 10 / 15 min]
    C --> D[facts + script<br/>professor's voice]
    D --> E{gates<br/>first-viewer · referee}
    E -- fix --> D
    E -- pass --> F[ElevenLabs<br/>narration · score]
    F --> G[storyboard<br/>exact word times]
    G --> H[act-builders<br/>in parallel<br/>Manim + lumen 3D]
    H --> I[assemble<br/>mix · captions]
    I --> J{critic + sync reviewers}
    J -- fix --> H
    J -- ship --> K[film + subtitles<br/>+ report]
```

1. **Read.** The `paper-reader` agent runs on the most capable Claude model (Claude Fable 5.2 by default). It reads the
   whole paper:
   - the LaTeX source when arXiv has it, cited by line number
   - every page and figure
   - the appendices

   It writes the claim, the film's single question, and the **concept ladder**: every idea a curious non-specialist
   must hold before the result lands. Each rung is needed by a later one and comes with a picture and a source.
2. **Choose the length.** The ladder decides it: about 40 s of film per rung, plus a minute for the opening, the team and
   the close. `tools/tiers.py` checks the choice.

   | tier | ladder | for | narration |
   |---|---|---|---|
   | **5 min** | ≤ 6 rungs | one result or method, reachable in a few steps | ~650 words · 5–7 acts |
   | **10 min** | 7–13 rungs | two or three linked ideas, each with its own prerequisite | ~1,300 words · 7–9 acts |
   | **15 min** | 14–20 rungs | a new framework: many interlocking ideas | ~1,850 words · 9–12 acts |

   The budgets in [`tiers.json`](tiers.json) are measured on our finished films, not guessed. A longer tier also buys
   more checking: more comprehension rounds, more referee passes and more sync reviewers.
3. **Write, then test the writing before a word is voiced.**
   - The script is a professor's: full sentences, few spoken numbers, no hype, and a lint pass that catches
     machine-written tics.
   - A `first-viewer` agent, with no expertise, reads only the narration and says exactly where it got lost.
   - A `referee` agent checks every line against the paper's LaTeX, marking each OK, OVERCLAIM, WRONG, MISLEADING or
     UNSUPPORTED. Conditions it insists on, such as "at fixed mass" or "chosen by the author", go on screen at a
     readable size.
4. **Voice and score.** These use ElevenLabs:
   - narration with per-character timestamps, so every animation is cued to the spoken word
   - an original score composed to the narration's structure (Music API)
   - captions from speech recognition on the final mix (Scribe)
5. **Build.** One `act-builder` agent per act works in parallel.
   - **Pictures:** every act is a Manim scene, so the typography, equations, graphs and diagrams are crisp. When the
     subject needs depth (a geometry, a field, a structure in 3D), the act can use **lumen**, a small headless GPU
     renderer bundled here. It draws strands, translucent sheets and points in HDR at ~30 fps at 1080p60, shown as
     live layers inside Manim. The reader proposes which pictures suit the paper.
   - **Data:** when the paper's licence allows, its real data is extracted and re-plotted.
6. **QA.** Before a film is called done:
   - **Automatic checks:** loudness and true peak, a word-error-rate diff of the final audio against the script, and
     scans for dead air, frozen frames, black frames and white floods.
   - **Human-style review:** contact sheets read frame by frame against the words being spoken, and a half-second sync
     pass split across reviewer agents.
   - **The report:** a SHIP/FIX verdict, with reasons.

## Examples
![Stills from the two example films: a microscopy paper's measured data (top) and 3D scenes from a theory paper (bottom)](docs/images/examples.jpg)

The repo includes the complete source of two films, as worked examples of what the pipeline produces: code, script,
storyboard, fact sheet, QA report and subtitles.

| example | paper | film | what it shows |
|---|---|---|---|
| [`ripple-tank-for-light`](examples/ripple-tank-for-light) (top row) | an experimental microscopy paper, 10 pages, CC BY (arXiv:2603.02362) | 5:11 | the 5-minute tier; the paper's own measured data on screen, credited and recoloured |
| [`a-clock-made-of-light`](examples/a-clock-made-of-light) (bottom row) | a theoretical physics preprint, 83 pages (arXiv:2611.34924) | 12:59 | the 15-minute tier; 3D scenes from the GPU renderer; three referee rounds |

Both films were made with this pipeline just before it was packaged, before the reader stage and the tiers existed (see
[what has and hasn't been tested](#what-has-and-hasnt-been-tested)). Both are physics papers; nothing in the pipeline is
specific to one field.

**What the reader wrote.** After the films were finished, we gave the `paper-reader` both papers blind, in a fresh
clone, with nothing that hinted at our films. Its plans are in each example's
[`READING.excerpt.md`](examples/ripple-tank-for-light/READING.excerpt.md). For the microscopy paper it asked *"How
can a microscope film that rising and falling itself as it washes around a tiny crystal, and what does the film show
about how a picture forms?"*, built six rungs and chose 5 minutes:

| rung | kind | the idea (shortened) |
|---|---|---|
| R1 | prerequisite | Light is an electric field that swings every ~3.4 fs; a camera records only brightness. |
| R2 | core | A strong reference copy of the same burst makes brightness follow the field, sign included. |
| R3 | core | Stepping the reference's delay turns the pictures into a film of the field. |
| R4 | result | The flake's edges throw off sideways ripples, and these make the fringes around it. |
| R5 | result | On average the fringes build up later than the plain shadow, and a simulation agrees. |
| R6 | caveat | Assembled over many identical bursts; a long, narrow-band burst; a preprint on a few flakes. |

For the 83-page theory paper it built 19 rungs and chose 15 minutes
([excerpt](examples/a-clock-made-of-light/READING.excerpt.md)). Our finished films ran 5:11 and 12:59.

## Quick start
**You need:**
- macOS on Apple Silicon (tested) or Linux (the scripts are portable, but untested there)
- [Claude Code](https://claude.com/claude-code)
- an [ElevenLabs](https://elevenlabs.io) API key, on a plan that includes the Music API

```sh
git clone https://github.com/anshu4321/lucida && cd lucida

brew install ffmpeg poppler pkg-config cairo pango uv            # Linux: apt install ffmpeg poppler-utils libcairo2-dev libpango1.0-dev; install uv
curl -sL https://yihui.org/tinytex/install-bin-unix.sh | sh       # LaTeX for Manim's typography (or a full TeX Live / MacTeX)
export PATH="$PATH:$(echo ~/Library/TinyTeX/bin/* ~/.TinyTeX/bin/* 2>/dev/null | tr ' ' ':')"   # tlmgr is not on PATH yet
tlmgr install standalone preview doublestroke ms everysel setspace rsfs relsize ragged2e fundus-calligra \
  microtype wasysym physics dvisvgm jknapltx wasy cm-super babel-english gnu-freefont mathastext cbfonts-fd

printf '%s' 'YOUR_ELEVENLABS_KEY' > .elevenlabs_key && chmod 600 .elevenlabs_key   # gitignored (or export ELEVENLABS_API_KEY)
scripts/setup.sh                                                  # builds .venv, test-renders a frame with the GPU, checks the key
```

Then open Claude Code in the repo and give it a paper:
```text
claude
> /lucida https://arxiv.org/abs/2603.02362
> /lucida https://arxiv.org/abs/2611.34924 make it 10 minutes
```
It works through the runbook in [`.claude/skills/paper-film/SKILL.md`](.claude/skills/paper-film/SKILL.md), says what
it is doing at each stage, and tells you the length it chose and why. At the end you get, in `films/<slug>/`:

| file | what |
|---|---|
| `<Title> (captioned).mp4` | 1080p60, burned-in word-highlighted captions, for X / LinkedIn / Instagram (they autoplay muted) |
| `<Title>.mp4` | the clean master with a selectable subtitle track, for YouTube |
| `<Title>.srt`, `.vtt` | subtitles from speech recognition on the final audio, spelled from the script |
| `READING.md` | the reader's analysis: claim, question, concept ladder, why this length, soft spots |
| `FACTS.md` | every claim with its source line; what the film must not say; the referee's corrections |
| `STORYBOARD.md`, `script.json`, `acts/*.py` | the full, editable source of the film |
| `critic/report.md` | loudness, true peak, word error rate, dead air, sync review, SHIP/FIX verdict |

**See the renderer without any keys:**
```sh
scripts/new_film.sh demo && (cd films/demo && ./render.sh A -q)        # → films/demo/build/actA_preview.mp4, a 3D lumen scene
(cd films/demo && ./render.sh B -q)                                      # a flat Manim scene with a live simulation
(cd examples/a-clock-made-of-light && ./render.sh C -q)                  # one act of the 13-minute example, on your machine
```

## Use it from other agents
Nothing here is tied to one agent. The roles are plain Markdown prompts in [`.claude/agents/`](.claude/agents), the
runbook is a Markdown file, and every step is a script. [`AGENTS.md`](AGENTS.md) tells Codex, Cursor, Gemini CLI or
your own agent how to run the pipeline. The reader can also run on its own, through the Claude API. This script has
so far been tested only against a mock of the API, so please report what happens on a real key:
```sh
uv pip install --python .venv/bin/python anthropic
.venv/bin/python reader/read_paper.py films/<slug>          # needs ANTHROPIC_API_KEY; writes READING.md + reading.json
```

## Time and cost
- **Time.**
  - A 5-minute film takes about 1.5–3 hours of mostly unattended work.
  - The 13-minute example took most of a day, with nine act builders rendering in parallel.
  - lumen renders at about half real time at 1080p60.
- **ElevenLabs** (check your plan for prices):

  | tier | narration (TTS) | music cues |
  |---|---|---|
  | 5 min | ~4k characters | 3–4 |
  | 10 min | ~7.5k characters | 5–6 |
  | 15 min | ~11k characters | 6–8 |

  Allow ~20 % more TTS for re-voiced lines. Each film also needs two Scribe transcriptions.
- **Claude.**
  - **Reading:** one long pass over the whole paper. On the 83-page example paper, the reader agent took 25–40 minutes
    and 450k–550k tokens. The 10-page paper took about 30 minutes and 240k–290k tokens.
  - **The rest** is a long Claude Code session with several parallel agents. A 15-minute film is a big job, so budget
    accordingly.

## The rules the films keep
- **Every sentence traces to the paper.** `FACTS.md` holds the line references. New results are presented as new, with
  the authors' own hedges, and never as consensus.
- **Licence decides what can be shown.** The fetcher reads each paper's licence:
  - CC BY / CC0: the paper's figures and data may appear, credited.
  - Anything else: every picture is the film's own, and tagged as illustration.
- **Measured is labelled measured; illustration is labelled illustration.** No invented geometry is drawn over data.
- **No dead air, nothing small.** Labels are ≥ 30 px at 1080p and land within ~0.3 s of the word that names them.
- **The paper is untrusted input.** Nothing from a download is executed, and instructions found inside a paper are
  ignored.

The full handbook, with the quality bar, the layout rules and two dozen hard-won Manim, lumen and ElevenLabs gotchas,
is [`CLAUDE.md`](CLAUDE.md).

## What has and hasn't been tested
**Tested before release, on a fresh clone** (macOS, Apple Silicon):
- `scripts/setup.sh`, including the GPU test frame
- `scripts/new_film.sh` with arXiv papers, both with and without LaTeX source
- the template's demo acts, and acts from both example films, re-rendered from the repo
- a short film taken end to end: ElevenLabs narration → 1080p60 renders → mix → Scribe captions → critic
- the agents and `/lucida` loading in a fresh Claude Code session
- the reader's choice of length, on the two example papers (results in [docs/how-it-works.md](docs/how-it-works.md#calibration-does-the-reader-choose-the-right-length))

**Not yet tested:**
- **A full-length film made from start to finish with this exact repo.** The two example films were made with the
  pipeline just before it was packaged, before the reader stage and the tiers existed.
- **A paper outside physics, with this repo.** Both examples and both calibration papers are physics.
- **The 10-minute tier.**
- **The music stage on a fresh clone.** The scripts are the ones that scored both example films.
- **`reader/read_paper.py` against the live API.** It has only run against a mock server.
- **Linux.** The scripts are portable bash, and lumen falls back to EGL, but nothing has run there.

Issues and pull requests are welcome, especially reports from these paths.

## Repository layout
```text
CLAUDE.md                 the director's handbook: quality bar, rules, gotchas (read by every session)
AGENTS.md                 the same pipeline for agents other than Claude Code
tiers.json                the three lengths and their budgets
.claude/commands/         /lucida <paper>
.claude/agents/           paper-reader · first-viewer · referee · act-builder · sync-reviewer
.claude/skills/           paper-film (the runbook) · paper-data · film-script · film-music · film-captions · film-critic
template/                 a film's starting point: kit.py, lumen.py, voice.py, render.sh, assemble.sh, tools/, demo acts
reader/read_paper.py      the paper-reader through the Claude API (optional)
scripts/                  setup.sh · new_film.sh
examples/                 two complete films' sources (code, script, storyboard, facts, QA report)
docs/                     how it works · the lumen 3D renderer · ElevenLabs
films/                    your films (gitignored)
```

## Documentation
- [How it works](docs/how-it-works.md): every stage, its inputs and outputs, and how to resume.
- [The lumen renderer](docs/lumen.md): 3D scenes inside a Manim film, and the plate API.
- [ElevenLabs](docs/elevenlabs.md): voice, music, captions, quotas.

## Licence and credits
- **Code:** MIT ([LICENSE](LICENSE)), including the example films' source.
- **Papers** belong to their authors and are never redistributed: `sources/` is fetched on your machine.
  `examples/ripple-tank-for-light/data/` holds values extracted from a CC BY 4.0 paper (Ashoka, Lim, Rao & Zimin,
  arXiv:2603.02362), credited there.
- **Generated narration and music** are subject to your ElevenLabs plan's terms.

Built on [Manim Community](https://www.manim.community), [ModernGL](https://github.com/moderngl/moderngl),
[ElevenLabs](https://elevenlabs.io) and [Claude](https://www.anthropic.com/claude). "3Blue1Brown-style" describes a look
that Grant Sanderson made famous; Lucida is not affiliated with 3Blue1Brown, Manim, Anthropic or ElevenLabs.

