#!/usr/bin/env python3
"""Dead-air scan: while the narrator speaks, flag moments where the picture is (nearly) empty.
    .venv/bin/python deadair.py VIDEO [--act B] [--step 0.2] [--min 0.02]
'ink' = fraction of pixels brighter than 30/255 (at 960x540) above the caption band (rows < 870 of 1080). A frame with only a short
title has ink ~0.003; a busy diagram ~0.03+; a field ~0.3+. Frames under --min while a word is being spoken are listed,
merged into intervals."""
import json, subprocess, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
a = sys.argv[1:]; v = a[0]
opt = lambda k, d: type(d)(a[a.index(k) + 1]) if k in a else d
act, step, thr = opt("--act", ""), opt("--step", 0.2), opt("--min", 0.02)
from kit import ACTS, TL
t0, t1 = ACTS[act] if act else (0.0, TL["duration"])
spans = [(w["t0"] - 0.05, w["t1"] + 0.25) for l in TL["lines"] for w in l["words"]]
W, H = 960, 540
p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", v, "-vf", f"fps={1/step},scale={W}:{H},format=gray", "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
bad, k = [], 0
while True:
    buf = p.stdout.read(W * H)
    if len(buf) < W * H: break
    t = t0 + k * step; k += 1
    if not any(a_ <= t <= b_ for a_, b_ in spans): continue
    img = np.frombuffer(buf, np.uint8).reshape(H, W)[: int(H * 870 / 1080)]
    ink = (img > 30).mean()
    if ink < thr: bad.append((round(t, 2), round(float(ink), 4)))
iv = []
for t, ink in bad:
    if iv and t - iv[-1][1] <= step * 1.5: iv[-1][1] = t; iv[-1][2] = min(iv[-1][2], ink)
    else: iv.append([t, t, ink])
words = [w for l in TL["lines"] for w in l["words"]]
for a_, b_, ink in iv:
    said = " ".join(w["w"] for w in words if w["t1"] > a_ - 0.1 and w["t0"] < b_ + 0.1)
    print(f"{a_:7.2f}-{b_:7.2f} ({b_ - a_ + step:.1f}s) min ink {ink:.4f}  «{said}»")
print(f"{len(iv)} interval(s) under ink {thr}")
