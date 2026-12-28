"""Faces of the main characters as MetaHumans (../../METAHUMAN.md tells what must be installed, what comes out and how the game shows it). It stands beside the set-up: gl_setup.py works without it.
In the OPEN editor (box "Cmd" at the foot of the window), signed in to Epic; a start without a window can only do the first and the last:

py gl_metahuman.py probe                     lists everything of MetaHuman that this engine offers to scripts in Saved/gl_metahuman_probe.txt, together with the full text of the examples that come with the engine
py gl_metahuman.py make jonas mira           makes these. "all": everybody of WHO. "again": what is there is thrown away first. "local": without the two services of Epic, only to try shapes (it cannot be assembled then)
py gl_metahuman.py look jonas                photographs the finished heads: Saved/MetaHuman/<who>_front.png, <who>_side.png
py gl_metahuman.py heads all                 only writes people/<who>.fbx once more with the skin of head and neck in the slot "mouth": Saved/MetaHuman/<who>_mh.fbx (needs no MetaHuman at all)

Nobody could try this in Unreal while it was written. So no function of MetaHuman is called directly: every one goes through ask(), which looks whether the name is there, tries the known orders of its parameters
and writes into Saved/gl_metahuman.json what it found. A step that fails is written down and the next one goes on. Wishes for a person (names of hair, numbers of skin) can be changed without touching this file:
Saved/gl_metahuman_wishes.json, for instance {"jonas": {"hair": ["WI_Hair_S_Messy"], "page": 3}}."""
import os
import shutil
import struct
import sys
import time
import zlib
from array import array

import unreal

HERE = os.path.dirname(os.path.abspath(globals().get('__file__', 'gl_metahuman.py')))
if HERE not in sys.path: sys.path.insert(0, HERE)
from gl_base import *

HOME, OUT = '/Game/World/MetaHuman', os.path.join(SAVED, 'MetaHuman')
FIGURES, RECORD, WISHES = os.path.join(GAME, 'people'), os.path.join(SAVED, 'gl_metahuman.json'), os.path.join(SAVED, 'gl_metahuman_wishes.json')
WORDS = ('metahuman', 'conformtarget', 'conformtargetparams', 'fittotarget', 'promotedframe', 'trackingpoints', 'dnaasset', 'riglogic')      # what belongs to it, in names of classes written small

# lab: skin as measured for our figures (CIE L a b). melanin, red, white: hair as ours. hair, beard, ...: words to look for in the names of the grooms, the most wanted first; [] nothing. page: number of the skin (its wrinkles
# and pores), None: as it comes, because only the eye can choose it. iris: hue and lightness on the field of colours, 0 to 1. start: presets to begin with if the word "preset" is given (names are a guess)
def one(tall, lab, melanin, red, white, iris, hair, **more): return dict(dict(tall=tall, lab=lab, melanin=melanin, red=red, white=white, iris=iris, hair=hair, brows=['natural', 'medium', 'thick'], beard=[], moustache=[], freckles=0., rough=None, page=None, woman=False, heavy=.5, start=[]), **more)


WHO = dict(
    jonas=one(1.79, (64, 13.5, 16.5), .64, .16, 0, (.10, .45), ['messy', 'sidepart', 'short', 'casual'], freckles=.18, heavy=.42, start=['Gavin', 'Cooper']),
    mira=one(1.69, (66, 13, 16), .60, .20, 0, (.12, .40), ['ponytail', 'updo', 'bun', 'pulled'], woman=True, brows=['thin', 'natural', 'medium'], freckles=.12, heavy=.45, start=['Hadley', 'Payton']),
    tomas=one(1.81, (64, 14, 17), .26, .22, 0, (.58, .45), ['crop', 'fringe', 'short', 'messy'], beard=['stubble', 'shadow', 'short'], start=['Cooper', 'Kristofer']),
    aylin=one(1.72, (59, 12.5, 19), .93, .05, 0, (.08, .22), ['braid', 'ponytail', 'pulled'], woman=True, freckles=.05, heavy=.45, start=['Nasim', 'Malika']),
    nelly=one(1.59, (64, 12.5, 14.5), .30, .08, .96, (.60, .62), ['bob', 'curly', 'wavy', 'short'], woman=True, brows=['thin', 'sparse', 'natural'], start=['Rosemary', 'Glenda']),
    klara=one(1.67, (64, 13.5, 16), .62, .26, .12, (.45, .50), ['updo', 'bun', 'pulled', 'ponytail'], woman=True, heavy=.58, start=['Vivian', 'Valerie']),
    grauholz=one(1.81, (61, 14.5, 18.5), .42, .08, .82, (.60, .50), ['slick', 'combed', 'sidepart', 'short'], brows=['thick', 'medium'], heavy=.6, start=['Wallace', 'Oskar']),
    kobel=one(1.94, (60, 15.5, 17.5), .62, .10, .20, (.58, .35), ['buzz', 'shaved', 'stubble'], brows=['thick', 'medium'], beard=['stubble', 'shadow'], heavy=.85, start=['Ivan', 'Oskar']),
    driver=one(1.77, (61, 15, 18), .55, .14, .45, (.58, .35), ['receding', 'short', 'sidepart', 'crop'], brows=['thick', 'medium'], beard=['stubble', 'shadow'], moustache=['walrus', 'chevron', 'thick', 'mustache', 'moustache'], heavy=.62, start=['Wallace', 'Ivan']),
    ruedi=one(1.68, (63, 14, 15.5), .22, .05, 1, (.60, .62), ['receding', 'thin', 'short'], brows=['bushy', 'thick'], heavy=.36, start=['Wallace']),
    sepp=one(1.74, (56, 17, 21), .38, .12, .90, (.60, .50), ['receding', 'short', 'crop'], brows=['bushy', 'thick'], beard=['stubble', 'shadow', 'short'], heavy=.54, start=['Wallace', 'Oskar']))


