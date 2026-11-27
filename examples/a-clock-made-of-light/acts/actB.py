"""Act B — the problem. Window 77.05-162.29 s (global).

B1-B2: the one quantum idea — a VIOLET arrow for every way; scattered arrows cancel (rare), aligned arrows add to a long
total (likely), read on a chance meter. Flat plate, glowing routes and arrows filling the whole band, WHITE totals.
B3-B4: for gravity the "ways" are whole patterns of cones, so the grid comes in many ghost versions; a GOLD ring (the
landmark) fixes it. One full 3D plate with an act-local `cone_patch` (the kit's cone_field is a single centred floor).
B5: two bold gravitational-wave bands cross a dimmed floor of cones and bounce.
B6-B7: a swarm of tiny VIOLET arrows sorts into three large trays; the first two pour in fine, the third flares CRIMSON
and gives infinity (Goroff & Sagnotti, 1986).

The kit is frozen; helpers it lacks (`cone_patch`, `_warp`, `patch_crossing`, swarm, `big_tray`, `meter`, `bold_front`)
live here.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kit import *
import numpy as np


# ---------------------------------------------------------------- act-local helpers (the kit lacks a side-by-side,
# warpable patch of cones; cone_field is one centred floor). Our own schematic of "a grid of cones in many versions".
def _warp(Xf, Yf, k, t, ghosts, amp=0.55):
    """A smooth in-plane displacement of ghost copy k (local grid coords Xf, Yf). Deterministic, different per copy, so
    the same crossing sits in a different place on each ghost. Scaled by `ghosts`."""
    s = 0.25 * np.sin(0.20 * (t - 103.84))
    dx = amp * ghosts * (0.80 * np.sin(0.60 * Yf + 2.1 * k + s) + 0.40 * np.cos(0.50 * Xf + 1.3 * k))
    dy = amp * ghosts * (0.80 * np.cos(0.50 * Xf + 2.1 * k + s) + 0.40 * np.sin(0.60 * Yf + 1.1 * k))
    return dx, dy


def patch_crossing(cx, gx, gy, k, t, ghosts, amp=0.55):
    """World (x, y) of local grid crossing (gx, gy) on ghost copy k of a patch centred at (cx, 0)."""
    dx, dy = _warp(np.array([float(gx)]), np.array([float(gy)]), k, t, ghosts, amp)
    return np.array([cx + gx + float(dx[0]), gy + float(dy[0])])


def cone_patch(st, t, cx=0.0, a=1.0, ghosts=0.0, K=1, col=GOLD, nx=1, ny=1, pitch=1.45, h=0.5, warp_amp=0.55,
               tilt=0.5, floor=1.0):
    """A compact patch of upright light cones on a grid centred at (cx, 0), mirroring cone_field's look. K copies:
    K=1 is a single rigid field (GOLD); K>1 draws ghost copies whose grid is warped (`_warp`) and whose cones tilt,
    their colour blending GOLD -> VIOLET as `ghosts` grows (the copies coincide at ghosts=0, so no brightness pop)."""
    if a <= 0.002:
        return
    gxs = np.arange(-nx, nx + 1) * pitch
    gys = np.arange(-ny, ny + 1) * pitch
    GX, GY = [v.ravel() for v in np.meshgrid(gxs, gys, indexing="ij")]
    ph = np.linspace(0, TAU, 14, endpoint=False)
    g01 = clamp01(ghosts * 2.0)
    mx = clamp01(ghosts * 1.4)
    colr = lin(col) * (1 - mx) + lin(GHOST) * mx
    for k in range(K):
        if K > 1:
            dx, dy = _warp(GX, GY, k, t, ghosts, warp_amp)
            angk = k * TAU / K + 0.3 * np.sin(0.4 * t + k)
            lx, ly = ghosts * tilt * np.cos(angk), ghosts * tilt * np.sin(angk)
            w = (1.0 / K) * (1 - g01) + (1.0 / K ** 0.55) * g01
        else:
            dx = dy = np.zeros_like(GX)
            lx = ly = 0.0
            w = 1.0
        bx, by = cx + GX + dx, GY + dy
        base = np.stack([bx, by, 0 * bx], -1)
        top = np.stack([bx[:, None] + h * np.cos(ph)[None] + lx * h,
                        by[:, None] + h * np.sin(ph)[None] + ly * h,
                        np.full((len(bx), len(ph)), h)], -1)
        A = np.repeat(base[:, None], len(ph), 1)
        st.segments(A, top, colr, width=0.007, intensity=0.72 * a * w, world=True)
        st.strands(top, colr, width=0.011, intensity=1.7 * a * w, world=True, closed=True)
        if floor > 0.002:
            for gy in gys:
                xs = np.linspace(gxs[0] - 0.5 * pitch, gxs[-1] + 0.5 * pitch, 30)
                ddx, ddy = _warp(xs, np.full_like(xs, gy), k, t, ghosts, warp_amp)
                st.strands(np.stack([cx + xs + ddx, gy + ddy, 0 * xs], -1), colr, width=0.006,
                           intensity=0.33 * a * w * floor, world=True)
            for gx in gxs:
                ys = np.linspace(gys[0] - 0.5 * pitch, gys[-1] + 0.5 * pitch, 30)
                ddx, ddy = _warp(np.full_like(ys, gx), ys, k, t, ghosts, warp_amp)
                st.strands(np.stack([cx + gx + ddx, ys + ddy, 0 * ys], -1), colr, width=0.006,
                           intensity=0.33 * a * w * floor, world=True)


def bold_front(st, t, t0, origin, direction, speed=2.4, width=1.2, half=6.8, a=1.0, z=0.05):
    """A bold ORANGE wave front: several bright parallel lines across the floor (total width ~`width`), moving outward
    from `origin` at `speed`. Reads clearly over the cones where the kit's thin draw_ripple does not."""
    if a <= 0.002 or t < t0:
        return
    d = np.asarray(direction, float); d = d / np.linalg.norm(d); n = np.array([-d[1], d[0]])
    c = np.asarray(origin, float) + d * speed * (t - t0)
    yy = np.linspace(-half, half, 70)
    env = np.exp(-0.5 * (yy / (half * 0.78)) ** 4)
    for off, I in ((-0.5, 0.5), (-0.25, 0.9), (0.0, 1.0), (0.25, 0.9), (0.5, 0.5)):
        p = c + d * off * width
        wob = 0.10 * np.sin(yy * 1.6 + off * 5 + 1.8 * t)
        pts = np.stack([p[0] + n[0] * yy + d[0] * wob, p[1] + n[1] * yy + d[1] * wob, 0 * yy + z], -1)
        st.strands(pts, WAVE, width=0.03, intensity=4.6 * I * a * env, world=True)


