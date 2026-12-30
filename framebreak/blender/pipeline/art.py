"""Painted 2D art used on the set: scrolls, posters, labels, the film leader and stage chart. All original, drawn with PIL/numpy."""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from paths import WORK

OUT = WORK / 'art'
OUT.mkdir(exist_ok=True)
FONTS = WORK / 'fonts'


def font(name, size):
    return ImageFont.truetype(str(FONTS / f'{name}.ttf'), size)


def noise(w, h, scale, seed, octaves=4):
    r = np.random.default_rng(seed)
    a = np.zeros((h, w))
    amp = 1.0
    for o in range(octaves):
        n = r.uniform(0, 1, (max(2, int(h / scale * 2 ** o)) + 1, max(2, int(w / scale * 2 ** o)) + 1))
        a += amp * np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)) / 255
        amp *= .5
    return a / (2 - 2 ** (1 - octaves))


def paper(w, h, base=(214, 200, 170), seed=0):
    n, f = noise(w, h, 300, seed), noise(w, h, 5, seed + 1, 2)
    a = np.array(base)[None, None] * (.80 + .22 * n[..., None] + .10 * f[..., None])
    e = np.minimum(np.minimum(*np.mgrid[0:h, 0:w]), np.minimum(h - 1 - np.mgrid[0:h, 0:w][0], w - 1 - np.mgrid[0:h, 0:w][1]))
    a *= (1 - .35 * np.exp(-e / 40.0))[..., None]
    return np.clip(a, 0, 255)


class Brush:
    """Dry-bristle brush: hundreds of hairs that run out of ink along the stroke."""

    def __init__(self, w, h, seed=0):
        self.ink = np.zeros((h, w))
        self.r = np.random.default_rng(seed)
        self.w, self.h = w, h

    def stroke(self, pts, width, load=1.0, dry=.6, hairs=None):
        P = np.array(pts, float)
        d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        n = int(d[-1] / 1.2) + 2
        t = np.linspace(0, d[-1], n)
        x, y = np.interp(t, d, P[:, 0]), np.interp(t, d, P[:, 1])
        k = 9
        for a in (x, y):
            pad = np.pad(a, k, mode='edge')
            a[:] = np.convolve(pad, np.ones(2 * k + 1) / (2 * k + 1), 'valid')
        tx, ty = np.gradient(x), np.gradient(y)
        L = np.maximum(np.hypot(tx, ty), 1e-6)
        nx, ny = -ty / L, tx / L
        W = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(np.atleast_1d(width))), np.atleast_1d(width)) if np.ndim(width) else np.full(n, float(width))
        press = np.minimum(1, np.linspace(0, 1, n) / .03) * np.minimum(1, (1 - np.linspace(0, 1, n)) / .05)
        img = Image.new('L', (self.w, self.h), 0)
        dr = ImageDraw.Draw(img)
        H = hairs or int(np.max(W) * 1.1) + 6
        for i in range(H):
            o = self.r.uniform(-1, 1)
            life = load * self.r.uniform(.35, 1.4) / max(.05, dry)
            wob = self.r.normal(0, .02, n).cumsum() * .02
            s = np.linspace(0, 1, n)
            on = (s < life * 1.0) & (self.r.uniform(0, 1, n) > dry * .25 * s)
            q = o + wob
            X, Y = x + nx * q * W * press * .5, y + ny * q * W * press * .5
            v = int(self.r.uniform(110, 255))
            for j in range(0, n - 4, 3):
                if on[j]:
                    dr.line([X[j], Y[j], X[j + 4 if j + 4 < n else -1], Y[j + 4 if j + 4 < n else -1]], fill=v, width=2 if W[j] < 30 else 3)
        self.ink = np.maximum(self.ink, np.asarray(img) / 255.0)

    def wash(self, x, y, r, v=.35, seed=0):
        yy, xx = np.mgrid[0:self.h, 0:self.w]
        n = noise(self.w, self.h, r * .8, seed)
        d = np.hypot(xx - x, yy - y) / r + (n - .5) * .9
        self.ink = np.maximum(self.ink, np.clip(1 - d, 0, 1) ** .5 * v)

    def on(self, base, color=(18, 15, 17)):
        a = np.clip(self.ink, 0, 1)[..., None]
        return base * (1 - a) + np.array(color)[None, None] * a


