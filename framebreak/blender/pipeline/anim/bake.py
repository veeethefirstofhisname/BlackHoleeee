"""Solve every clip of a fighter and write the runtime pack: <name>.anim.json + <name>.anim.bin

Binary layout per clip (little endian):
  int16  quaternions  [frames+1][bones][4]   local rotation, /32767
  float32 pelvis      [frames+1][3]          left, up, forward from the root bone
  float32 root        [frames+1][2]          forward, left travel
  float32 slides      [frames+1][n]          travel of mechanical bones along their own axis
  float32 face        [frames+1][k]          morph weights
  int16  points       [frames+1][p][3]       forward, up, left in millimetres (hit and hurt volumes)
"""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import importlib
import json
import math
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import ASSETS, WORK
from anim.solver import Rig, quat, FWD, UP, LEFT

JOBS = int(os.environ.get('JOBS', 4))
FACE = ['blink_l', 'blink_r', 'wide', 'squint', 'brow_down', 'brow_up', 'brow_worry', 'jaw', 'shout', 'grit', 'sneer', 'smile', 'frown', 'press', 'blow']
BODY = ['head', 'chest', 'pelvis', 'knee_l', 'knee_r', 'foot_l', 'foot_r', 'hand_l', 'hand_r', 'elbow_l', 'elbow_r']


def points(rig, O, extra):
    r = {}
    at = lambda b, y=0.0, z=0.0, x=0.0: O[b][1] + O[b][0] @ np.array([x, y, z])
    r['head'] = at('head', .075, .02)
    r['chest'] = at('chest', .06)
    r['pelvis'] = at('pelvis', .02)
    for s in 'lr':
        r[f'knee_{s}'] = O[f'calf_{s}'][1]
        r[f'foot_{s}'] = at(f'ball_{s}', .01)
        r[f'hand_{s}'] = at(f'hand_{s}', .085)
        r[f'elbow_{s}'] = O[f'lowerarm_{s}'][1]
    for n, (b, x, y, z) in extra.items():
        r[n] = at(b, y, z, x)
    return r


def encode(q, pel, root, sl, face, P):
    parts = [(np.clip(q, -1, 1) * 32767).round().astype('<i2'), pel.astype('<f4'), root.astype('<f4'), sl.astype('<f4'), face.astype('<f4'), (P * 1000).round().astype('<i2')]
    data = b''
    for a in parts:
        data += a.tobytes()
        data += b'\0' * (-len(data) % 4)
    return data


def save(name, bones, slides, pts, info, blob):
    out = ASSETS / 'fighters'
    out.mkdir(exist_ok=True)
    (out / f'{name}.anim.bin').write_bytes(b''.join(blob))
    (out / f'{name}.anim.json').write_text(json.dumps(dict(fighter=name, rate=60, bones=bones, slides=slides, face=FACE, points=pts, clips=info), separators=(',', ':')))


def _start(name, meta):
    global _RIG, _CLIPS
    _RIG = Rig(meta, getattr(importlib.import_module('anim.' + name), 'LOCK_WRIST', 0.0))
    _CLIPS = importlib.import_module('anim.' + name).clips(_RIG)


def _solve(i):
    return _RIG.perform(_CLIPS[i])


def bake(name, meta_path=None, only=None):
    mod = importlib.import_module('anim.' + name)
    meta = json.loads(Path(meta_path or WORK / 'glb' / f'{name}.json').read_text())
    rig = Rig(meta, getattr(mod, 'LOCK_WRIST', 0.0))
    clips = mod.clips(rig)
    names = [c.name for c in clips]
    assert len(set(names)) == len(names), 'duplicate clip names'
    extra = mod.POINTS
    pts = BODY + list(extra)
    slides = [b for b in rig.bones if b.startswith(('ram_', 'coil_', 'blade_'))]
    blob, info, off = [], [], 0
    issues = []
    clips = [c for c in clips if not only or c.name in only]
    with Pool(JOBS, _start, (name, meta)) as pool:            # clips do not depend on each other: solve them side by side, long ones first
        order = sorted(range(len(clips)), key=lambda i: -clips[i].frames)
        solved = dict(zip(order, pool.imap(_solve, order, chunksize=1)))
    for ci, c in enumerate(clips):
        N = c.frames + 1
        q = np.zeros((N, len(rig.bones), 4))
        pel, root, sl = np.zeros((N, 3)), np.zeros((N, 2)), np.zeros((N, len(slides)))
        face, P = np.zeros((N, len(FACE))), np.zeros((N, len(pts), 3))
        frames, chans = solved[ci]
        for i, (O, ch) in enumerate(zip(frames, chans)):
            rf, rl = ch['root']
            root[i] = rf, rl
            o = O['root'][1]
            pp = O['pelvis'][1] - o
            pel[i] = pp[0], pp[2], -pp[1]
            for b, k in enumerate(rig.bones):
                par = rig.parent[k]
                R = O[k][0] if par is None else O[par][0].T @ O[k][0]
                x = quat(R if par else np.eye(3))
                if i and x @ q[i - 1, b] < 0:
                    x = -x
                q[i, b] = x
            sl[i] = [ch.get(s, 0.0) for s in slides]
            face[i] = c.face(i, FACE)
            r = points(rig, O, extra)
            for j, n in enumerate(pts):
                v = r[n] - o
                P[i, j] = -v[1], v[2], v[0]
            if not c.meta.get('low') and ch.get('air', 0) < .5:
                for s in 'lr':
                    if O[f'ball_{s}'][1][2] < -.03:
                        issues.append(f'{c.name}@{i}: foot_{s} {O[f"ball_{s}"][1][2]:.3f}')
        info.append(dict(name=c.name, frames=c.frames, loop=c.loop, blend=c.blend, offset=off, marks=c.marks, **c.meta))
        data = encode(q, pel, root, sl, face, P)
        off += len(data)
        blob.append(data)
    save(name, rig.bones, slides, pts, info, blob)
    print(f'{name}: {len(info)} clips, {sum(c["frames"] for c in info)} frames, {off / 1024:.0f} KB', *issues[:8], sep='\n  ' if issues else ' ')
    return clips


if __name__ == '__main__':
    for n in sys.argv[1:]:
        bake(n)
