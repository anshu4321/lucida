"""Act D — ripples, standing waves, late fringes (D1–D3, 196.07–234.61 s).

D1  a measured raw frame (Fig 1C, looping) and its 2D Fourier transform; an inverted-Gaussian hole removes the bright
    centre (the slowly varying, straight-through light); the frame becomes the measured filtered movie (Fig 2A).
D2  a 1D illustration of two counter-propagating waves and their standing-wave sum (fixed nodes), then the measured
    0 fs and 2.00 fs frames side by side with the 0 fs zero-field lines drawn over both: colours swap, lines stay.
D3  the measured arrival-time map (Fig 3B) and a schematic of two envelopes (fine ripples peak later than the main
    pulse); a schematic of why (the pulse arrives everywhere at once, ripples leave the edges, cross, interfere);
    the FDTD arrival-time map (Fig 3H) agrees. No number is given for the delay (FACTS.md).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kit import *

LX, RX = -3.55, 3.55          # centres of the left / right panels
CY = 0.55                     # panel centre height (panels end above the caption band)
PW = 5.0                      # panel width
CREDIT_Y = -2.28              # one centred credit line under everything (above the caption band)
SCALE_BL = (0.0, 0.84, 0.36, 1.0)   # the paper's scale-bar box in Fig 3 panels (fractions u0, v0, u1, v1)


# ---------------------------------------------------------------- act helpers
def box_blank(arr, box, fill, feather=2.0):
    """Replace a fractional box of a 2D array (the paper's label / scale bar) by `fill`, with a soft edge."""
    H, Wd = arr.shape
    m = np.zeros(arr.shape)
    u0, v0, u1, v1 = box
    m[int(v0 * H):int(v1 * H) + 1, int(u0 * Wd):int(u1 * Wd) + 1] = 1
    m = np.clip(ndi.gaussian_filter(m, feather), 0, 1)
    return arr * (1 - m) + fill * m


def arrival_rgba(key, vmin, vmax, up=2, sigma=1.0, gamma=1.25):
    a = smooth_up(val(key), up, sigma)
    a = box_blank(a, SCALE_BL, vmin)
    return seq_rgba(a, "timec", vmin, vmax, gamma=gamma)


def credit_line(s, fs=24):
    """One centred credit line at the bottom of the picture (above the caption band)."""
    return Tex(s + r" \textperiodcentered\ Ashoka \textit{et al.}, arXiv:2603.02362 \textperiodcentered\ CC BY 4.0", font_size=fs, color=DIM).move_to([0, CREDIT_Y, 0])


def fft_log(key):
    """Log power of the 2D spatial Fourier transform of a measured frame (Hann-windowed), normalised to [0, 1]."""
    v = val(key)
    v = v - v.mean()
    H, Wd = v.shape
    win = np.outer(np.hanning(H), np.hanning(Wd))
    P = np.abs(np.fft.fftshift(np.fft.fft2(v * win))) ** 2
    L = np.log10(P + P.max() * 1e-7)
    L = (L - np.quantile(L, 0.02)) / (L.max() - np.quantile(L, 0.02))
    return np.clip(L, 0, 1)


class FFTImage(ImageMobject):
    """The Fourier image with a growing inverted-Gaussian hole at the centre: weight 1 - exp(-r^2 / 2 sigma^2),
    sigma (in Fourier pixels) read from a ValueTracker every frame."""

    def __init__(self, L, width, sigma_tr, up=4):
        self.L = ndi.zoom(L, up, order=1)
        H, Wd = self.L.shape
        yy, xx = np.mgrid[0:H, 0:Wd]
        self.r2 = (((yy + 0.5) / up - L.shape[0] / 2) ** 2 + ((xx + 0.5) / up - L.shape[1] / 2) ** 2)
        self.sig = sigma_tr
        super().__init__(self._rgba(0.0))
        self.set_resampling_algorithm(RESAMPLING_ALGORITHMS["bilinear"])
        self.width = width

    def _rgba(self, s):
        x = self.L if s < 1e-3 else self.L * (1 - np.exp(-self.r2 / (2 * s * s)))
        return seq_rgba(x, "gray", 0.0, 1.0, gamma=1.6)

    def update_to(self, _t):
        self.pixel_array = self._rgba(self.sig.get_value())
        return self


def corner_label(img, s, box, fs=34, color=WHITE):
    """A label centred in a fractional box (u0, v0, u1, v1) of an image mobject (the paper's blanked label corner)."""
    u0, v0, u1, v1 = box
    c = img.get_corner(UL) + RIGHT * img.width * (u0 + u1) / 2 + DOWN * img.height * (v0 + v1) / 2
    return Tex(s, font_size=fs, color=color).move_to(c)


def delay_tex(t, fs=34):
    s = f"{t:.2f}".replace("-", "$-$")
    if t == 0: s = "0"
    return Tex(s + r"\,fs", font_size=fs, color=WHITE)


class DelayLabel(VGroup):
    """Shows the delay of a Flipbook's current frame (one pre-built Tex per frame, toggled by opacity)."""

    def __init__(self, book, times, anchor, fs=34):
        super().__init__(*[delay_tex(t, fs).move_to(anchor) for t in times])
        self.book = book
        for k, m in enumerate(self): m.set_opacity(1.0 if k == 0 else 0.0)

    def track(self, scene, alpha=None):
        def upd(m, dt):
            i = m.book.index_at(scene.now())
            a = 1.0 if alpha is None else alpha()
            for k, sub in enumerate(m): sub.set_opacity(a if k == i else 0.0)
        self.add_updater(upd)
        return self


def zero_lines(key, img, sigma=1.8, q_amp=0.6, min_run=10, box=(0.60, 0.79, 1.0, 1.0)):
    """Zero-field lines of a measured frame drawn over an image mobject, kept only where they run between strong ripples
    (local |E| above its q_amp quantile, runs of at least `min_run` data pixels), so the noise floor's squiggles and the
    blanked label corner are left out."""
    import contourpy
    arr = val(key)
    H, Wd = arr.shape
    sm = ndi.gaussian_filter(arr, sigma)
    amp = ndi.gaussian_filter(np.abs(ndi.gaussian_filter(arr, 1.2)), 3.0)
    thr = np.quantile(amp, q_amp)
    u0, v0, u1, v1 = box
    s_ = img.width / Wd
    org = img.get_corner(UL)
    keep = VGroup()
    for ln in contourpy.contour_generator(z=sm).lines(0.0):
        rr = np.clip(ln[:, 1].astype(int), 0, H - 1); cc = np.clip(ln[:, 0].astype(int), 0, Wd - 1)
        ok = (amp[rr, cc] > thr) & ~((ln[:, 0] > u0 * Wd) & (ln[:, 1] > v0 * H))
        run = []
        for k in range(len(ln) + 1):
            if k < len(ln) and ok[k]:
                run.append(ln[k]); continue
            if len(run) >= 2 and np.sum(np.linalg.norm(np.diff(np.array(run), axis=0), axis=1)) >= min_run:
                pts = [org + RIGHT * (x + 0.5) * s_ + DOWN * (y + 0.5) * s_ for x, y in run]
                keep.add(VMobject().set_points_smoothly(pts).set_stroke(WHITE, 2.6, 0.95))
            run = []
    return keep


def flake_poly(height, center):
    """The flake's outline (from the ordinary image) as one filled-able closed curve."""
    m = flake_mask()
    g = mask_outline(m, width=height * m.shape[1] / m.shape[0], center=center, sigma=2.0, stroke=3, color=WHITE)
    best = max(g, key=lambda p: p.width * p.height)
    return best


class ActD(ActScene):
    ACT = "D"

    def build(self):
        T0 = self.T0
        # ================================================================ D1: the Fourier filter
        raw_frames = field_frames("f1C")
        raw = Flipbook(raw_frames, PW, loop=(T0, 0.42)).track(self).move_to([LX, CY, 0])
        raw_frame = frame_of(raw, FAINT, 1.4)
        raw_delay = DelayLabel(raw, F1C_T, corner_label(raw, "x", (0.0, 0.77, 0.50, 1.0)).get_center()).track(self)
        raw_sb = scale_bar(raw, 5, PX_PER_UM["f1C"] * 4, raw_frames[0].shape[1], corner=DR)
        raw_title = T("one recorded frame", 34, DIM).next_to(raw, UP, buff=0.18)
        raw_credit = credit_line("measured: Fig.~1C, recoloured")

        sig = ValueTracker(0.0)
        L = fft_log("f1C_2")
        fft = FFTImage(L, PW, sig).move_to([RX, CY, 0])
        fft.add_updater(lambda m, dt: m.update_to(0))
        fft_frame = frame_of(fft, FAINT, 1.4)
        fft_title = T("its 2D Fourier transform", 34, DIM).next_to(fft, UP, buff=0.18)
        arrow = Arrow(raw.get_right() + RIGHT * 0.12, fft.get_left() + LEFT * 0.12, buff=0.0, stroke_width=4,
                      max_tip_length_to_length_ratio=0.25, color=DIM)
        arrow_lab = T("FFT", 34, DIM).next_to(arrow, UP, buff=0.1)

        self.play(FadeIn(Group(raw, raw_frame, raw_delay, raw_sb, raw_title, raw_credit)),
                  FadeIn(Group(fft, fft_frame, fft_title)), FadeIn(arrow), FadeIn(arrow_lab), run_time=0.7)

        c0 = fft.get_center()
        px = fft.width / L.shape[1]                     # scene units per Fourier pixel
        ring = Circle(radius=4.2 * px).move_to(c0).set_stroke(WHITE, 3)
        self.at(W("D1", "out") - 0.15, Create(ring), run_time=0.5)
        lab = T("slowly varying", 36, WHITE)
        lab_bg = backed(lab, pad=0.1, opacity=0.75)
        lab_bg.move_to(fft.get_corner(UR) + DL * 0.55 + LEFT * 0.75 + DOWN * 0.1)
        lead = Line(lab_bg.get_bottom() + LEFT * 0.2, ring.point_at_angle(PI / 3), stroke_width=2.2, color=WHITE)
        self.at(W("D1", "slowly") - 0.15, FadeIn(lab_bg), Create(lead), run_time=0.45)
        dash = DashedVMobject(Circle(radius=2 * 6.0 * px).move_to(c0), num_dashes=28).set_stroke(WHITE, 2.2, 0.85)
        self.at(W("D1", "varying"), sig.animate.set_value(6.0), Transform(ring, dash), run_time=1.3, rate_func=smooth)
        lab2 = T("straight-through light", 36, WHITE)
        lab2_bg = backed(lab2, pad=0.1, opacity=0.75).move_to(lab_bg, aligned_edge=RIGHT)
        lead2 = Line(lab2_bg.get_bottom() + LEFT * 0.4, c0 + 12.0 * px * np.array([np.cos(PI / 3), np.sin(PI / 3), 0]), stroke_width=2.2, color=WHITE)
        self.at(W("D1", "light") - 0.1, ReplacementTransform(lab_bg, lab2_bg), Transform(lead, lead2), run_time=0.55)

        # the filtered result (the paper's Fig 2A): replace the raw movie
        filt_frames = field_frames("f2A")
        filt = Flipbook(filt_frames, PW, loop=(W("D1", "leaves") - 0.4, 0.3)).track(self).move_to(raw)
        filt.set_opacity(0)
        filt_frame = frame_of(filt, FAINT, 1.4)
        box2 = (0.60, 0.79, 1.0, 1.0)
        filt_sb = scale_bar(filt, 5, PX_PER_UM["f2A"] * 4, filt_frames[0].shape[1], corner=DR, fs=26)
        filt_delay = DelayLabel(filt, F2A_T, filt_sb.get_center() + UP * 0.5)
        filt_title = T("filtered", 34, DIM).move_to(raw_title)
        filt_credit = credit_line("measured: Fig.~2A, recoloured")
        inv_arrow = Arrow(fft.get_left() + LEFT * 0.12, raw.get_right() + RIGHT * 0.12, buff=0.0, stroke_width=4,
                          max_tip_length_to_length_ratio=0.25, color=WHITE)
        inv_lab = T("inverse FFT", 34, WHITE).next_to(inv_arrow, UP, buff=0.1)
        self.until(W("D1", "leaves") - 0.3)
        self.add(filt)
        self.play(filt.animate.set_opacity(1), raw.animate.set_opacity(0), FadeOut(raw_delay), FadeOut(raw_sb), FadeIn(filt_delay),
                  FadeOut(raw_frame), FadeIn(filt_frame),
                  FadeIn(filt_sb), ReplacementTransform(raw_title, filt_title), ReplacementTransform(raw_credit, filt_credit),
                  ReplacementTransform(arrow, inv_arrow), ReplacementTransform(arrow_lab, inv_lab), run_time=0.7)
        filt_delay.track(self)
        self.remove(raw)
        raw.clear_updaters()

        # the filtered movie takes the stage
        big = 5.2
        self.until(W("D1", "sideways") - 0.1)
        fs_group = Group(filt, filt_frame, filt_sb, filt_delay)
        self.play(FadeOut(Group(fft, fft_frame, fft_title, ring, lab2_bg, lead, inv_arrow, inv_lab)),
                  fs_group.animate.scale(big / PW).move_to([0, CY + 0.1, 0]),
                  filt_title.animate.move_to([0, CY + 0.1 + big / 2 + 0.28, 0]), run_time=1.0)
        glow = frame_of(filt, WHITE, 3.0).set_stroke(opacity=0)
        self.add(glow)
        self.at(W("D1", "boundary") - 0.1, glow.animate.set_stroke(opacity=0.85), run_time=0.45)
        self.play(glow.animate.set_stroke(opacity=0.15), run_time=0.9)

        # ================================================================ D2: standing waves
        t_mv = W("D2", "ripples") - 0.8
        self.until(t_mv)
        self.play(Group(filt, filt_frame, filt_sb, filt_delay).animate.scale(PW / big).move_to([LX, CY, 0]),
                  filt_title.animate.move_to([LX, CY + PW / 2 + 0.28, 0]),
                  FadeOut(glow), run_time=0.55)
        k, om = 1.0, 2 * PI / 1.7
        xr = (0, 4 * PI)
        ax1 = Axes(x_range=[0, 4 * PI, PI], y_range=[-1.3, 1.3, 1], x_length=5.4, y_length=0.85, tips=False,
                   axis_config={"include_ticks": False, "stroke_color": FAINT, "stroke_width": 2}).move_to([RX + 0.25, 2.55, 0])
        ax2 = ax1.copy().move_to([RX + 0.25, 1.45, 0])
        ax3 = Axes(x_range=[0, 4 * PI, PI], y_range=[-2.3, 2.3, 1], x_length=5.4, y_length=1.5, tips=False,
                   axis_config={"include_ticks": False, "stroke_color": FAINT, "stroke_width": 2}).move_to([RX + 0.25, -0.1, 0])
        now = self.now
        w1 = lambda x: np.sin(k * x - om * now())
        w2 = lambda x: np.sin(k * x + om * now())
        ws = lambda x: w1(x) + w2(x)
        c1 = always_redraw(lambda: ax1.plot(lambda x: np.sin(k * x - om * now()), x_range=xr, color=WHITE, stroke_width=3))
        c2 = always_redraw(lambda: ax2.plot(lambda x: np.sin(k * x + om * now()), x_range=xr, color=WHITE, stroke_width=3))
        c3 = always_redraw(lambda: ax3.plot(lambda x: np.sin(k * x - om * now()) + np.sin(k * x + om * now()), x_range=xr,
                                            color=WHITE, stroke_width=4))
        f3 = always_redraw(lambda: signed_fill(ax3, lambda x: np.sin(k * x - om * now()) + np.sin(k * x + om * now()), xr, n=240, opacity=0.55))
        r1 = M(r"\rightarrow", 44, DIM).next_to(ax1, LEFT, buff=0.15)
        r2 = M(r"\leftarrow", 44, DIM).next_to(ax2, LEFT, buff=0.15)
        plus = M("+", 40, DIM).move_to((ax1.get_bottom() + ax2.get_top()) / 2 + LEFT * 2.95)
        eq = M("=", 44, DIM).next_to(ax3, LEFT, buff=0.15)
        ticker = Dot(radius=0.001).set_opacity(0)
        ticker.add_updater(lambda m, dt: None)          # keeps the frame alive during waits
        self.add(ticker)
        self.at(W("D2", "ripples") - 0.1, FadeIn(VGroup(ax1, r1)), FadeIn(c1), run_time=0.45)
        self.at(W("D2", "different") - 0.1, FadeIn(VGroup(ax2, r2, plus)), FadeIn(c2), run_time=0.45)
        self.at(W("D2", "overlap") - 0.1, FadeIn(VGroup(ax3, eq)), FadeIn(f3), FadeIn(c3), run_time=0.5)
        nodes = VGroup(*[Dot(ax3.c2p(n * PI / k, 0), radius=0.07, color=WHITE) for n in range(0, 5)])
        node_lab = T("nodes", 34, WHITE).next_to(ax3, DOWN, buff=0.22)
        tag = illus().next_to(ax3, DOWN, buff=0.22).align_to(ax3, RIGHT)
        self.at(W("D2", "standing") - 0.1, LaggedStart(*[GrowFromCenter(d) for d in nodes], lag_ratio=0.12), FadeIn(node_lab), FadeIn(tag), run_time=0.7)

        # measured 0 fs and 2.00 fs frames side by side
        f0 = img_mob(filt_frames[0], width=4.9).move_to([-3.1, CY - 0.05, 0])
        f6 = img_mob(filt_frames[6], width=4.9).move_to([3.1, CY - 0.05, 0])
        fr0, fr6 = frame_of(f0, FAINT, 1.4), frame_of(f6, FAINT, 1.4)
        l0 = T(r"0\,fs", 42, WHITE).next_to(f0, UP, buff=0.16)
        l6 = T(r"2.00\,fs", 42, WHITE).next_to(f6, UP, buff=0.16)
        sb0 = scale_bar(f0, 5, PX_PER_UM["f2A"] * 4, filt_frames[0].shape[1], corner=DR, fs=26)
        sb6 = scale_bar(f6, 5, PX_PER_UM["f2A"] * 4, filt_frames[0].shape[1], corner=DR, fs=26)
        pair_credit = filt_credit
        t_pair = W("D2", "half") - 0.6
        self.until(t_pair)
        old = Group(filt, filt_frame, filt_sb, filt_delay, filt_title, ax1, ax2, ax3, r1, r2, plus, eq, c1, c2, c3, f3,
                    nodes, node_lab, tag)
        self.play(FadeOut(old), FadeIn(Group(f0, fr0, l0, sb0)), FadeIn(Group(f6, fr6, l6, sb6)), run_time=0.6)
        for m in (c1, c2, c3, f3): m.clear_updaters()
        filt.clear_updaters(); filt_delay.clear_updaters()
        self.remove(c1, c2, c3, f3)

        z0 = zero_lines("f2A_0", f0)
        z6 = z0.copy().shift(f6.get_center() - f0.get_center())
        self.at(W("D2", "pattern") - 0.1, Create(z0), Create(z6), run_time=1.3)
        # a gentle shimmer so the pair is not static: the lines brighten once more on "place"
        self.at(W("D2", "place") - 0.1, z0.animate.set_stroke(opacity=0.55), z6.animate.set_stroke(opacity=0.55), run_time=0.5)
        self.play(z0.animate.set_stroke(opacity=1.0), z6.animate.set_stroke(opacity=1.0), run_time=0.5)

        # ================================================================ D3: the ripples arrive late
        arr_img = img_mob(arrival_rgba("f3B", -32, 22), width=4.4).move_to([LX, CY + 0.32, 0])
        arr_frame = frame_of(arr_img, FAINT, 1.4)
        arr_title = T("arrival time, measured", 34, WHITE).next_to(arr_img, UP, buff=0.16)
        arr_sb = scale_bar(arr_img, 5, PX_PER_UM["f3B"] * 2, 568, corner=DL, fs=26)
        bar_rgba = seq_rgba(np.tile(np.linspace(-32, 22, 400), (14, 1)), "timec", -32, 22, gamma=1.25)
        legend = img_mob(bar_rgba, width=2.6).next_to(arr_img, DOWN, buff=0.16)
        leg_l = T("earlier", 32, DIM).next_to(legend, LEFT, buff=0.15)
        leg_r = T("later", 32, WHITE).next_to(legend, RIGHT, buff=0.15)
        arr_credit = credit_line("measured: Fig.~3B, recoloured")
        arr_group = Group(arr_img, arr_frame, arr_title, arr_sb, legend, leg_l, leg_r)
        self.until(S0("D3") - 0.65)
        self.play(FadeOut(Group(f0, fr0, l0, sb0, f6, fr6, l6, sb6, z0, z6)), FadeIn(arr_group),
                  ReplacementTransform(pair_credit, arr_credit), run_time=0.6)

        # envelope sketch: the fine ripples peak later than the main pulse
        ax = Axes(x_range=[-3, 5.5, 1], y_range=[0, 1.25, 1], x_length=5.6, y_length=2.6, tips=False,
                  axis_config={"include_ticks": False, "stroke_color": DIM, "stroke_width": 2.5}).move_to([RX, CY + 0.15, 0])
        x_lab = T("time", 32, DIM).next_to(ax.x_axis, DOWN, buff=0.12).align_to(ax.x_axis, RIGHT)
        main_f = lambda x: np.exp(-0.5 * (x / 0.9) ** 2)
        rip_f = lambda x: 0.72 * np.exp(-0.5 * ((x - 1.9) / 1.15) ** 2)
        g_main = ax.plot(main_f, x_range=[-3, 5.5], color=INTEN, stroke_width=4)
        g_rip = ax.plot(rip_f, x_range=[-3, 5.5], color=TIMEC, stroke_width=4)
        a_main = ax.get_area(g_main, x_range=[-3, 5.5], color=INTEN, opacity=0.14)
        a_rip = ax.get_area(g_rip, x_range=[-3, 5.5], color=TIMEC, opacity=0.18)
        lab_rip = T("fine ripples", 34, TIMEC).next_to(ax.c2p(2.9, 0.62), RIGHT, buff=0.08)
        lab_main = T("main pulse", 34, INTEN).next_to(ax.c2p(-0.75, 1.0), LEFT, buff=0.08)
        sk_tag = illus("schematic").next_to(ax, DOWN, buff=0.45).align_to(ax, RIGHT)
        g_main.set_stroke(opacity=0.35); a_main.set_fill(opacity=0.06)
        self.at(W("D3", "fine") - 0.25, FadeIn(VGroup(ax, x_lab, g_main, a_main, sk_tag)), run_time=0.45)
        self.play(Create(g_rip), FadeIn(a_rip), FadeIn(lab_rip), run_time=0.7)
        later = Arrow(ax.c2p(0, 1.12), ax.c2p(1.9, 1.12), buff=0, stroke_width=4, color=TIMEC, max_tip_length_to_length_ratio=0.22)
        later_lab = T("later", 34, TIMEC).next_to(later, UP, buff=0.06)
        pk = VGroup(DashedLine(ax.c2p(0, 0), ax.c2p(0, 1.12), dash_length=0.08).set_stroke(INTEN, 2, 0.6),
                    DashedLine(ax.c2p(1.9, 0), ax.c2p(1.9, 1.12), dash_length=0.08).set_stroke(TIMEC, 2, 0.7))
        self.at(W("D3", "building") - 0.05, Create(pk), GrowArrow(later), FadeIn(later_lab), run_time=0.6)
        self.at(W("D3", "main") - 0.15, g_main.animate.set_stroke(opacity=1.0), a_main.animate.set_fill(opacity=0.16),
                FadeIn(lab_main), run_time=0.5)

        # why: the pulse arrives everywhere at once; ripples leave the edges and must cross before they interfere
        sch_c = np.array([1.6, CY + 0.05, 0])
        poly = flake_poly(4.6, sch_c)
        poly.set_stroke(WHITE, 3, 0.95).set_fill(FAINT, 0.35)
        sch_tag = illus("schematic").next_to(poly, RIGHT, buff=0.4).align_to(poly, DOWN)
        flash = radial_glow(5.6, 5.6, "#DDEBFF", strength=0.85, falloff=1.2).move_to(sch_c)
        flash.set_opacity(0)
        self.until(W("D3", "because") - 0.55)
        self.play(FadeOut(Group(ax, x_lab, g_main, a_main, g_rip, a_rip, lab_rip, lab_main, later, later_lab, pk, sk_tag)),
                  arr_group.animate.scale(0.82).move_to([-4.35, CY + 0.1, 0]), FadeIn(poly), FadeIn(sch_tag), run_time=0.55)
        self.add(flash)
        self.play(flash.animate.set_opacity(1.0), run_time=0.22)

        # ripple fronts from points on the edge
        cand = [poly.point_from_proportion(p) for p in np.linspace(0, 1, 40, endpoint=False)]
        cand = [p for p in cand if p[1] > -0.35]                       # rings must stay above the caption band
        pts = [cand[int(i)] for i in np.linspace(0, len(cand) - 1, 5)]
        emit = [W("D3", "scattered") - 0.2 + 0.42 * j for j in range(8)]
        speed, rmax = 1.1, 1.75
        rings = VGroup(*[Circle(radius=0.01).move_to(p).set_stroke(FPOS, 2.6, 0) for p in pts for _ in emit])
        meta = [(p, te) for p in pts for te in emit]
        stop_t = [W("D3", "interfere") + 0.5]

        def rings_upd(m, dt):
            t = self.now()
            for ring, (p, te) in zip(m, meta):
                r = speed * (t - te)
                if r <= 0.01 or r > rmax or t > stop_t[0] + 0.6:
                    ring.set_stroke(opacity=0)
                    continue
                fade = min(1.0, max(0.0, (stop_t[0] + 0.6 - t) / 0.6)) if t > stop_t[0] else 1.0
                ring.become(Circle(radius=r).move_to(p).set_stroke(FPOS, 2.6, 0.85 * (1 - r / rmax) * fade))
        rings.add_updater(rings_upd)
        self.add(rings)
        dots = VGroup(*[glow_dot(FPOS, 0.05).move_to(p) for p in pts])
        self.play(flash.animate.set_opacity(0.0), FadeIn(dots), run_time=0.7)
        self.remove(flash)

        # where the fronts meet: standing-wave stripes inside the flake, swapping sign every half cycle
        ang = 68 * DEGREES
        stripes = VGroup()
        for j, off in enumerate(np.arange(-3.0, 3.01, 0.32)):
            r = Rectangle(width=0.16, height=7.0).rotate(ang).move_to(sch_c + rotate_vector(RIGHT * off, ang))
            cut = Intersection(r, poly.copy().set_fill(WHITE, 1))
            if len(cut.points) == 0: continue
            cut.set_stroke(width=0).set_fill(FPOS if j % 2 == 0 else FNEG, 0.0)
            cut.sign = 1 if j % 2 == 0 else -1
            stripes.add(cut)
        self.add(stripes)
        t_int = W("D3", "interfere") - 0.1
        self.until(t_int)
        self.play(*[s.animate.set_fill(opacity=0.7) for s in stripes], FadeOut(dots), run_time=0.6)
        t_sw = self.now()

        def stripes_upd(m, dt):
            ph = np.cos(2 * PI * (self.now() - t_sw) / 1.7)
            for s in m:
                v = s.sign * ph
                s.set_fill(FPOS if v >= 0 else FNEG, 0.75 * min(1.0, abs(v) * 1.4))
        stripes.add_updater(stripes_upd)

        # a standard simulation agrees: FDTD arrival-time map (Fig 3H) beside the measured one
        fd_img = img_mob(arrival_rgba("f3H", 0.6, 4.6), height=4.0).move_to([3.0, CY + 0.32, 0])
        fd_frame = frame_of(fd_img, SIM, 1.8)
        fd_badge = badge("FDTD simulation", SIM, fs=34).next_to(fd_img, UP, buff=0.14)
        fd_sb = scale_bar(fd_img, 2, PX_PER_UM["f3H"] * 2, 450, corner=DL, fs=26)
        fd_note = T("own colour scale", 30, DIM).next_to(fd_img, DOWN, buff=0.16)
        fd_credit = credit_line("Figs 3B, 3H, recoloured")
        meas_target = [-2.6, CY + 0.1, 0]
        self.until(W("D3", "standard") - 0.5)
        rings.clear_updaters(); stripes.clear_updaters()
        self.play(FadeOut(Group(poly, sch_tag, rings, stripes)), arr_group.animate.scale(1 / 0.82 * 0.95).move_to(meas_target),
                  run_time=0.55)
        self.at(W("D3", "simulation") - 0.25, FadeIn(Group(fd_img, fd_frame, fd_sb, fd_note)), FadeIn(fd_badge, shift=DOWN * 0.1),
                ReplacementTransform(arr_credit, fd_credit), run_time=0.55)
        check = check_icon().next_to(fd_badge, RIGHT, buff=0.18)
        self.at(W("D3", "agrees") - 0.1, Create(check), run_time=0.45)
        self.play(Circumscribe(fd_img, color=SIM, stroke_width=3, buff=0.05), run_time=1.1)


def check_icon(s=0.2, color=WHITE, width=5):
    return VMobject().set_points_as_corners([LEFT * s + UP * 0.02, DOWN * s * 0.75 + LEFT * 0.03, RIGHT * s * 1.25 + UP * s]).set_stroke(color, width)
