"""THE HUNTER - a lean cybernetic assassin.

Synthetic-muscle undersuit, articulated bone-white enamel plates that break away to show
ribs and conduits, telescoping twin blades, and a rocket-driven left forearm on a tether.
"""
import math

import bpy
import numpy as np

import bl
import garment as G
import kit as K
import mats as M
import rig
from fighter import Fighter
from rig import unit, UP, FWD, LEFT
from specs import SPECS

FINISH = dict(
    sizes={'gear': 2048, 'outfit': 1024, 'eye': 256},
    ratios={'Suit': 1, 'P ': .22, 'M ': .27, 'Cable': .45, 'P phalanx': .3, 'M phalanx': .3, 'Visor': .5, 'Boot': .5, 'Core': .5},
    factors={'P face': 1.9, 'P crown': 1.5, 'P jaw': 1.7, 'P cheek': 1.7, 'P chest': 1.25, 'Visor': 1.6, 'M ': .75, 'P ': 1.0, 'Blade': 1.3, 'Cable': .5, 'Boot': .7},
    layers={'Suit': 'suit', 'Boot': 'suit', 'Blade': 'blade', 'Cable': 'cable'}, sees={'body': ('suit',)}, nearer={'suit': (-1.2, ('',))},
)


def materials():
    def stripe(m, col):                    # one orange hazard flash and stencilled ticks per plate, in plate space
        N = m.N
        s = N.new('ShaderNodeSeparateXYZ', {0: m.uv})
        k = N.math('MULTIPLY', N.math('GREATER_THAN', s.outputs[1], .018), N.math('LESS_THAN', s.outputs[1], .030))
        return N.mix(k, col, (*bl.srgb('#d8561a'), 1))
    fib = M.Mat('Hunter synthetic muscle')
    N = fib.N
    p = fib.scaled(1.0, vec=fib.pos)
    w = N.noise(p, 9.0, 3, .5)
    lines = N.noise(fib.scaled((420, 420, 46), vec=fib.pos), 1.0, 3, .6, .4)
    cell = N.voronoi(fib.scaled((170, 170, 90), vec=fib.pos), 1.0, 'DISTANCE_TO_EDGE')
    nm = N.new('ShaderNodeNormalMap', {'Color': N.tex(SPECS['outlaw']['skin_nrm'], False, fib.uv)})
    nm.inputs['Strength'].default_value = 1.6
    fib.nor = nm.outputs[0]
    fib.bump(lines, .55, .0022)
    fib.bump(N.ramp(cell, [(0.0, 0.0), (.09, 1.0)]), .30, .0010)
    col = fib.tint(N.math('ADD', N.math('MULTIPLY', lines, .7), N.math('MULTIPLY', w, .3)), (.004, .0045, .005), (.050, .052, .056))
    cav = N.ramp(fib.ao(.03), [(.15, 1.0), (.8, 0.0)])
    col = N.mix(N.math('MULTIPLY', cav, .7), col, (.001, .001, .001, 1))
    fib.out(col, N.math('ADD', N.math('MULTIPLY', lines, .3), .34), .15)
    return dict(
        suit=fib.m,
        white=M.paint('Hunter bone enamel', '#cfc8b8', '#c4541c', '#6f7276', .32, chips=.50, coat=.5, scale=26, fade=.22, grime=.75),
        orange=M.paint('Hunter orange enamel', '#c4501a', '#b8b0a0', '#6f7276', .34, chips=.60, coat=.45, scale=24, fade=.3, grime=.75),
        dark=M.paint('Hunter graphite enamel', '#24272b', '#7a7f86', '#8a8d92', .40, chips=.48, coat=.3, scale=30, grime=.5),
        steel=M.metal('Hunter brushed steel', '#9ea2a8', '#4c5057', .30, .6, rust=.06),
        gun=M.metal('Hunter gunmetal', '#3d4147', '#15171a', .38, .7, rust=.08),
        blade=M.metal('Hunter blade steel', '#d4d8de', '#8b919b', .16, .5, brushed=(16, 560), grime=.2),
        brass=M.metal('Hunter copper', '#b0683a', '#4a2412', .34, .6),
        rubber=M.flat('Hunter hose', '#0d0e10', .6, noise=.3, scale=90, bump=.3),
        glass=M.flat('Hunter visor glass', '#07080a', .06, noise=.1, coat=1.0, bump=0),
        core=M.glow('Hunter core light', '#ff7a1c', 1.0, '#401404'),
        eye=M.glow('Hunter optics', '#ff9a2e', 1.0, '#ff7a10'),
    )


def blade_mesh(name, y0, L, w, t, tip=.09):
    """Single-edged forearm blade: +Y point, +X edge."""
    rows = []
    n = 26
    for i, q in enumerate(np.linspace(0, 1, n)):
        y = y0 + L * q
        k = np.clip((L * (1 - q)) / tip, 0, 1)
        e = w * (.62 * k ** .8 + .02)
        s = -w * .38 * (.25 + .75 * min(1, k * 1.6))
        th = t * (.35 + .65 * min(1, k * 1.5))
        m_ = s + (e - s) * .42
        rows.append([(s, y, 0), (s + w * .05, y, th), (m_, y, th * .92), (e, y, 0), (m_, y, -th * .92), (s + w * .05, y, -th)])
    o = G.grid(name, np.array(rows), closed_v=True)
    import bmesh
    bm = bl.bm_edit(o)
    bm.verts.ensure_lookup_table()
    bm.faces.new([bm.verts[q] for q in range(6)])
    bm.faces.new([bm.verts[(n - 1) * 6 + q] for q in range(6)])
    bl.bm_done(bm, o)
    G.fix_normals(o)
    for p in o.data.polygons:
        p.use_smooth = False
    return o


