#!/usr/bin/env python3
"""Command line for the film.

  python make.py build                     generate assets, animation and build/film.blend
  python make.py still 212 640             render film frame 212 at 640 px wide
  python make.py sheet 0 450 15 480        contact sheet of frames 0..450 step 15
"""
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
BUILD = os.path.join(ROOT, 'build')
BLEND = os.path.join(BUILD, 'film.blend')


def build():
    import bpy
    from dwb import film, render
    t = time.time()
    fl = film.Film()
    fl.bake()
    render.setup()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=BLEND, compress=False)
    print(f'built {BLEND} in {time.time() - t:.1f}s, {len(bpy.data.objects)} objects')


def frames(todo, width, spp, out, threads=0, blur=False, exr=False, quality='BALANCED'):
    import bpy
    from dwb import render
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    render.setup((width, width * 9 // 16), spp, quality, threads=threads, motion_blur=blur, exr=exr)
    os.makedirs(out, exist_ok=True)
    for f in todo:
        render.still(os.path.join(out, f'f{f:04d}'), f)


def review(todo, width=640, cols=3, name='review', spp=4):
    """Graded, motion-blurred stills laid out side by side."""
    from PIL import Image, ImageDraw
    from dwb import post
    out = os.path.join(BUILD, 'review')
    ps = [subprocess.Popen([sys.executable, __file__, '_frames', ','.join(map(str, todo[i::4])), str(width), str(spp), out, '1', 'blur'], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE) for i in range(min(4, len(todo)))]
    for p in ps:
        e = p.communicate()[1].decode()
        if p.returncode:
            print(e[-1500:])
    h = width * 9 // 16
    im = Image.new('RGB', (cols * width, (len(todo) + cols - 1) // cols * h))
    d = ImageDraw.Draw(im)
    for i, f in enumerate(todo):
        x, y = (i % cols) * width, (i // cols) * h
        im.paste(Image.fromarray(post.frame(os.path.join(out, f'f{f:04d}.png'), f, (width, h))), (x, y))
        d.text((x + 6, y + 4), f'{f}  {f / 30:.2f}s', fill=(255, 255, 0))
    q = os.path.join(BUILD, name + '.png')
    im.save(q)
    print(q)


def preview(width=480, spp=2, step=1, procs=4):
    """Fast ungraded pass over every frame, for timing and motion checks."""
    out = os.path.join(BUILD, f'pv{width}')
    todo = [f for f in range(0, 1770, step) if not os.path.exists(os.path.join(out, f'f{f:04d}.png'))]
    n = len(todo) // procs + 1
    ps = [subprocess.Popen([sys.executable, __file__, '_frames', ','.join(map(str, todo[i * n:(i + 1) * n])), str(width), str(spp), out, '1'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) for i in range(procs) if todo[i * n:(i + 1) * n]]
    for p in ps:
        p.wait()
    print(len(os.listdir(out)), 'preview frames')


def sheet(a, b, step, width, cols=5, procs=4, name='sheet'):
    from PIL import Image, ImageDraw
    todo = list(range(a, b, step))
    out = os.path.join(BUILD, 'preview')
    ps = [subprocess.Popen([sys.executable, __file__, '_frames', ','.join(map(str, todo[i::procs])), str(width), '4', out, '1'], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
          for i in range(min(procs, len(todo)))]
    for p in ps:
        e = p.communicate()[1].decode()
        if p.returncode:
            print(e[-1500:])
    h = width * 9 // 16
    rows = (len(todo) + cols - 1) // cols
    im = Image.new('RGB', (cols * width, rows * h))
    d = ImageDraw.Draw(im)
    for i, f in enumerate(todo):
        p = os.path.join(out, f'f{f:04d}.png')
        if os.path.exists(p):
            im.paste(Image.open(p).convert('RGB'), ((i % cols) * width, (i // cols) * h))
            d.text(((i % cols) * width + 6, (i // cols) * h + 4), str(f), fill=(255, 255, 0))
    q = os.path.join(BUILD, name + '.png')
    im.save(q)
    print(q)


if __name__ == '__main__':
    c, a = (sys.argv[1] if len(sys.argv) > 1 else 'help'), sys.argv[2:]
    if c == 'build':
        build()
    elif c == 'still':
        frames([int(x) for x in a[0].split(',')], int(a[1]) if len(a) > 1 else 960, int(a[2]) if len(a) > 2 else 8, os.path.join(BUILD, 'stills'), blur=True)
    elif c == '_frames':
        frames([int(x) for x in a[0].split(',')], int(a[1]), int(a[2]), a[3], int(a[4]), blur='blur' in a, quality='FAST')
    elif c == 'review':
        review([int(x) for x in a[0].split(',')], *[int(x) for x in a[1:3]], *(a[3:4]))
    elif c == 'preview':
        preview(*[int(x) for x in a[:3]])
    elif c == 'sheet':
        sheet(*[int(x) for x in a[:4]], *([int(a[4])] if len(a) > 4 else []))
    else:
        print(__doc__)
