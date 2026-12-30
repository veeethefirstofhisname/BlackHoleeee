"""Tailoring tools: shells cut from the fitted body, cloth simulation, straps, wraps and plates."""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

import bl
import human
from rig import Surface, smooth, unit, UP, FWD, LEFT


def tights(h, name, offset=.01, pred=None, group='helper-tights'):
    """Body-hugging shell with clean edge loops from the base mesh helper geometry."""
    _, _, faces, _, g = human.base()
    F = [f for f, k in zip(faces, g) if k == group]
    used = np.unique(np.concatenate([np.array(f) for f in F]))
    lut = {int(v): i for i, v in enumerate(used)}
    co = h.co[used]
    F = [[lut[v] for v in f] for f in F]
    if pred is not None:
        F = [f for f in F if pred(co[f].mean(0))]
    o = bl.mesh(name, co, F)
    clean(o)
    push(o, offset)
    return o


def clean(o, dist=1e-5):
    bm = bl.bm_edit(o)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=dist)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bl.bm_done(bm, o)
    return o


def push(o, d):
    """Offset along normals. d may be a scalar or a function of vertex position."""
    co, n = bl.coords(o), bl.normals(o)
    k = np.array([d(c) for c in co])[:, None] if callable(d) else d
    bl.set_coords(o, co + n * k)
    return o


def cut(o, point, normal, keep='neg', seam=False, region=None):
    """Slice with a plane. keep='neg' discards the side the normal points to; keep=None only inserts an edge loop."""
    bm = bl.bm_edit(o)
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    if region is not None:
        fs = [f for f in bm.faces if region(np.array(f.calc_center_median()))]
        es = {e for f in fs for e in f.edges}
        vs = {v for f in fs for v in f.verts}
        geom = list(vs) + list(es) + fs
    r = bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=Vector(point), plane_no=Vector(normal).normalized(),
                               clear_outer=keep == 'neg', clear_inner=keep == 'pos')
    if seam:
        for e in r['geom_cut']:
            if isinstance(e, bmesh.types.BMEdge):
                e.seam = True
    bl.bm_done(bm, o)
    return o


def trim(o, planes, pred):
    """Insert clean edge loops along several planes, then delete the faces pred() selects."""
    # only cut close to the opening: a plane run through the whole garment leaves slivers that crinkle in the solver
    C = [np.array(p.center) for p in o.data.polygons if pred(np.array(p.center))]
    lo, hi = (np.min(C, 0) - .045, np.max(C, 0) + .045) if C else (np.full(3, -9.), np.full(3, 9.))
    for p, n in planes:
        cut(o, p, n, None, region=lambda c: pred(c) or _near(c, p, n) and (c > lo).all() and (c < hi).all())
    bm = bl.bm_edit(o)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if pred(np.array(f.calc_center_median()))], context='FACES')
    bl.bm_done(bm, o)
    return clean(o)


def _near(c, p, n, d=.05):
    return abs(np.dot(c - np.asarray(p), unit(n))) < d


def heal(o, limit=.035, passes=12):
    """Pull solver outliers back: any vertex on an over-stretched edge is averaged with its neighbours."""
    co = bl.coords(o)
    e = np.array([tuple(q.vertices) for q in o.data.edges])
    for _ in range(passes):
        L = np.linalg.norm(co[e[:, 0]] - co[e[:, 1]], axis=1)
        bad = np.unique(e[L > limit])
        if not len(bad):
            break
        s, k = np.zeros_like(co), np.zeros(len(co))
        ok = np.ones(len(co), bool)
        far = np.zeros(len(co))
        np.maximum.at(far, e[:, 0], L), np.maximum.at(far, e[:, 1], L)
        for a, b in ((0, 1), (1, 0)):
            w = 1 / (1e-3 + far[e[:, b]]) ** 2
            np.add.at(s, e[:, a], co[e[:, b]] * w[:, None]), np.add.at(k, e[:, a], w)
        co[bad] = s[bad] / k[bad][:, None]
    bl.set_coords(o, co)
    return o


def subdivide(o, levels=1, simple=False):
    m = o.modifiers.new('sub', 'SUBSURF')
    m.levels = m.render_levels = levels
    m.subdivision_type = 'SIMPLE' if simple else 'CATMULL_CLARK'
    return bl.apply_modifiers(o)


def unwrap(o, scale=None, margin=.01):
    bl.activate(o)
    if not o.data.uv_layers:
        o.data.uv_layers.new(name='UVMap')
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.unwrap(method='ANGLE_BASED', margin=margin)
    bpy.ops.object.mode_set(mode='OBJECT')
    return metric_uv(o)


