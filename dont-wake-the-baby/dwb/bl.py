"""Bridge between the numpy toolkit and Blender: objects, materials and dense animation curves."""
import os

import bpy
import numpy as np

from . import geo

BUILD = os.environ.get('DWB_BUILD', os.path.join(os.path.dirname(os.path.dirname(__file__)), 'build'))
TEX = os.path.join(BUILD, 'tex')
os.makedirs(TEX, exist_ok=True)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATS.clear()
    _IMG.clear()


def coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(c)
    return c


# ---------------------------------------------------------------- meshes

def mesh(m, name):
    me = bpy.data.meshes.new(name)
    nt, nq = len(m.t), len(m.q)
    me.vertices.add(len(m.v))
    me.vertices.foreach_set('co', m.v.astype(np.float32).ravel())
    loops = np.concatenate([m.t.ravel(), m.q.ravel()]).astype(np.int32)
    me.loops.add(len(loops))
    me.loops.foreach_set('vertex_index', loops)
    st = np.concatenate([np.arange(nt) * 3, nt * 3 + np.arange(nq) * 4]).astype(np.int32)
    me.polygons.add(nt + nq)
    me.polygons.foreach_set('loop_start', st)
    ids = np.concatenate([m.tm, m.qm])
    used, slot = np.unique(ids, return_inverse=True)
    for i in used:
        me.materials.append(material(geo.mat_name(i)))
    me.polygons.foreach_set('material_index', slot.ravel().astype(np.int32))
    uv = np.concatenate([m.tuv.reshape(-1, 2), m.quv.reshape(-1, 2)])
    if np.any(uv):
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', uv.astype(np.float32).ravel())
    for k, a in m.attr.items():
        if a.ndim == 1:
            me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', a.astype(np.float32))
        else:
            c = np.concatenate([a, np.ones((len(a), 1))], 1).astype(np.float32)
            me.attributes.new(k, 'FLOAT_COLOR', 'POINT').data.foreach_set('color', c.ravel())
    me.update(calc_edges=True)
    return me


def obj(m, name, c=None, smooth=True, sharp=None, parent=None, loc=None, rot=None, mtx=None):
    """Create an object. sharp is an angle in degrees above which edges stay hard."""
    if isinstance(m, geo.M):
        me = mesh(m, name)
        if smooth:
            me.shade_smooth()
            if m.n is not None:
                me.normals_split_custom_set_from_vertices(m.n.astype(np.float32))
            elif sharp:
                me.set_sharp_from_angle(angle=np.radians(sharp))
    else:
        me = m
    o = bpy.data.objects.new(name, me)
    (c or bpy.context.scene.collection).objects.link(o)
    if parent is not None:
        o.parent = parent
    if mtx is not None:
        set_mtx(o, mtx)
    if loc is not None:
        o.location = loc
    if rot is not None:
        o.rotation_euler = rot
    return o


def inst(o, name, c=None, mtx=None, loc=None, rot=None, scale=None, parent=None):
    """Linked duplicate sharing the mesh, so repeated props cost almost nothing."""
    k = bpy.data.objects.new(name, o.data)
    (c or bpy.context.scene.collection).objects.link(k)
    if parent is not None:
        k.parent = parent
    if mtx is not None:
        set_mtx(k, mtx)
    if loc is not None:
        k.location = loc
    if rot is not None:
        k.rotation_euler = rot
    if scale is not None:
        k.scale = (scale,) * 3 if np.isscalar(scale) else scale
    return k


def empty(name, c=None, parent=None, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, None)
    (c or bpy.context.scene.collection).objects.link(o)
    o.parent = parent
    o.location = loc
    o.empty_display_size = .2
    return o


def set_mtx(o, m):
    from mathutils import Matrix
    o.matrix_local = Matrix(np.asarray(m, float).tolist())


# ---------------------------------------------------------------- materials

MATS = {}
_IMG = {}
_LIB = {}


