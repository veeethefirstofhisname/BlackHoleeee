"""The nursery: architecture, furniture, soft furnishings and set dressing."""
from math import cos, pi, sin, tau

import numpy as np

from . import bl, geo, layout as L, textures
from .geo import (A, M, arc, ball, catmull, chaikin, circle2, extrude, frame_z, grid, heart, join, lathe, lerp, mtx, ramp, rbox, rot,
                  rrect, star, sweep, torus, tube, unit)

rng = np.random.default_rng(12)


def wood(name, light, dark, scale=1., rough=.42, coat=.25, axis=2):
    """Procedural wood: stretched noise rings along one axis with a satin lacquer."""
    def f(n, out):
        co = n.add('ShaderNodeTexCoord').outputs['Object']
        s = [6.5 * scale] * 3
        s[axis] = .55 * scale
        v = n.vscale(co, tuple(s))
        a = n.noise(v, .42, 2., .55, .6)
        rings = n.math('SINE', n.math('MULTIPLY', a, 34.))
        fac = n.math('MULTIPLY_ADD', rings, .16, a)
        col = n.ramp(fac, [(.30, dark), (.52, tuple(lerp(np.array(dark), np.array(light), .62))), (.72, light)])
        b = n.add('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': rough, 'Coat Weight': coat, 'Coat Roughness': .12,
                                               'Normal': n.bump(rings, .05, .02)})
        n.t.links.new(b.outputs[0], out.inputs[0])
    bl.define(name, custom=f)


def define_materials():
    D = bl.define
    s = bl.srgb
    for ax, t in ((0, 'x'), (1, 'y'), (2, 'z')):
        wood(f'oak_{t}', tuple(s('#d9985a')), tuple(s('#a8632e')), axis=ax)
        wood(f'walnut_{t}', tuple(s('#a2613a')), tuple(s('#5c2f1a')), axis=ax, coat=.4, rough=.35)
    D('floor', tex=textures.planks(), rough=.34, coat=.25, coat_rough=.18)
    D('wallpaper', tex=textures.wallpaper(), rough=.85, spec=.2)
    D('wainscot', color=s('#f3e6dc'), rough=.45, coat=.1)
    D('ceiling', color=s('#efe0dc'), rough=.9)
    D('rug', tex=textures.rug(), rough=.95, spec=.1, sheen=.4, bump=(30, .5, .04))
    D('rug_fringe', color=s('#efe2c8'), rough=.95, sheen=.3)
    D('window_white', color=s('#f6efe4'), rough=.4, coat=.15)
    D('gold', color=(.90, .60, .20), metal=1., rough=.28)
    D('gold_fringe', color=s('#e2a83c'), rough=.6, sheen=.5)
    D('tuft', color=s('#8e5a93'), rough=.62, sheen=.9, sheen_rough=.35, spec=.3, vary=.22, vary_scale=1.3, bump=(18, .18, .03))
    D('tuft_dark', color=s('#6a3e70'), rough=.6, sheen=.8)
    D('white_enamel', color=s('#f7f1e6'), rough=.28, coat=.4)
    D('teal_enamel', color=s('#2f9c98'), rough=.3, coat=.5)
    D('coral_enamel', color=s('#ef6f57'), rough=.3, coat=.5)
    D('butter_enamel', color=s('#f7c64f'), rough=.3, coat=.5)
    D('navy_enamel', color=s('#33427c'), rough=.3, coat=.5)
    D('mint_enamel', color=s('#8fd0b2'), rough=.3, coat=.5)
    D('lilac_enamel', color=s('#b79ad4'), rough=.3, coat=.5)
    D('paper', color=s('#f5ecd9'), rough=.9)
    D('terracotta', color=s('#c9683f'), rough=.7)
    D('soil', color=s('#3a2318'), rough=.95)
    D('leaf', color=s('#2f8a3e'), rough=.38, coat=.25, spec=.45, vary=.35, vary_scale=1.1)
    D('leaf_dark', color=s('#1f6a3a'), rough=.35, coat=.3, vary=.3, vary_scale=1.)
    D('petal', color=s('#f26fae'), rough=.55, sheen=.4, vary=.25, vary_scale=2.5)
    D('petal_orange', color=s('#ff9a4d'), rough=.55, sheen=.4, vary=.25, vary_scale=2.5)
    D('stamen', color=s('#ffd34d'), rough=.6)
    D('cork', color=s('#caa070'), rough=.9)
    D('lampshade', color=s('#ffe6bd'), rough=.8, emit=(1., .62, .30), estr=1.1)

    def view(n, out):
        t = n.add('ShaderNodeTexImage', image=bl.image(textures.view()))
        e = n.add('ShaderNodeEmission', {'Color': t.outputs['Color'], 'Strength': 5.2})
        n.t.links.new(e.outputs[0], out.inputs[0])
    D('view', custom=view)

    def cloth_glow(col, tr, name):
        def f(n, out):
            d = n.add('ShaderNodeBsdfPrincipled', {'Base Color': tuple(col), 'Roughness': .7, 'Sheen Weight': .7, 'Specular IOR Level': .2})
            t = n.add('ShaderNodeBsdfTranslucent', {'Color': tuple(np.minimum(np.array(col) * 1.5, 1))})
            m = n.add('ShaderNodeMixShader')
            m.inputs[0].default_value = tr
            n.t.links.new(d.outputs[0], m.inputs[1])
            n.t.links.new(t.outputs[0], m.inputs[2])
            n.t.links.new(m.outputs[0], out.inputs[0])
        D(name, custom=f)
    cloth_glow(s('#a0386e'), .30, 'curtain')
    cloth_glow(s('#fff3e2'), .55, 'sheer')
    cloth_glow(s('#6b2f73'), .15, 'valance')


