"""Shared kit for a Lucida film (Manim CE 0.21 + the lumen light renderer). Every act imports it: `from kit import *`.

scripts/new_film.sh copies this file into a film folder; extend it THERE with the film's own helpers (its signature
visuals, data loaders, colour meanings). Once act builders are running, do NOT edit it (they all import it); put
act-specific helpers in the act files instead.

TIME. All cue times are GLOBAL film seconds from timeline.json (voice.py). An act renders the window [T0, T1) of the film;
`self.until(t)` / `self.at(t, ...)` take global times; W(line, word) gives a spoken word's start. ACTS gives each act's
window, cut in the silence between its last line and the next act's first line, so the act videos concatenate in sync.
The acts come from script.json: segments carry an "act" name; acts are lettered A, B, C... in order of appearance.
Anything driven by time (simulations, measured-data movies, lumen plates) SETS its state from the global clock (never
accumulates dt). Such updaters MUST take dt (`lambda m, dt: ...`): Manim freezes the frame during wait() otherwise.

COLOUR. One meaning per colour for the whole film. Assign meanings in STORYBOARD.md (e.g. "GOLD = the reference wave")
and never reuse a colour for another meaning. Signed data (fields, deviations) use field_rgba: POS blue / NEG orange on
black, zero = black.

LAYOUT. Keep everything above y = SAFE_Y (-2.45) while anyone speaks: burned-in captions live below it (keep a margin:
lowest pixel above y = -2.30). Safe area x in [-6.7, 6.7], y <= 3.7. Text: font_size >= 34 for labels, 40-52 statements,
60+ titles. At most ~3 new things at once. Full-bleed pictures (lumen plates, maps) fill the PICTURE BAND, y in [-2.30, 4.0].

DATA vs ILLUSTRATION. The paper's numbers and figures (when the licence allows) are data: label with credit(). Our own
simulations, schematic curves and sketches are illustrations: label with illus() (flat) or tag3d() (3D drawings).

LIGHT. The second half of this file is the lumen kit: GLPlate (a live GPU image that draws with additive, bloomed light),
plate3d / plate2d, the plate methods on every act (add_plate, swap_plates, dim_plate, clear_to), follow() for labels that
track 3D points, ramp() for motion as a pure function of time, and glowing marks (g_arrow, g_curve, g_dot).
Working patterns: acts/actA.py. A full film built this way: examples/a-clock-made-of-light.
"""
import json
from pathlib import Path

import numpy as np
from manim import *
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parent
SCRIPT = json.loads((ROOT / "script.json").read_text())
TITLE = SCRIPT.get("title", "")
CREDIT = SCRIPT.get("credit", "")              # e.g. r"A. Author, B. Author \& C. Author, arXiv:0000.00000 (CC BY 4.0)"
TL = json.loads((ROOT / "timeline.json").read_text())
LINES = {l["id"]: l for l in TL["lines"]}
ORDER = [l["id"] for l in TL["lines"]]
DURATION = TL["duration"]
DATA = ROOT / "data"

# ---------------------------------------------------------------- palette (assign meanings per film in STORYBOARD.md)
BG = "#000000"
BLUE, ORANGE, TEAL, CRIMSON, GOLD = "#3DA5FF", "#FF7A3D", "#4FE3D6", "#FF4F6E", "#FFC94A"
GREEN, VIOLET, MAGENTA, INTEN, HIST, BAD = "#5BF08A", "#B48CFF", "#FF6BD6", "#E6E6E6", "#E8DFC8", "#FC6255"
POS, NEG = BLUE, ORANGE                         # signed data: positive / negative
DIM, FAINT, PANEL = "#9AA0A6", "#30343B", "#0B0D11"
SAFE_Y = -2.45
UI_FONT = "Avenir Next"


# ---------------------------------------------------------------- timeline helpers
def _words(lid):
    return LINES[lid]["words"]


def W(lid, key, n=0):
    """Global start time of the n-th occurrence of a spoken word (lower-case, punctuation stripped) in a line."""
    k = 0
    for w in _words(lid):
        if w["key"] == key:
            if k == n: return w["t0"]
            k += 1
    raise KeyError(f"{lid}: no word {key!r} (#{n}); words: {[w['key'] for w in _words(lid)]}")


def WE(lid, key, n=0):
    """End time of that word."""
    k = 0
    for w in _words(lid):
        if w["key"] == key:
            if k == n: return w["t1"]
            k += 1
    raise KeyError(f"{lid}: no word {key!r}")


def S0(lid): return LINES[lid]["speech"][0]
def S1(lid): return LINES[lid]["speech"][1]


def _cut(a, b):
    """Act boundary: the middle of the silence between line a's end and line b's start."""
    return round((S1(a) + S0(b)) / 2, 3)


def _acts():
    groups = []
    for l in TL["lines"]:
        if not groups or groups[-1][0] != l["act"]: groups.append([l["act"], [l["id"]]])
        else: groups[-1][1].append(l["id"])
    acts, names = {}, {}
    for i, (name, ids) in enumerate(groups):
        letter = chr(ord("A") + i)
        t0 = 0.0 if i == 0 else _cut(groups[i - 1][1][-1], ids[0])
        t1 = DURATION if i == len(groups) - 1 else _cut(ids[-1], groups[i + 1][1][0])
        acts[letter], names[letter] = (t0, t1), {"name": name, "lines": ids}
    return acts, names


ACTS, ACT_INFO = _acts()          # ACTS["B"] = (t0, t1); ACT_INFO["B"] = {"name": "method", "lines": ["B1", ...]}


