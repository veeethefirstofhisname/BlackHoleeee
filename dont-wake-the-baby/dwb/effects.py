"""Small practical effects: drifting motes, impact puffs, sparks, wind streaks, confetti and tears."""
from math import cos, pi, sin, tau

import bpy
import numpy as np

from . import bl, layout as L
from .geo import A, M, ball, grid, join, lerp, ramp, rot, tube, unit
from .timeline import SHOTS, TC, film_to_story as FS


def define():
    def soft(n, out):
        # camera-facing dust card: radial falloff times the object's own fade
        uv = n.add('ShaderNodeTexCoord').outputs['UV']
        c = n.add('ShaderNodeVectorMath', operation='DISTANCE')
        n.set(c.inputs[0], uv)
        c.inputs[1].default_value = (.5, .5, 0)
        r = n.math('MULTIPLY', c.outputs['Value'], 2.)
        nz = n.noise(n.vscale(uv, 3.2), 1., 3.)
        a = n.math('MULTIPLY', n.math('POWER', n.math('SUBTRACT', 1., r, clamp=True), 1.6), n.math('MULTIPLY_ADD', nz, 1.5, -.15, clamp=True), clamp=True)
        inf = n.add('ShaderNodeObjectInfo')
        a = n.math('MULTIPLY', a, inf.outputs['Alpha'])
        d = n.add('ShaderNodeBsdfDiffuse', {'Color': tuple(bl.srgb('#ffe9d2'))})
        t = n.add('ShaderNodeBsdfTranslucent', {'Color': tuple(bl.srgb('#ffe0bd'))})
        s = n.add('ShaderNodeAddShader')
        n.t.links.new(d.outputs[0], s.inputs[0])
        n.t.links.new(t.outputs[0], s.inputs[1])
        tr = n.add('ShaderNodeBsdfTransparent')
        m = n.add('ShaderNodeMixShader')
        n.set(m.inputs[0], a)
        n.t.links.new(tr.outputs[0], m.inputs[1])
        n.t.links.new(s.outputs[0], m.inputs[2])
        n.t.links.new(m.outputs[0], out.inputs[0])
    bl.define('puff', custom=soft)
    bl.define('mote', color=(1, .93, .82), rough=.6, emit=(1., .80, .55), estr=.55)
    bl.define('spark', color=(1, .7, .2), emit=(1., .55, .12), estr=22.)

    def streak(n, out):
        uv = n.add('ShaderNodeSeparateXYZ', {'Vector': n.add('ShaderNodeTexCoord').outputs['UV']})
        a = n.math('MULTIPLY', n.math('SINE', n.math('MULTIPLY', uv.outputs[0], pi)), n.math('SINE', n.math('MULTIPLY', uv.outputs[1], pi)))
        a = n.math('MULTIPLY', n.math('POWER', n.math('MAXIMUM', a, 0.), 1.5), n.math('MULTIPLY', n.add('ShaderNodeObjectInfo').outputs['Alpha'], .34))
        e = n.add('ShaderNodeEmission', {'Color': (1., .95, .88, 1), 'Strength': 1.1})
        tr = n.add('ShaderNodeBsdfTransparent')
        m = n.add('ShaderNodeMixShader')
        n.set(m.inputs[0], a)
        n.t.links.new(tr.outputs[0], m.inputs[1])
        n.t.links.new(e.outputs[0], m.inputs[2])
        n.t.links.new(m.outputs[0], out.inputs[0])
    bl.define('streak', custom=streak)


