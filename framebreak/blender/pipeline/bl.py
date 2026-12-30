"""Small Blender helpers shared by every build script."""
import math

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.unit_settings.system = 'METRIC'
    s.render.fps = 60
    return s


def link(obj, coll=None):
    (coll or bpy.context.scene.collection).objects.link(obj)
    return obj


def mesh(name, verts, faces, uv=None, fuv=None, mats=(), mat_index=None, smooth=True, coll=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in np.asarray(verts)], [], [tuple(f) for f in faces])
    if uv is not None:
        layer = me.uv_layers.new(name='UVMap')
        flat = np.concatenate([np.asarray(uv)[list(f)] for f in fuv]).astype(np.float32)
        layer.data.foreach_set('uv', flat.ravel())
    for m in mats:
        me.materials.append(m)
    if mat_index is not None:
        me.polygons.foreach_set('material_index', np.asarray(mat_index, dtype=np.int32))
    me.polygons.foreach_set('use_smooth', np.full(len(me.polygons), smooth))
    me.update()
    return link(bpy.data.objects.new(name, me), coll)


def coords(obj, evaluated=False):
    me = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data if evaluated else obj.data
    a = np.empty(len(me.vertices) * 3, dtype=np.float32)
    me.vertices.foreach_get('co', a)
    return a.reshape(-1, 3).astype(np.float64)


def set_coords(obj, co):
    obj.data.vertices.foreach_set('co', np.asarray(co, dtype=np.float32).ravel())
    obj.data.update()


def normals(obj):
    a = np.empty(len(obj.data.vertices) * 3, dtype=np.float32)
    obj.data.vertex_normals.foreach_get('vector', a)
    return a.reshape(-1, 3).astype(np.float64)


def activate(obj):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    return obj


