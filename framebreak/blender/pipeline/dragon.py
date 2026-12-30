"""The head of the Ronin's ink dragon: sculpted from blended volumes, remeshed, then dressed with horns, teeth, mane and whiskers.

Faces -Y, up +Z, about a metre long. Vertex colour picks the ink: r black body, g bare paper (teeth, eyes, horn edges), b vermilion.
usage: dragon.py [--preview]     -> assets/fighters/dragon.glb, blender/scenes/dragon.blend
"""
import math
import subprocess
import sys

sys.path.insert(0, __file__.rsplit('/', 1)[0])
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

import bl
from paths import ASSETS, WORK

INK, PAPER, RED = (1, 0, 0, 1), (0, 1, 0, 1), (0, 0, 1, 1)
rng = np.random.default_rng(8)


def blob(c, r, rot=(0, 0, 0), seg=20):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2 + 2, location=c)
    o = bpy.context.object
    o.scale = r
    o.rotation_euler = [math.radians(a) for a in rot]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return o


def limb(P, R, seg=10, flat=1.0, name='limb'):
    """Tapered tube along points P with radii R."""
    P, n = [Vector(p) for p in P], 26
    pts, rad = [], []
    for i in range(n):
        t = i / (n - 1) * (len(P) - 1)
        k = min(int(t), len(P) - 2)
        u = t - k
        a, b, c, d = P[max(0, k - 1)], P[k], P[k + 1], P[min(len(P) - 1, k + 2)]
        pts.append(.5 * ((2 * b) + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
        rad.append(R[k] + (R[k + 1] - R[k]) * u)
    V, F, side = [], [], None
    for i, p in enumerate(pts):
        t = (pts[min(n - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        side = (side - t * side.dot(t)).normalized() if side else t.cross(Vector((0, 0, 1)) if abs(t.z) < .9 else Vector((1, 0, 0))).normalized()
        up = side.cross(t)
        for k in range(seg):
            a = 2 * math.pi * k / seg
            V.append(p + (side * math.cos(a) + up * math.sin(a) * flat) * rad[i])
    for i in range(n - 1):
        for k in range(seg):
            F.append((i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k))
    F += [tuple(range(seg))[::-1], tuple((n - 1) * seg + k for k in range(seg))]
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in V], [], F)
    return bl.link(bpy.data.objects.new(name, me))


def paint(o, col):
    a = o.data.color_attributes.get('Ink') or o.data.color_attributes.new('Ink', 'FLOAT_COLOR', 'CORNER')
    a.data.foreach_set('color', np.tile(np.array(col, np.float32), len(a.data)))
    return o


def sculpt(blobs, voxel, name, smooth=6):
    o = bl.join(blobs, name)
    m = o.modifiers.new('r', 'REMESH')
    m.mode, m.voxel_size, m.adaptivity = 'VOXEL', voxel, 0
    s = o.modifiers.new('s', 'SMOOTH')
    s.factor, s.iterations = .6, smooth
    bl.apply_modifiers(o)
    return o


def head():
    parts = []
    B = blob
    skull = [B((0, .02, .02), (.17, .22, .15)), B((0, -.17, .015), (.125, .22, .095)), B((0, -.36, .01), (.105, .17, .075)), B((0, -.47, .035), (.085, .075, .062)),   # cranium, muzzle, nose
             *[B((s * .115, -.10, .12), (.052, .13, .040), (18, 0, s * -16)) for s in (-1, 1)],                                                                  # brow ridges
             *[B((s * .135, .04, -.05), (.075, .14, .085), (0, 0, s * 8)) for s in (-1, 1)], *[B((s * .055, -.49, .075), (.036, .042, .034)) for s in (-1, 1)],   # cheeks, nostrils
             *[B((s * .072, -.32, -.030), (.040, .15, .032), (0, 0, s * -5)) for s in (-1, 1)], B((0, .20, -.02), (.15, .16, .14)), B((0, -.14, .115), (.045, .20, .035), (8, 0, 0))]
    top = sculpt(skull, .0125, 'top')
    jaw = sculpt([B((0, -.02, -.155), (.115, .17, .050), (-14, 0, 0)), B((0, -.20, -.205), (.078, .19, .036), (-12, 0, 0)), B((0, -.36, -.235), (.062, .08, .038), (-6, 0, 0)), *[B((s * .055, -.20, -.185), (.026, .17, .030), (-12, 0, s * -4)) for s in (-1, 1)]], .0115, 'jaw')
    # carved folds and scales
    for o, k in ((top, .010), (jaw, .007)):
        c, n = bl.coords(o), np.array([v.normal[:] for v in o.data.vertices])
        d = np.array([.55 * noise.noise(Vector((p[0] * 9, p[1] * 5, p[2] * 9))) + .6 * abs(math.sin(p[1] * 46 + 3 * math.sin(p[0] * 21))) * max(0, .5 - abs(p[2] - .06) * 3) for p in c])
        bl.set_coords(o, c + n * (d * k)[:, None])
        parts.append(paint(o, INK))
    for s in (-1, 1):
        e = B((s * .118, -.150, .078), (.030, .038, .028), (0, 0, s * -18))
        parts.append(paint(e, PAPER))
        parts.append(paint(B((s * .139, -.166, .080), (.010, .014, .018), (0, 0, s * -18)), RED))
        # antlers with one fork, ears, cheek fins
        parts.append(paint(limb([(s * .075, .06, .13), (s * .13, .20, .27), (s * .12, .42, .37), (s * .19, .62, .36)], [.032, .026, .019, .004]), INK))
        parts.append(paint(limb([(s * .125, .33, .34), (s * .10, .42, .47), (s * .13, .52, .55)], [.017, .012, .002]), INK))
        parts.append(paint(limb([(s * .15, .08, .06), (s * .25, .20, .11), (s * .29, .36, .06)], [.040, .034, .003], flat=.32), INK))
        # moustache whiskers
        parts.append(paint(limb([(s * .080, -.47, .03), (s * .24, -.56, .02), (s * .40, -.40, .16), (s * .52, -.05, .10), (s * .62, .30, .24)], [.013, .011, .009, .006, .0012], 7), RED))
        parts.append(paint(limb([(s * .050, -.38, -.25), (s * .07, -.36, -.36), (s * .05, -.22, -.43)], [.016, .011, .001], 7), INK))
        for k, y in enumerate(np.linspace(-.46, -.16, 8)):        # teeth: two long canines, then a saw edge
            L = .085 if k == 1 else .034 + .012 * (k % 2)
            x = .040 + .05 * min(1, (y + .50) * 6)
            parts.append(paint(limb([(s * x, y, -.035), (s * x * 1.02, y - .006, -.035 - L * .6), (s * x * .98, y + .010, -.035 - L)], [.011, .008, .0008], 7), PAPER))
            L = .070 if k == 0 else .026
            parts.append(paint(limb([(s * x * .80, y + .03, -.205 + (y + .16) * .13), (s * x * .82, y + .024, -.205 + (y + .16) * .13 + L * .6), (s * x * .80, y + .032, -.205 + (y + .16) * .13 + L)], [.010, .007, .0008], 7), PAPER))
    parts.append(paint(limb([(0, -.02, -.12), (0, -.24, -.165), (0, -.44, -.15), (.02, -.60, -.05), (.0, -.70, -.08)], [.040, .036, .028, .016, .002], 9, .4), RED))         # tongue
    for k in range(46):                                              # mane: brush-tip clumps swept back
        a, r = rng.uniform(-2.5, 2.5), rng.uniform(.10, .16)
        p = Vector((math.sin(a) * r, rng.uniform(.12, .30), math.cos(a) * r * .95 - .02))
        L = rng.uniform(.24, .62)
        o = Vector((math.sin(a) * .55, 1.0, math.cos(a) * .45 + .10)).normalized()
        w = Vector((rng.normal(0, .06), 0, rng.normal(0, .06)))
        parts.append(paint(limb([p, p + o * L * .4 + Vector((math.sin(a), 0, math.cos(a))) * .05, p + o * L * .75 + w, p + o * L + w * 2.2 + Vector((0, 0, -.05))], [.026, .034, .020, .001], 7, .45), RED if k % 9 == 0 else INK))
    h = bl.join(parts, 'dragon_head')
    h.data.shade_smooth()
    m = h.modifiers.new('d', 'DECIMATE')
    tris = sum(len(p.vertices) - 2 for p in h.data.polygons)
    m.ratio = min(1, 26000 / tris)
    bl.apply_modifiers(h)
    return h


if __name__ == '__main__':
    bl.reset()
    h = head()
    m = bpy.data.materials.new('dragon ink')
    m.use_nodes = True
    N = m.node_tree.nodes
    p = bl.principled(m)
    a = N.new('ShaderNodeVertexColor')
    a.layer_name = 'Ink'
    s = N.new('ShaderNodeSeparateColor')
    L = m.node_tree.links
    L.new(a.outputs[0], s.inputs[0])
    x1, x2 = N.new('ShaderNodeMix'), N.new('ShaderNodeMix')
    for x in (x1, x2):
        x.data_type = 'RGBA'
    L.new(s.outputs[1], x1.inputs[0])
    x1.inputs[6].default_value, x1.inputs[7].default_value = (.012, .011, .014, 1), (.85, .80, .68, 1)
    L.new(s.outputs[2], x2.inputs[0]), L.new(x1.outputs[2], x2.inputs[6])
    x2.inputs[7].default_value = (.45, .015, .02, 1)
    L.new(x2.outputs[2], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = .38
    h.data.materials.clear()
    h.data.materials.append(m)
    print('dragon head', sum(len(p.vertices) - 2 for p in h.data.polygons), 'triangles')
    bpy.ops.wm.save_as_mainfile(filepath=str(ASSETS.parent / 'blender' / 'scenes' / 'dragon.blend'), compress=True)
    glb = WORK / 'glb' / 'dragon.glb'
    bpy.ops.export_scene.gltf(filepath=str(glb), export_format='GLB', export_yup=True, export_materials='NONE', export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True, export_animations=False)
    subprocess.run(['node', str(ASSETS.parent / 'tools' / 'optimize.mjs'), str(glb), str(ASSETS / 'fighters' / 'dragon.glb'), '80'], check=True)
    if '--preview' in sys.argv:
        bl.cycles((760, 620), 24, .6)
        w = bpy.data.worlds.new('w')
        bpy.context.scene.world = w
        w.use_nodes = True
        b = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
        b.inputs[0].default_value, b.inputs[1].default_value = (.9, .86, .76, 1), .8
        bl.area('k', (-1.4, -2.0, 1.8), (0, -.1, 0), 90, 1.2)
        for i, (pos, tgt) in enumerate((((-1.35, -1.55, .35), (0, 0, .02)), ((-2.0, .05, .15), (0, .05, .05)))):
            bl.camera(pos, tgt, 46)
            bl.render(f'{WORK}/dragon_{i}.png')
