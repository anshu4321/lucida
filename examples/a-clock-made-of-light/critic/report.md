# Critic report: A Clock Made of Light.mp4

**Automatic verdict: FIX** (4 fail, 1 warn). The visual review below still has to be done by looking at the sheets.

## Format
1920×1080 @ 60.0 fps, h264/yuv420p, 779.72 s, 2.14 Mb/s; audio aac 48000 Hz ×2; subtitle tracks 1

## Audio
- integrated -16.0 LUFS (target -16), LRA 3.0 LU, true peak -2.3 dBTP
- clipped samples: 0; mid-film near-silences: none
- voice over music during speech: median 15.3 dB, worst 13.0 dB

## Narration vs script
- ASR (scribe) heard 1775 words; WER 0.3%
  - sub @ 152.72s: script “nineteen eighties” / heard “1980s”
  - sub @ 635.13s: script “one quarter” / heard “one-quarter”
  - sub @ 677.57s: script “Ashoke” / heard “Ashok”
  - sub @ 705.77s: script “neighbouring” / heard “neighboring”
- first word at 1.34 s, last word ends 10.37 s before the end

## Picture
- black: [(162.2, 162.8), (301.2, 301.6), (524.8, 525.2)]; dead air while speaking: [(169.4, 170.6)]; frozen > 4 s while speaking: none; flashes: none

## Issues found automatically
- **WARN** [narration] WER 0.3%: 4 difference(s), listed below; listen to each
- **FAIL** [picture] black frames 162.2–162.8 s
- **FAIL** [picture] black frames 301.2–301.6 s
- **FAIL** [picture] black frames 524.8–525.2 s
- **FAIL** [picture] near-empty picture while the narrator speaks, 169.4–170.6 s (dead air)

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
- critic/sheet_16.jpg
- critic/sheet_17.jpg
- critic/sheet_18.jpg
- critic/sheet_19.jpg
- critic/sheet_20.jpg
- critic/sheet_21.jpg
- critic/sheet_22.jpg

## Visual review (to be filled in by the reviewer)
For each sheet: does the picture show what is being said at that moment · is every piece of text legible (≥ 30 px at 1080p), inside the frame and unobstructed · anything empty, cluttered, overlapping or cut off · are labels, numbers and equations correct against the facts · is colour used consistently · do burned captions cover anything · is the end card right.

## Review (director, 26 Nov 2026, final cut)

**Verdict: SHIP.**

Accepted automatic FAILs, with reasons:
- Black frames 162.2–162.8, 301.2–301.6, 524.8–525.2 s: the fade-to-black chapter breaks between acts B/C, D/E and
  F/G, all in silence (previous word ends ≥ 0.6 s before, next begins ≥ 0.3 s after).
- "Near-empty" 169.4–170.6 s (C1, "…instead a single region…"): the "all of space at one moment" grid is dissolving
  while the diamond's outline gathers out of fine rays; low ink by design, and the act-level dead-air check
  (`deadair.py --min 0.02`) passes it. Not empty to the eye.
- WER 0.3 %: "1980s" vs "nineteen eighties", "one-quarter", "Ashok"/"neighboring" spellings. No misheard word.

What was checked:
- Every act reviewed at 2 s and at full resolution, fixed and re-reviewed; white-flood scan 0 on all nine acts.
- Half-second sync pass over the whole film by three independent reviewers (0–270, 270–540, 540–780 s); all REAL
  findings fixed and verified in re-renders (G3 labels and visible costs, G4 distinct states, C5 clock beat,
  D4 equal rims, E6 fixed start/end + cap inset, F6/F9 dials by true angle, H/I still holds, clips and collisions).
- Captions: 166 cards, no conflicts with on-screen text; burned version checked at multiple points.
- Accuracy: narration passed three referee passes against the paper's TeX; on-screen qualifiers at readable size;
  the acknowledgement quote is verbatim.

Not verifiable by me: the timbre and emotional pacing of the voice and score, and how the mix plays on a phone speaker.
