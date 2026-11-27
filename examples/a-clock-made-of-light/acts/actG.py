"""Act G — finite (524.97–619.73 s). The paper's headline claim and the film's emotional peak.
A limit on the clock caps the diamond's size; the rest is an allowance for waves; every graviton spends
some, fine ripples spend much more; so only finitely many arrangements fit → finite (a sketch of the
one-loop check). Contrast: a one-dimensional universe has no waves, so its states never end.
Readings are computed from the paper's clock delay (kit.clock_solution)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kit import *


# ---------------------------------------------------------------- pure-time helpers
def pulse(t, a, b, c, d):
    """0, ramps up over [a,b], holds 1, ramps down over [c,d], then 0."""
    return ramp(t, a, b) - ramp(t, c, d)


# ---------------------------------------------------------------- the real gauge readings (paper eq. 3.26-3.28)
A_SHEAR = 0.15                                       # one amplitude for gentle and fine (same height)


def _hump(v, v0, w, n):
    x = np.clip((v - v0) / w, 0.0, 1.0)
    return A_SHEAR * np.sin(np.pi * n * x)


def _read(zf):
    return clock_solution(zf)[3][-1]                 # u[-1]: the clock reading (shear-free = 1 - eps = 0.93)


# same height for all; gentle = one hump, fine = two oscillations, the rejected one = three (finer) oscillations
_GP = lambda v: _hump(v, 0.55, 0.15, 1)              # a gentle packet
_FP = lambda v: _hump(v, 0.28, 0.36, 2)              # a fine packet of the same height
_FP2 = lambda v: _hump(v, 0.80, 0.20, 3)            # a second, finer packet
BASE = round(_read(lambda v: 0 * v), 3)              # 0.930  the wave-free reading
R_GENTLE = _read(_GP)                                # 0.975  gentle spends ~14% of the allowance
R_FINE = _read(lambda v: _GP(v) + _FP(v))           # 1.083  a fine one spends ~48%
R_2FINE = _read(lambda v: _GP(v) + _FP(v) + _FP2(v))  # 1.299  a second, finer one overshoots (115%)
LIM = 1.25                                           # the limit (crimson line)
BIG = LIM / BASE                                     # 1.344  a diamond this much bigger just touches the limit
ALLOW = LIM - BASE                                   # 0.32   the allowance for waves
R0 = 1.9                                             # the diamond's rim radius


# ---------------------------------------------------------------- act-specific plate drawing
def draw_wall_ticks(st, D, a=1.0, ngen=96, every=6, levels=(0.25, 0.45, 0.65, 0.85)):
    """Fine ticks on every `every`-th ray of the lower wall: the reading is the average over all the rays."""
    if a <= 0.002:
        return
    phis = np.linspace(0, TAU, ngen, endpoint=False)[::every]
    sk = np.array(levels)
    PHI, SK = np.meshgrid(phis, sk, indexing="ij")
    r = (D.eps + SK * (1 - D.eps)) * D.R
    P = np.stack([D.c[0] + r * np.cos(PHI), D.c[1] + r * np.sin(PHI), D.p[2] + r], -1)
    tang = np.stack([-np.sin(PHI), np.cos(PHI), 0 * PHI], -1)
    e = 0.05 * D.R
    st.segments((P - tang * e).reshape(-1, 3), (P + tang * e).reshape(-1, 3), RAY, width=0.004 * D.R,
                intensity=1.3 * a, world=True)


def big_packets(st, D, arr, a=1.0, which="lo"):
    """A graviton drawn bright on the wall. arr: list of (phi, s0, osc) where osc is the number of oscillations
    (1 = gentle hump, 2-3 = fine), matching the clock_solution cost model. Same height for all."""
    if a <= 0.002:
        return
    w, amp = 0.16, 0.13 * D.R
    for phi, s0, osc in arr:
        s = np.linspace(max(0.02, s0 - w), min(0.98, s0 + w), 80)
        env = np.exp(-0.5 * ((s - s0) / (w * 0.5)) ** 2)
        tang = np.array([-np.sin(phi), np.cos(phi), 0.0])
        prof = np.cos(np.pi * (s - s0) / w) if osc <= 1 else np.sin(np.pi * osc * (s - s0) / w)
        P = D.ray(phi, s, which, 0.0) + (amp * env * prof)[:, None] * tang
        st.strands(P, WAVE, width=0.012 * D.R, intensity=4.6 * a * (0.3 + 0.7 * env), world=True)


def flat_diamond(st, cx, cy, wd, hd, a=1.0, matter=None, mcol="#BFF6CF"):
    """A playing-card diamond drawn with four straight glowing rays on a flat plate (world = Manim coords):
    BLUE lower edges, TEAL upper edges, GOLD dots at the side corners. `matter` in [0,1] slides a bright
    blob across it along a 45-degree line (the reading does not move)."""
    if a <= 0.002:
        return
    top = np.array([cx, cy + hd, 0.0]); bot = np.array([cx, cy - hd, 0.0])
    lft = np.array([cx - wd, cy, 0.0]); rgt = np.array([cx + wd, cy, 0.0])
    st.strands(np.stack([bot, lft]), WALL_LO, width=0.028, intensity=2.6 * a, world=True)
    st.strands(np.stack([bot, rgt]), WALL_LO, width=0.028, intensity=2.6 * a, world=True)
    st.strands(np.stack([lft, top]), WALL_UP, width=0.028, intensity=2.6 * a, world=True)
    st.strands(np.stack([rgt, top]), WALL_UP, width=0.028, intensity=2.6 * a, world=True)
    st.points(np.stack([lft, rgt]), RIM, size=0.05, intensity=4.5 * a, world=True)
    if matter is not None:
        # a pulse crossing only the inside of the diamond, fading in and out so it never reaches a label
        p = lerp(np.array([cx - 0.55 * wd, cy - 0.68 * hd, 0.0]), np.array([cx + 0.55 * wd, cy + 0.68 * hd, 0.0]), matter)
        glow = np.sin(np.pi * clamp01(matter)) ** 0.7
        st.points(p[None], mcol, size=0.08, intensity=6.0 * a * glow, world=True)


class ActG(ActScene):
    ACT = "G"

    def build(self):
        T0, T1 = self.T0, self.T1

        # ============================================================ cue times (global seconds)
        g1_size, g1_limit = W("G1", "size"), W("G1", "limit")
        g2_big, g2_read, g2_caps, g2_dia, g2_allow = (W("G2", "bigger"), W("G2", "reading"), W("G2", "caps"),
                                                      W("G2", "diamond"), W("G2", "allowance"))
        g3_grav, g3_fine, g3_spend, g3_gentle = W("G3", "graviton"), W("G3", "fine"), W("G3", "spend"), W("G3", "gentle")
        g4_kinds, g4_each, g4_list, g4_state = W("G4", "kinds"), W("G4", "each"), W("G4", "listed"), W("G4", "state")
        g5_sketch, g5_fin = W("G5", "sketch"), W("G5", "finite")
        g6_single, g6_waves, g6_mat = W("G6", "single"), W("G6", "waves"), W("G6", "matter")
        g7_mat, g7_never = W("G7", "matter"), W("G7", "never")
        g8_tie, g8_fin = W("G8", "tie"), W("G8", "finite")

        # ============================================================ PLATE A — the full diamond (G1–G5)
        t_g0, t_g1 = g2_big - 0.2, g2_caps                       # grow the rim
        t_s0, t_s1 = g2_caps + 0.9, g2_dia + 1.4                 # shrink it back

        def Rt(t):
            return R0 * (1 + (BIG - 1) * pulse(t, t_g0, t_g1, t_s0, t_s1))

        tg, tf, tf2 = g3_grav - 0.2, g3_fine - 0.2, g3_spend - 0.1
        tf2_undo = g3_gentle - 0.35
        pk_off = lambda t: 1 - ramp(t, g4_kinds - 1.4, g4_kinds - 0.5)   # clear the gravitons before the shelf
        a_gentle = lambda t: ramp(t, tg, tg + 0.5) * pk_off(t)
        a_fine1 = lambda t: ramp(t, tf, tf + 0.5) * pk_off(t)
        a_fine2 = lambda t: ramp(t, tf2, tf2 + 0.4) * (1 - ramp(t, tf2_undo, tf2_undo + 0.5))
        a_ghost = lambda t: pulse(t, g1_size - 0.2, g1_size + 0.3, g1_size + 1.4, g1_size + 2.4)
        pan = lambda t: 3.6 * ramp(t, g4_kinds - 0.6, g4_kinds + 1.2)      # slide the diamond to the left third

        def drawA(t, st):
            dust(st)
            R = Rt(t)
            D = Diamond((0, 0, 0), R, 0.07)
            ag = a_ghost(t)
            if ag > 0.002:
                draw_diamond_lite(st, (0, 0, 0), R0 * BIG, a=0.45 * ag, gens=30, rim=1.0, width=0.005)
            draw_diamond(st, D, t, a=1.0, lo=1.0, up=1.0, rim=1.0, beads=0.45)
            draw_clock(st, D, phi=1.9, s=1.0, ticks=int(round(12 * R / R0)), a=1.0)
            draw_wall_ticks(st, D, a=0.9 * pulse(t, t_g0, t_g0 + 0.6, t_s0, t_s1))
            big_packets(st, D, [(0.20, 0.50, 1)], a=a_gentle(t))     # gentle, screen-left
            big_packets(st, D, [(1.50, 0.45, 2)], a=a_fine1(t))      # fine, screen-right
            af2 = a_fine2(t)
            if af2 > 0.002:
                big_packets(st, D, [(1.00, 0.62, 3)], a=af2)         # a finer one (rejected), centre

        def camA(t):
            az = 50 + 0.20 * (t - T0) + 3 * np.sin((t - T0) * 0.05)
            el = 16 + 1.5 * np.sin((t - T0) * 0.04)
            a = np.radians(az)
            tgt = np.array([0.0, 0.0, 0.25]) + pan(t) * np.array([-np.sin(a), np.cos(a), 0.0])  # target slides camera-right
            return orbit(az, el, 11.5, tuple(tgt), 30)

        plateA = plate3d(drawA, camA, mblur=2).track(self)
        self.add_plate(plateA, 1.0, run_time=0.5)
        tag = tag3d().to_corner(UR, buff=0.2)

        # ---- G1: the gauge at its wave-free level; a crimson limit some way above
        g = ClockGauge(label=r"reading")
        g.shift(RIGHT * 5.25)
        g.shift(UP * (-1.85 - g.track.get_start()[1]))
        g.vt.set_value(BASE)
        self.play(FadeIn(tag), FadeIn(g), run_time=0.45)
        lim = g.limit_line(LIM)                                  # crimson line + "limit"
        self.at(g1_limit - 0.2, FadeIn(lim), run_time=0.4)

        # the orange "spent by waves" band and the crimson overshoot, live on the gauge
        spent = Line(ORIGIN, UP * 0.001)
        spent_pulse = ValueTracker(0.0)                                              # brightens the band on «spends»

        def upd_spent(m, dt=0):
            v = g.vt.get_value()
            size = BASE + (LIM - BASE) * pulse(self.now(), t_g0, t_g1, t_s0, t_s1)   # gold = the reading from size alone
            lo, hi = g.point_of(size), g.point_of(min(v, LIM))                       # orange = only what waves spend
            if v > size + 2e-3 and np.linalg.norm(hi - lo) > 1e-3:
                m.put_start_and_end_on(lo, hi); m.set_stroke(WAVE, 8 + 13 * spent_pulse.get_value(), 1)
            else:
                m.set_stroke(WAVE, 8, 0)
        spent.add_updater(upd_spent)
        over = Line(ORIGIN, UP * 0.001)

        def upd_over(m, dt=0):
            v = g.vt.get_value()
            lo, hi = g.point_of(LIM), g.point_of(v)
            if v > LIM + 2e-3 and np.linalg.norm(hi - lo) > 1e-3:
                m.put_start_and_end_on(lo, hi); m.set_stroke(INF, 8, 1)
            else:
                m.set_stroke(INF, 8, 0)
        over.add_updater(upd_over)
        self.add(spent, over)

        # drive the gauge from global time so labels, flashes and the diamond stay in step (no blocking play)
        def rt_gauge(t):
            return (BASE
                    + (LIM - BASE) * pulse(t, t_g0, t_g1, t_s0, t_s1)              # G2: a bigger rim, a later reading
                    + (R_GENTLE - BASE) * ramp(t, tg, tg + 0.6)                    # a gentle graviton spends a little
                    + (R_FINE - R_GENTLE) * ramp(t, tf, tf + 0.6)                  # a fine one spends much more
                    + (R_2FINE - R_FINE) * pulse(t, tf2, tf2 + 0.4, tf2_undo, tf2_undo + 0.5))  # a second fine: rejected
        g.add_updater(lambda m, dt: m.vt.set_value(rt_gauge(self.now())))

        # ---- G2: a bigger rim, a longer wall, a later reading; the gap is the allowance
        avg = qual(r"reading = the average over all the rays").move_to(LEFT * 3.15 + DOWN * 0.95)  # clear of the lower tip
        eq328 = note(r"eq. (3.28)", 28).next_to(avg, DOWN, buff=0.12)
        self.at(g2_read - 0.2, FadeIn(avg), FadeIn(eq328), run_time=0.4)
        self.until(g2_caps)
        flash = glow_dot(INF, r=0.11).move_to(g.point_of(LIM))   # the crimson flash where growth stops
        self.play(FadeIn(flash, scale=0.4), run_time=0.22)
        self.play(FadeOut(flash), run_time=0.4)
        brk = self._bracket(g, BASE, LIM, r"allowance")
        self.at(g2_allow - 0.2, FadeIn(brk), FadeOut(avg), FadeOut(eq328), run_time=0.45)

        # ---- G3: every graviton spends some; fine ripples spend much more
        lab_g = backed(T(r"gentle", 36, color=WAVE))
        lab_f = backed(T(r"fine", 36, color=WAVE))
        follow(lab_g, plateA, Diamond((0, 0, 0), R0).ray(0.20, 0.50, "lo", 0.0), LEFT * 1.35 + UP * 0.2)   # left packet
        follow(lab_f, plateA, Diamond((0, 0, 0), R0).ray(1.50, 0.45, "lo", 0.0), RIGHT * 1.35 + UP * 0.2)  # right packet
        self.at(W("G3", "spends") - 0.1, spent_pulse.animate.set_value(1.0), rate_func=there_and_back, run_time=0.9)  # show the small spend
        self.at(g3_fine - 0.2, FadeIn(lab_f), run_time=0.5)
        cross = cross_mark(s=R0 * 0.78, color=INF, width=7).move_to(plateA.p2m(np.array([0, 0, 0.25])))
        self.at(tf2, Create(cross), run_time=0.5)                 # a rejected arrangement, over the limit
        self.at(tf2_undo, FadeOut(cross), FadeIn(lab_g), run_time=0.5)

        # ============================================================ G4 — only so many arrangements
        for m in (g, spent, over):
            m.clear_updaters()
        self.at(g4_kinds - 1.1, FadeOut(g), FadeOut(lim), FadeOut(brk), FadeOut(lab_f), FadeOut(lab_g),
                FadeOut(spent), FadeOut(over), run_time=0.5)

        shelf = self._shelf()
        self.at(g4_kinds - 0.2, FadeIn(shelf["box"]), LaggedStart(*[FadeIn(r) for r in shelf["rows"]], lag_ratio=0.25),
                run_time=0.9)
        self.at(g4_each - 0.2, LaggedStart(*[FadeIn(c) for c in shelf["counts"]], lag_ratio=0.2), run_time=1.0)

        cards = self._cards()
        self.at(g4_list - 0.6, FadeOut(shelf["box"]), *[FadeOut(x) for x in shelf["rows"] + shelf["counts"]],
                run_time=0.35)
        self.at(g4_list - 0.15, FadeIn(cards[0], scale=0.75), run_time=0.35)   # the first state lands on «listed»
        self.play(LaggedStart(*[FadeIn(c, scale=0.75) for c in cards[1:]], lag_ratio=0.2), run_time=g4_state - g4_list - 0.5)
        brace = Brace(cards[0], UP, buff=0.06).set_color(DIM)                  # one bracket, not three labels
        onestate = T(r"one state", 34, color=DIM).next_to(brace, UP, buff=0.06)
        tags = VGroup(brace, onestate)
        self.at(g4_state - 0.2, FadeIn(tags), run_time=0.5)

        # ============================================================ G5 — finite (the peak), honestly a sketch
        q1 = qual(r"a sketch: the paper's proof is by contradiction (its section 5.2)").move_to(DOWN * 1.55 + RIGHT * 0.4)
        q2 = qual(r"this picture follows its one-loop check at fixed rim size (appendix D.3)").next_to(q1, DOWN, buff=0.14)
        self.at(g5_sketch - 0.2, FadeIn(q1), FadeIn(q2), run_time=0.5)
        self.until(578.0)                                        # dim the supporting picture so the word can land
        self.dim_plate(plateA, 0.35, also=[cards.animate.set_opacity(0.5), tags.animate.set_opacity(0.45)])
        self.at(580.5, cards.animate.set_opacity(0.18), tags.animate.set_opacity(0.18), run_time=0.7)  # word stands alone
        finite = T(r"finite", 120, color=FIN).move_to(np.array([0.6, 1.0, 0]))
        self.at(g5_fin - 0.2, FadeIn(finite, scale=0.82), run_time=0.6)
        self.play(finite.animate.scale(1.08), rate_func=there_and_back, run_time=0.5)   # a brief glow/bounce
        # the word holds until the swap to the flat universe (G6)

        # ============================================================ G6–G7 — the flat (one-dimensional) universe
        flatL = {"cx": -0.9, "cy": 0.9}
        fx = lambda t: flatL["cx"] + (-3.0 - flatL["cx"]) * ramp(t, g7_mat - 0.9, g7_mat + 0.6)   # slide left in G7
        fmat = lambda t: (ramp(t, g6_mat, g6_mat + 3.6) if g6_mat - 0.1 <= t < g7_mat - 1.0 else None)

        def drawB(t, st):
            dust(st, a=0.6)
            cx = fx(t)
            flat_diamond(st, cx, flatL["cy"], 1.55, 1.9, a=1.0, matter=fmat(t))

        plateB = plate2d(drawB).track(self)
        swap_group = [FadeOut(x) for x in (cards, tags, q1, q2, finite, tag)]
        self.until(S1("G5") - 0.1)
        self.swap_plates(plateA, plateB, run_time=0.7, also=swap_group)

        il = illus().to_corner(UR, buff=0.2)
        self.play(FadeIn(il), run_time=0.3)
        gf = ClockGauge(height=2.4, label=r"reading").scale(0.9)
        gf.shift(RIGHT * 2.6 + UP * 0.1)                          # clear of the diamond's right corner dot
        gf.shift(UP * (-1.4 - gf.track.get_start()[1]))
        gf.vt.set_value(BASE)
        gf_lim = gf.limit_line(LIM)
        self.play(FadeIn(gf), FadeIn(gf_lim), run_time=0.45)
        lab1d = T(r"one dimension of space", 38).move_to(UP * 3.0 + LEFT * 0.9)
        self.at(g6_single - 0.2, FadeIn(lab1d), run_time=0.45)
        nowaves = note(r"no rings to stretch: no gravitational waves", 32).move_to(DOWN * 1.65)
        self.at(g6_waves - 0.2, FadeIn(nowaves), run_time=0.45)
        # on «matter» the blob crosses (plate); the gauge does not move — hold it
        self.until(g7_mat - 1.2)

        # ---- G7: the flat diamond's cards never stop; its count becomes infinity
        self.play(lab1d.animate.move_to(UP * 3.0 + LEFT * 3.4), FadeOut(nowaves),
                  gf.animate.shift(LEFT * 3.0), gf_lim.animate.shift(LEFT * 3.0), run_time=0.8)
        stream = self._matter_stream()
        self.at(g7_mat - 0.2, FadeIn(stream), run_time=0.5)
        q3 = qual(r"the paper shows this even with the matter held in one state").move_to(DOWN * 1.6 + RIGHT * 0.9)
        eq214 = note(r"eq. (2.14)", 28).next_to(q3, DOWN, buff=0.12)
        self.play(FadeIn(q3), FadeIn(eq214), run_time=0.45)
        inf_l = inf_sign(110, INF).move_to(np.array([3.45, -0.5, 0]))   # the count under the endless grid: never ends
        self.at(g7_never - 0.2, FadeIn(inf_l, scale=0.5), Flash(inf_l, color=INF, line_length=0.35, num_lines=14),
                run_time=0.6)

        # ============================================================ G8 — side by side: infinity vs finite
        # A full plate's alpha is uniform, so it would hide a plate behind it: tile the frame with two HALF plates.
        def drawLeft(t, st):
            dust(st, a=0.6)
            flat_diamond(st, -3.0, flatL["cy"], 1.55, 1.9, a=1.0)

        def drawR(t, st):
            dust(st, a=0.7)
            D = Diamond((0, 0, 0), R0, 0.07)
            draw_diamond(st, D, t, a=1.0, beads=0.4)
            draw_clock(st, D, phi=1.9, s=1.0, ticks=12, a=1.0)
            big_packets(st, D, [(1.00, 0.55, 2), (0.35, 0.42, 1), (1.55, 0.64, 2)], a=1.0)

        camR = lambda t: orbit(50 + 0.18 * (t - T0), 16, 11.5, (0, 0, 0.25), 30)
        flatLhalf = plate2d(drawLeft, px=(960, 850), width=FRAME_W / 2, center=BAND_CENTER + LEFT * FRAME_W / 4).track(self)
        threeDR = GLPlate(drawR, camR, px=(960, 850), width=FRAME_W / 2, center=BAND_CENTER + RIGHT * FRAME_W / 4,
                          mblur=2, **STAGE3D).track(self)
        stream.clear_updaters()
        self.until(T1 - 10.9)
        self.add(flatLhalf); self.bring_to_back(flatLhalf); flatLhalf.alpha_vt.set_value(1.0)
        self.add(threeDR); self.bring_to_back(threeDR)
        tagR = tag3d().to_corner(UR, buff=0.2)
        self.play(plateB.alpha_vt.animate.set_value(0.0), threeDR.alpha_vt.animate.set_value(1.0),
                  inf_l.animate.scale(140 / 110).move_to(np.array([-3.0, -1.5, 0])),   # grow to match "finite"'s height, under its diamond
                  FadeIn(tagR), FadeOut(il), FadeOut(q3), FadeOut(eq214), FadeOut(stream), run_time=0.7)
        self.remove(plateB)

        gr = ClockGauge(height=2.2, label=r"reading").scale(0.82)
        gr.shift(RIGHT * 5.9 + UP * 0.1)
        gr.shift(UP * (-1.2 - gr.track.get_start()[1]))
        gr.vt.set_value(R_FINE)
        pkt_pt = threeDR.p2m(Diamond((0, 0, 0), R0).ray(1.00, 0.55, "lo", 0.0))
        tie = Line(pkt_pt, gr.point_of(R_FINE)).set_stroke(WAVE, 4)
        tie_lab = T(r"waves move the clock", 36, color=WAVE)
        tie_lab.move_to(np.array([(pkt_pt[0] + gr.point_of(R_FINE)[0]) / 2, 2.55, 0]))   # clear of the diamond apex
        self.play(FadeIn(gr), run_time=0.4)
        self.at(g8_tie - 0.2, Create(tie), FadeIn(backed(tie_lab)), run_time=0.6)

        fin_r = T(r"finite", 96, color=FIN).move_to(np.array([3.3, -1.5, 0]))   # the full diamond's count: finite
        self.at(g8_fin - 0.2, FadeIn(fin_r, scale=0.82), Flash(inf_l, color=INF, line_length=0.35, num_lines=14),
                run_time=0.6)
        self.play(fin_r.animate.scale(1.07), rate_func=there_and_back, run_time=0.4)   # both counts land, level
        self.until(T1 - 0.9)
        # finish() fades everything (text and both half plates) to black at T1

    # ---------------------------------------------------------------- act-specific Manim pieces
    def _bracket(self, g, lo, hi, label):
        y0, y1 = g.point_of(lo), g.point_of(hi)
        x = y0[0] - 0.42
        br = VGroup(Line(y0 + LEFT * 0.26, [x, y0[1], 0]), Line([x, y0[1], 0], [x, y1[1], 0]),
                    Line([x, y1[1], 0], y1 + LEFT * 0.26)).set_stroke(WAVE, 3)
        tx = T(label, 36, color=WAVE).next_to(br, LEFT, buff=0.1)
        return VGroup(br, tx)

    def _shelf(self):
        """A shelf of kinds of packet from gentle to fine, each with a price bar; kinds dearer than the allowance
        greyed out; counters showing how many fit."""
        kinds = [(1, 0.010, 8), (2, 0.043, 7), (3, 0.103, 3), (4, 0.196, 1), (5, 0.337, 0)]
        box = card(4.4, 3.3, color=DIM, fill=0.92).move_to(RIGHT * 3.9 + UP * 0.9)
        head = T(r"kinds of graviton", 30, color=WHITE).move_to(box.get_top() + DOWN * 0.32)
        rows, counts = [], []
        top = box.get_top()[1] - 0.78
        pmax = kinds[-1][1]
        for i, (n, price, fit) in enumerate(kinds):
            y = top - i * 0.52
            ok = price <= ALLOW + 1e-9
            col = WAVE if ok else INF
            glyph = self._packet_glyph(n, col).move_to(np.array([box.get_left()[0] + 0.5, y, 0]))
            bar_bg = Line(ORIGIN, RIGHT * 1.6).set_stroke(FAINT, 3).move_to(np.array([box.get_center()[0] - 0.1, y, 0]), aligned_edge=LEFT)
            bl = 1.6 * min(price / pmax, 1.0)
            bar = Line(ORIGIN, RIGHT * max(bl, 0.03)).set_stroke(col, 6, 1.0 if ok else 0.55).move_to(bar_bg.get_left(), aligned_edge=LEFT)
            rows.append(VGroup(glyph, bar_bg, bar))
            cnt = T((r"$\times$" + str(fit)) if ok else r"$\times 0$", 30, color=col)
            cnt.move_to(np.array([box.get_right()[0] - 0.42, y, 0]))
            counts.append(cnt)
        return {"box": VGroup(box, head), "rows": rows, "counts": counts}

    def _packet_glyph(self, n, color, h=0.26):
        ys = np.linspace(-h, h, 48)
        env = np.exp(-0.5 * (ys / (h * 0.6)) ** 2)
        xs = 0.14 * env if n == 1 else 0.1 * env * np.sin(np.pi * n * (ys + h) / (2 * h))
        return VMobject().set_points_smoothly([[x, y, 0] for x, y in zip(xs, ys)]).set_stroke(color, 2.6)

    def _cards(self):
        g, f = "gentle", "fine"
        # 15 distinct, affordable arrangements; at most one fine each, so none is the gentle+fine+fine G3 struck out
        combos = [(), (g,), (g, g), (g, g, g), (g, g, g, g),
                  (g, g, g, g, g), (g, g, g, g, g, g), (f,), (g, f), (g, g, f),
                  (g, g, g, f), (g, g, g, g, f), (g, g, g, g, g, f), (g, g, g, g, g, g, g), (g, g, g, g, g, g, f)]
        cs = VGroup(*[packet_card(k, w=1.08, h=0.64) for k in combos])
        cs.arrange_in_grid(rows=3, cols=5, buff=(0.3, 0.66)).move_to(RIGHT * 2.35 + UP * 1.7)
        return cs

    def _ripple_inset(self):
        g = VGroup()
        for i, n in enumerate((2, 4, 8)):
            xs = np.linspace(-0.7, 0.7, 120)
            ys = 0.12 * np.sin(np.pi * n * (xs + 0.7) / 1.4)
            g.add(VMobject().set_points_smoothly([[x, y - i * 0.45, 0] for x, y in zip(xs, ys)]).set_stroke(WAVE, 2.4))
        return VGroup(card(1.9, 1.7, color=FAINT, fill=0.85), g)

    def _matter_stream(self):
        """A 3-column grid of flat-diamond cards (each with its own 1-4 matter pulses) that scrolls upward forever."""
        cols = [2.1, 3.45, 4.8]
        rows, rh, top = 6, 0.92, 3.4
        span = rows * rh
        cards = VGroup(*[self._matter_card((r * 3 + c) % 4 + 1) for r in range(rows) for c in range(3)])

        def upd(m, dt):
            off = ((self.now() - W("G7", "matter")) * 0.55) % rh
            for i, cd in enumerate(m):
                r, c = divmod(i, 3)
                y = top - r * rh + off
                if y > top + 0.1:
                    y -= span
                cd.move_to(np.array([cols[c], y, 0]))
                edge = min(3.5 - y, y - 0.6) / 0.5                   # visible only in the upper band (clear of the count)
                cd.set_opacity(float(np.clip(edge, 0.0, 1.0)))
        cards.add_updater(upd)
        return cards

    def _matter_card(self, k):
        w, h = 1.25, 0.8
        box = RoundedRectangle(corner_radius=0.08, width=w, height=h).set_stroke(DIM, 1.6).set_fill(PANEL, 0.9)
        top, bot, lft, rgt = UP * 0.26, DOWN * 0.26, LEFT * 0.34, RIGHT * 0.34
        lower = VGroup(Line(bot, lft), Line(bot, rgt)).set_stroke(WALL_LO, 2.4)
        upper = VGroup(Line(lft, top), Line(rgt, top)).set_stroke(WALL_UP, 2.4)
        xs = np.linspace(-0.16, 0.16, k) if k > 1 else [0.0]
        dots = VGroup(*[Dot(radius=0.05, color="#BFF6CF").move_to([x, -0.02, 0]) for x in xs])
        return VGroup(box, lower, upper, dots)
