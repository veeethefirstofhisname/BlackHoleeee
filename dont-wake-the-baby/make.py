#!/usr/bin/env python3
"""Command line for the film.

  python make.py build                     generate assets, animation and build/film.blend
  python make.py audio                     synthesise build/soundtrack.wav
  python make.py render [workers] [shots]  render the film (resumable), e.g. "render 2 05,07"
  python make.py finish                    grade, encode and mux out/dont_wake_the_baby.mp4
  python make.py all                       every step above, in order
  python make.py pack                      one self-contained .blend with textures and sound inside
  python make.py unreal                    USD stage, soundtrack and import script in one zip for Unreal Engine

  python make.py check                     camera clearance, track geometry and baby safety report
  python make.py still 212 640             render film frame 212 at 640 px wide
  python make.py review 212,330 640        graded stills side by side
  python make.py sheet 0 450 15 480        contact sheet of frames 0..450 step 15

Set DWB_GPU=1 to render on a supported GPU. Set DWB_SCALE=0.5 for a half-size render.
"""
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
BUILD = os.path.join(ROOT, 'build')
BLEND = os.path.join(BUILD, 'film.blend')


def build(cues_only=False):
    import bpy
    from dwb import film, render
    t = time.time()
    fl = film.Film()
    film.export_cues(fl, os.path.join(BUILD, 'cues.npz'))
    if cues_only:
        return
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


FR = os.environ.get('DWB_FRAMES', os.path.join(BUILD, 'frames'))


