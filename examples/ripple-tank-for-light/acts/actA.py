"""Act A — the ripple tank, the camera's average, the team and the title (A1–A5, 0.00–69.47 s).

A1 a school ripple tank (kit WaveSim, the obstacle is the real flake's outline from Fig 1D); A2 the same waves become
light (field palette), a probe's oscilloscope, the speed-up and the numbers; A3 one pixel: E(t) -> E(t)^2 -> its
average (sign and crest timing are lost); A4 an FDTD simulation ends in the same squaring, next to the ordinary image of
the flake (Fig 1D); A5 the four authors, the grey image turns into the measured field (Fig 1C), title.
"""
import sys
from collections import deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kit import *

TANK_W, TANK_C = 13.4, UP * 0.68
NX, NY = 480, 216
TANK_H = TANK_W * NY / NX
RATE0, RATE1 = 50.0, 200.0           # sim cells per film second (water pace, and the x4 speed-up in A2)
MOVIE_W, MOVIE_C = 4.5, np.array([3.95, 0.55, 0])     # the A4 image / A5 field movie, right side


class SimImageT(SimImage):
    """kit.SimImage with a ValueTracker rate stores its sim-time target in `self.target`, which clashes with Manim's
    Mobject.target (None); this local copy keeps it in `_tsim` instead."""

    def update_to(self, t):
        if isinstance(self.rate, ValueTracker):
            if self._last is None: self._last, self._tsim = t, self.t_off
            self._tsim += max(0.0, t - self._last) * self.rate.get_value()
            self._last = t
            self.sim.run_to(self._tsim)
            self.pixel_array = self.render(self.sim)
            return self
        return super().update_to(t)


# ---------------------------------------------------------------- renders
def light_rgba(sim, scale=0.9, up=2):
    """The same waves as light: signed field palette, the flake painted as a dark slate with a soft rim."""
    u = ndi.zoom(sim.u, up, order=1) if up != 1 else sim.u
    out = field_rgba(u / scale, gamma=1.3)
    if sim.wall.any():
        wl = ndi.zoom(sim.wall.astype(float), up, order=1) > 0.5 if up != 1 else sim.wall
        out[wl, :3] = (30, 33, 40)
        rim = wl & ~ndi.binary_erosion(wl, iterations=2)
        out[rim, :3] = (150, 156, 166)
    return out


def water_rgba2(sim, gain=26.0, spec=0.9, light=(-0.6, 0.8), up=2, wall_color=(26, 34, 40)):
    """kit.water_rgba, but the shading (curvature, slope) is computed on the sim grid and only then upsampled: taking
    the Laplacian of a bilinear upsample leaves a fine vertical comb at every sim column."""
    u = sim.u
    pu = np.pad(u, 1, mode="edge")
    lap = pu[:-2, 1:-1] + pu[2:, 1:-1] + pu[1:-1, :-2] + pu[1:-1, 2:] - 4 * u
    gy, gx = np.gradient(u)
    k = np.clip(-lap * gain, 0, 1) ** 0.8
    sp = np.clip((gx * light[0] - gy * light[1]) * 1.8, 0, 1) ** 1.5 * spec
    I = np.clip(0.07 + 0.9 * k + sp, 0, 1)
    if up != 1: I = np.clip(ndi.zoom(I, up, order=3), 0, 1)
    c = np.array(ManimColor(WATER).to_rgb()) * 255; wh = np.array([255.0, 255.0, 255.0])
    rgb = c * np.clip(I / 0.7, 0, 1)[..., None] + (wh - c) * np.clip((I - 0.7) / 0.3, 0, 1)[..., None] * 0.8
    out = np.zeros(I.shape + (4,), np.uint8)
    out[..., :3] = np.clip(rgb, 0, 255); out[..., 3] = 255
    if sim.wall.any():
        wl = ndi.zoom(sim.wall.astype(float), up, order=1) > 0.5 if up != 1 else sim.wall
        out[wl, :3] = wall_color
        rim = wl & ~ndi.binary_erosion(wl, iterations=2)
        out[rim, :3] = (110, 140, 150)
    return out


