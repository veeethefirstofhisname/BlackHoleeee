"""The baby's acting: key poses, timing and the per-frame solve."""
from math import cos, pi, sin

import numpy as np

from . import babybody as B
from . import layout as L
from .geo import A, lerp, mtx, rot

D = pi / 180

# A pose is a flat dict of controls. Angles are degrees, hand targets are world positions.
SLEEP = dict(
    px=L.BABY[0], py=L.BABY[1], pz=L.BABY[2], recline=L.RECLINE, spine=4., chest=5., twist=0., lean=0.,
    neckP=10., neckY=0., headP=16., headY=-20., headR=-9.,
    hlx=2.55, hly=3.70, hlz=1.05, plx=1.0, ply=.3, plz=-.55, flx=.35, fly=-.95, flz=-.14, ulx=.25, uly=.0, ulz=1.,
    hrx=-2.12, hry=5.95, hrz=1.92, prx=-1., pry=-.35, prz=-.35, frx=.12, fry=.72, frz=.55, urx=.15, ury=-.65, urz=.8,
    curlL=.34, curlR=.55, spreadL=.35, spreadR=.2,
    kneeL=38., outL=26., shinL=62., kneeR=30., outR=32., shinR=70., footL=20., footR=20.)

SIT = dict(SLEEP, recline=49., spine=10., chest=8., py=L.BABY[1] + .10, neckP=6., headP=10., headY=0., headR=0.)
KICK = {'L': dict(SLEEP, kneeL=78., outL=14., shinL=66.), 'R': dict(SLEEP, kneeR=76., outR=16., shinR=60.)}


def blend(a, b, t):
    return {k: lerp(a[k], b[k], t) for k in a}


def body_matrices(p):
    """World matrices of all bones for one pose."""
    root = mtx(rot('z', p['twist'] * D) @ rot('x', -(90 - p['recline']) * D) @ rot('y', p['lean'] * D), (p['px'], p['py'], p['pz']))
    R = {'spine': rot('x', p['spine'] * D), 'chest': rot('x', p['chest'] * D),
         'neck': rot('z', p['neckY'] * D) @ rot('x', p['neckP'] * D),
         'head': rot('z', p['headY'] * D) @ rot('x', p['headP'] * D) @ rot('y', p['headR'] * D)}
    for s, k in (('L', 1), ('R', -1)):
        R['thigh.' + s] = rot('z', k * p['out' + s] * D) @ rot('x', -p['knee' + s] * D)
        R['shin.' + s] = rot('x', p['shin' + s] * D)
        R['foot.' + s] = rot('x', p['foot' + s] * D)
    W = B.fk(root, R)
    for s, c in (('L', 'l'), ('R', 'r')):
        g = lambda n: A(p[n + c + 'x'], p[n + c + 'y'], p[n + c + 'z'])
        r, _ = B.arm_ik(W, s, g('h'), g('p'), g('f'), g('u'))
        R.update(r)
        R.update(B.finger_rot(s, p['curl' + s], p['spread' + s]))
    return B.fk(root, R)


# ---------------------------------------------------------------- timing

from scipy.interpolate import PchipInterpolator  # noqa: E402

from .geo import ramp, smooth01  # noqa: E402
from .timeline import TC, film_to_story  # noqa: E402


class Chan:
    """Keyframe channel in film seconds, evaluated in story time with monotone easing."""

    def __init__(self, *keys):
        k = np.array(keys, float)
        self.v = k[:, 1]
        t = np.array([film_to_story(x) for x in k[:, 0]])
        # sampled once at 240 Hz; lookups during baking are then a plain interpolation
        self.x = np.append(np.arange(t[0], t[-1], 1 / 240.), t[-1])
        self.y = PchipInterpolator(t, self.v)(self.x) if len(k) > 1 else np.full(len(self.x), self.v[0])

    def __call__(self, T):
        return np.interp(T, self.x, self.y)


def pulse(T, t, w):
    """Smooth bump centred on film second t."""
    return np.exp(-((np.asarray(T, float) - film_to_story(t)) / w) ** 2)