# ------------------------------------------------------------------ careful calls
FOUND = dict(calls={}, missing=[], people={})             # what this start has learnt of the engine; goes into Saved/gl_metahuman.json
NOTHING = object()


def seen(name, text):
    if text not in FOUND['calls'].setdefault(name, []): FOUND['calls'][name].append(str(text)[:400])


def kind(*names):
    """the first of these classes that this engine has, or None"""
    for n in names:
        c = getattr(unreal, n, None)
        if c is not None: return c
    if names[0] not in FOUND['missing']: FOUND['missing'].append(names[0]); say(f'MetaHuman: this engine has no {" or ".join(names)}')
    return None


def ask(what, names, *orders, quiet=False):
    """calls the first of these functions that `what` has, with the first of these orders of parameters that it takes. NOTHING if there is no such function or none fits. An error of the engine itself goes on to the caller"""
    names = [names] if isinstance(names, str) else names; f = next((getattr(what, n) for n in names if hasattr(what, n)), None); name = next((n for n in names if hasattr(what, n)), names[0])
    if what is None or f is None:
        if name not in FOUND['missing']: FOUND['missing'].append(name)
        if not quiet: say(f'MetaHuman: there is no function {" or ".join(names)}')
        return NOTHING
    bad = []
    for o in orders or ((),):
        try: r = f(*o)
        except TypeError as e: bad.append(f'{len(o)} parameters: {e}'); continue
        seen(name, f'works with {len(o)}: ({", ".join(type(x).__name__ for x in o)}) -> {type(r).__name__}'); return r
    seen(name, f'none of my orders fits: {" | ".join(bad)}. It says of itself: {(getattr(f, "__doc__", "") or "").strip()}'); return NOTHING


def fields(o):
    """names of the properties of a structure or an object of the engine, without its functions"""
    base = set(dir(getattr(unreal, 'StructBase', object))) | set(dir(object)); out = []
    for n in dir(type(o)):
        if n.startswith('_') or n in base: continue
        a = getattr(type(o), n, None)
        if not callable(a): out.append(n)
    return out


def write(o, name, value):
    """one property; False if it is not there or does not take this value"""
    try: o.set_editor_property(name, value); return True
    except Exception as e: seen(f'{type(o).__name__}.{name}', f'not set: {e}'); return False


def read(o, *names):
    for n in names:
        try: return o.get_editor_property(n)
        except Exception: pass
    return None


def filled(names, **values):
    """a structure of the engine with these properties, as far as it knows them"""
    c = kind(*names)
    if c is None: return None
    s = c(); have = fields(s); seen(type(s).__name__, 'properties: ' + ' '.join(have))
    for k, v in values.items():
        if v is not None: write(s, k, v)
    return s


def member(enum, *words):
    """the value of an enumeration whose name has the first of these words that fits"""
    if enum is None: return None
    N = [n for n in dir(enum) if n.isupper()]; seen(enum.__name__, 'values: ' + ' '.join(N))
    return next((getattr(enum, n) for w in words for n in sorted(N, key=len) if w in n), None)


def subsystem():
    c = kind('MetaHumanCharacterEditorSubsystem'); s = unreal.get_editor_subsystem(c) if c else None
    if s is None: wrong('MetaHuman: the engine does not know MetaHumanCharacterEditorSubsystem. The plugin "MetaHuman Creator" is off, or its Core Data are missing (METAHUMAN.md, steps 1 and 2)')
    return s


def assets_of(*classes, under=None):
    """[(name, path)] of all assets of these classes, those of the engine included"""
    R = unreal.AssetRegistryHelpers.get_asset_registry(); out = []
    for d in R.get_assets_by_path(under, True) if under else R.get_all_assets():
        c = str(d.asset_class_path.asset_name) if hasattr(d, 'asset_class_path') else str(getattr(d, 'asset_class', ''))
        if c in classes: out.append((str(d.asset_name), str(d.package_name)))
    return sorted(out)


# ------------------------------------------------------------------ our own heads: people/<who>.fbx is taken apart here, because then no importer can turn it, and the skin of the head is found without a mouse
def fbx_read(b):
    """(version, tree, where the tree ends). A node is [name, [(letter, bytes)], [nodes], has a list of nodes]; the values stay as they are"""
    if b[:18] != b'Kaydara FBX Binary': raise RuntimeError('this is no binary FBX file')
    v = struct.unpack_from('<I', b, 23)[0]; H = '<QQQB' if v >= 7500 else '<IIIB'; hs = struct.calcsize(H); size = dict(Y=2, C=1, B=1, I=4, F=4, D=8, L=8)
    def node(p):
        e, n, l, k = struct.unpack_from(H, b, p); p += hs
        if e == 0: return None, p
        name = b[p:p + k]; p += k; stop = p + l; P = []
        for _ in range(n):
            t = chr(b[p]); q = p + 1
            m = size[t] if t in size else 4 + struct.unpack_from('<I', b, q)[0] if t in 'SR' else 12 + struct.unpack_from('<I', b, q + 8)[0]
            P.append((t, b[q:q + m])); p = q + m
        p, K, nest = stop, [], stop < e
        while p < e:
            q, p = node(p)
            if q is None: break
            K.append(q)
        return [name, P, K, nest], e
    p, T = 27, []
    while True:
        q, p = node(p)
        if q is None: return v, T, p
        T.append(q)


