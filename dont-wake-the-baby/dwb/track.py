"""The racing circuit: one continuous spline, banked frames, moulded track sections and supports.

The centreline is assembled from lines, arcs, a loop and a helix, smoothed so curvature is
continuous, then resampled by arc length. Every section, connector, marking and support is placed
from the frame of that spline, and `validate()` measures joins, clearances and support coverage.
"""
from math import cos, pi, sin, tau

import numpy as np
from scipy.ndimage import gaussian_filter1d

from . import layout as L
from .geo import A, M, grid, join, lerp, ramp, rbox, rrect, smooth01, tube, unit

HW = .78          # half width including rails
LANE = .345       # lane centre offset
STEP = .04        # sample spacing
SURF = .62        # running surface height of the ground-level track
G = 98.           # gravity in units per second squared (10 cm units)
JUMP = dict(x0=2.30, x1=-2.36, y=-3.2, z0=1.86, z1=2.06, slope=.64)


def _line(a, b, z0, z1):
    n = max(int(np.linalg.norm(np.subtract(b, a)) / STEP), 2)
    t = np.linspace(0, 1, n, endpoint=False)
    return np.stack([lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(z0, z1, t)], 1)


def _arc(c, r, a0, a1, z0, z1):
    n = max(int(abs(a1 - a0) * r / STEP), 2)
    t = np.linspace(0, 1, n, endpoint=False)
    a = lerp(a0, a1, t)
    return np.stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a), lerp(z0, z1, t)], 1)