def metric_uv(o, layer=0):
    """Rescale UVs so one unit equals one metre of fabric."""
    me = o.data
    uv = np.empty(len(me.loops) * 2, dtype=np.float32)
    me.uv_layers[layer].data.foreach_get('uv', uv)
    uv = uv.reshape(-1, 2)
    li = np.empty(len(me.loops), dtype=np.int32)
    me.loops.foreach_get('vertex_index', li)
    co = bl.coords(o)
    a3 = a2 = 0
    for p in me.polygons:
        i = list(p.loop_indices)
        q, r = co[li[i]], uv[i]
        for k in range(1, len(i) - 1):
            a3 += np.linalg.norm(np.cross(q[k] - q[0], q[k + 1] - q[0]))
            a2 += abs(float((r[k] - r[0])[0] * (r[k + 1] - r[0])[1] - (r[k] - r[0])[1] * (r[k + 1] - r[0])[0]))
    uv *= math.sqrt(a3 / max(a2, 1e-12))
    me.uv_layers[layer].data.foreach_set('uv', uv.ravel())
    return o


def collider(co, faces, name='Collider', thickness=.004, inflate=0.0):
    o = bl.mesh(name, co, faces)
    if inflate:
        push(o, inflate)
    m = o.modifiers.new('Collision', 'COLLISION')
    o.collision.thickness_outer = thickness
    o.collision.thickness_inner = .02
    o.collision.cloth_friction = 12
    o.collision.damping = .6
    o.hide_render = True
    return o


def simulate(o, frames=50, pin=None, shrink=-.06, mass=.35, tension=18, bend=.4, shear=6, air=1.2, gravity=1.0, quality=7, self_collide=False, distance=.004, pressure=None, settle=None, goal=.995):
    """Drape with Blender's cloth solver and keep the final frame as geometry (cached on the inputs)."""
    import hashlib
    import time
    from paths import WORK
    start = bl.coords(o)
    if pin is not None and callable(pin):
        pin = np.array([pin(c) for c in start])
    key = hashlib.sha1()
    for a in [start] + [bl.coords(c) for c in bpy.context.scene.objects if any(m.type == 'COLLISION' for m in c.modifiers)] + ([np.asarray(pin, float)] if pin is not None else []):
        key.update(np.round(a, 5).tobytes())
    key.update(repr((len(o.data.polygons), frames, shrink, mass, tension, bend, shear, air, gravity, quality, self_collide, distance, pressure)).encode())
    cache = WORK / 'sim' / (key.hexdigest()[:20] + '.npy')
    if cache.exists():
        bl.set_coords(o, np.load(cache))
        return o
    t0 = time.time()
    s = bpy.context.scene
    s.frame_start, s.frame_end = 1, frames
    s.gravity = (0, 0, -9.81 * gravity)
    if pin is not None:
        g = o.vertex_groups.get('pin') or o.vertex_groups.new(name='pin')
        co = bl.coords(o)
        w = np.array([pin(c) for c in co]) if callable(pin) else np.asarray(pin)
        for i, v in enumerate(w):
            if v > 0:
                g.add((i,), float(min(v, 1)), 'REPLACE')
    m = o.modifiers.new('Cloth', 'CLOTH')
    c = m.settings
    c.quality = quality
    c.mass = mass
    c.air_damping = air
    c.tension_stiffness = c.compression_stiffness = tension
    c.shear_stiffness = shear
    c.bending_stiffness = bend
    c.tension_damping = c.compression_damping = 6
    c.shear_damping, c.bending_damping = 5, .6
    c.shrink_min = shrink
    c.time_scale = 1.0
    if pin is not None:
        c.vertex_group_mass = 'pin'
        c.pin_stiffness = 1.0
    if pressure:
        c.use_pressure = True
        c.uniform_pressure_force = pressure
    k = m.collision_settings
    k.use_collision = True
    k.distance_min = distance
    k.collision_quality = 3
    k.friction = 8
    k.use_self_collision = self_collide
    if self_collide:
        k.self_distance_min = distance * .9
    m.point_cache.frame_start, m.point_cache.frame_end = 1, frames
    for f in range(1, frames + 1):
        s.frame_set(f)
    bl.apply_modifiers(o)
    if o.vertex_groups.get('pin'):
        o.vertex_groups.remove(o.vertex_groups['pin'])
    cache.parent.mkdir(exist_ok=True)
    np.save(cache, bl.coords(o))
    print(f'  simulated {o.name}: {len(start)} verts, {frames} frames, {time.time() - t0:.1f}s')
    return o


