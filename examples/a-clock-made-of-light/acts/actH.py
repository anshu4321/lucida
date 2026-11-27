"""Act H — blackhole (619.73 – 695.73 s). "A Clock Made of Light".

H1 a black hole as a dark disc with a brilliant edge and soft glow; hidden arrangements flicker round the rim; entropy.
H2 the edge unrolls into a patch of surface tiled by tiny squares (one unit = G hbar / c^3); S = A/4, then S = A/(4 G hbar).
H3 the black hole in spacetime: a floor of cones leaning inward, a tube where escaping light hangs in place, a diamond
   with its gold rim on the tube; its upper half is mirrored into an hourglass with state cards streaming through the join.
H4 each card carries the weight e^{-A/4 G hbar}; the main part of the answer is S = A/(4 G hbar) + ... (Bekenstein-Hawking).
H5 + (106/45) log(A/4 G hbar) under matching conditions, equal to Sen's (212/45) log(size) = (106/45) log(area).
H6 the two results side by side; a consistency check, not a proof.

The flat and 3D pictures are drawn by the module-level draw functions below, so build/lookH.py can look-dev them without LaTeX.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kit import *

# ---------------------------------------------------------------- geometry and cue times (all GLOBAL film seconds)
T0H, T1H = ACTS["H"]
R = 1.5                                             # diamond / tube radius (3D)
WAIST = np.array([0.0, 0.0, R])                     # the join: shared tip of the two diamond halves
Z_TOP = 2 * R + 0.15                                # top of the tube of light
D1 = Diamond((0, 0, 0), R)                          # the diamond: rim on the tube at z = 0
D2 = Diamond((0, 0, 2 * R), R)                      # its upside-down mirror, joined at z = R

EDGE_COL = "#FFE8C0"                                # the brilliant white-gold edge of the black hole
HALO_COL = "#FFD98A"
TILE_COL = "#E8C98A"

# flat picture (H1 / H2), in Manim coordinates
DISC_CY = 0.85
R_BH = 1.9
PATCH_CX, PATCH_CY, PATCH_W, PATCH_H = 0.0, 1.5, 7.2, 2.2
NCOL, NROW, HI_C, HI_R = 20, 6, 15, 3
PATCH_TOP = PATCH_CY + PATCH_H / 2
_PHI = np.linspace(0, TAU, 221)

# H1
t_bek1 = W("H1", "bekenstein")                      # 624.98
t_entro = W("H1", "entropy")                        # 627.38
t_hidden = W("H1", "hidden")                        # 629.74
# H2
t_quarter = W("H2", "quarter")                      # 635.44
t_area2 = W("H2", "area")                           # 636.32
t_unit = W("H2", "unit")                            # 639.60
t_built = W("H2", "built")                          # 640.12
t_swap = 642.35                                     # flat -> 3D cross-dissolve (finishes before 643.18)
# H3
t_rim = W("H3", "rim")                              # 644.70
t_hangs = W("H3", "hangs")                          # 649.42
t_sums = W("H3", "sums")                            # 651.18
t_cards_end = 662.0
# H4
t_weight = W("H4", "weight")                        # 656.68
t_area4 = W("H4", "area")                           # 657.72
t_bek4 = W("H4", "bekenstein")                      # 664.48
# H5
t_corr = W("H5", "correction")                      # 670.10
t_match = W("H5", "matching")                       # 675.26
t_equals = W("H5", "equals")                        # 676.66
t_sen = W("H5", "sen")                              # 678.18
# H6
t_cannot = W("H6", "cannot")                        # 684.56


# ================================================================ flat picture (H1 + H2)
def _bh_packets(st, c, Rr, t, a):
    """ORANGE arrangements flickering one after another round the edge (they all look the same from afar). Drawn in the
    darker surround just outside the glow so the orange stays orange instead of adding to white."""
    Np = 8
    th = np.linspace(0, TAU, Np, endpoint=False) + 0.2
    bright = (t * 0.9) % Np
    u = np.linspace(-0.28, 0.28, 40)
    env = np.exp(-0.5 * (u / 0.14) ** 2)
    rad = 0.15 * env * np.sin(TAU * 2.0 * u / 0.56)
    for j in range(Np):
        thj = th[j]
        tx, ty = -np.sin(thj), np.cos(thj)
        rx, ry = np.cos(thj), np.sin(thj)
        px = c[0] + Rr * rx + tx * u + rx * rad
        py = c[1] + Rr * ry + ty * u + ry * rad
        d = ((j - bright + Np / 2) % Np) - Np / 2
        inten = 0.5 + 1.9 * np.exp(-0.5 * (d / 1.0) ** 2)   # moderate so the orange stays orange, not white
        st.strands(P3(px, py), WAVE, width=0.032, intensity=inten * a, world=True)


def _patch(st, a, hi):
    """A rectangular patch of the black hole's surface, tiled by tiny squares; one square tagged as a unit of area."""
    x0, x1 = PATCH_CX - PATCH_W / 2, PATCH_CX + PATCH_W / 2
    y0, y1 = PATCH_CY - PATCH_H / 2, PATCH_CY + PATCH_H / 2
    xs = np.linspace(x0, x1, NCOL + 1)
    ys = np.linspace(y0, y1, NROW + 1)
    va = np.stack([np.stack([xs, 0 * xs + y0, 0 * xs], -1), np.stack([xs, 0 * xs + y1, 0 * xs], -1)], 1)
    ha = np.stack([np.stack([0 * ys + x0, ys, 0 * ys], -1), np.stack([0 * ys + x1, ys, 0 * ys], -1)], 1)
    st.strands(va, TILE_COL, width=0.016, intensity=0.75 * a, world=True)
    st.strands(ha, TILE_COL, width=0.016, intensity=0.75 * a, world=True)
    if hi > 0.002:                                  # the tagged unit square
        cx0, cx1 = xs[HI_C], xs[HI_C + 1]
        cy0, cy1 = ys[HI_R], ys[HI_R + 1]
        box = np.array([[cx0, cy0, 0], [cx1, cy0, 0], [cx1, cy1, 0], [cx0, cy1, 0], [cx0, cy0, 0]])
        st.strands(box, GOLD, width=0.03, intensity=3.0 * hi, world=True)
        st.points(np.array([[(cx0 + cx1) / 2, (cy0 + cy1) / 2, 0]]), "#FFFFFF", size=0.05, intensity=3.0 * hi, world=True)


