"""Turns a built fighter into a shippable asset: joined groups, atlases, Cycles bakes, GLB + metadata."""
import json
import math
import time

import bmesh
import bpy
import numpy as np

import bl
import rig
from fighter import FACE
from paths import ASSETS, BLENDS, WORK

DETAIL = {'none': 0, 'weave': 1, 'linen': 2, 'leather': 3, 'metal': 4, 'skin': 5, 'hair': 6, 'clay': 7, 'silk': 8, 'rubber': 9, 'eye': 0}


def loops(me, layer):
    uv = np.empty(len(me.loops) * 2, dtype=np.float32)
    me.uv_layers[layer].data.foreach_get('uv', uv)
    li = np.empty(len(me.loops), dtype=np.int32)
    me.loops.foreach_get('vertex_index', li)
    return uv.reshape(-1, 2).astype(np.float64), li


def islands(me, uv, li, side):
    """Union-find over (vertex, uv, side) keys -> island id per polygon.
    `side` keeps a lining apart from its outer face even though both inherit the same UVs."""
    key = {}
    parent = []

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    q = np.round(uv * 4096).astype(np.int64)
    ids = np.empty(len(li), dtype=np.int64)
    for i, (v, (a, b), w) in enumerate(zip(li.tolist(), q.tolist(), side.tolist())):
        k = (v, a, b, w)
        if k not in key:
            key[k] = len(parent)
            parent.append(len(parent))
        ids[i] = key[k]
    out = np.empty(len(me.polygons), dtype=np.int64)
    for p in me.polygons:
        s = p.loop_start
        r = find(ids[s])
        for l in range(s + 1, s + p.loop_total):
            o = find(ids[l])
            if o != r:
                parent[o] = r
        out[p.index] = 0
    for p in me.polygons:
        out[p.index] = find(ids[p.loop_start])
    return np.unique(out, return_inverse=True)[1]


