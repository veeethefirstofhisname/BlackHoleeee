"""THE OUTLAW - a heavyweight street boxer.

Battered leather jacket with cut-off sleeves, stained vest, work denim, engineer boots,
taped fists inside pneumatic ram gauntlets: finned forearm engines that spring-load a knuckle block.
"""
import math

import bmesh
import bpy
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import bl
import garment as G
import hair as H
import kit as K
import mats as M
import rig
from fighter import Fighter
from fighters.ronin import SPOT, mouth_parts
from paths import WORK
from rig import unit, UP, FWD, LEFT
from specs import SPECS

FINISH = dict(
    sizes={'gear': 2048}, default_ratio=.42,
    ratios={'Jacket': .24, 'Jacket under': .34, 'Jeans': .22, 'Vest': .34, 'Boot': .24, 'Boot sole': .5, 'clump': .8, 'outlaw_teeth': 1, 'outlaw_skin': 1, 'outlaw_eye': .7, 'Collar': .4, 'Lapel': .35, 'Tape': .45, 'G ': .55, 'G spring': .5},
    factors={'Jacket': 1.15, 'Jacket under': .4, 'Jeans': .85, 'Vest': .8, 'Patch': 1.5, 'Boot': .9, 'outlaw_teeth': .6, 'outlaw_tongue': .15, 'Tape': .5, 'G ram': 1.25, 'G block': 1.25},
    layers={'Jeans': 'jeans', 'Patch': 'patch', 'Jacket under': 'under'}, sees={'body': ('jeans', 'patch'), 'patch': (), 'under': ()}, nearer={'patch': (.9, ('',))},
    buried=(('outlaw_skin', ('Jacket', 'Vest')),),
)


def emblem():
    """Hand-stitched back patch: a clenched fist breaking out of a film sprocket ring."""
    p = WORK / 'patch.png'
    if p.exists():
        return p
    n = 1024
    im = Image.new('RGB', (n, n), '#1d1412')
    d = ImageDraw.Draw(im)
    c = n / 2
    ring = lambda r, col: d.ellipse([c - r, c - r, c + r, c + r], fill=col)
    ring(500, '#b9a06a'), ring(478, '#2a1512'), ring(400, '#b9a06a'), ring(388, '#8c1f1c'), ring(360, '#2a1512')
    for i in range(20):
        a = 2 * math.pi * i / 20
        x, y = c + 438 * math.cos(a), c + 438 * math.sin(a)
        q = [(-20, -14), (20, -14), (20, 14), (-20, 14)]
        d.polygon([(x + u * -math.sin(a) + v * math.cos(a), y + u * math.cos(a) + v * math.sin(a)) for u, v in q], fill='#d8c79a')
    skin, dark = '#d8c79a', '#1d1412'
    # fist
    for i, (x, h) in enumerate([(-150, 150), (-62, 172), (26, 168), (112, 146)]):
        d.rounded_rectangle([c + x - 38, c - 40 - h, c + x + 44, c + 10], 34, fill=skin, outline=dark, width=12)
    d.rounded_rectangle([c - 196, c - 60, c + 170, c + 150], 60, fill=skin, outline=dark, width=12)
    d.rounded_rectangle([c - 214, c - 40, c + 40, c + 42], 40, fill=skin, outline=dark, width=12)
    d.polygon([(c - 130, c + 140), (c + 120, c + 140), (c + 150, c + 330), (c - 160, c + 330)], fill='#8c1f1c', outline=dark)
    for k in range(4):
        d.line([(c - 150 + k * 4, c + 170 + k * 40), (c + 140 - k * 0, c + 160 + k * 42)], fill='#d8c79a', width=9)
    # radiating cracks
    r = np.random.default_rng(4)
    for i in range(11):
        a = r.uniform(0, 6.28)
        q = [(c + 215 * math.cos(a), c + 215 * math.sin(a))]
        for s in (260, 300, 345):
            q.append((c + s * math.cos(a + r.uniform(-.09, .09)), c + s * math.sin(a + r.uniform(-.09, .09))))
        d.line(q, fill='#b9a06a', width=8)
    # thread texture
    a = np.asarray(im).astype(float)
    yy, xx = np.mgrid[0:n, 0:n]
    th = .82 + .18 * np.sin((xx + yy) * .75) * np.sin((xx - yy) * .11)
    wear = np.asarray(Image.fromarray((r.uniform(0, 255, (64, 64))).astype(np.uint8)).resize((n, n), Image.BICUBIC)) / 255.0
    a = a * th[..., None] * (.62 + .5 * wear[..., None])
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(p)
    return p


def materials():
    def hazard(m, col):
        N = m.N
        s = N.new('ShaderNodeSeparateXYZ', {0: m.uv})
        k = N.math('GREATER_THAN', N.math('FRACT', N.math('MULTIPLY', N.math('ADD', s.outputs[0], s.outputs[1]), 22.0)), .5)
        return N.mix(k, col, (.012, .011, .010, 1))
    patch = M.Mat('Outlaw patch')
    pc = patch.N.tex(emblem(), True, patch.uv).outputs[0]
    patch.bump(patch.N.noise(patch.scaled((260, 260, 1)), 1.0, 3, .6), .4, .0006)
    patch.out(pc, .85, sheen=.2)
    return dict(
        jacket=M.leather('Outlaw jacket leather', 'brown_leather', .42, '#160906', '#5c2417', .46, scuff='#b98a62', wear=.72, coat=.12),
        lining=M.cloth('Outlaw jacket lining', 'poly_wool_herringbone', .2, '#1a1413', '#5a4138', .92, dusty=.1, hem=(.7, 1.2)),
        vest=M.cloth('Outlaw vest', 'cotton_jersey', .16, '#6e6353', '#b5a890', .92, dust='#4a3722', dusty=.8, hem=(1.05, 1.62), strokes=.42, ink='#2a1d13', gain=1.4, rib=.0042, stains=.55),
        denim=M.cloth('Outlaw denim', 'denim_fabric_05', .30, '#0a0d13', '#33404f', .9, dust='#6b5a45', dusty=.62, hem=(.2, .95), strokes=.5, ink='#040508', gain=2.0, faded=.5),
        boot=M.leather('Outlaw boot leather', 'fabric_leather_02', .35, '#0a0807', '#2e241d', .5, scuff='#8c7254', wear=.8, coat=.1),
        strap=M.leather('Outlaw strap leather', 'brown_leather', .3, '#120a06', '#4a2c18', .55, scuff='#a07c55', wear=.7),
        rubber=M.flat('Outlaw rubber', '#15130f', .82, noise=.4, scale=70, bump=.35),
        tape=M.cloth('Outlaw hand tape', 'rough_linen', .16, '#8d8069', '#dccfb6', .92, dust='#6a4630', dusty=.4, hem=(.6, 1.6), strokes=.42, ink='#3a1d12', gain=1.35),
        iron=M.metal('Outlaw cast iron', '#4c4a48', '#191817', .52, .75, rust=.30, brushed=(60, 40)),
        steel=M.metal('Outlaw worn steel', '#a5a6a8', '#55565a', .30, .7, rust=.16),
        chrome=M.metal('Outlaw rod steel', '#d0d2d6', '#8f9298', .14, .4, brushed=(8, 420), grime=.3),
        brass=M.metal('Outlaw brass', '#c39143', '#5a3b14', .32, .7),
        red=M.paint('Outlaw red enamel', '#a3211b', '#c7a877', '#7c7e82', .34, chips=.62, coat=.45),
        hazard=M.paint('Outlaw hazard enamel', '#c98a1c', '#8a7a5e', '#7c7e82', .4, chips=.72, coat=.2, stripe=hazard),
        gauge=M.flat('Outlaw gauge glass', '#e6dcc0', .12, noise=.1, coat=1.0),
        patch=patch.m,
        hair=M.hair('Outlaw hair', '#1c0b05', '#7a3a1a', streak='#a8683a', amount=.25, rough=.44, strands=700),
        tash=M.hair('Outlaw moustache', '#220d05', '#86401c', streak='#b0713f', amount=.3, rough=.55, strands=60, cavity=.12),
        chain=M.metal('Outlaw chain', '#b9b7b2', '#55524c', .28, .5),
    )


