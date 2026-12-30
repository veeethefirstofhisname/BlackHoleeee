"""Hard-surface kit: bevelled primitives, lathes, pistons, bolts, hoses and extruded profiles."""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

import bl
import garment as G
from rig import unit


def xform(o, loc=(0, 0, 0), y=None, z=None, scale=None):
    """Place a part: local Y toward `y`, local Z toward `z`."""
    M = Matrix.Identity(4)
    if y is not None or z is not None:
        y = np.array([0, 1., 0]) if y is None else unit(y)
        z = np.array([0, 0, 1.]) if z is None else np.asarray(z, float)
        if np.linalg.norm(np.cross(y, z)) < 1e-4 * max(np.linalg.norm(z), 1e-9):      # parallel axes: any perpendicular will do
            z = np.array([0, -1., 0]) if abs(y[1]) < .9 else np.array([1., 0, 0])
        x = unit(np.cross(y, z))
        zz = np.cross(x, y)
        M = Matrix([[x[0], y[0], zz[0], 0], [x[1], y[1], zz[1], 0], [x[2], y[2], zz[2], 0], [0, 0, 0, 1]])
    if scale is not None:
        o.data.transform(Matrix.Diagonal((*scale, 1)))
    M.translation = Vector(loc)
    o.data.transform(M)
    o.data.update()
    return o


def bevel(o, w=.002, seg=2, angle=35, sub=0):
    if w:
        m = o.modifiers.new('Bevel', 'BEVEL')
        m.width, m.segments, m.limit_method, m.angle_limit = w, seg, 'ANGLE', math.radians(angle)
        m.harden_normals = False
    if sub:
        s = o.modifiers.new('S', 'SUBSURF')
        s.levels = s.render_levels = sub
    if o.modifiers:
        bl.apply_modifiers(o)
    return o


def box(name, size, bev=.003, seg=2, taper=(1, 1), mats=(), shear=0):
    """Box centred on the origin; taper scales the +Y end."""
    x, y, z = [s / 2 for s in size]
    tx, tz = taper
    v = [(-x, -y, -z), (x, -y, -z), (x, -y, z), (-x, -y, z), (-x * tx, y, -z * tz + shear), (x * tx, y, -z * tz + shear), (x * tx, y, z * tz + shear), (-x * tx, y, z * tz + shear)]
    f = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    o = bl.mesh(name, v, f, mats=mats)
    G.fix_normals(o)
    return bevel(o, bev, seg)


def lathe(name, profile, seg=24, mats=(), arc=360, cap=True):
    """Revolve (radius, y) pairs around local Y."""
    p = np.array(profile, float)
    a = np.radians(np.linspace(0, arc, seg, endpoint=arc < 360))
    P = np.stack([np.outer(np.cos(a), p[:, 0]), np.tile(p[:, 1], (seg, 1)), np.outer(np.sin(a), p[:, 0])], -1)
    o = G.grid(name, P, closed_u=arc >= 360, mats=mats)
    bm = bl.bm_edit(o)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    if cap:
        edges = [e for e in bm.edges if e.is_boundary]
        if edges:
            bmesh.ops.holes_fill(bm, edges=edges, sides=0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bl.bm_done(bm, o)
    return o


def cyl(name, r, h, bev=.0015, seg=24, r2=None, mats=()):
    r2 = r if r2 is None else r2
    b = min(bev, r * .45, h * .45)
    return lathe(name, [(0, -h / 2), (r - b, -h / 2), (r - b * .3, -h / 2 + b * .3), (r, -h / 2 + b), (r2, h / 2 - b), (r2 - b * .3, h / 2 - b * .3), (r2 - b, h / 2), (0, h / 2)], seg, mats)


def bolt(name, r=.006, h=.004, mats=(), hexed=True):
    if hexed:
        o = cyl(name, r, h, r * .18, 6, mats=mats)
        d = cyl(name + 'd', r * .55, h * 1.35, r * .12, 10, mats=mats)
        return bl.join([o, d], name)
    return lathe(name, [(0, -h / 2), (r, -h / 2), (r * .97, h * .1), (r * .75, h * .42), (r * .3, h * .5), (0, h * .5)], 12, mats)


def extrude(name, outline, depth, bev=.002, seg=2, mats=(), holes=()):
    """Polygon in local XY extruded along Z, centred."""
    bm = bmesh.new()
    pts = np.array(outline, float)
    lo = [bm.verts.new((x, y, -depth / 2)) for x, y in pts]
    f = bm.faces.new(lo)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, verts=[v for v in r['geom'] if isinstance(v, bmesh.types.BMVert)], vec=(0, 0, depth))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    o = bl.link(bpy.data.objects.new(name, me))
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    return bevel(o, bev, seg)


def piston(name, a, b, r, rod=.55, sleeve=.55, mats=(), rod_mat=0, seg=14):
    """Hydraulic strut from a to b: cylinder, gland collar and polished rod."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = np.linalg.norm(b - a)
    d = unit(b - a)
    s = L * sleeve
    body = lathe(name, [(0, 0), (r * .8, 0), (r, r * .25), (r, s * .12), (r * 1.13, s * .14), (r * 1.13, s * .2), (r, s * .22), (r, s * .8), (r * 1.18, s * .82), (r * 1.18, s * .97), (r * .8, s), (0, s)], seg, mats)
    rodo = lathe(name + 'r', [(0, s * .9), (r * rod, s * .9), (r * rod, L - r), (r * .95, L - r * .9), (r * .95, L), (0, L)], seg, mats)
    if rod_mat:
        rodo.data.polygons.foreach_set('material_index', [rod_mat] * len(rodo.data.polygons))
    ref = np.array([0, 0, 1.]) if abs(d[2]) < .9 else np.array([1., 0, 0])
    o = bl.join([body, rodo], name)
    return xform(o, a, d, ref)


def hose(name, pts, r, sides=8, rib=0.0, n=None, mats=()):
    P = G.catmull(pts, n or max(12, len(pts) * 6))
    rr = np.full(len(P), r)
    if rib:
        P = G.catmull(pts, (n or len(pts) * 6) * 2)
        rr = r * (1 + rib * (np.arange(len(P)) % 2))
    return G.tube(name, P, rr, sides, mats=mats)


def uv_box(o, scale=1.0):
    """Metric box-projected UVs for parts without a natural unwrap."""
    me = o.data
    layer = me.uv_layers.active or me.uv_layers.new(name='UVMap')
    co = bl.coords(o)
    uv = np.zeros((len(me.loops), 2), dtype=np.float32)
    li = np.empty(len(me.loops), dtype=np.int32)
    me.loops.foreach_get('vertex_index', li)
    for p in me.polygons:
        n = np.abs(p.normal)
        k = int(np.argmax(n))
        ax = [(1, 2), (0, 2), (0, 1)][k]
        for l in p.loop_indices:
            uv[l] = co[li[l]][list(ax)] * scale
    layer.data.foreach_set('uv', uv.ravel())
    return o


def assign(o, index):
    o.data.polygons.foreach_set('material_index', np.full(len(o.data.polygons), index, dtype=np.int32))
    return o


def mirror(o, name=None):
    c = o.copy()
    c.data = o.data.copy()
    c.name = name or o.name + '_m'
    bl.link(c)
    c.data.transform(Matrix.Diagonal((-1, 1, 1, 1)))
    c.data.flip_normals()
    c.data.update()
    return c
