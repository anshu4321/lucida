"""lumen: a small headless renderer that draws with light (moderngl, OpenGL 4.1).

Everything is emissive and additive, drawn into a float HDR buffer, then bloomed and tone-mapped. There is no occlusion:
a scene is a sculpture of glowing strands, translucent sheets and points, read in depth through perspective, fog and
world-scaled line widths. A frame is a pure function of what you hand to `Stage` between `begin()` and `render()`, so a
film frame is a pure function of its time: never use wall-clock time or random numbers that change per frame.

    st = Stage(1920, 850)
    st.begin(Camera(eye=(6, -9, 4), target=(0, 0, 0), fov=32, aspect=1920 / 850))
    st.strands(P, "#FFC94A", width=0.02, world=True)      # P: (K,3) one polyline, or (N,K,3) N polylines
    st.sheet(G, "#3DA5FF", grid=(64, 12))                  # G: (nu,nv,3) a parametrised surface with shader grid lines
    st.points(Q, "#FFFFFF", size=5)
    rgba = st.render()                                     # (H, W, 4) uint8, opaque

Colours are sRGB hex strings or linear (r, g, b) tuples. `intensity` multiplies light (1 = a saturated colour at about
80 % after tone mapping; 3+ burns to a white core with a coloured halo, which is what makes it look like light).
"""
import os

import moderngl
import numpy as np

_CTX = None


def ctx():
    """The headless OpenGL 4.1 context (created once). macOS: the default backend. A Linux server without a display:
    set LUMEN_BACKEND=egl (tried automatically when the default fails; needs Mesa or NVIDIA EGL)."""
    global _CTX
    if _CTX is None:
        backend = os.environ.get("LUMEN_BACKEND")
        if backend:
            _CTX = moderngl.create_standalone_context(require=410, backend=backend)
        else:
            try:
                _CTX = moderngl.create_standalone_context(require=410)
            except Exception as first:
                try:
                    _CTX = moderngl.create_standalone_context(require=410, backend="egl")
                except Exception:
                    raise RuntimeError(f"lumen could not create an OpenGL 4.1 context ({first}). On a headless Linux "
                                       "machine install Mesa/EGL and set LUMEN_BACKEND=egl.") from first
    return _CTX


def lin(c):
    """sRGB hex or tuple -> linear rgb float array."""
    if isinstance(c, str):
        c = c.lstrip("#")
        v = np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255.0
        return v ** 2.2
    return np.asarray(c, np.float32)[:3]


def _norm(v):
    v = np.asarray(v, np.float64)
    return v / max(np.linalg.norm(v), 1e-12)


