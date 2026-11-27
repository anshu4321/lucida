"""Act E — the surprise (E1–E3, 234.61–277.63 s).

E1  one pixel's recording: carrier under its envelope, the fitted width (illustration); then the measured width map
    (Fig 3C) beside the FDTD width map (Fig 3I) on ONE common magma scale (100–1000 fs): the measurement varies, the
    simulation (refractive index fixed) sits near 240 fs everywhere.
E2  why not dispersion: a pulse is stretched by a long path through glass but crosses a micrometre sliver unchanged;
    the pulse's spectrum is narrow; so the material's electrons (a lattice of bound charges) are the suspects.
E3  the authors' hypothesis, illustrated: a standing wave drives a polarisation that keeps ringing after the drive has
    gone (envelopes E vs P, decay tau); then the honest open question: lost spectrum or a chirp, signal-to-noise limited.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kit import *

GLASS = "#9FB4C6"
FLAKEC = "#8A8F98"
ELEC = "#CFE8FF"


def gauss(t, t0, s):
    return np.exp(-0.5 * ((t - t0) / s) ** 2)


def chirped_packet(cx, cy, sigma, amp, lam=0.18, chirp=0.0, color=IMG, n=300, width=3.2):
    """A wave packet centred at (cx, cy): Gaussian envelope of width sigma, carrier wavelength lam, quadratic phase
    `chirp` (rad per unit^2): the local wavelength changes across the packet, as in a stretched (chirped) pulse."""
    s = np.linspace(-3.2 * sigma, 3.2 * sigma, n)
    y = amp * np.exp(-0.5 * (s / sigma) ** 2) * np.cos(2 * np.pi * s / lam + chirp * s ** 2)
    pts = [np.array([cx + a, cy + b, 0]) for a, b in zip(s, y)]
    core = VMobject().set_points_smoothly(pts).set_stroke(color, width)
    glow = core.copy().set_stroke(color, width * 3.2, 0.14)
    return VGroup(glow, core)


def pulse_schematic(ax, fw, per=46.0, n=2600):
    """One pixel's recording (illustration): a carrier (drawn far slower than the real 3.4 fs) under a Gaussian
    envelope of full width at half maximum `fw` (fs), lobes in the field colours, envelope in white."""
    sg = fw / 2.355
    env = lambda t: gauss(t, 0, sg)
    f = lambda t: env(t) * np.cos(2 * np.pi * t / per)
    fill = signed_fill(ax, f, (-680, 680), n=n, opacity=0.62)
    line = wave_path(ax, f, (-680, 680), WHITE, width=1.3, n=n).set_stroke(opacity=0.55)
    up = ax.plot(env, x_range=[-680, 680, 4], color=WHITE, stroke_width=3.6)
    dn = ax.plot(lambda t: -env(t), x_range=[-680, 680, 4], color=WHITE, stroke_width=3.6)
    return fill, line, up, dn


def width_marker(ax, fw):
    """Dashed drops from the half-maximum points to a double arrow above the pulse, labelled Delta t."""
    yb, yt = 0.5, 1.14
    l = DashedLine(ax.c2p(-fw / 2, yb), ax.c2p(-fw / 2, yt), dash_length=0.07).set_stroke(WHITE, 2, 0.8)
    r = DashedLine(ax.c2p(fw / 2, yb), ax.c2p(fw / 2, yt), dash_length=0.07).set_stroke(WHITE, 2, 0.8)
    arr = DoubleArrow(ax.c2p(-fw / 2, yt), ax.c2p(fw / 2, yt), buff=0, stroke_width=4, tip_length=0.16,
                      max_tip_length_to_length_ratio=0.3, color=WHITE)
    dots = VGroup(Dot(ax.c2p(-fw / 2, yb), radius=0.05, color=WHITE), Dot(ax.c2p(fw / 2, yb), radius=0.05, color=WHITE))
    lab = M(r"\Delta t", 44).next_to(arr, UP, buff=0.1)
    return VGroup(l, r, arr, dots, lab)


class ActE(ActScene):
    ACT = "E"

    def build(self):
        self.e1()
        self.e2()
        self.e3()

    # ------------------------------------------------------------------ E1
    def e1(self):
        ax = Axes(x_range=[-700, 700, 250], y_range=[-1.2, 1.2, 1], x_length=10.4, y_length=3.0,
                  axis_config={"color": DIM, "stroke_width": 2, "include_tip": False, "include_ticks": False}).move_to(UP * 0.55)
        ax.y_axis.set_opacity(0)
        tlab = Tex("time", font_size=34, color=DIM).next_to(ax.x_axis.get_right(), DOWN, buff=0.2).shift(LEFT * 0.3)
        tag = illus("one pixel, illustration (carrier drawn slower than the real 3.4 fs)").move_to(DOWN * 1.75)
        fw = ValueTracker(250.0)
        fill, line, up, dn = pulse_schematic(ax, 250.0)
        mark = width_marker(ax, 250.0)

        # fade in from black: axis, then the carrier sweeps in from the left (done before the first word at 235.46)
        self.until(self.T0 + 0.05)
        self.play(FadeIn(ax.x_axis), FadeIn(tlab), Create(line, rate_func=linear), FadeIn(fill, lag_ratio=0.02), run_time=0.75)
        self.at(W("E1", "surprise") - 0.05, Create(up), Create(dn), FadeIn(tag), run_time=0.7)
        self.at(W("E1", "width") - 0.15, FadeIn(mark, shift=DOWN * 0.08), run_time=0.45)

        # "which varies across the flake": the pulse breathes wider while the scene hands over to the maps
        pulse = VGroup(fill, line, up, dn, mark)

        def redraw(m, dt):
            f2, l2, u2, d2 = pulse_schematic(ax, fw.get_value())
            m.become(VGroup(f2, l2, u2, d2, width_marker(ax, fw.get_value())))
        self.remove(fill, line, up, dn, mark)
        self.add(pulse)
        pulse.add_updater(redraw)
        self.at(W("E1", "which") - 0.35, fw.animate.set_value(470.0), run_time=0.6, rate_func=smooth)
        pulse.clear_updaters()

        # the maps: measured (Fig 3C) and FDTD (Fig 3I), one common magma scale 100-1000 fs
        A = smooth_up(val("f3C"), 2, 0.8)
        B = smooth_up(val("f3I"), 2, 0.8)
        mL = img_mob(seq_rgba(A, "magma", 100, 1000), width=4.2).move_to(LEFT * 3.55 + UP * 0.42)
        mR = img_mob(seq_rgba(B, "magma", 100, 1000), height=4.2).move_to(RIGHT * 1.25 + UP * 0.42)
        fL, fR = frame_of(mL, DIM, 1.6), frame_of(mR, SIM, 2.0)
        tL = Tex("measured", font_size=38).next_to(mL, UP, buff=0.16)
        tR = Tex("simulation (FDTD)", font_size=38, color=SIM).next_to(mR, UP, buff=0.16)
        sbL = backed(scale_bar(mL, 5, PX_PER_UM["f3C"], 284, corner=DL, fs=32, buff=0.16), pad=0.07, opacity=0.55)
        sbR = backed(scale_bar(mR, 2, PX_PER_UM["f3I"], 225, corner=DL, fs=32, buff=0.16), pad=0.07, opacity=0.55)
        outR = contour_lines(val("f3G"), 0.5, width=mR.width, center=mR.get_center(), sigma=2.0, stroke=2.2, color=SIM, min_pts=40).set_stroke(opacity=0.85)
        grad = seq_rgba(np.linspace(1, 0, 256)[:, None] * np.ones((1, 4)), "magma", 0, 1)
        cb = img_mob(grad)
        cb.stretch_to_fit_width(0.3); cb.stretch_to_fit_height(3.6); cb.move_to(RIGHT * 4.55 + UP * 0.42)
        cbf = frame_of(cb, DIM, 1.2, r=0.0)
        ticks, nums = VGroup(), VGroup()
        for v in (200, 400, 600, 800, 1000):
            y = cb.get_bottom()[1] + (v - 100) / 900 * cb.height
            ticks.add(Line([cb.get_right()[0], y, 0], [cb.get_right()[0] + 0.12, y, 0]).set_stroke(DIM, 2))
            nums.add(Tex(str(v), font_size=34).next_to([cb.get_right()[0] + 0.12, y, 0], RIGHT, buff=0.1))
        cbt = Tex("width (fs)", font_size=34, color=DIM).next_to(cb, DOWN, buff=0.2).shift(RIGHT * 0.35)
        cbar = Group(cb, cbf, ticks, nums, cbt)
        y_sim = cb.get_bottom()[1] + (240 - 100) / 900 * cb.height
        simmark = Triangle(fill_opacity=1).set_stroke(width=0).set_fill(SIM, 1).scale(0.09).rotate(-PI / 2) \
            .move_to([cb.get_left()[0] - 0.14, y_sim, 0])
        credit = Tex(r"Figs.\,3C and 3I, re-plotted on a common scale\\ Ashoka, Lim, Rao \& Zimin, arXiv:2603.02362 (CC BY 4.0)",
                     font_size=26, color=DIM).move_to(LEFT * 1.25 + DOWN * 2.02)
        nfix = badge(r"$n$ fixed", SIM, fs=34).next_to(tR, RIGHT, buff=0.25)

        self.until(W("E1", "varies") - 0.1)                          # hand over while "varies across the flake"
        self.play(FadeOut(pulse, shift=UP * 0.4), FadeOut(ax.x_axis), FadeOut(tlab), FadeOut(tag),
                  FadeIn(Group(mL, fL)), FadeIn(cbar), run_time=0.75)
        self.add(sbL)
        self.at(W("E1", "measurement") - 0.25, FadeIn(tL, shift=DOWN * 0.08), FadeIn(sbL), FadeIn(credit), run_time=0.45)
        self.at(W("E1", "simulation") - 0.3, FadeIn(Group(mR, fR, sbR)), FadeIn(tR, shift=DOWN * 0.08), run_time=0.55)
        self.play(Create(outR), run_time=0.6)
        self.at(W("E1", "refractive") - 0.1, FadeIn(nfix, shift=LEFT * 0.1), run_time=0.45)
        self.at(W("E1", "fixed") - 0.1, FadeIn(simmark, shift=RIGHT * 0.1), Circumscribe(cb, color=SIM, buff=0.04,
                time_width=0.6), run_time=0.8)
        self.e1_mobs = [mL, fL, tL, sbL, mR, fR, tR, sbR, outR, cbar, simmark, credit, nfix]

    # ------------------------------------------------------------------ E2
    def e2(self):
        r1, r2 = 1.85, -0.45
        xa, xb = -3.0, 2.0
        block = Rectangle(width=xb - xa, height=1.2).move_to([(xa + xb) / 2, r1, 0]).set_stroke(GLASS, 2.2, 0.9).set_fill(GLASS, 0.11)
        sheen = Line(block.get_corner(UL) + RIGHT * 0.25 + DOWN * 0.18, block.get_corner(UL) + RIGHT * 1.6 + DOWN * 0.18).set_stroke(WHITE, 2, 0.25)
        lab1 = Tex(r"a long path through glass", font_size=34, color=DIM).next_to(block, UP, buff=0.14)
        xs = (xa + xb) / 2
        sliver = Rectangle(width=0.07, height=1.2).move_to([xs, r2, 0]).set_stroke(FLAKEC, 1.5).set_fill(FLAKEC, 0.95)
        lab2 = Tex(r"the flake, $\sim\!\mu$m", font_size=34, color=DIM).next_to(sliver, UP, buff=0.14)
        guide1 = DashedLine([-6.4, r1, 0], [6.4, r1, 0], dash_length=0.1).set_stroke(DIM, 1.2, 0.35)
        guide2 = DashedLine([-6.4, r2, 0], [6.4, r2, 0], dash_length=0.1).set_stroke(DIM, 1.2, 0.35)
        dlab = Tex("dispersion", font_size=40, color=WHITE).move_to(LEFT * 4.9 + UP * 3.25)
        tagd = illus().move_to(DOWN * 1.75 + RIGHT * 4.6)

        s0, lam, amp0 = 0.24, 0.18, 0.36
        vo, vi = 4.0, 2.8
        x0, x3 = -5.9, 4.3
        t1a = W("E2", "ordinary") + 0.1
        t1_in = t1a + (xa - x0) / vo
        t1_out = t1_in + (xb - xa) / vi
        t1b = t1_out + (x3 - xb) / vo
        Ld = (xb - xa) / np.sqrt(8.0)                             # sigma triples across the block

        def row1_state(t):
            if t <= t1_in: x = x0 + (t - t1a) * vo; d = 0.0
            elif t <= t1_out: x = xa + (t - t1_in) * vi; d = x - xa
            else: x = xb + (t - t1_out) * vo; d = xb - xa
            sg = s0 * np.sqrt(1 + (d / Ld) ** 2)
            return x, sg, amp0 * np.sqrt(s0 / sg), 9.0 * d / (xb - xa)

        t2a = W("E2", "because") + 0.15
        t2b = t2a + (x3 - x0) / vo

        def row2_x(t):
            return x0 + (min(max(t, t2a), t2b) - t2a) * vo

        p1 = chirped_packet(x0, r1, s0, amp0)
        p2 = chirped_packet(x0, r2, s0, amp0)

        def up1(m, dt):
            x, sg, a, c = row1_state(min(max(self.now(), t1a), t1b))
            m.become(chirped_packet(x, r1, sg, a, lam, c))

        def up2(m, dt):
            m.become(chirped_packet(row2_x(self.now()), r2, s0, amp0, lam))

        # hand over from the maps (E1 ends 246.34; E2 starts 247.04)
        self.until(S1("E1") + 0.05)
        self.play(*[FadeOut(m) for m in self.e1_mobs], FadeIn(VGroup(block, sheen, guide1, sliver, guide2)), run_time=0.6)
        p1.add_updater(up1); p2.add_updater(up2)
        self.add(p1)
        self.at(W("E2", "dispersion") - 0.2, FadeIn(dlab), FadeIn(lab1), FadeIn(tagd), run_time=0.5)
        self.at(t2a - 0.25, FadeIn(lab2), run_time=0.4)
        self.add(p2)
        mic = Circumscribe(sliver, color=WHITE, buff=0.12, time_width=0.7)
        self.at(W("E2", "micrometres") - 0.05, mic, run_time=0.8)
        self.until(t2b + 0.05)
        p1.clear_updaters(); p2.clear_updaters()

        # the spectrum: a narrow line at 1030 nm
        sax = Axes(x_range=[240, 340, 50], y_range=[0, 1.15, 1], x_length=8.4, y_length=2.7,
                   axis_config={"color": DIM, "stroke_width": 2, "include_tip": False},
                   x_axis_config={"tick_size": 0.07}, y_axis_config={"include_ticks": False}).move_to(UP * 0.55)
        sax.y_axis.set_opacity(0)
        nums = VGroup(*[Tex(str(v), font_size=34, color=WHITE).next_to(sax.c2p(v, 0), DOWN, buff=0.18) for v in (250, 300)])
        flab = Tex("frequency (THz)", font_size=34, color=DIM).next_to(sax.c2p(325, 0), DOWN, buff=0.18)
        peak = sax.plot(lambda f: gauss(f, 291, 2.4), x_range=[240, 340, 0.1], color=WHITE, stroke_width=3.5)
        area = sax.get_area(peak, x_range=[280, 302], color=INTEN, opacity=0.28)
        plab = Tex(r"1030 nm", font_size=34).next_to(sax.c2p(291, 1.0), UP, buff=0.12)
        spec = VGroup(sax.x_axis, nums, flab, area, peak, plab)
        self.at(W("E2", "spectrally") - 0.95, FadeOut(VGroup(block, sheen, guide1, sliver, guide2, lab1, lab2, dlab, p1, p2)),
                FadeIn(VGroup(sax.x_axis, nums, flab)), Create(peak), FadeIn(area), FadeIn(plab), run_time=0.75)

        # the material's electrons: a lattice of bound charges inside the flake, driven by a passing light wave
        self.lattice_setup()
        self.envelopes()
        self.at(W("E2", "points") - 0.35, FadeOut(spec), FadeIn(self.slab), FadeIn(self.atoms), FadeOut(tagd),
                run_time=0.55)
        self.t_travel = W("E2", "way") - 1.95
        self.bg.add_updater(self.bg_update); self.atoms.add_updater(self.atom_update)
        self.add(self.bg, self.atoms)
        self.bring_to_back(self.bg); self.bring_to_back(self.slab)
        elab = Tex("bound electrons", font_size=34, color=ELEC).next_to(self.slab, DOWN, buff=0.2).align_to(self.slab, LEFT)
        self.at(W("E2", "electrons") - 0.15, FadeIn(elab, shift=UP * 0.08), run_time=0.45)
        self.elab = elab
        self.tagd = illus().next_to(self.slab, DOWN, buff=0.2).align_to(self.slab, RIGHT)
        self.play(FadeIn(self.tagd), run_time=0.3)

    # the lattice (shared by E2 and E3)
    def lattice_setup(self):
        self.slab = RoundedRectangle(width=10.6, height=2.3, corner_radius=0.14).move_to(UP * 1.45) \
            .set_stroke(FLAKEC, 2).set_fill("#101318", 1)
        self.ax_x = np.linspace(-4.6, 4.6, 12)
        self.ax_y = [0.82, 1.45, 2.08]
        self.k = 2 * np.pi / 2.4
        self.w = self.k * 3.0
        atoms = VGroup()
        for y in self.ax_y:
            for x in self.ax_x:
                nuc = Dot([x, y, 0], radius=0.05, color="#6B7280")
                dip = Line([x, y, 0], [x, y + 0.001, 0]).set_stroke(FPOS, 3)
                el = glow_dot(ELEC, r=0.055).move_to([x, y, 0])
                atoms.add(VGroup(dip, nuc, el))
        self.atoms = atoms
        # background field band (the driving light), field palette, behind the atoms
        self.bw, self.bh = 10.5, 2.2
        self.gx = np.linspace(-self.bw / 2, self.bw / 2, 420)
        self.bg = img_mob(field_rgba(np.zeros((40, 420)), alpha="ramp"))
        self.bg.stretch_to_fit_width(self.bw); self.bg.stretch_to_fit_height(self.bh); self.bg.move_to(UP * 1.45)
        self.bg_opacity = 0.75

    def field_at(self, x, t):
        """Driving field on the lattice line at x (scene units), global time t."""
        if t < self.t_switch:
            xc = -9.0 + 3.0 * (t - self.t_travel)
            return gauss(x, xc, 2.0) * np.cos(self.k * x - self.w * t)
        # standing wave, on between E3 "standing" and drive_off
        return self.drive_env(t) * np.cos(self.k * x) * np.cos(self.w * t)

    def disp_at(self, x, t):
        """Electron displacement: instantaneous in E2; in E3 the polarisation keeps ringing after the drive (illustration
        of the authors' suggestion): amplitude r(t) = drive smoothed by an exponential decay of time tau."""
        if t < self.t_switch:
            return 0.2 * self.field_at(x, t)
        return 0.2 * self.resp_env(t) * np.cos(self.k * x) * np.cos(self.w * t - 0.5)

    def bg_update(self, m, dt):
        t = self.now()
        E = np.array([self.field_at(x, t) for x in self.gx])
        arr = np.tile(E[None, :], (40, 1))
        rgba = field_rgba(arr * 0.95, alpha="ramp")
        rgba[..., 3] = (rgba[..., 3] * self.bg_opacity).astype(np.uint8)
        m.pixel_array = rgba

    def atom_update(self, m, dt):
        t = self.now()
        for i, y in enumerate(self.ax_y):
            for j, x in enumerate(self.ax_x):
                a = m[i * len(self.ax_x) + j]
                d = self.disp_at(x, t)
                dip, nuc, el = a
                el.move_to([x, y + d, 0])
                dip.put_start_and_end_on([x, y, 0], [x, y + d + (1e-3 if abs(d) < 1e-3 else 0), 0])
                dip.set_stroke(FPOS if d >= 0 else FNEG, 3.2, min(1.0, abs(d) / 0.06))

    # ------------------------------------------------------------------ E3
    def envelopes(self):
        """Drive (standing wave on between E3 'standing' and 'flake') and the lingering response r(t) (tau = 1.25 s)."""
        self.t_switch = S0("E3")
        t_on0, t_on1 = W("E3", "standing") - 0.6, W("E3", "standing") + 0.5
        t_off0, t_off1 = W("E3", "flake") - 0.1, W("E3", "flake") + 0.6
        tau = 1.25
        ts = np.linspace(255.0, 280.0, 5001)
        drv = np.clip((ts - t_on0) / (t_on1 - t_on0), 0, 1) * np.clip((t_off1 - ts) / (t_off1 - t_off0), 0, 1)
        drv = drv ** 2 * (3 - 2 * drv)                                   # smoothstep edges
        dtg = ts[1] - ts[0]
        resp = np.zeros_like(drv)
        for i in range(1, len(ts)):                                     # dr/dt = (drive - r) / tau  (a lingering response)
            resp[i] = resp[i - 1] + dtg * (drv[i] - resp[i - 1]) / tau
        resp /= resp.max()
        self.drive_env = lambda t: float(np.interp(t, ts, drv))
        self.resp_env = lambda t: float(np.interp(t, ts, resp))
        self.env_t = (t_on0, t_on1, t_off0, t_off1, ts, resp)

    def e3(self):
        t_on0, t_on1, t_off0, t_off1, ts, resp = self.env_t

        # switch the lattice to a standing-wave drive (the travelling pulse has left by now)
        sugg = Tex(r"\textit{the authors' suggestion, illustrated}", font_size=30, color=DIM).next_to(self.slab, UP, buff=0.18).align_to(self.slab, LEFT)
        self.at(W("E3", "authors") - 0.1, FadeIn(sugg), FadeOut(self.tagd), run_time=0.5)
        swlab = Tex("standing wave", font_size=34, color=WHITE).next_to(self.slab, UP, buff=0.18).align_to(self.slab, RIGHT)
        self.at(W("E3", "standing") - 0.1, FadeIn(swlab), run_time=0.45)

        # the measured standing waves, for reference (Fig 2A)
        fb = Flipbook(field_frames("f2A"), width=1.75, loop=(W("E3", "standing"), 0.22)).track(self)
        fb.move_to(RIGHT * 5.6 + DOWN * 1.15)
        fbf = frame_of(fb, DIM, 1.2)
        fbl = Tex(r"measured, Fig.\,2A", font_size=28, color=DIM).next_to(fb, UP, buff=0.1)
        self.at(W("E3", "waves") - 0.2, FadeIn(Group(fb, fbf, fbl)), run_time=0.45)

        # time plot: drive envelope E and polarisation P (with carrier), revealed up to "now"
        pax = Axes(x_range=[t_on0 - 0.6, t_on0 + 7.6, 1], y_range=[-1.1, 1.1, 1], x_length=8.2, y_length=1.95,
                   axis_config={"color": DIM, "stroke_width": 2, "include_tip": False, "include_ticks": False}).move_to(DOWN * 1.33 + LEFT * 1.0)
        pax.y_axis.set_opacity(0)
        plab_t = Tex("time", font_size=34, color=DIM).next_to(pax.x_axis.get_right(), RIGHT, buff=0.12)
        lo, hi = t_on0 - 0.6, t_on0 + 7.6

        def plot_upto(t):
            t = min(max(t, lo + 0.05), hi)
            e = pax.plot(lambda x: self.drive_env(x), x_range=[lo, t, 0.02], color=WHITE, stroke_width=3)
            e = DashedVMobject(e, num_dashes=max(2, int(30 * (t - lo) / (hi - lo))), dashed_ratio=0.6)
            per = 0.42
            pf = lambda x: 0.92 * self.resp_env(x) * np.cos(2 * np.pi * (x - lo) / per)
            fill = signed_fill(pax, pf, (lo, t), n=max(20, int(700 * (t - lo) / (hi - lo))), opacity=0.7)
            env = pax.plot(lambda x: 0.92 * self.resp_env(x), x_range=[lo, t, 0.02], color=FPOS, stroke_width=3)
            return VGroup(fill, env, e)
        curves = plot_upto(lo + 0.05)
        curves.add_updater(lambda m, dt: m.become(plot_upto(self.now())))
        Elab = M("E", 40, color=WHITE).move_to(pax.c2p(t_on0 + 0.4, 1.05) + UP * 0.2)
        tP = W("E3", "polarisation") - 0.1
        Plab = M("P", 40, color=FPOS).move_to(pax.c2p(tP - 0.25, 0.92 * self.resp_env(tP - 0.25) + 0.24) + RIGHT * 0.1)
        self.at(W("E3", "drive") - 0.35, FadeIn(pax.x_axis), FadeIn(plab_t), FadeIn(Elab), FadeOut(self.elab), run_time=0.4)
        self.add(curves)
        self.at(W("E3", "polarisation") - 0.1, FadeIn(Plab, shift=UP * 0.06), run_time=0.4)

        # "takes time to fade": the decay of P after the drive has gone
        t_a = t_off1
        t_b = float(ts[np.argmax((ts > t_off1) & (resp < 0.25))])
        y_tau = 0.92 * self.resp_env(t_a) + 0.15
        tarr = Arrow(pax.c2p(t_a, y_tau), pax.c2p(t_b, y_tau * 0.45 + 0.1), buff=0, stroke_width=4, tip_length=0.16,
                     color=FPOS, max_tip_length_to_length_ratio=0.25)
        taul = M(r"\tau", 40, color=FPOS).next_to(tarr.get_center(), UR, buff=0.06)
        self.at(W("E3", "takes") - 0.05, GrowArrow(tarr), FadeIn(taul), run_time=0.6)

        # the honest open question
        self.until(W("E3", "though") - 0.55)
        curves.clear_updaters(); fb.freeze()
        self.atoms.clear_updaters(); self.bg.clear_updaters()
        old = [self.slab, self.atoms, self.bg, sugg, swlab, pax.x_axis, plab_t, curves, Elab, Plab, tarr, taul, fb, fbf, fbl]
        crd = card(10.8, 4.9, color=DIM, fill=0.95).move_to(UP * 0.6)
        title = Tex("an open question", font_size=44).move_to(crd.get_top() + DOWN * 0.48)
        # left: lost spectrum (a spectral line that narrows); right: a chirp (the local wavelength sweeps)
        lax = Axes(x_range=[-4, 4, 1], y_range=[0, 1.1, 1], x_length=3.4, y_length=1.3,
                   axis_config={"color": DIM, "stroke_width": 2, "include_tip": False, "include_ticks": False}).move_to(LEFT * 2.75 + UP * 0.75)
        lax.y_axis.set_opacity(0)
        spec_w = ValueTracker(1.25)
        spec = always_redraw(lambda: lax.plot(lambda f: gauss(f, 0, spec_w.get_value()), x_range=[-4, 4, 0.02], color=WHITE, stroke_width=3.5))
        spec_area = always_redraw(lambda: lax.get_area(lax.plot(lambda f: gauss(f, 0, spec_w.get_value()), x_range=[-4, 4, 0.02]),
                                                       x_range=[-4, 4], color=INTEN, opacity=0.22))
        ltxt = Tex("spectral loss?", font_size=38).next_to(lax, DOWN, buff=0.22)
        rcx, rcy = 2.75, 0.75
        chirp = ValueTracker(0.0)
        pk = always_redraw(lambda: chirped_packet(rcx, rcy, 0.52, 0.5, lam=0.34, chirp=chirp.get_value()))
        rtxt = Tex("chirp?", font_size=38).next_to(ltxt, RIGHT, buff=0).set_x(rcx)
        orr = Tex("or", font_size=40, color=DIM).move_to(UP * 0.75)
        rng = np.random.default_rng(7)
        nx_ = np.linspace(-3.6, 3.6, 260)
        noise = 0.16 * np.sin(2 * np.pi * nx_ / 0.9) * np.exp(-0.5 * (nx_ / 1.6) ** 2) + 0.11 * rng.standard_normal(len(nx_))
        ntr = VMobject().set_points_as_corners([np.array([x, -1.05 + y, 0]) for x, y in zip(nx_, noise)]).set_stroke(DIM, 2, 0.9)
        ntxt = Tex("signal-to-noise", font_size=34, color=DIM).next_to(ntr, DOWN, buff=0.12)
        self.play(*[FadeOut(m) for m in old], FadeIn(crd), FadeIn(title), run_time=0.55)
        self.play(FadeIn(VGroup(lax.x_axis, spec_area, spec, ltxt)), FadeIn(orr), FadeIn(VGroup(pk, rtxt)), run_time=0.5)
        self.at(W("E3", "signal") - 0.15, Create(ntr), FadeIn(ntxt), run_time=0.7)
        self.at(W("E3", "spectrum") - 0.45, spec_w.animate.set_value(0.55), Circumscribe(ltxt, color=WHITE, buff=0.08), run_time=0.9)
        self.at(W("E3", "chirp") - 0.55, chirp.animate.set_value(6.5), Circumscribe(rtxt, color=WHITE, buff=0.08), run_time=0.9)
        spec.clear_updaters(); spec_area.clear_updaters(); pk.clear_updaters()
