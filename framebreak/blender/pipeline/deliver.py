"""Write the files an animator opens: <fighter>.blend with rig, IK controls, face properties and every clip as an Action; arena.blend.

usage: deliver.py <ronin|outlaw|hunter|tempest|arena> ...      -> framebreak/blender/scenes/*.blend, textures packed
"""
import io
import json
import math
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, __file__.rsplit('/', 1)[0])

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from PIL import Image

import bl
from paths import ASSETS, WORK

DST = ASSETS.parent / 'blender' / 'scenes'
DST.mkdir(parents=True, exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0
Image.MAX_IMAGE_PIXELS = None
HELP = '''FRAMEBREAK  %(name)s

Every clip is an Action on "%(rig)s" at 60 fps. Pick one in the Dope Sheet's Action Editor and press play.
Travel is on the root bone.
CLOTH Cloth, hair and cord bones carry the motion the game's own solver gives them in each clip.
      Delete or mute their channel groups to animate them by hand.
      %(guards)s

IK    Object properties ik_arms and ik_legs blend from FK (0) to the controls (1).
      Run the text "snap_ik.py" first to drop the controls onto the current pose.
FACE  Fifteen shapes live on the rig as custom properties (face_blink_l, face_jaw, ...) and drive the meshes.
MARKS Pose markers carry the events the game reads (step, whoosh, slam ...).
%(drawn)s'''
SNAP = '''# Drops the IK controls onto the current pose, so switching ik_arms / ik_legs to 1 does not move anything.
import bpy
o = next(q for q in bpy.context.scene.objects if q.type == 'ARMATURE')
P = o.pose.bones
bpy.context.view_layer.update()
for s in 'lr':
    for ctl, bone, lo in ((f'ik_hand_{s}', f'hand_{s}', f'lowerarm_{s}'), (f'ik_foot_{s}', f'foot_{s}', f'calf_{s}')):
        m = P[bone].matrix.copy(); m.translation = P[lo].tail; P[ctl].matrix = m
    for pole, up, lo, k in ((f'pole_elbow_{s}', f'upperarm_{s}', f'lowerarm_{s}', .45), (f'pole_knee_{s}', f'thigh_{s}', f'calf_{s}', .55)):
        a, b, c = P[up].head, P[lo].head, P[lo].tail
        mid = a + (c - a) * ((b - a).dot(c - a) / max((c - a).length_squared, 1e-9))
        d = (b - mid)
        d = d.normalized() if d.length > 1e-4 else P[lo].z_axis
        m = P[pole].matrix.copy(); m.translation = b + d * k; P[pole].matrix = m
    bpy.context.view_layer.update()
'''


def pack_images(limit, qual=90):
    tmp = Path(tempfile.mkdtemp())
    n = tot = 0
    for img in list(bpy.data.images):
        p = Path(bpy.path.abspath(img.filepath)) if img.filepath else None
        if not img.users or img.source != 'FILE':
            continue
        if img.packed_file:
            a = Image.open(io.BytesIO(bytes(img.packed_file.data)))
        elif p and p.exists():
            a = Image.open(p)
        else:
            print('  no source for', img.name)
            continue
        a = a.convert('RGBA' if a.mode in ('RGBA', 'LA', 'P') and a.convert('RGBA').getextrema()[3][0] < 255 else 'RGB') if a.mode not in ('I;16', 'I') else a.point(lambda v: v / 256).convert('RGB')
        if max(a.size) > limit:
            a = a.resize([max(1, round(s * limit / max(a.size))) for s in a.size], Image.LANCZOS)
        q = tmp / f'{n}.webp'
        a.save(q, quality=qual, method=4)
        cs = img.colorspace_settings.name
        if img.packed_file:
            img.unpack(method='REMOVE')
        img.filepath = str(q)
        img.source = 'FILE'
        img.reload()
        img.colorspace_settings.name = cs
        img.pack()
        img.filepath = f'//textures/{Path(img.name).stem}.webp'
        n += 1
        tot += q.stat().st_size
    print(f'  packed {n} textures, {tot / 1e6:.1f} MB')


def cull(mat):
    """Back faces of a closed garment vanish in Cycles too, as they do in the game."""
    mat.use_backface_culling = True
    t = mat.node_tree
    out = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL')
    src = out.inputs['Surface'].links[0].from_socket
    g, clear, mix = t.nodes.new('ShaderNodeNewGeometry'), t.nodes.new('ShaderNodeBsdfTransparent'), t.nodes.new('ShaderNodeMixShader')
    for n, dx, dy in ((g, -420, 260), (clear, -420, 60), (mix, -180, 160)):
        n.location = out.location.x + dx, out.location.y + dy
    # the camera sees front faces only; shadows are cast by back faces only, so a lining never darkens its own outer layer
    path, sub, ab = t.nodes.new('ShaderNodeLightPath'), t.nodes.new('ShaderNodeMath'), t.nodes.new('ShaderNodeMath')
    sub.operation, ab.operation = 'SUBTRACT', 'ABSOLUTE'
    for n, dx, dy in ((path, -640, 460), (sub, -420, 420), (ab, -300, 340)):
        n.location = out.location.x + dx, out.location.y + dy
    t.links.new(g.outputs['Backfacing'], sub.inputs[0]), t.links.new(path.outputs['Is Shadow Ray'], sub.inputs[1])
    t.links.new(sub.outputs[0], ab.inputs[0]), t.links.new(ab.outputs[0], mix.inputs[0])
    t.links.new(src, mix.inputs[1]), t.links.new(clear.outputs[0], mix.inputs[2]), t.links.new(mix.outputs[0], out.inputs['Surface'])


def read_pack(name):
    m = json.loads((ASSETS / 'fighters' / f'{name}.anim.json').read_text())
    b = (ASSETS / 'fighters' / f'{name}.anim.bin').read_bytes()
    nb, ns, nf, np_ = len(m['bones']), len(m['slides']), len(m['face']), len(m['points'])
    out = []
    for c in m['clips']:
        N, o, r = c['frames'] + 1, c['offset'], {}
        for k, t, sh in (('q', '<i2', (N, nb, 4)), ('pelvis', '<f4', (N, 3)), ('root', '<f4', (N, 2)), ('slide', '<f4', (N, ns)), ('face', '<f4', (N, nf)), ('pts', '<i2', (N, np_, 3))):
            cnt = int(np.prod(sh))
            r[k] = np.frombuffer(b, t, cnt, o).reshape(sh).astype(np.float64)
            o += cnt * int(t[-1])
            o += -o & 3
        r['q'] /= np.linalg.norm(r['q'], axis=2, keepdims=True)
        out.append((c, r))
    return m, out


def read_cloth(name):
    """Bone rotations from the game's own cloth solver (node tools/clothbake.mjs <work>/cloth <fighter>)."""
    f = WORK / 'cloth' / f'{name}.cloth.json'
    if not f.exists():
        return [], {}
    m = json.loads(f.read_text())
    raw = np.fromfile(f.with_suffix('.bin'), '<i2').astype(np.float64)
    nb = len(m['bones'])
    out = {}
    for c in m['clips']:
        n = (c['frames'] + 1) * nb * 4
        q = raw[c['offset'] // 2:c['offset'] // 2 + n].reshape(-1, nb, 4)
        out[c['name']] = q / np.linalg.norm(q, axis=2, keepdims=True)
    return m['bones'], out


def sparse(v, tol):
    """Frames worth keeping so that straight lines between them stay within tol of the track (Douglas-Peucker)."""
    n = len(v)
    keep, todo = {0, n - 1}, [(0, n - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        t = np.arange(1, b - a)[:, None] / (b - a)
        e = np.abs(v[a + 1:b] - (v[a] + (v[b] - v[a]) * t)).max(1)
        i = int(e.argmax())
        if e[i] > tol:
            keep.add(a + 1 + i)
            todo += [(a, a + 1 + i), (a + 1 + i, b)]
    return np.array(sorted(keep))


def put(act, ob, path, index, fr, v, group):
    k = act.fcurve_ensure_for_datablock(ob, path, index=index, group_name=group).keyframe_points
    k.add(len(fr))
    k.foreach_set('co', np.stack([fr.astype(float), v], 1).ravel())
    k.foreach_set('interpolation', np.full(len(fr), 1))


def curve(act, ob, path, index, vals, group):
    """One channel; a channel that never changes keeps a single key."""
    f = act.fcurve_ensure_for_datablock(ob, path, index=index, group_name=group)
    v = np.asarray(vals, np.float64)
    if np.ptp(v) < 1e-6:
        fr, v = np.zeros(1), v[:1]
    else:                                                  # drop keys that sit on the straight line between their neighbours
        keep = np.ones(len(v), bool)
        d = np.abs(v[1:-1] - (v[:-2] + v[2:]) / 2)
        keep[1:-1] = (d > 1e-5) | (np.arange(1, len(v) - 1) % 6 == 0)
        fr = np.nonzero(keep)[0].astype(float)
        v = v[keep]
    k = f.keyframe_points
    k.add(len(fr))
    k.foreach_set('co', np.stack([fr, v], 1).ravel())
    k.foreach_set('interpolation', np.full(len(fr), 1))       # linear: the data is already 60 Hz
    f.update()


# what each garment is worn over, innermost first; the first word names the garment's bones, or the bones a plain garment follows
WORN = {'ronin': (('fold', ('fold_',), ('skirt', 'hakama')),)}
LAYERS = {'skirt': 'robe_', 'hakama': 'hakama_'}
# tight pieces that disappear under a loose garment: layer beneath, garment above, and the rest height from which they are hidden
TUCKED = {'ronin': (('wraps', ('calf', 'foot', 'ball'), 'hakama', .29),)}


def guards(rig, o, name):
    """Shrinkwrap modifiers that keep every hanging garment outside what it is worn over, whatever the pose.
    Their targets are hidden copies of the layers beneath, called under_*, which follow the same rig."""
    me = o.data
    n = len(me.vertices)
    co = np.empty(n * 3, dtype=np.float32)
    me.vertices.foreach_get('co', co)
    _, weld = np.unique(np.round(co.reshape(-1, 3), 5), axis=0, return_inverse=True)
    weld = weld.ravel()
    par = np.arange(weld.max() + 1)

    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    E = np.empty(len(me.edges) * 2, dtype=np.int32)
    me.edges.foreach_get('vertices', E)
    for a, b in weld[E.reshape(-1, 2)]:
        par[find(a)] = find(b)
    piece = np.array([find(w) for w in weld])
    names = [g.name for g in o.vertex_groups]
    W = np.zeros((n, len(names)), dtype=np.float32)
    for v in me.vertices:
        for g in v.groups:
            W[v.index, g.group] = g.weight
    on = lambda *pre: W[:, [i for i, g in enumerate(names) if g.startswith(pre)]].sum(1)
    ids, inv = np.unique(piece, return_inverse=True)
    share = lambda x: np.bincount(inv, x) / np.bincount(inv)
    hang = {g: on(*bones) for g, bones, _ in WORN[name]}
    part = {g: (share(h) > .1)[inv] for g, h in hang.items()}
    for g, pre in LAYERS.items():
        part.setdefault(g, (share(on(pre)) > .1)[inv])
    depth = me.attributes.get('_depth')
    d = np.zeros(n, dtype=np.float32)
    if depth:
        depth.data.foreach_get('value', d)
    lining = d < -.9
    # vertex groups first, so the hidden copies carry them too
    groups = {}
    for g, _, _ in WORN[name]:
        w = np.round(np.clip((hang[g] - .15) / .45, 0, 1) * part[g], 2)
        for tag, sel in (('out', ~lining), ('in', lining)):
            v = np.nonzero(sel & (w > 0))[0]
            if len(v):
                q = groups[g, tag] = o.vertex_groups.new(name=f'guard_{g}_{tag}').name
                for k in np.unique(w[v]):
                    o.vertex_groups[q].add([int(i) for i in v[w[v] == k]], float(k), 'REPLACE')
    z = co.reshape(-1, 3)[:, 2]
    for g, bones, above, start in TUCKED.get(name, ()):
        w = np.round(np.clip((z - start) / .05, 0, 1) * (share(on(*bones)) > .6)[inv], 2)
        v = np.nonzero(w > 0)[0]
        q = groups[g, 'in'] = o.vertex_groups.new(name=f'guard_{g}').name
        for k in np.unique(w[v]):
            o.vertex_groups[q].add([int(i) for i in v[w[v] == k]], float(k), 'REPLACE')
    hidden = bpy.data.collections.new('Cloth guards')
    bpy.context.scene.collection.children.link(hidden)
    under = {}
    for g in {b: 0 for _, _, beneath in WORN[name] for b in beneath}:      # the outer faces of each layer that something is worn over
        c = under[g] = o.copy()
        c.data = me.copy()
        c.name = c.data.name = 'under_' + g
        hidden.objects.link(c)
        c.data.materials.clear()
        keep = part[g] & ~lining
        bm = bmesh.new()
        bm.from_mesh(c.data)
        bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not keep[v.index]], context='VERTS')
        bm.to_mesh(c.data)
        bm.free()
        c.display_type, c.hide_render = 'WIRE', True                      # on the object too: it may be appended without its collection

    def wrap(x, g, tag, below, gap):
        m = x.modifiers.new(f'{g} over {below}' + (' (lining)' if tag == 'in' else ''), 'SHRINKWRAP')
        m.target, m.wrap_method, m.wrap_mode, m.offset = under[below], 'NEAREST_SURFACEPOINT', 'OUTSIDE', gap
        m.vertex_group = groups[g, tag]
        m.show_expanded = False
    made = 0
    for g, _, beneath in WORN[name]:
        for b in beneath:
            for tag, gap in (('out', .006), ('in', .0035)):
                if (g, tag) in groups:
                    wrap(o, g, tag, b, gap)
                    made += 1
            if g in under and (g, 'out') in groups:                      # its copy keeps the same distance, so what is worn over it does too
                wrap(under[g], g, 'out', b, .006)
    for g, _, above, _ in TUCKED.get(name, ()):
        m = o.modifiers.new(f'{g} inside {above}', 'SHRINKWRAP')
        m.target, m.wrap_method, m.wrap_mode, m.offset, m.vertex_group, m.show_expanded = under[above], 'NEAREST_SURFACEPOINT', 'INSIDE', .005, groups[g, 'in'], False
        made += 1
    hidden.hide_render = True
    bpy.context.view_layer.layer_collection.children['Cloth guards'].hide_viewport = True
    print(f'  {made} cloth guards over', {k: len(c.data.polygons) for k, c in under.items()}, 'points held', {f'{a} {b}': sum(1 for v in me.vertices if any(q.group == o.vertex_groups[n_].index for q in v.groups)) for (a, b), n_ in groups.items()}, flush=True)


def fighter(name):
    t0 = time.time()
    bpy.ops.wm.open_mainfile(filepath=str(WORK / 'blend' / f'{name}.blend'))
    sc = bpy.context.scene
    rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    pack_images(2048)
    for o in bpy.data.objects:
        if o.type == 'MESH' and (k := bl.right_side_out(o)):
            print(f'  {o.name}: {k} parts turned right side out')
    meta, clips = read_pack(name)
    arm = rig.data
    # controls ------------------------------------------------------------------------------------
    bl.activate(rig)
    bpy.ops.object.mode_set(mode='EDIT')
    E = arm.edit_bones
    for s in 'lr':
        for ctl, src, lo in ((f'ik_hand_{s}', f'hand_{s}', f'lowerarm_{s}'), (f'ik_foot_{s}', f'foot_{s}', f'calf_{s}')):
            b = E.new(ctl)
            b.head = E[lo].tail
            b.tail, b.roll = b.head + (E[src].tail - E[src].head), E[src].roll
            b.parent, b.use_deform = E['root'], False
        for ctl, up, src, d in ((f'pole_elbow_{s}', f'upperarm_{s}', f'lowerarm_{s}', .45), (f'pole_knee_{s}', f'thigh_{s}', f'calf_{s}', .55)):
            b = E.new(ctl)                                   # in the plane of the limb, outside the bend
            h, k, t = E[up].head, E[src].head, E[src].tail
            mid = h + (t - h) * ((k - h).dot(t - h) / (t - h).length_squared)
            b.head = k + (k - mid).normalized() * d
            b.tail = b.head + Vector((0, 0, .08))
            b.parent, b.use_deform = E['root'], False
    bpy.ops.object.mode_set(mode='POSE')
    rig['ik_arms'], rig['ik_legs'] = 0.0, 0.0
    for k in ('ik_arms', 'ik_legs'):
        rig.id_properties_ui(k).update(min=0.0, max=1.0, description='0 plays the Actions, 1 follows the IK controls')
    for fn in meta['face']:
        rig['face_' + fn] = 0.0
        rig.id_properties_ui('face_' + fn).update(min=0.0, max=1.0)

    def drive(con, prop):
        d = con.driver_add('influence').driver
        d.type = 'AVERAGE'
        v = d.variables.new()
        v.targets[0].id, v.targets[0].data_path = rig, f'["{prop}"]'
    P = rig.pose.bones
    for s in 'lr':
        for lo, ctl, pole, prop, ang in ((f'lowerarm_{s}', f'ik_hand_{s}', f'pole_elbow_{s}', 'ik_arms', 0), (f'calf_{s}', f'ik_foot_{s}', f'pole_knee_{s}', 'ik_legs', 0)):
            c = P[lo].constraints.new('IK')
            c.target, c.subtarget, c.chain_count, c.use_tail = rig, ctl, 2, True
            c.pole_target, c.pole_subtarget = rig, pole
            c.pole_angle = math.radians(-90 if 'arm' in lo else 90)     # every limb hinges on its bones' X axis
            drive(c, prop)
        for b, ctl, prop in ((f'hand_{s}', f'ik_hand_{s}', 'ik_arms'), (f'foot_{s}', f'ik_foot_{s}', 'ik_legs')):
            c = P[b].constraints.new('COPY_ROTATION')
            c.target, c.subtarget = rig, ctl
            drive(c, prop)
    # tidy layers and colours
    chain = {b for c in json.loads((ASSETS / 'fighters' / f'{name}.json').read_text())['chains'] for b in c['bones']}
    for cn, sel, pal in (('Body', lambda n: n in meta['bones'] and not n.startswith(('ik_', 'pole_')), 'THEME04'), ('Cloth and hair', lambda n: n in chain, 'THEME09'), ('IK controls', lambda n: n.startswith(('ik_', 'pole_')), 'THEME01')):
        c = arm.collections.get(cn) or arm.collections.new(cn)
        for b in arm.bones:
            if sel(b.name):
                c.assign(b)
                b.color.palette = pal
    arm.display_type = 'OCTAHEDRAL'
    rig.show_in_front = True
    if name in ('ronin', 'tempest'):
        cull(bpy.data.materials[f'{name}_outfit'])
    # shapes follow the rig's face properties
    keys = 0
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.data.shape_keys:
            for kb in o.data.shape_keys.key_blocks[1:]:
                if 'face_' + kb.name in rig:
                    d = kb.driver_add('value').driver
                    d.type = 'AVERAGE'
                    v = d.variables.new()
                    v.targets[0].id, v.targets[0].data_path = rig, f'["face_{kb.name}"]'
                    keys += 1
    # clips -----------------------------------------------------------------------------------------
    B = arm.bones
    loc = {}
    for n in meta['bones']:
        b = B[n]
        m = b.parent.matrix_local.inverted() @ b.matrix_local if b.parent else b.matrix_local.copy()
        loc[n] = (m.to_quaternion(), m.to_translation())
        P[n].rotation_mode = 'QUATERNION'
    rig.animation_data_create()
    ri = np.array([[*loc[n][0].conjugated()] for n in meta['bones']])          # w x y z
    soft, cloth = read_cloth(name)
    rc = []
    for n in soft:
        b = B[n]
        rc.append([*(b.parent.matrix_local.inverted() @ b.matrix_local).to_quaternion().conjugated()])
        P[n].rotation_mode = 'QUATERNION'
    rc = np.array(rc)

    def local(a, q):
        """Rest-relative rotation, w x y z, with the sign kept steady over time."""
        w = np.empty_like(q)
        w[..., 0] = a[..., 0] * q[..., 0] - a[..., 1] * q[..., 1] - a[..., 2] * q[..., 2] - a[..., 3] * q[..., 3]
        w[..., 1] = a[..., 0] * q[..., 1] + a[..., 1] * q[..., 0] + a[..., 2] * q[..., 3] - a[..., 3] * q[..., 2]
        w[..., 2] = a[..., 0] * q[..., 2] - a[..., 1] * q[..., 3] + a[..., 2] * q[..., 0] + a[..., 3] * q[..., 1]
        w[..., 3] = a[..., 0] * q[..., 3] + a[..., 1] * q[..., 2] - a[..., 2] * q[..., 1] + a[..., 3] * q[..., 0]
        w[1:] *= np.cumprod(np.where((w[1:] * w[:-1]).sum(2, keepdims=True) < 0, -1.0, 1.0), 0)
        return w
    for c, d in clips:
        act = bpy.data.actions.new(c['name'])
        act.use_fake_user = True
        rig.animation_data.action = act
        act.use_frame_range, act.frame_start, act.frame_end, act.use_cyclic = True, 0, c['frames'], bool(c.get('loop'))
        w = local(ri[None], d['q'][..., [3, 0, 1, 2]])
        for i, n in enumerate(meta['bones']):
            if n == 'root':
                continue
            for k in range(4):
                curve(act, rig, f'pose.bones["{n}"].rotation_quaternion', k, w[:, i, k], n)
        rq, rt = loc['pelvis']
        off = (d['pelvis'] - np.array(rt)) @ np.array(rq.to_matrix())
        for k in range(3):
            curve(act, rig, 'pose.bones["pelvis"].location', k, off[:, k], 'pelvis')
        curve(act, rig, 'pose.bones["root"].location', 0, d['root'][:, 1], 'root'), curve(act, rig, 'pose.bones["root"].location', 2, d['root'][:, 0], 'root')
        for i, n in enumerate(meta['slides']):
            curve(act, rig, f'pose.bones["{n}"].location', 1, d['slide'][:, i], n)
        for i, n in enumerate(meta['face']):
            curve(act, rig, f'["face_{n}"]', 0, d['face'][:, i], 'Face')
        if c['name'] in cloth:
            w = local(rc[None], cloth[c['name']][..., [3, 0, 1, 2]])
            for i, n in enumerate(soft):
                fr = sparse(w[:, i], .0035)                  # about half a degree
                for k in range(4):
                    put(act, rig, f'pose.bones["{n}"].rotation_quaternion', k, fr, w[fr, i, k], n)
        for k, f in (c.get('marks') or {}).items():
            act.pose_markers.new(k).frame = int(f)
        for i, f in enumerate(c.get('drawn') or []):
            act.pose_markers.new(f'drawing {i + 1}').frame = int(f)
        for k, f in zip(('gone', 'back'), c.get('gone') or []):
            act.pose_markers.new(k).frame = int(f)
    rig.animation_data.action = bpy.data.actions['idle']
    if hasattr(rig.animation_data, 'action_slot') and rig.animation_data.action_slot is None:
        rig.animation_data.action_slot = bpy.data.actions['idle'].slots[0]
    for t, body in (('READ ME', HELP % dict(name=name.upper(), rig=rig.name, drawn='      In dash_slash and super the game shows held drawings: a new pose on each "drawing" marker, nothing moving in between,\n      nobody at all from "gone" to "back". Slide the markers to re-time them, then run blender/pipeline/from_blend.py.\n' if name == 'ronin' else '', guards='Shrinkwrap modifiers on the costume keep each garment outside what it is worn over;\n      the hidden under_* objects are their targets.' if name in WORN else 'In deep poses a skirt panel can cross a trouser leg here; the game hides that by drawing layers in dressing order.' if name == 'tempest' else 'This costume has no loose cloth.')), ('snap_ik.py', SNAP)):
        bpy.data.texts.new(t).write(body)
    sc.render.fps, sc.frame_start, sc.frame_end = 60, 0, bpy.data.actions['idle'].frame_range[1].__int__()
    bpy.ops.object.mode_set(mode='OBJECT')
    # a small lit set so the file opens ready to look at
    bl.studio() if hasattr(bl, 'studio') and len([o for o in bpy.data.objects if o.type == 'LIGHT']) == 0 else None
    if name in WORN:
        guards(rig, bpy.data.objects[f'{name}_outfit'], name)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    out = DST / f'{name}.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print(f'{name}: {len(clips)} actions, {keys} driven shapes, {len(arm.bones)} bones, {out.stat().st_size / 1e6:.1f} MB, {time.time() - t0:.0f}s', flush=True)


def arena():
    t0 = time.time()
    bpy.ops.wm.open_mainfile(filepath=str(WORK / 'arena_raw.blend'))
    pack_images(768, 80)
    cols = {}
    for o in list(bpy.data.objects):
        g = o.get('group') or ('glow' if 'glow' in o else 'screen' if o.get('node') == 'screen' else 'lights' if o.type == 'LIGHT' else 'other')
        c = cols.get(g) or cols.setdefault(g, bpy.data.collections.new(g))
        if c.name not in bpy.context.scene.collection.children:
            bpy.context.scene.collection.children.link(c)
        for x in list(o.users_collection):
            x.objects.unlink(o)
        c.objects.link(o)
    bpy.data.texts.new('READ ME').write('FRAMEBREAK workshop.\nCollections follow the bake groups. Objects with a "node" property move in the game (turntable, bag, lamp_1-5, paper_a/b, water_ring, screen).\nThe four "Key" spots are real-time lights in the game; everything else is baked by blender/pipeline/arena_bake.py.\n')
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    out = DST / 'arena.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print(f'arena: {len(bpy.data.objects)} objects, {out.stat().st_size / 1e6:.1f} MB, {time.time() - t0:.0f}s', flush=True)


if __name__ == '__main__':
    for n in sys.argv[1:]:
        arena() if n == 'arena' else fighter(n)