class Camera:
    """Perspective camera. World is right-handed with z up (time runs up in this film)."""

    def __init__(self, eye, target=(0, 0, 0), fov=32.0, aspect=1920 / 850, up=(0, 0, 1), near=0.05, far=400.0, roll=0.0):
        self._args = dict(eye=eye, target=target, fov=fov, up=up, near=near, far=far, roll=roll)
        self.eye, self.target = np.asarray(eye, np.float64), np.asarray(target, np.float64)
        self.fov, self.aspect, self.near, self.far = fov, aspect, near, far
        f = _norm(self.target - self.eye)
        s = _norm(np.cross(f, up))
        u = np.cross(s, f)
        if roll:
            c, sn = np.cos(roll), np.sin(roll)
            s, u = c * s + sn * u, -sn * s + c * u
        V = np.eye(4)
        V[0, :3], V[1, :3], V[2, :3] = s, u, -f
        V[:3, 3] = -V[:3, :3] @ self.eye
        t = 1.0 / np.tan(np.radians(fov) / 2)
        P = np.zeros((4, 4))
        P[0, 0], P[1, 1] = t / aspect, t
        P[2, 2], P[2, 3] = (far + near) / (near - far), 2 * far * near / (near - far)
        P[3, 2] = -1.0
        self.V, self.P, self.VP = V, P, P @ V
        self.focal = t                                   # ndc-y per unit (y / depth)

    def with_aspect(self, aspect):
        """The same camera for a plate of another shape (fov is the vertical field of view)."""
        if not self.fov or abs(aspect - self.aspect) < 1e-9: return self
        return Camera(aspect=aspect, **self._args)

    @classmethod
    def flat(cls, width, height, center=(0.0, 0.0)):
        """Orthographic camera looking down -z at the plane z = 0: world (x, y) spans width x height about `center`.
        With the plate's own Manim width/height/centre, world coordinates ARE Manim coordinates."""
        self = cls.__new__(cls)
        self.eye, self.target = np.array([center[0], center[1], 10.0]), np.array([center[0], center[1], 0.0])
        self.fov, self.aspect, self.near, self.far = 0.0, width / height, -1e6, 1e6
        VP = np.eye(4)
        VP[0, 0], VP[1, 1], VP[2, 2] = 2.0 / width, 2.0 / height, -0.01
        VP[0, 3], VP[1, 3] = -2.0 * center[0] / width, -2.0 * center[1] / height
        self.V, self.P, self.VP = np.eye(4), VP, VP
        self.focal = 2.0 / height
        return self

    def project(self, pts):
        """World points (...,3) -> (ndc xy in [-1,1], depth w). Points behind the camera have w <= 0."""
        p = np.asarray(pts, np.float64)
        h = np.concatenate([p, np.ones(p.shape[:-1] + (1,))], -1) @ self.VP.T
        w = h[..., 3]
        return h[..., :2] / np.where(np.abs(w) < 1e-9, 1e-9, w)[..., None], w


# ------------------------------------------------------------------------------------------------ shaders
_SEG_VS = """
#version 410
uniform mat4 vp; uniform vec2 res; uniform float fog; uniform float wscale; uniform float minpx; uniform float near; uniform float gain0;
in vec2 q; in vec3 a; in vec3 b; in vec4 ca; in vec4 cb; in vec2 w;
out vec4 col; out float side; out float wpx;
void main(){
  vec4 A = vp*vec4(a,1.0), B = vp*vec4(b,1.0);
  vec4 CA = ca, CB = cb; float WA = w.x, WB = w.y;
  if (A.w < near && B.w < near) { gl_Position = vec4(2.0,2.0,2.0,1.0); col = vec4(0.0); side = 0.0; wpx = 1.0; return; }
  if (A.w < near) { float t = (near-A.w)/(B.w-A.w); A = mix(A,B,t); CA = mix(CA,CB,t); WA = mix(WA,WB,t); }
  if (B.w < near) { float t = (near-B.w)/(A.w-B.w); B = mix(B,A,t); CB = mix(CB,CA,t); WB = mix(WB,WA,t); }
  vec2 sa = A.xy/A.w*res*0.5, sb = B.xy/B.w*res*0.5;
  vec2 d = sb - sa; float L = length(d); vec2 n = L > 1e-5 ? vec2(-d.y,d.x)/L : vec2(0.0,1.0);
  vec4 P = mix(A,B,q.x); vec4 C = mix(CA,CB,q.x); float W = mix(WA,WB,q.x);
  float px = W; float gain = 1.0;
  if (W < 0.0) {                       // negative width = world units, scaled by perspective
    px = -W*wscale/P.w;
    if (px < minpx) { gain = px/minpx; px = minpx; }
  }
  float pad = px*3.0 + 1.0;
  gl_Position = vec4(P.xy + n*q.y*pad*2.0/res*P.w, P.z, P.w);
  col = vec4(C.rgb*C.a*gain*gain0*exp(-fog*P.w), 1.0); side = q.y*pad; wpx = px;
}"""
_SEG_FS = """
#version 410
in vec4 col; in float side; in float wpx; out vec4 o;
void main(){ float g = exp(-0.5*side*side/(wpx*wpx)); o = vec4(col.rgb*g, 1.0); }"""

