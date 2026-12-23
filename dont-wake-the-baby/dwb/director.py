"""Camera director: every shot owns an independent path, lens, focus and handling.

A shot function receives (u, T, f, X) - normalised shot time, story time, film frame and the world
query object - and returns dict(eye, at, lens, focus, fstop, roll, up). Lenses are 36 mm full-frame
equivalents. fstop is in scene scale (1 unit = 10 cm), so 1.0 here is a real aperture around f/10
on a miniature set.
"""
from math import cos, pi, sin

import numpy as np

from .geo import A, lerp, ramp, rot, smooth01, unit


def ease(u, p=2.2):
    u = np.clip(u, 0, 1)
    return u ** p / (u ** p + (1 - u) ** p)


def path(pts, u):
    """Catmull-Rom through waypoints at u in [0, 1]."""
    P = np.asarray(pts, float)
    P = np.concatenate([2 * P[:1] - P[1:2], P, 2 * P[-1:] - P[-2:-1]])
    n = len(P) - 3
    x = np.clip(u, 0, 1) * n
    i = min(int(x), n - 1)
    t = x - i
    a, b, c, d = P[i:i + 4]
    return .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)


def shake(f, amp, speed=1., seed=0):
    """Band-limited hand-held noise in three axes."""
    t = f / 30. * speed
    s = seed * 7.13
    return amp * A(sin(t * 9.1 + s) + .6 * sin(t * 17.3 + s * 2), sin(t * 8.3 + 1.7 + s) + .6 * sin(t * 19.1 + s), sin(t * 10.7 + .6 + s) + .6 * sin(t * 15.7 + 2 * s)) / 1.6


def cam(eye, at, lens, focus=None, fstop=None, roll=0., up=(0, 0, 1)):
    eye, at = np.asarray(eye, float), np.asarray(at, float)
    if focus is None:
        focus = np.linalg.norm(at - eye)
    elif np.ndim(focus):
        focus = np.linalg.norm(np.asarray(focus, float) - eye)
    return dict(eye=eye, at=at, lens=lens, focus=float(focus), fstop=fstop or 1.6, roll=roll, up=np.asarray(up, float))


# ---------------------------------------------------------------- act one

def s01(u, T, f, X):
    """From the whole nursery, down over the circuit, to four cars on a grid beside a sleeping giant."""
    e = ease(u, 2.0)
    eye = path([(10.8, -21.5, 11.2), (5.6, -18.8, 8.9), (-2.0, -12.4, 5.9), (-4.4, -3.6, 2.5)], e)
    at = path([(-.8, 1.2, 1.6), (-.9, 1.6, 1.7), (-2.2, 2.6, 1.7), (-3.7, 3.8, 1.6)], ease(u, 1.7))
    return cam(eye, at, lerp(27, 26, e), fstop=lerp(3.0, 1.5, e), focus=lerp(23., 7., e), roll=-2.0 * sin(u * pi))


def s02(u, T, f, X):
    e = smooth01(u)
    eye = lerp(A(-5.02, .55, 1.20), A(-5.20, 1.08, 1.02), e) + shake(f, .006, 1.6)
    return cam(eye, A(-5.74, 3.25, .96), 25, fstop=1.0, focus=lerp(2.1, 1.60, e), roll=2.0)


def s03(u, T, f, X):
    e = smooth01(u)
    r = X.robot_pos()
    eye = lerp(A(-5.55, -1.85, 1.35), A(-5.42, -1.55, 1.42), e)
    at = r + A(.32, 0, 1.02 + .10 * e)
    return cam(eye, at, 42, fstop=.55, focus=r + A(0, 0, 1.))


# ---------------------------------------------------------------- the race

def s04(u, T, f, X):
    """Low beside the rail: the pack comes at the lens, then the camera whips after it."""
    eye = A(-4.80, -1.55, .98)
    p = .5 * X.car('red', T)['p'] + .5 * X.car('blue', T)['p']
    q = .5 * X.car('red', T - .045)['p'] + .5 * X.car('blue', T - .045)['p']
    at = q + A(-.05, 0, .16)
    kick = np.exp(-((T - .74) / .10) ** 2)
    return cam(eye + shake(f, .010 + .030 * kick, 2.4, 1), at, 21, fstop=1.2, focus=max(np.linalg.norm(p - eye), .8), roll=lerp(-3, 6, ramp(T, .5, .95)))


