"""Step 5, people: the driver and the passengers of ../../unreal/people.zip (GLB files) become models like all others.
A GLB is taken apart here: the pictures and the materials go the way of the looks, the shape is written as a .glm file for the importer of the C++ part, so nothing
depends on how the importer of the engine names, turns and colours things. Only if that fails the engine imports a cleaned GLB itself (second_way).
The people in the GLB files look along -y; here they are turned by half a turn, because all models of the game look along +y (DESIGN, section 2).
Names: people/driver, people/p00 ... -> /Game/World/Models/people/SM_people_driver, SM_people_p00 ..."""
import json
import os
import struct
import zipfile
from array import array
from operator import sub

import unreal

import gl_looks
import gl_models
import gl_pictures
from gl_base import *

FOLDER = os.path.join(SAVED, 'People')
PAGE = 'float4 a=T0.SampleGrad(Material.Wrap_WorldGroupSettings,UV0,DDX(UV0),DDY(UV0));Metallic=0.0;Roughness=Rough;Specular=Shine;'
BASE = [['Metallic', 1], ['Roughness', 1], ['Specular', 1]]


def parent(name, kind, code, inputs, params, textures, more=()):
    return dict(name=name, kind=kind, two_sided=True, nanite=True, inputs=inputs, params=[['Rough', 'F', [.8]], ['Shine', 'F', [.5]]] + params, textures=textures, outputs=BASE + list(more), code=code, lift='')


PARENTS = [parent('M_people_cloth', 'opaque', PAGE + 'return a.rgb;', ['UV0'], [], [['T0', 'missing_colour', 'color']]),
           parent('M_people_cut', 'cut', PAGE + 'Opacity=a.a;return a.rgb;', ['UV0'], [], [['T0', 'missing_colour', 'color']], [['Opacity', 1]]),          # eyes, brows, lashes: the picture says where there is nothing
           parent('M_people_skin', 'skin', PAGE + 'Opacity=1.0;return a.rgb;', ['UV0'], [], [['T0', 'missing_colour', 'color']], [['Opacity', 1]]),       # the light goes in and comes out again beside it
           parent('M_people_plain', 'opaque', 'Metallic=Metal;Roughness=Rough;Specular=Shine;return float3(UV1.x,UV1.y,UV2.x);', ['UV1', 'UV2'], [['Metal', 'F', [0.]]], [])]      # hair, glasses, buttons: a colour in every corner


# ------------------------------------------------------------------ reading a GLB
class Part: """triangles with one material: slot, rough, metal, picture (its name or None), holes (the picture says where there is nothing), points, directions, uv and colours column by column, corners"""


def take_apart(b, name):
    """(parts, pictures {key: (ending, bytes)}) of a GLB, turned so that the person looks along +y, up is +z, in metres"""
    if b[:4] != b'glTF': raise RuntimeError(f'{name} is no GLB file')
    n = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + n]); B = b[28 + n:]; views, A, out, pics = J['bufferViews'], J['accessors'], [], {}
    if len(J['meshes']) != 1 or any(k in J['nodes'][0] for k in ('translation', 'rotation', 'scale', 'matrix')): raise RuntimeError(f'{name} is not made of one mesh in its own place')

    def numbers(i):
        a = A[i]; v = views[a['bufferView']]; w = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]; t = {5121: 'B', 5123: 'H', 5125: 'I', 5126: 'f'}[a['componentType']]; x = array(t)
        if v.get('byteStride', w * x.itemsize) != w * x.itemsize: raise RuntimeError(f'{name}: numbers with gaps between them')
        o = v.get('byteOffset', 0) + a.get('byteOffset', 0); x.frombytes(B[o:o + a['count'] * w * x.itemsize]); return x, w, {'B': 255., 'H': 65535.}.get(t, 1.)

    def image(i):                                         # whole and half figures share pictures: the same name with another content must not meet
        m = J['images'][J['textures'][i]['source']]; v = views[m['bufferView']]; o = v.get('byteOffset', 0); d = bytes(B[o:o + v['byteLength']]); key = f"people_{m['name']}_{md5(d)[:6]}"
        pics[key] = ('png' if d[:4] == b'\x89PNG' else 'jpg', d); return key

    for p in J['meshes'][0]['primitives']:
        q, m, at = Part(), J['materials'][p['material']], p['attributes']; r = m.get('pbrMetallicRoughness', {}); t = r.get('baseColorTexture')
        q.slot, q.rough, q.metal, q.picture, q.holes = m['name'], r.get('roughnessFactor', 1), r.get('metallicFactor', 1), image(t['index']) if t else None, m.get('alphaMode', 'OPAQUE') != 'OPAQUE'
        g = numbers(at['POSITION'])[0]; h = numbers(at['NORMAL'])[0]; minus = lambda x: [-v for v in x]
        q.points, q.directions = [minus(g[0::3]), list(g[2::3]), list(g[1::3])], [minus(h[0::3]), list(h[2::3]), list(h[1::3])]                          # x, y up, z ahead -> x right, y ahead, z up
        u = numbers(at['TEXCOORD_0'])[0]; q.uv = [list(u[0::2]), list(u[1::2])]; c, w, k = numbers(at['COLOR_0']) if 'COLOR_0' in at else (array('f', [1.] * len(q.uv[0]) * 3), 3, 1.)
        q.colours = [[v / k for v in c[j::w]] for j in range(3)]; q.corners = numbers(p['indices'])[0]; out.append(q)
    return out, pics


