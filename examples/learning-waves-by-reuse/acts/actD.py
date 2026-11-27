"""Act D: counting, results, limits and the close (C1-C5, R1-R9, X1-X4, Z1-Z2).

    ./render.sh D -q     # 480p15 preview  → build/actD_preview.mp4
    ./render.sh D        # 1080p60 final   → build/actD.mp4

Every number here is from FACTS.md (the paper's Tables 3-5 and text); estimated (extrapolated) times are drawn dashed
and labelled "estimated". Paper images are the authors' own panels (sources/crops) on a dark card, with credit().
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kit import *  # noqa: E402,F401
from manim.mobject.geometry.boolean_ops import Difference  # noqa: E402

LAM_M = META["lambda_m"]


# ---------------------------------------------------------------- local helpers
def crop_card(name, h=3.0, stroke=DIM):
    img = ImageMobject(str(CROPS / f"{name}.png"))
    img.set_resampling_algorithm(RESAMPLING_ALGORITHMS["linear"])
    img.height = h
    frame = SurroundingRectangle(img, buff=0.07, corner_radius=0.05).set_stroke(stroke, 1.6).set_fill("#141414", 1)
    g = Group(frame, img)
    g.frame = frame; g.img = img
    return g


def hbar(w, h, color, opacity=0.9, dashed=False):
    r = Rectangle(width=max(w, 0.02), height=h).set_stroke(width=0).set_fill(color, opacity)
    if dashed:
        r.set_fill(color, 0.12)
        outline = DashedVMobject(Rectangle(width=max(w, 0.02), height=h).set_stroke(color, 2.5), num_dashes=max(8, int(w * 6)))
        return VGroup(r, outline)
    return r


def dashed_poly(points, color, width=3, dash=0.12):
    segs = VGroup()
    for a, b in zip(points[:-1], points[1:]):
        L = np.linalg.norm(np.array(b) - np.array(a))
        segs.add(DashedLine(a, b, dash_length=dash, dashed_ratio=0.55).set_stroke(color, width))
    return segs


def solid_poly(points, color, width=4):
    return VMobject().set_points_as_corners([np.array(p) for p in points]).set_stroke(color, width)


def pentagram_segments(scale):
    """The star's five 2-lambda chords (data/fields.json), in scene units for `scale` units per metre."""
    return [(np.array([a[0], a[1], 0]) * scale, np.array([b[0], b[1], 0]) * scale) for a, b in META["star_segments_m"]]


def live2(field, ph, height, speed=None, op=1.0):
    """live_field plus two trackers: img.op (true opacity, the live updater would otherwise reset alpha every frame)
    and img.dimv (brightness)."""
    img = live_field(field, ph, height, speed)
    img.op = ValueTracker(op); img.dimv = ValueTracker(1.0)
    alpha = field.alpha.astype(np.float32)

    def upd2(m, dt):
        m.wave_dim = m.dimv.get_value()
        a = m.op.get_value()
        if a < 0.999: m.pixel_array[:, :, 3] = (alpha * a).astype(np.uint8)
    img.add_updater(upd2)
    if op < 0.999: img.pixel_array[:, :, 3] = (alpha * op).astype(np.uint8)
    return img


def back(m, opacity=0.85, buff=0.18):
    return SurroundingRectangle(m, buff=buff, corner_radius=0.08).set_stroke(width=0).set_fill(BG, opacity)


