"""Light the workshop once in Cycles and freeze it.

Props: colour x lighting baked to one HDR sheet per workstation (unlit at runtime, plus dynamic flashes).
Shell and stage: tiled PBR kept, with a separate irradiance lightmap so the real-time key light can add to it.
Probe: an equirectangular HDR seen from the middle of the stage, used to light the fighters.
usage: arena_bake.py <group ...> | --probe | --export
"""
import json
import math
import sys
import time

sys.path.insert(0, __file__.rsplit('/', 1)[0])
import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

import bl
import denoise
import finish
import garment as G
import kit as K
import pack
from paths import ASSETS, PH, WORK

SIZE = {'shell': 2048, 'top': 1024, 'stage': 2048, 'scaffold': 2048, 'room': 3072, 'lamps': 512, 'st_outlaw': 2048, 'st_ronin': 2048, 'st_hunter': 2048, 'st_tempest': 2048}
SPP = {'shell': 24, 'top': 64}                              # low counts: every sheet is denoised afterwards
LM = {'shell', 'top'}
OUT = WORK / 'arena'
OUT.mkdir(exist_ok=True)


def load(keys=False):
    """The four theatre spots are real-time on the shell and stage top, so only fully baked props see them here."""
    bpy.ops.wm.open_mainfile(filepath=str(WORK / 'arena_raw.blend'))
    for o in list(bpy.data.objects):
        if not keys and o.type == 'LIGHT' and o.name.startswith('Key'):
            bpy.data.objects.remove(o)


def objects(g):
    return [o for o in bpy.data.objects if o.type == 'MESH' and o.get('group') == g and 'glow' not in o]


PROPS = {p.name for p in (PH / 'models').iterdir()} | {'clay', 'spare'}


def tag(o, serial=[0]):
    """Remember, per face, which object it came from and whether that object's own unwrap is worth keeping."""
    serial[0] += 1
    k = len(o.data.polygons)
    keep = o.name.split('.')[0] in PROPS and k > 60
    o.data.attributes.new('own', 'FLOAT', 'FACE').data.foreach_set('value', np.full(k, float(keep), np.float32))
    o.data.attributes.new('oid', 'FLOAT', 'FACE').data.foreach_set('value', np.full(k, float(serial[0]), np.float32))