def relax(o, steps=4, rate=.4, mask=None):
    F = [tuple(p.vertices) for p in o.data.polygons]
    bl.set_coords(o, smooth(bl.coords(o), F, steps, rate, mask))
    return o


def unpoke(o, surf, clearance=.004, steps=2):
    """Push any vertex that ended up inside the body back outside it."""
    F = [tuple(p.vertices) for p in o.data.polygons]
    for _ in range(steps):
        co = bl.coords(o)
        loc, n, _, d = surf.nearest(co)
        bad = np.clip(clearance - d, 0, None)
        bad[d < -.06] = 0
        push_v = smooth(n * bad[:, None], F, 1, .3)
        bl.set_coords(o, co + np.where(bad[:, None] > 0, n * bad[:, None], push_v))
    return o


def _iso(y):
    """The nearest sequence that never decreases."""
    v, w = [], []
    for a in y:
        v.append(float(a)), w.append(1)
        while len(v) > 1 and v[-2] > v[-1]:
            b, k = v.pop(), w.pop()
            v[-1] = (v[-1] * w[-1] + b * k) / (w[-1] + k)
            w[-1] += k
    return np.repeat(v, w)


def _ease(o, co, m, passes, rings=3):
    """Laplacian flattening inside a soft mask m (0..1 per vertex)."""
    e = np.array([tuple(q.vertices) for q in o.data.edges])
    n = np.bincount(e.ravel(), minlength=len(co)).astype(float)[:, None]

    def near(x):
        a = np.zeros_like(x)
        np.add.at(a, e[:, 0], x[e[:, 1]]), np.add.at(a, e[:, 1], x[e[:, 0]])
        return a / np.maximum(n, 1)
    m = m.astype(float)[:, None]
    for _ in range(rings):
        big = m.copy()
        np.maximum.at(big, e[:, 0], m[e[:, 1]]), np.maximum.at(big, e[:, 1], m[e[:, 0]])
        m = big
    for _ in range(3):
        m = .5 * m + .5 * near(m)
    for _ in range(passes):
        co = co + m * .8 * (near(co) - co)
    return co


def comb(o, axis, keep=.25, passes=40):
    """A hanging panel may wave in and out but never double back on itself: the angle along every row is made to run one way."""
    nu, nv = o['nu'], o['nv']
    co = bl.coords(o)
    c = co.reshape(nu, nv, 3) - [axis[0], axis[1], 0]
    th = np.unwrap(np.arctan2(c[..., 0], -c[..., 1]), axis=0)
    r = np.hypot(c[..., 0], c[..., 1])
    s = np.sign((th[-1] - th[0]).mean())
    base = np.arange(nu)[:, None] * (keep * np.abs(th[-1] - th[0]) / (nu - 1))[None]
    t = np.stack([_iso(row) for row in (th * s - base).T], 1)
    new = (t + base) * s
    moved = np.abs(new - th) * r
    P = np.stack([axis[0] + np.sin(new) * r, axis[1] - np.cos(new) * r, c[..., 2]], -1).reshape(-1, 3)
    if (moved > .002).any():
        P = _ease(o, P, (moved > .002).ravel(), passes)
    bl.set_coords(o, P)
    return int((moved > .002).sum())


def unfold(o, gap=.008, passes=36, rounds=5):
    """Ease cloth flat where the solver left it lying in a fold on top of itself."""
    from mathutils.bvhtree import BVHTree
    F = [tuple(p.vertices) for p in o.data.polygons]
    of = [set() for _ in o.data.vertices]
    for i, f in enumerate(F):
        for v in f:
            of[v].update(f)
    first = None
    for _ in range(rounds):
        co, n = bl.coords(o), bl.normals(o)
        T = BVHTree.FromPolygons([Vector(c) for c in co], F)
        m = np.zeros(len(co), dtype=bool)
        for i, (c, d) in enumerate(zip(co, n)):
            for k in (1, -1):
                v = Vector(d) * k
                h = T.ray_cast(Vector(c) + v * 3e-4, v, gap)
                if h[0] is not None and not of[i].intersection(F[h[2]]):
                    m[i] = True
                    m[list(F[h[2]])] = True
        first = int(m.sum()) if first is None else first
        if m.sum() < 4:
            break
        bl.set_coords(o, _ease(o, co, m, passes))
    return first, int(m.sum())