def draw_flat(t, st):
    """The black hole (H1) unrolling into a tiled surface patch (H2). Pure function of global time t."""
    c = np.array([0.0, DISC_CY, 0.0])
    e_a = ramp(t, T0H + 0.05, T0H + 0.7)
    ur = ramp(t, t_area2 - 0.2, t_area2 + 1.0)          # unroll the ring into a strip
    pg = ramp(t, t_area2 + 0.5, t_area2 + 1.5)          # the tiled patch grows below the strip
    hi = ramp(t, t_unit - 0.2, t_unit + 0.4)
    # the edge: a ring that unrolls into the top row of the patch
    ring = c[None] + R_BH * np.stack([np.cos(_PHI), np.sin(_PHI), 0 * _PHI], -1)
    sx = PATCH_CX + (_PHI / TAU - 0.5) * PATCH_W
    strip = np.stack([sx, 0 * sx + PATCH_TOP, 0 * sx], -1)
    pos = lerp(ring, strip, ur)
    shimmer = e_a * (1.0 + 0.35 * np.sin(3 * _PHI - 2.0 * t))
    st.strands(pos, EDGE_COL, width=0.02, intensity=3.3 * shimmer, world=True)
    # a thin brilliant edge with a soft glow spreading OUTWARD (the disc inside stays dark), fading as it unrolls
    halo = e_a * (1 - ur)
    if halo > 0.002:
        ang = np.linspace(0, TAU, 200, endpoint=False)
        for dr, sz, inten in ((0.12, 0.13, 0.24), (0.28, 0.20, 0.13), (0.48, 0.30, 0.065)):
            hp = c[None] + (R_BH + dr) * np.stack([np.cos(ang), np.sin(ang), 0 * ang], -1)
            st.points(hp, HALO_COL, size=sz, intensity=inten * halo, world=True)
    # hidden arrangements flicker round the edge, out in the darker surround
    pk = ramp(t, t_hidden - 0.2, t_hidden + 0.6) * (1 - ramp(t, 632.0, 632.5))
    if pk > 0.002:
        _bh_packets(st, c, R_BH + 0.95, t, pk)
    if pg > 0.002:
        _patch(st, pg, hi)


