"""Costruzione della geometria a glifi: ogni superficie diventa una nuvola di punti-carattere."""
import math
import numpy as np

SP0 = 0.1      # spaziatura del livello fine (m)
NL = 4         # livelli di dettaglio: 0.1, 0.2, 0.4, 0.8 m
WALL_H = 3.0

# tipi di tile
T_WALL, T_FLOOR, T_GRASS, T_DOOR = 0, 1, 2, 3
# kind dei glifi (vedi shader)
K_WALL, K_FLOOR, K_CEIL, K_GRASS, K_PROP, K_FOLI, K_STAR, K_ENT, K_BEACON, K_DOOR = 0, 1, 2, 3, 4, 5, 6, 7, 8, 9


class Buf:
    def __init__(self, seed=1):
        self.parts = []
        self.rng = np.random.default_rng(seed)

    def add(self, pos, nrm, L, kind, sp, alb, bake=None):
        n = len(pos)
        if n == 0:
            return
        a = np.zeros((n, 16), 'f4')
        a[:, 0:3] = pos
        a[:, 3:6] = nrm
        a[:, 6] = self.rng.random(n)
        a[:, 7] = L
        a[:, 8] = kind
        a[:, 9] = sp
        a[:, 10:13] = alb
        if bake is not None:
            a[:, 13:16] = bake
        self.parts.append(a)

    def array(self):
        return np.concatenate(self.parts) if self.parts else np.zeros((0, 16), 'f4')


def lvl_s(L):
    return SP0 * (2 ** L)


def quads(buf, O, U, V, nrm, kind, albfn, levels=range(NL)):
    """O,U,V (n,3): origine e vettori dei lati. U = asse 'orizzontale' (passo 0.62*s), V = verticale (passo s)."""
    O = np.asarray(O, 'f8'); U = np.asarray(U, 'f8'); V = np.asarray(V, 'f8')
    nrm = np.asarray(nrm, 'f8')
    if O.ndim == 1:
        O, U, V, nrm = O[None], U[None], V[None], nrm[None]
    lu = np.linalg.norm(U[0]); lv = np.linalg.norm(V[0])
    n = len(O)
    for L in levels:
        s = lvl_s(L)
        nu = max(1, round(lu / (0.62 * s))); nv = max(1, round(lv / s))
        iu, iv = np.meshgrid((np.arange(nu) + .5) / nu, (np.arange(nv) + .5) / nv, indexing='ij')
        iu = iu.ravel(); iv = iv.ravel(); m = len(iu)
        fu = iu[None, :] + (buf.rng.random((n, m)) - .5) * .22 / nu
        fv = iv[None, :] + (buf.rng.random((n, m)) - .5) * .10 / nv
        pos = O[:, None, :] + U[:, None, :] * fu[..., None] + V[:, None, :] * fv[..., None]
        pos = pos.reshape(-1, 3)
        alb = albfn(pos, fu.ravel(), fv.ravel(), np.repeat(np.arange(n), m))
        buf.add(pos, np.repeat(nrm, m, axis=0), L, kind, s, alb)


def noise3(p, f, seed=0):
    x = p[:, 0] * f + seed; z = p[:, 2] * f; y = p[:, 1] * f
    return (np.sin(x * 1.7 + np.sin(z * 2.3)) * np.sin(z * 1.3 + y) + np.sin(x * .6 + z * .9)) * .25 + .5


class Theme:
    def __init__(self, wall, floor, ceil, grass=None, outdoor=False, wall_h=WALL_H, amb=0.02, fog=0.05, bg=(0.006, 0.004, 0.012)):
        self.wall = np.array(wall, 'f4'); self.floor = np.array(floor, 'f4'); self.ceil = np.array(ceil, 'f4')
        self.grass = np.array(grass if grass is not None else (.3, .8, .4), 'f4')
        self.outdoor = outdoor; self.wall_h = wall_h; self.amb = amb; self.fog = fog; self.bg = bg


