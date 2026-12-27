"""Glacier Line: sets up everything inside the editor of Unreal. Every step can be repeated; what is ready is left alone.

without a window:   UnrealEditor-Cmd.exe <project> -run=pythonscript -script="gl_setup.py all" -AllowCommandletRendering -unattended -stdout -FullStdOutLogOutput
                    (without the last two the window stays empty, because it shows only warnings; the log file has everything in any case)
in the open editor: py gl_setup.py all           (box "Cmd" at the foot of the window)
from Python:        import gl_setup; gl_setup.run('all')

Steps: data pictures looks models people sounds level check. One or several names instead of "all" run only these. "again" with names of steps makes their things new.
What is ready stands in Saved/gl_stamps.json, what happened in Saved/gl_report.json and in the log (Saved/Logs)."""
import importlib
import os
import shutil
import sys
import time

import unreal

HERE = os.path.dirname(os.path.abspath(globals().get('__file__', 'gl_setup.py')))      # the engine has this folder in its path anyway, so it does not matter if it does not tell the name of the file
if HERE not in sys.path: sys.path.insert(0, HERE)
FILES = ('gl_base', 'gl_files', 'gl_pictures', 'gl_looks', 'gl_models', 'gl_people', 'gl_level', 'gl_check')              # in the order in which they need each other
STEPS = dict(data=('gl_files', 'data'), pictures=('gl_pictures', 'run'), looks=('gl_looks', 'run'), models=('gl_models', 'run'), people=('gl_people', 'run'), sounds=('gl_files', 'sounds'), level=('gl_level', 'run'), check=('gl_check', 'run'))


def run(*what):
    """run('all'), run('pictures', 'looks'), run('models', 'again'). Returns True if every step went through without an error"""
    words = [w.lower() for t in what or ('all',) for w in str(t).replace(',', ' ').split()]; strange = [w for w in words if w not in STEPS and w not in ('all', 'again')]
    if strange: unreal.log_error(f"Glacier Line: there is no step {', '.join(strange)}. The steps are: {' '.join(STEPS)}"); return False
    todo = [s for s in STEPS if s in words or not set(words) & set(STEPS)]
    for f in FILES: sys.modules.pop(f, None)              # in the open editor the files may have changed since the last run
    b = importlib.import_module('gl_base'); b.say(f"engine {unreal.SystemLibrary.get_engine_version()}, steps: {' '.join(todo)}{', again' if 'again' in words else ''}")
    free = shutil.disk_usage(b.PROJECT).free / 1e9; began = time.time(); good = True
    if free < 40: b.say(f'only {free:.0f} GB are free on this disk, that may be too little')
    gone = [n for n in ('GlImport', 'GlWorld', 'GlSky') if {'models', 'people', 'level'} & set(todo) and b.own_class(n) is None]
    if gone: unreal.log_error(f"Glacier Line: the C++ part of the project is not there ({', '.join(gone)}). Better stop here and build it first (README): models, people and the map need it")
    unreal.AssetRegistryHelpers.get_asset_registry().search_all_assets(True)                 # without a window nobody has looked yet which assets exist
    b.AGAIN[0] = 'again' in words
    if b.AGAIN[0]:
        for s, start in dict(pictures=b.PICTURES, looks=b.LOOKS, models=b.MODELS, people=(b.MODELS + '/people/', b.PEOPLE + '/'), sounds=b.SOUNDS, level=b.MAP).items():
            if s in todo: b.STAMPS.forget(start, *(['/people/'] if s == 'models' else []))
    try:
        for s in todo:
            b.NOW[0] = s; p = b.page(); t = time.time(); b.say(f'---- {s} ({todo.index(s) + 1} of {len(todo)})')
            try:
                with b.care(f'step {s}'): getattr(importlib.import_module(STEPS[s][0]), STEPS[s][1])()
            finally: p['seconds'] = round(time.time() - t)
            good &= not p['errors']
            if s != 'check': b.keep_report(); b.say(f"{s}: {p['made']} made, {p['ready']} were ready, {len(p['errors'])} errors, {p['seconds'] / 60:.1f} minutes")
    except b.Stopped as e: b.STAMPS.save(); b.keep_report(); unreal.log(f'GLACIER LINE NOT READY: {e}. Start the same command again, it goes on from here'); return False
    if todo[-1] != 'check': b.say(f"done in {(time.time() - began) / 60:.0f} minutes. The step check says what is still missing")
    return good


if __name__ == '__main__': run(*sys.argv[1:])
