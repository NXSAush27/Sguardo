"""Renderer moderngl: nuvola di glifi 3D + composito (occhio gigante, glitch, UI)."""
import math
import numpy as np
import moderngl

from . import glyphs, shaders

FOV_Y = math.radians(68.0)
INST_FLOATS = 16  # pos3 nrm3 info4 alb3 bake3


def perspective(fovy, aspect, n, f):
    t = 1.0 / math.tan(fovy / 2)
    m = np.zeros((4, 4), 'f8')
    m[0, 0] = t / aspect
    m[1, 1] = t
    m[2, 2] = (f + n) / (n - f)
    m[2, 3] = 2 * f * n / (n - f)
    m[3, 2] = -1
    return m


def view_matrix(pos, yaw, pitch):
    cp = math.cos(pitch)
    fwd = np.array([math.sin(yaw) * cp, math.sin(pitch), -math.cos(yaw) * cp])
    up = np.array([0.0, 1.0, 0.0])
    s = np.cross(fwd, up)
    s /= np.linalg.norm(s)
    u = np.cross(s, fwd)
    m = np.eye(4)
    m[0, :3], m[1, :3], m[2, :3] = s, u, -fwd
    m[:3, 3] = -m[:3, :3] @ np.asarray(pos, 'f8')
    return m, fwd


