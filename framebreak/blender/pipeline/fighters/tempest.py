"""THE TEMPEST - a water martial artist.

Layered blue silk with wave-crest hems, wide sleeves, a long split skirt over gathered trousers,
silver clasps, a water gourd, and a braided high ponytail that carries its own weight.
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
from fighters.ronin import SPOT, mouth_parts, ragged
from rig import unit, UP, FWD, LEFT
from specs import SPECS

FINISH = dict(
    default_ratio=.55,
    ratios={'tempest_skin': 1, 'tempest_eye': .7, 'Robe': .22, 'Skirt': .30, 'Trousers': .20, 'Shoe': .26, 'clump': .55, 'strand': .55, 'braid': .55, 'Collar': .6, 'Sash': .6, 'K ': .7, 'Ribbon': .7},
    factors={'Robe': 1.15, 'Skirt': .85, 'Trousers': .75, 'K ': 1.2, 'tempest_teeth': .6, 'tempest_tongue': .15, 'Arm wrap': .5, 'Ankle wrap': .5},
    layers={'Trousers': 'trousers', 'Skirt front': 'front', 'Skirt back': 'back', 'Skirt left': 'left', 'Skirt right': 'right', 'Robe': 'robe', 'Collar': 'collar', 'Sash': 'sash', 'K clasp': 'sash', 'Ribbon': 'ribbon',
            'Arm wrap': 'arms', 'K bracer': 'arms', 'K gourd': 'gourd', 'Ankle wrap': 'feet', 'Shoe': 'feet', 'clump': 'hair', 'strand': 'hair', 'braid': 'hair', 'K hair': 'hair'},
    sees={'body': ('collar', 'hair'), 'hair': ('body',), 'front': ('sash',), 'back': ('sash',), 'left': ('sash',), 'right': ('sash',), 'robe': ('collar', 'sash'), 'collar': ('robe', 'body'), 'sash': ('robe',), 'arms': ('body',)},
    nearer={'robe': (1.7, ('lowerarm', 'hand', 'sleeve')), 'collar': (.7, ('',)), 'sash': (1.4, ('',)), 'ribbon': (2.0, ('spine_1', 'pelvis'))},
)


def silk(name, deep, mid, light, lo, hi, waves=True, rough=.56, sheen=.6, crest='#dfeef2', strokes=.35):
    """Dyed silk: indigo-to-aqua gradient in height, watercolour tide lines and stitched wave crests at the hem."""
    m = M.Mat(name)
    N = m.N
    c, r, _ = m.scan('crepe_satin', .22, strength=1.3)
    big = N.noise(m.scaled(1.0, vec=m.pos), 5.5, 6, .62, .8)
    t = N.math('ADD', m.height(lo, hi), N.math('MULTIPLY', N.math('SUBTRACT', big, .5), .42))
    col = N.ramp(t, [(0.0, bl.srgb(light)), (.22, bl.srgb(mid)), (.60, bl.srgb(deep)), (1.0, bl.srgb(deep))])
    tide = N.ramp(N.math('FRACT', N.math('MULTIPLY', t, 5.0)), [(.0, 1.0), (.07, .0), (.93, .0), (1.0, .8)])
    fade = N.ramp(t, [(.0, 1.0), (.7, 0.0)])
    col = N.mix(N.math('MULTIPLY', N.math('MULTIPLY', tide, fade), .28), col, (*bl.srgb(light), 1))
    col = N.mix(.30, col, N.mix(1.0, col, m.tint(m.lum(c, 1.7), (.55, .55, .55), (1.35, 1.35, 1.35)), 'MULTIPLY'))
    if waves:                                               # seigaiha: overlapping concentric arcs, embroidered
        s = N.new('ShaderNodeSeparateXYZ', {0: m.scaled(1.0)})
        R = .034
        u, v = N.math('DIVIDE', s.outputs[0], R * 2), N.math('DIVIDE', s.outputs[1], R)
        best = None
        for k in range(3):
            row = N.math('SUBTRACT', N.math('FLOOR', v), float(k))
            off = N.math('MULTIPLY', N.math('FLOORED_MODULO', row, 2.0), .5)
            fx = N.math('SUBTRACT', N.math('FRACT', N.math('ADD', u, off)), .5)
            dx = N.math('MULTIPLY', fx, 2.0)
            dy = N.math('SUBTRACT', v, row)
            d = N.math('SQRT', N.math('ADD', N.math('MULTIPLY', dx, dx), N.math('MULTIPLY', dy, dy)))
            inside = N.math('LESS_THAN', d, 1.0)
            ring = N.math('GREATER_THAN', N.math('SINE', N.math('MULTIPLY', d, 23.5)), .55)
            val = N.math('MULTIPLY', ring, inside)
            if best is None:
                best, cover = val, inside
            else:
                best = N.math('ADD', best, N.math('MULTIPLY', val, N.math('SUBTRACT', 1.0, cover)))
                cover = N.math('MAXIMUM', cover, inside)
        band = N.ramp(t, [(.02, 1.0), (.30, .55), (.52, 0.0)])
        k = N.math('MULTIPLY', best, band)
        col = N.mix(N.math('MULTIPLY', k, .55), col, (*bl.srgb(crest), 1))
        m.bump(k, .30, .0008)
    ao = m.ao(.05)
    streak = N.noise(m.scaled((120, 7, 1), rot=.3), 1.0, 4, .7)
    cre = N.ramp(ao, [(.2, 1.0), (.8, 0.0)])
    b = N.ramp(N.math('ADD', N.math('MULTIPLY', cre, .9), N.math('MULTIPLY', streak, .5)), [(.55, 0.0), (.85, 1.0)])
    col = N.mix(N.math('MULTIPLY', b, strokes), col, (*[x * .22 for x in bl.srgb(deep)], 1))
    return m.out(col, N.math('ADD', N.math('MULTIPLY', r, .22), rough - .1, clamp=True), sheen=sheen)


def build(preview=False):
    f = Fighter('tempest', SPECS['tempest'])
    J, co, lift = f.h.joint, f.co, f.lift
    j = lambda n: f.sk[n]['head']
    faces = lambda o: [tuple(p.vertices) for p in o.data.polygons]
    waist = np.array([0, j('spine_1')[1], j('spine_1')[2] + .075])
    nk = J('neck')
    m = dict(
        robe=silk('Tempest robe silk', '#0c2350', '#1f5f9c', '#7fd0dc', waist[2] - .10, waist[2] + .62, waves=False),
        sleeve=silk('Tempest sleeve silk', '#0f2c60', '#2470ac', '#a4e4e6', .62, 1.32),
        skirt=silk('Tempest skirt silk', '#0b2049', '#1d5c9a', '#8fdbe2', .30, 1.12),
        pale=silk('Tempest pale silk', '#6fb1c4', '#a9d8de', '#eef6f2', .2, 1.4, waves=False, strokes=.28),
        trousers=M.cloth('Tempest trousers', 'crepe_georgette', .3, '#6d868e', '#c2c9c0', .8, dust='#6f7a78', dusty=.35, hem=(.05, .6), strokes=.34, ink='#23404f', gain=1.55, sheen=.4),
        sash=silk('Tempest sash silk', '#0d6e78', '#2fa3a6', '#c8f0e6', .5, 1.3, waves=False),
        trim=M.cloth('Tempest silver braid', 'hessian_380', .05, '#7f8f98', '#e8eef0', .5, dusty=.05, strokes=.4, ink='#1c2a33', gain=1.5),
        silver=M.metal('Tempest silver', '#cfd6dc', '#6c7680', .24, .6),
        shell=M.flat('Tempest nacre', '#a9dfe0', .16, noise=.3, scale=22, coat=1.0),
        gourd=M.paint('Tempest gourd lacquer', '#123a63', '#8a6a3c', '#3a2a1a', .22, chips=.36, coat=.9, fade=.3),
        cord=M.cloth('Tempest cord', 'hessian_380', .05, '#0c5560', '#59c2c4', .75, dusty=.05, strokes=.3, gain=1.6),
        linen=M.cloth('Tempest wraps', 'rough_linen', .2, '#7f8c8a', '#cdd0c3', .9, dust='#6f7a78', dusty=.3, hem=(0, 1), strokes=.36, ink='#2a4550', gain=1.3),
        shoe=M.cloth('Tempest shoe', 'caban', .18, '#0c1c38', '#2c5078', .85, dusty=.35, hem=(0, .2), dust='#7d8378'),
        sole=M.flat('Tempest sole', '#20262b', .8, noise=.3, scale=60),
        hair=M.hair('Tempest hair', '#05060a', '#28303c', streak='#1d8f98', amount=.16, rough=.34, strands=900),
        brow=M.hair('Tempest brow', '#040405', '#141114', rough=.6, strands=60, cavity=.1),
    )

    # ---- trousers -------------------------------------------------------
    hip, ank = {1: j('thigh_l'), -1: j('thigh_r')}, {1: j('foot_l'), -1: j('foot_r')}
    tr = G.tights(f.h, 'Trousers', .007, lambda c: abs(c[0]) < .40 and c[2] < waist[2] + .06 and c[2] > .07 and not (abs(c[0]) > .22 and c[2] > .72))
    G.cut(tr, (0, 0, waist[2] - .03), (0, 0, 1), 'neg')
    G.cut(tr, (0, 0, .155), (0, 0, 1), 'pos')
    G.cut(tr, (0, j('thigh_l')[1] + .01, 0), (0, 1, 0), None, seam=True, region=lambda c: abs(c[0]) > .06)
    G.cut(tr, (0, j('calf_l')[1] + .02, 0), (0, 1, 0), None, seam=True, region=lambda c: abs(c[0]) < .16 and c[2] < .78)
    G.unwrap(tr)
    G.subdivide(tr, 2)
    c = bl.coords(tr)
    out = c.copy()
    for i, v in enumerate(c):
        s = 1 if v[0] > 0 else -1
        a, b = hip[s], ank[s]
        t = np.clip((a[2] - v[2]) / (a[2] - b[2]), 0, 1)
        ax = a + (b - a) * t
        r = v[:2] - ax[:2]
        g = 1 + .95 * math.sin(math.pi * min(1, t * .98) ** 1.35) ** 1.1 * (t > 0)
        q = ax[:2] + r * g
        if t > .05:
            q[0] = s * max(s * q[0], .008)
        out[i, :2] = q
    bl.set_coords(tr, out)

    # ---- robe -----------------------------------------------------------
    SH = {k: (j(f'upperarm_{k}'), j(f'lowerarm_{k}'), j(f'hand_{k}')) for k in 'lr'}
    robe = G.tights(f.h, 'Robe', .010, lambda c: c[2] > waist[2] - .08 and c[2] < nk[2] + .03)
    G.cut(robe, (0, 0, waist[2] - .03), (0, 0, 1), 'pos')
    for k, s in (('l', 1), ('r', -1)):
        sh, el, wr = SH[k]
        G.cut(robe, el + unit(wr - el) * np.linalg.norm(wr - el) * .72, unit(wr - el), 'neg', region=lambda c, s=s: c[0] * s > .25)
        arm = unit(el - sh)
        lowdir = unit(np.cross(np.cross(arm, [0, 1, 0]), arm))
        lowdir = lowdir * (1 if lowdir[2] < 0 else -1)
        G.cut(robe, sh, unit(np.cross(arm, [0, -.1, 1.])), None, seam=True, region=lambda c, s=s, sh=sh, L=lowdir: c[0] * s > sh[0] * s - .02 and np.dot(c - sh, L) > 0)
    G.cut(robe, (0, SH['l'][0][1] + .012, 0), (0, 1, 0), None, seam=True, region=lambda c: c[2] < SH['l'][0][2] - .06 and abs(c[0]) < .26)
    # crossover neck: a V in front, a low curve behind
    vz = SH['l'][0][2] - .115
    def neckhole(c):
        if c[1] < j('chest')[1] - .005:
            return c[2] > vz and abs(c[0]) < (c[2] - vz) * .50
        return c[2] > nk[2] + .008
    pl = [((s * .0, 0, vz), np.cross([s * .50, 0, 1.0], [0, 1, 0])) for s in (1, -1)] + [((0, 0, nk[2] + .008), (0, 0, 1))]
    G.trim(robe, pl, neckhole)
    # set-in sleeves: a sewn line round each armhole, and everything beyond it is cut from the sleeve cloth
    for s in (1, -1):
        G.cut(robe, (s * .2, 0, 0), (1, 0, 0), None, seam=True, region=lambda c, s=s: c[0] * s > .1)
    robe.data.polygons.foreach_set('material_index', [2 if abs(p.center[0]) > .2 else 0 for p in robe.data.polygons])
    G.unwrap(robe)
    G.subdivide(robe, 2)
    c = bl.coords(robe)
    seam = (np.abs(c[:, 1] - SH['l'][0][1] - .012) < .011) & (np.abs(c[:, 0]) < .20) & (c[:, 2] < SH['l'][0][2] - .05)      # the side seams: narrow cells there crinkle in the solver
    out = c.copy()
    down = unit(np.array([0, .10, -1.]))
    for i, v in enumerate(c):
        for k, s in (('l', 1), ('r', -1)):
            sh, el, wr = SH[k]
            arm, fore = unit(el - sh), unit(wr - el)
            ta = np.dot(v - sh, arm) / np.linalg.norm(el - sh)
            if v[0] * s > sh[0] * s - .02 and ta > .10:
                tf = np.dot(v - el, fore)
                onf = tf > 0
                ax = el + fore * tf if onf else sh + arm * np.dot(v - sh, arm)
                t = np.clip(ta if not onf else 1 + tf / np.linalg.norm(wr - el), 0, 1.8)
                r = v - ax
                g = 1 + .22 * min(t, 1) + 2.4 * np.clip((t - .85) / .87, 0, 1) ** 1.3
                sag = max(0, float(np.dot(unit(r), down)))
                out[i] = ax + r * g + down * sag ** 1.4 * .27 * np.clip((t - .75) / .97, 0, 1) ** 1.2 + fore * .05 * np.clip((t - 1.1) / .6, 0, 1)
                break
        else:
            if v[2] < SH['l'][0][2] - .1:
                out[i] = v + unit([v[0], v[1] - waist[1], 0]) * .004
    bl.set_coords(robe, out)

    def skirt(name, a0, a1, top, length, flare, nu, nv, off, rag, base=0.0, pleats=0, lead=0.0):
        P = np.zeros((nu, nv, 3))
        ring = G.outline(f.torso, [0, waist[1], top])
        for i, a in enumerate(np.radians(np.linspace(a0, a1, nu))):
            d = np.array([math.sin(a), -math.cos(a), 0])
            r0 = ring(a) + off
            edge = abs(2 * i / (nu - 1) - 1)
            for q, t in enumerate(np.linspace(0, 1, nv)):
                L = length * (1 - lead * edge ** 2) + rag(a) * t
                rr = r0 + base * t ** .5 + flare * t + .010 * math.sin(i / (nu - 1) * math.pi * pleats) * t
                P[i, q] = np.array([0, waist[1], 0]) + d * rr + [0, 0, top - L * t]
        o = G.grid(name, P)
        o['nu'], o['nv'] = nu, nv
        o.data.flip_normals()
        return o
    top = waist[2] - .005
    zero = lambda a: 0.0
    panels = {
        'front': skirt('Skirt front', -34, 34, top, .74, .10, 44, 42, .017, zero, .055, 6, -.10),
        'back': skirt('Skirt back', 128, 232, top, .80, .13, 66, 44, .017, zero, .07, 9, .06),
        'left': skirt('Skirt left', 26, 134, top - .004, .60, .17, 66, 36, .024, zero, .075, 9, .22),
        'right': skirt('Skirt right', 226, 334, top - .004, .60, .17, 66, 36, .024, zero, .075, 9, .22),
    }
    body_c = G.collider(co, f.F, inflate=.004)
    G.simulate(tr, 44, pin=lambda v: 1.0 if v[2] > waist[2] - .06 or v[2] < .165 else 0.0, shrink=-.03, mass=.25, tension=12, bend=.35, quality=6, distance=.004, gravity=.9)
    col = lambda v: v[2] < waist[2] - .005 or (abs(v[0]) < .11 and v[2] > vz - .02 and abs(abs(v[0]) - max(0, v[2] - vz) * .50) < .014 and v[1] < j('chest')[1]) or v[2] > nk[2] - .012
    G.simulate(robe, 50, pin=lambda v: 1.0 if col(v) else 0.0, shrink=-.045, mass=.16, tension=9, bend=.12, shear=3, quality=7, distance=.004, gravity=.85)
    tcol = G.collider(bl.coords(tr), faces(tr), 'TrouserCollider', .003)
    G.simulate(panels['front'], 38, pin=lambda v: 1.0 if v[2] > top - .014 else 0.0, shrink=-.02, mass=.18, tension=10, bend=.15, shear=3, quality=6, distance=.004)
    G.simulate(panels['back'], 15, pin=lambda v: 1.0 if v[2] > top - .050 else 0.0, shrink=0, mass=.18, tension=12, bend=.8, shear=4, quality=7, distance=.004, gravity=.5)
    pc = [G.collider(bl.coords(panels[n]), faces(panels[n]), 'PanelCollider', .003) for n in ('front', 'back')]
    for n in ('left', 'right'):
        G.simulate(panels[n], 38, pin=lambda v: 1.0 if v[2] > top - .020 else 0.0, shrink=-.02, mass=.18, tension=10, bend=.15, shear=3, quality=6, distance=.004)
    for o in [body_c, tcol] + pc:
        bpy.data.objects.remove(o)
    G.heal(robe, .03), G.heal(tr, .03)
    G.unpoke(robe, f.surf, .0055), G.unpoke(tr, f.surf, .005)
    for o in [robe, tr] + list(panels.values()):
        G.relax(o, 1, .3)

    # ---- collars, sash, ribbons ----------------------------------------
    def neckline(lap, lead):
        """Collar path: nape, over the shoulder, down the V, tucked under the sash on the far side."""
        P = []
        for s0 in ((1, -1) if lap > 0 else (-1, 1)):
            pass
        side = lap
        pts = [[side * -.0, .5, nk[2] + .012], [side * .050, .5, nk[2] + .012]]
        line = []
        for t in np.linspace(0, 1, 26):                     # back half
            a = math.radians(180 - 100 * t)
            c0 = np.array([0, nk[1] + .012, nk[2] + .010 - .006 * t])
            d = np.array([side * math.sin(a), -math.cos(a), 0])
            r = f.trunk.ray(c0, d, last=True) or .08
            line.append(c0 + d * (min(r, .085) + .010))
        e = np.array([-side * .085, 0, waist[2] + .010])
        s_ = line[-1]
        for t in np.linspace(.06, 1, 34):
            x = s_[0] + (e[0] - s_[0]) * t
            z = s_[2] + (e[2] - s_[2]) * t ** .96
            hit = rs.tree.ray_cast((x, -.6, z), (0, 1, 0), 1.0)
            hit2 = f.trunk.tree.ray_cast((x, -.6, z), (0, 1, 0), 1.0)
            y = min([h[0][1] for h in (hit, hit2) if h[0]] or [-.1])
            line.append(np.array([x, y - lead, z]))
        L = G.catmull(line, 80)
        for _ in range(14):
            L[1:-1] = (L[:-2] + 2 * L[1:-1] + L[2:]) / 4
        _, n, _, _ = f.surf.nearest(L)
        n = rig.smooth(n, [(i, i + 1, i + 1) for i in range(79)], 24)
        return L, n / np.linalg.norm(n, axis=1, keepdims=True)
    rs = rig.Surface(bl.coords(robe), faces(robe))
    extra = []
    for lap, lead, off, w, mt, nm in ((1, .0035, .0, .046, 'pale', 'under'), (-1, .0075, .0, .046, 'pale', 'over'), (1, .0055, .020, .010, 'trim', 'under trim'), (-1, .0098, .020, .010, 'trim', 'over trim')):
        L, n = neckline(lap, lead)
        T, _, B = G.frames(L, n)
        shift = B * (off * (1 if lap < 0 else -1)) if off else 0
        extra.append((G.band(f'Collar {nm}', L + shift, n, w, .0042 if w > .02 else .0055, bulge=.0012, segs=4), mt, 8))
    # the tunic panel that closes the V under the crossover
    sashes = []
    for h, w, o, tilt, mt in ((-.032, .060, .021, .006, 'sash'), (.012, .064, .024, -.010, 'sash'), (.046, .030, .0265, .012, 'pale')):
        P, N = G.around(f.torso, waist + [0, 0, .0], UP, FWD, h, 80, o, tilt=(tilt, .006, 0), taut=True, span=(-.06, .06))
        for _ in range(3):
            P = (np.roll(P, 1, 0) + 2 * P + np.roll(P, -1, 0)) / 4
        sashes.append((G.band('Sash', P, N, w, .005, closed=True, bulge=.0035, segs=6), mt))
    P, N = G.around(f.torso, waist, UP, FWD, .006, 90, .036, tilt=(0, .004, 0), taut=True, span=(-.06, .06))
    P = (np.roll(P, 1, 0) + 2 * P + np.roll(P, -1, 0)) / 4
    sashes.append((G.tube('Sash cord', P, .0048, 8, closed=True), 'cord'))
    # everything the sash holds down runs under it
    belts = G.Belts([o for o, _ in sashes[:3]], waist)
    print('  eased', G.unfold(panels['back'], .006), 'combed', {n: G.comb(panels[n], waist) for n in ('front', 'left', 'right')}, 'unfolded', G.unfold(robe), G.unfold(tr, .006))
    bl.set_coords(robe, G._ease(robe, bl.coords(robe), seam, 30, 1))
    print('  softened', G.soften(robe), G.soften(tr, 50), [G.soften(o, 75) for o in panels.values()])
    G.unpoke(robe, f.surf, .0055)
    print('  tucked in', belts.under(robe, .005), [belts.under(q[0], .003) for q in extra], {n: belts.under(o, .0035 if n in ('front', 'back') else .002) for n, o in panels.items()})
    hung = G.Belts(list(panels.values()), waist)
    print('  trousers under sash and skirt', belts.under(tr, .007), hung.under(tr, .004, low=belts.z0 - .13))
    fr = P[np.argmin(P[:, 1])]
    # nacre clasp shaped like a breaking wave
    clasp = K.lathe('K clasp ring', [(.021, -.003), (.0275, -.003), (.029, 0), (.0275, .003), (.021, .003)], 34)
    K.xform(clasp, fr + [0, -.007, 0], [0, -1, 0], [0, 0, 1])
    gem = K.lathe('K clasp gem', [(0, -.002), (.0205, -.002), (.0195, .002), (.013, .0058), (.006, .0072), (0, .0075)], 28)
    K.xform(gem, fr + [0, -.007, 0], [0, -1, 0], [0, 0, 1])
    curl = G.catmull([[-.034, -.012], [-.018, .020], [.008, .028], [.024, .012], [.016, -.004], [.004, .002]], 26)
    cur = G.tube('K clasp wave', np.column_stack([fr[0] + curl[:, 0], np.full(26, fr[1] - .0125), fr[2] + curl[:, 1]]), np.linspace(.0036, .0018, 26), 7)
    jewels = [(clasp, 'silver'), (gem, 'shell'), (cur, 'silver')]
    ribbons = []
    bkp = P[np.argmax(P[:, 1])]
    for i, (s, L, w) in enumerate(((1, .74, .052), (-1, .62, .052))):
        p0 = bkp + [s * .012, .008, 0]
        path = G.catmull([p0, p0 + [s * .020, .030, -.03], p0 + [s * .036, .045, -L * .33], p0 + [s * .050, .050, -L * .66], p0 + [s * .055, .046, -L]], 40)
        nn = np.tile(unit([s * .25, 1, 0]), (40, 1))
        r = G.band(f'Ribbon {i}', path, nn, w * np.linspace(.6, 1, 40), .0018, segs=3)
        ribbons.append((r, hung.lay(r, path)))
    bow = []
    for s in (1, -1):
        q = G.catmull([bkp + [0, .010, .004], bkp + [s * .035, .030, .030], bkp + [s * .082, .030, .020], bkp + [s * .078, .028, -.018], bkp + [s * .030, .024, -.012], bkp + [0, .012, 0]], 30)
        bow.append(G.band('Ribbon bow', q, np.tile([0, 1., .2], (30, 1)), .040, .0022, segs=3))
    kn_ = G.tube('Ribbon knot', G.catmull([bkp + [-.014, .014, .014], bkp + [0, .026, 0], bkp + [.014, .014, -.014]], 12), .013, 10)
    bow.append(kn_)

    # gourd flask on the right hip
    ga = waist + [-.150, -.050, -.075]
    gd = K.lathe('K gourd', [(0, -.070), (.020, -.069), (.036, -.060), (.043, -.042), (.040, -.022), (.026, -.006), (.0195, .002), (.022, .012), (.027, .022), (.025, .034), (.015, .043), (.009, .047), (.009, .056), (0, .056)], 26)
    K.xform(gd, ga, [-.12, 0, 1], [0, -1, 0])
    stop = K.xform(K.lathe('K gourd stopper', [(0, .050), (.0115, .050), (.0125, .054), (.0125, .061), (.009, .066), (0, .067)], 18), ga, [-.12, 0, 1], [0, -1, 0])
    a = np.linspace(0, 2 * np.pi, 24, endpoint=False)
    gc = []
    for z in (.0, .0045):
        ring = np.stack([.0215 * np.cos(a), np.full(24, .001 + z), .0215 * np.sin(a)], 1)
        gc.append(K.xform(G.tube('K gourd cord', ring, .0028, 6, closed=True), ga, [-.12, 0, 1], [0, -1, 0]))
    gc.append(G.tube('K gourd hanger', G.catmull([ga + [-.012, -.018, .008], ga + [.004, -.020, .045], waist + [-.128, -.070, .0]], 16), .0026, 6))

    # ---- arms, legs, feet ----------------------------------------------
    wraps, shoes = [], []
    for k, s in (('l', 1), ('r', -1)):
        sh, el, wr = SH[k]
        mid = j(f'middle_1_{k}')
        wraps.append((G.wrap(f'Arm wrap {k}', f.limb['arm_' + k], el + (wr - el) * .38, wr + (wr - el) * .03, 7.5, .030, .0012, .0017, 40 + s, steps=26, cross=.004), 'linen'))
        wraps.append((G.wrap(f'Arm wrap palm {k}', f.limb['hand_' + k], wr + (mid - wr) * .22, mid - (mid - wr) * .16, 2.6, .021, .001, .0015, 50 + s, steps=26, ref=f.sk[f'hand_{k}']['rot'][:, 2]), 'linen'))
        # silver bracer with a wave relief
        ax = unit(wr - el)
        out_ = unit(-f.sk[f'hand_{k}']['rot'][:, 2] - ax * np.dot(-f.sk[f'hand_{k}']['rot'][:, 2], ax))
        br = G.plate(f'K bracer {k}', f.limb['arm_' + k], el, wr, out_, [(.56, -72), (.93, -60), (.93, 60), (.56, 72)], offset=.0055, bulge=.002, res=(26, 26), thick=.003, bevel=.001,
                     shape=lambda u, v: .0022 * math.sin(22 * (u + .25 * math.sin(v * 9))) * math.exp(-((v - .5) / .38) ** 4))
        jewels.append((br, 'silver', f'lowerarm_twist_{k}'))
        kn, an = j(f'calf_{k}'), j(f'foot_{k}')
        wraps.append((G.wrap(f'Ankle wrap {k}', f.limb['leg_' + k], an + (kn - an) * .26, an + (kn - an) * .03, 5.5, .032, .0045, .002, 60 + s, steps=28, cross=.004), 'linen'))
        print(f'  sleeve {k} laid over bracer and wraps', G.over_limb(robe, [br, next(q[0] for q in wraps if q[0].name.startswith(f'Arm wrap {k}'))], el, wr))
        st = G.tights(f.h, f'Shoe {k}', .0045, lambda c, s=s: c[0] * s > 0 and c[2] < .16)
        G.cut(st, (0, an[1], .092), unit([0, .55, 1.0]), 'neg')
        G.unwrap(st)
        G.subdivide(st, 2)
        c = bl.coords(st)
        c[:, 2] = np.maximum(c[:, 2], lift - .002)
        toe = j(f'ball_{k}')
        tipk = np.clip((toe[1] - .035 - c[:, 1]) / .035, 0, 1)
        c[:, 2] += tipk ** 2 * .010 * (c[:, 2] > lift)
        bl.set_coords(st, c)
        shoes.append((st, k, 'shoe'))
        ss = rig.Surface(c, faces(st))
        fd = unit((toe - an) * [1, 1, 0])
        sd = np.array([-fd[1], fd[0], 0])
        F = c[c[:, 2] < lift + .035]
        u, w = (F - an) @ fd, (F - an) @ sd
        us = np.linspace(u.min() - .003, u.max() + .003, 26)
        hi = np.array([w[np.abs(u - x) < .016].max() if (np.abs(u - x) < .016).any() else 0 for x in us]) + .003
        lo = np.array([w[np.abs(u - x) < .016].min() if (np.abs(u - x) < .016).any() else 0 for x in us]) - .003
        for q in (hi, lo):
            q[0] = q[2] * .45; q[-1] = q[-3] * .45
            q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
        ring = np.array([an * [1, 1, 0] + fd * x + sd * h for x, h in zip(us, hi)] + [an * [1, 1, 0] + fd * x + sd * l for x, l in zip(us[::-1], lo[::-1])])
        rows = np.array([[*(ring.mean(0) + (p - ring.mean(0)) * q)[:2], z] for z, q in ((0, .97), (.002, 1), (lift, 1.0), (lift + .003, .975)) for p in ring]).reshape(4, len(ring), 3)
        sole = G.grid(f'Shoe sole {k}', rows, closed_v=True)
        import bmesh
        bm = bl.bm_edit(sole)
        bm.verts.ensure_lookup_table()
        bm.faces.new([bm.verts[q] for q in range(len(ring))])
        bl.bm_done(bm, sole)
        G.fix_normals(sole)
        shoes.append((sole, k, 'sole'))
        P, N = G.around(f.limb['leg_' + k], an + [0, .004, .010], unit([0, .20, 1.0]), FWD, 0, 34, .0085)
        P = (np.roll(P, 1, 0) + 2 * P + np.roll(P, -1, 0)) / 4
        shoes.append((G.tube('Shoe cord', P, .0036, 7, closed=True), k, 'cord'))

    # ---- hair -----------------------------------------------------------
    hc = np.array([0, J('head')[1] + .004, J('head-2')[2] - .094])
    hairline = [(0, 37), (14, 39), (28, 37), (42, 27), (54, 9), (66, -8), (80, -13), (94, -16), (108, -34), (140, -46), (180, -50)]
    sc = H.Scalp(f.headsurf, hc, hairline)
    tie_d = H.sph(180, 47)
    tie = sc.point(tie_d, .026)
    rng = np.random.default_rng(21)
    parts_h = []
    roots = sc.roots(330, 8)
    for i, d in enumerate(roots):
        w = math.degrees(math.acos(np.clip(np.dot(d, tie_d), -1, 1)))
        if w < 16:
            continue
        n = max(4, int(w / 13))
        jit = rng.normal(0, 1, 3)
        jit = jit / max(1, np.linalg.norm(jit)) * .012
        path = [sc.point(H.slerp(d, tie_d, t), .0012 + .0075 * math.sin(math.pi * min(1, t * 1.02)) ** .8 + .004 * t + rng.uniform(0, .0016)) for t in np.linspace(0, .86, n)]
        path[0] = sc.point(d, -.003)
        path.append(tie + jit)
        parts_h.append((H.clump(f'clump{i}', path, .0098 * rng.uniform(.8, 1.15), .20, i, 6, tip=.55, root=.35, up=d, n=max(8, int(w / 7))), 'scalp'))
    back_ = unit(tie_d * .7 + np.array([0, .75, .1]))
    # ponytail: loose locks outside, a thick braid through the middle
    base = tie + back_ * .018
    drop = lambda x, L, k: G.catmull([tie + x * .5, base + x + [0, .010, .012], base + x * 1.7 + [0, .058, .000], base + x * 2.2 + [0, .078, -.10], base + x * 2.3 + [0, .070, -L * .55], base + x * 1.9 + [k, .055, -L]], 30)
    Ltail = .62
    for i in range(46):
        a, r = rng.uniform(0, 6.28), .013 * math.sqrt(rng.uniform(.1, 1))
        L = Ltail * rng.uniform(.70, 1.08)
        P = drop(np.array([r * math.cos(a), r * .4 * math.sin(a), r * .5 * math.sin(a)]), L, rng.normal(0, .012))
        P = P + np.stack([.006 * np.sin(np.linspace(0, 7, 30) + a), 0 * P[:, 0], 0 * P[:, 0]], 1) * np.linspace(0, 1, 30)[:, None]
        parts_h.append((H.clump(f'strand{i}', P, .0105 * rng.uniform(.7, 1.2), .34, 300 + i, 6, tip=.06, root=.7, up=unit([math.cos(a), 1.2, 0]), n=22, power=1.9), 'tail'))
    core = drop(np.array([0, .012, .0]), Ltail * 1.12, 0.0)
    core = G.catmull(core, 110)
    T, N_, B_ = G.frames(core, np.tile([0, 1., 0], (110, 1)))
    for q in range(3):                                      # three-strand plait
        ph = 2 * np.pi * q / 3
        t = np.linspace(0, 1, 110)
        w = 2 * np.pi * 8.5 * t + ph
        amp = .0125 * (1 - .55 * t)
        P = core + B_ * (np.sin(w) * amp)[:, None] + N_ * (.010 + np.sin(2 * w) * amp * .42)[:, None]
        rr = .0098 * (1 - .50 * t) * (.92 + .08 * np.sin(w * 2 + 1))
        o = G.tube(f'braid{q}', P, rr, 8, squash=(1, .8))
        H.tone(o, .35 + .25 * q)
        parts_h.append((o, 'tail'))
    rings_h = []
    for t, r in ((0.0, .0215), (.35, .0195), (.72, .0150), (.955, .0105)):
        i = int(t * 109)
        c0 = (tie + back_ * .010) if t == 0 else core[i] + N_[i] * .010
        d = back_ if t == 0 else T[i]
        o = K.lathe('K hair ring', [(r * .7, -.010), (r, -.010), (r * 1.10, -.006), (r * 1.04, 0), (r * 1.10, .006), (r, .010), (r * .7, .010)], 26)
        K.xform(o, c0, d)
        rings_h.append((o, t, c0))
    pin = K.extrude('K hair pin', [(-.004, -.075), (.004, -.075), (.0055, .055), (.018, .078), (.034, .080), (.026, .092), (.004, .096), (-.012, .080), (-.0055, .055)], .003, .001, 2)
    K.xform(pin, tie + back_ * .012 + [0, 0, .006], unit([1., -.12, .30]), back_)
    # face-framing strands
    front = []
    for i, (a, e, L, s, bow_) in enumerate(((27, 36, .215, 1, .018), (35, 32, .170, 1, .011), (43, 25, .140, 1, .007), (-29, 36, .200, -1, .019), (-38, 30, .155, -1, .010), (-21, 39, .105, -1, .022))):
        d = H.sph(a, e)
        p0 = sc.point(d, -.003)
        o = unit(d * [1, 1, 0])
        p1 = p0 + o * .012 + [0, 0, .008]
        path = [p0, p1, p1 + o * .012 + [s * bow_ * .8, -.004, -L * .24], p1 + o * .004 + [s * bow_ * 1.15, .000, -L * .60], p1 + [s * bow_ * .55, .006, -L]]
        front.append((H.clump(f'strandf{i}', path, .0056, .32, 700 + i, 6, tip=.05, root=.5, up=o, n=18), p1, path, s))
    # baby hair along the hairline
    bp = [H.sph(a, sc.line(a) + e) for a in np.linspace(-104, 104, 460) for e in (rng.normal(-1.5, 1.6),)]
    bpos = np.array([sc.point(d) for d in bp])
    _, bn, _, _ = f.surf.nearest(bpos)
    bfl = np.array([unit(tie_d - d * np.dot(tie_d, d)) for d in np.array(bp)])
    baby, byroot = H.tufts('Baby', bpos, bn, bfl, .017, .0004, 5, lift=.14, curl=.05, jitter=.20)
    byat = f.attach(bpos)
    # brows and lashes
    pts, flow = [], []
    for s in (1, -1):
        e = J('l-eye' if s > 0 else 'r-eye')
        P = G.catmull([e + [-s * .0120, 0, .0128], e + [s * .006, 0, .0178], e + [s * .018, 0, .0168], e + [s * .0275, 0, .0112]], 64)
        for t, q in zip(np.linspace(0, 1, 64), P):
            for _ in range(int(20 - 9 * t)):
                z = q + [rng.normal(0, .0008), 0, rng.normal(0, .00125 * (1 - t * .6))]
                hit = f.headsurf.tree.ray_cast((z[0], z[1] - .1, z[2]), (0, 1, 0), .2)
                if hit[0]:
                    pts.append(np.array(hit[0])), flow.append([s, 0, .75 - 1.35 * t])
    pts = np.array(pts)
    _, nn, _, _ = f.surf.nearest(pts)
    brow, broot = H.tufts('Brows', pts, nn, np.array(flow), .0068, .00036, 8, lift=.22, curl=.10, jitter=.09)
    bat = f.attach(pts)
    # earrings
    ears = []
    for s in (1, -1):
        hd = np.nonzero((f.dom == 'head') & (co[:, 0] * s > 0) & (np.abs(co[:, 1] - J('head')[1]) < .04))[0]
        e = co[hd[np.argmax(co[hd, 0] * s)]]
        near = hd[np.linalg.norm(co[hd] - (e - [0, 0, .030]), axis=1) < .02]
        lobe = co[near[np.argmin(co[near, 2] - .5 * co[near, 0] * s)]]
        dp = K.lathe('K ear drop', [(0, -.014), (.0052, -.010), (.0060, -.005), (.0038, .002), (.0012, .008), (0, .009)], 14)
        ears.append((K.xform(dp, lobe + [s * .002, 0, -.013], UP, FWD), 'shell'))
        a = np.linspace(0, 2 * np.pi, 16, endpoint=False)
        ears.append((G.tube('K ear ring', lobe + np.stack([0 * a + s * .002, .0048 * np.cos(a), .0048 * np.sin(a)], 1), .0009, 6, closed=True), 'silver'))

    # ---- bones ----------------------------------------------------------
    def held(o):
        """How far down a panel the sash holds it: its bones start there."""
        z = bl.coords(o).reshape(o['nu'], o['nv'], 3)[:, :, 2].mean(0)
        return float(np.clip((z[0] - belts.z0) / (z[0] - z[-1]), 0, .5))

    def joints(o, u, segs):
        nu, nv = o['nu'], o['nv']
        c = bl.coords(o).reshape(nu, nv, 3)
        i = int(round(u * (nu - 1)))
        return [c[max(0, i - 1):i + 2, int(round(v * (nv - 1)))].mean(0) for v in np.linspace(held(o), 1, segs + 1)]
    ch = {}
    for n, us, segs in (('front', (.12, .88), 4), ('back', (.08, .5, .92), 4), ('left', (.08, .5, .92), 3), ('right', (.08, .5, .92), 3)):
        ch[n] = (us, [f.chain(f'skirt_{n}_{i + 1}', 'pelvis', joints(panels[n], u, segs), kind='skirt', stiff=.08, damp=.92, radius=.015, gravity=.9, ring='skirt_' + n, order=i) for i, u in enumerate(us)])
    rc = bl.coords(robe)
    slv = {}
    for k, s in (('l', 1), ('r', -1)):
        sh, el, wr = SH[k]
        arm, fore = unit(el - sh), unit(wr - el)
        slv[k] = []
        for i, t in enumerate((1.02, 1.36, 1.70)):
            ax = el + (wr - el) * (t - 1)
            near = rc[(rc[:, 0] * s > .2) & (np.abs((rc - ax) @ fore) < .022)]
            bot = near[np.argmin(near[:, 2])] if len(near) else ax + [0, 0, -.2]
            p0 = ax + (bot - ax) * .22
            slv[k].append(f.chain(f'sleeve_{k}_{i + 1}', f'lowerarm_{k}', [p0, p0 + (bot - p0) * .5, bot], kind='sleeve', stiff=.07, damp=.91, radius=.01, gravity=.9, ring='sleeve_' + k, order=i, ref=fore))
    rib = [f.chain(f'ribbon_{i + 1}', 'spine_1', [p[0], p[10], p[20], p[30], p[39]], kind='cord', stiff=.02, damp=.95, radius=.01, gravity=.55) for i, (_, p) in enumerate(ribbons)]
    hj = [core[int(t * 109)] + N_[int(t * 109)] * .006 for t in (.05, .20, .38, .58, .78, .97)]
    hch = f.chain('tail_1', 'head', hj, kind='hair', stiff=.05, damp=.94, radius=.022, gravity=.9)
    lk = [f.chain(f'lock_{k}', 'head', [p[1], p[2], p[3], p[4]], kind='hair', stiff=.10, damp=.92, radius=.008, gravity=.7) for k, p in (('l', front[0][2]), ('r', front[3][2]))]
    gch = f.chain('gourd_1', 'pelvis', [ga + [0, 0, .05], ga + [.0, 0, -.06]], kind='cord', stiff=.08, damp=.93, radius=.03, gravity=1.0)
    f.finish_rig()

    # ---- assemble -------------------------------------------------------
    def makeup(mm, col):
        N = mm.N
        # water-blue mark: two strokes under each eye and one on the lower lip, plus a scalp shadow
        e = J('l-eye')
        p = N.new('ShaderNodeSeparateXYZ', {0: mm.pos})
        ax = N.math('ABSOLUTE', p.outputs[0])
        for dx, dz, L, w in ((.004, -.021, .020, .0021), (.012, -.0185, .013, .0017)):
            u = N.math('SUBTRACT', ax, float(e[0] + dx))
            v = N.math('SUBTRACT', p.outputs[2], float(e[2] + dz))
            q = N.math('ADD', N.math('POWER', N.math('ABSOLUTE', N.math('DIVIDE', N.math('ADD', u, N.math('MULTIPLY', v, -.25)), w)), 2.0), N.math('POWER', N.math('ABSOLUTE', N.math('DIVIDE', v, L * .5)), 2.4))
            k = N.math('MULTIPLY', N.ramp(q, [(.55, 1.0), (1.0, 0.0)]), N.ramp(p.outputs[1], [(0.0, 1.0), (.01, 0.0)]))
            br = N.noise(mm.scaled((900, 900, 90), vec=mm.pos), 1.0, 3, .7)
            col = N.mix(N.math('MULTIPLY', k, N.math('ADD', .55, N.math('MULTIPLY', br, .5)), clamp=True), col, (*bl.srgb('#2aa5b4'), 1))
        k2 = M.scalp(mm, hc, hairline, 3.0)
        return N.mix(N.math('MULTIPLY', k2, .93), col, (.010, .011, .015, 1))
    skm = M.skin('Tempest skin', SPECS['tempest'], (.95, .84, .78), rough=.42, pores=.22, sss=.16, warm=.2, paint=makeup)
    armb = ('lowerarm', 'hand') + tuple(rig.FINGERS)
    f.skin(lambda c, b: b.startswith(armb) or b in ('head', 'neck') or (c[2] > vz - .03 and abs(c[0]) < .16 and not b.startswith('upperarm')), [skm])
    f.eyes([M.eye('Tempest eye', '#1f8f94', '#06242b', '#dcdcd8')])
    mouth_parts(f)
    for o, r, at in ((baby, byroot, byat), (brow, broot, bat)):
        o.data.materials.append(m['brow'])
        f.add(o, 'hair', f.w_rigid(len(o.data.vertices), 'head'), 'hair', lambda d, r=r, at=at: at(d)[r])

    def simple(o, mat, W=None, group='outfit', detail='silk', steps=2):
        o.data.materials.clear()
        o.data.materials.append(m[mat])
        if W is None:
            W = f.w_body(bl.coords(o), faces(o), steps)
        return f.add(o, group, W, detail)

    strap = lambda n: f.w_rigid(n, 'spine_1') * .7 + f.w_rigid(n, 'pelvis') * .3

    def lined(o, mat, inner, W, t=.0018):
        o.data.materials.clear()
        o.data.materials.append(m[mat]), o.data.materials.append(m[inner])
        G.thicken(o, t, -1, True, 1, 0)
        f.add(o, 'outfit', np.vstack([W, W])[:len(o.data.vertices)], 'silk')
    lc = bl.coords(tr)
    simple(tr, 'trousers', f.w_body(lc, faces(tr), 14))
    for n, o in panels.items():
        nu, nv = o['nu'], o['nv']
        i = np.arange(nu * nv)
        us, cs = ch[n]
        W = f.w_chain((i // nv) / (nu - 1), (i % nv) / (nv - 1), cs, us, f.w_body(bl.coords(o), None), hold=held(o))
        W = belts.hold(bl.coords(o), W, strap(len(W)), .02)
        lined(o, 'skirt', 'pale', rig.smooth(W, faces(o), 3, .4))
    Wb = f.w_body(rc, faces(robe), 16)
    W = Wb.copy()
    _, _, _, dist = f.surf.nearest(rc)
    mat_i = np.zeros(len(robe.data.polygons), dtype=np.int32)
    for k, s in (('l', 1), ('r', -1)):
        sh, el, wr = SH[k]
        fore = unit(wr - el)
        t = 1 + (rc - el) @ fore / np.linalg.norm(wr - el)
        sel = (rc[:, 0] * s > .2) & (t > .80)
        wc = f.w_chain(t, np.clip((dist - .025) / .17, 0, 1), slv[k], (1.02, 1.36, 1.70), Wb)
        g = (np.clip((dist - .025) / .05, 0, 1) * np.clip((t - .85) / .2, 0, 1) * sel)[:, None]
        W = W * (1 - g) + wc * g
    # sleeves use their own dye run
    cut_from = np.empty(len(robe.data.polygons), dtype=np.int32)
    robe.data.polygons.foreach_get('material_index', cut_from)
    robe.data.materials.append(m['robe']), robe.data.materials.append(m['pale']), robe.data.materials.append(m['sleeve'])
    li = np.array([np.mean(rc[list(p.vertices), 0]) for p in robe.data.polygons])
    zi = np.array([np.mean(rc[list(p.vertices), 2]) for p in robe.data.polygons])
    robe.data.polygons.foreach_set('material_index', cut_from)
    W = belts.hold(rc, rig.smooth(W, faces(robe), 4, .4), strap(len(rc)))
    n0 = len(rc)
    G.thicken(robe, .0018, -1, True, 0, 0)
    pi = np.empty(len(robe.data.polygons), dtype=np.int32)
    robe.data.polygons.foreach_get('material_index', pi)
    inner = np.array([min(p.vertices) >= n0 for p in robe.data.polygons])
    robe.data.polygons.foreach_set('material_index', np.where(inner, 1, pi).astype(np.int32))
    f.add(robe, 'outfit', np.vstack([W, W])[:len(robe.data.vertices)], 'silk')
    for o, mt, st in extra:                                  # the sash holds the collar's ends just as it holds the robe
        c = bl.coords(o)
        simple(o, mt, belts.hold(c, f.w_body(c, faces(o), st), strap(len(c))))
    wst = lambda o: f.w_rigid(len(o.data.vertices), 'spine_1') * .7 + f.w_rigid(len(o.data.vertices), 'pelvis') * .3
    for o, mt in sashes:
        simple(o, mt, wst(o))
    for q in jewels:
        o, mt = q[:2]
        simple(o, mt, wst(o) if len(q) < 3 else f.w_body(bl.coords(o), faces(o), 4), 'gear', 'metal')
    for (o, path), c_ in zip(ribbons, rib):
        c = bl.coords(o)
        v = np.array([np.argmin(np.linalg.norm(path - q, axis=1)) / 39 for q in c])
        simple(o, 'sash', f.w_chain(np.zeros(len(c)), v, [c_], [0], wst(o)))
    for o in bow:
        simple(o, 'sash', wst(o))
    for o, mt in [(gd, 'gourd'), (stop, 'silver')] + [(q, 'cord') for q in gc]:
        simple(o, mt, 'gourd_1_1', 'gear', 'none')
    for o, mt in wraps:
        simple(o, mt, steps=1, detail='linen')
    for o, k, mt in shoes:
        simple(o, mt, f.w_body(bl.coords(o), faces(o), 6), detail='weave')
    tw = lambda c: f.w_chain(np.zeros(len(c)), np.clip([np.argmin(np.linalg.norm(core - q, axis=1)) / 109 for q in c], 0, 1), [hch], [0], f.w_rigid(len(c), 'head'))
    for o, kind in parts_h:
        c = bl.coords(o)
        simple(o, 'hair', 'head' if kind == 'scalp' else tw(c), 'hair', 'hair')
    for o, t, c0 in rings_h:
        c = bl.coords(o)
        simple(o, 'silver', np.repeat(tw(np.array([c0])), len(c), 0) if t else 'head', 'gear', 'metal')
    simple(pin, 'silver', 'head', 'gear', 'metal')
    for o, p1, path, s in front:
        c = bl.coords(o)
        v = np.clip((path[1][2] - c[:, 2]) / (path[1][2] - path[-1][2]), 0, 1)
        simple(o, 'hair', f.w_chain(np.zeros(len(c)), v, [lk[0 if s > 0 else 1]], [0], f.w_rigid(len(c), 'head')), 'hair', 'hair')
    for o, mt in ears:
        simple(o, mt, 'head', 'gear', 'metal')
    f.meta = dict(tint='#1f5f9c', weapon='water')
    return f
