"""Act B — DEMO (classic flat Manim with a live simulation). Replace it with the film's own act; keep the patterns.

It shows the patterns every act uses:
  * cue on spoken words: self.at(W("A1", "word") - 0.2, FadeIn(...)) so the visual lands with the word;
  * a picture from the line's FIRST word (no dead air), a cross-fade that finishes before the next line's first word;
  * a live, clock-driven movie (Flipbook / SimImage) that keeps playing while it fades (live_alpha) or moves (live);
  * honesty tags: illus() on our own illustrations, credit() on the paper's data;
  * everything above the caption band (lowest pixel above y = -2.30) while the narrator speaks.
Render: ./render.sh B -q (preview), ./render.sh B (1080p60). Check: sheet.py / deadair.py (see CLAUDE.md).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kit import *


class ActB(ActScene):
    ACT = "B"

    def build(self):
        first = ACT_INFO["B"]["lines"][0]

        # a ripple tank as a placeholder signature visual (a live simulation driven by the global clock)
        sim = WaveSim(480, 216, wall=None)
        sim.drive = plane_source(nx=480)
        tank = SimImage(sim, water_rgba, width=11.0, t_start=self.T0, rate=50.0, prerun=200).track(self)
        tank.move_to(UP * 0.35)                                               # bottom edge stays above y = -2.30
        vt = live_alpha(tank, 0.0)
        tag = illus().next_to(tank, DOWN, buff=0.12).align_to(tank, RIGHT)
        self.add(tank)
        self.play(vt.animate.set_value(1.0), FadeIn(tag), run_time=0.8)      # fade a LIVE image through its alpha

        # a label that lands on its word (first word of the first line, as an example)
        word = LINES[first]["words"][0]["key"]
        title = T(r"A word lands \emph{with} its sound", fs=48).to_edge(UP, buff=0.3)
        self.at(W(first, word) - 0.2, FadeIn(title, shift=DOWN * 0.15), run_time=0.6)

        # keep it moving: the tank (and its tag) glide and shrink while the simulation keeps playing
        self.at(S1(first) - 2.0, live(Group(tank, tag).animate.scale(0.8).shift(LEFT * 1.0)), run_time=1.6)
        # finish() (called automatically) fades everything to black at the act's end, live images through alpha_vt
