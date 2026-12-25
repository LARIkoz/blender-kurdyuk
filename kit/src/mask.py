"""mask.py : what stands in front of the signs? bl45 mask.py -- --frames 12-29 --out clip1 [--px 540 --s 32 --shape 9:16]     size and shape as the pass, its pieces are found by the name
Words are laid over the finished picture, so a thing that passes in front of a sign has to be cut out of them. Every sign gets a bright board in its own plane (larger when its word glows),
everything else is a black hole, what carries the sign (Film.CARRY) is taken away. Where the board is seen nothing stands before the sign. Same camera, same blur of motion as the film.
Writes out/<out>-mask/NNNN.png + NNNN.json (sign -> channel), reel.py takes them by itself. At most three signs in one picture. No lamps, hardly any work: CY=CPU is enough."""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
from bpy_extras.object_utils import world_to_camera_view  # noqa: E402
from mathutils import Vector  # noqa: E402

import act  # noqa: E402
import filmkit as K  # noqa: E402
import picture  # noqa: E402
from bl import ROOT, board, opt, render_setup, shoot  # noqa: E402
from film import Film  # noqa: E402
from framelist import frames_of  # noqa: E402

fr, out = frames_of(opt('frames', f'0-{act.FRAMES - 1}')), opt('out', 'clip1')
w, h = picture.size(opt('px', 540), opt('h', 0), opt('shape', ''))
D = f'{ROOT}/out/{out}-mask'
os.makedirs(D, exist_ok=True)
K.pieces_of(out)
F, sc = K.begin(Film, fr, w, h, Film.FSTOP)
K.need(fr)
render_setup(w, h, opt('s', 32), noise=.02, look='', view='Raw', exposure=0.0, bounces=(0, 0, 0, 0, 24))
sc.cycles.use_denoising = sc.cycles.use_adaptive_sampling = False
sc.cycles.seed = 7
sc.render.film_transparent = True
K.blur(sc)
sc.render.use_persistent_data = True
sc.world.use_nodes = False
sc.world.color = (0, 0, 0)
boards = []
for k in range(3):
    m = bpy.data.materials.new(f'mask{k}')
    m.use_nodes = True
    n = m.node_tree.nodes
    n.clear()
    e, c, add, o_ = n.new('ShaderNodeEmission'), n.new('ShaderNodeBsdfTransparent'), n.new('ShaderNodeAddShader'), n.new('ShaderNodeOutputMaterial')
    e.inputs['Color'].default_value = [float(j == k) for j in range(3)] + [1]
    for a, b in ((e.outputs[0], add.inputs[0]), (c.outputs[0], add.inputs[1]), (add.outputs[0], o_.inputs[0])):      # light on clear glass: a board does not hide the one behind it
        m.node_tree.links.new(a, b)
    boards.append(board(f'mask{k}', 1, 1, m))


def seen(q):
    r = [world_to_camera_view(sc, F.cam, v) for v in q]
    return min(p.z for p in r) > 0 and min(p.x for p in r) < 1 and max(p.x for p in r) > 0 and min(p.y for p in r) < 1 and max(p.y for p in r) > 0


for i in fr:
    a = time.time()
    K.at_frame(F, sc, i)
    W = act.words(i)
    S = {n: q for n, q in F.places(i).items() if n in W and seen(q)}
    if len(S) > 3:
        raise SystemExit(f'STOP: {len(S)} signs in frame {i}, only three fit into one mask')
    if not S:
        continue
    was = {o: o.hide_render for o in sc.objects}
    for o in sc.objects:
        if o in boards:
            continue
        if o.type == 'LIGHT' or o in F.boards.values() or (F.CARRY and o.name.startswith(F.CARRY)):
            o.hide_render = True
        elif o.type not in ('EMPTY', 'CAMERA'):
            o.is_holdout = True
    for k, b in enumerate(boards):
        b.hide_render = k >= len(S)
        if k < len(S):
            n = list(S)[k]
            q = S[n]
            c = sum(q, Vector()) / 4
            edge = (q[3] - q[0]).length * (.9 if W[n].get('glow') else .06)      # room for the halo of the word
            u, v = (q[1] - q[0]).normalized() * edge, (q[3] - q[0]).normalized() * edge
            for p, z in zip(b.data.vertices, (q[0] - u - v, q[1] + u - v, q[2] + u + v, q[3] - u + v)):
                p.co = z + (F.cam.matrix_world.translation - c).normalized() * .001 * k
            b.data.update()
    shoot(f'{D}/{i:04d}.png')
    json.dump({n: k for k, n in enumerate(S)}, open(f'{D}/{i:04d}.json', 'w'))
    for o, v in was.items():                                     # moment() does not touch things that are always there
        o.hide_render = v
    print(f'MASK {i} {time.time() - a:.2f}s {list(S)}', flush=True)
print('MASK END', fr[0], fr[-1])
