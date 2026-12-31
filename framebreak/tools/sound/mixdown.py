"""Rebuild the soundtrack of a capture from its logged cues, with the same files, gains, room and ceiling the game uses.  mixdown.py cues.json out.wav"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

SR, A = 44100, Path(__file__).resolve().parents[2] / 'assets' / 'audio'
L, log = json.loads((A / 'sounds.json').read_text()), json.loads(Path(sys.argv[1]).read_text())
N = int((log['secs'] + .5) * SR)


def read(f): return np.frombuffer(subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', str(A / f), '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).astype(float)


buf, var, songs = {}, {}, {}
for f, cues in L['files'].items():
    x = read(f); sh = np.argmax(np.abs(x[:int(.4 * SR), 0]) > .3) / SR - L['click']
    for c in cues:
        i = int(max(0, c['at'] + sh) * SR); buf[c['name']] = (x[i:i + int(c['len'] * SR)], c['gain'])
        if '~' in c['name']: var.setdefault(c['name'].split('~')[0], []).append(c['name'])


def song(n):
    if n not in songs: c = L['songs'][n + '.mp3'][0]; songs[n] = (read(n + '.mp3'), c)
    return songs[n]


sfx, talk, mus, amb, under = np.zeros((N, 2)), np.zeros((N, 2)), np.zeros((N, 2)), np.zeros((N, 2)), np.ones(N)
last, mouth, rng = {}, {}, np.random.default_rng(3)


def pick(name):
    v = var.get(name)
    if not v: return name
    k = v[rng.integers(len(v))]
    if len(v) > 1 and k == last.get('~' + name): k = v[(v.index(k) + 1) % len(v)]
    last['~' + name] = k; return k


def shoot(bus, key, t, o, stop=None):
    x, g = buf[key]; r = o.get('rate', 1); y = np.stack([np.interp(np.arange(0, len(x) - 1, r), np.arange(len(x)), x[:, k]) for k in (0, 1)], 1) * g * o['gain']; s = int(t * SR)
    if stop is not None: q = np.arange(len(y)) / SR + t - stop; y *= np.where(q > 0, np.exp(-np.maximum(q, 0) / .018), 1)[:, None]
    y = y[:max(0, N - s)]; a = (np.clip(o.get('pan', 0), -1, 1) + 1) * np.pi / 4; bus[s:s + len(y)] += y * np.array([np.cos(a), np.sin(a)]) * 1.414


said = []
for t, kind, name, o in log['cues']:
    t += (o or {}).get('when', 0)
    if kind == 'sfx':
        if (name not in buf and name not in var) or (last.get(name, -9) > t - .025 and o['gain'] < .7): continue
        last[name] = t; shoot(sfx, pick(name), t, o)
    elif kind == 'say' and (name in buf or name in var):
        m = mouth.get(o['who'])
        if m and m['end'] > t + .04:
            if m['rank'] >= o['rank']: continue
            m['stop'] = t
        key = pick(name); m = dict(key=key, t=t, o=o, rank=o['rank'], end=t + len(buf[key][0]) / SR / o.get('rate', 1), stop=None); mouth[o['who']] = m; said.append(m)
        if o['who'] == 'director' or o['rank'] > 6: q = np.arange(N) / SR; under = np.minimum(under, np.where(q < t, 1, np.where(q < m['end'], .55 + .45 * np.exp(-np.maximum(0, q - t) / .05), 1 - .45 * np.exp(-np.maximum(0, q - m['end']) / .25))))
for m in said: shoot(talk, m['key'], m['t'], m['o'], m['stop'])


def bed(kind, out):
    """Loops, with the same exponential fades between them. A song plays from the top, then goes round between its two marks."""
    ev = [(0, *(log['state'].get(kind) or [None, {}]))] + [(t, n, o) for t, k, n, o in log['cues'] if k == kind]; lv = {}
    for i, (t, n, o) in enumerate(ev):
        a, b = int(t * SR), min(N, int((ev[i + 1][0] if i + 1 < len(ev) else log['secs'] + .5) * SR))
        if b <= a: continue
        for m in set(lv) | ({n} if n else set()):
            want, k = (o.get('gain', 1) if m == n else 0), np.exp(-np.arange(b - a) / SR / max(.02, o.get('fade', .4))) if t > 0 or m != n else np.zeros(b - a)
            env, (x, c) = want + (lv.get(m, (0, 0))[0] - want) * k, song(m); s0 = lv.get(m, (0, a))[1]; p = np.arange(a, b) - s0 + int(c['at'] * SR); e, q = int((c['at'] + c['len']) * SR), int(c.get('back', 0) * SR)
            p = np.where(p < e, p, q + (p - q) % max(1, e - q)); out[a:b] += x[np.clip(p, 0, len(x) - 1)] * env[:, None] * c['gain']; lv[m] = (env[-1], s0)


bed('mus', mus), bed('amb', amb)
st = ([(0, *log['state']['sting'])] if log['state'].get('sting') else []) + [(t, n, o) for t, k, n, o in log['cues'] if k == 'sting']
for i, (t, n, o) in enumerate(st):
    if not n: continue
    x, c = song(n); s = int(t * SR); y = x[:max(0, N - s)] * c['gain'] * o.get('gain', 1); e = next((q for q, m, _ in st[i + 1:]), None)
    if e is not None: q = np.arange(len(y)) / SR + t - e; y = y * np.where(q > 0, np.exp(-np.maximum(q, 0) / .25), 1)[:, None]
    mus[s:s + len(y)] += y
# slow motion and supers push the music under water
duck, wet, q = np.ones(N), np.zeros(N), np.arange(N) / SR
for t, k, n, o in log['cues']:
    if k == 'dip': e = np.where(q < t, 0, np.where(q < t + o['time'], 1 - np.exp(-np.maximum(0, q - t) / .03), np.exp(-np.maximum(0, q - t - o['time']) / .25))); duck = np.minimum(duck, 1 - .75 * o['k'] * e); wet = np.maximum(wet, o['k'] * e)
low = sosfilt(butter(2, 750, 'low', fs=SR, output='sos'), mus, axis=0); mus = (mus * (1 - wet)[:, None] + low * wet[:, None]) * (duck * under)[:, None]
n = int(1.3 * SR); r = np.random.default_rng(7).uniform(-1, 1, (n, 2)); u = np.arange(n) / n; ir = np.zeros((n, 2)); y = np.zeros(2)
for i in range(n): y += (r[i] - y) * (.75 - .6 * u[i]); ir[i] = y * np.exp(-i / SR * 5.2) * min(1, i / 500)
ir /= np.sqrt((ir ** 2).sum(0)); send = sosfilt(butter(2, 220, 'high', fs=SR, output='sos'), sfx * 1.12 + talk * .84, axis=0); room = np.stack([fftconvolve(send[:, k], ir[:, k])[:N] for k in (0, 1)], 1) * .126            # a browser scales the hall itself; this is what comes out
x = (sfx * 1.12 + talk * .84 + room + amb * .8 + mus * .55) * .9 * .56


def press(x, thr, ratio, att, rel, make):
    e = np.abs(x).max(1); g = np.zeros(N); ca, cr, v = np.exp(-1 / SR / att), np.exp(-1 / SR / rel), 0.
    for i in range(N): c = ca if e[i] > v else cr; v = c * v + (1 - c) * e[i]; g[i] = v
    d = 20 * np.log10(g + 1e-9); return x * 10 ** ((-np.maximum(0, d - thr) * (1 - 1 / ratio) + make) / 20)[:, None]


x = press(press(x, -11, 3.5, .003, .16, 4.7), -2.5, 20, .001, .07, 1.4); x = (x * .74)[:int(log['secs'] * SR)]; a = np.abs(x); x = np.where(a > .6, np.sign(x) * (.6 + .24 * np.tanh((a - .6) / .24)), x)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-i', '-', sys.argv[2]], input=x.astype('<f4').tobytes(), check=True); print(sys.argv[2], f"{len(log['cues'])} cues, {len(said)} voices, peak {np.abs(x).max():.2f}")
