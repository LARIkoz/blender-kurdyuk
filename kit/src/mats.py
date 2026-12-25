"""Materials, all made of words, no picture files needed. Every maker returns a Blender material; the same call = the same material, made once.
Names of colours are linear numbers. `edge` and `cav` are masks of the net (mesh(..., curv={'edge': .016, 'cav': .045})): without them the wear simply does not appear."""
from bl import *  # noqa: F401,F403
from bl import Mat, col, srgb

_done = {}


def once(f):
    def g(*a, **k):
        key = (f.__name__, a, tuple(sorted(k.items())))
        if key not in _done:
            _done[key] = f(*a, **k)
        return _done[key]
    return g


TEAL = (0.016, 0.155, 0.150)
TEAL_L = (0.020, 0.205, 0.195)
OCHRE = (0.62, 0.285, 0.018)


# ================================================================ metal, paint, glass
@once
def toy_paint(name='toy_paint', c=TEAL_L, chips=0.5, scale=1.0, seed=0.0, rough=0.30, under=(0.42, 0.43, 0.44)):
    """thick enamel on cast zinc: worn through on edges, scratches, dust in the corners"""
    m = Mat(name)
    p = m.map(m.co(), loc=(seed, seed * 0.7, 0))
    e = m.attr('edge')
    big, mid, fine = m.noise(3.1 * scale, 3, 0.6, v=p), m.noise(17 * scale, 5, 0.62, v=p), m.noise(70 * scale, 3, 0.6, v=p)
    # chips: sharp edges first, a few in the open
    h = m.add(m.mul(e, 1.9), m.add(m.mul(m.sub(mid, 0.5), 0.85), m.add(m.mul(m.sub(big, 0.5), 0.75), m.mul(m.sub(fine, 0.5), 0.35))))
    chip = m.rng(h, 0.60 - 0.30 * chips, 0.635 - 0.30 * chips)
    spots = m.rng(m.voro(9 * scale, m.map(p, sc=(1, 1.6, 1))), 0.050, 0.035)
    spots = m.mul(spots, m.rng(big, 0.56, 0.60))
    # long scratches
    sv = m.map(p, sc=(2.0, 34, 34), rot=(12, 24, 38))
    sc1 = m.rng(m.noise(2.2 * scale, 2, 0.5, v=sv), 0.705, 0.725)
    sv2 = m.map(p, sc=(30, 1.6, 30), rot=(-20, 8, -15))
    sc2 = m.rng(m.noise(2.0 * scale, 2, 0.5, v=sv2), 0.715, 0.735)
    scr = m.mul(m.mx(sc1, sc2), m.rng(m.noise(2.4 * scale, 2, v=p), 0.42, 0.62))
    bare = m.mx(chip, m.mul(spots, 0.9))
    bare = m.mx(bare, m.mul(scr, 0.55))
    tone = m.mix(m.mul(big, 0.35), c, tuple(v * 0.72 for v in c))
    # fine dirt in the grooves
    dirt = m.rng(m.attr('cav'), -0.02, -0.22)
    tone = m.mix(m.mul(dirt, 0.55), tone, (0.020, 0.022, 0.020))
    # dust lies on what looks up
    up = m.sep(m.geo('Normal'))[2]
    dust = m.mul(m.rng(up, 0.45, 1.0), m.rng(m.noise(11 * scale, 6, 0.7, v=p), 0.42, 0.75))
    tone = m.mix(m.mul(dust, 0.16), tone, (0.42, 0.40, 0.36))
    # paler rim of paint round a chip
    rim = m.mul(m.rng(h, 0.52 - 0.30 * chips, 0.60 - 0.30 * chips), m.inv(chip))
    tone = m.mix(m.mul(rim, 0.25), tone, tuple(min(1, v * 2.2 + 0.03) for v in c))
    colr = m.mix(bare, tone, m.mix(fine, under, tuple(v * 0.55 for v in under)))
    ro = m.add(rough, m.add(m.mul(dust, 0.30), m.mul(m.sub(fine, 0.5), 0.10)))
    ro = m.mix(bare, ro, 0.42)
    b = m.bump(m.inv(bare), 0.55, 0.004)
    b = m.bump(m.noise(26 * scale, 2, 0.5, v=p), 0.05, 0.01, b)
    m.bsdf(color=colr, rough=ro, metal=m.mul(bare, 0.92), coat=m.mul(m.inv(bare), m.sub(1.0, m.mul(dust, 0.7))), coatr=m.add(0.045, m.mul(m.rng(mid, 0.45, 0.8), 0.13)), normal=b)
    return m.m