def s05(u, T, f, X):
    """Bumper rig on the yellow car, just ahead of its windscreen."""
    c = X.car('yellow', T)
    k = X.car('yellow', T + .055)
    R, s = c['R'], X.scale
    eye = c['p'] + R @ (A(.285, .0, .655) * s) + R[:, 2] * c['bz'] * 1.6
    ahead = eye + R[:, 0] * 2. - R[:, 2] * .34
    chase = .5 * (X.car('red', T)['p'] + X.car('blue', T)['p'])
    a, b = X.P.rng('loop')
    w = ramp(c['s'], a - 2.6, a + .6) * (1 - ramp(c['s'], b - 2.2, b - .2))        # in the loop, look up along the curve
    d = lerp(unit(ahead - eye), unit(chase - eye), .30 + .42 * w)
    up = unit(R[:, 2] * .82 + k['R'][:, 2] * .18)
    return cam(eye + R[:, 2] * .0035 * sin(T * 190.) + R[:, 1] * .003 * sin(T * 143.), eye + d * 3., lerp(18, 16.5, w), fstop=9., focus=1.6, up=up)


def s06(u, T, f, X):
    """The leap: four cars cross the sleeping face."""
    eye = lerp(A(-.10, -6.42, 2.02), A(-.95, -6.30, 2.30), smooth01(u))
    lead = np.mean([X.car(k, T)['p'] for k in ('red', 'blue')], 0)
    tail = X.car('yellow', T)['p']
    w = ramp(u, .45, .85)
    x = lerp(lead[0], tail[0], w)
    at = A(np.clip(x, -1.35, 1.25) * .62 - .15, -3.2, lerp(3.02, 2.95, u))
    fc = A(np.clip(x, -2.3, 2.3), -3.2, 2.7)
    return cam(eye, at, 30, fstop=.95, focus=lerp(np.linalg.norm(fc - eye), 4.2, .3), roll=lerp(4, -4, smooth01(u)))


def s07(u, T, f, X):
    """Between the headboard and the wall at axle height, with a very long drop to the pillow."""
    a, b = X.car('red', T), X.car('blue', T)
    s = lerp(a['s'], b['s'], .42) + lerp(.62, -.30, smooth01(u))
    p, t, l, n = X.track(s)
    eye = p + l * lerp(1.62, 1.44, smooth01(u)) + n * lerp(.42, .34, u)
    at = lerp(a['p'], b['p'], lerp(.30, .60, u)) + n * .10 - t * lerp(.10, -.05, u)
    near = max((a, b), key=lambda c: (c['p'] - p) @ l)
    return cam(eye + shake(f, .006, 2.6, 2), at, 30, fstop=.80, focus=near['p'] + l * .2, roll=lerp(-2.5, 2.5, u))


def s08(u, T, f, X):
    """Rise off the dresser until the whole circuit wraps around the baby."""
    e = ease(u, 1.9)
    eye = path([(-13.2, -3.6, 6.2), (-10.2, -7.6, 10.6), (-3.6, -10.6, 15.2), (1.6, -9.4, 17.4)], e)
    lead = X.car('green', T)['p']
    at = lerp(lead * .75 + A(-.6, .6, .4), A(-.7, .5, .6), smooth01(u * 1.25))
    return cam(eye, at, lerp(30, 27, e), fstop=3.0, focus=np.linalg.norm(at - eye), roll=lerp(-9, 2, e))


def s09(u, T, f, X):
    """Chase the green car down the spiral, leaning with the banking."""
    c = X.car('green', T)
    s = c['s'] - lerp(2.05, 1.55, smooth01(u))
    p, t, l, n = X.track(s)
    eye = p + n * lerp(.62, .50, u) + l * .10
    k = X.car('green', T + .07)
    q, *_ = X.track(c['s'] + 1.5)
    at = lerp(k['p'], q, .40) + n * .10
    return cam(eye + shake(f, .010, 2.6, 3), at, 26, fstop=1.3, focus=c['p'], up=unit(n * .72 + A(0, 0, .5)))


def s10(u, T, f, X):
    """Beside the track as the belly swells: cars burst over the crest beneath a mountainous cheek."""
    eye = lerp(A(-3.55, -.95, 2.10), A(-3.05, -1.30, 1.78), smooth01(u))
    crest = X.belly_point(0., T)
    c = X.car('red', T)['p']
    w = ramp(-c[0], -1.8, 1.9) * .62 * (1 - ramp(T, 7.36, 7.70))   # stay with the scenery, swing with the cars, settle
    at = lerp(crest + A(.15, 1.05, .10), c + A(0, .25, .15), w)
    return cam(eye + shake(f, .008, 1.6, 4), at, 27, fstop=1.15, focus=lerp(np.linalg.norm(crest - eye), np.linalg.norm(c - eye), .75), roll=-3)


