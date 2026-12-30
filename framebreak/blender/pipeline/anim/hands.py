"""Closes every fighter's hands properly: fingers and thumb are solved against the real handle and against each other.

Writes hands.json: per fighter and pose, finger curls [index..pinky][3], splay, and the thumb (3x3 at its root in the right hand's frame, two curls).
usage: python3 anim/hands.py            (needs the fighters' working .blend files, see paths.py)
"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from anim.solver import Rig, rot
from paths import ASSETS, WORK

FING = ['index', 'middle', 'ring', 'pinky']
CANT, TILTS = 34, (-24, -12, 0, 12, 24)                       # the handle crosses the palm at this angle, and gives this much either way
SEAT = np.array([0, .085, .036])                              # where the handle lies in the hand (weapon_r)
HILT = (.0155, .0205)                                           # half thickness across the palm, half depth along the edge


def girth(name):
    """(radius, how far the flesh sits to the palm side of the bone) of every finger segment, and the height of the palm: from skin or glove."""
    bpy.ops.wm.open_mainfile(filepath=str(WORK / 'blend' / f'{name}.blend'))
    arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    out = {}
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        W = np.array(o.matrix_world)
        co = np.array([v.co for v in o.data.vertices]) @ W[:3, :3].T + W[:3, 3]
        for f in ['thumb'] + FING:
            for j in (1, 2, 3):
                g = o.vertex_groups.get(f'{f}_{j}_r')
                if not g:
                    continue
                ix = [v.index for v in o.data.vertices if any(x.group == g.index and x.weight > .7 for x in v.groups)]
                if len(ix) < 12:
                    continue
                b = arm.data.bones[f'{f}_{j}_r']
                M = np.linalg.inv(np.array(arm.matrix_world @ b.matrix_local))
                q = co[ix] @ M[:3, :3].T + M[:3, 3]
                q = q[(q[:, 1] > .15 * b.length) & (q[:, 1] < .85 * b.length)]
                if len(q) > 6:
                    lo, hi = np.percentile(q[:, 2], [4, 90])
                    out[f, j] = max(out.get((f, j), (0, 0)), (float(hi - lo) / 2, float(hi + lo) / 2))
        gs = [o.vertex_groups[k].index for k in ('hand_r',) if k in o.vertex_groups]
        if gs:
            M = np.linalg.inv(np.array(arm.matrix_world @ arm.data.bones['hand_r'].matrix_local))
            ix = [v.index for v in o.data.vertices if sum(x.weight for x in v.groups if x.group in gs) > .4]
            if ix:
                q = co[ix] @ M[:3, :3].T + M[:3, 3]
                out.setdefault('palm', []).append(q[(q[:, 2] > .004) & (q[:, 1] > .0)])
    out['palm'] = np.concatenate(out['palm'])
    return out


def seg(a, b, n=7):
    return a + (b - a) * np.linspace(0, 1, n)[:, None]


def apart(P, Q):
    """Least distance between two segments given as sampled points."""
    return float(np.sqrt(((P[:, None] - Q[None]) ** 2).sum(-1)).min())


class Hand:
    def __init__(self, rig, r, cant):
        self.rig, self.r = rig, r
        self.centre, g = SEAT, math.radians(cant)
        self.g = np.array([math.cos(g), math.sin(g), 0])
        self.side = np.array([-math.sin(g), math.cos(g), 0])

    def finger(self, f, c, splay):
        R = rot([0, 0, 1], self.rig.splay[f, 'r'] * splay) @ rot([1, 0, 0], c[0])
        p = self.rig.off[f'{f}_1_r']
        out = []
        for j in (1, 2, 3):
            if j > 1:
                p = p + R @ self.rig.off[f'{f}_{j}_r']
                R = R @ rot([1, 0, 0], c[j - 1])
            c = R[:, 2] * self.r.get((f, j), (.009, .005))[1]
            out.append(seg(p, p + R[:, 1] * self.rig.len[f'{f}_{j}_r']) + c)
        return out

    def thumb(self, x):
        T = self.root(x)
        p, R, out = self.rig.off['thumb_1_r'], T, []
        for j in (1, 2, 3):
            if j > 1:
                p = p + R @ self.rig.off[f'thumb_{j}_r']
                R = R @ self.rig.loc[f'thumb_{j}_r'] @ rot([1, 0, 0], x[j + 1])
            c = R[:, 2] * self.r.get(('thumb', j), (.011, .003))[1]
            out.append((seg(p, p + R[:, 1] * self.rig.len[f'thumb_{j}_r']) + c, R))
        return out

    def root(self, x):
        return self.rig.loc['thumb_1_r'] @ rot([0, 1, 0], x[2]) @ rot([0, 0, 1], x[1]) @ rot([1, 0, 0], x[0])

    def to_hilt(self, P, r):
        """Distance from the handle's surface (an oval bar) to a sampled segment of radius r; negative inside."""
        v = P - self.centre
        a, b = v @ self.side, v[:, 2]
        k = np.hypot(a / (HILT[1] + r), b / (HILT[0] + r))
        return (k - 1) * (HILT[0] + r)

    def palm(self, P, r):
        """How far a segment sinks into the palm; flesh gives 3 mm."""
        Q = self.r['palm']
        w = np.exp(-((P[:, None, :2] - Q[None, :, :2]) ** 2).sum(-1) / (2 * .006 ** 2))
        z = (w * Q[:, 2]).sum(1) / np.maximum(w.sum(1), 1e-9)
        return np.where((w.sum(1) > .6) & (P[:, 1] < .106), np.maximum(0, z - .003 + r - P[:, 2]), 0)


