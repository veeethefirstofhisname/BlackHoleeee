"""Numpy mesh toolkit.

Every asset in the film is built from the primitives in this file: lofted grids, lathes, sweeps,
rounded boxes, bevelled extrusions and polygonised signed distance fields. Nothing here depends on
Blender, so geometry can be generated and unit-tested without a render engine.
"""
from math import cos, pi, sin, tau

import numpy as np

_MATS = []


def mid(name):
    """Global id of a material name. Objects turn these ids into material slots."""
    if name not in _MATS:
        _MATS.append(name)
    return _MATS.index(name)


def mat_name(i):
    return _MATS[i]


def A(*x):
    return np.array(x, float)


def unit(v, axis=-1):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=axis, keepdims=True), 1e-12)


def lerp(a, b, t):
    return a + (b - a) * t


def smooth01(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def ramp(x, a, b):
    """Smoothstep from a to b."""
    return smooth01((np.asarray(x, float) - a) / (b - a))


class M:
    """Mesh container: vertices, triangles, quads, per-face material ids and per-corner UVs."""

    def __init__(self, v=None, t=None, q=None, mat='default', tuv=None, quv=None, n=None):
        self.v = np.zeros((0, 3)) if v is None else np.asarray(v, float).reshape(-1, 3)
        self.t = np.zeros((0, 3), int) if t is None else np.asarray(t, int).reshape(-1, 3)
        self.q = np.zeros((0, 4), int) if q is None else np.asarray(q, int).reshape(-1, 4)
        m = mid(mat) if isinstance(mat, str) else mat
        self.tm = np.full(len(self.t), m, int)
        self.qm = np.full(len(self.q), m, int)
        self.tuv = np.zeros((len(self.t), 3, 2)) if tuv is None else np.asarray(tuv, float)
        self.quv = np.zeros((len(self.q), 4, 2)) if quv is None else np.asarray(quv, float)
        self.n = n  # optional vertex normals
        self.attr = {}

    def copy(self):
        o = M(self.v.copy(), self.t.copy(), self.q.copy())
        o.tm, o.qm = self.tm.copy(), self.qm.copy()
        o.tuv, o.quv = self.tuv.copy(), self.quv.copy()
        o.n = None if self.n is None else self.n.copy()
        o.attr = {k: a.copy() for k, a in self.attr.items()}
        return o

    def xf(self, mtx):
        """Return a copy transformed by a 4x4 or 3x3 matrix."""
        o = self.copy()
        mtx = np.asarray(mtx, float)
        r = mtx[:3, :3]
        o.v = o.v @ r.T
        if mtx.shape == (4, 4):
            o.v = o.v + mtx[:3, 3]
        if o.n is not None:
            o.n = unit(o.n @ np.linalg.inv(r))
        if np.linalg.det(r) < 0:
            o.t = o.t[:, ::-1]
            o.q = o.q[:, ::-1]
            o.tuv = o.tuv[:, ::-1]
            o.quv = o.quv[:, ::-1]
        return o

    def at(self, x=0, y=0, z=0):
        o = self.copy()
        o.v = o.v + A(x, y, z)
        return o

    def scale(self, sx, sy=None, sz=None):
        sy = sx if sy is None else sy
        sz = sx if sz is None else sz
        return self.xf(np.diag([sx, sy, sz]))

    def rx(self, a):
        return self.xf(rot('x', a))

    def ry(self, a):
        return self.xf(rot('y', a))

    def rz(self, a):
        return self.xf(rot('z', a))

    def mat(self, name):
        i = mid(name)
        self.tm[:] = i
        self.qm[:] = i
        return self

    def bounds(self):
        return self.v.min(0), self.v.max(0)

    def __add__(self, other):
        return join([self, other])

    def tris(self):
        q = self.q
        return np.concatenate([self.t, q[:, [0, 1, 2]], q[:, [0, 2, 3]]])


def join(ms):
    ms = [m for m in ms if m is not None and len(m.v)]
    if not ms:
        return M()
    o = M()
    off = np.cumsum([0] + [len(m.v) for m in ms])
    o.v = np.concatenate([m.v for m in ms])
    o.t = np.concatenate([m.t + k for m, k in zip(ms, off)])
    o.q = np.concatenate([m.q + k for m, k in zip(ms, off)])
    o.tm = np.concatenate([m.tm for m in ms])
    o.qm = np.concatenate([m.qm for m in ms])
    o.tuv = np.concatenate([m.tuv for m in ms])
    o.quv = np.concatenate([m.quv for m in ms])
    keys = set()
    for m in ms:
        keys |= set(m.attr)
    for k in keys:
        o.attr[k] = np.concatenate([m.attr.get(k, np.zeros(len(m.v))) for m in ms])
    if all(m.n is not None for m in ms):
        o.n = np.concatenate([m.n for m in ms])
    return o


# ---------------------------------------------------------------- transforms

def rot(axis, a):
    c, s = cos(a), sin(a)
    if axis == 'x':
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], float)
    if axis == 'y':
        return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], float)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], float)


