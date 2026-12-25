"""probe.py : one moment of the film from any place, to try flights of the camera before anything is animated.
bl45 probe.py -- --frame 12 --cams "x,y,z,tx,ty,tz,width[,f];..." [--hide a,b] [--pass clip1 | --pass try] [--px 390 --s 24 --out p1 --shape 1:1] -> out/<out>.jpg, side by side. width = how wide the picture is at the target"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import filmkit as K  # noqa: E402
import picture  # noqa: E402
from bl import *  # noqa: E402,F401,F403
from film import Film  # noqa: E402

if __name__ == '__main__':
    i, out = opt('frame', 0), opt('out', 'probe')
    a = args()
    cams = [[float(v) for v in c.split(',')] for c in a[a.index('--cams') + 1].split(';')]
    hide = tuple(h for h in opt('hide', '').split(',') if h)
    w, h = picture.size(opt('px', 390), opt('h', 0), opt('shape', ''))
    F, sc = K.begin(Film, [i], w, h)
    render_setup(w, h, opt('s', 24), noise=.05, **K.LOOK)
    bloom(*K.BLOOM)
    K.need([i])
    K.at_frame(F, sc, i)
    for o in bpy.data.objects:
        if hide and o.name.startswith(hide):
            o.hide_render = True
    os.makedirs(f'{ROOT}/out/{out}', exist_ok=True)
    fs = []
    for k, c in enumerate(cams):
        camera(tuple(c[:3]), tuple(c[3:6]), c[6], fstop=(c[7] if len(c) > 7 and c[7] > 0 else None))
        fs.append(f'{ROOT}/out/{out}/{k:04d}.png')
        shoot(fs[-1])
    subprocess.run(['python3', os.path.dirname(os.path.abspath(__file__)) + '/sheet.py', f'{ROOT}/out/{out}.jpg'] + fs, check=True)
    print('SHOT', len(cams), f'out/{out}.jpg')
