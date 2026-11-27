"""Act E — quantum (301.41 – 397.21 s). Gravitons; a concrete start->end question with violet arrow chains; joining
diamonds cap to cap, one arrow per shared pattern; the claim that each chain stays under a fixed ceiling (Cauchy-Schwarz,
eq. 4.30). "Pattern" is always an arrangement of orange packets from the kit."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kit import *

LHALF = BAND_CENTER + LEFT * FRAME_W / 4
RHALF = BAND_CENTER + RIGHT * FRAME_W / 4
HPX = (960, 850)


# ---------------------------------------------------------------- the E8 chain: two unit vectors a, b in C^N; each chain
# arrow is conj(a_k)*b_k, so by Cauchy-Schwarz the sum of their lengths is <= ||a|| ||b|| = 1. The circle has radius 1.
def e8_chain(N=400, p=0.56, c1=0.045, seed=1, rot=1.15):
    """Decaying magnitudes and a slowly turning relative phase, so the chain (arrow k = conj(a_k)*b_k) curls outward and
    then keeps creeping and wandering near its limit as hundreds of ever smaller arrows arrive, never touching the
    radius-1 circle (Cauchy-Schwarz: the sum of the arrow lengths is at most ||a|| ||b|| = 1). a is real; b carries the
    phase. Verified: Sum|a|^2=Sum|b|^2=1, Sum|terms|=0.99, max|P|~0.64 (reached late, so the tip never stops moving)."""
    rng = np.random.default_rng(seed)
    k = np.arange(1, N + 1)
    ma = k ** -p * (0.8 + 0.4 * rng.random(N)); ma /= np.linalg.norm(ma)
    mb = k ** -p * (0.8 + 0.4 * rng.random(N)); mb /= np.linalg.norm(mb)
    phi = c1 * k + 0.5 * np.sin(0.05 * k) + rot
    a = ma.astype(complex)
    b = mb * np.exp(1j * phi)
    terms = np.conj(a) * b
    P = np.concatenate([[0.0 + 0j], np.cumsum(terms)])          # partial sums, P[0] = 0
    return a, b, terms, P


def wall_ring(st, D, s, which, col, I, w=0.006):
    """A thin horizontal ring on a diamond's wall at fraction s (a 'frame' round the pattern)."""
    r = (D.eps + s * (1 - D.eps)) * D.R
    z = D.p[2] + r if which == "lo" else D.q[2] - r
    st.strands(ring_pts([D.c[0], D.c[1], z], r, 120), col, width=w, intensity=I, world=True)


def draw_cap_pattern(st, R_cap, phase, a=1.0, color=WAVE, z_off=0.0):
    """Concentric orange ripples on the shared cap disc at z=0 (one 'pattern')."""
    if a <= 0.002: return
    c = np.array([0, 0, z_off], float)
    for rr in np.linspace(0.26, 1.0, 5):
        mod = 1.0 + 0.16 * np.sin(phase + rr * 6.3)
        I = 2.2 * a * (0.45 + 0.55 * np.sin(np.pi * rr))
        st.strands(ring_pts(c, R_cap * rr, 72, a=mod, b=1.0 / mod), color, width=0.009, intensity=I, world=True)


def chain_points(origin, vecs, n, scale):
    pts = [np.asarray(origin, float)[:2]]
    for v in vecs[:n]:
        pts.append(pts[-1] + np.asarray(v, float) * scale)
    return np.array(pts)


