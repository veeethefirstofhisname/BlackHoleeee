"""Pajamas, hands, skeleton and skinning for the baby.

Modelled upright in a T-pose: +X is the baby's left, -Y is forward, +Z is up, pelvis at the origin.
Units are scene units (10 cm).
"""
from math import cos, pi, sin, tau

import numpy as np

from . import sdf
from .geo import (A, M, ball, catmull, fan, frame_z, grid, join, lathe, lerp, mtx, ramp, rot, smooth01, torus, tube,
                  unit)
from .sdf import smax, smin

SHOULDER = A(.92, .02, 2.36)
UP, FO = 1.12, 1.06                  # upper arm and forearm lengths
NECK = A(0, .02, 2.72)
HEADC = A(0, -.10, 3.74)             # head-space origin when upright
SKULL = A(0, .06, 2.98)              # pivot of the head bone


def _joints():
    """Bone name -> (parent, head, tail) for the left side; the right side is mirrored."""
    j = {
        'pelvis': (None, (0, 0, 0), (0, 0, .7)),
        'spine': ('pelvis', (0, .02, .75), (0, .02, 1.55)),
        'chest': ('spine', (0, .02, 1.6), (0, .02, 2.6)),
        'neck': ('chest', tuple(NECK), tuple(SKULL)),
        'head': ('neck', tuple(SKULL), (0, .06, 4.6)),
        'clav.L': ('chest', (.22, .02, 2.36), tuple(SHOULDER)),
        'uparm.L': ('clav.L', tuple(SHOULDER), tuple(SHOULDER + (UP, 0, 0))),
        'foarm.L': ('uparm.L', tuple(SHOULDER + (UP, 0, 0)), tuple(SHOULDER + (UP + FO, 0, 0))),
        'hand.L': ('foarm.L', tuple(SHOULDER + (UP + FO, 0, 0)), tuple(SHOULDER + (UP + FO + .45, 0, 0))),
        'thigh.L': ('pelvis', (.52, 0, -.10), (.62, 0, -1.40)),
        'shin.L': ('thigh.L', (.62, 0, -1.40), (.62, 0, -2.60)),
        'foot.L': ('shin.L', (.62, 0, -2.60), (.62, -.50, -2.70))}
    w = SHOULDER + (UP + FO, 0, 0)
    for n, (b, d, L, r) in FINGERS.items():
        b = w + b
        m = b + d * L * .52
        j[f'{n}1.L'] = ('hand.L', tuple(b), tuple(m))
        j[f'{n}2.L'] = (f'{n}1.L', tuple(m), tuple(b + d * L))
    for k in [k for k in j if k.endswith('.L')]:
        p, h, t = j[k]
        fx = lambda q: (-q[0], q[1], q[2])
        j[k[:-1] + 'R'] = (p[:-1] + 'R' if p.endswith('.L') else p, fx(h), fx(t))
    return j


def _fd(a, dz=-.05):
    return unit(A(cos(a), sin(a), dz))


# base offset from the wrist, direction, length, radius
FINGERS = {
    'thumb': (A(.10, -.225, -.035), unit(A(.70, -.68, -.12)), .385, .080),
    'index': (A(.470, -.205, .0), _fd(-.17), .335, .0690),
    'middle': (A(.500, -.066, .010), _fd(-.03), .375, .0700),
    'ring': (A(.480, .076, .008), _fd(.10), .345, .0675),
    'pinky': (A(.425, .205, -.006), _fd(.25), .275, .0600)}

JOINTS = _joints()


