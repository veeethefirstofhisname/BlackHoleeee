"""The animation workshop: a turntable stage in a working loft, ringed by four physical workstations.

Blender axes, metres. Stage top is z = 0, workshop floor z = FLOOR. The default gameplay camera sits at -Y looking +Y.
usage: arena.py [--preview name,name] [--bake] ; geometry is grouped so each group bakes to one sheet.
"""
import argparse
import json
import math
import sys
import time

sys.path.insert(0, __file__.rsplit('/', 1)[0])
import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

import art
import bl
import garment as G
import kit as K
import mats as M
from paths import ASSETS, PH, WORK
from rig import unit, UP

R, FLOOR = 5.85, -1.15
X0, X1, Y0, Y1, TOP = -15.0, 15.0, -14.0, 14.5, 7.2
STATIONS = {                                              # where each fighter waits, facing the stage camera
    'outlaw': dict(pos=(-9.4, 6.9), yaw=128), 'ronin': dict(pos=(9.3, 7.0), yaw=-128),
    'hunter': dict(pos=(10.2, -5.6), yaw=-52), 'tempest': dict(pos=(-10.2, -5.8), yaw=52)}


class Stage:
    def __init__(self):
        self.groups, self.cache, self.glows, self.nodes = {}, {}, {}, {}

    def put(self, o, group, node=None):
        o['group'] = group
        if node:
            o['node'] = node
            self.nodes.setdefault(node, []).append(o)
        self.groups.setdefault(group, []).append(o)
        return o

    def prop(self, name, loc, rot=0, scale=1.0, group='room', tilt=(0, 0), node=None, ratio=None, pick=None, anchor='bottom'):
        """Instance a CC0 Poly Haven prop, standing on `loc`."""
        key = (name, pick)
        if key not in self.cache:
            before = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=str(PH / 'models' / name / f'{name}.gltf'))
            new = [o for o in bpy.data.objects if o not in before]
            ms = [o for o in new if o.type == 'MESH' and (pick is None or any(p in o.name for p in pick.split('|')))]
            bpy.context.view_layer.update()
            for o in ms:
                o.data = o.data.copy()
                o.data.transform(o.matrix_world)
                o.parent = None
                o.matrix_world = Matrix.Identity(4)
            for o in new:
                if o not in ms:
                    bpy.data.objects.remove(o)
            src = bl.join(ms, name) if len(ms) > 1 else ms[0]
            while len(src.data.uv_layers) > 1:
                src.data.uv_layers.remove(src.data.uv_layers[-1])
            src.data.uv_layers[0].name = 'UVMap'
            tris = sum(len(p.vertices) - 2 for p in src.data.polygons)
            want = ratio or min(1.0, 5200 / max(tris, 1))
            if want < .98:
                m = src.modifiers.new('d', 'DECIMATE')
                m.ratio = want
                bl.apply_modifiers(src)
            c = bl.coords(src)
            lo, hi = c.min(0), c.max(0)
            org = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2] if anchor == 'bottom' else hi[2] if anchor == 'top' else (lo[2] + hi[2]) / 2])
            bl.set_coords(src, c - org)
            src['size'] = (hi - lo).tolist()
            for coll in list(src.users_collection):
                coll.objects.unlink(src)
            self.cache[key] = src
        src = self.cache[key]
        o = bl.link(bpy.data.objects.new(name, src.data.copy()))
        o.data.transform(Matrix.Translation(Vector(loc)) @ Matrix.Rotation(math.radians(rot), 4, 'Z') @ Matrix.Rotation(math.radians(tilt[0]), 4, 'X') @ Matrix.Rotation(math.radians(tilt[1]), 4, 'Y') @ Matrix.Diagonal((scale, scale, scale, 1)))
        return self.put(o, group, node)

    def size(self, name, pick=None):
        return self.cache[name, pick]['size']

    def glow(self, o, color, strength, name='warm', node=None):
        m = bpy.data.materials.get('glow_' + name)
        if not m:
            m = bpy.data.materials.new('glow_' + name)
            m.use_nodes = True
            p = bl.principled(m)
            p.inputs['Base Color'].default_value = (0, 0, 0, 1)
            p.inputs['Emission Color'].default_value = (*color, 1)
            p.inputs['Emission Strength'].default_value = strength
            m['color'], m['strength'] = list(color), strength
        o.data.materials.clear()
        o.data.materials.append(m)
        o['glow'] = name
        if node:
            o['node'] = node
        self.glows.setdefault((name, node), []).append(o)
        return o


def mat(o, m):
    o.data.materials.clear()
    o.data.materials.append(m)
    if o.name.startswith(('beam', 'plank', 'stave', 'step', 'mini', 'deck', 'plate', 'batten', 'tatami', 'heri', 'barn', 'trolley', 'mat', 'inkstone', 'gear', 'crt', 'box')):
        o.data.set_sharp_from_angle(angle=math.radians(24))
    if not o.data.uv_layers:
        K.uv_box(o)
    return o


def at(o, loc=(0, 0, 0), rot=(0, 0, 0)):
    o.data.transform(Matrix.Translation(Vector(loc)) @ Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[1], 4, 'Y') @ Matrix.Rotation(rot[0], 4, 'X'))
    return o


def tiled(name, tex, size, tint=(1, 1, 1), rough=1.0):
    """Runtime-friendly PBR: colour, normal and ARM textures tiled in metres."""
    m = M.Mat(name)
    N = m.N
    v = m.scaled(1 / size)
    c = N.tex(M.f(tex, 'diff'), True, v).outputs[0]
    if tint != (1, 1, 1):
        c = N.mix(1.0, c, (*tint, 1), 'MULTIPLY')
    arm = N.new('ShaderNodeSeparateColor', {'Color': N.tex(M.f(tex, 'arm'), False, v)})
    m.nor = N.new('ShaderNodeNormalMap', {'Color': N.tex(M.f(tex, 'nor'), False, v)}).outputs[0]
    m.out(c, N.math('MULTIPLY', arm.outputs[1], rough, clamp=True), arm.outputs[2])
    m.m['tile'] = json.dumps(dict(tex=tex, size=size, tint=tint, rough=rough))
    return m.m


def picture(name, path, rough=.8, emit=0.0):
    m = M.Mat(name)
    c = m.N.tex(path, True, m.uv).outputs[0]
    return m.out(c, rough, emit=c if emit else None, emit_strength=emit)


def pane(name, w, h, m, loc, rot=0, tilt=0, sub=(1, 1), bend=0.0):
    """Upright rectangle facing -Y before rotation, UV 0..1."""
    nu, nv = sub[0] + 1, sub[1] + 1
    P = np.array([[[(i / (nu - 1) - .5) * w, bend * math.sin(math.pi * i / (nu - 1)), (j / (nv - 1) - .5) * h] for j in range(nv)] for i in range(nu)])
    o = G.grid(name, P, uv=(np.linspace(0, 1, nu), np.linspace(0, 1, nv)))
    if o.data.polygons[0].normal[1] > 0:
        o.data.flip_normals()
    at(o, loc, (tilt, 0, math.radians(rot)))
    return mat(o, m)


def pipe(pts, r, m, sides=8, closed=False, n=None):
    P = np.array(pts, float)
    return mat(G.tube('pipe', G.catmull(P, n, closed) if n else P, r, sides, closed=closed), m)


def beam(a, b, w, h, m, up=(0, 0, 1)):
    a, b = np.array(a, float), np.array(b, float)
    L = np.linalg.norm(b - a)
    o = K.box('beam', (w, L, h), min(w, h) * .06, 1)
    return mat(K.xform(o, (a + b) / 2, b - a, up), m)


