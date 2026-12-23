"""Sound effects synthesised from the film's own data: car speeds, camera distances, physics impacts."""
from math import pi, tau

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import fftconvolve

from . import synth as S
from .synth import SR, Bus

TOT = 60


def up(x, n=TOT * SR):
    """30 Hz control data to audio rate."""
    t = np.arange(n) / SR * 30.
    return np.interp(t, np.arange(len(x)), x)


class Ear:
    """Distance gain and stereo pan relative to the moving camera."""

    def __init__(self, c):
        self.c = c

    def track(self, p, ref=2.2, rolloff=1.25):
        d = p - self.c['eye'][:len(p)]
        r = np.linalg.norm(d, axis=1)
        g = 1 / (1 + (r / ref) ** rolloff)
        pan = (d * self.c['right'][:len(p)]).sum(1) / np.maximum(r, .4) * .85
        return g, pan, r

    def at(self, sec, p, ref=3.5):
        i = int(np.clip(sec * 30, 0, len(self.c['eye']) - 1))
        d = np.asarray(p) - self.c['eye'][i]
        r = np.linalg.norm(d)
        return 1 / (1 + (r / ref) ** 1.3), float(d @ self.c['right'][i] / max(r, .4) * .8)


def voice(f0, F, breath=.05, seed=0):
    """Vocal tract: glottal saw through moving formants. F is a list of (freq array, bandwidth, gain)."""
    n = len(f0)
    x = S.saw(f0, .1)
    x = S.lp(x, 4200) + breath * S.noise(n, seed) * 1.2
    y = np.zeros(n)
    for f, bw, g in F:
        f = np.broadcast_to(np.asarray(f, float), (n,)).copy()
        y += g * S.svf(x, f, float(np.mean(f)) / bw, 1)
    return y


def ramps(n, *pts):
    p = np.array(pts, float)
    return np.interp(np.linspace(0, 1, n), p[:, 0], p[:, 1])


def tiny_voices(d, n_v, f_lo, f_hi, bend=(1., 1.25, 1.05), vowel=(750, 1500, 2800), seed=0):
    """A crowd of very small people."""
    r = np.random.default_rng(seed)
    n = int(d * SR)
    out = np.zeros((2, n))
    for i in range(n_v):
        k = int(n * r.uniform(.55, .95))
        t = np.arange(k) / SR
        f = r.uniform(f_lo, f_hi) * ramps(k, (0, bend[0]), (.35, bend[1] * r.uniform(.94, 1.08)), (1, bend[2])) * (1 + .02 * np.sin(tau * r.uniform(5, 8) * t + i))
        v = voice(f, [(vowel[0] * r.uniform(.9, 1.15), 120, 1.), (vowel[1] * r.uniform(.9, 1.15), 170, .7), (vowel[2], 260, .35)], .04, seed + i)
        v *= S.adsr(k, .03, .1, .8, .18)
        j = int(r.uniform(0, n - k))
        p = r.uniform(.15, .85)
        out[0, j:j + k] += v * (1 - p)
        out[1, j:j + k] += v * p
    return out / np.sqrt(n_v)


def clack(size, strength, kind, seed):
    """Impact of a toy: wood, moulded plastic, painted frame, peg, plush, tin or die-cast."""
    r = np.random.default_rng(seed)
    f = {0: 560, 1: 330, 2: 260, 3: 1250, 4: 170, 5: 900, 6: 500, 7: 520}[kind] / max(size, .22) ** .8 * r.uniform(.88, 1.14)
    M = {0: ((1, 1, .030), (2.57, .5, .018), (4.3, .25, .010)), 1: ((1, .8, .034), (1.83, .7, .026), (3.1, .4, .016), (4.9, .25, .010)), 2: ((1, 1, .06), (2.2, .5, .035), (3.6, .3, .02)),
         3: ((1, 1, .018), (2.7, .4, .010)), 4: ((1, .7, .05),), 5: ((1, 1, .5), (2.4, .6, .35), (3.9, .4, .2)), 6: ((1, .2, .01),), 7: ((1, 1, .11), (1.62, .7, .09), (2.83, .6, .06), (4.71, .35, .04), (6.9, .2, .025))}[kind]
    n = int(.38 * SR)
    t = np.arange(n) / SR
    y = sum(a * np.sin(tau * f * k * t + r.uniform(0, 6)) * np.exp(-t / d) for k, a, d in M)
    y += S.bp(S.noise(n, seed), 700, 5200 if kind != 4 else 900) * np.exp(-t / .007) * (.9 if kind in (1, 7) else .5)
    return y * min(strength / 26., 1.2) ** .8 * .5


