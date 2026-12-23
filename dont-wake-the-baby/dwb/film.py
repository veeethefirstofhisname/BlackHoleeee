"""Builds the scene and bakes every performance on to one 1800-frame film timeline."""
import time
from math import pi, sin, tau

import bpy
import numpy as np

from . import babybody as B
from . import baby as babymod
from . import bedding, bl, cache, cars, director, disaster, effects, layout as L, lighting, performance as P, race, room, stage, textures, timeline as TL, track
from .geo import A, lerp, mtx, ramp, rot, rot_axis, smooth01, unit


def key_times():
    """Film-frame keys with a hard discontinuity half a frame before every cut, so blur never crosses one."""
    F, S = [], []
    for i, s in enumerate(TL.SHOTS):
        F += [s.f0 - .48] + list(range(s.f0, s.f1)) + [s.f1 - .52]
        S += [i] * (s.f1 - s.f0 + 2)
    return np.array(F, float), np.array(S)


def quat_mats(q):
    w, x, y, z = q.T
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], 1), np.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], 1),
                     np.stack([2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], 1)], 1)


def dressing(film):
    """Authored placements that replace the simulation for particular shots.

    Shot 24 gets a hand-placed cloud of toys drifting past the airborne car. From shot 26 on, the
    pieces around the finish line are arranged into the closing tableau.
    """
    st, sim = film.st, film.sim
    r = np.random.default_rng(17)
    P_ = st.props
    # --- slow-motion cloud
    o = TL.BY['24']
    T0 = TL.film_to_story(o.f0 / 30.)
    pool = [k for k, p in P_.items() if p.kind in ('peg', 'flag')]
    pool = [pool[i] for i in r.permutation(len(pool))[:34]] + [k for k, p in P_.items() if p.name.startswith('block_')][::9][:14]
    m0, d0 = film.X.mouth(T0 + .3)
    cloud = {}
    for i, k in enumerate(pool):
        c = A(r.uniform(-4.6, 4.6), r.uniform(-8.2, -.6), r.uniform(2.6, 7.4))
        if np.hypot(c[0] + .35, c[2] - 4.5) < 1.25 and c[1] < -2.6:
            c[0] += 2.4 * np.sign(c[0] + .35 + 1e-6)
        v = unit(c - m0) * r.uniform(5., 11.) + A(0, 0, r.uniform(-1, 2.5))
        ax, w0, w1 = unit(r.normal(0, 1, 3)), r.uniform(0, 6), r.uniform(-5, 5)
        cloud[k] = (lambda T, s, c=c, v=v, ax=ax, w0=w0, w1=w1: mtx(rot_axis(ax, w0 + w1 * (T - T0)), c + v * (T - T0)))
    # --- the gale itself: toys snatched off the bedding one after another
    storm = TL.BY['23']
    gale = {}
    rest_ = [k for k, p in P_.items() if (p.kind in ('peg', 'flag') or (p.kind == 'block' and p.half.max() < .5 and k.startswith(('block_', 'loose_')))) and k not in cloud]
    rest_ = [rest_[i] for i in r.permutation(len(rest_))[:46]]
    for i, k in enumerate(rest_):
        p = P_[k]
        x, y = r.uniform(-6.2, 6.2), r.uniform(-3.4, 2.6)
        if abs(x) < 2.3:
            y = r.uniform(-4.2, -2.4)
        c = A(x, y, st.ground(x, y) + p.half[2] + .03)
        t0 = 41.12 + 1.45 * (i / len(rest_)) + r.uniform(-.06, .06) + .05 * (2.6 - y)
        d = unit(c - film.X.mouth(TL.film_to_story(41.6))[0]) * (1, 1, 0)
        light = 1. if p.kind != 'block' else .72
        v = unit(d + A(0, -.45, 0)) * r.uniform(9., 15.) * light + A(0, 0, r.uniform(5.5, 10.) * light)
        ax, w = unit(r.normal(0, 1, 3)), r.uniform(5, 12) * r.choice([-1, 1])
        yaw = r.uniform(0, 6)

        def fly(T, s, c=c, v=v, t0=t0, ax=ax, w=w, yaw=yaw, off=p.off):
            q = max(s - t0, 0.)
            R0 = rot_axis(ax, w * q) @ rot('z', yaw)
            shiver = .02 * np.sin(s * 80 + yaw) * (0 < t0 - s < .25)
            z = c + v * q - A(0, 0, 8.5) * q * q + A(shiver, 0, abs(shiver))
            return mtx(R0, z - R0 @ off)
        gale[k] = fly
    # --- closing tableau
    fin = {}
    for g in st.segs:
        k = g['prop'].name
        X = g['prop'].X
        if g['tag'] == 'finish':
            j = int(round((g['s0'] - st.path.rng('finish')[0]) / (g['s1'] - g['s0'])))
            fin[k] = X @ mtx(rot('z', (.0, .012, -.035)[j]) @ rot('x', (.0, .015, -.045)[j]), (0, (0, .02, -.05)[j], (0, -.005, .02)[j]))
        elif g['tag'] == 'turn8' and g['s1'] > st.path.rng('finish')[0] - .2:
            fin[k] = X
    for k, p in P_.items():
        if p.kind == 'block' and p.info.get('group') in ('finish', 'turn8') and not k.startswith(('cushion', 'podium')):
            fin[k] = p.X
    X1, B0 = P_['arch_finish_post1'].X, P_['arch_finish_beam'].X
    fin['arch_finish_post1'] = X1 @ mtx(rot('x', -.05))
    a = -.50                                    # beam hangs from the surviving post on to a block
    piv = B0 @ np.array([0, 1.18, 0, 1.])
    M_ = mtx(None, piv[:3]) @ mtx(B0[:3, :3] @ rot('x', a) @ B0[:3, :3].T) @ mtx(None, -piv[:3]) @ B0
    fin['arch_finish_beam'] = M_
    fin['arch_finish_post0'] = mtx(rot('z', .5) @ rot('y', pi / 2 - .02), (.35, -7.35, .28))
    fin['trophy'] = mtx(rot('z', -.7) @ rot('y', .05), (2.52, -4.02, .77))
    fin['podium'] = mtx(rot('z', .7) @ rot('x', pi / 2), (4.75, -4.7, .50))
    fin['cushion_base'] = P_['cushion_base'].X
    fin['cushion'] = mtx(rot('z', .35) @ rot('x', .06), (3.72, -5.95, .30))
    # rubble that half buries the robot, and a block under the fallen beam
    pile = [(1.35, -6.92, .0, .1, 0, 0), (1.12, -3.92, .0, .5, 0, 0), (2.52, -4.02, .0, -.3, 0, 0), (1.72, -3.42, .0, .2, 0, 0), (2.30, -4.62, -.30, .9, 0, .2), (1.62, -4.86, -.46, .2, 0, 0),
            (2.02, -3.30, .72, 1.1, .35, .1), (1.18, -3.86, .74, -.5, 0, .25), (3.18, -4.30, .0, .3, 0, 0), (1.50, -3.10, .70, .8, -.4, .2), (3.35, -3.55, .0, 1.3, 0, 0), (.62, -3.75, .0, .8, 0, 0)]
    names = [k for k, p in P_.items() if k.startswith('block_') and k not in fin and p.half.max() < .55 and p.half.min() > .15]
    for (x, y, z, yw, rx, ry), k in zip(pile, names[3::4]):
        h = P_[k].half[2]
        fin[k] = mtx(rot('z', yw) @ rot('x', rx) @ rot('y', ry), (x, y, z))
    pegs = [k for k, p in P_.items() if p.kind == 'peg']
    fin['piano'] = mtx(rot('z', 1.1) @ rot('x', .0), (-4.6, -10.4, 0))
    for q in list(st.keys) + [st.button] + st.bulbs:
        fin[q.name] = fin['piano'] @ np.linalg.inv(P_['piano'].X) @ q.X
    spots = [(3.42, -5.40, .62, .4, 0), (.42, -4.72, .02, 2.9, 0), (-.10, -4.78, .02, 3.4, 0), (-.72, -4.75, .02, 3.0, 0), (2.62, -4.86, .02, .9, .12), (3.18, -4.30, .77, .7, -.1), (3.75, -4.60, .0, .5, 1.4), (-1.5, -7.0, .1, .2, 1.5),
             (.9, -7.25, .1, 1.2, 1.5)]
    for (x, y, z, yw, tl), k in zip(spots, pegs[::5]):
        fin[k] = mtx(rot('z', yw - pi) @ rot('x', tl), (x, y, z))
    # nothing may lie in the path of the car or the lens
    T1 = TL.film_to_story(51.)
    for k, p in P_.items():
        if k in fin or k not in sim.track or p.kind in ('part', 'string'):
            continue
        c, m = sim.body(k, T1)
        road = -4.4 < c[0] < 3.4 and -7.0 < c[1] < -4.75 and c[2] > .35
        lens = -3.2 < c[0] < 5.6 and -9.6 < c[1] < -6.5 and c[2] > .42
        if road or lens:
            fin[k] = mtx(m, A(c[0] * 1.25 + (3.2 if c[0] > 0 else -3.4), -10.9 + r.uniform(-.9, .6), max(p.half.min(), .15) + .02) - m @ p.off)
    return [((storm.f0, storm.f1), gale), ((o.f0, o.f1), cloud), ((TL.BY['26'].f0, TL.FRAMES + 1), fin)]


