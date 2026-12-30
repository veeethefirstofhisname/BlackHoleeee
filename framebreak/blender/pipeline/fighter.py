"""Assembles a fighter: anatomy + costume parts + chain bones -> skinned, baked, exported."""
import json
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

import bl
import garment as G
import human
import rig
from paths import MH, WORK, ASSETS, BLENDS
from rig import unit, UP, FWD, LEFT

SYS = MH / 'makehuman_system_assets_cc0'

# Face controls exported as morph targets: name -> weighted CC0 face units
FACE = {
    'blink_l': {'unit:eyeBlinkLeft': 1.0}, 'blink_r': {'unit:eyeBlinkRight': 1.0},
    'wide': {'unit:eyeWideLeft': 1.0, 'unit:eyeWideRight': 1.0},
    'squint': {'unit:eyeSquintLeft': 1.0, 'unit:eyeSquintRight': 1.0, 'unit:cheekSquintLeft': .7, 'unit:cheekSquintRight': .7},
    'brow_down': {'unit:browDownLeft': 1.0, 'unit:browDownRight': 1.0},
    'brow_up': {'unit:browInnerUp': 1.0, 'unit:browOuterUpLeft': .7, 'unit:browOuterUpRight': .7},
    'brow_worry': {'unit:browInnerUp': 1.2},
    'jaw': {'unit:jawOpen': 1.0},
    'shout': {'unit:jawOpen': .85, 'unit:mouthStretchLeft': .6, 'unit:mouthStretchRight': .6, 'unit:mouthLowerDownLeft': .8, 'unit:mouthLowerDownRight': .8, 'unit:mouthUpperUpLeft': .7, 'unit:mouthUpperUpRight': .7},
    'grit': {'unit:mouthStretchLeft': .8, 'unit:mouthStretchRight': .8, 'unit:mouthLowerDownLeft': .9, 'unit:mouthLowerDownRight': .9, 'unit:mouthUpperUpLeft': .6, 'unit:mouthUpperUpRight': .6},
    'sneer': {'unit:noseSneerLeft': 1.0, 'unit:noseSneerRight': 1.0, 'unit:mouthUpperUpLeft': .35},
    'smile': {'unit:mouthSmileLeft': .9, 'unit:mouthSmileRight': .75, 'unit:cheekSquintLeft': .4, 'unit:cheekSquintRight': .3},
    'frown': {'unit:mouthFrownLeft': 1.0, 'unit:mouthFrownRight': 1.0, 'unit:mouthShrugLower': .5},
    'press': {'unit:mouthPressLeft': .8, 'unit:mouthPressRight': .8, 'unit:mouthRollLower': .3},
    'blow': {'unit:mouthPucker': .7, 'unit:cheekPuff': .6},
}


class Chain:
    """A strip of simulated bones: rest joints, parent and runtime cloth settings."""

    def __init__(self, name, parent, joints, **cfg):
        self.name, self.parent, self.joints, self.cfg = name, parent, np.asarray(joints, float), cfg

    @property
    def bones(self):
        return [f'{self.name}_{i + 1}' for i in range(len(self.joints) - 1)]


