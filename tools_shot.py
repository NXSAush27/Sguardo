import sys, os, math
sys.path.insert(0, '/home/claude/sguardo_game')
import numpy as np, moderngl, pygame
from sguardo import world as W, render as R
pygame.init()
ctx = moderngl.create_standalone_context(backend='egl')
size = (960, 540)
r = R.Renderer(ctx, size, samples=4)
print('ms_ok', r.ms_ok)
# livello di prova: corridoio + aula
g = np.zeros((20, 30), 'u1')
g[8:11, 2:28] = W.T_FLOOR
g[3:8, 4:12] = W.T_FLOOR; g[7, 7] = W.T_FLOOR
g[11:17, 14:26] = W.T_FLOOR; g[11, 20] = W.T_FLOOR
th = W.Theme((.62, .55, .8), (.55, .5, .65), (.4, .4, .55), amb=.02)
props = [{'type': 'box', 'b': (5, 0, 4, 6.2, .8, 5.0), 'col': (.55, .4, .3)}, {'type': 'box', 'b': (8, 0, 4, 9.2, .8, 5.0), 'col': (.55, .4, .3)}]
inst, occ = W.build_level_geometry(g, th, 3, props)
lamps = [(15, 2.6, 9.5, (1, .85, .6), 9, 1.2), (8, 2.6, 5.5, (.7, .8, 1), 7, .9)]
inst = W.bake_lights(inst, occ, lamps, .0)
print('instances', len(inst))
r.set_static(inst); r.set_occ(occ)
fbo = ctx.framebuffer([ctx.texture(size, 4)])
import time
def shot(name, pos, yaw, pitch, open_, flash=1.0, att=0.0):
    f = dict(cam=pos, yaw=yaw, pitch=pitch, open=open_, time=1.3, flash=(flash, .84, .94, 2.2), att=att, eyeA=0 if att < .15 else min(1, att), lid=min(1, att * 2))
    t = time.time(); r.render(f, fbo); ctx.finish(); 
    from PIL import Image
    Image.frombytes('RGBA', size, fbo.read(components=4)).transpose(Image.FLIP_TOP_BOTTOM).convert('RGB').save(f'/tmp/claude-0/-home-claude/da212037-d3f8-5f3e-8603-4155543bb0ec/scratchpad/shots/{name}.png')
    print(name, round(time.time() - t, 2), 's')
shot('w1_closed', (3, 1.6, 9.5), math.pi / 2, 0, 0.0)
shot('w2_open', (3, 1.6, 9.5), math.pi / 2, 0, 1.0)
shot('w3_room', (7, 1.6, 7.5), 0, -.05, 1.0)
shot('w4_eye', (3, 1.6, 9.5), math.pi / 2, 0, 1.0, att=.8)