class ActE(ActScene):
    ACT = "E"

    def cross(self, add, drop, run_time=0.7, also=()):
        """Cross-dissolve: raise new plate(s) underneath at full brightness, fade old plate(s) out."""
        for p in add:
            self.add(p); self.bring_to_back(p); p.alpha_vt.set_value(1.0)
        anims = [p.alpha_vt.animate.set_value(0.0) for p in drop] + list(also)
        if anims: self.play(*anims, run_time=run_time)
        for p in drop:
            self.remove(p)

    def build(self):
        tag = backed(tag3d(), opacity=0.85).to_corner(UR, buff=0.2)

        # ============================================================ E1 — gravitons; no one definite pattern
        D1 = Diamond((0, 0, 0), 2.1)
        t_units, t_grav, t_def = W("E1", "units"), W("E1", "gravitons"), W("E1", "definite")
        gpt = D1.ray(0.15, 0.70, "lo")                        # the packet we tag "one graviton"

        def cam1(t):
            return orbit(34 + 2.0 * (t - 301.41), 17 - 2 * ramp(t, t_def, 313.0), 5.5, (0, 0, -1.0))

        def draw1(t, st):
            dust(st)
            draw_diamond(st, D1, t, a=1.0, lo=1.0, up=0.0, rim=0.35, beads=0.3)
            band = 1.0 - ramp(t, t_units, t_units + 1.1)
            if band > 0.002:                                  # the ORANGE stretching wrapped round the wall (from act D)
                r = (0.07 + 0.55 * 0.93) * D1.R
                wob = 1.0 + 0.14 * np.sin(2.4 * t)
                st.strands(ring_pts(D1.p + [0, 0, r], r, 160, a=wob, b=1.0 / wob), WAVE, width=0.012,
                           intensity=2.4 * band, world=True)
            pk = ramp(t, t_units - 0.1, t_units + 0.9) * (1.0 - ramp(t, t_def - 0.1, t_def + 0.9))
            if pk > 0.002:                                     # the one definite set, fading out at «definite»
                draw_packets(st, D1, ARRANGEMENTS[1], a=pk)
            gh = ramp(t, t_def - 0.1, t_def + 0.9)            # alternatives: four ghost arrangements take turns
            if gh > 0.002:
                period = 0.85
                ph = max(0.0, t - (t_def - 0.1)) / period
                cur, frac = int(ph) % 4, ph - int(ph)
                xf = clamp01((frac - 0.72) / 0.28)            # cross-fade the last 28% into the next
                draw_packets(st, D1, ARRANGEMENTS[cur], a=gh * 0.4 * (1.0 - xf))
                draw_packets(st, D1, ARRANGEMENTS[(cur + 1) % 4], a=gh * 0.4 * xf)

        p1 = plate3d(draw1, cam1, mblur=2).track(self)
        self.add_plate(p1, 1.0, run_time=0.6)
        self.play(FadeIn(tag), run_time=0.4)
        gl = backed(T(r"one graviton", 36, color=WAVE))
        follow(gl, p1, gpt, UP * 0.52 + LEFT * 0.1)
        self.at(t_grav - 0.2, FadeIn(gl), run_time=0.4)
        self.at(t_def - 0.15, FadeOut(gl), run_time=0.35)     # drop the tag as the alternatives take over
        self.until(313.08)

        # ============================================================ E2 — a concrete question: start -> end
        D2 = Diamond((0, 0, 0), 2.1)
        t_low, t_upp, t_lik = W("E2", "lower"), W("E2", "upper"), W("E2", "likely")
        start_pt = D2.ray(0.5, 0.55, "lo")
        end_pt = D2.ray(2.3, 0.55, "up")

        def cam2(t):                                          # full plate, centred, large
            return orbit(36 + 1.8 * (t - 313.8), 13.0, 8.9, (0, 0, 0))

        def draw2a(t, st):
            dust(st)
            draw_diamond(st, D2, t, a=1.0, lo=1.0, up=1.0, rim=1.0, beads=0.22, beads_up=0.22)
            fr_lo = ramp(t, t_low - 0.1, t_low + 0.7)
            if fr_lo > 0.002:
                draw_packets(st, D2, ARRANGEMENTS[2], a=fr_lo)
                wall_ring(st, D2, 0.55, "lo", "#FFFFFF", 1.3 * fr_lo)
            fr_up = ramp(t, t_upp - 0.1, t_upp + 0.7)
            if fr_up > 0.002:
                draw_packets(st, D2, ARRANGEMENTS[4], a=fr_up, which="up")
                wall_ring(st, D2, 0.55, "up", "#FFFFFF", 1.3 * fr_up)

        p2full = plate3d(draw2a, cam2, mblur=2).track(self)
        self.cross([p2full], [p1], run_time=0.62)

        s_lab = backed(T(r"start", 38, color="#FFFFFF"))
        follow(s_lab, p2full, start_pt, LEFT * 0.75 + DOWN * 0.1)
        self.at(t_low - 0.2, FadeIn(s_lab), run_time=0.4)

        cbox = RoundedRectangle(corner_radius=0.1, width=1.3, height=2.0).set_stroke(DIM, 1.8).set_fill(PANEL, 0.4)
        cbox.move_to([5.5, 1.9, 0])
        clab = T(r"chance", 34).next_to(cbox, UP, buff=0.16)
        qmk = T(r"?", 46).move_to(cbox)
        self.at(t_lik - 0.2, FadeIn(cbox), FadeIn(clab), FadeIn(qmk), run_time=0.4)

        e_lab = backed(T(r"end", 38, color="#FFFFFF"))
        follow(e_lab, p2full, end_pt, RIGHT * 0.72 + UP * 0.1)
        self.at(t_upp - 0.2, FadeIn(e_lab), run_time=0.4)
        self.until(322.9)

        # ============================================================ E3 — an arrow for every way; longer total = chance
        t_evy, t_arw, t_tot, t_chn = W("E3", "every"), W("E3", "arrow"), W("E3", "total"), W("E3", "chance")
        ang3 = np.radians([46, 61, 76, 91, 106])              # a gentle arc: distinct from the straight white chord
        len3 = np.array([0.82, 0.80, 0.84, 0.80, 0.82])
        vecs3 = np.stack([len3 * np.cos(ang3), len3 * np.sin(ang3)], 1)
        anc3 = np.array([[2.0, 2.5], [3.3, 2.7], [4.5, 2.3], [2.6, 1.0], [4.0, 1.1]])
        origin3 = np.array([1.3, -0.9])
        tails3 = origin3 + np.concatenate([[[0, 0]], np.cumsum(vecs3, 0)[:-1]], 0)
        total3 = vecs3.sum(0)

        def cam2L(t):                                         # left half plate, diamond centred in it
            return orbit(36 + 1.8 * (t - 313.8), 12.5, 10.2, (0, 0, 0))

        def draw2b(t, st):                                    # diamond + faint ghost ways inside it
            draw2a(t, st)
            gw = ramp(t, t_evy - 0.1, t_evy + 1.0) * (1.0 - ramp(t, 332.4, 333.4))
            if gw > 0.002:
                for i in range(5):
                    ph = 0.4 + i * (TAU / 5)
                    draw_packets(st, D2, [(ph, 0.5 + 0.03 * i, "fine" if i % 2 else "gentle")], a=gw * 0.5)

        def draw3r(t, st):                                    # violet arrows on the right flat plate
            fade = 1.0 - ramp(t, 332.9, 333.7)
            if fade <= 0.002: return
            ch = ramp(t, t_arw - 0.15, t_arw + 1.0)
            app = ramp(t, t_evy - 0.1, t_evy + 0.8)
            if app <= 0.002: return
            for i in range(5):
                tail = lerp(anc3[i], tails3[i], ch)
                g_arrow(st, tail, tail + vecs3[i], color=GHOST, width=0.032, intensity=2.3, head=0.26, alpha=app * fade)
            tt = ramp(t, t_tot, t_tot + 0.9)
            if tt > 0.002:
                g_arrow(st, origin3, origin3 + total3, color="#FFFFFF", width=0.038, intensity=2.7, head=0.18, alpha=tt * fade)

        p2L = plate3d(draw2b, cam2L, mblur=2, px=HPX, width=FRAME_W / 2, center=LHALF).track(self)
        p2r = plate2d(draw3r, px=HPX, width=FRAME_W / 2, center=RHALF).track(self)
        self.until(323.1)
        self.cross([p2L, p2r], [p2full], run_time=0.62, also=[FadeOut(s_lab), FadeOut(e_lab)])

        self.until(t_chn - 0.2)
        L = float(np.linalg.norm(total3))
        bh = min(1.55, 0.4 * L * L + 0.14)
        bar = Rectangle(width=0.66, height=bh).set_stroke(width=0).set_fill(GHOST, 0.95)
        bar.move_to([5.55, cbox.get_bottom()[1] + bh / 2 + 0.08, 0])
        self.play(FadeOut(qmk), run_time=0.25)
        self.play(GrowFromEdge(bar, DOWN), run_time=0.7)

        # ============================================================ E4 — different patterns, different readings
        t_dif, t_many = W("E4", "different"), W("E4", "many")
        rims4 = [-0.55, -0.18, 0.2, 0.52]

        def cam4(t):                                          # full plate, centred, camera pushes in through E4
            return orbit(40 + 1.6 * (t - 334.0), 15.0, 9.3 - 0.9 * ramp(t, t_dif, t_dif + 4.0), (0, 0, -0.1))

        def draw4(t, st):
            dust(st)
            draw_diamond(st, D2, t, a=1.0, lo=1.0, up=0.0, rim=0.0, beads=0.22)
            draw_diamond(st, D2, t, a=0.42, lo=0.0, up=1.0, rim=0.0)       # faint upper wall, fills the band
            gw = ramp(t, t_dif - 0.15, t_dif + 1.0)
            for i, z in enumerate(rims4):                     # ghost rims at different heights = different readings
                br = 0.5 + 0.5 * np.sin(0.9 * t + i * 1.6)
                st.strands(ring_pts([0, 0, z], 0.55 * D2.R + 0.06 * i, 120), RIM, width=0.0092,
                           intensity=2.7 * gw * (0.4 + 0.5 * br), world=True)

        p4 = plate3d(draw4, cam4, mblur=2).track(self)
        g = ClockGauge(label=r"readings").move_to([5.55, 0.2, 0])
        g.fill.set_opacity(0); g.marker.set_opacity(0)
        levels = VGroup()
        for v in [0.74, 0.92, 1.1, 1.3]:
            pp = g.point_of(v)
            levels.add(Line(pp + LEFT * 0.16, pp + RIGHT * 0.5, color=RIM, stroke_width=6).set_opacity(0.9))
        self.until(333.45)
        self.cross([p4], [p2L, p2r], run_time=0.5, also=[FadeOut(bar), FadeOut(cbox), FadeOut(clab)])
        self.play(FadeIn(g), run_time=0.4)
        self.at(t_many - 0.25, FadeIn(levels), run_time=0.45)
        self.until(341.37)

        # ============================================================ E5 — slice the tips, join cap to cap
        R5 = 1.4
        zc = R5 * (1 - 0.22)                                   # each cap sits at z=0 once joined
        t_sli, t_joi, t_pat, t_sam = W("E5", "slices"), W("E5", "joins"), W("E5", "pattern"), W("E5", "same")

        def cam5(t):
            push = ramp(t, t_pat - 0.4, t_sam + 0.7)          # push right in on the join at «pattern»
            d = 12.0 - 7.5 * push                             # 12.0 (both diamonds whole) -> 4.5 (big join)
            el = 13 + 15 * push                               # look down into the join to separate the two discs
            return orbit(28 + 1.5 * (t - 342.0), el, d, (0, 0, 0))

        def draw5(t, st):
            dust(st)
            jn = ramp(t, t_joi - 0.1, t_joi + 1.3)
            Dl = Diamond((0, 0, lerp(-1.55, -zc, jn)), R5, eps=0.22)
            Du = Diamond((0, 0, lerp(1.72, zc, jn)), R5, eps=0.22)
            cap = ramp(t, t_sli - 0.1, t_sli + 1.3)
            draw_diamond(st, Dl, t, a=1.0, lo=1.0, up=1.0, rim=0.8, caps=cap, beads=0.2, beads_up=0.2)
            draw_diamond(st, Du, t, a=1.0, lo=1.0, up=1.0, rim=0.8, caps=cap, beads=0.2, beads_up=0.2)
            if cap > 0.02 and jn < 0.98:                      # the sliced-off tips drift away and fade
                a_drift = cap * (1.0 - jn)
                dz = 0.7 * ramp(t, t_sli, t_sli + 1.6)
                st.strands(Dl.cap("up", frac=1.0) + [0, 0, dz], "#FFFFFF", width=0.007, intensity=1.3 * a_drift, world=True)
                st.strands(Du.cap("lo", frac=1.0) - [0, 0, dz], "#FFFFFF", width=0.007, intensity=1.3 * a_drift, world=True)
            if jn > 0.55:                                     # the shared cap: two views (above, below) with ripples
                pa = ramp(t, t_pat - 0.1, t_pat + 0.9)
                match = ramp(t, t_sam - 0.25, t_sam + 0.25)
                sep = 0.52 * (1.0 - match)                    # the two discs slide together on «same»
                dphase = (1.0 - match) * 1.8                  # different patterns until they match
                Rc = 0.22 * R5
                for zsub, ph in ((+sep, 0.7 + dphase), (-sep, 0.7)):
                    draw_cap_pattern(st, Rc, ph, a=pa, color=WAVE, z_off=zsub)
                    st.strands(ring_pts([0, 0, zsub], Rc, 72), WAVE, width=0.012, intensity=2.3 * pa, world=True)
                mis = pa * (1.0 - match)
                if mis > 0.02:                                # CRIMSON flash where the two differ
                    fl = 0.5 + 0.5 * np.sin(7.0 * t)
                    st.strands(ring_pts([0, 0, 0], Rc * 1.18, 72), INF, width=0.017, intensity=3.2 * mis * fl, world=True)
                wh = ramp(t, t_sam - 0.05, t_sam + 0.3) * np.exp(-max(0.0, t - (t_sam + 0.35)) / 0.6)
                if wh > 0.02:                                 # WHITE lock pulse
                    st.strands(ring_pts([0, 0, 0], Rc * 1.25, 80), "#FFFFFF", width=0.022, intensity=4.0 * wh, world=True)

        p5 = plate3d(draw5, cam5, mblur=2).track(self)
        self.cross([p5], [p4], run_time=0.62, also=[FadeOut(g), FadeOut(levels)])
        self.until(354.7)

        # ============================================================ E6 — every cap pattern = one more arrow
        Dlo = Diamond((0, 0, -zc), R5, eps=0.22)
        Dup = Diamond((0, 0, zc), R5, eps=0.22)
        t_way, t_arw6 = W("E6", "way"), W("E6", "arrow")
        INSET = np.array([0.0, 2.45])                         # the shared cap, shown large in the upper middle
        rng6 = np.random.default_rng(5)
        ang6 = np.radians(72) + np.cumsum(rng6.uniform(0.05, 0.32, 22))
        len6 = np.linspace(0.42, 0.18, 22) * rng6.uniform(0.85, 1.1, 22)
        vecs6 = np.stack([-len6 * np.cos(ang6), len6 * np.sin(ang6)], 1)   # curls up-right in the right half
        origin6 = np.array([1.1, -1.35])

        def cap_idx(t):
            return max(0, int((t - 355.2) / 0.55))            # the shared cap runs through a new pattern every ~0.55 s

        def cam6(t):
            return orbit(33 + 1.4 * (t - 355.4), 12.0, 10.6, (0, 0, 0.1))

        def draw6(t, st):
            dust(st)
            draw_diamond(st, Dlo, t, a=1.0, lo=1.0, up=1.0, rim=0.8, caps=1.0, beads=0.2, beads_up=0.2)
            draw_diamond(st, Dup, t, a=1.0, lo=1.0, up=1.0, rim=0.8, caps=1.0, beads=0.2, beads_up=0.2)
            draw_packets(st, Dlo, ARRANGEMENTS[2], a=0.55)                 # START: fixed, as in E2
            draw_packets(st, Dup, ARRANGEMENTS[4], a=0.55, which="up")     # END: fixed, as in E2
            draw_cap_pattern(st, 0.22 * R5, 0.5 + cap_idx(t) * 1.37, a=1.0, color=WAVE)   # the small real cap (changing)
            wy = ramp(t, t_way - 0.1, t_way + 0.8)
            if wy > 0.002:                                    # a route start -> cap -> end
                sp = Dlo.ray(0.5, 0.55, "lo"); ep = Dup.ray(2.3, 0.55, "up")
                st.strands(np.stack([sp, [0, 0, 0.0], ep]), GHOST, width=0.01, intensity=2.0 * wy, world=True)
                st.points(np.stack([sp, ep]), "#FFFFFF", size=0.04, intensity=4.0 * wy, world=True)

        def draw6cap(t, st):                                  # the shared cap as a large circular inset
            phase = 0.5 + cap_idx(t) * 1.37
            st.strands(ring_pts([INSET[0], INSET[1], 0], 1.0, 160), "#FFFFFF", width=0.022, intensity=2.1, world=True)
            for j, rr in enumerate(np.linspace(0.16, 0.86, 6)):
                mod = 1.0 + 0.22 * np.sin(phase + rr * 6.5 + j)
                rot = 0.4 * np.sin(phase * 1.3 + j * 1.1)
                I = 2.7 * (0.4 + 0.6 * np.sin(np.pi * rr))
                st.strands(ring_pts([INSET[0], INSET[1], 0], rr, 72, a=mod, b=1.0 / mod, rot=rot), WAVE, width=0.016, intensity=I, world=True)

        def draw6r(t, st):                                    # one violet arrow per cap pattern, from the first frame of E6
            n = min(cap_idx(t) + 1, len(vecs6))
            pts = chain_points(origin6, vecs6, n, 1.0)
            for i in range(n):
                g_arrow(st, pts[i], pts[i + 1], color=GHOST, width=0.028, intensity=2.3, head=0.24)

        p6 = plate3d(draw6, cam6, mblur=2, px=HPX, width=FRAME_W / 2, center=LHALF).track(self)
        p6r = plate2d(draw6r, px=HPX, width=FRAME_W / 2, center=RHALF).track(self)
        p6cap = plate2d(draw6cap, px=(520, 520), width=2.3, center=[INSET[0], INSET[1], 0]).track(self)
        leader = Line(ORIGIN, ORIGIN).set_stroke(DIM, 2.5)

        def upd_leader(m, dt):
            tip = p6.p2m(np.array([0, 0, 0.0]))
            m.put_start_and_end_on(np.array([INSET[0], INSET[1] - 1.02, 0]), np.array([tip[0], tip[1] + 0.05, 0]))
        leader.add_updater(upd_leader)
        s6 = backed(T(r"start", 36, color="#FFFFFF")); follow(s6, p6, Dlo.ray(0.5, 0.55, "lo"), LEFT * 0.5 + DOWN * 0.2)
        e6 = backed(T(r"end", 36, color="#FFFFFF")); follow(e6, p6, Dup.ray(2.3, 0.55, "up"), LEFT * 0.45 + UP * 0.2)
        self.add(p6cap)                                       # on top of p6/p6r (only overlaps their black top-centre)
        self.until(354.79)
        self.cross([p6, p6r], [p5], run_time=0.62,
                   also=[FadeIn(s6), FadeIn(e6), FadeIn(leader), p6cap.alpha_vt.animate.set_value(1.0)])
        self.until(367.4)

        # ============================================================ E7 — a wall of diamonds; joins glint
        RW = 0.85
        centres = wall_centres(nx=4, nz=4, R=RW)
        t_rep, t_cap, t_rim = W("E7", "repeating"), W("E7", "cap"), W("E7", "rim")
        tops, bots = centres + [0, 0, RW], centres + [0, 0, -RW]
        tt_j = np.array([p for p in tops if np.linalg.norm(bots - p, axis=1).min() < 1e-4])   # cap-to-cap (time) joins
        rr_j = np.array([(centres[i] + centres[j]) / 2 for i in range(len(centres)) for j in range(i + 1, len(centres))
                         if abs(centres[i][2] - centres[j][2]) < 1e-4 and abs(abs(centres[i][0] - centres[j][0]) - 2 * RW) < 1e-4])

        def cam7(t):
            d = 8.0 + 4.6 * ramp(t, t_rep - 0.2, 373.0) + 2.6 * ramp(t, 374.0, 379.8)   # reveal, then a slow further pull-back
            return orbit(70 + 1.6 * (t - 368.1), 15.0, d, (0, 0, -0.35))

        def draw7(t, st):
            dust(st)
            for c in centres:
                draw_diamond_lite(st, c, RW, a=0.85, gens=18, rim=0.9)
            sweep_z = lerp(tt_j[:, 2].min() - 0.25, tt_j[:, 2].max() + 0.25, ramp(t, t_cap - 0.1, 372.0))
            wz = np.exp(-0.5 * ((tt_j[:, 2] - sweep_z) / 0.22) ** 2) * (1.0 - ramp(t, 371.7, 372.3))   # WHITE sweep up, cap-to-cap, ends by 372
            mw = wz > 0.06
            if mw.any():
                st.points(tt_j[mw], "#FFFFFF", size=0.055, intensity=5.5 * wz[mw], world=True)
            fx = lerp(rr_j[:, 0].min() - 0.4, rr_j[:, 0].max() + 0.4, ramp(t, t_rim - 0.1, t_rim + 2.8))
            fw = np.exp(-0.5 * ((rr_j[:, 0] - fx) / 0.55) ** 2) * ramp(t, t_rim - 0.2, t_rim + 0.25)     # rim-to-rim flare on «rim»
            mf = fw > 0.06
            if mf.any():                                      # bright WHITE-GOLD pulse, sweeping across, x3 the gold rims
                st.points(rr_j[mf], "#FFF0C8", size=0.062, intensity=7.5 * fw[mf], world=True)
            st.points(np.vstack([tt_j, rr_j]), GHOST, size=0.028, intensity=1.5, world=True)     # each join's own little chain

        p7 = plate3d(draw7, cam7, mblur=1).track(self)
        self.until(367.49)
        self.cross([p7], [p6, p6r, p6cap], run_time=0.62, also=[FadeOut(s6), FadeOut(e6), FadeOut(leader)])
        self.until(379.8)

        # ============================================================ E8 — the chain stays under a fixed ceiling
        a8, b8, terms8, P8 = e8_chain()
        N = len(terms8)
        t_ceil, t_chan, t_how = W("E8", "ceiling"), W("E8", "chances"), W("E8", "however")

        def geom(t):                                          # centred + large until «chances», then slides left and
            s = ramp(t, t_chan, t_chan + 0.9)                 # shrinks to its final place as the bars arrive
            return lerp(0.0, -3.3, s), lerp(0.75, 0.82, s), lerp(2.2, 1.85, s)

        def n_at(t):                                          # the chain keeps receiving arrows from ~381 to ~395:
            big = lerp(1, 14, ramp(t, 381.0, 386.0))          #   the first 14 arrive big and arrow-shaped (381-386),
            stream = (N - 14) * clamp01((t - 386.0) / 9.0)    #   then hundreds of ever smaller ones stream in steadily
            return int(round(min(big + stream, N)))

        def draw8(t, st):
            cx, cy, sc = geom(t)
            pulse = 1.0 + 0.09 * np.sin(2.3 * t)              # a gentle glow pulse keeps the whole diagram alive
            ca = 0.4 + 0.6 * ramp(t, t_ceil - 0.15, t_ceil + 0.7)   # the radius-1 boundary: faint from the start, named at «ceiling»
            st.strands(ring_pts([cx, cy, 0], sc, 240), "#FFFFFF", width=0.018, intensity=2.8 * ca * pulse, world=True)
            nshow = max(1, min(n_at(t), N))
            pts = P3(cx + sc * P8[:nshow + 1].real, cy + sc * P8[:nshow + 1].imag)
            st.strands(pts, GHOST, width=0.02, intensity=1.9 * pulse, world=True)    # the settled chain, dimmer
            h0 = max(0, nshow - 20)
            if nshow - h0 >= 2:                               # a bright head keeps moving on the newest ~20 arrows
                st.strands(pts[h0:], "#E4D4FF", width=0.028, intensity=3.6 * pulse, world=True)
            for i in range(min(nshow, 12)):                   # the first dozen arrive big and arrow-shaped
                g_arrow(st, pts[i][:2], pts[i + 1][:2], color=GHOST, width=0.036, intensity=2.9, head=0.32)
            st.points(pts[nshow][None], "#FFFFFF", size=0.05, intensity=5.5 * pulse, world=True)   # the creeping tip
            g_dot(st, [cx, cy], "#FFFFFF", size=0.05, intensity=4.5)

        p8 = plate2d(draw8).track(self)
        illu = illus().to_corner(UR, buff=0.2)
        self.until(379.87)
        self.cross([p8], [p7], run_time=0.62, also=[FadeOut(tag), FadeIn(illu)])

        def place_ceil(m, dt):
            cx, cy, sc = geom(self.now()); m.move_to([cx, cy + sc + 0.4, 0])
        ceil_lab = backed(T(r"ceiling", 40, color="#FFFFFF")).move_to([0.0, 0.75 + 2.2 + 0.4, 0])
        ceil_lab.add_updater(place_ceil)
        self.at(t_ceil - 0.2, FadeIn(ceil_lab), run_time=0.45)

        # a live counter that races up as more and more patterns are included
        pat_t = T(r"patterns included:", 34).move_to([-0.72, 0.75 - 2.2 - 0.22, 0])
        pat_n = Integer(int(n_at(t_how - 0.2)), font_size=46, edge_to_fix=LEFT).next_to(pat_t, RIGHT, buff=0.26)

        def place_pat_t(m, dt):
            cx, cy, sc = geom(self.now()); m.move_to([cx - 0.72, cy - sc - 0.22, 0])

        def place_pat_n(m, dt):
            m.set_value(int(n_at(self.now()))); m.next_to(pat_t, RIGHT, buff=0.26)
        pat_t.add_updater(place_pat_t); pat_n.add_updater(place_pat_n)
        self.at(t_how - 0.2, FadeIn(pat_t), FadeIn(pat_n), run_time=0.4)

        eq1 = M(r"\sum_\alpha\big|\langle\phi|U_2|e_\alpha\rangle\langle e_\alpha|U_1|\psi\rangle\big|"
                r"\ \le\ \sqrt{\langle\phi|\phi\rangle\langle\psi|\psi\rangle}", 32, color="#FFFFFF")
        eqc = note(r"eq.~(4.30)", 28)
        eqg = VGroup(eq1, eqc).arrange(RIGHT, buff=0.35)
        if eqg.width > 7.2: eqg.scale_to_fit_width(7.2)
        eqb = backed(eqg, pad=0.14, opacity=0.82).move_to([-0.3, -1.9, 0])   # fades in after the slide frees the centre

        # two short rows of bars: the first 14 of |a_k|^2 and |b_k|^2; each full list adds up to 1
        def bar_row(vals, ybase, color):
            vv = np.abs(vals[:14]) ** 2
            hmax = vv.max()
            row = VGroup()
            x0, w, gap = 1.4, 0.26, 0.05
            for i, v in enumerate(vv):
                h = 0.08 + 0.95 * v / hmax
                r = Rectangle(width=w, height=h).set_stroke(width=0).set_fill(color, 0.92)
                r.move_to([x0 + i * (w + gap) + w / 2, ybase + h / 2, 0])
                row.add(r)
            br = Brace(row, UP, buff=0.1).set_color(DIM)
            lab = T(r"adds up to 1", 34, color=HIST).next_to(br, UP, buff=0.08)
            return VGroup(row, br, lab)

        rowA = bar_row(a8, 0.65, GHOST)
        rowB = bar_row(b8, -1.35, WAVE)
        self.at(t_chan - 0.2, FadeIn(rowA), run_time=0.45)
        self.play(FadeIn(rowB), run_time=0.4)
        self.at(394.9, FadeIn(eqb), run_time=0.4)
        self.until(396.3)
        # finish() runs automatically
