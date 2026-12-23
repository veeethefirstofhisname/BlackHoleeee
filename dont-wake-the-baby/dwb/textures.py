"""Painted textures for the set: floorboards, wallpaper, rug, quilt, sheets, window view, pictures."""
import os
from math import cos, pi, sin, tau

import numpy as np
from PIL import Image

from . import bl
from .geo import circle2, heart, lerp, ramp, smooth01, star
from .paint import Canvas, blur, fbm, rgb, save


def _p(n):
    return os.path.join(bl.TEX, n)


def _have(n):
    return os.path.exists(_p(n))


def planks():
    if _have('planks.png'):
        return _p('planks.png')
    W, H = 2048, 2048
    rng = np.random.default_rng(1)
    grain = fbm(W, H, 4, 5, 2)
    fine = np.asarray(Image.fromarray((fbm(W, H, 96, 3, 3)[:H // 14] * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)) / 255.
    grain = np.asarray(Image.fromarray((grain[:H // 5] * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)) / 255.
    out = np.zeros((H, W, 3))
    n = 12
    for i in range(n):
        x0, x1 = i * W // n, (i + 1) * W // n
        cuts = [0] + sorted(rng.integers(200, H - 200, 2).tolist()) + [H]
        for a, b in zip(cuts[:-1], cuts[1:]):
            t = rng.random()
            c = lerp(np.array(rgb('#8a4a24')), np.array(rgb('#b9713a')), t)
            sh = rng.integers(0, H)
            g = np.roll(fine, sh, 0)[a:b, x0:x1] * .55 + np.roll(grain, sh, 0)[a:b, x0:x1] * .45
            rings = .5 + .5 * np.sin(g * 17 + t * 9)
            k = (.80 + .13 * rings + .30 * (g - .5))[..., None]
            out[a:b, x0:x1] = c * k
            out[a:a + 3, x0:x1] *= .35
        out[:, x0:x0 + 4] *= .32
        out[:, x0 + 4:x0 + 9] *= 1.12
    return save(out, _p('planks.png'))


def wallpaper():
    if _have('wallpaper.png'):
        return _p('wallpaper.png')
    c = Canvas(1024, 1024, 0, 4, 0, 4, '#a06f97')
    for i in range(4):
        c.poly([(i, 0), (i + .5, 0), (i + .5, 4), (i, 4)], '#9a688f')
        for x in (i, i + .5):
            c.line([(x, 0), (x, 4)], .018, '#b98aac')
    k = 0
    for i in range(4):
        for j in range(4):
            x, y = i + .25 + (j % 2) * .5, j + .5
            k += 1
            if k % 3 == 0:
                m = np.array([(cos(a), sin(a)) for a in np.linspace(-1.9, 1.9, 24)]) * .16
                q = np.array([(cos(a) * .86 + .28 * .62, sin(a)) for a in np.linspace(1.75, -1.75, 24)]) * .13
                c.poly(np.concatenate([m, q]) + (x, y), '#f0cf8e')
            else:
                c.poly(star(5, .125, .055, 1) + (x, y), '#f0cf8e')
            for a in range(3):
                c.disc((x + .27 * cos(a * 2.1 + k), y + .27 * sin(a * 2.1 + k)), .018, '#d9b3cf')
    return save(c.out(), _p('wallpaper.png'))


def rug():
    if _have('rug.png'):
        return _p('rug.png')
    cream, red, navy, gold, rose, sage = '#ecdcbf', '#a5342f', '#2e3a69', '#d99a3a', '#d77f73', '#7f9a78'
    W, H = 4., 3.
    c = Canvas(2048, 1536, -W / 2, W / 2, -H / 2, H / 2, red)

    def frame(m, col):
        c.poly([(-W / 2 + m, -H / 2 + m), (W / 2 - m, -H / 2 + m), (W / 2 - m, H / 2 - m), (-W / 2 + m, H / 2 - m)], col)
    frame(.05, cream)
    frame(.09, navy)
    frame(.36, gold)
    frame(.385, cream)
    frame(.43, red)
    frame(.445, cream)

    def flower(x, y, r, a, b, n=6, rot=0.):
        for i in range(n):
            t = rot + i * tau / n
            c.disc((x + cos(t) * r * .62, y + sin(t) * r * .62), r * .36, a)
        c.disc((x, y), r * .34, b)

    def leaf(x, y, a, L, col):
        t = np.linspace(0, pi, 14)
        p = np.stack([np.linspace(0, L, 14), np.sin(t) * L * .20], 1)
        q = np.concatenate([p, p[::-1] * (1, -1)])
        R = np.array([[cos(a), sin(a)], [-sin(a), cos(a)]])
        c.poly(q @ R + (x, y), col)
    # border scroll
    n = 26
    for i in range(n):
        u = (i + .5) / n
        x = lerp(-W / 2 + .225, W / 2 - .225, u)
        for s in (1, -1):
            y = s * (H / 2 - .225)
            (flower if i % 2 else lambda *a: None)(x, y, .085, rose, gold)
            if i % 2 == 0:
                leaf(x, y, .6, .13, sage)
                leaf(x, y, pi + .6, .13, cream)
    n = 19
    for i in range(n):
        y = lerp(-H / 2 + .225, H / 2 - .225, (i + .5) / n)
        for s in (1, -1):
            x = s * (W / 2 - .225)
            if i % 2:
                flower(x, y, .085, rose, gold)
            else:
                leaf(x, y, 1.1, .13, sage)
                leaf(x, y, pi + 1.1, .13, cream)
    # field: mirrored vines
    for sx in (1, -1):
        for sy in (1, -1):
            for k, (r, off) in enumerate(((.62, .0), (.95, .5), (1.28, .2))):
                t = np.linspace(.1, 1.45, 60)
                p = np.stack([np.cos(t) * r * 1.28 + .05 * np.sin(t * 14 + off), np.sin(t) * r * .92 + .05 * np.cos(t * 14 + off)], 1)
                p = p[(np.abs(p[:, 0]) < 1.50) & (np.abs(p[:, 1]) < 1.0)] * (sx, sy)
                if len(p) > 4:
                    c.line(p, .016, sage)
                    for i in range(4, len(p), 8):
                        flower(*p[i], .062, red if (i // 8 + k) % 2 else navy, gold, 5, i)
                        leaf(*p[i - 3], i * 1.7, .13, sage)
            c.poly((circle2(.42, 40) * (1, .9) + (1.52, 1.02)).clip(-1.54, 1.54).clip([-9, -1.04], [1.54, 1.04]) * (sx, sy), red)
    for r, col in ((.62, navy), (.57, gold), (.545, cream), (.50, red)):
        a = np.linspace(0, tau, 160, endpoint=False)
        rr = r * (1 + .07 * np.cos(a * 12))
        c.poly(np.stack([np.cos(a) * rr * 1.25, np.sin(a) * rr], 1), col)
    for i in range(12):
        a = i * tau / 12
        flower(cos(a) * .42, sin(a) * .335, .058, cream, gold, 6, a)
        leaf(cos(a + .26) * .34, sin(a + .26) * .27, a + .26, .15, sage)
    flower(0, 0, .22, cream, gold, 8)
    flower(0, 0, .12, rose, navy, 8, .4)
    im = np.asarray(c.out()).astype(float)
    n = fbm(2048, 1536 + 512, 40, 3, 5)[:1536]
    im *= (.86 + .28 * n)[..., None]
    im *= (.93 + .07 * np.sin(np.arange(1536) * pi / 2.5))[:, None, None]
    return save(im, _p('rug.png'))


QN = (11, 8)   # quilt patches across and down


def quilt():
    if _have('quilt.png'):
        return _p('quilt.png')
    nx, ny = QN
    c = Canvas(nx * 220, ny * 220, 0, nx, 0, ny, '#ffffff')
    pal = [('#efe3f4', '#a98cc4'), ('#fdf0d9', '#e8a25c'), ('#dcebf5', '#6d9cc9'), ('#f8dcd8', '#d27a78'), ('#e2eedb', '#7fa877'),
           ('#fbf6ea', '#c9a3c4'), ('#cfe6e3', '#4f9d99'), ('#f6e6b8', '#cf9a3c')]
    rng = np.random.default_rng(8)
    last = None
    for i in range(nx):
        for j in range(ny):
            k = (i * 3 + j * 5 + int(rng.integers(0, 3))) % len(pal)
            if k == last:
                k = (k + 3) % len(pal)
            last = k
            a, b = pal[k]
            kind = (i * 2 + j * 3 + int(rng.integers(0, 2))) % 7
            c.poly([(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)], a)
            if kind == 0:
                for u in range(4):
                    for v in range(4):
                        c.disc((i + .125 + u * .25, j + .125 + v * .25), .055, b)
            elif kind == 1:
                c.poly(star(5, .36, .165, 2) + (i + .5, j + .48), b)
            elif kind == 2:
                for u in range(5):
                    c.poly([(i + u * .2, j), (i + u * .2 + .1, j), (i + u * .2 + .1, j + 1), (i + u * .2, j + 1)], b)
            elif kind == 3:
                for u in range(5):
                    for v in range(5):
                        if (u + v) % 2 == 0:
                            c.poly([(i + u * .2, j + v * .2), (i + u * .2 + .2, j + v * .2), (i + u * .2 + .2, j + v * .2 + .2), (i + u * .2, j + v * .2 + .2)], b)
            elif kind == 4:
                c.poly(heart() * .34 + (i + .5, j + .47), b)
            elif kind == 5:
                for u in range(9):
                    for v in range(9):
                        if (u * 5 + v * 3) % 7 == 0:
                            c.poly(star(5, .06, .03, 0) + (i + .06 + u * .11, j + .06 + v * .11), b)
            else:
                for dx, dy, r in ((-.17, -.04, .14), (.0, .06, .19), (.18, -.03, .15), (0, -.08, .13)):
                    c.disc((i + .5 + dx, j + .5 + dy), r, b)
    for i in range(nx + 1):
        c.line([(i, 0), (i, ny)], .022, '#cdb9c9')
    for j in range(ny + 1):
        c.line([(0, j), (nx, j)], .022, '#cdb9c9')
    for i in range(nx):       # running stitches beside each seam
        for s in np.arange(0, ny, .09):
            for e in (.07, .93):
                c.line([(i + e, s), (i + e, s + .045)], .010, '#ffffff')
    for j in range(ny):
        for s in np.arange(0, nx, .09):
            for e in (.07, .93):
                c.line([(s, j + e), (s + .045, j + e)], .010, '#ffffff')
    return save(c.out(), _p('quilt.png'))


def sheet():
    if _have('sheet.png'):
        return _p('sheet.png')
    c = Canvas(1024, 1024, 0, 4, 0, 4, '#f4ead9')
    rng = np.random.default_rng(6)
    cols = ['#bcd3e6', '#e9c3c0', '#d8c7e4', '#f0d49c']
    for i in range(4):
        for j in range(4):
            x, y = i + .5 + rng.uniform(-.15, .15), j + .5 + rng.uniform(-.15, .15)
            c.poly(star(5, .15, .07, 1, rng.random() * 6) + (x, y), cols[(i + 2 * j) % 4])
            c.disc((x + .42 * cos(i * 2 + j), y + .42 * sin(i * 2 + j)), .035, cols[(i + j + 1) % 4])
    return save(c.out(), _p('sheet.png'))


def view():
    """Soft late-afternoon garden outside the windows."""
    if _have('view.png'):
        return _p('view.png')
    c = Canvas(1024, 1024, 0, 1, 0, 1, '#ffe9b8', ss=1)
    c.grad([(0, 0), (1, 0), (1, 1), (0, 1)], [(0, '#ffc874'), (.35, '#ffdc9c'), (.7, '#ffebc8'), (1, '#f3e6dc')], axis=1)
    rng = np.random.default_rng(4)
    for i in range(240):
        y = rng.random() ** 2 * .55
        col = ['#b3ad55', '#d0b35a', '#e6b754', '#9da35a', '#f2c76e'][int(rng.integers(0, 5))]
        c.disc((rng.random(), y - .04), rng.uniform(.02, .075), col)
    for i in range(70):
        c.disc((rng.random(), rng.uniform(.3, .75)), rng.uniform(.006, .022), '#fff6da')
    return save(blur(c.out(), 16), _p('view.png'))


def picture(k):
    n = f'picture{k}.png'
    if _have(n):
        return _p(n)
    c = Canvas(512, 512, -1, 1, -1, 1, '#cfe7f2')
    if k == 0:      # sailing boat
        c.poly([(-1, -1), (1, -1), (1, -.25), (-1, -.25)], '#4f93c0')
        for i in range(5):
            x = np.linspace(-1, 1, 40)
            c.line(np.stack([x, -.32 - i * .14 + .03 * np.sin(x * 9 + i)], 1), .025, '#a9d4ea')
        c.poly([(-.5, -.3), (.5, -.3), (.34, -.55), (-.34, -.55)], '#c0392b')
        c.poly([(-.03, -.2), (-.03, .7), (-.52, -.2)], '#fdf6e3')
        c.poly([(.05, -.2), (.05, .55), (.45, -.2)], '#f4b942')
        c.disc((.62, .62), .16, '#ffd45e')
    elif k == 1:    # hot-air balloon
        c.poly([(-1, -1), (1, -1), (1, -.55), (.3, -.35), (-.4, -.6), (-1, -.4)], '#8fbf6a')
        for i, col in enumerate(['#d8433b', '#f6c445', '#3c87c9', '#f6c445', '#d8433b']):
            c.disc((0, .25), .56, col, .58) if i == 0 else c.disc((0, .25), .56 - i * .115, col, .58)
        c.poly([(-.12, -.42), (.12, -.42), (.09, -.60), (-.09, -.60)], '#9a5b2c')
        for x in (-.1, .1):
            c.line([(x * 2.2, -.24), (x, -.42)], .012, '#5b3a1d')
    elif k == 2:    # bear
        c.poly([(-1, -1), (1, -1), (1, 1), (-1, 1)], '#f6dcc0')
        for s in (-1, 1):
            c.disc((s * .40, .42), .20, '#8a5a34')
            c.disc((s * .40, .42), .11, '#d7a57a')
        c.disc((0, 0), .60, '#9c6a3f')
        c.disc((0, -.22), .28, '#e3bd94', .22)
        for s in (-1, 1):
            c.disc((s * .22, .12), .065, '#22160e')
            c.disc((s * .20, .145), .02, '#ffffff')
        c.disc((0, -.12), .085, '#22160e', .06)
        a = np.linspace(-2.6, -.55, 20)
        c.line(np.stack([.13 * np.cos(a), -.22 + .12 * np.sin(a)], 1), .025, '#22160e')
    else:           # rocket
        c.poly([(-1, -1), (1, -1), (1, 1), (-1, 1)], '#2f3b73')
        rng = np.random.default_rng(k)
        for i in range(40):
            c.disc(rng.uniform(-1, 1, 2), rng.uniform(.008, .022), '#fdf3cf')
        a = np.linspace(0, pi, 30)
        c.poly(np.concatenate([np.stack([.26 * np.cos(a), .15 + .62 * np.sin(a) ** 1.2], 1), [(-.24, -.45), (.24, -.45)]]), '#f3efe6')
        c.disc((0, .22), .12, '#e2574c')
        c.disc((0, .22), .08, '#9fd2ea')
        for s in (-1, 1):
            c.poly([(s * .24, -.10), (s * .48, -.52), (s * .22, -.42)], '#e2574c')
        c.poly([(-.13, -.47), (.13, -.47), (0, -.86)], '#f7b531')
    return save(c.out(), _p(n))


def all():
    for f in (planks, wallpaper, rug, quilt, sheet, view):
        f()
    for k in range(4):
        picture(k)