def soften(o, angle=55, passes=14, rounds=4):
    """Round off pinched creases: any edge folded sharper than `angle` is eased together with its surroundings."""
    first = 0
    for k in range(rounds):
        me = o.data
        nrm = np.empty(len(me.polygons) * 3, dtype=np.float32)
        me.polygons.foreach_get('normal', nrm)
        nrm = nrm.reshape(-1, 3)
        by = {}
        for i, p in enumerate(me.polygons):
            for e in p.edge_keys:
                by.setdefault(e, []).append(i)
        m = np.zeros(len(me.vertices), dtype=bool)
        lim = math.cos(math.radians(angle))
        for e, f in by.items():
            if len(f) == 2 and nrm[f[0]] @ nrm[f[1]] < lim:
                m[list(e)] = True
        first = first or int(m.sum())
        if not m.any():
            break
        bl.set_coords(o, _ease(o, bl.coords(o), m, passes, 2))
    return first, int(m.sum())


def over_limb(o, parts, p0, p1, clearance=.005, reach=.03):
    """A sleeve lies on top of whatever is worn on the arm inside it. The arm twists within the sleeve, so it clears the widest point all the way round."""
    p0, d = np.asarray(p0, float), unit(np.asarray(p1, float) - np.asarray(p0, float))
    x = unit(np.cross(d, [0, 1, 0]))
    M = np.stack([x, np.cross(d, x), d])                    # rows: two directions across the limb, then along it
    V = np.concatenate([(bl.coords(q) - p0) @ M.T for q in parts])
    vr, z0, z1 = np.hypot(V[:, 0], V[:, 1]), V[:, 2].min(), V[:, 2].max()
    zs = np.linspace(z0, z1, 60)
    wide = np.array([vr[np.abs(V[:, 2] - z) < .007].max(initial=0) for z in zs])
    co = (bl.coords(o) - p0) @ M.T
    r = np.hypot(co[:, 0], co[:, 1])
    z = np.clip(co[:, 2], z0, z1)
    lim = np.interp(z, zs, wide) + clearance - np.maximum(0, np.abs(co[:, 2] - z) - .004)
    m = (np.abs(co[:, 2] - z) < reach) & (r < .11) & (r < lim)
    co[m, :2] *= (lim[m] / np.maximum(r[m], 1e-5))[:, None]
    bl.set_coords(o, p0 + co @ M)
    return int(m.sum())


class Belts:
    """What is wrapped round the waist: how far out its inner and outer faces are, at any height and direction."""

    def __init__(self, objs, axis):
        from mathutils.bvhtree import BVHTree
        V, F = [], []
        for o in objs:
            k = len(V)
            V += [v.co.copy() for v in o.data.vertices]
            F += [tuple(q + k for q in p.vertices) for p in o.data.polygons]
        self.tree, self.axis = BVHTree.FromPolygons(V, F), axis
        z = [v.z for v in V]
        self.z0, self.z1 = min(z), max(z)

    def polar(self, co):
        d = co[:, :2] - np.asarray(self.axis)[:2]
        r = np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-6)
        return d / r[:, None], r

    def _hit(self, d, z, outer):
        """Widest outer (or narrowest inner) distance within a centimetre of this height, so coarse cloth clears a thin cord too."""
        out = []
        for q in (z - .010, z - .005, z, z + .005, z + .010):
            a = Vector((self.axis[0], self.axis[1], min(max(q, self.z0 + .003), self.z1 - .003)))
            v = Vector((d[0], d[1], 0))
            h = self.tree.ray_cast(a + v * .8, -v, .8) if outer else self.tree.ray_cast(a, v, .8)
            if h[0] is not None:
                out.append(.8 - h[3] if outer else h[3])
        return None if not out else max(out) if outer else min(out)

    def under(self, o, clearance=.004, reach=.06, low=-1e9):
        """Cloth the belts hold down stays inside them and eases back out above and below. low: leave everything beneath this height alone."""
        return self._fit(o, clearance, reach, False, low)

    def over(self, o, clearance=.003, reach=.03):
        """Cloth that falls across the belts stays outside them."""
        return self._fit(o, clearance, reach, True)

    def _fit(self, o, clearance, reach, outer, low=-1e9):
        co = bl.coords(o)
        d, r = self.polar(co)
        n = 0
        for i in np.nonzero((co[:, 2] > max(low, self.z0 - reach)) & (co[:, 2] < self.z1 + reach))[0]:
            z = min(max(co[i, 2], self.z0 + .003), self.z1 - .003)
            h = self._hit(d[i], z, outer)
            if h is None or r[i] > h + .05:                  # a hanging sleeve is at the same height but not at the waist
                continue
            away = max(0.0, abs(co[i, 2] - z) - .003)
            lim = h + clearance - away if outer else h - clearance + away
            if (r[i] < lim) if outer else (r[i] > lim):
                co[i, :2] = np.asarray(self.axis)[:2] + d[i] * lim
                n += 1
        bl.set_coords(o, co)
        return n

    def lay(self, o, path, clearance=.006, half=.022):
        """Shift a hanging ribbon outward, section by section, until it lies on top of everything here. Returns its new path."""
        path = np.array(path, float)
        need = np.zeros(len(path))
        for i, p in enumerate(path):
            for k in (-half, 0, half):
                q = p + [k, 0, 0]
                if self.z0 < q[2] < self.z1:
                    d, r = self.polar(q[None])
                    h = self._hit(d[0], q[2], True)
                    if h is not None:
                        need[i] = max(need[i], h + clearance - r[0])
        s = need.copy()
        for _ in range(12):
            t = np.concatenate([s[:1], s, s[-1:]])
            s = np.maximum(need, (t[:-2] + 2 * t[1:-1] + t[2:]) / 4)
        out = unit(np.append((path[:, :2] - np.asarray(self.axis)[:2]).mean(0), 0))
        co = bl.coords(o)
        k = np.argsort(path[:, 2])
        bl.set_coords(o, co + out * np.interp(co[:, 2], path[k, 2], s[k])[:, None])
        return path + out * s[:, None]

    def hold(self, co, W, Wb, fade=.04):
        """Cloth under or across the belts moves with them, so the two never part."""
        a = np.maximum(self.z0 - co[:, 2], co[:, 2] - self.z1)
        g = 1 - np.clip(a / fade, 0, 1)
        d, r = self.polar(co)
        for i in np.nonzero(g > 0)[0]:                       # sleeves hang past the waist at the same height: they follow the arms, not the belt
            h = self._hit(d[i], co[i, 2], True)
            g[i] *= 0 if h is None else np.clip((h + .055 - r[i]) / .02, 0, 1)
        g = (g * g * (3 - 2 * g))[:, None]
        return W * (1 - g) + Wb * g