def rot_axis(axis, a):
    x, y, z = unit(axis)
    c, s = cos(a), sin(a)
    C = 1 - c
    return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s],
                     [y * x * C + z * s, c + y * y * C, y * z * C - x * s],
                     [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])


def mtx(r=None, t=(0, 0, 0)):
    m = np.eye(4)
    if r is not None:
        m[:3, :3] = r
    m[:3, 3] = t
    return m


def frame_z(d, up=(0, 0, 1)):
    """Rotation whose +Z column is d and whose +X column is perpendicular to up."""
    d = unit(np.asarray(d, float))
    u = np.asarray(up, float)
    if abs(d @ unit(u)) > .999:
        u = A(1, 0, 0) if abs(d[0]) < .9 else A(0, 1, 0)
    x = unit(np.cross(u, d))
    return np.stack([x, np.cross(d, x), d], 1)


# ---------------------------------------------------------------- curves

def chaikin(p, it=3, closed=False):
    """Corner-cutting subdivision: a smooth curve that never overshoots its control polygon."""
    p = np.asarray(p, float)
    for _ in range(it):
        if closed:
            n = np.roll(p, -1, 0)
            p = np.stack([.75 * p + .25 * n, .25 * p + .75 * n], 1).reshape(-1, p.shape[1])
        else:
            a, b = p[:-1], p[1:]
            m = np.stack([.75 * a + .25 * b, .25 * a + .75 * b], 1).reshape(-1, p.shape[1])
            p = np.concatenate([p[:1], m, p[-1:]])
    return p


def catmull(p, n=12, closed=False):
    """Centripetal Catmull-Rom through the points."""
    p = np.asarray(p, float)
    if closed:
        q = np.concatenate([p[-1:], p, p[:2]])
    else:
        q = np.concatenate([2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]])
    out = []
    for i in range(len(q) - 3):
        a, b, c, d = q[i:i + 4]
        t0 = 0
        t1 = t0 + max(np.linalg.norm(b - a), 1e-6) ** .5
        t2 = t1 + max(np.linalg.norm(c - b), 1e-6) ** .5
        t3 = t2 + max(np.linalg.norm(d - c), 1e-6) ** .5
        t = np.linspace(t1, t2, n, endpoint=False)[:, None]
        A1 = (t1 - t) / (t1 - t0) * a + (t - t0) / (t1 - t0) * b
        A2 = (t2 - t) / (t2 - t1) * b + (t - t1) / (t2 - t1) * c
        A3 = (t3 - t) / (t3 - t2) * c + (t - t2) / (t3 - t2) * d
        B1 = (t2 - t) / (t2 - t0) * A1 + (t - t0) / (t2 - t0) * A2
        B2 = (t3 - t) / (t3 - t1) * A2 + (t - t1) / (t3 - t1) * A3
        out.append((t2 - t) / (t2 - t1) * B1 + (t - t1) / (t2 - t1) * B2)
    out = np.concatenate(out)
    return out if closed else np.concatenate([out, p[-1:]])


def resample(p, n=None, step=None, closed=False):
    p = np.asarray(p, float)
    if closed:
        p = np.concatenate([p, p[:1]])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    if n is None:
        n = max(int(round(s[-1] / step)) + 1, 2)
    t = np.linspace(0, s[-1], n + (1 if closed else 0))
    o = np.stack([np.interp(t, s, p[:, k]) for k in range(p.shape[1])], 1)
    return o[:-1] if closed else o


