"""Mattress, pillows and the patchwork quilt draped over the sleeping baby."""
import sys
from math import cos, pi, sin, tau

import numpy as np

from . import babybody as B
from . import bl, cache, cloth, geo, layout as L, textures
from .geo import A, M, ball, chaikin, grid, join, lathe, lerp, ramp, rbox, rot, sweep, tube, unit
from .paint import fbm

QG = (188, 150)      # quilt grid


def body_capsules(W):
    """Collision capsules (a, b, ra, rb) for the torso, legs and feet from forward-kinematics matrices."""
    c = []

    def pt(bone, p):
        return (W[bone] @ np.append(np.asarray(p, float) - B.REST[bone], 1))[:3]
    tors = [('pelvis', 0., 1.02, .20), ('pelvis', .6, 1.12, .20), ('spine', 1.2, 1.09, .18), ('chest', 1.8, .92, .20), ('chest', 2.35, .74, .24)]
    for (b0, z0, r0, w0), (b1, z1, r1, w1) in zip(tors[:-1], tors[1:]):
        for s in (-1, 1):
            c.append((*pt(b0, (s * w0, -.05, z0)), *pt(b1, (s * w1, -.05, z1)), r0, r1))
    for s in 'LR':
        k = 1 if s == 'L' else -1
        th, kn, an = pt('thigh.' + s, B.REST['thigh.' + s]), pt('shin.' + s, B.REST['shin.' + s]), pt('foot.' + s, B.REST['foot.' + s])
        toe = pt('foot.' + s, B.REST['foot.' + s] + (0, -.55, -.05))
        c += [(*th, *kn, .62, .47), (*kn, *an, .47, .33), (*an, *toe, .30, .22)]
    return np.array(c)


def pillow(w, d, h, mat, nu=90, nv=70, seed=0, dent=None, piping=None):
    """Plump cushion with pinched corners, seam piping and gathered wrinkles."""
    rng = np.random.default_rng(seed)
    u = np.sin(np.linspace(-pi / 2, pi / 2, nu))
    v = np.sin(np.linspace(-pi / 2, pi / 2, nv))
    U, V = np.meshgrid(u, v, indexing='ij')
    ex = 1 - .075 * (1 - V ** 2)          # sides pull in between the corners
    ey = 1 - .085 * (1 - U ** 2)
    X, Y = U * ex * w / 2, V * ey * d / 2
    puff = ((1 - U ** 4) * (1 - V ** 4)) ** .55
    edge = np.minimum(1 - np.abs(U), 1 - np.abs(V))
    ang = np.arctan2(V, U)
    wr = np.sin(ang * 26 + 2 * np.sin(ang * 5 + seed)) * np.exp(-(edge / .16) ** 2) * ramp(edge, 0, .05)
    n = fbm(nv, nu, 3, 3, seed + 3)
    out = []
    for s in (1, -1):
        Z = s * (h / 2) * puff * (1 + .16 * (n - .5)) + s * .035 * wr
        if s > 0 and dent is not None:
            Z = Z - dent(X, Y)
        out.append(grid(np.stack([X, Y, Z], -1), mat=mat, uv=((u + 1) * w / 4, (v + 1) * d / 4), flip=s < 0))
    P = np.concatenate([np.stack([X[:, 0], Y[:, 0]], 1), np.stack([X[-1], Y[-1]], 1)[1:], np.stack([X[::-1, -1], Y[::-1, -1]], 1)[1:], np.stack([X[0, ::-1], Y[0, ::-1]], 1)[1:-1]])
    out.append(tube(np.column_stack([P, np.zeros(len(P))]), .050, 8, piping or mat, closed=True))
    return join(out)


def pillow_top(x, y):
    """Resting height of the main pillow under the head, used for contact tests."""
    cx, cy, w, d, h = L.PILLOW
    u, v = np.clip((x - cx) / (w / 2), -1, 1), np.clip((y - cy) / (d / 2), -1, 1)
    return h * ((1 - u ** 4) * (1 - v ** 4)) ** .55


