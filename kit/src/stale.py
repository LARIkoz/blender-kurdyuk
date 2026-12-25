"""stale.py : does the look of a frame depend on what was filmed before it? blcheck stale.py -- --frames 0-29
Builds the stretch like the pass and compares everything that can be seen (shown or hidden, place, thickness, colour, knobs, strength of lamps) in two ways:
STALE = going through the frames forwards and backwards gives different pictures: a thing is not set in every frame.
UNSET = moment() decides in some frames whether a thing is seen, and in others leaves it as it was: it may stand in the room before its time.
Needs no card and no pieces. A single test frame never shows these faults."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import act  # noqa: E402
import filmkit as K  # noqa: E402
import picture  # noqa: E402
from bl import opt  # noqa: E402
from film import Film  # noqa: E402
from framelist import frames_of  # noqa: E402

fr = frames_of(opt('frames', f'0-{act.FRAMES - 1}'))
F, sc = K.begin(Film, fr, *picture.size(390))
R = lambda v, n=3: tuple(round(float(c), n) for c in v)


def knobs(m):
    """numbers of a material that change in the course of the film"""
    return R((n.outputs[0].default_value for n in m.node_tree.nodes if n.type == 'VALUE'), 4) if m and m.use_nodes else ()


def snap(i):
    K.at_frame(F, sc, i, soft=False)
    o_ = {}
    for o in sc.objects:
        if o.type in ('EMPTY', 'CAMERA'):
            continue
        if o.type == 'LIGHT':
            if o.data.energy > 1e-4 and not o.hide_render:
                o_[o.name] = ('lamp', round(o.data.energy, 3), R(o.data.color), R(o.matrix_world.translation))
        elif not o.hide_render:
            m = o.matrix_world
            if abs(m.determinant()) < 1e-12:
                continue                                                  # no size, nothing to see
            o_[o.name] = ('thing', R(c for r in m for c in r), round(getattr(o.data, 'bevel_depth', 0), 4), R(o.color), tuple(knobs(q) for q in getattr(o.data, 'materials', []) if q))
    return o_


A = {i: snap(i) for i in fr}
bad = {}
for i in reversed(fr):
    z = snap(i)
    for n in set(A[i]) | set(z):
        if A[i].get(n) != z.get(n):
            k = 'seen only when later frames were filmed before' if n not in A[i] else 'seen only when earlier frames were filmed before' if n not in z else 'other place, colour or strength'
            bad.setdefault((n, k), []).append(i)
for (n, k), v in sorted(bad.items()):
    print(f'STALE {n}: {k}, {len(v)} frames {min(v)}-{max(v)}')

# put everything on "hidden", then on "seen", before moment(): what does not come out the same was not decided by moment()
things = [o for o in sc.objects if o.type not in ('EMPTY', 'CAMERA')]
was = {o: o.hide_render for o in things}
free = {o.name: [] for o in things}
for i in fr:
    got = []
    for v in (True, False):
        for o in things:
            o.hide_render = v
        F.moment(i)
        got.append([o.hide_render for o in things])
    for o, a, b in zip(things, *got):
        if a != b:
            free[o.name].append(i)
for o in things:
    o.hide_render = was[o]
unset = {n: v for n, v in free.items() if 0 < len(v) < len(fr)}
for n, v in sorted(unset.items()):
    print(f'UNSET {n}: moment() says nothing about it in {len(v)} of {len(fr)} frames, {min(v)}-{max(v)}')
print(f'STALE END {fr[0]}-{fr[-1]}: {len(bad)} differences, {len(unset)} unset things in {len(fr)} frames')
