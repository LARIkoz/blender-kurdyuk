"""Blender side: load meshes, build materials from a few words, lights, camera, render settings. Written for Blender 4.5 LTS (bloom() and keys need changes in 5.x).
`from bl import *` also brings bpy, np, math, os, sys, Matrix, Vector, Euler: other files rely on it."""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))     # folder that holds src, mesh, tex, out, tmp
MESH = os.environ.get('MESH_DIR', ROOT + '/mesh')


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    w = bpy.data.worlds.new('w')
    bpy.context.scene.world = w
    w.use_nodes = True


def srgb(h):
    """'#3FA7D6' -> linear colour"""
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c) + (1.0,)


def col(c):
    if isinstance(c, str):
        return srgb(c)
    if len(c) == 3:
        return tuple(c) + (1.0,)
    return tuple(c)


# ---------------------------------------------------------------- objects
def link(o, parent=None):
    bpy.context.scene.collection.objects.link(o)
    if parent is not None:
        o.parent = parent
    return o


def empty(name, loc=(0, 0, 0), rot=(0, 0, 0), sc=1.0, parent=None, M=None):
    o = bpy.data.objects.new(name, None)
    if M is not None:
        o.matrix_local = Matrix(M)
    else:
        o.location = loc
        o.rotation_euler = [math.radians(a) for a in rot]
        o.scale = (sc,) * 3
    return link(o, parent)


_cache = {}


def mesh_data(name):
    if name in _cache:
        return _cache[name]
    z = np.load(f'{MESH}/{name}.npz')
    v, n, q = z['v'], z['n'], z['q']
    fast = os.environ.get('FASTLOAD', '1') != '0'          # whole arrays at once instead of element by element, normals stored as they are (not packed into angles)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(v))
    if fast:
        me.attributes['position'].data.foreach_set('vector', v.ravel())
    else:
        me.vertices.foreach_set('co', v.ravel())
    me.loops.add(q.size)
    if fast:
        me.attributes['.corner_vert'].data.foreach_set('value', q.ravel().astype(np.int32, copy=False))
    else:
        me.loops.foreach_set('vertex_index', q.ravel())
    me.polygons.add(len(q))
    me.polygons.foreach_set('loop_start', np.arange(0, q.size, 4, dtype=np.int32))
    if not fast:
        me.polygons.foreach_set('use_smooth', np.ones(len(q), bool))
    for k in z.files:
        if k.startswith('mask_'):
            a = me.attributes.new(k[5:], 'FLOAT', 'POINT')
            a.data.foreach_set('value', z[k])
        elif k.startswith('vec_'):
            a = me.attributes.new(k[4:], 'FLOAT_VECTOR', 'POINT')
            a.data.foreach_set('vector', z[k].ravel())
    me.update(calc_edges=True)
    if fast:
        me.attributes.new('custom_normal', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', n.ravel())
        me.update()
    else:
        me.normals_split_custom_set_from_vertices(n)
    _cache[name] = me
    return me


def exists(name):
    return os.path.exists(f'{MESH}/{name}.npz')


def load_hair(name, mat, parent=None):
    z = np.load(f'{MESH}/{name}.npz')
    o = hair(name, z['p'], z['r'], mat, parent)
    if 'vec_velocity' in z.files:
        a = o.data.attributes.new('velocity', 'FLOAT_VECTOR', 'POINT')
        a.data.foreach_set('vector', z['vec_velocity'].astype(np.float32).ravel())
    return o


def load(name, mat, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), sc=(1, 1, 1), M=None):
    me = mesh_data(name)
    o = bpy.data.objects.new(name, me)
    if len(me.materials) == 0:
        me.materials.append(mat)
    else:
        o.material_slots[0].link = 'OBJECT'
        o.material_slots[0].material = mat
    if M is not None:
        o.matrix_local = Matrix(M)
    else:
        o.location = loc
        o.rotation_euler = [math.radians(a) for a in rot]
        o.scale = sc if not np.isscalar(sc) else (sc,) * 3
    return link(o, parent)


