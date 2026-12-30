"""THE RONIN - a weathered wandering swordsman.

Charcoal robe slipped off the sword arm so its crimson lining hangs over the obi,
pleated hakama, linen wraps, prayer beads, grey-streaked tied locs, worn katana.
"""
import math

import bpy
import numpy as np

import bl
import garment as G
import hair as H
import kit as K
import mats as M
import rig
from fighter import Fighter
from rig import unit, UP, FWD, LEFT
from specs import SPECS


FINISH = dict(
    default_ratio=.6,
    ratios={'ronin_skin': 1, 'ronin_eye': .7, 'Hakama': .22, 'Robe': .22, 'Robe skirt': .34, 'Robe fold': .6, 'Tabi': .30, 'Sole': .30, 'loc': .62, 'bead': .8, 'ronin_teeth': .45, 'Collar': .7, 'Inner': .7, 'Obi': .6, 'Ito': .7, 'Saya': .8, 'rope': .5, 'Sageo': .6, 'Cord tail': .7},
    factors={'Hakama': .85, 'Robe': 1.1, 'Robe skirt': .85, 'Collar': 1.2, 'Katana blade': 1.6, 'Tsuba': 1.8, 'Saya': .9, 'bead': .8, 'ronin_teeth': .6, 'ronin_tongue': .15, 'Sarashi': .55, 'Forearm wrap': .5, 'Shin wrap': .42, 'Palm wrap': .6, 'Obi 0': .8, 'Obi 1': .8, 'Robe fold': .8, 'ronin_eye': 1.0},
    ease=('Hakama',),
    layers={'Hakama': 'hakama', 'Robe skirt': 'skirt', 'Robe fold': 'fold', 'Robe': 'robe', 'Collar': 'robe', 'Inner collar': 'robe', 'Obi': 'obi', 'Knot': 'obi', 'Cord tail': 'cord', 'Forearm wrap L': 'arm',
            'Shin wrap': 'feet', 'Tabi': 'feet', 'Sole': 'feet', 'rope': 'feet', 'loc': 'hair', 'sloc': 'hair', 'hair tie': 'hair', 'Saya': 'saya', 'Sageo': 'saya',
            **{k: 'sword' for k in ('Katana', 'Habaki', 'Tsuba', 'Fuchi', 'Tsuka', 'Kashira', 'Ito', 'Menuki')}},
    sees={'body': ('robe', 'obi', 'hair'), 'hair': ('body',), 'hakama': ('obi',), 'skirt': ('obi',), 'robe': ('obi',), 'obi': ('robe',)},
    nearer={'robe': (1.7, ('lowerarm', 'hand', 'sleeve'))},
)


def ragged(seed, amp=.03, freq=9):
    r = np.random.default_rng(seed)
    a, p = r.uniform(.3, 1, 5), r.uniform(0, 6.28, 5)
    return lambda u: amp * sum(a[i] * math.sin(freq * (i + 1) * u * 1.7 + p[i]) for i in range(5)) / 2.2


def materials():
    def kasuri(m, col):                     # faint woven cross pattern in the charcoal
        N = m.N
        s = N.new('ShaderNodeSeparateXYZ', {0: m.scaled(1.0)})
        a = N.math('PINGPONG', N.math('MULTIPLY', s.outputs[0], 1), .045)
        b = N.math('PINGPONG', N.math('MULTIPLY', s.outputs[1], 1), .045)
        near = N.math('LESS_THAN', N.math('MINIMUM', N.math('MAXIMUM', N.math('MULTIPLY', a, 6.0), b), N.math('MAXIMUM', N.math('MULTIPLY', b, 6.0), a)), .0085)
        wob = N.noise(m.scaled(60.0), 1.0, 4, .7)
        k = N.math('MULTIPLY', near, N.ramp(wob, [(.38, 0.0), (.55, 1.0)]))
        return N.mix(N.math('MULTIPLY', k, .34), col, (*bl.srgb('#8f8778'), 1))
    return dict(
        robe=M.cloth('Ronin charcoal robe', 'hessian_230', .32, '#121115', '#3d3a41', .88, dusty=.22, hem=(.40, .85), pattern=kasuri),
        crimson=M.cloth('Ronin crimson lining', 'crepe_georgette', .30, '#3f0710', '#9a1a26', .78, dusty=.18, hem=(.4, 1.0), strokes=.62, sheen=.35, gain=1.9),
        hakama=M.cloth('Ronin hakama', 'poly_wool_herringbone', .22, '#19181b', '#4d4850', .9, dusty=.42, hem=(.20, .62), gain=1.5),
        linen=M.cloth('Ronin linen wraps', 'rough_linen', .22, '#6d604c', '#cbbb9d', .92, dust='#5d4a36', dusty=.35, hem=(.0, 1.0), strokes=.42, ink='#2a1c14', gain=1.35),
        obi=M.cloth('Ronin obi', 'floral_jacquard', .24, '#25050b', '#8b1a23', .72, dusty=.1, strokes=.55, sheen=.3, gain=2.0),
        cord=M.cloth('Ronin cord', 'hessian_380', .06, '#7c1019', '#c8323a', .8, dusty=.1, strokes=.35, gain=1.6),
        straw=M.cloth('Ronin straw', 'hessian_380', .09, '#5a4322', '#c4a468', .92, dust='#4b3b28', dusty=.5, hem=(0, .12), strokes=.6, ink='#1e1208', gain=1.4),
        tabi=M.cloth('Ronin tabi', 'caban', .2, '#131315', '#3a373c', .92, dusty=.6, hem=(.0, .3)),
        beads=M.flat('Ronin beads', '#3a1c10', .32, noise=.5, scale=60, coat=.5, bump=.15),
        lacquer=M.paint('Ronin saya lacquer', '#0d0c0e', '#6b2018', '#3a2a20', rough=.2, chips=.42, coat=.9, scale=16, fade=.1),
        iron=M.metal('Ronin iron', '#6d6a67', '#26241f', .46, .6, rust=.35),
        steel=M.metal('Ronin blade steel', '#c9ccd2', '#7d828b', .2, .5, rust=.12, brushed=(18, 520), grime=.2),
        brass=M.metal('Ronin brass', '#b98a3e', '#4f3411', .34, .6),
        ito=M.cloth('Ronin tsuka-ito', 'hessian_380', .03, '#0d0c10', '#3c3940', .82, dusty=.05, strokes=.4),
        same=M.flat('Ronin samegawa', '#cfc4ae', .55, noise=.12, scale=900, bump=.8),
        hair=M.hair('Ronin locs', '#0a0706', '#3b2f28', streak='#a79f94', amount=.30, rough=.68, strands=240, bump=.8),
        beard=M.hair('Ronin beard', '#0c0908', '#352c27', streak='#a8a096', amount=.36, rough=.62, strands=60, cavity=.15),
        skin=None,
    )


