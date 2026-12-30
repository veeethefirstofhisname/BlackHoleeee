"""Every sound in FRAMEBREAK, synthesised from nothing: struck modes, filtered noise, grains of clay, bubbles and plucked strings.

usage: synth.py [--sheet out.png]     writes assets/audio/*.mp3 and sounds.json (needs numpy, scipy, ffmpeg)
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

SR = 44100
OUT = Path(__file__).resolve().parents[2] / 'assets' / 'audio'
rng = np.random.default_rng(20)
T = lambda d: np.arange(int(d * SR)) / SR


def noise(d): return rng.uniform(-1, 1, int(d * SR))
def filt(x, lo=None, hi=None, order=2):
    if lo and hi: s = butter(order, [lo, min(hi, 21000)], 'band', fs=SR, output='sos')
    elif lo: s = butter(order, lo, 'high', fs=SR, output='sos')
    else: s = butter(order, min(hi, 21000), 'low', fs=SR, output='sos')
    return sosfilt(s, x)
def dec(d, tau, att=.0008):
    t = T(d); return np.minimum(1, t / att) * np.exp(-np.maximum(0, t - att) / tau)
def sat(x, k=1.5): return np.tanh(x * k) / np.tanh(k)
def norm(x, p=.9): return x * (p / (np.abs(x).max() + 1e-9))
def pad(x, n): return x[:n] if len(x) >= n else np.concatenate([x, np.zeros(n - len(x))])
def soft(x):
    """Layers end at different times: ease each one out so none of them clicks."""
    k = min(len(x) // 6, int(.012 * SR)); y = np.array(x, float); y[len(y) - k:] *= np.linspace(1, 0, k) ** 2 if k else 1; return y
def mix(*xs):
    n = max(len(x) for x in xs); return sum(pad(soft(x), n) for x in xs)
def at(x, s): return np.concatenate([np.zeros(int(s * SR)), x])
def fade(x, i=.002, o=.02):
    x = x.copy(); a, b = int(i * SR), int(o * SR); x[:a] *= np.linspace(0, 1, a) if a else 1; x[-b:] *= np.linspace(1, 0, b); return x
def sweep(d, f0, f1, k=1.0):
    t = T(d) / d; f = f0 * (f1 / f0) ** (t ** k); return np.sin(2 * np.pi * np.cumsum(f) / SR)
def swept_noise(d, f0, f1, q=.5, k=1.0, shape=None):
    """Noise whose band centre glides: overlapping windows, each filtered on its own."""
    n = int(d * SR); w = 1024; h = w // 2; out = np.zeros(n + w); win = np.hanning(w); src = noise(d + w / SR + .1)
    for i in range(0, n, h):
        f = f0 * (f1 / f0) ** ((i / n) ** k); seg = np.fft.rfft(src[i:i + w] * win); fr = np.fft.rfftfreq(w, 1 / SR)
        seg *= np.exp(-.5 * (np.log(np.maximum(fr, 20) / f) / q) ** 2); out[i:i + w] += np.fft.irfft(seg, w)
    x = out[:n]; return x if shape is None else x * shape(np.linspace(0, 1, n))
def modal(d, freqs, taus, amps, jitter=.0):
    t = T(d); x = np.zeros_like(t)
    for f, tau, a in zip(freqs, taus, amps): x += a * np.sin(2 * np.pi * f * (1 + rng.uniform(-jitter, jitter)) * t + rng.uniform(0, 6.28)) * np.exp(-t / tau)
    return x
def metal(d, f, n=14, tau=.4, bright=.75, spread=1.0):
    r = np.sort(rng.uniform(1, 11 * spread, n)); r[0] = 1; return modal(d, f * r, tau / r ** .55, bright ** np.arange(n) * rng.uniform(.5, 1, n), .003)
def thump(d, f0, f1, tau, click=.3): return mix(sweep(d, f0, f1, .35) * dec(d, tau), click * filt(noise(.012), 900, 6000) * dec(.012, .004))
def grains(d, n, f=(300, 1800), g=(.004, .02), env=lambda u: 1 - u, q=.6):
    x = np.zeros(int(d * SR) + 4000)
    for _ in range(n):
        u = rng.random(); l = rng.uniform(*g); fr = rng.uniform(*f); s = int(u * d * SR); w = filt(noise(l), fr * .7, fr * 1.5) * np.hanning(int(l * SR)); x[s:s + len(w)] += w * env(u) * rng.uniform(.3, 1)
    return x[:int(d * SR)]
def bubbles(d, n, f=(350, 2400), env=lambda u: 1 - u, rise=.35):
    x = np.zeros(int(d * SR) + int(.2 * SR))
    for _ in range(n):
        u = rng.random() ** 1.2; fr = np.exp(rng.uniform(np.log(f[0]), np.log(f[1]))); l = min(.16, 26 / fr); t = T(l); w = np.sin(2 * np.pi * (fr * t + .5 * fr * rise * t * t / l)) * np.exp(-t * fr * .06) * np.minimum(1, t * 900); s = int(u * d * SR); x[s:s + len(w)] += w * env(u) * rng.uniform(.25, 1)
    return x[:int(d * SR)]
def verb(x, d=.5, wet=.18, lo=250, hi=6500):
    ir = filt(noise(d), lo, hi) * np.exp(-T(d) / (d * .24)); ir /= np.sqrt((ir ** 2).sum()); y = fftconvolve(x, ir); return mix(x, wet * y)
def pluck(f, d, bright=.5, damp=.996, seed=None):
    n = int(SR / f); r = np.random.default_rng(seed) if seed is not None else rng; b = r.uniform(-1, 1, n); b = filt(np.tile(b, 3), None, 2500 + 9000 * bright)[n:2 * n]; N = int(d * SR); y = np.empty(N); y[:n] = b
    for i in range(n, N, n):                                 # one period at a time
        p = y[i - n:i]; q = damp * .5 * (p + np.roll(p, 1)); y[i:i + n] = q[:min(n, N - i)]
    return y


S = {}
def add(name, x, gain=1.0, **k): S[name] = (fade(norm(np.asarray(x)), .0006, .02), dict(gain=gain, **k))
def vary(name, f, n=3, gain=1.0):
    for i in range(n): add(f'{name}~{i}', f(i), gain)

# -- contact ---------------------------------------------------------------------------------------------------------------
vary('punch_light', lambda i: verb(sat(mix(1.0 * thump(.16, 210 - 14 * i, 78, .040, .5), .8 * filt(noise(.05), 500, 3800) * dec(.05, .010), .3 * at(filt(noise(.05), 1800, 7000) * dec(.05, .007), .003)), 2.2), .25, .10), gain=.85)
vary('punch_heavy', lambda i: verb(sat(mix(1.2 * thump(.42, 170 - 9 * i, 42, .105, .7), 1.0 * filt(noise(.09), 220, 2600) * dec(.09, .020), .55 * at(filt(noise(.12), 1200, 6500) * dec(.12, .014), .004), .35 * at(metal(.25, 310 + 30 * i, 9, .06), .002)), 2.8), .4, .16), gain=1.0)
vary('slash_light', lambda i: verb(mix(.9 * swept_noise(.16, 2600, 7600, .32, .8, lambda u: np.sin(np.pi * u ** .45) ** 1.4), .5 * at(filt(noise(.06), 700, 3000) * dec(.06, .012), .035), .25 * at(metal(.3, 2400 + 170 * i, 8, .10), .03)), .3, .14), gain=.75)
vary('slash_heavy', lambda i: verb(sat(mix(1.0 * swept_noise(.30, 1500, 6800, .38, .7, lambda u: np.sin(np.pi * u ** .5) ** 1.3), .9 * at(thump(.30, 150, 50, .07, .4), .05), .7 * at(filt(noise(.16), 500, 3500) * dec(.16, .028), .05), .35 * at(metal(.7, 1800 + 120 * i, 11, .28), .05)), 1.6), .5, .2), gain=.95)
vary('blade_light', lambda i: verb(mix(.7 * metal(.35, 2900 + 260 * i, 13, .11), .8 * filt(noise(.05), 3000, 12000) * dec(.05, .007), .5 * thump(.10, 240, 110, .025, .2)), .3, .12), gain=.7)
vary('blade_heavy', lambda i: verb(sat(mix(.8 * metal(.8, 1750 + 150 * i, 16, .30), .9 * filt(noise(.10), 2000, 11000) * dec(.10, .013), 1.0 * thump(.30, 170, 52, .07, .5), .35 * at(grains(.35, 40, (3000, 9000), (.001, .004)), .02)), 1.7), .5, .18), gain=.95)
vary('splash_light', lambda i: verb(mix(.9 * filt(noise(.16), 900, 7000) * dec(.16, .032, .003), .8 * bubbles(.28, 24, (500, 2600)), .6 * thump(.10, 230, 110, .026, .1)), .3, .12), gain=.75)
vary('splash_heavy', lambda i: verb(sat(mix(1.0 * filt(noise(.42), 500, 6500) * dec(.42, .085, .004), 1.0 * bubbles(.65, 70, (260, 2200)), .9 * thump(.30, 150, 48, .08, .2), .4 * at(filt(noise(.5), 3000, 10000) * dec(.5, .14, .05), .05)), 1.5), .5, .18), gain=.95)
vary('mat_clay', lambda i: mix(.8 * grains(.20, 60, (180, 1100), (.006, .022)), .5 * filt(noise(.12), 150, 700) * dec(.12, .03, .004)), gain=.7)
vary('mat_ink', lambda i: mix(.7 * grains(.22, 60, (900, 5200), (.002, .008)), .5 * bubbles(.20, 14, (500, 1700)), .4 * filt(noise(.10), 1500, 6000) * dec(.10, .02, .002)), gain=.6)
vary('mat_steel', lambda i: mix(.8 * metal(.42, 640 + 90 * i, 14, .16), .5 * grains(.30, 30, (2500, 9000), (.001, .004))), gain=.6)
vary('mat_water', lambda i: mix(.9 * bubbles(.34, 34, (420, 3000)), .4 * filt(noise(.20), 2000, 9000) * dec(.20, .05, .008)), gain=.6)
add('thump', sat(thump(.5, 105, 32, .14, .15), 2.0), .9)
add('counter', verb(mix(metal(.5, 1180, 10, .18), .6 * sweep(.16, 500, 1500) * dec(.16, .05)), .4, .2), .55)
add('piston', verb(sat(mix(.9 * thump(.18, 260, 60, .045, .8), .8 * filt(noise(.30), 1800, 9000) * dec(.30, .075, .002), .5 * metal(.22, 420, 9, .07)), 1.8), .3, .1), .85)
vary('block_light', lambda i: verb(mix(.9 * thump(.10, 300, 150, .022, .6), .7 * filt(noise(.05), 700, 4200) * dec(.05, .010), .3 * metal(.16, 900 + 80 * i, 8, .05)), .2, .1), gain=.7)
add('block_heavy', verb(sat(mix(1.0 * thump(.24, 220, 80, .05, .8), .8 * filt(noise(.09), 400, 3600) * dec(.09, .017), .5 * metal(.34, 620, 11, .11)), 1.8), .3, .14), .9)
add('guardbreak', verb(sat(mix(1.0 * metal(1.1, 540, 20, .34, .85), .9 * grains(.7, 90, (1800, 9500), (.002, .008)), 1.0 * thump(.35, 160, 44, .09, .6)), 1.7), .6, .22), 1.0)
add('parry', verb(mix(1.0 * metal(1.5, 1960, 12, .62, .82, .8), .5 * metal(1.2, 3320, 8, .4), .7 * filt(noise(.04), 4000, 14000) * dec(.04, .006)), .7, .28), .8)
add('absorb', verb(sat(mix(1.0 * sweep(.5, 60, 190, 1.6) * dec(.5, .22, .02), .8 * grains(.4, 80, (160, 800), (.01, .03), lambda u: u), .4 * filt(noise(.10), 200, 1600) * dec(.10, .02)), 1.6), .3, .1), .9)
add('trap', verb(mix(.9 * metal(.7, 1420, 11, .26), .7 * swept_noise(.22, 900, 5000, .4, 1, lambda u: u ** 2), .5 * at(thump(.12, 260, 120, .03), .02)), .5, .22), .75)
add('ink_block', verb(mix(.9 * thump(.18, 190, 80, .05, .2), .9 * swept_noise(.20, 3800, 900, .5, 1, lambda u: (1 - u) ** 1.5), .5 * bubbles(.2, 12, (400, 1200))), .3, .14), .8)
add('armour', verb(sat(mix(.9 * metal(.4, 380, 12, .12), .8 * thump(.2, 190, 70, .05, .6)), 1.8), .3, .12), .8)
add('grab', mix(.8 * filt(noise(.16), 300, 2600) * dec(.16, .04, .01), .6 * grains(.22, 40, (400, 2200), (.004, .014)), .5 * thump(.10, 150, 90, .03, .1)), .7)
vary('bodyfall', lambda i: verb(sat(mix(1.1 * thump(.36, 120, 40, .09, .3), .7 * at(thump(.25, 95, 46, .06, .2), .07 + .02 * i), .6 * filt(noise(.20), 180, 1500) * dec(.20, .04, .003)), 1.7), .4, .14), n=2, gain=.9)
add('slam', verb(sat(mix(1.4 * thump(.7, 95, 28, .20, .5), .8 * filt(noise(.30), 120, 1800) * dec(.30, .06), .6 * at(grains(.7, 90, (400, 3500), (.004, .02)), .04), .35 * at(metal(.8, 190, 12, .3), .01)), 2.2), .7, .22), 1.0)
add('land', mix(.9 * thump(.14, 130, 60, .035, .3), .5 * filt(noise(.08), 300, 2200) * dec(.08, .018)), .7)
add('crash', verb(mix(*[at(rng.uniform(.4, 1) * metal(.5, rng.uniform(300, 1400), 9, .12), rng.uniform(0, .5)) for _ in range(9)], .8 * grains(.8, 80, (500, 6000), (.003, .02)), *[at(.8 * thump(.2, 200, 90, .05, .6), s) for s in (.05, .21, .34)]), .7, .25), .85)
add('jump', mix(.7 * swept_noise(.16, 500, 1800, .5, 1, lambda u: np.sin(np.pi * u)), .4 * thump(.08, 140, 90, .02)), .6)
add('dash', mix(.9 * swept_noise(.22, 380, 1500, .5, 1, lambda u: np.sin(np.pi * u ** .6)), .4 * grains(.2, 30, (300, 1500))), .7)
add('dash_ink', mix(.9 * swept_noise(.26, 900, 4200, .4, 1, lambda u: np.sin(np.pi * u ** .6)), .4 * bubbles(.2, 9, (600, 1600))), .65)
add('dash_steel', mix(.8 * swept_noise(.26, 1500, 5200, .35, 1, lambda u: (1 - u) ** 1.4), .4 * sweep(.24, 260, 900) * dec(.24, .09, .02), .25 * metal(.2, 900, 7, .05)), .6)
add('dash_water', mix(.8 * swept_noise(.30, 700, 3200, .5, 1, lambda u: np.sin(np.pi * u ** .6)), .7 * bubbles(.32, 26, (420, 2100))), .65)
add('wall', verb(sat(mix(1.2 * thump(.5, 130, 38, .13, .6), .8 * at(metal(.9, 230, 14, .30), .01), .6 * filt(noise(.20), 200, 2400) * dec(.20, .04), .4 * at(grains(.5, 40, (1500, 6000), (.002, .008)), .05)), 2), .6, .22), 1.0)
add('ringout', verb(mix(.9 * swept_noise(.7, 1800, 260, .5, 1, lambda u: np.sin(np.pi * u ** .7)), .4 * sweep(.6, 420, 120) * dec(.6, .25, .05)), .5, .2), .8)
add('empty', mix(.7 * thump(.05, 420, 300, .012, .6), .6 * at(thump(.05, 380, 280, .010, .5), .07)), .5)
add('super_start', verb(mix(1.0 * sweep(.75, 46, 128, 1.8) * dec(.75, .4, .05), .8 * swept_noise(.55, 260, 5200, .5, 1.4, lambda u: u ** 2.2), .7 * at(metal(1.1, 880, 12, .4), .30)), .8, .3), .95)
add('super_hit', verb(sat(mix(1.3 * thump(.9, 88, 26, .26, .5), .9 * filt(noise(.24), 300, 5000) * dec(.24, .04), .6 * metal(1.0, 330, 16, .3)), 2), .9, .3), 1.0)
add('super_outlaw', verb(mix(.9 * grains(.7, 120, (140, 900), (.01, .03), lambda u: u), .8 * filt(noise(.6), 1600, 8000) * dec(.6, .18, .05), .7 * at(thump(.2, 190, 60, .06, .8), .42)), .5, .15), .85)
add('super_ronin', verb(mix(.9 * swept_noise(.8, 700, 3000, .4, 1, lambda u: np.sin(np.pi * u) ** 1.5), 1.0 * at(metal(1.3, 1320, 10, .6, .8, .7), .22), .5 * bubbles(.6, 20, (300, 900))), .8, .3), .8)
add('super_hunter', verb(sat(mix(.8 * sum(np.sign(sweep(.8, f, f * 2.4, 1.4)) * .3 for f in (110, 165, 221)) * dec(.8, .5, .05), .7 * at(metal(.6, 720, 12, .2), .1), .6 * at(filt(noise(.35), 2500, 11000) * dec(.35, .1), .38)), 1.4), .5, .18), .75)
add('super_tempest', verb(mix(1.0 * bubbles(1.0, 120, (180, 1500), lambda u: .3 + u), .8 * swept_noise(.95, 300, 2600, .6, 1.2, lambda u: u ** 1.4)), .8, .3), .85)
add('throw', mix(.9 * swept_noise(.30, 420, 1700, .5, 1, lambda u: np.sin(np.pi * u ** .8)), .4 * grains(.3, 40, (500, 2600))), .7)
add('plate', verb(mix(.9 * metal(.5, 760, 14, .16), .5 * at(metal(.4, 1130, 12, .12), .05), .6 * grains(.25, 30, (2500, 8000), (.001, .004))), .3, .14), .75)
vary('plate_drop', lambda i: mix(.9 * metal(.35, 980 + 240 * i, 11, .10), .4 * thump(.05, 400, 240, .012, .5)), gain=.6)
add('recall', verb(mix(*[at(.8 * metal(.2, 700 + 130 * k, 9, .05), .035 * k) for k in range(6)], .8 * at(thump(.12, 260, 130, .03, .6), .20), .5 * swept_noise(.24, 5200, 900, .4)), .3, .12), .75)
add('arm_dock', verb(sat(mix(1.0 * thump(.12, 300, 120, .028, .9), .8 * metal(.35, 540, 12, .09), .6 * at(filt(noise(.16), 2500, 9000) * dec(.16, .04), .04), .5 * at(thump(.05, 700, 500, .01, .6), .10)), 1.6), .3, .1), .85)
add('ink_cast', verb(mix(1.0 * swept_noise(.42, 2600, 700, .45, .8, lambda u: (1 - u) ** 1.2 * np.minimum(1, u * 14)), .5 * bubbles(.4, 26, (380, 1400)), .4 * metal(.5, 2100, 7, .14)), .5, .2), .8)
add('ink_stroke', mix(.9 * filt(noise(.5), 1800, 7500) * np.interp(T(.5), [0, .03, .2, .42, .5], [0, 1, .5, .3, 0]) * (1 + .5 * np.sin(T(.5) * 260)), .4 * bubbles(.3, 10, (500, 1300))), .65)
add('rocket', verb(sat(mix(1.0 * thump(.3, 230, 60, .07, .9), 1.0 * filt(noise(.95), 500, 5000) * dec(.95, .30, .004), .6 * filt(noise(.9), 60, 260) * dec(.9, .3, .01) * 3), 1.6), .4, .15), .95)
add('detach', verb(sat(mix(1.1 * thump(.4, 180, 46, .1, .9), *[at(.7 * metal(.35, rng.uniform(600, 1700), 10, .10), .012 * k) for k in range(8)], .8 * filt(noise(.35), 1500, 9000) * dec(.35, .08)), 1.7), .5, .2), .95)
add('lance', verb(sat(mix(1.0 * filt(noise(.62), 700, 7200) * np.interp(T(.62), [0, .02, .35, .62], [0, 1, .55, 0]), .9 * bubbles(.6, 60, (300, 1900)), .5 * thump(.2, 190, 80, .05)), 1.4), .4, .16), .9)
vary('whoosh_heavy', lambda i: swept_noise(.26, 300 + 40 * i, 950, .5, 1, lambda u: np.sin(np.pi * u ** 1.2) ** 1.6), gain=.75)
vary('whoosh_blade', lambda i: mix(swept_noise(.19, 1500 + 200 * i, 5200, .28, 1, lambda u: np.sin(np.pi * u ** 1.1) ** 1.8), .10 * at(metal(.25, 3200, 6, .08), .06)), gain=.6)
vary('whoosh_blade2', lambda i: mix(swept_noise(.15, 2300 + 260 * i, 7200, .25, 1, lambda u: np.sin(np.pi * u) ** 1.8), .12 * metal(.18, 4100, 6, .05)), gain=.55)
vary('whoosh_water', lambda i: mix(.8 * swept_noise(.26, 600 + 60 * i, 2400, .5, 1, lambda u: np.sin(np.pi * u) ** 1.5), .4 * bubbles(.26, 14, (600, 2400))), gain=.65)
vary('step_boot', lambda i: mix(.9 * thump(.09, 120 + 12 * i, 62, .022, .4), .5 * filt(noise(.05), 400, 2600) * dec(.05, .010), .12 * metal(.10, 1500, 6, .03)), gain=.7)
vary('step_sandal', lambda i: mix(.7 * thump(.06, 240 + 30 * i, 140, .014, .5), .5 * at(filt(noise(.08), 900, 5000) * dec(.08, .018, .006), .012)), gain=.6)
vary('step_metal', lambda i: mix(.6 * thump(.06, 210, 120, .016, .5), .45 * metal(.14, 1250 + 160 * i, 9, .035), .2 * at(sweep(.05, 700, 1100) * dec(.05, .02, .004), .02)), gain=.6)
vary('step_water', lambda i: mix(.5 * thump(.06, 170, 110, .015, .2), .6 * filt(noise(.09), 1200, 6000) * dec(.09, .02, .004), .6 * bubbles(.12, 7, (700, 2400))), gain=.6)
add('charge_outlaw', mix(.8 * grains(.42, 60, (900, 3000), (.003, .010), lambda u: .3 + u), .7 * filt(noise(.42), 2500, 9000) * np.linspace(.1, 1, int(.42 * SR)) ** 2, *[at(.6 * thump(.04, 500 + 60 * k, 380, .009, .7), .06 * k) for k in range(6)]), .7)
add('charge_ronin', verb(mix(.7 * swept_noise(.45, 700, 2600, .3, 1.3, lambda u: u ** 2), .5 * metal(.6, 1760, 6, .3)), .4, .2), .6)
add('charge_hunter', mix(.7 * sweep(.42, 160, 1300, 1.3) * np.linspace(.2, 1, int(.42 * SR)) ** 1.5, .35 * np.sign(sweep(.42, 80, 650, 1.3)) * np.linspace(0, .6, int(.42 * SR)), .4 * grains(.4, 40, (3000, 9000), (.001, .003), lambda u: u)), .55)
add('charge_tempest', mix(.8 * bubbles(.55, 60, (260, 1500), lambda u: .2 + u), .6 * swept_noise(.5, 400, 1700, .5, 1, lambda u: u ** 1.5)), .7)
add('clang', verb(sat(mix(1.0 * metal(1.0, 470, 18, .36, .85), .7 * thump(.15, 240, 100, .035, .8)), 1.5), .6, .22), .85)
add('water_move', mix(.6 * swept_noise(.42, 700, 1900, .5, 1, lambda u: np.sin(np.pi * u) ** 1.4), .7 * bubbles(.45, 30, (420, 2000))), .55)
add('cast', verb(mix(.7 * swept_noise(.30, 900, 3800, .4, 1, lambda u: np.sin(np.pi * u)), .4 * metal(.4, 1500, 7, .12)), .3, .2), .55)
vary('servo', lambda i: .5 * (np.sign(sweep(.20, 210 + 40 * i, 460, .8)) * .5 + sweep(.20, 840, 1750 + 200 * i, .8)) * np.hanning(int(.20 * SR)), gain=.32)
add('steam', filt(noise(.7), 2200, 11000) * dec(.7, .20, .012), .55)
add('sheath', verb(mix(.8 * swept_noise(.42, 4200, 1900, .3, 1, lambda u: np.sin(np.pi * u ** .8)), .9 * at(thump(.06, 420, 240, .012, .8), .40), .3 * at(metal(.2, 1900, 7, .05), .40)), .3, .14), .65)
add('draw', verb(mix(.9 * swept_noise(.38, 1900, 6400, .26, .8, lambda u: np.sin(np.pi * u ** .7)), .8 * at(metal(1.3, 2640, 9, .55, .8, .7), .20)), .6, .24), .7)
add('skip', verb(mix(.9 * swept_noise(.10, 7000, 1200, .4), .8 * at(thump(.05, 900, 500, .01, .9), .0), .8 * at(swept_noise(.16, 900, 5200, .4, 1, lambda u: u ** 1.4), .10), .5 * bubbles(.25, 16, (400, 1500))), .4, .2), .8)
vary('strap', lambda i: mix(.8 * grains(.20, 60, (900, 4200), (.002, .008), lambda u: np.sin(np.pi * u)), .5 * at(thump(.05, 260, 170, .013, .5), .15)), n=2, gain=.6)
# -- calls and interface --------------------------------------------------------------------------------------------------------
add('round', verb(mix(.9 * thump(.05, 900, 600, .010, .9), .7 * at(thump(.05, 700, 480, .012, .8), .012), .3 * metal(.3, 900, 8, .07)), .5, .25), .8)       # clapperboard
add('bell', verb(mix(1.0 * modal(2.2, np.array([820, 1640, 2190, 2478, 3310, 4360]), [.9, .6, .45, .4, .25, .18], [1, .5, .5, .3, .25, .15]), .5 * filt(noise(.02), 2000, 9000) * dec(.02, .004)), .8, .25), .6)
add('ko', verb(sat(mix(1.4 * thump(1.4, 80, 24, .42, .6), 1.0 * metal(1.8, 210, 20, .7, .88), .7 * filt(noise(.5), 200, 3500) * dec(.5, .1)), 1.8), 1.2, .35), 1.0)
add('ui_move', mix(.9 * thump(.03, 1100, 800, .006, .8), .3 * filt(noise(.02), 2500, 8000) * dec(.02, .004)), .35)
add('ui_ok', verb(mix(1.0 * thump(.05, 620, 380, .012, .9), .6 * at(thump(.05, 900, 620, .010, .6), .045), .3 * metal(.2, 1500, 6, .05)), .2, .12), .5)
add('ui_back', mix(.9 * thump(.05, 460, 260, .014, .7), .3 * at(filt(noise(.06), 900, 4000) * dec(.06, .014), .02)), .45)
add('switch', verb(mix(1.0 * thump(.06, 520, 260, .012, 1.0), .8 * at(thump(.07, 380, 160, .016, .9), .035), .5 * metal(.25, 640, 9, .06)), .6, .3), .9)
def projector(d, rate=16.0, start=False):
    n = int(d * SR); x = np.zeros(n + SR); t = 0.0; k = 0
    while t < d:
        r = rate if not start else rate * min(1, (t / 1.1) ** .8 + .10); s = int(t * SR); c = mix(.8 * thump(.03, 900 + 60 * (k % 2), 500, .005, .9), .5 * at(thump(.03, 620, 400, .006, .6), .024), .25 * filt(noise(.03), 2500, 9000) * dec(.03, .006)); x[s:s + len(c)] += c * (.8 + .2 * (k % 2)); t += 1 / r; k += 1
    hum = .10 * np.sin(2 * np.pi * 50 * T(d)) + .06 * np.sin(2 * np.pi * 100 * T(d)) + .05 * filt(noise(d), 200, 900); env = np.minimum(1, T(d) / 1.2) if start else 1; return x[:n] * .5 + hum * env
add('projector_start', mix(projector(2.4, 16, True), .7 * at(thump(.2, 180, 70, .05, .5), .02)), .55)
for n, d in (('beep', .12),): add(n, np.sin(2 * np.pi * 1000 * T(d)) * np.minimum(1, np.minimum(T(d), d - T(d)) * 200), .22)
add('sign_on', verb(mix(*[at(.7 * (filt(noise(.05), 1800, 9000) * dec(.05, .012) + pad(.6 * np.sin(2 * np.pi * 120 * T(.05)), int(.05 * SR))), s) for s in (0, .11, .16, .34, .52, .56)], .5 * at(np.sin(2 * np.pi * 120 * T(.8)) * dec(.8, .4, .1), .56), .4 * at(thump(.3, 90, 50, .1), .56)), .5, .2), .6)
add('bulbs', verb(mix(*[at(1.0 * mix(thump(.07, 340 - 20 * k, 140, .016, .9), .5 * metal(.2, 560 + 40 * k, 8, .05), .4 * pad(np.sin(2 * np.pi * 100 * T(.25)) * dec(.25, .08, .01), int(.25 * SR))), .17 * k) for k in range(4)]), .8, .3), .75)
add('bag_hit', verb(sat(mix(1.2 * thump(.34, 140, 52, .085, .5), .9 * filt(noise(.11), 220, 2200) * dec(.11, .024), .5 * at(mix(*[at(.5 * metal(.12, rng.uniform(1500, 3400), 7, .035), rng.uniform(0, .45)) for _ in range(14)]), .05)), 2), .5, .2), 1.0)
add('paper_cut', verb(mix(.9 * swept_noise(.12, 2200, 7600, .3, 1, lambda u: np.sin(np.pi * u)), 1.0 * at(grains(.30, 150, (2200, 9000), (.001, .005), lambda u: (1 - u) ** .7), .05)), .4, .2), .8)
add('nib', mix(.8 * filt(noise(.55), 2600, 8200) * (np.clip(np.sin(T(.55) * 34) + .4, 0, 1) * (.6 + .4 * np.sin(T(.55) * 420))), .15 * bubbles(.4, 5, (700, 1300))), .5)
add('kneed', mix(.9 * grains(.7, 160, (140, 900), (.010, .035), lambda u: np.sin(np.pi * u)), .3 * filt(noise(.6), 100, 420) * np.sin(np.pi * T(.6) / .6)), .75)
add('droplet', verb(mix(1.0 * bubbles(.06, 1, (900, 1000), lambda u: 1, .8), .5 * at(bubbles(.05, 1, (1500, 1700), lambda u: 1, .9), .09)), 1.1, .5), .65)
add('ring_water', verb(mix(.8 * swept_noise(1.1, 500, 1900, .6, 1, lambda u: np.sin(np.pi * u) ** .8), .8 * bubbles(1.1, 110, (300, 1900), lambda u: np.sin(np.pi * u))), .7, .25), .7)
add('drop_land', verb(sat(mix(1.2 * thump(.4, 130, 42, .1, .8), .8 * metal(.6, 520, 14, .2), .5 * at(filt(noise(.3), 2500, 9000) * dec(.3, .07), .06)), 1.8), .6, .22), .95)
add('blades_out', verb(mix(.9 * at(metal(.8, 2350, 11, .3), .05), .9 * thump(.05, 800, 420, .010, .9), .8 * swept_noise(.12, 2400, 7600, .3), .5 * at(sweep(.12, 500, 1500) * dec(.12, .05, .01), .02)), .5, .22), .8)
add('chain', mix(*[at(rng.uniform(.3, 1) * metal(.12, rng.uniform(1600, 3600), 8, .035), rng.uniform(0, .6)) for _ in range(22)]), .5)
add('win_outlaw', verb(mix(*[at(1.0 * sat(mix(thump(.3, 150, 50, .08, .8), .5 * metal(.4, 420, 10, .1)), 2), s) for s in (0, .16, .42)]), .6, .25), .8)
add('win_ronin', verb(mix(1.0 * metal(2.0, 1320, 9, .9, .8, .7), *[at(.7 * pluck(f, 1.4, .5), s) for f, s in ((293.7, .15), (349.2, .32), (440, .5))]), .9, .35), .7)
add('win_hunter', verb(mix(*[at(.5 * np.sin(2 * np.pi * f * T(.16)) * np.hanning(int(.16 * SR)), s) for f, s in ((880, 0), (1174, .11), (1760, .22))], .6 * at(metal(.6, 900, 12, .2), .3)), .5, .2), .55)
add('win_tempest', verb(mix(.9 * bubbles(1.2, 90, (300, 2400), lambda u: np.sin(np.pi * u)), *[at(.5 * modal(1.6, [f, f * 2.01, f * 3.9], [.7, .4, .2], [1, .4, .2]), s) for f, s in ((587, .1), (880, .3), (1174, .52))]), 1.0, .35), .7)

# -- loops: written with a lap of overlap so the seam is inaudible whatever the decoder does ------------------------------------------
LAP = .25
loops = {}
def wrap(x, n):
    """Fold a tail back onto the start of a loop of n samples."""
    y = x[:n].copy(); k = n
    while k < len(x): s = x[k:k + n]; y[:len(s)] += s; k += n
    return y
def loop(name, x, gain): x = norm(x, .85); l = int(LAP * SR); loops[name] = (np.concatenate([x[-l:], x, x[:l]]), dict(gain=gain, loop=True), len(x) / SR)
d = 8.0
loop('room', wrap(mix(.5 * filt(noise(d + 1), 40, 190) * 3, .16 * filt(noise(d + 1), 300, 1400), .12 * np.sin(2 * np.pi * 50 * T(d + 1)) + .06 * np.sin(2 * np.pi * 150 * T(d + 1)), *[at(.05 * metal(.6, rng.uniform(500, 1600), 6, .2), rng.uniform(0, d)) for _ in range(5)]), int(d * SR)), .20)
loop('projector', wrap(projector(4.0 + .3, 16), int(4.0 * SR)), .30)


def track(bpm, bars, parts, tail=2.0):
    beat = 60 / bpm; n = int(round(bars * 4 * beat * SR)); L = np.zeros(n + int(tail * SR)); 
    for x, b, g in parts: s = int(b * beat * SR); e = min(len(L), s + len(x)); L[s:e] += x[:e - s] * g
    return wrap(L, n)
N = lambda m: 440 * 2 ** ((m - 69) / 12)
kick = sat(mix(1.2 * thump(.42, 120, 38, .12, .5), .3 * filt(noise(.03), 1500, 6000) * dec(.03, .005)), 2)
taiko = verb(sat(mix(1.0 * thump(.7, 160, 72, .17, .3), .5 * filt(noise(.12), 200, 1200) * dec(.12, .03)), 1.7), .6, .22)
tom = verb(sat(mix(1.0 * thump(.4, 230, 120, .10, .4), .4 * filt(noise(.08), 400, 2000) * dec(.08, .02)), 1.5), .4, .18)
clank = verb(mix(.8 * metal(.4, 690, 12, .10), .4 * filt(noise(.03), 2500, 9000) * dec(.03, .006)), .5, .3)
wood = verb(mix(.9 * thump(.05, 980, 760, .010, .7), .3 * modal(.12, [760, 1630], [.03, .02], [1, .5])), .3, .22)
hat = filt(noise(.05), 6500, 15000) * dec(.05, .010); shake = filt(noise(.09), 4200, 12000) * dec(.09, .022, .010)
snap = verb(sat(mix(.9 * filt(noise(.16), 900, 7000) * dec(.16, .035), .7 * thump(.10, 260, 170, .03, .4)), 1.6), .5, .25)
def bass(m, d, dirt=2.4):
    t = T(d); f = N(m); x = sum(np.sin(2 * np.pi * f * k * t + .3 * k) / k ** 1.15 for k in range(1, 9)); return filt(sat(x * dec(d, d * .75, .006) * .5, dirt), None, 1500)
def koto(m, d=1.6, b=.55): x = pluck(N(m), d, b, .9965); return verb(filt(mix(x, .25 * filt(noise(.02), 2000, 8000) * dec(.02, .004)), 120), .5, .2)
def pad_(ms, d, hi=1400):
    t = T(d); x = sum(np.sin(2 * np.pi * N(m) * (1 + e) * t + p) + .4 * np.sin(4 * np.pi * N(m) * (1 + e) * t) for m in ms for e, p in ((-.0022, 0), (.0019, 2), (0, 4))); return filt(x, None, hi) * np.minimum(1, np.minimum(t / (d * .3), (d - t) / (d * .3)))
P = []                                                                 # fight: 132 bpm, 16 bars, D phrygian
for b in range(64):
    q = b % 8; sec = b // 32
    if q in (0, 3, 6): P.append((kick, b, .95))
    if q in (2, 6): P.append((snap, b, .55))
    for h in range(4): P.append((hat if h % 2 else shake, b + h / 4, (.16, .07, .13, .07)[h]))
    if b % 16 in (0, 3, 6, 10, 14): P.append((taiko, b + (.5 if b % 16 == 3 else 0), .72))
    if b % 16 in (13, 14, 15): P += [(tom, b + .0, .5), (tom, b + .5, .42)] if b % 32 > 15 else [(tom, b + .5, .35)]
    if b % 4 == 1: P.append((clank, b + .75, .22))
    if b % 8 == 5: P += [(wood, b + .25, .35), (wood, b + .5, .28)]
line = [38, 38, 50, 38, 39, 38, 45, 43, 38, 38, 50, 38, 46, 45, 43, 39]
for k in range(128):
    if k % 16 in (3, 11): continue
    P.append((bass(line[k % 16] - 12 * (k % 8 == 0) + (0 if k < 96 else -2 if k % 32 < 16 else 1), .21), k / 2, .55))
mot = [(0, 74), (.75, 75), (1.5, 74), (2.5, 69), (3.5, 70), (4, 69), (5.5, 67), (6, 65), (7, 62)]
for r in range(8):
    if r in (0, 1, 4): continue
    for o, m in mot:
        if (r + int(o)) % 5 != 4 or r > 5: P.append((koto(m - (12 if r in (2, 6) else 0)), r * 8 + o, .34))
for r in range(4): P.append((pad_([50, 57, 62, 63] if r % 2 == 0 else [46, 53, 58, 65], 16 * 60 / 132 * 1.0, 1100), r * 16, .045))
loop('mus_fight', sat(track(132, 16, P), 1.25), .72)
P = []                                                                 # menu: 78 bpm, 8 bars, brushed and patient
for b in range(32):
    if b % 4 == 0: P.append((kick, b, .42))
    if b % 4 == 2: P.append((snap, b, .16))
    P += [(shake, b, .12), (shake, b + .5, .07), (hat, b + .75, .035)]
    if b % 8 in (3, 7): P.append((wood, b + .5, .22))
    if b % 16 == 15: P += [(tom, b, .22), (tom, b + .5, .2)]
for k, m in enumerate([38, 45, 41, 45, 34, 41, 38, 45, 31, 38, 34, 38, 33, 40, 37, 40]): P.append((bass(m, 1.0, 1.2), k * 2, .42))
for o, m in [(0, 62), (1.5, 65), (3, 69), (3.5, 67), (5, 65), (6.5, 62), (8, 58), (9.5, 62), (11, 65), (12, 64), (14, 62), (16, 55), (17.5, 58), (19, 62), (19.5, 65), (21, 64), (22.5, 62), (24, 57), (25.5, 61), (27, 64), (28, 69), (30, 67), (31, 64)]: P.append((koto(m, 2.4, .35), o, .30))
for r, c in enumerate(([50, 57, 65, 69], [46, 53, 62, 65], [43, 50, 58, 65], [45, 52, 61, 67])): P.append((pad_(c, 8 * 60 / 78 * 1.02, 900), r * 8, .075))
loop('mus_menu', mix(track(78, 8, P), .012 * filt(noise(32 * 60 / 78), 2500, 9000) * (rng.random(int(32 * 60 / 78 * SR)) > .9995)), .62)


def write():
    OUT.mkdir(exist_ok=True)
    for f in OUT.glob('*.mp3'): f.unlink()
    files, G = {}, .07
    names = list(S); groups = [names[i::3] for i in range(3)]
    def mp3(name, x, kb): subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'libmp3lame', '-b:a', f'{kb}k', str(OUT / name)], input=(np.clip(x, -1, 1) * 32767).astype('<i2').tobytes(), check=True)
    for i, g in enumerate(groups):
        x, cues, t = [np.zeros(int(.1 * SR))], [], .1
        click = np.zeros(int(.1 * SR)); click[:40] = .9; x.append(click); t += .1                     # locates the decoder's own delay
        for n in g: a, m = S[n]; cues.append(dict(name=n, at=round(t, 5), len=round(len(a) / SR, 5), **{k: round(v, 3) for k, v in m.items()})); x += [a, np.zeros(int(G * SR))]; t += (len(a) + int(G * SR)) / SR
        mp3(f'sfx{i}.mp3', np.concatenate(x), 128); files[f'sfx{i}.mp3'] = cues
    for n, (x, m, l) in loops.items(): mp3(f'{n}.mp3', x, 112 if n.startswith('mus') else 80); files[f'{n}.mp3'] = [dict(name=n, at=LAP, len=round(l, 6), **m)]
    (OUT / 'sounds.json').write_text(json.dumps(dict(click=.1, files=files), separators=(',', ':')))
    tot = sum(f.stat().st_size for f in OUT.iterdir()); print(len(S), 'cues,', len(loops), 'loops,', f'{tot / 1048576:.2f} MB', [(n, f'{(OUT / n).stat().st_size / 1024:.0f}K') for n in files])


def sheet(path):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    pick = ['punch_light~0', 'punch_heavy~0', 'slash_heavy~0', 'blade_heavy~0', 'splash_heavy~0', 'mat_clay~0', 'parry', 'rocket', 'lance', 'slam', 'draw', 'projector_start', 'bag_hit', 'paper_cut', 'droplet', 'super_start']; f, ax = plt.subplots(6, 4, figsize=(18, 17))
    for a, n in zip(ax.flat, pick): a.specgram(S[n][0], NFFT=512, noverlap=384, Fs=SR, vmin=-120); a.set_title(f'{n} {len(S[n][0]) / SR:.2f}s'); a.set_ylim(0, 14000)
    for a, n in zip(ax.flat[16:], loops): a.specgram(loops[n][0], NFFT=2048, noverlap=512, Fs=SR, vmin=-120); a.set_title(n); a.set_ylim(0, 9000)
    plt.tight_layout(); plt.savefig(path, dpi=60)


if __name__ == '__main__':
    write()
    if '--sheet' in sys.argv: sheet(sys.argv[sys.argv.index('--sheet') + 1])
