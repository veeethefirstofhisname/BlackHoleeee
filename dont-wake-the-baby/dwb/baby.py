"""The baby: head, hair, body, hands, rig and performance."""
import os
from math import pi, tau

import bpy
import numpy as np

from . import babybody as B
from . import babyhead as H
from . import bl, cache, geo, sdf
from .geo import A, M, join, lerp, ramp, unit
from .paint import fbm, save

HS = 1.22   # head units to scene units


def iris_texture():
    p = os.path.join(bl.TEX, 'iris.png')
    w, h = 1536, 384
    rng = np.random.default_rng(3)
    u = np.arange(w) / w
    v = np.arange(h) / h                      # 0 at the limbus, 1 at the pupil
    fib = np.zeros((h, w))
    for f, a in ((38, .5), (83, .35), (170, .25), (340, .18)):
        ph = rng.random(f) * 1.
        warp = u[None] + .004 * np.sin(v[:, None] * 5 + u[None] * tau * 9) + .0025 * np.sin(v[:, None] * 13 + u[None] * tau * 23)
        k = (warp * f) % f
        i = k.astype(int) % f
        t = geo.smooth01(k - np.floor(k))
        fib += a * (ph[i] * (1 - t) + ph[(i + 1) % f] * t)
    fib = (fib - fib.min()) / np.ptp(fib)
    r = 1 - v[:, None]                       # 1 limbus, 0 pupil
    deep, mid, light, gold = (bl.srgb(c) for c in ('#0d3a5c', '#2f86ad', '#a8e2e8', '#d9a441'))
    c = lerp(mid, light, (fib ** 1.6)[..., None])
    c = lerp(c, gold, (np.exp(-((r - .10) / .16) ** 2) * (.45 + .5 * fib))[..., None])
    c = lerp(c, deep, (ramp(r, .62, 1.0) * .85)[..., None])
    c = c * (1 - .85 * ramp(r, .86, 1.0))[..., None]
    c = c * (.55 + .45 * ramp(r, 0, .07))[..., None]
    srgb = np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055)
    return save(srgb * 255, p)