# ================================================================ 3D picture (H3 – H6)
_RINGS = [(0.6 * R, 8, 0.0), (1.0 * R, 12, 0.26), (1.75 * R, 16, 0.0),
          (2.6 * R, 20, 0.16), (3.6 * R, 24, 0.0), (4.8 * R, 28, 0.1)]
_CONE_PH = np.linspace(0, TAU, 14, endpoint=False)


def _floor_cones(st, t, a):
    """My own floor of light cones. Lean L(r) = sqrt(R/r): L = 1 at r = R (the tube), L > 1 inside (leaning in further),
    all tilting toward the centre and more so near it. The r = R ring's outward generators run straight up as the tube."""
    if a <= 0.002:
        return
    h = 0.55
    for rr, nn, off in _RINGS:
        ang = np.linspace(0, TAU, nn, endpoint=False) + off
        X, Y = rr * np.cos(ang), rr * np.sin(ang)
        L = min(np.sqrt(R / rr), 2.0)
        lx, ly = -L * np.cos(ang), -L * np.sin(ang)
        base = np.stack([X, Y, 0 * X], -1)
        top = np.stack([X[:, None] + h * (np.cos(_CONE_PH)[None] + lx[:, None]),
                        Y[:, None] + h * (np.sin(_CONE_PH)[None] + ly[:, None]),
                        np.full((nn, len(_CONE_PH)), h)], -1)
        st.segments(np.repeat(base[:, None], len(_CONE_PH), 1).reshape(-1, 3), top.reshape(-1, 3),
                    GOLD, width=0.006, intensity=0.42 * a, world=True)
        st.strands(top, GOLD, width=0.010, intensity=1.05 * a, world=True, closed=True)


def _tube(st, t, a):
    """The tube of light: BLUE-white rays at radius R running straight up (neither widening nor narrowing), with beads
    of light that rise but never spread, so escaping light hangs in place."""
    if a <= 0.002:
        return
    n = 24
    ang = np.linspace(0, TAU, n, endpoint=False)
    x, y = R * np.cos(ang), R * np.sin(ang)
    A = np.stack([x, y, 0 * x - 0.3], -1)
    B = np.stack([x, y, 0 * x + Z_TOP], -1)
    st.segments(A, B, PHOTON, width=0.009, intensity=1.5 * a, world=True)
    for k in range(2):
        fr = ((t * 0.5 + k * 0.5 + ang * 0.12) % 1.0)
        bfade = np.sin(np.pi * fr) ** 0.6                 # fade beads at the very top/bottom: no stray dash above the tube
        st.points(np.stack([x, y, fr * Z_TOP], -1), "#FFFFFF", size=0.02, intensity=2.6 * a * bfade, world=True)


def draw_3d(t, st):
    """The black hole in spacetime (time up): floor of leaning cones, the tube, the diamond, then the hourglass whose
    waist is the join over which the states are summed. Pure function of global time t."""
    dust(st, a=ramp(t, t_swap, t_swap + 1.0) * 0.8)
    floor_a = ramp(t, t_swap + 0.2, t_swap + 1.3) * (1 - ramp(t, 653.3, 654.6))
    tube_a = ramp(t, t_swap + 0.2, t_swap + 1.3)
    _floor_cones(st, t, floor_a)
    draw_floor(st, a=0.32 * floor_a)
    _tube(st, t, tube_a)
    # the diamond grows in; on "sums" its BLUE lower wall retracts and a mirror half grows above into an hourglass
    dgrow = ramp(t, t_rim - 0.2, t_rim + 1.1)
    if dgrow > 0.002:
        lo1 = dgrow * (1 - ramp(t, t_sums - 0.1, t_sums + 1.1))
        # caps=0: sharp tips so the two cones meet at a clean waist (draw_diamond would otherwise draw a stray cap ring
        # at each FAR tip -- D2's at z=4.5 showed up as a white dash above the hourglass)
        draw_diamond(st, D1, t, a=1.0, lo=lo1, up=dgrow, rim=dgrow, caps=0.0,
                     beads_up=0.45 * dgrow, col_up=WALL_UP, col_lo=WALL_LO)
    hg = ramp(t, t_sums - 0.1, t_sums + 1.3)
    if hg > 0.002:
        draw_diamond(st, D2, t, a=1.0, lo=hg, up=0.0, rim=hg, caps=0.0,
                     beads=0.45 * hg, col_lo=WALL_UP)