def scrolls():
    """Six ink paintings, one per hanging sheet."""
    W, H = 640, 1280
    out = []

    def save(name, a, seal=(470, 1130)):
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
        d = ImageDraw.Draw(im)
        x, y = seal
        d.rounded_rectangle([x, y, x + 74, y + 74], 8, fill=(150, 28, 30))
        d.line([(x + 18, y + 56), (x + 18, y + 18), (x + 56, y + 18)], fill=(230, 205, 180), width=8)
        d.line([(x + 34, y + 58), (x + 58, y + 36)], fill=(230, 205, 180), width=8)
        p = OUT / name
        im.save(p)
        out.append(p)
    b = Brush(W, H, 1)                                     # circle in one breath
    a = np.linspace(-1.9, 4.0, 90)
    b.stroke([(320 + 205 * math.cos(t), 540 + 215 * math.sin(t)) for t in a], [70, 88, 64, 40, 26], 1.0, .85)
    save('scroll_0.png', b.on(paper(W, H, seed=3)))
    b = Brush(W, H, 2)                                     # bamboo in wind
    for x, lean, w in ((190, 60, 34), (330, 95, 26), (470, 130, 20)):
        for k in range(6):
            y0 = 1240 - k * 205
            b.stroke([(x + lean * k / 6, y0), (x + lean * (k + .92) / 6, y0 - 186)], [w, w * .82, w], 1.2, .4)
    r = np.random.default_rng(4)
    for _ in range(34):
        x, y = r.uniform(180, 600), r.uniform(90, 720)
        L = r.uniform(90, 170)
        b.stroke([(x, y), (x + L * .5, y + L * .22), (x + L, y + L * .52)], [3, 22, 2], 1.1, .3)
    save('scroll_1.png', b.on(paper(W, H, seed=5)), (70, 1150))
    b = Brush(W, H, 3)                                     # mountains above mist
    for k, (y, v) in enumerate(((420, .28), (560, .45), (740, .85))):
        x = np.linspace(-20, 660, 26)
        rr = np.random.default_rng(20 + k)
        ys = y - 170 * np.abs(np.sin(x / 130 + k * 1.7)) - rr.uniform(0, 40, 26)
        b.stroke(list(zip(x, ys)), [16 + 10 * k], 1.4, .35)
        for i in range(0, 25, 2):
            b.stroke([(x[i], ys[i]), (x[i] + rr.uniform(-24, 24), ys[i] + rr.uniform(70, 150))], [12, 26, 4], v, 1.0)
    b.wash(320, 960, 190, .22, 6)
    save('scroll_2.png', b.on(paper(W, H, seed=7)), (490, 90))
    b = Brush(W, H, 4)                                     # a wave about to break
    for k in range(7):
        t = np.linspace(0, 1, 40)
        cx, cy, R = 330, 700, 300 - 34 * k
        ang = 2.7 + t * (3.5 + .1 * k)
        b.stroke([(cx + R * (1 - .45 * q) * math.cos(g), cy + R * (1 - .45 * q) * math.sin(g)) for q, g in zip(t, ang)], [34 - 3 * k, 20, 6], 1.0, .7)
    save('scroll_3.png', b.on(paper(W, H, seed=9), (22, 34, 52)), (80, 100))
    b = Brush(W, H, 5)                                     # dragon: one long body, spine strokes, whiskers
    t = np.linspace(0, 1, 120)
    X, Y = 320 + 190 * np.sin(t * 9.0) * (1 - .15 * t), 1160 - 980 * t
    b.stroke(list(zip(X, Y)), [10, 52, 76, 84, 70, 60], 1.6, .45)
    for i in range(6, 114, 5):
        n = np.array([-(Y[i + 1] - Y[i - 1]), X[i + 1] - X[i - 1]])
        n = n / np.linalg.norm(n)
        b.stroke([(X[i] + n[0] * 26, Y[i] + n[1] * 26), (X[i] + n[0] * 64, Y[i] + n[1] * 64 - 14)], [14, 3], 1, .4)
    hx, hy = X[-1], Y[-1]
    b.stroke([(hx, hy), (hx - 60, hy - 30), (hx - 130, hy + 6)], [66, 58, 20], 1.5, .4)
    for s in (-1, 1):
        b.stroke([(hx - 100, hy - 10), (hx - 190, hy - 60 * s), (hx - 250, hy - 20 * s), (hx - 285, hy - 90 * s)], [9, 6, 2], 1.3, .2)
        b.stroke([(hx - 10, hy - 26), (hx + 40, hy - 90), (hx + 90 * (1 if s > 0 else .3), hy - 120)], [16, 9, 2], 1.3, .2)
    save('scroll_4.png', b.on(paper(W, H, seed=11)), (500, 1140))
    b = Brush(W, H, 6)                                     # crane: five strokes
    b.stroke([(120, 520), (260, 430), (420, 470), (560, 380)], [18, 90, 60, 8], 1.3, .8)
    b.stroke([(330, 470), (300, 640), (360, 760), (330, 900)], [40, 24, 16, 6], 1.3, .4)
    b.stroke([(300, 440), (250, 300), (330, 210), (420, 230)], [26, 16, 18, 4], 1.3, .3)
    b.stroke([(330, 880), (300, 1080)], [6, 5], 1.5, .1), b.stroke([(350, 870), (390, 1060)], [6, 5], 1.5, .1)
    save('scroll_5.png', b.on(paper(W, H, seed=13)), (80, 1130))
    return out


