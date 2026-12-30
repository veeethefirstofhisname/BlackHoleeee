"""Shared FRAMEBREAK skeleton: bone map, rest frames, skin weights, armature.

Conventions (all fighters):
  * metres, Blender axes, character faces -Y, its left side is +X.
  * local +Y runs along the bone, local +X is the hinge, so a positive X
    rotation is always flexion (bend forward, close the fist, bend the knee).
"""
import json

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from scipy import sparse

import human
from paths import MPFB

FINGERS = ['thumb', 'index', 'middle', 'ring', 'pinky']
UP, FWD, LEFT = np.array([0, 0, 1.]), np.array([0, -1., 0]), np.array([1., 0, 0])


def unit(v):
    v = np.asarray(v, float)
    return v / max(np.linalg.norm(v), 1e-12)


def frame(y, z):
    """Rotation matrix (columns x,y,z) with exact y and z as close as possible."""
    y = unit(y)
    x = unit(np.cross(y, z))
    return np.stack([x, y, np.cross(x, y)], axis=1)


class Skeleton:
    """Ordered bones: name -> dict(parent, head, tail, rot)"""

    def __init__(self):
        self.order, self.b = [], {}

    def add(self, name, parent, head, tail, z):
        head, tail = np.asarray(head, float), np.asarray(tail, float)
        self.order.append(name)
        self.b[name] = dict(parent=parent, head=head, tail=tail, rot=frame(tail - head, z), length=float(np.linalg.norm(tail - head)))
        return self

    def __getitem__(self, k):
        return self.b[k]

    def index(self, k):
        return self.order.index(k)

    def json(self):
        return {'order': self.order, 'bones': {k: dict(parent=v['parent'], head=v['head'].round(6).tolist(), tail=v['tail'].round(6).tolist(), rot=v['rot'].round(7).tolist(), length=v['length']) for k, v in self.b.items()}}


def core(h):
    """The body bones every fighter shares (62)."""
    J = h.joint
    s = Skeleton()
    hipL, hipR = J('l-upper-leg'), J('r-upper-leg')
    pel = (hipL + hipR) / 2
    sp4, sp2, neck, head = J('spine-4'), J('spine-2'), J('neck'), J('head')
    pel = np.array([0, (pel[1] + sp4[1]) / 2, pel[2]])
    s.add('root', None, (0, 0, 0), (0, 0, .2), FWD)
    s.add('pelvis', 'root', pel, sp4, FWD)
    sp1 = J('spine-1')
    s.add('spine_1', 'pelvis', sp4, sp2, FWD)
    s.add('spine_2', 'spine_1', sp2, sp1, FWD)
    s.add('chest', 'spine_2', sp1, neck, FWD)
    s.add('neck', 'chest', neck, head, FWD)
    s.add('head', 'neck', head, head + UP * .2, FWD)
    for k, S in (('l', 1), ('r', -1)):
        e = J(f'{k}-eye')
        s.add(f'eye_{k}', 'head', e, e + FWD * .03, UP)
        cl, sh, el, wr = J(f'{k}-clavicle'), J(f'{k}-shoulder'), J(f'{k}-elbow'), J(f'{k}-hand')
        s.add(f'clavicle_{k}', 'chest', cl, sh, FWD)
        # Elbow hinge: forearm folds toward the front of the arm
        arm, fore = unit(el - sh), unit(wr - el)
        flex = unit(fore - arm * fore.dot(arm))
        if flex.dot(FWD) < .2:
            flex = unit(FWD - arm * FWD.dot(arm))
        s.add(f'upperarm_{k}', f'clavicle_{k}', sh, el, flex)
        s.add(f'upperarm_twist_{k}', f'upperarm_{k}', sh, (sh + el) / 2, flex)
        s.add(f'lowerarm_{k}', f'upperarm_{k}', el, wr, flex)
        s.add(f'lowerarm_twist_{k}', f'lowerarm_{k}', (el + wr) / 2, wr, flex)
        # Palm normal from the knuckle line
        mid1, idx1, pin1 = (J(f'{k}-finger-{i}-1') for i in (3, 2, 5))
        palm = unit(np.cross(idx1 - pin1, mid1 - wr)) * S
        if palm.dot(np.array([-S * .6, 0, -.6]) + FWD * .2) < 0:
            palm = -palm
        s.add(f'hand_{k}', f'lowerarm_{k}', wr, mid1, palm)
        for n, name in enumerate(FINGERS, 1):
            p = [J(f'{k}-finger-{n}-{i}') for i in (1, 2, 3, 4)]
            z = palm if n > 1 else unit(np.cross(unit(p[3] - p[0]), np.cross(palm, unit(p[3] - p[0]))) + unit(pin1 - p[1]) * 1.2)
            for i in range(3):
                s.add(f'{name}_{i + 1}_{k}', f'hand_{k}' if i == 0 else f'{name}_{i}_{k}', p[i], p[i + 1], z)
        hip, kn, an = J(f'{k}-upper-leg'), J(f'{k}-knee'), J(f'{k}-ankle')
        ball, toe = J(f'{k}-foot-1'), J(f'{k}-toe-2-4')
        s.add(f'thigh_{k}', 'pelvis', hip, kn, FWD)
        s.add(f'thigh_twist_{k}', f'thigh_{k}', hip, (hip + kn) / 2, FWD)
        s.add(f'calf_{k}', f'thigh_{k}', kn, an, -FWD)
        ball = np.array([ball[0], ball[1], ball[2] * .5 + .012])
        s.add(f'foot_{k}', f'calf_{k}', an, ball, UP)
        s.add(f'ball_{k}', f'foot_{k}', ball, np.array([toe[0], toe[1], ball[2]]), UP)
    return s