def worker(threads, shots):
    """Claim small runs of consecutive frames and render whatever is missing."""
    import bpy
    from dwb import render, timeline as TL
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    k = float(os.environ.get('DWB_SCALE', 1))
    for s in TL.SHOTS[:-1]:
        if shots and s.name[:2] not in shots:
            continue
        w, spp, blur = render.SHOTS.get(s.name[:2], render.FAST)
        for a in range(s.f0, s.f1, 12):
            todo = [f for f in range(a, min(a + 12, s.f1)) if not os.path.exists(os.path.join(FR, f'f{f:04d}.png'))]
            if not todo:
                continue
            try:
                with open(os.path.join(FR, f'.claim{a:04d}'), 'x') as c:
                    c.write(str(os.getpid()))
            except FileExistsError:
                continue
            render.setup((int(w * k) // 2 * 2, int(w * k * 9 / 16) // 2 * 2), spp, 'BALANCED', motion_blur=blur, threads=threads)
            if os.environ.get('DWB_GPU'):
                render.use_gpu()
            for f in todo:
                tmp = os.path.join(FR, f'tmp_{os.getpid()}')
                render.still(tmp, f)
                os.replace(tmp + '.png', os.path.join(FR, f'f{f:04d}.png'))


def render_all(workers=2, shots=''):
    """Run several render processes side by side; safe to interrupt and restart.

    Once in thousands of frames Cycles can lock up without failing. A worker that has been silent for far
    longer than its slowest frame is therefore replaced, and its unfinished frames go back in the pool.
    """
    import glob
    import re
    os.makedirs(FR, exist_ok=True)
    claims, logs = os.path.join(FR, '.claim*'), [os.path.join(FR, f'render{i}.log') for i in range(workers)]
    for c in glob.glob(claims) + glob.glob(os.path.join(FR, 'tmp_*')) + logs:
        if os.path.exists(c):
            os.remove(c)
    th = max((os.cpu_count() or 4) // workers + (1 if workers > 1 else 0), 1)

    def start(i):
        with open(logs[i], 'a') as log:
            return subprocess.Popen([sys.executable, __file__, '_worker', str(th), shots], stdout=log, stderr=subprocess.STDOUT)

    def patience(i):
        """Seconds of silence to accept: generous before the first frame, then six times the slowest one."""
        t = [float(x) for x in re.findall(r'^RENDER \S+ ([\d.]+)s', open(logs[i], errors='replace').read(), re.M)]
        return float(os.environ.get('DWB_STALL') or (max(300., 6 * max(t)) if t else 1800.))
    ps, rc = {i: start(i) for i in range(workers)}, [0] * workers
    while ps:
        time.sleep(3)
        for i, p in list(ps.items()):
            if p.poll() is not None:
                rc[i] = p.returncode
                del ps[i]
            elif time.time() - os.path.getmtime(logs[i]) > patience(i):
                p.kill()
                p.wait()
                for c in glob.glob(claims):
                    if open(c).read() == str(p.pid):
                        os.remove(c)
                print(f'worker {i} stalled and was replaced', flush=True)
                ps[i] = start(i)
    print(len(glob.glob(os.path.join(FR, 'f*.png'))), 'frames on disk; worker exit codes', rc)
    return max(rc)


def _grade(a):
    from dwb import post
    f, src, size = a
    return post.frame(src, f, size).tobytes()


def finish(src=FR, out=None, size=(1920, 1080), crf=20, step=1):
    """Grade every frame in parallel and stream it straight into the encoder with the soundtrack."""
    from multiprocessing import Pool
    from dwb import timeline as TL
    out = out or os.path.join(ROOT, 'out', 'dont_wake_the_baby.mp4')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    jobs = []
    for f in range(TL.FRAMES):
        g = f - f % step
        jobs.append((f, os.path.join(src, f'f{g:04d}.png'), size))
    miss = [f for f, p, _ in jobs if f < 1770 and not os.path.exists(p)]
    if miss:
        raise SystemExit(f'{len(miss)} frames missing, first {miss[0]}')
    cmd = ['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{size[0]}x{size[1]}', '-r', '30', '-i', '-', '-i', os.path.join(BUILD, 'soundtrack.wav'),
           '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-crf', str(crf), '-profile:v', 'high', '-colorspace', 'bt709', '-color_primaries', 'bt709',
           '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '320k', '-t', '60', '-movflags', '+faststart', out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with Pool(os.cpu_count()) as pool:
        for b in pool.imap(_grade, jobs, chunksize=4):
            p.stdin.write(b)
    p.stdin.close()
    p.wait()
    print(out, round(os.path.getsize(out) / 1e6, 1), 'MB')


def lighten(step=2. ** -14):
    """Round stored floats to six thousandths of a millimetre, which the file's compressor rewards richly."""
    import bpy
    import numpy as np
    from dwb import bl

    def tidy(col, prop, width, q=step):
        x = np.empty(len(col) * width, np.float32)
        col.foreach_get(prop, x)
        x = np.round(x / q) * q
        col.foreach_set(prop, x.astype(np.float32))
        return x
    for me in bpy.data.meshes:
        tidy(me.vertices, 'co', 3)
        for uv in me.uv_layers:
            tidy(uv.data, 'uv', 2)
    for sk in bpy.data.shape_keys:
        for kb in sk.key_blocks:
            tidy(kb.data, 'co', 3)
    for ob in bpy.data.objects:
        if ob.animation_data and ob.animation_data.action:
            for fc in bl._bag(ob).fcurves:       # linear and stepped keys never read their handles
                co = tidy(fc.keyframe_points, 'co', 2, 2. ** -16)
                fc.keyframe_points.foreach_set('handle_left', co)
                fc.keyframe_points.foreach_set('handle_right', co)


def pack():
    """A copy of the scene to open anywhere: textures and soundtrack inside, ready to play or render."""
    import bpy
    from dwb import render
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    bpy.context.preferences.filepaths.save_version = 0
    sc = bpy.context.scene
    render.setup((1920, 1080), 6, 'BALANCED', motion_blur=True)
    sc.render.filepath = '//render/f####'
    sc.sequence_editor_create().strips.new_sound('Soundtrack', os.path.join(BUILD, 'soundtrack.wav'), 1, 0)
    sc.sync_mode = 'AUDIO_SYNC'
    sc.frame_set(0)
    lighten()
    bpy.ops.file.pack_all()
    out = os.path.join(ROOT, 'out', 'dont_wake_the_baby.blend')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True, copy=True)
    print(out, round(os.path.getsize(out) / 1e6, 1), 'MB')


def unreal():
    """Everything Unreal needs, zipped to carry to the machine that has it. Unzip and follow unreal/README.md."""
    import zipfile
    subprocess.check_call([sys.executable, os.path.join(ROOT, 'unreal', 'export_usd.py')])
    out = os.path.join(ROOT, 'out', 'dont_wake_the_baby_unreal.zip')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for base in ('unreal', os.path.join('build', 'unreal')):
            for d, _, names in os.walk(os.path.join(ROOT, base)):
                for n in names:
                    if not n.endswith('.pyc'):
                        p = os.path.join(d, n)
                        z.write(p, os.path.join('dont-wake-the-baby', os.path.relpath(p, ROOT)))
        z.write(os.path.join(BUILD, 'soundtrack.wav'), 'dont-wake-the-baby/build/soundtrack.wav')
    print(out, round(os.path.getsize(out) / 1e6, 1), 'MB')


def check():
    """Print the production checks; exits non-zero when the baby or a camera is touched."""
    from dwb import checks, film
    fl = film.Film(log=lambda *a: None)
    fl.dressing = film.dressing(fl)
    print('track:', {k: v if isinstance(v, (str, dict, tuple)) else round(float(v), 3) for k, v in fl.st.report.items() if k != 'radius_by_section'})
    from dwb import race
    print('closest racing gap:', race.validate(fl.race))
    s = checks.safety(fl)
    print('closest debris to the head:', s['head'])
    bad = checks.cameras(fl, 3)
    print(len(bad), 'camera frames flagged', bad[:6])
    assert s['head'][0] > 0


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
    elif c == 'cues':
        build(cues_only=True)
    elif c == 'audio':
        from dwb import foley
        foley.mix(os.path.join(BUILD, 'cues.npz'), os.path.join(BUILD, 'soundtrack.wav'))
        print('soundtrack.wav')
    elif c == 'render':
        sys.exit(render_all(int(a[0]) if a else 2, a[1] if len(a) > 1 else ''))
    elif c == '_worker':
        worker(int(a[0]), [x for x in a[1].split(',') if x])
    elif c == 'finish':
        finish()
    elif c == 'pack':
        pack()
    elif c == 'unreal':
        unreal()
    elif c == 'check':
        check()
    elif c == 'all':
        for step in (['build'], ['audio'], ['render'], ['finish']):
            subprocess.check_call([sys.executable, __file__] + step)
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
