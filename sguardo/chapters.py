"""Definizione dei capitoli (parametri dei livelli e delle regole speciali)."""
from . import world as W

YARD = W.Theme(wall=(.55, .5, .66), floor=(.20, .30, .22), ceil=(.3, .3, .5), grass=(.34, .95, .50), outdoor=True, wall_h=3.4, amb=.20, fog=.030, bg=(.01, .008, .02))
SCHOOL = W.Theme(wall=(.74, .66, .90), floor=(.62, .54, .72), ceil=(.46, .46, .64), amb=.03, fog=.05)
CLASS = W.Theme(wall=(.70, .72, .92), floor=(.60, .56, .66), ceil=(.44, .46, .62), amb=.025, fog=.05)
GYM = W.Theme(wall=(.80, .66, .62), floor=(.66, .52, .40), ceil=(.44, .40, .5), amb=.03, fog=.045, wall_h=5.0)
CELLAR = W.Theme(wall=(.62, .46, .46), floor=(.46, .42, .46), ceil=(.36, .30, .34), amb=.006, fog=.07, bg=(.012, .004, .006))
CANTEEN = W.Theme(wall=(.78, .74, .62), floor=(.58, .60, .54), ceil=(.46, .46, .50), amb=.025, fog=.05)
RUIN = W.Theme(wall=(.62, .56, .50), floor=(.46, .42, .40), ceil=(.34, .32, .36), amb=.012, fog=.065, bg=(.01, .007, .006))
NIGHT = W.Theme(wall=(.50, .46, .62), floor=(.18, .26, .22), ceil=(.3, .3, .5), grass=(.38, .95, .60), outdoor=True, wall_h=3.4, amb=.24, fog=.026, bg=(.012, .012, .03))

# need: ('pages', n) | ('notes', [ids]) | ('key', 'main') | ('none',)
CHAPTER_DEFS = [
    dict(kind='yard', w=46, h=38, theme=YARD, seed=11, trees=52, stones=7, enemies=2, speed=2.5, distort=1.0,
         notes=['n01', 'n02'], need=('key', 'main'), batteries=0, light=1.0, name='cortile'),
    dict(kind='bsp', w=48, h=38, depth=3, gates=1, theme=SCHOOL, seed=21, enemies=3, speed=2.7, distort=1.0,
         notes=['p01', 'n04', 'n05'], need=('pages', 1), batteries=2, light=1.0, room_props='desks'),
    dict(kind='bsp', w=56, h=44, depth=4, gates=2, theme=CLASS, seed=31, enemies=5, speed=2.8, distort=.95,
         notes=['p02', 'p03', 'p04', 'n06', 'n07'], need=('pages', 3), batteries=3, light=.8, room_props='desks'),
    dict(kind='bsp', w=58, h=46, depth=3, gates=1, theme=GYM, seed=41, enemies=7, speed=2.9, distort=.9,
         notes=['p05', 'p06', 'n08', 'n09'], need=('pages', 2), batteries=3, light=.9, room_props='crates'),
    dict(kind='bsp', w=56, h=44, depth=4, gates=2, theme=CELLAR, seed=51, enemies=6, speed=2.9, distort=.85,
         notes=['n10', 'n11', 'n12'], need=('notes', ['n10', 'n11']), batteries=6, light=.35, room_props='crates', drain=1.6),
    dict(kind='bsp', w=62, h=48, depth=4, gates=3, theme=CANTEEN, seed=61, enemies=7, speed=3.0, distort=.8,
         notes=['p07', 'n13', 'n14', 'n15'], need=('notes', ['p07', 'n15']), batteries=4, light=.8, room_props='desks'),
    dict(kind='bsp', w=56, h=44, depth=4, gates=2, theme=RUIN, seed=71, enemies=6, speed=3.0, distort=.6, sound_only=True,
         notes=['n16', 'n17', 'n18'], need=('notes', ['n16', 'n17']), batteries=4, light=.5, room_props='rubble', eye_gain=3.0),
    dict(kind='night', w=40, h=34, theme=NIGHT, seed=81, trees=22, stones=3, enemies=7, speed=1.7, distort=.8,
         notes=[], need=('none',), batteries=0, light=1.0, finale=True),
]