class _Clock:
    """Mixin: global time, waiting until a cue, playing at a cue, clearing, finishing on black."""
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

    def clear_to(self, t, keep=(), run_time=0.6):
        """Fade out everything except `keep`, finishing at global time t. Live images (plates) fade through alpha_vt."""
        mobs = [m for m in self.mobjects if m not in keep and not isinstance(m, ValueTracker)]
        self.until(t - run_time)
        live = [m for m in mobs if hasattr(m, "alpha_vt")]
        anims = [FadeOut(m) for m in mobs if m not in live] + [m.alpha_vt.animate.set_value(0.0) for m in live]
        if anims: self.play(*anims, run_time=run_time)
        for m in live: self.remove(m)

    def add_plate(self, plate, a=None, run_time=0.8):
        """Add a plate as the BOTTOM layer (text stays on top). a: fade its brightness to this value (None: leave)."""
        self.add(plate); self.bring_to_back(plate)
        if a is not None: self.play(plate.alpha_vt.animate.set_value(a), run_time=run_time)
        return plate

    def swap_plates(self, old, new, run_time=0.8, also=()):
        """A true cross-dissolve from one plate to another: the new one goes underneath at full brightness and the old
        one fades off it. `also`: extra animations to play at the same time."""
        self.add(new); self.bring_to_back(new)
        new.alpha_vt.set_value(1.0)
        self.play(old.alpha_vt.animate.set_value(0.0), *also, run_time=run_time)
        self.remove(old)
        return new

    def dim_plate(self, plate, a=0.3, run_time=0.6, also=()):
        """Dim (or restore) a plate, e.g. behind a card."""
        self.play(plate.alpha_vt.animate.set_value(a), *also, run_time=run_time)

    def finish(self, fade=0.6):
        """Fade everything out so the act ends on black exactly at T1. (Live movies: see live_alpha.)"""
        self.until(self.T1 - fade - 1 / 60)
        mobs = [m for m in self.mobjects if not isinstance(m, ValueTracker)]
        live = [m for m in mobs if hasattr(m, "alpha_vt")]
        anims = [FadeOut(m) for m in mobs if m not in live] + [m.alpha_vt.animate.set_value(0.0) for m in live]
        if anims: self.play(*anims, run_time=fade)
        self.until(self.T1 - 1 / 60)
        self.wait(max(1 / 60, self.T1 - self.now()))

    def construct(self):
        self.build()
        self.finish()


class ActScene(_Clock, Scene):
    pass


class ActScene3D(_Clock, ThreeDScene):
    def setup(self):
        ThreeDScene.setup(self)
        _Clock.setup(self)


# ---------------------------------------------------------------- text
def T(s, fs=40, color=WHITE, **kw):
    return Tex(s, font_size=fs, color=color, **kw)


def M(s, fs=48, color=WHITE, **kw):
    return MathTex(s, font_size=fs, color=color, **kw)


def note(s, fs=30, color=DIM):
    return Tex(s, font_size=fs, color=color)


def ui(s, fs=30, color=WHITE, weight=NORMAL, **kw):
    """Interface / instrument text: Avenir Next (falls back to the system font), never for the film's own statements."""
    return Text(s, font=UI_FONT, font_size=fs, color=color, weight=weight, **kw)


def illus(s="illustration", fs=28):
    """Tag for anything made up for teaching: our simulations, schematic curves, sketches."""
    return Tex(r"\textit{" + s + "}", font_size=fs, color=DIM)


def credit(what=None, fs=24, color=DIM):
    """One-line credit for the paper's data or figures, e.g. credit('Fig. 2A, recoloured'). Uses \\mbox so long credits
    never wrap (Tex wraps long lines inside its centred environment)."""
    s = CREDIT if not what else (what + r" \textperiodcentered\ " + CREDIT if CREDIT else what)
    return Tex(r"\mbox{" + s + "}", font_size=fs, color=color)


def cite(s, fs=30, color=HIST):
    return Tex(s, font_size=fs, color=color)


def measured_tag(fs=28):
    return Tex(r"\textit{measured}", font_size=fs, color=WHITE)


def backed(mob, pad=0.12, opacity=0.82, r=0.08):
    box = SurroundingRectangle(mob, buff=pad, corner_radius=r).set_stroke(width=0).set_fill(BG, opacity)
    return VGroup(box, mob)


def card(w, h, color=DIM, fill=0.92, r=0.14, stroke=2):
    return RoundedRectangle(corner_radius=r, width=w, height=h).set_stroke(color, stroke).set_fill(PANEL, fill)


def badge(text, color, fs=32, pad=0.14, fill=0.85):
    t = Tex(text, font_size=fs, color=color)
    box = SurroundingRectangle(t, buff=pad, corner_radius=0.1).set_stroke(color, 2).set_fill(BG, fill)
    return VGroup(box, t)


def frame_of(mob, color=DIM, stroke=1.6, buff=0.0, r=0.04):
    return RoundedRectangle(corner_radius=r, width=mob.width + 2 * buff, height=mob.height + 2 * buff).move_to(mob).set_stroke(color, stroke)


def scale_bar(img_mob, length, px_per_unit, n_px, unit=r"$\mu$m", color=WHITE, fs=26, corner=DR, buff=0.18):
    """A scale bar of `length` units on an image mobject that shows n_px data pixels across its width."""
    L = img_mob.width * (length * px_per_unit) / n_px
    bar = Line(ORIGIN, RIGHT * L).set_stroke(color, 4)
    lab = Tex(rf"{length}\,{unit}", font_size=fs, color=color).next_to(bar, UP, buff=0.06)
    g = VGroup(bar, lab)
    g.move_to(img_mob.get_corner(corner) + (-corner[0]) * (g.width / 2 + buff) * RIGHT + (-corner[1]) * (g.height / 2 + buff) * UP)
    return g


