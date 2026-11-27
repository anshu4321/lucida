#!/usr/bin/env python3
"""Generate STORYBOARD.md from tools/STORYBOARD_head.md, the per-line directions below and timeline.json.
In a direction, «word» marks a spoken cue word of that line; it is printed with its exact global time (first occurrence;
«word#2» = second occurrence).   .venv/bin/python tools/make_storyboard.py"""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TL = json.loads((ROOT / "timeline.json").read_text())
LINES = {l["id"]: l for l in TL["lines"]}
import kit

ACT_NOTES = {
 "A": """One 3D plate for the whole act; the camera never stops. It starts looking down on the floor (elevation ~38°), drops
to ~14° as the cone rises, then pulls back and up over the floor of small cones. The title card sits over the last shot.
**What this act must achieve:** the viewer sees WHY a spreading ring becomes a cone, and that leaning cones mean falling.""",
 "B": """Flat plates and small Manim diagrams, except B3–B5, which stand the cones on the grid (3D). Arrows are always
VIOLET glowing arrows (`g_arrow` on a flat plate). **What this act must achieve:** an arrow belongs to one way something
could happen; scattered arrows cancel, aligned arrows give a long total, and the length of the total is the chance. Then:
gravity's "ways" are whole patterns of cones (no fixed stage), and the standard round-by-round sum gives infinity.""",
 "C": """One 3D plate. This is the first full look at the signature object, so make it beautiful: build the diamond out of
light in front of the viewer, slow orbit, beads of light climbing the walls once it is complete. The gauge sits at the
right (x ≈ 5.6). **What this act must achieve:** diamond = region between two cones; rim = landmark; clock = number of
evenly spaced ticks along one ray from the bottom to the rim.""",
 "D": """3D plates (the wall as stacked rings, computed with `clock_solution` + `beam_wall`), with the ring of dots as a
small flat diagram. **What this act must achieve:** a wave = rings pulled into ovals; reshaping makes rays lean together;
so the cone widens less per tick and the reading at a rim of the same size is LATER, never earlier. The two-cone
comparison (D4) and the never-below-the-floor demonstration (D5) are the key shots: big, unmistakable, with the gauges
driven by the actual formula.""",
 "E": """3D plates for the diamonds, small VIOLET arrow chains beside them (a half plate or Manim arrows). **What this act
must achieve:** gravitons = whole units of wave; a concrete question (start pattern → end pattern, chance = ?); arrows
for every way; joining diamonds cap to cap adds one arrow per pattern on the shared cap; the claim: each chain stays
under a ceiling. Keep "pattern" visually the same thing throughout: an arrangement of orange packets.""",
 "F": """Mostly one flat plate (arrows, spiral, towers), after a short 3D opening on a single cone. This is the film's
mathematical set piece: the spiral that closes versus the tower that never stops. Use the real numbers
(`pair_terms`, `li2_unit`); zoom deep into the spiral's centre; let the tower outgrow the frame.
**What this act must achieve:** same arrows, two orders of operations, two answers; and the honest scope (one example).""",
 "G": """3D plate with the gauge, then state cards (Manim), then a flat diamond for the one-dimensional universe.
**What this act must achieve:** limit on the clock → caps the size → the rest is an allowance → every graviton spends
some, fine ripples spend more → only so many arrangements → finite (flagged as a sketch of the paper's argument).
Contrast: with no waves the clock is blind, and the states never end. Readings are computed with `clock_solution`.""",
 "H": """A flat plate for the black hole as a glowing edge, then a 3D plate for the black hole in spacetime (cones leaning
inward, a tube of light where outgoing rays run straight up, a diamond with its gold rim on the tube). Formulas are
built piece by piece in Tex. **What this act must achieve:** entropy = hidden arrangements = area/4; the paper's count
gives area/4 as its main part, and its correction matches Sen's fraction at fixed mass.""",
 "I": """Callbacks: the wall of diamonds sharpens and melts into the opening's floor of leaning cones (Einstein's equation
appears); then sober cards (the paper, its caveats, the acknowledgement quoted exactly); then the first flash again,
closing into a diamond, pulling back to the wall. The END CARD follows the last line (no speech, ~10 s).""",
}

