"""Shared kit for a 3Blue1Brown-style paper film (Manim CE 0.21). Every act imports this: `from kit import *`.

Copy this file into a film folder (scripts/new_film.sh does it) and extend it there with the film's own helpers. Once act
builders are running, do NOT edit it (they all import it); put act-specific helpers in the act files instead.

TIME. All cue times are GLOBAL film seconds from timeline.json (voice.py). An act renders the window [T0, T1) of the film;
`self.until(t)` / `self.at(t, ...)` take global times; W(line, word) gives a spoken word's start. ACTS gives each act's
window, cut in the silence between its last line and the next act's first line, so the act videos concatenate in sync.
The acts come from script.json: segments carry an "act" name; acts are lettered A, B, C... in order of appearance.
Anything driven by time (simulations, measured-data movies) reads `self.now()` in an updater that SETS its state from
the global clock (never accumulates dt). Such updaters MUST take dt (`lambda m, dt: ...`): Manim freezes the frame during
wait() unless some updater is time-based.

COLOUR. One meaning per colour for the whole film. Assign meanings in STORYBOARD.md (e.g. "GOLD = the reference wave")
and never reuse a colour for another meaning. Signed data (fields, deviations) use field_rgba: POS blue / NEG orange on
black, zero = black.

LAYOUT. Keep everything above y = SAFE_Y (-2.45) while anyone speaks: burned-in captions live below it (keep a margin:
lowest pixel above y = -2.30). Safe area x in [-6.7, 6.7], y <= 3.7. Text: font_size >= 34 for labels, 40-52 statements,
60+ titles. At most ~3 new things at once.

DATA vs ILLUSTRATION. The paper's numbers and figures (when the licence allows) are data: label with credit(). Our own
simulations, schematic curves and sketches are illustrations: label with illus().
"""
import json
from pathlib import Path

import numpy as np
from manim import *
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parent
SCRIPT = json.loads((ROOT / "script.json").read_text())
TITLE = SCRIPT.get("title", "")
CREDIT = SCRIPT.get("credit", "")              # e.g. r"Ashoka, Lim, Rao \& Zimin, arXiv:2603.02362 (CC BY 4.0)"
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


# ================================================================ lumen plates: pictures drawn with light (lumen.py)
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


# ================================================================ "A Clock Made of Light": the film's own kit
# COLOUR = MEANING (the whole film)
#   BLUE   light spreading out from the earlier event: the lower wall of a diamond, any future light cone
#   TEAL   light converging on the later event: the upper wall
#   GOLD   the rim (corner S), the landmark, and the clock reading taken there
#   WHITE  the one ray the clock is read along, its bead and ticks; plain statements
#   ORANGE gravitational waves: the distortion (shear) of a beam, gravitons
#   VIOLET quantum amplitudes (arrows) and ghost copies of a geometry held "at once"
#   CRIMSON infinity, divergence, configurations ruled out
#   GREEN  finite, agreement, a check that passes
#   HIST   earlier science and citations;  DIM  notes and honesty tags
# WORLD: z is time (up), x and y are space, light travels at 45 degrees. One dimension of space is left out, so a rim
# drawn as a ring stands for a sphere, and "distortion of the beam" is drawn as circles becoming ellipses.
WALL_LO, WALL_UP, RIM, RAY, WAVE, GHOST, INF, FIN = BLUE, TEAL, GOLD, "#FFFFFF", ORANGE, VIOLET, CRIMSON, GREEN
PHOTON = "#CFE8FF"
STAGE3D = dict(fog=0.03, exposure=1.05, bloom=1.1, threshold=(0.5, 0.9, 0.12))
STAGE2D = dict(fog=0.0, exposure=1.0, bloom=0.85, threshold=(0.5, 0.9, 0.12), fade=(40, 0, 0, 0.0))
TAU = 2 * np.pi


def plate3d(draw, cam, mblur=1, **kw):
    """A 3D lumen plate with the film's standard look (fog, bloom). cam(t) -> Camera, draw(t, st)."""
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


def cone_grid(apex, r0, r1, sign=1, nphi=144, nr=36):
    """A light cone from `apex`: sign=+1 opens upward (future), -1 opens downward (past). Grid (nphi, nr, 3) of points
    at radius r0..r1 from the axis (height = sign * radius)."""
    ph = np.linspace(0, TAU, nphi, endpoint=False)
    r = np.linspace(r0, r1, nr)
    PH, RR = np.meshgrid(ph, r, indexing="ij")
    return np.stack([apex[0] + RR * np.cos(PH), apex[1] + RR * np.sin(PH), apex[2] + sign * RR], -1)


