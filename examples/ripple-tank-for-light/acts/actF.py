"""Act F — field lines, the callback, credits (F1–F2, 277.63–311.14 s).

F1: the z-cut crystal (three-fold symmetry) rotates by 30 degrees and with it the direction of the field that is sampled;
an oscillating field vector shows that direction; the two measured component movies (Fig 4A, 4B, recoloured) combine
into the authors' own vector-field reconstruction (Fig 4C, shown as published), and a glow runs along the flake's edge.
F2: the measured standing waves (Fig 2A) beside the opening water ripple tank; the light one grows; a violet simulation
grid gets its ground truth; the field movie glows. End card (no speech) with the team, the paper and the credits.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kit import *
from PIL import Image

CRYSTAL_C = np.array([0.0, 0.55, 0.0])
TH1 = 18 * DEGREES                      # sampled direction at the first crystal angle (schematic)
DTH = 30 * DEGREES                      # the paper's two angles are 30 degrees apart
HOLD = 0.42                             # seconds per measured frame in the loops (one cycle ~ 2.5 s)


def mtex(s_, fs=26, color=DIM):
    """Tex on one line (\\mbox stops LaTeX from wrapping long credit lines)."""
    return Tex(r"\mbox{" + s_ + "}", font_size=fs, color=color)


def credit(what, fs=26):
    m = mtex(what + r" \textperiodcentered\ Ashoka, Lim, Rao \& Zimin, arXiv:2603.02362 (CC BY 4.0)", fs)
    if m.width > 13.0: m.scale_to_fit_width(13.0)
    return m


def crystal_glyph(r=1.7):
    """The z-cut crystal seen face-on: a hexagon with a three-fold motif (triangle of atoms around a centre)."""
    hexa = RegularPolygon(6, radius=r).set_stroke(GREEN, 3).set_fill(GREEN, 0.07)
    tri = RegularPolygon(3, radius=r * 0.52).set_stroke(GREEN, 2, 0.75).rotate(PI / 2 - PI / 2)
    atoms = VGroup(*[Dot(tri.get_vertices()[k], radius=0.075, color=GREEN) for k in range(3)])
    bonds = VGroup(*[Line(ORIGIN, tri.get_vertices()[k]).set_stroke(GREEN, 1.6, 0.55) for k in range(3)])
    core = Dot(ORIGIN, radius=0.06, color=GREEN)
    inner = RegularPolygon(6, radius=r * 0.86).set_stroke(GREEN, 1.0, 0.35)
    return VGroup(hexa, inner, bonds, tri, atoms, core)


def pol_arrow(theta, L=4.1, color=WHITE, op=1.0, width=4):
    d = np.array([np.cos(theta), np.sin(theta), 0])
    a = DoubleArrow(-d * L / 2, d * L / 2, buff=0, stroke_width=width, tip_length=0.22, max_tip_length_to_length_ratio=0.2)
    a.set_color(color).set_opacity(op)
    return a


def png_frames(paths, up=3, dim=0.93):
    out = []
    for p in paths:
        im = Image.open(p).convert("RGB")
        im = im.resize((im.width * up, im.height * up), Image.BICUBIC)
        a = np.asarray(im).astype(np.float32) * dim
        rgba = np.concatenate([a, np.full(a.shape[:2] + (1,), 255, np.float32)], -1)
        out.append(np.clip(rgba, 0, 255).astype(np.uint8))
    return out


def delay_labels(times, fs=34, color=WHITE):
    return VGroup(*[Tex(rf"$t = {t:.2f}$ fs", font_size=fs, color=color) for t in times])


def show_index(labels, idx):
    for k, m in enumerate(labels): m.set_opacity(1.0 if k == idx else 0.0)


def alpha_vt(img, a0=1.0):
    """A ValueTracker that scales a LIVE image's alpha every frame (Flipbook / SimImage re-render their pixels each frame,
    so set_opacity / FadeIn would be overwritten or would freeze the movie). Add after .track(scene)."""
    vt = ValueTracker(a0)

    def upd(m, dt):
        a = vt.get_value()
        if a >= 0.999: return
        arr = m.pixel_array.copy()
        arr[..., 3] = (arr[..., 3].astype(np.float32) * max(a, 0.0)).astype(np.uint8)
        m.pixel_array = arr
    img.add_updater(upd)
    img.vt = vt
    return vt


def live(builder):
    """An .animate move/scale that keeps the mobject's updaters running (so a movie keeps playing while it moves)."""
    a = builder.build() if hasattr(builder, "build") else builder
    a.suspend_mobject_updating = False
    return a


