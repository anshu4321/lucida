"""ACT A: open + waves (global 0 → ACTS["A"][1], the cut between W11 and P1).

Every animation is cued on a spoken word (kit.W). All fields are the exact ones from data/fields.py, animated as
Re(E e^{j phi}) with one shared phase tracker, so the probes' traces and phasors in W1–W3 are the very values the
colours show.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kit import *  # noqa: E402,F403

TAU = 2 * np.pi
WAVE = TAU * 0.32            # phase speed, rad/s (a crest every ~3 s)
PPW = META["ppw"]


# ------------------------------------------------------------------ helpers (act-local)
def crop(E, span_lam):
    """Central square crop of a 40-lambda field, span_lam wavelengths wide."""
    c = (E.shape[0] - 1) // 2; cx = (E.shape[1] - 1) // 2; h = int(round(span_lam / 2 * PPW))
    return E[c - h:c + h + 1, cx - h:cx + h + 1]


def crop_mask(n_px, span_lam, kind):
    c = (np.arange(n_px) - (n_px - 1) / 2) * span_lam / (n_px - 1)
    X, Y = np.meshgrid(c, -c)
    if kind == "dipole": return np.hypot(X, Y) < 0.5
    if kind.startswith("array"):
        k = int(kind[5:]); h = (k - 1) / 2 + 0.5
        return (np.abs(X) < h) & (np.abs(Y) < h)
    return np.hypot(X, Y) < 0.12


class Live:
    """A field image that follows the act's shared phase tracker. Own trackers: x, y, h (height, units),
    a (opacity) and span (fraction of the field shown, centred zoom)."""

    def __init__(self, field, phase, h, x=0.0, y=0.0, a=0.0, span=1.0):
        self.f, self.ph = field, phase
        self.x, self.y, self.h, self.a, self.span = (ValueTracker(v) for v in (x, y, h, a, span))
        self.img = ImageMobject(self.rgba())
        self.img.set_resampling_algorithm(RESAMPLING_ALGORITHMS["linear"])
        self.img.height = h
        self.img.move_to([x, y, 0])
        self.img.add_updater(lambda m, dt: self._upd(m))

    def rgba(self):
        f = self.f; H, Wd = f.amp.shape; s = self.span.get_value()
        if s < 0.999:
            hh = max(4, int(round(H * s / 2))); hw = max(4, int(round(Wd * s / 2)))
            cy, cx = (H - 1) // 2, (Wd - 1) // 2
            sl = (slice(cy - hh, cy + hh + 1), slice(cx - hw, cx + hw + 1))
        else:
            sl = (slice(None), slice(None))
        v = np.clip(f.amp[sl] * np.cos(f.phase0[sl] + self.ph.get_value()), -1, 1)
        rgb = LUT[((v + 1) * 0.5 * (len(LUT) - 1)).astype(np.int32)]
        al = f.alpha[sl]; a = self.a.get_value()
        if a < 0.999: al = (al.astype(np.float32) * max(0.0, a)).astype(np.uint8)
        return np.dstack([rgb, al])

    def _upd(self, m):
        m.pixel_array = self.rgba()
        h = self.h.get_value()
        if abs(m.height - h) > 1e-4: m.height = h
        m.move_to([self.x.get_value(), self.y.get_value(), 0])

    def snapshot(self):
        im = ImageMobject(self.rgba()); im.set_resampling_algorithm(RESAMPLING_ALGORITHMS["linear"])
        im.height = self.h.get_value(); im.move_to([self.x.get_value(), self.y.get_value(), 0])
        return im


def backed(mob, pad=0.12, opacity=0.78):
    box = SurroundingRectangle(mob, buff=pad, corner_radius=0.08).set_stroke(width=0).set_fill(BG, opacity)
    return VGroup(box, mob)


def caption_gradient():
    """Soft black fade over the caption band for full-frame shots."""
    return VGroup(*[Rectangle(width=14.4, height=0.09).set_stroke(width=0)
                    .set_fill(BLACK, min(1.0, (k / 18) ** 1.15)).move_to([0, -2.0 - 0.09 * k, 0]) for k in range(23)])


def lam_bracket(x0, x1, y, label=r"$\lambda$", fs=40, color=WHITE):
    line = Line([x0, y, 0], [x1, y, 0]).set_stroke(color, 3)
    t0 = Line([x0, y - 0.12, 0], [x0, y + 0.12, 0]).set_stroke(color, 3)
    t1 = Line([x1, y - 0.12, 0], [x1, y + 0.12, 0]).set_stroke(color, 3)
    lab = Tex(label, font_size=fs, color=color).next_to(line, UP, buff=0.1)
    return VGroup(line, t0, t1, lab)


# ------------------------------------------------------------------ the act
class ActA(ActScene):
    ACT = "A"

    def build(self):
        self.ph = ValueTracker(0.0)
        self.spd = ValueTracker(WAVE)
        self.ph.add_updater(lambda m, dt: m.increment_value(self.spd.get_value() * dt))
        self.add(self.ph)
        self.open_shot()
        self.teaser_and_title()
        self.oscillation()
        self.helmholtz()
        self.domain()

    # ============================================================== O1–O2
    def open_shot(self):
        ph = self.ph
        f16 = Field(load_field("array16_wide"), px=1849, gamma=0.6, mask=grid_mask("array16_wide", 1849, wide=True))
        L = Live(f16, ph, h=8.0)
        self.add(L.img)
        lam_u = 8.0 / 40
        glyphs = VGroup(*[dipole_glyph(0.36 * lam_u).set_stroke(width=3) .move_to([(i - 7.5) * lam_u, (j - 7.5) * lam_u, 0])
                          for i in range(16) for j in range(16)])
        grad = caption_gradient()
        self.add(grad)
        self.play(L.a.animate.set_value(1.0), FadeIn(glyphs), run_time=1.6, rate_func=smooth)

        nt = backed(note(r"exact field, computed from the paper's formulas", 34))
        nt.to_corner(UL, buff=0.42)
        self.at(W("O1", "field") - 0.1, FadeIn(nt, shift=0.1 * DOWN), run_time=0.8)

        outline = Square(side_length=16 * lam_u).set_stroke(SRC, 3)
        bdg = badge(r"$16 \times 16$ dipole antennas", SRC, fs=36).next_to(outline, UP, buff=0.18)
        self.at(W("O1", "sixteen") - 0.15, Create(outline), FadeIn(bdg, shift=0.1 * UP), run_time=0.9)

        # stop the waves, then magnify a patch of the main beam and measure one wavelength inside it
        self.at(W("O1", "repeat") - 0.5, self.spd.animate.set_value(0.0), run_time=0.8)
        H, Wd = f16.amp.shape; width_u = 8.0 * Wd / H
        xc_u = 5.0
        col = int(round((Wd - 1) / 2 + xc_u / width_u * (Wd - 1))); row = (H - 1) // 2; hw = 2 * PPW
        sl = (slice(row - hw, row + hw + 1), slice(col - hw, col + hw + 1))
        vin = np.clip(f16.amp[sl] * np.cos(f16.phase0[sl] + ph.get_value()), -1, 1)
        inset = ImageMobject(np.dstack([LUT[((vin + 1) * 0.5 * (len(LUT) - 1)).astype(np.int32)], f16.alpha[sl]]))
        inset.set_resampling_algorithm(RESAMPLING_ALGORITHMS["linear"])
        isz = 2.4; inset.height = isz; inset.move_to([4.75, 2.15, 0])
        ifr = Square(side_length=isz).set_stroke(WHITE, 3).move_to(inset)
        call = Square(side_length=4 * lam_u).set_stroke(WHITE, 2.5).move_to([xc_u, 0, 0])
        links = VGroup(Line(call.get_corner(UL), ifr.get_corner(DL)), Line(call.get_corner(UR), ifr.get_corner(DR))).set_stroke(WHITE, 1.5, 0.7)
        crow = vin[hw]; il = inset.get_left()[0]
        pk = [i for i in range(1, 2 * hw) if crow[i] >= crow[i - 1] and crow[i] >= crow[i + 1] and crow[i] > 0.3]
        pk = sorted(pk, key=lambda i: abs(i - hw))[:2] if len(pk) >= 2 else [hw - PPW // 2, hw + PPW // 2]
        xa, xb = sorted(il + i / (2 * hw) * isz for i in pk)
        cm = VGroup(*[Line([x, inset.get_bottom()[1] + 0.12, 0], [x, inset.get_top()[1] - 0.6, 0]).set_stroke(WHITE, 2.5, 0.9) for x in (xa, xb)])
        br = lam_bracket(xa, xb, inset.get_top()[1] - 0.48, r"$\lambda$", 44)
        brb = VGroup(SurroundingRectangle(br, buff=0.07, corner_radius=0.06).set_stroke(width=0).set_fill(BG, 0.75), br)
        self.at(W("O1", "once") - 0.15, Create(call), Create(links), FadeIn(inset), Create(ifr), run_time=0.6)
        self.at(W("O1", "wavelength") - 0.1, Create(cm), FadeIn(brb), run_time=0.6)
        self.at(W("O1", "spreads") - 0.1, self.spd.animate.set_value(WAVE), FadeOut(Group(inset, ifr, call, links, cm, brb)), run_time=1.0)

        # ---------------- O2: the paper and the two training times
        title = VGroup(T(r"PE-EK-PINN: Physics Embedding with Evolving Kernel", 40),
                       T(r"for Scalable Physics-Informed Neural Networks", 40)).arrange(DOWN, buff=0.14)
        auth = VGroup(T(r"Huiwen Zhang, Feng Ye, Chu Ma", 36, DIM),
                      T(r"University of Wisconsin--Madison $\cdot$ arXiv:2609.38023 (2026)", 34, DIM)).arrange(DOWN, buff=0.1)
        card = VGroup(title, auth).arrange(DOWN, buff=0.3).move_to([0, 2.45, 0])
        self.at(W("O2", "paper") - 0.2, L.a.animate.set_value(0.2), FadeOut(nt), FadeOut(bdg), FadeOut(outline),
                glyphs.animate.set_opacity(0.0), FadeIn(title, shift=0.12 * DOWN), run_time=1.0)
        self.at(W("O2", "madison") - 0.1, FadeIn(auth, shift=0.1 * DOWN), run_time=0.8)

        x_bar, max_w = -1.9, 8.2
        y_new, y_old = 0.05, -1.25
        w_new = max_w * 2.176 / 71.4
        bar_new = Rectangle(width=w_new, height=0.62).set_stroke(width=0).set_fill(NEW, 1).move_to([x_bar + w_new / 2, y_new, 0])
        lab_new = T(r"PE-EK-PINN (this paper)", 36, NEW).next_to([x_bar, y_new, 0], LEFT, buff=0.25)
        val_new = T(r"2 h 11 min", 38).next_to(bar_new, RIGHT, buff=0.18)
        self.at(W("O2", "two") - 0.15, FadeIn(lab_new, shift=0.1 * RIGHT), GrowFromEdge(bar_new, LEFT), FadeIn(val_new), run_time=0.8)

        bar_old_fill = Rectangle(width=max_w, height=0.62).set_stroke(width=0).set_fill(OLD, 0.35).move_to([x_bar + max_w / 2, y_old, 0])
        bar_old_edge = DashedVMobject(Rectangle(width=max_w, height=0.62).set_stroke(OLD, 3), num_dashes=70).move_to(bar_old_fill)
        bar_old = VGroup(bar_old_fill, bar_old_edge)
        lab_old = T(r"PE-PINN (earlier method)", 36, OLD).next_to([x_bar, y_old, 0], LEFT, buff=0.25)
        val_old = T(r"$\approx 71$ h, estimated", 38).move_to(bar_old_fill.get_right() + LEFT * 1.9)
        self.at(W("O2", "previous") - 0.2, FadeIn(lab_old, shift=0.1 * RIGHT), run_time=0.6)
        self.at(W("O2", "about") - 0.25, GrowFromEdge(bar_old, LEFT), run_time=1.5, rate_func=rush_from)
        self.at(W("O2", "days") - 0.2, FadeIn(val_old), run_time=0.6)
        self.o2 = VGroup(title, auth, bar_new, lab_new, val_new, bar_old, lab_old, val_old)
        self.L16, self.glyphs16, self.grad = L, glyphs, grad

    # ============================================================== O3, title, O4
    def teaser_and_title(self):
        ph = self.ph

        span = 14.0
        side = 2.0
        lamu = side / span
        Ed = crop(load_field("dipole"), span); Ea = crop(load_field("array2"), span); Eb = crop(load_field("array4"), span)
        fd = Field(Ed, px=Ed.shape[1], gamma=0.6, mask=crop_mask(Ed.shape[0], span, "dipole"))
        fa = Field(Ea, px=Ea.shape[1], gamma=0.6, mask=crop_mask(Ea.shape[0], span, "array2"))
        fb = Field(Eb, px=Eb.shape[1], gamma=0.6, mask=crop_mask(Eb.shape[0], span, "array4"))
        xA, xB, xC, yT = -4.6, 0.0, 4.6, 0.55

        def glyph_grid(n, cx):
            return VGroup(*[dipole_glyph(0.3 * lamu).set_stroke(width=3).move_to([cx + (i - (n - 1) / 2) * lamu, yT + (j - (n - 1) / 2) * lamu, 0])
                            for i in range(n) for j in range(n)])

        LA = Live(fd, ph, side, xA, yT); frA = Square(side_length=side).set_stroke(WHITE, 2.5).move_to([xA, yT, 0])
        gA = glyph_grid(1, xA)
        labA = T(r"one dipole", 36).next_to(frA, DOWN, buff=0.22)
        self.add(LA.img)
        self.at(S1("O2") + 0.05, FadeOut(self.o2), self.L16.a.animate.set_value(0.0), FadeOut(self.glyphs16), FadeOut(self.grad),
                LA.a.animate.set_value(1.0), Create(frA), FadeIn(gA), run_time=0.6)
        self.remove(self.L16.img)
        net = network_diagram((2, 4, 4, 2), width=1.5, height=1.1, node_r=0.05).move_to([xA, yT + 1.95, 0])
        self.at(W("O3", "network") - 0.1, FadeIn(net, shift=0.1 * DOWN), run_time=0.7)
        self.at(W("O3", "learned") - 0.1, FadeIn(labA, shift=0.1 * UP), net.edges.animate.set_stroke(NET, 1.6, 0.8), run_time=0.7)
        lk = lock_icon(0.42).move_to(frA.get_corner(UR) + np.array([0.0, 0.0, 0]))
        labA2 = T(r"frozen", 36, FROZEN).move_to(labA)
        self.at(W("O3", "frozen") - 0.15, frA.animate.set_stroke(FROZEN, 4), FadeIn(lk, scale=1.4),
                net.animate.set_stroke(FROZEN), Transform(labA, labA2), run_time=0.8)

        # reused: four copies converge into the real 2 x 2 field
        LB = Live(fa, ph, side, xB, yT); frB = Square(side_length=side).set_stroke(WHITE, 2.5).move_to([xB, yT, 0])
        gB = glyph_grid(2, xB); labB = T(r"$2 \times 2$", 38).next_to(frB, DOWN, buff=0.22)
        snaps = Group(*[LA.snapshot() for _ in range(4)])
        self.add(*snaps)
        targets = [[xB + dx * side / 4, yT + dy * side / 4, 0] for dx in (-1, 1) for dy in (-1, 1)]
        self.add(LB.img)
        self.at(W("O3", "reused") - 0.15,
                *[s.animate.scale(0.5).move_to(tg) for s, tg in zip(snaps, targets)], run_time=0.8)
        self.play(LB.a.animate.set_value(1.0), *[FadeOut(s) for s in snaps], Create(frB), FadeIn(gB), FadeIn(labB), run_time=0.5)
        self.remove(*snaps)

        LC = Live(fb, ph, side, xC, yT); frC = Square(side_length=side).set_stroke(WHITE, 2.5).move_to([xC, yT, 0])
        gC = glyph_grid(4, xC); labC = T(r"$4 \times 4$", 38).next_to(frC, DOWN, buff=0.22)
        lkB = lock_icon(0.42).move_to(frB.get_corner(UR))
        snapsB = Group(*[LB.snapshot() for _ in range(4)])
        self.add(*snapsB)
        targetsC = [[xC + dx * side / 4, yT + dy * side / 4, 0] for dx in (-1, 1) for dy in (-1, 1)]
        self.add(LC.img)
        self.at(W("O3", "something") - 0.3, frB.animate.set_stroke(FROZEN, 4), FadeIn(lkB, scale=1.4),
                *[s.animate.scale(0.5).move_to(tg) for s, tg in zip(snapsB, targetsC)], run_time=0.9)
        self.play(LC.a.animate.set_value(1.0), *[FadeOut(s) for s in snapsB], Create(frC), FadeIn(gC), FadeIn(labC), run_time=0.6)
        self.remove(*snapsB)
        teaser = VGroup(frA, gA, labA, net, lk, frB, gB, labB, lkB, frC, gC, labC)

        # ---------------- title card in the silence after O3
        self.at(S1("O3") + 0.3, FadeOut(teaser), LA.a.animate.set_value(0), LB.a.animate.set_value(0),
                LC.a.animate.set_value(0), run_time=0.6)
        self.remove(LA.img, LB.img, LC.img)
        ttl = T(r"Learning Waves by Reuse", 76)
        sub = T(r"PE-EK-PINN, explained from first principles", 38, DIM).next_to(ttl, DOWN, buff=0.35)
        VGroup(ttl, sub).move_to([0, 0.4, 0])
        self.play(Write(ttl), run_time=1.3)
        self.play(FadeIn(sub, shift=0.1 * UP), run_time=0.7)

        # ---------------- O4: road map, then the first wave field
        ts = 1.7; tx = [-4.2, 0.0, 4.2]; ty = 0.35
        recap = [Live(f, ph, ts, x, ty) for f, x in zip((fd, fa, fb), tx)]
        rframes = VGroup(*[Square(side_length=ts).set_stroke(FROZEN if i < 2 else WHITE, 3).move_to([x, ty, 0]) for i, x in enumerate(tx)])
        rarrows = VGroup(*[Arrow([tx[i] + ts / 2 + 0.1, ty, 0], [tx[i + 1] - ts / 2 - 0.1, ty, 0], buff=0, stroke_width=4,
                                 max_tip_length_to_length_ratio=0.15, color=DIM) for i in range(2)])
        rlabs = VGroup(*[T(s_, 36).next_to(rframes[i], DOWN, buff=0.2) for i, s_ in enumerate(("one dipole", r"$2 \times 2$", r"$4 \times 4$"))])
        for r in recap: self.add(r.img)
        early = lambda t: smooth(min(1.0, t * 2.5))
        late = lambda t: smooth(max(0.0, (t - 0.4) / 0.6))
        self.at(W("O4", "works") - 0.1, ttl.animate.scale(0.6).move_to([0, 3.2, 0]), FadeOut(sub, rate_func=early),
                *[r.a.animate(rate_func=late).set_value(1.0) for r in recap], FadeIn(rframes, rate_func=late),
                FadeIn(rarrows, rate_func=late), FadeIn(rlabs, rate_func=late), run_time=1.2)
        steps = [("waves", WHITE), ("PINNs", NET), ("kernels", KERNEL), ("reuse", FROZEN), ("results", WHITE)]
        items = VGroup(*[T(s, 46, c) for s, c in steps]).arrange(RIGHT, buff=1.0).move_to([0, 0.5, 0])
        arrows = VGroup(*[Arrow(items[i].get_right(), items[i + 1].get_left(), buff=0.15, stroke_width=3,
                                max_tip_length_to_length_ratio=0.3, color=DIM) for i in range(4)])
        self.at(W("O4", "build") - 0.1, LaggedStart(*[FadeIn(m, shift=0.15 * UP) for m in items], lag_ratio=0.3),
                *[r.a.animate.set_value(0.0) for r in recap], FadeOut(rframes), FadeOut(rarrows), FadeOut(rlabs), run_time=1.6)
        self.remove(*[r.img for r in recap])
        self.play(LaggedStart(*[GrowArrow(a) for a in arrows], lag_ratio=0.25), run_time=0.9)

        pf = Field(load_field("point"), px=1041, gamma=0.6, mask=grid_mask("point", 1041))
        self.pf = pf
        LP = Live(pf, ph, 4.0, 0.0, 0.05, span=0.25)
        self.LP = LP
        src = Dot(radius=0.07, color=SRC).move_to([0, 0.05, 0])
        src.add_updater(lambda m: m.move_to([LP.x.get_value(), LP.y.get_value(), 0]))
        self.src = src
        road = VGroup(items, arrows)
        self.add(LP.img)
        self.at(W("O4", "wave") - 0.3, FadeOut(ttl), road.animate.scale(0.78).move_to([0, 3.2, 0]),
                LP.a.animate.set_value(1.0), FadeIn(src), run_time=1.0)
        self.play(*[items[i].animate.set_opacity(0.32) for i in range(1, 5)], arrows.animate.set_opacity(0.32), run_time=0.5)
        eq = M(r"\nabla^2 E + k^2 E = 0", 50).move_to([4.6, 0.05, 0]).set_opacity(0.6)
        self.at(W("O4", "equation") - 0.1, FadeIn(eq), run_time=0.9)
        self.road, self.eq0 = road, eq

    # ============================================================== W1–W4
    def oscillation(self):
        ph, LP, src, pf = self.ph, self.LP, self.src, self.pf
        cx, cy, side = -4.7, 0.45, 4.0
        self.at(S1("O4") + 0.25, FadeOut(self.road), FadeOut(self.eq0),
                LP.x.animate.set_value(cx), LP.y.animate.set_value(cy), LP.h.animate.set_value(side), run_time=1.3)
        lamu = side / 10.0
        Eraw = load_field("point"); c = 520
        probes = []
        for name, r, ang in (("A", 1.4, 30), ("B", 2.7, -25), ("C", 4.3, 205)):
            dx = int(round(r * PPW * np.cos(np.radians(ang)))); dy = int(round(r * PPW * np.sin(np.radians(ang))))
            v = Eraw[c - dy, c + dx]
            probes.append(dict(name=name, pos=np.array([cx + r * lamu * np.cos(np.radians(ang)), cy + r * lamu * np.sin(np.radians(ang)), 0]),
                               amp=abs(v), th=float(np.angle(v))))
        a0 = probes[0]["amp"]
        for p in probes: p["a"] = p["amp"] / a0

        x0, x1, amp_u = -0.85, 6.45, 0.5
        ys = [2.2, 0.75, -0.7]
        CYC = 2.0

        def make_trace(p, yc):
            def draw():
                phi = ph.get_value()
                psi = np.linspace(phi - CYC * TAU, phi, 220)
                xs = np.linspace(x0, x1, 220)
                yv = yc + amp_u * p["a"] * np.cos(p["th"] + psi)
                return VMobject().set_points_as_corners(np.c_[xs, yv, np.zeros_like(xs)]).set_stroke(WHITE, 3)

            def pen():
                val = p["a"] * np.cos(p["th"] + ph.get_value())
                return Dot([x1, yc + amp_u * val, 0], radius=0.07, color=RED_F if val >= 0 else BLUE_F)
            axis = Line([x0, yc, 0], [x1, yc, 0]).set_stroke(DIM, 1.5, 0.7)
            lab = T(p["name"], 36).move_to([x0 - 0.38, yc, 0])
            return VGroup(axis, always_redraw(draw), always_redraw(pen)), lab

        def probe_mark(p):
            d = Dot(p["pos"], radius=0.075, color=WHITE).set_stroke(BLACK, 2)
            lab = backed(T(p["name"], 34), pad=0.05, opacity=0.65).next_to(d, UR, buff=0.04)
            return VGroup(d, lab)

        traces, tlabs, marks = [], [], []
        for p, yc in zip(probes, ys):
            tr, lab = make_trace(p, yc); traces.append(tr); tlabs.append(lab); marks.append(probe_mark(p))
        tlab = note(r"time $\rightarrow$", 34).move_to([5.55, -1.5, 0])

        # W1
        self.at(W("W1", "antenna") - 0.1, Flash(src, color=SRC, line_length=0.18, flash_radius=0.22), run_time=0.8)
        self.at(W("W1", "electric") - 0.1, FadeIn(marks[0], scale=1.3), FadeIn(traces[0]), FadeIn(tlabs[0]), FadeIn(tlab), run_time=0.9)
        self.at(W("W1", "every") - 0.1, LaggedStart(*[AnimationGroup(FadeIn(marks[i], scale=1.3), FadeIn(traces[i]), FadeIn(tlabs[i]))
                                                       for i in (1, 2)], lag_ratio=0.5), run_time=1.4)

        # W2: freeze, mark amplitude and timing
        self.at(W("W2", "how") - 0.6, self.spd.animate.set_value(0.0), run_time=0.7)
        phi = ph.get_value()

        def peak_x(p):
            back = (p["th"] + phi) % TAU
            psi_p = phi - back
            return x0 + (psi_p - (phi - CYC * TAU)) / (CYC * TAU) * (x1 - x0)
        amp_arrows = VGroup()
        for p, yc in zip(probes, ys):
            xp = peak_x(p)
            amp_arrows.add(DoubleArrow([xp, yc, 0], [xp, yc + amp_u * p["a"], 0], buff=0, stroke_width=3, tip_length=0.12,
                                       max_tip_length_to_length_ratio=0.45, color=WHITE))
        strong = backed(T(r"how strongly", 34), opacity=0.8).next_to(amp_arrows[0], RIGHT, buff=0.12).shift(0.15 * UP)
        self.at(W("W2", "strongly") - 0.15, LaggedStart(*[GrowFromCenter(a) for a in amp_arrows], lag_ratio=0.2), FadeIn(strong), run_time=0.9)
        pks = [peak_x(p) for p in probes]
        dash = VGroup(*[DashedLine([xp, yc - 0.55, 0], [xp, yc + 0.6, 0], dash_length=0.08).set_stroke(WHITE, 2, 0.85)
                        for xp, yc in zip(pks, ys)])
        ymid = (ys[0] + ys[1]) / 2
        when_arrow = DoubleArrow([pks[0], ymid, 0], [pks[1], ymid, 0], buff=0, stroke_width=3, tip_length=0.12,
                                 max_tip_length_to_length_ratio=0.3, color=WHITE)
        when = backed(T(r"when", 34), pad=0.06, opacity=0.8).next_to(when_arrow, DOWN, buff=0.06)
        self.at(W("W2", "when") - 0.2, Create(dash), GrowFromCenter(when_arrow), FadeIn(when), run_time=0.9)

        # W3: phasors
        w2 = VGroup(amp_arrows, strong, dash, when_arrow, when)
        self.at(S0("W3") - 0.2, FadeOut(w2), self.spd.animate.set_value(WAVE), run_time=0.8)
        xph, Rmax = -1.95, 0.45
        phasors = []
        for p, yc in zip(probes, ys):
            cc = np.array([xph, yc, 0]); r = Rmax * p["a"]
            circ = Circle(radius=r).set_stroke(DIM, 1.5).move_to(cc)
            reax = Line(cc + LEFT * (Rmax + 0.05), cc + RIGHT * (Rmax + 0.05)).set_stroke(DIM, 1.2, 0.6)

            def arrow(p=p, cc=cc, r=r):
                al = p["th"] + ph.get_value()
                return Arrow(cc, cc + r * np.array([np.cos(al), np.sin(al), 0]), buff=0, stroke_width=4, tip_length=0.12,
                             max_tip_length_to_length_ratio=0.35, color=WHITE)

            def shadow(p=p, cc=cc, r=r):
                al = p["th"] + ph.get_value(); val = np.cos(al)
                tip = cc + r * np.array([np.cos(al), np.sin(al), 0]); base = cc + r * np.array([np.cos(al), 0, 0])
                return VGroup(Line(tip, base).set_stroke(DIM, 1.5, 0.75),
                              Dot(base, radius=0.06, color=RED_F if val >= 0 else BLUE_F))
            phasors.append(VGroup(reax, circ, always_redraw(arrow), always_redraw(shadow)))
        self.at(W("W3", "complex") - 0.15, LaggedStart(*[FadeIn(g) for g in phasors], lag_ratio=0.25), run_time=1.2)
        eqc = M(r"E = E^{\mathrm{re}} + j\,E^{\mathrm{im}}", 46).move_to([2.8, 3.25, 0])
        self.at(W("W3", "each") - 0.1, Write(eqc), run_time=1.0)
        lenlab = T(r"length $=$ size of the swing", 36).move_to([-3.4, -2.08, 0])
        hl = Circle(radius=Rmax * 1.25).set_stroke(WHITE, 3).move_to([xph, ys[0], 0])
        self.at(W("W3", "length") - 0.1, FadeIn(lenlab, shift=0.1 * UP), Create(hl), run_time=0.8)
        self.play(FadeOut(hl), run_time=0.5)

        p0 = probes[0]; cc0 = np.array([xph, ys[0], 0])

        def angle_arc():
            al = (p0["th"] + ph.get_value()) % TAU
            return Arc(radius=0.2, start_angle=0, angle=max(al, 0.01), arc_center=cc0).set_stroke(WHITE, 3)
        arc = always_redraw(angle_arc)
        anglab = T(r"angle $=$ timing", 36).move_to([3.0, -2.08, 0])
        self.at(W("W3", "angle") - 0.1, FadeIn(arc), FadeIn(anglab, shift=0.1 * UP), run_time=0.8)

        # W4: zoom out to the whole field
        w13 = Group(*traces, *tlabs, *marks, tlab, *phasors, eqc, lenlab, anglab, arc)
        self.at(W("W4", "pictures") - 0.1, FadeOut(w13), run_time=0.8)
        self.play(LP.x.animate.set_value(0.0), LP.y.animate.set_value(0.55), LP.h.animate.set_value(5.6),
                  LP.span.animate.set_value(1.0), run_time=2.2, rate_func=smooth)
        sw_r = VGroup(Square(0.42).set_stroke(width=0).set_fill(RED_F, 1), T(r"positive", 38)).arrange(RIGHT, buff=0.25)
        sw_b = VGroup(Square(0.42).set_stroke(width=0).set_fill(BLUE_F, 1), T(r"negative", 38)).arrange(RIGHT, buff=0.25)
        sw_r.move_to([4.75, 1.1, 0]).align_to([3.4, 0, 0], LEFT)
        sw_b.move_to([4.75, 0.2, 0]).align_to([3.4, 0, 0], LEFT)
        self.at(W("W4", "red") - 0.1, FadeIn(sw_r, shift=0.1 * LEFT), run_time=0.6)
        self.at(W("W4", "blue") - 0.1, FadeIn(sw_b, shift=0.1 * LEFT), run_time=0.6)
        self.at(W("W4", "time") - 0.1, self.spd.animate.set_value(WAVE * 3.2), run_time=1.0)
        outw = T(r"outward $\rightarrow$", 38, DIM).move_to([4.6, -0.8, 0]).align_to([3.4, 0, 0], LEFT)
        self.at(W("W4", "slides") - 0.1, FadeIn(outw, shift=0.2 * RIGHT), run_time=0.7)
        self.at(W("W4", "source") - 0.1, self.spd.animate.set_value(WAVE), run_time=1.2)
        self.legend = VGroup(sw_r, sw_b, outw)

    # ============================================================== W5–W9 (first half)
    def helmholtz(self):
        LP = self.LP
        self.at(W("W5", "arbitrary") - 0.2, FadeOut(self.legend), LP.x.animate.set_value(-3.9), LP.y.animate.set_value(0.5),
                LP.h.animate.set_value(4.6), run_time=1.2)
        rx = 2.7
        cond = T(r"in a uniform medium, away from the sources", 36, DIM).move_to([rx, -0.55, 0])
        self.at(W("W5", "uniform") - 0.1, FadeIn(cond, shift=0.1 * UP), run_time=0.8)
        laws = T(r"the laws of electromagnetism", 44).move_to([rx, 0.85, 0])
        self.at(W("W5", "laws") - 0.1, FadeIn(laws, shift=0.1 * UP), run_time=0.8)
        heq = MathTex(r"\nabla^2 E", r"+", r"k^2 E", r"=", r"0", font_size=78).move_to([rx, 0.85, 0])
        htitle = T(r"the Helmholtz equation", 46).move_to([rx, 2.25, 0])
        self.at(W("W5", "helmholtz") - 0.25, ReplacementTransform(laws, heq), FadeIn(htitle, shift=0.1 * DOWN), run_time=1.1)

        # W6: the Laplacian as "neighbour average minus value"
        box = SurroundingRectangle(heq[0], buff=0.1, corner_radius=0.06).set_stroke(WHITE, 2.5)
        lap = T(r"Laplacian", 38).next_to(box, DOWN, buff=0.2)
        self.at(W("W6", "laplacian") - 0.1, Create(box), FadeIn(lap), FadeOut(cond), run_time=0.8)
        eq_top = MathTex(r"\nabla^2 E", r"+", r"k^2 E", r"=", r"0", font_size=52).move_to([0, 3.15, 0])
        y0, xl, xr = 0.25, -5.6, 5.6
        axis = Line([xl, y0, 0], [xr, y0, 0]).set_stroke(DIM, 2)
        A = 1.25

        def g6(x): return A * np.sin(0.75 * x + 0.6)

        def graph(fn, color=WHITE, width=4):
            xs = np.linspace(xl, xr, 400)
            return VMobject().set_points_smoothly(np.c_[xs, y0 + fn(xs), np.zeros_like(xs)]).set_stroke(color, width)
        curve = graph(g6)
        box_top = SurroundingRectangle(eq_top[0], buff=0.08, corner_radius=0.05).set_stroke(WHITE, 2.5)
        self.play(LP.a.animate.set_value(0.0), FadeOut(self.src), FadeOut(htitle), FadeOut(lap),
                  ReplacementTransform(heq, eq_top), ReplacementTransform(box, box_top), Create(axis), Create(curve), run_time=1.0)
        self.remove(LP.img)
        x0 = (np.pi / 2 - 0.6) / 0.75; h = 1.6
        P = Dot([x0, y0 + g6(x0), 0], radius=0.09, color=WHITE)
        Plab = T(r"value", 34).next_to(P, UP, buff=0.15)
        self.at(W("W6", "value") - 0.1, FadeIn(P, scale=1.5), FadeIn(Plab), run_time=0.6)
        nb = VGroup(*[Dot([x, y0 + g6(x), 0], radius=0.08, color=DIM) for x in (x0 - h, x0 + h)])
        chord = DashedLine(nb[0].get_center(), nb[1].get_center(), dash_length=0.1).set_stroke(DIM, 2.5)
        mid = (nb[0].get_center() + nb[1].get_center()) / 2
        midd = Circle(radius=0.09).set_stroke(WHITE, 3).move_to(mid)
        avtxt = T(r"average of neighbours", 34).move_to([x0, y0 - 0.5, 0])
        avlab = VGroup(avtxt, Line(avtxt.get_top() + UP * 0.06, mid + DOWN * 0.12).set_stroke(DIM, 2))
        self.at(W("W6", "average") - 0.1, FadeIn(nb), Create(chord), FadeIn(midd), FadeIn(avlab, shift=0.1 * UP), run_time=0.9)
        gap = DoubleArrow(mid + UP * 0.02, P.get_center() + DOWN * 0.03, buff=0, stroke_width=4, tip_length=0.12,
                          max_tip_length_to_length_ratio=0.4, color=WHITE)
        gtxt = backed(M(r"\propto \nabla^2 E", 42), pad=0.08, opacity=0.85).move_to([x0 + 2.2, y0 + 1.75, 0])
        gaplab = VGroup(Line(gtxt.get_left() + LEFT * 0.04, gap.get_center() + RIGHT * 0.08).set_stroke(DIM, 2), gtxt)
        self.at(W("W6", "curving") - 0.15, GrowFromCenter(gap), FadeIn(gaplab), run_time=0.8)
        w6 = VGroup(P, Plab, nb, chord, midd, avlab, gap, gaplab)

        # W7: curvature always pulls toward zero → sine waves
        ktr = ValueTracker(1.2)

        def gk(x): return A * np.sin(ktr.get_value() * x)
        sine = graph(lambda x: A * np.sin(1.2 * x))
        self.at(W("W7", "curvature") - 0.15, FadeOut(w6), FadeOut(box_top), Transform(curve, sine), run_time=1.2)
        arrows = VGroup()
        for x in np.arange(-5.25, 5.3, 0.5):
            yv = A * np.sin(1.2 * x)
            if abs(yv) < 0.25: continue
            arrows.add(Arrow([x, y0 + yv, 0], [x, y0 + yv * 0.45, 0], buff=0, stroke_width=3, tip_length=0.11,
                             max_tip_length_to_length_ratio=0.4, color=WHITE))
        self.at(W("W7", "toward") - 0.25, LaggedStart(*[GrowArrow(a) for a in arrows], lag_ratio=0.04), run_time=1.2)
        self.at(W("W7", "proportion") - 0.05, LaggedStart(*[Indicate(a, scale_factor=1.15, color=WHITE) for a in arrows], lag_ratio=0.03), run_time=1.4)
        eq1d = MathTex(r"\frac{d^2 E}{dx^2}", r"=", r"-k^2 E", font_size=52).move_to([0, 3.0, 0])
        self.at(W("W7", "one") - 0.1, ReplacementTransform(eq_top, eq1d), run_time=1.0)
        sinlab = backed(M(r"E = \sin(kx)", 44), opacity=0.85).move_to([4.2, 1.95, 0])
        self.at(W("W7", "sine") - 0.15, FadeIn(sinlab, shift=0.1 * UP), run_time=0.7)

        # W8: k sets the wavelength
        live = always_redraw(lambda: graph(gk))
        self.remove(curve); self.add(live)

        off = ValueTracker(0.0)

        def bracket():
            k = ktr.get_value(); xa = -1.5 * np.pi / k + off.get_value(); xb = xa + 2 * np.pi / k
            yb = y0 + A + 0.35
            da, db = (np.array([x, y0 + gk(x), 0]) for x in (xa, xb))
            return VGroup(lam_bracket(xa, xb, yb, r"$\lambda$", 44),
                          Line(da, [xa, yb, 0]).set_stroke(DIM, 1.5, 0.7), Line(db, [xb, yb, 0]).set_stroke(DIM, 1.5, 0.7),
                          Dot(da, radius=0.08, color=WHITE), Dot(db, radius=0.08, color=WHITE))
        brk = always_redraw(bracket)
        kbox = SurroundingRectangle(eq1d[2], buff=0.08, corner_radius=0.05).set_stroke(WHITE, 2.5)
        self.at(W("W8", "k") - 0.15, FadeOut(arrows), FadeOut(sinlab), Create(kbox), FadeIn(brk), run_time=0.7)
        self.at(W("W8", "tightly") - 0.1, ktr.animate.set_value(2.3), run_time=1.3)
        self.play(ktr.animate.set_value(0.9), run_time=1.6)
        self.play(ktr.animate.set_value(1.2), FadeOut(kbox), run_time=1.0)
        keq = MathTex(r"k = \frac{2\pi}{\lambda} = \frac{2\pi f}{c}", font_size=46).move_to([4.6, 2.45, 0])
        self.at(W("W8", "frequency") - 0.1, Write(keq), run_time=1.1)
        self.at(W("W8", "statement") - 0.1, Indicate(eq1d, scale_factor=1.08, color=WHITE), run_time=1.0)
        self.at(W("W8", "particular") - 0.2, off.animate.set_value(np.pi / 1.2), run_time=1.5)
        self.play(off.animate.set_value(0.0), run_time=1.5)

        # W9: the paper's numbers
        self.at(S0("W9") - 0.1, FadeOut(eq1d), FadeOut(keq), run_time=0.7)
        ftxt = T(r"$f = 2.4$ GHz (Wi-Fi)", 44).move_to([-3.4, 3.0, 0])
        ltxt = T(r"$\lambda = c/f \approx 12.5$ cm", 44).move_to([3.4, 3.0, 0])
        self.at(W("W9", "wi-fi") - 0.1, FadeIn(ftxt, shift=0.1 * DOWN), run_time=0.7)

        xa, xb = -1.5 * np.pi / 1.2, 0.5 * np.pi / 1.2
        L = xb - xa; yr = -1.45
        ruler = VGroup(Rectangle(width=L, height=0.32).set_stroke(DIM, 2).set_fill("#2A2A2A", 1).move_to([(xa + xb) / 2, yr, 0]))
        for cm in range(13):
            x = xa + L * cm / 12.5; tl = 0.16 if cm % 5 == 0 else 0.09
            ruler.add(Line([x, yr + 0.16, 0], [x, yr + 0.16 - tl, 0]).set_stroke(WHITE, 2))
        ruler.add(Line([xb, yr + 0.16, 0], [xb, yr + 0.0, 0]).set_stroke(WHITE, 2))
        rl = VGroup(*[T(s, 34).next_to([xa + L * v / 12.5, yr - 0.16, 0], DOWN, buff=0.08) for s, v in (("0", 0), ("5", 5), ("10", 10))],
                    T(r"12.5 cm", 34).next_to([xb, yr - 0.16, 0], DOWN, buff=0.08).shift(0.35 * RIGHT))
        guides = VGroup(*[DashedLine([x, yr + 0.16, 0], [x, y0 + A + 0.2, 0], dash_length=0.08).set_stroke(DIM, 1.5, 0.8) for x in (xa, xb)])
        self.at(W("W9", "ripple") - 0.15, FadeIn(ltxt, shift=0.1 * DOWN), FadeIn(ruler, shift=0.1 * UP), FadeIn(rl), Create(guides), run_time=0.9)
        self.at(W("W9", "pen") - 0.2, Indicate(rl[-1], scale_factor=1.15, color=WHITE), run_time=0.55)
        self.w9 = VGroup(axis, live, brk, ftxt, ltxt, ruler, rl, guides)

    # ============================================================== W9 (second half) – W11
    def domain(self):
        ph = self.ph
        fw = Field(load_field("point_wide"), px=1849, gamma=0.6, mask=grid_mask("point_wide", 1849, wide=True))
        side = 5.6; cy = 0.55
        LW = Live(fw, ph, side, 0.0, cy)
        sq = Square(side_length=side).set_stroke(WHITE, 3).move_to([0, cy, 0])
        self.add(LW.img)
        self.at(W("W9", "square") - 0.25, FadeOut(self.w9), LW.a.animate.set_value(1.0), Create(sq), run_time=0.9)
        br = Brace(sq, RIGHT, buff=0.12, color=WHITE)
        brl = backed(T(r"$40\lambda \approx 5$ m", 42), opacity=0.8).next_to(br, RIGHT, buff=0.12)
        self.at(W("W9", "forty") - 0.15, GrowFromCenter(br), FadeIn(brl), run_time=0.8)

        # W10: the computer keeps only the square; its edge must absorb
        wide_w = side * 1849 / 1041
        ov_w = (wide_w - side) / 2 + 0.02
        dimmer = ValueTracker(0.0)
        ovl = Rectangle(width=ov_w, height=side + 0.02).set_stroke(width=0).set_fill(BLACK, 0).move_to([-(side / 2 + ov_w / 2), cy, 0])
        ovr = Rectangle(width=ov_w, height=side + 0.02).set_stroke(width=0).set_fill(BLACK, 0).move_to([(side / 2 + ov_w / 2), cy, 0])
        ovl.add_updater(lambda m: m.set_fill(BLACK, dimmer.get_value())); ovr.add_updater(lambda m: m.set_fill(BLACK, dimmer.get_value()))
        self.add(ovl, ovr)
        self.at(W("W10", "computer") - 0.1, FadeOut(br), FadeOut(brl), sq.animate.set_stroke(WHITE, 5), run_time=0.8)
        self.at(W("W10", "while") - 0.1, self.spd.animate.set_value(WAVE * 2.2), run_time=0.8)
        self.at(W("W10", "indefinitely") - 0.2, dimmer.animate.set_value(0.86), self.spd.animate.set_value(WAVE), run_time=1.4)
        arrows = VGroup()
        for a in np.radians(np.arange(0, 360, 30) + 15):
            d = np.array([np.cos(a), np.sin(a), 0]); p = np.array([0, cy, 0]) + d * (side / 2) / max(abs(d[0]), abs(d[1]))
            arrows.add(Arrow(p - d * 0.05, p + d * 0.42, buff=0, stroke_width=4, tip_length=0.14,
                             max_tip_length_to_length_ratio=0.4, color=BC))
        self.at(W("W10", "edge") - 0.15, sq.animate.set_stroke(BC, 6), run_time=0.7)
        bclab = VGroup(T(r"absorbing", 38, BC), T(r"boundary condition", 38, BC)).arrange(DOWN, buff=0.08)
        bceq = M(r"\frac{\partial E}{\partial r} + jkE = 0", 46, BC)
        bc = VGroup(bclab, bceq).arrange(DOWN, buff=0.35).move_to([4.95, 0.75, 0])
        bcb = bc
        self.at(W("W10", "absorbing") - 0.1, FadeIn(bclab, shift=0.1 * LEFT), run_time=0.7)
        self.at(W("W10", "requiring") - 0.1, Write(bceq), run_time=1.0)
        self.at(W("W10", "outward") - 0.5, LaggedStart(*[GrowArrow(a) for a in arrows], lag_ratio=0.06), run_time=1.1)

        # W11: absorbing vs reflecting edges, side by side
        hP = 4.5; yP = 0.35
        LA = Live(self.pf, ph, hP, -3.45, yP)
        fb = Field(load_field("box"), px=1041, gamma=0.6, mask=grid_mask("point", 1041))
        LB = Live(fb, ph, hP, 3.45, yP)
        frA = Square(side_length=hP).set_stroke(BC, 5).move_to([-3.45, yP, 0])
        frB = Square(side_length=hP).set_stroke(WHITE, 5).move_to([3.45, yP, 0])
        labA = T(r"absorbing edge", 40, BC).next_to(frA, UP, buff=0.18)
        labB = T(r"reflecting edge", 40).next_to(frB, UP, buff=0.18)
        srcA = Dot([-3.45, yP, 0], radius=0.06, color=SRC); srcB = Dot([3.45, yP, 0], radius=0.06, color=SRC)
        self.add(LA.img)
        self.at(S1("W10") + 0.05, FadeOut(bcb), FadeOut(arrows), FadeOut(sq), LW.a.animate.set_value(0.0), dimmer.animate.set_value(0.0),
                LA.a.animate.set_value(1.0), Create(frA), FadeIn(labA), FadeIn(srcA), run_time=0.6)
        self.remove(LW.img, ovl, ovr)
        self.add(LB.img)
        self.at(W("W11", "reflect") - 0.2, LB.a.animate.set_value(1.0), Create(frB), FadeIn(labB), FadeIn(srcB), run_time=0.9)
        self.at(W("W11", "echoes") - 0.2, Indicate(labB, color=WHITE, scale_factor=1.08), run_time=0.9)
        self.until(S1("W11") + 0.08)
        self.play(LA.a.animate.set_value(0.0), LB.a.animate.set_value(0.0), FadeOut(VGroup(frA, frB, labA, labB, srcA, srcB)), run_time=0.4)
        self.clear()