def tuck(o, t=.002, rounds=3):
    """After decimation a lining can stand proud of its own cloth in tight pleats: put it back behind. Needs the 'lining' flag from thicken()."""
    from mathutils.bvhtree import BVHTree
    a = o.data.attributes.get('lining')
    if a is None:
        return 0
    L = np.empty(len(o.data.vertices), dtype=np.float32)
    a.data.foreach_get('value', L)
    idx = np.nonzero(L > .5)[0]
    if not len(idx):
        return 0
    F = [tuple(p.vertices) for p in o.data.polygons if max(L[v] for v in p.vertices) < .5]
    n = 0
    for _ in range(rounds):
        co = bl.coords(o)
        T = BVHTree.FromPolygons([Vector(c) for c in co], F)
        moved = 0
        for i in idx:
            loc, nn, _, dist = T.find_nearest(Vector(co[i]), .012)
            if loc is None:
                continue
            s = (Vector(co[i]) - loc).dot(nn)
            if s > -.55 * t and dist < .008:
                co[i] -= np.array(nn) * min(.006, s + t)
                moved += 1
        bl.set_coords(o, co)
        n = max(n, moved)
        if not moved:
            break
    return n


def thicken(o, t=.003, offset=-1, rim=True, inner_mat=0, rim_mat=0):
    m = o.modifiers.new('Solid', 'SOLIDIFY')
    m.thickness = t
    m.offset = offset
    m.use_rim = rim
    m.use_even_offset = False
    m.material_offset = inner_mat
    m.material_offset_rim = rim_mat
    n = len(o.data.vertices)
    o = bl.apply_modifiers(o)                       # the inner shell is appended in the same vertex order: flag it, so later steps can tell a lining from its cloth
    o.data.attributes.new('lining', 'FLOAT', 'POINT').data.foreach_set('value', (np.arange(len(o.data.vertices)) >= n).astype(np.float32))
    return o


