"""Sculpting kit: shapes as signed distance formulas -> quad meshes with exact normals and per-point masks.

A shape N is a function P -> distance (negative inside). P holds x,y,z arrays plus a bounding sphere, so far
away parts are skipped cheaply. mesh() samples only blocks near the surface, builds a surface-net mesh,
pulls the points onto the true surface and stores normals and masks. Runs on fork processes, numpy only.
"""
import math
import multiprocessing as mp
import os
import sys
import time

import numpy as np

import jit

os.environ.setdefault('OMP_NUM_THREADS', '1')
NT = int(os.environ.get('NT', '4'))
F = np.float32
OUT = os.environ.get('MESH_DIR') or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'mesh')
CULL = [0.25]


class P:
    __slots__ = ('x', 'y', 'z', 'c', 'r')

    def __init__(s, x, y, z, c=None, r=0.0):
        s.x, s.y, s.z, s.c, s.r = x, y, z, c, r


def pts(a):
    a = np.asarray(a, F)
    lo, hi = a.min(0), a.max(0)
    c = (lo + hi) * 0.5
    r = float(np.sqrt(((a - c) ** 2).sum(1).max()))
    return P(a[:, 0], a[:, 1], a[:, 2], (float(c[0]), float(c[1]), float(c[2])), r)


def ln(x, y, z):
    if isinstance(x, jit.T) or isinstance(y, jit.T) or isinstance(z, jit.T):
        return jit.ln(x, y, z)
    return np.sqrt(x * x + y * y + z * z)


class N:
    """Distance shape with an optional bounding sphere (c, r) of its solid part."""

    def __init__(s, f, c=None, r=None):
        s.f, s.c, s.r = f, (None if c is None else (float(c[0]), float(c[1]), float(c[2]))), r

    def __call__(s, p):
        if s.c is not None and p.c is not None:
            a, b = s.c, p.c
            d = math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2) - s.r - p.r
            if d > CULL[0]:
                return np.full(p.x.shape, d, F)
        return s.f(p)

    # ---- placement
    def at(s, t=(0, 0, 0), R=None, sc=1.0):
        t = [float(v) for v in t]
        M = np.eye(3) if R is None else np.asarray(R, float)
        m = [[F(M[i, j] / sc) for j in range(3)] for i in range(3)]
        md = M / sc

        def f(p):
            if any(isinstance(v, jit.T) for v in (p.x, p.y, p.z)):
                d = s(P(*[jit.dot3(p, t, md[:, j]) for j in range(3)], None, p.r / sc))
                return d if sc == 1.0 else d * F(sc)
            x, y, z = p.x - F(t[0]), p.y - F(t[1]), p.z - F(t[2])
            c = None
            if p.c is not None:
                q = (p.c[0] - t[0], p.c[1] - t[1], p.c[2] - t[2])
                c = tuple(float(md[0, j] * q[0] + md[1, j] * q[1] + md[2, j] * q[2]) for j in range(3))
            q = P(m[0][0] * x + m[1][0] * y + m[2][0] * z,
                  m[0][1] * x + m[1][1] * y + m[2][1] * z,
                  m[0][2] * x + m[1][2] * y + m[2][2] * z, c, p.r / sc)
            d = s(q)
            return d if sc == 1.0 else d * F(sc)
        c = None
        if s.c is not None:
            c = M @ np.array(s.c) * sc + np.array(t)
        return N(f, c, None if s.r is None else s.r * sc)

    def mx(s):
        """mirror: the shape is given for x > 0"""
        def f(p):
            return s(P(np.abs(p.x), p.y, p.z, None if p.c is None else (abs(p.c[0]), p.c[1], p.c[2]), p.r))
        return N(f, None if s.c is None else (0, s.c[1], s.c[2]), None if s.r is None else s.r + abs(s.c[0]))

    def my(s):
        def f(p):
            return s(P(p.x, np.abs(p.y), p.z, None if p.c is None else (p.c[0], abs(p.c[1]), p.c[2]), p.r))
        return N(f, None if s.c is None else (s.c[0], 0, s.c[2]), None if s.r is None else s.r + abs(s.c[1]))

    # ---- hard operations
    def __or__(s, o):
        return uni(s, o)

    def __and__(s, o):
        return N(lambda p: np.maximum(s(p), o(p)), s.c, s.r)

    def __sub__(s, o):
        return N(lambda p: np.maximum(s(p), -o(p)), s.c, s.r)

    def off(s, v):
        return N(lambda p: s(p) - F(v), s.c, None if s.r is None else s.r + max(v, 0))

    def shell(s, t):
        """only the skin, t thick to the inside"""
        return N(lambda p: np.maximum(s(p), -(s(p) + F(t))), s.c, s.r)

    def disp(s, g, m=0.0):
        """push the surface out by g(p) (g may be negative), m = biggest push"""
        return N(lambda p: s(p) - g(p), s.c, None if s.r is None else s.r + m)


