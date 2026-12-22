"""Track furniture and the toy cast: blocks, arch, grandstand, trophy, robot referee, spectators."""
from math import cos, pi, sin, tau

import numpy as np

from . import bl, sdf
from .geo import (A, M, arc, ball, catmull, chaikin, circle2, extrude, frame_z, grid, heart, join, lathe, lerp, mtx, ramp, rbox, rot,
                  rrect, star, sweep, torus, tube, unit)
from .paint import Canvas, save
from .sdf import smax, smin

PAL = ['b_red', 'b_yellow', 'b_blue', 'b_green', 'b_orange', 'b_purple', 'b_wood']


def define_materials():
    D = bl.define
    s = bl.srgb
    pl = dict(rough=.30, coat=.55, coat_rough=.08, spec=.5)
    D('t_blue', color=s('#0f57f2'), rough=.24, coat=.7, coat_rough=.06)
    D('t_orange', color=s('#ff5806'), rough=.24, coat=.7, coat_rough=.06)
    D('t_yellow', color=s('#ffc814'), rough=.25, coat=.6)
    D('m_white', color=s('#fbf7ee'), rough=.4)
    D('m_black', color=s('#17171c'), rough=.4)
    for n, c in (('red', '#dc2a25'), ('yellow', '#ffbf1f'), ('blue', '#2a6fdb'), ('green', '#3fa648'), ('orange', '#fb7a1e'), ('purple', '#8a4fc0'),
                 ('pink', '#f2759f'), ('teal', '#23a79f'), ('white', '#f7f1e6'), ('cream', '#fbe6bf'), ('black', '#1c1b20')):
        D('b_' + n, color=s(c), vary=.06, vary_scale=2., **pl)
    D('b_wood', color=s('#e0b17a'), rough=.45, coat=.25, vary=.18, vary_scale=5.)
    D('peg_skin', color=s('#f3c79a'), rough=.42, coat=.3)
    D('peg_skin2', color=s('#b97a4e'), rough=.42, coat=.3)
    D('peg_skin3', color=s('#7a4a30'), rough=.42, coat=.3)
    D('tin_blue', color=s('#3b86c4'), metal=.55, rough=.30, coat=.7)
    D('tin_red', color=s('#d23a2c'), metal=.45, rough=.30, coat=.7)
    D('tin', color=(.70, .71, .74), metal=1., rough=.26)
    D('bulb', color=(1., .85, .35), rough=.15, emit=(1., .72, .22), estr=2.4)
    D('eye_glow', color=(.4, 1., .9), rough=.2, emit=(.30, 1., .82), estr=2.2)
    D('gold_cup', color=(1., .66, .18), metal=1., rough=.14)
    D('plush_brown', color=s('#a8703f'), rough=.95, sheen=.8, sheen_rough=.5, spec=.1, bump=(34, .9, .05))
    D('plush_cream', color=s('#f0d6ad'), rough=.95, sheen=.8, sheen_rough=.5, spec=.1, bump=(34, .9, .05))
    D('plush_grey', color=s('#b9b4c6'), rough=.95, sheen=.8, sheen_rough=.5, spec=.1, bump=(34, .9, .05))
    D('plush_pink', color=s('#f3b1bf'), rough=.95, sheen=.6, spec=.1)
    D('duck', color=s('#ffd21f'), rough=.32, coat=.5, sss=.1, sss_scale=.05)
    D('dino', color=s('#5fbf5a'), rough=.38, coat=.4, vary=.25, vary_scale=4.)
    D('bead', color=(.012, .010, .012), rough=.08, coat=1.)


# ---------------------------------------------------------------- blocks

def block(kind):
    """Canonical building blocks, standing on z = 0 and centred in XY."""
    if kind == 'cube':
        m = rbox(.95, .95, .95, .07, 3).at(0, 0, .475)
        for s in (-1, 1):       # raised star panel on two faces
            m = join([m, extrude(star(5, .28, .13, 1), .03, .012, 2, 'b_cream').rx(pi / 2).at(0, .030 / 2 + s * .475, .475)])
        return m
    if kind == 'half':
        return rbox(.95, .95, .475, .06, 3).at(0, 0, .2375)
    if kind == 'cyl':
        return lathe([(.40, 0), (.45, .03), (.46, .07), (.46, .88), (.45, .92), (.40, .95)], 40)
    if kind == 'spool':
        return lathe(catmull(np.array([(.47, 0), (.50, .05), (.50, .16), (.40, .24), (.34, .47), (.40, .71), (.50, .79), (.50, .90), (.47, .95)]), 4), 40)
    if kind == 'long':
        return rbox(1.95, .95, .475, .07, 3).at(0, 0, .2375)
    if kind == 'arch':
        o = np.concatenate([[(-.975, 0), (-.50, 0)], arc(0, 0, .50, pi, 0, 18)[1:-1], [(.50, 0), (.975, 0), (.975, .95), (-.975, .95)]])
        return extrude(o[::-1] if False else o, .95, .05, 3).rx(pi / 2).at(0, .475, 0)
    if kind == 'tri':
        return extrude([(-.475, 0), (.475, 0), (0, .80)], .95, .05, 3).rx(pi / 2).at(0, .475, 0)
    if kind == 'brick':
        m = [rbox(1.55, .78, .50, .035, 2).at(0, 0, .25)]
        for i in range(4):
            for j in range(2):
                m.append(lathe([(.13, 0), (.13, .085), (.115, .10), (0, .10)], 18, cap=False).at(-.58 + i * .387, -.195 + j * .39, .50))
        return join(m)
    if kind == 'plate':
        return rbox(1.55, 1.2, .20, .06, 3).at(0, 0, .10)
    raise KeyError(kind)