def grid(name, P, closed_u=False, closed_v=False, uv=None, flip=False, mats=()):
    """Surface from an (nu, nv, 3) array of points with metric UVs."""
    P = np.asarray(P, float)
    nu, nv = P.shape[:2]
    F, FU = [], []
    if uv is None:
        du = np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1)
        dv = np.linalg.norm(np.diff(P, axis=1), axis=2).mean(0)
        lu = np.linalg.norm(P[0] - P[-1], axis=1).mean() if closed_u else 0
        lv = np.linalg.norm(P[:, 0] - P[:, -1], axis=1).mean() if closed_v else 0
        U = np.concatenate([[0], np.cumsum(du), [du.sum() + lu]])
        Vv = np.concatenate([[0], np.cumsum(dv), [dv.sum() + lv]])
    else:
        U, Vv = uv
    UV = np.stack(np.meshgrid(U[:nu + 1], Vv[:nv + 1], indexing='ij'), -1).reshape(-1, 2) if len(U) > nu or len(Vv) > nv else np.stack(np.meshgrid(U, Vv, indexing='ij'), -1).reshape(-1, 2)
    w = min(len(Vv), nv + 1)
    for i in range(nu if closed_u else nu - 1):
        for j in range(nv if closed_v else nv - 1):
            a, b = i, (i + 1) % nu
            c, d = j, (j + 1) % nv
            q = [a * nv + c, b * nv + c, b * nv + d, a * nv + d]
            t = [i * w + j, (i + 1) * w + j, (i + 1) * w + j + 1, i * w + j + 1]
            F.append(q[::-1] if flip else q)
            FU.append(t[::-1] if flip else t)
    return bl.mesh(name, P.reshape(-1, 3), F, UV, FU, mats)


def catmull(pts, n, closed=False):
    """Resampled Catmull-Rom curve with near-uniform spacing."""
    P = np.asarray(pts, float)
    Q = np.vstack([P[-1], P, P[0], P[1]]) if closed else np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(Q) - 2):
        t = np.linspace(0, 1, 24, endpoint=False)[:, None]
        a, b, c, d = Q[i - 1:i + 3]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    C = np.vstack(out + ([P[:1]] if closed else [P[-1:]]))
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
    q = np.linspace(0, s[-1], n + 1 if closed else n)
    R = np.stack([np.interp(q, s, C[:, k]) for k in range(P.shape[1])], 1)
    return R[:-1] if closed else R


def frames(path, up=None, closed=False):
    """Rotation-minimising frames (t, n, b) along a path; up may give per-point normals."""
    P = np.asarray(path)
    T = np.gradient(P, axis=0) if not closed else (np.roll(P, -1, 0) - np.roll(P, 1, 0))
    T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
    N = np.zeros_like(P)
    if up is not None:
        U = np.broadcast_to(np.asarray(up, float), P.shape)
        N = U - T * (U * T).sum(1, keepdims=True)
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    else:
        n = unit(np.cross(T[0], [.3, .8, .52]))
        for i in range(len(P)):
            n = unit(n - T[i] * n.dot(T[i]))
            N[i] = n
    return T, N, np.cross(T, N)


def tube(name, path, radius, sides=8, closed=False, squash=(1, 1), up=None, twist=0, caps=True, mats=(), profile=None):
    P = np.asarray(path, float)
    r = np.broadcast_to(np.asarray(radius, float), (len(P),))
    T, N, B = frames(P, up, closed)
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    if profile is None:
        profile = np.stack([np.cos(a) * squash[0], np.sin(a) * squash[1]], 1)
    sides = len(profile)
    rows = []
    for i in range(len(P)):
        t = twist * i / max(len(P) - 1, 1)
        c, s = math.cos(t), math.sin(t)
        x, y = profile[:, 0] * c - profile[:, 1] * s, profile[:, 0] * s + profile[:, 1] * c
        rows.append(P[i] + r[i] * (N[i] * x[:, None] + B[i] * y[:, None]))
    o = grid(name, np.array(rows), closed_u=closed, closed_v=True, mats=mats, flip=True)
    if caps and not closed:
        bm = bl.bm_edit(o)
        bm.verts.ensure_lookup_table()
        n = len(rows)
        uvl = bm.loops.layers.uv.active
        for ring, rev in ((range(sides), False), (range((n - 1) * sides, n * sides), True)):
            vs = [bm.verts[i] for i in ring]
            try:
                f = bm.faces.new(vs[::-1] if rev else vs)
                f.smooth = True
                if uvl:
                    c = np.mean([v.co for v in vs], 0)
                    for k, l in enumerate(f.loops):
                        l[uvl].uv = (.01 * math.cos(2 * math.pi * k / sides), .01 * math.sin(2 * math.pi * k / sides))
            except ValueError:
                pass
        bl.bm_done(bm, o)
    return o