def hand_sdf(p):
    """Left hand with the wrist at the origin, palm down, fingers along +X."""
    x, y, z = p
    d = sdf.box(p, (.255, 0, .0), (.275, .285, .128), .125)
    d = smin(d, sdf.ellipsoid(p, (.27, .0, .045), (.27, .265, .110)), .08)
    d = smin(d, sdf.ellipsoid(p, (.17, -.185, -.050), (.185, .125, .115)), .07)
    d = smin(d, sdf.ellipsoid(p, (.17, .190, -.045), (.20, .105, .105)), .07)
    d = smin(d, sdf.capsule(p, (-.55, 0, 0), (-.02, 0, 0), .275, .232), .09)
    d = d + .014 * np.exp(-((x + .02) / .030) ** 2)      # chubby wrist fold
    fs = []
    for n, (b, dr, L, r) in FINGERS.items():
        m = b + dr * L * .52
        t = b + dr * (L - r * .8)
        f = smin(sdf.capsule(p, b - dr * .06, m, r * 1.10, r * 1.03), sdf.capsule(p, m, t, r * 1.03, r * .90), .02)
        f = smin(f, sdf.sphere(p, tuple(t), r * .95), .02)
        s = (x - m[0]) * dr[0] + (y - m[1]) * dr[1] + (z - m[2]) * dr[2]
        f = f + .006 * np.exp(-(s / .016) ** 2)          # joint crease
        fs.append(f)
        kx, ky, kz = b + A(-.01, 0, .115)
        if n != 'thumb':
            d = d + .010 * np.exp(-(((x - kx) / .045) ** 2 + ((y - ky) / .045) ** 2 + ((z - kz) / .06) ** 2))  # knuckle dimple
    f = fs[1]
    for g in fs[2:]:
        f = smin(f, g, .010)
    d = smin(d, f, .055)
    return smin(d, fs[0], .070)


def hand():
    m = sdf.polygonise(hand_sdf, (-.52, -.60, -.26), (1.0, .56, .26), .0165, 'baby_skin')
    base, rosy = np.array([.900, .560, .405]), np.array([.900, .350, .260])
    k = np.zeros(len(m.v))
    for n, (b, d, L, r) in FINGERS.items():
        t = b + d * L
        k = np.maximum(k, .60 * np.exp(-(np.linalg.norm(m.v - t, axis=1) / .10) ** 2))
        if n != 'thumb':
            k = np.maximum(k, .42 * np.exp(-(np.linalg.norm(m.v - b - A(0, 0, .06), axis=1) / .08) ** 2))
    m.attr['skin'] = base * (1 - k[:, None]) + rosy * k[:, None]
    m.n = None
    return m


def nails():
    """Fingernails with the finger each belongs to stored in an attribute."""
    ms = []
    for i, (n, (b, d, L, r)) in enumerate(FINGERS.items()):
        up = unit(A(0, 0, 1) - d * d[2]) if n != 'thumb' else unit(np.cross(d, A(.35, .9, -.25)) * -1)
        up = up if up[2] > 0 else -up
        s = np.cross(up, d)
        R = np.stack([d, s, up], 1)
        c = b + d * (L - r * .55) + up * r * .70
        t = ball(1, 18, 'nail', sz=(r * .62, r * .60, r * .30)).xf(mtx(R, c))
        t.attr['fid'] = np.full(len(t.v), float(i))
        ms.append(t)
    return join(ms)


# ---------------------------------------------------------------- clothes

TORSO = np.array([  # z, half width, half depth, forward offset
    (-.55, .62, .55, .0), (-.35, .92, .78, .0), (.0, 1.13, .96, -.03), (.45, 1.23, 1.08, -.08), (.95, 1.22, 1.08, -.10),
    (1.45, 1.13, .97, -.06), (1.95, 1.05, .84, -.01), (2.30, .97, .74, .02), (2.52, .80, .64, .02), (2.68, .60, .54, .01), (2.78, .50, .48, .0)])


def torso_ring(z):
    return [np.interp(z, _TS[:, 0], _TS[:, i]) for i in (1, 2, 3)]


_TS = catmull(TORSO, 12)