def build(preview=False):
    f = Fighter('hunter', SPECS['hunter'])
    J, co, lift = f.h.joint, f.co, f.lift
    j = lambda n: f.sk[n]['head']
    m = materials()
    faces = lambda o: [tuple(p.vertices) for p in o.data.polygons]
    todo = []                                              # (object, material, bone, node)

    def put(o, mat, bone, node=None, detail='metal'):
        o.data.materials.clear()
        o.data.materials.append(m[mat])
        if not o.data.uv_layers:
            K.uv_box(o)
        todo.append((o, bone, node, detail))
        return o
    S = {'l': 1, 'r': -1}
    zc = lambda n, t=0: j(n)[2] + t

    # ---- torso ----------------------------------------------------------
    yb = j('spine_2')[1] + .012
    lo, hi = np.array([0, yb, j('spine_1')[2]]), np.array([0, j('chest')[1] + .012, j('neck')[2]])
    T = lambda name, corners, mat, bone, node=None, **k: put(G.plate('P ' + name, f.trunk, lo, hi, FWD, corners, **k), mat, bone, node)
    H_ = hi[2] - lo[2]
    tz = lambda z: (z - lo[2]) / H_
    ch = tz(j('chest')[2])
    top = .905
    ridge = lambda c, w, a: (lambda u, v: a * math.exp(-((v - c) / w) ** 2))
    for k, s in S.items():
        a = lambda *q: [(t, d * s) for t, d in q]
        T(f'chest_{k}', a((ch - .055, 7), (ch - .085, 60), (top - .10, 70), (top - .02, 9)), 'white', 'chest', f'armor_chest_{k}', offset=.021, bulge=.010, res=(16, 18), thick=.007, bevel=.0024, shape=ridge(.22, .10, .004))
        T(f'chest vent {k}', a((ch - .005, 18), (ch - .012, 44), (ch + .020, 46), (ch + .028, 18)), 'dark', 'chest', f'armor_chest_{k}', offset=.0305, bulge=.002, res=(8, 12), thick=.004, bevel=.0012)
        T(f'collar {k}', a((top - .045, 11), (top - .105, 60), (top - .045, 66), (top + .015, 15)), 'orange', 'chest', None, offset=.0295, bulge=.003, res=(8, 18), thick=.006)
        T(f'rib {k}', a((ch - .30, 62), (ch - .30, 112), (ch - .16, 112), (ch - .12, 66)), 'dark', 'spine_2', None, offset=.012, bulge=.004, thick=.005)
        T(f'rib2 {k}', a((ch - .145, 68), (ch - .145, 118), (ch + .05, 116), (ch + .02, 78)), 'white', 'chest', f'armor_side_{k}', offset=.0205, bulge=.005, thick=.005)      # clear of the rib plate below when the chest turns
        T(f'back {k}', a((ch - .10, 124), (ch - .07, 171), (top - .035, 170), (top - .14, 122)), 'white', 'chest', f'armor_back_{k}', offset=.018, bulge=.008, res=(18, 16), thick=.007, shape=ridge(.7, .12, .005))
        T(f'lumbar {k}', a((.05, 128), (.03, 170), (ch - .17, 170), (ch - .20, 126)), 'dark', 'spine_1', None, offset=.012, bulge=.004, thick=.005)
    T('sternum', [(ch - .10, -5), (ch - .10, 5), (top - .06, 4), (top - .06, -4)], 'gun', 'chest', None, offset=.020, bulge=.004, res=(18, 6), thick=.010)
    T('core slit', [(ch - .07, -1.7), (ch - .07, 1.7), (top - .13, 1.3), (top - .13, -1.3)], 'core', 'chest', None, offset=.0265, bulge=.003, res=(18, 4), thick=.004, bevel=.001)
    n = 4
    for i in range(n):
        a, b = .015 + (ch - .13) * i / n, .015 + (ch - .13) * (i + 1) / n
        w0, w1 = 30 + 5 * i, 33 + 5 * i
        T(f'abdomen {i}', [(a, -w0), (a, w0), (b + .012, w1), (b + .012, -w1)], 'dark' if i % 2 else 'white', 'spine_1' if i < 2 else 'spine_2', None, offset=(.0095, .0143, .0215, .0263)[i], bulge=.004, res=(8, 18), thick=.0038, shape=lambda u, v: -.004 * math.exp(-((v - .5) / .05) ** 2))      # each lame slides over the one below when the torso bends
    # exposed frame below the chest plates
    for k, s in S.items():
        for i in range(5):
            t = ch - .04 + i * .085
            P = []
            for d in np.linspace(10, 78, 14):
                o = lo + (hi - lo) * (t + .02 * math.sin(math.radians(d)))
                dr = np.array([math.sin(math.radians(d * s)), -math.cos(math.radians(d)), 0])
                P.append(o + dr * ((f.torso.ray(o, dr, last=True) or .1) + .007))
            put(G.tube(f'M rib {k}{i}', G.catmull(P, 22), .0062, 7, squash=(1, .7)), 'steel' if i % 2 else 'gun', 'chest')
        for i, d in enumerate((26, 50)):
            P = []
            for t in np.linspace(ch - .10, top - .06, 9):
                o = lo + (hi - lo) * t
                dr = np.array([math.sin(math.radians(d * s)), -math.cos(math.radians(d)), 0])
                P.append(o + dr * ((f.torso.ray(o, dr, last=True) or .1) + .012 + .003 * math.sin(t * 40)))
            put(G.tube(f'M conduit {k}{i}', G.catmull(P, 24), .0044, 7), 'core' if i == 0 else 'brass', 'chest')
    # vertebrae
    for i, t in enumerate(np.linspace(.02, top - .03, 9)):
        o = lo + (hi - lo) * t
        r = f.torso.ray(o, (0, 1, 0), last=True) or .1
        c = o + [0, r + .012, 0]
        put(K.xform(K.box('M vertebra', (.046 - .012 * abs(t - .5), .030, .026), .004, 2, taper=(.7, .8)), c, [0, 0, 1], [0, 1, 0]), 'steel' if i % 2 else 'gun', 'spine_1' if t < ch * .5 else ('spine_2' if t < ch else 'chest'))
        put(K.xform(K.cyl('M spine pin', .0055, .066, .001, 10), c - [0, .006, 0], [1, 0, 0]), 'brass', 'spine_1' if t < ch * .5 else ('spine_2' if t < ch else 'chest'))
    # pelvis
    plo, phi = np.array([0, j('pelvis')[1], j('thigh_l')[2] - .10]), np.array([0, j('pelvis')[1], j('spine_1')[2] + .01])
    Pp, Nn = G.around(f.torso, phi, UP, FWD, -.012, 72, .009, taut=True)
    Pp = (np.roll(Pp, 1, 0) + 2 * Pp + np.roll(Pp, -1, 0)) / 4
    put(G.band('P belt', Pp, Nn, .034, .007, closed=True, bulge=.002), 'gun', 'pelvis')
    Q = lambda name, corners, mat, node=None, **k: put(G.plate('P ' + name, f.torso, plo, phi, FWD, corners, **k), mat, 'pelvis', node)
    Q('groin', [(.10, -8), (.10, 8), (.80, 21), (.80, -21)], 'dark', offset=.014, bulge=.008, res=(16, 12), thick=.006)
    Q('tail', [(.30, 166), (.30, 194), (.86, 208), (.86, 152)], 'dark', offset=.012, bulge=.006, res=(12, 12), thick=.006)
    for k, s in S.items():
        Q(f'hip {k}', [(.18, 58 * s), (.10, 112 * s), (.84, 118 * s), (.88, 44 * s)], 'white', f'armor_hip_{k}', offset=.020, bulge=.008, res=(14, 14), thick=.0065)
        o = plo + (phi - plo) * .42
        d = np.array([s, .02, 0])
        r = f.torso.ray(o, d, last=True) or .15
        put(K.xform(K.lathe('M hip joint', [(0, 0), (.032, 0), (.034, .003), (.034, .010), (.027, .012), (.024, .018), (.012, .019), (.010, .016), (0, .016)], 24), o + d * (r + .024), d), 'gun', 'pelvis')

    # ---- legs -----------------------------------------------------------
    for k, s in S.items():
        hip, kn, an, ball = j(f'thigh_{k}'), j(f'calf_{k}'), j(f'foot_{k}'), j(f'ball_{k}')
        L = f.limb['leg_' + k]
        A = lambda name, corners, mat, node=None, bone=f'thigh_{k}', a=hip, b=kn, L=L, **q: put(G.plate(f'P {name} {k}', L, a, b, FWD, [(t, -d * s) for t, d in corners], **q), mat, bone, node)
        # axis points down here, so positive degrees are mirrored back to "outside"
        A('thigh', [(.20, -46), (.80, -40), (.80, 44), (.14, 56)], 'white', f'armor_thigh_{k}', offset=.013, bulge=.010, res=(20, 14), thick=.0065, shape=ridge(.5, .07, .006))
        A('thigh side', [(.22, 66), (.74, 58), (.70, 118), (.26, 122)], 'dark', offset=.010, bulge=.005, res=(16, 10), thick=.005)
        A('thigh flash', [(.32, 74), (.60, 70), (.56, 96), (.36, 100)], 'orange', offset=.016, bulge=.003, res=(10, 8), thick=.004, bevel=.0012)
        A('ham', [(.30, 146), (.76, 146), (.76, 212), (.30, 212)], 'dark', offset=.008, bulge=.004, thick=.0045)
        # knee: layered cap and hinge discs
        A('knee', [(-.10, -44), (.10, -40), (.10, 40), (-.10, 44)], 'white', None, f'calf_{k}', kn, an, offset=.017, bulge=.014, res=(14, 14), thick=.007, shape=ridge(.5, .16, .008))
        A('knee lame', [(.88, -40), (.985, -42), (.985, 42), (.88, 40)], 'gun', None, offset=.012, bulge=.006, res=(8, 14), thick=.005)
        for q in (1, -1):
            d = np.array([q, 0, 0.])
            r = L.ray(kn, d, last=True) or .06
            put(K.xform(K.lathe('M knee disc', [(0, 0), (.026, 0), (.0275, .002), (.0275, .008), (.021, .010), (.019, .007), (.008, .007), (.006, .011), (0, .011)], 22), kn + d * (r + .002), d), 'steel', f'calf_{k}')
        A('shin', [(.12, -58), (.86, -50), (.86, 50), (.12, 58)], 'white', f'armor_shin_{k}', f'calf_{k}', kn, an, offset=.012, bulge=.007, res=(24, 14), thick=.0065, shape=lambda u, v: .013 * math.exp(-((v - .5) / .09) ** 2) * (1 - .5 * u))
        A('shin slot', [(.24, -7), (.52, -6), (.52, 6), (.24, 7)], 'dark', f'armor_shin_{k}', f'calf_{k}', kn, an, offset=.0245, bulge=.002, res=(12, 6), thick=.004, bevel=.001)
        A('calf', [(.10, 132), (.50, 142), (.50, 218), (.10, 228)], 'dark', None, f'calf_{k}', kn, an, offset=.010, bulge=.008, res=(16, 14), thick=.005)
        back = np.array([0, 1., 0])
        r = L.ray(kn + (an - kn) * .50, back, last=True) or .05
        put(K.piston(f'M achilles {k}', kn + (an - kn) * .50 + back * (r + .016), an + back * .052 + [0, 0, -.006], .0105, sleeve=.6), 'steel', f'calf_{k}')
        put(K.xform(K.box('M piston mount', (.034, .028, .026), .004, 2), kn + (an - kn) * .49 + back * (r + .010), an - kn, back), 'gun', f'calf_{k}')
        # boots
        bt = G.tights(f.h, f'Boot {k}', .007, lambda c, s=s: c[0] * s > 0 and c[2] < .22)
        G.cut(bt, (0, 0, an[2] + .055), (0, 0, 1), 'neg')
        G.unwrap(bt)
        G.subdivide(bt, 1)
        c = bl.coords(bt)
        c[:, 2] = np.maximum(c[:, 2], lift * .3)
        bl.set_coords(bt, c)
        todo.append((bt, 'body', None, 'rubber'))
        bt.data.materials.append(m['suit'])
        bs = rig.Surface(c, faces(bt))
        fd = unit((ball - an) * [1, 1, 0])
        B = lambda name, a, b, ref, cn, mat, bone, **q: put(G.plate(f'P {name} {k}', bs, a, b, ref, cn, last=True, **q), mat, bone)
        base = an * [1, 1, 0] + [0, 0, lift + .022]
        B('toe', base + fd * .115, base + fd * .215, UP, [(.0, -100), (.86, -84), (.86, 84), (.0, 100)], 'white', f'ball_{k}', offset=.005, bulge=.004, res=(12, 18), thick=.006)
        B('instep', base + fd * .035 + [0, 0, .014], base + fd * .112, UP, [(.0, -76), (.94, -90), (.94, 90), (.0, 76)], 'white', f'foot_{k}', offset=.005, bulge=.004, res=(12, 18), thick=.006)
        B('heel', base + [0, 0, -.02], base + UP * .085, -fd, [(.0, -80), (.0, 80), (.9, 66), (.9, -66)], 'dark', f'foot_{k}', offset=.004, bulge=.004, res=(12, 14), thick=.006)
        spur = K.extrude('M heel spur', [(0, .012), (.030, .020), (.074, .052), (.030, -.004), (0, -.012)], .009, .002, 2)
        put(K.xform(spur, base + -fd * .078 + [0, 0, .010], unit(np.cross(np.cross(-fd, UP), -fd)), np.cross(-fd, UP)), 'steel', f'foot_{k}')
        F = c[c[:, 2] < lift + .05]
        sd = np.array([-fd[1], fd[0], 0])
        u, w = (F - an) @ fd, (F - an) @ sd
        us = np.linspace(u.min() - .003, u.max() + .004, 24)
        hi_ = np.array([w[np.abs(u - x) < .018].max() if (np.abs(u - x) < .018).any() else 0 for x in us]) + .003
        lo_ = np.array([w[np.abs(u - x) < .018].min() if (np.abs(u - x) < .018).any() else 0 for x in us]) - .003
        for q in (hi_, lo_):
            q[0] = q[2] * .5; q[-1] = q[-3] * .5
            q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
        ring = np.array([an * [1, 1, 0] + fd * x + sd * h for x, h in zip(us, hi_)] + [an * [1, 1, 0] + fd * x + sd * l for x, l in zip(us[::-1], lo_[::-1])])
        rows = np.array([[*(ring.mean(0) + (p - ring.mean(0)) * q)[:2], z] for z, q in ((0, .97), (.002, 1), (lift, 1.0), (lift + .004, .97)) for p in ring]).reshape(4, len(ring), 3)
        sole = G.grid(f'Boot sole {k}', rows, closed_v=True)
        import bmesh
        bm = bl.bm_edit(sole)
        bm.verts.ensure_lookup_table()
        bm.faces.new([bm.verts[q] for q in range(len(ring))])
        bl.bm_done(bm, sole)
        G.fix_normals(sole)
        sole.data.materials.append(m['rubber'])
        todo.append((sole, 'body', None, 'rubber'))

    # ---- arms -----------------------------------------------------------
    fr = {}
    for k, s in S.items():
        q, h = f.sk[f'lowerarm_{k}'], f.sk[f'hand_{k}']['rot']
        y = q['rot'][:, 1]
        back = unit(-h[:, 2] - y * np.dot(-h[:, 2], y))
        thumb = unit(np.cross(y, back)) * (1 if np.dot(np.cross(y, back), j(f'thumb_1_{k}') - j(f'hand_{k}')) > 0 else -1)
        fr[k] = dict(o=q['head'], y=y, back=back, thumb=thumb, L=q['length'], w=j(f'hand_{k}'))
    # shoulders: three nested lames on an ellipsoid round the joint
    for k, s in S.items():
        c = j(f'upperarm_{k}') + [s * .004, .004, .004]
        arm = unit(j(f'lowerarm_{k}') - j(f'upperarm_{k}'))
        e1 = unit(np.array([s * 1., 0, .55]))
        e2 = np.array([0, -1., 0])
        e3 = np.cross(e1, e2)

        def ell(a, b, R=(.094, .098, .090)):
            # a: around (front/back), b: from crown toward the arm
            a, b = math.radians(a), math.radians(b)
            d = e1 * math.cos(a) * math.cos(b) + e2 * math.sin(a) * math.cos(b) + e3 * math.sin(b) * s
            return c + d * np.array([.092, .097, .092])
        mat = 'white' if k == 'r' else 'orange'
        put(G.dome(f'P pauldron {k}', ell, [(-58, -44), (58, -44), (66, 24), (-66, 24)], .004, .008, .0026, (18, 16), bulge=.010, shape=lambda u, v: .010 * math.exp(-((u - .5) / .09) ** 2)), mat, f'upperarm_twist_{k}', f'armor_shoulder_{k}')
        put(G.dome(f'P pauldron trim {k}', ell, [(-50, 27), (50, 27), (44, 50), (-44, 50)], -.002, .006, .002, (16, 8), bulge=.006), 'dark', f'upperarm_twist_{k}', f'armor_shoulder_{k}')
        put(K.xform(K.bolt('M pauldron bolt', .011, .010), ell(0, -12) + e1 * .026, e1), 'steel', f'upperarm_twist_{k}', f'armor_shoulder_{k}')
    # right arm: suit with plates
    k = 'r'
    sh, el, w = j('upperarm_r'), j('lowerarm_r'), j('hand_r')
    Fr = fr['r']
    out = unit(np.array([-1., 0, .35]))
    put(G.plate('P upperarm r', f.limb['arm_r'], sh, el, out, [(.44, -62), (.88, -54), (.88, 54), (.44, 62)], offset=.010, bulge=.006, res=(14, 14), thick=.005), 'white', 'upperarm_r')
    for d in (1, -1):
        ax = f.sk['lowerarm_r']['rot'][:, 0] * d
        put(K.xform(K.lathe('M elbow disc', [(0, 0), (.021, 0), (.022, .002), (.022, .007), (.016, .009), (.006, .009), (0, .009)], 20), el + ax * .036, ax), 'steel', 'lowerarm_r')
    ra = lambda name, cn, mat, node=None, **q: put(G.plate('P ' + name, f.limb['arm_r'], el, w, Fr['back'], cn, **q), mat, 'lowerarm_twist_r', node)
    ra('forearm r', [(.16, -64), (.94, -56), (.94, 56), (.16, 64)], 'white', None, offset=.010, bulge=.006, res=(20, 14), thick=.006)
    ra('forearm in r', [(.18, 118), (.90, 124), (.90, 236), (.18, 242)], 'dark', None, offset=.006, bulge=.004, res=(18, 14), thick=.0045)
    # left arm: full machine
    sh, el, w = j('upperarm_l'), j('lowerarm_l'), j('hand_l')
    Fl = fr['l']
    ua = unit(el - sh)
    aL = np.linalg.norm(el - sh)
    hz = f.sk['lowerarm_l']['rot'][:, 0]
    fz = np.cross(ua, hz)
    core = K.lathe('M humerus', [(0, .02), (.030, .02), (.036, .035), (.036, .085), (.028, .10), (.026, aL * .62), (.034, aL * .66), (.034, aL * .78), (.022, aL * .84), (0, aL * .84)], 24)
    put(K.xform(core, sh, ua, fz), 'gun', 'upperarm_l')
    for d in (1, -1):
        put(K.piston('M bicep', sh + ua * .070 + fz * (.036 * d), el - ua * .045 + fz * (.030 * d), .0115, sleeve=.55), 'steel', 'upperarm_l')
    put(K.xform(K.lathe('M spool', [(.0, -.026), (.052, -.026), (.054, -.024), (.054, -.019), (.040, -.017)] + [(.0425 + .0022 * (i % 2), -.016 + i * .0021) for i in range(16)] + [(.040, .018), (.054, .020), (.054, .025), (.052, .027), (0, .027)], 26), sh + ua * aL * .55, ua), 'brass', 'upperarm_l')
    put(G.plate('P upperarm l', f.limb['arm_l'], sh, el, unit([1., 0, .35]), [(.40, -58), (.80, -52), (.80, 52), (.40, 58)], offset=.020, bulge=.006, res=(14, 14), thick=.006), 'orange', 'upperarm_l')
    # elbow: clevis on the upper arm, trunnion on the detachable forearm
    for d in (1, -1):
        put(K.xform(K.extrude('M clevis', [(-.020, -.050), (.020, -.050), (.026, .0), (.018, .020), (-.018, .020), (-.026, .0)], .011, .003, 2), el + hz * d * .034, ua, hz * d), 'gun', 'upperarm_l')
        put(K.xform(K.bolt('M clevis pin', .012, .010), el + hz * d * .043, hz * d), 'brass', 'upperarm_l')
    fy = Fl['y']
    put(K.xform(K.cyl('M trunnion', .021, .052, .003, 20), el, hz), 'steel', 'lowerarm_l')
    r0 = .046
    LL = Fl['L']
    body = K.lathe('M forearm core', [(0, .020), (.026, .020), (.030, .026), (.030, .040), (r0 - .004, .052), (r0, .058), (r0 + .004, LL * .55), (r0 - .002, LL * .86), (.034, LL * .93), (.030, LL), (0, LL)], 28)
    put(K.xform(body, el, fy, Fl['back']), 'gun', 'lowerarm_l')
    nozzle = K.lathe('M nozzle', [(.012, .046), (.019, .040), (.026, .022), (.0275, .020), (.0285, .022), (.024, .048)], 20, cap=False)
    for d in (1, -1):
        c = nozzle.copy(); c.data = nozzle.data.copy(); bl.link(c)
        put(K.xform(c, el + Fl['thumb'] * d * .044 - fy * .006, fy, Fl['back']), 'brass', 'lowerarm_l')
        put(K.xform(K.lathe('Core flame', [(0, .040), (.011, .040), (.011, .044), (0, .044)], 14), el + Fl['thumb'] * d * .044 - fy * .006, fy), 'core', 'lowerarm_l')
    bpy.data.objects.remove(nozzle)

    def cyl_fn(o, y, z, r, L):
        x = np.cross(y, z)
        return lambda a, t: o + y * (t / 100 * L) + (z * math.cos(math.radians(a)) + x * math.sin(math.radians(a))) * r(t / 100)
    rf = lambda t: .054 + .010 * math.sin(math.pi * np.clip(t, 0, 1)) - .012 * max(0, t - .8)
    fn = cyl_fn(el, fy, Fl['back'], rf, LL)
    for i, (a0, a1, mat) in enumerate([(-52, 52, 'orange'), (68, 128, 'dark'), (142, 218, 'orange'), (232, 292, 'dark')]):
        put(G.dome(f'P gauntlet {i}', fn, [(a0, 22), (a1, 22), (a1 - 4 * np.sign(a1 - a0), 92), (a0 + 4, 92)], .002, .007, .0024, (14, 20), bulge=.003), mat, 'lowerarm_l')
    for t in (.30, .60, .86):
        put(K.xform(K.lathe('M clamp', [(.050, -.006), (rf(t) + .008, -.006), (rf(t) + .010, -.004), (rf(t) + .010, .004), (rf(t) + .008, .006), (.050, .006)], 32, cap=False), el + fy * LL * t, fy), 'steel', 'lowerarm_l')
    for i in range(4):
        a = math.radians(98)
        x = np.cross(fy, Fl['back'])
        d = Fl['back'] * math.cos(a) + x * math.sin(a)
        put(K.xform(K.box('M vent', (.004, .020, .010), .001, 1), el + fy * LL * (.38 + i * .045) + d * .066, unit(np.cross(d, fy) + fy * .5), d), 'gun', 'lowerarm_l')
    # mechanical hand
    hb = f.sk['hand_l']['rot']
    mid = j('middle_1_l')
    palm_L = np.linalg.norm(mid - w)
    hx = np.cross(hb[:, 1], -hb[:, 2])
    put(K.xform(K.box('M palm', (.074, palm_L * .82, .026), .006, 3, taper=(1.08, .9)), w + hb[:, 1] * palm_L * .52, hb[:, 1], -hb[:, 2]), 'gun', 'hand_l')
    put(K.xform(K.box('P handplate l', (.066, palm_L * .70, .010), .004, 2, taper=(1.05, .8)), w + hb[:, 1] * palm_L * .54 - hb[:, 2] * .018, hb[:, 1], -hb[:, 2]), 'orange', 'hand_l')
    put(K.xform(K.lathe('M wrist', [(0, -.016), (.024, -.016), (.028, -.010), (.028, .004), (.022, .012), (0, .012)], 20), w, hb[:, 1]), 'steel', 'hand_l')
    # finger plates: armour on the right hand, whole digits on the left
    for k in 'lr':
        for n in rig.FINGERS:
            for i in (1, 2, 3):
                b = f.sk[f'{n}_{i}_{k}']
                L_ = b['length']
                wd = {'thumb': .0195, 'index': .0165, 'middle': .0168, 'ring': .0158, 'pinky': .0142}[n] * (1.06 - .10 * i)
                up = -b['rot'][:, 2]
                if k == 'l':
                    put(K.xform(K.cyl('M knuckle', wd * .48, wd * 1.12, .001, 14), b['head'], b['rot'][:, 0]), 'steel', f'{n}_{i}_l')
                    put(K.xform(K.box('M phalanx', (wd * .92, L_ * .92, wd * .92), wd * .16, 2, taper=(.86, .82)), b['head'] + b['rot'][:, 1] * L_ * .54, b['rot'][:, 1], up), 'orange' if i == 1 else 'gun', f'{n}_{i}_l')
                else:
                    put(K.xform(K.box('P phalanx', (wd * .98, L_ * .74, wd * .46), wd * .15, 2, taper=(.88, .8)), b['head'] + b['rot'][:, 1] * L_ * .52 + up * wd * .42, b['rot'][:, 1], up), 'white' if i < 3 else 'dark', f'{n}_{i}_r')
    hr = f.sk['hand_r']['rot']
    mid, w = j('middle_1_r'), j('hand_r')
    pl = np.linalg.norm(mid - w)
    put(K.xform(K.box('P handplate r', (.070, pl * .74, .012), .0045, 2, taper=(1.06, .7)), w + hr[:, 1] * pl * .56 - hr[:, 2] * .021, hr[:, 1], -hr[:, 2]), 'white', 'hand_r')
    # telescoping blades
    blades = {}
    for k in 'lr':
        F = fr[k]
        z = F['back']
        x = -F['thumb']                                        # edge toward the little finger
        off = .072 if k == 'l' else .058
        base = F['o'] + z * off + x * .006
        bone = 'lowerarm_l' if k == 'l' else 'lowerarm_twist_r'
        LL = F['L']
        hs = K.box('P blade housing', (.044, LL * .86, .022), .005, 3, taper=(.9, .85))
        put(K.xform(hs, base + F['y'] * LL * .55 + z * .002, F['y'], z), 'dark', bone)
        put(K.xform(K.box('M blade mouth', (.050, .018, .028), .003, 2), base + F['y'] * LL * .985 + z * .001, F['y'], z), 'steel', bone)
        for q in (.24, .5, .76):
            put(K.xform(K.bolt('M housing bolt', .0055, .005), base + F['y'] * LL * q + z * .0145, z), 'steel', bone)
        blades[k] = (base, F['y'], z, x, LL, bone)

    # ---- helmet ---------------------------------------------------------
    hd = j('head')
    top_z = co[:, 2].max()
    C = np.array([0, hd[1] - .006, top_z - .108])

    def helm(a, e):
        """Sculpted helmet: azimuth a (+left), elevation e, degrees."""
        ar, er = math.radians(a), math.radians(e)
        d = np.array([math.sin(ar) * math.cos(er), -math.cos(ar) * math.cos(er), math.sin(er)])
        front = max(0, math.cos(ar))
        R = np.array([.0880, .113 if d[1] < 0 else .108, .121 if d[2] > 0 else .128])
        r = 1 / math.sqrt((d[0] / R[0]) ** 2 + (d[1] / R[1]) ** 2 + (d[2] / R[2]) ** 2)
        jawk = np.clip(-e / 55, 0, 1)
        r *= 1 - .10 * jawk * abs(math.sin(ar)) ** 1.5
        r += front ** 6 * (.010 * math.exp(-((e + 26) / 16) ** 2) - .006 * math.exp(-((e - 8) / 9) ** 2)) + .004 * front ** 30 * (e < 30)
        return C + d * r
    # smooth dark under-shell stops light leaks and reads as the inner mask
    P = np.array([[helm(a, e) for a in np.linspace(-180, 180, 48, endpoint=False)] for e in np.linspace(-62, 88, 26)])
    P = C + (P - C) * .955
    inner = G.grid('M inner shell', P, closed_v=True)
    G.fix_normals(inner)
    put(inner, 'gun', 'head')
    D = lambda name, cn, mat, off=0.0, th=.005, node=None, **q: put(G.dome('P ' + name, helm, cn, off, th, q.pop('bevel', .0018), q.pop('res', (16, 14)), **q), mat, 'head', node)
    for s in (1, -1):
        D(f'face {s}', [(1.0 * s, -46), (40 * s, -36), (56 * s, -4), (1.0 * s, -5)], 'white', .003, .006, bulge=.002, res=(18, 16), shape=lambda u, v: .005 * math.exp(-((u - .10) / .10) ** 2) * v)
        D(f'cheek {s}', [(43 * s, -40), (82 * s, -24), (84 * s, -3), (60 * s, -5)], 'dark', .004, .005, bulge=.003)
        D(f'jaw {s}', [(4 * s, -61), (56 * s, -52), (50 * s, -40), (3 * s, -49)], 'orange', .001, .006, bulge=.002, res=(16, 8))
        D(f'crown {s}', [(6 * s, 31), (86 * s, 29), (74 * s, 80), (14 * s, 80)], 'white', .005, .006, bulge=.002, res=(20, 18))
        D(f'crown back {s}', [(92 * s, 29), (174 * s, 22), (168 * s, 80), (102 * s, 80)], 'white', .005, .006, bulge=.002, res=(20, 18))
        D(f'temple {s}', [(68 * s, -2), (108 * s, -6), (112 * s, 26), (70 * s, 24)], 'dark', .004, .006, bulge=.003)
        D(f'nape {s}', [(116 * s, -30), (176 * s, -34), (176 * s, 14), (118 * s, 16)], 'white', .003, .006, bulge=.003, res=(16, 16))
        c = helm(90 * s, 10)
        d = np.array([s, 0, 0.])
        put(K.xform(K.lathe('M ear', [(0, 0), (.026, 0), (.028, .003), (.028, .009), (.022, .012), (.020, .009), (.011, .009), (.009, .014), (0, .015)], 26), c + d * .006, d), 'steel', 'head')
        put(K.xform(K.lathe('Core ear', [(.0125, .0), (.0185, 0), (.0185, .002), (.0125, .002)], 26, cap=False), c + d * .0148, d), 'core', 'head')
        # swept fins
        fin = K.extrude('P fin', [(-.012, -.010), (.020, -.014), (.060, .020), (.150, .098), (.068, .050), (.014, .020)], .006, .0018, 2)
        put(K.xform(fin, c + d * .014, unit([s * .10, .24, 1.]), unit([s * 1., 0, -.10])), 'orange' if s > 0 else 'white', 'head')
        fin2 = K.extrude('P fin small', [(-.008, -.006), (.014, -.010), (.050, .008), (.098, .040), (.046, .022), (.010, .010)], .005, .0015, 2)
        put(K.xform(fin2, c + d * .012 + [0, .010, -.016], unit([s * .12, .10, 1.]), unit([s * 1., 0, -.12])), 'dark', 'head')
    D('crest', [(-4.2, 26), (4.2, 26), (9, 84), (-9, 84)], 'orange', .010, .008, res=(8, 20), bulge=.003)
    D('crest back', [(176, 82), (184, 82), (183.5, 24), (176.5, 24)], 'orange', .009, .008, res=(8, 18), bulge=.003)
    D('brow', [(-66, 22), (66, 22), (62, 29), (-62, 29)], 'dark', .009, .007, res=(26, 6), bulge=.002)
    D('visor sill', [(-64, -6.5), (64, -6.5), (66, -2.5), (-66, -2.5)], 'gun', .0065, .006, res=(26, 4))
    vis = G.dome('Visor', helm, [(-68, -3), (68, -3), (66, 23), (-66, 23)], -.002, .003, .0006, (30, 12))
    put(vis, 'glass', 'head')
    for i in range(3):
        for s in (1, -1):
            c = helm(12 * s + s * i * 8, -34 + i * 1.5)
            n = unit(c - C)
            put(K.xform(K.box('M breather', (.0032, .018, .006), .0008, 1), c + n * .0075, unit([0, 0, 1.] - n * n[2]), n), 'gun', 'head')

    # optics: two slanted light bars whose shape carries the expression
    def optic(s, w=1.0, h=1.0, slant=1.0, y=0.0, bend=0.0):
        n = 15
        P = np.zeros((n, 4, 3))
        for i, t in enumerate(np.linspace(0, 1, n)):
            a = s * (9 + 38 * t * w)
            mid = 9.0 + y + slant * 6.5 * (t - .25) + bend * math.sin(math.pi * t) * 5
            hh = h * (3.3 * (1 - t) ** .6 + .5) * (min(1, t / .06 + .25))
            for q, v in enumerate((-1, -.34, .34, 1)):
                p = helm(a, mid + hh * v)
                P[i, q] = p + unit(p - C) * .0022
        return P
    SH = {'blink_l': dict(h=.05), 'blink_r': dict(h=.05), 'wide': dict(h=1.7, slant=.3, y=.6), 'squint': dict(h=.42, slant=1.25), 'brow_down': dict(slant=1.9, y=-1.2, h=.85), 'brow_up': dict(y=2.4, slant=.2, h=1.25),
          'brow_worry': dict(slant=-1.0, y=1.5), 'jaw': dict(h=1.15), 'shout': dict(h=1.35, slant=1.7), 'grit': dict(h=.6, slant=1.8), 'sneer': dict(slant=1.6, w=.9), 'smile': dict(bend=1.1, h=.75, slant=.2), 'frown': dict(slant=-.6, y=-.8, h=.8), 'press': dict(h=.6), 'blow': dict(w=.6)}
    eyes = []
    for k, s in S.items():
        B0 = optic(s)
        o = G.grid(f'hunter_eye_{k}', B0, flip=s > 0)
        if np.mean([p.normal.dot(bl.Vector(unit(np.array(p.center) - C))) for p in o.data.polygons]) < 0:
            o.data.flip_normals()
        o.data.materials.append(m['eye'])

        def named(name, s=s, k=k, B0=B0):
            if name.startswith('blink') and name[-1] != k:
                return np.zeros((B0.shape[0] * B0.shape[1], 3))
            return (optic(s, **SH[name]) - B0).reshape(-1, 3)
        eyes.append((o, named))

    # neck: bellows and collar
    nk = j('neck')
    ax = unit(hd - nk)
    bel = [(.0635 + .0045 * (i % 2) - .0006 * i, -.034 + i * .0085) for i in range(18)]
    put(K.xform(K.lathe('M bellows', bel, 30, cap=False), nk + [0, .004, .004], ax, FWD), 'rubber', 'neck')
    Pp, Nn = G.around(f.trunk, nk + [0, .006, -.016], unit(ax + [0, .25, 0]), FWD, 0, 50, .010)
    Pp = (np.roll(Pp, 1, 0) + 2 * Pp + np.roll(Pp, -1, 0)) / 4
    put(G.band('M gorget', Pp, Nn, .030, .010, closed=True, bulge=.003), 'gun', 'chest')
    # sensor cables
    cables, croot = [], helm(180, 2) + [0, .004, 0]
    put(K.xform(K.lathe('M cable collar', [(0, -.010), (.030, -.010), (.034, -.006), (.034, .012), (.028, .020), (0, .020)], 24), croot + [0, .002, 0], [0, 1, -.18]), 'steel', 'head')
    rng = np.random.default_rng(3)
    for i in range(11):
        a = 2 * np.pi * i / 10 if i < 10 else 0
        r = .019 if i < 10 else 0
        o = croot + [r * math.cos(a), .016, r * math.sin(a)]
        L = rng.uniform(.30, .44)
        sx = r * math.cos(a) * 2.2 + rng.normal(0, .006)
        P = G.catmull([o, o + [sx * .4, .045, .004], o + [sx, .082, -.055], o + [sx * 1.3, .088, -L * .5], o + [sx * 1.5, .072 + rng.normal(0, .01), -L]], 26)
        c = G.tube(f'Cable {i}', P, .0058 if i % 3 else .0072, 7)
        c.data.materials.append(m['rubber'])
        tip = K.xform(K.lathe('Cable tip', [(0, -.004), (.0085, -.004), (.0085, .016), (.005, .022), (0, .022)], 10), P[-1], P[-1] - P[-2])
        tip.data.materials.append(m['brass' if i % 2 else 'steel'])
        cables += [(c, P), (tip, P)]

    # ---- bones ----------------------------------------------------------
    cb = croot + [0, .016, 0]
    hch = [f.chain(f'cable_{i + 1}', 'head', [cb + [x * .3, 0, 0], cb + [x * .9, .066, -.03], cb + [x * 1.2, .085, -.13], cb + [x * 1.35, .080, -.25], cb + [x * 1.4, .070, -.39]], kind='hair', stiff=.10, damp=.90, radius=.018, gravity=1.0, ring='cable', order=i) for i, x in enumerate((-.045, 0, .045))]
    for k in 'lr':
        base, y, z, x, LL, bone = blades[k]
        f.sk.add(f'blade_{k}', bone, base + y * LL * .16, base + y * LL * .36, z)
        f.sk.add(f'blade_tip_{k}', f'blade_{k}', base + y * LL * .17, base + y * LL * .37, z)
        f.sockets[f'blade_{k}'] = bone
    f.sockets['tether'] = 'upperarm_l'
    f.finish_rig()
    for k in 'lr':
        base, y, z, x, LL, bone = blades[k]
        for nm, y0, L_, w_, t_, bn in ((f'Blade {k}', LL * .16, .250, .036, .0042, f'blade_{k}'), (f'Blade tip {k}', LL * .17, .245, .031, .0030, f'blade_tip_{k}')):
            o = blade_mesh(nm, 0, L_, w_, t_, .10 if 'tip' in nm else .012)
            o.data.materials.append(m['blade'])
            K.uv_box(o)
            K.xform(o, base + y * y0, y, z if np.dot(np.cross(y, z), x) > 0 else -z)
            f.add(o, 'gear', bn, 'metal')

    # ---- undersuit and assembly ----------------------------------------
    dom = f.dom
    left = {f'{n}_{i}_l' for n in rig.FINGERS for i in (1, 2, 3)} | {'hand_l', 'lowerarm_l', 'lowerarm_twist_l', 'upperarm_l'}
    keep, ku = [], []
    foot = {f'foot_{k}' for k in 'lr'} | {f'ball_{k}' for k in 'lr'}
    for q, u in zip(f.F, f.FU):
        d = dom[q[0]]
        z = co[q][:, 2].mean()
        if d in left or d in ('head', 'neck') or d.startswith('ball') or (d.startswith('foot') and z < .06):
            continue
        keep.append(q), ku.append(u)
    used = np.unique(np.concatenate([np.array(q) for q in keep]))
    lut = np.full(len(co), -1)
    lut[used] = np.arange(len(used))
    suit = bl.mesh('Suit', co[used], [lut[q].tolist() for q in keep], f.uv, ku, [m['suit']])
    f.add(suit, 'outfit', f.W[used], 'rubber')
    for o, bone, node, detail in todo:
        if bone == 'body':
            f.add(o, 'outfit', f.w_body(bl.coords(o), faces(o), 4), detail)
        else:
            f.add(o, 'gear', bone, detail, node=node)
    for o, named in eyes:
        f.add(o, 'eye', 'head', 'none', named=named)
    for o, P in cables:
        c = bl.coords(o)
        if not o.data.uv_layers:
            K.uv_box(o)
        v = np.clip(np.linalg.norm(c - cb, axis=1) / .44, 0, 1) * (c[:, 1] > cb[1] - .004)
        f.add(o, 'gear', f.w_chain(np.interp(c[:, 0], [-.05, 0, .05], [0, .5, 1]), v, hch, [0, .5, 1], f.w_rigid(len(c), 'head')), 'rubber')
    f.meta = dict(tint='#d8561a', weapon='blades', emissive=['gear', 'eye'], blade_travel=[.215, .195], rigid=True)
    return f