def fbx_write(v, T, foot):
    """the bytes of such a file again. foot: the two marks at the end of the old file, 16 bytes each"""
    H = '<QQQB' if v >= 7500 else '<IIIB'; hs = struct.calcsize(H); out = bytearray(b'Kaydara FBX Binary  \x00\x1a\x00' + struct.pack('<I', v))
    def node(n):
        name, P, K, nest = n; at = len(out); vals = b''.join(t.encode() + d for t, d in P); out.extend(bytes(hs) + name + vals)
        for k in K: node(k)
        if nest: out.extend(bytes(hs))
        struct.pack_into(H, out, at, len(out), len(P), len(vals), len(name))
    for n in T: node(n)
    out.extend(bytes(hs)); out.extend(foot[0] + bytes(4)); out.extend(bytes(16 - len(out) % 16)); out.extend(struct.pack('<I', v) + bytes(120) + foot[1]); return bytes(out)


def numbers(n, letter):
    c, e, z = struct.unpack_from('<III', n[1][0][1]); d = n[1][0][1][12:]; return array(letter, zlib.decompress(d) if e else d)


def child(n, name): return next((k for k in n[2] if k[0] == name), None)


class Figure:
    """what the file knows of the mesh: points in centimetres as Unreal has them (person looks along +y, right hand at -x), faces, and in which slot every face is"""
    def __init__(s, file):
        with open(file, 'rb') as f: s.raw = f.read()
        s.version, s.tree, end = fbx_read(s.raw); s.foot = (s.raw[end:end + 16], s.raw[-16:]); del s.raw; O = next(n for n in s.tree if n[0] == b'Objects'); C = next(n for n in s.tree if n[0] == b'Connections'); word = lambda p: p[1][4:].split(b'\0')[0].decode(); num = lambda p: struct.unpack('<q', p[1])[0]
        G = next(n for n in O[2] if n[0] == b'Geometry' and n[1][2][1][4:] == b'Mesh'); M = {num(n[1][0]): word(n[1][1]) for n in O[2] if n[0] == b'Material'}; D = [num(n[1][0]) for n in O[2] if n[0] == b'Model' and n[1][2][1][4:] == b'Mesh']
        s.slots = [M[num(c[1][1])] for c in C[2] if num(c[1][1]) in M and num(c[1][2]) in D]
        V = numbers(child(G, b'Vertices'), 'd'); s.points = [(V[i], -V[i + 1], V[i + 2]) for i in range(0, len(V), 3)]; I = numbers(child(G, b'PolygonVertexIndex'), 'i'); s.faces, f = [], []
        for i in I:
            f.append(i if i >= 0 else ~i)
            if i < 0: s.faces.append(tuple(f)); f = []
        s.where = child(child(G, b'LayerElementMaterial'), b'Materials'); s.slot = numbers(s.where, 'i')
        if len(s.slot) != len(s.faces): s.slot = array('i', [s.slot[0]] * len(s.faces))

    def head(s, bones):
        """numbers of the faces that are skin of head and neck: everything of the slot skin that hangs together with the head and stands above the collar bones. Hands and arms are lower or further out"""
        k = s.slots.index('skin'); low, wide, x0 = bones['neck_01'][2] * 100 - 14, 17., -bones['head'][0] * 100; out = []
        for n, (f, q) in enumerate(zip(s.faces, s.slot)):
            if q != k: continue
            x, z = sum(s.points[i][0] for i in f) / len(f), sum(s.points[i][2] for i in f) / len(f)
            if z > low and abs(x - x0) < wide: out.append(n)
        return out

    def part(s, faces):
        """(points, triangles) of these faces alone"""
        new, P, T = {}, [], []
        for n in faces:
            f = [new.setdefault(i, len(new)) for i in s.faces[n]]
            # the mirror of the axes turns the faces round, and Unreal reads them the other way round than FBX: so the order stays
            for a in range(1, len(f) - 1): T += [f[0], f[a], f[a + 1]]
        for i in new: P.append(s.points[i])
        return P, T

    def without_head(s, faces, file):
        """the same figure, but the skin of head and neck stands in the slot "mouth". Whoever hides the slots eyes lashes mouth hair brows then hides our whole head, while glasses, hats and hands stay"""
        a = array('i', s.slot); m = s.slots.index('mouth')
        for n in faces: a[n] = m
        old = s.where[1]; d = zlib.compress(a.tobytes(), 6); s.where[1] = [('i', struct.pack('<III', len(a), 1, len(d)) + d)]
        for n in next(k for k in s.tree if k[0] == b'Objects')[2]:                              # one slot for everything would have been written as a single number
            if n[0] == b'Geometry':
                L = child(n, b'LayerElementMaterial'); w = child(L, b'MappingInformationType') if L else None
                if w: w[1] = [('S', struct.pack('<I', 9) + b'ByPolygon')]
        try: b = fbx_write(s.version, s.tree, s.foot)
        finally: s.where[1] = old
        os.makedirs(os.path.dirname(file), exist_ok=True)
        with open(file, 'wb') as f: f.write(b)


def figure_of(who):
    f = os.path.join(FIGURES, who + '.fbx')
    if not os.path.isfile(f): raise RuntimeError(f'people/{who}.fbx is not there')
    K = read_json(os.path.join(GAME, 'data', 'people.json'))[who]; F = Figure(f); return F, K, F.head(K['bones'])