def drape_quilt(W, start=None, steps=170, pin=None):
    nx, ny = QG
    x0, x1, y0, y1 = L.QUILT
    dx, dy = (x1 - x0) / (nx - 1), (y1 - y0) / (ny - 1)
    if start is None:
        X, Y = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny), indexing='ij')
        rng = np.random.default_rng(2)
        Z = 2.75 + .05 * fbm(ny, nx, 5, 3, 4)
        start = np.stack([X * (1 + .02 * np.sin(Y)), Y, Z], -1)
    return cloth.drape(start, dx, dy, body_capsules(W), steps=steps, pins=pin, thick=.085, bend=.30, fric=.30, damp=.965)


def surface_normals(P):
    n = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1))
    return unit(n)


def quilt_mesh(P):
    """Skin the draped sheet: quilted puffs, a bound hem and patch-aligned UVs."""
    nx, ny = P.shape[:2]
    qx, qy = textures.QN
    n = surface_normals(P)
    u, v = np.linspace(0, qx, nx), np.linspace(0, qy, ny)
    su, sv = np.abs(np.sin(pi * u))[:, None], np.abs(np.sin(pi * v))[None]
    puff = .085 * (su * sv) ** .38
    T = P + n * (puff + .015)[..., None]
    top = grid(T, mat='quilt', uv=(u / qx, v / qy))
    P2 = P - n * .02
    bot = grid(P2, mat='quilt_back', flip=True)
    rim = np.concatenate([P[:, 0], P[-1, 1:], P[-2::-1, -1], P[0, -2:0:-1]])
    hem = tube(rim + (0, 0, .02), .075, 8, 'quilt_hem', closed=True)
    return join([top, bot, hem]), T


def turndown(P, n=46, width=.95):
    """Sheet folded back over the quilt's upper edge."""
    nx, ny = P.shape[:2]
    N = surface_normals(P)
    k = int(round(width / (L.QUILT[3] - L.QUILT[2]) * (ny - 1)))
    lay = P[:, ny - 1 - k:] + N[:, ny - 1 - k:] * .135
    edge = P[:, -1] + (P[:, -1] - P[:, -2]) * 3 + (0, 0, .02)
    rows = [P[:, -1] - N[:, -1] * .04, edge - N[:, -1] * .0, edge + N[:, -1] * .10]
    G = np.concatenate([lay, np.stack(rows[::-1], 1)], 1)
    m = grid(G, mat='turndown', uv=(np.linspace(0, 2.2, nx), np.linspace(0, .3, G.shape[1])))
    lace = tube(lay[:, 0], .040, 8, 'lace')
    return join([m, lace])


def sleep_drape():
    """Rest-state quilt plus the shape-key targets used by the performance."""
    from . import performance as P

    def make():
        W0 = P.body_matrices(P.SLEEP)
        rest = drape_quilt(W0)
        out = {'rest': rest}
        nx, ny = QG
        # raised torso: walk the collider up in steps so folds develop continuously
        cur = rest
        for i, key in enumerate(('rise1', 'rise2')):
            for f in np.linspace(i / 2, (i + 1) / 2, 7)[1:]:
                cur = drape_quilt(P.body_matrices(P.blend(P.SLEEP, P.SIT, f)), cur, steps=14)
            cur = drape_quilt(P.body_matrices(P.blend(P.SLEEP, P.SIT, (i + 1) / 2)), cur, steps=40)
            out[key] = cur
        for s in 'LR':
            cur = rest
            for f in np.linspace(0, 1, 9)[1:]:
                cur = drape_quilt(P.body_matrices(P.blend(P.SLEEP, P.KICK[s], f)), cur, steps=12)
            out['kick' + s] = drape_quilt(P.body_matrices(P.KICK[s]), cur, steps=30)
        return out
    return cache.mesh('quilt_drape', [cloth, B.fk, B.arm_ik, body_capsules, drape_quilt, sleep_drape, P.body_matrices, P.SLEEP, P.SIT, P.KICK, L.QUILT, L.BABY, QG], make)


