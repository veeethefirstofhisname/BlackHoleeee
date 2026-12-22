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