@once
def car_paint(name='car_paint', c=TEAL, low=(0.62, 0.18)):
    """old paint of a large thing that stands outside, waxed by hand; low = heights of the object between which the road dirt grows"""
    m = Mat(name)
    big, fine = m.noise(2.0, 3), m.noise(34, 4, 0.6)
    dirt = m.rng(m.attr('cav'), -0.02, -0.25)
    z = m.sep(m.co())[2]
    low = m.mul(m.rng(z, *low), m.rng(m.noise(7, 6, 0.65), 0.30, 0.75))
    t = m.mix(m.mul(big, 0.4), c, tuple(v * 0.75 for v in c))
    t = m.mix(m.mul(dirt, 0.6), t, (0.012, 0.013, 0.012))
    t = m.mix(m.mul(low, 0.45), t, (0.075, 0.062, 0.045))
    m.bsdf(color=t, rough=m.add(0.34, m.mul(low, 0.3)), metal=0.0, coat=m.sub(1.0, m.mul(low, 0.75)), coatr=m.add(0.03, m.mul(m.rng(fine, 0.5, 0.9), 0.10)),
           normal=m.bump(m.noise(210, 2), 0.012, 0.002))
    return m.m


@once
def chrome(name='chrome', wear=0.35, c=(0.80, 0.80, 0.79), rough=0.07):
    m = Mat(name)
    n1, n2 = m.noise(9, 5, 0.65), m.noise(60, 3, 0.6)
    spot = m.mul(m.rng(m.noise(42, 4, 0.7), 0.63, 0.70), wear)
    r = m.add(rough, m.add(m.mul(m.rng(n1, 0.42, 0.72), 0.22 * wear + 0.04), m.mul(n2, 0.05)))
    m.bsdf(color=m.mix(spot, c, (0.16, 0.10, 0.06)), metal=m.sub(1.0, m.mul(spot, 0.7)), rough=m.add(r, m.mul(spot, 0.4)),
           normal=m.bump(m.noise(24, 2), 0.03 + 0.05 * wear, 0.01))
    return m.m


@once
def steel(name='steel', c=(0.42, 0.43, 0.44), rough=0.34, wear=0.5):
    m = Mat(name)
    n1, n2 = m.noise(6, 5, 0.6), m.noise(80, 3, 0.7)
    g = m.rng(m.noise(13, 6, 0.7), 0.50, 0.74)
    m.bsdf(color=m.mix(m.mul(g, wear), c, (0.05, 0.045, 0.04)), metal=1.0, rough=m.add(rough, m.add(m.mul(n1, 0.16), m.mul(n2, 0.08))), normal=m.bump(n2, 0.05, 0.003))
    return m.m


@once
def brass(name='brass', c=(0.72, 0.46, 0.16), rough=0.22, wear=0.6):
    m = Mat(name)
    g = m.rng(m.noise(9, 6, 0.7), 0.44, 0.72)
    e = m.rng(m.attr('edge'), 0.05, 0.30)
    t = m.mix(m.mul(g, wear), c, (0.14, 0.085, 0.03))
    m.bsdf(color=m.mix(m.mul(e, 0.5), t, (0.95, 0.70, 0.34)), metal=1.0, rough=m.add(rough, m.mul(g, 0.28)), normal=m.bump(m.noise(40, 3), 0.05, 0.004))
    return m.m


@once
def rubber(name='rubber', c=(0.018, 0.018, 0.019), dust=0.5, rough=0.62):
    m = Mat(name)
    e = m.attr('edge') if dust else 0.0
    d = m.mul(m.rng(m.noise(14, 6, 0.7), 0.35, 0.8), dust)
    t = m.mix(d, c, (0.12, 0.105, 0.085))
    m.bsdf(color=t, rough=m.add(rough, m.mul(d, 0.25)), spec=0.35, normal=m.bump(m.noise(90, 3), 0.08, 0.004))
    return m.m


def _seethrough(name, tint, rough, spec, fac):
    """cheap clear pane: straight view through plus mirror at flat angles"""
    m = Mat(name)
    tr = m.n('BsdfTransparent', {'Color': tint})
    n = m.bump(m.noise(3.0, 2), 0.02, 0.02)
    gl = m.n('BsdfGlossy', {'Color': (1, 1, 1), 'Roughness': rough, 'Normal': n})
    f = m.n('Fresnel', {'IOR': spec, 'Normal': n}).outputs[0]
    lp = m.n('LightPath')
    f = m.mul(m.mul(m.mul(f, fac), m.inv(lp.outputs['Is Shadow Ray'])), m.inv(m.geo('Backfacing')))     # inside the pane there is no mirror
    m.done(m.mixsh(f, tr, gl))
    return m


@once
def glass(name='glass', tint=(0.86, 0.95, 0.94), rough=0.02):
    return _seethrough(name, tint, rough, 1.5, 0.35).m


@once
def smudged_glass(name='smudged', tint=(0.88, 0.95, 0.94)):
    m = Mat(name)
    tr = m.n('BsdfTransparent', {'Color': tint})
    g = m.n('BsdfGlossy', {'Color': (1, 1, 1), 'Roughness': 0.03})
    d = m.n('BsdfDiffuse', {'Color': (0.55, 0.55, 0.50)})
    lp = m.n('LightPath')
    f = m.mul(m.n('Fresnel', {'IOR': 1.5}).outputs[0], 1.3)
    a = m.mixsh(m.mul(m.mul(m.mul(f, 0.5), m.inv(m.geo('Backfacing'))), m.inv(lp.outputs['Is Shadow Ray'])), tr, g)
    s = m.mul(m.rng(m.noise(6, 7, 0.72), 0.45, 0.80), 0.025)
    m.done(m.mixsh(s, a, d))
    return m.m