def build(S):
    warm, amber = (1.0, .72, .42), (1.0, .55, .22)
    m = dict(
        brick=tiled('brick', 'large_red_bricks', 2.6, (.40, .36, .36)), painted=tiled('painted_brick', 'painted_worn_brick', 2.4, (.46, .47, .46)),
        concrete=tiled('concrete', 'concrete_floor_worn_02', 3.4, (.50, .47, .45)), planks=tiled('ceiling', 'dark_wooden_planks', 2.6, (.50, .44, .40)),
        stage=tiled('stage_top', 'old_wooden_floor_02', 2.1, (.66, .60, .56), .92),
        timber=tiled('timber', 'rough_wood', 1.6, (.46, .38, .32)), iron=tiled('iron', 'rusty_metal_02', 1.4, (.34, .34, .36), .9), corr=tiled('corrugated', 'corrugated_iron_03', 1.8, (.52, .50, .50)),
        ply=tiled('ply', 'plywood', 1.3, (.72, .64, .54)), steel=M.metal('Set steel', '#8f9296', '#3d4045', .38, .6, rust=.2), brass=M.metal('Set brass', '#b98d44', '#54380f', .30, .7),
        black=M.paint('Set black enamel', '#17181b', '#6d6a64', '#77797d', .45, chips=.45, coat=.2), red=M.paint('Set red enamel', '#8c1d18', '#c0a274', '#77797d', .4, chips=.55),
        canvas=M.cloth('Set canvas', 'hessian_230', .35, '#3d3a30', '#8f876c', .95, dusty=.2, hem=(-1, 3), strokes=.4), leather=M.leather('Set bag leather', 'brown_leather', .5, '#1f0b07', '#6d2c1a', .5, wear=.8),
        rope=M.cloth('Set rope', 'hessian_380', .07, '#4d3e28', '#a98f62', .95, dusty=0), rubber=M.flat('Set rubber', '#121214', .7, scale=50), plaster=M.flat('Set plaster', '#b5aa98', .85, noise=.15, scale=14, bump=.3),
        clay=M.flat('Set clay', '#9a5a3c', .72, noise=.18, scale=26, bump=.45), paperw=M.cloth('Set paper', 'rough_linen', .3, '#a89c82', '#ded3b8', .95, dusty=0, strokes=.1), tatami=M.cloth('Set tatami', 'hessian_380', .10, '#6b6436', '#b8ab6c', .95, dusty=0, strokes=.25),
        ink=M.flat('Set ink lacquer', '#0d0c0f', .18, coat=1.0), stone=tiled('stone', 'clay_plaster', 1.6, (.50, .56, .58)), copper=M.metal('Set copper', '#a8613a', '#3c2014', .34, .6, rust=.25, rust_col=('#123b36', '#3f8a78')), glass=M.flat('Set tank glass', '#1b4a55', .06, coat=1.0, noise=.1),
        cream=M.paint('Set cream enamel', '#b9ae92', '#5a4a34', '#77797d', .42, chips=.45), wax=M.flat('Set white plastic', '#c9c4b8', .5, noise=.08))

    # ------------------------------------------------------------------ shell
    sh = lambda o: S.put(o, 'shell')

    def wall(a, b, z0, z1, mt, holes=()):
        """Vertical wall from a to b (xy), with rectangular openings (s0, s1, z0, z1) in metres."""
        a, b = np.array([*a, 0.]), np.array([*b, 0.])
        L, d = np.linalg.norm(b - a), unit(b - a)
        sx = sorted({0, L, *[h[0] for h in holes], *[h[1] for h in holes], *np.arange(1.5, L, 1.5)})
        sz = sorted({z0, z1, *[h[2] for h in holes], *[h[3] for h in holes], *np.arange(z0 + 1.5, z1, 1.5)})
        V, F, UV = [], [], []
        for i in range(len(sx) - 1):
            for j in range(len(sz) - 1):
                cx, cz = (sx[i] + sx[i + 1]) / 2, (sz[j] + sz[j + 1]) / 2
                if any(h[0] < cx < h[1] and h[2] < cz < h[3] for h in holes):
                    continue
                k = len(V)
                for s, z in ((sx[i], sz[j]), (sx[i + 1], sz[j]), (sx[i + 1], sz[j + 1]), (sx[i], sz[j + 1])):
                    V.append(a + d * s + [0, 0, z]), UV.append((s, z))
                F.append((k, k + 1, k + 2, k + 3))
        o = bl.mesh('wall', V, F, np.array(UV), F, [mt])
        G.clean(o)
        c = np.array([0, 0, 1.5])
        if np.mean([p.normal.dot(Vector(c - np.array(p.center))) for p in o.data.polygons]) < 0:
            o.data.flip_normals()
        return sh(o)

    def floor(x0, x1, y0, y1, z, mt, up=True, step=1.4):
        xs, ys = np.linspace(x0, x1, int((x1 - x0) / step) + 2), np.linspace(y0, y1, int((y1 - y0) / step) + 2)
        P = np.array([[[x, y, z] for y in ys] for x in xs])
        o = G.grid('floor', P, uv=(xs - x0, ys - y0), mats=[mt])
        if (o.data.polygons[0].normal[2] > 0) != up:
            o.data.flip_normals()
        return sh(o)
    floor(X0, X1, Y0, Y1, FLOOR, m['concrete'])
    floor(X0, X1, Y0, Y1, TOP, m['planks'], False)
    wall((X0, Y1), (X1, Y1), FLOOR, TOP, m['brick'])
    win = [(3.0 + 5.2 * i, 7.4 + 5.2 * i, .9, 5.9) for i in range(5)]
    wall((X0, Y0), (X0, Y1), FLOOR, TOP, m['painted'], win)
    wall((X1, Y0), (X1, Y1), FLOOR, TOP, m['brick'])
    wall((X0, Y0), (X1, Y0), FLOOR, TOP, m['painted'])
    # factory windows: steel mullions, dirty glass lit by dusk
    dusk = np.array([1.0, .50, .26])
    for a, b, z0, z1 in win:
        y0, y1 = Y0 + a, Y0 + b
        for k in range(6):
            y = y0 + (y1 - y0) * k / 5
            sh(beam((X0 + .02, y, z0), (X0 + .02, y, z1), .05, .09, m['iron'], (1, 0, 0)))
        for k in range(6):
            z = z0 + (z1 - z0) * k / 5
            sh(beam((X0 + .02, y0, z), (X0 + .02, y1, z), .09, .05, m['iron']))
        n = 5
        for i in range(n):
            for j in range(n):
                q = pane('glass', (y1 - y0) / n * .97, (z1 - z0) / n * .97, m['glass'], (X0 - .02, y0 + (y1 - y0) * (i + .5) / n, z0 + (z1 - z0) * (j + .5) / n), 90)
                r = np.random.default_rng(int(a * 100) + i * 7 + j)
                S.glow(q, tuple((dusk * (1 - j / n) + np.array([.22, .30, .55]) * (j / n)) * 1.0), 1.5, f'dusk{j}')
        sh(beam((X0 + .10, y0 - .12, z0 - .06), (X0 + .10, y1 + .12, z0 - .06), .34, .12, m['timber']))
    # columns, trusses, ducts
    for x in (-9.9, 9.9):
        for y in (-11.5, 0.0 if False else 11.6):
            sh(beam((x, y, FLOOR), (x, y, TOP), .34, .34, m['timber'], (0, 1, 0)))
    for y in (-9.5, -4.0, 1.5, 7.0):
        sh(beam((X0, y, TOP - 1.25), (X1, y, TOP - 1.25), .16, .20, m['iron']))
        sh(beam((X0, y, TOP - .12), (X1, y, TOP - .12), .16, .20, m['iron']))
        for k in range(12):
            x = X0 + 2.5 * k
            sh(beam((x, y, TOP - 1.2), (x + 1.25, y, TOP - .2), .07, .07, m['iron'], (0, 1, 0)))
            sh(beam((x + 1.25, y, TOP - .2), (x + 2.5, y, TOP - 1.2), .07, .07, m['iron'], (0, 1, 0)))
    sh(pipe(np.linspace((X1 - 1.6, Y0 + .6, 5.5), (X1 - 1.6, Y1 - .6, 5.5), 30), .34, m['steel'], 16))
    for y in np.arange(Y0 + 2, Y1, 2.6):
        sh(mat(K.xform(K.lathe('collar', [(.33, -.05), (.375, -.05), (.375, .05), (.33, .05)], 20, cap=False), (X1 - 1.6, y, 5.5), (0, 1, 0)), m['iron']))
    for x, z in ((-11, 3.2), (-6.2, 4.6), (7.0, 4.4), (11.6, 3.0)):
        sh(pipe([(x, Y1 - .16, FLOOR), (x, Y1 - .16, z), (x + 1.4, Y1 - .16, z + .5), (x + 1.4, Y1 - .16, TOP)], .055, m['copper'], 8))

    # ------------------------------------------------------------------ stage
    st = lambda o, node=None: S.put(o, 'stage', node)
    nr, na = 14, 120
    rr = np.linspace(0, 1, nr) ** .9 * (R - .24)
    P = np.array([[[r * math.cos(a), r * math.sin(a), 0] for a in np.linspace(0, 2 * np.pi, na, endpoint=False)] for r in rr[1:]])
    V = [(0, 0, 0)] + [tuple(q) for ring in P for q in ring]
    F = [(0, 1 + i, 1 + (i + 1) % na) for i in range(na)] + [(1 + (j) * na + i, 1 + (j + 1) * na + i, 1 + (j + 1) * na + (i + 1) % na, 1 + j * na + (i + 1) % na) for j in range(nr - 2) for i in range(na)]
    top = bl.mesh('StageTop', V, F, np.array(V)[:, :2], F, [m['stage']])
    if top.data.polygons[0].normal[2] < 0:
        top.data.flip_normals()
    S.put(top, 'top')
    st(mat(K.xform(K.lathe('kerb', [(R - .24, .0), (R - .235, .018), (R - .06, .022), (R - .03, .008), (R - .03, -.10), (R - .24, -.10)], 128, cap=False), (0, 0, 0), (0, 0, 1), (0, 1, 0)), m['brass']))
    # rotating gear ring with degree teeth
    teeth = 180
    prof = []
    for k in range(teeth * 2):
        a = 2 * np.pi * k / (teeth * 2)
        q = R + (.115 if k % 2 else .055)
        prof.append((q * math.cos(a), q * math.sin(a)))
    gear = K.extrude('gear', prof, .10, 0)
    st(mat(at(gear, (0, 0, -.17)), m['steel']), 'turntable')
    st(mat(K.xform(K.lathe('drum', [(R - .10, -.24), (R + .02, -.24), (R + .02, -.38), (R - .10, -.38)], 96, cap=False), (0, 0, 0), (0, 0, 1), (0, 1, 0)), m['red']), 'turntable')
    for k in range(48):
        a = 2 * np.pi * k / 48
        st(mat(K.xform(K.bolt('bolt', .028, .03), ((R + .03) * math.cos(a), (R + .03) * math.sin(a), -.31), (math.cos(a), math.sin(a), 0), (0, 0, 1)), m['brass']), 'turntable')
    # timber skirt and marquee bulbs
    n = 44
    for k in range(n):
        a = 2 * np.pi * (k + .5) / n
        w = 2 * np.pi * (R - .12) / n * .96
        o = K.box('stave', (w, .05, abs(FLOOR) - .40), .008, 1)
        st(mat(K.xform(o, ((R - .12) * math.cos(a), (R - .12) * math.sin(a), (FLOOR - .40) / 2), (math.cos(a), math.sin(a), 0), (0, 0, 1)), m['timber' if k % 7 else 'red']))
    for z in (FLOOR + .10, -.46):
        st(mat(K.xform(K.lathe('hoop', [(R - .10, z - .035), (R - .07, z - .035), (R - .07, z + .035), (R - .10, z + .035)], 96, cap=False), (0, 0, 0), (0, 0, 1), (0, 1, 0)), m['iron']))
    nb = 72
    for k in range(nb):
        a = 2 * np.pi * (k + .5) / nb
        d = np.array([math.cos(a), math.sin(a), 0])
        st(mat(K.xform(K.lathe('socket', [(0, 0), (.026, 0), (.024, .03), (0, .03)], 10), d * (R - .09) + [0, 0, -.55], d), m['brass']))
        S.glow(K.xform(K.lathe('bulb', [(0, .028), (.016, .030), (.027, .050), (.026, .066), (.014, .080), (0, .083)], 10), d * (R - .09) + [0, 0, -.55], d), warm, 9, 'marquee')
    # two sets of steps
    for a in (math.radians(-66), math.radians(-114)):
        d, s = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0])
        for k in range(4):
            z = -.02 - .28 * k - .14
            st(mat(K.xform(K.box('step', (1.1, .32, .05), .008, 1), d * (R + .26 + .30 * k) + [0, 0, z], d, (0, 0, 1)), m['timber']))
        for e in (-.5, .5):
            st(beam(d * (R + .08) + s * e + [0, 0, -.08], d * (R + 1.42) + s * e + [0, 0, FLOOR + .05], .05, .20, m['iron']))

    # scaffold wall round the back of the stage, padded on the inside
    sc = lambda o, node=None: S.put(o, 'scaffold', node)
    rin, rout = R + .10, R + 1.25
    A = np.radians(np.linspace(40, 140, 9))
    tube_ = .032
    for i, a in enumerate(A):
        d = np.array([math.cos(a), math.sin(a), 0])
        for r in (rin + .10, rout):
            sc(pipe([d * r + [0, 0, FLOOR], d * r + [0, 0, 2.7 if r > rin + .2 else 1.62]], tube_, m['steel'], 9))
            for z in (-.45, .62, 1.55):
                sc(mat(K.xform(K.cyl('coupler', .052, .075, .008, 10), d * r + [0, 0, z], (0, 0, 1)), m['iron']))
        for z in (.62, 1.55):
            sc(pipe([d * (rin + .02) + [0, 0, z], d * (rout + .14) + [0, 0, z]], tube_, m['steel'], 8))
        if i:
            b = A[i - 1]
            e = np.array([math.cos(b), math.sin(b), 0])
            for r, z in ((rin + .10, 1.55), (rin + .10, .62), (rout, .62), (rout, 1.55), (rout, 2.62), (rin + .10, -.45)):
                sc(pipe([e * r + [0, 0, z + .035], d * r + [0, 0, z + .035]], tube_, m['steel'], 8))
            if i % 2:
                sc(pipe([e * rout + [0, 0, .62], d * rout + [0, 0, 2.62]], tube_ * .8, m['steel'], 7))
            mid = unit(d + e)
            L = np.linalg.norm(d - e)
            for q in range(4):
                r = rin + .22 + .26 * q
                sc(mat(K.xform(K.box('plank', (L * r * 1.03, .24, .038), .006, 1), mid * r * math.cos((a - b) / 2) + [0, 0, 1.63 + .004 * (q % 2)], mid, (0, 0, 1)), m['ply']))
            # quilted crash pad
            nu, nv = 9, 9
            P = np.zeros((nu, nv, 3))
            for u in range(nu):
                g = b + (a - b) * (.02 + .96 * u / (nu - 1))
                for v in range(nv):
                    puff = .085 * abs(math.sin(math.pi * u / (nu - 1) * 2)) ** .6 * abs(math.sin(math.pi * v / (nv - 1) * 3)) ** .6
                    r = rin - .01 - puff
                    P[u, v] = [r * math.cos(g), r * math.sin(g), .12 + 1.42 * v / (nv - 1)]
            pad = G.grid('pad', P)
            if np.dot(np.array(pad.data.polygons[20].normal), mid) > 0:
                pad.data.flip_normals()
            G.shell(pad, .05, .008, 1, even=False)
            sc(mat(pad, m['canvas' if i % 2 else 'leather']))
            for v in (.33, .67):
                sc(pipe([[(rin - .02) * math.cos(g), (rin - .02) * math.sin(g), .12 + 1.42 * v] for g in np.linspace(b, a, 6)], .012, m['rope'], 6))
    # miniature city on the scaffold deck: this is what the camera sees over their shoulders
    rng = np.random.default_rng(12)
    for k in range(40):
        a = math.radians(rng.uniform(43, 137))
        r = rng.uniform(rin + .30, rout - .10)
        h = rng.uniform(.16, .62) * (1.2 if r > rin + .7 else .7)
        w = rng.uniform(.10, .22)
        o = K.box('mini', (w, w * rng.uniform(.8, 1.4), h), .004, 1)
        sc(mat(at(o, (r * math.cos(a), r * math.sin(a), 1.655 + h / 2), (0, 0, a + rng.uniform(-.2, .2))), m[['ply', 'cream', 'plaster', 'red', 'black'][k % 5]]))
        if k % 3 == 0:
            sc(mat(at(K.cyl('tank', .035, .07, .004, 10), (r * math.cos(a), r * math.sin(a), 1.69 + h), (math.pi / 2, 0, 0)), m['copper']))
        for q in range(rng.integers(1, 5)):
            zz = 1.70 + rng.uniform(.1, .9) * (h - .06)
            wd = K.box('miniwin', (.022, .006, .030), 0, 1)
            S.glow(at(wd, ((r - w * .72) * math.cos(a) - rng.uniform(-.05, .05) * math.sin(a), (r - w * .72) * math.sin(a) + rng.uniform(-.05, .05) * math.cos(a), zz), (0, 0, a + math.pi / 2)), amber, 6, 'mini')

    # ------------------------------------------------------------------ screen, sign, projector
    ro = lambda o, node=None: S.put(o, 'room', node)
    sw, shh, sz = 7.4, 4.0, 2.86
    y = Y1 - 1.15
    scr = pane('Screen', sw, shh, m['wax'], (0, y, sz), 0, 0, (12, 6), .10)
    scr['node'] = 'screen'
    S.nodes['screen'] = [scr]
    scr['keep'] = True
    for a_, b_ in (((-sw / 2 - .12, y + .04, sz - shh / 2 - .1), (-sw / 2 - .12, y + .04, sz + shh / 2 + .1)), ((sw / 2 + .12, y + .04, sz - shh / 2 - .1), (sw / 2 + .12, y + .04, sz + shh / 2 + .1)), ((-sw / 2 - .2, y + .04, sz + shh / 2 + .12), (sw / 2 + .2, y + .04, sz + shh / 2 + .12)), ((-sw / 2 - .2, y + .04, sz - shh / 2 - .12), (sw / 2 + .2, y + .04, sz - shh / 2 - .12))):
        ro(beam(a_, b_, .16, .20, m['black'], (0, 1, 0)))
    for x in np.linspace(-sw / 2, sw / 2, 12):
        for s in (1, -1):
            ro(pipe([(x, y, sz + s * (shh / 2 - .02)), (x, y + .02, sz + s * (shh / 2 + .12))], .009, m['rope'], 5))
    for x in (-sw / 2 - .12, sw / 2 + .12):
        ro(beam((x, y + .10, FLOOR), (x, y + .10, sz - shh / 2), .14, .14, m['timber'], (0, 1, 0)))
        ro(pipe([(x, y, sz + shh / 2 + .1), (x, y, TOP - 1.2)], .014, m['steel'], 6))
    # FRAMEBREAK: channel letters on a film-strip board, the second word knocked off its line
    f = bpy.data.fonts.load(str(WORK / 'fonts' / 'Anton.ttf'))

    def word(t, x, z, tilt, face, edge, size=1.50):
        off = 0
        for ch in t:
            for part in ('body', 'face'):
                c = bpy.data.curves.new('L', 'FONT')
                c.body, c.font, c.size = ch, f, size
                c.extrude = .11 if part == 'body' else .012
                c.bevel_depth, c.bevel_resolution = (.012, 1) if part == 'body' else (.0, 0)
                c.offset = 0 if part == 'body' else -.035
                c.resolution_u = 6
                o = bl.link(bpy.data.objects.new('L', c))
                bpy.context.view_layer.update()
                me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
                w = max((v.co.x for v in me.vertices), default=0)
                bpy.data.objects.remove(o)
                q = bl.link(bpy.data.objects.new('Letter ' + ch, me))
                G.clean(q, 1e-4)
                q.data.transform(Matrix.Translation((off, 0, .135 if part == 'face' else 0)))
                q.data.transform(Matrix.Translation(Vector((x, Y1 - .62, z))) @ Matrix.Rotation(math.radians(tilt), 4, 'Y') @ Matrix.Rotation(math.pi / 2, 4, 'X'))
                if part == 'body':
                    ro(mat(q, edge))
                else:
                    S.glow(q, *face)
            off += w - 0 + .085
        return off
    zc = 5.42
    ro(beam((-4.7, Y1 - .42, zc + .56), (4.9, Y1 - .42, zc + .56), .14, .10, m['black']))
    ro(beam((-4.7, Y1 - .42, zc - .12), (4.9, Y1 - .42, zc - .12), .14, .10, m['black']))
    wa = word('FRAME', -4.55, zc - .28, 0, ((1.0, .80, .54), 4.2, 'sign_a'), m['cream'])
    wb = word('BREAK', -4.55 + wa + .30, zc - .20, 3.4, ((1.0, .16, .07), 5.0, 'sign_b'), m['red'])
    for k in range(30):
        x = -4.85 + 9.9 * k / 29
        for z in (zc + 1.24, zc - .48):
            ro(mat(K.xform(K.lathe('socket', [(0, 0), (.034, 0), (.030, .035), (0, .035)], 10), (x, Y1 - .55, z), (0, -1, 0)), m['brass']))
            S.glow(K.xform(K.lathe('bulb', [(0, .033), (.020, .036), (.033, .060), (.030, .080), (.015, .096), (0, .099)], 10), (x, Y1 - .55, z), (0, -1, 0)), warm, 7, 'signbulb')
    for z in (zc + 1.24, zc - .48):
        ro(beam((-5.0, Y1 - .50, z), (5.2, Y1 - .50, z), .10, .12, m['black']))
    # projector on a tall crate stack in front
    py = -10.4
    S.prop('wooden_crate_02', (.0, py, FLOOR), 90, 1.25)
    h = S.size('wooden_crate_02')[2] * 1.25
    S.prop('wooden_crate_02', (.04, py, FLOOR + h), 94, 1.1)
    h += S.size('wooden_crate_02')[2] * 1.1
    S.prop('wooden_crate_01', (.0, py, FLOOR + h), 3, 1.3)
    h += S.size('wooden_crate_01')[2] * 1.3
    pr = S.prop('filmstrip_projector_8mm', (0, py, FLOOR + h), 180, 1.9, ratio=.6)
    S.meta['projector'] = [0, py + .55, FLOOR + h + .42]

    # ------------------------------------------------------------------ lamps over the stage
    lamps = []
    for k, (x, y_, z) in enumerate(((-3.3, 1.9, 3.75), (3.3, 1.9, 3.75), (-3.1, -2.4, 4.0), (3.1, -2.4, 4.0), (0, 3.9, 3.9))):
        o = S.prop('hanging_industrial_lamp', (x, y_, z), 40 * k, 1.35, 'lamps', node=f'lamp_{k + 1}', anchor='top' if False else 'bottom')
        top_z = z + S.size('hanging_industrial_lamp')[2] * 1.35
        c = pipe([(x, y_, top_z - .02), (x, y_, TOP - 1.2)], .010, m['rubber'], 6)
        S.put(c, 'lamps', f'lamp_{k + 1}')
        S.glow(at(K.lathe('bulb', [(0, -.06), (.05, -.05), (.075, .0), (.05, .06), (0, .07)], 14), (x, y_, z + .16), (math.pi / 2, 0, 0)), warm, 16, 'lamp', f'lamp_{k + 1}')
        lamps.append([x, y_, z, TOP - 1.2])
    S.meta['lamps'] = lamps
    # theatre spots on the front truss: these are the real-time key and rim
    for s, yy, zz in ((-1, -6.6, 5.4), (1, -6.6, 5.4), (-1, 7.6, 5.2), (1, 7.6, 5.2)):
        p = np.array([s * 4.6, yy, zz])
        d = unit(np.array([0, 0, .8]) - p)
        ro(mat(K.xform(K.lathe('spot', [(0, -.30), (.13, -.30), (.17, -.22), (.17, .06), (.21, .10), (.21, .30), (.19, .30), (.19, .12), (0, .10)], 20), p, d), m['black']))
        S.glow(K.xform(K.lathe('lens', [(0, .16), (.10, .15), (.18, .125)], 20, cap=False), p, d), (1.0, .82, .60) if yy < 0 else (.62, .78, 1.0), 14, 'spot_warm' if yy < 0 else 'spot_cool')
        ro(pipe([p + [0, 0, .1], [p[0], p[1], TOP - 1.2]], .022, m['steel'], 8))
        for q in range(4):
            a = q * math.pi / 2 + .78
            b1 = np.cross(d, UP); b1 = unit(b1); b2 = np.cross(b1, d)
            e = b1 * math.cos(a) + b2 * math.sin(a)
            ro(mat(K.xform(K.box('barn', (.26, .005, .20), .001, 1), p + d * .38 + e * .25, unit(e + d * .45), unit(d - e * .45)), m['black']))
    # string lights swagged between the columns
    for p0, p1 in (((-9.9, 11.4, 5.1), (0, 9.2, 4.9)), ((0, 9.2, 4.9), (9.9, 11.4, 5.1)), ((-9.9, -11.3, 5.0), (9.9, -11.3, 5.0))):
        t = np.linspace(0, 1, 30)
        P = np.array(p0) + (np.array(p1) - np.array(p0)) * t[:, None] - np.array([0, 0, 1.0]) * (4 * t * (1 - t) * .8)[:, None]
        ro(pipe(P, .009, m['rubber'], 5))
        for q in P[1::3]:
            S.glow(at(K.lathe('bulb', [(0, -.055), (.024, -.045), (.030, -.02), (.016, .01), (0, .012)], 9), q - [0, 0, .02], (math.pi / 2, 0, 0)), warm, 7, 'string')
    stations(S, m)
    clutter(S, m)


