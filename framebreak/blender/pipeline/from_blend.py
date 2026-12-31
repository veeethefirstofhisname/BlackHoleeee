"""Bring clips edited in Blender back into the game.

usage: from_blend.py <ronin|outlaw|hunter|tempest> [--check]

Samples every Action in blender/scenes/<fighter>.blend at 60 fps and writes assets/fighters/<fighter>.anim.json and .anim.bin.
Edits made through the IK controls count too: what is read is the final pose. New Actions become new clips; an Action's frame range,
cyclic flag and pose markers become the clip's length, loop flag and event marks. --check compares with the current pack and writes nothing.
"""
import importlib
import json
import math
import sys
import time

sys.path.insert(0, __file__.rsplit('/', 1)[0])
import bpy
import numpy as np

from anim.bake import BODY, FACE, encode, points, save
from anim.solver import quat
from deliver import DST, read_pack


def sample(name):
    bpy.ops.wm.open_mainfile(filepath=str(DST / f'{name}.blend'))
    sc = bpy.context.scene
    rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    for o in list(bpy.data.objects):                          # poses only: the meshes would make every frame wait
        if o.type == 'MESH':
            bpy.data.objects.remove(o)
    meta, old = read_pack(name)
    known = {c['name']: c for c, _ in old}
    extra = importlib.import_module('anim.' + name).POINTS
    bones, slides, pts = meta['bones'], meta['slides'], BODY + list(extra)
    par = {b: rig.data.bones[b].parent.name if rig.data.bones[b].parent else None for b in bones}
    rest = {}
    for b in slides:
        r = rig.data.bones[b]
        rest[b] = np.array(r.parent.matrix_local.inverted() @ r.matrix_local)
    names = [n for n in known if n in bpy.data.actions] + sorted(a.name for a in bpy.data.actions if a.name not in known and len(a.slots))
    P, out = rig.pose.bones, []
    for n in names:
        act = bpy.data.actions[n]
        rig.animation_data.action, rig.animation_data.action_slot = act, act.slots[0]
        lo, hi = (int(round(v)) for v in (act.frame_range if not act.use_frame_range else (act.frame_start, act.frame_end)))
        N = hi - lo + 1
        q, pel, root = np.zeros((N, len(bones), 4)), np.zeros((N, 3)), np.zeros((N, 2))
        sl, face, pt = np.zeros((N, len(slides))), np.zeros((N, len(FACE))), np.zeros((N, len(pts), 3))
        for i in range(N):
            sc.frame_set(lo + i)
            M = {b: np.array(P[b].matrix) for b in bones}
            O = {b: (m[:3, :3] / np.linalg.norm(m[:3, :3], axis=0), m[:3, 3]) for b, m in M.items()}
            o = O['root'][1]
            root[i] = -o[1], o[0]
            pp = O['pelvis'][1] - o
            pel[i] = pp[0], pp[2], -pp[1]
            for k, b in enumerate(bones):
                x = quat(O[par[b]][0].T @ O[b][0]) if par[b] else np.array([0, 0, 0, 1.0])
                q[i, k] = -x if i and x @ q[i - 1, k] < 0 else x
            for k, b in enumerate(slides):
                L = np.linalg.inv(M[par[b]]) @ M[b]
                sl[i, k] = (L[:3, 3] - rest[b][:3, 3]) @ rest[b][:3, 1]
            face[i] = [float(rig['face_' + f]) for f in FACE]
            r = points(None, O, extra)
            for k, p in enumerate(pts):
                v = r[p] - o
                pt[i, k] = -v[1], v[2], v[0]
        c = {**dict(loop=bool(act.use_cyclic), blend=4), **known.get(n, {}), 'name': n, 'frames': N - 1, 'loop': bool(act.use_cyclic)}
        at = {m.name: m.frame - lo for m in act.pose_markers}
        held = sorted(f for k, f in at.items() if k.startswith('drawing'))
        for k, v in (('drawn', held), ('gone', [at[k] for k in ('gone', 'back') if k in at])):
            c.pop(k, None)
            if v:
                c[k] = v
        c['marks'] = {k: f for k, f in at.items() if not k.startswith('drawing') and k not in ('gone', 'back')}
        c.pop('offset', None)
        out.append((c, q, pel, root, sl, face, pt))
    return bones, slides, pts, out, old


if __name__ == '__main__':
    t0, name = time.time(), sys.argv[1]
    bones, slides, pts, clips, old = sample(name)
    if '--check' in sys.argv:
        was = {c['name']: d for c, d in old}
        turn = lift = far = 0
        for c, q, pel, root, sl, face, pt in clips:
            d = was.get(c['name'])
            if d is None or len(q) != len(d['q']):
                print('  new or resized:', c['name'])
                continue
            turn = max(turn, math.degrees(2 * math.acos(min(1, float(np.abs((q * d['q']).sum(2)).min())))))
            lift = max(lift, float(np.abs(pel - d['pelvis']).max()), float(np.abs(root - d['root']).max()), float(np.abs(sl - d['slide']).max(initial=0)))
            far = max(far, float(np.abs(pt * 1000 - d['pts']).max()))
        print(f'{name}: {len(clips)} clips match the pack within {turn:.2f} degrees per joint, {lift * 1000:.2f} mm of travel and {far:.1f} mm at the strike points, {time.time() - t0:.0f}s')
        sys.exit(turn > 1 or lift > .003 or far > 10)
    info, blob, off = [], [], 0
    for c, *tracks in clips:
        info.append({'name': c['name'], 'frames': c['frames'], 'loop': c['loop'], 'blend': c['blend'], 'offset': off, 'marks': c['marks'], **{k: v for k, v in c.items() if k not in ('name', 'frames', 'loop', 'blend', 'marks')}})
        blob.append(encode(*tracks))
        off += len(blob[-1])
    save(name, bones, slides, pts, info, blob)
    print(f'{name}: {len(info)} clips, {sum(c["frames"] for c in info)} frames, {off / 1024:.0f} KB from Blender, {time.time() - t0:.0f}s')