# ---------------------------------------------------------------- the swarm of tiny arrows (B6): one VMobject whose
# points hold hundreds of disjoint shaft+head strokes, rebuilt every frame on the global clock.
_SRNG = np.random.default_rng(206)
_SWN = 150
_SW_HOME = _SRNG.uniform(-1, 1, (_SWN, 2)) * np.array([6.2, 2.7]) + np.array([0.0, 0.9])
_SW_PH = _SRNG.uniform(0, TAU, _SWN)
_SW_LEN = _SRNG.uniform(0.20, 0.34, _SWN)
_SW_SPD = _SRNG.uniform(0.6, 1.2, _SWN)


def _swarm_strokes(bases, dirs, lens):
    vh = np.stack([np.cos(dirs), np.sin(dirs)], 1)
    nrm = np.stack([-vh[:, 1], vh[:, 0]], 1)
    tip = bases + vh * lens[:, None]
    hl = 0.34 * lens
    hw = 0.5 * hl
    out = []
    for i in range(len(bases)):
        a, b = bases[i], tip[i]
        out.append((a, b))
        out.append((b, b - vh[i] * hl[i] + nrm[i] * hw[i]))
        out.append((b, b - vh[i] * hl[i] - nrm[i] * hw[i]))
    return out


def _rebuild_swarm(m, strokes, color, width, opacity):
    m.set_points(np.zeros((0, 3)))
    for a, b in strokes:
        m.start_new_path(np.array([a[0], a[1], 0.0]))
        m.add_line_to(np.array([b[0], b[1], 0.0]))
    m.set_stroke(color, width, opacity)
    return m


