"""Race choreography: distance-based spline traversal for four drivers.

A pace function S(T) advances along the circuit with section-dependent speed. Each car follows it
through its own gap and lane schedule, so overtakes are designed rather than emergent, while wheel
spin, steering, suspension, roll and pitch are all derived from the resulting motion.
"""
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d

from . import cars, track
from .geo import A, ramp, rot, unit
from .timeline import TC

DT = 1 / 240.
ORDER = ('red', 'blue', 'green', 'yellow')
HALF = {k: (1.02 * cars.SCALE, .47 * cars.SCALE) for k in ORDER}     # half length and width

# (pace distance S, gap behind the pace) per car; the pace car is imaginary
GAPS = dict(
    red=[(0, 0), (2.4, 0), (6, .10), (10, 1.0), (14, .75), (20, .30), (30, .0), (34, .45), (38, .75), (43, 1.75), (50, 1.4), (58, .9), (68, .0), (73, .0), (80, .0), (90, .35), (98, .0), (106, .45),
         (114, .0), (119, .25), (123, .12), (140, .1)],
    blue=[(0, 0), (2.4, 0), (6, .30), (10, .0), (14, .0), (20, .0), (30, .55), (34, .40), (38, .0), (43, .0), (50, .0), (58, .0), (68, 1.75), (73, 1.9), (80, 1.2), (90, .0), (98, .4), (106, .0),
          (114, .45), (119, .0), (123, .0), (140, .0)],
    green=[(0, 1.24), (2.4, 1.24), (6, 1.60), (9, 1.75), (12, 2.9), (15, 4.3), (20, 5.0), (30, 5.2), (36, 4.2), (43, 3.7), (50, 4.4), (60, 6.0), (75, 7.4), (90, 8.4), (105, 9.4), (118, 10.8), (122, 11.7), (125.4, 13.5), (140, 28.1)],
    yellow=[(0, 1.24), (2.4, 1.24), (6, 2.10), (9, 3.0), (12, 3.05), (15, 3.0), (20, 3.1), (30, 3.3), (36, 5.4), (43, 5.9), (50, 7.6), (60, 14.5), (75, 23.), (90, 32.), (105, 39.6), (118, 46.6), (122, 48.4), (125.4, 51.3), (140, 65.9)])
LANES = dict(
    red=[(0, .345), (9, .345), (14, .33), (24, .30), (30, .33), (40, .33), (47, .30), (68, .33), (74, -.33), (92, -.32), (104, -.33), (113, -.33), (121, -.32), (124, -.36), (140, -.36)],
    blue=[(0, -.345), (9, -.345), (14, -.30), (24, -.33), (30, -.33), (40, -.33), (47, -.30), (68, -.33), (75, -.33), (81, .33), (92, .33), (104, .32), (113, .33), (121, .34), (124, .20), (140, .2)],
    green=[(0, .345), (9, .345), (20, .33), (30, .33), (43, .30), (47, .28), (60, .1), (80, .30), (95, -.25), (108, .05), (140, .0)],
    yellow=[(0, -.345), (9, -.33), (20, -.33), (30, -.33), (43, -.30), (52, -.28), (62, .05), (75, .20), (140, .1)])


def pace_speed(P):
    """Target speed along the circuit from section type and curvature."""
    v = np.full(len(P.s), 17.2)
    for names, val in ((('start',), 15.5), (('turn1', 'turn2'), 16.6), (('loop',), 16.8), (('ramp',), 19.), (('bridge',), 17.5), (('turn4',), 15.4), (('climb',), 14.6),
                       (('turn5',), 14.), (('head',), 17.4), (('helix',), 16.), (('side',), 17.), (('turn6',), 14.8), (('belly',), 14.), (('turn7',), 13.2), (('lane',), 15.5), (('turn8',), 13.6), (('finish',), 16.)):
        v[np.isin(P.tag, names)] = val
    a, b = P.rng('loop')
    ph = np.clip((P.s - a) / (b - a), 0, 1)
    v = np.where(P.tag == 'loop', 18.2 - 4.4 * np.sin(ph * np.pi) ** 2, v)
    v = gaussian_filter1d(v, 28)
    # free flight: constant horizontal speed on the authored parabola
    vx = np.sqrt(track.G / (2 * P.k))
    hx = np.linalg.norm(P.T[:, :2], axis=1)
    return np.where(P.air, np.minimum(vx / np.maximum(hx, .3), 24.), v)


