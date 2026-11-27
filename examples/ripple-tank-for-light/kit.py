"""Shared kit for "A Ripple Tank for Light" (Manim CE 0.21, 3Blue1Brown style). Every act imports this.

TIME. All cue times are GLOBAL film seconds from timeline.json (voice.py). An act renders the window [T0, T1) of the film;
`self.until(t)` / `self.at(t, ...)` take global times; W(line, word) gives a spoken word's start. ACTS gives each act's
window, cut in the silence between its last line and the next act's first line, so the act videos concatenate in sync.
Anything driven by time (wave simulations, measured-data movies) reads `self.now()` in an updater: it SETS from
T0 + renderer.time each frame (never accumulates dt). Such updaters MUST take dt (`lambda m, dt: ...`): Manim freezes the
frame during wait() unless some updater is time-based.

COLOUR. One meaning per colour for the whole film (see STORYBOARD.md):
    WATER teal     water waves in the school ripple tank (opening and closing only)
    FPOS blue      electric field > 0 (as in the paper's figures: blue = positive)
    FNEG orange    electric field < 0 (the paper's red)              zero field = black
    IMG crimson    the weak imaging pulse (1030 nm) as a beam or wave packet
    SAMP gold      the strong sampling pulse, i.e. the reference
    GREEN green    the 515 nm light made in the crystal, and the interference (cross) term
    INTEN white    brightness: what a camera pixel reports, |E|^2 averaged
    SIM violet     simulations (FDTD)
    TIMEC magenta  arrival time maps (later = brighter)
    width maps     magma (as in the paper), black -> purple -> orange -> pale yellow
    HIST parchment earlier science (Zernike) and citations

LAYOUT. Keep everything above y = SAFE_Y (-2.45) while anyone speaks: burned-in captions live below it. Safe area
x in [-6.7, 6.7], y <= 3.7. Text: font_size >= 34 for labels, 40-52 statements, 60+ titles. At most ~3 new things at once.
DATA vs ILLUSTRATION. Measured maps are the paper's figures turned back into numbers (tools/extract.py), recoloured:
label with paper_credit("Fig. 2A"). Wave simulations and schematic curves are ours: label with illus().
"""
import json
from pathlib import Path

import numpy as np
from manim import *
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parent
TL = json.loads((ROOT / "timeline.json").read_text())
LINES = {l["id"]: l for l in TL["lines"]}
ORDER = [l["id"] for l in TL["lines"]]
DURATION = TL["duration"]
DATA = ROOT / "data"
PANELS = np.load(DATA / "panels.npz")
PMETA = json.loads((DATA / "panels.json").read_text())

# ---------------------------------------------------------------- palette
BG = "#000000"
WATER, FPOS, FNEG, IMG, SAMP, GREEN = "#4FE3D6", "#3DA5FF", "#FF7A3D", "#FF4F6E", "#FFC94A", "#5BF08A"
INTEN, SIM, TIMEC, HIST, BAD = "#E6E6E6", "#B48CFF", "#FF6BD6", "#E8DFC8", "#FC6255"
DIM, FAINT, PANEL = "#9AA0A6", "#30343B", "#0B0D11"
SAFE_Y = -2.45
UI_FONT = "Avenir Next"

# the paper's numbers (FACTS.md)
LAMBDA_NM, CYCLE_FS, CARRIER_THZ = 1030, 3.44, 291      # 1030 nm -> 291 THz, one cycle 3.44 fs
PULSE_FS, BBO_UM, SHG_NM = 200, 5, 515
RES_AS, RES_NM = 100, 200                               # the paper's stated temporal / spatial resolution
F1C_T = [-1.16, -0.50, 0.16, 0.83, 1.50, 2.16]           # Fig 1C delays (fs)
F2A_T = [0, .33, .66, 1.00, 1.33, 1.66, 2.00, 2.33, 2.66, 3.0, 3.33, 3.66]   # Fig 2A delays (fs)
F4_T = [0, .66, 1.33, 2.00, 2.66, 3.33]                  # Fig 4 delays (fs)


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


