# the instruments of the score: real recordings (all CC0, public domain or MIT, see SOURCES), brought to one pitch, one loudness, with long loops
import os, re, glob, json, subprocess, sys, pickle, hashlib
import numpy as np
from numba import njit
from scipy import signal
import mu_sf2
SR = 44100
WORK = os.environ.get('GL_MUSIC', '/tmp/claude-0/s/952884577171/scratchpad/work/music')
DL = os.path.join(WORK, 'dl')
MUSE = '/usr/share/sounds/sf2/MuseScore_General_Full.sf2'; FLUID = '/usr/share/sounds/sf2/FluidR3_GM.sf2'
SOURCES = {'@minicut/music-samples-1': 'music-samples-1-1.0.0', '@minicut/music-samples-2': 'music-samples-2-1.0.0', 'tiny-orchestra': 'tiny-orchestra-0.2.0', '@nice2dev/assets-audio': 'assets-audio', '@kition/resource-instruments-zither': 'resource-instruments-zither'}
APT = ['musescore-general-soundfont-lossless', 'fluid-soundfont-gm']


def fetch():
    """brings the recordings here if they are missing: npm packages are only unpacked, nothing in them is run"""
    import urllib.request as u
    if not (os.path.exists(MUSE) and os.path.exists(FLUID)): subprocess.run(['apt-get', 'install', '-y', *APT], check=True)
    for p, d in SOURCES.items():
        if os.path.isdir(os.path.join(DL, d)): continue
        j = json.load(u.urlopen('https://registry.npmjs.org/' + p.replace('/', '%2f'))); x = j['versions'][j['dist-tags']['latest']]['dist']['tarball']; os.makedirs(os.path.join(DL, d)); subprocess.run(f"curl -sS '{x}' | tar xz -C '{os.path.join(DL, d)}' --no-same-owner", shell=True, check=True)