def define(name, **kw):
    """Register a material recipe; it is built the first time geometry uses it."""
    _LIB[name] = kw


def srgb(h):
    """'#rrggbb' or an sRGB tuple to linear RGB."""
    if isinstance(h, str):
        h = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = np.asarray(h, float)
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def image(path, data=False):
    key = (path, data)
    if key not in _IMG:
        im = bpy.data.images.load(path, check_existing=True)
        if data:
            im.colorspace_settings.name = 'Non-Color'
        _IMG[key] = im
    return _IMG[key]


class Nodes:
    """Tiny node-graph helper so that shaders read top to bottom."""

    def __init__(self, tree):
        self.t = tree

    def add(self, kind, inputs=None, **props):
        n = self.t.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        for k, v in (inputs or {}).items():
            self.set(n.inputs[k], v)
        return n

    def set(self, sock, v):
        if hasattr(v, 'is_output'):
            self.t.links.new(v, sock)
        elif isinstance(v, bpy.types.Node):
            self.t.links.new(v.outputs[0], sock)
        else:
            if sock.type == 'RGBA' and np.ndim(v) and len(v) == 3:
                v = (*v, 1)
            sock.default_value = v

    def math(self, op, a, b=0., c=0., clamp=False):
        n = self.add('ShaderNodeMath', operation=op, use_clamp=clamp)
        self.set(n.inputs[0], a)
        self.set(n.inputs[1], b)
        if op in ('MULTIPLY_ADD', 'SMOOTH_MIN', 'SMOOTH_MAX', 'COMPARE'):
            self.set(n.inputs[2], c)
        return n.outputs[0]

    def mix(self, f, a, b, blend='MIX'):
        n = self.add('ShaderNodeMix', data_type='RGBA', blend_type=blend)
        s = [i for i in n.inputs if i.type == 'RGBA']
        self.set(n.inputs[0], f)
        self.set(s[0], a)
        self.set(s[1], b)
        return [o for o in n.outputs if o.type == 'RGBA'][0]

    def ramp(self, f, stops, interp='LINEAR'):
        n = self.add('ShaderNodeValToRGB', {'Fac': f})
        r = n.color_ramp
        r.interpolation = interp
        while len(r.elements) < len(stops):
            r.elements.new(1.)
        for e, (p, c) in zip(r.elements, stops):
            e.position = p
            e.color = (*c, 1) if np.ndim(c) else (c, c, c, 1)
        return n.outputs[0]

    def noise(self, vec, scale, detail=2., rough=.5, dist=0.):
        n = self.add('ShaderNodeTexNoise', {'Scale': scale, 'Detail': detail, 'Roughness': rough, 'Distortion': dist})
        if vec is not None:
            self.set(n.inputs['Vector'], vec)
        return n.outputs[0]

    def vscale(self, vec, s):
        n = self.add('ShaderNodeVectorMath', operation='MULTIPLY')
        self.set(n.inputs[0], vec)
        n.inputs[1].default_value = s if np.ndim(s) else (s, s, s)
        return n.outputs[0]

    def bump(self, h, strength=.3, dist=.02, normal=None):
        n = self.add('ShaderNodeBump', {'Strength': strength, 'Distance': dist, 'Height': h})
        if normal is not None:
            self.set(n.inputs['Normal'], normal)
        return n.outputs[0]


def material(name):
    if name in MATS:
        return MATS[name]
    kw = dict(_LIB.get(name, {}))
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    n = Nodes(t)
    custom = kw.pop('custom', None)
    if custom is not None:
        t.nodes.clear()
        out = t.nodes.new('ShaderNodeOutputMaterial')
        custom(n, out)
        MATS[name] = m
        return m
    b = t.nodes['Principled BSDF']
    pbr(n, b, **kw)
    MATS[name] = m
    return m