def stations(S, m):
    warm = (1.0, .72, .42)
    base = {k: (np.array([*v['pos'], FLOOR]), v['yaw']) for k, v in STATIONS.items()}

    def frame_(k):
        p, yaw = base[k]
        f = unit([-p[0], -p[1], 0])
        return p, f, np.array([-f[1], f[0], 0])           # origin, toward the stage, fighter's left

    # -- OUTLAW: iron, leather and clay
    p, f, l = frame_('outlaw')
    g = 'st_outlaw'
    put = lambda o, node=None: S.put(o, g, node)
    q = lambda a, b, z=0: p + f * a + l * b + [0, 0, z]
    ang = math.degrees(math.atan2(f[1], f[0]))
    put(mat(K.xform(K.box('mat', (3.6, 3.4, .06), .015, 2), q(-.1, 0, .03), f, (0, 0, 1)), m['rubber']))
    for s in (-1, 1):
        put(mat(K.xform(K.box('tape', (.08, 3.2, .004), 0, 1), q(-.1, s * 1.55, .064), f, (0, 0, 1)), m['red']))
    bx = q(.75, 1.25)
    put(beam(bx - f * 1.7 + [0, 0, 0], bx - f * 1.7 + [0, 0, 3.6], .16, .16, m['iron'], (0, 1, 0)))
    put(beam(bx - f * 1.75 + [0, 0, 3.5], bx + f * .28 + [0, 0, 3.5], .14, .18, m['iron']))
    put(beam(bx - f * 1.65 + [0, 0, 2.7], bx - f * .7 + [0, 0, 3.45], .09, .09, m['iron'], tuple(l)))
    prof = [(0, -.62), (.10, -.62), (.165, -.60), (.185, -.54), (.190, -.2), (.194, .2), (.188, .54), (.17, .60), (.10, .62), (0, .62)]
    bag = K.xform(K.lathe('bag', prof, 28), bx + [0, 0, 1.55], (0, 0, 1))
    c = bl.coords(bag)
    c += np.stack([.010 * np.sin(c[:, 2] * 26 + c[:, 0] * 9), .010 * np.cos(c[:, 2] * 21 + c[:, 1] * 11), 0 * c[:, 0]], 1)
    bl.set_coords(bag, c)
    put(mat(bag, m['leather']), 'bag')
    for z in (-.42, -.05, .36):
        put(mat(K.xform(K.lathe('strap', [(.188, -.022), (.200, -.022), (.200, .022), (.188, .022)], 28, cap=False), bx + [0, 0, 1.55 + z], (0, 0, 1)), m['black']), 'bag')
    put(mat(K.xform(K.lathe('tapeband', [(.190, -.10), (.1965, -.10), (.1965, .10), (.190, .10)], 28, cap=False), bx + [0, 0, 1.72], (0, 0, 1)), m['canvas']), 'bag')
    for k in range(4):
        a = k * math.pi / 2
        put(pipe([bx + [.15 * math.cos(a), .15 * math.sin(a), 2.16], bx + [0, 0, 2.52]], .009, m['steel'], 6), 'bag')
    for k in range(22):
        z = 2.52 + k * .042
        o = K.xform(G.tube('link', np.array([[.013 * math.cos(t), .026 * math.sin(t), 0] for t in np.linspace(0, 2 * np.pi, 10, endpoint=False)]), .0055, 5, closed=True), bx + [0, 0, z], (0, 0, 1), (1, 0, 0) if k % 2 else (0, 1, 0))
        put(mat(o, m['steel']), 'bag')
    S.meta['bag'] = [*(bx + [0, 0, 3.42]).tolist()]
    S.prop('WoodenTable_01', q(-1.45, -1.55), ang + 90, 1.05, g)
    th = S.size('WoodenTable_01')[2] * 1.05
    S.prop('bench_vice_01', q(-1.25, -2.05, th), ang + 180, 1.2, g)
    S.prop('metal_toolbox', q(-1.45, -1.1, th), ang + 70, .9, g)
    S.prop('sledgehammer_01', q(-.95, -2.40, .02), ang, 1.0, g, tilt=(-14, 0))
    S.prop('metal_tool_chest', q(-1.55, .35), ang + 90, 1.35, g)
    ch = S.size('metal_tool_chest')[2] * 1.35
    S.prop('boombox', q(-1.5, .35, ch), ang + 82, .9, g)
    S.prop('propane_tank', q(-1.6, 1.75), 0, 1.3, g), S.prop('old_military_compressor', q(-1.9, 2.75), ang + 90, .95, g)
    S.prop('metal_stool_02', q(.2, -2.05), 20, 1.0, g), S.prop('wooden_bucket_01', q(.55, 2.35), 0, .8, g)
    S.prop('industrial_wall_lamp', (-14.9 + .1, 9.6, 2.0), 90, 1.6, g)
    # sculpting stand with a clay study
    sp = q(.15, -1.75, 0)
    put(mat(K.xform(K.cyl('stand', .035, 1.0, .006, 12), sp + [0, 0, .5], (0, 0, 1)), m['steel']))
    for k in range(3):
        a = k * 2.094
        put(pipe([sp + [0, 0, .30], sp + [.34 * math.cos(a), .34 * math.sin(a), 0]], .018, m['steel'], 7))
    put(mat(K.xform(K.cyl('plate', .36, .035, .006, 30), sp + [0, 0, 1.02], (0, 0, 1)), m['ply']))
    clay_fighters(S, g, sp + [0, 0, 1.038], m['clay'], ang)
    for k, (x, y, z, rt) in enumerate(((-14.94, 5.3, 1.2, 90),)):
        put(pane('Poster', 1.0, 1.44, picture('poster0', art.OUT / 'poster_0.png'), (x + .03, y - .8, -.10), 90))
    # -- RONIN: paper, ink and tatami
    p, f, l = frame_('ronin')
    g = 'st_ronin'
    put = lambda o, node=None: S.put(o, g, node)
    q = lambda a, b, z=0: p + f * a + l * b + [0, 0, z]
    ang = math.degrees(math.atan2(f[1], f[0]))
    put(mat(K.xform(K.box('deck', (4.4, 3.9, .16), .012, 1), q(-.35, 0, .08), f, (0, 0, 1)), m['timber']))
    for i in range(2):
        for j in range(4):
            c0 = q(-1.25 + 1.86 * i, -1.62 + 1.08 * j, .185)
            put(mat(K.xform(K.box('tatami', (1.04, 1.82, .05), .008, 2), c0, f, (0, 0, 1)), m['tatami']))
            for s in (-1, 1):
                put(mat(K.xform(K.box('heri', (.035, 1.82, .054), .004, 1), c0 + l * s * .50, f, (0, 0, 1)), m['ink']))
    S.meta['station_lift'] = {'ronin': .21, 'outlaw': .06, 'hunter': .05, 'tempest': .0}
    # hanging paintings on a rope behind, one on its own frame in front as the cutting target
    ps = [art.OUT / f'scroll_{i}.png' for i in range(6)]
    rp = [q(-2.35, b, 3.05) for b in (-2.9, -1.0, 1.0, 2.9)]
    put(pipe(rp, .012, m['rope'], 6, n=20))
    for b in (-2.9, 2.9):
        put(beam(q(-2.35, b, 0), q(-2.35, b, 3.2), .10, .10, m['timber'], tuple(f)))
    for k, b in enumerate((-2.2, -1.1, 0.0, 1.1, 2.2)):
        put(pane('Scroll', .94, 1.88, picture(f'scroll{k}', ps[[4, 1, 0, 2, 3][k]]), q(-2.33 + .02 * (k % 2), b, 2.02), ang + 90, 0, (4, 8), .03 * (-1) ** k))
        for z in (1.07, 2.97):
            put(mat(K.xform(K.cyl('dowel', .017, 1.04, .004, 8), q(-2.33, b, z), l), m['ink']))
    cp = q(1.42, .62)
    S.meta['paper'] = [*(cp + [0, 0, 1.35]).tolist(), ang]
    for s in (-1, 1):
        put(beam(cp + l * s * .62 + [0, 0, .0], cp + l * s * .62 + [0, 0, 2.42], .05, .05, m['timber'], tuple(f)))
    put(beam(cp - l * .72 + [0, 0, 2.38], cp + l * .72 + [0, 0, 2.38], .05, .06, m['timber']))
    pm = picture('scroll5', ps[5])
    whole = pane('Paper', 1.04, 1.96, pm, (0, 0, 0), 0, 0, (8, 16))
    for nm, keep in (('paper_a', 'neg'), ('paper_b', 'pos')):
        h = whole.copy(); h.data = whole.data.copy(); bl.link(h)
        G.cut(h, (0, 0, .06), (.30, 0, 1), keep)
        at(h, tuple(cp + [0, 0, 1.36]), (0, 0, math.radians(ang + 90)))
        put(h, nm)
    bpy.data.objects.remove(whole)
    S.prop('chinese_tea_table', q(-1.1, -1.45, .21), ang + 90, .95, g)
    tz = S.size('chinese_tea_table')[2] * .95 + .21
    S.prop('tea_set_01', q(-1.1, -1.60, tz), ang + 40, .7, g, ratio=.12)
    put(mat(K.xform(K.box('inkstone', (.16, .24, .045), .012, 2), q(-.95, -1.22, tz + .022), f, (0, 0, 1)), m['ink']))
    for k in range(5):
        a = q(-1.15 + .05 * k, -1.18, tz + .012)
        put(pipe([a, a + f * .26 + l * .04 * k], .008, m['timber'], 6)), put(mat(K.xform(K.lathe('bristle', [(0, 0), (.011, .0), (.013, .02), (.006, .05), (0, .062)], 8), a + f * .26 + l * .04 * k, f), m['ink']))
    S.prop('chinese_screen_panels', q(-1.75, 2.45, .16), ang + 60, 1.25, g)
    S.prop('katana_stand_01', q(-1.55, 1.2, .21), ang + 90, 2.2, g), S.prop('antique_ceramic_vase_01', q(-1.9, -2.35, .16), 0, 1.3, g), S.prop('ceramic_vase_03', q(-1.55, -2.50, .16), 0, 1.1, g), S.prop('chinese_stool' if (PH / 'models' / 'chinese_stool').exists() else 'ceramic_pot', q(1.2, -1.9, 0), 0, .9, g)
    for a, b in ((1.55, -2.2), (-.2, 2.35)):                 # andon lanterns
        c0 = q(a, b, 0)
        for sx in (-1, 1):
            for sy in (-1, 1):
                put(beam(c0 + f * .15 * sx + l * .15 * sy, c0 + f * .15 * sx + l * .15 * sy + [0, 0, .88], .024, .024, m['ink'], (1, 0, 0)))
        for z in (.22, .55, .86):
            for u, v in ((f, l), (l, f)):
                for s in (-1, 1):
                    put(beam(c0 + u * .15 * s - v * .16 + [0, 0, z], c0 + u * .15 * s + v * .16 + [0, 0, z], .018, .018, m['ink']))
        S.glow(K.xform(K.box('shade', (.27, .27, .60), .004, 1), c0 + [0, 0, .54], f, (0, 0, 1)), (1.0, .62, .30), 2.6, 'lantern')
    # -- HUNTER: gantry, racks, cold tubes
    p, f, l = frame_('hunter')
    g = 'st_hunter'
    put = lambda o, node=None: S.put(o, g, node)
    q = lambda a, b, z=0: p + f * a + l * b + [0, 0, z]
    ang = math.degrees(math.atan2(f[1], f[0]))
    put(mat(K.xform(K.box('plate', (3.4, 3.4, .05), .008, 1), q(0, 0, .025), f, (0, 0, 1)), m['steel']))
    for s in (-1, 1):
        for t in (-1, 1):
            put(mat(K.xform(K.bolt('b', .05, .03), q(s * 1.5, t * 1.5, .06), (0, 0, 1)), m['iron']))
    # gantry the Hunter drops from
    for s in (-1, 1):
        for t in (-1, 1):
            put(beam(q(-.75 * t - .2, s * 2.05, 0), q(-.2, s * 2.05, 4.1), .12, .12, m['cream'], tuple(l)))
        put(beam(q(-.72, s * 2.05, 1.5), q(.32, s * 2.05, 1.5), .08, .08, m['cream']))
    put(beam(q(-.2, -2.6, 4.2), q(-.2, 2.6, 4.2), .20, .30, m['cream']))
    put(mat(K.xform(K.box('trolley', (.5, .42, .26), .03, 2), q(-.2, .9, 3.95), l, (0, 0, 1)), m['red']))
    for k in range(3):
        put(pipe([q(-.2, .82 + .08 * k, 3.85), q(-.2, .82 + .08 * k, 2.75)], .010, m['steel'], 6))
    put(mat(K.xform(K.lathe('hook block', [(0, -.13), (.09, -.11), (.11, 0), (.09, .11), (0, .13)], 16), q(-.2, .9, 2.68), (0, 0, 1)), m['red']))
    put(pipe([q(-.2, .9, 2.58), q(-.2, .9, 2.48), q(-.10, .9, 2.40), q(-.12, .9, 2.30), q(-.24, .9, 2.29), q(-.31, .9, 2.38)], .024, m['steel'], 8, n=16))
    for k in range(9):
        a = q(-.2, -1.7 + .5 * k * .5, 4.02)
        put(pipe([a, a + [0, 0, -.22 - .10 * math.sin(k * 1.9) ** 2], a + l * .25], .016, m['rubber'], 6, n=10))
    S.prop('steel_frame_shelves_03', q(-2.35, .9), ang + 90, 1.0, g), S.prop('worn_metal_rack', q(-2.2, -1.65), ang + 90, 1.05, g)
    spare_parts(S, g, q, ang, m)
    S.prop('tool_cart', q(-.35, -2.75), ang + 10, 1.0, g), S.prop('television_02', q(-.35, -2.75, S.size('tool_cart')[2]), ang + 96, 1.05, g)
    S.prop('portable_welding_cart', q(-1.05, 2.95), ang + 120, .95, g), S.prop('vintage_radio_transceiver', q(.75, 2.75, .0), ang + 70, .95, g), S.prop('modular_electric_cables', q(1.35, 2.2, .02), ang + 30, .8, g, ratio=.10), S.prop('drill_press_01', q(-2.05, 2.75, 0), ang + 90, 1.5, g, ratio=.08)
    S.prop('metal_trash_can', q(1.2, -2.6), 0, .8, g)
    for b in (-1.2, 1.2):                                    # fluorescent battens on the gantry
        put(mat(K.xform(K.box('batten', (.16, 1.5, .06), .01, 1), q(-.2, b, 4.0) + f * .34, l, (0, 0, 1)), m['cream']))
        S.glow(K.xform(K.cyl('tube', .020, 1.4, .004, 10), q(-.2, b, 3.95) + f * .34, l), (.70, .90, 1.0), 9, 'fluoro')
    scr = K.xform(K.box('crt', (.24, .004, .19), .01, 1), q(-.35, -2.75, S.size('tool_cart')[2] + .25) + f * .185, f, (0, 0, 1))
    S.glow(scr, (.35, 1.0, .55), 1.6, 'crt')
    # -- TEMPEST: basin, brass ring, copper and glass
    p, f, l = frame_('tempest')
    g = 'st_tempest'
    put = lambda o, node=None: S.put(o, g, node)
    q = lambda a, b, z=0: p + f * a + l * b + [0, 0, z]
    ang = math.degrees(math.atan2(f[1], f[0]))
    Rb = 1.75
    put(mat(K.xform(K.lathe('basin', [(Rb - .10, .02), (Rb - .10, .20), (Rb - .06, .235), (Rb + .10, .235), (Rb + .15, .20), (Rb + .18, 0)], 72, cap=False), q(0, 0, 0), (0, 0, 1)), m['stone']))
    put(mat(K.xform(K.lathe('floor', [(0, .015), (Rb - .10, .015)], 48, cap=False), q(0, 0, 0), (0, 0, 1)), m['stone']))
    put(mat(K.xform(K.cyl('dais', .62, .16, .02, 40), q(0, 0, .09), (0, 0, 1)), m['stone']))
    S.meta['pool'] = [*q(0, 0, .135).tolist(), Rb - .10]
    S.meta['station_lift']['tempest'] = .17
    # armillary ring the water runs round
    Rr = 1.28
    rc = q(-.0, 0, 1.38)
    T = np.linspace(0, 2 * np.pi, 80, endpoint=False)
    ringp = np.array([rc + l * Rr * math.cos(t) + UP * Rr * math.sin(t) for t in T])
    put(mat(G.tube('ring', ringp, .030, 10, closed=True), m['brass']), 'water_ring')
    put(mat(G.tube('ring', np.array([rc + l * (Rr + .06) * math.cos(t) + UP * (Rr + .06) * math.sin(t) + f * .05 for t in T]), .012, 7, closed=True), m['copper']), 'water_ring')
    for k in range(24):
        t = 2 * np.pi * k / 24
        d = l * math.cos(t) + UP * math.sin(t)
        put(mat(K.xform(K.lathe('jet', [(0, -.05), (.018, -.05), (.022, 0), (.010, .035), (0, .035)], 9), rc + d * (Rr - .045), -d), m['copper']), 'water_ring')
    S.meta['water_ring'] = [*rc.tolist(), Rr, ang]
    for s in (-1, 1):
        put(beam(q(0, s * (Rr + .22), .1), q(0, s * (Rr + .22), 1.55), .07, .10, m['brass'], tuple(f)))
        put(mat(K.xform(K.cyl('bearing', .075, .12, .01, 18), q(0, s * (Rr + .15), 1.38), l), m['brass']))
    for k, b in enumerate((-2.3, -1.55, 1.55, 2.3)):         # glass columns, lit from below
        c0 = q(-1.75, b, 0)
        hh = [1.9, 2.5, 2.3, 1.7][k]
        put(mat(K.xform(K.cyl('foot', .25, .20, .02, 24), c0 + [0, 0, .10], (0, 0, 1)), m['copper'])), put(mat(K.xform(K.cyl('cap', .24, .12, .02, 24), c0 + [0, 0, hh + .26], (0, 0, 1)), m['copper']))
        S.glow(K.xform(K.cyl('water', .195, hh, .01, 24), c0 + [0, 0, .20 + hh / 2], (0, 0, 1)), (.10, .52, .72), 1.15, 'tank')
        put(pipe([c0 + [0, 0, hh + .3], c0 + [0, 0, hh + .75], c0 - f * .5 + [0, 0, hh + .95], c0 - f * .5 + [0, 0, 4.6]], .045, m['copper'], 9, n=26))
    put(pipe([q(-2.25, -3.0, 3.55), q(-2.25, 3.0, 3.55)], .07, m['copper'], 10)), S.prop('modular_industrial_pipes_01', q(-2.55, 0, .5), ang + 90, 1.25, g)
    S.prop('ceramic_pot', q(.9, 2.35), 30, 1.1, g), S.prop('brass_pot_01', q(1.45, 2.05), 0, 1.2, g), S.prop('planter_pot_clay', q(.75, -2.4), 0, 1.7, g), S.prop('wooden_bucket_01', q(1.35, -2.15), 40, 1.0, g), S.prop('jug_01', q(1.75, 2.45), 0, 1.2, g)
    S.prop('brass_vase_03', q(-1.1, -2.75), 0, 2.4, g), S.prop('antique_ceramic_vase_01', q(-.9, 2.9), 0, 1.5, g)
    put(pane('Poster', 1.0, 1.44, picture('poster2', art.OUT / 'poster_2.png'), (-9.2, Y0 + .04, 1.0), 180))


