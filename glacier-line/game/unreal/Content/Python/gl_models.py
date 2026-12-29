"""Step 4, models: gives the files below models/ to the importer of the C++ part, many at once (DESIGN, sections 3 and 8)."""
import os
import re

from gl_base import *

_C = os.path.join(PROJECT, 'Source', 'GlacierLineEditor', 'GlImport.cpp'); MAKER = '1'      # Version of the importer: a higher number there makes every mesh again
if os.path.isfile(_C):
    with open(_C, encoding='utf-8') as _f: MAKER = (re.findall(r'constexpr int32 Version = (\d+)', _f.read()) or ['1'])[0]


def importer():
    c = own_class('GlImport')
    if c is None: raise RuntimeError('the C++ part of the project is not there. Build it first (README), then start again')
    c.make_all(AGAIN[0]); return c                        # it has stamps of its own in the meshes: "again" has to reach them too


def bring(F, title='models', most=48, most_size=24e6):
    """F: [(name, file)]. Files whose materials have come in the meantime are made again, because a model keeps the materials that existed when it was made"""
    todo = []
    for name, f in F:
        with care(f'model {name}'):
            a = model_asset(name); k = f'{MAKER} {md5(f)} {sum(saved(look_asset(n)) for n in looks_of(model_head(f)))}'
            if STAMPS.fits(a, k): page()['ready'] += 1
            elif not left_out(f'model {name}', a, k, 'models'): todo.append((name, f, k))
    if not todo: return
    make_them = importer().import_models; left = []

    def go(part):
        """imports one group; returns what is not there afterwards"""
        A = [model_asset(n) for n, _, _ in part]; age = lambda a: os.path.getmtime(on_disk(a)) if saved(a) else 0; old = {a: age(a) for a in A}; count = 0
        for a in A: STAMPS.drop(a)
        with care(f'models {part[0][0]} and following'), daring({a: t[2] for a, t in zip(A, part)}): count = make_them([f for _, f, _ in part], [n for n, _, _ in part]) or 0
        miss = [t for t, a in zip(part, A) if not saved(a) or count < len(part) and age(a) == old[a]]
        for t, a in zip(part, A):
            if t not in miss: STAMPS.set(a, t[2]); USED.add(a); page()['made'] += 1
        STAMPS.save(); tidy(); return miss

    alone = [[t] for t in todo if stops(model_asset(t[0]), t[2])]                             # were in the group that ended the program
    with Progress(title, len(todo)) as bar:
        for part in [*groups([t for t in todo if [t] not in alone], most, lambda t: os.path.getsize(t[1]), most_size), *alone]: left += go(part); bar.step(part[-1][0], len(part))
    for t in left:                                        # once more, each on its own: one broken file must not take its neighbours with it
        if go([t]): wrong(f'model {t[0]} could not be made, the log says why')


def run():
    F = model_files()
    if not F: raise RuntimeError('the folder models is empty')
    bring(F)