# ---------------------------------------------------------------- architecture

def panel(w, h, mat, tile=4., t=.3):
    """Wall slab in the XZ plane, front face towards -Y, with tiled UVs in world units."""
    P = np.array([[(0, 0, 0), (0, 0, h)], [(w, 0, 0), (w, 0, h)]], float)
    return grid(P, mat=mat, uv=(np.array([0, w / tile]), np.array([0, h / tile])))


def wall_with_window(length, win, z0, z1, tile=4.):
    """Wall made of four panels around an opening. win = (a0, a1, b0, b1) along the wall and height."""
    a0, a1, b0, b1 = win
    out = []

    def rect(x0, x1, y0, y1):
        P = np.array([[(x0, 0, y0), (x0, 0, y1)], [(x1, 0, y0), (x1, 0, y1)]], float)
        out.append(grid(P, mat='wallpaper', uv=(np.array([x0, x1]) / tile, np.array([y0, y1]) / tile)))
    rect(0, a0, z0, z1)
    rect(a1, length, z0, z1)
    rect(a0, a1, z0, b0)
    rect(a0, a1, b1, z1)
    return join(out)


def window(w, h, cols=2, rows=3):
    """Casement with deep reveal, sill and glazing bars; origin at the lower-left inner corner, room on -Y."""
    ms = []
    fr = .42
    for x in (-fr / 2, w + fr / 2):
        ms.append(rbox(fr, .5, h + 2 * fr, .06, 3, 'window_white').at(x, -.12, h / 2))
    ms.append(rbox(w + 2 * fr, .5, fr, .06, 3, 'window_white').at(w / 2, -.12, h + fr / 2))
    ms.append(rbox(w + 1.6, 1.25, .30, .10, 4, 'window_white').at(w / 2, -.45, -.15))
    ms.append(rbox(w + 1.1, .4, .5, .08, 3, 'window_white').at(w / 2, -.10, -.52))
    for i in range(1, cols):
        ms.append(rbox(.46 if cols == 2 else .28, .34, h, .07, 3, 'window_white').at(w * i / cols, .05, h / 2))
    for i in range(cols):
        x0 = w * i / cols
        for k in (1,):
            ms.append(rbox(.17, .20, h, .05, 2, 'window_white').at(x0 + w / cols / 2, .05, h / 2))
        for j in range(1, rows + 1):
            ms.append(rbox(w / cols, .20, .17, .05, 2, 'window_white').at(x0 + w / cols / 2, .05, h * j / (rows + 1)))
    return join(ms)


def curtain(w, h, side=1, folds=9, tie=.42, seed=0, mat='curtain'):
    """Velvet drape gathered at a tie-back; hangs from z = h to the floor, wall on +Y."""
    r = np.random.default_rng(seed)
    nu, nv = folds * 16, 60
    u, v = np.linspace(0, 1, nu), np.linspace(0, 1, nv)
    U, V = np.meshgrid(u, v, indexing='ij')
    t = np.exp(-((V - tie) / .17) ** 2)
    width = w * (1 - .62 * t) * (1 - .12 * V)
    x = (U * width + (0 if side > 0 else 0))
    ph = r.uniform(-.5, .5, folds + 2)
    p = np.interp(U * folds, np.arange(folds + 2), np.arange(folds + 2) + ph * .5)
    dep = .42 * (1 - .55 * t) * (.75 + .25 * np.sin(p * 2.1))
    y = -dep * (.5 + .5 * np.cos(p * tau)) - .15 * t
    x = x + .10 * np.sin(p * tau * 1.0 + .8) * (1 - .5 * t)
    P = np.stack([x * side, y, V * h], -1)
    ms = [grid(P, mat=mat)]
    k = 34
    a = np.arange(k) * tau / k
    tw = w * .38 * .5 + .12
    ring = np.stack([(tw + np.cos(a) * (tw + .10)) * side, -.32 + np.sin(a) * .42, tie * h + .22 * np.cos(a)], 1)
    ms.append(tube(ring, .10, 8, 'gold_fringe', closed=True))
    return join(ms)


def valance(w, swags=3, drop=2.1):
    """Scalloped pelmet with a gold bullion fringe."""
    nu, nv = swags * 44, 16
    u, v = np.linspace(0, 1, nu), np.linspace(0, 1, nv)
    U, V = np.meshgrid(u, v, indexing='ij')
    s = (U * swags) % 1.
    low = drop * (.52 + .48 * np.sin(np.clip(s, 0, 1) * pi) ** .8)
    x = U * w
    z = -V * low
    y = -.62 - .22 * np.sin(V * pi) - .10 * np.sin(V * 16 + 3 * np.sin(s * pi)) * np.sin(s * pi)
    P = np.stack([x, y, z], -1)
    ms = [grid(P, mat='valance')]
    ms.append(rbox(w + .5, .9, .42, .12, 4, 'walnut_x').at(w / 2, -.36, .10))
    e = P[:, -1]
    ms.append(tube(e, .085, 8, 'gold_fringe'))
    for i in range(0, nu, 2):
        ms.append(tube([e[i] - (0, 0, .02), e[i] + (.015 * sin(i), 0, -.42)], [.040, .026], 5, 'gold_fringe', round_caps=False))
    for i in range(swags + 1):
        x0 = w * i / swags
        ms.append(lathe([(0, -1.25), (.10, -1.25), (.15, -.80), (.10, -.62), (.16, -.50), (.12, -.36), (.05, -.30), (0, -.28)], 16, 'gold_fringe').at(x0, -.86, -drop * .42 + .15))
    return join(ms)


