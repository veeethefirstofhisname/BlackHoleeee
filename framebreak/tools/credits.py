"""List every third-party input the pipeline really uses, with authors from Poly Haven's public API -> docs/ASSETS.md"""
import json
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

R = Path(__file__).resolve().parents[1]
src = json.loads((R / 'blender/pipeline/sources.json').read_text())
code = '\n'.join(p.read_text() for p in (R / 'blender/pipeline').rglob('*.py'))
have = {k: sorted({n for L in src[k].values() for n in L}) for k in src}
used = {k: [n for n in v if re.search(rf"""['"]{re.escape(n)}['"]""", code)] for k, v in have.items()}


def info(n):
    q = urllib.request.Request(f'https://api.polyhaven.com/info/{n}', headers={'User-Agent': 'framebreak-asset-fetch/1.0'})
    d = json.loads(urllib.request.urlopen(q, timeout=30).read())
    return n, d.get('name', n), ', '.join(d.get('authors', {}))


L = ['# Third-party inputs', '', 'Everything below is CC0 unless stated. Nothing here needed attribution, and all of it deserves it. Regenerate with `python3 tools/credits.py`.', '']
for k, t in (('models', 'Poly Haven props, decimated and baked into the workshop'), ('textures', 'Poly Haven surface scans, used in material recipes and tiled in the arena'), ('hdris', 'Poly Haven light references')):
    with ThreadPoolExecutor(8) as ex:
        rows = list(ex.map(info, used[k])) if used[k] else []
    if rows:
        L += [f'## {t}', '', '| Asset | Author |', '| --- | --- |', *[f'| [{b}](https://polyhaven.com/a/{a}) | {c} |' for a, b, c in rows], '']
(R / 'docs/ASSETS.md').write_text('\n'.join(L))
print({k: len(v) for k, v in used.items()}, 'unused downloads', {k: len(have[k]) - len(used[k]) for k in have})