# ================================================================ eyes
@once
def toon_eye(name='toon_eye', glow=0.10, r_iris=0.40, r_pup=0.27, iris=(0.02, 0.18, 0.17)):
    """big flat iris of a thing that has a face; ball of radius 1 after scaling, the object carries look, lookx, looky"""
    m = Mat(name)
    v = m.n('VectorMath', {0: m.co()}, operation='NORMALIZE').outputs[0]

    def dot(k):
        q = m.n('Attribute', attribute_name=k, attribute_type='OBJECT').outputs['Vector']
        return m.n('VectorMath', {0: v, 1: q}, operation='DOT_PRODUCT').outputs['Value']
    x, y, z = dot('lookx'), dot('looky'), dot('look')
    ang = m.mth('ARCCOSINE', z)
    a = m.mth('ARCTAN2', y, x)
    st = m.noise(3.0, 3, 0.7, v=m.comb(m.mul(m.mth('COSINE', a), 6), m.mul(m.mth('SINE', a), 6), m.mul(ang, 1.5)))
    ir = m.mix(m.rng(st, 0.35, 0.7), iris, tuple(min(1, c * 3.2 + 0.03) for c in iris))
    ir = m.mix(m.rng(ang, r_iris - 0.05, r_iris), ir, (0.004, 0.012, 0.012))
    w = m.mix(m.rng(ang, r_iris, r_iris + 0.32), (0.93, 0.93, 0.90), (0.80, 0.83, 0.82))
    c = m.mix(m.rng(ang, r_iris - 0.012, r_iris + 0.012), ir, w)
    c = m.mix(m.rng(ang, r_pup - 0.012, r_pup + 0.012), (0.002, 0.002, 0.002), c)
    e = m.rng(ang, r_iris, r_iris + 0.02)
    m.bsdf(color=c, rough=0.30, coat=1.0, coatr=0.02, emit=(1.0, 0.93, 0.80), emits=m.mul(e, glow))
    return m.m


# ================================================================ paper
@once
def paper(name='paper', img=None, c=(0.84, 0.81, 0.74)):
    """thin paper, light comes through. In the print (picture on uv) channel R = dark ink, G = red ink, on the outer side only"""
    m = Mat(name)
    uv = m.co('UV')
    inside = m.geo('Backfacing')                       # the blank side is grey-blue: where it shows, the strip runs behind
    f = m.noise(260, 3, 0.7)
    base = m.mix(m.mul(m.rng(m.noise(5, 4), 0.4, 0.8), 0.16), c, tuple(v * 0.80 for v in c))
    base = m.mix(inside, base, (0.115, 0.150, 0.165))
    if img:
        ink = m.sep(m.img(img, uv, ext='EXTEND', data=True))
        base = m.mix(m.mul(m.mul(ink[0], 0.86), m.inv(inside)), base, (0.045, 0.05, 0.075))
        base = m.mix(m.mul(m.mul(ink[1], 0.97), m.inv(inside)), base, (0.50, 0.006, 0.010))
    cre = m.add(m.mul(m.noise(8, 4, 0.55), 1.0), m.mul(f, 0.06))
    n = m.bump(cre, 0.10, 0.03)
    d = m.n('BsdfDiffuse', {'Color': base, 'Roughness': 0.6, 'Normal': n})
    t = m.n('BsdfTranslucent', {'Color': m.mix(0.5, base, (0.9, 0.72, 0.5)), 'Normal': n})
    g = m.n('BsdfGlossy', {'Color': (1, 1, 1), 'Roughness': 0.48, 'Normal': n})
    s = m.mixsh(0.26, d, t)
    s = m.mixsh(0.035, s, g)
    m.done(s)
    return m.m


# ================================================================ glowing things
AMBER = (1.0, 0.30, 0.018)


@once
def neon(name='neon', c=AMBER, st=9.0):
    m = Mat(name)
    e = m.n('Emission', {'Color': c, 'Strength': st})
    m.done(e)
    return m.m


@once
def dark(name='dark', c=(0.006, 0.007, 0.007), rough=0.5):
    return plain(name, c, rough)


# ================================================================ people
def set_look(o, lx, ly, iris=0.44):
    """where an eyeball looks: lx to the right, ly up, degrees; 0, 0 = to the camera side (-y). Set it for every frame; nothing is modelled for it"""
    a, b = math.radians(lx), math.radians(ly)
    l = Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)))
    r = l.cross(Vector((0, 0, 1))).normalized() * -1
    u = l.cross(r).normalized()
    if u.z < 0:
        u = -u
    o['look'], o['lookx'], o['looky'], o['iris'] = tuple(l), tuple(r), tuple(u), float(iris)
    o.update_tag()


