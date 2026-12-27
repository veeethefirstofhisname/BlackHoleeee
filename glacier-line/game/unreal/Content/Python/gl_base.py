"""What all steps of the set-up share: places on the disk, names of assets, the log, the stamps (what is ready), the report, safe work with assets.
Only the standard library and the module of the editor (Python 3.11)."""
import glob
import hashlib
import json
import os
import re
import struct
import time
import traceback
import zipfile

import unreal


def full(p): return os.path.normpath(unreal.Paths.convert_relative_path_to_full(p))


PROJECT = full(unreal.Paths.project_dir())                # .../glacier-line/game/unreal
GAME = os.path.dirname(PROJECT)                           # .../glacier-line/game: data, story, models, looks, sounds
CONTENT = os.path.join(PROJECT, 'Content')
SAVED = os.path.join(PROJECT, 'Saved')
PEOPLE_ZIP = os.path.join(os.path.dirname(GAME), 'unreal', 'people.zip')
LOOKS, PICTURES, MODELS, SOUNDS, PEOPLE, MAP = '/Game/World/Looks', '/Game/World/Pictures', '/Game/World/Models', '/Game/World/Sounds', '/Game/World/People', '/Game/Maps/Valley'
NEVER, ALWAYS = unreal.PropertyAccessChangeNotifyMode.NEVER, unreal.PropertyAccessChangeNotifyMode.ALWAYS
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
ASSETS = unreal.get_editor_subsystem(unreal.EditorAssetSubsystem)


TRIED = set()


def own_class(name):
    """a class of the C++ part of the project, or None. Without a window its modules may not be loaded yet"""
    for m in ('GlacierLine', 'GlacierLineEditor'):
        if hasattr(unreal, name) or m in TRIED: continue
        TRIED.add(m)
        try: unreal.load_module(m)
        except Exception as e: say(f'the module {m} could not be loaded: {e}')
    return getattr(unreal, name, None)


# ------------------------------------------------------------------ names (DESIGN, section 3)
def clean(s): return re.sub('[^A-Za-z0-9_]', '_', s.replace('-', 'm'))
def model_asset(name): folder = name.rpartition('/')[0]; return f"{MODELS}/{folder or 'one'}/SM_{clean(name)}"
def look_name(lib, slot): return '__'.join(['MI_' + clean(lib)] + [clean(x) for x in slot.split('#')])
def look_asset(name): return f'{LOOKS}/{name}'
def picture_asset(key): return f'{PICTURES}/T_{clean(key)}'
def sound_asset(name): return f'{SOUNDS}/S_{clean(name)}'


# ------------------------------------------------------------------ log and report
class Stopped(Exception):
    """this start ends here, on purpose: Cancel in the open editor, or no memory left. The next one goes on from here"""


REPORT = {}                                               # step -> {'errors': [...], 'notes': [...], 'made': n, 'ready': n, 'seconds': s}
NOW, AGAIN = [''], [False]                                # name of the step that runs; was the word "again" given


def page(): return REPORT.setdefault(NOW[0], dict(errors=[], notes=[], made=0, ready=0, seconds=0))
def say(text): unreal.log('Glacier Line: ' + text)


def note(text):
    """something the report should mention, but nothing is missing because of it"""
    if text not in page()['notes']: page()['notes'].append(text); unreal.log_warning('Glacier Line: ' + text)


def wrong(text):
    """something is missing or broken. It is written down once, and the rest goes on"""
    if not any(text in p['errors'] for p in REPORT.values()): page()['errors'].append(text); unreal.log_error('Glacier Line: ' + text)


class care:
    """with care('picture x'): an error in one asset is written down and does not stop the others"""
    def __init__(s, what): s.what, s.ok = what, True
    def __enter__(s): return s
    def __exit__(s, kind, error, trace):
        if kind is None or not issubclass(kind, Exception) or issubclass(kind, Stopped): return False
        s.ok = False; wrong(f'{s.what}: {error if kind is RuntimeError else kind.__name__ + ": " + str(error)}')
        if kind is not RuntimeError: say(''.join(traceback.format_exception(kind, error, trace)))
        return True