def architecture(c):
    W, H = L.X1 - L.X0, L.CEIL - L.FLOOR
    fl = grid(np.array([[(L.X0, L.Y0, L.FLOOR), (L.X0, L.Y1, L.FLOOR)], [(L.X1, L.Y0, L.FLOOR), (L.X1, L.Y1, L.FLOOR)]], float), mat='floor',
              uv=(np.array([0, W / 20.]), np.array([0, (L.Y1 - L.Y0) / 20.])))
    bl.obj(fl, 'floor', c, smooth=False)
    ce = grid(np.array([[(L.X0, L.Y0, L.CEIL), (L.X1, L.Y0, L.CEIL)], [(L.X0, L.Y1, L.CEIL), (L.X1, L.Y1, L.CEIL)]], float), mat='ceiling')
    walls = [bl.obj(ce, 'ceiling', c, smooth=False)]
    f = L.FLOOR
    a = L.WIN_BACK
    back = wall_with_window(W, (a[0] - L.X0, a[1] - L.X0, a[2] - f, a[3] - f), 0, H).at(L.X0, L.Y1, f)
    b = L.WIN_LEFT
    D = L.Y1 - L.Y0
    left = wall_with_window(D, (b[0] - L.Y0, b[1] - L.Y0, b[2] - f, b[3] - f), 0, H).rz(pi / 2).at(L.X0, L.Y0, f)
    right = panel(D, H, 'wallpaper').rz(-pi / 2).at(L.X1, L.Y1, f)
    front = panel(W, H, 'wallpaper').rz(pi).at(L.X1, L.Y0, f)
    walls += [bl.obj(m, n, c, smooth=False) for m, n in ((back, 'wall_back'), (left, 'wall_left'), (right, 'wall_right'), (front, 'wall_front'))]
    # panelled wainscot, chair rail, skirting and cornice

    def dado(length, skip=None):
        ms = [rbox(length, .16, 5.0, .03, 2, 'wainscot').at(length / 2, -.06, 2.5), rbox(length, .5, .34, .12, 4, 'wainscot').at(length / 2, -.18, 5.1),
              rbox(length, .34, .9, .08, 3, 'wainscot').at(length / 2, -.14, .45), rbox(length, .8, .55, .2, 4, 'wainscot').at(length / 2, -.35, H - .28)]
        n = int(length / 3.2)
        for i in range(n):
            x = (i + .5) * length / n
            w = length / n - .7
            ms.append(tube(np.column_stack([rrect(w, 3.2, .08, 3)[:, 0] + x, np.full(12, -.15), rrect(w, 3.2, .08, 3)[:, 1] + 2.95]), .075, 6, 'wainscot', closed=True))
        return join(ms)
    walls += [bl.obj(dado(W).at(L.X0, L.Y1, f), 'dado_back', c, sharp=40), bl.obj(dado(D).rz(pi / 2).at(L.X0, L.Y0, f), 'dado_left', c, sharp=40),
              bl.obj(dado(D).rz(-pi / 2).at(L.X1, L.Y1, f), 'dado_right', c, sharp=40), bl.obj(dado(W).rz(pi).at(L.X1, L.Y0, f), 'dado_front', c, sharp=40)]
    # windows with drapes
    w1, h1 = a[1] - a[0], a[3] - a[2]
    w2, h2 = b[1] - b[0], b[3] - b[2]
    bl.obj(window(w1, h1), 'window_back', c, sharp=40, loc=(a[0], L.Y1, a[2]))
    bl.obj(window(w2, h2, 3), 'window_left', c, sharp=40, loc=(L.X0, b[0], b[2]), rot=(0, 0, pi / 2))
    full = a[3] - f + .9
    bl.obj(curtain(3.4, full, 1, seed=1), 'curtain_bl', c, loc=(a[0] - 1.5, L.Y1 - .45, f))
    bl.obj(curtain(3.4, full, -1, seed=2), 'curtain_br', c, loc=(a[1] + 1.5, L.Y1 - .45, f))
    bl.obj(curtain(3.6, full, 1, seed=3), 'curtain_ll', c, loc=(L.X0 + .45, b[0] - 1.6, f), rot=(0, 0, pi / 2))
    bl.obj(curtain(3.6, full, -1, seed=4), 'curtain_lr', c, loc=(L.X0 + .45, b[1] + 1.6, f), rot=(0, 0, pi / 2))
    bl.obj(valance(w1 + 3.6, 3), 'valance_back', c, loc=(a[0] - 1.8, L.Y1, a[3] + 1.2))
    bl.obj(valance(w2 + 4., 4), 'valance_left', c, loc=(L.X0, b[0] - 2., b[3] + 1.2), rot=(0, 0, pi / 2))
    # sunlit garden cards behind the glass
    v1 = grid(np.array([[(-26, 0, -9), (-26, 0, 25)], [(4, 0, -9), (4, 0, 25)]], float), mat='view')
    v2 = grid(np.array([[(0, -22, -9), (0, -22, 25)], [(0, 20, -9), (0, 20, 25)]], float), mat='view', flip=True)
    cards = [bl.obj(v1, 'garden_back', c, loc=(0, L.Y1 + 7, 0)), bl.obj(v2, 'garden_left', c, loc=(L.X0 - 7, 0, 0))]
    for o in cards:
        o.visible_shadow = False
        o.visible_diffuse = False
    return walls


