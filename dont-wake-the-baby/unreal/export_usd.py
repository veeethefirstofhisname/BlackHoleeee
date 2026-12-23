#!/usr/bin/env python3
"""Export build/film.blend as an animated USD stage for Unreal Engine.

  python unreal/export_usd.py [first last]      default: the whole film, frames 0 1769

Geometry, rig, facial shape keys, every baked transform, the camera and the lights travel as they
are. USD preview materials cannot carry Blender node graphs, so procedural shaders are swapped for
flat or textured equivalents first. The .blend on disk is not modified.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402
import numpy as np  # noqa: E402

from dwb import bl, timeline as TL  # noqa: E402
from dwb.paint import Canvas, save  # noqa: E402

OUT = os.path.join(ROOT, 'build', 'unreal')

# base colour, roughness, metallic for shaders that exist only as node graphs
FLAT = {
    'oak_x': ('#c98a50', .42, 0), 'oak_y': ('#c98a50', .42, 0), 'oak_z': ('#c98a50', .42, 0), 'walnut_x': ('#86492b', .35, 0), 'walnut_y': ('#86492b', .35, 0), 'walnut_z': ('#86492b', .35, 0),
    'curtain': ('#a0386e', .7, 0), 'sheer': ('#fff3e2', .7, 0), 'valance': ('#6b2f73', .7, 0), 'globe': ('#5b9aa8', .25, 0), 'baby_hair': ('#a8784a', .45, 0), 'puff': ('#ffe9d2', 1., 0),
    'cloth_red': ('#e23b33', .8, 0), 'cloth_yellow': ('#ffc72e', .8, 0), 'cloth_teal': ('#25b0a6', .8, 0), 'cloth_orange': ('#ff7d26', .8, 0), 'cloth_blue': ('#3a7be0', .8, 0), 'cloth_pink': ('#f57fa8', .8, 0),
    'cloth_white': ('#fbf5e9', .8, 0)}
GLASS = {'car_glass': ((.10, .13, .15), .04, .45), 'cornea': ((1, 1, 1), .02, .06), 'tear': ((.95, .97, 1.), .03, .28), 'tear_track': ((.95, .97, 1.), .05, .06)}
DROP = ('beam_', 'streak_', 'puff_', 'motes_')     # camera-facing cards: replace with Niagara if wanted


def stripes():
    """The pajama and awning patterns as tileable textures."""
    c = Canvas(64, 1024, 0, 1, 0, 1, '#fff3dc')
    for i in range(4):
        c.poly([(0, i * .25 + .058 + .009), (1, i * .25 + .058 + .009), (1, i * .25 + .192 - .009), (0, i * .25 + .192 - .009)], '#1ea79c')
    a = save(c.out(), os.path.join(bl.TEX, 'ue_pajama.png'))
    c = Canvas(256, 16, 0, 1, 0, 1, '#f04a3a')
    c.poly([(.5, 0), (1, 0), (1, 1), (.5, 1)], '#fff4e0')
    return {'pajama': a, 'awning': save(c.out(), os.path.join(bl.TEX, 'ue_awning.png'))}


def skin_palette():
    """Turn the painted skin colours into coordinates on a small palette texture.

    Importers disagree about vertex colours but all read a texture. Every skin tone lies close to a plane in
    linear RGB, so its position on that plane is the UV and interpolates exactly as the colour did.
    """
    obs = [o for o in bpy.data.objects if o.type == 'MESH' and 'skin' in o.data.attributes and any(m and m.name.startswith('baby_skin') for m in o.data.materials)]
    cols = []
    for o in obs:
        c = np.zeros(len(o.data.vertices) * 4, np.float32)
        o.data.attributes['skin'].data.foreach_get('color', c)
        cols.append(c.reshape(-1, 4)[:, :3].astype(float))
    A_ = np.concatenate(cols)
    mean = A_.mean(0)
    axes = np.linalg.svd(A_[::7] - mean, full_matrices=False)[2][:2]
    uv = [(c - mean) @ axes.T for c in cols]
    lo, hi = np.min([q.min(0) for q in uv], 0), np.max([q.max(0) for q in uv], 0)
    lo, hi = lo - (hi - lo) * .04, hi + (hi - lo) * .04
    for o, q in zip(obs, uv):
        me = o.data
        layer = me.uv_layers.active or me.uv_layers.new(name='st')
        idx = np.zeros(len(me.loops), np.int32)
        me.loops.foreach_get('vertex_index', idx)
        layer.data.foreach_set('uv', ((q - lo) / (hi - lo))[idx].astype(np.float32).ravel())
    n = 256
    g = (np.arange(n) + .5) / n
    U, V = np.meshgrid(g, g[::-1])
    c = np.clip(mean + (lo[0] + U * (hi[0] - lo[0]))[..., None] * axes[0] + (lo[1] + V * (hi[1] - lo[1]))[..., None] * axes[1], 0, 1)
    err = np.abs(np.concatenate([mean + q @ axes for q in uv]) - A_).max()
    print(f'skin palette: {len(obs)} meshes, worst colour error {err:.3f}')
    rgb = np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)
    return save((rgb * 255 + .5).astype(np.uint8), os.path.join(bl.TEX, 'ue_skin.png'))


def free_face():
    """Lift the face out from under the body rig, so that each skeleton in the stage has a root of its own."""
    old = bpy.data.objects['baby_head']
    new = bpy.data.objects.new('baby_face', None)
    bpy.context.scene.collection.objects.link(new)
    k = new.constraints.new('COPY_TRANSFORMS')
    k.target = old
    for o in list(old.children):
        m = o.matrix_parent_inverse.copy()
        o.parent = new
        o.matrix_parent_inverse = m


def simplify():
    """Rebuild every material as a plain Principled BSDF that the USD exporter understands."""
    tex = stripes()
    tex['baby_skin'] = skin_palette()
    for m in bpy.data.materials:
        t = m.node_tree
        if t is None:
            continue
        img, vals = None, {}
        for n in t.nodes:
            if n.type == 'BSDF_PRINCIPLED':
                for k in ('Base Color', 'Roughness', 'Metallic', 'Coat Weight', 'Emission Color', 'Emission Strength', 'Alpha'):
                    vals[k] = tuple(n.inputs[k].default_value) if hasattr(n.inputs[k].default_value, '__len__') else n.inputs[k].default_value
            if n.type == 'TEX_IMAGE' and n.image and n.image.colorspace_settings.name != 'Non-Color' and img is None:
                img = n.image
        t.nodes.clear()
        out = t.nodes.new('ShaderNodeOutputMaterial')
        b = t.nodes.new('ShaderNodeBsdfPrincipled')
        t.links.new(b.outputs[0], out.inputs[0])
        for k, v in vals.items():
            b.inputs[k].default_value = v
        if m.name in FLAT:
            c, r, k = FLAT[m.name]
            b.inputs['Base Color'].default_value = (*bl.srgb(c), 1)
            b.inputs['Roughness'].default_value, b.inputs['Metallic'].default_value = r, k
        if m.name in GLASS:
            c, r, a = GLASS[m.name]
            b.inputs['Base Color'].default_value = (*c, 1)
            b.inputs['Roughness'].default_value, b.inputs['Alpha'].default_value = r, a
        base = m.name.split('@')[0]                          # body parts carry a clipped copy of their cloth
        if base in tex:
            img = bpy.data.images.load(tex[base], check_existing=True)
            b.inputs['Roughness'].default_value = .46 if base == 'baby_skin' else .85
        if m.name.startswith('paint_'):
            b.inputs['Metallic'].default_value = .15 if 'yellow' in m.name else .65
            b.inputs['Roughness'].default_value = .28
        if m.name == 'view':
            b.inputs['Emission Strength'].default_value = 4.
        if img is not None:
            n = t.nodes.new('ShaderNodeTexImage')
            n.image = img
            t.links.new(n.outputs[0], b.inputs['Emission Color' if m.name == 'view' else 'Base Color'])


def visibility_to_scale(a, b):
    """USD has no slot for Blender's animated render visibility, so hidden becomes zero scale."""
    def curve_of(o):
        ad = o.animation_data
        if not ad or not ad.action:
            return None
        return next((c for c in bl._bag(o).fcurves if c.data_path == 'hide_render'), None)
    frames = list(range(a - 1, b + 2))
    n = 0
    for o in list(bpy.data.objects):
        c = curve_of(o)
        if c is None or o.name.startswith('spark_'):        # sparks already shrink to nothing
            o.hide_render = False if c is not None else o.hide_render
            continue
        vis = [c.evaluate(f) < .5 for f in frames]
        host = o
        if any(k.type == 'MESH' for k in o.children):         # split the mesh from the transform its children follow
            e = bpy.data.objects.new(o.name + '_pivot', None)
            bpy.context.scene.collection.objects.link(e)
            e.rotation_mode, e.scale, e.parent = o.rotation_mode, o.scale, o.parent
            e.location, e.rotation_quaternion, e.rotation_euler = o.location, o.rotation_quaternion, o.rotation_euler
            e.animation_data_create()
            e.animation_data.action = o.animation_data.action
            e.animation_data.action_slot = o.animation_data.action_slot
            for k in list(o.children):
                k.parent = e
            o.animation_data_clear()
            o.parent = e
            o.location, o.scale = (0, 0, 0), (1, 1, 1)
            o.rotation_mode, o.rotation_euler = 'XYZ', (0, 0, 0)
        bag = bl._bag(host)
        for d in ('hide_render', 'hide_viewport'):
            for q in [q for q in bag.fcurves if q.data_path == d]:
                bag.fcurves.remove(q)
        o.hide_render = o.hide_viewport = False
        base = tuple(o.scale)
        for i in range(3):
            bl.curve(o, 'scale', i, frames, [base[i] * (1. if v else 1e-4) for v in vis], interp='CONSTANT')
        n += 1
    return n