def beard_shadow(mouth, chin):
    """Skin paint under the beard so the hair never looks sparse, plus the two old cuts."""
    def go(m, col):
        N = m.N
        p = N.new('ShaderNodeVectorMath', {0: m.pos, 1: tuple(mouth)}, operation='SUBTRACT').outputs[0]
        s = N.new('ShaderNodeSeparateXYZ', {0: p})
        ax = N.math('ABSOLUTE', s.outputs[0])
        top = N.math('ADD', N.math('MULTIPLY', N.math('POWER', N.math('DIVIDE', ax, .062), 2.6), .050), -.008)
        d = N.math('SUBTRACT', top, s.outputs[2])
        chinmask = N.ramp(N.math('ADD', N.math('MULTIPLY', d, 40.0), .3), [(.1, 0.0), (.75, 1.0)])
        bottom = N.ramp(N.math('ADD', N.math('MULTIPLY', N.math('SUBTRACT', s.outputs[2], float(chin[2] - mouth[2] - .034)), 40.0), .0), [(.0, 0.0), (.6, 1.0)])
        front = N.ramp(s.outputs[1], [(.075, 1.0), (.092, 0.0)])
        hz = N.math('SUBTRACT', s.outputs[2], .0145)
        mst = N.math('MULTIPLY', N.ramp(N.math('MULTIPLY', N.math('ABSOLUTE', hz), 100.0), [(.35, 1.0), (.75, 0.0)]), N.ramp(N.math('MULTIPLY', ax, 10.0), [(.26, 1.0), (.36, 0.0)]))
        k = N.math('MAXIMUM', N.math('MULTIPLY', N.math('MULTIPLY', chinmask, bottom), front), N.math('MULTIPLY', mst, front))
        st = N.noise(m.scaled((900, 900, 120), vec=m.pos), 1.0, 3, .7)
        k = N.math('MULTIPLY', k, N.math('ADD', .45, N.math('MULTIPLY', st, .8)), clamp=True)
        return N.mix(N.math('MULTIPLY', k, .86), col, (.012, .009, .008, 1))
    return go


def scars(m, col):
    """Two old sword cuts: brow-to-cheek on the left eye, and across the bared shoulder."""
    N = m.N

    def cut(a, b, w, col):
        a, b = np.array(a), np.array(b)
        d = unit(b - a)
        L = np.linalg.norm(b - a)
        rel = N.new('ShaderNodeVectorMath', {0: m.pos, 1: tuple(a)}, operation='SUBTRACT').outputs[0]
        t = N.new('ShaderNodeVectorMath', {0: rel, 1: tuple(d)}, operation='DOT_PRODUCT').outputs['Value']
        proj = N.new('ShaderNodeVectorMath', {0: tuple(d)}, operation='SCALE')
        N.set(proj.inputs['Scale'], t)
        off = N.new('ShaderNodeVectorMath', {0: rel, 1: proj.outputs[0]}, operation='SUBTRACT').outputs[0]
        dist = N.new('ShaderNodeVectorMath', {0: off}, operation='LENGTH').outputs['Value']
        wob = N.math('MULTIPLY', N.math('SUBTRACT', N.noise(m.scaled(1.0, vec=m.pos), 90.0, 4, .6), .5), w * 1.6)
        along = N.math('MULTIPLY', N.ramp(N.math('DIVIDE', t, L), [(0.0, 0.0), (.12, 1.0), (.88, 1.0), (1.0, 0.0)]), 1.0)
        k = N.math('MULTIPLY', N.ramp(N.math('DIVIDE', N.math('ADD', dist, wob), w), [(.35, 1.0), (1.0, 0.0)]), along)
        m.bump(k, -.55, .0016)
        return N.mix(N.math('MULTIPLY', k, .72), col, (.44, .19, .13, 1))
    for a, b, w in m.cuts:
        col = cut(a, b, w, col)
    return col


