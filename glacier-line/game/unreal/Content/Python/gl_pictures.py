"""Step 2, pictures: fetches what is missing, checks it, makes textures of it.
The numbers in the pictures reach the materials as they are: BC7, repeating, no virtual textures, never marked as a normal map."""
import concurrent.futures as cf
import hashlib
import os
import shutil
import struct
import time
import urllib.error
import urllib.request
import zlib

import unreal

from gl_base import *

AGENT, HANDS, TRIES, PAUSE, HOPELESS = 'glacier-line-setup', 8, 4, 3.0, 16      # HOPELESS: when so many failed and not one arrived, the others are not tried any more
FOLDER, GONE = os.path.join(SAVED, 'Pictures'), 'the server has no such picture'
STAND_IN = {True: 'missing_colour', False: 'missing_numbers'}    # a plain grey picture for every one that could not be fetched, so that its material still works


def ending(p):
    e = (p.get('format') or os.path.splitext(p.get('file') or p.get('url', '').split('?')[0])[1]).lower().strip('.'); return {'jpeg': 'jpg', '': 'jpg'}.get(e, e)


def file_of(p): return os.path.join(FOLDER, f"T_{clean(p['id'])}{'_atlas' if p.get('volume') else ''}.{ending(p)}")


def own_file(p): return p.get('path') or os.path.join(GAME, 'looks', p['file'])


def stamp(p): return f"1 {p.get('md5') or (md5(own_file(p)) if own(p) else p.get('url'))} {bool(p.get('srgb'))} {p.get('volume')}{' exact' if p.get('exact') else ''}".lower()


def own(p): return p.get('from') == 'own' or not p.get('url')


# ------------------------------------------------------------------ fetching. Nothing of the editor may be used in here: it runs beside the main thread
def certificates():
    """those of the computer and those that come with the engine: a fresh Windows knows only a few"""
    import ssl
    c = ssl.create_default_context(); f = os.path.join(full(unreal.Paths.engine_content_dir()), 'Certificates', 'ThirdParty', 'cacert.pem')
    if os.path.isfile(f):
        try: c.load_verify_locations(cafile=f)
        except ssl.SSLError as e: note(f'the certificates of the engine could not be read: {e}')
    return c


def fetch(p, to, safe, got, stop):
    """one picture. The answer says what is wrong, nothing if it lies there now with the right md5"""
    want = (p.get('md5') or '').lower(); why = ''
    if os.path.isfile(to) and (want and md5(to) == want or not want): return ''            # left over from a run that was stopped
    for k in range(TRIES):
        if k: time.sleep(PAUSE * k * k)
        if stop: return 'stopped'
        try:
            h = hashlib.md5()
            with urllib.request.urlopen(urllib.request.Request(p['url'], headers={'User-Agent': AGENT}), timeout=60, context=safe) as r, open(to + '.part', 'wb') as w:
                for b in iter(lambda: r.read(1 << 18), b''): w.write(b); h.update(b); got.append(len(b))
            if want and h.hexdigest() != want: why = 'what arrived has the wrong md5'; continue
            os.replace(to + '.part', to); return ''
        except Exception as e:
            why = f'{type(e).__name__}: {e}'
            if isinstance(e, urllib.error.HTTPError) and e.code in (404, 410): return f'{GONE} ({e.code})'      # asking again does not help
    return why or 'nothing arrived'


def fetch_all(P):
    """several pictures at once; returns those that lie there now"""
    os.makedirs(FOLDER, exist_ok=True); good, far = [], []
    for p in P:
        if not own(p): far.append(p); continue
        with care(f"picture {p['id']}"):
            if not os.path.isfile(own_file(p)): raise RuntimeError(f"the file {p.get('file')} is missing in looks")
            shutil.copyfile(own_file(p), file_of(p)); good.append(p)
    if not far: return good
    safe = certificates(); got, stop, bad, come = [], [], 0, 0; began = time.time(); pool = cf.ThreadPoolExecutor(HANDS)
    try:
        with Progress('fetching pictures', len(far)) as bar:
            jobs = {pool.submit(fetch, p, file_of(p), safe, got, stop): p for p in far}
            while jobs:
                for j in cf.wait(jobs, timeout=2, return_when=cf.FIRST_COMPLETED)[0]:
                    p = jobs.pop(j); why = j.result(); bar.step(p['id'], more=f'({sum(got) / 1e6:.0f} MB, {sum(got) / 1e6 / max(time.time() - began, .1):.0f} MB/s)')
                    if why: wrong(f"picture {p['id']} could not be fetched: {why}"); bad += GONE not in why                        # such an answer shows that the internet works
                    else: good.append(p); come += 1
                bar.step(n=0, more=f'({sum(got) / 1e6:.0f} MB)')
                if bad >= HOPELESS and not come and jobs: wrong(f'not one of {bad} pictures arrived, so the other {len(jobs)} were not tried. Is this computer connected to the internet?'); break
    finally: stop.append(True); pool.shutdown(wait=False, cancel_futures=True)
    return good


# ------------------------------------------------------------------ textures
def maker():
    """the old importer for pictures: with it compressing waits until all settings are right. A version of the engine without it chooses one itself, that only takes longer"""
    try: f = unreal.TextureFactory()
    except AttributeError: return None
    for k, v in dict(create_material=False, defer_compression=True, mip_gen_settings=unreal.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP, compression_settings=unreal.TextureCompressionSettings.TC_BC7).items(): f.set_editor_property(k, v)
    return f