def breath_field(P):
    """Displacement of the quilt for a full breath: the belly swells, the chest follows."""
    x, y = P[..., 0], P[..., 1]
    n = surface_normals(P)
    g = np.exp(-(x / 1.7) ** 2 - ((y - L.BABY[1] - .85) / 1.55) ** 2) * ramp(P[..., 2], .3, 1.4)
    return (n * .35 + A(0, 0, .65)) * (.235 * g)[..., None]


class HeightField:
    """Bilinear height lookup on the draped quilt, falling back to the sheet."""

    def __init__(self, P, step=.06):
        x0, x1, y0, y1 = L.QUILT[0] - .6, L.QUILT[1] + .6, L.QUILT[2] - .6, L.QUILT[3] + .8
        self.x0, self.y0, self.s = x0, y0, step
        nx, ny = int((x1 - x0) / step) + 1, int((y1 - y0) / step) + 1
        H = np.zeros((nx, ny))
        Q = P.reshape(-1, 3)
        i, j = np.round((Q[:, 0] - x0) / step).astype(int), np.round((Q[:, 1] - y0) / step).astype(int)
        ok = (i >= 0) & (i < nx) & (j >= 0) & (j < ny)
        np.maximum.at(H, (i[ok], j[ok]), Q[ok, 2])
        for _ in range(3):       # close pinholes between samples
            h = H.copy()
            for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                h = np.maximum(h, np.roll(H, (a, b), (0, 1)) - .03)
            H = np.where(H <= 0.001, h, H)
        self.H = np.maximum(H, 0)

    def __call__(self, x, y):
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
        u, v = (x - self.x0) / self.s, (y - self.y0) / self.s
        nx, ny = self.H.shape
        inside = (u >= 0) & (v >= 0) & (u < nx - 1) & (v < ny - 1)
        i, j = np.clip(u.astype(int), 0, nx - 2), np.clip(v.astype(int), 0, ny - 2)
        a, b = np.clip(u - i, 0, 1), np.clip(v - j, 0, 1)
        h = (self.H[i, j] * (1 - a) + self.H[i + 1, j] * a) * (1 - b) + (self.H[i, j + 1] * (1 - a) + self.H[i + 1, j + 1] * a) * b
        return np.where(inside, h, 0.)


def mattress():
    w, d, h = L.BED_X * 2 + .5, L.BED_Y1 - L.BED_Y0 + .3, 2.3
    m = rbox(w, d, h, .55, 8, 'sheet').at(0, (L.BED_Y0 + L.BED_Y1) / 2, -h / 2)
    m.quv = np.stack([m.v[m.q][..., 0], m.v[m.q][..., 1]], -1) / 5.
    seam = []
    for z in (-.38, -h + .38):
        c = geo.rrect(w + .02, d + .02, .55, 8)
        seam.append(tube(np.column_stack([c + (0, (L.BED_Y0 + L.BED_Y1) / 2), np.full(len(c), z)]), .055, 8, 'quilt_hem', closed=True))
    return join([m] + seam)


def define_materials():
    D = bl.define
    s = bl.srgb
    fab = dict(rough=.88, spec=.2, sheen=.35)
    D('sheet', tex=textures.sheet(), bump=(26, .22, .03), **fab)
    D('quilt', tex=textures.quilt(), bump=(38, .30, .025), **fab)
    D('quilt_back', color=s('#f1e3ef'), **fab)
    D('quilt_hem', color=s('#c97a9a'), bump=(50, .3, .02), **fab)
    D('turndown', color=s('#fbf4e8'), bump=(30, .2, .02), **fab)
    D('lace', color=s('#ffffff'), bump=(60, .5, .02), **fab)
    D('pillow_main', color=s('#f7ead8'), bump=(24, .22, .03), **fab)
    D('pillow_plum', color=s('#8d4f86'), bump=(40, .35, .02), rough=.7, sheen=.8, spec=.3)
    D('pillow_gold', color=s('#eeb23c'), bump=(40, .35, .02), rough=.75, sheen=.6, spec=.3)
    D('pillow_sky', color=s('#8fbcd8'), bump=(40, .35, .02), **fab)
    D('knit', color=s('#e2725b'), bump=(9, .8, .06), rough=.9, sheen=.5, spec=.15)