def clay_fighters(S, g, o0, clay, ang):
    """Miniature clay studies made from the fighters' own meshes."""
    for k, n in enumerate(('ronin', 'outlaw', 'tempest')):
        p = WORK / 'blend' / f'{n}.blend'
        if not p.exists():
            continue
        with bpy.data.libraries.load(str(p)) as (src, dst):
            dst.objects = [x for x in src.objects if x.startswith(n + '_') and 'lash' not in x and 'hair_face' not in x]
        ms = []
        for x in dst.objects:
            if x and x.type == 'MESH':
                y = bl.link(bpy.data.objects.new('clay', x.data.copy()))
                if y.data.shape_keys:
                    y.shape_key_clear()
                y.data.materials.clear()
                y.vertex_groups.clear()
                ms.append(y)
        if not ms:
            continue
        a = bl.join(ms, 'clay')
        m = a.modifiers.new('d', 'DECIMATE')
        m.ratio = 9000 / sum(len(q.vertices) - 2 for q in a.data.polygons)
        bl.apply_modifiers(a)
        while len(a.data.uv_layers):
            a.data.uv_layers.remove(a.data.uv_layers[0])
        s = .155
        t = math.radians(ang + [-95, 0, 95][k])
        d = np.array([math.cos(t), math.sin(t), 0]) * .20
        a.data.transform(Matrix.Translation(Vector(o0 + d)) @ Matrix.Rotation(math.radians(ang) + math.pi / 2 + [-.5, 0, .5][k], 4, 'Z') @ Matrix.Scale(s, 4))
        K.uv_box(a)
        a.data.materials.append(clay)
        S.put(a, g)