def unwrap(o, px, bay=1.6):
    """Atlas for a joined group: smart islands from the metric UVs, or a fresh projection where parts have none worth using."""
    me = o.data
    me.attributes.new('part', 'FLOAT', 'FACE')
    bl.activate(o)
    if len(me.uv_layers) == 1:
        me.uv_layers.new(name='Work')
    me.uv_layers.active = me.uv_layers['Work']
    n = len(me.polygons)
    own, oid = np.empty(n, np.float32), np.empty(n, np.float32)
    me.attributes['own'].data.foreach_get('value', own), me.attributes['oid'].data.foreach_get('value', oid)
    if (own < .5).any():
        me.polygons.foreach_set('select', own < .5)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_mode(type='FACE')
        bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0, area_weight=.0, correct_aspect=False, scale_to_bounds=False)
        bpy.ops.object.mode_set(mode='OBJECT')
    uv, li = finish.loops(me, 'Work')
    if (own > .5).any():                                          # props arrive with a good unwrap: keep their islands, only repack them
        base, _ = finish.loops(me, 'UVMap')
        tl = np.empty(n, np.int32)
        me.polygons.foreach_get('loop_total', tl)
        k = np.repeat(own > .5, tl)
        uv[k] = base[k]
    start, tot = np.empty(n, np.int32), np.empty(n, np.int32)
    me.polygons.foreach_get('loop_start', start), me.polygons.foreach_get('loop_total', tot)
    area = np.empty(n, np.float32)
    me.polygons.foreach_get('area', area)
    pid = np.repeat(np.arange(n), tot)
    apart = oid.astype(int)                                      # copies of one prop share coordinates, so keep objects apart
    isl = finish.islands(me, uv, li, apart[pid] * 100000)
    cen = np.empty(n * 3, np.float32)
    me.polygons.foreach_get('center', cen)
    cen = cen.reshape(-1, 3)
    # long strips (stage rim, skirting, cable runs) would dictate the scale of the whole sheet, so cut them into bays
    lo, hi = np.full((isl.max() + 1, 3), 1e9), np.full((isl.max() + 1, 3), -1e9)
    np.minimum.at(lo, isl, cen), np.maximum.at(hi, isl, cen)
    big = (hi - lo).max(1) > bay * 1.3
    cell = np.floor((cen - lo[isl]) / bay).astype(int) @ np.array([1, 64, 4096]) + 1
    isl = finish.islands(me, uv, li, (apart * 100000 + np.where(big[isl], cell, 0))[pid])
    m = isl.max() + 1
    nxt = np.arange(len(li)) + 1
    nxt[start + tot - 1] = start
    a2 = np.abs(np.bincount(pid, uv[:, 0] * uv[nxt, 1] - uv[nxt, 0] * uv[:, 1]) / 2)
    k = np.sqrt(np.bincount(isl, area, m) / np.maximum(np.bincount(isl, a2, m), 1e-14))
    # texels where the camera goes: near the stage and near eye level
    d = np.hypot(cen[:, 0], cen[:, 1])
    w = np.clip(1.25 - .035 * np.maximum(0, d - 6), .55, 1.25) * np.where(cen[:, 2] > 3.6, .7, 1.0) * np.where(cen[:, 2] < -1.0, .8, 1.0)
    iw = np.bincount(isl, w * area, m) / np.maximum(np.bincount(isl, area, m), 1e-12)
    small = np.sqrt(np.bincount(isl, area, m))
    iw *= np.clip(.05 / np.maximum(small, 1e-4), 1, 2.0)      # give little things a little extra
    # an unwrap with collapsed or stretched faces would ask for far more sheet than the surface has: cap it by real size
    e0, e1 = np.full((m, 2), 1e9), np.full((m, 2), -1e9)
    np.minimum.at(e0, isl[pid], uv), np.maximum.at(e1, isl[pid], uv)
    l3, h3, big3 = np.full((m, 3), 1e9), np.full((m, 3), -1e9), np.zeros(m)
    np.minimum.at(l3, isl, cen), np.maximum.at(h3, isl, cen), np.maximum.at(big3, isl, area)
    k = np.minimum(k, 1.25 * (np.linalg.norm(h3 - l3, axis=1) + 1.6 * np.sqrt(big3)) / np.maximum((e1 - e0).max(1), 1e-9))
    uv = uv * (np.minimum(k, 1e3) * iw)[isl][pid][:, None] + isl[pid][:, None] * np.array([[100.0, 0]])
    T, TI = [], []
    for q in range(1, int(tot.max()) - 1):
        ok = tot > q + 1
        T.append(np.stack([uv[start[ok]], uv[start[ok] + q], uv[start[ok] + q + 1]], 1)), TI.append(isl[ok])
    T, TI = np.concatenate(T), np.concatenate(TI)
    cells = 900 if m > 6000 else 700 if m > 600 else 520
    print(f'  {o.name}: packing {m} islands of {n} faces', flush=True)
    t0 = time.time()
    placed = pack.pack(T, TI, m, cells=cells, pad=1, fill=.62)
    again = pack.pack(T, TI, m, cells=cells, pad=1, fill=placed[-2])
    if again[-1] > placed[-1]:
        placed = again
    uv = pack.apply(uv, isl[pid], *placed[:-2])
    me.uv_layers['Work'].data.foreach_set('uv', uv.astype(np.float32).ravel())
    me.uv_layers['Work'].name = 'Atlas'
    print(f'  {o.name}: {m} islands, use {placed[-1]:.0%}, {time.time() - t0:.1f}s', flush=True)


