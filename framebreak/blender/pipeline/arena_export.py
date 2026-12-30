"""Pack the lit arena for the game: one geometry GLB, light sheets, tiled textures and a small environment map.

usage: arena_export.py [--geo] [--tex] [--env]     (no flag = everything)
"""
import json
import math
import sys

sys.path.insert(0, __file__.rsplit('/', 1)[0])
import bpy
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image

import arena as AR
import bl
import mats as M
from arena_bake import LM, OUT
from paths import ASSETS, WORK

DST = ASSETS / 'arena'
DST.mkdir(exist_ok=True)
GROUPS = ['shell', 'top', 'stage', 'scaffold', 'room', 'lamps', 'st_outlaw', 'st_ronin', 'st_hunter', 'st_tempest']
FLAT = {'Set steel': ('#70747a', .45, .9), 'Set copper': ('#7d4a2d', .42, .9), 'Set brass': ('#8a6a35', .4, .9)}


def encode(a, path, q, lossless=False):
    """Linear HDR -> cube-root-encoded 8 bit plus one scale factor. Decoding is c*c*c*scale, which keeps steps small in dark corners."""
    a = np.maximum(np.nan_to_num(a.astype(np.float32)), 0)
    scale = float(max(np.quantile(a.max(2), .9992), .05))
    b = np.cbrt(np.clip(a / scale, 0, 1)) * 255 + np.random.default_rng(1).uniform(-.5, .5, a.shape)
    Image.fromarray(np.clip(b + .5, 0, 255).astype(np.uint8)[::-1]).save(path, quality=q, method=6, lossless=lossless, exact=True)
    return round(scale, 4)


def plain(name):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = False
    m.use_backface_culling = False
    return m


def pivots(meta):
    p = {'turntable': (0, 0, 0), 'bag': meta['bag'], 'paper_a': [*meta['paper'][:3]], 'paper_b': [*meta['paper'][:3]], 'water_ring': meta['water_ring'][:3]}
    for i, (x, y, z, t) in enumerate(meta['lamps']):
        p[f'lamp_{i + 1}'] = (x, y, t)
    return {k: Vector(v) for k, v in p.items()}


