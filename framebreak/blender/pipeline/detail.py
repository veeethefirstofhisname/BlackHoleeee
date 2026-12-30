"""Tiling micro-surface sheet and effects atlas, synthesised with numpy. Everything wraps seamlessly."""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from art import Brush, noise
from paths import ASSETS, WORK

N = 512
OUT = ASSETS / 'textures'
OUT.mkdir(exist_ok=True)
rng = np.random.default_rng(1)


def wrap_noise(freq, seed, octaves=5, gain=.55, aniso=(1, 1)):
    """Periodic value noise built in the frequency domain."""
    r = np.random.default_rng(seed)
    out = np.zeros((N, N))
    a = 1.0
    for o in range(octaves):
        fx, fy = int(freq * aniso[0] * 2 ** o), int(freq * aniso[1] * 2 ** o)
        fx, fy = max(1, min(fx, N // 2)), max(1, min(fy, N // 2))
        g = r.uniform(-1, 1, (fy, fx))
        X, Y = np.arange(N) * fx / N, np.arange(N) * fy / N
        xi, yi = X.astype(int), Y.astype(int)
        u, v = X - xi, Y - yi
        u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
        G = lambda j, i: g[np.ix_(j % fy, i % fx)]
        out += a * ((G(yi, xi) * (1 - u) + G(yi, xi + 1) * u) * (1 - v)[:, None] + (G(yi + 1, xi) * (1 - u) + G(yi + 1, xi + 1) * u) * v[:, None])
        a *= gain
    return out / (2 - gain ** (octaves - 1) * 1.0)


def normal(h, k):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k
    z = np.ones_like(h)
    l = np.sqrt(dx * dx + dy * dy + 1)
    return -dx / l, dy / l


def cells(n, seed, mode='edge'):
    r = np.random.default_rng(seed)
    p = r.uniform(0, 1, (n, 2))
    from scipy.spatial import cKDTree
    q = np.concatenate([p + [i, j] for i in (-1, 0, 1) for j in (-1, 0, 1)])
    yy, xx = np.mgrid[0:N, 0:N] / N
    d, _ = cKDTree(q).query(np.stack([xx.ravel(), yy.ravel()], 1), k=2)
    d = d * math.sqrt(n)
    return (d[:, 1] - d[:, 0]).reshape(N, N) if mode == 'edge' else d[:, 0].reshape(N, N)


yy, xx = np.mgrid[0:N, 0:N] / N
W = lambda f, x: np.sin(2 * np.pi * f * x)


def weave(n, seed, fuzz=.25):
    c = (np.floor(xx * n) + np.floor(yy * n)) % 2
    u, v = np.abs(W(n / 2, xx)), np.abs(W(n / 2, yy))
    h = np.where(c > .5, u ** .6 * (.75 + .25 * v), v ** .6 * (.75 + .25 * u))
    return h + fuzz * wrap_noise(64, seed, 3, .6)


def fingerprint():
    """Overlapping thumb whorls pressed into clay at random angles."""
    h = .25 * wrap_noise(6, 3, 4)
    r = np.random.default_rng(9)
    for _ in range(11):
        cx, cy, a, s = r.uniform(0, 1), r.uniform(0, 1), r.uniform(0, 6.28), r.uniform(.11, .17)
        X, Y = (xx - cx + .5) % 1 - .5, (yy - cy + .5) % 1 - .5
        u, v = X * math.cos(a) + Y * math.sin(a), -X * math.sin(a) + Y * math.cos(a)
        rad = np.sqrt((u * 1.25) ** 2 + v ** 2)
        whorl = np.sin(2 * np.pi * (rad * 78 + .55 * np.sin(np.arctan2(v, u) * 2 + rad * 30) + 1.3 * wrap_noise(5, 40 + _, 2)))
        m = np.clip(1.15 - (rad / s) ** 2, 0, 1)
        h = h * (1 - m * .7) + m * (.28 * whorl - .55 * m)
    return h


layers = {
    'none': np.zeros((N, N)),
    'weave': weave(48, 1), 'linen': weave(30, 2, .45) + .25 * wrap_noise(3, 5, 3, .5, (1, 14)),
    'leather': np.clip(cells(620, 4), 0, .5) * 1.5 + .25 * cells(90, 5) * .6 + .25 * wrap_noise(40, 6, 3),
    'metal': .55 * wrap_noise(3, 7, 5, .75, (1, 90)) + .15 * wrap_noise(30, 8, 3),
    'skin': np.clip(cells(1500, 9), 0, .55) * .9 + .35 * wrap_noise(70, 10, 3) - .8 * np.clip(.22 - cells(700, 11, 'near'), 0, 1),
    'hair': .8 * wrap_noise(5, 12, 5, .7, (1, 60)),
    'clay': fingerprint(),
    'silk': .45 * W(96, xx + yy * .5) + .30 * wrap_noise(4, 14, 3, .5, (1, 30)),
    'rubber': np.clip(cells(420, 15, 'near'), 0, .5) * .8 + .2 * wrap_noise(40, 16, 3),
}
strength = dict(none=0, weave=1.6, linen=1.9, leather=2.2, metal=1.5, skin=1.5, hair=2.4, clay=2.4, silk=.9, rubber=1.4)
sheet = np.zeros((N * len(layers), N, 3), np.uint8)
for i, (k, h) in enumerate(layers.items()):
    nx, ny = normal(h, strength[k])
    c = np.clip((h - h.min()) / max(np.ptp(h), 1e-6), 0, 1)
    sheet[i * N:(i + 1) * N] = (np.stack([nx * .5 + .5, ny * .5 + .5, c], -1) * 255).round()
Image.fromarray(sheet).save(OUT / 'detail.webp', quality=92, method=6)

# ---------------------------------------------------------------- effects atlas: 8 x 8 cells of 256 px, white on alpha
C, A = 256, 8
atlas = np.zeros((C * A, C * A), np.float32)
gy, gx = (np.mgrid[0:C, 0:C] - C / 2 + .5) / (C / 2)
rad, ang = np.hypot(gx, gy), np.arctan2(gy, gx)


def cell(i, a):
    y, x = divmod(i, A)
    edge = np.clip((1 - np.maximum(np.abs(gx), np.abs(gy))) * 14, 0, 1)
    atlas[y * C:(y + 1) * C, x * C:(x + 1) * C] = np.clip(a, 0, 1) * edge


for k in range(8):                                          # 0-7 ink splats
    r = np.random.default_rng(100 + k)
    im = Image.new('L', (C * 2, C * 2), 0)
    d = ImageDraw.Draw(im)
    c = C
    n = 90
    rr = 92 + 46 * np.abs(np.convolve(np.tile(r.normal(0, 1, n), 3), np.ones(5) / 5, 'same')[n:2 * n]) + r.uniform(-8, 8, n)
    d.polygon([(c + q * math.cos(2 * math.pi * i / n), c + q * math.sin(2 * math.pi * i / n)) for i, q in enumerate(rr)], fill=255)
    for _ in range(26):
        a, L, w = r.uniform(0, 6.28), r.uniform(110, 232), r.uniform(2, 11)
        d.line([c + 60 * math.cos(a), c + 60 * math.sin(a), c + L * math.cos(a), c + L * math.sin(a)], fill=255, width=int(w * .6) + 1)
        d.ellipse([c + L * math.cos(a) - w, c + L * math.sin(a) - w, c + L * math.cos(a) + w, c + L * math.sin(a) + w], fill=255)
    for _ in range(40):
        a, L, w = r.uniform(0, 6.28), r.uniform(120, 245), r.uniform(1, 6)
        d.ellipse([c + L * math.cos(a) - w, c + L * math.sin(a) - w, c + L * math.cos(a) + w, c + L * math.sin(a) + w], fill=255)
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(1.4)).resize((C, C), Image.LANCZOS)) / 255.0
    cell(k, a * (.86 + .3 * noise(C, C, 22, k)))
