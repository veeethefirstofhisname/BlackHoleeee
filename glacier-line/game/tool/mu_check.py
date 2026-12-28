# looks at the score with the eyes, because nobody can listen here: the written notes, and the finished recordings
import os, sys, subprocess, itertools, collections
import numpy as np
from scipy import signal
import music, mu_bank
from mu_play import SR, loudness, true_peak
W = mu_bank.WORK; NM = ['c', 'c#', 'd', 'eb', 'e', 'f', 'f#', 'g', 'ab', 'a', 'bb', 'b']
def nm(k): return NM[int(round(k)) % 12] + str(int(round(k)) // 12 - 1)
DRY = {'snare', 'bassdrum', 'cymbal', 'timpani'}


def notes(names):
    """clashes of a semitone that sound together for half a beat or longer, and hidden pairs of parallel fifths and octaves between two different lines"""
    for n in names:
        S = music.PIECES[n][0](); A = [(u['b'], u['b'] + u['d'], u['k'], p.name, i, u['v']) for i, p in enumerate(S.parts) if p.name not in DRY for u in p.notes]; A.sort(); rub = []
        for i, a in enumerate(A):
            for b in A[i + 1:]:
                if b[0] >= a[1] - .4: break
                both = min(a[1], b[1]) - max(a[0], b[0])
                if both > .45 and abs(abs(a[2] - b[2]) - 1) < .3: rub.append((a[0] if a[0] > b[0] else b[0], f'{a[3]} {nm(a[2])} / {b[3]} {nm(b[2])} {both:.1f}'))
        lines = {}
        for i, p in enumerate(S.parts):
            if p.I.held and p.notes and p.name not in ('snare',): lines[i] = {round(u['b'], 3): (u['k'], u['b'] + u['d']) for u in p.notes}
        par = []; at = lambda L, t: next((k for b, (k, e) in sorted(L.items(), reverse=True) if b <= t + 1e-6 and e > t + 1e-6), None)
        for i, j in itertools.combinations(lines, 2):
            T = sorted(set(lines[i]) & set(lines[j])); q = 0; hit = []
            for t in T:
                a1, b1 = at(lines[i], t), at(lines[j], t); a0, b0 = at(lines[i], t - .02), at(lines[j], t - .02)
                if None in (a0, b0, a1, b1): continue
                q += 1
                if a0 != a1 and b0 != b1 and (a1 > a0) == (b1 > b0) and round(a0 - b0) % 12 == round(a1 - b1) % 12 in (0, 7): hit.append((t, round(a1 - b1) % 12))
            if hit and len(hit) < .45 * max(q, 1) and {S.parts[i].name, S.parts[j].name} != {'celli', 'basses'}: par += [(t, f"{S.parts[i].name}/{S.parts[j].name} {'8ve' if v == 0 else '5th'}") for t, v in hit]
        lo = collections.defaultdict(lambda: [999, 0]); [lo.__setitem__(p.name, [min([lo[p.name][0]] + [u['k'] for u in p.notes]), max([lo[p.name][1]] + [u['k'] for u in p.notes])]) for p in S.parts if p.notes]
        print(f"{n}: {len(rub)} rubs, {len(par)} parallels | rubs", '; '.join(f'{b:g}: {t}' for b, t in rub[:7]), '| par', '; '.join(f'{b:g}: {t}' for b, t in par[:6]), '| range', ' '.join(f'{k}:{nm(a)}-{nm(b)}' for k, (a, b) in lo.items()))


def load(n): p = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(music.OUT, n + '.flac'), '-f', 's16le', '-'], capture_output=True).stdout; x = np.frombuffer(p, np.int16); return x.reshape(-1, 1 if n == 'music_band' else 2).astype(np.float64) / 32768


