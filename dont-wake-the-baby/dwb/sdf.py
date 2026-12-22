"""Signed distance fields and their polygonisation.

Organic and cast-metal shapes (car bodies, the baby, plush toys) are modelled as smooth boolean
combinations of distance fields, which gives continuous fillets everywhere, then polygonised and
shaded with normals taken from the analytic field.
"""
import numpy as np
from skimage.measure import marching_cubes

from .geo import M, unit


def smin(a, b, k):
    if k <= 0:
        return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * .25


def smax(a, b, k):
    return -smin(-a, -b, k)


def sub(a, b, k=0.):
    """a minus b."""
    return smax(a, -b, k)


def union(ds, k):
    d = ds[0]
    for e in ds[1:]:
        d = smin(d, e, k)
    return d


def length(*c):
    return np.sqrt(sum(x * x for x in c))


def sphere(p, c, r):
    return length(p[0] - c[0], p[1] - c[1], p[2] - c[2]) - r


def ellipsoid(p, c, r):
    x, y, z = (p[0] - c[0]), (p[1] - c[1]), (p[2] - c[2])
    k0 = length(x / r[0], y / r[1], z / r[2])
    k1 = length(x / r[0] ** 2, y / r[1] ** 2, z / r[2] ** 2)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-9)


def box(p, c, h, r=0.):
    """Rounded box with half extents h (r is included in h)."""
    q = [np.abs(p[i] - c[i]) - (h[i] - r) for i in range(3)]
    out = length(*[np.maximum(x, 0) for x in q])
    return out + np.minimum(np.maximum(q[0], np.maximum(q[1], q[2])), 0) - r


def capsule(p, a, b, r0, r1=None):
    """Capsule with linearly varying radius."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    ab = b - a
    t = sum((p[i] - a[i]) * ab[i] for i in range(3)) / (ab @ ab)
    t = np.clip(t, 0, 1)
    r1 = r0 if r1 is None else r1
    return length(*[p[i] - a[i] - ab[i] * t for i in range(3)]) - (r0 + (r1 - r0) * t)


def cyl(p, c, r, h, axis=2, rnd=0.):
    """Cylinder of half height h along an axis, optionally rounded."""
    o = [i for i in range(3) if i != axis]
    d0 = length(p[o[0]] - c[o[0]], p[o[1]] - c[o[1]]) - (r - rnd)
    d1 = np.abs(p[axis] - c[axis]) - (h - rnd)
    return np.minimum(np.maximum(d0, d1), 0) + length(np.maximum(d0, 0), np.maximum(d1, 0)) - rnd


def ring(p, c, R, r, axis=2):
    o = [i for i in range(3) if i != axis]
    q = length(p[o[0]] - c[o[0]], p[o[1]] - c[o[1]]) - R
    return length(q, p[axis] - c[axis]) - r


def poly2(x, y, poly):
    """Signed distance to a closed polygon, evaluated on broadcastable coordinate arrays."""
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
    shp = x.shape
    x, y = x.ravel(), y.ravel()
    a = np.asarray(poly, float)
    b = np.roll(a, -1, 0)
    d = np.full(len(x), np.inf)
    w = np.zeros(len(x), int)
    for (ax, ay), (bx, by) in zip(a, b):
        ex, ey = bx - ax, by - ay
        px, py = x - ax, y - ay
        t = np.clip((px * ex + py * ey) / max(ex * ex + ey * ey, 1e-18), 0, 1)
        d = np.minimum(d, (px - ex * t) ** 2 + (py - ey * t) ** 2)
        cr = ex * py - ey * px
        w += ((ay <= y) & (by > y) & (cr > 0)).astype(int) - ((ay > y) & (by <= y) & (cr < 0)).astype(int)
    return (np.sqrt(d) * np.where(w != 0, -1, 1)).reshape(shp)


def line2(x, y, pts):
    """Unsigned distance to an open polyline."""
    pts = np.asarray(pts, float)
    d = np.inf
    for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
        ex, ey = bx - ax, by - ay
        t = np.clip(((x - ax) * ex + (y - ay) * ey) / max(ex * ex + ey * ey, 1e-18), 0, 1)
        d = np.minimum(d, (x - ax - ex * t) ** 2 + (y - ay - ey * t) ** 2)
    return np.sqrt(d)


def coords(lo, hi, h):
    ax = [np.arange(l - h, u + 2 * h, h) for l, u in zip(lo, hi)]
    return ax, (ax[0][:, None, None], ax[1][None, :, None], ax[2][None, None, :])


def polygonise(fn, lo, hi, h, mat='default', normals=True, project=1):
    """Marching cubes on fn(p) with vertices pulled onto the surface and analytic normals."""
    ax, p = coords(lo, hi, h)
    vol = np.broadcast_to(fn(p), tuple(len(a) for a in ax)).astype(np.float32)
    v, f, _, _ = marching_cubes(vol, 0., spacing=(h, h, h), gradient_direction='descent')
    v = v.astype(float) + np.array([a[0] for a in ax])

    def ev(q):
        return np.broadcast_to(fn((q[:, 0], q[:, 1], q[:, 2])), (len(q),))

    def gradient(q, e):
        g = np.empty_like(q)
        for i in range(3):
            o = np.zeros(3)
            o[i] = e
            g[:, i] = (ev(q + o) - ev(q - o)) / (2 * e)
        return g
    n = None
    if project or normals:
        for _ in range(project):
            g = gradient(v, h * .35)
            v = v - np.clip(ev(v)[:, None] * g / np.maximum((g * g).sum(1, keepdims=True), .05), -h * .5, h * .5)
        if normals:
            n = unit(gradient(v, h * .5))
    return M(v, t=f, mat=mat, n=n)


def project_to(fn, v, it=4, e=1e-3, step=.2):
    """Pull points onto the zero set of fn along its gradient."""
    v = v.copy()
    for _ in range(it):
        d = np.broadcast_to(fn((v[:, 0], v[:, 1], v[:, 2])), (len(v),))
        g = np.empty_like(v)
        for i in range(3):
            o = np.zeros(3)
            o[i] = e
            a, b = v + o, v - o
            g[:, i] = (fn((a[:, 0], a[:, 1], a[:, 2])) - fn((b[:, 0], b[:, 1], b[:, 2]))) / (2 * e)
        v = v - np.clip(d[:, None] * g / np.maximum((g * g).sum(1, keepdims=True), .05), -step, step)
    return v
