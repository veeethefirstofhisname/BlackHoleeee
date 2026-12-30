"""Rebuild the soundtrack of a capture from its logged cues, with the same sprites, gains and reverb the game uses.  mixdown.py cues.json out.wav"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

SR, A = 44100, Path(__file__).resolve().parents[2] / 'assets' / 'audio'
L = json.loads((A / 'sounds.json').read_text())
log = json.loads(Path(sys.argv[1]).read_text())
buf = {}
for f, cues in L['files'].items():
    x = np.frombuffer(subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', str(A / f), '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout, np.float32)
    sh = np.argmax(np.abs(x[:int(.4 * SR)]) > .3) / SR - L['click'] if f.startswith('sfx') else 0
    for c in cues:
        i = int(max(0, c['at'] + sh) * SR)
        buf[c['name']] = (x[i:i + int(c['len'] * SR)], c.get('gain', 1))
N = int((log['secs'] + .5) * SR)
sfx, mus, amb = np.zeros((N, 2)), np.zeros(N), np.zeros(N)
var, last, rng = {}, {}, np.random.default_rng(3)
for n in buf:
    if '~' in n:
        var.setdefault(n.split('~')[0], []).append(n)
for t, kind, name, o in log['cues']:
    if kind != 'sfx':
        continue
    key = var[name][rng.integers(len(var[name]))] if name in var else name
    t += o.get('when', 0)
    if key not in buf or (last.get(name, -9) > t - .025 and o['gain'] < .7):
        continue
    last[name] = t
    x, g = buf[key]
    r = o.get('rate', 1)
    y = np.interp(np.arange(0, len(x) - 1, r), np.arange(len(x)), x) * g * o['gain']
    s = int(t * SR)
    y = y[:max(0, N - s)]
    a = (np.clip(o.get('pan', 0), -1, 1) + 1) * np.pi / 4
    sfx[s:s + len(y), 0] += y * np.cos(a) * 1.18
    sfx[s:s + len(y), 1] += y * np.sin(a) * 1.18


def bed(kind, out):
    """Loops, with the same exponential fades between them."""
    ev = [(0, *(log['state'].get(kind) or [None, {}]))] + [(t, n, o) for t, k, n, o in log['cues'] if k == kind]
    lv = {}
    for i, (t, n, o) in enumerate(ev):
        a, b = int(t * SR), int((ev[i + 1][0] if i + 1 < len(ev) else log['secs'] + .5) * SR)
        for m in set(lv) | ({n} if n else set()):
            want = o.get('gain', 1) if m == n else 0
            k = np.exp(-np.arange(max(0, b - a)) / SR / max(.02, o.get('fade', .4))) if t > 0 or m != n else np.zeros(max(0, b - a))
            env = want + (lv.get(m, (0, 0))[0] - want) * k
            x, g = buf[m]
            s0 = lv.get(m, (0, a))[1]
            idx = (np.arange(a, b) - s0) % len(x)
            out[a:b] += (x[idx] * env * g)[:max(0, len(out) - a)]
            if len(env):
                lv[m] = (env[-1], s0)
bed('mus', mus), bed('amb', amb)
duck = np.ones(N)
for t, k, _, o in log['cues']:
    if k == 'dip':
        i = np.arange(N) / SR - t
        duck = np.minimum(duck, np.where(i < 0, 1, np.where(i < o['time'], 1 - o['k'] * .75 * (1 - np.exp(-np.maximum(i, 0) / .03)), 1 - o['k'] * .75 * np.exp(-np.maximum(i - o['time'], 0) / .25))))
ir = np.random.default_rng(1).uniform(-1, 1, (int(1.5 * SR), 2)) * np.exp(-np.arange(int(1.5 * SR)) / SR * 4.6)[:, None]
wet = np.stack([fftconvolve(sfx[:, c], ir[:, c])[:N] for c in (0, 1)], 1)
wet *= .13 / np.sqrt((ir ** 2).sum(0)) * 1.0
x = sfx + wet + (mus * duck * .55)[:, None] + (amb * .8)[:, None]
# the game's bus compressor: -13 dB, 5:1
env = np.abs(x).max(1)
e = sosfilt(butter(1, 9, fs=SR, output='sos'), env)
over = np.maximum(20 * np.log10(np.maximum(e, 1e-6)) + 13, 0)
x = np.tanh(x * 10 ** (-over * .8 / 20)[:, None] * 1.05) * .92
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', sys.argv[2]], input=x.astype('<f4').tobytes(), check=True)
print('soundtrack', f"{log['secs']}s", sum(1 for c in log['cues'] if c[1] == 'sfx'), 'cues', f'peak {np.abs(x).max():.2f}')
