"""Generatore di livelli: BSP + corridoi, porte nei punti di strozzatura con chiavi garantite raggiungibili."""
import math
from collections import deque
import numpy as np
from . import world as W
from .story import NOTES

MIN_ROOM = 5


class Level:
    pass


def _bfs(solid, start, blocked=()):
    h, w = solid.shape
    dist = np.full((h, w), -1, int)
    bl = set(blocked)
    q = deque([start]); dist[start[1], start[0]] = 0
    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < w and 0 <= ny < h and dist[ny, nx] < 0 and not solid[ny, nx] and (nx, ny) not in bl:
                dist[ny, nx] = dist[y, x] + 1
                q.append((nx, ny))
    return dist


def _carve_room(grid, r):
    x, y, w, h = r
    grid[y:y + h, x:x + w] = W.T_FLOOR


def _split(grid, rng, rect, depth, rooms, edges):
    x, y, w, h = rect
    can_v = w >= 2 * (MIN_ROOM + 2) + 1
    can_h = h >= 2 * (MIN_ROOM + 2) + 1
    if depth == 0 or not (can_v or can_h):
        rw = int(rng.integers(MIN_ROOM, max(MIN_ROOM + 1, w - 2)))
        rh = int(rng.integers(MIN_ROOM, max(MIN_ROOM + 1, h - 2)))
        rx = x + int(rng.integers(1, max(2, w - rw))); ry = y + int(rng.integers(1, max(2, h - rh)))
        r = (rx, ry, min(rw, w - 2), min(rh, h - 2))
        _carve_room(grid, r)
        rooms.append(r)
        return [len(rooms) - 1]
    vert = can_v if not can_h else (can_h if h > w * 1.2 else (can_v if w > h * 1.2 else bool(rng.integers(0, 2)) and can_v or not can_h))
    if vert and can_v:
        s = int(rng.integers(MIN_ROOM + 2, w - MIN_ROOM - 2 + 1))
        a = _split(grid, rng, (x, y, s, h), depth - 1, rooms, edges)
        b = _split(grid, rng, (x + s, y, w - s, h), depth - 1, rooms, edges)
    else:
        s = int(rng.integers(MIN_ROOM + 2, h - MIN_ROOM - 2 + 1))
        a = _split(grid, rng, (x, y, w, s), depth - 1, rooms, edges)
        b = _split(grid, rng, (x, y + s, w, h - s), depth - 1, rooms, edges)
    # connetti la coppia piu' vicina
    best = None
    for i in a:
        for j in b:
            ci = (rooms[i][0] + rooms[i][2] / 2, rooms[i][1] + rooms[i][3] / 2)
            cj = (rooms[j][0] + rooms[j][2] / 2, rooms[j][1] + rooms[j][3] / 2)
            d = abs(ci[0] - cj[0]) + abs(ci[1] - cj[1])
            if best is None or d < best[0]:
                best = (d, i, j)
    edges.append((best[1], best[2]))
    return a + b