def gauntlet(m, f, k):
    """Pneumatic ram gauntlet in forearm space: +Y elbow -> fist, +Z back of the hand, +X thumb side."""
    P, R, S = [], [], []          # housing, ram, spring

    def add(o, mat, where=P):
        o.data.materials.clear()
        o.data.materials.append(m[mat])
        K.uv_box(o)
        o.name = 'G ' + o.name
        where.append(o)
        return o
    L = f.sk[f'lowerarm_{k}']['length']
    y0, y1 = .085, L - .012                       # sleeve span along the forearm
    r = .076
    c = (y0 + y1) / 2
    # inner sleeve and finned engine barrel
    add(K.xform(K.lathe('sleeve', [(r - .012, y0 - .02), (r - .004, y0 - .024), (r, y0 - .018), (r, y1 + .004), (r - .012, y1 + .004)], 28, cap=False), (0, 0, 0)), 'iron')
    fins = [(r, y0 + .012)]
    n = 9
    for i in range(n):
        a = y0 + .016 + i * .0165
        w = .0215 if 0 < i < n - 1 else .016
        fins += [(r + .003, a), (r + w - .0015, a + .0012), (r + w, a + .003), (r + w - .0015, a + .0048), (r + .003, a + .0062)]
    fins += [(r, y0 + .016 + n * .0165)]
    add(K.lathe('fins', fins, 36, cap=False), 'iron')
    # enamel cowls clamp the barrel top and bottom
    for s in (1, -1):
        prof = []
        for y in np.linspace(y0 - .006, y1 + .012, 9):
            t = (y - y0) / (y1 - y0)
            prof.append((.1045 + .010 * math.sin(math.pi * min(max(t, 0), 1)) + .012 * max(0, t - .75) * 4 * .5, y))
        o = K.lathe('cowl', prof, 15, arc=118, cap=False)
        a = math.radians(31 if s > 0 else 211)
        o.data.transform(bl.Matrix.Rotation(-a, 4, 'Y'))
        if np.mean([p.normal.dot((p.center[0], 0, p.center[2])) for p in o.data.polygons]) < 0:
            o.data.flip_normals()
        add(G.shell(o, .008, .0028, 1), 'red')
        for yy in (y0 + .012, y1 - .012):
            for q in (-46, 46):
                b = math.radians(90 * s + q)
                d = np.array([math.cos(b), 0, math.sin(b)])
                add(K.xform(K.bolt('bolt', .0072, .008), d * .1135 + [0, yy, 0], d, [0, 1, 0]), 'steel')
        # raised rib along the cowl
        rib = K.box('rib', (.026, y1 - y0 - .03, .012), .004, 2, taper=(.7, .7))
        add(K.xform(rib, (0, c, s * .1175)), 'steel' if s < 0 else 'hazard')
    # clamp rings
    for y, w, rr in ((y0 - .012, .016, .092), (y1 + .010, .020, .101)):
        add(K.lathe('ring', [(r, y - w / 2), (rr - .002, y - w / 2), (rr, y - w / 2 + .002), (rr, y + w / 2 - .002), (rr - .002, y + w / 2), (r, y + w / 2)], 36, cap=False), 'steel')
    # pressure gauge on the thumb side, exhaust stubs on the outside
    side = 1 if k == 'l' else -1
    g = np.array([side * .100, y0 + .055, .028])
    gd = unit([side * 1, 0, .35])
    add(K.xform(K.cyl('gauge body', .026, .022, .003, 24), g + gd * .008, gd, [0, 1, 0]), 'brass')
    add(K.xform(K.cyl('gauge face', .0215, .004, .001, 24), g + gd * .0195, gd, [0, 1, 0]), 'gauge')
    add(K.xform(K.box('needle', (.0016, .0016, .015), .0003, 1), g + gd * .0222 + [0, .004, .003], gd, [0, 1, .4]), 'red')
    for i in range(3):
        y = y0 + .040 + i * .036
        p0 = np.array([-side * .088, y, -.02 + i * .006])
        pts = [p0, p0 + [-side * .030, -.004, .004], p0 + [-side * .044, -.030, .010], p0 + [-side * .046, -.072 - i * .012, .013]]
        t = K.hose(f'exhaust {i}', pts, .0088, 10, n=16)
        add(t, 'brass' if i == 1 else 'steel')
        add(K.xform(K.lathe('lip', [(.0065, -.008), (.0112, -.008), (.0118, 0), (.0112, .008), (.0065, .008)], 14, cap=False), pts[-1], pts[-1] - pts[-2], [0, 0, 1]), 'iron')
    # hose loop to the elbow collar
    add(K.hose('air hose', [[side * .05, y1 - .02, .098], [side * .085, y1 - .07, .125], [side * .070, y0 + .02, .130], [side * .035, y0 - .025, .092]], .0085, 9, rib=.18, n=26), 'rubber')
    # straps at the elbow end
    for q in range(2):
        a = np.linspace(0, 2 * np.pi, 40, endpoint=False)
        rr = .070 - q * .001
        path = np.stack([np.cos(a) * rr, np.full(40, y0 - .040 - q * .030 + 0), np.sin(a) * rr], 1)
        add(G.band('strap', path, np.stack([np.cos(a), 0 * a, np.sin(a)], 1), .021, .005, closed=True), 'strap')
        add(K.xform(K.box('buckle', (.030, .028, .006), .0022, 2), (0, y0 - .040 - q * .030, rr + .008)), 'steel')
    # guide rods with coil springs, one each side of the fist
    ram0 = L + .118
    for s in (1, -1):
        x = s * .072
        add(K.xform(K.lathe('gland', [(.0, 0), (.017, 0), (.019, .004), (.019, .026), (.015, .032), (0, .032)], 18), (x, y1 - .012, 0), [0, 1, 0]), 'brass')
        add(K.xform(K.cyl('rod', .0082, ram0 - y1 + .14, .001, 14), (x, (ram0 + y1) / 2 - .06, 0)), 'chrome', R)
        t = np.linspace(0, 1, 120)
        turns = 6.5
        ys = y1 + .024 + (ram0 - .044 - y1 - .024) * t
        coil = np.stack([x + .0165 * np.cos(2 * np.pi * turns * t), ys, .0165 * np.sin(2 * np.pi * turns * t)], 1)
        add(G.tube('spring', coil, .0032, 7), 'steel', S)
    # knuckle block
    W, D = .104, .072
    prof = [(-W, -.052), (-W * .93, -.068), (W * .93, -.068), (W, -.052), (W, .050), (W * .90, .066), (-W * .90, .066), (-W, .050)]
    blk = K.extrude('block', prof, D, .007, 3)
    add(K.xform(blk, (0, ram0, 0), [0, 0, 1], [0, 1, 0]), 'red', R)
    add(K.xform(K.extrude('backplate', [(x * 1.05, z * 1.06) for x, z in prof], .014, .003, 2), (0, ram0 - D / 2 - .004, 0), [0, 0, 1], [0, 1, 0]), 'steel', R)
    face = K.extrude('faceplate', [(x * .93, z * .93) for x, z in prof], .012, .004, 2)
    add(K.xform(face, (0, ram0 + D / 2 + .004, 0), [0, 0, 1], [0, 1, 0]), 'steel', R)
    for i in range(4):
        x = (-1.5 + i) * .047
        kn = K.lathe('knuckle', [(0, 0), (.0215, 0), (.0225, .003), (.0215, .014), (.017, .024), (.009, .030), (0, .0315)], 20)
        add(K.xform(kn, (x, ram0 + D / 2 + .008, .016), [0, 1, 0]), 'steel', R)
        add(K.xform(K.cyl('collar', .0255, .008, .0018, 20), (x, ram0 + D / 2 + .010, .016), [0, 1, 0]), 'brass', R)
    add(K.xform(K.box('lower bar', (.165, .018, .022), .005, 2), (0, ram0 + D / 2 + .010, -.038)), 'hazard', R)
    for sx in (1, -1):
        for sz in (-.040, .040):
            add(K.xform(K.bolt('hb', .0085, .009), (sx * (W + .001), ram0, sz), [sx, 0, 0], [0, 0, 1]), 'steel', R)
        add(K.xform(K.box('cheek', (.010, .050, .070), .003, 2), (sx * (W + .003), ram0 - .004, 0)), 'iron', R)
    # grip bar the taped hand holds, hung from the block
    add(K.xform(K.cyl('grip', .0125, .118, .002, 14), (0, L + .072, -.012), [1, 0, 0], [0, 0, 1]), 'rubber', R)
    for sx in (1, -1):
        add(K.xform(K.box('grip arm', (.008, .060, .020), .002, 2), (sx * .060, L + .082, -.010)), 'iron', R)
    return P, R, S


