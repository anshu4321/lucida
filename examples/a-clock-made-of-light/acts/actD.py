"""ACT D — waves (241.87 - 301.41 s).  A gravitational wave = rings pulled into ovals; reshaping makes rays lean
together; so a cone widens less per tick and the reading at a rim of the same size is LATER, never earlier.

D4 (two cones) and D5 (never-below-the-floor) are driven by the paper's own formula (clock_solution / beam_wall).
Act-local helpers below (ray_world, draw_wall, draw_cone_ray) extend beam_wall so the shear band can be coloured
per-vertex from |dz/dv| (the kit's beam_wall returns only the grid)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kit import *

# ----------------------------------------------------------------- the paper's solutions (computed once)
BAND_SCALE = 4.0                                   # fixed scale: |dz/dv| -> orange band weight (not per-frame)
V_FREE, _, _, U_FREE = clock_solution(lambda v: 0 * v, n=600)
Z_FREE = 0 * V_FREE
READ_FREE = float(U_FREE[-1])                       # 0.930  (= 1 - eps, the wave-free reading)
V55, Z55, _, U55 = clock_solution(lambda v: shear_bump(v, amp=0.55), n=600)
READ_55 = float(U55[-1])                            # 1.384  (amp 0.55 band)
DU_TICK = READ_FREE / 7.0                           # one tick = this much affine; wave-free = 7 ticks


def zwall(v, A=0.40):
    """D2/D3 wall: round -> wide oval -> round -> tall oval -> round as the light climbs (two opposite bumps)."""
    return shear_bump(v, amp=A, v0=0.20, w=0.24) - shear_bump(v, amp=A, v0=0.52, w=0.24)


VW, ZW, _, UW = clock_solution(lambda v: zwall(v, 0.40), n=600)

# D2/D3 wall geometry
RW, HW = 1.30, 0.72
# D4/D5 cones. The two cones are offset along the camera's screen-horizontal (PERP4), i.e. perpendicular to the view
# axis, so both sit at EQUAL DEPTH from the (fixed-azimuth) camera and equal rims project to equal on-screen size.
R4, H4, ZAP4, PHI4 = 1.52, 1.00, -1.95, -0.55
AZ4 = -58.0
PERP4 = np.array([np.cos(np.radians(AZ4 + 90)), np.sin(np.radians(AZ4 + 90)), 0.0])
XOFF4 = 2.75


def vb_d2(t):
    """The white ring's position (area radius) climbing the D2 wall, linear so the two ovals land on their cues:
    wide ~258, tall oval on «oval» 262.70, round at the top by the end of D2."""
    return 0.07 + 0.93 * clamp01((t - 254.33) / 13.66)


# ----------------------------------------------------------------- act-local drawing helpers
def ray_world(apex, R, v, u, z, phi, hscale, rot=0.0):
    """Points along one meridian (angle phi) of a beam wall: ellipse radius v*R with axis ratio e^z, height hscale*R*u."""
    apex = np.asarray(apex, float)
    v, u, z = np.asarray(v, float), np.asarray(u, float), np.asarray(z, float)
    ax, ay = np.exp(z / 2), np.exp(-z / 2)
    x, y = v * R * ax * np.cos(phi), v * R * ay * np.sin(phi)
    cr, sr = np.cos(rot), np.sin(rot)
    X, Y = apex[0] + cr * x - sr * y, apex[1] + sr * x + cr * y
    Z = apex[2] + hscale * R * u
    return np.stack([X, Y, Z], -1)


def draw_wall(st, apex, R, v, u, z, hscale, a=1.0, orange=0.0, rot=0.0, upto=1.0,
              reveal_u=None, nrings=14, base_col=WALL_LO, rim=0.0, ring_i=1.8, sheet_i=0.55):
    """A wall of light (kit's beam_wall) whose cross-sections are equal-area ellipses. Coloured per vertex BLUE -> ORANGE
    by the local |dz/dv| (the stretching band) times `orange`. `reveal_u`: light the rings only up to this height (D2).
    `rim`: brightness of the GOLD rim, drawn only once the wall is fully grown (upto >= 1)."""
    if a <= 0.004:
        return
    apex = np.asarray(apex, float)
    G = beam_wall(apex, R, v, u, z, hscale=hscale, rot=rot, upto=upto, nphi=132)       # (nphi, m, 3)
    G = np.nan_to_num(G, nan=0.0, posinf=0.0, neginf=0.0)
    nphi, m = G.shape[0], G.shape[1]
    u_col = (G[0, :, 2] - apex[2]) / (hscale * R)                                       # recover u, v, z per column
    v_col, z_col = np.interp(u_col, u, v), np.interp(u_col, u, z)
    # band weight from |dz/dv|, computed WITHOUT dividing by (near-)zero column spacing. During growth beam_wall can
    # emit duplicate columns (dv = 0); a raw np.gradient(z, v) then gives NaN, which the additive shader burns to white.
    dv = np.gradient(v_col)
    dz = np.gradient(z_col) / np.where(np.abs(dv) < 1e-4, 1e-4, dv)
    band = np.clip(np.nan_to_num(np.abs(dz) / BAND_SCALE, nan=0.0, posinf=1.0, neginf=1.0), 0.0, 1.0) * clamp01(orange)
    colb, colo = lin(base_col), lin(WAVE)
    vcol = np.clip(colb[None, :] * (1 - band[:, None]) + colo[None, :] * band[:, None], 0.0, 4.0)   # (m, 3)
    vcol = np.broadcast_to(vcol[None], (nphi, m, 3)).copy()
    if reveal_u is None:
        Ir = np.ones(m)
    else:
        x = clamp01((reveal_u - u_col) / 0.10)
        Ir = x * x * (3 - 2 * x)
    Ir = np.clip(np.nan_to_num(Ir, nan=0.0), 0.0, 1.0)
    sheetI = np.clip(np.broadcast_to((sheet_i * a * Ir)[None], (nphi, m)).copy(), 0.0, 4.0)
    st.sheet(G, vcol, intensity=sheetI, grid=(0, 0), fill=0.95, rim=0.3, back=0.5, wrap_u=True)
    for j in np.unique(np.linspace(0, m - 1, nrings).astype(int)):
        bcol = np.clip(colb * (1 - band[j]) + colo * band[j], 0.0, 4.0)
        st.strands(G[:, j, :], bcol, width=0.006 * R, intensity=float(np.clip(ring_i * a * Ir[j], 0.0, 4.0)), world=True, closed=True)
    if rim > 0.004 and upto >= 0.999:
        st.strands(G[:, -1, :], RIM, width=0.009 * R, intensity=float(np.clip(3.2 * a * rim, 0.0, 4.0)), world=True, closed=True)


def draw_cone_ray(st, apex, R, v, u, z, hscale, phi, u_now, du_tick, rot=0.0, a=1.0, maxticks=30):
    """The white clock ray climbing one meridian of a wall, with evenly spaced (in affine u) ticks and a bright bead."""
    if a <= 0.004 or u_now <= 1e-6:
        return
    apex = np.asarray(apex, float)
    mm = u <= u_now + 1e-9
    if mm.sum() < 2:
        mm = np.arange(len(u)) < 2
    st.strands(ray_world(apex, R, v[mm], u[mm], z[mm], phi, hscale, rot), RAY, width=0.009 * R, intensity=2.9 * a, world=True)
    tl = 0.10 * R
    k = 1
    while k * du_tick <= u_now + 1e-9 and k <= maxticks:
        uk = k * du_tick
        vk, zk = float(np.interp(uk, u, v)), float(np.interp(uk, u, z))
        p = ray_world(apex, R, [vk], [uk], [zk], phi, hscale, rot)[0]
        ax, ay = np.exp(zk / 2), np.exp(-zk / 2)
        tg = np.array([-vk * R * ax * np.sin(phi), vk * R * ay * np.cos(phi), 0.0])
        cr, sr = np.cos(rot), np.sin(rot)
        tg = np.array([cr * tg[0] - sr * tg[1], sr * tg[0] + cr * tg[1], 0.0])
        tg = tg / max(np.linalg.norm(tg), 1e-6)
        st.strands(np.stack([p - tg * tl, p + tg * tl]), RAY, width=0.006 * R, intensity=2.3 * a, world=True)
        k += 1
    vb, zb = float(np.interp(u_now, u, v)), float(np.interp(u_now, u, z))
    pb = ray_world(apex, R, [vb], [u_now], [zb], phi, hscale, rot)[0]
    st.points(pb[None], "#FFFFFF", size=0.02 * R, intensity=5.2 * a, world=True)


# ----------------------------------------------------------------- the shared tick-clock (D4) and the band sweep (D5)
T_CLK0, CLK_RATE = 280.54, 0.189                   # one clock, same ticks on both cones: 0.93 by ~285.5, 1.38 by ~287.9


def U_shared(t):
    return float(np.clip(CLK_RATE * (t - T_CLK0), 0.0, READ_55))


D5_KF = [(291.60, 0.55), (293.44, 0.80), (294.96, 0.25), (296.90, -0.60), (298.60, 0.40), (302.00, 0.40)]
D5_SPLIT = 291.2                                   # right cone leaves the fixed 0.55 band and starts sweeping


def amp_d5(t):
    if t <= D5_KF[0][0]:
        return D5_KF[0][1]
    for i in range(len(D5_KF) - 1):
        t0, a0 = D5_KF[i]
        t1, a1 = D5_KF[i + 1]
        if t <= t1:
            x = (t - t0) / (t1 - t0)
            return a0 + (a1 - a0) * (x * x * (3 - 2 * x))
    return D5_KF[-1][1]


def right_sol(t):
    """The right cone's (v, u, z, amp): the fixed 0.55 band in D4, the live sweep (recomputed each frame) in D5."""
    if t < D5_SPLIT:
        return V55, U55, Z55, 0.55
    a = amp_d5(t)
    v, z, _, u = clock_solution(lambda vv, aa=a: shear_bump(vv, amp=aa), n=600)
    return v, u, z, a


# ----------------------------------------------------------------- the ring of dots (Manim glow dots, D1 -> D2)
CY = 0.75
N_DOTS = 16
DOT_LAYERS = ((1.0, 1.0), (1.8, 0.5), (2.8, 0.26), (4.3, 0.12))   # brighter halo: fills the band, lifts the ink


def dot_params(t):
    """Centre, radius and axis-ratio exponent z of the ring of dots at global time t (pure function of time)."""
    mx = ramp(t, 254.6, 256.6)                     # D1 centred -> D2 shrunk to the left third
    cx, cy = lerp(0.0, -4.75, mx), lerp(CY, 0.5, mx)
    R0 = lerp(1.9, 0.72, mx)
    if t < 254.6:                                  # D1: a passing wave stretches the ring in time
        env = ramp(t, 247.0, 248.6) * (1 - ramp(t, 253.2, 254.6))
        ph = (t - 249.12) * 1.122 + np.pi / 2      # +1 (wide) at «stretches» 249.12, -1 (tall) at «squeezing» 251.92
        z = 0.50 * env * np.sin(ph)
    else:                                          # D2: the ring copies the white climbing ring's shape in step
        z = float(np.interp(vb_d2(t), VW, ZW))
    return cx, cy, R0, z


def set_dots(group, t):
    cx, cy, R0, z = dot_params(t)
    ax, ay = np.exp(z / 2), np.exp(-z / 2)
    for i, d in enumerate(group):
        th = TAU * i / N_DOTS
        d.move_to([cx + R0 * ax * np.cos(th), cy + R0 * ay * np.sin(th), 0])


# ----------------------------------------------------------------- cameras
def cam_wall(t):
    az = -52 + 4.0 * np.sin(0.20 * (t - 254.6))
    el = lerp(41.0, 20.0, ramp(t, 270.0, 277.0))   # drop so the "lean" reads in D3
    ap = lerp(1.35, 0.0, ramp(t, 266.0, 268.5))     # D2: wall sits right of the dots; D3: centred
    dist = lerp(6.0, 6.3, ramp(t, 268.0, 274.0))    # D2 closer (~1.3x bigger), balancing the band
    return orbit(az, el, dist, (ap, 0.0, 0.15), fov=30)


def cam_cones(t):
    el = lerp(14.5, 19.0, ramp(t, 280.0, 290.5))             # slow tilt for life; azimuth FIXED so rims stay equal
    dist = lerp(9.2, 8.7, ramp(t, 280.0, 290.0)) + lerp(0.0, 2.1, ramp(t, 291.0, 293.3))
    return orbit(AZ4, el, dist, (0.0, 0.0, 0.35), fov=30)


# ----------------------------------------------------------------- the D2/D3 wall shot (one plate)
def draw_wallshot(t, st):
    dust(st)
    apx = np.array([lerp(1.35, 0.0, ramp(t, 266.0, 268.5)), 0.0, -0.75])
    orange = ramp(t, 272.4, 274.4)                 # the band turns ORANGE as «their rule is ... stretching» is said
    vb = vb_d2(t)
    rf = ramp(t, 264.5, 266.6)                      # complete the reveal (all rings lit) by the end of D2
    reveal_u = float(np.interp(vb, VW, UW)) * (1 - rf) + (UW[-1] + 1.0) * rf
    draw_wall(st, apx, RW, VW, UW, ZW, HW, a=1.0, orange=orange, upto=1.0, reveal_u=reveal_u, nrings=14,
              ring_i=3.0, sheet_i=0.74)
    # the bright white ring travelling up (D2), whose shape the dots copy
    aring = ramp(t, 256.6, 257.8) * (1 - ramp(t, 265.4, 266.4))
    if aring > 0.004:
        zb, ub = float(np.interp(vb, VW, ZW)), float(np.interp(vb, VW, UW))
        axr, ayr = np.exp(zb / 2), np.exp(-zb / 2)
        ph = np.linspace(0, TAU, 160)
        rp = np.stack([apx[0] + vb * RW * axr * np.cos(ph), apx[1] + vb * RW * ayr * np.sin(ph),
                       apx[2] + HW * RW * ub + 0 * ph], -1)
        st.strands(rp, "#FFFFFF", width=0.010, intensity=3.4 * aring, world=True)
    # D3: eight white rays through the band lean toward one another (circular radius -> pure focusing)
    aray = ramp(t, 271.6, 275.2)
    if aray > 0.004:
        for phi in np.linspace(0, TAU, 8, endpoint=False):
            st.strands(ray_world(apx, RW, VW, UW, 0 * VW, phi, HW), RAY,
                       width=0.007, intensity=3.0 * aray, world=True)


# ----------------------------------------------------------------- D1 inset: the swaying cones from act B (callback)
def cam_inset(t):
    return orbit(-42 + 6 * (t - 243.0), 29.0, 7.0, (0.0, 0.0, 0.25), fov=34)


def draw_inset(t, st):
    sway = lambda X, Y, tt: ripple_sway(X, Y, tt, t0=243.2, origin=(-5.0, 0.0), direction=(1.0, 0.0),
                                        speed=3.2, width=1.2, amp=0.5)
    cone_field(st, t, a=1.0, mass=0.0, nx=2, ny=1, pitch=1.5, h=0.5, sway=sway, floor=0.65)
    draw_ripple(st, t, t0=243.2, origin=(-5.0, 0.0), direction=(1.0, 0.0), speed=3.2, width=1.2, half=2.6, a=0.9)


# ----------------------------------------------------------------- D4/D5 cones shot (one plate)
def draw_cones(t, st):
    dust(st)
    U = U_shared(t)
    orangeR = ramp(t, 282.4, 283.6)
    # a brief visible seed so the walls are not empty during the D3->D4 cross-dissolve (the tick-clock only starts at
    # 280.54); it fades out as the clock grows the walls past it.
    seed = 0.46 * (clamp01((t - 279.9) / 0.4) - clamp01((t - 281.9) / 0.7))   # first rings show at once, then hand off
    apexL = np.array([-XOFF4 * PERP4[0], -XOFF4 * PERP4[1], ZAP4])
    # left cone: no waves, opens steadily to a GOLD rim at 0.93; fades in D5
    aL = 1.0 - ramp(t, 291.0, 292.2)
    if aL > 0.004:
        uL = min(U, READ_FREE)
        upL = max(uL / READ_FREE, seed)
        rimL = (1.0 + 2.2 * np.exp(-((t - 285.46) / 0.4) ** 2)) if upL >= 0.999 else 0.0
        draw_wall(st, apexL, R4, V_FREE, U_FREE, Z_FREE, H4, a=aL, orange=0.0, upto=upL, rim=rimL)
        draw_cone_ray(st, apexL, R4, V_FREE, U_FREE, Z_FREE, H4, PHI4, uL, DU_TICK, a=aL)
    # right cone: carries a band of stretching; widens less, must climb higher for a rim of the same size
    v, u, z, amp = right_sol(t)
    fR = ramp(t, 291.0, 292.6)                          # the right cone slides to the view axis (centre) for D5
    apexR = np.array([(1 - fR) * XOFF4 * PERP4[0], (1 - fR) * XOFF4 * PERP4[1], ZAP4])
    if t < D5_SPLIT:
        uR, upR = U, max(min(U, READ_55) / READ_55, seed)
        rimR = (1.0 + 2.2 * np.exp(-((t - 287.86) / 0.4) ** 2)) if upR >= 0.999 else 0.0
    else:
        uR, upR, rimR = float(u[-1]), 1.0, 1.0
    draw_wall(st, apexR, R4, v, u, z, H4, a=1.0, orange=orangeR, upto=upR, rim=rimR)
    draw_cone_ray(st, apexR, R4, v, u, z, H4, PHI4, uR, DU_TICK, a=1.0)


# ================================================================= the act
class ActD(ActScene):
    ACT = "D"

    def build(self):
        self.until(self.T0)

        # ---------- cue times (global seconds) ----------
        t_ripples, t_grav, t_waves = W("D1", "ripples"), W("D1", "gravitational"), W("D1", "waves")
        t_stretch1, t_squeeze = W("D1", "stretches"), W("D1", "squeezing")
        t_rings, t_oval = W("D2", "rings"), W("D2", "oval")
        t_eq3, t_stretch3, t_lean = W("D3", "equations"), W("D3", "stretching"), W("D3", "lean")
        t_cone, t_waves4, t_less, t_more, t_ticks = (W("D4", "cone"), W("D4", "waves"), W("D4", "less"),
                                                     W("D4", "more"), W("D4", "ticks"))
        t_later, t_never, t_fact = W("D5", "later"), W("D5", "never"), W("D5", "fact")

        # ==================================================== D1 — a ring of dots stretched by a wave
        dots = VGroup(*[glow_dot(color=RAY, r=0.09, core=WHITE, layers=DOT_LAYERS) for _ in range(N_DOTS)])
        set_dots(dots, self.now())
        dots.add_updater(lambda m, dt: set_dots(m, self.now()))

        inset = plate3d(draw_inset, cam_inset, mblur=2, px=(560, 360), width=3.1,
                        center=np.array([-4.4, -0.85, 0.0]), fade=(90, 90, 90, 0.85)).track(self)

        tag_flat = illus().to_corner(UR, buff=0.22)
        gw_lab = T(r"gravitational wave", 40, color=WAVE).move_to([-3.9, 3.4, 0])   # upper-left, clear of the tall oval

        ripple = VGroup()
        for off in (-0.32, 0.0, 0.32):
            ys = np.linspace(-1.5, 2.65, 80)
            xs = 0.14 * np.sin(ys * 2.4 + off * 6)
            ripple.add(glow_line(VMobject().set_points_smoothly([[x + off, y, 0] for x, y in zip(xs, ys)]), WAVE, width=3.5))

        def ripple_upd(m, dt):
            t = self.now()
            rx = lerp(-6.8, 6.8, ramp(t, t_waves - 0.3, t_waves + 5.0))   # one slow sweep across the whole band
            a = ramp(t, t_waves - 0.3, t_waves + 0.3) * (1 - ramp(t, 253.4, 254.6))
            m.move_to([rx, 0.7, 0])
            m.set_stroke(opacity=float(np.clip(a, 0, 1)))

        self.at(self.T0 + 0.3, FadeIn(dots), FadeIn(tag_flat), run_time=0.5)
        ripple.set_stroke(opacity=0.0)
        ripple.add_updater(ripple_upd)                 # passive: appears on its own at «waves»
        self.add(ripple)
        self.bring_to_front(dots)                      # the lit masses stay in front of the passing wave
        # inset callback on «ripples», gone before «gravitational»
        self.add(inset); self.bring_to_back(inset)
        self.at(t_ripples - 0.3, inset.alpha_vt.animate.set_value(1.0), run_time=0.4)
        self.until(t_ripples + 1.7)
        self.play(inset.alpha_vt.animate.set_value(0.0), run_time=0.4)
        self.remove(inset)
        self.at(t_grav - 0.2, FadeIn(gw_lab), run_time=0.4)
        self.until(t_squeeze + 1.6)

        # ==================================================== D2 — the wall of rings pulled into ovals
        wall = plate3d(draw_wallshot, cam_wall, mblur=2).track(self)
        tag3 = tag3d().to_corner(UR, buff=0.22)
        self.until(S0("D2") - 0.55)
        self.add(wall); self.bring_to_back(wall)
        self.play(wall.alpha_vt.animate.set_value(1.0), FadeIn(tag3), FadeOut(tag_flat),
                  FadeOut(gw_lab), run_time=0.6)                 # the label fades as D2 begins (clear of the tag)
        # dots fade as the wall takes over at the end of D2
        self.until(S1("D2") - 0.9)
        self.play(FadeOut(dots), run_time=0.5)
        dots.clear_updaters()

        # ==================================================== D3 — Einstein's rule: the rays lean together
        eqD3 = backed(M(r"\frac{d^{2}\varrho}{du^{2}}=-\frac{\varrho}{8}\,(\partial_u\bar q)^{AB}\,\partial_u\bar q_{AB}\le 0",
                        30, color=DIM), pad=0.1, opacity=0.82)
        cite3 = Tex(r"eq. (3.25f)", font_size=28, color=DIM)
        eqbox = VGroup(eqD3, cite3).arrange(DOWN, buff=0.1).move_to([3.1, -1.78, 0])
        lean_lab = backed(T(r"rays lean toward one another", 36, color=RAY), pad=0.1, opacity=0.78)
        lean_lab.move_to([-3.75, 2.7, 0])          # upper centre-left: left edge >= -6.4, above the cone's rim
        self.at(t_eq3 - 0.1, FadeIn(eqbox), run_time=0.5)
        self.at(t_lean - 0.25, FadeIn(lean_lab), run_time=0.45)

        # ==================================================== D4 — two cones, the key comparison
        cones = plate3d(draw_cones, cam_cones, mblur=2).track(self)
        tag4 = tag3d().to_corner(UR, buff=0.22)
        self.until(S0("D4") - 0.5)
        self.swap_plates(wall, cones, run_time=0.6, also=[FadeIn(tag4), FadeOut(tag3), FadeOut(eqbox), FadeOut(lean_lab)])

        gL = ClockGauge(height=3.8, vmax=2.5, n_ticks=16, label=r"reading").shift([-6.25, -2.0, 0])
        gR = ClockGauge(height=3.8, vmax=2.5, n_ticks=16, label=r"reading").shift([6.25, -2.0, 0])
        gL.label.shift(RIGHT * 0.55); gR.label.shift(LEFT * 0.55)          # keep the gauge text inside the safe area
        gL.add_updater(lambda m, dt: m.vt.set_value(min(U_shared(self.now()), READ_FREE)))
        gR.add_updater(lambda m, dt: m.vt.set_value(U_shared(self.now()) if self.now() < D5_SPLIT else float(right_sol(self.now())[1][-1])))
        labL = T(r"no waves", 30, color=DIM).next_to(gL, DOWN, buff=0.14).shift(RIGHT * 0.55)
        labR = T(r"with a wave", 30, color=WAVE).next_to(gR, DOWN, buff=0.14).shift(LEFT * 0.55)

        self.at(t_cone - 0.2, FadeIn(gL), FadeIn(labL), run_time=0.45)
        self.at(t_waves4 - 0.2, FadeIn(gR), FadeIn(labR), run_time=0.45)

        # "extra ticks" bracket on the right gauge, from the wave-free level (0.93) to the sheared reading (1.384)
        pLo, pHi = gR.point_of(READ_FREE), gR.point_of(READ_55)
        xb = pLo[0] - 0.42
        brk = VGroup(
            Line([xb, pLo[1], 0], [xb, pHi[1], 0]).set_stroke(WHITE, 3),
            Line([xb + 0.12, pLo[1], 0], [xb, pLo[1], 0]).set_stroke(WHITE, 3),
            Line([xb + 0.12, pHi[1], 0], [xb, pHi[1], 0]).set_stroke(WHITE, 3),
        )
        ref0 = DashedLine([pLo[0] - 0.33, pLo[1], 0], [pLo[0] + 0.33, pLo[1], 0]).set_stroke(DIM, 3)
        extra = backed(T(r"extra ticks", 36), pad=0.1, opacity=0.82).next_to(brk, LEFT, buff=0.18)
        self.at(t_ticks - 0.2, FadeIn(brk), FadeIn(ref0), FadeIn(extra), run_time=0.5)
        self.until(S1("D4") - 0.3)

        # ==================================================== D5 — vary the band, never below the floor
        pf = gR.point_of(READ_FREE)                    # the GREEN wave-free floor the reading never drops below
        floor = VGroup(Line([pf[0] - 0.33, pf[1], 0], [pf[0] + 0.45, pf[1], 0]).set_stroke(FIN, 5),
                       T(r"no waves", 32, color=FIN))
        floor[1].next_to(floor[0], LEFT, buff=0.12)
        statement = T(r"later, never earlier", 48).move_to(UP * 3.0)
        eqD5 = backed(M(r"u_{*}=\varrho_{S}\int e^{\,\Xi}\,dv,\quad \Xi\ge 0", 30, color=DIM), pad=0.1, opacity=0.82)
        cite5 = Tex(r"eq. (3.27)", font_size=28, color=DIM)
        eq5box = VGroup(eqD5, cite5).arrange(DOWN, buff=0.1).move_to([-3.3, -1.82, 0])

        self.at(S0("D5") - 0.1, FadeOut(brk), FadeOut(ref0), FadeOut(extra), FadeOut(gL), FadeOut(labL),
                FadeOut(labR), FadeIn(floor), run_time=0.5)
        self.at(t_never - 0.2, FadeIn(statement), run_time=0.45)
        self.at(t_fact - 0.2, FadeIn(eq5box), run_time=0.5)
        self.until(S1("D5") + 0.1)
        # finish() (called by construct) fades everything to black at T1
