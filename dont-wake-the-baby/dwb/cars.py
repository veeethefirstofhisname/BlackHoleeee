"""Four die-cast hero cars.

Each body is a cast shell: side, plan and tumblehome profiles are intersected as distance fields,
wheel arches, glass openings, scoops and grilles are carved with small fillets, and the result is
polygonised with analytic normals. Decals and panel gaps are painted into one texture atlas.

Car space: +X forward, +Y left, +Z up, wheels touch z = 0, overall length about 2 units.
"""
import os
from math import cos, pi, sin, tau

import numpy as np
from PIL import Image

from . import bl, cache, geo, sdf
from .geo import (A, M, arc, ball, catmull, circle2, extrude, grid, join, lathe, mid, poly_area, ramp, rbox, rrect, sweep,
                  torus, tube, unit)
from .paint import Canvas, fbm, flames, save
from .sdf import smax, smin

SCALE = .56  # car units to scene units (one scene unit is 10 cm)
H = .0085    # polygonisation step in car units

XR, YR, ZR = 1.1, .55, .82


def fillet(pts, n=7):
    """Closed polygon with a radius per corner, given as (x, z, r)."""
    P = np.array([p[:2] for p in pts], float)
    R = [p[2] for p in pts]
    out = []
    for i in range(len(P)):
        a, b, c = P[i - 1], P[i], P[(i + 1) % len(P)]
        la, lc = np.linalg.norm(a - b), np.linalg.norm(c - b)
        t = min(R[i], la * .49, lc * .49)
        if t < 1e-4:
            out.append(b[None])
            continue
        p0, p1 = b + (a - b) / la * t, b + (c - b) / lc * t
        s = np.linspace(0, 1, n)[:, None]
        out.append((1 - s) ** 2 * p0 + 2 * s * (1 - s) * b + s * s * p1)
    return np.concatenate(out)


def curve1(pts):
    """Smooth 1D profile through (x, value) points."""
    p = catmull(np.array(sorted(pts), float), 16)
    x, y = p[:, 0], p[:, 1]
    return lambda q: np.interp(q, x, y)


def trace(fn, o, d, n=60):
    """Sphere-trace rays from o along d onto the zero set."""
    o = np.atleast_2d(np.asarray(o, float)).copy()
    d = unit(np.broadcast_to(np.asarray(d, float), o.shape))
    for _ in range(n):
        s = fn((o[:, 0], o[:, 1], o[:, 2]))
        o += d * np.clip(s, -.05, .2)[:, None] * .8
    return o


class Spec:
    def __init__(self, **k):
        self.__dict__.update(k)


# ---------------------------------------------------------------- specifications

RED = Spec(
    name='red', number='7',
    side=[(1.0, .16, .03), (1.03, .29, .05), (.975, .405, .05), (.30, .468, .12), (-.32, .452, .3), (-.62, .502, .16),
          (-.985, .50, .03), (-1.02, .40, .03), (-.99, .18, .05), (-.90, .115, .05), (.92, .11, .05)],
    w=[(1.03, .345), (.98, .39), (.9, .415), (.7, .43), (.3, .41), (-.1, .402), (-.5, .443), (-.8, .443), (-.96, .415), (-1.02, .385)],
    gh=[(.32, .30, 0), (.27, .455, .03), (-.03, .655, .08), (-.28, .688, .2), (-.5, .662, .15), (-.95, .478, .1), (-.95, .30, 0)],
    ghw=[(.30, .385), (.46, .375), (.6, .312), (.69, .262)], ghx=[(-.95, .84), (-.3, 1.), (.4, 1.)], wrap=.22, k=.055, kg=.06,
    windows=[[(.155, .482), (-.045, .622), (-.30, .643), (-.31, .482)], [(-.355, .487), (-.35, .642), (-.47, .625), (-.64, .512)]],
    shield=[(-.31, .482), (.31, .482), (.238, .632), (.12, .643), (-.12, .643), (-.238, .632)], sx=.02,
    rear=[(-.25, .525), (.25, .525), (.205, .637), (-.205, .637)], rx=-.45,
    wheels=[(.62, .168, .15, .205), (-.60, .195, .185, .232)], inset=.37)

BLUE = Spec(
    name='blue', number='3',
    side=[(1.03, .11, .02), (1.05, .185, .04), (.8, .285, .2), (.42, .365, .2), (-.1, .385, .3), (-.45, .447, .2),
          (-.95, .462, .04), (-1.0, .36, .04), (-.96, .16, .05), (-.85, .085, .03), (.95, .08, .02)],
    w=[(1.05, .30), (1.0, .375), (.88, .43), (.6, .458), (.2, .43), (-.1, .425), (-.5, .478), (-.8, .478), (-.95, .45), (-1.0, .42)],
    gh=[(.53, .25, 0), (.46, .355, .04), (.08, .555, .12), (-.15, .582, .15), (-.42, .553, .15), (-.93, .43, .1), (-.93, .25, 0)],
    ghw=[(.25, .375), (.38, .362), (.5, .285), (.585, .23)], ghx=[(-.93, .72), (-.3, 1.), (.5, 1.)], wrap=.30, k=.05, kg=.06,
    windows=[[(.30, .398), (.07, .522), (-.17, .547), (-.33, .528), (-.29, .418)]],
    shield=[(-.31, .392), (.31, .392), (.222, .527), (.1, .54), (-.1, .54), (-.222, .527)], sx=.06,
    rear=[(-.2, .472), (.2, .472), (.165, .54), (-.165, .54)], rx=-.35,
    wheels=[(.62, .158, .15, .184), (-.60, .182, .185, .210)], inset=.385)

GREEN = Spec(
    name='green', number='5',
    side=[(.93, .155, .04), (.975, .27, .04), (.945, .425, .05), (.34, .49, .08), (-.5, .505, .3), (-.905, .51, .05),
          (-.945, .42, .04), (-.92, .18, .05), (-.84, .13, .04), (.85, .125, .04)],
    w=[(.975, .375), (.92, .405), (.6, .42), (.2, .405), (-.2, .405), (-.6, .42), (-.88, .405), (-.945, .38)],
    gh=[(.38, .32, 0), (.33, .485, .03), (.07, .715, .07), (-.25, .738, .3), (-.73, .726, .06), (-.935, .50, .05), (-.935, .32, 0)],
    ghw=[(.32, .385), (.49, .378), (.65, .325), (.74, .298)], ghx=[(-.93, .93), (-.3, 1.), (.4, 1.)], wrap=.14, k=.045, kg=.045,
    windows=[[(.21, .513), (.035, .672), (-.24, .686), (-.24, .513)], [(-.285, .513), (-.285, .687), (-.54, .685), (-.57, .513)],
             [(-.625, .54), (-.60, .678), (-.69, .672), (-.79, .56)]],
    shield=[(-.325, .512), (.325, .512), (.272, .682), (.12, .692), (-.12, .692), (-.272, .682)], sx=.0,
    rear=[(-.30, .54), (.30, .54), (.262, .69), (-.262, .69)], rx=-.62,
    wheels=[(.585, .178, .135, .217), (-.565, .178, .135, .217)], inset=.385)

