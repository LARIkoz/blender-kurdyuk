"""matsheet.py : every material of mats.py on one body (edges, a hollow), to choose from. bl45 matsheet.py [-- --img <picture>]  -> out/materials.jpg; prints the order, eight in a row"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mats as M  # noqa: E402
import sdf  # noqa: E402
from bl import *  # noqa: E402,F401,F403
from filmkit import LOOK  # noqa: E402

F = np.float32
body = sdf.ssub(.03, sdf.box((0, 0, 0), (.36, .36, .36), .07), sdf.sph((0, -.45, 0), .28))
sdf.mesh('trybody', body, (-.5, -.5, -.5), (.5, .5, .5), .008, curv={'edge': .03, 'cav': .06}, vecs={'rest': lambda v, n: v}, quiet=True,
         masks={'trim': lambda p, n, s: (p.z > .1).astype(F), 'ring': lambda p, n, s: (abs(p.z + .2) < .05).astype(F)})
reset()
world('#1b2226', .8)
area('key', (4, -7, 8), (0, 0, 1), 4, 2600, '#ffdfb8')
area('fill', (-7, -5, 3), (0, 0, 1), 5, 500, '#8fe6df')
from_arrays('floor', [(-20, -20, 0), (20, -20, 0), (20, 20, 0), (-20, 20, 0)], [(0, 1, 2, 3)], plain('floor', '#4a5256', .8))
L = [M.toy_paint(), M.car_paint(low=(.2, -.3)), M.chrome(), M.steel(), M.brass(), M.rubber(), M.glass(), M.smudged_glass(), M.toon_eye(), M.paper(), M.neon(st=2.0), M.dark(), M.eye(), M.skin(stubble=.5), M.vinyl(), M.teeth(),
     M.cloth(), M.leather(), M.wood(), M.painted_wood('painted_wood', (.5, .1, .05), mask='trim', ring=(.1, .3, .5)), M.card(), M.desk(), M.eye2(), M.glassy(), M.foam(), M.workwear('workwear', (.02, .2, .2), (.8, .8, .6)),
     M.cloth('cloth_knit', rest=True, knit=60, stripe=((.05, .05, .3), 14), dirt=.6)]
if opt('img', ''):                                              # the last one shows the picture as the file is: needs lut.py once
    L += [M.printed('printed', os.path.abspath(opt('img', ''))), M.screen('screen', os.path.abspath(opt('img', '')))]
for k, m in enumerate(L):
    at = ((k % 8 - 3.5) * 1.02, 0, 3.6 - k // 8 * 1.02)
    if m.name in ('printed', 'screen'):
        board('board', .8, .9, m, loc=at)
    elif 'eye' in m.name:
        M.set_look(ball(f'ball{k}', .4, m, at), 15, 5)
    else:
        load('trybody', m, loc=at)
print('MATERIALS', ' '.join(f'{k + 1}:{m.name}' for k, m in enumerate(L)))
camera((0, -14, 3.0), (0, 0, 2.05), 8.6)
render_setup(opt('px', 1000), opt('px', 1000) * 27 // 50, opt('s', 64), **LOOK)
shoot(ROOT + '/tmp/materials.png')
subprocess.run(['python3', os.path.dirname(os.path.abspath(__file__)) + '/sheet.py', ROOT + '/out/materials.jpg', ROOT + '/tmp/materials.png'], check=True)