ACTS = {
    "A": (0.0, _cut("A5", "B1")),               # ripple tank, the camera's average, title
    "B": (_cut("A5", "B1"), _cut("B6", "C1")),  # how a slow camera records a fast wave
    "C": (_cut("B6", "C1"), _cut("C3", "D1")),  # the flake, recorded; phase
    "D": (_cut("C3", "D1"), _cut("D3", "E1")),  # ripples, standing waves, late fringes
    "E": (_cut("D3", "E1"), _cut("E3", "F1")),  # the surprise: pulse width
    "F": (_cut("E3", "F1"), DURATION),          # field lines, close, credits
}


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
        """Fade out everything except `keep`, finishing at global time t."""
        mobs = [m for m in self.mobjects if m not in keep and not isinstance(m, ValueTracker)]
        self.until(t - run_time)
        if mobs: self.play(*[FadeOut(m) for m in mobs], run_time=run_time)

    def finish(self, fade=0.6):
        """Fade everything out so the act ends on black exactly at T1."""
        self.until(self.T1 - fade - 1 / 60)
        mobs = [m for m in self.mobjects if not isinstance(m, ValueTracker)]
        if mobs: self.play(*[FadeOut(m) for m in mobs], run_time=fade)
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
    """Interface text (instrument labels on the apparatus): Avenir Next, never used for the film's own statements."""
    return Text(s, font=UI_FONT, font_size=fs, color=color, weight=weight, **kw)


def illus(s="illustration", fs=28):
    """Tag for anything made up for teaching: our wave simulations, schematic curves."""
    return Tex(r"\textit{" + s + "}", font_size=fs, color=DIM)


def cite(s, fs=30, color=HIST):
    return Tex(s, font_size=fs, color=color)


def paper_credit(what=None, fs=26):
    """Credit line for the paper's data (CC BY 4.0). what: e.g. 'Fig. 2A, recoloured'."""
    s = r"Ashoka, Lim, Rao \& Zimin, arXiv:2603.02362 (CC BY 4.0)"
    if what: s = what + r" \textperiodcentered\ " + s
    return Tex(s, font_size=fs, color=DIM)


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


def scale_bar(img_mob, um, px_per_um, n_px, color=WHITE, fs=26, corner=DR, buff=0.18):
    """A scale bar of `um` micrometres on an image mobject showing n_px data pixels across its width."""
    L = img_mob.width * (um * px_per_um) / n_px
    bar = Line(ORIGIN, RIGHT * L).set_stroke(color, 4)
    lab = Tex(rf"{um}\,$\mu$m", font_size=fs, color=color).next_to(bar, UP, buff=0.06)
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


_POS, _NEG, _WHITE = _rgb(FPOS), _rgb(FNEG), np.array([255.0, 255.0, 255.0])


def field_rgba(s, gamma=1.25, alpha="solid", knee=0.85, bloom=0.55):
    """Signed values s in [-1, 1] -> RGBA uint8 on black: + blue, - orange, 0 black (as light: brightness grows with |s|);
    above `knee` the colour blooms toward white. alpha='solid' (black where s=0) or 'ramp' (transparent where s=0)."""
    s = np.clip(np.asarray(s, float), -1, 1)
    a = np.abs(s)
    lo = (np.clip(a / knee, 0, 1) ** gamma)[..., None]
    hi = np.clip((a - knee) / (1 - knee), 0, 1)[..., None]
    base = np.where(s[..., None] >= 0, _POS, _NEG)
    rgb = base * lo + (_WHITE - base) * hi * bloom
    out = np.zeros(s.shape + (4,), np.uint8)
    out[..., :3] = np.clip(rgb, 0, 255)
    out[..., 3] = 255 if alpha == "solid" else (np.clip(lo[..., 0] * 1.8, 0, 1) * 255).astype(np.uint8)
    return out