def _bs(ns):
    if any(n.c is None for n in ns):
        return None, None
    c = np.mean([n.c for n in ns], 0)
    return c, max(float(np.linalg.norm(np.array(n.c) - c)) + n.r for n in ns)


def uni(*ns):
    ns = [n for n in ns if n is not None]
    c, r = _bs(ns)

    def f(p):
        d = ns[0](p)
        for n in ns[1:]:
            d = np.minimum(d, n(p))
        return d
    return N(f, c, r)


def smin(a, b, k):
    if isinstance(a, jit.T) or isinstance(b, jit.T):
        return jit.smin(a, b, k)
    h = np.maximum(F(k) - np.abs(a - b), 0) / F(k)
    return np.minimum(a, b) - h * h * F(k * 0.25)


def smax(a, b, k):
    if isinstance(a, jit.T) or isinstance(b, jit.T):
        return jit.smin(a, b, k, 'SMAX')
    h = np.maximum(F(k) - np.abs(a - b), 0) / F(k)
    return np.maximum(a, b) + h * h * F(k * 0.25)


def suni(k, *ns):
    ns = [n for n in ns if n is not None]
    c, r = _bs(ns)

    def f(p):
        d = ns[0](p)
        for n in ns[1:]:
            d = smin(d, n(p), k)
        return d
    return N(f, c, r)


def sint(k, *ns):
    def f(p):
        d = ns[0](p)
        for n in ns[1:]:
            d = smax(d, n(p), k)
        return d
    return N(f, ns[0].c, ns[0].r)


def ssub(k, a, *bs):
    def f(p):
        d = a(p)
        for b in bs:
            d = smax(d, -b(p), k)
        return d
    return N(f, a.c, a.r)


# ---------------------------------------------------------------- basic shapes
def sph(c, r):
    c = [F(v) for v in c]
    return N(lambda p: ln(p.x - c[0], p.y - c[1], p.z - c[2]) - F(r), c, r)


def ell(c, r, R=None):
    a = [F(v) for v in r]
    a2 = [F(v * v) for v in r]

    def f(p):
        k0 = ln(p.x / a[0], p.y / a[1], p.z / a[2])
        k1 = ln(p.x / a2[0], p.y / a2[1], p.z / a2[2])
        return k0 * (k0 - 1) / np.maximum(k1, F(1e-6))
    return N(f, (0, 0, 0), max(r)).at(c, R)


def cap(a, b, ra, rb=None):
    """rod from a to b, radius ra -> rb"""
    rb = ra if rb is None else rb
    A = np.asarray(a, float)
    B = np.asarray(b, float)
    d = B - A
    L2 = max(float(d @ d), 1e-12)
    m = (A + B) / 2
    ax, ay, az = [F(v) for v in A]
    dx, dy, dz = [F(v) for v in d]
    vals = (*A, *d, 1 / L2, ra, rb - ra)

    def f(p):
        if isinstance(p.x, jit.T) and isinstance(p.y, jit.T) and isinstance(p.z, jit.T):
            return jit.caps(p, vals)
        x, y, z = p.x - ax, p.y - ay, p.z - az
        h = np.clip((x * dx + y * dy + z * dz) / F(L2), 0, 1)
        return ln(x - h * dx, y - h * dy, z - h * dz) - (F(ra) + h * F(rb - ra))
    return N(f, m, math.sqrt(L2) / 2 + max(ra, rb))