def wall_albedo(theme, y_scale=1.0):
    base = theme.wall

    def fn(pos, fu, fv, idx):
        h = pos[:, 1]
        row = np.floor(h / 0.28)
        off = (row % 2) * .5
        along = pos[:, 0] + pos[:, 2]
        brick = np.floor(along / 0.55 + off)
        mort = ((h / 0.28 - row) < .14) | (((along / 0.55 + off) - brick) < .07)
        v = .78 + .22 * np.sin(brick * 12.9 + row * 78.2) * .5
        v = np.where(mort, v * .55, v)
        v = v * (.6 + .4 * np.clip(h / 0.5, 0, 1))  # zoccolo scuro
        v = v * (.75 + .5 * noise3(pos, .9))
        return base[None, :] * v[:, None]
    return fn


def floor_albedo(theme, planks=True):
    base = theme.floor

    def fn(pos, fu, fv, idx):
        if planks:
            r = np.floor(pos[:, 2] / .3)
            lines = ((pos[:, 2] / .3 - r) < .12)
            v = .8 + .2 * np.sin(r * 21.7 + np.floor(pos[:, 0] / 1.7 + r * .37) * 9.1)
            v = np.where(lines, v * .5, v)
        else:
            v = .75 + .25 * noise3(pos, 1.3)
        return base[None, :] * (v * (.8 + .4 * noise3(pos, .35)))[:, None]
    return fn


def flat(col, var=.2):
    col = np.array(col, 'f4')

    def fn(pos, fu, fv, idx):
        v = 1 - var + var * 2 * noise3(pos, 2.1)
        return col[None, :] * v[:, None]
    return fn


