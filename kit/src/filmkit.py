"""filmkit.py : what every film needs and nobody has to write again: class Base for your class Film (film.py), the look, and the loop that films. Stays as it is.
Every check (stale, whatis, coplanar, probe, mask) uses begin() and the methods camera, keys, soft, moment, signs of the class, so it works for any film."""
import json
import math
import os
import subprocess
import time

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

import act
import bl
import lamps
import picture
import turn
from bl import ROOT, opt
from framelist import frames_of

# the look of the whole film: film, previews and lut.py take it from here. AgX (the usual setting of Blender) made warm colours pale in the night scene this comes from
LOOK = dict(view='Filmic', look='High Contrast', exposure=-0.55)
BLOOM = (0.22, 1.4, 0.5)                                        # strength, from which brightness, size


def T(v):
    """matrix that moves"""
    return Matrix.Translation(Vector([float(x) for x in v]))


def Rm(R):
    """3 x 3 numbers (sdf.rx, ry, rz) -> matrix that turns"""
    return Matrix(np.asarray(R, float).tolist()).to_4x4()


def Sc(s):
    return Matrix.Diagonal((s, s, s, 1)) if np.isscalar(s) else Matrix.Diagonal((*s, 1))


def sight(loc, at):
    """matrix of a camera at loc that looks at `at`"""
    a, b = Vector([float(v) for v in loc]), Vector([float(v) for v in at])
    return Matrix.Translation(a) @ (b - a).to_track_quat('-Z', 'Y').to_matrix().to_4x4()


class Base:
    LAMPS = ()                                                  # beginnings of the names of materials that really light the room (lamps.py)
    CARRY = ()                                                  # beginnings of the names of objects that carry a sign: they do not count as "in front of it" (mask.py)
    FSTOP = None                                                # small number = strong blur before and behind; None = all sharp

    def __init__(s, frames):
        s.frames = list(frames)
        s.moved, s.live, s.put, s.boards = [], [], {}, {}       # (object, function t -> matrix) | soft things of this frame | piece -> (material, parent) | sign -> board
        s.build()

    # ---- for you to write
    def build(s):
        """every hard thing, once"""

    def moment(s, i):
        """everything that has no key (seen or not, strength of lamps, knobs of materials) for picture i. Set EVERYTHING in EVERY frame, never remember the last one"""

    # ---- helpers
    def mover(s, name, f, parent=None):
        """an empty that goes where f(t) says; hang the hard things on it"""
        o = bl.empty(name, parent=parent)
        s.moved.append((o, f))
        return o

    def show(s, o, on):
        """seen or not, with everything that hangs on it (Blender does not hide children by itself)"""
        for k in (o, *o.children_recursive):
            k.hide_render = not on

    # ---- the methods the checks rely on
    def camera(s, fstop, w, h):
        """act.eye(t) = place and target, act.BOX = what must be seen, whatever the shape of the picture"""
        loc, at = act.eye(0.0)
        s.cam = bl.camera(tuple(loc), tuple(at), picture.wide(act.BOX, w, h), fstop=fstop)
        s.moved.append((s.cam, lambda t: sight(*act.eye(t))))

    def keys(s, fr):
        """places of all hard things for the frames and one before and after, straight lines in between (the blur of motion needs them)"""
        fs = sorted({g for f in fr for g in (f - 1, f, f + 1)})
        for o, fn in s.moved:
            o.rotation_mode = 'QUATERNION'
            last = None
            for g in fs:
                loc, q, sc = fn(act.time(max(0, g))).decompose()
                if last is not None and last.dot(q) < 0:        # the same turn has two numbers; the wrong one spins the thing the long way round
                    q = -q
                last = q
                o.location, o.rotation_quaternion, o.scale = loc, q, sc
                for p in ('location', 'rotation_quaternion', 'scale'):
                    o.keyframe_insert(p, frame=g)
            for fc in o.animation_data.action.fcurves:
                for k in fc.keyframe_points:
                    k.interpolation = 'LINEAR'

    def soft(s, i):
        """the pieces of frame i (frameparts.py); those of the last frame go with their data, else the memory fills up"""
        for o in s.live:
            d = o.data
            bpy.data.objects.remove(o)
            (bpy.data.meshes if isinstance(d, bpy.types.Mesh) else bpy.data.hair_curves).remove(d)
        s.live = []
        f = f'{bl.MESH}/anim/{i:04d}.json'
        if not os.path.exists(f):
            raise SystemExit(f'STOP: no pieces for frame {i} in {bl.MESH}. Say whose to take (--pass clip1, or --pass try after quick) or make them: python3 frameparts.py 1.0 {i}')
        for n in json.load(open(f)):
            if n not in s.put:
                raise SystemExit(f'STOP: piece {n!r} has no material: write s.put[{n!r}] = (material, parent) in build() of film.py')
            name = f'anim/{i:04d}_{n}'
            hair = 'p' in np.load(f'{bl.MESH}/{name}.npz').files
            bl._cache.pop(name, None)
            s.live.append((bl.load_hair if hair else bl.load)(name, *s.put[n]))
            bl._cache.pop(name, None)

    def places(s, i):
        """corners of the empty signs in the scene: left bottom, right bottom, right top, left top. A hidden sign gets no word"""
        return {n: [o.matrix_world @ v.co for v in o.data.vertices] for n, o in s.boards.items() if not o.hide_render}

    def signs(s, f, i, crop=()):
        """writes the corners in units of the picture (390 wide) to f; reel.py lays the words there. A sign seen from behind or behind the camera is left out"""
        sc = bpy.context.scene
        o, ratio = {}, {}
        k = picture.high(sc.render.resolution_x, sc.render.resolution_y)
        for n, q in s.places(i).items():
            r = [world_to_camera_view(sc, s.cam, v) for v in q]
            side = sum(a.x * b.y - b.x * a.y for a, b in zip(r, r[1:] + r[:1]))
            if min(p.z for p in r) > 0 and side > 0:
                c = [(p.x * picture.U, (1 - p.y) * k) for p in r]
                o[n] = [picture.in_crop(p, crop) if crop else [round(p[0], 3), round(p[1], 3)] for p in c]
                ratio[n] = round((q[1] - q[0]).length / (q[3] - q[0]).length, 4)          # true shape of the sign: letters keep their size when it turns
        json.dump({**o, '_ratio': ratio}, open(f, 'w'))