def whoosh(d, lo=300, hi=2600, seed=0, peak=.5):
    n = int(d * SR)
    u = np.linspace(0, 1, n)
    e = np.exp(-((u - peak) / .20) ** 2)
    return S.svf(S.noise(n, seed), lo + (hi - lo) * e, 1.3, 1) * e * .55


def build(c):
    b = Bus(TOT)
    ear = Ear(c)
    add = b.add
    n = TOT * SR
    t = np.arange(n) / SR
    sec = np.arange(len(c['T'])) / 30.
    btn, launch, land, gust, lift = c['marks']
    race = (sec < 19.9)

    # ---------------------------------------------------------------- engines
    idle = np.where((sec > 2.7) & (sec < 5.03), 1., 0)
    rev = idle * (2.2 + 5.5 * np.clip(np.sin(sec * 9.2 + 1), 0, 1) ** 3 * np.clip((sec - 3.1) / 1.6, 0, 1))
    for j, k in enumerate(('red', 'blue', 'green', 'yellow')):
        g, pan, r = ear.track(c[f'{k}_p'], 1.7, 1.45)
        v = np.where(race, c[f'{k}_v'], 0) + rev * (1 + .25 * np.sin(sec * 3 + j * 2))
        on = (race & (sec > 2.7)) * 1.
        if k == 'yellow':
            esc = (sec > 30.2) & (sec < 38.0)
            v = v + np.where(esc, np.maximum(c['yellow_v'], 2.5), 0)
            on = on + esc
        air = c[f'{k}_air']
        dist = np.gradient(r) * 30.
        dop = 1 / (1 + np.clip(gaussian_filter1d(np.where(np.abs(dist) < 60, dist, 0), 1.2), -45, 45) / 95.)
        V, G, Pn, Dp, On, Ai = (up(gaussian_filter1d(q.astype(float), s)) for q, s in ((v, 1.), (g, .6), (pan, .6), (dop, .8), (on, .8), (air, .8)))
        load = np.clip(V / 17, 0, 1.2)
        if k == 'red':
            f = (38 + 5.2 * V * (1 + .25 * Ai)) * Dp
            x = S.saw(f, 0.) * .8 + S.saw(f * .5, .3) * .7 + S.saw(f * 2.01, .5) * .4
            x = np.tanh(S.svf(x, 380 + 2100 * load, .9, 0) * 1.8)
        elif k == 'blue':
            f = (118 + 21. * V * (1 + .2 * Ai)) * Dp
            x = S.svf(S.saw(f, 0) + S.saw(f * 1.006, .4) + .5 * S.saw(f * 1.5, .2), 700 + 3600 * load, 1.4, 0) * .7
        elif k == 'green':
            f = (70 + 11.5 * V * (1 + .2 * Ai)) * Dp
            x = np.tanh((S.saw(f, 0) + .6 * S.noise(n, 7) * (np.sin(np.cumsum(f) / SR * tau) > .2)) * 1.4)
            x = S.svf(x, 500 + 2300 * load, 1.1, 1) * 1.1
        else:                    # clockwork: a ratchet with a small eager buzz
            f = (15 + 1.9 * V) * Dp
            ph = np.cumsum(f) / SR % 1.
            tick = np.exp(-ph * 9) * np.sin(ph * tau * 9)
            x = S.bp(tick, 500, 4200) * 2.2 + S.svf(S.saw((92 + 13. * V) * Dp, 0), 500 + 1700 * load, 1.2, 0) * .55
        add(x * G * On * (.35 + .65 * load) * (1 - .35 * Ai) * .62, 0, .60, Pn, .10)
        # tyres on plastic, and the click of every joint
        roll = S.bp(S.noise(n, 30 + j), 600, 3800) * G * np.clip(V / 16, 0, 1.2) ** 1.4 * (1 - Ai) * On
        add(roll * .30, 0, .55, Pn, .08)
        s = c[f'{k}_s']
        act = np.where(race | (on > 0), 1, 0)
        q = np.floor(s / 1.62)
        for i in np.nonzero((np.diff(q) == 1) & (act[1:] > 0) & (air[1:] < .5))[0]:
            for w, a in ((0, 1.), (.022, .7)):
                add(clack(.35, 9 + v[i] * .5, 1, i + j), i / 30. + w, g[i] * a * .55, pan[i], .1)
        # take-off and touchdown
        a0, a1 = c['jump']
        for i in range(1, 595):
            if s[i - 1] < a0 <= s[i] and s[i] - s[i - 1] < 3:
                add(whoosh(.9, 250, 1900, j), i / 30. - .1, .8, pan[i], .4)
            if s[i - 1] < a1 <= s[i] and s[i] - s[i - 1] < 3 and 8.5 < i / 30. < 10.8:
                add(S.kick(.5, 74, .3) + np.pad(clack(.6, 20, 1, i), (0, int(.3 * SR)))[:int(.3 * SR)], i / 30., .9, pan[i], .3)
    for x, d, p in ((2.55, .8, .5), (5.98, .5, .5), (8.32, .5, .5), (10.62, .5, .5), (11.95, .6, .5), (13.3, .6, .4), (17.65, .5, .5)):
        add(whoosh(d, 300, 3400, int(x * 10)), x, .55, .3 * np.sin(x * 9), .3)

    # ---------------------------------------------------------------- referee and crowd
    def servo(d, f0, f1, seed=0):
        k = int(d * SR)
        f = ramps(k, (0, f0), (.2, f1), (.8, f1), (1, f0 * .8))
        return (S.svf(S.saw(f, 0), np.full(k, 1500.), 2.5, 1) + .15 * S.noise(k, seed)) * S.adsr(k, .02, .05, .8, .05) * .10

    def flap(d, rate, seed=0):
        k = int(d * SR)
        e = np.clip(np.sin(np.arange(k) / SR * tau * rate + .5 * np.sin(np.arange(k) / SR * 9)), 0, 1) ** 4
        return S.bp(S.noise(k, seed), 300, 2600) * e * .22
    add(servo(.55, 320, 620), 3.92, .9, -.1, .2)
    add(flap(.95, 7), 4.0, .8, 0, .2)
    add(whoosh(.34, 500, 4200, 3, .6), 4.80, 1.0, -.1, .25)
    bed = tiny_voices(9., 26, 420, 880, (1, 1.1, 1.), seed=2)
    for i in range(3):
        for ch in range(2):
            x = bed[ch] * .20 * np.minimum(np.linspace(0, 12, bed.shape[1]), np.linspace(12, 0, bed.shape[1])).clip(0, 1)
            add(x, 2.6 + i * 5.8, .5, -.8 + 1.6 * ch, .3)
    for x, g, d in ((4.95, 1., 1.5), (6.4, .5, 1.1), (8.8, .8, 1.6), (12.2, .9, 1.4), (17.9, .7, 1.6)):
        w = tiny_voices(d, 24, 430, 900, seed=int(x * 7))
        for ch in range(2):
            add(w[ch], x, .5 * g, -.7 + 1.4 * ch, .35)
    for x, bend, vw, g in ((19.98, (1.25, 1.1, .72), (420, 950, 2500), .9), (21.55, (1., 1.5, 1.35), (650, 1900, 2900), .75), (22.35, (1.2, .9, .7), (400, 900, 2400), .6)):
        w = tiny_voices(.9, 26, 420, 820, bend, vw, int(x * 11))
        for ch in range(2):
            add(w[ch], x, .6 * g, -.7 + 1.4 * ch, .35)

    # ---------------------------------------------------------------- the crash and the tower
    for i, (x, sz, st) in enumerate(((19.90, .5, 34), (19.935, .8, 30), (20.03, .7, 34), (20.06, 1.0, 26))):
        add(clack(sz, st, 7 if i in (0, 2) else 1, 90 + i), x, 1.5, -.1 + .1 * i, .3)
    k = int(.7 * SR)
    add(S.hp(S.noise(k, 5), 2500) * np.exp(-np.arange(k) / SR / .16) * .5, 19.91, 1., .1, .3)
    k = int(.6 * SR)
    z = (np.random.default_rng(3).random(k) < .0016) * np.random.default_rng(4).uniform(.3, 1, k)
    add(S.hp(fftconvolve(z, np.exp(-np.arange(300) / 40.))[:k], 3000) * np.linspace(1, 0, k) * 1.2, 19.95, .8, 0, .3)
    for x, f in ((20.22, 210), (20.5, 170), (20.74, 230), (20.92, 150)):      # wood creaks as it sways
        k = int(.22 * SR)
        p = np.cumsum((np.random.default_rng(int(f)).random(k) < np.linspace(.010, .004, k)) * 1.)
        add(S.svf(np.diff(np.concatenate([[0], p])) * 30, np.full(k, f * 4.), 9., 1) * .5, x, .7, .15, .35)
    add(clack(.7, 30, 0, 71), btn, 1.4, .1, .3)
    add(S.kick(.8, 90, .3), btn, 1., .1, .2)

    # physics: every knock the solver recorded
    for i, (x, dv, px, py, pz, kind, size) in enumerate(c['impacts']):
        if x < 19.95 or x > 51.5 or 43.0 < x < 46.2:
            continue
        g, pan = ear.at(x, (px, py, pz))
        if dv * g > .9:
            add(clack(size, min(dv, 30), int(kind), i), x, g * 1.35, pan, .22)

    # ---------------------------------------------------------------- the baby
    br = gaussian_filter1d(c['breath'], 1.5)
    db = np.gradient(br) * 30
    g, pan, r = ear.track(c['head'], 4.2, 1.5)
    quiet = np.interp(sec, [0, 2.5, 3.2, 14.6, 15.2, 17.6, 18.0, 22.9, 23.05, 25.25, 25.32, 47.9, 48.6, 59], [.8, .6, .10, .10, .75, .75, .05, 0, .9, .9, 0, 0, .9, 1.])
    inn = S.bp(S.noise(n, 50), 850, 2700) * up(np.clip(db, 0, 2) * g * quiet) * .55
    out = S.bp(S.noise(n, 51), 380, 1500) * up(np.clip(-db, 0, 2) * g * quiet) * .70
    add(inn + out, 0, .8, up(pan) * .5, .35)
    for x, f in ((23.46, 1500), (23.95, 1250), (24.10, 1700), (24.62, 1100)):   # an eyelid, very close
        k = int(.07 * SR)
        add(S.bp(S.noise(k, int(f)), f * .6, f * 1.6) * np.hanning(k) * .11, x - .02, 1., .1, .5)
        add(S.mallet(88 + (int(f) % 5), .25, .05, 'xylo'), x, 1., .1, .6)
    k = int(.30 * SR)
    add(S.svf(S.noise(k, 8), np.geomspace(500, 3200, k), 2., 1) * np.hanning(k) * .10, 25.08, 1., .05, .4)

    def baby(x, d, f0, form, amp, br_=.05, pan=0., send=.35, seed=1, a=.05, rel=.12):
        k = int(d * SR)
        w = np.arange(k) / SR
        f = ramps(k, *f0) * (1 + .012 * np.sin(tau * 5.6 * w) + .004 * S.lp(S.noise(k, seed), 12) * 20)
        y = voice(f, [(ramps(k, *form[0]), 110, 1.), (ramps(k, *form[1]), 150, .65), (ramps(k, *form[2]), 260, .30)], br_, seed)
        add(y * S.adsr(k, a, .1, .92, rel) * amp, x, 1., pan, send)
    MM, EH, AH, OO, AE = (300, 1000, 2300), (520, 1750, 2700), (880, 1400, 2900), (380, 900, 2500), (820, 1950, 3000)

    def f3(*seq_):      # sequence of (u, vowel) to three formant tracks
        return [[(u, v[i]) for u, v in seq_] for i in range(3)]
    baby(27.7, .42, ((0, 300), (.5, 360), (1, 330)), f3((0, MM), (.5, EH), (1, MM)), .22, .03)
    baby(29.35, 1.75, ((0, 230), (.35, 260), (.62, 345), (.85, 330), (1, 250)), f3((0, MM), (.4, MM), (.62, EH), (.9, EH), (1, MM)), .42, .06)
    baby(35.42, .55, ((0, 400), (.4, 520), (1, 430)), f3((0, OO), (1, OO)), .30, .04)
    k = int(2.0 * SR)      # the great inhale
    u = np.linspace(0, 1, k)
    add(S.svf(S.noise(k, 61), 500 + 2600 * u ** 1.6, 1.6, 1) * np.minimum(u * 5, 1) * (.15 + .85 * u ** 1.5) * np.minimum((1 - u) * 14, 1) * .55, 38.66, 1., 0, .3)
    baby(gust - .02, 2.25, ((0, 420), (.2, 455), (.7, 330), (1, 250)), f3((0, AH), (.6, AH), (1, OO)), .52, .16, rel=.3)
    baby(43.0, 3.1, ((0, 96), (.5, 82), (1, 60)), f3((0, (420, 760, 1500)), (1, (300, 620, 1300))), .42, .25, send=.8, a=.1, rel=.6)
    baby(46.40, .52, ((0, 380), (.25, 540), (.7, 500), (1, 380)), f3((0, OO), (.25, AE), (1, AE)), .55, .05, -.05)
    baby(47.02, .72, ((0, 360), (.2, 560), (.75, 520), (1, 330)), f3((0, OO), (.2, AE), (.8, AE), (1, OO)), .58, .05, -.05, seed=3)
    for x, d in ((46.95, .10), (47.80, .14), (48.34, .10), (48.72, .09)):       # sobs and sniffs
        k = int(d * SR)
        add(S.bp(S.noise(k, int(x * 30)), 1300, 4600) * np.hanning(k) * .30, x, 1., 0, .3)
    baby(48.9, .5, ((0, 300), (.4, 330), (1, 250)), f3((0, MM), (1, MM)), .12, .05, -.05)
    baby(50.55, .85, ((0, 330), (.3, 350), (1, 215)), f3((0, AH), (.6, EH), (1, MM)), .15, .3, -.05, .5)

    # ---------------------------------------------------------------- earthquake
    q = np.interp(sec, [0, 26.6, 28.2, 29.2, 29.9, 30.36, 30.6, 34.8, 35.05, 35.3, 36.6, 37.4, 40.4, 40.8, 42.9, 43.05, 60], [0, 0, .42, .30, .55, 1., .7, .7, 1.1, .8, .35, 0, 0, .8, .9, 0, 0])
    Q = up(q)
    low = S.lp(S.noise(n, 70), 60, 3) * 5.5 + S.lp(S.noise(n, 71), 150) * .8
    add(np.tanh(low * Q * (1 + .4 * np.sin(tau * 7.3 * t))) * .55, 0, 1., 0, .15)
    r_ = np.random.default_rng(72)
    for x in np.sort(r_.uniform(26.8, 37.2, 420)):         # everything rattles
        a = np.interp(x, sec, q)
        if r_.random() < a:
            add(clack(r_.uniform(.18, .5), r_.uniform(4, 13), int(r_.choice([0, 1, 1, 3])), int(x * 1000)), x, .32 * a, r_.uniform(-.9, .9), .25)
    add(S.taiko(1.2, 44), 30.36, 1., 0, .3)
    add(whoosh(.5, 200, 1500, 9), 30.05, 1., .4, .3)
    add(whoosh(1.0, 220, 2600, 10, .35), launch - .1, 1., -.1, .4)
    add(clack(.9, 32, 7, 201), land, 1.6, -.2, .3)
    add(clack(1.2, 32, 1, 202), land + .02, 1.6, -.2, .3)
    k = int(1.8 * SR)       # tyres scrabbling for grip
    w = np.arange(k) / SR
    f = 900 + 260 * np.sin(w * 9.5) - 260 * w
    sq = (np.sin(np.cumsum(f) / SR * tau) + .6 * np.sin(np.cumsum(f * 1.51) / SR * tau)) * (.6 + .4 * np.sin(tau * 31 * w))
    add(sq * np.exp(-w * 1.3) * np.clip(np.sin(w * 5.2 + .3), 0, 1) * .16, land + .08, 1., -.2, .25)
    add(clack(.5, 12, 7, 203), 38.02, .8, -.1, .3)
    add(S.mallet(50, .5, .3, 'xylo'), 38.05, .7, -.1, .3)

    # ---------------------------------------------------------------- hurricane
    w1 = np.interp(sec, [0, 40.70, 41.1, 42.0, 42.95, 43.0, 60], [0, 0, .75, 1., 1., 0, 0])
    W = up(w1)
    x = np.zeros(n)
    for i, (lo, hi, rt, qf, g_) in enumerate(((180, 420, .9, 1.2, 1.2), (420, 1100, 1.4, 3.0, .8), (900, 2300, 2.1, 7.0, .45), (1700, 3600, 3.1, 11., .25))):
        f = lo + (hi - lo) * (.5 + .5 * np.sin(tau * rt * t + i * 1.7 + 1.5 * np.sin(tau * .43 * t + i)))
        x += S.svf(S.noise(n, 80 + i), f, qf, 1) * g_
    add(x * W * .95, 0, .9, .35 * np.sin(t * 5.1), .25)
    add(S.bp(S.noise(n, 90), 250, 2400) * np.clip(np.sin(tau * 15 * t + 2 * np.sin(t * 13)), 0, 1) ** 3 * W * .35, 0, 1., .5 * np.sin(t * 9), .2)
    w2 = up(np.interp(sec, [0, 42.98, 43.1, 45.6, 46.2, 46.25, 60], [0, 0, 1., .8, .3, 0, 0]))
    y = S.svf(S.noise(n, 95), 150 + 90 * np.sin(tau * .31 * t), 1.1, 0) * 1.6 + S.svf(S.noise(n, 96), 520 + 160 * np.sin(tau * .5 * t), 9., 1) * .35
    add(y * w2 * .6, 0, .9, .3 * np.sin(t * 1.1), .5)
    for i, x in enumerate((43.5, 44.4, 45.2)):              # slow toys sailing past the lens
        add(whoosh(1.1, 90, 520, 300 + i), x - .4, 1.0, (-.7, .6, -.4)[i], .5)

    # ---------------------------------------------------------------- the last car running
    p = c['yellow_p'][:, 0]
    fin = sec >= 51.6
    v = np.where(fin, np.abs(np.gradient(p)) * 30, 0)
    v = np.where(v > 5, 0, gaussian_filter1d(v, 1.))
    g, pan, r = ear.track(c['yellow_p'], 2.6, 1.3)
    V = up(np.where(fin & (sec < 55.5), v, 0))
    f = 6 + 9.5 * V
    ph = np.cumsum(f) / SR % 1.
    cough = (np.sin(t * 2.3) + .6 * np.sin(t * 5.7) > -.7) * 1.
    on = up(np.where(fin & (sec < 55.35), 1., 0))
    x = S.bp(np.exp(-ph * 7) * np.sin(ph * tau * 7), 300, 3200) * 2.4 + S.svf(S.saw(60 + 34 * V, 0), 420 + 300 * V, 1.2, 0) * .30
    add(x * on * cough * up(g) * np.clip(.25 + V, 0, 1), 0, .62, up(pan), .2)
    trav = np.cumsum(np.where(fin, v, 0)) / 30.
    for i in np.nonzero(np.diff(np.floor(trav / .60)) > 0)[0]:       # the bent wheel complains once per turn
        k = int(.15 * SR)
        w = np.arange(k) / SR
        sq = np.sin(np.cumsum(1900 + 900 * np.sin(np.pi * w / .15)) / SR * tau) * np.hanning(k)
        add(sq * .12 + S.bp(S.noise(k, i), 1500, 4000) * np.hanning(k) * .05, i / 30., 1.1 * g[i] + .2, pan[i], .3)
    for x, f in ((54.62, .45), (54.80, .4)):
        add(clack(f, 14, 1, int(x * 100)), x, .7, -.1, .25)
    k = int(.5 * SR)
    add(S.svf(S.noise(k, 77), np.geomspace(2600, 500, k), 1.4, 1) * np.exp(-np.arange(k) / SR / .13) * .28, 55.38, 1., -.05, .3)
    k = int(.7 * SR)
    w = np.arange(k) / SR
    add(np.sin(np.cumsum(310 + 60 * np.sin(tau * 13 * w) * np.exp(-w * 5)) / SR * tau) * np.exp(-w * 6) * .16, 55.45, 1., -.05, .3)
    add(servo(.30, 240, 420), 56.32, .9, .1, .3)
    add(servo(.60, 300, 700), 56.62, 1., .1, .3)
    add(flap(2.0, 5.5, 4) * np.linspace(1, .4, int(2.0 * SR)), 57.0, .8, .15, .3)
    w = tiny_voices(1.1, 9, 480, 900, seed=404)
    for ch in range(2):
        add(w[ch], 57.75, .32, -.5 + ch, .4)

    # ---------------------------------------------------------------- the room itself
    amb = np.interp(sec, [0, .2, 2.6, 3.4, 22.9, 23.1, 25.28, 25.33, 47.5, 49.5, 59.], [0, 1, .8, 0, 0, .35, .35, 0, 0, 1., 1.])
    add((S.lp(S.noise(n, 100), 420) * .05 + S.bp(S.noise(n, 101), 2000, 5000) * .004) * up(amb), 0, 1., 0, .3)
    r_ = np.random.default_rng(110)
    for x in np.concatenate([r_.uniform(.1, 2.9, 9), r_.uniform(48.6, 59.0, 26)]):       # birds beyond the glass
        k = int(r_.uniform(.05, .13) * SR)
        w = np.linspace(0, 1, k)
        f = r_.uniform(2700, 4300) * (1 + .22 * np.sin(w * pi * r_.integers(1, 4)))
        for j in range(int(r_.integers(1, 4))):
            add(np.sin(np.cumsum(f) / SR * tau) * np.hanning(k) * .035, x + j * .15, np.interp(x, sec, amb), -.75, .8)
    for i in range(120):                                       # the alarm clock on the nightstand
        x = i * .5
        a = np.interp(x, [0, .1, 2.6, 3.0, 25.55, 25.6, 26.8, 26.85, 47.6, 49., 60], [.5, .8, .6, 0, 0, 1.9, 1.9, 0, 0, .8, .8])
        if a > .02:
            add(S.block(2300 if i % 2 else 1900, .11 * a, .03), x, 1., .6, .5)
    add(servo(.16, 260, 330), 26.22, .5, -.2, .4)              # one robot, trying not to move
    return b