def check(names):
    import cv2; rows = []
    for n in names:
        x = load(n); loop = music.PIECES[n][1].startswith('loop'); m = x.mean(1); L = loudness(x); tp = 20 * np.log10(true_peak(x)); k = mu_bank.kweight(x); h = SR // 10; c = np.concatenate([[0], np.cumsum((k ** 2).sum(1))]); B = 3 * SR if len(x) > 6 * SR else SR // 2; a = np.arange(0, len(x) - B, h); st = -.691 + 10 * np.log10((c[a + B] - c[a]) / B + 1e-12); on = st[st > L - 25]; dyn = np.percentile(on, 95) - np.percentile(on, 10)
        side = 10 * np.log10(((x[:, 0] - x[:, -1]) ** 2).mean() / (((x[:, 0] + x[:, -1]) ** 2).mean() + 1e-15) + 1e-12); cor = np.corrcoef(x[:, 0], x[:, -1])[0, 1]; bal = 20 * np.log10(x[:, 0].std() / x[:, -1].std()); q, P = signal.welch(m, SR, nperseg=8192); band = lambda f: 10 * np.log10(P[(q > f / 1.41) & (q < f * 1.41)].mean() + 1e-15); slope = 3 + np.polyfit([0, 1, 2, 3], [band(f) for f in (1000, 2000, 4000, 8000)], 1)[0]; sub = 10 * np.log10(P[(q < 25)].sum() / P.sum() + 1e-15); bright = [round(band(f) - band(500)) for f in (63, 125, 250, 1000, 2000, 4000, 8000)]
        hp = signal.sosfilt(signal.butter(4, 6000 * 2 / SR, 'high', output='sos'), np.concatenate([m, m]) if loop else m); e = np.sqrt(np.convolve(hp ** 2, np.ones(32) / 32, 'same')); ref = signal.medfilt(e[::64], 9)[:, None].repeat(64, 1).ravel()[:len(e)]; ref = np.pad(ref, (0, len(e) - len(ref)), mode='edge'); click = 20 * np.log10(np.max(e[2000:-2000] / (ref[2000:-2000] + 3e-4)))
        if loop: j = np.concatenate([m[-SR // 2:], m[:SR // 2]]); d = np.abs(np.diff(j, 2)); g = len(j) // 2; seam = 20 * np.log10((d[g - 3:g + 2].max() + 1e-6) / (np.percentile(d[g - 4000:g + 4000], 99) + 1e-6)); w = SR // 5; lvl = 20 * np.log10((m[:w].std() + 1e-6) / (m[-w:].std() + 1e-6)); ends = f'seam {seam:.0f} dB, level {lvl:+.1f}'
        else: s = np.flatnonzero(np.abs(x).max(1) > 10 ** (-60 / 20)); ends = f'starts {s[0] / SR:.2f} ends {(len(x) - s[-1]) / SR:.2f} s before the end, last {np.abs(x[-2000:]).max():.4f}'
        z = np.load(os.path.join(W, n + '.npz'), allow_pickle=True); lg = z['log']; same = np.mean([np.mean(np.abs(np.diff(np.round(lg[lg[:, 0] == i][:, 4], 3))) < 1e-3) for i in np.unique(lg[:, 0]) if (lg[:, 0] == i).sum() > 5] or [0]); jit = lg[:, 5] * 1000
        quiet = np.mean(20 * np.log10(np.sqrt(np.convolve(m ** 2, np.ones(4410) / 4410, 'same')[::4410]) + 1e-9) < -50)
        print(f"{n[6:]:10s} {len(x) / SR:5.1f}s {L:6.1f} LUFS TP {tp:5.1f} dyn {dyn:4.1f} | side {side:5.1f} corr {cor:.2f} bal {bal:+.1f} | octave bands {slope:5.1f} dB/oct, 63..8k re 500: {bright} <25Hz {sub:.0f} | click {click:.0f} | {ends} | same force {same:.0%}, timing sd {jit.std():.0f} ms max {np.abs(jit).max():.0f}, silent {quiet:.0%}", flush=True)
        f, t, Z = signal.spectrogram(signal.resample_poly(m, 1, 2), SR // 2, nperseg=2048, noverlap=1024); D = 10 * np.log10(Z + 1e-14); lf = np.geomspace(30, 10000, 130); I = np.array([np.interp(lf, f, D[:, i]) for i in np.linspace(0, len(t) - 1, 380).astype(int)]).T[::-1]; top = D.max(); im = np.clip((I - top + 85) / 85 * 255, 0, 255).astype(np.uint8); im = cv2.applyColorMap(im, cv2.COLORMAP_INFERNO); s_ = np.interp(np.linspace(0, len(st) - 1, 380), np.arange(len(st)), st); g = np.zeros((50, 380, 3), np.uint8); pts = np.stack([np.arange(380), np.clip(48 - (s_ + 50) * 1.2, 0, 49)], 1).astype(np.int32); cv2.polylines(g, [pts], False, (200, 220, 120), 1); cv2.putText(im, f'{n[6:]} {len(x) / SR:.0f}s', (4, 12), 0, .42, (255, 255, 255), 1); rows.append(np.vstack([im, g]))
    while len(rows) % 4: rows.append(np.zeros_like(rows[0]))
    cv2.imwrite(os.path.join(W, 'sheet.png'), np.vstack([np.hstack([np.pad(r, ((2, 2), (2, 2), (0, 0)), constant_values=70) for r in rows[i:i + 4]]) for i in range(0, len(rows), 4)]))


def table(names):
    tot = 0
    for n in music.PIECES:
        p = os.path.join(music.OUT, n + '.flac'); x = load(n); s = os.path.getsize(p); tot += s; S = music.PIECES[n][0](); print(f"{n:16s} {len(x) / SR:6.2f} s {s / 1e6:5.1f} MB {'loop' if music.PIECES[n][1].startswith('loop') else '    '} {S.bars} bars", ' '.join(sorted({p.name for p in S.parts})))
    print(f'together {tot / 1e6:.1f} MB; as .wav {sum(load(n).size * 2 for n in music.PIECES) / 1e6:.0f} MB')


def preview(names):
    P = [('title', 0.0, 17), ('village', 5.5, 15), ('chase', 45, 14), ('carriage', 8, 19), ('bridge', 68.5, 21), ('band', 8.33, 14.5)]; X = 2.0; y = np.zeros((int(sum(p[2] for p in P) * SR - X * SR * 5) + 1, 2)); at = 0
    for i, (n, a, d) in enumerate(P):
        x = load('music_' + n); x = np.repeat(x, 2, 1) if x.shape[1] == 1 else x; q = x[int(a * SR):int((a + d) * SR)].copy(); f = int(X * SR); r = np.sin(np.linspace(0, np.pi / 2, f))[:, None]; q[:f if i else 400] *= r if i else np.linspace(0, 1, 400)[:, None]; q[-f:] *= r[::-1]; e = min(len(q), len(y) - at); y[at:at + e] += q[:e]; at += len(q) - f
    y *= min(1, .79 / true_peak(y)); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-b:a', '160k', '-map_metadata', '-1', os.path.join(W, 'preview.mp3')], input=y.astype(np.float32).tobytes(), check=True); print(f'preview {len(y) / SR:.1f} s, {loudness(y):.1f} LUFS')
