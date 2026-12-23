"""Supporting cast: robot referee, spectators, flags, piano and mobile."""
from math import pi, sin, tau

import numpy as np

from . import bl
from .geo import A, lerp, ramp, rot, smooth01, unit
from .timeline import SHOTS, TC, film_to_story as FS


def _final_robot():
    from .geo import mtx
    return mtx(rot('z', .62) @ rot('y', -.13) @ rot('x', -.05), (1.80, -4.22, .20))


FINAL_ROBOT = _final_robot()


def seq(T, keys):
    from scipy.interpolate import PchipInterpolator
    k = np.array(keys, float)
    return PchipInterpolator(k[:, 0], k[:, 1])(np.clip(T, k[0, 0], k[-1, 0]))


def bake(film):
    robot(film)
    crowd(film)
    flags(film)
    piano(film)
    mobile(film)


def robot(film):
    """Raises the flag and snaps it down on zero; freezes, is swept away, and has the last word."""
    st, F, T = film.st, film.F, film.T
    r = st.robot
    sec = F / 30.
    race = T < TC
    up = np.where(race, seq(T, [(-6, .55), (-2.2, .70), (-1.1, 1.0), (-.52, 1.13), (-.30, 1.16), (-.02, -.20), (.10, -.06), (.30, -.12), (1.5, -.12), (9, -.12)]),
                  seq(sec, [(19.8, .1), (20.4, .62), (33.6, .62), (34.2, .95), (47.9, .1), (48.0, .02), (56.05, .02), (56.35, -.03), (57.05, 1.02), (57.35, .93), (57.6, 1.0), (60, 1.0)]))
    wave = np.where(sec > 57.3, .16 * np.sin((sec - 57.3) * 6.3) * ramp(sec, 57.3, 57.8), 0)
    for o in r.values():
        o.rotation_mode = 'XYZ'
    bl.curve(r['armR'], 'rotation_euler', 0, F, -(pi * .93) * up)
    bl.curve(r['armR'], 'rotation_euler', 1, F, .16 + .10 * np.clip(up, 0, 1) + wave)
    bl.curve(r['armL'], 'rotation_euler', 0, F, np.where(race, seq(T, [(-6, .1), (-1.1, -.25), (-.3, -.35), (0, .75), (.3, .55), (3, .1), (9, .1)]), seq(sec, [(19.8, .1), (20.3, -1.9), (33.6, -1.9), (34.2, -2.6), (47.9, -.3), (60, -.35)])))
    tick = np.sin(T * 22) * .02 * race
    hz = np.where(race, seq(T, [(-6, .35), (-2.0, .35), (-1.4, -.25), (-.6, -.05), (0, .1), (.5, -.75), (1.5, -.5), (9, .2)]) + tick,
                  seq(sec, [(19.8, .2), (20.2, -.6), (22.3, -.6), (22.55, 1.72), (33.6, 1.72), (34.2, 2.6), (47.9, 0), (48., -.25), (56.2, -.25), (56.5, .25), (56.8, -.1), (60, -.1)]))
    hx = np.where(race, seq(T, [(-6, 0), (-.35, -.12), (0, .20), (.3, .05), (9, .0)]), seq(sec, [(19.8, 0), (22.55, -.30), (26.8, -.30), (28.6, -.52), (33.6, -.5), (47.9, 0), (48, .42), (56.0, .42), (56.35, -.18), (57., -.1), (60, -.1)]))
    bl.curve(r['head'], 'rotation_euler', 2, F, hz)
    bl.curve(r['head'], 'rotation_euler', 0, F, hx)
    bl.curve(r['body'], 'rotation_euler', 0, F, np.where(race, seq(T, [(-6, 0), (-.35, -.05), (0, .10), (.25, 0), (9, 0)]), 0))
    bl.curve(r['key'], 'rotation_euler', 1, F, np.where(race, T * 5., np.where(sec < 47.9, 40.7, 40.7 + np.clip(sec - 56.0, 0, 9) * 4.)))
    # where he stands: his box, then wherever the baby and the wind leave him
    pos, R = [], []
    from .geo import mtx
    X0 = st.robot_X
    for f, t, q in zip(F, T, sec):
        if q >= 48.:
            X = FINAL_ROBOT
            j = .010 * sin(q * 60) * float(np.exp(-((q - 56.35) / .22) ** 2))
            pos.append(X[:3, 3] + A(j, 0, abs(j)))
            R.append(X[:3, :3])
        elif t < TC or t < film.sim.trel[film.sim.idx['robot']]:
            pos.append(X0[:3, 3])
            R.append(X0[:3, :3])
        else:
            p, m = film.sim.body('robot', t)
            pos.append(p - m @ A(0, 0, .74))
            R.append(m)
    bl.animate(st.robot_root, F, np.array(pos), np.array(R))
    flag_cloth(film, T, up, sec)


def flag_cloth(film, T, up, sec):
    st, F = film.st, film.F
    n = 6
    still = (sec > 23) & (sec < 47.9)
    ph = (np.where(still, 3.1, T) * 9.5) % tau / tau * n
    sp = np.clip(np.abs(np.gradient(up)) * 7.5, 0, 1)
    amp = np.where(still, .3, .55 + .45 * sp)
    for k in range(n):
        d = np.abs((ph - k + n / 2) % n - n / 2)
        bl.animate_key(st.flag, f'w{k}', F, np.clip(1 - d, 0, 1) * amp)
    bl.animate_key(st.flag, 'droop', F, np.where((sec > 48) & (sec < 56.4), .8, np.where(still, .55, np.clip(.25 - sp, 0, 1) * .6)))


