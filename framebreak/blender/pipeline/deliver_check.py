"""Opens each delivered .blend and compares its Actions with the poses the game plays, body and cloth.

usage: deliver_check.py [name ...]     prints the worst joint error per fighter, and how far joints move when IK is switched on
"""
import json
import sys

sys.path.insert(0, __file__.rsplit('/', 1)[0])
import bpy
import numpy as np

from deliver import DST, read_pack
from paths import WORK

JOINT = {'knee_l': 'calf_l', 'knee_r': 'calf_r', 'elbow_l': 'lowerarm_l', 'elbow_r': 'lowerarm_r'}
bad = 0
for name in sys.argv[1:] or ['ronin', 'outlaw', 'hunter', 'tempest']:
    bpy.ops.wm.open_mainfile(filepath=str(DST / f'{name}.blend'))
    sc = bpy.context.scene
    rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    meta, clips = read_pack(name)
    P, worst, n, limp, m = rig.pose.bones, (0, ''), 0, (0, ''), 0
    f = WORK / 'cloth' / f'{name}.cloth.json'
    probe = {c['name']: c['probe'] for c in json.loads(f.read_text())['clips']} if f.exists() else {}

    def joints():
        bpy.context.view_layer.update()
        return {k: np.array(P[b].matrix.translation) for k, b in JOINT.items()}
    for c, d in clips:
        act = bpy.data.actions[c['name']]
        rig.animation_data.action = act
        rig.animation_data.action_slot = act.slots[0]
        for f in {0, c['frames'] // 3, 2 * c['frames'] // 3, c['frames']}:
            sc.frame_set(f)
            J = joints()
            for k in JOINT:
                fwd, up, left = d['pts'][f, meta['points'].index(k)] / 1000
                e = np.linalg.norm(J[k] - np.array([left + d['root'][f, 1], -(fwd + d['root'][f, 0]), up]))
                worst, n = max(worst, (e, f"{c['name']} {f} {k}")), n + 1
        if c['name'] in probe:                                # the last joint of every cloth, hair and cord chain, mid-clip
            f = probe[c['name']]['frame']
            sc.frame_set(f)
            bpy.context.view_layer.update()
            for b, x, y, z in probe[c['name']]['joints']:
                e = np.linalg.norm(np.array(P[b].matrix.translation) - np.array([x + d['root'][f, 1], y - d['root'][f, 0], z]))
                limp, m = max(limp, (e, f"{c['name']} {f} {b}")), m + 1
    # IK: snap the controls, switch over, nothing should move
    act = bpy.data.actions['heavy']
    rig.animation_data.action, rig.animation_data.action_slot = act, act.slots[0]
    drift = 0
    for f in (0, 17, 30):
        rig['ik_arms'] = rig['ik_legs'] = 0.0
        rig.update_tag()
        bpy.context.view_layer.update()
        sc.frame_set(f)
        a = joints()
        exec(bpy.data.texts['snap_ik.py'].as_string(), {})
        rig['ik_arms'] = rig['ik_legs'] = 1.0
        rig.update_tag()
        b = joints()
        drift = max(drift, max(np.linalg.norm(a[k] - b[k]) for k in a))
    ok = worst[0] < .003 and drift < .03 and limp[0] < .012
    bad += not ok
    print(f'{"ok " if ok else "BAD"} {name}: {len(clips)} actions, {n} joint samples, worst {worst[0] * 1000:.2f} mm ({worst[1]}), cloth {m} samples worst {limp[0] * 1000:.1f} mm ({limp[1]}), IK switch moves joints at most {drift * 1000:.1f} mm', flush=True)
sys.exit(bad)