def _map(name):
    b, _, side = name.partition('.')
    k = side.lower()
    if b in ('root', 'pelvis') or b == 'spine05':
        return 'pelvis'
    if b in ('spine04', 'spine03'):
        return 'spine_1'
    if b == 'spine02':
        return 'spine_2'
    if b in ('spine01', 'breast'):
        return 'chest'
    if b.startswith('neck'):
        return 'neck'
    if b in ('clavicle', 'shoulder01'):
        return f'clavicle_{k}'
    table = {'upperarm01': 'upperarm_twist', 'upperarm02': 'upperarm', 'lowerarm01': 'lowerarm', 'lowerarm02': 'lowerarm_twist', 'wrist': 'hand',
             'upperleg01': 'thigh_twist', 'upperleg02': 'thigh', 'lowerleg01': 'calf', 'lowerleg02': 'calf', 'foot': 'foot'}
    if b in table:
        return f'{table[b]}_{k}'
    if b.startswith('metacarpal'):
        return f'hand_{k}'
    if b.startswith('finger'):
        f, i = b[6:].split('-')
        return f'{FINGERS[int(f) - 1]}_{i}_{k}'
    if b.startswith('toe'):
        return f'ball_{k}'
    return 'head'


def body_weights(sk):
    """Dense [19158 x bones] weights condensed from the CC0 anatomical weights."""
    d = json.load(open(MPFB / 'rigs' / 'standard' / 'weights.default.json'))
    d = d.get('weights', d)
    W = np.zeros((19158, len(sk.order)))
    for name, rows in d.items():
        if not rows:
            continue
        a = np.array(rows)
        W[a[:, 0].astype(int), sk.index(_map(name))] += a[:, 1]
    # Lower spine shares the hip crease with the pelvis for a softer bend
    t = W.sum(1, keepdims=True)
    W = np.where(t > 0, W / np.maximum(t, 1e-9), W)
    return W