def throw_blanket():
    """Chunky folded knit blanket over the foot of the bed."""
    ms = []
    for k in range(3):
        nu, nv = 120, 26
        u, v = np.linspace(0, 1, nu), np.linspace(0, 1, nv)
        U, V = np.meshgrid(u, v, indexing='ij')
        x = lerp(2.6, 6.9, U) + .05 * np.sin(V * 5 + k)
        y = lerp(-1.3, 1.3, V) * (1 - .04 * k)
        z = .20 + k * .23 + .10 * ((1 - (2 * V - 1) ** 6) * (1 - (2 * U - 1) ** 10)) + .018 * np.abs(np.sin(U * 90)) * np.abs(np.sin(V * 40 + np.floor(U * 28) * pi / 2))
        c = 'knit'
        ms.append(grid(np.stack([x, y, z], -1), mat=c))
        prof = np.stack([x[:, 0], y[:, 0]], 1)
        for e in (0, -1):
            ms.append(tube(np.stack([x[:, e], y[:, e], np.full(nu, .10 + k * .23)], 1), .125, 10, c))
        for e in (0, -1):
            ms.append(tube(np.stack([x[e], y[e], np.full(nv, .10 + k * .23)], 1), .125, 10, c))
    return join(ms)


def build(coll):
    """Create bedding objects. Returns (quilt object, turndown object, rest grid, height field)."""
    define_materials()
    d = sleep_drape()
    rest = d['rest'].astype(float)
    bl.obj(mattress(), 'mattress', coll)
    cx, cy, w, dd, h = L.PILLOW

    def dent(X, Y):
        return .50 * np.exp(-(X / 1.05) ** 2 - ((Y + .35) / 1.0) ** 2) + .55 * ramp(-Y, .6, 2.2) * np.exp(-(X / 1.5) ** 2)
    bl.obj(pillow(w, dd, h * 1.0, 'pillow_main', seed=1, dent=dent, piping='quilt_hem').at(0, 0, h / 2 - .02), 'pillow_main', coll, loc=(cx, cy, 0))
    bl.obj(pillow(3.6, 3.4, 1.3, 'pillow_plum', seed=2), 'pillow_plum', coll, loc=(-4.9, 7.9, .95), rot=(1.10, .05, .22))
    bl.obj(pillow(2.7, 2.6, 1.05, 'pillow_gold', seed=3), 'pillow_gold', coll, loc=(1.75, 8.35, .80), rot=(1.12, -.06, -.12))
    top, T = quilt_mesh(rest)
    q = bl.obj(top, 'quilt', coll)
    bl.obj(throw_blanket().scale(.90, 1, .62), 'throw', coll, loc=(.62, -.72, 0))
    keys = {k: quilt_mesh(d[k].astype(float))[0].v for k in ('rise1', 'rise2', 'kickL', 'kickR')}
    keys['breath'] = quilt_mesh(rest + breath_field(rest))[0].v
    bl.shape_keys(q, top.v, keys)
    td = turndown(rest)
    t = bl.obj(td, 'turndown', coll)
    tk = {k: turndown(d[k].astype(float)).v for k in ('rise1', 'rise2', 'kickL', 'kickR')}
    tk['breath'] = turndown(rest + breath_field(rest)).v
    bl.shape_keys(t, td.v, tk)
    return q, t, rest, HeightField(rest + surface_normals(rest) * .10)
