# STORYBOARD — "A Ripple Tank for Light"

**The film's single question:** a microscope image is the average of a wave that swings back and forth hundreds of
trillions of times a second; what do we learn when we record the wave itself as the image forms?

**Spine:** ripple tank (A1) → light is a wave too fast for cameras (A2) → the pixel averages E², losing sign and timing
(A3) → simulations square too (A4) → the team and their "all-optical ripple tank" (A5, title) → a camera can't tell crest
from trough (B1) → a strong reference adds a cross term 2RE (B2) → sliding the delay traces the oscillation (B3) → the
real setup: a copy of the same pulse meets the image in a 5 µm crystal (B4) → two greens interfere (B5) → the laser's
drift cancels (B6) → the flake, ordinary image (C1) → the field movie (C2) → phase map sharpens edges (C3) → filter out
the straight-through light (D1) → standing waves (D2) → ripples arrive late; FDTD agrees (D3) → pulse width varies,
FDTD doesn't (E1) → not dispersion (E2) → hypothesis + honest caveat (E3) → vector field lines (F1) → ripple tank of
light, callback, credits (F2).

Narrator James (Eleven v4), 311.14 s. `timeline.json` has every word's global time; `python3 words.py B2` prints a
line's words with times. Score: ElevenLabs Music, three cues (`music_plan.json`).

## Rules for every act (read before building)
- **Look.** 3Blue1Brown: black background, Tex (CMU serif) for statements and maths, smooth transforms, things that
  persist and transform rather than cut. Signature visuals: the **ripple tank** (`ripple_tank`, `water_rgba`,
  `SimImage`), the **measured field movies** (`field_frames`, `Flipbook`) and glowing waves. Make them big and beautiful.
