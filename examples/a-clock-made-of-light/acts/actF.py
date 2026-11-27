"""Act F - "check" (397.21-524.97 s). The film's mathematical set piece.
Same arrows, two orders of operation, two answers; then the honest scope (one example, one cone).
Mostly flat plates (arrows, spiral, towers) after a short 3D opening on one blue cone.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kit import *
import lumen
from lumen import Camera

ASP = 1920 / 850
W0 = FRAME_W                                   # flat-plate overview width (world = Manim band coords)
CTR0 = (0.0, float(BAND_CENTER[1]))            # flat-plate overview centre

# ---------------------------------------------------------------- cue times (global seconds)
F1_INF, F1_EX = W("F1", "infinity"), W("F1", "example")
F2_PAIR, F2_APP, F2_DIS, F2_ARR = W("F2", "pair"), W("F2", "appears"), W("F2", "disappears"), W("F2", "arrow")
F3_WAVE, F3_ARR = W("F3", "wavelength"), W("F3", "arrow")
F4_SHORT, F4_TURN, F4_STR, F4_AUTH = W("F4", "shorter"), W("F4", "turned"), W("F4", "strength"), W("F4", "author")
F5_TIP, F5_SPIR, F5_PT, F5_FIN, F5_EX, F5_VAL = (W("F5", "tip"), W("F5", "spiral"), W("F5", "point"),
                                                 W("F5", "finite"), W("F5", "exact"), W("F5", "value"))
F6_DIFF, F6_WEAK, F6_HARD = W("F6", "different"), W("F6", "weak"), W("F6", "hardly")
F7_STR, F7_CORR, F7_ADDS = W("F7", "straightens"), W("F7", "corrections"), W("F7", "adds")
F8_FIRST, F8_SAME, F8_HOW, F8_HALF, F8_NEV = (W("F8", "first"), W("F8", "same"), W("F8", "however"),
                                              W("F8", "half"), W("F8", "never"))
F9_ORD, F9_BAR, F9_SHORT = W("F9", "order"), W("F9", "barely"), W("F9", "short")
F10_UNT, F10_RED, F10_MET = W("F10", "untouched"), W("F10", "redone"), W("F10", "method")

# ---------------------------------------------------------------- the graviton-pair arrows (paper eq. 4.33-4.34)
S_BASE = 1.6                                    # s = A / (4 G hbar); step angle 2/s = 1.25 rad
SPSCALE = 2.6                                   # world units per unit arrow (length of arrow 1)
A0 = np.array([0.0, 2.30])                      # tail of arrow 1 in band coords (spiral winds down from here)
N_ROW = 6                                       # arrows shown singly in the row


def chain(s, K=4000):
    """Term k = exp(-2ik/s)/k^2 and the tip-to-tail vertices (cumulative sum), starting at 0."""
    k = np.arange(1, K + 1)
    terms = np.exp(-2j * k / s) / k ** 2
    verts = np.concatenate([[0.0 + 0j], np.cumsum(terms)])
    return terms, verts


def row_base(i):
    """Tail of the i-th row arrow (i = 1..N_ROW) while it stands apart in a row (band coords)."""
    return np.array([-5.3 + (i - 1) * 2.04, 1.25])


def arrow_vec(i, s):
    """World vector of arrow i (length SPSCALE/i^2, turned by i steps of the angle 2/s)."""
    L = SPSCALE / i ** 2
    ang = -2.0 * i / s
    return L * np.array([np.cos(ang), np.sin(ang)])


# ---------------------------------------------------------------- flat-plate glow helpers (constant on-screen stroke)
def farrow(st, a, b, color, wcam, pw=4.5, head_px=13.0, inten=2.7, alpha=1.0):
    """A glowing arrow a->b in band coords, drawn in pixels so it keeps its on-screen thickness through a zoom."""
    a = np.asarray(a, float); b = np.asarray(b, float)
    if a.shape[-1] == 2: a = np.append(a, 0.0)
    if b.shape[-1] == 2: b = np.append(b, 0.0)
    d = b - a; L = np.linalg.norm(d)
    if L < 1e-7 or alpha <= 0.002: return
    u = d / L; nrm = np.array([-u[1], u[0], 0.0])
    hl = head_px * wcam / 1920.0; hw = hl * 0.58
    st.strands(np.stack([a, b - u * hl * 0.55]), color, width=pw, intensity=inten * alpha, world=False)
    st.strands(np.stack([b - u * hl + nrm * hw, b, b - u * hl - nrm * hw]), color, width=pw * 0.95, intensity=inten * alpha, world=False)


def draw_spiral(st, verts2, wcam, color=GHOST, pw=2.8, base=2.3, alpha=1.0):
    """The tip-to-tail polyline, strokes in pixels, each vertex faded out once its step falls below ~1 px (so the
    ever-smaller inner coils do not burn an additive white blob over the gold point)."""
    if alpha <= 0.002: return
    seg = np.linalg.norm(np.diff(verts2, axis=0), axis=1)
    segpx = seg * 1920.0 / wcam
    vis = np.clip((segpx - 1.6) / 2.4, 0.0, 1.0)         # fade the innermost coils so they don't burn a white core
    vv = np.ones(len(verts2))
    vv[:-1] = vis
    vv[-1] = vis[-1]
    P = P3(verts2[:, 0], verts2[:, 1])
    st.strands(P, color, width=pw, intensity=base * vv * alpha, world=False)


def pt3(x, y):
    return np.array([float(x), float(y), 0.0])


def vseg(st, p, q, color, pw, inten, alpha=1.0):
    """A straight glowing segment between two band points (pixel width, constant on screen)."""
    if alpha <= 0.002: return
    st.strands(np.stack([pt3(p[0], p[1]), pt3(q[0], q[1])]), color, width=pw, intensity=inten * alpha, world=False)


def gpoint(st, p, color, px=5.5, inten=5.5, alpha=1.0):
    if alpha <= 0.002: return
    p = np.asarray(p, float)
    if p.shape[-1] == 2: p = np.append(p, 0.0)
    st.points(p[None], color, size=px, intensity=inten * alpha, world=False)


# ================================================================ F1-F3  the single blue cone + graviton loop
CONE_APEX = np.array([0.0, 0.0, -1.5])
CONE_R = 2.75
PHI0 = 0.0                                      # loop sits on the near generator (kept facing the camera)
S_LO, S_HI = 0.40, 0.84                         # the two points on the wall (radius fractions)


def cam_cone(t):
    az = 36.0 + 3.2 * (t - F1_EX)
    el = 16.0 + 2.0 * ramp(t, F1_EX, F2_PAIR)
    return orbit(az, el, 13.0, target=(0, 0, -0.15), fov=30.0)


def _cone_point(rad, phi):
    return np.array([rad * np.cos(phi), rad * np.sin(phi), CONE_APEX[2] + rad])


def draw_cone(t, st, a=1.0):
    """A single BLUE future light cone, woven from its generators, with the graviton pair looping on its near wall."""
    if a <= 0.002: return
    dust(st, a=0.8 * a)
    sheet_a = a * (1.0 - 0.32 * ramp(t, F2_APP - 0.3, F2_DIS))    # dim the cone a little so the orange pair pops
    G = cone_grid(CONE_APEX, 0.06 * CONE_R, CONE_R, sign=1, nphi=120, nr=30)
    st.sheet(G, WALL_LO, intensity=sheet_a, grid=(96, 0), lw=(0.5, 0.5), line=0.75, fill=0.012, rim=0.22, back=0.5, wrap_u=True)
    r1 = CONE_R
    st.strands(ring_pts(CONE_APEX + [0, 0, r1], r1, 200), "#FFFFFF", width=0.012, intensity=1.6 * a, world=True)
    st.points(CONE_APEX[None], "#CFE8FF", size=0.05, intensity=3.0 * a, world=True)

    # the camera azimuth drives which generator faces us, so the loop stays on the near wall
    eye = cam_cone(t).eye
    phi = np.arctan2(eye[1], eye[0])
    pts_a = ramp(t, F2_PAIR - 0.1, F2_PAIR + 0.5)                 # the two points light on «pair», before the lines
    if pts_a > 0.002:
        st.points(_cone_point(S_LO * CONE_R, phi)[None], WAVE, size=0.052, intensity=4.2 * a * pts_a, world=True)
        st.points(_cone_point(S_HI * CONE_R, phi)[None], WAVE, size=0.052, intensity=4.2 * a * pts_a, world=True)
    grow = ramp(t, F2_PAIR + 1.1, F2_DIS)                   # the lines spring out just after the two points light
    if grow <= 0.002: return
    kk = 1.0 + 3.0 * ramp(t, F3_WAVE, S1("F3") - 0.4)       # wavelength count 1 -> 4 through F3
    bow = ramp(t, F2_PAIR + 1.1, F2_DIS - 0.3)
    tau = np.linspace(0.0, grow, 80)
    rad = S_LO * CONE_R + tau * (S_HI - S_LO) * CONE_R
    env = np.sin(np.pi * np.clip(tau, 0, 1)) ** 0.5
    for sgn in (+1, -1):
        dphi = sgn * (0.34 * bow * np.sin(np.pi * tau) + 0.055 * np.sin(np.pi * tau) * np.sin(kk * np.pi * tau))
        ang = phi + dphi
        P = np.stack([rad * np.cos(ang), rad * np.sin(ang), CONE_APEX[2] + rad], -1)
        st.strands(P, WAVE, width=0.019, intensity=2.6 * a * (0.3 + 0.7 * env), world=True)


def cone_loop_centre(t):
    phi = np.arctan2(cam_cone(t).eye[1], cam_cone(t).eye[0])
    return _cone_point(0.5 * (S_LO + S_HI) * CONE_R, phi) + np.array([0, 0, 0.1])


# ================================================================ F4-F5  the row -> spiral -> deep zoom
def theta_spiral(t):
    """The step angle on the spiral plate. Baseline 2/S_BASE; the knob opens it on F4 'strength' and sweeps it on F5."""
    th = 2.0 / S_BASE
    th += 0.62 * (ramp(t, F4_STR, F4_STR + 1.2) - ramp(t, F4_STR + 1.4, F5_TIP))      # 'strength' demo, returns
    th += 0.45 * np.sin(np.pi * ramp(t, F5_EX - 1.6, F5_VAL + 0.5)) * (-1.0)          # 'exact' reshape sweep, closes again
    return th


def zoom_spiral(t):
    """Geometric zoom into the spiral's centre: deepest on 'point', then back only part way so the nested loops (not a
    bare 'L') carry 'finite', the exact value and the knob reshape."""
    Z = 240.0
    e = ramp(t, F5_SPIR - 2.4, F5_PT) - 0.58 * ramp(t, F5_PT + 0.3, F5_FIN + 0.2)
    e = float(np.clip(e, 0.0, 1.0))
    return W0 * Z ** (-e), e


def cam_spiral(t):
    s = 2.0 / theta_spiral(t)
    _, verts = chain(s, 1600)
    C = A0 + SPSCALE * np.array([verts[-1].real, verts[-1].imag])
    w, e = zoom_spiral(t)
    settle = ramp(t, F5_PT + 0.4, F5_FIN + 0.3)              # as we settle to the hold, slide the spiral to the left
    cx = C[0] - (C[0] - CTR0[0]) * (1 - e) * w / W0 + 2.4 * settle * w / W0
    cy = C[1] - (C[1] - CTR0[1]) * (1 - e) * w / W0
    return Camera.flat(w, w / ASP, (cx, cy))


def draw_spiral_plate(t, st):
    s = 2.0 / theta_spiral(t)
    terms, verts = chain(s, 4000)
    w, e = zoom_spiral(t)
    Vw = A0[None] + SPSCALE * np.stack([verts.real, verts.imag], -1)    # (K+1, 2) band coords
    C = Vw[-1]
    m = ramp(t, F5_TIP, 445.6)                                          # row -> tip-to-tail morph (done before the deep zoom)

    # the full spiral (fades in as the arrows curl together); carries the deep zoom
    draw_spiral(st, Vw, w, color=GHOST, pw=2.8, base=2.3, alpha=ramp(t, F5_TIP + 0.5, 446.0))

    # the N_ROW big arrows, each sliding from its place in the row to its link in the chain
    head_a = 1.0 - ramp(t, F5_SPIR - 0.2, F5_SPIR + 0.9)               # arrowheads fade once the spiral has formed
    if head_a > 0.01:
        for i in range(1, N_ROW + 1):
            tail = lerp(row_base(i), Vw[i - 1], m)
            tip = tail + arrow_vec(i, s)
            farrow(st, tail, tip, GHOST, w, pw=4.6, inten=2.6, alpha=head_a)

    # F4 inset: arrows 2-5 at EQUAL display length (so their directions read) turning by one more step each, with arcs
    inset_a = ramp(t, F4_TURN - 0.3, F4_TURN + 0.5) - ramp(t, F5_TIP - 1.6, F5_TIP - 0.9)
    if inset_a > 0.01:
        O = np.array([-1.2, -1.05]); L = 0.86; step = 2.0 / S_BASE
        ang = 0.95 - step * np.arange(5)
        dirs = L * np.stack([np.cos(ang), np.sin(ang)], -1)
        pts = np.concatenate([[O], O + np.cumsum(dirs, 0)], 0)
        for k in range(5):
            farrow(st, pts[k], pts[k + 1], GHOST, w, pw=4.2, head_px=11.0, inten=2.5, alpha=inset_a)
        for k in range(1, 5):                                          # a small arc at each vertex = the equal step angle
            ta = np.linspace(ang[k - 1], ang[k], 16)
            arc = pts[k][None] + 0.27 * np.stack([np.cos(ta), np.sin(ta)], -1)
            st.strands(P3(arc[:, 0], arc[:, 1]), "#FFFFFF", width=2.4, intensity=1.8 * inset_a, world=False)

    # the gold point the spiral closes on (fully in by 'point', lower intensity so it reads gold, not white)
    gpoint(st, C, RIM, px=9.0, inten=2.6, alpha=ramp(t, F5_PT - 0.9, F5_PT - 0.1))
    ring_a = ramp(t, F5_PT - 0.1, F5_PT + 0.25) - ramp(t, F5_PT + 0.45, F5_PT + 1.0)   # a brief ring marks the landing
    if ring_a > 0.01:
        rw = (16.0 + 62.0 * ramp(t, F5_PT - 0.1, F5_PT + 0.6)) * w / 1920.0
        st.strands(ring_pts([C[0], C[1], 0.0], rw, 64), RIM, width=3.0, intensity=3.2 * ring_a, world=False)


# ================================================================ F6-F8  the other order: straighten, then add
THETA_WEAK = np.radians(4.0)                    # weak-gravity step: 4 deg per pattern number
TOW_TOP = 3.45                                  # top of the towers (band y)
TOWSCALE = 1.2                                  # length of the first tower piece
CRIMX, STRX = 0.1, -3.9                         # x of the crimson / straightened towers
PATTERN_NUMS = np.array([1, 2, 3, 4, 5, 10, 20, 50, 100, 200, 500, 1000])   # one dial per pattern, with jumps
N_SHOW = len(PATTERN_NUMS)                      # dials in the F6 / F9 rows
PATTERN_LBL = ["1", "2", "3", "4", "5", "10", "20", "50", "100", "200", "500", "1000"]
_HARM = np.concatenate([[0.0], np.cumsum(1.0 / np.arange(1, 40))])          # partial harmonic sums H_k
_HARM2 = np.concatenate([[0.0], np.cumsum(1.0 / np.arange(1, 40) ** 2)])     # partial sums of 1/k^2


def _folded(ang):
    """Distance (rad, 0..pi) of a hand from upright."""
    return abs(((ang + np.pi) % TAU) - np.pi)


def _is_far(P):
    """A short-wavelength dial: its TRUE turning (not mod 360) is at least 60 deg, even if its hand lands near upright."""
    return THETA_WEAK * P >= np.radians(60.0)


def _turns_lbl(P):
    """The total angle the hand has actually turned (so a near-upright hand reads as a huge turning, e.g. 4000 deg)."""
    deg = int(round(np.degrees(THETA_WEAK * P)))
    return f"{deg}" + r"$^\circ$"


def theta_other(t):
    """Strong (continuing F5) until 'weak', then turned down to THETA_WEAK (treating gravity as weak)."""
    return 2.0 / S_BASE + (THETA_WEAK - 2.0 / S_BASE) * ramp(t, F6_WEAK, F6_WEAK + 2.6)


def pull_e(t):
    return ramp(t, F8_HOW, S1("F8") - 0.3)


def other_w(t):
    return W0 * (1.0 + 1.5 * pull_e(t))


def Nincl(t):
    """'patterns included': the first pieces stack up through F8's first sentence, then the counter races on the pull-back."""
    build = ramp(t, F7_ADDS, F8_HOW - 0.3)
    return float(np.exp(1.1 + 1.9 * build + 13.0 * pull_e(t)))