def spline(p, n=8, closed=False):
    """Catmull-Rom through the points, any number of columns"""
    p = np.asarray(p, float)
    m = len(p)
    out = []
    for i in range(m if closed else m - 1):
        if closed:
            a, b, c, d = p[(i - 1) % m], p[i], p[(i + 1) % m], p[(i + 2) % m]
        else:
            a, b, c, d = p[max(i - 1, 0)], p[i], p[i + 1], p[min(i + 2, m - 1)]
        for t in np.arange(n) / n:
            out.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - 3 * c + d - a) * t ** 3))
    if not closed:
        out.append(p[-1])
    return np.array(out)


def tube(p, r, closed=False):
    """rope through points p (n,3), radius r (number or list)"""
    p = np.asarray(p, float)
    n = len(p)
    r = np.full(n, float(r)) if np.isscalar(r) else np.asarray(r, float)
    seg = [(i, (i + 1) % n) for i in range(n if closed else n - 1)]
    c = (p.min(0) + p.max(0)) / 2
    R = float(np.sqrt(((p - c) ** 2).sum(1)).max() + r.max())
    parts = [cap(p[i], p[j], r[i], r[j]) for i, j in seg]
    grp = [uni(*parts[i:i + 6]) for i in range(0, len(parts), 6)]
    u = uni(*grp) if len(grp) > 1 else grp[0]
    return N(u.f, c, R)


def box(c, h, r=0.0, R=None):
    """h = half sizes, r = rounding"""
    hx, hy, hz = [F(max(v - r, 0)) for v in h]

    def f(p):
        x, y, z = np.abs(p.x) - hx, np.abs(p.y) - hy, np.abs(p.z) - hz
        return ln(np.maximum(x, 0), np.maximum(y, 0), np.maximum(z, 0)) + np.minimum(np.maximum(x, np.maximum(y, z)), 0) - F(r)
    return N(f, (0, 0, 0), float(np.linalg.norm(h))).at(c, R)


def axis(d, up=(0, 0, 1)):
    """rotation whose z column is d"""
    d = np.asarray(d, float)
    d = d / np.linalg.norm(d)
    u = np.asarray(up, float)
    if abs(d @ u) > 0.98:
        u = np.array([0, 1.0, 0]) if abs(d[1]) < 0.9 else np.array([1.0, 0, 0])
    x = np.cross(u, d)
    x /= np.linalg.norm(x)
    return np.stack([x, np.cross(d, x), d], 1)


def cyl(a, b, r, rr=0.0):
    """cylinder from a to b with rounded rims rr"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = float(np.linalg.norm(b - a)) / 2

    def f(p):
        q = np.sqrt(p.x * p.x + p.y * p.y) - F(r - rr)
        z = np.abs(p.z) - F(L - rr)
        return np.sqrt(np.maximum(q, 0) ** 2 + np.maximum(z, 0) ** 2) + np.minimum(np.maximum(q, z), 0) - F(rr)
    return N(f, (0, 0, 0), math.hypot(L, r)).at((a + b) / 2, axis(b - a))


def cone(a, b, ra, rb, rr=0.0):
    """cut cone with flat ends"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = float(np.linalg.norm(b - a)) / 2
    s = (rb - ra) / (2 * L)
    q = 1 / math.sqrt(1 + s * s)

    def f(p):
        rho = np.sqrt(p.x * p.x + p.y * p.y)
        m = F((ra + rb) / 2) + p.z * F(s)
        d = (rho - m) * F(q) + F(rr)
        z = np.abs(p.z) - F(L - rr)
        return np.sqrt(np.maximum(d, 0) ** 2 + np.maximum(z, 0) ** 2) + np.minimum(np.maximum(d, z), 0) - F(rr)
    return N(f, (0, 0, 0), math.hypot(L, max(ra, rb))).at((a + b) / 2, axis(b - a))