YELLOW = Spec(
    name='yellow', number='1',
    side=[(.86, .15, .06), (.985, .25, .08), (.91, .385, .13), (.55, .478, .2), (.27, .507, .1), (-.35, .505, .3), (-.75, .432, .2),
          (-.985, .28, .1), (-.93, .15, .06), (-.8, .115, .05), (.8, .115, .05)],
    w=[(.985, .16), (.95, .225), (.85, .285), (.6, .335), (.3, .365), (0, .387), (-.3, .385), (-.6, .335), (-.85, .255), (-.95, .19), (-.985, .13)],
    gh=[(.36, .30, 0), (.30, .497, .04), (.055, .74, .16), (-.18, .782, .25), (-.46, .715, .25), (-.82, .43, .2), (-.82, .30, 0)],
    ghw=[(.30, .36), (.5, .352), (.66, .30), (.79, .225)], ghx=[(-.82, .72), (-.3, 1.), (.36, .97)], wrap=.26, k=.09, kg=.10,
    windows=[[(.165, .53), (.02, .69), (-.19, .715), (-.205, .53)], [(-.25, .53), (-.24, .714), (-.37, .69), (-.51, .575), (-.47, .53)]],
    shield=[(-.275, .535), (.275, .535), (.215, .692), (.1, .715), (-.1, .715), (-.215, .692)], sx=.02,
    rear=list(zip(.165 * np.cos(np.linspace(0, tau, 24, False)), .625 + .068 * np.sin(np.linspace(0, tau, 24, False)))), rx=-.4,
    wheels=[(.60, .172, .125, .205), (-.58, .172, .125, .205)], inset=.355)


# ---------------------------------------------------------------- body field

def body_fields(s):
    """Return (outer painted shell, greenhouse volume) as callables on point tuples."""
    side = fillet(s.side)
    ghp = fillet(s.gh)
    wf = curve1(s.w)
    ghw = curve1(s.ghw)
    ghx = curve1(s.ghx)
    wins = [fillet([(*p, .022) for p in w]) for w in s.windows]
    shield = fillet([(*p, .02) for p in s.shield])
    rear = np.array(s.rear) if s.name == 'yellow' else fillet([(*p, .02) for p in s.rear])

    def green(p):
        x, y, z = p
        xx = x + s.wrap * y * y * np.where(x > -.2, 1, -.6)
        d1 = sdf.poly2(xx, z, ghp) if np.ndim(x) == 1 else _poly3(xx, y, z, ghp)
        d2 = (np.abs(y) - ghw(z) * ghx(x)) * .93
        return smax(d1, d2, s.kg)

    def lower(p):
        x, y, z = p
        ay = np.abs(y)
        w = wf(x)
        slope = (wf(x + .01) - wf(x - .01)) / .02
        tuck = 1 - .10 * ramp(.24 - z, 0, .14) ** 1.5 - .10 * ramp(z, .36, .56) ** 1.4
        d1 = sdf.poly2(x, z, side)
        d2 = (ay - w * tuck) / np.sqrt(1 + slope * slope)
        d = smax(d1, d2, s.k)
        if s.name == 'yellow':
            for fx, rx, rz in ((.60, .315, .225), (-.58, .345, .232)):
                d = smin(d, sdf.ellipsoid((x, ay, z), (fx, .33, .222), (rx, .128, rz)), .045)
            d = smin(d, sdf.box((x, ay, z), (0, .385, .135), (.34, .065, .022), .02), .03)
        if s.name == 'red':
            d = smin(d, sdf.ellipsoid((x, ay, z), (-.60, .36, .30), (.36, .105, .20)), .06)
            d = smin(d, sdf.box(p, (.40, 0, .478), (.17, .105, .038), .03), .03)
        if s.name == 'green':
            for fx in (.585, -.565):
                fl = sdf.box((x, ay, z), (fx, .40, .30), (.255, .075, .135), .035)
                d = smin(d, smax(fl, .10 - z, .02), .018)
            d = smin(d, sdf.box(p, (.46, 0, .49), (.13, .16, .018), .015), .02)
        if s.name == 'blue':
            d = smin(d, sdf.ellipsoid((x, ay, z), (.60, .350, .262), (.36, .118, .142)), .06)
            d = smin(d, sdf.ellipsoid((x, ay, z), (-.60, .372, .33), (.38, .110, .180)), .06)
        return d

    def shell(p):
        x, y, z = p
        ay = np.abs(y)
        lo = lower(p)
        gh = green(p)
        d = smin(lo, gh, .028)
        if s.name == 'green':  # roof scoop
            d = smin(d, sdf.box(p, (-.13, 0, .752), (.12, .085, .034), .02), .015)
        # cabin cavity and glass openings
        cav = smax(gh + .032, .24 - z, .01)
        d = smax(d, -cav, .004)
        for w in wins:
            q = sdf.poly2(x, z, w)
            d = smax(d, -np.maximum(q, .13 - ay), .013)
        q = sdf.poly2(y, z, shield)
        d = smax(d, -np.maximum(q, s.sx - x), .013)
        q = sdf.poly2(y, z, rear)
        d = smax(d, -np.maximum(q, x - s.rx), .013)
        # wheel arches: a pressed lip then the opening
        for wx, r, ww, ra in s.wheels:
            lip = sdf.ring((x, ay, z), (wx, wf(wx) + (.05 if s.name == 'green' else .035 if s.name == 'yellow' else .012), r), ra + .012, .016, 1)
            d = smin(d, smax(lip, .115 - z, .01), .02)
            d = smax(d, -sdf.cyl((x, ay, z), (wx, .55, r), ra, .30, 1), .010)
        # hollow underside
        d = smax(d, -smax(sdf.box(p, (0, 0, .06), (.93, .30, .10), .04), z - .2, .02), .01)
        return carve(s, d, x, y, ay, z)

    return shell, green, lower


def _poly3(xx, y, z, poly):
    """poly2 where x also depends on y: evaluate on (x', z) through a fine lookup table."""
    gx = np.arange(-1.3, 1.3, .008)
    gz = np.arange(-.1, 1.0, .008)
    T = sdf.poly2(gx[:, None], gz[None, :], poly)
    xx, z = np.broadcast_arrays(xx, z)
    fx = np.clip((xx - gx[0]) / .008, 0, len(gx) - 2.001)
    fz = np.clip((z - gz[0]) / .008, 0, len(gz) - 2.001)
    i, j = fx.astype(int), fz.astype(int)
    u, v = fx - i, fz - j
    return (T[i, j] * (1 - u) + T[i + 1, j] * u) * (1 - v) + (T[i, j + 1] * (1 - u) + T[i + 1, j + 1] * u) * v


def carve(s, d, x, y, ay, z):
    """Per-car recesses: grilles, lamps, vents, scoops."""
    p = (x, y, z)
    pa = (x, ay, z)
    if s.name == 'red':
        d = smax(d, -sdf.box(p, (1.03, 0, .295), (.085, .225, .058), .02), .008)
        d = smax(d, -sdf.cyl(pa, (1.03, .305, .302), .070, .10, 0), .008)
        d = smax(d, -sdf.box(p, (.57, 0, .490), (.05, .085, .017), .012), .006)
        d = smax(d, -sdf.box(p, (-1.03, 0, .395), (.045, .33, .035), .015), .006)
        for i in range(3):
            d = smax(d, -sdf.box(pa, (.30 - i * .055, .44, .30), (.012, .05, .045), .01), .006)
    if s.name == 'blue':
        d = smax(d, -sdf.box(p, (1.05, 0, .135), (.10, .29, .028), .015), .008)
        d = smax(d, -sdf.ellipsoid(pa, (-.27, .485, .285), (.17, .075, .062)), .012)
        d = smax(d, -sdf.box(p, (-1.0, 0, .34), (.05, .37, .055), .02), .008)
        d = smax(d, -sdf.box(p, (-1.0, 0, .15), (.13, .27, .04), .015), .008)
        for i in range(4):
            d = smax(d, -sdf.box(p, (-.60 - i * .075, 0, .50 - i * .012), (.017, .17, .06), .01), .006)
    if s.name == 'green':
        d = smax(d, -sdf.box(p, (.975, 0, .335), (.05, .335, .055), .015), .008)
        d = smax(d, -sdf.box(p, (.98, 0, .19), (.06, .24, .025), .012), .008)
        d = smax(d, -sdf.box(p, (-.945, .0, .40), (.03, .375, .045), .015), .006)
        d = smax(d, -sdf.box(p, (-.02, 0, .757), (.05, .068, .018), .01), .005)
        d = smax(d, -sdf.box(pa, (.52, .09, .51), (.05, .035, .03), .012), .006)
    if s.name == 'yellow':
        yy = z - .235 - .9 * y * y
        d = smax(d, -sdf.box((x, y, yy), (.985, 0, 0), (.13, .165, .036), .03), .012)
        d = smax(d, -sdf.cyl(pa, (.86, .335, .335), .078, .07, 0), .012)
    return d


