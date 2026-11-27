"""Act B — how a slow camera records a fast wave (B1–B6, 69.47–151.53 s).

B1–B3 sit on one "interference bench": a weak wave E (white, lobes blue/orange by sign) on a time axis, a pixel and a
brightness meter on the right. Squaring hides the sign (B1); a strong gold reference R adds the cross term 2RE (B2,
equation with the green box; the meter shows the cross term as a green segment above or below the R²+E² baseline);
sliding R (delay τ) makes the cross term trace E's oscillation (B3), and frames at successive delays become the measured
trace of Fig 1B. B4 is the setup: the paper's rendering, then our bench schematic with travelling wave packets. B5 is the
crystal face-on: the even green glow (SHG ∝ E_ref²), the green copy of the image (SFG ∝ E_ref E_img), and their
interference on the camera (cross term ∝ E_img). B6: the carrier drifts under the envelope from shot to shot in lockstep
in both copies, so it cancels in φ_img − φ_ref; summary card.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kit import *

LB = "B"
A_WEAK, A_REF = 0.55, 1.15          # bench amplitudes (axis units)


# ---------------------------------------------------------------- helpers
def bench_axes(center, x_len=7.4, y_len=2.6, x_max=3.0, y_max=1.55):
    ax = Axes(x_range=[0, x_max, 0.5], y_range=[-y_max, y_max, 0.5], x_length=x_len, y_length=y_len, tips=False,
              axis_config={"stroke_color": DIM, "stroke_width": 2, "include_ticks": False})
    ax.move_to(center)
    return ax


def pixel_sq(side=1.25):
    return Square(side).set_stroke(INTEN, 2.4).set_fill(INTEN, 0.0)


def polyline_point(pts, s):
    """Point and unit direction at arc length s along a polyline (clamped)."""
    for a, b in zip(pts[:-1], pts[1:]):
        L = np.linalg.norm(b - a)
        if s <= L or b is pts[-1]:
            u = (b - a) / max(L, 1e-9)
            return a + u * min(max(s, 0), L), u
        s -= L
    return pts[-1], (pts[-1] - pts[-2]) / np.linalg.norm(pts[-1] - pts[-2])


def path_len(pts):
    return float(sum(np.linalg.norm(b - a) for a, b in zip(pts[:-1], pts[1:])))


def packet_at(pts, s, color, lam=0.22, sigma=0.22, amp=0.16, width=3.2, n=90):
    c, u = polyline_point(pts, s)
    nrm = np.array([-u[1], u[0], 0])
    xs = np.linspace(-3 * sigma, 3 * sigma, n)
    P = [c + u * x + nrm * amp * np.exp(-0.5 * (x / sigma) ** 2) * np.sin(2 * np.pi * x / lam) for x in xs]
    core = VMobject().set_points_smoothly(P).set_stroke(color, width)
    return VGroup(core.copy().set_stroke(color, width * 3.2, 0.18), core)


def beam(pts, color, width=3.0, opacity=0.85):
    line = VMobject().set_points_as_corners([np.array(p, float) for p in pts]).set_stroke(color, width, opacity)
    glow = line.copy().set_stroke(color, width * 4, 0.12)
    return VGroup(glow, line)


def pulse_curve(cx, cy, w, amp, phi, color, lam=0.36, sigma=0.55, width=3.2, n=260):
    xs = np.linspace(-w / 2, w / 2, n)
    pts = [np.array([cx + x, cy + amp * np.exp(-0.5 * (x / sigma) ** 2) * np.cos(2 * np.pi * x / lam + phi), 0]) for x in xs]
    return VMobject().set_points_smoothly(pts).set_stroke(color, width)


def envelope_curve(cx, cy, w, amp, sigma=0.55, sign=1, n=120):
    xs = np.linspace(-w / 2, w / 2, n)
    pts = [np.array([cx + x, cy + sign * amp * np.exp(-0.5 * (x / sigma) ** 2), 0]) for x in xs]
    return DashedVMobject(VMobject().set_points_smoothly(pts), num_dashes=26).set_stroke(DIM, 1.6, 0.8)


def tint_rgba(intensity, color, alpha_gain=1.0):
    """A 0..1 intensity map as a glowing single-colour RGBA on black."""
    c = np.array(ManimColor(color).to_rgb()) * 255
    x = np.clip(intensity, 0, 1)[..., None]
    out = np.zeros(intensity.shape + (4,), np.uint8)
    out[..., :3] = np.clip(c * x + (255 - c) * np.clip(x - 0.8, 0, 1) * 1.2, 0, 255)
    out[..., 3] = (np.clip(x[..., 0] * alpha_gain, 0, 1) * 255).astype(np.uint8)
    return out


class ActB(ActScene):
    ACT = LB

    def build(self):
        tick = Mobject(); tick.add_updater(lambda m, dt: None); self.add(tick)     # keeps redraw-updaters live during waits
        self.bench()
        self.setup_shot()
        self.crystal_shot()
        self.drift_shot()

    # ------------------------------------------------------------ B1–B3: the interference bench
    def bench(self):
        sgn = ValueTracker(1.0)        # weak wave sign (+1: its crests under the reference's crests once aligned)
        ref_a = ValueTracker(0.0)      # reference visibility 0..1
        tau = ValueTracker(0.25)       # reference delay in cycles (a quarter cycle off at first: no cross term)
        cen = ValueTracker(0.55)       # bench vertical centre (moves up in B2 to make room for the equation)
        BX = -2.3
        ax = bench_axes([BX, 0.55, 0], x_len=8.2, y_len=3.0)
        ax.add_updater(lambda m: m.move_to([BX, cen.get_value(), 0]))

        E = lambda x: sgn.get_value() * A_WEAK * np.sin(2 * np.pi * x)
        R = lambda x: ref_a.get_value() * A_REF * np.sin(2 * np.pi * (x - tau.get_value()))
        fill = always_redraw(lambda: signed_fill(ax, E, (0, 3), n=240, opacity=0.45))
        e_curve = always_redraw(lambda: wave_path(ax, E, (0, 3), WHITE, 3.6, n=240))
        r_curve = always_redraw(lambda: wave_path(ax, R, (0, 3), SAMP, 4.2, n=240).set_stroke(opacity=ref_a.get_value()))
        e_lab = M("E", 46, WHITE)
        e_lab.add_updater(lambda m: m.next_to(ax.c2p(3.0, 0), RIGHT, buff=0.15).shift(UP * 0.4))
        r_lab = M("R", 46, SAMP)
        r_lab.add_updater(lambda m: m.next_to(ax.c2p(3.0, 0), RIGHT, buff=0.15).shift(DOWN * 0.4).set_opacity(ref_a.get_value()))

        # fade in by B1's first word
        self.until(self.T0 + 0.15)
        self.play(FadeIn(ax), FadeIn(fill), Create(e_curve), FadeIn(e_lab), run_time=1.2)
        self.add(r_curve, r_lab)

        # B1: crest and trough, squared alike
        crest_pt, trough_pt = ax.c2p(1.25, A_WEAK), ax.c2p(1.75, -A_WEAK)
        c_dot = glow_dot(FPOS, 0.1).move_to(crest_pt)
        t_dot = glow_dot(FNEG, 0.1).move_to(trough_pt)
        c_tag = Tex("crest", font_size=38, color=FPOS).next_to(crest_pt, UP, buff=0.22)
        t_tag = Tex("trough", font_size=38, color=FNEG).next_to(trough_pt, DOWN, buff=0.22)
        self.at(W("B1", "crest") - 0.15, FadeIn(c_dot, scale=0.5), FadeIn(c_tag, shift=DOWN * 0.1), run_time=0.5)
        self.at(W("B1", "trough") - 0.15, FadeIn(t_dot, scale=0.5), FadeIn(t_tag, shift=UP * 0.1), run_time=0.5)

        p1 = pixel_sq(1.3).set_stroke(FPOS, 3).move_to([3.35, 0.7, 0]); p2 = pixel_sq(1.3).set_stroke(FNEG, 3).move_to([5.55, 0.7, 0])
        q1 = M(r"(+E)^2", 46, FPOS).next_to(p1, DOWN, buff=0.3)
        q2 = M(r"(-E)^2", 46, FNEG).next_to(p2, DOWN, buff=0.3)
        eq = M("=", 56).move_to((p1.get_center() + p2.get_center()) / 2)
        pix_lab = Tex("two pixels", font_size=34, color=DIM).next_to(VGroup(p1, p2), UP, buff=0.3)
        self.at(W("B1", "negative") - 0.2, FadeIn(p1), FadeIn(p2), FadeIn(pix_lab), run_time=0.8)
        sq_ax = Axes(x_range=[0, 3, 0.5], y_range=[0, 0.34, 0.1], x_length=8.2, y_length=1.3, tips=False,
                     axis_config={"stroke_color": DIM, "stroke_width": 2, "include_ticks": False}).move_to([BX, -1.55, 0])
        E2 = lambda x: (A_WEAK * np.sin(2 * np.pi * x)) ** 2
        sq_graph = sq_ax.plot(E2, x_range=[0, 3], color=INTEN, stroke_width=3.4)
        sq_area = sq_ax.get_area(sq_graph, x_range=(0, 3), color=INTEN, opacity=0.3)
        sq_lab = M("E^2", 44, INTEN).next_to(sq_ax.c2p(3.0, 0.17), RIGHT, buff=0.15)
        hc, ht = sq_ax.c2p(1.25, E2(1.25)), sq_ax.c2p(1.75, E2(1.75))
        drop_c = DashedLine(crest_pt + DOWN * 0.12, hc + UP * 0.08, dash_length=0.07).set_stroke(FPOS, 2, 0.8)
        drop_t = DashedLine(trough_pt + DOWN * 0.12, ht + UP * 0.08, dash_length=0.07).set_stroke(FNEG, 2, 0.8)
        mk_c = Circle(radius=0.09).set_stroke(FPOS, 3).move_to(hc); mk_t = Circle(radius=0.09).set_stroke(FNEG, 3).move_to(ht)
        level = DashedLine(hc + LEFT * 0.5, ht + RIGHT * 0.5, dash_length=0.06).set_stroke(WHITE, 2, 0.9)
        self.at(W("B1", "squared") - 0.2, FadeIn(q1, shift=UP * 0.1), FadeIn(q2, shift=UP * 0.1), FadeIn(sq_ax), Create(sq_graph),
                FadeIn(sq_area), FadeIn(sq_lab), Create(drop_c), Create(drop_t), run_time=0.9)
        self.at(W("B1", "exactly") - 0.1, p1.animate.set_fill(INTEN, 0.42), p2.animate.set_fill(INTEN, 0.42),
                FadeIn(eq, scale=0.6), FadeIn(mk_c), FadeIn(mk_t), Create(level), run_time=0.8)

        # B2: the strong reference and the cross term
        PX, PY = 3.2, 1.85
        self.until(W("B2", "adding") - 0.55)
        self.play(FadeOut(VGroup(c_dot, t_dot, c_tag, t_tag, q1, q2, eq, pix_lab, p2, sq_ax, sq_graph, sq_area, sq_lab, drop_c, drop_t, mk_c, mk_t, level)),
                  p1.animate.set_fill(INTEN, 0.12).set_stroke(INTEN, 2.4).move_to([PX, PY, 0]), cen.animate.set_value(1.85), run_time=0.8)
        self.at(W("B2", "strong") - 0.1, ref_a.animate.set_value(1.0), run_time=1.2)

        # brightness meter: pixel + bar; dashed baseline = R^2 + E^2 (no interference); the cross term in green
        H, ybot = 2.6, 0.55
        bright = lambda: (A_REF ** 2 * ref_a.get_value() ** 2 + A_WEAK ** 2) / 2 + ref_a.get_value() * A_REF * A_WEAK * sgn.get_value() * np.cos(2 * np.pi * tau.get_value())
        base = lambda: (A_REF ** 2 * ref_a.get_value() ** 2 + A_WEAK ** 2) / 2
        Bmax = (A_REF + A_WEAK) ** 2 / 2 * 1.08
        bar_x = 4.85
        frame = Rectangle(width=0.62, height=H).set_stroke(DIM, 2).move_to([bar_x, ybot + H / 2, 0])
        lvl = lambda v: ybot + H * v / Bmax
        bar_fill = always_redraw(lambda: Rectangle(width=0.62, height=max(0.01, H * min(bright(), base()) / Bmax))
                                 .set_stroke(width=0).set_fill(INTEN, 0.75).align_to(frame, DOWN).set_x(bar_x))
        cross_seg = always_redraw(lambda: Rectangle(width=0.62, height=max(0.005, abs(lvl(bright()) - lvl(base()))))
                                  .set_stroke(GREEN, 2.5, 1.0 if abs(bright() - base()) > 0.01 else 0.0)
                                  .set_fill(GREEN, 0.75 if bright() >= base() else 0.0)
                                  .move_to([bar_x, (lvl(bright()) + lvl(base())) / 2, 0]))
        baseline = always_redraw(lambda: DashedLine([bar_x - 0.55, lvl(base()), 0], [bar_x + 0.55, lvl(base()), 0], dash_length=0.08)
                                 .set_stroke(WHITE, 2.4))
        base_lab = always_redraw(lambda: M(r"R^2{+}E^2", 36, DIM).next_to([bar_x + 0.55, lvl(base()), 0], RIGHT, buff=0.1))
        meter_lab = Tex("brightness", font_size=34, color=INTEN).next_to(frame, DOWN, buff=0.16)
        pix_fill = always_redraw(lambda: Square(1.3).set_stroke(INTEN, 2.4).set_fill(INTEN, 0.85 * bright() / Bmax).move_to([PX, PY, 0]))
        self.play(FadeIn(frame), FadeIn(meter_lab), run_time=0.5)
        self.remove(p1); self.add(pix_fill, bar_fill, cross_seg, baseline, base_lab)

        eqn = MathTex(r"(R+E)^2", r"\;=\;", r"R^2", r"\,+\,", r"2RE", r"\,+\,", r"E^2", font_size=60).move_to([BX, -0.55, 0])
        eqn[0][1].set_color(SAMP); eqn[0][3].set_color(WHITE); eqn[2][0].set_color(SAMP); eqn[4][1].set_color(SAMP)
        self.at(W("B2", "brightness") - 0.15, Write(eqn), run_time=1.1)
        box = SurroundingRectangle(eqn[4], color=GREEN, buff=0.1, stroke_width=3.5)
        ct = Tex("cross term", font_size=40, color=GREEN).next_to(box, DOWN, buff=0.2)
        self.at(W("B2", "cross") - 0.1, Create(box), eqn[4].animate.set_color(GREEN), FadeIn(ct, shift=UP * 0.1), run_time=0.6)
        two = Tex(r"twice the product of $R$ and $E$", font_size=34, color=DIM).next_to(ct, DOWN, buff=0.14)
        self.at(W("B2", "twice") - 0.05, FadeIn(two), run_time=0.5)

        # a crest under the reference's crest: slide R a quarter cycle so the crests line up -> the bar rises (green)
        guides = VGroup(*[DashedLine(ax.c2p(x, -1.45), ax.c2p(x, 1.45), dash_length=0.07).set_stroke(GREEN, 2, 0.75) for x in (0.25, 1.25, 2.25)])
        self.at(W("B2", "crest") - 0.25, tau.animate.set_value(0.0), Create(guides), run_time=0.8)
        # flip the weak wave: now a trough sits under each crest of R -> the bar drops below the baseline
        self.at(W("B2", "trough") - 0.15, sgn.animate.set_value(-1.0), run_time=0.8)

        # B3: slide the reference; the cross term traces E's oscillation against the delay
        TY = -1.2
        tax = Axes(x_range=[0, 1.6, 0.5], y_range=[-1.1, 1.1, 0.5], x_length=8.2, y_length=1.7, tips=False,
                   axis_config={"stroke_color": DIM, "stroke_width": 2, "include_ticks": False}).move_to([BX, TY, 0])
        tx_lab = Tex(r"delay $\tau$", font_size=34, color=DIM).next_to(tax.x_axis.get_right(), DOWN, buff=0.1).shift(LEFT * 0.55)
        ty_lab = Tex("cross term", font_size=34, color=GREEN).rotate(PI / 2).next_to(tax, LEFT, buff=0.08)
        cross_v = lambda: sgn.get_value() * np.cos(2 * np.pi * tau.get_value())
        dot = always_redraw(lambda: glow_dot(GREEN, 0.08).move_to(tax.c2p(tau.get_value(), cross_v())))
        trail = always_redraw(lambda: VMobject().set_points_smoothly(
            [tax.c2p(x, sgn.get_value() * np.cos(2 * np.pi * x)) for x in np.linspace(0, max(tau.get_value(), 0.02), max(4, int(tau.get_value() * 120)))])
            .set_stroke(GREEN, 4))
        tau_txt = always_redraw(lambda: VGroup(M(r"\tau =", 38, WHITE), DecimalNumber(tau.get_value() * CYCLE_FS, num_decimal_places=2, font_size=38),
                                               Tex("fs", font_size=38)).arrange(RIGHT, buff=0.12).move_to([-4.85, -0.15, 0]))
        self.until(S1("B2") + 0.08)
        self.play(FadeOut(VGroup(eqn, box, ct, two, guides)), FadeIn(tax), FadeIn(tx_lab), FadeIn(ty_lab), FadeIn(dot), run_time=0.6)
        self.add(trail, tau_txt)
        self.at(W("B3", "delaying"), tau.animate.set_value(1.5), run_time=W("B3", "picks") + 0.3 - W("B3", "delaying"), rate_func=linear)

        # frames at successive delays -> the measured trace (Fig 1B)
        bench_all = VGroup(ax, fill, e_curve, r_curve, e_lab, r_lab, pix_fill, bar_fill, cross_seg, baseline, base_lab,
                           frame, meter_lab, tax, tx_lab, ty_lab, dot, trail, tau_txt)
        frames = field_frames("f1C")
        imgs = Group(*[img_mob(f, width=1.78) for f in frames]).arrange(RIGHT, buff=0.32).move_to([0, 1.95, 0])
        borders = VGroup(*[frame_of(im, FAINT, 1.4) for im in imgs])
        dl = VGroup(*[Tex(f"{t:+.2f} fs".replace("+", r"$+$").replace("-", r"$-$"), font_size=32, color=DIM).next_to(im, UP, buff=0.12) for t, im in zip(F1C_T, imgs)])
        self.until(W("B3", "frames") - 0.65)
        for m in bench_all: m.clear_updaters()
        self.play(FadeOut(bench_all, run_time=0.5),
                  LaggedStart(*[FadeIn(Group(im, bd), shift=RIGHT * 0.25) for im, bd in zip(imgs, borders)], lag_ratio=0.16, run_time=1.0),
                  run_time=1.0)
        self.at(W("B3", "successive") - 0.2, LaggedStart(*[FadeIn(d) for d in dl], lag_ratio=0.12), run_time=0.8)

        # the measured trace: the field at one place across the delays, here summed over the whole image (Fig 1B)
        tr = trace_f1B()
        max_ = 0.03
        mx = Axes(x_range=[-10, 10, 5], y_range=[-max_, max_, 0.01], x_length=11.0, y_length=1.7, tips=False,
                  axis_config={"stroke_color": DIM, "stroke_width": 2}, x_axis_config={"include_ticks": True, "tick_size": 0.06},
                  y_axis_config={"include_ticks": False}).move_to([0, -0.5, 0])
        mx.y_axis.set_stroke(opacity=0.3)
        ticks = VGroup(*[Tex(f"{v}", font_size=30, color=DIM).next_to(mx.c2p(v, -max_), DOWN, buff=0.08) for v in (-10, -5, 0, 5, 10)])
        unit = Tex("fs", font_size=30, color=DIM).next_to(ticks[-1], RIGHT, buff=0.15)
        mt, mE = tr["mid_t"], tr["mid_E"]
        f_meas = lambda x: float(np.interp(x, mt, mE))
        meas_curve = wave_path(mx, f_meas, (mt[0], mt[-1]), WHITE, 3.4, n=360)
        meas_fill = signed_fill(mx, f_meas, (mt[0], mt[-1]), n=360, opacity=0.42)
        fans = VGroup(*[Line(im.get_bottom() + DOWN * 0.05, mx.c2p(t, max_ * 1.02)).set_stroke(WHITE, 1.4, 0.35) for t, im in zip(F1C_T, imgs)])
        cred = VGroup(Tex(r"measured: the field summed over the whole image, Fig.~1B", font_size=26, color=DIM),
                      Tex(r"Ashoka, Lim, Rao \& Zimin, arXiv:2603.02362 (CC BY 4.0)", font_size=24, color=DIM)).arrange(DOWN, buff=0.06).move_to([0, -2.12, 0])
        self.at(W("B3", "trace") - 0.25, FadeIn(mx), FadeIn(ticks), FadeIn(unit), Create(fans), run_time=0.6)
        self.play(Create(meas_curve), FadeIn(meas_fill), FadeIn(cred), run_time=1.6, rate_func=smooth)
        ring = VGroup(*[Circle(radius=0.11).set_stroke(WHITE, 2.2).move_to(im.get_center() + RIGHT * 0.2 + UP * 0.3) for im in imgs])
        self.at(W("B3", "every") - 0.2, LaggedStart(*[Create(r) for r in ring], lag_ratio=0.08), run_time=0.7)
        self.b3 = Group(imgs, borders, dl, mx, ticks, unit, meas_curve, meas_fill, fans, cred, ring)

    # ------------------------------------------------------------ B4: the real setup, then our schematic
    def setup_shot(self):
        render = ImageMobject(str(ROOT / "assets" / "setup_render.png")); render.width = 12.6
        render.move_to([0, 0.75, 0])
        rcred = Tex(r"the setup, Fig.~1A \textperiodcentered\ rendering: Ryo Mizuta Graphics \textperiodcentered\ Ashoka \textit{et al.}, arXiv:2603.02362 (CC BY 4.0)",
                    font_size=26, color=DIM).next_to(render, DOWN, buff=0.15)
        self.until(W("B4", "in") - 0.55)
        self.play(FadeOut(self.b3), FadeIn(render), FadeIn(rcred), run_time=0.7)

        YT, YB = 1.9, -0.95
        XL, X1, XS, XO1, XL1, XL2, X2, XO2, XX, XO3, XF, XC = -6.0, -4.75, -3.55, -2.6, -1.45, 0.15, 1.25, 2.3, 3.1, 3.9, 4.75, 5.75
        laser = laser_box(1.05).move_to([XL, YT, 0])
        wg1 = polarizer(0.75).rotate(PI / 4).move_to([X1, YT, 0])
        slide = Rectangle(width=0.12, height=1.05).set_stroke(DIM, 2).set_fill("#2A3038", 1).move_to([XS, YT, 0])
        fl = flake_glyph(0.5, "#8A8F98").move_to([XS + 0.02, YT, 0])
        o1 = objective(0.95, 0.5).rotate(PI / 2).move_to([XO1, YT, 0])
        l1 = lens(0.85).move_to([XL1, YT, 0]); l2 = lens(0.85).move_to([XL2, YT, 0])
        wg2 = polarizer(0.75).rotate(-PI / 4).move_to([X2, YT, 0])
        o2 = objective(0.95, 0.5).rotate(-PI / 2).move_to([XO2, YT, 0])
        xt = crystal_slab(0.95, 0.13).rotate(PI / 2).move_to([XX, YT, 0])
        o3 = objective(0.95, 0.5).rotate(PI / 2).move_to([XO3, YT, 0])
        flt = Rectangle(width=0.14, height=0.7).set_stroke(GREEN, 2).set_fill(GREEN, 0.25).move_to([XF, YT, 0])
        cam = camera_icon(0.95).move_to([XC, YT, 0])
        mirrors = VGroup(mirror(0.5, -PI / 4).move_to([X1, YB, 0]), mirror(0.42, -PI / 4).move_to([-2.2, YB, 0]),
                         mirror(0.42, -PI / 4).move_to([-2.2, YB - 0.62, 0]), mirror(0.42, PI / 4).move_to([-0.6, YB - 0.62, 0]),
                         mirror(0.42, PI / 4).move_to([-0.6, YB, 0]), mirror(0.5, PI / 4).move_to([X2, YB, 0]))
        stage_arrow = DoubleArrow([-1.4, YB - 0.52, 0], [-1.4, YB - 0.1, 0], buff=0, stroke_width=3, tip_length=0.12, color=SAMP)
        stage_lab = M(r"\Delta t", 36, SAMP).next_to(stage_arrow, RIGHT, buff=0.1)
        parts = VGroup(laser, wg1, slide, fl, o1, l1, l2, wg2, o2, xt, o3, flt, cam, mirrors, stage_arrow, stage_lab)

        P0 = [np.array([XL + 0.55, YT, 0]), np.array([X1, YT, 0])]
        PI_ = [np.array([X1, YT, 0]), np.array([XX, YT, 0])]
        PR = [np.array(p, float) for p in ([X1, YT, 0], [X1, YB, 0], [-2.2, YB, 0], [-2.2, YB - 0.62, 0], [-0.6, YB - 0.62, 0],
                                           [-0.6, YB, 0], [X2, YB, 0], [X2, YT, 0], [XX, YT, 0])]
        PG = [np.array([XX, YT, 0]), np.array([XC - 0.4, YT, 0])]
        b0 = beam(P0, WHITE, 2.6, 0.7)
        bI = beam([P0[1], np.array([X2, YT, 0])], IMG, 3.0)
        bR = beam(PR[:-1], SAMP, 3.0)
        bJ = VGroup(beam([np.array([X2, YT + 0.04, 0]), np.array([XX, YT + 0.04, 0])], IMG, 2.6),
                    beam([np.array([X2, YT - 0.04, 0]), np.array([XX, YT - 0.04, 0])], SAMP, 2.6))
        bG = beam(PG, GREEN, 3.2)

        lab = lambda s, c=WHITE: Tex(s, font_size=34, color=c)
        L_laser = lab("laser", DIM).next_to(laser, DOWN, buff=0.18)
        L_samp = lab("sample", DIM).next_to(slide, UP, buff=0.2)
        L_weak = lab("weak copy", IMG).move_to([(XL1 + XL2) / 2, YT - 0.68, 0])
        L_strong = lab("strong copy", SAMP).move_to([-3.45, YB + 0.38, 0])
        L_delay = lab("delay line", SAMP).move_to([-1.4, YB - 0.98, 0])
        L_xt = lab("crystal", GREEN).next_to(xt, UP, buff=0.5)
        L_cam = lab("camera", DIM).next_to(cam, DOWN, buff=0.18)

        self.until(W("B4", "reference") - 0.55)
        self.play(FadeOut(render), FadeOut(rcred), FadeIn(parts), FadeIn(VGroup(b0, bI, bR, bJ)), FadeIn(L_laser), FadeIn(L_samp), FadeIn(L_cam), FadeIn(L_delay), run_time=0.9)

        # one pulse leaves the laser and splits at the polarizer into a weak (crimson) and a strong (gold) copy
        s0 = ValueTracker(0.0); sI = ValueTracker(0.0); sR = ValueTracker(0.0); sG = ValueTracker(0.0)
        L0, LI, LR, LG = path_len(P0), path_len(PI_), path_len(PR), path_len(PG)
        pk0 = always_redraw(lambda: packet_at(P0, s0.get_value(), WHITE, amp=0.2) if 0 < s0.get_value() < L0 else VMobject())
        pkI = always_redraw(lambda: packet_at(PI_, sI.get_value(), IMG, amp=0.12) if 0 < sI.get_value() < LI else VMobject())
        pkR = always_redraw(lambda: packet_at(PR, sR.get_value(), SAMP, amp=0.24) if 0 < sR.get_value() < LR else VMobject())
        pkG = always_redraw(lambda: packet_at(PG, sG.get_value(), GREEN, amp=0.2, lam=0.13) if 0 < sG.get_value() < LG else VMobject())
        self.add(pk0, pkI, pkR, pkG)
        self.play(s0.animate.set_value(L0 + 0.01), run_time=0.7, rate_func=linear)
        t_split = self.now()
        t_arr = W("B4", "crystal")
        self.play(sI.animate.set_value(LI + 0.01), sR.animate.set_value(LR + 0.01), FadeIn(L_strong), FadeIn(L_weak),
                  run_time=t_arr - t_split, rate_func=linear)
        flash = radial_glow(1.6, 1.6, GREEN, 0.9).move_to(xt)
        self.play(FadeIn(flash, scale=0.6), FadeIn(L_xt), FadeIn(bG), sG.animate.set_value(LG + 0.01), run_time=0.7, rate_func=linear)
        self.play(FadeOut(flash), run_time=0.3)

        # "only a few micrometres thick": a magnified call-out of the slab, arrows pointing at its two faces
        cy = 3.15
        mag = Rectangle(width=0.24, height=0.9).set_stroke(GREEN, 2.5).set_fill(GREEN, 0.3).move_to([XX, cy, 0])
        a1 = Arrow([XX - 0.95, cy, 0], [XX - 0.13, cy, 0], buff=0, stroke_width=3, tip_length=0.14, color=WHITE)
        a2 = Arrow([XX + 0.95, cy, 0], [XX + 0.13, cy, 0], buff=0, stroke_width=3, tip_length=0.14, color=WHITE)
        dim_lab = M(r"5\,\mu\mathrm{m}", 40, WHITE).next_to(a2, RIGHT, buff=0.12)
        bbo = Tex("BBO crystal", font_size=36, color=GREEN).next_to(a1, LEFT, buff=0.15)
        con = DashedLine(xt.get_top() + UP * 0.05, mag.get_bottom() + DOWN * 0.05, dash_length=0.06).set_stroke(GREEN, 1.6, 0.7)
        self.until(W("B4", "few") - 0.3)
        self.play(FadeOut(L_xt), Create(con), FadeIn(mag), GrowArrow(a1), GrowArrow(a2), FadeIn(dim_lab), FadeIn(bbo), run_time=0.8)
        self.schem = Group(parts, b0, bI, bR, bJ, bG, L_laser, L_samp, L_cam, L_weak, L_strong, L_delay, con, mag, a1, a2, bbo, dim_lab, pk0, pkI, pkR, pkG)
        self.xt_pos = np.array([XX, YT, 0])

    # ------------------------------------------------------------ B5: two greens in the crystal, interfering on the camera
    def crystal_shot(self):
        for m in (self.schem[-4:]): m.clear_updaters()
        self.until(W("B5", "inside") - 0.75)
        side = 3.7
        sq_c = np.array([-3.55, 0.65, 0])
        face = Square(side).set_stroke(GREEN, 3.4).set_fill(BG, 1).move_to(sq_c)
        face_lab = Tex(r"the crystal, face-on", font_size=34, color=DIM).next_to(face, UP, buff=0.18)
        cells = [(x + (0.225 if (j % 2) else 0), y) for j, y in enumerate(np.arange(-1.56, 1.57, 0.39)) for x in np.arange(-1.575, 1.58, 0.45)]
        lattice = VGroup(*[RegularPolygon(6, radius=0.26).set_stroke(GREEN, 1.3, 0.34).move_to(sq_c + np.array([x, y, 0]))
                           for x, y in cells if abs(x) + 0.26 <= side / 2 - 0.04 and abs(y) + 0.23 <= side / 2 - 0.04])
        # the face arrives already lit by a faint gold tint (the strong pulse), so the picture is never dark
        gold = Square(side).set_stroke(width=0).set_fill(SAMP, 0.22).move_to(sq_c)
        self.play(FadeOut(self.schem), FadeIn(face), FadeIn(gold), FadeIn(face_lab), FadeIn(lattice), run_time=0.75)

        # gold wash: the strong pulse fills the whole field evenly
        self.at(W("B5", "inside"), gold.animate.set_fill(SAMP, 0.42), run_time=0.5)
        # omega -> 2 omega
        wx = 1.35
        gw = FunctionGraph(lambda x: 0.28 * np.sin(2 * np.pi * x / 0.9), x_range=[-wx, wx], color=SAMP).set_stroke(width=3.5)
        grn = FunctionGraph(lambda x: 0.28 * np.sin(2 * np.pi * x / 0.45), x_range=[-wx, wx], color=GREEN).set_stroke(width=3.5)
        gw.move_to([1.0, 3.15, 0]); grn.move_to([4.6, 3.15, 0])
        arr = Arrow(gw.get_right() + RIGHT * 0.1, grn.get_left() + LEFT * 0.1, buff=0, stroke_width=3, color=WHITE, tip_length=0.18)
        om = M(r"\omega", 38, SAMP).next_to(gw, DOWN, buff=0.12); om2 = M(r"2\omega", 38, GREEN).next_to(grn, DOWN, buff=0.12)
        self.at(W("B5", "doubles") - 0.15, Create(gw), FadeIn(om), GrowArrow(arr), Create(grn), FadeIn(om2), run_time=1.0)
        glow_sq = Square(side).set_stroke(width=0).set_fill(GREEN, 0.0).move_to(sq_c)
        self.add(glow_sq)
        eq1 = M(r"E_{\rm SHG}\;\propto\;E_{\rm ref}^{\,2}", 46).move_to([2.8, 1.75, 0])
        eq1[0][0:4].set_color(GREEN); eq1[0][5:].set_color(SAMP)
        self.at(W("B5", "green") - 0.2, glow_sq.animate.set_fill(GREEN, 0.5), gold.animate.set_fill(SAMP, 0.0), Write(eq1), run_time=0.8)
        shg_lab = Tex("even green glow", font_size=32, color=GREEN).next_to(eq1, DOWN, buff=0.12)
        self.play(FadeIn(shg_lab), run_time=0.4)

        # the image (weak copy, crimson) meets the reference -> a second green wave that carries the image
        A = np.abs(smooth_up(val("f1C_2"), 2, 1.2))
        A = A * (1 - blank_mask("f1C", A.shape, feather=1.5))
        A = A / np.quantile(A, 0.99)
        img_red = img_mob(tint_rgba(A ** 1.2, IMG), width=side - 0.08).move_to(sq_c)
        img_grn = img_mob(tint_rgba(A ** 1.2, GREEN, 1.4), width=side - 0.08).move_to(sq_c)
        self.at(W("B5", "two") - 0.2, glow_sq.animate.set_fill(GREEN, 0.18), FadeIn(img_red), run_time=0.8)
        eq2 = M(r"E_{\rm SFG}\;\propto\;E_{\rm ref}\,E_{\rm img}", 46).move_to([2.8, 0.55, 0])
        eq2[0][0:4].set_color(GREEN); eq2[0][5:9].set_color(SAMP); eq2[0][9:].set_color(IMG)
        sfg_lab = Tex("green light carrying the image", font_size=32, color=GREEN).next_to(eq2, DOWN, buff=0.12)
        self.at(W("B5", "produce") - 0.2, FadeIn(img_grn), FadeOut(img_red), Write(eq2), run_time=1.0)
        self.at(W("B5", "carries") - 0.2, FadeIn(sfg_lab), img_grn.animate.scale(1.0), run_time=0.5)
        # shimmer so the green layers breathe while the narrator speaks
        t_sh = self.now()
        glow_sq.add_updater(lambda m, dt: m.set_fill(GREEN, 0.18 + 0.06 * np.sin(2 * np.pi * (self.now() - t_sh) / 1.6)))

        # both green waves on the camera: the cross term, proportional to the image's field
        cam_img = img_mob(field_frames("f1C")[2], width=3.05).move_to([3.95, 0.75, 0])
        cam_box = frame_of(cam_img, INTEN, 2.4)
        cam_lab = Tex("camera", font_size=34, color=INTEN).next_to(cam_box, UP, buff=0.18)
        eq3 = M(r"2E_{\rm SHG}E_{\rm SFG}\;\propto\;E_{\rm img}", 46).next_to(cam_box, DOWN, buff=0.35)
        eq3[0][:9].set_color(GREEN); eq3[0][10:].set_color(IMG)
        box3 = SurroundingRectangle(eq3, color=GREEN, buff=0.1, stroke_width=3)
        ct3 = Tex("cross term", font_size=32, color=GREEN).next_to(box3, LEFT, buff=0.25)
        flow = Arrow(face.get_right() + RIGHT * 0.1, cam_box.get_left() + LEFT * 0.1, buff=0.05, stroke_width=4, color=GREEN, tip_length=0.22)
        flow.move_to([(face.get_right()[0] + cam_box.get_left()[0]) / 2, 0.75, 0])
        self.until(W("B5", "waves") - 0.35)
        self.play(FadeOut(VGroup(gw, grn, arr, om, om2, eq1, shg_lab, eq2, sfg_lab)), GrowArrow(flow), FadeIn(cam_img), Create(cam_box), FadeIn(cam_lab), run_time=0.8)
        self.at(W("B5", "camera") - 0.45, Write(eq3), Create(box3), FadeIn(ct3), run_time=0.9)
        self.wait(0.5)
        glow_sq.clear_updaters()
        self.b5 = Group(face, face_lab, lattice, glow_sq, img_grn, flow, cam_img, cam_box, cam_lab, eq3, box3, ct3, gold)

    # ------------------------------------------------------------ B6: the drift that cancels
    def drift_shot(self):
        self.until(W("B6", "both") - 0.7)
        self.play(FadeOut(self.b5), run_time=0.6)
        xs = [-4.3, 0.0, 4.3]; yT, yB = 2.0, 0.05; w = 3.5
        t0 = self.now()
        seeds = [(0.37, 1.1), (0.81, 2.3), (1.27, 0.4)]
        drift = ValueTracker(0.0)      # 0: all crests aligned; 1: random drift running
        phi = lambda k: drift.get_value() * (2.6 * np.sin(0.83 * (self.now() - t0) + seeds[k][1]) + 1.7 * np.sin(1.91 * (self.now() - t0) + seeds[k][0] * 5))
        envs = VGroup()
        for x in xs:
            envs.add(envelope_curve(x, yT, w, 0.42), envelope_curve(x, yT, w, 0.42, -1), envelope_curve(x, yB, w, 0.95), envelope_curve(x, yB, w, 0.95, -1))
        tops = [always_redraw(lambda k=k: pulse_curve(xs[k], yT, w, 0.42, phi(k), IMG, width=3.0)) for k in range(3)]
        bots = [always_redraw(lambda k=k: pulse_curve(xs[k], yB, w, 0.95, phi(k), SAMP, width=3.4)) for k in range(3)]
        dials = []
        for k in range(3):
            c = Circle(radius=0.3).set_stroke(DIM, 2).move_to([xs[k], 3.3, 0])
            hand = always_redraw(lambda k=k, c=c: Line(c.get_center(), c.get_center() + 0.27 * np.array([np.cos(PI / 2 - phi(k)), np.sin(PI / 2 - phi(k)), 0])).set_stroke(WHITE, 3))
            dials.append(VGroup(c, hand))
        shot = VGroup(*[Tex(f"pulse {k + 1}", font_size=32, color=DIM).next_to(dials[k][0], LEFT, buff=0.2) for k in range(3)])
        rowT = Tex("weak copy", font_size=34, color=IMG).move_to([-5.5, yT + 0.75, 0])
        rowB = Tex("strong copy", font_size=34, color=SAMP).move_to([-5.45, yB + 1.22, 0])
        self.add(*tops, *bots)
        self.play(FadeIn(envs), *[FadeIn(d) for d in dials], FadeIn(shot), FadeIn(rowT), FadeIn(rowB), run_time=0.8)
        self.at(W("B6", "random") - 0.3, drift.animate.set_value(1.0), run_time=1.6, rate_func=smooth)
        # lockstep guides: a crest of each strong copy lines up with a crest of its weak copy, whatever the drift
        def guides():
            g = VGroup()
            for k in range(3):
                p = phi(k); xc = (-p / (2 * PI)) * 0.36
                xc = (xc + 0.18) % 0.36 - 0.18
                g.add(DashedLine([xs[k] + xc, yB + 0.95, 0], [xs[k] + xc, yT - 0.42, 0], dash_length=0.06).set_stroke(GREEN, 2, 0.8))
            return g
        gl = always_redraw(guides)
        self.at(W("B6", "affects") - 0.2, FadeIn(gl), run_time=0.5)
        eq = MathTex(r"\text{cross term}\;\propto\;\cos\big[(", r"\varphi", r"+\alpha)-(", r"\varphi", r"+\beta)\big]", r"\;=\;\cos(\alpha-\beta)", font_size=44)
        eq.move_to([0, -1.85, 0]); eq[0][:9].set_color(GREEN)
        self.at(W("B6", "equally") - 0.4, Write(eq[:5]), run_time=0.9)
        strikes = VGroup(*[Line(eq[i].get_corner(DL) + LEFT * 0.04, eq[i].get_corner(UR) + RIGHT * 0.04).set_stroke(BAD, 4) for i in (1, 3)])
        self.at(W("B6", "cancels") - 0.15, Create(strikes), FadeIn(eq[5], shift=LEFT * 0.1), run_time=0.7)
        note_ = Tex(r"$\varphi$: the laser's random phase, shared by both copies", font_size=30, color=DIM).next_to(eq, UP, buff=0.12)
        self.play(FadeIn(note_), run_time=0.4)

        # summary card
        self.until(W("B6", "no") - 0.45)
        crd = card(9.6, 2.4, DIM, 0.95).move_to([0, 0.95, 0])
        r1 = Tex(r"no carrier--envelope-phase-stable laser needed", font_size=42, color=WHITE)
        r2 = Tex(r"resolution: 100\,as in time \quad 200\,nm in space", font_size=38, color=WHITE)
        r3 = Tex(r"as stated in the paper", font_size=28, color=DIM)
        rows = VGroup(r1, r2, r3).arrange(DOWN, buff=0.22).move_to(crd)
        everything = VGroup(envs, *tops, *bots, *dials, shot, rowT, rowB, gl)
        self.play(everything.animate.set_opacity(0.18), FadeIn(crd), FadeIn(r1, shift=UP * 0.1), run_time=0.7)
        self.at(W("B6", "stabilisation") - 0.1, FadeIn(r2, shift=UP * 0.1), FadeIn(r3), run_time=0.6)
        self.until(self.T1 - 0.9)
        for m in [*tops, *bots, gl] + [d[1] for d in dials]: m.clear_updaters()