D = {
# ------------------------------------------------------------------------------------------------ A
"A1": """Black. A faint floor grid (`draw_floor`). At «flashes» a white point bursts at the origin and settles to a bright
dot; from «spreads» a ring of light spreads across the floor at constant speed with fainter afterglow rings behind it
(`draw_flash(st, t, t0=W("A1", "flashes"))`). Camera high (el ~38°), slow orbit. No text.""",
"A2": """At «stack» a white axis arrow rises from the flash, labelled "time" (follow its tip). Snapshots of the ring lift off the
floor: the ring of radius r is placed at height r, about nine of them, small below and large above (BLUE rings). At «cone»
hundreds of fine rays weave through the rings and the full BLUE cone sheet appears (`cone_grid` + `st.sheet`, grid=(96,0));
the camera drops to el ~14°. Label "spacetime" lands on «spacetime» (fs 40, beside the stack). `tag3d()` top right from
here on. At «outruns» two or three sparks leave the flash at different speeds: their tracks (thin white strands with a
bright head) rise INSIDE the cone, steeper than its wall, and never cross it; note "nothing gets outside" at «outside».""",
"A3": """Camera pulls back and up (dist 9 → 17, el 14° → 26°) while the single cone shrinks into one of many: `cone_field`
fades in around it (mass = 0, GOLD cones, floor grid on). At «heavy» a bright white body appears at the centre
(point, intensity ~6) and `mass` ramps 0 → 1: the cones near it lean inward. At «released» a small white ball is let go from rest out on the floor and falls toward the body the way the cones
lean, slowly at first and then faster, reaching it by the end of the line («falls»): `draw_fall(st, frac)` with frac
ramping 0 → 1 from «released»; the cone it is passing through is picked out in white. No text.""",
"A4": """One cone in the foreground (near the camera) splits into 4-5 VIOLET ghost copies leaning different ways, slowly
breathing (`cone_field(..., ghosts=..., only=...)` with `only` picking that one cone). Label lands on «many»: "many
arrangements at once" is the narration, so show only the word "quantum" in VIOLET (fs 44) near that cone.""",
"A5": """At «require» the ghosting spreads outward across the whole floor (widen `only` until it covers every cone, ~4 s): every cone blurs.
Two DIM notes land on their words, upper left: "inside a black hole" on «black», "the beginning of the universe" on
«beginning». On «theory» the statement "quantum gravity: no agreed theory" (fs 44, white, upper centre).""",
"A6": """The floor and its notes fade (finished by «built»); one diamond forms out of light at the centre, lower half of the
band (`draw_diamond`: lo and up grow, then the rim), slowly turning, beads climbing. TITLE CARD over it, from `title_block()` (already positioned): the name and affiliation (`name`, `affil`) come in on
«Venkatesa»; the title and its GOLD rule (`title`, `rule`) land on «proposal»; the paper's title and arXiv line
(`paper`, `arx`) on «explains». Dim the plate to ~0.45 behind the text (`dim_plate`). Hold through the 2.4 s pause; keep
the diamond turning. Text sits in the upper part of the band, the diamond below it, nothing overlapping.""",
# ------------------------------------------------------------------------------------------------ B
"B1": """Flat plate. A dot on the left, a target on the right. Five routes between them appear together (thin glowing
white-blue curves, different shapes) on «every». Each route carries a small VIOLET arrow at its middle, each pointing its
own way, popping in on «arrow». On «tip» the five arrows slide down to the lower part of the band and join tip to tail.
Label "one arrow for each way" is narration; show instead the single word "chance" (fs 40) with a "?" beside the
target on «chance».""",
"B2": """Two rows. Top row (lands on «every»): five arrows in scattered directions join tip to tail and end almost where they
began; the total (WHITE arrow from start to end) is tiny; tag "rare" (DIM, fs 38) on «never». Bottom row (lands on
«line»): five nearly parallel arrows join into a long chain; long WHITE total; tag "likely" (GREEN, fs 38) on «likely».
A brace and the statement "the longer the total, the greater the chance" (fs 38) on «total».""",
"B3": """3D. Left half (on «particle»): a rigid floor grid with small upright GOLD cones on it and three glowing paths of a
dot across it; label "fixed grid" (fs 36). Right half (on «gravity»): the same floor with its cones in 4 VIOLET ghost
copies, each bent differently (warp the grid in-plane and tilt the cones), overlapping, each copy with a small VIOLET
arrow floating above it; label "the grid itself, in many versions" → keep only "many versions" (fs 36) on «versions».
One full 3D plate with the two halves side by side, or two half plates.""",
"B4": """On the ghost copies (the right-hand picture, now centred): the label "here?" (fs 40) attached to one grid crossing
smears into four faint copies, because that crossing sits in a different place on each ghost («where»). On «landmark»
a GOLD ring appears (the same on every copy); a white ray runs from the ring to the event, and the four smeared marks
slide together into one point; the label becomes "here" with a small gold tick. This gold ring is the SAME gold as the
rim later: make it recognisably a ring.""",
"B5": """3D, full width: a calm floor of upright cones (`cone_field`, mass 0). On «waves» two ripples (ORANGE bands, each
`draw_ripple` + `cone_field(sway=ripple_sway(...))`, which makes the cones it passes sway from side to side) travel in from left and right, meet at the centre
on «bounce», and leave at new angles. Label "gravitational waves" (ORANGE, fs 40) on «gravitational». A box at upper
right, on «chance»: "chance that they bounce = ?" (fs 36).""",
"B6": """The 3D floor dims to 35 % and stays drifting. On «arrows» a cloud of many tiny VIOLET arrows (hundreds) swirls
into the box. On «rounds» they sort into three trays in a row: `tray("first estimate", 0)`, `tray("first round of corrections", 1)`,
`tray("second round", 2)` (each has its sketch: two wavy lines meeting; one closed loop; two loops). On «further» the first
two trays empty one after the other into an "answer" bar that grows and gets a GREEN tick each time.""",
"B7": """On «second» the third tray flares CRIMSON; what it pours into the answer is a big CRIMSON infinity sign
(`inf_sign(96)`) landing on «infinite»; the answer bar overflows the frame. Caption in parchment, on «Gorroff» (the timeline spells the name as it is spoken: W("B7", "gorroff")):
"Goroff \\& Sagnotti, 1986" (`cite`, fs 34). Hold; on «repair» `qual("no way to cancel it within the theory")` under the tray.""",
# ------------------------------------------------------------------------------------------------ C
"C1": """3D. A wide, thin horizontal sheet of faint grid (a slice of space) hangs in the dark, labelled "all of space at one
moment" (fs 36, lands on «space»). On «instead» it dissolves; in its place, at the centre, a small closed double cone
drawn only in fine rays flickers into view on «light» and holds faintly (a ghost of what is about to be built),
then clears as C2 begins.""",
"C2": """Time runs upward (white "time" arrow at the left, from the start). On «one» a white dot lights low down (p); on
«later» another directly above it (q); a faint dashed line joins them. On «spreading» the BLUE cone grows upward and
outward from p (`draw_diamond` lo: 0 → 1, with the bright leading ring). On «closing» the TEAL cone grows downward
and outward from q (up: 0 → 1). Slow orbit, el ~13°. Labels "first event", "second event" (fs 34) follow p and q.""",
"C3": """On «rim» the two cones touch and the GOLD rim ignites (rim: 0 → 1 with a flash); the label "rim" (GOLD, fs 40)
follows a point on it. On «everything» a wandering white-violet path is drawn from p up to q, staying inside the walls.
On «causal» the name "causal diamond" (fs 52) lands upper left. Beads of light start climbing the walls.""",
"C4": """Inset at upper right (Manim): on «ring» a gold ring; on «sphere» it swells into a gold sphere (a circle with two or
three latitude/longitude ellipses) and back; note "one dimension of space left out" (fs 30, DIM) on «leaves».
On «landmark» the rim on the diamond pulses twice (intensity ×2) and a white ray from the rim picks out a point inside,
echoing B4; label "landmark" (GOLD, fs 38) beside the rim.""",
"C5": """On «clock» one ray of the lower wall turns WHITE from the bottom tip (`draw_clock`, s from 0) and a bright bead
starts to climb it; the walls dim slightly (a ≈ 0.7) so the ray reads. The gauge (`ClockGauge(label="reading")`)
fades in at the right on «read», empty. Bead reaches about a third of the way by the end of the line.""",
"C6": """On «ticks» tick marks appear on the white ray: first a bunched, uneven set in DIM grey that is crossed out and
fades (0.8 s), then evenly spaced WHITE ticks («evenly»), like a ruler («ruler»: a short white ruler graphic lies along the
lower part of the ray for a second, then melts into the ticks). On «begins» the spacing of the first tick is marked at
the bottom tip with a small bracket and the note "spacing set here" (fs 30, DIM). The bead keeps climbing; the gauge's
gold marker rises in step (gauge value ∝ s).""",
"C7": """The bead reaches the gold rim on «rim»: a small flash, the gauge stops, and its level is boxed with the words
"reading of the clock" (GOLD, fs 38) on «reading». Hold with the orbit continuing, beads climbing every ray faintly.""",
# ------------------------------------------------------------------------------------------------ D
"D1": """Flat diagram, centre: a ring of 16 glowing white dots. On «waves» an ORANGE ripple sweeps through and the ring
becomes an oval, wide and flat («stretches»), round, tall and narrow («squeezing»), round again; repeat slowly
through the line. Label "gravitational wave" (ORANGE, fs 40) on «gravitational». In the lower left corner, small, the
swaying cones from act B (a few) for one or two seconds on «ripples», then gone.""",
"D2": """The ring of dots shrinks to the left third and keeps going. 3D plate on the right two thirds (or full plate with the
dots drawn over it): the lower wall of a diamond seen from above (el ~40°), built of rings at successive heights
(`beam_wall` with an oscillating z profile; draw about 14 rings as bright strands plus the faint sheet). On «rings» the
rings light one by one going up: round, oval one way («oval»), round, oval the other way, each oval with the same area
as its round neighbour. A bright WHITE ring travels up the wall and the ring of dots takes its shape in step.
`tag3d()`.""",
"D3": """Same wall. On «stretching» the height range where the rings are changing shape glows ORANGE (a band); eight rays
through that band are drawn WHITE and visibly tilt toward one another there («lean»), while running straight where the
rings are round and steady. Small print on «equations», lower right above the caption band: the paper's equation
$\\frac{d^2\\varrho}{du^2}=-\\frac{\\varrho}{8}\\,(\\partial_u\\bar q)^{AB}\\,\\partial_u\\bar q_{AB}\\le 0$ with "eq. (3.25f)" (fs 30, DIM).""",
"D4": """Two cones side by side from equal starting points (apex at the same height), each with its WHITE ticked ray and
its own gauge beside it. Left (lands on «cone»): no waves, `clock_solution(lambda v: 0*v)`, opens steadily; its rim turns
GOLD when it reaches the target size and its gauge stops. Right (on «waves»): an ORANGE band of stretching
(`shear_bump`, amp ≈ 0.55), after which it widens visibly more slowly («less»); it has to climb higher before its rim
is as big («more»); its gauge stops higher. A bracket between the two gauge levels: "extra ticks" (fs 36) on «ticks».
Both walls drawn with `beam_wall(..., upto=...)` growing in step with their beads.""",
"D5": """Keep the right-hand cone, centred. Its band of stretching is made stronger, weaker, and turned the other way
(amp: 0.55 → 0.8 → 0.25 → −0.6 → 0.4, eased, recomputing `clock_solution` every frame): the wall reshapes and the gauge
moves up and down but never below the wave-free level, drawn as a GREEN floor line labelled "no waves" (fs 32). On
«later» the gauge is high; on «never» it sinks to just above the floor and stops there. The statement "later, never
earlier" (fs 48) lands on «never». Small print, on «fact»: $u_*=\\varrho_S\\int e^{\\,\\Xi}\\,dv,\\quad \\Xi\\ge 0$ · "eq. (3.27)" (fs 30, DIM).""",
# ------------------------------------------------------------------------------------------------ E
"E1": """3D. The wall with its ORANGE band from act D. On «units» the band breaks into separate small wave packets riding
on the wall (`draw_packets` with one of the `ARRANGEMENTS`); one is tagged
"one graviton" (ORANGE, fs 36, follows it) on «gravitons». On «definite» the wall shows four ghost versions at once
(additive, each at ~40 %), each carrying a different one of the `ARRANGEMENTS`, breathing slowly.""",
"E2": """A full diamond (sharp tips). On «lower» its lower wall carries one definite arrangement of packets, outlined with a
thin white frame and labelled "start" (fs 38). On «upper» the upper wall carries a different arrangement, framed and
labelled "end" (fs 38). A box at the upper right on «likely»: "chance = ?" (fs 38).""",
"E3": """On «every» several faint alternative ways from start to end are drawn inside the diamond at once (ghost
intermediate patterns: faint ORANGE packets at different places on a mid-height ring, 5 versions), each with a small
VIOLET arrow. On «arrow» the arrows slide out to the left and chain tip to tail; on «total» a WHITE total arrow is drawn
from the chain's start to its end; on «chance» a bar that grows with its length fills the "chance" box (the chance goes as the square of the length:
draw the bar ∝ length²).""",
"E4": """The ghost versions return on the lower wall, their rims now at visibly different heights («different»); the gauge
at the right shows four faint GOLD levels at once in place of one («many»). Short line: land it cleanly.""",
"E5": """Two diamonds. On «slices» the top tip of one and the bottom tip of the other are cut off (`caps` 0 → 1 with
eps ≈ 0.22 so the caps are clearly visible flat discs); the cut pieces drift away and fade. On «joins» the second is
lowered onto the first so the two caps coincide. Camera moves in on the join. On «pattern» a pattern appears on the
shared cap (a few ORANGE ripples across the disc); seen "from below" and "from above" as two slightly separated copies
of the disc: when they differ the join flashes CRIMSON, and on «same» they match and lock with a pulse of white light.""",
"E6": """Both diamonds in view, the lower one's "start" frame and the upper one's "end" frame visible again (callback to E2).
The shared cap runs through pattern after pattern (a new ripple arrangement every ~0.5 s, deterministic); on «way» a
faint glowing route is traced from "start", through the current cap pattern, to "end". For each pattern a small VIOLET
arrow flies out to the right («arrow») and joins a growing tip-to-tail chain. By the end the chain has a dozen arrows.""",
"E7": """On «Repeating» the camera pulls back: the pair is part of a wall of diamonds (`wall_centres`,
`draw_diamond_lite`). On «cap» the vertical joins (tip to tip in our sharp-tip drawing, i.e. cap to cap) glint WHITE
one after another going up; on «rim» the sideways joins, where neighbouring rims touch, glint GOLD going across. Each
join carries a small VIOLET glint (its own chain). Slow lateral drift. No new text.""",
"E8": """One chain is picked out and enlarged on a flat plate (the wall dims behind or cross-fades). It keeps receiving
arrows, hundreds of them, ever smaller (use products of the entries of two fixed unit vectors with seeded random
phases, so the bound is real: the sum of the lengths is at most 1). On «ceiling» a WHITE circle of radius 1 (in the
chain's units) is drawn round the starting point, labelled "ceiling" (fs 40); the chain wanders inside and never
touches it. On «chances» two short rows of bars appear under it, one for each side of the join, each row bracketed
"adds up to 1" (fs 32). Small print on «however»: $\\sum_\\alpha\\big|\\langle\\phi|U_2|e_\\alpha\\rangle\\langle e_\\alpha|U_1|\\psi\\rangle\\big|\\le\\sqrt{\\langle\\phi|\\phi\\rangle\\langle\\psi|\\psi\\rangle}$
· "eq. (4.30)" (fs 28, DIM).""",
# ------------------------------------------------------------------------------------------------ F
"F1": """The CRIMSON infinity sign from B7 returns, centre, with a question mark, on «infinity». On «example» it shrinks to
the upper left and a single BLUE light cone appears alone on black (3D, slow orbit, el ~16°).""",
"F2": """On «pair» two points light on the cone's near wall, one above the other. From the lower one two ORANGE wavy lines
spring out («appears»), bow apart like a lens along the wall, and meet again at the upper point («disappears»).
Label "a pair of gravitons" (ORANGE, fs 38) follows the loop. On «arrow» a single VIOLET arrow with a "?" appears beside
the cone: the total we are after.""",
"F3": """The same loop repeats with shorter and shorter wiggles (pattern 1, 2, 3, 4 …: k oscillations along each line),
shown as four small copies of the cone in a row or as the one loop changing; labels "pattern 1", "2", "3" and the note
"shorter and shorter wavelength" (fs 32, DIM) on «wavelength». From «arrow» each loop drops down and becomes one VIOLET
arrow in a row along the lower part of the band (cross-fade the 3D plate into a flat plate by the end of the line).""",
"F4": """Flat plate. The row of arrows, big: arrow 1 long; arrow 2 a quarter as long («shorter») and turned by a fixed angle
(«turned»); arrow 3 a ninth as long and turned by the same angle again; up to arrow 6. Lengths written under the first
three: 1, 1/4, 1/9 (fs 34). A dial at the right shows the angle; a knob labelled "strength of gravity" (fs 32) is turned up
on «strength» and the angle opens in proportion (all arrows re-turn live). On «author» `qual("angle chosen by the author")` beside the dial, with the small citation
"angle $=8G\\hbar/\\mathrm{area}$ of the rim · from eq. (4.32)" (fs 28, DIM) under it. Use `pair_terms(s)` with s ≈ 1.6.""",
"F5": """On «tip» the arrows join tip to tail and curl inward («spiral»). The view then zooms smoothly and deeply into the
centre (scale ×200 or more over ~5 s, strand widths kept constant on screen): the spiral keeps turning with ever
smaller steps and closes on one GOLD point («point»), at `li2_unit(2/s)`. Zoom back out; the knob is turned and the
spiral reshapes but always closes. On «exact» the paper's formula beside the point:
$\\dfrac{\\mathrm{Li}_2\\!\\left(e^{-2i/s}\\right)}{2s^2},\\ \\ s=\\dfrac{A}{4G\\hbar}$ · "eq. (4.33)" (fs 34), and "finite" (GREEN, fs 44) on «finite».""",
"F6": """Title "the other order" (fs 44) on «different». The row of arrows again (now 12 of them, small ones magnified in an
inset or drawn at equal length with their true angles as little dials). On «weak» the knob is turned almost to zero:
the first few arrows swing round until they nearly line up («hardly»), but far along the row the arrows for short
wavelengths are still turned every which way: highlight those with a CRIMSON underline and the note "still turned".""",
"F7": """One turned arrow is taken out and redrawn («straightens») as a straight arrow (VIOLET) plus a first correction, a
shorter piece at right angles (ORANGE-tinted VIOLET is confusing: use WHITE for corrections), plus a second, smaller
correction, which together bend it round to the original tip («corrections»). The same split is applied to every arrow
and the pieces are sorted into three bins: "straightened", "first correction", "second correction" (fs 30) on «adds».""",
"F8": """The "first correction" bin opens («first»): every piece points straight down, with lengths 1, 1/2, 1/3, 1/4 …
written beside the first four (fs 34). They stack tip to tail into a CRIMSON tower growing downward from the top of the
band («same»). To its left the "straightened" pieces 1, 1/4, 1/9 … stack into a short tower that stops under a GREEN
line (label "settles"). SECOND SENTENCE: on «However» brackets group the pieces of the crimson tower: "1/3 + 1/4 > 1/2",
then the next four "> 1/2", the next eight "> 1/2" (fs 32), each landing in turn through «half»; the view pulls back
again and again and the tower still runs out of the frame («never»); a counter "patterns included" races upward.
Under the crimson tower: `qual("third order in the strength of gravity")` with "eq. (4.34)" (fs 28, DIM).""",
"F9": """Split screen. Left, titled "add, then straighten" (fs 36): the closed spiral and its GOLD point, tagged "finite"
(GREEN). Right, titled "straighten, then add": the endless CRIMSON tower with an infinity sign. Both appear on «order».
Below them, on «barely», a row of ten dials, one per pattern: the first few hands have barely moved; further along
(«short») the hands have swung far round. The dial hands are the arrows' true turning angles, k × the step.""",
"F10": """The single BLUE cone with its looped pair returns at left (3D half plate or small), with `qual("one example, one cone", fs=38)` on «untouched». At right, greyed out, the "second round" tray and its sketch from B7 with the caption
"Goroff \\& Sagnotti, 1986" (parchment) and `qual("not recalculated in the paper")` on «redone» (reuse `tray("second round", 2)`). On «method»
the left picture gets a small label "an infinity can come from the method".""",
# ------------------------------------------------------------------------------------------------ G
"G1": """3D. One diamond with its WHITE ticked ray complete to the rim and the gauge at the right standing at its
wave-free level. On «limit» a CRIMSON limit line is drawn across the gauge some way above that level
(`gauge.limit_line(v)`), label "limit". On «size» a faint outline of the largest diamond the limit allows appears
around it and fades.""",
"G2": """On «bigger» the diamond grows (R up by ~35 %): its ray lengthens, more ticks appear, and the gauge rises until it
touches the limit line («caps»), where the growth stops with a small CRIMSON flash. It shrinks back to its first size.
On «allowance» the gap on the gauge between its level and the limit is bracketed and labelled "allowance" (fs 38).
While growing, show ALL the rays of the lower wall ticking (fine ticks on every 6th ray) with
`qual("reading = the average over all the rays")` and "eq. (3.28)" (fs 28, DIM) on «reading».""",
"G3": """On «graviton» a gentle ORANGE packet (one broad hump) is added to the wall: the gauge rises a little into the
allowance. On «fine» a finer packet of the same height (4 humps) is added: the gauge rises much more (compute both with
`clock_solution`). A second fine packet takes it past the limit line: that version of the diamond turns CRIMSON, a
cross is struck through it, and it is undone back to the allowed arrangement. Labels "gentle" and "fine" (fs 34)
follow the packets on «gentle» and «fine».""",
"G4": """The diamond moves to the left third. On «kinds» a short shelf appears at the right: a few kinds of packet from
gentle to fine, each with a price tag (a small gauge bar: gentle short, fine long); the kinds whose price exceeds the
allowance are greyed out, leaving a handful. On «each» small counters "×0, ×1, ×2 …" tick up beside each kind and stop
where the allowance runs out. On «listed» the allowed arrangements are laid out as cards in a grid (each a `packet_card(kinds)`), appearing one after another and then stopping, about
fifteen of them; the first three are tagged "one state" (fs 30) on «state».""",
"G5": """A counter under the cards settles on the word "finite" (GREEN, fs 56) on «finite». On «sketch», two lines with `qual(...)` (fs 34): "a sketch: the paper's proof is by
contradiction (its section 5.2)" and "this picture follows its one-loop check at fixed rim size (appendix D.3)". In the lower left, a small inset of ripples getting finer and finer, to recall how much there was to count.""",
"G6": """Flat plate. A flat diamond, like the diamond on a playing card, drawn with four straight glowing rays (BLUE lower
edges, TEAL upper edges, GOLD dots at its two side corners), labelled "one dimension of space" (fs 38) on «single». Its
own gauge beside it. On «waves» the note "no rings to stretch: no gravitational waves" (fs 32, DIM). On «matter» a pulse
of matter (a WHITE-green blob) crosses the diamond along a 45° line and the gauge does not move.""",
"G7": """Flat diamond at the left. On «matter» its cards begin to appear and never stop (they scroll off): each card shows the
flat diamond with a different arrangement of matter pulses (one, two, three … small WHITE-green blobs in different
places), and its gauge stays put under the limit throughout; on «never» its counter becomes a CRIMSON infinity sign. `qual("the paper shows this even with the matter held in one state")` with "eq. (2.14)" (fs 28, DIM) under the cards.""",
"G8": """Right: the full diamond returns with its cards stopped and "finite" (GREEN). On «tie» a glowing line joins the ORANGE
packets on its wall to its gauge, labelled "waves move the clock" (fs 36). On «finite» the two counters, infinity sign
(left) and "finite" (right), sit side by side under the two diamonds.""",
# ------------------------------------------------------------------------------------------------ H
"H1": """Flat plate. A black hole: a dark disc with a bright thin edge and a soft glow (white-gold), centre. Names in
parchment on «Bekenstein»: "Bekenstein 1973 · Hawking 1975" (`cite`, fs 34). On «hidden» many faint alternative
patterns (ORANGE packet arrangements) flicker round the edge, one after another, all looking the same from far away.
Label "entropy: how many hidden arrangements" → show "entropy" (fs 48) on «entropy» and the small note
"counts the hidden arrangements" (fs 32, DIM).""",
"H2": """On «area» the bright edge unrolls into a rectangular patch of surface tiled by tiny squares; one square is tagged
"one unit of area: $G\\hbar/c^3$" (fs 30) on «unit». The formula lands on «quarter»: $S=\\dfrac{A}{4}$ with "(in these
units)" (fs 30, DIM), then written in full: $S=\\dfrac{A}{4G\\hbar}$ (fs 56).""",
"H3": """3D plate. The black hole in spacetime, time upward: a floor of small cones leaning inward, more and more toward the
centre; at one radius the outward-going rays run straight up, forming a tube of light (vertical BLUE-white rays in a
cylinder) that neither widens nor narrows; inside it the cones lean in further. Note "escaping light hangs in place"
(fs 34) on «hangs». On «rim» a diamond appears inside the tube, centred on the axis, with its GOLD rim lying exactly on
the tube (same radius). On «sums» the upper half of the diamond is copied, turned upside down and joined to itself
along its top (an hourglass of TEAL and its mirror image, the two gold rims at its ends): this joined shape is how the
paper adds up the states. A row of small state cards (from act G) streams through the join as it closes.""",
"H4": """On «weight» each card passing through the join is stamped with a small weight tag; small print (fs 28, DIM):
"each state weighted by $e^{-A/4G\\hbar}$ · eq. (5.23b)". The result is written on «area»:
$S=\\dfrac{A}{4G\\hbar}+\\ \\cdots$ (fs 56); on «Bekenstein» a GREEN tick against the first term and
"Bekenstein–Hawking" (parchment, fs 30). The hourglass keeps turning slowly on its tube of light below.""",
"H5": """The dots open into the correction («correction»): $+\\ \\dfrac{106}{45}\\,\\log\\dfrac{A}{4G\\hbar}$. On «matching» the
conditions are listed beside it with `qual("large black hole · fixed mass · all rotations counted")` (use \\textperiodcentered). From the right a
parchment card slides in on «Sen»: "Ashoke Sen, 2013" and his number as he gives it,
$\\dfrac{212}{45}\\log(\\text{size})\\;=\\;\\dfrac{106}{45}\\log(\\text{area})$ (fs 36). The two fractions 106/45 line up and a
GREEN tick appears on «equals». Small print: "first quantum correction (one loop)" (fs 28, DIM).""",
"H6": """The two matching results sit side by side in the upper half; below them the diamond on its tube of light keeps
turning. On «cannot» `qual("a consistency check, not a proof", fs=36)` under the results.""",
# ------------------------------------------------------------------------------------------------ I
"I1": """3D. The wall of diamonds returns, each one blurred into VIOLET ghosts (offset copies). On «slightly» the ghosts
draw together until every diamond is crisp («agree»). The wall then melts into the floor of gently leaning GOLD cones
from act A, with the heavy body and the ball falling along its track again. On «Einstein's» the equation appears above:
$G_{ab}+\\Lambda\\,g_{ab}=0$ (fs 60) with `qual("empty space, plus the first quantum correction")` and "eq. (6.4), (6.13)" (fs 28, DIM).""",
"I2": """A plain card (`card`), centre: the paper's title in italics, "Venkatesa Chandrasekaran", and
"arXiv:2611.34924v1 · 25 November 2026" (fs 34), landing on «paper». A stamp, slightly rotated, lands on «peer»:
"preprint · not yet peer reviewed" (CRIMSON outline, fs 36). A faint diamond turns slowly behind (plate at 30 %).""",
"I3": """Three notes appear under the card, each on its words (fs 36): "gravity only, no matter" on «matter»; the paper's
own phrases in quotation marks, “strong evidence”, “a heuristic”, “we defer to future work” (parchment, fs 34) on
«evidence»; "no experimental prediction" on «prediction».""",
"I4": """A quotation card, centre, landing on «writes» (fs 34, white on a dark card, parchment quotation marks):
“Several of the calculations and proofs in this paper were developed through detailed, back and forth collaboration
with GPT-6 Astra over the course of many months, amounting to $\\sim$400M total tokens spent; I thank OpenAI for
providing this compute.” Source line under it: "Acknowledgements, arXiv:2611.34924" (fs 28, DIM). Exact wording: do not change a word.""",
"I5": """Callback, 3D. On «verdict» a single flash on a dark floor, as in A1 (`draw_flash`, `draw_floor`); its BLUE cone rises; on «bounded» a TEAL cone
closes it into a diamond with a GOLD rim; on «clock» a WHITE ray with a bead climbs to the rim and the rim flashes. The
view pulls back («each») to the wall of diamonds, each with its own bead climbing. After the last word: END CARD
(no speech, runs to the end of the act): the plate dims to 0.25 and `title_block(end_card=True)` fades in group by
group (title + rule; name + affil; paper + arx; cr1 + cr2), about 0.7 s apart. Everything above y = −2.30.""",
}