# ---------------------------------------------------------------- atlas

AW, AH = 4096, 2048
REG = dict(left=(0, 0, 2048, 763), right=(2048, 0, 2048, 763), top=(0, 763, 2048, 1024),
           front=(2048, 763, 1024, 763), rear=(3072, 763, 1024, 763))


def atlas_uv(m):
    """Assign each triangle to the projection it faces and return atlas coordinates."""
    P = m.v[m.t]
    n = unit(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]))
    if m.n is not None:
        n = unit(m.n[m.t].mean(1))
    an = np.abs(n) * A(1.0, 1.12, 1.15)
    ax = an.argmax(1)
    kind = np.where(ax == 1, np.where(n[:, 1] > 0, 0, 1), np.where(ax == 2, 2, np.where(n[:, 0] > 0, 3, 4)))
    uv = np.zeros((len(P), 3, 2))
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    U = [(XR - x) / (2 * XR), (XR + x) / (2 * XR), (XR + x) / (2 * XR), (y + YR) / (2 * YR), (YR - y) / (2 * YR)]
    V = [z / ZR, z / ZR, (y + YR) / (2 * YR), z / ZR, z / ZR]
    for k, r in enumerate(REG.values()):
        i = kind == k
        uv[i, :, 0] = (r[0] + np.clip(U[k][i], .001, .999) * r[2]) / AW
        uv[i, :, 1] = 1 - (r[1] + (1 - np.clip(V[k][i], .001, .999)) * r[3]) / AH
    m.tuv = uv
    return m


def canvases(bg):
    c = {}
    for k, r in REG.items():
        w = dict(left=(XR, -XR, 0, ZR), right=(-XR, XR, 0, ZR), top=(-XR, XR, -YR, YR), front=(-YR, YR, 0, ZR),
                 rear=(YR, -YR, 0, ZR))[k]
        c[k] = Canvas(r[2], r[3], *w, bg=bg)
    return c


def assemble(c):
    im = Image.new('RGB', (AW, AH))
    for k, r in REG.items():
        im.paste(c[k].out(), (r[0], r[1]))
    return im


PAINT = dict(red='#c40d14', blue='#0b46d6', green='#4fae14', yellow='#ffcf1a')
DOORS = dict(
    red=[(.235, .15), (.225, .44), (.10, .475), (-.315, .475), (-.345, .36), (-.30, .15)],
    blue=[(.33, .13), (.36, .34), (.22, .392), (-.30, .41), (-.36, .30), (-.22, .13)],
    green=[(.265, .15), (.27, .47), (.215, .505), (-.262, .505), (-.262, .15)],
    yellow=[(.20, .165), (.225, .47), (.17, .525), (-.225, .525), (-.235, .165)])


def height_map(s, step=8):
    """Height of the body skin under every (coarse) texel of the top projection."""
    shell = body_fields(s)[0]
    r = REG['top']
    x = -XR + (np.arange(0, r[2], step) + step / 2) / r[2] * 2 * XR
    y = YR - (np.arange(0, r[3], step) + step / 2) / r[3] * 2 * YR
    X, Y = np.meshgrid(x, y)
    p = trace(shell, np.column_stack([X.ravel(), Y.ravel(), np.full(X.size, .95)]), (0, 0, -1), 45)
    z = np.clip(p[:, 2], 0, ZR).reshape(X.shape)
    z = Image.fromarray(z.astype(np.float32)).resize((r[2], r[3]), Image.BILINEAR)
    return np.asarray(z)


def wrap_sides(s, top, side, where):
    """Copy the side artwork onto the top projection at the matching height."""
    z = height_map(s)
    r = REG['top']
    src = np.asarray(side)
    x = np.broadcast_to(np.arange(r[2])[None], z.shape)  # both canvases run rear to front
    row = np.clip((1 - z / ZR) * src.shape[0], 0, src.shape[0] - 1).astype(int)
    y = np.abs(YR - (np.arange(r[3]) + .5) / r[3] * 2 * YR)[:, None]
    xs = (-XR + (np.arange(r[2]) + .5) / r[2] * 2 * XR)[None]
    m = np.broadcast_to(where(xs, y, z), z.shape)
    out = np.asarray(top).copy()
    out[m] = src[row, x][m]
    return Image.fromarray(out)