def spare_parts(S, g, q, ang, m):
    """Spare helmets and forearms on the Hunter's rack, cut from the finished model."""
    p = WORK / 'blend' / 'hunter.blend'
    if not p.exists():
        return
    with bpy.data.libraries.load(str(p)) as (src, dst):
        dst.objects = [x for x in src.objects if x == 'hunter_gear']
    if not dst.objects or not dst.objects[0]:
        return
    o = dst.objects[0]
    vg = {v.index: v.name for v in o.vertex_groups}
    dom = np.array([vg[max(v.groups, key=lambda a: a.weight).group] if v.groups else '' for v in o.data.vertices])
    mt = bpy.data.materials.new('spare')
    mt.use_nodes = True
    N = bl.Nodes(mt.node_tree)
    b = bl.principled(mt)
    N.set(b.inputs['Base Color'], N.tex(WORK / 'bake' / 'hunter_gear_color.png'))
    s = N.new('ShaderNodeSeparateColor', {'Color': N.tex(WORK / 'bake' / 'hunter_gear_orm.png', False)})
    N.set(b.inputs['Roughness'], s.outputs[1]), N.set(b.inputs['Metallic'], s.outputs[2])

    def part(sel, loc, rot, scale=1.0, tilt=0):
        c = bl.link(bpy.data.objects.new('spare', o.data.copy()))
        bm = bl.bm_edit(c)
        bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not sel(dom[v.index])], context='VERTS')
        bl.bm_done(bm, c)
        while len(c.data.uv_layers) > 1:
            c.data.uv_layers.remove(c.data.uv_layers[-1])
        c.data.uv_layers[0].name = 'UVMap'
        c.vertex_groups.clear()
        v = bl.coords(c)
        v -= [(v[:, 0].min() + v[:, 0].max()) / 2, (v[:, 1].min() + v[:, 1].max()) / 2, v[:, 2].min()]
        bl.set_coords(c, v)
        c.data.transform(Matrix.Translation(Vector(loc)) @ Matrix.Rotation(math.radians(rot), 4, 'Z') @ Matrix.Rotation(math.radians(tilt), 4, 'X') @ Matrix.Scale(scale, 4))
        c.data.materials.clear()
        c.data.materials.append(mt)
        S.put(c, g)
    shelf = [0.02, .62, 1.18, 1.72]
    for k, (a, b_, z) in enumerate(((-2.35, .35, 1.20), (-2.35, .95, 1.20), (-2.35, 1.5, 1.20))):
        part(lambda n: n == 'head', q(a, b_, z), ang + 90 + [8, -14, 30][k])
    for k in range(3):
        part(lambda n: n in ('lowerarm_l',), q(-2.2, -2.0 + .36 * k, 1.05), ang + 90, 1.0)