def s11(u, T, f, X):
    """Held breath: the face stays sharp while rivals smear past in front of it."""
    m = X.head(T)
    eye = lerp(A(3.35, -1.55, 3.55), A(3.10, -1.20, 3.50), u)
    return cam(eye, m + A(.10, -.25, -.12), 62, fstop=.55, focus=m + A(.1, -1.05, .2))


def s12(u, T, f, X):
    """Backing away from the leaders into the last corner."""
    a, b = X.car('red', T), X.car('blue', T)
    s = max(a['s'], b['s']) + lerp(2.15, 1.45, smooth01(u))
    p, t, l, n = X.track(min(s, X.P.length - .3))
    eye = p + n * .34 + l * .06
    at = .5 * (a['p'] + b['p']) + n * .15 + t * .1
    return cam(eye + shake(f, .012 + .016 * u, 2.8, 5), at, 25, fstop=1.0, focus=.5 * (a['p'] + b['p']) + t * .4, roll=lerp(-4, 3, u), up=unit(n + A(0, 0, .6)))


# ---------------------------------------------------------------- the mistake

def _jolt(sec, t, amp, decay=6., f=0):
    d = sec - t
    return shake(f, amp * np.exp(-d * decay), 4.5, 7) if d > 0 else A(0, 0, 0)


def s13(u, T, f, X):
    """Contact, sparks, and the tower begins to sway; the sleeper is still in frame."""
    s = f / 30.
    eye = lerp(A(-2.55, -9.05, 1.62), A(-2.15, -8.75, 1.72), smooth01(u))
    at = lerp(A(-.75, -6.2, 1.0), A(.0, -6.75, 1.95), ramp(u, .15, .8))
    return cam(eye + _jolt(s, 20.0, .09, 5., f), at, 28, fstop=1.5, focus=A(-.3, -6.7, 1.), roll=lerp(-2, 5, u))


def s14(u, T, f, X):
    """From the piano's own level: a block falls out of the sky on to the button."""
    s = f / 30.
    hit = X.sim.t_button
    e = smooth01(u)
    eye = lerp(A(3.92, -7.86, 1.50), A(3.66, -7.98, 1.42), e)
    fall = X.sim.prop_matrix('tower_4', T)[:3, 3] if s > hit else X.sim.tower_pose('tower_4', s)[:3, 3]
    at = lerp(fall + A(.1, .45, .0), A(2.36, -7.16, 1.00), ramp(s, 20.95, hit - .02))
    return cam(eye + _jolt(s, hit, .07, 4., f), at, 20, fstop=1.7, focus=np.linalg.norm(at - eye), roll=lerp(-5, 3, e))


def s15(u, T, f, X):
    """Bleachers full of dread, lit by the chasing bulbs."""
    eye = lerp(A(-1.35, -6.55, 1.42), A(-1.10, -6.15, 1.30), smooth01(u))
    return cam(eye + shake(f, .010, 3.2, 6), A(-.98, -4.0, .90), 35, fstop=1.0, focus=A(-.95, -4.35, .8), roll=2)


# ---------------------------------------------------------------- awakening

def s16(u, T, f, X):
    """One hundred millimetres and total silence."""
    e = X.eye(T, 1)
    W = X.pose(T)[1]['head']
    fwd, up, side = -W[:3, 1], W[:3, 2], W[:3, 0]
    d = unit(fwd * 1. + side * .30 + up * -.02)
    eye = e + d * lerp(3.05, 2.55, smooth01(u))
    at = e + side * lerp(-.13, -.02, smooth01(u)) + up * lerp(.035, .0, u)
    return cam(eye, at, 100, fstop=.95, focus=np.linalg.norm(eye - e) - .30, up=unit(up + side * .10))


def s17(u, T, f, X):
    """What the baby sees: a room full of toys caught in the act."""
    e = smooth01(u)
    eye = lerp(A(-2.25, .52, 2.42), A(-2.62, .66, 2.28), e)
    r = X.robot_pos()
    return cam(eye, lerp(A(-5.3, 1.72, 1.74), A(-5.3, 1.78, 1.78), e), 33, fstop=.75, focus=lerp(np.linalg.norm(r + A(0, 0, 1.2) - eye), np.linalg.norm(A(-8.3, 2.5, 1.9) - eye), ramp(u, .45, .8)))