@once
def eye(name='eye', iris=(0.085, 0.032, 0.010), r_iris=0.44, r_pup=0.21, white=(0.90, 0.88, 0.84), glow=0.0):
    """ball of an eye; the object carries look, lookx, looky"""
    m = Mat(name)
    v = m.n('VectorMath', {0: m.co()}, operation='NORMALIZE').outputs[0]

    def dot(k):
        q = m.n('Attribute', attribute_name=k, attribute_type='OBJECT').outputs['Vector']
        return m.n('VectorMath', {0: v, 1: q}, operation='DOT_PRODUCT').outputs['Value']
    x, y, z = dot('lookx'), dot('looky'), dot('look')
    ang = m.mth('ARCCOSINE', z)
    a = m.mth('ARCTAN2', y, x)
    st = m.noise(3.0, 3, 0.7, v=m.comb(m.mul(m.mth('COSINE', a), 7), m.mul(m.mth('SINE', a), 7), m.mul(ang, 1.5)))
    # iris is brighter at the bottom, as if light fell through it
    low = m.rng(y, 0.25, -0.40)
    ir = m.mix(m.rng(st, 0.35, 0.7), iris, tuple(min(1, c * 1.9 + 0.01) for c in iris))
    ir = m.mix(m.mul(low, 0.75), ir, tuple(min(1, c * 4.5 + 0.03) for c in iris))
    ir = m.mix(m.rng(ang, r_iris - 0.10, r_iris - 0.01), ir, tuple(c * 0.12 for c in iris))
    w = m.mix(m.rng(ang, r_iris + 0.1, r_iris + 0.85), white, tuple(c * q for c, q in zip(white, (0.86, 0.74, 0.70))))
    c = m.mix(m.rng(ang, r_iris - 0.02, r_iris + 0.02), ir, w)
    c = m.mix(m.rng(ang, r_pup - 0.02, r_pup + 0.02), (0.002, 0.002, 0.002), c)
    m.bsdf(color=c, rough=0.35, coat=1.0, coatr=0.02, emit=white, emits=glow)
    return m.m


@once
def skin(name='skin', c=(0.62, 0.335, 0.205), red=(0.60, 0.17, 0.10), lip=(0.42, 0.13, 0.095), stubble=0.0, scale=0.05):
    m = Mat(name)
    lips, cheek, ins = m.attr('lips'), m.attr('cheek'), m.attr('in')
    n1, pores = m.noise(7, 4, 0.6), m.noise(130, 3, 0.6)
    t = m.mix(m.rng(n1, 0.30, 0.75), c, tuple(v * q for v, q in zip(c, (0.90, 0.80, 0.74))))
    t = m.mix(m.mul(cheek, 0.50), t, red)
    t = m.mix(m.mul(lips, 0.75), t, lip)
    if stubble:
        sb = m.attr('beard')
        dots = m.rng(m.voro(95), 0.33, 0.16)
        t = m.mix(m.mul(sb, 0.42 * stubble), t, (0.11, 0.095, 0.085))
        t = m.mix(m.mul(m.mul(sb, dots), 0.65 * stubble), t, (0.03, 0.025, 0.022))
    t = m.mix(ins, t, (0.10, 0.012, 0.010))
    t = m.mix(m.mul(m.attr('lash'), 0.92), t, (0.030, 0.012, 0.008))
    r = m.add(0.40, m.add(m.mul(m.sub(pores, 0.5), 0.14), m.mul(m.rng(n1, 0.4, 0.7), 0.06)))
    r = m.mix(m.mx(m.mul(lips, 0.9), ins), r, 0.24)
    b = m.bump(pores, 0.05, 0.004)
    m.bsdf(color=t, rough=r, sss=0.55, sssr=(1.0, 0.36, 0.18), ssss=scale, spec=0.45, coat=0.08, coatr=0.35, normal=b, sheen=0.08, sheent=(1, 0.8, 0.7))
    return m.m


@once
def vinyl(name='vinyl', c=(0.66, 0.37, 0.235), rough=0.36, wear=0.5, sss=0.22, scale=0.03, masks=True, gloss=0.25, under=(0.72, 0.60, 0.48)):
    """soft toy plastic: even colour, seam dirt, rubbed edges"""
    m = Mat(name)
    n1, fine = m.noise(5, 4, 0.6), m.noise(150, 2, 0.5)
    t = m.mix(m.mul(m.rng(n1, 0.35, 0.8), 0.30), c, tuple(v * 0.78 for v in c))
    e, cv = m.attr('edge'), m.attr('cav')
    if masks:
        lips, cheek, ins = m.attr('lips'), m.attr('cheek'), m.attr('in')
        t = m.mix(m.mul(cheek, 0.62), t, (0.62, 0.13, 0.075))
        t = m.mix(m.mul(lips, 0.90), t, (0.40, 0.085, 0.060))
    rub = m.rng(m.add(m.mul(e, 1.6), m.mul(m.sub(m.noise(23, 5, 0.65), 0.5), 0.75)), 0.40, 0.47)
    t = m.mix(m.mul(rub, wear), t, under)
    t = m.mix(m.mul(m.rng(cv, -0.03, -0.24), 0.55), t, tuple(v * 0.12 for v in c))
    if masks:
        t = m.mix(ins, t, (0.085, 0.010, 0.009))
    m.bsdf(color=t, rough=m.add(rough, m.add(m.mul(m.sub(fine, 0.5), 0.10), m.mul(rub, 0.12))), sss=sss, sssr=(1, 0.5, 0.3), ssss=scale, coat=gloss, coatr=0.22,
           normal=m.bump(m.add(fine, m.mul(m.noise(16, 2), 2.0)), 0.035, 0.004))
    return m.m


