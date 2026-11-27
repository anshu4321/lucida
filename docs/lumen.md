# lumen: 3D scenes inside a Manim film

![A still from the 13-minute example film, drawn with lumen: glowing strands, a translucent sheet, a gold rim, a clock ray](images/still_3.jpg)

Manim draws crisp vector shapes. That is perfect for typography and mathematics, but flat for anything that should
glow, move through 3D space or feel physical. **lumen** (`template/lumen.py`, about 500 lines) is a small headless GPU
renderer that fills that gap.
- **Everything is light.** Each element is emissive and additive, drawn into a floating-point HDR buffer, then bloomed
  and tone-mapped.
- **No occlusion.** A scene is a sculpture of glowing **strands**, translucent **sheets** and **points**, read in depth
  through perspective, fog and world-scaled line widths.
- **Inside Manim.** Its output is shown inside Manim as a live layer (a `GLPlate`), so Tex labels and equations sit
  crisply on top, and every frame stays synced to the narration.

It runs at about 30 frames per second at 1080p on an Apple Silicon laptop, including two-sample motion blur.

## The renderer
```python
import numpy as np, lumen
st = lumen.Stage(1920, 850)                                         # one Stage per act; GPU resources are cached
st.begin(lumen.Camera(eye=(6, -9, 4), target=(0, 0, 0), fov=32, aspect=1920 / 850))
st.strands(P, "#FFC94A", width=0.02, world=True)    # P: (K,3) one polyline, or (N,K,3) N polylines
st.segments(A, B, "#FFFFFF", width=2)               # independent segments A[i] -> B[i]
st.points(Q, "#FFFFFF", size=5)                     # glowing points (gaussian sigma in px, or world units)
st.sheet(G, "#3DA5FF", grid=(64, 12))               # G: (nu,nv,3) a surface with shader-drawn grid lines
rgba = st.render()                                  # (H, W, 4) uint8
```
**Colour and intensity:**
- **Colours** are sRGB hex strings or linear RGB tuples, or per-vertex arrays.
- **`intensity`** multiplies the light. At 1, a saturated colour sits at about 80 % after tone mapping. At 3 and above,
  it burns to a white core with a coloured halo, which is what makes it read as light.

**Sheets:**
- **`fill`** is a flat glow, and **`rim`** is the edge-on (Fresnel) glow.
- **`back`** dims faces pointing away.
- **`grid=(a, b)`** draws grid lines in the shader, so they stay sharp at any zoom.

`Camera.flat(width, height, center)` is an orthographic camera looking down at z = 0. With a plate's own size, world
coordinates *are* Manim coordinates, so glowing curves land exactly where a Manim mobject would.

## Plates: light inside a Manim scene
The kit (`template/kit.py`) wraps lumen in `GLPlate`. A plate is a live image that re-renders every frame from the
global film clock. It fills the **picture band** (y from −2.30 to 4.0, so burned-in captions always sit on black) and is
the bottom layer: Manim text goes on top.

```python
def cam(t):                      # PURE functions of global film time t: motion is built from ramp(t, t0, t1)
    return orbit(-60 + 2 * (t - T0), 26 - 8 * ramp(t, T0, T0 + 12), 11.5)

def draw(t, st):
    dust(st)                                                       # a faint star field: parallax for a moving camera
    st.sheet(surface(t), TEAL, grid=(28, 16))
    st.points(bead(t)[None], GOLD, size=0.09, intensity=5 * ramp(t, t_word, t_word + 1), world=True)

plate = plate3d(draw, cam, mblur=2).track(self)                   # mblur: sub-frames averaged = exact motion blur
self.add_plate(plate, 1.0)                                         # bottom layer, fades up through its alpha
follow(label, plate, bead, UP * 0.5)                               # a Tex label that tracks a moving 3D point
self.swap_plates(plate, plate2)                                    # a true cross-dissolve between two scenes
self.dim_plate(plate, 0.3)                                         # dim the light behind a card or a title
```

**Why pure functions of time.** Acts are rendered separately and concatenated, previews run at 15 fps and finals at
60 fps, and motion blur samples sub-frames. A picture defined by `t` alone is identical across all of these. Never
read the wall clock, and never draw random numbers per frame: seed any layout once.

**Why brightness is alpha.** A plate's brightness is stored in its alpha channel. Over black it dims, and over another
plate it cross-dissolves. That gives true dissolves between 3D scenes with no extra compositing. Never FadeIn or
FadeOut a plate, which freezes it; animate its `alpha_vt` through `add_plate`, `dim_plate`, `swap_plates` and
`clear_to`.

## Patterns and pitfalls
- **A working demo:** `template/acts/actA.py`. **A whole film:** `examples/a-clock-made-of-light/kit.py`, which has
  diamonds, cone fields, a gravitational-wave sheet computed from the paper's equation, and a spiral computed from its
  series.
- **Draw the paper's own maths.** The most beautiful shots in the example are computed: the sheared cone is solved
  from the paper's constraint equation, and the spiral from its series. Light makes honest curves look stunning.
- **Text over light** must be backed (`backed(...)`) or moved to a dark part of the picture.
- **NaN burns white.** A NaN or infinite vertex in a sheet floods whole triangles with white. `nan_to_num` and clip
  intensities to [0, 4]. `tools/scan_white.py` finds such frames in a finished render.
- **Speed.** `draw` runs `mblur` times per frame. Vectorise with numpy and compute constants outside it.
- **Split screens.** Half plates: `GLPlate(draw, cam, px=(960, 850), width=FRAME_W / 2, center=BAND_CENTER + LEFT *
  FRAME_W / 4, **STAGE3D)`.
- **Headless Linux.** Set `LUMEN_BACKEND=egl`; it needs Mesa or NVIDIA EGL. It is tried automatically when the default
  context fails.