def heads(who):
    """our figure a second time as SK_<who>_mh, whose head can be hidden by its slots"""
    F, K, H = figure_of(who); f = os.path.join(OUT, f'{who}_mh.fbx'); F.without_head(H, f); say(f'{who}: {len(H)} faces of the head moved to another slot, {os.path.basename(f)}'); return f


def import_headless(who):
    f = heads(who); asset, was = f'{HOME}/SK_{who}_mh', f'{PEOPLE}/SK_{clean(who)}'
    import gl_people
    old = load(was, unreal.SkeletalMesh)
    if old is None: raise RuntimeError(f'{was} is not there yet: first gl_setup.py people')
    g = os.path.join(OUT, os.path.basename(asset) + '.fbx'); shutil.copyfile(f, g); said = []; known = read_json(os.path.join(GAME, 'data', 'people.json')).get(who, {})
    for way in (gl_people.old_importer, gl_people.new_importer):
        try:
            if ASSETS.does_asset_exist(asset): ASSETS.delete_asset(asset)
            t = way(g, asset); TOOLS.import_asset_tasks([t]); m = imported(t, asset, unreal.SkeletalMesh); bad = gl_people.compare(m, who, known)
            if bad: said.append('; '.join(bad))
            if bad and way is gl_people.old_importer: continue
            looks = {str(q.get_editor_property('material_slot_name')).lower(): q.get_editor_property('material_interface') for q in old.get_editor_property('materials')}; S = list(m.get_editor_property('materials'))
            for q in S: q.set_editor_property('material_interface', looks.get(str(q.get_editor_property('material_slot_name')).lower()))
            tell(m, materials=S); gl_people.fewer_triangles(m, who); k = m.get_editor_property('skeleton')
            if k: save(k, str(k.get_path_name()).split('.')[0])
            save(m, asset); os.remove(g); return asset
        except Exception as e: said.append(f'{way.__name__}: {e}')
    raise RuntimeError(' | '.join(said))


# ------------------------------------------------------------------ the camera
def photograph(thing, eye, name, size=1024, side=0., hidden=(), far=80., fov=25., source=('BASE_COLOR', 'FINAL_COLOR_LDR')):
    """a picture of the head of a mesh or of a finished actor. eye: middle between the eyes in centimetres, seen from its feet. Returns (list of colours, camera seen from the feet), the picture lies in Saved/MetaHuman/<name>.png"""
    import math
    A = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world(); base = unreal.Vector(0., 0., 300000.); gone = []      # three kilometres up nothing stands in the light
    try:
        a = A.spawn_actor_from_object(thing, base, unreal.Rotator(0., 0., 0.)); gone.append(a)
        for c in a.get_components_by_class(unreal.SkinnedMeshComponent):
            for n, q in enumerate(c.get_materials()):
                s = str(c.get_material_slot_names()[n]).lower() if hasattr(c, 'get_material_slot_names') else ''
                if s in hidden: c.show_material_section(n, n, False, 0)
        r = math.radians(side); at = unreal.Vector(eye[0] + far * math.sin(r), eye[1] + far * math.cos(r), eye[2]); turn = unreal.Rotator(0., 0., -90. - side)      # roll, pitch, yaw: the person looks along +y, the camera back along -y
        cam = A.spawn_actor_from_class(unreal.SceneCapture2D, unreal.Vector(base.x + at.x, base.y + at.y, base.z + at.z), turn); gone.append(cam); c = cam.capture_component2d
        t = unreal.RenderingLibrary.create_render_target2d(W, size, size, unreal.TextureRenderTargetFormat.RTF_RGBA8_SRGB)
        for k, v in dict(texture_target=t, fov_angle=fov, capture_every_frame=False, capture_on_movement=False).items(): write(c, k, v)
        write(c, 'capture_source', member(unreal.SceneCaptureSource, *source))
        for _ in range(3): c.capture_scene()              # the first pictures still wait for materials
        os.makedirs(OUT, exist_ok=True); unreal.RenderingLibrary.export_render_target(W, t, OUT, name + '.png'); return unreal.RenderingLibrary.read_render_target(W, t), (at, turn, fov)
    finally:
        for a in gone:
            if a: A.destroy_actor(a)


# ------------------------------------------------------------------ the steps of one person
def linear(lab):
    """CIE Lab as linear red, green, blue"""
    f = (lab[0] + 16) / 116; X, Y, Z = (w * (t ** 3 if t > 6 / 29 else 3 * (6 / 29) ** 2 * (t - 4 / 29)) for w, t in zip((.9505, 1., 1.089), (f + lab[1] / 500, f, f - lab[2] / 200)))
    return [min(max(a * X + b * Y + c * Z, 0.), 1.) for a, b, c in ((3.2406, -1.5372, -.4986), (-.9689, 1.8758, .0415), (.0557, -.2040, 1.0570))]


def best(L, words):
    """the entry of [(name, path)] whose name has the earliest of these words; the shortest name wins"""
    for w in words:
        H = sorted((x for x in L if w.lower() in x[0].lower().replace('_', '')  or w.lower() in x[0].lower()), key=lambda x: (len(x[0]), x[0]))
        if H: return H[0]
    return None


