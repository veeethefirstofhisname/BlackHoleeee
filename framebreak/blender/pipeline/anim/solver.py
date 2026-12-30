"""Pose solver: readable key poses -> joint frames for every bone at 60 Hz.

Authoring space is the fighter's own: f forward, u up, l left, metres and degrees.
A key only lists the channels it changes; every channel interpolates on its own.

  root   (f, l)              travel of the whole fighter inside the clip
  hip    (f, u, l)           pelvis offset from standing height
  pelvis (yaw, pitch, roll)  + turns left, leans forward, leans left
  chest  (yaw, pitch, roll)  absolute, the spine distributes the difference
  head   (yaw, pitch, roll)  absolute gaze
  lh, rh (f, u, l)           wrist target measured from the midpoint between the shoulders
  le, re  swivel             + lifts the elbow outward
  lw, rw (roll, bend, dev)   0 thumb up, 90 palm down, -90 palm up; bend curls the wrist inward
  lf, rf (f, l, u, yaw, pitch)  sole on the floor; pitch > 0 lifts the heel, < 0 lifts the toes
  lk, rk  swivel             + opens the knee outward
  sword  (f, u, l, yaw, pitch, roll)   hilt target and blade direction; overrides rh (and lh when two-handed)
  two     0..1               left hand follows the hilt
  gl, gr  grip name          fist open relax grip claw blade point
  face   {name: weight}
  air     0..1               releases the feet from the floor and the pelvis from leg reach
  tuck    0..1               knees to chest: the feet follow the pelvis instead of the room (somersaults)
  anything else              extra scalar channels (ram_l, blade_r, ...)
"""
import json
import math
from pathlib import Path

import numpy as np

UP, FWD, LEFT = np.array([0, 0, 1.]), np.array([0, -1., 0]), np.array([1., 0, 0])
FINGERS = ['thumb', 'index', 'middle', 'ring', 'pinky']


def V(f=0, u=0, l=0):
    return np.array([l, -f, u], float)


def unit(v):
    return v / max(np.linalg.norm(v), 1e-12)


def rot(axis, deg):
    a = math.radians(deg)
    x, y, z = unit(np.asarray(axis, float))
    c, s = math.cos(a), math.sin(a)
    C = 1 - c
    return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s], [y * x * C + z * s, c + y * y * C, y * z * C - x * s], [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])


def euler(yaw, pitch, roll):
    return rot(UP, yaw) @ rot(LEFT, pitch) @ rot(-FWD, roll)


def frame(y, z):
    y = unit(y)
    x = unit(np.cross(y, z))
    return np.stack([x, y, np.cross(x, y)], 1)


def between(a, b):
    """Smallest rotation taking a to b."""
    a, b = unit(a), unit(b)
    c = np.cross(a, b)
    d = float(np.dot(a, b))
    if d < -.99995:
        return rot(UP if abs(a[2]) < .9 else LEFT, 180)
    K = np.array([[0, -c[2], c[1]], [c[2], 0, -c[0]], [-c[1], c[0], 0]])
    return np.eye(3) + K + K @ K / (1 + d)