class Fighter:
    def __init__(self, name, spec):
        self.name, self.spec = name, spec
        self.h = human.Human(spec)
        lift = spec.get('sole', 0.0)
        self.h.co[:, 2] += lift
        self.lift = lift
        _, uv, faces, fuv, groups = human.base()
        self.F = [f for f, g in zip(faces, groups) if g == 'body']
        self.FU = [f for f, g in zip(fuv, groups) if g == 'body']
        self.uv = uv
        self.co = self.h.co[:human.BODY_VERTS]
        self.surf = rig.Surface(self.co, self.F)
        self.sk = rig.core(self.h)
        self.dom = np.array(self.sk.order)[rig.body_weights(self.sk)[:human.BODY_VERTS].argmax(1)]
        torso = ('pelvis', 'spine_1', 'spine_2', 'chest', 'neck', 'clavicle')
        self.torso = self.region(*torso, 'thigh')
        self.trunk = self.region(*torso, 'thigh', 'upperarm_twist')
        self.limb = {}
        for k in 'lr':
            fingers = [f'{n}_{i}_{k}' for n in rig.FINGERS for i in (1, 2, 3)]
            self.limb['arm_' + k] = self.region(f'upperarm_{k}', f'upperarm_twist_{k}', f'lowerarm_{k}', f'lowerarm_twist_{k}', f'hand_{k}')
            self.limb['hand_' + k] = self.region(f'hand_{k}', f'lowerarm_twist_{k}', *[q for q in fingers if q.endswith('1_' + k) and 'thumb' not in q])
            self.limb['leg_' + k] = self.region(f'thigh_{k}', f'thigh_twist_{k}', f'calf_{k}', f'foot_{k}', f'ball_{k}')
        self.headsurf = self.region('head', 'neck')
        self.parts, self.chains, self.sockets = [], [], {}

    def region(self, *bones):
        """Surface of the faces dominated by these bones (prefix match), so rays never hit another limb."""
        ok = np.array([any(d == b or (b in ('thigh', 'clavicle', 'upperarm_twist') and d.startswith(b)) for b in bones) for d in self.dom])
        return rig.Surface(self.co, [f for f in self.F if ok[f].sum() >= 2])

    # -- skeleton ---------------------------------------------------------
    def chain(self, name, parent, joints, **cfg):
        ref = cfg.pop('ref', None)
        c = Chain(name, parent, joints, **cfg)
        j = c.joints
        if ref is None:
            ref = unit(j.mean(0) * [1, 1, 0] - self.sk['pelvis']['head'] * [1, 1, 0])
        p = parent
        for i, b in enumerate(c.bones):
            self.sk.add(b, p, j[i], j[i + 1], ref)
            p = b
        self.chains.append(c)
        return c

    def socket(self, name, parent, head, y, z, length=.1):
        self.sk.add(name, parent, head, np.asarray(head) + unit(y) * length, z)
        self.sockets[name] = parent
        return name

    def finish_rig(self):
        self.W = rig.body_weights(self.sk)
        self.surf.W = self.W[:human.BODY_VERTS]
        self.arm = rig.armature(self.sk, self.name.title() + ' rig')
        return self.arm

    # -- weights ----------------------------------------------------------
    def w_body(self, co, faces=None, steps=10, rate=.5):
        W = self.surf.weights(co)
        return rig.smooth(W, faces, steps, rate) if faces is not None and steps else W

    def w_rigid(self, n, bone):
        W = np.zeros((n, len(self.sk.order)))
        W[:, self.sk.index(bone)] = 1
        return W

    def w_chain(self, u, v, chains, us, parent=None, closed=None, hold=.0):
        """Bilinear weights over a fan of chains. u: position across the fan, v: 0 (root) .. 1 (hem)."""
        n = len(u)
        parent = parent if parent is not None else self.w_rigid(n, chains[0].parent)
        us = np.asarray(us, float)
        W = np.zeros((n, len(self.sk.order)))
        if len(chains) == 1:
            pairs = [(np.zeros(n, int), np.ones(n))]
        else:
            if closed:
                order = np.argsort(us)
                s = us[order]
                k = np.searchsorted(s, u, 'right') - 1
                a, b = order[k % len(s)], order[(k + 1) % len(s)]
                gap = (s[(k + 1) % len(s)] - s[k % len(s)]) % closed
                f = ((u - s[k % len(s)]) % closed) / np.where(gap == 0, 1, gap)
            else:
                uu = np.clip(u, us.min(), us.max())
                order = np.argsort(us)
                s = us[order]
                k = np.clip(np.searchsorted(s, uu, 'right') - 1, 0, len(s) - 2)
                a, b = order[k], order[k + 1]
                f = (uu - s[k]) / (s[k + 1] - s[k])
            f = f * f * (3 - 2 * f)
            pairs = [(a, 1 - f), (b, f)]
        for ci, cw in pairs:
            for j, c in enumerate(chains):
                m = ci == j
                if not m.any():
                    continue
                nb = len(c.bones)
                idx = [self.sk.index(b) for b in c.bones]
                # segment centres along v; before the first centre blend to the parent weights
                t = np.clip((v[m] - hold) / max(1 - hold, 1e-6), 0, 1) * nb - .5
                i0 = np.floor(t).astype(int)
                fr = t - i0
                rows = np.nonzero(m)[0]
                w = cw[m]
                for ii, ww in ((i0, 1 - fr), (i0 + 1, fr)):
                    inner = ii >= 0
                    jj = np.clip(ii, 0, nb - 1)
                    np.add.at(W, (rows[inner], np.array(idx)[jj[inner]]), (w * ww)[inner])
                    out = ~inner
                    if out.any():
                        W[rows[out]] += parent[rows[out]] * (w * ww)[out][:, None]
        return W

    # -- parts ------------------------------------------------------------
    def add(self, obj, group, W, detail='none', morph=None, node=None, named=None):
        """node: export as its own detachable object. named: morph(name) -> offsets, for faces that are not skin."""
        self.parts.append(dict(obj=obj, group=group, W=W, detail=detail, morph=morph or named, named=bool(named), node=node))
        return obj

    def face_delta(self, name):
        return self.h.delta(FACE[name])

    def attach(self, pts):
        """Surface binding for things that ride the skin (brows, beard): returns a delta sampler."""
        loc, _, idx, _ = self.surf.nearest(pts)
        b = self.surf.bary(loc, idx)
        t = self.surf.tris[idx]
        return lambda d: sum(d[t[:, i]] * b[:, i:i + 1] for i in range(3))

    def bind_all(self):
        for p in self.parts:
            o = p['obj']
            W = p['W']
            if isinstance(W, str):
                W = self.w_rigid(len(o.data.vertices), W)
            assert len(W) == len(o.data.vertices), (o.name, len(W), len(o.data.vertices))
            if p['morph']:
                o.shape_key_add(name='Basis')
                co = bl.coords(o)
                for k in FACE:
                    s = o.shape_key_add(name=k)
                    s.value = 0.0
                    s.data.foreach_set('co', (co + (p['morph'](k) if p['named'] else p['morph'](self.face_delta(k)))).astype(np.float32).ravel())
            rig.bind(o, W, self.sk, self.arm)

    # -- anatomy ----------------------------------------------------------
    def skin(self, keep, mats):
        """Visible skin: keep(face centre, dominant bone) -> bool."""
        dom = np.array(self.sk.order)[self.W[:human.BODY_VERTS].argmax(1)]
        F, FU = [], []
        for f, u in zip(self.F, self.FU):
            if keep(self.co[f].mean(0), dom[f[0]]):
                F.append(f), FU.append(u)
        used = np.unique(np.concatenate([np.array(f) for f in F]))
        lut = np.full(human.BODY_VERTS, -1)
        lut[used] = np.arange(len(used))
        full = bl.mesh('tmp', self.co, self.F)
        nor = bl.normals(full)[used]
        bpy.data.objects.remove(full)
        o = bl.mesh(f'{self.name}_skin', self.co[used], [lut[f].tolist() for f in F], self.uv, FU, mats)
        o.data.normals_split_custom_set_from_vertices(nor.tolist())
        self.add(o, 'skin', self.W[used], 'skin', lambda d: d[used])
        return o

    def eyes(self, mats, scale=1.0):
        """Purpose-built eyeballs: sclera, recessed iris plane and corneal bulge share one mesh."""
        out = []
        P, *_ = self.h.fit(SYS / 'eyes/high-poly/high-poly.mhclo')
        P = P + [0, 0, self.lift]
        for k, S in (('l', 1), ('r', -1)):
            Q = P[P[:, 0] * S > 0]
            c = (Q.max(0) + Q.min(0)) / 2
            r = (Q[:, 0].max() - Q[:, 0].min()) / 2 * scale
            c = np.array([c[0], self.h.joint(f'{k}-eye')[1] + .0004, c[2]])
            a = np.concatenate([np.linspace(0, .56, 9), np.linspace(.62, 1.9, 12)])
            ir = .52
            prof = [(r * math.sin(t), -r * (math.cos(t) + (.10 * (1 - (t / ir) ** 2) if t < ir else 0))) for t in a]
            seg = 28
            ang = np.linspace(0, 2 * np.pi, seg, endpoint=False)
            G3 = np.array([[(p[0] * math.cos(q), p[1], p[0] * math.sin(q)) for q in ang] for p in prof]) + c
            uvw = np.array([[(.5 + .5 * t / 1.9 * math.cos(q), .5 + .5 * t / 1.9 * math.sin(q)) for q in ang] for t in a])
            F, FU = [], []
            for i in range(len(a) - 1):
                for j in range(seg):
                    q = [i * seg + j, (i + 1) * seg + j, (i + 1) * seg + (j + 1) % seg, i * seg + (j + 1) % seg]
                    F.append(q), FU.append(q)
            o = bl.mesh(f'{self.name}_eye_{k}', G3.reshape(-1, 3), F, uvw.reshape(-1, 2), FU, mats)
            G.fix_normals(o)
            self.sk[f'eye_{k}']['head'] = c
            self.add(o, 'eye', f'eye_{k}', 'eye')
            out.append(o)
        self.eye_radius = r
        return out

    def proxy(self, path, group, mats, name, W=None, detail='none'):
        P, vt, f, ft, rows = self.h.fit(path)
        P = P + [0, 0, self.lift]
        o = bl.mesh(f'{self.name}_{name}', P, f, vt, ft, mats)
        self.add(o, group, W or 'head', detail, lambda d: human.proxy_delta(rows, d))
        return o


def param_uv(o):
    return o