class Maker:
    def __init__(s, who, wish, words): s.who, s.w, s.words, s.asset, s.log, s.c, s.sub = who, wish, words, f'{HOME}/MH_{who}', [], None, subsystem()

    def step(s, name, f):
        t = time.time(); r = dict(step=name, ok=False, said='')
        try: said = f(); r.update(ok=said is not False, said='' if said in (None, False, True) else str(said)[:600])
        except Stopped: raise
        except Exception as e: r['said'] = f'{type(e).__name__}: {e}'[:900]; say(traceback.format_exc())
        r['seconds'] = round(time.time() - t, 1); s.log.append(r); FOUND['people'][s.who] = s.log; keep(); say(f"{s.who}, {name}: {'done' if r['ok'] else 'NOT done'} in {r['seconds']} s. {r['said']}"); return r['ok']

    def create(s):
        if ASSETS.does_asset_exist(s.asset):
            if 'again' not in s.words: s.c = unreal.load_asset(s.asset); return 'was there already'
            if not ASSETS.delete_asset(s.asset): raise RuntimeError(f'{s.asset} cannot be thrown away. Known fault of the engine: a character that was assembled since the start stays. Close the editor, open it, and say the same again')
        K = kind('MetaHumanCharacter')
        if 'preset' in s.words:
            p = best([x for x in assets_of('MetaHumanCharacter') if not x[1].startswith('/Game/World/')], s.w['start'])
            if p: s.c = ASSETS.duplicate_asset(p[1], s.asset); return f'begins with the preset {p[0]}'
        F = [n for n in dir(unreal) if n.startswith('MetaHumanCharacter') and 'Factory' in n]; seen('factories', ' '.join(F)); f = kind('MetaHumanCharacterFactoryNew', *F); s.c = TOOLS.create_asset(f'MH_{s.who}', HOME, K, f() if f else None)
        if s.c is None: raise RuntimeError('the engine made no character')

    def open(s): r = ask(s.sub, 'try_add_object_to_edit', (s.c,)); return r is True or f'answer: {r}' if r is not NOTHING and r is not False else False

    def body(s):
        """as tall and as heavy as our figure, so that neck and head stand where ours stand"""
        C = ask(s.sub, 'get_body_constraints', (s.c,), (s.c, True), (s.c, False))
        if C is NOTHING: return False
        C = list(C); told = []
        for c in C:
            name = str(read(c, 'name', 'constraint_name') or '').lower(); lo, hi = (float(read(c, n) or 0) for n in ('min_measurement', 'max_measurement')); v = None
            if name == 'height': v = s.w['tall'] * 100
            elif 'masculin' in name or 'feminin' in name: v = lo + (hi - lo) * (.1 if s.w['woman'] else .9)
            elif name in ('fat', 'weight', 'body fat'): v = lo + (hi - lo) * s.w['heavy']
            told.append(f'{name} {lo:.4g}..{hi:.4g}' + (f' = {v:.4g}' if v is not None else ''))
            if v is not None: write(c, 'is_active', True); write(c, 'target_measurement', min(max(v, lo), hi) if hi > lo else v)
        seen('body constraints', '; '.join(told)); r = ask(s.sub, 'set_body_constraints', (s.c, C)); ask(s.sub, 'commit_body_state', (s.c,)); return r is not NOTHING and '; '.join(told)

    def shape(s):
        """the head of our figure, given to the engine as points and triangles, with a picture on which it finds eyes and lips. So the person stays the same person"""
        F, K, H = figure_of(s.who); P, T = F.part(H); B = K['bones']; eye = [50 * (B['eye_l'][i] + B['eye_r'][i]) for i in range(3)]; eye[0] = -eye[0] + 1.5; v3 = kind('Vector3f', 'Vector'); mesh = filled(('ConformTargetMesh',)); told = [f'{len(P)} points, {len(T) // 3} triangles']
        if mesh is None: return False
        N = fields(mesh); head = [n for n in N if 'head' in n] or N; got = [0, 0]
        for n in head:
            if 'vert' in n and 'ind' not in n: got[0] += write(mesh, n, [v3(*p) for p in P]) or write(mesh, n, [unreal.Vector(*p) for p in P])
            elif any(w in n for w in ('triang', 'indic', 'index', 'face')): got[1] += write(mesh, n, T)
        if not all(got): raise RuntimeError(f'the points could not be written into ConformTargetMesh, whose properties are: {" ".join(N)}')
        params = filled(('ConformTargetParams',), conform_target_mesh=mesh, auto_solve=True); sk = unreal.load_asset(f'{PEOPLE}/SK_{s.who}'); curves = None; size = 1024
        for source in (('BASE_COLOR',), ('FINAL_COLOR_LDR',)) if sk else ():
            C, (at, turn, fov) = photograph(sk, eye, f'{s.who}_ours', size, hidden=('hair', 'glasses'), source=source); X = C
            u = kind('PromotedFrameUtils')                # the way of the guide: the picture is read from the disk again, in the form that the finder of faces wants
            if u: r = ask(u, 'get_promoted_frame_as_pixel_array_from_disk', (os.path.join(OUT, f'{s.who}_ours.png'),)); X = r if r is not NOTHING else X
            if isinstance(X, tuple): X = next((x for x in X if not isinstance(x, (bool, int))), C)
            r = ask(s.sub, 'track_face_landmarks_from_image', (X, size, size)); r = next((x for x in r if not isinstance(x, bool)), None) if isinstance(r, tuple) else r
            if r is not NOTHING and r not in (None, False): curves = r; told.append('eyes and lips found in the picture'); break
        if curves is not None:
            write(params, 'curve_tracking_points', curves); view = unreal.MinimalViewInfo(); [write(view, k, v) for k, v in dict(location=at, rotation=turn, fov=fov, aspect_ratio=1.).items()]; write(params, 'camera_view_info', view)
            any(write(params, 'image_size', c(size, size)) for c in (getattr(unreal, n) for n in ('IntPoint', 'Int32Point', 'Vector2D') if hasattr(unreal, n)))
        else: told.append('NO eyes and lips found: only the shape counts, so look at lids and mouth')
        key = filled(('MetaHumanCharacterTargetMeshKey',))
        for n in fields(key) if key else ():
            v = read(key, n); e = member(type(v), 'HEAD', 'FACE') if hasattr(unreal, 'EnumBase') and isinstance(v, unreal.EnumBase) else None
            if e is not None: write(key, n, e)
        r = ask(s.sub, 'conform_to_target_meshes', (s.c, key, params), (s.c, params)); told.append(f'answer: {r}'); ask(s.sub, 'commit_face_state', (s.c,)); seen('conform', '; '.join(told))
        if r in (NOTHING, False): raise RuntimeError('; '.join(told))
        return '; '.join(told)

    def skin(s):
        S = read(s.c, 'skin_settings'); k = read(S, 'skin') if S else None
        if k is None: return False
        rgb = linear(s.w['lab']); col = unreal.LinearColor(*rgb, 1.); uv = ask(s.sub, ['estimate_skin_tone'], (col, 0), (col,), quiet=True); told = []
        if uv is not NOTHING and hasattr(uv, 'x'): write(k, 'u', uv.x); write(k, 'v', uv.y); told.append(f'u {uv.x:.3f} v {uv.y:.3f}')
        else: told.append('the colour of the skin stays as it came: no function finds its place on the field of colours. Look at it and write u and v into the wishes')
        for n, w in dict(u=s.w.get('u'), v=s.w.get('v'), face_texture_index=s.w['page'], body_texture_index=s.w.get('body_page'), roughness=s.w['rough']).items():
            if w is not None: write(k, n, w)
        write(k, 'show_top_underwear', True); write(S, 'skin', k); f = read(S, 'freckles')
        if f is not None and s.w['freckles']:
            write(f, 'density', s.w['freckles']); write(f, 'strength', s.w['freckles']); m = member(getattr(unreal, 'MetaHumanCharacterFrecklesMask', None), 'TYPE1', 'TYPE_1', 'TYPE')
            if m is not None: write(f, 'mask', m)
            write(S, 'freckles', f)
        write(s.c, 'skin_settings', S); r = ask(s.sub, 'commit_skin_settings', (s.c, S)); return r is not NOTHING and '; '.join(told)

    def eyes(s):
        S = read(s.c, 'eyes_settings')
        if S is None: return False
        for side in ('eye_left', 'eye_right'):
            e = read(S, side); i = read(e, 'iris') if e is not None else None
            if i is None: return False
            write(i, 'primary_color_u', s.w['iris'][0]); write(i, 'primary_color_v', s.w['iris'][1]); write(e, 'iris', i); write(S, side, e)
        write(s.c, 'eyes_settings', S); return ask(s.sub, 'commit_eyes_settings', (s.c, S)) is not NOTHING

    def hair(s):
        L = [x for x in assets_of('MetaHumanWardrobeItem')]; box = read(s.c, 'internal_collection') or ask(s.c, 'get_mutable_internal_collection'); inst = read(box, 'default_instance') if box is not NOTHING else None; told = []
        if inst is None: inst = ask(box, ['get_mutable_default_instance', 'get_default_instance']) if box is not NOTHING else NOTHING
        if inst is NOTHING or not L: raise RuntimeError(f'{len(L)} pieces in the wardrobe, collection {box}')
        keys = {}
        for slot, words, tell_ in (('Hair', s.w['hair'], 'hair'), ('Eyebrows', s.w['brows'], 'eyebrow'), ('Beard', s.w['beard'], 'beard'), ('Mustache', s.w['moustache'], 'mustache')):
            H = [x for x in L if tell_ in x[1].lower().replace('moustache', 'mustache') and (slot == 'Hair' or 'hair_' not in x[0].lower())]; p = best(H, words) if words else None
            if not words: continue
            if p is None: told.append(f'{slot}: nothing fits among {len(H)}'); continue
            k = ask(box, 'try_add_item_from_wardrobe_item', (slot, unreal.load_asset(p[1])))
            if isinstance(k, tuple): k = next((x for x in k if not isinstance(x, bool)), NOTHING)
            if k in (NOTHING, None): told.append(f'{slot}: {p[0]} was not taken'); continue
            r = ask(inst, 'set_single_slot_selection', (slot, k), quiet=True)
            if r is NOTHING:
                q = filled(('MetaHumanPipelineSlotSelection',), slot_name=slot, selected_item=k); r = ask(inst, 'try_add_slot_selection', (q,))
            keys[slot] = k; told.append(f'{slot}: {p[0]}' + (' (not chosen)' if r is NOTHING else ''))
        seen('hair', '; '.join(told)); s.colours(box, inst, keys, told); return '; '.join(told)

    def colours(s, box, inst, keys, told):
        """the parameters of a groom are only known after the character was put together once for the window"""
        want = {'melanin': s.w['melanin'], 'redness': s.w['red'], 'whiteamount': s.w['white'], 'white': s.w['white'], 'gray': s.w['white'], 'greyamount': s.w['white']}; ask(s.sub, 'assemble_for_preview', (s.c,), quiet=True)
        for slot, k in keys.items():
            C = kind('MetaHumanPaletteItemPath'); path = None
            for o in ((k,), ()):
                try: path = C(*o); break
                except Exception: pass
            if path is not None and not fields(path): seen('MetaHumanPaletteItemPath', 'shows no properties')
            R = ask(inst, ['get_instance_parameters', 'get_overridden_instance_parameters'], (path,), (), quiet=True); done = []
            for p in (R if R is not NOTHING and hasattr(R, '__iter__') else ()):
                n = str(read(p, 'name', 'parameter_name') or ask(p, 'get_name', quiet=True)); v = want.get(n.lower().replace('_', '').replace(' ', ''))
                if v is not None and ask(p, 'set_float', (float(v),)) is not NOTHING: done.append(f'{n}={v}')
            told.append(f"{slot} colour: {' '.join(done) or 'NOT set'}")

    def rig(s):
        q = filled(('MetaHumanCharacterAutoRiggingRequestParams',), blocking=True, report_progress=False, rig_type=member(kind('MetaHumanRigType'), 'JOINTS_AND_BLEND', 'BLEND')); r = ask(s.sub, 'request_auto_rigging', (s.c, q), (s.c,)); return s.rigged(r)

    def rigged(s, r=None):
        q = ask(s.sub, ['get_rigging_state', 'is_character_rigged'], (s.c,), quiet=True); said = f'answer {r}, state {q}'
        if r in (NOTHING, False) or 'UNRIGGED' in str(q).upper() or q is False: raise RuntimeError(f'{said}. Is the editor signed in to Epic (the window for it opens at the first request) and is there internet?')
        return said

    def pictures(s):
        q = filled(('MetaHumanCharacterTextureRequestParams',), blocking=True, report_progress=False); r = ask(s.sub, 'request_texture_sources', (s.c, q), (s.c,)); return r not in (NOTHING, False)

    def assemble(s):
        r = ask(s.sub, 'can_build_meta_human', (s.c,), quiet=True); seen('can_build_meta_human', r)
        if r is False or isinstance(r, tuple) and r[0] is False: raise RuntimeError(f'the engine says it cannot be assembled yet: {r}')
        kinds = kind('MetaHumanDefaultPipelineType'); q = filled(('MetaHumanCharacterEditorBuildParameters',), pipeline_type=member(kinds, 'CINE') if 'cine' in s.words else member(kinds, 'OPTIMIZED'), pipeline_quality=member(kind('MetaHumanQualityLevel'), 'HIGH', 'CINEMATIC'),
                 absolute_build_path=f'{HOME}/{s.who}', common_folder_path=f'{HOME}/Common', name_override=s.who); r = ask(s.sub, 'build_meta_human', (s.c, q)); return r not in (NOTHING, False)

    def result(s):
        """the finished blueprint gets the name that the game looks for, and what it is made of is written down"""
        unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous([HOME], True); mine = [x for x in assets_of('SkeletalMesh', 'Blueprint', 'GroomAsset', 'GroomBindingAsset', under=HOME) if f'/{s.who}/' in x[1]]; B = [x for x in assets_of('Blueprint', under=HOME) if f'/{s.who}/' in x[1] or x[0].lower() == f'bp_{s.who}']; want = f'{HOME}/BP_{s.who}'
        if not B: raise RuntimeError(f'no blueprint under {HOME}/{s.who}; there is: {mine}')
        if ASSETS.does_asset_exist(want): pass
        elif not ASSETS.rename_asset(B[0][1], want): raise RuntimeError(f'{B[0][1]} could not be renamed to {want}')
        told = []; E = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
        for n, p in assets_of('SkeletalMesh', under=f'{HOME}/{s.who}'):
            m = unreal.load_asset(p); post = read(m, 'post_process_anim_blueprint'); told.append(f"{n}: {E.get_lod_count(m)} levels, {E.get_num_verts(m, 0)} points, {len(m.get_all_morph_target_names()) if hasattr(m, 'get_all_morph_target_names') else '?'} shapes, after the pose: {post.get_name() if post else 'NOTHING (the face will not move)'}")
        seen(f'result {s.who}', '; '.join(told)); return '; '.join(told)

    def run(s):
        if s.sub is None or not s.step('create', s.create): return False
        try:
            if not s.step('open for editing', s.open): return False
            s.step('body', s.body); shaped = s.step('shape of our head', s.shape); s.step('skin', s.skin); s.step('eyes', s.eyes); s.step('hair', s.hair); ASSETS.save_loaded_asset(s.c, False)
            if not shaped and not {'preset', 'anyway'} & set(s.words): say(f'{s.who}: not the face of our person, so it is not sent to Epic. By hand: METAHUMAN.md, step 6. The word "anyway" goes on nevertheless'); return False
            if 'local' in s.words: return shaped
            if not s.step('rig, made by Epic', s.rig): return False       # first this one: signing in happens here, and the pictures fail without it
            s.step('pictures of the skin, made by Epic', s.pictures); ASSETS.save_loaded_asset(s.c, False)
            good = s.step('assemble', s.assemble) and s.step('result', s.result)
        finally:
            ask(s.sub, 'remove_object_from_edit', (s.c,), quiet=True); s.c = None
        good &= s.step('our figure without its head', lambda: import_headless(s.who)); ASSETS.save_directory(HOME, only_if_is_dirty=True, recursive=True) if hasattr(ASSETS, 'save_directory') else None
        return good