@once
def teeth(name='teeth', c=(0.86, 0.80, 0.68)):
    m = Mat(name)
    m.bsdf(color=c, rough=0.22, sss=0.3, sssr=(1, 0.8, 0.6), ssss=0.02, coat=0.6, coatr=0.08)
    return m.m


# ================================================================ cloth, leather, hair
@once
def cloth(name='cloth', c=OCHRE, worn=None, wear=0.35, dirt=0.0, sheen=0.35, grain=230, bump=0.22, rough=0.82, stripe=None, knit=0.0, rest=False):
    m = Mat(name)
    if rest:                                  # cloth of a moving body: the pattern sticks to the point, not to the room
        m.base = m.n('Attribute', attribute_name='rest').outputs['Vector']
    big, g = m.noise(3.5, 4, 0.6), m.noise(grain, 3, 0.75)
    e, cv = m.attr('edge'), m.attr('cav')
    worn = worn or tuple(min(1, v * 1.7 + 0.03) for v in c)
    t = m.mix(m.mul(m.rng(big, 0.3, 0.8), 0.45), c, tuple(v * 0.70 for v in c))
    if stripe:
        s = m.wave(stripe[1], 0.4, 1, 1, v=m.co(), d='X')
        t = m.mix(m.rng(s, 0.62, 0.70), t, stripe[0])
    t = m.mix(m.mul(m.rng(m.add(e, m.mul(m.sub(g, 0.5), 0.10)), 0.03, 0.26), wear), t, worn)
    t = m.mix(m.mul(m.rng(cv, 0.0, -0.22), 0.55), t, tuple(v * 0.30 for v in c))
    t = m.mix(m.mul(m.rng(g, 0.35, 0.7), 0.16), t, tuple(min(1, v * 1.35) for v in c))
    if dirt:
        d = m.mul(m.rng(m.noise(4.2, 7, 0.72), 0.52, 0.66), dirt)
        t = m.mix(m.mul(d, 0.75), t, (0.022, 0.018, 0.013))
        rough = m.mix(m.mul(d, 0.7), rough, 0.38)
    h = m.mul(g, 1.0)
    if knit:
        h = m.add(h, m.mul(m.wave(knit, 1.0, 1, 1, d='Z'), 0.6))
    m.bsdf(color=t, rough=rough, spec=0.25, sheen=sheen, sheenr=0.42, sheent=worn, normal=m.bump(h, bump, 0.0035))
    return m.m


@once
def leather(name='leather', c=(0.060, 0.030, 0.016), rough=0.45):
    m = Mat(name)
    e = m.attr('edge')
    n, w = m.noise(6, 6, 0.65), m.voro(60, feature='F1')
    t = m.mix(m.mul(m.rng(n, 0.35, 0.75), 0.6), c, tuple(v * 0.45 for v in c))
    t = m.mix(m.mul(m.rng(e, 0.08, 0.28), 0.6), t, tuple(min(1, v * 3.4) for v in c))
    m.bsdf(color=t, rough=m.add(rough, m.mul(m.sub(n, 0.5), 0.25)), normal=m.bump(w, 0.12, 0.004), coat=0.15, coatr=0.3)
    return m.m


@once
def hair_mat(name='hair', c=(0.030, 0.014, 0.008), rough=0.30, var=0.25, ior=1.32):
    m = Mat(name)
    try:
        h = m.n('BsdfHairPrincipled', {'Color': col(c), 'Roughness': rough, 'Radial Roughness': 0.38, 'Random Color': var, 'Random Roughness': 0.2, 'IOR': ior}, model='CHIANG', parametrization='COLOR')     # low IOR: less white shine, so a cool lamp does not turn dark hair grey
    except Exception:
        h = m.n('BsdfHairPrincipled', {'Color': col(c), 'Roughness': rough})
    m.done(h)
    return m.m


# ================================================================ wood
def _grain(m, off=(0.6, 0.35, 0.0), f=9.0, d=1.6, long=0.10, rot=(0, 0, 0), seed=0.0):
    """yearly rings of a trunk that runs along z of the object, cut anywhere"""
    p = m.map(m.co(), sc=(1, 1, long), rot=rot, loc=(off[0] + seed, off[1], off[2]))
    w = m.wave(f, d, 3, 1.4, v=p, kind='RINGS', d='Z', prof='SAW')
    fib = m.noise(26, 5, 0.7, v=m.map(m.co(), sc=(3.2, 3.2, 0.16), rot=rot, loc=(seed, 0, 0)))
    pore = m.rng(m.noise(60, 2, 0.6, v=m.map(m.co(), sc=(3.0, 3.0, 0.10), rot=rot)), 0.62, 0.70)
    return w, fib, pore


