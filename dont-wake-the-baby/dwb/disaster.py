"""Everything after the collision: what fails, when, and how the cars live through it.

The solver in physics.py does the falling and bouncing. This module is the director of that chaos:
it schedules failures against the yellow car's escape, lets the baby's fists and knees release the
pieces they touch, shapes the yawn into an expanding cone of wind, and authors the hero car's path.
"""
from math import cos, exp, pi, sin, tau

import numpy as np

from . import babybody as B
from . import bedding, cache, cars, layout as L, performance as P, physics, track
from .geo import A, lerp, mtx, ramp, rot, rot_axis, smooth01, unit
from .timeline import TC, film_to_story as FS

END = 52.0                          # film second at which the world is at rest
HZ = 120.
G = physics.GRAV

# film seconds
CRASH = 19.9
TOPPLE = 21.02                      # tower lets go
FLEE = 30.25                        # yellow restarts
LAUNCH = 35.12                      # yellow leaves the crest of the kicking blanket
LAND = 35.98
GUST = 40.95                        # the yawn turns into wind
LIFT = 42.35                        # yellow is picked up


def m2q(R):
    from .bl import mat_to_quat
    return mat_to_quat(np.asarray(R)[None])[0]


def q2m(q):
    m = np.zeros((3, 3))
    physics.q2m(np.asarray(q, float), m)
    return m


class Yellow:
    """The hero's authored escape: spline driving, gap hops, one great leap and a long slide."""

    def __init__(self, path, race, lift):
        self.P, self.lift = path, lift
        a = race.state('yellow', TC)
        self.s0 = a['s']
        S = path.s
        # distance schedule in film seconds
        k = np.array([(TC_F(0), self.s0), (30.0, self.s0), (FLEE, self.s0 - .10), (30.55, self.s0 + .35), (31.2, 77.6), (32.0, 84.4), (33.1, 94.4), (34.1, 103.4), (LAUNCH, 112.3)], float)
        from scipy.interpolate import PchipInterpolator
        self.sf = PchipInterpolator(k[:, 0], k[:, 1])
        self.s1 = 118.4
        self.stop = 125.05
        self.gaps = []              # (s_start, s_end, height)

    def state(self, t):
        """State at film second t."""
        if t < LAUNCH:
            return self._drive(t)
        if t < LAND:
            return self._leap(t)
        return self._slide(t)

    def _frame(self, s, lat, T, yaw=0., hop=0.):
        p, t, l, n = (a[0] for a in self.P.at([s]))
        dz = float(self.lift(np.array([s]), np.array([T]))[0])
        p = p + l * lat + n * hop + A(0, 0, dz)
        c, q = cos(yaw), sin(yaw)
        return p, np.stack([t * c + l * q, l * c - t * q, n], 1)

    def _drive(self, t):
        T = FS(t)
        s = float(self.sf(t))
        v = float(self.sf(t + .01) - self.sf(t - .01)) / .02
        hop, pitch = 0., 0.
        for a, b, h in self.gaps:
            if a < s < b:
                u = (s - a) / (b - a)
                hop += h * 4 * u * (1 - u)
                pitch += .30 * (u - .45)
        panic = ramp(t, FLEE - .1, FLEE + .3)
        weave = .16 * sin(t * 5.1) * ramp(t, 31., 31.6)
        yaw = .07 * cos(t * 5.1) * ramp(t, 31., 31.6)
        p, R = self._frame(s, lerp(.10, .02, panic) + weave, T, yaw, hop)
        air = 1. if hop > .02 else 0.
        k = self.P.scalar(self.P.curv, s)
        jolt = .010 * sin(t * 61) * min(v / 8, 1) * (1 - air) + .004 * sin(t * 170) * panic
        return dict(p=p, R=R, s=s, lat=weave, v=v, bz=jolt - .010 * air, roll=float(np.clip(k * v * v / 98., -1.5, 1.5)) * .06, pitch=pitch - .10 * exp(-((t - 30.5) / .14) ** 2),
                    steer=float(np.clip(np.arctan(.68 * k) * 1.5 + yaw, -.5, .5)), dist=s, droop=.03 * air, air=air)

    def _leap(self, t):
        a, b = self._drive(LAUNCH - 1e-4), self._slide(LAND)
        D = LAND - LAUNCH
        u = (t - LAUNCH) / D
        tau_ = t - LAUNCH
        v0 = (b['p'] - a['p']) / D + A(0, 0, .5 * G * D)
        p = a['p'] + v0 * tau_ - A(0, 0, .5 * G * tau_ ** 2)
        # half a barrel roll each way of a slow flat spin, unwound just before touchdown
        w = smooth01(u)
        qa, qb = m2q(a['R']), m2q(b['R'])
        if qa @ qb < 0:
            qb = -qb
        q = unit(qa * (1 - w) + qb * w)
        R = q2m(q) @ rot('x', tau * smooth01(u * 1.04)) @ rot('y', -.55 * sin(pi * u) * (1 - u) + .25 * sin(pi * u) * u)
        return dict(a, p=p, R=R, s=lerp(a['s'], self.s1, u), v=9., bz=-.012, roll=0., pitch=0., steer=.35 * sin(t * 9), dist=a['dist'] + 8 * tau_, droop=.03, air=1.)

    def _slide(self, t):
        T = FS(t)
        u = np.clip((t - LAND) / 1.95, 0, 1)
        s = lerp(self.s1, self.stop, 1 - (1 - u) ** 2.1)
        v = max((self.stop - self.s1) * 2.1 * (1 - u) ** 1.1 / 1.95, 0.)
        yaw = .62 * exp(-u * 1.6) * sin(u * 9.5 + .35) + .50 * smooth01(u)
        bump = .16 * abs(sin((t - LAND) * 13.)) * exp(-(t - LAND) * 6.5)
        p, R = self._frame(s, .18 * sin(u * 7) * (1 - u) + .06 * u, T, yaw, bump)
        rock = .10 * exp(-max(t - LAND - 1.55, 0) * 5) * sin(max(t - LAND - 1.55, 0) * 22) if t > LAND + 1.55 else .05 * (1 - u) * sin(t * 24)
        return dict(p=p, R=R, s=s, lat=0., v=v, bz=-.02 * exp(-(t - LAND) * 7) * cos((t - LAND) * 30), roll=rock, pitch=.03 * (1 - u), steer=-yaw * .8 * (1 - .4 * u), dist=self.sf(LAUNCH) + 8. + (s - self.s1) * .35, droop=0., air=0.)


