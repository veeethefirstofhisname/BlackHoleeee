"""Shared locations for the FRAMEBREAK Blender pipeline.

Every script is run with the `bpy` module (pip install bpy==5.3.*) or with
`blender --background --python <script>`. Source assets are CC0 downloads that
`fetch_sources.sh` places in FB_SRC; nothing in there is redistributed raw.
"""
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]                      # framebreak/
SRC = Path(os.environ.get('FB_SRC', ROOT / '.sources'))
WORK = Path(os.environ.get('FB_WORK', ROOT / '.work'))
MPFB = SRC / 'mpfb2' / 'src' / 'mpfb' / 'data'
MH = SRC / 'mh'
PH = SRC / 'polyhaven'
ASSETS = ROOT / 'assets'
BLENDS = ROOT / 'blender' / 'scenes'
for p in (WORK, ASSETS, BLENDS):
    p.mkdir(parents=True, exist_ok=True)
