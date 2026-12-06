"""Logica di gioco: stato, occhio, nemici, oggetti, capitoli, finale, UI."""
import os, json, math, random
from collections import deque
import numpy as np
import pygame

from . import world as W, levelgen as G, entities as E, story as S, glyphs
from .chapters import CHAPTER_DEFS
from .render import Renderer

SAVE_PATH = os.path.join(os.path.expanduser('~'), '.sguardo', 'save.json')
EYE_H = 1.6


def sstep(a, b, x):
    x = max(0.0, min(1.0, (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


def lerp(a, b, t):
    return a + (b - a) * t


class Enemy:
    def __init__(self, i, x, z, tpl):
        self.i, self.x, self.z, self.tpl = i, x, z, tpl
        self.yaw = 0.0; self.frozen = False; self.moving = False; self.d = 99.0
        self.target = None; self.tdist = None; self.twait = 0.0; self.giggle = random.uniform(3, 9)
        self.arrived = False; self.slot = 0.0; self.phase = random.uniform(0, 6)


class Game:
    def __init__(self, ctx, size, audio, start_state='title'):
        self.ctx = ctx; self.size = size; self.audio = audio
        self.R = Renderer(ctx, size)
        self.time = 0.0; self.state = start_state
        self.ui_font = {}
        self.ui = pygame.Surface(size, pygame.SRCALPHA)
        self.ui_key = None
        self.save = self.load_save()
        self.chapter = 0; self.L = None
        self.journal = list(self.save.get('journal', []))
        self.deaths = 0
        self.sub = ''; self.sub_t = 0.0
        self.shown = set()
        self.note = None; self.note_t = 0.0
        self.card = None; self.card_t = 0.0
        self.f = 0.0; self.att = 0.0; self.forced = 0.0; self.hunt = 0.0
        self.glitch = 0.0; self.wflash = 0.0; self.fade = 0.0; self.fade_col = 0.0
        self.dead_t = 0.0; self.shake = 0.0
        self.px = self.pz = 0.0; self.yaw = 0.0; self.pitch = 0.0
        self.walk = 0.0; self.step_t = 0.0; self.beat_t = 1.0
        self.flash_on = False; self.battery = 1.0
        self.inv_keys = set(); self.pages = 0
        self.enemies = []; self.items = []; self.doors = []
        self.lock_move = False; self.fin = None
        self.title_menu = 0; self.journal_sel = 0; self.menu_t = 0.0
        self.end_t = 0.0; self.end_kind = None
        self.eye_kind = 0.0
        self.flow = None; self.flow_t = 0.0
        self.msg = ''; self.msg_t = 0.0; self.prompt = None; self.moving = False; self.ping_t = 3.0
        self.touch = False
        self.load_chapter(0, preview=True)

    # ------------------------------------------------------------ salvataggio
    def load_save(self):
        try:
            with open(SAVE_PATH) as f:
                return json.load(f)
        except Exception:
            return {}

    def write_save(self):
        try:
            os.makedirs(os.path.dirname(SAVE_PATH), exist_ok=True)
            with open(SAVE_PATH, 'w') as f:
                json.dump({'chapter': self.chapter, 'journal': self.journal, 'deaths': self.deaths}, f)
        except Exception:
            pass

    # ------------------------------------------------------------ livelli
    def font(self, size, bold=True):
        key = (size, bold)
        if key not in self.ui_font:
            self.ui_font[key] = glyphs.make_font(size, bold)
        return self.ui_font[key]

    def load_chapter(self, idx, preview=False):
        cdef = CHAPTER_DEFS[idx]
        self.chapter = idx; self.cdef = cdef
        L = G.make_level(cdef, cdef['seed'])
        rng = np.random.default_rng(cdef['seed'] + 5)
        self.finish_level(L, cdef, rng)
        theme = cdef['theme']
        inst, occ = W.build_level_geometry(L.grid, theme, cdef['seed'], L.props)
        inst = W.bake_lights(inst, occ, L.lamps, 0.0)
        self.L = L
        self.occ = occ.copy()
        self.solid = (L.grid == W.T_WALL)
        for (i, j) in L.blocked:
            self.solid[j, i] = True
        self.doors = []
        for d in L.doors:
            dd = dict(d); dd['pts'] = np.concatenate([E.door_points(t, d['orient'], k + 7 * (d['id'] if isinstance(d['id'], int) else 99)) for k, t in enumerate(d['tiles'])])
            self.doors.append(dd)
            for (i, j) in d['tiles']:
                self.occ[j, i] = 1.0; self.solid[j, i] = True
        self.R.set_static(inst)
        self.R.set_occ(self.occ)
        self.items = [dict(it, taken=False) for it in L.items]
        self.inv_keys = set(); self.pages = 0
        tpls = [E.make_child(100 + k, 1.0, k) for k in range(7)]
        self.enemies = []
        for k, (x, z) in enumerate(L.enemy_spawns):
            self.enemies.append(Enemy(k, x, z, tpls[k % 7]))
        self.px, self.pz = L.start
        self.yaw = getattr(L, 'start_yaw', 0.0); self.pitch = 0.0
        self.f = 0.0; self.att = 0.0 if not cdef.get('finale') else 0.0
        self.forced = 0.0; self.hunt = 0.0
        self.battery = 1.0; self.flash_on = False
        self.lock_move = False; self.fin = None
        if cdef.get('finale') and not preview:
            self.setup_finale()
        self.flow = None
        self.eye_kind = 0.0

    def finish_level(self, L, cdef, rng):
        kind = cdef['kind']
        if kind in ('yard', 'night'):
            w, h = cdef['w'], cdef['h']
            g = L.grid
            L.items = []; L.enemy_spawns = []; L.doors = []
            L.start_yaw = 0.0
            if kind == 'yard':
                cx = w // 2
                g[1:4, cx - 1:cx + 1] = W.T_FLOOR
                g[4, cx - 1:cx + 1] = W.T_DOOR
                L.doors.append({'id': 'main', 'tiles': [(cx - 1, 4), (cx, 4)], 'orient': 'v', 'key': 'main', 'open': False})
                L.exit = (cx, 2.0)
                L.lamps.append((cx, 2.6, 2.0, (.8, 1.0, .9), 7, 1.4))
                L.start = (w / 2 + .5, h - 5.5)
                stones = [p for p in L.props if p['type'] == 'blob']
                far = max(stones, key=lambda p: math.hypot(p['x'] - cx, p['z'] - 6))
                L.items.append({'kind': 'key', 'x': far['x'] + .8, 'z': far['z'] + .3, 'id': 'main'})
                notes = {'n01': (L.start[0] - 4, L.start[1] - 3), 'n02': (cx + 7, 12)}
                for nid, (x, z) in notes.items():
                    L.items.append({'kind': 'note', 'x': x, 'z': z, 'id': nid})
                L.items.append({'kind': 'note', 'x': far['x'] - .8, 'z': far['z'] + .8, 'id': 'n03'})
                # tre lampioni freddi
                for (lx, lz) in ((cx - 9, 12), (cx + 10, 22), (cx - 4, 30)):
                    L.lamps.append((lx, 3.0, lz, (.6, .75, 1.0), 10, .8))
                for _ in range(cdef['enemies']):
                    for t in range(50):
                        x = rng.uniform(4, w - 4); z = rng.uniform(10, h - 4)
                        if math.hypot(x - L.start[0], z - L.start[1]) > 16 and (int(x), int(z)) not in L.blocked:
                            L.enemy_spawns.append((x, z)); break
            else:
                L.start = (w / 2 + .5, 9.0); L.start_yaw = 0.0
                L.exit = None
                for k in range(7):
                    L.enemy_spawns.append((6 + k * (w - 12) / 6.0, h - 3.0 - (k % 2) * 1.5))
                for (lx, lz) in ((w / 2, 12), (w / 2 - 10, 24), (w / 2 + 10, 24)):
                    L.lamps.append((lx, 3.2, lz, (.7, .8, 1.0), 12, 1.0))
        else:
            sx, sz = int(L.start[0]), int(L.start[1])
            best = (-1, 0.0)
            for yaw, (dx, dz) in ((0.0, (0, -1)), (math.pi / 2, (1, 0)), (math.pi, (0, 1)), (-math.pi / 2, (-1, 0))):
                n = 0
                while 0 <= sx + dx * (n + 1) < L.grid.shape[1] and 0 <= sz + dz * (n + 1) < L.grid.shape[0] and L.grid[sz + dz * (n + 1), sx + dx * (n + 1)] != W.T_WALL:
                    n += 1
                if n > best[0]:
                    best = (n, yaw)
            L.start_yaw = best[1]
        L.blocked = getattr(L, 'blocked', set())

    # ------------------------------------------------------------ utilita'
    def say(self, text, secs=4.0):
        self.sub = text; self.sub_t = secs

    def hint(self, key, text=None, secs=4.0):
        if key in self.shown:
            return
        self.shown.add(key)
        self.say(text or S.HINTS[key], secs)

    def los(self, x0, z0, x1, z1):
        dx, dz = x1 - x0, z1 - z0
        dist = math.hypot(dx, dz)
        n = int(dist / .3)
        h, w = self.occ.shape
        for k in range(1, n):
            t = k / max(n, 1)
            i = int(x0 + dx * t); j = int(z0 + dz * t)
            if 0 <= i < w and 0 <= j < h and self.occ[j, i] > .5:
                return False
        return True

    def blocked_at(self, x, z):
        i, j = int(math.floor(x)), int(math.floor(z))
        h, w = self.solid.shape
        if i < 0 or j < 0 or i >= w or j >= h:
            return True
        return bool(self.solid[j, i])

    def try_move(self, dx, dz, r=.3):
        nx = self.px + dx
        if not any(self.blocked_at(nx + sx * r, self.pz + sz * r) for sx in (-1, 1) for sz in (-1, 1)):
            self.px = nx
        nz = self.pz + dz
        if not any(self.blocked_at(self.px + sx * r, nz + sz * r) for sx in (-1, 1) for sz in (-1, 1)):
            self.pz = nz

    def lis(self):
        return (self.px, self.pz, self.yaw)

    def play(self, name, pos=None, vol=1.0):
        self.audio.play(name, pos, self.lis() if pos else None, vol)

    # ------------------------------------------------------------ flusso
    def start_new(self):
        self.save = {}
        self.journal = []; self.deaths = 0; self.shown = set()
        self.begin_chapter(0)

    def continue_game(self):
        self.save = self.load_save()
        self.journal = list(self.save.get('journal', [])); self.deaths = self.save.get('deaths', 0)
        self.begin_chapter(int(self.save.get('chapter', 0)))

    def begin_chapter(self, idx):
        self.pending = idx
        self.state = 'card_load'; self.card_t = 0.0
        self.card = S.CHAPTERS_TEXT[idx]
        self.fade = 1.0; self.fade_col = 0.0

    def setup_finale(self):
        L = self.L
        self.fin = dict(phase='wait', arrived=0, t=0.0, voice=8.0, hold=0.0, rest=0.0, touch=0, white=0.0)
        self.lock_move = True
        slots = np.linspace(-1.0, 1.0, 7)
        for k, e in enumerate(self.enemies):
            e.tpl = E.make_child(300 + k, .8, k)
            e.slot = slots[k]
        self.say(S.FINAL_LINES[0], 6)

    def tag(self):
        if self.state != 'play':
            return
        self.state = 'dead'; self.dead_t = 0.0; self.deaths += 1
        self.audio.play('scare'); self.audio.play('giggle', vol=1.0)
        self.say(random.choice(S.HINTS['tag']), 2.4)
        self.f = 0.0

    def respawn(self):
        L = self.L
        self.px, self.pz = L.start
        self.att = 0.0; self.forced = 0.0; self.hunt = 0.0; self.f = 0.0
        for e in self.enemies:
            for _ in range(60):
                i = random.randrange(2, self.solid.shape[1] - 2); j = random.randrange(2, self.solid.shape[0] - 2)
                if not self.solid[j, i] and math.hypot(i - self.px, j - self.pz) > 26:
                    e.x, e.z = i + .5, j + .5; break
            e.target = None
        self.state = 'play'
        self.say(random.choice(S.HINTS['dead']), 3.5)

    def finish_chapter(self):
        nxt = self.chapter + 1
        if nxt >= len(CHAPTER_DEFS):
            return
        self.chapter = nxt
        self.write_save()
        self.begin_chapter(nxt)

    # ------------------------------------------------------------ update
    def update(self, dt, inp):
        self.time += dt
        if self.sub_t > 0:
            self.sub_t -= dt
        self.glitch = max(0.0, self.glitch - dt * .8)
        self.wflash = max(0.0, self.wflash - dt * 1.4)
        st = self.state
        if st == 'title':
            self.update_title(dt, inp)
        elif st == 'card_load':
            self.card_t += dt
            if self.card_t > .15:
                self.load_chapter(self.pending)
                self.card_t = 0.0; self.state = 'card'
        elif st == 'card':
            self.card_t += dt
            self.fade = 1.0 if self.card_t < 7.0 else max(0.0, 1.0 - (self.card_t - 7.0) / 1.5)
            if inp.get('interact_p') and self.card_t > 1.5 and self.card_t < 7.0:
                self.card_t = 7.0
            if self.card_t >= 8.5:
                self.fade = 0.0; self.state = 'play'
                self.after_card()
        elif st == 'play':
            self.update_play(dt, inp)
        elif st == 'note':
            self.note_t += dt
            if inp.get('interact_p') or inp.get('esc_p'):
                full = len(self.note[1])
                if self.note_t * 40 < full and inp.get('interact_p'):
                    self.note_t = full / 40.0
                else:
                    self.state = 'play'
        elif st == 'journal':
            self.update_journal(inp)
        elif st == 'pause':
            if inp.get('esc_p') or inp.get('enter_p'):
                self.state = 'play'
            if inp.get('q_p'):
                self.to_title()
        elif st == 'dead':
            self.dead_t += dt
            self.glitch = 1.0
            if self.dead_t > 3.0:
                self.respawn()
        elif st in ('endA', 'endB'):
            self.end_t += dt
            if self.end_t > 55 and (inp.get('interact_p') or inp.get('enter_p')):
                self.to_title()
        self.update_audio(dt)

    def after_card(self):
        if self.chapter == 0:
            self.hint('start')
        if self.cdef.get('finale'):
            pass

    def to_title(self):
        self.state = 'title'; self.menu_t = 0.0; self.fade = 0.0
        self.load_chapter(0, preview=True)
        self.att = .7; self.f = 0.0; self.lock_move = False

    def update_title(self, dt, inp):
        self.menu_t += dt
        self.att = .65 + .2 * math.sin(self.time * .5)
        self.yaw = self.time * .06; self.pitch = -.05
        self.px, self.pz = self.L.start[0] + math.cos(self.time * .1) * 3, self.L.start[1] - 8 + math.sin(self.time * .13) * 3
        self.f = .0
        if inp.get('up_p') or inp.get('down_p'):
            self.title_menu = (self.title_menu + 1) % 2 if os.path.exists(SAVE_PATH) else 0
        if inp.get('enter_p') or inp.get('interact_p'):
            self.audio.play('thud')
            if self.title_menu == 1 and os.path.exists(SAVE_PATH):
                self.continue_game()
            else:
                self.start_new()
        if inp.get('c_p') and os.path.exists(SAVE_PATH):
            self.continue_game()

    def update_journal(self, inp):
        ids = self.journal
        if inp.get('esc_p') or inp.get('tab_p'):
            self.state = 'play'; return
        if ids:
            if inp.get('up_p'):
                self.journal_sel = (self.journal_sel - 1) % len(ids)
            if inp.get('down_p'):
                self.journal_sel = (self.journal_sel + 1) % len(ids)
            if inp.get('interact_p') or inp.get('enter_p'):
                self.open_note(ids[self.journal_sel], from_journal=True)

    def open_note(self, nid, from_journal=False):
        n = next((x for x in S.NOTES if x[0] == nid), None)
        if not n:
            return
        self.note = (n[3], n[4]); self.note_t = 0.0; self.state = 'note'
        self.audio.play('paper')
        if nid not in self.journal:
            self.journal.append(nid)
            self.write_save()

    # ------------------------------------------------------------ gioco
    def need_met(self):
        need = self.cdef['need']
        if need[0] == 'pages':
            return self.pages >= need[1]
        if need[0] == 'notes':
            return all(n in self.journal for n in need[1])
        if need[0] == 'key':
            return True
        return False

    def objective_text(self):
        need = self.cdef['need']
        if self.cdef.get('finale'):
            return ''
        if need[0] == 'pages':
            return f"Pagine del registro: {self.pages}/{need[1]}"
        if need[0] == 'notes':
            got = sum(1 for n in need[1] if n in self.journal)
            return f"Documenti trovati: {got}/{len(need[1])}"
        if need[0] == 'key':
            return "Trova la chiave. Entra nella scuola."
        return ''

    def update_play(self, dt, inp):
        if inp.get('esc_p'):
            self.state = 'pause'; return
        if inp.get('tab_p'):
            self.state = 'journal'; self.journal_sel = max(0, len(self.journal) - 1); return
        cd = self.cdef
        # sguardo
        self.yaw += inp.get('look', (0, 0))[0] * .0024
        self.pitch = max(-1.2, min(1.2, self.pitch - inp.get('look', (0, 0))[1] * .0024))
        want = inp.get('open', False) and self.forced <= 0
        if want and 'opened' not in self.shown and not self.cdef.get('finale'):
            self.hint('opened')
        self.f = max(0.0, min(1.0, self.f + (dt / .30 if want else -dt / .16)))
        # movimento
        mx, mz = inp.get('move', (0, 0))
        ml = math.hypot(mx, mz)
        if ml > 1:
            mx /= ml; mz /= ml; ml = 1
        spd = 3.3 * (1 - .32 * self.f) * ml
        if self.lock_move:
            spd = 0
        fx, fz = math.sin(self.yaw), -math.cos(self.yaw)
        rx, rz = math.cos(self.yaw), math.sin(self.yaw)
        self.try_move((fx * mz + rx * mx) * (spd / max(ml, .001)) * dt, (fz * mz + rz * mx) * (spd / max(ml, .001)) * dt) if spd > 0 else None
        self.moving = spd > .1
        if self.moving:
            self.walk += dt * 8.0
            self.step_t -= dt
            if self.step_t <= 0:
                self.step_t = .52 - .08 * (1 - self.f)
                self.audio.play('step%d' % random.randrange(3), vol=.35)
        # torcia
        if inp.get('flash_p') and self.battery > 0.01:
            self.flash_on = not self.flash_on
            self.audio.play('tick')
            self.hint('light', secs=3)
        if self.flash_on:
            self.battery -= dt / (260.0 / cd.get('drain', 1.0))
            if self.battery <= .15:
                self.hint('battery', secs=3)
            if self.battery <= 0:
                self.battery = 0; self.flash_on = False
        # enemies / eye
        self.update_enemies(dt)
        # attenzione
        seen = sum(1 for e in self.enemies if e.frozen)
        gain = cd.get('eye_gain', 1.0)
        if cd.get('finale'):
            self.att = max(0.0, self.att + (0.05 if self.f > .5 else -.08) * dt)
            self.att = min(self.att, .55)
        elif self.f > .5:
            self.att += (.17 + .05 * min(seen, 3)) * gain * dt
        else:
            self.att -= .13 * dt
        self.att = max(0.0, min(1.0, self.att))
        if self.att > .55 and not cd.get('finale'):
            self.hint('warn')
        if self.att >= 1.0 and self.forced <= 0 and not cd.get('finale'):
            self.forced = 4.5; self.att = .6; self.hunt = 8.0; self.glitch = 1.0; self.shake = 1.0
            self.say(S.HINTS['blink'], 3.5)
            self.audio.play('scare', vol=.6)
        if self.forced > 0:
            self.forced -= dt
        # oggetti / porte
        self.update_interact(dt, inp)
        # uscita
        if self.L.exit and not cd.get('finale'):
            ex, ez = self.L.exit
            if math.hypot(self.px - ex, self.pz - ez) < 1.6:
                if self.need_met():
                    self.finish_chapter()
                else:
                    self.hint('exit_locked' + str(self.pages), S.HINTS['exit_locked'], 3.0)
        if cd.get('finale'):
            self.update_finale(dt, inp)

    def visible_to_player(self, e):
        dx, dz = e.x - self.px, e.z - self.pz
        d = math.hypot(dx, dz)
        if d > 16:
            return False
        fx, fz = math.sin(self.yaw), -math.cos(self.yaw)
        if (dx * fx + dz * fz) / max(d, .001) < .62:
            return False
        return self.los(self.px, self.pz, e.x, e.z)

    def update_enemies(self, dt):
        cd = self.cdef
        L = self.L
        t = self.time
        solid = self.solid
        ptile = (int(self.px), int(self.pz))
        self.flow_t -= dt
        if (self.flow is None or self.flow_t <= 0) and not cd.get('finale'):
            self.flow = G._bfs(solid, ptile); self.flow_t = .4
        sound_only = cd.get('sound_only')
        for e in self.enemies:
            e.d = math.hypot(self.px - e.x, self.pz - e.z)
            if sound_only:
                e.frozen = not self.moving
            else:
                e.frozen = self.f > .6 and self.visible_to_player(e)
            e.moving = False
            if cd.get('finale'):
                self.step_child(e, dt); continue
            if not e.frozen:
                hunt = self.att > .4 or self.hunt > 0 or e.d < (13 if self.flash_on else 9)
                base = cd['speed'] * (1 + .7 * self.att + (.25 if self.hunt > 0 else 0))
                stut = .25 + .75 * sstep(-.2, .8, math.sin(t * 2.4 + e.phase))
                if hunt and self.flow is not None and self.flow[int(e.z), int(e.x)] >= 0:
                    self.step_along(e, self.flow, base * stut, dt)
                    if e.d < 3 and self.los(e.x, e.z, self.px, self.pz):
                        self.step_direct(e, self.px, self.pz, base * stut * 1.1, dt)
                else:
                    e.twait -= dt
                    if e.target is None or e.twait <= 0 or (int(e.x), int(e.z)) == e.target:
                        for _ in range(30):
                            i = random.randrange(2, solid.shape[1] - 2); j = random.randrange(2, solid.shape[0] - 2)
                            if not solid[j, i]:
                                e.target = (i, j); e.tdist = G._bfs(solid, e.target); e.twait = 14; break
                    if e.tdist is not None and e.tdist[int(e.z), int(e.x)] >= 0:
                        self.step_along(e, e.tdist, base * .55 * stut, dt)
                e.giggle -= dt
                if e.giggle <= 0 and e.d < 22:
                    e.giggle = random.uniform(4, 9)
                    self.play('giggle', (e.x, e.z), .7)
                if e.d < .95 and self.state == 'play':
                    self.tag(); return

    def step_along(self, e, dist, speed, dt):
        i, j = int(e.x), int(e.z)
        best = (dist[j, i], 0, 0)
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            ni, nj = i + di, j + dj
            if 0 <= ni < dist.shape[1] and 0 <= nj < dist.shape[0] and dist[nj, ni] >= 0 and dist[nj, ni] < best[0]:
                if di and dj and (self.solid[j, ni] or self.solid[nj, i]):
                    continue
                best = (dist[nj, ni], di, dj)
        if best[1] == 0 and best[2] == 0:
            return
        self.step_direct(e, i + best[1] + .5, j + best[2] + .5, speed, dt)

    def step_direct(self, e, tx, tz, speed, dt):
        dx, dz = tx - e.x, tz - e.z
        d = math.hypot(dx, dz)
        if d < 1e-3:
            return
        e.x += dx / d * speed * dt; e.z += dz / d * speed * dt
        e.yaw = math.atan2(dx, dz) + math.pi * 0 ; e.moving = True

    # --- oggetti, porte
    def update_interact(self, dt, inp):
        self.prompt = None
        fx, fz = math.sin(self.yaw), -math.cos(self.yaw)
        best = None
        for it in self.items:
            if it['taken']:
                continue
            dx, dz = it['x'] - self.px, it['z'] - self.pz
            d = math.hypot(dx, dz)
            if d < 1.9 and (dx * fx + dz * fz) / max(d, .01) > .35:
                if best is None or d < best[0]:
                    best = (d, 'item', it)
        for dr in self.doors:
            if dr['open']:
                continue
            for (i, j) in dr['tiles']:
                dx, dz = i + .5 - self.px, j + .5 - self.pz
                d = math.hypot(dx, dz)
                if d < 2.2 and (dx * fx + dz * fz) / max(d, .01) > .3:
                    if best is None or d < best[0]:
                        best = (d, 'door', dr)
        if best:
            kind, obj = best[1], best[2]
            if kind == 'item':
                label = {'key': 'Chiave', 'page': 'Pagina del registro', 'note': 'Documento', 'battery': 'Batteria'}[obj['kind']]
                self.prompt = f"[E] {label}"
                self.hint('item', secs=3)
                if inp.get('interact_p'):
                    self.pick(obj)
            else:
                has = obj['key'] in self.inv_keys
                self.prompt = "[E] Apri porta" if has else "Porta chiusa a chiave"
                if inp.get('interact_p'):
                    if has:
                        self.open_door(obj)
                    else:
                        self.audio.play('thud'); self.hint('door', secs=2.5)

    def open_door(self, dr):
        dr['open'] = True
        for (i, j) in dr['tiles']:
            self.occ[j, i] = 0.0; self.solid[j, i] = False
        self.R.set_occ(self.occ)
        self.audio.play('creak')
        self.flow = None

    def pick(self, it):
        it['taken'] = True
        k = it['kind']
        if k == 'key':
            self.inv_keys.add(it['id']); self.audio.play('pickup'); self.say("Hai preso una chiave.", 2.5)
        elif k == 'battery':
            self.battery = min(1.0, self.battery + .6); self.audio.play('pickup'); self.say("Batteria. La torcia ricomincia a respirare.", 2.5)
        elif k in ('page', 'note'):
            if k == 'page':
                self.pages += 1
                self.hint('page', secs=2)
            self.open_note(it['id'])

    # --- finale
    def step_child(self, e, dt):
        fin = self.fin
        if fin is None:
            return
        if e.arrived:
            return
        ang = self.yaw + math.pi / 2 * e.slot * .9 + math.pi
        # ogni bambino raggiunge uno "slot" in cerchio dietro/accanto al giocatore
        tx = self.px + math.sin(ang) * 1.4; tz = self.pz - math.cos(ang) * 1.4
        tx = self.px + e.slot * 1.8; tz = self.pz + 1.2 + abs(e.slot) * .3
        if not e.frozen:
            sp = self.cdef['speed'] * (.8 + .4 * sstep(0, 25, e.d)) * (.3 + .7 * sstep(-.2, .8, math.sin(self.time * 2.1 + e.phase)))
            self.step_direct(e, tx, tz, sp, dt)
            e.giggle -= dt
            if e.giggle <= 0:
                e.giggle = random.uniform(3, 7); self.play('giggle', (e.x, e.z), .55)
        if math.hypot(tx - e.x, tz - e.z) < .35:
            e.arrived = True; e.frozen = True; e.moving = False; e.yaw = math.atan2(self.px - e.x, self.pz - e.z)
            fin['arrived'] += 1
            name = S.CHILD_NAMES[e.i % 7]
            self.say(S.CHILD_ARRIVE[name], 5.0)
            self.audio.play('stella', vol=.5)
            self.glitch = .4

    def update_finale(self, dt, inp):
        fin = self.fin
        if fin is None:
            return
        fin['t'] += dt
        prog = fin['arrived'] / 7.0
        self.eye_kind = max(self.eye_kind, prog)
        for e in self.enemies:
            if not e.arrived:
                e.frozen = e.frozen
        if fin['phase'] == 'wait':
            fin['voice'] -= dt
            if fin['voice'] <= 0 and fin['arrived'] < 7:
                fin['voice'] = random.uniform(14, 22)
                self.say(random.choice(S.EYE_VOICE), 4.0)
            if fin['t'] > 14 and 'f1' not in self.shown:
                self.shown.add('f1'); self.say(S.FINAL_LINES[1], 6)
            if fin['t'] > 40 and 'f2' not in self.shown:
                self.shown.add('f2'); self.say(S.FINAL_LINES[2], 6)
            if fin['arrived'] >= 7:
                fin['phase'] = 'touch'; fin['t'] = 0.0; fin['touch'] = 0
        elif fin['phase'] == 'touch':
            if fin['t'] > 2.2 * fin['touch'] and fin['touch'] < 7:
                fin['touch'] += 1
                self.say(S.FINAL_TOUCH + '  ' + S.CHILD_NAMES[fin['touch'] - 1], 2.0)
                self.audio.play('stella', vol=.8); self.wflash = .55
            if fin['t'] > 2.2 * 7 + 2:
                fin['phase'] = 'white'; fin['t'] = 0.0
        elif fin['phase'] == 'white':
            self.fade = min(1.0, fin['t'] / 5.0); self.fade_col = 1.0
            if fin['t'] > 6:
                fin['phase'] = 'choice'; fin['t'] = 0.0; self.fade = .80; self.eye_kind = 1.0
                self.audio.play('lullaby', vol=.7)
        elif fin['phase'] == 'choice':
            self.f = self.f
            if inp.get('open'):
                fin['hold'] += dt; fin['rest'] = 0.0
            else:
                fin['hold'] = max(0.0, fin['hold'] - dt); fin['rest'] += dt
            if fin['hold'] > 3.0:
                self.begin_end('endA')
            elif fin['rest'] > 22.0:
                self.begin_end('endB')

    def begin_end(self, kind):
        self.state = kind; self.end_t = 0.0
        self.fade = 1.0; self.fade_col = 0.0 if kind == 'endA' else 1.0
        self.audio.play('lullaby', vol=.8)
        try:
            os.remove(SAVE_PATH)
        except Exception:
            pass

    # ------------------------------------------------------------ audio
    def update_audio(self, dt):
        a = self.audio
        if not a.ok:
            return
        playing = self.state in ('play', 'note', 'dead', 'journal', 'pause', 'title', 'card')
        a.loop_vol('wind', .28 if playing else 0.0)
        near = None; nd = 99
        if self.state == 'play':
            for e in self.enemies:
                if e.d < nd and not e.arrived:
                    nd = e.d; near = e
        if near is not None and not self.cdef.get('finale'):
            p, att, d = a.pan((near.x, near.z), self.lis())
            a.loop_vol('drone', (max(0.0, 1 - nd / 18.0) ** 2) * .85 + .05, p)
        else:
            a.loop_vol('drone', .1 if self.state == 'play' else .15 if self.state == 'title' else 0.0)
        a.loop_vol('shriek', (max(0.0, self.att - .4) ** 2) * .9 if self.state == 'play' else 0.0)
        # battito
        if self.state in ('play', 'dead'):
            threat = max(self.att, max(0.0, 1 - nd / 10.0))
            self.beat_t -= dt
            if self.beat_t <= 0:
                self.beat_t = 60.0 / (54 + 80 * threat)
                a.play('heart', None, .4 + .5 * threat)
        # ping di orientamento
        if self.state == 'play' and self.L.exit and not self.cdef.get('finale'):
            self.ping_t = getattr(self, 'ping_t', 3.0) - dt
            if self.ping_t <= 0:
                tgt = None
                if self.need_met():
                    tgt = self.L.exit
                else:
                    for it in self.items:
                        if not it['taken'] and it['kind'] in ('page', 'key'):
                            tgt = (it['x'], it['z']); break
                    if tgt is None:
                        tgt = self.L.exit
                d = math.hypot(tgt[0] - self.px, tgt[1] - self.pz)
                self.ping_t = 2.5 + min(3.0, d / 25)
                if d < 60:
                    self.play('ping', (tgt[0], tgt[1]), .55)

    # ------------------------------------------------------------ rendering
    def frame_dict(self):
        th = self.cdef['theme']
        bob = math.sin(self.walk) * .035 if self.state == 'play' and self.moving else 0.0
        enm = []
        for e in sorted(self.enemies, key=lambda e: e.d)[:8]:
            if e.d < 15 and not e.arrived:
                enm.append((e.x, e.z, 1.0 if e.frozen else 0.0, 1.0))
        flash_level = 0.0
        if self.flash_on:
            flash_level = 1.0
            if self.battery < .15:
                flash_level = .5 + .5 * (math.sin(self.time * 40) > -.3)
        att = self.att
        dead = self.state == 'dead'
        f = dict(cam=(self.px, EYE_H + bob, self.pz), yaw=self.yaw + (math.sin(self.time * 1.3) * .002), pitch=self.pitch,
                 open=sstep(0, 1, self.f), time=self.time, flash=(flash_level, .80, .93, 2.4),
                 amb=th.amb, fog=th.fog, bg=th.bg, maxd=28 if th.outdoor else 22, entvis=1.0, enm=enm,
                 att=att, lid=min(1.0, max(0.0, (att - .08) / .45)), eyeA=sstep(.12, .9, att) * .9 if self.state in ('play', 'dead', 'note') else (.9 if self.state == 'title' else 0.0),
                 glitch=min(1.0, self.glitch + max(0.0, att - .55) * 1.2), wflash=self.wflash, fade=self.fade if self.state not in ('card_load',) else 1.0,
                 dead=1.0 if dead else 0.0, deadT=self.dead_t, heart=max(0.0, math.sin(self.time * (6 + 6 * att))) ** 6 * (.3 + att),
                 eyeKind=self.eye_kind, fadeCol=self.fade_col, blink=0.0, gscale=1.0)
        if self.forced > 0:
            f['blink'] = .25 * min(1.0, self.forced) + .05 * math.sin(self.time * 3)
        if self.cdef.get('finale') and self.fin and self.fin['phase'] in ('choice',):
            f['eyeA'] = .95; f['att'] = .2; f['lid'] = 1.0
        return f

    def dynamic(self):
        parts = []
        t = self.time
        cam = np.array([self.px, self.pz])
        for e in self.enemies:
            if e.d > 24 or self.cdef.get('sound_only'):
                continue
            fz = e.frozen
            op = sstep(.45, .9, self.f)
            ghost = 0.0
            if e.d < 9 and not fz:
                ghost = .22 * max(0.0, math.sin(t * 2.3 + e.i) * math.sin(t * 5.1 + e.i * 2)) * (1 - op)
            vis = max(op, ghost)
            if vis < .02:
                continue
            dist = self.cdef.get('distort', 1.0)
            if self.cdef.get('finale') and self.fin:
                dist = max(0.0, .8 * (1 - self.fin['arrived'] / 7.0) * (0 if e.arrived else 1))
            pts = E.pose_points(e.tpl, (e.x, e.z), e.yaw, t, e.moving, fz, dist, e.phase)
            pts[:, 13] *= vis
            parts.append(pts)
        for k, it in enumerate(self.items):
            if it['taken']:
                continue
            col = {'key': (1, .85, .3), 'page': (.6, .9, 1.0), 'note': (.9, .7, 1.0), 'battery': (.6, 1, .5)}[it['kind']]
            parts.append(E.beacon_points(it['x'], it['z'], col, t, k + 1, 1.2 if it['kind'] != 'key' else 1.6))
        for dr in self.doors:
            if not dr['open']:
                parts.append(dr['pts'])
        if self.L.exit and not self.cdef.get('finale'):
            parts.append(E.beacon_points(self.L.exit[0], self.L.exit[1], (.5, 1, .7) if self.need_met() else (.5, .3, .35), t, 99, 2.6, 160))
        return np.concatenate(parts) if parts else None

    def draw(self, target):
        self.R.set_dynamic(self.dynamic())
        self.draw_ui()
        self.R.render(self.frame_dict(), target)

    # ------------------------------------------------------------ UI
    def wrap(self, font, text, width):
        lines = []
        for para in text.split('\n'):
            if not para.strip():
                lines.append(''); continue
            cur = ''
            for w in para.split(' '):
                t = (cur + ' ' + w).strip()
                if font.size(t)[0] <= width:
                    cur = t
                else:
                    lines.append(cur); cur = w
            lines.append(cur)
        return lines

    def txt(self, s, text, size, color, center=None, topleft=None, shadow=True, bold=True, alpha=255):
        f = self.font(size, bold)
        img = f.render(text, True, color)
        if alpha < 255:
            img.set_alpha(alpha)
        r = img.get_rect()
        if center: r.center = center
        if topleft: r.topleft = topleft
        if shadow:
            sh = f.render(text, True, (0, 0, 0)); sh.set_alpha(min(200, alpha)); s.blit(sh, r.move(2, 2))
        s.blit(img, r)
        return r

    def draw_ui(self):
        W_, H_ = self.size
        s = self.ui
        key = None
        # chiave di cambiamento: ridisegna solo se serve
        st = self.state
        typed = int(self.note_t * 40) if st == 'note' else int(self.card_t * 30) if st in ('card', 'card_load') else int(self.end_t * 22) if st in ('endA', 'endB') else 0
        key = (st, self.sub if self.sub_t > 0 else '', getattr(self, 'prompt', None), self.pages, len(self.inv_keys), int(self.battery * 20), self.flash_on,
               typed, self.journal_sel, len(self.journal), self.title_menu, self.chapter, int(self.menu_t * 2) if st == 'title' else 0,
               int(self.fin['hold'] * 5) if self.fin and self.fin['phase'] == 'choice' else 0, self.size, self.objective_text() if st == 'play' else '')
        if key == self.ui_key:
            return
        self.ui_key = key
        s.fill((0, 0, 0, 0))
        base = max(14, H_ // 38)
        ink = (236, 230, 250)
        if st == 'title':
            self.txt(s, 'SGUARDO', base * 5, (255, 255, 255), center=(W_ // 2, int(H_ * .66)))
            self.txt(s, S.TAGLINE, int(base * 1.0), ink, center=(W_ // 2, int(H_ * .66 + base * 3.6)), bold=False)
            opts = ['Nuova partita'] + (['Continua'] if os.path.exists(SAVE_PATH) else [])
            for k, o in enumerate(opts):
                sel = (k == self.title_menu)
                self.txt(s, ('> ' if sel else '  ') + o, int(base * 1.3), (255, 70, 90) if sel else ink, center=(W_ // 2, int(H_ * .66 + base * (6 + 2.2 * k))))
            self.txt(s, 'INVIO per scegliere   ·   cuffie consigliate', int(base * .8), (150, 140, 175), center=(W_ // 2, H_ - base * 2), bold=False)
        elif st in ('card', 'card_load'):
            s.fill((0, 0, 0, 255))
            t = self.card
            self.txt(s, t[0].upper(), base * 3, (255, 255, 255), center=(W_ // 2, int(H_ * .30)))
            self.txt(s, t[1], int(base * 1.1), (255, 70, 90), center=(W_ // 2, int(H_ * .30 + base * 3)), bold=False)
            body = t[2][:typed]
            y = int(H_ * .46)
            for ln in body.split('\n'):
                self.txt(s, ln, int(base * 1.1), ink, center=(W_ // 2, y), bold=False)
                y += int(base * 1.7)
            if self.card_t > 1.5 and self.card_t < 7:
                self.txt(s, '[E] continua', int(base * .8), (120, 110, 150), center=(W_ // 2, H_ - base * 2), bold=False)
        elif st in ('note', ):
            s.fill((4, 3, 10, 235))
            title, text = self.note
            self.txt(s, title, int(base * 1.6), (255, 70, 90), topleft=(int(W_ * .12), int(H_ * .14)))
            f = self.font(int(base * 1.15), False)
            y = int(H_ * .14 + base * 3.4)
            for ln in self.wrap(f, text[:typed], int(W_ * .76)):
                self.txt(s, ln, int(base * 1.15), ink, topleft=(int(W_ * .12), y), bold=False, shadow=False)
                y += int(base * 1.7)
            self.txt(s, '[E] chiudi', int(base * .8), (120, 110, 150), center=(W_ // 2, H_ - base * 2), bold=False)
        elif st == 'journal':
            s.fill((4, 3, 10, 235))
            self.txt(s, 'DOCUMENTI', int(base * 1.6), (255, 70, 90), topleft=(int(W_ * .12), int(H_ * .1)))
            y = int(H_ * .1 + base * 3)
            for k, nid in enumerate(self.journal):
                n = next((x for x in S.NOTES if x[0] == nid), None)
                if not n:
                    continue
                sel = k == self.journal_sel
                self.txt(s, ('> ' if sel else '  ') + n[3], int(base * 1.1), (255, 255, 255) if sel else (150, 140, 175), topleft=(int(W_ * .12), y), shadow=False, bold=sel)
                y += int(base * 1.5)
                if y > H_ - base * 3:
                    break
            if not self.journal:
                self.txt(s, 'Non hai ancora trovato nulla.', int(base * 1.1), ink, topleft=(int(W_ * .12), y), bold=False)
            self.txt(s, '[SU/GIU] scegli  [E] leggi  [TAB] chiudi', int(base * .8), (120, 110, 150), center=(W_ // 2, H_ - base * 2), bold=False)
        elif st == 'pause':
            s.fill((0, 0, 0, 200))
            self.txt(s, 'PAUSA', base * 3, (255, 255, 255), center=(W_ // 2, int(H_ * .4)))
            self.txt(s, 'INVIO riprendi   ·   Q torna al titolo', int(base * 1.1), ink, center=(W_ // 2, int(H_ * .52)), bold=False)
            ctrl = ['WASD muovi   ·   mouse guarda', 'SPAZIO o tasto destro (tieni): apri l\'occhio', 'E interagisci   ·   F torcia   ·   TAB documenti']
            for k, c in enumerate(ctrl):
                self.txt(s, c, int(base * .95), (150, 140, 175), center=(W_ // 2, int(H_ * .62 + k * base * 1.5)), bold=False)
        elif st in ('endA', 'endB'):
            s.fill((0, 0, 0, 255) if st == 'endA' else (255, 255, 255, 0))
            title = S.ENDING_A_TITLE if st == 'endA' else S.ENDING_B_TITLE
            txt = S.ENDING_A if st == 'endA' else S.ENDING_B
            col = (236, 230, 250) if st == 'endA' else (30, 30, 50)
            if st == 'endB':
                s.fill((250, 248, 255, 255))
            self.txt(s, title, base * 3, (255, 70, 90) if st == 'endA' else (60, 60, 120), center=(W_ // 2, int(H_ * .16)), shadow=(st == 'endA'))
            f = self.font(int(base * 1.1), False)
            y = int(H_ * .27)
            for ln in self.wrap(f, txt[:typed], int(W_ * .66)):
                self.txt(s, ln, int(base * 1.1), col, center=(W_ // 2, y), bold=False, shadow=(st == 'endA'))
                y += int(base * 1.6)
            if self.end_t > 55:
                self.txt(s, S.CREDITS.split('\n')[0] + '  ·  [INVIO] titolo', int(base * .9), (150, 140, 175) if st == 'endA' else (90, 90, 130), center=(W_ // 2, H_ - base * 2), bold=False, shadow=False)
        else:   # play / dead
            if st == 'play' and self.fin is None or (self.fin and self.fin['phase'] in ('wait', 'touch')):
                cx, cy = W_ // 2, H_ // 2
                pygame.draw.circle(s, (236, 230, 250, 150), (cx, cy), max(2, base // 8))
            obj = self.objective_text()
            if obj and st == 'play':
                self.txt(s, obj, int(base * .95), (200, 190, 230), topleft=(base, base), bold=False)
            if st == 'play' and self.prompt:
                self.txt(s, self.prompt, int(base * 1.2), (255, 255, 255), center=(W_ // 2, int(H_ * .62)))
            if self.cdef['batteries'] > 0 or self.flash_on:
                pass
            if st == 'play' and not (self.fin):
                # batteria torcia + chiavi
                bw = base * 6; bx, by = base, H_ - base * 2
                pygame.draw.rect(s, (60, 55, 80, 180), (bx, by, bw, base // 2), border_radius=3)
                col = (255, 80, 90) if self.battery < .2 else (220, 215, 255)
                pygame.draw.rect(s, col + (230,), (bx, by, int(bw * self.battery), base // 2), border_radius=3)
                self.txt(s, 'F torcia' + ('  ·  CHIAVI: ' + str(len(self.inv_keys)) if self.inv_keys else ''), int(base * .8), (160, 150, 190), topleft=(bx, by - base * 1.3), bold=False)
            if self.fin and self.fin['phase'] == 'choice':
                self.txt(s, 'Tieni premuto SPAZIO per aprire gli occhi.', int(base * 1.4), (30, 30, 70), center=(W_ // 2, int(H_ * .72)), shadow=False)
                self.txt(s, 'Oppure resta.', int(base * 1.1), (90, 90, 140), center=(W_ // 2, int(H_ * .78)), bold=False, shadow=False)
                pygame.draw.rect(s, (60, 60, 120, 200), (W_ // 2 - base * 6, int(H_ * .83), int(base * 12 * min(1, self.fin['hold'] / 3)), base // 2))
            if self.sub_t > 0 and self.sub:
                f = self.font(int(base * 1.15), False)
                lines = self.wrap(f, self.sub, int(W_ * .7))
                hh = len(lines) * int(base * 1.5) + base
                ww = max(f.size(l)[0] for l in lines) + base * 2
                y0 = int(H_ * .83) - hh // 2
                col = (0, 0, 0, 175) if not (self.fin and self.fin['phase'] == 'choice') else (255, 255, 255, 0)
                pygame.draw.rect(s, col, (W_ // 2 - ww // 2, y0, ww, hh), border_radius=8)
                for k, l in enumerate(lines):
                    self.txt(s, l, int(base * 1.15), (255, 255, 255), center=(W_ // 2, y0 + base // 2 + int(base * .75) + k * int(base * 1.5)), bold=False, shadow=False)
        self.R.set_ui(pygame.image.tostring(s, 'RGBA'))