def big_tray(lines, loops, w=3.8, h=2.4):
    """A large labelled tray (our schematic), using the kit's loop_sketch. `lines`: 1-2 label lines (so a long label
    stays >= fs 34 instead of being shrunk to fit)."""
    box = RoundedRectangle(corner_radius=0.14, width=w, height=h).set_stroke(DIM, 2).set_fill(PANEL, 0.9)
    sk = loop_sketch(loops, w * 0.5).move_to(box.get_center() + UP * 0.56)
    txt = VGroup(*[T(ln, 34) for ln in lines]).arrange(DOWN, buff=0.08)
    txt.next_to(sk, DOWN, buff=0.26).shift(UP * 0.08)       # keep the lower line off the box border
    return VGroup(box, sk, txt)


def meter(center, frac_fn, scene, fill_color="#FFFFFF", w=2.9, h=0.38):
    """A horizontal 'chance' meter whose fill tracks frac_fn(global t) in step with the arrows, and a 'chance' label."""
    track = RoundedRectangle(corner_radius=0.1, width=w, height=h).set_stroke(DIM, 2).set_fill(PANEL, 0.55).move_to(center)
    left = track.get_left() + RIGHT * 0.06
    fill = Rectangle(width=0.02, height=h - 0.12).set_stroke(width=0).set_fill(fill_color, 1.0)

    def upd(m):
        f = clamp01(frac_fn(scene.now())); wd = max(0.02, (w - 0.12) * f)
        m.stretch_to_fit_width(wd); m.move_to(left + RIGHT * wd / 2)
    fill.add_updater(upd); upd(fill)
    lab = T(r"chance", 36).next_to(track, UP, buff=0.12)
    return VGroup(track, fill, lab)


def _alerp(a0, a1, s):
    d = (a1 - a0 + np.pi) % (2 * np.pi) - np.pi
    return a0 + d * s


