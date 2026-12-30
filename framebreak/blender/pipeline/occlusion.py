"""Soft occlusion for a finished fighter, baked again once every part is final.

Small closed parts (gear, hair) may face either way, so both sides are baked and the open one counts. Normal-map texels that
point into the surface, left where a bake ray passed through something thin, become flat.
usage: occlusion.py <ronin|outlaw|hunter|tempest>     rewrites <name>_*_orm.png and _normal.png in the work folder; tools/retex.mjs puts them in the game file
"""
import sys
import time

sys.path.insert(0, __file__.rsplit('/', 1)[0])

import bpy
import numpy as np
from PIL import Image, ImageFilter

from paths import WORK

name = sys.argv[1]
bpy.ops.wm.open_mainfile(filepath=str(WORK / 'blend' / f'{name}.blend'))
S = bpy.context.scene
S.render.engine, S.cycles.device, S.cycles.use_denoising, S.cycles.samples = 'CYCLES', 'CPU', False, 3
next(o for o in bpy.data.objects if o.type == 'ARMATURE').data.pose_position = 'REST'
parts = {}
for o in bpy.data.objects:
    if o.type == 'MESH' and 'Atlas' in o.data.uv_layers and any(m and (WORK / 'bake' / f'{m.name}_orm.png').exists() for m in o.data.materials):
        parts.setdefault(o.data.materials[0].name, []).append(o)


def probe(img, back):
    """A material that shows how open the surface is, seen from its front or its back."""
    m = bpy.data.materials.new('probe')
    m.use_nodes = True
    T = m.node_tree
    T.nodes.clear()
    ao, em, out, tex = (T.nodes.new(k) for k in ('ShaderNodeAmbientOcclusion', 'ShaderNodeEmission', 'ShaderNodeOutputMaterial', 'ShaderNodeTexImage'))
    ao.samples, ao.inputs['Distance'].default_value = 14, .16
    if back:
        g, v = T.nodes.new('ShaderNodeNewGeometry'), T.nodes.new('ShaderNodeVectorMath')
        v.operation = 'SCALE'
        v.inputs['Scale'].default_value = -1
        T.links.new(g.outputs['Normal'], v.inputs[0])
        T.links.new(v.outputs[0], ao.inputs['Normal'])
    T.links.new(ao.outputs['Color'], em.inputs[0])
    T.links.new(em.outputs[0], out.inputs[0])
    tex.image = img
    T.nodes.active = tex
    return m


for part, objs in parts.items():
    t0 = time.time()
    orm = WORK / 'bake' / f'{part}_orm.png'
    keep = orm.with_name(f'{part}_orm_first.png')
    if not keep.exists():
        keep.write_bytes(orm.read_bytes())
    r, g, b = Image.open(keep).convert('RGB').split()
    px = r.width if r.width <= 1024 else r.width // 2
    S.render.bake.margin, S.render.bake.margin_type, S.render.bake.use_selected_to_active = max(4, px // 200), 'EXTEND', False
    best = None
    for back in ((False, True) if part.endswith(('gear', 'hair')) else (False,)):
        img = bpy.data.images.new('ao', px, px, alpha=False)
        img.colorspace_settings.name = 'Non-Color'
        img.generated_color = (0, 0, 0, 1)
        m = probe(img, back)
        old = {o: list(o.data.materials) for o in objs}
        for o in objs:
            for i in range(len(o.data.materials)):
                o.data.materials[i] = m
        for q in bpy.context.view_layer.objects:
            q.select_set(q in objs)
        bpy.context.view_layer.objects.active = objs[0]
        for o in objs:
            o.data.uv_layers.active = o.data.uv_layers['Atlas']
        bpy.ops.object.bake(type='EMIT', use_clear=False)
        a = np.empty(px * px * 4, np.float32)
        img.pixels.foreach_get(a)
        a = a.reshape(px, px, 4)[::-1, :, 0]
        best = a if best is None else np.maximum(best, a)
        for o, ms in old.items():
            for i, q in enumerate(ms):
                o.data.materials[i] = q
        bpy.data.images.remove(img)
    ao = Image.fromarray((np.clip(best, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.8)).resize(r.size, Image.BICUBIC)
    ao = Image.fromarray((255 * (np.asarray(ao, np.float32) / 255) ** 1.2).astype(np.uint8))
    Image.merge('RGB', (ao, g, b)).save(orm)
    nrm = WORK / 'bake' / f'{part}_normal.png'
    fixed = 0
    if nrm.exists():
        N = np.asarray(Image.open(nrm).convert('RGB')).copy()
        bad = N[..., 2] < 160
        fixed = bad.mean()
        N[bad] = (128, 128, 255)
        Image.fromarray(N).save(nrm)
    was, now = np.asarray(r, np.float32) / 255, np.asarray(ao, np.float32) / 255
    print(f'{part}: openness {was.mean():.2f} -> {now.mean():.2f}, flattened {fixed * 100:.1f}% of the normal map, {time.time() - t0:.0f}s', flush=True)