def torso(nu=150, nv=130):
    zs = np.linspace(-.55, 2.78, nv)
    rx, ry, oy = torso_ring(zs)
    a = np.arange(nu) * tau / nu
    c, s = np.cos(a), np.sin(a)
    e = 2 / 2.25
    X = np.sign(c) * np.abs(c) ** e
    Y = np.sign(s) * np.abs(s) ** e
    P = np.stack([X[:, None] * rx, Y[:, None] * ry + oy, np.broadcast_to(zs, (nu, nv))], -1)
    # relaxed cloth folds, strongest at the waist and armpits
    w = .5 + .5 * np.sin(zs * 2.1)
    f = .014 * np.sin(a[:, None] * 5 + zs * 2.2 + 1.3 * np.sin(zs * 1.7)) + .010 * np.sin(zs * 13 + 2.2 * np.sin(a * 2 + .5)[:, None])
    n = np.stack([X / 1.2, Y, np.zeros(nu)], 1)
    P = P + unit(n)[:, None] * (f * (.4 + .6 * w))[..., None]
    m = grid(P, cu=True, mat='pajama', uv=(np.linspace(0, 1, nu + 1) * 7.0, zs))
    out = [m]
    # rib collar, placket and buttons
    k = np.arange(96) * tau / 96
    col = np.stack([.505 * np.cos(k), .485 * np.sin(k), 2.76 + .05 * np.sin(k)], 1)
    out.append(tube(col, .072, 14, 'pajama_trim', closed=True))
    zz = np.linspace(.75, 2.70, 40)
    _, ryy, oyy = torso_ring(zz)
    pl = np.stack([np.zeros(40), -ryy + oyy - .012, zz], 1)
    b = np.linspace(-.105, .105, 9)
    G = pl[:, None] + np.stack([b, .018 * (np.abs(b) / .105) ** 4 + b * b * .55, 0 * b], 1)[None]
    out.append(grid(G, mat='pajama_trim', flip=True))
    for z in (1.02, 1.48, 1.94, 2.38):
        _, r, o = torso_ring(z)
        n = unit(A(0, -1, (torso_ring(z + .05)[1] - torso_ring(z - .05)[1]) * 5))
        bt = lathe([(0, .0), (.075, .0), (.082, .014), (.074, .030), (.055, .026), (0, .022)], 28, 'button', cap=False)
        holes = [ball(.010, 8, 'black_satin', sz=(1, 1, .5)).at(x, y, .024) for x in (-.020, .020) for y in (-.020, .020)]
        out.append(join([bt] + holes).xf(mtx(frame_z(n), (0, -r + o - .024, z))))
    return join(out)


def sleeve(nu=84, nv=150):
    """Left sleeve from the shoulder seam to a ribbed cuff, slightly too big for the arm."""
    L = UP + FO
    t = np.linspace(0, 1, nv)
    x = lerp(-.40, L - .10, t)
    r = np.interp(x, [-.40, -.15, .15, .55, 1.0, 1.35, 1.8, L - .22, L - .10], [.50, .555, .560, .515, .475, .465, .445, .420, .350])
    a = np.arange(nu) * tau / nu
    fold = .020 * np.sin(x * 15 + 1.6 * np.sin(a[:, None] * 2 + .4)) * (np.exp(-((x - UP) / .34) ** 2) + .75 * np.exp(-((x - L + .30) / .20) ** 2) + .45 * np.exp(-((x - .05) / .25) ** 2))
    fold = fold + .010 * np.sin(a[:, None] * 4 + x * 5)
    R = r + fold
    sag = -.045 * np.sin(np.clip(x / L, 0, 1) * pi)
    P = np.stack([np.broadcast_to(x, (nu, nv)), np.cos(a)[:, None] * R, np.sin(a)[:, None] * R + sag], -1) + SHOULDER
    m = grid(P, cu=True, mat='pajama', uv=(np.linspace(0, 1, nu + 1) * 3.0, x + .03), flip=False)
    cu = np.linspace(0, 1, 22)
    cx = L - .14 + .27 * cu
    cr = .335 + .020 * np.sin(cu * pi) - .010 * cu
    ribs = .007 * np.sin(a * 21)
    P = np.stack([np.broadcast_to(cx, (nu, 22)), np.cos(a)[:, None] * (cr + ribs[:, None]), np.sin(a)[:, None] * (cr + ribs[:, None])], -1) + SHOULDER
    c = grid(P, cu=True, mat='pajama_trim')
    end = P[:, -1]
    inner = np.stack([P[:, -1], P[:, -1] * (1, .0, .0) + (SHOULDER + (P[:, -1] - SHOULDER) * .90) * (0, 1, 1), P[:, -6] * (1, 0, 0) + (SHOULDER + (P[:, -6] - SHOULDER) * .86) * (0, 1, 1)], 1)
    c = join([c, grid(inner, cu=True, mat='pajama_trim')])
    return _outward(join([m, c]), SHOULDER)