# ---------------------------------------------------------------- glow
def glow_dot(color=WHITE, r=0.06, core=WHITE, layers=((1.0, 1.0), (1.9, 0.38), (3.0, 0.16), (4.6, 0.07))):
    g = VGroup()
    for s, o in reversed(layers):
        g.add(Circle(radius=r * s).set_stroke(width=0).set_fill(color, o))
    g.add(Circle(radius=r * 0.55).set_stroke(width=0).set_fill(core, 1.0))
    return g


def glow_line(mob, color, width=4, layers=((1.0, 1.0), (2.6, 0.28), (5.0, 0.10))):
    """A stroke with a soft glow: copies of mob with wider, fainter strokes underneath."""
    g = VGroup()
    for s, o in reversed(layers):
        g.add(mob.copy().set_stroke(color, width * s, o).set_fill(opacity=0))
    return g


def radial_glow(w, h, color="#FFFFFF", strength=0.5, res=(320, 180), falloff=1.6):
    """Soft elliptical light pool. Returns an ImageMobject of size w x h."""
    xs = np.linspace(-1, 1, res[0]); ys = np.linspace(-1, 1, res[1])
    X, Y = np.meshgrid(xs, ys)
    a = np.clip(1 - np.sqrt(X ** 2 + Y ** 2), 0, 1) ** falloff * strength
    c = np.array(ManimColor(color).to_rgb()) * 255
    img = np.zeros((res[1], res[0], 4), np.uint8)
    img[..., :3] = c; img[..., 3] = (a * 255).astype(np.uint8)
    m = ImageMobject(img); m.set_resampling_algorithm(RESAMPLING_ALGORITHMS["bilinear"])
    m.stretch_to_fit_width(w); m.stretch_to_fit_height(h)
    return m


# ---------------------------------------------------------------- colour maps -> RGBA images
def _rgb(c):
    return np.array(ManimColor(c).to_rgb()) * 255


_WHITE = np.array([255.0, 255.0, 255.0])


def field_rgba(s, gamma=2.2, alpha="solid", knee=0.85, bloom=0.55, pos=None, neg=None):
    """Signed values s in [-1, 1] -> RGBA uint8 on black: + POS, - NEG, 0 black (brightness grows with |s| like light;
    gamma ~2 keeps noise dark and lets real structure glow); above `knee` the colour blooms toward white.
    alpha='solid' (black where s=0) or 'ramp' (transparent where s=0, for overlays)."""
    P, N = _rgb(pos or POS), _rgb(neg or NEG)
    s = np.clip(np.asarray(s, float), -1, 1)
    a = np.abs(s)
    lo = (np.clip(a / knee, 0, 1) ** gamma)[..., None]
    hi = np.clip((a - knee) / (1 - knee), 0, 1)[..., None]
    base = np.where(s[..., None] >= 0, P, N)
    rgb = base * lo + (_WHITE - base) * hi * bloom
    out = np.zeros(s.shape + (4,), np.uint8)
    out[..., :3] = np.clip(rgb, 0, 255)
    out[..., 3] = 255 if alpha == "solid" else (np.clip(lo[..., 0] * 1.8, 0, 1) * 255).astype(np.uint8)
    return out


def seq_rgba(x, cmap="magma", vmin=None, vmax=None, gamma=1.0, alpha="solid", color=None):
    """Sequential map -> RGBA: cmap is a matplotlib name ('magma', 'gray', 'plasma', 'twilight_shifted' for phase) or
    'mono' (black -> `color` -> white, e.g. color=MAGENTA for an arrival-time map, later = brighter)."""
    x = np.asarray(x, float)
    vmin = np.nanmin(x) if vmin is None else vmin; vmax = np.nanmax(x) if vmax is None else vmax
    u = np.clip((x - vmin) / max(vmax - vmin, 1e-12), 0, 1) ** gamma
    if cmap == "mono":
        c = _rgb(color or MAGENTA)
        rgb = c * np.clip(u / 0.75, 0, 1)[..., None] + (_WHITE - c) * np.clip((u - 0.75) / 0.25, 0, 1)[..., None] * 0.7
    else:
        import matplotlib
        rgb = matplotlib.colormaps[cmap](u)[..., :3] * 255
    out = np.zeros(x.shape + (4,), np.uint8)
    out[..., :3] = np.clip(rgb, 0, 255)
    out[..., 3] = 255 if alpha == "solid" else (np.clip(u * 2.0, 0, 1) * 255).astype(np.uint8)
    return out


def smooth_up(a, factor=4, sigma=0.6, order=3):
    """Gentle denoise + upsample for small figure panels (150 px -> 600 px) so they look smooth when shown large."""
    a = ndi.gaussian_filter(np.asarray(a, float), sigma) if sigma else np.asarray(a, float)
    return ndi.zoom(a, factor, order=order) if factor != 1 else a


def img_mob(rgba, width=None, height=None):
    m = ImageMobject(rgba)
    m.set_resampling_algorithm(RESAMPLING_ALGORITHMS["bilinear"])
    if width is not None: m.width = width
    if height is not None: m.height = height
    return m


# ---------------------------------------------------------------- live images: keep them playing while they fade or move
def live_alpha(img, a0=1.0):
    """A ValueTracker that scales a LIVE image's alpha every frame. Flipbook / SimImage re-render their pixels each frame,
    so FadeIn/FadeOut/set_opacity on them is overwritten (or freezes the movie). Call after .track(scene); then fade with
    `self.play(img.alpha_vt.animate.set_value(0))`. finish() does this automatically."""
    vt = ValueTracker(a0)

    def upd(m, dt):
        a = vt.get_value()
        if a >= 0.999: return
        arr = m.pixel_array.copy()
        arr[..., 3] = (arr[..., 3].astype(np.float32) * max(a, 0.0)).astype(np.uint8)
        m.pixel_array = arr
    img.add_updater(upd)
    img.alpha_vt = vt
    return vt


