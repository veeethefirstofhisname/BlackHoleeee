# plays a written part as people do, puts everybody into a room and makes the finished recording
import numpy as np, re, subprocess, os, zlib
from scipy import signal
import mu_bank as mb
from mu_bank import SR, read, dark, SINC, kweight, inst
NOTE = {'c': 0, 'd': 2, 'e': 4, 'f': 5, 'g': 7, 'a': 9, 'b': 11}


def key(s): m = re.match(r'([a-g])(#|b|)(-?\d)$', s); return 12 * (int(m[3]) + 1) + NOTE[m[1]] + {'#': 1, 'b': -1, '': 0}[m[2]]
def line(text, at=0., up=0):
    """'d4:2 e4:1 | r:1 a4:2' -> [(beat, length, key)]; bars are only for the eye"""
    out = []
    for w in text.replace('|', ' ').split():
        n, d = w.split(':'); d = float(d)
        if n != 'r': out.append((at, d, key(n) + up))
        at += d
    return out
def curve(points, x): p = np.asarray(points, float); return np.interp(x, p[:, 0], p[:, 1])


# ---------------------------------------------------------------- rooms
def room(kind, pan, dist, rng_seed=5):
    """what a pair of microphones hears of a clap on the stage: first the walls one by one, then the sound of the whole room"""
    K = {'hall': dict(box=(24., 30., 11.), rt=dict(l=2.1, m=1.8, h=.95), wall=.80, lp=5200, late=.050, pre=.034), 'stone': dict(box=(7., 44., 5.), rt=dict(l=2.4, m=3.0, h=1.5), wall=.90, lp=7500, late=.10, pre=.022), 'valley': dict(box=None, rt=dict(l=3.0, m=3.4, h=1.2), wall=.5, lp=2200, late=.030, pre=.33), 'out': dict(box=None, rt=dict(l=.3, m=.35, h=.2), wall=.5, lp=3000, late=0., pre=.02)}[kind]
    n = int(SR * (max(K['rt'].values()) * 1.25 + (2.6 if kind == 'valley' else 0))); h = np.zeros((n, 2)); rng = np.random.default_rng(rng_seed)
    if K['box']:
        W, D, Hh = K['box']; mic = np.array([0, 5.5, 2.6]); src = np.array([pan * W * .34, 5.5 + (2.5 + dist * min(11, D * .4)), 1.4]); direct = None
        for ix in range(-3, 4):
            for iy in range(-3, 4):
                for iz in range(-2, 3):
                    r = abs(ix) + abs(iy) + abs(iz)
                    if r > 4: continue
                    p = np.array([ix * W + (src[0] if ix % 2 == 0 else -src[0]), iy * D + (src[1] if iy % 2 == 0 else D - src[1]), iz * Hh + (src[2] if iz % 2 == 0 else Hh - src[2])])
                    for c, side in ((0, -1), (1, 1)):
                        v = p - mic - np.array([side * .17, 0, 0]); d = np.linalg.norm(v); t = d / 343 * SR; a = np.arctan2(v[0], v[1]) - side * .9; g = (.62 + .38 * np.cos(a)) / d * K['wall'] ** r
                        if r == 0: direct = d if direct is None else min(direct, d)
                        k = int(t); f = t - k; w = 1 if r == 0 else rng.uniform(.75, 1.1)
                        if k + 40 < n:
                            if r == 0: h[k, c] += g * (1 - f); h[k + 1, c] += g * f
                            else: q = np.exp(-np.arange(40) / (1.2 + r * SR / K['lp'] / 6.)); q /= q.sum(); h[k:k + 40, c] += .72 * g * w * q * (1 if rng.random() < .8 else -1)
        t0 = int(direct / 343 * SR) - 2; h = np.roll(h, -t0, 0); h[-t0:] = 0; h /= np.abs(h[:20]).max()
    else:
        a = (pan + 1) * np.pi / 4; h[2] = [np.cos(a) * 1.414, np.sin(a) * 1.414]; h /= np.abs(h).max()
        if kind == 'valley':                                                                                                 # the other side of the valley answers late, soft and broad, from another direction each time
            for t, g, p in ((.62, .30, .7), (1.08, .22, -.8), (1.71, .16, .35), (2.33, .10, -.3)):
                m = int(.16 * SR); q = rng.normal(size=(m, 2)) * np.hanning(m)[:, None]; b, aa = signal.butter(2, 1700 * 2 / SR); q = signal.lfilter(b, aa, q, 0); q /= np.sqrt((q ** 2).sum(0)); w = (p + 1) * np.pi / 4; q *= np.array([np.cos(w), np.sin(w)]) * g * 1.4; k = int(t * SR); h[k:k + m] += q
        else: h[int(.013 * SR)] += .22; h[int(.031 * SR)] += .10
    if K['late']:
        t = np.arange(n) / SR; tail = np.zeros((n, 2)); edges = [(0, 250, 'l'), (250, 700, 'l'), (700, 2000, 'm'), (2000, 4500, 'm'), (4500, 14000, 'h')]
        for (a, b, r), g in zip(edges, (.8, 1.0, .9, .68, .42)):
            q = rng.normal(size=(n, 2)); s = signal.butter(2, [a * 2 / SR, b * 2 / SR], 'band', output='sos') if a else signal.butter(2, b * 2 / SR, output='sos'); q = signal.sosfilt(s, q, 0); q /= np.sqrt((q ** 2).mean()); T = K['rt'][r] * (.8 if b == 4500 else 1); tail += q * (g * np.exp(-6.91 * t / T))[:, None]
        rise = np.clip((t - K['pre'] * .4) / K['pre'], 0, 1) ** 1.5; mid = tail.mean(1, keepdims=True); tail = (tail * .85 + mid * .15) * rise[:, None]; tail *= np.sqrt(K['late'] / (tail ** 2).sum() * 2) * 10 ** ((-1 + 7 * dist) / 20) * 3.2 ** .5; h += tail
    return h.astype(np.float32)