def beams(film):
    """Shafts of late sun from the left window: faint additive ribbons, wide shots only."""
    def mat(n, out):
        uv = n.add('ShaderNodeSeparateXYZ', {'Vector': n.add('ShaderNodeTexCoord').outputs['UV']})
        u, v = uv.outputs[0], uv.outputs[1]
        across = n.math('POWER', n.math('SINE', n.math('MULTIPLY', v, pi)), 1.4)
        along = n.math('MULTIPLY', n.math('SMOOTH_MIN', n.math('MULTIPLY', u, 7.), 1., .3), n.math('POWER', n.math('SUBTRACT', 1., u), 1.1))
        nz = n.noise(n.vscale(n.add('ShaderNodeTexCoord').outputs['Object'], (.10, .8, .8)), 1., 2.)
        a = n.math('MULTIPLY', n.math('MULTIPLY', n.math('MULTIPLY', across, along), n.math('MULTIPLY_ADD', nz, 1.2, .3)), n.add('ShaderNodeObjectInfo').outputs['Alpha'], clamp=True)
        e = n.add('ShaderNodeEmission', {'Color': (1., .74, .42, 1), 'Strength': 1.5})
        tr = n.add('ShaderNodeBsdfTransparent')
        m = n.add('ShaderNodeMixShader')
        n.set(m.inputs[0], a)
        n.t.links.new(tr.outputs[0], m.inputs[1])
        n.t.links.new(e.outputs[0], m.inputs[2])
        n.t.links.new(m.outputs[0], out.inputs[0])
    bl.define('beam', custom=mat)
    c = bl.coll('effects')
    d = -L.SUN_DIR
    r = np.random.default_rng(2)
    F = film.F
    show = np.isin([SHOTS[i].name[:2] for i in film.S], ['01', '18', '19', '26'])
    y0, y1, z0, z1 = L.WIN_LEFT
    for i in range(6):
        y = lerp(y0 + .8, y1 - .8, i / 5)
        z = r.uniform(8.5, 13.5)
        w = r.uniform(1.4, 2.4)
        a = A(L.X0 + .6, y, z)
        ln = 25.
        up = unit(np.cross(np.cross(d, A(0, 0, 1)), d))
        t = np.linspace(0, 1, 24)
        P = np.stack([a + np.outer(t * ln, d) - up * w * (.5 + .25 * t[:, None]), a + np.outer(t * ln, d) + up * w * (.5 + .25 * t[:, None])], 1)
        P = np.stack([lerp(P[:, 0], P[:, 1], k) for k in np.linspace(0, 1, 9)], 1)
        o = _quiet(bl.obj(grid(P, mat='beam', uv=(t, np.linspace(0, 1, 9))), f'beam_{i}', c))
        fl = .115 * r.uniform(.7, 1.2) * (1 + .15 * np.sin(F / 30. * .9 + i))
        bl.curve(o, 'color', 3, F, fl)
        on_during(o, F, show)


def card(mat):
    return grid(np.array([[(-.5, -.5, 0), (-.5, .5, 0)], [(.5, -.5, 0), (.5, .5, 0)]]), mat=mat, uv=(np.array([0., 1.]), np.array([0., 1.])))


def _quiet(o):
    """Effects never cast shadows or light the set."""
    o.visible_shadow = False
    o.visible_diffuse = False
    o.visible_glossy = False
    return o


def on_during(o, F, on):
    """Key render visibility."""
    bl.curve(o, 'hide_render', 0, F, np.where(on, 0., 1.), interp='CONSTANT')
    bl.curve(o, 'hide_viewport', 0, F, np.where(on, 0., 1.), interp='CONSTANT')


def motes(film):
    """Dust hanging in the sunbeams; three layers drift at different speeds and scatter in the gale."""
    c = bl.coll('effects')
    r = np.random.default_rng(8)
    t = film.F / 30.
    for k in range(3):
        ms = []
        for i in range(170):
            p = r.uniform((-12, -14, .6), (9, 9, 11))
            ms.append(ball(r.uniform(.008, .019), 6, 'mote').at(*p))
        o = _quiet(bl.obj(join(ms), f'motes_{k}', c))
        d = unit(r.normal(0, 1, 3)) * .22
        pos = np.stack([d[i] * t + .25 * np.sin(t * (.23 + .1 * k) + i * 2 + k) for i in range(3)], 1)
        gust = np.clip(film.T - FS(40.6), 0, 6) * (film.T > TC)
        pos[:, 1] -= np.where(film.F < 1386, gust * (3.5 + k), 0)
        bl.animate(o, film.F, pos)


