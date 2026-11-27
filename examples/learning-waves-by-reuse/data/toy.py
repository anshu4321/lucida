#!/usr/bin/env python3
"""The film's two small, real training runs (FACTS: "ours"), saved as snapshots for animation.

  A (line P7)  spectral bias: a plain tanh MLP fits  f(x) = hump(x) + wiggles(x).  It learns the hump first.
  B (line E5)  the same budget on  g(x) = A(x) cos(k x):  a plain MLP versus a factored net  N(x) * cos(k x),
               which is PE-PINN's carrier x envelope idea in one dimension (the carrier, like Psi, is given).

    .venv/bin/python data/toy.py      # → data/toy.json
"""
import json
from pathlib import Path

import numpy as np
import torch

torch.manual_seed(7); np.random.seed(7)
OUT = Path(__file__).resolve().parent
X = torch.linspace(-1, 1, 1024).unsqueeze(1)
XS = np.linspace(-1, 1, 600)                   # dense grid for the film


def mlp(width=64, depth=3):
    layers, d = [], 1
    for _ in range(depth): layers += [torch.nn.Linear(d, width), torch.nn.Tanh()]; d = width
    return torch.nn.Sequential(*layers, torch.nn.Linear(d, 1))


def hump(x): return np.exp(-(x / 0.42) ** 2)
def wig(x): return 0.22 * np.sin(2 * np.pi * 7 * x)
def env(x): return 0.55 + 0.35 * np.cos(np.pi * x * 0.9 + 0.4)
KC = 2 * np.pi * 9                                  # carrier: 9 cycles across [-1, 1]


def train(model, target, iters, snaps, forward=None, lr=2e-3):
    forward = forward or (lambda m, x: m(x))
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    y = torch.tensor(target(X.numpy()[:, 0]), dtype=torch.float32).unsqueeze(1)
    xs = torch.tensor(XS, dtype=torch.float32).unsqueeze(1)
    out, losses = {}, []
    for it in range(iters + 1):
        if it in snaps:
            with torch.no_grad(): out[it] = forward(model, xs)[:, 0].numpy().round(4).tolist()
        if it == iters: break
        opt.zero_grad(); loss = ((forward(model, X) - y) ** 2).mean(); loss.backward(); opt.step()
        losses.append(float(loss.detach()))
    return out, losses


if __name__ == "__main__":
    ITERS, ITERS_A = 6000, 40000
    snaps = sorted(set([0] + [int(round(v)) for v in np.geomspace(1, ITERS, 90)]))
    snapsA = sorted(set([0] + [int(round(v)) for v in np.geomspace(1, ITERS_A, 120)]))
    fA = lambda x: hump(x) + wig(x)
    A, lossA = train(mlp(), fA, ITERS_A, snapsA)
    gB = lambda x: env(x) * np.cos(KC * x)
    B_plain, lossBp = train(mlp(), gB, ITERS, snaps)
    fac = mlp()
    B_fac, lossBf = train(fac, gB, ITERS, snaps, forward=lambda m, x: m(x) * torch.cos(KC * x))
    with torch.no_grad():
        env_learned = fac(torch.tensor(XS, dtype=torch.float32).unsqueeze(1))[:, 0].numpy().round(4).tolist()
    res = {"x": XS.round(4).tolist(), "snaps": snaps, "iters": ITERS,
           "A": {"snaps": snapsA, "iters": ITERS_A, "target": fA(XS).round(4).tolist(), "hump": hump(XS).round(4).tolist(), "pred": {str(k): v for k, v in A.items()},
                 "loss": lossA[::20]},
           "B": {"target": gB(XS).round(4).tolist(), "envelope": env(XS).round(4).tolist(), "carrier_k": KC,
                 "plain": {str(k): v for k, v in B_plain.items()}, "factored": {str(k): v for k, v in B_fac.items()},
                 "envelope_learned": env_learned, "loss_plain": lossBp[::20], "loss_factored": lossBf[::20]},
           "notes": "tanh MLP 3x64, Adam lr 2e-3, full batch of 1024 points, MSE regression; seed 7"}
    (OUT / "toy.json").write_text(json.dumps(res))
    for name, L in [("A plain", lossA), ("B plain", lossBp), ("B factored", lossBf)]:
        print(f"{name:11s} loss @100 {L[100]:.4f}  @500 {L[500]:.4f}  @2000 {L[2000]:.5f}  @end {L[-1]:.6f}")
    # where does the hump get learned vs the wiggles? error against each component on the dense grid
    for k in (50, 200, 500, 1000, 2000, 4000, 6000, 10000, 15000, 20000, 30000, 40000):
        kk = min(snapsA, key=lambda s: abs(s - k)); p = np.array(A[kk])
        print(f"  A it {kk:5d}: hump err {np.abs(p - hump(XS) - 0 * wig(XS)).mean():.3f} (vs smooth part), "
              f"full err {np.abs(p - fA(XS)).mean():.3f}")