def keep(): write_json(RECORD, dict(FOUND, engine=str(unreal.SystemLibrary.get_engine_version()), when=time.strftime('%Y-%m-%d %H:%M')))


# ------------------------------------------------------------------ the commands
def probe():
    """everything about MetaHuman that this engine shows to scripts. Never fails, also without the plugin"""
    path = os.path.join(SAVED, 'gl_metahuman_probe.txt'); out = [f'engine {unreal.SystemLibrary.get_engine_version()}', '']; short = lambda t: ' '.join(str(t or '').split())[:900]
    def part(title, f):
        out.append(f'==== {title}')
        try: out.extend(f() or ['nothing'])
        except Exception as e: out.append(f'could not be read: {type(e).__name__}: {e}')
        out.append('')
    names = [n for n in dir(unreal) if any(w in n.lower().replace('_', '') for w in WORDS)]
    def members():
        L = []
        for n in names:
            c = getattr(unreal, n); base = set(dir(getattr(unreal, 'Object', object))) | set(dir(object)); L += ['', f'-- {n}: {short(getattr(c, "__doc__", ""))}']
            L += [f'   {m}: {short(getattr(getattr(c, m, None), "__doc__", ""))}' for m in dir(c) if not m.startswith('__') and m not in base]
        return L
    def files():
        L, top = [], os.path.join(full(unreal.Paths.engine_plugins_dir()))
        for folder, dirs, F in os.walk(top):
            if 'metahuman' not in folder.lower(): dirs[:] = [d for d in dirs if folder == top or 'metahuman' in d.lower() or folder.count(os.sep) - top.count(os.sep) < 2]
            for f in sorted(F):
                p = os.path.join(folder, f)
                if 'metahuman' in p.lower() and f.endswith(('.py', '.uplugin')) and os.path.getsize(p) < 400000:
                    with open(p, encoding='utf-8', errors='replace') as h: L += ['', f'-- {p}', h.read()]
        return L
    part('plugins that are on', lambda: [' '.join(sorted(str(n) for n in unreal.PluginBlueprintLibrary.get_enabled_plugin_names() if any(w in str(n).lower() for w in ('metahuman', 'riglogic', 'hair', 'chaos', 'livelink', 'python'))))])
    part(f'{len(names)} classes, structures and enumerations', members)
    part('characters that are there (presets)', lambda: [f'{a}   {b}' for a, b in assets_of('MetaHumanCharacter')]); part('the wardrobe', lambda: [f'{a}   {b}' for a, b in assets_of('MetaHumanWardrobeItem')]); part('files of the engine', files)
    os.makedirs(SAVED, exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f: f.write('\n'.join(out))
    keep(); say(f'{path}: {len(names)} names. {"MetaHuman is here" if hasattr(unreal, "MetaHumanCharacterEditorSubsystem") else "MetaHuman Creator is NOT here (METAHUMAN.md, steps 1 and 2)"}'); return hasattr(unreal, 'MetaHumanCharacterEditorSubsystem')


def look(who):
    b = unreal.load_asset(f'{HOME}/BP_{who}')
    if b is None: raise RuntimeError(f'{HOME}/BP_{who} is not there: first "make {who}"')
    B = read_json(os.path.join(GAME, 'data', 'people.json'))[who]['bones']; eye = [50 * (B['eye_l'][i] + B['eye_r'][i]) for i in range(3)]; eye[0] = -eye[0]
    for name, side in (('front', 0.), ('side', 40.)): photograph(b, eye, f'{who}_{name}', 1600, side, source=('FINAL_COLOR_LDR',))


def main(*words):
    NOW[0] = 'metahuman'; words = [str(w).lower() for w in words]; what = words[0] if words else 'probe'; extra = {'again', 'local', 'preset', 'anyway', 'cine', 'all'}; W = {k: dict(v) for k, v in WHO.items()}
    if os.path.isfile(WISHES):
        with care('gl_metahuman_wishes.json'):
            for k, v in read_json(WISHES).items(): W.setdefault(k, dict(one(1.75, (62, 14, 17), .6, .1, 0, (.5, .5), []))).update(v)
    who = [w for w in words[1:] if w not in extra] or (list(W) if 'all' in words else []); strange = [w for w in who if w not in W]
    if what not in ('probe', 'make', 'look', 'heads') or strange or what != 'probe' and not who: unreal.log_error(f"Glacier Line: say probe, or make, look or heads with one of: {' '.join(W)} all. Not known: {' '.join(strange) or what}"); return False
    if what == 'probe': return probe()
    if what == 'heads':
        for w in who:
            with care(f'head of {w}'): heads(w)
        return not page()['errors']
    if not hasattr(unreal, 'MetaHumanCharacterEditorSubsystem'): subsystem(); keep(); return False
    if alone() and not {'anyway', 'local'} & set(words): wrong('MetaHumans can only be made in the open editor: Epic asks for the account in a window'); return False
    good = True; unreal.AssetRegistryHelpers.get_asset_registry().search_all_assets(True)
    for n, w in enumerate(who):
        if what == 'look':
            with care(f'pictures of {w}'): look(w)
            continue
        if what == 'make' and 'again' not in words and saved(f'{HOME}/BP_{w}') and saved(f'{HOME}/SK_{w}_mh'): say(f'{w} is ready'); continue
        good &= bool(Maker(w, W[w], words).run()); unreal.collect_garbage()
        if memory() > .8 and n + 1 < len(who): say(f'the memory is {memory():.0%} full and the engine does not give it back (known fault). Close the editor, open it and say: py gl_metahuman.py make {" ".join(who[n + 1:])}'); good = False; break
    keep(); say(f"METAHUMAN {'READY' if good and not page()['errors'] else 'NOT READY'}: {RECORD}"); return good and not page()['errors']


if __name__ == '__main__': main(*sys.argv[1:])
