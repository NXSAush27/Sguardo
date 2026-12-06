import sys, os, random, time
sys.path.insert(0, os.path.dirname(__file__))
from bot import *
random.seed(3)
g.start_new()
for _ in range(900):
    g.update(1/30, {})
    if g.state == 'card': break
tot = time.time()
for idx in range(8):
    g.load_chapter(idx); g.state = 'play'; g.fade = 0
    if idx == 7: g.setup_finale()
    deaths0 = g.deaths
    mv = (0, 1); op = False
    for k in range(30 * 70):
        if k % 20 == 0:
            mv = (random.choice([-1, 0, 1]), random.choice([0, 1, 1])); op = random.random() < .45
        inp = dict(move=mv, look=(random.uniform(-30, 30), 0), open=op, interact_p=random.random() < .1, flash_p=random.random() < .01,
                   tab_p=random.random() < .003, esc_p=random.random() < .002, enter_p=random.random() < .01)
        g.update(1/30, inp)
        if g.state in ('note', 'journal', 'pause'):
            g.update(1/30, dict(esc_p=True)); g.update(1/30, dict(interact_p=True))
        if k % 200 == 0: g.draw(fbo)
    ctx.finish()
    print('cap', idx, 'ok  morti', g.deaths - deaths0, 'att', round(g.att, 2), 'stato', g.state)
print('tempo', round(time.time() - tot, 1))