def arc(cx, cy, r, a0, a1, n=12):
    a = np.linspace(a0, a1, n)
    return np.stack([cx + r * np.cos(a), cy + r * np.sin(a)], 1)


def transport_frames(p, up=(0, 0, 1)):
    """Rotation-minimising frames along a polyline: tangent, side, normal."""
    p = np.asarray(p, float)
    t = unit(np.gradient(p, axis=0))
    n = np.zeros_like(p)
    u = np.asarray(up, float)
    if abs(t[0] @ unit(u)) > .95:
        u = A(1, 0, 0) if abs(t[0][0]) < .8 else A(0, 1, 0)
    n[0] = unit(u - t[0] * (u @ t[0]))
    for i in range(1, len(p)):
        v = n[i - 1] - t[i] * (n[i - 1] @ t[i])
        n[i] = unit(v)
    return t, np.cross(t, n), n


# ---------------------------------------------------------------- surfaces

def grid(P, cu=False, cv=False, mat='default', uv=None, flip=False):
    """Quad surface from an (nu, nv, 3) array of points; cu / cv close the grid."""
    P = np.asarray(P, float)
    nu, nv = P.shape[:2]
    iu = np.arange(nu if cu else nu - 1)
    iv = np.arange(nv if cv else nv - 1)
    a, b = np.meshgrid(iu, iv, indexing='ij')
    a, b = a.ravel(), b.ravel()
    a1, b1 = (a + 1) % nu, (b + 1) % nv
    q = np.stack([a * nv + b, a1 * nv + b, a1 * nv + b1, a * nv + b1], 1)
    if uv is None:
        U = np.linspace(0, 1, nu + (1 if cu else 0))
        V = np.linspace(0, 1, nv + (1 if cv else 0))
    else:
        U, V = uv
    quv = np.stack([np.stack([U[a], V[b]], 1), np.stack([U[a + 1], V[b]], 1),
                    np.stack([U[a + 1], V[b + 1]], 1), np.stack([U[a], V[b + 1]], 1)], 1)
    if flip:
        q, quv = q[:, ::-1], quv[:, ::-1]
    return M(P.reshape(-1, 3), q=q, mat=mat, quv=quv)


def fan(ring, center, mat='default', flip=False):
    ring = np.asarray(ring, float)
    n = len(ring)
    v = np.concatenate([ring, [center]])
    i = np.arange(n)
    t = np.stack([i, (i + 1) % n, np.full(n, n)], 1)
    if flip:
        t = t[:, ::-1]
    return M(v, t=t, mat=mat)


def lathe(prof, n=48, mat='default', cap=True, a0=0, a1=tau):
    """Surface of revolution about Z. prof is (r, z) from bottom to top along the outside."""
    prof = np.asarray(prof, float)
    full = abs(a1 - a0 - tau) < 1e-6
    a = np.linspace(a0, a1, n, endpoint=not full)
    r, z = prof[:, 0], prof[:, 1]
    P = np.stack([np.outer(np.cos(a), r), np.outer(np.sin(a), r),
                  np.broadcast_to(z, (n, len(z)))], -1)
    m = grid(P, cu=full, mat=mat)
    if cap and full:
        parts = [m]
        if r[0] > 1e-5:
            parts.append(fan(P[:, 0], (0, 0, z[0]), mat, flip=True))
        if r[-1] > 1e-5:
            parts.append(fan(P[:, -1], (0, 0, z[-1]), mat))
        m = join(parts)
    return m


def sweep(path, section, frames=None, mat='default', closed_path=False, caps=True, scale=None,
          up=(0, 0, 1), twist=None):
    """Sweep a closed 2D section (side, normal) along a 3D path."""
    path = np.asarray(path, float)
    sec = np.asarray(section, float)
    t, s, n = transport_frames(path, up) if frames is None else frames
    k = np.ones(len(path)) if scale is None else np.asarray(scale, float)
    if twist is not None:
        c, w = np.cos(twist)[:, None], np.sin(twist)[:, None]
        s, n = s * c + n * w, n * c - s * w
    P = path[:, None] + (s[:, None] * sec[None, :, :1] + n[:, None] * sec[None, :, 1:]) * k[:, None, None]
    m = grid(P, cu=closed_path, cv=True, mat=mat)
    if caps and not closed_path:
        m = join([m, fan(P[0], P[0].mean(0), mat), fan(P[-1], P[-1].mean(0), mat, flip=True)])
    return m