class Renderer:
    CH = 10.0
    chunks = []
    def __init__(self, ctx, size, samples=4):
        self.ctx = ctx
        self.samples = samples
        alpha, ink = glyphs.build_atlas_pixels()
        self.ramp = glyphs.make_ramp(ink, 16)
        self.atlas = ctx.texture((glyphs.COLS * glyphs.CELL, glyphs.ROWS * glyphs.CELL), 1, alpha.tobytes())
        self.atlas.build_mipmaps(0, 3)
        self.atlas.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
        self.atlas.anisotropy = 4.0
        self.gp = ctx.program(vertex_shader=shaders.GLYPH_VS, fragment_shader=shaders.GLYPH_FS)
        self.cp = ctx.program(vertex_shader=shaders.QUAD_VS, fragment_shader=shaders.COMP_FS)
        self.quad = ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], 'f4').tobytes())
        self.qva = ctx.vertex_array(self.cp, [(self.quad, '2f', 'in_pos')])
        self.static_vbo = None
        self.static_vao = None
        self.n_static = 0
        self.dyn_vbo = ctx.buffer(reserve=INST_FLOATS * 4 * 60000, dynamic=True)
        self.dyn_vao = self._vao(self.dyn_vbo)
        self.n_dyn = 0
        self.occ = None
        self.occ_size = (1, 1)
        self.ui_tex = None
        self.grass = [glyphs.gi('/'), glyphs.gi('|'), glyphs.gi('\\'), glyphs.gi('.'), glyphs.gi(',')]
        self.star = glyphs.gi('*')
        self._targets(size)
        ramp_bytes = np.array(self.ramp, 'f4').tobytes()
        self._set(self.gp, 'u_ramp', ramp_bytes)
        self._set(self.cp, 'u_ramp', ramp_bytes)
        self._set(self.gp, 'u_nramp', len(self.ramp))
        self._set(self.gp, 'u_grass', np.array(self.grass, 'f4').tobytes())
        self._set(self.gp, 'u_star', float(self.star))

    # ------------------------------------------------------------ utils
    @staticmethod
    def _set(prog, name, val):
        if name in prog:
            u = prog[name]
            if isinstance(val, (bytes, bytearray)):
                u.write(val)
            else:
                u.value = val

    def _vao(self, vbo):
        return self.ctx.vertex_array(self.gp, [(vbo, '3f 3f 4f 3f 3f', 'i_pos', 'i_nrm', 'i_info', 'i_alb', 'i_bake')])

    def _targets(self, size):
        ctx = self.ctx
        self.size = size
        w, h = size
        self.scene_tex = ctx.texture((w, h), 4)
        self.scene_tex.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.res_fbo = ctx.framebuffer([self.scene_tex])
        self.ms_ok = False
        if self.samples > 0:
            try:
                col = ctx.renderbuffer((w, h), 4, samples=self.samples)
                dep = ctx.depth_renderbuffer((w, h), samples=self.samples)
                self.ms_fbo = ctx.framebuffer([col], dep)
                self.ms_ok = True
            except Exception:
                self.ms_ok = False
        if not self.ms_ok:
            self.dep_tex = ctx.depth_renderbuffer((w, h))
            self.ms_fbo = ctx.framebuffer([self.scene_tex], self.dep_tex)
        self.ui_tex = ctx.texture((w, h), 4)
        self.ui_tex.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.ui_tex.write(bytes(w * h * 4))

    def resize(self, size):
        if tuple(size) != tuple(self.size):
            self._targets(size)

    # ------------------------------------------------------------ dati
    def set_static(self, inst):
        if self.static_vbo is not None:
            self.static_vbo.release()
            self.static_vao.release()
        inst = np.asarray(inst, 'f4')
        C = self.CH
        cx = np.clip((inst[:, 0] // C).astype(int), 0, 255); cz = np.clip((inst[:, 2] // C).astype(int), 0, 255)
        key = np.where(inst[:, 8] == 6, 65535, cx * 256 + cz)
        order = np.argsort(key, kind='stable')
        inst = np.ascontiguousarray(inst[order]); key = key[order]
        uk, first, cnt = np.unique(key, return_index=True, return_counts=True)
        self.chunks = [((None if k == 65535 else (k // 256 + .5) * C), (k % 256 + .5) * C, int(a), int(c)) for k, a, c in zip(uk, first, cnt)]
        self.n_static = len(inst)
        self.static_vbo = self.ctx.buffer(inst.tobytes())
        self.static_vao = self._vao(self.static_vbo)

    def set_occ(self, occ):
        """occ: array float/uint8 [h,w] (1 = blocca la vista)."""
        h, w = occ.shape
        data = (np.clip(occ, 0, 1) * 255).astype('u1')
        if self.occ is None or self.occ_size != (w, h):
            self.occ = self.ctx.texture((w, h), 1, data.tobytes())
            self.occ.filter = (moderngl.NEAREST, moderngl.NEAREST)
            self.occ.repeat_x = self.occ.repeat_y = False
            self.occ_size = (w, h)
        else:
            self.occ.write(data.tobytes())

    def set_dynamic(self, arr):
        if arr is None or len(arr) == 0:
            self.n_dyn = 0
            return
        arr = np.ascontiguousarray(arr[:60000], 'f4')
        self.dyn_vbo.write(arr.tobytes())
        self.n_dyn = len(arr)

    def set_ui(self, surface_bytes):
        self.ui_tex.write(surface_bytes)

    # ------------------------------------------------------------ frame
    def render(self, f, target):
        ctx = self.ctx
        w, h = self.size
        vm, fwd = view_matrix(f['cam'], f['yaw'], f['pitch'])
        pm = perspective(FOV_Y, w / h, 0.05, 120.0)
        vp = (pm @ vm).T.astype('f4')
        gp = self.gp
        S = self._set
        S(gp, 'u_vp', vp.tobytes())
        S(gp, 'u_cam', tuple(map(float, f['cam'])))
        S(gp, 'u_fwd', tuple(map(float, fwd)))
        op = f['open']
        S(gp, 'u_time', float(f['time']))
        S(gp, 'u_d0', 3.0 * (0.5 + 0.5 * op) * f.get('d0mul', 1.0))
        S(gp, 'u_maxL', 3.0)
        S(gp, 'u_open', float(op))
        S(gp, 'u_focal', h / (2 * math.tan(FOV_Y / 2)))
        S(gp, 'u_maxd', float(f.get('maxd', 24.0)) * (0.62 + 0.38 * op))
        S(gp, 'u_amb', float(f.get('amb', 0.02)))
        S(gp, 'u_fogk', float(f.get('fog', 0.045)))
        S(gp, 'u_entvis', float(f.get('entvis', 0.0)))
        S(gp, 'u_flick', float(f.get('flick', 1.0)))
        S(gp, 'u_exp', float(f.get('exp', 2.6)))
        S(gp, 'u_gscale', float(f.get('gscale', 1.0)))
        fl = f.get('flash', (0, 0.88, 0.95, 1.0))
        S(gp, 'u_fl', tuple(map(float, fl)))
        S(gp, 'u_osize', (float(self.occ_size[0]), float(self.occ_size[1])))
        enm = np.zeros((8, 4), 'f4')
        for i, e in enumerate(f.get('enm', [])[:8]):
            enm[i] = e
        S(gp, 'u_enm', enm.tobytes())
        S(gp, 'u_a2c', 1.0 if self.ms_ok else 0.0)
        if self.occ is not None:
            self.occ.use(1)
            S(gp, 'u_occ', 1)
        self.atlas.use(0)
        S(gp, 'u_atlas', 0)
        fb = self.ms_fbo
        fb.use()
        bg = f.get('bg', (0.006, 0.004, 0.012))
        fb.clear(bg[0], bg[1], bg[2], 1.0)
        ctx.enable(moderngl.DEPTH_TEST | moderngl.PROGRAM_POINT_SIZE)
        if self.ms_ok:
            ctx.enable_direct(0x809E)  # GL_SAMPLE_ALPHA_TO_COVERAGE
        if self.n_static:
            cam = f['cam']; lim = float(f.get('maxd', 24.0)) + self.CH * .75
            for (mx, mz, a, c) in self.chunks:
                if mx is None or (abs(mx - cam[0]) < lim and abs(mz - cam[2]) < lim):
                    self.static_vao.render(moderngl.POINTS, vertices=c, first=a)
        if self.n_dyn:
            self.dyn_vao.render(moderngl.POINTS, vertices=self.n_dyn)
        if self.ms_ok:
            ctx.disable_direct(0x809E)
            ctx.copy_framebuffer(self.res_fbo, self.ms_fbo)
        ctx.disable(moderngl.DEPTH_TEST)
        # composito
        target.use()
        cp = self.cp
        S(cp, 'u_res', (float(w), float(h)))
        for k, d in (('u_time', 0), ('u_att', 0), ('u_lid', 0), ('u_eyeA', 0), ('u_glitch', 0), ('u_wflash', 0),
                     ('u_fade', 0), ('u_dead', 0), ('u_deadT', 0), ('u_heart', 0), ('u_eyeKind', 0),
                     ('u_fadeCol', 0), ('u_blink', 0)):
            S(cp, k, float(f.get(k[2:], d)) if k != 'u_time' else float(f['time']))
        S(cp, 'u_open', float(op))
        self.scene_tex.use(2)
        self.ui_tex.use(3)
        self.atlas.use(4)
        S(cp, 'u_scene', 2)
        S(cp, 'u_ui', 3)
        S(cp, 'u_atlas', 4)
        self.qva.render(moderngl.TRIANGLE_STRIP)