# ---------------------------------------------------------------- furniture

def turned_leg(h, r=.36, mat='walnut_z'):
    return lathe(catmull(np.array([(r * .45, 0), (r * .62, h * .04), (r * .50, h * .12), (r * .62, h * .30), (r * .95, h * .58), (r * .70, h * .74), (r * 1.05, h * .80),
                                   (r * 1.05, h * .84), (r * .8, h * .88), (r * 1.1, h * .92), (r * 1.1, h)]), 6), 28, mat)


def bed():
    ms = []
    x, y0, y1, f = L.BED_X + .55, L.BED_Y0 - .55, L.BED_Y1 + .60, L.FLOOR
    # side rails
    for s in (-1, 1):
        ms.append(rbox(.55, y1 - y0, 1.7, .16, 4, 'oak_y').at(s * x, (y0 + y1) / 2, -2.0))
        ms.append(rbox(.70, y1 - y0 - 1, .30, .12, 4, 'oak_y').at(s * x, (y0 + y1) / 2, -1.12))
    # headboard: arched panel between posts, a flat rail on top carries the track

    def board(top, arch, yy, th):
        w = x * 2 - .8
        xs = np.linspace(-w / 2, w / 2, 41)
        zt = top + arch * np.cos(xs / w * pi) ** 1.5
        poly = np.concatenate([np.stack([xs, zt], 1), [(w / 2, -2.4), (-w / 2, -2.4)]])
        m = extrude(poly, th, .12, 3, 'oak_x').rx(pi / 2).at(0, yy + th / 2, 0)
        rail = np.column_stack([xs, np.full(41, yy), zt + .12])
        return [m, sweep(rail, rrect(th + .45, .42, .18, 5), mat='oak_x', up=(0, 0, 1))]
    ms += board(3.4, .9, y1 + .1, .55)
    ms += board(.55, .55, y0 - .1, .50)
    # heart cut-outs become inlaid panels
    for i in (-1, 0, 1):
        p = heart(40) * (.62 if i == 0 else .48)
        ms.append(extrude(p, .12, .05, 2, 'coral_enamel' if i == 0 else 'butter_enamel').rx(pi / 2).at(i * 3.6, y1 - .16, 2.4 if i else 2.75))
        ms.append(extrude(p, .12, .05, 2, 'coral_enamel' if i == 0 else 'butter_enamel').rx(pi / 2).at(i * 3.6, y0 - .32, -.45))
    for s in (-1, 1):
        for yy, top in ((y1 + .1, 4.35), (y0 - .1, 1.15)):
            h = top - f
            ms.append(lathe(catmull(np.array([(.30, 0), (.42, .25), (.34, .8), (.46, 1.6), (.46, h - 2.2), (.38, h - 1.6), (.52, h - 1.2), (.52, h - .5), (.62, h - .3), (.62, h - .1), (.34, h)]), 5), 32, 'oak_z').at(s * (x + .05), yy, f))
            ms.append(ball(.62, 28, 'oak_z').at(s * (x + .05), yy, top + .48))
    return join(ms)