def quat(m):
    t = np.trace(m)
    if t > 0:
        s = math.sqrt(t + 1) * 2
        q = [(m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, s / 4]
    else:
        i = int(np.argmax(np.diag(m)))
        j, k = (i + 1) % 3, (i + 2) % 3
        s = math.sqrt(max(1e-12, 1 + m[i, i] - m[j, j] - m[k, k])) * 2
        q = [0, 0, 0, 0]
        q[i] = s / 4
        q[j], q[k] = (m[j, i] + m[i, j]) / s, (m[k, i] + m[i, k]) / s
        q[3] = (m[k, j] - m[j, k]) / s
    q = np.array(q)
    return q / np.linalg.norm(q)


def matrix(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def slerp(a, b, t):
    """Between two rotation matrices."""
    p, q = quat(a), quat(b)
    d = float(p @ q)
    if d < 0:
        q, d = -q, -d
    if d > .9995:
        r = p + (q - p) * t
    else:
        w = math.acos(d)
        r = (math.sin((1 - t) * w) * p + math.sin(t * w) * q) / math.sin(w)
    return matrix(r / np.linalg.norm(r))


def ramp(a, b, x):
    """Smooth 0..1 as x goes from a to b (a may be larger than b)."""
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def vramp(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def across(v, n):
    """Unit part of v square to n."""
    p = v - n * float(v.dot(n))
    m = np.linalg.norm(p)
    return p / m if m > 1e-4 else unit(np.cross(n, UP if abs(n[2]) < .9 else LEFT))


def angle(a, b, n):
    """Signed angle from a to b about n, degrees. Both square to n."""
    return math.degrees(math.atan2(float(np.cross(a, b).dot(n)), float(a.dot(b))))


def wrap(a):
    return (a + 180) % 360 - 180


def settle(a, trust, loop, turn=0.0, lam=.35, mu=1.2):
    """Smooth a wrapped angle track (degrees) over a whole clip.

    Where the rule that made the angle is singular its trust is near zero, and the track there simply follows its
    neighbours: a limb passing straight overhead swings through instead of flipping. Ends of one-shot clips stay exact,
    so every clip still joins the next. turn: what a full loop adds to the angle when nothing else happens."""
    a, w = np.asarray(a, float), np.clip(np.asarray(trust, float), .004, 1)
    n = len(a)
    u, r = np.empty(n), a[0]
    for i in range(n):                                     # unwrap toward the last trustworthy value, not the last value
        u[i] = r + wrap(a[i] - r)
        r += (u[i] - r) * min(1.0, w[i] * 1.6)
    if loop:
        n -= 1
        drift = u[n] - u[0]
        t = np.arange(n) / n
        b, w = u[:n] - drift * t, w[:n]
        D1 = np.roll(np.eye(n), 1, 1) - np.eye(n)
        D2 = np.roll(np.eye(n), 1, 1) + np.roll(np.eye(n), -1, 1) - 2 * np.eye(n)
        x = np.linalg.solve(np.diag(w) + lam * D1.T @ D1 + mu * D2.T @ D2, w * b)
        return np.append(x + drift * t, x[0] + drift)
    w = w.copy()
    w[0] = w[-1] = 1e5
    D1 = np.diff(np.eye(n), axis=0)
    D2 = np.diff(np.eye(n), 2, axis=0) if n > 2 else np.zeros((1, n))
    return np.linalg.solve(np.diag(w) + lam * D1.T @ D1 + mu * D2.T @ D2, w * u)


def thread(C, move, loop):
    """Cheapest way through a clip: C[frame, choice] plus move[from, to] between frames. Ends of one-shot clips decide for themselves."""
    n = len(C)
    idx = list(range(n - 1)) * 2 + [n - 1] if loop else list(range(n))
    D, back = C[idx[0]].copy(), []
    if not loop:
        D[np.arange(len(D)) != int(C[0].argmin())] = 1e9
    for j in idx[1:]:
        t = D[:, None] + move
        b = t.argmin(0)
        back.append(b)
        D = t[b, np.arange(len(b))] + C[j]
    g = int(D.argmin()) if loop else int(C[-1].argmin())
    path = [g]
    for b in back[::-1]:
        path.append(int(b[path[-1]]))
    path = path[::-1]
    if not loop:
        return path
    m = (n - 1) // 2                                       # settled part of two laps: second half of the first, first half of the second
    out = [path[n - 1 + i] if i < m else path[i] for i in range(n - 1)]
    return out + [out[0]]


def glide(axis, d, trust, loop, extra=None):
    """The same for a direction that must stay square to a moving axis: measured in a frame carried along the axis' path."""
    n = len(axis)
    ref = [d[0]]
    for i in range(1, n):
        ref.append(across(between(axis[i - 1], axis[i]) @ ref[-1], axis[i]))
    a = np.array([angle(ref[i], d[i], axis[i]) for i in range(n)])
    if extra is not None:
        a = a + extra
    x = settle(a, trust, loop)
    return [across(rot(axis[i], x[i]) @ ref[i], axis[i]) for i in range(n)]


def clasp(blade, edge, cant, s, spin, tilt):
    """A hand round the hilt, which crosses the palm on a diagonal. spin and tilt are the slack a real grip has."""
    g = math.radians(cant + tilt)
    ed = rot(blade, spin) @ edge
    hx, hy = math.cos(g) * blade - math.sin(g) * ed, math.cos(g) * ed + math.sin(g) * blade
    hx = hx if s == 'r' else -hx
    return np.stack([hx, hy, np.cross(hx, hy)], 1)


# -- grips: (proximal, middle, tip) curl and splay for the four fingers; thumb (oppose, curl1, curl2)
GRIPS = {
    'fist': ([82, 96, 62], 0.0, (34, 34, 52)),
    'open': ([4, 6, 4], 1.0, (-6, 2, 2)),
    'relax': ([24, 30, 18], .4, (8, 12, 12)),
    'grip': ([66, 78, 46], .1, (40, 24, 30)),
    'claw': ([14, 52, 40], 1.15, (4, 24, 34)),
    'blade': ([2, 3, 2], -.2, (18, 16, 20)),
    'cup': ([26, 22, 14], .1, (22, 14, 12)),
    'point': ([78, 92, 60], 0.0, (30, 30, 46)),
}


BODIES = json.load(open(__file__.rsplit('/', 1)[0] + '/bodies.json'))
HANDS = json.loads((Path(__file__).parent / 'hands.json').read_text()) if (Path(__file__).parent / 'hands.json').exists() else {}
TORSO = ('pelvis', 'spine_1', 'spine_2', 'chest')
STAR = np.array(((1, 0, 0, 0), (-1, 0, 0, 0), (0, 1, 0, 0), (0, -1, 0, 0), (0, 0, 1, 0), (0, 0, -1, 0), (.7, -.7, 0, 0), (-.7, -.7, 0, 0), (0, -.7, -.7, 0), (0, -.7, .7, 0), (0, 0, 0, 1), (0, 0, 0, -1), (0, -.7, 0, .7), (0, -.7, 0, -.7)), float)
SPINS = (0, -35, 35, -65, 65)                           # ways round the handle to try for the pommel hand
NEED, WEIGH = np.array([.030, .042, .048, .046, .042, .038]), np.array([.4, .8, 1, 1.2, 1.2, 1])     # clearance along the arm
SPREAD = .152                                            # palm to palm along the hilt: right hand under the guard, left on the end of the handle
EASE = {'l': -85.0, 'r': 10.0}                            # where each hand sits round the handle when the wrist is at rest (degrees; measured over every clip)
KEEP = .070                                              # a wrist keeps this far from the clothes, so the fist in front of it does too


class Rig:
    def __init__(self, path, lock_wrist=0.0):
        d = json.load(open(path)) if isinstance(path, (str, bytes)) or hasattr(path, 'read_text') else path
        self.name = d['name']
        self.order = d['order']
        B = d['bones']
        self.parent = {k: B[k]['parent'] for k in self.order}
        self.head = {k: np.array(B[k]['head']) for k in self.order}
        self.tail = {k: np.array(B[k]['tail']) for k in self.order}
        self.rot = {k: np.array(B[k]['rot']) for k in self.order}
        self.len = {k: B[k]['length'] for k in self.order}
        # drop simulated chains: they never appear in clips
        sim = {b for c in d['chains'] for b in c['bones']}
        self.bones = [k for k in self.order if k not in sim]
        self.off = {k: self.rot[p].T @ (self.head[k] - self.head[p]) for k, p in self.parent.items() if p}
        self.loc = {k: self.rot[p].T @ self.rot[k] for k, p in self.parent.items() if p}
        self.hip = self.head['pelvis'][2]
        self.lock_wrist = lock_wrist
        self.body, self.turns, self.ask = BODIES.get(self.name), {}, None
        self.hands, self.warm, self.fan = {}, None, np.arange(16) * (2 * math.pi / 16)
        self.span = {s: self.len[f'upperarm_{s}'] + self.len[f'lowerarm_{s}'] for s in 'lr'}
        self.reach = {s: self.len[f'thigh_{s}'] + self.len[f'calf_{s}'] for s in 'lr'}
        self.foot0, self.ball0, self.ankle = {}, {}, {}
        for s in 'lr':
            y = self.rot[f'foot_{s}'][:, 1]
            yaw = math.degrees(math.atan2(y[0], -y[1]))
            U = rot(UP, -yaw)
            self.foot0[s] = U @ self.rot[f'foot_{s}']
            self.ball0[s] = frame(FWD, UP)
            a, b = self.head[f'foot_{s}'], self.head[f'ball_{s}']
            self.ankle[s] = (a[2], U @ (b - a))
        self.splay = {}
        for s in 'lr':
            for n in FINGERS[1:]:
                y = self.rot[f'hand_{s}'].T @ self.rot[f'{n}_1_{s}'][:, 1]
                self.splay[n, s] = math.degrees(math.atan2(-y[0], y[1]))

    # -- arms live around a body ------------------------------------------
    def outside(self, O, P, head=True):
        """Distance of points (.., 3) from the clothed torso and the head; negative inside."""
        P = np.asarray(P, float)
        best = np.full(P.shape[:-1], 9.0)
        for b in TORSO:
            R, o = O[b]
            hw, front, back = self.body[b]
            q = (P - o) @ R
            y, z = q[..., 1], q[..., 2] - (front - back) / 2
            rho = np.sqrt((q[..., 0] / hw) ** 2 + (z / ((front + back) / 2)) ** 2)
            d = (1 - 1 / np.maximum(rho, 1e-3)) * np.hypot(q[..., 0], z)
            over = np.maximum(np.maximum(-y, y - self.len[b]), 0)
            best = np.minimum(best, np.where(over > .05, 9, np.where(d > 0, np.hypot(d, over), d)))
        if head:
            R, o = O['head']
            *c, r = self.body['head']
            best = np.minimum(best, np.linalg.norm(P - (o + R @ np.array(c)), axis=-1) - r)
        return best

    def room(self, O, ahead, wrists, shoulders, spans, least):
        """How far the hands must move out for the wrists to clear the body and the elbows to open: smallest step along `ahead`."""
        k = np.arange(35) * .01
        ok = np.ones(35, bool)
        for w, a, n in zip(wrists, shoulders, spans):
            q = w + ahead * k[:, None]
            ok &= self.outside(O, q) >= KEEP
            if w[2] <= a[2] + .06:
                ok &= np.linalg.norm(q - a, axis=1) >= least * n
        return float(k[ok.argmax()]) if ok.any() else .34

    @staticmethod
    def wrist(R, y):
        """Bend toward the palm and tilt toward the thumb side of X that puts the forearm on y, degrees."""
        q = R.T @ y
        return math.degrees(math.atan2(-q[2], max(q[1], .05))), math.degrees(math.atan2(q[0], max(q[1], .05)))

    def holds(self, O, H, ahead, s, bar, cant, palm, sh, swivel, loose):
        """Cost of every way this hand can sit on the bar (turn round it, tilt across the palm), each with its best elbow."""
        blade, edge, grip = bar
        if (s, cant) not in self.turns:
            T = [(EASE[s] + a, b) for a in range(-90, 91, 10) for b in range(-24, 25, 8)]
            self.turns[s, cant] = np.array(T, float), np.stack([clasp(np.array([1., 0, 0]), np.array([0, 1., 0]), cant, s, a, b) for a, b in T])
        T, L = self.turns[s, cant]
        R = np.stack([blade, edge, np.cross(blade, edge)], 1) @ L
        return self.strain(O, H, ahead, s, grip - R @ palm, R, sh, swivel, (20, 12, 14, 8)) + ((T[:, 0] - EASE[s]) / loose) ** 2 + (T[:, 1] / 30) ** 2

    def shoulder(self, chest, s, T, sh):
        """The collarbone follows the reach a little: its rotation, its root, and the shoulder joint."""
        cr, cp = chest
        c0 = cp + cr @ self.off[f'clavicle_{s}']
        R0 = cr @ self.loc[f'clavicle_{s}']
        v = T - sh
        m = np.linalg.norm(v)
        far = min(1.0, max(0.0, (m - .30 * self.span[s]) / (.7 * self.span[s])))
        Rc = between(R0[:, 1], unit(R0[:, 1] * self.len[f'clavicle_{s}'] + v / max(m, 1e-9) * (.020 + .055 * far))) @ R0
        return Rc, c0, c0 + Rc @ self.off[f'upperarm_{s}']

    @staticmethod
    def rule(H, S, swivel, n):
        """Where an elbow goes when nothing else matters: down, a little back and out. Returns the direction and how far to trust it."""
        pole = rot(H @ FWD, -swivel * S) @ (H @ unit(V(-.42, -1.0, .52 * S)))
        ref = H @ unit(V(1, -.25, 0))
        k = float(n.dot(ref))
        pa, pb = across(between(ref, n) @ pole, n), across(pole, n)          # carried with the arm; simply hanging, for an arm behind the back
        back = ramp(-.35, -.75, k)
        arc = angle(pa, pb, n)
        sure = (1 - back) * ramp(.05, .5, 1 + k) + back * ramp(.02, .3, 1 - float(pole.dot(n)) ** 2)
        return across(rot(n, arc * back) @ pa, n), sure * (1 - 3.6 * back * (1 - back) * abs(arc) / 180)

    def strain(self, O, H, ahead, s, T, hand, sh, swivel=0.0, ease=(46, 14, 32, 9)):
        """How hard it is for one arm to put its hand in each of these poses (T: k wrists, hand: k hand frames).
        The cost of the best elbow (same rules as `elbows`), plus reaching too far or folding too tight."""
        S = 1 if s == 'l' else -1
        A, B = self.len[f'upperarm_{s}'], self.len[f'lowerarm_{s}']
        dot = lambda a, b: (a * b).sum(-1)
        norm = lambda a: np.sqrt((a * a).sum(-1))
        # shoulder joint, as the collarbone follows the reach
        cr, cp = O['chest']
        c0, R0 = cp + cr @ self.off[f'clavicle_{s}'], cr @ self.loc[f'clavicle_{s}']
        v = T - sh
        m = norm(v)[:, None]
        far = np.clip((m - .30 * self.span[s]) / (.7 * self.span[s]), 0, 1)
        y0, w = R0[:, 1], R0[:, 1] * self.len[f'clavicle_{s}'] + v / np.maximum(m, 1e-9) * (.020 + .055 * far)
        w = w / norm(w)[:, None]
        u = R0 @ self.off[f'upperarm_{s}']
        x = np.cross(y0, w)
        a = c0 + u + np.cross(x, u) + np.cross(x, np.cross(x, u)) / (1 + w @ y0)[:, None]
        # reach
        v = T - a
        d = norm(v)
        far, near = np.maximum(0, d - .955 * (A + B)), np.maximum(0, .56 * (A + B) - d) * vramp(a[:, 2] + .16, a[:, 2] - .02, T[:, 2])
        dd = np.minimum(np.maximum(d, abs(A - B) + .04), .996 * (A + B))
        n = v / np.maximum(d, 1e-6)[:, None]
        x0 = (A * A - B * B + dd * dd) / (2 * dd)
        h = np.sqrt(np.maximum(A * A - x0 * x0, 0))
        W = a + n * dd[:, None]
        # the plain elbow rule
        pole = rot(H @ FWD, -swivel * S) @ (H @ unit(V(-.42, -1.0, .52 * S)))
        fw = H @ unit(V(1, -.25, 0))
        k = n @ fw
        x = np.cross(fw, n)
        q = pole + np.cross(x, pole) + np.cross(x, np.cross(x, pole)) / np.maximum(1 + k, 1e-3)[:, None]
        sq = lambda q: (lambda r: r / np.maximum(norm(r), 1e-6)[:, None])(q - n * dot(q, n)[:, None])
        pa, pb = sq(q), sq(np.broadcast_to(pole, n.shape))
        back = vramp(-.35, -.75, k)
        arc = np.arctan2(dot(np.cross(pa, pb), n), dot(pa, pb))
        sure = (1 - back) * vramp(.05, .5, 1 + k) + back * vramp(.02, .3, 1 - (n @ pole) ** 2)
        sure = sure * (1 - 3.6 * back * (1 - back) * np.abs(arc) / math.pi)
        t = arc * back
        ref = pa * np.cos(t)[:, None] + np.cross(n, pa) * np.sin(t)[:, None]
        # every elbow direction at once
        psi = self.fan
        N = n[:, None]
        p = np.cos(psi)[None, :, None] * ref[:, None] + np.sin(psi)[None, :, None] * np.cross(n, ref)[:, None]
        aa, WW = a[:, None], W[:, None]
        e = aa + N * x0[:, None, None] + p * h[:, None, None]
        y2 = WW - e
        y2 = y2 / norm(y2)[..., None]
        X = -np.cross(np.broadcast_to(N, p.shape), p)
        Z = np.cross(X, y2)
        off = np.degrees((psi + math.pi) % (2 * math.pi) - math.pi)
        cost = (off / 46) ** 2 * (sure * np.minimum(1, h / .07))[:, None]
        pts = np.stack([aa + (e - aa) * .55, aa + (e - aa) * .8, e, e + (WW - e) * .3, e + (WW - e) * .6, e + (WW - e) * .85], 2)
        cost += ((np.maximum(0, NEED - self.outside(O, pts)) / .014 * WEIGH) ** 2).sum(-1)
        cost += (np.maximum(0, e[..., 2] - aa[..., 2] + .03) / .05) ** 2 * vramp(.12, -.10, T[:, 2] - a[:, 2])[:, None] * (1 - min(1, abs(swivel) / 60))
        cost += (np.maximum(0, -(e - aa) @ ahead - .10) / .05) ** 2 * vramp(.0, .16, (W - a) @ ahead)[:, None]
        q = np.einsum('kpi,kij->kpj', y2, hand)
        flex, dev = np.degrees(np.arctan2(-q[..., 2], np.maximum(q[..., 1], .05))), np.degrees(np.arctan2(q[..., 0], np.maximum(q[..., 1], .05)))
        cost += (np.maximum(0, np.abs(flex) - ease[0]) / ease[1]) ** 2 + (np.maximum(0, np.abs(dev) - ease[2]) / ease[3]) ** 2 + (q[..., 1] < .2) * 12
        z, z0 = hand[:, None, :, 2], (self.loc[f'hand_{s}'] if self.parent[f'hand_{s}'] == f'lowerarm_{s}' else self.loc[f'lowerarm_twist_{s}'])[:, 2]
        tw = np.degrees(np.arctan2(dot(z, X), dot(z, Z)) - math.atan2(z0[0], z0[2]))
        cost += (np.maximum(0, np.abs((tw + 180) % 360 - 180) - 66) / 18) ** 2
        out = self.outside(O, np.stack([T, T + hand[:, :, 1] * .08], 1))
        return cost.min(1) + (far / .012) ** 2 + (near / .03) ** 2 + ((np.maximum(0, KEEP - out) / .02) ** 2).sum(1)

    def place(self, O, H, ahead, hilt, blade, edge, cant, palms, two, sh, swivel):
        """Shift of the hilt that lets human arms hold the blade where it points. Small moves are free, large ones are not."""
        near = self.warm

        rest = {q: np.stack([clasp(blade, edge, cant, q, EASE[q] + x, 0) for x in ((0,) if q == 'r' else SPINS)]) for q in 'lr'}
        K = np.array([[0, -blade[2], blade[1]], [blade[2], 0, -blade[0]], [-blade[1], blade[0], 0]])

        def cost(M):
            """Rows of (metres x 3, blade roll / 400 degrees)."""
            turn = M[:, 3] * 400
            c = (M[:, :3] ** 2).sum(1) / .0145 + (turn / 26) ** 2 + (np.maximum(0, np.abs(turn) - 34) / 5) ** 2
            if near is not None:
                c += np.minimum(6, ((M - near) ** 2).sum(1) / .010)
            r = np.radians(turn)[:, None, None]
            Q = np.eye(3) + np.sin(r) * K + (1 - np.cos(r)) * (K @ K)
            h, R = hilt + M[:, :3], Q @ rest['r'][0]
            c += (np.maximum(0, .015 - h[:, 2] - min(0, blade[2]) * .80) / .02) ** 2      # the point stays above the floor
            c += self.strain(O, H, ahead, 'r', h - R @ palms['r'], R, sh['r'], swivel['r'])
            if two > .35:
                R = np.einsum('kij,sjl->ksil', Q, rest['l']).reshape(-1, 3, 3)
                g = np.repeat(h - blade * SPREAD, len(SPINS), 0) - R @ palms['l']
                l = self.strain(O, H, ahead, 'l', g, R, sh['l'], swivel['l']).reshape(-1, len(SPINS)) + (np.array(SPINS) / 60) ** 2
                c += two * l.min(1)
            return c

        def walk(best):
            val = float(cost(best[None])[0])
            for step in (.10, .05, .022):
                for _ in range(4):
                    tries = best + STAR * step
                    vals = cost(tries)
                    i = int(np.argmin(vals))
                    if vals[i] >= val - 1e-3:
                        break
                    best, val = tries[i], float(vals[i])
            return val, best
        val, best = walk(np.zeros(4) if near is None else near.copy())
        if near is not None and val > 1.2:                    # not good: look again from the pose as drawn
            other = walk(np.zeros(4))
            if other[0] < val:
                val, best = other
        self.warm = best
        return best

    def elbows(self, k, psi):
        """Cost of elbow directions psi (radians about the arm's axis from k.ref): what a body can do, and would."""
        n, ref = k['n'], k['ref']
        cs, sn = np.cos(psi)[:, None], np.sin(psi)[:, None]
        p = cs * ref + sn * np.cross(n, ref)
        e = k['a'] + n * k['x0'] + p * k['h']
        y2 = k['T'] - e
        y2 = y2 / np.linalg.norm(y2, axis=1, keepdims=True)
        X = -np.cross(n, p)
        Z = np.cross(X, y2)
        bent = min(1.0, k['h'] / .07)                         # a straight arm has no elbow to argue about
        off = np.degrees((psi - k['rule'] + math.pi) % (2 * math.pi) - math.pi)
        cost = (off / 46) ** 2 * k['sure'] * bent
        # the arm goes round the body, never through it
        a = k['a']
        pts = np.stack([a + (e - a) * .55, a + (e - a) * .8, e, e + (k['T'] - e) * .3, e + (k['T'] - e) * .6, e + (k['T'] - e) * .85], 1)
        cost += ((np.maximum(0, NEED - self.outside(k['O'], pts)) / .014 * WEIGH) ** 2).sum(1)
        # elbows hang below the shoulder unless the hand is up, and stay out of the small of the back while the hands work in front
        low = ramp(.12, -.10, k['T'][2] - a[2]) * (1 - min(1, abs(k.get('swivel', 0)) / 60))      # a hook is thrown with the elbow up on purpose
        cost += (np.maximum(0, e[:, 2] - a[2] + .03) / .05) ** 2 * low
        reach = float((k['T'] - a).dot(k['ahead']))
        cost += (np.maximum(0, -(e - a) @ k['ahead'] - .10) / .05) ** 2 * ramp(.0, .16, reach)
        if k['hand'] is not None:                            # gripping something: the wrist has to manage what is left over
            q = y2 @ k['hand']
            flex, dev = np.degrees(np.arctan2(-q[:, 2], np.maximum(q[:, 1], .05))), np.degrees(np.arctan2(q[:, 0], np.maximum(q[:, 1], .05)))
            g = k.get('give', 0)                             # planning: the grip will give a little later
            cost += (np.maximum(0, np.abs(flex) - 30 - 16 * g) / 14) ** 2 + (np.maximum(0, np.abs(dev) - 18 - 14 * g) / 9) ** 2 + (q[:, 1] < .2) * 12
            z = np.broadcast_to(k['hand'][:, 2], y2.shape)
        else:                                                # an open hand turns with its forearm
            c = np.cross(k['fwd'], y2)
            d = (y2 @ k['fwd'])[:, None]
            up = np.broadcast_to(k['up'], y2.shape)
            th = up + np.cross(c, up) + np.cross(c, np.cross(c, up)) / np.maximum(1 + d, .05)
            palm = np.cross(y2, th) * k['S']
            r = math.radians(k['roll'] * k['S'])
            z = palm * math.cos(r) + np.cross(y2, palm) * math.sin(r)
        tw = np.degrees(np.arctan2((z * X).sum(1), (z * Z).sum(1))) - k['tw0']
        tw = np.abs((tw + 180) % 360 - 180)
        cost += (np.maximum(0, tw - 66) / 18) ** 2
        return cost, p

    def choose(self, K, loop):
        """The best elbow path through a whole clip (dynamic programming over directions), as unit vectors."""
        G = 40
        grid = np.arange(G) * (2 * math.pi / G) - math.pi
        idx = list(range(len(K)))
        if loop:
            idx = idx[:-1] * 2 + [len(K) - 1]
        ref = K[0]['p']
        cost, dirs = [], []
        for j, i in enumerate(idx):
            k = K[i]
            if j:
                ref = between(K[idx[j - 1]]['n'], k['n']) @ ref
            ref = across(ref, k['n'])
            k = {**k, 'ref': ref, 'rule': math.radians(angle(ref, k['p'], k['n']))}
            c, p = self.elbows(k, grid)
            cost.append(c), dirs.append(p)
        gap = np.abs((grid[:, None] - grid[None] + math.pi) % (2 * math.pi) - math.pi)
        move = (np.degrees(gap) / 13) ** 2 * .55
        D, back = cost[0].copy(), []
        if not loop:                                         # ends depend on their own pose only, so clips keep joining
            D[np.arange(G) != int(cost[0].argmin())] = 1e9
        for j in range(1, len(idx)):
            t = D[:, None] + move
            b = t.argmin(0)
            back.append(b)
            D = t[b, np.arange(G)] + cost[j]
        g = int(D.argmin()) if loop else int(cost[-1].argmin())
        path = [g]
        for b in back[::-1]:
            path.append(int(b[path[-1]]))
        path = path[::-1]
        out = [None] * len(K)
        n = len(K) - 1
        for j, i in enumerate(idx):
            if not loop or j >= n // 2:
                out[i] = dirs[j][path[j]]
        for j, i in enumerate(idx):                          # loops: first half of the first lap comes from the second
            if out[i] is None:
                out[i] = dirs[j][path[j]]
        if loop:
            out[n] = out[0]
        return out

    # -- one frame --------------------------------------------------------
    def solve(self, c, fix=None):
        """c: channel dict -> {bone: (R, p)}

        fix: limb rolls settled over the whole clip (see perform). What each rule wanted, and how far to trust it, goes to self.log."""
        O, fix, log = {}, fix or {}, {}
        self.log = log
        rf, rl = c['root']
        O['root'] = (self.rot['root'], V(rf, 0, rl))
        base = np.stack([LEFT, UP, FWD], 1)
        P = euler(*c['pelvis']) @ base
        C = euler(*c['chest']) @ base
        Hd = euler(*c['head']) @ base
        air = c.get('air', 0.0)
        hf, hu, hl = c['hip']
        pel = V(rf + hf, self.hip + hu, rl + hl)

        feet = {}
        for s in 'lr':
            f, l, u, yaw, pitch = c[s + 'f']
            ah, ball = self.ankle[s]
            Y = rot(UP, yaw)
            flat = V(rf + f, ah + u, rl + l)
            R = Y @ rot(LEFT, pitch) @ self.foot0[s]
            if pitch >= 0:                                  # roll over the ball
                b = flat + Y @ ball
                a = b - Y @ rot(LEFT, pitch) @ ball
                T = Y @ rot(LEFT, max(0.0, pitch * (air * .55))) @ self.ball0[s]
            else:                                           # rock on the heel
                h = np.array([0, .055, -ah * .92])
                a = flat + Y @ h - Y @ rot(LEFT, pitch) @ h
                T = Y @ rot(LEFT, pitch) @ self.ball0[s]
            feet[s] = (a, R, T, Y)
        hipoff = {s: self.off[f'thigh_{s}'] for s in 'lr'}
        if air < 1:                                         # keep both soles reachable
            drop = 0.0
            for s in 'lr':
                h = pel + P @ hipoff[s]
                a = feet[s][0]
                d2 = (h[0] - a[0]) ** 2 + (h[1] - a[1]) ** 2
                m = (self.reach[s] * .9985) ** 2
                top = a[2] + math.sqrt(max(m - d2, .01))
                drop = min(drop, top - h[2])
            pel = pel + UP * drop * (1 - air)
        tk = c.get('tuck', 0.0)
        if tk > 0:
            W = P @ base.T                                   # turns the room's axes into the pelvis' own
            for s, S in (('l', 1), ('r', -1)):
                a, R, T, Y = feet[s]
                at = pel + P @ (hipoff[s] + np.array([S * .035, -.41, .35]) * self.reach[s])
                feet[s] = (a + (at - a) * tk, slerp(R, W @ rot(LEFT, 46) @ self.foot0[s], tk), slerp(T, W @ rot(LEFT, 40) @ self.ball0[s], tk), Y)
        O['pelvis'] = (P, pel)
        Q = {'pelvis': P, 'spine_1': slerp(P, C, .30), 'spine_2': slerp(P, C, .68), 'chest': C}
        Q['neck'] = slerp(C, Hd, .42)
        Q['head'] = Hd
        for k in ('spine_1', 'spine_2', 'chest', 'neck', 'head'):
            pr, pp = O[self.parent[k]]
            O[k] = (Q[k], pp + pr @ self.off[k])
        gy, gp = c.get('eyes', (0, 0))
        for s in 'lr':
            hr, hp = O['head']
            R = euler(0, 0, 0) @ hr @ self.loc[f'eye_{s}'] @ rot([0, 0, 1], gy) @ rot([1, 0, 0], -gp)
            O[f'eye_{s}'] = (R, hp + hr @ self.off[f'eye_{s}'])

        # -- arms
        cr, cp = O['chest']
        sh = {s: cp + cr @ (self.off[f'clavicle_{s}'] + self.loc[f'clavicle_{s}'] @ self.off[f'upperarm_{s}']) for s in 'lr'}
        mid = (sh['l'] + sh['r']) / 2
        ye = c['chest'][0] * .6 + c['pelvis'][0] * .4
        over = ramp(-.1, -.7, C[2, 1])                        # upside down, elbows and hands answer to the chest, not to the room
        H = slerp(rot(UP, ye), euler(*c['chest']), over) if over > 0 else rot(UP, ye)
        H2 = slerp(rot(UP, ye * .5), euler(*c['chest']), over) if over > 0 else rot(UP, ye * .5)
        flat = C[:, 2] * (1, 1, 0)
        ahead = unit(flat) if np.linalg.norm(flat) > .3 else H @ FWD
        heart = cp + cr @ np.array([0, 0, .06])

        def away(q):
            """Level direction out of the body through q; straight ahead when q is over the breastbone."""
            v = (q - heart) * (1, 1, 0)
            m = np.linalg.norm(v)
            return unit(v / max(m, 1e-6) * min(1, m / .12) + ahead * .8)
        want, orient, hold = {}, {}, {}
        sw = c.get('sword')
        two = c.get('two', 0.0) if sw is not None else 0.0
        if sw is not None:
            f, u, l, yaw, pitch, roll = sw
            in_, koi = c.get('sheath', 0.0), c.get('koi', 0.0)   # blade on the scabbard's line; left hand round the scabbard's mouth
            blade = euler(yaw, 0, 0) @ rot(LEFT, -pitch) @ FWD
            side = euler(yaw, 0, 0) @ LEFT
            move = fix.get('place', np.zeros(4)) * (1 - in_)
            edge = rot(blade, roll + move[3] * 400) @ unit(np.cross(side, blade))                        # roll 0: edge down
            palm_r = self.off['weapon_r']
            palms = {'r': palm_r, 'l': palm_r * (-1, 1, 1)}
            cant = c.get('cant', 34.0)
            hilt = mid + V(f, u, l)
            if self.ask == 'place':
                log['place'] = self.place(O, H, ahead, hilt, blade, edge, cant, palms, two, sh, {q: c.get(q + 'e', 0.0) for q in 'lr'}) if in_ < .5 else np.zeros(4)
            hilt = hilt + move[:3]
            if max(in_, koi) > 0:
                pr, pp = O['pelvis']
                Rs, mouth = rot(pr[:, 1], -c.get('swing', 0.0)) @ pr @ self.loc['saya'], pp + pr @ self.off['saya']      # the left hand can swing the scabbard out
                O['saya'] = (Rs, mouth)
                F = slerp(frame(blade, edge), Rs, c.get('inline', 0.0))        # in line with the scabbard
                blade, edge = F[:, 1], F[:, 2]
                hilt = hilt * (1 - in_) + in_ * (mouth - blade * (.088 + c.get('drawn', 0.0)))      # the blade runs through the left hand, `drawn` metres past the guard
            O['weapon_r'] = (frame(blade, edge), hilt)
            bar = {'r': (blade, edge, hilt), 'l': (blade, edge, hilt - blade * SPREAD)}
            grip_l = [(two, bar['l'])]
            if koi > 0:
                grip_l.append((koi, (-Rs[:, 1], -Rs[:, 2], mouth + Rs[:, 1] * .055)))      # from outside, fingers under, thumb by the guard
                if koi > two:
                    bar['l'] = grip_l[1][1]
            slack = {s: fix.get('slack_' + s, (EASE[s], 0)) for s in 'lr'}
            hold = {s: clasp(bar[s][0], bar[s][1], cant, s, *slack[s]) for s in 'lr'}
            if self.ask == 'hold':
                for q in 'lr':
                    log['hold_' + q] = self.holds(O, H, ahead, q, bar[q], cant, palms[q], sh[q], c.get(q + 'e', 0.0), 60 if q == 'l' else 42 + 50 * min(1, in_ * 2))
            want['r'], orient['r'] = hilt - hold['r'] @ palms['r'], hold['r']
            free = mid + V(*c['lh'])
            free = free + away(free) * fix.get('push_l', 0.0)
            full = max(1.0, two + koi)
            want['l'] = (1 - (two + koi) / full) * free + sum(w / full * (g[2] - clasp(g[0], g[1], cant, 'l', *slack['l']) @ palms['l']) for w, g in grip_l if w > 0)
            orient['l'] = (hold['l'], abs(two - koi))
        for s in 'lr':                                        # an open hand keeps clear of the body too
            if not (s == 'r' and sw is not None):
                q = mid + V(*c[s + 'h'])
                log['push_' + s] = self.ask == 'room' and self.room(O, away(q), [q], [sh[s]], [self.span[s]], .40)
        for s, S in (('l', 1), ('r', -1)):
            T = want.get(s)
            if T is None:
                T = mid + V(*c[s + 'h'])
                T = T + away(T) * fix.get('push_' + s, 0.0)
            Rc, c0, a = self.shoulder(O['chest'], s, T, sh[s])
            O[f'clavicle_{s}'] = (Rc, c0)
            A, B = self.len[f'upperarm_{s}'], self.len[f'lowerarm_{s}']
            v = T - a
            d = np.linalg.norm(v)
            lim = (A + B) * .9965
            soft = .05 * (A + B)
            if d > lim - soft:                              # ease into full extension instead of snapping straight
                d2 = lim - soft + soft * (1 - math.exp(-(d - lim + soft) / soft))
            else:
                d2 = max(d, abs(A - B) * 1.05 + .03)
            n = v / max(d, 1e-6)
            T = a + n * d2
            p, sure = self.rule(H, S, c.get(s + 'e', 0.0), n)
            x0 = (A * A - B * B + d2 * d2) / (2 * d2)
            h = math.sqrt(max(A * A - x0 * x0, 0))
            roll, bend, dev = c.get(s + 'w', (0, 0, 0))
            grips = s in orient and (s == 'r' or orient['l'][1] > .5)
            z0 = (self.loc[f'hand_{s}'] if self.parent[f'hand_{s}'] == f'lowerarm_{s}' else self.loc[f'lowerarm_twist_{s}'])[:, 2]
            log['arm_' + s] = dict(n=n, p=p, sure=sure, a=a, x0=x0, h=h, T=T, O=O, ahead=ahead, swivel=c.get(s + 'e', 0.0), hand=hold[s] if grips else None, fwd=H2 @ FWD, up=H2 @ UP, S=S, roll=roll, tw0=math.degrees(math.atan2(z0[0], z0[2])))
            p = across(fix['arm_' + s], n) if 'arm_' + s in fix else p
            e = a + n * x0 + p * h
            hinge = -unit(np.cross(n, p))
            y1, y2 = unit(e - a), unit(T - e)
            Ru = np.stack([hinge, y1, np.cross(hinge, y1)], 1)
            Rf = np.stack([hinge, y2, np.cross(hinge, y2)], 1)
            O[f'upperarm_{s}'], O[f'lowerarm_{s}'] = (Ru, a), (Rf, e)
            # hand
            fwd = H2 @ FWD
            k = float(fwd.dot(y2))
            ta = across(between(fwd, y2) @ (H2 @ UP), y2)
            tb = across(between(H2 @ -UP, y2) @ between(fwd, H2 @ -UP) @ (H2 @ UP), y2)
            back = ramp(-.6, -.92, k)
            arc = angle(ta, tb, y2)
            thumb = across(rot(y2, arc * back) @ ta, y2)
            log['thumb_' + s] = (y2, thumb, ((1 - back) * ramp(.04, .4, 1 + k) + back * ramp(.04, .4, 1 + float((H2 @ -UP).dot(y2)))) * (1 - 3.6 * back * (1 - back) * abs(arc) / 180))
            thumb = across(fix['thumb_' + s], y2) if 'thumb_' + s in fix else thumb
            palm = np.cross(y2, thumb) * S                  # neutral: palm faces the midline
            zz = rot(y2, roll * S) @ palm
            Rh = frame(y2, zz)
            Rh = Rh @ rot([1, 0, 0], bend) @ rot([0, 0, 1], dev * S)
            if s in orient:
                if s == 'r':
                    Rh = orient['r']
                else:
                    Rl, t = orient['l']
                    q = quat(Rh.T @ Rl)
                    q = q if q[3] >= 0 else -q
                    log['grip'] = (q, t)
                    if t > 0:
                        q = q * fix.get('grip', 1)
                        m = float(np.linalg.norm(q[:3]))
                        Rh = Rh @ rot(q[:3], 2 * math.degrees(math.atan2(m, q[3])) * t) if m > 1e-6 else Rl
            if self.lock_wrist:
                aligned = frame(y2, Rh[:, 2])
                Rh = slerp(Rh, aligned, self.lock_wrist)
            O[f'hand_{s}'] = (Rh, e + y2 * B)
            # twist helpers
            tw = self._twist(Rf, Rh, self.loc[f'lowerarm_twist_{s}'], f'hand_{s}')
            log['fore_' + s] = (tw, ramp(178, 120, abs(tw)), float(n.dot(y2)))
            raw, tw = tw, fix.get('fore_' + s, tw)
            if not self.lock_wrist and s not in orient:       # an open hand turns no further than its forearm can take it
                tw = math.copysign(min(abs(tw), 58 + 28 * (1 - math.exp(-max(0.0, abs(tw) - 58) / 28))), tw)
                Rh = rot(y2, tw - raw) @ Rh
                O[f'hand_{s}'] = (Rh, e + y2 * B)
            O[f'lowerarm_twist_{s}'] = (Rf @ rot([0, 1, 0], tw * (1.0 if self.lock_wrist else .62)), e + Rf @ self.off[f'lowerarm_twist_{s}'])
            up = self._swing_twist(Rc.T @ Ru, self.loc[f'upperarm_{s}'])
            log['up_' + s] = (up, ramp(178, 110, abs(up)))
            up = fix.get('up_' + s, up)
            O[f'upperarm_twist_{s}'] = (Ru @ rot([0, 1, 0], -up * .62), a)
            self._fingers(O, s, Rh, c.get('g' + s, 'relax'), fix.get('slack_' + s, (0, 0))[1] if s in hold else 0.0)

        # -- legs
        for s, S in (('l', 1), ('r', -1)):
            a, R, T, Y = feet[s]
            pr, pp = O['pelvis']
            h = pp + pr @ hipoff[s]
            A, B = self.len[f'thigh_{s}'], self.len[f'calf_{s}']
            v = a - h
            fold = math.sqrt(A * A + B * B - 2 * A * B * math.cos(math.radians(30)))      # a knee folds to about 150 degrees and no further
            d = float(np.clip(np.linalg.norm(v), fold, (A + B) * .9992))
            n = unit(v)
            kn = c.get(s + 'k', 0.0)
            fy = c[s + 'f'][3]
            py = c['pelvis'][0]
            yaw = fy * .72 + py * .28 + S * (6 + kn)
            M = rot(UP, yaw) @ base                          # columns: side, up, forward
            tip = ramp(.7, .1, P[2, 1])                      # tumbling or lying down, knees answer to the pelvis
            if tip > 0:
                M = slerp(M, rot(P[:, 1], S * (6 + kn)) @ P, tip)
            k0 = float(n.dot(-M[:, 1]))
            p = across(between(-M[:, 1], n) @ M[:, 2], n)
            log['leg_' + s] = (n, p, ramp(.04, .5, 1 + k0))
            p = across(fix['leg_' + s], n) if 'leg_' + s in fix else p
            x0 = (A * A - B * B + d * d) / (2 * d)
            k = h + n * x0 + p * math.sqrt(max(A * A - x0 * x0, 0))
            a2 = h + n * d
            y1, y2 = unit(k - h), unit(a2 - k)
            O[f'thigh_{s}'] = (frame(y1, p), h)
            O[f'calf_{s}'] = (frame(y2, -p), k)
            O[f'foot_{s}'] = (R, a2)
            O[f'ball_{s}'] = (T, a2 + R @ self.off[f'ball_{s}'])
            t = self._swing_twist(pr.T @ O[f'thigh_{s}'][0], self.loc[f'thigh_{s}'])
            log['thigh_' + s] = (t, ramp(178, 110, abs(t)))
            t = fix.get('thigh_' + s, t)
            O[f'thigh_twist_{s}'] = (O[f'thigh_{s}'][0] @ rot([0, 1, 0], -t * .5), h)
        # -- anything mechanical slides along its own axis
        for k in self.bones:
            if k in O:
                continue
            pr, pp = O[self.parent[k]]
            R = pr @ self.loc[k]
            p = pp + pr @ self.off[k]
            slide = c.get(k, 0.0)
            if isinstance(slide, (int, float)) and slide:
                p = p + R[:, 1] * slide
            O[k] = (R, p)
        return O

    def perform(self, clip):
        """Solve a clip as one performance: [{bone: (R, p)}] with limb rolls that never flip, and the channels."""
        ch = [clip.channels(i) for i in range(clip.frames + 1)]
        fix = [{} for _ in ch]
        if 'sword' in ch[0] and 'two' in ch[0]:
            on = np.array([c['two'] > .5 for c in ch], float)
            k = np.hanning(11)[1:-1]
            pad = 4
            w = np.convolve(np.concatenate([on[-pad - 1:-1], on, on[1:pad + 1]] if clip.loop else [np.full(pad, on[0]), on, np.full(pad, on[-1])]), k / k.sum(), 'valid')
            if not clip.loop:                               # settled before the clip ends
                r = np.minimum(np.arange(len(w)), np.arange(len(w))[::-1])
                w = np.where(r < 4, w + (np.where(np.arange(len(w)) < len(w) / 2, on[0], on[-1]) - w) * (1 - r / 4), w)
            for c, v in zip(ch, w):
                c['two'] = float(v)
                v = max(v, c.get('koi', 0.0))
                if c.get('gl') == 'grip' and v < 1:
                    c['gl'] = ('relax', 'grip', float(v))

        def run(ask=None):
            self.ask = ask
            O, L = [], []
            for c, f in zip(ch, fix):
                O.append(self.solve(c, f))
                L.append(self.log)
            return O, L

        def steer(L, keys):
            for k in keys:
                for f, v in zip(fix, glide([q[k][0] for q in L], [q[k][1] for q in L], [q[k][2] for q in L], clip.loop)):
                    f[k] = v

        def even(L, k, widen=0):
            """One value per frame, eased over the clip; widen keeps the larger of its neighbours, for clearances."""
            a = np.array([q.get(k, 0.0) for q in L], float)
            w = a.copy()
            for d in range(1, widen + 1):
                w[d:], w[:-d] = np.maximum(w[d:], a[:-d]), np.maximum(w[:-d], a[d:])
            if not clip.loop:
                w[0], w[-1] = a[0], a[-1]
            return settle(w, np.ones(len(w)), clip.loop, lam=1.0, mu=5.0)

        def arms(L):
            for s in 'lr':
                K = [q['arm_' + s] for q in L]
                d = self.choose(K, clip.loop)
                for f, v in zip(fix, glide([k['n'] for k in K], d, [max(.05, min(1, k['h'] / .06)) for k in K], clip.loop)):
                    f['arm_' + s] = v
        if 'sword' in ch[0]:                                # the hilt goes where two arms can hold the blade
            self.warm = None
            _, L = run('place')
            if not clip.loop:                                           # the ends answer to their own pose alone, so clips keep joining
                for i in (0, len(ch) - 1):
                    self.warm = None
                    self.solve(ch[i], fix[i])
                    L[i]['place'] = self.log['place']
            M = np.stack([even([{'x': q['place'][i] * 100} for q in L], 'x') for i in range(4)], 1) / 100
            for f, v in zip(fix, M):
                f['place'] = v
        _, L = run('room')
        for k in ('push_l', 'push_r'):                      # open hands find room beside the body
            if k in L[0]:
                for f, v in zip(fix, even(L, k, 2)):
                    f[k] = float(max(0, v))
        steer(L, ('leg_l', 'leg_r'))
        if 'sword' in ch[0]:                                # then each hand picks its hold, every one judged with the best elbow for it
            _, L = run('hold')
            for s in 'lr':
                G = next(t for (k, _), (t, _) in self.turns.items() if k == s)
                move = ((G[:, None, 0] - G[None, :, 0]) / 13) ** 2 * .5 + ((G[:, None, 1] - G[None, :, 1]) / 8) ** 2 * .5
                on = np.array([1.0 if s == 'r' else q['grip'][1] for q in L])
                P = G[thread(np.stack([q['hold_' + s] for q in L]) * (.02 + on)[:, None], move, clip.loop)]
                for f, a, b in zip(fix, *(settle(P[:, i], np.ones(len(P)), clip.loop, lam=.5, mu=1.5) for i in (0, 1))):
                    f['slack_' + s] = (float(a), float(b))
        _, L = run()
        arms(L)                                             # then the elbows
        _, L = run()
        steer(L, ('thumb_l', 'thumb_r'))
        _, L = run()
        if 'grip' in L[0]:
            t = np.array([q['grip'][1] for q in L])
            live = (t > .001) & (t < .999)
            i = 0
            while i < len(L):                              # each time the hand travels: short way round at mid-travel, and stay on that side
                if not live[i]:
                    i += 1
                    continue
                j = i
                while j + 1 < len(L) and live[j + 1]:
                    j += 1
                m = i + int(np.argmax((t * (1 - t))[i:j + 1]))
                for step, stop in ((1, j + 1), (-1, i - 1)):
                    sign, k = 1, m
                    fix[m]['grip'] = 1
                    while k + step != stop:
                        sign *= 1 if float(L[k]['grip'][0] @ L[k + step]['grip'][0]) >= 0 else -1
                        k += step
                        fix[k]['grip'] = sign
                i = j + 1
            _, L = run()
        for k in ('fore_l', 'fore_r', 'up_l', 'up_r', 'thigh_l', 'thigh_r'):
            for f, v in zip(fix, settle([q[k][0] for q in L], [q[k][1] for q in L], clip.loop)):
                f[k] = float(v)
        O, self.logs = run()
        self.fixes = fix
        return O, ch

    def _twist(self, Rf, Rh, rest, name):
        """Roll of the hand about the forearm relative to the bind pose, degrees."""
        s = name[-1]
        r = Rf.T @ Rh
        r0 = self.loc[f'hand_{s}'] if self.parent[name] == f'lowerarm_{s}' else rest
        z, z0 = r[:, 2], r0[:, 2]
        a = math.atan2(z[0], z[2]) - math.atan2(z0[0], z0[2])
        return math.degrees((a + math.pi) % (2 * math.pi) - math.pi)

    @staticmethod
    def _swing_twist(R, R0):
        D = R0.T @ R                                        # local delta from bind; twist about Y
        q = quat(D)
        t = 2 * math.degrees(math.atan2(q[1], q[3]))
        return (t + 180) % 360 - 180

    def _pose(self, s, grip, tilt=0.0):
        """Every finger joint of one hand pose, relative to its parent (the hand, for the first): [finger][joint] -> 3x3."""
        S, H = 1 if s == 'l' else -1, HANDS.get(self.name, {}).get('fist' if grip == 'point' else grip)
        if isinstance(H, list):                              # solved for several angles of the handle in the palm: take the one between
            T = [h['tilt'] for h in H]
            i = int(np.clip(np.searchsorted(T, tilt) - 1, 0, len(T) - 2))
            t = float(np.clip((tilt - T[i]) / (T[i + 1] - T[i]), 0, 1))
            mix = lambda k: np.array(H[i][k]) * (1 - t) + np.array(H[i + 1][k]) * t
            H = dict(curls=mix('curls'), splay=float(mix('splay')), root=slerp(np.array(H[i]['root']), np.array(H[i + 1]['root']), t), bend=mix('bend'))
        curls, spread, th = GRIPS[grip]
        out = []
        if H:
            M = np.diag([S * -1.0, 1, 1])                    # solved on the right hand; the left is its mirror image
            out.append([M @ np.array(H['root']) @ M] + [self.loc[f'thumb_{j}_{s}'] @ rot([1, 0, 0], float(H['bend'][j - 2])) for j in (2, 3)])
        else:
            out.append([self.loc[f'thumb_1_{s}'] @ rot([0, 1, 0], th[0] * -S * .9) @ rot([1, 0, 0], th[0] * .55)] + [self.loc[f'thumb_{j}_{s}'] @ rot([1, 0, 0], th[j - 1]) for j in (2, 3)])
        for i, n in enumerate(FINGERS[1:]):
            c = [4, 6, 4] if grip == 'point' and n == 'index' else H['curls'][i] if H else [curls[0] + (i * 3.0 if curls[0] > 10 else 0), *curls[1:]]
            w = H['splay'] if H else spread
            out.append([rot([0, 0, 1], self.splay[n, s] * w) @ rot([1, 0, 0], float(c[0])), rot([1, 0, 0], float(c[1])), rot([1, 0, 0], float(c[2]))])
        return out

    def _fingers(self, O, s, Rh, grip, tilt=0.0):
        key = (s, grip, round(tilt, 1))
        L = self.hands.get(key)
        if L is None:
            if isinstance(grip, tuple):                      # (a, b, t) blend
                a, b, t = grip
                L = [[slerp(x, y, t) for x, y in zip(p, q)] for p, q in zip(self._pose(s, a, tilt), self._pose(s, b, tilt))]
            else:
                L = self._pose(s, grip, tilt)
            if len(self.hands) < 4000:
                self.hands[key] = L
        hp = O[f'hand_{s}'][1]
        for n, J in zip(FINGERS, L):
            R, p = Rh, hp
            for j in range(3):
                p = p + R @ self.off[f'{n}_{j + 1}_{s}']
                R = R @ J[j]
                O[f'{n}_{j + 1}_{s}'] = (R, p)


# -- curves -----------------------------------------------------------------
def curve(keys, t):
    """Monotone cubic through (time, value, ease). ease: 's' step-hold until here, 'l' linear into this key, '!' fast-out snap."""
    if t <= keys[0][0]:
        return keys[0][1]
    if t >= keys[-1][0]:
        return keys[-1][1]
    i = 0
    while t > keys[i + 1][0]:
        i += 1
    a, b = keys[i], keys[i + 1]
    h = b[0] - a[0]
    s = (t - a[0]) / h
    e = b[2]
    va, vb = a[1], b[1]
    if e == 's':
        return va
    if e == 'l':
        return va + (vb - va) * s
    if e == '!':                                            # explosive: most of the travel up front, settle into the pose
        s = 1 - (1 - s) ** 2.6
        return va + (vb - va) * s
    if e == '<':                                            # slow-in wind-up
        s = s ** 1.9
        return va + (vb - va) * s
    p, q = keys[max(0, i - 1)], keys[min(len(keys) - 1, i + 2)]

    def tan(l, m, r):
        if l is m or r is m or r[2] in ('s', '!', '<') and False:
            return np.zeros_like(m[1])
        h1, h2 = m[0] - l[0], r[0] - m[0]
        d0, d1 = (m[1] - l[1]) / h1, (r[1] - m[1]) / h2
        with np.errstate(divide='ignore', invalid='ignore'):
            w = (3 * h1 + 3 * h2) / ((2 * h2 + h1) / d0 + (h2 + 2 * h1) / d1)
        return np.where(d0 * d1 > 0, np.nan_to_num(w), 0.0)
    ma, mb = tan(p, a, b), tan(a, b, q)
    s2, s3 = s * s, s * s * s
    return (2 * s3 - 3 * s2 + 1) * va + (s3 - 2 * s2 + s) * h * ma + (-2 * s3 + 3 * s2) * vb + (s3 - s2) * h * mb


# Kinetic chain: hips start first, the weapon arrives last
LEAD = {'hip': 1.5, 'pelvis': 1.8, 'chest': .8, 'head': -.6, 'lk': 1.0, 'rk': 1.0}


class Clip:
    def __init__(self, name, frames, keys, loop=False, lead=1.0, marks=None, blend=4, **meta):
        """keys: [(frame, {channels}, ease='')]. Channels start from the clip's first key, which must be complete."""
        self.name, self.frames, self.loop, self.meta = name, frames, loop, meta
        self.marks, self.blend = marks or {}, blend
        self.lead = lead
        self.tracks, self.grips, self.faces = {}, {}, {}
        for k in keys:
            t, ch = k[0], k[1]
            ease = k[2] if len(k) > 2 else ''
            for n, v in ch.items():
                if n in ('gl', 'gr'):
                    self.grips.setdefault(n, []).append((t, v))
                elif n == 'face':
                    self.faces.setdefault('face', []).append((t, v))
                else:
                    e = ease
                    if isinstance(v, tuple) and len(v) == 2 and isinstance(v[1], str):
                        v, e = v
                    self.tracks.setdefault(n, []).append((float(t), np.atleast_1d(np.array(v, float)), e))
        for n, tr in self.tracks.items():
            byt = {}
            for q in tr:                                    # a later key at the same frame replaces an earlier one
                byt[q[0]] = q
            self.tracks[n] = [byt[t] for t in sorted(byt)]
        tr = self.tracks.get('sword', [])
        for a, b in zip(tr, tr[1:]):                        # blade roll takes the nearest equivalent angle, never a stray full turn
            b[1][5] = a[1][5] + wrap(b[1][5] - a[1][5])

    def channels(self, t):
        c = {}
        T = self.frames
        for n, tr in self.tracks.items():
            q = t
            if self.lead and not self.loop and n in LEAD:   # leads fade out at both ends so the clip still joins its neighbours
                q = min(T, max(0, t + LEAD[n] * self.lead * min(1, t / 3, (T - t) / 4)))
            v = curve(tr, q)
            c[n] = float(v[0]) if len(v) == 1 else tuple(v)
        for n, tr in self.grips.items():
            tr = sorted(tr, key=lambda q: q[0])
            i = max([j for j, q in enumerate(tr) if q[0] <= t], default=0)
            if i + 1 < len(tr):
                a, b = tr[i], tr[i + 1]
                s = np.clip((t - a[0]) / max(b[0] - a[0], 1e-6), 0, 1)
                c[n] = (a[1], b[1], float(s * s * (3 - 2 * s))) if a[1] != b[1] else a[1]
            else:
                c[n] = tr[i][1]
        return c

    def face(self, t, names):
        tr = sorted(self.faces.get('face', []), key=lambda q: q[0])
        if not tr:
            return np.zeros(len(names))
        i = max([j for j, q in enumerate(tr) if q[0] <= t], default=0)
        a = tr[i]
        b = tr[min(i + 1, len(tr) - 1)]
        s = np.clip((t - a[0]) / max(b[0] - a[0], 1e-6), 0, 1)
        s = s * s * (3 - 2 * s)
        return np.array([a[1].get(n, 0) * (1 - s) + b[1].get(n, 0) * s for n in names])
