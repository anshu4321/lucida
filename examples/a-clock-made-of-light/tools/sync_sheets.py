"""Half-second sync pass: frames every 0.5 s of the finished film, each labelled with the words spoken around it.
    .venv/bin/python tools/sync_sheets.py FILM.mp4 OUTDIR [t0 t1]      -> OUTDIR/sync_NN.jpg (6 x 10 frames = 30 s per sheet)"""
import json, subprocess, sys
from io import BytesIO
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
def _font(size):
    for f in ("/System/Library/Fonts/HelveticaNeue.ttc", "/System/Library/Fonts/Helvetica.ttc",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "C:/Windows/Fonts/arial.ttf"):
        if Path(f).exists(): return ImageFont.truetype(f, size)
    return ImageFont.load_default()


ROOT = Path(__file__).resolve().parent.parent
v, out = sys.argv[1], Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
T = json.loads((ROOT / "timeline.json").read_text()); words = [w for l in T["lines"] for w in l["words"]]
t0 = float(sys.argv[3]) if len(sys.argv) > 3 else 0.25
t1 = float(sys.argv[4]) if len(sys.argv) > 4 else T["duration"]
times = [t0 + 0.5 * k for k in range(int((t1 - t0) / 0.5) + 1)]
tw, th, bar, cols, rows = 400, 225, 34, 6, 10
font = _font(15)
# one ffmpeg pass: all frames at 2 fps, offset by t0
p = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t0:.3f}", "-i", v, "-vf", f"fps=2,scale={tw}:{th}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
n = len(p.stdout) // (tw * th * 3)
frames = [Image.frombytes("RGB", (tw, th), p.stdout[i * tw * th * 3:(i + 1) * tw * th * 3]) for i in range(n)]
per = cols * rows
for s in range(0, min(n, len(times)), per):
    S = Image.new("RGB", (cols * tw, rows * (th + bar)), (30, 30, 30)); d = ImageDraw.Draw(S)
    for k, i in enumerate(range(s, min(s + per, n, len(times)))):
        t = times[i]; x, y = (k % cols) * tw, (k // cols) * (th + bar)
        S.paste(frames[i], (x, y))
        said = " ".join(w["w"] for w in words if t - 0.9 <= w["t0"] <= t + 0.3)
        d.text((x + 4, y + th + 3), f"{t:.1f}  {said}"[:58], font=font, fill=(240, 230, 170))
    f = out / f"sync_{s // per + 1:02d}.jpg"; S.save(f, quality=85); print(f)
