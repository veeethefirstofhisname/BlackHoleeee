"""Builds the game's sound from the chosen takes in takes/: trims, cleans, levels and packs them.   python3 tools/sound/build.py

takes.json says which take plays which part, how loud it is meant to be, and where the music loops.
Loudness is weighted towards what a phone speaker can play, so a deep punch is not lost on a small screen."""
import json
import subprocess
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt, sosfiltfilt

HERE = Path(__file__).resolve().parent
OUT, SR, GAP = HERE.parents[1] / 'assets' / 'audio', 44100, .07
T = json.loads((HERE / 'takes.json').read_text())


def load(name):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(HERE / 'takes' / (name + '.mp3')), '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).astype(float)


def hp(x, f, n=2): return sosfiltfilt(butter(n, f, 'high', fs=SR, output='sos'), x, axis=0)
def lp(x, f, n=2): return sosfiltfilt(butter(n, f, 'low', fs=SR, output='sos'), x, axis=0)
def env(x, w=132): n = len(x) // w; return np.sqrt((x[:n * w].reshape(n, w, -1) ** 2).mean((1, 2)) + 1e-12)
def db(v): return 20 * np.log10(v + 1e-9)


def loud(x, win=.05):
    """Loudest 50 ms: three quarters of what a small speaker plays, one quarter of everything."""
    k = max(1, int(win * SR)); out = 0
    for y, w in ((hp(x, 220), .75), (x, .25)):
        p = np.convolve((y ** 2).mean(1), np.ones(k) / k, 'full'); out += w * p.max()
    return 10 * np.log10(out + 1e-12)


def soft(x, top=.93):
    """Rounds peaks off instead of clipping them."""
    a = np.abs(x); k = top * .72; return np.where(a > k, np.sign(x) * (k + (top - k) * np.tanh((a - k) / (top - k))), x)


def warm(x, amount):
    """Overtones for the deep part of a blow, so it can be heard on speakers that cannot play the depth itself."""
    low = lp(x, 170); m = np.abs(low).max() + 1e-9; h = hp(lp(np.tanh(low / m * 3.2) * m, 900), 150); return x + h * amount


def cut(x, kind, longest, lead=.10):
    e = db(env(x)); e -= e.max(); hop = 132 / SR; top = int(np.argmax(e))
    if kind == 'hit': a = int(np.argmax(e > -11)) * hop - .006                       # the blow is on the first frame, whatever came before it
    elif kind == 'swing': a = max(int(np.argmax(e > -30)) * hop - .004, top * hop - lead)                  # its loudest point comes this long after it starts
    else: a = int(np.argmax(e > -32)) * hop - .006
    a = max(0, a); last = (len(e) - int(np.argmax(e[::-1] > -48))) * hop; b = min(a + longest, last + .03, len(x) / SR)
    y = x[int(a * SR):int(b * SR)].copy(); i = min(len(y), int((.0015 if kind == 'hit' else .008) * SR)); y[:i] *= np.linspace(0, 1, i)[:, None]
    o = int(min(len(y) * .45, (.05 if last - a <= longest else .30) * SR)); y[-o:] *= (np.cos(np.linspace(0, np.pi, o)) * .5 + .5)[:, None]; return y


def helmet(x):
    y = hp(lp(x, 4300, 3), 380, 3); y = np.tanh(y / (np.abs(y).max() + 1e-9) * 2.4) * np.abs(x).max(); return .72 * y + .28 * x


def make(c, take):
    x = load(take['file']); k = c['kind']
    if 'part' in take: x = x[int(max(0, take['part'][0] - .03) * SR):int((take['part'][1] + .08) * SR)]
    x = hp(x, c.get('hp', {'hit': 45, 'swing': 95, 'long': 32, 'voice': 95, 'step': 70}[k]))
    y = cut(x, 'hit' if k == 'step' else 'long' if k == 'voice' else k, c['max'], c.get('lead', .10))
    if c.get('warm'): y = warm(y, c['warm'])
    if c.get('helmet'): y = helmet(y)
    if not c.get('wide'): y = y.mean(1, keepdims=True)
    y = y / (np.abs(y).max() + 1e-9) * (1.25 if c['kind'] in ('hit', 'voice') else 1.0); y = soft(y); return y, 10 ** ((c['level'] - loud(y)) / 20)


