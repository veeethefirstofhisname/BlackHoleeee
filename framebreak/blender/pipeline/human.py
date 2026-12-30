"""Anatomical base: MakeHuman hm08 topology (CC0) shaped by weighted morph targets.

build(spec) returns raw numpy data (metres, Blender axes, facing -Y) so garments,
armour and hair can be modelled against the exact body they will be worn on.
"""
import gzip
import json
from functools import lru_cache

import numpy as np

from paths import MPFB, MH

SCALE = 0.1
BODY_VERTS = 13380


def to_blender(v):
    v = np.asarray(v, dtype=np.float64)
    return np.stack([v[:, 0], -v[:, 2], v[:, 1]], axis=1) * SCALE


@lru_cache(None)
def base():
    verts, uvs, faces, fuv, groups = [], [], [], [], []
    g = ''
    for line in open(MPFB / '3dobjs' / 'base.obj'):
        p = line.split()
        if not p:
            continue
        if p[0] == 'v':
            verts.append([float(x) for x in p[1:4]])
        elif p[0] == 'vt':
            uvs.append([float(x) for x in p[1:3]])
        elif p[0] == 'g':
            g = p[1]
        elif p[0] == 'f':
            idx = [q.split('/') for q in p[1:]]
            faces.append([int(q[0]) - 1 for q in idx])
            fuv.append([int(q[1]) - 1 for q in idx])
            groups.append(g)
    return np.array(verts), np.array(uvs), faces, fuv, groups


@lru_cache(None)
def vertex_groups():
    d = json.load(open(MPFB / 'mesh_metadata' / 'basemesh_vertex_groups.json'))
    return {k: np.concatenate([np.arange(a, b + 1) for a, b in v]) for k, v in d.items()}


@lru_cache(None)
def target(name):
    """Load one morph target. `name` is relative to the target folder, or unit:<arkit name>."""
    if name.startswith('unit:'):
        path = MH / 'faceunits01' / 'targets' / 'faceunits' / (name[5:] + '.target')
        text = open(path).read()
    else:
        path = MPFB / 'targets' / (name + '.target.gz')
        text = gzip.open(path, 'rt').read()
    out = np.zeros((19158, 3))
    for line in text.splitlines():
        if not line or line[0] == '#':
            continue
        i, x, y, z = line.split()
        out[int(i)] = float(x), float(y), float(z)
    return out


def _pair(v, lo, mid, hi):
    """Piecewise macro slider: 0 -> lo, .5 -> mid, 1 -> hi."""
    v = min(1.0, max(0.0, v))
    return {lo: 1 - v * 2, mid: v * 2} if v < .5 else {mid: 2 - v * 2, hi: v * 2 - 1}


def macro_targets(spec):
    gender = {'male': spec.get('gender', 1.0), 'female': 1 - spec.get('gender', 1.0)}
    a = spec.get('age', .5)
    age = {'child': 1 - (a - .1875) / .3125, 'young': (a - .1875) / .3125} if a < .5 else {'young': 2 - a * 2, 'old': a * 2 - 1}
    muscle = _pair(spec.get('muscle', .5), 'minmuscle', 'averagemuscle', 'maxmuscle')
    weight = _pair(spec.get('weight', .5), 'minweight', 'averageweight', 'maxweight')
    race = spec.get('race', {'caucasian': 1.0})
    total = sum(race.values())
    h, prop = spec.get('height', .5), spec.get('proportions', .5)
    cup, firm = _pair(spec.get('cup', .5), 'mincup', 'averagecup', 'maxcup'), _pair(spec.get('firmness', .5), 'minfirmness', 'averagefirmness', 'maxfirmness')
    out = {}

    def put(name, w):
        if abs(w) > 1e-4 and (MPFB / 'targets' / (name + '.target.gz')).exists():
            out[name] = out.get(name, 0) + w
    for g, gw in gender.items():
        for ag, aw in age.items():
            for r, rw in race.items():
                put(f'macrodetails/{r}-{g}-{ag}', gw * aw * rw / total)
            for m, mw in muscle.items():
                for w, ww in weight.items():
                    k = gw * aw * mw * ww
                    put(f'macrodetails/universal-{g}-{ag}-{m}-{w}', k)
                    hn = 'maxheight' if h > .5 else 'minheight'
                    put(f'macrodetails/height/{g}-{ag}-{m}-{w}-{hn}', k * abs(h - .5) * 2)
                    pn = 'idealproportions' if prop > .5 else 'uncommonproportions'
                    put(f'macrodetails/proportions/{g}-{ag}-{m}-{w}-{pn}', k * abs(prop - .5) * 2)
                    if g == 'female':
                        for c, cw in cup.items():
                            for f, fw in firm.items():
                                put(f'breast/{g}-{ag}-{m}-{w}-{c}-{f}', k * cw * fw)
    return out