# ---------------------------------------------------------------- arithmetic
TAPS, PH = 16, 1024
_t = (np.arange(TAPS) - TAPS // 2 + 1)[None, :] - np.arange(PH + 1)[:, None] / PH
SINC = (np.sinc(_t * .96) * .96 * (np.cos(np.pi * _t / (TAPS + .5)) ** 2)).astype(np.float32); SINC /= SINC.sum(1, keepdims=True)


@njit(cache=True, fastmath=True)
def read(x, pos, tab):
    n = len(x); out = np.zeros(len(pos), np.float32)
    for i in range(len(pos)):
        p = pos[i]; k = int(p); f = int((p - k) * 1024 + .5); a = k - 7
        if a < 0 or a + 16 > n: continue
        s = 0.
        for j in range(16): s += x[a + j] * tab[f, j]
        out[i] = s
    return out


@njit(cache=True, fastmath=True)
def dark(x, fc, sr):
    """a soft low pass whose corner moves with every sample: 6 dB an octave, a little more far above it"""
    a = b = 0.; out = np.empty_like(x)
    for i in range(len(x)):
        g = 1 - np.exp(-6.2832 * fc[i] / sr); h = 1 - np.exp(-6.2832 * min(fc[i] * 3.5, 20000.) / sr); a += g * (x[i] - a); b += h * (a - b); out[i] = b
    return out


def kweight(x, sr=SR):
    """the ear of ITU-R BS.1770"""
    f0, G, Q = 1681.974450955533, 3.999843853973347, .7071752369554196; K = np.tan(np.pi * f0 / sr); Vh = 10 ** (G / 20); Vb = Vh ** .4996667741545416; a0 = 1 + K / Q + K * K
    b1 = [(Vh + Vb * K / Q + K * K) / a0, 2 * (K * K - Vh) / a0, (Vh - Vb * K / Q + K * K) / a0]; a1 = [1, 2 * (K * K - 1) / a0, (1 - K / Q + K * K) / a0]
    f0, Q = 38.13547087602444, .5003270373238773; K = np.tan(np.pi * f0 / sr); a0 = 1 + K / Q + K * K; a2 = [1, 2 * (K * K - 1) / a0, (1 - K / Q + K * K) / a0]
    return signal.lfilter([1, -2, 1], a2, signal.lfilter(b1, a1, x, axis=0), axis=0)


def pitch(x, sr, near, span=1.0):
    """the real pitch (midi number with cents) near a known one: where the teeth of the comb stand best"""
    n = min(len(x), int(sr * 1.4)); y = x[:n] * np.hanning(n); N = 1 << 19; m = np.abs(np.fft.rfft(y, N)); m = m / (m.max() + 1e-9); m = np.minimum(m, .35)
    c = np.arange(-span, span + 1e-9, .02); f = 440 * 2 ** ((near + c - 69) / 12); s = np.zeros(len(c))
    for h in range(1, 9):
        q = f * h * N / sr; ok = q < len(m) - 2; s[ok] += m[q[ok].astype(int)] / h ** .5
    k = int(np.argmax(s)); return near + c[k]


class Zone:
    __slots__ = ('x', 'sr', 'root', 'loop', 'start', 'lo', 'hi', 'loss')
    def __init__(s, x, sr, root, loop=None, lo=0, hi=127): s.x = x if x.ndim == 2 else x[:, None]; s.sr = sr; s.root = float(root); s.loop = loop; s.lo = lo; s.hi = hi; s.start = 0; s.loss = 0.                    # loss: decibels a second inside the loop of a struck note


def onset(z):
    m = np.abs(z.x).max(1); e = np.maximum.reduceat(m, np.arange(0, len(m), 64)); k = int(np.argmax(e > e.max() * .02)); z.start = max(0, k * 64 - int(.004 * z.sr))


def clean(z):
    """steps on the floor and the hum of the room below the lowest tone of the note"""
    if 24 < z.root < 110: z.x = signal.sosfiltfilt(signal.butter(3, .62 * 440 * 2 ** ((z.root - 69) / 12) * 2 / z.sr, 'high', output='sos'), z.x, axis=0).astype(np.float32)


def even(z, held):
    """every recording gets the same loudness for the ear, so that only the player decides"""
    a = z.start + int((.35 if held else 0) * z.sr); b = min(len(z.x), a + int((1.6 if held else .5) * z.sr)); k = kweight(z.x[a:b].astype(np.float64), z.sr); z.x = np.asfortranarray((z.x * (.1 / (np.sqrt((k ** 2).sum(1).mean() / k.shape[1]) + 1e-6))).astype(np.float32))


def loopify(z, tail=.55, first=.75):
    """a long loop in the middle of the note: the two places that fit best, melted into each other"""
    sr = z.sr; m = z.x.mean(1); b = len(m) - int(tail * sr); a0 = z.start + int(first * sr); w = int(.10 * sr); room = b - a0
    if room < .7 * sr: z.loop = None; return
    ref = m[b - w:b]; seg = m[a0 - w: a0 + int(room * .45)]; c = signal.fftconvolve(seg, ref[::-1], 'valid'); e = np.sqrt(np.maximum(signal.fftconvolve(seg ** 2, np.ones(w), 'valid'), 1e-9) * (ref ** 2).sum()); k = int(np.argmax(c / e)); a = a0 + k
    xf = min(int(.30 * sr), a - z.start - 64, b - a - 64); f = np.sin(np.linspace(0, np.pi / 2, xf))[:, None] ** 2; x = z.x.copy(); p, q = x[b - xf:b], x[a - xf:a]; r = float((p * q).sum() / np.sqrt((p ** 2).sum() * (q ** 2).sum() + 1e-9)); g = 1 / np.sqrt(np.maximum(f ** 2 + (1 - f) ** 2 + 2 * max(r, 0) * f * (1 - f), .3)) if r < .9 else 1
    ga = np.sqrt((x[b - 2 * w:b] ** 2).mean() / ((x[a - 2 * w:a] ** 2).mean() + 1e-12)); x[b - xf:b] = (p * (1 - f) + q * f * ga ** (1 - f)) * g; x[b:b + 32] = x[a:a + 32]; z.x = x[:b + 32]; z.loop = (a, b)


def melt(z):
    """a loop that came with the bank: its seam is melted for both channels"""
    a, b = z.loop; xf = min(int(.06 * z.sr), a - 40, (b - a) // 2)
    if xf < 60: return
    x = z.x[:b + 32].copy() if len(z.x) >= b + 32 else np.concatenate([z.x[:b], np.zeros((32, z.x.shape[1]), np.float32)]); f = np.linspace(0, 1, xf)[:, None]; p, q = x[b - xf:b], x[a - xf:a]; r = np.clip((p * q).sum() / np.sqrt((p ** 2).sum() * (q ** 2).sum() + 1e-9), 0, 1); x[b - xf:b] = (p * (1 - f) + q * f) / np.sqrt(f ** 2 + (1 - f) ** 2 + 2 * r * f * (1 - f)); x[b:b + 32] = z.x[a:a + 32]; z.x = x


def ring(z, T=16., at=1.6):
    """a bell that was cut off after four seconds goes on with its own partial tones"""
    sr = z.sr; m = z.x.mean(1); a, n = z.start + int(at * sr), int(1.0 * sr); w = np.hanning(n); N = 1 << 18; A = np.fft.rfft(m[a:a + n] * w, N); B = np.fft.rfft(m[a + int(.8 * sr):a + int(.8 * sr) + n] * w, N); M = np.abs(A); pk, _ = signal.find_peaks(M, height=M.max() * .004, distance=int(18 * N / sr)); pk = pk[np.argsort(-M[pk])][:18]
    t = np.arange(int(T * sr)) / sr; tail = np.zeros(len(t)); mid = (a + n / 2) / sr
    for k in pk:
        d = np.clip(np.log(M[k] / (np.abs(B[k]) + 1e-9)) / .8, .12, 6); amp = 2 * M[k] / w.sum(); ph = np.angle(A[k]) + 2 * np.pi * k / N * (n / 2); tail += amp * np.exp(-d * (t - mid)) * np.cos(2 * np.pi * k * sr / N * (t - mid) + ph)
    f = np.clip((t - at - .1) / .8, 0, 1); y = np.zeros(len(t)); q = min(len(m), len(t)); y[:q] = m[:q]; z.x = (y * np.cos(f * np.pi / 2) ** 2 + np.where(t > at, tail, 0) * np.sin(f * np.pi / 2) ** 2)[:, None] * np.clip((T - t) / 2, 0, 1)[:, None]


# ---------------------------------------------------------------- instruments
class Inst:
    """layers: [(how loud the player plays there 0..1, [zones])]. held: bowed or blown"""
    def __init__(s, layers, held, span=30, bright=(1400, 15000), release=.25, lead=0., skip=.12, vib=0., up=0):
        s.layers = sorted(layers, key=lambda l: l[0]); s.held = held; s.span = span; s.bright = bright; s.release = release; s.lead = lead; s.skip = skip; s.vib = vib; s.up = up
        for _, zs in s.layers:
            for z in zs: onset(z); even(z, held)

    def pick(s, key, dyn, rng, off=0):
        l = min(s.layers, key=lambda q: abs(q[0] - dyn - rng.normal() * .03)); zs = sorted(l[1], key=lambda z: abs(z.root - key - s.up) + (0 if z.lo <= key <= z.hi else .6)); near = [z for z in zs[:4] if abs(z.root - key - s.up) < abs(zs[0].root - key - s.up) + 2.6 and abs(z.root - key - s.up) < 5]
        return l[0], (near[int(rng.integers(len(near)))] if near and rng.random() < .35 else zs[0])


_bank = {}
def sf(path, bank, prog, at, loop):
    b = _bank.setdefault(path, mu_sf2.Bank(path)); Z = b.preset(bank, prog); out = []
    for lvl, vel in at:
        zs, seen = [], {}
        for q in Z:
            if q['vels'][0] <= vel <= q['vels'][1]: seen.setdefault((q['keys'][0], q['keys'][1]), []).append(q)
        for (lo, hi), qs in seen.items():
            L = [q for q in qs if q['pan'] < -100] or qs[:1]; R = [q for q in qs if q['pan'] > 100] or L; a, c = b.wave(L[0]), b.wave(R[0]); n = min(len(a), len(c)); x = np.stack([a[:n], c[:n]], 1) if R[0] is not L[0] else a[:, None]
            if len(x) < 400: continue
            q = L[0]; z = Zone(x, q['rate'], q['root'] - q['cents'] / 100, (max(q['l0'], 8), min(q['l1'], n - 12)) if q['loop'] and loop and q['l1'] - q['l0'] > 16 else None, lo, hi); z.loss = 100 / max(2 ** (q['decay'] / 1200), .2); clean(z); zs.append(z)
            if z.loop and loop == 'held': melt(z)
        out.append((lvl, zs))
    return out


def decode(f):
    p = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-f', 'f32le', '-ar', str(SR), '-ac', '2' if f.endswith('.wav') else '1', '-'], capture_output=True).stdout; return np.frombuffer(p, np.float32).reshape(-1, 2 if f.endswith('.wav') else 1).copy()


PC = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
def files(pattern, name, held, up=0, tail=.55, tune=True, keep=lambda f: True):
    """recordings in a folder; name: how the pitch stands in the file name (a number, or A#2 with the octave of the library)"""
    names = [f for f in sorted(glob.glob(os.path.join(DL, pattern))) if keep(os.path.basename(f))]; c = os.path.join(WORK, 'cache', hashlib.md5(repr((names, held, up, tail, tune, 5)).encode()).hexdigest()[:12]); zs = []
    if os.path.exists(c): return pickle.load(open(c, 'rb'))
    for f in names:
        if not keep(os.path.basename(f)): continue
        w = re.search(name, os.path.basename(f)).group(1); key = int(w) if w.isdigit() else 12 * (int(w[-1]) + 1 + up) + PC[w[0]] + (1 if w[1:2] in ('#', 's') else 0); x = decode(f)[:10 * SR]; z = Zone(x, SR, key); onset(z)
        if tune: z.root = pitch(x[z.start + int((.35 if held else .08) * SR):].mean(1), SR, key)
        clean(z)
        if held: loopify(z, tail)
        zs.append(z)
    assert zs, pattern
    os.makedirs(os.path.dirname(c), exist_ok=True); pickle.dump(zs, open(c + str(os.getpid()), 'wb'), 4); os.replace(c + str(os.getpid()), c)
    return zs


V1, V2 = 'music-samples-1-1.0.0/package/VSCO-2-CE/', 'music-samples-2-1.0.0/package/VSCO-2-CE/'; TO = 'tiny-orchestra-0.2.0/package/samples/'; ND = 'assets-audio/package/files/instruments/'
def lay(folder, pat, vs, up=1, tail=.5): return [(l, files(folder + '*.wav', pat, True, up, tail, keep=lambda f, v=v: re.search(v, f))) for l, v in vs]
def zither():
    d = os.path.join(DL, 'resource-instruments-zither/package/instruments/zither/'); x = decode(d + 'zither.opus'); J = json.load(open(d + 'zither.json'))['zones']; k = SR / 48000
    return [(l, [Zone(x[int(q['start'] * k):int(q['end'] * k)].copy(), SR, q['root']) for q in J if abs(q['velocity'] - v) < .01]) for l, v in ((.35, .55), (.8, 1))]
def bells():
    zs = files(ND + 'tubular-bells/*.mp3', r'^(\d+)', False, tune=False)
    for z in zs: ring(z)
    return zs
def drum(*f): return [Zone(decode(os.path.join(DL, q)), SR, 60 + i * .01) for i, q in enumerate(f)]
def timpani():
    zs = []
    for f in sorted(glob.glob(os.path.join(DL, V2 + 'Percussion/Timpani/*.wav'))):
        x = decode(f); m = x[int(.15 * SR):int(1.6 * SR)].mean(1); M = np.abs(np.fft.rfft(m * np.hanning(len(m)), 1 << 18)); q = np.arange(len(M)) * SR / (1 << 18); M[(q < 62) | (q > 190)] = 0; zs.append(Zone(x, SR, 69 + 12 * np.log2(q[np.argmax(M)] / 440)))
    return zs


MAKE = {
    'piano': lambda: Inst(sf(MUSE, 0, 0, [(.18, 40), (.55, 90), (.95, 120)], False), False, 34, (900, 16000), .28),
    'felt': lambda: Inst(sf(MUSE, 8, 0, [(.2, 40), (.6, 90)], False), False, 30, (650, 6000), .35),
    'harp': lambda: Inst([(.6, files(ND + 'harp/*.mp3', r'^(\d+)', False))], False, 26, (1500, 13000), .9),
    'dulcimer': lambda: Inst(sf(MUSE, 0, 15, [(.6, 100)], True), False, 24, (1600, 9000), .7),
    'zither': lambda: Inst(zither(), False, 26, (1600, 12000), .6),
    'celesta': lambda: Inst(sf(MUSE, 0, 8, [(.6, 100)], True), False, 22, (2200, 9000), .5),
    'bell': lambda: Inst([(.6, bells())], False, 26, (900, 9000), 2.5),
    'timpani': lambda: Inst([(.6, timpani())], False, 30, (260, 5000), .8),
    'cello': lambda: Inst([(.6, files(ND + 'cello/*.mp3', r'^(\d+)', True, tail=.62))], True, 26, (1100, 9000), .22, .05, .16, .1),
    'viola': lambda: Inst([(.6, [z for z in files(ND + 'violin/*.mp3', r'^(\d+)', True, tail=.62)])], True, 26, (1300, 8000), .22, .05, .16, .05, up=5),
    'horn': lambda: Inst(lay(V1 + 'Brass/F Horn/sus/', r'sus_([A-G]#?\d)', [(.35, r'(v2|[A]0_v1|[DF]4_v1)'), (.62, r'(v3|A0_v1|[DF]4_v1)'), (.92, r'(v4|[CG]1_v3|[DF]4_v1)')]), True, 30, (700, 9000), .22, .04, .14),
    'trombone': lambda: Inst(lay(V1 + 'Brass/Tenor Trombone/sus/', r'sus_([A-G]#?\d)', [(.4, 'v2'), (.8, 'v3')]), True, 28, (700, 9000), .15, .03, .1),
    'tuba': lambda: Inst(lay(V1 + 'Brass/Tuba/sus/', r'sus_([A-G]#?\d)', [(.4, 'v2'), (.8, r'(v3|[D]3_v1)')]), True, 28, (500, 6000), .14, .03, .1),
    'trumpet': lambda: Inst([(.6, files(ND + 'trumpet/*.mp3', r'^(\d+)', True, tail=.62))], True, 26, (1100, 9000), .1, .02, .1),
    'clarinet': lambda: Inst([(.6, files(ND + 'clarinet/*.mp3', r'^(\d+)', True, tail=.62))], True, 26, (1300, 9000), .14, .04, .12),
    'flute': lambda: Inst([(.6, files(ND + 'flute/*.mp3', r'^(\d+)', True, tail=.62))], True, 24, (1800, 11000), .14, .04, .12, .05),
    'accordion': lambda: Inst(sf(MUSE, 0, 21, [(.6, 100)], 'held'), True, 24, (900, 6000), .15, .03, .1),
    'violins': lambda: Inst(sf(MUSE, 20, 49, [(.6, 80)], 'held'), True, 28, (1200, 12000), .4, .10, .3),
    'violins2': lambda: Inst(sf(MUSE, 25, 49, [(.6, 80)], 'held'), True, 28, (1200, 12000), .4, .10, .3),
    'violas': lambda: Inst(sf(MUSE, 30, 49, [(.6, 80)], 'held'), True, 28, (1100, 11000), .4, .10, .3),
    'celli': lambda: Inst(sf(MUSE, 40, 49, [(.6, 80)], 'held'), True, 28, (1000, 10000), .4, .10, .3),
    'basses': lambda: Inst(sf(MUSE, 50, 49, [(.6, 80)], 'held'), True, 28, (700, 8000), .4, .10, .3),
    'slow': lambda: Inst(sf(FLUID, 0, 49, [(.6, 100)], 'held'), True, 28, (1000, 8000), .5, .10, .3),
    'celli_fast': lambda: Inst(sf(MUSE, 40, 48, [(.35, 60), (.8, 110)], 'held'), True, 28, (1000, 11000), .12, .02, .05),
    'violas_fast': lambda: Inst(sf(MUSE, 30, 48, [(.35, 60), (.8, 110)], 'held'), True, 28, (1000, 11000), .12, .02, .05),
    'violins_fast': lambda: Inst(sf(MUSE, 20, 48, [(.35, 60), (.8, 110)], 'held'), True, 28, (1200, 12000), .12, .02, .05),
    'basses_fast': lambda: Inst(sf(MUSE, 50, 48, [(.35, 60), (.8, 110)], 'held'), True, 28, (700, 9000), .12, .02, .05),
    'spiccato': lambda: Inst([(l, files(V2 + 'Strings/Cello Section/spic/*.wav', r'spic_([A-G]#?\d)', False, 1, tune=False, keep=lambda f, v=v: v in f)) for l, v in ((.35, 'v1'), (.75, 'v2'))], False, 28, (1000, 11000), .15),
    'trem_violins': lambda: Inst(sf(MUSE, 20, 44, [(.6, 80)], 'held'), True, 30, (1200, 10000), .35, .06, .3),
    'trem_violas': lambda: Inst(sf(MUSE, 30, 44, [(.6, 80)], 'held'), True, 30, (1100, 10000), .35, .06, .3),
    'trem_celli': lambda: Inst(sf(MUSE, 40, 44, [(.6, 80)], 'held'), True, 30, (900, 9000), .35, .06, .3),
    'trem_basses': lambda: Inst(sf(MUSE, 50, 44, [(.6, 80)], 'held'), True, 30, (700, 8000), .35, .06, .3),
    'pizz_high': lambda: Inst(sf(MUSE, 20, 45, [(.6, 80)], False), False, 26, (1300, 9000), .4),
    'pizz_mid': lambda: Inst(sf(MUSE, 30, 45, [(.6, 80)], False), False, 26, (1200, 9000), .4),
    'pizz_low': lambda: Inst(sf(MUSE, 40, 45, [(.6, 80)], False), False, 26, (1000, 8000), .5),
    'pizz_bass': lambda: Inst(sf(MUSE, 50, 45, [(.6, 80)], False), False, 26, (800, 7000), .5),
    'snare': lambda: Inst([(.6, drum(TO + 'snare/hit1.mp3', TO + 'snare/hit2.mp3'))], False, 26, (2500, 9000), .3),
    'bassdrum': lambda: Inst([(.35, drum(*[V2 + f'VSCO 1 Percussion/drums/bass/bdrum_mp_{i}.wav' for i in (1, 2)])), (.75, drum(V2 + 'VSCO 1 Percussion/drums/bass/bdrum_ff_1.wav'))], False, 26, (500, 5000), .6),
    'cymbal': lambda: Inst([(.6, drum(TO + 'cymbal/soft1.mp3', TO + 'cymbal/soft2.mp3'))], False, 26, (2500, 9000), 1.5),
}
_made = {}
def inst(name):
    if name not in _made: _made[name] = MAKE[name]()
    return _made[name]


if __name__ == '__main__':                                                                                                  # a look at every instrument: range, pitch, loop, noise
    for n in sys.argv[1:] or MAKE:
        try: I = inst(n)
        except Exception as e: print(n, 'WRONG', repr(e)[:200]); continue
        for lvl, zs in I.layers:
            zs = sorted(zs, key=lambda z: z.root); off = []; J = []
            for z in zs:
                a = z.start + int(.3 * z.sr); m = z.x[a:a + int(1.5 * z.sr)].mean(1)
                if len(m) > 4000 and n not in ('snare', 'bassdrum', 'cymbal', 'timpani', 'bell'): off.append(100 * (pitch(m, z.sr, round(z.root), 1) - z.root))
                if z.loop: a, b = z.loop; k = int(.03 * z.sr); J.append(20 * np.log10((np.abs(z.x[b - 1] - z.x[a - 1]).max() + 1e-6) / (np.abs(z.x[b - k:b]).max() + 1e-9)))
            lens = [len(z.x) / z.sr for z in zs]; L = [(z.loop[1] - z.loop[0]) / z.sr for z in zs if z.loop]; print(f"{n:12s} {lvl:.2f} n{len(zs):3d} roots {zs[0].root:.1f}..{zs[-1].root:.1f} len {min(lens):.1f}-{max(lens):.1f} loop {min(L or [0]):.2f}-{max(L or [0]):.2f} jump {max(J or [-99]):.0f} dB, cents {min(off or [0]):.0f}..{max(off or [0]):.0f} atk {np.median([np.argmax(np.abs(z.x[z.start:]).max(1) > .5 * np.abs(z.x[z.start:z.start + z.sr]).max()) / z.sr for z in zs]) * 1000:.0f} ms")