def paint_car(s):
    """Paint colour and (metallic, roughness, height) atlases for one car."""
    cp = os.path.join(bl.TEX, f'car_{s.name}_col.png')
    dp = os.path.join(bl.TEX, f'car_{s.name}_dat.png')
    base = PAINT[s.name]
    c = canvases(base)
    metal = (190, 72, 200) if s.name != 'yellow' else (36, 60, 200)
    d = canvases(metal)
    flat = (0, 84, 206)
    sides = ('left', 'right')
    dark = {'red': '#4a0306', 'blue': '#04154a', 'green': '#173a05', 'yellow': '#6b4300'}[s.name]

    def both(fn, kinds=sides):
        for k in kinds:
            fn(c[k], d[k], k)

    if s.name == 'red':
        def side_flames(cc, dd, k):
            f = flames(.385, (.418, .175), [(-.05, .428), (-.42, .365), (-.16, .300), (-.40, .235), (.0, .172)],
                       [(.17, .378), (.10, .325), (.15, .262), (.12, .208)], [(.405, .23), (.415, .35)])
            for w, col in ((.030, '#3b0f6b'), (.014, '#f6e7b0')):
                cc.line(f, w, col)
            cc.grad(f, [(-.42, '#8a1fc4'), (-.22, '#f0381a'), (.0, '#ff7a00'), (.22, '#ffb400'), (.42, '#ffe04a')])
            dd.poly(f, flat)
        both(side_flames)
        for sg in (1, -1):
            f = flames(.86, (sg * .135, sg * .325), [(.50, sg * .135), (.30, sg * .185), (.46, sg * .232), (.27, sg * .278), (.50, sg * .322)],
                       [(.70, sg * .158), (.65, sg * .208), (.69, sg * .254), (.72, sg * .302)], [(.895, sg * .29), (.90, sg * .18)])
            for w, col in ((.028, '#3b0f6b'), (.013, '#f6e7b0')):
                c['top'].line(f, w, col)
            c['top'].grad(f, [(.27, '#8a1fc4'), (.40, '#f0381a'), (.56, '#ff7a00'), (.72, '#ffb400'), (.90, '#ffe04a')])
            d['top'].poly(f, flat)
            c['top'].line([(-.42, sg * .10), (-1.0, sg * .10)], .05, '#f3e7cd')
            c['top'].line([(-.42, sg * .145), (-1.0, sg * .145)], .012, '#f3e7cd')
    if s.name == 'blue':
        for sg in (1, -1):
            for y, w in ((.075, .085), (.145, .016)):
                c['top'].line([(-1.1, sg * y), (1.1, sg * y)], w, '#f4f5f7')
                d['top'].line([(-1.1, sg * y), (1.1, sg * y)], w, flat)
                c['front'].line([(sg * y, 0), (sg * y, .8)], w, '#f4f5f7')
                c['rear'].line([(sg * y, .36), (sg * y, .8)], w, '#f4f5f7')

        def swoosh(cc, dd, k):
            t = np.linspace(0, 1, 40)
            top = np.stack([.98 - 1.9 * t, .19 + .05 * t + .10 * t ** 2], 1)
            bot = np.stack([.98 - 1.9 * t, .165 + .03 * t + .05 * t ** 2], 1)
            f = np.concatenate([top, bot[::-1]])
            cc.poly(f, '#ff6a10')
            dd.poly(f, flat)
            cc.line(top + (0, .018), .009, '#f4f5f7')
        both(swoosh)
    if s.name == 'green':
        def band(cc, dd, k):
            cc.poly([(-.30, 0), (-.72, 0), (-.40, .82), (.02, .82)], '#f5f3ea')
            dd.poly([(-.30, 0), (-.72, 0), (-.40, .82), (.02, .82)], flat)
            cc.poly([(-.76, 0), (-.90, 0), (-.58, .82), (-.44, .82)], '#0d3d1c')
            cc.poly([(-.94, 0), (-1.0, 0), (-.68, .82), (-.62, .82)], '#f0b400')
        both(band)
        c['top'].poly([(.98, -.24), (.98, .24), (.30, .17), (.30, -.17)], '#0c0f0c')
        d['top'].poly([(.98, -.24), (.98, .24), (.30, .17), (.30, -.17)], (0, 150, 200))
        for q in (c, d):
            q['top'].im = wrap_sides(s, q['top'].im.resize((2048, 1024)), q['right'].im.resize((2048, 763)),
                                     lambda x, y, z: (x < .02) | (y > .36)).resize((4096, 2048))
            from PIL import ImageDraw
            q['top'].d = ImageDraw.Draw(q['top'].im)
    if s.name == 'yellow':
        for k in sides:
            c[k].poly([(.4, .70), (.4, .82), (-.9, .82), (-.9, .70)], '#fff1cc')
            c[k].line([(.4, .70), (-.9, .70)], .010, '#c51f16')
        c['top'].im = wrap_sides(s, c['top'].im.resize((2048, 1024)), c['right'].im.resize((2048, 763)),
                                 lambda x, y, z: (z > .60)).resize((4096, 2048))
        from PIL import ImageDraw
        c['top'].d = ImageDraw.Draw(c['top'].im)
        for sg in (1, -1):
            c['top'].line([(1.1, sg * .060), (.24, sg * .060)], .052, '#1b1a19')
            c['top'].line([(-.60, sg * .060), (-1.1, sg * .060)], .052, '#1b1a19')
            c['front'].line([(sg * .060, .30), (sg * .060, .8)], .052, '#1b1a19')
            c['rear'].line([(sg * .060, .0), (sg * .060, .56)], .052, '#1b1a19')

        def pin(cc, dd, k):
            cc.line([(.86, .425), (.4, .492), (-.4, .492), (-.86, .36)], .008, '#c51f16')
            for i in range(14):
                for j in range(2):
                    if (i + j) % 2 == 0:
                        x0 = .32 - i * .046
                        cc.poly([(x0, .165 + j * .030), (x0 - .046, .165 + j * .030), (x0 - .046, .195 + j * .030), (x0, .195 + j * .030)], '#1b1a19')
                    else:
                        x0 = .32 - i * .046
                        cc.poly([(x0, .165 + j * .030), (x0 - .046, .165 + j * .030), (x0 - .046, .195 + j * .030), (x0, .195 + j * .030)], '#fdf6e4')
        both(pin)
    # number roundels
    pos = dict(red=(-.075, .30, .115), blue=(-.005, .275, .092), green=(-.02, .315, .122), yellow=(-.012, .368, .125))[s.name]

    def roundel(cc, dd, k):
        cc.disc(pos[:2], pos[2], '#fdfaf0')
        dd.disc(pos[:2], pos[2], flat)
        cc.line(np.array(pos[:2]) + circle2(pos[2] * .93, 60), .009, '#161412', closed=True)
        cc.digit(s.number, pos[:2], pos[2] * 1.18, pos[2] * .26, '#161412', mirror=(k == 'left'))
    both(roundel)
    if s.name in ('yellow', 'green'):
        cx = -.27 if s.name == 'yellow' else -.45
        r = .15
        c['top'].disc((cx, 0), r, '#fdfaf0')
        c['top'].line(np.array((cx, 0)) + circle2(r * .93, 60), .011, '#161412', closed=True)
        c['top'].digit(s.number, (cx, 0), r * 1.2, r * .26, '#161412', rot=-pi / 2)
    # panel gaps, handles and seams (colour and height)
    gap = .0085

    def seam(k, pts, closed=False):
        c[k].line(pts, gap, dark, closed)
        d[k].line(pts, gap * 1.3, (metal[0], 140, 40), closed)

    from .geo import chaikin
    door = chaikin(np.array(DOORS[s.name]), 2, True)
    for k in sides:
        seam(k, door, True)
        hx, hz = dict(red=(-.22, .405), blue=(-.25, .365), green=(-.19, .445), yellow=(-.16, .478))[s.name]
        c[k].line([(hx, hz), (hx + .075, hz)], .017, '#e9e9ea')
        d[k].line([(hx, hz), (hx + .075, hz)], .020, (255, 30, 255))
        if s.name == 'green':
            seam(k, [(-.285, .15), (-.285, .5)])
            seam(k, [(-.61, .5), (-.60, .46), (-.52, .40)])
        c[k].disc(dict(red=(-.62, .43), blue=(-.52, .385), green=(-.66, .44), yellow=(-.62, .36))[s.name], .026, dark)
        c[k].disc(dict(red=(-.62, .43), blue=(-.52, .385), green=(-.66, .44), yellow=(-.62, .36))[s.name], .020,
                  '#d9d9dc' if s.name != 'yellow' else '#d8a520')
    hood = dict(red=[(.27, .335), (.90, .345), (.955, .25), (.955, -.25), (.90, -.345), (.27, -.335)],
                blue=[(.44, .27), (.72, .215), (.95, .20), (.95, -.20), (.72, -.215), (.44, -.27)],
                green=[(.36, .345), (.88, .335), (.92, .29), (.92, -.29), (.88, -.335), (.36, -.345)],
                yellow=[(.34, .27), (.62, .235), (.84, .15), (.885, 0), (.84, -.15), (.62, -.235), (.34, -.27)])[s.name]
    seam('top', chaikin(np.array(hood), 2, True), True)
    deck = dict(red=[(-.93, .30), (-.99, .31), (-.99, -.31), (-.93, -.30)], blue=[(-.52, .24), (-.93, .27), (-.93, -.27), (-.52, -.24)],
                green=[(-.80, .32), (-.90, .32), (-.90, -.32), (-.80, -.32)], yellow=[(-.60, .2), (-.86, .15), (-.92, 0), (-.86, -.15), (-.60, -.2)])[s.name]
    seam('top', chaikin(np.array(deck), 2, True), True)
    save(assemble(c), cp)
    save(assemble(d), dp)
    return cp, dp


# ---------------------------------------------------------------- wheels