def mix(cues_path, out_path):
    """Render score and foley, automate the balance, limit and write a 24-bit WAV."""
    import wave
    from . import score
    c = dict(np.load(cues_path))
    mu, fx = score.compose(c), build(c)
    ir = S.hall()
    m, f = mu.render(ir, .9), fx.render(S.hall(1.1, 1.1, 9, .006), .7)
    t = np.arange(m.shape[1]) / SR
    gm = np.interp(t, [0, 2.8, 5.0, 8.4, 8.6, 10.7, 10.8, 14.9, 15.1, 17.7, 19.85, 19.95, 22.95, 22.985, 26.8, 31.0, 37.2, 40.6, 40.8, 43.0, 46.2, 48, 60],
                   [.95, .9, 1.12, 1.12, 1.05, 1., 1.12, 1.1, .95, 1.1, 1.05, .9, .95, 0, .95, 1.05, 1., .85, .74, .9, .95, .95, 1.05])
    gf = np.interp(t, [0, 4.9, 5.0, 19.8, 19.9, 20.3, 21.2, 21.35, 22.95, 22.985, 23.05, 29, 31.1, 31.3, 35.0, 35.1, 37, 40.5, 40.8, 42.95, 43.05, 46.2, 46.3, 48, 52, 56, 60],
                   [.95, .9, .60, .60, .85, .55, .60, .85, .85, 0., 1., .95, .95, 1.7, 1.7, 1., 1.25, 1.1, .68, .68, .85, .85, .78, 1.25, 1.5, 1.2, 1.1])
    x = m * gm * .95 + f * gf
    # the cut to black takes the room with it
    x *= np.interp(t, [0, .04, 58.99, 59.03, 59.08, 59.8, 60], [0, 1, 1, .25, 1., .8, 0])
    x = np.stack([S.hp(q, 28) for q in x])
    # programme level, soft knee, look-ahead limiter
    lv = np.sqrt(np.mean(x[:, (np.abs(x).max(0) > .02)] ** 2))
    x = x * (.155 / lv)
    x = np.tanh(x * 1.05) * .98
    pk = np.abs(x).max(0)
    from scipy.ndimage import maximum_filter1d, uniform_filter1d
    env = uniform_filter1d(maximum_filter1d(pk, 480), 480)
    x = x * np.minimum(1, .89 / np.maximum(env, 1e-6))
    y = (np.clip(x, -1, 1).T * (2 ** 23 - 1)).astype(np.int32)
    raw = y.astype('<i4').tobytes()
    raw = np.frombuffer(raw, np.uint8).reshape(-1, 4)[:, :3].tobytes()
    with wave.open(out_path, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(3)
        w.setframerate(SR)
        w.writeframes(raw)
    return x
