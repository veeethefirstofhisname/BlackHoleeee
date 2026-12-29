"""Runs the set-up scripts of Content/Python without Unreal, against a pretended module `unreal`.

dry_setup.py names       every name of the engine that the scripts use stands in the description of its Python interface
dry_setup.py small       a small made up project: new, twice, changed, broken, repaired, the engine goes down, the open editor, no memory
dry_setup.py real        the real lists, models and sounds of this folder; the pictures from the internet are replaced by tiny ones, nothing is fetched
dry_setup.py people      the real people: their model files against the GLB files (needs numpy)
dry_setup.py texts       the texts of all real materials as shaders, with the arguments that the nodes give them (needs slangpy)
Without a word: names small real people. More words: cover (which pieces of the scripts did not run in `small`), -v (the log of the scripts as well)

The description is the file unreal.py that the editor writes to Intermediate/PythonStub when "Developer Mode" is on in the settings of the Python plugin (published copies
exist too). Its place: --stub FILE, or the variable GL_STUB. The pretended engine takes its classes, properties, kinds of values, functions and arguments from there, and does
by itself only what the scripts depend on. How it behaves is known from the documentation and the source, not from a try in Unreal."""
import ast
import contextlib
import glob
import hashlib
import http.server
import io
import json
import lzma
import math
import os
import re
import runpy
import shutil
import struct
import sys
import tempfile
import threading
import time
import types
import wave
import zipfile
import zlib

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); PY = os.path.join(os.path.dirname(HERE), 'Content', 'Python'); GAME = os.path.dirname(os.path.dirname(HERE)); FILES = sorted(f for f in os.listdir(PY) if f.startswith('gl_') and f.endswith('.py'))


def own_classes():
    """the classes of the project that the scripts need, as Python will see them: functions and arguments from the headers in Source"""
    kinds = {'FString': 'str', 'TArray<FString>': 'Array[str]', 'bool': 'bool', 'int32': 'int32'}; snake = lambda n: re.sub(r'(?<=[a-z0-9])(?=[A-Z])', '_', n).lower(); out = {n: dict(there=False) for n in ('GlImport', 'GlWorld', 'GlSky')}
    for f in glob.glob(os.path.join(os.path.dirname(HERE), 'Source', '**', '*.h'), recursive=True):
        with open(f, encoding='utf-8') as r: t = re.sub(r'//[^\n]*', '', r.read())
        for m in re.finditer(r'\bclass\s+(?:\w+_API\s+)?[UA](Gl\w+)\s*(?:final\s*)?:\s*public', t):
            if m[1] in out: out[m[1]] = {snake(g[1]): [(snake(re.sub('^b(?=[A-Z])', '', a.split()[-1])), kinds.get(k := re.sub(r'^const |[&* ]+$|^class ', '', a.rsplit(None, 1)[0]), k[1:]), False) for a in filter(None, map(str.strip, g[2].split(',')))] for g in re.finditer(r'UFUNCTION\([^)]*\)\s*static\s+[\w<>]+\s+(\w+)\(([^)]*)\)', t)} | dict(there=True)
    return out


OWN = own_classes()


# ------------------------------------------------------------------ the description of the interface
class Info:
    """one class: bases, props {name: (kind, can be written)}, direct (properties that also work with a dot), methods {name: (arguments, of the class)}, values of an enum, module"""


class Stub:
    def __init__(s, path):
        with open(path, encoding='utf-8-sig') as f: s.text = f.read()
        a = [(m.start(), m[1], m[2]) for m in re.finditer(r'^(class|def) (\w+)', s.text, re.M)]; s.at = {n: (b, e[0]) for (b, _, n), e in zip(a, a[1:] + [(len(s.text),)])}; s.functions = {n for _, k, n in a if k == 'def'}; s.known = {}
    def __contains__(s, n): return n in s.at
    @staticmethod
    def arguments(f):
        a = f.args; d = [None] * (len(a.args) - len(a.defaults)) + list(a.defaults); return [(x.arg, ast.unparse(x.annotation) if x.annotation else '', y is not None) for x, y in zip(a.args, d) if x.arg not in ('self', 'cls')]
    def function(s, n): return s.arguments(ast.parse(s.text[slice(*s.at[n])]).body[0])
    def info(s, n):
        if n in s.known: return s.known[n]
        c = ast.parse(s.text[slice(*s.at[n])]).body[0]; doc = ast.get_docstring(c, clean=False) or ''; i = Info(); i.name, i.bases, i.direct, i.methods, i.values = n, [ast.unparse(b) for b in c.bases], set(), {}, []
        i.props = {m[1]: (m[2], m[3] == 'Read-Write') for m in re.finditer(r'^\s*- ``(\w+)`` \((.+?)\):\s+\[(Read-Write|Read-Only)', doc, re.M)}; i.module = (re.findall(r'\*\*Module\*\*: (\w+)', doc) or [''])[0]
        for x in c.body:
            if isinstance(x, ast.AnnAssign): i.values.append(x.target.id)
            elif isinstance(x, ast.FunctionDef):
                d = [ast.unparse(q) for q in x.decorator_list]
                if 'property' in d: i.direct.add(x.name)
                elif not any(q.endswith('.setter') for q in d): i.methods[x.name] = (s.arguments(x), 'classmethod' in d)
        s.known[n] = i; return i
    def line(s, n):
        """the class and everything it comes from"""
        while n in s.at: i = s.info(n); yield i; n = i.bases[0] if i.bases else ''
    def has(s, n, what): return any(what in i.values or what in i.methods or what in i.props or what in i.direct for i in s.line(n))


# ------------------------------------------------------------------ the pretended objects
class Meta(type):
    def __getattr__(c, n):
        if not n.startswith('_'):
            for i in c.line:
                if n in i.values: v = c.__new__(c); object.__setattr__(v, 'name', n); setattr(c, n, v); return v
                if n in i.methods and i.methods[n][1]: return c.e.method(c, None, i, n)
        raise AttributeError(f"type object '{c.__name__}' has no attribute '{n}'")


class Thing(metaclass=Meta):
    line = (); e = None
    def __init__(s, *a, **k):
        object.__setattr__(s, 'v', {}); object.__setattr__(s, 'set', set()); start = next((i.methods['__init__'][0] for i in s.line if '__init__' in i.methods), [])
        s.e.call(type(s).__name__, start, a, k, lambda **g: [s.set_editor_property(n, x) if any(n in i.props for i in s.line) else s.v.__setitem__(n, x) for n, x in g.items()]); s.e.born(s)
    def kind(s, n):
        for i in s.line:
            if n in i.props: return i.props[n]
        raise Exception(f"{type(s).__name__}: Failed to find property '{n}' for attribute '{n}' on '{type(s).__name__}'")
    def get_editor_property(s, name):
        t, _ = s.kind(name)
        if name not in s.v: s.v[name] = s.e.usual(s, name, t)
        return s.v[name]
    def set_editor_property(s, name, value, notify_mode=None):
        t, w = s.kind(name)
        if not w: raise Exception(f"{type(s).__name__}: Property '{name}' for attribute '{name}' on '{type(s).__name__}' is read-only and cannot be set")
        if not s.e.fits(value, t): raise TypeError(f"{type(s).__name__}: Failed to convert type '{type(value).__name__}' to property '{name}' ({t})")
        old = s.v.get(name); s.v[name] = list(value) if isinstance(value, (list, tuple)) else value; s.set.add(name); mode = notify_mode.name if notify_mode else 'DEFAULT'
        if mode == 'ALWAYS' or mode == 'DEFAULT' and old != value: s.e.told(s, name)
    def __getattr__(s, n):
        if not n.startswith('_') or n in ('__enter__', '__exit__'):
            for i in s.line:
                if n in i.direct: return s.get_editor_property(n)
                if n in i.methods: return s.e.method(type(s), None if i.methods[n][1] else s, i, n)
        raise AttributeError(f"'{type(s).__name__}' object has no attribute '{n}'")
    def __setattr__(s, n, v):
        if any(n in i.direct for i in s.line): s.set_editor_property(n, v)
        else: raise AttributeError(f"'{type(s).__name__}' object has no attribute '{n}'")
    def get_path_name(s): return f"{s.path}.{s.path.rpartition('/')[2]}" if 'path' in s.__dict__ else f'/Engine/Transient.{type(s).__name__}_0'
    def __str__(s): return f'<{type(s).__name__}.{s.name}>' if 'name' in s.__dict__ else ' '.join(f'{float(x):g}' for x in s.v.values()) if all(isinstance(x, (int, float)) for x in s.v.values()) else object.__repr__(s)


class EngineDown(BaseException):
    """the whole program is gone: nothing in the scripts can catch that, and nothing they write afterwards counts (start() puts the files back)"""
    def __init__(s, why, project): super().__init__(why); s.files = {f: open(f, 'rb').read() for f in glob.glob(os.path.join(project, 'Saved', '*.json'))}


def keep(o, n, v): object.__setattr__(o, n, v)


# inputs and outputs of the nodes. '' as an input: the first one, which is reached without a name
N3, N1 = ([], ['']), ([], [''])
NODES = {'WorldPosition': ([], ['XYZ', 'XY', 'Z']), 'LocalPosition': ([], ['XYZ', 'XY', 'Z']), 'VertexNormalWS': N3, 'VertexTangentWS': N3, 'Transform': ([''], ['']), 'TransformPosition': ([''], ['']), 'TruncateLWC': ([''], ['']), 'Constant3Vector': ([], ['', 'R', 'G', 'B']),
         'Constant': N1, 'Time': N1, 'TwoSidedSign': N1, 'VertexColor': ([], ['', 'R', 'G', 'B', 'A']), 'PixelDepth': N1, 'SceneDepth': (['UVs'], ['']), 'TextureCoordinate': N1, 'ScalarParameter': N1, 'VectorParameter': ([], ['', 'R', 'G', 'B', 'A', 'RGBA']), 'TextureObjectParameter': N1, 'CollectionParameter': N1, 'Subtract': (['A', 'B'], ['']),
         'Multiply': (['A', 'B'], ['']), 'RayTracingQualitySwitch': (['Normal', 'RayTraced'], ['']), 'SkyAtmosphereViewLuminance': N1, 'SkyAtmosphereLightDiskLuminance': N1, 'ClearCoatNormalCustomOutput': ([''], []), 'VolumetricAdvancedMaterialOutput': (['PhaseG', 'PhaseG2', 'PhaseBlend', 'MultiScatteringContribution', 'MultiScatteringOcclusion', 'MultiScatteringEccentricity', 'ConservativeDensity'], []), 'SingleLayerWaterMaterialOutput': (['Scattering Coefficients', 'Absorption Coefficients', 'Phase G', 'Color Scale Behind Water'], [])}
USUAL = {('Texture', 'srgb'): True, ('Material', 'tangent_space_normal'): True, ('Material', 'opacity_mask_clip_value'): .3333, ('MaterialExpressionMultiply', 'const_b'): 1., ('SoundFactory', 'auto_create_cue'): True}
MAKERS = dict(Material='MaterialFactoryNew', MaterialInstanceConstant='MaterialInstanceConstantFactoryNew', MaterialParameterCollection='MaterialParameterCollectionFactoryNew', VolumeTexture='VolumeTextureFactory', SubsurfaceProfile='SubsurfaceProfileFactory')
BROKEN = 'NOBODY_KNOWS_THIS'                              # a text with this word does not compile here


def size_of(f):
    """width and height of a png or jpg"""
    with open(f, 'rb') as r: b = r.read()
    if b[:4] == b'\x89PNG': return struct.unpack('>II', b[16:24])
    p = 2
    while p < len(b):
        n = struct.unpack('>H', b[p + 2:p + 4])[0]
        if b[p + 1] in (0xC0, 0xC1, 0xC2): return struct.unpack('>HH', b[p + 5:p + 9])[::-1]
        p += 2 + n
    raise ValueError(f'{f} is no picture')