def wheel(style, r, w):
    """Wheel centred on the origin, axle along Y, outer face towards +Y."""
    h = w / 2
    rr = r * .66
    prof = [(rr * .98, -h * .80), (rr * 1.04, -h * .93), (r * .86, -h * 1.0), (r * .955, -h * .90), (r * .99, -h * .66), (r, -h * .42), (r, 0),
            (r, h * .42), (r * .99, h * .66), (r * .955, h * .90), (r * .86, h * 1.0), (rr * 1.04, h * .93), (rr * .98, h * .80)]
    n = 72
    m = lathe(catmull(np.array(prof), 5), n, 'rubber', cap=False)
    # tread: alternate grooves pressed into the shoulder and crown
    a = np.arctan2(m.v[:, 1], m.v[:, 0])
    rad = np.hypot(m.v[:, 0], m.v[:, 1])
    lug = 24 if style == 'rally' else 36
    depth = .011 if style == 'rally' else .005
    g = (np.sin(a * lug + np.sign(m.v[:, 2]) * 1.2) > .55) * (rad > r * .93)
    grv = (np.abs(np.abs(m.v[:, 2]) - h * .28) < h * .07) * (rad > r * .97)
    k = 1 - (depth * g + .006 * grv) / r
    m.v[:, :2] *= k[:, None]
    parts = [m]
    face = h * .80
    if style == 'white':  # whitewall and moon cap
        parts.append(lathe([(rr * 1.02, h * .93), (rr * 1.05, h * 1.015), (r * .83, h * 1.035), (r * .855, h * .99)], 64, 'whitewall', cap=False))
        cap = [(rr * 1.0, face * .8), (rr * .99, face * 1.08), (rr * .93, face * 1.13), (rr * .86, face * 1.02), (rr * .80, face * 1.00)]
        parts.append(lathe(cap, 64, 'cream_paint', cap=False))
        parts.append(lathe([(rr * .80, face * 1.0), (rr * .74, face * 1.20), (rr * .52, face * 1.42), (rr * .26, face * 1.53), (0, face * 1.56)], 64, 'chrome', cap=False))
    else:
        rim = {'muscle': 'chrome', 'turbine': 'gunmetal', 'rally': 'white_paint'}[style]
        parts.append(lathe([(rr * .90, -h * .7), (rr * .99, -h * .8), (rr * 1.03, 0), (rr * 1.03, face * .95), (rr * .99, face * 1.12), (rr * .93, face * 1.05),
                            (rr * .885, face * .5), (rr * .87, -h * .55)], 64, rim, cap=False))
        parts.append(lathe([(0, -h * .5), (rr * .9, -h * .5), (rr * .9, -h * .45), (0, -h * .45)], 40, 'dark_metal', cap=False))
        parts.append(lathe([(0, -.02), (rr * .62, -.02), (rr * .64, 0), (rr * .62, .012), (0, .012)], 48, 'brushed', cap=False))
        if style == 'muscle':
            for i in range(5):
                q = np.array([(0.0, .115), (.30, .105), (.62, .085), (.90, .125), (.90, -.125), (.62, -.085), (.30, -.105), (0., -.115)]) * rr
                parts.append(extrude(q, face * .62, .012, 2, rim).at(0, 0, face * .32).rz(i * tau / 5))
            parts.append(lathe([(rr * .30, face * .5), (rr * .30, face * 1.02), (rr * .25, face * 1.12), (0, face * 1.16)], 40, rim, cap=False))
            for i in range(5):
                an = (i + .5) * tau / 5
                parts.append(lathe([(rr * .045, 0), (rr * .045, .02), (0, .026)], 8, 'dark_metal').at(cos(an) * rr * .2, sin(an) * rr * .2, face * 1.08))
        elif style == 'turbine':
            for i in range(10):
                q = np.array([(.10, .035), (.5, .055), (.91, .10), (.91, -.02), (.5, -.035), (.10, -.035)]) * rr
                parts.append(extrude(q, face * .45, .008, 2, rim).at(0, 0, face * .48).rz(i * tau / 10))
            parts.append(lathe([(rr * .24, face * .4), (rr * .24, face * .98), (rr * .20, face * 1.08), (0, face * 1.10)], 6, 'orange_gloss', cap=False))
            parts.append(torus(rr * .955, rr * .035, 64, 8, 'orange_gloss').at(0, 0, face * 1.08))
        else:
            disc = [(rr * .89, face * .72), (rr * .74, face * .92), (rr * .40, face * .98), (rr * .30, face * .80), (0, face * .80)]
            parts.append(lathe(disc, 64, rim, cap=False))
            for i in range(8):
                an = i * tau / 8
                parts.append(ball(rr * .105, 12, 'black_satin', sz=(1, 1, .35)).at(cos(an) * rr * .60, sin(an) * rr * .60, face * .935))
            parts.append(lathe([(rr * .2, face * .75), (rr * .19, face * 1.0), (rr * .1, face * 1.06), (0, face * 1.07)], 24, 'black_satin', cap=False))
    return join(parts).rx(-pi / 2)


# ---------------------------------------------------------------- trim

def lamp(c, r, d=(1, 0, 0), rim='chrome', glass='headlight', depth=.03, dome=.35):
    """Round lamp: chrome bezel, reflector and a domed lens facing d."""
    from .geo import frame_z, mtx
    m = join([lathe([(r * 1.02, -depth), (r * 1.16, -depth * .2), (r * 1.18, depth * .35), (r * 1.10, depth * .62), (r * .98, depth * .5), (r * .96, 0)], 48, rim, cap=False),
              lathe([(r * .98, depth * .28), (r * .8, depth * .28 + r * dome * .36), (r * .5, depth * .28 + r * dome * .74), (0, depth * .28 + r * dome)], 48, glass, cap=False)])
    return m.xf(mtx(frame_z(d), c))


def patch(fn, poly, off, mat, rings=10, top=.7):
    """Smooth lens or badge that follows the body skin exactly, bounded by a plan-view polygon."""
    c = poly.mean(0)
    t = np.linspace(0, 1, rings)[:, None, None]
    q = c + (poly[None] - c) * t
    p = trace(fn, np.column_stack([q.reshape(-1, 2), np.full(q.shape[0] * q.shape[1], top)]), (0, 0, -1))
    edge = np.repeat(np.linspace(0, 1, rings), len(poly))
    p[:, 2] += off * (1 - .9 * edge ** 6)
    g = grid(p.reshape(rings, len(poly), 3), cv=True, mat=mat)
    return _face_up(g)


def _face_up(m):
    a, b, c = (m.v[m.q[:, i]] for i in (1, 2, 3))
    if np.cross(b - a, c - a)[:, 2].sum() < 0:
        m.q, m.quv = m.q[:, ::-1], m.quv[:, ::-1]
    return m


def hug(fn, ys, z, x0, off=0., sgn=1):
    """Points on the body skin at height z seen from the front (sgn 1) or rear (-1)."""
    o = np.stack([np.full(len(ys), x0 * sgn), ys, np.full(len(ys), z)], 1)
    p = trace(fn, o, (-sgn, 0, 0))
    p[:, 0] += off * sgn
    return p


def bumper(low, z, half, r, sgn=1, off=.028, mat='chrome', wrap=.10, tall=1.5):
    """Wrap-around bumper bar following the nose of the car."""
    ys = np.linspace(-half, half, 41)
    p = hug(low, ys, z, 1.3, off, sgn)
    x = p[:, 0]
    x = np.convolve(np.pad(x, 4, mode='edge'), np.ones(9) / 9, 'valid')
    p[:, 0] = x
    e0 = p[0] + A(-sgn * wrap, -.022, 0)
    e1 = p[-1] + A(-sgn * wrap, .022, 0)
    path = catmull(np.concatenate([[e0], p[2:-2:3], [e1]]), 8)
    sec = rrect(r * 2, r * 2 * tall, r * .9, 5)
    return sweep(path, sec, mat=mat)


def interior(s):
    """Simple dark cabin: seats, dash and steering wheel, visible through the glass."""
    top = max(p[1] for p in s.gh)
    z = .30
    h = top - .30
    out = [rbox(.95, .60, .06, .02, 2, 'cabin').at(-.18, 0, z - .03)]
    for y in (-.15, .15):
        out.append(rbox(.20, .19, .07, .03, 3, 'seat').at(-.07, y, z + .04))
        out.append(rbox(.07, .19, h * .55, .03, 3, 'seat').ry(-.22).at(-.20, y, z + .05 + h * .25))
        out.append(rbox(.05, .11, .06, .02, 3, 'seat').ry(-.22).at(-.245, y, z + .07 + h * .56))
    dash = s.shield[0][1] - .02
    out.append(rbox(.12, .56, .07, .03, 3, 'cabin').at(.16, 0, dash - .045))
    out.append(torus(.055, .010, 24, 8, 'black_satin').ry(-1.05).at(.055, .15, dash - .02))
    return join(out)