def pieces_of(name):
    """take the nets of that job (mesh-<name>, made by bgrun; mesh-try = made by quick); without a name those of mesh/"""
    if name and os.path.isdir(f'{ROOT}/mesh-{name}'):
        bl.MESH = f'{ROOT}/mesh-{name}'


def need(fr):
    """for checks: soft pieces that are missing for these frames are modelled now (after a restart of the machine they are all gone); those that are there stay as they are"""
    miss = [i for i in fr if not os.path.exists(f'{bl.MESH}/anim/{i:04d}.json')]
    if miss:
        subprocess.run(['python3', os.path.join(picture.HERE, 'frameparts.py'), '1.0', ','.join(map(str, miss)), os.environ.get('NP', '4')], env={**os.environ, 'MESH_DIR': bl.MESH}, check=True)


def begin(Film, fr, w, h, fstop=None):
    """the scene, ready for these frames. The same way for the film and for every check. Only once in a Blender. --pass <name> = with the pieces of that pass, --pass try = those of quick"""
    pieces_of(opt('pass', ''))
    bl.reset()
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage, sc.render.fps = w, h, 100, act.FPS
    F = Film(fr)
    F.camera(fstop, w, h)
    F.keys(fr)
    lamps.calm(F.LAMPS)
    return F, sc


def at_frame(F, sc, i, soft=True):
    if soft:
        F.soft(i)
    F.moment(i)
    sc.frame_set(i)


def blur(sc, on=True, shutter=.45):
    sc.render.use_motion_blur, sc.render.motion_blur_shutter, sc.render.motion_blur_position = on, shutter, 'CENTER'


def main(Film):
    """blender -b -P film.py -- --frames 0-29 --px 390 --s 24 --out rough
    --shape 16:9 or --h 1920 (else SHAPE of project.env) | --n .04 noise threshold | --crop x0,y0,x1,y1 in units: only this part, with its own sign corners
    --pass clip1 = pieces of that pass, --pass try = those of quick | --f 0 all sharp | --blur 0 | --ev -.55 | --only signs: write the corners again, film nothing (no card needed) | --keep 1, --turn: used by passrun2.py"""
    t0 = time.time()
    fr, out = frames_of(opt('frames', '0')), opt('out', 'rough')
    w, h = picture.size(opt('px', 390), opt('h', 0), opt('shape', ''))
    F, sc = begin(Film, fr, w, h, opt('f', Film.FSTOP or 0.0) or None)
    crop = opt('crop', ())
    film = opt('only', '') != 'signs'
    if film:
        bl.render_setup(w, h, opt('s', 24), noise=opt('n', .04), **{**LOOK, 'exposure': opt('ev', LOOK['exposure'])})
        sc.cycles.seed, sc.cycles.use_animated_seed = 7, False          # the same grain in every picture: still parts do not boil
        blur(sc, bool(opt('blur', 1)), opt('shutter', .45))
        sc.render.use_persistent_data = bool(opt('keep', 0))
        bl.bloom(*BLOOM)
    if crop:
        crop = picture.clip(crop, w, h)
        r = sc.render
        r.use_border = r.use_crop_to_border = True
        r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = picture.border(crop, w, h)
    D = f'{ROOT}/out/{out}'
    os.makedirs(D, exist_ok=True)
    print(f'BUILT {time.time() - t0:.1f}s, {w} x {h}', flush=True)
    for i in turn.frames(fr, opt('turn', ''), lambda i: f'{bl.MESH}/anim/{i:04d}.json'):          # all, or the ones passrun2.py lets this Blender film
        a = time.time()
        at_frame(F, sc, i, soft=film)
        F.signs(f'{D}/{i:04d}.json', i, crop)
        b = time.time()
        if film:
            bl.shoot(f'{D}/{i:04d}.png')
        print(f'FRAME {i} load {b - a:.2f} render {time.time() - b:.2f}', flush=True)
    print(f'DONE {len(fr)} frames {time.time() - t0:.1f}s', flush=True)