def clutter(S, m):
    """The rest of a working loft."""
    P = S.prop
    P('steel_frame_shelves_02', (14.5, 11.6, FLOOR), -90, 1.1), P('wooden_bookshelf_worn', (14.4, 2.6, FLOOR), -90, 1.1), P('rollershutter_door', (14.88, -10.4, FLOOR), -90, 1.35)
    P('metal_office_desk', (13.6, -1.2, FLOOR), -90, 1.0), P('desk_lamp_arm_01', (13.7, -.5, FLOOR + .79), 200, .9), P('industrial_microscope', (13.8, -1.5, FLOOR + .79), 160, 1.0), P('stationery_supplies', (13.5, -1.0, FLOOR + .79), 40, 1.4)
    P('SchoolChair_01', (12.7, -1.2, FLOOR), 100, .95), P('modular_airduct_circular_01', (-13.0, 13.2, 4.6), 0, 1.0, ratio=.2)
    P('ladder_sectioned_01', (6.6, 13.9, FLOOR), 180, 1.5, tilt=(-9, 0), ratio=.12), P('hand_truck', (-6.4, 13.4, FLOOR), 200, 1.0), P('wooden_crate_02', (-7.6, 13.2, FLOOR), 5, 1.5), P('wooden_crate_01', (-7.5, 13.2, FLOOR + .69), -12, 1.2)
    P('barrel_03', (12.9, 13.1, FLOOR), 0, 1.0), P('barrel_03', (13.6, 12.6, FLOOR), 50, 1.0), P('portable_generator', (5.0, 12.7, FLOOR), 190, 1.2), P('power_box_01', (8.4, 14.2, .6), 180, 1.2), P('korean_fire_extinguisher_01', (9.4, 11.3, FLOOR), 180, 1.0)
    P('wooden_ladder_02', (-4.7, 12.6, FLOOR), 20, 1.2), P('industrial_storage_cart', (13.2, -12.4, FLOOR), 90, 1.0), P('cardboard_box_01', (12.2, -13.0, FLOOR), 20, 1.4), P('cardboard_box_01', (11.4, -13.1, FLOOR), -8, 1.1), P('plastic_crate_02', (3.4, -13.2, FLOOR), 10, 1.4)
    P('WoodenTable_01', (-3.8, -13.1, FLOOR), 0, 1.15), P('vintage_video_camera', (-4.3, -13.0, FLOOR + .63), 150, 1.8), P('Camera_01', (-3.4, -13.1, FLOOR + .63), 190, 1.2, ratio=.2), P('cassette_player', (-3.8, -13.0, FLOOR + .63), 175, 1.1), P('binder' if False else 'clipboard', (-3.0, -13.0, FLOOR + .63), 30, 1.0)
    P('standing_chalkboard_01', (6.6, -12.9, FLOOR), 170, 1.25), P('wall_clock', (3.2, Y0 + .06, 2.9), 180, 2.2), P('wooden_stool_02', (-2.4, -12.4, FLOOR), 0, 2.4), P('painted_wooden_bench', (-12.0, .4, FLOOR), 90, 1.2), P('horse_statue_01', (-3.4, -13.2, FLOOR + .63), 200, 1.3)
    P('marble_bust_01', (14.35, 2.0, 1.08), -90, .95), P('lion_head', (14.8, 6.0, 1.6), -90, 1.6), P('bull_head', (14.4, 3.2, 1.08), -100, .9), P('spray_paint_bottles_02', (14.4, 2.7, .55), 0, 1.2), P('small_oil_can_01', (13.7, -2.0, FLOOR + .79), 70, 1.0)
    # camera rig: a stop-motion camera on a tripod beside the stage, low enough to shoot over
    c = np.array([-3.9, -7.3, FLOOR])
    for k in range(3):
        a = 2.094 * k + .4
        S.put(pipe([c + [0, 0, .86], c + [.42 * math.cos(a), .42 * math.sin(a), 0]], .016, m['black'], 7), 'room')
    S.put(mat(K.xform(K.cyl('head', .05, .09, .01, 14), c + [0, 0, .90], (0, 0, 1)), m['steel']), 'room')
    P('vintage_video_camera', tuple(c + [0, 0, .945]), 24, 2.0)
    r = np.random.default_rng(3)
    for k in range(26):                                      # offcuts, film cans, paper on the floor
        a, d = r.uniform(0, 6.28), r.uniform(6.9, 8.6)
        x, y = d * math.cos(a), d * math.sin(a)
        if k % 3 == 0:
            S.put(mat(K.xform(K.cyl('can', r.uniform(.10, .19), .035, .006, 24), (x, y, FLOOR + .018), (0, 0, 1)), m['steel' if k % 2 else 'red']), 'room')
        else:
            S.put(mat(K.xform(K.box('sheet', (.21, .297, .002), 0, 1), (x, y, FLOOR + .003 + k * .0004), (math.cos(a * 3), math.sin(a * 3), 0), (0, 0, 1)), m['paperw']), 'room')
    S.put(pane('Poster', 1.0, 1.44, picture('poster1', art.OUT / 'poster_1.png'), (X1 - .04, -3.6, 1.0), -90), 'room')