class Path:
    """Arc-length parametrised centreline with an orthonormal frame (tangent, left, up)."""

    def __init__(self, belly=lambda x, y: 2.35 * np.exp(-(x / 1.5) ** 2)):
        z = SURF
        P, tag, up, bank = [], [], [], []

        def add(name, p, u=None, b=0.):
            P.append(p)
            tag.extend([name] * len(p))
            up.append(np.tile([0., 0., 1.], (len(p), 1)) if u is None else u)
            bank.append(np.full(len(p), float(b)))
        d = pi / 180
        add('start', _line((-5.75, 5.9), (-5.75, -5.0), z, z))
        add('turn1', _arc((-2.35, -5.0), 3.4, pi, 1.5 * pi, z, z), b=34 * d)
        add('foot', _line((-2.35, -8.4), (.55, -8.4), z, z))
        # vertical loop: enters low, crosses sideways while inverted, exits one track width over
        R = 1.95
        n = int(tau * R / STEP)
        t = np.linspace(0, 1, n, endpoint=False)
        ph = t * tau
        rr = R * (1 - .10 * np.sin(ph / 2) ** 2)
        sh = smooth01((t - .08) / .84)
        lp = np.stack([.55 + rr * np.sin(ph), -8.4 - 1.76 * sh, z + rr * (1 - np.cos(ph))], 1)
        add('loop', lp, np.stack([-np.sin(ph), 0 * ph, np.cos(ph)], 1))
        add('foot2', _line((.55, -10.16), (2.1, -10.16), z, z))
        add('turn2', _arc((2.1, -6.76), 3.4, -.5 * pi, 0, z, z), b=34 * d)
        add('right', _line((5.5, -6.76), (5.5, -5.3), z, z + .05))
        add('turn3', _arc((3.4, -5.3), 2.1, 0, .5 * pi, z + .05, 1.40), b=24 * d)
        J = JUMP
        u = np.arange(0, 3.4 - J['x0'], STEP)          # kicker: slope grows steadily to the lip
        ln = 3.4 - J['x0']
        g0 = 2 * (J['z0'] - 1.40) / ln - J['slope']
        add('ramp', np.stack([3.4 - u, np.full(len(u), J['y']), 1.40 + g0 * u + (J['slope'] - g0) / (2 * ln) * u * u], 1))
        n = int((J['x0'] - J['x1']) / STEP)
        t = np.linspace(0, 1, n, endpoint=False)
        D = J['x0'] - J['x1']
        self.k = (J['slope'] * D + J['z0'] - J['z1']) / D ** 2
        q = t * D
        add('jump', np.stack([J['x0'] - q, np.full(n, J['y']), J['z0'] + J['slope'] * q - self.k * q * q], 1))
        s1 = J['slope'] - 2 * self.k * D
        ln = 1.7                                       # catch ramp: starts at the arrival slope, eases to level
        u = np.arange(0, ln, STEP)
        add('landing', np.stack([J['x1'] - u, np.full(len(u), J['y']), J['z1'] + s1 * u - s1 / (2 * ln) * u * u], 1))
        z2 = J['z1'] + s1 * ln / 2
        add('bridge', _line((J['x1'] - ln, J['y']), (-8.3, J['y']), z2, 1.92))
        add('turn4', _arc((-8.3, -.9), 2.3, -.5 * pi, -pi, 1.92, 2.05), b=26 * d)
        add('climb', _line((-10.6, -.9), (-10.6, 6.8), 2.05, 4.75))
        add('turn5', _arc((-8.2, 6.8), 2.4, pi, .5 * pi, 4.75, 5.05), b=24 * d)
        add('head', _line((-8.2, 9.2), (5.4, 9.2), 5.05, 5.35))
        add('helix', _arc((5.4, 7.1), 2.1, .5 * pi, -2.0 * pi, 5.35, 1.62), b=22 * d)
        add('side', _line((7.5, 7.1), (7.5, 3.8), 1.62, 1.12))
        add('turn6', _arc((5.4, 3.8), 2.1, 0, -.5 * pi, 1.12, .98), b=22 * d)
        x = np.arange(5.4, -2.1, -STEP)
        h = belly(x, np.full(len(x), 1.7)) + .36
        w = int(.55 / STEP)                            # smooth envelope that always clears the quilt
        h = np.max([np.roll(np.pad(h, w, mode='edge'), j)[w:-w] for j in range(-w, w + 1, 3)], 0)
        h = gaussian_filter1d(h, .62 / STEP, mode='nearest')
        far = lerp(.98, 1.35, smooth01((5.4 - x) / 7.5))
        zz = np.maximum(h, 0)
        k = .9
        m = np.maximum(k - np.abs(zz - far), 0) / k
        zz = np.maximum(zz, far) + m * m * k * .25
        add('belly', np.stack([x, np.full(len(x), 1.7), zz], 1))
        add('turn7', _arc((-2.1, .1), 1.6, .5 * pi, pi, zz[-1], .86), b=20 * d)
        add('lane', _line((-3.7, .1), (-3.7, -4.3), .86, z))
        add('turn8', _arc((-2.2, -4.3), 1.5, pi, 1.5 * pi, z, z), b=20 * d)
        add('finish', _line((-2.2, -5.8), (3.35, -5.8), z, z))
        P, up, bank = np.concatenate(P), np.concatenate(up), np.concatenate(bank)
        tag = np.array(tag)
        # curvature-continuous smoothing; the jump arc and its lips keep their exact shape
        keep = np.isin(tag, ['jump'])
        soft = 1 - gaussian_filter1d(keep.astype(float), 6) * 1.
        soft = np.clip(np.where(keep, 0, soft), 0, 1)[:, None]
        S = P.copy()
        S[:, :2] = gaussian_filter1d(P[:, :2], 9, axis=0, mode='nearest')
        S[:, 2] = gaussian_filter1d(P[:, 2], 16, mode='nearest')
        lo = (tag == 'loop')
        lw = gaussian_filter1d(lo.astype(float), 8)[:, None]
        S = S * (1 - lw) + gaussian_filter1d(P, 5, axis=0, mode='nearest') * lw
        P = P * (1 - soft) + S * soft
        up = unit(gaussian_filter1d(up, 6, axis=0, mode='nearest'))
        bank = gaussian_filter1d(bank, 20, mode='nearest')
        # bank about the inside edge so the low rail stays off the bedding
        P[:, 2] += np.sin(bank) * HW * .92
        # resample by arc length
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        self.length = s[-1]
        n = int(self.length / STEP) + 1
        q = np.linspace(0, s[-1], n)
        f = lambda a: np.stack([np.interp(q, s, a[:, i]) for i in range(a.shape[1])], 1)
        self.s, self.P = q, f(P)
        self.ds = q[1]
        self.tag = tag[np.clip(np.searchsorted(s, q), 0, len(tag) - 1)]
        self.bank = np.interp(q, s, bank)
        up = unit(f(up))
        self._frames(up)
        self.air = self.tag == 'jump'

    def _frames(self, up):
        T = unit(np.gradient(self.P, axis=0))
        flat = np.gradient(np.unwrap(np.arctan2(T[:, 1], T[:, 0])))
        turn = np.sign(gaussian_filter1d(np.where(np.isin(self.tag, ['loop']), 0, flat), 12))
        N = unit(up - T * (up * T).sum(1, keepdims=True))
        S = np.cross(N, T)
        b = gaussian_filter1d(self.bank * turn, 8)[:, None]
        self.N = unit(N * np.cos(b) + S * np.sin(b))
        self.T = T
        self.S = np.cross(self.N, T)
        dT = np.gradient(T, axis=0) / self.ds
        self.curv = gaussian_filter1d((dT * self.S).sum(1), 5)      # lateral, positive to the left
        self.vert = gaussian_filter1d((dT * self.N).sum(1), 5)      # towards the up vector

    def rng(self, *names):
        """Arc-length interval covered by consecutive sections."""
        i = np.nonzero(np.isin(self.tag, names))[0]
        return self.s[i[0]], self.s[i[-1]]

    def at(self, s):
        """Position and frame at arc length s (vectorised)."""
        s = np.clip(np.asarray(s, float), 0, self.length)
        g = lambda a: np.stack([np.interp(s, self.s, a[:, i]) for i in range(3)], -1)
        T, N = unit(g(self.T)), g(self.N)
        N = unit(N - T * (N * T).sum(-1, keepdims=True))
        return g(self.P), T, np.cross(N, T), N

    def scalar(self, a, s):
        return np.interp(s, self.s, a)