def redraw(fn):
    """always_redraw without become(). become() pads the group to the most children it has ever held and then clones and
    point-aligns big paths that many times per frame (12 s/frame seen). This swaps in the freshly built child instead.
    Retired children are emptied (a running play still draws the family it snapshotted in Scene.moving_mobjects), and
    only the original redraws (a Transform's start/target copies inherit the updater and must stay frozen, or FadeOut
    never fades). fn must return NEW mobjects each call, never a persistent one (its points would be wiped)."""
    g = VGroup()

    def upd(m):
        if m is not g: return
        for old in m.submobjects:
            for sm in old.get_family():
                sm.points = np.zeros((0, 3))
        m.submobjects = [fn()]
    g.add_updater(upd); upd(g)
    return g


def live(builder):
    """An .animate move/scale that keeps the mobject's updaters running (so a movie keeps playing while it moves):
    self.play(live(movie.animate.shift(LEFT * 2)))."""
    a = builder.build() if hasattr(builder, "build") else builder
    a.suspend_mobject_updating = False
    return a


class Flipbook(ImageMobject):
    """Plays a list of RGBA frames on the global clock: frame i is shown from times[i] (global s) with a short
    cross-dissolve of `xfade` s into it. With `loop=(t_start, hold)` it cycles through the frames forever from t_start,
    holding each for `hold` s. `index_at(t)` gives the frame index (for a delay label). Call .track(scene)."""

    def __init__(self, frames, width, times=None, loop=None, xfade=0.18):
        self.frames = [f.astype(np.float32) for f in frames]
        self.times, self.loop, self.xfade = times, loop, xfade
        super().__init__(frames[0])
        self.set_resampling_algorithm(RESAMPLING_ALGORITHMS["bilinear"])
        self.width = width

    def _state(self, t):
        n = len(self.frames)
        if self.loop:
            t0, hold = self.loop
            x = max(0.0, t - t0) / hold
            i = int(np.floor(x)) % n
            a = min(1.0, (x - np.floor(x)) * hold / max(self.xfade, 1e-6))
            return i, (i - 1) % n, a if (t - t0) >= hold else 1.0
        i = 0
        for k, tk in enumerate(self.times):
            if t >= tk: i = k
        a = min(1.0, max(0.0, (t - self.times[i]) / max(self.xfade, 1e-6))) if i > 0 else 1.0
        return i, max(i - 1, 0), a

    def index_at(self, t):
        return self._state(t)[0]

    def update_to(self, t):
        i, j, a = self._state(t)
        f = self.frames[i] if a >= 1 else self.frames[j] * (1 - a) + self.frames[i] * a
        self.pixel_array = f.astype(np.uint8)
        return self

    def track(self, scene):
        self.add_updater(lambda m, dt: m.update_to(scene.now()))
        return self

    def freeze(self):
        self.clear_updaters(); return self


# ---------------------------------------------------------------- the paper's data (tools/extract_raster.py -> data/panels.npz)
_PANELS = None


def _panels():
    global _PANELS
    if _PANELS is None:
        f = DATA / "panels.npz"
        _PANELS = (np.load(f), json.loads((DATA / "panels.json").read_text())) if f.exists() else ({}, {})
    return _PANELS


def val(key):
    """Calibrated values of an extracted panel (units in data/panels.json)."""
    return _panels()[0]["v_" + key].astype(float)


def pos(key):
    """Colour-map position p in [0, 1] of an extracted panel (an exact palette coordinate)."""
    return _panels()[0]["p_" + key].astype(float)


def seq_keys(name):
    return sorted([k for k in _panels()[1] if k.startswith(name + "_")], key=lambda k: int(k.rsplit("_", 1)[1]))


def field_frames(name, factor=4, sigma=1.2, q=0.99, gamma=2.2, blank=(), use_pos=False):
    """A measured signed sequence (e.g. field maps at several delays) -> RGBA frames in the field palette, with ONE common
    scale (the q-quantile of |value| over the sequence) so changes read as brightness. blank: (u0, v0, u1, v1) fractions
    of the panel to black out (the paper's own labels/scale bars; draw ours there). use_pos: no calibrated values, use
    the signed colour position p - p_zero (an exact palette swap)."""
    keys = seq_keys(name)
    arrs = [(pos(k) - (_panels()[1][k].get("p_zero") or 0.5)) if use_pos else val(k) for k in keys]
    arrs = [smooth_up(a, factor, sigma) for a in arrs]
    if blank:
        H, Wd = arrs[0].shape; m = np.zeros((H, Wd))
        for u0, v0, u1, v1 in blank: m[int(v0 * H):int(v1 * H) + 1, int(u0 * Wd):int(u1 * Wd) + 1] = 1
        m = np.clip(ndi.gaussian_filter(m, 3.0 * factor / 4), 0, 1)
        arrs = [a * (1 - m) for a in arrs]
    sc = np.quantile(np.abs(np.stack(arrs)), q)
    return [field_rgba(a / sc, gamma=gamma) for a in arrs]


def contour_lines(arr, level, width, center=ORIGIN, sigma=1.0, stroke=2.5, color=WHITE, min_pts=12):
    """Contour lines of a 2D array at `level`, as VMobjects over an image of that array `width` wide at `center`."""
    import contourpy
    sm = ndi.gaussian_filter(np.asarray(arr, float), sigma) if sigma else np.asarray(arr, float)
    H, Wd = sm.shape
    s = width / Wd
    g = VGroup()
    for ln in contourpy.contour_generator(z=sm).lines(level):
        if len(ln) < min_pts: continue
        pts = [np.array([(x + 0.5 - Wd / 2) * s, (H / 2 - y - 0.5) * s, 0]) + center for x, y in ln]
        g.add(VMobject().set_points_as_corners(pts).set_stroke(color, stroke))
    return g


