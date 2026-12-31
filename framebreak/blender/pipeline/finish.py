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


def cells(tri, cell, lo, width):
    """Flat ids of the grid cells whose centres lie inside a triangle fan (k,3,2)."""
    out = []
    for a, b, c in tri:
        d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(d) < 1e-14:
            continue
        x0, x1 = min(a[0], b[0], c[0]), max(a[0], b[0], c[0])
        y0, y1 = min(a[1], b[1], c[1]), max(a[1], b[1], c[1])
        i = np.arange(math.ceil((x0 - lo[0]) / cell - .5), math.floor((x1 - lo[0]) / cell - .5) + 1)
        j = np.arange(math.ceil((y0 - lo[1]) / cell - .5), math.floor((y1 - lo[1]) / cell - .5) + 1)
        if not len(i) or not len(j):
            continue
        X, Y = np.meshgrid(lo[0] + (i + .5) * cell, lo[1] + (j + .5) * cell)
        u = ((X - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (Y - a[1])) / d
        v = ((b[0] - a[0]) * (Y - a[1]) - (X - a[0]) * (b[1] - a[1])) / d
        m = (u > 1e-9) & (v > 1e-9) & (u + v < 1 - 1e-9)
        if m.any():
            I, K = np.meshgrid(i, j)
            out.append(K[m] * width + I[m])
    return np.concatenate(out) if out else np.empty(0, int)


def untangle(uv, li, start, tot, isl, cell=.0025):
    """A pattern piece may cross over itself once it is laid flat. Cut such pieces: grow each chart face by face and leave out what would land on taken ground."""
    import heapq
    n = isl.max() + 1
    out, nxt = isl.copy(), n
    order = np.argsort(isl, kind='stable')
    cut = np.searchsorted(isl[order], np.arange(n + 1))
    made = 0
    for i in range(n):
        F = order[cut[i]:cut[i + 1]]
        if len(F) < 8:
            continue
        P = [uv[start[f]:start[f] + tot[f]] for f in F]
        lo, hi = np.min([p.min(0) for p in P], 0), np.max([p.max(0) for p in P], 0)
        w = int((hi[0] - lo[0]) / cell) + 2
        h = int((hi[1] - lo[1]) / cell) + 2
        C = [cells([(p[0], p[k], p[k + 1]) for k in range(1, len(p) - 1)], cell, lo, w) for p in P]
        cnt = np.bincount(np.concatenate(C), minlength=w * h) if any(len(c) for c in C) else np.zeros(1, int)
        if (cnt > 1).sum() <= max(6, .003 * (cnt > 0).sum()):
            continue
        by = {}
        for q, f in enumerate(F):
            for v in li[start[f]:start[f] + tot[f]]:
                by.setdefault(int(v), []).append(q)
        mid = np.array([p.mean(0) for p in P])
        size = np.array([len(c) for c in C])
        left = np.ones(len(F), dtype=bool)
        first = True
        while left.any():
            seed = int(np.argmax(np.where(left, size, -1)))
            taken = np.zeros(w * h, dtype=bool)
            heap, seen, chart = [(0.0, seed)], {seed}, []
            while heap:
                _, q = heapq.heappop(heap)
                if len(C[q]) and taken[C[q]].sum() > .12 * len(C[q]):
                    continue
                taken[C[q]] = True
                chart.append(q)
                left[q] = False
                for v in li[start[F[q]]:start[F[q]] + tot[F[q]]]:
                    for r in by[int(v)]:
                        if left[r] and r not in seen:
                            seen.add(r)
                            heapq.heappush(heap, (float(np.linalg.norm(mid[r] - mid[seed])), r))
            if not first:
                out[F[chart]] = nxt
                nxt += 1
            first = False
        made += 1
    return np.unique(out, return_inverse=True)[1].ravel(), made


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
    ln = np.empty(len(me.vertices), dtype=np.float32)
    me.attributes['lining'].data.foreach_get('value', ln)
    ln = np.bincount(pid, ln[li]) / tot > .99                   # the inside of a garment is seen in glimpses: fewer texels
    lined = np.unique(p_of[isl[ln]])
    factor = np.where(ln, factor * .5, factor)
    for q in np.setdiff1d(np.unique(p_of), lined):
        g = np.nonzero(p_of == q)[0]
        for mm in np.unique(m_of[g]):
            h = g[m_of[g] == mm]
            if neg[h].any() and (~neg[h]).any():
                big = tot_a[h[neg[h]]].sum() / tot_a[h[~neg[h]]].sum()
                if .4 < big < 2.5:
                    factor = np.where(np.isin(isl, h[neg[h]]), factor * .4, factor)
    n = isl.max() + 1
    # true size for every island, judged against the rest of its garment: a sliver with collapsed UVs must not be blown up to metres
    A, U = np.bincount(isl, area, n), np.bincount(isl, a2, n)
    whole = np.sqrt(np.bincount(p_of, A) / np.maximum(np.bincount(p_of, U), 1e-14))[p_of]
    k = np.clip(np.sqrt(A / np.maximum(U, 1e-14)), whole / 2.5, whole * 2.5)
    k *= np.bincount(isl, factor * area, n) / np.maximum(np.bincount(isl, area, n), 1e-12)
    uv = uv * np.minimum(k, 1e3)[isl][pid][:, None]
    cen = cen * np.minimum(k, 1e3)[isl][:, None]
    grown = np.minimum(k, 1e3)[isl]
    isl, crossed = untangle(uv, li, start, tot, isl)
    n = isl.max() + 1
    # chop ribbons longer than maxlen so they fit the sheet
    maxlen = min(maxlen, .72 * math.sqrt(float((grown ** 2 * a2).sum()) / .74))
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
    print(f'    sheet use {placed[-1]:.0%}, {crossed} pieces crossed over themselves', flush=True)
    assert placed[-1] > .25, f'{o.name}: the sheet is nearly empty, something in it is blown up'
    layer = me.uv_layers.new(name='Atlas')
    layer.data.foreach_set('uv', uv.astype(np.float32).ravel())
    me.uv_layers.active = layer
    return n


def stamp(me):
    """Fingerprint of a sheet's layout: a kept bake is only valid for the very same one."""
    import hashlib
    uv, _ = loops(me, 'Atlas')
    return hashlib.sha1(np.round(uv * 8192).astype(np.int32).tobytes()).hexdigest()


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


def pieces(o, names):
    """One object per layer of a joined mesh, so a bake can switch neighbours on and off."""
    lay = np.empty(len(o.data.polygons), dtype=np.float32)
    o.data.attributes['layer'].data.foreach_get('value', lay)
    lay = np.round(lay).astype(int)
    out = {}
    for u in np.unique(lay):
        c = o.copy()
        c.data = o.data.copy()
        bl.link(c)
        c.name = f'{o.name}_{names[u]}'
        if (lay != u).any():
            bm = bl.bm_edit(c)
            bm.faces.ensure_lookup_table()
            bmesh.ops.delete(bm, geom=[q for q in bm.faces if lay[q.index] != u], context='FACES')
            bl.bm_done(bm, c)
        out[names[u]] = c
    return out


def spill(path, flat=False):
    """Give every empty texel the colour of its nearest neighbour, so smaller mip levels never mix in the background."""
    from PIL import Image
    from scipy import ndimage
    a = np.asarray(Image.open(path).convert('RGBA')).copy()
    if flat:                                                 # a ray that went through something thin points into the surface: call that flat
        a[(a[..., 2] < 160) & (a[..., 3] > 0), :3] = (128, 128, 255)
    empty = a[..., 3] < 128
    if empty.any() and not empty.all():
        y, x = ndimage.distance_transform_edt(empty, return_distances=False, return_indices=True)
        a = a[y, x]
    Image.fromarray(a[..., :3]).save(path)
    return 1 - empty.mean()


def bake(key, low, high, every, sees, name, size, channels=('color', 'orm', 'normal'), samples=(3, 6, 4)):
    """low, high: layer -> object of this sheet; every: all baking pieces of the fighter; sees: layer -> other layers that may shade it."""
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.cycles.use_denoising = False
    s.render.bake.margin = 0
    out = {}
    mats = list({m.name: m for o in low.values() for m in o.data.materials if m}.values())
    jobs = list(zip(channels, samples))
    if 'orm' in channels:
        jobs.append(('ao', 5))                       # soft occlusion only needs half resolution
    for ch, spp in jobs:
        t0 = time.time()
        px = size // 2 if ch == 'ao' else size
        img = bpy.data.images.new(f'{name}_{ch}', px, px, alpha=True, float_buffer=False)
        img.colorspace_settings.name = 'sRGB' if ch in ('color', 'emit') else 'Non-Color'
        img.generated_color = (.5, .5, 1, 0) if ch == 'normal' else (.05, .05, .05, 0)
        s.cycles.samples = spp
        undo = rewire(mats, ch, img)
        for lay, o in low.items():
            seen = {lay, *sees.get(lay, ())}
            for q in every:
                q[1].hide_render = q[1] is not o and (ch == 'normal' or bool(sees) and q[0] not in seen)
            for q in bpy.context.view_layer.objects:
                q.select_set(False)
            o.data.uv_layers.active = o.data.uv_layers['Atlas']
            o.select_set(True)
            bpy.context.view_layer.objects.active = o
            b = s.render.bake
            h = high.get(lay) if ch == 'normal' else None
            b.use_selected_to_active = h is not None
            if h is not None:
                h.hide_render = False
                h.select_set(True)
                b.cage_extrusion, b.max_ray_distance = .0016, .0045
                # the high copy carries the same materials: its image node must not be the target
            bpy.ops.object.bake(type='NORMAL' if ch == 'normal' else 'EMIT', use_clear=False)
            if h is not None:
                h.hide_render = True
        restore(undo)
        p = WORK / 'bake' / f'{name}_{ch}.png'
        p.parent.mkdir(exist_ok=True)
        img.filepath_raw = str(p)
        img.file_format = 'PNG'
        img.save()
        bpy.data.images.remove(img)
        full = spill(p, ch == 'normal')
        out[ch] = p
        print(f'  baked {name}_{ch} {px}px {len(low)} layers, {full:.0%} covered, {time.time() - t0:.1f}s', flush=True)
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


def depth(o, names, nearer):
    """Centimetres by which the game draws each point nearer (+) or further away (-) than it is: a lining behind its own cloth,
    a sleeve over the wraps beneath it. The glTF exporter carries attributes whose names start with an underscore."""
    me = o.data
    d = np.empty(len(me.vertices), dtype=np.float32)
    me.attributes['lining'].data.foreach_get('value', d)
    d *= -1.4
    if nearer:
        lay = np.empty(len(me.polygons), dtype=np.float32)
        me.attributes['layer'].data.foreach_get('value', lay)
        li = np.empty(len(me.loops), dtype=np.int32)
        me.loops.foreach_get('vertex_index', li)
        tot = np.empty(len(me.polygons), dtype=np.int32)
        me.polygons.foreach_get('loop_total', tot)
        of = np.zeros(len(me.vertices), dtype=int)
        of[li] = np.repeat(np.round(lay).astype(int), tot)
        for name, (cm, bones) in nearer.items():
            g = {q.index for q in o.vertex_groups if q.name.startswith(bones)}
            for i in np.nonzero(of == names.index(name))[0]:
                d[i] += cm * sum(w.weight for w in me.vertices[int(i)].groups if w.group in g)
    if np.abs(d).max(initial=0) > .01:
        me.attributes.new('_depth', 'FLOAT', 'POINT').data.foreach_set('value', d)


def bury(lows, parts, rules, gap=.16, rim=.03):
    """Faces that can never be seen, because closed clothing covers them on all sides, are taken away: nothing is left to push through when a limb swings.
    rules: (what lies below, what covers it), both as name prefixes. A spot counts as covered when fewer than gap of the directions it faces lead out through a neck,
    cuff or hem; whatever is nearer than rim to a spot that is not covered stays."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    from mathutils.kdtree import KDTree
    k = np.arange(64) + .5
    z, a = 1 - k / 64 * .92, math.pi * (1 + 5 ** .5) * k                     # directions spread evenly over the half space a surface faces
    fan = [Vector((math.sqrt(1 - q * q) * math.cos(b), math.sqrt(1 - q * q) * math.sin(b), q)) for q, b in zip(z, a)]
    own = {}
    for o in lows:
        v = np.empty(len(o.data.polygons), dtype=np.float32)
        o.data.attributes['part'].data.foreach_get('value', v)
        own[o.name] = np.round(v).astype(int)
    gone = {}
    for below, above in rules:
        V, F = [], []
        for o in lows:
            ids = {i for i, n in enumerate(parts) if n.startswith(above)}
            for q in o.data.polygons:
                if own[o.name][q.index] in ids:
                    F.append(tuple(range(len(V), len(V) + len(q.vertices))))
                    V += [o.data.vertices[i].co.copy() for i in q.vertices]
        cover = BVHTree.FromPolygons(V, F)
        for o in lows:
            ids, me = {i for i, n in enumerate(parts) if n.startswith(below)}, o.data
            mine = [q for q in me.polygons if own[o.name][q.index] in ids]
            if not mine:
                continue
            verts = {i for q in mine for i in q.vertices}
            bare = []
            for i in verts:
                c, n = me.vertices[i].co, me.vertices[i].normal
                turn = Vector((0, 0, 1)).rotation_difference(n)
                if sum(cover.ray_cast(c + n * .0005, turn @ d, 2.0)[0] is None for d in fan) > gap * len(fan):
                    bare.append(i)
            tree = KDTree(max(1, len(bare)))
            for i in bare:
                tree.insert(me.vertices[i].co, i)
            tree.balance()
            deep = {i for i in verts if not bare or tree.find(me.vertices[i].co)[2] > rim}
            hit = [q.index for q in mine if all(i in deep for i in q.vertices)]
            gone.setdefault(o.name, set()).update(hit)
            print(f'  {below} under {above}: {len(hit)} of {len(mine)} faces taken away', flush=True)
    for o in lows:
        if gone.get(o.name):
            bm = bl.bm_edit(o)
            bm.faces.ensure_lookup_table()
            bmesh.ops.delete(bm, geom=[bm.faces[i] for i in gone[o.name]], context='FACES')
            bl.bm_done(bm, o)


def finish(f, sizes=None, ratios=None, factors=None, save=True, default_ratio=1.0, layers=None, sees=None, nearer=None, ease=(), keep=(), buried=()):
    """sizes: group -> px; ratios: name prefix -> keep fraction; factors: name prefix -> texel importance.
    layers: name prefix -> layer, sees: layer -> layers that may shade it. Loose cloth is baked without what it only hangs over,
    so no shadow of a skirt stays printed on the trousers once the skirt swings away. keep: groups whose last bake is still good.
    ease: single-layer cloth whose triangles may fold over each other when it is simplified; they are laid flat again.
    nearer: layer -> (centimetres, bone prefixes): cloth the game draws a little closer than it is, where it follows those bones.
    buried: (below, above) name prefixes: what lies well inside closed clothing is removed once the sheets are baked."""
    t0 = time.time()
    name = f.name
    sizes = {'skin': 2048, 'outfit': 2048, 'gear': 1024, 'hair': 1024, 'eye': 512, 'hair_face': 256, **(sizes or {})}
    ratios, factors, layers, sees = ratios or {}, factors or {}, layers or {}, sees or {}
    layer_names = ['body', *sorted({*layers.values()} - {'body'})]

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
        me.attributes.new('layer', 'FLOAT', 'FACE').data.foreach_set('value', np.full(len(me.polygons), layer_names.index(look(layers, o.name, 'body')), dtype=np.float32))
        all_parts.append(o.name)
        fac = look(factors, o.name)
        a = me.attributes.new('importance', 'FLOAT', 'FACE')
        a.data.foreach_set('value', np.full(len(me.polygons), fac, dtype=np.float32))
        for q in ('tone', 'lining'):
            if q not in me.attributes:
                me.attributes.new(q, 'FLOAT', 'POINT')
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
                import garment
                if p['obj'].name.startswith(tuple(ease)) and ease:
                    print(f"  {p['obj'].name}: folded triangles (before, after)", garment.soften(p['obj'], 85, 4, 8), flush=True)
                if n := garment.tuck(p['obj']):
                    print(f"  {p['obj'].name}: {n} lining points put back behind the cloth", flush=True)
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
    split = {key: pieces(low, layer_names) for key, low, _ in all_low}
    fine = {key: pieces(high, layer_names) if high is not None else {} for key, _, high in all_low}
    every = [q for P in split.values() for q in P.items()]
    for key, low, high in all_low:
        low.hide_render = True
        for h in fine[key].values():
            h.hide_render = True
    for key, low, high in all_low:
        if key == 'lash_face':
            continue
        px = sizes.get(key, sizes.get(key.split('_')[0], 1024) // (2 if key.endswith('_face') else 1))
        ch = ('color', 'normal') if key == 'eye' else ('color', 'orm', 'normal')
        if f.meta.get('emissive') and key in f.meta['emissive']:
            ch = ch + ('emit',)
        done = {c: WORK / 'bake' / f'{name}_{key}_{c}.png' for c in ch}
        mark, layout = WORK / 'bake' / f'{name}_{key}.layout', stamp(low.data)
        if key in keep and all(q.exists() for q in done.values()) and mark.exists() and mark.read_text() == layout:
            maps[key] = done
            print(f'  kept {name}_{key}', flush=True)
            continue
        maps[key] = bake(key, split[key], fine[key], every, sees, f'{name}_{key}', px, ch, (3, 2, 3, 2))
        mark.write_text(layout)
    for q in [*(o for _, o in every), *(h for P in fine.values() for h in P.values())]:
        me = q.data
        bpy.data.objects.remove(q)
        bpy.data.meshes.remove(me)
    for key, low, high in all_low:
        low.hide_render = False
    if buried:
        bury([low for _, low, _ in all_low], all_parts, buried)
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
            mat = baked_material(f'{name}_{key}', maps[key], two_sided=key in ('hair', 'hair_face') or key == 'outfit' and not (f.meta.get('rigid') or name in ('ronin', 'tempest', 'outlaw')))      # closed shells are drawn from one side, so no lining shows through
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
        depth(low, layer_names, nearer or {})
        for a in ('importance', 'tone', 'along', 'part', 'layer', 'lining', 'node'):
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