class World:
    """Queries shared by the cameras and the sound: where is everything at story time T."""

    def __init__(self, st, rc, rest):
        self.st, self.race, self.P = st, rc, st.path
        self.scale = cars.SCALE
        self._pose = {}

    sim = None

    @property
    def finale_robot(self):
        from .acting import FINAL_ROBOT
        return FINAL_ROBOT[:3, 3]

    def car(self, k, T):
        """State of a car at any story time, whoever is driving it."""
        if T < TL.TC or self.sim is None:
            return self.race.state(k, T)
        sec = TL.story_to_film(T)
        if k == 'yellow' and sec > disaster.LIFT:
            return self._yellow_late(T, sec)
        return self.sim.car(k, T, sec)

    def _yellow_late(self, T, sec):
        a = self.sim.yellow.state(disaster.LIFT)
        o0, o1 = 1290 / 30., 1386 / 30.
        base = dict(a, bz=-.012, roll=0., pitch=0., droop=.03, air=1.)
        if sec < o0:                                   # plucked off the track
            u = smooth01((sec - disaster.LIFT) / (o0 - disaster.LIFT))
            p, R = disaster.orbit_pose(0.)
            q = disaster.unit(disaster.m2q(a['R']) * (1 - u) + disaster.m2q(R) * u * np.sign(disaster.m2q(a['R']) @ disaster.m2q(R) + 1e-9))
            return dict(base, p=lerp(a['p'], p, u ** 1.4) + A(0, 0, .3 * sin(u * pi)), R=disaster.q2m(q), steer=.3 * sin(sec * 20))
        if sec < 48.:
            t = T - TL.film_to_story(o0)
            p, R = disaster.orbit_pose(min(t, 1.2))
            return dict(base, p=p, R=R, steer=.35 * sin(t * 9.), dist=a['dist'] + 6 * t)
        # the comeback
        t = max(sec - TL.BY['27'].f0 / 30., 0.)
        x, v = disaster.finale(t)
        s = self.P.rng('finish')[0] + x + 2.2
        p, tn, l, n = self.track(s)
        w = .055 * np.sin(x * 9.5) * min(abs(v) / .6 + .25, 1)
        c, q = np.cos(w + .05), np.sin(w + .05)
        limp = .5 + .5 * np.sin(x * 21.)
        return dict(p=p + l * (.05 + .05 * np.sin(x * 2.1)), R=np.stack([tn * c + l * q, l * c - tn * q, n], 1), s=s, lat=0., v=v, bz=-.018 + .010 * limp, roll=.055 + .030 * limp,
                    pitch=.020 * np.sin(x * 21.) + .05 * np.exp(-((t - 1.42) / .16) ** 2), steer=.10 + .06 * np.sin(x * 9.5), dist=x, droop=0., air=0.)

    def track(self, s):
        return [a[0] for a in self.P.at([s])]

    def pose(self, T):
        k = round(float(T), 5)
        if k not in self._pose:
            c = P.controls(T)
            self._pose[k] = (c, P.body_matrices(c['pose']))
        return self._pose[k]

    def bone(self, name, T, off=(0, 0, 0)):
        W = self.pose(T)[1][name]
        return (W @ np.append(np.asarray(off, float), 1))[:3]

    def head(self, T):
        """Centre of the skull."""
        return self.bone('head', T, B.HEADC - B.REST['head'])

    def eye(self, T, side=1):
        from . import babyhead as H
        return self.bone('head', T, B.HEADC + H.EYE * (side, 1, 1) * babymod.HS - B.REST['head'])

    def mouth(self, T):
        return P.mouth_world(self.pose(T)[1])

    def robot_pos(self):
        return self.st.robot_X[:3, 3]

    def belly_point(self, x, T):
        i = np.argmin(np.abs(self.P.P[:, 0] - x) + 9 * (self.P.tag != 'belly'))
        return self.P.P[i] + A(0, 0, float(self.race.lift(np.array([self.P.s[i]]), np.array([T]))[0]))


