"""coplanar.py : do two cards of soft light (bl.glow) lie in one plane? blcheck coplanar.py -- --frames 0-29
Of two such cards the render shows only the first, and its edge is seen as a straight line in the light. Lists pairs that overlap in the picture, both alight. Put them 12 to 25 thousandths of a unit apart. No card, no pieces."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bpy_extras.object_utils import world_to_camera_view  # noqa: E402

import act  # noqa: E402
import filmkit as K  # noqa: E402
import picture  # noqa: E402
from bl import opt  # noqa: E402
from film import Film  # noqa: E402
from framelist import frames_of  # noqa: E402

fr = frames_of(opt('frames', f'0-{act.FRAMES - 1}'))
F, sc = K.begin(Film, fr, *picture.size(390))
cards = [o for o in sc.objects if o.type == 'MESH' and len(o.data.polygons) == 1 and o.data.materials and o.data.materials[0] and any(n.type == 'LIGHT_PATH' for n in o.data.materials[0].node_tree.nodes)]
print('CARDS', len(cards), [o.name for o in cards])
bad = {}
for i in fr:
    K.at_frame(F, sc, i, soft=False)
    L = []
    for o in cards:
        q = [o.matrix_world @ v.co for v in o.data.vertices]
        n = (q[1] - q[0]).cross(q[3] - q[0])
        if o.hide_render or o.color[3] < .004 or n.length < 1e-8:
            continue
        r = [world_to_camera_view(sc, F.cam, p) for p in q]
        L.append((o.name, q[0], n.normalized(), min(p.x for p in r), max(p.x for p in r), min(p.y for p in r), max(p.y for p in r)))
    for k, A in enumerate(L):
        for B in L[:k]:
            far = max(abs((B[1] - A[1]).dot(A[2])), abs((B[1] - A[1]).dot(B[2])))
            if min(A[4], B[4]) > max(A[3], B[3]) and min(A[6], B[6]) > max(A[5], B[5]) and abs(A[2].dot(B[2])) > .99999 and far < 6e-4:
                bad.setdefault((B[0], A[0]), []).append((i, far))
for k, v in bad.items():
    print('SAME PLANE', k, len(v), 'frames', v[0][0], '-', v[-1][0], 'largest distance', round(max(d for _, d in v), 6))
print(f'COPLANAR END {fr[0]}-{fr[-1]}: {len(bad)} pairs')