class Puffs:
    """Pool of dust cards fired at (film second, position, size)."""

    def __init__(self, film):
        self.film, self.events = film, []

    def add(self, sec, p, size=.6, n=3, life=.9, drift=(0, 0, .5)):
        r = np.random.default_rng(int(sec * 997) % 100003)
        for i in range(n):
            self.events.append((sec + r.uniform(0, .05), np.asarray(p, float) + r.normal(0, .16, 3) * size * (1, 1, .4), size * r.uniform(.7, 1.3), life * r.uniform(.8, 1.25),
                                np.asarray(drift, float) + r.normal(0, .5, 3) * size * (1, 1, .3), r.uniform(0, tau)))

    def bake(self):
        film = self.film
        c = bl.coll('effects')
        me = None
        cams = film.cam_mats
        for j, (sec, p, size, life, v, a) in enumerate(self.events):
            f0, f1 = sec * 30, (sec + life) * 30
            i = np.nonzero((film.F >= f0 - 1) & (film.F <= f1 + 1))[0]
            if len(i) < 2:
                continue
            if me is None:
                o = bl.obj(card('puff'), f'puff_{j}', c)
                me = o.data
            else:
                o = bl.obj(me, f'puff_{j}', c)
            _quiet(o)
            o.show_transparent = True
            F = film.F[i]
            u = np.clip((F - f0) / (f1 - f0), 0, 1)
            pos = p + v * (1 - np.exp(-u * life * 2.6))[:, None] / 2.6
            R = np.array([cams[q][:3, :3] @ rot('z', a + .5 * w) for q, w in zip(i, u)])
            bl.animate(o, F, pos, R, size * (.35 + 1.5 * u ** .45))
            al = np.where((F < f0) | (F > f1), 0, .62 * ramp(u, 0, .08) * (1 - u) ** 1.5)
            bl.curve(o, 'color', 3, F, al)
            on_during(o, np.array([0, F[0], F[-1]]), np.array([False, True, False]))


def sparks(film, sec, p, v, n=46, seed=3, spread=5.):
    """Short-lived glowing grains thrown from a contact."""
    c = bl.coll('effects')
    r = np.random.default_rng(seed)
    me = None
    i = np.nonzero((film.F >= sec * 30 - 1) & (film.F <= sec * 30 + 26))[0]
    F, t = film.F[i], np.clip(film.F[i] / 30. - sec, 0, 9)
    for k in range(n):
        d = np.asarray(v, float) * r.uniform(.3, 1.1) + r.normal(0, 1, 3) * spread * (1, 1, .8) + A(0, 0, r.uniform(1, 6))
        life = r.uniform(.22, .75)
        pos = np.asarray(p, float) + d * t[:, None] - A(0, 0, 21.) * (t ** 2)[:, None]
        vel = d - A(0, 0, 42.) * t[:, None]
        if me is None:
            o = bl.obj(tube([(-.5, 0, 0), (0, 0, 0), (.5, 0, 0)], [.10, .16, .06], 6, 'spark'), f'spark_{seed}_{k}', c)
            me = o.data
        else:
            o = bl.obj(me, f'spark_{seed}_{k}', c)
        _quiet(o)
        R = []
        for q in vel:
            x = unit(q)
            y = unit(np.cross(A(0, 0, 1), x)) if abs(x[2]) < .99 else A(0, 1, 0)
            R.append(np.stack([x, y, np.cross(x, y)], 1))
        s = np.where((t > 0) & (t < life), 1 - t / life, 0) * r.uniform(.10, .19)
        bl.animate(o, F, pos, np.array(R), np.stack([s * 1.9, s * .5, s * .5], 1))
        on_during(o, np.array([0, F[0], F[-1]]), np.array([False, True, False]))


def wind_streaks(film, n=64):
    """Ribbons of air racing away from the mouth."""
    c = bl.coll('effects')
    r = np.random.default_rng(31)
    a, b = SHOTS[21].f0, SHOTS[23].f1
    i = np.nonzero((film.F >= a) & (film.F <= b))[0]
    F, T = film.F[i], film.T[i]
    t0 = FS(40.5)
    me = None
    M0 = [film.X.mouth(t) for t in T]
    for k in range(n):
        ph = r.random()
        th, az = abs(r.normal(0, .34)), r.uniform(0, tau)
        speed = r.uniform(.75, 1.25)
        per = r.uniform(.9, 1.3)
        pos, R, al, sc = [], [], [], []
        for (m, d), T_, q in zip(M0, T, i):
            u = ((T_ - t0) / per * speed + ph) % 1.
            d = unit(d * (1, 1, .3) + A(0, 0, -.12))
            s = unit(np.cross(d, A(0, 0, 1)))
            w = np.cross(s, d)
            x = unit(d * cos(th) + (s * cos(az) + w * sin(az)) * sin(th))
            dist = .5 + 15. * u
            p = m + x * dist + s * .25 * sin(u * 9 + k) + w * .22 * cos(u * 8 + k)
            view = unit(film.cam_mats[q][:3, 3] - p)
            y = unit(np.cross(view, x))
            pos.append(p)
            R.append(np.stack([x, y, np.cross(x, y)], 1))
            al.append(ramp(T_, t0, t0 + .3) * sin(pi * u) ** .8)
            sc.append((1.1 + 2.0 * u, .05 + .10 * u, 1))
        if me is None:
            o = bl.obj(card('streak'), f'streak_{k}', c)
            me = o.data
        else:
            o = bl.obj(me, f'streak_{k}', c)
        _quiet(o)
        bl.animate(o, F, np.array(pos), np.array(R), np.array(sc))
        bl.curve(o, 'color', 3, F, al)
        on_during(o, np.array([0, F[0], F[-1]]), np.array([False, True, False]))


