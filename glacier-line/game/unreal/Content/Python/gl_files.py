"""Steps 1 and 6: the plain files of the game (data, story, list of the sounds) and the sounds."""
import datetime
import filecmp
import hashlib
import os
import shutil

import unreal

from gl_base import *


# ------------------------------------------------------------------ step 1: what the finished game reads itself
def data_files():
    """[(file here, file in Content/Data)]: all in one folder, because the rules ask for them by their bare name"""
    out = {}
    for part in ('data', 'story'):
        top = os.path.join(GAME, part)
        for f in sorted(os.listdir(top)) if os.path.isdir(top) else []:
            p = os.path.join(top, f)
            if os.path.isfile(p) and not f.startswith('.'):
                if f in out: wrong(f'{f} exists in data and in story: only one of them can be used')
                out[f] = p
    p = os.path.join(GAME, 'sounds', 'sounds.json')
    if os.path.isfile(p): out['sounds.json'] = p
    for part in ('looks', 'sounds'):                                                       # the licences of others travel with the finished game
        top = os.path.join(GAME, part); out.update({f: os.path.join(top, f) for f in sorted(os.listdir(top)) if f.startswith('LICENSE')} if os.path.isdir(top) else {})
    return [(p, os.path.join(CONTENT, 'Data', f)) for f, p in out.items()]


def same(a, b): return os.path.isfile(b) and filecmp.cmp(a, b, shallow=False)


def edition(files):
    """version.txt: the day of this game, and a sign of the program text (core/). Friends can only meet with the same game; the sign of data, story and places is reckoned by the game itself while it reads them (core/gl_edition.h).
    As long as nothing changes the day stays the same, so two people who build the same game on two days have the same one"""
    def sign(paths):
        h = hashlib.sha256()
        for p in sorted(paths, key=os.path.basename):
            h.update(os.path.basename(p).encode())
            with open(p, 'rb') as f: h.update(f.read().replace(b'\r\n', b'\n'))
        return h.hexdigest()[:8]
    core = os.path.join(GAME, 'core'); rules = sign([os.path.join(core, f) for f in os.listdir(core) if f.endswith('.h')]) if os.path.isdir(core) else '-'; all_ = sign([p for p, _ in files])
    to = os.path.join(CONTENT, 'Data', 'version.txt'); old = open(to, encoding='utf-8').read().split() if os.path.isfile(to) else []
    if len(old) == 6 and old[3] == rules and old[5] == all_: page()['ready'] += 1; return
    with open(to + '.new', 'w', encoding='utf-8', newline='\n') as f: f.write(f'date {datetime.date.today().isoformat()}\nrules {rules}\nfiles {all_}\n')
    os.replace(to + '.new', to); page()['made'] += 1


def data():
    F = data_files(); os.makedirs(os.path.join(CONTENT, 'Data'), exist_ok=True)
    if len(F) < 2: wrong('the folders data and story are empty')
    for a, b in F:
        with care(f'file {os.path.basename(a)}'):
            if same(a, b): page()['ready'] += 1; continue
            shutil.copyfile(a, b + '.new'); os.replace(b + '.new', b); page()['made'] += 1
    with care('file version.txt'): edition(F)
    old = sorted(set(os.listdir(os.path.join(CONTENT, 'Data'))) - {os.path.basename(b) for _, b in F} - {'friends.json', 'version.txt'})      # friends.json: the numbers of the service for friends, which the owner has written there. Never touched
    if old: note(f"Content/Data holds files that nobody needs any more: {', '.join(old[:8])}")


# ------------------------------------------------------------------ step 6: sounds
def maker():
    """the old importer for sounds, without a cue beside every sound. A version of the engine without it chooses one itself"""
    try: f = unreal.SoundFactory()
    except AttributeError: return None
    f.set_editor_property('auto_create_cue', False); return f


def sounds():
    todo = []
    for s in sound_list():
        with care(f"sound {s['name']}"):
            f = os.path.join(GAME, 'sounds', s['file'])
            if not os.path.isfile(f): raise RuntimeError(f"the file {s['file']} is missing")
            k = f"1 {md5(f)} {bool(s.get('loop'))}"
            if STAMPS.fits(sound_asset(s['name']), k): page()['ready'] += 1
            elif not left_out(f"sound {s['name']}", sound_asset(s['name']), k, 'sounds'): todo.append((s, f, k))
    if not todo: return
    os.makedirs(os.path.join(SAVED, 'Sounds'), exist_ok=True)
    with Progress('sounds', len(todo)) as bar:
        for part in groups(todo, 40):
            for s, f, k in part:
                asset = sound_asset(s['name'])
                with care(f"sound {s['name']}"), daring({asset: k}):
                    there = os.path.join(SAVED, 'Sounds', asset.rpartition('/')[2] + os.path.splitext(f)[1]); shutil.copyfile(f, there)
                    t = import_task(there, asset, maker()); TOOLS.import_asset_tasks([t]); a = imported(t, asset, unreal.SoundWave)
                    tell(a, looping=bool(s.get('loop')))                                   # the gain stays in sounds.json: the game multiplies it itself
                    save(a, asset); os.remove(there); STAMPS.set(asset, k); page()['made'] += 1
                bar.step(s['name'])
            a = None; STAMPS.save(); tidy()