def torus(c, R, r, ax=(0, 0, 1)):
    def f(p):
        q = np.sqrt(p.x * p.x + p.y * p.y) - F(R)
        return np.sqrt(q * q + p.z * p.z) - F(r)
    return N(f, (0, 0, 0), R + r).at(c, axis(ax))


def halfspace(n, d):
    n = np.asarray(n, float) / np.linalg.norm(n)
    return N(lambda p: p.x * F(n[0]) + p.y * F(n[1]) + p.z * F(n[2]) - F(d))


# ---------------------------------------------------------------- flat outlines
def table2(f, P2, pad=0.12, res=0.0025, kind=None):
    """same 2D field out of a fine table: many-cornered outlines cost one lookup"""
    P2 = np.asarray(P2, float)
    lo, hi = P2.min(0) - pad, P2.max(0) + pad
    res = max(res, float((hi - lo).max()) / 1400)
    n = np.ceil((hi - lo) / res).astype(int) + 1

    def make():
        T = jit.grid(f, lo, res, n)
        if T is None:
            g = np.stack(np.meshgrid(lo[0] + np.arange(n[0]) * res, lo[1] + np.arange(n[1]) * res, indexing='ij'), -1).astype(F)
            T = np.stack([f(g[i, :, 0], g[i, :, 1]) for i in range(n[0])]).astype(F)
        return T
    T = jit.once((kind, P2.tobytes(), pad), make) if kind else make()
    l0, l1, ir, m0, m1 = F(lo[0]), F(lo[1]), F(1 / res), n[0] - 2, n[1] - 2

    def q(u, w):
        if isinstance(u, jit.T) or isinstance(w, jit.T):
            return jit.tab2(T, u, w, l0, l1, ir, res)
        a, b = (u - l0) * ir, (w - l1) * ir
        ca, cb = np.clip(a, 0, F(m0 + 0.999)), np.clip(b, 0, F(m1 + 0.999))
        i, j = ca.astype(np.int32), cb.astype(np.int32)
        fa, fb = ca - i, cb - j
        t = (T[i, j] * (1 - fa) + T[i + 1, j] * fa) * (1 - fb) + (T[i, j + 1] * (1 - fa) + T[i + 1, j + 1] * fa) * fb
        return t + np.sqrt((a - ca) ** 2 + (b - cb) ** 2) * F(res)     # outside the table: go on growing
    return q


def poly2(P2):
    """signed distance to a closed 2D outline"""
    P2 = np.asarray(P2, float)
    n = len(P2)

    def f(u, w):
        d = np.full(u.shape, 1e9, F)
        s = np.ones(u.shape, F)
        for i in range(n):
            a, b = P2[i], P2[i - 1]
            ex, ey = F(b[0] - a[0]), F(b[1] - a[1])
            wx, wy = u - F(a[0]), w - F(a[1])
            t = np.clip((wx * ex + wy * ey) / F(max((b - a) @ (b - a), 1e-12)), 0, 1)
            qx, qy = wx - ex * t, wy - ey * t
            d = np.minimum(d, qx * qx + qy * qy)
            c1 = w >= F(a[1])
            c2 = w < F(b[1])
            c3 = ex * wy > ey * wx
            fl = (c1 & c2 & c3) | (~c1 & ~c2 & ~c3)
            s = np.where(fl, -s, s)
        return s * np.sqrt(d)
    return table2(f, P2, kind='poly') if n > 6 else f


def line2(P2, closed=False):
    """distance to a 2D polyline"""
    P2 = np.asarray(P2, float)
    n = len(P2)

    def f(u, w):
        d = np.full(u.shape, 1e9, F)
        for i in range(n if closed else n - 1):
            a, b = P2[i], P2[(i + 1) % n]
            ex, ey = F(b[0] - a[0]), F(b[1] - a[1])
            wx, wy = u - F(a[0]), w - F(a[1])
            t = np.clip((wx * ex + wy * ey) / F(max((b - a) @ (b - a), 1e-12)), 0, 1)
            qx, qy = wx - ex * t, wy - ey * t
            d = np.minimum(d, qx * qx + qy * qy)
        return np.sqrt(d)
    return table2(f, P2, kind=f'line{closed}') if n > 6 else f