# ---------------------------------------------------------------- moulded sections

def _rail(u0, u1, n0, n1, r):
    return rrect(u1 - u0, n1 - n0, r, 4) + ((u0 + u1) / 2, (n0 + n1) / 2)


PROFILES = [   # (closed section polygon, role)
    (_rail(-.690, -.010, -.085, .0, .010), 'right'),
    (_rail(.010, .690, -.085, .0, .010), 'left'),
    (_rail(-.024, .024, -.06, .020, .012), 'ridge'),
    (_rail(-HW, -.655, -.150, .175, .045), 'rail'),
    (_rail(.655, HW, -.150, .175, .045), 'rail'),
    (_rail(-.40, -.33, -.150, -.07, .015), 'rib'),
    (_rail(.33, .40, -.150, -.07, .015), 'rib')]

STYLE = dict(
    a=dict(left='t_blue', right='t_orange', ridge='t_yellow', rail='t_orange', rib='t_orange', clip='t_blue'),
    b=dict(left='t_orange', right='t_orange', ridge='t_yellow', rail='t_blue', rib='t_orange', clip='t_yellow'),
    c=dict(left='t_blue', right='t_blue', ridge='t_yellow', rail='t_orange', rib='t_blue', clip='t_orange'))
SECTION_STYLE = dict(loop='b', helix='c', head='a', ramp='b', landing='b', belly='c', turn7='c')


def _sweep(P, S, N, poly, mat, chamfer=.012):
    """Sweep a section with slightly drawn-in ends, like an ejected moulding."""
    c = poly.mean(0)
    k = np.ones(len(P))
    Q = P[:, None] + S[:, None] * poly[None, :, :1] + N[:, None] * poly[None, :, 1:]
    e = c + (poly - c) * (1 - np.minimum(chamfer / np.maximum(np.abs(poly - c).max(0), .02), .4))
    T = unit(np.gradient(P, axis=0))
    a = P[0] + S[0] * e[:, :1] + N[0] * e[:, 1:]
    b = P[-1] + S[-1] * e[:, :1] + N[-1] * e[:, 1:]
    Q[0] += T[0] * chamfer
    Q[-1] -= T[-1] * chamfer
    Q = np.concatenate([a[None], Q, b[None]])
    m = grid(Q, cv=True, mat=mat, flip=True)
    from .geo import fan
    return join([m, fan(a, a.mean(0), mat), fan(b, b.mean(0), mat, flip=True)])