for k in range(4):                                          # 8-11 dry brush strokes, left to right
    b = Brush(C * 3, C, 60 + k)
    b.stroke([(20, C * .55), (C, C * (.42 + .05 * k)), (C * 2, C * .5), (C * 3 - 16, C * (.55 - .04 * k))], [30, 150 + 14 * k, 170, 150, 90], .95, .75, 230)
    cell(8 + k, np.asarray(Image.fromarray((np.clip(b.ink, 0, 1) * 255).astype(np.uint8)).resize((C, C), Image.LANCZOS)) / 255.0)
for k in range(8):                                          # 12-19 smoke and dust
    n = noise(C, C, 90, 200 + k, 5)
    cell(12 + k, np.clip((1 - rad * (1.22 + .16 * np.sin(ang * 3 + k))) * 1.6, 0, 1) ** 1.3 * np.clip((n - .22) * 2.0, 0, 1))
cell(20, np.exp(-(gy * 16) ** 2) * np.clip(1 - np.abs(gx), 0, 1) ** .7)                       # streak
cell(21, np.exp(-(rad * 2.6) ** 2) + .6 * np.exp(-(rad * 9) ** 2))                            # soft glow
cell(22, np.exp(-((rad - .80) * 15) ** 2) * (.7 + .3 * np.sin(ang * 5)))                      # ring
star = np.maximum(np.exp(-(gy * 26) ** 2 - (gx * 1.6) ** 2), np.exp(-(gx * 26) ** 2 - (gy * 1.6) ** 2))
cell(23, np.maximum(star, np.exp(-(rad * 6) ** 2)))                                           # glint
for k in range(4):                                          # 24-27 droplets with a lit rim and a bright caustic
    s = .62 + .1 * k
    e = np.hypot(gx / s, (gy + .12 * gx) / (s * (.8 + .1 * k)))
    cell(24 + k, np.clip((1 - e) * 9, 0, 1) * (.32 + .55 * e ** 3) + 1.0 * np.exp(-((gx + .20) ** 2 + (gy + .24) ** 2) * 60) + .5 * np.exp(-((gx - .22) ** 2 + (gy - .26) ** 2) * 18) * (e < 1))