def extr(P2, h, r=0.0):
    """outline in local x,y pushed along local z, half thickness h, rounded rims r"""
    g = poly2(P2)
    P2 = np.asarray(P2, float)
    R = float(np.sqrt((P2 ** 2).sum(1)).max())

    def f(p):
        a = g(p.x, p.y) + F(r)
        z = np.abs(p.z) - F(h - r)
        return np.sqrt(np.maximum(a, 0) ** 2 + np.maximum(z, 0) ** 2) + np.minimum(np.maximum(a, z), 0) - F(r)
    return N(f, (0, 0, 0), math.hypot(R, h))


def rpoly(P2, r, n=6):
    """polygon with rounded corners"""
    P2 = np.asarray(P2, float)
    m = len(P2)
    r = [r] * m if np.isscalar(r) else r
    out = []
    for i in range(m):
        a, b, c = P2[i - 1], P2[i], P2[(i + 1) % m]
        u, w = a - b, c - b
        lu, lw = np.linalg.norm(u), np.linalg.norm(w)
        u, w = u / lu, w / lw
        k = min(r[i], lu * 0.48, lw * 0.48)
        s, e = b + u * k, b + w * k
        for t in np.linspace(0, 1, n):
            out.append((1 - t) ** 2 * s + 2 * t * (1 - t) * b + t * t * e)
    return np.array(out)


def norm_f(g, eps=0.004, c=None, r=None):
    """turn any smooth field g(x,y,z) (negative inside) into a distance"""
    e = F(eps)

    def f(p):
        v = g(p.x, p.y, p.z)
        gx = g(p.x + e, p.y, p.z) - v
        gy = g(p.x, p.y + e, p.z) - v
        gz = g(p.x, p.y, p.z + e) - v
        return v * e / np.maximum(ln(gx, gy, gz), F(1e-9))
    return N(f, c, r)


# ---------------------------------------------------------------- smooth noise for dents and folds
_perm = np.random.RandomState(7).permutation(256).astype(np.int32)
_perm = np.concatenate([_perm, _perm])
_g3 = np.random.RandomState(11).normal(size=(256, 3)).astype(F)
_g3 /= np.linalg.norm(_g3, axis=1, keepdims=True)


def noise(x, y, z):
    if isinstance(x, jit.T) or isinstance(y, jit.T) or isinstance(z, jit.T):
        return jit.noise(x, y, z)
    xi, yi, zi = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32), np.floor(z).astype(np.int32)
    xf, yf, zf = x - xi, y - yi, z - zi
    u, v, w = [t * t * t * (t * (t * 6 - 15) + 10) for t in (xf, yf, zf)]
    xi &= 255
    yi &= 255
    zi &= 255
    r = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                g = _g3[_perm[_perm[_perm[(xi + dx) & 255] + ((yi + dy) & 255)] + ((zi + dz) & 255)]]
                n = g[..., 0] * (xf - dx) + g[..., 1] * (yf - dy) + g[..., 2] * (zf - dz)
                r = r + n * (u if dx else 1 - u) * (v if dy else 1 - v) * (w if dz else 1 - w)
    return (r * F(1.6)).astype(F)


def step(a, b, x):
    t = np.clip((x - F(a)) / F(b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- rotations
def rx(a):
    a = math.radians(a)
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], float)


def ry(a):
    a = math.radians(a)
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], float)


def rz(a):
    a = math.radians(a)
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], float)


# ---------------------------------------------------------------- meshing
def _shared(shape, dtype=F, fill=None):
    n = int(np.prod(shape))
    raw = mp.RawArray('b', n * np.dtype(dtype).itemsize)
    a = np.frombuffer(raw, dtype=dtype, count=n).reshape(shape)
    if fill is not None:
        a[...] = fill
    return a