def keep_report(**found):
    """Saved/gl_report.json, after every step: then it also tells something when the program ends in the middle. found: the result of the check; without it nobody knows whether the game is ready"""
    path = os.path.join(SAVED, 'gl_report.json'); old = {}
    if os.path.isfile(path):
        try: old = read_json(path).get('steps', {})
        except ValueError: pass
    write_json(path, dict(steps={**old, **REPORT}, engine=str(unreal.SystemLibrary.get_engine_version()), when=time.strftime('%Y-%m-%d %H:%M'), **found)); return path


def alone():
    """no window: the commandlet, or an editor nobody sits at"""
    c = unreal.SystemLibrary.get_command_line().lower(); return '-run=' in c or '-unattended' in c


class Progress:
    """says every few seconds in the log how far a step is; in the open editor also as a bar with a button to stop"""
    def __init__(s, title, total): s.title, s.total, s.done, s.began, s.said, s.bar = title, max(total, 1), 0, time.time(), time.time(), None
    def __enter__(s):
        say(f'{s.title}: {s.total}')
        if not alone(): s.bar = unreal.ScopedSlowTask(s.total, 'Glacier Line: ' + s.title); s.bar.__enter__(); s.bar.make_dialog(True)
        return s
    def __exit__(s, *e):
        if s.bar: s.bar.__exit__(*e)
        return False
    def step(s, what='', n=1, more=''):
        s.done += n; now = time.time()
        if s.bar:
            s.bar.enter_progress_frame(n, f'{s.title}: {what}')
            if s.bar.should_cancel(): raise Stopped('stopped by hand')
        if now - s.said > 5:
            left = (now - s.began) / max(s.done, 1) * (s.total - s.done); s.said = now
            say(f'{s.title}: {s.done} of {s.total}, about {left / 60:.0f} minutes left. {what} {more}'.rstrip())


# ------------------------------------------------------------------ files
def read_json(path):
    with open(path, encoding='utf-8') as f: return json.load(f)


def write_json(path, what):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.new', 'w', encoding='utf-8') as f: json.dump(what, f, indent=1, sort_keys=True, ensure_ascii=False)
    os.replace(path + '.new', path)                       # whole or not at all: a stop in the middle must not break the list


def md5(what):
    """of a file, of bytes, or of anything that json can write"""
    h = hashlib.md5()
    if isinstance(what, bytes): h.update(what)
    elif isinstance(what, str) and os.path.isfile(what):
        with open(what, 'rb') as f:
            for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    else: h.update(json.dumps(what, sort_keys=True).encode())
    return h.hexdigest()


def picture_list(): return read_json(os.path.join(GAME, 'looks', 'pictures.json'))['pictures']
def look_list(): J = read_json(os.path.join(GAME, 'looks', 'materials.json')); return J['masters'], J['instances']
def sound_list(): return read_json(os.path.join(GAME, 'sounds', 'sounds.json'))['sounds']


def people_list():
    """[(name, name inside people.zip)]"""
    with zipfile.ZipFile(PEOPLE_ZIP) as z: return sorted((os.path.basename(n)[:-4], n) for n in z.namelist() if n.lower().endswith('.glb'))


def model_files():
    """[(name, file)] of all models: the name is the path below models/ without its ending"""
    top = os.path.join(GAME, 'models'); out = []
    for folder, _, files in os.walk(top):
        for f in files:
            if f.endswith('.glm'): p = os.path.join(folder, f); out.append((os.path.relpath(p, top)[:-4].replace(os.sep, '/'), p))
    return sorted(out)


