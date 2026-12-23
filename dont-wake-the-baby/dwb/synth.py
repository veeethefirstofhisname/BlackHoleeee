"""A small software orchestra: oscillators, filters, instruments and a synthetic hall.

No samples are used anywhere. Every function returns a mono float array at SR.
"""
from math import pi, tau

import numba
import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

SR = 48000
J = numba.njit(fastmath=True, cache=True)
rng = np.random.default_rng(1)


def hz(m):
    return 440. * 2 ** ((np.asarray(m, float) - 69) / 12)


def t_(d):
    return np.arange(int(d * SR)) / SR


@J
def saw(f, ph):
    """Band-limited sawtooth from a per-sample frequency array (polyBLEP)."""
    o = np.empty(len(f))
    for i in range(len(f)):
        dt = f[i] / 48000.
        ph += dt
        if ph >= 1:
            ph -= 1
        y = 2 * ph - 1
        if ph < dt:
            q = ph / dt
            y -= q + q - q * q - 1
        elif ph > 1 - dt:
            q = (ph - 1) / dt
            y -= q * q + q + q + 1
        o[i] = y
    return o


@J
def svf(x, fc, q, mode):
    """Time-varying state-variable filter. mode 0 low, 1 band, 2 high."""
    o = np.empty(len(x))
    a = b = 0.
    for i in range(len(x)):
        g = np.tan(np.pi * min(fc[i], 21000.) / 48000.)
        k = 1 / q
        h = (x[i] - (g + k) * a - b) / (1 + g * (g + k))
        v = g * h + a
        a = g * h + v
        w = g * v + b
        b = g * v + w
        o[i] = w if mode == 0 else (v if mode == 1 else h)
    return o


@J
def ks(n, period, damp, x):
    """Karplus-Strong string excited by the burst x."""
    m = int(period)
    fr = period - m
    buf = np.zeros(m + 2)
    o = np.empty(n)
    p = 0
    last = 0.
    for i in range(n):
        q = (p + 1) % (m + 1)
        y = buf[p] * (1 - fr) + buf[q] * fr
        s = damp * (.5 * y + .5 * last)
        last = y
        buf[p] = s + (x[i] if i < len(x) else 0.)
        o[i] = y
        p = q
    return o


def lp(x, f, order=2):
    return sosfilt(butter(order, min(f, SR * .48), 'low', fs=SR, output='sos'), x)


def hp(x, f, order=2):
    return sosfilt(butter(order, f, 'high', fs=SR, output='sos'), x)


def bp(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, min(hi, SR * .48)], 'band', fs=SR, output='sos'), x)


def noise(n, seed=None):
    return (np.random.default_rng(seed) if seed is not None else rng).normal(0, 1, int(n))


def adsr(n, a, d, s, r):
    """Envelope over n samples with the release inside the note."""
    a, d, r = (max(int(x * SR), 1) for x in (a, d, r))
    e = np.full(n, float(s))
    k = min(a, n)
    e[:k] = np.linspace(0, 1, a)[:k] ** .8
    if n > a:
        k = min(d, n - a)
        e[a:a + k] = 1 + (s - 1) * (1 - np.exp(-4 * np.linspace(0, 1, d)[:k]))
    k = min(r, n)
    e[n - k:] *= np.linspace(1, 0, k) ** 1.5
    return e


def glide(m, n, scoop=0., vib=0., rate=5.4, delay=.12, seed=0):
    """Per-sample pitch: note m with an optional scoop from below and delayed vibrato."""
    t = np.arange(n) / SR
    c = -scoop * np.exp(-t / .035) + vib * np.sin(tau * rate * t + seed) * np.clip((t - delay) / .25, 0, 1)
    return hz(m + c)


# ---------------------------------------------------------------- instruments

def strings(m, d, v=.7, short=False, seed=0, bright=1.):
    n = int((d + (.10 if short else .28)) * SR)
    o = np.zeros(n)
    r = np.random.default_rng(seed + int(m * 7))
    for i in range(5):
        f = glide(m + r.normal(0, .055), n, .15 if short else .05, .0 if short else .09, 5.2 + r.uniform(-.5, .5), seed=r.uniform(0, 6))
        o += saw(f, r.random())
    fc = np.full(n, min((900 + 5.5 * hz(m)) * bright * (.55 + .8 * v), 12000.))
    if short:
        fc = fc * (.7 + 1.1 * np.exp(-np.arange(n) / SR / .05))
    o = svf(o, fc, .75, 0)
    o = o + .45 * bp(o, 260, 520) + .30 * bp(o, 2200, 3600)
    e = adsr(n, .008, .09, .35, .10) if short else adsr(n, .09, .3, .85, .28)
    return o * e * v * .17