def mixed_render(mix):
    """Water look -> light look, blended by the ValueTracker `mix` (0 water, 1 light)."""
    def render(sim):
        m = mix.get_value()
        if m <= 0.001: return water_rgba2(sim)
        if m >= 0.999: return light_rgba(sim)
        a = water_rgba2(sim).astype(np.float32); b = light_rgba(sim).astype(np.float32)
        return ((1 - m) * a + m * b).astype(np.uint8)
    return render


def cell_point(img, ix, iy, nx=NX, ny=NY):
    """Scene point of sim cell (ix, iy) on an image mobject showing the whole grid."""
    return img.get_corner(UL) + RIGHT * (ix + 0.5) / nx * img.width + DOWN * (iy + 0.5) / ny * img.height


# ---------------------------------------------------------------- the pixel's field (A3)
T_CAR = 0.115                         # carrier period in plot units (x in [-1, 1])
SIG = 0.36                            # envelope width


def E_fn(phi=0.0, sign=1.0):
    return lambda x: sign * np.exp(-0.5 * (x / SIG) ** 2) * np.cos(2 * np.pi * x / T_CAR + phi)


XS = np.linspace(-1, 1, 241)
PX, PY = (2.9, 4.4, 5.9), 1.05          # the three pixels of A3 (E, -E, shifted)
MEAN_E2 = float(np.mean([E_fn()(x) ** 2 for x in XS]))


def bars_for(ax, f, colored=True, width=2.6, opacity=0.62):
    """Thin vertical bars from the axis to f(x): the 'area' of the curve, one bar per sample, coloured by sign."""
    g = VGroup()
    for x in XS:
        y = f(x)
        c = (FPOS if y >= 0 else FNEG) if colored else INTEN
        g.add(Line(ax.c2p(x, 0), ax.c2p(x, y + (1e-4 if abs(y) < 1e-4 else 0))).set_stroke(c, width, opacity))
    return g


def curve_for(ax, f, color=WHITE, width=3.2):
    return VMobject().set_points_smoothly([ax.c2p(x, f(x)) for x in np.linspace(-1, 1, 600)]).set_stroke(color, width)


def flat_bars(ax, level, width=2.6, opacity=0.62):
    return VGroup(*[Line(ax.c2p(x, 0), ax.c2p(x, level)).set_stroke(INTEN, width, opacity) for x in XS])


def flat_curve(ax, level, color=WHITE, width=3.2):
    return VMobject().set_points_smoothly([ax.c2p(x, level) for x in np.linspace(-1, 1, 600)]).set_stroke(color, width)


def credit2(what, fs1=28, fs2=24):
    """Two-line credit: what it is, then the paper (kit.paper_credit wraps at the Tex line width when long)."""
    return VGroup(Tex(what, font_size=fs1, color=DIM),
                  Tex(r"Ashoka, Lim, Rao \& Zimin, arXiv:2603.02362 (CC BY 4.0)", font_size=fs2, color=DIM)).arrange(DOWN, aligned_edge=RIGHT, buff=0.07)


def eye_icon(w=1.0, color=INTEN):
    top = ArcBetweenPoints(LEFT * w / 2, RIGHT * w / 2, angle=-PI * 0.55)
    bot = ArcBetweenPoints(RIGHT * w / 2, LEFT * w / 2, angle=-PI * 0.55)
    iris = Circle(radius=w * 0.17).set_stroke(color, 2.4)
    pupil = Circle(radius=w * 0.07).set_stroke(width=0).set_fill(color, 1)
    return VGroup(top, bot).set_stroke(color, 2.6).add(iris, pupil)