def seq_rgba(x, cmap="magma", vmin=None, vmax=None, gamma=1.0, alpha="solid"):
    """Sequential map -> RGBA: cmap is a matplotlib name ('magma', 'gray', 'plasma', 'twilight_shifted') or 'timec'
    (black -> magenta -> white, for arrival time) or 'water' (black -> teal -> white)."""
    x = np.asarray(x, float)
    vmin = np.nanmin(x) if vmin is None else vmin; vmax = np.nanmax(x) if vmax is None else vmax
    u = np.clip((x - vmin) / max(vmax - vmin, 1e-12), 0, 1) ** gamma
    if cmap in ("timec", "water"):
        c = _rgb(TIMEC if cmap == "timec" else WATER)
        rgb = c * np.clip(u / 0.75, 0, 1)[..., None] + (_WHITE - c) * np.clip((u - 0.75) / 0.25, 0, 1)[..., None] * 0.7
    else:
        import matplotlib
        rgb = matplotlib.colormaps[cmap](u)[..., :3] * 255
    out = np.zeros(x.shape + (4,), np.uint8)
    out[..., :3] = np.clip(rgb, 0, 255)
    out[..., 3] = 255 if alpha == "solid" else (np.clip(u * 2.0, 0, 1) * 255).astype(np.uint8)
    return out


def smooth_up(a, factor=4, sigma=0.6, order=3):
    """Gentle denoise + upsample for small figure panels (153 px -> ~600 px) so they look smooth on screen."""
    a = ndi.gaussian_filter(np.asarray(a, float), sigma) if sigma else np.asarray(a, float)
    return ndi.zoom(a, factor, order=order) if factor != 1 else a


def img_mob(rgba, width=None, height=None):
    m = ImageMobject(rgba)
    m.set_resampling_algorithm(RESAMPLING_ALGORITHMS["bilinear"])
    if width is not None: m.width = width
    if height is not None: m.height = height
    return m


# ---------------------------------------------------------------- the paper's measured maps (data/panels.npz)
def val(key):
    """Calibrated values of a panel (see data/panels.json for units); e.g. val('f2A_6'), val('f3C')."""
    return PANELS["v_" + key].astype(float)


def pos(key):
    """Colour-map position p in [0, 1] of a panel (an exact palette coordinate, also for panels without values)."""
    return PANELS["p_" + key].astype(float)


def seq_keys(name):
    n = sum(1 for k in PMETA if k.startswith(name + "_"))
    return [f"{name}_{i}" for i in range(n)]


# label boxes of the paper's panels (fractions u0, v0, u1, v1 of the panel): blacked out, so our own labels can sit there
BLANK = {"f1C": [(0.60, 0.80, 1.0, 1.0), (0.0, 0.77, 0.50, 1.0)], "f2A": [(0.60, 0.79, 1.0, 1.0)],
         "f4A": [(0.62, 0.80, 1.0, 1.0)], "f4B": [(0.62, 0.80, 1.0, 1.0)]}


def blank_mask(name, shape, feather=3.0):
    """1 where the panel's own text / scale bar was (feathered), on an array of `shape`."""
    m = np.zeros(shape)
    H, Wd = shape
    for u0, v0, u1, v1 in BLANK.get(name.split("_")[0], []):
        m[int(v0 * H):int(v1 * H) + 1, int(u0 * Wd):int(u1 * Wd) + 1] = 1
    return np.clip(ndi.gaussian_filter(m, feather), 0, 1) if feather else m