def mask_outline(mask, width, center=ORIGIN, sigma=1.5, stroke=3, color=WHITE):
    """The outline of a bool mask, as a smooth VMobject over an image of the same grid that is `width` wide at `center`."""
    import contourpy
    sm = ndi.gaussian_filter(mask.astype(float), sigma)
    H, Wd = mask.shape
    s = width / Wd
    g = VGroup()
    for ln in contourpy.contour_generator(z=sm).lines(0.5):
        if len(ln) < 20: continue
        pts = [np.array([(x - Wd / 2) * s, (H / 2 - y) * s, 0]) + center for x, y in ln[::2]]
        g.add(VMobject().set_points_smoothly(pts + [pts[0]]).set_stroke(color, stroke))
    return g


def resample_mask(mask, shape):
    """Nearest-neighbour resample of a bool mask to `shape` (rows, cols), keeping its centre and aspect (letterboxed)."""
    H, Wd = mask.shape; h, w = shape
    s = min(h / H, w / Wd) * 0.999
    yy, xx = np.mgrid[0:h, 0:w]
    src_y = ((yy - h / 2) / s + H / 2).astype(int); src_x = ((xx - w / 2) / s + Wd / 2).astype(int)
    ok = (src_y >= 0) & (src_y < H) & (src_x >= 0) & (src_x < Wd)
    out = np.zeros(shape, bool); out[ok] = mask[src_y[ok], src_x[ok]]
    return out


# ---------------------------------------------------------------- 2D wave simulator (ripple tanks, wave physics)
class WaveSim:
    """u_tt = c^2 lap(u) - gamma u_t + f on an (ny, nx) grid (leapfrog, dx = 1, sim time units), absorbing sponge at the
    edges, rigid walls where `wall` is True. `drive(sim, t)` may return a source array and/or set u directly."""

    def __init__(self, nx=480, ny=270, c=1.0, dt=0.5, sponge=28, gamma=0.0, wall=None):
        self.nx, self.ny, self.dt = nx, ny, dt
        self.c2 = np.full((ny, nx), c * c) if np.isscalar(c) else np.asarray(c, float) ** 2
        y, x = np.mgrid[0:ny, 0:nx]
        d = np.minimum.reduce([x, nx - 1 - x, y, ny - 1 - y]).astype(float)
        self.damp = gamma + 0.35 * np.clip(1 - d / sponge, 0, 1) ** 2
        self.wall = np.zeros((ny, nx), bool) if wall is None else wall
        self.u = np.zeros((ny, nx)); self.up = np.zeros((ny, nx)); self.t = 0.0
        self.drive = None

    def lap(self, u):
        p = np.pad(u, 1, mode="edge")                  # no wrap-around
        return p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:] - 4 * u

    def step(self, n=1):
        dt, g = self.dt, self.damp
        for _ in range(n):
            f = self.drive(self, self.t) if self.drive else None
            acc = self.c2 * self.lap(self.u)
            if f is not None: acc = acc + f
            un = (2 * self.u - self.up * (1 - g * dt / 2) + dt * dt * acc) / (1 + g * dt / 2)
            un[self.wall] = 0.0
            self.up, self.u = self.u, un
            self.t += dt
        return self

    def run_to(self, t_sim):
        n = int((t_sim - self.t) / self.dt)
        if n > 0: self.step(n)
        return self


def plane_source(x0=34, amp=0.6, lam=30.0, c=1.0, ramp=60.0, width=2.5, nx=480):
    """Drive: a smooth vibrating bar (Gaussian band of forcing around column x0) making clean plane waves to the right."""
    w = 2 * np.pi * c / lam
    band = np.exp(-0.5 * ((np.arange(nx) - x0) / width) ** 2)[None, :]
    gain = amp * 2 * w * c / (np.sqrt(2 * np.pi) * width)

    def drive(sim, t):
        return gain * np.sin(w * t) * min(1.0, t / ramp) * band
    return drive


def water_rgba(sim, gain=26.0, spec=0.9, light=(-0.6, 0.8), color=TEAL, wall_color=(26, 34, 40), up=2):
    """Ripple-tank look: crests focus light (bright lines from -lap u) plus a specular sheen from the slope, on black.
    Shading is computed on the sim grid and only then upsampled (a Laplacian of an upsampled grid leaves a comb)."""
    u = sim.u
    pu = np.pad(u, 1, mode="edge")
    lap = pu[:-2, 1:-1] + pu[2:, 1:-1] + pu[1:-1, :-2] + pu[1:-1, 2:] - 4 * u
    gy, gx = np.gradient(u)
    k = np.clip(-lap * gain, 0, 1) ** 0.8
    sp = np.clip((gx * light[0] - gy * light[1]) * 1.8, 0, 1) ** 1.5 * spec
    I = np.clip(0.07 + 0.9 * k + sp, 0, 1)
    if up != 1: I = np.clip(ndi.zoom(I, up, order=3), 0, 1)
    c = _rgb(color)
    rgb = c * np.clip(I / 0.7, 0, 1)[..., None] + (_WHITE - c) * np.clip((I - 0.7) / 0.3, 0, 1)[..., None] * 0.8
    out = np.zeros(I.shape + (4,), np.uint8)
    out[..., :3] = np.clip(rgb, 0, 255); out[..., 3] = 255
    if sim.wall.any():
        wl = ndi.zoom(sim.wall.astype(float), up, order=1) > 0.5 if up != 1 else sim.wall
        out[wl, :3] = wall_color
        rim = wl & ~ndi.binary_erosion(wl, iterations=2)
        out[rim, :3] = (110, 140, 150)
    return out