def _par(fn, n, nt):
    """run fn(i) for i in range(n) on nt fork processes, results go to shared arrays"""
    if n == 0:
        return
    if nt <= 1 or n < 8:
        for i in range(n):
            fn(i)
        return
    ctx = mp.get_context('fork')
    cnt = ctx.Value('i', 0)

    def work():
        while True:
            with cnt.get_lock():
                i = cnt.value
                cnt.value += 4
            if i >= n:
                os._exit(0)
            for j in range(i, min(i + 4, n)):
                fn(j)
    ps = [ctx.Process(target=work) for _ in range(nt)]
    [q.start() for q in ps]
    [q.join() for q in ps]
    if any(q.exitcode for q in ps):
        raise RuntimeError('a meshing worker failed')


def _morton(q):
    q = q.astype(np.uint64)
    out = np.zeros(len(q), np.uint64)
    for b in range(9):
        for a in range(3):
            out |= ((q[:, a] >> np.uint64(b)) & np.uint64(1)) << np.uint64(3 * b + a)
    return out


def _put(a):
    s = _shared(a.shape, F)
    s[...] = a
    return s


def curvature(V, Nn, Q, r, h):
    """same meaning as edge_mask(r), but read off the finished net: cheap enough for every frame"""
    e = np.concatenate([Q[:, [0, 1]], Q[:, [1, 2]], Q[:, [2, 3]], Q[:, [3, 0]]])
    n = len(V)
    a, b = np.concatenate([e[:, 0], e[:, 1]]), np.concatenate([e[:, 1], e[:, 0]])
    c = np.maximum(np.bincount(a, minlength=n), 1).astype(F)
    L = np.stack([np.bincount(a, weights=V[b, i], minlength=n) / c - V[:, i] for i in range(3)], 1)
    d2 = np.bincount(a, weights=((V[b] - V[a]) ** 2).sum(1), minlength=n) / c
    H = -2 * (L * Nn).sum(1) / np.maximum(d2, 1e-12)
    H = np.clip(H * r / 3, -1, 1)
    for _ in range(int(min(40, max(2, (r / h) ** 2 * 0.8)))):
        H = 0.35 * H + 0.65 * np.bincount(a, weights=H[b], minlength=n) / c
    return H.astype(F)