def section_mesh(path, s0, s1, style, joint=True, gap=.010, pivot=None):
    """One detachable track piece in the frame of its midpoint."""
    st = STYLE[style]
    n = max(int((s1 - s0) / .07), 3)
    s = np.linspace(s0 + gap, s1 - gap, n)
    P, T, S, N = path.at(s)
    ms = [_sweep(P, S, N, poly, st[role]) for poly, role in PROFILES]
    # moulded rail notches read as speed when they strobe past
    for q in np.arange(s0 + .18, s1 - .1, .36):
        p, t, l, u = (a[0] for a in path.at([q]))
        R = np.stack([t, l, u], 1)
        for k in (-1, 1):
            ms.append(rbox(.10, .030, .13, .012, 1, st['clip']).xf(_mtx(R, p + l * k * (HW + .004) + u * .03)))
    if joint:   # connector clip that wraps under the joint
        q = np.linspace(s1 - .17, s1 - .004, 4)
        P, T, S, N = path.at(q)
        for poly in (_rail(-.50, .50, -.185, -.080, .02), _rail(-HW - .030, -HW + .012, -.185, .10, .015), _rail(HW - .012, HW + .030, -.185, .10, .015),
                     _rail(-HW - .030, -.45, -.185, -.145, .01), _rail(.45, HW + .030, -.185, -.145, .01)):
            ms.append(_sweep(P, S, N, poly, st['clip'], .006))
    m = join(ms)
    sm = (s0 + s1) / 2 if pivot is None else pivot
    X = frame_at(path, sm)
    return m.xf(np.linalg.inv(X)), X


def _mtx(R, t):
    m = np.eye(4)
    m[:3, :3], m[:3, 3] = R, t
    return m


def frame_at(path, s):
    """4x4 with X forward, Y left, Z up on the running surface."""
    p, t, l, n = (a[0] for a in path.at([s]))
    return _mtx(np.stack([t, l, n], 1), p)


def ribbon(path, s0, s1, u0, u1, mat, n_off=.0035):
    """Thin printed marking on the running surface, in world space."""
    n = max(int((s1 - s0) / .06), 2)
    P, T, S, N = path.at(np.linspace(s0, s1, n))
    Q = np.stack([P + S * u0 + N * n_off, P + S * u1 + N * n_off], 1)
    return grid(Q, mat=mat, flip=True)


def chevron(path, s, u0, u1, L_, w, mat, n_off=.0045):
    """Arrowhead marking pointing along the direction of travel."""
    um = (u0 + u1) / 2
    ms = []
    for a, b in ((u0, um), (um, u1)):
        t = np.linspace(0, 1, 5)
        u = lerp(a, b, t)
        off = L_ * (1 - np.abs(u - um) / abs(u1 - um))
        P, T, S, N = path.at(s + off)
        q = P + S * u[:, None] + N * n_off
        P2, _, S2, N2 = path.at(s + off - w)
        r = P2 + S2 * u[:, None] + N2 * n_off
        ms.append(grid(np.stack([r, q], 1), mat=mat, flip=False))
    return join(ms)


def pieces(path):
    """Cut the circuit into detachable sections: list of dicts with s0, s1, tag, style."""
    out = []
    i = 0
    tags = path.tag
    # merge into style runs, never cutting across the jump
    runs = []
    st = 0
    for k in range(1, len(tags) + 1):
        if k == len(tags) or tags[k] != tags[st]:
            if tags[st] != 'jump':
                runs.append((tags[st], path.s[st], path.s[min(k, len(tags) - 1)]))
            st = k
    for name, a, b in runs:
        want = 1.15 if name in ('belly', 'turn7') else 1.45 if name in ('loop', 'helix', 'turn3', 'turn8') else 1.75
        n = max(int(round((b - a) / want)), 1)
        e = np.linspace(a, b, n + 1)
        for j in range(n):
            out.append(dict(s0=e[j], s1=e[j + 1], tag=str(name), style=SECTION_STYLE.get(name, 'a'), i=len(out)))
    return out