@once
def wood(name='wood', c=(0.46, 0.255, 0.110), c2=(0.235, 0.105, 0.036), f=9.0, long=0.10, rot=(0, 0, 0), rough=0.42, coat=0.25, dirt=0.4, seed=0.0, bump=0.12, d=1.6):
    m = Mat(name)
    w, fib, pore = _grain(m, f=f, long=long, rot=rot, seed=seed, d=d)
    t = m.mix(m.rng(w, 0.25, 1.0, smooth=False), c, c2)
    t = m.mix(m.mul(m.rng(fib, 0.35, 0.75), 0.45), t, c2)
    t = m.mix(m.mul(pore, 0.5), t, tuple(v * 0.35 for v in c2))
    e, cv = m.attr('edge'), m.attr('cav')
    grime = m.mul(m.mx(m.rng(cv, -0.02, -0.20), m.mul(m.rng(m.noise(3.2, 6, 0.7), 0.52, 0.72), 0.6)), dirt)
    t = m.mix(grime, t, (0.030, 0.018, 0.010))
    t = m.mix(m.mul(m.rng(e, 0.06, 0.26), 0.35), t, tuple(min(1, v * 1.5) for v in c))
    m.bsdf(color=t, rough=m.add(rough, m.add(m.mul(fib, 0.10), m.mul(grime, 0.2))), coat=coat, coatr=0.25, normal=m.bump(m.add(m.mul(w, 0.5), m.add(m.mul(fib, 0.6), m.mul(m.inv(pore), 0.5))), bump, 0.006))
    return m.m


@once
def painted_wood(name, c, wear=0.5, mask=None, under=(0.46, 0.255, 0.110), under2=(0.235, 0.105, 0.036), rough=0.40, seed=0.0, f=9.0, long=0.10, rot=(0, 0, 0), dirt=0.5, coat=0.18, scale=1.0, ring=None, second=(0.060, 0.115, 0.165)):
    """old paint on wood. mask: name of a mask where the second colour lies, ring: rings (mask `ring`) in a third"""
    m = Mat(name)
    w, fib, pore = _grain(m, f=f, long=long, rot=rot, seed=seed)
    wd = m.mix(m.rng(w, 0.25, 1.0, smooth=False), under, under2)
    wd = m.mix(m.mul(m.rng(fib, 0.35, 0.75), 0.45), wd, under2)
    p = m.map(m.co(), loc=(seed, seed * 0.6, 0.2))
    big, mid = m.noise(2.6 * scale, 4, 0.62, v=p), m.noise(15 * scale, 6, 0.68, v=m.map(p, sc=(1, 1, 0.45)))
    e, cv = m.attr('edge'), m.attr('cav')
    paint = c if mask is None else m.mix(m.attr(mask), c, second)
    if ring:
        rc = m.mul(m.attr('ring'), m.inv(m.attr(mask)) if mask else 1.0)
        paint = m.mix(rc, paint, ring)
    paint = m.mix(m.mul(m.rng(big, 0.35, 0.75), 0.35), paint, m.mix(0.55, paint, (0.03, 0.025, 0.02)))
    h = m.add(m.mul(e, 1.7), m.add(m.mul(m.sub(mid, 0.5), 1.15), m.add(m.mul(m.sub(big, 0.5), 0.75), m.mul(m.sub(fib, 0.5), 0.30))))
    bare = m.rng(h, 0.62 - 0.34 * wear, 0.665 - 0.34 * wear)
    t = m.mix(bare, paint, wd)
    grime = m.mul(m.mx(m.rng(cv, -0.02, -0.20), m.mul(m.rng(m.noise(3.4, 7, 0.72, v=m.map(p, loc=(4, 2, 1))), 0.54, 0.70), 0.75)), dirt)
    t = m.mix(grime, t, (0.024, 0.018, 0.012))
    r = m.mix(bare, m.add(rough, m.mul(grime, 0.15)), 0.62)
    b = m.bump(m.inv(bare), 0.45, 0.004)
    b = m.bump(m.add(m.mul(w, 0.35), m.mul(fib, 0.7)), 0.09, 0.006, b)
    m.bsdf(color=t, rough=r, coat=m.mul(m.inv(bare), coat), coatr=0.22, normal=b)
    return m.m


@once
def card(name='card', c=(0.40, 0.29, 0.17), rough=0.85, fleck=0.5):
    """grey cardboard with fibres"""
    m = Mat(name)
    f = m.noise(75, 4, 0.75, v=m.map(m.co(), sc=(1, 1, 2.4)))
    g = m.noise(3.0, 5, 0.65)
    t = m.mix(m.mul(m.rng(f, 0.35, 0.70), fleck), c, tuple(v * 0.62 for v in c))
    t = m.mix(m.mul(m.rng(g, 0.45, 0.8), 0.35), t, tuple(v * 0.55 for v in c))
    e = m.geo('Pointiness')
    m.bsdf(color=t, rough=rough, spec=0.2, normal=m.bump(m.add(f, m.mul(g, 0.8)), 0.16, 0.004))
    return m.m


@once
def printed(name, img, rough=0.6, gloss=0.15, worn=0.5):
    """printed paper glued on a box: picture on uv, rubbed corners"""
    m = Mat(name)
    uv = m.co('UV')
    t = m.img(img, uv)
    n = m.noise(7, 6, 0.7)
    x, y, _ = m.sep(uv)[0:3]
    ed = m.mn(m.mn(x, m.inv(x)), m.mn(y, m.inv(y)))
    rub = m.rng(m.add(m.mul(ed, 3.5), m.mul(m.sub(n, 0.5), 0.5)), 0.085, 0.045)
    t = m.mix(m.mul(rub, worn), t, (0.52, 0.43, 0.30))
    t = m.mix(m.mul(m.rng(m.noise(2.4, 5), 0.5, 0.8), 0.25), t, (0.12, 0.085, 0.05))
    m.bsdf(color=t, rough=rough, coat=gloss, coatr=0.3, normal=m.bump(m.noise(60, 3), 0.06, 0.004))
    return m.m