def mesh(name, shp, lo, hi, h, masks=None, nt=None, quiet=False, snap=2, B=14, curv=None, vecs=None, xf=None):
    """sample shp inside lo..hi with cell h, write OUT/name.npz (v, n, q, mask_*)"""
    t0 = time.time()
    nt = nt or NT
    shp = jit.fast(shp)
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    nb = np.maximum(np.ceil((hi - lo) / (h * B)).astype(int), 1)
    n = nb * B
    thr = 1.6 * (0.8661 * B * h) + 2 * h
    CULL[0] = max(0.24, thr * 1.05)                  # wider than the softest melt (k up to 0.20), else square patches show on soft shapes; raise it if you melt with a larger k
    ii = np.stack(np.meshgrid(*[np.arange(k) for k in nb], indexing='ij'), -1).reshape(-1, 3)
    cen = lo + (ii + 0.5) * B * h - 0.5 * h
    cd = _shared((len(cen),))
    CH = 256

    def coarse(i):
        s = slice(i * CH, min((i + 1) * CH, len(cen)))
        cd[s] = shp(pts(cen[s]))
    _par(coarse, (len(cen) + CH - 1) // CH, nt)
    keep = np.flatnonzero(np.abs(cd) < thr)
    D = _shared(tuple(n), F)
    sg = np.where(cd < 0, F(-1), F(1)).reshape(tuple(nb))
    D[...] = np.repeat(np.repeat(np.repeat(sg, B, 0), B, 1), B, 2)
    o = np.arange(B)
    gx, gy, gz = [a.reshape(-1) for a in np.meshgrid(o, o, o, indexing='ij')]
    rad = 0.8661 * (B - 1) * h

    def fine(i):
        b = ii[keep[i]] * B
        w = lo + b * h
        c = w + (B - 1) * h / 2
        q = P((w[0] + gx * h).astype(F), (w[1] + gy * h).astype(F), (w[2] + gz * h).astype(F), tuple(float(v) for v in c), rad)
        D[b[0]:b[0] + B, b[1]:b[1] + B, b[2]:b[2] + B] = shp(q).reshape(B, B, B)
    _par(fine, len(keep), nt)
    t1 = time.time()
    # surface net
    S = D < 0
    if any(S.take(e, ax).any() for ax in range(3) for e in (0, -1)):
        print(f'{name}: ATTENTION, the shape reaches the wall of its box lo..hi and is cut open there', flush=True)
    c8 = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    cnt = np.zeros([k - 1 for k in n], np.uint8)
    for i, j, k in c8:
        cnt += S[i:n[0] - 1 + i, j:n[1] - 1 + j, k:n[2] - 1 + k]
    act = np.flatnonzero((cnt > 0) & (cnt < 8))
    if len(act) == 0:
        raise RuntimeError(f'{name}: empty mesh')
    m = [k - 1 for k in n]
    a0, a1, a2 = np.unravel_index(act, m)
    val = np.stack([D[a0 + i, a1 + j, a2 + k] for i, j, k in c8], 1)
    vs = np.zeros((len(act), 3), F)
    ct = np.zeros(len(act), F)
    for e0 in range(8):
        for ax in range(3):
            e1 = e0 | (4 >> ax)
            if e1 == e0:
                continue
            d0, d1 = val[:, e0], val[:, e1]
            x = (d0 < 0) != (d1 < 0)
            t = np.where(x, d0 / np.where(x, d0 - d1, 1), 0)
            pt = np.zeros((len(act), 3), F) + np.array(c8[e0], F)
            pt[:, ax] = t
            vs += pt * x[:, None]
            ct += x
    vs /= ct[:, None]
    V = (np.stack([a0, a1, a2], 1) + vs) * h + lo
    idx = np.full(int(np.prod(m)), -1, np.int64)
    idx[act] = np.arange(len(act))
    idx = idx.reshape(m)
    Q = []
    for ax in range(3):
        sl0, sl1 = [slice(1, k - 1) for k in n], [slice(1, k - 1) for k in n]
        sl0[ax], sl1[ax] = slice(0, n[ax] - 1), slice(1, n[ax])
        A, C = S[tuple(sl0)], S[tuple(sl1)]
        e = np.argwhere(A != C)
        if len(e) == 0:
            continue
        fl = A[e[:, 0], e[:, 1], e[:, 2]]
        off = np.ones(3, int)
        off[ax] = 0
        e = e + off
        u, w = (ax + 1) % 3, (ax + 2) % 3
        q = []
        for du, dw in ((0, 0), (-1, 0), (-1, -1), (0, -1)):
            f = e.copy()
            f[:, u] += du
            f[:, w] += dw
            q.append(idx[f[:, 0], f[:, 1], f[:, 2]])
        q = np.stack(q, 1)
        q[~fl] = q[~fl][:, ::-1]
        Q.append(q)
    Q = np.concatenate(Q)
    Q = Q[(Q >= 0).all(1)]
    del D, S, cnt, idx
    # tight chunks for the exact passes
    order = np.argsort(_morton(((V - V.min(0)) / (h * 4)).astype(np.int64)), kind='stable')
    inv = np.empty_like(order)
    inv[order] = np.arange(len(order))
    V = _put(V[order])
    Q = inv[Q]
    Nn = _shared(V.shape, F)
    mk = {k: _shared((len(V),), F) for k in (masks or {})}
    CH = 2500
    eps = F(h * 0.6)

    def exact(i):
        s = slice(i * CH, min((i + 1) * CH, len(V)))
        v = np.array(V[s], F)
        for it in range(snap + 1):
            p = pts(v)
            p.r += float(eps) * 2
            d = shp(p)
            g = np.stack([shp(P(p.x + eps, p.y, p.z, p.c, p.r)) - shp(P(p.x - eps, p.y, p.z, p.c, p.r)),
                          shp(P(p.x, p.y + eps, p.z, p.c, p.r)) - shp(P(p.x, p.y - eps, p.z, p.c, p.r)),
                          shp(P(p.x, p.y, p.z + eps, p.c, p.r)) - shp(P(p.x, p.y, p.z - eps, p.c, p.r))], 1) / (2 * eps)
            L = np.maximum(np.sqrt((g * g).sum(1)), 1e-6)
            if it < snap:
                mv = np.clip(d / L, -h * 0.5, h * 0.5)
                v = v - g / L[:, None] * mv[:, None]
        V[s] = v
        Nn[s] = g / L[:, None]
        p = pts(v)
        for k, fn in (masks or {}).items():
            mk[k][s] = fn(p, Nn[s], shp)
    _par(exact, (len(V) + CH - 1) // CH, nt)
    for k, r in (curv or {}).items():                # masks out of the net itself: {'edge': 0.02, 'cav': 0.05}
        mk[k] = curvature(np.array(V), np.array(Nn), Q, r, h)
    V, Nn = np.array(V, F), np.array(Nn, F)
    if xf is not None:                               # modelled in its own small frame, put into place now
        R_, t_ = np.asarray(xf[0], float), np.asarray(xf[1], float)
        V, Nn = (V @ R_.T + t_).astype(F), (Nn @ R_.T).astype(F)
    ve = {'vec_' + k: np.asarray(fn(V, Nn), F) for k, fn in (vecs or {}).items()}
    f = os.path.join(OUT, name + '.npz')
    os.makedirs(os.path.dirname(f), exist_ok=True)
    new = f'{f[:-4]}.{os.getpid()}.npz'                # never half a file: a Blender may be reading just now
    np.savez(new, v=V, n=Nn, q=Q.astype(np.int32), **{'mask_' + k: np.array(a, F) for k, a in mk.items()}, **ve)
    os.replace(new, f)
    if not quiet:
        print(f'{name:22s} {len(V):8d} pts  blocks {len(keep)}/{len(cen)}  {t1 - t0:5.1f}+{time.time() - t1:4.1f}s' + ('' if isinstance(shp, jit.Fast) or not jit.ON else f'   NOT COMPILED, slow: {sorted(jit.STAT["why"])}'), flush=True)
    return len(V)


def edge_mask(r):
    """> 0 on outer edges, < 0 in grooves: how far the shape falls away within radius r"""
    s = r * 0.7071

    def f(p, n, shp):
        t = 0
        for dx, dy, dz in ((1, 1, 0), (1, -1, 0), (-1, 1, 0), (-1, -1, 0), (1, 0, 1), (1, 0, -1), (-1, 0, 1), (-1, 0, -1),
                           (0, 1, 1), (0, 1, -1), (0, -1, 1), (0, -1, -1)):
            t = t + shp(P(p.x + F(s * dx), p.y + F(s * dy), p.z + F(s * dz), p.c, p.r + r))
        return (t / 12 / F(r)).astype(F)
    return f


def wanted(name):
    """which parts to build: names given on the command line, else all"""
    a = [x for x in sys.argv[1:] if not x.startswith('-')]
    return not a or any(name.startswith(x) for x in a)


def spread(jobs, nt):
    """jobs: list of (function, arguments) over nt processes; True when all went well"""
    ctx = mp.get_context('fork')
    q = ctx.Value('i', 0)
    jit.ready()                                      # compiled once here, not by every process

    def work():
        while True:
            with q.get_lock():
                i = q.value
                q.value += 1
            if i >= len(jobs):
                os._exit(0)
            f, a = jobs[i]
            try:
                f(*a)
            except BaseException as ex:              # say which piece failed, then stop
                import traceback
                traceback.print_exc()
                print('FAILED', a, ex, flush=True)
                os._exit(1)
    ps = [ctx.Process(target=work) for _ in range(max(1, min(nt, len(jobs))))]
    [p.start() for p in ps]
    [p.join() for p in ps]
    return all(p.exitcode == 0 for p in ps)