for k in range(4):                                          # 28-31 clay chips
    r = np.random.default_rng(300 + k)
    im = Image.new('L', (C, C), 0)
    n = 9
    P = [(C / 2 + r.uniform(60, 104) * math.cos(6.283 * i / n), C / 2 + r.uniform(50, 100) * math.sin(6.283 * i / n)) for i in range(n)]
    ImageDraw.Draw(im).polygon(P, fill=255)
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(1.2))) / 255.0
    cell(28 + k, a * (.55 + .30 * gx * -1 + .30 * gy * -1 + .25 * noise(C, C, 26, 310 + k)))
for k in range(4):                                          # 32-35 splash crowns: a thrown sheet of water that tears into fingers
    r = np.random.default_rng(400 + k)
    bx, by = gx * 1.02, .86 - gy
    th, rr = np.arctan2(bx, np.maximum(by, 1e-4)), np.hypot(bx, by) / 1.72
    t = np.clip((th + 1.22) / 2.44, 0, 1)
    tips = np.sort(np.linspace(.05, .95, 10) + r.uniform(-.035, .035, 10))
    low = np.interp(t, np.linspace(0, 1, 9), r.uniform(.40, .58, 9)) * (1 - .30 * np.abs(2 * t - 1) ** 2.4)
    hi = r.uniform(.10, .36, 10)
    R = low + sum(h * np.exp(-((t - c) * 34) ** 2) for h, c in zip(hi, tips))
    side = np.clip((1.22 - np.abs(th)) * 9, 0, 1) * (by > 0)
    veil = np.clip((R - rr) * 26, 0, 1) * side
    vein = .30 + .70 * np.clip(noise(C, C, 30, 410 + k, 3)[(np.clip(rr, 0, .99) * 90).astype(int), (t * 255).astype(int)] * 1.5 - .25, 0, 1)
    a = veil * (.10 + .62 * np.clip(rr / R, 0, 1) ** 2.2) * vein * np.clip(rr * 9, 0, 1)
    a = np.maximum(a, .95 * np.exp(-((rr - R) * 42) ** 2) * side)
    for c, h in zip(tips, hi):
        an = c * 2.44 - 1.22
        for q in range(r.integers(1, 4)):
            q = np.interp(c, t[-1], low[-1]) + h + .05 + .07 * q + r.uniform(0, .05)
            x0, y0, w = math.sin(an) * q * 1.72 / 1.02, .86 - math.cos(an) * q * 1.72, r.uniform(.016, .042)
            e = np.hypot(gx - x0, gy - y0) / w
            a = np.maximum(a, np.clip((1 - e) * 5, 0, 1) * (.45 + .55 * np.exp(-((gx - x0 + w * .3) ** 2 + (gy - y0 + w * .3) ** 2) / (w * .45) ** 2)))
    cell(32 + k, a)