def sim_field_rgba(sim, scale=1.0, up=2, alpha="solid"):
    """A simulation's u in the signed field palette."""
    u = ndi.zoom(sim.u, up, order=1) if up != 1 else sim.u
    return field_rgba(u / scale, alpha=alpha)


class SimImage(ImageMobject):
    """Shows a WaveSim on the global clock: sim time = rate x (scene time - t_start). `rate` may be a ValueTracker
    (speed changes; sim time then accumulates rate x frame time). render(sim) -> RGBA. Call .track(scene)."""

    def __init__(self, sim, render, width, t_start, rate=40.0, prerun=0.0):
        self.sim, self.render, self.t_start, self.rate = sim, render, t_start, rate
        if prerun > 0: sim.run_to(prerun)
        self.t_off = sim.t
        self._last, self._tsim = None, sim.t            # NOT self.target: Mobject.target is reserved by Manim
        super().__init__(render(sim))
        self.set_resampling_algorithm(RESAMPLING_ALGORITHMS["bilinear"])
        self.width = width

    def update_to(self, t):
        if isinstance(self.rate, ValueTracker):
            if self._last is None: self._last = t
            self._tsim += max(0.0, t - self._last) * self.rate.get_value()
            self._last = t
            tgt = self._tsim
        else:
            tgt = self.t_off + max(0.0, t - self.t_start) * self.rate
        self.sim.run_to(tgt)
        self.pixel_array = self.render(self.sim)
        return self

    def track(self, scene):
        self.add_updater(lambda m, dt: m.update_to(scene.now()))
        return self

    def freeze(self):
        self.clear_updaters(); return self


# ---------------------------------------------------------------- waves as curves
def wave_path(axes, f, x_range, color, width=4, n=400):
    xs = np.linspace(*x_range, n)
    return VMobject().set_points_smoothly([axes.c2p(x, f(x)) for x in xs]).set_stroke(color, width)


def signed_fill(axes, f, x_range, n=300, opacity=0.35):
    """Lobes of f filled POS where f > 0 and NEG where f < 0, down to the axis."""
    xs = np.linspace(*x_range, n); ys = np.array([f(x) for x in xs])
    g = VGroup()
    s = np.sign(ys); start = 0
    for i in range(1, n + 1):
        if i == n or s[i] != s[start]:
            seg = range(start, i)
            if len(seg) > 1 and s[start] != 0:
                pts = [axes.c2p(xs[k], ys[k]) for k in seg]
                poly = Polygon(axes.c2p(xs[seg[0]], 0), *pts, axes.c2p(xs[seg[-1]], 0))
                poly.set_stroke(width=0).set_fill(POS if s[start] > 0 else NEG, opacity)
                g.add(poly)
            start = i
    return g


def packet(start, end, color, lam=0.35, sigma=0.5, amp=0.22, center=0.5, n=220, width=3.5):
    """A pulse drawn as a wave packet along start -> end: a sinusoid of wavelength `lam` under a Gaussian envelope."""
    start, end = np.array(start, float), np.array(end, float)
    d = end - start; L = np.linalg.norm(d); u = d / L; nrm = np.array([-u[1], u[0], 0])
    xs = np.linspace(-3 * sigma, 3 * sigma, n)
    c0 = start + u * (center * L)
    pts = [c0 + u * x + nrm * amp * np.exp(-0.5 * (x / sigma) ** 2) * np.sin(2 * np.pi * x / lam) for x in xs]
    return VMobject().set_points_smoothly(pts).set_stroke(color, width)


def dashed_hline(x0, x1, y, color=DIM, width=2.5, dash=0.12):
    return DashedLine([x0, y, 0], [x1, y, 0], dash_length=dash).set_stroke(color, width)


def check_mark(s=0.18, color=GREEN, width=5):
    return VMobject().set_points_as_corners([LEFT * s + UP * 0.05, DOWN * s * 0.7 + LEFT * 0.02, RIGHT * s * 1.2 + UP * s]).set_stroke(color, width)


def cross_mark(s=0.14, color=BAD, width=4):
    return VGroup(Line(UL * s, DR * s), Line(UR * s, DL * s)).set_stroke(color, width)



# ================================================================ lumen plates: 3D pictures from the GPU renderer (lumen.py)
# A GLPlate is a live image rendered on the GPU for every film frame as a pure function of the global time. It lives in
# the PICTURE BAND (full width, y from -2.30 to 4.0) so burned-in captions always sit on black, and it is the bottom
# layer: Manim text and maths are drawn over it. Labels follow 3D points with plate.p2m(P).
import lumen
from lumen import Camera, lin

FRAME_W = 128 / 9                                  # 14.222 Manim units = 1920 px
BAND_H = FRAME_W * 850 / 1920                      # 6.296
BAND_BOTTOM = -2.30
BAND_CENTER = np.array([0.0, BAND_BOTTOM + BAND_H / 2, 0.0])
_STAGES = {}


def get_stage(px=(1920, 850), **kw):
    key = (tuple(px), tuple(sorted(kw.items())))
    if key not in _STAGES: _STAGES[key] = lumen.Stage(px[0], px[1], **kw)
    return _STAGES[key]


