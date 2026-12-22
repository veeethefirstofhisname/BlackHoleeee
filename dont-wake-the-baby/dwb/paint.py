"""2D painting in world units, used for every texture in the film (decals, quilts, wallpaper, rugs)."""
import os
from math import cos, pi, sin, tau

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from . import geo


def rgb(h):
    if isinstance(h, str):
        return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
    return tuple(int(x) for x in h)


class Canvas:
    """Supersampled canvas addressed in world units: x0 is the left edge and y0 the bottom edge."""

    def __init__(self, w, h, x0, x1, y0, y1, bg='#ffffff', ss=2):
        self.w, self.h, self.ss = w, h, ss
        self.W, self.H = w * ss, h * ss
        self.x0, self.x1, self.y0, self.y1 = x0, x1, y0, y1
        self.im = Image.new('RGB', (self.W, self.H), rgb(bg))
        self.d = ImageDraw.Draw(self.im)
        self.k = self.W / abs(x1 - x0)

    def px(self, p):
        p = np.asarray(p, float).reshape(-1, 2)
        return np.stack([(p[:, 0] - self.x0) / (self.x1 - self.x0) * self.W,
                         (1 - (p[:, 1] - self.y0) / (self.y1 - self.y0)) * self.H], 1)

    def poly(self, p, fill):
        self.d.polygon([tuple(q) for q in self.px(p)], fill=rgb(fill))

    def line(self, p, w, fill, closed=False):
        p = np.asarray(p, float)
        if closed:
            p = np.concatenate([p, p[:2]])
        q = [tuple(a) for a in self.px(p)]
        wd = max(int(round(w * self.k)), 1)
        self.d.line(q, fill=rgb(fill), width=wd, joint='curve')
        r = wd / 2
        for x, y in ([q[0], q[-1]] if not closed else []):
            self.d.ellipse([x - r, y - r, x + r, y + r], fill=rgb(fill))

    def disc(self, c, r, fill, ry=None):
        (x, y), = self.px([c])
        a, b = r * self.k, (r if ry is None else ry) * self.k
        self.d.ellipse([x - a, y - b, x + a, y + b], fill=rgb(fill))

    def mask(self, p):
        m = Image.new('L', (self.W, self.H), 0)
        ImageDraw.Draw(m).polygon([tuple(q) for q in self.px(p)], fill=255)
        return m

    def grad(self, p, stops, axis=0):
        """Fill a polygon with a linear gradient; stops are (coordinate, colour)."""
        m = self.mask(p)
        if axis == 0:
            t = self.x0 + (np.arange(self.W) + .5) / self.W * (self.x1 - self.x0)
        else:
            t = self.y1 + (np.arange(self.H) + .5) / self.H * (self.y0 - self.y1)
        s = sorted(stops)
        c = np.stack([np.interp(t, [a for a, _ in s], [rgb(b)[i] for _, b in s]) for i in range(3)], -1)
        c = np.broadcast_to(c[None] if axis == 0 else c[:, None], (self.H, self.W, 3))
        self.im.paste(Image.fromarray(c.astype(np.uint8)), (0, 0), m)
        self.d = ImageDraw.Draw(self.im)

    def digit(self, n, c, h, w, fill, mirror=False, rot=0.):
        for s in DIGITS[str(n)]:
            q = (np.asarray(s, float) - (.5, .8)) * h / 1.6
            if mirror:
                q[:, 0] *= -1
            if rot:
                q = q @ np.array([[cos(rot), sin(rot)], [-sin(rot), cos(rot)]])
            self.line(q + np.asarray(c, float), w, fill)

    def out(self):
        return self.im.resize((self.w, self.h), Image.LANCZOS)


def _arc(cx, cy, rx, ry, a0, a1, n=20):
    a = np.radians(np.linspace(a0, a1, n))
    return list(zip(cx + rx * np.cos(a), cy + ry * np.sin(a)))


DIGITS = {
    '0': [_arc(.5, .8, .42, .8, 0, 360, 40)],
    '1': [[(.18, 1.22), (.55, 1.6), (.55, 0)], [(.2, 0), (.9, 0)]],
    '2': [_arc(.5, 1.18, .42, .42, 160, -40) + [(.05, 0), (.95, 0)]],
    '3': [_arc(.46, 1.2, .42, .4, 150, -90), _arc(.46, .4, .46, .4, 90, -150)],
    '4': [[(.75, 0), (.75, 1.6), (.02, .5), (1., .5)]],
    '5': [[(.9, 1.6), (.16, 1.6), (.1, .86)] + _arc(.47, .5, .45, .5, 125, -140)],
    '7': [[(.02, 1.6), (.95, 1.6), (.36, 0)]],
    '8': [_arc(.5, 1.2, .36, .4, 0, 360, 36), _arc(.5, .4, .44, .4, 0, 360, 36)],
}


def flames(x0, zs, tips, valleys, back):
    """Hot-rod flame outline: sharp licks at the tips and round teardrop valleys."""
    pts = [(x0, zs[0])]
    for i, t in enumerate(tips):
        pts += [t, t]
        if i < len(valleys):
            pts.append(valleys[i])
    pts.append((x0, zs[1]))
    pts += back
    return geo.catmull(np.array(pts), 14, closed=False)


def fbm(w, h, cells, octaves=4, seed=0, tile=True):
    """Tileable value noise in [0, 1]."""
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w))
    amp, tot = 1., 0.
    for o in range(octaves):
        n = int(cells * 2 ** o)
        g = rng.random((n, n))
        x = np.arange(w) / w * n
        y = np.arange(h) / h * n
        xi, yi = x.astype(int), y.astype(int)
        fx, fy = geo.smooth01(x - xi), geo.smooth01(y - yi)
        a = g[np.ix_(yi % n, xi % n)]
        b = g[np.ix_(yi % n, (xi + 1) % n)]
        c = g[np.ix_((yi + 1) % n, xi % n)]
        d = g[np.ix_((yi + 1) % n, (xi + 1) % n)]
        fx, fy = fx[None], fy[:, None]
        out += amp * ((a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy)
        tot += amp
        amp *= .5
    return out / tot


def save(arr, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if isinstance(arr, np.ndarray):
        arr = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    arr.save(path)
    return path


def blur(im, r):
    return im.filter(ImageFilter.GaussianBlur(r))
