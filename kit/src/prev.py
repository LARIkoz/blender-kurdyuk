"""prev.py : quick looks at one thing from several sides, for sculpting; in the look of the film. Usually by ./pv
bl45 prev.py -- <what> --views 34,front,side --px 520 --s 24 --out name     what = a name in PREVIEW of shapes3d.py"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bl import *  # noqa: E402,F401,F403
from filmkit import LOOK  # noqa: E402

# turn, height of the eye in degrees; 0 = from the front, that is from -y
VIEWS = {'front': (0, 6), '34': (-35, 10), '34r': (35, 10), 'side': (-90, 4), 'siderev': (90, 4), 'back': (180, 8), 'top': (-30, 70), 'low': (-20, -8), 'hero': (-20, 10), 'q': (-55, 8), 'qr': (55, 8)}


def studio(c, k):
    """three lamps and a floor; k = size of the thing against 1.6 units, so that a cherry and a house get the same light"""
    at = lambda x, y, z: (c[0] + x * k, c[1] + y * k, max(0, c[2] - .6 * k) + z * k)
    world('#1b2226', 0.8)
    area('key', at(2.2, -3.2, 3.4), c, 1.8 * k, 260 * k * k, '#ffdfb8')
    area('fill', at(-3.2, -2.0, 1.4), c, 2.4 * k, 60 * k * k, '#8fe6df')
    area('rim', at(-1.4, 3.0, 2.8), c, 1.6 * k, 260 * k * k, '#bfeff0')
    from_arrays('floor', [(-9 * k, -9 * k, 0), (9 * k, -9 * k, 0), (9 * k, 9 * k, 0), (-9 * k, 9 * k, 0)], [(0, 1, 2, 3)], plain('floor', '#4a5256', 0.8))


if __name__ == '__main__':
    what = args()[0]
    views, px, smp, out = opt('views', '34,front,side').split(','), opt('px', 520), opt('s', 24), opt('out', what)
    reset()
    import shapes3d
    if what not in shapes3d.PREVIEW:
        raise SystemExit(f'STOP: no preview {what!r}. There are: ' + ', '.join(shapes3d.PREVIEW))
    c, size, *more = shapes3d.PREVIEW[what]()                    # middle and width of what is looked at, height / width of the picture
    studio(c, size / 1.6)
    if min((o.matrix_world @ Vector(b)).z for o in bpy.data.objects if o.type == 'MESH' and o.name != 'floor' for b in o.bound_box) < -.01:      # a thing round its own middle: the floor goes under it
        bpy.data.objects['floor'].location.z = c[2] - size / 2
    render_setup(px, int(px * (more[0] if more else 1.0)), smp, noise=0.05, bounces=(5, 2, 3, 4, 6), **LOOK)
    fs = []
    for v in views:
        a, e = (math.radians(q) for q in VIEWS[v])
        d = size * 3.2
        camera((c[0] + d * math.sin(a) * math.cos(e), c[1] - d * math.cos(a) * math.cos(e), c[2] + d * math.sin(e)), c, size)
        f = f'{ROOT}/tmp/{out}_{v}.png'
        shoot(f)
        fs.append(f)
    subprocess.run(['python3', os.path.dirname(os.path.abspath(__file__)) + '/sheet.py', f'{ROOT}/out/{out}.jpg'] + fs, check=True)
