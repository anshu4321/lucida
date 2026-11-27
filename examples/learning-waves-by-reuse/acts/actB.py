"""Act B: PINNs and PE-PINN (lines P1-P11, E1-E7), global window ACTS["B"].

    ./render.sh B -q      # 480p15 preview  → build/actB_preview.mp4
    ./render.sh B         # 1080p60 final   → build/actB.mp4

Real data used here:
  data/toy.json  A = spectral-bias run (P7), B = ordinary vs factored network (E5): our own small runs, labelled as such.
  data/dipole.npy (exact dipole field, the paper's formula); zoomed point / three-source / opposed-pair fields are
  computed below from the same 2D Green's function (j/4) H0^(2)(k r).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kit import *  # noqa: E402,F401
from scipy.special import hankel2  # noqa: E402
from scipy.ndimage import gaussian_filter1d  # noqa: E402

TOY = json.loads((DATA / "toy.json").read_text())
LAM, KW = META["lambda_m"], META["k"]
XS = np.array(TOY["x"])


# ---------------------------------------------------------------- helpers (act B only)
def zoom_field(sources, span_lam=10.0, px=600):
    """Exact 2D field of point sources [(x_lam, y_lam, amplitude)] on a square span_lam wavelengths across."""
    c = (np.arange(px) - (px - 1) / 2) * (span_lam / (px - 1)) * LAM
    X, Y = np.meshgrid(c, -c)
    E = np.zeros((px, px), complex)
    for xs, ys, a in sources:
        r = np.hypot(X - xs * LAM, Y - ys * LAM); r[r < 1e-6] = 1e-6
        E += a * (1j / 4) * hankel2(0, KW * r)
    return E


def src_mask(sources, span_lam=10.0, px=600, r_lam=0.18):
    c = (np.arange(px) - (px - 1) / 2) * (span_lam / (px - 1))
    X, Y = np.meshgrid(c, -c)
    m = np.zeros((px, px), bool)
    for xs, ys, _ in sources: m |= np.hypot(X - xs, Y - ys) < r_lam
    return m


def dipole_crop(span_lam=16):
    """Centre span_lam x span_lam wavelengths of the exact dipole field, with its 0.5-lambda source circle masked."""
    E = load_field("dipole"); c = E.shape[0] // 2; h = int(span_lam / 2 * META["ppw"])
    Ec = E[c - h:c + h + 1, c - h:c + h + 1]
    yy, xx = np.mgrid[-h:h + 1, -h:h + 1]
    return Ec, np.hypot(xx, yy) < 0.5 * META["ppw"]


def plot_curve(ax, xs, ys, color=WHITE, width=4, opacity=1.0):
    return VMobject().set_points_as_corners([ax.c2p(a, b) for a, b in zip(xs, ys)]).set_stroke(color, width, opacity)


def dashed(m, n=70, ratio=0.55):
    return DashedVMobject(m, num_dashes=n, dashed_ratio=ratio)


def axes(xr, yr, w, h, center):
    ax = Axes(x_range=xr, y_range=yr, x_length=w, y_length=h, tips=False,
              axis_config={"color": GREY_B, "stroke_width": 2, "include_ticks": False})
    ax.move_to(center)
    return ax


class Snaps:
    """Interpolate network predictions between saved training snapshots (log-iteration blend)."""

    def __init__(self, snaps, preds):
        self.s = np.array(snaps); self.P = {k: np.array(preds[str(k)]) for k in snaps}

    def __call__(self, it):
        s = self.s
        if it <= s[0]: return self.P[s[0]]
        if it >= s[-1]: return self.P[s[-1]]
        i = int(np.searchsorted(s, it)); a, b = s[i - 1], s[i]
        if it == b: return self.P[b]
        u = (np.log1p(it) - np.log1p(a)) / (np.log1p(b) - np.log1p(a))
        return (1 - u) * self.P[a] + u * self.P[b]


def lerp_color(c0, c1, u):
    return interpolate_color(ManimColor(c0), ManimColor(c1), u)


def set_dim(img, d0, d1):
    return UpdateFromAlphaFunc(img, lambda m, a: setattr(m, "wave_dim", d0 + (d1 - d0) * a))


def it_counter(tracker, fs=36, label="training steps:"):
    lab = T(label, fs, GREY_A)
    num = Integer(0, font_size=fs, color=WHITE, group_with_commas=True)
    num.add_updater(lambda m: m.set_value(int(round(tracker.get_value()))))
    num.add_updater(lambda m: m.next_to(lab, RIGHT, buff=0.18))
    g = VGroup(lab, num)
    return g


class ActB(ActScene):
    ACT = "B"

    def build(self):
        self.p_network()
        self.p_loss()
        self.p_bias()
        self.p_benchmark()
        self.e_kernel()
        self.e_toy_and_sum()

    # ============================================================ P1-P3: a network, and grading it by the equations
    def p_network(self):
        # P1 — the field we want (right), the network (centre), a position (left)
        Ec, mc = dipole_crop(16)
        dip = Field(Ec, px=417, mask=mc)
        want_ph = ValueTracker(0.0)
        want = live_field(dip, want_ph, height=2.5, speed=PI * 0.8).move_to([5.0, 0.55, 0])
        want_frame = SurroundingRectangle(want, buff=0.0).set_stroke(GREY_B, 1.5)
        want_lab = note("the field we want", 34).next_to(want, UP, buff=0.22)
        self.at(self.T0 + 0.25, FadeIn(want), FadeIn(want_frame), FadeIn(want_lab, shift=0.1 * DOWN), run_time=1.0)

        net = network_diagram(layers=(2, 6, 6, 6, 2), width=3.8, height=2.5).move_to([0.25, 0.55, 0])
        self.net = net
        self.at(W("P1", "neural") - 0.1, LaggedStart(Create(net.edges, run_time=1.4), *[FadeIn(c) for c in net.layers[0:]],
                                                      lag_ratio=0.08), run_time=1.6)

        dom = Square(2.5).set_stroke(GREY_B, 2).move_to([-5.0, 0.55, 0])
        dom_lab = note("a position", 34).next_to(dom, UP, buff=0.22)
        self.at(W("P1", "function") - 0.1, Create(dom), FadeIn(dom_lab, shift=0.1 * DOWN), run_time=0.8)

        # the probe wanders through the square; its image wanders through the field
        tt = ValueTracker(0.0); tt.add_updater(lambda m, dt: m.increment_value(dt)); self.add(tt)

        def probe_uv():
            t = tt.get_value()
            return 0.62 * np.sin(0.9 * t + 0.4), 0.55 * np.sin(1.37 * t)
        probe = Dot(radius=0.075, color=WHITE)
        probe.add_updater(lambda m: m.move_to(dom.get_center() + 1.25 * np.array([*probe_uv(), 0])))
        twin = Circle(radius=0.11).set_stroke(WHITE, 4.5)
        twin.add_updater(lambda m: m.move_to(want.get_center() + 1.25 * np.array([*probe_uv(), 0])))
        xin = M("x", 40).next_to(net.layers[0][1], LEFT, buff=0.32)
        yin = M("y", 40).next_to(net.layers[0][0], LEFT, buff=0.32)
        arr_in = Arrow(dom.get_right() + 0.05 * RIGHT, xin.get_left() + 0.35 * DOWN + 0.1 * LEFT, buff=0.1, stroke_width=3,
                       color=GREY_B, max_tip_length_to_length_ratio=0.12)
        self.at(W("P1", "position") - 0.2, FadeIn(probe, scale=0.5), Write(xin), Write(yin), GrowArrow(arr_in), run_time=0.9)
        ere = M(r"E^{\mathrm{re}}", 40).next_to(net.layers[-1][1], RIGHT, buff=0.3)
        eim = M(r"E^{\mathrm{im}}", 40).next_to(net.layers[-1][0], RIGHT, buff=0.3)
        arr_out = Arrow(VGroup(ere, eim).get_right() + 0.1 * RIGHT, want.get_left() + 0.05 * LEFT, buff=0.08, stroke_width=3,
                        color=GREY_B, max_tip_length_to_length_ratio=0.15)
        self.at(W("P1", "two") - 0.15, Write(ere), Write(eim), run_time=0.8)
        self.at(W("P1", "complex") - 0.1, FadeIn(twin, scale=1.6), Indicate(VGroup(ere, eim), color=WHITE), run_time=0.8)

        # P2 — a chain of arithmetic; the weights; nudging them shrinks an error
        self.at(W("P2", "chain") - 0.15, LaggedStart(*[c.animate(rate_func=there_and_back).set_fill(NET, 1) for c in net.layers],
                                                     lag_ratio=0.32), run_time=2.0)
        rng = np.random.default_rng(3)
        picks = rng.choice(len(net.edges), 14, replace=False)
        wlab = T("weights", 38, NET).move_to([0.25, 2.45, 0])
        wpts = VGroup(*[Line(wlab.get_bottom() + 0.06 * DOWN, net.edges[i].point_from_proportion(0.5), stroke_width=1.5,
                             color=NET).set_opacity(0.55) for i in picks[:3]])
        self.at(W("P2", "weights") - 0.25, FadeIn(wlab, shift=0.1 * DOWN), Create(wpts),
                *[net.edges[i].animate.set_stroke(NET, 3.2, 0.95) for i in picks], run_time=0.9)

        err_lab = T("error", 36, LOSS).move_to([-1.55, -1.45, 0])
        err_bar = Rectangle(width=3.6, height=0.32).set_stroke(width=0).set_fill(LOSS, 0.9)
        err_bar.next_to(err_lab, RIGHT, buff=0.25)
        err_left = err_bar.get_left()
        self.at(W("P2", "training") - 0.1, FadeIn(err_lab), GrowFromEdge(err_bar, LEFT), FadeOut(wpts), run_time=0.7)
        phases = rng.uniform(0, TAU, len(net.edges)); base_w = [e.get_stroke_width() for e in net.edges]

        def shimmer(m, a):
            for k, e in enumerate(m):
                e.set_stroke(width=max(0.6, base_w[k] * (1 + 0.55 * np.sin(phases[k] + 9 * a))),
                             opacity=float(np.clip(0.35 + 0.3 * np.sin(phases[k] * 1.7 + 7 * a), 0.12, 0.95)))

        def shrink(m, a):
            w = 3.6 * (1 - 0.94 * smooth(a)); m.stretch_to_fit_width(max(w, 0.02)); m.move_to(err_left + RIGHT * w / 2)
        self.at(W("P2", "nudging") - 0.1, UpdateFromAlphaFunc(net.edges, shimmer), UpdateFromAlphaFunc(err_bar, shrink),
                run_time=W("P2", "small") + 0.3 - W("P2", "nudging"))

        # P3 — usually: known answers. A PINN: graded against the equations.
        t = S0("P3") - 0.35
        left_io = VGroup(net, xin, yin, ere, eim)
        self.at(t, FadeOut(Group(want, want_frame, want_lab, twin, arr_in, dom, dom_lab, probe, wlab, err_lab, err_bar)),
                left_io.animate.scale(0.8).move_to([-4.0, 0.55, 0]), run_time=0.7)
        probe.clear_updaters(); twin.clear_updaters(); want.clear_updaters(); self.remove(tt)

        ax = axes([-1, 1, 1], [-1, 1, 1], 4.4, 2.0, [2.9, 0.75, 0])
        xs = np.linspace(-0.92, 0.92, 9); ys = 0.65 * np.sin(2.2 * xs + 0.3)
        data = VGroup(*[Dot(ax.c2p(a, b), radius=0.07, color=WHITE) for a, b in zip(xs, ys)])
        fx = np.linspace(-1, 1, 120); fit = plot_curve(ax, fx, 0.58 * np.sin(2.0 * fx + 0.45) + 0.05, NET, 4)
        gaps = VGroup(*[Line(ax.c2p(a, b), ax.c2p(a, 0.58 * np.sin(2.0 * a + 0.45) + 0.05), stroke_width=3, color=LOSS)
                        for a, b in zip(xs, ys)])
        usual = T("usual training: compare with known answers", 36, GREY_A).next_to(ax, UP, buff=0.35)
        self.at(W("P3", "known") - 0.4, FadeIn(usual, shift=0.1 * DOWN), Create(ax), LaggedStart(*[FadeIn(d, scale=0.5) for d in data],
                                                                                              lag_ratio=0.08), run_time=1.0)
        self.play(Create(fit), Create(gaps), run_time=0.7)
        usual_g = VGroup(usual, ax, data, fit, gaps)
        self.at(W("P3", "whereas") - 0.1, usual_g.animate.set_opacity(0.0).shift(0.4 * UP), run_time=0.7)
        self.remove(usual_g)
        pinn1 = T("physics-informed", 46).move_to([2.6, 2.05, 0])
        pinn2 = T("neural network (PINN)", 46).next_to(pinn1, DOWN, buff=0.2)
        self.at(W("P3", "physics-informed") - 0.1, Write(pinn1), run_time=0.8)
        self.at(W("P3", "pinn") - 0.5, Write(pinn2), run_time=0.8)
        nosolved = note("no solved examples needed", 36).next_to(pinn2, DOWN, buff=0.35)
        self.at(W("P3", "solved") - 0.1, FadeIn(nosolved, shift=0.1 * UP), run_time=0.7)
        helm = M(r"\nabla^2 \hat E + k^2 \hat E = 0", 54, PDE).move_to([2.6, -1.05, 0])
        grade = CurvedArrow(left_io[0].get_bottom() + 0.15 * DOWN + 0.6 * RIGHT, helm.get_left() + 0.15 * LEFT, angle=PI / 4,
                            stroke_width=3, color=GREY_B)
        self.at(W("P3", "graded") - 0.1, Write(helm), Create(grade), run_time=1.1)
        self.helm = helm
        self.pinn_title = VGroup(pinn1, pinn2, nosolved, grade, left_io)

    # ============================================================ P4-P5: collocation points and the three penalties
    def p_loss(self):
        helm = self.helm
        t = S1("P3") + 0.05
        dom = Square(3.9).set_stroke(GREY_B, 2).move_to([-3.4, 0.55, 0])
        dip = Field(load_field("dipole"), px=520, mask=grid_mask("dipole", 520))
        ph = ValueTracker(0.0)
        fimg = live_field(dip, ph, height=3.9).move_to(dom.get_center()); fimg.wave_dim = 0.28
        hat = M(r"\hat E(x, y)", 42, GREY_A).next_to(dom, UP, buff=0.2)
        self.at(t, FadeOut(self.pinn_title), helm.animate.scale(0.82).move_to([3.4, 0.05, 0]),
                FadeIn(fimg), FadeIn(dom), FadeIn(hat), run_time=0.6)

        der = M(r"\frac{\partial^2 \hat E}{\partial x^2},\ \ \frac{\partial^2 \hat E}{\partial y^2}", 46).move_to([3.4, 2.5, 0])
        self.at(W("P4", "derivatives") - 0.1, Write(der), run_time=0.9)
        ad = VGroup(note("computed exactly, by", 36), note("automatic differentiation", 36)).arrange(DOWN, buff=0.12)
        ad.move_to([3.4, 1.35, 0])
        self.at(W("P4", "exactly") - 0.1, FadeIn(ad, shift=0.1 * UP), run_time=0.7)

        rng = np.random.default_rng(11); n = 17
        g = (np.arange(n) - (n - 1) / 2) / (n - 1) * 3.6
        pts = [(x + rng.uniform(-0.07, 0.07), y + rng.uniform(-0.07, 0.07)) for x in g for y in g]
        pts = [p for p in pts if np.hypot(*p) > 0.36]
        dots = VGroup(*[Dot(dom.get_center() + np.array([x, y, 0]), radius=0.028, color=WHITE) for x, y in pts])
        self.at(W("P4", "thousands") - 0.2, LaggedStart(*[FadeIn(d, scale=0.3) for d in dots], lag_ratio=0.004), run_time=1.6)
        resid = M(r"r = \nabla^2 \hat E + k^2 \hat E", 46, PDE).move_to(helm)
        lp = M(r"\mathcal{L}_{\mathrm{pde}} = \operatorname{mean}\,|r|^2", 46, PDE).move_to([3.4, -1.1, 0])
        heat = [0.5 + 0.5 * np.sin(2.1 * x + 1.3 * y) * np.cos(1.4 * x - 2.0 * y + 0.5) for x, y in pts]
        self.at(W("P4", "violates") - 0.2, ReplacementTransform(helm, resid),
                *[d.animate.set_color(lerp_color(WHITE, LOSS, h)).scale(1.0 + 0.9 * h) for d, h in zip(dots, heat)], run_time=1.0)
        self.play(Write(lp), run_time=0.8)

        # P5 — source and boundary penalties, the total, driven down
        self.at(S0("P5") - 0.1, FadeOut(der), FadeOut(ad), FadeOut(resid), lp.animate.move_to([3.4, 1.75, 0]), run_time=0.7)
        ring = Circle(radius=0.3).set_stroke(SRC, 4).move_to(dom.get_center())
        ls = M(r"\mathcal{L}_{\mathrm{src}}", 46, SRC).move_to([1.75, 2.6, 0])
        ls_t = note("field around each source", 34).next_to(ls, RIGHT, buff=0.3)
        self.at(W("P5", "source") - 0.25, Create(ring), Write(ls), FadeIn(ls_t), run_time=0.8)
        lp_short = M(r"\mathcal{L}_{\mathrm{pde}}", 46, PDE).next_to(ls, DOWN, buff=0.38, aligned_edge=LEFT)
        lp_t = note("Helmholtz residual", 34).next_to(lp_short, RIGHT, buff=0.3)
        self.play(ReplacementTransform(lp, lp_short), FadeIn(lp_t), run_time=0.5)
        lp = lp_short
        edge = dom.copy().set_stroke(BC, 6)
        outs = VGroup(*[Arrow(dom.get_center() + 1.95 * d, dom.get_center() + 2.4 * d, buff=0, stroke_width=4, color=BC,
                              max_tip_length_to_length_ratio=0.45) for d in (RIGHT, LEFT, UP, DOWN, UR / np.sqrt(2) * 1.414,
                                                                              UL / np.sqrt(2) * 1.414, DR / np.sqrt(2) * 1.414,
                                                                              DL / np.sqrt(2) * 1.414)])
        lb = M(r"\mathcal{L}_{\mathrm{bc}}", 46, BC).next_to(lp, DOWN, buff=0.38, aligned_edge=LEFT)
        lb_t = note("absorbing edge", 34).next_to(lb, RIGHT, buff=0.3)
        self.at(W("P5", "absorbing") - 0.25, Create(edge), FadeIn(outs), Write(lb), FadeIn(lb_t), run_time=0.9)
        tot = MathTex(r"\mathcal{L} = \lambda_{\mathrm{src}}", r"\mathcal{L}_{\mathrm{src}}", r"+\,\lambda_{\mathrm{pde}}",
                r"\mathcal{L}_{\mathrm{pde}}", r"+\,\lambda_{\mathrm{bc}}", r"\mathcal{L}_{\mathrm{bc}}", font_size=44)
        tot[1].set_color(SRC); tot[3].set_color(PDE); tot[5].set_color(BC)
        if tot.width > 5.9: tot.scale_to_fit_width(5.9)
        tot.move_to([3.45, -0.35, 0])
        self.at(W("P5", "added") - 0.2, Write(tot), FadeOut(outs), run_time=1.0)
        tl = T("total", 36, LOSS).move_to([1.05, -1.4, 0])
        tbar = Rectangle(width=4.2, height=0.32).set_stroke(width=0).set_fill(LOSS, 0.9).next_to(tl, RIGHT, buff=0.25)
        tleft = tbar.get_left()
        self.play(FadeIn(tl), GrowFromEdge(tbar, LEFT), run_time=0.5)

        def shrink(m, a):
            w = 4.2 * (1 - 0.96 * smooth(a)); m.stretch_to_fit_width(max(w, 0.02)); m.move_to(tleft + RIGHT * w / 2)
        self.at(W("P5", "driving") - 0.1, UpdateFromAlphaFunc(tbar, shrink), FadeOut(dots, lag_ratio=0.002),
                run_time=W("P5", "true") - W("P5", "driving"))
        self.at(W("P5", "true") - 0.1, set_dim(fimg, 0.28, 1.0), run_time=1.0)
        fimg.wave_speed = PI * 0.8
        self.loss_scene = VGroup(dom, hat, ring, edge, ls, ls_t, lp, lp_t, lb, lb_t, tot, tl, tbar)
        self.loss_img = fimg

    # ============================================================ P6-P8: spectral bias, a real small run
    def p_bias(self):
        ax0 = axes([-1, 1, 1], [-1.2, 1.2, 1], 10.5, 2.6, [0, 0.3, 0])
        xf = np.linspace(-1, 1, 900)
        wave = plot_curve(ax0, xf, np.cos(2 * np.pi * 10 * xf) * (0.75 + 0.2 * np.cos(np.pi * xf)), WHITE, 3.2)
        self.at(S1("P5") + 0.05, FadeOut(self.loss_scene), FadeOut(self.loss_img), FadeIn(wave), run_time=0.6)
        self.loss_img.clear_updaters(); self.remove(self.loss_img)
        self.at(W("P6", "waves") + 0.1, Indicate(wave, color=WHITE, scale_factor=1.04), run_time=1.0)
        smooth_try = plot_curve(ax0, xf, 0.12 * np.cos(np.pi * xf * 0.8) - 0.02, NET, 5)
        self.at(W("P6", "neural") - 0.1, Create(smooth_try), run_time=1.0)
        title = T("spectral bias", 60).move_to([0, 3.0, 0])
        self.at(W("P6", "spectral") - 0.1, Write(title), run_time=1.0)

        A = TOY["A"]
        ax = axes([-1, 1, 1], [-0.35, 1.35, 1], 9.6, 3.3, [0.1, 0.15, 0])
        hump = plot_curve(ax, XS, np.array(A["hump"]), WHITE, 4.5)
        wig = plot_curve(ax, XS, np.array(A["target"]) - np.array(A["hump"]), WHITE, 3)
        self.at(W("P6", "broad") - 0.15, FadeOut(wave), FadeOut(smooth_try), Create(ax), Create(hump), run_time=1.2)
        hl = T("broad shape: learned quickly", 36, GREY_A).move_to(ax.c2p(0.62, 1.05))
        self.at(W("P6", "quickly") - 0.25, FadeIn(hl, shift=0.1 * LEFT), run_time=0.6)
        self.at(W("P6", "fine") - 0.1, Create(wig), run_time=1.0)
        wl = T("fine ripples: learned much later", 36, GREY_A).move_to(ax.c2p(-0.05, -0.28) + 0.0 * DOWN)
        wl.move_to([ax.c2p(0.55, 0)[0], ax.get_bottom()[1] - 0.32, 0])
        self.at(W("P6", "later") - 0.5, FadeIn(wl, shift=0.1 * LEFT), run_time=0.6)

        # P7 — the real run: hump + wiggles = target; the prediction through training
        target = dashed(plot_curve(ax, XS, np.array(A["target"]), WHITE, 3.5), n=110)
        self.at(S0("P7") - 0.15, FadeOut(hl), FadeOut(wl), FadeOut(hump), FadeOut(wig), FadeIn(target), run_time=0.6)
        it = ValueTracker(0.0)
        SA = Snaps(A["snaps"], A["pred"])
        pred = always_redraw(lambda: plot_curve(ax, XS, SA(it.get_value()), NET, 5.5))
        tag = note("a small network trained for this film", 36).move_to([-2.9, 2.2, 0])
        ctr = it_counter(it, 36).move_to([3.6, 2.2, 0])
        self.at(W("P7", "small") - 0.2, FadeIn(tag), FadeIn(ctr), FadeIn(pred), run_time=0.7)
        legend = VGroup(VGroup(dashed(Line(ORIGIN, 0.55 * RIGHT).set_stroke(WHITE, 3.5), n=5), T("target", 34, GREY_A)).arrange(RIGHT, buff=0.15),
                        VGroup(Line(ORIGIN, 0.55 * RIGHT).set_stroke(NET, 5.5), T("network", 34, NET)).arrange(RIGHT, buff=0.15)
                        ).arrange(RIGHT, buff=0.5).move_to([-2.9, 1.6, 0])
        self.add(legend)
        # iteration schedule cued on the words: hump by "hump", plateau through "settles", wiggles on "ripples"
        self.at(W("P7", "trained"), it.animate(rate_func=lambda a: (201 ** a - 1) / 200).set_value(200), FadeIn(legend),
                run_time=W("P7", "hump") - 0.25 - W("P7", "trained"))
        h1 = T("hump: fitted", 36, NET).move_to(ax.c2p(0.58, 1.12))
        self.play(FadeIn(h1, shift=0.1 * DOWN), run_time=0.4)
        t_pl = W("P7", "wiggles") + 0.2
        self.at(t_pl, Indicate(target, color=WHITE, scale_factor=1.03),
                it.animate(rate_func=lambda a: (200 * 25 ** a - 200) / 4800).set_value(5000),
                run_time=W("P7", "headway") - 0.2 - t_pl)
        self.play(it.animate(rate_func=lambda a: (5000 * 3 ** a - 5000) / 10000).set_value(15000),
                  run_time=W("P7", "ripples") + 0.5 - self.now())
        h2 = T("wiggles: thousands of steps later", 36, NET).move_to([ax.c2p(0.45, 0)[0], ax.get_bottom()[1] - 0.32, 0])
        self.play(it.animate(rate_func=lambda a: (15000 * (40000 / 15000) ** a - 15000) / 25000).set_value(40000),
                  FadeIn(h2, shift=0.1 * UP), run_time=S1("P7") - self.now())
        toy_g = VGroup(title, ax, target, pred, tag, ctr, legend, h1, h2)

        # P8 — a real antenna field is almost all ripples
        Ed = load_field("dipole")
        dip = Field(Ed, px=640, mask=grid_mask("dipole", 640))
        ph = ValueTracker(0.0)
        H = 4.9
        fimg = live_field(dip, ph, height=H, speed=PI * 0.8).move_to([-3.5, 0.6, 0])
        self.at(S1("P7") + 0.05, FadeOut(toy_g), FadeIn(fimg), run_time=0.6)
        pred.clear_updaters(); ctr[1].clear_updaters()
        n = Ed.shape[0]; c = n // 2; ppw = META["ppw"]
        cols = np.arange(c + int(0.6 * ppw), n)
        rl = (cols - c) / ppw
        row = Ed[c, cols]
        cut = Line(fimg.get_center() + RIGHT * H * 0.6 / 40, fimg.get_center() + RIGHT * H / 2).set_stroke(WHITE, 2.5)
        pax = axes([0, 20, 5], [-1, 1, 1], 5.6, 2.6, [3.65, 0.6, 0])
        amax = np.abs(row).max()
        prof = always_redraw(lambda: plot_curve(pax, rl, np.real(row * np.exp(1j * ph.get_value())) / amax, WHITE, 2.4))
        plab = note("the field along that line", 34).next_to(pax, UP, buff=0.3)
        xl = M(r"\text{distance (wavelengths)}", 32, GREY_B).next_to(pax, DOWN, buff=0.18)
        self.at(W("P8", "entirely"), Create(cut), Create(pax), FadeIn(plab), FadeIn(xl), run_time=0.9)
        self.add(prof)
        self.play(FadeIn(prof), run_time=0.5)
        sm = gaussian_filter1d(np.real(row), sigma=2.5 * ppw) / amax
        smooth_c = plot_curve(pax, rl, sm, NET, 6)
        sl = T("smooth part, learned first", 36, NET).move_to([3.65, -1.8, 0])
        self.at(W("P8", "ordinary") - 0.1, Create(smooth_c), FadeIn(sl, shift=0.1 * UP), run_time=1.1)
        self.at(W("P8", "preferences") - 0.3, Indicate(smooth_c, color=NET, scale_factor=1.04), run_time=0.9)
        self.p8 = Group(fimg, cut, pax, plab, xl, smooth_c, sl)
        self.p8_prof = prof

    # ============================================================ P9-P11: the benchmark gap
    def p_benchmark(self):

        # the manufactured test: u = sin(4 pi x1) sin(4 pi x2) sin(3 pi x3), drawn on the slice where sin(3 pi x3) = 1
        px = 420; c = np.linspace(-1, 1, px); X1, X2 = np.meshgrid(c, -c)
        u = np.sin(4 * np.pi * X1) * np.sin(4 * np.pi * X2)
        man = Field(u.astype(complex), px=px, gamma=1.0, clip=99.9)
        side = 2.6
        mimg = field_image(man, height=side).move_to([-5.2, 1.0, 0])
        mfr = SurroundingRectangle(mimg, buff=0).set_stroke(GREY_B, 1.5)
        mlab = note("invented test", 34).next_to(mimg, UP, buff=0.2)
        self.at(S1("P8") + 0.05, FadeOut(self.p8), FadeOut(self.p8_prof), FadeIn(mlab), FadeIn(mimg), FadeIn(mfr), run_time=0.6)
        self.p8[0].clear_updaters(); self.p8_prof.clear_updaters(); self.remove(self.p8_prof)
        ueq = M(r"u = \sin(4\pi x_1)\,\sin(4\pi x_2)\,\sin(3\pi x_3)", 36).move_to([-3.3, -1.75, 0])
        self.at(W("P9", "invented") - 0.1, Write(ueq), run_time=1.0)
        br = Brace(mimg, DOWN, buff=0.1, color=GREY_B)
        brl = note(r"$\approx$ 4 wavelengths", 34).next_to(br, DOWN, buff=0.1)
        self.at(W("P9", "few") - 0.15, GrowFromCenter(br), FadeIn(brl), run_time=0.7)

        # error bars: invented test vs the dipole (CoPINN), out of 100 %
        x0, wmax = 1.75, 4.6
        btitle = T("CoPINN, relative error", 36).move_to([x0 + wmax / 2, 2.55, 0])
        hund = DashedLine([x0 + wmax, 2.1, 0], [x0 + wmax, -0.75, 0], dash_length=0.08).set_stroke(GREY_B, 2)
        hl = T(r"100\,\%", 30, GREY_B).next_to(hund, DOWN, buff=0.1)
        base = Line([x0, 2.1, 0], [x0, -0.75, 0]).set_stroke(GREY_B, 2)
        y1, y2 = 1.35, 0.0
        l1 = T("invented", 34, GREY_A).next_to([x0, y1, 0], LEFT, buff=0.2)
        b1 = Rectangle(width=wmax * 0.005, height=0.42).set_stroke(width=0).set_fill(LOSS, 1).move_to([x0 + wmax * 0.0025, y1, 0])
        v1 = T(r"0.5\,\%", 36).next_to(b1, RIGHT, buff=0.2)
        self.at(W("P9", "errors") - 0.3, FadeIn(btitle), Create(base), Create(hund), FadeIn(hl), FadeIn(l1), FadeIn(b1),
                FadeIn(v1, shift=0.1 * RIGHT), run_time=0.9)
        rep = note("(as reported by its authors)", 30).next_to(VGroup(b1, v1), DOWN, buff=0.12).align_to(b1, LEFT).shift(0.15 * RIGHT)
        self.play(FadeIn(rep), run_time=0.4)

        # P10 — CoPINN meets a realistic dipole
        cop = note("Duan et al., ICML 2025", 30).next_to(btitle, DOWN, buff=0.12)
        self.at(W("P10", "co-pinn") - 0.2, Indicate(btitle, color=WHITE, scale_factor=1.06), FadeIn(cop), run_time=0.9)
        dip = Field(load_field("dipole"), px=520, mask=grid_mask("dipole", 520))
        ph = ValueTracker(0.0)
        dimg = live_field(dip, ph, height=side, speed=PI * 0.8).move_to([-2.3, 1.0, 0])
        dfr = SurroundingRectangle(dimg, buff=0).set_stroke(GREY_B, 1.5)
        dlab = note("realistic task", 34).next_to(dimg, UP, buff=0.2)
        self.at(W("P10", "realistic") - 0.15, FadeOut(ueq), FadeIn(dimg), Create(dfr), FadeIn(dlab, shift=0.1 * DOWN), run_time=0.9)
        dbr = Brace(dimg, DOWN, buff=0.1, color=GREY_B)
        dbrl = note(r"$\approx$ 40 wavelengths", 34).next_to(dbr, DOWN, buff=0.1)
        dlab2 = note("2.4 GHz dipole", 34).move_to(dlab)
        self.at(W("P10", "dipole") - 0.1, ReplacementTransform(dlab, dlab2), GrowFromCenter(dbr), FadeIn(dbrl), run_time=0.8)
        dlab = dlab2
        l2 = T("dipole", 34, GREY_A).next_to([x0, y2, 0], LEFT, buff=0.2)
        self.at(W("P10", "wi-fi") - 0.1, FadeIn(l2), run_time=0.5)

        # P11 — 99.5 %
        b2 = Rectangle(width=0.02, height=0.42).set_stroke(width=0).set_fill(LOSS, 1).move_to([x0 + 0.01, y2, 0])
        self.add(b2)
        v2 = T(r"99.5\,\%", 36, BG)

        def grow(m, a):
            w = max(0.02, wmax * 0.995 * smooth(a)); m.stretch_to_fit_width(w); m.move_to([x0 + w / 2, y2, 0])
        self.at(W("P11", "rose") - 0.1, UpdateFromAlphaFunc(b2, grow), run_time=1.6)
        v2.move_to(b2).align_to(b2, RIGHT).shift(0.15 * LEFT)
        self.play(FadeIn(v2), run_time=0.4)
        defn = note(r"relative error = size of the difference $\div$ size of the true field", 34).move_to([0, -1.95, 0])
        self.at(W("P11", "means") - 0.1, FadeIn(defn, shift=0.1 * UP), run_time=0.8)
        self.bench = Group(mimg, mfr, mlab, br, brl, btitle, cop, hund, hl, base, l1, b1, v1, rep, dimg, dfr, dlab, dbr, dbrl, l2, b2, v2, defn)
        self.bench_live = dimg

    # ============================================================ E1-E4: the kernel and the envelope
    def e_kernel(self):
        title = T("PE-PINN", 64).move_to([0, 3.05, 0])
        sub = note(r"the authors' earlier method (Zhang, Ye \& Ma, 2026)", 34).next_to(title, DOWN, buff=0.15)
        SPAN = 10.0
        src = [(0.0, 0.0, 1.0)]
        pf = Field(zoom_field(src, SPAN, 600), px=600, mask=src_mask(src, SPAN, 600, 0.12))
        ph = ValueTracker(0.0)
        H = 4.1
        img = live_field(pf, ph, height=H, speed=PI * 0.8).move_to([0, -0.05, 0])
        sdot = point_glyph(0.08).move_to(img.get_center())
        self.at(S0("E1") - 0.75, FadeOut(self.bench), FadeIn(title), FadeIn(sub), FadeIn(img), FadeIn(sdot), run_time=0.65)
        self.bench_live.clear_updaters()
        self.at(W("E1", "pe") - 0.15, Indicate(title, color=WHITE, scale_factor=1.08), run_time=0.9)
        rings0 = VGroup(*[Circle(radius=k * H / SPAN).set_stroke(WHITE, 2.5).move_to(img.get_center()) for k in (1, 2, 3)])
        self.at(W("E1", "already") - 0.2, LaggedStart(*[Create(r) for r in rings0], lag_ratio=0.25), run_time=0.9)
        self.play(FadeOut(rings0), run_time=0.4)
        known = note("known in advance", 36).move_to([4.6, 0.6, 0])
        arr = Arrow(known.get_left() + 0.1 * LEFT, img.get_right() + 0.2 * LEFT + 0.3 * UP, buff=0.1, stroke_width=3, color=GREY_B)
        self.at(W("E1", "rapid") - 0.1, FadeIn(known), GrowArrow(arr), run_time=0.8)
        nolearn = note("nothing to rediscover", 36).next_to(known, DOWN, buff=0.25)
        self.at(W("E1", "rediscover") - 0.2, FadeIn(nolearn, shift=0.1 * UP), run_time=0.6)

        # E2 — phase turns once per wavelength; the kernel Psi
        H2 = 4.7; ctr = np.array([-3.4, 0.45, 0])
        self.at(S0("E2") - 0.45, FadeOut(VGroup(title, sub, known, arr, nolearn)),
                img.animate.set(height=H2).move_to(ctr), sdot.animate.move_to(ctr), run_time=0.8)
        u = H2 / SPAN                                       # scene units per wavelength
        rings = VGroup(*[Circle(radius=u * k).set_stroke(WHITE, 2.5).move_to(ctr) for k in (1, 2, 3)])
        self.at(W("E2", "circular") - 0.1, LaggedStart(*[Create(r) for r in rings], lag_ratio=0.25), run_time=0.9)
        self.play(FadeOut(rings), run_time=0.4)
        # stop the waves; walk a phasor outward along a ray: its arrow turns once per wavelength
        img.wave_speed = 0.0
        r_t = ValueTracker(0.5)
        ray = Line(ctr + 0.25 * u * RIGHT, ctr + 4.8 * u * RIGHT).set_stroke(WHITE, 2, 0.8)
        phase0 = ph.get_value()

        def phasor():
            r = r_t.get_value(); p = ctr + r * u * RIGHT
            ang = phase0 + np.angle(1j / 4 * hankel2(0, KW * r * LAM))
            circ = Circle(radius=0.36).set_stroke(WHITE, 2).set_fill(BG, 0.75).move_to(p + 0.62 * UP)
            vec = Arrow(circ.get_center(), circ.get_center() + 0.34 * np.array([np.cos(ang), np.sin(ang), 0]), buff=0,
                        stroke_width=4, color=KERNEL, max_tip_length_to_length_ratio=0.3)
            return VGroup(Line(p, circ.get_bottom()).set_stroke(WHITE, 1.5), circ, vec, Dot(p, radius=0.05, color=WHITE))
        ph_m = always_redraw(phasor)
        self.at(W("E2", "phase") - 0.3, Create(ray), FadeIn(ph_m), run_time=0.5)
        turn = note("one full turn per wavelength", 36).move_to([3.3, 2.65, 0])
        self.play(r_t.animate(rate_func=linear).set_value(4.5), FadeIn(turn, rate_func=lambda a: smooth(min(1, a * 2.5))),
                  run_time=W("E2", "pattern") - self.now())
        psi = M(r"\Psi_m(\mathbf{x}) = e^{-jk\,\|\mathbf{x}-\mathbf{x}_m\|}", 56, KERNEL).move_to([2.85, 1.2, 0])
        self.at(W("E2", "complex") - 0.2, Write(psi), run_time=1.1)
        br = Brace(psi[0][9:17], DOWN, buff=0.12, color=GREY_B)
        brt = note("distance from the source", 34).next_to(br, DOWN, buff=0.1)
        self.at(W("E2", "distance") - 0.1, GrowFromCenter(br), FadeIn(brt), run_time=0.7)
        kb = badge("kernel", KERNEL, 40).next_to(psi, UP, buff=0.35)
        self.at(W("E2", "kernel") - 0.25, FadeOut(turn), FadeIn(kb, scale=0.9), run_time=0.7)
        self.remove(ph_m); ph_m.clear_updaters()
        img.wave_speed = PI * 0.8

        # E3 — field = envelope x kernel, along the ray (exact): A(r) = (j/4) H0(kr) e^{jkr} is smooth
        self.at(S0("E3") - 0.35, FadeOut(VGroup(br, brt, kb, psi)), run_time=0.7)
        rr = np.linspace(0.6, 4.8, 700)
        A_r = (1j / 4) * hankel2(0, KW * rr * LAM) * np.exp(1j * KW * rr * LAM)
        amax = np.abs(A_r).max()
        rows = [2.05, 0.55, -0.95]
        axs = [axes([0.6, 4.8, 1], [-1.1, 1.1, 1], 4.9, 1.0, [3.75, y, 0]) for y in rows]
        cK = always_redraw(lambda: plot_curve(axs[0], rr, np.cos(-KW * rr * LAM + ph.get_value()), KERNEL, 3))
        cA = plot_curve(axs[1], rr, np.abs(A_r) / amax, ENVELOPE, 5)
        cE = always_redraw(lambda: plot_curve(axs[2], rr, np.real(A_r * np.exp(-1j * KW * rr * LAM + 1j * ph.get_value())) / amax, WHITE, 3))
        envs = VGroup(dashed(plot_curve(axs[2], rr, np.abs(A_r) / amax, ENVELOPE, 2.5), 50),
                      dashed(plot_curve(axs[2], rr, -np.abs(A_r) / amax, ENVELOPE, 2.5), 50))
        lK = M(r"\text{kernel } \Psi", 36, KERNEL).next_to(axs[0], UP, buff=0.08).align_to(axs[0], LEFT)
        lA = M(r"\text{envelope } A", 36, ENVELOPE).next_to(axs[1], UP, buff=0.08).align_to(axs[1], LEFT)
        lE = M(r"\text{field } E = A\,\Psi", 36).next_to(axs[2], UP, buff=0.08).align_to(axs[2], LEFT)
        self.remove(ray)
        cutl = Line(ctr + 0.6 * u * RIGHT, ctr + 4.8 * u * RIGHT).set_stroke(WHITE, 2.5)
        self.at(W("E3", "kernel") - 0.25, FadeOut(ray), Create(cutl), Create(axs[0]), FadeIn(lK), FadeIn(cK), run_time=0.9)
        self.at(W("E3", "envelope") - 0.2, Create(axs[1]), FadeIn(lA), Create(cA), run_time=1.0)
        self.at(W("E3", "product") - 0.25, Create(axs[2]), FadeIn(lE), FadeIn(cE), FadeIn(envs), run_time=1.0)
        sm = SurroundingRectangle(VGroup(axs[1], lA), buff=0.12, corner_radius=0.08).set_stroke(ENVELOPE, 3)
        smt = T("smooth", 36, ENVELOPE).next_to(sm, RIGHT, buff=0.12)
        if smt.get_right()[0] > 6.85: smt.next_to(sm, DOWN, buff=0.06).align_to(sm, RIGHT)
        self.at(W("E3", "stays") - 0.3, Create(sm), FadeIn(smt), run_time=0.8)
        e3 = VGroup(cutl, axs[0], axs[1], axs[2], cA, envs, lK, lA, lE, sm, smt)

        # E4 — AM radio: fast carrier x slow message
        am = T("AM radio", 50).move_to([0, 3.05, 0])
        tt = np.linspace(0, 1, 900)
        car = np.cos(2 * np.pi * 14 * tt); msg = 0.6 + 0.32 * np.sin(2 * np.pi * 1.3 * tt + 0.6)
        ys = [1.75, 0.3, -1.15]
        bx = [axes([0, 1, 1], [-1.1, 1.1, 1], 8.4, 1.05, [1.2, y, 0]) for y in ys]
        labs = [T("fast carrier", 36, KERNEL), T("slow message", 36, ENVELOPE), T("signal sent", 36)]
        for l, a in zip(labs, bx): l.next_to(a, LEFT, buff=0.3)
        c_car = plot_curve(bx[0], tt, car, KERNEL, 3)
        c_msg = plot_curve(bx[1], tt, msg, ENVELOPE, 5)
        c_sig = plot_curve(bx[2], tt, msg * car, WHITE, 3)
        c_env = VGroup(dashed(plot_curve(bx[2], tt, msg, ENVELOPE, 2.5), 60), dashed(plot_curve(bx[2], tt, -msg, ENVELOPE, 2.5), 60))
        # hold "this arrangement" on the kernel x envelope picture, then cross-fade to AM radio with its three axes
        self.at(W("E4", "arrangement") + 0.2, FadeOut(e3), FadeOut(img), FadeOut(sdot), FadeOut(cK), FadeOut(cE),
                FadeIn(am), *[FadeIn(b) for b in bx], *[FadeIn(l) for l in labs], run_time=0.7)
        img.clear_updaters(); cK.clear_updaters(); cE.clear_updaters(); self.remove(cK, cE, img)
        self.at(W("E4", "radio") - 0.1, Indicate(am, color=WHITE, scale_factor=1.08), run_time=0.8)
        self.at(W("E4", "where") - 0.1, Create(c_car), Indicate(labs[0], color=KERNEL), run_time=1.0)
        self.at(W("E4", "slow") - 0.2, Create(c_msg), Indicate(labs[1], color=ENVELOPE), run_time=1.0)
        self.at(W("E4", "and") - 0.1, Create(c_sig), FadeIn(c_env), run_time=1.1)
        box = SurroundingRectangle(VGroup(bx[1], labs[1]), buff=0.14, corner_radius=0.08).set_stroke(ENVELOPE, 3)
        only = T("the only part the network learns", 36, ENVELOPE).move_to([1.2, -2.05, 0])
        self.at(W("E4", "learn") - 0.4, Create(box), FadeIn(only, shift=0.1 * UP), run_time=0.9)
        self.am = VGroup(am, *bx, *labs, c_car, c_msg, c_sig, c_env, box, only)

    # ============================================================ E5-E7: the real comparison, the sum, the dipole
    def e_toy_and_sum(self):
        B = TOY["B"]
        tgt = np.array(B["target"])
        it = ValueTracker(0.0)
        SP, SF = Snaps(TOY["snaps"], B["plain"]), Snaps(TOY["snaps"], B["factored"])
        axL = axes([-1, 1, 1], [-1.1, 1.1, 1], 5.7, 2.5, [-3.45, 0.55, 0])
        axR = axes([-1, 1, 1], [-1.1, 1.1, 1], 5.7, 2.5, [3.45, 0.55, 0])
        tL = T("ordinary network", 38, NET).next_to(axL, UP, buff=0.3)
        tR = T("oscillation built in", 38, NET).next_to(axR, UP, buff=0.3)
        tL.set_y(2.2); tR.set_y(2.2)
        tag = note("a small network trained for this film", 34).move_to([0, 3.25, 0])
        self.at(S1("E4") + 0.05, FadeOut(self.am), FadeIn(tag), FadeIn(axL), FadeIn(axR), FadeIn(tL), FadeIn(tR), run_time=0.6)
        gL = plot_curve(axL, XS, tgt, GREY_B, 2.5, 0.85); gR = plot_curve(axR, XS, tgt, GREY_B, 2.5, 0.85)
        tg = VGroup(Line(ORIGIN, 0.5 * RIGHT).set_stroke(GREY_B, 2.5), T("target", 34, GREY_A)).arrange(RIGHT, buff=0.15)
        tg.move_to([0, 2.65, 0])
        self.at(W("E5", "oscillating") - 0.2, Create(gL), Create(gR), FadeIn(tg), run_time=1.0)
        pL = always_redraw(lambda: plot_curve(axL, XS, SP(it.get_value()), NET, 4.5))
        pR = always_redraw(lambda: plot_curve(axR, XS, SF(it.get_value()), NET, 4.5))
        ctr = it_counter(it, 36).move_to([0, -1.85, 0])
        self.at(W("E5", "point") - 0.2, FadeIn(pL), FadeIn(pR), FadeIn(ctr), run_time=0.6)
        self.at(W("E5", "because") - 0.2, it.animate(rate_func=lambda a: (101 ** a - 1) / 100).set_value(100),
                run_time=W("E5", "training") - (W("E5", "because") - 0.2))
        self.play(it.animate(rate_func=lambda a: (100 * 15 ** a - 100) / 1400).set_value(1500),
                  run_time=W("E5", "fails") - 0.15 - self.now())
        fails = T("still flat: fails", 36, LOSS).next_to(axL, DOWN, buff=0.22)
        self.play(it.animate(rate_func=lambda a: (1500 * 4 ** a - 1500) / 4500).set_value(6000),
                  FadeIn(fails, shift=0.1 * UP, rate_func=lambda a: smooth(min(1, a * 3))),
                  run_time=W("E5", "built") - self.now())
        envL = np.array(B["envelope_learned"])
        envc = VGroup(plot_curve(axR, XS, envL, ENVELOPE, 4), plot_curve(axR, XS, -envL, ENVELOPE, 4))
        fits = T("fits, with learned envelope", 36, ENVELOPE).next_to(axR, DOWN, buff=0.22)
        self.at(W("E5", "succeeds") - 0.25, Create(envc), FadeIn(fits, shift=0.1 * UP), run_time=0.9)
        e5 = VGroup(tag, tg, axL, axR, tL, tR, gL, gR, pL, pR, ctr, fails, envc, fits)

        # E6 — several sources: a sum of kernel x envelope x gate
        SPAN = 10.0
        srcs = [(-2.2, 1.6, 1.0), (2.0, 0.9, 0.8), (-0.3, -2.3, 0.9)]
        sf = Field(zoom_field(srcs, SPAN, 600), px=600, mask=src_mask(srcs, SPAN, 600, 0.12))
        ph = ValueTracker(0.0)
        H = 4.6; cc = np.array([-3.5, 0.4, 0]); u = H / SPAN
        img = live_field(sf, ph, height=H, speed=PI * 0.8).move_to(cc)
        sd = VGroup(*[point_glyph(0.08).move_to(cc + u * np.array([x, y, 0])) for x, y, _ in srcs])
        self.at(S1("E5") + 0.05, FadeOut(e5), FadeIn(img), run_time=0.6)
        pL.clear_updaters(); pR.clear_updaters(); ctr[1].clear_updaters()
        self.at(W("E6", "several") - 0.15, LaggedStart(*[FadeIn(d, scale=0.4) for d in sd], lag_ratio=0.25), run_time=1.0)
        eq = MathTex(r"E(\mathbf{x}) = \sum_m", r"w_m(\mathbf{x})", r"\,", r"A_m(\mathbf{x})", r"\,", r"\Psi_m(\mathbf{x})", font_size=52)
        eq[1].set_color(GATE); eq[3].set_color(ENVELOPE); eq[5].set_color(KERNEL)
        if eq.width > 5.9: eq.scale_to_fit_width(5.9)
        eq.move_to([3.35, 1.85, 0])
        self.at(W("E6", "sum") - 0.2, Write(eq), run_time=1.2)
        lk = T("kernel", 36, KERNEL).next_to(eq[5], DOWN, buff=0.45)
        la = T("envelope", 36, ENVELOPE).next_to(eq[3], DOWN, buff=0.95)
        lw = T("gate", 36, GATE).next_to(eq[1], DOWN, buff=0.45)
        self.at(W("E6", "kernel") - 0.15, FadeIn(lk, shift=0.1 * UP), Indicate(eq[5], color=KERNEL), run_time=0.6)
        self.at(W("E6", "envelope") - 0.05, FadeIn(la, shift=0.1 * UP), Indicate(eq[3], color=ENVELOPE), run_time=0.6)
        self.at(W("E6", "gate") - 0.15, FadeIn(lw, shift=0.1 * UP), Indicate(eq[1], color=GATE), run_time=0.6)
        # gates: each term's region of validity (nearest-source regions), drawn as soft purple patches
        gates = VGroup()
        for k, (x, y, _) in enumerate(srcs):
            p = cc + u * np.array([x, y, 0])
            gates.add(Circle(radius=1.15).set_stroke(GATE, 3, 0.9).set_fill(GATE, 0.16).move_to(p))
        gl = note("where each term contributes", 34).next_to(VGroup(lw, la, lk), DOWN, buff=0.45)
        self.at(W("E6", "where") - 0.2, LaggedStart(*[DrawBorderThenFill(g) for g in gates], lag_ratio=0.3), FadeIn(gl), run_time=1.3)
        e6 = Group(img, sd, eq, lk, la, lw, gates, gl)

        # E7 — a dipole: two opposed point sources, two kernels; 2.1 % where CoPINN failed
        pair = [(-0.25, 0.0, 1.0), (0.25, 0.0, -1.0)]
        pfld = Field(zoom_field(pair, SPAN, 600), px=600, mask=src_mask(pair, SPAN, 600, 0.1))
        ph2 = ValueTracker(0.0)
        img2 = live_field(pfld, ph2, height=H, speed=PI * 0.8).move_to(cc)
        self.at(S1("E6") + 0.05, FadeOut(e6), FadeIn(img2), run_time=0.6)
        img.clear_updaters()
        dp = point_glyph(0.07).move_to(cc + u * np.array([-0.25, 0, 0]))
        dm = point_glyph(0.07).move_to(cc + u * np.array([0.25, 0, 0]))
        lp_ = M("+", 60, SRC).set_stroke(BG, 8, background=True).next_to(dp, UL, buff=0.1)
        lm_ = M("-", 60, SRC).set_stroke(BG, 8, background=True).next_to(dm, UR, buff=0.1)
        self.at(W("E7", "two") - 0.15, FadeIn(dp, scale=0.4), FadeIn(dm, scale=0.4), run_time=0.6)
        self.at(W("E7", "opposition") - 0.2, FadeIn(lp_), FadeIn(lm_), run_time=0.6)
        q = VGroup(M(r"\Psi_1,\ \Psi_2", 50, KERNEL), T(r"$q = 2$ kernels per dipole", 38)).arrange(DOWN, buff=0.25)
        q.move_to([3.4, 2.35, 0])
        self.at(W("E7", "kernels") - 0.35, FadeIn(q, shift=0.1 * UP), run_time=0.8)
        x0, wmax = 1.95, 4.4
        bt = T("same dipole, relative error", 36).move_to([x0 + wmax / 2 - 0.3, 0.95, 0])
        base = Line([x0, 0.6, 0], [x0, -1.4, 0]).set_stroke(GREY_B, 2)
        lc = T("CoPINN", 36, OLD).next_to([x0, 0.1, 0], LEFT, buff=0.2)
        lpp = T("PE-PINN", 36).next_to([x0, -0.9, 0], LEFT, buff=0.2)
        bc_ = Rectangle(width=wmax * 0.995, height=0.42).set_stroke(width=0).set_fill(LOSS, 1).move_to([x0 + wmax * 0.995 / 2, 0.1, 0])
        vc = T(r"99.5\,\%", 34).next_to(bc_, DOWN, buff=0.08).align_to(bc_, RIGHT)
        self.at(W("E7", "defeated") - 0.25, FadeIn(bt), Create(base), FadeIn(lc), FadeIn(lpp), GrowFromEdge(bc_, LEFT), run_time=1.0)
        self.play(FadeIn(vc), run_time=0.3)
        bp = Rectangle(width=wmax * 0.0214, height=0.42).set_stroke(width=0).set_fill(LOSS, 1).move_to([x0 + wmax * 0.0214 / 2, -0.9, 0])
        vp = T(r"2.1\,\%", 38).next_to(bp, RIGHT, buff=0.2)
        self.at(W("E7", "falls") - 0.1, GrowFromEdge(bp, LEFT), FadeIn(vp, shift=0.1 * RIGHT), run_time=0.8)
        self.wait(0.2)
