"""Act I - close. Callbacks: the wall of diamonds sharpens and melts into the opening's floor of leaning cones
(Einstein's vacuum equation appears); sober cards (the paper, its caveats, the acknowledgement quoted exactly);
then the first flash again, closing into a diamond and pulling back to the wall; the end card."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kit import *


# ---------------------------------------------------------------- the wall of diamonds (I1 callback, I5 reveal)
R_W = 1.2
WALL_C = wall_centres(nx=2, nz=3, R=R_W)                      # I1 wall, centred on the origin
NG = 3                                                        # violet ghost copies per diamond
_rng = np.random.default_rng(31)
_GO = _rng.normal(size=(len(WALL_C), NG, 3)); _GO[:, 1] = 0.0  # ghost offsets live in the x-z plane of the wall
_GO /= np.maximum(np.linalg.norm(_GO, axis=-1, keepdims=True), 1e-9)
_GMAG = _rng.uniform(0.32, 0.62, (len(WALL_C), NG))


def wall_ghosts(st, centres, R, g, a, t):
    """Each diamond blurred into NG violet ghost copies (offset, breathing); g: 0 = spread ghosts, 1 = one crisp diamond."""
    if a <= 0.002:
        return
    spread = 1.0 - g
    for di, c in enumerate(centres):
        for k in range(NG):
            wob = 1.0 + 0.30 * np.sin(0.8 * t + di * 0.7 + k * 2.1)
            rot = 0.22 * np.sin(0.5 * t + di + k)
            d = _GO[di, k].copy()
            cx, cz = d[0], d[2]
            d[0], d[2] = cx * np.cos(rot) - cz * np.sin(rot), cx * np.sin(rot) + cz * np.cos(rot)
            off = d * _GMAG[di, k] * spread * wob
            if spread > 0.01:
                draw_diamond_lite(st, c + off, R, a=a * spread * 0.5, gens=14,
                                  col_lo=GHOST, col_up=GHOST, col_rim=GHOST, width=0.005)
        draw_diamond_lite(st, c, R, a=a * (0.22 + 0.78 * g), gens=16, width=0.006)


# ---------------------------------------------------------------- I5: the hero diamond is one slot of the revealed wall
D5c = np.array([0.0, 0.0, R_W])                              # hero centre: its lower tip sits on the floor (z = 0)
_wc5 = wall_centres(nx=2, nz=3, R=R_W)
_cand = [i for i in range(len(_wc5)) if abs(_wc5[i, 0]) < 1e-6]
_HERO = min(_cand, key=lambda i: _wc5[i, 2])                 # bottom-row x=0 diamond (a real slot; wall stands on the floor)
WALL5 = _wc5 + (D5c - _wc5[_HERO])                           # translate so that slot coincides with the hero
WALL5_D = [Diamond(WALL5[i], R_W) for i in range(len(WALL5)) if i != _HERO]


def draw_wall_beads(st, dioms, t, a, phi=0.7):
    """A white bead (with its short ray) climbing each wall diamond - the same clock object as the hero's."""
    for i, D in enumerate(dioms):
        s = (0.26 * t + 0.6180339887 * i) % 1.0
        draw_clock(st, D, phi=phi, s=s, ticks=0, a=0.42 * a, bead=1.0)


# ---------------------------------------------------------------- I4: the acknowledgement, verbatim (checked below)
ACK = (r"Several of the calculations and proofs in this paper were developed through detailed, back and forth "
       r"collaboration with GPT-6 Astra over the course of many months, amounting to $\sim$400M total tokens "
       r"spent; I thank OpenAI for providing this compute.")
ACK_LINES = [
    r"Several of the calculations and proofs in this paper",
    r"were developed through detailed, back and forth",
    r"collaboration with GPT-6 Astra over the course of",
    r"many months, amounting to $\sim$400M total tokens spent;",
    r"I thank OpenAI for providing this compute.",
]
assert " ".join(ACK_LINES) == ACK, "acknowledgement line break changed the wording"