class Scope(VGroup):
    """A small oscilloscope: the field at one sim cell over the last `window` film seconds, drawn as it is sampled."""

    def __init__(self, scene, sim, ix, iy, x0, x1, yc, gain, window=2.0, scale=0.75):
        super().__init__()
        self.scene, self.sim, self.ix, self.iy = scene, sim, ix, iy
        self.x0, self.x1, self.yc, self.gain, self.window, self.scale = x0, x1, yc, gain, window, scale
        self.hist = deque()
        self.trace = VMobject().set_stroke(WHITE, 3)
        self.head = glow_dot(FPOS, r=0.06)
        self.base = [c.get_fill_opacity() for c in self.head]
        self.add(self.trace, self.head)
        self.alpha = 0.0
        self.add_updater(lambda m, dt: m.refresh())

    def refresh(self):
        t = self.scene.now()
        v = float(self.sim.u[self.iy, self.ix]) / self.scale
        if not self.hist or t > self.hist[-1][0] + 1e-6: self.hist.append((t, v))
        while self.hist and self.hist[0][0] < t - self.window: self.hist.popleft()
        L = self.x1 - self.x0
        pts = [np.array([self.x1 - (t - ti) / self.window * L, self.yc + np.clip(vi, -1.15, 1.15) * self.gain, 0]) for ti, vi in self.hist]
        if len(pts) < 2: pts = [np.array([self.x1 - 0.01, self.yc, 0]), np.array([self.x1, self.yc, 0])]
        self.trace.set_points_as_corners(pts).set_stroke(WHITE, 3, self.alpha)
        self.head.move_to(pts[-1])
        col = FPOS if v >= 0 else FNEG
        for k, (c, o) in enumerate(zip(self.head, self.base)):
            c.set_fill(col if k < len(self.head) - 1 else WHITE, o * self.alpha)
        return self


