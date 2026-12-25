"""Things that only glow a little must not stand in the list of lamps: every triangle of them would be one lamp there (seen: 2.85 million triangles, 10 to 15 s a picture).
calm(keep) leaves their look as it is and takes them out of the list. Real lamps, whose light has to fall on other things, stay in: keep = beginnings of the names of their materials."""
import bpy


def shines(m):
    for q in m.node_tree.nodes:
        if q.type in ('EMISSION', 'BSDF_PRINCIPLED'):
            s = q.inputs['Strength' if q.type == 'EMISSION' else 'Emission Strength']
            if s.is_linked or s.default_value > 0:
                return True
    return False


def calm(keep=(), least=5000):
    """least = from how many triangles on a glowing material is taken out; prints what it did, so that a lamp that went out is noticed"""
    n = {}
    for o in bpy.context.scene.objects:
        if o.type == 'MESH':
            for q in o.material_slots:
                if q.material:
                    n[q.material] = n.get(q.material, 0) + 2 * len(o.data.polygons)
    out = []
    for m in bpy.data.materials:
        if m.use_nodes and not m.name.startswith(tuple(keep) or ('\0',)) and n.get(m, 0) > least and m.cycles.emission_sampling == 'AUTO' and shines(m):
            m.cycles.emission_sampling = 'NONE'
            out.append(m)
    if out:
        print('glow, but are no lamps:', ', '.join(m.name for m in out))
    return out