_PT_VS = """
#version 410
uniform mat4 vp; uniform vec2 res; uniform float fog; uniform float wscale; uniform float minpx; uniform float near; uniform float gain0; uniform float maxpx;
in vec2 q; in vec3 p; in vec4 c; in float s;
out vec4 col; out vec2 uv;
void main(){
  vec4 P = vp*vec4(p,1.0);
  if (P.w < near) { gl_Position = vec4(2.0,2.0,2.0,1.0); col = vec4(0.0); uv = vec2(0.0); return; }
  float px = s; float gain = 1.0;
  if (s < 0.0) { px = -s*wscale/P.w; if (px < minpx) { gain = (px*px)/(minpx*minpx); px = minpx; } if (px > maxpx) { px = maxpx; } }
  float pad = px*3.0 + 1.0;
  gl_Position = vec4(P.xy + q*pad*2.0/res*P.w, P.z, P.w);
  col = vec4(c.rgb*c.a*gain*gain0*exp(-fog*P.w), 1.0); uv = q*pad/px;
}"""
_PT_FS = """
#version 410
in vec4 col; in vec2 uv; out vec4 o;
void main(){ float r2 = dot(uv,uv); float g = exp(-0.5*r2); o = vec4(col.rgb*g, 1.0); }"""

_MESH_VS = """
#version 410
uniform mat4 vp;
in vec3 pos; in vec3 nrm; in vec2 uv; in vec4 col;
out vec3 wpos; out vec3 wn; out vec2 vuv; out vec4 vcol; out float depth;
void main(){ gl_Position = vp*vec4(pos,1.0); wpos = pos; wn = nrm; vuv = uv; vcol = col; depth = gl_Position.w; }"""
_MESH_FS = """
#version 410
uniform vec3 eye; uniform vec2 grid; uniform vec2 lw; uniform float line; uniform float fill; uniform float rim;
uniform float rimpow; uniform float back; uniform float fog; uniform float gain0;
in vec3 wpos; in vec3 wn; in vec2 vuv; in vec4 vcol; in float depth; out vec4 o;
float gridline(float g, float halfw){
  float fw = max(fwidth(g), 1e-6);
  float d = abs(fract(g - 0.5) - 0.5)/fw;                 // distance to the nearest line, in pixels
  float l = 1.0 - smoothstep(halfw - 0.5, halfw + 0.5, d);
  float dens = clamp(2.0*halfw*fw, 0.0, 1.0);             // coverage if the lines can no longer be resolved
  return mix(l, dens, smoothstep(0.35, 0.7, fw));
}
void main(){
  vec3 V = normalize(eye - wpos); vec3 N = normalize(wn);
  float ndv = dot(N,V);
  float facing = ndv >= 0.0 ? 1.0 : back;
  float r = pow(1.0 - abs(ndv), rimpow);
  float l = 0.0;
  if (grid.x > 0.0) l = max(l, gridline(vuv.x*grid.x, lw.x));
  if (grid.y > 0.0) l = max(l, gridline(vuv.y*grid.y, lw.y));
  float I = (fill + rim*r + line*l)*facing*gain0*exp(-fog*depth);
  o = vec4(vcol.rgb*vcol.a*I, 1.0);
}"""