class ActB(ActScene):
    ACT = "B"

    def build(self):
        # ============================================================ cue times (global seconds)
        b1_every, b1_arrow, b1_chance, b1_tip = W("B1", "every"), W("B1", "arrow"), W("B1", "chance"), W("B1", "tip")
        b2_every, b2_never, b2_line = W("B2", "every"), W("B2", "never"), W("B2", "line")
        b2_total, b2_likely = W("B2", "total"), W("B2", "likely")
        b3_particle, b3_gravity, b3_versions = W("B3", "particle"), W("B3", "gravity"), W("B3", "versions")
        b4_where, b4_landmark = W("B4", "where"), W("B4", "landmark")
        b5_chance, b5_grav, b5_waves, b5_bounce = W("B5", "chance"), W("B5", "gravitational"), W("B5", "waves"), W("B5", "bounce")
        b6_arrows, b6_rounds, b6_further = W("B6", "arrows"), W("B6", "rounds"), W("B6", "further")
        b7_gor, b7_second, b7_inf, b7_repair = W("B7", "gorroff"), W("B7", "second"), W("B7", "infinite"), W("B7", "repair")

        # ============================================================ B1-B2 flat plate geometry (fills the band)
        A = np.array([-5.8, 1.0])            # the dot (left) — baseline lowered so the top route's arrow stays in frame
        Bt = np.array([5.8, 1.0])            # the target (right)
        bows = np.array([1.9, 0.95, 0.0, -0.95, -1.9])

        def route_xy(i, u):
            x = A[0] + (Bt[0] - A[0]) * u
            y = A[1] + (Bt[1] - A[1]) * u + bows[i] * np.sin(np.pi * u)
            return x, y

        def route_poly(i, n=140):
            u = np.linspace(0, 1, n)
            x, y = route_xy(i, u)
            return np.stack([x, y, 0 * x], -1)

        b1_dirs = np.radians([50, -30, 15, -60, 100])
        b1_L = 0.9
        b1_mid = np.stack([np.zeros(5), A[1] + bows], 1)
        b1_vec = np.stack([np.cos(b1_dirs), np.sin(b1_dirs)], 1) * b1_L
        b1_chain0 = np.array([-2.2, 1.0])
        b1_cv = [b1_chain0.copy()]
        for i in range(5):
            b1_cv.append(b1_cv[-1] + b1_vec[i])
        b1_cv = np.array(b1_cv)

        # B2 two big rows: identical arrow length; the arrows SWING (straight -> scattered; scattered -> parallel).
        LB2 = 1.15
        sc_ang = np.radians([20, 92, 164, 236, 329])
        al_ang = np.radians([6, -5, 8, -3, 4])
        top_start = np.array([-3.6, 1.2])
        bot_start = np.array([-5.3, -0.9])
        idx5 = np.arange(5)

        def chain_of(start, angs):
            v = [np.asarray(start, float).copy()]
            for a in angs:
                v.append(v[-1] + LB2 * np.array([np.cos(a), np.sin(a)]))
            return np.array(v)

        def draw_flat(t, st):
            # ---- B1 ----
            aB1 = 1 - ramp(t, 90.7, 91.7)
            if aB1 > 0.002:
                g_dot(st, A, "#FFFFFF", size=0.08, intensity=5.4 * aB1)
                st.strands(ring_pts(np.array([Bt[0], Bt[1], 0.0]), 0.24, 64), "#CFE8FF", width=0.022,
                           intensity=2.6 * aB1, world=True)
                rb = ramp(t, b1_every - 0.3, b1_every + 0.5)
                for i in range(5):
                    early = (0.85 if i == 2 else 0.0) * ramp(t, 78.6, 79.2)
                    I = max(early, rb) * aB1
                    if I > 0.004:
                        rp = route_poly(i)
                        g_curve(st, rp[:, 0], rp[:, 1], "#CFE8FF", width=0.017, intensity=1.6 * I)
                bu = clamp01((t - 78.75) / 1.25)
                bfade = (1 - ramp(t, b1_every - 0.1, b1_every + 0.3)) * aB1
                if bfade > 0.01:
                    bx, by = route_xy(2, bu)
                    g_dot(st, np.array([bx, by]), "#FFFFFF", size=0.065, intensity=4.4 * bfade)
                aarr = ramp(t, b1_arrow - 0.2, b1_arrow + 0.4)
                slide = ramp(t, b1_tip - 0.2, b1_tip + 1.0)
                for i in range(5):
                    spread_base = b1_mid[i] - b1_vec[i] * 0.5
                    base = lerp(spread_base, b1_cv[i], slide)
                    g_arrow(st, base, base + b1_vec[i], color=GHOST, width=0.05, intensity=2.4, alpha=aarr * aB1)
            # ---- B2 ----
            alive = 1 - ramp(t, 103.0, 103.5)
            if alive <= 0.002:
                return
            # top row (scattered): straight line swings open into a closed loop, then keeps a tiny jitter
            sw = ramp(t, b2_every - 0.3, b2_every + 1.2)
            app_t = ramp(t, b2_every - 0.3, b2_every)
            jit = 0.055 * ramp(t, b2_every + 1.0, b2_every + 1.7)
            ang_t = _alerp(0.0, sc_ang, sw) + jit * np.sin(1.4 * t + idx5 * 2.1)
            vtop = chain_of(top_start, ang_t)
            aT = app_t * alive
            if aT > 0.004:
                for i in range(5):
                    g_arrow(st, vtop[i], vtop[i + 1], color=GHOST, width=0.05, intensity=2.3, alpha=aT)
                tw = ramp(t, b2_every + 1.0, b2_every + 1.5) * alive
                if tw > 0.004:
                    g_arrow(st, vtop[0], vtop[5], color="#FFFFFF", width=0.045, intensity=3.4, alpha=tw)
            # bottom row (aligned): scattered arrows swing parallel into a long chain
            app_b = ramp(t, b2_line - 0.3, b2_line)
            if app_b > 0.004:
                swb = ramp(t, b2_line - 0.3, b2_line + 1.2)
                angb = _alerp(sc_ang, al_ang, swb)
                vbot = chain_of(bot_start, angb)
                aB = app_b * alive
                lw = ramp(t, b2_line + 1.0, b2_line + 1.6) * alive      # the WHITE total, under the violet chain
                if lw > 0.004:
                    off = np.array([0.0, -0.34])
                    g_arrow(st, vbot[0] + off, vbot[5] + off, color="#FFFFFF", width=0.06, intensity=3.4, alpha=lw)
                for i in range(5):
                    g_arrow(st, vbot[i], vbot[i + 1], color=GHOST, width=0.05, intensity=2.4, alpha=aB)

        P1 = plate2d(draw_flat).track(self)
        self.add_plate(P1, 1.0, run_time=0.6)

        # ---- B1 Manim: "chance" + "?" by the target
        chance = VGroup(T(r"?", 56, color=GOLD).move_to([Bt[0] + 0.6, Bt[1] + 0.05, 0]),
                        backed(T(r"chance", 40)).move_to([Bt[0] - 0.15, Bt[1] - 1.1, 0]))
        self.at(b1_chance - 0.2, FadeIn(chance), run_time=0.4)

        # ---- B2 Manim: chance meters (fill in step with the arrows), tags, statement
        top_meter = meter([4.6, 1.5, 0], lambda t: 0.9 - 0.83 * ramp(t, b2_every, 95.0), self, fill_color="#FFFFFF")
        bot_meter = meter([4.6, -0.9, 0], lambda t: 0.9 * ramp(t, b2_line, 100.8), self, fill_color=GREEN)
        rare_grp = VGroup(Circle(radius=0.55).set_stroke("#FFFFFF", 3).move_to([-3.5, 1.4, 0]),
                          backed(T(r"rare", 44)).move_to([-1.4, 1.4, 0]))
        likely_grp = backed(T(r"likely", 44, color=GREEN)).move_to([1.2, -0.9, 0])
        statement = backed(T(r"the longer the total, the greater the chance", 40)).move_to([0.0, 3.55, 0])
        self.until(b1_chance + 2.0)
        self.play(FadeOut(chance), run_time=0.4)
        self.at(b2_every - 0.3, FadeIn(top_meter), run_time=0.4)
        self.at(b2_never - 0.3, FadeIn(rare_grp), run_time=0.5)
        self.at(b2_line - 0.3, FadeIn(bot_meter), run_time=0.4)
        self.at(b2_total - 0.2, FadeIn(statement), run_time=0.4)
        self.at(b2_likely - 0.3, FadeIn(likely_grp), run_time=0.5)

        # ============================================================ B3-B7 one full 3D plate
        T0B3 = 103.84

        def ghosts_fn(tt):
            return ramp(tt, b3_gravity - 0.2, b3_gravity + 1.9) * (1 - 0.88 * ramp(tt, b4_landmark - 0.2, b4_landmark + 1.7))

        def cxr_fn(tt):
            return lerp(3.4, 0.0, ramp(tt, 116.3, 117.6))

        def wa_fn(tt):
            return lerp(0.55, 0.98, ramp(tt, 116.5, 118.5))

        # B5 waves
        tL = tR = 132.3
        t_bounce = b5_bounce
        oL, dL_in, dL_out = (-7.5, -1.1), (1.0, 0.14), (0.72, 0.69)
        oR, dR_in, dR_out = (7.5, 1.1), (-1.0, -0.14), (-0.72, -0.69)

        def wave_env(tt):
            return ramp(tt, 131.0, 131.8) * (1 - ramp(tt, 137.2, 138.2))

        def sway_fn(X, Y, tt):
            b = ramp(tt, t_bounce - 0.25, t_bounce + 0.25)
            L = (1 - b) * ripple_sway(X, Y, tt, tL, origin=oL, direction=dL_in, amp=0.9) \
                + b * ripple_sway(X, Y, tt, t_bounce, origin=(0, 0), direction=dL_out, amp=0.9)
            R = (1 - b) * ripple_sway(X, Y, tt, tR, origin=oR, direction=dR_in, amp=0.9) \
                + b * ripple_sway(X, Y, tt, t_bounce, origin=(0, 0), direction=dR_out, amp=0.9)
            return (L + R) * wave_env(tt)

        def cam2(t):
            az = -90 + 6 * np.sin(0.09 * (t - T0B3))
            b4 = ramp(t, 117.0, 119.5) * (1 - ramp(t, 124.3, 125.8))
            b5 = ramp(t, 125.2, 128.5)
            dist = 8.4 - 1.1 * b4 + (12.6 - 8.4) * b5
            el = 31 - 3 * b4 - 8 * b5
            return orbit(az, el, dist, (0, 0, 0.12))

        def draw_3d(t, st):
            dust(st)
            wa = wa_fn(t)
            # ---- B3 left: rigid GOLD grid + three glowing paths of a dot
            aL = ramp(t, 103.2, 104.3) * (1 - ramp(t, 116.2, 117.2))
            if aL > 0.002:
                cone_patch(st, t, cx=-3.4, a=aL, K=1, col=GOLD)
                pb = ramp(t, b3_particle - 0.2, b3_particle + 1.6)
                for j, bow in enumerate((0.9, 0.0, -0.9)):
                    u = np.linspace(0, 1, 60)
                    px = -5.2 + 3.6 * u
                    py = -1.0 + 2.0 * u + bow * np.sin(np.pi * u)
                    st.strands(np.stack([px, py, 0.03 + 0 * u], -1), "#CFE8FF", width=0.012,
                               intensity=1.6 * aL * pb, world=True)
                    du = clamp01((t - (b3_particle - 0.1)) / 2.4)
                    dx = -5.2 + 3.6 * du
                    dy = -1.0 + 2.0 * du + bow * np.sin(np.pi * du)
                    st.points(np.array([[dx, dy, 0.05]]), "#FFFFFF", size=0.055, intensity=4.2 * aL * pb, world=True)

            # ---- B3 right -> B4 centred: VIOLET ghost copies + arrows; then separated marks, GOLD ring
            cx_r = cxr_fn(t)
            gh = ghosts_fn(t)
            aR = ramp(t, b3_gravity - 0.4, b3_gravity + 0.7) * (1 - ramp(t, 125.3, 126.4))
            if aR > 0.002:
                cone_patch(st, t, cx=cx_r, a=aR, K=4, ghosts=gh, col=GOLD, warp_amp=wa)
                arr_a = ramp(t, b3_gravity + 0.3, b3_gravity + 1.4) * aR * (1 - ramp(t, 117.0, 118.2))
                if arr_a > 0.01:
                    for k in range(4):
                        bx, by = patch_crossing(cx_r, 0, 0, k, t, gh, wa)
                        base = np.array([bx, by, 1.15])
                        ad = np.radians(35 + 95 * k)
                        g_arrow(st, base, base + np.array([np.cos(ad), np.sin(ad), 0.0]) * 0.7,
                                color=GHOST, width=0.04, intensity=2.6, alpha=arr_a)
                # B4 marks: a bright white dot at each ghost's crossing; they converge as the warp drops
                mk = ramp(t, b4_where - 0.3, b4_where + 0.5) * (1 - ramp(t, b4_landmark + 1.0, b4_landmark + 1.7))
                if mk > 0.01:
                    for k in range(4):
                        bx, by = patch_crossing(cx_r, 0, 0, k, t, gh, wa)
                        st.points(np.array([[bx, by, 0.08]]), "#FFFFFF", size=0.06, intensity=5.2 * mk, world=True)
                rr = ramp(t, b4_landmark - 0.2, b4_landmark + 0.8) * (1 - ramp(t, 125.3, 126.4))
                if rr > 0.01:
                    c = np.array([cx_r, 0.0, 0.09])
                    st.strands(ring_pts(c, 1.4, 180), RIM, width=0.018, intensity=3.2 * rr, world=True)
                    ev = np.array([cx_r, 0.0, 0.04])
                    st.strands(np.stack([np.array([cx_r, -1.4, 0.09]), ev]), RAY, width=0.013, intensity=2.8 * rr, world=True)
                    st.points(ev[None], "#FFFFFF", size=0.055, intensity=4.8 * rr, world=True)

            # ---- B5-B7 full floor of cones (dimmed and swayed in B5; calm behind the trays)
            aF = ramp(t, 125.6, 127.0)
            if aF > 0.002:
                active5 = ramp(t, 131.0, 132.0) * (1 - ramp(t, 137.5, 138.5))
                cone_field(st, t, a=aF * lerp(1.0, 0.45, active5), mass=0.0, nx=7, ny=5, pitch=1.5, sway=sway_fn)
                we = wave_env(t)
                if we > 0.01:
                    bb = ramp(t, t_bounce - 0.25, t_bounce + 0.25)
                    bold_front(st, t, tL, oL, dL_in, a=we * (1 - bb) * aF)
                    bold_front(st, t, t_bounce, (0, 0), dL_out, a=we * bb * aF)
                    bold_front(st, t, tR, oR, dR_in, a=we * (1 - bb) * aF)
                    bold_front(st, t, t_bounce, (0, 0), dR_out, a=we * bb * aF)
                    fl = np.exp(-((t - t_bounce) / 0.22) ** 2)
                    if fl > 0.03:
                        st.points(np.array([[0, 0, 0.12]]), "#FFFFFF", size=0.13, intensity=7.5 * fl * aF, world=True)

        P2 = plate3d(draw_3d, cam2, mblur=2).track(self)

        # ---- swap flat -> 3D at the end of B2's speech, fading B2's Manim away
        tag = tag3d().to_corner(UR, buff=0.15)
        self.until(S1("B2"))
        self.swap_plates(P1, P2, run_time=0.6, also=[FadeOut(statement), FadeOut(rare_grp), FadeOut(likely_grp),
                                                     FadeOut(top_meter), FadeOut(bot_meter), FadeIn(tag)])

        # ---- B3 labels
        fixed = backed(T(r"fixed grid", 38)).move_to([-4.0, 2.7, 0])
        many = backed(T(r"many versions", 38, color=GHOST)).move_to([4.0, 2.8, 0])
        self.at(b3_particle - 0.2, FadeIn(fixed), run_time=0.4)
        self.at(b3_versions - 0.2, FadeIn(many), run_time=0.4)        # lands on «versions», not «gravity»
        self.until(b3_versions + 1.4)
        self.play(FadeOut(fixed), FadeOut(many), run_time=0.5)

        # ---- B4: ONE "here?" label with four thin leader lines to four separated marks; then "here" + gold ring
        hq = backed(T(r"here?", 44, color=GHOST), pad=0.12)

        def hq_upd(m, dt=0):
            p = P2.p2m(np.array([cxr_fn(self.now()), 0.0, 0.0]))
            m.move_to([p[0], 3.2, 0])                                 # fixed near the dots, not jammed to the top
        hq.add_updater(hq_upd); hq_upd(hq)
        leaders = VGroup()
        for k in range(4):
            ln = Line(ORIGIN, RIGHT * 0.5).set_stroke("#FFFFFF", 1.8, 0.65)

            def lupd(m, dt, kk=k):
                tt = self.now()
                mp = P2.p2m(np.array([*patch_crossing(cxr_fn(tt), 0, 0, kk, tt, ghosts_fn(tt), wa_fn(tt)), 0.08]))
                m.set_points_as_corners([hq.get_bottom() + DOWN * 0.05, mp])
            ln.add_updater(lupd)
            leaders.add(ln)
        self.at(b4_where - 0.2, FadeIn(hq), FadeIn(leaders), run_time=0.5)

        here = backed(T(r"here", 44, color=GOLD), pad=0.1)
        follow(here, P2, lambda tt: np.array([cxr_fn(tt), 0.0, 0.08]), UP * 0.7)
        tick = check_mark(0.16, color=GOLD)
        follow(tick, P2, lambda tt: np.array([cxr_fn(tt), 0.0, 0.08]), UP * 0.7 + RIGHT * 0.95)
        self.at(b4_landmark + 0.4, FadeOut(hq), FadeOut(leaders), FadeIn(here), FadeIn(tick), run_time=0.6)

        # ============================================================ B5 labels
        box5 = backed(T(r"chance that they bounce $=\ ?$", 40)).move_to([3.4, 3.25, 0])
        gwlab = backed(T(r"gravitational waves", 40, color=WAVE)).move_to([-3.7, 3.25, 0])
        self.until(b4_landmark + 2.2)
        self.play(FadeOut(here), FadeOut(tick), run_time=0.4)
        self.at(b5_chance - 0.2, FadeIn(box5), run_time=0.4)
        self.at(b5_grav - 0.2, FadeIn(gwlab), run_time=0.4)

        # ============================================================ B6-B7 big trays over the dimmed floor
        self.until(137.4)
        self.dim_plate(P2, 0.5, run_time=0.5, also=[FadeOut(gwlab)])     # mild dim while the swarm swirls (keeps ink)

        # swarm of tiny violet arrows, aimed at a point just BELOW the «chance» box (never over its text)
        box_c = np.array([3.4, 2.3])
        swarm = VMobject()
        glow = VMobject()

        def swarm_upd(m, dt):
            t = self.now()
            s = ramp(t, b6_arrows - 0.2, b6_rounds - 0.3)
            op = ramp(t, 137.6, b6_arrows) * (1 - ramp(t, b6_rounds - 0.2, b6_rounds + 0.6))
            if op <= 0.01:
                m.set_points(np.zeros((0, 3)))
                glow.set_points(np.zeros((0, 3)))
                return
            ang = _SW_PH + _SW_SPD * (t - (b6_arrows - 0.2))
            swirl = (1 - s) * 0.35 * np.stack([np.cos(ang), np.sin(ang)], 1)
            bases = lerp(_SW_HOME, box_c, s) + swirl
            dirs = np.arctan2(box_c[1] - bases[:, 1], box_c[0] - bases[:, 0]) + 0.5 * (1 - s) * np.sin(ang)
            strokes = _swarm_strokes(bases, dirs, _SW_LEN * (0.6 + 0.4 * s))
            _rebuild_swarm(m, strokes, GHOST, 3.2, op)
            _rebuild_swarm(glow, strokes, GHOST, 7.5, 0.18 * op)

        swarm.add_updater(swarm_upd)
        glow.add_updater(lambda m, dt: None)
        self.add(glow, swarm)

        trays = VGroup(big_tray(["first estimate"], 0),
                       big_tray(["first round", "of corrections"], 1),
                       big_tray(["second round"], 2))
        trays.arrange(RIGHT, buff=0.2).move_to([0.0, 0.85, 0])
        illus_tag = illus().move_to([-5.7, -2.0, 0])

        # answer bar (thick)
        ans_lab = T(r"answer", 36, color=DIM).move_to([-6.0, -1.35, 0])
        ans_track = Line([-5.1, -1.35, 0], [5.1, -1.35, 0]).set_stroke(DIM, 3)
        seg1 = Line([-5.1, -1.35, 0], [-2.6, -1.35, 0]).set_stroke(GREEN, 10)
        seg2 = Line([-2.6, -1.35, 0], [-0.2, -1.35, 0]).set_stroke(GREEN, 10)
        tick1 = check_mark(0.15, color=GREEN).move_to([-2.6, -0.95, 0])
        tick2 = check_mark(0.15, color=GREEN).move_to([-0.2, -0.95, 0])
        seg3 = Line([-0.2, -1.35, 0], [8.5, -1.35, 0]).set_stroke(CRIMSON, 12)

        self.at(b6_arrows - 0.2, FadeIn(illus_tag), run_time=0.4)
        self.until(b6_rounds - 0.2)
        self.dim_plate(P2, 0.15, run_time=0.6, also=[FadeIn(trays), FadeIn(ans_lab), Create(ans_track), FadeOut(box5)])
        self.at(b6_further + 0.3, GrowFromEdge(seg1, LEFT), FadeIn(tick1),
                trays[0].animate.set_opacity(0.6), run_time=0.7)
        self.remove(swarm, glow)
        self.at(b6_further + 1.3, GrowFromEdge(seg2, LEFT), FadeIn(tick2),
                trays[1].animate.set_opacity(0.6), run_time=0.7)

        # ============================================================ B7
        cap = cite(r"Goroff \& Sagnotti, 1986", 40).move_to([-1.1, 3.45, 0])    # centred over the trays, clear of tag3d
        self.at(b7_gor - 0.2, FadeIn(cap), run_time=0.4)
        inf = inf_sign(130).move_to([3.9, -0.80, 0])        # bigger, just above the bar's crimson part, clear of it
        qnote = qual("no way to cancel it within the theory").move_to([0.0, -1.95, 0])
        self.at(b7_second - 0.2, trays[2][0].animate.set_stroke(INF, 4),
                trays[2][1].animate.set_color(INF), Flash(trays[2].get_center(), color=INF, line_length=0.3), run_time=0.6)
        self.at(b7_inf - 0.2, GrowFromEdge(seg3, LEFT), FadeIn(inf, scale=1.3), run_time=0.7)
        self.at(160.1, FadeIn(qnote), run_time=0.4)          # lands ~160.5, reads before finish()'s last-0.6 s fade
        # finish() runs automatically: fades text and both plates to black at T1.