def from_arrays(name, v, q, mat, parent=None, uv=None, smooth=True, attrs=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, a)) for a in v], [], [tuple(int(i) for i in f) for f in q])
    if smooth:
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    if uv is not None:
        l = me.uv_layers.new(name='uv')
        vi = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get('vertex_index', vi)
        l.data.foreach_set('uv', np.asarray(uv, np.float32)[vi].ravel())
    for k, a in (attrs or {}).items():
        at = me.attributes.new(k, 'FLOAT', 'POINT')
        at.data.foreach_set('value', np.asarray(a, np.float32))
    me.update()
    o = bpy.data.objects.new(name, me)
    if mat is not None:
        me.materials.append(mat)
    return link(o, parent)


def grid(name, f, nu, nv, mat, parent=None, closed_u=False, attrs=None):
    """surface f(u,v)->xyz on a nu x nv net, uv = (u,v)"""
    us, vs = np.linspace(0, 1, nu), np.linspace(0, 1, nv)
    v = [f(u, w) for u in us for w in vs]
    uv = [(u, w) for u in us for w in vs]
    q = [(i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j + 1, i * nv + j + 1) for i in range(nu - 1) for j in range(nv - 1)]
    return from_arrays(name, v, q, mat, parent, uv, attrs=attrs)


def cube(name, half, mat, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.0, parent=None, seg=3):
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2)
    for v in bm.verts:
        v.co = Vector((v.co.x * half[0], v.co.y * half[1], v.co.z * half[2]))
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=seg, profile=0.5, affect='EDGES')
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    o.location = loc
    o.rotation_euler = [math.radians(a) for a in rot]
    link(o, parent)
    smooth_angle(me)
    return o


def smooth_angle(me, deg=32):
    """sharp edges stay sharp"""
    try:
        me.set_sharp_from_angle(angle=math.radians(deg))
    except AttributeError:
        pass


def lathe(name, prof, mat, n=64, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), sc=1.0, M=None, deg=32):
    """turn a profile [(r,z),...] around z"""
    prof = np.asarray(prof, float)
    a = np.arange(n) * 2 * np.pi / n
    v = [(r * math.cos(t), r * math.sin(t), z) for t in a for r, z in prof]
    m = len(prof)
    q = [(i * m + j, ((i + 1) % n) * m + j, ((i + 1) % n) * m + j + 1, i * m + j + 1) for i in range(n) for j in range(m - 1)]
    o = from_arrays(name, v, q, mat, parent)
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()
    o.data.polygons.foreach_set('use_smooth', np.ones(len(o.data.polygons), bool))
    smooth_angle(o.data, deg)
    if M is not None:
        o.matrix_local = Matrix(M)
    else:
        o.location = loc
        o.rotation_euler = [math.radians(x) for x in rot]
        o.scale = (sc,) * 3 if np.isscalar(sc) else sc
    return o


def ball(name, r, mat, loc=(0, 0, 0), parent=None, seg=48, sc=(1, 1, 1), rot=(0, 0, 0)):
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    o.location, o.scale = loc, sc
    o.rotation_euler = [math.radians(a) for a in rot]
    return link(o, parent)


def rope(name, pts_, r, mat, parent=None, closed=False, radii=None, res=6, smooth=False):
    """round wire through points, a CURVE: only for things that stay as they are. What is made anew every frame: pipe()"""
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = r
    cu.bevel_resolution = res
    cu.use_fill_caps = True
    sp = cu.splines.new('POLY')
    sp.points.add(len(pts_) - 1)
    for i, p in enumerate(pts_):
        sp.points[i].co = (float(p[0]), float(p[1]), float(p[2]), 1)
        if radii is not None:
            sp.points[i].radius = float(radii[i])
    sp.use_cyclic_u = closed
    sp.use_smooth = True
    cu.materials.append(mat)
    return link(bpy.data.objects.new(name, cu), parent)


