"""Download the CC0 Poly Haven inputs listed in sources.json (textures, props, HDRIs)."""
import json
import os
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from paths import PH

HEAD = {'User-Agent': 'framebreak-asset-fetch/1.0'}


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=HEAD), timeout=60).read()


def save(url, path):
    path = Path(path)
    if path.exists() and path.stat().st_size:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.part')
    tmp.write_bytes(get(url))
    os.replace(tmp, path)


def one(job):
    kind, res, name = job
    try:
        info = json.loads(get(f'https://api.polyhaven.com/files/{name}'))
        if kind == 'textures':
            for m, out in (('Diffuse', 'diff'), ('nor_gl', 'nor'), ('arm', 'arm'), ('Rough', 'rough'), ('Displacement', 'disp')):
                if m in info and res in info[m]:
                    f = info[m][res]
                    fmt = 'jpg' if 'jpg' in f else 'png'
                    save(f[fmt]['url'], PH / 'textures' / name / f'{out}.{fmt}')
        elif kind == 'hdris':
            f = info['hdri'][res]
            fmt = 'exr' if 'exr' in f else 'hdr'
            save(f[fmt]['url'], PH / 'hdris' / f'{name}.{fmt}')
        else:
            f = info['gltf'][res]['gltf']
            save(f['url'], PH / 'models' / name / f'{name}.gltf')
            for rel, inc in f['include'].items():
                save(inc['url'], PH / 'models' / name / rel)
        return None
    except Exception as e:
        return f'{kind}/{name}: {e!r}'


if __name__ == '__main__':
    src = json.loads((Path(__file__).parent / 'sources.json').read_text())
    only = set(sys.argv[1:])
    jobs = [(k, r, n) for k, v in src.items() for r, ns in v.items() for n in ns if not only or k in only]
    with ThreadPoolExecutor(12) as ex:
        bad = [r for r in ex.map(one, jobs) if r]
    print(len(jobs), 'assets,', len(bad), 'failed')
    print('\n'.join(bad))