def s18(u, T, f, X):
    """Track level: a face climbs over the horizon."""
    h = X.head(T)
    e = smooth01(u)
    eye = lerp(A(-1.25, -2.62, .50), A(-1.45, -3.0, .44), e)
    at = lerp(A(-.15, 2.4, 2.35), h + A(-.25, 0, -.75), .35 + .55 * e)
    return cam(eye + shake(f, .012 * ramp(u, .1, .5), 3.4, 8), at, 20, fstop=2.2, focus=np.linalg.norm(h - eye), roll=lerp(1, -2.5, e))


# ---------------------------------------------------------------- earthquake

def s19(u, T, f, X):
    """Arms go up like cranes; a fist finds the spiral."""
    s = f / 30.
    e = smooth01(u)
    eye = lerp(A(-3.1, -4.9, 3.35), A(-3.7, -4.3, 4.35), e)
    at = lerp(A(.35, 3.0, 3.7), A(1.55, 3.9, 4.0), ramp(u, .25, .75))
    return cam(eye + _jolt(s, 30.36, .13, 3.2, f) + shake(f, .012, 2.4, 9), at, 29, fstop=2.0, focus=X.head(T), roll=lerp(-1, 4, e))


_CHASE = np.array([   # film second, eye x, y, z
    (32.45, 6.9, 2.9, 5.7), (33.05, 6.35, 1.9, 5.0), (33.7, 5.9, .65, 3.7), (34.25, 6.15, .35, 2.80), (34.72, 5.25, .80, 2.70), (35.1, 3.2, -1.3, 3.05), (35.5, .5, -3.2, 2.85),
    (35.9, -1.45, -6.2, 2.55), (36.3, -2.70, -6.95, 1.65), (36.8, -2.85, -7.30, 1.28), (37.3, -2.50, -7.55, 1.08)])


def s20(u, T, f, X):
    """One continuous take with the fleeing yellow car.

    The camera backs away along the headboard while the track falls behind him, cranes out as he
    drops into the spiral and clears the gap, falls in behind him over the heaving blanket, then
    swings under the leap with the waking giant filling the frame, and is waiting when he lands.
    """
    from scipy.interpolate import CubicSpline
    s = f / 30.
    c = X.sim.yellow.state(s)
    P = X.P
    p, t, l, n = X.track(min(c['s'] + 2.55, P.length - .5))
    lead = p + n * .62 - l * .30
    global _CS
    try:
        _CS
    except NameError:
        _CS = CubicSpline(_CHASE[:, 0], _CHASE[:, 1:], bc_type='natural')
    w = smooth01((s - 31.85) / .72)
    eye = lerp(lead, _CS(max(s, 32.2)), w) + A(0, 0, .5 * sin(pi * w))
    q = X.track(min(c['s'] + 1.4, P.length))[0]
    drive = c['p'] + (q - c['p']) * .22 + A(0, 0, .18)
    face = X.head(T)
    k = ramp(s, 34.95, 35.25) * (1 - ramp(s, 35.75, 36.05))
    at = lerp(drive if not c['air'] or s < 35 else c['p'], lerp(c['p'], face, .42), k)
    j = .012 + .030 * np.exp(-((s - 35.1) / .16) ** 2) + .05 * np.exp(-((s - 36.02) / .10) ** 2)
    lens = np.interp(s, [31.2, 32.0, 32.7, 33.5, 34.3, 35.0, 35.5, 36.1, 37.2], [24, 24, 28, 30, 25, 23, 23, 25, 30])
    return cam(eye + shake(f, j, 3.0, 10), at, lens, fstop=2.2, focus=c['p'], roll=5 * sin((s - 31.2) * 1.4) * ramp(s, 31.2, 32.))


def s21(u, T, f, X):
    """The little car stops short of the line; the camera backs away until we see what it has not."""
    c = X.car('yellow', T)['p']
    h = X.head(T)
    e = smooth01(u)
    eye = lerp(A(-1.62, -7.80, 1.26), A(-.92, -8.42, 1.50), e)
    p, q = unit(c + A(.32, 0, .42) - eye), unit(h + A(0, 0, .10) - eye)
    at = eye + unit(lerp(p, q, lerp(.06, .36, ramp(u, .10, .78)))) * 4.
    w = ramp(u, .48, .78)
    return cam(eye, at, lerp(31, 26, e), fstop=.85, focus=lerp(np.linalg.norm(c - eye) - .15, np.linalg.norm(h - eye) - 1., w), roll=lerp(-3., 0, e))