C = Chan
# body: the sit-up leads with the chest, the head follows, then settles past the mark and back
BODY = dict(
    rise=C((26.3, 0), (27.0, .10), (28.3, 1.04), (28.9, 1.0), (29.6, 1.02), (30.4, 1.16), (33., 1.13), (36.4, 1.02), (38.2, .98), (39.5, 1.12), (40.3, 1.06), (41.2, .98), (46.2, 1.), (47.0, 1.05), (48.2, .95),
           (49.0, .82), (51.0, .04), (51.6, 0)),
    twist=C((29.2, 0), (30.35, -7), (31.4, -5), (33.2, 7), (35.0, 4), (36.8, 0), (46.4, 0), (46.8, 3), (47.3, -3), (47.8, 0)),
    lean=C((27.4, 0), (28.5, 3), (29.6, 0), (30.35, -14), (31.6, -9), (33.0, 4), (33.95, 13), (34.8, 5), (36.0, 0)),
    scoot=C((29.4, 0), (30.35, .42), (32.0, .2), (33.95, -.36), (35.4, 0)),
    headP=C((26.5, 16), (27.4, 4), (28.4, 20), (29.0, 22), (29.7, 2), (30.5, -16), (32.6, -12), (34.4, 2), (36.4, 12), (38.2, 14), (39.7, -20), (40.4, -10), (41.0, -1), (46.0, 0), (46.7, 6), (47.8, 10),
            (49.2, 18), (50.6, 12), (51.6, 16)),
    headY=C((26.4, -20), (27.6, -4), (28.2, 10), (28.9, 6), (30.4, -10), (33.0, 14), (35.4, 4), (37.0, -8), (38.6, 0), (46.2, 0), (46.7, -8), (47.1, 8), (47.5, -7), (48., 4), (49.6, 6), (51.6, -20)),
    headR=C((26.4, -9), (27.8, 0), (28.3, 9), (28.9, 10), (29.8, 0), (30.6, -7), (33.0, 8), (36.0, 0), (38.0, -4), (39.6, 0), (46.2, 0), (47.8, 5), (50.0, -4), (51.6, -9)),
    neckP=C((26.5, 10), (28.4, 8), (30.4, -5), (36.4, 6), (39.7, -8), (40.5, 1), (46.2, 4), (51.6, 10)),
    kickL=C((33.9, 0), (34.45, .06), (34.92, 1.), (35.35, .45), (35.9, .12), (36.6, 0)),
    kickR=C((29.7, 0), (30.5, .35), (31.8, .28), (32.6, 0), (35.2, 0), (35.75, .85), (36.3, .15), (36.9, 0), (46.4, 0), (46.75, .3), (47.1, .05), (47.4, .3), (47.9, 0)))

# hands: wrist targets in world space (x, y, z), fist amount and orientation blends
HL = dict(
    x=C((26.0, 2.55), (27.4, 2.65), (28.6, 2.25), (29.2, 2.30), (29.75, 1.75), (30.35, 3.75), (30.8, 3.60), (32.0, 2.9), (33.4, 2.3), (34.6, 2.75), (36.2, 2.35), (38.2, 2.1), (39.6, 2.3), (40.6, 2.0), (46.0, 2.0),
        (46.6, 2.15), (47.8, 2.1), (49.5, 2.3), (51.6, 2.55)),
    y=C((26.0, 3.70), (27.4, 3.3), (28.6, 2.65), (29.2, 2.7), (29.75, 2.9), (30.35, 4.45), (30.8, 4.40), (32.0, 4.0), (33.4, 3.3), (34.6, 3.0), (36.2, 2.6), (38.2, 2.55), (39.6, 2.9), (40.6, 2.6), (46.0, 2.6), (46.6, 2.35),
        (47.8, 2.5), (49.5, 3.0), (51.6, 3.70)),
    z=C((26.0, 1.05), (27.4, 1.15), (28.6, 1.85), (29.2, 2.1), (29.75, 4.6), (30.35, 3.80), (30.8, 3.95), (32.0, 4.6), (33.4, 4.9), (34.6, 3.9), (36.2, 2.1), (38.2, 1.95), (39.6, 2.6), (40.6, 2.3), (46.0, 2.3), (46.6, 3.2),
        (47.8, 2.8), (49.5, 1.7), (51.6, 1.05)),
    curl=C((26.0, .34), (28.6, .20), (29.3, .45), (29.75, 1.), (31.5, 1.), (33.4, .55), (34.6, .9), (36.2, .3), (39.6, .5), (40.6, .35), (46.0, .5), (46.6, 1.), (47.9, .9), (49.5, .4), (51.6, .34)),
    up=C((28.6, 0), (29.6, 1), (35.0, 1), (36.3, 0), (46.1, 0), (46.6, 1), (47.9, 1), (48.8, 0)))