def build(preview=False):
    f = Fighter('outlaw', SPECS['outlaw'])
    J, co, lift = f.h.joint, f.co, f.lift
    j = lambda n: f.sk[n]['head']
    waist = np.array([0, j('spine_1')[1], j('spine_1')[2] + .005])
    m = materials()
    faces = lambda o: [tuple(p.vertices) for p in o.data.polygons]

    # ---- vest -----------------------------------------------------------
    nk, shl, shr, el, er = J('neck'), j('upperarm_l'), j('upperarm_r'), j('lowerarm_l'), j('lowerarm_r')
    vest = G.tights(f.h, 'Vest', .005, lambda c: c[2] > waist[2] - .10 and abs(c[0]) < .28 and c[2] < nk[2] + .02)
    G.clean(vest)
    G.subdivide(vest, 1)
    top_f, top_b, xo = shl[2] - .055, shl[2] + .012, shl[0] - .050
    # armholes: follow the shoulder line, dip under the arm
    arm = lambda c: abs(c[0]) > np.interp(c[2], [shl[2] - .15, shl[2] - .10, shl[2] - .03, shl[2] + .06], [.30, xo + .022, xo - .018, xo - .030])
    pl = []
    for s in (1, -1):
        for z0, z1, x0, x1 in ((shl[2] - .15, shl[2] - .10, xo + .075, xo + .022), (shl[2] - .10, shl[2] - .03, xo + .022, xo - .018), (shl[2] - .03, shl[2] + .06, xo - .018, xo - .030)):
            pl.append(((s * x0, 0, z0), np.cross([s * (x1 - x0), 0, z1 - z0], [0, 1, 0])))
    G.trim(vest, pl, arm)
    # scoop neck, deep in front and shallow behind
    def scoop(c):
        z = top_f if c[1] < .0 else top_b
        w = np.interp(c[2] - z, [0, .018, .05, .12], [.0, .040, .062, .080])
        return c[2] > z and abs(c[0]) < w
    pl = [((0, 0, top_f), (0, 0, 1)), ((0, 0, top_b), (0, 0, 1))]
    for s in (1, -1):
        for z in (top_f, top_b):
            for d0, d1, x0, x1 in ((0, .018, .012, .040), (.018, .05, .040, .062), (.05, .12, .062, .080)):
                pl.append(((s * x0, 0, z + d0), np.cross([s * (x1 - x0), 0, d1 - d0], [0, 1, 0])))
    G.trim(vest, pl, scoop)
    G.cut(vest, (0, 0, waist[2] - .05), (0, 0, 1), 'pos')
    G.cut(vest, (0, waist[1] + .02, 0), (0, 1, 0), None, seam=True, region=lambda c: abs(c[0]) > .1)
    G.unwrap(vest)
    G.relax(vest, 3, .4)

    # ---- jeans ----------------------------------------------------------
    jeans = G.tights(f.h, 'Jeans', .008, lambda c: abs(c[0]) < .44 and c[2] < waist[2] + .06 and c[2] > .13 and not (abs(c[0]) > .27 and c[2] > .8))
    G.cut(jeans, (0, 0, waist[2] + .012), (0, 0, 1), 'neg')
    G.cut(jeans, (0, 0, .265), (0, 0, 1), 'pos')
    G.cut(jeans, (0, j('thigh_l')[1] + .01, 0), (0, 1, 0), None, seam=True, region=lambda c: abs(c[0]) > .07)
    G.cut(jeans, (0, j('calf_l')[1] + .02, 0), (0, 1, 0), None, seam=True, region=lambda c: abs(c[0]) < .20 and c[2] < .88)
    G.unwrap(jeans)
    G.subdivide(jeans, 2)
    c = bl.coords(jeans)
    out = c.copy()
    for i, v in enumerate(c):
        s, k = (1, 'l') if v[0] > 0 else (-1, 'r')
        a, kn, b = j(f'thigh_{k}'), j(f'calf_{k}'), j(f'foot_{k}')
        if v[2] < a[2]:
            t = (a[2] - v[2]) / (a[2] - b[2])
            ax = a + (kn - a) * ((a[2] - v[2]) / (a[2] - kn[2])) if v[2] > kn[2] else kn + (b - kn) * ((kn[2] - v[2]) / (kn[2] - b[2]))
            g = 1 + .24 * np.clip(t * 1.6, 0, 1) - .10 * np.clip((t - .62) / .1, 0, 1)
            q = ax[:2] + (v[:2] - ax[:2]) * g
            q[0] = s * max(s * q[0], .006)
            out[i, :2] = q
    bl.set_coords(jeans, out)

    # ---- jacket ---------------------------------------------------------
    armL, armR = unit(el - shl), unit(er - shr)
    jk = G.tights(f.h, 'Jacket', .020, lambda c: c[2] > waist[2] - .12 and c[2] < nk[2] + .035)
    for s, a, sh, e in ((1, armL, shl, el), (-1, armR, shr, er)):
        G.cut(jk, sh + a * .215, a, 'neg', region=lambda c, s=s: c[0] * s > .2)
        G.cut(jk, sh, unit(np.cross(a, [0, -.1 * s, 1.])), None, seam=True, region=lambda c, s=s, sh=sh, a=a: c[0] * s > abs(sh[0]) - .03 and np.dot(c - sh, unit(np.cross(np.cross(a, [0, 1, 0]), a))) * (1 if np.cross(np.cross(a, [0, 1, 0]), a)[2] > 0 else -1) < 0)
        # open front, wider toward the hem
        top, bot = np.array([s * .052, 0, nk[2]]), np.array([s * .098, 0, waist[2] - .04])
        nrm = np.cross(bot - top, [0, 1, 0])
        nrm = unit(nrm) * (1 if nrm[0] * s < 0 else -1)
        G.cut(jk, top, nrm, 'neg', region=lambda c, s=s: c[1] < -.005 and c[0] * s > -.06 and abs(c[0]) < .3 and c[0] * s < .3)
    G.cut(jk, (0, 0, waist[2] - .055), (0, 0, 1), 'pos')
    G.cut(jk, (0, .0, nk[2] + .004), unit([0, -.12, 1.0]), 'neg', region=lambda c: abs(c[0]) < .2 and c[2] > nk[2] - .1)
    G.cut(jk, (0, shl[1] + .015, 0), (0, 1, 0), None, seam=True, region=lambda c: c[2] < shl[2] - .08 and abs(c[0]) < .3)
    G.unwrap(jk)
    G.subdivide(jk, 2)
    c = bl.coords(jk)
    out = c.copy()
    for i, v in enumerate(c):
        for s, a, sh in ((1, armL, shl), (-1, armR, shr)):
            t = np.dot(v - sh, a)
            if v[0] * s > abs(sh[0]) - .02 and t > .02:
                ax = sh + a * t
                out[i] = ax + (v - ax) * (1 + .16 * np.clip(t / .2, 0, 1))
        if v[2] < shl[2] - .12 and abs(v[0]) < .27:
            out[i] = v + unit([v[0], v[1] - waist[1], 0]) * .012
    bl.set_coords(jk, out)

    body_c = G.collider(co, f.F, inflate=.007)
    G.simulate(jeans, 44, pin=lambda v: 1.0 if v[2] > waist[2] - .015 else 0.0, shrink=-.065, mass=.5, tension=26, bend=2.2, quality=6, distance=.004, gravity=.9)
    cuffpin = lambda v: 1.0 if (v[2] < waist[2] - .035 and abs(v[0]) < .3) or any(np.dot(v - sh, a) > .20 and v[0] * s > .2 for s, a, sh in ((1, armL, shl), (-1, armR, shr))) else 0.0
    G.simulate(jk, 40, pin=cuffpin, shrink=-.05, mass=.7, tension=30, bend=5.0, quality=7, distance=.006, gravity=.7)
    bpy.data.objects.remove(body_c)
    G.heal(jk), G.heal(jeans)
    G.unpoke(vest, f.surf, .0045)
    G.unpoke(jeans, f.surf, .006)
    G.unpoke(jk, f.surf, .012)
    G.relax(jk, 2, .35), G.relax(jeans, 1, .3)
    # leather bridges the hollows round spine and shoulder blades in one broad curve instead of printing every muscle through
    c = bl.coords(jk)
    ramp = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1)
    back = ramp(c[:, 1], shl[1] - .01, shl[1] + .05) * ramp(-np.abs(c[:, 0]), -.21, -.15) * ramp(c[:, 2], shl[2] - .30, shl[2] - .20) * ramp(-c[:, 2], -(nk[2] - .035), -(nk[2] - .085))
    G.relax(jk, 220, .5, back)
    G.unpoke(jk, f.surf, .017)
    G.relax(jk, 12, .5, back)
    js = rig.Surface(bl.coords(jk), faces(jk))

    def border(o, ok):
        bm = bl.bm_edit(o)
        E = {}
        for e in bm.edges:
            if e.is_boundary and ok(np.array(e.verts[0].co)) and ok(np.array(e.verts[1].co)):
                a, b = e.verts[0].index, e.verts[1].index
                E.setdefault(a, []).append(b), E.setdefault(b, []).append(a)
        bm.verts.ensure_lookup_table()
        P = {i: np.array(bm.verts[i].co) for i in E}
        bm.free()
        chains, seen = [], set()
        for st in sorted(E, key=lambda q: len(E[q])):
            if st in seen:
                continue
            path = [st]
            seen.add(st)
            while True:
                n = [q for q in E[path[-1]] if q not in seen]
                if not n:
                    break
                path.append(n[0]), seen.add(n[0])
            chains.append(np.array([P[i] for i in path]))
        return max(chains, key=len)
    extra = []
    # popped collar
    nb = border(jk, lambda v: v[2] > nk[2] - .055 and abs(v[0]) < .16)
    nb = G.catmull(nb[::5], 60)
    if nb[0, 0] < nb[-1, 0]:
        nb = nb[::-1]
    for _ in range(6):
        nb[1:-1] = (nb[:-2] + 2 * nb[1:-1] + nb[2:]) / 4
    ctr = np.array([0, nk[1] + .01, 0])
    P = np.zeros((60, 9, 3))
    for i, p in enumerate(nb):
        o = unit((p - ctr) * [1, 1, 0])
        t = i / 59
        h = .072 * (1 - .35 * abs(2 * t - 1) ** 3)
        for q, v in enumerate(np.linspace(0, 1, 9)):
            P[i, q] = p + o * (-.006 * math.sin(v * math.pi) + .034 * v ** 2.2) + UP * h * (v - .25 * v ** 3)
    col = G.grid('Collar', P)
    G.shell(col, .0065, .002, 1, even=False)
    extra.append((col, 'jacket'))
    # lapels fold back from the opening
    zips = []
    for s in (1, -1):
        e = border(jk, lambda v, s=s: v[1] < -.02 and abs(v[0]) < .16 and v[0] * s > 0 and waist[2] - .05 < v[2] < nk[2] - .015)
        e = G.catmull(e[::6], 50)
        if e[0, 2] < e[-1, 2]:
            e = e[::-1]
        for _ in range(8):
            e[1:-1] = (e[:-2] + 2 * e[1:-1] + e[2:]) / 4
        P = np.zeros((30, 7, 3))
        for i in range(30):
            t = i / 29
            p = e[int(t * 27)]
            w = .078 * math.sin(math.pi * min(1, .28 + t * .72)) ** .8 * (1 - t ** 3 * .85)
            for q, v in enumerate(np.linspace(0, 1, 7)):
                x = p + np.array([s * w * v, 0, .018 * v * (1 - t)])
                hit = js.tree.ray_cast((x[0], -.6, x[2]), (0, 1, 0), 1.0)
                y = hit[0][1] if hit[0] else p[1]
                P[i, q] = [x[0], min(y, p[1] + .05) - .0075 - .006 * math.sin(v * math.pi), x[2]]
        lap = G.grid('Lapel', P)
        if np.mean([p.normal[1] for p in lap.data.polygons]) > 0:
            lap.data.flip_normals()
        G.shell(lap, .005, .0018, 1, even=False)
        extra.append((lap, 'jacket'))
        extra.append((K.xform(K.bolt('Snap', .006, .005, hexed=False), P[24, 5] + [0, -.006, 0], [0, -1, 0], [0, 0, 1]), 'brass'))
        z = e[2:] + [0, -.004, 0]
        teeth = G.band('Zip', z, np.tile([0, -1., 0], (len(z), 1)), .009, .003, segs=1)
        zips.append(teeth)
        extra.append((teeth, 'steel'))
    # waistband, cuffs, epaulettes
    pts, nn = [], []
    hb = border(jk, lambda v: v[2] < waist[2] - .03 and abs(v[0]) < .3)
    hb = G.catmull(hb[::6], 90)
    for _ in range(6):
        hb[1:-1] = (hb[:-2] + 2 * hb[1:-1] + hb[2:]) / 4
    hn = np.array([unit((p - waist) * [1, 1, 0]) for p in hb])
    extra.append((G.band('Waistband', hb + UP * .016 - hn * .001, hn, .046, .0075, segs=4, bulge=.0015), 'jacket'))
    for s, a, sh in ((1, armL, shl), (-1, armR, shr)):
        arm_s = f.limb['arm_l' if s > 0 else 'arm_r']
        for q, (d, w, off) in enumerate([(.205, .030, .030), (.186, .024, .034)]):
            Pp, Nn = G.around(js, sh, a, FWD, d - .006, 40, .003)
            r = np.linalg.norm(Pp - (sh + a * (d - .006)), axis=1)
            Pp = sh + a * d + Nn * (np.median(r) * .55 + r[:, None] * .45 + .002 * q)
            for _ in range(4):
                Pp = (np.roll(Pp, 1, 0) + 2 * Pp + np.roll(Pp, -1, 0)) / 4
            extra.append((G.band('Cuff', Pp, Nn, w, .007, closed=True, bulge=.004, segs=4), 'jacket'))
        # shoulder strap with studs
        e0, e1 = sh + [s * .012, 0, .0], np.array([s * .085, nk[1] + .01, 0])
        line = []
        for t in np.linspace(0, 1, 16):
            x = e0 * (1 - t) + e1 * t
            hit = js.tree.ray_cast((x[0], x[1], nk[2] + .3), (0, 0, -1), .6)
            if hit[0]:
                line.append(np.array(hit[0]) + [0, 0, .003])
        line = np.array(line)
        extra.append((G.band('Epaulette', line, np.tile([s * .3, 0, 1.], (len(line), 1)), .042, .005, bulge=.001), 'jacket'))
        for t in (2, -3):
            extra.append((K.xform(K.bolt('Stud', .0075, .008, hexed=False), line[t] + [0, 0, .006], [s * .25, 0, 1], [0, 1, 0]), 'steel'))
    # back patch follows the leather
    pc = np.array([0, 0, shl[2] - .165])
    R, nr, na = .118, 12, 40
    P = np.zeros((nr, na, 3))
    uvs = []
    for a in range(nr):
        for b in range(na):
            rr, th = R * a / (nr - 1), 2 * np.pi * b / na
            x, z = pc[0] + rr * math.cos(th), pc[2] + rr * math.sin(th)
            hit = js.tree.ray_cast((x, .8, z), (0, -1, 0), 1.2)
            P[a, b] = [x, (hit[0][1] if hit[0] else .15) + .0022, z]
            uvs.append((.5 - .5 * (rr / R) * math.cos(th), .5 + .5 * (rr / R) * math.sin(th)))
    lie = P[:, :, 1].copy()
    for _ in range(10):
        P[1:-1, :, 1] = np.maximum((P[1:-1, :, 1] * 2 + P[2:, :, 1] + P[:-2, :, 1]) / 4, lie[1:-1])      # smooth, but never into the leather
    F = [(a * na + b, a * na + (b + 1) % na, (a + 1) * na + (b + 1) % na, (a + 1) * na + b) for a in range(nr - 1) for b in range(na)]
    patch = bl.mesh('Patch', P.reshape(-1, 3), F, np.array(uvs), F)
    if np.mean([p.normal[1] for p in patch.data.polygons]) < 0:
        patch.data.flip_normals()
    rim = G.tube('Patch rim', P[-1], .0028, 6, closed=True)
    extra += [(patch, 'patch'), (rim, 'strap')]

    # ---- belt, chain ----------------------------------------------------
    Pp, Nn = G.around(f.torso, waist + [0, 0, -.004], UP, FWD, -.018, 80, .016, taut=True)
    Pp = (np.roll(Pp, 1, 0) + 2 * Pp + np.roll(Pp, -1, 0)) / 4
    belt = G.band('Belt', Pp, Nn, .044, .006, closed=True, bulge=.0012)
    fr = Pp[np.argmin(np.abs(Pp[:, 0]) + Pp[:, 1])]
    bk = K.extrude('Buckle', [(x * .040, z * .031) for x, z in [(-1, -.7), (-.8, -1), (.8, -1), (1, -.7), (1, .7), (.8, 1), (-.8, 1), (-1, .7)]], .009, .003, 2)
    K.xform(bk, fr + [0, -.012, 0], [0, 0, 1], [0, -1, 0])
    bk2 = K.xform(K.lathe('Buckle boss', [(0, 0), (.021, 0), (.0225, .003), (.019, .006), (.016, .0045), (.012, .007), (0, .008)], 24), fr + [0, -.016, 0], [0, -1, 0])
    loops = []
    for a in (-60, -28, 28, 60, 120, 180, 240):
        i = int(a % 360 / 360 * 80)
        loops.append(G.band('Loop', np.stack([Pp[i] + Nn[i] * .003 + UP * z for z in np.linspace(-.034, .032, 5)]), np.tile(Nn[i], (5, 1)), .015, .007))
    ch = []
    for t in np.linspace(0, 1, 46, endpoint=False):
        a = 2 * np.pi * t
        d = np.array([math.sin(a), -math.cos(a), 0])
        c0 = np.array([0, nk[1] + .015, nk[2] - .085 * max(0, math.cos(a)) ** 1.5 + .004])
        r = f.trunk.ray(c0, d, last=True) or .1
        ch.append(c0 + d * (min(r, .19) + .0065))
    ch = np.array(ch)
    chain = G.tube('Chain', G.catmull(ch, 184, True), np.where(np.arange(184) % 4 < 2, .0036, .0018), 6, closed=True)
    tg = ch[0]
    tag = K.extrude('Tag', [(x * .0125, z * .021) for x, z in [(-.6, -1), (.6, -1), (1, -.7), (1, .7), (.6, 1), (-.6, 1), (-1, .7), (-1, -.7)]], .0022, .0006, 1)
    K.xform(tag, tg + [.0, -.004, -.024], [.12, -.1, 1], [0, -1, 0])

    # ---- knee pads, boots ----------------------------------------------
    jsurf = rig.Surface(bl.coords(jeans), faces(jeans))
    pads, boots = [], []
    for s, k in ((1, 'l'), (-1, 'r')):
        a, kn, an = j(f'thigh_{k}'), j(f'calf_{k}'), j(f'foot_{k}')
        jc_ = bl.coords(jeans)
        one = rig.Surface(jc_, [q for q in faces(jeans) if jc_[list(q), 0].mean() * s > 0])
        pads.append((G.plate(f'Kneepad {k}', one, kn + UP * .10, kn - UP * .10, FWD, [(.08, -56), (.92, -50), (.92, 50), (.08, 56)], offset=.012, bulge=.016, res=(16, 14), thick=.008, bevel=.003, last=True), k))
        for z in (.055, -.05):
            Pp, Nn = G.around(one, kn, UP, FWD, z, 40, .002)
            Pp = (np.roll(Pp, 1, 0) + 2 * Pp + np.roll(Pp, -1, 0)) / 4
            pads.append((G.band('Knee strap', Pp, Nn, .020, .004, closed=True), k))
        bt = G.tights(f.h, f'Boot {k}', .014, lambda c, s=s: c[0] * s > 0 and c[2] < .42)
        G.cut(bt, (0, 0, .350), (0, 0, 1), 'neg')
        G.cut(bt, (0, j(f'foot_{k}')[1] + .030, 0), (0, 1, 0), None, seam=True, region=lambda c: c[2] > .02)
        G.unwrap(bt)
        G.subdivide(bt, 2)
        c = bl.coords(bt)
        toe = j(f'ball_{k}')
        d = np.clip((toe[1] + .02 - c[:, 1]) / .08, 0, 1)
        c[:, 2] += d * np.clip((c[:, 2] - lift) / .03, 0, 1) * .010
        shaft = np.clip((c[:, 2] - .15) / .1, 0, 1)
        cx = np.array([an[0], an[1] + .012])
        crease = .0045 * np.sin(c[:, 2] * 120 + 2.2 * np.cos(np.arctan2(c[:, 0] - cx[0], c[:, 1] - cx[1]) * 2)) * np.clip(1 - np.abs(c[:, 2] - .155) / .06, 0, 1)
        dirv = c[:, :2] - cx
        c[:, :2] = cx + dirv * (1 + .30 * shaft + .05)[:, None] + dirv / np.maximum(np.linalg.norm(dirv, axis=1, keepdims=True), 1e-6) * crease[:, None] * (c[:, 2:3] > .10)
        c[:, 2] = np.maximum(c[:, 2], lift - .003)
        bl.set_coords(bt, c)
        boots.append((bt, k, 'boot'))
        bs = rig.Surface(c, faces(bt))
        Pp, Nn = G.around(bs, np.array([an[0], an[1] + .012, .338]), UP, FWD, 0, 40, .001)
        boots.append((G.band(f'Boot top {k}', Pp, Nn, .034, .008, closed=True, bulge=.004), k, 'boot'))
        # sole outline from the boot itself
        a0, b0 = an, toe
        fd = unit((b0 - a0) * [1, 1, 0])
        sd = np.array([-fd[1], fd[0], 0])
        F = c[c[:, 2] < lift + .045]
        u, w = (F - a0) @ fd, (F - a0) @ sd
        us = np.linspace(u.min() - .007, u.max() + .007, 30)
        hi = np.array([w[np.abs(u - x) < .02].max() if (np.abs(u - x) < .02).any() else 0 for x in us]) + .007
        lo = np.array([w[np.abs(u - x) < .02].min() if (np.abs(u - x) < .02).any() else 0 for x in us]) - .007
        for q in (hi, lo):
            q[0] = q[2] * .45; q[-1] = q[-3] * .55; q[1] = q[3] * .85; q[-2] = q[-4] * .86
            q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
        ring = [a0 * [1, 1, 0] + fd * x + sd * h for x, h in zip(us, hi)] + [a0 * [1, 1, 0] + fd * x + sd * l for x, l in zip(us[::-1], lo[::-1])]
        ring = np.array(ring)
        n = len(ring)
        cen = ring.mean(0)
        rows = [(.0, .985), (.004, 1.0), (.0135, 1.0), (.0150, .965), (.0165, .965), (.0180, 1.0), (lift + .004, 1.0), (lift + .009, .975), (lift + .010, .93)]
        rows3 = []
        for z, q in rows:
            rr = cen + (ring - cen) * q
            zz = np.full(n, z)
            if z < .012:                                   # raised arch between heel and tread
                uu = (ring - a0) @ fd
                arch = np.exp(-((uu - .055) / .030) ** 4)
                zz = z + arch * .015
            rows3.append(np.column_stack([rr[:, :2], zz]))
        sole = G.grid(f'Boot sole {k}', np.array(rows3), closed_v=True)
        bm = bl.bm_edit(sole)
        bm.verts.ensure_lookup_table()
        bm.faces.new([bm.verts[q] for q in range(n)])
        bl.bm_done(bm, sole)
        G.fix_normals(sole)
        boots.append((sole, k, 'rubber'))
        cap = G.plate(f'Toe cap {k}', bs, toe + fd * .045 + [0, 0, lift + .004], toe + fd * -.030 + [0, 0, lift + .030], UP, [(-.35, -98), (.88, -78), (.88, 78), (-.35, 98)], offset=.003, bulge=.004, res=(14, 18), thick=.005, bevel=.002, last=True)
        boots.append((cap, k, 'steel'))
        for z, tilt in ((.120, .30), (.285, 0.0)):
            ax = unit([0, -tilt, 1.0])
            Pp, Nn = G.around(bs, np.array([an[0], an[1] + (.0 if tilt else .012), z]), ax, FWD, 0, 44, .002)
            Pp = (np.roll(Pp, 1, 0) + 2 * Pp + np.roll(Pp, -1, 0)) / 4
            boots.append((G.band('Boot strap', Pp, Nn, .024, .0045, closed=True), k, 'strap'))
            i = int(44 * (.25 if s > 0 else .75)) - 2 * s
            boots.append((K.xform(K.box('Boot buckle', (.030, .033, .006), .002, 2), Pp[i] + Nn[i] * .008, ax, Nn[i]), k, 'steel'))

    # ---- hand tape ------------------------------------------------------
    tapes = []
    for k in 'lr':
        w, e, mid = j(f'hand_{k}'), j(f'lowerarm_{k}'), j(f'middle_1_{k}')
        tapes.append(G.wrap(f'Tape wrist {k}', f.limb['arm_' + k], e + (w - e) * .24, w + (w - e) * .02, 9, .036, .0012, .0018, 3 if k == 'l' else 5, steps=26, cross=.004))
        tapes.append(G.wrap(f'Tape palm {k}', f.limb['hand_' + k], w + (mid - w) * .22, mid - (mid - w) * .06, 4.2, .026, .0012, .0018, 13 if k == 'l' else 15, steps=26, ref=f.sk[f'hand_{k}']['rot'][:, 2], cross=.003))
        for n in ('index', 'middle', 'ring', 'pinky'):
            a, b = j(f'{n}_1_{k}'), j(f'{n}_2_{k}')
            sf = f.region(f'{n}_1_{k}', f'{n}_2_{k}')
            tapes.append(G.wrap(f'Tape {n} {k}', sf, a + (b - a) * .30, b - (b - a) * .02, 2.4, .013, .0007, .0011, 7, steps=14, ref=f.sk[f'{n}_1_{k}']['rot'][:, 2]))

    # ---- hair -----------------------------------------------------------
    hc = np.array([0, J('head')[1] + .004, J('head-2')[2] - .098])
    hairline = [(0, 39), (18, 42), (34, 35), (50, 18), (64, 1), (78, -8), (92, -10), (110, -26), (140, -36), (180, -42)]
    sc = H.Scalp(f.headsurf, hc, hairline)
    roots = sc.roots(330, 3)
    rng = np.random.default_rng(6)
    tufts = []
    for i, d in enumerate(roots):
        ph, el_ = H.angles(d)
        side = abs(ph) > 34 and el_ < 42 - 6 * (abs(ph) > 120)
        if side:
            continue
        back = H.sph(180 + ph * .10 + rng.normal(0, 5), 24)
        L = (.030 if side else .082) * rng.uniform(.8, 1.2)
        w = math.acos(np.clip(np.dot(unit(d), unit(back)), -1, 1))
        span = min(.9, L / .105 / max(w, .2))
        lift0 = .0025 if side else .012 + .010 * max(0, math.cos(math.radians(ph))) * (el_ < 70)
        path = [sc.point(d, -.004)]
        for t in (.22, .5, .78, 1.0):
            path.append(sc.point(H.slerp(d, back, t * span), (.0008 if side else .003) + lift0 * math.sin(math.pi * min(1, t * .85 + .10)) + rng.uniform(0, .0025)))
        up = d
        tufts.append(H.clump(f'clump{i}', path, .0080 * rng.uniform(.75, 1.2) * (.85 if side else 1), .22 if side else .36, i, 6, tip=.12, up=up, n=8))
    # clipped sides: dense short strands that fade toward the ear
    sides = sc.roots(3600, 9, -3)
    ph, el_ = H.angles(sides)
    keep = (np.abs(ph) > 24) & (el_ < 52) & (rng.uniform(0, 1, len(ph)) < np.clip((el_ - sc.line(ph) + 4) / 30, .15, 1))
    fp = np.array([sc.point(d) for d in sides[keep]])
    _, fn, _, _ = f.surf.nearest(fp)
    bk_ = np.array([H.sph(180 + a * .1, 10) for a in ph[keep]])
    fade, froot = H.tufts('Fade', fp, fn, bk_ * .8 + [0, 0, -.35], np.interp(el_[keep] - sc.line(ph[keep]), [0, 45], [.006, .018]), .0010, 31, lift=.24, curl=.13, jitter=.16)
    fat = f.attach(fp)
    # horseshoe moustache and brows
    mouth = (co[SPOT['lip_up']] + co[SPOT['lip_lo']]) / 2
    chin = co[SPOT['chin']]
    pts, flow, ln = [], [], []
    for s in (1, -1):
        for q in range(900):
            t = rng.uniform(0, 1) ** .9
            if t < .5:
                u = t / .5
                p = mouth + [s * (.003 + .027 * u), 0, .0165 - .0055 * u ** 2 + rng.normal(0, .0024)]
                fl = [s * 1.0, 0, -.55 - .7 * u]
            else:
                u = (t - .5) / .5
                if rng.uniform() < u * .5:
                    continue
                p = mouth + [s * (.0302 + .002 * u + rng.normal(0, .0030 * (1 - .45 * u))), 0, .008 - .043 * u]
                fl = [s * (.10 - .25 * u), 0, -1]
            hit = f.headsurf.tree.ray_cast((p[0], p[1] - .1, p[2]), (0, 1, 0), .2)
            if hit[0]:
                pts.append(np.array(hit[0])), flow.append(np.array(fl, float)), ln.append(.0115 if t < .5 else .0125)
    pts, flow = np.array(pts), np.array(flow)
    _, nn, _, _ = f.surf.nearest(pts)
    tash, troot = H.tufts('Moustache', pts, nn, flow, np.array(ln), .00048, 9, lift=.45, curl=.42, jitter=.12)
    tat = f.attach(pts)
    bp, bf = [], []
    for s in (1, -1):
        e = J('l-eye' if s > 0 else 'r-eye')
        P = G.catmull([e + [-s * .0145, 0, .0085], e + [s * .008, 0, .0118], e + [s * .030, 0, .0070]], 60)
        for t, q in zip(np.linspace(0, 1, 60), P):
            for _ in range(24):
                z = q + [rng.normal(0, .001), 0, rng.normal(0, .0022 * (1 - t * .5))]
                hit = f.headsurf.tree.ray_cast((z[0], z[1] - .1, z[2]), (0, 1, 0), .2)
                if hit[0] and not (s < 0 and .60 < t < .70):
                    bp.append(np.array(hit[0])), bf.append([s, 0, .6 - 1.2 * t])
    bp = np.array(bp)
    _, nn, _, _ = f.surf.nearest(bp)
    brow, broot = H.tufts('Brows', bp, nn, np.array(bf), .0085, .00040, 8, lift=.26, curl=.12, jitter=.12)
    bat = f.attach(bp)

    # nose tape
    nose = J('head') * 0 + co[SPOT['brow']]
    line = []
    for x in np.linspace(-.021, .021, 15):
        hit = f.headsurf.tree.ray_cast((x, co[131][1] - .1, co[131][2] - .006 + .002 * math.sin(x * 60)), (0, 1, 0), .2)
        line.append(np.array(hit[0]) + [0, -.0008, 0])
    _, ln_, _, _ = f.surf.nearest(np.array(line))
    ntape = G.band('Tape nose', np.array(line), ln_, .0125, .0011, segs=2)

    # ---- bones ----------------------------------------------------------
    lc = {}
    gaunt = {}
    for k in 'lr':
        q = f.sk[f'lowerarm_{k}']
        h = f.sk[f'hand_{k}']['rot']
        y = q['rot'][:, 1]
        back = unit(-h[:, 2] - y * np.dot(-h[:, 2], y))       # back of the hand
        f.sk.add(f'ram_{k}', f'lowerarm_twist_{k}', q['head'] + y * (q['length'] + .118), q['head'] + y * (q['length'] + .218), back)
        f.sk.add(f'coil_{k}', f'lowerarm_twist_{k}', q['head'] + y * (q['length'] + .012), q['head'] + y * (q['length'] + .074), back)
        f.sockets[f'ram_{k}'] = f'lowerarm_twist_{k}'
        gaunt[k] = (gauntlet(m, f, k), q['head'], y, back)
    jc = [f.chain(f'chain_{i + 1}', 'chest', [tg, tg + [0, -.002, -.045]], kind='cord', stiff=.05, damp=.93, radius=.004, gravity=1.0) for i in range(1)]
    tuftb = [f.chain('forelock_1', 'head', [sc.point(H.sph(12, 52), .010), sc.point(H.sph(10, 40), .024), sc.point(H.sph(8, 24), .022)], kind='hair', stiff=.25, damp=.88, radius=.006, gravity=.8)]
    f.finish_rig()

    # ---- assemble -------------------------------------------------------
    def stubble(mm, col):
        N = mm.N
        p = N.new('ShaderNodeVectorMath', {0: mm.pos, 1: tuple(mouth)}, operation='SUBTRACT').outputs[0]
        s = N.new('ShaderNodeSeparateXYZ', {0: p})
        ax = N.math('ABSOLUTE', s.outputs[0])
        top = N.math('ADD', N.math('MULTIPLY', N.math('POWER', N.math('DIVIDE', ax, .066), 2.2), .052), .002)
        k = N.ramp(N.math('ADD', N.math('MULTIPLY', N.math('SUBTRACT', top, s.outputs[2]), 30.0), .2), [(.0, 0.0), (.9, 1.0)])
        low = N.ramp(N.math('MULTIPLY', N.math('ADD', s.outputs[2], .100), 14.0), [(.0, 0.0), (.8, 1.0)])
        fr = N.ramp(s.outputs[1], [(.080, 1.0), (.100, 0.0)])
        dots = N.ramp(N.voronoi(mm.scaled(1.0, vec=mm.pos), 760.0), [(.18, 1.0), (.42, 0.0)])
        k = N.math('MULTIPLY', N.math('MULTIPLY', k, low), fr)
        col = N.mix(N.math('MULTIPLY', k, .34), col, (.115, .062, .042, 1))
        col = N.mix(N.math('MULTIPLY', N.math('MULTIPLY', k, dots), .62), col, (.030, .012, .006, 1))
        k2 = M.scalp(mm, hc, hairline, 5.0)
        fol = N.ramp(N.voronoi(mm.scaled(1.0, vec=mm.pos), 900.0), [(.10, 1.0), (.5, .45)])
        col = N.mix(N.math('MULTIPLY', N.math('MULTIPLY', k2, fol), .85), col, (.050, .021, .010, 1))
        return col
    skm = M.skin('Outlaw skin', SPECS['outlaw'], (.84, .67, .59), rough=.44, pores=.6, sss=.14, warm=.4, paint=stubble)
    N = bl.Nodes(skm.node_tree)
    armb = ('upperarm', 'lowerarm', 'hand') + tuple(rig.FINGERS)
    f.skin(lambda c, b: b.startswith(armb) or (not b.startswith(('thigh', 'calf', 'foot', 'ball', 'pelvis')) and c[2] > shl[2] - .22), [skm])
    f.eyes([M.eye('Outlaw eye', '#5f8fb0', '#14202c', '#d6ccc2')])
    mouth_parts(f)
    f.add(tash, 'hair', f.w_rigid(len(tash.data.vertices), 'head'), 'hair', lambda d, r=troot: tat(d)[r])
    f.add(brow, 'hair', f.w_rigid(len(brow.data.vertices), 'head'), 'hair', lambda d, r=broot: bat(d)[r])
    f.add(fade, 'hair', f.w_rigid(len(fade.data.vertices), 'head'), 'hair', lambda d, r=froot: fat(d)[r])
    for q in (tash, brow, fade):
        q.data.materials.append(m['tash'])

    def simple(o, mat, W=None, group='outfit', detail='leather', steps=2):
        o.data.materials.clear()
        o.data.materials.append(m[mat])
        if W is None:
            W = f.w_body(bl.coords(o), faces(o), steps)
        return f.add(o, group, W, detail)
    # Where an arm swings across the body, a jacket folds through itself under the arm. Everything of the vest that the open front never shows is leather too,
    # so such a fold has nothing but jacket behind it.
    under = vest.copy()
    under.data, under.name = vest.data.copy(), 'Jacket under'
    bl.link(under)
    for o, keep in ((vest, False), (under, True)):
        bm = bl.bm_edit(o)
        c = [(q, q.calc_center_median()) for q in bm.faces]
        bmesh.ops.delete(bm, geom=[q for q, p in c if (p.z < shl[2] - .04 and (p.y > shl[1] - .02 or abs(p.x) > .165) or p.y > shl[1] + .04 and p.z < nk[2] - .06) != keep], context='FACES')
        bl.bm_done(bm, o)
    simple(vest, 'vest', steps=6, detail='weave')
    simple(under, 'jacket', steps=12)
    W = f.w_body(bl.coords(jeans), faces(jeans), 10)
    simple(jeans, 'denim', W, detail='weave')
    W = f.w_body(bl.coords(jk), faces(jk), 12)
    jk.data.materials.append(m['jacket']); jk.data.materials.append(m['lining'])
    G.thicken(jk, .0045, -1, True, 1, 0)
    f.add(jk, 'outfit', np.vstack([W, W])[:len(jk.data.vertices)], 'leather')
    for o, mt in extra:
        simple(o, mt, steps=6 if o.name.startswith(('Collar', 'Lapel', 'Waist', 'Cuff', 'Patch', 'Epau')) else 2, detail='metal' if mt in ('steel', 'brass') else 'leather')
    wst = lambda o: f.w_rigid(len(o.data.vertices), 'pelvis') * .8 + f.w_rigid(len(o.data.vertices), 'spine_1') * .2
    simple(belt, 'strap', wst(belt)), simple(bk, 'brass', wst(bk), detail='metal'), simple(bk2, 'steel', wst(bk2), detail='metal')
    for o in loops:
        simple(o, 'denim', wst(o), detail='weave')
    simple(chain, 'chain', steps=1, detail='metal'), simple(tag, 'chain', 'chain_1_1', detail='metal')
    for o, k in pads:
        c = bl.coords(o)
        w = f.w_rigid(len(c), f'calf_{k}') * .5 + f.w_rigid(len(c), f'thigh_{k}') * .5
        t = np.clip((c[:, 2] - (j(f'calf_{k}')[2] - .06)) / .12, 0, 1)[:, None]
        w = f.w_rigid(len(c), f'calf_{k}') * (1 - t * .7) + f.w_rigid(len(c), f'thigh_{k}') * t * .7
        simple(o, 'strap', w)
    for o, k, mt in boots:
        W = f.w_body(bl.coords(o), faces(o), 6)
        simple(o, mt, W, detail='metal' if mt == 'steel' else ('rubber' if mt == 'rubber' else 'leather'))
    for o in tapes:
        simple(o, 'tape', steps=1, detail='linen')
    n = len(ntape.data.vertices)
    simple(ntape, 'tape', 'head', detail='linen')
    nat = f.attach(bl.coords(ntape))
    f.parts[-1]['morph'] = nat
    f.parts[-1]['group'] = 'skin'
    for i, o in enumerate(tufts):
        simple(o, 'hair', 'head', 'hair', 'hair')
    for k in 'lr':
        (P, R, S_), o0, y, back = gaunt[k]
        for lst, bone in ((P, f'lowerarm_twist_{k}'), (R, f'ram_{k}'), (S_, f'coil_{k}')):
            for o in lst:
                K.xform(o, o0, y, back)
                f.add(o, 'gear', bone, 'metal')
    f.meta = dict(tint='#a3211b', weapon='gauntlets')
    return f
