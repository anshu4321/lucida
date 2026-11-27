import subprocess, sys, numpy as np
sys.path.insert(0, ".")
from kit import ACTS
W, H = 192, 108
for a in sys.argv[1:]:
    f = f"build/act{a}.mp4"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", f, "-vf", f"scale={W}:{H},format=gray", "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    bad, k = [], 0
    while True:
        b = p.stdout.read(W * H)
        if len(b) < W * H: break
        im = np.frombuffer(b, np.uint8).reshape(H, W)
        if (im > 235).mean() > 0.08: bad.append(k / 60 + ACTS[a][0])
        k += 1
    print(a, k, "frames;", len(bad), "bright-flood frames", (round(bad[0], 2), round(bad[-1], 2)) if bad else "")
