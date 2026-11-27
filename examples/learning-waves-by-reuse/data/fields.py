#!/usr/bin/env python3
"""Exact 2D Helmholtz fields for the film, from the paper's Appendix A formulas (FACTS F7, F8, F10, F11).

    .venv/bin/python data/fields.py          # writes data/*.npy (complex64, rows = y from top to bottom)

Grid: 1041 x 1041 points with spacing lambda/26, so the square spans 40 wavelengths (= 4.996 m, the paper's 5 m domain).
Spacing lambda/26 makes every array offset (multiples of lambda/2) a whole number of pixels, so an array is built by
summing pixel-shifted copies of one dipole field: the same translation invariance the paper relies on (FACTS F12).
Convention e^{j w t}: outgoing waves are H^(2); the film animates Re(E e^{j phi}), which moves outward as phi grows.
"""
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.special import hankel2

OUT = Path(__file__).resolve().parent
C0, F = 299_792_458.0, 2.4e9
LAM = C0 / F                      # 0.1249 m
K = 2 * np.pi / LAM
PPW = 26                          # pixels per wavelength
N = 40 * PPW + 1                  # 1041
DX = LAM / PPW
R_SRC = 0.5 * LAM                 # dipole source circle (tex 1011)


def grid(n=N):
    c = (np.arange(n) - (n - 1) / 2) * DX
    X, Y = np.meshgrid(c, -c)     # row 0 is the top (largest y), as an image
    return X, Y


def point_source(n=N, x0=0.0, y0=0.0):
    X, Y = grid(n); r = np.hypot(X - x0, Y - y0); r[r < 1e-9] = 1e-9
    return (1j / 4) * hankel2(0, K * r)


def dipole(n=N, alpha=0.0):
    """-(jk/4) H1^(2)(kr) p.(x - xs)/r, normalised by its peak magnitude on the 0.5 lambda source circle (tex 996-1029)."""
    X, Y = grid(n); r = np.hypot(X, Y); r[r < 1e-9] = 1e-9
    E = -(1j * K / 4) * hankel2(1, K * r) * (np.cos(alpha) * X + np.sin(alpha) * Y) / r
    return E / np.abs(-(1j * K / 4) * hankel2(1, K * R_SRC))


def array_from(single, n_side, big):
    """Coherent sum (all excitations 1+0j) of n_side x n_side copies, 1 lambda apart, centred on the origin (tex 680, 1031-1042)."""
    pad = (big - N) // 2
    E = np.zeros((N, N), complex)
    offs = [int(round((i - (n_side - 1) / 2) * PPW)) for i in range(n_side)]
    for ox in offs:
        for oy in offs:
            # a copy centred at (+ox, +oy) px: sample the big field at (col - ox, row + oy)
            E += single[pad + oy: pad + oy + N, pad - ox: pad - ox + N]
    return E


def _line_chunk(args):
    rows, length, alpha, xc, yc, nq = args
    X, Y = grid(); X, Y = X[rows], Y[rows]
    s = (np.arange(nq) + 0.5) / nq * length - length / 2
    acc = np.zeros(X.shape, complex)
    for si in s:
        R = np.hypot(X - xc - si * np.cos(alpha), Y - yc - si * np.sin(alpha)); R[R < 1e-6] = 1e-6
        acc += (1j / 4) * hankel2(0, K * R)
    return acc * (length / nq)


def line_source(length=2 * LAM, alpha=0.0, xc=0.0, yc=0.0, nq=96, pool=None):
    """q * integral of (j/4) H0^(2)(k R(s)) ds along the segment (tex 1051-1061), midpoint rule, lambda/48 steps."""
    chunks = [(slice(i, min(i + 64, N)), length, alpha, xc, yc, nq) for i in range(0, N, 64)]
    return np.vstack(list(pool.map(_line_chunk, chunks)))