def band(name, path, normal, width, thick=.004, closed=False, segs=4, bulge=0.0, mats=(), twist=None, taper=None):
    """Flat strap: `normal` points away from the body, width runs across the path."""
    P = np.asarray(path, float)
    n = len(P)
    T, N, B = frames(P, normal, closed)
    w = np.broadcast_to(np.asarray(width, float), (n,)) * (1 if taper is None else np.asarray(taper))
    s = np.linspace(-.5, .5, segs + 1)
    top = [(x, thick + bulge * (1 - (2 * x) ** 2)) for x in s]
    prof = top + [(.5, thick * .35), (.44, 0)] + [(-.44, 0), (-.5, thick * .35)]
    prof = np.array(prof)
    rows = P[:, None] + B[:, None] * (prof[None, :, 0:1] * w[:, None, None]) + N[:, None] * prof[None, :, 1:2]
    o = grid(name, rows, closed_u=closed, closed_v=True, mats=mats)
    if not closed:
        bm = bl.bm_edit(o)
        bm.verts.ensure_lookup_table()
        k = len(prof)
        for ring, rev in ((range(k), True), (range((n - 1) * k, n * k), False)):
            vs = [bm.verts[i] for i in ring]
            f = bm.faces.new(vs[::-1] if rev else vs)
            f.smooth = True
        bl.bm_done(bm, o)
    fix_normals(o)
    return o


def fix_normals(o):
    bm = bl.bm_edit(o)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bl.bm_done(bm, o)
    return o


def around(surf, center, axis, ref, height, n=72, offset=.004, last=True, tilt=None, start=0, turns=1.0, taut=False, span=None):
    """Points where rays from an axis leave the body: a snug loop at `height` along the axis.
    taut: a belt under tension bridges hollows, so the loop follows the convex outline.
    span: (low, high) heights a wide sash covers; every strip of it then shares one outline."""
    axis = unit(axis)
    x = unit(np.asarray(ref) - axis * np.dot(ref, axis))
    y = np.cross(axis, x)
    A = start + 2 * np.pi * turns * np.arange(n) / n
    N = np.cos(A)[:, None] * x + np.sin(A)[:, None] * y
    C = np.array([np.asarray(center) + axis * ((height(i / n) if callable(height) else height) + (float(np.dot(tilt, d)) if tilt is not None else 0)) for i, d in enumerate(N)])
    R = np.array([surf.ray(c, d, last=last) or np.nan for c, d in zip(C, N)])
    gap = np.isnan(R)                                      # the surface may have a hole here: carry the outline across it
    if gap.all():
        R[:] = .1
    elif gap.any():
        k = np.arange(n)
        R[gap] = np.interp(k[gap], np.concatenate([k[~gap] - n, k[~gap], k[~gap] + n]), np.tile(R[~gap], 3)) if abs(turns - 1) < 1e-6 else np.interp(k[gap], k[~gap], R[~gap])
    if taut:
        from scipy.spatial import ConvexHull
        Q = np.stack([R * np.cos(A), R * np.sin(A)], 1)
        eq = ConvexHull(Q).equations                       # n.x + d <= 0 inside
        den = np.stack([np.cos(A), np.sin(A)], 1) @ eq[:, :2].T
        R = np.min(np.where(den > 1e-6, -eq[:, 2] / np.where(den > 1e-6, den, 1), np.inf), 1)
        if span:
            wide = [np.hypot(*((q := around(surf, center, axis, ref, h, n, 0, last, None, start, turns, True)[0] - np.asarray(center)) @ np.stack([x, y], 1)).T) for h in np.linspace(*span, 5)]
            R = .8 * np.max(wide, 0) + .2 * R
    return C + N * (R + offset)[:, None], N


def outline(surf, center, n=120):
    """Radius of the taut outline round a point as a function of direction (radians, 0 = forward, towards the left): where cloth hung from a belt begins."""
    P, _ = around(surf, center, UP, FWD, 0, n, 0, taut=True)
    R = np.hypot(*(P - np.asarray(center))[:, :2].T)
    return lambda a: float(np.interp(a, 2 * np.pi * np.arange(n) / n, R, period=2 * np.pi))


def wrap(name, surf, p0, p1, turns, width, offset=.002, thick=.0022, seed=0, ref=FWD, mats=(), steps=30, cross=0.0, slack=.0015):
    """Bandage: a helical strip that hugs the limb between p0 and p1."""
    rng = np.random.default_rng(seed)
    p0, p1 = np.asarray(p0), np.asarray(p1)
    axis = unit(p1 - p0)
    L = np.linalg.norm(p1 - p0)
    x = unit(ref - axis * np.dot(ref, axis))
    y = np.cross(axis, x)
    n = int(turns * steps)
    ph = rng.uniform(0, 6.28, 6)
    P, N = [], []
    for i in range(n + 1):
        t = i / n
        a = 2 * np.pi * turns * t + ph[0]
        d = x * math.cos(a) + y * math.sin(a)
        wob = .012 * math.sin(a * .5 + ph[1]) * width / .04 + cross * math.sin(a)
        c = p0 + axis * np.clip(L * t + wob * .35, 0, L)
        r = surf.ray(c, d, last=True)
        P.append(c + d * ((r or .05) + offset + slack * (1 + math.sin(a * 1.7 + ph[2])) + thick * .5 * (i % 2 == 0) * 0))
        N.append(d)
    P, N = np.array(P), np.array(N)
    P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
    return band(name, P, N, width, thick, segs=3, mats=mats)


