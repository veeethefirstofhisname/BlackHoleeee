"""Step 7, level: the one map of the game. It stays almost empty: AGlWorld puts the valley into it, AGlSky the light and the weather (C++ part of the project)."""
import unreal

from gl_base import *

ACTORS = (('PlayerStart', 'Start', (0, 0, 200)), ('GlSky', 'Sky', (0, 0, 0)), ('GlWorld', 'World', (0, 0, 0)))
HELP = 'Open the project in the editor and run the steps "level check" there (README)'


def brave(what, do):
    """one step of the work on the map. Nobody could try them without a window yet, so: what has ended the whole program is not tried again in the same way. In the open editor it gets a new chance"""
    k, way = f'{MAP} {what}', 'without a window' if alone() else 'in the open editor'
    if stops(k, way): raise RuntimeError(f'{what} ended the whole program last time. {HELP}')
    with daring({k: way}): return do()


def new_map(levels):
    E = unreal.EditorLoadingAndSavingUtils

    def name_later(): w = E.new_blank_map(False); return w is not None and E.save_map(w, MAP)

    for what, do in (('new_level', lambda: levels.new_level(MAP)), ('new_blank_map', name_later)):
        try:
            if brave(what, do) and saved(MAP, '.umap'): return
            note(f'{what} gave no map, the lines above in the log say why')               # perhaps the other way works
        except Exception as e: note(f'{what} gave no map: {e}')
    raise RuntimeError(f'the map could not be made. {HELP}')


def run():
    if saved(MAP, '.umap') and STAMPS.get(MAP) == '1': page()['ready'] += 1; return
    levels, actors = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem), unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if not alone(): unreal.EditorLoadingAndSavingUtils.save_dirty_packages_with_dialog(True, False)                       # opening a map throws away what is not saved
    if not saved(MAP, '.umap'): new_map(levels)
    elif not brave('load_level', lambda: levels.load_level(MAP)): raise RuntimeError(f'the map {MAP} could not be opened')
    good = True
    for name, label, at in ACTORS:
        with care(f'actor {name}') as c:
            kind = own_class(name)
            if kind is None: raise RuntimeError('the C++ part of the project is not there. Build it first (README), then start again')
            if not any(isinstance(a, kind) for a in actors.get_all_level_actors()):
                a = brave(name, lambda: actors.spawn_actor_from_class(kind, unreal.Vector(*at)))
                if a is None: raise RuntimeError('it could not be put into the map')
                a.set_actor_label(label)
        good &= c.ok
    if not brave('save_current_level', levels.save_current_level) or not saved(MAP, '.umap'): raise RuntimeError(f'the map {MAP} could not be saved')
    if good: STAMPS.set(MAP, '1'); STAMPS.save(); page()['made'] += 1