def lights(S, key=True):
    warm = (1, .74, .46)

    def pt(loc, power, color, r=.08):
        d = bpy.data.lights.new('P', 'POINT')
        d.energy, d.color, d.shadow_soft_size = power, color, r
        o = bl.link(bpy.data.objects.new('P', d))
        o.location = loc
        return o
    for x, y, z, _ in S.meta['lamps']:
        d = bpy.data.lights.new('Lamp', 'SPOT')
        d.energy, d.color, d.spot_size, d.spot_blend, d.shadow_soft_size = 230, warm, math.radians(125), .7, .12
        o = bl.link(bpy.data.objects.new('Lamp', d))
        o.location = (x, y, z + .10)
    bl.area('Dusk', (X0 + .3, .0, 3.4), (0, 0, .5), 1500, 24, (1, .58, .36), 4.6)
    bl.area('Sky', (X0 + .35, .0, 5.0), (4, 0, FLOOR), 420, 24, (.45, .58, 1.0), 2.2)
    bl.area('Sign A', (-2.2, Y1 - 1.3, 6.0), (-2.2, 4, 0), 95, 4.5, (1, .80, .54), 1.0), bl.area('Sign B', (2.6, Y1 - 1.3, 6.0), (2.6, 4, 0), 95, 4.5, (1, .20, .10), 1.0)
    for i in range(12):
        a = 2 * np.pi * i / 12
        pt(((R + .10) * math.cos(a), (R + .10) * math.sin(a), -.55), 13, warm, .15)
    s = STATIONS
    o = s['outlaw']['pos']
    pt((o[0] - .8, o[1] + 1.0, 2.6), 170, (1, .52, .30), .2), pt((-14.2, 9.6, 1.6), 60, (1, .40, .2))
    o = s['ronin']['pos']
    pt((o[0] - .4, o[1] + 1.6, FLOOR + .55), 42, (1, .60, .30), .15), pt((o[0] + 2.1, o[1] - .6, FLOOR + .55), 42, (1, .60, .30), .15), pt((o[0] + 1.0, o[1] + 1.0, 3.4), 120, (1, .84, .64), .25)
    o = s['hunter']['pos']
    bl.area('Fluoro', (o[0] - .2, o[1] + .3, 2.75), (o[0], o[1], FLOOR), 520, 2.8, (.70, .88, 1), .4)
    pt((o[0] + 1.4, o[1] - 1.8, 1.2), 30, (.4, 1, .6), .1), pt((o[0] + 1.6, o[1] + .6, 2.6), 110, (.78, .90, 1), .2)
    o = s['tempest']['pos']
    pt((o[0] - 1.6, o[1] - 1.0, .6), 95, (.20, .66, 1), .4), pt((o[0] - .2, o[1] - 2.2, .4), 60, (.18, .74, .95), .4), pt((o[0] + .8, o[1] + .6, 2.8), 85, (.80, .92, 1), .3)
    pt((13.4, -.7, .3), 26, warm), pt((0, -11.6, 2.4), 40, warm, .2), pt((11.8, 10.6, 3.2), 70, warm, .2)
    if key:                                                  # preview only: these four are real-time in the game
        for x, y, z, e, c in ((-4.6, -6.6, 5.4, 5200, (1, .84, .64)), (4.6, -6.6, 5.4, 2000, (1, .84, .66)), (-4.6, 7.6, 5.2, 3000, (.62, .78, 1)), (4.6, 7.6, 5.2, 3600, (.62, .78, 1))):
            d = bpy.data.lights.new('Key', 'SPOT')
            d.energy, d.color, d.spot_size, d.spot_blend, d.shadow_soft_size = e, c, math.radians(64), .5, .15
            o = bl.link(bpy.data.objects.new('Key', d))
            o.location = (x, y, z)
            bl.look_at(o, (0, 0, .4))
    w = bpy.data.worlds.new('Loft')
    bpy.context.scene.world = w
    w.use_nodes = True
    b = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    b.inputs[0].default_value, b.inputs[1].default_value = (.10, .12, .17, 1), .10