_FS_VS = """
#version 410
in vec2 q; out vec2 uv;
void main(){ uv = q*0.5 + 0.5; gl_Position = vec4(q,0.0,1.0); }"""
_COPY_FS = """
#version 410
uniform sampler2D src; uniform float gain; in vec2 uv; out vec4 o;
void main(){ o = vec4(texture(src, uv).rgb*gain, 1.0); }"""
_DOWN_FS = """
#version 410
uniform sampler2D src; uniform vec2 texel; uniform vec3 thr;   // thr = (threshold, knee, floor gain); knee <= 0: off
in vec2 uv; out vec4 o;
vec3 s(vec2 d){ return texture(src, uv + d*texel).rgb; }
void main(){
  vec3 a=s(vec2(-2,2)), b=s(vec2(0,2)), c=s(vec2(2,2)), d=s(vec2(-2,0)), e=s(vec2(0,0)), f=s(vec2(2,0));
  vec3 g=s(vec2(-2,-2)), h=s(vec2(0,-2)), i=s(vec2(2,-2)), j=s(vec2(-1,1)), k=s(vec2(1,1)), l=s(vec2(-1,-1)), m=s(vec2(1,-1));
  vec3 col = e*0.125 + (a+c+g+i)*0.03125 + (b+d+f+h)*0.0625 + (j+k+l+m)*0.125;
  if (thr.y > 0.0) {
    float lum = dot(col, vec3(0.2126,0.7152,0.0722));
    col *= mix(thr.z, 1.0, smoothstep(thr.x, thr.x + thr.y, lum));
  }
  o = vec4(col, 1.0);
}"""
_UP_FS = """
#version 410
uniform sampler2D src; uniform vec2 texel; uniform float gain; in vec2 uv; out vec4 o;
vec3 s(vec2 d){ return texture(src, uv + d*texel).rgb; }
void main(){
  vec3 col = s(vec2(0,0))*4.0 + (s(vec2(-1,0))+s(vec2(1,0))+s(vec2(0,-1))+s(vec2(0,1)))*2.0
           + (s(vec2(-1,-1))+s(vec2(1,-1))+s(vec2(-1,1))+s(vec2(1,1)));
  o = vec4(col/16.0*gain, 1.0);
}"""
_FINAL_FS = """
#version 410
uniform sampler2D scene; uniform sampler2D bloom; uniform float exposure; uniform float bloomgain; uniform vec2 res;
uniform vec4 fade;        // px: bottom, top, sides, vignette strength
uniform float master;
in vec2 uv; out vec4 o;
float hash(vec2 p){ p = fract(p*vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x*p.y); }
void main(){
  vec3 c = texture(scene, uv).rgb + bloomgain*texture(bloom, uv).rgb;
  vec2 px = uv*res;
  float m = 1.0;
  if (fade.x > 0.0) m *= smoothstep(0.0, fade.x, px.y);
  if (fade.y > 0.0) m *= smoothstep(0.0, fade.y, res.y - px.y);
  if (fade.z > 0.0) m *= smoothstep(0.0, fade.z, px.x)*smoothstep(0.0, fade.z, res.x - px.x);
  vec2 v = uv - 0.5; m *= 1.0 - fade.w*dot(v,v)*2.0;
  c = (1.0 - exp(-c*exposure))*m*master;
  c = pow(c, vec3(1.0/2.2));
  c += (hash(floor(px)) - 0.5)/255.0;        // fixed-pattern dither (not time-varying): hides banding in dark gradients
  o = vec4(clamp(c, 0.0, 1.0), 1.0);
}"""