def harm_len(t):
    """Height of the crimson (first-correction) tower: TOWSCALE * H_N, N = patterns included."""
    return TOWSCALE * (np.log(max(Nincl(t), 1.0001)) + 0.5772)


def cam_other(t):
    """Overview for F6/F7; pulls back on F8, anchored on the crimson tower's top so it keeps running off frame."""
    w = other_w(t)
    P = np.array([CRIMX, TOW_TOP])
    cx = P[0] - (P[0] - CTR0[0]) * w / W0
    cy = P[1] - (P[1] - CTR0[1]) * w / W0
    return Camera.flat(w, w / ASP, (cx, cy))


def _dial(st, c, turn, wcam, r_px=49.0, hi=False, under=0.0):
    """A dial centred at c: ring, a WHITE zero tick at the top, a hand turned clockwise by `turn` from upright (rotating
    about the centre) with a bright tip dot, and an optional CRIMSON underline (`under` = its alpha)."""
    r = r_px * wcam / 1920.0
    col = CRIMSON if hi else GHOST
    st.strands(ring_pts([c[0], c[1], 0.0], r, 48), DIM, width=2.4, intensity=0.95, world=False)
    st.strands(np.stack([pt3(c[0], c[1] + r * 0.72), pt3(c[0], c[1] + r * 1.08)]), "#FFFFFF", width=2.6, intensity=1.3, world=False)
    ang = np.pi / 2 - turn
    tip = np.array([c[0] + 0.82 * r * np.cos(ang), c[1] + 0.82 * r * np.sin(ang)])
    st.strands(np.stack([pt3(c[0], c[1]), pt3(tip[0], tip[1])]), col, width=4.6, intensity=2.6, world=False)
    st.points(np.append(tip, 0.0)[None], col, size=5.5, intensity=4.6, world=False)
    if under > 0.01:
        vseg(st, (c[0] - r * 1.05, c[1] - r * 1.45), (c[0] + r * 1.05, c[1] - r * 1.45), CRIMSON, 4.5, 2.2 * under)