def apply_modifiers(obj):
    """Bake the modifier stack to real geometry."""
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    me = bpy.data.meshes.new_from_object(obj.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    obj.modifiers.clear()
    old = obj.data
    obj.data = me
    if old.users == 0:
        bpy.data.meshes.remove(old)
    return obj


def join(objs, name=None):
    objs = [o for o in objs if o]
    activate(objs[0])
    for o in objs[1:]:
        o.select_set(True)
    bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    if name:
        o.name = o.data.name = name
    return o


def bm_edit(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    return bm


def bm_done(bm, obj):
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def image(path, color=True):
    img = bpy.data.images.load(str(path), check_existing=True)
    if not color:
        img.colorspace_settings.name = 'Non-Color'
    return img


def material(name):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    return m


def principled(m):
    return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')


class Nodes:
    """Terse node-graph builder: n('ShaderNodeMix', x=1, inputs...)"""

    def __init__(self, tree):
        self.t = tree

    def new(self, kind, inputs=None, **attrs):
        n = self.t.nodes.new(kind)
        for k, v in attrs.items():
            setattr(n, k, v)
        for k, v in (inputs or {}).items():
            self.set(n.inputs[k], v)
        return n

    def set(self, socket, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, socket)
        elif isinstance(v, bpy.types.Node):
            self.t.links.new(v.outputs[0], socket)
        else:
            socket.default_value = v

    def tex(self, path, color=True, vector=None, interpolation='Linear', projection='FLAT', blend=.25):
        n = self.new('ShaderNodeTexImage', image=image(path, color), interpolation=interpolation, projection=projection)
        if projection == 'BOX':
            n.projection_blend = blend
        if vector is not None:
            self.set(n.inputs['Vector'], vector)
        return n

    def math(self, op, a, b=0.0, c=0.0, clamp=False):
        n = self.new('ShaderNodeMath', operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            self.set(n.inputs[i], v)
        return n.outputs[0]

    def mix(self, f, a, b, mode='MIX'):
        n = self.new('ShaderNodeMix', data_type='RGBA', blend_type=mode, clamp_factor=True)
        self.set(n.inputs[0], f)
        self.set(n.inputs[6], a)
        self.set(n.inputs[7], b)
        return n.outputs[2]

    def ramp(self, f, stops, interpolation='LINEAR'):
        n = self.new('ShaderNodeValToRGB')
        r = n.color_ramp
        r.interpolation = interpolation
        while len(r.elements) < len(stops):
            r.elements.new(.5)
        for e, (p, c) in zip(r.elements, stops):
            e.position = p
            e.color = (c, c, c, 1) if isinstance(c, (int, float)) else (*c, 1)[:4]
        self.set(n.inputs[0], f)
        return n.outputs[0]

    def noise(self, vector, scale, detail=6, rough=.55, distortion=0.0, dims='3D'):
        n = self.new('ShaderNodeTexNoise', noise_dimensions=dims)
        self.set(n.inputs['Vector'], vector)
        n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = detail
        n.inputs['Roughness'].default_value = rough
        n.inputs['Distortion'].default_value = distortion
        return n.outputs[0]

    def voronoi(self, vector, scale, feature='F1', output='Distance', randomness=1.0):
        n = self.new('ShaderNodeTexVoronoi', feature=feature)
        self.set(n.inputs['Vector'], vector)
        n.inputs['Scale'].default_value = scale
        n.inputs['Randomness'].default_value = randomness
        return n.outputs[output]

    def bump(self, height, strength=.3, distance=.002, normal=None):
        n = self.new('ShaderNodeBump')
        self.set(n.inputs['Height'], height)
        n.inputs['Strength'].default_value = strength
        n.inputs['Distance'].default_value = distance
        if normal is not None:
            self.set(n.inputs['Normal'], normal)
        return n.outputs[0]


def srgb(h):
    """'#rrggbb' to linear RGB."""
    c = [int(h.lstrip('#')[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)


def look_at(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()


def area(name, pos, target, power, size, color=(1, 1, 1), size_y=None):
    d = bpy.data.lights.new(name, 'AREA')
    d.energy, d.color, d.size = power, color, size
    if size_y:
        d.shape, d.size_y = 'RECTANGLE', size_y
    o = link(bpy.data.objects.new(name, d))
    o.location = pos
    look_at(o, target)
    return o


def camera(pos, target, lens=70, name='Camera'):
    c = bpy.data.cameras.new(name)
    c.lens = lens
    o = link(bpy.data.objects.new(name, c))
    o.location = pos
    look_at(o, target)
    bpy.context.scene.camera = o
    return o


def studio(center=(0, 0, 1.0), backdrop='#3a3632', env=None, floor=True):
    s = bpy.context.scene
    area('Key', (-2.2, -3.0, 3.1), center, 320, 1.1, (1, .90, .78))
    area('Fill', (3.0, -2.4, 1.8), center, 75, 2.6, (.78, .88, 1))
    area('Rim', (1.9, 2.6, 2.9), center, 420, .8, (.85, .92, 1))
    area('Kick', (-2.4, 2.1, 1.4), center, 150, .6, (1, .72, .5))
    w = bpy.data.worlds.new('Studio')
    s.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = (.05, .055, .065, 1)
    bg.inputs[1].default_value = .8
    if env:
        N = Nodes(w.node_tree)
        t = N.new('ShaderNodeTexEnvironment', image=image(env))
        N.set(bg.inputs[0], t)
        bg.inputs[1].default_value = .35
    if floor:
        # Seamless cyclorama
        pts, n = [], 10
        prof = [(-6, 0), (1.6, 0)] + [(1.6 + 1.2 * math.sin(a), 1.2 - 1.2 * math.cos(a)) for a in np.linspace(.15, math.pi / 2, n)] + [(2.8, 7)]
        for y, z in prof:
            pts += [(-9, y, z), (9, y, z)]
        f = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(prof) - 1)]
        m = material('Backdrop')
        p = principled(m)
        p.inputs['Base Color'].default_value = (*srgb(backdrop), 1)
        p.inputs['Roughness'].default_value = .85
        mesh('Backdrop', pts, f, mats=[m])
    return s


def cycles(res=(800, 1000), samples=48, exposure=0.0, transparent=False):
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.cycles.samples = samples
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = .03
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 6
    s.cycles.transparent_max_bounces = 24
    s.cycles.caustics_reflective = s.cycles.caustics_refractive = False
    s.render.resolution_x, s.render.resolution_y = res
    s.render.resolution_percentage = 100
    s.render.film_transparent = transparent
    s.view_settings.view_transform = 'AgX'
    try:
        s.view_settings.look = 'AgX - Medium High Contrast'
    except TypeError:
        pass
    s.view_settings.exposure = exposure
    s.render.image_settings.file_format = 'PNG'
    return s


def render(path):
    s = bpy.context.scene
    s.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def right_side_out(o):
    """Flip every closed loose part that encloses negative volume. Vertices are matched by position, so seams do not hide a part."""
    import bmesh
    me = o.data
    co = coords(o)
    _, wid = np.unique(np.round(co / 2e-5).astype(np.int64), axis=0, return_inverse=True)
    wid = wid.ravel()
    par = list(range(wid.max() + 1))

    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    F = [[int(wid[v]) for v in p.vertices] for p in me.polygons]
    for f in F:
        r = find(f[0])
        for v in f[1:]:
            par[find(v)] = r
    vol, edges, faces = {}, {}, {}
    for i, (f, p) in enumerate(zip(F, me.polygons)):
        r = find(f[0])
        c = co[list(p.vertices)]
        vol[r] = vol.get(r, 0) + sum(float(np.dot(c[0], np.cross(c[k], c[k + 1]))) / 6 for k in range(1, len(c) - 1))
        faces.setdefault(r, []).append(i)
        e = edges.setdefault(r, {})
        for a, b in zip(f, f[1:] + f[:1]):
            if a != b:
                e[min(a, b), max(a, b)] = e.get((min(a, b), max(a, b)), 0) + 1
    bad = [r for r in vol if vol[r] < 0 and len(faces[r]) >= 6 and sum(n == 1 for n in edges[r].values()) <= .02 * len(edges[r])]
    if bad:
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        bmesh.ops.reverse_faces(bm, faces=[bm.faces[i] for r in bad for i in faces[r]])
        bm.to_mesh(me)
        bm.free()
    return len(bad)