class Stage:
    """Collects one frame's light and renders it. Reuse one Stage for a whole act (GPU resources are cached)."""

    def __init__(self, width=1920, height=850, ss=2, exposure=1.0, bloom=0.9, bloom_levels=6,
                 threshold=(0.55, 0.9, 0.22), fog=0.0, fade=(70, 0, 0, 0.0), minpx=0.7):
        self.W, self.H, self.ss = int(width), int(height), int(ss)
        self.exposure, self.bloom, self.threshold, self.fog, self.fade, self.minpx = exposure, bloom, threshold, fog, fade, minpx
        c = self.c = ctx()
        self.p_seg = c.program(vertex_shader=_SEG_VS, fragment_shader=_SEG_FS)
        self.p_pt = c.program(vertex_shader=_PT_VS, fragment_shader=_PT_FS)
        self.p_mesh = c.program(vertex_shader=_MESH_VS, fragment_shader=_MESH_FS)
        self.p_copy = c.program(vertex_shader=_FS_VS, fragment_shader=_COPY_FS)
        self.p_down = c.program(vertex_shader=_FS_VS, fragment_shader=_DOWN_FS)
        self.p_up = c.program(vertex_shader=_FS_VS, fragment_shader=_UP_FS)
        self.p_final = c.program(vertex_shader=_FS_VS, fragment_shader=_FINAL_FS)
        quad = np.array([0, -1, 0, 1, 1, -1, 1, 1], np.float32)
        self.b_segq = c.buffer(quad.tobytes())
        self.b_ptq = c.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], np.float32).tobytes())
        self.b_fs = c.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], np.float32).tobytes())
        self.v_copy = c.vertex_array(self.p_copy, [(self.b_fs, "2f", "q")])
        self.v_down = c.vertex_array(self.p_down, [(self.b_fs, "2f", "q")])
        self.v_up = c.vertex_array(self.p_up, [(self.b_fs, "2f", "q")])
        self.v_final = c.vertex_array(self.p_final, [(self.b_fs, "2f", "q")])
        self._seg_buf = self._pt_buf = None
        self._seg_cap = self._pt_cap = 0
        self._mesh_cache = {}

        def target(w, h, dtype="f2"):
            t = c.texture((w, h), 4, dtype=dtype)
            t.filter = (moderngl.LINEAR, moderngl.LINEAR)
            t.repeat_x = t.repeat_y = False
            return t, c.framebuffer([t])
        self.t_hdr, self.f_hdr = target(self.W * self.ss, self.H * self.ss)
        self.t_res, self.f_res = target(self.W, self.H)
        self.levels = []
        w, h = self.W, self.H
        for _ in range(bloom_levels):
            w, h = max(2, w // 2), max(2, h // 2)
            self.levels.append((w, h) + target(w, h) + target(w, h))       # (w, h, tex_down, fbo_down, tex_up, fbo_up)
        self.t_out, self.f_out = target(self.W, self.H, "f1")
        self.cam = None
        self.pt_maxpx = 1e9

    # ------------------------------------------------------------------ frame collection
    def begin(self, cam):
        self.cam = cam
        self._segs, self._pts, self._meshes = [], [], []
        return self

    @staticmethod
    def _rgba(color, intensity, shape):
        """-> float32 array broadcast to shape + (4,), rgb linear, a = intensity."""
        if isinstance(color, np.ndarray) and color.ndim >= 2:
            col = np.asarray(color, np.float32)
            if col.shape[-1] == 3:
                col = np.concatenate([col, np.ones(col.shape[:-1] + (1,), np.float32)], -1)
        else:
            col = np.concatenate([lin(color), [1.0]]).astype(np.float32)
        out = np.broadcast_to(col, shape + (4,)).copy()
        out[..., 3] *= np.broadcast_to(np.asarray(intensity, np.float32), shape)
        return out

    def strands(self, P, color="#FFFFFF", width=2.0, intensity=1.0, world=False, closed=False):
        """Polylines. P: (K,3) or (N,K,3). color: hex / rgb, or an array (...,K,3|4) of linear colours per vertex.
        intensity and width: scalars or arrays broadcastable to (N,K). world=True: width in world units (perspective)."""
        P = np.asarray(P, np.float32)
        if P.ndim == 2: P = P[None]
        if closed: P = np.concatenate([P, P[:, :1]], 1)
        N, K = P.shape[:2]
        if K < 2 or N == 0: return self
        if closed and isinstance(color, np.ndarray) and color.ndim >= 2:
            color = np.concatenate([color, color[..., :1, :]], -2)
        C = self._rgba(color, 1.0, (N, K))
        I = np.asarray(intensity, np.float32)
        if closed and I.ndim >= 1 and I.shape[-1] == K - 1: I = np.concatenate([I, I[..., :1]], -1)
        C[..., 3] *= np.broadcast_to(I, (N, K))
        Wd = np.asarray(width, np.float32)
        if closed and Wd.ndim >= 1 and Wd.shape[-1] == K - 1: Wd = np.concatenate([Wd, Wd[..., :1]], -1)
        Wd = np.broadcast_to(Wd, (N, K)) * (-1.0 if world else 1.0)
        inst = np.concatenate([P[:, :-1], P[:, 1:], C[:, :-1], C[:, 1:], Wd[:, :-1, None], Wd[:, 1:, None]], -1)
        self._segs.append(inst.reshape(-1, 16))
        return self

    def segments(self, A, B, color="#FFFFFF", width=2.0, intensity=1.0, world=False):
        """Independent segments A[i] -> B[i]."""
        A, B = np.asarray(A, np.float32).reshape(-1, 3), np.asarray(B, np.float32).reshape(-1, 3)
        P = np.stack([A, B], 1)
        return self.strands(P, color, width, intensity, world)

    def points(self, P, color="#FFFFFF", size=4.0, intensity=1.0, world=False):
        """Glowing points. size: gaussian sigma in px (or world units if world=True); scalar or (N,)."""
        P = np.asarray(P, np.float32).reshape(-1, 3)
        if len(P) == 0: return self
        if isinstance(color, np.ndarray) and color.ndim >= 2:
            C = self._rgba(color.reshape(len(P), -1), 1.0, (len(P),))
        else:
            C = self._rgba(color, 1.0, (len(P),))
        C[:, 3] *= np.broadcast_to(np.asarray(intensity, np.float32), (len(P),))
        S = np.broadcast_to(np.asarray(size, np.float32), (len(P),)) * (-1.0 if world else 1.0)
        self._pts.append(np.concatenate([P, C, S[:, None]], 1))
        return self

    def sheet(self, G, color="#FFFFFF", intensity=1.0, grid=(0, 0), lw=(0.6, 0.6), line=1.0, fill=0.03, rim=0.25,
              rimpow=2.5, back=0.45, uv=None, wrap_u=False):
        """A parametrised surface G[i, j] (nu, nv, 3), drawn as a translucent sheet of light with shader-drawn grid
        lines: `grid=(a, b)` draws a lines of constant u and b lines of constant v across the whole sheet (0 = none).
        color: hex/rgb or (nu,nv,3|4) linear per vertex; intensity scalar or (nu,nv) (use it to reveal or pulse).
        fill = flat glow, rim = edge-on glow (Fresnel), back = dimming of faces pointing away. wrap_u closes the seam."""
        G = np.asarray(G, np.float32)
        nu, nv = G.shape[:2]
        if nu < 2 or nv < 2: return self
        if wrap_u: G = np.concatenate([G, G[:1]], 0)
        if wrap_u and isinstance(color, np.ndarray) and color.ndim >= 2: color = np.concatenate([color, color[:1]], 0)
        I = np.asarray(intensity, np.float32)
        if wrap_u and I.ndim == 2: I = np.concatenate([I, I[:1]], 0)
        mu, mv = G.shape[:2]
        du, dv = np.gradient(G, axis=0), np.gradient(G, axis=1)
        if wrap_u:
            du[0] = du[-1] = (G[1] - G[-2]) * 0.5
        n = np.cross(du, dv)
        n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
        if uv is None:
            U, V = np.meshgrid(np.linspace(0, 1, mu), np.linspace(0, 1, mv), indexing="ij")
            uv = np.stack([U, V], -1)
        C = self._rgba(color, 1.0, (mu, mv))
        C[..., 3] *= np.broadcast_to(I, (mu, mv))
        verts = np.concatenate([G, n, np.asarray(uv, np.float32), C], -1).reshape(-1, 12).astype(np.float32)
        idx = np.arange(mu * mv).reshape(mu, mv)
        a, b, c_, d = idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]
        tris = np.stack([a, b, c_, a, c_, d], -1).reshape(-1).astype(np.int32)
        self._meshes.append((verts, tris, dict(grid=grid, lw=lw, line=line, fill=fill, rim=rim, rimpow=rimpow, back=back)))
        return self

    # ------------------------------------------------------------------ drawing
    def _draw_scene(self, cam, gain=1.0):
        c = self.c
        self.f_hdr.use()
        c.viewport = (0, 0, self.W * self.ss, self.H * self.ss)
        c.disable(moderngl.DEPTH_TEST | moderngl.CULL_FACE)
        c.enable(moderngl.BLEND)
        c.blend_func = (moderngl.ONE, moderngl.ONE)
        vp = cam.VP.T.astype(np.float32).tobytes()
        res = (float(self.W * self.ss), float(self.H * self.ss))
        wscale = cam.focal * res[1] * 0.5
        groups = {}
        for verts, tris, st in self._meshes:
            key = tuple((k, tuple(v) if isinstance(v, (tuple, list)) else v) for k, v in sorted(st.items()))
            g = groups.setdefault(key, [st, [], [], 0])
            g[1].append(verts); g[2].append(tris + g[3]); g[3] += len(verts)
        for st, vs, ts, _ in groups.values():
            verts, tris = np.concatenate(vs), np.concatenate(ts).astype(np.int32)
            p = self.p_mesh
            p["vp"].write(vp); p["eye"].value = tuple(float(x) for x in cam.eye)
            p["grid"].value = (float(st["grid"][0]), float(st["grid"][1]))
            p["lw"].value = (float(st["lw"][0]) * self.ss, float(st["lw"][1]) * self.ss)
            p["line"].value, p["fill"].value, p["rim"].value = float(st["line"]), float(st["fill"]), float(st["rim"])
            p["rimpow"].value, p["back"].value, p["fog"].value = float(st["rimpow"]), float(st["back"]), float(self.fog)
            p["gain0"].value = float(gain)
            vb, ib = c.buffer(verts.tobytes()), c.buffer(tris.tobytes())
            va = c.vertex_array(p, [(vb, "3f 3f 2f 4f", "pos", "nrm", "uv", "col")], ib)
            va.render(moderngl.TRIANGLES)
            va.release(); vb.release(); ib.release()
        if self._segs:
            data = np.concatenate(self._segs).astype(np.float32)
            if self._seg_buf is None or data.nbytes > self._seg_cap:
                if self._seg_buf is not None: self._seg_vao.release(); self._seg_buf.release()
                self._seg_cap = int(data.nbytes * 1.5) + 1024
                self._seg_buf = c.buffer(reserve=self._seg_cap, dynamic=True)
                self._seg_vao = c.vertex_array(self.p_seg, [(self.b_segq, "2f", "q"),
                                                            (self._seg_buf, "3f 3f 4f 4f 2f /i", "a", "b", "ca", "cb", "w")])
            self._seg_buf.write(data.tobytes())
            p = self.p_seg
            p["vp"].write(vp); p["res"].value = res; p["fog"].value = float(self.fog)
            p["wscale"].value = float(wscale); p["minpx"].value = float(self.minpx * self.ss); p["near"].value = float(cam.near)
            p["gain0"].value = float(gain)
            # px widths are given at 1x: scale them for supersampling through the instance data (positive = px)
            if self.ss != 1:
                d2 = data.copy(); m = d2[:, 14:16] > 0; d2[:, 14:16] = np.where(m, d2[:, 14:16] * self.ss, d2[:, 14:16])
                self._seg_buf.write(d2.tobytes())
            self._seg_vao.render(moderngl.TRIANGLE_STRIP, instances=len(data))
        if self._pts:
            data = np.concatenate(self._pts).astype(np.float32)
            if self.ss != 1: data[:, 7] = np.where(data[:, 7] > 0, data[:, 7] * self.ss, data[:, 7])
            if self._pt_buf is None or data.nbytes > self._pt_cap:
                if self._pt_buf is not None: self._pt_vao.release(); self._pt_buf.release()
                self._pt_cap = int(data.nbytes * 1.5) + 1024
                self._pt_buf = c.buffer(reserve=self._pt_cap, dynamic=True)
                self._pt_vao = c.vertex_array(self.p_pt, [(self.b_ptq, "2f", "q"), (self._pt_buf, "3f 4f 1f /i", "p", "c", "s")])
            self._pt_buf.write(data.tobytes())
            p = self.p_pt
            p["vp"].write(vp); p["res"].value = res; p["fog"].value = float(self.fog)
            p["wscale"].value = float(wscale); p["minpx"].value = float(self.minpx * self.ss); p["near"].value = float(cam.near)
            p["gain0"].value = float(gain); p["maxpx"].value = float(self.pt_maxpx * self.ss)
            self._pt_vao.render(moderngl.TRIANGLE_STRIP, instances=len(data))

    def _post(self, master=1.0):
        c = self.c
        c.disable(moderngl.BLEND)
        # resolve the supersampled HDR buffer to 1x
        self.f_res.use(); c.viewport = (0, 0, self.W, self.H)
        self.t_hdr.use(0); self.p_copy["src"].value = 0; self.p_copy["gain"].value = 1.0
        self.v_copy.render(moderngl.TRIANGLE_STRIP)
        # bloom: downsample chain (soft threshold on the first step), then upsample and accumulate
        src, sw, sh = self.t_res, self.W, self.H
        for k, (w, h, td, fd, tu, fu) in enumerate(self.levels):
            fd.use(); c.viewport = (0, 0, w, h)
            src.use(0); self.p_down["src"].value = 0; self.p_down["texel"].value = (1.0 / sw, 1.0 / sh)
            self.p_down["thr"].value = tuple(self.threshold) if k == 0 else (0.0, 0.0, 1.0)
            self.v_down.render(moderngl.TRIANGLE_STRIP)
            src, sw, sh = td, w, h
        n = len(self.levels)
        prev = self.levels[-1][2]; pw, ph = self.levels[-1][0], self.levels[-1][1]
        for k in range(n - 2, -1, -1):
            w, h, td, fd, tu, fu = self.levels[k]
            fu.use(); c.viewport = (0, 0, w, h)
            td.use(0); self.p_copy["src"].value = 0; self.p_copy["gain"].value = 1.0
            self.v_copy.render(moderngl.TRIANGLE_STRIP)
            c.enable(moderngl.BLEND); c.blend_func = (moderngl.ONE, moderngl.ONE)
            prev.use(0); self.p_up["src"].value = 0; self.p_up["texel"].value = (1.0 / pw, 1.0 / ph); self.p_up["gain"].value = 1.0
            self.v_up.render(moderngl.TRIANGLE_STRIP)
            c.disable(moderngl.BLEND)
            prev, pw, ph = tu, w, h
        self.f_out.use(); c.viewport = (0, 0, self.W, self.H)
        self.t_res.use(0); prev.use(1)
        p = self.p_final
        p["scene"].value = 0; p["bloom"].value = 1; p["exposure"].value = float(self.exposure)
        p["bloomgain"].value = float(self.bloom) / n; p["res"].value = (float(self.W), float(self.H))
        p["fade"].value = tuple(float(x) for x in self.fade); p["master"].value = float(master)
        self.v_final.render(moderngl.TRIANGLE_STRIP)

    def accumulate(self, gain=1.0, first=True):
        """Draw the collected frame into the HDR buffer with a weight. Call it several times (first=True once) with
        sub-frame times and gain 1/K to average K sub-frames: motion blur, exactly, because all light is additive."""
        self.f_hdr.use(); self.c.viewport = (0, 0, self.W * self.ss, self.H * self.ss)
        if first: self.c.clear(0.0, 0.0, 0.0, 1.0)
        self._draw_scene(self.cam, gain)
        return self

    def resolve(self, master=1.0):
        """Bloom + tone map what has been accumulated -> (H, W, 4) uint8 RGBA (opaque), row 0 at the top."""
        self._post(master)
        raw = self.f_out.read(components=4, alignment=1)
        img = np.frombuffer(raw, np.uint8).reshape(self.H, self.W, 4)[::-1].copy()
        img[..., 3] = 255
        return img

    def render(self, master=1.0):
        return self.accumulate(1.0, True).resolve(master)