def _corridor(grid, ra, rb, rng):
    """Corridoio a L largo 2. Ritorna lista di coppie di tile nel tratto centrale (candidati porta)."""
    ax = int(ra[0] + ra[2] // 2); ay = int(ra[1] + ra[3] // 2)
    bx = int(rb[0] + rb[2] // 2); by = int(rb[1] + rb[3] // 2)
    cands = []
    path = []
    x, y = ax, ay
    horiz_first = bool(rng.integers(0, 2))
    legs = [('h', bx), ('v', by)] if horiz_first else [('v', by), ('h', bx)]
    for kind, target in legs:
        if kind == 'h':
            step = 1 if target > x else -1
            while x != target:
                path.append((x, y, 'h')); x += step
        else:
            step = 1 if target > y else -1
            while y != target:
                path.append((x, y, 'v')); y += step
    path.append((x, y, 'h'))
    for (x, y, o) in path:
        for k in (0, 1):
            xx, yy = (x, y + k) if o == 'h' else (x + k, y)
            if 0 < yy < grid.shape[0] - 1 and 0 < xx < grid.shape[1] - 1:
                if grid[yy, xx] == W.T_WALL:
                    grid[yy, xx] = W.T_FLOOR
    for (x, y, o) in path:
        pair = [(x, y), (x, y + 1)] if o == 'h' else [(x, y), (x + 1, y)]
        cands.append((pair, o))
    return cands


def _in_room(rooms, x, y, pad=1):
    for k, (rx, ry, rw, rh) in enumerate(rooms):
        if rx - pad <= x < rx + rw + pad and ry - pad <= y < ry + rh + pad:
            return k
    return -1


def gen_indoor(cdef, rng):
    w, h = cdef['w'], cdef['h']
    grid = np.zeros((h, w), 'u1')
    rooms, edges = [], []
    _split(grid, rng, (1, 1, w - 2, h - 2), cdef.get('depth', 3), rooms, edges)
    corr = []
    for (i, j) in edges:
        corr.append(_corridor(grid, rooms[i], rooms[j], rng))
    L = Level(); L.grid = grid; L.rooms = rooms; L.corr = corr
    return L


def place_gates(L, start, exit_pt, n_gates, rng):
    grid = L.grid
    solid = (grid == W.T_WALL)
    base = _bfs(solid, start)
    cands = []
    for edge in L.corr:
        for pair, o in edge[3:-3]:
            if any(_in_room(L.rooms, x, y, 0) >= 0 for x, y in pair):
                continue
            pair = [p for p in pair if 0 <= p[0] < grid.shape[1] and 0 <= p[1] < grid.shape[0] and not solid[p[1], p[0]]]
            if len(pair) != 2:
                continue
            d = _bfs(solid, start, blocked=pair)
            if d[exit_pt[1], exit_pt[0]] < 0 and base[pair[0][1], pair[0][0]] >= 0:
                cands.append((int(base[pair[0][1], pair[0][0]]), pair, o))
    cands.sort(key=lambda c: c[0])
    chosen = []
    if cands and n_gates > 0:
        total = cands[-1][0]
        for k in range(n_gates):
            target = total * (k + 1) / (n_gates + 1)
            c = min(cands, key=lambda c: abs(c[0] - target) + (1000 if any(abs(c[0] - ch[0]) < 6 for ch in chosen) else 0))
            if c not in chosen:
                chosen.append(c)
    chosen.sort(key=lambda c: c[0])
    return chosen


def populate_rooms(L, rng, cdef, theme_kind):
    props = []; lamps = []
    for k, (rx, ry, rw, rh) in enumerate(L.rooms):
        if k == L.start_room:
            pass
        cx, cz = rx + rw / 2, ry + rh / 2
        if rng.random() < .85:
            col = [(1.0, .82, .55), (.75, .85, 1.0), (1.0, .6, .6)][int(rng.integers(0, 3))]
            lamps.append((cx, 2.7, cz, col, 8.5, float(rng.uniform(.5, 1.1)) * cdef.get('light', 1.0)))
        kind = cdef.get('room_props', 'desks')
        if kind == 'desks' and rw >= 6 and rh >= 6 and rng.random() < .7:
            for i in range(rx + 2, rx + rw - 2, 2):
                for j in range(ry + 2, ry + rh - 2, 2):
                    if rng.random() < .7 and abs(i - int(cx)) > 1 and abs(j - int(cz)) > 1:
                        props.append({'type': 'box', 'b': (i + .15, 0, j + .15, i + .95, .75, j + .75), 'col': (.55, .38, .26)})
                        L.blocked.add((i, j))
        elif kind == 'crates' and rw >= 6:
            for _ in range(int(rng.integers(2, 6))):
                i = int(rng.integers(rx + 2, rx + rw - 2)); j = int(rng.integers(ry + 2, ry + rh - 2))
                if (i, j) not in L.blocked and abs(i - int(cx)) > 1 and abs(j - int(cz)) > 1:
                    props.append({'type': 'box', 'b': (i + .1, 0, j + .1, i + .9, .9, j + .9), 'col': (.45, .36, .3)})
                    L.blocked.add((i, j))
        elif kind == 'rubble':
            for _ in range(int(rng.integers(2, 6))):
                i = rng.uniform(rx + 2, rx + rw - 2); j = rng.uniform(ry + 2, ry + rh - 2)
                if (int(i), int(j)) not in L.blocked and abs(int(i) - int(cx)) > 1 and abs(int(j) - int(cz)) > 1:
                    props.append({'type': 'blob', 'x': i, 'z': j, 'r': float(rng.uniform(.5, 1.1)), 'col': (.5, .46, .5)})
                    L.blocked.add((int(i), int(j)))
    # lampade nei corridoi
    return props, lamps


def build_indoor(cdef, rng):
    L = gen_indoor(cdef, rng)
    grid = L.grid
    h, w = grid.shape
    L.blocked = set()
    solid = grid == W.T_WALL
    # stanza di partenza = la piu' in basso a sinistra; uscita = la piu' lontana
    rooms = L.rooms
    def center(r): return (int(r[0] + r[2] // 2), int(r[1] + r[3] // 2))
    L.start_room = 0
    st = center(rooms[0])
    dist = _bfs(solid, st)
    far = max(range(len(rooms)), key=lambda k: dist[center(rooms[k])[1], center(rooms[k])[0]])
    L.exit_room = far
    ex = center(rooms[far])
    L.start = (st[0] + .5, st[1] + .5)
    gates = place_gates(L, st, ex, cdef.get('gates', 1), rng)
    L.doors = []
    for gi, (d, pair, o) in enumerate(gates):
        for (x, y) in pair:
            grid[y, x] = W.T_DOOR
        L.doors.append({'id': gi, 'tiles': pair, 'orient': o, 'key': gi, 'open': False})
    L.props, L.lamps = populate_rooms(L, rng, cdef, 'indoor')
    # lampade corridoio
    for edge in L.corr:
        for pair, o in edge[::7]:
            x, y = pair[0]
            if grid[y, x] != W.T_WALL and _in_room(rooms, x, y, 0) < 0 and rng.random() < .7:
                L.lamps.append((x + 1.0, 2.7, y + 1.0, (.8, .7, 1.0), 6.5, float(rng.uniform(.35, .7)) * cdef.get('light', 1.0)))
    return L, dist


def free_tile_in_room(L, r, rng, avoid=()):
    rx, ry, rw, rh = r
    for _ in range(60):
        i = int(rng.integers(rx, rx + rw)); j = int(rng.integers(ry, ry + rh))
        if (i, j) not in L.blocked and all(abs(i - a) + abs(j - b) > 2 for a, b in avoid) and L.grid[j, i] == W.T_FLOOR:
            return i, j
    return rx, ry


def make_level(cdef, seed):
    rng = np.random.default_rng(seed)
    kind = cdef['kind']
    L = Level()
    if kind in ('yard', 'night'):
        L = build_yard(cdef, rng)
    else:
        L, dist = build_indoor(cdef, rng)
        solid = L.grid == W.T_WALL
        rooms = L.rooms
        used = []
        L.items = []; L.enemy_spawns = []
        L.theme = cdef['theme']
        # chiavi: nella regione raggiungibile bloccando la porta k e successive
        st = (int(L.start[0]), int(L.start[1]))
        for dr in L.doors:
            blocked = []
            for d2 in L.doors[dr['id']:]:
                blocked += d2['tiles']
            reach = _bfs(solid, st, blocked=blocked)
            cand = [k for k, r in enumerate(rooms) if k != L.start_room and reach[int(r[1] + r[3] // 2), int(r[0] + r[2] // 2)] > 0 and k not in used]
            if not cand:
                cand = [k for k in range(len(rooms)) if k != L.start_room]
            k = max(cand, key=lambda k: reach[int(rooms[k][1] + rooms[k][3] // 2), int(rooms[k][0] + rooms[k][2] // 2)] + int(rng.integers(0, 10)))
            used.append(k)
            i, j = free_tile_in_room(L, rooms[k], rng)
            L.items.append({'kind': 'key', 'x': i + .5, 'z': j + .5, 'id': dr['id']})
        # pagine e note
        notes = [n for n in NOTES if n[0] in cdef.get('notes', [])]
        rest = [k for k in range(len(rooms)) if k != L.start_room and k not in used]
        rng.shuffle(rest)
        pool = rest + used + [L.start_room]
        for n, (nid, chp, typ, title, text) in enumerate(notes):
            k = pool[n % len(pool)]
            i, j = free_tile_in_room(L, rooms[k], rng)
            L.items.append({'kind': typ, 'x': i + .5, 'z': j + .5, 'id': nid})
        for n in range(cdef.get('batteries', 2)):
            k = int(rng.integers(0, len(rooms)))
            i, j = free_tile_in_room(L, rooms[k], rng)
            L.items.append({'kind': 'battery', 'x': i + .5, 'z': j + .5, 'id': 'b%d' % n})
        # nemici
        cand = [k for k in range(len(rooms)) if k != L.start_room]
        for n in range(cdef.get('enemies', 3)):
            k = cand[int(rng.integers(0, len(cand)))]
            i, j = free_tile_in_room(L, rooms[k], rng)
            L.enemy_spawns.append((i + .5, j + .5))
        # uscita
        ex = L.rooms[L.exit_room]
        ei, ej = free_tile_in_room(L, ex, rng)
        L.exit = (ei + .5, ej + .5)
        L.lamps.append((L.exit[0], 2.7, L.exit[1], (.7, 1.0, .8), 9, 1.2))
    if kind not in ('yard', 'night'):
        solid = (L.grid == W.T_WALL)
        for (i, j) in L.blocked:
            solid[j, i] = True
        reach = _bfs(solid, (int(L.start[0]), int(L.start[1])))
        ok_tiles = np.argwhere((reach >= 0) & (L.grid == W.T_FLOOR))
        def fix(x, z):
            if reach[int(z), int(x)] >= 0:
                return x, z
            j, i = ok_tiles[int(rng.integers(0, len(ok_tiles)))]
            return i + .5, j + .5
        for it in L.items:
            it['x'], it['z'] = fix(it['x'], it['z'])
        L.enemy_spawns = [fix(x, z) for (x, z) in L.enemy_spawns]
        L.exit = fix(*L.exit)
    L.cdef = cdef
    return L


def build_yard(cdef, rng):
    w, h = cdef['w'], cdef['h']
    grid = np.zeros((h, w), 'u1')
    grid[2:h - 1, 1:w - 1] = W.T_GRASS
    L = Level(); L.grid = grid; L.rooms = []; L.blocked = set(); L.corr = []
    L.props = []; L.lamps = []; L.doors = []; L.items = []; L.enemy_spawns = []
    L.theme = cdef['theme']
    night = cdef['kind'] == 'night'
    # edificio a nord (fascia di muro) con porta
    bx0, bx1 = w // 2 - 7, w // 2 + 7
    grid[1:5, bx0:bx1] = W.T_WALL
    L.door_tile = (w // 2, 5)
    # alberi, recinzioni, altalena
    trees = []
    for _ in range(cdef.get('trees', 40)):
        i = int(rng.integers(2, w - 2)); j = int(rng.integers(7, h - 3))
        if (i, j) in L.blocked or abs(i - w // 2) < 3 and j < 12:
            continue
        trees.append((i, j)); L.blocked.add((i, j))
        L.props.append({'type': 'tree', 'x': i + .5, 'z': j + .5, 'y1': 2.4, 'r': .22, 'crown': float(rng.uniform(1.2, 1.9))})
    # massi / lapidi bassi
    for _ in range(cdef.get('stones', 6)):
        i = int(rng.integers(3, w - 3)); j = int(rng.integers(8, h - 3))
        if (i, j) in L.blocked:
            continue
        L.blocked.add((i, j))
        L.props.append({'type': 'blob', 'x': i + .5, 'z': j + .5, 'r': .5, 'col': (.5, .5, .55)})
    L.start = (w / 2 + .5, h - 4.5)
    L.stone_tiles = []
    return L