def markings(path, a, b):
    """Dashes, chevrons, start grid and finish band belonging to the piece [a, b]."""
    ms = []
    air0, air1 = path.rng('jump')
    for k in range(int(path.length / .86) + 1):
        s = .86 * k + .2
        if s < a or s >= b or path.scalar(path.air.astype(float), s) > 0:
            continue
        e = min(s + .36, b - .02)
        if e - s < .1:
            continue
        t = path.tag[int(s / path.ds)]
        if t in ('turn1', 'turn2', 'turn4', 'turn5', 'ramp'):
            for u in (-LANE, LANE):
                ms.append(chevron(path, s, u - .20, u + .20, .20, .13, 'm_white'))
        else:
            for u in (-LANE, LANE):
                ms.append(ribbon(path, s, e, u - .022, u + .022, 'm_white'))
    for line, cols in ((S_START, 3), (S_FINISH, 4)):
        for r in range(cols):
            for c in range(12):
                w = 1.30 / 12
                q = line + r * w
                if a <= q < b - .02:
                    ms.append(ribbon(path, q, min(q + w, b - .012), -.65 + c * w, -.65 + (c + 1) * w, 'm_white' if (r + c) % 2 else 'm_black', .005))
    for i, (row, u) in enumerate(GRID_SLOTS):   # painted starting boxes
        q = S_START - .10 - row
        if a <= q < b:
            ms.append(ribbon(path, q, min(q + .035, b), u - .22, u + .22, 'm_white', .005))
            for k in (-1, 1):
                ms.append(ribbon(path, max(q - .30, a), q, u + k * .22 - .015, u + k * .22 + .015, 'm_white', .005))
    return join(ms) if ms else None


S_START = 3.35                       # arc length of the start band
S_FINISH = 0.                        # set by configure()
GRID_SLOTS = [(.10, LANE), (.10, -LANE), (1.34, LANE), (1.34, -LANE)]


def configure(path):
    global S_FINISH
    a, b = path.rng('finish')
    S_FINISH = a + 3.25
    return S_FINISH


# ---------------------------------------------------------------- validation

def validate(path, segs, obstacles=()):
    """Measured facts about the circuit; raises AssertionError when it is not buildable."""
    rep = {'length': path.length, 'sections': len(segs)}
    # joins: end frame of each piece against the start frame of the next
    gaps, kinks = [], []
    for a, b in zip(segs[:-1], segs[1:]):
        Fa, Fb = frame_at(path, a['s1']), frame_at(path, b['s0'])
        d = np.linalg.norm(Fa[:3, 3] - Fb[:3, 3])
        if a['tag'] == 'ramp':
            rep['jump_gap'] = d
            continue
        gaps.append(d)
        kinks.append(np.degrees(np.arccos(np.clip((Fa[:3, 0] * Fb[:3, 0]).sum(), -1, 1))))
    rep['max_join_gap'], rep['max_join_kink_deg'] = max(gaps), max(kinks)
    k = np.linalg.norm(np.gradient(path.T, axis=0) / path.ds, axis=1)
    k = np.where(path.air, 0, k)
    rep['min_radius'] = 1 / k.max()
    rep['radius_at'] = (str(path.tag[k.argmax()]), round(float(path.s[k.argmax()]), 2))
    rep['radius_by_section'] = {str(t): round(float(1 / k[path.tag == t].max()), 2) for t in dict.fromkeys(path.tag) if t != 'jump'}
    # clearance between track surfaces that are far apart along the spline
    i = np.arange(0, len(path.s), 6)
    P, T, S, N = path.P[i], path.T[i], path.S[i], path.N[i]
    s, air = path.s[i], path.air[i]
    lat = np.linspace(-HW, HW, 7)
    E = P[:, None] + S[:, None] * lat[None, :, None]
    worst = (9., None)
    head = 9.
    for a in range(len(i)):
        if air[a]:
            continue
        far = (np.abs(s - s[a]) > 3.2) & ~air
        d = E[far][:, :, None] - E[a][None, None]
        r = np.linalg.norm(d, axis=-1)
        m = r.min()
        if m < worst[0]:
            j = np.unravel_index(r.argmin(), r.shape)
            worst = (m, (str(path.tag[i[a]]), str(path.tag[i[far][j[0]]])))
        # head room: anything directly above this running surface
        e = E[far].reshape(-1, 3) - P[a]
        h, u, t = e @ N[a], e @ S[a], e @ T[a]
        o = (np.abs(u) < HW) & (np.abs(t) < .30) & (h > 0)
        if o.any() and h[o].min() < head:
            head = h[o].min()
            rep['headroom_at'] = str(path.tag[i[a]])
    rep['min_clearance'], rep['clearance_pair'] = worst
    rep['min_headroom'] = head
    assert rep['max_join_gap'] < 1e-6, rep
    assert rep['max_join_kink_deg'] < .5, rep
    assert rep['min_radius'] > 1.1, rep
    assert rep['min_clearance'] > .10, rep
    assert rep['min_headroom'] > .60, rep
    return rep
