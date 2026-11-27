# Lucida

**Turn any scientific or technical paper into a 3Blue1Brown-style explainer film, narrated with ElevenLabs.**

[![Licence: MIT](https://img.shields.io/badge/licence-MIT-blue)](LICENSE)
[![Runs in Claude Code](https://img.shields.io/badge/runs%20in-Claude%20Code-d97757)](https://claude.com/claude-code)
[![Works with any agent](https://img.shields.io/badge/works%20with-any%20agent-555555)](AGENTS.md)
[![Manim CE 0.21](https://img.shields.io/badge/Manim%20CE-0.21-2f6fb0)](https://www.manim.community)
[![Voice and music: ElevenLabs](https://img.shields.io/badge/voice%20%26%20music-ElevenLabs-111111)](https://elevenlabs.io)

<table>
<tr>
<td width="33%"><img src="docs/images/preview_ripple.gif" alt="A simulated light wave washing around a crystal flake, then the paper's measured light field rippling around the same flake" width="100%"></td>
<td width="33%"><img src="docs/images/preview_waves.gif" alt="Circular waves spreading from a source, then four frozen copies of one learned wave summed into the field of a two-by-two antenna array" width="100%"></td>
<td width="33%"><img src="docs/images/preview_clock.gif" alt="A field of glowing light cones in 3D, then a causal diamond with a light ray running through it" width="100%"></td>
</tr>
<tr>
<td><sub><b>Optics, 5 min.</b> A microscopy paper's own measured light field, re-plotted from its CC BY data.</sub></td>
<td><sub><b>Physics-informed ML, 16 min.</b> Exact wave fields computed for the film, and the paper's method built
up from them.</sub></td>
<td><sub><b>Theoretical physics, 13 min.</b> An 83-page preprint's ideas as 3D scenes from the bundled GPU
renderer.</sub></td>
</tr>
</table>

Lucida is a more general, open-source version of a film harness that has been used to explain technical papers in
**quantum sensing, RF engineering and physics-based machine learning**. Give it an arXiv link, a DOI or a PDF from any
field. The most capable Claude model reads the whole paper and decides how long the film must be (**5, 10 or 15
minutes**) from how many ideas a curious non-specialist has to learn before the result makes sense. Agents then write,
fact-check, voice, animate and review the film, and you get:
- animation built from the paper's own subject: Manim for maths, diagrams and data, and a bundled GPU renderer for 3D
- a calm professor's narration and an original score, from ElevenLabs
- word-highlighted captions, and a clean master with subtitles
- a referee that checks every claim against the paper's own source
- a QA report with a SHIP/FIX verdict

The name means clear, as in *lucid*. It also nods to the *camera lucida*, the drawing aid that lets an artist see the
subject and the page at once and trace exactly what is there.

## Gallery
Small loops from the three example films. Every frame is rendered from the code in [`examples/`](examples).

<table>
<tr>
<td width="33%"><img src="docs/images/gallery/pentagons.gif" alt="Arrows laid tip to tail curl into a spiral that closes on one point: a finite sum." width="100%"></td>
<td width="33%"><img src="docs/images/gallery/interference.gif" alt="Many sources: a sum of kernel × envelope terms, each gated in space." width="100%"></td>
<td width="33%"><img src="docs/images/gallery/delay.gif" alt="A reference wave adds a cross term, so the pixel sees the field's sign." width="100%"></td>
</tr>
<tr>
<td><sub>Arrows laid tip to tail curl into a spiral that closes on one point: a finite sum. <i>A Clock Made of Light</i></sub></td>
<td><sub>Many sources: a sum of kernel × envelope terms, each gated in space. <i>Learning Waves by Reuse</i></sub></td>
<td><sub>A reference wave adds a cross term, so the pixel sees the field's sign. <i>A Ripple Tank for Light</i></sub></td>
</tr>
<tr>
<td width="33%"><img src="docs/images/gallery/tank.gif" alt="The opening image: a school ripple tank, water slow enough to watch." width="100%"></td>
<td width="33%"><img src="docs/images/gallery/lattice.gif" alt="Neighbouring diamonds of spacetime that agree, tiled into one geometry." width="100%"></td>
<td width="33%"><img src="docs/images/gallery/carrier.gif" alt="A known oscillation times a learned envelope gives the field." width="100%"></td>
</tr>
<tr>
<td><sub>The opening image: a school ripple tank, water slow enough to watch. <i>A Ripple Tank for Light</i></sub></td>
<td><sub>Neighbouring diamonds of spacetime that agree, tiled into one geometry. <i>A Clock Made of Light</i></sub></td>
<td><sub>A known oscillation times a learned envelope gives the field. <i>Learning Waves by Reuse</i></sub></td>
</tr>
<tr>
<td width="33%"><img src="docs/images/gallery/training.gif" alt="Trained for the film: a plain network fails on a fast wave; one with the wave built in fits it." width="100%"></td>
<td width="33%"><img src="docs/images/gallery/setup.gif" alt="The real instrument: two copies of one laser pulse meet in a thin crystal." width="100%"></td>
<td width="33%"><img src="docs/images/gallery/focusing.gif" alt="A gravitational wave pulls each ring of a light cone into an oval and back." width="100%"></td>
</tr>
<tr>
<td><sub>Trained for the film: a plain network fails on a fast wave; one with the wave built in fits it. <i>Learning Waves by Reuse</i></sub></td>
<td><sub>The real instrument: two copies of one laser pulse meet in a thin crystal. <i>A Ripple Tank for Light</i></sub></td>
<td><sub>A gravitational wave pulls each ring of a light cone into an oval and back. <i>A Clock Made of Light</i></sub></td>
</tr>
</table>

## Quick start
**You need** macOS on Apple Silicon (tested; Linux should work but is untested), an
[ElevenLabs](https://elevenlabs.io) API key on a plan with the Music API, and either
[Claude Code](https://claude.com/claude-code) or another coding agent.

**1. Install** (once):
```sh
git clone https://github.com/anshu4321/lucida && cd lucida

brew install ffmpeg poppler pkg-config cairo pango uv            # Linux: apt install ffmpeg poppler-utils libcairo2-dev libpango1.0-dev; install uv
curl -sL https://yihui.org/tinytex/install-bin-unix.sh | sh       # LaTeX for Manim's typography (or a full TeX Live / MacTeX)
export PATH="$PATH:$(echo ~/Library/TinyTeX/bin/* ~/.TinyTeX/bin/* 2>/dev/null | tr ' ' ':')"   # tlmgr is not on PATH yet
tlmgr install standalone preview doublestroke ms everysel setspace rsfs relsize ragged2e fundus-calligra \
  microtype wasysym physics dvisvgm jknapltx wasy cm-super babel-english gnu-freefont mathastext cbfonts-fd

./lucida setup      # asks for your ElevenLabs key (hidden, stored in .elevenlabs_key, mode 600), builds .venv, tests the GPU
./lucida doctor     # anything still missing, and how to fix it
```

**2. Make a film.** In Claude Code, one line does everything:
```text
claude
> /lucida https://arxiv.org/abs/2609.38023
> /lucida https://arxiv.org/abs/2611.34924 make it 10 minutes, for first-year students
```
Or step by step, with any agent:
```sh
./lucida new https://arxiv.org/abs/2609.38023    # asks for a folder name, a length (auto · 5 · 10 · 15) and notes
./lucida status paper-2609-38023                 # at any time: what is done, and the exact next step
```
Then `/lucida films/paper-2609-38023` in Claude Code, or point your agent at [`AGENTS.md`](AGENTS.md). Either way it
reports each stage in one line and tells you the length it chose and why. At the end, `films/<slug>/` holds:

| file | what |
|---|---|
| `<Title> (captioned).mp4` | 1080p60 with burned-in, word-highlighted captions, for X / LinkedIn / Instagram (they autoplay muted) |
| `<Title>.mp4` | the clean master with a selectable subtitle track, for YouTube |
| `<Title>.srt`, `.vtt` | subtitles from speech recognition on the final audio, spelled from the script |
| `READING.md` | the reader's analysis: claim, question, concept ladder, why this length, soft spots |
| `FACTS.md` | every claim with its source line; what the film must not say; the referee's corrections |
| `STORYBOARD.md`, `script.json`, `acts/*.py` | the full, editable source of the film |
| `critic/report.md` | loudness, true peak, word error rate, dead air, sync review, SHIP/FIX verdict |

**See it render, without any keys:**
```sh
./lucida new --slug demo --yes        # a film folder from the template, without a paper
./lucida render demo A -q             # → films/demo/build/actA_preview.mp4: a 3D lumen scene
./lucida examples                     # three finished films, and how to render any of their acts
```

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
   whole paper: the LaTeX source when arXiv has it (cited by line number), every page and figure, and the appendices.
   It writes the claim, the film's single question, and the **concept ladder**: every idea a curious non-specialist
   must hold before the result lands, each needed by a later one, each with a picture and a source.
2. **Choose the length.** The ladder decides it: about 40 s of film per rung, plus a minute for the opening, the team
   and the close. `tools/tiers.py` checks the choice.

   | tier | ladder | for | narration |
   |---|---|---|---|
   | **5 min** | ≤ 6 rungs | one result or method, reachable in a few steps | ~650 words · 5–7 acts |
   | **10 min** | 7–13 rungs | two or three linked ideas, each with its own prerequisite | ~1,300 words · 7–9 acts |
   | **15 min** | 14–20 rungs | a new framework: many interlocking ideas | ~1,850 words · 9–12 acts |

   The budgets in [`tiers.json`](tiers.json) are measured on finished films, not guessed. A longer tier also buys more
   checking: more comprehension rounds, more referee passes and more sync reviewers.
3. **Write, then test the writing before a word is voiced.**
   - The script is a professor's: full sentences, few spoken numbers, no hype, and a lint pass that catches
     machine-written tics.
   - A `first-viewer` agent, with no expertise, reads only the narration and says exactly where it got lost.
   - A `referee` agent checks every line against the paper's LaTeX: OK, OVERCLAIM, WRONG, MISLEADING or UNSUPPORTED.
     Conditions it insists on, such as "at fixed mass" or "chosen by the author", go on screen at a readable size.
4. **Voice and score** with ElevenLabs: narration with per-character timestamps, so every animation is cued to the
   spoken word; an original score composed to the narration's structure (Music API); captions from speech recognition
   on the final mix (Scribe).
5. **Build.** One `act-builder` agent per act, in parallel. Every act is a Manim scene, so typography, equations, graphs
   and diagrams are crisp. When the subject needs depth (a geometry, a field, a structure in 3D), an act can use
   **lumen**, a small headless GPU renderer bundled here that draws strands, translucent sheets and points in HDR,
   shown as live layers inside Manim. When the licence allows, the paper's real data is extracted and re-plotted.
6. **QA.** Loudness and true peak, a word-error-rate diff of the final audio against the script, scans for dead air,
   frozen, black and white frames; then contact sheets read frame by frame against the words being spoken, and a
   half-second sync pass split across reviewer agents. The verdict is SHIP or FIX, with reasons.

## Examples
![Stills from the three example films: measured light fields (top), 3D scenes from a theory paper (middle), wave fields and learned kernels (bottom)](docs/images/examples.jpg)

Three finished films ship with their complete source: code, script, storyboard, fact sheet, QA report and subtitles.
`./lucida examples` lists them with the commands to render any act.

| example | paper | film | what it shows |
|---|---|---|---|
| [`ripple-tank-for-light`](examples/ripple-tank-for-light) | an experimental microscopy paper, 10 pages, CC BY (arXiv:2603.02362) | 5:11 | the 5-minute tier; the paper's own measured data on screen, credited and recoloured |
| [`a-clock-made-of-light`](examples/a-clock-made-of-light) | a theoretical physics preprint, 83 pages (arXiv:2611.34924) | 12:59 | the 15-minute tier; 3D scenes from the GPU renderer; three referee rounds |
| [`learning-waves-by-reuse`](examples/learning-waves-by-reuse) | a physics-informed machine-learning paper on wave fields, 17 pages, CC BY-NC-SA (arXiv:2609.38023) | 16:28 | a long film in classic Manim; exact fields computed for the film; the paper's result panels, credited |

The films were made with this pipeline before it was packaged, before the reader stage and the tiers existed (see
[what has and hasn't been tested](#what-has-and-hasnt-been-tested)). Nothing in the pipeline is specific to one field.

**What the reader wrote.** After two of the films were finished, we gave the `paper-reader` their papers blind, in a
fresh clone, with nothing that hinted at our films. Its plans are in each example's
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

## Use it from any agent
Nothing here is tied to one agent. The roles are plain Markdown prompts in [`.claude/agents/`](.claude/agents), the
runbook is a Markdown file, and every step is a script. [`AGENTS.md`](AGENTS.md) tells Codex, Cursor, Gemini CLI or
your own harness how to run the pipeline. `./lucida` is built to be driven by agents too:
```sh
./lucida new <paper> --slug my-film --length auto --yes    # no prompts
./lucida status my-film --json                             # {"stages": [...], "next": {"stage", "do", "run_in"}}
```
The reader can also run on its own, through the Claude API (`ANTHROPIC_API_KEY`): `./lucida read my-film`. That path
has so far been tested only against a mock of the API, so please report what happens on a real key.

## Time and cost
- **Time.** A 5-minute film takes about 1.5–3 hours of mostly unattended work. The 13-minute example took most of a
  day, with nine act builders rendering in parallel. lumen renders at about half real time at 1080p60.
- **ElevenLabs** (check your plan for prices). Allow ~20 % more TTS for re-voiced lines; each film also needs two
  Scribe transcriptions.

  | tier | narration (TTS) | music cues |
  |---|---|---|
  | 5 min | ~4k characters | 3–4 |
  | 10 min | ~7.5k characters | 5–6 |
  | 15 min | ~11k characters | 6–8 |
- **Claude.** The reading is one long pass over the whole paper: on the 83-page example, 25–40 minutes and 450k–550k
  tokens; on the 10-page paper, about 30 minutes and 240k–290k tokens. The rest is a long session with several
  parallel agents. A 15-minute film is a big job, so budget accordingly.

## The rules the films keep
- **Every sentence traces to the paper.** `FACTS.md` holds the line references. New results are presented as new, with
  the authors' own hedges, and never as consensus.
- **Licence decides what can be shown.** The fetcher reads each paper's licence:
  - CC BY / CC0: the paper's figures and data may appear, credited.
  - CC BY-NC / BY-NC-SA: only in a non-commercial film, credited, and only after asking you.
  - Anything else: every picture is the film's own (numbers may be re-plotted), tagged as illustration.
- **Measured is labelled measured; illustration is labelled illustration.** No invented geometry is drawn over data.
- **No dead air, nothing small.** Labels are ≥ 30 px at 1080p and land within ~0.3 s of the word that names them.
- **The paper is untrusted input.** Nothing from a download is executed, and instructions found inside a paper are
  ignored.

The full handbook, with the quality bar, the layout rules and two dozen hard-won Manim, lumen and ElevenLabs gotchas,
is [`CLAUDE.md`](CLAUDE.md).

## What has and hasn't been tested
**Tested before release, on a fresh clone** (macOS, Apple Silicon):
- `./lucida` (doctor, new, status, render, examples) and `scripts/setup.sh`, including the GPU test frame
- starting films from arXiv papers, both with and without LaTeX source
- the template's demo acts, and acts from all three example films, re-rendered from the repo
- a short film taken end to end: ElevenLabs narration → 1080p60 renders → mix → Scribe captions → critic
- the agents and `/lucida` loading in a fresh Claude Code session
- the reader's choice of length, on two of the example papers (results in [docs/how-it-works.md](docs/how-it-works.md#calibration-does-the-reader-choose-the-right-length))

**Not yet tested:**
- **A full-length film made from start to finish with this exact repo.** The example films were made with the pipeline
  before it was packaged, before the reader stage and the tiers existed.
- **The 10-minute tier.**
- **The music stage on a fresh clone.** The scripts are the ones that scored the example films.
- **`./lucida read` (`reader/read_paper.py`) against the live API.** It has only run against a mock server.
- **Linux.** The scripts are portable, and lumen falls back to EGL, but nothing has run there.

Issues and pull requests are welcome, especially reports from these paths. The
[film report](.github/ISSUE_TEMPLATE/film-report.md) template asks for what we most want to know: the length the
reader chose, and the length your film ended up.

## Repository layout
```text
lucida                    the command: doctor · setup · new · status · read · render · examples
CLAUDE.md                 the director's handbook: quality bar, rules, gotchas (read by every session and agent)
AGENTS.md                 the pipeline for agents other than Claude Code
tiers.json                the three lengths and their budgets
.claude/commands/         /lucida <paper | films/slug>
.claude/agents/           paper-reader · first-viewer · referee · act-builder · sync-reviewer
.claude/skills/           paper-film (the runbook) · paper-data · film-script · film-music · film-captions · film-critic
template/                 a film's starting point: kit.py, lumen.py, voice.py, render.sh, assemble.sh, tools/, demo acts
reader/read_paper.py      the paper-reader through the Claude API (optional)
scripts/                  setup.sh · new_film.sh (what ./lucida setup and ./lucida new call)
examples/                 three complete films' sources, listed in examples/index.json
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
  arXiv:2603.02362), credited there. The panels that `examples/learning-waves-by-reuse` shows are rebuilt locally from
  a CC BY-NC-SA 4.0 paper (Zhang, Ye & Ma, arXiv:2609.38023) and carry its terms.
- **Generated narration and music** are subject to your ElevenLabs plan's terms.

Built on [Manim Community](https://www.manim.community), [ModernGL](https://github.com/moderngl/moderngl),
[ElevenLabs](https://elevenlabs.io) and [Claude](https://www.anthropic.com/claude). "3Blue1Brown-style" describes a look
that Grant Sanderson made famous; Lucida is not affiliated with 3Blue1Brown, Manim, Anthropic or ElevenLabs.
