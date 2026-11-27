"""Act C — the flake, recorded (C1–C3, 151.53–196.07 s).

C1: a slide with the flake (its real silhouette), MoTe2, a layered cross-section that a 1030 nm beam crosses (dimmer, bent),
then the real absorption image (Fig 1D) that the silhouette grows into, and its outline.
C2: the absorption image is wiped away to reveal the MEASURED field movie (Fig 1C, recoloured: blue +, orange -, black 0),
looping one cycle, with our delay label, scale bar and colour key; a probe pixel's measured value drives a meter;
an illustrated inset shows light outside vs through the flake (weaker, later).
C3: a pixel's recording -> Fourier -> one peak -> amplitude and phase (phasor; the phase moves the crests), then the
measured phase map (Fig 1F) beside the absorption image, both zooming into the same edge: the phase edge is crisp.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kit import *
from PIL import Image

MAIN = np.array([-2.6, 0.6, 0.0])         # the big image (absorption image -> field movie)
H_MAIN = 5.3
PROBE = (37, 94)                          # (row, col) on the 153 px Fig 1C grid: a pixel that swings strongly
ZOOM = (125, 90, 90)                      # (row, col, size) on the 280 px Fig 1D / 1F grid: the flake's left edge
MAT, MAT_DARK, ATOM_TE, ATOM_MO = "#8A8F98", "#22272E", "#C9CED6", "#7C8796"


# ---------------------------------------------------------------- helpers
class WipeImage(ImageMobject):
    """An RGBA image that is wiped away from left to right as `wipe` goes 0 -> 1 (soft edge), revealing what is below."""

    def __init__(self, rgba, height, wipe, feather=14):
        self.base = rgba.copy(); self.wipe = wipe; self.feather = feather; self._last = None
        super().__init__(rgba)
        self.set_resampling_algorithm(RESAMPLING_ALGORITHMS["bilinear"])
        self.height = height
        self.add_updater(lambda m, dt: m._apply())

    def _apply(self):
        w = self.wipe.get_value()
        if self._last is not None and abs(w - self._last) < 1e-6: return
        self._last = w
        W, f = self.base.shape[1], self.feather
        edge = w * (W + 2 * f) - f
        a = np.clip((np.arange(W) - edge) / f, 0, 1)
        arr = self.base.copy()
        arr[..., 3] = (arr[..., 3] * a[None, :]).astype(np.uint8)
        self.pixel_array = arr


class ZoomImage(ImageMobject):
    """An RGBA image that zooms (tracker z: 1 -> zmax) toward a target pixel (row, col) inside a fixed frame."""

    def __init__(self, rgba, height, target_rc, zmax):
        self.full = Image.fromarray(rgba)
        self.tr, self.tc = target_rc
        self.zmax = zmax
        self.z = ValueTracker(1.0)
        self._last = None
        super().__init__(rgba)
        self.set_resampling_algorithm(RESAMPLING_ALGORITHMS["bilinear"])
        self.height = height
        self.add_updater(lambda m, dt: m._apply())

    def _apply(self):
        z = self.z.get_value()
        if self._last is not None and abs(z - self._last) < 1e-5: return
        self._last = z
        W, H = self.full.size
        a = (1 - 1 / z) / (1 - 1 / self.zmax)
        cx = W / 2 + (self.tc - W / 2) * a; cy = H / 2 + (self.tr - H / 2) * a
        w, h = W / z, H / z
        x0 = min(max(cx - w / 2, 0), W - w); y0 = min(max(cy - h / 2, 0), H - h)
        self.pixel_array = np.array(self.full.transform((W, H), Image.Transform.EXTENT, (x0, y0, x0 + w, y0 + h),
                                                        resample=Image.Resampling.BICUBIC))


def slide_glyph(w=4.2, h=1.25, color="#9FB3C8"):
    pts = [np.array([-w / 2, -h / 2, 0]), np.array([w / 2 - 0.5, -h / 2, 0]), np.array([w / 2, h / 2, 0]), np.array([-w / 2 + 0.5, h / 2, 0])]
    glass = Polygon(*pts).set_stroke(color, 2).set_fill(color, 0.07)
    edge = Line(pts[0] + DOWN * 0.07, pts[1] + DOWN * 0.07).set_stroke(color, 1.5, 0.5)
    return VGroup(glass, edge)


def layer_stack(n=4, width=4.4, sp=0.19, pitch=0.5):
    """Cross-section of a layered crystal: n Te-Mo-Te sandwiches separated by van der Waals gaps (bottom layer first)."""
    g = VGroup()
    k = int(width / sp)
    for i in range(n):
        y = (i - (n - 1) / 2) * pitch
        plate = Rectangle(width=width + 0.2, height=0.34).set_stroke(MAT, 1.2, 0.5).set_fill(MAT_DARK, 0.75).move_to(UP * y)
        atoms = VGroup()
        for j in range(k):
            x = (j - (k - 1) / 2) * sp
            atoms.add(Dot([x, y + 0.11, 0], radius=0.048, color=ATOM_TE), Dot([x + sp / 2, y, 0], radius=0.06, color=ATOM_MO),
                      Dot([x, y - 0.11, 0], radius=0.048, color=ATOM_TE))
        g.add(VGroup(plate, atoms))
    return g


def gradient_bar(width=3.0, height=0.2):
    arr = field_rgba(np.tile(np.linspace(-1, 1, 400), (8, 1)), gamma=1.0)
    m = img_mob(arr); m.stretch_to_fit_width(width); m.stretch_to_fit_height(height)
    return Group(m, Rectangle(width=width, height=height).set_stroke(DIM, 1))


def twilight_bar(height=2.6, width=0.2):
    import matplotlib
    c = (matplotlib.colormaps["twilight_shifted"](np.linspace(1, 0, 400))[:, :3] * 255).astype(np.uint8)
    arr = np.zeros((400, 8, 4), np.uint8); arr[..., :3] = c[:, None, :]; arr[..., 3] = 255
    m = img_mob(arr); m.stretch_to_fit_height(height); m.stretch_to_fit_width(width)
    return Group(m, Rectangle(width=width, height=height).set_stroke(DIM, 1))


def credit(what, fs=25):
    """The paper credit on one line (kit's paper_credit wraps when `what` is long)."""
    return Tex(r"\mbox{" + what + r" \textperiodcentered\ Ashoka, Lim, Rao \& Zimin, arXiv:2603.02362 (CC BY 4.0)}", font_size=fs, color=DIM)


def plates_for(img, boxes, pad=0.035):
    """Dark label plates over the panel's blanked corners (fractions u0, v0, u1, v1), so they read as deliberate."""
    g = VGroup()
    for u0, v0, u1, v1 in boxes:
        w, h = (u1 - u0) * img.width - 2 * pad, (v1 - v0) * img.height - 2 * pad
        c = img.get_corner(UL) + RIGHT * (u0 + u1) / 2 * img.width + DOWN * (v0 + v1) / 2 * img.height
        g.add(RoundedRectangle(corner_radius=0.07, width=w, height=h).set_stroke("#3A3F47", 1.2).set_fill(PANEL, 1).move_to(c))
    return g


def px_point(img, r, c, n_rows, n_cols):
    """Scene point of data pixel (row r, col c) on an image mobject showing an n_rows x n_cols grid."""
    return img.get_corner(UL) + RIGHT * (c + 0.5) / n_cols * img.width + DOWN * (r + 0.5) / n_rows * img.height


class ActC(ActScene):
    ACT = "C"

    def build(self):
        # ------------------------------------------------------------ data
        D_rgba = seq_rgba(smooth_up(val("f1D"), 2, 0.6), "gray", 0.1, 1.07)
        F_rgba = seq_rgba(smooth_up(val("f1F"), 2, 0), "twilight_shifted", -np.pi, np.pi)
        frames = field_frames("f1C")
        sc = np.quantile(np.abs(np.stack([smooth_up(val(k), 4, 1.2) for k in seq_keys("f1C")])), 0.99)
        pv = np.array([ndi.gaussian_filter(val(k), 1.2)[PROBE] for k in seq_keys("f1C")]) / sc

        # ------------------------------------------------------------ C1: the test object
        glow = radial_glow(7.0, 2.9, "#BFD6FF", strength=0.2).move_to(MAIN + DOWN * 0.15)
        slide = slide_glyph(5.4, 1.7).move_to(MAIN)
        light = radial_glow(1.5, 6.2, IMG, strength=0.22, falloff=1.2).move_to(MAIN)
        grey_w = H_MAIN * D_rgba.shape[1] / D_rgba.shape[0]
        sil_big = mask_outline(flake_mask(), width=grey_w, center=MAIN, sigma=2.0, stroke=1.5, color=MAT)
        for p in sil_big: p.set_fill(MAT, 0.9)
        s0 = 1.3 / H_MAIN
        sil = sil_big.copy().scale(s0, about_point=MAIN)
        push = Group(light, glow, slide, sil)
        t_a, t_b = W("C1", "their"), W("C1", "layered")
        push.s_last = 1.0

        def upd_push(m, dt):
            a = min(max((self.now() - t_a) / (t_b - t_a), 0), 1)
            s_now = 1 + 0.1 * smooth(a)
            m.scale(s_now / m.s_last, about_point=MAIN); m.s_last = s_now
        push.add_updater(upd_push)
        self.add(push)
        self.play(FadeIn(light), FadeIn(glow), FadeIn(slide), FadeIn(sil), run_time=0.7)

        chip = T(r"MoTe$_2$", fs=68).move_to([3.8, 3.05, 0])
        chip_sub = note("molybdenum ditelluride", fs=36).next_to(chip, DOWN, buff=0.16)
        self.at(W("C1", "flake") - 0.15, Write(chip), run_time=0.6)
        self.at(W("C1", "molybdenum") - 0.1, FadeIn(chip_sub, shift=UP * 0.1), run_time=0.6)

        stack = layer_stack().move_to([3.8, 0.1, 0])
        self.at(W("C1", "layered") - 0.25, LaggedStart(*[FadeIn(l, shift=DOWN * 0.18) for l in stack], lag_ratio=0.22), run_time=1.1)

        top, bot = stack.get_top()[1] + 0.02, stack.get_bottom()[1] - 0.02
        d1 = np.array([np.sin(40 * DEGREES), -np.cos(40 * DEGREES), 0]); d2 = np.array([np.sin(17 * DEGREES), -np.cos(17 * DEGREES), 0])
        P1 = np.array([2.75, top, 0]); P0 = P1 - d1 * 1.25
        P2 = P1 + d2 * ((top - bot) / np.cos(17 * DEGREES)); P3 = P2 + d1 * 1.2
        ray_in = Line(P0, P1); ray_mid = Line(P1, P2); ray_out = Line(P2, P3)
        beam_in = VGroup(glow_line(ray_in, IMG, 4), ray_in.copy().set_stroke(IMG, 4))
        beam_mid = VGroup(glow_line(ray_mid, IMG, 3.5, layers=((1.0, 0.85), (2.6, 0.2))), ray_mid.copy().set_stroke(IMG, 3.5, 0.85))
        beam_out = VGroup(ray_out.copy().set_stroke(IMG, 2.5, 0.38), ray_out.copy().set_stroke(IMG, 7, 0.06))
        normal = DashedLine(P1 + UP * 0.75, P1 + DOWN * 0.75, dash_length=0.08).set_stroke(DIM, 1.6, 0.7)
        lam = Tex(r"$\lambda = 1030$ nm", font_size=34, color=IMG).move_to([4.75, P1[1] + 0.32, 0])
        self.at(W("C1", "absorbs") - 0.15, Create(beam_in), FadeIn(normal), run_time=0.55, rate_func=linear)
        self.play(Create(beam_mid), run_time=0.4, rate_func=linear)
        self.play(Create(beam_out), run_time=0.45, rate_func=linear)
        self.at(W("C1", "wavelength") - 0.1, FadeIn(lam, shift=RIGHT * 0.1), run_time=0.5)

        # the silhouette grows into the real absorption image (same grid, so it lands exactly on the dark region)
        grey = img_mob(D_rgba, height=H_MAIN).move_to(MAIN)
        grey_lab = T("absorption image", fs=34, color=INTEN).move_to([MAIN[0], 3.5, 0])
        grey_bar = scale_bar(grey, 5, PX_PER_UM["f1D"] * 2, D_rgba.shape[1], color="#111111", fs=30)
        grey_cr = credit("Fig.~1D").move_to([MAIN[0], -2.27, 0])
        t_img = W("C1", "ordinary") - 0.25
        self.until(t_img)
        push.clear_updaters()
        self.remove(push); self.add(light, glow, slide, sil)
        self.play(FadeOut(slide), FadeOut(glow), FadeOut(light), sil.animate.scale(1 / (s0 * push.s_last), about_point=MAIN), run_time=0.9)
        self.add(grey, sil)
        self.play(FadeIn(grey), sil.animate.set_fill(opacity=0.25).set_stroke(opacity=0.0), FadeIn(grey_lab), run_time=0.6)
        self.play(FadeOut(sil), FadeIn(grey_bar), FadeIn(grey_cr), run_time=0.4)
        outline = mask_outline(flake_mask(), width=grey.width, center=grey.get_center(), sigma=2.0, stroke=3.2, color=WHITE)
        self.at(W("C1", "dark") - 0.15, Create(outline), run_time=0.9)

        # ------------------------------------------------------------ C2: recorded as a field
        right_side = [chip, chip_sub, stack, beam_in, beam_mid, beam_out, normal, lam]
        self.at(S1("C1") + 0.05, *[FadeOut(m) for m in right_side], run_time=0.55)

        t_rec = W("C2", "recorded") - 0.05
        fb = Flipbook(frames, width=H_MAIN, loop=(t_rec, 0.4)).move_to(MAIN).track(self)
        wipe = ValueTracker(0.0)
        self.remove(grey)
        gwipe = WipeImage(D_rgba, H_MAIN, wipe).move_to(MAIN)
        self.add(fb, gwipe, outline)
        scan = Line(UP * H_MAIN / 2, DOWN * H_MAIN / 2).set_stroke(WHITE, 3)
        scan_g = VGroup(glow_line(scan, WHITE, 3), scan)
        scan_g.add_updater(lambda m, dt: m.move_to([gwipe.get_left()[0] + wipe.get_value() * gwipe.width, MAIN[1], 0]))
        self.add(scan_g)

        field_lab = T("electric field", fs=34, color=INTEN).move_to(grey_lab)
        plates = plates_for(fb, BLANK["f1C"])
        f_bar = scale_bar(fb, 5, PX_PER_UM["f1C"], 153, color=WHITE, fs=30).move_to(plates[0])
        f_cr = credit("Fig.~1C, recoloured").next_to(fb, DOWN, buff=0.14).align_to(fb, LEFT)
        meas = measured_tag().next_to(fb, UP, buff=0.12).align_to(fb, LEFT)
        # delay labels in the blanked bottom-left corner, one per frame, shown with the current frame
        dl = VGroup(*[Tex((r"$-$" if t < 0 else "") + f"{abs(t):.2f} fs", font_size=36, color=WHITE) for t in F1C_T])
        for d in dl: d.move_to(plates[1])
        dl_alpha = ValueTracker(0.0)

        def show_delay(m, dt):
            i = fb.index_at(self.now())
            for k, d in enumerate(m): d.set_opacity(dl_alpha.get_value() if k == i else 0.0)
        dl.add_updater(show_delay)
        self.add(dl)

        self.play(wipe.animate.set_value(1.0), FadeOut(outline), FadeOut(grey_bar), run_time=1.3, rate_func=smooth)
        self.remove(gwipe)
        key = gradient_bar(3.0, 0.2).move_to([3.95, 3.15, 0])
        k_neg = M(r"E<0", fs=34, color=FNEG).next_to(key, DOWN, buff=0.12).align_to(key, LEFT)
        k_pos = M(r"E>0", fs=34, color=FPOS).next_to(key, DOWN, buff=0.12).align_to(key, RIGHT)
        k_zero = M(r"0", fs=30, color=DIM).next_to(key, DOWN, buff=0.12)
        self.add(plates, f_bar, dl)
        self.play(FadeOut(scan_g), Transform(grey_lab, field_lab), FadeIn(plates), FadeIn(f_bar), dl_alpha.animate.set_value(1.0),
                  FadeOut(grey_cr), FadeIn(f_cr), FadeIn(meas), FadeIn(Group(key, k_neg, k_pos, k_zero)), run_time=0.5)

        # the probe pixel and its measured value on a meter
        ppt = px_point(fb, PROBE[0], PROBE[1], 153, 153)
        ring = Circle(radius=0.21).set_stroke(WHITE, 3.5).move_to(ppt)
        MX, M0, UNIT = 1.15, 0.95, 0.72
        axis = Line([MX, M0 - 1.3, 0], [MX, M0 + 1.5, 0]).set_stroke(DIM, 2)
        zero = Line([MX - 0.18, M0, 0], [MX + 0.18, M0, 0]).set_stroke(DIM, 2)
        m_lab = M("E", fs=38).next_to(axis, UP, buff=0.12)
        plus = M("+", fs=34, color=FPOS).next_to(axis.get_end(), RIGHT, buff=0.12).shift(DOWN * 0.15)
        minus = M("-", fs=34, color=FNEG).next_to(axis.get_start(), RIGHT, buff=0.12).shift(UP * 0.15)
        link = DashedLine(ring.get_right(), [MX - 0.2, M0, 0], dash_length=0.07).set_stroke(DIM, 1.6)

        def probe_value(t):
            i, j, a = fb._state(t)
            return (1 - a) * pv[j] + a * pv[i] if a < 1 else pv[i]

        bar = Rectangle(width=0.3, height=0.01).set_stroke(width=0).set_fill(FPOS, 1)
        bar_alpha = ValueTracker(0.0)

        def upd_bar(m, dt):
            v = float(np.clip(probe_value(self.now()), -1.6, 1.9))
            h = max(abs(v) * UNIT, 0.005)
            m.stretch_to_fit_height(h).move_to([MX, M0 + np.sign(v) * h / 2, 0])
            m.set_fill(FPOS if v >= 0 else FNEG, bar_alpha.get_value())
            ring.set_stroke(FPOS if v >= 0 else FNEG)
        bar.add_updater(upd_bar)
        meter = VGroup(axis, zero, m_lab, plus, minus)
        self.add(bar)
        t_sw = W("C2", "swings") - 0.1
        self.at(t_sw, Create(ring), Create(link), FadeIn(meter), bar_alpha.animate.set_value(1.0), run_time=0.6)

        # illustration: light outside the flake vs light that went through it (weaker, later)
        ax_top = Axes(x_range=[0, 4, 1], y_range=[-1, 1, 1], x_length=4.1, y_length=1.25, tips=False,
                      axis_config={"stroke_color": DIM, "stroke_width": 1.6, "include_ticks": False}).move_to([4.45, 1.05, 0])
        ax_bot = ax_top.copy().move_to([4.45, -1.0, 0])
        f_out = lambda x: 0.92 * np.cos(2 * PI * (x - 0.6))
        f_in = lambda x: 0.48 * np.cos(2 * PI * (x - 0.6 - 0.3))
        w_out = VGroup(signed_fill(ax_top, f_out, (0, 4), opacity=0.4), wave_path(ax_top, f_out, (0, 4), WHITE, 3))
        w_in = VGroup(signed_fill(ax_bot, f_in, (0, 4), opacity=0.4), wave_path(ax_bot, f_in, (0, 4), WHITE, 3))
        l_out = T("outside the flake", fs=34).next_to(ax_top, UP, buff=0.1).align_to(ax_top, RIGHT)
        l_in = T("through the flake", fs=34).next_to(ax_bot, UP, buff=0.1).align_to(ax_bot, RIGHT)
        x_c = 0.6
        guide = DashedLine(ax_top.c2p(x_c, 0.92), ax_bot.c2p(x_c, -1.0), dash_length=0.07).set_stroke(DIM, 1.6)
        lag = Arrow(ax_bot.c2p(x_c, 0.66), ax_bot.c2p(x_c + 0.3, 0.66), buff=0, stroke_width=4, tip_length=0.16,
                    max_tip_length_to_length_ratio=0.5).set_color(WHITE)
        tag = illus().move_to([5.75, -2.15, 0])
        self.at(W("C2", "weaker") - 0.42, FadeIn(VGroup(ax_top, l_out)), Create(w_out), run_time=0.55)
        self.play(FadeIn(VGroup(ax_bot, l_in)), Create(w_in), FadeIn(tag), run_time=0.55)
        self.at(W("C2", "later") - 0.05, Create(guide), GrowArrow(lag), run_time=0.5)
        self.at(W("C2", "wherever") + 0.1, Circumscribe(VGroup(ax_bot, l_in), color=WHITE, fade_out=True), run_time=1.3)

        # ------------------------------------------------------------ C3: frequencies and phase
        c2_side = [key, k_neg, k_pos, k_zero, ring, link, meter, ax_top, ax_bot, w_out, w_in, l_out, l_in, guide, lag, tag,
                   f_bar, f_cr, meas, grey_lab, plates]
        dl.clear_updaters()
        small_h = 2.55
        small_c = np.array([-5.0, 2.12, 0])
        self.at(S1("C2") - 0.2, *[FadeOut(m) for m in c2_side], FadeOut(dl), bar_alpha.animate.set_value(0.0),
                fb.animate.scale(small_h / H_MAIN).move_to(small_c), run_time=0.6)
        bar.clear_updaters()
        self.remove(bar)

        # a pixel's recording (illustration: envelope x carrier); its crests move with the phase phi
        phi = ValueTracker(0.0)
        TP, SIG = 1.4, 1.45
        ax_tr = Axes(x_range=[-4.2, 4.2, 1], y_range=[-1.15, 1.15, 1], x_length=5.0, y_length=1.9, tips=False,
                     axis_config={"stroke_color": DIM, "stroke_width": 1.8, "include_ticks": False}).move_to([-3.75, -0.95, 0])
        tr_t = M("t", fs=34, color=DIM).next_to(ax_tr.x_axis.get_end(), RIGHT, buff=0.1)
        tr_E = M("E", fs=34, color=DIM).next_to(ax_tr.y_axis.get_end(), UP, buff=0.08)
        tau = lambda: phi.get_value() / (2 * PI) * TP
        ftr = lambda x: np.exp(-0.5 * (x / SIG) ** 2) * np.cos(2 * PI * (x - tau()) / TP)
        trace = always_redraw(lambda: VGroup(signed_fill(ax_tr, ftr, (-4.2, 4.2), n=360, opacity=0.38),
                                             wave_path(ax_tr, ftr, (-4.2, 4.2), WHITE, 3, n=420)))
        crest = always_redraw(lambda: VGroup(
            DashedLine(ax_tr.c2p(tau(), -1.12), ax_tr.c2p(tau(), 1.12), dash_length=0.07).set_stroke(TIMEC, 2),
            Dot(ax_tr.c2p(tau(), ftr(tau())), radius=0.07, color=TIMEC)))
        psq = Square(0.16).set_stroke(WHITE, 2.5).move_to(px_point(fb, PROBE[0], PROBE[1], 153, 153))
        plink = DashedLine(psq.get_bottom(), ax_tr.c2p(-4.2, 1.15) + UP * 0.08, dash_length=0.07).set_stroke(DIM, 1.6)
        t3 = W("C3", "splitting") - 0.15
        self.at(t3, Create(psq), Create(plink), FadeIn(VGroup(ax_tr, tr_t, tr_E)), run_time=0.5)
        self.play(Create(trace), run_time=0.9)

        arr = Arrow([-0.72, -0.95, 0], [0.55, -0.95, 0], buff=0, stroke_width=5, tip_length=0.2).set_color(WHITE)
        f_lab = M(r"\mathcal{F}", fs=46).next_to(arr, UP, buff=0.1)
        ax_sp = Axes(x_range=[0, 4, 1], y_range=[0, 1.1, 1], x_length=2.7, y_length=1.9, tips=False,
                     axis_config={"stroke_color": DIM, "stroke_width": 1.8, "include_ticks": False}).move_to([2.05, -0.95, 0])
        sp_w = M(r"\omega", fs=34, color=DIM).next_to(ax_sp.x_axis.get_end(), RIGHT, buff=0.1)
        peak = ax_sp.plot(lambda x: np.exp(-0.5 * ((x - 2.0) / 0.13) ** 2), x_range=[0, 4, 0.01]).set_stroke(INTEN, 3.5)
        w0 = M(r"\omega_0", fs=34).next_to(ax_sp.c2p(2.0, 0), DOWN, buff=0.12)
        self.at(W("C3", "into") - 0.1, GrowArrow(arr), Write(f_lab), FadeIn(VGroup(ax_sp, sp_w)), run_time=0.6)
        self.play(Create(peak), FadeIn(w0), run_time=0.6)

        eq = M(r"\tilde{E}(\omega_0) = A\,e^{\,i\varphi}", fs=50).move_to([1.9, 2.35, 0])
        eq_phi = eq[0][-1]
        eq_phi.set_color(TIMEC)
        self.at(W("C3", "also") - 0.05, Write(eq), run_time=0.8)

        PC, PR = np.array([5.25, -0.95, 0]), 0.88
        circ = Circle(radius=PR).set_stroke(DIM, 2).move_to(PC)
        axis0 = Line(PC, PC + RIGHT * (PR + 0.12)).set_stroke(DIM, 1.5)
        base_ang = 0.55
        hand = always_redraw(lambda: Arrow(PC, PC + PR * np.array([np.cos(base_ang + phi.get_value()), np.sin(base_ang + phi.get_value()), 0]),
                                           buff=0, stroke_width=5, tip_length=0.18).set_color(WHITE))
        arc = always_redraw(lambda: Arc(radius=0.38, start_angle=0, angle=base_ang + phi.get_value(), arc_center=PC).set_stroke(TIMEC, 4))
        phl = always_redraw(lambda: M(r"\varphi", fs=38, color=TIMEC).move_to(
            PC + 0.62 * np.array([np.cos((base_ang + phi.get_value()) / 2), np.sin((base_ang + phi.get_value()) / 2), 0])))
        pk_link = DashedLine(ax_sp.c2p(2.0, 1.0) + RIGHT * 0.12, PC + LEFT * (PR + 0.05) + UP * 0.25, dash_length=0.07).set_stroke(DIM, 1.6)
        tag3 = illus().move_to([5.8, -2.2, 0])
        self.at(W("C3", "phase") - 0.25, Create(circ), FadeIn(axis0), Create(pk_link), FadeIn(tag3), run_time=0.45)
        self.add(trace, crest)
        self.play(GrowArrow(hand), Create(arc), FadeIn(phl), FadeIn(crest), Indicate(eq_phi, color=TIMEC, scale_factor=1.25), run_time=0.6)
        self.at(W("C3", "tells") - 0.1, phi.animate.set_value(2.1), run_time=1.6, rate_func=smooth)

        # a map of that timing: the measured phase map beside the absorption image, zooming into the same edge
        MH, MY = 4.3, 0.95
        zr, zc, zn = 2 * ZOOM[0], 2 * ZOOM[1], 2 * ZOOM[2]
        g_map = ZoomImage(D_rgba, MH, (zr, zc), D_rgba.shape[0] / zn).move_to([-3.05, MY, 0])
        p_map = ZoomImage(F_rgba, MH, (zr, zc), F_rgba.shape[0] / zn).move_to([3.05, MY, 0])
        g_fr, p_fr = frame_of(g_map, DIM, 1.5), frame_of(p_map, DIM, 1.5)
        g_t = T("absorption image", fs=36, color=INTEN).next_to(g_map, UP, buff=0.14)
        p_t = Tex(r"phase $\varphi$", font_size=36).next_to(p_map, UP, buff=0.14)
        p_t[0][-1].set_color(TIMEC)
        tbar = twilight_bar(2.7, 0.2).next_to(p_map, RIGHT, buff=0.22)
        t_pi = M(r"\pi", fs=34, color=DIM).next_to(tbar, UP, buff=0.08)
        t_mpi = M(r"-\pi", fs=34, color=DIM).next_to(tbar, DOWN, buff=0.08)
        m_cr = credit("Figs.~1D, 1F").move_to([0, MY - MH / 2 - 0.3, 0])
        c3_side = [ax_tr, tr_t, tr_E, trace, crest, psq, plink, arr, f_lab, ax_sp, sp_w, peak, w0, eq, circ, axis0, hand, arc, phl, pk_link, tag3, fb]
        self.at(W("C3", "and") - 0.45, *[FadeOut(m) for m in c3_side], run_time=0.55)
        fb.freeze()
        self.play(FadeIn(Group(g_map, g_fr, g_t)), FadeIn(Group(p_map, p_fr, p_t, tbar, t_pi, t_mpi)), FadeIn(m_cr), run_time=0.55)

        # the zoom window on both maps, then both zoom into it
        def window(mp, n_rows, n_cols):
            c = px_point(mp, ZOOM[0] * 2, ZOOM[1] * 2, n_rows, n_cols)
            s = mp.width * zn / n_cols
            return Square(s).set_stroke(WHITE, 2.6).move_to(c)
        g_win = window(g_map, *D_rgba.shape[:2]); p_win = window(p_map, *F_rgba.shape[:2])
        self.at(W("C3", "outlines") - 0.05, Create(g_win), Create(p_win), run_time=0.4)
        self.play(g_map.z.animate.set_value(g_map.zmax), p_map.z.animate.set_value(p_map.zmax),
                  g_win.animate.scale(g_map.zmax).move_to(g_map).set_stroke(opacity=0),
                  p_win.animate.scale(p_map.zmax).move_to(p_map).set_stroke(opacity=0), run_time=1.5, rate_func=smooth)
        zern = cite(r"phase contrast \textperiodcentered\ Zernike, 1942", fs=34).move_to([0, -1.95, 0])
        self.at(W("C3", "sharply") - 0.1, FadeIn(zern, shift=UP * 0.12), run_time=0.6)