class ActD(ActScene):
    ACT = "D"

    # ------------------------------------------------------------ C1-C4: the count
    def counting(self):
        rows = ["2{\\times}2", "4{\\times}4", "8{\\times}8", "16{\\times}16"]
        Ns = [4, 16, 64, 256]; q, I = 2, 4
        ys = [1.95, 0.85, -0.25, -1.35]
        x0 = -2.7; u = 0.2                       # bar origin and scene units per kernel
        xmax = 6.55
        self.rows_lab = VGroup(*[M(r, 40).move_to([0, y + 0.19, 0]).align_to([-3.0, 0, 0], RIGHT) for r, y in zip(rows, ys)])
        nlab = VGroup(*[note(f"$N = {n}$", 34).move_to([0, y - 0.24, 0]).align_to([-3.0, 0, 0], RIGHT) for n, y in zip(Ns, ys)])
        axis = Line([x0, 2.55, 0], [x0, -1.85, 0]).set_stroke(DIM, 2)

        # C1 ------------------------------------------------------------------
        f_dir = M(r"K_{\text{direct}} = q \cdot N", 46, OLD).move_to([-3.6, 3.25, 0])
        dir_bars, dir_vals = VGroup(), VGroup()
        for n, y in zip(Ns, ys):
            k = q * n; w = k * u
            if x0 + w <= xmax:
                b = hbar(w, 0.3, OLD).move_to([x0 + w / 2, y + 0.2, 0])
                v = Tex(f"{k}", font_size=34, color=OLD).next_to(b, RIGHT, buff=0.12)
            else:
                w = xmax - 0.75 - x0
                b = VGroup(hbar(w, 0.3, OLD).move_to([x0 + w / 2, y + 0.2, 0]),
                           Arrow([x0 + w - 0.1, y + 0.2, 0], [x0 + w + 0.45, y + 0.2, 0], buff=0, stroke_width=5,
                                 max_tip_length_to_length_ratio=0.5, color=OLD))
                v = Tex(f"{k}", font_size=34, color=OLD).move_to([x0 + w - 0.45, y + 0.53, 0])
            dir_bars.add(b); dir_vals.add(v)
        # rows and the grey direct bars are up before the first word; the bars grow row by row
        self.at(S0("C1") - 1.05, LaggedStart(*[FadeIn(r, shift=0.15 * RIGHT) for r in self.rows_lab], lag_ratio=0.15),
                FadeIn(nlab, lag_ratio=0.15), Create(axis), run_time=0.55)
        self.play(LaggedStart(*[GrowFromEdge(g, LEFT) for g in dir_bars], lag_ratio=0.3),
                  LaggedStart(*[FadeIn(v) for v in dir_vals], lag_ratio=0.3), run_time=1.6)
        self.at(W("C1", "direct") - 0.1, Write(f_dir), run_time=1.0)
        # "grow in step with the number of elements": each bar pulses with its N
        self.at(W("C1", "grow") - 0.1, LaggedStart(*[Indicate(VGroup(dir_bars[i], nlab[i]), color=WHITE, scale_factor=1.04)
                                                      for i in range(4)], lag_ratio=0.3), run_time=1.8)
        self.dir_bars, self.dir_vals = dir_bars, dir_vals

        # C2 ------------------------------------------------------------------
        f_peak = M(r"K_{\text{peak}} = \max(q, I) = 4", 46, NEW).move_to([2.9, 3.25, 0])
        self.at(W("C2", "cascade") - 0.15, dir_bars.animate.set_opacity(0.45), dir_vals.animate.set_opacity(0.6), run_time=0.6)
        act_blocks = VGroup(*[hbar(I * u, 0.3, NEW).move_to([x0 + I * u / 2, y - 0.2, 0]) for y in ys])
        act_vals = VGroup(*[Tex("4", font_size=34, color=NEW).next_to(b, RIGHT, buff=0.12) for b in act_blocks])
        self.at(W("C2", "copies") - 0.5, LaggedStart(*[GrowFromEdge(b, LEFT) for b in act_blocks], lag_ratio=0.18),
                LaggedStart(*[FadeIn(v) for v in act_vals], lag_ratio=0.18), run_time=1.1)
        self.at(W("C2", "peak") - 0.1, Write(f_peak), run_time=1.0)
        fixed = DashedLine([x0 + I * u, 2.45, 0], [x0 + I * u, -1.75, 0], dash_length=0.1).set_stroke(NEW, 2.5)
        self.at(W("C2", "fixed") - 0.1, Create(fixed), *[Indicate(b, color=NEW, scale_factor=1.12) for b in act_blocks], run_time=1.0)

        # C3 ------------------------------------------------------------------
        f_tot = M(r"K_{\text{total}} = q + I\,L, \qquad L = \log_I N", 46, NEW).move_to([2.6, 3.25, 0])
        self.at(W("C3", "total") - 0.2, ReplacementTransform(f_peak, f_tot), FadeOut(fixed), FadeOut(act_vals), run_time=0.9)
        # total = base block (q) + one block of I per stage
        tot_rows, tot_vals = VGroup(), VGroup()
        for li, y in enumerate(ys):
            L = li + 1
            blocks = VGroup(hbar(q * u, 0.3, NEW, 0.45).move_to([x0 + q * u / 2, y - 0.2, 0]))
            for s in range(L):
                xs = x0 + q * u + s * I * u + 0.04 * (s + 1)
                blocks.add(hbar(I * u - 0.02, 0.3, NEW).move_to([xs + (I * u - 0.02) / 2, y - 0.2, 0]))
            tot_rows.add(blocks)
            tot_vals.add(Tex(f"{q + I * L}", font_size=34, color=NEW).next_to(blocks, RIGHT, buff=0.14))
        self.at(W("C3", "sum") - 0.1, *[ReplacementTransform(act_blocks[i], tot_rows[i]) for i in range(4)], run_time=1.1)
        self.at(W("C3", "stages", 1) - 0.1, LaggedStart(*[FadeIn(v, shift=0.1 * RIGHT) for v in tot_vals], lag_ratio=0.15), run_time=0.8)
        # x4 jumps between rows on the far left
        jumps = VGroup()
        for y0, y1 in zip(ys[:-1], ys[1:]):
            a = CurvedArrow([-4.75, y0 - 0.05, 0], [-4.75, y1 + 0.05, 0], angle=PI * 0.75, color=SRC, stroke_width=3, tip_length=0.16)
            lab = M(r"\times 4", 34, SRC).next_to(a, LEFT, buff=0.08)
            jumps.add(VGroup(a, lab))
        self.at(W("C3", "multiply") - 0.1, LaggedStart(*[Create(j[0]) for j in jumps], lag_ratio=0.3),
                LaggedStart(*[FadeIn(j[1]) for j in jumps], lag_ratio=0.3), run_time=1.4)
        Ls = VGroup(*[M(f"L = {i + 1}", 34, NEW).move_to([5.85, y - 0.2, 0]) for i, y in enumerate(ys)])
        self.at(W("C3", "logarithm") - 0.15, LaggedStart(*[FadeIn(l, shift=0.1 * LEFT) for l in Ls], lag_ratio=0.12),
                Indicate(f_tot[0][-7:], color=WHITE), run_time=1.0)

        # C4 ------------------------------------------------------------------
        self.at(W("C4", "logarithm") - 0.2, *[Indicate(r, color=WHITE, scale_factor=1.06) for r in tot_rows], run_time=0.9)
        # the block each quadrupling adds
        adds = VGroup()
        for li in range(1, 4):
            last = tot_rows[li][-1]
            adds.add(SurroundingRectangle(last, buff=0.05, corner_radius=0.04).set_stroke(WHITE, 3))
        plus = VGroup(*[Tex(r"$+1$ stage", font_size=34, color=WHITE).next_to(tot_vals[i + 1], RIGHT, buff=0.35)
                        for i in range(3)])
        self.at(W("C4", "quadrupling") - 0.1, LaggedStart(*[Create(a) for a in adds], lag_ratio=0.35), run_time=1.3)
        self.at(W("C4", "one") - 0.1, LaggedStart(*[FadeIn(p, shift=0.1 * DOWN) for p in plus], lag_ratio=0.25), run_time=0.9)
        self.at(W("C4", "constant") - 0.1, *[Indicate(tot_rows[i][-1], color=WHITE) for i in range(4)], run_time=0.9)
        self.count_group = VGroup(self.rows_lab, nlab, axis, f_dir, f_tot, dir_bars, dir_vals, tot_rows, tot_vals, jumps, Ls, adds, plus)

    # ------------------------------------------------------------ C5: the measured chart
    def chart(self):
        ax = Axes(x_range=[0, 4.3, 1], y_range=[1, 3.95, 1], x_length=7.6, y_length=4.4,
                  axis_config={"color": GREY_B, "stroke_width": 2, "include_tip": False, "include_ticks": False})
        ax.move_to([-1.75, 0.55, 0])
        P = lambda i, minutes: ax.c2p(i, np.log10(minutes))
        xl = ["1", "2{\\times}2", "4{\\times}4", "8{\\times}8", "16{\\times}16"]
        xlabs = VGroup(*[M(s, 34).next_to(ax.c2p(i, 1), DOWN, buff=0.18) for i, s in enumerate(xl)])
        ticks = [(10, r"10 min"), (60, r"1 h"), (600, r"10 h"), (6000, r"100 h")]
        yt = VGroup()
        for m, s in ticks:
            p = ax.c2p(0, np.log10(m))
            yt.add(VGroup(Line(p + LEFT * 0.08, p + RIGHT * 0.08).set_stroke(GREY_B, 2),
                          Tex(s, font_size=34, color=GREY_B).next_to(p, LEFT, buff=0.15)))
            yt.add(DashedLine(p, ax.c2p(4.3, np.log10(m)), dash_length=0.06).set_stroke(GREY_D, 1, 0.5))
        ytitle = Tex("training time (log scale)", font_size=34, color=GREY_B).next_to(ax.c2p(0, 3.95), UP, buff=0.2).align_to(ax, LEFT)
        xtitle = Tex("dipole array", font_size=34, color=GREY_B).next_to(xlabs[-1], RIGHT, buff=0.35)
        src = credit(r"data: Zhang, Ye \& Ma (2026), Table 3").move_to([3.9, 3.35, 0])

        direct = [19.8, 67.8, 267.8, 1074, 4284]
        stage = [19.8, 26.9, 26.9, 27.5, 29.6]
        cum = [19.8, 46.6, 73.5, 101.0, 130.6]
        d_meas = solid_poly([P(i, direct[i]) for i in range(3)], OLD, 4)
        d_est = dashed_poly([P(i, direct[i]) for i in range(2, 5)], OLD, 4)
        d_dots = VGroup(*[Dot(P(i, direct[i]), radius=0.07, color=OLD) for i in range(3)],
                        *[Circle(radius=0.075).set_stroke(OLD, 2.5).set_fill(BG, 1).move_to(P(i, direct[i])) for i in (3, 4)])
        s_line = solid_poly([P(i, stage[i]) for i in range(5)], NEW, 4)
        s_dots = VGroup(*[Dot(P(i, stage[i]), radius=0.07, color=NEW) for i in range(5)])
        c_line = dashed_poly([P(i, cum[i]) for i in range(5)], NEW, 4, dash=0.14)
        c_dots = VGroup(*[Square(0.14).set_stroke(NEW, 2.5).set_fill(BG, 1).move_to(P(i, cum[i])) for i in range(5)])

        lab_d = Tex(r"direct PE-PINN", font_size=34, color=OLD).next_to(P(4, direct[4]), RIGHT, buff=0.25)
        lab_d2 = Tex(r"$\approx 71$ h, estimated", font_size=34, color=OLD).next_to(lab_d, DOWN, buff=0.1, aligned_edge=LEFT)
        lab_s = Tex(r"each stage $\approx 30$ min", font_size=34, color=NEW).next_to(P(4, stage[4]), RIGHT, buff=0.25)
        lab_c = Tex(r"whole cascade 2 h 11 min", font_size=34, color=NEW).next_to(P(4, cum[4]), RIGHT, buff=0.25)
        est_tag = Tex("estimated", font_size=34, color=OLD).next_to((P(3, direct[3]) + P(4, direct[4])) / 2, UL, buff=0.15)

        self.at(S1("C4") + 0.05, FadeOut(self.count_group, shift=0.2 * UP), Create(ax), FadeIn(xlabs), FadeIn(yt), FadeIn(ytitle),
                FadeIn(xtitle), FadeIn(src), run_time=0.6)
        self.at(W("C5", "measured") - 0.1, Create(d_meas), FadeIn(d_dots[:3]), run_time=1.0)
        self.play(Create(d_est), FadeIn(d_dots[3:]), FadeIn(est_tag), FadeIn(lab_d), FadeIn(lab_d2), run_time=1.1)
        self.at(W("C5", "same") - 0.2, Create(s_line), FadeIn(s_dots), FadeIn(lab_s), run_time=1.2)
        hl = VGroup(*[Circle(radius=0.17).set_stroke(WHITE, 3).move_to(P(i, stage[i])) for i in (1, 4)])
        self.at(W("C5", "smallest") - 0.1, Create(hl[0]), run_time=0.5)
        self.at(W("C5", "largest") - 0.1, Create(hl[1]), run_time=0.5)
        self.at(W("C5", "whole") - 0.2, FadeOut(hl), Create(c_line), FadeIn(c_dots), run_time=1.2)
        self.at(W("C5", "two") - 0.2, FadeIn(lab_c, shift=0.1 * LEFT), Indicate(c_dots[-1], color=WHITE, scale_factor=1.6),
                Indicate(lab_d2, color=WHITE, scale_factor=1.05), run_time=1.0)
        self.chart_group = VGroup(ax, xlabs, yt, ytitle, xtitle, src, d_meas, d_est, d_dots, s_line, s_dots, c_line, c_dots,
                                  lab_d, lab_d2, lab_s, lab_c, est_tag)

    # ------------------------------------------------------------ R1-R3: accuracy on the dipole arrays
    def accuracy(self):
        ex = crop_card("d16_exact", 3.6).move_to([-2.25, 1.05, 0])
        pk = crop_card("d16_peek", 3.6).move_to([2.25, 1.05, 0])
        lab_ex = T(r"exact field (closed form)", 36, PDE).next_to(ex, UP, buff=0.18)
        lab_pk = T(r"PE-EK-PINN prediction", 36, NEW).next_to(pk, UP, buff=0.18)
        cr = credit(r"$16{\times}16$ dipole array; panels: Zhang, Ye \& Ma (2026), Fig.~3").next_to(VGroup(ex.frame, pk.frame), DOWN, buff=0.12)
        self.at(S1("C5") + 0.15, FadeOut(self.chart_group), FadeIn(ex, shift=0.2 * RIGHT), FadeIn(pk, shift=0.2 * LEFT),
                FadeIn(lab_ex), FadeIn(lab_pk), FadeIn(cr), run_time=0.9)
        self.at(W("R1", "accuracy") - 0.1, Indicate(lab_pk, color=WHITE, scale_factor=1.06), run_time=0.8)
        # Circumscribe draws its own outline; Indicate would re-add the filled frames above the paper images and hide them
        self.at(W("R1", "compared") - 0.1, *[Circumscribe(f, color=WHITE, buff=0.02, stroke_width=3) for f in (ex.frame, pk.frame)], run_time=0.9)
        self.at(W("R1", "closed") - 0.25, Indicate(lab_ex, color=WHITE, scale_factor=1.06), run_time=0.8)
        rel = M(r"\text{relative error} = \frac{\lVert \hat E - E \rVert}{\lVert E \rVert}", 44, LOSS).move_to([0, -1.85, 0])
        self.at(W("R1", "fraction") - 0.35, Write(rel), run_time=1.2)

        # R2: error bars by array size
        ax = Axes(x_range=[0, 4, 1], y_range=[0, 10, 1], x_length=7.4, y_length=4.2,
                  axis_config={"color": GREY_B, "stroke_width": 2, "include_tip": False, "include_ticks": False}).move_to([-1.6, 0.55, 0])
        groups = ["2{\\times}2", "4{\\times}4", "8{\\times}8", "16{\\times}16"]
        xl = VGroup(*[M(g, 34).next_to(ax.c2p(i + 0.5, 0), DOWN, buff=0.18) for i, g in enumerate(groups)])
        yl = VGroup(*[Tex(f"{v}\\,\\%", font_size=34, color=GREY_B).next_to(ax.c2p(0, v), LEFT, buff=0.15) for v in (0, 5, 10)])
        new_v = [1.55, 1.62, 2.71, 9.43]; old_v = [2.37, 2.22]
        bw = 0.5
        new_b = VGroup(*[Rectangle(width=bw, height=ax.c2p(0, v)[1] - ax.c2p(0, 0)[1]).set_stroke(width=0).set_fill(NEW, 0.9)
                         .move_to(ax.c2p(i + 0.5, 0) + (0.42 * RIGHT if i < 2 else 0), aligned_edge=DOWN) for i, v in enumerate(new_v)])
        old_b = VGroup(*[Rectangle(width=bw, height=ax.c2p(0, v)[1] - ax.c2p(0, 0)[1]).set_stroke(width=0).set_fill(OLD, 0.9)
                         .move_to(ax.c2p(i + 0.5, 0) + 0.42 * LEFT, aligned_edge=DOWN) for i, v in enumerate(old_v)])
        new_t = VGroup(*[Tex(f"{v:.2f}", font_size=34, color=NEW).next_to(b, UP, buff=0.1) for v, b in zip(new_v, new_b)])
        old_t = VGroup(*[Tex(f"{v:.2f}", font_size=34, color=OLD).next_to(b, UP, buff=0.1) for v, b in zip(old_v, old_b)])
        for t_ in [*new_t, *old_t]: t_.add_background_rectangle(color=BG, opacity=1, buff=0.05)
        thr = DashedLine(ax.c2p(0, 3), ax.c2p(4, 3), dash_length=0.1).set_stroke(WHITE, 2)
        thr_l = Tex(r"3\,\%", font_size=34, color=WHITE).next_to(ax.c2p(4, 3), RIGHT, buff=0.12)
        leg = VGroup(VGroup(Square(0.26).set_stroke(width=0).set_fill(NEW, 0.9), T("PE-EK-PINN", 34, NEW)).arrange(RIGHT, buff=0.15),
                     VGroup(Square(0.26).set_stroke(width=0).set_fill(OLD, 0.9), T("direct PE-PINN", 34, OLD)).arrange(RIGHT, buff=0.15)
                     ).arrange(DOWN, aligned_edge=LEFT, buff=0.2).move_to([4.4, 1.75, 0])
        ytitle = Tex("relative error", font_size=34, color=GREY_B).next_to(ax.c2p(0, 10), UP, buff=0.22).align_to(ax, LEFT)
        self.at(S1("R1") + 0.1, FadeOut(Group(ex, pk, lab_ex, lab_pk, rel)),
                cr.animate.become(credit(r"data: Zhang, Ye \& Ma (2026), Table 3").move_to([4.3, 3.3, 0])),
                Create(ax), FadeIn(xl), FadeIn(yl), FadeIn(ytitle), FadeIn(leg[0]), run_time=0.55)
        self.at(W("R2", "dipole") - 0.2, LaggedStart(*[GrowFromEdge(b, DOWN) for b in new_b], lag_ratio=0.2),
                LaggedStart(*[FadeIn(t) for t in new_t], lag_ratio=0.2), run_time=1.3)
        self.at(W("R2", "three") - 0.1, Create(thr), FadeIn(thr_l), run_time=0.7)
        self.at(W("R2", "eight") - 0.15, *[Indicate(b, color=WHITE, scale_factor=1.08) for b in new_b[:3]], run_time=0.9)
        self.at(W("R2", "both") - 0.2, FadeIn(leg[1]), LaggedStart(*[GrowFromEdge(b, DOWN) for b in old_b], lag_ratio=0.25),
                LaggedStart(*[FadeIn(t) for t in old_t], lag_ratio=0.25), run_time=1.0)
        # cumulative training time where both were trained (Table 3)
        tt = VGroup()
        for g, a, b in [("2{\\times}2", "47 min", "1 h 08"), ("4{\\times}4", "1 h 14", "4 h 28")]:
            tt.add(VGroup(M(g + ":", 34), Tex(a, font_size=34, color=NEW), Tex("vs", font_size=34, color=GREY_B),
                          Tex(b, font_size=34, color=OLD)).arrange(RIGHT, buff=0.16))
        tt.arrange(DOWN, aligned_edge=LEFT, buff=0.2)
        tt_note = Tex(r"training time, all stages", font_size=34, color=GREY_B)
        VGroup(tt_note, tt).arrange(DOWN, aligned_edge=LEFT, buff=0.22).move_to([4.55, -1.15, 0])
        self.at(W("R2", "faster") - 0.3, FadeIn(tt_note), LaggedStart(*[FadeIn(t, shift=0.1 * DOWN) for t in tt], lag_ratio=0.3), run_time=0.9)
        self.at(W("R2", "accurate") - 0.1, *[Indicate(b, color=WHITE) for b in new_b[:2]], run_time=0.8)
        self.r2_group = VGroup(ax, xl, yl, new_b, old_b, new_t, old_t, thr, thr_l, leg, ytitle, tt, tt_note, cr)

        # R3: few smooth envelopes vs a tangle of coupled branches
        head = T(r"the authors' likely explanation", 40, WHITE).move_to([0, 3.2, 0])
        # left: four smooth envelopes, each driving one copy of the frozen kernel
        lx = -3.6
        envs = VGroup()
        for i in range(4):
            y = 1.9 - i * 0.95
            c = FunctionGraph(lambda x, i=i: 0.22 * np.sin(1.3 * x + i) + 0.1 * np.cos(0.7 * x - i), x_range=[-1.6, 1.6, 0.05])
            c.set_stroke(ENVELOPE, 4).move_to([lx - 0.6, y, 0])
            k = VGroup(Square(0.42).set_stroke(NEW, 2.5).set_fill(NEW, 0.15), lock_icon(0.2)).move_to([lx + 1.75, y, 0])
            k[1].move_to(k[0].get_corner(UR) + 0.02 * UP)
            envs.add(VGroup(c, MathTex(r"\times", font_size=40).move_to([lx + 1.25, y, 0]), k))
        lt = T(r"a handful of smooth envelopes", 36, ENVELOPE).move_to([lx, -1.9, 0])
        # right: many tangled branches all meeting at one equation
        rx = 3.4
        hub = VGroup(Circle(radius=0.95).set_stroke(PDE, 2.5).set_fill(BG, 1), M(r"\nabla^2 E + k^2 E", 34, PDE)).move_to([rx, 0.45, 0])
        rng = np.random.default_rng(3)
        branches = VGroup()
        for i in range(32):
            a = rng.uniform(0, 2 * PI); r0 = rng.uniform(1.6, 2.3)
            start = hub.get_center() + r0 * np.array([np.cos(a) * 1.25, np.sin(a) * 0.72, 0])
            mid = hub.get_center() + rng.uniform(0.5, 1.4) * np.array([np.cos(a + rng.uniform(-1.4, 1.4)), np.sin(a + rng.uniform(-1.4, 1.4)), 0])
            p = VMobject().set_points_smoothly([start, mid, hub.get_center() + 0.95 * normalize(mid - hub.get_center() + 1e-6)])
            p.set_stroke(NEW if i % 2 else OLD, 2, 0.75)
            branches.add(p)
        rt = T(r"many branches, coupled", 36, OLD).move_to([rx, -1.9, 0])
        self.at(S1("R2") + 0.1, FadeOut(self.r2_group), FadeIn(head), LaggedStart(*[FadeIn(e, shift=0.15 * RIGHT) for e in envs], lag_ratio=0.1),
                run_time=0.55)
        self.at(W("R3", "level") - 0.1, LaggedStart(*[Indicate(e[2], color=WHITE, scale_factor=1.12) for e in envs], lag_ratio=0.15), run_time=1.0)
        self.at(W("R3", "handful") - 0.3, FadeIn(lt), LaggedStart(*[Indicate(e[0], color=ENVELOPE, scale_factor=1.06) for e in envs], lag_ratio=0.15),
                run_time=1.2)
        self.at(W("R3", "untangling") - 0.25, LaggedStart(*[Create(b) for b in branches], lag_ratio=0.03), FadeIn(rt), FadeIn(hub), run_time=1.5)
        self.bring_to_front(hub)
        jit = ValueTracker(0)
        base_pts = [b.points.copy() for b in branches]

        def wob(m):
            s = jit.get_value()
            for b, bp in zip(m, base_pts):
                n = len(bp); w = np.sin(np.linspace(0, PI, n))[:, None] * 0.12 * np.sin(6 * s + np.arange(n)[:, None] * 0.0 + hash(id(b)) % 7)
                b.points = bp + np.c_[w, w * 0.6, np.zeros_like(w)]
        branches.add_updater(wob)
        self.at(W("R3", "compete") - 0.2, jit.animate(rate_func=linear).set_value(2.2), Indicate(hub, color=LOSS, scale_factor=1.1), run_time=1.6)
        branches.clear_updaters()
        self.r3_group = VGroup(head, envs, lt, hub, branches, rt)

    # ------------------------------------------------------------ R4-R8: rotation, the cross and the star
    def rotation(self):
        fh = 4.7; fc = np.array([-3.75, 0.55, 0])
        ph = ValueTracker(0.0)
        fl = Field(load_field("line"), px=760, gamma=0.6)
        line_img = live2(fl, ph, fh, speed=2 * PI * 0.4, op=0.0).move_to(fc)
        tag = Tex(r"exact field, 2\,$\lambda$ line source", font_size=34, color=DIM).next_to(line_img, UP, buff=0.15)
        self.add(line_img)
        self.at(S1("R3") + 0.1, FadeOut(self.r3_group), line_img.op.animate.set_value(1), FadeIn(tag), run_time=0.55)
        self.until(W("R4", "rotation") - 0.4)
        rot = Arc(radius=0.55, start_angle=-PI / 4, angle=1.5 * PI).add_tip(tip_length=0.18).set_stroke(WHITE, 3).set_color(WHITE)
        rot.move_to([3.4, 0.6, 0])
        rot_l = T("rotation", 40).next_to(rot, DOWN, buff=0.2)
        self.play(Create(rot), FadeIn(rot_l), run_time=0.9)

        # zoom inset: the segment, 2 lambda, ten point kernels
        zsq = Square(m_to_units(4 * LAM_M, fh)).set_stroke(WHITE, 2).move_to(fc)
        inset = RoundedRectangle(corner_radius=0.08, width=5.7, height=4.0).set_stroke(GREY_B, 2).set_fill("#0b0b0b", 1).move_to([3.45, 0.55, 0])
        zl = VGroup(Line(zsq.get_corner(UR), inset.get_corner(UL)), Line(zsq.get_corner(DR), inset.get_corner(DL))).set_stroke(GREY_B, 1.5, 0.7)
        seg_len = 3.6
        seg = Line(LEFT * seg_len / 2, RIGHT * seg_len / 2).set_stroke(SRC, 8).move_to(inset.get_center() + 0.15 * DOWN)
        br = Brace(seg, DOWN, buff=0.25, color=WHITE); br_l = M(r"2\lambda", 36).next_to(br, DOWN, buff=0.1)
        zoom_t = Tex("zoomed in", font_size=34, color=DIM).next_to(inset.get_corner(UL), DR, buff=0.15)
        self.at(W("R4", "radiating") - 0.1, FadeOut(rot), FadeOut(rot_l), Create(zsq), Create(zl), FadeIn(inset), FadeIn(zoom_t), run_time=0.6)
        self.at(W("R4", "segment") - 0.2, Create(seg), run_time=0.5)
        self.at(W("R4", "two") - 0.1, GrowFromCenter(br), FadeIn(br_l), run_time=0.7)
        self.at(W("R4", "line") - 0.15, Indicate(seg, color=SRC, scale_factor=1.05), run_time=0.7)
        kd = VGroup(*[Dot(seg.point_from_proportion((i + 0.5) / 10), radius=0.085, color=KERNEL) for i in range(10)])
        kd_l = Tex(r"10 point kernels", font_size=36, color=KERNEL).next_to(seg, UP, buff=0.35)
        self.at(W("R4", "ten") - 0.2, LaggedStart(*[GrowFromCenter(d) for d in kd], lag_ratio=0.08), FadeIn(kd_l), run_time=1.0)

        # R5: freeze, rotate a copy → cross; field becomes the cross
        lk = lock_icon(0.42).next_to(seg, UP, buff=0.12).shift(1.25 * RIGHT)
        self.at(W("R5", "perpendicular") - 0.3, FadeOut(kd), FadeOut(kd_l), FadeOut(br), FadeOut(br_l), run_time=0.6)
        self.at(W("R5", "frozen") - 0.1, FadeIn(lk, scale=0.6), seg.animate.set_stroke(FROZEN, 8), run_time=0.6)
        seg2 = seg.copy()
        fc_ = Field(load_field("cross"), px=760, gamma=0.6)
        cross_img = live2(fc_, ph, fh, op=0.0).move_to(fc)
        tag2 = Tex(r"exact field, cross of two lines", font_size=34, color=DIM).move_to(tag)
        self.add(seg2)
        self.at(W("R5", "cross") - 0.55, Rotate(seg2, PI / 2), FadeOut(lk), run_time=0.9)
        self.add(cross_img); self.bring_to_front(zsq, zl, inset, zoom_t, seg, seg2)
        self.play(cross_img.op.animate.set_value(1), line_img.op.animate.set_value(0), FadeTransform(tag, tag2), run_time=0.8)
        self.remove(line_img); line_img.clear_updaters()
        # error bars replace the inset contents
        bars_c = np.array([3.4, 0.6, 0])
        x_l = 1.0; scale = 3.9 / 13.3
        b_old = hbar(13.3 * scale, 0.42, OLD).move_to([x_l + 13.3 * scale / 2, 1.05, 0])
        b_new = hbar(3.34 * scale, 0.42, NEW).move_to([x_l + 3.34 * scale / 2, -0.3, 0])
        l_old = Tex(r"direct PE-PINN, 20 kernels", font_size=34, color=OLD).next_to(b_old, UP, buff=0.12, aligned_edge=LEFT)
        l_new = Tex(r"PE-EK-PINN, 2 kernels", font_size=34, color=NEW).next_to(b_new, UP, buff=0.12, aligned_edge=LEFT)
        v_old = Tex(r"13.3\,\%", font_size=36, color=OLD).next_to(b_old, RIGHT, buff=0.12)
        v_new = Tex(r"3.34\,\%", font_size=36, color=NEW).next_to(b_new, RIGHT, buff=0.12)
        err_t = Tex(r"relative error, cross", font_size=34, color=GREY_B).move_to([3.45, 2.15, 0])
        self.at(W("R5", "directly") - 0.3, FadeOut(VGroup(seg, seg2, zoom_t, zsq, zl)), FadeIn(err_t), FadeIn(l_old), GrowFromEdge(b_old, LEFT), FadeIn(v_old), run_time=0.9)
        self.at(W("R5", "error") - 0.1, FadeIn(l_new), GrowFromEdge(b_new, LEFT), FadeIn(v_new), run_time=0.9)
        q_br = BraceBetweenPoints(b_new.get_corner(DL), b_new.get_corner(DR), DOWN, color=NEW)
        q_l = Tex(r"$\approx 1/4$", font_size=36, color=NEW).next_to(q_br, DOWN, buff=0.08)
        self.at(W("R5", "quarter") - 0.2, GrowFromCenter(q_br), FadeIn(q_l), run_time=0.7)
        self.r5_bars = VGroup(b_old, b_new, l_old, l_new, v_old, v_new, err_t, q_br, q_l)

        # R6: training time for the cross (Table 4)
        s = 4.4 / 193.3
        tb_old = hbar(193.3 * s, 0.42, OLD).move_to([x_l + 193.3 * s / 2, 1.05, 0])
        tb_new = hbar(16.5 * s, 0.42, NEW).move_to([x_l + 16.5 * s / 2, -0.3, 0])
        tb_base = hbar(97.1 * s, 0.42, NEW, 0.4).move_to([x_l + 16.5 * s + 97.1 * s / 2, -0.3, 0])
        tl_old = Tex(r"direct PE-PINN: 3 h 13 min", font_size=34, color=OLD).next_to(tb_old, UP, buff=0.12, aligned_edge=LEFT)
        tl_new = Tex(r"PE-EK-PINN stage: 16 min", font_size=34, color=NEW).next_to(tb_new, UP, buff=0.12, aligned_edge=LEFT)
        x117 = M(r"\times 11.7", 40, WHITE).next_to(tb_new, RIGHT, buff=0.2)
        tt = Tex(r"training time, cross", font_size=34, color=GREY_B).move_to(err_t)
        base_l = Tex(r"+ learning the line: 1 h 37 min", font_size=34, color=NEW).next_to(tb_base, DOWN, buff=0.12, aligned_edge=LEFT)
        x17 = M(r"\times 1.7", 40, WHITE).next_to(tb_base, RIGHT, buff=0.2)
        self.at(S0("R6") - 0.25, FadeOut(self.r5_bars), FadeIn(tt), run_time=0.5)
        self.play(GrowFromEdge(tb_old, LEFT), FadeIn(tl_old), GrowFromEdge(tb_new, LEFT), FadeIn(tl_new), run_time=0.9)
        self.at(W("R6", "twelve") - 0.1, FadeIn(x117, scale=1.3), run_time=0.6)
        self.at(W("R6", "included") - 0.35, FadeOut(x117), GrowFromEdge(tb_base, LEFT), FadeIn(base_l), run_time=0.9)
        self.at(W("R6", "factor") - 0.2, FadeIn(x17, scale=1.3), run_time=0.6)
        self.r6 = VGroup(tb_old, tb_new, tb_base, tl_old, tl_new, tt, base_l, x17)

        # R7: the star, and the trained-square subtlety
        fs = Field(load_field("star"), px=760, gamma=0.6)
        star_img = live2(fs, ph, fh, op=0.0).move_to(fc)
        tag3 = Tex(r"exact field, star of five lines", font_size=34, color=DIM).move_to(tag2)
        self.at(W("R7", "five") - 0.35, FadeOut(self.r6), FadeIn(inset), FadeIn(zsq), FadeIn(zl), run_time=0.5)
        sc = 13.0                                       # units per metre inside the inset
        pts = pentagram_segments(sc)
        star_segs = VGroup(*[Line(a, b).set_stroke(SRC, 7) for a, b in pts]).move_to(inset.get_center())
        ref = Line(LEFT * LAM_M * sc, RIGHT * LAM_M * sc).set_stroke(FROZEN, 7).move_to(inset.get_center())
        self.add(ref)
        self.play(LaggedStart(*[ReplacementTransform(ref.copy(), s_) for s_ in star_segs], lag_ratio=0.18), FadeOut(ref), run_time=1.3)
        self.add(star_img); self.bring_to_front(zsq, zl, inset, star_segs)
        self.at(W("R7", "star") - 0.2, star_img.op.animate.set_value(1), cross_img.op.animate.set_value(0), FadeTransform(tag2, tag3), run_time=0.8)
        self.remove(cross_img); cross_img.clear_updaters()
        # the domain diagram (kernel's own frame), 0.6 units per metre
        u = 0.6; dc = np.array([3.4, 0.45, 0])
        self.at(W("R7", "subtlety") - 0.2, FadeOut(star_segs), FadeOut(inset), FadeOut(zsq), FadeOut(zl), run_time=0.6)
        trained = Square(2 * 2.5 * u).set_stroke(NEW, 3.5).move_to(dc)
        tr_l = Tex(r"line kernel trained on $\pm 2.5$ m", font_size=34, color=NEW).move_to([3.4, 3.2, 0])
        self.play(Create(trained), FadeIn(tr_l), run_time=0.8)
        dom = Square(2 * 2.5 * u).set_stroke(WHITE, 3).move_to(dc)
        self.at(W("R7", "rotating") - 0.15, Rotate(dom, 36 * DEGREES), run_time=1.3)
        out = Difference(dom, trained).set_stroke(width=0).set_fill(LOSS, 0.6)
        reach = Circle(radius=3.53 * u).set_stroke(LOSS, 1.5, 0.6).move_to(dc)
        reach_l = Tex(r"rotated coordinates reach $\pm 3.53$ m", font_size=34, color=LOSS).move_to([3.0, -2.05, 0])
        self.at(W("R7", "outside") - 0.2, FadeIn(out), FadeIn(reach_l), run_time=0.8)
        self.at(W("R7", "trained") - 0.2, Indicate(trained, color=WHITE, scale_factor=1.03), run_time=0.7)

        # R8: extrapolation is unreliable; retrain the line on ±3.6 m
        q_mark = Tex(r"?", font_size=60, color=WHITE)
        qs = VGroup(*[q_mark.copy().move_to(dc + 1.78 * np.array([np.cos(a), np.sin(a), 0])) for a in np.radians([81, 171, 261, 351])])
        self.at(W("R8", "beyond") - 0.2, LaggedStart(*[FadeIn(qm, scale=1.5) for qm in qs], lag_ratio=0.12), run_time=0.8)
        big = Square(2 * 3.6 * u).set_stroke(NEW, 3.5).move_to(dc)
        big_l = Tex(r"retrained on $\pm 3.6$ m (57.6\,$\lambda$)", font_size=34, color=NEW).move_to(tr_l)
        self.at(W("R8", "retrained") - 0.2, FadeOut(qs), ReplacementTransform(trained.copy(), big), FadeTransform(tr_l, big_l),
                trained.animate.set_stroke(NEW, 2, 0.35), out.animate.set_fill(LOSS, 0.15), run_time=1.1)
        self.at(W("R8", "larger") - 0.1, Indicate(big, color=WHITE, scale_factor=1.02), FadeOut(reach_l), run_time=0.7)
        cost = VGroup(
            Tex(r"wider line kernel: 2 h 22 min, 7.56\,\% error", font_size=34, color=NEW),
            Tex(r"star (5 kernels): 39 min stage, 6.32\,\% error", font_size=34, color=NEW),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.16)
        cost.move_to([-3.75, -1.55, 0])
        cost_bg = back(cost, 0.88)
        self.at(W("R8", "cost") - 0.3, FadeIn(cost_bg), FadeIn(cost, shift=0.1 * UP), star_img.dimv.animate.set_value(0.55), run_time=0.8)
        self.rot_group = Group(star_img, tag3, trained, dom, out, reach, big, big_l, cost_bg, cost)

    # ------------------------------------------------------------ R9: the cross arrays
    def cross_arrays(self):
        names = ["xline_peek", "xcross_peek", "x2_peek", "x4_peek"]
        labs = [r"0.5\,$\lambda$ line", "cross", r"$2{\times}2$ crosses", r"$4{\times}4$ crosses"]
        times = ["43 min (base)", "16 min", "32 min", "32 min"]
        errs = [r"6.39\,\%", r"4.18\,\%", r"5.07\,\%", r"5.90\,\%"]
        cards = Group()
        for i, n in enumerate(names):
            c = crop_card(n, 2.45).move_to([-4.65 + i * 3.1, 1.15, 0])
            cards.add(c)
        arrows = VGroup(*[Arrow(cards[i].get_right(), cards[i + 1].get_left(), buff=0.06, stroke_width=4, color=NEW,
                                max_tip_length_to_length_ratio=0.45) for i in range(3)])
        labT = VGroup(*[Tex(l, font_size=36, color=WHITE).next_to(c, UP, buff=0.14) for l, c in zip(labs, cards)])
        timT = VGroup(*[Tex(t, font_size=34, color=NEW if i else OLD).next_to(c, DOWN, buff=0.18) for i, (t, c) in enumerate(zip(times, cards))])
        errT = VGroup(*[Tex(e, font_size=34, color=LOSS).next_to(t, DOWN, buff=0.12) for e, t in zip(errs, timT)])
        cr = credit(r"PE-EK-PINN predictions: Zhang, Ye \& Ma (2026), Fig.~6, Table 5").move_to([0, -2.1, 0])
        self.at(S1("R8") + 0.05, FadeOut(self.rot_group), FadeIn(cards[0], shift=0.15 * RIGHT), FadeIn(labT[0]), FadeIn(cr), run_time=0.55)
        self.at(W("R9", "deeper") - 0.1, Indicate(labT[0], color=WHITE, scale_factor=1.08), run_time=0.7)
        self.at(W("R9", "crosses") - 0.2, GrowArrow(arrows[0]), FadeIn(cards[1], shift=0.15 * RIGHT), FadeIn(labT[1]), run_time=0.8)
        self.at(W("R9", "arrays") - 0.2, GrowArrow(arrows[1]), FadeIn(cards[2], shift=0.15 * RIGHT), FadeIn(labT[2]),
                GrowArrow(arrows[2]), FadeIn(cards[3], shift=0.15 * RIGHT), FadeIn(labT[3]), run_time=1.1)
        self.at(W("R9", "constant") - 0.3, LaggedStart(*[FadeIn(t, shift=0.1 * UP) for t in timT], lag_ratio=0.15), run_time=1.0)
        self.at(W("R9", "errors") - 0.1, LaggedStart(*[FadeIn(e, shift=0.1 * UP) for e in errT], lag_ratio=0.15), run_time=1.0)
        self.at(W("R9", "four") - 0.1, LaggedStart(*[Indicate(e, color=WHITE, scale_factor=1.15) for e in errT[1:]], lag_ratio=0.3), run_time=1.6)
        self.r9_group = Group(cards, arrows, labT, timT, errT, cr)

    # ------------------------------------------------------------ X1-X4: limits
    def limits(self):
        head = T(r"limits, in the paper's own words", 44, WHITE).move_to([0, 3.15, 0])
        # a frozen kernel with a flaw, inherited up two levels
        def kbox(s, with_lock=True):
            b = Square(s).set_stroke(NEW, 2.5).set_fill(NEW, 0.12)
            g = VGroup(b)
            if with_lock: g.add(lock_icon(min(0.32, s * 0.4)).move_to(b.get_corner(UR) + np.array([-0.02, 0.02, 0]) * s))
            return g
        k0 = kbox(0.9).move_to([-4.4, 0.4, 0])
        flaw = Dot(radius=0.09, color=LOSS).move_to(k0.get_center() + np.array([-0.15, -0.12, 0]))
        k0l = M(r"K^{(0)}", 40, NEW).next_to(k0, DOWN, buff=0.2)
        lvl1 = VGroup(*[kbox(0.62, False).move_to([-1.35 + dx, 0.4 + dy, 0]) for dx in (-0.36, 0.36) for dy in (0.36, -0.36)])
        f1 = VGroup(*[Dot(radius=0.065, color=LOSS).move_to(b.get_center() + np.array([-0.1, -0.08, 0])) for b in lvl1])
        env1 = SurroundingRectangle(lvl1, buff=0.12, corner_radius=0.06).set_stroke(ENVELOPE, 3)
        k1l = M(r"K^{(1)}", 40, NEW).next_to(env1, DOWN, buff=0.2)
        lvl2 = VGroup(*[kbox(0.3, False).move_to([2.95 + dx * 0.36, 0.4 + dy * 0.36, 0]) for dx in (-1.5, -0.5, 0.5, 1.5) for dy in (1.5, 0.5, -0.5, -1.5)])
        f2 = VGroup(*[Dot(radius=0.045, color=LOSS).move_to(b.get_center() + np.array([-0.05, -0.04, 0])) for b in lvl2])
        env2 = SurroundingRectangle(lvl2, buff=0.12, corner_radius=0.06).set_stroke(ENVELOPE, 3)
        k2l = M(r"K^{(2)}", 40, NEW).next_to(env2, DOWN, buff=0.2)
        a1 = Arrow(k0.get_right(), env1.get_left(), buff=0.15, color=GREY_B, stroke_width=4)
        a2 = Arrow(env1.get_right(), env2.get_left(), buff=0.15, color=GREY_B, stroke_width=4)
        self.at(S1("R9") + 0.1, FadeOut(self.r9_group), FadeIn(head, shift=0.1 * DOWN), FadeIn(k0), FadeIn(k0l), FadeIn(lvl1), FadeIn(k1l),
                FadeIn(lvl2), FadeIn(k2l), run_time=0.7)
        self.at(S0("X1") + 0.1, GrowArrow(a1), run_time=0.7)
        self.play(GrowArrow(a2), run_time=0.7)
        self.at(W("X1", "limits") - 0.2, Indicate(head, color=WHITE, scale_factor=1.04), run_time=0.8)
        self.at(W("X1", "important") - 0.2, Indicate(k0, color=WHITE, scale_factor=1.15), run_time=0.7)
        self.at(W("X1", "inherited") - 0.25, FadeIn(flaw, scale=2), run_time=0.5)
        self.play(ReplacementTransform(VGroup(*[flaw.copy() for _ in range(4)]), f1), run_time=0.7)
        self.play(ReplacementTransform(VGroup(*[f1[i % 4].copy() for i in range(16)]), f2), run_time=0.7)
        env_l = Tex(r"envelopes act only from outside", font_size=34, color=ENVELOPE).move_to([0.8, -1.85, 0])
        self.at(W("X1", "corrected") - 0.4, Create(env1), Create(env2), FadeIn(env_l), run_time=0.9)
        self.play(Indicate(f2, color=LOSS, scale_factor=1.4), Indicate(f1, color=LOSS, scale_factor=1.4), run_time=0.9)
        self.x1 = VGroup(k0, flaw, k0l, lvl1, f1, env1, k1l, lvl2, f2, env2, k2l, a1, a2, env_l)

        # X2: 9.43 % and the single-centre absorbing boundary
        big = VGroup(M(r"16{\times}16:", 48, SRC), Tex(r"9.43\,\% error", font_size=48, color=LOSS)).arrange(RIGHT, buff=0.25).move_to([-3.6, 1.0, 0])
        dc = np.array([3.1, 0.2, 0]); D = 4.2
        dom = Square(D).set_stroke(BC, 5).move_to(dc)
        arr = VGroup(*[dipole_glyph(0.055).move_to(dc + np.array([(i - 7.5), (j - 7.5), 0]) * (D / 40)) for i in range(16) for j in range(16)])
        dom_l = Tex(r"absorbing boundary", font_size=34, color=BC).next_to(dom, UP, buff=0.12)
        f16 = Field(load_field("array16"), px=560, gamma=0.6, mask=grid_mask("array16", 560))
        ph2 = ValueTracker(0.0)
        dom_field = live2(f16, ph2, D, speed=2 * PI * 0.4, op=0.0).move_to(dc)
        dom_field.dimv.set_value(0.5)
        f_tag = Tex(r"exact field", font_size=34, color=DIM).next_to(dom, DOWN, buff=0.12)
        self.add(dom_field)
        self.at(S1("X1") + 0.1, FadeOut(self.x1), FadeIn(big, shift=0.1 * UP), dom_field.op.animate.set_value(1), Create(dom), FadeIn(arr),
                FadeIn(f_tag), run_time=0.55)
        self.at(W("X2", "nine") - 0.2, Indicate(big[1], color=WHITE, scale_factor=1.08), run_time=0.8)
        self.at(W("X2", "largest") - 0.2, Indicate(arr, color=WHITE, scale_factor=1.1), run_time=0.9)
        self.at(W("X2", "absorbing") - 0.2, FadeIn(dom_l), Indicate(dom, color=WHITE, scale_factor=1.02), run_time=0.8)
        ctr = Dot(dc, radius=0.08, color=WHITE)
        tgt = [dc + np.array([D / 2, 0.9, 0]), dc + np.array([D / 2, -1.7, 0]), dc + np.array([-1.2, D / 2, 0]), dc + np.array([0.9, -D / 2, 0]),
               dc + np.array([D / 2, D / 2, 0]), dc + np.array([-D / 2, -0.5, 0])]
        rays = VGroup(*[DashedLine(dc, p, dash_length=0.1).set_stroke(WHITE, 3.5) for p in tgt])
        c_l = Tex(r"assumes waves leave from one centre", font_size=34, color=WHITE).move_to([-3.6, -0.35, 0])
        corner = dc + np.array([-7.5, -7.5, 0]) * (D / 40)
        real = VGroup(*[Line(corner, p).set_stroke(SRC, 3.5) for p in tgt[:4]])
        r_l = Tex(r"but the array is wide", font_size=34, color=SRC).next_to(c_l, DOWN, buff=0.25)
        self.at(W("X2", "single") - 0.4, FadeIn(ctr), LaggedStart(*[Create(r) for r in rays], lag_ratio=0.1), FadeIn(c_l),
                dom_field.dimv.animate.set_value(0.32), run_time=1.0)
        self.play(LaggedStart(*[Create(r) for r in real], lag_ratio=0.1), FadeIn(r_l), run_time=0.9)
        self.x2 = Group(dom_field, f_tag, big, dom, arr, dom_l, ctr, rays, c_l, real, r_l)

        # X3: uniform medium; a known hierarchy
        lc = np.array([-3.4, 0.25, 0]); rc = np.array([3.4, 0.25, 0])
        lbox = RoundedRectangle(corner_radius=0.08, width=5.8, height=3.8).set_stroke(GREY_B, 2).move_to(lc)
        rbox = RoundedRectangle(corner_radius=0.08, width=5.8, height=3.8).set_stroke(GREY_B, 2).move_to(rc)
        lt = T("uniform medium", 38).next_to(lbox, UP, buff=0.12)
        rt = T("known hierarchy", 38).next_to(rbox, UP, buff=0.12)
        fsmall = Field(load_field("dipole"), px=300, gamma=0.6, mask=grid_mask("dipole", 300))
        tile = Group(field_image(fsmall, 1.25), SurroundingRectangle(Square(1.25), buff=0).set_stroke(NEW, 2.5))
        tile[1].move_to(tile[0])
        tile.move_to(lc + np.array([-1.9, 0.85, 0]))
        glass = Rectangle(width=1.7, height=1.75).set_stroke(GREY_A, 2).set_fill(GREY_A, 0.2).move_to(lc + np.array([1.85, -0.85, 0]))
        glass_l = Tex("glass", font_size=34, color=GREY_A).next_to(glass, UP, buff=0.08)
        ok = Tex(r"\checkmark", font_size=52, color=ENVELOPE)
        self.at(S1("X2") + 0.05, FadeOut(self.x2), Create(lbox), FadeIn(lt), FadeIn(tile), Create(rbox), FadeIn(rt), run_time=0.6)
        self.at(W("X3", "reuse") - 0.05, Indicate(tile, color=WHITE, scale_factor=1.06), run_time=0.8)
        self.at(W("X3", "uniform") - 0.3, Indicate(lt, color=WHITE, scale_factor=1.08), run_time=0.8)
        t2 = tile.copy()
        self.at(W("X3", "shifting") - 0.3, t2.animate.shift(1.75 * RIGHT), run_time=0.8)
        ok1 = ok.copy().next_to(t2, RIGHT, buff=0.25)
        self.play(FadeIn(ok1, scale=1.4), run_time=0.4)
        t3 = tile.copy().move_to(lc + np.array([-1.9, -0.85, 0]))
        self.play(FadeIn(glass), FadeIn(glass_l), FadeIn(t3), run_time=0.6)
        x_no = Tex(r"$\times$", font_size=60, color=LOSS)
        self.play(t3.animate.shift(3.0 * RIGHT), run_time=0.8)
        xm = x_no.copy().next_to(t3, LEFT, buff=0.3)
        self.play(FadeIn(xm, scale=1.4), run_time=0.4)
        # right: a regular array vs a random layout
        reg = VGroup(*[dipole_glyph(0.12).move_to(rc + np.array([-1.5 + 0.38 * i, 0.95 - 0.36 * j, 0])) for i in range(4) for j in range(4)])
        rng = np.random.default_rng(11)
        rnd = VGroup(*[dipole_glyph(0.12).rotate(rng.uniform(0, PI)).move_to(rc + np.array([0.55 + rng.uniform(0, 1.9), rng.uniform(-1.55, 1.2), 0]))
                       for _ in range(16)])
        sq_reg = VGroup(*[Square(0.36 * 2).set_stroke(NEW, 2).move_to(rc + np.array([-1.5 + 0.38 * (2 * a + 0.5), 0.95 - 0.36 * (2 * b + 0.5), 0]))
                          for a in range(2) for b in range(2)])
        ok2 = ok.copy().move_to(rc + np.array([-0.93, -1.3, 0]))
        x2m = x_no.copy().move_to(rc + np.array([1.5, -1.45, 0]))
        self.at(W("X3", "hierarchy") - 0.3, FadeIn(reg), Indicate(rt, color=WHITE, scale_factor=1.08), run_time=0.8)
        self.at(W("X3", "known") - 0.05, Create(sq_reg), FadeIn(ok2, scale=1.4), run_time=0.8)
        self.at(W("X3", "without") - 0.3, FadeIn(rnd, lag_ratio=0.05), run_time=0.8)
        self.at(W("X3", "nothing") - 0.3, FadeIn(x2m, scale=1.4), run_time=0.5)
        self.x3 = Group(lbox, rbox, lt, rt, tile, t2, ok1, glass, glass_l, t3, xm, reg, rnd, sq_reg, ok2, x2m)

        # X4: complementary routes
        xs = [-4.4, 0, 4.4]; y = 0.55
        ic1 = VGroup(Square(2.0).set_stroke(WHITE, 2.5), Line([0, 1, 0], [0, -1, 0]).set_stroke(WHITE, 2), Line([-1, 0, 0], [1, 0, 0]).set_stroke(WHITE, 2)).move_to([xs[0], y, 0])
        col = VGroup(*[Rectangle(width=0.32, height=0.32).set_stroke(GREY_A, 2) for _ in range(5)]).arrange(DOWN, buff=0.04)
        row = VGroup(*[Rectangle(width=0.32, height=0.32).set_stroke(GREY_A, 2) for _ in range(5)]).arrange(RIGHT, buff=0.04)
        ic2 = VGroup(col, M(r"\otimes", 40), row).arrange(RIGHT, buff=0.2).move_to([xs[1], y, 0])
        ic3 = VGroup(*[VGroup(Square(0.85).set_stroke(NEW, 2.5).set_fill(NEW, 0.12), dipole_glyph(0.2)) for _ in range(4)]).arrange_in_grid(2, 2, buff=0.12).move_to([xs[2], y, 0])
        n1 = VGroup(T("subdomains", 38), T("exploit locality", 34, DIM)).arrange(DOWN, buff=0.12).next_to(ic1, DOWN, buff=0.3)
        n2 = VGroup(T("separable networks", 38), T("exploit low-rank structure", 34, DIM)).arrange(DOWN, buff=0.12).next_to(ic2, DOWN, buff=0.3).align_to(n1, UP)
        n3 = VGroup(T("PE-EK-PINN", 38, NEW), T("exploits repetition", 34, DIM)).arrange(DOWN, buff=0.12).next_to(ic3, DOWN, buff=0.3).align_to(n1, UP)
        n2.move_to([xs[1], n2.get_center()[1], 0]); n3.move_to([xs[2], n3.get_center()[1], 0]); n1.move_to([xs[0], n1.get_center()[1], 0])
        pl = VGroup(M("+", 60).move_to([(xs[0] + xs[1]) / 2, y, 0]), M("+", 60).move_to([(xs[1] + xs[2]) / 2, y, 0]))
        head2 = T(r"complementary ways to scale PINNs", 44).move_to(head)
        self.at(S1("X3") + 0.1, FadeOut(self.x3), FadeTransform(head, head2), FadeIn(ic3, shift=0.1 * UP), FadeIn(n3[0]), run_time=0.55)
        self.at(W("X4", "approach") - 0.2, Indicate(ic3, color=WHITE, scale_factor=1.08), run_time=0.8)
        self.at(W("X4", "complementary") - 0.2, FadeIn(ic2, shift=0.1 * UP), FadeIn(ic1, shift=0.1 * UP), FadeIn(pl), run_time=0.9)
        self.at(W("X4", "scaling") - 0.1, FadeIn(n2[0]), Indicate(ic2, color=WHITE, scale_factor=1.05), run_time=0.8)
        self.at(W("X4", "subdomains") - 0.3, FadeIn(n1[0]), Indicate(ic1, color=WHITE, scale_factor=1.05), run_time=0.8)
        self.at(W("X4", "locality") - 0.2, FadeIn(n1[1]), FadeIn(n2[1]), Indicate(ic1, color=WHITE, scale_factor=1.05), run_time=0.8)
        self.at(W("X4", "repetition") - 0.2, FadeIn(n3[1]), Indicate(ic3, color=NEW, scale_factor=1.06), run_time=0.9)
        self.x4 = VGroup(head2, ic1, ic2, ic3, n1, n2, n3, pl)

    # ------------------------------------------------------------ Z1-Z2: the return and the end card
    def close(self):
        self.at(S1("X4") + 0.3, FadeOut(self.x4), run_time=0.6)
        H = 8.0
        f = Field(load_field("array16_wide"), px=1920, gamma=0.6, mask=grid_mask("array16_wide", 1920, wide=True))
        ph = ValueTracker(0.0)
        img = live2(f, ph, H, speed=2 * PI * 0.4, op=0.0)
        lam_u = m_to_units(LAM_M, H)
        glyphs = VGroup(*[dipole_glyph(0.35 * lam_u).move_to([(i - 7.5) * lam_u, (j - 7.5) * lam_u, 0]) for i in range(16) for j in range(16)])
        grad = VGroup(*[Rectangle(width=14.4, height=0.08).set_stroke(width=0).set_fill(BLACK, min(1, (k / 20) ** 1.2))
                        .move_to([0, -2.2 - 0.08 * k, 0]) for k in range(23)])
        self.add(img, glyphs, grad); glyphs.set_opacity(0)
        self.at(S0("Z1") - 0.6, img.op.animate.set_value(1), glyphs.animate.set_opacity(1), run_time=1.5)
        # nested squares grown from one corner dipole: 1 → 2x2 → 4x4 → 8x8 → 16x16
        corner = np.array([-8 * lam_u, -8 * lam_u, 0])
        sqs = VGroup()
        for n in (1, 2, 4, 8, 16):
            s = Square(n * lam_u).set_stroke(NEW, 4 if n > 1 else 5).move_to(corner + np.array([n * lam_u / 2, n * lam_u / 2, 0]))
            sqs.add(s)
        backing = VGroup(*[s.copy().set_stroke(BLACK, 9, 0.6) for s in sqs])
        self.at(W("Z1", "cascade") - 0.1, FadeIn(backing[0]), Create(sqs[0]), run_time=0.6)
        t = W("Z1", "four") - 0.1
        for i in range(1, 5):
            self.at(t + (i - 1) * 0.5, FadeIn(backing[i]), Create(sqs[i]), run_time=0.5)
        self.at(W("Z1", "single") + 0.05, Indicate(sqs[0], color=WHITE, scale_factor=2.2), run_time=0.9)
        eq = M(r"\nabla^2 E + k^2 E = 0", 52, PDE).move_to([0, 3.25, 0])
        eqb = back(eq, 0.75, 0.2)
        self.at(W("Z1", "helmholtz") - 0.25, FadeIn(eqb), Write(eq), *[Indicate(s, color=WHITE, scale_factor=1.0) for s in sqs], run_time=1.1)
        # Z2
        self.at(W("Z2", "reusable") - 0.2, FadeOut(eq), FadeOut(eqb), LaggedStart(*[s.animate.set_stroke(NEW, 7) for s in sqs], lag_ratio=0.15), run_time=1.0)
        self.play(*[s.animate.set_stroke(NEW, 4) for s in sqs], run_time=0.6)
        card = VGroup(
            Tex(r"Paper", font_size=34, color=DIM),
            Tex(r"H.~Zhang, F.~Ye, C.~Ma", font_size=40, color=WHITE),
            Tex(r"\textit{PE-EK-PINN: Physics Embedding with Evolving Kernel}", font_size=38, color=WHITE),
            Tex(r"\textit{for Scalable Physics-Informed Neural Networks}", font_size=38, color=WHITE),
            Tex(r"arXiv:2609.38023 (2026)", font_size=38, color=NEW),
        ).arrange(DOWN, buff=0.16).move_to([0, 1.55, 0])
        note1 = VGroup(Tex(r"Fields shown are exact solutions computed for this film;", font_size=34, color=DIM),
                       Tex(r"network results are the paper's own.", font_size=34, color=DIM)).arrange(DOWN, buff=0.1).next_to(card, DOWN, buff=0.5)
        dl = Tex(r"made with Lucida", font_size=36, color=WHITE).next_to(note1, DOWN, buff=0.45)
        # the picture stays through Z2's last clause; the end card owns the ~9 s tail after the voice
        self.at(W("Z2", "assembled") - 0.2, *[Indicate(s, color=WHITE, scale_factor=1.0) for s in sqs], run_time=1.2)
        self.at(S1("Z2") + 0.25, img.dimv.animate.set_value(0.1), FadeOut(glyphs), FadeOut(sqs), FadeOut(backing), run_time=1.0)
        self.play(FadeIn(card, shift=0.1 * UP), run_time=0.9)
        self.play(FadeIn(note1), FadeIn(dl), run_time=0.8)

    def build(self):
        self.counting()
        self.chart()
        self.accuracy()
        self.rotation()
        self.cross_arrays()
        self.limits()
        self.close()