@once
def desk(name='desk', thumb=None):
    """varnished table top, about 5 units wide: big grain, scratches, dust; thumb=(x, y): the print of a thumb in the dust there"""
    m = Mat(name)
    co = m.co()
    p = m.map(co, sc=(0.16, 1, 1), loc=(0.3, 0.17, 0))
    n0 = m.noise(1.2, 4, 0.55, v=p)
    w = m.wave(1.55, 9.0, 4, 1.1, v=p, d='Y', prof='SAW')
    fib = m.noise(9, 6, 0.72, v=m.map(co, sc=(0.25, 6.5, 1)))
    pore = m.rng(m.noise(22, 3, 0.6, v=m.map(co, sc=(0.16, 5.5, 1))), 0.60, 0.68)
    a, b = (0.215, 0.098, 0.038), (0.082, 0.032, 0.012)
    t = m.mix(m.rng(w, 0.15, 1.0, smooth=False), a, b)
    t = m.mix(m.mul(m.rng(fib, 0.3, 0.75), 0.55), t, b)
    t = m.mix(m.mul(pore, 0.55), t, (0.016, 0.007, 0.003))
    t = m.mix(m.mul(m.rng(n0, 0.4, 0.7), 0.3), t, (0.28, 0.135, 0.052))
    # scratches
    s = 0
    for i, (sx, sy, rt) in enumerate(((1.1, 26, 22), (0.9, 30, -37), (1.4, 24, 71))):
        q = m.rng(m.noise(1.6, 2, 0.5, v=m.map(co, sc=(sx, sy, 1), rot=(0, 0, rt), loc=(i * 3.1, 0, 0))), 0.715, 0.735)
        q = m.mul(q, m.rng(m.noise(0.9, 2, v=m.map(co, loc=(i * 5, 2, 0))), 0.48, 0.60))
        s = q if i == 0 else m.mx(s, q)
    t = m.mix(m.mul(s, 0.55), t, (0.34, 0.20, 0.10))
    # dust, one thumb-print
    d = m.mul(m.rng(m.noise(1.15, 5, 0.6), 0.34, 0.72), m.rng(m.noise(95, 3, 0.75), 0.36, 0.66))
    th = m.map(co, loc=(-thumb[0], -thumb[1], 0)) if thumb else m.comb(9.0, 9.0, 0.0)
    th = m.map(th, rot=(0, 0, 28), sc=(1 / 0.29, 1 / 0.40, 1))
    x, y, z = m.sep(th)[0:3]
    r = m.mth('SQRT', m.add(m.mul(x, x), m.mul(y, y)))
    ins = m.rng(m.add(r, m.mul(m.sub(m.noise(5, 3), 0.5), 0.12)), 1.0, 0.90)
    arch = m.add(m.mth('SQRT', m.add(m.mul(x, x), m.mul(m.mul(m.add(y, 0.25), m.add(y, 0.25)), 0.55))), m.mul(m.sub(m.noise(1.6, 2, v=th), 0.5), 0.35))
    rid = m.mth('SINE', m.mul(arch, 62))
    rid = m.rng(rid, -0.25, 0.25)
    pr = m.mul(ins, m.mul(rid, m.rng(m.noise(3.0, 3, v=th), 0.25, 0.42)))
    d = m.mul(d, m.sub(1.0, m.mul(ins, 0.80)))
    d = m.mx(m.mul(d, 0.60), 0.0)
    t = m.mix(m.mul(d, 0.50), t, (0.33, 0.30, 0.26))
    t = m.mix(m.mul(pr, 0.55), t, (0.44, 0.40, 0.35))
    ro = m.add(m.add(0.38, m.mul(fib, 0.12)), m.add(m.mul(d, 0.55), m.mul(pr, 0.45)))
    h = m.sub(m.add(m.mul(fib, 0.35), m.mul(m.inv(pore), 0.5)), m.mul(s, 1.2))
    m.bsdf(color=t, rough=ro, coat=m.mul(0.30, m.inv(m.mx(d, pr))), coatr=0.28, normal=m.bump(h, 0.12, 0.010))
    return m.m