HR = dict(
    x=C((26.0, -2.12), (27.2, -2.4), (28.6, -2.25), (29.2, -2.3), (29.75, -1.75), (30.5, -2.95), (31.0, -3.05), (32.2, -2.7), (33.2, -2.7), (33.95, -3.75), (34.8, -2.7), (36.2, -2.2), (38.2, -2.1), (39.6, -2.2),
        (40.6, -2.0), (46.0, -2.0), (46.6, -2.15), (47.8, -2.1), (49.5, -2.2), (51.6, -2.12)),
    y=C((26.0, 5.95), (27.2, 4.6), (28.6, 2.65), (29.2, 2.7), (29.75, 2.9), (30.5, 4.2), (31.0, 4.35), (32.2, 4.2), (33.2, 3.2), (33.95, 1.9), (34.8, 2.0), (36.2, 2.6), (38.2, 2.55), (39.6, 2.9), (40.6, 2.6), (46.0, 2.6),
        (46.6, 2.35), (47.8, 2.5), (49.5, 4.2), (51.6, 5.95)),
    z=C((26.0, 1.92), (27.2, 1.7), (28.6, 1.85), (29.2, 2.1), (29.75, 4.6), (30.5, 4.05), (31.0, 4.2), (32.2, 5.1), (33.2, 4.7), (33.95, 2.35), (34.8, 2.1), (36.2, 2.0), (38.2, 1.95), (39.6, 2.6), (40.6, 2.3), (46.0, 2.3),
        (46.6, 3.2), (47.8, 2.8), (49.5, 2.0), (51.6, 1.92)),
    curl=C((26.0, .55), (28.6, .20), (29.3, .45), (29.75, 1.), (31.5, 1.), (33.4, .6), (34.6, .4), (36.2, .3), (39.6, .5), (40.6, .35), (46.0, .5), (46.6, 1.), (47.9, .9), (49.5, .5), (51.6, .55)),
    up=C((26.0, .75), (27.4, .2), (28.6, 0), (29.6, 1), (33.4, 1), (34.4, 0), (46.1, 0), (46.6, 1), (47.9, 1), (48.8, .2), (51.6, .75)))

