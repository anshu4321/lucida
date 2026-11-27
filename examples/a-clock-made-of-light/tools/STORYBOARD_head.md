# STORYBOARD — "A Clock Made of Light"

**The film's single question:** what does this paper propose, and how could building quantum gravity out of regions
bounded by light keep the sums finite and the number of states finite?

**Spine:** a flash draws a light cone → gravity is the pattern of cones → quantum theory wants many patterns at once →
two troubles (no fixed stage; the standard sum gives infinity) → the causal diamond gives a landmark (its rim) and a
clock (ticks along a ray to the rim) → gravitational waves stretch the beam and can only make the clock read later →
make the stretching uncertain: states; glue diamonds: sums that stay under a ceiling → one small example shows how an
infinity can come from the order of the steps (spiral that closes versus tower that never stops) → limit the clock:
a limited stock of waves fits, so finitely many states (in one space dimension, with no waves: infinitely many) →
black-hole entropy area/4 and Sen's fraction → Einstein's equations when the blur is small → honest status, the AI
acknowledgement → callback to the first flash.

**The "aha" the paper does not spell out in one picture:** the gravitational waves are the very thing that ties the
clock to the contents of the region, so a limit on the clock becomes a limit on what the region can hold.

Narrator James (Eleven v4). `timeline.json` has every word's global time; `python3 words.py C6` prints a line's words
with times. Score: ElevenLabs Music (`music_plan.json`). Facts: `FACTS.md` (read "What the film must NOT say").

## Colour = meaning (one meaning per colour for the whole film)
| colour (kit name) | means |
|---|---|
| BLUE (`WALL_LO`) | light spreading out from the earlier event: a future light cone, the lower wall of a diamond |
| TEAL (`WALL_UP`) | light closing in on the later event: the upper wall |
| GOLD (`RIM`) | the rim (corner S), the landmark, and the clock reading taken at the rim (gauge marker and fill) |
| WHITE (`RAY`) | the one ray the clock is read along, its bead and its ticks; ordinary statements |
| ORANGE (`WAVE`) | gravitational waves: the stretching of a beam, gravitons |
| VIOLET (`GHOST`) | quantum: the little arrows, and ghost copies of a geometry held "at once" |
| CRIMSON (`INF`) | infinity, a pile that never stops, a configuration ruled out, the limit line |
| GREEN (`FIN`) | finite, agreement, a check that passes |
| HIST parchment | earlier science and citations (Goroff & Sagnotti 1986, Bekenstein 1973, Hawking 1975, Sen 2013) |
| DIM grey | notes, honesty tags |

## The look: everything is drawn with light (read this before building)
The pictures are rendered on the GPU by `lumen.py` (additive glowing strands, sheets and points with bloom) and shown
through a **GLPlate**, a live image that fills the picture band. Manim text and maths are drawn on top. This is the
film's identity: cones and diamonds woven from hundreds of rays, a slowly moving camera, light that looks like light.
Plain flat Manim shapes on black are for small diagrams and labels only; anything that can be a glowing object should be.

- **One plate per shot.** `plate = plate3d(draw, cam, mblur=2).track(self)` (3D) or `plate2d(draw).track(self)` (flat:
  world (x, y, 0) = Manim (x, y), for arrows, spirals, towers, curves). Put it on screen with
  `self.add_plate(plate, 1.0)` (it goes to the BOTTOM layer and fades up; text stays on top).
- **A plate's brightness is `plate.alpha_vt`** (0..1; it is written into the image's alpha, so 0 is transparent).
  Never FadeIn / FadeOut / set_opacity a plate and never put one inside a Group you fade: that freezes it. Use
  `self.dim_plate(plate, 0.3)` (behind a card or the title), `self.swap_plates(old, new, run_time=0.8)` (a true
  cross-dissolve between two plates), `self.clear_to(t)` (fades everything, plates included) and `finish()`.
- **Prefer changing the picture INSIDE one plate's `draw(t, st)`**: ramp intensities (`a=ramp(t, t0, t1)`) while the
  camera moves, so one image transforms into the next with no cut. Swap plates only at a real scene change (3D → flat).
  For a split screen use two half plates: `GLPlate(draw, cam, px=(960, 850), width=FRAME_W / 2,
  center=BAND_CENTER + LEFT * FRAME_W / 4, **STAGE3D)` (the camera aspect is fixed for you).
- **`cam(t)` and `draw(t, st)` are pure functions of the global film time t.** Build every motion from
  `ramp(t, t0, t1)` (0 → 1, eased) with t0, t1 taken from word times (`W("C6", "ray")`). No wall clock, no random
  numbers inside draw (seed layouts once, outside). Keep the camera drifting (a few degrees of azimuth per second) so
  no 3D shot is ever static; `orbit(az, el, dist, target, fov)` builds the camera.
- **Labels follow 3D points:** `follow(label, plate, P, offset)` where P is a world point or a function of t;
  `plate.p2m(P)` gives Manim coordinates. Put a label next to the thing, never on top of a bright strand.
- **Honesty tag:** every 3D drawing carries `tag3d()` ("illustration · one dimension of space left out"), top right,
  font 26, from the first second of the shot. Flat diagrams of our own carry `illus()`.
- **Brightness:** intensity 1 is a saturated line; 2.5-3.5 burns to a white core with a coloured halo (use it for the
  rim, the clock ray, beads); sheets use the defaults in `draw_diamond`. Text must stay readable over the plate: keep
  text over dark areas, or give it `backed(mob)`.
