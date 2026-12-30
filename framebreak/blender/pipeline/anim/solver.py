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
  anything else              extra scalar channels (ram_l, blade_r, ...)
"""
import json
import math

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

    # -- one frame --------------------------------------------------------
    def solve(self, c):
        """c: channel dict -> {bone: (R, p)}"""
        O = {}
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
        want, orient = {}, {}
        sw = c.get('sword')
        if sw is not None:
            f, u, l, yaw, pitch, roll = sw
            d = euler(yaw, 0, 0) @ rot(LEFT, -pitch) @ FWD                       # blade direction
            side = euler(yaw, 0, 0) @ LEFT
            edge = rot(d, roll) @ unit(np.cross(side, d))                        # roll 0: edge down
            hilt = mid + V(f, u, l)
            # the hilt crosses the palm on a diagonal, so the wrist stays inside a human range
            g = math.radians(c.get('cant', 34.0))
            hy = math.cos(g) * edge + math.sin(g) * d
            hx = math.cos(g) * d - math.sin(g) * edge
            R = np.stack([hx, hy, np.cross(hx, hy)], 1)
            O['weapon_r'] = (frame(d, edge), hilt)
            grip = np.array([0, .085, .030])
            want['r'] = hilt - R @ grip
            orient['r'] = R
            t = c.get('two', 0.0)
            Rl = np.stack([-hx, hy, np.cross(-hx, hy)], 1)
            want['l'] = (1 - t) * (mid + V(*c['lh'])) + t * (hilt - d * .112 - Rl @ grip)
            orient['l'] = (Rl, t)
        for s, S in (('l', 1), ('r', -1)):
            T = want.get(s)
            if T is None:
                T = mid + V(*c[s + 'h'])
            # clavicle follows the reach
            c0 = cp + cr @ self.off[f'clavicle_{s}']
            R0 = cr @ self.loc[f'clavicle_{s}']
            v = T - sh[s]
            far = np.clip((np.linalg.norm(v) - .30 * self.span[s]) / (.7 * self.span[s]), 0, 1)
            wish = unit(R0[:, 1] * self.len[f'clavicle_{s}'] + unit(v) * (.020 + .055 * far))
            Rc = between(R0[:, 1], wish) @ R0
            O[f'clavicle_{s}'] = (Rc, c0)
            a = c0 + Rc @ self.off[f'upperarm_{s}']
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
            ye = c['chest'][0] * .6 + c['pelvis'][0] * .4
            H = rot(UP, ye)
            pole = H @ unit(V(-.42, -1.0, .52 * S))
            sv = c.get(s + 'e', 0.0)
            pole = rot(H @ FWD, -sv * S) @ pole
            pole = between(H @ V(1, -.25, 0), n) @ pole if np.dot(n, H @ FWD) > -.6 else pole
            p = pole - n * pole.dot(n)
            p = unit(p) if np.linalg.norm(p) > 1e-4 else unit(np.cross(n, UP))
            x0 = (A * A - B * B + d2 * d2) / (2 * d2)
            e = a + n * x0 + p * math.sqrt(max(A * A - x0 * x0, 0))
            hinge = -unit(np.cross(n, p))
            y1, y2 = unit(e - a), unit(T - e)
            Ru = np.stack([hinge, y1, np.cross(hinge, y1)], 1)
            Rf = np.stack([hinge, y2, np.cross(hinge, y2)], 1)
            O[f'upperarm_{s}'], O[f'lowerarm_{s}'] = (Ru, a), (Rf, e)
            # hand
            roll, bend, dev = c.get(s + 'w', (0, 0, 0))
            H2 = rot(UP, ye * .5)
            fwd = H2 @ FWD
            Tm = between(fwd, y2) if np.dot(fwd, y2) > -.92 else between(H2 @ -UP, y2) @ between(fwd, H2 @ -UP)
            thumb = Tm @ (H2 @ UP)
            palm = np.cross(y2, thumb) * -S                 # neutral: palm faces the midline
            zz = rot(y2, roll * S) @ palm
            Rh = frame(y2, zz)
            Rh = Rh @ rot([1, 0, 0], bend) @ rot([0, 0, 1], dev * S)
            if s in orient:
                if s == 'r':
                    Rh = orient['r']
                else:
                    Rl, t = orient['l']
                    Rh = slerp(Rh, Rl, t) if t > 0 else Rh
            if self.lock_wrist:
                aligned = frame(y2, Rh[:, 2])
                Rh = slerp(Rh, aligned, self.lock_wrist)
            O[f'hand_{s}'] = (Rh, e + y2 * B)
            # twist helpers
            tw = self._twist(Rf, Rh, self.loc[f'lowerarm_twist_{s}'], f'hand_{s}')
            O[f'lowerarm_twist_{s}'] = (Rf @ rot([0, 1, 0], tw * (1.0 if self.lock_wrist else .62)), e + Rf @ self.off[f'lowerarm_twist_{s}'])
            up = self._swing_twist(Rc.T @ Ru, self.loc[f'upperarm_{s}'])
            O[f'upperarm_twist_{s}'] = (Ru @ rot([0, 1, 0], -up * .62), a)
            self._fingers(O, s, Rh, c.get('g' + s, 'relax'))

        # -- legs
        for s, S in (('l', 1), ('r', -1)):
            a, R, T, Y = feet[s]
            pr, pp = O['pelvis']
            h = pp + pr @ hipoff[s]
            A, B = self.len[f'thigh_{s}'], self.len[f'calf_{s}']
            v = a - h
            d = float(np.clip(np.linalg.norm(v), abs(A - B) + .02, (A + B) * .9992))
            n = unit(v)
            kn = c.get(s + 'k', 0.0)
            fy = c[s + 'f'][3]
            py = c['pelvis'][0]
            yaw = fy * .72 + py * .28 + S * (6 + kn)
            pole = rot(UP, yaw) @ FWD
            pole = between(-UP, n) @ pole
            p = unit(pole - n * pole.dot(n))
            x0 = (A * A - B * B + d * d) / (2 * d)
            k = h + n * x0 + p * math.sqrt(max(A * A - x0 * x0, 0))
            a2 = h + n * d
            y1, y2 = unit(k - h), unit(a2 - k)
            O[f'thigh_{s}'] = (frame(y1, p), h)
            O[f'calf_{s}'] = (frame(y2, -p), k)
            O[f'foot_{s}'] = (R, a2)
            O[f'ball_{s}'] = (T, a2 + R @ self.off[f'ball_{s}'])
            t = self._swing_twist(pr.T @ O[f'thigh_{s}'][0], self.loc[f'thigh_{s}'])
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

    def _fingers(self, O, s, Rh, grip):
        S = 1 if s == 'l' else -1
        if isinstance(grip, tuple):                          # (a, b, t) blend
            a, b, t = grip
            A, B = GRIPS[a], GRIPS[b]
            curls = [x + (y - x) * t for x, y in zip(A[0], B[0])]
            spread = A[1] + (B[1] - A[1]) * t
            th = [x + (y - x) * t for x, y in zip(A[2], B[2])]
            idx = [x + (y - x) * t for x, y in zip([4, 6, 4] if a == 'point' else A[0], [4, 6, 4] if b == 'point' else B[0])]
        else:
            curls, spread, th = GRIPS[grip]
            idx = [4, 6, 4] if grip == 'point' else curls
        hp = O[f'hand_{s}'][1]
        for i, n in enumerate(FINGERS):
            for j in range(3):
                b = f'{n}_{j + 1}_{s}'
                if j == 0:
                    p = hp + Rh @ self.off[b]
                    if n == 'thumb':
                        R = Rh @ self.loc[b] @ rot([0, 1, 0], th[0] * -S * .9) @ rot([1, 0, 0], th[0] * .55)
                    else:
                        lag = (i - 1) * 3.0
                        cc = idx if n == 'index' else curls
                        R = Rh @ rot([0, 0, 1], self.splay[n, s] * spread) @ rot([1, 0, 0], cc[0] + (lag if cc[0] > 10 else 0))
                else:
                    pr, pp = O[f'{n}_{j}_{s}']
                    p = pp + pr @ self.off[b]
                    if n == 'thumb':
                        R = pr @ self.loc[b] @ rot([1, 0, 0], th[j])
                    else:
                        cc = idx if n == 'index' else curls
                        R = pr @ rot([1, 0, 0], cc[j])
                O[b] = (R, p)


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