def _outward(m, c):
    a, b, d = m.v[m.q[:, 0]], m.v[m.q[:, 1]], m.v[m.q[:, 2]]
    cen = m.v[m.q].mean(1) - c
    cen[:, 0] = 0
    if (np.cross(b - a, d - a) * cen).sum() < 0:
        m.q, m.quv = m.q[:, ::-1], m.quv[:, ::-1]
    return m


def neck():
    a = np.arange(60) * tau / 60
    z = np.linspace(2.55, 3.35, 14)
    r = np.interp(z, [2.55, 2.85, 3.35], [.50, .455, .56])
    P = np.stack([np.cos(a)[:, None] * r, np.sin(a)[:, None] * r * .95 + .02, np.broadcast_to(z, (60, 14))], -1)
    m = grid(P, cu=True, mat='baby_skin')
    m.attr['skin'] = np.tile([.880, .500, .360], (len(m.v), 1))
    return m


# ---------------------------------------------------------------- skin weights

def weights(kind, v):
    """Dict of bone name -> per-vertex weight."""
    x, y, z = v[:, 0], v[:, 1], v[:, 2]
    if kind == 'torso':
        a = ramp(z, .35, 1.15)
        b = ramp(z, 1.15, 2.05)
        n = ramp(z, 2.60, 3.0)
        w = {'pelvis': 1 - a, 'spine': a * (1 - b), 'chest': a * b * (1 - n), 'neck': n}
        s = ramp(np.abs(x), .55, 1.05) * ramp(z, 1.75, 2.25) * .55
        for t, k in ((1, 'L'), (-1, 'R')):
            q = s * (x * t > 0)
            w['clav.' + k] = q
            w['chest'] = w['chest'] * (1 - q)
        return w
    if kind == 'neck':
        n = ramp(z, 2.66, 2.92)
        h = ramp(z, 2.98, 3.28)
        return {'chest': 1 - n, 'neck': n * (1 - h), 'head': n * h}
    if kind == 'sleeve':
        s = x - SHOULDER[0]
        c = 1 - ramp(s, -.30, .22)
        e = ramp(s, UP - .30, UP + .30)
        h = ramp(s, UP + FO - .02, UP + FO + .12) * .5
        return {'clav.L': c, 'uparm.L': (1 - c) * (1 - e), 'foarm.L': e * (1 - h), 'hand.L': e * h}
    if kind == 'hand':   # v is relative to the wrist
        w = {'foarm.L': 1 - ramp(x, -.12, .10)}
        rest = 1 - w['foarm.L']
        D = {n: sdf.capsule((x, y, z), b - d * .02, b + d * L, r) for n, (b, d, L, r) in FINGERS.items()}
        ds = np.stack(list(D.values()))
        near = ds.argmin(0)
        used = np.zeros(len(v))
        for i, (n, (b, d, L, r)) in enumerate(FINGERS.items()):
            t = ((v - b) @ d) / L
            on = (near == i) * ramp(-ds[i], -.05, .01)
            g1 = on * ramp(t, -.16, .20)
            g2 = g1 * ramp(t, .36, .68)
            w[f'{n}1.L'] = (g1 - g2) * rest
            w[f'{n}2.L'] = g2 * rest
            used += g1 * rest
        w['hand.L'] = np.clip(rest - used, 0, 1)
        return w
    raise KeyError(kind)


def nail_weights(m):
    f = m.attr['fid'].astype(int)
    return {f'{n}2.L': (f == i).astype(float) for i, n in enumerate(FINGERS)}