def plate(name, surf, axis0, axis1, ref, corners, offset=.012, bulge=.006, res=(18, 14), thick=.006, bevel=.002, flare=0.0, last=True, pinch=0.0, mats=(), inner=True, shape=None, sub=1):
    """Machined shell: a quad patch in (height, angle) space projected onto the body and thickened.

    corners: four (t, degrees) pairs — bottom-left, bottom-right, top-right, top-left.
    shape(u, v) -> extra outward offset lets a plate carry ridges and steps.
    """
    a0, a1 = np.asarray(axis0, float), np.asarray(axis1, float)
    ax = unit(a1 - a0)
    x = unit(np.asarray(ref) - ax * np.dot(ref, ax))
    y = np.cross(ax, x)
    c = np.array(corners, float)
    nu, nv = res
    P = np.zeros((nu, nv, 3))
    for i, u in enumerate(np.linspace(0, 1, nu)):
        for j, v in enumerate(np.linspace(0, 1, nv)):
            bow = pinch * math.sin(math.pi * u)
            vv = v + (0.5 - v) * bow
            t, ang = (c[0] * (1 - u) * (1 - vv) + c[1] * u * (1 - vv) + c[2] * u * vv + c[3] * (1 - u) * vv)
            d = x * math.cos(math.radians(ang)) + y * math.sin(math.radians(ang))
            o = a0 + (a1 - a0) * t
            r = surf.ray(o, d, last=last)
            r = .08 if r is None else r
            k = offset + bulge * math.sin(math.pi * u) * math.sin(math.pi * v) + flare * v ** 3
            if shape:
                k += shape(u, v)
            P[i, j] = o + d * (r + k)
    # Fair the projected surface so muscle detail does not telegraph through metal
    for _ in range(6):
        Q = P.copy()
        Q[1:-1, 1:-1] = .5 * P[1:-1, 1:-1] + .125 * (P[2:, 1:-1] + P[:-2, 1:-1] + P[1:-1, 2:] + P[1:-1, :-2])
        P = Q
    o = grid(name, P, mats=mats)
    out = unit(P.reshape(-1, 3).mean(0) - (a0 + (a1 - a0) * c[:, 0].mean()))
    if np.mean([p.normal for p in o.data.polygons], 0).dot(out) < 0:
        o.data.flip_normals()
    return shell(o, thick, bevel, sub)


def shell(o, thick=.006, bevel=.002, sub=1, segments=2, angle=40, even=True):
    m = o.modifiers.new('Solid', 'SOLIDIFY')
    m.thickness, m.offset = thick, -1
    m.use_even_offset = even
    if bevel:
        b = o.modifiers.new('Bevel', 'BEVEL')
        b.width, b.segments = bevel, segments
        b.limit_method, b.angle_limit = 'ANGLE', math.radians(angle)
        b.harden_normals = False
    if sub:
        s = o.modifiers.new('Sub', 'SUBSURF')
        s.levels = s.render_levels = sub
    return bl.apply_modifiers(o)


def dome(name, fn, corners, offset=0.0, thick=.006, bevel=.0018, res=(16, 16), bulge=0.0, sub=1, shape=None, mats=()):
    """Plate on an analytic surface. fn(a, b) -> point; corners: four (a, b) pairs like plate()."""
    c = np.array(corners, float)
    nu, nv = res
    P, N = np.zeros((nu, nv, 3)), np.zeros((nu, nv, 3))
    e = .5
    for i, u in enumerate(np.linspace(0, 1, nu)):
        for j, v in enumerate(np.linspace(0, 1, nv)):
            a, b = c[0] * (1 - u) * (1 - v) + c[1] * u * (1 - v) + c[2] * u * v + c[3] * (1 - u) * v
            p = fn(a, b)
            n = unit(np.cross(fn(a + e, b) - fn(a - e, b), fn(a, b + e) - fn(a, b - e)))
            k = offset + bulge * math.sin(math.pi * u) * math.sin(math.pi * v) + (shape(u, v) if shape else 0)
            P[i, j], N[i, j] = p + n * k, n
    o = grid(name, P, mats=mats)
    if np.mean([q.normal.dot(Vector(N[nu // 2, nv // 2])) for q in o.data.polygons]) < 0:
        o.data.flip_normals()
    return shell(o, thick, bevel, sub) if thick else o