def atlas(o, factor, maxlen=.55, margin=.0035):
    """Pack an 'Atlas' UV layer from the metric layer. factor: per-polygon importance."""
    me = o.data
    uv, li = loops(me, 0)
    start = np.empty(len(me.polygons), dtype=np.int32)
    tot = np.empty(len(me.polygons), dtype=np.int32)
    me.polygons.foreach_get('loop_start', start)
    me.polygons.foreach_get('loop_total', tot)
    pid = np.repeat(np.arange(len(tot)), tot)
    co = bl.coords(o)
    cen = np.stack([np.bincount(pid, uv[:, k]) / tot for k in (0, 1)], 1)
    area = np.empty(len(me.polygons), dtype=np.float32)
    me.polygons.foreach_get('area', area)
    # signed UV area per polygon
    nxt = np.arange(len(li)) + 1
    nxt[start + tot - 1] = start
    signed = np.bincount(pid, uv[:, 0] * uv[nxt, 1] - uv[nxt, 0] * uv[:, 1]) / 2
    a2 = np.abs(signed)
    mat = np.empty(len(me.polygons), dtype=np.int32)
    me.polygons.foreach_get('material_index', mat)
    isl = islands(me, uv, li, (mat * 2 + (signed < 0))[pid])
    # the hidden side of thickened parts of one material needs very few texels
    face = np.bincount(isl, np.where(signed < 0, area, 0))
    n = isl.max() + 1
    m_of = np.zeros(n, dtype=int)
    m_of[isl] = mat
    part = np.empty(len(me.polygons), dtype=np.float32)
    me.attributes['part'].data.foreach_get('value', part)
    p_of = np.zeros(n, dtype=int)
    p_of[isl] = part.astype(int)
    tot_a = np.bincount(isl, area, n)
    neg = face > tot_a * .5
    for q in np.unique(p_of):
        g = np.nonzero(p_of == q)[0]
        for mm in np.unique(m_of[g]):
            h = g[m_of[g] == mm]
            if neg[h].any() and (~neg[h]).any():
                big = tot_a[h[neg[h]]].sum() / tot_a[h[~neg[h]]].sum()
                if .4 < big < 2.5:
                    factor = np.where(np.isin(isl, h[neg[h]]), factor * .4, factor)
    n = isl.max() + 1
    k = np.sqrt(np.bincount(isl, area, n) / np.maximum(np.bincount(isl, a2, n), 1e-14))
    k *= np.bincount(isl, factor * area, n) / np.maximum(np.bincount(isl, area, n), 1e-12)
    uv = uv * np.minimum(k, 1e3)[isl][pid][:, None]
    cen = cen * np.minimum(k, 1e3)[isl][:, None]
    # chop ribbons longer than maxlen so they fit the sheet
    maxlen = min(maxlen, .72 * math.sqrt(float((area * np.minimum(k, 1e3)[isl] ** 2 * a2 / np.maximum(area, 1e-12)).sum()) / .74))
    for ax in (0, 1):
        lo = np.full(n, 1e9)
        np.minimum.at(lo, isl, cen[:, ax])
        cell = np.floor((cen[:, ax] - lo[isl]) / maxlen)
        isl = np.unique(np.stack([isl, cell.astype(int)], 1), axis=0, return_inverse=True)[1].ravel()
        n = isl.max() + 1
    import pack
    # polygons are quads or triangles after decimation; larger caps become fans
    T, TI = [], []
    for k in range(1, int(tot.max()) - 1):
        ok = tot > k + 1
        T.append(np.stack([uv[start[ok]], uv[start[ok] + k], uv[start[ok] + k + 1]], 1))
        TI.append(isl[ok])
    T, TI = np.concatenate(T), np.concatenate(TI)
    placed = pack.pack(T, TI, n)
    for _ in range(2):                                 # rescale until the sheet is actually full
        again = pack.pack(T, TI, n, fill=placed[-2])
        if again[-1] <= placed[-1] + .004:
            break
        placed = again
    uv = pack.apply(uv, isl[pid], *placed[:-2])
    print(f'    sheet use {placed[-1]:.0%}', flush=True)
    layer = me.uv_layers.new(name='Atlas')
    layer.data.foreach_set('uv', uv.astype(np.float32).ravel())
    me.uv_layers.active = layer
    return n


def decimate(o, ratio):
    if ratio >= .999:
        return o
    m = o.modifiers.new('Dec', 'DECIMATE')
    m.ratio = ratio
    m.use_collapse_triangulate = True
    # must run before the armature
    bl.activate(o)
    while o.modifiers[0].name != 'Dec':
        bpy.ops.object.modifier_move_up(modifier='Dec')
    bpy.ops.object.modifier_apply(modifier='Dec')
    return o


def rewire(mats, mode, image):
    """Point each material's surface at an emission of the channel we want and select the bake target."""
    undo = []
    for m in mats:
        t = m.node_tree
        out = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL')
        p = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED')
        N = bl.Nodes(t)
        made = []
        img = N.new('ShaderNodeTexImage', image=image)
        made.append(img)
        for n in t.nodes:
            n.select = False
        img.select = True
        t.nodes.active = img
        if mode != 'normal':
            e = N.new('ShaderNodeEmission')
            made.append(e)

            def src(name):
                s = p.inputs[name]
                return s.links[0].from_socket if s.links else s.default_value
            if mode == 'color':
                c = src('Base Color')
                N.set(e.inputs[0], c if isinstance(c, bpy.types.NodeSocket) else tuple(c))
            elif mode == 'emit':
                c = src('Emission Color')
                N.set(e.inputs[0], c if isinstance(c, bpy.types.NodeSocket) else tuple(c))
                e.inputs[1].default_value = min(1.0, p.inputs['Emission Strength'].default_value)
            elif mode == 'ao':
                ao = N.new('ShaderNodeAmbientOcclusion', samples=16)
                ao.inputs['Distance'].default_value = .16
                made.append(ao)
                N.set(e.inputs[0], ao.outputs['Color'])
            else:
                c = N.new('ShaderNodeCombineColor', {0: 1.0, 1: src('Roughness'), 2: src('Metallic')})
                made.append(c)
                N.set(e.inputs[0], c.outputs[0])
            old = out.inputs['Surface'].links[0].from_socket
            t.links.new(e.outputs[0], out.inputs['Surface'])
            undo.append((t, out, old, made))
        else:
            undo.append((t, None, None, made))
    return undo