def poster(name, title, sub, foot, bg, ink, seed, art):
    W, H = 720, 1040
    im = Image.fromarray(paper(W, H, bg, seed).astype(np.uint8))
    d = ImageDraw.Draw(im)
    art(d, W, H, ink)
    f = font('Anton', 10)
    s = 10
    while d.textlength(title, font=font('Anton', s + 4)) < W - 90 and s < 230:
        s += 4
    f = font('Anton', s)
    d.text((W / 2, 70), title, font=f, fill=ink, anchor='mt')
    d.rectangle([44, H - 190, W - 44, H - 182], fill=ink)
    d.text((W / 2, H - 172), sub, font=font('Bebas', 58), fill=ink, anchor='mt')
    d.text((W / 2, H - 100), foot, font=font('BarlowC', 34), fill=ink, anchor='mt')
    a = np.asarray(im).astype(float)
    n, m = noise(W, H, 14, seed + 5, 3), noise(W, H, 160, seed + 6)
    wear = np.clip((n - .60) * 7, 0, 1)[..., None] * .55
    a = a * (1 - wear) + paper(W, H, (196, 184, 158), seed + 9) * wear
    for x in (W // 2, ):
        a[:, x - 1:x + 2] *= .86
    a[H // 2 - 1:H // 2 + 2] *= .86
    a *= (.78 + .34 * m)[..., None]
    p = OUT / name
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(p)
    return p


def posters():
    def glove(d, W, H, ink):
        d.ellipse([170, 330, 560, 720], fill=ink); d.rounded_rectangle([240, 640, 520, 820], 30, fill=ink); d.ellipse([110, 480, 300, 690], fill=ink)
        d.arc([210, 380, 520, 690], 200, 330, fill=(222, 206, 170), width=14); d.rectangle([240, 740, 520, 756], fill=(222, 206, 170))

    def strip(d, W, H, ink):
        for k in range(4):
            y = 270 + k * 140
            d.rectangle([190, y, 530, y + 122], fill=ink)
            for q in range(5):
                d.rectangle([202 + 0 * q, y + 8 + q * 23, 220, y + 20 + q * 23], fill=(222, 206, 170)); d.rectangle([500, y + 8 + q * 23, 518, y + 20 + q * 23], fill=(222, 206, 170))
            a = -1.9 + k * .9
            cx, cy = 360, y + 76
            d.ellipse([cx - 12, y + 14, cx + 12, y + 38], fill=(222, 206, 170))
            d.line([cx, y + 36, cx, cy], fill=(222, 206, 170), width=9)
            d.line([cx, y + 48, cx + 62 * math.cos(a), y + 48 + 34 * math.sin(a)], fill=(222, 206, 170), width=8)
            d.line([cx, cy, cx - 22 + k * 6, y + 114], fill=(222, 206, 170), width=8); d.line([cx, cy, cx + 30 - k * 4, y + 112], fill=(222, 206, 170), width=8)

    def wave(d, W, H, ink):
        for k in range(9):
            y = 330 + k * 52
            d.line([(x, y + 24 * math.sin(x / 46 + k * .8)) for x in range(80, 650, 6)], fill=ink, width=20 - k)
    return [poster('poster_0.png', 'BREAK THE FRAME', 'Saturday night at the workshop', 'No doubles. No second takes.', (205, 176, 128), (112, 22, 20), 31, glove),
            poster('poster_1.png', 'TWELVE A SECOND', 'Pose. Shoot. Move. Repeat.', 'Keep the set still when the red lamp is on', (190, 190, 176), (30, 30, 36), 41, strip),
            poster('poster_2.png', 'HIGH WATER', 'Tank stage, bay four', 'Mind the floor', (176, 200, 200), (16, 62, 92), 51, wave)]


def chart():
    """Animator's field chart painted on the stage: alpha mask of white paint, plus a second channel for red marks."""
    n = 4096
    a = Image.new('L', (n, n), 0)
    b = Image.new('L', (n, n), 0)
    d, e = ImageDraw.Draw(a), ImageDraw.Draw(b)
    c = n / 2
    R = lambda m: m / 5.85 * c
    ring = lambda dr, m, w, v=255: dr.ellipse([c - R(m), c - R(m), c + R(m), c + R(m)], outline=v, width=w)
    ring(d, 5.42, 30), ring(d, 5.25, 7), ring(d, 1.35, 10), ring(d, 2.7, 6, 190), ring(d, 4.05, 6, 190)
    for k in range(360):
        t = math.radians(k)
        L = .22 if k % 30 == 0 else .13 if k % 10 == 0 else .06
        w = 11 if k % 30 == 0 else 5
        d.line([c + R(5.25) * math.cos(t), c + R(5.25) * math.sin(t), c + R(5.25 - L) * math.cos(t), c + R(5.25 - L) * math.sin(t)], fill=255, width=w)
    for k in range(4):
        t = math.radians(k * 90)
        d.line([c + R(.35) * math.cos(t), c + R(.35) * math.sin(t), c + R(4.95) * math.cos(t), c + R(4.95) * math.sin(t)], fill=170, width=5)
    # frame corners of the 1.85 safe area and peg holes
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = c + sx * R(3.3), c + sy * R(1.8)
            d.line([x, y, x - sx * R(.5), y], fill=255, width=13), d.line([x, y, x, y - sy * R(.5)], fill=255, width=13)
    f = font('Bebas', int(R(.42)))
    for k in range(12):
        t = math.radians(k * 30 - 90)
        g = Image.new('L', (int(R(1)), int(R(1))), 0)
        ImageDraw.Draw(g).text((g.width / 2, g.height / 2), str(k + 1), font=f, fill=255, anchor='mm')
        g = g.rotate(-k * 30, resample=Image.BICUBIC)
        a.paste(255, (int(c + R(4.68) * math.cos(t) - g.width / 2), int(c + R(4.68) * math.sin(t) - g.height / 2)), g)
    # tape marks where the performers start
    for s in (-1, 1):
        x = c + s * R(1.35)
        w = R(.16)
        e.line([x - w, c - w, x + w, c + w], fill=255, width=int(R(.05))), e.line([x - w, c + w, x + w, c - w], fill=255, width=int(R(.05)))
    ring(e, 5.56, 26)
    m1, m2 = noise(n, n, 26, 71, 4), noise(n, n, 420, 72, 3)
    wear = np.clip(1.35 - (m1 * .9 + m2 * .75), 0, 1) ** .8
    rr = np.hypot(*(np.mgrid[0:n, 0:n] - c)) / c * 5.85
    wear *= np.clip(.42 + rr / 6.5, 0, 1)
    A = np.asarray(a) / 255.0 * wear
    B = np.asarray(b) / 255.0 * np.clip(wear * 1.25, 0, 1)
    # scuffs and dirt go in the third channel
    sc = Image.new('L', (n, n), 0)
    ds = ImageDraw.Draw(sc)
    r = np.random.default_rng(8)
    for _ in range(900):
        q, t = abs(r.normal(0, 1.9)), r.uniform(0, 6.28)
        x, y, g = c + R(q) * math.cos(t), c + R(q) * math.sin(t), r.uniform(0, 6.28)
        L = R(r.uniform(.08, .5))
        ds.arc([x - L, y - L * r.uniform(.3, 1), x + L, y + L], math.degrees(g), math.degrees(g) + r.uniform(10, 60), fill=int(r.uniform(40, 190)), width=int(r.uniform(2, 9)))
    D = np.asarray(sc.filter(ImageFilter.GaussianBlur(1.2))) / 255.0
    D = np.clip(D * .8 + np.clip(m2 - .55, 0, 1) * 1.2, 0, 1)
    out = Image.fromarray((np.stack([A, B, D], -1) * 255).astype(np.uint8))
    p = OUT / 'chart.png'
    out.save(p)
    return p


def labels():
    """Masking-tape labels and enamel plates for the physical menus."""
    items = {'play': 'PLAY', 'versus': 'VERSUS', 'training': 'TRAINING', 'replay': 'REPLAY', 'options': 'OPTIONS', 'outlaw': 'THE OUTLAW', 'ronin': 'THE RONIN', 'hunter': 'THE HUNTER', 'tempest': 'THE TEMPEST'}
    out = {}
    for i, (k, t) in enumerate(items.items()):
        W, H = 1024, 256
        a = paper(W, H, (206, 192, 156), 90 + i)
        im = Image.fromarray(a.astype(np.uint8))
        d = ImageDraw.Draw(im)
        s = 190
        while d.textlength(t, font=font('Elite', s)) > W - 110:
            s -= 6
        d.text((W / 2, H / 2 + 8), t, font=font('Elite', s), fill=(26, 22, 24), anchor='mm')
        p = OUT / f'label_{k}.png'
        im.save(p)
        out[k] = p
    return out


if __name__ == '__main__':
    import time
    t = time.time()
    scrolls(), posters(), chart(), labels()
    print('art', time.time() - t)