def drawers(x0, x1, y0, y1, top, cols=3, rows=2, face='x', wood_='walnut', knob='gold'):
    """Chest of drawers whose front looks along +X (face='x') or -Y (face='y')."""
    f = L.FLOOR
    dx, dy = x1 - x0, y1 - y0
    c = ((x0 + x1) / 2, (y0 + y1) / 2)
    w, d = (dy, dx) if face == 'x' else (dx, dy)
    h = top - f
    ms = [rbox(w, d, h - 1.55, .22, 4, wood_ + '_x').at(0, 0, 1.0 + (h - 1.55) / 2), rbox(w + .55, d + .45, .50, .20, 5, wood_ + '_x').at(0, 0, h - .25)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            ms.append(turned_leg(1.25, .42, wood_ + '_z').at(sx * (w / 2 - .5), sy * (d / 2 - .5), 0))
    iw, ih = (w - .5) / cols, (h - 1.95) / rows
    for i in range(cols):
        for j in range(rows):
            cx, cz = -w / 2 + .25 + (i + .5) * iw, 1.15 + (j + .5) * ih
            ms.append(rbox(iw - .26, .30, ih - .24, .12, 4, wood_ + '_x').at(cx, -d / 2 - .06, cz))
            for s in (-.22, .22):
                ms.append(lathe([(0, 0), (.09, 0), (.07, .12), (.17, .22), (.17, .32), (0, .38)], 20, knob).rx(pi / 2).at(cx + s * iw, -d / 2 - .20, cz))
    m = join(ms)
    if face == 'x':
        m = m.rz(pi / 2)
    return m.at(c[0], c[1], f)


def armchair():
    """Button-tufted wing chair; the seat faces -Y, origin at floor centre."""
    ms = []
    # tufted back: plump diamonds, soft valleys between them and a dimple under every button
    nu, nv = 210, 260
    u, v = np.linspace(-1, 1, nu), np.linspace(0, 1, nv)
    U, V = np.meshgrid(u, v, indexing='ij')
    w = 2.45 + .35 * V - .75 * ramp(V, .78, 1.) * np.abs(U) ** 3
    x, z = U * w, 2.6 + V * 6.3 * (1 - .10 * U ** 4)
    lat = 1.12
    a, b = np.sin((x + z) / lat * pi) ** 2, np.sin((x - z) / lat * pi) ** 2
    tuft = (1 - .50 * np.exp(-a / .16)) * (1 - .50 * np.exp(-b / .16)) * (.55 + .45 * np.sqrt(a * b)) - .10 * np.exp(-(a + b) / .06)
    edge = ramp(1 - np.abs(U), 0, .14) * ramp(1 - V, 0, .10)
    y = -(.42 + .36 * tuft) * edge - .12 * edge + .55 * np.abs(U) ** 3 * -1 + V * .75
    ms.append(grid(np.stack([x, y, z], -1), mat='tuft', flip=False))
    ms.append(grid(np.stack([x, np.where(edge < 1, y, y) * 0 + V * .75 + .75 * edge ** .4, z], -1), mat='tuft', flip=True))
    for i in range(-5, 6):
        for j in range(-1, 9):
            for k in (0, .5):
                xx, zz = (i + k) * lat, 2.6 + (j + k) * lat
                hw = 2.45 + .35 * (zz - 2.6) / 6.3
                if abs(xx) < hw * .86 and 3. < zz < 8.2:
                    ms.append(ball(.095, 16, 'tuft_dark', sz=(1, .55, 1)).at(xx, (zz - 2.6) / 6.3 * .75 - .53 - .55 * abs(xx / hw) ** 3, zz))
    # wings, arms, seat
    for s in (-1, 1):
        wing = np.array([(0, 5.0), (-1.6, 5.1), (-1.95, 6.3), (-1.55, 8.0), (-.2, 8.75), (.75, 8.4), (.75, 5.0)])
        ms.append(extrude(chaikin(wing, 3, True), .62, .26, 5, 'tuft').ry(0).xf(np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]], float)).at(s * 2.72 - .31, .2, 0))
        t = np.linspace(0, 1, 30)
        arm = np.stack([np.full(30, s * 2.75), lerp(-3.4, .4, t), 4.75 + .20 * np.sin(t * pi)], 1)
        ms.append(tube(arm, .62, 24, 'tuft', round_caps=False))
        ms.append(rbox(.82, 3.9, 3.0, .30, 5, 'tuft').at(s * 2.75, -1.45, 3.05))
        sp = np.linspace(0, 3.6 * pi, 60)
        rr = lerp(.54, .06, np.linspace(0, 1, 60))
        ms.append(tube(np.stack([s * 2.75 + rr * np.cos(sp), np.full(60, -3.44), 4.75 + rr * np.sin(sp)], 1), .05, 6, 'tuft_dark'))
        for yy in (-2.9, .6):
            ms.append(turned_leg(1.7, .34).at(s * 2.6, yy, 0))
    ms.append(rbox(4.9, 3.9, 1.5, .35, 5, 'tuft').at(0, -1.45, 2.3))
    nu, nv = 60, 60
    u = np.sin(np.linspace(-pi / 2, pi / 2, nu))
    U, V = np.meshgrid(u, u, indexing='ij')
    puff = ((1 - U ** 6) * (1 - V ** 6)) ** .45
    for s in (1, -1):
        ms.append(grid(np.stack([U * 2.32, V * 1.95 - 1.55, 3.45 + s * .55 * puff], -1), mat='tuft', flip=s < 0))
    return join(ms)


def book(w, h, t, mat):
    """Upright book: cover, pages and raised bands; spine faces -Y."""
    ms = [rbox(t, w, h, min(.05, t * .3), 2, mat).at(0, w / 2, h / 2), rbox(t * .78, w * .96, h * .955, .02, 1, 'paper').at(0, w * .54, h / 2)]
    for z in (.16, .24, .80):
        ms.append(rbox(t * 1.04, .03, .05, .012, 1, 'gold').at(0, -.004, h * z))
    return join(ms)


COLS = ['coral_enamel', 'teal_enamel', 'butter_enamel', 'navy_enamel', 'mint_enamel', 'lilac_enamel']


def books(n, seed, depth=1.5, hmax=2.2):
    r = np.random.default_rng(seed)
    x, ms = 0, []
    for i in range(n):
        t = r.uniform(.22, .55)
        h = r.uniform(.72, 1.) * hmax
        m = book(depth * r.uniform(.8, 1.), h, t, COLS[int(r.integers(0, 6))])
        if i == n - 1:
            m = m.ry(.20).at(.26, 0, .05)
        ms.append(m.at(x + t / 2, 0, 0))
        x += t + .03
    return join(ms)


def shelf(w, h, d, tiers, wood_='oak'):
    """Open bookcase; front along -Y, origin at the floor centre of the back."""
    ms = []
    for s in (-1, 1):
        ms.append(rbox(.40, d, h, .12, 3, wood_ + '_z').at(s * (w / 2 - .2), -d / 2, h / 2))
    ms.append(rbox(w - .3, .18, h - .3, .04, 2, wood_ + '_x').at(0, -.10, h / 2))
    for z in tiers:
        ms.append(rbox(w - .5, d - .1, .34, .10, 3, wood_ + '_x').at(0, -d / 2, z))
    ms.append(rbox(w + .5, d + .4, .45, .16, 4, wood_ + '_x').at(0, -d / 2, h + .1))
    ms.append(rbox(w + .2, d + .2, .8, .12, 3, wood_ + '_x').at(0, -d / 2, .4))
    return join(ms)