class Race:
    """Dense samples of every car's state over story time [T0, T1]."""

    def __init__(self, P, lift=None, T0=-6., T1=TC + .02):
        self.P = P
        self.lift = lift            # callable (s, T) -> vertical displacement from breathing
        v = pace_speed(P)
        self.T = np.arange(T0, T1 + DT, DT)
        S = np.zeros(len(self.T))
        s0 = track.S_START - .12 - HALF['red'][0]
        s, vel = s0, 0.
        for i, t in enumerate(self.T):
            S[i] = s
            if t < .06:
                continue
            tgt = np.interp(s, P.s, v)
            acc = np.clip((tgt - vel) * 9., -60., 17.5 + 4 * np.exp(-t * 3))
            vel = max(vel + acc * DT, 0)
            s = min(s + vel * DT, P.length - .1)
        self.S = S
        self.cars = {}
        for k in ORDER:
            self.cars[k] = self._car(k, s0)

    def _car(self, k, s0):
        P, T = self.P, self.T
        g = PchipInterpolator(*np.array(GAPS[k], float).T)
        d = PchipInterpolator(*np.array(LANES[k], float).T)
        s = self.S - g(self.S)
        # individual reaction time off the line
        react = dict(red=.0, blue=.035, green=.06, yellow=.11)[k]
        n = int(react / DT)
        if n:
            w = 1 - ramp(T, .5, 1.6)
            s = s * (1 - w) + np.concatenate([np.full(n, s[0]), s[:-n]]) * w
        s = np.maximum.accumulate(s)
        lat = d(np.maximum(self.S, 0))
        lat = gaussian_filter1d(lat, 12)
        v = gaussian_filter1d(np.gradient(s, DT), 6)
        a = gaussian_filter1d(np.gradient(v, DT), 14)
        return dict(s=s, lat=lat, v=v, a=a, **self._ride(k, s, lat, v, a))

    def _ride(self, k, s, lat, v, a):
        """Chassis pose, suspension and wheels from the path-relative motion."""
        P, T = self.P, self.T
        rng = np.random.default_rng(ORDER.index(k) + 5)
        pos, t, l, n = P.at(s)
        lift = np.zeros(len(s)) if self.lift is None else self.lift(s, T)
        air = P.scalar(P.air.astype(float), s)
        a0, a1 = P.rng('jump')
        u = np.clip((s - a0) / (a1 - a0), 0, 1)
        hop = dict(red=.16, blue=.05, green=.12, yellow=.34)[k] * 4 * u * (1 - u)
        yaw = np.arctan2(gaussian_filter1d(np.gradient(lat, DT), 10), np.maximum(v, 3.))
        curv = P.scalar(P.curv, s)
        vert = P.scalar(P.vert, s)
        # joints click under the wheels
        phase = np.interp(s, [0, P.length], [0, P.length / 1.62])
        tick = np.exp(-((phase % 1.) / .07) ** 2) * np.clip(v / 15, 0, 1.2) * (1 - air)
        idle = np.where(T < 0, 1., np.exp(-np.clip(T, 0, 9) * 3))
        shake = idle * (.55 * np.sin(T * 118 + rng.random() * 6) + .45 * np.sin(T * 171 + 2)) * np.where(T < .1, ramp(T, -4.2, -.3) * .8 + .25, 1.)
        rough = gaussian_filter1d(rng.normal(0, 1, len(T)), 5) * 3.
        comp = np.clip(vert * v * v / track.G, -1.2, 3.2) * (1 - air) - air * .8
        # landing: spring back after touchdown
        land = T[np.argmax(s > a1)] if (s > a1).any() else 99.
        dt = np.clip(T - land, 0, None)
        bounce = np.where(dt > 0, np.exp(-dt * 9.) * np.sin(dt * 34.), 0) * (1.6 if k == 'yellow' else 1.1)
        z = -.014 * gaussian_filter1d(comp, 6) + .0045 * tick + .0022 * shake + .0016 * rough * np.clip(v / 12, 0, 1) * (1 - air) - .030 * bounce
        lataccel = np.clip(curv * v * v / track.G - np.sin(P.scalar(P.bank, s)) * np.sign(curv), -2.5, 2.5)
        roll = gaussian_filter1d(lataccel, 10) * .045 - .10 * np.gradient(yaw, DT) * .05 + .006 * shake
        pitch = np.clip(gaussian_filter1d(a, 10) / 60., -1, 1) * -.075 * (1 - air) + .010 * tick - .05 * bounce
        nose = np.zeros(len(s))
        if k in ('red', 'yellow'):                                           # front end lifts on launch
            nose = -.055 * np.exp(-((T - .28) / .20) ** 2)
        # in the air the car lags the arc, then the nose drops
        tz = np.arcsin(np.clip(t[:, 2], -1, 1))
        lag = (.24 * (u - .5) * -1 + dict(red=.05, blue=-.02, green=.09, yellow=-.10)[k]) * air
        twist = air * np.sin(u * np.pi) * dict(red=.10, blue=-.07, green=-.16, yellow=.30)[k]
        p = pos + l * lat[:, None] + n * (hop + .0)[:, None] + np.outer(lift, [0, 0, 1.])
        if self.lift is not None:                                            # tilt with the heaving blanket
            e = .30
            dl = (self.lift(s + e, T) - self.lift(s - e, T)) / (2 * e)
            t = unit(t + np.outer(dl, [0, 0, 1.]))
            n = unit(n - t * (n * t).sum(1, keepdims=True))
            l = np.cross(n, t)
        c, q = np.cos(yaw)[:, None], np.sin(yaw)[:, None]
        t, l = t * c + l * q, l * c - t * q
        ct, st = np.cos(lag)[:, None], np.sin(lag)[:, None]
        t, n = t * ct + n * st, n * ct - t * st
        ct, st = np.cos(twist)[:, None], np.sin(twist)[:, None]
        l, n = l * ct + n * st, n * ct - l * st
        R = np.stack([t, l, n], 2)
        steer = np.clip(np.arctan(1.22 * cars.SCALE * curv) * 1.5 + yaw * .9, -.5, .5) + .03 * shake * idle
        droop = air * .030
        return dict(p=p, R=R, bz=z, roll=roll, pitch=pitch + nose, steer=gaussian_filter1d(steer, 8), dist=s, droop=gaussian_filter1d(droop, 8), air=air)

    def state(self, k, T):
        """Interpolated state of car k at story time T (scalar)."""
        c = self.cars[k]
        x = np.clip((T - self.T[0]) / DT, 0, len(self.T) - 1.001)
        i = int(x)
        f = x - i
        o = {}
        for n in ('s', 'lat', 'v', 'bz', 'roll', 'pitch', 'steer', 'dist', 'droop', 'air'):
            o[n] = c[n][i] * (1 - f) + c[n][i + 1] * f
        o['p'] = c['p'][i] * (1 - f) + c['p'][i + 1] * f
        R = c['R'][i] * (1 - f) + c['R'][i + 1] * f
        x, y = unit(R[:, 0]), R[:, 1]
        z = unit(np.cross(x, y))
        o['R'] = np.stack([x, np.cross(z, x), z], 1)
        return o

    def when(self, s, k=None):
        """Story time at which the pace (or car k) reaches arc length s."""
        a = self.S if k is None else self.cars[k]['s']
        return float(self.T[np.argmax(a >= s)])


def validate(r):
    """Closest approach between any two cars while racing, measured between oriented footprints."""
    worst = (9., None)
    idx = np.arange(0, len(r.T), 6)
    for i, a in enumerate(ORDER):
        for b in ORDER[i + 1:]:
            A_, B_ = r.cars[a], r.cars[b]
            d = B_['p'][idx] - A_['p'][idx]
            lon = np.abs((d * A_['R'][idx][:, :, 0]).sum(1)) - HALF[a][0] - HALF[b][0]
            lat = np.abs((d * A_['R'][idx][:, :, 1]).sum(1)) - HALF[a][1] - HALF[b][1]
            ver = np.abs((d * A_['R'][idx][:, :, 2]).sum(1)) - .40
            gap = np.maximum(np.maximum(lon, lat), ver)
            j = gap.argmin()
            if gap[j] < worst[0]:
                worst = (float(gap[j]), (a, b, round(float(r.T[idx][j]), 2), round(float(A_['s'][idx][j]), 1)))
    return worst
