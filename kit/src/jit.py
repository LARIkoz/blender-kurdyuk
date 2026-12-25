"""Records a distance formula of sdf.py once and runs it as compiled code (tape.cpp) instead of thousands of small numpy calls.
fast(shape) -> a function of P like the shape itself; if the formula uses something unknown here, the shape comes back unchanged (numpy: right, but 3 to 13 times slower).
Can be recorded: + - * / ** %, comparisons and & | ~ on them, np.maximum minimum abs sqrt exp sin cos arctan arctan2 sign floor where clip interp, ln smin smax noise of sdf.py.
Cannot: if on a value of the point, astype(int), indexing with a point value, np.stack, whole arrays as operands. STAT tells what fell back and why.
JIT=0 in the environment switches it off; without g++ or on a processor without AVX2 it switches itself off with a message."""
import ctypes
import os
import subprocess
import sys

import numpy as np
from numpy.lib.mixins import NDArrayOperatorsMixin

ON = os.environ.get('JIT', '1') != '0'
F = np.float32
OPS = ('ADD SUB MUL DIV MAX MIN POW ATAN2 MOD LT LE GT GE AND OR NEG ABS SQRT EXP SIN COS ATAN SIGN FLOOR NOT SQR CUBE P4 COPY '
       'SEL SMIN SMAX LEN3 LEN2 CAPS DOT3 DOT3P NOISE TAB2 INTERP MOVX').split()
O = {n: i for i, n in enumerate(OPS)}
SH = (7,)                                                       # arrays a formula makes "like the points" are recognised by this length
_lib = None
STAT = dict(ok=0, no=0, why=set())


class No(Exception):
    pass


class _Tab(ctypes.Structure):
    _fields_ = [('t', ctypes.c_void_p), ('n0', ctypes.c_int32), ('n1', ctypes.c_int32), ('t2', ctypes.c_void_p)]


def lib():
    global _lib
    if _lib is None:
        import sdf
        here = os.path.dirname(os.path.abspath(__file__))
        so, src = os.path.join(here, 'tape.so'), os.path.join(here, 'tape.cpp')
        if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src):
            subprocess.run(['g++', '-O3', '-march=native', '-ffast-math', '-shared', '-fPIC', src, '-o', f'{so}.{os.getpid()}'], check=True)
            os.replace(f'{so}.{os.getpid()}', so)
        L = ctypes.CDLL(so)
        p = ctypes.c_void_p
        L.run.argtypes = [p, ctypes.c_int, p, p, ctypes.c_int, ctypes.c_int, p, p, p, p, ctypes.c_long]
        L.run.restype = None
        L.tables.argtypes = [p, p]
        a, b = np.ascontiguousarray(sdf._perm, np.int32), np.ascontiguousarray(sdf._g3, F)
        L.tables(a.ctypes.data, b.ctypes.data)
        _lib = L
    return _lib


def ready():
    """can formulas be compiled here? If not, say it once and go on with numpy"""
    global ON
    if ON and _lib is None:
        try:
            lib()
        except (OSError, subprocess.CalledProcessError) as e:
            ON = False
            print('compiled formulas are off, numpy is used (slow):', e, file=sys.stderr, flush=True)
    return ON


class Rec:
    def __init__(s):
        s.code, s.C, s.ci, s.seen, s.tabs, s.keep = [], [], {}, {}, [], []

    def const(s, v):
        v = float(v)
        k = s.ci.get(v)
        if k is None:
            k = s.ci[v] = len(s.C)
            s.C.append(v)
        return ~k

    def block(s, vals):
        """constants that stand side by side"""
        key = tuple(map(float, vals))
        k = s.ci.get(key)
        if k is None:
            k = s.ci[key] = len(s.C)
            s.C.extend(key)
        return ~k

    def arg(s, v):
        if isinstance(v, T):
            return v.i
        if isinstance(v, np.ndarray) and v.ndim:
            if v.shape == SH and (v == v.flat[0]).all():
                return s.const(v.flat[0])
            raise No('array operand')
        if isinstance(v, (int, float, bool, np.number, np.bool_, np.ndarray)):
            return s.const(v)
        raise No(f'operand {type(v)}')

    def put(s, op, a, b=-1, c=-1, d=-1, kind='f', raw=False):
        if not raw:
            a, b, c = [q if isinstance(q, int) and not isinstance(q, bool) and k else s.arg(q) for q, k in ((a, 0), (b, 0), (c, 0))]
        key = (op, a, b, c, d)
        i = s.seen.get(key)
        if i is None:
            s.code.append(key)
            i = s.seen[key] = len(s.code) + 2
        return T(s, i, kind)

    def tab(s, t, t2=None):
        for k, (a, b) in enumerate(s.keep):
            if a is t and b is t2:
                return k
        s.keep.append((t, t2))
        return len(s.keep) - 1