class Surface:
    """Body surface queries: nearest point, inside test, attribute transfer, ray casts."""

    def __init__(self, co, faces, W=None):
        self.co = np.asarray(co)
        self.tris = np.array([t for f in faces for t in ([f[0], f[1], f[2]], [f[0], f[2], f[3]]) if len(f) == 4] + [f for f in faces if len(f) == 3])
        self.tree = BVHTree.FromPolygons([Vector(c) for c in self.co], [tuple(t) for t in self.tris], epsilon=0.0)
        self.W = W

    def nearest(self, pts):
        loc, nor, idx, dist = [], [], [], []
        for p in np.asarray(pts):
            l, n, i, d = self.tree.find_nearest(Vector(p))
            loc.append(l), nor.append(n), idx.append(i), dist.append(d)
        loc, nor = np.array(loc), np.array(nor)
        sign = np.sign(((np.asarray(pts) - loc) * nor).sum(1))
        return loc, nor, np.array(idx), np.array(dist) * np.where(sign == 0, 1, sign)

    def bary(self, loc, idx):
        a, b, c = (self.co[self.tris[idx][:, i]] for i in range(3))
        v0, v1, v2 = b - a, c - a, loc - a
        d00, d01, d11 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1)
        d20, d21 = (v2 * v0).sum(1), (v2 * v1).sum(1)
        den = np.maximum(d00 * d11 - d01 * d01, 1e-18)
        v = (d11 * d20 - d01 * d21) / den
        w = (d00 * d21 - d01 * d20) / den
        return np.clip(np.stack([1 - v - w, v, w], 1), 0, 1)

    def weights(self, pts, W=None):
        W = self.W if W is None else W
        loc, _, idx, _ = self.nearest(pts)
        b = self.bary(loc, idx)
        t = self.tris[idx]
        out = sum(W[t[:, i]] * b[:, i:i + 1] for i in range(3))
        return out / np.maximum(out.sum(1, keepdims=True), 1e-9)

    def ray(self, o, d, far=2.0, last=False):
        """Distance along d to the surface; last=True keeps the outermost hit."""
        o, d = Vector(o), Vector(d).normalized()
        hit, dist, start = None, 0.0, o
        while True:
            l, n, i, t = self.tree.ray_cast(start, d, far - dist)
            if l is None:
                return hit
            dist = (l - o).length
            hit = dist
            if not last:
                return hit
            start = l + d * 1e-4


def adjacency(n, faces):
    r, c = [], []
    for f in faces:
        for a, b in zip(f, list(f[1:]) + [f[0]]):
            r += [a, b]
            c += [b, a]
    A = sparse.coo_matrix((np.ones(len(r)), (r, c)), shape=(n, n)).tocsr()
    A.data[:] = 1
    d = np.maximum(np.asarray(A.sum(1)).ravel(), 1)
    return sparse.diags(1 / d) @ A


def smooth(values, faces, steps=8, rate=.5, mask=None):
    """Laplacian smoothing of any per-vertex attribute (weights, positions)."""
    A = adjacency(len(values), faces)
    v = np.array(values, float)
    k = rate if mask is None else rate * np.asarray(mask).reshape(-1, *([1] * (v.ndim - 1)))
    for _ in range(steps):
        v = v + k * (A @ v - v)
    return v


def limit(W, n=4):
    W = np.array(W)
    if W.shape[1] > n:
        cut = np.partition(W, -n, axis=1)[:, -n][:, None]
        W[W < cut] = 0
    W[W < .004] = 0
    return W / np.maximum(W.sum(1, keepdims=True), 1e-9)


def bind(obj, W, sk, arm):
    W = limit(W)
    obj.vertex_groups.clear()
    for j in np.nonzero(W.max(0) > 0)[0]:
        g = obj.vertex_groups.new(name=sk.order[j])
        idx = np.nonzero(W[:, j])[0]
        for i, w in zip(idx.tolist(), W[idx, j].tolist()):
            g.add((i,), w, 'REPLACE')
    m = obj.modifiers.new('Armature', 'ARMATURE')
    m.object = arm
    obj.parent = arm
    return obj


def armature(sk, name='Rig'):
    data = bpy.data.armatures.new(name)
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode='EDIT')
    for n in sk.order:
        b = sk[n]
        e = data.edit_bones.new(n)
        e.head, e.tail = b['head'], b['tail']
        if b['parent']:
            e.parent = data.edit_bones[b['parent']]
        e.align_roll(Vector(b['rot'][:, 2]))
        e.use_deform = n != 'root'
    bpy.ops.object.mode_set(mode='OBJECT')
    data.display_type = 'OCTAHEDRAL'
    for n in sk.order:                          # verify Blender agrees with our rest frames
        m = np.array(data.bones[n].matrix_local.to_3x3())
        assert np.abs(m - sk[n]['rot']).max() < 2e-3, (n, m, sk[n]['rot'])
    for pb in obj.pose.bones:
        pb.rotation_mode = 'QUATERNION'
    return obj