def pipe(name, pts_, r, mat, parent=None, n=24):
    """round wire through points as a plain net. For everything that is made anew every frame: a curve object (rope) now and then keeps the shape of an older frame"""
    p = np.asarray(pts_, float)
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    u = np.cross(t[0], (0, 0, 1) if abs(t[0][2]) < .9 else (0, 1, 0))
    a = np.arange(n) * 2 * np.pi / n
    v = []
    for k in range(len(p)):
        u = u - t[k] * (u @ t[k])
        u /= np.linalg.norm(u)
        v.append(p[k] + r * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * np.cross(t[k], u)))
    q = [(k * n + j, k * n + (j + 1) % n, (k + 1) * n + (j + 1) % n, (k + 1) * n + j) for k in range(len(p) - 1) for j in range(n)]
    return from_arrays(name, np.concatenate(v), q, mat, parent)


def hair(name, strands, radii, mat, parent=None):
    """strands (S, K, 3) and radii (S, K) as real hair curves"""
    strands = np.asarray(strands, np.float32)
    S, K, _ = strands.shape
    hc = bpy.data.hair_curves.new(name)
    hc.add_curves([K] * S)
    hc.attributes['position'].data.foreach_set('vector', strands.reshape(-1))
    at = hc.attributes.get('radius') or hc.attributes.new('radius', 'FLOAT', 'POINT')
    at.data.foreach_set('value', np.asarray(radii, np.float32).reshape(-1))
    hc.materials.append(mat)
    o = bpy.data.objects.new(name, hc)
    return link(o, parent)


