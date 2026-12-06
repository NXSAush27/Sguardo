"""Creature e oggetti dinamici come nuvole di glifi (kind 7/8/9)."""
import math
import numpy as np
from . import world as W

COLORS = [(0.95, 0.80, 0.85), (0.80, 0.90, 1.0), (1.0, 0.92, 0.7), (0.85, 1.0, 0.85), (1.0, 0.8, 1.0), (0.9, 0.9, 0.9), (1.0, 0.85, 0.75)]


def _capsule(rng, a, b, r, n):
    a = np.asarray(a, 'f4'); b = np.asarray(b, 'f4')
    t = rng.random(n)[:, None]
    c = a + (b - a) * t
    d = rng.normal(size=(n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]
    return c + d * r, d


def make_child(seed, distort=1.0, idx=0):
    """Ritorna dict con punti locali, normali, gruppo (0 corpo,1 braccio sx,2 dx,3 gamba sx,4 dx,5 testa), brillantezza."""
    rng = np.random.default_rng(seed)
    parts = []
    def add(pts, nrm, grp, bright, col):
        n = len(pts)
        parts.append((pts, nrm, np.full(n, grp, 'i4'), np.full(n, bright, 'f4') if np.isscalar(bright) else bright, np.tile(np.array(col, 'f4'), (n, 1))))
    base = np.array(COLORS[idx % len(COLORS)], 'f4')
    cloth = base * np.array([.9, .75, .75])
    ln = 1.0 + .9 * distort
    # torso
    p, n = _capsule(rng, (0, .52, 0), (0, .92, 0), .12, 160); add(p, n, 0, .85, cloth)
    # testa (allungata e inclinata se distorto)
    hs = 1.0 + .7 * distort
    hp = rng.normal(size=(150, 3)); hp /= np.linalg.norm(hp, axis=1)[:, None]
    head = np.stack([hp[:, 0] * .13, hp[:, 1] * .13 * hs, hp[:, 2] * .12], 1) + np.array([0, 1.08 + .06 * distort, 0])
    add(head, hp, 5, 1.0, base)
    # occhi (molti se distorto)
    ne = 2 + int(5 * distort)
    for k in range(ne):
        if k < 2:
            ex, ey = (-.05 if k == 0 else .05), 1.10 + .06 * distort
        else:
            ex, ey = rng.uniform(-.08, .08), 1.02 + rng.uniform(0, .25) * distort
        e = np.array([ex, ey, .115]) + rng.normal(size=(14, 3)) * .012
        add(e, np.tile([0, 0, 1.], (14, 1)), 5, 2.6, (1, .95, .95) if distort < .4 or k < 2 else (1, .25, .3))
    # braccia (lunghissime se distorto)
    for g, sx in ((1, -1), (2, 1)):
        p, n = _capsule(rng, (sx * .15, .9, 0), (sx * (.22 + .1 * distort), .9 - .42 * ln, .05 * distort), .045, 90)
        add(p, n, g, .8, cloth)
    # gambe
    for g, sx in ((3, -1), (4, 1)):
        p, n = _capsule(rng, (sx * .07, .55, 0), (sx * .08, 0.02, 0), .05, 90)
        add(p, n, g, .8, cloth)
    pts = np.concatenate([a[0] for a in parts]); nrm = np.concatenate([a[1] for a in parts])
    grp = np.concatenate([a[2] for a in parts]); br = np.concatenate([a[3] for a in parts]); col = np.concatenate([a[4] for a in parts])
    return {'p': pts.astype('f4'), 'n': nrm.astype('f4'), 'g': grp, 'b': br, 'c': col, 'seed': seed}


def pose_points(tpl, pos, yaw, t, moving, frozen, distort, phase=0.0):
    """Applica animazione a gruppi e trasforma in mondo. Ritorna array istanze (n,16) kind 7."""
    p = tpl['p'].copy(); g = tpl['g']
    sw = math.sin(t * 7.0 + phase) * (0.0 if frozen else (0.55 if moving else 0.08))
    # braccia / gambe: rotazione attorno all'asse x del pivot
    def rot(mask, piv, ang):
        q = p[mask] - piv
        c, s = math.cos(ang), math.sin(ang)
        y = q[:, 1] * c - q[:, 2] * s; z = q[:, 1] * s + q[:, 2] * c
        q[:, 1], q[:, 2] = y, z
        p[mask] = q + piv
    rot(g == 1, np.array([-.15, .9, 0], 'f4'), sw * 1.2 + (0.0 if not frozen else -.5 * distort))
    rot(g == 2, np.array([.15, .9, 0], 'f4'), -sw * 1.2 + (0.0 if not frozen else .9 * distort))
    rot(g == 3, np.array([-.07, .55, 0], 'f4'), -sw)
    rot(g == 4, np.array([.07, .55, 0], 'f4'), sw)
    # testa che ruota "sbagliata"
    if distort > .05:
        m = g == 5
        a = (0.35 + 1.6 * math.sin(t * .6 + phase) if not frozen else 2.6) * distort
        c, s = math.cos(a), math.sin(a)
        q = p[m] - np.array([0, 1.0, 0], 'f4')
        x = q[:, 0] * c + q[:, 2] * s; z = -q[:, 0] * s + q[:, 2] * c
        q[:, 0], q[:, 2] = x, z
        p[m] = q + np.array([0, 1.0, 0], 'f4')
    # tremolio quando fermo (si "contiene")
    if frozen:
        p += (np.random.default_rng(int(t * 12) + tpl['seed']).random(p.shape).astype('f4') - .5) * .012 * (1 + distort)
    cy, sy = math.cos(yaw), math.sin(yaw)
    x = p[:, 0] * cy + p[:, 2] * sy; z = -p[:, 0] * sy + p[:, 2] * cy
    out = np.zeros((len(p), 16), 'f4')
    out[:, 0] = x + pos[0]; out[:, 1] = p[:, 1] + (0 if frozen else abs(math.sin(t * 7 + phase)) * .03 * moving); out[:, 2] = z + pos[1]
    nx = tpl['n'][:, 0] * cy + tpl['n'][:, 2] * sy; nz = -tpl['n'][:, 0] * sy + tpl['n'][:, 2] * cy
    out[:, 3], out[:, 4], out[:, 5] = nx, tpl['n'][:, 1], nz
    out[:, 6] = (np.arange(len(p)) * 0.6180339) % 1.0
    out[:, 8] = W.K_ENT; out[:, 9] = .07
    out[:, 10:13] = tpl['c']; out[:, 13] = tpl['b']
    return out


def beacon_points(x, z, col, t, seed=0, h=1.4, n=130):
    rng = np.random.default_rng(seed)
    a = rng.random(n) * 6.283; r = rng.random(n) ** .5 * .22
    y = ((rng.random(n) * h) + t * .35) % h
    out = np.zeros((len(a), 16), 'f4')
    out[:, 0] = x + np.cos(a + t) * r; out[:, 1] = .2 + y; out[:, 2] = z + np.sin(a + t) * r
    out[:, 4] = 1; out[:, 6] = rng.random(n); out[:, 8] = W.K_BEACON; out[:, 9] = .08
    out[:, 10:13] = col; out[:, 13] = 1.0
    return out


def door_points(tile, orient, seed):
    """Lastra di porta chiusa (spessa 1 tile, alta WALL_H): due facce."""
    i, j = tile
    rng = np.random.default_rng(seed)
    out = []
    for nx_sign in (-1, 1):
        s = .09
        nu = max(1, round(1.0 / (.62 * s))); nv = round(W.WALL_H / s)
        iu, iv = np.meshgrid((np.arange(nu) + .5) / nu, (np.arange(nv) + .5) / nv, indexing='ij')
        iu = iu.ravel(); iv = iv.ravel()
        o = np.zeros((len(iu), 16), 'f4')
        if orient == 'h':   # corridoio lungo x -> lastra nel piano x=cost, si estende in z
            o[:, 0] = i + .5 + nx_sign * .06; o[:, 2] = j + iu; o[:, 3] = nx_sign
        else:
            o[:, 2] = j + .5 + nx_sign * .06; o[:, 0] = i + iu; o[:, 5] = nx_sign
        o[:, 1] = iv * W.WALL_H
        o[:, 6] = rng.random(len(iu)); o[:, 8] = W.K_DOOR; o[:, 9] = s
        plank = np.floor(o[:, 1] / .3)
        v = .55 + .25 * np.sin(plank * 7.1) + (.2 if False else 0)
        o[:, 10:13] = np.array([.62, .42, .25], 'f4')[None, :] * v[:, None]
        o[:, 13:16] = 0.0
        out.append(o)
    return np.concatenate(out)