def settings(t, srgb, exact=False):
    """exact: the picture is a table (the stars). Every number has to arrive as it is: no compression, no smaller copies, always there"""
    put(t, srgb=bool(srgb), compression_settings=unreal.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP if exact else unreal.TextureCompressionSettings.TC_BC7, mip_gen_settings=unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS if exact else unreal.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP, **(dict(never_stream=True) if exact else {}), lod_group=unreal.TextureGroup.TEXTUREGROUP_WORLD, virtual_texture_streaming=False)
    if isinstance(t, unreal.VolumeTexture): put(t, address_mode=unreal.TextureAddress.TA_WRAP)
    else: put(t, address_x=unreal.TextureAddress.TA_WRAP, address_y=unreal.TextureAddress.TA_WRAP)
    tell(t, defer_compression=False)                      # only now the engine works on the picture, once


def png_size(file):
    with open(file, 'rb') as f: b = f.read(24)
    if b[:8] != b'\x89PNG\r\n\x1a\n': raise RuntimeError('a volume picture has to be a png')
    return struct.unpack('>II', b[16:24])


def volume(p, atlas):
    """a volume picture: its layers lie in the atlas side by side, row after row, starting at the top left (that is how the engine reads them)"""
    w, h, d = p['volume']; x, y = png_size(file_of(p))
    if x % w or y % h or (x // w) * (y // h) != d: raise RuntimeError(f'the atlas has {x} x {y} points, that is not {d} layers of {w} x {h}')
    v = make(picture_asset(p['id']), unreal.VolumeTexture, unreal.VolumeTextureFactory())
    put(v, source2d_texture=atlas, source2d_tile_size_x=w); tell(v, source2d_tile_size_y=h)      # the last message makes the engine cut the atlas, with all three numbers right
    return v


def bring(P, title='pictures'):
    """fetches and imports what is not ready yet. For the pictures of the people as well"""
    todo = []
    for p in P:
        with care(f"picture {p['id']}"):
            a = picture_asset(p['id'])
            if STAMPS.fits(a, stamp(p)): page()['ready'] += 1
            elif not left_out(f"picture {p['id']}", a, stamp(p), 'pictures'): todo.append(p)
    if not todo: return
    good = fetch_all(todo); single = [p for p in good if stops(picture_asset(p['id']), stamp(p))]                       # were in the group that ended the program
    with Progress(title, len(good)) as bar:
        for part in [*groups([p for p in good if p not in single], 8), *[[p] for p in single]]:                        # eight at a time: while the first is saved, the engine compresses the others beside it
            with daring({picture_asset(p['id']): stamp(p) for p in part}): group(part)
            for p in part: bar.step(p['id'])
            STAMPS.save(); tidy()


def group(part):
    """imports some pictures at once"""
    keep, orders = [], []
    for p in part: asset = picture_asset(p['id']) + ('_atlas' if p.get('volume') else ''); orders.append((p, asset, import_task(file_of(p), asset, maker())))
    with care(f"pictures {part[0]['id']} and following"): TOOLS.import_asset_tasks([t for _, _, t in orders])
    for p, asset, t in orders:
        with care(f"picture {p['id']}"):
            a = imported(t, asset, unreal.Texture2D)
            if p.get('volume'):
                put(a, srgb=bool(p.get('srgb')), mip_gen_settings=unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS, compression_settings=unreal.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP); tell(a, defer_compression=False)      # the atlas itself is never drawn: no work for it
                keep.append((p, asset, a)); a = volume(p, a); asset = picture_asset(p['id'])
            settings(a, p.get('srgb'), p.get('exact')); keep.append((p, asset, a))
            if not p.get('exact') and a.get_editor_property('mip_gen_settings') == unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS: note(f"picture {p['id']} got no smaller copies for the distance, so it will flicker far away: its sides have to be powers of two")
    for p, asset, a in keep:
        with care(f"picture {p['id']}"):
            save(a, asset)
            if asset == picture_asset(p['id']):
                STAMPS.set(asset, stamp(p)); page()['made'] += 1
                if p.get('url') and os.path.realpath(file_of(p)).startswith(os.path.realpath(FOLDER) + os.sep):
                    try: os.remove(file_of(p))            # the photographs are about 18 GB, and the asset carries its own copy
                    except OSError: pass


def plain_png(rgba, n=64):
    part = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    return b'\x89PNG\r\n\x1a\n' + part(b'IHDR', struct.pack('>IIBBBBB', n, n, 8, 6, 0, 0, 0)) + part(b'IDAT', zlib.compress((b'\0' + bytes(rgba) * n) * n)) + part(b'IEND', b'')


def stand_ins():
    os.makedirs(os.path.join(FOLDER, 'made'), exist_ok=True); P = []
    for srgb, key in STAND_IN.items():
        f = os.path.join(FOLDER, 'made', key + '.png')
        with open(f, 'wb') as w: w.write(plain_png((128, 128, 128, 255)))
        P.append(dict(id=key, srgb=srgb, path=f, format='png'))
    return P


def run():
    P = picture_list(); names = [picture_asset(p['id']) for p in P]
    for n in {n for n in names if names.count(n) > 1}: wrong(f'two pictures want the same name {n}')
    bring(stand_ins() + P)