def chassis(s):
    out = [rbox(1.62, .54, .05, .02, 2, 'dark_metal').at(0, 0, .115)]
    for wx, r, w, ra in s.wheels:
        out.append(tube([(wx, -.34, r), (wx, .34, r)], .022, 10, 'dark_metal'))
    out.append(rbox(.40, .22, .05, .02, 2, 'brushed').at(.45, 0, .10))
    out.append(tube([(.3, .10, .085), (-.4, .10, .08), (-.9, .16, .09)], .022, 10, 'brushed'))
    return join(out)


def trim(s, shell, low):
    P = []
    lowf = lambda p: low(p)
    if s.name == 'red':
        P += [bumper(lowf, .185, .37, .024, 1, .030), bumper(lowf, .215, .38, .024, -1, .030)]
        for y in (-.305, .305):
            x = hug(lowf, A(y), .302, 1.3)[0, 0]
            P.append(lamp((x - .025, y, .302), .056, (1, np.sign(y) * .10, 0)))
        for i in range(5):
            P.append(tube([(.992, -.21, .252 + i * .021), (1.0, 0, .252 + i * .021), (.992, .21, .252 + i * .021)], .0045, 6, 'chrome'))
        P.append(rbox(.02, .44, .11, .01, 2, 'black_satin').at(.955, 0, .295))
        P.append(rbox(.012, .05, .05, .01, 3, 'chrome').rx(pi / 4).at(1.004, 0, .295))
        for sg in (-1, 1):
            for i in range(3):
                P.append(rbox(.02, .082, .046, .012, 3, 'taillight').at(-1.0, sg * (.115 + i * .092), .395))
            P.append(tube([(.33, sg * .425, .095), (.0, sg * .432, .092), (-.32, sg * .438, .092), (-.36, sg * .455, .092)], .026, 14, 'chrome'))
            for i in range(4):
                P.append(tube([(.40 - i * .07, sg * .36, .17), (.36 - i * .07, sg * .425, .125), (.28 - i * .07, sg * .428, .095)], .014, 8, 'chrome'))
        P.append(rbox(.02, .14, .022, .006, 2, 'black_satin').at(.55, 0, .488))
        for sg in (-1, 1):
            P.append(tube([(.30, sg * .10, .478), (.30, sg * .10, .512)], .008, 8, 'chrome'))
        sp = np.array([(-.94, -.40, .505), (-.975, -.25, .528), (-.985, 0, .533), (-.975, .25, .528), (-.94, .40, .505)])
        P.append(sweep(catmull(sp, 10), rrect(.085, .020, .009, 4), mat='paint_plain_red'))
    if s.name == 'blue':
        P.append(sweep(catmull(hug(lowf, np.linspace(-.36, .36, 13), .10, 1.3, .035), 5), rrect(.13, .016, .007, 4), mat='black_satin'))
        P.append(rbox(.02, .56, .055, .01, 2, 'black_satin').at(.955, 0, .135))
        for i in range(7):
            P.append(rbox(.012, .008, .055, .003, 1, 'gunmetal').at(.985, -.24 + i * .08, .135))
        for sg in (-1, 1):
            q = fillet([(.90, .235, .03), (.68, .375, .03), (.76, .425, .03), (.95, .345, .03)]) * (1, sg)
            P.append(patch(shell, q, .004, 'black_gloss'))
            for e, r in ((.0, .0095), (.030, .0065)):
                st = catmull(np.array([(.735 - e, sg * .378), (.80 - e, sg * .352), (.875 - e, sg * .300), (.915 - e, sg * .322)]), 8)
                P.append(tube(trace(shell, np.column_stack([st, np.full(len(st), .6)]), (0, 0, -1)) + (0, 0, .006), r, 8, 'headlight'))
            for i in (0, 1):
                P.append(lamp((-.975, sg * (.30 - i * .105), .345), .038, (-1, 0, 0), 'gunmetal', 'taillight', .02, .3))
            P.append(tube([(-.90, sg * .055, .20), (-1.02, sg * .055, .205)], .028, 16, 'chrome', round_caps=False))
            P.append(tube([(-1.0, sg * .055, .205), (-1.021, sg * .055, .205)], .021, 16, 'black_satin', round_caps=False))
            P.append(extrude([(-.80, .44), (-.90, .44), (-.965, .625), (-.90, .625)], .014, .005, 2, 'gunmetal').rx(pi / 2).at(0, sg * .20 + .007, 0))
            P.append(extrude(fillet([(-.80, .565, .02), (-1.04, .585, .02), (-1.05, .69, .02), (-.84, .665, .03)]), .012, .004, 2, 'paint_plain_blue').rx(pi / 2).at(0, sg * .425 + .006, 0))
            P.append(rbox(.24, .04, .10, .015, 2, 'black_satin').at(-.27, sg * .425, .285))
            m = join([ball(1, 20, 'paint_plain_blue', sz=(.045, .030, .026)).at(.30, sg * .435, .445), tube([(.31, sg * .36, .405), (.30, sg * .43, .44)], .008, 8, 'black_satin')])
            P.append(m)
        t = np.linspace(0, 1, 15)
        up = np.stack([-.80 - .24 * t, .625 + .030 * np.sqrt(t) - .012 * t + .02 * t * t], 1)
        lo = np.stack([-.80 - .24 * t, .625 - .010 * np.sin(pi * t) + .025 * t], 1)
        foil = np.concatenate([up, lo[-2:0:-1]])
        P.append(extrude(foil, .85, .003, 1, 'paint_plain_blue').rx(pi / 2).at(0, .425, 0))
        P.append(rbox(.12, .50, .05, .01, 2, 'black_satin').at(-.93, 0, .135))
        for i in range(5):
            P.append(rbox(.14, .010, .07, .003, 1, 'gunmetal').at(-.95, -.2 + i * .1, .13))
    if s.name == 'green':
        P.append(sweep(catmull(hug(lowf, np.linspace(-.37, .37, 15), .235, 1.3, .012), 4), rrect(.035, .055, .014, 4), mat='black_satin'))
        P.append(rbox(.02, .66, .10, .01, 2, 'black_satin').at(.935, 0, .335))
        for sg in (-1, 1):
            P.append(rbox(.03, .12, .080, .014, 3, 'headlight').at(.952, sg * .258, .337))
            P.append(rbox(.02, .135, .095, .014, 3, 'chrome').at(.944, sg * .258, .337))
            P.append(rbox(.02, .115, .075, .012, 3, 'taillight').at(-.932, sg * .275, .40))
            P.append(rbox(.02, .045, .075, .012, 3, 'amber').at(-.932, sg * .192, .40))
            for i, y in enumerate((.075, .215)):
                P.append(join([lathe([(0, -.05), (.045, -.045), (.064, -.02), (.068, .0)], 32, 'black_satin', cap=False).ry(pi / 2).at(1.0, sg * y, .425),
                               lamp((1.0, sg * y, .425), .062, (1, 0, 0), 'chrome', 'foglight', .02, .28)]))
            for wx in (.585, -.565):
                P.append(rbox(.014, .115, .115, .005, 2, 'red_gloss').ry(.12).at(wx - .235, sg * .405, .135))
            m = join([rbox(.05, .055, .045, .015, 3, 'black_satin').at(.20, sg * .43, .545), tube([(.21, sg * .37, .52), (.20, sg * .42, .54)], .009, 8, 'black_satin')])
            P.append(m)
            P.append(tube([(.02, sg * .25, .52), (-.08, sg * .235, .69), (-.55, sg * .235, .69), (-.75, sg * .26, .50)], .012, 8, 'brushed'))
        P.append(tube([(.985, -.27, .372), (.985, .27, .372)], .010, 8, 'black_satin'))
        P.append(rbox(.02, .12, .028, .008, 2, 'black_satin').at(.014, 0, .757))
        w = np.stack([-.68 - .22 * np.linspace(0, 1, 9), .735 + .035 * np.linspace(0, 1, 9) ** 1.5], 1)
        w = np.concatenate([w, (w - (0, .018))[::-1]])
        P.append(extrude(w, .60, .004, 1, 'black_gloss').rx(pi / 2).at(0, .30, 0))
        P.append(tube([(-.80, .24, .72), (-.88, .24, 1.02)], .004, 6, 'dark_metal'))
        P.append(tube([(-.93, .20, .12), (-1.0, .20, .12)], .026, 14, 'chrome', round_caps=False))
        P.append(rbox(.05, .72, .06, .02, 2, 'black_satin').at(-.945, 0, .235))
    if s.name == 'yellow':
        P += [bumper(lowf, .165, .20, .019, 1, .045, wrap=.03), bumper(lowf, .175, .20, .019, -1, .045, wrap=.03)]
        for sg in (-1, 1):
            P.append(tube([(.985, sg * .19, .165), (.96, sg * .27, .165), (.90, sg * .36, .165), (.82, sg * .425, .165)], .021, 14, 'chrome'))
            P.append(tube([(-.985, sg * .19, .175), (-.96, sg * .27, .175), (-.90, sg * .37, .175), (-.82, sg * .43, .175)], .021, 14, 'chrome'))
            P.append(tube([(1.02, sg * .10, .125), (1.032, sg * .10, .165), (1.02, sg * .10, .222)], .017, 12, 'chrome'))
            P.append(tube([(-1.02, sg * .10, .135), (-1.032, sg * .10, .175), (-1.02, sg * .10, .232)], .017, 12, 'chrome'))
            # headlight pods read as friendly eyes, with a brow over each
            P.append(lathe([(0, -.16), (.05, -.14), (.085, -.07), (.096, 0), (.096, .02)], 40, 'paint_plain_yellow', cap=False).ry(pi / 2).at(.845, sg * .335, .345))
            P.append(lamp((.868, sg * .335, .345), .082, (1, sg * .06, .04), 'chrome', 'headlight', .034, .42))
            a = np.linspace(-1.05, 1.05, 14)
            br = np.stack([np.full(14, .895) + .012 * np.cos(a), sg * .335 + .098 * np.sin(a), .345 + .098 * np.cos(a)], 1)
            P.append(sweep(br, rrect(.022, .055, .009, 4), mat='paint_plain_yellow', up=(1, 0, 0)))
            P.append(join([lathe([(.0, -.03), (.03, -.02), (.034, 0)], 20, 'chrome', cap=False).ry(-pi / 2).at(-.885, sg * .335, .30),
                           ball(.032, 20, 'taillight', sz=(.5, 1, 1.2)).at(-.892, sg * .335, .30)]))
            P.append(join([ball(1, 20, 'chrome', sz=(.022, .034, .034)).at(.275, sg * .44, .585), tube([(.26, sg * .345, .53), (.275, sg * .42, .575)], .006, 8, 'chrome')]))
        for i in range(9):
            y = -.145 + i * .03625
            z0 = .235 + .9 * y * y
            P.append(tube([(.945 - 1.6 * y * y, y, z0 - .034), (.958 - 1.6 * y * y, y, z0), (.935 - 1.6 * y * y, y, z0 + .034)], .0052, 8, 'chrome'))
        P.append(rbox(.02, .33, .09, .01, 2, 'black_satin').at(.875, 0, .245))
        nose = trace(shell, [(x, 0, .9) for x in np.linspace(.90, .32, 9)], (0, 0, -1))
        P.append(tube(nose + (0, 0, .003), .0085, 8, 'chrome'))
        P.append(ball(1, 20, 'chrome', sz=(.045, .014, .020)).at(*(nose[1] + (0, 0, .018))))
        for y in (-.235, .235):
            P.append(tube([(.10, y, .775), (-.42, y, .765)], .010, 10, 'chrome'))
            for x in (.05, -.36):
                P.append(tube([(x, y, .70), (x, y, .772)], .009, 8, 'chrome'))
        for x in (.0, -.17, -.34):
            P.append(tube(catmull(np.array([(x, -.235, .772), (x, -.10, .806), (x, .10, .806), (x, .235, .772)]), 6), .008, 8, 'chrome'))
    return join(P)


