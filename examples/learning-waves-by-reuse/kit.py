"""Shared kit for "Learning Waves by Reuse" (Manim CE, 3Blue1Brown style). Every act imports this.

TIME. All cue times are GLOBAL film seconds from timeline.json (voice.py). An act scene renders the window
[T0, T1) of the film; `self.until(t)` / `self.at(t, ...)` take global times. ACTS gives each act's window, cut in
the silence between its last line and the next act's first line, so the act videos concatenate in sync.

COLOUR. One meaning per colour for the whole film (see STORYBOARD.md):
    field +/-   RED_F / BLUE_F on black   (real part of the complex field)
    KERNEL      yellow   the known oscillation Psi, and every evolved kernel K
    ENVELOPE    teal     the learned smooth envelope A
    GATE        purple   the spatial gate w
    SRC         pink     sources / antennas and the source penalty
    BC          periwinkle  the absorbing boundary and its penalty
    PDE         white    the Helmholtz equation and its residual
    LOSS        orange   errors, losses, training cost
    OLD         grey     direct PE-PINN / CoPINN baselines;   NEW = KERNEL yellow for PE-EK-PINN
    FROZEN      ice      frozen weights (with lock_icon())

LAYOUT. Keep everything above y = SAFE_Y (-2.45) while anyone speaks: burned-in captions live below it.
Text: Tex/MathTex, font_size >= 34 for labels (>= 30 px at 1080p), 44-56 for statements, 60+ for titles.
"""
import json
from pathlib import Path

import numpy as np
from manim import *

ROOT = Path(__file__).resolve().parent
TL = json.loads((ROOT / "timeline.json").read_text())
LINES = {l["id"]: l for l in TL["lines"]}
ORDER = [l["id"] for l in TL["lines"]]
DURATION = TL["duration"]
DATA = ROOT / "data"
CROPS = ROOT / "sources" / "crops"
META = json.loads((DATA / "fields.json").read_text())

# ---------------------------------------------------------------- palette
BG = "#000000"
RED_F, BLUE_F = "#FC6255", "#58C4DD"
KERNEL, ENVELOPE, GATE = "#F7C948", "#5CD0B3", "#B189F5"
SRC, BC, PDE, LOSS = "#F78FB3", "#9AA5FF", "#F2F2F2", "#FF8C42"
OLD, NEW, FROZEN = "#8A8F98", KERNEL, "#CDEBFF"
NET = "#8FB8FF"
DIM = "#9AA0A6"
SAFE_Y = -2.45


# ---------------------------------------------------------------- timeline helpers
def W(lid, key, n=0):
    """Global time of the n-th occurrence of a spoken word (lower-case, punctuation stripped) in a line."""
    k = 0
    for w in LINES[lid]["words"]:
        if w["key"] == key:
            if k == n: return w["t0"]
            k += 1
    raise KeyError(f"{lid}: no word {key!r} (#{n}); words: {[w['key'] for w in LINES[lid]['words']]}")


def WE(lid, key, n=0):
    """End time of that word."""
    k = 0
    for w in LINES[lid]["words"]:
        if w["key"] == key:
            if k == n: return w["t1"]
            k += 1
    raise KeyError(f"{lid}: no word {key!r}")


def S0(lid): return LINES[lid]["speech"][0]
def S1(lid): return LINES[lid]["speech"][1]


def _cut(a, b):
    """Act boundary: the middle of the silence between line a's end and line b's start."""
    return round((S1(a) + S0(b)) / 2, 3)


ACTS = {
    "A": (0.0, _cut("W11", "P1")),          # open + waves
    "B": (_cut("W11", "P1"), _cut("E7", "B1")),   # PINNs + PE-PINN
    "C": (_cut("E7", "B1"), _cut("K12", "C1")),   # bottleneck + evolving kernels
    "D": (_cut("K12", "C1"), DURATION),     # counting, results, limits, close
}


class ActScene(Scene):
    """Base for an act. Subclasses set ACT = "A".."D" and implement build()."""
    ACT = "A"

    def setup(self):
        self.camera.background_color = BG
        self.T0, self.T1 = ACTS[self.ACT]

    def now(self):
        return self.T0 + self.renderer.time

    def until(self, t):
        dt = t - self.now()
        if dt < -0.12: print(f"  late cue: wanted {t:.2f}, now {self.now():.2f}")
        if dt > 1 / 120: self.wait(dt)

    def at(self, t, *anims, run_time=1.0, **kw):
        self.until(t)
        self.play(*anims, run_time=run_time, **kw)

    def finish(self, fade=0.6):
        """Fade everything out so the act ends on black exactly at T1."""
        self.until(self.T1 - fade - 1 / 60)
        mobs = [m for m in self.mobjects]
        if mobs: self.play(*[FadeOut(m) for m in mobs], run_time=fade)
        self.until(self.T1 - 1 / 60)
        self.wait(max(1 / 60, self.T1 - self.now()))

    def construct(self):
        self.build()
        self.finish()


