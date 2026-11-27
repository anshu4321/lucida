"""Our own numerical checks of the paper's formulas that the film puts on screen. Run: .venv/bin/python data/checks.py"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# ---- 1. the graviton-pair sum (paper eq. 4.33, 4.34), with x = 1/s = 4 G hbar / A
def f_cut(x, N):
    k = np.arange(1, N + 1)
    return x ** 2 / 2 * np.sum(np.exp(-2j * k * x) / k ** 2)

def f_exact(x):                       # (x^2/2) Li2(e^{-2ix}); closed form for 0 <= x <= pi
    th = 2 * x
    re = np.pi ** 2 / 6 - np.pi * th / 2 + th ** 2 / 4
    k = np.arange(1, 2_000_001)
    cl2 = np.sum(np.sin(k * th) / k ** 2)
    return x ** 2 / 2 * (re - 1j * cl2)

print("1. pair sum: partial sums converge to the closed form for every x > 0")
for x in (0.05, 0.2, 0.625, 1.0):
    print(f"   x = {x:5.3f}:  N=10 {f_cut(x, 10):.6f}   N=1e3 {f_cut(x, 1000):.6f}   N=1e6 {f_cut(x, 10**6):.6f}   exact {f_exact(x):.6f}")
print("   absolute convergence: sum of |terms| = (x^2/2) * pi^2/6, independent of the phases")

print("2. expanding in x (i.e. in G) BEFORE summing: coefficient of x^3 at cutoff N is  -i * H_N  (harmonic number)")
for N in (10, 100, 10_000, 1_000_000):
    HN = np.sum(1.0 / np.arange(1, N + 1))
    # numerical third-order Taylor coefficient of f_cut at x = 0 by a contour (Cauchy) integral
    r, M = 0.2 / N, 64
    zs = r * np.exp(2j * np.pi * np.arange(M) / M)
    k = np.arange(1, N + 1)
    vals = np.array([z ** 2 / 2 * np.sum(np.exp(-2j * k * z) / k ** 2) for z in zs])
    c3 = np.mean(vals / zs ** 3)
    print(f"   N = {N:>9,}:  H_N = {HN:9.5f}   ln N + 0.5772 = {np.log(N) + 0.5772:9.5f}   Taylor coeff of x^3 = {c3:.5f}")

print("3. summing first: Im f / x^3 behaves like  -ln(s) + const  (s = 1/x), finite at every x")
for x in (0.2, 0.1, 0.05, 0.025):
    print(f"   s = {1/x:6.1f}:  Im f / x^3 = {f_exact(x).imag / x**3:9.5f}   -(1 + ln(s/2)) = {-(1 + np.log(1/(2*x))):9.5f}")

# ---- 2. the clock delay (paper eq. 3.26-3.27): shear can only increase the reading
import kit
print("4. clock reading u* = Int e^Xi dv for an illustrative distortion bump of amplitude a (shear-free = 1 - eps):")
for a in (0.0, 0.25, 0.55, 0.8, 1.0):
    v, z, Xi, u = kit.clock_solution(lambda v: kit.shear_bump(v, a))
    print(f"   a = {a:4.2f}:  Xi(1) = {Xi[-1]:6.3f}   reading / shear-free = {u[-1] / (1 - 0.07):6.3f}")
print("   finer ripples cost more: same amplitude, n humps between v = 0.2 and 0.9")
for n in (1, 2, 4, 8):
    zf = lambda v, n=n: 0.2 * np.sin(np.pi * n * np.clip((v - 0.2) / 0.7, 0, 1))
    v, z, Xi, u = kit.clock_solution(zf)
    print(f"   n = {n}:  Xi(1) = {Xi[-1]:6.3f}   reading / shear-free = {u[-1] / (1 - 0.07):6.3f}")

# ---- 3. the logarithm coefficient
from fractions import Fraction as F
q = F(257, 302)
print("5. q = 257/302:  q/(2(1-q)) =", q / (2 * (1 - q)), "  minus 1/2 =", q / (2 * (1 - q)) - F(1, 2), "  (Sen: C_local/2 =", F(212, 45) / 2, ")")