def cue_times(lid, text):
    out = []
    for m in re.finditer(r"«([^»#]+)(?:#(\d+))?»", text):
        key = re.sub(r"[^a-z0-9']", "", m.group(1).lower().replace("’", "'"))
        n = int(m.group(2)) - 1 if m.group(2) else 0
        ws = [w for w in LINES[lid]["words"] if w["key"] == key]
        if len(ws) > n: out.append(f"{m.group(1)}@{ws[n]['t0']:.2f}")
        else: out.append(f"{m.group(1)}@?? (not in line: {[w['key'] for w in LINES[lid]['words']]})")
    return out


head = (ROOT / "tools" / "STORYBOARD_head.md").read_text()
script = {s["id"]: s for s in kit.SCRIPT["segments"]}
out = [head.rstrip(), "",
       f"## Timing\nTotal {kit.DURATION:.2f} s. Act windows (global seconds): "
       + " · ".join(f"**{k}** {a:.2f}–{b:.2f} ({kit.ACT_INFO[k]['name']})" for k, (a, b) in kit.ACTS.items()), ""]
missing = []
for letter, (t0, t1) in kit.ACTS.items():
    info = kit.ACT_INFO[letter]
    out += [f"## Act {letter} — {info['name']} ({t0:.2f} – {t1:.2f} s, {t1 - t0:.1f} s)", "", ACT_NOTES[letter], "",
            "| line (speech window) | narration | picture and cues (global s) |", "|---|---|---|"]
    for lid in info["lines"]:
        l = LINES[lid]
        d = " ".join(D[lid].split())
        cues = cue_times(lid, D[lid])
        missing += [f"{lid}: {c}" for c in cues if "@??" in c]
        out.append(f"| **{lid}** {l['speech'][0]:.2f}–{l['speech'][1]:.2f} | {script[lid]['text']} | {d}<br>**cues:** {', '.join(cues)} |")
    out.append("")
(ROOT / "STORYBOARD.md").write_text("\n".join(out))
print("STORYBOARD.md written;", len(D), "lines directed;", "missing cues:", missing or "none")