# ---------------------------------------------------------------- text
def T(s, fs=40, color=WHITE, **kw):
    return Tex(s, font_size=fs, color=color, **kw)


def M(s, fs=48, color=WHITE, **kw):
    return MathTex(s, font_size=fs, color=color, **kw)


def note(s, fs=34, color=DIM):
    return Tex(s, font_size=fs, color=color)


def credit(s="Zhang, Ye \\& Ma (2026), arXiv:2609.38023", fs=30):
    """Small source credit for anything taken from the paper (place it above SAFE_Y)."""
    return Tex(s, font_size=fs, color=DIM)


# ---------------------------------------------------------------- fields
def load_field(name):
    return np.load(DATA / f"{name}.npy")


def _lut(n=1024):
    v = np.linspace(-1, 1, n)
    bg = np.array([0, 0, 0], float); r = np.array([int(RED_F[i:i + 2], 16) for i in (1, 3, 5)], float)
    b = np.array([int(BLUE_F[i:i + 2], 16) for i in (1, 3, 5)], float)
    pos = np.clip(v, 0, 1)[:, None] ** 0.9; neg = np.clip(-v, 0, 1)[:, None] ** 0.9
    return np.clip(bg + pos * (r - bg) + neg * (b - bg), 0, 255).astype(np.uint8)


LUT = _lut()


def resample(E, w, h=None):
    """Area-average a complex field to w x h pixels (h defaults to keep the aspect ratio)."""
    from PIL import Image
    h = h or int(round(w * E.shape[0] / E.shape[1]))
    re = np.asarray(Image.fromarray(E.real.astype(np.float32)).resize((w, h), Image.BOX))
    im = np.asarray(Image.fromarray(E.imag.astype(np.float32)).resize((w, h), Image.BOX))
    return re + 1j * im


class Field:
    """A complex field prepared for display: rgba(phase) = colour of Re(E e^{j phase}), amplitude-compressed by gamma
    so ripples stay visible far from the source. mask: boolean array (True = hide, e.g. inside the source circles)."""

    def __init__(self, E, px=820, gamma=0.6, clip=97, mask=None, scale=None):
        """px = output width in pixels (height follows the field's aspect). scale: fix the amplitude that maps to full
        colour (pass the same scale to two Fields to compare them honestly); default = the clip-th percentile of |E|."""
        from PIL import Image
        self.E = resample(E, px) if E.shape[1] != px else E
        a = np.abs(self.E); self.scale = scale or np.percentile(a, clip)
        self.amp = np.clip(a / self.scale, 0, 1.6) ** gamma
        self.phase0 = np.angle(self.E)
        self.px = px
        self.alpha = np.full(self.E.shape, 255, np.uint8)
        if mask is not None:
            m = mask if mask.shape == self.E.shape else np.asarray(Image.fromarray(mask.astype(np.uint8) * 255).resize(self.E.shape[::-1])) > 127
            self.alpha[m] = 0

    def rgba(self, phase=0.0, fade=1.0):
        v = np.clip(self.amp * np.cos(self.phase0 + phase), -1, 1)
        idx = ((v + 1) * 0.5 * (len(LUT) - 1)).astype(np.int32)
        rgb = LUT[idx]
        if fade != 1.0: rgb = (rgb * fade).astype(np.uint8)
        return np.dstack([rgb, self.alpha])


def field_image(field, height=5.9, phase=0.0):
    img = ImageMobject(field.rgba(phase))
    img.set_resampling_algorithm(RESAMPLING_ALGORITHMS["linear"])
    img.height = height
    return img


def live_field(field, tracker, height=5.9, speed=None):
    """An ImageMobject whose pixels follow ValueTracker `tracker` (the phase). If speed (rad/s) is given, the tracker
    is advanced automatically every frame, so the waves travel outward."""
    img = field_image(field, height, tracker.get_value())
    img.wave_speed = speed or 0.0     # change img.wave_speed later to slow, stop or reverse the waves

    def upd(m, dt):                   # dt makes this a time-based updater, so self.wait() keeps rendering frames
        if m.wave_speed: tracker.increment_value(m.wave_speed * dt)
        m.pixel_array = field.rgba(tracker.get_value(), getattr(m, "wave_dim", 1.0))
    img.add_updater(upd)
    return img