class Diamond:
    """A causal diamond in the film's 2+1 picture: lower tip p, upper tip q, rim of radius R at the centre height.
    eps is the cap size as a fraction of R (the paper cuts the tips off with small caps)."""

    def __init__(self, c=(0, 0, 0), R=2.4, eps=0.07):
        self.c, self.R, self.eps = np.asarray(c, float), float(R), float(eps)
        self.p, self.q = self.c - [0, 0, R], self.c + [0, 0, R]

    def rim(self, n=300): return ring_pts(self.c, self.R, n)

    def cap(self, which="lo", n=72, frac=1.0):
        e = self.eps * self.R * frac
        return ring_pts(self.p + [0, 0, e] if which == "lo" else self.q - [0, 0, e], e, n)

    def ray(self, phi, s, which="lo", capfrac=1.0):
        """Point on a wall at angle phi. Lower wall: s = 0 at the cap edge, 1 at the rim. Upper wall: s = 0 at the rim,
        1 at the upper cap edge. s may be an array."""
        s = np.asarray(s, float); e = self.eps * capfrac
        r = (e + s * (1 - e)) * self.R if which == "lo" else (1 - s * (1 - e)) * self.R
        z = self.p[2] + r if which == "lo" else self.q[2] - r
        return np.stack([self.c[0] + r * np.cos(phi), self.c[1] + r * np.sin(phi), z + 0 * r], -1)


def draw_diamond(st, D, t=0.0, a=1.0, lo=1.0, up=1.0, rim=1.0, caps=0.0, gens=96, beads=0.0, beads_up=0.0,
                 speed=0.16, col_lo=WALL_LO, col_up=WALL_UP, col_rim=RIM, front=1.0, fill=0.012):
    """The signature object: a diamond woven from light rays.
    lo / up: how far each wall has grown from its tip (0..1); a bright ring marks the growing edge while 0 < grow < 1.
    rim: brightness of the gold rim. caps: 0 = sharp tips, 1 = tips cut off by small caps (animate it to slice them).
    beads / beads_up: brightness of light climbing the lower / upper wall. a: overall brightness."""
    if a <= 0.002: return
    R, e = D.R, max(D.eps * caps, 0.004)
    style = dict(grid=(gens, 0), lw=(0.5, 0.5), line=0.75, fill=fill, rim=0.22, back=0.5, wrap_u=True)
    for which, grow, col, sign, apex in (("lo", lo, col_lo, 1, D.p), ("up", up, col_up, -1, D.q)):
        if grow <= 0.002: continue
        r1 = e * R + grow * (1 - e) * R
        G = cone_grid(apex, e * R, r1, sign)
        st.sheet(G, col, intensity=a, **style)
        if grow < 0.999 and front > 0:
            st.strands(ring_pts(apex + [0, 0, sign * r1], r1, 200), "#FFFFFF", width=0.014, intensity=2.6 * a * front, world=True)
    if rim > 0.002:
        st.strands(D.rim(), col_rim, width=0.0068 * R, intensity=3.0 * a * rim, world=True)
    if caps > 0.02:
        st.strands(D.cap("lo", frac=caps), "#FFFFFF", width=0.008, intensity=1.7 * a * caps, world=True)
        st.strands(D.cap("up", frac=caps), "#FFFFFF", width=0.008, intensity=1.7 * a * caps, world=True)
    n = gens
    phi = np.linspace(0, TAU, n, endpoint=False)
    for which, b in (("lo", beads), ("up", beads_up)):
        if b <= 0.002: continue
        s = (t * speed + (np.arange(n) * 0.6180339887) % 1.0) % 1.0
        grow = lo if which == "lo" else up
        fade = np.sin(np.pi * s) ** 0.5 * (s <= grow if which == "lo" else (1 - s) <= grow)
        for k, (ds, I) in enumerate(((0.0, 2.4), (-0.012, 1.2), (-0.026, 0.55), (-0.044, 0.22))):
            pts = np.stack([D.ray(p_, clamp01(s_ + ds), which, caps) for p_, s_ in zip(phi, s)])
            st.points(pts, PHOTON, size=0.0065 * R * (1 - 0.15 * k), intensity=I * a * b * fade, world=True)


def draw_diamond_lite(st, c, R, a=1.0, gens=20, rim=1.0, col_lo=WALL_LO, col_up=WALL_UP, col_rim=RIM, lo=1.0, up=1.0, width=0.006):
    """A cheap diamond made only of strands, for walls of many diamonds. c = centre, R = rim radius."""
    if a <= 0.002: return
    c = np.asarray(c, float)
    ph = np.linspace(0, TAU, gens, endpoint=False)
    rimp = np.stack([c[0] + R * np.cos(ph), c[1] + R * np.sin(ph), c[2] + 0 * ph], -1)
    if lo > 0.002:
        tip = c - [0, 0, R]
        st.segments(np.repeat(tip[None], gens, 0), lerp(tip, rimp, lo), col_lo, width=width, intensity=0.9 * a, world=True)
    if up > 0.002:
        tip = c + [0, 0, R]
        st.segments(np.repeat(tip[None], gens, 0), lerp(tip, rimp, up), col_up, width=width, intensity=0.9 * a, world=True)
    if rim > 0.002:
        st.strands(ring_pts(c, R, 72), col_rim, width=width * 1.5, intensity=2.0 * a * rim, world=True)