def belly_lift(path, rest):
    """How far each point of the circuit rises for a full breath."""
    F = bedding.breath_field(rest)
    Q, D = rest.reshape(-1, 3), F.reshape(-1, 3)
    amp = np.zeros(len(path.s))
    on = np.isin(path.tag, ['turn6', 'belly', 'turn7'])
    for i in np.nonzero(on)[0][::4]:
        d = np.hypot(Q[:, 0] - path.P[i, 0], Q[:, 1] - path.P[i, 1])
        w = np.exp(-(d / .45) ** 2)
        amp[i:i + 4] = (w * D[:, 2]).sum() / max(w.sum(), 1.) if d.min() < .5 else 0
    from scipy.ndimage import gaussian_filter1d
    amp = gaussian_filter1d(amp, 14) * 1.12

    def lift(s, T):
        return np.interp(s, path.s, amp) * P.breath(T)
    return lift


def impacts(film):
    """Every audible knock in the simulation: (film second, strength, x, y, z, kind, size)."""
    sim, st = film.sim, film.st
    kinds = dict(block=0, track=1, frame=2, peg=3, toy=4, trophy=5, cloth=6, flag=6)
    rows = []
    for k, i in sim.idx.items():
        if k not in sim.track or sim.pin[i] == 3:
            continue
        p = sim.pos[:, i].astype(float)
        v = np.diff(p, axis=0) * 120.
        dv = np.linalg.norm(np.diff(v, axis=0), axis=1)
        dv[(sim.T[1:-1] < sim.trel[i] + .02)] = 0
        kind = 7 if k.startswith('car') else 4 if k == 'robot' else kinds.get(st.props[k].kind, 0) if k in st.props else 0
        size = float(np.cbrt(np.prod((film.st.props[k].half if k in st.props else np.array([.5, .25, .2])) * 2)))
        last = -9.
        for j in np.nonzero(dv > 5.5)[0]:
            t = sim.T[j + 1]
            if t - last < .07:
                continue
            w = j + int(np.argmax(dv[j:j + 4]))
            rows.append((TL.story_to_film(sim.T[w + 1]), float(dv[w]), *p[w + 1], kind, size))
            last = t
    return np.array(rows) if rows else np.zeros((0, 7))