def pizz(m, d=.5, v=.8, seed=0):
    n = int(max(d, .45) * SR)
    f = hz(m)
    b = lp(noise(int(SR / f) + 1, seed + int(m)), 3800 + 2500 * v)
    o = ks(n, SR / f - .5, .985 if m < 60 else .975, b)
    return hp(o, 60) * np.exp(-np.arange(n) / SR * 5.5) * v * .55


def harp(m, d=1.4, v=.7, seed=0):
    n = int(d * SR)
    f = hz(m)
    o = ks(n, SR / f - .5, .9965, lp(noise(int(SR / f) + 1, seed + int(m)), 6500))
    return hp(o, 90) * v * .42 * np.linspace(1, 0, n) ** .5


def brass(m, d, v=.8, low=False, seed=0):
    n = int((d + .10) * SR)
    t = np.arange(n) / SR
    r = np.random.default_rng(seed + int(m * 3))
    o = sum(saw(glide(m + r.normal(0, .045), n, .45, .07, 5.0, .25, r.uniform(0, 6)), r.random()) for _ in range(3))
    e = adsr(n, .028 if not low else .045, .16, .72, .10)
    f = hz(m)
    fc = f * (1.6 + (7.5 if not low else 5.) * v * e ** 1.3 * (1 + .5 * np.exp(-t / .06)))
    o = svf(o, np.clip(fc, 80, 14000), 1.0, 0)
    return np.tanh(o * .8) * e * v * .34


def flute(m, d, v=.6, seed=0):
    n = int((d + .08) * SR)
    f = glide(m, n, .25, .14, 5.6, .10, seed)
    p = np.cumsum(f) / SR * tau
    o = np.sin(p) + .28 * np.sin(2 * p) + .10 * np.sin(3 * p) + .05 * bp(noise(n, seed + 5), 2000, 7000)
    return o * adsr(n, .03, .1, .8, .08) * v * .26


def reed(m, d, v=.6, dark=False, seed=0):
    """Clarinet (dark: bassoon)."""
    n = int((d + .06) * SR)
    f = glide(m, n, .20, .05, 5., .2, seed)
    p = np.cumsum(f) / SR * tau
    o = np.sin(p) + .42 * np.sin(3 * p) + .24 * np.sin(5 * p) + .12 * np.sin(7 * p) + (.45 * np.sin(2 * p) + .30 * np.sin(4 * p) if dark else 0)
    return lp(o, 3200 if not dark else 2200) * adsr(n, .02, .08, .8, .06) * v * .28


def mallet(m, d=1.2, v=.7, kind='glock'):
    P = dict(glock=((1, 1., 1.), (2.76, .5, .45), (5.40, .28, .22), (8.93, .12, .12)), xylo=((1, 1., .16), (3.01, .55, .09), (6.2, .22, .05)), box=((1, 1., .9), (2.0, .22, .5), (5.98, .20, .25), (9.1, .06, .1)),
             marimba=((1, 1., .34), (3.98, .32, .12), (9.6, .08, .05)), toy=((1, 1., .28), (2.92, .7, .18), (5.1, .45, .10), (7.7, .25, .06)))[kind]
    n = int(d * SR)
    t = np.arange(n) / SR
    f = hz(m)
    o = sum(a * np.sin(tau * f * r * t) * np.exp(-t / max(k * (440 / f) ** .3, .02)) for r, a, k in P if f * r < 20000)
    c = int(.004 * SR)
    o[:c] += noise(c, int(m)) * np.linspace(.25, 0, c)
    return o * v * .30


def choir(m, d, v=.6, vowel='ah', seed=0):
    n = int((d + .4) * SR)
    r = np.random.default_rng(seed + int(m))
    o = sum(saw(glide(m + r.normal(0, .08), n, .2, .16, 5.3 + r.uniform(-.6, .6), .2, r.uniform(0, 6)), r.random()) for _ in range(6))
    F = dict(ah=((730, 1.), (1090, .55), (2440, .25)), oo=((320, 1.), (870, .30), (2240, .10)), ee=((290, .9), (2300, .5), (3000, .3)))[vowel]
    y = sum(a * bp(o, f * .88, f * 1.13) for f, a in F) + .10 * lp(o, 700)
    return y * adsr(n, .22, .3, .9, .40) * v * .30


def lead(m, d, v=.6):
    """Toy piano melody voice: square with a cheap warble."""
    n = int(d * SR)
    p = np.cumsum(glide(m, n, 0, .12, 9., .0)) / SR
    o = np.sign(np.sin(tau * p)) * .6 + np.sign(np.sin(tau * p * 2.003)) * .25
    return lp(o, 5200) * adsr(n, .003, .05, .6, .02) * v * .22


# ---------------------------------------------------------------- percussion

