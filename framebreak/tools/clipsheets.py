"""Adds the title band to clip contact sheets rendered from tools/sheet.html: clipsheets.py <name> <render.png> <clips>"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
root = Path(__file__).resolve().parents[1]
name, src, n = sys.argv[1], sys.argv[2], sys.argv[3]
font = lambda f, s: ImageFont.truetype(str(next(p for p in (root / 'assets' / 'fonts').glob(f + '*'))), s)
im = Image.open(src).convert('RGB')
o = Image.new('RGB', (im.width + 52, im.height + 144), '#1a1614')
d = ImageDraw.Draw(o)
d.text((26, 20), f'THE {name.upper()}', font=font('anton', 64), fill='#efe4cb')
d.text((o.width - 26, 58), f'All {n} clips, four moments of each', font=font('barlow-condensed-latin-6', 30), fill='#c9bba0', anchor='ra')
o.paste(im, (26, 118))
o.save(root / 'docs' / 'sheets' / f'{name}_clips.jpg', quality=88)
print(name, o.size)
