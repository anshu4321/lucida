# Critic report: A Ripple Tank for Light.mp4

**Automatic verdict: FIX** (4 fail, 1 warn). The visual review below still has to be done by looking at the sheets.

## Format
1920×1080 @ 60.0 fps, h264/yuv420p, 311.18 s, 1.7 Mb/s; audio aac 48000 Hz ×2; subtitle tracks 1

## Audio
- integrated -16.0 LUFS (target -16), LRA 3.5 LU, true peak -2.4 dBTP
- clipped samples: 0; mid-film near-silences: none
- voice over music during speech: median 16.0 dB, worst 13.7 dB

## Narration vs script
- ASR (scribe) heard 660 words; WER 1.2%
  - sub @ 52.48s: script “Juhwan” / heard “Joo Hwan”
  - sub @ 59.02s: script “Zürich,” / heard “Zurich”
  - sub @ 119.2s: script “micrometres” / heard “micrometers”
  - sub @ 131.36s: script “colour” / heard “color”
  - sub @ 148.52s: script “stabilisation” / heard “stabilization”
  - sub @ 251.66s: script “micrometres” / heard “micrometers”
  - sub @ 265.34s: script “polarisation” / heard “polarization”
- first word at 1.3 s, last word ends 9.54 s before the end

## Picture
- black: [(69.4, 70.0), (151.4, 151.8), (234.4, 234.8), (277.4, 277.8)]; dead air while speaking: none; frozen > 4 s while speaking: none; flashes: none

## Issues found automatically
- **WARN** [narration] WER 1.2%: 7 difference(s), listed below; listen to each
- **FAIL** [picture] black frames 69.4–70.0 s
- **FAIL** [picture] black frames 151.4–151.8 s
- **FAIL** [picture] black frames 234.4–234.8 s
- **FAIL** [picture] black frames 277.4–277.8 s

## Contact sheets for the visual review (open every one)
- critic/sheet_01.jpg
- critic/sheet_02.jpg
- critic/sheet_03.jpg
- critic/sheet_04.jpg
- critic/sheet_05.jpg
- critic/sheet_06.jpg
- critic/sheet_07.jpg
- critic/sheet_08.jpg
- critic/sheet_09.jpg
- critic/sheet_10.jpg
- critic/sheet_11.jpg
- critic/sheet_12.jpg
- critic/sheet_13.jpg
- critic/sheet_14.jpg
- critic/sheet_15.jpg

## Visual review (to be filled in by the reviewer)
For each sheet: does the picture show what is being said at that moment · is every piece of text legible (≥ 30 px at 1080p), inside the frame and unobstructed · anything empty, cluttered, overlapping or cut off · are labels, numbers and equations correct against the facts · is colour used consistently · do burned captions cover anything · is the end card right.

## Review (visual + sync pass, 26 Oct 2026)

**Verdict: SHIP.**

Accepted automatic FAILs:
- Black frames at 69.4–70.0, 151.4–151.8, 234.4–234.8 and 277.4–277.8 s are deliberate fade-through-black chapter breaks
  between acts. Each falls in the silence between two narration lines (A5→B1, B6→C1, D3→E1, E3→F1). No black or
  near-empty frame occurs while the narrator speaks: the dead-air scan after the B5 fix reports none.

Fixed during review:
- B5 (122.0–123.2 s) dead air: the crystal face is now lit from the first word.
- F1 edge annotation: the hand-placed line over Fig 4C was replaced by a neutral panel halo, so no invented geometry
  is drawn over the authors' data.
- F2 (291–302 s) layout: everything now sits above the caption band. All 69 caption cards are at the bottom with no
  conflicts (captions/placement.json).
- F2 water tank: the fine vertical comb (Laplacian of an upsampled grid) is fixed in kit.water_rgba.

Checked and fine:
- **Sync:** the half-second pass over the whole captioned film (critic/sync/sync_01–11.jpg). Every label and key
  visual lands on or within ~0.4 s of its word.
- **Legibility:** labels ≥ 34 px at 1080p, inside the safe area, no overlaps. Credits are smaller by design.
- **Accuracy:** every on-screen number, unit and equation matches FACTS.md. Measured panels carry "measured" and
  "Fig. X, recoloured" credits; schematics and simulations carry "illustration" or "schematic". The authors'
  hypothesis is labelled as theirs, with the SNR caveat.
- **Audio:** −16.0 LUFS, −2.4 dBTP, no clipping. Voice sits 16 dB over the music (worst 13.7 dB).
- **Narration:** Scribe WER 1.2%; all differences are US/UK spellings and the phonetic "Joo-hwan".

Not verifiable by me: the timbre of James's voice and of the score, the emotional pacing, how the end-card music
fade feels, playback on phone speakers, and whether the author is happy with the recolouring of his figures
(blue = positive is kept, as in the paper).