def timp(m, d=1.3, v=.9):
    n = int(d * SR)
    t = np.arange(n) / SR
    f = hz(m)
    p = tau * np.cumsum(f * (1 + .05 * np.exp(-t / .03))) / SR
    o = np.sin(p) * np.exp(-t / .45) + .5 * np.sin(p * 1.504) * np.exp(-t / .28) + .3 * np.sin(p * 1.98) * np.exp(-t / .2)
    o[:int(.02 * SR)] += lp(noise(int(.02 * SR), 3), 900) * .8
    return o * v * .55


def kick(v=1., f=52., d=.7):
    t = t_(d)
    p = tau * np.cumsum(f * (1 + 1.6 * np.exp(-t / .022))) / SR
    return (np.sin(p) * np.exp(-t / .20) + lp(noise(len(t), 9), 1500) * np.exp(-t / .008) * .5) * v * .8


def taiko(v=1., f=78.):
    t = t_(.8)
    p = tau * np.cumsum(f * (1 + .7 * np.exp(-t / .03))) / SR
    return np.tanh((np.sin(p) * np.exp(-t / .22) + bp(noise(len(t), 11), 150, 900) * np.exp(-t / .05) * .6) * 1.6) * v * .55


def snare(v=.8, d=.18, seed=0):
    t = t_(d)
    return (hp(noise(len(t), 20 + seed), 1500) * np.exp(-t / (d * .32)) * .55 + (np.sin(tau * 190 * t) + .6 * np.sin(tau * 335 * t)) * np.exp(-t / .035) * .5) * v * .42


def cymbal(v=.7, d=2.2, seed=0, bright=1.):
    n = int(d * SR)
    t = np.arange(n) / SR
    o = hp(noise(n, 40 + seed), 3800 * bright) * .6
    for f in (3187, 4211, 5347, 6733, 8171, 9833):
        o += .10 * np.sign(np.sin(tau * f * bright * t + seed))
    return hp(o, 3000) * np.exp(-t / (d * .28)) * v * .24


def swell(d, v=.7, seed=0):
    """Reversed cymbal."""
    return cymbal(v, d, seed)[::-1] * np.linspace(0, 1, int(d * SR)) ** 1.5 * 1.5


def hat(v=.4, d=.05, seed=0):
    t = t_(d)
    return hp(noise(len(t), 60 + seed), 7000) * np.exp(-t / (d * .3)) * v * .25


def block(f=900, v=.7, d=.09):
    t = t_(d)
    return (np.sin(tau * f * t) + .5 * np.sin(tau * f * 2.7 * t)) * np.exp(-t / .018) * v * .5


# ---------------------------------------------------------------- space

def hall(d=1.7, bright=1., seed=5, pre=.012):
    """Stereo impulse response with frequency-dependent decay."""
    n = int(d * SR)
    t = np.arange(n) / SR
    out = []
    for ch in range(2):
        r = np.random.default_rng(seed + ch)
        x = r.normal(0, 1, n)
        y = lp(x, 500) * np.exp(-t / (d * .24)) * 1.5 + bp(x, 500, 3000) * np.exp(-t / (d * .19)) + hp(x, 3000) * np.exp(-t / (d * .10)) * .6 * bright
        for _ in range(9):
            k = int(r.uniform(.006, .06) * SR)
            y[k] += r.choice([-1, 1]) * r.uniform(2, 5)
        out.append(np.concatenate([np.zeros(int(pre * SR)), y]) / np.sqrt(np.sum(y ** 2)))
    return np.stack(out)


class Bus:
    """Stereo bus with sample-accurate placement and a shared reverb send."""

    def __init__(self, secs):
        self.n = int(secs * SR)
        self.d = np.zeros((2, self.n + SR * 4))
        self.w = np.zeros((2, self.n + SR * 4))

    def add(self, x, t, g=1., pan=0., send=.25):
        """pan is -1..1, a scalar or a per-sample array."""
        i = int(t * SR)
        if i < 0:
            x = x[-i:]
            pan = pan[-i:] if np.ndim(pan) else pan
            i = 0
        k = min(len(x), self.d.shape[1] - i)
        if k <= 0:
            return
        x = x[:k] * g
        p = (np.clip(pan[:k] if np.ndim(pan) else pan, -1, 1) + 1) * pi / 4
        L, R = np.cos(p) * 1.414, np.sin(p) * 1.414
        self.d[0, i:i + k] += x * L
        self.d[1, i:i + k] += x * R
        self.w[0, i:i + k] += x * L * send
        self.w[1, i:i + k] += x * R * send

    def render(self, ir, wet=1.):
        w = np.stack([fftconvolve(self.w[c], ir[c])[:self.d.shape[1]] for c in range(2)])
        return (self.d + w * wet)[:, :self.n]
