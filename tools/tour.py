import sys, os, time
sys.path.insert(0, os.path.dirname(__file__))
from bot import *
from sguardo.chapters import CHAPTER_DEFS
from sguardo import levelgen as G
import numpy as np
rows = []
for idx in range(8):
    t = time.time()
    g.load_chapter(idx)
    g.state = 'play'
    L = g.L
    st = (int(L.start[0]), int(L.start[1]))
    solid = g.solid.copy()
    for d in g.doors: pass
    d = G._bfs(g.L.grid == 0, st)
    ex = L.exit
    reach = (d[int(ex[1]), int(ex[0])] >= 0) if ex else None
    items_ok = all(d[int(i['z']), int(i['x'])] >= 0 for i in g.items)
    en_ok = all(d[int(e.z), int(e.x)] >= 0 for e in g.enemies)
    print(idx, CHAPTER_DEFS[idx]['name'] if 'name' in CHAPTER_DEFS[idx] else CHAPTER_DEFS[idx]['kind'], 'inst', g.R.n_static, 'rooms', len(L.rooms), 'doors', len(L.doors), 'exit_reach', reach, 'items_ok', items_ok, 'enemies_ok', en_ok, 'load', round(time.time() - t, 1))
    g.flash_on = True; g.battery = 1
    g.f = 1.0
    step(5, open=True)
    snap(f'c{idx}')