def windup_key():
    """Brass butterfly key, axis along -X."""
    loop = []
    for sg in (-1, 1):
        a = np.linspace(0, tau, 40, endpoint=False)
        p = np.stack([np.zeros(40), sg * (.085 + .062 * np.cos(a)), .052 * np.sin(a)], 1)
        loop.append(tube(p, .017, 10, 'brass', closed=True))
    return join(loop + [tube([(.10, 0, 0), (-.02, 0, 0)], .018, 12, 'brass'), ball(.032, 16, 'brass')])


SPECS = dict(red=RED, blue=BLUE, green=GREEN, yellow=YELLOW)
STYLE = dict(red='muscle', blue='turbine', green='rally', yellow='white')


def define_materials():
    D = bl.define
    s = bl.srgb
    D('rubber', color=s('#17171a'), rough=.72, spec=.35, bump=(60, .10, .01))
    D('whitewall', color=s('#efe9dc'), rough=.55)
    D('chrome', color=(.86, .86, .88), metal=1., rough=.09)
    D('brushed', color=(.55, .55, .58), metal=1., rough=.32)
    D('gunmetal', color=(.13, .135, .15), metal=.9, rough=.28, coat=.6)
    D('dark_metal', color=(.06, .06, .068), metal=.7, rough=.45)
    D('brass', color=(.86, .56, .17), metal=1., rough=.20)
    D('black_satin', color=(.012, .012, .014), rough=.42)
    D('black_gloss', color=(.010, .010, .012), rough=.15, coat=1.)
    D('white_paint', color=s('#f4f2ea'), rough=.3, coat=.8)
    D('cream_paint', color=s('#fff0cc'), rough=.3, coat=.8)
    D('orange_gloss', color=s('#ff6a10'), rough=.3, coat=.8)
    D('red_gloss', color=s('#c8171b'), rough=.35, coat=.5)
    D('cabin', color=(.05, .045, .05), rough=.6)
    D('seat', color=s('#b5502c'), rough=.5)
    D('headlight', color=(.95, .95, .92), rough=.06, metal=.35, coat=1., emit=(1, .86, .62), estr=1.6)
    D('foglight', color=(1., .72, .12), rough=.08, metal=.3, coat=1., emit=(1, .55, .08), estr=.7)
    D('taillight', color=(.55, .008, .010), rough=.10, coat=1., emit=(1, .02, .01), estr=.5)
    D('amber', color=(.9, .28, .01), rough=.10, coat=1., emit=(1, .25, .0), estr=.25)
    for k in SPECS:
        D(f'paint_plain_{k}', color=s(PAINT[k]), rough=.28, metal=.74 if k != 'yellow' else .14, coat=1., coat_rough=.03)

    def glass(n, out):
        # tinted toy glazing: clear at normal incidence, mirror-like at grazing angles
        f = n.add('ShaderNodeFresnel', {'IOR': 1.65})
        t = n.add('ShaderNodeBsdfTransparent', {'Color': (.66, .74, .76)})
        g = n.add('ShaderNodeBsdfAnisotropic', {'Color': (1, 1, 1), 'Roughness': .03})
        mx = n.add('ShaderNodeMixShader')
        n.set(mx.inputs[0], n.math('ADD', n.math('MULTIPLY', f, 1.1), .06, clamp=True))
        n.t.links.new(t.outputs[0], mx.inputs[1])
        n.t.links.new(g.outputs[0], mx.inputs[2])
        n.t.links.new(mx.outputs[0], out.inputs[0])
    D('car_glass', custom=glass)