def wall_centres(nx=7, nz=4, R=1.0):
    """Centres of an argyle wall of diamonds in the x-z plane (y = 0): each one's rim touches its neighbours' tips."""
    out = []
    for j in range(nz):
        for i in range(-nx, nx + 1):
            x = 2 * R * i + (R if j % 2 else 0.0)
            if abs(x) <= nx * 2 * R: out.append((x, 0.0, R * j))
    out = np.array(out)
    out[:, 2] -= out[:, 2].mean()
    return out


def cone_lean(X, Y, mass=1.0):
    """How far a small cone at floor position (X, Y) leans toward a heavy body at the origin, per unit of height
    (illustrative). Returns (..., 2). Shared by cone_field and the falling-ball track so they always agree."""
    X, Y = np.asarray(X, float), np.asarray(Y, float)
    r = np.hypot(X, Y)
    d = -np.stack([X, Y], -1) / np.maximum(r, 1e-6)[..., None]
    return d * (mass * 0.78 * 2.2 / (r + 1.1))[..., None]


def cone_field(st, t=0.0, a=1.0, mass=0.0, ghosts=0.0, nx=6, ny=4, pitch=1.5, h=0.55, n_ghost=4, col=GOLD, floor=1.0, sway=None,
               only=None):
    """A floor of small light cones (the geometry). mass (0..1) tips them toward a heavy body at the origin; ghosts
    (0..1) splits each cone into several copies leaning different ways at once, slowly breathing (deterministic).
    sway(X, Y, t) -> (n, 2) adds a lean (use `ripple_sway` for a passing gravitational wave); only(X, Y) -> weights
    0..1 restricts the ghosting to some cones (e.g. one cone in the foreground)."""
    if a <= 0.002: return
    xs = np.arange(-nx, nx + 1) * pitch; ys = np.arange(-ny, ny + 1) * pitch
    X, Y = [v.ravel() for v in np.meshgrid(xs, ys, indexing="ij")]
    r = np.hypot(X, Y); keep = r > 0.8 * pitch * (mass > 0.02) - 1e-9
    X, Y, r = X[keep], Y[keep], r[keep]
    gh = np.ones(len(X)) if only is None else np.asarray(only(X, Y), float)      # per-cone ghosting weight (0..1)
    base_lean = cone_lean(X, Y, mass) + (sway(X, Y, t) if sway is not None else 0.0)
    ph = np.linspace(0, TAU, 14, endpoint=False)
    K = n_ghost if ghosts > 0.02 else 1
    idx = np.arange(len(X))
    for k in range(K):
        if K > 1:
            ang = idx * 2.399963 + k * TAU / K + 0.25 * np.sin(0.45 * t + idx * 0.7 + k)
            mag = ghosts * gh * (0.34 + 0.14 * np.sin(0.6 * t + idx * 1.3 + 2.1 * k))
            lean = base_lean + np.stack([np.cos(ang), np.sin(ang)], -1) * mag[:, None]
            g01 = clamp01(ghosts * 2.0) * gh                       # 0: K identical copies (weight 1/K each); 1: spread ghosts
            w = (1.0 / K) * (1 - g01) + (1.0 / K ** 0.55) * g01
        else:
            lean, w = base_lean, np.ones(len(X))
        base = np.stack([X, Y, 0 * X], -1)
        top = np.stack([X[:, None] + h * np.cos(ph)[None] + lean[:, :1] * h, Y[:, None] + h * np.sin(ph)[None] + lean[:, 1:] * h,
                        np.full((len(X), len(ph)), h)], -1)
        A = np.repeat(base[:, None], len(ph), 1)
        colr = GHOST if K > 1 else col
        mx = clamp01(ghosts * 1.4 * gh)[:, None, None]
        mixc = np.broadcast_to(lin(col) * (1 - mx) + lin(colr) * mx, top.shape).copy()
        st.segments(A, top, mixc.reshape(-1, 3)[:, None, :].repeat(2, 1), width=0.007, intensity=0.75 * a * np.repeat(w, len(ph))[:, None], world=True)
        st.strands(top, mixc, width=0.011, intensity=1.7 * a * w[:, None], world=True, closed=True)
    if floor > 0.002:
        ex, ey = (nx + 0.5) * pitch, (ny + 0.5) * pitch
        gx = np.arange(-nx - 0.5, nx + 0.51) * pitch; gy = np.arange(-ny - 0.5, ny + 0.51) * pitch
        st.segments(np.stack([gx, 0 * gx - ey, 0 * gx], -1), np.stack([gx, 0 * gx + ey, 0 * gx], -1), "#5577AA", width=0.006, intensity=0.32 * a * floor, world=True)
        st.segments(np.stack([0 * gy - ex, gy, 0 * gy], -1), np.stack([0 * gy + ex, gy, 0 * gy], -1), "#5577AA", width=0.006, intensity=0.32 * a * floor, world=True)