BIN = {np.add: 'ADD', np.subtract: 'SUB', np.multiply: 'MUL', np.true_divide: 'DIV', np.maximum: 'MAX', np.minimum: 'MIN', np.arctan2: 'ATAN2', np.remainder: 'MOD',
       np.less: 'LT', np.less_equal: 'LE', np.greater: 'GT', np.greater_equal: 'GE'}
UNA = {np.negative: 'NEG', np.absolute: 'ABS', np.fabs: 'ABS', np.sqrt: 'SQRT', np.exp: 'EXP', np.sin: 'SIN', np.cos: 'COS', np.arctan: 'ATAN', np.sign: 'SIGN', np.floor: 'FLOOR', np.square: 'SQR'}
LOG = {np.bitwise_and: 'AND', np.logical_and: 'AND', np.bitwise_or: 'OR', np.logical_or: 'OR'}
CMP = {'LT', 'LE', 'GT', 'GE'}


class T(NDArrayOperatorsMixin):
    """value of a formula at all points: kind f number, b yes / no (kept as 1 / 0)"""
    __slots__ = ('r', 'i', 'k')
    shape, ndim, size, dtype = SH, 1, SH[0], np.dtype(F)

    def __init__(s, r, i, k='f'):
        s.r, s.i, s.k = r, i, k

    def __bool__(s):
        raise No('truth of a formula')

    def __array__(s, *a, **k):
        raise No('formula turned into an array')

    def __len__(s):
        return SH[0]

    def astype(s, dt, copy=True):
        if np.dtype(dt).kind != 'f':
            raise No('astype ' + str(dt))
        return T(s.r, s.i, 'f')

    def __array_ufunc__(s, uf, method, *a, **kw):
        if method != '__call__' or [k for k, v in kw.items() if k != 'dtype' and v is not None]:
            raise No(f'{uf} {method}')
        r = s.r
        if uf in BIN:
            n = BIN[uf]
            return r.put(O[n], a[0], a[1], kind='b' if n in CMP else 'f')
        if uf in UNA:
            return r.put(O[UNA[uf]], a[0])
        if uf in LOG:
            if any(isinstance(q, T) and q.k != 'b' for q in a):
                raise No('bits of numbers')
            return r.put(O[LOG[uf]], a[0], a[1], kind='b')
        if uf in (np.invert, np.logical_not):
            if a[0].k != 'b':
                raise No('bits of numbers')
            return r.put(O['NOT'], a[0], kind='b')
        if uf is np.power:
            e = a[1]
            if not isinstance(e, T) and np.ndim(e) == 0:
                n = {2.0: 'SQR', 3.0: 'CUBE', 4.0: 'P4'}.get(float(e))
                if n:
                    return r.put(O[n], a[0])
            return r.put(O['POW'], a[0], a[1])
        raise No(uf.__name__)

    def __array_function__(s, fn, types, a, kw):
        r = s.r
        if fn is np.where and len(a) == 3:
            c = a[0]
            if not isinstance(c, T):
                raise No('where')
            return r.put(O['SEL'], c, a[1], a[2])
        if fn is np.clip:
            lo, hi = a[1], a[2]
            return np.minimum(np.maximum(a[0], lo), hi)
        if fn is np.interp and isinstance(a[0], T) and not kw:
            xs, ys = np.asarray(a[1], F), np.asarray(a[2], F)
            for k, (p, q) in enumerate(r.keep):
                if q is not None and p.shape == xs.shape and (p == xs).all() and (q == ys).all():
                    break
            else:
                r.keep.append((xs, ys))
                k = len(r.keep) - 1
            return r.put(O['INTERP'], r.arg(a[0]), -1, k, raw=True)
        if fn in (np.shape, np.ndim, np.size):
            return {np.shape: SH, np.ndim: 1, np.size: SH[0]}[fn]
        if fn in (np.zeros_like, np.ones_like):
            return np.full(SH, float(fn is np.ones_like), F)
        raise No(fn.__name__)


# ---------------------------------------------------------------- whole pieces of sdf.py as one step (called there when the points are a formula)
def smin(a, b, k, op='SMIN'):
    r = (a if isinstance(a, T) else b).r
    return r.put(O[op], r.arg(a), r.arg(b), r.block([k]), raw=True)


def ln(x, y, z):
    r = next(q for q in (x, y, z) if isinstance(q, T)).r
    return r.put(O['LEN3'], r.arg(x), r.arg(y), r.arg(z), raw=True)


def caps(p, vals):
    r = p.x.r
    return r.put(O['CAPS'], r.arg(p.x), r.arg(p.y), r.arg(p.z), r.block(vals), raw=True)


def dot3(p, t, m):
    r = next(q for q in (p.x, p.y, p.z) if isinstance(q, T)).r
    return r.put(O['DOT3'], r.arg(p.x), r.arg(p.y), r.arg(p.z), r.block([*t, *m]), raw=True)


def noise(x, y, z):
    r = next(q for q in (x, y, z) if isinstance(q, T)).r
    return r.put(O['NOISE'], r.arg(x), r.arg(y), r.arg(z), raw=True)