- **Speed:** a plate renders at about 30 frames a second at 1080p60. `mblur=2` (3 for fast light) costs that many draws.
- **Caption band:** nothing below y = -2.30 while the narrator speaks. The plate fades out by itself at its bottom edge.
  Safe area for text x in [-6.7, 6.7], y <= 3.7.

### Kit reference (kit.py is FROZEN: do not edit it; act-specific helpers go in your act file)
- Plates and time: `plate3d`, `plate2d`, `GLPlate`, `self.add_plate / swap_plates / dim_plate / clear_to`, `follow`,
  `ramp(t, t0, t1)`, `clamp01`, `lerp`, `orbit`, `dust(st)`.
- Geometry: `Diamond(c, R, eps)` with `.p .q .rim() .cap() .ray(phi, s, which)`; `ring_pts`, `cone_grid`, `P3`.
- Signature objects: `draw_diamond(st, D, t, a, lo, up, rim, caps, gens, beads, beads_up, ...)` (lo/up grow the walls
  from their tips; caps=0 keeps sharp tips, the film's default; caps > 0 slices them off, used only in act E);
  `draw_clock(st, D, phi, s, ticks, a, bead)` (the white ray, even ticks and bead); `draw_diamond_lite` and
  `wall_centres` (walls of many diamonds).
- The floor of cones: `cone_field(st, t, a, mass, ghosts, sway=..., only=...)` (`mass` tips the cones toward a body at
  the origin, `ghosts` blurs them into VIOLET copies, `only` restricts the ghosting to some cones);
  `cone_lean(X, Y, mass)`; `draw_fall(st, frac)` / `fall_track()` (the ball released from rest, falling the way the
  cones lean); `ripple_sway(...)` + `draw_ripple(...)` (a gravitational wave crossing the floor and swaying the cones);
  `draw_floor(st, a)`; `draw_flash(st, t, t0, c, speed)` (the flash and its spreading ring: acts A and I).
- Gravitons: `draw_packets(st, D, arr)` (ORANGE wave packets on a wall; arr = list of (phi, s0, "gentle" | "fine")),
  `packet_pts`, the six fixed `ARRANGEMENTS`, and their 2D twin `packet_card(kinds, tag=...)` = ONE state of a diamond.
  Use these wherever a "pattern", an "arrangement" or a "state" is shown, so it is always the same thing.
- The paper's formulas: `clock_solution(zfun)` → v, z, Xi, u (eq. 3.26-3.27: Xi >= 0, reading = u[-1]);
  `shear_bump(v, amp, v0, w)`; `beam_wall(apex, R, v, u, z, hscale, upto)` (a wall whose height is the clock
  parameter and whose cross-sections are equal-area ellipses); `pair_terms(s, K)` and `li2_unit(theta)` (eq. 4.33).
- Flat glow marks: `g_arrow`, `g_curve`, `g_dot`. 2D widgets: `ClockGauge` (gold marker driven by `.vt`,
  `.limit_line(v)`, `.point_of(v)`), `state_card(k)`, `tray(label, loops)` and `loop_sketch(loops)` (the round-by-round
  sketches of acts B and F), `wavy`, `inf_sign()`, `tag3d()`, `title_block(end_card=False)` (title and end-card
  typography), `qual(text)` (see below), plus the template's `T`, `M`, `note`, `illus`, `cite`, `backed`, `card`,
  `badge`, `check_mark`, `cross_mark`.

## Rules for every act
- **Sync.** A label or visual lands within ~0.3 s of the word that names it (`self.at(W(line, word) - 0.2, ...)`; in a
  plate use the same word time in `ramp`). Key moments are big and unmistakable.
- **No dead air.** Every line has a picture from its first word; a cross-fade FINISHES by the line's first word.
  Nothing static for more than ~5 s while someone speaks. Acts start from black and end on black (`finish()` does the
  end; never call it yourself).
- **Text.** font_size >= 34 for labels, 40-52 statements, 60+ titles; honesty tags 26. At most ~3 new things at once.
  No label that merely repeats the narration: keep terms, formulas, names and the paper's own words.
- **Words the film uses** (so pictures and narration agree): cone, wall, rim, clock, tick, reading, beam, stretching,
  wave, arrow, pattern, state, limit. Never put on screen: "affine", "shear", "Hilbert space", "amplitude", "null",
  "renormalizable", "path integral". Formulas from the paper may appear small, as a quotation, with "eq. (3.27)" etc.
- **Qualifiers are part of the science: make them readable.** Any on-screen condition that limits a claim ("chosen by
  the author", "at fixed mass, all rotations counted", "a sketch, not the paper's proof", "one example, one cone",
  "third order in the strength of gravity", "not recalculated in the paper") uses `qual(text)`: font 34, parchment,
  backed. Only bare equation citations ("eq. (4.30)") may be smaller (fs 28-30, DIM). Check them at phone width.
- **The timeline is frozen.** No wording changes. `W(line, word)` keys follow the SPOKEN spelling: in B7 and F10 the
  names are `gorroff` and `sanyotti`; in I4 the model name is `g`, `p`, `t`, `six`, `astra` and the company `open`, `a`,
  `i`. Run `python3 words.py <line>` before cueing.
- **Check after encoding.** Look at key frames taken from the rendered MP4 (not PNGs from Python), full size and also
  scaled to 480 px wide: thin bright lines and small text must survive H.264 and a phone screen.
- **Accuracy.** Follow FACTS.md. In particular: the paper *argues*/*proposes*; one example on one cone; no claim that
  gravity's infinities are cured; no numbers of states, no "Planck-sized steps"; the black-hole surface is "where
  escaping light hangs in place"; quote the acknowledgement exactly.
