---
name: paper-film
description: Turn a scientific paper (arXiv link, DOI, journal page or local PDF) into a finished explainer film of 5, 10 or 15 minutes, chosen from the paper's complexity. It covers the strongest model reading the paper and building the concept ladder, facts, the script in a professor's voice, comprehension and referee gates, ElevenLabs narration and score, visuals in Manim and the lumen 3D renderer, parallel act builders, captions, QA and delivery. Use it whenever someone gives a paper and asks for a video, film, explainer or "3Blue1Brown-style" treatment, or runs /lucida.
---

# Paper → film (the runbook)

Read `CLAUDE.md` first: the quality bar, the rules and the gotchas. Then work through these stages in order. Each stage
writes files into `films/<slug>/`, so another session or agent can pick up the work at any point. Say in one short line
what you are doing at each stage. Show the user finished things, not a stream of test images.

**Paths.** Run every command from the film folder `films/<slug>/`. `<skills>` means `../../.claude/skills`.

**Tier.** The film is **5, 10 or 15 minutes** long. The paper-reader chooses the tier in stage 1, unless the user gave
a length. Every budget below (words, lines, acts, music cues, gate rounds, referee passes, sync reviewers) comes from
`tiers.json` for that tier. `python3 tools/tiers.py script.json` prints the budget and how the script compares with it.

**Where am I?** `./lucida status <slug>` (from the repo root) lists the stages that are done, judged from the files,
and prints the exact next step. Use it when you start or resume a film; `--json` gives the same for scripts.

## 0. Intake
```sh
scripts/new_film.sh <slug> "<arXiv link | DOI link | journal page | local.pdf>"
```
This writes `films/<slug>/`, with the paper in `sources/`:
- `paper.pdf`
- `paper.tex`, the flattened LaTeX source, for arXiv papers
- `paper.txt`
- page renders and embedded images
- `meta.json`, with the licence verdict

It also writes a draft timeline, so the demo acts render at once.

If the folder already exists because the user ran `./lucida new`, skip the command: the paper is fetched, and
`BRIEF.md` holds what they asked for (length, audience, notes). Pass the brief on to the paper-reader.
- **Licence.** Read it in `meta.json`. It decides whether the paper's figures can be shown. For a non-commercial (NC)
  licence, ask the user before showing figures.
- **Blocked downloads.** For paywalled or Cloudflare-blocked publishers, see the paper-data skill (download by hand, or
  use headed-Chrome Playwright).

## 1. Read the paper with the strongest model
Launch the **`paper-reader`** agent (`.claude/agents/paper-reader.md`; it runs on `fable`, the most capable model).
Give it the film folder and any length or audience the user asked for. If the model is unavailable on this account,
launch it again with `model: "opus"`.

It reads everything: the LaTeX source, every page and figure, and the appendices. It writes:
- **`READING.md`:** the claim, the question, the "aha", the concept ladder, the tier and why, the act plan, the
  signature visuals, the data plan, what the film must not say, and the paper's soft spots.
- **`reading.json`:** the same, for the tools.

It also runs `tools/tiers.py reading.json --apply`, which writes the tier into `script.json`.

Read `READING.md` yourself, critically. Check that the ladder starts where a lay viewer starts, has no missing rung and
ends at the paper's real result. If you disagree, send it back with SendMessage. Then tell the user in one line, for
example: *"Tier: 15 minutes, because the result needs 17 ideas, including 6 the paper assumes; signature visual: …"*.

## 2. FACTS.md (the film-script skill, §1)
Fill `FACTS.md` from `READING.md` and the paper:
- **Every claim** gets a source (`tex L123`, `p4 ¶2`, `Fig. 2`) and a kind.
- **Numbers:** every number and formula that may appear on screen.
- **What the film must not say.**
- **Discrepancies and soft spots:** for the user, never in the film.

Then make a **data plan**: which figures hold real data that can be shown or re-plotted (the paper-data skill), and
which checks you can run yourself to verify the key claims.

## 3. Script (the film-script skill)
1. **Spine.** The single question and the spine come from `READING.md`. Every rung of the ladder gets one or two lines.
2. **Shape:**
   - **open:** a concrete hook
   - **problem**
   - **who:** the team and their institutions, with the title card and a 2.4 s pause
   - **the ladder's acts**
   - **result:** real data on screen
   - **honest limits**
   - **close:** a callback to the opening image
3. **Write `script.json`.** Fill `title`, `tier`, `paper` (title, authors, affiliations, id and date, for the title
   card), `credit`, `voice`, `wpm`, `tail`, `lint_allow`, `keep` and `music`, and the `segments` (`id`, `act`, `text`,
   `say`, `pause`). Acts are lettered A, B, C… in order of appearance. Add `pause: 1.0` at the end of each act.
4. **Check the budget and lint:**
   - `python3 tools/tiers.py script.json` must report the words, lines and acts inside the tier's budget.
   - `python3 <skills>/film-script/scripts/lint_script.py script.json --wpm 138 --target <tier runtime>` must report 0
     FAIL.

## 4. Gates, before a word is voiced
Launch in parallel, as fresh agents:
- **`first-viewer`**, the comprehension gate. It reads only `script.json`, plus `STORYBOARD.src.md` if it exists, or a
  one-line picture note per line in the prompt. It reports where a non-specialist gets lost, and retells the film.