VIEWS = {'game': ((0, -7.6, 1.45), (0, 0, 1.25), 27), 'wide': ((0, -12.8, 4.3), (0, 2, 1.0), 20), 'outlaw': ((-6.1, 3.2, .75), (-9.8, 7.3, .15), 30), 'ronin': ((6.0, 3.6, .8), (9.8, 7.4, .2), 30),
         'hunter': ((6.6, -3.2, .8), (10.7, -6.0, .45), 28), 'tempest': ((-6.4, -3.2, .75), (-10.6, -6.2, .2), 28), 'side': ((8.6, -1.5, 1.6), (-3, .5, .9), 26), 'top': ((0, -3, 6.6), (0, .4, 0), 18), 'left': ((-1, 0, 1.6), (-12, 0, 1.8), 20), 'right': ((1, 0, 1.6), (12, 0, 1.6), 20)}

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--preview', default='')
    ap.add_argument('--samples', type=int, default=20)
    ap.add_argument('--res', type=int, nargs=2, default=(960, 540))
    ap.add_argument('--load', action='store_true')
    a = ap.parse_args()
    t0 = time.time()
    if a.load:
        bpy.ops.wm.open_mainfile(filepath=str(WORK / 'arena_raw.blend'))
    else:
        bl.reset()
        S = Stage()
        S.meta = dict(R=R, floor=FLOOR, stations=STATIONS, screen=dict(w=7.4, h=4.0, y=Y1 - 1.15, z=2.86))
        build(S)
        lights(S)
        tot = {}
        for g, os_ in S.groups.items():
            tot[g] = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in os_)
        tot['glow'] = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for v in S.glows.values() for o in v)
        print('arena', tot, 'total', sum(tot.values()), f'{time.time() - t0:.1f}s', flush=True)
        (WORK / 'arena_meta.json').write_text(json.dumps(S.meta))
        bpy.ops.wm.save_as_mainfile(filepath=str(WORK / 'arena_raw.blend'), compress=False)
    if a.preview:
        bl.cycles(tuple(a.res), a.samples, .35)
        bpy.context.scene.cycles.max_bounces = 5
        for v in a.preview.split(','):
            p, q, lens = VIEWS[v]
            bl.camera(p, q, lens)
            bl.render(f'{WORK}/arena_{v}.png')
            print(v, f'{time.time() - t0:.1f}s', flush=True)
