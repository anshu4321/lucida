"""Act A — open (0.00–77.05 s). A flash draws a light cone; the cone becomes the stage of gravity; leaning cones mean
falling; quantum wants many at once; the title card over a turning diamond. One 3D lumen plate, camera never stops."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kit import *

# ---- fixed geometry of this act (seed nothing per frame; these are constants) --------------------------------------
R_CONE = 4.4                                   # the future light cone: radius r sits at height r (45 degrees)
RING_RS = R_CONE * (np.arange(1, 10) / 9.0)    # nine snapshot rings, small below, large above
SPARKS = [(0.46, 0.70), (0.70, 2.50), (0.34, 4.40)]   # (speed < 1, azimuth): tracks steeper than the 45 deg wall
GX0, GY0 = 0.0, 3.0                            # the one foreground cone that ghosts first (A4), near the camera
D_R = 1.5                                      # the title-card diamond
AXIS_H = 4.2                                    # full height of the "time" axis (kept in frame through the camera tilt)


# ---- pieces of the picture (pure: given scalars, add light to the stage) -------------------------------------------
def draw_lamp(st, a):
    """A lamp glowing in the dark before it flashes: a bright point and a faint pool of light on the floor."""
    if a <= 0.002: return
    st.points(np.array([[0.0, 0.0, 0.03]]), "#FFFFFF", size=0.065, intensity=3.4 * a, world=True)
    st.points(np.array([[0.0, 0.0, 0.01]]), "#9FC2FF", size=0.75, intensity=0.42 * a, world=True)


def draw_apex(st, a):
    if a <= 0.002: return
    st.points(np.array([[0.0, 0.0, 0.0]]), "#FFFFFF", size=0.05, intensity=5.0 * a, world=True)


def draw_body_sphere(st, a):
    """The heavy body: a glowing warm sphere (stacked points, radius ~0.35) with a soft warm halo."""
    if a <= 0.002: return
    o = np.array([[0.0, 0.0, 0.0]])
    st.points(o, "#FFDCA0", size=0.62, intensity=0.42 * a, world=True)    # soft warm halo
    st.points(o, "#FFE8C0", size=0.36, intensity=1.5 * a, world=True)     # the sphere (radius ~0.35)
    st.points(o, "#FFF6E6", size=0.20, intensity=5.5 * a, world=True)     # bright warm core


# the ring of cones nearest the heavy body (drawn bright over a dimmed field so the lean reads) -----------------------
_FX, _FY = np.arange(-6, 7) * 1.5, np.arange(-4, 5) * 1.5
_GX, _GY = [v.ravel() for v in np.meshgrid(_FX, _FY, indexing="ij")]
_NEAR = (np.hypot(_GX, _GY) > 1.2) & (np.hypot(_GX, _GY) < 3.4)
_NX, _NY = _GX[_NEAR], _GY[_NEAR]


def draw_near_cones(st, mass, a, h=0.55, nph=16):
    """The cones nearest the body, drawn bright and leaning (matching cone_field) so the lean is unmistakable."""
    if a <= 0.002: return
    ph = np.linspace(0, TAU, nph, endpoint=False)
    lean = cone_lean(_NX, _NY, mass)
    base = np.stack([_NX, _NY, 0 * _NX], -1)
    top = np.stack([_NX[:, None] + h * np.cos(ph)[None] + lean[:, :1] * h,
                    _NY[:, None] + h * np.sin(ph)[None] + lean[:, 1:] * h,
                    np.full((len(_NX), nph), h)], -1)
    st.segments(np.repeat(base[:, None], nph, 1), top, GOLD, width=0.009, intensity=0.95 * a, world=True)
    st.strands(top, GOLD, width=0.014, intensity=2.3 * a, world=True, closed=True)


def draw_ghost_cone(st, X, Y, mass, t, a, spread=0.55, ncopy=5, h=0.55, nph=16):
    """One cone held in several arrangements at once: ncopy VIOLET copies leaning different ways, breathing."""
    if a <= 0.002: return
    ph = np.linspace(0, TAU, nph, endpoint=False)
    base_lean = cone_lean(np.array([X]), np.array([Y]), mass)[0]
    base = np.array([X, Y, 0.0])
    for k in range(ncopy):
        ang = k * TAU / ncopy + 0.35 * np.sin(0.5 * t + 0.8 * k)
        mag = (spread / h) * (0.78 + 0.22 * np.sin(0.55 * t + 1.9 * k))
        lean = base_lean + np.array([np.cos(ang), np.sin(ang)]) * mag
        top = np.stack([X + h * np.cos(ph) + lean[0] * h, Y + h * np.sin(ph) + lean[1] * h, np.full(nph, h)], -1)
        w = a / (ncopy ** 0.5)
        st.segments(np.repeat(base[None], nph, 0), top, GHOST, width=0.009, intensity=0.95 * w, world=True)
        st.strands(top, GHOST, width=0.013, intensity=1.9 * w, world=True, closed=True)


def draw_time_axis(st, h, a):
    if a <= 0.002 or h <= 0.04: return
    st.strands(np.array([[0.0, 0.0, 0.0], [0.0, 0.0, h]]), "#FFFFFF", width=0.010, intensity=2.6 * a, world=True)
    st.points(np.array([[0.0, 0.0, h]]), "#FFFFFF", size=0.05, intensity=5.0 * a, world=True)


def draw_stack_rings(st, t, t_stack, a, shrink=1.0):
    """Snapshots of the spreading ring lifted to height = radius; small rings lift first (reads as stacking)."""
    if a <= 0.002: return
    for k, r in enumerate(RING_RS):
        t0k = t_stack + 0.30 + k * 0.22
        rise = ramp(t, t0k, t0k + 1.60)
        vis = ramp(t, t0k - 0.35, t0k + 0.15)         # the snapshot appears only as it lifts (never flat before «stack»)
        if vis <= 0.002: continue
        z = rise * r
        st.strands(ring_pts((0.0, 0.0, z * shrink), r * shrink, 220), WALL_LO, width=0.013, intensity=1.9 * a * vis, world=True)


def draw_cone_sheet(st, r1, a):
    """Hundreds of fine rays (96 generators) weave the rings into one BLUE future cone."""
    if a <= 0.002 or r1 <= 0.06: return
    G = cone_grid((0.0, 0.0, 0.0), 0.03, r1, sign=1, nphi=96, nr=40)
    st.sheet(G, WALL_LO, intensity=a, grid=(96, 0), lw=(0.5, 0.5), line=0.85, fill=0.014, rim=0.26, back=0.5, wrap_u=True)


def draw_sparks(st, prog, a, zmax=4.1):
    """Two or three sparks leaving the flash: straight tracks inside the cone, steeper than its wall, never crossing."""
    if a <= 0.002 or prog <= 0.0: return
    for v, phi in SPARKS:
        z = prog * zmax
        head = np.array([v * z * np.cos(phi), v * z * np.sin(phi), z])
        st.strands(np.array([[0.0, 0.0, 0.03], head]), "#FFFFFF", width=0.008, intensity=2.2 * a, world=True)
        st.points(head[None], "#FFFFFF", size=0.045, intensity=5.0 * a, world=True)


class ActA(ActScene):
    ACT = "A"

    def build(self):
        T0 = self.T0
        D = Diamond((0.0, 0.0, 0.0), D_R)

        # ---- cue times (global seconds), taken from the spoken words ---------------------------------------------
        t_flash = W("A1", "flashes")                      # 1.92
        t_stack = W("A2", "stack")                        # 11.42
        t_time = W("A2", "time")                          # 13.10
        t_cone = W("A2", "cone")                          # 16.78
        t_spacetime = W("A2", "spacetime")                # 17.50
        t_outruns = W("A2", "outruns")                    # 19.74
        t_outside = W("A2", "outside")                    # 23.58
        t_heavy = W("A3", "heavy")                        # 30.65
        t_released = W("A3", "released")                  # 33.88
        t_many = W("A4", "many")                          # 44.82
        t_black = W("A5", "black")                        # 50.24
        t_begin = W("A5", "beginning")                    # 51.44
        t_require = W("A5", "require")                    # 53.36
        t_theory = W("A5", "theory")                      # 58.84
        t_venk = W("A6", "venkatesa")                     # 63.18
        t_proposal = W("A6", "proposal")                  # 66.38
        t_built = W("A6", "built")                        # 68.46
        t_explains = W("A6", "explains")                  # 71.34

        flash_speed = R_CONE / (t_stack - t_flash)        # ring reaches the top snapshot exactly at «stack»

        # ---- the moving camera (pure function of t): looks down on the floor, drops for the cone, pulls back and
        #      up over the floor of cones, then settles low on the diamond --------------------------------------
        def cam(t):
            az = 62.0 + 0.75 * (t - T0)
            el = (38.0 - 24.0 * ramp(t, 13.5, 17.2) + 20.0 * ramp(t, 27.0, 31.0)   # 38->14 (cone), 14->34 (in/up on body)
                  - 4.0 * ramp(t, 39.0, 42.0) - 10.0 * ramp(t, 61.5, 66.5))        # 34->30 (ghost), 30->20 (diamond)
            dist = (11.3 - 3.3 * ramp(t, 27.0, 31.0) - 2.0 * ramp(t, 39.0, 42.0)   # in on body, closer on ghost
                    + 12.0 * ramp(t, 48.0, 56.0) - 1.0 * ramp(t, 61.5, 66.5))      # pull back over the whole floor, diamond
            ty = 3.0 * ramp(t, 39.0, 42.0) * (1.0 - ramp(t, 48.0, 54.0))           # pan to the ghost cone, then back
            tz = (0.4 + 1.8 * ramp(t, 12.5, 18.0) - 1.7 * ramp(t, 27.0, 31.0) - 0.1 * ramp(t, 39.0, 42.0)
                  + 0.4 * ramp(t, 48.0, 54.0) + 1.9 * ramp(t, 61.5, 66.5))
            return orbit(az, el, dist, (0.0, ty, tz), fov=30.0)

        # which cones carry the quantum ghosting: one near the camera, widening to the whole floor from «require»
        def make_only(t):
            spread = ramp(t, t_require, t_require + 4.0)
            sig2 = 2.0 * 0.60 ** 2

            def only(X, Y):
                g = np.exp(-((X - GX0) ** 2 + (Y - GY0) ** 2) / sig2)
                return np.clip(np.maximum(g, spread), 0.0, 1.0)
            return only

        def draw(t, st):
            dust(st)
            # ---- A1: a lamp in the dark, then a flash whose ring spreads across the floor -------------------
            floor_a = 1.0 - ramp(t, 25.5, 28.5)
            draw_floor(st, a=floor_a)
            if t < t_flash:
                draw_lamp(st, a=0.4 + 0.6 * ramp(t, 1.0, t_flash))
            draw_flash(st, t, t_flash, speed=flash_speed, a=1.0 - ramp(t, 11.0, 13.2), rings=3, rmax=R_CONE)
            draw_apex(st, a=ramp(t, t_flash, t_flash + 0.5) * (1.0 - ramp(t, 25.0, 27.0)))

            # ---- A2: stack the snapshots into a cone in spacetime; sparks stay inside it --------------------
            shrink = lerp(1.0, 0.12, ramp(t, 26.3, 29.8))     # the single cone shrinks into one of many
            build_a = 1.0 - ramp(t, 28.0, 30.2)
            draw_time_axis(st, AXIS_H * ramp(t, t_stack, 16.9), a=1.0 - ramp(t, 24.5, 26.5))
            draw_stack_rings(st, t, t_stack, a=build_a, shrink=shrink)
            draw_cone_sheet(st, R_CONE * ramp(t, t_cone - 0.2, 19.3) * shrink, a=ramp(t, 16.5, 18.5) * build_a)
            draw_sparks(st, clamp01((t - 19.45) / 4.85), a=1.0 - ramp(t, 24.8, 26.8))   # constant-speed, leave at «outruns»

            # ---- A3-A5: a heavy body makes the near cones lean; a ball falls; one cone ghosts, then all -----
            field_in = ramp(t, 26.3, 28.8)                         # the floor of cones fades in
            field_dim = (1.0 - 0.45 * ramp(t, 29.5, 31.0)) * (1.0 - 0.36 * ramp(t, 42.0, 44.0))   # dim far: body, then ghost
            field_dim = field_dim + (1.0 - field_dim) * ramp(t, 53.0, 57.0)                        # back up as ghosting spreads
            field_a = field_in * field_dim * (1.0 - ramp(t, 62.0, 66.5))
            mass = 1.8 * ramp(t, t_heavy, t_heavy + 1.6)           # strong lean so it reads near the body
            cf_ghosts = ramp(t, 53.0, 57.0)                        # the whole floor ghosts VIOLET in A5
            cone_field(st, t, a=field_a, mass=mass, ghosts=cf_ghosts, only=make_only(t))
            draw_near_cones(st, mass, a=ramp(t, 29.8, 31.5) * (1.0 - ramp(t, 39.0, 41.0)))   # near cones bright in A3
            draw_body_sphere(st, a=ramp(t, t_heavy, t_heavy + 1.0) * (1.0 - 0.55 * ramp(t, 41.0, 44.0)) * (1.0 - ramp(t, 62.0, 66.0)))
            draw_fall(st, ramp(t, t_released, 38.4), start=(3.4, -1.3), mass=mass if t > t_released else 1.0,
                      a=ramp(t, t_released, t_released + 0.12) * (1.0 - ramp(t, 41.5, 43.5)))
            draw_ghost_cone(st, GX0, GY0, mass, t,                  # A4: one cone in several arrangements, over the dim field
                            a=ramp(t, t_many - 0.6, t_many + 1.0) * (1.0 - ramp(t, 53.0, 55.5)))

            # ---- A6: one diamond forms out of light, the title card's backdrop ------------------------------
            draw_diamond(st, D, t=t, a=ramp(t, 62.5, 65.0),
                         lo=ramp(t, 62.8, 66.0), up=ramp(t, 63.2, 66.3), rim=ramp(t, 65.5, 67.5),
                         beads=ramp(t, 66.5, 69.5), beads_up=0.8 * ramp(t, 67.0, 70.0), gens=96)

        plate = plate3d(draw, cam, mblur=2).track(self)
        self.add_plate(plate, 1.0, run_time=0.6)

        # ---- A2 text: the honesty tag, the time axis label, "spacetime", "nothing gets outside" --------------
        tag = backed(tag3d(), opacity=0.85).to_corner(UR, buff=0.2)
        self.at(t_stack - 0.2, FadeIn(tag), run_time=0.4)

        lab_time = backed(T(r"time", 38), opacity=0.7)
        self.until(t_time - 0.2)
        follow(lab_time, plate, lambda tt: np.array([0.0, 0.0, AXIS_H * ramp(tt, t_stack, 16.9)]), RIGHT * 0.7 + UP * 0.05)
        self.play(FadeIn(lab_time), run_time=0.4)

        lab_space = backed(T(r"spacetime", 40), opacity=0.7).move_to([4.75, 2.75, 0])
        self.at(t_spacetime - 0.2, FadeIn(lab_space), FadeOut(lab_time), run_time=0.45)

        note_out = backed(T(r"nothing gets outside", 36), opacity=0.78).move_to([-4.0, 3.15, 0])
        self.at(t_outside - 0.2, FadeIn(note_out), run_time=0.45)

        self.until(25.2)
        self.play(FadeOut(lab_space), FadeOut(note_out), run_time=0.6)          # A3 carries no text

        # ---- A4: one cone splits into violet copies; the word "quantum" by it --------------------------------
        lab_q = backed(T(r"quantum", 44, color=GHOST), opacity=0.72)
        self.until(t_many - 0.2)
        follow(lab_q, plate, np.array([GX0, GY0, 1.0]), UP * 0.78 + RIGHT * 0.15)
        self.play(FadeIn(lab_q), run_time=0.45)

        # ---- A5: the two notes (readable over the field) and the statement -----------------------------------
        n_bh = backed(T(r"inside a black hole", 34), opacity=0.78).to_corner(UL, buff=0.4).shift(DOWN * 0.1)
        self.at(t_black - 0.2, FadeIn(n_bh), run_time=0.4)
        n_un = backed(T(r"the beginning of the universe", 34), opacity=0.78).next_to(n_bh, DOWN, aligned_edge=LEFT, buff=0.18)
        self.at(t_begin - 0.2, FadeIn(n_un), run_time=0.4)

        stmt = backed(T(r"quantum gravity: no agreed theory", 44)).move_to([0.0, 3.2, 0])
        self.at(t_theory - 0.2, FadeIn(stmt), FadeOut(n_bh), FadeOut(n_un), run_time=0.5)

        # ---- A6: fade the floor's text, form the diamond, raise the title card -------------------------------
        self.until(61.8)
        self.play(FadeOut(stmt), FadeOut(lab_q), run_time=0.55)

        b = title_block()
        self.until(t_venk - 0.35)
        self.dim_plate(plate, 0.6, run_time=0.6,
                       also=[FadeIn(backed(b["name"], opacity=0.8)), FadeIn(backed(b["affil"], opacity=0.8))])
        self.at(t_proposal - 0.2, FadeIn(b["title"]), Create(b["rule"]), run_time=0.6)
        self.at(t_explains - 0.2, FadeIn(b["paper"]), FadeIn(b["arx"]), run_time=0.6)
        # finish() runs automatically: it fades the text and the plate to black exactly at T1 = 77.05