# ---------------------------------------------------------------- playing
class Part:
    """one player or one desk. pan -1..1, dist 0 (at the microphones) .. 1 (at the back wall), gain in dB. swell: [(beat, how loud 0..1)], multiplied into every note"""
    def __init__(s, song, name, pan=0., dist=.3, gain=0., room=None, slack=9., width=.6, detune=0., swell=None, drive=1.): s.song = song; s.name = name; s.I = inst(name); s.pan = pan; s.dist = dist; s.gain = gain; s.room = room or song.room; s.slack = slack; s.width = width; s.detune = detune; s.swell = swell; s.drive = drive; s.notes = []; s.seed = zlib.crc32(f'{song.name}{name}{len(song.parts)}'.encode()); song.parts.append(s)

    def play(s, notes, dyn=.5, arc=.12, peak=.6, legato=None, short=1., accent=.05, roll=0., hold=None, meter=None, voice=0):
        """a phrase: notes [(beat, length, key)]. arc: it grows towards `peak` (0..1 of its length) and falls again. roll: ms between the notes of a chord. hold: beats that a struck note rings (pedal)"""
        if not notes: return s
        legato = s.I.held if legato is None else legato; a, e = notes[0][0], max(n[0] + n[1] for n in notes); ks = [n[2] for n in notes]; mid = np.mean(ks); m = meter or s.song.meter
        last = {}
        for i, (b, d, k) in enumerate(notes):
            x = (b - a) / max(e - a, 1e-6); up = arc * (np.sin(np.pi * .5 * min(x / max(peak, .01), 1)) if x < peak else np.cos(np.pi * .5 * (x - peak) / max(1 - peak, .01))) - arc * .5; o = b % m
            v = dyn + up + accent * (1 if o < .01 else .35 if abs(o - m / 2) < .01 else -.25) + .004 * (k - mid) + (n[3] if len(n := notes[i]) > 3 else 0); q = last.get(b, 0); last[b] = q + 1
            s.notes.append(dict(b=b, d=d * short, k=k, v=float(np.clip(v, .04, 1)), leg=bool(legato and i > 0 and voice >= 0 and abs(notes[i - 1][0] + notes[i - 1][1] - b) < 1e-6 and short > .95 and notes[i - 1][2] != k), end=not (legato and i + 1 < len(notes) and abs(b + d - notes[i + 1][0]) < 1e-6 and short > .95 and notes[i + 1][2] != k), roll=q * roll, hold=hold, ph=len(s.notes) - i))
        return s

    def render(s, n):
        I = s.I; rng = np.random.default_rng(s.seed); out = np.zeros((n, 2), np.float32); sg = s.song; drift = np.cumsum(rng.normal(size=4000)) * .0009; drift -= signal.lfilter([.02], [1, -.98], drift); s.log = []; lastk = {}
        for u in sorted(s.notes, key=lambda u: u['b']):
            sw = curve(s.swell, u['b']) if s.swell is not None else 1.; v = float(np.clip(u['v'] * sw + rng.normal() * .022, .03, 1)); jit = float(np.clip(rng.normal() * s.slack, -24, 24)) * .001 * (1.4 if v < .3 else 1) + float(np.clip(drift[int(u['b'] * 4) % 4000], -.012, .012)); jit = float(np.clip(jit, -.026, .026)); t = sg.sec(u['b']) + jit + u['roll'] * .001 * rng.uniform(.8, 1.25); L = sg.sec(u['b'] + (u['hold'] if u['hold'] else u['d'])) - sg.sec(u['b'])
            lv, z = I.pick(u['k'], v, rng)
            if lastk.get(u['k']) is z and rng.random() < .75: lv, z = I.pick(u['k'], v, rng)
            lastk[u['k']] = z; s.log.append((t, L, u['k'], v, jit)); sus = I.held; lead = I.lead * (1 if not u['leg'] else .3) if sus else 0.; fade_in = (.075 if u['leg'] else .012) if sus else .0015; rel = I.release * (1 if u['end'] else .42); over = 0. if u['end'] else .04
            t0 = t - lead; dur = L + lead + over; cnt = int((dur + rel) * SR); st = int(t0 * SR) + sg.pre
            if cnt < 200: continue
            tt = np.arange(cnt) / SR; cents = s.detune + rng.normal() * (2.2 if sus else 1.2) + (z.root * 0)
            if u['leg'] and I.vib: cents = cents - np.sign(u['k'] - s_prev) * 28 * np.exp(-tt / .035)
            vib = I.vib * 100 * np.clip((tt - .35) / .5, 0, 1) * np.sin(2 * np.pi * (5.2 + rng.normal() * .25) * tt * (1 + .02 * np.sin(1.3 * tt)) + rng.uniform(0, 6)) if I.vib and L > .7 else 0.; s_prev = u['k']
            inc = 2 ** ((u['k'] - z.root + (cents + vib) / 100) / 12) * z.sr / SR; pos = np.cumsum(np.broadcast_to(inc, (cnt,))) - np.broadcast_to(inc, (cnt,))[0] + max(8, z.start + (int(I.skip * z.sr) if u['leg'] else int(rng.uniform(0, .004) * z.sr) if not sus else 0)); loss = None
            if z.loop:
                a, b = z.loop; over_ = pos >= b
                if not sus: first = np.argmax(over_) if over_.any() else cnt; loss = 10 ** (-z.loss / 20 * np.maximum(0, (np.arange(cnt) - max(0, int(.12 * SR))) / SR))
                pos = np.where(over_, a + np.mod(pos - a, b - a), pos)
            x = np.stack([read(z.x[:, c], pos, SINC) for c in range(z.x.shape[1])], 1)
            if loss is not None: x *= loss[:, None]
            shape = np.full(cnt, v)
            if sus and L > .9: q = np.clip(tt / dur, 0, 1); shape = v * (.93 + .12 * np.sin(np.pi * q ** .8) - .05 * q) if not u['leg'] else v * (.97 + .07 * np.sin(np.pi * q))
            if sus and s.swell is not None and L > 1.2: shape = shape * curve(s.swell, sg.beat(t0 + tt[::441]))[np.minimum(np.arange(cnt) // 441, (cnt - 1) // 441)] / max(sw, .05)
            g = 10 ** (1.15 * I.span * (shape - .7) / 20); env = np.clip(tt / fade_in, 0, 1); env = np.sin(env * np.pi / 2); k = int(dur * SR); r = np.clip((np.arange(cnt) - k) / (rel * SR), 0, 1); env = env * (np.cos(r * np.pi / 2) ** (1.5 if sus else 3))
            if not sus: e = min(cnt, 400); env[-e:] *= np.linspace(1, 0, e)
            lo, hi = I.bright[0] * 2.2, I.bright[1] * 1.4; fc = lo * (hi / lo) ** np.clip((shape - .08) / .8 * s.drive, 0, 1.15); fc = np.maximum(fc, 440 * 2 ** ((u['k'] - 69) / 12) * 1.8); y = np.stack([dark(x[:, c].copy(), np.minimum(fc, 20000), SR) for c in range(x.shape[1])], 1) * (g * env)[:, None]
            a = max(st, 0); e = min(st + cnt, n)
            if e > a: out[a:e] += y[a - st:e - st]
        return out


class Song:
    """bars: length in bars; meter: beats of a bar; bpm: beats a minute. slow: [(beat, factor)] the breathing of the tempo, straight between the points; a loop always gets its exact length"""
    def __init__(s, name, bpm, meter, bars, loop=False, slow=None, room='hall', tail=5., lufs=-20., mono=False, sway=.012, air=-7.5): s.air = air; s.name = name; s.meter = meter; s.bars = bars; s.beats = bars * meter; s.loop = loop; s.room = room; s.tail = tail; s.lufs = lufs; s.mono = mono; s.parts = []; s.pre = int(.35 * SR); s.make_time(bpm, slow or [], sway)
    def make_time(s, bpm, slow, sway):
        g = np.arange(0, s.beats + 40, 1 / 48); f = np.interp(g, [0] + [q[0] for q in slow] + [s.beats + 40], [1] + [q[1] for q in slow] + [slow[-1][1] if slow and not s.loop else 1]) if slow else np.ones(len(g)); r = np.random.default_rng(zlib.crc32(s.name.encode())); w = r.uniform(0, 6, 3); f = f * (1 + sway * (np.sin(2 * np.pi * g / (s.meter * 4) + w[0]) * .6 + np.sin(2 * np.pi * g / (s.meter * 8) + w[1]) * .5)); t = np.concatenate([[0], np.cumsum(60 / bpm / f / 48)[:-1]]); k = int(round(s.beats * 48))
        if s.loop: want = round(s.beats * 60 / bpm * SR) / SR; t *= want / t[k]; per = t[k]; t = np.concatenate([t[:k] , per + t[:len(t) - k]])
        s.g, s.t = g, t; s.length = t[k]
    def sec(s, b): return float(np.interp(b, s.g, s.t)) if b >= 0 else b * (s.t[1] - s.t[0]) * 48
    def beat(s, t): return np.interp(t, s.t, s.g)
    def part(s, name, *a, **k): return Part(s, name, *a, **k)

    def mix(s):
        n = s.pre + int((s.length + max(s.tail, 6.5 if s.loop else 0)) * SR); N = n + 4 * SR; L = np.zeros((N, 2)); s.levels = {}
        for p in s.parts:
            if not p.notes: continue
            x = p.render(n); g = 10 ** (p.gain / 20); m, d = x.mean(1), (x[:, 0] - x[:, 1]) * .5 * p.width; far = np.full(n, 17000 * (1 - .62 * p.dist)); m = dark(np.ascontiguousarray(m), far, SR); h = room(p.room, p.pan, p.dist); y = np.stack([signal.oaconvolve(m, h[:, c]) for c in (0, 1)], 1)[:N]; wd = signal.oaconvolve(d, h.mean(1)[: SR // 2])[:N]; y[:len(wd), 0] += wd[:len(y)]; y[:len(wd), 1] -= wd[:len(y)]
            y *= g; L[:len(y)] += y; s.levels[f'{p.name}{p.pan:+.1f}'] = 20 * np.log10(np.sqrt((y ** 2).mean()) + 1e-9)
        return L

    def master(s):
        x = s.mix(); k = int(round(s.length * SR))
        if s.loop:                                                                                                         # what rings after the last bar belongs to the first one; what sounds before the first beat to the last one
            y = np.zeros((k, 2)); q = np.arange(len(x)) - s.pre
            for a in range(0, len(x), k): y_ = x[a:a + k]; i = (np.arange(len(y_)) + a - s.pre) % k; np.add.at(y, i, y_)
            x = y
        else: x = x[:s.pre + k + int(s.tail * SR)]
        if s.mono: x = x.mean(1, keepdims=True)
        n = len(x); pad = 0 if s.loop else SR * 2; X = np.fft.rfft(np.pad(x, ((0, pad), (0, 0))), axis=0); f = np.fft.rfftfreq(n + pad, 1 / SR); H = 1 / (1 + (30. / np.maximum(f, 1e-3)) ** 8); H[f < 20] = 0; X *= H[:, None]; P = (np.abs(X) ** 2).sum(1); o = [10 * np.log10(P[(f > c / 1.41) & (f < c * 1.41)].sum() + 1e-9) for c in (1000, 2000, 4000, 8000)]; s.tilt = float(np.clip(s.air - np.polyfit([0, 1, 2, 3], o, 1)[0], 0, 3.6)); X *= (10 ** (s.tilt * np.clip(np.log2(np.maximum(f, 1) / 900), 0, 3.2) / 20))[:, None]                    # the old recordings are a little dull: as much air as a real hall has, never more than 11 dB
        if X.shape[1] == 2: M, D = (X[:, 0] + X[:, 1]) / 2, (X[:, 0] - X[:, 1]) / 2 * (.68 - .5 / (1 + (f / 160) ** 2)); X = np.stack([M + D, M - D], 1)                    # the low notes stand in the middle
        x = np.fft.irfft(X, n + pad, axis=0)[:n]
        if not s.loop: e = int(min(2.5, s.tail * .5) * SR); x[-e:] *= np.cos(np.linspace(0, np.pi / 2, e))[:, None] ** 2; x[-int(.06 * SR):] = 0; x[:441] *= np.linspace(0, 1, 441)[:, None]
        for _ in range(2): x *= 10 ** ((s.lufs - loudness(x)) / 20); x = limit(x, 10 ** (-2.3 / 20), s.loop)
        r = np.random.default_rng(1); on = np.abs(x).max(1) > 0; on = np.ones(n, bool) if s.loop else np.arange(n) < n - int(.06 * SR); w = np.round(x * 32767 + (r.random(x.shape) - r.random(x.shape)) * on[:, None]); return np.clip(w, -32768, 32767).astype(np.int16)


def loudness(x):
    """ITU-R BS.1770-4, integrated, with both gates"""
    k = kweight(np.asarray(x, float)); B, S = int(.4 * SR), int(.1 * SR); c = np.concatenate([[0], np.cumsum((k ** 2).sum(1) if k.shape[1] == 2 else (k ** 2).sum(1))]); a = np.arange(0, max(len(k) - B, 1), S); p = (c[np.minimum(a + B, len(k))] - c[a]) / B; l = -.691 + 10 * np.log10(p + 1e-12); p1 = p[l > -70]
    if not len(p1): return -99.
    g = -.691 + 10 * np.log10(p1.mean()) - 10; p2 = p[(l > -70) & (l > g)]; return float(-.691 + 10 * np.log10(p2.mean()))
def true_peak(x): return float(max(np.abs(signal.resample_poly(x[:, c], 4, 1)).max() for c in range(x.shape[1])))
def limit(x, top, loop):
    """takes only the few highest peaks down, slowly enough that nobody hears it"""
    p = SR // 2; y = np.concatenate([x[-p:], x, x[:p]]) if loop else np.pad(x, ((p, p), (0, 0))); m = np.max([np.abs(signal.resample_poly(y[:, c], 4, 1)).reshape(-1, 4).max(1) for c in range(y.shape[1])], 0)
    if m.max() <= top: return x
    from scipy.ndimage import minimum_filter1d; g = minimum_filter1d(np.minimum(1, top / np.maximum(m, 1e-9)), 1323); w = signal.windows.hann(1323); g = signal.fftconvolve(np.pad(g, 661, mode='edge'), w / w.sum(), 'valid'); return (y * g[:, None])[p:-p]


def write(path, w):
    """44.1 kHz, 16 bit; .flac keeps every bit and needs half of the room"""
    p = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', str(SR), '-ac', str(w.shape[1]), '-i', '-', '-map_metadata', '-1', '-fflags', '+bitexact', '-flags:a', '+bitexact', *(['-compression_level', '12'] if path.endswith('.flac') else []), path], input=w.tobytes()); assert p.returncode == 0