def field_frames(name, factor=4, sigma=1.2, q=0.99, gamma=2.2, crop=None):
    """A measured field sequence ('f1C', 'f2A', 'f4A', 'f4B') -> list of RGBA frames in the film's field palette, all with
    one common scale (the q-quantile of |E| over the whole sequence), so the oscillation reads as brightness changes.
    The paper's own labels and scale bars are blacked out (BLANK); draw ours there. crop=(v0, v1, u0, u1) fractions.
    f4A has no calibrated values: its signed colour position (p - 0.5) is used instead (exact palette swap)."""
    keys = seq_keys(name)
    arrs = [pos(k) - 0.5 for k in keys] if name == "f4A" else [val(k) for k in keys]
    arrs = [smooth_up(a, factor, sigma) for a in arrs]
    bm = blank_mask(name, arrs[0].shape, feather=3.0 * factor / 4)
    arrs = [a * (1 - bm) for a in arrs]
    if crop:
        H, Wd = arrs[0].shape; v0, v1, u0, u1 = crop
        arrs = [a[int(v0 * H):int(v1 * H), int(u0 * Wd):int(u1 * Wd)] for a in arrs]
    sc = np.quantile(np.abs(np.stack(arrs)), q)
    return [field_rgba(a / sc, gamma=gamma) for a in arrs]


def field_still(key, factor=4, sigma=1.2, q=0.99, gamma=2.2, scale=None):
    a = smooth_up(val(key), factor, sigma)
    a = a * (1 - blank_mask(key, a.shape, feather=3.0 * factor / 4))
    sc = scale or np.quantile(np.abs(a), q)
    return field_rgba(a / sc, gamma=gamma)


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


# ---------------------------------------------------------------- the flake's silhouette (from the absorption image, Fig 1D)
def flake_mask():
    """Bool array (280 x 281, the Fig 1D panel grid): the dark flake in the ordinary absorption image."""
    I = ndi.gaussian_filter(val("f1D"), 3.0)
    m = I < 0.45
    lab, n = ndi.label(m)
    big = lab == (np.argmax(ndi.sum(m, lab, range(1, n + 1))) + 1)
    big = ndi.binary_fill_holes(ndi.binary_opening(big, iterations=2))
    return big


def mask_outline(mask, width, center=ORIGIN, sigma=1.5, stroke=3, color=WHITE):
    """The outline of a bool mask, as a VMobject drawn over an image of the same grid that is `width` wide at `center`."""
    import contourpy
    sm = ndi.gaussian_filter(mask.astype(float), sigma)
    lines = contourpy.contour_generator(z=sm).lines(0.5)
    H, Wd = mask.shape
    s = width / Wd
    g = VGroup()
    for ln in lines:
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


# ---------------------------------------------------------------- 2D wave simulator (water ripple tank, in-plane ripples)
class WaveSim:
    """u_tt = c^2 lap(u) - gamma u_t + f on an (ny, nx) grid (leapfrog, dx = 1, sim time units), absorbing sponge at the
    edges, rigid walls where `wall` is True. `drive(sim, t)` may add a source array (returned) and/or set u directly."""

    def __init__(self, nx=480, ny=270, c=1.0, dt=0.5, sponge=28, gamma=0.0, wall=None, cmap=None):
        self.nx, self.ny, self.dt = nx, ny, dt
        self.c2 = np.full((ny, nx), c * c) if np.isscalar(c) else np.asarray(c, float) ** 2
        y, x = np.mgrid[0:ny, 0:nx]
        d = np.minimum.reduce([x, nx - 1 - x, y, ny - 1 - y]).astype(float)
        self.damp = gamma + 0.35 * np.clip(1 - d / sponge, 0, 1) ** 2
        self.wall = np.zeros((ny, nx), bool) if wall is None else wall
        self.u = np.zeros((ny, nx)); self.up = np.zeros((ny, nx)); self.t = 0.0
        self.drive = None

    def lap(self, u):
        p = np.pad(u, 1, mode="edge")                  # no wrap-around: the tank has walls, not periodic edges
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


