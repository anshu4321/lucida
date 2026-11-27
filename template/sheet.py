#!/usr/bin/env python3
"""Preview contact sheet: frames at GLOBAL film times, each labelled with the words being spoken then.
    .venv/bin/python sheet.py VIDEO t1,t2,... OUT.jpg [cols] [--act A]     (--act: VIDEO is that act's render,
                                                                               so global t is shifted by the act's T0)
    .venv/bin/python sheet.py VIDEO --every 4 OUT.jpg [cols] [--act A]     (a frame every 4 s across the video)"""
import json, subprocess, sys
from io import BytesIO
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
def _font(size):
    for f in ("/System/Library/Fonts/HelveticaNeue.ttc", "/System/Library/Fonts/Helvetica.ttc",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "C:/Windows/Fonts/arial.ttf"):
        if Path(f).exists(): return ImageFont.truetype(f, size)
    return ImageFont.load_default()


sys.path.insert(0, str(Path(__file__).resolve().parent))
args = sys.argv[1:]
off = 0.0
if "--act" in args:
    i = args.index("--act"); from kit import ACTS; off = ACTS[args[i + 1]][0]; del args[i:i + 2]
v = args[0]
if args[1] == "--every":
    step = float(args[2]); out = args[3]; cols = int(args[4]) if len(args) > 4 else 4
    d_ = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", v], capture_output=True, text=True).stdout)
    times = [off + 0.5 + k * step for k in range(int((d_ - 0.6) / step) + 1)]
else:
    times = [float(x) for x in args[1].split(",")]; out = args[2]; cols = int(args[3]) if len(args) > 3 else 3
T = json.loads(Path(__file__).with_name("timeline.json").read_text()); words = [w for l in T["lines"] for w in l["words"]]
tw, th, bar = 640, 360, 50
font = _font(17)
rows = (len(times) + cols - 1) // cols
S = Image.new("RGB", (cols * tw, rows * (th + bar)), (30, 30, 30)); d = ImageDraw.Draw(S)
for k, t in enumerate(times):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, t - off):.3f}", "-i", v, "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True)
    if not r.stdout: continue
    im = Image.open(BytesIO(r.stdout)).convert("RGB").resize((tw, th))
    x, y = (k % cols) * tw, (k // cols) * (th + bar); S.paste(im, (x, y))
    said = " ".join(w["w"] for w in words if t - 1.4 <= w["t0"] <= t + 0.6)
    d.text((x + 6, y + th + 4), f"{t:.2f}s  {said}"[:95], font=font, fill=(240, 230, 170))
S.save(out, quality=88); print(out)
