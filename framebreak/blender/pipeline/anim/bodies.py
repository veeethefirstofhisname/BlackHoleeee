"""Torso and head volumes of each fighter, measured on the finished model with its clothes on: python3 anim/bodies.py -> anim/bodies.json

Per torso bone: half width, reach to the front, reach to the back (metres, from the bone's own line). Arms are solved around these."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bpy
import numpy as np

from deliver import DST

TORSO = ('pelvis', 'spine_1', 'spine_2', 'chest')
if __name__ == '__main__':
    out = {}
    for n in ('ronin', 'outlaw', 'hunter', 'tempest'):
        bpy.ops.wm.open_mainfile(filepath=str(DST / f'{n}.blend'))
        rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
        B, P, H = rig.data.bones, [], []
        for o in bpy.data.objects:
            if o.type != 'MESH' or not any(k in o.name for k in ('_skin', '_outfit', '_armor', '_gear')):
                continue
            g = {i.index: i.name for i in o.vertex_groups}
            for v in o.data.vertices:
                w = {g[q.group]: q.weight for q in v.groups}
                if '_gear' not in o.name and sum(w.get(b, 0) for b in TORSO) > .8:
                    P.append((o.matrix_world @ v.co)[:])
                if '_gear' not in o.name and w.get('head', 0) > .9:
                    H.append((o.matrix_world @ v.co)[:])
        P, H, r = np.array(P), np.array(H), {}
        for b in TORSO:
            a, t = np.array(B[b].head_local), np.array(B[b].tail_local)
            m = P[(P[:, 2] > min(a[2], t[2]) - .02) & (P[:, 2] < max(a[2], t[2]) + .02)]
            y0 = a[1] + (t[1] - a[1]) * np.clip((m[:, 2] - a[2]) / (t[2] - a[2]), 0, 1)
            r[b] = [round(float(np.percentile(np.abs(m[:, 0]), 90)), 3), round(float(np.percentile(y0 - m[:, 1], 94)), 3), round(float(np.percentile(m[:, 1] - y0, 94)), 3)] if len(m) > 30 else None
        c = (H.min(0) + H.max(0)) / 2 if len(H) else np.array(B['head'].head_local) + (0, 0, .1)
        q = np.array(B['head'].matrix_local.to_3x3()).T @ (c - np.array(B['head'].head_local))
        r['head'] = [round(float(x), 3) for x in q] + [.115]
        for b in TORSO:                                       # a level with too little to measure borrows from its neighbour
            r[b] = r[b] or next(r[k] for k in ('spine_2', 'spine_1', 'chest') if r[k])
        out[n] = r
        print(n, r, flush=True)
    (Path(__file__).parent / 'bodies.json').write_text(json.dumps(out, indent=1))