def search(cost, x, step, rounds=60, seed=1):
    """Plain pattern search with a few random kicks: small, steady, repeatable."""
    rng = np.random.default_rng(seed)
    x = np.array(x, float)
    best = cost(x)
    step = np.array(step, float)
    for r in range(rounds):
        moved = False
        for i in range(len(x)):
            for s in (1, -1):
                y = x.copy()
                y[i] += s * step[i]
                v = cost(y)
                if v < best - 1e-9:
                    x, best, moved = y, v, True
        for _ in range(8):
            y = x + rng.normal(size=len(x)) * step
            v = cost(y)
            if v < best - 1e-9:
                x, best, moved = y, v, True
        if not moved:
            step = step * .6
    return x, best


def solve(rig, r, pose, cant=CANT, near=None):
    H = Hand(rig, r, cant)
    rad = lambda f, j: r.get((f, j), (.009, 0))[0]
    curls, splay, segs = [], .12 if pose == 'grip' else 0.0, {}
    for i, f in enumerate(FING):
        def cost(c):
            S = H.finger(f, c, splay)
            e = 1.2 * (max(0, 28 - c[0]) / 10) ** 2 + (max(0, c[0] - 92) / 6) ** 2 + (max(0, c[1] - 108) / 6) ** 2 + (max(0, c[2] - 72) / 8) ** 2 + (max(0, 8 - c[2]) / 6) ** 2 + ((c[2] - .58 * c[1]) / 45) ** 2
            for j, P in enumerate(S):
                e += (H.palm(P, rad(f, j + 1)) / .011).max() ** 2
                if pose == 'grip':
                    d = H.to_hilt(P, rad(f, j + 1) * .92)
                    e += (np.maximum(0, -d) / .0012).max() ** 2 + (max(0, d.min()) / .003) ** 2
            if pose == 'fist':
                e += ((c[0] - 78) / 12) ** 2 + ((c[1] - 100) / 12) ** 2 + ((c[2] - 48) / 20) ** 2 + ((8 - c[0]) / 4 if c[0] < 8 else 0)
            return e
        first = near['curls'][i] if near else [60, 70, 40] if pose == 'grip' else [80, 98, 58]
        c, v = search(cost, first, [5, 5, 4] if near else [14, 14, 10])
        curls.append([round(float(a), 1) for a in c])
        segs[f] = H.finger(f, c, splay)

    def cost(x):
        S = H.thumb(x)
        e = (x[0] / 34) ** 2 * .25 + (x[1] / 26) ** 2 * .25 + (x[2] / 36) ** 2 * .25
        e += (max(0, abs(x[0]) - 45) / 6) ** 2 + (max(0, abs(x[1]) - 34) / 5) ** 2 + (max(0, abs(x[2]) - 50) / 6) ** 2
        e += (max(0, 8 - x[3]) / 6) ** 2 + (max(0, x[3] - 58) / 6) ** 2 + (max(0, 4 - x[4]) / 6) ** 2 + (max(0, x[4] - 66) / 6) ** 2
        for j, (P, R) in enumerate(S):
            t = rad('thumb', j + 1)
            if j == 2:
                e += (H.palm(P, t) / .004).max() ** 2
            if pose == 'grip':
                d = H.to_hilt(P, t)
                e += (np.maximum(0, -d) / .0015).max() ** 2 + ((max(0, d.min()) / .005) ** 2 if j else 0)
            for f in FING[:3]:
                for m, Q in enumerate(segs[f]):
                    e += (max(0, t + rad(f, m + 1) - .0015 - apart(P, Q)) / .0015) ** 2
        P3, R3 = S[2]
        tip = P3[4:]
        # the pad rests on the first two fingers, nail outward
        for f, m, w in (('index', 1, 1.0), ('middle', 1, 1.2)) if pose == 'fist' else (('middle', 2, .3), ('index', 1, .1)):
            e += w * (max(0, apart(tip, segs[f][m]) - (rad('thumb', 3) + rad(f, m + 1))) / .004) ** 2
        out = unit(np.array([.25, -.25, 1.0]))
        e += (1 + R3[:, 2] @ out) * 1.6                         # Z is the pad side: it faces the palm
        return e
    best = search(cost, near['x'], [4] * 5, 80) if near else min((search(cost, x0, [12, 12, 12, 12, 12], 80, s) for s, x0 in enumerate(([20, 0, -20, 25, 30], [30, 10, 10, 20, 40], [0, -10, -40, 40, 30], [25, -15, 30, 30, 30], [-15, 15, 0, 30, 40]))), key=lambda t: t[1])
    x, v = best
    S = H.thumb(x)
    gap = {f: round((apart(S[2][0], segs[f][2 if pose == 'grip' else 1]) - rad('thumb', 3) - rad(f, 3 if pose == 'grip' else 2)) * 1000, 1) for f in ('index', 'middle')}
    print(f"  {pose:5} fingers {curls}  thumb {x.round(0).tolist()} cost {v:.2f}, thumb to index/middle {gap} mm" + (f", thumb to handle {min(H.to_hilt(P, rad('thumb', j + 1)).min() for j, (P, _) in enumerate(S) if j) * 1000:.1f} mm" if pose == 'grip' else ''))
    return dict(x=[float(v) for v in x], curls=curls, splay=splay, root=H.root(x).round(5).tolist(), bend=[round(float(x[3]), 1), round(float(x[4]), 1)])


def unit(v):
    return v / np.linalg.norm(v)


if __name__ == '__main__':
    out = {}
    for n in ('ronin', 'outlaw', 'hunter', 'tempest'):
        rig = Rig(json.loads((ASSETS / 'fighters' / f'{n}.json').read_text()))
        r = girth(n)
        print(n, 'finger radius mm', {f'{k[0]}{k[1]}': [round(x * 1000, 1) for x in v] for k, v in r.items() if k != 'palm' and k[1] == 2}, 'palm mm', round(float(np.percentile(r['palm'][:, 2], 80)) * 1000, 1))
        out[n] = {'fist': solve(rig, r, 'fist')}
        if n == 'ronin':
            mid = solve(rig, r, 'grip')
            out[n]['grip'] = {0: mid}
            for way in ((-12, -24), (12, 24)):                   # each neighbour starts from the last, so the hand moves smoothly between them
                near = mid
                for t in way:
                    near = out[n]['grip'][t] = solve(rig, r, 'grip', CANT + t, near)
            out[n]['grip'] = [dict(tilt=t, **out[n]['grip'][t]) for t in TILTS]
    (Path(__file__).parent / 'hands.json').write_text(json.dumps(out))
