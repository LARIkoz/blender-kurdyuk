"""lut.py : how bright a lamp has to be so that the finished picture shows a wanted colour; the film goes through LOOK of filmkit.py. Needed once before the first mats.screen(), and again when LOOK changes.
bl45 lut.py  -> tex/lut.json : display value 0..1 -> log2 of the light.        bl45 lut.py -- --test <picture> : films that picture through the table and prints the error"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bl import *  # noqa: E402,F401,F403
from filmkit import LOOK  # noqa: E402

LO, HI = -11.0, 5.5


def flat(mat, w=2.0, h=1.0):
    board('p', w, h, mat)
    c = bpy.data.cameras.new('c')
    o = bpy.data.objects.new('c', c)
    c.type, c.sensor_fit, c.ortho_scale = 'ORTHO', 'HORIZONTAL', w
    o.location, o.rotation_euler = (0, -3, 0), (math.radians(90), 0, 0)
    link(o)
    bpy.context.scene.camera = o


def pixels(f):
    im = bpy.data.images.load(f)
    im.colorspace_settings.name = 'Non-Color'
    a = np.empty(len(im.pixels), np.float32)
    im.pixels.foreach_get(a)
    return a.reshape(im.size[1], im.size[0], -1)


if __name__ == '__main__':
    out, test = ROOT + '/tmp/lut.png', opt('test', '')
    test = os.path.abspath(test) if test else ''
    reset()
    world('#000000', 0)
    if not test:
        m = Mat('ramp')
        u = m.sep(m.co('UV'))[0]
        m.done(m.n('Emission', {'Color': (1, 1, 1), 'Strength': m.mth('POWER', 2.0, m.add(m.mul(u, HI - LO), LO))}))
        flat(m.m)
        w, h = 2048, 1024
    else:
        import mats
        q = pixels(test)
        h, w = q.shape[:2]
        flat(mats.screen('scr', test), 2 * w / h, 2)
    render_setup(w, h, 4, noise=.05, **LOOK)
    bpy.context.scene.cycles.use_denoising = False
    shoot(out)
    p = pixels(out)
    if not test:
        row = p[p.shape[0] // 2, :, 0].astype(float)
        x = LO + (np.arange(len(row)) + .5) / len(row) * (HI - LO)
        row = np.maximum.accumulate(row)
        d = np.linspace(0, 1, 41)
        y = np.interp(d, row + np.arange(len(row)) * 1e-9, x)
        json.dump(dict(d=d.tolist(), y=y.tolist()), open(ROOT + '/tex/lut.json', 'w'))
        print('LUT', [f'{a:.2f}:{b:.2f}' for a, b in zip(d[::4], y[::4])])
    else:
        e = np.abs(p[..., :3] - q[..., :3])
        print('LUT error of 1: mean %.4f, worst channel %.4f, 99 %% of the points under %.4f' % (e.mean(), e.mean((0, 1)).max(), np.percentile(e, 99)))