# ---------------------------------------------------------------- forward kinematics

ORDER = list(JOINTS)
REST = {k: np.array(v[1], float) for k, v in JOINTS.items()}


def fk(root, R):
    """World matrices of every bone. root is 4x4; R maps bone -> 3x3 rotation in canonical axes."""
    W = {}
    for k in ORDER:
        p = JOINTS[k][0]
        r = R.get(k)
        m = np.eye(4)
        m[:3, 3] = REST[k] - (REST[p] if p else 0)
        if r is not None:
            m[:3, :3] = r
        W[k] = (W[p] if p else root) @ m
    return W


def basis(fwd, up):
    """Rotation taking +X to fwd and +Z as close as possible to up."""
    f = unit(np.asarray(fwd, float))
    u = np.asarray(up, float)
    u = unit(u - f * (u @ f))
    return np.stack([f, np.cross(u, f), u], 1)


def arm_ik(W, side, target, pole, hand_fwd, hand_up, reach=.995):
    """Solve shoulder and elbow so the wrist reaches target (world); returns local rotations."""
    s = 1 if side == 'L' else -1
    C = W['clav.' + side]
    o = (C @ np.append(REST['uparm.' + side] - REST['clav.' + side], 1))[:3]
    d = np.asarray(target, float) - o
    L = np.linalg.norm(d)
    L2 = np.clip(L, .35, (UP + FO) * reach)
    d = d / max(L, 1e-6)
    p = np.asarray(pole, float)
    p = unit(p - d * (p @ d))
    ca = np.clip((UP ** 2 + L2 ** 2 - FO ** 2) / (2 * UP * L2), -1, 1)
    sa = np.sqrt(1 - ca * ca)
    e = o + (d * ca + p * sa) * UP
    w = o + d * L2
    n = unit(np.cross(d, p)) * s         # hinge axis
    fx = lambda v: v * s                 # the right arm rests along -X
    def seg(a, b):
        f = unit(b - a)
        z = unit(np.cross(fx(f), np.cross(-p, fx(f)))) if False else None
        x = f * s
        y = n
        zc = np.cross(x, y)
        y = np.cross(zc, x)
        return np.stack([x, unit(y), unit(zc)], 1)
    Ru, Rf = seg(o, e), seg(e, w)
    Hw = np.stack([unit(np.asarray(hand_fwd, float)) * s, np.zeros(3), np.zeros(3)], 1)
    u = np.asarray(hand_up, float)
    u = unit(u - Hw[:, 0] * (u @ Hw[:, 0]))
    Hw[:, 2] = u
    Hw[:, 1] = np.cross(u, Hw[:, 0])
    P = C[:3, :3]
    return {'uparm.' + side: P.T @ Ru, 'foarm.' + side: Ru.T @ Rf, 'hand.' + side: Rf.T @ Hw}, w


def finger_rot(side, curl, spread=0., thumb=None):
    """Finger rotations; curl 0 is open and 1 is a fist. curl may be a list per finger."""
    s = 1 if side == 'L' else -1
    c = np.broadcast_to(np.asarray(curl, float), (4,))
    out = {}
    for i, n in enumerate(('index', 'middle', 'ring', 'pinky')):
        a1, a2 = 1.35 * c[i] + .05, 1.75 * c[i] + .08
        yaw = (i - 1.4) * .13 * spread
        out[f'{n}1.{side}'] = rot('z', yaw * s) @ rot('y', a1 * s)
        out[f'{n}2.{side}'] = rot('y', a2 * s)
    th = float(c.mean()) if thumb is None else thumb
    ax = unit(A(.35, .75, -.55)) * (1, s, s) * (1, 1, 1)
    from .geo import rot_axis
    out[f'thumb1.{side}'] = rot_axis(unit(A(.2, .9 * s, -.75 * s) if s > 0 else A(.2, -.9, .75) * (1, 1, 1)) , (.75 * th - .1))
    out[f'thumb2.{side}'] = rot_axis(unit(A(.55, .60 * s, -.55 * s)), 1.0 * th)
    return out
