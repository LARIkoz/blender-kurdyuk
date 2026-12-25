"""whatis.py : which thing is seen at a point of the picture? blcheck whatis.py -- --frame 12 --at 300,560,330,540 [--pass clip1 | --pass try] [--also 0-29] [--shape 16:9]
Points in units (390 = width, y from the top). Prints name, material and place of what the ray meets, and what stands behind it, hidden things too. No card.
--also = build the scene for these frames too: then it is the same as in a long run."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import filmkit as K  # noqa: E402
import picture  # noqa: E402
from bl import opt  # noqa: E402
from film import Film  # noqa: E402
from framelist import frames_of  # noqa: E402

i = opt('frame', 0)
w, h = picture.size(opt('px', 1080), opt('h', 0), opt('shape', ''))
at = opt('at', (picture.U / 2, picture.high(w, h) / 2))
F, sc = K.begin(Film, sorted({i, *frames_of(opt('also', str(i)))}), w, h)
K.need([i])
K.at_frame(F, sc, i)
dg = bpy.context.evaluated_depsgraph_get()
cam = F.cam.evaluated_get(dg)
c = [cam.matrix_world @ v for v in cam.data.view_frame(scene=sc)]          # right top, right bottom, left bottom, left top
o0 = cam.matrix_world.translation
for x, y in zip(at[0::2], at[1::2]):
    p = c[3] + (c[0] - c[3]) * (x / picture.U) + (c[2] - c[3]) * (y / picture.high(w, h))
    d, s, n = (p - o0).normalized(), Vector(o0), 0
    print(f'POINT {x:.0f},{y:.0f}')
    while n < 5:
        ok, loc, nor, k, ob, m = sc.ray_cast(dg, s, d)
        if not ok:
            break
        ms = ob.data.materials if hasattr(ob.data, 'materials') else []
        print('   ', 'HIDDEN' if ob.hide_render else 'seen  ', ob.name, '|', ms[0].name if len(ms) and ms[0] else '', '|', [round(q, 3) for q in loc], 'far', round((loc - o0).length, 3), '' if ob.color[3] > .999 else f'| strength of the glow {ob.color[3]:.2f}')
        s, n = loc + d * .002, n + (not ob.hide_render)