def main():
    a, b = (int(x) for x in sys.argv[1:3]) if len(sys.argv) > 2 else (0, TL.BY['28'].f1 - 1)
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, 'build', 'film.blend'))
    sc = bpy.context.scene
    simplify()
    for o in list(bpy.data.objects):
        if o.name.startswith(DROP):
            bpy.data.objects.remove(o)
    free_face()
    print(visibility_to_scale(a, b), 'visibility tracks converted')
    sc.frame_start, sc.frame_end = a, b
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, 'dont_wake_the_baby_geo.usdc')
    want = dict(filepath=path, export_animation=True, export_uvmaps=True, export_normals=True, export_materials=True, export_armatures=True, export_shapekeys=True, export_hair=True, use_instancing=False,
                evaluation_mode='RENDER', generate_preview_surface=True, export_textures_mode='NEW', overwrite_textures=True, relative_paths=True, export_cameras=True, export_lights=True, root_prim_path='/Film',
                convert_scene_units='METERS', selected_objects_only=False, export_custom_properties=False)
    have = bpy.ops.wm.usd_export.get_rna_type().properties.keys()
    bpy.ops.wm.usd_export(**{k: v for k, v in want.items() if k in have})
    # A small root layer states the real scale (one unit is 10 cm), so the baby arrives at life size.
    with open(os.path.join(OUT, 'dont_wake_the_baby.usda'), 'w') as f:
        f.write(f'''#usda 1.0
(
    defaultPrim = "Film"
    metersPerUnit = 0.1
    upAxis = "Z"
    startTimeCode = {a}
    endTimeCode = {b}
    timeCodesPerSecond = 30
    framesPerSecond = 30
    subLayers = [@./dont_wake_the_baby_geo.usdc@]
)
''')
    print('skipped options:', [k for k in want if k not in have])
    print(path, round(os.path.getsize(path) / 1e6, 1), 'MB, frames', a, 'to', b)


if __name__ == '__main__':
    main()