HEIGHT = dict(cube=.95, half=.475, cyl=.95, spool=.95, long=.475, arch=.95, tri=.80, brick=.50, plate=.20)
_BL = {}


def block_mesh(kind, col):
    """Shared Blender mesh for one block kind and colour."""
    k = (kind, col)
    me = _BL.get(k)
    try:
        ok = me is not None and me.name is not None
    except ReferenceError:
        ok = False
    if not ok:
        m = block(kind)
        base = m.tm == _mid('default')
        m.tm[base] = _mid(col)
        m.qm[m.qm == _mid('default')] = _mid(col)
        me = bl.mesh(m, f'block_{kind}_{col}')
        me.shade_smooth()
        me.set_sharp_from_angle(angle=.6)
        _BL[k] = me
    return me


def _mid(n):
    from .geo import mid
    return mid(n)


def stack_plan(h, seed, wide=True):
    """Choose block kinds whose heights add up to h; the last entry is a trimmed cradle plate."""
    r = np.random.default_rng(seed)
    out = []
    left = h - .20
    if left > 1.6 and wide:
        out.append('long' if r.random() < .55 else 'arch')
        left -= HEIGHT[out[-1]]
    while left >= .95:
        out.append(('cube', 'cyl', 'cube', 'spool')[int(r.integers(0, 4))])
        left -= .95
    if left >= .44:
        out.append('half')
        left -= .475
    return out, left   # left may be slightly negative or a small remainder absorbed by scaling


# ---------------------------------------------------------------- circuit furniture

def checker(name, nx, ny, a='#17171c', b='#fbf7ee', px=64):
    import os
    p = os.path.join(bl.TEX, name + '.png')
    if not os.path.exists(p):
        c = Canvas(nx * px, ny * px, 0, nx, 0, ny, b, ss=1)
        for i in range(nx):
            for j in range(ny):
                if (i + j) % 2:
                    c.poly([(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)], a)
        save(c.out(), p)
    return p


def arch(span=2.35, h=2.35, a='b_red', b='b_yellow', chk='flag_check'):
    """Racing gantry in three breakable parts; spans local Y, traffic passes along X."""
    posts = []
    for s in (-1, 1):
        ms = [rbox(.56, .56, .22, .07, 3, b).at(0, 0, .11), lathe([(.17, .2), (.17, h - .25)], 28, a, cap=False)]
        for k in range(4):
            ms.append(torus(.175, .035, 28, 8, 'b_white').at(0, 0, .45 + k * .44))
        posts.append((join(ms), (0, s * span / 2, 0)))
    ms = []
    for s in (-1, 1):
        ms.append(lathe([(.21, -.32), (.23, -.28), (.23, .42), (.21, .46), (0, .46)], 28, a).at(0, s * span / 2, 0))
        ms.append(ball(.24, 24, b).at(0, s * span / 2, .62))
    ms.append(rbox(.34, span + .55, .22, .07, 3, a).at(0, 0, .40))
    ms.append(rbox(.34, span + .55, .14, .05, 3, a).at(0, 0, -.18))
    ms.append(rbox(.16, span - .1, .54, .03, 2, 'b_white').at(0, 0, .10))
    bl.define(chk, tex=checker('checker16x4', 16, 4), rough=.55)
    for sx in (-1, 1):
        P = np.array([[(sx * .083, -span / 2 + .06, -.11), (sx * .083, -span / 2 + .06, .30)], [(sx * .083, span / 2 - .06, -.11), (sx * .083, span / 2 - .06, .30)]])
        ms.append(grid(P, mat=chk, flip=sx < 0))
    for i in range(5):
        y = (i - 2) * .40
        for sx in (-1, 1):
            ms.append(lathe([(.105, 0), (.115, .05), (.09, .06)], 18, 'b_black', cap=False).ry(sx * pi / 2).at(sx * .17, y, .40))
            ms.append(ball(.085, 16, 'bulb', sz=(.6, 1, 1)).at(sx * .22, y, .40))
    ms.append(extrude(star(5, .30, .14, 1), .14, .05, 3, b).at(0, 0, -.07).rx(pi / 2).rz(pi / 2).at(0, 0, .84))
    return posts, (join(ms), (0, 0, h - .04))


