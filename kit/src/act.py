"""act.py : who does what, when. Only numbers as functions of time t (seconds); modelling, filming, words and checks all read them HERE. No Blender in this file.
Upper part = helpers, stay as they are. Lower part = your film."""
import math

import numpy as np

TAU = 2 * math.pi
EA = {'i': lambda k: k * k, 'i3': lambda k: k ** 3, 'o': lambda k: 1 - (1 - k) ** 2, 'o3': lambda k: 1 - (1 - k) ** 3, 'o5': lambda k: 1 - (1 - k) ** 5,
      's': lambda k: k * k * (3 - 2 * k), 'io': lambda k: 4 * k ** 3 if k < .5 else 1 - (2 - 2 * k) ** 3 / 2, 'l': lambda k: k,
      'b': lambda k: 1 + 2.7 * (k - 1) ** 3 + 1.7 * (k - 1) ** 2,
      'e': lambda k: 1 if k >= 1 else 1 - math.exp(-6 * k) * math.cos(k * math.pi * 2.5) * (1 - k)}
# easing INTO a key: s soft, o o3 o5 fast start, i i3 slow start, io both, l even, b goes over the goal once, e springs


def V(*a):
    return np.array(a, float)


def K(t, *ks):
    """keys (time, value[, easing into it]); value = number or list"""
    if t <= ks[0][0]:
        return ks[0][1] if np.isscalar(ks[0][1]) else np.array(ks[0][1], float)
    for a, b in zip(ks[:-1], ks[1:]):
        if t < b[0]:
            k = EA[b[2] if len(b) > 2 else 's']((t - a[0]) / (b[0] - a[0]))
            A, B = (a[1], b[1]) if np.isscalar(b[1]) else (np.array(a[1], float), np.array(b[1], float))
            return A + (B - A) * k
    return ks[-1][1] if np.isscalar(ks[-1][1]) else np.array(ks[-1][1], float)


cl = lambda v, a=0.0, b=1.0: min(b, max(a, v))
rg = lambda t, a, f, d: 0.0 if t <= a else math.exp(-d * (t - a)) * math.sin(TAU * f * (t - a))       # rings after a hit at a: f times a second, d = how fast it dies
bp = lambda t, a, b: 0.0 if t <= a or t >= b else math.sin(math.pi * (t - a) / (b - a))              # one hump
wn = lambda t, a, b, f=.08, g=.08: EA['s'](cl((t - a) / f)) * EA['s'](cl((b - t) / g))               # on between a and b, soft
osc = lambda t, hz, p=0.0: math.sin(TAU * hz * t + p)


def lag(t, f, hz, k, damp):
    """how far a soft thing (string, lock of hair) trails behind point f(t): a spring that is pulled along; hz = its speed, k = farthest, damp about .1 to 1"""
    dt = 1 / 120
    n = int(min(max(t, 0), 1.2) / dt)
    x, v = V(0, 0, 0), V(0, 0, 0)
    w = TAU * hz * .5
    u = t - n * dt
    a0 = f(u)
    v0 = (f(u) - f(u - dt)) / dt
    for i in range(n):
        u += dt
        a1 = f(u)
        v1 = (a1 - a0) / dt
        acc = (v1 - v0) / dt
        a0, v0 = a1, v1
        v = v + (-acc * .55 - x * w * w - v * 2 * damp * .30 * w) * dt
        x = x + v * dt
    m = np.linalg.norm(x)
    return x * (k / max(k, m)) if m > 0 else x


# ================================================================ YOUR FILM from here. Example: a cherry falls on a jelly
FPS, FRAMES = 30, 30


def time(i):
    """moment of the story in picture i. Slow motion or a shot put in later is made here and nowhere else"""
    return i / FPS


def scene(i):
    """number of the stretch: frames whose things do not belong together get different numbers and a Blender of their own"""
    return 0


# places and marks in the scene: x to the right, y AWAY from the camera, z up; about 1 unit = 1/3 of the width of the picture
MUG_AT, JELLY_AT, SIGN_AT = V(-.52, -.34, 0), V(.56, -.30, .035), V(.02, .46, 0)
BOX = (2.60, 2.45)                                             # what must be seen in every shape of the picture, width x height at the target
FOCUS = V(0, -.45, .60)
POP, LAND = .40, .62                                           # the cherry comes, it lands


def eye(t):
    """camera: place and target. A real move; the lens stays"""
    return K(t, (0, (-.42, -6.6, 1.95), 'l'), (1.0, (.10, -6.5, 1.75), 'l')), V(0, 0, .92)


def mug_turn(t):
    return K(t, (0, 196.0), (1.0, 214.0))


def sign_tilt(t):
    return -3.0 + 1.6 * rg(t, LAND, 5, 5)


def jelly(t):
    """state of the jelly: leans in x, leans in y, height; it still trembles at the beginning, the cherry sets it going"""
    a = .10 * rg(t, -.10, 3.0, 2.6) + .30 * rg(t, LAND, 4.0, 3.2)
    b = .10 * rg(t, LAND + .03, 3.4, 3.0)
    return a, b, 1 - .16 * rg(t, LAND, 4.0, 4.2)


def jelly_point(r, t):
    """resting place of points (n,3) -> place at t. The volume stays: what is lower is wider"""
    a, b, s = jelly(t)
    r = np.asarray(r, float)
    w, z = s ** -.5, r[..., 2]
    return np.stack([r[..., 0] * w + a * z * z, r[..., 1] * w + b * z * z, z * s], -1)


def jelly_rest(v, t):
    """the way back: place at t -> resting place"""
    a, b, s = jelly(t)
    v = np.asarray(v, float)
    w, z = s ** -.5, v[..., 2] / s
    return np.stack([(v[..., 0] - a * z * z) / w, (v[..., 1] - b * z * z) / w, z], -1)


def cherry(t):
    """place, lean in degrees, size. Before it comes it keeps the place where it will appear: parked far away, the blur of motion would draw a line across the picture"""
    t = max(t, POP)
    seat = lambda u: JELLY_AT + jelly_point(V(0, 0, .505), u) + V(0, 0, .072)
    p = V(*seat(LAND)[:2], K(t, (POP, 1.10), (POP + .11, 1.17, 'o'), (LAND, seat(LAND)[2], 'i'))) if t < LAND else seat(t)
    return p, 10 + 60 * jelly(t)[0], K(t, (POP, .02), (POP + .13, 1.0, 'b'))


def cherry_seen(t):
    return t >= POP - 1e-6


def words(i):
    """what is laid on the empty signs of picture i AFTER filming: sign -> text, colour, glow. A new word, number or language needs no new filming"""
    t = time(i)
    g = K(t, (LAND, 248), (LAND + .16, 257, 'o'))
    return {'number': dict(text=f'{g:.0f} g', color=(255, 172, 48), glow=.9 + .5 * bp(t, LAND, LAND + .3)),
            'word': dict(text='CHERRY JELLY', color=(38, 58, 56), glow=0.0)}