def circle2(r=1, n=16):
    a = np.arange(n) * tau / n
    return np.stack([np.cos(a), np.sin(a)], 1) * r


def tube(path, r, n=14, mat='default', closed=False, round_caps=True, up=(0, 0, 1)):
    """Tube with a radius per point and hemispherical ends."""
    path = np.asarray(path, float)
    r = np.broadcast_to(np.asarray(r, float), (len(path),)).copy()
    if round_caps and not closed:
        d0 = unit(path[0] - path[1])
        d1 = unit(path[-1] - path[-2])
        a = np.linspace(pi / 2, 0, 6)[:-1]
        p0 = path[0] + d0 * (np.sin(a) * r[0])[:, None]
        p1 = path[-1] + d1 * (np.sin(a) * r[-1])[::-1][:, None]
        path = np.concatenate([p0, path, p1])
        r = np.concatenate([np.cos(a) * r[0] + 1e-5, r, (np.cos(a) * r[-1] + 1e-5)[::-1]])
    return sweep(path, circle2(1, n), mat=mat, closed_path=closed, scale=r, caps=not closed, up=up)


def ball(r=1, n=32, mat='default', c=(0, 0, 0), sz=(1, 1, 1)):
    a = np.linspace(-pi / 2, pi / 2, n // 2 + 1)
    p = np.stack([np.cos(a) * r, np.sin(a) * r], 1)
    p[0, 0] = p[-1, 0] = 0
    return lathe(p, n, mat, cap=False).scale(*sz).at(*c)


def torus(R, r, n=48, k=16, mat='default', a0=0, a1=tau):
    full = abs(a1 - a0 - tau) < 1e-6
    a = np.linspace(a0, a1, n, endpoint=not full)
    b = np.arange(k) * tau / k
    P = np.stack([np.outer(np.cos(a), R + r * np.cos(b)), np.outer(np.sin(a), R + r * np.cos(b)),
                  np.broadcast_to(r * np.sin(b), (n, k))], -1)
    return grid(P, cu=full, cv=True, mat=mat)


def rbox(sx, sy, sz, r=.05, seg=4, mat='default', c=(0, 0, 0)):
    """Box with true rounded edges and corners. Sizes are full extents."""
    h = np.array([sx, sy, sz], float) / 2
    r = min(r, h.min() * .999)
    a = np.linspace(-pi / 4, pi / 4, 2 * seg + 1)
    d = np.concatenate([np.tan(a[:seg + 1]), np.tan(a[seg:])])
    sg = np.concatenate([-np.ones(seg + 1), np.ones(seg + 1)])
    n = len(d)
    U, V = np.meshgrid(d, d, indexing='ij')
    SU, SV = np.meshgrid(sg, sg, indexing='ij')
    out = []
    for ax in range(3):
        for s in (-1, 1):
            D = np.zeros((n, n, 3))
            S = np.zeros((n, n, 3))
            u, w = (ax + 1) % 3, (ax + 2) % 3
            D[..., ax], D[..., u], D[..., w] = s, U, V
            S[..., ax], S[..., u], S[..., w] = s, SU, SV
            P = S * (h - r) + unit(D) * r
            uvu = (P[:, 0, u] / (2 * h[u]) + .5, P[0, :, w] / (2 * h[w]) + .5)
            out.append(grid(P, mat=mat, flip=s < 0, uv=uvu))
    return weld(join(out)).at(*c)


def weld(m, tol=1e-5):
    """Merge coincident vertices."""
    key = np.round(m.v / tol).astype(np.int64)
    _, idx, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    o = m.copy()
    o.v = m.v[idx]
    o.t = inv[m.t]
    o.q = inv[m.q]
    o.n = None if m.n is None else m.n[idx]
    o.attr = {k: a[idx] for k, a in m.attr.items()}
    bad = (o.t[:, 0] == o.t[:, 1]) | (o.t[:, 1] == o.t[:, 2]) | (o.t[:, 2] == o.t[:, 0])
    o.t, o.tm, o.tuv = o.t[~bad], o.tm[~bad], o.tuv[~bad]
    return o


def poly_area(p):
    x, y = p[:, 0], p[:, 1]
    return .5 * np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)