def pennants(n, a, b, sag, w=.42, h=.52, seed=0):
    """Bunting between two points: returns (string mesh, list of (flag mesh, anchor, colour))."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    t = np.linspace(0, 1, 40)
    p = a + (b - a) * t[:, None] - np.array([0, 0, 1]) * (sag * 4 * t * (1 - t))[:, None]
    line = tube(p, .018, 6, 'b_white')
    d = unit((b - a) * (1, 1, 0))
    fl = []
    cols = ['b_red', 'b_yellow', 'b_teal', 'b_orange', 'b_blue', 'b_pink']
    for i in range(n):
        u = (i + .5) / n
        c = a + (b - a) * u - np.array([0, 0, 1]) * sag * 4 * u * (1 - u)
        k = 7
        g = np.linspace(0, 1, k)
        P = np.zeros((k, k, 3))
        for r_, q in enumerate(g):
            ww = w * (1 - q) + .02
            P[:, r_] = np.stack([lerp(-ww / 2, ww / 2, g), .035 * np.sin(g * pi) * q, np.full(k, -h * q)], 1)
        fl.append((grid(P, mat='cloth_' + cols[(i + seed) % 6][2:]), c, np.arctan2(d[1], d[0])))
    return line, fl


def define_cloth():
    s = bl.srgb
    for n, c in (('red', '#e23b33'), ('yellow', '#ffc72e'), ('teal', '#25b0a6'), ('orange', '#ff7d26'), ('blue', '#3a7be0'), ('pink', '#f57fa8'), ('white', '#fbf5e9')):
        def f(nn, out, c=c):
            col = tuple(s(c))
            d = nn.add('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .8, 'Sheen Weight': .4, 'Specular IOR Level': .2})
            t = nn.add('ShaderNodeBsdfTranslucent', {'Color': col})
            m = nn.add('ShaderNodeMixShader')
            m.inputs[0].default_value = .35
            nn.t.links.new(d.outputs[0], m.inputs[1])
            nn.t.links.new(t.outputs[0], m.inputs[2])
            nn.t.links.new(m.outputs[0], out.inputs[0])
        bl.define('cloth_' + n, custom=f)


def grandstand(w=3.7, rows=3):
    """Toy bleachers facing -Y with an awning; origin at the front centre. Returns mesh and seat anchors."""
    ms, seats = [], []
    for r in range(rows):
        z, y = .26 + r * .34, .26 + r * .42
        ms.append(rbox(w, .42, .10, .035, 2, ('b_red', 'b_yellow', 'b_blue')[r % 3]).at(0, y, z))
        ms.append(rbox(w - .1, .05, .30, .02, 1, 'b_white').at(0, y - .18, z - .18))
        n = 9 - r % 2
        for i in range(n):
            seats.append((lerp(-w / 2 + .26, w / 2 - .26, i / (n - 1)), y + .02, z + .05))
    d = .30 + rows * .42
    for s in (-1, 1):
        side = [(.05, 0), (d + .05, 0), (d + .05, .30 + rows * .34), (d - .25, .30 + rows * .34), (.05, .30)]
        ms.append(extrude(side, .10, .03, 2, 'b_teal').xf(np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]], float)).at(s * (w / 2 + .05) - .05, 0, 0))
        ms.append(tube([(s * (w / 2 + .0), d - .02, .2), (s * (w / 2 + .0), d - .02, 1.92)], .045, 12, 'b_white'))
    return join(ms), seats


def awning(w=3.9, d=1.15, mat='awning'):
    """Scalloped striped canopy as a cloth grid."""
    nu, nv = 97, 14
    u, v = np.linspace(0, 1, nu), np.linspace(0, 1, nv)
    U, V = np.meshgrid(u, v, indexing='ij')
    x = (U - .5) * w
    y = -V * d
    z = -.30 * V - .10 * np.sin(V * pi) * -1
    sc = np.abs(np.sin(U * pi * 8))
    y = np.where(V > .85, -d * .85 - (V - .85) * .25, y)
    z = np.where(V > .85, -.30 * .85 + .10 * np.sin(.85 * pi) - (V - .85) / .15 * (.12 + .10 * sc), z)
    return grid(np.stack([x, y, z], -1), mat=mat, uv=(u * 8, v))


def define_awning():
    def f(n, out):
        uv = n.add('ShaderNodeSeparateXYZ', {'Vector': n.add('ShaderNodeTexCoord').outputs['UV']})
        k = n.math('GREATER_THAN', n.math('FRACT', uv.outputs[0]), .5)
        col = n.mix(k, tuple(bl.srgb('#f04a3a')), tuple(bl.srgb('#fff4e0')))
        d = n.add('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .8, 'Specular IOR Level': .2})
        t = n.add('ShaderNodeBsdfTranslucent', {'Color': col})
        m = n.add('ShaderNodeMixShader')
        m.inputs[0].default_value = .35
        n.t.links.new(d.outputs[0], m.inputs[1])
        n.t.links.new(t.outputs[0], m.inputs[2])
        n.t.links.new(m.outputs[0], out.inputs[0])
    bl.define('awning', custom=f)


def trophy():
    """Golden cup on a wooden plinth."""
    ms = [rbox(.62, .62, .26, .05, 3, 'b_red').at(0, 0, .13), rbox(.48, .48, .14, .04, 3, 'b_cream').at(0, 0, .33)]
    cup = catmull(np.array([(.0, .40), (.19, .40), (.20, .44), (.10, .50), (.05, .58), (.05, .68), (.10, .73), (.05, .78), (.12, .84), (.27, .96), (.33, 1.12), (.345, 1.30), (.36, 1.33),
                            (.33, 1.32), (.30, 1.14), (.20, .98), (0, .90)]), 6)
    ms.append(lathe(cup, 56, 'gold_cup', cap=False))
    for s in (-1, 1):
        h = catmull(np.array([(s * .32, 0, 1.24), (s * .46, 0, 1.27), (s * .52, 0, 1.14), (s * .44, 0, .99), (s * .24, 0, .95)]), 8)
        ms.append(tube(h, .028, 10, 'gold_cup'))
    ms.append(extrude(star(5, .13, .06, 1), .05, .02, 2, 'gold_cup').rx(pi / 2).at(0, -.29, 1.14))
    return join(ms)


def wheel_toy(r=.2, w=.13, mat='b_black', hub='b_yellow'):
    return join([lathe([(r * .5, -w / 2), (r * .92, -w / 2), (r, -w * .3), (r, w * .3), (r * .92, w / 2), (r * .5, w / 2)], 28, mat), lathe([(0, w * .52), (r * .52, w * .52), (r * .55, w * .3)], 24, hub, cap=False),
                 lathe([(r * .55, -w * .3), (r * .52, -w * .52), (0, -w * .52)], 24, hub, cap=False)]).rx(pi / 2)


def digger():
    """Yellow toy excavator; +X is forward. Its boom reaches up to hold a track section."""
    ms = []
    for s in (-1, 1):
        p = np.concatenate([arc(.55, .24, .24, -pi / 2, pi / 2, 10), arc(-.55, .24, .24, pi / 2, 1.5 * pi, 10)])
        ms.append(extrude(p, .26, .04, 2, 'b_black').rx(pi / 2).at(0, s * .42 + .13, 0))
        for i in range(4):
            ms.append(lathe([(0, 0), (.13, 0), (.13, .03), (0, .05)], 18, 'b_yellow').rx(-s * pi / 2).at(-.5 + i * .333, s * .56, .24))
    ms += [lathe([(.36, .44), (.36, .56)], 28, 'b_black'), rbox(1.15, .86, .42, .10, 4, 'b_yellow').at(-.12, 0, .78), rbox(.50, .40, .52, .08, 3, 'b_yellow').at(.10, .20, 1.20),
           rbox(.42, .32, .30, .05, 2, 'car_glass').at(.145, .205, 1.24), rbox(.30, .84, .34, .08, 3, 'b_black').at(-.62, 0, .86)]
    path = catmull(np.array([(.30, -.18, .95), (.62, -.18, 1.50), (1.12, -.18, 1.78), (1.55, -.18, 1.62)]), 8)
    ms.append(sweep(path, rrect(.16, .20, .05, 3), mat='b_yellow', up=(0, 1, 0)))
    ms.append(tube([(.35, -.18, .82), (.92, -.18, 1.55)], .045, 10, 'chrome'))
    ms.append(sweep(np.array([(1.52, -.18, 1.68), (1.72, -.18, 1.12)]), rrect(.14, .16, .04, 3), mat='b_yellow', up=(0, 1, 0)))
    b = np.array([(0, 0), (.10, -.34), (.38, -.36), (.46, -.10), (.40, -.12), (.33, -.28), (.15, -.26), (.08, 0)])
    ms.append(extrude(b, .46, .02, 2, 'b_black').rx(pi / 2).at(1.62, .05, 1.14))
    return join(ms)


def dumper():
    """Toy dump truck; +X is forward."""
    ms = [rbox(1.5, .55, .16, .04, 2, 'b_black').at(0, 0, .34), rbox(.50, .74, .62, .11, 4, 'b_red').at(.52, 0, .72), rbox(.10, .62, .28, .03, 2, 'car_glass').at(.76, 0, .84),
          rbox(.16, .70, .10, .03, 2, 'b_white').at(.80, 0, .40)]
    bed = np.array([(-.45, 0), (.45, 0), (.62, .40), (.55, .40), (.40, .08), (-.40, .08), (-.52, .30), (-.60, .30)])
    ms.append(extrude(bed, .80, .02, 2, 'b_yellow').rx(pi / 2).at(-.32, .40, .50))
    for s in (-1, 1):
        ms.append(rbox(.95, .06, .34, .02, 2, 'b_yellow').at(-.32, s * .38, .70))
        for x in (.50, -.15, -.58):
            ms.append(wheel_toy(.22, .16).at(x, s * .36, .22))
        ms.append(ball(.055, 12, 'headlight', sz=(.5, 1, 1)).at(.78, s * .24, .58))
    r = np.random.default_rng(3)
    for i in range(16):
        ms.append(ball(.13, 14, PAL[int(r.integers(0, 6))]).at(-.32 + r.uniform(-.34, .34), r.uniform(-.24, .24), .72 + r.uniform(0, .13)))
    return join(ms)


# ---------------------------------------------------------------- musical toy

def music_toy():
    """Light-up toddler piano. Parts: body, keys (list), button, bulbs (list)."""
    b = [rbox(2.15, 1.35, .42, .20, 6, 'b_teal').at(0, 0, .25), rbox(1.95, .16, 1.0, .07, 4, 'b_teal').at(0, .52, .72)]
    hump = np.concatenate([[(-.95, 0), (.95, 0)], arc(0, .15, .95, 0, pi, 24)])
    b.append(extrude(hump, .20, .07, 3, 'b_purple').rx(pi / 2).at(0, .66, .52))
    for s in (-1, 1):
        b.append(lathe([(.0, 0), (.30, 0), (.34, .04), (.30, .09), (.24, .05), (0, .05)], 32, 'b_yellow').rx(pi / 2).at(s * .58, .47, .80))
        for i in range(3):
            b.append(torus(.07 + i * .065, .014, 28, 6, 'b_white').rx(pi / 2).at(s * .58, .405, .80))
        b.append(tube([(s * .98, .3, .42), (s * 1.16, .3, .62), (s * 1.16, -.3, .62), (s * .98, -.3, .42)], .07, 12, 'b_orange'))
    keys = []
    for i, c in enumerate(['b_red', 'b_orange', 'b_yellow', 'b_green', 'b_blue', 'b_purple', 'b_pink', 'b_white']):
        keys.append((rbox(.205, .66, .13, .05, 3, c), (-.79 + i * .226, -.26, .50)))
    btn = join([lathe([(0, .16), (.18, .155), (.27, .11), (.30, .04), (.30, 0)], 36, 'b_red', cap=False), extrude(star(5, .15, .07, 1), .03, .01, 2, 'b_yellow').at(0, 0, .155)])
    bulbs = []
    for i in range(7):
        a = lerp(.10, pi - .10, i / 6)
        bulbs.append((.80 * cos(a), .49, .67 + .80 * sin(a)))
    return join(b), keys, btn, (0, .44, 1.20), bulbs


# ---------------------------------------------------------------- characters

def peg_face(m_eye='bead', shock=False):
    """Features for a peg doll head of radius 1 looking along -Y."""
    ms = []
    for s in (-1, 1):
        d = unit(A(s * .36, -.90, .12))
        if shock:
            ms.append(ball(.25, 14, 'b_white', sz=(1, 1, .35)).xf(mtx(frame_z(d), d * .95)))
            ms.append(ball(.105, 12, 'bead', sz=(1, 1, .4)).xf(mtx(frame_z(d), d * 1.035)))
        else:
            ms.append(ball(.115, 12, 'bead', sz=(.85, 1.15, .4)).xf(mtx(frame_z(d), d * .98)))
        c = unit(A(s * .62, -.76, -.20))
        ms.append(ball(.15, 10, 'plush_pink', sz=(1, 1, .16)).xf(mtx(frame_z(c), c * .985)))
    if shock:
        d = unit(A(0, -.93, -.36))
        ms.append(ball(.14, 14, 'b_black', sz=(.85, 1.2, .3)).xf(mtx(frame_z(d), d * .985)))
    else:
        a = np.linspace(-2.65, -.5, 14)
        p = np.stack([.34 * np.cos(a), np.full(14, -1.), -.12 + .30 * np.sin(a)], 1)
        ms.append(tube(unit(p) * 1.0, .035, 6, 'b_black'))
    return ms


def peg(style, shock=False):
    """Turned wooden spectator, 0.62 tall."""
    r = np.random.default_rng(style)
    skin = ('peg_skin', 'peg_skin2', 'peg_skin3', 'peg_skin')[style % 4]
    body = ('b_red', 'b_blue', 'b_yellow', 'b_green', 'b_purple', 'b_orange', 'b_teal', 'b_pink')[style % 8]
    acc = ('b_yellow', 'b_white', 'b_red', 'b_cream', 'b_orange', 'b_blue', 'b_pink', 'b_teal')[(style * 3 + 1) % 8]
    ms = [lathe(catmull(np.array([(0, 0), (.150, 0), (.168, .02), (.172, .06), (.160, .20), (.128, .31), (.085, .37), (.070, .39)]), 5), 32, body, cap=False),
          torus(.158, .016, 32, 8, acc).at(0, 0, .19)]
    if style % 3 == 0:
        ms.append(torus(.100, .034, 28, 10, acc).at(0, 0, .365))
    h = [ball(1, 28, skin)] + peg_face(shock=shock)
    k = style % 5
    if k == 0:      # helmet
        h.append(lathe([(1.10, -.05), (1.10, .10), (.98, .55), (.62, .92), (0, 1.10)], 32, acc, cap=False))
        h.append(rbox(.12, 2.1, .08, .03, 2, 'b_white').rz(pi / 2).at(0, 0, 0) if False else torus(1.09, .06, 32, 8, 'b_white').at(0, 0, 0))
    elif k == 1:    # bob of hair
        h.append(sdf.polygonise(lambda p: smax(sdf.sphere(p, (0, .10, .10), 1.10), -smax(sdf.sphere(p, (0, -.95, -.18), .98), -(p[1] + 1.4), .01), .12), (-1.2, -1.1, -1.1), (1.2, 1.3, 1.3), .09, 'peg_hair'))
    elif k == 2:    # cap
        h.append(lathe([(1.04, .15), (1.02, .45), (.80, .85), (.40, 1.04), (0, 1.09)], 32, acc, cap=False))
        h.append(extrude(np.concatenate([arc(0, 0, .85, pi, tau, 16)]) * (1, .95), .09, .035, 2, acc).at(0, -.72, .18))
    elif k == 3:    # party hat
        h.append(lathe([(.62, .74), (.60, .80), (.0, 1.95)], 28, acc, cap=False))
        h.append(ball(.17, 14, 'b_white').at(0, 0, 1.97))
    else:           # curls
        for i in range(16):
            a = i * 2.39996
            z = .30 + .72 * (i / 15)
            q = np.sqrt(max(1 - z * z, 0)) * 1.0
            y = sin(a) * q
            if y > -.72 or z > .62:
                h.append(ball(.30, 14, 'peg_hair').at(cos(a) * q, y, z))
    ms.append(join(h).scale(.142).at(0, 0, .50))
    return join(ms)


def teddy():
    def f(p):
        x, y, z = p
        q = (np.abs(x), y, z)
        d = sdf.ellipsoid(p, (0, 0, .62), (.56, .50, .62))
        d = smin(d, sdf.ellipsoid(p, (0, -.04, 1.52), (.54, .50, .48)), .10)
        d = smin(d, sdf.ellipsoid(q, (.42, .02, 1.93), (.20, .13, .20)), .05)
        d = smin(d, sdf.capsule(q, (.46, -.05, 1.0), (.78, -.38, .72), .19, .17), .06)
        d = smin(d, sdf.capsule(q, (.34, -.12, .24), (.55, -.72, .20), .24, .22), .07)
        return d
    b = sdf.polygonise(f, (-1.1, -1.05, -.05), (1.1, .65, 2.2), .036, 'plush_brown')
    ms = [b, ball(1, 24, 'plush_cream', sz=(.26, .20, .19)).at(0, -.46, 1.42), ball(1, 24, 'plush_cream', sz=(.36, .16, .40)).at(0, -.40, .66), ball(1, 16, 'bead', sz=(.085, .06, .06)).at(0, -.655, 1.50)]
    for s in (-1, 1):
        ms += [ball(.062, 14, 'bead').at(s * .20, -.475, 1.62), ball(1, 18, 'plush_cream', sz=(.12, .06, .12)).at(s * .42, -.085, 1.93), ball(1, 18, 'plush_cream', sz=(.15, .06, .15)).at(s * .565, -.92, .20)]
    a = np.linspace(-2.7, -.45, 14)
    ms.append(tube(np.stack([.10 * np.cos(a), np.full(14, -.655), 1.375 + .07 * np.sin(a)], 1), .014, 6, 'bead'))
    for s in (-1, 1):
        ms.append(ball(1, 18, 'b_red', sz=(.20, .07, .13)).ry(s * .35).at(s * .20, -.44, 1.13))
    ms.append(ball(.075, 14, 'b_red').at(0, -.49, 1.13))
    m = join(ms)
    m.n = None
    return m


def bunny():
    def f(p):
        x, y, z = p
        q = (np.abs(x), y, z)
        d = sdf.ellipsoid(p, (0, 0, .50), (.40, .37, .50))
        d = smin(d, sdf.ellipsoid(p, (0, -.03, 1.20), (.38, .36, .35)), .08)
        d = smin(d, sdf.capsule(q, (.16, .03, 1.45), (.27, .10, 2.15), .115, .10), .05)
        d = smin(d, sdf.capsule(q, (.33, -.05, .80), (.45, -.32, .55), .115, .105), .05)
        d = smin(d, sdf.capsule(q, (.24, -.08, .16), (.30, -.50, .13), .16, .15), .05)
        return smin(d, sdf.sphere(p, (0, .38, .30), .14), .03)
    ms = [sdf.polygonise(f, (-.75, -.75, -.05), (.75, .6, 2.35), .030, 'plush_grey'), ball(1, 14, 'plush_pink', sz=(.05, .035, .035)).at(0, -.385, 1.20)]
    for s in (-1, 1):
        ms += [ball(.048, 14, 'bead').at(s * .145, -.335, 1.28), ball(1, 16, 'plush_pink', sz=(.055, .04, .28)).ry(s * .15).at(s * .235, -.02, 1.86)]
    m = join(ms)
    m.n = None
    return m


def duck():
    def f(p):
        d = sdf.ellipsoid(p, (.02, 0, .30), (.46, .34, .29))
        d = smin(d, sdf.ellipsoid(p, (-.40, 0, .50), (.18, .15, .12)), .14)
        return smin(d, sdf.sphere(p, (.27, 0, .78), .265), .10)
    ms = [sdf.polygonise(f, (-.7, -.45, -.02), (.7, .45, 1.1), .022, 'duck')]
    bk = join([ball(1, 20, 'b_orange', sz=(.17, .12, .045)).at(.54, 0, .77), ball(1, 20, 'b_orange', sz=(.13, .10, .04)).at(.52, 0, .71)])
    ms.append(bk)
    for s in (-1, 1):
        ms += [ball(.050, 14, 'bead').at(.45, s * .135, .88), ball(1, 18, 'duck', sz=(.24, .07, .14)).ry(.2).at(-.02, s * .31, .36)]
    m = join(ms)
    m.n = None
    return m.rz(-pi / 2)


def dino():
    """Little plastic sauropod-cum-rex, facing -Y."""
    def f(p):
        x, y, z = p
        q = (np.abs(x), y, z)
        d = sdf.ellipsoid(p, (0, .05, .62), (.30, .40, .40))
        d = smin(d, sdf.capsule(p, (0, -.10, .85), (0, -.22, 1.22), .20, .17), .12)
        d = smin(d, sdf.ellipsoid(p, (0, -.36, 1.34), (.20, .31, .19)), .07)
        d = smin(d, sdf.capsule(p, (0, .32, .45), (0, .88, .16), .22, .07), .12)
        d = smin(d, sdf.capsule(q, (.20, .06, .38), (.24, .0, .08), .16, .13), .05)
        d = smin(d, sdf.capsule(q, (.21, -.26, .80), (.24, -.46, .70), .06, .045), .03)
        d = smax(d, -sdf.box(p, (0, -.56, 1.285), (.3, .19, .012), .006), .01)
        return smax(d, -z, .01)
    ms = [sdf.polygonise(f, (-.5, -.8, -.02), (.5, 1.05, 1.65), .024, 'dino')]
    for i, t in enumerate(np.linspace(0, 1, 7)):
        y, z = np.interp(t, [0, .3, .6, 1], [-.10, .16, .42, .80]), np.interp(t, [0, .3, .6, 1], [1.38, 1.02, .78, .32])
        ms.append(lathe([(.085 * (1 - .4 * t), 0), (0, .19 * (1 - .4 * t))], 10, 'b_orange', cap=False).rx(-.5 - t * .5).at(0, y, z))
    for s in (-1, 1):
        ms += [ball(.060, 14, 'b_white').at(s * .135, -.42, 1.47), ball(.034, 12, 'bead').at(s * .165, -.455, 1.485)]
    m = join(ms)
    m.n = None
    return m


def soldier():
    """Nutcracker drummer spectator, 1.1 tall."""
    ms = [lathe([(.15, 0), (.17, .04), (.17, .10), (.13, .12), (.13, .34)], 24, 'b_black'), lathe([(.18, .34), (.20, .37), (.20, .68), (.16, .73), (.07, .75)], 28, 'b_red'),
          torus(.20, .022, 28, 8, 'b_white').at(0, 0, .45), ball(.135, 24, 'peg_skin').at(0, 0, .85), lathe([(.14, .92), (.15, .95), (.165, 1.22), (.15, 1.26), (0, 1.27)], 28, 'b_black')]
    for s in (-1, 1):
        ms += [tube([(s * .19, 0, .66), (s * .27, -.04, .54), (s * .20, -.16, .47)], .045, 10, 'b_red'), ball(.05, 12, 'b_white').at(s * .20, -.17, .47), ball(.022, 10, 'bead').at(s * .05, -.125, .88), torus(.04, .012, 14, 6, 'gold').rx(pi / 2).at(s * .1, -.19, .62)]
    ms += [lathe([(.17, .0), (.17, .16)], 28, 'b_yellow').rx(.35).at(0, -.26, .32), tube([(-.08, -.13, .80), (0, -.145, .79), (.08, -.13, .80)], .016, 6, 'b_black'), ball(.05, 12, 'b_red').at(0, 0, 1.30)]
    return join(ms)


def ball_toy(r=.75):
    """Beach ball with six gores."""
    ms = []
    for i, c in enumerate(['b_red', 'b_white', 'b_blue', 'b_yellow', 'b_green', 'b_white']):
        a = np.linspace(i * tau / 6, (i + 1) * tau / 6, 12)
        b = np.linspace(-pi / 2, pi / 2, 28)
        P = np.stack([np.outer(np.cos(a), np.cos(b)), np.outer(np.sin(a), np.cos(b)), np.broadcast_to(np.sin(b), (12, 28))], -1) * r
        ms.append(grid(P, mat=c))
    ms.append(lathe([(0, r * 1.012), (.12 * r, r * 1.005), (.14 * r, r * .985)], 18, 'b_white', cap=False))
    return join(ms)


def ring_stack():
    ms = [lathe([(.62, 0), (.66, .05), (.60, .14), (.1, .16), (.1, 1.55)], 36, 'b_white'), ball(.18, 20, 'b_red').at(0, 0, 1.62)]
    for i, c in enumerate(['b_red', 'b_orange', 'b_yellow', 'b_green', 'b_blue', 'b_purple']):
        ms.append(torus(.40 - i * .038, .135, 44, 14, c).at(0, 0, .28 + i * .225))
    return join(ms)


# ---------------------------------------------------------------- robot referee

def robot():
    """Wind-up tin robot. Returns named parts with their pivots, facing -Y, about 1.45 tall."""
    P = {}
    b = [rbox(.62, .44, .56, .09, 5, 'tin_blue').at(0, 0, .70), rbox(.50, .06, .34, .04, 3, 'b_cream').at(0, -.215, .73), rbox(.66, .48, .09, .035, 3, 'tin').at(0, 0, .42), rbox(.66, .48, .07, .03, 3, 'tin').at(0, 0, .98)]
    b.append(lathe([(0, 0), (.105, 0), (.115, .02), (.105, .035), (0, .035)], 28, 'tin').rx(pi / 2).at(-.10, -.245, .77))
    b.append(rbox(.012, .012, .09, .003, 1, 'b_red').at(-.10, -.285, .80))
    for i, c in enumerate(['b_red', 'b_yellow', 'b_green']):
        b.append(ball(.036, 14, c, sz=(1, .6, 1)).at(.12, -.248, .84 - i * .10))
    for x in (-.27, .27):
        for z in (.52, .89):
            b.append(ball(.020, 10, 'tin', sz=(1, .6, 1)).at(x, -.222, z))
    b.append(lathe([(.13, 0), (.13, .05), (.10, .08)], 20, 'tin').at(0, 0, 1.0))
    P['body'] = (join(b), (0, 0, 0))
    h = [rbox(.46, .38, .34, .10, 5, 'tin_red').at(0, 0, .19), rbox(.34, .05, .15, .05, 3, 'b_black').at(0, -.185, .22)]
    for s in (-1, 1):
        h += [lathe([(0, 0), (.062, 0), (.066, .015), (.05, .035), (0, .042)], 24, 'eye_glow').rx(pi / 2).at(s * .082, -.200, .225), lathe([(.09, 0), (.09, .05), (.05, .09), (0, .10)], 20, 'tin').ry(s * pi / 2).at(s * .225, 0, .19)]
    for i in range(5):
        h.append(rbox(.025, .03, .055, .008, 1, 'tin').at(-.08 + i * .04, -.193, .085))
    h += [tube([(0, 0, .36), (0, 0, .52)], .014, 8, 'tin'), ball(.045, 16, 'bulb').at(0, 0, .55)]
    P['head'] = (join(h), (0, 0, 1.06))
    for s, n in ((1, 'armL'), (-1, 'armR')):
        a = [ball(.095, 20, 'tin_red')]
        for i in range(6):
            a.append(torus(.055, .020, 20, 8, 'tin').at(0, 0, -.09 - i * .045))
        a += [lathe([(.05, -.52), (.085, -.50), (.085, -.38), (.06, -.35)], 20, 'tin_blue')]
        for k in (-1, 1):
            c = catmull(np.array([(0, k * .02, -.50), (0, k * .095, -.56), (0, k * .090, -.65), (0, k * .025, -.70)]), 6)
            a.append(tube(c, .022, 8, 'tin'))
        P[n] = (join(a), (s * .385, 0, .86))
    for s, n in ((1, 'legL'), (-1, 'legR')):
        P[n] = (join([lathe([(.075, 0), (.075, -.24)][::-1], 18, 'tin'), rbox(.23, .38, .15, .055, 4, 'tin_red').at(0, -.05, -.31)]), (s * .17, 0, .385))
    k = []
    for s in (-1, 1):
        a = np.linspace(0, tau, 30, endpoint=False)
        k.append(tube(np.stack([s * (.10 + .070 * np.cos(a)), np.full(30, .20), .055 * np.sin(a)], 1), .020, 8, 'brass', closed=True))
    k += [tube([(0, 0, 0), (0, .20, 0)], .020, 10, 'brass'), ball(.036, 12, 'brass').at(0, .20, 0)]
    P['key'] = (join(k), (0, .20, .72))
    return P


def flag_cloth(w=.78, h=.52, nu=22, nv=14):
    """Chequered flag cloth hanging from a pole along +Z, streaming towards +X."""
    bl.define('flag_ref', tex=checker('checker8x5', 8, 5), rough=.75)
    u, v = np.linspace(0, 1, nu), np.linspace(0, 1, nv)
    U, V = np.meshgrid(u, v, indexing='ij')
    P = np.stack([U * w, .05 * np.sin(U * 7 + V * 1.5) * U, V * h], -1)
    return grid(P, mat='flag_ref', uv=(u, v))


def flag_waves(w=.78, h=.52, nu=22, nv=14, n=6):
    """Shape targets for a travelling ripple plus a limp droop."""
    u, v = np.linspace(0, 1, nu), np.linspace(0, 1, nv)
    U, V = np.meshgrid(u, v, indexing='ij')
    out = {}
    for k in range(n):
        ph = k * tau / n
        out[f'w{k}'] = np.stack([U * w * .95, .11 * U ** .8 * np.sin(U * 8.5 - ph + V), V * h + .03 * U * np.sin(U * 5 - ph)], -1).reshape(-1, 3)
    out['droop'] = np.stack([U * w * .34, .07 * np.sin(U * 9 + V * 2) * U, V * h - .62 * U ** 1.2 * (.65 + .35 * V)], -1).reshape(-1, 3)
    return out


def spring(n=9, r=.16, h=.9):
    t = np.linspace(0, 1, n * 18)
    return tube(np.stack([r * np.cos(t * n * tau), r * np.sin(t * n * tau), t * h], 1), .022, 8, 'chrome')


def confetti_shape():
    return grid(np.array([[(-.05, -.03, 0), (-.05, .03, 0)], [(.05, -.03, .008), (.05, .03, 0)]]), mat='b_yellow')