class ActA(ActScene):
    ACT = "A"

    def build(self):
        self.a1_a2()
        self.a3()
        self.a4()
        self.a5()

    # ------------------------------------------------------------ A1 + A2: the tank, then light
    def a1_a2(self):
        self.mix = ValueTracker(0.0)
        self.rate = ValueTracker(RATE0)
        sim = ripple_tank(nx=NX, ny=NY)
        sim.run_to(5.0)
        self.sim = sim
        tank = SimImageT(sim, mixed_render(self.mix), width=TANK_W, t_start=0.0, rate=self.rate).move_to(TANK_C)
        tank.track(self)
        self.tank = tank
        # the push-in lives in an updater (an .animate would suspend the sim's updater and freeze the waves)
        push = lambda t: 1.0 + 0.03 * smooth(np.clip((t - 1.2) / 11.0, 0, 1))
        def tank_size(m, dt):
            m.width = TANK_W * push(self.now()); m.move_to(TANK_C)
        tank.add_updater(tank_size)
        rim_w = RoundedRectangle(corner_radius=0.12, width=TANK_W + 0.16, height=TANK_H + 0.16).move_to(TANK_C).set_stroke("#2C7F77", 3)
        rim_l = rim_w.copy().set_stroke("#5B6270", 3, 0)
        def rim_size(m, dt):
            m.stretch_to_fit_width(TANK_W * push(self.now()) + 0.16); m.stretch_to_fit_height(TANK_H * push(self.now()) + 0.16)
            m.move_to(TANK_C)
        rim_w.add_updater(rim_size)
        # the vibrating bar that makes the waves
        bar = Line(UP, DOWN).set_stroke(WATER, 6, 0.85)
        w_src = 2 * np.pi / 30.0

        def bar_up(m, dt):
            s = push(self.now())
            p = cell_point(tank, 34, NY / 2 - 0.5)
            m.put_start_and_end_on(p + UP * TANK_H * s * 0.43, p + DOWN * TANK_H * s * 0.43)
            m.shift(RIGHT * 0.025 * np.sin(w_src * self.sim.t))
            m.set_stroke(opacity=0.85 * (1 - self.mix.get_value()))
        bar.add_updater(bar_up)
        curtain = Rectangle(width=15, height=8.4).set_fill(BG, 1).set_stroke(width=0)
        self.add(tank, rim_w, rim_l, bar, curtain)
        self.at(0.1, FadeOut(curtain), run_time=1.45)

        # A1: a glow dot rides one crest ("follow every crest")
        iy_dot = 30
        st = {"ix": None}

        def ride(m, dt):
            row = self.sim.u[iy_dot]
            if st["ix"] is None:
                lo, hi = 105, 140
                st["ix"] = lo + int(np.argmax(row[lo:hi]))
            else:
                pred = st["ix"] + int(round(self.rate.get_value() * dt))
                lo, hi = max(0, pred - 6), min(NX, pred + 7)
                st["ix"] = lo + int(np.argmax(row[lo:hi]))
            m.move_to(cell_point(tank, st["ix"], iy_dot))
        rider = glow_dot(WHITE, r=0.09)
        self.until(W("A1", "follow") - 0.35)
        rider.add_updater(ride)
        self.play(FadeIn(rider, scale=0.4, suspend_mobject_updating=False), run_time=0.4)
        self.until(S1("A1") - 0.25)
        self.play(FadeOut(rider, suspend_mobject_updating=False), run_time=0.35)
        rider.clear_updaters(); self.remove(rider)

        # A2: the same waves become light
        t_light = W("A2", "light")
        self.until(t_light - 0.42)
        self.play(self.mix.animate.set_value(1.0), rim_w.animate.set_stroke(opacity=0), rim_l.animate.set_stroke(opacity=1),
                  run_time=0.85, rate_func=smooth)
        rim_l.add_updater(rim_size)
        # legend + scope card (top left)
        card_s = RoundedRectangle(corner_radius=0.12, width=4.1, height=2.15).set_stroke(DIM, 1.6).set_fill(PANEL, 0.9)
        card_s.move_to([-4.42, 2.5, 0])
        sw_p = Square(0.26).set_stroke(width=0).set_fill(FPOS, 1)
        sw_n = Square(0.26).set_stroke(width=0).set_fill(FNEG, 1)
        lp = M(r"E>0", 34); ln = M(r"E<0", 34)
        leg = VGroup(VGroup(sw_p, lp).arrange(RIGHT, buff=0.14), VGroup(sw_n, ln).arrange(RIGHT, buff=0.14)).arrange(RIGHT, buff=0.5)
        leg.move_to(card_s.get_top() + DOWN * 0.34)
        tag = illus("illustration").move_to([-5.55, -2.08, 0])
        tag_bg = backed(tag, pad=0.08)
        self.play(FadeIn(card_s), FadeIn(leg, shift=DOWN * 0.1), FadeIn(tag_bg), run_time=0.6)
        # probe + live trace at "swings back and forth"
        ix_p, iy_p = 150, 160
        probe = Circle(radius=0.12).set_stroke(WHITE, 3)
        probe.add_updater(lambda m, dt: m.move_to(cell_point(tank, ix_p, iy_p)))
        x0, x1, yc = card_s.get_left()[0] + 0.55, card_s.get_right()[0] - 0.25, card_s.get_center()[1] - 0.32
        axis = Line([x0 - 0.15, yc, 0], [x1 + 0.05, yc, 0]).set_stroke(DIM, 1.6)
        lE = M(r"E", 34, color=WHITE).move_to([x0 - 0.33, yc + 0.42, 0])
        lt = M(r"t", 34, color=DIM).next_to(axis, RIGHT, buff=0.06).shift(DOWN * 0.18 + LEFT * 0.08)
        scope = Scope(self, self.sim, ix_p, iy_p, x0, x1, yc, gain=0.55)
        pp = cell_point(tank, ix_p, iy_p)
        link = DashedLine(pp + UP * 0.12, card_s.get_bottom() + RIGHT * 0.6, dash_length=0.08).set_stroke(DIM, 1.6, 0.8)
        self.add(scope)
        t_sw = W("A2", "swings")
        self.until(t_sw - 0.45)
        self.play(FadeIn(probe, scale=1.6), FadeIn(axis), FadeIn(lE), FadeIn(lt), Create(link), run_time=0.5)
        sa = ValueTracker(0.0)
        scope.add_updater(lambda m, dt: setattr(m, "alpha", sa.get_value()))
        self.play(sa.animate.set_value(1.0), run_time=0.4)
        # speed-up through "hundreds of trillions of times every second", numbers top right
        card_n = RoundedRectangle(corner_radius=0.12, width=3.75, height=1.95).set_stroke(DIM, 1.6).set_fill(PANEL, 0.9)
        card_n.move_to([4.6, 2.52, 0])
        n1 = Tex(r"$\lambda = 1030$ nm", font_size=38)
        n2 = Tex(r"$f = 291$ THz", font_size=38)
        n3 = Tex(r"one cycle $\approx 3.4$ fs", font_size=38)
        nums = VGroup(n1, n2, n3).arrange(DOWN, aligned_edge=LEFT, buff=0.2).move_to(card_n)
        ta, tb = W("A2", "hundreds"), W("A2", "second")
        self.rate.add_updater(lambda m, dt: m.set_value(RATE0 + (RATE1 - RATE0) * smooth(np.clip((self.now() - ta) / (tb - ta), 0, 1))))
        self.add(self.rate)
        self.until(ta - 0.1)
        self.play(FadeIn(card_n), run_time=0.5)
        self.until(W("A2", "trillions") - 0.2)
        self.play(FadeIn(n1, shift=UP * 0.1), run_time=0.45)
        self.until(W("A2", "times") - 0.2)
        self.play(FadeIn(n2, shift=UP * 0.1), run_time=0.45)
        self.until(W("A2", "second") - 0.25)
        self.play(FadeIn(n3, shift=UP * 0.1), run_time=0.45)
        # the camera: what it records is a uniform grey (it cannot follow)
        cam = camera_icon(1.25).move_to([5.45, -1.38, 0])
        view = Square(0.86).set_stroke(INTEN, 2.4).set_fill(INTEN, 0.42).move_to([3.95, -1.38, 0])
        sight = DashedLine(cam.get_left() + RIGHT * 0.05, view.get_right(), dash_length=0.07).set_stroke(DIM, 2)
        cam_bg = RoundedRectangle(corner_radius=0.12, width=3.25, height=1.45).set_stroke(DIM, 1.6).set_fill(PANEL, 0.9).move_to([4.7, -1.38, 0])
        self.until(W("A2", "camera") - 0.55)
        self.play(FadeIn(cam_bg), FadeIn(cam, shift=LEFT * 0.25), run_time=0.5)
        self.play(Create(sight), FadeIn(view, scale=0.6), run_time=0.45)

        # out of A2 (silence 24.78 - 25.48): the tank goes dark, the camera's grey view becomes the pixel of A3
        curtain2 = Rectangle(width=15, height=8.4).set_fill(BG, 1).set_stroke(width=0).set_opacity(0)
        self.add(curtain2)
        self.bring_to_front(view)
        self.until(S1("A2") + 0.05)
        self.pix = view
        target = Square(1.2).set_stroke(INTEN, 3).set_fill(INTEN, 0.17).move_to([PX[0], PY, 0])
        ax = Axes(x_range=[-1, 1, 1], y_range=[-1.15, 1.15, 1], x_length=7.8, y_length=3.6, tips=False,
                  axis_config={"stroke_color": DIM, "stroke_width": 2, "include_ticks": False}).move_to([-2.75, 0.45, 0])
        self.ax = ax
        self.lab_t = M(r"t", 36, color=DIM).next_to(ax.x_axis, RIGHT, buff=0.12)
        self.play(curtain2.animate.set_fill(BG, 1), FadeOut(VGroup(card_s, leg, card_n, nums, cam, cam_bg, sight, axis, lE, lt, link, tag_bg)),
                  FadeOut(probe), Transform(view, target), sa.animate.set_value(0.0), FadeIn(ax), FadeIn(self.lab_t), run_time=0.6)
        self.rate.clear_updaters()
        for m in (tank, rim_w, rim_l, bar, scope, probe, link):
            m.clear_updaters()
        self.remove(tank, rim_w, rim_l, bar, scope, probe, link, curtain2)

    # ------------------------------------------------------------ A3: one pixel, E -> E^2 -> average
    def a3(self):
        ax = self.ax
        lab_E = M(r"E(t)", 38).move_to(ax.c2p(-0.86, 1.02))
        lab_E2 = M(r"E(t)^2", 38).move_to(lab_E.get_center() + RIGHT * 0.12)
        tag = illus("illustration").next_to(ax, DOWN, buff=0.2).align_to(ax, RIGHT)
        # the field arrives: bars + curve drawn left to right while the pixel collects energy
        f = E_fn()
        bars = bars_for(ax, f); curve = curve_for(ax, f)
        self.add(lab_E.set_opacity(0), tag.set_opacity(0))
        self.play(Create(bars, lag_ratio=1.0), Create(curve), self.pix.animate.set_fill(INTEN, 0.3),
                  lab_E.animate.set_opacity(1), tag.animate.set_opacity(1), run_time=3.4, rate_func=linear)
        self.wait(0.01)
        # square it ("average of the field squared")
        f2 = lambda x: f(x) ** 2
        self.until(W("A3", "average") - 0.1)
        self.play(Transform(bars, bars_for(ax, f2, colored=False)), Transform(curve, curve_for(ax, f2)),
                  ReplacementTransform(lab_E, lab_E2), run_time=0.95)
        # and average it: every bar settles to the mean, the pixel takes that grey
        self.until(W("A3", "squared") + 0.15)
        mean_lbl = M(r"\langle E^2 \rangle", 40, color=INTEN).next_to(ax.c2p(0.84, MEAN_E2), UP, buff=0.14)
        bright = Tex(r"brightness $\propto \langle E^2\rangle$", font_size=42, color=INTEN).move_to([PX[1], -0.8, 0])
        self.play(Transform(bars, flat_bars(ax, MEAN_E2)), Transform(curve, flat_curve(ax, MEAN_E2)),
                  self.pix.animate.set_fill(INTEN, 0.55), run_time=1.0)
        self.play(FadeIn(mean_lbl, shift=LEFT * 0.1), FadeIn(bright, shift=UP * 0.1), run_time=0.5)
        pl1 = M(r"E", 36).next_to(self.pix, DOWN, buff=0.18)
        self.play(FadeIn(pl1), run_time=0.3)
        # the sign is lost: -E gives the same grey
        self.until(W("A3", "sign") - 0.62)
        ghost = VGroup(bars_for(ax, f, opacity=0.5), curve_for(ax, f, width=2.6).set_stroke(opacity=0.8))
        self.play(FadeIn(ghost), run_time=0.3)
        fneg = E_fn(sign=-1.0)
        self.play(Transform(ghost[0], bars_for(ax, fneg, opacity=0.5)), Transform(ghost[1], curve_for(ax, fneg, width=2.6).set_stroke(opacity=0.8)), run_time=0.5)
        pix2 = self.pix.copy().set_fill(INTEN, 0.0).move_to([PX[1], PY, 0])
        pl2 = M(r"-E", 36).next_to(pix2, DOWN, buff=0.18)
        self.play(Transform(ghost[0], flat_bars(ax, MEAN_E2, opacity=0.5)), Transform(ghost[1], flat_curve(ax, MEAN_E2)),
                  FadeIn(pix2), FadeIn(pl2), run_time=0.55)
        self.play(pix2.animate.set_fill(INTEN, 0.55), FadeOut(ghost), run_time=0.3)
        # the timing of the crests is lost: shifted crests, same grey
        self.until(W("A3", "timing") - 0.25)
        g = E_fn(phi=PI / 2)
        ghost2 = VGroup(bars_for(ax, g, opacity=0.5), curve_for(ax, g, width=2.6).set_stroke(opacity=0.8))
        self.play(FadeIn(ghost2), run_time=0.3)
        pix3 = self.pix.copy().set_fill(INTEN, 0.0).move_to([PX[2], PY, 0])
        pl3 = Tex(r"shifted", font_size=36).next_to(pix3, DOWN, buff=0.18)
        self.play(Transform(ghost2[0], flat_bars(ax, MEAN_E2, opacity=0.5)), Transform(ghost2[1], flat_curve(ax, MEAN_E2)),
                  FadeIn(pix3), FadeIn(pl3), run_time=0.55)
        same = VGroup(M(r"=", 44, color=INTEN).move_to([(PX[0] + PX[1]) / 2, PY, 0]), M(r"=", 44, color=INTEN).move_to([(PX[1] + PX[2]) / 2, PY, 0]))
        self.play(pix3.animate.set_fill(INTEN, 0.55), FadeOut(ghost2), FadeIn(same), run_time=0.35)
        self.a3_mobs = [m for m in self.mobjects if not isinstance(m, ValueTracker)]

    # ------------------------------------------------------------ A4: FDTD squares too; the ordinary image
    def a4(self):
        side = 3.7
        small = ripple_tank(nx=200, ny=200, lam=22.0, scale=0.52, offset=(0.06, 0.0))
        simimg = SimImage(small, lambda s: light_rgba(s, scale=0.85), width=side, t_start=S0("A4") - 0.6, rate=40.0, prerun=260.0)
        simimg.move_to([0, 0.5, 0])
        grid = VGroup()
        for k in range(1, 12):
            grid.add(Line(simimg.get_corner(UL) + RIGHT * side * k / 12, simimg.get_corner(DL) + RIGHT * side * k / 12))
            grid.add(Line(simimg.get_corner(UL) + DOWN * side * k / 12, simimg.get_corner(UR) + DOWN * side * k / 12))
        grid.set_stroke(SIM, 1.1, 0.55)
        frame_l = Rectangle(width=side, height=side).move_to(simimg).set_stroke(SIM, 3)
        lab_l = Tex(r"FDTD", font_size=42, color=SIM).next_to(frame_l, UP, buff=0.18)
        self.until(S1("A3") + 0.24)
        self.play(*[FadeOut(m) for m in self.a3_mobs], run_time=0.22)
        self.play(FadeIn(simimg), Create(frame_l), FadeIn(grid, lag_ratio=0.02), run_time=0.3)
        simimg.track(self)
        self.until(W("A4", "simulations") - 0.15)
        self.play(FadeIn(lab_l, shift=DOWN * 0.1), run_time=0.45)
        # slide left, then the squaring arrow and the ordinary image of the real flake (Fig 1D)
        L_POS, R_POS = np.array([-3.75, 0.5, 0]), np.array([3.75, 0.5, 0])
        self.until(W("A4", "that") - 0.05)
        simimg.clear_updaters()
        sim_group = Group(simimg, frame_l, grid, lab_l)
        self.play(sim_group.animate.shift(L_POS - simimg.get_center()), run_time=0.6)
        simimg.track(self)
        img = img_mob(seq_rgba(smooth_up(val("f1D"), 2, 0.6), "gray", 0.1, 1.07), width=side).move_to(R_POS)
        frame_r = frame_of(img, INTEN, 2.4, r=0.02)
        arr = Arrow(frame_l.get_right() + RIGHT * 0.2, frame_r.get_left() + LEFT * 0.2, buff=0, stroke_width=5,
                    max_tip_length_to_length_ratio=0.12).set_color(INTEN)
        sq = M(r"\langle |E|^2 \rangle", 44, color=INTEN).next_to(arr, UP, buff=0.15)
        cred = credit2(r"the ordinary image of the flake, Fig.~1D").next_to(frame_r, DOWN, buff=0.16).align_to(frame_r, RIGHT)
        self.until(W("A4", "squaring") - 0.25)
        self.play(GrowArrow(arr), FadeIn(sq, shift=UP * 0.1), run_time=0.55)
        self.play(FadeIn(img), Create(frame_r), FadeIn(cred), run_time=0.6)
        self.img, self.frame_r = img, frame_r
        # "calculate" vs "watch"
        self.until(W("A4", "calculate") - 0.2)
        self.play(Circumscribe(frame_l, color=SIM, buff=0.06, time_width=0.6), grid.animate.set_stroke(opacity=0.9), run_time=0.9)
        eye = eye_icon(0.95).move_to(R_POS + UP * 2.45 + LEFT * 0.3)
        qm = Tex(r"?", font_size=52, color=DIM).next_to(eye, RIGHT, buff=0.2)
        self.until(W("A4", "watch") - 0.4)
        self.play(FadeIn(eye, shift=DOWN * 0.1), FadeIn(qm), run_time=0.5)
        # into A5: the left panel leaves, the grey image moves right (done before "Arjun")
        self.until(S1("A4") - 0.15)
        simimg.clear_updaters()
        self.play(FadeOut(VGroup(frame_l, grid, lab_l, arr, sq, eye, qm, cred)), FadeOut(simimg),
                  Group(img, frame_r).animate.scale(MOVIE_W / side).move_to(MOVIE_C), run_time=0.55)

    # ------------------------------------------------------------ A5: the team, the measured field, the title
    def a5(self):
        names = [("Arjun Ashoka", "arjun"), ("Juhwan Lim", "joo-hwan"), ("Akshay Rao", "akshay"), ("Dmitry Zimin", "dmitry")]
        rows = VGroup()
        for k, (n, key) in enumerate(names):
            rows.add(Tex(n, font_size=52).move_to([-6.2, 2.35 - 0.86 * k, 0], aligned_edge=LEFT))
        for k, (n, key) in enumerate(names):
            self.until(W("A5", key) - 0.2)
            self.play(FadeIn(rows[k], shift=RIGHT * 0.15), run_time=0.45)
        aff1 = Tex(r"Cavendish Laboratory, Cambridge", font_size=38, color=DIM).move_to([-6.2, -1.05, 0], aligned_edge=LEFT)
        aff2 = Tex(r"ETH Z\"{u}rich", font_size=38, color=DIM).move_to([-6.2, -1.7, 0], aligned_edge=LEFT)
        self.until(W("A5", "cavendish") - 0.2)
        self.play(FadeIn(aff1, shift=RIGHT * 0.15), run_time=0.45)
        self.until(W("A5", "eth") - 0.2)
        self.play(FadeIn(aff2, shift=RIGHT * 0.15), run_time=0.45)
        # "records the field itself": the grey image becomes the measured field (Fig 1C), looping one cycle
        img, frame_r = self.img, self.frame_r
        t_rec = W("A5", "records")
        frames = field_frames("f1C")
        fb = Flipbook(frames, width=img.width, loop=(t_rec, 0.36)).move_to(img).track(self)
        fb_frame = frame_of(fb, DIM, 1.6, r=0.02)
        H = fb.height; Wd = fb.width
        dl = [Tex(rf"${t:+.2f}$ fs".replace("+", ""), font_size=34) for t in F1C_T]
        for d in dl: d.move_to(fb.get_corner(DL) + RIGHT * Wd * 0.25 + UP * H * 0.105)
        delay = VGroup(*dl)
        op = ValueTracker(0.0)
        delay.add_updater(lambda m, dt: [d.set_opacity(op.get_value() if i == fb.index_at(self.now()) else 0.0) for i, d in enumerate(m)])
        sbar = scale_bar(fb, 5, PX_PER_UM["f1C"] * 4, frames[0].shape[1], fs=30, buff=0.16)
        mtag = measured_tag().next_to(fb_frame, UP, buff=0.12).align_to(fb_frame, LEFT)
        cred = credit2(r"Fig.~1C, recoloured").next_to(fb_frame, DOWN, buff=0.14).align_to(fb_frame, RIGHT)
        self.until(t_rec - 0.3)
        fb.add_updater(lambda m, dt: m.set_opacity(op.get_value()))
        self.add(fb, delay, op)
        self.play(op.animate.set_value(1.0), FadeOut(img), ReplacementTransform(frame_r, fb_frame), FadeIn(mtag), FadeIn(cred),
                  FadeIn(sbar), run_time=0.7)
        self.fb, self.op = fb, op
        # the title with "all-optical ripple tank", then the authors' own words and the paper
        title = VGroup(Tex(r"A Ripple Tank", font_size=96), Tex(r"for Light", font_size=96)).arrange(DOWN, aligned_edge=LEFT, buff=0.24)
        quote = Tex(r"\textit{``An all-optical ripple-tank.''}", font_size=38, color=HIST)
        sub = VGroup(Tex(r"Electric Field Resolved Image Formation", font_size=32, color=DIM),
                     Tex(r"in a Widefield Optical Microscope", font_size=32, color=DIM),
                     Tex(r"arXiv:2603.02362 \textperiodcentered\ 2026", font_size=32, color=DIM)).arrange(DOWN, aligned_edge=LEFT, buff=0.12)
        block = VGroup(title, quote, sub).arrange(DOWN, aligned_edge=LEFT, buff=0.42).move_to([-6.2, 0.55, 0], aligned_edge=LEFT)
        self.until(W("A5", "all-optical") - 0.5)
        self.play(FadeOut(VGroup(rows, aff1, aff2), shift=LEFT * 0.2), run_time=0.45)
        self.play(FadeIn(title, shift=UP * 0.15), run_time=0.8)
        self.until(W("A5", "their") - 0.2)
        self.play(FadeIn(quote, shift=UP * 0.1), run_time=0.5)
        self.play(FadeIn(sub, shift=UP * 0.1), run_time=0.6)

    def finish(self, fade=0.6):
        """As kit's finish, but the measured movie fades through its opacity tracker (a FadeOut on a tracked Flipbook
        does not fade: Manim runs the updaters of the animation's own copies, which reset the pixels every frame)."""
        self.until(self.T1 - fade - 1 / 60)
        mobs = [m for m in self.mobjects if not isinstance(m, ValueTracker) and m is not self.fb]
        self.play(*[FadeOut(m) for m in mobs], self.op.animate.set_value(0.0), run_time=fade)
        self.fb.clear_updaters(); self.remove(self.fb)
        self.until(self.T1 - 1 / 60)
        self.wait(max(1 / 60, self.T1 - self.now()))