# ---------------------------------------------------------------- the clock and the sheared cone (paper eq. 3.26-3.27)
def shear_bump(v, amp=1.0, v0=0.28, w=0.26):
    """An illustrative distortion profile z(v) along a ray: the beam's cross-section goes circle -> ellipse (axis ratio
    e^z) -> circle between v0 and v0 + w, where v is the area radius as a fraction of its value at the rim."""
    x = clamp01((np.asarray(v, float) - v0) / w)
    return amp * np.sin(np.pi * x) ** 2


def clock_solution(zfun, eps=0.07, n=2000):
    """Solve the paper's null constraint for a distortion profile z(v) (one polarisation):
        Xi(v) = (1/4) Int_eps^v s (dz/ds)^2 ds  >= 0,     u(v) - u(eps) = Int_eps^v exp(Xi(s)) ds      (rim radius = 1)
    Returns v, z, Xi, u (all arrays), with u(eps) = 0, so u[-1] is the clock reading in units where the shear-free
    reading is 1 - eps. Shear can only increase u[-1]."""
    v = np.linspace(eps, 1.0, n)
    z = zfun(v)
    dz = np.gradient(z, v)
    Xi = np.concatenate([[0.0], np.cumsum(0.25 * 0.5 * (v[1:] * dz[1:] ** 2 + v[:-1] * dz[:-1] ** 2) * np.diff(v))])
    eX = np.exp(Xi)
    u = np.concatenate([[0.0], np.cumsum(0.5 * (eX[1:] + eX[:-1]) * np.diff(v))])
    return v, z, Xi, u