def crowd(film):
    """Spectators hop through the race, flinch at the crash, then turn to stare at the waking baby."""
    F, T, sim = film.F, film.T, film.sim
    sec = F / 30.
    race = T < TC
    run = np.where(race, .35 + .65 * ramp(T, -.3, .3), 1 - ramp(sec, 19.9, 20.2))
    r = np.random.default_rng(5)
    for p in film.st.props.values():
        if p.kind != 'peg':
            continue
        ph, rate = p.info['phase'], p.info['rate']
        hop = np.clip(np.sin(T * rate * tau * .62 + ph), 0, 1) ** 1.3 * .15 * run
        X = p.X
        d0 = r.uniform(0, .18)
        flinch = np.where(race, 0, ramp(sec, 21.45 + d0, 21.6 + d0) * (1 - ramp(sec, 22.45 + d0, 22.7 + d0)))
        look = np.where(race, 0, ramp(sec, 22.4 + d0, 22.75 + d0))            # face the baby
        shiver = np.where((sec > 22.6) & ~race, .010 * np.sin(sec * 71 + ph * 9) * ramp(sec, 26.6, 28.), 0)
        want = np.arctan2(3.2 - X[1, 3], .1 - X[0, 3]) + pi / 2 - np.arctan2(X[1, 0], X[0, 0])
        want = (want + pi) % tau - pi
        tilt = .13 * np.sin(T * rate * tau * .31 + ph * 2) * run
        yaw = .22 * np.sin(T * 1.3 + ph) * run + want * look
        lean = -.30 * flinch - .16 * look
        pos = X[:3, 3] + np.outer(hop + .02 * flinch + np.abs(shiver), X[:3, 2])
        R = np.array([X[:3, :3] @ rot('z', b) @ rot('y', a) @ rot('x', c) for a, b, c in zip(tilt + shiver, yaw, lean)])
        film.put_sim(p, pos, R)
        sh = p.info.get('shock')
        if sh is not None:
            on = (sec > 21.4 + d0) & ~race
            for o, vis in ((p.obj, ~on), (sh, on)):
                bl.curve(o, 'hide_render', 0, F, np.where(vis, 0., 1.), interp='CONSTANT')


def flags(film):
    """Bunting stirs in the draught, then flies."""
    F, T = film.F, film.T
    for i, p in enumerate(film.st.flags):
        a = .16 * np.sin(T * 3.1 + i * .9) + .07 * np.sin(T * 7.3 + i * 1.7)
        R = np.array([p.X[:3, :3] @ rot('x', x) for x in a])
        film.put_sim(p, np.tile(p.X[:3, 3], (len(F), 1)), R)
    # strings are cut once their flags have gone
    t = FS(41.05)
    for k, p in film.st.props.items():
        if p.kind == 'string':
            cut = FS(30.62) if k in ('string_0', 'string_1') else t
            bl.curve(p.obj, 'hide_render', 0, F, np.where((T > cut) & (T > TC), 1., 0.), interp='CONSTANT')


def piano(film):
    """The button goes down, the keys run riot and the lights chase until the eyes open."""
    st, F, T = film.st, film.F, film.T
    sec = F / 30.
    tb = film.sim.t_button
    on = (sec >= tb) & (sec < 22.98)
    b = st.button
    fin = dict(film.dressing[-1][1])
    end = sec >= 48.

    def put(p, dz):
        pos, R = p.X[:3, 3] - np.outer(dz, [0, 0, 1.]), np.tile(p.X[:3, :3], (len(F), 1, 1))
        pos[end], R[end] = fin[p.name][:3, 3], fin[p.name][:3, :3]
        bl.animate(p.obj, F, pos, R)
    put(b, np.where(on, np.exp(-(sec - tb) * 5.) * .10 + .035, 0))
    for i, k in enumerate(st.keys):
        put(k, np.where(on, np.clip(np.sin((sec - tb) * 27. - i * .95), 0, 1) ** 2 * .055, 0))
    for u in st.bulbs:
        put(u, np.zeros(len(F)))
    for i, u in enumerate(st.bulbs):
        m = bl.MATS.get(f'bulb_{i}')
        node = m.node_tree.nodes['Principled BSDF']
        j = [s.name for s in node.inputs].index('Emission Strength')
        v = np.where(on, 1.5 + 11. * (np.sin((sec - tb) * 25 - i * 1.7) > .1), .12)
        bl.curve(m.node_tree, f'nodes["Principled BSDF"].inputs[{j}].default_value', 0, F, v, interp='CONSTANT', idname='NODETREE')
    # body bounces on its feet
    p = st.props['piano']
    k = np.where(on, np.abs(np.sin((sec - tb) * 21)) * .05 * np.exp(-(sec - tb) * .7), 0)
    w = np.where(on, np.sin((sec - tb) * 21) * .022, 0)
    R = np.array([p.X[:3, :3] @ rot('y', x) for x in w])
    pos = p.X[:3, 3] + np.outer(k, [0, 0, 1.])
    pos[end], R[end] = fin['piano'][:3, 3], fin['piano'][:3, :3]
    bl.animate(p.obj, F, pos, R)


def mobile(film):
    """The cot mobile turns lazily overhead."""
    F, T = film.F, film.T
    bl.curve(film.room['mobile'], 'rotation_euler', 2, F, np.array([film_time(f) for f in F]) * .16)
    for i, o in enumerate(film.room['hangers']):
        bl.curve(o, 'rotation_euler', 0, F, .05 * np.sin(F / 30. * 1.7 + i))


def film_time(f):
    return f / 30.