def draw_other_plate(t, st):
    th = theta_other(t)
    wsc = other_w(t)                               # scalar camera width (matches cam_other) for pixel-constant heads

    # ---- F6: a row of N_SHOW equal-length dials showing the true turning angle k*theta
    row_a = 1.0 - ramp(t, F7_STR - 0.4, F7_STR + 0.6)
    if row_a > 0.01:
        xs = np.linspace(-6.0, 6.0, N_SHOW)
        wob = 0.12 * (1.0 - ramp(t, F6_WEAK - 0.3, F6_WEAK + 0.4))   # a gentle idle wobble so no hand is frozen pre-knob
        und_a = ramp(t, F6_HARD - 0.2, F6_HARD + 0.4)               # the "still turned" underlines land on «hardly»
        for i, P in enumerate(PATTERN_NUMS):
            turn = th * P + wob * np.sin(1.4 * t + i * 0.8)         # hand = pattern x step (mod 2pi handles the wrap)
            far = _is_far(P)                                        # marked by the TRUE turning, so 100 and 1000 count too
            _dial(st, (xs[i], 0.9), turn, wsc, hi=far, under=und_a if far else 0.0)

    # ---- F7: one representative arrow, straightened + two corrections, each leg arriving on its own word
    demo_a = ramp(t, F7_STR - 0.2, F7_STR + 0.4) - ramp(t, F7_ADDS + 0.3, F7_ADDS + 1.3)
    if demo_a > 0.01:
        phi, L = 0.55, 3.4
        o = np.array([-1.7, 0.95])
        straight = o + np.array([L, 0.0])
        first = straight + np.array([0.0, -L * phi])
        second = first + np.array([-L * phi * phi / 2.0, 0.0])
        turned_tip = o + L * np.array([np.cos(-phi), np.sin(-phi)])
        vseg(st, o, turned_tip, DIM, 2.4, 1.0 * demo_a)                                            # the true turned arrow
        farrow(st, o, straight, GHOST, wsc, pw=6.0, inten=2.7, alpha=demo_a * ramp(t, F7_STR, F7_STR + 0.5))
        farrow(st, straight, first, "#FFFFFF", wsc, pw=4.6, inten=2.5, alpha=demo_a * ramp(t, F7_STR + 1.9, F7_STR + 2.5))
        farrow(st, first, second, "#FFFFFF", wsc, pw=3.6, inten=2.1, alpha=demo_a * ramp(t, F7_CORR, F7_CORR + 0.6))

    # ---- F8: the two towers start stacking as the bins open, so nothing is static between F7 and F8
    tow_a = ramp(t, F7_ADDS, F7_ADDS + 1.0)
    if tow_a > 0.01:
        # crimson tower (first correction, 1 + 1/2 + 1/3 + ...): grows without bound and runs off the frame
        Lc = harm_len(t)
        top = np.array([CRIMX, TOW_TOP])
        vseg(st, top, (top[0], top[1] - Lc), CRIMSON, 7.5, 2.1 * tow_a)
        for k in range(1, len(_HARM)):                            # a tick at each piece boundary, only within the bar
            y = TOW_TOP - TOWSCALE * _HARM[k]
            if TOWSCALE * _HARM[k] > Lc + 0.02: break
            if (TOWSCALE / k) * 1920.0 / wsc < 7.0: break
            vseg(st, (CRIMX - 0.28, y), (CRIMX + 0.28, y), "#FFFFFF", 2.2, 1.5 * tow_a)
        # straightened tower (settles): 1 + 1/4 + 1/9 + ... -> pi^2/6, stops under the green line
        Ls = TOWSCALE * (np.pi ** 2 / 6.0) * ramp(t, F7_ADDS + 0.2, F8_SAME - 1.5)
        vseg(st, (STRX, TOW_TOP), (STRX, TOW_TOP - Ls), GHOST, 7.5, 2.0 * tow_a)
        for k in range(1, 6):
            y = TOW_TOP - TOWSCALE * _HARM2[k]
            if TOWSCALE * _HARM2[k] > Ls + 0.02: break
            vseg(st, (STRX - 0.26, y), (STRX + 0.26, y), "#FFFFFF", 2.2, 1.4 * tow_a)