def board(name, w, h, mat, parent=None, loc=(0, 0, 0)):
    """flat card w x h that looks to -y, corners in the order the words need: left bottom, right bottom, right top, left top. Empty signs are made of it"""
    o = from_arrays(name, [(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)], [(0, 1, 2, 3)], mat, parent, uv=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    o.location = loc
    return o


def glow(name, c, r=1.0, k=1.0, parent=None, loc=(0, 0, 0), power=2.2):
    """round card of soft light that looks to -y; only the camera sees it, it lights nothing. Strength = k x alpha of the object colour (o.color[3], may change per frame).
    Two such cards must not lie in one plane: only one is shown then, with a straight edge (coplanar.py finds that)"""
    m = Mat(name)
    uv = m.sep(m.co('UV'))
    dx, dy = m.mul(m.sub(uv[0], .5), 2.0), m.mul(m.sub(uv[1], .5), 2.0)
    q = m.mth('SQRT', m.add(m.mul(dx, dx), m.mul(dy, dy)))
    s = m.mul(m.mul(m.mth('POWER', m.rng(q, 1.0, 0.0, smooth=False), power), m.n('ObjectInfo').outputs['Alpha']), m.mul(k, m.n('LightPath').outputs['Is Camera Ray']))
    m.done(m.n('AddShader', {0: m.n('BsdfTransparent'), 1: m.n('Emission', {'Color': c, 'Strength': s})}))
    o = board(name, 2 * r, 2 * r, m.m, parent, loc)
    o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    return o


# ---------------------------------------------------------------- materials
class Mat:
    """node tree in few words: m = Mat('x'); m.bsdf(color=..., rough=...)"""

    def __init__(s, name):
        s.m = bpy.data.materials.new(name)
        s.m.use_nodes = True
        s.t = s.m.node_tree
        s.t.nodes.clear()
        s.out = s.t.nodes.new('ShaderNodeOutputMaterial')
        s._co = None
        s.base = None                       # set to a socket to use other coordinates than the object's

    def n(s, kind, inp=None, **prop):
        nd = s.t.nodes.new('ShaderNode' + kind)
        for k, v in prop.items():
            setattr(nd, k, v)
        for k, v in (inp or {}).items():
            s.put(nd.inputs[k], v)
        return nd

    def put(s, sock, v):
        if v is None:
            return
        if isinstance(v, bpy.types.NodeSocket):
            s.t.links.new(v, sock)
        elif isinstance(v, bpy.types.Node):
            s.t.links.new(v.outputs[0], sock)
        elif sock.type == 'RGBA':
            sock.default_value = (v, v, v, 1) if isinstance(v, (int, float)) else col(v)
        elif sock.type == 'VECTOR' and np.isscalar(v):
            sock.default_value = (v, v, v)
        else:
            sock.default_value = v

    # ---- sources
    def co(s, kind='Object'):
        if kind == 'Object' and s.base is not None:
            return s.base
        if s._co is None:
            s._co = s.n('TexCoord')
        return s._co.outputs[kind]

    def geo(s, k):
        return s.n('NewGeometry').outputs[k]

    def attr(s, name, out='Fac'):
        return s.n('Attribute', attribute_name=name).outputs[out]

    def map(s, v, sc=(1, 1, 1), rot=(0, 0, 0), loc=(0, 0, 0)):
        return s.n('Mapping', {'Vector': v, 'Scale': sc, 'Rotation': [math.radians(a) for a in rot], 'Location': loc}).outputs[0]

    def noise(s, sc=5, det=4, rough=0.55, dist=0.0, v=None, out='Fac', lac=2.0):
        return s.n('TexNoise', {'Vector': v or s.co(), 'Scale': sc, 'Detail': det, 'Roughness': rough, 'Distortion': dist, 'Lacunarity': lac}).outputs[out]

    def voro(s, sc=5, v=None, feature='F1', out='Distance', rnd=1.0):
        return s.n('TexVoronoi', {'Vector': v or s.co(), 'Scale': sc, 'Randomness': rnd}, feature=feature).outputs[out]

    def wave(s, sc=5, dist=0, det=2, dsc=1, v=None, kind='BANDS', d='X', prof='SIN'):
        kw = dict(wave_type=kind, wave_profile=prof)
        nd = s.n('TexWave', {'Vector': v or s.co(), 'Scale': sc, 'Distortion': dist, 'Detail': det, 'Detail Scale': dsc}, **kw)
        if kind == 'BANDS':
            nd.bands_direction = d
        else:
            nd.rings_direction = d
        return nd.outputs['Fac']

    def img(s, path, v=None, interp='Cubic', ext='REPEAT', data=False, alpha=False):
        im = bpy.data.images.load(path, check_existing=True)
        if data:
            im.colorspace_settings.name = 'Non-Color'
        nd = s.n('TexImage', {'Vector': v} if v is not None else None, interpolation=interp, extension=ext)
        nd.image = im
        return nd.outputs['Alpha' if alpha else 'Color']

    # ---- arithmetic
    def mth(s, op, a, b=None, c=None, clamp=False):
        nd = s.n('Math', operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            if v is not None:
                s.put(nd.inputs[i], v)
        return nd.outputs[0]

    def mul(s, a, b): return s.mth('MULTIPLY', a, b)
    def add(s, a, b): return s.mth('ADD', a, b)
    def sub(s, a, b): return s.mth('SUBTRACT', a, b)
    def mx(s, a, b): return s.mth('MAXIMUM', a, b)
    def mn(s, a, b): return s.mth('MINIMUM', a, b)
    def inv(s, a): return s.mth('SUBTRACT', 1.0, a)

    def rng(s, x, a, b, c=0.0, d=1.0, smooth=True):
        """map a..b to c..d, clamped"""
        nd = s.n('MapRange', {'Value': x, 'From Min': a, 'From Max': b, 'To Min': c, 'To Max': d}, interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR')
        return nd.outputs[0]

    def mix(s, f, a, b, mode='MIX'):
        nd = s.t.nodes.new('ShaderNodeMix')
        nd.data_type = 'RGBA'
        nd.blend_type = mode
        i = [k for k in nd.inputs if k.enabled]
        s.put(i[0], f)
        s.put(i[1], a)
        s.put(i[2], b)
        return [o for o in nd.outputs if o.enabled][0]

    def ramp(s, x, stops, mode='LINEAR'):
        nd = s.n('ValToRGB', {'Fac': x})
        cr = nd.color_ramp
        cr.interpolation = mode
        while len(cr.elements) < len(stops):
            cr.elements.new(0.5)
        for e, (p, c) in zip(cr.elements, stops):
            e.position = p
            e.color = col(c) if not np.isscalar(c) else (c, c, c, 1)
        return nd.outputs[0]

    def sep(s, v):
        return s.n('SeparateXYZ', {'Vector': v}).outputs

    def comb(s, x, y, z):
        return s.n('CombineXYZ', {'X': x, 'Y': y, 'Z': z}).outputs[0]

    def bump(s, h, st=0.3, dist=0.01, nrm=None):
        d = {'Strength': st, 'Distance': dist, 'Height': h}
        if nrm is not None:
            d['Normal'] = nrm
        return s.n('Bump', d).outputs[0]

    def ao(s, dist=0.1, inside=False):
        return s.n('AmbientOcclusion', {'Distance': dist}, samples=4, inside=inside).outputs['AO']

    def fresnel(s, facing=0.5):
        return s.n('LayerWeight', {'Blend': facing}).outputs['Facing']

    # ---- finish
    NAMES = dict(color='Base Color', metal='Metallic', rough='Roughness', ior='IOR', alpha='Alpha', normal='Normal',
                 sss='Subsurface Weight', sssr='Subsurface Radius', ssss='Subsurface Scale', spec='Specular IOR Level',
                 aniso='Anisotropic', trans='Transmission Weight', coat='Coat Weight', coatr='Coat Roughness',
                 coatn='Coat Normal', coatt='Coat Tint', sheen='Sheen Weight', sheenr='Sheen Roughness', sheent='Sheen Tint',
                 emit='Emission Color', emits='Emission Strength', tint='Specular Tint')

    def bsdf(s, **k):
        nd = s.t.nodes.new('ShaderNodeBsdfPrincipled')
        for a, v in k.items():
            s.put(nd.inputs[s.NAMES[a]], v)
        s.last = nd
        s.done(nd)
        return s

    def done(s, sh):
        s.put(s.out.inputs['Surface'], sh)
        return s

    def mixsh(s, f, a, b):
        nd = s.n('MixShader', {'Fac': f})
        s.put(nd.inputs[1], a)
        s.put(nd.inputs[2], b)
        return nd.outputs[0]


def emit(name, c, st, cam_only=False):
    m = Mat(name)
    e = m.n('Emission', {'Color': c, 'Strength': st})
    m.done(e)
    return m.m


def plain(name, c, rough=0.5, **k):
    m = Mat(name)
    m.bsdf(color=c, rough=rough, **k)
    return m.m


# ---------------------------------------------------------------- light, camera, render
def aim(o, target, roll=0.0):
    d = Vector(target) - o.location
    q = d.to_track_quat('-Z', 'Y')
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = q @ Euler((0, 0, math.radians(roll))).to_quaternion()


def area(name, loc, target, size, power, c=(1, 1, 1), spread=180, size_y=None, parent=None, cam=False, gloss=True):
    l = bpy.data.lights.new(name, 'AREA')
    l.shape = 'RECTANGLE' if size_y else 'DISK'
    l.size = size
    if size_y:
        l.size_y = size_y
    l.energy = power
    l.color = col(c)[:3]
    l.spread = math.radians(spread)
    o = bpy.data.objects.new(name, l)
    o.location = loc
    aim(o, target)
    o.visible_camera = cam
    o.visible_glossy = gloss
    return link(o, parent)


def spot(name, loc, target, power, c=(1, 1, 1), deg=45, blend=0.5, r=0.1, gloss=True):
    l = bpy.data.lights.new(name, 'SPOT')
    l.energy, l.color, l.spot_size, l.spot_blend, l.shadow_soft_size = power, col(c)[:3], math.radians(deg), blend, r
    o = bpy.data.objects.new(name, l)
    o.location = loc
    aim(o, target)
    o.visible_glossy = gloss
    return link(o)


def point(name, loc, power, c=(1, 1, 1), r=0.05, parent=None):
    l = bpy.data.lights.new(name, 'POINT')
    l.energy, l.color, l.shadow_soft_size = power, col(c)[:3], r
    o = bpy.data.objects.new(name, l)
    o.location = loc
    return link(o, parent)


def world(c, st=1.0):
    t = bpy.context.scene.world.node_tree
    t.nodes.clear()
    b = t.nodes.new('ShaderNodeBackground')
    b.inputs[0].default_value = col(c)
    b.inputs[1].default_value = st
    o = t.nodes.new('ShaderNodeOutputWorld')
    t.links.new(b.outputs[0], o.inputs[0])


def camera(loc, target, width, fstop=None, focus=None, shift=(0, 0), roll=0.0, clip=200):
    """width = how wide the picture is at the distance of the target, in units of the scene"""
    c = bpy.data.cameras.new('cam')
    o = bpy.data.objects.new('cam', c)
    o.location = loc
    aim(o, target, roll)
    d = (Vector(target) - Vector(loc)).length
    c.sensor_fit = 'HORIZONTAL'
    c.angle_x = 2 * math.atan(width / 2 / d)
    c.shift_x, c.shift_y = shift
    c.clip_start, c.clip_end = 0.05, clip
    if fstop:
        c.dof.use_dof = True
        c.dof.aperture_fstop = fstop
        c.dof.focus_distance = (Vector(focus if focus is not None else target) - Vector(loc)).length
        c.dof.aperture_blades = 0
    link(o)
    bpy.context.scene.camera = o
    return o


def render_setup(w, h, samples, threads=0, noise=0.04, look='High Contrast', exposure=-0.55, bounces=(8, 3, 4, 6, 8), clamp=6.0, view='Filmic'):
    """threads: for the processor, default THREADS of the environment or 6; with the card 4 are enough"""
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    c = s.cycles
    want = os.environ.get('CY')                        # no silent fall-back: the processor takes 19 times as long as the card (54.9 against 2.9 s a picture)
    if want not in ('OPTIX', 'CPU'):
        raise SystemExit(f'STOP: CY is {want!r}. Say CY=OPTIX (graphics card) or CY=CPU (processor, slow). ./rr sets it by itself')
    if want == 'CPU':
        c.device = 'CPU'
    else:
        p = bpy.context.preferences.addons['cycles'].preferences
        p.compute_device_type = want
        p.get_devices()
        for d in p.devices:
            d.use = d.type == want
        if not any(d.use for d in p.devices):
            raise SystemExit('STOP: no graphics card for this user here. Look at nvidia-smi and the rights of /dev/nvidia0, or work with CY=CPU')
        c.device = 'GPU'
    c.samples = samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = noise
    c.adaptive_min_samples = min(16, samples)
    c.use_denoising = True
    c.denoiser = 'OPENIMAGEDENOISE'
    c.denoising_use_gpu = want != 'CPU'
    c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    c.denoising_prefilter = 'ACCURATE'
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = bounces
    c.volume_bounces = 0
    c.sample_clamp_indirect = clamp
    c.sample_clamp_direct = 0
    c.blur_glossy = 0.5
    c.caustics_reflective = False
    c.caustics_refractive = False
    c.use_light_tree = True
    s.render.use_persistent_data = False
    s.render.threads_mode = 'FIXED'
    threads = threads or int(os.environ.get('THREADS', 6))
    s.render.threads = threads if want == 'CPU' else min(threads, 4)
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100
    s.view_settings.view_transform = view
    if look:
        try:
            s.view_settings.look = look
        except TypeError as e:
            print('look:', e)
    s.view_settings.exposure = exposure
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGB'
    s.render.use_file_extension = True
    s.render.film_transparent = False


def bloom(strength=0.55, threshold=0.9, size=0.62, sat=1.0):
    """soft light round everything that shines"""
    s = bpy.context.scene
    s.use_nodes = True
    t = s.node_tree
    t.nodes.clear()
    a, g, c = t.nodes.new('CompositorNodeRLayers'), t.nodes.new('CompositorNodeGlare'), t.nodes.new('CompositorNodeComposite')
    g.glare_type = 'BLOOM'
    g.quality = 'HIGH'
    for k, v in dict(Threshold=threshold, Strength=strength, Saturation=sat, Size=size, Smoothness=0.3).items():
        if k in g.inputs:
            g.inputs[k].default_value = v
        else:
            print('no glare input', k, [i.name for i in g.inputs])
    t.links.new(a.outputs['Image'], g.inputs['Image'])
    t.links.new(g.outputs['Image'], c.inputs['Image'])


def shoot(path):
    s = bpy.context.scene
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)


def args():
    a = sys.argv
    return a[a.index('--') + 1:] if '--' in a else []


def opt(name, default):
    a = args()
    if '--' + name in a:
        v = a[a.index('--' + name) + 1]
        return type(default)(v) if not isinstance(default, (tuple, list)) else tuple(float(x) for x in v.split(','))
    return default
