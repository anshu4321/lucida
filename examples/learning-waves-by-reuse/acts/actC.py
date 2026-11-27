"""Act C: the kernel bottleneck and evolving kernels (lines B1-B5, K1-K12). Global window ACTS["C"].

    ./render.sh C -q      # 480p15 preview → build/actC_preview.mp4
    ./render.sh C         # 1080p60       → build/actC.mp4

Fields are the exact ones from data/*.npy (computed from the paper's formulas). Numbers are from FACTS.md
(Table 3: PE-PINN 2x2 8 kernels 1:07:48, 4x4 32 kernels 4:27:47; extrapolated 17.9 h and 71.4 h, always "estimated").
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kit import *  # noqa: E402,F403

PPW = META["ppw"]; NPX = META["n"]; CPX = (NPX - 1) // 2
WAVE = 2 * PI * 0.35                       # rad/s: the waves drift outward
_F = {}


def F(name):
    if name not in _F: _F[name] = load_field(name)
    return _F[name]


def crop(name, half, shift=(0.0, 0.0)):
    """The field in a window of +-half wavelengths, with the field translated by `shift` (wavelengths): E(x - shift)."""
    E = F(name); h = int(round(half * PPW))
    sx, sy = int(round(shift[0] * PPW)), int(round(shift[1] * PPW))
    r0, c0 = CPX + sy - h, CPX - sx - h
    return E[r0:r0 + 2 * h + 1, c0:c0 + 2 * h + 1]


def crop_mask(half, centers=(), r=0.5, square=None):
    h = int(round(half * PPW)); ax = (np.arange(2 * h + 1) - h) / PPW
    X, Y = np.meshgrid(ax, -ax); m = np.zeros(X.shape, bool)
    for cx, cy in centers: m |= np.hypot(X - cx, Y - cy) < r
    if square is not None: m |= (np.abs(X) < square) & (np.abs(Y) < square)
    return m


def _out_rf(t): return smooth(min(1.0, t / 0.6))
def _in_rf(t): return smooth(min(1.0, max(0.0, (t - 0.4) / 0.6)))


def xfade(outgoing, incoming):
    """One cross-dissolve: the old picture goes over the first 60 % of the play, the new one arrives over the last 60 %,
    so the frame is never black and never a long double exposure."""
    return [FadeOut(m, rate_func=_out_rf) for m in outgoing] + [FadeIn(m, rate_func=_in_rf) for m in incoming]


class CField(Field):
    """Field whose masked pixels are also black in RGB, so a fade never flashes the hidden source region."""
    def rgba(self, phase=0.0, fade=1.0):
        a = super().rgba(phase, fade); a[self.alpha == 0, :3] = 0
        return a


def make_tile(E, size, mask=None, frame=KERNEL, live=True, gamma=0.6, scale=None, stroke=3):
    px = min(E.shape[1], int(size * 135))
    f = CField(E, px=px, gamma=gamma, mask=mask, scale=scale)
    ph = ValueTracker(0.0)
    img = live_field(f, ph, height=size, speed=WAVE if live else None)
    fr = Square(side_length=size).set_stroke(frame or WHITE, stroke, 1 if frame else 0)
    g = Group(img, fr); g.img, g.frame, g.field, g.phase, g.size = img, fr, f, ph, size
    return g


def full_tile(name, size, frame=WHITE, half=None):
    n = int(name[5:])
    # wider windows for the big arrays, so the beam around the masked array region stays the subject (16x16: full 40 lambda)
    half = half or {2: 12.0, 4: 12.0, 8: 16.0, 16: 20.0}[n]
    return make_tile(crop(name, half), size, crop_mask(half, square=n / 2), frame=frame)


def snapshot(tile, size=None):
    """A static copy of a live tile (image + frame) at its current phase."""
    img = ImageMobject(tile.field.rgba(tile.phase.get_value()))
    img.set_resampling_algorithm(RESAMPLING_ALGORITHMS["linear"])
    img.height = size or tile.size
    fr = Square(side_length=img.height).set_stroke(tile.frame.get_stroke_color(), 2.5)
    g = Group(img, fr).move_to(tile.get_center()); g.img, g.frame = img, fr
    return g


def lock_on(frame, h=0.34):
    L = lock_icon(h)
    bg = RoundedRectangle(corner_radius=0.06, width=h * 1.3, height=h * 1.45).set_stroke(width=0).set_fill(BG, 0.9)
    L.move_to(bg)
    g = VGroup(bg, L)
    g.move_to(frame.get_corner(UR) + np.array([-h * 0.8, -h * 0.85, 0]))
    return g


def block(level, s, gs):
    """Dipole lattice of 2^level per side, spacing s, built recursively from four copies of the level below
    (quadrant order TL, TR, BL, BR), plus this level's outline. Identical structure at every scale, so Transform
    maps glyph to glyph."""
    if level == 0:
        g = dipole_glyph(gs)
        for ln in g: ln.set_stroke(width=max(1.6, 9 * gs))
        return VGroup(g)
    q = 2 ** (level - 2) * s if level >= 2 else 0.5 * s
    quads = [block(level - 1, s, gs).shift([dx * q, dy * q, 0]) for dx, dy in ((-1, 1), (1, 1), (-1, -1), (1, -1))]
    side = 2 ** level * s
    out = Square(side_length=side * 0.97).set_stroke(SRC, 0.6 + 0.3 * level, 0.18 + 0.08 * level)
    return VGroup(*quads, out)


def leaves(g, out=None):
    """All dipole glyphs (level-0 VGroups) in a block, in order."""
    out = [] if out is None else out
    if len(g) == 1 and isinstance(g[0], VGroup) and len(g[0]) == 2 and isinstance(g[0][0], Line):
        out.append(g[0]); return out
    for sub in g:
        if isinstance(sub, VGroup) and not isinstance(sub, Square): leaves(sub, out)
    return out


def hbar(x0, y, w, color, h=0.46, dashed=False):
    r = Rectangle(width=max(w, 0.02), height=h).move_to([x0 + max(w, 0.02) / 2, y, 0])
    if dashed:
        r.set_stroke(width=0).set_fill(color, 0.18)
        return VGroup(r, DashedVMobject(Rectangle(width=max(w, 0.02), height=h).move_to(r), num_dashes=40).set_stroke(color, 2.5))
    return VGroup(r.set_stroke(width=0).set_fill(color, 0.9))


class ActC(ActScene):
    ACT = "C"

    def build(self):
        self.bottleneck()
        self.evolve()
        self.cascade()

    # =========================================================================================== B1 - B5
    def bottleneck(self):
        # ---------------- B1: PE-PINN, one branch per kernel, and each branch costs compute
        net = network_diagram((2, 5, 5, 5), width=2.3, height=2.1).move_to([-4.75, 0.55, 0])
        netlab = note("PE-PINN", 36).next_to(net, DOWN, buff=0.35)
        out_pt = np.array([-3.45, 0.55, 0])
        sig = VGroup(Circle(radius=0.34).set_stroke(WHITE, 2.5), M(r"\Sigma", 40)).move_to([1.05, 0.55, 0])
        ehat = M(r"\hat E(\mathbf{x})", 44).move_to([2.6, 0.55, 0])
        sig_arrow = Arrow(sig.get_right(), ehat.get_left(), buff=0.12, stroke_width=3, max_tip_length_to_length_ratio=0.25, color=WHITE)

        def branch(y, i):
            a = badge(rf"$A_{i}$", ENVELOPE, fs=38).move_to([-2.15, y, 0])
            x = M(r"\times", 36).move_to([-1.42, y, 0])
            p = badge(rf"$\Psi_{i}$", KERNEL, fs=38).move_to([-0.7, y, 0])
            l0 = Line(out_pt, a.get_left()).set_stroke(DIM, 1.8)
            l1 = Line(p.get_right(), sig[0].point_at_angle(PI - 0.35 * np.sign(y - 0.55))).set_stroke(DIM, 1.8)
            g = VGroup(l0, a, x, p, l1); g.a, g.p = a, p
            return g

        rows = VGroup(branch(1.35, 1), branch(-0.25, 2))
        meter_lab = T("cost per step", 36, LOSS).move_to([5.25, 2.35, 0])
        sq = lambda k: Square(0.34).set_stroke(width=0).set_fill(LOSS, 0.85).move_to([5.25, -1.6 + 0.42 * k, 0])
        cost = VGroup(sq(0), sq(1))

        # the whole PE-PINN structure is built in the silence before B1, so the act opens on a full picture
        self.at(self.T0 + 0.05, FadeIn(net), FadeIn(netlab), LaggedStart(*[Create(r[0]) for r in rows], *[FadeIn(VGroup(*r[1:])) for r in rows],
                FadeIn(sig), GrowArrow(sig_arrow), FadeIn(ehat), lag_ratio=0.1), run_time=1.0)
        self.at(W("B1", "success"), Indicate(ehat, color=WHITE, scale_factor=1.12), run_time=0.8)
        hl = SurroundingRectangle(VGroup(rows[0][1], rows[0][3]), buff=0.12, corner_radius=0.12).set_stroke(KERNEL, 2.5)
        self.at(W("B1", "every"), Create(hl), run_time=0.6)
        self.at(W("B1", "envelope"), *[Indicate(r.a, color=ENVELOPE, scale_factor=1.15) for r in rows], run_time=0.7)
        self.at(W("B1", "share"), FadeIn(meter_lab), LaggedStart(*[GrowFromEdge(c, DOWN) for c in cost], lag_ratio=0.3), run_time=0.8)
        extra = VGroup(*[VGroup(Line(out_pt, [-1.45, y, 0]).set_stroke(DIM, 1.4, 0.7), Dot([-1.45, y, 0], radius=0.075, color=KERNEL),
                                Dot([-2.15, y, 0], radius=0.075, color=ENVELOPE),
                                Line([-1.45, y, 0], sig[0].get_center()).set_stroke(DIM, 1.4, 0.7).scale(0.93, about_point=[-1.45, y, 0]))
                         for y in (2.2, 1.85, 0.75, 0.35, -0.85, -1.2)])
        more = VGroup(*[sq(k) for k in range(2, 8)])
        self.at(W("B1", "rarely"), FadeOut(hl), LaggedStart(*[Create(e) for e in extra], lag_ratio=0.12),
                LaggedStart(*[GrowFromEdge(c, DOWN) for c in more], lag_ratio=0.12), run_time=1.2)
        # ---------------- B2: arrays are hierarchies; N = 4^l. Opens on the whole 16x16 array (the hardware) with the
        # l/N table already up, then pulls back to one dipole and rebuilds the hierarchy level by level.
        C = np.array([-2.4, 0.55, 0])
        S = {0: 1.6, 1: 1.6, 2: 1.0, 3: 0.52, 4: 0.27}
        full = block(4, S[4], 0.36 * S[4]).move_to(C)
        hdr = VGroup(M(r"\ell", 44, DIM).move_to([3.1, 2.6, 0]), T("dipoles $N$", 40, DIM).move_to([5.25, 2.6, 0]))
        rowsN = VGroup()
        for k, n in enumerate((1, 4, 16, 64, 256)):
            y = 1.9 - 0.62 * k
            rowsN.add(VGroup(M(str(k), 44).move_to([3.1, y, 0]), M(str(n), 44, SRC).move_to([5.25, y, 0])))
        law = M(r"N = 4^{\ell}", 56).move_to([4.2, -1.45, 0])
        for k in range(4): rowsN[k].set_opacity(0.3)
        law.set_opacity(0.3)
        self.at(S1("B1") + 0.08, *xfade([VGroup(net, netlab, rows, sig, sig_arrow, ehat, meter_lab, cost, extra, more)],
                                        [full, hdr, rowsN, law]), run_time=0.6)

        def outlines(g, lev, out):
            if lev == 0: return out
            out.setdefault(lev, []).append(g[4])
            for q_ in g[:4]: outlines(q_, lev - 1, out)
            return out
        ol = outlines(full, 4, {})
        flash = [AnimationGroup(*[ShowPassingFlash(o.copy().set_stroke(SRC, 4.5, 1), time_width=0.6) for o in ol[lev]])
                 for lev in (4, 3, 2, 1)]
        self.at(W("B2", "built"), LaggedStart(*flash, lag_ratio=0.35), run_time=1.5)
        cur = block(0, S[0], 0.85).move_to(C)
        one = note("one dipole", 36, SRC).next_to(cur, DOWN, buff=0.35)
        self.at(W("B2", "four") - 0.72, ReplacementTransform(full, cur), FadeIn(one), rowsN[4].animate.set_opacity(0.3),
                rowsN[0].animate.set_opacity(1), run_time=0.65)
        cues = [W("B2", "four"), W("B2", "four", 1), W("B2", "count"), W("B2", "four", 2) - 0.25]
        for lv in range(1, 5):
            new = block(lv, S[lv], 0.36 * S[lv]).move_to(C)
            anims = [ReplacementTransform(cur, new[0])] + [TransformFromCopy(cur, new[k]) for k in (1, 2, 3)] + [Create(new[4])]
            extra_anims = [FadeOut(one)] if lv == 1 else []
            self.at(cues[lv - 1], *anims, *extra_anims, rowsN[lv].animate.set_opacity(1), run_time=1.15 if lv < 4 else 1.25)
            self.remove(cur, *new.submobjects); cur = new; self.add(cur)
        self.at(W("B2", "level"), law.animate.set_opacity(1), Indicate(law, color=WHITE, scale_factor=1.12), run_time=0.8)

        # ---------------- B3: two kernels per dipole -> 512 kernels, all coupled through one equation
        self.at(S1("B2") + 0.15, FadeOut(VGroup(hdr, rowsN, law)), run_time=0.45)
        big = dipole_glyph(0.75).move_to([4.2, 1.75, 0])
        for ln in big: ln.set_stroke(width=6)
        big_k = VGroup(Dot([3.62, 1.75, 0], radius=0.09, color=KERNEL), Dot([4.78, 1.75, 0], radius=0.09, color=KERNEL))
        qlab = M(r"q = 2", 44).next_to(big, DOWN, buff=0.4)
        self.at(W("B3", "two"), FadeIn(big), FadeIn(big_k, scale=1.6), FadeIn(qlab), run_time=1.0)
        gl = leaves(cur)
        dots = VGroup()
        for g in gl:
            a, b = g[0].get_start(), g[1].get_end()
            dots.add(Dot(a, radius=0.032, color=KERNEL), Dot(b, radius=0.032, color=KERNEL))
        kd = VGroup(M(r"K_{\rm direct} = q\,N", 44), M(r"= 2 \times 256 = 512", 44)).arrange(DOWN, aligned_edge=LEFT, buff=0.22)
        kd[1][0][-3:].set_color(KERNEL)
        kd.move_to([4.15, -0.05, 0])
        self.at(W("B3", "five"), LaggedStart(*[FadeIn(d, scale=2) for d in dots], lag_ratio=0.004), FadeIn(kd), run_time=1.4)
        self.at(W("B3", "all"), dots.animate(rate_func=there_and_back).set_color(WHITE), run_time=0.8)
        helm = M(r"\nabla^2 E + k^2 E = 0", 44, PDE).move_to([4.15, -1.85, 0])
        rng = np.random.default_rng(4)
        pick = rng.choice(len(dots), 26, replace=False)
        links = VGroup(*[Line(dots[i].get_center(), helm.get_top() + [rng.uniform(-1.4, 1.4), 0.05, 0]).set_stroke(KERNEL, 1.2, 0.35)
                         for i in pick])
        self.at(W("B3", "coupled"), FadeIn(helm), LaggedStart(*[Create(l) for l in links], lag_ratio=0.03), run_time=1.2)
        # ---------------- B4: measured training time grows with the kernel count
        title = T("PE-PINN training time, as measured", 42).move_to([0, 3.1, 0])
        cred = credit(r"Zhang, Ye \& Ma (2026), Table 3").move_to([-4.3, -2.12, 0])
        X0, WMAX = -1.0, 3.6
        ys = [1.9, 0.9, -0.1, -1.1]
        labs = [T(r"$2\times2$ array, 8 kernels", 36), T(r"$4\times4$ array, 32 kernels", 36),
                T(r"$8\times8$ array, 128 kernels", 36), T(r"$16\times16$ array, 512 kernels", 36)]
        for l, y in zip(labs, ys): l.move_to([X0 - 0.25, y, 0], aligned_edge=RIGHT)
        mins = [67.8, 267.8, 1074.0, 4284.0]
        vals = [T("1 h 08 min", 36), T("4 h 28 min", 36), T(r"$\approx$ 17.9 h, estimated", 36, OLD), T(r"$\approx$ 71 h, estimated", 36, OLD)]
        prop = M(r"\text{time} \;\propto\; \text{number of kernels}", 44).move_to([0.6, -0.6, 0])
        self.at(S1("B3") + 0.08, *xfade([Group(cur, dots, big, big_k, qlab, kd, helm, links)], [title, cred, labs[0], labs[1]]), run_time=0.6)
        self.at(W("B4", "training"), Write(prop), run_time=1.0)

        def row(i, mx, dashed=False):
            w = WMAX * mins[i] / mx
            b = hbar(X0, ys[i], w, OLD, dashed=dashed)
            v = vals[i].copy().next_to([X0 + w, ys[i], 0], RIGHT, buff=0.18)
            return b, v
        b1, v1 = row(0, 267.8); b2, v2 = row(1, 267.8)
        self.at(W("B4", "two-by-two") - 0.1, prop.animate.set_opacity(0.35), GrowFromEdge(b1, LEFT), FadeIn(v1), run_time=1.0)
        self.at(W("B4", "four-by-four") - 0.05, GrowFromEdge(b2, LEFT), FadeIn(v2), run_time=1.0)
        brace = BraceBetweenPoints([X0 + WMAX + 2.25, ys[0] + 0.25, 0], [X0 + WMAX + 2.25, ys[1] - 0.25, 0], direction=RIGHT, color=LOSS)
        ratio = M(r"\times 3.98", 44, LOSS).next_to(brace, RIGHT, buff=0.12)
        self.at(W("B4", "four") - 0.1, GrowFromCenter(brace), FadeIn(ratio), run_time=0.8)

        # ---------------- B5: extrapolate (dashed, estimated): about three days; the kernel scalability problem
        self.at(S0("B5"), FadeOut(prop), FadeOut(brace), FadeOut(ratio), run_time=0.45)
        nb1, nv1 = row(0, 4284.0); nb2, nv2 = row(1, 4284.0)
        self.at(W("B5", "trend") - 0.25, Transform(b1, nb1), Transform(v1, nv1), Transform(b2, nb2), Transform(v2, nv2), run_time=0.9)
        b3, v3 = row(2, 4284.0, dashed=True); b4, v4 = row(3, 4284.0, dashed=True)
        self.at(W("B5", "largest"), FadeIn(labs[2]), GrowFromEdge(b3, LEFT), FadeIn(v3),
                FadeIn(labs[3]), GrowFromEdge(b4, LEFT), FadeIn(v4), run_time=1.2)
        days = T(r"$\approx$ 3 days", 40, LOSS).next_to(b4, DOWN, buff=0.16).align_to(b4, RIGHT)
        self.at(W("B5", "three"), Circumscribe(VGroup(b4, v4), color=LOSS, buff=0.1), FadeIn(days, shift=0.1 * UP), run_time=0.9)
        t2 = T("the kernel scalability problem", 52, LOSS).move_to([0, 3.1, 0])
        self.at(W("B5", "kernel") - 0.35, ReplacementTransform(title, t2), run_time=1.0)

    # =========================================================================================== K1 - K10
    def evolve(self):
        # ---------------- K1: mirror the hardware hierarchy with a hierarchy of learned kernels
        name = T("PE-EK-PINN", 56, KERNEL).move_to([0, 3.15, 0])
        sub = note("physics embedding with evolving kernels", 34).move_to([0, 2.6, 0])
        mirror = DashedLine([0, 2.15, 0], [0, -2.3, 0], dash_length=0.12).set_stroke(DIM, 2)
        ylv = [-1.72, -0.38, 0.96]
        hw = VGroup(block(0, 1.0, 0.3), block(1, 0.5, 0.16), block(2, 0.27, 0.085))
        for g, y in zip(hw, ylv): g.move_to([-3.1, y, 0])
        hw_ar = VGroup(*[Arrow([-3.1, ylv[i] + 0.45, 0], [-3.1, ylv[i + 1] - 0.5, 0], buff=0, stroke_width=3, color=SRC,
                               max_tip_length_to_length_ratio=0.3) for i in range(2)])
        hw_h = T("antennas", 38, SRC).move_to([-3.1, 2.05, 0])
        tiles = [make_tile(crop("dipole", 3.0), 1.15, crop_mask(3.0, [(0, 0)])),
                 make_tile(crop("array2", 3.0), 1.15, crop_mask(3.0, [(a, b) for a in (-.5, .5) for b in (-.5, .5)])),
                 make_tile(crop("array4", 4.0), 1.15, crop_mask(4.0, square=2.0))]
        for t_, y in zip(tiles, ylv): t_.move_to([3.1, y, 0])
        tl_ar = VGroup(*[Arrow([3.1, ylv[i] + 0.62, 0], [3.1, ylv[i + 1] - 0.62, 0], buff=0, stroke_width=3, color=KERNEL,
                               max_tip_length_to_length_ratio=0.35) for i in range(2)])
        tl_h = T("learned fields", 38, KERNEL).move_to([3.1, 2.05, 0])
        old = Group(*self.mobjects)
        self.at(S1("B5") + 1.45, *xfade([old], [name, sub, mirror, hw_h, hw, tl_h, *tiles]), run_time=0.8)
        self.at(W("K1", "mirroring"), ShowPassingFlash(mirror.copy().set_stroke(WHITE, 4), time_width=0.5),
                *[Indicate(g, color=SRC, scale_factor=1.08) for g in hw], run_time=0.9)
        self.at(W("K1", "hardware"), Indicate(hw_h, color=SRC), LaggedStart(*[GrowArrow(a) for a in hw_ar], lag_ratio=0.4), run_time=1.0)
        self.at(W("K1", "network"), Indicate(tl_h, color=KERNEL), LaggedStart(*[GrowArrow(a) for a in tl_ar], lag_ratio=0.4), run_time=1.0)

        # ---------------- K2: train on one dipole, converge, freeze the weights
        net = network_diagram((2, 6, 6, 6, 2), width=3.3, height=2.5).move_to([-3.5, 0.45, 0])
        inl = VGroup(M("x", 38), M("y", 38))
        for l, n in zip(inl, net.layers[0]): l.next_to(n, LEFT, buff=0.18)
        outl = VGroup(M(r"\hat E^{\rm re}", 36), M(r"\hat E^{\rm im}", 36))
        for l, n in zip(outl, net.layers[-1]): l.next_to(n, RIGHT, buff=0.15)
        K0 = make_tile(crop("dipole", 6.5), 3.3, crop_mask(6.5, [(0, 0)]), frame=WHITE).move_to([3.35, 0.45, 0])
        dim = ValueTracker(0.35)
        K0.img.wave_dim = 0.35
        K0.img.add_updater(lambda m: setattr(m, "wave_dim", dim.get_value()))
        arr = Arrow(outl.get_right() + 0.05 * RIGHT, K0.get_left(), buff=0.12, stroke_width=3, color=WHITE, max_tip_length_to_length_ratio=0.2)
        self.at(S1("K1") + 0.08, *xfade([Group(sub, mirror, hw, hw_ar, hw_h, *tiles, tl_ar, tl_h)], [net, inl, outl, K0, arr]), run_time=0.6)
        rng = np.random.default_rng(9); phs = rng.uniform(0, TAU, len(net.edges)); clock = [0.0]

        def shimmer(m, dt):
            clock[0] += dt
            for k, e in enumerate(m): e.set_stroke(opacity=0.18 + 0.5 * (0.5 + 0.5 * np.sin(6 * clock[0] + phs[k])))
        net.edges.add_updater(shimmer)
        self.at(W("K2", "dipole") + 0.2, dim.animate.set_value(1.0), run_time=W("K2", "converged") - W("K2", "dipole") - 0.3)
        net.edges.remove_updater(shimmer)
        ok = M(r"\checkmark", 44, WHITE).next_to(net, DOWN, buff=0.35)
        self.at(W("K2", "converged"), net.edges.animate.set_stroke(opacity=0.45), FadeIn(ok, scale=1.4), run_time=0.6)
        # "a function that returns that antenna's field at any point": a probe roams the field, wired to the input
        path = Ellipse(width=2.2, height=1.6).move_to(K0.get_center() + 0.1 * UP).rotate(0.3)
        probe = Dot(path.point_from_proportion(0), radius=0.08, color=WHITE)
        wire = always_redraw(lambda: DashedLine(probe.get_center(), net.layers[0].get_center(), dash_length=0.1).set_stroke(WHITE, 1.6, 0.6))
        self.at(W("K2", "function"), FadeIn(probe, scale=2), FadeIn(wire), run_time=0.4)
        self.play(MoveAlongPath(probe, path), run_time=W("K2", "point") + 0.4 - self.now(), rate_func=linear)
        theta = M(r"\Theta \;\to\; \Theta^{*}", 44, FROZEN).next_to(net, DOWN, buff=0.35)
        lk = lock_icon(0.5).next_to(net, UP, buff=0.2)
        self.at(W("K2", "frozen") - 0.1, FadeOut(probe), FadeOut(wire), net.edges.animate.set_stroke(FROZEN, opacity=0.55),
                *[c.animate.set_stroke(FROZEN) for c in net.layers], ReplacementTransform(ok, theta), FadeIn(lk, shift=0.15 * DOWN), run_time=0.9)
        self.remove(wire)

        # ---------------- K3: the frozen network becomes the evolved kernel; it does Psi's job
        eqK = MathTex(r"K^{(\ell)}(\mathbf{x})", r"\;=\; \hat E^{(\ell)}\big(\mathbf{x};\,\Theta^{(\ell)}_{*}\big)", font_size=48)
        eqK[0].set_color(KERNEL)
        eqK.move_to([0, 3.1, 0])
        netgrp = VGroup(net, inl, outl, theta, lk, arr)
        self.at(W("K3", "promoted"), netgrp.animate.scale(0.15).move_to(K0.get_center()).set_opacity(0),
                K0.animate.scale(2.3 / 3.3).move_to([2.9, 0.55, 0]), FadeOut(name), run_time=1.2)
        self.remove(netgrp)
        K0.frame.set_stroke(KERNEL, 3)
        K0lock = lock_on(K0.frame)
        K0lab = MathTex(r"\hat E =", r"A(\mathbf{x})", r"\,K^{(0)}(\mathbf{x})", font_size=40).next_to(K0, DOWN, buff=0.3)
        K0lab[1].set_color(ENVELOPE); K0lab[2].set_color(KERNEL)
        self.at(W("K3", "evolved"), FadeIn(K0lock, scale=1.3), Write(eqK), run_time=1.0)
        P = make_tile(crop("point", 5.0), 2.3, crop_mask(5.0, [(0, 0)], r=0.12), frame=KERNEL).move_to([-2.9, 0.55, 0])
        Plab = MathTex(r"\hat E =", r"A(\mathbf{x})", r"\,\Psi(\mathbf{x})", font_size=40).next_to(P, DOWN, buff=0.3)
        Plab[1].set_color(ENVELOPE); Plab[2].set_color(KERNEL)
        Pf = M(r"\Psi(\mathbf{x}) = e^{-jk\|\mathbf{x}-\mathbf{x}_s\|}", 36, KERNEL).next_to(P, UP, buff=0.2)
        self.at(W("K3", "circular"), FadeIn(P), FadeIn(Pf), run_time=1.0)
        self.at(W("K3", "carrying"), Indicate(P.frame, color=KERNEL, scale_factor=1.04), Indicate(K0.frame, color=KERNEL, scale_factor=1.04), run_time=0.9)
        self.at(W("K3", "smooth") - 0.4, FadeIn(Plab, shift=0.1 * UP), FadeIn(K0lab, shift=0.1 * UP), run_time=0.9)
        self.at(W("K3", "envelope") + 0.3, Indicate(Plab[1], color=ENVELOPE), Indicate(K0lab[1], color=ENVELOPE), run_time=0.8)

        # ---------------- K4: whole dipole + learned, vs single point + by hand
        k_a = T("whole dipole", 36).next_to(K0lab, DOWN, buff=0.28)
        p_a = T("single point", 36, DIM).next_to(Plab, DOWN, buff=0.28)
        k_b = T("learned", 36).next_to(k_a, DOWN, buff=0.16)
        p_b = T("derived by hand", 36, DIM).next_to(p_a, DOWN, buff=0.16)
        self.at(W("K4", "whole"), FadeIn(k_a, shift=0.1 * UP), FadeIn(p_a, shift=0.1 * UP), run_time=0.7)
        self.at(W("K4", "learned"), FadeIn(k_b, shift=0.1 * UP), run_time=0.6)
        self.at(W("K4", "written"), FadeIn(p_b, shift=0.1 * UP), run_time=0.6)

        # ---------------- K5: need the dipole in four places; the equation is the same everywhere
        mini_pos = np.array([-5.75, 2.7, 0])

        Kmini_lab = M(r"K^{(0)}", 36, KERNEL).next_to(mini_pos + np.array([0.525, 0, 0]), RIGHT, buff=0.15)
        Cg = np.array([-2.5, 0.3, 0]); sp = 1.55
        slots = VGroup(*[VGroup(DashedVMobject(Square(1.25), num_dashes=28).set_stroke(SRC, 2, 0.8),
                                dipole_glyph(0.3)).move_to(Cg + sp / 2 * np.array([dx, dy, 0]))
                         for dx, dy in ((-1, 1), (1, 1), (-1, -1), (1, -1))])
        lab22 = M(r"2\times 2", 44, SRC).next_to(slots, UP, buff=0.25)
        self.at(S1("K4") + 0.2, *xfade([Group(P, Plab, Pf, K0lab, k_a, p_a, k_b, p_b, eqK)], [Kmini_lab, slots, lab22]),
                Group(K0, K0lock).animate.scale(1.05 / 2.3).move_to(mini_pos), run_time=0.8)
        self.at(W("K5", "two-by-two"), Circumscribe(slots, color=SRC, buff=0.12), Indicate(lab22, color=SRC), run_time=1.0)
        rings = VGroup(*[Circle(radius=0.5).set_stroke(SRC, 3).move_to(s.get_center()) for s in slots])
        self.at(W("K5", "four"), LaggedStart(*[ShowPassingFlash(r.copy(), time_width=0.6) for r in rings], lag_ratio=0.15),
                *[Indicate(s[1], color=WHITE) for s in slots], run_time=0.9)
        helm = M(r"\nabla^2 E + k^2 E = 0", 54, PDE).move_to([3.4, 1.75, 0])
        self.at(W("K5", "symmetry"), Write(helm), run_time=1.0)
        gridR = NumberPlane(x_range=[-3, 3, 1], y_range=[-1.2, 1.2, 0.6], x_length=5.6, y_length=2.2,
                            background_line_style={"stroke_color": DIM, "stroke_width": 1, "stroke_opacity": 0.25},
                            axis_config={"stroke_opacity": 0}).move_to([3.4, -1.05, 0])
        ops = VGroup(*[M(r"\nabla^2 + k^2", 34, PDE).set_opacity(0.85).move_to(gridR.c2p(*xy)) for xy in
                       ((-2, 0.6), (0.6, 0.9), (2.2, -0.3), (-0.8, -0.6), (1.4, 0.2))])
        self.at(W("K5", "same"), FadeIn(gridR), LaggedStart(*[FadeIn(o, scale=0.6) for o in ops], lag_ratio=0.18), run_time=1.1)
        kc = M(r"k = \text{const.}", 40, DIM).move_to([3.4, 0.75, 0])
        self.at(W("K5", "uniform"), FadeIn(kc, shift=0.1 * UP), run_time=0.7)

        # ---------------- K6: a shifted solution is still a solution
        gridL = NumberPlane(x_range=[-4, 4, 1], y_range=[-2, 2, 1], x_length=7.4, y_length=4.4,
                            background_line_style={"stroke_color": DIM, "stroke_width": 1, "stroke_opacity": 0.22},
                            axis_config={"stroke_opacity": 0}).move_to([-2.55, 0.05, 0])
        K6 = make_tile(crop("dipole", 5.0), 2.3, crop_mask(5.0, [(0, 0)]), frame=KERNEL).move_to([-4.45, 0.05, 0])
        K6lock = lock_on(K6.frame, 0.3)
        self.at(S1("K5") + 0.08, *xfade([VGroup(slots, lab22, helm, gridR, ops, kc)], [gridL, K6, K6lock]), run_time=0.6)
        e1 = MathTex(r"\nabla^2", "K", "+ k^2", "K", "= 0", font_size=44).move_to([3.85, 2.15, 0])
        e1[1].set_color(KERNEL); e1[3].set_color(KERNEL)
        self.at(W("K6", "equation"), FadeIn(e1, shift=0.1 * DOWN), run_time=0.7)
        ghost = DashedVMobject(Square(2.3), num_dashes=40).set_stroke(KERNEL, 2, 0.5).move_to(K6)
        dest = np.array([-0.95, 0.05, 0])
        self.add(ghost)
        self.at(W("K6", "slid") - 0.1, Group(K6, K6lock).animate.shift(dest - K6.get_center()), run_time=1.3)
        dc = Arrow(ghost.get_center(), dest, buff=0.0, stroke_width=4, color=WHITE, max_tip_length_to_length_ratio=0.12)
        dcl = M(r"\Delta\mathbf{c}", 40).next_to(dc, UP, buff=0.12)
        self.at(W("K6", "position"), GrowArrow(dc), FadeIn(dcl), run_time=0.6)
        e2 = M(r"K_m(\mathbf{x}) = K^{(0)}(\mathbf{x}-\Delta\mathbf{c}_m)", 44, KERNEL).move_to([3.85, 0.95, 0])
        self.at(W("K6", "shifted"), FadeIn(e2, shift=0.1 * DOWN), run_time=0.9)
        e3 = M(r"\nabla^2 K_m + k^2 K_m = 0\ \ \checkmark", 44).move_to([3.85, -0.25, 0])
        self.at(W("K6", "legitimate"), FadeIn(e3, shift=0.1 * DOWN), run_time=0.8)

        # ---------------- K7: four displaced copies x fresh envelope and gate; only those are trained
        eq = MathTex(r"\hat E^{(1)}(\mathbf{x}) = \sum_{m=1}^{4}", r"w_m(\mathbf{x})", r"\,A_m(\mathbf{x})",
                     r"\,K^{(0)}(\mathbf{x}-\Delta\mathbf{c}_m)", font_size=46)
        eq[1].set_color(GATE); eq[2].set_color(ENVELOPE); eq[3].set_color(KERNEL)
        eq.move_to([0.35, 2.95, 0])
        self.at(S1("K6") + 0.12, FadeOut(Group(gridL, K6, K6lock, ghost, dc, dcl, e1, e2, e3)), FadeOut(Kmini_lab), Write(eq), run_time=1.3)
        xs = [-4.7, -2.75, -0.8, 1.15]; yc = 0.25; cs = 1.45
        shifts = [(-0.5, 0.5), (0.5, 0.5), (-0.5, -0.5), (0.5, -0.5)]
        ref = np.abs(crop("dipole", 2.5)); sc = np.percentile(ref, 97)
        cards = [make_tile(crop("dipole", 2.5, s), cs, crop_mask(2.5, [s]), frame=KERNEL, scale=sc).move_to([x, yc, 0]) for x, s in zip(xs, shifts)]
        self.at(W("K7", "therefore") - 0.1, FadeOut(K0lock), K0.animate.scale(cs / K0.frame.width).move_to([-1.75, yc, 0]), run_time=0.6)
        self.at(W("K7", "displaced"), *[FadeIn(c, target_position=[-1.75, yc, 0]) for c in cards], FadeOut(K0), run_time=1.1)
        cross = VGroup(*[VGroup(Line([x - 0.16, yc, 0], [x + 0.16, yc, 0]), Line([x, yc - 0.16, 0], [x, yc + 0.16, 0])).set_stroke(WHITE, 2, 0.9)
                         for x in xs])
        dots_c = VGroup(*[Dot([x + s_[0] * cs / 5.0, yc + s_[1] * cs / 5.0, 0], radius=0.05, color=SRC) for x, s_ in zip(xs, shifts)])
        plus = VGroup(*[M("+", 44).move_to([(xs[i] + xs[i + 1]) / 2, yc, 0]) for i in range(3)])
        locks = VGroup(*[lock_on(c.frame, 0.26) for c in cards])
        self.at(W("K7", "of") , FadeIn(cross), FadeIn(dots_c, scale=2), FadeIn(plus), FadeIn(locks), run_time=0.7)
        tags = VGroup(*[MathTex(rf"w_{i + 1}", rf"A_{i + 1}", r"\times", font_size=40).move_to([x, yc + cs / 2 + 0.38, 0]) for i, x in enumerate(xs)])
        for t_ in tags: t_[0].set_color(GATE); t_[1].set_color(ENVELOPE)
        self.at(W("K7", "multiplied"), FadeIn(tags, shift=0.1 * DOWN, lag_ratio=0.1), run_time=0.8)
        self.at(W("K7", "envelope"), Indicate(eq[2], color=ENVELOPE), *[Indicate(t_[1], color=ENVELOPE) for t_ in tags], run_time=0.6)
        self.at(W("K7", "gate"), Indicate(eq[1], color=GATE), *[Indicate(t_[0], color=GATE) for t_ in tags], run_time=0.5)
        trained = badge(r"trained: $w_m,\ A_m$", ENVELOPE, fs=36).move_to([-2.4, -1.25, 0])
        frozen = VGroup(badge(r"frozen: $K^{(0)}$", FROZEN, fs=36), lock_icon(0.32)).arrange(RIGHT, buff=0.18).move_to([1.6, -1.25, 0])
        self.at(W("K7", "only"), FadeIn(trained, shift=0.1 * UP), FadeIn(frozen, shift=0.1 * UP), run_time=0.8)
        eqs = M("=", 44).move_to([2.25, yc, 0])
        res = make_tile(crop("array2", 2.5), cs, crop_mask(2.5, shifts), frame=WHITE).move_to([3.35, yc, 0])
        res_l = M(r"\hat E^{(1)}", 40).move_to([3.35, yc + cs / 2 + 0.38, 0])
        self.at(W("K7", "trained") - 0.05, FadeIn(eqs), FadeIn(res), FadeIn(res_l), run_time=0.8)

        # ---------------- K8: a plain sum is generally not the combined solution, so envelopes are kept
        self.at(W("K8", "envelopes"), *[Indicate(t_[1], color=ENVELOPE, scale_factor=1.25) for t_ in tags], run_time=0.7)
        self.at(W("K8", "because"), FadeOut(trained), FadeOut(frozen), run_time=0.4)
        lhs = M(r"\sum_{m=1}^{4} K^{(0)}(\mathbf{x}-\Delta\mathbf{c}_m)", 42, KERNEL).move_to([-3.0, -1.35, 0])
        neq = M(r"\neq", 48).move_to([-0.45, -1.35, 0])
        rhs = VGroup(M(r"E^{(1)}", 44), T("in general", 34, DIM)).arrange(RIGHT, buff=0.3).move_to([1.3, -1.35, 0])
        # the reworded K8 names both reasons: the copies are approximate, and parts of a system can influence one another
        approx = VGroup(*[M(r"\approx", 40, FROZEN).next_to(c.frame, DOWN, buff=0.14) for c in cards])
        approx_l = T(r"each frozen copy is an approximation", 36, FROZEN).move_to([-1.75, -1.55, 0])
        self.at(W("K8", "approximate") - 0.1, LaggedStart(*[FadeIn(a, scale=1.4) for a in approx], lag_ratio=0.12),
                FadeIn(approx_l, shift=0.1 * UP), run_time=0.9)
        links = VGroup(*[CurvedDoubleArrow([xs[i] + cs / 2 - 0.05, yc + 0.35, 0], [xs[i + 1] - cs / 2 + 0.05, yc + 0.35, 0], angle=-1.2,
                                           tip_length=0.12, stroke_width=3, color=ENVELOPE) for i in range(3)])
        self.at(W("K8", "influence") - 0.1, LaggedStart(*[Create(l_) for l_ in links], lag_ratio=0.2), run_time=0.9)
        self.at(W("K8", "simple") - 0.2, FadeOut(approx_l), FadeOut(approx), FadeOut(links), run_time=0.35)
        self.play(FadeIn(lhs, shift=0.1 * UP), run_time=0.8)
        self.at(W("K8", "not") - 0.1, FadeIn(neq, scale=1.4), FadeIn(rhs), run_time=0.8)

        # ---------------- K9: envelopes absorb interactions; the array's source + boundary conditions enforced
        self.at(S1("K8") + 0.12, FadeOut(Group(*cards, plus, locks, tags, eqs, res_l, lhs, neq, rhs, cross, dots_c)), run_time=0.4)
        self.play(res.animate.scale(3.6 / cs).move_to([-3.15, 0.05, 0]), eq.animate.scale(0.82).move_to([0.6, 3.15, 0]), run_time=0.7)
        lam_u = 3.6 / 5.0
        srcs = [res.get_center() + lam_u * np.array([a, b, 0]) for a, b in shifts]
        rings = VGroup(*[Circle(radius=0.5 * lam_u).set_stroke(SRC, 3.5).move_to(p) for p in srcs])
        pairs = [(0, 1), (1, 3), (3, 2), (2, 0)]
        def outward(a, b):
            m = (srcs[a] + srcs[b]) / 2 - res.get_center(); return 0.62 * m / np.linalg.norm(m)
        inter = VGroup(*[CurvedDoubleArrow(srcs[a] + outward(a, b), srcs[b] + outward(a, b), angle=-1.1, tip_length=0.14,
                                           stroke_width=3.5, color=ENVELOPE) for a, b in pairs])
        legend = VGroup(VGroup(M(r"A_m", 40, ENVELOPE), T(": interactions, errors", 36)).arrange(RIGHT, buff=0.12),
                        VGroup(Circle(radius=0.15).set_stroke(SRC, 3.5), T("source conditions", 36, SRC)).arrange(RIGHT, buff=0.22),
                        VGroup(Square(0.3).set_stroke(BC, 3.5), T("absorbing boundary", 36, BC)).arrange(RIGHT, buff=0.22))
        for k, g in enumerate(legend): g.move_to([2.55, 1.4 - 1.0 * k, 0], aligned_edge=LEFT).shift(LEFT * 1.6)
        self.at(W("K9", "interactions"), LaggedStart(*[Create(a) for a in inter], lag_ratio=0.2), FadeIn(legend[0]), run_time=1.0)
        self.at(W("K9", "source"), Create(rings), FadeIn(legend[1]), run_time=0.75)
        self.at(W("K9", "boundary") + 0.05, res.frame.animate.set_stroke(BC, 5), FadeIn(legend[2]), run_time=0.75)

        # ---------------- K10: the Helmholtz residual is evaluated again over the whole new domain
        self.at(S0("K10"), FadeOut(legend), FadeOut(inter), run_time=0.5)
        pts = VGroup()
        for i in range(14):
            for j in range(14):
                p = res.get_center() + 3.6 * np.array([(i + 0.5) / 14 - 0.5, (j + 0.5) / 14 - 0.5, 0])
                if min(np.linalg.norm(p - s) for s in srcs) > 0.5 * lam_u + 0.06:
                    pts.add(Dot(p, radius=0.035, color=PDE))
        Lp = M(r"\mathcal{L}_{\rm pde} = \big\langle\, |\nabla^2 \hat E^{(1)} + k^2 \hat E^{(1)}|^2 \big\rangle", 42, PDE).move_to([2.75, 1.25, 0])
        self.at(W("K10", "checked"), LaggedStart(*[FadeIn(p, scale=2) for p in pts], lag_ratio=0.006), FadeIn(Lp), run_time=1.2)
        whole = note(r"composite field, whole domain", 36).next_to(Lp, DOWN, buff=0.35)
        self.at(W("K10", "whole"), pts.animate(rate_func=there_and_back).set_color(KERNEL).scale(1.0), FadeIn(whole), run_time=0.9)
        lv = VGroup(*[VGroup(M(rf"\ell = {k}", 38), M(r"\checkmark", 40, PDE)).arrange(RIGHT, buff=0.18) for k in (1, 2, 3, 4)]
                    ).arrange(RIGHT, buff=0.45).move_to([2.75, -1.05, 0])
        self.at(W("K10", "afresh"), LaggedStart(*[FadeIn(g, shift=0.1 * UP) for g in lv], lag_ratio=0.3), run_time=1.0)

    # =========================================================================================== K11 - K12
    def cascade(self):
        size = 3.6; Cc = np.array([-1.3, 0.3, 0])
        lab_names = [r"2\times2", r"4\times4", r"8\times8", r"16\times16"]
        fields = ["array2", "array4", "array8", "array16"]
        ladder_h = note("kernels", 36).move_to([4.45, 2.65, 0])
        ladder = [VGroup(M(r"K^{(0)}", 40, KERNEL), T(": one dipole", 36)).arrange(RIGHT, buff=0.1)]
        for k, n in enumerate(lab_names[:3]):
            ladder.append(VGroup(M(rf"K^{{({k + 1})}}", 40, KERNEL), M(":\ " + n, 38)).arrange(RIGHT, buff=0.1))
        for k, g in enumerate(ladder): g.move_to([3.35, 2.0 - 0.62 * k, 0], aligned_edge=LEFT)

        cur = full_tile("array2", size).move_to(Cc)
        clab = M(lab_names[0], 44, SRC).next_to(cur, UP, buff=0.22)
        old = Group(*self.mobjects)
        self.at(S1("K10") + 0.08, *xfade([old], [cur, clab, ladder_h, ladder[0]]), run_time=0.6)
        ok = M(r"\checkmark", 44).next_to(clab, RIGHT, buff=0.25)
        self.at(W("K11", "converged"), FadeIn(ok, scale=1.4), run_time=0.5)

        def freeze(level, t, rt=0.6):
            lk = lock_on(cur.frame, 0.4)
            klab = M(rf"K^{{({level})}}", 46, KERNEL).move_to(clab)
            self.at(t, FadeIn(lk, scale=1.3), cur.frame.animate.set_stroke(KERNEL, 4), ReplacementTransform(clab_ref[0], klab),
                    FadeIn(ladder[level], shift=0.1 * LEFT), *( [FadeOut(ok_ref[0])] if ok_ref[0] is not None else []), run_time=rt)
            clab_ref[0] = klab; ok_ref[0] = None
            return lk

        def copies_merge(nxt, t_copy, t_merge, rt1, rt2, lk):
            nonlocal cur
            snap = snapshot(cur)
            small = 1.7; off = 0.88
            cps = [snapshot(cur, small).move_to(Cc + off * np.array([dx, dy, 0])) for dx, dy in ((-1, 1), (1, 1), (-1, -1), (1, -1))]
            for c in cps: c.frame.set_stroke(KERNEL, 2.5)
            lks = [lock_on(c.frame, 0.24) for c in cps]
            self.until(t_copy)
            self.remove(cur); self.add(snap)
            self.play(FadeOut(lk), FadeOut(clab_ref[0]), *[TransformFromCopy(snap, c) for c in cps], FadeOut(snap), *[FadeIn(l) for l in lks], run_time=rt1)
            nt = full_tile(nxt[0], size).move_to(Cc)
            nl = M(nxt[1], 44, SRC).next_to(nt, UP, buff=0.22)
            self.at(t_merge, *[c.animate.move_to(Cc).scale(size / small).set_opacity(0) for c in cps],
                    *[FadeOut(l) for l in lks], FadeIn(nt), FadeIn(nl), run_time=rt2)
            self.remove(*cps)
            cur = nt; clab_ref[0] = nl

        clab_ref = [clab]; ok_ref = [ok]
        lk = freeze(1, W("K11", "frozen") - 0.05, 0.7)
        copies_merge(("array4", lab_names[1]), W("K11", "copies") - 0.3, W("K11", "four-by-four") - 0.15, 0.9, 0.8, lk)
        lk = freeze(2, W("K11", "process") - 0.07, 0.45)
        copies_merge(("array8", lab_names[2]), W("K11", "repeats") - 0.05, W("K11", "repeats") + 0.5, 0.5, 0.5, lk)
        lk = freeze(3, W("K11", "until") + 0.09, 0.45)
        copies_merge(("array16", lab_names[3]), W("K11", "largest") + 0.19, W("K11", "array", 1) + 0.26, 0.45, 0.6, lk)

        # ---------------- K12: learn -> freeze -> reuse, four kernels trained at every stage
        self.at(S1("K11") + 0.25, FadeOut(VGroup(ladder_h, *ladder)),
                Group(cur, clab_ref[0]).animate.scale(3.1 / size).move_to([-4.05, 0.35, 0]), run_time=0.8)
        cc = np.array([3.35, 1.7, 0]); R = 1.05
        nodes = {"learn": (PI / 2, ENVELOPE), "freeze": (PI / 2 - TAU / 3, FROZEN), "reuse": (PI / 2 + TAU / 3, KERNEL)}
        lbl = {}
        for k, (ang, col) in nodes.items():
            lbl[k] = T(k, 40, col).move_to(cc + R * np.array([np.cos(ang), np.sin(ang), 0]))
        lbl["freeze"] = VGroup(lbl["freeze"], lock_icon(0.3).next_to(lbl["freeze"], RIGHT, buff=0.12))
        arcs = VGroup()
        for a0 in (PI / 2, PI / 2 - TAU / 3, PI / 2 + TAU / 3):
            arcs.add(ArcBetweenPoints(cc + R * np.array([np.cos(a0 - 0.55), np.sin(a0 - 0.55), 0]),
                                      cc + R * np.array([np.cos(a0 - TAU / 3 + 0.55), np.sin(a0 - TAU / 3 + 0.55), 0]),
                                      angle=-(TAU / 3 - 1.1)).set_stroke(DIM, 3).add_tip(tip_length=0.16))
        self.at(W("K12", "learn"), FadeIn(lbl["learn"], scale=1.2), run_time=0.5)
        self.at(W("K12", "freeze"), FadeIn(lbl["freeze"], scale=1.2), Create(arcs[0]), run_time=0.45)
        self.at(W("K12", "reuse"), FadeIn(lbl["reuse"], scale=1.2), Create(arcs[1]), run_time=0.5)
        self.play(Create(arcs[2]), run_time=0.6)
        cx = [1.2, 3.15, 5.4]
        head = VGroup(T("stage", 34, DIM).move_to([cx[0], -0.05, 0]), T("antennas", 34, DIM).move_to([cx[1], -0.05, 0]),
                      T("kernels trained", 34, DIM).move_to([cx[2], -0.05, 0]))
        rule = Line([0.3, -0.33, 0], [6.6, -0.33, 0]).set_stroke(DIM, 1.5)
        st, an, kt = VGroup(), VGroup(), VGroup()
        for k, (n, a) in enumerate(zip(lab_names, (4, 16, 64, 256))):
            y = -0.7 - 0.45 * k
            st.add(M(n, 36).move_to([cx[0], y, 0])); an.add(M(str(a), 36, SRC).move_to([cx[1], y, 0]))
            kt.add(M("4", 38, KERNEL).move_to([cx[2], y, 0]))
        self.at(W("K12", "only") - 0.1, FadeIn(head), Create(rule), FadeIn(st, lag_ratio=0.1), FadeIn(kt, lag_ratio=0.1), run_time=1.0)
        self.at(W("K12", "however"), LaggedStart(*[FadeIn(a, shift=0.1 * LEFT) for a in an], lag_ratio=0.25), run_time=1.2)
        self.play(*[Indicate(k, color=KERNEL, scale_factor=1.3) for k in kt], run_time=0.9)