def geometry(meta, tiles):
    P = pivots(meta)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    done = []

    def bring(path, want):
        with bpy.data.libraries.load(str(path)) as (src, dst):
            dst.objects = [o for o in src.objects if want(o)]
        return [o for o in dst.objects if o and o.type == 'MESH']

    def place(o, name, node):
        if o.modifiers:
            bpy.context.scene.collection.objects.link(o)
            bl.apply_modifiers(o)
        elif not o.users_collection:
            bpy.context.scene.collection.objects.link(o)
        o.data.transform(o.matrix_world)
        o.matrix_world = Matrix.Identity(4)
        o.parent = None
        if node in P:
            o.data.transform(Matrix.Translation(-P[node]))
            o.location = P[node]
        o.name = o.data.name = name + ('@' + node if node else '')
        for k in list(o.keys()):
            del o[k]
        done.append(o)
        return o
    for g in GROUPS:
        if not (OUT / f'{g}.blend').exists():
            print('missing', g)
            continue
        low = bring(OUT / f'{g}.blend', lambda n: n == g)[0]
        low.name = low.data.name = '_src'
        nodes = json.loads(low.get('nodes', '[]'))
        me = low.data
        if g in LM:
            for s in low.material_slots:
                mt = s.material
                if 'tile' in mt:
                    tiles[mt.name] = json.loads(mt['tile'])
                else:
                    tiles[mt.name] = dict(flat=FLAT.get(mt.name, ('#777777', .6, 0)))
                s.material = plain(mt.name + ' ')
        else:
            me.uv_layers.remove(me.uv_layers['UVMap'])
            me.materials.clear()
            me.materials.append(plain('baked_' + g))
        nf = np.empty(len(me.polygons), np.float32)
        me.attributes['node'].data.foreach_get('value', nf)
        nf = nf.round().astype(int)
        # two duct and pipe kits came as loose pieces hanging in the air: leave them out
        cen = np.empty(len(me.polygons) * 3, np.float32)
        me.polygons.foreach_get('center', cen)
        x, y, z = cen.reshape(-1, 3).T
        if g == 'room':
            nf[(x < -9.0) & (y > 12.0) & (z > 4.2) & (z < 6.4)] = -1
        if g == 'st_tempest':
            a = -((x + 10.2) * -.8693 + (y + 5.8) * -.4943)
            nf[(a < -2.32) & (z < 2.4)] = -1
        for a in [a.name for a in me.attributes if a.name in ('node', 'part', 'own', 'oid')]:
            me.attributes.remove(me.attributes[a])
        import bmesh
        for i, nd in enumerate([''] + nodes):
            if not (nf == i).any():
                continue
            o = bpy.data.objects.new('x', me.copy())
            if nodes or (nf < 0).any():
                bm = bmesh.new()
                bm.from_mesh(o.data)
                bm.faces.ensure_lookup_table()
                bmesh.ops.delete(bm, geom=[f for f in bm.faces if nf[f.index] != i], context='FACES')
                bm.to_mesh(o.data)
                bm.free()
            place(o, g, nd)
    raw = bring(WORK / 'arena_raw.blend', lambda n: True)
    glows = {}
    for o in raw:
        if 'glow' in o:
            glows.setdefault((o['glow'], o.get('node', '')), []).append(o)
        elif o.get('node') == 'screen':
            o.data.materials.clear()
            o.data.materials.append(plain('screen'))
            place(o, 'screen', '')
    # insetting the font leaves spikes on sharp corners: level each word's faces to its own cap height
    z = [bl.coords(o)[:, 2].max() for o in glows[('sign_a', '')]]
    for o in glows[('sign_a', '')]:
        c = bl.coords(o)
        c[:, 2] = np.minimum(c[:, 2], np.median(z))
        bl.set_coords(o, c)
    info = {}
    for (n, nd), os_ in glows.items():
        m = os_[0].data.materials[0]
        info[n] = dict(color=[round(x, 4) for x in m['color']], strength=m['strength'])
        for o in os_:
            if not o.users_collection:
                bpy.context.scene.collection.objects.link(o)
        j = bl.join(os_, 'glow_' + n) if len(os_) > 1 else os_[0]
        while len(j.data.uv_layers):
            j.data.uv_layers.remove(j.data.uv_layers[0])
        j.data.materials.clear()
        j.data.materials.append(plain('glow_' + n))
        place(j, 'glow_' + n, nd)
    for o in list(bpy.data.objects):
        if o not in done:
            bpy.data.objects.remove(o)
    print('exporting', [(o.name, len(o.data.polygons)) for o in done])
    bpy.ops.export_scene.gltf(filepath=str(WORK / 'arena_geo.glb'), export_format='GLB', export_yup=True, export_materials='EXPORT', export_normals=True, export_tangents=False, export_attributes=False, export_extras=False, export_apply=False, export_vertex_color='NONE', export_animations=False, export_cameras=False, export_lights=False)
    return info


def textures(tiles, sheets):
    for g in GROUPS:
        if (OUT / f'{g}.npy').exists():
            sheets[g] = encode(np.load(OUT / f'{g}.npy'), DST / f'light_{g}.webp', 92 if g in LM else 90)
    for t in tiles.values():
        if 'tex' not in t:
            continue
        for kind, key, q in (('diff', 'c', 84), ('nor', 'n', 88), ('arm', 'a', 78)):
            p = DST / f"{t['tex']}_{key}.webp"
            if not p.exists():
                Image.open(M.f(t['tex'], kind)).convert('RGB').resize((1024, 1024), Image.LANCZOS).save(p, quality=q, method=6)
    ch = Image.open(WORK / 'art' / 'chart.png').convert('RGB')
    ch.resize((2048, 2048), Image.LANCZOS).save(DST / 'chart.webp', quality=88, method=6)


def env():
    """512 x 256 equirect, rolled a quarter turn so its centre faces +X the way three.js expects."""
    i = bpy.data.images.load(str(OUT / 'probe.exr'))
    w, h = i.size
    a = np.empty(w * h * 4, np.float32)
    i.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)[..., :3].reshape(h // 2, 2, w // 2, 2, 3).mean((1, 3))
    return encode(np.roll(a, -a.shape[1] // 4, 1), DST / 'env.webp', 100, True)


if __name__ == '__main__':
    flags = set(sys.argv[1:])
    every = not flags
    jp = DST / 'arena.json'
    data = json.loads(jp.read_text()) if jp.exists() else {}
    data['meta'] = json.loads((WORK / 'arena_meta.json').read_text())
    if every or '--geo' in flags:
        data['tiles'] = {}
        data['glow'] = geometry(data['meta'], data['tiles'])
    if every or '--tex' in flags:
        data['sheets'] = {}
        textures(data['tiles'], data['sheets'])
    if every or '--env' in flags:
        data['env'] = env()
    jp.write_text(json.dumps(data, separators=(',', ':')))
    print('sheets', data.get('sheets'), 'tiles', list(data.get('tiles', {})))