def pbr(n, b, color=(.8, .8, .8), rough=.5, metal=0., coat=0., coat_rough=.03, spec=.5, sheen=0., sheen_rough=.4,
        sss=0., sss_radius=(1, .3, .15), sss_scale=.1, emit=None, estr=0., alpha=1., trans=0., ior=1.5,
        tex=None, data=None, bump=None, vary=0., vary_scale=3., attr=None, coat_tint=None, aniso=0., grain=None,
        mask=None, mask_color=(.008, .008, .009)):
    """Fill a Principled BSDF. tex / data are generated texture files; bump is (scale, strength, distance)."""
    I = b.inputs
    n.set(I['Base Color'], tuple(color))
    I['Roughness'].default_value = rough
    I['Metallic'].default_value = metal
    I['Coat Weight'].default_value = coat
    I['Coat Roughness'].default_value = coat_rough
    I['Specular IOR Level'].default_value = spec
    I['Sheen Weight'].default_value = sheen
    I['Sheen Roughness'].default_value = sheen_rough
    I['IOR'].default_value = ior
    I['Alpha'].default_value = alpha
    I['Transmission Weight'].default_value = trans
    if aniso:
        I['Anisotropic'].default_value = aniso
    if coat_tint is not None:
        I['Coat Tint'].default_value = (*coat_tint, 1)
    if sss:
        I['Subsurface Weight'].default_value = sss
        I['Subsurface Radius'].default_value = sss_radius
        I['Subsurface Scale'].default_value = sss_scale
    if emit is not None:
        n.set(I['Emission Color'], tuple(emit))
        I['Emission Strength'].default_value = estr
    obj_co = None
    if vary or bump or grain:
        obj_co = n.add('ShaderNodeTexCoord').outputs['Object']
    col = tuple(color)
    if tex:
        col = n.add('ShaderNodeTexImage', image=image(tex)).outputs['Color']
    if attr:
        col = n.add('ShaderNodeVertexColor', layer_name=attr).outputs['Color']
    if vary:
        f = n.noise(obj_co, vary_scale, 3.)
        dark = n.mix(1., col, (1 - vary,) * 3, 'MULTIPLY')
        col = n.mix(n.ramp(f, [(.35, 0.), (.65, 1.)]), dark, col)
    if mask:  # vertex attribute that paints rubber trim over the base material
        mk = n.math('GREATER_THAN', n.add('ShaderNodeAttribute', attribute_name=mask).outputs['Fac'], .5)
        col = n.mix(mk, col, mask_color)
    n.set(I['Base Color'], col)
    if data:  # R metallic, G roughness, B height
        s = n.add('ShaderNodeSeparateColor', {'Color': n.add('ShaderNodeTexImage', image=image(data, True)).outputs['Color']})
        met = s.outputs[0]
        if mask:
            met = n.math('MULTIPLY', met, n.math('SUBTRACT', 1., mk))
            n.set(I['Coat Weight'], n.math('SUBTRACT', coat, n.math('MULTIPLY', mk, coat * .8)))
        n.set(I['Metallic'], met)
        n.set(I['Roughness'], s.outputs[1])
        nn = n.bump(s.outputs[2], .6, .006)
        n.set(I['Normal'], nn)
        n.set(I['Coat Normal'], nn)
    if bump:
        sc, st, di = bump
        n.set(I['Normal'], n.bump(n.noise(obj_co, sc, 2.), st, di))


# ---------------------------------------------------------------- animation

def _bag(o, idname='OBJECT'):
    """Channel bag for an ID using Blender's layered actions."""
    ad = o.animation_data or o.animation_data_create()
    act = ad.action
    if act is None:
        act = bpy.data.actions.new(o.name)
        ad.action = act
    if ad.action_slot is None:
        ad.action_slot = act.slots.new(id_type=idname, name=o.name)
    if not act.layers:
        act.layers.new('base').strips.new(type='KEYFRAME')
    return act.layers[0].strips[0].channelbag(ad.action_slot, ensure=True)