- **`referee`**. It checks every line against the paper's source: OK / OVERCLAIM / WRONG / MISLEADING / UNSUPPORTED,
  with line references and replacements.

Fix, re-lint, and run both again. The tier sets the minimum number of rounds (5 min: 1, 10 min: 2, 15 min: 3). Stop
only when the viewer's retell is correct and the referee passes every line. Conditions the referee insists on go on
screen with `qual()`. Record the corrections at the bottom of `FACTS.md`.

## 5. Voice
```sh
.venv/bin/python voice.py --estimate      # free: a draft timeline for planning
.venv/bin/python voice.py                 # ElevenLabs → voice/, timeline.json, voice/narration.wav
.venv/bin/python asr_check.py             # Scribe diff; fix misheard words with "say" or new wording; voice.py --redo ID
```
- **Quota.** Check it first (`/v1/user/subscription`). The tier's `tts_characters`, plus about 20 % for redos, must be
  available.
- **Runtime.** It must fall inside the tier's `runtime_s`. Tighten ideas if the film is long; never speed up the voice.

## 6. Score (in the background)
Write `script.json["music"]`: the peak line, and section styles for the key lines. Then:
```sh
.venv/bin/python make_music_plan.py && python3 <skills>/film-music/scripts/compose.py music_plan.json   # run_in_background
```
Aim for the tier's number of cues. When the score lands:
- Re-run `make_music_plan.py`, which measures the cues' quiet openings, then `compose.py --layout-only`.
- Scan `audio/music.wav` in 2 s windows for drop-outs: more than 10 dB under the median.
- Recompose a cue with `--redo <id>` if needed.

## 7. Real data (the paper-data skill)
- Extract what the licence allows, into `data/`.
- **Run your own checks** on the data (periods, correlations, ranges, the paper's own formulas evaluated numerically)
  and record them in FACTS.md under "Our checks".
- Remove any claim the data cannot support. If a voiced line has to change, re-voice that line.

## 8. Kit and signature visuals
Extend `kit.py` with the film's own helpers:
- the signature visuals, drawn with lumen plates or Manim
- data loaders and glyphs
- the colour meanings, in its docstring

Smoke-test them in a short preview act (`./render.sh Z -q` with a temporary act). Look at the frames at full
resolution, quietly. Fix artefacts before any builder starts. **kit.py is frozen once builders run.**

## 9. Storyboard
Write `STORYBOARD.src.md`:
- the head: the question, the spine, the colour table, the signature visuals and the rules
- `## Act X` notes: the camera, the key shot, what the act must achieve
- `### X1` directions per line, with «cue words»

Then run `.venv/bin/python tools/make_storyboard.py`. It writes `STORYBOARD.md` with exact word times and must report
no problems. Name the visuals specifically, including data sources and kit helper names.

## 10. Build the acts in parallel
Launch one **`act-builder`** agent per act, **all in a single message**. Each brief says:
- the film folder and the act letter
- the act's window (`python3 -c "import kit; print(kit.ACTS)"`)
- two to four sentences on what the act must achieve
- its key visuals
- the accuracy constraints from FACTS.md that touch it

The agent definition carries the rules and the process.

While they work, write the film's `README.md` and check the score.

## 11. Review every act yourself
- **Sheets and frames.** Run `sheet.py build/actX.mp4 --every 2 build/review_X.jpg 4 --act X`, then Read the sheet.
  Pull full-resolution frames of the key moments.
- **Check:** accuracy against FACTS.md, honesty tags, no invented geometry on data, legibility, the caption band, sync,
  and beauty.
- **Fixes.** Send them to the same builder with SendMessage, with times and words, and re-review after each fix. After
  the first review, broadcast the general lessons to every builder at once.

## 12. Assemble and QA
```sh
.venv/bin/python tools/scan_white.py A B C …                 # 0 flooded frames for every act
./assemble.sh                                                # masters + .srt/.vtt; must print "no conflicts"
rm -rf critic/frames && .venv/bin/python <skills>/film-critic/scripts/critic.py "<Title>.mp4" --script script.json \
    --out critic/ --voice-stem audio/_mix/voice_in_mix.wav --music-stem audio/_mix/music_in_mix.wav \
    --every <tier critic_every_s> --asr scribe
```
- **Critic.** Read every critic sheet (the film-critic skill).
- **Sync pass.** Split the film across the tier's number of **`sync-reviewer`** agents, launched in parallel, each with
  its own span.
- **Fixes.** Fix every real problem, re-render the act, re-assemble and re-run the critic. Only the latest report
  counts. An accepted FAIL, such as a fade-to-black between acts in silence, needs a written reason.
- **Verdict.** Append the **Review** section to `critic/report.md`: SHIP or FIX, the fixes made, what was checked and
  found fine, and what could not be verified.

## 13. Deliver
Tell the user, briefly:
- the files: `<Title> (captioned).mp4` for X and LinkedIn, `<Title>.mp4` with a subtitle track for YouTube, and the
  `.srt` and `.vtt`
- the tier and why, the length, the loudness, the WER and the verdict
- what on screen is real data and what is illustration
- the accuracy corrections the referee forced
- the paper's soft spots (worth raising with the authors)
- what you could not verify: you cannot listen to the voice or the music

Offer a 9:16 reel or a one-minute cut in one line if it fits.