# ---------------------------------------------------------------- hurricane

def s22(u, T, f, X):
    """Fifty millimetres on the deepest breath in the world."""
    s = f / 30.
    m, d = X.mouth(T)
    h = X.head(T)
    eye = lerp(A(.95, -3.75, 3.55), A(.55, -2.95, 3.45), ease(u, 1.8))
    return cam(eye + shake(f, .022 * ramp(s, 40.4, 40.9), 4.2, 11), h + A(-.04, -.4, -.10), 50, fstop=1.1, focus=np.linalg.norm(h - eye) - 1.05, roll=lerp(-1.5, 1.5, u))


def s23(u, T, f, X):
    """Over the shoulder of the storm."""
    e = smooth01(u)
    eye = lerp(A(-3.0, 8.3, 7.0), A(-3.7, 9.1, 7.7), e)
    return cam(eye + shake(f, .022, 4.0, 12), lerp(A(.75, -3.6, 1.7), A(.4, -5.2, 1.6), e), 24, fstop=2.6, focus=11., roll=lerp(3, -3, e))


def s24(u, T, f, X):
    """Around the weightless car while the yawn hangs open behind it."""
    c = X.car('yellow', T)['p']
    m, _ = X.mouth(T)
    e = smooth01(u)
    a = np.radians(lerp(-33, 31, e * .75 + u * .25))
    # from below and far enough back that the whole car floats clear above the face
    eye = c + lerp(3.5, 3.0, e) * A(sin(a), -cos(a), lerp(-.34, -.24, u))
    r = np.linalg.norm(c - eye)
    at = eye + unit(lerp(unit(c - eye), unit(m + A(0, 0, .12) - eye), .45)) * r
    return cam(eye, at, 28, fstop=.95, focus=r - .18, roll=lerp(-6, 5, e))


def s25(u, T, f, X):
    """A short, heartbroken wail."""
    h = X.head(T)
    eye = lerp(A(-1.55, -4.10, 3.95), A(-1.40, -3.75, 3.98), u)
    return cam(eye + shake(f, .008, 2., 13), h + A(.0, -.3, -.16), 62, fstop=1.0, focus=np.linalg.norm(h - eye) - 1.0)


# ---------------------------------------------------------------- payoff

def s26(u, T, f, X):
    """Quiet returns to the same room."""
    e = smooth01(u)
    eye = lerp(A(9.0, -17.6, 8.6), A(7.3, -15.6, 7.5), e)
    return cam(eye, lerp(A(-.7, .1, 1.5), A(-.6, .5, 1.6), e), 30, fstop=3.0, focus=16., roll=0)


def s27(u, T, f, X):
    """Three good wheels and a wobble: the last car running takes the flag."""
    c = X.car('yellow', T)['p']
    e = smooth01(u)
    eye = lerp(A(3.95, -8.05, 1.62), A(4.15, -8.15, 1.50), e)
    at = lerp(A(-.35, -5.0, 1.10), c + A(.45, .75, .42), .30 + .50 * ramp(u, .10, .80))
    return cam(eye, at, 33, fstop=.85, focus=np.linalg.norm(c - eye) - .25)


def s28(u, T, f, X):
    """The referee makes it official."""
    e = smooth01(u)
    eye = lerp(A(4.80, -8.45, 1.55), A(4.60, -8.20, 1.48), e)
    r = X.finale_robot + A(0, 0, .95)
    c = X.car('yellow', T)['p']
    at = lerp(r, c + A(0, 0, .3), .30) + A(.12, .55, .10 + .16 * ramp(u, .3, .6))
    return cam(eye, at, 37, fstop=.75, focus=lerp(np.linalg.norm(c - eye), np.linalg.norm(r - eye), ramp(u, .10, .32)))


SHOT_FN = {k[1:]: v for k, v in list(globals().items()) if k.startswith('s') and k[1:].isdigit()}


def solve(shot, f, T, X):
    """Camera matrix (4x4) and lens data for one film frame."""
    fn = SHOT_FN.get(shot.name[:2])
    u = shot.u(f)
    if fn is None:
        return None
    c = fn(u, T, f, X)
    d = unit(c['at'] - c['eye'])
    r = np.cross(d, c['up'])
    r = unit(r)
    up = np.cross(r, d)
    a = np.radians(c['roll'])
    r, up = r * cos(a) + up * sin(a), up * cos(a) - r * sin(a)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = r, up, -d, c['eye']
    return m, c