def curve(o, path, idx, frames, vals, interp='LINEAR', idname='OBJECT', group=None, tol=1e-5):
    """Write one densely sampled F-curve, dropping keys that a straight line already reproduces."""
    f = np.asarray(frames, float)
    v = np.asarray(vals, float)
    if len(f) > 2:
        keep = np.ones(len(f), bool)
        s = np.diff(v) / np.maximum(np.diff(f), 1e-9)
        keep[1:-1] = np.abs(np.diff(s)) > tol
        f, v = f[keep], v[keep]
    bag = _bag(o, idname)
    fc = bag.fcurves.find(path, index=idx)
    if fc is not None:
        bag.fcurves.remove(fc)
    fc = bag.fcurves.new(path, index=idx)
    fc.keyframe_points.add(len(f))
    fc.keyframe_points.foreach_set('co', np.stack([f, v], 1).astype(np.float32).ravel())
    code = {'CONSTANT': 0, 'LINEAR': 1, 'BEZIER': 2}[interp]
    fc.keyframe_points.foreach_set('interpolation', np.full(len(f), code, np.int32))
    fc.update()
    return fc


def mat_to_quat(R):
    """(N,3,3) rotation matrices to continuous (w,x,y,z) quaternions."""
    R = np.asarray(R, float)
    t = np.trace(R, axis1=1, axis2=2)
    q = np.empty((len(R), 4))
    c = np.stack([t, R[:, 0, 0], R[:, 1, 1], R[:, 2, 2]], 1).argmax(1)
    for k in range(4):
        i = np.where(c == k)[0]
        if not len(i):
            continue
        r = R[i]
        if k == 0:
            s = np.sqrt(np.maximum(t[i] + 1, 1e-12)) * 2
            q[i] = np.stack([s / 4, (r[:, 2, 1] - r[:, 1, 2]) / s, (r[:, 0, 2] - r[:, 2, 0]) / s, (r[:, 1, 0] - r[:, 0, 1]) / s], 1)
        else:
            a = k - 1
            b, d = (a + 1) % 3, (a + 2) % 3
            s = np.sqrt(np.maximum(1 + r[:, a, a] - r[:, b, b] - r[:, d, d], 1e-12)) * 2
            o = np.empty((len(i), 4))
            o[:, 0] = (r[:, d, b] - r[:, b, d]) / s
            o[:, 1 + a] = s / 4
            o[:, 1 + b] = (r[:, b, a] + r[:, a, b]) / s
            o[:, 1 + d] = (r[:, d, a] + r[:, a, d]) / s
            q[i] = o
    sg = np.sign((q[1:] * q[:-1]).sum(1))
    sg[sg == 0] = 1
    q[1:] *= np.cumprod(sg)[:, None]
    return q


def animate(o, frames, pos=None, R=None, scale=None):
    """Key an object's location, rotation (as quaternions) and scale from arrays."""
    if pos is not None:
        for i in range(3):
            curve(o, 'location', i, frames, pos[:, i])
    if R is not None:
        o.rotation_mode = 'QUATERNION'
        q = mat_to_quat(R)
        for i in range(4):
            curve(o, 'rotation_quaternion', i, frames, q[:, i])
    if scale is not None:
        s = np.asarray(scale, float)
        s = np.repeat(s[:, None], 3, 1) if s.ndim == 1 else s
        for i in range(3):
            curve(o, 'scale', i, frames, s[:, i])


def shape_keys(o, base, keys):
    """Add shape keys given as {name: (N,3) positions}."""
    o.shape_key_add(name='Basis')
    for k, v in keys.items():
        kb = o.shape_key_add(name=k)
        kb.data.foreach_set('co', np.asarray(v, np.float32).ravel())
        kb.slider_min, kb.slider_max = -10, 10
        kb.value = 0
    return o.data.shape_keys


def animate_key(o, name, frames, vals):
    curve(o.data.shape_keys, f'key_blocks["{name}"].value', 0, frames, vals, idname='KEY')