class GLPlate(ImageMobject):
    """A lumen picture on the global clock.

        plate = GLPlate(cam=lambda t: Camera(eye=..., target=..., fov=30), draw=lambda t, st: st.strands(...)).track(self)
        self.add(plate); self.play(plate.alpha_vt.animate.set_value(1), run_time=1)      # fade in (starts dark)
        label.add_updater(lambda m, dt: m.move_to(plate.p2m(P) + UP * 0.3))             # a label that follows a 3D point

    cam(t) -> lumen.Camera and draw(t, st) must be pure functions of the global time t (no wall clock, no per-frame
    randomness: seed any random layout once, outside). draw adds light to the stage `st` (strands, sheet, points).
    `alpha_vt` is the plate's master brightness (0..1); finish() fades it out automatically. Never FadeIn/FadeOut a
    plate (that freezes it): animate alpha_vt. Move it only with live(plate.animate...). mblur=K averages K sub-frames
    over the shutter for motion blur (use 3-4 on shots with fast light).
    `flat=True` gives a 2D plate whose world coordinates ARE Manim coordinates (z = 0): glowing curves and dots drawn
    exactly where a Manim mobject at the same coordinates would be.
    """

    def __init__(self, draw, cam=None, px=(1920, 850), width=FRAME_W, center=None, mblur=1, shutter=0.5 / 60,
                 a0=0.0, flat=False, stage=None, **stage_kw):
        self.px = tuple(px)
        self.stage = stage or get_stage(self.px, **stage_kw)
        self.draw_fn, self.mblur, self.shutter = draw, int(mblur), shutter
        self.alpha_vt = ValueTracker(a0)
        self._scene = None
        self._t = 0.0
        super().__init__(np.zeros((self.px[1], self.px[0], 4), np.uint8))
        self.set_resampling_algorithm(RESAMPLING_ALGORITHMS["bilinear"])
        self.width = width
        self.move_to(BAND_CENTER if center is None else center)
        if flat:
            c0 = self.get_center()
            fc = Camera.flat(self.width, self.height, (c0[0], c0[1]))
            self.cam_fn = lambda t: fc
        else:
            asp = self.px[0] / self.px[1]
            self.cam_fn = lambda t: cam(t).with_aspect(asp)

    def cam_at(self, t=None):
        return self.cam_fn(self._now() if t is None else t)

    def _now(self):
        return self._scene.now() if self._scene is not None else self._t

    def p2m(self, P, t=None):
        """World point(s) (...,3) -> Manim coordinates (...,3) on this plate at global time t (default: now)."""
        ndc, w = self.cam_at(t).project(P)
        c = self.get_center()
        out = np.zeros(ndc.shape[:-1] + (3,))
        out[..., 0] = c[0] + ndc[..., 0] * self.width / 2
        out[..., 1] = c[1] + ndc[..., 1] * self.height / 2
        return out

    def px_per_unit(self, P, t=None):
        """Manim units per world unit at world point P (for sizing a label or a 2D overlay to a 3D object)."""
        cam = self.cam_at(t)
        _, w = cam.project(P)
        return cam.focal / max(float(w), 1e-6) * self.height / 2 if cam.fov else cam.focal * self.height / 2

    def update_to(self, t):
        self._t = t
        a = float(self.alpha_vt.get_value())
        st = self.stage
        if a <= 0.002:                                  # off: fully transparent (whatever is beneath shows through)
            self.pixel_array = np.zeros((self.px[1], self.px[0], 4), np.uint8)
            return self
        K = max(1, self.mblur)
        for k in range(K):
            tk = t + ((k + 0.5) / K - 0.5) * self.shutter if K > 1 else t
            st.begin(self.cam_fn(tk))
            self.draw_fn(tk, st)
            st.accumulate(1.0 / K, first=(k == 0))
        img = st.resolve(master=1.0)
        img[..., 3] = int(round(255 * min(a, 1.0)))     # the plate's brightness is its alpha: over black it dims,
        self.pixel_array = img                          # over another plate it cross-dissolves
        return self

    def track(self, scene):
        self._scene = scene
        self.add_updater(lambda m, dt: m.update_to(scene.now()))
        self.update_to(scene.now())
        return self

    def freeze(self):
        self.clear_updaters(); return self


def follow(mob, plate, P, offset=ORIGIN):
    """Make a Manim mobject follow a 3D point P (array, or a function of global time) on a plate, with a screen offset."""
    def upd(m, dt=0):
        p = P(plate._now()) if callable(P) else P
        m.move_to(plate.p2m(p) + offset)
    mob.add_updater(upd); upd(mob)
    return mob


# ---------------------------------------------------------------- plate looks and motion helpers

STAGE3D = dict(fog=0.03, exposure=1.05, bloom=1.1, threshold=(0.5, 0.9, 0.12))
STAGE2D = dict(fog=0.0, exposure=1.0, bloom=0.85, threshold=(0.5, 0.9, 0.12), fade=(40, 0, 0, 0.0))
TAU = 2 * np.pi


def plate3d(draw, cam, mblur=1, **kw):
    """A 3D lumen plate with the standard look (fog, bloom). cam(t) -> Camera, draw(t, st)."""
    return GLPlate(draw, cam, mblur=mblur, **{**STAGE3D, **kw})


def plate2d(draw, **kw):
    """A flat lumen plate: world (x, y, 0) = Manim (x, y). For glowing arrows, spirals and curves."""
    return GLPlate(draw, flat=True, **{**STAGE2D, **kw})


def clamp01(x):
    return np.clip(x, 0.0, 1.0)


def ramp(t, t0, t1):
    """0 before t0, 1 after t1, smooth (ease in-out) between. The building block for pure-function-of-time motion."""
    x = clamp01((np.asarray(t, float) - t0) / max(t1 - t0, 1e-9))
    return x * x * (3 - 2 * x)


def lerp(a, b, x):
    return np.asarray(a, float) * (1 - x) + np.asarray(b, float) * x


def orbit(az, el=14.0, dist=9.5, target=(0, 0, 0), fov=30.0, roll=0.0):
    """Camera on a sphere around `target`: az, el in degrees (az 0 = looking from +x), dist in world units."""
    a, e = np.radians(az), np.radians(el)
    tg = np.asarray(target, float)
    eye = tg + dist * np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    return Camera(eye=eye, target=tg, fov=fov, roll=roll)