class ActI(ActScene):
    ACT = "I"

    def build(self):
        T0 = self.T0

        tag = backed(tag3d(), opacity=0.85).to_corner(UR, buff=0.2)   # backed: readable over the dense violet wall

        # ================================================================ I1 - wall sharpens, melts to the floor of cones
        def cam1(t):
            melt = ramp(t, 707.0, 708.8)
            az = -82 + 7 * np.sin(0.18 * (t - T0)) + 46 * melt
            el = 11 + 3 * np.sin(0.15 * (t - T0) + 1.0) + 23 * melt
            dist = 8.3 + 1.0 * np.sin(0.12 * (t - T0)) + 4.4 * melt      # closer: the wall fills the band
            tgt = np.array([0.5 * np.sin(0.2 * (t - T0)) * (1 - melt), 0.0, 0.2 + 0.2 * melt])
            return orbit(az, el, dist, tgt)

        def draw1(t, st):
            dust(st)
            g = ramp(t, 704.2, 706.74)                       # ghosts begin drawing together on «slightly», crisp by «agree»
            wa = 1.0 - ramp(t, 707.0, 708.6)
            ca = ramp(t, 707.3, 709.0)
            if wa > 0.002:
                wall_ghosts(st, WALL_C, R_W, g, a=wa, t=t)
            if ca > 0.002:
                cone_dim = 1.0 - 0.6 * ramp(t, 708.8, 709.8)         # floor recedes behind the equation (the payoff)
                cone_field(st, t, a=ca * cone_dim, mass=1.0, col=GOLD, floor=1.0)
                st.points(np.array([[0.0, 0.0, 0.15]]), "#FFFFFF", size=0.09, intensity=6.0 * ca, world=True)
                draw_fall(st, ramp(t, 707.8, 710.9), a=ca)           # the ball stays bright below the text

        p1 = plate3d(draw1, cam1, mblur=2).track(self)
        self.add_plate(p1, 1.0, run_time=0.55)
        self.play(FadeIn(tag), run_time=0.4)

        eq = backed(M(r"G_{ab}+\Lambda\,g_{ab}=0", fs=60), pad=0.16, opacity=0.85)
        eqq = qual("empty space, plus the first quantum correction")
        eqc = backed(Tex(r"eq. (6.4), (6.13)", font_size=28, color=DIM), pad=0.08, opacity=0.6)
        eqgrp = VGroup(eq, eqq, eqc).arrange(DOWN, buff=0.22).move_to(UP * 2.42)
        self.at(W("I1", "einstein's") - 0.2, FadeIn(eqgrp), run_time=0.5)

        # ================================================================ I2 - the paper card and the preprint stamp
        D3 = Diamond((0, 0, 0), 2.0)

        def cam3(t):
            return orbit(25 + 1.4 * (t - 711.0), 13 + 2 * np.sin(0.1 * (t - 711.0)), 11.0, (0, 0, 0))

        def draw3(t, st):
            dust(st)
            draw_diamond(st, D3, t, a=1.0, beads=0.42, beads_up=0.3)

        p3 = plate3d(draw3, cam3, mblur=2).track(self)
        self.at(711.1, FadeOut(eqgrp), run_time=0.45)                   # equation gone by ~711.55, before the diamond rises
        self.swap_plates(p1, p3, run_time=0.55)                         # diamond fills ~712.1-716.0

        p_title = Tex(r"\mbox{\textit{" + PAPER_TITLE + "}}", font_size=34)
        p_name = Tex(AUTHOR, font_size=40)
        p_arx = Tex(r"arXiv:2611.34924v1 \textperiodcentered\ 25 November 2026", font_size=34, color=DIM)
        inner = VGroup(p_title, p_name, p_arx).arrange(DOWN, buff=0.24)
        stamp_t = Tex(r"preprint \textperiodcentered\ not yet peer reviewed", font_size=34, color=CRIMSON)
        stamp = VGroup(SurroundingRectangle(stamp_t, buff=0.18, corner_radius=0.07).set_stroke(CRIMSON, 3.0), stamp_t)
        stamp.rotate(-8 * DEGREES)
        box = card(inner.width + 1.1, inner.height + stamp.height + 0.95).move_to(UP * 1.68)
        inner.next_to(box.get_top(), DOWN, buff=0.4)                           # title / name / arXiv hug the top
        stamp.next_to(box.get_bottom(), UP, buff=0.3)                          # stamp in its own strip, clear of the text
        paper_card = VGroup(box, inner)

        self.at(W("I2", "paper") - 0.2, self.dim_plate_anim(p3, 0.3, FadeIn(paper_card)), run_time=0.6)
        self.at(W("I2", "peer") - 0.2, FadeIn(stamp, scale=1.3), run_time=0.3)
        self.remove(stamp); paper_card.add(stamp)            # one owner: the push-in scales card + stamp together
        self.push_in(paper_card, 719.8, 726.8)               # slow push-in through the 7 s hold

        # ================================================================ I3 - three caveat notes under the card
        n1 = backed(T(r"gravity only, no matter", 36)).move_to(DOWN * 0.5)
        n2 = backed(Tex(r"\mbox{``strong evidence'', ``a heuristic'', ``we defer to future work''}",
                        font_size=34, color=HIST)).move_to(DOWN * 1.22)
        n3 = backed(T(r"no experimental prediction", 36)).move_to(DOWN * 1.92)
        self.at(W("I3", "matter") - 0.2, FadeIn(n1), run_time=0.45)
        self.at(W("I3", "evidence") - 0.2, FadeIn(n2), run_time=0.45)
        self.at(W("I3", "prediction") - 0.2, FadeIn(n3), run_time=0.45)

        # ================================================================ I4 - the acknowledgement, quoted exactly
        self.until(737.9)
        paper_card.clear_updaters()
        self.play(FadeOut(paper_card), FadeOut(n1), FadeOut(n2), FadeOut(n3),
                  p3.alpha_vt.animate.set_value(0.9), run_time=0.5)      # stamp fades with paper_card (its child); diamond reasserts

        def ack_tex(s):
            return Tex(r"\mbox{" + s + "}", font_size=38)
        l_gpt = Tex(r"\mbox{collaboration with }", r"\mbox{GPT-6 Astra}", r"\mbox{ over the course of}", font_size=38)
        l_oai = Tex(r"\mbox{I thank }", r"\mbox{OpenAI}", r"\mbox{ for providing this compute.}", font_size=38)
        q_lines = VGroup(ack_tex(ACK_LINES[0]), ack_tex(ACK_LINES[1]), l_gpt, ack_tex(ACK_LINES[3]), l_oai).arrange(DOWN, buff=0.17)
        q_card = VGroup(card(q_lines.width + 1.4, q_lines.height + 0.95, fill=0.97), q_lines).move_to(UP * 0.62)
        ql = Tex(r"``", font_size=80, color=HIST).next_to(q_lines, UL, buff=-0.1).shift(DOWN * 0.12)
        qr = Tex(r"''", font_size=80, color=HIST).next_to(q_lines, DR, buff=-0.1).shift(UP * 0.3)
        src = Tex(r"Acknowledgements, arXiv:2611.34924", font_size=28, color=DIM).next_to(q_card, DOWN, buff=0.2)
        quote = VGroup(q_card, ql, qr, src)
        gpt, oai = l_gpt[1], l_oai[1]                                   # "GPT-6 Astra", "OpenAI"
        gpt_ul = Underline(gpt).set_stroke(GOLD, 3, 0.0)
        oai_ul = Underline(oai).set_stroke(GOLD, 3, 0.0)
        self.at(W("I4", "writes") - 0.2, self.dim_plate_anim(p3, 0.35, FadeIn(quote)), run_time=0.6)
        q_lines.add(gpt_ul, oai_ul)                                    # added after the fade-in; children scale with the push-in
        self.push_in(quote, 739.8, 755.2)                             # very slow push-in over the line
        self.at(W("I4", "g") - 0.2, gpt.animate.set_color(GOLD), gpt_ul.animate.set_stroke(GOLD, 3, 1.0), run_time=0.4)
        self.at(W("I4", "open") - 0.2, oai.animate.set_color(GOLD), oai_ul.animate.set_stroke(GOLD, 3, 1.0), run_time=0.4)

        # ================================================================ I5 - the first flash, closing into the wall
        def cam5(t):
            rise = ramp(t, 757.0, 762.0)
            pb = ramp(t, 765.9, 767.8)
            az = -70 - 10 * pb - 0.9 * (t - 756.0)
            el = 32 - 18 * rise + 6 * pb
            dist = 7.0 - 0.3 * rise + 6.3 * pb
            tz = lerp(0.5, R_W * 0.95, rise) + (2.0 * R_W - R_W * 0.95) * pb
            return orbit(az, el, dist, (0, 0, tz))

        D5 = Diamond(D5c, R_W, eps=0.07)

        def draw5(t, st):
            dust(st)
            a_floor = 0.2 + 0.95 * (1 - ramp(t, 760.0, 763.5))
            draw_floor(st, a=a_floor)
            a_flash = clamp01(1.2 * (1 - ramp(t, 760.5, 763.5)))
            draw_flash(st, t, 756.50, a=a_flash, rmax=6.5)
            lo = ramp(t, 757.0, 761.3)
            up = ramp(t, 761.3, 763.6)
            rimv = ramp(t, 762.8, 763.8) + 2.2 * np.exp(-((t - 765.7) / 0.22) ** 2)   # the rim flashes as the bead lands
            draw_diamond(st, D5, t, a=1.0, lo=lo, up=up, rim=rimv, beads=0.5 * ramp(t, 761.0, 763.0))
            draw_clock(st, D5, phi=0.7, s=ramp(t, 764.3, 765.7), ticks=12, a=1.0, bead=1.0)
            aw = ramp(t, 766.0, 767.6)
            if aw > 0.002:
                for c in WALL5:
                    if abs(c[2] - D5c[2]) > 1e-6 or abs(c[0]) > 1e-6:
                        draw_diamond_lite(st, c, R_W, a=0.9 * aw, gens=16, width=0.006)
                draw_wall_beads(st, WALL5_D, t, aw)

        p5 = plate3d(draw5, cam5, mblur=2).track(self)
        self.until(755.45)
        quote.clear_updaters()
        self.swap_plates(p3, p5, run_time=0.5, also=[FadeOut(quote)])

        # ================================================================ end card (no speech) to 779.62
        end = title_block(end_card=True)
        vg = VGroup(*end.values())
        vg.shift(DOWN * 0.5)                                            # sit in the middle of the band, not the top
        if vg.get_bottom()[1] < -2.28:
            vg.shift(UP * (-2.28 - vg.get_bottom()[1]))

        self.until(770.3)
        self.play(p5.alpha_vt.animate.set_value(0.12), FadeOut(tag),
                  FadeIn(end["title"]), Create(end["rule"]), run_time=0.6)
        self.at(771.0, FadeIn(end["name"]), FadeIn(end["affil"]), run_time=0.5)
        self.at(771.7, FadeIn(end["paper"]), FadeIn(end["arx"]), run_time=0.5)
        self.at(772.4, FadeIn(end["cr1"]), FadeIn(end["cr2"]), run_time=0.5)
        # finish() runs automatically: it holds, then fades everything to black at T1 = 779.62

    def dim_plate_anim(self, plate, a, *also):
        """dim a plate's brightness as part of a single play (so a card can fade in on the same beat)."""
        return AnimationGroup(plate.alpha_vt.animate.set_value(a), *also)

    def push_in(self, group, t0, t1, amount=0.04):
        """A very slow scale-up (1 -> 1 + amount) between global t0 and t1, as a time-based updater."""
        s = {"v": 1.0}

        def upd(m, dt):
            tgt = 1.0 + amount * ramp(self.now(), t0, t1)
            r = tgt / s["v"] if s["v"] > 1e-9 else 1.0
            s["v"] = tgt
            if abs(r - 1.0) > 1e-5:
                m.scale(r)
        group.add_updater(upd)
