import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from bot import *
for kind in ('A', 'B'):
    g.start_new()
    for _ in range(900):
        g.update(1/30, {})
        if g.state == 'card': break
    g.load_chapter(7); g.state = 'play'; g.setup_finale(); g.fade = 0; g.fade_col = 0
    for k in range(30 * 400):
        g.update(1/30, dict(open=False))
        if g.fin['phase'] == 'choice': break
    snap('choice_' + kind)
    for k in range(30 * 40):
        g.update(1/30, dict(open=(kind == 'A')))
        if g.state in ('endA', 'endB'): break
    print(kind, '->', g.state)
    for _ in range(30 * 20): g.update(1/30, {})
    snap('end_' + kind)
    g.update(1/30, dict(interact_p=True))
for _ in range(30*40): g.update(1/30, {})
snap('end_B_late')