def lamp():
    ms = [lathe(catmull(np.array([(.0, 0), (.95, 0), (1.0, .12), (.80, .25), (.45, .4), (.62, .9), (.95, 1.5), (.80, 2.1), (.36, 2.5), (.22, 2.7), (.22, 3.1)]), 7), 48, 'teal_enamel'),
          lathe([(1.02, .02), (1.03, .10), (.98, .14)], 48, 'gold')]
    n, k = 120, 12
    a = np.arange(n) * tau / n
    r = np.linspace(1.75, 1.10, k)
    z = np.linspace(2.75, 5.0, k)
    pl = 1 + .018 * np.cos(a * 40)
    P = np.stack([np.cos(a)[:, None] * r * pl[:, None], np.sin(a)[:, None] * r * pl[:, None], np.broadcast_to(z, (n, k))], -1)
    ms.append(grid(P, cu=True, mat='lampshade'))
    for rr, zz in ((1.76, 2.75), (1.11, 5.0)):
        ms.append(torus(rr, .055, 80, 8, 'coral_enamel').at(0, 0, zz))
    return join(ms)


def clock():
    """Twin-bell alarm clock facing -Y."""
    ms = [lathe([(0, 0), (.80, 0), (.90, .08), (.92, .25), (.90, .52), (.82, .60), (0, .60)], 48, 'coral_enamel'),
          lathe([(0, .61), (.74, .61), (.76, .60)], 48, 'white_enamel', cap=False), torus(.79, .07, 56, 10, 'gold').at(0, 0, .60)]
    for i in range(12):
        a = i * tau / 12
        L_ = .13 if i % 3 == 0 else .07
        ms.append(rbox(L_, .035, .02, .008, 1, 'black_satin').at((.62) * cos(a), .62 * sin(a), .62) if False else rbox(L_, .035, .02, .008, 1, 'black_satin').at(.62, 0, .625).rz(a))
    ms.append(rbox(.40, .05, .02, .008, 1, 'black_satin').at(.17, 0, .64).rz(2.3))
    ms.append(rbox(.56, .035, .02, .008, 1, 'black_satin').at(.25, 0, .655).rz(.35))
    m = join(ms).rx(pi / 2).at(0, .30, 1.12)
    ex = []
    for s in (-1, 1):
        ex.append(lathe([(0, .38), (.16, .36), (.32, .24), (.38, .05), (.36, 0)], 28, 'gold', cap=False).ry(s * .55).at(s * .52, 0, 1.96))
        ex.append(tube([(s * .45, 0, .45), (s * .72, 0, 0)], [.09, .07], 10, 'gold'))
    ex.append(tube(np.column_stack([.34 * np.cos(np.linspace(0, pi, 16)), np.zeros(16), 2.2 + .30 * np.sin(np.linspace(0, pi, 16))]), .05, 8, 'gold'))
    return join([m] + ex)


def frame(k, w=2., h=2., fr='gold'):
    """Framed picture facing -Y; origin at the centre."""
    bl.define(f'pic{k}', tex=textures.picture(k), rough=.6, coat=.3)
    P = np.array([[(-w / 2, 0, -h / 2), (-w / 2, 0, h / 2)], [(w / 2, 0, -h / 2), (w / 2, 0, h / 2)]], float)
    ms = [grid(P, mat=f'pic{k}').at(0, -.08, 0)]
    c = np.array([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]) * 1.05
    for i in range(4):
        a, b = c[i], c[(i + 1) % 4]
        d = unit(b - a)
        p = np.array([(*(a - d * .10), 0), (*(b + d * .10), 0)])
        ms.append(sweep(np.stack([p[:, 0], np.full(2, -.07), p[:, 1]], 1), rrect(.26, .24, .08, 4), mat=fr, up=(0, -1, 0)))
    return join(ms)


def leaf(L_, w, bend, mat='leaf', droop=1., nu=14, nv=7):
    """Blade growing along +Y and arching down."""
    u, v = np.linspace(0, 1, nu), np.linspace(-1, 1, nv)
    U, V = np.meshgrid(u, v, indexing='ij')
    ang = bend - droop * U * 1.7
    ds = L_ / (nu - 1)
    a = bend - droop * u * 1.7
    y = np.concatenate([[0], np.cumsum(np.cos(a[:-1]) * ds)])
    z = np.concatenate([[0], np.cumsum(np.sin(a[:-1]) * ds)])
    wd = w * np.sin(np.clip(u, 0, 1) ** .72 * pi) ** .85 + .012
    x = V * wd[:, None]
    lift = .30 * np.abs(V) * wd[:, None]
    P = np.stack([x, y[:, None] - np.sin(ang) * lift, z[:, None] + np.cos(ang) * lift], -1)
    m = grid(P, mat=mat, flip=True)
    return m


def flower(r, mat='petal'):
    """Lily: six recurved petals around stamens; opens towards +Z."""
    ms = []
    for i in range(6):
        ms.append(leaf(r, r * .27, 1.05, mat, 1.0, 12, 7).rz(i * tau / 6 + (.1 if i % 2 else 0)))
        a = i * tau / 6 + .3
        ms.append(tube([(0, 0, 0), (cos(a) * r * .22, sin(a) * r * .22, r * .52)], [.016 * r, .012 * r], 5, 'stamen'))
        ms.append(ball(r * .05, 8, 'stamen', sz=(1, 1, 1.6)).at(cos(a) * r * .23, sin(a) * r * .23, r * .55))
    return join(ms)


