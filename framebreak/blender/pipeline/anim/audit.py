"""Checks every arm in the shipped clips against what a human arm can do. Reads the packs, not the solver.

usage: python3 anim/audit.py [fighter ...] [--pack folder] [--worst n]

  elbow   folds no further than 148 degrees
  wrist   bends no more than 70 degrees, tilts no more than 38
  roll    forearm turns no more than 100 degrees from neutral
  body    the middle of forearm, wrist and fist stays outside torso, clothes and head
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from anim.solver import Rig, matrix
from paths import ASSETS

LIMIT = dict(elbow=148, bend=70, tilt=38, roll=100, body=0.0)


def pack(name, folder):
    m = json.loads((folder / f'{name}.anim.json').read_text())
    b = (folder / f'{name}.anim.bin').read_bytes()
    nb = len(m['bones'])
    for c in m['clips']:
        n = c['frames'] + 1
        q = np.frombuffer(b, '<i2', n * nb * 4, c['offset']).reshape(n, nb, 4) / 32767
        o = c['offset'] + n * nb * 8
        yield c, q, np.frombuffer(b, '<f4', n * 3, o).reshape(n, 3), m['bones']


def frames(rig, q, pel, bones):
    keep = [b for b in bones if b in ('root', 'pelvis', 'spine_1', 'spine_2', 'chest', 'neck', 'head') or b.startswith(('clavicle', 'upperarm', 'lowerarm', 'hand'))]
    ix = {b: i for i, b in enumerate(bones)}
    for f in range(len(q)):
        O = {'root': (rig.rot['root'], np.zeros(3))}
        for b in keep:
            if b == 'root':
                continue
            pr, pp = O[rig.parent[b]]
            R = pr @ matrix(q[f, ix[b]] / np.linalg.norm(q[f, ix[b]]))
            O[b] = (R, np.array([pel[f][0], -pel[f][2], pel[f][1]]) if b == 'pelvis' else pp + pr @ rig.off[b])
        yield O


def arm(rig, O, s):
    y1, (Rf, e), (Rh, w) = O[f'upperarm_{s}'][0][:, 1], O[f'lowerarm_{s}'], O[f'hand_{s}']
    y2 = Rf[:, 1]
    q = Rh.T @ y2
    pts = np.stack([e + (w - e) * .35, e + (w - e) * .7, w, w + Rh[:, 1] * .08])
    d = rig.outside(O, pts)
    return dict(elbow=np.degrees(np.arccos(np.clip(y1 @ y2, -1, 1))), bend=abs(np.degrees(np.arctan2(-q[2], max(q[1], .02)))), tilt=abs(np.degrees(np.arctan2(q[0], max(q[1], .02)))), roll=abs(rig._twist(Rf, Rh, rig.loc[f'lowerarm_twist_{s}'], f'hand_{s}')), body=-float(d.min()))


def cuts(rig, name, folder):
    """Sword only: while the point is moving fast, does the sharp edge lead? Angle between the edge and the way the blade travels."""
    out = {}
    for c, q, pel, bones in pack(name, folder):
        ix, tip, ed, al = bones.index('weapon_r'), [], [], []
        for f, O in enumerate(frames(rig, q, pel, bones)):
            W = O['hand_r'][0] @ matrix(q[f, ix] / np.linalg.norm(q[f, ix]))
            tip.append(O['hand_r'][1] + O['hand_r'][0] @ rig.off['weapon_r'] + W[:, 1] * .70), ed.append(W[:, 2]), al.append(W[:, 1])
        for f in range(1, len(tip) - 1):
            v = (tip[f + 1] - tip[f - 1]) * 30
            v = v - al[f] * (v @ al[f])
            if np.linalg.norm(v) > 11:
                out.setdefault(c['name'], []).append((round(float(np.degrees(np.arccos(np.clip(v @ ed[f] / np.linalg.norm(v), -1, 1))))), f))
    return out


if __name__ == '__main__':
    A = sys.argv[1:]
    folder = Path(A[A.index('--pack') + 1]) if '--pack' in A else ASSETS / 'fighters'
    worst = int(A[A.index('--worst') + 1]) if '--worst' in A else 6
    names = [a for a in A if a in ('ronin', 'outlaw', 'hunter', 'tempest')] or ['ronin', 'outlaw', 'hunter', 'tempest']
    bad = 0
    for n in names:
        rig = Rig(json.loads((ASSETS / 'fighters' / f'{n}.json').read_text()))
        tot, hit, per = 0, {k: 0 for k in LIMIT}, {}
        for c, q, pel, bones in pack(n, folder):
            for f, O in enumerate(frames(rig, q, pel, bones)):
                for s in 'lr':
                    r = arm(rig, O, s)
                    tot += 1
                    for k, lim in LIMIT.items():
                        if r[k] > lim:
                            hit[k] += 1
                            p = per.setdefault((c['name'], k, s), [0, 0, 0])
                            p[0] += 1
                            if r[k] > p[1]:
                                p[1], p[2] = r[k], f
        any_ = sum(hit.values())
        bad += any_
        print(f"{n:8}", '  '.join(f"{k} {hit[k] / tot * 100:.1f}%" for k in LIMIT), f'of {tot} arm poses')
        for (clip, k, s), (cnt, v, f) in sorted(per.items(), key=lambda t: -t[1][0])[:worst]:
            print(f"      {clip:13} {k:5} {'left' if s == 'l' else 'right':5} {cnt:3} frames, worst {v * (100 if k == 'body' else 1):.0f}{' cm inside' if k == 'body' else ' degrees'} at frame {f}")
        if n == 'ronin':
            print('      edge off the line of the cut, by frame (degrees):')
            for k, v in cuts(rig, n, folder).items():
                print(f"        {k:12}", ' '.join(f'{f}:{a}' for a, f in v))