def tower_counter(t):
    return int(Nincl(t))


# ================================================================ F9  split screen + dials
def draw_split_plate(t, st):
    tt = t - S0("F9")
    # LEFT: the closed spiral magnified on its limit so the NESTED coils fill the panel (as in the F5 zoom); the big outer
    # arms are cropped (start past them) and the crop edge is faded in, the GOLD limit point at the centre.
    _, verts = chain(2.0 / S_BASE, 6000)
    C = verts[-1]
    sc, kstart = 560.0, 13
    centre = np.array([-3.5, 0.85])
    w = (verts - C) * np.exp(1j * np.radians(5.0) * tt)        # rotate the coils ~5 deg/s so it is never frozen
    Vw = centre[None] + sc * np.stack([w.real, w.imag], -1)
    Vd = Vw[kstart:]
    a = ramp(t, S0("F9") - 0.2, S0("F9") + 0.9)                 # both orders appear as the line begins (no blank hold)
    seg = np.linalg.norm(np.diff(Vd, axis=0), axis=1)
    vis = np.clip((seg * 1920.0 / W0 - 1.6) / 2.4, 0.0, 1.0)
    vv = np.ones(len(Vd)); vv[:-1] = vis; vv[-1] = vis[-1]
    vv = vv * np.clip(np.arange(len(Vd)) / 8.0, 0.0, 1.0)       # fade the crop edge so no stray tail sticks out
    st.strands(P3(Vd[:, 0], Vd[:, 1]), GHOST, width=3.2, intensity=2.4 * vv * a, world=False)
    gpoint(st, centre, RIM, px=9.0, inten=2.6 * (1.0 + 0.15 * np.sin(TAU * tt / 2.0)) * a)   # the gold point breathes

    # RIGHT: the endless crimson tower (runs off the bottom of the band), a highlight flowing down = still growing
    top = np.array([3.4, 3.3])
    L = 7.4
    pulse = 1.0 + 0.12 * np.sin(TAU * tt / 2.2 + 1.0)
    vseg(st, top, (top[0], top[1] - L), CRIMSON, 7.0, 1.9 * pulse * a)
    yh = top[1] - (1.6 * tt) % (L + 0.4)
    vseg(st, (top[0], yh + 0.4), (top[0], yh - 0.4), "#FFFFFF", 5.0, 1.5 * a)
    yk = top[1]
    for k in range(1, 5):
        yk -= 0.5 / k
        vseg(st, (top[0] - 0.26, yk), (top[0] + 0.26, yk), "#FFFFFF", 2.2, 1.5 * a)