def tears(film):
    """Water on the cheeks during the cry: a bead gathers under each lid, runs down and leaves a wet track.

    Both parts ride the same expression field as the skin, so they stay on the cheek while the face works.
    """
    from . import babyhead as H
    from .geo import ramp as rp
    F, sec = film.F, film.F / 30.
    c, n, e = bl.coll('baby'), 48, .012
    keys = [k for k in H.KEYS if not k.startswith('open')]

    def moved(q):
        """Offset of points on the resting face under each expression key."""
        w = H.jaw_field(q)
        return {k: H.deform(q, q, w, H.KEYS[k]) - q for k in keys}

    # the bead: a taller-than-wide dome, tapered towards the lid; X across, Y up the cheek, Z out of the skin
    a, r = np.linspace(0, tau, 40, endpoint=False)[:, None], np.linspace(0, 1, 14)[None]
    up = np.maximum(np.sin(a), 0)
    dome = grid(np.stack([.039 * r * np.cos(a) * (1 - .45 * up ** 1.3), .049 * r * np.sin(a) * (1 + .45 * up), .027 * (1 - r ** 2) ** .55 - .003 + 0 * a], -1), cu=True, mat='tear')
    for s, t0 in ((1, 46.50), (-1, 46.72)):
        side = 'L' if s > 0 else 'R'
        z = np.linspace(-.180, -.63, n)
        x = s * (.495 + .075 * np.sin(np.linspace(0, pi * .85, n)))
        p, px, pz = H.surface_point(x, z), H.surface_point(x + e, z), H.surface_point(x, z + e)
        on = (sec > t0 - .3) & (sec < 1440 / 30.)
        k = np.clip((sec - t0) / 1.50, 0, 1) ** 1.35 * (n - 1)
        dp, dx, dz = moved(p), moved(px), moved(pz)
        pos, R = np.zeros((len(F), 3)), np.tile(np.eye(3), (len(F), 1, 1))
        for f in np.nonzero(on)[0]:
            q, qx, qz = (b + sum(film.face[m][f] * d[m] for m in keys if m in film.face) for b, d in ((p, dp), (px, dx), (pz, dz)))
            i, w = min(int(k[f]), n - 2), k[f] - min(int(k[f]), n - 2)
            at = lambda y: y[i] * (1 - w) + y[i + 1] * w
            o, ax, az = at(q), unit(at(qx) - at(q)), at(qz) - at(q)
            nz = unit(np.cross(ax, az)) * 1.
            nz = nz if nz[1] < 0 else -nz                # out of the face
            ay = unit(az - nz * (az @ nz))
            pos[f], R[f] = o, np.stack([np.cross(ay, nz), ay, nz], 1)
        o = _quiet(bl.obj(dome, f'tear_{side}', c, parent=film.baby.head))
        bl.animate(o, F, pos, R, rp(sec, t0 - .3, t0 + .12) * (1 + .12 * np.sin(sec * 19.)) + 1e-4)
        on_during(o, F, on)
        # the wet track it leaves behind, revealed by the bead's own progress
        ac = np.linspace(-1, 1, 7)[None, :, None]
        out = unit(np.cross(px - p, pz - p))
        out = np.where(out[:, 1:2] < 0, out, -out)[:, None]
        rib = p[:, None] + unit(px - p)[:, None] * ac * .0165 + out * (.0050 * (1 - ac ** 2) - .0008)
        t = grid(rib, mat='tear_track')
        o = _quiet(bl.obj(t, f'tear_track_{side}', c, parent=film.baby.head))
        d = moved(t.v)
        bl.shape_keys(o, t.v, {m: t.v + d[m] for m in keys if np.abs(d[m]).max() > 1e-5})
        for m in o.data.shape_keys.key_blocks.keys()[1:]:
            if m in film.face:
                bl.animate_key(o, m, F, film.face[m])
        o['grow'] = 0.
        bl.curve(o, '["grow"]', 0, F, k / (n - 1))
        on_during(o, F, on)