def TC_F(x):
    return CRASH + x


def orbit_pose(t):
    """Yellow in the slow-motion shot; t is story seconds since the shot began."""
    p = A(-.35, -4.35, 4.55) + A(.25, -1.55, .62) * t - A(0, 0, .35) * t * t
    R = rot('z', -1.05 - .55 * t) @ rot('y', -.42 - 1.0 * t) @ rot('x', .45 + 2.2 * t)
    return p, R


def finale(t):
    """Battered yellow car creeping over the line: film second t from the start of the shot."""
    keys = [(0, -3.15), (.35, -2.75), (.9, -1.85), (1.25, -1.45), (1.55, -1.38), (1.85, -1.10), (2.5, .10), (3.05, 1.12), (3.45, 1.70), (3.75, 1.86), (4.0, 1.84), (30, 1.84)]
    from scipy.interpolate import PchipInterpolator
    k = np.array(keys)
    f = PchipInterpolator(k[:, 0], k[:, 1])
    return float(f(t)), float((f(t + .01) - f(max(t - .01, 0))) / .02)


class Sim:
    def __init__(self, st, race, X, quilt_rest):
        self.st, self.race, self.X = st, race, X
        self.yellow = Yellow(st.path, race, self.lift)
        self.names = list(st.props) + ['robot', 'car_red', 'car_blue', 'car_green']
        self.track = {}
        self._schedule()
        self._solve(quilt_rest)

    def lift(self, s, T):
        """Vertical motion of the track on the quilt: breathing plus the kick."""
        base = self.race.lift(s, T)
        x = np.interp(s, self.st.path.s, self.st.path.P[:, 0])
        k = P.BODY['kickL'](T) * np.exp(-((x - .75) / 1.5) ** 2) + P.BODY['kickR'](T) * np.exp(-((x + .75) / 1.5) ** 2)
        on = (np.asarray(s) > 104.) & (np.asarray(s) < 118.)
        return base + .75 * k * on

    # -- the plan

    def _schedule(self):
        """Release times (story seconds) and launch velocities per body."""
        st, Y = self.st, self.yellow
        n = len(self.names)
        self.idx = {k: i for i, k in enumerate(self.names)}
        self.trel = np.full(n, 1e9)
        self.vrel, self.orel = np.zeros((n, 3)), np.zeros((n, 3))
        self.pin = np.zeros(n)
        self.tough = np.full(n, 30.)
        r = np.random.default_rng(11)
        TK = dict(peg=14., flag=5., string=8., cloth=9., block=34., track=30., frame=52., toy=36., trophy=40., part=1e9)

        def rel(name, sec, v=(0, 0, 0), w=(0, 0, 0)):
            i = self.idx[name]
            self.trel[i] = FS(sec)
            self.vrel[i], self.orel[i] = v, w

        def when(s):        # film second at which yellow passes arc length s
            t = np.linspace(FLEE, LAUNCH, 400)
            return float(np.interp(s, Y.sf(t), t))
        for k, p in st.props.items():
            i = self.idx[k]
            self.tough[i] = TK.get(p.kind, 34.)
            if p.kind in ('part', 'string'):
                self.pin[i] = 3
            if p.info.get('group') in ('helix', 'loop', 'finish', 'piano', 'arch_finish') or p.kind == 'track':
                self.pin[i] = 1          # only the plan, a limb or the wind may move these
            if k == 'piano':
                self.pin[i], self.tough[i] = 2, 1e9
        # the finish straight must survive for the ending
        for g in st.segs:
            if g['tag'] == 'finish':
                self.pin[self.idx[g['prop'].name]] = 2
        self.pin[self.idx['cushion_base']] = 2
        # --- the crash
        rel('car_red', CRASH + .02, (7.5, -9.5, 3.4), (3.5, 2.0, -5.))
        rel('car_blue', CRASH + .02, (10.5, .6, .8), (0, 0, 6.8))
        # --- the baby sits up: green slides off the blanket
        rel('car_green', 28.05, (1.6, -4.4, 1.6), (1.4, .8, 1.4))
        # --- the stretch: fists do the damage (see movers); bunting drags the start gantry over
        rel('arch_start_beam', 30.62, (.8, 3.4, 1.8), (-1.2, .4, .5))
        rel('arch_start_post0', 30.70, (1.0, 2.0, .2), (-1.6, .7, 0))
        rel('arch_start_post1', 30.78, (-1.4, 1.6, .2), (-1.4, -.6, 0))
        # --- collapse chases the yellow car from behind
        for g in st.segs:
            k, t = g['prop'].name, g['tag']
            if t == 'climb':
                rel(k, 30.75 + .16 * (g['s0'] - 57.) / 1.75, r.uniform(-1, 1, 3) * (1.2, 1.0, .5), r.uniform(-1.6, 1.6, 3))
            elif t in ('turn5', 'head', 'helix', 'side', 'turn6'):
                d = .20 if t != 'helix' else .34
                if g['s1'] > Y.s0 + .4:
                    tt = when(g['s1']) + d + r.uniform(0, .10)
                else:
                    tt = 31.0 + .10 * (g['s0'] - 66.) / 1.7
                out = A(0, .9, .3) if t in ('turn5', 'head') else unit(g['prop'].X[:3, 3] * (1, 1, 0) - A(5.4, 7.1, 0)) * 3.6 + A(.8, 0, .6) if t == 'helix' else A(2.2, .2, .2)
                rel(k, tt, out + r.uniform(-.7, .7, 3), r.uniform(-1.9, 1.9, 3))
            elif t in ('belly', 'turn7'):
                x = g['prop'].X[0, 3]
                rel(k, 35.02 + .05 * abs(x) + (.10 if x < 0 else .0), A(x * 1.7, -3.6, 7.2) + r.uniform(-.8, .8, 3), r.uniform(-4, 4, 3))
        # two sections drop out ahead of him: the gaps he has to jump
        for want, lead, h in (((90.6, 92.6), 1.9, .46), ((101.2, 102.4), .75, .50)):
            gs = [g for g in st.segs if g['s0'] < want[1] - .3 and g['s1'] > want[0] + .3]
            for g in gs:
                t = when(g['s0']) - lead
                if want[0] < 95:
                    t = 30.36
                rel(g['prop'].name, t, (.9, .4, -.6), r.uniform(-1.5, 1.5, 3))
            if gs:
                Y.gaps.append((min(g['s0'] for g in gs) - .18, max(g['s1'] for g in gs) + .30, h))
        # supports let go with the sections they hold
        segt = {g['prop'].name: self.trel[self.idx[g['prop'].name]] for g in st.segs}
        for k, p in st.props.items():
            if p.kind == 'block' and p.info.get('group') in ('climb', 'turn5', 'head', 'side', 'turn6') and p.s is not None:
                near = min((g for g in st.segs if g['tag'] != 'finish'), key=lambda g: abs((g['s0'] + g['s1']) / 2 - p.s))
                t = segt[near['prop'].name]
                lv = p.info.get('level', 5)
                i = self.idx[k]
                self.trel[i] = t + .03 * (5 - lv) - .06
                d = A(0, 1., 0) if p.info['group'] in ('head', 'turn5') else A(1., 0, 0) if p.info['group'] in ('side', 'turn6') else A(-1., .2, 0)
                self.vrel[i] = d * (.5 + .55 * lv) + r.uniform(-.6, .6, 3)
                self.orel[i] = r.uniform(-2., 2., 3)
        for i in range(6):
            rel(f'helixcol_{i}', 34.35 - .09 * i, A(.9 + .75 * i, -.2 + .1 * i, .2) + r.uniform(-.3, .3, 3), (r.uniform(-.4, .4), 1.0, r.uniform(-1, 1)))
        rel('helixcap', 30.40, (6.5, 2.6, 6.5), (-2, 5, 3))
        # the bed jolts: light things hop
        for k, p in st.props.items():
            if p.kind == 'peg' and p.info['group'] == 'stand_dresser' and r.random() < .55:
                rel(k, 30.8 + r.uniform(0, 2.4), r.uniform(-1, 1, 3) * (1.6, 2., 0) + A(0, 0, r.uniform(2, 5)), r.uniform(-6, 6, 3))
        # --- the tower topples on to the piano
        piv = A(.27, -7.10, 0)
        th, om = .36, 2.0
        self.tower = [k for k in st.props if k.startswith('tower_')]
        Rt = rot('y', th)
        self.tower_rel = {}
        btn = st.props['piano_button'].X[:3, 3] + A(0, 0, .15)
        for k in self.tower:
            p = st.props[k]
            X = mtx(None, piv) @ mtx(Rt) @ mtx(None, -piv) @ p.X
            c = X[:3, 3] + X[:3, :3] @ p.off
            v = np.cross(A(0, om, 0), c - piv)
            i = self.idx[k]
            self.tower_rel[k] = X
            self.trel[i] = FS(TOPPLE)
            self.vrel[i], self.orel[i] = v, A(0, om, 0)
            self.pin[i] = 1
            if k == 'tower_4':          # the block with a destiny: flicked over the gantry on to the big red button
                vz = 3.2
                end = btn + A(0, 0, .37)
                tt = (vz + np.sqrt(vz ** 2 + 2 * G * (c[2] - end[2]))) / G
                self.flick = (X, c, A((end[0] - c[0]) / tt, (end[1] - c[1]) / tt, vz), tt)
                self.t_button = TOPPLE + tt
                self.trel[i] = FS(self.t_button)
                self.tower_rel[k] = self.tower_pose(k, self.t_button)
                self.vrel[i], self.orel[i] = A(.8, -3.2, 3.6), A(5., 2., 1.)
        rel('arch_finish_post0', TOPPLE + .16, (3.6, -1.2, .4), (.6, 2.2, 1.))
        rel('arch_finish_beam', TOPPLE + .20, (2.4, -.8, .6), (.9, .8, .3))
        # robot is swept off his box by the right arm, then by the wind
        self.tough[self.idx['robot']] = 26.
        for k in ('car_red', 'car_blue', 'car_green'):
            self.tough[self.idx[k]] = 21.

    def tower_pose(self, k, t):
        """Teetering before the fall: film second t."""
        if k == 'tower_4' and t > TOPPLE:
            X, c, v, tt = self.flick
            q = min(t - TOPPLE, tt)
            Y = X.copy()
            Y[:3, :3] = rot('y', 2 * pi / 4 * smooth01(q / tt) * (1 - .36 / (pi / 2)) + .0) @ X[:3, :3]
            pc = c + v * q - A(0, 0, .5 * G * q * q)
            Y[:3, 3] = pc - Y[:3, :3] @ self.st.props[k].off
            return Y
        th = np.interp(t, [20.02, 20.22, 20.50, 20.72, 20.88, TOPPLE], [0, .13, .215, .150, .235, .36])
        th = float(th) if t < TOPPLE else .36
        piv = A(.27, -7.10, 0)
        lag = .03 * sin((t - 20.02) * 19) * exp(-(t - 20.02) * 3) * (self.st.props[k].info.get('level', 0) / 5.) if t > 20.02 else 0
        return mtx(None, piv) @ mtx(rot('y', th + lag)) @ mtx(None, -piv) @ self.st.props[k].X

    # -- running the solver

    def _solve(self, rest):
        st = self.st
        key = [physics, Sim, Yellow, P.BODY and P.controls, repr({k: (tuple(c.x[::40].round(3)), tuple(c.y[::40].round(3))) for d in (P.BODY, P.HL, P.HR) for k, c in d.items()}),
               tuple((k, tuple(p.X.ravel().round(3)), tuple(p.half.round(3)), p.mass) for k, p in st.props.items()), L.SUN_DIR.tolist()]
        out = cache.mesh('disaster', key, lambda: self._run(rest))
        self.T = out['T']
        self.pos, self.quat = out['P'], out['Q']
        self.hit, self.htime = out['hit'], out['htime']
        self.minsafe = out['minsafe']
        self.trel = out['trel']
        self.moved = {k: bool(np.abs(self.pos[:, i] - self.pos[0, i]).max() > 1e-3 or np.abs(self.quat[:, i] - self.quat[0, i]).max() > 1e-3) for k, i in self.idx.items()}
        self.track = {k: 1 for k, m in self.moved.items() if m}

    def heightfield(self, rest):
        s = .14
        x0, y0 = L.X0 - 1, L.Y0 - 1
        nx, ny = int((L.X1 - x0 + 1) / s), int((L.Y1 - y0 + 1) / s)
        x, y = x0 + np.arange(nx) * s, y0 + np.arange(ny) * s
        X, Y = np.meshgrid(x, y, indexing='ij')
        H = np.full((nx, ny), L.FLOOR + .05)

        def put(a, b, c, d, z):
            m = (X >= a) & (X <= b) & (Y >= c) & (Y <= d)
            H[m] = np.maximum(H[m], z) if np.isscalar(z) else np.maximum(H[m], z[m])
        put(-L.BED_X - .8, L.BED_X + .8, L.BED_Y0 - .9, L.BED_Y1 + 1., -1.0)
        put(-L.BED_X - .2, L.BED_X + .2, L.BED_Y0 - .1, L.BED_Y1 + .1, np.maximum(bedding.HeightField(rest)(X, Y), .0) + .0)
        put(-3.3, 3.3, L.PILLOW[1] - 2.2, L.PILLOW[1] + 2.2, bedding.pillow_top(X, Y))
        put(*L.DRESSER)
        put(*L.STAND)
        put(-L.BED_X - .8, L.BED_X + .8, L.BED_Y1 + .15, L.BED_Y1 + 1.0, 4.3)
        put(-L.BED_X - .8, L.BED_X + .8, L.BED_Y0 - .95, L.BED_Y0 - .35, .85)
        put(L.X0 - 1, L.X1 + 1, L.Y1 - .1, L.Y1 + 2, 20.)
        put(L.X0 - 1, L.X1 + 1, L.Y0 - 1, L.Y0 + .4, 20.)
        put(L.X0 - 1, L.X0 + .3, L.Y0 - 1, L.Y1 + 2, 20.)
        put(L.X1 - .3, L.X1 + 1, L.Y0 - 1, L.Y1 + 2, 20.)
        return H, x0, y0, s

    def limbs(self, T):
        """Keep-out capsules and contact spheres at every solver control step (120 Hz)."""
        t30 = np.arange(T[0], T[-1] + 1 / 30., 1 / 30.)
        caps, mov = [], []
        for t in t30:
            c, W = self.X.pose(t)

            def pt(b, p):
                return (W[b] @ np.append(np.asarray(p, float) - B.REST[b], 1))[:3]
            hc = pt('head', B.HEADC)
            up = W['head'][:3, 2]
            rows = [np.concatenate([hc - up * .15, hc + up * .18, [1.36, 1.32]])] + list(bedding.body_capsules(W))
            m = []
            for s, k in (('L', 1), ('R', -1)):
                sh, el, wr = pt('uparm.' + s, B.REST['uparm.' + s]), pt('foarm.' + s, B.REST['foarm.' + s]), pt('hand.' + s, B.REST['hand.' + s])
                kn = pt('hand.' + s, B.REST['hand.' + s] + A(.42 * k, 0, 0))
                rows += [np.concatenate([sh, el, [.52, .47]]), np.concatenate([el, wr, [.45, .36]]), np.concatenate([wr, kn, [.30, .30]])]
                m += [np.append(kn, .46), np.append(wr, .40), np.append(.5 * (el + wr), .46)]
                kne = pt('shin.' + s, B.REST['shin.' + s])
                m.append(np.append(kne + A(0, 0, .15), .52))
            caps.append(rows)
            mov.append(m)
        caps, mov = np.array(caps), np.array(mov)
        f = (T - t30[0]) * 30.
        i = np.clip(f.astype(int), 0, len(t30) - 2)
        w = np.clip(f - i, 0, 1)[:, None, None]
        caps = caps[i] * (1 - w) + caps[i + 1] * w
        mov = mov[i] * (1 - w) + mov[i + 1] * w
        # limbs only smash things during the stretch; asleep or sitting they rest harmlessly
        on = ((T > FS(29.6)) & (T < FS(36.0)))[:, None]
        z = np.where(on, mov[:, :, 2], -99.)
        mov = np.concatenate([mov[:, :, :2], z[:, :, None]], 2)
        return caps, mov, np.array([.46, .40, .46, .52] * 2)

    def wind(self, T):
        """Amplitude, front radius, mouth position and direction of the yawn."""
        out = np.zeros((len(T), 8))
        t0 = FS(GUST)
        amp = 36. * ramp(T, t0, t0 + .45) * (1 - ramp(T, FS(45.6), FS(46.25)))
        amp = amp * (1 + .10 * np.sin(T * 9.))
        for i in np.nonzero(amp > .01)[0][::4]:
            m, d = self.X.mouth(T[i])
            d = unit(d * (1, 1, .25) + A(0, 0, -.14))
            out[i:i + 4, 2:5], out[i:i + 4, 5:8] = m, d
        out[:, 0] = amp
        out[:, 1] = .6 + np.maximum(T - t0, 0) * 9.5
        return out

    def _run(self, rest):
        st = self.st
        n = len(self.names)
        pos, quat = np.zeros((n, 3)), np.zeros((n, 4))
        half, mass = np.zeros((n, 3)), np.zeros(n)
        mu, e = np.full(n, .55), np.full(n, .28)
        for k, i in self.idx.items():
            if k in st.props:
                p = st.props[k]
                X = self.tower_rel.get(k, p.X)
                pos[i], quat[i] = X[:3, 3] + X[:3, :3] @ p.off, m2q(X[:3, :3])
                half[i], mass[i] = p.half, p.mass
                if p.kind == 'peg':
                    mass[i], e[i] = .05, .4
                if k == 'beach_ball':
                    e[i] = .7
            elif k == 'robot':
                X = st.robot_X
                half[i], mass[i] = (.40, .30, .74), .30
                pos[i], quat[i] = X[:3, 3] + X[:3, :3] @ A(0, 0, .74), m2q(X[:3, :3])
            else:
                c = self.race.state(k[4:], TC)
                half[i], mass[i] = (.555, .245, .185), .55
                pos[i], quat[i] = c['p'] + c['R'] @ A(0, 0, .185), m2q(c['R'])
                e[i], mu[i] = .30, .32
        self.half = half
        im = 1 / mass
        I = np.stack([half[:, 1] ** 2 + half[:, 2] ** 2, half[:, 0] ** 2 + half[:, 2] ** 2, half[:, 0] ** 2 + half[:, 1] ** 2], 1) / 3 * mass[:, None]
        area = 4 * (half[:, 0] * half[:, 1] + half[:, 1] * half[:, 2] + half[:, 0] * half[:, 2]) / 1.5
        T0, T1 = TC, FS(END)
        steps = int((T1 - T0) * 240)
        nf = steps // 2 + 1
        T = T0 + np.arange(nf + 2) / 120.
        caps, mov, mrad = self.limbs(T)
        # pieces riding on the quilt start from their lifted pose
        for g in st.segs:
            if g['tag'] in ('belly', 'turn7'):
                i = self.idx[g['prop'].name]
                sm = (g['s0'] + g['s1']) / 2
                pos[i, 2] += float(self.lift(np.array([sm]), np.array([self.trel[i]]))[0])
        H, hx, hy, hs = self.heightfield(rest)
        outP, outQ = np.zeros((nf, n, 3)), np.zeros((nf, n, 4))
        outQ[:, :, 0] = 1
        hit, htime, ms = np.zeros(n), np.zeros(n), np.full(caps.shape[1], 99.)
        trel = self.trel.copy()
        m = physics.run(pos.copy(), quat.copy(), np.zeros((n, 3)), np.zeros((n, 3)), half, im, 1 / np.maximum(I, 1e-5), area, mu, e, self.tough, trel, self.vrel, self.orel, self.pin,
                        H, hx, hy, hs, np.zeros((0, 6)), caps, caps.shape[1], mov, mrad, self.wind(T), T0, 1 / 240., steps, 2, outP, outQ, hit, htime, ms)
        return dict(T=T[:m], P=outP[:m].astype(np.float32), Q=outQ[:m].astype(np.float32), hit=hit, htime=htime, minsafe=ms, trel=trel)

    # -- queries

    def body(self, k, T):
        """Centre and rotation of a body at story time T."""
        i = self.idx[k]
        x = np.clip((T - self.T[0]) * 120., 0, len(self.T) - 1.001)
        j = int(x)
        f = x - j
        p = self.pos[j, i] * (1 - f) + self.pos[j + 1, i] * f
        a, b = self.quat[j, i], self.quat[j + 1, i]
        if a @ b < 0:
            b = -b
        return p.astype(float), q2m(unit((a * (1 - f) + b * f).astype(float)))

    def prop_matrix(self, k, T):
        p, R = self.body(k, T)
        q = self.st.props[k]
        return mtx(R, p - R @ q.off)

    def car(self, k, T, sec):
        """Car state after the collision, compatible with Race.state()."""
        if k == 'yellow':
            return self.yellow.state(sec)
        p, R = self.body('car_' + k, T)
        q, _ = self.body('car_' + k, T - .02)
        v = float(np.linalg.norm(p - q)) / .02
        last = self.race.state(k, TC)
        spin = last['dist'] + 3.2 * (1 - exp(-(T - TC) * 1.4))
        return dict(p=p - R @ A(0, 0, .185), R=R, s=last['s'], lat=0., v=v, bz=0., roll=0., pitch=0., steer=.3 * (1 if k == 'red' else -.8), dist=spin, droop=.02, air=0.)