def tab2(tb, u, w, l0, l1, ir, res):
    r = (u if isinstance(u, T) else w).r
    return r.put(O['TAB2'], r.arg(u), r.arg(w), r.tab(tb), r.block([l0, l1, ir, res]), raw=True)


NARG = {O[n]: 2 for n in ('ADD SUB MUL DIV MAX MIN POW ATAN2 MOD LT LE GT GE AND OR SMIN SMAX TAB2').split()}
NARG.update({O[n]: 3 for n in ('SEL LEN3 CAPS DOT3 NOISE').split()})


class Prog:
    def __init__(s, r, ret):
        code = r.code
        n = len(code)
        # steps nobody needs go, places are used again as soon as a value is no longer needed
        need = np.zeros(n + 3, bool)
        need[ret] = True
        for k in range(n - 1, -1, -1):
            if need[k + 3]:
                for q in code[k][1:1 + NARG.get(code[k][0], 1)]:
                    if q >= 0:
                        need[q] = True
        last = {}
        for k in range(n):
            if need[k + 3]:
                for q in code[k][1:1 + NARG.get(code[k][0], 1)]:
                    if q >= 0:
                        last[q] = k
        last[ret] = n + 1
        place, free, top, out = {0: 0, 1: 1, 2: 2}, [], 3, []
        for k in range(n):
            if not need[k + 3]:
                continue
            op, *a = code[k]
            m = NARG.get(op, 1)
            b = [place[q] if (j < m and q >= 0) else q for j, q in enumerate(a)]
            if free:                                         # result never on a place that is read in the same step
                w = free.pop()
            else:
                w, top = top, top + 1
            for q in {q for q in a[:m] if q >= 0}:
                if last.get(q) == k:
                    free.append(place[q])
            place[k + 3] = w
            out.append((op, w, *b, 0))
        s.code = np.array(out, np.int32).reshape(-1, 7)
        s.C = np.array(r.C + [0.0], F)
        s.nr, s.ret = top, place[ret]
        s.keep = [(np.ascontiguousarray(a, F), None if b is None else np.ascontiguousarray(b, F)) for a, b in r.keep]
        s.tab = (_Tab * max(1, len(s.keep)))()
        for t, (a, b) in zip(s.tab, s.keep):
            t.t, t.n0, t.n1, t.t2 = a.ctypes.data, a.shape[0], a.shape[1] if a.ndim > 1 else 0, None if b is None else b.ctypes.data

    def run(s, x, y, z):
        x, y, z = [np.ascontiguousarray(q, F) for q in (x, y, z)]
        o = np.empty(len(x), F)
        lib().run(s.code.ctypes.data, len(s.code), s.C.ctypes.data, ctypes.addressof(s.tab), s.nr, s.ret, x.ctypes.data, y.ctypes.data, z.ctypes.data, o.ctypes.data, len(x))
        return o


class Fast:
    """stands for the shape"""

    def __init__(s, shp, prog):
        s.shp, s.prog, s.c, s.r = shp, prog, getattr(shp, 'c', None), getattr(shp, 'r', None)

    def __call__(s, p):
        if isinstance(p.x, T) or np.ndim(p.x) != 1:
            return s.shp(p)
        return s.prog.run(p.x, p.y, p.z)


def fast(shp):
    if isinstance(shp, Fast) or not ready():
        return shp
    f = getattr(shp, '_fast', None)
    if f is None:
        f = _fast(shp)
        try:
            shp._fast = f
        except AttributeError:
            pass
    return f


def _fast(shp):
    from sdf import P
    r = Rec()
    try:
        d = shp(P(T(r, 0), T(r, 1), T(r, 2), None, 0.0))
        if not isinstance(d, T):
            raise No('constant')
        f = Fast(shp, Prog(r, d.i))
        lib()
        STAT['ok'] += 1
        return f
    except No as e:
        STAT['no'] += 1
        STAT['why'].add(str(e))
        return shp


def grid(f, lo, res, n):
    """values of a flat formula f(u, w) on a net n[0] x n[1]; None if it cannot be recorded"""
    if not ready():
        return None
    r = Rec()
    try:
        d = f(T(r, 0), T(r, 1))
        g = Prog(r, d.i)
    except No as e:
        STAT['why'].add('grid ' + str(e))
        return None
    u = np.repeat((lo[0] + np.arange(n[0]) * res).astype(F), n[1])
    w = np.tile((lo[1] + np.arange(n[1]) * res).astype(F), n[0])
    return g.run(u, w, w).reshape(n[0], n[1])


_tabs = {}


def once(key, make):
    """flat tables of outlines that never change (windows, doors) are made once per process; at most 60 are kept"""
    if not ON:
        return make()
    v = _tabs.pop(key, None)
    if v is None:
        v = make()
    _tabs[key] = v
    while len(_tabs) > 60:
        _tabs.pop(next(iter(_tabs)))
    return v