def mp3(name, x, kbps):
    x = np.clip(x, -1, 1); subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 's16le', '-ar', str(SR), '-ac', str(x.shape[1]), '-i', '-', '-c:a', 'libmp3lame', '-b:a', f'{kbps}k', '-compression_level', '0', str(OUT / name)], input=(x * 32767).astype('<i2').tobytes(), check=True)


def sprite(name, cues, ch, kbps):
    """Many short sounds in one file. A click at a known time shows how far this browser's decoder shifts it."""
    click = np.zeros((int(.1 * SR), ch)); click[:40] = .9; parts, at, out = [np.zeros((int(.1 * SR), ch)), click], .2, []
    for n, (y, g) in cues: out.append(dict(name=n, at=round(at, 5), len=round(len(y) / SR, 5), gain=round(g, 3))); pad = np.zeros((int(GAP * SR), ch)); parts += [y, pad]; at += (len(y) + len(pad)) / SR
    mp3(name, np.concatenate(parts), kbps); return out


def song(n, m):
    """Plays from the top, then goes round between two places that sound alike, with the join blended into the file."""
    x = load(m['file']); x = x / np.abs(x).max(); rms = db(np.sqrt((hp(x, 60) ** 2).mean())); x = soft(x * 10 ** ((m.get('rms', -15) - rms) / 20), .96)
    if 'loop' not in m: a, b = m.get('cut', [0, len(x) / SR]); y = x[int(a * SR):int(b * SR)].copy(); o = int(.4 * SR); y[-o:] *= np.linspace(1, 0, o)[:, None] ** 1.5; y = np.concatenate([np.zeros((int(m.get('lead', 0) * SR), 2)), y]); mp3(f'{n}.mp3', y, m['kbps']); return [dict(name=n, at=0, len=round(len(y) / SR, 4), gain=m['gain'])]
    s, e = (int(v * SR) for v in m['loop']); w = int(m.get('blend', .12) * SR); y = x[:e].copy(); u = np.linspace(0, np.pi / 2, w)[:, None]; y[e - w:] = y[e - w:] * np.cos(u) + x[s - w:s] * np.sin(u)
    mp3(f'{n}.mp3', np.concatenate([y, x[s:s + int(.3 * SR)]]), m['kbps']); return [dict(name=n, at=round(m.get('from', 0), 4), len=round(e / SR - m.get('from', 0), 6), back=round(s / SR, 6), gain=m['gain'], loop=True)]


def main():
    OUT.mkdir(exist_ok=True); done = {}
    for n, c in T['cues'].items():
        for i, t in enumerate(c['takes']): done[f'{n}~{i}' if len(c['takes']) > 1 else n] = make(c, t)
    t = np.arange(int(.10 * SR)) / SR; done['beep'] = (np.sin(2 * np.pi * 1000 * t) * np.minimum(1, np.minimum(t / .004, (t[-1] - t) / .012)))[:, None] * .8, .22     # the pip on a film leader really is a plain 1 kHz tone
    group = lambda f: [(n, v) for n, v in done.items() if f(n.split('~')[0], T['cues'].get(n.split('~')[0], dict(kind='hit')))]
    for f in OUT.glob('*.mp3'): f.unlink()
    small = group(lambda n, c: not c.get('wide') and c['kind'] != 'voice'); files = {}
    for i in range(2): files[f'sfx{i}.mp3'] = sprite(f'sfx{i}.mp3', small[i::2], 1, 128)
    files['sfx2.mp3'] = sprite('sfx2.mp3', group(lambda n, c: c.get('wide')), 2, 160); files['sfx3.mp3'] = sprite('sfx3.mp3', group(lambda n, c: c['kind'] == 'voice'), 1, 112)
    songs = {f'{n}.mp3': song(n, m) for n, m in T['music'].items()}
    (OUT / 'sounds.json').write_text(json.dumps(dict(click=.1, files=files, songs=songs), separators=(',', ':')))
    print(len(done), 'sounds,', len(songs), 'pieces of music,', f"{sum(f.stat().st_size for f in OUT.iterdir()) / 1048576:.2f} MB"); return done


if __name__ == '__main__': main()
