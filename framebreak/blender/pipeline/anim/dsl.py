"""Clip authoring helpers: stance inheritance, foot-locked gaits and the reactions every body needs."""
import math

import numpy as np

from anim.solver import Clip

ZERO = dict(root=(0, 0), hip=(0, 0, 0), pelvis=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0), lk=0, rk=0, le=0, re=0, lw=(0, 0, 0), rw=(0, 0, 0), air=0, gl='relax', gr='relax', face={}, eyes=(0, 0))


def mix(a, **kw):
    """Copy of a pose with changes. Tuples may be partial: None keeps the old component."""
    o = dict(a)
    for k, v in kw.items():
        if isinstance(v, tuple) and k in o and isinstance(o[k], tuple) and None in v:
            v = tuple(o[k][i] if x is None else x for i, x in enumerate(v))
        o[k] = v
    return o


def add(a, **kw):
    """Copy of a pose with component-wise offsets."""
    o = dict(a)
    for k, v in kw.items():
        b = o.get(k, 0)
        o[k] = tuple(x + y for x, y in zip(b, v)) if isinstance(b, tuple) else b + v
    return o


class Book:
    def __init__(self, rig, stance, **style):
        self.rig = rig
        self.stance = {**ZERO, **stance}
        self.style = style
        self.clips = []

    def add(self, name, frames, keys, start=True, end=True, loop=False, **kw):
        """start/end: True = stance, a pose dict, or None to let the first/last key hold."""
        S = self.stance if start is True else start
        E = self.stance if end is True else end
        if loop:
            E = S
        used = {c for k in keys for c in k[1]} | set(S or {}) | set(E or {})
        first, last = {}, {}
        for c in used:
            has0 = any(k[0] <= 0 and c in k[1] for k in keys)
            hasN = any(k[0] >= frames and c in k[1] for k in keys)
            if not has0 and S is not None:
                first[c] = S.get(c, self.stance.get(c, 0))
            if not hasN and E is not None and c not in ('root',):
                last[c] = E.get(c, self.stance.get(c, 0))
        ks = [(0, first)] + list(keys) + [(frames, last)]
        # any channel that never got a first value starts from the stance
        for c in self.stance:
            if not any(c in k[1] for k in ks):
                ks[0][1][c] = self.stance[c]
        # travel persists unless keyed
        if not any('root' in k[1] and k[0] > 0 for k in ks):
            ks[-1][1].setdefault('root', ks[0][1].get('root', (0, 0)))
        c = Clip(name, frames, [k for k in ks if k[1]], loop=loop, **kw)
        self.clips.append(c)
        return c

    # -- foot-locked locomotion -------------------------------------------
    def gait(self, name, frames, step, order=('l', 'r'), lift=.05, duty=.56, bob=.012, sway=.0, twist=4, heel=26, toe=-14, lean=(0, 0), arm=.02, base=None, phase=.5, cross=0.0, **kw):
        """Loop travelling `step` = (f, l) metres. Each foot is nailed to the ground while planted."""
        B = {**self.stance, **(base or {})}
        keys = []
        n = frames
        df, dl = step
        sp = math.hypot(df, dl)
        for i in range(n + 1):
            t = i / n
            k = {'root': (df * t, dl * t)}
            for j, s in enumerate(order):
                f0, l0, u0, yaw, p0 = B[s + 'f']
                q = (t + phase * j) % 1.0
                # planted from q=0..duty, swinging duty..1; world position advances by one step per loop
                c = math.floor(t + phase * j)
                x = c - phase * j
                if q < duty:
                    w, u, p = x + duty / 2, 0.0, 0.0
                    r = q / duty
                    fwd = df >= 0 and abs(df) > abs(dl) * .5
                    if fwd:
                        p = toe * max(0, 1 - r / .16) + heel * max(0, (r - .72) / .28) ** 1.4
                    else:
                        p = heel * .55 * max(0, 1 - r / .2) + heel * .5 * max(0, (r - .8) / .2) ** 1.5
                else:
                    r = (q - duty) / (1 - duty)
                    e = r * r * (3 - 2 * r)
                    w = x + duty / 2 + e
                    u = lift * math.sin(math.pi * r) ** 1.15
                    p = heel * (1 - r) ** 1.5 * .9 + toe * r ** 3 if df >= 0 else heel * .5 * (1 - r)
                k[s + 'f'] = (f0 + df * (w - t), l0 + dl * (w - t) + cross * math.sin(math.pi * max(0, (q - duty) / (1 - duty))) * (1 if s == 'l' else -1), u0 + u, yaw, p0 * .3 + p)
            a = 2 * math.pi * t
            k['hip'] = tuple(np.add(B['hip'], (0, bob * math.cos(2 * a) - bob * .6, sway * math.sin(a))))
            k['pelvis'] = tuple(np.add(B['pelvis'], (twist * math.sin(a), lean[0] * .5, lean[1] * .5 + 1.5 * math.sin(a))))
            k['chest'] = tuple(np.add(B['chest'], (-twist * .8 * math.sin(a), lean[0], lean[1] - 1.0 * math.sin(a))))
            k['head'] = tuple(np.add(B['head'], (0, -.4 * math.cos(2 * a), 0)))
            if 'sword' in B:
                k['sword'] = tuple(np.add(B['sword'], (arm * math.sin(a), arm * .5 * math.cos(2 * a), 0, 0, 1.2 * math.cos(2 * a), 0)))
            for h, sg in (('lh', 1), ('rh', -1)):
                k[h] = tuple(np.add(B[h], (arm * sg * math.sin(a), arm * .6 * math.cos(2 * a), 0)))
            keys.append((i, k))
        return self.add(name, n, keys, start=B, loop=True, lead=0, speed=sp / n * 60, **kw)

    def breathe(self, name, frames, depth=1.0, bounce=0.0, extra=None, base=None, **kw):
        B = {**self.stance, **(base or {})}
        keys = []
        for i in range(0, frames + 1, 3):
            a = 2 * math.pi * i / frames
            s, c = math.sin(a), math.cos(a)
            b = bounce * (1 - abs(math.cos(a * 2)) ** .7) if bounce else 0
            k = dict(hip=tuple(np.add(B['hip'], (.006 * depth * s, .007 * depth * c - b, .008 * depth * s))),
                     pelvis=tuple(np.add(B['pelvis'], (1.2 * depth * s, .6 * depth * c, .8 * depth * s))),
                     chest=tuple(np.add(B['chest'], (-1.6 * depth * s, -1.9 * depth * c, -.5 * depth * s))),
                     head=tuple(np.add(B['head'], (.8 * depth * math.sin(a + .6), 1.1 * depth * math.cos(a + .5), 0))),
                     lh=tuple(np.add(B['lh'], (.008 * depth * math.sin(a + .5), .012 * depth * c - b * .7, .004 * depth * s))),
                     rh=tuple(np.add(B['rh'], (.008 * depth * math.sin(a + .9), .010 * depth * math.cos(a + .3) - b * .7, .004 * depth * s))))
            if 'sword' in B:
                k['sword'] = tuple(np.add(B['sword'], (.006 * depth * s, .010 * depth * c, 0, .8 * depth * s, 1.6 * depth * math.cos(a + .4), 0)))
            if extra:
                k.update(extra(a, B))
            keys.append((i, k))
        return self.add(name, frames, keys, start=B, loop=True, lead=0, **kw)

    # -- shared reactions: one performance per body, tuned by weight and guard
    def reactions(self, w=1.0, fall_face=None):
        """w: how far this body is thrown (light 1.2, heavy .8)."""
        S = self.stance
        sw = 'sword' in S
        ouch = {'grit': .9, 'squint': .8, 'brow_down': .7}
        gasp = {'shout': .8, 'wide': .5, 'brow_worry': .8}
        ko = {'jaw': .35, 'blink_l': 1, 'blink_r': 1, 'brow_worry': .5}

        def arms(f=(.0, .0, .0), g=(.0, .0, .0), swd=None):
            k = {'lh': tuple(np.add(S['lh'], f)), 'rh': tuple(np.add(S['rh'], g))}
            if sw:
                k['sword'] = tuple(np.add(S['sword'], swd or (g[0], g[1], g[2], 0, -30, 0)))
                k['two'] = 0
            return k
        lf, rf = S['lf'], S['rf']
        back = lambda f, d, u=0, p=0: (f[0] - d, f[1], u, f[3], p)
        # high: the head leads, everything else is dragged after it
        self.add('hit_high', 24, [
            (2, dict(head=(S['head'][0] - 34 * w, -32, 14), chest=(S['chest'][0] - 16, S['chest'][1] - 18 * w, 8), hip=(-.03, S['hip'][1] - .01, 0), face=ouch, **arms((-.10, -.06, .10), (-.06, -.10, -.12))), '!'),
            (6, dict(head=(S['head'][0] - 26 * w, -38, 18), chest=(S['chest'][0] - 24, S['chest'][1] - 30 * w, 11), hip=(-.10 * w, S['hip'][1] - .03, .02), pelvis=tuple(np.add(S['pelvis'], (-8, -12, 3))), rf=back(rf, .10 * w, .05, 20), **arms((-.16, -.16, .16), (-.12, -.22, -.16)))),
            (10, dict(rf=back(rf, .17 * w, 0, 6), hip=(-.13 * w, S['hip'][1] - .07, .01), head=(S['head'][0] - 10, -12, 8), chest=(S['chest'][0] - 14, S['chest'][1] - 12, 5), root=(-.02 * w, 0), face=ouch)),
            (17, dict(head=(S['head'][0], 8, 0), hip=(-.05, S['hip'][1] - .03, 0), rf=back(rf, .08 * w, .025, 14), face={'grit': .5, 'brow_down': .8}))], lead=0)
        # mid: folds round the blow
        self.add('hit_mid', 26, [
            (2, dict(hip=(-.10 * w, S['hip'][1] - .02, 0), pelvis=tuple(np.add(S['pelvis'], (0, 12, 0))), chest=(S['chest'][0], S['chest'][1] + 24, 0), face=gasp, **arms((-.04, -.18, -.04), (.0, -.16, .06))), '!'),
            (7, dict(hip=(-.20 * w, S['hip'][1] - .08, 0), pelvis=tuple(np.add(S['pelvis'], (4, 22, 0))), chest=(S['chest'][0] + 6, S['chest'][1] + 44, -4), head=(S['head'][0], 34, 0), lf=back(lf, .06, 0, 0), rf=back(rf, .12 * w, .04, 16), **arms((-.12, -.32, -.06), (-.02, -.30, .10)))),
            (12, dict(rf=back(rf, .18 * w, 0, 4), chest=(S['chest'][0] + 4, S['chest'][1] + 36, -3), head=(S['head'][0], 20, 0), face=ouch)),
            (19, dict(hip=(-.08, S['hip'][1] - .05, 0), chest=(S['chest'][0], S['chest'][1] + 14, 0), rf=back(rf, .08, .02, 12), lf=back(lf, .02, .01, 8), face={'grit': .4, 'brow_down': .7}))], lead=0)
        # low: the front leg is taken
        self.add('hit_low', 26, [
            (3, dict(lf=(lf[0] - .16, lf[1] + .04, .07, lf[3] + 10, 30), hip=(.02, S['hip'][1] - .10, .03), chest=(S['chest'][0], S['chest'][1] + 16, 10), head=(S['head'][0], 18, 8), face=ouch, **arms((.02, -.14, .12), (-.04, -.06, -.16))), '!'),
            (9, dict(lf=(lf[0] - .26, lf[1] + .02, .02, lf[3], 38), hip=(-.04, S['hip'][1] - .20, .02), pelvis=tuple(np.add(S['pelvis'], (6, 10, 6))), chest=(S['chest'][0] + 8, S['chest'][1] + 26, 8))),
            (17, dict(lf=(lf[0] - .08, lf[1], .03, lf[3], 10), hip=(-.03, S['hip'][1] - .07, 0), chest=(S['chest'][0], S['chest'][1] + 8, 2)))], lead=0)
        # stagger: guard broken or heavy hit on the ground, two backward steps to catch the weight
        self.add('stagger', 44, [
            (3, dict(head=(S['head'][0] - 22, -30, 10), chest=(S['chest'][0] - 22, -26 * w, 6), pelvis=tuple(np.add(S['pelvis'], (-10, -14, 0))), hip=(-.12, S['hip'][1], 0), face=gasp, **arms((-.22, .06, .30), (-.20, .02, -.30), (-.18, .06, -.22, -50, 30, 0))), '!'),
            (9, dict(rf=back(rf, .26, .09, 24), hip=(-.22, S['hip'][1] - .04, .02), chest=(S['chest'][0] - 26, -34 * w, 9), **arms((-.30, .02, .36), (-.24, -.08, -.36), (-.26, .02, -.30, -70, 10, 0)))),
            (14, dict(rf=back(rf, .42, 0, 0), hip=(-.32, S['hip'][1] - .13, .01), root=(-.10, 0), chest=(S['chest'][0] - 10, -8, -6), head=(S['head'][0], 14, -6))),
            (21, dict(lf=back(lf, .36, .07, 18), hip=(-.34, S['hip'][1] - .08, 0), chest=(S['chest'][0] + 4, 18, -4), root=(-.20, 0), face=ouch)),
            (27, dict(lf=back(lf, .40, 0, 0), rf=back(rf, .34, 0, 8), hip=(-.32, S['hip'][1] - .15, 0), chest=(S['chest'][0], 28, 0), head=(S['head'][0], 20, 0), root=(-.26, 0), **arms((-.10, -.24, .04), (-.06, -.22, -.04)))),
            (36, dict(root=(-.36, 0), hip=(-.10, S['hip'][1] - .06, 0), lf=back(lf, .10, .02, 8), rf=back(rf, .10, 0, 10), chest=(S['chest'][0], S['chest'][1] + 8, 0)))], lead=0, end=mix(S, root=(-.40, 0)))
        # launched: back arched, limbs trail the core
        fly = dict(air=1, hip=(0, -.10, 0), lk=10, rk=14)
        pose = mix(S, **fly, pelvis=(S['pelvis'][0] * .4, -58, 4), chest=(S['chest'][0] * .4, -78, 6), head=(0, -96, 8), lf=(.44, .12, .44, 0, 34), rf=(.30, -.16, .62, -10, 48), face=gasp, **arms((-.02, .22, .26), (.02, .26, -.26), (.0, .30, -.16, -60, 60, 0)))
        self.add('launched', 36, [
            (3, dict(pelvis=(S['pelvis'][0], -22, 2), chest=(S['chest'][0], -44, 4), head=(0, -62, 6), hip=(-.04, .02, 0), air=1, lf=(.22, .12, .06, 0, 46), rf=(-.06, -.14, .10, -20, 56), face=gasp, **arms((-.12, -.10, .22), (-.10, -.12, -.24))), '!'),
            (14, {k: v for k, v in pose.items() if k != 'root'}),
            (28, dict(pelvis=(S['pelvis'][0] * .3, -80, -2), chest=(S['chest'][0] * .3, -92, -2), head=(0, -80, 0), lf=(.62, .14, .62, 0, 20), rf=(.56, -.18, .80, -6, 30), **arms((-.10, .30, .30), (-.06, .34, -.30), (-.02, .36, -.2, -80, 70, 0))))], end=None, lead=0, blend=2)
        # lying on the back; the floor clip every knockdown ends in
        H = -self.rig.hip
        flat = mix(S, air=1, hip=(-.30, H + .150, 0), pelvis=(0, -90, 0), chest=(0, -87, 0), head=(16, -74, 0), lf=(.50, .15, .03, 22, -68), rf=(.44, -.18, .20, -14, 10), lk=8, rk=26, lh=(.02, -.24, .50), rh=(.10, -.10, -.52), lw=(-60, 14, 0), rw=(-60, 14, 0), gl='relax', gr='relax', face={'blink_l': .5, 'blink_r': .5, 'grit': .5, 'brow_worry': .6})
        if sw:
            flat.update(sword=(.10, -.16, -.46, -24, 2, 88), two=0, gr='grip')
        self.flat = flat
        self.add('knockdown', 34, [
            (4, dict(hip=(-.24, H + .20, 0), pelvis=(0, -84, 3), chest=(0, -78, 5), head=(6, -56, 4), lf=(.55, .16, .40, 8, 20), rf=(.48, -.18, .52, -8, 30), face=ouch, **arms((-.10, .0, .34), (-.10, .0, -.34), (-.1, -.06, -.3, -70, 20, 60))), '!'),
            (8, dict(hip=(-.30, H + .135, 0), chest=(0, -91, 0), head=(10, -88, 0), pelvis=(0, -92, 0))),
            (14, dict(hip=(-.32, H + .215, 0), pelvis=(0, -84, -3), chest=(0, -86, -2), lf=(.52, .15, .22, 14, -20), rf=(.46, -.18, .34, -12, 14))),
            (21, {k: v for k, v in flat.items() if k not in ('root',)}),
            (26, dict(hip=(-.30, H + .144, 0), lf=(.50, .15, .03, 22, -68)))], start=mix(S, **{k: v for k, v in pose.items() if k != 'root'}), end=flat, lead=0, blend=3, low=True)
        self.add('down', 60, [(30, dict(chest=(0, -84, 0), head=(14, -70, 0)))], start=flat, end=flat, loop=True, lead=0, low=True)
        # guard
        gb = self.style.get('block', dict(lh=(.22, .10, .08), rh=(.20, .08, -.08), chest=(S['chest'][0], S['chest'][1] + 6, 0)))
        gl = self.style.get('block_low', dict(lh=(.26, -.30, .10), rh=(.22, -.26, -.10)))
        brace = {'grit': .4, 'squint': .5, 'brow_down': .8}
        G = mix(S, hip=(-.05, S['hip'][1] - .05, 0), head=(S['head'][0], 14, 0), face=brace, **gb)
        L = mix(S, hip=(-.03, S['hip'][1] - .33, 0), pelvis=tuple(np.add(S['pelvis'], (0, 14, 0))), chest=(S['chest'][0], S['chest'][1] + 20, 0), head=(S['head'][0], 6, 0), lf=(lf[0] + .06, lf[1] + .02, 0, lf[3], 0), rf=(rf[0] - .08, rf[1] - .02, 0, rf[3], 34), lk=12, rk=14, face=brace, **gl)
        self.G, self.L = G, L
        self.breathe('block', 48, .5, base=G, blend=3)
        self.breathe('block_low', 48, .5, base=L, blend=3)
        jolt = lambda P, n: self.add(n, 16, [(2, dict(hip=(P['hip'][0] - .09, P['hip'][1] - .02, 0), chest=(P['chest'][0] - 5, P['chest'][1] - 9, 0), head=(P['head'][0], P['head'][1] + 8, 0), lh=tuple(np.add(P['lh'], (-.07, .02, 0))), rh=tuple(np.add(P['rh'], (-.06, .02, 0))), **({'sword': tuple(np.add(P['sword'], (-.07, .02, 0, 0, 5, 0)))} if sw else {}), face={'grit': .9, 'squint': .9, 'brow_down': 1}), '!'), (8, dict(hip=(P['hip'][0] - .06, P['hip'][1] - .03, 0)))], start=P, end=P, lead=0, blend=2)
        jolt(G, 'block_hit'), jolt(L, 'block_low_hit')
        cr = mix(L, **{k: S[k] for k in ('lh', 'rh', 'le', 're') if k in S}, face={'brow_down': .5}, **({'sword': S['sword'], 'two': S.get('two', 0)} if sw else {}))
        cr.update(self.style.get('crouch', {}))
        self.C = cr
        self.breathe('crouch', 64, .7, base=cr, blend=4)

    def jumps(self, rise=None, fall=None):
        S = self.stance
        sw = 'sword' in S
        r = mix(S, air=1, hip=(0, .02, 0), pelvis=(S['pelvis'][0], 6, 0), chest=(S['chest'][0], 4, 0), head=(0, -8, 0), lf=(.16, .10, .10, 0, 52), rf=(-.18, -.10, .26, -14, 62), lk=6, rk=8, lh=(.20, .02, .28), rh=(.16, -.02, -.28))
        f = mix(S, air=1, hip=(0, .0, 0), pelvis=(S['pelvis'][0], 2, 0), chest=(S['chest'][0], 12, 0), head=(0, 16, 0), lf=(.20, .13, .06, 0, 24), rf=(-.12, -.13, .12, -14, 34), lh=(.18, .22, .32), rh=(.12, .20, -.34))
        r.update(rise or {}), f.update(fall or {})
        self.rise, self.fallp = r, f
        self.add('jump', 24, [
            (3, dict(hip=(.02, S['hip'][1] - .20, 0), chest=(S['chest'][0], S['chest'][1] + 22, 0), lh=tuple(np.add(S['lh'], (-.18, -.26, .06))), rh=tuple(np.add(S['rh'], (-.20, -.24, -.06))))),
            (7, dict(hip=(.02, .07, 0), chest=(S['chest'][0], -6, 0), head=(0, -14, 0), lf=(.14, .10, .02, 0, 58), rf=(-.18, -.12, .03, -20, 62), air=1, lh=(tuple(np.add(r['lh'], (.06, .16, 0))), ''), rh=(tuple(np.add(r['rh'], (.06, .16, 0))), '')), '!'),
            (15, {k: v for k, v in r.items() if k not in ('root', 'face')})], end=mix(r, hip=(0, .03, 0)), lead=0, blend=2)
        self.add('fall', 40, [(12, {k: v for k, v in f.items() if k not in ('root',)}), (26, dict(lh=tuple(np.add(f['lh'], (.02, .05, .03))), rh=tuple(np.add(f['rh'], (.02, .05, -.03)))))], start=r, end=f, lead=0, blend=6)
        self.add('land', 16, [
            (3, dict(hip=(.0, S['hip'][1] - .24, 0), pelvis=tuple(np.add(S['pelvis'], (0, 12, 0))), chest=(S['chest'][0], S['chest'][1] + 24, 0), head=(0, 12, 0), lk=10, rk=12), '!'),
            (6, dict(lh=tuple(np.add(S['lh'], (.02, -.22, .12))), rh=tuple(np.add(S['rh'], (.02, -.20, -.12))))),           # the arms come down after the knees
            (9, dict(hip=(.0, S['hip'][1] - .06, 0)))], start=mix(S, lh=f['lh'], rh=f['rh'], hip=(0, S['hip'][1] - .06, 0)), lead=0, blend=2)