def seals(s, v):
    """1 on the rubber gasket around each glass opening, fading to 0 on the paint."""
    x, y, z = v[:, 0], v[:, 1], v[:, 2]
    ay = np.abs(y)
    q = np.full(len(v), 1.)
    cabin = z > min(p[1] for p in s.windows[0]) - .05
    for w in s.windows:
        q = np.minimum(q, np.where((ay > .16) & cabin, sdf.poly2(x, z, fillet([(*p, .022) for p in w])), 1))
    q = np.minimum(q, np.where((x > s.sx) & cabin, sdf.poly2(y, z, fillet([(*p, .02) for p in s.shield])), 1))
    rear = np.array(s.rear) if s.name == 'yellow' else fillet([(*p, .02) for p in s.rear])
    q = np.minimum(q, np.where((x < s.rx) & cabin, sdf.poly2(y, z, rear), 1))
    return 1 - ramp(q, .010, .018)


def batter(m):
    """Dented copy of a body shell: pressed-in corners and a crumpled roof edge."""
    o = m.copy()
    n = m.n
    d = np.zeros(len(m.v))
    for c, r, k in (((.82, -.30, .34), .20, .050), ((.60, .40, .33), .17, .035), ((-.30, -.16, .77), .24, .055), ((-.78, -.32, .30), .20, .045), ((-.05, -.40, .30), .16, .022), ((.45, .05, .48), .16, .020), ((-.62, .36, .36), .16, .035)):
        q = np.linalg.norm(m.v - np.array(c), axis=1) / r
        d += k * np.exp(-q ** 2 * 1.6) * (1 + .25 * np.sin(q * 7))
    o.v = m.v - n * d[:, None]
    o.n = None
    o.attr = dict(m.attr)
    return o


def paint_battered():
    """Scuffs, chips and crayon-coloured scrapes over the clean yellow atlas."""
    out = os.path.join(bl.TEX, 'car_yellow_worn.png')
    if os.path.exists(out):
        return out
    from PIL import ImageDraw
    im = Image.open(os.path.join(bl.TEX, 'car_yellow_col.png')).convert('RGB')
    a = np.asarray(im, float)
    n = fbm(1024, 512, 10, 5, 77)
    grime = np.asarray(Image.fromarray((np.clip((n - .50) * 4.2, 0, 1) * 255).astype(np.uint8)).resize(im.size, Image.BICUBIC), float) / 255
    a = a * (1 - .46 * grime[..., None]) + np.array([92, 66, 48]) * (.46 * grime[..., None])
    im = Image.fromarray(a.astype(np.uint8))
    d = ImageDraw.Draw(im)
    r = np.random.default_rng(12)
    for i in range(260):
        x, y = r.uniform(0, AW), r.uniform(0, AH)
        L, t = r.uniform(30, 260), r.normal(0, .28)
        c = [(235, 232, 226), (120, 96, 70), (40, 86, 200), (214, 70, 20), (60, 50, 44)][int(r.integers(0, 5))]
        for j in range(int(r.integers(1, 5))):
            o = j * r.uniform(4, 10)
            d.line([(x, y + o), (x + L * cos(t) * r.uniform(.6, 1), y + o + L * sin(t))], fill=c, width=int(r.integers(1, 5)))
    for i in range(160):
        x, y, q = r.uniform(0, AW), r.uniform(0, AH), r.uniform(3, 15)
        d.polygon([(x + q * cos(k) * r.uniform(.5, 1.2), y + q * sin(k) * r.uniform(.5, 1.2)) for k in np.linspace(0, tau, 7)[:-1]], fill=(150, 146, 140))
    return save(im, out)


def meshes(s, h=H):
    """All geometry for one car, cached between builds."""
    def make():
        shell, green, low = body_fields(s)
        lo, hi = (-1.12, -.56, .03), (1.12, .56, .86)
        body = atlas_uv(sdf.polygonise(shell, lo, hi, h, f'paint_{s.name}'))
        body.attr['seal'] = seals(s, body.v)
        return dict(
            body=body,
            glass=sdf.polygonise(lambda p: smax(green(p) + .011, .30 - p[2], .01), (-1.0, -.45, .28), (.6, .45, .84), h * 1.6, 'car_glass'),
            cabin=interior(s) + chassis(s), trim=trim(s, shell, low),
            wf=wheel(STYLE[s.name], s.wheels[0][1], s.wheels[0][2]), wr=wheel(STYLE[s.name], s.wheels[1][1], s.wheels[1][2]))
    import sys
    return cache.mesh(f'car_{s.name}', [sys.modules[__name__], geo, sdf, h], make)


def paint_missing(k):
    if not os.path.exists(os.path.join(bl.TEX, f'car_{k}_dat.png')):
        paint_car(SPECS[k])


class Car:
    """Object hierarchy: root (track contact) > body (suspension, roll) and four wheel pivots."""

    def __init__(self, s, coll, h=H):
        n = s.name
        self.s = s
        cp, dp = os.path.join(bl.TEX, f'car_{n}_col.png'), os.path.join(bl.TEX, f'car_{n}_dat.png')
        if not (os.path.exists(cp) and os.path.exists(dp)):
            paint_car(s)
        bl.define(f'paint_{n}', tex=cp, data=dp, coat=1., coat_rough=.025, rough=.3, mask='seal')
        parts = meshes(s, h)
        body, glass = parts['body'], parts['glass']
        self.root = bl.empty(f'car_{n}', coll)
        self.root.scale = (SCALE,) * 3
        self.body = bl.obj(body, f'{n}_body', coll, parent=self.root)
        self.worn = None
        if n == 'yellow':
            bl.define('paint_yellow_worn', tex=paint_battered(), data=dp, coat=.55, coat_rough=.16, rough=.4, mask='seal')
            self.worn = bl.obj(batter(body).mat('paint_yellow_worn'), 'yellow_body_worn', coll, parent=self.root)
        self.glass = bl.obj(glass, f'{n}_glass', coll, parent=self.body)
        self.cabin = bl.obj(parts['cabin'], f'{n}_cabin', coll, sharp=40, parent=self.body)
        self.trim = bl.obj(parts['trim'], f'{n}_trim', coll, sharp=40, parent=self.body)
        self.key = None
        if n == 'yellow':
            self.key = bl.obj(windup_key(), 'yellow_key', coll, sharp=40, parent=self.body, loc=(-1.0, 0, .40))
        self.wheels, self.steer = [], []
        for (wx, r, w, ra) in s.wheels:
            me = None
            for sg in (1, -1):
                tag = ('F' if wx > 0 else 'R') + ('L' if sg > 0 else 'R')
                st = bl.empty(f'{n}_hub_{tag}', coll, self.root, (wx, sg * s.inset, r))
                m = parts['wf' if wx > 0 else 'wr']
                if sg < 0:
                    m = m.scale(1, -1, 1)
                o = bl.obj(m, f'{n}_wheel_{tag}', coll, sharp=38, parent=st)
                self.steer.append(st)
                self.wheels.append(o)
        self.radii = [s.wheels[0][1]] * 2 + [s.wheels[1][1]] * 2


def build(coll, which=('red', 'blue', 'green', 'yellow'), h=H):
    define_materials()
    return {k: Car(SPECS[k], coll, h) for k in which}
