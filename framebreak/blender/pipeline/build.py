"""Build one fighter. usage: build.py <name> [--preview views] [--samples n] [--res w h]"""
import argparse
import importlib
import sys
import time

sys.path.insert(0, __file__.rsplit('/', 1)[0])
import bpy
import numpy as np

import bl
from paths import WORK


def views(center, stature, names, prefix, res, samples, exposure=0.0):
    before = set(bpy.data.objects)
    bl.studio((0, 0, stature * .55))
    rig_ = bl.link(bpy.data.objects.new('Studio rig', None))      # the set turns, the fighter stays put
    for o in set(bpy.data.objects) - before - {rig_}:
        o.parent = rig_
    bl.cycles(res, samples, exposure)
    ang = {'front': 0, 'f34': -35, 'f34r': 35, 'side': -90, 'sider': 90, 'back': 180, 'b34': -145, 'b34r': 145}
    for v in names:
        kind, _, a = v.rpartition('-')
        t = np.radians(ang[a])
        if kind == 'face':
            c, r, l = np.array([0, -.05, center[2] + .055]), 1.3, 95
        elif kind == 'bust':
            c, r, l = np.array([0, -.02, center[2] - .16]), 2.2, 85
        elif kind == 'legs':
            c, r, l = np.array([0, 0, .42]), 3.0, 85
        elif kind == 'hips':
            c, r, l = np.array([0, 0, 1.0]), 2.4, 85
        else:
            c, r, l = np.array([0, 0, stature * .5]), 5.4, 82
        q = c + np.array([r * np.sin(t), -r * np.cos(t), .04 * r])
        bl.camera(q, c, l)
        rig_.rotation_euler = (0, 0, t)
        bl.render(f'{WORK}/{prefix}_{v}.png')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('name')
    ap.add_argument('--preview', default='')
    ap.add_argument('--samples', type=int, default=16)
    ap.add_argument('--res', type=int, nargs=2, default=(560, 700))
    ap.add_argument('--finish', action='store_true', help='bake and export the game asset')
    ap.add_argument('--keep', default='', help='with --finish: groups whose last bake is still good, such as skin,eye,hair')
    ap.add_argument('--load', action='store_true', help='render the last built .blend instead of rebuilding')
    a = ap.parse_args()
    t = time.time()
    if a.load:
        bpy.ops.wm.open_mainfile(filepath=str(WORK / f'{a.name}_raw.blend'))
        bpy.context.scene.render.threads_mode = 'AUTO'
        views(np.array(bpy.context.scene['head']), bpy.context.scene['stature'], a.preview.split(','), a.name, a.res, a.samples)
        sys.exit()
    bl.reset()
    mod = importlib.import_module('fighters.' + a.name)
    f = mod.build()
    if a.finish:
        import finish
        finish.finish(f, keep=a.keep.split(','), **getattr(mod, 'FINISH', {}))
        print('total', time.time() - t)
        sys.exit()
    f.bind_all()
    tris = sum(sum(len(p.vertices) - 2 for p in q['obj'].data.polygons) for q in f.parts)
    print(f'{a.name}: {len(f.parts)} parts, {tris} tris, {len(f.sk.order)} bones, {time.time() - t:.1f}s')
    by = {}
    for q in f.parts:
        n = sum(len(p.vertices) - 2 for p in q['obj'].data.polygons)
        k = q['obj'].name.split('.')[0].rstrip('0123456789 _')
        by[k] = by.get(k, 0) + n
    print(sorted(by.items(), key=lambda x: -x[1])[:16])
    bpy.context.scene['head'], bpy.context.scene['stature'] = f.sk['head']['head'].tolist(), f.spec['stature']
    bpy.ops.wm.save_as_mainfile(filepath=str(WORK / f'{a.name}_raw.blend'), compress=False)
    if a.preview:
        views(f.sk['head']['head'], f.spec['stature'], a.preview.split(','), a.name, a.res, a.samples)
        print('rendered', time.time() - t)