def shape(spec):
    """All 19158 base vertices (including helpers) in MakeHuman space."""
    v = base()[0].copy()
    for name, w in macro_targets(spec).items():
        v += target(name) * w
    for name, w in spec.get('targets', {}).items():
        for n in ([name.replace('$', 'l', 1), name.replace('$', 'r', 1)] if '$' in name else [name]):
            v += target(n) * w
    return v


class Human:
    def __init__(self, spec):
        self.spec = spec
        raw = shape(spec)
        # Stand on z = 0 at the requested stature
        self.raw = raw
        co = to_blender(raw)
        body = co[:BODY_VERTS]
        self.stature = float(body[:, 2].max() - body[:, 2].min())
        k = spec['stature'] / self.stature if 'stature' in spec else 1.0
        self.k = k
        self.ground = float(body[:, 2].min())
        self.co = self.place(co)

    def place(self, co):
        co = np.array(co, dtype=np.float64)
        co[:, 2] -= self.ground
        return co * self.k

    def joint(self, name):
        return self.co[vertex_groups()['joint-' + name]].mean(0)

    def delta(self, units):
        """Vertex offsets (Blender axes, scaled) for a weighted set of face targets."""
        d = np.zeros((19158, 3))
        for n, w in units.items():
            d += target(n) * w
        return to_blender(d) * self.k

    def fit(self, mhclo, obj=None):
        """Fit a CC0 MakeHuman proxy (eyes, teeth, lashes) to this body."""
        return fit_proxy(self, mhclo)


def parse_obj(path):
    v, vt, f, ft, mats, mat = [], [], [], [], [], ''
    for line in open(path, errors='ignore'):
        p = line.split()
        if not p:
            continue
        if p[0] == 'v':
            v.append([float(x) for x in p[1:4]])
        elif p[0] == 'vt':
            vt.append([float(x) for x in p[1:3]])
        elif p[0] == 'f':
            idx = [q.split('/') for q in p[1:]]
            f.append([int(q[0]) - 1 for q in idx])
            ft.append([int(q[1]) - 1 if len(q) > 1 and q[1] else 0 for q in idx])
    return np.array(v), np.array(vt) if vt else np.zeros((1, 2)), f, ft


def fit_proxy(h, mhclo):
    scale = {}
    rows, reading, obj_file = [], False, None
    for line in open(mhclo, errors='ignore'):
        p = line.split()
        if not p or p[0].startswith('#'):
            continue
        if p[0] in ('x_scale', 'y_scale', 'z_scale'):
            scale[p[0][0]] = (int(p[1]), int(p[2]), float(p[3]))
        elif p[0] == 'obj_file':
            obj_file = p[1]
        elif p[0] == 'verts':
            reading = True
        elif reading:
            if not (p[0].lstrip('-').isdigit()):
                reading = False
                continue
            rows.append([float(x) for x in p])
    raw = h.raw
    s = np.ones(3)
    for ax, i in zip('xyz', range(3)):
        if ax in scale:
            a, b, d = scale[ax]
            s[i] = abs(raw[a, i] - raw[b, i]) / d
    out = np.zeros((len(rows), 3))
    for j, r in enumerate(rows):
        if len(r) == 1:
            out[j] = raw[int(r[0])]
        else:
            i = [int(x) for x in r[:3]]
            out[j] = raw[i[0]] * r[3] + raw[i[1]] * r[4] + raw[i[2]] * r[5] + np.array(r[6:9]) * s
    v, vt, f, ft = parse_obj(mhclo.parent / obj_file)
    return h.place(to_blender(out)), vt, f, ft, rows


def proxy_delta(rows, d):
    """Carry face-unit offsets from the base vertices to a fitted proxy."""
    out = np.zeros((len(rows), 3))
    for j, r in enumerate(rows):
        if len(r) == 1:
            out[j] = d[int(r[0])]
        else:
            out[j] = d[int(r[0])] * r[3] + d[int(r[1])] * r[4] + d[int(r[2])] * r[5]
    return out