def build_level_geometry(grid, theme, seed=1, props=None, doors=None):
    """grid: array [h,w] di T_*. Ritorna array istanze (N,16) e array occlusione."""
    buf = Buf(seed)
    h, w = grid.shape
    walk = grid != T_WALL
    Hh = theme.wall_h
    # ---- pavimenti / soffitti
    fl = np.argwhere(walk & (grid != T_GRASS))
    gr = np.argwhere(grid == T_GRASS)
    if len(fl):
        O = np.stack([fl[:, 1], np.zeros(len(fl)), fl[:, 0]], 1).astype('f8')
        U = np.tile([1., 0, 0], (len(fl), 1)); V = np.tile([0., 0, 1], (len(fl), 1))
        quads(buf, O, U, V, np.tile([0., 1, 0], (len(fl), 1)), K_FLOOR, floor_albedo(theme))
        if not theme.outdoor:
            O2 = O.copy(); O2[:, 1] = Hh
            quads(buf, O2, U, V, np.tile([0., -1, 0], (len(fl), 1)), K_CEIL, flat(theme.ceil, .25))
    if len(gr):
        # terreno + erba
        O = np.stack([gr[:, 1], np.zeros(len(gr)), gr[:, 0]], 1).astype('f8')
        U = np.tile([1., 0, 0], (len(gr), 1)); V = np.tile([0., 0, 1], (len(gr), 1))
        quads(buf, O, U, V, np.tile([0., 1, 0], (len(gr), 1)), K_FLOOR, flat(theme.floor * .6, .3), levels=range(1, NL))
        counts = [64, 26, 11, 4]
        for L in range(NL):
            n = len(gr) * counts[L]
            ti = buf.rng.integers(0, len(gr), n)
            x = gr[ti, 1] + buf.rng.random(n); z = gr[ti, 0] + buf.rng.random(n)
            y = (buf.rng.random(n) ** 1.6) * (.55 + .25 * (L > 0))
            pos = np.stack([x, y, z], 1)
            col = theme.grass[None, :] * (.45 + .75 * noise3(pos, .8) * (.5 + y[:, None] * 1.2))[:, None] if False else \
                theme.grass[None, :] * (.4 + .9 * noise3(pos, .8) + y * .7)[:, None]
            buf.add(pos, np.tile([0, 1, 0], (n, 1)), L, K_GRASS, lvl_s(L) * (1.0 if L else .9), col)
    # ---- muri: facce esposte
    faces = []
    for (dj, di, nx, nz, name) in ((-1, 0, 0, 1, 'N'), (1, 0, 0, -1, 'S'), (0, -1, 1, 0, 'W'), (0, 1, -1, 0, 'E')):
        tj = np.arange(h)[:, None] + dj; ti = np.arange(w)[None, :] + di
        valid = (tj >= 0) & (tj < h) & (ti >= 0) & (ti < w)
        nb = np.ones((h, w), bool)
        nb[valid] = grid[tj.repeat(w, 1)[valid], ti.repeat(h, 0)[valid]] == T_WALL
        sel = np.argwhere(walk & nb)
        if not len(sel):
            continue
        j, i = sel[:, 0], sel[:, 1]
        if name == 'N':
            O = np.stack([i, np.zeros(len(i)), j], 1); U = [1., 0, 0]
        elif name == 'S':
            O = np.stack([i, np.zeros(len(i)), j + 1], 1); U = [1., 0, 0]
        elif name == 'W':
            O = np.stack([i, np.zeros(len(i)), j], 1); U = [0., 0, 1]
        else:
            O = np.stack([i + 1, np.zeros(len(i)), j], 1); U = [0., 0, 1]
        faces.append((O.astype('f8'), np.tile(U, (len(i), 1)), np.tile([0., Hh, 0], (len(i), 1)), np.tile([nx, 0., nz], (len(i), 1))))
    if faces:
        O = np.concatenate([f[0] for f in faces]); U = np.concatenate([f[1] for f in faces])
        V = np.concatenate([f[2] for f in faces]); N = np.concatenate([f[3] for f in faces])
        quads(buf, O, U, V, N, K_WALL, wall_albedo(theme))
    # ---- props
    for p in (props or []):
        add_prop(buf, p, theme)
    # ---- cielo
    if theme.outdoor:
        n = 5200
        d = buf.rng.normal(size=(n, 3)); d[:, 1] = np.abs(d[:, 1]) * .8 + .08
        d /= np.linalg.norm(d, axis=1)[:, None]
        pos = d * 90 + np.array([w / 2, 0, h / 2])
        col = np.tile([.8, .8, 1.0], (n, 1)) * (.5 + .5 * buf.rng.random((n, 1)))
        buf.add(pos, -d, 0, K_STAR, 1.2, col)
    inst = buf.array()
    occ = (grid == T_WALL).astype('f4')
    return inst, occ