@once
def eye2(name='eye2', iris=(0.085, 0.032, 0.010), white=(0.90, 0.88, 0.84)):
    """like eye(), but the size of the iris comes from the object, so fear can shrink it"""
    m = Mat(name)
    v = m.n('VectorMath', {0: m.co()}, operation='NORMALIZE').outputs[0]

    def dot(k):
        q = m.n('Attribute', attribute_name=k, attribute_type='OBJECT').outputs['Vector']
        return m.n('VectorMath', {0: v, 1: q}, operation='DOT_PRODUCT').outputs['Value']
    x, y, z = dot('lookx'), dot('looky'), dot('look')
    ri = m.n('Attribute', attribute_name='iris', attribute_type='OBJECT').outputs['Fac']
    ang = m.mth('DIVIDE', m.mth('ARCCOSINE', z), ri)                # 1 = rim of the iris
    a = m.mth('ARCTAN2', y, x)
    st = m.noise(3.0, 3, 0.7, v=m.comb(m.mul(m.mth('COSINE', a), 7), m.mul(m.mth('SINE', a), 7), m.mul(ang, 0.8)))
    low = m.rng(y, 0.25, -0.40)
    ir = m.mix(m.rng(st, 0.35, 0.7), iris, tuple(min(1, c * 1.9 + 0.01) for c in iris))
    ir = m.mix(m.mul(low, 0.80), ir, tuple(min(1, c * 5.0 + 0.03) for c in iris))
    ir = m.mix(m.rng(ang, 0.80, 0.98), ir, tuple(c * 0.12 for c in iris))
    w = m.mix(m.rng(ang, 1.2, 2.9), white, tuple(c * q for c, q in zip(white, (0.86, 0.74, 0.70))))
    c = m.mix(m.rng(ang, 0.965, 1.035), ir, w)
    c = m.mix(m.rng(ang, 0.44, 0.50), (0.002, 0.002, 0.002), c)
    m.bsdf(color=c, rough=0.35, coat=1.0, coatr=0.02)
    return m.m


@once
def glassy(name='drop'):
    """a drop of water: bright rim, clear middle"""
    m = Mat(name)
    f = m.n('LayerWeight', {'Blend': 0.35}).outputs['Facing']
    m.done(m.mixsh(m.rng(f, 0.1, 0.9, 0.25, 0.9), m.n('BsdfTransparent'), m.n('BsdfGlossy', {'Color': (0.85, 0.95, 1.0), 'Roughness': 0.15})))
    return m.m


@once
def foam(name='foam'):
    """milky drops"""
    m = Mat(name)
    f = m.n('LayerWeight', {'Blend': 0.4}).outputs['Facing']
    s = m.mixsh(0.55, m.n('BsdfGlossy', {'Color': (0.9, 0.97, 1.0), 'Roughness': 0.12}), m.n('BsdfDiffuse', {'Color': (0.62, 0.78, 0.84)}))
    m.done(m.mixsh(m.rng(f, 0.0, 0.8, 0.30, 0.95), m.n('BsdfTransparent'), s))
    return m.m


@once
def workwear(name, c, band):
    """clean workwear with light bands (mask `trim`); the net needs the vector `rest`"""
    m = Mat(name)
    m.base = m.n('Attribute', attribute_name='rest').outputs['Vector']
    g, big = m.noise(240, 3, .75), m.noise(3.5, 4, .6)
    t = m.mix(m.mul(m.rng(big, .3, .8), .35), c, tuple(v * .72 for v in c))
    t = m.mix(m.mul(m.rng(m.attr('edge'), .03, .26), .22), t, tuple(min(1, v * 1.8 + .02) for v in c))
    t = m.mix(m.mul(m.rng(m.attr('cav'), 0.0, -.22), .50), t, tuple(v * .30 for v in c))
    t = m.mix(m.attr('trim'), t, band)
    m.bsdf(color=t, rough=m.mix(m.attr('trim'), .74, .40), spec=.28, sheen=.25, sheenr=.4, sheent=tuple(min(1, v * 2 + .05) for v in c), normal=m.bump(g, .20, .0035))
    return m.m


def screen(name, img, k=1.0):
    """a picture that shines and looks in the finished film like the file (inverse of the film look, tex/lut.json). Node 'pic' = the picture, 'gain' = brightness"""
    import json
    import bl as B_
    if not os.path.exists(B_.ROOT + '/tex/lut.json'):
        raise SystemExit('STOP: no tex/lut.json. Make it once for the look of this film: bl45 lut.py')
    T_ = json.load(open(B_.ROOT + '/tex/lut.json'))
    lo, hi = min(T_['y']), max(T_['y'])
    m = Mat(name)
    c = m.img(img, m.co('UV'), ext='EXTEND', data=True)
    c.node.name = 'pic'
    s = m.n('SeparateColor', {0: c})
    o = []
    for i in range(3):
        f = m.t.nodes.new('ShaderNodeFloatCurve')
        cu = f.mapping.curves[0]
        P_ = list(zip(T_['d'], T_['y']))
        while len(cu.points) < len(P_):
            cu.points.new(.5, .5)
        for q, (a, b) in zip(cu.points, P_):
            q.location = (a, (b - lo) / (hi - lo))
            q.handle_type = 'VECTOR'
        f.mapping.update()
        m.put(f.inputs['Value'], s.outputs[i])
        o.append(m.mth('POWER', 2.0, m.add(m.mul(f.outputs[0], hi - lo), lo)))
    g = m.n('Value')
    g.name = 'gain'
    g.outputs[0].default_value = k
    m.done(m.n('Emission', {'Color': m.n('CombineColor', {0: o[0], 1: o[1], 2: o[2]}).outputs[0], 'Strength': g.outputs[0]}))
    return m.m