def build(preview=False):
    f = Fighter('ronin', SPECS['ronin'])
    J, co = f.h.joint, f.co
    lift = f.lift
    j = lambda n: f.sk[n]['head']
    waist = np.array([0, j('spine_1')[1], j('spine_1')[2] + .045])
    m = materials()
    parts = {}

    # ---- cloth layers ---------------------------------------------------
    limbs = lambda c: c[2] < waist[2] + .005
    hip = {1: j('thigh_l'), -1: j('thigh_r')}
    ank = {1: j('foot_l'), -1: j('foot_r')}

    legs = G.tights(f.h, 'Hakama', .006, lambda c: abs(c[0]) < .42 and c[2] - lift > .30 and c[2] < waist[2] + .06 and not (abs(c[0]) > .24 and c[2] > .75))
    G.cut(legs, (0, 0, waist[2] + .012), (0, 0, 1), 'neg')
    G.cut(legs, (0, 0, .33 + lift), (0, 0, 1), 'pos')
    # seams: outside of each leg, inseam comes from the crotch split
    G.cut(legs, (0, j('thigh_l')[1] + .01, 0), (0, 1, 0), None, seam=True, region=lambda c: abs(c[0]) > .06)
    G.cut(legs, (0, j('calf_l')[1] + .02, 0), (0, 1, 0), None, seam=True, region=lambda c: abs(c[0]) < .17 and c[2] < .86)
    G.unwrap(legs)
    G.subdivide(legs, 2)
    c = bl.coords(legs)
    out = c.copy()
    for i, v in enumerate(c):
        s = 1 if v[0] > 0 else -1
        t = np.clip((waist[2] - v[2]) / (waist[2] - .33 - lift), 0, 1)
        a, b = hip[s], ank[s]
        k = (a[2] - v[2]) / (a[2] - b[2])
        ax = a + (b - a) * np.clip(k, 0, 1)
        r = np.array([v[0] - ax[0], v[1] - ax[1]])
        th = math.atan2(r[0] * s, -r[1])
        grow = 1 + 1.55 * t ** 1.25
        pleat = .016 * min(1, t * 2.2) * math.cos(th * 11) * (1 if abs(th) < 2.2 else .4)
        rr = np.linalg.norm(r)
        n = r / max(rr, 1e-6)
        q = ax[:2] + n * (rr * grow + pleat)
        if t > .16:
            q[0] = s * max(s * q[0], .012 + .02 * t)
        out[i] = [q[0], q[1], v[2] - .07 * math.exp(-((abs(v[0])) / .05) ** 2) * (1 if .72 < v[2] < 1.02 else 0)]
    bl.set_coords(legs, out)

    rings = lambda c: c[2] > waist[2] + .012
    robe = G.tights(f.h, 'Robe', .018, lambda c: c[2] > waist[2] - .08 and c[0] > -.24 and c[2] < J('neck')[2] + .03)
    sh, el, wr = j('upperarm_l'), j('lowerarm_l'), j('hand_l')
    # open edge: from the left side of the neck down to the right hip, front and back
    nk = J('neck') + [0, 0, 0]
    pn = unit(np.cross(np.array([-.17, 0, waist[2] - .02]) - np.array([.052, 0, nk[2] + .03]), [0, 1, 0]))
    if pn[0] > 0:
        pn = -pn
    G.cut(robe, (.052, 0, nk[2] + .03), pn, 'neg')
    G.cut(robe, (0, 0, waist[2] - .02), (0, 0, 1), 'pos')
    fore = unit(wr - el)
    G.cut(robe, el + fore * .15, fore, 'neg', region=lambda c: c[0] > .3)
    arm = unit(el - sh)
    G.cut(robe, sh, unit(np.cross(arm, [0, -.15, 1.])), None, seam=True, region=lambda c: c[0] > sh[0] - .03 and np.dot(c - sh, unit(np.cross(np.cross(arm, [0, 1, 0]), arm))) < 0)
    G.cut(robe, (0, sh[1] + .012, 0), (0, 1, 0), None, seam=True, region=lambda c: c[2] < sh[2] - .06 and c[0] < .3)
    G.unwrap(robe)
    G.subdivide(robe, 2)
    c = bl.coords(robe)
    out = c.copy()
    down = unit(np.array([0, .12, -1.]))
    for i, v in enumerate(c):
        ta = np.dot(v - sh, arm) / np.linalg.norm(el - sh)
        if v[0] > sh[0] - .02 and ta > .12:
            tf = np.dot(v - el, fore)
            onf = tf > 0
            ax = el + fore * tf if onf else sh + arm * np.dot(v - sh, arm)
            t = np.clip(ta if not onf else 1 + tf / np.linalg.norm(wr - el), 0, 1.7)
            r = v - ax
            g = 1 + .85 * np.clip((t - .12) / 1.1, 0, 1) ** 1.1
            sag = max(0, float(np.dot(unit(r), down)))
            out[i] = ax + r * g + down * sag ** 1.5 * .20 * np.clip((t - .25) / .9, 0, 1)
        elif v[2] < sh[2] - .1:
            out[i] = v + unit([v[0], v[1] - waist[1], 0]) * .008
    bl.set_coords(robe, out)

    # skirt of the robe, open in front, long behind
    def skirt(name, a0, a1, top, length, flare, nu, nv, off, rag, front=0.0, base=0.0):
        P = np.zeros((nu, nv, 3))
        ring = G.outline(f.torso, [0, waist[1], top])
        for i, a in enumerate(np.radians(np.linspace(a0, a1, nu))):
            d = np.array([math.sin(a), -math.cos(a), 0])
            r0 = ring(a) + off
            for q, t in enumerate(np.linspace(0, 1, nv)):
                L = length * (1 - front * max(0, math.cos(a)) ** 2) + rag(a) * t
                z = top - L * t
                rr = r0 + base * t ** .5 + flare * t + .012 * math.sin(a * 13) * t
                P[i, q] = np.array([0, waist[1], 0]) + d * rr + [0, 0, z]
        o = G.grid(name, P)
        o['nu'], o['nv'] = nu, nv
        o.data.flip_normals()
        return o
    tails = skirt('Robe skirt', 38, 322, waist[2] + .015, .60, .105, 150, 44, .020, ragged(3, .035), front=.30, base=.05)
    fold = skirt('Robe fold', 188, 352, waist[2] + .085, .25, .055, 84, 18, .040, ragged(7, .03, 5), base=.03)

    body_c = G.collider(co, f.F, inflate=.009)
    leg_stuff = []
    G.simulate(legs, 46, pin=lambda v: 1.0 if v[2] > waist[2] - .02 else 0.0, shrink=-.03, mass=.45, tension=22, bend=1.6, quality=6, distance=.005, gravity=.85)
    G.simulate(robe, 46, pin=lambda v: 1.0 if v[2] < waist[2] + .03 or (abs(np.dot(v - np.array([.052, 0, nk[2] + .03]), pn)) < .012) else 0.0, shrink=-.055, mass=.3, tension=16, bend=.5, quality=7, distance=.004, gravity=.8)
    hk = G.collider(bl.coords(legs), [tuple(p.vertices) for p in legs.data.polygons], 'HakamaCollider', .003)
    G.simulate(tails, 15, pin=lambda v: 1.0 if v[2] > waist[2] - .035 else 0.0, shrink=0, mass=.32, tension=18, bend=1.6, quality=7, distance=.005, gravity=.5)
    tc = G.collider(bl.coords(tails), [tuple(p.vertices) for p in tails.data.polygons], 'TailCollider', .003)
    G.simulate(fold, 34, pin=lambda v: 1.0 if v[2] > waist[2] + .072 else 0.0, shrink=-.03, mass=.3, tension=16, bend=.5, quality=6, distance=.006)
    for o in (body_c, hk, tc):
        bpy.data.objects.remove(o)
    G.unpoke(robe, f.surf, .0125)
    G.unpoke(legs, f.surf, .006)
    for o in (robe, legs, tails, fold):
        G.relax(o, 1, .3)
    print('  eased', G.unfold(tails, .006), 'combed', G.comb(fold, waist), 'unfolded', G.unfold(robe), G.unfold(legs, .005))
    print('  softened', G.soften(robe), [G.soften(o, 75) for o in (tails, fold)], G.soften(legs, 85))
    G.unpoke(robe, f.surf, .0125)

    # Grid coordinates survive the simulation: used for chain weights
    def guv(o):
        nu, nv = o['nu'], o['nv']
        i = np.arange(nu * nv)
        return (i // nv) / (nu - 1), (i % nv) / (nv - 1)

    # collar band along the open edge
    def edge_loop(o, near):
        bm = bl.bm_edit(o)
        E = {}
        for e in bm.edges:
            if e.is_boundary and near(np.array(e.verts[0].co)) and near(np.array(e.verts[1].co)):
                a, b = e.verts[0].index, e.verts[1].index
                E.setdefault(a, []).append(b), E.setdefault(b, []).append(a)
        ends = [k for k, v in E.items() if len(v) == 1] or [next(iter(E))]
        path, seen = [ends[0]], {ends[0]}
        while True:
            n = [q for q in E[path[-1]] if q not in seen]
            if not n:
                break
            path.append(n[0]), seen.add(n[0])
        bm.verts.ensure_lookup_table()
        P = np.array([bm.verts[i].co for i in path])
        bm.free()
        return P
    onplane = lambda v: abs(np.dot(v - np.array([.052, 0, nk[2] + .03]), pn)) < .05 and v[2] > waist[2] + .005
    edge = edge_loop(robe, onplane)
    ep = G.catmull(edge[::6], 90)
    for _ in range(10):
        ep[1:-1] = (ep[:-2] + 2 * ep[1:-1] + ep[2:]) / 4
    loc, nn, _, _ = f.surf.nearest(ep)
    en = rig.smooth(nn, [(i, i + 1, i + 1) for i in range(len(ep) - 1)], 20)
    collar = G.band('Collar', ep + en * .003 + pn * .004, en, .058, .006, bulge=.002, segs=4)
    inner = G.band('Inner collar', ep - en * .001 + pn * .022, en, .050, .005, bulge=.002, segs=4)

    # obi: overlapping wraps, cord and hanging knot
    obis = []
    for k, (h, w, o, tilt) in enumerate([(-.022, .062, .024, .01), (.022, .066, .028, -.012), (.055, .040, .031, .016)]):
        P, N = G.around(f.torso, waist + [0, 0, .012], UP, FWD, h, 80, o, tilt=(tilt, 0, 0), taut=True)
        P = (np.roll(P, 1, 0) + 2 * P + np.roll(P, -1, 0)) / 4
        obis.append(G.band(f'Obi {k}', P, N, w, .006, closed=True, bulge=.003, segs=5))
    P, N = G.around(f.torso, waist + [0, 0, .012], UP, FWD, .012, 90, .040, tilt=(-.004, .004, 0), taut=True)
    cord = G.tube('Obi cord', P, .0062, 8, closed=True)
    # robe, collars and coat skirt run under the sash; the fallen half of the robe hangs over sash and cord
    belts = G.Belts(obis + [cord], waist)
    girth = G.Belts(obis, waist)
    print('  tucked in', [girth.under(o, c) for o, c in ((robe, .004), (collar, .002), (inner, .003), (tails, .002))], 'hung over', belts.over(fold))
    front = P[np.argmin(np.abs(P[:, 0] - .045) + P[:, 1])]
    knot = [G.tube('Knot a', G.catmull([front + [-.02, .0, .008], front + [-.004, -.016, .012], front + [.016, -.012, -.006], front + [.002, -.018, -.016], front + [-.016, -.012, -.004]], 26), .0068, 8),
            G.tube('Knot b', G.catmull([front + [.018, .0, .010], front + [.004, -.02, .002], front + [-.014, -.014, -.012]], 16), .0068, 8)]
    tailsC = []
    for s, L in ((-1, .30), (1, .25)):
        p0 = front + [s * .008, -.012, -.01]
        path = G.catmull([p0, p0 + [s * .012, -.022, -.05], p0 + [s * .02, -.030, -L * .5], p0 + [s * .022, -.034, -L]], 22)
        t = G.tube(f'Cord tail {s}', path, .0052, 8)
        tas = K.lathe('tassel', [(0, 0), (.007, 0), (.0085, .006), (.007, .012), (.010, .020), (.011, .055), (.004, .058), (0, .058)], 12)
        K.xform(tas, path[-1] + [0, 0, .004], [0, -.1, -1], [0, 1, 0])
        tailsC.append((bl.join([t, tas], f'Cord tail {s}'), path))

    # sarashi, forearm and shin wraps
    spine0, spine1 = waist + [0, 0, .05], j('chest') + [0, .0, .055]
    sar = G.wrap('Sarashi', f.trunk, spine0, spine1, 6.5, .066, .0015, .0022, 4, steps=44, cross=.012, slack=.0008)
    er, wrr = j('lowerarm_r'), j('hand_r')
    wrapR = G.wrap('Forearm wrap', f.limb['arm_r'], er + (wrr - er) * .30, wrr + (wrr - er) * .02, 7.5, .036, .0015, .002, 9, steps=26, cross=.004)
    hr0, hr1 = wrr + (j('middle_1_r') - wrr) * .25, j('middle_1_r') - (j('middle_1_r') - wrr) * .12
    palmR = G.wrap('Palm wrap', f.limb['hand_r'], hr0, hr1, 2.6, .026, .0012, .0018, 12, steps=26, ref=f.sk['hand_r']['rot'][:, 2])
    wl0, wl1 = el + (wr - el) * .45, wr + (wr - el) * .03
    wrapL = G.wrap('Forearm wrap L', f.limb['arm_l'], wl0, wl1, 5.5, .036, .0015, .002, 19, steps=26, cross=.004)
    shins = []
    boots = G.tights(f.h, 'Tabi', .0035, lambda c: c[2] < .165)
    G.unwrap(boots)
    G.subdivide(boots, 2)
    split = bl.coords(boots)
    for s, k in ((1, 'l'), (-1, 'r')):
        kn, an = j(f'calf_{k}'), j(f'foot_{k}')
        shins.append(G.wrap(f'Shin wrap {k}', f.limb['leg_' + k], kn + (an - kn) * .16, an + (an - kn) * .02, 9.5, .050, .004, .0026, 30 + s, steps=28, cross=.006))
        # split toe: pinch a groove between the big toe and the rest
        t1, t2 = J(f'{k}-toe-1-2'), J(f'{k}-toe-2-2')
        g = (t1 + t2) / 2
        d = split - g
        near = np.exp(-(d[:, 0] / .0055) ** 2) * (d[:, 1] < .012) * np.clip((.012 - d[:, 1]) / .03, 0, 1) * (np.abs(d[:, 1]) < .09)
        split[:, 2] -= near * .013 * (split[:, 2] > lift + .008)
        split[:, 1] += near * .010
    split[:, 2] = np.maximum(split[:, 2], lift - .002)
    bl.set_coords(boots, split)
    # waraji: woven sole with rope ties
    sandals = []
    for s, k in ((1, 'l'), (-1, 'r')):
        F = split[split[:, 0] * s > 0]
        F = F[F[:, 2] < lift + .05]
        a, b = j(f'foot_{k}'), j(f'ball_{k}')
        fd = unit((b - a) * [1, 1, 0])
        sd = np.array([-fd[1], fd[0], 0])
        u, w = (F - a) @ fd, (F - a) @ sd
        us = np.linspace(u.min() - .006, u.max() + .006, 26)
        hi = np.array([w[np.abs(u - x) < .018].max() if (np.abs(u - x) < .018).any() else 0 for x in us]) + .005
        lo = np.array([w[np.abs(u - x) < .018].min() if (np.abs(u - x) < .018).any() else 0 for x in us]) - .005
        for q in (hi, lo):
            q[0] *= .55; q[-1] *= .55
            q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
        nw = 9
        top = np.array([[a * [1, 1, 0] + fd * x + sd * (l + (h - l) * t) + [0, 0, lift - .001 + .0022 * abs(math.sin(i * 1.57)) + .003 * (abs(t - .5) * 2) ** 6] for t in np.linspace(0, 1, nw)] for i, (x, l, h) in enumerate(zip(us, lo, hi))])
        sole = G.shell(G.grid(f'Sole {k}', top), lift - .001, .0035, 1)
        if np.mean([p.normal[2] for p in sole.data.polygons if p.center[2] > lift - .002]) < 0:
            sole.data.flip_normals()
        ropes = []
        an2 = a + [0, 0, .012]
        for r_i, (pa, pb) in enumerate([(.62, .80), (.40, .62), (.18, .36)]):
            i0, i1 = int(pa * 25), int(pb * 25)
            p0 = a * [1, 1, 0] + fd * us[i0] + sd * lo[i0] + [0, 0, lift]
            p1 = a * [1, 1, 0] + fd * us[i1] + sd * hi[i1] + [0, 0, lift]
            line = []
            for t in np.linspace(0, 1, 15):
                q = p0 + (p1 - p0) * t
                hit = f.surf.tree.ray_cast((q + [0, 0, .25]).tolist(), (0, 0, -1), .25)
                z = max(hit[0][2] + .0085 if hit[0] else lift, lift - .002)
                line.append([q[0], q[1], z])
            ropes.append(G.tube(f'rope{r_i}', G.catmull(line, 26), .0042, 7, twist=20))
        P, N = G.around(f.limb['leg_' + k], a, unit(j(f'calf_{k}') - a), fd, .028, 30, .0085, tilt=(0, 0, 0))
        ropes.append(G.tube('rope ankle', P, .0042, 7, closed=True))
        P2, _ = G.around(f.limb['leg_' + k], a, unit(j(f'calf_{k}') - a), fd, .040, 30, .0095)
        ropes.append(G.tube('rope ankle2', P2, .0042, 7, closed=True))
        sandals.append((sole, ropes, k))

    # prayer beads
    nb = 27
    loop = []
    for i in range(nb):
        a = 2 * np.pi * i / nb
        d = np.array([math.sin(a) * .96, -math.cos(a), 0])
        drop = .115 * max(0, math.cos(a)) ** 1.4 + .008
        c0 = np.array([0, nk[1] + .015, nk[2] - drop + .012])
        r = f.trunk.ray(c0, d, last=True) or .1
        loop.append(c0 + d * (min(r, .175) + .013))
    loop = np.array(loop)
    beads = []
    over = [rig.Surface(bl.coords(o), [tuple(q.vertices) for q in o.data.polygons]) for o in (robe, collar, inner)]

    def covered(p, r):
        out = unit(np.array([p[0], p[1] - nk[1], .25]))
        return any(s.ray(p, out, far=.08) is not None or abs(s.nearest(p[None])[3][0]) < .8 * r for s in over)
    for i, p in enumerate(loop):
        r = .0135 if i else .019
        b = K.lathe('bead', [(0.0018, -r)] + [(r * math.cos(t), r * math.sin(t)) for t in np.linspace(-1.35, 1.35, 7)] + [(.0018, r)], 10)
        d = unit(loop[(i + 1) % nb] - loop[i - 1])
        K.xform(b, p, d, [0, 0, 1])
        if covered(p, r):                                    # half the string runs under the robe: no bead may press through it
            bpy.data.objects.remove(b)
        else:
            beads.append(b)
    print('  beads in sight', len(beads), 'of', nb)
    string = G.tube('bead string', G.catmull(loop, 90, True), .0022, 6, closed=True)

    # ---- hair -----------------------------------------------------------
    hc = (J('head') + J('head-2')) / 2 + [0, .005, .012]
    line = [(0, 44), (25, 42), (45, 30), (62, 6), (78, 2), (95, 8), (108, -14), (130, -30), (180, -36)]
    sc = H.Scalp(f.headsurf, hc, line)
    roots = sc.roots(78, 5)
    tie_d = H.sph(180, 30)
    tie = sc.point(tie_d, .030)
    rng = np.random.default_rng(11)
    locs, tail_locs, side_locs = [], [], []
    ph, el_ = H.angles(roots)
    for i, d in enumerate(roots):
        w = math.degrees(math.acos(np.clip(np.dot(d, tie_d), -1, 1)))
        n = max(4, int(w / 14))
        jitter = rng.normal(0, .35, 3) * [1, .4, 1]
        jitter = jitter / max(1, np.linalg.norm(jitter)) * .017
        path = [sc.point(H.slerp(d, tie_d, t), .0035 + .010 * math.sin(math.pi * min(t * 1.05, 1)) + .008 * t + rng.uniform(0, .004)) for t in np.linspace(0, .80, n)]
        path[0] = sc.point(d, -.004)
        path.append(tie + jitter * .8 + [0, -.012, 0])
        path.append(tie + jitter + [0, .012, .002])
        # tail
        L = rng.uniform(.24, .40)
        sp = np.array([rng.normal(0, 1), 0, rng.normal(0, .5)])
        sp = sp / max(1, np.linalg.norm(sp) / 1.2)
        b = path[-1]
        path += [b + [sp[0] * .018, .040, .012 + sp[2] * .012], b + [sp[0] * .040, .070, -.03 + sp[2] * .02 - L * .12], b + [sp[0] * .058, .078, -.03 - L * .42 + sp[2] * .02], b + [sp[0] * .066 + rng.normal(0, .008), .068, -.02 - L * .74], b + [sp[0] * .070 + rng.normal(0, .012), .060 + rng.normal(0, .01), -.02 - L]]
        r = rng.uniform(.0078, .0100)
        locs.append((H.loc(f'loc{i}', path, r, r * .72, i), b))
    for i, (a, e, L, s, bow) in enumerate([(44, 36, .155, 1, .012), (56, 22, .205, 1, .020), (-46, 34, .185, -1, .016), (-60, 18, .15, -1, .010), (-52, 28, .215, -1, .024)]):
        d = H.sph(a, e)
        p0 = sc.point(d, -.004)
        o = unit(d * [1, 1, 0])
        back = np.array([0, 1., 0])
        p1 = p0 + o * .013 + [0, 0, .006]
        path = [p0, p1, p1 + o * (.010 + bow * .5) + [0, 0, -L * .28], p1 + o * bow + back * .006 + [0, 0, -L * .62], p1 + o * bow * .35 + back * .014 + [0, 0, -L]]
        side_locs.append((H.loc(f'sloc{i}', path, .0068, .0042, 90 + i, n=18), p1, path, s))
    ties = []
    for k, dy in enumerate((-.010, .0, .010)):
        a = np.linspace(0, 2 * np.pi, 26, endpoint=False)
        R = .0275 - .001 * abs(k - 1)
        nn = unit(tie_d * .75 + np.array([0, .8, 0]))
        e1, e2 = LEFT, unit(np.cross(nn, LEFT))
        ring = tie + nn * (.004 + dy * .85) + np.outer(R * np.cos(a), e1) + np.outer(R * np.sin(a), e2)
        ties.append(G.tube(f'hair tie {k}', ring, .0060, 8, closed=True))

    # beard and brows, seeded on the face surface
    F = np.array([c for c in f.F if co[c].mean(0)[2] > j('neck')[2] - .02])
    cen, area, nrm = [], [], []
    for q in F:
        a, b, c, d = co[q]
        n = np.cross(c - a, d - b)
        cen.append(co[q].mean(0)), area.append(np.linalg.norm(n) / 2), nrm.append(unit(n))
    cen, area, nrm = np.array(cen), np.array(area), np.array(nrm)
    mouth = (co[SPOT['lip_up']] + co[SPOT['lip_lo']]) / 2
    chin = co[SPOT['chin']]

    def sample(density, n, seed):
        r = np.random.default_rng(seed)
        w = area * density
        i = r.choice(len(F), n, p=w / w.sum())
        q = co[F[i]]
        a, b = r.uniform(0, 1, (2, n, 1))
        p = q[:, 0] * (1 - a) * (1 - b) + q[:, 1] * a * (1 - b) + q[:, 2] * a * b + q[:, 3] * (1 - a) * b
        return p, nrm[i]
    dx, dz, dy = np.abs(cen[:, 0]), cen[:, 2] - mouth[2], cen[:, 1] - mouth[1]
    jaw = np.interp(dx, [0, .02, .035, .05, .062, .075], [-.012, -.012, -.004, .012, .035, .06])
    low = np.interp(dx, [0, .03, .06, .08], [chin[2] - mouth[2] - .020, chin[2] - mouth[2] - .014, -.045, -.02])
    lips = np.exp(-(dx / .030) ** 4) * (np.abs(dz + .001) < .0105)
    mous = (dx < .034) & (dz > .008) & (dz < .021 - dx * .1) & (dx > .003)
    face_front = nrm[:, 1] < .55
    dens = np.where((dz < jaw) & (dz > low) & face_front & (dy < .078), 1.0, 0) * (1 - np.clip(lips * 3, 0, 1)) + mous * 1.3
    dens = np.where((cen[:, 1] > mouth[1] + .085), 0, dens)
    p, n = sample(dens + 1e-9, 4200, 3)
    flow = np.stack([p[:, 0] * 2.2, np.full(len(p), -.02), np.full(len(p), -1.0)], 1)
    flow[p[:, 2] > mouth[2] + .006] = np.stack([np.sign(p[:, 0]) * 1.0, np.zeros(len(p)), np.full(len(p), -.5)], 1)[p[:, 2] > mouth[2] + .006]
    ln = np.interp(np.abs(p[:, 0]), [0, .03, .07], [.017, .012, .006]) * np.interp(p[:, 2] - mouth[2], [-.05, -.02, .004, .010], [1.4, 1.0, .8, .52])
    beard, broot = H.tufts('Beard', p, n, flow, ln, .00052, 5, lift=.42, curl=.32, jitter=.24)
    bat = f.attach(p)
    brows = []
    browpts, browflow = [], []
    for s in (1, -1):
        e = J('l-eye' if s > 0 else 'r-eye')
        a, b, c = e + [-s * .0125, 0, .0125], e + [s * .008, 0, .0172], e + [s * .030, 0, .0112]
        P = G.catmull([a, b, c], 60)
        r = np.random.default_rng(20 + s)
        for t, q in zip(np.linspace(0, 1, 60), P):
            for _ in range(16):
                z = q + [r.normal(0, .001), 0, r.normal(0, .0019 * (1 - t * .55))]
                hit = f.surf.tree.ray_cast((z[0], z[1] - .1, z[2]), (0, 1, 0), .2)
                browpts.append(hit[0]), browflow.append(np.array([s * (1.0), 0, .75 - 1.35 * t]) if not (s > 0 and .55 < t < .68) else None)
    keep = [i for i, q in enumerate(browflow) if q is not None]
    bp = np.array([browpts[i] for i in keep])
    _, bn, _, _ = f.surf.nearest(bp)
    brow, rroot = H.tufts('Brows', bp, bn, np.array([browflow[i] for i in keep]), .0085, .00036, 8, lift=.24, curl=.12, jitter=.12)
    rat = f.attach(bp)

    # ---- weapon ---------------------------------------------------------
    kat = katana(m)
    saya_axis = unit([.10, .93, -.34])
    saya_mouth = waist + [.175, -.135, .030]
    saya = scabbard(m, saya_mouth, saya_axis)

    # ---- bones ----------------------------------------------------------
    def held(o):
        """How far down a panel the sash holds it: its bones start there."""
        z = bl.coords(o).reshape(o['nu'], o['nv'], 3)[:, :, 2].mean(0)
        return float(np.clip((z[0] - belts.z0) / (z[0] - z[-1]), 0, .8))

    def ring_joints(o, u, segs):
        nu, nv = o['nu'], o['nv']
        c = bl.coords(o).reshape(nu, nv, 3)
        i = int(round(u * (nu - 1)))
        return [c[max(0, i - 1):i + 2, int(round(v * (nv - 1)))].mean(0) for v in np.linspace(held(o), 1, segs + 1)]
    us = np.linspace(.03, .97, 7)
    tail_ch = [f.chain(f'robe_{i + 1}', 'pelvis', ring_joints(tails, u, 4), kind='skirt', stiff=.10, damp=.90, radius=.018, gravity=1.0, ring='robe', order=i) for i, u in enumerate(us)]
    uf = [.18, .5, .82]
    fold_ch = [f.chain(f'fold_{i + 1}', 'spine_1', ring_joints(fold, u, 2), kind='skirt', stiff=.18, damp=.88, radius=.015, gravity=1.0, ring='fold', order=i) for i, u in enumerate(uf)]
    hak = {}
    lc = bl.coords(legs)
    for s, k in ((1, 'l'), (-1, 'r')):
        a, b = j(f'thigh_{k}'), j(f'foot_{k}')
        hak[s] = []
        sel = lc[:, 0] * s > 0
        for q, ang in enumerate((0, 90, 180, 270)):
            d = np.array([math.sin(math.radians(ang)) * s, -math.cos(math.radians(ang)), 0])
            jj = []
            for z in np.linspace(a[2] - .26, .335 + lift, 4):
                ax = a + (b - a) * (a[2] - z) / (a[2] - b[2])
                near = sel & (np.abs(lc[:, 2] - z) < .02)
                v = lc[near]
                rr = (v - ax) * [1, 1, 0]
                ddir = rr / np.maximum(np.linalg.norm(rr, axis=1, keepdims=True), 1e-6)
                pick = v[(ddir @ d) > .93]
                jj.append(pick.mean(0) if len(pick) else ax + d * .12)
            hak[s].append(f.chain(f'hakama_{k}_{q + 1}', f'thigh_{k}', jj, kind='leg', stiff=.16, damp=.88, radius=.012, gravity=1.0, ring=f'hakama_{k}', order=q, closed=True, limb=k))
    slv = []
    rc = bl.coords(robe)
    for i, t in enumerate((.55, 1.0, 1.42)):
        ax = sh + (el - sh) * t if t <= 1 else el + (wr - el) * (t - 1)
        near = rc[(np.linalg.norm((rc - ax) - np.outer((rc - ax) @ (arm if t < 1 else fore), (arm if t < 1 else fore)), axis=1) < .4) & (np.abs((rc - ax) @ (arm if t < 1 else fore)) < .02)]
        bot = near[np.argmin(near[:, 2])] if len(near) else ax + [0, 0, -.15]
        top = ax + (bot - ax) * .25
        slv.append(f.chain(f'sleeve_l_{i + 1}', 'upperarm_l' if t <= 1 else 'lowerarm_l', [top, (top + bot) / 2, bot], kind='sleeve', stiff=.10, damp=.88, radius=.01, gravity=1.0, ring='sleeve', order=i, ref=arm))
    ctail = [f.chain(f'cord_{i + 1}', 'spine_1', [p[0], p[8], p[15], p[21] + [0, 0, -.04]], kind='cord', stiff=.02, damp=.95, radius=.008, gravity=1.0) for i, (_, p) in enumerate(tailsC)]
    tb = tie + [0, .012, 0]
    hch = [f.chain(f'hair_{i + 1}', 'head', [tb + [x * .3, .0, 0], tb + [x * .8, .062, -.025], tb + [x * 1.0, .072, -.12], tb + [x * 1.1, .062, -.22], tb + [x * 1.15, .056, -.33]], kind='hair', stiff=.06, damp=.93, radius=.02, gravity=1.0, ring='hair', order=i) for i, x in enumerate((-.05, 0, .05))]
    sch = [f.chain(f'lock_{k}', 'head', [p[1], p[2], p[3], p[4]], kind='hair', stiff=.10, damp=.92, radius=.012, gravity=1.0) for k, p in (('l', side_locs[1][2]), ('r', side_locs[4][2]))]
    hR = f.sk['hand_r']
    palm = hR['head'] + hR['rot'][:, 1] * .085 + hR['rot'][:, 2] * .036
    # grip: blade runs across the palm, edge forward
    f.socket('weapon_r', 'hand_r', palm, unit(np.cross(hR['rot'][:, 1], hR['rot'][:, 2])), hR['rot'][:, 1], .2)
    f.socket('saya', 'pelvis', saya_mouth, saya_axis, UP, .3)
    f.finish_rig()

    # ---- materials and weights -----------------------------------------
    skm = M.skin('Ronin skin', SPECS['ronin'], (.70, .63, .62), rough=.50, pores=.5, sss=.10, paint=beard_shadow(mouth, chin))
    skm = _skin(f, skm, J, lift)
    armb = ('upperarm', 'lowerarm', 'hand') + tuple(rig.FINGERS)
    f.skin(lambda c, b: b.startswith(armb) or (not b.startswith(('thigh', 'calf', 'foot', 'ball', 'pelvis')) and c[2] > waist[2] - .03), [skm])
    f.eyes([M.eye('Ronin eye', '#4a2810', '#0a0503', '#cdbfae')])
    mouth_parts(f)
    f.add(beard, 'hair', f.w_rigid(len(beard.data.vertices), 'head'), 'hair', lambda d, r=broot: bat(d)[r])
    f.add(brow, 'hair', f.w_rigid(len(brow.data.vertices), 'head'), 'hair', lambda d, r=rroot: rat(d)[r])
    beard.data.materials.append(m['beard']); brow.data.materials.append(m['beard'])

    def cloth_part(o, mat, W, inner=None, t=.0022, detail='weave'):
        o.data.materials.append(m[mat])
        if inner:
            o.data.materials.append(m[inner])
        n = len(o.data.vertices)
        G.thicken(o, t, -1, True, 1 if inner else 0, 0)
        # solidify appends the inner shell in the same vertex order
        W2 = np.vstack([W, W])[:len(o.data.vertices)]
        return f.add(o, 'outfit', W2, detail)

    def faces(o):
        return [tuple(p.vertices) for p in o.data.polygons]
    def simple(o, mat, W=None, group='outfit', detail='weave', steps=2):
        if mat:
            o.data.materials.clear()
            o.data.materials.append(m[mat])
        c = bl.coords(o)
        if W is None:
            W = f.w_body(c, faces(o), steps)
        return f.add(o, group, W, detail)
    # hakama: thigh weights above, chains toward the hem
    lc = bl.coords(legs)
    Wb = f.w_body(lc, faces(legs), 14)
    W = Wb.copy()
    for s, k in ((1, 'l'), (-1, 'r')):
        sel = np.nonzero(lc[:, 0] * s > 0)[0]
        v = lc[sel]
        a, b = j(f'thigh_{k}'), j(f'foot_{k}')
        t = (a[2] - v[:, 2]) / (a[2] - b[2])
        r = v - (a + (b - a) * t[:, None])
        ang = np.degrees(np.arctan2(r[:, 0] * s, -r[:, 1])) % 360
        z0, z1 = a[2] - .26, .335 + lift
        tt = np.clip((z0 - v[:, 2]) / (z0 - z1), 0, 1)
        par = f.w_rigid(len(sel), f'thigh_{k}')
        wc = f.w_chain(ang, tt, hak[s], [0, 90, 180, 270], par, closed=360)
        g = np.clip((z0 + .12 - v[:, 2]) / .16, 0, 1)[:, None]
        g = g * g * (3 - 2 * g)
        # chains carry the outer drape; keep a little calf influence so the shin never cuts through
        W[sel] = Wb[sel] * (1 - g) + g * (wc * .88 + Wb[sel] * .12)
    W = rig.smooth(W, faces(legs), 3, .4)
    simple(legs, 'hakama', W)
    u, v = guv(tails)
    strap = lambda n: f.w_rigid(n, 'spine_1') * .65 + f.w_rigid(n, 'pelvis') * .35
    W = f.w_chain(u, v, tail_ch, us, f.w_body(bl.coords(tails), None), hold=held(tails))
    W = belts.hold(bl.coords(tails), W, strap(len(W)), .02)
    cloth_part(tails, 'robe', rig.smooth(W, faces(tails), 3, .4), 'crimson')
    u, v = guv(fold)
    W = f.w_chain(u, v, fold_ch, uf, f.w_body(bl.coords(fold), None), hold=held(fold))
    W = belts.hold(bl.coords(fold), W, strap(len(W)), .02)
    cloth_part(fold, 'crimson', rig.smooth(W, faces(fold), 3, .4), 'robe')
    rc = bl.coords(robe)
    Wb = f.w_body(rc, faces(robe), 16)
    _, _, _, dist = f.surf.nearest(rc)
    ta = np.where((rc - el) @ fore > 0, 1 + (rc - el) @ fore / np.linalg.norm(wr - el), (rc - sh) @ arm / np.linalg.norm(el - sh))
    wc = f.w_chain(ta, np.clip((dist - .03) / .15, 0, 1), slv, [.55, 1.0, 1.42], Wb)
    g = np.clip((dist - .03) / .05, 0, 1)[:, None] * np.clip((ta - .3) / .3, 0, 1)[:, None] * (rc[:, :1] > sh[0])
    cloth_part(robe, 'robe', girth.hold(rc, rig.smooth(Wb * (1 - g) + wc * g, faces(robe), 4, .4), strap(len(rc))), 'crimson')

    for o, mt in ((collar, 'robe'), (inner, 'crimson')):
        c = bl.coords(o)
        simple(o, mt, girth.hold(c, f.w_body(c, faces(o), 6), strap(len(c))))
    wst = lambda o: f.w_rigid(len(o.data.vertices), 'spine_1') * .65 + f.w_rigid(len(o.data.vertices), 'pelvis') * .35
    for o, mt in zip(obis, ('obi', 'obi', 'robe')):
        simple(o, mt, wst(o))
    simple(cord, 'cord', wst(cord))
    for o in knot:
        simple(o, 'cord', wst(o))
    for (o, path), ch in zip(tailsC, ctail):
        c = bl.coords(o)
        v = np.clip((path[0][2] - c[:, 2]) / (path[0][2] - path[-1][2] + .04), 0, 1)
        simple(o, 'cord', f.w_chain(np.zeros(len(c)), v, [ch], [0], wst(o)))
    for o in (sar, wrapR, palmR, wrapL):
        simple(o, 'linen', steps=1)
    for o in shins:
        simple(o, 'linen', steps=1)
    simple(boots, 'tabi', steps=2)
    for sole, ropes, k in sandals:
        c = bl.coords(sole)
        simple(sole, 'straw', f.w_body(c, faces(sole), 6))
        for r in ropes:
            simple(r, 'straw', steps=1)
    for b in beads:
        w = f.surf.weights([bl.coords(b).mean(0)])
        simple(b, 'beads', np.repeat(w, len(b.data.vertices), 0), 'gear', 'none')
    simple(string, 'cord', steps=1)
    head_i = f.sk.index('head')
    for o, b in locs:
        c = bl.coords(o)
        v = np.clip(np.linalg.norm(c - tb, axis=1) / .37, 0, 1) * (c[:, 1] > tb[1])
        W = f.w_chain(np.interp(c[:, 0] - tie[0], [-.05, 0, .05], [0, .5, 1]), v, hch, [0, .5, 1], f.w_rigid(len(c), 'head'))
        simple(o, 'hair', W, 'hair', 'hair')
    for o, p1, path, s in side_locs:
        c = bl.coords(o)
        L = path[1][2] - path[-1][2]
        v = np.clip((path[1][2] - c[:, 2]) / L, 0, 1)
        simple(o, 'hair', f.w_chain(np.zeros(len(c)), v, [sch[0 if s > 0 else 1]], [0], f.w_rigid(len(c), 'head')), 'hair', 'hair')
    for o in ties:
        simple(o, 'cord', 'head', 'hair')
    # katana sits on its socket at rest; scabbard on the hip
    s = f.sk['weapon_r']
    R = s['rot']
    for o in kat:
        K.xform(o, s['head'] - R[:, 1] * .045, R[:, 1], R[:, 2])       # right hand sits just under the tsuba
        f.add(o, 'gear', 'weapon_r', 'none')
    for o in saya:
        f.add(o, 'gear', 'saya', 'none')
    f.meta = dict(tint='#7d1420', weapon='katana', blade=[.13, .84])
    return f


# Landmark vertices on the hm08 topology (identical on every body)
SPOT = dict(lip_up=466, lip_lo=495, chin=5211, chin_low=732, brow=3750, nose=294)


def _skin(f, mat, J, lift):
    return mat


def mouth_parts(f):
    from fighter import SYS
    t = SYS / 'teeth/teeth_base'
    tm = M.Mat('Teeth')
    c = tm.N.tex(t / 'teeth.png', True, tm.uv).outputs[0]
    tm.out(tm.N.mix(1.0, c, (.80, .72, .60, 1), 'MULTIPLY'), .28, coat=.4)
    f.proxy(t / 'teeth_base.mhclo', 'mouth', [tm.m], 'teeth')
    g = SYS / 'tongue/tongue01'
    gm = M.Mat('Tongue')
    gm.out(gm.N.tex(g / 'tongue01_diffuse.png', True, gm.uv).outputs[0], .35)
    f.proxy(g / 'tongue01.mhclo', 'mouth', [gm.m], 'tongue')
    l = SYS / 'eyelashes/eyelashes01'
    lm = M.Mat('Lashes')
    x = lm.N.tex(l / 'eyelashes01.png', True, lm.uv)
    lm.out((.008, .006, .005), .7, alpha=x.outputs[1])
    f.proxy(l / 'eyelashes01.mhclo', 'lash', [lm.m], 'lashes')
    f.lash_png = l / 'eyelashes01.png'


def katana(m):
    """Local frame: +Y toward the tip, edge toward +Z, origin mid-grip."""
    L, curve = .72, .016
    y0 = .135
    n = 46
    P = []
    for i, t in enumerate(np.linspace(0, 1, n)):
        y = y0 + L * t
        z = curve * 4 * (t * (1 - t)) - .002                   # sori: the edge is on the outside of the curve
        w = .0155 * (1 - .22 * t)
        tip = np.clip((t - .945) / .055, 0, 1)
        th = .0035 * (1 - .35 * t) * (1 - tip * .75)
        edge = w * (1 - tip ** 1.6 * .98)
        spine = -w * (1 - tip * .15) + tip ** 2 * w * .9
        nick = .0012 * max(0, math.sin(i * 2.7) * math.sin(i * 1.13) - .55)
        sh = spine + (edge - spine) * .36
        P.append([(0, y, z + spine), (th * .72, y, z + spine + w * .10), (th, y, z + sh), (th * .55, y, z + sh + (edge - sh) * .62), (0, y, z + edge - nick), (-th * .55, y, z + sh + (edge - sh) * .62), (-th, y, z + sh), (-th * .72, y, z + spine + w * .10)])
    blade = G.grid('Katana blade', np.array(P), closed_v=True)
    bm = bl.bm_edit(blade)
    bm.verts.ensure_lookup_table()
    bm.faces.new([bm.verts[(n - 1) * 8 + q] for q in range(8)])
    bl.bm_done(bm, blade)
    G.fix_normals(blade)
    for p in blade.data.polygons:
        p.use_smooth = False
    blade.data.materials.append(m['steel'])
    parts = [blade]

    def oval(y, a, b, r=0, n=28):
        t = np.linspace(0, 2 * np.pi, n, endpoint=False)
        return np.stack([a * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** .85, np.full(n, y), b * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** .85], 1)

    def loft(name, rows, mat, closed_ends=True):
        o = G.grid(name, np.array(rows), closed_v=True)
        if closed_ends:
            bm = bl.bm_edit(o)
            bm.verts.ensure_lookup_table()
            k = len(rows[0])
            bm.faces.new([bm.verts[q] for q in range(k)])
            bm.faces.new([bm.verts[(len(rows) - 1) * k + q] for q in range(k)])
            bl.bm_done(bm, o)
        G.fix_normals(o)
        o.data.materials.append(m[mat])
        parts.append(o)
        return o
    # habaki, tsuba (four-lobed, pierced look through relief), fuchi, core, kashira
    loft('Habaki', [oval(.128, .0052, .0170), oval(.158, .0050, .0165), oval(.160, .0044, .0158)], 'brass')
    a = np.linspace(0, 2 * np.pi, 64, endpoint=False)
    R = .037 * (1 + .075 * np.cos(4 * a) + .02 * np.cos(8 * a))
    rows = []
    for y, k in ((.1255, .30), (.1250, .55), (.1238, .80), (.1222, .93), (.1222, 1.0), (.1285, 1.0), (.1285, .93), (.1269, .80), (.1257, .55), (.1256, .30)):
        rows.append(np.stack([R * k * np.cos(a) * .94, np.full(64, y + .003), R * k * np.sin(a)], 1))
    loft('Tsuba', rows, 'iron')
    loft('Fuchi', [oval(.110, .0122, .0178), oval(.113, .0130, .0187), oval(.123, .0130, .0187), oval(.1245, .0120, .0175)], 'brass')
    core = lambda y: (.0106 - .0012 * math.exp(-((y - .0) / .07) ** 2), .0162 - .0016 * math.exp(-((y - .0) / .07) ** 2))
    loft('Tsuka', [oval(y, *core(y)) for y in np.linspace(-.130, .112, 16)], 'same')
    loft('Kashira', [oval(-.146, .0062, .0100), oval(-.1445, .0100, .0148), oval(-.139, .0128, .0185), oval(-.128, .0130, .0188), oval(-.1265, .0115, .0172)], 'brass')
    # diamond wrap: two counter-wound ribbons
    turns = 7
    for s in (1, -1):
        path, nn = [], []
        for t in np.linspace(0, 1, 220):
            y = -.126 + .234 * t
            q = s * 2 * np.pi * turns * t + (0 if s > 0 else np.pi)
            a_, b_ = core(y)
            lift = .0016 + .0012 * (.5 + .5 * math.cos(2 * q + (0 if s > 0 else np.pi)))
            path.append([(a_ + lift) * math.cos(q), y, (b_ + lift) * math.sin(q)])
            nn.append([math.cos(q) / a_, 0, math.sin(q) / b_])
        nn = np.array(nn)
        o = G.band(f'Ito {s}', np.array(path), nn / np.linalg.norm(nn, axis=1, keepdims=True), .0098, .0017, segs=2, bulge=.0006)
        o.data.materials.append(m['ito'])
        parts.append(o)
    for s in (1, -1):
        b = K.xform(K.box('Menuki', (.004, .034, .009), .0018, 2), (s * .0118, .02 * s, 0))
        b.data.materials.append(m['brass'])
        parts.append(b)
    for o in parts:
        if not o.data.uv_layers:
            K.uv_box(o)
    return parts


def scabbard(m, mouth, axis):
    """Curved lacquered saya hanging edge-up, with sageo cord."""
    side = unit(np.cross(axis, UP))
    up = np.cross(side, axis)
    L = .75
    rows = []
    n = 22
    for i, t in enumerate(np.linspace(0, 1, 40)):
        a = np.linspace(0, 2 * np.pi, n, endpoint=False)
        c = np.asarray(mouth) + axis * (L * t - .015) + up * (.017 * 4 * t * (1 - t))
        k = 1 - .10 * t
        end = .5 if i == 39 else (.9 if i == 38 else (1.06 if i < 2 else 1))
        rows.append(c + np.outer(np.cos(a) * .0135 * k * end, side) + np.outer(np.sin(a) * .0215 * k * end, up))
    s = G.grid('Saya', np.array(rows), closed_v=True)
    bm = bl.bm_edit(s)
    bm.verts.ensure_lookup_table()
    bm.faces.new([bm.verts[q] for q in range(n)])
    bm.faces.new([bm.verts[39 * n + q] for q in range(n)])
    bl.bm_done(bm, s)
    G.fix_normals(s)
    s.data.materials.append(m['lacquer'])
    out = [s]
    for t, w, mt in ((-.012, .016, 'brass'), (.12, .013, 'brass'), (.70, .042, 'iron')):
        rr = []
        for y in (0, .0015, w - .0015, w):
            a = np.linspace(0, 2 * np.pi, n, endpoint=False)
            tt = (t + .015 + y) / L
            c = np.asarray(mouth) + axis * (t + y) + up * (.017 * 4 * tt * (1 - tt))
            g = .0008 if y in (0, w) else .0022
            rr.append(c + np.outer(np.cos(a) * (.0135 * (1 - .1 * tt) + g), side) + np.outer(np.sin(a) * (.0215 * (1 - .1 * tt) + g), up))
        o = G.grid('Saya ring', np.array(rr), closed_v=True)
        G.fix_normals(o)
        o.data.materials.append(m[mt])
        out.append(o)
    kp = np.asarray(mouth) + axis * .085 + side * .0
    for k in range(3):
        a = np.linspace(0, 2 * np.pi, 20, endpoint=False)
        c = kp + axis * (.008 * k)
        o = G.tube('Sageo', c + np.outer(np.cos(a) * .0175, side) + np.outer(np.sin(a) * .0255, up), .0040, 7, closed=True)
        o.data.materials.append(m['cord'])
        out.append(o)
    b = kp + side * .018
    for q, L2 in ((1, .17), (-1, .21)):
        p = G.catmull([b, b + side * .016 + UP * .004 * q, b + side * .02 + UP * -.05 + axis * .012 * q, b + side * .018 + UP * -L2 + axis * .02 * q], 18)
        o = G.tube('Sageo tail', p, .0036, 7)
        o.data.materials.append(m['cord'])
        out.append(o)
    return out