def plant(seed, n=22, L_=3.4, flowers=5, pot='terracotta', petal='petal', pr=1.25):
    r = np.random.default_rng(seed)
    ph = pr * 1.65
    ms = [lathe(catmull(np.array([(pr * .62, 0), (pr * .72, .05), (pr * .92, ph * .7), (pr * 1.0, ph * .82), (pr * 1.16, ph * .84), (pr * 1.18, ph), (pr * 1.05, ph * 1.01), (pr * .98, ph * .9)]), 5), 44, pot),
          lathe([(0, ph * .9), (pr, ph * .88)], 32, 'soil', cap=False)]
    for i in range(n):
        a = i * 2.39996 + r.uniform(-.2, .2)
        k = i / n
        m = leaf(L_ * r.uniform(.75, 1.1), L_ * .125 * r.uniform(.8, 1.25), 1.42 - .85 * k, 'leaf' if r.random() < .6 else 'leaf_dark', r.uniform(.7, 1.15))
        ms.append(m.rz(a).at(cos(a + pi / 2) * .25 * pr, sin(a + pi / 2) * .25 * pr, ph * .9))
    for i in range(flowers):
        a = i * 2.39996 + 1.1
        t = r.uniform(.25, .75)
        top = A(cos(a) * L_ * t, sin(a) * L_ * t, ph + L_ * r.uniform(.72, 1.08))
        p = catmull(np.array([(0, 0, ph * .9), (cos(a) * L_ * t * .35, sin(a) * L_ * t * .35, ph + L_ * .45), top]), 8)
        ms.append(tube(p, .045, 7, 'leaf_dark'))
        d = unit(A(cos(a) * .9, sin(a) * .9, .75))
        ms.append(flower(L_ * .30, petal).xf(mtx(frame_z(d), top)))
    return join(ms)


def mobile():
    """Hanging cot mobile with felt stars, a moon and clouds. Returns the hoop and the separate hangers."""
    hoop = [torus(2.1, .10, 80, 10, 'oak_x'), torus(.35, .07, 40, 8, 'gold').at(0, 0, 1.5)]
    for i in range(3):
        a = i * tau / 3
        hoop.append(tube([(2.1 * cos(a), 2.1 * sin(a), 0), (.35 * cos(a), .35 * sin(a), 1.5)], .025, 6, 'paper'))
    hoop.append(tube([(0, 0, 1.5), (0, 0, 9)], .035, 6, 'paper'))
    hang = []
    for i in range(7):
        a = i * tau / 7
        Ln = 1.6 + .8 * ((i * 3) % 4) / 3
        k = i % 3
        if k == 0:
            m = extrude(star(5, .62, .30, 2), .30, .13, 4, 'butter_enamel').at(0, 0, -.15).rx(pi / 2)
        elif k == 1:
            c = np.concatenate([circle2(.62, 36)])
            m = extrude(np.concatenate([arc(0, 0, .62, -2.1, 2.1, 26), arc(.38, 0, .50, 2.35, -2.35, 26)]), .28, .10, 3, 'white_enamel').at(0, 0, -.14).rx(pi / 2)
        else:
            m = join([ball(.36, 20, 'mint_enamel', sz=(1, .6, 1)).at(-.36, 0, -.05), ball(.46, 20, 'mint_enamel', sz=(1, .6, 1)).at(.03, 0, .08), ball(.33, 20, 'mint_enamel', sz=(1, .6, 1)).at(.45, 0, -.05)])
        m = join([m.at(0, 0, -Ln), tube([(0, 0, 0), (0, 0, -Ln + .4)], .018, 5, 'paper')])
        hang.append((m, (2.1 * cos(a), 2.1 * sin(a), 0), a))
    return join(hoop), hang


def wardrobe():
    ms = [rbox(8, 3.4, 15.5, .25, 4, 'walnut_z').at(0, 1.7, 8.2), rbox(8.9, 4, .7, .25, 5, 'walnut_x').at(0, 1.6, 16.2), rbox(8.5, 3.8, .9, .2, 4, 'walnut_x').at(0, 1.6, .45)]
    for s in (-1, 1):
        ms.append(rbox(3.7, .3, 13.6, .12, 4, 'walnut_z').at(s * 1.95, -.05, 8.3))
        for z, h in ((4.6, 5.2), (11.4, 6.2)):
            ms.append(rbox(2.6, .2, h, .10, 4, 'walnut_z').at(s * 1.95, -.22, z))
        ms.append(ball(.22, 18, 'gold').at(s * .38, -.42, 8.2))
    return join(ms)


def door():
    ms = [rbox(7.4, .5, 16.6, .1, 3, 'window_white').at(0, .1, 8.3), rbox(6.1, .4, 15.3, .08, 3, 'mint_enamel').at(0, -.12, 7.7)]
    for x in (-1.45, 1.45):
        for z, h in ((3.6, 5.0), (11., 7.0)):
            ms.append(rbox(2.2, .2, h, .09, 4, 'mint_enamel').at(x, -.32, z))
    ms.append(ball(.32, 22, 'gold').at(2.6, -.72, 7.2))
    ms.append(lathe([(0, 0), (.3, 0), (.3, .06), (.12, .12), (.10, .4)], 20, 'gold').rx(pi / 2).at(2.6, -.3, 7.2))
    return join(ms)


def globe():
    ms = [lathe([(0, 0), (.62, 0), (.66, .10), (.30, .22), (.10, .30), (.10, .62)], 32, 'gold'), ball(.85, 36, 'globe').at(0, 0, 1.55)]
    a = np.linspace(-pi / 2 - .3, pi / 2 - .3, 30)
    ms.append(tube(np.stack([.98 * np.cos(a), 0 * a, 1.55 + .98 * np.sin(a)], 1), .05, 8, 'gold'))
    return join(ms)