# ================================================================ F10  the cone again (half plate) + the Goroff-Sagnotti tray
def cam_cone_half(t):
    az = 40.0 + 3.0 * (t - F10_UNT)
    return orbit(az, 17.0, 12.6, target=(0, 0, -0.15), fov=30.0)


def draw_cone_half(t, st, a=1.0):
    if a <= 0.002: return
    dust(st, a=0.7 * a)
    G = cone_grid(CONE_APEX, 0.06 * CONE_R, CONE_R, sign=1, nphi=110, nr=28)
    st.sheet(G, WALL_LO, intensity=a, grid=(80, 0), lw=(0.5, 0.5), line=0.75, fill=0.012, rim=0.22, back=0.5, wrap_u=True)
    st.strands(ring_pts(CONE_APEX + [0, 0, CONE_R], CONE_R, 180), "#FFFFFF", width=0.012, intensity=1.5 * a, world=True)
    st.points(CONE_APEX[None], "#CFE8FF", size=0.05, intensity=2.6 * a, world=True)
    phi = np.arctan2(cam_cone_half(t).eye[1], cam_cone_half(t).eye[0])
    tau = np.linspace(0.0, 1.0, 70)
    rad = S_LO * CONE_R + tau * (S_HI - S_LO) * CONE_R
    env = np.sin(np.pi * tau) ** 0.5
    for sgn in (+1, -1):
        dphi = sgn * (0.34 * np.sin(np.pi * tau) + 0.055 * np.sin(np.pi * tau) * np.sin(np.pi * tau))
        ang = phi + dphi
        P = np.stack([rad * np.cos(ang), rad * np.sin(ang), CONE_APEX[2] + rad], -1)
        st.strands(P, WAVE, width=0.018, intensity=2.4 * a * (0.3 + 0.7 * env), world=True)


def half_centre(side):
    return BAND_CENTER + (LEFT if side == "L" else RIGHT) * FRAME_W / 4


# ================================================================ opening: the finite chain inside its ceiling (callback to E8)
_RNGF = np.random.default_rng(406)
_U1 = _RNGF.normal(size=40); _U1 /= np.linalg.norm(_U1)
_U2 = _RNGF.normal(size=40); _U2 /= np.linalg.norm(_U2)
_OPEN_V = np.concatenate([[0.0 + 0j], np.cumsum((_U1 * _U2) * np.exp(1j * _RNGF.uniform(0, TAU, 40)))])


def draw_open_plate(t, st):
    c = np.array([0.0, float(BAND_CENTER[1])])
    a = ramp(t, S0("F1") - 0.8, S0("F1") - 0.05) - ramp(t, F1_INF - 0.3, F1_INF + 0.6)   # up before the first word
    if a <= 0.002: return
    st.strands(ring_pts([c[0], c[1], 0.0], 2.35, 200), "#FFFFFF", width=6.0, intensity=2.6 * a, world=False)
    st.strands(ring_pts([c[0], c[1], 0.0], 2.7, 200), "#FFFFFF", width=2.4, intensity=0.9 * a, world=False)
    Vw = c[None] + 2.7 * np.stack([_OPEN_V.real, _OPEN_V.imag], -1)
    st.strands(P3(Vw[:, 0], Vw[:, 1]), GHOST, width=5.0, intensity=3.2 * a, world=False)
    gpoint(st, Vw[-1], GHOST, px=5.5, inten=5.0, alpha=a)