class Engine:
    """one start of the editor. mode: what is different this time (see `small`)"""
    def __init__(s, stub, project, **mode):
        s.stub, s.project, s.mode, s.types, s.assets, s.calls, s.lines, s.bars, s.actors, s.world, s.unloaded, s.shapes, s.down = stub, project, mode, {}, {}, [], [], [], [], None, 0, {}, None; s.log_file = os.path.join(project, 'Saved', 'Logs', 'GlacierLine.log')
        os.makedirs(os.path.dirname(s.log_file), exist_ok=True); open(s.log_file, 'w').close(); e = s

        class Module(types.ModuleType):
            def __getattr__(m, n):
                if n.startswith('__'): raise AttributeError(n)
                v = e.find(n); m.__dict__[n] = v; return v
        s.module = Module('unreal')

    # ---- names
    def find(s, n):
        if n in OWN:
            if s.mode.get('no_cpp'): raise AttributeError(f"module 'unreal' has no attribute '{n}'")
            if s.mode.get('late_modules') and n not in s.modules: raise AttributeError(f"module 'unreal' has no attribute '{n}'")
            i = Info(); i.name, i.props, i.direct, i.values, i.methods = n, {}, set(), [], {k: (a, True) for k, a in OWN[n].items() if k != 'there' and not (s.mode.get('no_coat_helper') and k == 'connect_material_input')}
            return s.type(n, i, 'Object' if n == 'GlImport' else 'Actor')
        if n not in s.stub or n in s.mode.get('gone', ()): raise AttributeError(f"module 'unreal' has no attribute '{n}'")
        if n in s.stub.functions: return s.function(n)
        return s.type(n)
    def type(s, n, info=None, base=None):
        if n not in s.types:
            b = base or s.stub.info(n).bases[0]; up = s.type(b) if b in s.stub and not b.startswith('_') and b != 'object' else Thing; s.types[n] = Meta(n, (up,), {}); setattr(s.types[n], 'line', ([info] if info else [s.stub.info(n)]) + list(up.line)); s.types[n].e = s
        return s.types[n]
    def call(s, title, arguments, a, k, do):
        """checks the arguments the way the engine does it, writes the call down and does it"""
        names = [n for n, _, _ in arguments]; got = dict(zip(names, a))
        if len(a) > len(names) or set(k) - set(names) or set(k) & set(got): raise TypeError(f'{title}: wrong arguments {a} {k}, it takes {names}')
        got.update(k); need = [n for n, _, d in arguments if not d and n not in got]
        if need: raise TypeError(f'{title}: required argument {need[0]} not found')
        for n, t, _ in arguments:
            if n in got and not s.fits(got[n], t): raise TypeError(f"{title}: argument '{n}' cannot be a {type(got[n]).__name__}, it is {t}")
        s.calls.append((title, got)); return do(**got)
    def method(s, c, o, i, n):
        do = next((getattr(s, f'{k.name}_{n}') for k in c.line if hasattr(s, f'{k.name}_{n}')), None)
        if do is None: raise NotImplementedError(f'the dry run does not do {i.name}.{n}')
        return lambda *a, **k: s.call(f'{i.name}.{n}', i.methods[n][0], a, k, do if o is None else lambda **g: do(o, **g))
    def function(s, n):
        do = getattr(s, 'do_' + n, None)
        if do is None: raise NotImplementedError(f'the dry run does not do unreal.{n}')
        return lambda *a, **k: s.call('unreal.' + n, s.stub.function(n), a, k, do)

    # ---- values
    def fits(s, v, t):
        t = t.strip()
        if t.startswith(('Union[', 'Optional[')): return t.startswith('Opt') and v is None or any(s.fits(v, x) for x in ast.unparse(ast.parse(t).body[0].value.slice).strip('()').split(', '))
        if t in ('', 'Any', 'object', 'BaseException', 'TracebackType') or t.startswith('Type['): return True
        if t == 'bool': return isinstance(v, bool)
        if t in ('float', 'double'): return isinstance(v, (int, float)) and not isinstance(v, bool)
        if re.fullmatch(r'u?int\d*', t): return isinstance(v, int) and not isinstance(v, bool)
        if t in ('str', 'Name', 'Text'): return isinstance(v, str)
        if t.startswith('Array['): return isinstance(v, (list, tuple)) and all(s.fits(x, t[6:-1]) for x in v)
        if t in ('Class', 'type') or t.startswith('type('): return isinstance(v, type)
        if t in s.stub or t in OWN:
            c = s.type(t); return isinstance(v, c) or v is None and not any(i.name in ('StructBase', 'EnumBase') for i in s.stub.line(t)) or isinstance(v, (list, tuple)) and any(i.name == 'StructBase' for i in s.stub.line(t))
        raise NotImplementedError(f'the dry run does not know the kind of value {t}')
    def usual(s, o, n, t):
        for i in o.line:
            if (i.name, n) in USUAL: return USUAL[i.name, n]
        if t == 'bool': return False
        if t in ('float', 'double'): return 0.
        if re.fullmatch(r'u?int\d*', t): return 0
        if t in ('str', 'Name', 'Text'): return '' if t == 'str' else 'None'
        if t.startswith('Array['): return []
        if t in s.stub:
            L = [i.name for i in s.stub.line(t)]
            if 'EnumBase' in L: return getattr(s.type(t), s.stub.info(t).values[0])
            if 'StructBase' in L or t.startswith(('InterchangeGeneric', 'FbxSkeletalMesh')): return s.type(t)()
        return None

    # ---- what happens when something changes
    def born(s, o):
        L = {i.name for i in o.line}
        if 'MaterialExpression' in L:
            n = type(o).__name__[len('MaterialExpression'):]
            if n != 'Custom' and n not in NODES: raise NotImplementedError(f'the dry run does not know the node {n}')
            keep(o, 'links', {}); keep(o, 'outs', list(NODES[n][1]) if n != 'Custom' else ['return']); keep(o, 'owner', None); keep(o, 'id', None)
    def told(s, o, prop):
        """the engine learns that a property has changed"""
        L = {i.name for i in o.line}; n = type(o).__name__
        if 'MaterialExpression' in L:
            if n.endswith('Custom') and prop == 'additional_outputs': keep(o, 'outs', ['return'] + [x.v['output_name'] for x in o.v[prop]])
            if n.endswith('CollectionParameter') and o.v.get('collection'): keep(o, 'id', s.ids(o.v['collection']).get(o.v.get('parameter_name')))
            if o.owner: keep(o.owner, 'early', o.owner.early + bool(o.owner.roots)); s.compile(o.owner)
        elif n == 'Material': s.compile(o)
        elif 'Texture' in L and hasattr(o, 'size'):
            if n == 'VolumeTexture' and prop.startswith('source2d_') and o.v.get('source2d_texture') and o.v.get('source2d_tile_size_x') and o.v.get('source2d_tile_size_y'):
                a = o.v['source2d_texture']; w, h = o.v['source2d_tile_size_x'], o.v['source2d_tile_size_y']; keep(o, 'cuts', o.cuts + 1); keep(o, 'size', (w, h, (a.size[0] // w) * (a.size[1] // h))); keep(o, 'cut_from', a.path)
            if any(k & (k - 1) for k in o.size): o.v['mip_gen_settings'] = s.type('TextureMipGenSettings').TMGS_NO_MIPMAPS
            if not o.v.get('defer_compression') and o.size[0]: keep(o, 'built', o.built + 1)
        if hasattr(o, 'path'): keep(o, 'dirty', True)
    def compile(s, m):
        n = m.path.rsplit('/', 1)[1]
        if n in s.mode.get('kills', ()): raise EngineDown(f'the engine went down with {n}', s.project)
        keep(m, 'told_', m.told_ + 1); keep(m, 'last', s.graph(m))
    def ids(s, c): return {p.v['parameter_name']: k for k, p in enumerate(c.v.get('scalar_parameters', []) + c.v.get('vector_parameters', []))}

    # ---- assets
    def file(s, path, ending='.uasset'): return os.path.join(s.project, 'Content', *path.split('/')[2:]) + ending
    def new(s, kind, path):
        o = s.type(kind)() if isinstance(kind, str) else kind(); keep(o, 'path', path); keep(o, 'dirty', True); s.assets[path] = o; n = type(o).__name__
        if n == 'Material': keep(o, 'nodes', []); keep(o, 'roots', {}); keep(o, 'told_', 0); keep(o, 'early', 0); keep(o, 'last', None)
        if n in ('Texture2D', 'VolumeTexture'): keep(o, 'size', (0, 0)); keep(o, 'built', 0); keep(o, 'cuts', 0); keep(o, 'cut_from', '')
        if n == 'MaterialInstanceConstant': keep(o, 'parent', None); keep(o, 'values', {})
        if n in ('StaticMesh', 'SoundWave', 'SkeletalMesh', 'Skeleton'): keep(o, 'more', {})
        return o
    def freeze(s, v):
        if isinstance(v, Thing): return v.name if 'name' in v.__dict__ else v.path if hasattr(v, 'path') else {k: s.freeze(x) for k, x in v.v.items()}
        return [s.freeze(x) for x in v] if isinstance(v, (list, tuple)) else v
    def thaw(s, v, t):
        if t.startswith('Array['): return [s.thaw(x, t[6:-1]) for x in v]
        if t in ('str', 'Name', 'Text'): return v
        if t in s.stub and isinstance(v, str) and v.startswith('/'): return s.do_load_asset(v)
        if t in s.stub and isinstance(v, str): return getattr(s.type(t), v)
        if t in s.stub and isinstance(v, dict):
            o = s.type(t)()
            for k, x in v.items(): o.v[k] = s.thaw(x, o.kind(k)[0])
            return o
        return v
    def graph(s, m):
        at = {id(n): k for k, n in enumerate(m.nodes)}; link = lambda l: l and [at[id(l[0])], l[0].outs[l[1]]]
        return dict(nodes=[dict(kind=type(n).__name__[18:], set={k: s.freeze(n.v[k]) for k in sorted(n.set)}, inputs=[[i, link(n.links.get(i))] for i in s.inputs(n)], outs=n.outs, id=n.id) for n in m.nodes], roots={k: link(l) for k, l in m.roots.items()})
    def describe(s, o):
        d = dict(kind=type(o).__name__, set={k: s.freeze(o.v[k]) for k in sorted(o.v)})
        for k in ('size', 'built', 'cuts', 'cut_from', 'values', 'more', 'told_', 'early'):
            if hasattr(o, k): d[k] = s.freeze(getattr(o, k)) if k != 'values' else {n: s.freeze(x) for n, x in o.values.items()}
        if hasattr(o, 'parent'): d['parent'] = o.parent.path if o.parent else None
        if hasattr(o, 'nodes'): d['graph'] = s.graph(o); d['compiled_last'] = o.last == d['graph']
        return d
    def do_load_asset(s, name, **_):
        p = name.split('.')[0]
        if p in s.assets: return s.assets[p]
        if p == '/Engine/EngineResources/DefaultVolumeTexture': o = s.new('VolumeTexture', p); o.v['srgb'] = False; keep(o, 'size', (16, 16, 16)); return o
        if not p.startswith('/Game/') or not os.path.isfile(s.file(p)): return None
        with open(s.file(p), encoding='utf-8') as f: d = json.load(f)
        o = s.new(d['kind'], p); keep(o, 'dirty', False)
        for k, x in d['set'].items(): o.v[k] = s.thaw(x, o.kind(k)[0])
        for k in ('size', 'built', 'cuts', 'cut_from', 'more', 'told_', 'early'):
            if k in d: keep(o, k, d[k])
        if 'parent' in d: keep(o, 'parent', s.do_load_asset(d['parent']) if d['parent'] else None); keep(o, 'values', d['values'])
        if 'graph' in d:                                  # after loading only the number of nodes counts here, and what compiles
            for x in d['graph']['nodes']: n = s.type('MaterialExpression' + x['kind'])(); keep(n, 'owner', o); keep(n, 'outs', x['outs']); [n.v.__setitem__(k, y) for k, y in x['set'].items()]; o.nodes.append(n)
            keep(o, 'last', d['graph'])
        return o
    def EditorAssetSubsystem_does_asset_exist(s, _, asset_path): return asset_path in s.assets or s.seen and os.path.isfile(s.file(asset_path))
    def EditorAssetSubsystem_save_loaded_asset(s, _, asset_to_save, only_if_is_dirty=True):
        p = asset_to_save.path
        if s.mode.get('cannot_save') == p: return False
        if hasattr(asset_to_save, 'size') and asset_to_save.v.get('defer_compression'): raise AssertionError('a picture is saved before it was compressed')
        os.makedirs(os.path.dirname(s.file(p)), exist_ok=True)
        with open(s.file(p), 'w', encoding='utf-8') as f: json.dump(s.describe(asset_to_save), f)
        keep(asset_to_save, 'dirty', False); return True
    def EditorAssetSubsystem_delete_asset(s, _, asset_path_to_delete):
        s.assets.pop(asset_path_to_delete, None)
        if os.path.isfile(s.file(asset_path_to_delete)): os.remove(s.file(asset_path_to_delete))
        return True
    def EditorAssetSubsystem_rename_loaded_asset(s, _, source_asset, destination_asset_path): s.assets.pop(source_asset.path); keep(source_asset, 'path', destination_asset_path); s.assets[destination_asset_path] = source_asset; return True
    def EditorAssetSubsystem_duplicate_loaded_asset(s, _, source_asset, destination_asset_path):
        o = s.new(type(source_asset), destination_asset_path); o.v.update(source_asset.v); keep(o, 'more', dict(source_asset.more)); return o
    def EditorAssetSubsystem_list_assets(s, _, directory_path, recursive=True, include_folder=False): return [f"{p}.{p.rpartition('/')[2]}" for p in s.assets if p.startswith(directory_path + '/')]
    def AssetRegistryHelpers_get_asset_registry(s): return s.type('AssetRegistry')()
    seen = False
    def AssetRegistry_search_all_assets(s, _, synchronous_search): s.seen = True
    def AssetToolsHelpers_get_asset_tools(s): return s.type('AssetTools')()
    def AssetTools_create_asset(s, _, asset_name, package_path, asset_class, factory, calling_context='None'):
        p = f'{package_path}/{asset_name}'
        if s.EditorAssetSubsystem_does_asset_exist(None, p) or asset_name in s.mode.get('cannot_create', ()): return None
        if type(factory).__name__ != MAKERS.get(asset_class.__name__): raise EngineDown(f'{type(factory).__name__} cannot make a {asset_class.__name__}', s.project)
        return s.new(asset_class, p)
    def do_find_package(s, name): return s.type('Package')() if name in s.assets else None
    def EditorLoadingAndSavingUtils_unload_packages(s, packages_to_unload): s.unloaded += len(packages_to_unload); return True, ''
    def do_collect_garbage(s): pass
    def do_get_editor_subsystem(s, subsystem): return subsystem()

    # ---- import
    def AssetTools_import_asset_tasks(s, _, import_tasks):
        for t in import_tasks:
            f, folder, want = t.v['filename'], t.v['destination_path'], t.v['destination_name']; name = os.path.splitext(os.path.basename(f))[0]; name = want if s.mode.get('old_importer') and want else name + s.mode.get('other_names', ''); p = f'{folder}/{name}'; end = f.rsplit('.', 1)[1]; made = []
            if name in s.mode.get('kills', ()): raise EngineDown(f'the engine went down with {name}', s.project)
            if name in s.mode.get('cannot_import', ()): s.do_log_error(f'cannot import {f}'); continue
            if end in ('png', 'jpg'):
                o = s.assets.get(p) or s.new('Texture2D', p); keep(o, 'size', size_of(f)); fac = t.v.get('factory'); o.v.update(srgb=True, defer_compression=fac.v['defer_compression'] if fac and s.mode.get('old_importer') else False, compression_settings=s.type('TextureCompressionSettings').TC_DEFAULT); made = [p]
                keep(o, 'built', 0 if o.v['defer_compression'] else 1)
            elif end in ('wav', 'flac'):
                if end == 'wav':
                    with wave.open(f) as w: long = w.getnframes() / w.getframerate()
                else:
                    with open(f, 'rb') as w: b = w.read(26)
                    if b[:4] != b'fLaC' or b[4] & 127: s.do_log_error(f'cannot import {f}'); continue
                    long = (int.from_bytes(b[21:26], 'big') & (1 << 36) - 1) / (int.from_bytes(b[18:21], 'big') >> 4)
                o = s.assets.get(p) or s.new('SoundWave', p); o.v['looping'] = False; keep(o, 'more', dict(seconds=long)); made = [p]
                if t.v.get('factory') and t.v['factory'].v.get('auto_create_cue', True): raise EngineDown('a cue for every sound', s.project)
            elif end == 'glb': made = s.scene(f, p)
            elif end == 'fbx': made = s.figure(f, p, t)
            t.v['imported_object_paths'] = [f"{m}.{m.rpartition('/')[2]}" for m in made]
    def scene(s, f, p):
        """the importer for whole scenes: the x of a GLB becomes the x of the engine, its z the y, its up stays up; everything in centimetres"""
        with open(f, 'rb') as r: b = r.read()
        n = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + n]); assert struct.unpack('<I', b[8:12])[0] == len(b) and b[24 + n:28 + n] == b'BIN\0' and not n % 4, 'broken GLB'; A = J['accessors']; box = [A[q['attributes']['POSITION']] for q in J['meshes'][0]['primitives']]
        lo, hi = [min(a['min'][k] for a in box) for k in range(3)], [max(a['max'][k] for a in box) for k in range(3)]; turn = -1 if s.mode.get('turned_scene') else 1; o = s.new('StaticMesh', p + s.mode.get('other_names', '')); L = []
        for q in J['meshes'][0]['primitives']: k = s.type('StaticMaterial')(); k.v.update(material_slot_name=re.sub(r'\W', '_', J['materials'][q['material']]['name']), material_interface=None); L.append(k)
        if s.mode.get('splits'): s.new('StaticMesh', p + '_2')
        o.v['static_materials'] = L[bool(s.mode.get('loses')):]; keep(o, 'more', dict(lo=[lo[0] * 100, min(lo[2] * turn, hi[2] * turn) * 100, lo[1] * 100], hi=[hi[0] * 100, max(lo[2] * turn, hi[2] * turn) * 100, hi[1] * 100], nanite=False)); return [o.path]
    def StaticMesh_get_bounding_box(s, o): b = s.type('Box')(); b.v.update(min=s.type('Vector')(*o.more['lo']), max=s.type('Vector')(*o.more['hi'])); return b
    def StaticMesh_set_material(s, o, material_index, new_material): o.v['static_materials'][material_index].v['material_interface'] = new_material
    def StaticMeshEditorSubsystem_get_nanite_settings(s, _, static_mesh): n = s.type('MeshNaniteSettings')(); n.v['enabled'] = static_mesh.more['nanite']; return n
    def StaticMeshEditorSubsystem_set_nanite_settings(s, _, static_mesh, nanite_settings, apply_changes=True): static_mesh.more['nanite'] = nanite_settings.v['enabled']
    all_new, meshes = False, 0
    def GlImport_make_all(s, all): s.all_new = all
    def GlImport_import_models(s, files, names):
        """stands for GlImport.cpp: leaves alone what is up to date, reads the head of the others and keeps the materials that exist in this moment"""
        n, there = 0, lambda l: os.path.isfile(s.file(l))
        for f, name in zip(files, names):
            c = lambda x: re.sub('[^A-Za-z0-9_]', '_', x.replace('-', 'm')); folder, _, _ = name.rpartition('/'); p = f"/Game/World/Models/{folder or 'one'}/SM_{c(name)}"; stamp = [os.path.getsize(f), os.stat(f).st_mtime_ns]; o = s.do_load_asset(p)
            if o and o.more.get('stamp') == stamp and not s.all_new and not any(there(l) for l in o.more['gone']): n += 1; continue
            if name in s.mode.get('kills', ()): raise EngineDown(f'the engine went down with {name}', s.project)
            if name in s.mode.get('bad_models', ()): s.do_log_error(f'{name} is broken'); continue
            with open(f, 'rb') as r: b = r.read() if name.startswith('people/') else r.read(1 << 20)
            assert b[:4] == b'GLM1'; h = json.loads(b[8:8 + struct.unpack('<I', b[4:8])[0]]); s.shapes[name] = b if name.startswith('people/') else b''; o = o or s.new('StaticMesh', p)
            looks = ['/Game/World/Looks/MI_' + '__'.join([c(h['lib'])] + [c(x) for x in q[0].split('#')]) for q in h['parts']]; keep(o, 'more', dict(looks=[l if there(l) else None for l in looks], gone=[l for l in looks if not there(l)], stamp=stamp, nt=h['nt'])); s.EditorAssetSubsystem_save_loaded_asset(None, o); n += 1; s.meshes += 1
        return n
    def GlImport_connect_material_input(s, node, output, material, pin): assert pin in ('ClearCoat', 'ClearCoatRoughness'); material.roots['C++ ' + pin] = (node, node.outs.index(output)); return True

    # ---- people with bones
    fbx_new = True                                        # the engine starts with the new importer
    def SystemLibrary_execute_console_command(s, world_context_object, command, specific_player=None): ok(command[:-1] == 'Interchange.FeatureFlags.Import.FBX ' and command[-1] in '01', command); s.fbx_new = command[-1] == '1'
    def InterchangePipelineStackOverride_add_pipeline(s, o, pipeline_base): keep(o, 'pipe', pipeline_base)
    def figure(s, f, p, t):
        """an FBX of these tests is a text with slots and bones (centimetres, as the engine shows them). mode fbx_old, fbx_new: how the importer goes wrong (fails, small)"""
        with open(f, encoding='utf-8') as r: d = json.load(r)
        o = t.v.get('options'); way = 'old' if type(o).__name__ == 'FbxImportUI' else 'new'; wrong = s.mode.get('fbx_' + way, ''); ok((way == 'new') == s.fbx_new, f'{f}: the console variable asks for the other importer'); name = lambda v: getattr(v, 'name', v)
        if way == 'old':
            ok(type(t.v.get('factory')).__name__ == 'FbxFactory', 'factory'); v = {k: name(x) for k, x in o.v.items()}; want = dict(import_mesh=True, import_as_skeletal=True, mesh_type_to_import='FBXIT_SKELETAL_MESH', original_import_type='FBXIT_SKELETAL_MESH', automated_import_should_detect_type=False, import_animations=False, import_materials=False, import_textures=False, create_physics_asset=False); ok({k: v.get(k) for k in want} == want, f'options {v}')
            v = {k: name(x) for k, x in o.v['skeletal_mesh_import_data'].v.items()}; want = dict(convert_scene=True, force_front_x_axis=False, convert_scene_unit=True, import_uniform_scale=1., normal_import_method='FBXNIM_IMPORT_NORMALS', use_t0_as_ref_pose=False); ok({k: v.get(k) for k in want} == want, f'options {v}')
        else: q = o.pipe.v; ok(q['mesh_pipeline'].v['import_skeletal_meshes'] is True and q['mesh_pipeline'].v['create_physics_asset'] is False and q['material_pipeline'].v['import_materials'] is False and q['animation_pipeline'].v['import_animations'] is False, 'options of the new importer')
        if wrong == 'fails': s.do_log_error(f'cannot import {f}'); return []
        k = .01 if wrong == 'small' else 1.; bones = {b: [k * x for x in v] for b, v in d['bones'].items()}; m, sk = s.new('SkeletalMesh', p), s.new('Skeleton', p + '_Skeleton'); keep(m, 'more', dict(way=way, bones=bones)); keep(sk, 'more', dict(bones=bones)); m.v.update(skeleton=sk, materials=[], lod_info=[s.type('SkeletalMeshLODInfo')()])
        for x in d['slots']: q = s.type('SkeletalMaterial')(); q.v['material_slot_name'] = x; m.v['materials'].append(q)
        return [p, sk.path]
    def SkeletalMesh_get_imported_bounds(s, o): b = s.type('BoxSphereBounds')(); z = max(v[2] for v in o.more['bones'].values()) * 1.12; b.v.update(origin=s.type('Vector')(0., 0., z / 2), box_extent=s.type('Vector')(z / 3, z / 9, z / 2)); return b
    def AnimPoseExtensions_get_reference_pose(s, skeleton): a = s.type('AnimPose')(); keep(a, 'bones', skeleton.more['bones']); return a
    def AnimPoseExtensions_get_bone_names(s, pose): return list(pose.bones)
    def AnimPoseExtensions_get_ref_bone_pose(s, pose, bone_name, space=None): ok(space.name == 'WORLD', 'space of the bones'); t = s.type('Transform')(); t.v['translation'] = s.type('Vector')(*map(float, pose.bones[bone_name])); return t
    def SkeletalMeshEditorSubsystem_regenerate_lod(s, skeletal_mesh, new_lod_count=0, regenerate_even_if_imported=False, generate_base_lod=False):
        if s.mode.get('no_lods'): return False
        skeletal_mesh.v['lod_info'] = [s.type('SkeletalMeshLODInfo')() for _ in range(new_lod_count)]; return True

    # ---- materials
    def inputs(s, n): return [i.v['input_name'] for i in n.v['inputs']] if 'inputs' in n.v else [''] if type(n).__name__.endswith('Custom') else NODES[type(n).__name__[18:]][0]
    def out(s, n, name): return 0 if not name and n.outs else n.outs.index(name) if name in n.outs else None
    def MaterialEditingLibrary_create_material_expression(s, material, expression_class, node_pos_x=0, node_pos_y=0):
        if expression_class.__name__[18:] in s.mode.get('no_node', ()): return None
        o = expression_class(); keep(o, 'owner', material); material.nodes.append(o); return o
    def MaterialEditingLibrary_get_num_material_expressions(s, material): return len(material.nodes)
    def MaterialEditingLibrary_delete_all_material_expressions(s, material): del material.nodes[::2]; material.roots.clear()      # the old mistake of the engine: it deletes from the list that it walks through
    def MaterialEditingLibrary_get_material_expression_input_names(s, material_expression): return [i.replace(' ', '') if s.mode.get('names_without_gaps') else i for i in s.inputs(material_expression)]
    def MaterialEditingLibrary_connect_material_expressions(s, from_expression, from_output_name, to_expression, to_input_name):
        k, I, shown = s.out(from_expression, from_output_name), s.inputs(to_expression), s.MaterialEditingLibrary_get_material_expression_input_names(to_expression)
        if k is None or not I or to_input_name and to_input_name not in shown or from_expression.owner is not to_expression.owner or type(from_expression).__name__[18:] in s.mode.get('refuses', ()): return False
        to_expression.links[I[shown.index(to_input_name) if to_input_name else 0]] = (from_expression, k); return True
    def MaterialEditingLibrary_connect_material_property(s, from_expression, from_output_name, property_):
        k = s.out(from_expression, from_output_name)
        if k is None or property_.name in s.mode.get('refuses', ()): return False
        from_expression.owner.roots[property_.name] = (from_expression, k); return True
    def MaterialEditingLibrary_recompile_material(s, material): raise EngineDown('recompile_material ends 5.8 when the text of a material is wrong: nobody calls it', s.project)
    def trouble(s, g):
        """what the translator of the engine would complain about"""
        for n in g['nodes']:
            if n['kind'] == 'Custom':
                if BROKEN in n['set'].get('code', ''): return f"error X3004: undeclared identifier '{BROKEN}'"
                if any(l is None for _, l in n['inputs']): return '(Node Custom) Missing input'
            if n['kind'] == 'CollectionParameter' and n['id'] is None: return '(Node CollectionParameter) CollectionParameter has invalid parameter'
        return '' if {'MP_BASE_COLOR', 'MP_EMISSIVE_COLOR'} & set(g['roots']) else '(Node nothing) no colour'
    def MaterialEditingLibrary_get_statistics(s, material):
        q = s.type('MaterialStatistics')()
        if s.mode.get('no_graphics'): return q
        t = s.trouble(material.last or s.graph(material))
        if t: s.write('LogMaterial: Warning: [AssetLog] ' + s.file(material.path) + ': Failed to compile Material for platform PCD3D_SM6, Default Material will be used in game.\n\t/Engine/Generated/Material.ush(3101,10-26):  ' + t)
        q.v['num_pixel_shader_instructions'] = 0 if t or material.path.rsplit('/', 1)[1] in s.mode.get('silent', ()) else 200; return q
    def MaterialEditingLibrary_clear_all_material_instance_parameters(s, instance): instance.values.clear()
    def MaterialEditingLibrary_set_material_instance_parent(s, instance, new_parent): keep(instance, 'parent', new_parent)
    def value(s, instance, n, v): instance.values[n] = v; return False      # the answer of the engine is always False in some versions
    def MaterialEditingLibrary_set_material_instance_scalar_parameter_value(s, instance, parameter_name, value, association=None): return s.value(instance, parameter_name, value)
    def MaterialEditingLibrary_set_material_instance_vector_parameter_value(s, instance, parameter_name, value, association=None): return s.value(instance, parameter_name, value)
    def MaterialEditingLibrary_set_material_instance_texture_parameter_value(s, instance, parameter_name, value, association=None): return s.value(instance, parameter_name, value)
    def MaterialEditingLibrary_update_material_instance(s, instance): keep(instance, 'dirty', True)
    def MaterialParameterCollection_get_scalar_parameter_names(s, o): return [p.v['parameter_name'] for p in o.v.get('scalar_parameters', [])]
    def MaterialParameterCollection_get_vector_parameter_names(s, o): return [p.v['parameter_name'] for p in o.v.get('vector_parameters', [])]

    # ---- level
    def map_file(s): return s.file('/Game/Maps/Valley', '.umap')
    def dies(s, what):
        if what in s.mode.get('kills', ()): raise EngineDown(what, s.project)
    def LevelEditorSubsystem_new_level(s, _, asset_path, is_partitioned_world=False):
        s.dies('new_level')
        if 'new_level' in s.mode.get('fails', ()): return False
        s.actors = []; s.world = asset_path; return s.store()
    def LevelEditorSubsystem_load_level(s, _, asset_path):
        s.dies('load_level')
        if 'load_level' in s.mode.get('fails', ()): return False
        with open(s.file(asset_path, '.umap')) as f: s.actors = [s.placed(s.find(k), at, label) for k, label, at in json.load(f)]
        s.world = asset_path; return True
    def LevelEditorSubsystem_save_current_level(s, _): return 'save_level' not in s.mode.get('fails', ()) and s.store()
    def store(s):
        os.makedirs(os.path.dirname(s.map_file()), exist_ok=True)
        with open(s.file(s.world, '.umap'), 'w') as f: json.dump([[type(a).__name__, a.label, a.at] for a in s.actors], f)
        return True
    def EditorLoadingAndSavingUtils_new_blank_map(s, save_existing_map): s.dies('new_blank_map'); s.actors = []; return None if 'new_blank_map' in s.mode.get('fails', ()) else s.type('World')()
    def EditorLoadingAndSavingUtils_save_map(s, world, asset_path): s.world = asset_path; return s.store()
    def EditorLoadingAndSavingUtils_save_dirty_packages_with_dialog(s, save_map_packages, save_content_packages): return True
    def placed(s, c, at, label=''): a = c(); keep(a, 'at', at); keep(a, 'label', label); return a
    def EditorActorSubsystem_get_all_level_actors(s, _): return list(s.actors)
    def EditorActorSubsystem_spawn_actor_from_class(s, _, actor_class, location, rotation=None, transient=False):
        s.dies(actor_class.__name__)
        if actor_class.__name__ in s.mode.get('fails', ()): return None
        s.actors.append(s.placed(actor_class, [location.x, location.y, location.z])); return s.actors[-1]
    def Actor_set_actor_label(s, o, new_actor_label, mark_dirty=True): keep(o, 'label', new_actor_label)

    # ---- log and other small things
    def write(s, t):
        s.lines.append(t)
        with open(s.log_file, 'a', encoding='utf-8') as f: f.write(t + '\n')
        if s.mode.get('loud'): print('   |', t)
    def do_log(s, arg): s.write(f'LogPython: {arg}')
    def do_log_warning(s, arg): s.write(f'LogPython: Warning: {arg}')
    def do_log_error(s, arg): s.write(f'LogPython: Error: {arg}')
    def do_log_flush(s): pass
    modules = ()
    def do_load_module(s, module):
        if s.mode.get('no_cpp') or module not in ('GlacierLine', 'GlacierLineEditor'): raise Exception(f"load_module: '{module}' is not a known module name")
        s.modules += ('GlImport',) if module.endswith('Editor') else ('GlWorld', 'GlSky')
    def Paths_project_dir(s): return os.path.relpath(s.project) + '/'
    def Paths_project_log_dir(s): return os.path.join(os.path.relpath(s.project), 'Saved', 'Logs') + '/'
    def Paths_engine_content_dir(s): return os.path.join(s.project, 'Engine', 'Content') + '/'
    def Paths_convert_relative_path_to_full(s, path, base_path=''): return os.path.abspath(path)
    def SystemLibrary_get_command_line(s): return 'GlacierLine.uproject' if s.mode.get('window') else 'GlacierLine.uproject -run=pythonscript -script="gl_setup.py all"'
    def SystemLibrary_get_engine_version(s): return '5.9.0-0+++pretended'
    def ScopedSlowTask___enter__(s, o): s.bars.append(o); return o
    def ScopedSlowTask___exit__(s, o, type, value, traceback): return False
    def ScopedSlowTask_make_dialog(s, o, can_cancel=False, allow_in_pie=False): pass
    frames = 0
    def ScopedSlowTask_enter_progress_frame(s, o, work=1., desc=''): s.frames += 1
    def ScopedSlowTask_should_cancel(s, o): return s.frames >= s.mode.get('cancel_at', 1e9)


# ------------------------------------------------------------------ the tests: small helpers
class Count:
    good = bad = 0
    def __call__(s, fine, what):
        if fine: s.good += 1
        else: s.bad += 1; print('   WRONG:', what)


ok = Count(); LOUD = False


def start(stub, project, words='all', **mode):
    """one start of the editor with the command of the README. down: what took the engine down, if it went down"""
    e = Engine(stub, project, loud=LOUD, **mode); sys.modules['unreal'] = e.module; old = sys.argv; sys.argv = ['gl_setup.py'] + words.split()
    for f in FILES: sys.modules.pop(f[:-3], None)
    try: runpy.run_path(os.path.join(PY, 'gl_setup.py'), run_name='__main__')
    except EngineDown as x: e.down = str(x); [write(f, b) for f, b in x.files.items()]
    finally: sys.argv = old
    f = os.path.join(project, 'Saved', 'gl_report.json'); e.report = json.load(open(f, encoding='utf-8')) if os.path.isfile(f) else {}; e.last = e.lines[-1] if e.lines else ''; return e


def steps(e, what): return {k: p[what] for k, p in e.report['steps'].items()}
def read(project, asset, ending='.uasset'):
    f = os.path.join(project, 'Content', *asset.split('/')[2:]) + ending
    if not os.path.isfile(f): return None
    with open(f, encoding='utf-8') as r: return json.load(r)
def write(f, b):
    os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f, 'wb') as w: w.write(b if isinstance(b, bytes) else b.encode() if isinstance(b, str) else json.dumps(b).encode())