FACE = dict(
    open=C((23.40, 0), (23.46, .10), (23.54, 0), (23.90, 0), (23.96, .16), (24.06, .01), (24.50, .0), (24.62, .14), (24.70, .10), (24.95, .52), (25.02, .60), (25.10, .30), (25.17, .62), (25.32, 1.06), (25.7, .98), (27.62, .95),
           (27.70, .0), (27.80, .95), (28.6, .92), (29.25, .80), (29.7, .0), (32.0, .0), (32.5, .35), (33.2, .5), (33.7, .1), (34.2, .7), (35.2, .75), (35.9, .55), (37.4, .72), (38.0, .60), (38.6, .5), (39.4, .28), (39.9, .0),
           (46.3, .0), (48.4, .0), (48.7, .42), (49.2, .50), (49.35, .05), (49.5, .42), (50.1, .22), (50.35, .0)),
    jaw=C((24.9, 0), (25.4, .06), (27.0, .05), (28.0, .16), (28.8, .10), (29.6, .02), (30.4, .20), (32.0, .12), (34.0, .05), (37.8, .04), (38.6, .10), (39.3, .30), (39.75, .42), (40.35, 1.12), (40.8, 1.20), (41.6, 1.14),
          (43.0, 1.12), (46.1, .95), (46.35, .35), (46.6, .86), (46.9, .66), (47.2, .90), (47.5, .62), (47.8, .55), (48.1, .16), (48.6, .10), (49.4, .02), (50.6, .10), (51.4, .0)),
    squeeze=C((23.38, 0), (23.45, .32), (23.55, .05), (23.88, 0), (23.96, .22), (24.10, .0), (29.3, 0), (29.8, .75), (31.4, .65), (32.4, .15), (33.6, .25), (34.4, 0), (39.3, .10), (40.0, .55), (41.0, .75), (46.1, .60), (46.4, .85),
              (47.7, .9), (48.4, .15), (49.4, 0)),
    browUp=C((24.6, 0), (25.05, .25), (25.35, .85), (26.6, .5), (27.6, .45), (28.4, .75), (29.2, .3), (29.8, .1), (34.2, .4), (35.2, .6), (37.0, .4), (38.8, .5), (39.8, .9), (41.0, .55), (46.1, .4), (46.4, .0), (48.4, .3), (49.6, .1), (51.0, 0)),
    browSad=C((46.1, 0), (46.45, 1.0), (47.8, 1.0), (48.6, .55), (49.8, .1), (50.6, 0)),
    browDown=C((23.38, 0), (23.45, .35), (23.6, .05), (23.95, .28), (24.15, 0), (29.4, 0), (29.9, .6), (31.4, .5), (32.4, 0)),
    smile=C((22.9, .25), (23.4, .1), (25.5, .0), (28.2, .10), (28.9, .35), (29.6, .15), (30.8, .35), (32.4, .30), (34.6, .45), (36.4, .15), (38.6, .0), (48.8, .0), (50.6, .20), (51.6, .45), (60, .55)),
    frown=C((46.0, 0), (46.35, .35), (47.8, .35), (48.5, .60), (49.6, .1), (50.4, 0)),
    wide=C((39.8, 0), (40.4, .35), (41.4, .25), (46.0, .2), (46.45, .55), (47.7, .50), (48.4, .1), (49.0, 0)),
    pucker=C((29.4, 0), (29.8, .45), (30.6, .15), (31.6, 0), (39.0, 0), (39.35, .55), (39.75, .10), (40.1, 0), (48.2, 0), (48.7, .30), (49.6, 0)),
    lipUp=C((39.7, 0), (40.4, .85), (41.4, .75), (46.1, .6), (46.5, .7), (47.8, .5), (48.4, 0)),
    puff=C((29.4, 0), (29.8, .35), (31.0, .1), (32.0, 0), (48.2, 0), (48.8, .35), (49.8, 0)),
    nose=C((23.40, 0), (23.46, .3), (23.6, 0), (39.6, 0), (40.3, .7), (41.4, .5), (46.1, .4), (46.4, .8), (47.8, .7), (48.6, 0)))
GAZE = dict(    # degrees: yaw to the baby's left, pitch up
    y=C((25.2, 0), (25.45, -8), (26.6, -8), (27.85, 14), (28.35, -12), (28.9, 5), (34.2, -16), (35.4, 10), (37.4, 6), (48.7, 0)),
    p=C((25.2, 4), (25.42, -10), (26.6, -14), (27.85, -20), (28.9, -22), (34.2, -16), (35.4, -20), (37.4, -16), (38.8, -4), (48.7, -4), (50.2, -14)))


DEEP = C((38.4, 0), (39.8, 1.5), (40.2, 1.6), (41.0, .7), (46.0, -.2), (46.3, .0))
SOB = C((46.3, 0), (46.55, .9), (46.8, .2), (47.15, 1.), (47.5, .1), (48.0, .8), (48.6, 0))