# ================================================================================================ the act
class ActF(ActScene):
    ACT = "F"

    def build(self):
        self.theta_other = theta_other            # for dial updaters
        # ---- F1: finite chain in its ceiling (callback), then the crimson infinity with a question mark
        openp = GLPlate(draw_open_plate, flat=True, width=FRAME_W, center=BAND_CENTER, **STAGE2D).track(self)
        self.add_plate(openp, 1.0, run_time=0.6)
        illus_tag = illus().to_corner(UR, buff=0.22)
        self.play(FadeIn(illus_tag), run_time=0.4)

        inf = inf_sign(190).move_to([-0.55, 0.95, 0])             # the key symbol: large and centred
        q = T(r"?", 120, color=INF).next_to(inf, RIGHT, buff=0.4)
        # the cone begins to form (dim) behind the question, so "how could an infinity arise" is never a bare glyph
        conep = plate3d(draw_cone, cam_cone, mblur=2).track(self)
        self.add(conep); self.bring_to_back(conep)
        tag = tag3d().to_corner(UR, buff=0.22)
        self.at(F1_INF - 0.25, FadeIn(inf, scale=0.6), FadeIn(q),
                openp.alpha_vt.animate.set_value(0.0), FadeOut(illus_tag),
                conep.alpha_vt.animate.set_value(0.5), FadeIn(tag), run_time=0.7)
        self.remove(openp)
        self.play(inf.animate.scale(1.08), rate_func=there_and_back, run_time=1.2)   # breaths so it is never static
        self.play(inf.animate.scale(1.06), q.animate.scale(1.06), rate_func=there_and_back, run_time=1.3)

        # ---- F1 'example' -> the cone comes up to full as the infinity moves aside
        inf_grp = VGroup(inf, q)
        self.at(F1_EX - 0.55, inf_grp.animate.scale(0.32).to_corner(UL, buff=0.3),
                conep.alpha_vt.animate.set_value(1.0), run_time=0.85)

        # ---- F2: the pair of gravitons; the total arrow we are after
        lab_pair = backed(T(r"a pair of gravitons", 38, color=WAVE), opacity=0.72)
        follow(lab_pair, conep, cone_loop_centre, UP * 0.65)
        self.at(F2_APP - 0.2, FadeIn(lab_pair), run_time=0.4)
        arr_q = VGroup(Arrow(ORIGIN, UP * 1.2, color=GHOST, buff=0, stroke_width=10,
                             max_tip_length_to_length_ratio=0.32).rotate(-0.5),
                       T(r"?", 52, color=GHOST)).arrange(RIGHT, buff=0.22).move_to([4.9, 0.6, 0])
        self.at(F2_ARR - 0.2, FadeIn(arr_q), run_time=0.5)

        # ---- F3: shorter and shorter wavelengths; each becomes one violet arrow in the F4 row
        patt = T(r"pattern 1", 36, color=WAVE).move_to([0, 3.15, 0])
        note_wl = T(r"shorter and shorter wavelength", 34, color=WHITE).next_to(patt, DOWN, buff=0.2)
        self.at(F3_WAVE - 0.2, FadeIn(patt), FadeIn(note_wl), run_time=0.45)
        row_arrows = VGroup()
        s0 = S_BASE
        for i in range(1, N_ROW + 1):
            tail = row_base(i); vec = arrow_vec(i, s0)
            ar = Arrow([tail[0], tail[1], 0], [tail[0] + vec[0], tail[1] + vec[1], 0], color=GHOST, buff=0,
                       stroke_width=7, max_tip_length_to_length_ratio=0.22)
            row_arrows.add(ar)
        # reveal the arrows one at a time while the wavelength label counts up
        self.until(F3_ARR - 0.25)
        for i in range(N_ROW):
            if i < 4:
                new = T(rf"pattern {i + 1}", 34, color=WAVE).move_to(patt)
                self.play(Transform(patt, new), FadeIn(row_arrows[i]), run_time=0.42)
            else:
                self.play(FadeIn(row_arrows[i]), run_time=0.3)

        # ---- cross-dissolve the 3D cone into the flat spiral plate (finishing by F4's first word)
        spiralp = GLPlate(draw_spiral_plate, cam_spiral, px=(1920, 850), width=FRAME_W, center=BAND_CENTER, **STAGE2D).track(self)
        illus_tag2 = illus().to_corner(UR, buff=0.22)
        self.until(S0("F4") - 0.7)
        self.swap_plates(conep, spiralp, run_time=0.6,
                         also=[FadeOut(lab_pair), FadeOut(arr_q), FadeOut(patt), FadeOut(note_wl),
                               FadeOut(inf), FadeOut(q), FadeOut(tag), FadeIn(illus_tag2)])
        self.play(FadeOut(row_arrows), run_time=0.4)                 # the glowing plate row takes over

        # ---- F4: lengths, the dial and the strength-of-gravity knob
        lens = VGroup()
        for i, s in enumerate((r"1", r"1/4", r"1/9")):           # big, above each arrow's tail, clear of the arrows
            tail = row_base(i + 1)
            lens.add(M(s, 38).move_to([tail[0], tail[1] + 0.55, 0]))
        self.at(F4_SHORT - 0.2, FadeIn(lens[0]), run_time=0.3)
        self.play(FadeIn(lens[1]), FadeIn(lens[2]), run_time=0.4)

        dial = self._dial_widget().move_to([5.4, 2.1, 0])
        knob = self._knob_widget().move_to([5.4, 0.1, 0])
        self.at(F4_TURN - 0.2, FadeIn(dial), run_time=0.4)           # the plate's inset (arrows 2-5, equal length) lands here
        inset_lbl = T(r"turned by the same angle", 34, color=WHITE).move_to([-0.5, 0.5, 0])
        self.play(FadeIn(knob), FadeIn(inset_lbl), run_time=0.4)
        qa = qual("angle chosen by the author").move_to([2.3, -1.5, 0])
        cit = Tex(r"angle $=8G\hbar/\mathrm{area}$ of the rim \textperiodcentered\ from eq.\ (4.32)",
                  font_size=28, color=DIM).next_to(qa, DOWN, buff=0.16)
        self.at(F4_AUTH - 0.2, FadeIn(qa), run_time=0.4)
        self.play(FadeIn(cit), run_time=0.35)
        self.until(F4_STR + 0.05)                                    # the knob 'turns up' live via theta_spiral(t)
        self.play(Flash(knob, color=GHOST, line_length=0.15, flash_radius=0.5), run_time=0.5)

        # ---- F5: tip to tail, the spiral, the deep zoom, finite, the exact value
        self.until(F5_TIP - 0.2)
        self.play(FadeOut(lens), FadeOut(dial), FadeOut(knob), FadeOut(qa), FadeOut(cit), FadeOut(inset_lbl), run_time=0.5)
        fin = backed(T(r"finite", 60, color=FIN), opacity=0.84).move_to([-4.2, 3.05, 0])   # big, clear space, left of the point
        self.at(F5_FIN - 0.25, FadeIn(fin, scale=0.55), run_time=0.5)
        knob5 = self._knob_widget().move_to([3.3, -1.45, 0])             # motivates the reshape: it closes whatever the angle
        self.at(F5_EX - 1.3, FadeIn(knob5), run_time=0.4)
        form = backed(VGroup(
            M(r"\frac{\mathrm{Li}_2\!\left(e^{-2i/s}\right)}{2s^{2}},\quad s=\frac{A}{4G\hbar}", 38),
            Tex(r"eq.\ (4.33)", font_size=28, color=DIM),
        ).arrange(DOWN, buff=0.16), opacity=0.92).move_to([3.7, 0.5, 0])
        self.at(F5_EX - 0.25, FadeIn(form), run_time=0.5)
        self.until(S0("F6") - 0.7)

        # ---- F6-F8: the other order
        otherp = GLPlate(draw_other_plate, cam_other, px=(1920, 850), width=FRAME_W, center=BAND_CENTER, **STAGE2D).track(self)
        knob6 = self._knob_widget(theta_other).move_to([0, -1.2, 0])      # turned down on «weak»: treating gravity as weak
        xs6 = np.linspace(-6.0, 6.0, N_SHOW)
        f6lbl = VGroup(*[T(PATTERN_LBL[i], 28, color=WHITE).move_to([xs6[i], 0.03, 0]) for i in range(N_SHOW)])
        self.swap_plates(spiralp, otherp, run_time=0.6,
                         also=[FadeOut(fin), FadeOut(form), FadeOut(knob5), FadeIn(knob6), FadeIn(f6lbl)])
        title_oo = T(r"the other order", 44).move_to([0, 3.2, 0])
        self.at(F6_DIFF - 0.2, FadeIn(title_oo), run_time=0.4)              # cued on «different», not at the swap
        still = T(r"still turned", 38, color=INF).move_to([3.5, 2.3, 0])    # the short-wavelength dials are underlined in the plate
        f6turns = VGroup(*[T(_turns_lbl(P), 26, color=INF).move_to([xs6[i], -0.35, 0])   # a near-upright hand = many full turns
                           for i, P in enumerate(PATTERN_NUMS) if _is_far(P)])
        self.at(F6_HARD - 0.2, FadeIn(still), FadeIn(f6turns), run_time=0.5)
        self.play(FadeOut(knob6), run_time=0.4)
        self.until(F7_STR - 0.3)                                             # leave with the dials, not 6 s later
        self.play(FadeOut(still), FadeOut(f6lbl), FadeOut(f6turns), run_time=0.4)

        # F7 'adds': the three bins = labels set above the two towers (the decomposition on the plate sorts into them,
        # the towers are already stacking); the second-correction bin is left unopened (it diverges faster)
        self.until(F7_ADDS - 0.25)
        lab_str = T(r"straightened", 34, color=GHOST).move_to([STRX, 3.78, 0])
        lab_crim = T(r"first correction", 34, color=INF).move_to([CRIMX, 3.78, 0])
        lab_snd = T(r"second correction", 34, color=DIM).move_to([4.3, 2.55, 0])
        self.play(FadeOut(title_oo), FadeIn(lab_str), FadeIn(lab_crim), FadeIn(lab_snd), run_time=0.5)

        # F8 'first': the piece labels and the green settle line
        self.until(F8_FIRST - 0.2)
        tl = VGroup(*[M(s, 32) for s in (r"1", r"\tfrac12", r"\tfrac13", r"\tfrac14")])
        for k, m in enumerate(tl):                               # label at the centre of crimson piece (k+1); alternate sides
            yk = TOW_TOP - TOWSCALE * 0.5 * (_HARM[k] + _HARM[k + 1])
            m.move_to([CRIMX + (0.62 if k % 2 == 0 else -0.62), yk, 0])
        gy = TOW_TOP - TOWSCALE * np.pi ** 2 / 6
        green_line = Line([STRX - 0.75, gy, 0], [STRX + 0.75, gy, 0]).set_stroke(FIN, 5)
        settles = T(r"settles", 32, color=FIN).next_to(green_line, DOWN, buff=0.14)
        self.play(FadeIn(tl), Create(green_line), FadeIn(settles), run_time=0.6)

        # on the crimson (first-correction) side, clear of the tower's centre-line: this pile IS the third-order term
        qa8 = qual("third order in the strength of gravity", fs=32).move_to([3.3, -1.45, 0])
        cit8 = Tex(r"eq.\ (4.34)", font_size=28, color=DIM).next_to(qa8, DOWN, buff=0.12)
        self.at(F8_SAME - 0.1, FadeIn(qa8), FadeIn(cit8), run_time=0.4)

        # second sentence: grouping brackets land one at a time; a counter races while the view pulls back
        # (the piece-pinned labels leave now, before the plate pulls back and the tower pieces slide away from them)
        cnt_label = T(r"patterns included", 32, color=WHITE)
        cnt_num = self._counter_num()
        VGroup(cnt_label, cnt_num).arrange(DOWN, buff=0.16).to_corner(UR, buff=0.3).shift(DOWN * 1.0)
        self.at(F8_HOW - 0.2, FadeIn(cnt_label), FadeOut(tl), FadeOut(green_line), FadeOut(settles), FadeOut(lab_snd), run_time=0.4)
        self.add(cnt_num)                                          # a live Integer: add it (never Fade a changing digit count)
        brs = [r"\tfrac13+\tfrac14>\tfrac12", r"\text{next four}>\tfrac12", r"\text{next eight}>\tfrac12"]
        br_group = VGroup()
        for j, s in enumerate(brs):
            br_group.add(backed(M(s, 34, color=INF), opacity=0.7).move_to([3.0, 1.9 - j * 1.0, 0]))
        tb = np.linspace(F8_HOW + 0.6, F8_HALF, len(brs) + 1)
        for j in range(len(brs)):
            self.at(tb[j], FadeIn(br_group[j]), run_time=0.4)
        self.until(S0("F9") - 0.7)

        # ---- F9: split screen + the ten dials
        splitp = GLPlate(draw_split_plate, flat=True, width=FRAME_W, center=BAND_CENTER, **STAGE2D).track(self)
        t_left = backed(T(r"add, then straighten", 36), opacity=0.7).move_to([-3.6, 3.45, 0])
        t_right = backed(T(r"straighten, then add", 36), opacity=0.7).move_to([3.2, 3.45, 0])
        fin9 = backed(T(r"finite", 42, color=FIN), opacity=0.85).move_to([-3.6, -0.78, 0])
        inf9 = inf_sign(96).move_to([5.3, 0.9, 0])
        cnt_num.clear_updaters()
        self.remove(cnt_num)
        self.swap_plates(otherp, splitp, run_time=0.6,
                         also=[FadeOut(lab_crim), FadeOut(lab_str), FadeOut(qa8), FadeOut(cit8),
                               FadeOut(cnt_label), FadeOut(br_group), FadeIn(t_left), FadeIn(t_right)])
        self.at(S0("F9") + 0.6, FadeIn(fin9), FadeIn(inf9), run_time=0.4)
        dials = self._dial_row().move_to([-1.9, -1.5, 0])                # left of the overflowing tower (x = 3.4)
        self.at(F9_BAR - 0.2, FadeIn(dials), run_time=0.5)
        far_unds = VGroup()                                              # held CRIMSON underline + turn count under far dials
        f9turns = VGroup()
        jf = 0
        for i, P in enumerate(PATTERN_NUMS):
            if _is_far(P):                                               # by TRUE turning (100, 1000 included)
                c = dials[i][0].get_center()
                far_unds.add(Line(c + [-0.3, -0.34, 0], c + [0.3, -0.34, 0]).set_stroke(INF, 4.5))
                y = 0.5 if jf % 2 == 0 else 0.84                         # stagger (tight spacing); above the caption line
                f9turns.add(T(_turns_lbl(P), 20, color=INF).move_to(c + [0, y, 0]))
                jf += 1
        self.at(F9_SHORT - 0.2, FadeIn(far_unds), FadeIn(f9turns), run_time=0.4)

        # ---- F10: the cone again (left half) + the greyed Goroff & Sagnotti tray (right)
        halfp = GLPlate(draw_cone_half, cam_cone_half, px=(960, 850), width=FRAME_W / 2,
                        center=half_centre("L"), mblur=2, **STAGE3D).track(self)
        tagh = tag3d().to_corner(UR, buff=0.22)
        tr = tray("second round", 2).move_to([3.7, 1.25, 0])
        tr[0].set_stroke(opacity=0.55).set_fill(PANEL, 0.45)        # grey it WITHOUT filling the stroke-only sketch
        tr[1].set_stroke(opacity=0.55)
        tr[2].set_opacity(0.6).shift(UP * 0.1)                      # lift the label clear of the box's bottom border
        gs = cite(r"Goroff \& Sagnotti, 1986", 34).next_to(tr, DOWN, buff=0.22)
        self.until(S0("F10") - 0.7)
        self.swap_plates(splitp, halfp, run_time=0.6,
                         also=[FadeOut(t_left), FadeOut(t_right), FadeOut(fin9), FadeOut(inf9),
                               FadeOut(dials), FadeOut(far_unds), FadeOut(illus_tag2), FadeIn(tagh), FadeIn(tr), FadeIn(gs)])
        q10 = qual("one example, one cone", fs=38).move_to([-3.4, -1.7, 0])
        self.at(F10_UNT - 0.2, FadeIn(q10), run_time=0.4)
        q10b = qual("not recalculated in the paper").next_to(gs, DOWN, buff=0.22)
        self.at(F10_RED - 0.2, FadeIn(q10b), run_time=0.4)
        meth = backed(T(r"an infinity can come from the method", 34, color=WHITE), opacity=0.8).move_to([-3.75, 3.4, 0])
        self.at(F10_MET - 0.55, FadeIn(meth), run_time=0.4)        # land it early so it is fully up ~1 s before finish() fades
        self.until(self.T1 - 0.75)

    # ------------------------------------------------------------------ small Manim widgets
    def _dial_widget(self):
        ring = Circle(radius=0.62).set_stroke(DIM, 2.5)
        hand = Line(ORIGIN, RIGHT * 0.56, color=GHOST, stroke_width=6)
        lab = T(r"angle", 34, color=WHITE).next_to(ring, UP, buff=0.14)
        g = VGroup(ring, hand, lab)
        hand.add_updater(lambda m, dt: m.put_start_and_end_on(
            ring.get_center(), ring.get_center() + 0.5 * np.array([np.cos(-theta_spiral(self.now())), np.sin(-theta_spiral(self.now())), 0])))
        return g

    def _knob_widget(self, theta_fn=theta_spiral):
        ring = Circle(radius=0.48).set_stroke(GHOST, 2.5)
        tickm = Line(UP * 0.48, UP * 0.34, color=GHOST, stroke_width=4)
        pointer = Line(ORIGIN, UP * 0.4, color=WHITE, stroke_width=6)
        lab = T(r"strength of gravity", 34, color=WHITE).next_to(ring, DOWN, buff=0.16)
        g = VGroup(ring, tickm, pointer, lab)
        pointer.add_updater(lambda m, dt: m.put_start_and_end_on(
            ring.get_center(),
            ring.get_center() + 0.4 * np.array([np.cos(PI / 2 - 1.2 * (theta_fn(self.now()) - 2.0 / S_BASE)),
                                                np.sin(PI / 2 - 1.2 * (theta_fn(self.now()) - 2.0 / S_BASE)), 0])))
        return g

    def _counter_num(self):
        num = Integer(0, font_size=38, color=INF, edge_to_fix=RIGHT)   # grow leftward so it never runs off the right
        num.add_updater(lambda m, dt: m.set_value(tower_counter(self.now())))
        return num

    def _dial_row(self):
        """One dial per pattern number: ring, zero tick on top, a hand turned k x 4 deg about the centre, a tip dot, a
        pattern label below. Hands rotate about the dial centre so 175 deg never looks like 20 deg."""
        g = VGroup()
        r = 0.28
        for i, P in enumerate(PATTERN_NUMS):
            turn = THETA_WEAK * P
            col = INF if _is_far(P) else GHOST                       # by TRUE turning: 100 and 1000 count though near upright
            ring = Circle(radius=r).set_stroke(DIM, 2.2)
            ztick = Line([0, r * 0.68, 0], [0, r * 1.12, 0], color=WHITE, stroke_width=2.2)
            hp = np.array([r * 0.82 * np.cos(PI / 2 - turn), r * 0.82 * np.sin(PI / 2 - turn), 0])
            hand = Line(ORIGIN, hp, color=col, stroke_width=4.5)
            tip = Dot(hp, radius=0.037, color=col)
            d = VGroup(ring, ztick, hand, tip)
            lbl = T(PATTERN_LBL[i], 24, color=WHITE).next_to(d, DOWN, buff=0.16)
            g.add(VGroup(d, lbl))
        g.arrange(RIGHT, buff=0.16)
        return g
