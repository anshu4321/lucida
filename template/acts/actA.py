"""Act A — DEMO (a 3D scene with lumen). Replace it with the film's own act; keep the patterns.

It shows the patterns every lumen act uses:
  * a GLPlate whose camera cam(t) and picture draw(t, st) are PURE functions of global time t (motion = ramp());
  * the plate is the bottom layer and fades through its alpha (add_plate / dim_plate / swap_plates / clear_to);
  * a label that lands on its spoken word and follows a 3D point (follow);
  * the honesty tag on every 3D drawing (tag3d), a qualifier at readable size (qual), the title typography (title_block).
Render: ./render.sh A -q (preview, 480p15), ./render.sh A (1080p60).  Never call self.finish(): construct() does.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kit import *

_U, _V = np.meshgrid(np.linspace(-5.5, 5.5, 140), np.linspace(-3.2, 3.2, 80), indexing="ij")


def height(x, y, t, amp=1.0):
    """A travelling ring wave on a sheet of light (world units; z is up). Pure function of t."""
    r = np.hypot(x + 1.2, y)
    return amp * 0.32 * np.sin(2.1 * r - 2.4 * t) * np.exp(-0.16 * r * r) + 0.05 * np.sin(0.7 * x + 0.4 * t)


def crest(t):
    """A point riding the wave (the bead, and the anchor of its label)."""
    x, y = -1.2 + 1.6 * np.cos(0.25 * t), 1.6 * np.sin(0.25 * t)
    return np.array([x, y, height(x, y, t) + 0.06])


class ActA(ActScene):
    ACT = "A"

    def build(self):
        T0 = self.T0
        A1, A2 = ACT_INFO["A"]["lines"][:2]
        w_first = LINES[A1]["words"][0]["key"]
        t_ray = W(A1, "real")                        # cue words come from the line's own text (python3 words.py A1)
        t_title = S0(A2)

        def cam(t):                                  # a slow orbit that settles a little lower over the line
            return orbit(-62 + 2.2 * (t - T0), 26 - 8 * ramp(t, T0, T0 + 12), 11.5, (0.0, 0.0, -0.2))

        def draw(t, st):
            dust(st)
            G = np.stack([_U, _V, height(_U, _V, t, amp=ramp(t, T0, T0 + 3))], -1)
            st.sheet(G, TEAL, intensity=0.9, grid=(28, 16), lw=(0.7, 0.7), fill=0.025, rim=0.35)
            f = ramp(t, t_ray - 0.2, t_ray + 1.8)    # a ray of light crossing the sheet, its head brightest
            fade = 1 - ramp(t, t_ray + 2.6, t_ray + 4.2)                     # ...then it fades: one idea per shot
            if f > 0 and fade > 0:
                s = np.linspace(0, f, 120)
                ray = np.stack([-5.5 + 11 * s, 2.6 - 4.4 * s, 0.9 - 0.5 * s], -1)
                st.strands(ray, "#FFFFFF", width=0.016, intensity=fade * (0.4 + 2.2 * s / max(f, 1e-6)), world=True)
            st.points(crest(t)[None], GOLD, size=0.09, intensity=5.0 * ramp(t, T0 + 1, T0 + 2), world=True)

        plate = plate3d(draw, cam, mblur=2).track(self)
        self.add_plate(plate, 1.0, run_time=0.6)                # bottom layer; fades up through alpha_vt
        tag = tag3d(extra="a sketch, not the paper's figure").to_corner(UR, buff=0.2)
        self.play(FadeIn(tag), run_time=0.4)

        lab = backed(T(r"a word lands \emph{with} its sound", 38))       # text over light is always backed
        follow(lab, plate, crest, RIGHT * 0.2 + UP * 0.55)      # follows a moving 3D point (a function of t)
        self.at(W(A1, w_first) - 0.2, FadeIn(lab), run_time=0.4)
        q = qual("illustration: our own drawing, made with light").move_to(DOWN * 1.75)
        self.at(t_ray - 0.2, FadeIn(q), run_time=0.4)

        # the title line: dim the light behind the typography (title_block reads script.json["paper"])
        self.until(t_title - 0.6)
        self.dim_plate(plate, 0.28, also=[FadeOut(lab), FadeOut(q)])
        b = title_block()
        self.play(FadeIn(b["title"], shift=DOWN * 0.1), Create(b["rule"]), run_time=0.8)
        self.play(FadeIn(b["name"]), FadeIn(b["affil"]), run_time=0.5)
        self.play(FadeIn(b["paper"]), FadeIn(b["arx"]), run_time=0.5)
        # finish() runs automatically: it fades text out and the plate through alpha_vt, ending on black at T1