def bake(g):
    t0 = time.time()
    load(g not in LM)
    obs = objects(g)
    # remember which moving part every face belongs to before joining
    nodes = sorted({o.get('node') for o in obs if o.get('node')})
    for o in obs:
        i = nodes.index(o['node']) + 1 if o.get('node') else 0
        o.data.attributes.new('node', 'FLOAT', 'FACE').data.foreach_set('value', np.full(len(o.data.polygons), i, np.float32))
        while len(o.data.uv_layers) > 1:
            o.data.uv_layers.remove(o.data.uv_layers[-1])
        o.data.uv_layers[0].name = 'UVMap'
        if o.modifiers:
            bl.apply_modifiers(o)
        tag(o)
    low = bl.join(obs, g)
    if g in LM and g != 'top':
        pass
    unwrap(low, SIZE[g], 40 if g in LM else 1.6)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    spp = SPP.get(g, 16)
    s.cycles.samples = spp
    s.cycles.use_denoising = False
    s.render.use_persistent_data = True                         # three bakes share one scene build
    s.cycles.max_bounces = 5
    s.cycles.diffuse_bounces = 3
    s.cycles.glossy_bounces = 2
    s.cycles.sample_clamp_indirect = 4.0
    s.cycles.sample_clamp_direct = 12.0
    px = SIZE[g]
    img = bpy.data.images.new(g, px, px, alpha=False, float_buffer=True)
    img.generated_color = (0, 0, 0, 1)
    img.colorspace_settings.name = 'Linear Rec.709'

    def grab(clear=True):
        a = np.empty(px * px * 4, np.float32)
        img.pixels.foreach_get(a)
        if clear:
            img.pixels.foreach_set(np.tile(np.array([0, 0, 0, 1], np.float32), px * px))
            img.update()
        return a.reshape(px, px, 4)[..., :3].copy()
    made = []
    for m in {m for m in low.data.materials if m}:
        N = bl.Nodes(m.node_tree)
        n = N.new('ShaderNodeTexImage', image=img)
        for q in m.node_tree.nodes:
            q.select = False
        n.select = True
        m.node_tree.nodes.active = n
    low.data.uv_layers.active = low.data.uv_layers['Atlas']
    # materials keep reading their own UVs
    for m in {m for m in low.data.materials if m}:
        N = bl.Nodes(m.node_tree)
        for n in list(m.node_tree.nodes):
            if n.type == 'TEX_COORD' and n.outputs['UV'].links:
                u = N.new('ShaderNodeUVMap', uv_map='UVMap')
                for l in list(n.outputs['UV'].links):
                    m.node_tree.links.new(u.outputs[0], l.to_socket)
            if n.type == 'TEX_IMAGE' and not n.inputs['Vector'].links and n.image != img:
                N.set(n.inputs['Vector'], N.new('ShaderNodeUVMap', uv_map='UVMap'))
    cam = bl.camera((0, -4.5, 1.6), (0, 6, .6), 20)
    b = s.render.bake
    b.margin, b.margin_type = 5, 'EXTEND'
    b.use_selected_to_active = False
    b.view_from = 'ACTIVE_CAMERA'
    bl.activate(low)
    s.cycles.samples = 3                                         # guides for the denoiser: surface colour and normal
    b.use_pass_direct = b.use_pass_indirect = False
    b.use_pass_color = True
    bpy.ops.object.bake(type='DIFFUSE', use_clear=False)
    alb = np.clip(grab(), 0, 1)
    bpy.ops.object.bake(type='NORMAL', use_clear=False, normal_space='OBJECT')
    nor = grab() * 2 - 1
    print(f'  guides {time.time() - t0:.0f}s', flush=True)
    s.cycles.samples = spp
    b.use_pass_direct = b.use_pass_indirect = True
    if g in LM:
        b.use_pass_color = False
        bpy.ops.object.bake(type='DIFFUSE', use_clear=False)
    else:
        b.use_pass_color = b.use_pass_diffuse = b.use_pass_glossy = b.use_pass_transmission = b.use_pass_emit = True
        bpy.ops.object.bake(type='COMBINED', use_clear=False)
    a = denoise.denoise(grab(False), None if g in LM else alb, None if g in LM else nor)
    np.save(OUT / f'{g}.npy', a.astype(np.float16))
    # hand the geometry on
    for m in [m for m in low.data.materials]:
        pass
    low['nodes'] = json.dumps(nodes)
    for o in list(bpy.data.objects):
        if o != low:
            bpy.data.objects.remove(o)
    bpy.data.images.remove(img)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / f'{g}.blend'), compress=False)
    print(f'baked {g} {px}px {time.time() - t0:.0f}s', flush=True)


def probe():
    load(True)
    s = bpy.context.scene
    keep = {'shell', 'room', 'scaffold', 'lamps', 'stage', 'top', 'st_outlaw', 'st_ronin', 'st_hunter', 'st_tempest'}
    c = bpy.data.cameras.new('Probe')
    c.type = 'PANO'
    c.panorama_type = 'EQUIRECTANGULAR'
    o = bl.link(bpy.data.objects.new('Probe', c))
    o.location = (0, 0, 1.25)
    o.rotation_euler = (math.pi / 2, 0, 0)
    s.camera = o
    bl.cycles((1024, 512), 96)
    s.render.image_settings.file_format = 'OPEN_EXR'
    s.render.image_settings.color_depth = '16'
    s.view_settings.view_transform = 'Raw' if 'Raw' in [v.name for v in s.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Standard'
    s.view_settings.look = 'None'
    s.view_settings.exposure = 0
    s.render.filepath = str(OUT / 'probe.exr')
    bpy.ops.render.render(write_still=True)
    print('probe done', flush=True)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == '--probe':
        probe()
    else:
        for g in a:
            bake(g)
