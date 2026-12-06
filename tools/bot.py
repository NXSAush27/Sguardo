"""Test headless: avvia il gioco su contesto EGL, esegue una sequenza e salva screenshot."""
import sys, os, math, time
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy'); os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import numpy as np, moderngl, pygame
from PIL import Image
pygame.init()
from sguardo.audio import Audio
from sguardo.game import Game
OUT = '/tmp/claude-0/-home-claude/da212037-d3f8-5f3e-8603-4155543bb0ec/scratchpad/shots/'
ctx = moderngl.create_standalone_context(backend='egl')
size = (960, 540)
fbo = ctx.framebuffer([ctx.texture(size, 4)])
audio = Audio()
g = Game(ctx, size, audio)

def snap(name):
    g.draw(fbo); ctx.finish()
    Image.frombytes('RGBA', size, fbo.read(components=4)).transpose(Image.FLIP_TOP_BOTTOM).convert('RGB').save(OUT + name + '.png')

def step(n, **inp):
    base = dict(move=(0, 0), look=(0, 0), open=False)
    base.update(inp)
    for _ in range(n):
        g.update(1 / 30, dict(base))
    return

if __name__ == '__main__':
    t = time.time()
    snap('g0_title')
    g.start_new(); step(10)
    print('state', g.state, 'load', round(time.time() - t, 1), 's instances', g.R.n_static)
    step(300)  # carta capitolo
    print('state', g.state)
    snap('g1_yard_closed')
    step(30, open=True); snap('g2_yard_open')
    # sposta un nemico vicino per testare figura
    if g.enemies:
        e = g.enemies[0]; e.x = g.px + 3; e.z = g.pz - 5
    step(20, open=True); snap('g3_enemy')
    print('att', round(g.att, 2), 'frozen', [e.frozen for e in g.enemies])