def model_head(path):
    """the header of a model file (DESIGN, section 3)"""
    with open(path, 'rb') as f:
        if f.read(4) != b'GLM1': raise RuntimeError(f'{os.path.basename(path)} is no model file. If it is only a few lines of text, Git has not fetched the real file')
        return json.loads(f.read(struct.unpack('<I', f.read(4))[0]))


def looks_of(head):
    """names of the materials that a model asks for"""
    return sorted({look_name(head.get('lib') or '', p[0]) for p in head['parts']})


def world_models():
    """names of the models that data/world.bin puts into the valley (DESIGN, section 4)"""
    import lzma                                           # only here: a Python without it must still be able to do the rest
    with open(os.path.join(GAME, 'data', 'world.bin'), 'rb') as f: b = lzma.decompress(f.read())
    if b[:4] != b'GLW1': raise RuntimeError('data/world.bin is no list of the world')
    n, p, out = struct.unpack_from('<I', b, 4)[0], 8, []
    for _ in range(n): k = struct.unpack_from('<H', b, p)[0]; out.append(b[p + 2:p + 2 + k].decode()); p += 2 + k + 4 + 8 + 24
    return out


# ------------------------------------------------------------------ stamps: what is ready, and from what it was made
class Stamps:
    """Saved/gl_stamps.json: asset -> md5 of what it was made from. An asset is ready when it is saved on the disk and its stamp still fits"""
    def __init__(s):
        s.file = os.path.join(SAVED, 'gl_stamps.json'); s.d = {}
        if os.path.isfile(s.file):
            try: s.d = read_json(s.file)
            except ValueError: say('the list of ready things is broken: everything is made again')
    def fits(s, asset, stamp): return s.d.get(asset) == stamp and saved(asset)
    def set(s, asset, stamp): s.d[asset] = stamp
    def get(s, asset): return s.d.get(asset)
    def drop(s, asset): s.d.pop(asset, None)
    def forget(s, start, but='\n'):
        """everything whose name begins like this (or like one of these) is made again"""
        for k in [k for k in s.d if k.split(' ', 1)[-1 if k.startswith(('stopped ', 'proved ')) else 0].startswith(start) and but not in k]: del s.d[k]
    def save(s): write_json(s.file, s.d)


STAMPS = Stamps()


