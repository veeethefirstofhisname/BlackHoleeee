"""Places the circuit and toy cast on the set and registers every piece that can move."""
from math import cos, pi, sin, tau

import numpy as np

from . import bedding, bl, layout as L, toys, track
from .geo import (A, M, extrude, frame_z, grid, join, lathe, lerp, mtx, ramp, rbox, rot, rrect, star, torus, tube, unit)


class Prop:
    """A movable rigid piece: Blender object, rest matrix, collision box and mass."""
    __slots__ = ('name', 'obj', 'X', 'half', 'off', 'mass', 'kind', 's', 'info')

    def __init__(self, name, obj, X, lo, hi, mass, kind, s=None, **info):
        self.name, self.obj, self.X = name, obj, np.asarray(X, float)
        self.half = np.maximum((np.asarray(hi) - np.asarray(lo)) / 2, .03)
        self.off = (np.asarray(hi) + np.asarray(lo)) / 2
        self.mass, self.kind, self.s, self.info = mass, kind, s, info


class Stage:
    def __init__(self, hf):
        self.hf = hf
        self.path = track.Path(hf)
        track.configure(self.path)
        self.segs = track.pieces(self.path)
        self.report = track.validate(self.path, self.segs)
        self.props = {}
        self.c = bl.coll('circuit')
        self.cb = bl.coll('blocks')
        self.ct = bl.coll('toys')
        toys.define_materials()
        toys.define_cloth()
        toys.define_awning()
        bl.define('peg_hair', color=bl.srgb('#5a3420'), rough=.55, coat=.2)
        self._low = None

    # -- registration

    def add(self, name, m, X, mass, kind, c=None, sharp=35, s=None, scale=None, **info):
        """Create an object from a mesh (or shared Blender mesh) at rest matrix X."""
        if isinstance(m, M):
            lo, hi = m.bounds()
            if kind == 'track':          # collide with the running surface, not the rail tops
                hi = hi * (1, 1, 0)
            o = bl.obj(m, name, c or self.c, sharp=sharp, mtx=X)
        else:
            co = np.empty(len(m.vertices) * 3, np.float32)
            m.vertices.foreach_get('co', co)
            co = co.reshape(-1, 3)
            lo, hi = co.min(0), co.max(0)
            o = bl.obj(m, name, c or self.c, mtx=X)
        if scale is not None:
            o.scale = scale
            lo, hi = lo * scale, hi * scale
        p = Prop(name, o, X, lo, hi, mass, kind, s, **info)
        self.props[name] = p
        return p

    # -- ground queries

    def ground(self, x, y):
        a, b, c, d, t = L.DRESSER
        if a - .2 <= x <= b + .2 and c - .2 <= y <= d + .2:
            return t
        a, b, c, d, t = L.STAND
        if a - .2 <= x <= b + .2 and c - .2 <= y <= d + .2:
            return t
        if abs(x) <= L.BED_X + .15 and L.BED_Y0 - .1 <= y <= L.BED_Y1 + .1:
            return float(self.hf(x, y))
        return L.FLOOR

    def free(self, x, y, z, r, s):
        """True when a vertical support of radius r at (x, y) up to z misses every other piece of track."""
        P = self.path
        far = (np.abs(P.s - s) > 1.6) & ~P.air
        q = far & (P.P[:, 2] < z + .35)
        if not q.any():
            return True
        d = np.stack([x - P.P[q, 0], y - P.P[q, 1]], 1)
        lat = np.abs(d[:, 0] * P.S[q, 0] + d[:, 1] * P.S[q, 1])
        lon = np.abs(d[:, 0] * P.T[q, 0] + d[:, 1] * P.T[q, 1])
        return not ((lat < track.HW + .05 + r) & (lon < .12 + r)).any()

    # -- supports

    def tower(self, s, u, k, group):
        """One support under the track at arc length s and lateral offset u."""
        p, t, l, n = (a[0] for a in self.path.at([s]))
        top = p + l * u - n * .19
        for r, style in ((.38, 'stack'), (.15, 'post')):
            if self.free(top[0], top[1], top[2], r, s):
                break
        else:
            return False
        z0 = self.ground(top[0], top[1])
        h = top[2] - z0
        if h < .16:
            return True
        yaw = np.arctan2(t[1], t[0])
        rg = np.random.default_rng(k * 7 + 3)
        cr = np.eye(4)
        cr[:3, :3] = np.stack([t, l, n], 1)
        cr[:3, 3] = top - n * .10
        w = .62 if style == 'stack' else .34
        self.add(f'cradle_{k}', join([rbox(w, w + .10, .10, .035, 3, 'b_wood').at(0, 0, .05)]), cr, .10, 'block', self.cb, group=group, s=s)
        h -= .10
        if style == 'post' or h > 7.:
            col = ('t_blue', 'b_yellow', 'b_red')[k % 3]
            r = .10 if h < 6 else .15
            m = join([lathe([(r * 2.6, 0), (r * 2.8, .03), (r * 2.6, .09), (r * 1.25, .13), (r, .18), (r, h - .10), (r * 1.4, h - .06), (r * 1.4, h)], 24, col)]
                     + [torus(r * 1.12, r * .30, 24, 8, 'b_white').at(0, 0, z) for z in np.arange(.55, h - .2, .70)])
            self.add(f'post_{k}', m, mtx(rot('z', yaw), (top[0], top[1], z0)), .14 + .05 * h, 'block', self.cb, group=group, s=s)
            return True
        kinds, left = toys.stack_plan(h + .20, k)
        if not kinds:
            kinds = ['half']
        tot = sum(toys.HEIGHT[q] for q in kinds)
        sz = h / tot
        z = z0
        sc = .80
        for i, q in enumerate(kinds):
            col = toys.PAL[int(rg.integers(0, len(toys.PAL)))]
            me = toys.block_mesh(q, col)
            a = yaw + (pi / 2 if q in ('long', 'arch') else 0) + rg.uniform(-.07, .07)
            X = mtx(rot('z', a), (top[0] + rg.uniform(-.02, .02), top[1] + rg.uniform(-.02, .02), z))
            hh = toys.HEIGHT[q] * sz
            self.add(f'block_{k}_{i}', me, X, .16 if q != 'long' else .26, 'block', self.cb, scale=(sc, sc, sz), group=group, s=s, level=i)
            z += hh
        return True

    def supports(self):
        k = 0
        for g in self.segs:
            t = g['tag']
            if t in ('loop', 'helix', 'belly', 'turn7'):
                continue
            if t == 'head' and (g['i'] % 2 == 0):
                continue
            s = g['s0'] + .02 if t not in ('ramp', 'landing') else g['s0'] + (.30 if t == 'ramp' else .22)
            bank = float(self.path.scalar(self.path.bank, s))
            us = (0.,) if bank < .16 else (.46, -.46)
            for u in us:
                for ds in (0, .25, -.25, .5, -.5, .8, -.8):
                    if self.path.length > s + ds > 0 and self.tower(s + ds, u, k, t):
                        break
                k += 1
        for s in (self.path.rng('ramp')[1] - .16, self.path.rng('finish')[1] - .15):
            self.tower(s, 0., k, 'ramp')
            k += 1

    # -- assembly

    def build(self):
        P = self.path
        for g in self.segs:
            m, X = track.section_mesh(P, g['s0'], g['s1'], g['style'], joint=g['tag'] != 'ramp')
            mk = track.markings(P, g['s0'], g['s1'])
            if mk is not None:
                m = join([m, mk.xf(np.linalg.inv(X))])
            if g['tag'] == 'helix':
                m = join([m, self._helix_arm(g).xf(np.linalg.inv(X))])
            g['prop'] = self.add(f"track_{g['i']:02d}", m, X, .30, 'track', s=(g['s0'] + g['s1']) / 2, tag=g['tag'], seg=g['i'])
        self.supports()
        self._loop_stand()
        self._helix_column()
        self._gantries()
        self._stands()
        self._finish_area()
        self._cast()
        return self

    def _helix_arm(self, g):
        p, t, l, n = (a[0] for a in self.path.at([g['s0'] + .10]))
        c = A(5.4, 7.1, p[2] - .27)
        q = p - n * .16
        d = q - c
        return join([tube([c + unit(d) * .34, q - unit(d) * .1 - A(0, 0, .06)], .055, 10, 't_yellow'), torus(.40, .07, 32, 10, 't_yellow').at(*c)])

    def _helix_column(self):
        z = 0.
        cols = ['b_blue', 'b_white', 'b_red', 'b_white', 'b_blue', 'b_white']
        for i in range(6):
            m = lathe([(.33, 0), (.34, .02), (.34, .93), (.33, .95), (0, .95)], 36, cols[i])
            self.add(f'helixcol_{i}', m, mtx(None, (5.4, 7.1, z)), .30, 'block', self.cb, group='helix', level=i)
            z += .952
        cap = join([lathe([(.42, 0), (.46, .05), (.40, .16), (.20, .24), (.07, .30), (.07, .55), (0, .55)], 32, 'b_yellow'), extrude(star(5, .46, .21, 1), .16, .06, 3, 'b_yellow').at(0, 0, -.08).rx(pi / 2).at(0, 0, .92)])
        self.add('helixcap', cap, mtx(rot('z', -.4), (5.4, 7.1, z)), .16, 'block', self.cb, group='helix', level=6)

    def _loop_stand(self):
        a, b = self.path.rng('loop')
        base = rbox(3.1, 2.5, .12, .05, 3, 't_blue').at(0, 0, .06)
        x = [base]
        X = mtx(None, (.55, -9.28, 0))
        for f in (.25, .75):
            p, t, l, n = (q[0] for q in self.path.at([lerp(a, b, f)]))
            o = p - n * .17
            sx = np.sign(-n[0])
            for k in (-.45, .45):
                w = o + l * k
                foot = A(w[0] + sx * .85, w[1], .02)
                pts = np.array([foot, foot + (0, 0, .5), w + A(sx * .40, 0, -.25), w])
                from .geo import catmull
                x.append(tube(catmull(pts, 8) - X[:3, 3], .075, 12, 'b_yellow'))
                x.append(lathe([(.20, 0), (.22, .03), (.18, .08), (.09, .12)], 20, 'b_yellow').at(*(foot - X[:3, 3])))
            x.append(tube([o + l * -.62 - X[:3, 3], o + l * .62 - X[:3, 3]], .085, 12, 'b_red'))
        self.add('loop_stand', join(x), X, .6, 'frame', group='loop')

    def _gantries(self):
        P = self.path
        for name, s, a, b in (('arch_start', track.S_START + .10, 'b_red', 'b_yellow'), ('arch_finish', track.S_FINISH + .20, 'b_blue', 'b_orange')):
            X = track.frame_at(P, s)
            X[2, 3] = 0
            posts, (beam, at) = toys.arch(2.36, 2.45, a, b)
            for i, (m, q) in enumerate(posts):
                self.add(f'{name}_post{i}', m, X @ mtx(None, q), .30, 'frame', group=name)
            self.add(f'{name}_beam', beam, X @ mtx(None, at), .34, 'frame', group=name)

    def _stands(self):
        P = self.path
        for name, w, at, yaw in (('stand_main', 3.2, (-.95, -4.80, 0.), 0.), ('stand_dresser', 3.7, (-7.95, 2.5, L.DRESSER[4]), pi / 2)):
            m, seats = toys.grandstand(w)
            X = mtx(rot('z', yaw), at)
            self.add(name, m, X, 1.2, 'frame', group=name)
            aw = toys.awning(w + .25, 1.20)
            self.add(name + '_awning', aw, X @ mtx(None, (0, 1.56, 1.92)), .06, 'cloth', group=name)
            r = np.random.default_rng(len(seats))
            for i, q in enumerate(seats):
                st = int(r.integers(0, 40))
                if r.random() < .07:
                    continue
                sc = r.uniform(.92, 1.10)
                me = self._peg(st)
                Y = X @ mtx(rot('z', r.uniform(-.25, .25)), q)
                p = self.add(f'peg_{name}_{i}', me, Y, .05, 'peg', self.ct, scale=(sc,) * 3, group=name, phase=r.uniform(0, tau), rate=r.uniform(2.2, 3.6), style=st)
                p.info['shock'] = bl.obj(self._peg(st, True), f'shock_{name}_{i}', self.ct, parent=p.obj)

    def _peg(self, st, shock=False):
        import bpy
        n = f'peg_mesh_{st}{"_o" if shock else ""}'
        me = bpy.data.meshes.get(n)
        if me is None:
            me = bl.mesh(toys.peg(st, shock), n)
            me.shade_smooth()
        return me

    def _finish_area(self):
        # crash cushion, podium and trophy past the line
        cu = join([rbox(.34, 1.62, .62, .14, 5, 'b_red' if i % 2 else 'b_white').scale(1, .2, 1).at(0, (i - 2) * .325, .31) for i in range(5)])
        self.add('cushion', cu, mtx(None, (3.62, -5.8, .30)), .12, 'block', group='finish')
        self.add('cushion_base', rbox(.62, 1.9, .30, .07, 3, 'b_blue').at(0, 0, .15), mtx(None, (3.62, -5.8, 0)), .3, 'block', group='finish')
        self.add('podium', join([rbox(.86, .86, .95, .07, 4, 'b_purple').at(0, 0, .475), rbox(1.0, 1.0, .10, .04, 3, 'b_yellow').at(0, 0, .98)]), mtx(rot('z', .1), (4.22, -5.25, 0)), .5, 'block', group='finish')
        self.add('trophy', toys.trophy(), mtx(rot('z', .5), (4.22, -5.25, 1.03)), .25, 'trophy', group='finish')
        # tower that the crash topples on to the piano
        z = 0
        for i, (q, c) in enumerate((('cube', 'b_blue'), ('cyl', 'b_yellow'), ('cube', 'b_red'), ('spool', 'b_green'), ('cube', 'b_orange'))):
            me = toys.block_mesh(q, c)
            self.add(f'tower_{i}', me, mtx(rot('z', .06 * (-1) ** i), (-.12, -7.10, z)), .18, 'block', self.cb, scale=(.78, .78, .78), group='tower', level=i)
            z += .95 * .78
        self.add('tower_top', toys.block_mesh('tri', 'b_purple'), mtx(None, (-.12, -7.10, z)), .14, 'block', self.cb, scale=(.78, .78, .78), group='tower', level=5)
        # piano
        body, keys, btn, bat, bulbs = toys.music_toy()
        X = mtx(rot('z', .10), (2.50, -7.50, 0))
        self.add('piano', body, X, 1.6, 'frame', group='piano')
        self.keys = [self.add(f'piano_key_{i}', m, X @ mtx(None, p), .03, 'part', group='piano') for i, (m, p) in enumerate(keys)]
        self.button = self.add('piano_button', btn, X @ mtx(None, bat), .03, 'part', group='piano')
        self.bulbs = []
        for i, p in enumerate(bulbs):
            m = bl.M() if False else toys.ball(.075, 16, f'bulb_{i}', sz=(1, .7, 1))
            bl.define(f'bulb_{i}', color=[(1, .25, .1), (1, .75, .1), (.3, 1, .3), (.2, .7, 1), (1, .3, .8), (1, .75, .1), (1, .25, .1)][i], rough=.15, coat=1.,
                      emit=[(1, .15, .05), (1, .6, .05), (.1, 1, .1), (.1, .5, 1), (1, .1, .6), (1, .6, .05), (1, .15, .05)][i], estr=.15)
            self.bulbs.append(self.add(f'piano_bulb_{i}', m, X @ mtx(None, p), .01, 'part', group='piano'))

    def _cast(self):
        c = self.ct
        dz = L.DRESSER[4]

        def put(name, m, x, y, yaw, mass, kind='toy', z=None, s=1.):
            m = m.scale(s) if s != 1. else m
            return self.add(name, m, mtx(rot('z', yaw), (x, y, self.ground(x, y) if z is None else z)), mass, kind, c, group='cast', sharp=50)
        # robot referee on his box beside the start line
        self.add('robot_box', toys.block_mesh('half', 'b_yellow'), mtx(rot('z', .2), (-4.42, 1.45, .10)), .4, 'block', self.cb, scale=(.95, .95, .95), group='robot')
        parts = toys.robot()
        self.robot = {}
        rx = mtx(rot('z', .35), (-4.42, 1.45, .10 + .475 * .95 + .02))
        self.robot_root = bl.empty('robot', c)
        bl.set_mtx(self.robot_root, rx)
        self.robot_X = rx
        for n, (m, piv) in parts.items():
            self.robot[n] = bl.obj(m, 'robot_' + n, c, sharp=40, parent=self.robot_root, loc=piv)
        # the flag rides in his right claw
        fl = bl.empty('robot_flagpole', c, self.robot['armR'], (0, 0, -.62))
        fl.rotation_euler = (pi, 0, 0)                 # the staff continues out of the claw
        pole = join([tube([(0, 0, -.18), (0, 0, 1.15)], .020, 10, 'b_wood'), toys.ball(.036, 14, 'gold').at(0, 0, 1.16)])
        bl.obj(pole, 'robot_pole', c, parent=fl)
        cloth = toys.flag_cloth(.98, .64)
        self.flag = bl.obj(cloth, 'robot_flag', c, parent=fl, loc=(.02, 0, .50))
        bl.shape_keys(self.flag, cloth.v, toys.flag_waves(.98, .64))
        self.flagpole = fl
        put('teddy', toys.teddy(), 5.55, -.35, -1.05, .5)
        put('bunny', toys.bunny(), 4.05, -.55, -.75, .35)
        put('duck', toys.duck(), 3.35, .05, -.7, .12, s=.9)
        put('dino', toys.dino(), -6.35, -10.7, -2.6, .25)
        put('soldier_0', toys.soldier(), -6.75, -7.2, 1.2, .12)
        put('soldier_1', toys.soldier(), -6.35, -8.5, 1.0, .12)
        put('digger', toys.digger(), 6.45, -11.75, 2.5, .7)
        put('dumper', toys.dumper(), -8.75, -2.0 + .9, 1.45, .6) if False else None
        put('dumper', toys.dumper(), 4.0, -11.75, .12, .6)
        put('ring_stack', toys.ring_stack(), -12.3, .9, 0, .3)
        put('beach_ball', toys.ball_toy(1.15).at(0, 0, 1.15), 11.2, -13.6, .4, .1, z=L.FLOOR)
        r = np.random.default_rng(21)
        spots = [(-3.4, -11.2, 'cube'), (-4.6, -11.5, 'cyl'), (-2.2, -11.6, 'arch'), (6.85, -2.7, 'cube'), (6.7, .9, 'spool'), (5.2, -12.0, 'brick'), (-6.75, -5.9, 'brick'),
                 (.2, -11.7, 'cube'), (1.3, -11.75, 'tri'), (-12.4, -2.6, 'cube'), (-12.5, 4.6, 'brick'), (-12.0, 6.4, 'cyl'), (3.7, 1.0 - 3.0, 'cube'), (-1.4, -11.4, 'half')]
        for i, (x, y, k) in enumerate(spots):
            me = toys.block_mesh(k, toys.PAL[i % 6])
            self.add(f'loose_{i}', me, mtx(rot('z', r.uniform(-1.5, 1.5)), (x, y, self.ground(x, y))), .16, 'block', self.cb, scale=(.85,) * 3, group='loose')
        fl = [(-9.5, -15.2, 'cube'), (-7.7, -16.4, 'brick'), (3.0, -17.4, 'arch'), (5.2, -16.2, 'cube'), (6.2, -17.6, 'cyl'), (12.5, -9.4, 'cube'), (11.7, -8.0, 'tri')]
        for i, (x, y, k) in enumerate(fl):
            bl.obj(toys.block_mesh(k, toys.PAL[(i * 2 + 1) % 6]), f'floor_block_{i}', self.cb, mtx=mtx(rot('z', i * 1.3), (x, y, L.FLOOR + .07)) @ np.diag([1.5, 1.5, 1.5, 1]))
        # bunting
        self.flags = []
        lines = [((-4.57, 2.65, 3.02), (-2.9, 9.75, 5.0), 13, .75), ((-6.93, 2.65, 3.02), (-7.7, 10.4, 5.55), 11, .7), ((1.25, -4.62, 3.02), (3.05, -3.95, 2.0), 4, .15),
                 ((-9.75, .6, 2.85), (-9.75, 4.5, 2.85), 7, .3)]
        for i, (a, b, n, sag) in enumerate(lines):
            line, fl = toys.pennants(n, a, b, sag, seed=i)
            self.add(f'string_{i}', line, np.eye(4), .02, 'string', c, group=f'bunting_{i}')
            for j, (m, at, yaw) in enumerate(fl):
                self.flags.append(self.add(f'flag_{i}_{j}', m, mtx(rot('z', yaw), at), .012, 'flag', c, group=f'bunting_{i}'))