def restore(undo):
    for t, out, old, made in undo:
        if out:
            t.links.new(old, out.inputs['Surface'])
        for n in made:
            t.nodes.remove(n)


def bake(o, high, name, size, channels=('color', 'orm', 'normal'), samples=(3, 6, 4)):
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.cycles.use_denoising = False
    s.render.bake.margin = max(4, size // 256)
    s.render.bake.margin_type = 'EXTEND'
    out = {}
    mats = [m for m in o.data.materials if m]
    jobs = list(zip(channels, samples))
    if 'orm' in channels:
        jobs.append(('ao', 2))                       # soft occlusion only needs half resolution
    for ch, spp in jobs:
        t0 = time.time()
        px = size // 2 if ch == 'ao' else size
        img = bpy.data.images.new(f'{name}_{ch}', px, px, alpha=False, float_buffer=False)
        img.colorspace_settings.name = 'sRGB' if ch in ('color', 'emit') else 'Non-Color'
        img.generated_color = (.5, .5, 1, 1) if ch == 'normal' else (.05, .05, .05, 1)
        s.cycles.samples = spp
        undo = rewire(mats, ch, img)
        for q in bpy.context.view_layer.objects:
            q.select_set(False)
        o.data.uv_layers.active = o.data.uv_layers['Atlas']
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        b = s.render.bake
        b.use_selected_to_active = False
        if ch == 'normal' and high is not None:
            high.hide_render = False
            high.select_set(True)
            b.use_selected_to_active = True
            b.cage_extrusion, b.max_ray_distance = .0016, .0045
            # the high copy carries the same materials: its image node must not be the target
        bpy.ops.object.bake(type='NORMAL' if ch == 'normal' else 'EMIT', use_clear=False)
        if high is not None:
            high.hide_render = True
        restore(undo)
        p = WORK / 'bake' / f'{name}_{ch}.png'
        p.parent.mkdir(exist_ok=True)
        img.filepath_raw = str(p)
        img.file_format = 'PNG'
        img.save()
        out[ch] = p
        print(f'  baked {name}_{ch} {px}px {time.time() - t0:.1f}s', flush=True)
    if 'ao' in out:
        from PIL import Image, ImageFilter
        ao = Image.open(out.pop('ao')).convert('L').filter(ImageFilter.GaussianBlur(.8)).resize((size, size), Image.BICUBIC)
        ao = Image.fromarray((255 * (np.asarray(ao, dtype=np.float32) / 255) ** 1.2).astype(np.uint8))
        _, g, b = Image.open(out['orm']).convert('RGB').split()
        Image.merge('RGB', (ao, g, b)).save(out['orm'])
    return out


def baked_material(name, maps, two_sided=False, alpha=None, **k):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N = bl.Nodes(m.node_tree)
    p = bl.principled(m)
    uv = N.new('ShaderNodeUVMap', uv_map='Atlas').outputs[0]
    c = N.tex(maps['color'], True, uv)
    N.set(p.inputs['Base Color'], c.outputs[0])
    if 'orm' in maps:
        s = N.new('ShaderNodeSeparateColor', {'Color': N.tex(maps['orm'], False, uv)})
        N.set(p.inputs['Roughness'], s.outputs[1])
        N.set(p.inputs['Metallic'], s.outputs[2])
        # the exporter reads occlusion from this group
        g = bpy.data.node_groups.get('glTF Material Output')
        if g is None:
            g = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree')
            g.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
            g.nodes.new('NodeGroupInput')
        n = m.node_tree.nodes.new('ShaderNodeGroup')
        n.node_tree = g
        N.set(n.inputs['Occlusion'], s.outputs[0])
    if 'normal' in maps:
        N.set(p.inputs['Normal'], N.new('ShaderNodeNormalMap', {'Color': N.tex(maps['normal'], False, uv)}, uv_map='Atlas'))
    if 'emit' in maps:
        N.set(p.inputs['Emission Color'], N.tex(maps['emit'], True, uv))
        p.inputs['Emission Strength'].default_value = 1.0
    m.use_backface_culling = not two_sided
    return m


def finish(f, sizes=None, ratios=None, factors=None, save=True, default_ratio=1.0):
    """sizes: group -> px; ratios: name prefix -> keep fraction; factors: name prefix -> texel importance."""
    t0 = time.time()
    name = f.name
    sizes = {'skin': 2048, 'outfit': 2048, 'gear': 1024, 'hair': 1024, 'eye': 512, 'hair_face': 256, **(sizes or {})}
    ratios, factors = ratios or {}, factors or {}

    def look(table, key, default=1.0):
        best = [k for k in table if key.startswith(k)]
        return table[max(best, key=len)] if best else default
    f.bind_all()
    groups, all_parts, nodes = {}, [], {}
    for p in f.parts:
        o = p['obj']
        g = p['group']
        if g == 'mouth':
            g = 'skin'
        me = o.data
        me.attributes.new('_detail', 'FLOAT', 'POINT').data.foreach_set('value', np.full(len(me.vertices), DETAIL[p['detail']], dtype=np.float32))
        nid = 0
        if p.get('node'):
            nodes.setdefault(p['node'], len(nodes) + 1)
            nid = nodes[p['node']]
        me.attributes.new('node', 'FLOAT', 'FACE').data.foreach_set('value', np.full(len(me.polygons), nid, dtype=np.float32))
        me.attributes.new('part', 'FLOAT', 'FACE').data.foreach_set('value', np.full(len(me.polygons), len(all_parts), dtype=np.float32))
        all_parts.append(o.name)
        fac = look(factors, o.name)
        a = me.attributes.new('importance', 'FLOAT', 'FACE')
        a.data.foreach_set('value', np.full(len(me.polygons), fac, dtype=np.float32))
        if 'tone' not in me.attributes:
            me.attributes.new('tone', 'FLOAT', 'POINT')
        while len(me.uv_layers) > 1:
            me.uv_layers.remove(me.uv_layers[-1])
        if not me.uv_layers:
            import kit
            kit.uv_box(o)
        me.uv_layers[0].name = 'Fabric'
        key = g + ('_face' if p['morph'] and g in ('hair', 'lash') else '')
        p['ratio'] = 1.0 if p['morph'] or len(o.data.polygons) < 60 else look(ratios, o.name, default_ratio)
        groups.setdefault(key, []).append(p)
    result = {}
    all_low = []
    for key, ps in groups.items():
        dec = any(p['ratio'] < .999 for p in ps)
        high = None
        if dec:
            c = []
            for p in ps:
                q = p['obj'].copy()
                q.data = p['obj'].data.copy()
                bl.link(q)
                c.append(q)
            high = bl.join(c, f'{name}_{key}_high')
            bl.right_side_out(high)
            for m in list(high.modifiers):
                high.modifiers.remove(m)
            high.hide_render = True
            for p in ps:
                decimate(p['obj'], p['ratio'])
        if key == 'skin':                               # head gets most of the skin sheet
            o = next(p['obj'] for p in ps if p['obj'].name.endswith('_skin'))
            w = np.array([o.vertex_groups[v.groups[int(np.argmax([g.weight for g in v.groups]))].group].name for v in o.data.vertices])
            imp = {'head': 3.0, 'neck': 1.5}
            val = [imp.get(w[p.vertices[0]], 1.3 if w[p.vertices[0]].startswith(('hand',) + tuple(rig.FINGERS)) else .75) for p in o.data.polygons]
            o.data.attributes['importance'].data.foreach_set('value', np.array(val, dtype=np.float32))
        low = bl.join([p['obj'] for p in ps], f'{name}_{key}')
        bl.right_side_out(low)
        all_low.append((key, low, high))
    write_meta(f)
    print(f'  joined {time.time() - t0:.1f}s', {k: sum(len(p.vertices) - 2 for p in o.data.polygons) for k, o, _ in all_low}, flush=True)
    maps = {}
    for key, low, high in all_low:
        base = key.split('_')[0]
        if key == 'lash_face':
            continue
        fac = np.empty(len(low.data.polygons), dtype=np.float32)
        low.data.attributes['importance'].data.foreach_get('value', fac)
        t1 = time.time()
        if key == 'hair_face':              # every strand samples one shared sheet: length by tone
            me = low.data
            uv, _ = loops(me, 0)
            uv = np.stack([np.clip(uv[:, 0] / .03, .01, .99), uv[:, 1] * .98 + .01], 1)
            me.uv_layers.new(name='Atlas').data.foreach_set('uv', uv.astype(np.float32).ravel())
            n = 1
        else:
            n = atlas(low, fac)
        print(f'  atlas {key}: {n} islands {time.time() - t1:.1f}s', flush=True)
    # hair and facial hair share one look but separate sheets; both small
    for key, low, high in all_low:
        if key == 'lash_face':
            continue
        px = sizes.get(key, sizes.get(key.split('_')[0], 1024) // (2 if key.endswith('_face') else 1))
        ch = ('color', 'normal') if key == 'eye' else ('color', 'orm', 'normal')
        if f.meta.get('emissive') and key in f.meta['emissive']:
            ch = ch + ('emit',)
        maps[key] = bake(low, high, f'{name}_{key}', px, ch, (3, 2, 3, 2))
    for key, low, high in all_low:
        if high is not None:
            bpy.data.objects.remove(high)
        me = low.data
        if key == 'lash_face':
            mat = bpy.data.materials.new(f'{name}_lash')
            mat.use_nodes = True
            N = bl.Nodes(mat.node_tree)
            t = N.tex(f.lash_png, True)
            p = bl.principled(mat)
            p.inputs['Base Color'].default_value = (.01, .008, .007, 1)
            N.set(p.inputs['Alpha'], t.outputs[1])
            N.set(p.inputs['Base Color'], t.outputs[0])
        else:
            mat = baked_material(f'{name}_{key}', maps[key], two_sided=key in ('hair', 'hair_face') or key == 'outfit' and not (f.meta.get('rigid') or name in ('ronin', 'tempest')))      # closed shells are drawn from one side, so no lining shows through
            # TEXCOORD_0 = Atlas, TEXCOORD_1 = Fabric (metres)
            au, _ = loops(me, 'Atlas')
            fu, _ = loops(me, 'Fabric')
            me.uv_layers['Fabric'].data.foreach_set('uv', au.astype(np.float32).ravel())
            me.uv_layers['Atlas'].data.foreach_set('uv', fu.astype(np.float32).ravel())
            me.uv_layers['Fabric'].name = 'tmp'
            me.uv_layers['Atlas'].name = 'Fabric'
            me.uv_layers['tmp'].name = 'Atlas'
            me.uv_layers.active = me.uv_layers[0]
        me.materials.clear()
        me.materials.append(mat)
        me.polygons.foreach_set('material_index', np.zeros(len(me.polygons), dtype=np.int32))
        nid = np.empty(len(me.polygons), dtype=np.float32)
        me.attributes['node'].data.foreach_get('value', nid)
        for a in ('importance', 'tone', 'along', 'part', 'node'):
            if a in me.attributes:
                me.attributes.remove(me.attributes[a])
        result[key] = low
        # detachable plates become their own objects but keep the shared sheet
        ids = np.round(nid).astype(np.int32)
        if ids.any():
            names = {v: k for k, v in nodes.items()}
            used = np.unique(ids)
            for u in used[used > 0]:
                c = low.copy()
                c.data = low.data.copy()
                bl.link(c)
                c.name = c.data.name = f'{name}_{names[int(u)]}'
                bm = bl.bm_edit(c)
                bm.faces.ensure_lookup_table()
                bmesh.ops.delete(bm, geom=[q for q in bm.faces if ids[q.index] != u], context='FACES')
                bl.bm_done(bm, c)
                result[names[int(u)]] = c
            bm = bl.bm_edit(low)
            bm.faces.ensure_lookup_table()
            bmesh.ops.delete(bm, geom=[q for q in bm.faces if ids[q.index] != 0], context='FACES')
            bl.bm_done(bm, low)
    export(f, result)
    if save:
        clean_blend(f)
    print(f'{name} finished {time.time() - t0:.1f}s', flush=True)
    return result


def export(f, objs):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in objs.values():
        o.select_set(True)
    f.arm.select_set(True)
    bpy.context.view_layer.objects.active = f.arm
    path = WORK / 'glb' / f'{f.name}.glb'
    path.parent.mkdir(exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_selection=True, export_yup=True, export_apply=False, export_animations=False, export_morph=True, export_morph_normal=True,
                              export_morph_tangent=False, export_skins=True, export_influence_nb=4, export_all_influences=False, export_attributes=True, export_image_format='AUTO', export_tangents=False,
                              export_materials='EXPORT', export_def_bones=False, export_extras=False, export_rest_position_armature=True)
    print('  exported', path, path.stat().st_size // 1024, 'KB', flush=True)


def write_meta(f):
    (WORK / 'glb').mkdir(exist_ok=True)
    meta = f.sk.json()
    meta['name'] = f.name
    meta['stature'] = f.spec['stature']
    meta['chains'] = [dict(name=c.name, parent=c.parent, bones=c.bones, joints=c.joints.round(5).tolist(), **{k: v for k, v in c.cfg.items()}) for c in f.chains]
    meta['sockets'] = f.sockets
    meta['face'] = list(FACE)
    meta['meta'] = f.meta
    meta['capsules'] = capsules(f)
    (WORK / 'glb' / f'{f.name}.json').write_text(json.dumps(meta))


def capsules(f):
    """Body collision volumes for runtime cloth, measured from the actual anatomy."""
    out = []
    spec = [('pelvis', 'torso', .0, 1.0), ('spine_1', 'torso', 0, 1), ('spine_2', 'torso', 0, 1), ('chest', 'torso', 0, .8), ('head', 'headsurf', .0, .6)]
    for k in 'lr':
        spec += [(f'thigh_{k}', 'leg_' + k, .05, 1), (f'calf_{k}', 'leg_' + k, 0, 1), (f'upperarm_{k}', 'arm_' + k, .1, 1), (f'lowerarm_{k}', 'arm_' + k, 0, 1)]
    for bone, s, a, b in spec:
        srf = getattr(f, s) if hasattr(f, s) else f.limb[s]
        q = f.sk[bone]
        d = q['tail'] - q['head']
        rs = []
        for t in np.linspace(a, b, 4):
            c = q['head'] + d * t
            hit = [srf.ray(c, q['rot'][:, 0] * math.cos(w) + q['rot'][:, 2] * math.sin(w), last=False) for w in np.linspace(0, 2 * np.pi, 10, endpoint=False)]
            hit = [h for h in hit if h]
            rs.append(np.mean(hit) if hit else .06)
        out.append(dict(bone=bone, a=round(a * q['length'], 4), b=round(b * q['length'], 4), ra=round(float(np.mean(rs[:2])), 4), rb=round(float(np.mean(rs[2:])), 4)))
    return out


def clean_blend(f):
    for m in list(bpy.data.materials):
        if m.users == 0:
            bpy.data.materials.remove(m)
    bpy.data.orphans_purge(do_recursive=True)
    p = WORK / 'blend' / f'{f.name}.blend'
    p.parent.mkdir(exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(p), compress=True)