_RNG = np.random.default_rng(7)
_DUST_P = _RNG.uniform(-1, 1, (1100, 3)) * np.array([30, 30, 16])
_DUST_I = _RNG.uniform(0.12, 1.0, 1100) ** 2.2


def dust(st, a=1.0):
    """A fixed field of faint points far and near: gives a moving camera parallax. Same in every act."""
    if a > 0.002: st.points(_DUST_P, "#9FB8D8", size=1.15, intensity=_DUST_I * 1.5 * a)


def P3(x, y=None, z=0.0):
    """2D points -> (...,3) for a flat plate: P3(xs, ys) or P3(array[...,2])."""
    if y is None:
        x = np.asarray(x, float); return np.concatenate([x[..., :2], np.zeros(x.shape[:-1] + (1,))], -1)
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
    return np.stack([x, y, np.zeros_like(x) + z], -1)


def ring_pts(c, R, n=256, a=1.0, b=1.0, rot=0.0):
    """A horizontal ring (or ellipse with semi-axes a*R, b*R, turned by rot) centred at c: (n+1, 3), closed."""
    ph = np.linspace(0, TAU, n + 1)
    x, y = a * R * np.cos(ph), b * R * np.sin(ph)
    cr, sr = np.cos(rot), np.sin(rot)
    return np.stack([c[0] + cr * x - sr * y, c[1] + sr * x + cr * y, c[2] + 0 * ph], -1)




# ---------------------------------------------------------------- glowing 2D marks for flat plates (Manim coordinates)
def g_arrow(st, a, b, color=VIOLET, width=0.03, intensity=2.2, head=0.2, alpha=1.0):
    """A glowing arrow from a to b (2D or 3D points) on any plate. head = head length as a fraction of the arrow
    (capped). alpha fades it."""
    a = np.asarray(a, float); b = np.asarray(b, float)
    if a.shape[-1] == 2: a, b = np.append(a, 0.0), np.append(b, 0.0)
    d = b - a; L = np.linalg.norm(d)
    if L < 1e-6 or alpha <= 0.002: return
    u = d / L; nrm = np.array([-u[1], u[0], 0.0])
    hl = min(head * L, 0.22 + 0.0 * L); hw = hl * 0.42
    st.strands(np.stack([a, b - u * hl * 0.5]), color, width=width, intensity=intensity * alpha, world=True)
    st.strands(np.stack([b - u * hl + nrm * hw, b, b - u * hl - nrm * hw]), color, width=width * 0.9, intensity=intensity * alpha, world=True)


def g_curve(st, x, y, color="#FFFFFF", width=0.03, intensity=2.0, closed=False):
    st.strands(P3(x, y), color, width=width, intensity=intensity, world=True, closed=closed)


def g_dot(st, p, color="#FFFFFF", size=0.06, intensity=4.0):
    p = np.asarray(p, float)
    st.points(np.append(p, 0.0)[None] if p.shape[-1] == 2 else p[None], color, size=size, intensity=intensity, world=True)


# ---------------------------------------------------------------- honesty tags, qualifiers, title typography
def tag3d(s="illustration", extra=None, fs=26):
    """The honesty tag for every 3D drawing (place it top-right, above the plate's content). Say what was simplified,
    e.g. tag3d(extra="one dimension of space left out")."""
    if extra: s += r" \textperiodcentered\ " + extra
    return Tex(r"\mbox{\textit{" + s + "}}", font_size=fs, color=DIM)


def qual(s, fs=34, color=HIST):
    """A load-bearing qualifier (a condition the referee insisted on): readable size, never DIM, backed so it reads
    over glow. Use for 'chosen by the authors', 'in this model only', 'a sketch, not the proof', etc."""
    return backed(Tex(r"\mbox{" + s + "}", font_size=fs, color=color), pad=0.1, opacity=0.78)


PAPER = SCRIPT.get("paper", {})     # script.json "paper": {"title", "authors", "affiliations", "id", "date"}


def title_block(top=3.55, end_card=False):
    """The film's title typography from script.json["paper"]. Returns a dict of positioned mobjects in the upper part
    of the band: title, rule, name, affil, paper, arx (and, for the end card, cr1, cr2). FadeIn them in that order."""
    b = {}
    b["title"] = Tex(TITLE, font_size=68 if end_card else 76).move_to([0, top - 0.55, 0])
    b["rule"] = Line(LEFT * 3.4, RIGHT * 3.4).set_stroke(GOLD, 1.8, 0.85).next_to(b["title"], DOWN, buff=0.24)
    b["name"] = Tex(r"\mbox{" + PAPER.get("authors", "Author names") + "}", font_size=40).next_to(b["rule"], DOWN, buff=0.34)
    b["affil"] = Tex(r"\mbox{" + PAPER.get("affiliations", "Institutions") + "}", font_size=30, color=DIM).next_to(b["name"], DOWN, buff=0.16)
    b["paper"] = Tex(r"\mbox{\textit{" + PAPER.get("title", "Paper title") + "}}", font_size=32).next_to(b["affil"], DOWN, buff=0.4)
    b["arx"] = Tex(r"\mbox{" + PAPER.get("id", "") + r" \textperiodcentered\ " + PAPER.get("date", "") + "}", font_size=28, color=DIM).next_to(b["paper"], DOWN, buff=0.14)
    if end_card:
        b["cr1"] = Tex(r"\mbox{" + PAPER.get("credits", r"illustrations: our own \textperiodcentered\ data and formulas: the paper, as credited on screen") + "}",
                       font_size=24, color=DIM).next_to(b["arx"], DOWN, buff=0.5)
        b["cr2"] = Tex(r"\mbox{narration and music: ElevenLabs \textperiodcentered\ made with Lucida}", font_size=24, color=DIM).next_to(b["cr1"], DOWN, buff=0.1)
    return b