def offset_poly(p, d):
    """Offset a counter-clockwise polygon inward by d using averaged edge normals."""
    e0 = unit(p - np.roll(p, 1, 0))
    e1 = unit(np.roll(p, -1, 0) - p)
    n0 = np.stack([-e0[:, 1], e0[:, 0]], 1)
    n1 = np.stack([-e1[:, 1], e1[:, 0]], 1)
    n = unit(n0 + n1)
    k = 1 / np.maximum((n * n0).sum(1), .45)
    return p + n * (d * k)[:, None]


def _earcut(p):
    """Ear clipping for simple counter-clockwise polygons."""
    idx = list(range(len(p)))
    out = []
    guard = 0
    while len(idx) > 3 and guard < 20000:
        guard += 1
        best = None
        n = len(idx)
        P = p[idx]
        prev, nxt = np.roll(P, 1, 0), np.roll(P, -1, 0)
        cr = (P[:, 0] - prev[:, 0]) * (nxt[:, 1] - prev[:, 1]) - (P[:, 1] - prev[:, 1]) * (nxt[:, 0] - prev[:, 0])
        order = np.argsort(-cr / (np.linalg.norm(nxt - prev, axis=1) ** 2 + 1e-9))
        for k in order:
            if cr[k] <= 1e-14:
                break
            a, b, c = prev[k], P[k], nxt[k]

            def side(u, w):
                return (w[0] - u[0]) * (P[:, 1] - u[1]) - (w[1] - u[1]) * (P[:, 0] - u[0])
            inside = (side(a, b) > 1e-12) & (side(b, c) > 1e-12) & (side(c, a) > 1e-12)
            if not inside.any():
                best = k
                break
        if best is None:
            best = int(np.argmax(cr))
        k = best
        out.append((idx[k - 1], idx[k], idx[(k + 1) % n]))
        idx.pop(k)
    if len(idx) == 3:
        out.append(tuple(idx))
    return np.array(out, int).reshape(-1, 3)


def extrude(poly, depth, bevel=.02, seg=3, mat='default', side_mat=None):
    """Bevelled prism: a 2D polygon in XY extruded from z=0 to z=depth."""
    p = np.asarray(poly, float)
    if poly_area(p) < 0:
        p = p[::-1]
    bevel = min(bevel, depth / 2 * .98)
    a = np.linspace(0, pi / 2, seg + 1)
    ins = [bevel * (1 - sin(x)) for x in a]
    zs = [bevel * (1 - cos(x)) for x in a]
    rings = [np.column_stack([offset_poly(p, i), np.full(len(p), z)]) for i, z in zip(ins, zs)]
    rings += [np.column_stack([offset_poly(p, i), np.full(len(p), depth - z)])
              for i, z in zip(ins[::-1], zs[::-1])]
    P = np.stack(rings, 0)
    side = grid(P, cv=True, mat=side_mat or mat, flip=True)
    tri = _earcut(rings[0][:, :2])
    lo, hi = p.min(0), p.max(0)
    uv = (rings[0][:, :2] - lo) / np.maximum(hi - lo, 1e-9)
    bot = M(rings[0], t=tri[:, ::-1], mat=mat, tuv=uv[tri[:, ::-1]])
    top = M(rings[-1], t=tri, mat=mat, tuv=uv[tri])
    return weld(join([side, bot, top]))


def heart(n=40):
    t = np.linspace(0, tau, n, endpoint=False)
    return np.stack([16 * np.sin(t) ** 3, 13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)], 1)[::-1] / 17


def star(n=5, r0=1, r1=.45, rnd=2, a=pi / 2):
    k = np.arange(2 * n)
    r = np.where(k % 2 == 0, r0, r1)
    p = np.stack([np.cos(a + k * pi / n) * r, np.sin(a + k * pi / n) * r], 1)
    return chaikin(p, rnd, True) if rnd else p


def rrect(w, h, r, n=6):
    """Rounded rectangle polygon centred on the origin, counter-clockwise."""
    r = min(r, w / 2 * .999, h / 2 * .999)
    c = [(w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, pi / 2),
         (-w / 2 + r, -h / 2 + r, pi), (w / 2 - r, -h / 2 + r, 3 * pi / 2)]
    return np.concatenate([arc(x, y, r, a, a + pi / 2, n) for x, y, a in c])
