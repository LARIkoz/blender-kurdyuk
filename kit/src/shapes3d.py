"""shapes3d.py : the shapes. python3 shapes3d.py [beginnings of names] -> mesh/<name>.npz of the hard things. Numbers only, no Blender (except inside the pv_ functions).
A shape = distance formula of sdf.py. After changing one: ./pv <name>"""
from act import jelly_point
from sdf import *  # noqa: F401,F403  (np, F, N, P, box, cyl, suni, mesh, wanted ...)

WORN = {'edge': .018, 'cav': .045}                              # masks for worn edges and dirty corners, read off the finished net


# ---------------------------------------------------------------- hard things: one net for the whole film
def mug():
    body = ssub(.014, cyl((0, 0, 0), (0, 0, .80), .36, .040), cyl((0, 0, .07), (0, 0, 1.2), .312, .06))
    e = tube(spline([(.33, 0, .665), (.50, 0, .69), (.615, 0, .52), (.575, 0, .30), (.33, 0, .175)], 8), .042)
    ear = N(lambda p: smax(e(p), F(.33) - np.sqrt(p.x * p.x + p.y * p.y), .01), e.c, e.r)          # nothing of the ear inside the mug
    m = suni(.045, body, ear)
    return ssub(.008, m, torus((0, 0, .715), .363, .010), torus((0, 0, .085), .363, .010))


def sign():
    """a stand with two empty windows: number above, word below. Looks to -y; z = 0 is the floor"""
    b = extr(rpoly([(-.80, -.47), (.80, -.47), (.80, .47), (-.80, .47)], .11), .055, .024).at((0, 0, 1.44), rx(90))
    b = ssub(.012, b, box((0, -.062, 1.585), (.67, .036, .215), .025), box((0, -.062, 1.165), (.67, .036, .115), .025))
    legs = suni(.05, cyl((.50, .02, .03), (.50, .02, 1.05), .040, .01), box((.50, .02, .025), (.085, .20, .025), .018)).mx()
    screws = uni(sph((.735, -.050, 1.035), .020), sph((.735, -.050, 1.845), .020)).mx()
    return suni(.030, b, legs) | screws


def cherry():
    f = suni(.03, sph((-.012, 0, 0), .083), sph((.016, 0, .002), .080))
    return ssub(.045, f, sph((0, 0, .118), .040))


def stem():
    c = spline([(0, 0, .060, .0085), (.010, .004, .15, .0075), (.045, .008, .24, .0080), (.095, .010, .305, .0130)], 8)         # x, y, z, radius
    return tube(c[:, :3], c[:, 3])


# ---------------------------------------------------------------- soft things: a net for every frame, called by frameparts.py
def jelly(a=0.0, b=0.0, s=1.0):
    """fluted jelly; a, b = lean, s = height. The formula of the resting body is asked at the place where the point came from"""
    w = s ** -.5
    body, dent = cone((0, 0, 0), (0, 0, .52), .44, .31, .075), sph((0, 0, .665), .165)

    def f(p):
        z = p.z / F(s)
        x, y = (p.x - z * z * F(a)) / F(w), (p.y - z * z * F(b)) / F(w)
        q = P(x, y, z, None, 0.0)
        rho = np.sqrt(x * x + y * y)
        d = body(q) - np.cos(np.arctan2(y, x) * F(10)) * step(.10, .30, rho) * F(.021)
        return smax(d, -dent(q), .05) * F(min(w, s))
    return N(f, (0, 0, .26), .80)


# ---------------------------------------------------------------- previews: ./pv mug 34,front,side   (returns middle, width, height / width)
def pv_mug():
    import bl, mats as M
    bl.load('mug', M.toy_paint('mug', c=(.46, .035, .022), chips=.55))
    return (.08, 0, .42), 1.45, .8


def pv_sign():
    import bl, mats as M
    bl.load('sign', M.toy_paint('sign', c=(.020, .155, .150), chips=.5, seed=3))
    return (0, 0, .96), 2.2, 1.0


def pv_cherry():
    import bl, mats as M
    bl.load('cherry', bl.plain('cherry', (.42, .008, .012), .18, coat=1.0)), bl.load('stem', bl.plain('stem', (.10, .16, .03), .5))
    return (0, 0, .10), .55, 1.0


def pv_jelly():
    import bl, film
    bl.load('p_jelly', film.jelly_mat())
    return (0, 0, .26), 1.25, .8


PREVIEW = {'mug': pv_mug, 'sign': pv_sign, 'cherry': pv_cherry, 'jelly': pv_jelly}

if __name__ == '__main__':
    if wanted('mug'):
        mesh('mug', mug(), (-.45, -.45, -.06), (.74, .45, .88), .0055, curv=WORN)
    if wanted('sign'):
        mesh('sign', sign(), (-.90, -.28, -.05), (.90, .30, 2.00), .0065, curv=WORN)
    if wanted('cherry'):
        mesh('cherry', cherry(), (-.14, -.14, -.14), (.14, .14, .14), .0032)
    if wanted('stem'):
        mesh('stem', stem(), (-.05, -.05, .02), (.15, .06, .36), .0020)
    if wanted('p_jelly'):                                      # the jelly at rest, only for ./pv jelly
        mesh('p_jelly', jelly(), (-.60, -.60, -.06), (.60, .60, .62), .0070, curv={'edge': .02, 'cav': .05}, vecs={'rest': lambda v, n: v})