crack = np.zeros((C, C))
im = Image.new('L', (C * 2, C * 2), 0)
d = ImageDraw.Draw(im)
r = np.random.default_rng(7)
for i in range(13):                                         # 36 radial crack decal
    a, p = 6.283 * i / 13 + r.uniform(-.2, .2), (C, C)
    for s in range(6):
        q = (p[0] + r.uniform(22, 44) * math.cos(a), p[1] + r.uniform(22, 44) * math.sin(a))
        d.line([p, q], fill=255, width=max(1, 8 - s))
        a += r.uniform(-.55, .55)
        p = q
cell(36, np.asarray(im.filter(ImageFilter.GaussianBlur(1)).resize((C, C), Image.LANCZOS)) / 255.0)
cell(37, np.clip((1 - rad) * 5, 0, 1) * np.clip(noise(C, C, 70, 501, 4) * 1.6 - .25, 0, 1))   # wet patch
cell(38, np.clip(1 - rad, 0, 1) ** 2)                                                         # contact shadow
cell(39, np.exp(-((rad - .62) * 8) ** 2) * np.clip(noise(C, C, 40, 502, 3) * 2 - .5, 0, 1))   # dust ring
a8 = (atlas * 255).round().astype(np.uint8)
Image.merge('RGBA', [Image.fromarray(np.full_like(a8, 255))] * 3 + [Image.fromarray(a8)]).save(OUT / 'fx.webp', quality=90, method=6, exact=True)

# long seamless ribbon textures: ink bristles and water filaments (u along, v across)
b = Brush(2048, 256, 77)
b.stroke([(4, 128), (2044, 128)], 236, 9.0, .55, 520)
ink = np.clip(b.ink, 0, 1) * (.80 + .3 * noise(2048, 256, 18, 78, 3))
Y = np.abs(np.linspace(-1, 1, 256))[:, None]
ink *= np.clip((1.02 - Y) * 7, 0, 1)
X2, Y2 = np.meshgrid(np.arange(2048) / 2048, np.linspace(-1, 1, 256))
fil = sum(np.exp(-((Y2 - .82 * np.sin(2 * np.pi * (f * X2 + p)) * a_) * w) ** 2) for f, p, a_, w in ((2, .1, .7, 16), (3, .4, .5, 22), (1, .75, .9, 12), (4, .2, .35, 26), (2, .62, .85, 30), (5, .9, .2, 34)))
Image.fromarray((np.stack([ink, np.clip(fil, 0, 1), np.clip((1 - np.abs(Y2)) * 1.4, 0, 1)], -1) * 255).astype(np.uint8)).save(OUT / 'ribbon.webp', quality=90, method=6)
print('detail ok')