def add_prop(buf, p, theme):
    t = p['type']
    if t == 'box':
        x0, y0, z0, x1, y1, z1 = p['b']
        col = np.array(p.get('col', (.5, .4, .35)), 'f4')
        fn = flat(col, .3)
        faces = [
            ((x0, y1, z0), (x1 - x0, 0, 0), (0, 0, z1 - z0), (0, 1, 0)),
            ((x0, y0, z0), (x1 - x0, 0, 0), (0, y1 - y0, 0), (0, 0, -1)),
            ((x0, y0, z1), (x1 - x0, 0, 0), (0, y1 - y0, 0), (0, 0, 1)),
            ((x0, y0, z0), (0, 0, z1 - z0), (0, y1 - y0, 0), (-1, 0, 0)),
            ((x1, y0, z0), (0, 0, z1 - z0), (0, y1 - y0, 0), (1, 0, 0)),
        ]
        for o, u, v, n in faces:
            if np.linalg.norm(u) < 1e-6 or np.linalg.norm(v) < 1e-6:
                continue
            quads(buf, o, u, v, n, K_PROP, fn)
    elif t == 'cyl' or t == 'tree':
        x, z, y0, y1, r = p['x'], p['z'], p.get('y0', 0), p['y1'], p['r']
        col = np.array(p.get('col', (.35, .25, .2)), 'f4')
        for L in range(NL):
            s = lvl_s(L)
            n = max(4, int(2 * math.pi * r * (y1 - y0) / (.62 * s * s)))
            a = buf.rng.random(n) * 2 * math.pi
            y = y0 + buf.rng.random(n) * (y1 - y0)
            pos = np.stack([x + np.cos(a) * r, y, z + np.sin(a) * r], 1)
            buf.add(pos, np.stack([np.cos(a), np.zeros(n), np.sin(a)], 1), L, K_PROP, s,
                    col[None, :] * (.6 + .8 * noise3(pos, 3.0))[:, None])
        if t == 'tree':
            cr = p.get('crown', 1.6); cy = y1 + cr * .3
            for L in range(NL):
                s = lvl_s(L) * 1.3
                n = max(8, int(4 * math.pi * cr * cr / (.62 * s * s) * .5))
                d = buf.rng.normal(size=(n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]
                pos = np.array([x, cy, z]) + d * cr * np.array([1, .8, 1]) * (.7 + .3 * buf.rng.random((n, 1)))
                buf.add(pos, d, L, K_FOLI, s, np.array(p.get('leaf', (.18, .5, .28)), 'f4')[None, :] * (.5 + buf.rng.random((n, 1))))
    elif t == 'blob':   # macerie
        x, y, z, r = p['x'], p.get('y', 0), p['z'], p['r']
        col = np.array(p.get('col', (.5, .48, .5)), 'f4')
        for L in range(NL):
            s = lvl_s(L)
            n = max(6, int(2 * math.pi * r * r / (.62 * s * s) * .6))
            d = buf.rng.normal(size=(n, 3)); d[:, 1] = np.abs(d[:, 1]); d /= np.linalg.norm(d, axis=1)[:, None]
            rr = r * (.75 + .5 * noise3(d * 3, 1.0))
            pos = np.array([x, y, z]) + d * rr[:, None] * np.array([1, .6, 1])
            buf.add(pos, d, L, K_PROP, s, col[None, :] * (.5 + buf.rng.random((n, 1))))


def bake_lights(inst, occ, lamps, ambient=0.0):
    """Luci statiche pre-calcolate con LOS 2D (numpy). lamps: (x,y,z,(r,g,b),raggio,intensita)."""
    pos = inst[:, 0:3]; nrm = inst[:, 3:6]
    bake = np.zeros((len(inst), 3), 'f4') + ambient
    h, w = occ.shape
    for (lx, ly, lz, col, rad, inten) in lamps:
        d = pos - np.array([lx, ly, lz], 'f4')
        dist = np.linalg.norm(d, axis=1)
        idx = np.where((dist < rad) & (inst[:, 8] <= 5))[0]
        if not len(idx):
            continue
        dd = d[idx]; dl = dist[idx]
        nl = -dd / np.maximum(dl, 1e-4)[:, None]
        ndl = np.clip((nrm[idx] * nl).sum(1), 0, 1)
        # LOS 2D lampada -> punto
        vis = np.ones(len(idx), bool)
        steps = int(rad / .3) + 1
        for k in range(1, steps):
            tt = k * .3
            m = tt < (np.hypot(dd[:, 0], dd[:, 2]) - .3)
            if not m.any():
                break
            fr = tt / np.maximum(np.hypot(dd[:, 0], dd[:, 2]), 1e-4)
            qx = (lx + dd[:, 0] * fr).astype(int); qz = (lz + dd[:, 2] * fr).astype(int)
            ok = (qx >= 0) & (qx < w) & (qz >= 0) & (qz < h)
            blk = np.zeros(len(idx), bool)
            blk[ok] = occ[qz[ok], qx[ok]] > .5
            vis &= ~(blk & m)
        att = np.clip(1 - dl / rad, 0, 1) ** 2 * inten * (.25 + .75 * ndl)
        bake[idx] += (att * vis)[:, None] * np.array(col, 'f4')[None, :]
    inst[:, 13:16] = bake
    return inst
