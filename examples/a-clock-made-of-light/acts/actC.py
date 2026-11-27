"""Act C - diamond (162.29 - 241.87 s). The first full look at the signature object: a causal diamond woven from light,
built in front of the viewer, then its rim (the landmark) and its clock (ticks along one ray to the rim).
One 3D plate for the whole act; a slow orbit throughout; sharp tips (caps=0)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kit import *


class ActC(ActScene):
    ACT = "C"

    def build(self):
        T0, T1 = self.T0, self.T1
        R = 2.1
        D = Diamond((0, 0, 0.0), R, eps=0.07)
        PHI = float(np.radians(125))       # near-right flank, chosen so the ticks lie across the screen (not along the view)
        NTICK = 12

        # ---- cue times (global seconds)
        t_space, t_instead, t_single, t_light = W("C1", "space"), W("C1", "instead"), W("C1", "single"), W("C1", "light")
        t_one, t_later, t_spread, t_close = W("C2", "one"), W("C2", "later"), W("C2", "spreading"), W("C2", "closing")
        t_rim3, t_every, t_causal = W("C3", "rim"), W("C3", "everything"), W("C3", "causal")
        t_leaves, t_ring, t_sphere, t_landmark = W("C4", "leaves"), W("C4", "ring"), W("C4", "sphere"), W("C4", "landmark")
        t_clock, t_read = W("C5", "clock"), W("C5", "read")
        t_marked, t_evenly, t_ticks = W("C6", "marked"), W("C6", "evenly"), W("C6", "ticks")
        t_ruler, t_begins = W("C6", "ruler"), W("C6", "begins")
        t_rim7, t_reading = W("C7", "rim"), W("C7", "reading")

        # ---- camera: one plate, always drifting
        def az(t):
            return 48.0 + 0.85 * (t - T0)
        def el(t):
            return 12.5 + 2.0 * float(ramp(t, T0, T1))
        def cam(t):
            return orbit(az(t), el(t), 11.3, (0, 0, 0.05), fov=30.0)

        # ---- the ONE clock ramp: bead, ticks and gauge all read this, so they agree frame by frame.
        #      linear from «clock» (212.66) to «rim» (238.14): the bead leaves the tip at once and keeps moving to the rim.
        def s_of(t):
            return float(clamp01((t - t_clock) / (t_rim7 - t_clock)))

        def bump(t, t0, w):
            return float(np.exp(-((t - t0) / w) ** 2))

        def grow(t, t0, t1):
            """Ease-OUT ramp: visible motion straight away (unlike ramp's slow start), easing in to the end."""
            x = clamp01((t - t0) / max(t1 - t0, 1e-9))
            return float(1.0 - (1.0 - x) ** 2.2)

        # ---- a wandering worldline from p up to q, kept strictly timelike and inside the walls (precomputed once)
        zz = np.linspace(-R * 0.94, R * 0.94, 160)
        rr = (R - np.abs(zz)) * 0.33 * (0.6 + 0.4 * np.cos(1.5 * zz + 0.5))
        th = 0.85 * zz + 0.4
        for _ in range(4):
            xy = np.stack([rr * np.cos(th), rr * np.sin(th)], -1)
            slope = np.linalg.norm(np.gradient(xy, axis=0), axis=1) / np.maximum(np.abs(np.gradient(zz)), 1e-9)
            if slope.max() <= 0.85:
                break
            rr = rr * (0.85 / slope.max())
        assert slope.max() <= 0.9, f"wandering path not timelike ({slope.max():.2f})"
        PATH = np.stack([D.c[0] + rr * np.cos(th), D.c[1] + rr * np.sin(th), D.c[2] + zz], -1)

        # ---- tick geometry: k/NTICK along the ray as in draw_clock, but longer/brighter here so the rungs read clearly
        TANG = np.array([-np.sin(PHI), np.cos(PHI), 0.0])
        bunched_s = np.array([0.18, 0.24, 0.29, 0.42, 0.58, 0.72, 0.84])   # uneven, up the fainter mid/upper ray so they read
        even_s = np.arange(1, NTICK + 1) / NTICK

        def ticks(st, s_pos, s_now, color, a, inten=3.0, lenf=0.15):
            for sk in s_pos:
                if sk > s_now + 1e-6:
                    continue
                p = D.ray(PHI, float(sk), "lo")
                st.strands(np.stack([p - TANG * lenf * R / 2.4, p + TANG * lenf * R / 2.4]),
                           color, width=0.0065 * R, intensity=inten * a, world=True)

        # =========================================================== the plate: pure function of global time t
        def draw(t, st):
            dust(st)

            # C1 - a wide thin slice of "space at one moment" (present from the first word), dissolving slowly on "instead"
            a_slice = clamp01(ramp(t, T0, T0 + 1.0) - ramp(t, t_instead, t_instead + 2.6))
            if a_slice > 0.002:
                draw_floor(st, a=0.85 * a_slice, nx=9, ny=2, pitch=1.45)

            # C1 - a faint ghost of the diamond gathering out of light (fine rays), overlapping the dissolve (kills dead air)
            a_ghost = clamp01(ramp(t, t_single - 0.4, t_light) - ramp(t, t_one + 1.8, t_one + 2.6))
            if a_ghost > 0.002:
                fl = 0.82 + 0.18 * np.sin(5.0 * t)
                draw_diamond_lite(st, D.c, R, a=0.46 * a_ghost * fl, gens=26, rim=0.5, width=0.004)

            # the diamond proper: BLUE lower wall grows from p, TEAL upper wall grows down from q, meeting at the GOLD rim
            lo = grow(t, t_spread - 0.3, t_rim3 - 0.3)                          # visibly growing from ~0.3 s before the word
            up = grow(t, t_close - 0.3, t_rim3 - 0.3)
            a_dia = 1.0 - 0.30 * float(ramp(t, t_clock - 0.15, t_clock + 0.55))  # walls dim to 0.7 on «clock», over ~0.6 s
            rimb = float(ramp(t, t_rim3 - 0.2, t_rim3 + 0.8))
            rimb += 1.6 * bump(t, t_rim3, 0.34)                                 # ignites on "rim" (C3)
            rimb += 0.9 * (bump(t, t_landmark + 0.05, 0.26) + bump(t, t_landmark + 0.6, 0.26))  # pulses as landmark (C4)
            rimb += 1.9 * bump(t, t_rim7, 0.40)                                 # flash when the bead arrives (C7)
            rim_arg = rimb / max(a_dia, 0.25)                                   # keep the gold bright under the dim
            beads = 0.5 * float(ramp(t, t_every, t_every + 3.0))
            beads_lo = beads * (1.0 - 0.45 * float(ramp(t, t_clock, t_clock + 2.0)))  # thin out under the clock ray
            if lo > 0.002 or up > 0.002 or rimb > 0.002:
                draw_diamond(st, D, t=t, a=a_dia, lo=lo, up=up, rim=rim_arg, caps=0.0, gens=128,
                             beads=beads_lo, beads_up=beads, speed=0.16)

            # C2 - the two events and the line joining them
            ev_fade = 1.0 - 0.7 * float(ramp(t, t_spread, t_rim3 + 1.0))
            pa = float(ramp(t, t_one - 0.2, t_one + 0.4)) * ev_fade
            qa = float(ramp(t, t_later - 0.2, t_later + 0.4)) * ev_fade
            if pa > 0.002:
                st.points(D.p[None], "#FFFFFF", size=0.05, intensity=5.2 * pa, world=True)
            if qa > 0.002:
                st.points(D.q[None], "#FFFFFF", size=0.05, intensity=5.2 * qa, world=True)
            da = clamp01(ramp(t, t_one + 0.2, t_later + 0.6) - ramp(t, t_spread, t_rim3))
            if da > 0.002:
                zs = np.linspace(-R * 0.9, R * 0.9, 11)
                A = np.array([D.c + [0, 0, z - 0.11] for z in zs]); B = np.array([D.c + [0, 0, z + 0.11] for z in zs])
                st.segments(A, B, "#A9C6FF", width=0.005, intensity=1.4 * da, world=True)

            # C3 - a wandering worldline drawn from p up to q, inside the walls (bright against the wall; cleared before the clock)
            wf = clamp01(grow(t, t_every - 0.3, t_every + 3.3) - ramp(t, t_clock - 2.0, t_clock - 0.5))
            if wf > 0.002:
                k = max(2, int(wf * len(PATH)))
                st.strands(PATH[:k], "#EAE2FF", width=0.014, intensity=3.4 * wf, world=True)

            # C4 - the landmark: a white ray from a rim point to an interior event (echoes B4); gone before the clock
            la = clamp01(ramp(t, t_landmark - 0.15, t_landmark + 0.5) - ramp(t, t_clock - 1.3, t_clock - 0.4))
            if la > 0.002:
                rp = D.ray(np.radians(az(t) + 90.0), 1.0, "lo"); ip = np.array([0.0, 0.0, -0.25])
                st.strands(np.stack([rp, ip]), "#FFFFFF", width=0.009, intensity=2.4 * la, world=True)
                st.points(ip[None], "#FFFFFF", size=0.05, intensity=4.0 * la, world=True)

            # C5-C7 - the clock. On «clock» the WHOLE ray (tip -> rim) lights faintly in white; the bead and the brighter
            #         travelled part then climb it (same s_of as the gauge). ticks=0: ticks are timed separately below.
            s = s_of(t)
            full_a = float(ramp(t, t_clock - 0.35, t_clock + 0.25))
            if full_a > 0.002:
                draw_clock(st, D, phi=PHI, s=1.0, ticks=0, a=0.48 * full_a, bead=0.0)
            ray_a = float(ramp(t, t_clock - 0.2, t_clock + 0.5))
            if ray_a > 0.002 and s > 0.001:
                draw_clock(st, D, phi=PHI, s=max(s, 1e-3), ticks=0, a=ray_a, bead=1.0)

            # C6 - bunched, uneven grey ticks (clearly visible) that are struck out across the TICKS, then evenly spaced WHITE ones
            ab = clamp01(ramp(t, t_marked - 0.2, t_marked + 0.15) - ramp(t, t_marked + 0.8, t_marked + 1.15))
            if ab > 0.002:                                     # ungated (along the whole faint ray) so the grey rungs read clearly
                ticks(st, bunched_s, 1.0, "#BCC2CA", ab, inten=3.8, lenf=0.22)
                xo = bump(t, t_marked + 0.6, 0.26)
                if xo > 0.01:                                  # a crimson X laid across the uneven tick cluster, not the ray
                    a0 = D.ray(PHI, 0.16, "lo"); a1 = D.ray(PHI, 0.86, "lo"); e = TANG * 0.24 * R
                    st.strands(np.stack([a0 - e, a1 + e]), INF, width=0.009, intensity=2.9 * xo, world=True)
                    st.strands(np.stack([a0 + e, a1 - e]), INF, width=0.009, intensity=2.9 * xo, world=True)
            ae = float(ramp(t, t_marked + 0.75, t_evenly + 1.1))
            if ae > 0.002:
                ticks(st, even_s, s, RAY, ae)

            # C6 - a little ruler laid alongside the lower ray (parallel, just beside it), melting onto the even ticks
            ru = clamp01(ramp(t, t_ruler - 0.2, t_ruler + 0.2) - ramp(t, t_ruler + 1.0, t_ruler + 1.7))
            if ru > 0.002:
                off = TANG * 0.28 * R * (1.0 - 0.7 * float(ramp(t, t_ruler + 0.8, t_ruler + 1.6)))  # drifts onto the ray
                sa, sb = 0.06, 0.34
                st.strands(np.stack([D.ray(PHI, sa, "lo") + off, D.ray(PHI, sb, "lo") + off]), RAY, width=0.007, intensity=2.7 * ru, world=True)
                for sk in np.linspace(sa, sb, 7):
                    p = D.ray(PHI, float(sk), "lo") + off
                    st.strands(np.stack([p, p + TANG * 0.07 * R]), RAY, width=0.006, intensity=2.5 * ru, world=True)

            # C6 - "spacing set here": a small bracket marking the first tick interval at the base
            abk = float(ramp(t, t_begins - 0.2, t_begins + 0.6))
            if abk > 0.002:
                s0 = D.ray(PHI, 0.0, "lo"); s1 = D.ray(PHI, 1.0 / NTICK, "lo"); off = TANG * 0.16 * R
                st.strands(np.stack([s0, s0 + off]), RAY, width=0.006, intensity=2.2 * abk, world=True)
                st.strands(np.stack([s1, s1 + off]), RAY, width=0.006, intensity=2.2 * abk, world=True)
                st.strands(np.stack([s0 + off, s1 + off]), RAY, width=0.006, intensity=2.2 * abk, world=True)

        plate = plate3d(draw, cam, mblur=2).track(self)
        self.add_plate(plate, 1.0, run_time=0.6)
        tag = tag3d().to_corner(UR, buff=0.2)
        self.play(FadeIn(tag), run_time=0.4)

        # ---- C1: the slice label
        lab_space = backed(T(r"all of space at one moment", 36)).move_to(UP * 2.65)
        self.at(t_space - 0.2, FadeIn(lab_space), run_time=0.4)
        self.at(t_instead - 0.1, FadeOut(lab_space), run_time=0.4)

        # ---- C2: time axis, and the two events
        time_arrow = Arrow([-5.7, -1.5, 0], [-5.7, 2.6, 0], color=WHITE, buff=0, stroke_width=6)
        time_lab = T(r"time", 38).next_to(time_arrow, UP, buff=0.12)
        self.at(t_one - 0.3, GrowArrow(time_arrow), FadeIn(time_lab), run_time=0.5)

        lab_first = backed(T(r"first event", 34))
        follow(lab_first, plate, D.p, offset=LEFT * 1.35 + UP * 0.12)
        self.at(t_one + 0.4, FadeIn(lab_first), run_time=0.4)
        lab_second = backed(T(r"second event", 34))
        follow(lab_second, plate, D.q, offset=RIGHT * 1.45 + UP * 0.1)
        self.at(t_later + 0.1, FadeIn(lab_second), run_time=0.4)

        # ---- C3: the rim and the name
        rim_anchor = lambda tt: D.ray(np.radians(az(tt) + 90.0), 1.0, "lo")
        lab_rim = backed(T(r"rim", 40, color=GOLD))
        follow(lab_rim, plate, rim_anchor, offset=RIGHT * 0.6 + UP * 0.12)
        self.at(t_rim3 - 0.2, FadeIn(lab_rim), run_time=0.4)
        self.at(t_rim3 + 0.6, FadeOut(time_arrow), FadeOut(time_lab), run_time=0.5)

        lab_causal = T(r"causal diamond", 52).move_to(LEFT * 3.9 + UP * 3.05)
        self.at(t_causal - 0.2, FadeIn(lab_causal), run_time=0.5)
        self.at(196.80, FadeOut(lab_first), FadeOut(lab_second), run_time=0.5)

        # ---- C4: the ring is really a sphere; the landmark. (The "one dimension" note is dropped: the honesty tag says it.)
        inset_ring = Circle(radius=0.5).set_stroke(GOLD, 3).move_to(RIGHT * 4.55 + UP * 2.5)
        sphere_extra = VGroup(Ellipse(width=1.0, height=0.34), Ellipse(width=0.42, height=1.0),
                              Ellipse(width=0.78, height=0.62)).set_stroke(GOLD, 3, 0.85).move_to(inset_ring)
        self.at(t_ring - 0.2, FadeIn(inset_ring), run_time=0.4)
        self.at(t_sphere - 0.1, FadeIn(sphere_extra), inset_ring.animate.scale(1.12), run_time=0.5)
        self.at(t_sphere + 1.1, FadeOut(sphere_extra), inset_ring.animate.scale(1 / 1.12), run_time=0.5)

        rim_anchor_L = lambda tt: D.ray(np.radians(az(tt) - 90.0), 1.0, "lo")
        lab_landmark = backed(T(r"landmark", 38, color=GOLD))
        follow(lab_landmark, plate, rim_anchor_L, offset=LEFT * 1.1 + UP * 0.12)
        self.at(t_landmark - 0.25, FadeOut(lab_rim), FadeIn(lab_landmark), run_time=0.4)
        self.at(210.60, FadeOut(lab_landmark), FadeOut(inset_ring), run_time=0.5)
        self.at(212.00, FadeOut(lab_causal), run_time=0.4)

        # ---- C5: the gauge, driven in step with the bead from the SAME s_of
        g = ClockGauge(label=r"reading").move_to(RIGHT * 5.6 + UP * 0.6)
        self.until(t_read - 0.3)
        g.vt.set_value(0.93 * s_of(self.now()))
        g.vt.add_updater(lambda m, dt: m.set_value(0.93 * s_of(self.now())))
        self.add(g.vt)
        self.play(FadeIn(g), run_time=0.4)

        # ---- C6: the ruler (laid along the lower ray) and the even ticks are drawn in-plate; see draw().
        sp_note = backed(note(r"spacing set here", 30))
        follow(sp_note, plate, D.ray(PHI, 0.5 / NTICK, "lo"), offset=LEFT * 1.75 + UP * 0.08)
        self.at(t_begins - 0.2, FadeIn(sp_note), run_time=0.4)

        # ---- C7: the number of ticks to the rim is the reading of the clock
        lvl = g.point_of(0.93)
        reading = backed(VGroup(T(r"reading of", 38, color=GOLD), T(r"the clock", 38, color=GOLD)).arrange(DOWN, buff=0.08),
                         pad=0.14, opacity=0.82)
        reading.next_to(lvl, LEFT, buff=0.55)
        mark = Line(lvl + LEFT * 0.28, lvl + RIGHT * 0.3, color=GOLD, stroke_width=5)
        self.at(t_reading - 0.2, FadeIn(reading), Create(mark), run_time=0.5)
        # finish() runs automatically: fades the text and the plate to black at T1.
