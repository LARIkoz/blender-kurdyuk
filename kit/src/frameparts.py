"""frameparts.py : models the soft things of every frame. python3 frameparts.py <quality 1 fine .. 2 rough> <frames 0-29 or 0,10,20-30:2> [processes]
Writes mesh/anim/NNNN_<piece>.npz and, last, the list of the pieces mesh/anim/NNNN.json: a frame without that list counts as not modelled. The list must come even when a frame has no soft thing."""
import json
import os
import sys
import time

import numpy as np

import act
import shapes3d as S3
from framelist import frames_of
from sdf import OUT, mesh, spread

DT = 1 / 60                                                      # step to both sides for the speed of the points


def pieces(i, q, put):
    """YOUR soft things of frame i: put(name, shape, lo, hi, cell, curv=.., vecs=..). film.py says under the same name which material and parent the piece gets.
    `rest` = where the point sits on the resting body (the pattern sticks to it), `velocity` = units a second (blur of motion): a net that is new in every frame has neither by itself.
    Hair: put.hair(name, strands (S,K,3), radii (S,K)[, velocity (S,K,3)]); S strands of K points each, places in units of the scene"""
    t = act.time(i)
    put('jelly', S3.jelly(*act.jelly(t)), (-.68, -.62, -.06), (.68, .62, .70), .0080 * q, curv={'edge': .02, 'cav': .05},
        vecs={'rest': lambda v, n: act.jelly_rest(v, t),
              'velocity': lambda v, n: (act.jelly_point(act.jelly_rest(v, t), t + DT) - act.jelly_point(act.jelly_rest(v, t), t - DT)) / (2 * DT)})


# ---------------------------------------------------------------- stays as it is
def frame(i, q):
    made = []

    def put(n, *a, **k):
        mesh(f'anim/{i:04d}_{n}', *a, **{'nt': 1, 'quiet': True, 'snap': 1, **k})
        made.append(n)

    def hair(n, strands, radii, velocity=None):
        f = os.path.join(OUT, f'anim/{i:04d}_{n}.npz')
        np.savez(f + '.new.npz', p=np.asarray(strands, np.float32), r=np.asarray(radii, np.float32), **({} if velocity is None else {'vec_velocity': np.asarray(velocity, np.float32)}))
        os.replace(f + '.new.npz', f)
        made.append(n)
    put.hair = hair
    pieces(i, q, put)
    f = os.path.join(OUT, f'anim/{i:04d}.json')
    json.dump(made, open(f + '.new', 'w'))
    os.replace(f + '.new', f)                                    # appears only when everything is complete


if __name__ == '__main__':
    q, fr = float(sys.argv[1]), frames_of(sys.argv[2])
    nt = int(sys.argv[3]) if len(sys.argv) > 3 else 5
    os.makedirs(os.path.join(OUT, 'anim'), exist_ok=True)
    t0 = time.time()
    ok = spread([(frame, (i, q)) for i in fr], nt)
    print(f'{len(fr)} frames modelled in {time.time() - t0:.1f}s, {"ok" if ok else "FAILED"}')
    sys.exit(0 if ok else 1)
