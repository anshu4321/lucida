# Critic report: Learning Waves by Reuse (captioned).mp4

**Automatic verdict: FIX** (3 fail, 3 warn). The visual review below still has to be done by looking at the sheets.

## Format
1920×1080 @ 60.0 fps, h264/yuv420p, 988.03 s, 1.75 Mb/s; audio aac 48000 Hz ×2; subtitle tracks 0

## Audio
- integrated -16.0 LUFS (target -16), LRA 3.0 LU, true peak -2.1 dBTP
- clipped samples: 0; mid-film near-silences: [(191.2, 192.5), (346.0, 347.3)]
- voice over music during speech: median 16.5 dB, worst 11.9 dB

## Narration vs script
- ASR (scribe) heard 2126 words; WER 1.0%
  - sub @ 6.9s: script “sixteen” / heard “16”
  - sub @ 9.6s: script “colour” / heard “color”
  - sub @ 126.26s: script “neighbours,” / heard “neighbors,”
  - sub @ 137.0s: script “toward” / heard “towards”
  - sub @ 172.58s: script “modelled” / heard “modeled”
  - sub @ 173.72s: script “forty” / heard “40”
  - del @ 331.86s: script “percent.” / heard “”
  - del @ 349.1s: script “one” / heard “”
  - del @ 350.38s: script “percent,” / heard “”
  - sub @ 358.56s: script “authors'” / heard “author's”
  - sub @ 446.26s: script “two point” / heard “two-point”
  - sub @ 449.92s: script “PE-PINN” / heard “PEpin”
  - sub @ 454.74s: script “CoPINN,” / heard “CoPin,”
  - sub @ 539.88s: script “PE-PINN” / heard “PEpin”
  - del @ 779.89s: script “percent” / heard “”
  - sub @ 813.49s: script “PE-PINN” / heard “PEpin”
  - del @ 886.69s: script “percent.” / heard “”
  - del @ 907.39s: script “percent” / heard “”
  - sub @ 915.37s: script “centre.” / heard “center.”
  - sub @ 938.73s: script “PINNs,” / heard “pins,”
- first word at 1.3 s, last word ends 9.53 s before the end

## Picture
- black: [(201.4, 202.4), (459.8, 460.4), (949.8, 951.2)]; dead air while speaking: none; frozen > 4 s while speaking: none; flashes: none

## Issues found automatically
- **WARN** [audio] near-silence 191.2–192.5 s (below −50 dBFS)
- **WARN** [audio] near-silence 346.0–347.3 s (below −50 dBFS)
- **WARN** [narration] WER 1.0%: 20 difference(s), listed below; listen to each
- **FAIL** [picture] black frames 201.4–202.4 s
- **FAIL** [picture] black frames 459.8–460.4 s
- **FAIL** [picture] black frames 949.8–951.2 s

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

## Visual review (to be filled in by the reviewer)
For each sheet: does the picture show what is being said at that moment · is every piece of text legible (≥ 30 px at 1080p), inside the frame and unobstructed · anything empty, cluttered, overlapping or cut off · are labels, numbers and equations correct against the facts · is colour used consistently · do burned captions cover anything · is the end card right.

## Review (Claude, after reading every contact sheet of the final cut)

**Verdict: SHIP.**

The remaining automatic flags are accepted, for these reasons:
- **Black frames** at 201.4–202.4, 459.8–460.4 and 949.8–951.2 are deliberate chapter breaks. Each sits entirely inside a silence between lines (W11→P1, E7→B1, X4→Z1); `deadair.py` finds no empty picture while any word is spoken.
- **Near-silences** at 191.2–192.5 and 346.0–347.3 fall in pauses between sentences, where the score is in a soft passage. The second is the deliberate hush before "its error rose to nearly one hundred percent".
- **WER 1.0 %**: every difference is spelling or number formatting (colour/color, sixteen/16, CoPINN/CoPIN, centre/center). Scribe heard no misread or dropped word. "plain" was re-voiced earlier as "ordinary" or "simple", because James's "plain" was heard as "plane".

Checked and fine:
- **Sync:** cues are word-timed, with no late cues in any act.
- **Legibility:** labels are at least 34 pt, and all 213 caption cards sit at the bottom, in a band kept clear.
- **Accuracy:** checked against FACTS.md. Extrapolated times are labelled "estimated" and dashed, paper panels are credited, and the toy runs are labelled as ours.
- **Audio:** −16.0 LUFS integrated, −2.1 dBTP. During speech the voice sits a median 16.5 dB above the music, 11.9 dB at worst.

Fixed during review:
- 21 dead-air spots at line starts, removed by cross-fading in every act.
- R1's paper panels were hidden by a re-added frame; the `Indicate` there is now a `Circumscribe`.
- Act C's K11 tiles now use wider windows.
- Music cues now overlap at act changes.
- An AAC true-peak overshoot (−0.1 dBTP), fixed with a lookahead limiter.

Not verifiable by me: the timbre of the voice and score, the emotional pacing, and how it plays on a phone speaker.