def export_cues(film, path):
    """Per-frame facts the soundtrack is built from."""
    n = TL.FRAMES - 30
    f = np.arange(n)
    T = np.array([TL.story(i) for i in f])
    cam = [director.solve(TL.shot_at(i), i, t, film.X)[0] for i, t in zip(f, T)]
    out = dict(T=T, eye=np.array([m[:3, 3] for m in cam]), right=np.array([m[:3, 0] for m in cam]))
    for k in race.ORDER:
        s = [film.X.car(k, t) for t in T]
        out[f'{k}_p'] = np.array([x['p'] for x in s])
        out[f'{k}_v'] = np.array([x['v'] for x in s])
        out[f'{k}_s'] = np.array([x['s'] for x in s])
        out[f'{k}_air'] = np.array([x['air'] for x in s])
    out['breath'] = np.array([P.breath(t) for t in T])
    out['head'] = np.array([film.X.head(t) for t in T])
    out['impacts'] = impacts(film)
    P_ = film.st.path
    out['jump'] = np.array(P_.rng('jump'))
    out['marks'] = np.array([film.sim.t_button, disaster.LAUNCH, disaster.LAND, disaster.GUST, disaster.LIFT])
    out['cuts'] = np.array([s.f0 for s in TL.SHOTS])
    np.savez_compressed(path, **out)
    return out