PROGRAM = int(max(map(os.path.getmtime, glob.glob(os.path.join(PROJECT, 'Binaries', 'Win64', '*.dll')) + glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gl_*.py'))), default=0))      # when the C++ part or one of these scripts has changed last


def stops(asset, stamp):
    """how often making this has ended the whole program. When what it is made from, the C++ part or a script has changed since, it gets a new chance"""
    n, k = STAMPS.get('stopped ' + asset) or (0, ''); return n if k == f'{stamp} {PROGRAM}' else 0


def left_out(what, asset, stamp, step):
    if stops(asset, stamp) < 2: return False
    wrong(f'{what} ended the whole program twice, so it is left out. "{step} again" tries it once more (README)'); return True


class daring:
    """with daring({asset: stamp}): work that could end the whole program (the engine does that when one of its own checks fails). What was being made then stays marked:
    the next start makes it alone, and what ends the program once more is left out. Otherwise one bad file would stop every start at the same place"""
    def __init__(s, things): s.things = things
    def __enter__(s):
        for a, k in s.things.items(): STAMPS.set('stopped ' + a, [stops(a, k) + 1, f'{k} {PROGRAM}'])
        STAMPS.save(); return s
    def __exit__(s, *e):
        for a in s.things: STAMPS.drop('stopped ' + a)
        STAMPS.save(); return False


# ------------------------------------------------------------------ assets
def on_disk(asset, ending='.uasset'): return os.path.join(CONTENT, *asset.split('/')[2:]) + ending
def saved(asset, ending='.uasset'): return os.path.isfile(on_disk(asset, ending))


def put(o, **values):
    """sets properties without telling the engine: every message about a node compiles its whole material again, and there are thousands of nodes"""
    for k, v in values.items(): o.set_editor_property(k, v, NEVER)


def tell(o, **values):
    """sets properties and tells the engine, so that it acts on them"""
    for k, v in values.items(): o.set_editor_property(k, v, ALWAYS)


def load(asset, kind):
    """a loaded asset of the right kind, or None"""
    a = unreal.load_asset(asset) if ASSETS.does_asset_exist(asset) else None; USED.add(asset)
    return a if isinstance(a, kind) else None


def make(asset, kind, factory):
    """the asset with this name; made new if it is not there"""
    a = load(asset, kind)
    if a is None:
        if ASSETS.does_asset_exist(asset): ASSETS.delete_asset(asset)                      # there, but broken or of another kind
        folder, _, name = asset.rpartition('/'); a = TOOLS.create_asset(name, folder, kind, factory)
    if a is None: raise RuntimeError(f'{asset} could not be made')
    return a


USED = set()                                              # what this start has loaded or made: the editor keeps all of it in the memory, also when it is saved


def save(a, asset):
    ASSETS.save_loaded_asset(a, False)                    # its answer is not enough: what counts is the file
    if not saved(asset): raise RuntimeError(f'{asset} could not be saved')
    USED.add(asset)


def import_task(file, asset, factory=None):
    """the order for one import. The file has to carry the name of the asset: the newer importers ignore destination_name"""
    t = unreal.AssetImportTask(); folder, _, name = asset.rpartition('/')
    for k, v in dict(filename=file, destination_path=folder, destination_name=name, automated=True, replace_existing=True, replace_existing_settings=True, save=False).items(): t.set_editor_property(k, v)
    if factory: t.set_editor_property('factory', factory)
    return t


def imported(task, asset, kind):
    """what an import has made, under the name that everything else expects"""
    made = [str(p).split('.')[0] for p in task.get_editor_property('imported_object_paths')]
    for p in made if asset not in made else []:           # made under another name: an old asset may still stand in its place
        b = load(p, kind)
        if b and (not ASSETS.does_asset_exist(asset) or ASSETS.delete_asset(asset)) and ASSETS.rename_loaded_asset(b, asset): return b
    a = load(asset, kind)
    if a is None: raise RuntimeError(f"{os.path.basename(task.get_editor_property('filename'))} could not be imported, the lines above in the log say why")
    return a


def memory():
    """how full the memory of the computer is, from 0 to 1 (0 as well if it does not say)"""
    import ctypes
    if not hasattr(ctypes, 'windll'): return 0
    b = (ctypes.c_ubyte * 64)(); struct.pack_into('<I', b, 0, 64)                              # MEMORYSTATUSEX: its own size, then the load in percent
    return struct.unpack_from('<I', b, 4)[0] / 100 if ctypes.windll.kernel32.GlobalMemoryStatusEx(b) else 0


def tidy():
    """gives back memory. unreal.SystemLibrary.collect_garbage only waits for the next picture of the editor, and during a script there is none"""
    unreal.collect_garbage()
    if memory() < .85 or not USED: return
    P = [p for p in map(unreal.find_package, USED) if p]; USED.clear(); say(f'the memory is {memory():.0%} full: {len(P)} finished things leave it')
    with care('making room in the memory'): unreal.EditorLoadingAndSavingUtils.unload_packages(P)
    P = None; unreal.collect_garbage()
    for _ in range(24):                                   # the programs that compile shaders beside the editor need a lot for a while and give it back
        if memory() < .92: return
        time.sleep(5)
    if any(p['made'] for p in REPORT.values()): raise Stopped('the memory of the computer is full. Close other programs')      # a start that has made nothing yet goes on: the next one would not get further either


def groups(things, most, size=None, most_size=0):
    """parts of a list: at most `most` things and about `most_size` of what size() counts"""
    part, s = [], 0
    for t in things:
        k = size(t) if size else 0
        if part and (len(part) >= most or s + k > most_size > 0): yield part; part, s = [], 0
        part.append(t); s += k
    if part: yield part