def define_materials():
    D = bl.define
    s = bl.srgb
    D('baby_skin', attr='skin', rough=.46, spec=.38, sss=.32, sss_radius=(1., .30, .16), sss_scale=.085 * HS, sheen=.10,
      sheen_rough=.5, coat=.04, coat_rough=.35, bump=(46, .10, .012))
    D('eye_white', color=s('#f3ebe4'), rough=.25, coat=1., coat_rough=.02, sss=.1, sss_radius=(1, .4, .3), sss_scale=.03)
    D('iris', tex=iris_texture(), rough=.45, spec=.2)
    D('pupil', color=(.0015, .0015, .002), rough=.5, spec=0.)
    D('lash', color=(.020, .011, .007), rough=.45)
    D('brow', color=(.260, .125, .058), rough=.7)
    D('mouth', color=(.150, .010, .012), rough=.40)
    D('gum', color=(.640, .150, .145), rough=.22, coat=.8, sss=.2, sss_scale=.04)
    D('tooth', color=s('#fbf6ea'), rough=.16, coat=.8)
    D('tongue', color=(.640, .130, .125), rough=.32, coat=.6, coat_rough=.15, sss=.2, sss_scale=.05)
    D('nail', color=(.930, .560, .470), rough=.22, coat=.5)
    D('button', color=s('#ffb52e'), rough=.25, coat=.8)
    D('pajama_trim', color=s('#ff7a55'), rough=.85, sheen=.45, spec=.25, bump=(70, .25, .015))

    def pajama(n, out):
        # knitted stripes: bands follow V along the body or sleeve, with a fine rib and stitch relief
        uv = n.add('ShaderNodeSeparateXYZ', {'Vector': n.add('ShaderNodeTexCoord').outputs['UV']})
        u, v = uv.outputs[0], uv.outputs[1]
        w = n.noise(n.add('ShaderNodeTexCoord').outputs['Object'], 2.2, 1.)
        vv = n.math('MULTIPLY_ADD', w, .030, v)
        k = n.math('PINGPONG', vv, .125)
        band = n.math('SMOOTH_MIN', n.math('MULTIPLY', n.math('SUBTRACT', k, .058), 90.), 1., .1, clamp=True)
        col = n.mix(band, bl.srgb('#fff3dc'), bl.srgb('#1ea79c'))
        rib = n.math('ABSOLUTE', n.math('SINE', n.math('MULTIPLY', u, 150.)))
        st = n.math('ABSOLUTE', n.math('SINE', n.math('MULTIPLY_ADD', v, 190., n.math('MULTIPLY', rib, 1.1))))
        h = n.math('MULTIPLY_ADD', rib, .6, n.math('MULTIPLY', st, .4))
        col = n.mix(n.math('MULTIPLY', n.math('SUBTRACT', 1., h), .28), col, n.mix(1., col, (.62, .55, .60), 'MULTIPLY'))
        b = n.add('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .86, 'Specular IOR Level': .22, 'Sheen Weight': .5,
                                               'Sheen Roughness': .45, 'Normal': n.bump(h, .35, .012)})
        n.t.links.new(b.outputs[0], out.inputs[0])
    D('pajama', custom=pajama)

    def cornea(n, out):
        f = n.add('ShaderNodeFresnel', {'IOR': 1.42})
        t = n.add('ShaderNodeBsdfTransparent')
        g = n.add('ShaderNodeBsdfAnisotropic', {'Color': (1, 1, 1), 'Roughness': .015})
        mx = n.add('ShaderNodeMixShader')
        n.set(mx.inputs[0], f)
        n.t.links.new(t.outputs[0], mx.inputs[1])
        n.t.links.new(g.outputs[0], mx.inputs[2])
        n.t.links.new(mx.outputs[0], out.inputs[0])
    D('cornea', custom=cornea)

    def water(track):
        def f(n, out):
            # clear film over the skin: dark at the rim, mirror-bright highlights, a warm caustic away from the sun
            face = n.add('ShaderNodeLayerWeight', {'Blend': .5}).outputs['Facing']
            t = n.add('ShaderNodeBsdfTransparent', {'Color': n.mix(n.math('POWER', face, 1.7), (.96, .95, .95), (.50, .34, .30))})
            g = n.add('ShaderNodeBsdfAnisotropic', {'Color': (1, 1, 1), 'Roughness': .045 if track else .025})
            mx = n.add('ShaderNodeMixShader')
            n.set(mx.inputs[0], n.math('MULTIPLY', n.add('ShaderNodeFresnel', {'IOR': 1.45}), 1.5, clamp=True))
            n.t.links.new(t.outputs[0], mx.inputs[1])
            n.t.links.new(g.outputs[0], mx.inputs[2])
            if track:      # only where the bead has been
                v = n.add('ShaderNodeSeparateXYZ', {'Vector': n.add('ShaderNodeTexCoord').outputs['UV']}).outputs[0]
                grow = n.add('ShaderNodeAttribute', attribute_type='OBJECT', attribute_name='grow').outputs['Fac']
                m2 = n.add('ShaderNodeMixShader')
                n.set(m2.inputs[0], n.math('MULTIPLY', n.math('SUBTRACT', grow, v), 30., clamp=True))
                n.t.links.new(n.add('ShaderNodeBsdfTransparent').outputs[0], m2.inputs[1])
                n.t.links.new(mx.outputs[0], m2.inputs[2])
                n.t.links.new(m2.outputs[0], out.inputs[0])
                return
            d = n.add('ShaderNodeVectorMath', operation='DOT_PRODUCT')
            n.set(d.inputs[0], n.add('ShaderNodeTexCoord').outputs['Normal'])
            d.inputs[1].default_value = (.45, -.72, .53)
            k = n.math('POWER', n.math('MULTIPLY_ADD', d.outputs['Value'], 2.4, -1.35, clamp=True), 1.6)
            e = n.add('ShaderNodeEmission', {'Color': (1., .66, .46), 'Strength': n.math('MULTIPLY', k, .55)})
            ad = n.add('ShaderNodeAddShader')
            n.t.links.new(mx.outputs[0], ad.inputs[0])
            n.t.links.new(e.outputs[0], ad.inputs[1])
            n.t.links.new(ad.outputs[0], out.inputs[0])
        return f
    D('tear', custom=water(False))
    D('tear_track', custom=water(True))

    def hair(n, out):
        at = n.add('ShaderNodeAttribute', attribute_name='tone')
        col = n.ramp(at.outputs['Fac'], [(.15, (.210, .092, .036)), (.5, (.400, .200, .084)), (.9, (.640, .390, .180))])
        b = n.add('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .42, 'Specular IOR Level': .55, 'Sheen Weight': .25})
        n.t.links.new(b.outputs[0], out.inputs[0])
    D('baby_hair', custom=hair)


def hair_object(coll, parent, name='baby_hair'):
    P, R, tone = _hair_cached()
    n, seg = R.shape
    cu = bpy.data.hair_curves.new(name)
    cu.add_curves([seg] * n)
    cu.attributes['position'].data.foreach_set('vector', P.astype(np.float32).ravel())
    ra = cu.attributes.get('radius') or cu.attributes.new('radius', 'FLOAT', 'POINT')
    ra.data.foreach_set('value', (R * HS).astype(np.float32).ravel())
    cu.attributes.new('tone', 'FLOAT', 'CURVE').data.foreach_set('value', tone.astype(np.float32))
    cu.materials.append(bl.material('baby_hair'))
    o = bpy.data.objects.new(name, cu)
    coll.objects.link(o)
    o.parent = parent
    return o


def _hair_cached():
    d = cache.mesh('baby_hair', [H.hair, H.head_sdf], lambda: dict(zip(('P', 'R', 't'), H.hair())))
    return d['P'], d['R'], d['t']


def head_parts():
    """All head meshes with their shape keys as arrays."""
    def make():
        h = H.Head()
        out = {'skin': h.mesh()}
        for k, v in H.KEYS.items():
            out['skin:' + k] = h.pose(**v)
        sp = H.lash_specs()
        L = H.lashes((0, 0), sp)
        out['lash'] = L
        lw = H.jaw_field(L.v)
        for k, v in H.KEYS.items():
            o = (v.get('openL', 0), v.get('openR', 0))
            q = H.lashes(o, sp).v if any(o) else L.v
            out['lash:' + k] = H.deform(q, L.v, lw * 0, v)
        B = H.brows()
        out['brow'] = B
        for k, v in H.KEYS.items():
            out['brow:' + k] = H.deform(B.v, B.v, np.zeros(len(B.v)), v)
        I = H.mouth_inside()
        out['mouth'] = I
        for k, v in H.KEYS.items():
            out['mouth:' + k] = H.deform(I.v, I.v, I.attr['jaw'], v)
        out['ear'] = H.ear()
        out['eye'] = H.eyeball()
        return out
    return cache.mesh('baby_head', [H, sdf], make)


def body_parts():
    return cache.mesh('baby_body', [B, sdf], lambda: dict(torso=B.torso(), sleeve=B.sleeve(), neck=B.neck(), hand=B.hand(), nails=B.nails()))


def make_rig(coll, name='baby_rig'):
    """Blender armature with one bone per joint."""
    arm = bpy.data.armatures.new(name)
    o = bpy.data.objects.new(name, arm)
    coll.objects.link(o)
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for k, (p, h, t) in B.JOINTS.items():
        e = arm.edit_bones.new(k)
        e.head, e.tail = h, t
        e.use_connect = False
        if p:
            e.parent = arm.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT')
    arm.display_type = 'STICK'
    o.select_set(False)
    return o


def skin(o, rig, w):
    for k, a in w.items():
        idx = np.nonzero(a > .002)[0]
        if not len(idx):
            continue
        g = o.vertex_groups.new(name=k)
        q = np.round(a[idx], 2)
        for val in np.unique(q):
            g.add(idx[q == val].tolist(), float(val), 'REPLACE')
    md = o.modifiers.new('Armature', 'ARMATURE')
    md.object = rig
    md.use_deform_preserve_volume = True


class Baby:
    """Rigged character. The armature object sits at the origin; the pelvis bone carries world placement."""

    def __init__(self, coll):
        define_materials()
        self.rig = make_rig(coll)
        self.restinv = {b.name: np.linalg.inv(np.array(b.matrix_local)) for b in self.rig.data.bones}
        self.rest = {b.name: np.array(b.matrix_local) for b in self.rig.data.bones}
        self.meshes = []
        p = body_parts()

        def add(m, name, w, mirror=False):
            if mirror:
                m = m.scale(-1, 1, 1)
                w = {k.replace('.L', '.R'): v for k, v in w.items()}
            o = bl.obj(m, name, coll, sharp=50, parent=self.rig)
            skin(o, self.rig, w)
            self.meshes.append(o)
        add(p['torso'], 'baby_torso', B.weights('torso', p['torso'].v))
        add(p['neck'], 'baby_neck', B.weights('neck', p['neck'].v))
        wrist = B.SHOULDER + (B.UP + B.FO, 0, 0)
        hw, nw = B.weights('hand', p['hand'].v), B.nail_weights(p['nails'])
        for mir, t in ((False, 'L'), (True, 'R')):
            add(p['sleeve'], f'baby_sleeve_{t}', B.weights('sleeve', p['sleeve'].v), mir)
            add(p['hand'].at(*wrist), f'baby_hand_{t}', hw, mir)
            add(p['nails'].at(*wrist), f'baby_nails_{t}', nw, mir)
        self.throat = [o for o in self.meshes if o.name in ('baby_neck', 'baby_torso')]
        for o in self.throat:
            open_throat(o)
        # the head hangs off its bone
        self.head = bl.empty('baby_head', coll)
        self.head.parent = self.rig
        self.head.parent_type = 'BONE'
        self.head.parent_bone = 'head'
        h = head_parts()
        self.keyed = []
        for part in ('skin', 'lash', 'brow', 'mouth'):
            m = h[part]
            o = bl.obj(m, f'baby_{part}', coll, parent=self.head)
            bl.shape_keys(o, m.v, {k: h[f'{part}:{k}'] for k in H.KEYS if np.abs(h[f'{part}:{k}'] - m.v).max() > 1e-5})
            self.keyed.append(o)
        for s in (1, -1):
            bl.obj(h['ear'] if s > 0 else h['ear'].scale(-1, 1, 1), f'baby_ear_{"L" if s > 0 else "R"}', coll, parent=self.head)
        self.eyes = [bl.obj(h['eye'], f'baby_eye_{t}', coll, parent=self.head, loc=H.EYE * (s, 1, 1)) for s, t in ((1, 'L'), (-1, 'R'))]
        self.hair = hair_object(coll, self.head)
        bone = self.rig.data.bones['head']
        want = np.eye(4) * HS
        want[3, 3] = 1
        want[:3, 3] = B.HEADC
        tip = np.array(bone.matrix_local) @ np.array([[1, 0, 0, 0], [0, 1, 0, bone.length], [0, 0, 1, 0], [0, 0, 0, 1]], float)
        bl.set_mtx(self.head, np.linalg.inv(tip) @ want)

    # -- posing

    def bone_basis(self, W):
        """Pose-bone (location, 3x3 rotation) for world matrices from babybody.fk."""
        out = {}
        for k in B.ORDER:
            p = B.JOINTS[k][0]
            canon = np.eye(4)
            canon[:3, 3] = B.REST[k]
            want = W[k] @ np.linalg.inv(canon) @ self.rest[k]
            if p:
                cp = np.eye(4)
                cp[:3, 3] = B.REST[p]
                par = W[p] @ np.linalg.inv(cp) @ self.rest[p]
                loc = np.linalg.inv(self.restinv[p] @ self.rest[k]) @ np.linalg.inv(par) @ want
            else:
                loc = self.restinv[k] @ want
            out[k] = loc
        return out

    def set_pose(self, W):
        from mathutils import Matrix
        for k, m in self.bone_basis(W).items():
            pb = self.rig.pose.bones[k]
            pb.rotation_mode = 'QUATERNION'
            pb.matrix_basis = Matrix(m.tolist())

    def set(self, **k):
        """Set raw shape-key values (used by stills); openL/openR in 0..1.16."""
        vals = face_values(k)
        for o in self.keyed:
            kb = o.data.shape_keys.key_blocks
            for n, v in vals.items():
                if n in kb:
                    kb[n].value = v


def open_throat(o):
    """Cut a body part away wherever it would poke into the open mouth.

    The object's throat_* properties hold the map from world space to head units with the lower jaw turned
    back to rest (see jaw_frame). The trough tested there lies wholly inside the head, so nothing seen
    from outside ever changes.
    """
    for k in 'xyzo':
        o['throat_' + k] = (0., 0., 0.)
    for slot in o.material_slots:
        m = slot.material.copy()
        m.name = slot.material.name + '@throat'
        slot.material = m
        t = m.node_tree
        n = bl.Nodes(t)
        out = next(x for x in t.nodes if x.type == 'OUTPUT_MATERIAL')
        src = out.inputs[0].links[0].from_socket
        pos = n.add('ShaderNodeNewGeometry').outputs['Position']

        def held(k):
            return n.add('ShaderNodeAttribute', attribute_type='OBJECT', attribute_name='throat_' + k).outputs['Vector']
        off = n.add('ShaderNodeSeparateXYZ', {'Vector': held('o')})
        q = []
        for i, k in enumerate('xyz'):
            d = n.add('ShaderNodeVectorMath', operation='DOT_PRODUCT')
            n.set(d.inputs[0], pos)
            n.set(d.inputs[1], held(k))
            q.append(n.math('ADD', d.outputs['Value'], off.outputs[i]))
        # a trough under the tongue: round floor, front edge curving back behind the lower lip
        xx = n.math('MULTIPLY', q[0], q[0])
        lo = n.math('DIVIDE', n.math('MINIMUM', n.math('ADD', q[2], .505), 0.), .105)
        tests = (n.math('LESS_THAN', n.math('MULTIPLY_ADD', lo, lo, n.math('DIVIDE', xx, .0576)), 1.),
                 n.math('GREATER_THAN', n.math('MULTIPLY_ADD', xx, -1.4, q[1]), -.90),
                 n.math('LESS_THAN', q[1], -.05), n.math('LESS_THAN', q[2], -.05))
        inside = 1.
        for a in tests:
            inside = n.math('MULTIPLY', inside, a)
        mx = n.add('ShaderNodeMixShader')
        n.set(mx.inputs[0], inside)
        t.links.new(src, mx.inputs[1])
        t.links.new(n.add('ShaderNodeBsdfTransparent').outputs[0], mx.inputs[2])
        t.links.new(mx.outputs[0], out.inputs[0])


def jaw_frame(W, face):
    """4x4 map from world space to head units, with the lower jaw turned back to rest."""
    def shift(v):
        m = np.eye(4)
        m[:3, 3] = v
        return m
    v, eye = face_values(face), np.eye(3)
    q = eye.copy()
    for k, a in (('jaw1', 16), ('jaw2', 32)):
        c, s = np.cos(np.radians(a)), np.sin(np.radians(a))
        q += v[k] * (np.array([[1, 0, 0], [0, c, -s], [0, s, c]]) - eye)
    Q = np.eye(4)
    Q[:3, :3] = np.linalg.inv(q)
    return shift(H.JAW) @ Q @ shift(-H.JAW) @ np.linalg.inv(W['head'] @ shift(B.HEADC - B.REST['head']) @ np.diag([HS, HS, HS, 1.]))


def face_values(k):
    """Map continuous controls to shape-key weights, using in-betweens for lids and jaw."""
    out = {}
    for s in 'LR':
        o = float(k.get('open' + s, k.get('open', 0.)))
        kn = [0, .34, .68, 1., 1.16]
        w = np.zeros(5)
        i = int(np.clip(np.searchsorted(kn, o) - 1, 0, 3))
        t = np.clip((o - kn[i]) / (kn[i + 1] - kn[i]), 0, 1)
        w[i], w[i + 1] = 1 - t, t
        for j in range(1, 5):
            out[f'open{s}{j}'] = w[j]
    j = float(k.get('jaw', 0.))
    if j <= .5:
        out['jaw1'], out['jaw2'] = j * 2, 0.
    else:
        out['jaw1'], out['jaw2'] = 2 - 2 * j, 2 * j - 1
    if j > 1:
        out['jaw1'], out['jaw2'] = 0., j
    for n in ('browUp', 'browSad', 'browDown', 'squeeze', 'smile', 'frown', 'wide', 'pucker', 'lipUp', 'puff', 'nose'):
        out[n] = float(k.get(n, 0.))
    return out
