"""Hair as sculpted geometry: locs, clumps, beards and brows that ride the scalp surface."""
import math

import numpy as np

import bl
import garment as G
from rig import unit


def sph(phi, el):
    """Direction for azimuth phi (0 = face, +90 = left ear) and elevation, degrees."""
    p, e = np.radians(phi), np.radians(el)
    return np.stack([np.sin(p) * np.cos(e), -np.cos(p) * np.cos(e), np.sin(e)], -1)


def angles(d):
    return np.degrees(np.arctan2(d[..., 0], -d[..., 1])), np.degrees(np.arcsin(np.clip(d[..., 2], -1, 1)))


class Scalp:
    def __init__(self, surf, center, line):
        """line: [(azimuth, elevation)] hairline from the forehead to the nape, mirrored."""
        self.surf, self.c = surf, np.asarray(center)
        a = np.array(line, float)
        self.line = lambda phi: np.interp(np.abs(phi), a[:, 0], a[:, 1])

    def point(self, d, lift=0.0):
        d = unit(d)
        r = self.surf.ray(self.c, d, last=True) or .1
        return self.c + d * (r + lift)

    def roots(self, n, seed=0, margin=0.0):
        rng = np.random.default_rng(seed)
        i = np.arange(9000) + .5
        el = np.degrees(np.arcsin(1 - 2 * i / 9000))
        ph = np.degrees((np.pi * (1 + 5 ** .5) * i) % (2 * np.pi)) - 180
        keep = el > self.line(ph) + margin
        d = sph(ph[keep], el[keep])
        # farthest-point sampling gives even partings
        pick = [int(np.argmin(np.abs(ph[keep]) + np.abs(el[keep] - self.line(ph[keep]))))]
        dist = np.full(len(d), 9.0)
        while len(pick) < min(n, len(d)):
            dist = np.minimum(dist, np.linalg.norm(d - d[pick[-1]], axis=1))
            pick.append(int(np.argmax(dist + rng.uniform(0, .01, len(d)))))
        return d[pick]


def tone(o, value):
    """Per-lock random stored on the mesh so colour variation survives joining and decimation."""
    a = o.data.attributes.new('tone', 'FLOAT', 'POINT')
    a.data.foreach_set('value', np.broadcast_to(np.asarray(value, dtype=np.float32), (len(o.data.vertices),)).copy())
    return o


def slerp(a, b, t):
    a, b = unit(a), unit(b)
    w = math.acos(float(np.clip(a.dot(b), -1, 1)))
    if w < 1e-4:
        return a
    return (math.sin((1 - t) * w) * a + math.sin(t * w) * b) / math.sin(w)


def loc(name, path, r0, r1, seed, sides=7, bump=.14, mats=(), n=None):
    """One lock: a lumpy twisted tube with a frayed tip."""
    rng = np.random.default_rng(seed)
    P = G.catmull(path, n or max(8, int(len(path) * 2.4)))
    m = len(P)
    t = np.linspace(0, 1, m)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    lump = 1 + bump * np.sin(s * 210 + rng.uniform(0, 6)) * .55 + bump * np.interp(s, np.linspace(0, s[-1], 14), rng.uniform(-1, 1, 14))
    r = (r0 + (r1 - r0) * t) * lump
    r[-1] *= .35
    r[-2] *= .8
    return tone(G.tube(name, P, r, sides, twist=rng.uniform(2, 5), squash=(1, .86), mats=mats), rng.uniform(0, 1))


def clump(name, path, w, thick=.35, seed=0, sides=6, tip=.05, root=.55, mats=(), n=12, up=None, power=1.6):
    """Flattened tapering lock for smooth hair; the profile has a centre ridge that catches light."""
    P = G.catmull(path, n)
    t = np.linspace(0, 1, n)
    r = w * np.minimum(root + (1 - root) * np.clip(t / .22, 0, 1), 1) * (1 - np.clip((t - .35) / .65, 0, 1) ** power * (1 - tip))
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    prof = np.stack([np.sin(a), np.cos(a) * thick * (1 + .35 * (np.cos(a) > .5))], 1)
    prof = np.stack([prof[:, 1], prof[:, 0]], 1)
    return tone(G.tube(name, P, r, up=up, profile=prof, mats=mats), np.random.default_rng(seed + 7).uniform(0, 1))


def tufts(name, pts, nor, flow, length, width, seed=0, lift=.35, curl=.3, jitter=.25, mats=(), segs=2):
    """Short facial hair: one bent ribbon per root, returned as a single mesh with its root ids."""
    rng = np.random.default_rng(seed)
    V, F, UV, N, root, tones = [], [], [], [], [], []
    for k, (p, n, f) in enumerate(zip(pts, nor, flow)):
        L = (length[k] if np.ndim(length) else length) * rng.uniform(.7, 1.3)
        w = (width[k] if np.ndim(width) else width) * rng.uniform(.75, 1.3)
        f = unit(f + rng.normal(0, jitter, 3))
        f = unit(f - n * f.dot(n))
        d = unit(f + n * lift * rng.uniform(.6, 1.4))
        side = unit(np.cross(n, d))
        side = unit(side + n * rng.uniform(-.8, .8))
        q = np.array(p, float) - n * .0008
        base, shade = len(V), rng.uniform(0, 1)
        tones += [shade] * (2 * segs + 1)
        for i in range(segs):
            t = i / segs
            c = q + d * L * t - n * (curl * L * t * t)
            ww = w * (1 - t) ** .6
            V += [c - side * ww, c + side * ww]
            UV += [(L * t, shade), (L * t, shade + .004)]
            root += [k, k]
        V.append(q + d * L - n * (curl * L))
        UV.append((L, shade + .002))
        root.append(k)
        g = unit(np.cross(d, side))
        N += [unit(g + n * .9 + d * .2)] * (2 * segs + 1)      # shade as a soft mass facing away from the skin
        for i in range(segs - 1):
            a = base + 2 * i
            F.append([a + 1, a, a + 2, a + 3])
        a = base + 2 * (segs - 1)
        F.append([a + 1, a, a + 2])
    o = bl.mesh(name, V, F, UV, F, mats=mats)
    o.data.normals_split_custom_set_from_vertices([tuple(q) for q in N])   # shade as a soft mass, not as cards
    tone(o, tones)
    return o, np.array(root)
