"""Step 8, check: counts what is there against what the lists and the folders ask for. Writes Saved/gl_report.json; the last line in the log says whether the game is ready."""
import os

import unreal

from gl_base import *
from gl_files import data_files, same


def asked():
    """{what: {name: is it there}}"""
    out = {}

    def look_at(what, find):
        out[what] = {}
        try: out[what] = find()
        except Exception as e: out[what] = {f'the list ({e})': False}                     # no list means: nobody knows what is missing, so it is not ready

    looks = lambda: [x['name'] for part in look_list() for x in part]
    heads = {}

    def models():
        out = {}
        for n, f in model_files():
            try: heads[n] = model_head(f)
            except Exception: pass                        # no model file: the step models has said so
            out[n] = n in heads and saved(model_asset(n))
        return out or {'any model': False}

    def people():
        """figures with bones, and the standing ones"""
        from gl_people import figure_asset, figures
        L = os.path.join(GAME, 'data', 'people.json'); F = figures(); G = sorted(w for w in (read_json(L) if os.path.isfile(L) else {}) if w not in F)
        if G or not F: note(f"people without a figure with bones, nobody sees them in the game: {', '.join(G) or 'everybody of the story'}")
        return {**{'SK_' + who: saved(figure_asset(who)) for who in figures()}, **{n: saved(model_asset('people/' + n)) for n, _ in people_list()}} or {'anybody': False}

    look_at('files of data and story', lambda: {os.path.basename(b): same(a, b) for a, b in data_files()} or {'any file': False})
    look_at('pictures', lambda: {p['id']: saved(picture_asset(p['id'])) for p in picture_list()})
    look_at('materials', lambda: {n: saved(look_asset(n)) for n in ['MPC_Valley'] + looks()})
    look_at('materials without an error in their text', lambda: {n: bool(STAMPS.get(look_asset(n))) for n in (m['name'] for m in look_list()[0]) if saved(look_asset(n))})
    look_at('models', models)
    look_at('materials that the models ask for', lambda: {n: saved(look_asset(n)) for n in sorted({n for h in heads.values() for n in looks_of(h)})})
    look_at('models of the valley', lambda: {n: n in heads for n in world_models()})
    look_at('people', people)

    def people_looks():
        from gl_people import PARENTS, PERSON, figures
        return {m['name']: saved(look_asset(m['name'])) and bool(STAMPS.get(look_asset(m['name']))) for m in PARENTS + (PERSON if figures() else [])}

    look_at('materials of the people', people_looks)
    look_at('sounds', lambda: {s['name']: saved(sound_asset(s['name'])) for s in sound_list()})
    look_at('parts in C++', lambda: {n: own_class(n) is not None for n in ('GlImport', 'GlWorld', 'GlSky')})
    look_at('map', lambda: {'Valley': saved(MAP, '.umap') and STAMPS.get(MAP) == '1'})
    return out


def run():
    A = asked(); gone = {what: sorted(n for n, there in d.items() if not there) for what, d in A.items()}; gone = {w: g for w, g in gone.items() if g}
    path = keep_report(ready=not gone, missing=gone, counted={w: [sum(d.values()), len(d)] for w, d in A.items()})
    say('what is there')
    for w, d in A.items(): say(f'  {w}: {sum(d.values())} of {len(d)}' + (f". Missing: {', '.join(gone[w][:6])}{' ...' if len(gone[w]) > 6 else ''}" if w in gone else ''))
    E = [(k, e) for k, p in REPORT.items() for e in p['errors']]; N = [(k, e) for k, p in REPORT.items() for e in p['notes']]
    for title, L in (('errors of this run', E), ('good to know', N)):
        if L: say(f'{title}: {len(L)}')
        for k, e in L[:40]: say(f'  {k}: {e}')
        if len(L) > 40: say(f'  ... and {len(L) - 40} more in {path}')
    say(f'the whole report: {path}')
    unreal.log('GLACIER LINE READY' if not gone else 'GLACIER LINE NOT READY: ' + ', '.join(f'{len(g)} of {len(A[w])} {w}' for w, g in gone.items()))
