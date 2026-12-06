"""Bot che gioca davvero: cammina lungo i percorsi BFS, raccoglie, apre porte, esce, e arriva al finale."""
import sys, os, math, time
sys.path.insert(0, os.path.dirname(__file__))
from bot import *
from sguardo import levelgen as G
from sguardo.chapters import CHAPTER_DEFS

def walk_to(tx, tz, max_s=240, enemies=True, tol=1.0):
    t = 0
    solid = g.solid
    while t < max_s * 30:
        if g.state == 'note':
            g.update(1 / 30, dict(interact_p=True)); g.update(1 / 30, dict(interact_p=True)); t += 2; continue
        if g.state == 'dead':
            g.update(1 / 30, {}); t += 1; continue
        if g.state != 'play':
            return False
        d = G._bfs(solid, (int(tx), int(tz)))
        i, j = int(g.px), int(g.pz)
        if math.hypot(g.px - tx, g.pz - tz) < tol:
            return True
        best = (d[j, i], 0, 0)
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ni, nj = i + di, j + dj
            if 0 <= ni < d.shape[1] and 0 <= nj < d.shape[0] and d[nj, ni] >= 0 and d[nj, ni] < best[0]:
                best = (d[nj, nj if False else ni], di, dj)
        # puntamento al centro della cella successiva
        gx, gz = (i + best[1] + .5, j + best[2] + .5) if (best[1] or best[2]) else (tx, tz)
        if d[j, i] <= 1:
            gx, gz = tx, tz
        g.yaw = math.atan2(gx - g.px, -(gz - g.pz)); g.pitch = 0
        # apri porte davanti
        inp = dict(move=(0, 1), look=(0, 0), open=False, interact_p=(t % 6 == 0))
        g.update(1 / 30, inp); t += 1
    return False

def play_chapter(idx, enemies=True):
    g.begin_chapter(idx) if g.state != 'card' else None
    for _ in range(600):
        g.update(1 / 30, dict(interact_p=False))
        if g.state == 'play': break
    L = g.L
    if not enemies: g.enemies = []
    cd = g.cdef
    # chiavi e porte in ordine
    for it in sorted([i for i in g.items if i['kind'] == 'key'], key=lambda i: str(i['id'])):
        ok = walk_to(it['x'], it['z'])
        if not ok: print('   !! non raggiungo chiave', it['id']); return False
        g.update(1 / 30, dict(interact_p=True))
        # prova ad aprire porte con quella chiave
        for dr in g.doors:
            if dr['key'] in g.inv_keys and not dr['open']:
                ti, tj = dr['tiles'][0]
                # avvicinati a una cella adiacente raggiungibile
                g.inv_keys = g.inv_keys
                walk_to(ti + .5, tj + .5, tol=1.2)
                g.yaw = math.atan2(ti + .5 - g.px, -(tj + .5 - g.pz))
                g.update(1 / 30, dict(interact_p=True))
    for it in g.items:
        if not it['taken'] and it['kind'] in ('page', 'note', 'battery'):
            if not walk_to(it['x'], it['z']): print('   !! non raggiungo', it['kind'], it['id']); return False
            g.yaw = math.atan2(it['x'] - g.px, -(it['z'] - g.pz))
            g.update(1 / 30, dict(interact_p=True)); g.update(1 / 30, dict(interact_p=True))
            while g.state == 'note':
                g.note_t = 99; g.update(1 / 30, dict(interact_p=True))
    print('   need met:', g.need_met(), 'pages', g.pages, 'journal', len(g.journal))
    ex = L.exit
    ok = walk_to(ex[0], ex[1], tol=1.2)
    for _ in range(40):
        if g.state != 'play': break
        g.update(1 / 30, dict(move=(0, 1)))
    return ok

if __name__ == '__main__':
    g.start_new()
    for idx in range(7):
        t = time.time()
        for _ in range(900):
            g.update(1 / 30, {})
            if g.state == 'play': break
        print('capitolo', idx, g.cdef['kind'], 'stato', g.state, 'ch', g.chapter)
        ok = play_chapter(idx, enemies=False) or g.chapter == idx + 1
        print('  esito', ok, 'ora cap', g.chapter, 'stato', g.state, round(time.time() - t, 1), 's')
        if not ok: break
    # finale
    for _ in range(900):
        g.update(1 / 30, {})
        if g.state == 'play': break
    print('finale stato', g.state, 'chapter', g.chapter, 'fin', g.fin and g.fin['phase'])
    for k in range(30 * 400):
        g.update(1 / 30, dict(move=(0, 0), open=False))
        if k % 1500 == 0: print('  t', k // 30, g.fin and (g.fin['phase'], g.fin['arrived']), g.state)
        if g.fin and g.fin['phase'] == 'choice' and k % 20 == 0: snap('final_choice'); break
        if g.fin and g.fin['phase'] == 'touch' and k % 40 == 0: snap('final_touch')
        if g.state in ('endA', 'endB'): break
    print('fase', g.fin and g.fin['phase'])
    for _ in range(30 * 6): g.update(1 / 30, dict(open=True))
    print('stato fine', g.state)
    for _ in range(30 * 10): g.update(1 / 30, {})
    snap('end_screen')