# ------------------------------------------------------------------ writing the shape: the format of DESIGN, section 3, without numpy (reference: tool/glm.py)
def planes(col, size): b = array('I', col).tobytes(); return b''.join(b[k::4] for k in range(size))


def pack(columns):
    """(bytes per number, stream): differences, zigzag, column by column, byte by byte"""
    C = [[(d << 1) ^ (d >> 63) for d in map(sub, c, [0] + c[:-1])] for c in columns]; size = max(1, (max(map(max, C)).bit_length() + 7) // 8); return size, b''.join(planes(c, size) for c in C)


def octahedron(D, m):
    X, Y = [], []
    for x, y, z in zip(*D):
        s = abs(x) + abs(y) + abs(z) or 1.; x /= s; y /= s
        if z < 0: x, y = (1 - abs(y)) * (1 if x >= 0 else -1), (1 - abs(x)) * (1 if y >= 0 else -1)
        X.append(round(x * m)); Y.append(round(y * m))
    return [X, Y]


def write_glm(path, name, parts):
    """channels: u, 1 - v, red, green, blue. The colours ride in the second and third set of picture coordinates, because those reach the material as they are"""
    import lzma
    step, m, steps = .0001, 2047, [1 / 16384., 1 / 16384., 1 / 1023., 1 / 1023., 1 / 1023.]; new, code, order, sizes, first = {}, [], [], [], 0
    for k, q in enumerate(parts):
        for i in q.corners:                               # corners in the order of their first use: then most numbers are small
            j = new.get((k, i)); high = len(new)
            if j is None: new[k, i] = high; order.append(i); code.append(0)
            else: code.append(high - j)
        sizes.append([f'{name}_{q.slot}', first, len(q.corners) // 3]); first += len(q.corners) // 3
    cut, n = [], 0                                        # which places of `order` belong to which part
    for k, q in enumerate(parts): c = len(set(q.corners)); cut.append((q, order[n:n + c])); n += c
    col = lambda f: [f(q)[i] for q, o in cut for i in o]
    P = [col(lambda q, j=j: q.points[j]) for j in range(3)]; lo = [min(c) for c in P]; D = [col(lambda q, j=j: q.directions[j]) for j in range(3)]
    C = [col(lambda q: q.uv[0]), [1 - v for v in col(lambda q: q.uv[1])]] + [col(lambda q, j=j: q.colours[j]) for j in range(3)]; cl = [(min(c) // s) * s for c, s in zip(C, steps)]
    b = max(1, (max(code).bit_length() + 7) // 8); S = [(b, planes(code, b)), pack([[round((v - l) / step) for v in c] for c, l in zip(P, lo)]), pack(octahedron(D, m)), pack([[round((v - l) / s) for v in c] for c, l, s in zip(C, cl, steps)])]
    X = [lzma.compress(s, format=lzma.FORMAT_XZ, filters=[dict(id=lzma.FILTER_LZMA2, preset=2, lc=0, lp=0, pb=0)]) for _, s in S]
    H = json.dumps(dict(nv=len(order), nt=first, lo=lo, step=step, m=m, cl=cl, cs=steps, parts=sizes, size=[len(x) for x in X], bytes=[s for s, _ in S], name=f'people/{name}', lib='people', kind='solid', at=[0, 0, 0]), separators=(',', ':')).encode()
    with open(path + '.new', 'wb') as w: w.write(b'GLM1' + struct.pack('<I', len(H)) + H + b''.join(X))
    os.replace(path + '.new', path)


# ------------------------------------------------------------------ the second way: the importer of the engine
def write_glb(path, name, parts):
    """the same shape as a GLB with nothing in it that can go wrong: no pictures, no materials but their names"""
    V, A, P, B = [], [], [], bytearray()

    def add(col, kind, fmt, target, box=False):
        x = array(fmt, [v for row in zip(*col) for v in row]) if len(col) > 1 else array(fmt, col[0]); b = x.tobytes(); V.append(dict(buffer=0, byteOffset=len(B), byteLength=len(b), target=target)); B.extend(b)
        A.append(dict(bufferView=len(V) - 1, componentType={'f': 5126, 'I': 5125}[fmt], count=len(col[0]), type=kind, **(dict(min=[min(array('f', c)) for c in col], max=[max(array('f', c)) for c in col]) if box else {}))); return len(A) - 1

    back = lambda D: [D[0], D[2], [-v for v in D[1]]]     # x right, y ahead, z up -> x, y up, z towards the eye
    for k, q in enumerate(parts):
        zero = [0.] * len(q.uv[0]); at = dict(POSITION=add(back(q.points), 'VEC3', 'f', 34962, True), NORMAL=add(back(q.directions), 'VEC3', 'f', 34962), TEXCOORD_0=add(q.uv, 'VEC2', 'f', 34962), TEXCOORD_1=add(q.colours[:2], 'VEC2', 'f', 34962), TEXCOORD_2=add([q.colours[2], zero], 'VEC2', 'f', 34962))
        P.append(dict(attributes=at, indices=add([q.corners], 'SCALAR', 'I', 34963), material=k))
    J = json.dumps(dict(asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0, name=name)], meshes=[dict(name=name, primitives=P)], materials=[dict(name=f'{name}_{q.slot}', doubleSided=True) for q in parts], accessors=A, bufferViews=V, buffers=[dict(byteLength=len(B))]), separators=(',', ':')).encode()
    J += b' ' * (-len(J) % 4); B += b'\0' * (-len(B) % 4)
    with open(path, 'wb') as w: w.write(b'glTF' + struct.pack('<III', 2, 28 + len(J) + len(B), len(J)) + b'JSON' + J + struct.pack('<I', len(B)) + b'BIN\0' + B)


def second_way(name, parts):
    asset, folder = model_asset('people/' + name), f'{PEOPLE}/{clean(name)}'; short = asset.rpartition('/')[2]; f = os.path.join(FOLDER, short + '.glb'); write_glb(f, name, parts)
    t = import_task(f, f'{folder}/{short}'); TOOLS.import_asset_tasks([t]); os.remove(f)
    M = [a for a in (unreal.load_asset(str(p)) for p in ASSETS.list_assets(folder, True, False)) if isinstance(a, unreal.StaticMesh)]
    if len(M) != 1: raise RuntimeError(f'the engine made {len(M)} meshes of {name}, one was expected')
    box = M[0].get_bounding_box(); lo, hi = (box.get_editor_property(k) for k in ('min', 'max')); row = lambda j, f: f(f(q.points[j]) for q in parts) * 100; Y = [-row(1, max), -row(1, min)]
    if max(abs(a - b) for a, b in zip((lo.x, lo.y, lo.z, hi.x, hi.y, hi.z), (row(0, min), Y[0], row(2, min), row(0, max), Y[1], row(2, max)))) > 1: raise RuntimeError(f'the engine turned or scaled {name}: it reaches from {lo} to {hi}')
    slots = [str(s.get_editor_property('material_slot_name')) for s in M[0].get_editor_property('static_materials')]; want = [f'{name}_{q.slot}' for q in parts]
    if len(slots) != len(want): raise RuntimeError(f'{name} has {len(slots)} materials, {len(want)} were expected')
    for i, s in enumerate(slots): M[0].set_material(i, unreal.load_asset(look_asset(look_name('people', next((w for w in want if clean(w) == clean(s)), want[i])))))
    E = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem); n = E.get_nanite_settings(M[0]); n.set_editor_property('enabled', True); E.set_nanite_settings(M[0], n, True)
    if ASSETS.does_asset_exist(asset): ASSETS.delete_asset(asset)
    a = ASSETS.duplicate_loaded_asset(M[0], asset)
    if not a: raise RuntimeError(f'{asset} could not be made')
    save(a, asset); M = None


# ------------------------------------------------------------------ everything
def look(name, q):
    """the instance of one slot"""
    s = q.slot.lower(); v = dict(Rough=[max(q.rough, .05)]); kind = 'plain' if not q.picture else 'cut' if q.holes else 'skin' if s.endswith('_skin') else 'cloth'
    if kind in ('plain', 'cloth'): v['Outdoors'] = [0.]   # they sit inside: no rain. The other two do not get wet at all
    if kind == 'plain': v['Metal'] = [q.metal]
    if 'hair' in s: v['Shine'] = [.3]
    return dict(name=look_name('people', f'{name}_{q.slot}'), master='M_people_' + kind, params=v, textures={'T0': q.picture} if q.picture else {})


def run():
    if not os.path.isfile(PEOPLE_ZIP): raise RuntimeError(f'{PEOPLE_ZIP} is missing')
    all_, k = people_list(), f'1 {md5(PEOPLE_ZIP)}'; N = [(n, inside) for n, inside in all_ if not STAMPS.fits(model_asset('people/' + n), k)]; page()['ready'] += len(all_) - len(N); os.makedirs(FOLDER, exist_ok=True)
    if not N: return
    I, F, P, was = [], [], {}, (page()['made'], page()['ready'])
    with zipfile.ZipFile(PEOPLE_ZIP) as z:
        with Progress('unpacking people', len(N)) as bar:
            for n, inside in N:
                with care(f'person {n}'):
                    parts, pics = take_apart(z.read(inside), n)
                    for key, (e, d) in pics.items():
                        f = os.path.join(FOLDER, clean(key) + '.' + e); P[key] = dict(id=key, srgb=True, path=f, format=e)
                        with open(f, 'wb') as w: w.write(d)
                    f = os.path.join(FOLDER, n + '.glm'); write_glm(f, n, parts); I += [look(n, q) for q in parts]; F.append((n, inside, f))
                parts = pics = None; bar.step(n)
        P = list(P.values()); gl_pictures.bring(gl_pictures.stand_ins() + P, 'pictures of the people'); gl_looks.build(PARENTS, I, P, 'looks of the people'); before = list(page()['errors'])
        with care('people'): gl_models.bring([('people/' + n, f) for n, _, f in F], 'people', 4)
        for n, inside, f in F:
            a = model_asset('people/' + n); mark = f'{PEOPLE}/{n}'
            if saved(a) and STAMPS.get(a): continue
            if stops(mark, k): wrong(f'the importer of the engine ended the whole program with person {n}, so it is left out. "people again" tries it once more (README)'); continue
            with care(f'person {n}, second way') as c, daring({mark: k}): second_way(n, take_apart(z.read(inside), n)[0])
            if c.ok: page()['errors'][:] = [e for e in page()['errors'] if e in before or f'people/{n} ' not in e]; note(f'person {n} came through the importer of the engine')
            tidy()
    for n, _, f in F:
        if saved(model_asset('people/' + n)): STAMPS.set(model_asset('people/' + n), k); os.remove(f)
    page()['made'], page()['ready'] = was[0] + sum(saved(model_asset('people/' + n)) for n, _ in N), was[1]; STAMPS.save()          # counts people, not their pictures