def reflecting_box(order=4, loss=0.985):
    """Point source inside a square box whose walls reflect (Dirichlet, method of images): what the region looks like
    WITHOUT an absorbing boundary. Box = the full 40-lambda square; a small per-bounce loss keeps the sum finite."""
    X, Y = grid(); Lb = (N - 1) * DX; x0, y0 = 0.0, 0.0
    E = np.zeros((N, N), complex)
    for i in range(-order, order + 1):
        for j in range(-order, order + 1):
            xi = i * Lb + (x0 if i % 2 == 0 else -x0); yj = j * Lb + (y0 if j % 2 == 0 else -y0)
            sgn = (-1) ** (abs(i) + abs(j)); r = np.hypot(X - xi, Y - yj); r[r < 1e-9] = 1e-9
            E += sgn * loss ** (abs(i) + abs(j)) * (1j / 4) * hankel2(0, K * r)
    return E


def save(name, E):
    np.save(OUT / f"{name}.npy", E.astype(np.complex64))
    print(f"  {name}: {E.shape}, |E| p99 = {np.percentile(np.abs(E), 99):.3g}")


if __name__ == "__main__":
    big = N + 2 * int(round(7.5 * PPW)) + 2
    big += (big - N) % 2
    print("point source, dipole, opposed pair")
    save("point", point_source())
    d_big = dipole(big); pad = (big - N) // 2
    save("dipole", d_big[pad:pad + N, pad:pad + N])
    sep = 0.1 * LAM                                                     # a near-dipole: two opposed point sources
    save("pair", point_source(x0=sep) - point_source(x0=-sep))
    for n in (2, 4, 8, 16):
        save(f"array{n}", array_from(d_big, n, big))
    print("reflecting box (no absorbing boundary)")
    save("box", reflecting_box())
    print("line sources (2 lambda), cross and 5-point star")
    with ProcessPoolExecutor(16) as pool:
        line = line_source(pool=pool); save("line", line)
        save("cross", line + line_source(alpha=np.pi / 2, pool=pool))
        # pentagram {5/2}: five 2-lambda chords joining every second vertex of a regular pentagon (tex 740)
        Rv = LAM / np.sin(np.radians(72)); ang = np.pi / 2 + 2 * np.pi * np.arange(5) / 5
        V = np.c_[Rv * np.cos(ang), Rv * np.sin(ang)]
        star = np.zeros((N, N), complex); segs = []
        for i in range(5):
            a, b = V[i], V[(i + 2) % 5]; m = (a + b) / 2; al = np.arctan2(*(b - a)[::-1])
            star += line_source(alpha=al, xc=m[0], yc=m[1], pool=pool); segs.append([a.tolist(), b.tolist()])
        save("star", star)
    meta = {"lambda_m": LAM, "k": K, "ppw": PPW, "n": N, "dx_m": DX, "span_m": (N - 1) * DX, "r_src_m": R_SRC,
            "star_segments_m": segs, "array_spacing_m": LAM}
    (OUT / "fields.json").write_text(json.dumps(meta, indent=1))
    print("wrote data/fields.json")


def wide(kind="array16", ratio=16 / 9):
    """A 16:9 version (71 x 40 wavelengths) for full-frame shots; the paper's 40-lambda square is its centre."""
    nx = int(round((N - 1) * ratio / 2)) * 2 + 1
    cx = (np.arange(nx) - (nx - 1) / 2) * DX; cy = (np.arange(N) - (N - 1) / 2) * DX
    X, Y = np.meshgrid(cx, -cy)
    if kind == "point":
        r = np.hypot(X, Y); r[r < 1e-9] = 1e-9
        return (1j / 4) * hankel2(0, K * r)
    n_side = int(kind[5:]); E = np.zeros(X.shape, complex)
    for i in range(n_side):
        for j in range(n_side):
            xs, ys = (i - (n_side - 1) / 2) * LAM, (j - (n_side - 1) / 2) * LAM
            r = np.hypot(X - xs, Y - ys); r[r < 1e-9] = 1e-9
            E += -(1j * K / 4) * hankel2(1, K * r) * (X - xs) / r
    return E / np.abs(-(1j * K / 4) * hankel2(1, K * R_SRC))