def define_globe():
    def f(n, out):
        co = n.add('ShaderNodeTexCoord').outputs['Object']
        a = n.noise(co, 1.25, 4.)
        col = n.ramp(a, [(.50, tuple(bl.srgb('#3b8fc4'))), (.515, tuple(bl.srgb('#e8d7a0'))), (.535, tuple(bl.srgb('#7dae5b'))), (.70, tuple(bl.srgb('#c9a25a')))])
        b = n.add('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .25, 'Coat Weight': .6})
        n.t.links.new(b.outputs[0], out.inputs[0])
    bl.define('globe', custom=f)


def build(c):
    """Build the whole set. Returns the walls that must not block the sun."""
    from . import cars
    cars.define_materials()
    define_materials()
    define_globe()
    walls = architecture(c)
    f = L.FLOOR
    bl.obj(bed(), 'bed_frame', c, sharp=40)
    x0, x1, y0, y1, t = L.DRESSER
    bl.obj(drawers(x0, x1, y0, y1, t, 4, 2, 'x'), 'dresser', c, sharp=40)
    x0, x1, y0, y1, t = L.STAND
    bl.obj(drawers(x0, x1, y0, y1, t, 1, 2, 'y', 'oak'), 'nightstand', c, sharp=40)
    # rug with fringe
    rw, rd = 31., 23.
    P = np.array([[(-rw / 2, -rd / 2, .07), (-rw / 2, rd / 2, .07)], [(rw / 2, -rd / 2, .07), (rw / 2, rd / 2, .07)]], float)
    fr = []
    for i in range(150):
        y = lerp(-rd / 2 + .1, rd / 2 - .1, i / 149)
        for s in (-1, 1):
            fr.append(tube([(s * rw / 2, y, .06), (s * (rw / 2 + .55), y + .06 * sin(i * 2.3), .03)], [.055, .03], 5, 'rug_fringe', round_caps=False))
    bl.obj(join([grid(P, mat='rug')] + fr), 'rug', c, loc=(-.5, -11., f))
    # reading corner
    ch = bl.obj(armchair(), 'armchair', c, sharp=50, loc=(14.2, -4.0, f), rot=(0, 0, -1.15))
    bl.inst(ch, 'armchair2', c, loc=(-15.6, -15.5, f), rot=(0, 0, 2.25))
    # bookcase on the right of the back wall
    tiers = (.95, 4.2, 7.6, 11.0)
    bl.obj(shelf(7.6, 14.6, 2.6, tiers), 'bookcase', c, sharp=40, loc=(14.6, L.Y1 - .05, f))
    k = 0
    for z, items in zip(tiers, ((-3.2, 9, 0.5, 7), (-3.2, 6, 1.4, 5), (-3.2, 8, 1.6, 5), (-3.2, 5, .4, 7))):
        a, n1, b, n2 = items
        for xx, n in ((a, n1), (b, n2)):
            k += 1
            bl.obj(books(n, k, 1.7, 2.4), f'books_{k}', c, sharp=40, loc=(14.6 + xx, L.Y1 - 2.15, f + z + .17))
    bl.obj(globe(), 'globe', c, sharp=40, loc=(13.8, L.Y1 - 1.4, f + 7.6 + .17))
    # nightstand dressing
    bl.obj(lamp(), 'lamp', c, sharp=50, loc=(11.3, 8.8, L.STAND[4]))
    bl.obj(clock(), 'clock', c, sharp=40, loc=(10.2, 6.1, L.STAND[4]), rot=(0, 0, -.5))
    bl.obj(books(3, 90, 1.7, 2.2).ry(pi / 2).at(0, 0, 0), 'books_flat', c, sharp=40, loc=(9.6, 8.4, L.STAND[4] + .62), rot=(0, 0, .3))
    # pictures
    for i, (x, z, w, h) in enumerate(((-4.6, 11.4, 3.0, 3.0), (-.6, 12.4, 3.6, 3.6), (3.8, 11.2, 3.0, 3.0), (7.4, 13.2, 2.6, 2.6))):
        bl.obj(frame(i, w, h, 'gold' if i % 2 else 'oak_x'), f'picture_{i}', c, sharp=40, loc=(x, L.Y1 - .08, z))
    # greenery
    bl.obj(plant(3, 26, 4.2, 6), 'plant_window', c, sharp=50, loc=(-17.6, 9.8, f))
    bl.obj(plant(5, 20, 2.5, 5, 'white_enamel', 'petal', .85), 'plant_dresser', c, sharp=50, loc=(-12.4, -4.9, L.DRESSER[4]))
    bl.obj(plant(9, 24, 4.4, 6, 'teal_enamel', 'petal_orange', 1.35), 'plant_chair', c, sharp=50, loc=(16.6, 1.6, f))
    # far side of the room, seen only over the baby's shoulder
    bl.obj(wardrobe(), 'wardrobe', c, sharp=40, loc=(9.5, L.Y0 + .1, f), rot=(0, 0, pi))
    bl.obj(door(), 'door', c, sharp=40, loc=(-6., L.Y0 + .3, f), rot=(0, 0, pi))
    hoop, hang = mobile()
    mo = bl.obj(hoop, 'mobile_hoop', c, sharp=40, loc=(0, 4.6, 12.2))
    parts = []
    for i, (m, loc, a) in enumerate(hang):
        parts.append(bl.obj(m, f'mobile_{i}', c, sharp=40, parent=mo, loc=loc, rot=(0, 0, a)))
    return dict(walls=walls, mobile=mo, hangers=parts)


def obj_scaled(*a, **k):
    return bl.obj(*a, **k)