- **Colour = meaning** (kit palette): WATER teal = water waves (A1 and the F2 callback only); FPOS blue = field > 0;
  FNEG orange = field < 0 (zero = black, as in the paper's convention: blue positive); IMG crimson = weak imaging pulse
  (beam / packet); SAMP gold = strong sampling pulse = the reference; GREEN = 515 nm light from the crystal AND the
  cross term; INTEN white/grey = brightness, |E|², what a pixel reports; SIM violet = simulation / FDTD; TIMEC magenta =
  arrival-time maps; magma = pulse-width maps; HIST parchment = Zernike, citations. Never reuse a colour for another
  meaning.
- **Captions.** Nothing below y = SAFE_Y (−2.45) while the narrator speaks. Safe area x ∈ [−6.7, 6.7], y ≤ 3.7.
- **Text.** font_size ≥ 34 for labels (≥ 30 px), 40–52 statements, 60+ titles. At most ~3 new things on screen at once.
  No label that merely repeats the narration; keep terms (cross term, standing waves, FDTD), equations, axes, numbers
  and the paper's values. Instrument labels use `ui()`.
- **Sync.** A label or visual lands within ~0.3 s of the word that names it (`W(line, word)`; `self.at(t, anim)` starts
  the animation at t, so start ~0.2 s early for a 0.5 s fade). Key moments must be big and unmistakable.
- **No dead air.** Every line has a picture from its first word: when a line changes the scene, the cross-fade must
  FINISH by the line's first word (start it ~0.6 s before). Nothing static for more than ~5 s while someone speaks.
  Acts start from black (fade in within the first 0.8 s) and end on black (`finish()`).
- **Honesty tags.** Measured maps carry `paper_credit("Fig. 2A, recoloured")` (small, under the image, above SAFE_Y)
  once per shot. Our simulations/schematics carry `illus()`. Earlier science carries `cite(...)` in HIST.
- **Data (kit).** `field_frames("f1C" | "f2A" | "f4A" | "f4B")` → RGBA frames (common scale, paper's labels blacked out
  in the corners: put OUR labels there: delay "0.33 fs" and a 5 µm scale bar via `scale_bar(img, 5, PX_PER_UM[...]*4,
  n_px=img_pixel_width)` — frames are upsampled ×4). Delays: `F1C_T`, `F2A_T`, `F4_T`. `Flipbook(frames, width,
  times=[global times] | loop=(t_start, hold))`, `.track(self)`, `.index_at(t)`. Stills: `seq_rgba(val("f1D"), "gray",
  0.1, 1.07)` (ordinary image), `seq_rgba(val("f1F"), "twilight_shifted", -np.pi, np.pi)` (phase),
  `seq_rgba(val("f1E"), "gray", 0, 7.7)` (FT power), `seq_rgba(val("f3C"), "magma", 100, 1000)` and the same for
  `f3I` (width, COMMON scale), `seq_rgba(val("f3B"), "timec", -45, 45)` (arrival time), `smooth_up()` first for
  smoothness. `img_mob(rgba, width=...)`. `trace_f1B()` = the measured pulse (carrier −10…10 fs, envelope ±500 fs).
  `contour_lines(arr, 0.0, width, center)` = zero-field lines. `flake_mask()`, `mask_outline()`, `flake_glyph()`.
  Fig 4C (the authors' vector-field reconstruction): `data/f4C_0..5.png` (show as-is, credited). Setup rendering:
  `assets/setup_render.png` (Fig 1A, credit "rendering: Ryo Mizuta Graphics, Fig. 1A").
- **Wave sim.** `ripple_tank(nx=480, ny=216)` + `SimImage(sim, water_rgba, width=13.6, t_start, rate=60, prerun=…)`
  (rate = sim units per film second; waves move ~60 cells/s; λ = 30 cells). `sim_field_rgba(sim, scale=0.8)` renders
  the same waves in the field palette. Rate can be a ValueTracker for speed changes (cap at ~4× or rendering slows).
- **Clock-driven updaters must take dt** (`lambda m, dt: ...`), or Manim freezes the frame during waits.
- **Do not edit kit.py** (other acts depend on it). Put act-specific helpers in your act file.
- **Manim gotchas (from earlier films):** `.animate` on a group not in the scene re-adds it on top; `set_opacity` on a
  stroke-only path exposes its fill (fade strokes instead); `Indicate` re-adds the mobject (use `Circumscribe`); a
  `rate_func` passed to `play()` overrides every animation's easing; `remove(VGroup)` skips members added one by one;
  `TransformFromCopy` leaves copies behind. ImageMobjects can't be rotated in 3D.

## Act A — ripple tank, the average, title (0.00 – 69.47)
| line | picture | cues (global s) |
|---|---|---|
| A1 1.20–12.32 | Full-width ripple tank (`ripple_tank(ny=216)`, width 13.6, centred at y≈0.6 so it ends above SAFE_Y), a thin rounded rim around it like a real tank. Straight teal crests roll in from the left and meet the flake-shaped obstacle; prerun so the first fronts reach the obstacle near "bend". Very slow push-in (×1.05 over the line). | tank fades up from black by 1.6 · first fronts touch the obstacle ≈ "bend" 4.56 · diffracted waves overlap behind it by "overlap" 6.40–"behind" 6.96 · at "follow every crest" 10.88–11.60 a small white glow dot rides along one crest (moves at the wave speed) |
| A2 13.02–24.78 | The SAME waves change from water to light: cross-dissolve the tank into the field palette (`sim_field_rgba`) at "light" 13.02 (the obstacle stays); a small key "E > 0 blue · E < 0 orange" top-left. A probe point appears with a little E(t) graph (sinusoid) beside it at "swings back and forth" 16.70–17.66. The oscillation speeds up (rate ValueTracker ×1 → ×4) and the graph's wave compresses as "hundreds of trillions" 18.18–19.66 is said; numbers stack top-right: "λ = 1030 nm", "291 THz", "one cycle ≈ 3.4 fs" (at "times every second" 19.66–20.62). At "camera" 24.14 a camera icon looks at it. | dissolve done by 13.6 · probe+graph 16.7 · speed-up 18.2→20.6 · numbers 19.7–20.8 · camera 24.0 |
| A3 25.48–38.04 | Zoom to ONE pixel: a square pixel (INTEN outline) and, beside it, an axes with the pixel's field E(t) — a pulse: Gaussian envelope × carrier, lobes filled blue/orange (`signed_fill`). At "average of the field squared" 31.08–32.28 the curve transforms into E² (all lobes white/INTEN, above the axis), then its average becomes a flat line and the pixel fills grey ("brightness ∝ ⟨E²⟩" in Tex). At "sign" 34.84 a ghost −E (flipped) maps to the SAME E²; at "timing of its crests" 36.16–36.76 a shifted E (crests moved) also gives the same grey. | pixel+axes by 25.5 · E² 31.1–32.3 · grey pixel 32.5 · flipped −E 34.8 · shifted 36.2 |
| A4 38.74–50.18 | Left: a violet simulation grid (SIM) over the flake outline with a wave on it (tag "simulation"); arrow labelled "|E|²" (≈ "squaring" 42.90) to the right: the ordinary image of the real flake (`seq_rgba(val("f1D"), "gray", 0.1, 1.07)`), a grey picture with the dark flake. "calculate" 47.54: the violet side brightens; "watch" 49.54: a small eye icon (simple almond outline) beside the grey image with a dim "?" — or simply the measured image gets a subtle question mark. Keep it simple and clean. | grid by 39.1 · arrow+|E|² 42.9 · grey image 43.3 · "calculate" 47.5 · "watch" 49.5 |
| A5 50.88–67.92 (+2.4 s pause; act ends 69.47) | Names appear one by one in a row/2×2 (white, Tex, ~40 px): Arjun Ashoka 50.88, Juhwan Lim 52.40, Akshay Rao 53.76, Dmitry Zimin 55.04; affiliations under them in DIM at "Cavendish Laboratory" 56.64 ("Cavendish Laboratory, University of Cambridge") and "ETH Zürich" 58.32. At "records the field itself" 61.84–62.80 the grey flake image (kept from A4, small) TURNS INTO the measured field movie (Flipbook of `field_frames("f1C")` looping, ~0.35 s per frame), the hook. At "all-optical ripple tank" 64.40–65.92 the title "A Ripple Tank for Light" (60+ px) appears, with the paper title in DIM below ("Electric Field Resolved Image Formation in a Widefield Optical Microscope", arXiv:2603.02362, 2026). Hold through the pause; finish() fades at 68.87. | names at their words · affiliations 56.6 / 58.3 · field movie 61.8 · title 64.4 |

## Act B — how a slow camera records a fast wave (69.47 – 151.53)
| line | picture | cues |
|---|---|---|
| B1 71.02–80.38 | A clean "interference bench": left an axes with a weak wave E (white curve, lobes filled blue/orange); right a pixel square + vertical brightness bar (INTEN). At "crest" 72.54 a crest lobe is highlighted (blue), "trough" 73.42 a trough (orange). At "negative field, once squared" 75.02–76.30: both squared, M("(+E)^2 = (-E)^2"); "exactly as bright" 77.42–78.22: two identical brightness bars. | bench up by 71.0 · crest 72.5 · trough 73.4 · squares 75.0–76.3 · equal bars 77.4 |
| B2 81.08–94.68 | A strong reference wave R (SAMP gold, larger amplitude) slides in along the same axes at "reference wave" 82.28. Equation builds at "brightness" 84.96: (R + E)² = R² + 2RE + E², with "2RE" boxed in GREEN at "cross term" 86.12–86.44 and "twice the product" 87.24. Bar meter: a dashed baseline "R² alone"; at "crest now brightens" 90.04–91.08 the bar rises above the baseline (green segment); at "trough darkens" 92.68–93.24 it drops below. | R 82.3 · equation 85.0 · box 86.1 · brighter 90.0 · darker 92.7 |
| B3 95.38–109.14 | The reference slides right (delay τ, a small "τ" counter in fs) and the cross-term value is plotted as a GREEN dot on a "brightness vs delay" axes: as τ sweeps, the dot traces the weak wave's oscillation (sinusoid). At "frames taken at successive delays" 102.90–104.62 small frames (use 6 measured f1C frames, tiny) stack along a τ axis in perspective (like the paper's Fig 1A camera stack); at "trace the oscillation of the field at every pixel" 105.38–108.10 one pixel column through the stack lights up and its values become the MEASURED trace of Fig 1B (`trace_f1B()` carrier, white curve with blue/orange fill), credit "measured, Fig. 1B". | sweep 95.4–101.5 · stack 102.9 · measured trace 105.4 |
| B4 109.84–121.04 | Cross-dissolve to the paper's setup rendering (`assets/setup_render.png`, credit) at "experiment" 110.16 for ~2 s, then to OUR schematic (line-art, kit glyphs): laser → polarizer splits a pulse into a crimson weak copy (up through the sample with the flake, objective O1, two relay lenses, objective O2) and a gold strong copy (through a delay stage `delay_stage`, recombined) → both meet at the thin crystal (`crystal_slab`) in O2's image plane → objective O3 → camera. Wave packets (`packet`) travel along beams. | render 110.2 · schematic 112.0 · "strong copy" 112.8 gold packet · "same laser pulse" 114.1 the split · "meets the image" 116.0 both arrive · "crystal" 117.5 glow · "few micrometres thick" 119.0 label "5 µm BBO" |
| B5 121.74–137.10 | Zoom into the crystal (face-on square): gold pulse floods it → uniform GREEN glow at "green glow" 126.38–126.86 (label "2ω, from the strong pulse"); the crimson image (flake field pattern) overlaps → a second green layer carrying the flake pattern at "carries the image" 132.06–132.62 (label "ω + ω, image × reference"); at "interfere on the camera" 135.02–135.98 the two layers combine into a camera frame showing the field (field palette) and the cross-term equation in GREEN: I ⊃ 2 E_SHG E_SFG ∝ E_image. | flood 126.0 · second green 129–132.6 · camera frame 135.0 |
| B6 137.80–150.68 | Three successive pulses from the laser drawn as envelope + carrier: the carrier's crests slip under the fixed envelope from pulse to pulse (a small phase dial φ spins randomly). Each pulse splits into crimson + gold copies whose carriers slip IDENTICALLY (side by side, in lockstep). At "cancels" 145.84: M("\\phi_{\\rm img} - \\phi_{\\rm ref}") stays constant (random φ struck out). At "no special stabilisation is needed" 147.72–150.12: a summary card: "no CEP-stable laser needed · 100 as · 200 nm". | pulses 137.8 · lockstep 140.6–145 · cancels 145.8 · card 147.7 |

## Act C — the flake, recorded (151.53 – 196.07)
| line | picture | cues |
|---|---|---|
| C1 152.38–165.90 | Title chip "MoTe₂ · molybdenum ditelluride" at "flake" 154.38; a layered-crystal glyph (stacked translucent sheets, slight 3D tilt drawn in 2D) at "layered material" 157.42; small schematic: a beam passing a slab gets dimmer and bends at "absorbs and bends light" 158.78–160.22; at "ordinary image" 162.62–163.30 the real absorption image (Fig 1D, gray, big ~5 units) with 5 µm scale bar, credit; "dark shape" 164.94: the flake outline traced (white, thin) around the dark region. | chip 154.4 · layers 157.4 · beam 158.8 · image 162.6 · outline 164.9 |
| C2 166.60–179.40 | The grey image transforms into the measured field movie (`field_frames("f1C")`, big, ~5.4 units), Flipbook looping one cycle every ~2.4 s, our delay label in the blanked bottom-left ("−1.16 fs" … "2.16 fs", showing the CURRENT frame's delay), scale bar bottom-right, colour key (+ blue / − orange). "swings from positive to negative" 172.00–173.28: a probe circle on a bright region pulses blue→orange with the frames. "weaker and later" 175.37–176.12: a small inset (illus) of two sinusoids — outside the flake (bright) and inside (smaller and shifted) — with the outline of the flake highlighted. | movie 166.6 · probe 172.0 · inset 175.4 |
| C3 180.10–195.22 | A pixel's trace (carrier under envelope) → arrow "Fourier" → a spectrum with one peak at the laser frequency; the peak's phase shown as a clock hand (phasor) at "phase" 184.66; "when the crests arrived" 186.26–187.14: the hand angle ↔ shift of the crests. At "a map of that timing" 188.50–189.14 the phase map (Fig 1F, twilight_shifted, ±π) appears next to the ordinary image (Fig 1D); "outlines the flake's edges far more sharply" 189.86–192.26: Circumscribe the edges on the phase map; cite chip "phase contrast · Zernike, 1942" (HIST) at "sharply" 192.26. | trace→FT 180.1–183.5 · phasor 184.7 · maps 188.5 · edges 189.9 · Zernike 192.3 |

## Act D — ripples, standing waves, late fringes (196.07 – 234.61)
| line | picture | cues |
|---|---|---|
| D1 196.92–208.28 | A measured raw frame (f1C) and its 2D Fourier transform (compute `np.fft.fftshift(np.abs(np.fft.fft2(val('f1C_2'))))`, log, gray/INTEN): bright centre = "slowly varying part". At "filtering out" 196.92 an inverted-Gaussian dark hole opens over the centre; "straight through" 202.20–202.96 label the centre "straight-through light"; at "leaves only the waves scattered sideways" 203.56–205.48 the frame becomes the filtered measured movie (`field_frames("f2A")`, Flipbook) — the boundary ripples. Credit Fig. 2A. | FFT 197.0 · hole 197.5–199.1 · label 202.2 · filtered movie 203.6 |
| D2 208.98–220.10 | Inset (illus): two counter-propagating 1D waves (from left and right) and their sum, a standing wave whose nodes stay fixed (nodes marked as dots) at "ripples from different sides overlap" 208.98–210.90. Then the measured frames at 0 fs and 2.00 fs side by side (f2A_0, f2A_6) at "half a cycle later" 215.30–216.10, with the zero-field lines of frame 0 (`contour_lines(val('f2A_0'),0,…)`, thin white) drawn over BOTH at "pattern itself stays in place" 217.38–218.90: colours swap, lines stay. | inset 209.0 · pair 215.3 · contours 217.4 |
| D3 220.80–233.76 | Schematic (illus): the flake outline; at "main pulse" 225.28 the whole plane flashes at once (uniform glow); ripples (concentric arcs) leave the edges and travel inward/outward, crossing later ("cross the flake" 228.24–228.72). A small time plot: two envelopes, "main pulse" (INTEN) and "fine ripples" (blue/orange striped fill or white dashed) peaking LATER, no numbers on the axis except "time". Then the measured arrival-time map (Fig 3B, `seq_rgba(val("f3B"),"timec",-45,45)`, legend "earlier → later") at "building up later" 223.92–224.80 or right after the schematic; at "standard simulation agrees" 231.28–232.48 a SIM-violet badge "FDTD: same delay" with the FDTD pulse-centre map (f3H, small). | schematic 220.8 · flash 225.3 · arcs 226–229 · map ~229.8 · FDTD 231.3 |

## Act E — the surprise (234.61 – 277.63)
| line | picture | cues |
|---|---|---|
| E1 235.46–246.34 | A pixel trace envelope with a Gaussian fit; a double arrow = width at "width" 236.90. Then two maps side by side on ONE common scale (magma, 100–1000 fs): measured (Fig 3C) at "measurement" 240.70 and FDTD (Fig 3I) at "simulation" 242.58 (almost uniformly dark, i.e. ~240 fs everywhere); one colour bar between/under them with ticks 200…1000 fs; their own scale bars (5 µm, 2 µm). SIM label "n fixed" at "refractive index is held fixed" 243.50–245.22. Credit "Figs 3C, 3I, re-plotted on a common scale". | envelope 235.5 · width 236.9 · measured 240.7 · FDTD 242.6 · n fixed 243.5 |
| E2 247.04–261.44 | Illustration: dispersion stretches a pulse only over long paths — a pulse through a long glass block emerges stretched; the flake is a sliver (µm) and the pulse leaves unchanged ("micrometres in size" 251.72); a narrow spectrum peak at "spectrally narrow" 254.48–255.08. At "the material's electrons respond" 258.16–259.88: a lattice of small electron clouds/dipoles in the flake oscillating. | glass 247.0 · sliver 251.7 · narrow 254.5 · electrons 258.2 |
| E3 262.14–276.78 | Measured standing-wave frame (f2A) behind; dipole arrows in the flake driven by the standing wave keep ringing after the pulse passes, decaying slowly ("takes time to fade" 267.42–268.46), with the outgoing envelope stretched (illus). At "though" 269.53: an honest open-question card: "lost spectrum?" vs "chirp?" with "signal-to-noise" — clear that it is unresolved. | dipoles 262.1–268.5 · question card 269.5–275.6 |

## Act F — field lines, close, credits (277.63 – 311.14)
| line | picture | cues |
|---|---|---|
| F1 278.48–290.40 | The crystal glyph (hexagonal, three-fold) rotates at "rotating the crystal" 278.48–279.28; a double-headed polarisation arrow selects a direction at "direction of oscillation" 281.20–281.84. Two measured component movies (f4A, f4B Flipbooks) side by side at "two recordings" 284.20–284.52; they merge into the authors' vector-field reconstruction (data/f4C_0..5.png flipbook, credited "Fig. 4C") at "moving field lines" 286.08–286.88; Circumscribe/glow along the edge at "flow around the edge" 287.84–289.36. | rotate 278.5 · arrow 281.2 · two movies 284.2 · field lines 286.1 · edge 287.8 |
| F2 291.10–302.14, end card to 311.14 | Callback: the measured standing waves (f2A flipbook) and the opening water ripple tank side by side, then the light one grows: "ripple tank of light" 294.70–295.58. "ground truth" 297.42–297.90: a small violet SIM grid next to it gets a check mark; "new way of looking at materials" 299.62–301.46: the field movie glows. END CARD 302.4–311.14 (no speech): title "A Ripple Tank for Light"; "Arjun Ashoka · Juhwan Lim · Akshay Rao · Dmitry Zimin"; "Cavendish Laboratory, University of Cambridge · ETH Zürich"; "Electric Field Resolved Image Formation in a Widefield Optical Microscope, arXiv:2603.02362 (2026)"; small: "Figures and data from the paper (CC BY 4.0), recoloured · setup rendering: Ryo Mizuta Graphics · narration and music: ElevenLabs · made with Lucida". Fade to black at the end. | callback 291.1 · tank of light 294.7 · ground truth 297.4 · materials 299.6 · end card 302.4 |