def grid_mask(name, px, wide=False):
    """Mask of the source regions as the paper excludes them: a 0.5-lambda circle per dipole (or the array's square).
    wide=True for the 16:9 *_wide fields (same pixel pitch, 71 x 40 wavelengths)."""
    py = int(round(px * 9 / 16)) if wide else px
    pitch = META["span_m"] / ((py - 1) if wide else (px - 1))
    cx = (np.arange(px) - (px - 1) / 2) * pitch; cy = (np.arange(py) - (py - 1) / 2) * pitch
    X, Y = np.meshgrid(cx, -cy); lam = META["lambda_m"]
    m = np.zeros(X.shape, bool)
    name = name.replace("_wide", "")
    if name == "dipole" or name == "point":
        m = np.hypot(X, Y) < 0.5 * lam * (1 if name == "dipole" else 0.25)
    elif name.startswith("array"):
        k = int(name[5:]); h = (k - 1) / 2 * lam + 0.5 * lam
        m = (np.abs(X) < h) & (np.abs(Y) < h)
    return m


def m_to_units(x_m, field_height):
    """Metres in the field → scene units, for a field image of the given height (spans META['span_m'])."""
    return x_m / META["span_m"] * field_height


# ---------------------------------------------------------------- glyphs
def lock_icon(h=0.36, color=FROZEN):
    body = RoundedRectangle(corner_radius=0.05, width=h * 0.95, height=h * 0.7).set_stroke(color, 2.5).set_fill(color, 0.25)
    shackle = Arc(radius=h * 0.3, start_angle=0, angle=PI).set_stroke(color, 3).next_to(body, UP, buff=-0.02)
    shackle.shift(DOWN * 0.0)
    legs = VGroup(Line(shackle.get_start(), shackle.get_start() + DOWN * h * 0.08), Line(shackle.get_end(), shackle.get_end() + DOWN * h * 0.08)).set_stroke(color, 3)
    return VGroup(shackle, legs, body)


def dipole_glyph(size=0.22, color=SRC):
    """A small dipole antenna: two short arms with a feed gap, plus the +/- point pair."""
    a = Line(LEFT * size, LEFT * size * 0.18).set_stroke(color, 4)
    b = Line(RIGHT * size * 0.18, RIGHT * size).set_stroke(color, 4)
    return VGroup(a, b)


def point_glyph(r=0.07, color=SRC):
    return Dot(radius=r, color=color)


def network_diagram(layers=(2, 6, 6, 6, 2), width=4.2, height=2.6, color=NET, node_r=0.07):
    """A simple fully-connected network drawing. Returns VGroup(edges, nodes) with .layers = list of node VGroups."""
    xs = np.linspace(-width / 2, width / 2, len(layers))
    cols = []
    for x, n in zip(xs, layers):
        ys = np.linspace(-height / 2, height / 2, n) if n > 1 else [0]
        cols.append(VGroup(*[Circle(radius=node_r).set_stroke(color, 2).set_fill(BG, 1).move_to([x, y, 0]) for y in ys]))
    edges = VGroup()
    for c0, c1 in zip(cols[:-1], cols[1:]):
        for a in c0:
            for b in c1:
                edges.add(Line(a.get_center(), b.get_center()).set_stroke(color, 1, 0.35))
    g = VGroup(edges, *cols)
    g.layers = cols; g.edges = edges
    return g


def badge(text, color, fs=34, pad=0.16):
    t = Tex(text, font_size=fs, color=color)
    box = SurroundingRectangle(t, buff=pad, corner_radius=0.1).set_stroke(color, 2).set_fill(BG, 0.85)
    return VGroup(box, t)


def bar_chart(values, labels, colors, max_v, width=5.0, height=2.6, label_fs=34, value_fmt=None, value_fs=34):
    """Horizontal bars, baseline at the group's left edge. Returns VGroup(bars, labels, values) with .bars."""
    n = len(values); gap = height / n
    bars, labs, vals = VGroup(), VGroup(), VGroup()
    for i, (v, l, c) in enumerate(zip(values, labels, colors)):
        y = height / 2 - gap * (i + 0.5)
        w = max(0.02, width * v / max_v)
        r = Rectangle(width=w, height=gap * 0.62).set_stroke(width=0).set_fill(c, 0.9)
        r.move_to([w / 2, y, 0])
        bars.add(r)
        labs.add(Tex(l, font_size=label_fs, color=c).next_to([0, y, 0], LEFT, buff=0.2))
        if value_fmt: vals.add(Tex(value_fmt(v), font_size=value_fs, color=WHITE).next_to(r, RIGHT, buff=0.15))
    g = VGroup(bars, labs, vals); g.bars = bars; g.labs = labs; g.vals = vals
    return g