def plane_source(x0=34, amp=1.0, lam=30.0, c=1.0, ramp=60.0, width=2.5, nx=480):
    """Drive for a ripple tank: a smooth vibrating bar (a Gaussian band of forcing around column x0, just inside the
    absorbing border) making clean plane waves to the right."""
    w = 2 * np.pi * c / lam
    band = np.exp(-0.5 * ((np.arange(nx) - x0) / width) ** 2)[None, :]
    gain = amp * 2 * w * c / (np.sqrt(2 * np.pi) * width)       # roughly unit-amplitude waves

    def drive(sim, t):
        return gain * np.sin(w * t) * min(1.0, t / ramp) * band
    return drive


def water_rgba(sim, gain=26.0, spec=0.9, light=(-0.6, 0.8), wall_color=(26, 34, 40), up=2):
    """Ripple-tank look: crests focus light (bright lines, from -lap u), a soft specular sheen from the slope, on black.
    The shading is computed on the sim grid and only then upsampled (a Laplacian of a bilinear upsample leaves a fine
    vertical comb at every sim column). Returns RGBA at `up` x the grid resolution."""
    u = sim.u
    pu = np.pad(u, 1, mode="edge")
    lap = pu[:-2, 1:-1] + pu[2:, 1:-1] + pu[1:-1, :-2] + pu[1:-1, 2:] - 4 * u
    gy, gx = np.gradient(u)
    k = np.clip(-lap * gain, 0, 1) ** 0.8
    sp = np.clip((gx * light[0] - gy * light[1]) * 1.8, 0, 1) ** 1.5 * spec
    I = np.clip(0.07 + 0.9 * k + sp, 0, 1)
    if up != 1: I = np.clip(ndi.zoom(I, up, order=3), 0, 1)
    c = _rgb(WATER)
    rgb = c * np.clip(I / 0.7, 0, 1)[..., None] + (_WHITE - c) * np.clip((I - 0.7) / 0.3, 0, 1)[..., None] * 0.8
    out = np.zeros(I.shape + (4,), np.uint8)
    out[..., :3] = np.clip(rgb, 0, 255); out[..., 3] = 255
    if sim.wall.any():
        wl = ndi.zoom(sim.wall.astype(float), up, order=1) > 0.5 if up != 1 else sim.wall
        out[wl, :3] = wall_color
        rim = wl & ~ndi.binary_erosion(wl, iterations=2)
        out[rim, :3] = (110, 140, 150)
    return out


def sim_field_rgba(sim, scale=1.0, up=2, alpha="solid", extra=None):
    """A simulation's u (plus an optional `extra` array on the same grid) in the film's field palette."""
    u = sim.u if extra is None else sim.u + extra
    if up != 1: u = ndi.zoom(u, up, order=1)
    return field_rgba(u / scale, alpha=alpha)


class SimImage(ImageMobject):
    """Shows a WaveSim on the global clock: sim time = rate x (scene time - t_start) (rate may be a ValueTracker for
    speed changes; then sim time accumulates rate x frame time). render(sim) -> RGBA. Call .track(scene)."""

    def __init__(self, sim, render, width, t_start, rate=40.0, prerun=0.0):
        self.sim, self.render, self.t_start, self.rate = sim, render, t_start, rate
        if prerun > 0: sim.run_to(prerun)
        self.t_off = sim.t
        self._last = None
        super().__init__(render(sim))
        self.set_resampling_algorithm(RESAMPLING_ALGORITHMS["bilinear"])
        self.width = width

    def update_to(self, t):
        if isinstance(self.rate, ValueTracker):
            if self._last is None: self._last = t
            self.target = getattr(self, "target", self.t_off) + max(0.0, t - self._last) * self.rate.get_value()
            self._last = t
            tgt = self.target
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


