# STORYBOARD — "<film title>"

**The film's single question:** <one sentence from READING.md: what the viewer will understand by the end>

**Spine:** <the concept ladder from READING.md, rung by rung, each needed by the next; the callback at the end>

**Tier:** <5 | 10 | 15> minutes (tools/tiers.py script.json). Narrator <voice> (Eleven v4). `timeline.json` has every
word's global time; `python3 words.py B2` prints a line's words with times. Score: ElevenLabs Music (`music_plan.json`).

This file is the SOURCE. `tools/make_storyboard.py` turns it into STORYBOARD.md with the exact time of every «cue word».

## Colour = meaning (one meaning per colour for the whole film)
| colour (kit) | means |
|---|---|
| TEAL | <…> |
| GOLD | <…> |
| WHITE | <…> |
| VIOLET | <simulation / model / possibilities> |
| CRIMSON | <failure, infinity, ruled out> |
| GREEN | <agreement, a check that passes> |
| HIST parchment | earlier science, citations |
| DIM | notes and honesty tags |

## Signature visuals
<one to three recurring images built from the paper's own subject (READING.md), and which helper in kit.py draws each>

## Rules for every act (read before building)
- **Look.** Black background; Tex (CMU serif) for statements and maths; light (lumen plates) for anything that should
  glow, move in 3D or feel physical. Things persist and transform rather than cut. One idea per shot, big.
- **Captions.** Nothing below y = −2.30 while the narrator speaks. Safe area x ∈ [−6.7, 6.7], y ≤ 3.7.
- **Text.** font_size ≥ 34 for labels, 40–52 statements, 60+ titles. At most ~3 new things on screen at once.
  No label that merely repeats the narration; keep terms, equations, axes, numbers and the paper's values.
- **Sync.** A label or visual lands within ~0.3 s of the word that names it. Key moments must be big and unmistakable.
- **No dead air.** Every line has a picture from its first word. Nothing static for more than ~5 s while someone speaks.
  Acts start from black and end on black (`finish()`, automatic).
- **Honesty.** 3D drawings carry `tag3d(...)`; flat sketches `illus()`; the paper's data `credit("Fig. 2A, recoloured")`;
  earlier science `cite(...)`; referee conditions `qual(...)`. Never draw invented geometry over data.
- **Do not edit kit.py** once builders run. Act-specific helpers go in the act file.

## Act A
<the act's camera, its signature shot, and what it must achieve for the viewer>

### A1
<what is on screen and how it moves. Mark cue words from the line like this:> the sheet of light fades up from black on
«open»; a ray crosses it on «real»; the label follows the bead.

### A2
<the title card lands at the end of this line: title_block() over the dimmed plate>

## Act B
<…>

### B1
<…>