def breath(T):
    """0 empty, 1 full. Slow asleep, exaggerated while cars cross the blanket, deep before the yawn."""
    T = np.asarray(T, float)
    ph = np.where(T < 0, T / 3.3, np.where(T < TC, (T - 6.35) / 1.75, (T - TC) / 3.3 + .15)) % 1.
    b = np.where(ph < .42, smooth01(ph / .42), 1 - smooth01((ph - .42) / .58))
    amp = 1. + .75 * ramp(T, 5.8, 6.6) * (1 - ramp(T, 7.9, TC + .2))
    calm = BODY['rise'](T)
    b = b * amp * (1 - .35 * np.clip(calm, 0, 1))
    w = ramp(T, film_to_story(38.3), film_to_story(39.0)) * (1 - ramp(T, film_to_story(48.4), film_to_story(49.2)))
    return b * (1 - w) + (DEEP(T) + SOB(T)) * w


def controls(T):
    """Everything the rig, face and quilt need at one story time."""
    v = {k: float(c(T)) for k, c in BODY.items()}
    b = float(breath(T))
    r = v['rise']
    p = blend(SLEEP, SIT, r)
    p['px'] += v['scoot']
    p.update(twist=v['twist'], lean=v['lean'], headP=v['headP'] + 1.1 * b, headY=v['headY'], headR=v['headR'], neckP=v['neckP'] - .6 * b)
    for s, k in (('L', v['kickL']), ('R', v['kickR'])):
        for n in ('knee' + s, 'out' + s, 'shin' + s):
            p[n] = lerp(p[n], KICK[s][n], k)
    # trembling effort at the top of the stretch and during the cry
    st = float(np.clip(pulse(T, 30.9, .75), 0, 1)) + .55 * float(pulse(T, 47.1, .55))
    tr = lambda a, f: .035 * st * sin(T * f + a)
    for c, H, sg in (('l', HL, 1), ('r', HR, -1)):
        S = c.upper()
        x, y, z = (float(H[n](T)) for n in 'xyz')
        rest = .012 * b
        p[f'h{c}x'], p[f'h{c}y'], p[f'h{c}z'] = x + tr(0, 61), y + tr(1, 53), z + tr(2, 57) + rest
        u = float(H['up'](T))
        a = SLEEP
        fwd0 = A(.35 * sg, -.95, -.14)
        up0 = A(.25 * sg, 0, 1.)
        fwd1 = A(.38 * sg, .10, .92)
        up1 = A(-.1 * sg, -1., .1)
        if c == 'r':       # asleep, this hand rests beside the cheek
            w = float(ramp(T, film_to_story(26.2), film_to_story(27.4)) * (1 - ramp(T, film_to_story(49.6), film_to_story(51.4))))
            f0 = lerp(A(a['frx'], a['fry'], a['frz']), lerp(fwd0, fwd1, u), w)
            u0 = lerp(A(a['urx'], a['ury'], a['urz']), lerp(up0, up1, u), w)
            pole = lerp(A(a['prx'], a['pry'], a['prz']), A(-.9, .3, -.6), w)
        else:
            f0, u0 = lerp(fwd0, fwd1, u), lerp(up0, up1, u)
            pole = A(1.0, .3, -.6)
        for n, q in (('f', f0), ('u', u0), ('p', pole)):
            p[f'{n}{c}x'], p[f'{n}{c}y'], p[f'{n}{c}z'] = q
        p['curl' + S] = float(H['curl'](T)) + (.04 * sin(T * 1.7 + sg) if r < .1 else 0)
    face = {k: float(c(T)) for k, c in FACE.items()}
    lag = .035
    op = face.pop('open')
    face['openL'], face['openR'] = op, float(FACE['open'](T - lag))
    q = np.clip(r, 0, 1.15)
    quilt = dict(rise1=max(1 - abs(q - .5) * 2, 0), rise2=max(q - .5, 0) * 2, kickL=v['kickL'], kickR=v['kickR'], breath=b * (1 - .6 * min(r, 1)))
    return dict(pose=p, face=face, gaze=(float(GAZE['y'](T)), float(GAZE['p'](T))), quilt=quilt, breath=b)


def mouth_world(W):
    """Mouth position and facing direction in world space."""
    h = W['head']
    from .baby import HS
    from . import babyhead as H
    p = (h @ np.append(B.HEADC + np.array([0, -.88, H.MZ]) * HS - B.REST['head'], 1))[:3]
    return p, -h[:3, 1]