class Film:
    def __init__(self, log=print, low=False):
        t0 = time.time()
        self.log = log

        def lap(n):
            nonlocal t0
            log(f'  {n:<10s} {time.time() - t0:5.1f}s')
            t0 = time.time()
        TL.check()
        bl.reset()
        cars.define_materials()
        cache.warm([lambda k=k: cars.meshes(cars.SPECS[k]) for k in cars.SPECS] + [lambda k=k: cars.paint_missing(k) for k in cars.SPECS])
        cache.warm([babymod.head_parts, babymod.body_parts, babymod._hair_cached, bedding.sleep_drape, textures.all])
        lap('assets')
        sc = bpy.context.scene
        sc.frame_start, sc.frame_end = 0, TL.FRAMES - 1
        sc.render.fps = TL.FPS
        self.room = room.build(bl.coll('room'))
        lap('room')
        self.quilt, self.fold, rest, hf = bedding.build(bl.coll('bedding'))
        lap('bedding')
        self.baby = babymod.Baby(bl.coll('baby'))
        lap('baby')
        self.st = stage.Stage(hf).build()
        lap('stage')
        self.cars = cars.build(bl.coll('cars'))
        lap('cars')
        lighting.build(bl.coll('lights'), self.room['walls'])
        self.race = race.Race(self.st.path, belly_lift(self.st.path, rest))
        self.X = World(self.st, self.race, rest)
        self.sim = self.X.sim = disaster.Sim(self.st, self.race, self.X, rest)
        self.F, self.S = key_times()
        self.T = np.array([TL.SHOTS[i].T(f) for f, i in zip(self.F, self.S)])
        lap('solve')

    # -- baking

    def bake(self):
        t0 = time.time()
        for n in ('camera', 'cars', 'baby', 'props', 'cast', 'effects', 'exits'):
            getattr(self, 'bake_' + n)()
            self.log(f'  bake {n:<8s} {time.time() - t0:5.1f}s')
            t0 = time.time()
        for s in TL.SHOTS:
            bpy.context.scene.timeline_markers.new(s.name, frame=s.f0)

    def car_states(self, k):
        return [self.X.car(k, T) for T in self.T]

    def bake_cars(self):
        F = self.F
        for k, c in self.cars.items():
            st = self.car_states(k)
            bl.animate(c.root, F, np.array([s['p'] for s in st]), np.array([s['R'] for s in st]))
            # chassis on its springs; values are in car units because the root carries the scale
            z = np.array([s['bz'] for s in st]) / cars.SCALE
            bl.curve(c.body, 'location', 2, F, z)
            bl.curve(c.body, 'rotation_euler', 0, F, [s['roll'] for s in st])
            bl.curve(c.body, 'rotation_euler', 1, F, [s['pitch'] for s in st])
            for i, (h, w) in enumerate(zip(c.steer, c.wheels)):
                r = c.radii[i] * cars.SCALE
                if i < 2:
                    bl.curve(h, 'rotation_euler', 2, F, [s['steer'] for s in st])
                bl.curve(h, 'location', 2, F, [c.radii[i] - s['droop'] for s in st])
                spin = np.array([s['dist'] / r for s in st])
                bl.curve(w, 'rotation_euler', 1, F, spin)
                if k == 'yellow' and i in (1, 3):            # the bent axle shows in the finale
                    on = (F / 30. >= 48.) * (1. if i == 1 else .45)
                    bl.curve(h, 'rotation_euler', 0, F, .30 * np.sin(spin) * on + .10 * on)
                    if i == 3:
                        bl.curve(h, 'rotation_euler', 2, F, .20 * np.cos(spin) * on)
            if c.worn is not None:                            # clean paint until the big landing
                for a in ('location', 'rotation_euler'):
                    for i in range(3):
                        fc = [q for q in bl._bag(c.body).fcurves if q.data_path == a and q.array_index == i]
                        if fc:
                            v = np.array([fc[0].evaluate(f) for f in F])
                            bl.curve(c.worn, a, i, F, v)
                late = F / 30. >= disaster.LAND
                bl.curve(c.worn, 'hide_render', 0, F, np.where(late, 0., 1.), interp='CONSTANT')
                bl.curve(c.body, 'hide_render', 0, F, np.where(late, 1., 0.), interp='CONSTANT')
            if c.key is not None:
                c.key.rotation_mode = 'XYZ'
                bl.curve(c.key, 'rotation_euler', 0, F, [-s['dist'] * .55 for s in st])

    def bake_baby(self):
        """Pose bones, facial keys, gaze and the quilt that rides on the body."""
        from mathutils import Matrix
        F, T = self.F, self.T
        n = len(F)
        names = list(B.ORDER)
        loc, quat = np.zeros((len(names), n, 3)), np.zeros((len(names), n, 3, 3))
        face, quilt, gaze, jaw = {}, {}, np.zeros((n, 2)), np.zeros((n, 4, 4))
        for i, t in enumerate(T):
            c, W = self.X.pose(t)
            for j, k in enumerate(names):
                pass
            bs = self.baby.bone_basis(W)
            for j, k in enumerate(names):
                m = bs[k]
                loc[j, i], quat[j, i] = m[:3, 3], m[:3, :3]
            for k, v in babymod.face_values(c['face']).items():
                face.setdefault(k, np.zeros(n))[i] = v
            for k, v in c['quilt'].items():
                quilt.setdefault(k, np.zeros(n))[i] = v
            gaze[i] = c['gaze']
            jaw[i] = babymod.jaw_frame(W, c['face'])
        rig = self.baby.rig
        for j, k in enumerate(names):
            rig.pose.bones[k].rotation_mode = 'QUATERNION'
            q = bl.mat_to_quat(quat[j])
            for a in range(4):
                bl.curve(rig, f'pose.bones["{k}"].rotation_quaternion', a, F, q[:, a])
            if np.ptp(loc[j], axis=0).max() > 1e-4 or np.abs(loc[j]).max() > 1e-4:
                for a in range(3):
                    bl.curve(rig, f'pose.bones["{k}"].location', a, F, loc[j][:, a])
        self.face = face
        for o in self.baby.throat:
            for b in range(3):
                for i, k in enumerate('xyz'):
                    bl.curve(o, f'["throat_{k}"]', b, F, jaw[:, i, b])
                bl.curve(o, '["throat_o"]', b, F, jaw[:, b, 3])
        for o in self.baby.keyed:
            have = o.data.shape_keys.key_blocks
            for k, v in face.items():
                if k in have and np.abs(v).max() > 0:
                    bl.animate_key(o, k, F, v)
        for o, s in zip(self.baby.eyes, (1, -1)):
            bl.curve(o, 'rotation_euler', 2, F, np.radians(gaze[:, 0]) + s * .04)
            bl.curve(o, 'rotation_euler', 0, F, -np.radians(gaze[:, 1]))
        for o in (self.quilt, self.fold):
            have = o.data.shape_keys.key_blocks
            for k, v in quilt.items():
                if k in have:
                    bl.animate_key(o, k, F, v)

    # -- props: rest, rumble, simulation, set dressing and the final tableau

    def put_sim(self, p, pos, R):
        """Key a prop: the given pre-release motion, then the solver, then any authored overrides."""
        F, T, sim = self.F, self.T, self.sim
        i = sim.idx[p.name]
        pos, R = np.array(pos, float), np.array(R, float)
        late = T >= TL.TC
        if p.name in sim.track:
            rel = late & (T >= sim.trel[i] - 1e-6)
            if rel.any():
                x = np.clip((T[rel] - sim.T[0]) * 120., 0, len(sim.T) - 1.001)
                j = x.astype(int)
                f = (x - j)[:, None]
                c = sim.pos[j, i] * (1 - f) + sim.pos[j + 1, i] * f
                qa, qb = sim.quat[j, i].astype(float), sim.quat[j + 1, i].astype(float)
                qb = qb * np.where((qa * qb).sum(1) < 0, -1, 1)[:, None]
                q = unit(qa * (1 - f) + qb * f)
                m = quat_mats(q)
                R[rel] = m
                pos[rel] = c - np.einsum('nij,j->ni', m, p.off)
        for (fa, fb), table in self.dressing:
            if p.name in table:
                k = (F >= fa - .5) & (F < fb - .5)
                for n in np.nonzero(k)[0]:
                    X = table[p.name](T[n], F[n] / 30.) if callable(table[p.name]) else table[p.name]
                    pos[n], R[n] = X[:3, 3], X[:3, :3]
        if np.ptp(pos, axis=0).max() < 1e-4 and np.abs(R - R[:1]).max() < 1e-4:
            return
        bl.animate(p.obj, F, pos, R)

    def bake_props(self):
        """Everything that can move and is not a spectator, flag or piano part."""
        F, T, sim, st = self.F, self.T, self.sim, self.st
        self.dressing = dressing(self)
        sec = F / 30.
        shake = np.where(T > TL.TC, .35 * ramp(sec, 26.6, 28.0) * (1 - ramp(sec, 28.6, 29.0)) + ramp(sec, 29.5, 30.3) * (1 - ramp(sec, 35.8, 37.)) + .8 * ramp(sec, 40.5, 40.9) * (1 - ramp(sec, 42.8, 43.)), 0)
        rng = np.random.default_rng(4)
        ride = {g['prop'].name: g for g in st.segs if g['tag'] in ('belly', 'turn7', 'turn6')}
        for k, p in st.props.items():
            if p.kind in ('peg', 'flag', 'part', 'string') or k == 'piano':
                continue
            X = p.X
            pos, R = np.tile(X[:3, 3], (len(F), 1)), np.tile(X[:3, :3], (len(F), 1, 1))
            if k in ride:                                 # sections on the blanket heave with the body beneath
                g = ride[k]
                sm, e = (g['s0'] + g['s1']) / 2, (g['s1'] - g['s0']) / 2
                a, m, b = (np.array([float(sim.lift(np.array([x]), np.array([t]))[0]) for t in T]) for x in (g['s0'], sm, g['s1']))
                pos = pos + np.outer((a + b) / 4 + m / 2, [0, 0, 1.])
                for i, sl in enumerate((b - a) / (2 * e)):
                    t = unit(X[:3, 0] + A(0, 0, sl))
                    nn = unit(X[:3, 2] - t * (X[:3, 2] @ t))
                    R[i] = np.stack([t, np.cross(nn, t), nn], 1)
            elif k in sim.tower_rel:
                for i in np.nonzero(T > TL.TC)[0]:
                    M_ = sim.tower_pose(k, sec[i])
                    pos[i], R[i] = M_[:3, 3], M_[:3, :3]
            if shake.any() and k not in sim.tower_rel:
                ph = rng.uniform(0, 6, 4)
                amp = .011 if p.kind != 'toy' else .02
                pos[:, 2] += shake * amp * np.abs(np.sin(sec * 57 + ph[0]))
                w = shake * .009 * np.sin(sec * 49 + ph[1])
                R = np.einsum('nij,njk->nik', R, np.array([rot('x', q) for q in w]))
            self.put_sim(p, pos, R)

    def bake_cast(self):
        from . import acting
        acting.bake(self)

    # pieces that would stand between the lens and the point of a shot wait that shot out
    EXITS = {'14': ('loop_stand', *(f'track_{i}' for i in range(12, 18))), '24': ('block_41_1', 'shock_stand_main_14')}

    # the referee's flag stays down behind the rail until the arm has swung it clear
    TUCKED = {'robot_flag': (1665, 1700.4)}

    def bake_exits(self):
        away = [(np.array([TL.SHOTS[i].name.startswith(shot) for i in self.S]), names) for shot, names in self.EXITS.items()]
        away += [((self.F >= a) & (self.F <= b), (n,)) for n, (a, b) in self.TUCKED.items()]
        for on, names in away:
            for n in names:
                o = bpy.data.objects[n]
                fc = bl._bag(o, 'OBJECT').fcurves.find('hide_render', index=0)
                was = np.array([fc.evaluate(f) for f in self.F]) if fc else np.zeros(len(self.F))
                bl.curve(o, 'hide_render', 0, self.F, np.where(on, 1., was), interp='CONSTANT')

    def bake_effects(self):
        """Dust, sparks, wind and tears, fired from the same clocks as the action."""
        effects.define()
        effects.motes(self)
        effects.beams(self)
        sim = self.sim
        q = effects.Puffs(self)
        red = self.X.car('red', TL.TC)['p']
        effects.sparks(self, 19.92, red + A(.2, .28, .2), (9, -1.5, 3), 44, 3)
        effects.sparks(self, 20.03, red + A(.5, -.55, .2), (4, -4, 4), 34, 4, 4.)
        q.add(20.02, red + A(.4, -.6, .1), .8, 4)
        q.add(sim.t_button, self.st.props['piano_button'].X[:3, 3] + A(0, -.1, .2), .7, 4)
        q.add(30.38, A(4.0, 5.1, 3.8), 1.0, 6, 1.1)
        for g in self.st.segs:                       # sections burst away behind the yellow car
            t = TL.story_to_film(sim.trel[sim.idx[g['prop'].name]]) if sim.trel[sim.idx[g['prop'].name]] < 1e8 else 0
            if 30.5 < t < 36:
                q.add(t, g['prop'].X[:3, 3], .75, 2, 1.0)
        q.add(35.05, self.X.belly_point(0, TL.film_to_story(35.05)), 1.2, 5, 1.1)
        y = sim.yellow
        q.add(disaster.LAND, y.state(disaster.LAND)['p'], .9, 6, 1.0)
        for t in np.arange(disaster.LAND + .12, disaster.LAND + 1.7, .13):
            q.add(t, y.state(t)['p'], .5, 1, .8)
        for t in (49.2, 50.0):
            q.add(t, A(-2.5, -6.5, .6), 1.6, 3, 2.4, (0, 0, .2))
        q.bake()
        effects.wind_streaks(self)
        effects.tears(self)

    def bake_camera(self):
        sc = bpy.context.scene
        cd = bpy.data.cameras.new('Director')
        cam = bpy.data.objects.new('Director', cd)
        bl.coll('camera').objects.link(cam)
        cd.clip_start, cd.clip_end = .02, 400
        cd.dof.use_dof = True
        sc.camera = cam
        M_, D = [], []
        for f, i, T in zip(self.F, self.S, self.T):
            r = director.solve(TL.SHOTS[i], f, T, self.X)
            if r is None:
                r = (M_[-1], D[-1])
            M_.append(r[0])
            D.append(r[1])
        M_ = np.array(M_)
        bl.animate(cam, self.F, M_[:, :3, 3], M_[:, :3, :3])
        bl.curve(cd, 'lens', 0, self.F, [d['lens'] for d in D], idname='CAMERA')
        bl.curve(cd, 'dof.focus_distance', 0, self.F, [d['focus'] for d in D], idname='CAMERA')
        bl.curve(cd, 'dof.aperture_fstop', 0, self.F, [d['fstop'] for d in D], idname='CAMERA')
        self.cam = cam
        self.cam_mats, self.cam_data = M_, D
        # printer lights: exposure per shot, stored on the scene so any render of the file matches
        from .render import EXPOSURE
        ev = [2. ** EXPOSURE.get(TL.SHOTS[i].name[:2], 0.) for i in self.S]
        bl.curve(sc, 'cycles.film_exposure', 0, self.F, ev, interp='CONSTANT', idname='SCENE')