def beam_wall(apex, R, v, u, z, hscale=1.0, nphi=144, rot=0.0, upto=1.0):
    """A wall of light whose height is the clock (affine) parameter u and whose cross-section at area radius v*R is an
    ellipse of the same area with axis ratio e^z. Returns a (nphi, n, 3) grid. `upto` (0..1) draws only the part with
    u <= upto * u[-1] (to grow it in steps along the ray)."""
    m = u <= upto * u[-1] + 1e-9
    if m.sum() < 3: m = np.arange(len(u)) < 3
    v, u, z = v[m], u[m], z[m]
    k = max(1, len(v) // 90)
    v, u, z = np.append(v[::k], v[-1]), np.append(u[::k], u[-1]), np.append(z[::k], z[-1])
    ph = np.linspace(0, TAU, nphi, endpoint=False)
    ax, ay = np.exp(z / 2), np.exp(-z / 2)
    x = (v * R * ax)[None] * np.cos(ph)[:, None]; y = (v * R * ay)[None] * np.sin(ph)[:, None]
    cr, sr = np.cos(rot), np.sin(rot)
    return np.stack([apex[0] + cr * x - sr * y, apex[1] + sr * x + cr * y, apex[2] + hscale * R * (u[None] + 0 * x)], -1)


# ---------------------------------------------------------------- glowing 2D marks for flat plates (Manim coordinates)
def g_arrow(st, a, b, color=GHOST, width=0.03, intensity=2.2, head=0.2, alpha=1.0):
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


# ---------------------------------------------------------------- the graviton-pair sum (paper eq. 4.33-4.34)
def pair_terms(s=1.6, K=4000):
    """Term k of the paper's sum, without the overall 1/(2 s^2): exp(-2ik/s) / k^2 (complex), k = 1..K."""
    k = np.arange(1, K + 1)
    return np.exp(-2j * k / s) / k ** 2


def li2_unit(theta, K=200000):
    """Li2(exp(-i theta)) from its series with a tail estimate: the limit the spiral closes on."""
    k = np.arange(1, K + 1)
    return np.sum(np.exp(-1j * k * theta) / k ** 2)


# ---------------------------------------------------------------- the clock gauge (2D, Manim)
class ClockGauge(VGroup):
    """A vertical gauge for the clock reading: a track with ticks, a gold marker driven by `vt` (ValueTracker, in
    units where vmax is the top of the track), and an optional limit line. gauge.y_of(value) gives the Manim y."""

    def __init__(self, height=3.6, vmax=1.6, n_ticks=16, label=r"reading", color=RIM, fs=34):
        super().__init__()
        self.h, self.vmax = height, vmax
        self.vt = ValueTracker(0.0)
        self.track = Line(ORIGIN, UP * height, color=DIM, stroke_width=2.5)
        self.ticks = VGroup(*[Line(LEFT * (0.13 if i % 4 == 0 else 0.08), ORIGIN, color=DIM, stroke_width=2).shift(UP * height * i / n_ticks)
                              for i in range(n_ticks + 1)])
        self.fill = Line(ORIGIN, UP * 0.001, color=color, stroke_width=7)
        self.marker = Triangle(color=color, fill_opacity=1, stroke_width=0).scale(0.11).rotate(-PI / 2)
        self.label = Tex(label, font_size=fs, color=color)
        self.add(self.track, self.ticks, self.fill, self.marker, self.label)
        self.label.next_to(self.track, UP, buff=0.22)
        self._place()
        self.add_updater(lambda m: m._place())

    def y_of(self, v):
        return self.track.get_start()[1] + self.h * self.track_scale() * clamp01(v / self.vmax)

    def track_scale(self):
        return np.linalg.norm(self.track.get_end() - self.track.get_start()) / self.h

    def point_of(self, v):
        a, b = self.track.get_start(), self.track.get_end()
        return a + (b - a) * clamp01(v / self.vmax)

    def _place(self):
        a = self.track.get_start(); p = self.point_of(self.vt.get_value())
        if np.linalg.norm(p - a) > 1e-4: self.fill.put_start_and_end_on(a, p)
        self.marker.move_to(p + RIGHT * 0.2 * self.track_scale())

    def limit_line(self, v, color=INF, fs=30, text=r"limit"):
        """A horizontal limit mark at value v with a label (returns a VGroup to FadeIn)."""
        p = self.point_of(v)
        ln = Line(p + LEFT * 0.3, p + RIGHT * 0.45, color=color, stroke_width=5)
        tx = Tex(text, font_size=fs, color=color).next_to(ln, RIGHT, buff=0.12)
        return VGroup(ln, tx)


# ---------------------------------------------------------------- shared pieces used by several acts
def tag3d(extra=None, fs=26):
    """The honesty tag for every 3D drawing of cones and diamonds (place it top-right, above the plate's content)."""
    s = r"illustration \textperiodcentered\ one dimension of space left out"
    if extra: s += r" \textperiodcentered\ " + extra
    return Tex(r"\mbox{\textit{" + s + "}}", font_size=fs, color=DIM)


def draw_clock(st, D, phi=0.6, s=1.0, ticks=12, a=1.0, bead=1.0, tick_len=0.09, which="lo"):
    """The clock ray on a diamond's wall: a white ray from the bottom up to fraction s (0..1, 1 = the rim), evenly
    spaced tick marks on the part already travelled, and a bright bead at the front. ticks = number along the full ray."""
    if a <= 0.002 or s <= 0.0: return
    ss = np.linspace(0, s, max(2, int(60 * s) + 2))
    st.strands(D.ray(phi, ss, which, 0.0), RAY, width=0.0075 * D.R, intensity=2.8 * a, world=True)
    tang = np.array([-np.sin(phi), np.cos(phi), 0.0])                      # sideways along the wall
    for k in range(1, ticks + 1):
        sk = k / ticks
        if sk > s + 1e-6: break
        p = D.ray(phi, sk, which, 0.0)
        st.strands(np.stack([p - tang * tick_len * D.R / 2.4, p + tang * tick_len * D.R / 2.4]), RAY, width=0.005 * D.R, intensity=2.2 * a, world=True)
    if bead > 0.002:
        st.points(D.ray(phi, s, which, 0.0)[None], "#FFFFFF", size=0.017 * D.R, intensity=5.0 * a * bead, world=True)


def state_card(k=1, w=0.95, h=0.62, color=WAVE, stroke=1.6):
    """A small card standing for ONE state of a diamond: a little wall carrying a wave pattern with k humps (k = 0: none).
    Used wherever states are counted (acts G and H), so a 'state' always looks the same."""
    box = RoundedRectangle(corner_radius=0.08, width=w, height=h).set_stroke(DIM, stroke).set_fill(PANEL, 0.9)
    xs = np.linspace(-w * 0.36, w * 0.36, 60)
    amp = 0.0 if k == 0 else h * 0.2
    ys = amp * np.sin(np.pi * k * (xs - xs[0]) / (xs[-1] - xs[0]))
    wig = VMobject().set_points_smoothly([[x, y, 0] for x, y in zip(xs, ys)]).set_stroke(color if k else DIM, 2.6)
    return VGroup(box, wig)


def inf_sign(fs=72, color=INF):
    return MathTex(r"\infty", font_size=fs, color=color)



# ================================================================ elements that recur across acts (keep them identical)
# ---------------------------------------------------------------- the flash and the floor (acts A, C, I)
def draw_floor(st, a=1.0, nx=8, ny=6, pitch=1.5, z=0.0, color="#5577AA"):
    """A faint floor grid: space at one moment."""
    if a <= 0.002: return
    ex, ey = nx * pitch, ny * pitch
    gx = np.arange(-nx, nx + 0.01) * pitch; gy = np.arange(-ny, ny + 0.01) * pitch
    st.segments(np.stack([gx, 0 * gx - ey, 0 * gx + z], -1), np.stack([gx, 0 * gx + ey, 0 * gx + z], -1), color, width=0.006, intensity=0.32 * a, world=True)
    st.segments(np.stack([0 * gy - ex, gy, 0 * gy + z], -1), np.stack([0 * gy + ex, gy, 0 * gy + z], -1), color, width=0.006, intensity=0.32 * a, world=True)


def draw_flash(st, t, t0, c=(0, 0, 0), speed=1.4, a=1.0, rings=3, rmax=1e9, color="#FFFFFF"):
    """A flash at global time t0 at floor point c: a burst that settles to a bright dot, and a ring of light spreading
    across the floor at `speed` world units per second, with fainter afterglow rings behind it. Returns the ring radius."""
    dt = t - t0
    if dt < 0 or a <= 0.002: return 0.0
    c = np.asarray(c, float)
    burst = 1.0 + 9.0 * np.exp(-dt / 0.18)
    st.points(c[None], color, size=0.05 * (1 + 1.5 * np.exp(-dt / 0.25)), intensity=3.2 * burst * a, world=True)
    r = min(speed * dt, rmax)
    for k in range(rings):
        rk = r - 0.38 * k * min(1.0, dt)
        if rk > 0.02: st.strands(ring_pts(c, rk, 220), color, width=0.016 * (1 - 0.2 * k), intensity=2.8 * a * (0.5 ** k), world=True)
    return r


# ---------------------------------------------------------------- falling the way the cones lean (acts A, I)
def fall_track(start=(4.6, -1.6), n=240, mass=1.0, stop=0.95):
    """A ball released from rest among the leaning cones: it moves across the floor in the direction the local cone
    leans, slowly at first and then faster, and stops just short of the heavy body. Returns (n, 3) floor points,
    evenly spaced in time (so playing them at a steady rate shows it speeding up)."""
    p = np.array(start, float); v = 0.0; pts = [p.copy()]
    for _ in range(n - 1):
        l = cone_lean(p[0], p[1], mass); m = np.linalg.norm(l)
        if np.hypot(*p) > stop and m > 1e-9:
            v += 0.00050 * m
            p = p + l / m * v
        pts.append(p.copy())
    P = np.array(pts)
    return np.concatenate([P, np.full((len(P), 1), 0.04)], 1)


def draw_fall(st, frac, a=1.0, start=(4.6, -1.6), mass=1.0, h=0.55):
    """The ball at fraction `frac` (0..1) of its fall, with its trail on the floor and the cone it is passing through
    picked out in white, leaning the way the ball is going."""
    if a <= 0.002 or frac <= 0: return
    P = fall_track(start, mass=mass)
    i = int(clamp01(frac) * (len(P) - 1))
    if i > 1: st.strands(P[:i + 1], "#FFFFFF", width=0.014, intensity=np.linspace(0.3, 2.4, i + 1) * a, world=True)
    p = P[i]
    l = cone_lean(p[0], p[1], mass)
    ph = np.linspace(0, TAU, 18, endpoint=False)
    top = np.stack([p[0] + h * (np.cos(ph) + l[0]), p[1] + h * (np.sin(ph) + l[1]), 0 * ph + h], -1)
    base = np.array([p[0], p[1], 0.0])
    st.segments(np.repeat(base[None], len(ph), 0), top, "#FFFFFF", width=0.008, intensity=1.1 * a, world=True)
    st.strands(top, "#FFFFFF", width=0.012, intensity=2.0 * a, world=True, closed=True)
    st.points(p[None], "#FFFFFF", size=0.06, intensity=5.5 * a, world=True)


# ---------------------------------------------------------------- a gravitational wave crossing the floor (acts B, D)
def ripple_sway(X, Y, t, t0, origin=(-9.0, 0.0), direction=(1.0, 0.0), speed=2.4, width=1.3, amp=0.55, cycles=1.5):
    """Lean added to the cones at (X, Y) by a wave front that left `origin` at time t0 travelling along `direction`:
    cones inside the front sway from side to side (across the direction of travel). Returns (n, 2)."""
    d = np.asarray(direction, float); d = d / np.linalg.norm(d); n = np.array([-d[1], d[0]])
    s = (np.asarray(X, float) - origin[0]) * d[0] + (np.asarray(Y, float) - origin[1]) * d[1] - speed * (t - t0)
    env = np.exp(-0.5 * (s / width) ** 2)
    return (amp * env * np.sin(TAU * cycles * s / (2.5 * width)))[..., None] * n


def draw_ripple(st, t, t0, origin=(-9.0, 0.0), direction=(1.0, 0.0), speed=2.4, width=1.3, half=5.5, a=1.0, z=0.02):
    """The wave front itself: a few ORANGE lines across the floor, moving with the sway."""
    if a <= 0.002 or t < t0: return
    d = np.asarray(direction, float); d = d / np.linalg.norm(d); n = np.array([-d[1], d[0]])
    c = np.asarray(origin, float) + d * speed * (t - t0)
    for off, I in ((-0.6, 0.5), (-0.2, 1.0), (0.2, 1.0), (0.6, 0.5)):
        p = c + d * off * width
        yy = np.linspace(-half, half, 40)
        wob = 0.12 * np.sin(yy * 1.7 + off * 5 + 2.0 * t)
        pts = np.stack([p[0] + n[0] * yy + d[0] * wob, p[1] + n[1] * yy + d[1] * wob, 0 * yy + z], -1)
        st.strands(pts, WAVE, width=0.02, intensity=1.9 * I * a * np.exp(-0.5 * (yy / (half * 0.75)) ** 4), world=True)


# ---------------------------------------------------------------- gravitons: wave packets on a wall (acts E, F, G, H)
def packet_pts(D, phi, s0, kind="gentle", which="lo", n=70, amp=None):
    """One graviton, drawn as a small wave packet riding a ray of a diamond's wall at angle phi, centred at fraction
    s0 of the way up (see Diamond.ray). kind: "gentle" = one broad hump, "fine" = several short oscillations."""
    w, kk = (0.17, 1.0) if kind == "gentle" else (0.12, 4.0)
    amp = (0.085 if kind == "gentle" else 0.06) * D.R if amp is None else amp
    s = np.linspace(max(0.02, s0 - w), min(0.98, s0 + w), n)
    env = np.exp(-0.5 * ((s - s0) / (w * 0.45)) ** 2)
    tang = np.array([-np.sin(phi), np.cos(phi), 0.0])
    P = D.ray(phi, s, which, 0.0)
    return P + (amp * env * np.sin(TAU * kk * (s - s0) / (2 * w) + (np.pi / 2 if kind == "gentle" else 0.0)))[:, None] * tang \
             - (amp * env * (kind == "gentle"))[:, None] * tang * 0.0, env


def draw_packets(st, D, arr, a=1.0, which="lo"):
    """Draw an arrangement of gravitons on a wall. arr: list of (phi, s0, kind). Same look in every act."""
    if a <= 0.002: return
    for phi, s0, kind in arr:
        P, env = packet_pts(D, phi, s0, kind, which)
        st.strands(P, WAVE, width=0.0085 * D.R, intensity=3.0 * a * (0.25 + 0.75 * env), world=True)


# six fixed arrangements, used wherever "different patterns" are needed, so they are recognisably the same set
ARRANGEMENTS = [
    [(0.35, 0.45, "gentle"), (1.25, 0.62, "fine")],
    [(0.15, 0.70, "fine"), (0.95, 0.40, "gentle"), (1.65, 0.58, "gentle")],
    [(0.55, 0.55, "gentle")],
    [(0.25, 0.38, "fine"), (1.05, 0.72, "fine")],
    [(0.75, 0.50, "gentle"), (1.45, 0.44, "fine"), (0.05, 0.66, "gentle")],
    [(1.15, 0.60, "gentle"), (0.45, 0.74, "fine")],
]


def packet_card(kinds=("gentle", "fine"), w=1.25, h=0.78, tag=None, stroke=1.6):
    """A small card standing for ONE arrangement of gravitons = one state of a diamond: a little wall (a fan of faint
    blue rays) carrying its packets. kinds: tuple of "gentle"/"fine" (may be empty). The 2D twin of draw_packets."""
    box = RoundedRectangle(corner_radius=0.08, width=w, height=h).set_stroke(DIM, stroke).set_fill(PANEL, 0.92)
    fan = VGroup(*[Line([0, -h * 0.36, 0], [x, h * 0.34, 0]).set_stroke(BLUE, 1.2, 0.55) for x in np.linspace(-w * 0.38, w * 0.38, 7)])
    marks = VGroup()
    slots = np.linspace(-w * 0.28, w * 0.28, max(len(kinds), 1))
    for x0, kind in zip(slots, kinds):
        ys = np.linspace(-h * 0.18, h * 0.24, 40)
        y0 = 0.03 * h
        if kind == "gentle":
            xs = x0 + 0.09 * w * np.exp(-0.5 * ((ys - y0) / (h * 0.12)) ** 2)
        else:
            xs = x0 + 0.055 * w * np.exp(-0.5 * ((ys - y0) / (h * 0.13)) ** 2) * np.sin(ys / h * 55)
        marks.add(VMobject().set_points_smoothly([[x * (0.55 + 0.45 * (y + h * 0.36) / (h * 0.7)), y, 0] for x, y in zip(xs, ys)]).set_stroke(WAVE, 2.6))
    g = VGroup(box, fan, marks)
    if tag: g.add(Tex(tag, font_size=26, color=DIM).next_to(box, DOWN, buff=0.06))
    return g


# ---------------------------------------------------------------- the round-by-round sketches (acts B, F)
def wavy(p0, p1, n=5, amp=0.07, color=WAVE, width=3.2):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = p1 - p0; L = np.linalg.norm(d); u = d / L; nrm = np.array([-u[1], u[0], 0.0])
    xs = np.linspace(0, 1, 16 * n + 1)
    pts = [p0 + d * x + nrm * amp * np.sin(TAU * n * x) for x in xs]
    return VMobject().set_points_smoothly(pts).set_stroke(color, width)


def loop_sketch(loops=0, w=1.6, color=WAVE):
    """Two gravitational waves meeting: `loops` closed loops in the middle (0 = first estimate, 1 = first round of
    corrections, 2 = second round). Our own schematic, not a figure from any paper."""
    h = w * 0.42
    L, R = np.array([-w / 2, 0, 0]), np.array([w / 2, 0, 0])
    r = w * 0.11
    cx = [0.0] if loops <= 1 else [-r * 1.05, r * 1.05]
    a_, b_ = np.array([cx[0] - (r if loops else 0), 0, 0]), np.array([cx[-1] + (r if loops else 0), 0, 0])
    g = VGroup(wavy(L + UP * h, a_, 3, color=color), wavy(L + DOWN * h, a_, 3, color=color),
               wavy(b_, R + UP * h, 3, color=color), wavy(b_, R + DOWN * h, 3, color=color))
    for i in range(loops):
        g.add(Circle(radius=r).move_to([cx[i] if loops > 1 else 0.0, 0, 0]).set_stroke(color, 3.2))
    return g


def tray(label, loops=0, w=2.9, h=1.9, color=DIM, fs=30):
    """A labelled tray holding one round of the standard calculation, with its sketch."""
    box = RoundedRectangle(corner_radius=0.12, width=w, height=h).set_stroke(color, 2).set_fill(PANEL, 0.9)
    sk = loop_sketch(loops, w * 0.55).move_to(box.get_center() + UP * 0.18)
    tx = Tex(r"\mbox{" + label + "}", font_size=fs, color=WHITE).next_to(sk, DOWN, buff=0.22)
    if tx.width > w - 0.3: tx.scale_to_fit_width(w - 0.3)
    return VGroup(box, sk, tx)


# ---------------------------------------------------------------- typography shared by the title card and the end card
PAPER_TITLE = r"An algebraic quantization of gravity from the null cone"
AUTHOR = r"Venkatesa Chandrasekaran"
AFFIL = r"Leinweber Institute for Theoretical Physics, Stanford University"
ARXIV = r"arXiv:2611.34924"


def title_block(top=3.55, end_card=False):
    """The film's title typography. Returns a dict of mobjects already positioned in the upper part of the band:
    title, rule, name, affil, paper, arx (and, for the end card, cr1, cr2). FadeIn them in that order."""
    b = {}
    b["title"] = Tex(TITLE, font_size=68 if end_card else 76).move_to([0, top - 0.55, 0])
    b["rule"] = Line(LEFT * 3.4, RIGHT * 3.4).set_stroke(GOLD, 1.8, 0.85).next_to(b["title"], DOWN, buff=0.24)
    b["name"] = Tex(AUTHOR, font_size=40).next_to(b["rule"], DOWN, buff=0.34)
    b["affil"] = Tex(r"\mbox{" + AFFIL + "}", font_size=30, color=DIM).next_to(b["name"], DOWN, buff=0.16)
    b["paper"] = Tex(r"\mbox{\textit{" + PAPER_TITLE + "}}", font_size=32).next_to(b["affil"], DOWN, buff=0.4)
    b["arx"] = Tex(ARXIV + (r" (2026)" if end_card else r" \textperiodcentered\ 25 November 2026"), font_size=28, color=DIM).next_to(b["paper"], DOWN, buff=0.14)
    if end_card:
        b["cr1"] = Tex(r"\mbox{illustrations: our own, with one dimension of space left out \textperiodcentered\ formulas quoted from the paper}", font_size=24, color=DIM).next_to(b["arx"], DOWN, buff=0.5)
        b["cr2"] = Tex(r"\mbox{narration and music: ElevenLabs \textperiodcentered\ made with Lucida}", font_size=24, color=DIM).next_to(b["cr1"], DOWN, buff=0.1)
    return b


def qual(s, fs=34, color=HIST):
    """A load-bearing qualifier (a condition the referee insisted on): readable size, never DIM, backed so it reads
    over glow. Use for 'chosen by the author', 'at fixed mass, all rotations counted', 'a sketch, not the proof', etc."""
    return backed(Tex(r"\mbox{" + s + "}", font_size=fs, color=color), pad=0.1, opacity=0.78)