def ripple_tank(nx=480, ny=270, lam=30.0, obstacle=True, scale=0.62, offset=(0.06, 0.0)):
    """The school ripple tank: plane waves from the left meet the flake-shaped obstacle (the real flake's outline).
    scale: obstacle height as a fraction of the tank height; offset: (dx, dy) of its centre as fractions of the size."""
    wall = None
    if obstacle:
        m = flake_mask()
        H = int(ny * scale); Wd = int(m.shape[1] * H / m.shape[0])
        small = resample_mask(m, (H, Wd))
        wall = np.zeros((ny, nx), bool)
        cy, cx = int(ny / 2 + offset[1] * ny), int(nx / 2 + offset[0] * nx)
        wall[cy - H // 2:cy - H // 2 + H, cx - Wd // 2:cx - Wd // 2 + Wd] = small
    sim = WaveSim(nx, ny, c=1.0, dt=0.5, wall=wall)
    sim.drive = plane_source(lam=lam, nx=nx, amp=0.6)
    return sim


def edge_ripples(nx=400, ny=300, lam=26.0, scale=0.62, t_in=(0.55, 1.1), cycles=7.0, t_peak=None, n_in=1.6, absorb=0.004):
    """The microscope's sample plane, seen from above (illustration of the paper's Fig 2 physics). The pulse arrives
    everywhere at once (normal incidence), so the plane is driven by D(x, y, t) = Re[T e^{-i w t}] g(t), with transmission
    T = 1 outside the flake and a e^{i phi} inside (weaker and later, t_in = (a, phi)). The in-plane scattered field v obeys
    v_tt = c^2 lap v + c^2 lap D (sources only where D bends, i.e. at the edges), with a slower speed (index n_in) and some
    absorption inside the flake. Total field = D + v. Returns (sim, D_fn) where D_fn(t) gives D on the grid."""
    m = flake_mask()
    H = int(ny * scale); Wd = int(m.shape[1] * H / m.shape[0])
    small = resample_mask(m, (H, Wd))
    inside = np.zeros((ny, nx), bool)
    cy, cx = ny // 2, nx // 2
    inside[cy - H // 2:cy - H // 2 + H, cx - Wd // 2:cx - Wd // 2 + Wd] = small
    soft = ndi.gaussian_filter(inside.astype(float), 1.2)
    a, ph = t_in
    Tc = (1 - soft) + soft * a * np.exp(1j * ph)
    c = 1.0
    w = 2 * np.pi * c / lam
    sigma_t = cycles * (2 * np.pi / w) / 2.355                 # FWHM = `cycles` optical cycles
    t_pk = t_peak if t_peak is not None else 3.2 * sigma_t
    pT = np.pad(Tc, 1, mode="edge")
    lapT = pT[:-2, 1:-1] + pT[2:, 1:-1] + pT[1:-1, :-2] + pT[1:-1, 2:] - 4 * Tc
    cmap = np.where(inside, c / n_in, c)
    sim = WaveSim(nx, ny, c=ndi.gaussian_filter(cmap, 1.0), dt=0.4, sponge=24, gamma=0.0)
    sim.damp = sim.damp + absorb * soft
    g = lambda t: np.exp(-0.5 * ((t - t_pk) / sigma_t) ** 2)

    def D_fn(t):
        return np.real(Tc * np.exp(-1j * w * t)) * g(t)

    def drive(s, t):
        return (c * c) * np.real(lapT * np.exp(-1j * w * t)) * g(t)
    sim.drive = drive
    sim.inside, sim.w, sim.t_peak, sim.sigma_t, sim.D = inside, w, t_pk, sigma_t, D_fn
    return sim


# ---------------------------------------------------------------- waves as curves (for B1-B3)
def wave_path(axes, f, x_range, color, width=4, n=400):
    xs = np.linspace(*x_range, n)
    return VMobject().set_points_smoothly([axes.c2p(x, f(x)) for x in xs]).set_stroke(color, width)


def signed_fill(axes, f, x_range, n=300, opacity=0.35):
    """Lobes of f filled blue where f > 0 and orange where f < 0 (field sign), down to the axis."""
    xs = np.linspace(*x_range, n); ys = np.array([f(x) for x in xs])
    g = VGroup()
    s = np.sign(ys); start = 0
    for i in range(1, n + 1):
        if i == n or s[i] != s[start]:
            seg = range(start, i)
            if len(seg) > 1 and s[start] != 0:
                pts = [axes.c2p(xs[k], ys[k]) for k in seg]
                poly = Polygon(axes.c2p(xs[seg[0]], 0), *pts, axes.c2p(xs[seg[-1]], 0))
                poly.set_stroke(width=0).set_fill(FPOS if s[start] > 0 else FNEG, opacity)
                g.add(poly)
            start = i
    return g


def packet(start, end, color, lam=0.35, sigma=0.5, amp=0.22, center=0.5, n=220, width=3.5):
    """A light pulse drawn as a wave packet along the segment start -> end: a sinusoid of wavelength `lam` (scene units)
    under a Gaussian envelope of width `sigma`, centred at fraction `center` of the segment."""
    start, end = np.array(start, float), np.array(end, float)
    d = end - start; L = np.linalg.norm(d); u = d / L; nrm = np.array([-u[1], u[0], 0])
    xs = np.linspace(-3 * sigma, 3 * sigma, n)
    c0 = start + u * (center * L)
    pts = [c0 + u * x + nrm * amp * np.exp(-0.5 * (x / sigma) ** 2) * np.sin(2 * np.pi * x / lam) for x in xs]
    return VMobject().set_points_smoothly(pts).set_stroke(color, width)


# ---------------------------------------------------------------- optics glyphs (for the apparatus in Act B)
def lens(h=1.2, color="#BFE3FF", t=0.18, fill=0.18):
    """A biconvex lens, seen side-on (vertical)."""
    a = ArcBetweenPoints(UP * h / 2, DOWN * h / 2, angle=-PI / 3.2)
    b = ArcBetweenPoints(DOWN * h / 2, UP * h / 2, angle=-PI / 3.2)
    shape = VMobject().set_points(np.concatenate([a.points, b.points]))
    return shape.set_stroke(color, 2.2).set_fill(color, fill)


def objective(h=1.3, w=0.62, color="#C9CED6", tip=0.22):
    """A microscope objective (side view, pointing up): a barrel with two rings and a narrower tip."""
    body = RoundedRectangle(corner_radius=0.06, width=w, height=h * 0.72).set_stroke(color, 2.2).set_fill("#1A1D22", 1)
    nose = Polygon(body.get_corner(UL), body.get_corner(UR), body.get_top() + RIGHT * w * 0.22 + UP * tip,
                   body.get_top() + LEFT * w * 0.22 + UP * tip).set_stroke(color, 2.2).set_fill("#1A1D22", 1)
    rings = VGroup(*[Line(body.get_left() + UP * dy, body.get_right() + UP * dy).set_stroke(SAMP, 2.4, 0.9)
                     for dy in (h * 0.12, h * 0.05)])
    return VGroup(body, nose, rings)


def mirror(L=0.8, angle=PI / 4, color="#DDE6EE"):
    m = Line(LEFT * L / 2, RIGHT * L / 2).set_stroke(color, 5).rotate(angle)
    back = Line(LEFT * L / 2, RIGHT * L / 2).set_stroke("#5A6370", 9).rotate(angle).shift(rotate_vector(DOWN * 0.05, angle))
    return VGroup(back, m)


def polarizer(h=1.0, color="#C9CED6"):
    """A wire-grid polarizer / beam splitter (thin plate with fine lines), drawn as a slab."""
    plate = Rectangle(width=0.12, height=h).set_stroke(color, 2).set_fill("#20242A", 1)
    wires = VGroup(*[Line(plate.get_top() + DOWN * (h * (k + 0.5) / 9) + LEFT * 0.06,
                          plate.get_top() + DOWN * (h * (k + 0.5) / 9) + RIGHT * 0.06).set_stroke(color, 1.2, 0.8) for k in range(9)])
    return VGroup(plate, wires)


def crystal_slab(w=1.6, h=0.16, color=GREEN):
    """The thin nonlinear crystal (BBO, 5 um) in the image plane, as a glowing slab."""
    slab = Rectangle(width=w, height=h).set_stroke(color, 2).set_fill(color, 0.18)
    hexes = VGroup(*[RegularPolygon(6, radius=h * 0.32).set_stroke(color, 1.2, 0.6).move_to(slab.get_center() + RIGHT * x)
                     for x in np.linspace(-w * 0.38, w * 0.38, 5)])
    return VGroup(slab, hexes)


def camera_icon(w=1.1, color="#C9CED6"):
    body = RoundedRectangle(corner_radius=0.08, width=w, height=w * 0.62).set_stroke(color, 2.4).set_fill("#15181D", 1)
    sensor = Rectangle(width=w * 0.06, height=w * 0.38).set_stroke(width=0).set_fill(INTEN, 0.9).move_to(body.get_left() + RIGHT * w * 0.12)
    lensc = Circle(radius=w * 0.16).set_stroke(color, 2).move_to(body.get_center() + RIGHT * w * 0.1)
    return VGroup(body, sensor, lensc)


def laser_box(w=1.4, color="#C9CED6"):
    body = RoundedRectangle(corner_radius=0.08, width=w, height=w * 0.42).set_stroke(color, 2.4).set_fill("#15181D", 1)
    ap = Circle(radius=0.05).set_stroke(width=0).set_fill(IMG, 1).move_to(body.get_right() + LEFT * 0.08)
    return VGroup(body, ap)


def delay_stage(L=1.2, color="#C9CED6"):
    """Two mirrors on a sliding carriage (a retro-reflector) above a rail; .carriage moves along the rail."""
    rail = Line(LEFT * L / 2, RIGHT * L / 2).set_stroke(DIM, 3)
    car = VGroup(Rectangle(width=0.5, height=0.14).set_stroke(color, 2).set_fill("#20242A", 1),
                 mirror(0.36, PI / 4).shift(LEFT * 0.14 + UP * 0.22), mirror(0.36, -PI / 4).shift(RIGHT * 0.14 + UP * 0.22))
    car.shift(UP * 0.1)
    g = VGroup(rail, car); g.rail, g.carriage = rail, car
    return g


def flake_glyph(h=0.5, color="#8A8F98"):
    """The flake as a small filled silhouette (from the real outline)."""
    o = mask_outline(flake_mask(), width=h * 281 / 280, sigma=2.0, stroke=1.5, color=color)
    for p in o: p.set_fill(color, 0.85)
    return o


# ---------------------------------------------------------------- more data helpers
def trace_f1B():
    """The measured pulse of Fig 1B (spatially integrated field): dict with mid_t/mid_E (the carrier, -10..10 fs, ~6 cycles)
    and env_t/env_A (the envelope from the dense outer axes, -500..500 fs). Field in a.u. (max ~0.026)."""
    d = json.loads((DATA / "trace_f1B.json").read_text())
    return {k: np.array(v) for k, v in d.items() if k != "note"}


def contour_lines(arr, level, width, center=ORIGIN, sigma=1.0, stroke=2.5, color=WHITE, min_pts=12):
    """Contour lines of a 2D array at `level`, as VMobjects over an image of that array `width` wide at `center`
    (e.g. the zero-field lines of a measured frame: contour_lines(val('f2A_0'), 0.0, width=img.width, center=img.get_center()))."""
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


# scale of each measured panel grid (array pixels per micrometre; from the panels' own scale bars)
PX_PER_UM = {"f1C": 5.33, "f2A": 5.2, "f1D": 10.2, "f1E": 10.2, "f1F": 10.2, "f3A": 10.0, "f3B": 10.0, "f3C": 10.0,
             "f3D": 10.0, "f3E": 10.0, "f3F": 10.0, "f3G": 23.0, "f3H": 23.0, "f3I": 23.0, "f4A": 8.75, "f4B": 8.75}