def cam3d(t):
    """Keep the camera drifting (the scene keeps turning), and pull up/back across H3 -> H4 so the hourglass settles
    into the lower band while the formulas come in above it."""
    s = ramp(t, 652.5, 656.5)
    s2 = ramp(t, 667.0, 671.0)                     # second pull-back: the hourglass drops to a flat footer below the results
    az = 34 + 3.0 * (t - 643.0)
    el = 12 + 2.5 * s + 7.0 * s2 + 1.1 * np.sin(0.12 * (t - 643.0))
    dist = lerp(11.0, 11.8, s) + 12.5 * s2
    tz = lerp(1.35, 2.62, s) + 5.45 * s2
    return orbit(az, el, dist, (0, 0, tz), fov=30.0)


# ================================================================ the act
class ActH(ActScene):
    ACT = "H"

    def build(self):
        # ---- H1 : the black hole, its hidden arrangements, entropy ---------------------------------------------
        flat = plate2d(draw_flat).track(self)
        self.add_plate(flat, 1.0, run_time=0.5)
        tag_illus = illus().to_corner(UR, buff=0.2)
        self.play(FadeIn(tag_illus), run_time=0.3)

        bh_cite = backed(cite(r"Bekenstein 1973 \textperiodcentered\ Hawking 1975", fs=34),
                         pad=0.16, opacity=0.86).move_to(UP * 3.5)
        self.at(t_bek1 - 0.2, FadeIn(bh_cite), run_time=0.4)

        entropy = T("entropy", 52).move_to(RIGHT * 4.2 + UP * 1.75)
        enote = backed(T(r"\mbox{counts the hidden arrangements}", 32, color="#CBD1D7"),
                       opacity=0.6).next_to(entropy, DOWN, buff=0.22)
        egrp = VGroup(entropy, enote)
        self.at(t_entro - 0.2, FadeIn(egrp), run_time=0.4)
        # the arrangements flicker in through the plate on "hidden" (t_hidden)
        self.until(632.1)
        self.play(FadeOut(bh_cite), FadeOut(egrp), run_time=0.4)

        # ---- H2 : one quarter of the area, in a unit built from the constants -----------------------------------
        s_half = MathTex(r"S", r"=", r"\frac{A}{4}", font_size=60).move_to(DOWN * 0.75)
        in_units = T(r"(in these units)", 30, color="#CBD1D7").next_to(s_half, DOWN, buff=0.25)
        fpanel = RoundedRectangle(corner_radius=0.16, width=4.7, height=1.95).set_stroke(width=0)
        fpanel.set_fill(BG, 0.7).move_to(DOWN * 0.95)             # dark panel, wide enough to hold "(in these units)"
        self.at(t_quarter - 0.2, FadeIn(fpanel), FadeIn(s_half), FadeIn(in_units), run_time=0.4)
        # the edge unrolls into the tiled patch through the plate on "area" (t_area2)
        hi_x = PATCH_CX - PATCH_W / 2 + (HI_C + 0.5) * PATCH_W / NCOL
        hi_y = PATCH_CY - PATCH_H / 2 + (HI_R + 0.5) * PATCH_H / NROW
        unit_tag = T(r"one unit of area: $G\hbar/c^3$", 32, color=GOLD).move_to([hi_x, 2.98, 0])   # above the grid
        unit_ptr = Line([hi_x, unit_tag.get_bottom()[1] - 0.06, 0], [hi_x, hi_y + 0.2, 0]).set_stroke(GOLD, 2.4, 0.85)
        self.at(t_unit - 0.2, FadeIn(unit_tag), Create(unit_ptr), run_time=0.4)

        s_full = MathTex(r"S", r"=", r"\frac{A}{4G\hbar}", font_size=60).move_to(s_half, aligned_edge=LEFT)
        self.at(t_built - 0.15, TransformMatchingTex(s_half, s_full), FadeOut(in_units), run_time=0.5)

        # ---- H3 : the diamond in spacetime, the tube, the hourglass --------------------------------------------
        p3 = plate3d(draw_3d, cam3d, mblur=2).track(self)
        tag3d_g = tag3d().to_corner(UR, buff=0.2)
        self.until(t_swap)
        self.swap_plates(flat, p3, run_time=0.75,
                         also=[FadeOut(s_full), FadeOut(fpanel), FadeOut(unit_tag), FadeOut(unit_ptr),
                               FadeOut(tag_illus), FadeIn(tag3d_g)])

        hangs = backed(T(r"escaping light hangs in place", 36)).move_to(LEFT * 3.85 + UP * 1.05)
        self.at(t_hangs - 0.2, FadeIn(hangs), run_time=0.4)

        # the stream of state cards (same packet_card as act G) through the join (opacity driven in the updater)
        cards = []
        for i, kinds in enumerate((("gentle",), ("gentle", "fine"), ("fine", "gentle"), ("gentle", "fine"))):
            c = packet_card(kinds, w=1.02, h=0.62).scale(0.78)
            stamp = Circle(radius=0.075).set_stroke(width=0).set_fill(GOLD, 0.0)
            stamp.move_to(c.submobjects[0].get_corner(UR) + DL * 0.11)
            c.add(stamp)
            cards.append((c, i / 4.0))
            self.add(c)

        def card_upd(m, dt, phase):
            now = self.now()
            base = ramp(now, t_sums - 0.1, t_sums + 0.4) * (1 - ramp(now, t_cards_end - 0.5, t_cards_end))
            box, fan, marks, stamp = m.submobjects[0], m.submobjects[1], m.submobjects[2], m.submobjects[3]
            if base <= 0.002:
                box.set_fill(PANEL, 0.0); box.set_stroke(DIM, 1.6, 0.0)
                fan.set_stroke(BLUE, 1.2, 0.0); marks.set_stroke(WAVE, 2.6, 0.0); stamp.set_fill(GOLD, 0.0)
                return
            y = (now * 0.40 + phase) % 1.0
            m.move_to(p3.p2m(WAIST) + UP * (y * 2.5 - 1.3))
            op = base * np.sin(np.pi * y) ** 0.6
            box.set_fill(PANEL, 0.92 * op); box.set_stroke(DIM, 1.6, op)
            fan.set_stroke(BLUE, 1.2, 0.55 * op); marks.set_stroke(WAVE, 2.6, op)
            stamp.set_fill(GOLD, op * ramp(now, t_weight, t_weight + 0.4))

        for c, phase in cards:
            c.add_updater(lambda m, dt, p=phase: card_upd(m, dt, p))

        # ---- H4 : the weight, and the main part of the answer --------------------------------------------------
        self.until(653.8)
        self.dim_plate(p3, 0.62, run_time=0.6, also=[FadeOut(hangs)])

        wt_main = T(r"each state weighted by $e^{-A/4G\hbar}$", 34)
        wt_eq = note(r"eq. (5.23b)", 26)
        wt_note = backed(VGroup(wt_main, wt_eq).arrange(RIGHT, buff=0.3), opacity=0.82).move_to(UP * 1.8)
        self.at(t_weight - 0.2, FadeIn(wt_note), run_time=0.35)

        res4 = MathTex(r"S=", r"\frac{A}{4G\hbar}", r"+", r"\cdots", font_size=50)
        res5 = MathTex(r"S=", r"\frac{A}{4G\hbar}", r"+", r"\frac{106}{45}", r"\log\frac{A}{4G\hbar}",
                       r"+", r"\cdots", font_size=48)
        res5.move_to(UP * 3.0)                                        # kept low so the fraction tops stay under y = 3.7
        res5.shift(RIGHT * (-1.7 - res5[3].get_center()[0]))          # our 106/45 near x = -1.7
        res4.move_to(UP * 3.0)
        res4.shift(res5[0].get_left() - res4[0].get_left())           # share the "S=" position with res5
        self.at(t_area4 - 0.2, FadeIn(res4), run_time=0.35)

        bh_tick = check_mark().scale(0.85)
        bh_lab = cite(r"Bekenstein--Hawking", fs=30)
        bh_grp = VGroup(bh_tick, bh_lab).arrange(RIGHT, buff=0.14).next_to(res5[1], DOWN, buff=0.14)
        self.at(t_bek4 - 0.2, FadeIn(bh_grp), run_time=0.4)

        # ---- H5 : the correction, and Sen's result -------------------------------------------------------------
        cond = qual(r"large black hole \textperiodcentered\ fixed mass \textperiodcentered\ all rotations counted")
        cond.move_to(UP * 0.0)                                       # above the hourglass's top ring (dropped footer)
        # the conditions must be on screen the moment 106/45 is (referee rule); they arrive with the fraction
        self.at(t_corr - 0.2, TransformMatchingTex(res4, res5), FadeIn(cond), FadeOut(wt_note), run_time=0.5)
        oneloop = note(r"first quantum correction (one loop)", 28)
        oneloop.move_to([2.9, bh_grp.get_center()[1], 0])            # clear to the right of the Bekenstein-Hawking tag
        self.at(t_corr + 0.55, FadeIn(oneloop), run_time=0.3)
        self.at(t_match - 0.2, Indicate(cond[1], color="#FFF0B0", scale_factor=1.08), run_time=0.5)   # text only, not the box

        sen_name = cite(r"Ashoke Sen, 2013", fs=28)
        sen_form = MathTex(r"\frac{212}{45}\log(\text{size})", r"=", r"\frac{106}{45}", r"\log(\text{area})",
                           font_size=34, color=HIST)
        sen_form.next_to(sen_name, DOWN, buff=0.12, aligned_edge=LEFT)   # name left-aligned over the formula
        sen_grp = VGroup(sen_name, sen_form)
        sen_card = SurroundingRectangle(sen_grp, buff=0.14, corner_radius=0.12).set_stroke(HIST, 2).set_fill(PANEL, 0.92)
        sen_full = VGroup(sen_card, sen_grp)
        sen_full.move_to([0, 1.1, 0])                                  # Sen's 106/45 under ours; top edge clear of the BH tag
        sen_full.shift(RIGHT * (res5[3].get_center()[0] - sen_form[2].get_center()[0]))
        if sen_full.get_left()[0] < -6.45:                            # keep the card on screen
            sen_full.shift(RIGHT * (-6.45 - sen_full.get_left()[0]))
        sen_full.shift(RIGHT * 13)                                     # start off-screen right, then slide in
        self.at(t_equals - 0.2, sen_full.animate.shift(LEFT * 13), run_time=0.85)

        # two small green boxes around the matching 106/45's (aligned vertically) + a tick: no strike-through of text
        box_a = SurroundingRectangle(res5[3], buff=0.08, corner_radius=0.06).set_stroke(GREEN, 2.5)
        box_b = SurroundingRectangle(sen_form[2], buff=0.08, corner_radius=0.06).set_stroke(GREEN, 2.5)
        sen_tick = check_mark().scale(0.95)                           # outside the card, level with Sen's equation
        sen_tick.move_to([sen_full.get_right()[0] + 0.32, sen_form[2].get_center()[1], 0])
        self.at(678.0, Create(box_a), Create(box_b), Create(sen_tick), run_time=0.4)

        # ---- H6 : a consistency check, not a proof -------------------------------------------------------------
        proof = qual(r"a consistency check, not a proof", fs=36).move_to(DOWN * 0.45)
        self.at(t_cannot - 0.2, FadeIn(proof), run_time=0.4)
        # slow push-in on the two matching 106/45s so the picture is not still for 10 s; the green boxes follow and
        # pulse softly (their updaters redraw them around the growing fractions, then are cleared so finish() can fade).
        res5c, sen_c = res5.get_center(), sen_full.get_center()

        def box_pulse(target):
            def upd(m, dt=0):
                pw = 2.2 + 1.5 * (0.5 + 0.5 * np.sin(TAU * 0.3 * (self.now() - 685.0)))
                m.become(SurroundingRectangle(target, buff=0.08, corner_radius=0.06).set_stroke(GREEN, pw))
            return upd
        box_a.add_updater(box_pulse(res5[3]))
        box_b.add_updater(box_pulse(sen_form[2]))
        self.play(res5.animate.scale(1.08, about_point=res5c),
                  sen_full.animate.scale(1.08, about_point=sen_c),
                  sen_tick.animate.scale(1.08, about_point=sen_c),
                  run_time=9.4, rate_func=smooth)
        box_a.clear_updaters(); box_b.clear_updaters()
        # finish() runs automatically: fades text and the plate to black at T1.