def md5(b): return hashlib.md5(b).hexdigest()
def png(w, h, dot=(90, 120, 40, 255)):
    part = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d)); return b'\x89PNG\r\n\x1a\n' + part(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)) + part(b'IDAT', zlib.compress((b'\0' + bytes(dot) * w) * h)) + part(b'IEND', b'')
def jpg(w, h): return b'\xff\xd8\xff\xc0\x00\x0b\x08' + struct.pack('>HH', h, w) + b'\x01\x01\x11\x00\xff\xd9'      # only its head: the pretended importer looks at nothing else
def wav(seconds):
    b = io.BytesIO()
    with wave.open(b, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes(bytes(int(96000 * seconds)))
    return b.getvalue()
def glm(name, lib, slots, kind='solid', nt=5): h = json.dumps(dict(nv=3, nt=nt, lo=[0, 0, 0], step=.001, m=2047, cl=[], cs=[], parts=[[s, k, 1] for k, s in enumerate(slots)], size=[0] * 4, bytes=[0] * 4, name=name, lib=lib, kind=kind)).encode(); return b'GLM1' + struct.pack('<I', len(h)) + h
def world(names): return lzma.compress(b'GLW1' + struct.pack('<I', len(names)) + b''.join(struct.pack('<H', len(n.encode())) + n.encode() + bytes(4) + struct.pack('<2f3d', 1, 0, 0, 0, 0) for n in names) + bytes(8))


def glb(parts):
    """a GLB like those in people.zip. parts: name, rough, metal, picture, holes, points, directions, uv, colours, corners, kind of whole number for the corners"""
    B, V, A, P, M, T, I = bytearray(), [], [], [], [], [], []
    def view(b): V.append(dict(buffer=0, byteOffset=len(B), byteLength=len(b))); B.extend(b + b'\0' * (-len(b) % 4)); return len(V) - 1
    def add(rows, fmt, kind, code, **k): A.append(dict(bufferView=view(b''.join(struct.pack('<' + fmt * len(r), *r) for r in rows)), componentType=code, count=len(rows), type=kind, **k)); return len(A) - 1
    for name, rough, metal, picture, holes, p, n, uv, c, f, w in parts:
        at = dict(POSITION=add(p, 'f', 'VEC3', 5126, min=[min(x) for x in zip(*p)], max=[max(x) for x in zip(*p)]), NORMAL=add(n, 'f', 'VEC3', 5126), TEXCOORD_0=add(uv, 'f', 'VEC2', 5126))
        if c: at['COLOR_0'] = add([[round(x * 65535) for x in r] for r in c], 'H', 'VEC4', 5123, normalized=True)
        m = dict(name=name, doubleSided=True, pbrMetallicRoughness=dict(roughnessFactor=rough, metallicFactor=metal), **(dict(alphaMode='MASK') if holes else {}))
        if picture: I.append(dict(name=picture[0], mimeType='image/png', bufferView=view(picture[1]))); T.append(dict(source=len(I) - 1)); m['pbrMetallicRoughness']['baseColorTexture'] = dict(index=len(T) - 1)
        M.append(m); P.append(dict(attributes=at, indices=add([[x] for x in f], w, 'SCALAR', {'H': 5123, 'I': 5125}[w]), material=len(M) - 1))
    J = json.dumps(dict(asset=dict(version='2.0'), nodes=[dict(mesh=0, name='x')], meshes=[dict(primitives=P)], materials=M, textures=T, images=I, accessors=A, bufferViews=V, buffers=[dict(byteLength=len(B))])).encode(); J += b' ' * (-len(J) % 4)
    return b'glTF' + struct.pack('<III', 2, 28 + len(J) + len(B), len(J)) + b'JSON' + J + struct.pack('<I', len(B)) + b'BIN\0' + bytes(B)


def unpack(b):
    """reads a model file as DESIGN, section 3 says it. Slow and plain, so that it is easy to compare with the text"""
    k = struct.unpack('<I', b[4:8])[0]; H = json.loads(b[8:8 + k]); p = 8 + k; S = []
    for n in H['size']: S.append(lzma.decompress(b[p:p + n]) if n else b''); p += n
    assert p == len(b), 'more in the file than its head says'
    table = lambda j, cols, rows: [[sum(S[j][(c * H['bytes'][j] + q) * rows + r] << 8 * q for q in range(H['bytes'][j])) for r in range(rows)] for c in range(cols)]
    def sums(j, cols):
        out = []
        for c in table(j, cols, H['nv']):
            v, L = 0, []
            for u in c: v += (u >> 1) ^ -(u & 1); L.append(v)
            out.append(L)
        return out
    F, high = [], 0
    for c in table(0, 1, 3 * H['nt'])[0]: F.append(high - c); high += c == 0
    P = [[l + H['step'] * v for v in c] for l, c in zip(H['lo'], sums(1, 3))]; D = []
    for x, y in zip(*sums(2, 2)): x, y = x / H['m'], y / H['m']; z = 1 - abs(x) - abs(y); t = min(max(-z, 0), 1); x -= t if x >= 0 else -t; y -= t if y >= 0 else -t; q = math.sqrt(x * x + y * y + z * z); D.append((x / q, y / q, z / q))
    return H, F, list(zip(*P)), D, list(zip(*[[l + s * v for v in c] for l, s, c in zip(H['cl'], H['cs'], sums(3, len(H['cs'])))]))


# ------------------------------------------------------------------ what must come out, straight from DESIGN, section 5
def turned(a, b, what): return f'Transform[transform_source_type TRANSFORMSOURCE_{a}, transform_type TRANSFORM_{b}]({what})'
def fixed(*v): return f"Constant3Vector[constant {' '.join(map(str, v))} 0]"
VECTORS = [f'Wave{k}' for k in range(8)] + ['LakeEye'] + [f'HullA{k}' for k in range(10)] + [f'HullB{k}' for k in range(10)]
RAW = dict(WP='TruncateLWC(WorldPosition[world_position_shader_offset WPT_EXCLUDE_ALL_SHADER_OFFSETS].XYZ)', WR='WorldPosition[world_position_shader_offset WPT_CAMERA_RELATIVE_NO_OFFSETS].XYZ', WA='TruncateLWC(WorldPosition[world_position_shader_offset WPT_DEFAULT].XYZ)', Air='SkyAtmosphereViewLuminance', DiskA='SkyAtmosphereLightDiskLuminance[light_index 0]', LP='LocalPosition[included_offsets EXCLUDE_OFFSETS, local_origin INSTANCE].XYZ',
           WN='VertexNormalWS', TW='VertexTangentWS', BW=turned('TANGENT', 'WORLD', fixed(0, -1, 0)), LN=turned('WORLD', 'INSTANCE', 'VertexNormalWS'), MX=turned('WORLD', 'INSTANCE', fixed(1, 0, 0)), MXs=turned('WORLD', 'INSTANCE', fixed(1, 0, 0)), MY=turned('WORLD', 'INSTANCE', fixed(0, 1, 0)),
           MZ=turned('WORLD', 'INSTANCE', fixed(0, 0, 1)), OP=f'TruncateLWC(TransformPosition[transform_source_type TRANSFORMPOSSOURCE_INSTANCE, transform_type TRANSFORMPOSSOURCE_WORLD]({fixed(0, 0, 0)}))', Side='TwoSidedSign', Beat='Time', PixelAngle='PixelAngle.return', Near='Subtract(SceneDepth(-), PixelDepth)',
           CR=turned('CAMERA', 'WORLD', fixed(1, 0, 0)), CU=turned('CAMERA', 'WORLD', fixed(0, 1, 0)), **{f'UV{k}': f'TextureCoordinate[coordinate_index {k}]' for k in range(4)}, **{n: f'CollectionParameter[collection /Game/World/Looks/MPC_Valley, parameter_name {n}]' for n in ['Time', 'Wet', 'Wind', 'WindHeading', 'Snow', 'Dark'] + VECTORS})
KINDS = dict(opaque=('OPAQUE', 'DEFAULT_LIT', None), masked=('MASKED', 'TWO_SIDED_FOLIAGE', True), soft=('MASKED', 'TWO_SIDED_FOLIAGE', True), foliage=('OPAQUE', 'TWO_SIDED_FOLIAGE', True), coat=('OPAQUE', 'CLEAR_COAT', None), glass=('TRANSLUCENT', 'DEFAULT_LIT', True), water=('OPAQUE', 'SINGLE_LAYER_WATER', False),
             fall=('MASKED', 'TWO_SIDED_FOLIAGE', True), spray=('TRANSLUCENT', 'DEFAULT_LIT', True), sky=('OPAQUE', 'UNLIT', True), cut=('MASKED', 'DEFAULT_LIT', True), skin=('OPAQUE', 'SUBSURFACE_PROFILE', None), cloud=('ADDITIVE', 'DEFAULT_LIT', False))
PLACES = dict(Metallic='MP_METALLIC', Specular='MP_SPECULAR', NormalWS='MP_NORMAL', Emissive='MP_EMISSIVE_COLOR', Through='MP_SUBSURFACE_COLOR')
FLOAT = {1: 'CMOT_FLOAT1', 2: 'CMOT_FLOAT2', 3: 'CMOT_FLOAT3', 4: 'CMOT_FLOAT4'}


def plain(v): return ' '.join(f'{float(x):g}' for x in v.values()) if isinstance(v, dict) else f'{v:g}' if isinstance(v, float) else str(v)


def shown(g, link):
    """what comes in over a connection, as one line of text with everything that stands before it"""
    if link is None: return '-'
    n, out = g['nodes'][link[0]], link[1]
    if n['kind'] == 'Custom': return f"{n['set']['description']}.{out}"
    p = ', '.join(f'{k} {plain(v)}' for k, v in n['set'].items()); i = ', '.join(shown(g, l) for _, l in n['inputs']); return n['kind'] + (f'[{p}]' if p else '') + (f'({i})' if n['inputs'] else '') + (f'.{out}' if out else '')


def check_master(project, M, srgb, helper):
    """one parent material on the disk against its line in materials.json"""
    name, kind, have = M['name'], M['kind'], [o for o, _ in M['outputs']]; d = read(project, '/Game/World/Looks/' + name); ok(d is not None, f'{name} is missing')
    if d is None: return
    g, v = d['graph'], d['set']; blend, shade, sides = KINDS[kind]; C = {n['set']['description']: n for n in g['nodes'] if n['kind'] == 'Custom'}; pic = lambda k: f"TextureObjectParameter[parameter_name %s, sampler_type SAMPLERTYPE_{'COLOR' if srgb.get(k, True) else 'LINEAR_COLOR'}, texture /Game/World/Pictures/T_{re.sub('[^A-Za-z0-9_]', '_', k.replace('-', 'm'))}]"
    if shade == 'TWO_SIDED_FOLIAGE' and 'Through' not in have: shade = 'DEFAULT_LIT'
    if 'Cut' in have: blend = 'MASKED'
    want = dict(blend_mode='BLEND_' + blend, shading_model='MSM_' + shade, two_sided=M['two_sided'] if sides is None else sides, tangent_space_normal='NormalWS' not in have, used_with_instanced_static_meshes=True, used_with_nanite=M['nanite'] or M['kind'] == 'soft')
    if kind in ('masked', 'cut') or 'Cut' in have: want['opacity_mask_clip_value'] = .5
    if kind == 'sky': want['is_sky'] = True
    if kind == 'cloud': want.update(material_domain='MD_VOLUME', used_with_volumetric_cloud=True)
    if kind in ('fall', 'soft'): want['dither_opacity_mask'] = True
    if kind == 'soft': want['opacity_mask_clip_value'] = .3333
    if kind in ('glass', 'spray'): want['translucency_lighting_mode'] = 'TLM_SURFACE_PER_PIXEL_LIGHTING' if kind == 'glass' else 'TLM_VOLUMETRIC_NON_DIRECTIONAL'
    ok({k: v.get(k) for k in want} == want, f'{name}: settings {({k: v.get(k) for k in want if v.get(k) != want[k]})}'); ok(d['compiled_last'], f'{name}: something was changed after the last compiling'); ok(d['early'] == 0, f"{name}: compiled {d['early']} times when only a part of it was connected")
    number = lambda p, k, x: f'ScalarParameter[default_value {float(x[0]):g}, parameter_name {p}]' if k == 'F' else f"VectorParameter[default_value {' '.join(f'{float(y):g}' for y in x[:3])} 1, parameter_name {p}]"

    def text(title, code, args, outs, width=3):
        n = C.get(title); ok(n is not None, f'{name}: the text {title} is missing')
        if n is None: return
        ok(n['set']['code'] == code, f'{name}: {title} has another text'); ok(n['set']['output_type'] == FLOAT[width] and n['set'].get('additional_outputs', []) == [dict(output_name=o, output_type=FLOAT[w]) for o, w in outs] and n['outs'] == ['return'] + [o for o, _ in outs], f'{name}: outputs of {title}')
        got = [(i, shown(g, l)) for i, l in n['inputs']]; ok(got == args, f'{name}: inputs of {title}\n      {got}\n      {args}')

    text(name, M['code'], [(i, RAW[i]) for i in M['inputs']] + [(p, number(p, k, x)) for p, k, x in M['params']] + [(t, pic(k) % t) for t, k, _ in M['textures']], M['outputs']); R = {}; me = lambda o: f'{name}.{o}'; more = []
    if kind in ('opaque', 'coat'):
        c = C.get('rain'); code = c['set']['code'] if c else ''; ok('lerp(1.0,0.62,w)' in code and '0.12+0.35*Rough' in code and 'N.z*1.6-0.2' in code, f'{name}: wetness'); R['MP_BASE_COLOR'], R['MP_ROUGHNESS'] = 'rain.return', 'rain.RoughWet'
        text('rain', code, [('Base', me('return')), ('Rough', me('Roughness') if 'Roughness' in have else 'Constant[r 0.5]'), ('N', me('NormalWS') if 'NormalWS' in have else RAW['WN']), ('Wet', RAW['Wet']), ('Outdoors', number('Outdoors', 'F', [1]))], [('RoughWet', 1)])
    else:
        R['MP_EMISSIVE_COLOR' if kind == 'sky' else 'MP_BASE_COLOR'] = me('return')
        if 'Roughness' in have: R['MP_ROUGHNESS'] = me('Roughness')
    R.update({PLACES[o]: me(o) for o in have if o in PLACES})
    if 'Opacity' in have: R['MP_OPACITY_MASK' if kind in ('masked', 'soft', 'fall', 'cut') else 'MP_OPACITY'] = me('Opacity')
    if 'Cut' in have: R['MP_OPACITY_MASK'] = f"RayTracingQualitySwitch({me('Cut')}, Constant[r 1])"
    if kind == 'coat' and helper: R.update({'C++ ' + p: me(o) for o, p in (('Coat', 'ClearCoat'), ('CoatRoughness', 'ClearCoatRoughness')) if o in have})
    if 'CoatNormalWS' in have: more.append(f"ClearCoatNormalCustomOutput({me('CoatNormalWS')})")
    if kind == 'cloud': more += [shown(g, [k, '']) for k, n in enumerate(g['nodes']) if n['kind'] == 'VolumetricAdvancedMaterialOutput']; ok(len(more) == 1 and 'const_phase_g 0.6' in more[0], f'{name}: how the cloud scatters light {more}')
    if kind == 'water': more.append(f"SingleLayerWaterMaterialOutput(Multiply[const_b 0.01]({me('Scatter')}, -), Multiply[const_b 0.01]({me('Absorb')}, -), -, -)")
    if M.get('lift'):
        R['MP_WORLD_POSITION_OFFSET'] = f'{name} lift.return'; w = set(re.findall(r'[A-Za-z_]\w*', re.sub(r'//[^\n]*', '', M['lift']))); I = M['lift_inputs'] if 'lift_inputs' in M else [i for i in RAW if i in w]
        got = C.get(name + ' lift'); order = [i for i, _ in got['inputs']] if got else []; ok(sorted(order) == sorted(I + [p for p, _, _ in M['params'] if p in w] + [t for t, _, _ in M['textures'] if t in w]), f'{name}: inputs of the lift {order}')
        text(name + ' lift', M['lift'], [(i, RAW[i] if i in RAW else next((number(*p) for p in M['params'] if p[0] == i), None) or next(pic(k) % t for t, k, _ in M['textures'] if t == i)) for i in order], [])
        if M['nanite']: ok(v['max_world_position_offset_displacement'] == 100, f'{name}: limit for the lift')
    if 'PixelAngle' in C: text('PixelAngle', 'return 2.0*View.ViewSizeAndInvSize.z/View.ViewToClip[0][0];', [], [], 1)
    got = {k: shown(g, l) for k, l in g['roots'].items()}; ok(got == R, f'{name}: places {got} instead of {R}'); ends = [k for k, n in enumerate(g['nodes']) if n['kind'].endswith('Output')]; ok([shown(g, [k, '']) for k in ends] == more, f"{name}: {[shown(g, [k, '']) for k in ends]} instead of {more}")
    used, todo = set(), [l[0] for l in g['roots'].values()] + ends
    while todo: k = todo.pop(); todo += [l[0] for _, l in g['nodes'][k]['inputs'] if l and l[0] not in used]; used.add(k)
    ok(len(used) == len(g['nodes']), f"{name}: nodes that lead nowhere: {[n['kind'] for k, n in enumerate(g['nodes']) if k not in used]}"); ok(all(n['id'] is not None for n in g['nodes'] if n['kind'] == 'CollectionParameter'), f'{name}: a number of the weather was not found')


def check_instance(project, I, M):
    d = read(project, '/Game/World/Looks/' + I['name']); ok(d is not None, f"{I['name']} is missing")
    if d is None: return
    ok(d['parent'] == '/Game/World/Looks/' + I['master'], f"{I['name']}: parent {d['parent']}"); V = d['values']; known = {p for p, _, _ in M['params']} | {t for t, _, _ in M['textures']} | {'Outdoors'}; ok(set(V) <= known, f"{I['name']}: values {set(V) - known} that its parent does not know")
    for p, k, x in M['params'] + ([['Outdoors', 'F', [1.]]] if 'Outdoors' in I['params'] else []):
        want = [float(y) for y in I['params'].get(p, x)][:3]; got = V.get(p); got = [float(y) for y in x][:3] if got is None else [got] if k == 'F' else list(got.values())[:3]; ok(got == want, f"{I['name']}: {p} is {got}, not {want}")
    for t, k, _ in M['textures']: want = I['textures'].get(t, k); ok(V.get(t, '/Game/World/Pictures/T_' + re.sub('[^A-Za-z0-9_]', '_', k.replace('-', 'm'))) == '/Game/World/Pictures/T_' + re.sub('[^A-Za-z0-9_]', '_', want.replace('-', 'm')), f"{I['name']}: {t} is {V.get(t)}, not {want}")


def check_looks(project, J, P, helper):
    srgb = {p['id']: p['srgb'] for p in P}; by = {m['name']: m for m in J['masters']}
    for m in J['masters']: check_master(project, m, srgb, helper)
    for i in J['instances']: check_instance(project, i, by[i['master']])
    c = read(project, '/Game/World/Looks/MPC_Valley'); ok(c and [p['parameter_name'] for p in c['set']['scalar_parameters']] == ['Time', 'Wet', 'Wind', 'WindHeading', 'Snow', 'Dark'] and [p['parameter_name'] for p in c['set']['vector_parameters']] == VECTORS, 'MPC_Valley')


def check_pictures(project, P, size, once):
    for p in P:
        d = read(project, '/Game/World/Pictures/T_' + re.sub('[^A-Za-z0-9_]', '_', p['id'].replace('-', 'm'))); ok(d is not None, f"picture {p['id']} is missing")
        if d is None: continue
        v, V = d['set'], p.get('volume'); w = size(p); flat = any(x & (x - 1) for x in w); want = dict(srgb=p['srgb'], compression_settings='TC_BC7', mip_gen_settings='TMGS_NO_MIPMAPS' if flat else 'TMGS_FROM_TEXTURE_GROUP', virtual_texture_streaming=False, lod_group='TEXTUREGROUP_WORLD', **(dict(address_mode='TA_WRAP') if V else dict(address_x='TA_WRAP', address_y='TA_WRAP')))
        if p.get('exact'): want.update(compression_settings='TC_VECTOR_DISPLACEMENTMAP', mip_gen_settings='TMGS_NO_MIPMAPS', never_stream=True)
        ok({k: v.get(k) for k in want} == want and d['kind'] == ('VolumeTexture' if V else 'Texture2D') and d['size'] == list(w), f"picture {p['id']}: {({k: v.get(k) for k in want if v.get(k) != want[k]})} {d['kind']} {d['size']}")
        if V: ok(d['cuts'] == 1 and d['cut_from'].endswith('_atlas') and read(project, d['cut_from'])['set']['mip_gen_settings'] == 'TMGS_NO_MIPMAPS', f"picture {p['id']}: cut {d['cuts']} times from {d['cut_from']}")
        elif once: ok(d['built'] == 1, f"picture {p['id']}: compressed {d['built']} times")


# ------------------------------------------------------------------ names: does the engine know every word that the scripts use?
class Words(ast.NodeVisitor):
    """collects unreal.X.Y, also through short names like u = unreal or B = unreal.BlendMode"""
    def __init__(s): s.short, s.found, s.props = [{'unreal': 'unreal'}], {}, []
    def path(s, e):
        parts = []
        while isinstance(e, ast.Attribute): parts.append(e.attr); e = e.value
        return '.'.join([s.short[-1][e.id]] + parts[::-1]) if isinstance(e, ast.Name) and e.id in s.short[-1] else None
    def visit_Assign(s, n):
        s.visit(n.value)
        for t in n.targets:
            T, V = (t.elts, n.value.elts) if isinstance(t, ast.Tuple) and isinstance(n.value, ast.Tuple) else ([t], [n.value])
            for a, b in zip(T, V):
                for x in ast.walk(a):
                    if isinstance(x, ast.Name): s.short[-1].pop(x.id, None)
                if isinstance(a, ast.Name) and s.path(b): s.short[-1][a.id] = s.path(b)
    def inside(s, n):
        a = n.args; s.short.append({k: v for k, v in s.short[-1].items() if k not in {x.arg for x in a.args + a.kwonlyargs + [y for y in (a.vararg, a.kwarg) if y]}}); s.generic_visit(n); s.short.pop()
    visit_FunctionDef = visit_Lambda = inside
    def visit_Attribute(s, n):
        p = s.path(n)
        if p: s.found.setdefault(p, n.lineno)
        else: s.visit(n.value)
    def visit_Call(s, n):
        s.generic_visit(n); f = n.func.attr if isinstance(n.func, ast.Attribute) else getattr(n.func, 'id', '')
        if f in ('set_editor_property', 'get_editor_property') and n.args and isinstance(n.args[0], ast.Constant): s.props.append((None, n.args[0].value, f[0] == 's', n.lineno))
        if f in ('add', 'put', 'tell'): s.props += [(s.path(n.args[0]) if f == 'add' and n.args else None, k.arg, True, n.lineno) for k in n.keywords if k.arg]


def names(stub):
    total, classes, props = {}, set(), []
    for f in FILES:
        w = Words()
        with open(os.path.join(PY, f), encoding='utf-8') as r: w.visit(ast.parse(r.read(), feature_version=(3, 11)))
        for p, line in w.found.items():
            parts = p.split('.')[1:]; total.setdefault(p, f'{f}:{line}')
            if not parts: continue
            if parts[0] in OWN: continue
            ok(parts[0] in stub, f'{f}:{line}: {p} does not exist')
            if parts[0] in stub and parts[0] not in stub.functions: classes.add(parts[0]); ok(len(parts) < 2 or stub.has(parts[0], parts[1]) or parts[1].startswith('__'), f'{f}:{line}: {p} does not exist')
        props += [(f, *x) for x in w.props]
    can = {n: k for c in classes | {'MeshNaniteSettings', 'StaticMaterial', 'MaterialStatistics', 'Box'} for i in stub.line(c) for n, k in i.props.items()}
    for f, c, p, change, line in props:
        k = next((i.props[p] for i in stub.line(c.split('.')[1]) if p in i.props), None) if c else can.get(p); ok(k is not None, f"{f}:{line}: nothing{' in ' + c if c else ''} has a property {p}")
        if k and change and c: ok(k[1], f'{f}:{line}: {c}.{p} can only be read')
    M = sorted({stub.info(c).module for c in classes if stub.info(c).module}); here = [n for n in OWN if OWN[n]['there']]; print(f"   classes of the project in Source: {' '.join(here) or 'none'}" + (f"; not written yet: {' '.join(n for n in OWN if n not in here)}" if len(here) < len(OWN) else '')); print(f'   {len(total)} names, {len({p for _, _, p, _, _ in props})} properties, {len(classes)} classes from the modules {" ".join(M)}')
    if LOUD: print('   ' + '\n   '.join(sorted(total)))


# ------------------------------------------------------------------ small: a made up project and everything that can go wrong with it
class Shop(http.server.BaseHTTPRequestHandler):
    """gives the pictures, but not always at the first try"""
    things, asked, agents = {}, {}, set()
    def log_message(s, *a): pass
    def do_GET(s):
        s.path = s.path.split('?')[0]; how, b = s.things.get(s.path, ('gone', b'')); n = s.asked[s.path] = s.asked.get(s.path, 0) + 1; s.agents.add(s.headers['User-Agent'])
        if how == 'gone' or how == 'busy' and n < 3: s.send_error(404 if how == 'gone' else 503); return
        s.send_response(200); s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b[:len(b) // 2] if how == 'cut' and n == 1 else b + b'x' if how == 'wrong' else b)


STD = [['Metallic', 1], ['Roughness', 1], ['Specular', 1], ['NormalWS', 3]]
def parent(name, kind, inputs='', params=(), textures=(), outputs=STD, lift='', two_sided=False, nanite=None, **more):
    return dict(name=name, kind=kind, two_sided=two_sided, nanite=kind not in ('glass', 'water', 'fall', 'spray', 'soft') if nanite is None else nanite, inputs=inputs.split(), params=list(params), textures=list(textures), outputs=list(outputs), code=f'// {name}\nreturn float3(0,0,0);', lift=lift, **more)


def small_lists(port):
    A, B, C, D = png(64, 64), jpg(128, 64), png(32, 32, (1, 2, 3, 255)), png(16, 16, (9, 9, 9, 255)); Shop.things = {'/a/rock-1.png': ('good', A), '/a/rock_disp.jpg': ('busy', B), '/a/half.png': ('cut', C), '/a/last.png': ('good', D)}; far = lambda i, srgb, f, b, sum_=None: dict(id=i, srgb=srgb, **{'from': 'polyhaven'}, asset='x', map='y', size='4k', format=f, url=f'http://127.0.0.1:{port}/a/{i}.{f}', md5=sum_ or md5(b))
    P = [far('rock-1', True, 'png', A, md5(A).upper()), far('rock_disp', False, 'jpg', B), far('half', True, 'png', C), far('last', False, 'png', D), {'id': 'own_map', 'srgb': True, 'from': 'own', 'file': 'own_map.png'}, {'id': 'odd', 'srgb': False, 'from': 'own', 'file': 'odd.png'}, {'id': 'wave', 'srgb': False, 'from': 'own', 'file': 'wave.png', 'volume': [16, 16, 8], 'order': '4 beside each other'}]
    L = 'return float3(0,0,sin(Time+WP.x)*p1_Sway*Wind); // UV3 is not in it'; far_in = 'WP WR LP WN LN TW BW MX MY MZ OP Side PixelAngle UV0 UV1 UV2 UV3 Time'; T = [['T0', 'rock-1', 'color'], ['T1', 'rock_disp', 'linear']]
    M = [parent('M_stone', 'opaque', far_in, [['p1_Scale', 'F', [.5]], ['p2_Color', 'C', [.1, .2, .3]], ['p3_Dir', 'V', [1, 2, 3]], ['Tint', 'C', [1, 1, 1]]], T, STD + [['Emissive', 3]]), parent('M_bare', 'opaque', outputs=[]), parent('M_varnish', 'coat', 'WP', two_sided=True, outputs=STD + [['Coat', 1], ['CoatRoughness', 1], ['CoatNormalWS', 3]]),
         parent('M_leaf', 'masked', 'UV0', textures=[['T0', 'half', 'color']], outputs=STD + [['Opacity', 1], ['Through', 3]]), parent('M_net', 'masked', 'LP', outputs=STD + [['Opacity', 1]]), parent('M_grass', 'foliage', 'UV0 WP Time', [['p1_Sway', 'F', [2]]], outputs=STD + [['Through', 3]], lift=L), parent('M_pane', 'glass', 'WN', outputs=STD + [['Opacity', 1]]),
         parent('M_river', 'water', 'WP WR Time ' + ' '.join(f'Wave{k}' for k in range(8)), textures=[['T_foam', 'last', 'linear'], ['V_wave', 'wave', 'volume']], outputs=STD[1:] + [['Opacity', 1], ['Scatter', 3], ['Absorb', 3]], lift='return T_foam.SampleLevel(SS,WP.xy,0).rgb*Wave0.x;', lift_inputs=['WP', 'Wave0'], lift_textures=['T_foam']),
         parent('M_veil', 'fall', 'UV0 Time', textures=[['T_fall', 'odd', 'linear']], outputs=STD[1:] + [['Opacity', 1], ['Through', 3]]), parent('M_mist', 'spray', 'WR OP UV0 Time Near CR CU MXs', outputs=[['Opacity', 1]], lift='return OP+CR*UV0.x+CU*UV0.y+MXs-WP;', lift_inputs=['WP', 'MXs', 'OP', 'UV0', 'CR', 'CU'], lift_textures=[])]
    i = lambda name, master, params=None, textures=None: dict(name=name, master=master, params=params or {}, textures=textures or {})
    I = [i('MI_via__stone', 'M_stone', dict(p1_Scale=[.7], p3_Dir=[1, 2, 3]), dict(T0='own_map')), i('MI_via__stone_dark', 'M_stone', dict(p2_Color=[0, 0, .1]), dict(T1='last')), i('MI_houses__paint__aabbcc', 'M_stone', dict(Tint=[.4, .5, .6], Outdoors=[0])), i('MI_via__bare', 'M_bare'), i('MI_loco__varnish', 'M_varnish'), i('MI_trees__leaf', 'M_leaf'), i('MI_village__net', 'M_net'),
         i('MI_plants__grass', 'M_grass', dict(p1_Sway=[3])), i('MI_houses__pane', 'M_pane'), i('MI_water_game__river', 'M_river'), i('MI_water_game__veil', 'M_veil'), i('MI_water_game__mist', 'M_mist')]
    return dict(masters=M, instances=I), P


ANNA = [('TX_skin', .82, 0, ('skin', png(64, 64, (200, 150, 120, 255))), False, [(0, 0, 0), (.1, 0, .02), (0, .3, .01), (-.2, 1.71234, -.33)], [(0, 0, 1), (.6, 0, .8), (0, -.6, -.8), (-1, 0, 0)], [(0, 0), (1, .25), (.5, .75), (.125, 1)], [(1, 1, 1, 1)] * 4, [2, 0, 1, 3, 2, 1, 3, 1, 0], 'H'),
        ('GL_hair_06', .6, 0, None, False, [(0, 1.8, 0), (.05, 1.85, .1), (-.05, 1.9, .05)], [(0, 1, 0), (0, .8, .6), (0, .8, -.6)], [(0, 0)] * 3, [(.1, .05, .02, 1), (.4, .2, .1, 1), (0, 0, 0, 1)], [0, 1, 2], 'I'), ('TX_eye', .06, 0, ('eye', png(32, 32)), True, [(.01, 1.7, .1), (.02, 1.7, .1), (.02, 1.71, .1)], [(0, 0, 1)] * 3, [(0, 0), (1, 0), (1, 1)], None, [0, 1, 2], 'H')]
BOB = [('TX_skin', .82, 0, ('skin', png(64, 64, (90, 60, 40, 255))), False, *ANNA[0][5:]), ('GL_metal_04', .3, .85, None, False, *ANNA[1][5:])]


def small_project(top, port):
    g = os.path.join(top, 'glacier-line', 'game'); s = types.SimpleNamespace(game=g, project=os.path.join(g, 'unreal')); s.J, s.P = small_lists(port); os.makedirs(s.project); f = lambda *p: os.path.join(g, *p)
    write(f('data', 'rail.line'), 'x'); write(f('data', 'world.bin'), world(['land/3_-2', 'loco', 'house_a'])); write(f('data', '.hidden'), 'x'); write(f('story', 'story.txt'), 'once upon a time'); os.makedirs(f('data', 'folder'))
    s.S = dict(sounds=[dict(name='rail_roll', file='rail_roll.wav', loop=True, gain=.8, about='x'), dict(name='horn-1', file='horn.wav', loop=False, gain=1, about='x')]); write(f('sounds', 'sounds.json'), s.S); write(f('sounds', 'rail_roll.wav'), wav(.1)); write(f('sounds', 'horn.wav'), wav(.2))
    write(f('looks', 'materials.json'), s.J); write(f('looks', 'pictures.json'), dict(pictures=s.P)); write(f('looks', 'own_map.png'), png(32, 32)); write(f('looks', 'odd.png'), png(48, 64)); write(f('looks', 'wave.png'), png(64, 32))
    s.models = {'land/3_-2': ('via', ['stone', 'bare']), 'loco': ('loco', ['varnish']), 'loco_glass': ('houses', ['pane']), 'house_a': ('houses', ['paint#aabbcc', 'pane']), 'river/0_0': ('water_game', ['river', 'veil', 'mist'])}
    for n, (lib, slots) in s.models.items(): write(f('models', *n.split('/')) + '.glm', glm(n, lib, slots))
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w') as z: z.writestr('models/anna.glb', glb(ANNA)); z.writestr('models/bob.glb', glb(BOB)); z.writestr('README.txt', 'x')
    s.zip = os.path.join(top, 'glacier-line', 'unreal', 'people.zip'); write(s.zip, b.getvalue()); s.file = f; return s


def check_person(b, name, parts):
    """the model file of a person against the GLB it was made from: the same corners in the same order, turned by half a turn (x, y up, z ahead -> -x, z, y)"""
    H, F, P, D, C = unpack(b); ok(H['parts'] == [[f'{name}_{q[0]}', sum(len(x[9]) for x in parts[:k]) // 3, len(q[9]) // 3] for k, q in enumerate(parts)] and H['lib'] == 'people' and H['name'] == 'people/' + name and H['kind'] == 'solid' and H['nv'] == sum(len(set(q[9])) for q in parts), f"{name}: head {H['parts']}")
    far = lambda a, b: max(abs(x - y) for x, y in zip(a, b)); k = 0; w = [0, 0, 0, 0]
    for q in parts:
        for c in q[9]:
            p, n, uv, col = q[5][c], q[6][c], q[7][c], q[8][c] if q[8] else (1, 1, 1); j = F[k]; k += 1; w = [max(a, b) for a, b in zip(w, (far(P[j], (-p[0], p[2], p[1])), far(D[j], (-n[0], n[2], n[1])), far(C[j][:2], (uv[0], 1 - uv[1])), far(C[j][2:], col)))]
    ok(k == len(F) and w[0] < 6e-5 and w[1] < 2e-3 and w[2] < 7e-5 and w[3] < 6e-4, f'{name}: largest differences of place, direction, picture, colour {w}')


def small(stub):
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Shop); threading.Thread(target=server.serve_forever, daemon=True).start(); port = server.server_address[1]; slept = []; real_sleep = time.sleep; time.sleep = slept.append; os.environ['no_proxy'] = '127.0.0.1'
    top = tempfile.mkdtemp(prefix='gl_dry_'); n = [0]

    def fresh(): n[0] += 1; Shop.asked.clear(); Shop.agents.clear(); return small_project(os.path.join(top, str(n[0])), port)
    def said(e, t): return any(t in l for l in e.lines)
    def quiet(e, what): E = {k: x for k, x in steps(e, 'errors').items() if x}; ok(not E and not e.down, f'{what}: errors {E} {e.down}')
    def title(t): print(' -', t)
    ready = 'LogPython: GLACIER LINE READY'; size = lambda p: {'rock-1': (64, 64), 'rock_disp': (128, 64), 'half': (32, 32), 'last': (16, 16), 'own_map': (32, 32), 'odd': (48, 64), 'wave': (16, 16, 8)}[p['id']]; asset = lambda x: '/Game/World/' + x
    try:
        title('a new project, the old importers of the engine, a helper for the clear coat'); s = fresh(); e = start(stub, s.project, old_importer=True); quiet(e, 'new'); ok(e.last == ready, f'the last line is {e.last}')
        ok(sorted(os.listdir(os.path.join(s.project, 'Content', 'Data'))) == ['rail.line', 'sounds.json', 'story.txt', 'version.txt', 'world.bin'], 'files in Content/Data'); check_looks(s.project, s.J, s.P, True); check_pictures(s.project, s.P + [dict(id='missing_colour', srgb=True), dict(id='missing_numbers', srgb=False)], lambda p: (64, 64) if 'missing' in p['id'] else size(p), True)
        ok(Shop.agents == {'glacier-line-setup'} and Shop.asked == {'/a/rock-1.png': 1, '/a/rock_disp.jpg': 3, '/a/half.png': 2, '/a/last.png': 1} and sorted(slept) == [3, 3, 12], f'fetching: {Shop.agents} {Shop.asked} {slept}'); ok(said(e, 'picture odd got no smaller copies') and not said(e, 'picture wave got'), 'note about sides that are no powers of two')
        ok(steps(e, 'made') == dict(data=5, pictures=9, looks=22, models=5, people=2, sounds=2, level=1, check=0), f"made {steps(e, 'made')}"); told = {m['name']: read(s.project, asset('Looks/' + m['name']))['told_'] for m in s.J['masters']}; ok(max(told.values()) <= 14, f'how often a material was compiled: {told}')
        for m, (lib, slots) in s.models.items(): a = {'land/3_-2': 'land/SM_land_3_m2', 'loco': 'one/SM_loco', 'loco_glass': 'one/SM_loco_glass', 'house_a': 'one/SM_house_a', 'river/0_0': 'river/SM_river_0_0'}[m]; d = read(s.project, asset('Models/' + a)); ok(d and None not in d['more']['looks'] and len(d['more']['looks']) == len(slots), f'model {m}: {d and d["more"]}')
        for who, parts in (('anna', ANNA), ('bob', BOB)): check_person(e.shapes['people/' + who], who, parts); d = read(s.project, asset(f'Models/people/SM_people_{who}')); ok(d and d['more']['looks'] == [asset(f'Looks/MI_people__{who}_{q[0]}') for q in parts], f'person {who}')
        look = lambda n: read(s.project, asset('Looks/MI_people__' + n)); skin, hair, eye, tin = look('anna_TX_skin'), look('anna_GL_hair_06'), look('anna_TX_eye'), look('bob_GL_metal_04'); key = lambda q: f'T_people_{q[3][0]}_{md5(q[3][1])[:6]}'
        ok([x['parent'].rsplit('/', 1)[1] for x in (skin, hair, eye, tin)] == ['M_people_skin', 'M_people_plain', 'M_people_cut', 'M_people_plain'], 'parents of the people'); ok(skin['values'] == dict(Rough=.82, T0=asset('Pictures/' + key(ANNA[0]))) and hair['values'] == dict(Rough=.6, Shine=.3, Outdoors=0.) and tin['values'] == dict(Rough=.3, Metal=.85, Outdoors=0.) and eye['values']['Rough'] == .06, f"values of the people {skin['values']} {hair['values']} {tin['values']}")
        ok(look('bob_TX_skin')['values']['T0'] == asset('Pictures/' + key(BOB[0])) != skin['values']['T0'], 'two people with pictures of the same name'); import_people = sys.modules['gl_people'].PARENTS
        for m in import_people: check_master(s.project, m, {}, True)
        a, b = read(s.project, asset('Sounds/S_rail_roll')), read(s.project, asset('Sounds/S_hornm1')); ok(a and b and a['set']['looping'] is True and b['set']['looping'] is False and abs(b['more']['seconds'] - .2) < 1e-6, 'sounds'); L = read(s.project, '/Game/Maps/Valley', '.umap'); ok(L == [['PlayerStart', 'Start', [0, 0, 200]], ['GlSky', 'Sky', [0, 0, 0]], ['GlWorld', 'World', [0, 0, 0]]], f'map {L}')
        ok(e.report['ready'] is True and e.report['missing'] == {} and e.report['counted']['pictures'] == [7, 7] and e.report['counted']['materials'] == [23, 23], f"report {e.report.get('counted')}"); ok(os.listdir(os.path.join(s.project, 'Saved', 'Sounds')) == [] and not [f for f in os.listdir(os.path.join(s.project, 'Saved', 'People')) if f.endswith('.glm')], 'left over files')

        title('once more, without a word: nothing is made'); e = start(stub, s.project, '', old_importer=True); quiet(e, 'again'); ok(set(steps(e, 'made').values()) == {0} and e.last == ready, f"made {steps(e, 'made')} {e.last}"); did = {c for c, _ in e.calls}; ok(not did & {'AssetTools.import_asset_tasks', 'AssetTools.create_asset', 'EditorAssetSubsystem.save_loaded_asset', 'GlImport.import_models', 'MaterialEditingLibrary.get_statistics', 'LevelEditorSubsystem.load_level'}, f'calls {did}'); ok(Shop.asked['/a/rock-1.png'] == 1, 'fetched again')

        title('something changed: only that is made again'); s.J['masters'][0]['code'] += ' '; s.J['instances'][7]['params'] = dict(p1_Sway=[4]); D = png(16, 16, (7, 7, 7, 255)); Shop.things['/a/last.png'] = ('good', D); s.P[3]['md5'] = md5(D); s.S['sounds'][1]['loop'] = True; write(s.file('looks', 'materials.json'), s.J); write(s.file('looks', 'pictures.json'), dict(pictures=s.P)); write(s.file('sounds', 'sounds.json'), s.S); write(s.file('story', 'c1.talk'), 'hello')
        write(s.file('models', 'loco.glm'), glm('loco', 'loco', ['varnish'], nt=6)); e = start(stub, s.project, old_importer=True); quiet(e, 'changed'); ok(steps(e, 'made') == dict(data=3, pictures=1, looks=2, models=1, people=0, sounds=1, level=0, check=0) and e.last == ready, f"made {steps(e, 'made')}"); check_looks(s.project, s.J, s.P, True); ok(read(s.project, asset('Sounds/S_hornm1'))['set']['looping'] is True, 'sound loops now')

        title('the new importers (own names, compress at once), input names without gaps, no helper for the coat, the first way to make a map fails'); s = fresh(); e = start(stub, s.project, other_names='_1', names_without_gaps=True, no_coat_helper=True, late_modules=True, fails=['new_level']); quiet(e, 'other'); ok(e.last == ready, e.last); check_looks(s.project, s.J, s.P, False); check_pictures(s.project, s.P, size, False); ok(said(e, 'inputs of the clear coat could not be connected'), 'note about the coat')

        title('everything that can be broken is broken, then repaired'); s = fresh(); good = json.dumps(s.J); P = json.dumps(s.P); s.J['masters'][3]['code'] = BROKEN; s.J['masters'][4]['kind'] = 'jelly'; s.J['masters'][5]['inputs'].append('XX'); s.J['instances'][0]['params']['p9_No'] = [1]; s.J['instances'][1]['textures']['T9'] = 'last'; s.J['instances'][3]['master'] = 'M_nobody'; write(s.file('looks', 'materials.json'), s.J)
        s.P[0]['md5'] = '0' * 32; s.P[2]['url'] += '.gone'; s.P[4]['file'] = 'no.png'; s.P[6]['volume'] = [16, 16, 7]; s.P.append(dict(s.P[5], id='o.dd')); s.P.append(dict(s.P[5], id='o_dd')); write(s.file('looks', 'pictures.json'), dict(pictures=s.P)); os.remove(s.file('sounds', 'horn.wav')); write(s.file('models', 'loco.glm'), 'version https://git-lfs.github.com/spec/v1'); write(s.file('data', 'world.bin'), world(['land/3_-2', 'nowhere']))
        write(s.file('story', 'rail.line'), 'twice'); e = start(stub, s.project, bad_models=['house_a'], cannot_import=['T_rock_disp']); E = steps(e, 'errors'); ok(e.down is None and e.last.startswith('LogPython: GLACIER LINE NOT READY: '), e.last)
        want = dict(data=['rail.line exists in data and in story'], pictures=['two pictures want the same name', 'rock-1 could not be fetched: what arrived has the wrong md5', 'half could not be fetched: the server has no such picture (404)', 'own_map: the file no.png is missing', 'wave: the atlas has 64 x 32 points', 'rock_disp: T_rock_disp.jpg could not be imported'],
                    looks=['look M_net: nobody knows the kind jelly', 'look M_grass: nobody knows the raw input XX', 'M_leaf does not compile. error X3004: undeclared', 'look MI_via__bare: its parent M_nobody is not in the list', 'look MI_village__net: its parent M_net is missing', 'look MI_plants__grass: its parent M_grass is missing'], models=['model loco: loco.glm is no model file', 'model house_a could not be made'], people=[], sounds=['sound horn-1: the file horn.wav is missing'], level=[], check=[])
        for k, w in want.items(): ok(len(E[k]) == len(w) and all(any(x in y for y in E[k]) for x in w), f'errors of {k}: {E[k]}')
        ok(said(e, 'MI_via__stone: its parent M_stone has no parameter p9_No') and said(e, 'has no picture T9') and said(e, 'picture half is missing: grey takes its place'), 'notes about looks'); m = e.report['missing']
        ok(m == {'pictures': ['half', 'own_map', 'rock-1', 'rock_disp', 'wave'], 'materials': ['MI_plants__grass', 'MI_via__bare', 'MI_village__net', 'M_grass', 'M_net'], 'materials without an error in their text': ['M_leaf'], 'models': ['house_a', 'loco'], 'materials that the models ask for': ['MI_via__bare'], 'models of the valley': ['nowhere'], 'sounds': ['horn-1']}, f'missing {m}')
        g = read(s.project, asset('Looks/M_leaf'))['graph']; ok('T_missing_colour' in str(g), 'grey instead of the missing picture'); g = read(s.project, asset('Looks/M_river'))['graph']; ok('DefaultVolumeTexture' in str(g), 'a volume of the engine instead of the missing one')
        s.J, s.P = json.loads(good), json.loads(P); write(s.file('looks', 'materials.json'), s.J); write(s.file('looks', 'pictures.json'), dict(pictures=s.P)); write(s.file('sounds', 'horn.wav'), wav(.2)); write(s.file('models', 'loco.glm'), glm('loco', 'loco', ['varnish'])); write(s.file('data', 'world.bin'), world(['loco'])); os.remove(s.file('story', 'rail.line')); e = start(stub, s.project); quiet(e, 'repaired'); ok(e.last == ready, e.last); check_looks(s.project, s.J, s.P, True); check_pictures(s.project, s.P, size, False)
        ok(all(None not in read(s.project, asset('Models/' + a))['more']['looks'] for a in ('land/SM_land_3_m2', 'one/SM_loco', 'one/SM_house_a')), 'models that were made before their materials are made again')

        title('no C++ part, no lists, no people'); s = fresh(); shutil.rmtree(s.file('looks')); os.remove(s.zip); e = start(stub, s.project, no_cpp=True); ok('Better stop here and build it first' in e.lines[2] + e.lines[3] + e.lines[4], f'{e.lines[:5]}'); ok(e.down is None and 'NOT READY' in e.last and set(e.report['missing']) >= {'parts in C++', 'pictures', 'materials', 'models', 'people', 'map'}, f"{e.last} {steps(e, 'errors')}"); ok(any('Build it first' in x for x in steps(e, 'errors')['models']), 'advice to build'); shutil.rmtree(s.file('models')); os.remove(s.file('data', 'world.bin')); e = start(stub, s.project, 'models check'); ok('NOT READY' in e.last and 'the folder models is empty' in str(steps(e, 'errors')['models']), e.last)

        title('a start without graphics, then one with'); s = fresh(); s.J['masters'][3]['code'] = BROKEN; write(s.file('looks', 'materials.json'), s.J); e = start(stub, s.project, no_graphics=True); quiet(e, 'no graphics'); ok(e.last == ready and said(e, 'were not compiled in this start'), e.last); e = start(stub, s.project, silent=['M_net']); ok('1 of 10 materials without an error' in e.last and any('M_leaf does not compile' in x for x in steps(e, 'errors')['looks']) and said(e, 'M_net shows no instructions'), f"{e.last} {steps(e, 'errors')['looks']}"); ok(steps(e, 'made')['looks'] == 0, 'nothing is made only to look at it')

        title('the engine goes down: with a model, with the map; what ended it twice is left out until "models again"'); s = fresh(); e = start(stub, s.project, kills=['house_a']); ok(e.down == 'the engine went down with house_a', e.down); e = start(stub, s.project, kills=['house_a']); ok(e.down is not None, 'the second time'); e = start(stub, s.project, kills=['house_a', 'new_level']); ok(e.down == 'new_level' and any('house_a ended the whole program twice' in x for x in steps(e, 'errors')['models']) and steps(e, 'made')['models'] >= 1, f'{e.down} {e.report}')
        e = start(stub, s.project, kills=['house_a', 'new_level']); ok(e.down is None and '1 of 5 models,' in e.last + ',' and said(e, 'new_level gave no map: new_level ended the whole program last time'), e.last); e = start(stub, s.project, 'models again check'); ok(e.last == ready and steps(e, 'made')['models'] == 5, f"{e.last} {steps(e, 'made')}")

        title('what ended the program twice gets a new chance when its file or the C++ part has changed: a picture, a sound, a model'); K = dict(T_half=('picture half', '1 of 7 pictures'), S_rail_roll=('sound rail_roll', '1 of 2 sounds'), house_a=('model house_a', '1 of 5 models'))
        for k, (what, gone) in K.items():
            s = fresh(); e = [start(stub, s.project, kills=[k]) for _ in range(3)]; ok([x.down for x in e] == [f'the engine went down with {k}'] * 2 + [None] and [x for p in steps(e[2], 'errors').values() for x in p][0].startswith(what + ' ended the whole program twice') and gone in e[2].last, f"{k}: {[x.down for x in e]} {e[2].last} {steps(e[2], 'errors')}")
            if k == 'house_a': write(s.file('models', 'house_a.glm'), glm('house_a', 'village', ['net'], nt=6))
            else: f = os.path.join(s.project, 'Binaries', 'Win64', 'UnrealEditor-GlacierLineEditor.dll'); write(f, 'x'); os.utime(f, (4e9 + len(k), 4e9 + len(k)))
            e = start(stub, s.project); quiet(e, f'{k}: a new chance'); ok(e.last == ready, f'{k}: {e.last}'); check_pictures(s.project, s.P, size, False); check_looks(s.project, s.J, s.P, True)

        title('the work on the map ends the program without a window; the open editor can do it'); s = fresh(); told = lambda e, t: any(t in x and 'Open the project in the editor' in x for x in steps(e, 'errors')['level'])
        e = [start(stub, s.project, 'level check', kills=['new_level', 'new_blank_map']) for _ in range(3)]; ok([x.down for x in e] == ['new_level', 'new_blank_map', None] and told(e[2], 'the map could not be made') and e[2].report['missing']['map'] == ['Valley'], f"{[x.down for x in e]} {steps(e[2], 'errors')}"); e = start(stub, s.project, 'level check', window=True); quiet(e, 'the map in the open editor'); ok('map' not in e.report['missing'], e.last); s = fresh()
        for k, why in dict(GlWorld='actor GlWorld: GlWorld ended the whole program last time', load_level='load_level ended the whole program last time').items(): e = [start(stub, s.project, 'level check', kills=[k]) for _ in range(2)]; ok([x.down for x in e] == [k, None] and told(e[1], why) and e[1].report['missing']['map'] == ['Valley'], f"{k}: {[x.down for x in e]} {steps(e[1], 'errors')}")
        e = start(stub, s.project, 'level check', window=True); quiet(e, 'the actors in the open editor'); ok('map' not in e.report['missing'] and sorted(x[0] for x in read(s.project, '/Game/Maps/Valley', '.umap')) == ['GlSky', 'GlWorld', 'PlayerStart'], f"{e.last} {read(s.project, '/Game/Maps/Valley', '.umap')}")

        title('people through the importer of the engine'); s = fresh(); e = start(stub, s.project, bad_models=['people/anna', 'people/bob']); quiet(e, 'second way'); ok(e.last == ready, e.last); d = read(s.project, asset('Models/people/SM_people_anna')); ok(d['more']['nanite'] and [x['material_interface'] for x in d['set']['static_materials']] == [asset('Looks/MI_people__anna_' + q[0]) for q in ANNA] and abs(d['more']['hi'][2] - 190) < .01 and abs(d['more']['lo'][1] + 10) < .01, f"{d['more']} {d['set']}")
        s = fresh(); e = start(stub, s.project, bad_models=['people/anna', 'people/bob'], turned_scene=True); ok('2 of 2 people' in e.last and any('turned or scaled' in x for x in steps(e, 'errors')['people']), f"{e.last} {steps(e, 'errors')['people']}")

        title('the open editor: a bar, Cancel, then on'); s = fresh(); e = start(stub, s.project, window=True, cancel_at=30); ok('NOT READY: stopped by hand' in e.last and e.bars, e.last); e = start(stub, s.project, window=True); quiet(e, 'window'); ok(e.last == ready, e.last)

        title('the memory is full'); s = fresh(); load = [95]; import ctypes
        def tell_memory(b): struct.pack_into('<I', b, 4, load[0]); ok(struct.unpack_from('<I', b, 0)[0] == 64, 'size of the memory question'); return 1
        ctypes.windll = types.SimpleNamespace(kernel32=types.SimpleNamespace(GlobalMemoryStatusEx=tell_memory))
        try:
            k = 0
            while k < 40:
                e = start(stub, s.project); k += 1
                if e.last == ready: break
                ok('NOT READY: the memory of the computer is full. Close other programs. Start the same command again' in e.last and e.unloaded, e.last)
            ok(e.last == ready and 2 < k < 40, f'{k} starts'); load[0] = 88; s = fresh(); e = start(stub, s.project); ok(e.last == ready and e.unloaded, e.last)
        finally: del ctypes.windll

        title('single steps, wrong words, a file that cannot be written'); s = fresh(); e = start(stub, s.project, 'sounds,data'); quiet(e, 'two steps'); ok(set(e.report['steps']) == {'data', 'sounds'} and 'ready' not in e.report, 'two steps'); e = start(stub, s.project, 'soundz'); ok(said(e, 'there is no step soundz'), e.last); e = start(stub, s.project, cannot_save='/Game/World/Looks/M_bare'); ok(any('M_bare could not be saved' in x for x in steps(e, 'errors')['looks']) and 'NOT READY' in e.last, e.last)
        title('strange lists: a name twice, plain numbers, places that do not exist, many notes, a volume that is no png'); s = fresh(); s.J['masters'] += [parent('M_bare', 'opaque'), parent('M_twins', 'opaque', 'WP', [['wp', 'F', [1]]])]; s.J['masters'][6]['outputs'] += [['CoatRoughness', 1]]; s.J['instances'][0]['params'] = dict(p1_Scale=.9, p2_Color=[.1, .2, .3, .4]); s.J['instances'] += [dict(name=f'MI_via__x{k}', master='M_stone', params={f'q{k}': [1]}) for k in range(45)]; write(s.file('looks', 'materials.json'), s.J)
        q = s.P[1]; q['url'] += '?x=1'; [q.pop(k) for k in ('format', 'from', 'md5')]; os.rename(s.file('looks', 'wave.png'), s.file('looks', 'wave.jpg')); write(s.file('looks', 'wave.jpg'), jpg(64, 32)); s.P[6]['file'] = 'wave.jpg'; write(s.file('looks', 'pictures.json'), dict(pictures=s.P)); e = start(stub, s.project); E = {k: x for k, x in steps(e, 'errors').items() if x}
        ok(E == dict(pictures=['picture wave: a volume picture has to be a png'], looks=['the name M_bare is used by two looks', 'look M_twins: the text M_twins has the same name twice among its inputs and outputs: wp']) and e.last.endswith('NOT READY: 1 of 7 pictures, 1 of 69 materials'), f'{E} {e.last}'); ok(len(steps(e, 'notes')['looks']) == 47 and said(e, 'more in') and said(e, 'M_pane: a material of the kind glass has no place for CoatRoughness'), 'notes'); d = read(s.project, asset('Looks/MI_via__stone'))['values']; ok(d['p1_Scale'] == .9 and list(d['p2_Color'].values()) == [.1, .2, .3, .4], f'plain numbers {d}')

        title('the engine says no to nodes, connections, assets, actors and the map'); s = fresh(); e = start(stub, s.project, refuses=['SceneDepth', 'MP_SUBSURFACE_COLOR'], no_node=['TwoSidedSign'], cannot_create=['M_pane'], fails=['GlWorld']); E = steps(e, 'errors'); ok(e.down is None and E['level'] == ['actor GlWorld: it could not be put into the map'], f"{E['level']}")
        for m, why in dict(M_stone='the node MaterialExpressionTwoSidedSign could not be made', M_mist="MaterialExpressionSceneDepth '' could not be connected with A of MaterialExpressionSubtract", M_leaf="'Through' could not be connected with", M_grass="'Through' could not be connected with", M_veil="'Through' could not be connected with", M_pane='/Game/World/Looks/M_pane could not be made').items(): ok(any(x.startswith(f'look {m}: {why}') for x in E['looks']), f'{m}: {why}')
        ok(len(E['looks']) == 6 + 8 and 'NOT READY: 14 of 23 materials' in e.last and '1 of 1 map' in e.last, f"{len(E['looks'])} {e.last}"); e = start(stub, s.project, 'level check', fails=['load_level']); ok(any('could not be opened' in x for x in steps(e, 'errors')['level']), 'map that does not open'); e = start(stub, s.project, 'level check', fails=['save_level']); ok(any('could not be saved' in x for x in steps(e, 'errors')['level']), 'map that cannot be saved')
        e = start(stub, s.project); quiet(e, 'the engine says yes again'); ok(e.last == ready, e.last); check_looks(s.project, s.J, s.P, True); ok(sorted(x[0] for x in read(s.project, '/Game/Maps/Valley', '.umap')) == ['GlSky', 'GlWorld', 'PlayerStart'], 'every actor once'); s = fresh(); e = start(stub, s.project, 'level', fails=['new_level', 'new_blank_map']); ok(any('Open the project in the editor' in x for x in steps(e, 'errors')['level']), 'no way to make a map')

        title('a look that ends the program'); s = fresh(); e = [start(stub, s.project, kills=['M_veil']) for _ in range(3)]; ok([x.down is None for x in e] == [False, False, True] and any('look M_veil ended the whole program twice' in x for x in steps(e[2], 'errors')['looks']) and '2 of 23 materials' in e[2].last, e[2].last); e = start(stub, s.project, 'looks again'); quiet(e, 'looks again'); e = start(stub, s.project); ok(e.last == ready, e.last)

        title('people: the importer of the engine ends the program, gives too much, too little, then does it over old ones'); s = fresh(); bad = dict(bad_models=['people/anna', 'people/bob']); e = start(stub, s.project, kills=['SM_people_anna'], **bad); ok(e.down == 'the engine went down with SM_people_anna', e.down); e = start(stub, s.project, kills=['SM_people_anna'], **bad); ok(e.down is None and any('ended the whole program with person anna' in x for x in steps(e, 'errors')['people']) and e.last.endswith('NOT READY: 1 of 2 people'), e.last)
        for word, what in dict(splits='made 2 meshes of', loses='materials, ').items(): e = start(stub, s.project, 'people again', **{word: True}, **bad); ok(sum(what in x for x in steps(e, 'errors')['people']) == 2, f"{word}: {steps(e, 'errors')['people']}")
        for _ in range(2): e = start(stub, s.project, 'people again check', **bad); quiet(e, 'second way again'); ok(e.last == ready, e.last)
        e = start(stub, s.project, 'people again check'); ok(e.last == ready and e.meshes == 2, f'{e.last} {e.meshes}')
        with zipfile.ZipFile(s.zip, 'a') as z: a, b = bytearray(glb(ANNA)), glb(ANNA); z.writestr('models/cat.glb', 'xx'); z.writestr('models/dog.glb', b.replace(b'"nodes": [{"mesh": 0', b'"nodes": [{"scale":0')); z.writestr('models/cow.glb', b.replace(b'"byteOffset": 0,', b'"byteStride":16,'))
        e = start(stub, s.project); E = steps(e, 'errors')['people']; ok([x.split(': ', 1)[1] for x in E] == ['cat is no GLB file', 'cow: numbers with gaps between them', 'dog is not made of one mesh in its own place'] and e.last.endswith('NOT READY: 3 of 5 people'), f'{E} {e.last}')

        title('empty folders, a wrong list of the world, an old file in Content/Data'); s = fresh(); write(s.file('data', 'world.bin'), lzma.compress(b'xxxx')); [os.remove(s.file(*f)) for f in (('data', 'rail.line'), ('story', 'story.txt'))]; write(os.path.join(s.project, 'Content', 'Data', 'old.txt'), 'x'); b = io.BytesIO(); zipfile.ZipFile(b, 'w').close(); write(s.zip, b.getvalue()); e = start(stub, s.project)
        ok(said(e, 'nobody needs any more: old.txt') and 'data/world.bin is no list of the world' in str(e.report['missing']) and e.report['missing']['people'] == ['anybody'], e.last); [os.remove(s.file(*f)) for f in (('data', 'world.bin'), ('sounds', 'sounds.json'))]; e = start(stub, s.project, 'data check'); ok(any('are empty' in x for x in steps(e, 'errors')['data']) and e.report['missing']['files of data and story'] == ['any file'], f"{e.report['missing']}")

        title('no internet: it gives up soon and says why; many pictures gone from the server: all others come; then everything is there'); s = fresh(); n0 = len(slept); F = s.P + [dict(s.P[3], id=f'far{k:02d}', url=s.P[3]['url'].replace('last', f'far{k:02d}')) for k in range(60)]
        write(s.file('looks', 'pictures.json'), dict(pictures=[dict(p, url=p['url'].replace(f':{port}/', ':1/')) if 'url' in p else p for p in F])); e = start(stub, s.project, 'pictures'); E = steps(e, 'errors')['pictures']; ok(16 < len(E) < 62 and 'URLError' in E[0] and any('Is this computer connected to the internet?' in x for x in E) and not Shop.asked and len(slept) - n0 >= 48, f'{len(E)} {E[-1]} {len(slept) - n0}')
        write(s.file('looks', 'pictures.json'), dict(pictures=F)); Shop.things.update({f'/a/far{k:02d}.png': Shop.things['/a/last.png'] for k in range(30, 60)}); n0 = len(slept); e = start(stub, s.project, 'pictures'); E = steps(e, 'errors')['pictures']; ok(len(E) == 30 and all('far' in x and 'the server has no such picture (404)' in x for x in E) and Shop.asked['/a/far00.png'] == 1 and all(read(s.project, asset(f'Pictures/T_far{k:02d}')) for k in range(30, 60)), f'{len(E)} {E[-1]}')
        Shop.things.update({f'/a/far{k:02d}.png': Shop.things['/a/last.png'] for k in range(30)}); e = start(stub, s.project); quiet(e, 'online again'); ok(e.last == ready and steps(e, 'made')['pictures'] == 30, f"{e.last} {steps(e, 'made')}")

        title('the certificates of the engine, a slow computer'); import ssl; pem = ssl.get_default_verify_paths().cafile or os.environ.get('SSL_CERT_FILE'); real_time, now = time.time, [0.]
        def later(): now[0] += 2.; return real_time() + now[0]
        for text, bad in ((open(pem, 'rb').read() if pem and os.path.isfile(pem) else None, False), (b'nonsense', True)):
            if text is None: print('   no certificates on this computer to try it with'); continue
            s = fresh(); write(os.path.join(s.project, 'Engine', 'Content', 'Certificates', 'ThirdParty', 'cacert.pem'), text); time.time = later
            try: e = start(stub, s.project)
            finally: time.time = real_time
            quiet(e, 'slow'); ok(e.last == ready and said(e, 'the certificates of the engine could not be read') == bad and said(e, 'minutes left'), e.last)

        title('a version of the engine without the old importers'); s = fresh(); e = start(stub, s.project, gone=['TextureFactory', 'SoundFactory']); quiet(e, 'no old importers'); ok(e.last == ready, e.last); check_pictures(s.project, s.P, size, False)

        title('an asset of another kind stands in the way; a new picture over an old one with the new importers'); s = fresh(); write(os.path.join(s.project, 'Content', 'World', 'Looks', 'M_bare.uasset'), dict(kind='Texture2D', set={})); e = start(stub, s.project, other_names='_1'); quiet(e, 'another kind'); ok(e.last == ready, e.last); check_looks(s.project, s.J, s.P, True); write(s.file('looks', 'own_map.png'), png(128, 32)); e = start(stub, s.project, other_names='_1'); quiet(e, 'new picture'); ok(steps(e, 'made')['pictures'] == 1 and e.last == ready and read(s.project, asset('Pictures/T_own_map'))['size'] == [128, 32], f"{steps(e, 'made')}")

        title('broken stamps: everything is looked at again, but the importer of the models knows itself what is up to date'); s = fresh(); e = start(stub, s.project); ok(e.last == ready and e.meshes == 7, f'{e.last} {e.meshes}'); write(os.path.join(s.project, 'Saved', 'gl_stamps.json'), 'nonsense'); write(os.path.join(s.project, 'Saved', 'gl_report.json'), 'nonsense'); e = start(stub, s.project); quiet(e, 'broken stamps'); ok(e.last == ready and steps(e, 'made')['looks'] == 22 and steps(e, 'made')['models'] == 5 and e.meshes == 2, f"{e.last} {steps(e, 'made')} {e.meshes}")
    finally: time.sleep = real_sleep; server.shutdown(); shutil.rmtree(top)


class Cover:
    """which pieces of the scripts ran. One line often holds several things here, so every single instruction is watched, not every line"""
    def __init__(s): s.ran, s.places = set(), {}
    def __enter__(s): threading.settrace(s.call); sys.settrace(s.call); return s
    def __exit__(s, *e): sys.settrace(None); threading.settrace(None)
    def call(s, frame, event, arg):
        if os.path.basename(frame.f_code.co_filename) not in FILES: return None
        frame.f_trace_opcodes = True; return s.step
    def step(s, frame, event, arg):
        if event == 'opcode':
            c = frame.f_code; p = s.places.get(c)
            if p is None: p = s.places[c] = [(os.path.basename(c.co_filename), *x) for x in c.co_positions()]
            s.ran.add(p[frame.f_lasti // 2])
        return s.step
    def rest(s):
        """prints the pieces that never ran, each only in its largest form"""
        n = 0
        for f in FILES:
            with open(os.path.join(PY, f), encoding='utf-8') as r: text = r.read()
            lines, todo, all_ = text.split('\n'), [compile(text, f, 'exec')], set()
            while todo: c = todo.pop(); todo += [x for x in c.co_consts if hasattr(x, 'co_code')]; all_ |= {(f, *x) for x in c.co_positions() if None not in x and x[0] and (x[0], x[2]) != (x[1], x[3])}
            left = sorted((a, c, b, d) for _, a, b, c, d in all_ - s.ran); big = [x for x in left if not any(y != x and y[:2] <= x[:2] and y[2:] >= x[2:] for y in left)]; n += len(big)
            for a, c, b, d in big: print(f'   {f}:{a}: ' + (lines[a - 1][len(lines[a - 1].encode()[:c].decode()):len(lines[a - 1].encode()[:d].decode())] if a == b else lines[a - 1].strip())[:170])
        print(f'   {n} pieces did not run')


# ------------------------------------------------------------------ the real lists and files
def real_project(top, port):
    """this folder with links to its models, sounds and texts. The pictures from the internet are tiny ones from this computer: with the same names, so that nothing is fetched"""
    g = os.path.join(top, 'glacier-line', 'game'); s = types.SimpleNamespace(game=g, project=os.path.join(g, 'unreal')); os.makedirs(s.project); [os.symlink(os.path.join(GAME, d), os.path.join(g, d)) for d in ('models', 'sounds', 'story')]
    os.makedirs(os.path.join(g, 'looks')); os.makedirs(os.path.join(g, 'data')); s.J, s.P = json.load(open(os.path.join(GAME, 'looks', 'materials.json'), encoding='utf-8')), json.load(open(os.path.join(GAME, 'looks', 'pictures.json'), encoding='utf-8'))['pictures']; Shop.things = {}
    for f in os.listdir(os.path.join(GAME, 'data')):          # without the biggest ones: copying them shows nothing new
        if os.path.getsize(os.path.join(GAME, 'data', f)) < 25e6: os.symlink(os.path.join(GAME, 'data', f), os.path.join(g, 'data', f))
    for p in s.P:
        if p['from'] == 'own': os.symlink(os.path.join(GAME, 'looks', p['file']), os.path.join(g, 'looks', p['file'])); continue
        b = png(4, 4, (len(Shop.things) % 256, 1, 2, 255)) if p['format'] == 'png' else jpg(4, 4) + bytes([len(Shop.things) % 256]); u = f"/{p['id']}.{p['format']}"; Shop.things[u] = ('good', b); p['url'], p['md5'] = f'http://127.0.0.1:{port}{u}', md5(b)
    os.symlink(os.path.join(GAME, 'looks', 'materials.json'), os.path.join(g, 'looks', 'materials.json')); write(os.path.join(g, 'looks', 'pictures.json'), dict(pictures=s.P)); b = io.BytesIO()
    with zipfile.ZipFile(b, 'w') as z: z.writestr('models/anna.glb', glb(ANNA)); z.writestr('models/bob.glb', glb(BOB))      # the real ones have their own test
    write(os.path.join(top, 'glacier-line', 'unreal', 'people.zip'), b.getvalue()); return s


@contextlib.contextmanager
def real_place():
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Shop); threading.Thread(target=server.serve_forever, daemon=True).start(); os.environ['no_proxy'] = '127.0.0.1'; top = tempfile.mkdtemp(prefix='gl_dry_')
    try: yield real_project(top, server.server_address[1])
    finally: server.shutdown(); shutil.rmtree(top)


def real(stub):
    with real_place() as s:
        t = time.time(); e = start(stub, s.project); ok(e.last == 'LogPython: GLACIER LINE READY', e.last); E = {k: x for k, x in steps(e, 'errors').items() if x}; ok(not E, f'errors {E}'); size = lambda p: tuple(p['volume']) if p.get('volume') else size_of(os.path.join(s.game, 'looks', p['file'])) if p['from'] == 'own' else (4, 4)
        left = {f"T_{p['id']}.{p['format']}" for p in s.P if p['from'] != 'own'} & set(os.listdir(os.path.join(s.project, 'Saved', 'Pictures'))); ok(not left, f'{len(left)} photographs still lie on the disk after their import')
        check_looks(s.project, s.J, s.P, True); check_pictures(s.project, s.P, size, False); N = [os.path.relpath(os.path.join(d, f), os.path.join(GAME, 'models'))[:-4].replace(os.sep, '/') for d, _, fs in os.walk(os.path.join(GAME, 'models')) for f in fs if f.endswith('.glm')]; bare = 0
        for n in N: folder = n.rpartition('/')[0] or 'one'; d = read(s.project, f"/Game/World/Models/{folder}/SM_{re.sub('[^A-Za-z0-9_]', '_', n.replace('-', 'm'))}"); ok(d is not None, f'model {n}'); bare += None in d['more']['looks']
        ok(not bare, f'{bare} models without one of their materials'); print(f"   {time.time() - t:.0f} s, made {steps(e, 'made')}, counted {e.report['counted']}"); N = {k: [y for y in x if os.path.isdir(os.path.join(GAME, 'people')) or not y.startswith('people without a figure with bones')] for k, x in steps(e, 'notes').items()}; N = {k: x for k, x in N.items() if x}; ok(not N, f'notes {N}')          # as long as the figures are not in the repository their names are the only note
        e = start(stub, s.project); ok(e.last == 'LogPython: GLACIER LINE READY' and set(steps(e, 'made').values()) == {0}, f"the second time {steps(e, 'made')} {e.last}")


# ------------------------------------------------------------------ the real people
def people(stub, which=()):
    import numpy as np
    sys.path[:0] = [os.path.join(GAME, 'tool'), PY]; import glm as reference
    top = tempfile.mkdtemp(prefix='gl_dry_'); sys.modules['unreal'] = Engine(stub, top).module; [sys.modules.pop(f[:-3], None) for f in FILES]; import gl_people
    try:
        with zipfile.ZipFile(os.path.join(os.path.dirname(GAME), 'unreal', 'people.zip')) as z:
            for inside in sorted(n for n in z.namelist() if n.endswith('.glb')):
                name = os.path.basename(inside)[:-4]
                if which and name not in which: continue
                b = z.read(inside); t = time.time(); parts, pics = gl_people.take_apart(b, name); f = os.path.join(top, name + '.glm'); gl_people.write_glm(f, name, parts); t = time.time() - t; H, v, n, c, F = reference.read(f); k = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + k]); B = b[28 + k:]; at = 0; w = [0.] * 4
                def row(i): a = J['accessors'][i]; o = J['bufferViews'][a['bufferView']].get('byteOffset', 0) + a.get('byteOffset', 0); m = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]; x = np.frombuffer(B, {5123: '<u2', 5125: '<u4', 5126: '<f4'}[a['componentType']], a['count'] * m, o).reshape(-1, m).astype(np.float64); return x / 65535 if a.get('normalized') else x
                for q, (slot, first, count) in zip(J['meshes'][0]['primitives'], H['parts'], strict=True):
                    i = row(q['indices'])[:, 0].astype(int); a = q['attributes']; p, d, uv, col = (row(a[x])[i] if x in a else np.ones((len(i), 4)) for x in ('POSITION', 'NORMAL', 'TEXCOORD_0', 'COLOR_0')); j = F[first:first + count].reshape(-1); ok(first == at and count == len(i) // 3 and slot == f"{name}_{J['materials'][q['material']]['name']}", f'{name}: part {slot}'); at += count
                    d = d / np.linalg.norm(d, axis=1, keepdims=True); w = [max(x, float(np.abs(y).max())) for x, y in zip(w, (v[j] - np.c_[-p[:, 0], p[:, 2], p[:, 1]], n[j] - np.c_[-d[:, 0], d[:, 2], d[:, 1]], c[j, :2] - np.c_[uv[:, 0], 1 - uv[:, 1]], c[j, 2:] - col[:, :3]))]
                ok(at == H['nt'] == len(F) and w[0] < 6e-5 and w[1] < 2e-3 and w[2] < 7e-5 and w[3] < 6e-4, f'{name}: largest differences {w}'); looks = [gl_people.look(name, q)['master'][9:] for q in parts]
                print(f"   {name}: {H['nt']} triangles, {H['nv']} corners, {len(pics)} pictures, {t:.0f} s, file {os.path.getsize(f) / 1e6:.1f} MB, largest differences {w[0] * 1000:.3f} mm, direction {w[1]:.4f}, picture {w[2]:.6f}, colour {w[3]:.5f}; {' '.join(f'{q.slot}={l}' for q, l in zip(parts, looks))}", flush=True); os.remove(f)
    finally: shutil.rmtree(top)


# ------------------------------------------------------------------ people with bones
PERSON_PIN = dict(Metallic='MP_METALLIC', Roughness='MP_ROUGHNESS', Specular='MP_SPECULAR', NormalTS='MP_NORMAL', Occlusion='MP_AMBIENT_OCCLUSION', Through='MP_SUBSURFACE_COLOR', Cloth='C++ ClearCoat', Backlit='C++ ClearCoat')
PERSON = dict(skin=('OPAQUE', 'SUBSURFACE_PROFILE', False, 'MP_OPACITY'), eye=('OPAQUE', 'SUBSURFACE_PROFILE', False, 'MP_OPACITY'), clear=('ALPHA_COMPOSITE', 'DEFAULT_LIT', False, 'MP_OPACITY'), hair=('MASKED', 'HAIR', True, 'MP_OPACITY_MASK'), cloth=('OPAQUE', 'CLOTH', True, None), thing=('OPAQUE', 'DEFAULT_LIT', True, None))
BONES = dict(pelvis=(0, .01, .93), head=(0, .03, 1.52), hand_l=(-.55, .02, .98), hand_r=(.55, .02, .98), ball_l=(-.1, .16, .02)); SLOTS = 'skin eyes lashes mouth hair brows cloth_1 cloth_2 glasses things'.split()


def figure_files(game, who, slots, listed=True):
    """what tool/figure.py writes for a person, very small"""
    F, S = lambda n: os.path.join(game, 'people', n), {}
    for i, k in enumerate(slots):
        S[k] = dict(triangles=2, points=4, pictures={})
        for j, part in enumerate(('colour', 'normal', 'orm')): e = 'jpg' if part == 'colour' and k in ('skin', 'cloth_1', 'cloth_2', 'things') else 'png'; f = f'{who}_{k}_{part}.{e}'; write(F(f), jpg(4, 4) if e == 'jpg' else png(4, 4, (i, j, 7, 255))); S[k]['pictures'][part] = dict(file=f, size=[4, 4], bytes=1)
    write(F(who + '.fbx'), json.dumps(dict(slots=list(slots), bones={b: [-100 * x, 100 * y, 100 * z] for b, (x, y, z) in BONES.items()})))
    if listed: write(F(who + '.json'), json.dumps(dict(who=who, slots=S, eyes=dict(middle=[.5, .5], iris=.151, pupil=.05))))
    f = os.path.join(game, 'data', 'people.json'); al = json.load(open(f, encoding='utf-8')) if os.path.isfile(f) and not os.path.islink(f) else {}
    if os.path.islink(f): os.remove(f)                    # a link into the real folder: never write through it
    al[who] = dict(height=1.7, bones=BONES); write(f, json.dumps(al))


def check_person_parent(project, M):
    """one parent material of the people on the disk against its line in gl_people.py"""
    name = M['name']; d = read(project, '/Game/World/Looks/' + name); ok(d is not None, f'{name} is missing')
    if d is None: return
    g, v = d['graph'], d['set']; blend, shade, sides, opacity = PERSON[M['kind'][7:]]; want = dict(blend_mode='BLEND_' + blend, shading_model='MSM_' + shade, two_sided=sides, tangent_space_normal=True, used_with_skeletal_mesh=True, used_with_instanced_static_meshes=False, used_with_nanite=False)
    if 'profile' in M: want['subsurface_profile'] = M['profile']; ok((read(project, M['profile']) or {}).get('set', {}).get('settings', {}).get('enable_burley') is True, f"{name}: {M['profile']}")
    ok({k: v.get(k) for k in want} == want, f'{name}: settings {({k: v.get(k) for k in want if v.get(k) != want[k]})}'); R = {'MP_BASE_COLOR': f'{name}.return', **{PERSON_PIN.get(o, opacity): f'{name}.{o}' for o, _ in M['outputs']}}; got = {k: shown(g, l) for k, l in g['roots'].items()}; ok(got == R, f'{name}: places {got} instead of {R}')
    C = [n for n in g['nodes'] if n['kind'] == 'Custom']; ok(len(C) == 1 and C[0]['set']['code'] == M['code'] and all(l for _, l in C[0]['inputs']), f'{name}: text'); O = [n['set'] for n in g['nodes'] if n['kind'] == 'ScalarParameter' and n['set']['parameter_name'] == 'Outside']; ok(len(O) == ('Outside' in M['code']) and all(o.get('use_custom_primitive_data') is True and o.get('primitive_data_index') == 7 for o in O), f'{name}: Outside {O}')
    ok(d['compiled_last'] and d['early'] == 0, f'{name}: compiled at the wrong time'); used, todo = set(), [l[0] for l in g['roots'].values()]
    while todo: k = todo.pop(); todo += [l[0] for _, l in g['nodes'][k]['inputs'] if l and l[0] not in used]; used.add(k)
    ok(len(used) == len(g['nodes']), f'{name}: nodes that lead nowhere')


def living(stub):
    with real_place() as s:
        A = '/Game/World/People/SK_'; figure_files(s.game, 'testa', SLOTS); figure_files(s.game, 'testo', ['skin', 'cloth_1'], False); os.remove(os.path.join(s.game, 'people', 'testo_cloth_1_orm.png')); n = lambda e, w: steps(e, w)['people']; go = lambda words='people', **m: start(stub, s.project, words, **m)
        e = go(); ok(not n(e, 'errors') and not n(e, 'notes') and e.down is None, f"errors {n(e, 'errors')}, notes {n(e, 'notes')}, {e.down}"); G = sys.modules['gl_people']; print(f"   first start: made {n(e, 'made')}, ready {n(e, 'ready')}")
        for who, S in (('testa', SLOTS), ('testo', ['skin', 'cloth_1'])):
            d = read(s.project, A + who); ok(d is not None and read(s.project, A + who + '_Skeleton') is not None, f'{who} is missing'); got = {m['material_slot_name']: m['material_interface'] for m in d['set']['materials']}; ok(got == {k: f'/Game/World/Looks/MI_persons__{who}_{k}' for k in S}, f'{who}: {got}')
            ok(d['more']['way'] == 'old' and [round(l['screen_size']['default'], 2) for l in d['set']['lod_info']] == [1., .5, .22, .1] and d['set']['positive_bounds_extension']['x'] == 45, f"{who}: {d['more']['way']} {d['set']['lod_info']}")
            for k in S:
                i = read(s.project, f'/Game/World/Looks/MI_persons__{who}_{k}'); kind = G.USUAL.get(k, ('cloth',))[0]; ok(i['parent'] == '/Game/World/Looks/M_person_' + kind, f"{who} {k}: {i['parent']}"); want = {t: f'/Game/World/Pictures/T_person_{who}_{k}_{x}' for t, x in (('T0', 'colour'), ('T1', 'normal'), ('T2', 'orm')) if not (kind == 'hair' and t == 'T1') and (who, k, x) != ('testo', 'cloth_1', 'orm')}; ok({t: x for t, x in i['values'].items() if t[0] == 'T' and t[1:].isdigit()} == want, f"{who} {k}: {i['values']}")
                for t, x in want.items(): q = read(s.project, x); ok(q is not None and q['set']['srgb'] is (t == 'T0'), f'{x}: {q and q["set"]}')
        e_ = read(s.project, '/Game/World/Looks/MI_persons__testa_eyes')['values']; ok(e_.get('IrisR') == .151 and e_.get('Deep') == .3, f'eyes {e_}'); [check_person_parent(s.project, M) for M in G.PERSON]
        e = go(); ok(n(e, 'made') == 0 and not n(e, 'errors'), f"second start: made {n(e, 'made')}"); write(os.path.join(s.game, 'people', 'testo_skin_normal.png'), png(4, 4, (9, 9, 9, 255))); e = go(); ok(n(e, 'made') == 1 and not n(e, 'errors'), f"one picture changed: made {n(e, 'made')}, errors {n(e, 'errors')}")
        go('looks again'); e = go(); ok(not e.report.get('missing', {}).get('materials of the people') and not n(e, 'made') and not n(e, 'errors'), f"after 'looks again' the materials of the people are there again: {e.report.get('missing', {}).get('materials of the people')} {n(e, 'made')} {n(e, 'errors')}")
        for m, way in ((dict(fbx_old='fails'), 'new'), (dict(fbx_old='small'), 'new'), (dict(fbx_old='small', fbx_new='fails'), 'old'), (dict(fbx_old='small', fbx_new='small'), 'new'), (dict(fbx_old='fails', fbx_new='small'), 'new'), (dict(no_lods=True), 'old')):
            e = go('people again', **m); d = read(s.project, A + 'testa'); ok(not n(e, 'errors') and n(e, 'notes') and d is not None and d['more']['way'] == way and all(x['material_interface'] for x in d['set']['materials']), f"{m}: errors {n(e, 'errors')}, notes {n(e, 'notes')}, {d and d['more']['way']}")
        e = go('people again', fbx_old='fails', fbx_new='fails'); ok(len(n(e, 'errors')) == 2 if isinstance(n(e, 'errors'), list) else n(e, 'errors') == 2, f"both fail: {n(e, 'errors')}"); ok(read(s.project, sys.modules['gl_base'].model_asset('people/anna')) is not None, 'the old way is not touched'); e = go(); ok(n(e, 'made') == 2 and not n(e, 'errors'), f"afterwards: made {n(e, 'made')}, errors {n(e, 'errors')}")
        e = go('people again', kills=('SK_testa',)); ok(e.down is not None, 'it should have gone down'); e = go(kills=('SK_testa',)); ok(e.down is not None, 'and once more'); e = go(kills=('SK_testa',)); ok(e.down is None and read(s.project, A + 'testo') is not None, f'the third start leaves out what ends the program: {e.down}'); print(f"   what ends the program twice: errors {n(e, 'errors')}, notes {n(e, 'notes')}"[:700])


# ------------------------------------------------------------------ the texts as shaders
WIDE = dict(SkyAtmosphereViewLuminance=3, SkyAtmosphereLightDiskLuminance=3, WorldPosition=3, LocalPosition=3, VertexNormalWS=3, VertexTangentWS=3, Transform=3, TransformPosition=3, Constant3Vector=3, VectorParameter=3, Constant=1, Time=1, TwoSidedSign=1, VertexColor=3, PixelDepth=1, SceneDepth=1, ScalarParameter=1, TextureCoordinate=2)
FRAME = '''struct MatU{SamplerState Wrap_WorldGroupSettings;};uniform MatU Material;struct ViewU{float4 ViewSizeAndInvSize;float4x4 ViewToClip;};uniform ViewU View;SamplerState Any;
#define DDX ddx
#define DDY ddy
%s
struct VO{float4 pos:SV_Position;float2 u:A0;};
[shader("vertex")]VO vs(uint i:SV_VertexID){VO o;o.u=float2((i<<1)&2,i&2);float3 sum=0;%s o.pos=float4(o.u*float2(2,-2)+float2(-1,1)+sum.xy*1e-9,0,1);return o;}
[shader("fragment")]float4 ps(VO v):SV_Target0{float3 sum=0;%s return float4(sum,1);}
'''


def shader(d, volumes):
    """a material as the translator of the engine writes it: every text is a function whose arguments have the kinds that really arrive at its inputs"""
    g = d['graph']; head, num = [], {1: 'float', 2: 'float2', 3: 'float3', 4: 'float4'}; type_of = lambda n: {FLOAT[k]: v for k, v in num.items()}[n]

    def wide(l):
        n = g['nodes'][l[0]]
        if n['kind'] == 'Custom': return int(([n['set']['output_type']] + [o['output_type'] for o in n['set'].get('additional_outputs', [])])[n['outs'].index(l[1])][-1])
        if n['kind'] == 'CollectionParameter': return 4 if n['set']['parameter_name'] in VECTORS else 1
        return WIDE[n['kind']] if n['kind'] in WIDE else max(wide(x) for _, x in n['inputs'] if x)

    def body(roots):
        """the calls for one end of the pipeline, and the sum of all that they give"""
        out, done = [], set()

        def value(l):
            k, n = l[0], g['nodes'][l[0]]
            if n['kind'] == 'Custom': call(k); return f"n{k}_{l[1]}"
            if n['kind'] in ('Multiply', 'Subtract'): return '(' + (value(n['inputs'][0][1]) + '*0.01' if n['kind'] == 'Multiply' else '-'.join(value(x) for _, x in n['inputs'])) + ')'
            t = f'uniform {num[wide(l)]} u{k};'; t in head or head.append(t); return f'u{k}'

        def call(k):
            if k in done: return
            done.add(k); n = g['nodes'][k]; A, V = [], []
            for name, l in n['inputs']:
                m = g['nodes'][l[0]]
                if m['kind'] == 'TextureObjectParameter':
                    t = f"{'Texture3D' if m['set']['texture'] in volumes else 'Texture2D'} t{l[0]};"; t in head or head.append(t); A += [f"{t.split()[0]} {name}", f'SamplerState {name}Sampler']; V += [f't{l[0]}', 'Any']
                else: A.append(f'{num[wide(l)]} {name}'); V.append(value(l))
            O = [(o['output_name'], type_of(o['output_type'])) for o in n['set'].get('additional_outputs', [])]; f = f"{type_of(n['set']['output_type'])} C{k}({', '.join(A + [f'inout {t} {o}' for o, t in O])}){{\n{n['set']['code']}\n}}"; f in head or head.append(f)
            out.append(''.join(f'{t} n{k}_{o}=0;' for o, t in O) + f"{type_of(n['set']['output_type'])} n{k}_return=C{k}({','.join(V + [f'n{k}_{o}' for o, _ in O])});")
        for l in roots: out.append(f'sum+={value(l)};')
        return ''.join(out)
    ends = [l for n in g['nodes'] if n['kind'].endswith('Output') for _, l in n['inputs'] if l]; up = g['roots'].get('MP_WORLD_POSITION_OFFSET'); a = body([up] if up else []); b = body([l for k, l in g['roots'].items() if k != 'MP_WORLD_POSITION_OFFSET'] + ends); return FRAME % ('\n'.join(head), a, b)


def texts(stub):
    import slangpy as spy
    D = spy.Device(type=spy.DeviceType.vulkan, enable_debug_layers=False); n = 0; t = time.time()
    with real_place() as s:
        figure_files(s.game, 'testa', SLOTS); e = start(stub, s.project, 'pictures looks people'); ok(not any(steps(e, 'errors').values()), f"errors {steps(e, 'errors')}"); folder = os.path.join(s.project, 'Content', 'World', 'Looks'); volumes = {'/Game/World/Pictures/T_' + p['id'] for p in s.P if p.get('volume')}
        for f in sorted(os.listdir(folder)):
            if not f.startswith('M_'): continue
            d = read(s.project, '/Game/World/Looks/' + f[:-7]); n += 1
            try: M = D.load_module_from_source(f[:-7], shader(d, volumes)); D.create_render_pipeline(program=D.link_program([M], [M.entry_point('vs'), M.entry_point('ps')]), input_layout=None, targets=[dict(format=spy.Format.rgba32_float)])
            except Exception as x: ok(False, f'{f[:-7]} does not compile: {str(x)[:900]}')
            else: ok(True, '')
    print(f'   {n} materials compiled as shaders in {time.time() - t:.0f} s')


if __name__ == '__main__':
    A = sys.argv[1:]; path = os.environ.get('GL_STUB') or os.path.join(os.path.dirname(HERE), 'Intermediate', 'PythonStub', 'unreal.py'); LOUD = '-v' in A
    if '--stub' in A: k = A.index('--stub'); path = A[k + 1]; del A[k:k + 2]
    if not os.path.isfile(path): sys.exit(f'The description of the Python interface is missing: {path}\n{__doc__}')
    stub = Stub(path); todo = [w for w in ('names', 'small', 'real', 'people', 'living', 'texts') if w in A] or ['names', 'small', 'real', 'people', 'living']; who = [a for a in A if a not in ('names', 'small', 'real', 'people', 'living', 'texts', 'cover', '-v')]
    for w in todo:
        print(w); g, b = ok.good, ok.bad
        if w == 'small' and 'cover' in A:
            with Cover() as c: small(stub)
            c.rest()
        else: globals()[w](stub, *([who] if w == 'people' else []))
        print(f'   {ok.good - g} checks right, {ok.bad - b} wrong')
    sys.exit(1 if ok.bad else 0)