def sim_grid(w=2.7, n=9, color=SIM):
    box = RoundedRectangle(corner_radius=0.08, width=w, height=w).set_stroke(color, 2.4).set_fill(PANEL, 0.9)
    lines = VGroup()
    for k in range(1, n):
        x = -w / 2 + k * w / n
        lines.add(Line([x, -w / 2, 0], [x, w / 2, 0]).set_stroke(color, 1.1, 0.45))
        lines.add(Line([-w / 2, x, 0], [w / 2, x, 0]).set_stroke(color, 1.1, 0.45))
    fl = mask_outline(flake_mask(), width=w * 0.95, sigma=2.0, stroke=2.2, color=color)
    return VGroup(box, lines, fl)


class ActF(ActScene):
    ACT = "F"

    def build(self):
        self.f1()
        self.f2()
        self.end_card()

    # ------------------------------------------------------------ F1: rotate the crystal, two recordings, field lines
    def f1(self):
        C = CRYSTAL_C
        cry = crystal_glyph().move_to(C)
        ghost = pol_arrow(TH1, op=0.0).move_to(C)
        arr = pol_arrow(TH1).move_to(C)
        arr_glow = pol_arrow(TH1, width=14, color=WHITE, op=0.12).move_to(C)
        cap = Tex(r"z-cut BBO crystal, seen from above", font_size=34, color=DIM).next_to(cry, DOWN, buff=0.42)
        grp = VGroup(cry, arr_glow, arr)
        self.play(FadeIn(cry, scale=0.94), FadeIn(arr), FadeIn(arr_glow), FadeIn(cap), run_time=0.7)

        # 'rotating the crystal' 278.48: crystal and sampled direction turn by 30 degrees; the old direction stays as a ghost
        self.add(ghost)
        ghost.set_opacity(0.32)
        self.until(W("F1", "rotating") - 0.05)
        self.play(Rotate(grp, DTH, about_point=C), run_time=1.4, rate_func=smooth)
        arc = Arc(radius=1.42, start_angle=TH1, angle=DTH, arc_center=C).set_stroke(WHITE, 3)
        mid = TH1 + DTH / 2
        lab30 = Tex(r"$30^\circ$", font_size=38).move_to(C + 1.92 * np.array([np.cos(mid + 0.08), np.sin(mid + 0.08), 0]))
        self.play(Create(arc), FadeIn(lab30), run_time=0.5)

        # 'selects which direction of oscillation' 280.44-281.84: the field vector oscillates along the chosen direction
        self.until(W("F1", "selects") - 0.1)
        self.play(arr_glow.animate.set_opacity(0.3), run_time=0.4)
        th2 = TH1 + DTH
        u2 = np.array([np.cos(th2), np.sin(th2), 0])
        t_osc = W("F1", "direction") - 0.15
        vec = Arrow(C, C + u2 * 0.01, buff=0, stroke_width=7, max_tip_length_to_length_ratio=0.3)

        def upd_vec(m, dt):
            t = self.now()
            a = 1.8 * np.sin(2 * PI * (t - t_osc) / 0.9) * min(1.0, max(0.0, (t - t_osc) / 0.3)) * min(1.0, max(0.0, (W("F1", "so") - 0.4 - t) / 0.3))
            col = FPOS if a >= 0 else FNEG
            if abs(a) < 0.05:
                m.become(Arrow(C, C + u2 * 0.05, buff=0, stroke_width=0).set_opacity(0))
            else:
                m.become(Arrow(C, C + u2 * a, buff=0, stroke_width=8, max_tip_length_to_length_ratio=0.32, tip_length=0.24).set_color(col))
        vec.add_updater(upd_vec)
        self.until(t_osc)
        self.add(vec)
        keyE = VGroup(Tex(r"$E>0$", font_size=34, color=FPOS), Tex(r"$E<0$", font_size=34, color=FNEG)).arrange(DOWN, buff=0.18, aligned_edge=LEFT)
        keyE.next_to(cry, RIGHT, buff=1.1).shift(UP * 0.3)
        self.play(FadeIn(keyE), run_time=0.4)

        # 'so two recordings' 283.84-284.52: the crystal moves to the corner, the two measured component movies appear
        t_loop = W("F1", "two") - 0.45
        FA = Flipbook(field_frames("f4A"), width=4.1, loop=(t_loop, HOLD)).track(self)
        FB = Flipbook(field_frames("f4B"), width=4.1, loop=(t_loop, HOLD)).track(self)
        FA.move_to([-2.45, 0.35, 0]); FB.move_to([2.45, 0.35, 0])
        frA, frB = frame_of(FA, FAINT, 1.4), frame_of(FB, FAINT, 1.4)
        sbA = scale_bar(FA, 2, PX_PER_UM["f4A"] * 4, n_px=FA.pixel_array.shape[1], fs=34)
        sbB = scale_bar(FB, 2, PX_PER_UM["f4B"] * 4, n_px=FB.pixel_array.shape[1], fs=34)
        dirA = pol_arrow(TH1, L=0.95, width=3).next_to(FA, UP, buff=0.2)
        dirB = pol_arrow(TH1 + DTH, L=0.95, width=3).next_to(FB, UP, buff=0.2)
        p30 = Tex(r"$+30^\circ$", font_size=34, color=WHITE).next_to(dirB, RIGHT, buff=0.15)
        dl = delay_labels(F4_T).move_to([0, 3.42, 0])
        dl.add_updater(lambda m, dt: show_index(m, FA.index_at(self.now())))
        credAB = credit("Fig. 4A, 4B, recoloured").move_to([0, -2.05, 0])        # directly under the images; bottom above y = -2.30
        vA, vB = alpha_vt(FA, 0.0), alpha_vt(FB, 0.0)
        self.until(W("F1", "so") - 0.3)
        vec.clear_updaters(); self.remove(vec)
        small = VGroup(cry, arr_glow, arr, ghost, arc, lab30)
        self.add(FA, FB)
        self.play(FadeOut(cap), FadeOut(keyE), small.animate.scale(0.3).move_to([-5.75, 2.95, 0]),
                  vA.animate.set_value(1.0), vB.animate.set_value(1.0), FadeIn(frA), FadeIn(frB), FadeIn(sbA), FadeIn(sbB),
                  FadeIn(dirA), FadeIn(dirB), FadeIn(p30), FadeIn(dl), FadeIn(credAB), run_time=0.65)

        # 'combine into moving field lines' 285.12-286.88: the two movies slide together into the authors' reconstruction
        self.until(W("F1", "combine") - 0.05)
        c4 = png_frames([DATA / f"f4C_{k}.png" for k in range(6)])
        FC = Flipbook(c4, width=4.45, loop=(t_loop, HOLD)).track(self)
        FC.move_to([0, 0.42, 0])
        frC = frame_of(FC, DIM, 1.6)
        credC = credit("Fig. 4C, the authors' reconstruction").move_to([0, -2.05, 0])   # same line as the 4A/4B credit
        dirC = VGroup(pol_arrow(TH1, L=0.95, width=3), pol_arrow(TH1 + DTH, L=0.95, width=3)).arrange(RIGHT, buff=0.35).next_to(frC, LEFT, buff=0.45).shift(UP * 1.4)
        vC = alpha_vt(FC, 0.0)
        self.add(FC)
        self.play(live(FA.animate.move_to(FC.get_center())), live(FB.animate.move_to(FC.get_center())),
                  vA.animate.set_value(0.0), vB.animate.set_value(0.0),
                  FadeOut(frA), FadeOut(frB), FadeOut(sbA), FadeOut(sbB), FadeOut(p30), FadeOut(credAB),
                  ReplacementTransform(VGroup(dirA, dirB), dirC),
                  vC.animate.set_value(1.0), FadeIn(frC), FadeIn(credC), run_time=0.95, rate_func=smooth)
        FA.clear_updaters(); FB.clear_updaters(); self.remove(FA, FB)
        dl.clear_updaters(); dl.add_updater(lambda m, dt: show_index(m, FC.index_at(self.now())))

        # 'flow around the edge of the flake' 287.84-289.36: a soft halo around the whole Fig 4C panel pulses once (neutral:
        # no line of our own over the data; the darkest regions of 4C's grey background are separate blobs, not an edge)
        self.until(W("F1", "flow") - 0.1)
        glow = VGroup(*[RoundedRectangle(corner_radius=0.06 + 0.5 * bf, width=FC.width + 2 * bf, height=FC.height + 2 * bf)
                        .move_to(FC).set_stroke(WHITE, w, 0.0).set_fill(opacity=0) for bf, w in ((0.05, 3.0), (0.13, 8.0), (0.25, 14.0))])
        self.add(glow)
        self.play(*[g.animate.set_stroke(opacity=o) for g, o in zip(glow, (0.85, 0.30, 0.12))], run_time=0.75, rate_func=smooth)
        self.play(*[g.animate.set_stroke(opacity=0.0) for g in glow], run_time=0.9, rate_func=smooth)

        # hand-off to F2
        self.f1_mobs = [small, frC, credC, dirC, dl, glow]
        self.FC, self.vC = FC, vC

    # ------------------------------------------------------------ F2: the callback
    def f2(self):
        t0 = S0("F2")
        # the opening tank, already full of waves wrapping the obstacle
        sim = ripple_tank(ny=216)
        tank = SimImage(sim, lambda s: water_rgba(s), width=6.0, t_start=t0 - 0.9, rate=60.0, prerun=520).track(self)
        tank.move_to([-3.4, 0.8, 0])
        rim = RoundedRectangle(corner_radius=0.06, width=tank.width + 0.08, height=tank.height + 0.08).move_to(tank).set_stroke("#6F8F94", 2)
        labW = VGroup(Tex("water", font_size=40, color=WATER),
                      Tex(r"centimetres $\cdot$ seconds $\cdot$ \textit{simulated}", font_size=34, color=DIM)).arrange(DOWN, buff=0.12)
        labW.next_to(tank, UP, buff=0.22)

        FL = Flipbook(field_frames("f2A"), width=3.3, loop=(t0 - 0.9, 0.3)).track(self)
        FL.move_to([3.45, 0.8, 0])
        frL = frame_of(FL, FAINT, 1.4)
        sbL = scale_bar(FL, 5, PX_PER_UM["f2A"] * 4, n_px=FL.pixel_array.shape[1], fs=34)
        labL = VGroup(Tex("light", font_size=40, color=WHITE),
                      Tex(r"micrometres $\cdot$ femtoseconds $\cdot$ \textit{measured}", font_size=34, color=DIM)).arrange(DOWN, buff=0.12)
        labL.next_to(frL, UP, buff=0.22)
        credL = VGroup(mtex("Fig. 2A, recoloured", 22), mtex(r"Ashoka et al., arXiv:2603.02362, CC BY 4.0", 22)).arrange(DOWN, buff=0.07)
        credL.next_to(frL, DOWN, buff=0.12)
        light = Group(FL, frL, sbL)

        # cross-fade F1 -> F2, finishing by the first word (291.10)
        self.until(t0 - 0.75)
        old = self.f1_mobs
        vT, vL = alpha_vt(tank, 0.0), alpha_vt(FL, 0.0)
        self.add(tank, FL)
        self.play(*[FadeOut(m) for m in old], self.vC.animate.set_value(0.0), vT.animate.set_value(1.0), FadeIn(rim), FadeIn(labW),
                  vL.animate.set_value(1.0), FadeIn(frL), FadeIn(sbL), FadeIn(labL), FadeIn(credL), run_time=0.7)
        self.FC.clear_updaters(); self.remove(self.FC)

        # 'keeping the wave' 291.50-292.14: the light glows once
        halo = radial_glow(6.2, 6.2, color=FPOS, strength=0.42).move_to(FL)
        halo.set_opacity(0)
        self.add(halo); self.bring_to_back(halo)
        self.until(W("F2", "keeping") - 0.05)
        self.play(halo.animate.set_opacity(0.85), run_time=0.7, rate_func=there_and_back)

        # 'this ripple tank of light' 294.38-295.58: the light one grows, the water dims
        self.until(W("F2", "this") - 0.05)
        light_all = Group(FL, frL, sbL)
        tgt_c, k = np.array([3.25, 0.7, 0]), 1.1
        h_new = frL.height * k
        self.play(live(light_all.animate.scale(k).move_to(tgt_c)),
                  labL.animate.move_to(tgt_c + UP * (h_new / 2 + 0.22 + labL.height / 2)),
                  credL.animate.move_to(tgt_c + DOWN * (h_new / 2 + 0.12 + credL.height / 2)),
                  halo.animate.move_to(tgt_c),
                  vT.animate.set_value(0.4), rim.animate.set_stroke(opacity=0.4), labW.animate.set_opacity(0.4),
                  run_time=1.1, rate_func=smooth)

        # 'gives simulations a ground truth' 296.42-297.90: the tank becomes a violet simulation grid, which gets a check
        grid = sim_grid().move_to([-3.4, 0.8, 0])
        labS = Tex("simulation", font_size=40, color=SIM).next_to(grid, UP, buff=0.25)
        self.until(W("F2", "simulations") - 0.45)
        self.play(vT.animate.set_value(0.0), FadeOut(rim), FadeOut(labW), FadeIn(grid, scale=0.96), FadeIn(labS), run_time=0.6)
        tank.clear_updaters(); self.remove(tank)
        self.until(W("F2", "ground") - 0.15)
        ar = Arrow(FL.get_left() + LEFT * 0.15, grid.get_right() + RIGHT * 0.15, buff=0.05, stroke_width=4,
                   max_tip_length_to_length_ratio=0.12).set_color(WHITE)
        chk = VMobject().set_points_as_corners([LEFT * 0.32 + UP * 0.02, DOWN * 0.26 + LEFT * 0.04, RIGHT * 0.42 + UP * 0.38])
        chk.set_stroke(WHITE, 8).move_to(grid.get_corner(UR) + DL * 0.05)
        chk_bg = Circle(radius=0.42).set_stroke(WHITE, 2.5).set_fill(BG, 0.9).move_to(chk)
        self.play(GrowArrow(ar), run_time=0.45)
        self.play(FadeIn(chk_bg, scale=0.7), Create(chk), run_time=0.45)

        # 'a new way of looking at materials' 299.62-301.46: the light moves to centre and glows
        self.until(W("F2", "new") - 0.35)
        self.play(FadeOut(grid), FadeOut(labS), FadeOut(ar), FadeOut(chk), FadeOut(chk_bg), FadeOut(labL), FadeOut(credL),
                  live(light_all.animate.scale(4.4 / FL.width).move_to([0, 0.95, 0])), halo.animate.move_to([0, 0.95, 0]).scale(1.2),
                  run_time=1.1, rate_func=smooth)
        cred2 = credit("Fig. 2A, recoloured", fs=24).next_to(light_all, DOWN, buff=0.14)
        self.play(FadeIn(cred2), run_time=0.4)
        self.until(W("F2", "materials") - 0.2)
        self.play(halo.animate.set_opacity(1.0), run_time=0.9)
        self.light_all, self.halo, self.cred2, self.FL, self.vL = light_all, halo, cred2, FL, vL

    # ------------------------------------------------------------ end card (302.4 - 311.14, no speech)
    def end_card(self):
        self.until(S1("F2") + 0.1)
        emblem_w = 2.15
        title = mtex("A Ripple Tank for Light", 66, WHITE).move_to([0, 0.86, 0])
        authors = mtex(r"Arjun Ashoka \textperiodcentered\ Juhwan Lim \textperiodcentered\ Akshay Rao \textperiodcentered\ Dmitry Zimin", 40, WHITE).move_to([0, -0.02, 0])
        affil = mtex(r"Cavendish Laboratory, University of Cambridge \textperiodcentered\ ETH Z\"urich", 34, DIM).move_to([0, -0.6, 0])
        paper = mtex(r"\textit{Electric Field Resolved Image Formation in a Widefield Optical Microscope}", 33, "#D8D8D8").move_to([0, -1.4, 0])
        arx = mtex(r"arXiv:2603.02362 (2026)", 32, DIM).move_to([0, -1.9, 0])
        c1 = mtex(r"Figures and data from the paper (CC BY 4.0), recoloured \textperiodcentered\ setup rendering: Ryo Mizuta Graphics", 27, DIM).move_to([0, -2.85, 0])
        c2 = mtex(r"Narration and music: ElevenLabs \textperiodcentered\ made with Lucida", 27, DIM).move_to([0, -3.27, 0])
        for m in (title, authors, affil, paper, c1):
            if m.width > 13.2: m.scale_to_fit_width(13.2)
        rule = Line(LEFT * 2.6, RIGHT * 2.6).set_stroke(DIM, 1.4, 0.6).move_to([0, -1.0, 0])
        # the field movie shrinks into an emblem above the title
        sb = self.light_all[2]
        emb = Group(self.light_all[0], self.light_all[1])
        self.play(FadeOut(self.cred2), FadeOut(sb), live(emb.animate.scale(emblem_w / self.FL.width).move_to([0, 2.5, 0])),
                  self.halo.animate.scale(0.45).move_to([0, 2.5, 0]).set_opacity(0.55), run_time=1.0, rate_func=smooth)
        # swap to a crop of the same frames without the blacked-out label corner (the emblem has no room for a scale bar)
        crop = Flipbook(field_frames("f2A", crop=(0.0, 0.78, 0.0, 0.78)), width=self.FL.width, loop=(S0("F2") - 0.9, 0.3)).track(self)
        crop.move_to(self.FL.get_center())
        vE = alpha_vt(crop, 0.0)
        self.add(crop)
        self.play(vE.animate.set_value(1.0), self.vL.animate.set_value(0.0), FadeIn(title, shift=UP * 0.12), run_time=0.8)
        self.play(FadeIn(authors), FadeIn(affil), run_time=0.7)
        self.play(Create(rule), FadeIn(paper), FadeIn(arx), run_time=0.7)
        self.play(FadeIn(c1), FadeIn(c2), run_time=0.6)
