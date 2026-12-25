"""Checks of the parts of the kit that are plain Python. Expected values are worked out by hand or by geometry, not by the code under test."""
import ast
import os
import re
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'kit', 'src')
TMP = tempfile.TemporaryDirectory()
os.environ['MESH_DIR'] = TMP.name                                # before sdf is imported: it reads the folder once
os.environ.pop('SHAPE', None)
sys.path.insert(0, SRC)

import numpy as np  # noqa: E402

import act  # noqa: E402
import picture  # noqa: E402
import sdf  # noqa: E402
from framelist import frames_of  # noqa: E402

try:
    from PIL import Image
except ImportError:
    Image = None


class Frames(unittest.TestCase):
    def test_lists(self):
        self.assertEqual(frames_of('0-3,20-28:4,57'), [0, 1, 2, 3, 20, 24, 28, 57])
        self.assertEqual(frames_of(7), [7])
        self.assertEqual(frames_of(''), [])
        self.assertEqual(frames_of('5-5'), [5])


class Units(unittest.TestCase):
    def test_sizes(self):
        self.assertEqual(picture.size(1080, shape='9:16'), (1080, 1920))
        self.assertEqual(picture.size(1080, shape='16:9'), (1080, 608))          # 607.5, films need even sizes
        self.assertEqual(picture.size(391, shape='1:1'), (392, 392))
        self.assertEqual(picture.size(780, h=1040, shape='9:16'), (780, 1040))    # h wins

    def test_the_picture_is_390_units_wide(self):
        self.assertAlmostEqual(picture.high(1080, 1920), 693.333, 2)
        self.assertAlmostEqual(picture.high(780, 1040), 520)

    def test_box_fits_every_shape(self):
        for w, h in ((1080, 1920), (1920, 1080), (1000, 1000)):
            k = picture.wide((2.6, 2.45), w, h)
            self.assertGreaterEqual(k + 1e-9, 2.6)
            self.assertGreaterEqual(k * h / w + 1e-9, 2.45)

    def test_crop(self):
        self.assertEqual(picture.in_crop((100, 100), (100, 100, 295, 300)), [0.0, 0.0])
        self.assertEqual(picture.in_crop((295, 200), (100, 100, 295, 300)), [390.0, 200.0])
        a, b, c, d = picture.border((0, 0, 390, 520), 780, 1040)                 # the whole picture
        for got, want in zip((a, b, c, d), (0, 1, 0, 1)):
            self.assertAlmostEqual(got, want, 3)


class Motion(unittest.TestCase):
    def test_keys(self):
        k = lambda t: act.K(t, (1, 0.0), (2, 10.0, 'l'))
        self.assertEqual([k(0), k(1.5), k(3)], [0.0, 5.0, 10.0])
        np.testing.assert_allclose(act.K(.5, (0, (0, 0)), (1, (2, 4))), (1, 2))    # soft easing passes the middle at half time

    def test_every_easing_starts_at_0_and_ends_at_1(self):
        for n, f in act.EA.items():
            self.assertAlmostEqual(f(0), 0, 6, n)
            self.assertAlmostEqual(f(1), 1, 6, n)

    def test_jelly_way_back(self):
        r = np.random.default_rng(1).uniform(-.4, .4, (50, 3)) + (0, 0, .4)
        for t in (0, .5, .65, .9):
            np.testing.assert_allclose(act.jelly_rest(act.jelly_point(r, t), t), r, atol=1e-9)

    def test_cherry_does_not_jump_when_it_lands(self):
        a, b = (act.cherry(act.LAND + d)[0] for d in (-1e-6, 1e-6))
        np.testing.assert_allclose(a, b, atol=1e-3)


class Net(unittest.TestCase):
    def make(self, name, shape, half, h):
        sdf.mesh(name, shape, (-half,) * 3, (half,) * 3, h, nt=1, quiet=True)
        z = np.load(os.path.join(TMP.name, name + '.npz'))
        return z['v'], z['n'], z['q']

    def test_ball(self):
        v, n, q = self.make('ball', sdf.sph((0, 0, 0), .5), .6, .04)
        r = np.linalg.norm(v, axis=1)
        self.assertLess(abs(r - .5).max(), .002)                                 # on the surface
        self.assertGreater((n * v / r[:, None]).sum(1).min(), .99)               # normals look out
        e = np.sort(np.concatenate([q[:, [i, (i + 1) % 4]] for i in range(4)]), 1)
        self.assertTrue((np.unique(e, axis=0, return_counts=True)[1] == 2).all())    # closed: every edge has two faces
        a, b, c, d = (v[q[:, i]].astype(float) for i in range(4))
        vol = sum((x * np.cross(y, z)).sum() for x, y, z in ((a, b, c), (a, c, d))) / 6
        self.assertAlmostEqual(vol, 4 / 3 * np.pi * .125, delta=.01)             # volume of the ball, faces turned outward

    def test_cut(self):
        v, _, _ = self.make('cut', sdf.box((0, 0, 0), (.4, .4, .4)) - sdf.sph((0, 0, .4), .3), .6, .04)
        self.assertGreater(np.linalg.norm(v - (0, 0, .4), axis=1).min(), .28)    # nothing left inside the hollow

    def test_nothing_there(self):
        with self.assertRaises(RuntimeError):
            self.make('none', sdf.sph((9, 9, 9), .1), .3, .05)


@unittest.skipIf(Image is None, 'no Pillow')
class Words(unittest.TestCase):
    def test_label_lands_on_its_corners(self):
        import post
        img = Image.new('RGB', (390, 520))
        out = np.asarray(post.lay(img, [(100, 200), (300, 200), (300, 100), (100, 100)], Image.new('L', (200, 100), 255), color=(255, 255, 255)))
        self.assertGreater(out[110:190, 110:290].min(), 250)
        self.assertEqual(out[:95].max(), 0)
        self.assertEqual(out[:, :95].max(), 0)


class Repository(unittest.TestCase):
    def files(self, *ends):
        for d, sub, names in os.walk(ROOT):
            sub[:] = [s for s in sub if s not in ('.git', '__pycache__', 'shots')]
            for n in names:
                if n.endswith(ends):
                    yield os.path.join(d, n)

    def test_python_files_can_be_read(self):
        for f in self.files('.py'):
            with open(f, encoding='utf-8') as h:
                ast.parse(h.read(), f)

    def test_links_lead_somewhere(self):
        for f in self.files('.md'):
            with open(f, encoding='utf-8') as h:
                for a in re.findall(r'\]\(([^)#]+)[^)]*\)', h.read()):
                    if '://' not in a:
                        self.assertTrue(os.path.exists(os.path.join(os.path.dirname(f), a)), f'{f}: {a}')

    def test_settings_are_complete(self):
        with open(os.path.join(ROOT, 'kit', 'project.env'), encoding='utf-8') as h:
            s = dict(q.strip().split('=', 1) for q in h if '=' in q and not q.startswith('#'))
        self.assertEqual(set(s), {'PROJECT', 'SHAPE', 'HOST', 'LOCK', 'BLENDER', 'MEM', 'KEEP'})
        self.assertRegex(s['PROJECT'], r'^[A-Za-z0-9][A-Za-z0-9-]*$')


if __name__ == '__main__':
    unittest.main()
