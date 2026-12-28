#!/usr/bin/env python3
"""The score of Glacier Line, as notes. Everything grows out of one theme of eight bars, newly written for this game.
use: music.py make [names]    plays the pieces with real recorded instruments, writes sounds/music/<name>.flac and the list for sounds.json
     music.py check [names]   looks at the written notes (voice leading, clashes) and measures the finished recordings; draws one sheet
     music.py table           lengths, sizes, instruments
     music.py wav FOLDER      the same recordings as plain .wav files
     music.py preview         90 seconds of it as mp3
     music.py fetch           brings the recorded instruments (only free ones, see SOURCES in mu_bank.py)
needs: numpy scipy numba opencv, ffmpeg. GL_MUSIC: working folder"""
import sys, os, json, re, itertools, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mu_play import Song, line, key, write, SR
import mu_bank
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'sounds', 'music')

# ---------------------------------------------------------------- the theme of the lost carriage: 3/4, d minor, turns to F major
A1 = 'd4:2 e4:1 | a4:2 g4:1 | d4:1 e4:1 f4:1 | c4:3 |'                      # two long steps and two short ones, like wheels; the first four notes (d e a g) are the call of the carriage
A2 = 'd4:2 f4:1 | bb4:2 a4:1 | g4:1 a4:1 e4:1 | f4:3'                        # it opens: the hopeful turn
A3 = 'd4:2 f4:1 | bb4:2 a4:1 | g4:1 f4:1 e4:1 | d4:3'                        # it comes home
B = 'a4:2 c5:1 | g4:3 | f4:2 g4:1 | e4:3 | d4:1 f4:1 g4:1 | a4:2 f4:1 | g4:1 a4:1 bb4:1 | a4:2 g4:1'
hA1, hA2, hA3, hB = 'Dm Am7/C Bb F/A', 'Bb Gm C F', 'Bb Gm Am7 Dm', 'F C/E Dm Am Bb F/A Gm Am7'

QUAL = {'': (0, 4, 7), 'm': (0, 3, 7), '7': (0, 4, 7, 10), 'm7': (0, 3, 7, 10), 'maj7': (0, 4, 7, 11), 'sus4': (0, 5, 7), 'sus2': (0, 2, 7), 'add9': (0, 2, 4, 7), 'm9': (0, 2, 3, 7), '5': (0, 7), 'sus': (0, 5, 7)}
def chord(c):
    m = re.match(r'([A-G][b#]?)([^/]*)(?:/([A-G][b#]?))?$', c); pc = lambda n: (dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)[n[0]] + {'#': 1, 'b': -1}.get(n[1:], 0)) % 12; r = pc(m[1]); return pc(m[3]) if m[3] else r, [(r + q) % 12 for q in QUAL[m[2]]], r
def low(pc, lo): return lo + (pc - lo) % 12
def span(ch, bar=3, each=1): return [(i * bar * each, bar * each, c) for i, c in enumerate(ch.split())]


def voices(ch, n=3, lo=53, hi=76, tune=(), bass=43):
    """the inner voices of a row of chords [(beat, length, name)]: every voice takes the shortest way, no parallel fifths and octaves, no rubbing against the melody. Highest voice first"""
    P = []
    for b, d, c in ch:
        bs, pcs, root = chord(c); k = [q for q in range(lo, hi + 1) if q % 12 in pcs]; mel = [q for q in tune if q[0] < b + d - 1e-6 and q[0] + q[1] > b + 1e-6]; third = (root + 3) % 12 if (root + 3) % 12 in pcs else (root + 4) % 12; L = []
        for v in itertools.combinations(k, n):
            have = {q % 12 for q in v} | {bs}; g = [y - x for x, y in zip(v, v[1:])]; cost = 5 * len([p for p in pcs if p not in have]) + (6 if third in pcs and third not in have else 0) + sum(max(0, x - 9) * 1.5 + (6 if x < 3 else 0) for x in g) + .05 * abs(np.mean(v) - (lo + hi) / 2) ** 1.5 + sum(3 for q in v if q % 12 == third and bs == third)
            cost += sum(9 * min(q[1], 2) for q in mel for x in v if abs(q[2] - x) == 1) + sum(2.5 for q in mel for x in v if abs(q[2] - x) == 13) + sum(2 for q in mel for x in v if x > q[2]) + sum(1.5 for q in mel for x in v if x == q[2]); L.append((cost, v))
        L.sort(); L = L[:70]; m0 = [q[2] for q in mel if q[0] <= b + .01]; P.append((L, low(bs, bass - 6), m0[0] if m0 else None))
    best = [[c for c, _ in P[0][0]]]; back = [[-1] * len(P[0][0])]
    def bad(p0, q0, p1, q1): return p0 != p1 and q0 != q1 and (p0 - q0) % 12 == (p1 - q1) % 12 and (p1 - q1) % 12 in (0, 7) and (p1 > p0) == (q1 > q0)
    for i in range(1, len(P)):
        (L0, b0, m0), (L1, b1, m1) = P[i - 1], P[i]; bi, ba = [], []
        for c1, v1 in L1:
            w, a = 1e9, 0
            for j, (c0, v0) in enumerate(L0):
                c = best[i - 1][j]
                if c >= w: continue
                c += sum(abs(x - y) ** 1.25 for x, y in zip(v0, v1)) * .55 + sum(14 for x, y in zip(v0, v1) if bad(x, b0, y, b1)) + (sum(14 for x, y in zip(v0, v1) if bad(m0, x, m1, y)) if m0 and m1 else 0) + sum(14 for r, s in itertools.combinations(range(n), 2) if bad(v0[r], v0[s], v1[r], v1[s]))
                if c < w: w, a = c, j
            bi.append(w + c1); ba.append(a)
        best.append(bi); back.append(ba)
    j = int(np.argmin(best[-1])); out = []
    for i in range(len(P) - 1, -1, -1): out.append(P[i][0][j][1][::-1]); j = back[i][j]
    return [list(v) for v in out[::-1]]


def tie(ch, ks, most=12):
    """a voice that stays on its note does not start again, at most `most` beats on one bow"""
    out = []
    for (b, d, _), k in zip(ch, ks):
        if out and out[-1][2] == k and abs(out[-1][0] + out[-1][1] - b) < 1e-6 and out[-1][1] + d <= most: out[-1] = (out[-1][0], out[-1][1] + d, k)
        else: out.append((b, d, k))
    return out
def shift(notes, by): return [(b + by, d, k) for b, d, k in notes]
def basses(ch, lo): return tie(ch, [low(chord(c)[0], lo) for _, _, c in ch])
def cut(notes, n): return [notes[i:i + n] for i in range(0, len(notes), n)]


def strings(S, ch, dyn=.42, tune=(), names=('violins', 'violins2', 'violas'), lo=53, hi=76, gain=-7., deep=True, swell=None, arc=.10, at=0, low_oct=True, most=6, room=None, dist=.45):
    """slow strings under a melody: three desks, celli on the lowest voice, basses an octave below"""
    ch = [(b + at, d, c) for b, d, c in ch]; V = voices(ch, len(names), lo, hi, tune); pans = dict(violins=-.55, violins2=-.2, violas=.25, trem_violins=-.55, trem_violas=.3, clarinet=.2, horn=.35)
    for i, n in enumerate(names):
        p = S.part(n, pans.get(n, 0), dist, gain, room, 13, .5, [3, -3, 1][i % 3], swell); t = tie(ch, [v[i] for v in V], most)
        if len(t): p.play(t, dyn, arc, .55)
    if deep:
        t = basses(ch, 36); S.part('celli', .45, dist, gain, room, 12, .5, 0, swell).play(tie_(t, most), dyn + .02, arc, .55)
        if low_oct: S.part('basses', .65, dist + .1, gain - 3, room, 14, .4, 0, swell).play(tie_([(b, d, k - 12 if k >= 40 else k) for b, d, k in t], most), dyn - .02, arc, .55)
    return V
def tie_(t, most):
    out = []
    for b, d, k in t:
        while d > most + 1e-6: out.append((b, most, k)); b += most; d -= most
        out.append((b, d, k))
    return out


def arp(ch, pattern, lo=50, step=.5, bass=None, rng=None, thin=0.):
    """a broken chord: pattern counts the notes of the chord upwards from lo; None is a rest. thin: now and then a note is left out, as a player breathes"""
    rng = rng or np.random.default_rng(7); out = []
    for b, d, c in ch:
        bs, pcs, root = chord(c); lad = [q for q in range(lo, lo + 48) if q % 12 in pcs]; n = int(round(d / step)); first = low(bs, bass) if bass else None
        for i in range(n):
            p = pattern[i % len(pattern)]
            if i == 0 and first: out.append((b, step, first)); continue
            if p is None or (thin and i % 2 and rng.random() < thin): continue
            out.append((b + i * step, step, lad[p]))
    return out


# ================================================================ the pieces
def title():
    S = Song('music_title', 66, 3, 40, True, [(20, 1.02), (23, .95), (25, 1.), (46, 1.02), (48, .96), (50, 1.03), (90, 1.05), (96, .97), (112, .9), (120, .97)]); th = line(A1 + A2); a = span(hA1 + ' ' + hA2)
    P = S.part('piano', -.05, .15, 1, slack=9, width=.8)
    P.play(th, .50, .16, accent=.04, hold=2.9); P.play(arp(a, [0, 1, 2, 3, 2, 1], 50, .5, 38, thin=.35), .30, .08, hold=2.6)                                                # alone
    c2 = line(A1 + A3, 24, -12); h2 = [(b + 24, d, c) for b, d, c in span(hA1 + ' ' + hA3)]; S.part('cello', -.15, .2, 0).play(c2[:8], .52, .16).play(c2[8:], .55, .18, .4); P.play(arp(h2, [0, 2, 3, 4, 3, 2], 53, .5, 38, thin=.25), .32, .08, hold=2.7)
    b3 = line(B, 48); h3 = [(b + 48, d, c) for b, d, c in span(hB)]; P.play(b3, .50, .16, hold=2.8); P.play(arp(h3, [0, 2, 3, None, 3, 2], 48, .5, 36, thin=.2), .31, .06, hold=2.7); strings(S, h3, .34, b3, swell=[(48, .55), (60, .95), (69, 1.05), (72, .9)], gain=-8)
    h4 = [(b + 72, d, c) for b, d, c in span(hA1 + ' ' + hA3)]; m4 = line(A1 + A3, 72); S.part('violins', -.4, .35, -3).play(m4, .52, .18); S.part('cello', -.15, .2, -3).play([(72, 3, 57), (75, 3, 52), (78, 3, 53), (81, 3, 48), (84, 6, 50), (90, 3, 55), (93, 3, 53)], .45, .12); strings(S, h4, .40, m4, ('violins2', 'violas'), 50, 69, swell=[(72, .85), (84, 1.1), (93, .8), (96, .6)]); P.play(arp(h4, [0, 2, 3, 4, 3, 2], 53, .5, 38, thin=.2), .33, .08, hold=2.7)
    h5 = [(96, 3, 'Bb'), (99, 3, 'F/A'), (102, 3, 'Gm'), (105, 3, 'Dm'), (108, 3, 'Bb'), (111, 3, 'Gm'), (114, 6, 'Asus4')]; P.play(line('d5:2 e5:1 | a5:3 | r:3 | d4:2 e4:1 | a4:2 g4:1 | r:3 | r:2 e4:1 | a4:3', 96), .36, .06, hold=5); P.play([(b, d, low(chord(c)[0], 38)) for b, d, c in h5], .28, .03, hold=5); S.part('violas', .2, .45, -7).play([(96, 6, 65), (102, 3, 62), (105, 3, 65), (108, 6, 62), (114, 5, 62)], .34, .08, .3); S.part('celli', .4, .45, -8).play([(96, 3, 46), (99, 3, 45), (102, 3, 43), (105, 3, 50), (108, 3, 46), (111, 3, 43), (114, 3, 45)], .32, .08, .3)
    return S


def morning():
    S = Song('music_morning', 90, 3, 48, False, [(60, 1.0), (72, 1.03), (118, 1.04), (135, 1.0), (144, .82)], tail=6); r = np.random.default_rng(3)
    C = 'Dm Dm Bb Bb F/A F/A C C  Dm Am7/C Bb F/A Bb Gm C F  F C/E Dm Am Bb F/A Gm C  F C/E Dm Am Bb F/A Gm C  Bb F/A Gm F Bb C F Bb/F  F Bb/F F F Bb/F F F F'.split(); ch = [(i * 3, 3, c) for i, c in enumerate(C)]
    grow = [(0, .55), (24, .75), (72, 1.0), (96, 1.12), (118, 1.1), (130, .75), (144, .5)]; H = S.part('harp', .35, .25, -3, slack=7, swell=grow); H.play(arp(ch[:40], [0, 1, 2, 3, 2, 1], 48, .5, 36, r, .22), .46, .05, accent=.08, hold=2.); H.play(arp(ch[40:46], [0, 2, 3, 4, None, None], 53, .5, 41, r), .40, .02, hold=3); H.play([(138, 1, 53), (138.5, 1, 60), (139, 1, 65), (140, 3, 72)], .33, hold=4)
    m1 = line(A1 + A2, 24); K = S.part('clarinet', .1, .3, -1); K.play(m1[:8], .5, .16).play(m1[8:], .54, .16, .45); mb = line('c5:2 a4:1 | g4:3 | f4:1 g4:1 a4:1 | e4:3 | f4:1 g4:1 a4:1 | c5:2 a4:1 | bb4:1 a4:1 g4:1 | g4:3', 48); S.part('violins', -.45, .35, -3).play(mb, .5, .16); mc = line(B, 72, 0); K.play(shift(line('r:3 | c5:2 d5:1 | r:3 | c5:2 b4:1 | r:3 | c5:1 d5:1 f5:1 | r:3 | e5:3'), 72), .42, .1); S.part('violins', -.4, .3, -1).play(shift(mc, 0)[:9], .6, .16).play(mc[9:], .62, .16, .4)
    strings(S, ch[2:24], .36, m1 + mb, swell=grow, most=6, gain=-8); strings(S, ch[24:40], .42, mc, swell=grow, most=6, gain=-6); strings(S, ch[40:], .34, (), swell=grow, most=6, gain=-8); pz = S.part('pizz_low', .45, .35, -6, swell=grow); pz.play([(b + (0 if i % 2 == 0 else 1.5), .5, low(chord(c)[0], 41) + (0 if i % 2 == 0 else 12)) for i, (b, d, c) in enumerate(ch[16:40])], .5, .05)
    e = line('f5:2 d5:1 | c5:2 a4:1 | bb4:1 a4:1 g4:1 | a4:3 | d5:2 bb4:1 | g4:1 a4:1 bb4:1 | a4:3', 96); K.play(e, .5, .16, .3); S.part('flute', -.1, .4, -5).play(shift(line('a5:2 g5:1 | f5:3 | r:3 | c6:3'), 120), .4, .1); S.part('horn', .5, .65, -7).play([(72, 6, 53), (78, 6, 52), (84, 6, 53), (90, 5, 55), (96, 6, 53), (102, 6, 53), (108, 6, 53), (114, 3, 57)], .42, .14); return S


def tunnel():
    S = Song('music_tunnel', 50, 3, 15, False, [(30, 1.), (40, .9)], 'stone', 6, air=-9); sw = [(0, .35), (6, .9), (12, .8), (24, 1.05), (33, .9), (45, .3)]
    S.part('basses', .4, .5, -3, swell=sw, width=.5).play([(0, 6, 38 - 12), (6, 6, 26), (12, 6, 26), (18, 6, 31), (24, 6, 29), (30, 6, 33 - 12 + 12), (36, 9, 26)], .5, .06); S.part('celli', .3, .45, -4, swell=sw).play([(0, 9, 38), (9, 3, 38), (12, 6, 45), (18, 6, 43), (24, 6, 41), (30, 6, 45), (36, 9, 38)], .46, .08); S.part('violas', -.1, .5, -8, swell=sw).play([(6, 6, 53), (12, 6, 52), (18, 6, 50), (24, 6, 53), (30, 6, 52), (36, 8, 53)], .42, .1); S.part('violas', -.35, .55, -9, swell=sw).play([(12, 6, 57), (18, 6, 58), (24, 6, 57), (30, 6, 55), (36, 8, 57)], .40, .1)
    S.part('bell', -.2, .7, -7).play([(3, 3, 62), (39, 3, 62)], .4, 0); q = line('d4:2 e4:1 | a4:2 g4:1 ', 9); S.part('piano', -.1, .35, -1, width=.7).play(q, .44, .06, hold=5); S.part('cello', 0, .3, -3).play(line('d3:2 e3:1 | a3:2 g3:3', 24), .45, .14); S.part('piano', -.1, .35, -3, width=.7).play([(21, 3, 50), (21, 3, 38), (33.0, 3, 57), (34, 3, 55), (42, 3, 38)], .32, .02, hold=6); S.part('horn', .5, .9, -10).play([(18, 5, 50), (30, 5, 52)], .3, .1); return S


def village():
    S = Song('music_village', 104, 3, 52, False, [(12, 1.), (90, 1.02), (108, .97), (112, 1.01), (150, .97), (156, .8)], tail=5, sway=.02)
    a = line('b4:1 c5:1 d5:1 | e5:2 d5:1 | b4:1 g4:1 a4:1 | b4:3 | c5:1 b4:1 a4:1 | d5:2 c5:1 | b4:1 a4:1 f#4:1 | g4:3'); b = line('d5:1 e5:1 d5:1 | g5:2 e5:1 | d5:1 b4:1 c5:1 | a4:3 | b4:1 c5:1 d5:1 | e5:2 c5:1 | a4:1 b4:1 f#4:1 | g4:3'); ca, cb, ce = 'G C Em Bm Am D7 D7 G', 'G C G/B D Em Am D7 G', 'Em Bm/D C G/B C Am D G'
    C = ('G G C D ' + ca + ' ' + ca + ' ' + cb + ' ' + ce + ' ' + ca + ' ' + 'G C D7 G ' + 'C G/B Am G').split(); ch = [(i * 3, 3, c) for i, c in enumerate(C)]; assert len(C) == 52
    D = S.part('dulcimer', .3, .22, 1, slack=8); Z = S.part('zither', .25, .22, -5, slack=8); D.play(line('d5:1 b4:1 g4:1 | d5:1 b4:1 g4:1 | e5:1 c5:1 g4:1 | f#5:1 d5:1 a4:1'), .4, .08, hold=2)
    for p, g in ((D, 0), (Z, 0)): p.play(shift(a, 12), .52, .12, hold=1.6)
    K = S.part('clarinet', -.25, .28, -1); K.play(shift(a, 36)[:12], .50, .14).play(shift(a, 36)[12:], .52, .14, .4); D.play(arp(ch[12:20], [None, 1, 3], 60, 1.), .34, .03, hold=1.5); t = shift(b, 60); D.play(t[:11], .54, .14, hold=1.6); Z.play(t[:11], .5, .12, hold=1.6); K.play(t[11:], .54, .14, .4); K.play(shift(line('g4:3 | e4:3 | g4:3 | f#4:3'), 60), .34, .06)
    th = line(A1 + A2, 84, 2); S.part('viola', -.05, .3, -1).play([(q, d, k) for q, d, k in th], .5, .16); D.play(arp(ch[28:36], [0, 2, 3, 4, 3, 2], 55, .5), .3, .06, hold=1.5); K.play(shift(a, 108), .52, .14); D.play(shift([(q, d, k + 12 if k < 72 else k) for q, d, k in a], 108)[::2], .32, .05, hold=1.6); S.part('flute', .1, .4, -4).play(shift([(q, d, k + 12) for q, d, k in a], 108)[6:], .42, .1)
    f = line('d5:1 b4:1 g4:1 | e5:2 c5:1 | a4:1 b4:1 f#4:1 | g4:3 | e5:1 d5:1 c5:1 | d5:3 | c5:1 b4:1 a4:1 | g4:3', 132); D.play(f, .46, .1, .3, hold=1.8); K.play([(144, 3, 67), (147, 3, 67), (150, 3, 64), (153, 3, 62)], .33, .06)
    pz = S.part('pizz_bass', .5, .35, -5); pm = S.part('pizz_mid', .05, .32, -6); V = voices(ch, 2, 55, 69, bass=43)
    for i, ((q, d, c), v) in enumerate(zip(ch, V)):
        if i < 4 or 28 <= i < 30 or i >= 50: continue
        bs = low(chord(c)[0], 38); alt = low((chord(c)[2] + 7) % 12, 38); pz.play([(q, .6, bs if i % 2 == 0 or c in ('D7', 'Bm') else alt if alt != bs else bs)], .52 if i % 4 == 0 else .46, 0)
        if i >= 12: pm.play([(q + 1, .5, v[1]), (q + 1, .5, v[0]), (q + 2, .5, v[1]), (q + 2, .5, v[0])], .40 if i % 2 else .36, .04, roll=6)
    acc = ch[20:28] + ch[36:48]; VA = voices(acc, 3, 57, 74, shift(a, 108) + t); [S.part('accordion', -.55, .75, -15).play(tie(acc, [v[i] for v in VA], 3), .40, .1) for i in range(3)]; strings(S, ch[28:36], .30, th, gain=-10, low_oct=False, dist=.55); return S


CYC = 'Dm Am7/C Bb F/A Gm7 F Bb C Am7 C'; CYM = 'd4:2 e4:1 | a4:2 g4:1 | d4:1 e4:1 f4:1 | c4:3 | bb4:2 a4:1 | a4:1 g4:1 f4:1 | d4:1 f4:1 bb4:1 | g4:3 | a4:2 g4:1 | e4:3'
def road():
    S = Song('music_road', 120, 3, 60, True, sway=0.); r = np.random.default_rng(11); ch = [(i * 3, 3, c) for i, c in enumerate((CYC + ' ') .split() * 6)]; sw = [(0, .8), (30, .85), (60, .95), (90, 1.05), (120, 1.12), (150, 1.0), (180, .8)]
    P = S.part('piano', -.1, .2, 0, slack=6, width=.8, swell=sw)
    for k in range(6): P.play(arp(ch[k * 10:k * 10 + 10], [[0, 2, 3, 4, 3, 2], [0, 2, 4, 3, 2, 3], [0, 3, 2, 4, 3, 2]][k % 3], 53 if k in (0, 1, 5) else 57, .5, 38, r, .12), .42, .05, accent=.09, hold=1.5)
    H = S.part('harp', .4, .3, -3, slack=7, swell=sw); H.play(arp(ch[30:50], [None, 4, None, 5, None, 4], 53, .5, None, r, .1), .42, .05, hold=2)
    m = line(CYM); S.part('clarinet', .15, .3, -2).play(shift(m, 30)[:8], .5, .14).play(shift(m, 30)[8:], .52, .14, .4); S.part('horn', .5, .5, -4).play(shift([(b, d, k - 12) for b, d, k in m], 90)[:8], .52, .14).play(shift([(b, d, k - 12) for b, d, k in m], 90)[8:], .55, .14, .4); v = S.part('violins', -.45, .35, -2); v.play(shift([(b, d, k + 12) for b, d, k in m], 120)[:8], .55, .14).play(shift([(b, d, k + 12) for b, d, k in m], 120)[8:], .55, .14, .35)
    strings(S, ch[10:20], .32, shift(m, 30), gain=-10, swell=sw); strings(S, ch[20:30], .36, (), gain=-8, swell=sw); strings(S, ch[30:40], .40, shift([(b, d, k - 12) for b, d, k in m], 90), lo=57, hi=81, gain=-7, swell=sw); strings(S, ch[40:50], .42, shift([(b, d, k + 12) for b, d, k in m], 120), ('violins2', 'violas'), 53, 72, gain=-6, swell=sw); strings(S, ch[50:60], .32, (), gain=-9, swell=sw)
    pz = S.part('pizz_low', .5, .35, -7, slack=8, swell=sw); [pz.play([(b, .5, low(chord(c)[0], 38)), (b + 1.5, .5, low((chord(c)[2] + 7) % 12, 43)), (b + 2.5, .5, low(chord(c)[2], 45))], .5, 0) for b, d, c in ch[10:50]]; S.part('flute', -.15, .4, -5).play(shift(line('r:3 | c6:2 b5:1 | bb5:2 a5:1 | a5:3 | r:3 | c6:1 bb5:1 a5:1 | f5:3 | e5:2 g5:1 | c6:3 | g5:3'), 60), .42, .1); return S


def chase():
    S = Song('music_chase', 120, 3, 50, True, sway=0.); r = np.random.default_rng(12); ch = [(i * 3, 3, c) for i, c in enumerate(CYC.split() * 5)]; sw = [(0, .85), (30, .95), (60, 1.05), (90, .9), (120, 1.12), (150, .9)]
    sp = S.part('spiccato', .35, .3, -3, slack=6, swell=sw); s2 = S.part('spiccato', .15, .35, -4, slack=8, swell=sw, detune=5); bf = S.part('pizz_bass', .6, .35, -4, slack=7, swell=sw)
    for i, (b, d, c) in enumerate(ch):
        bs, pcs, root = chord(c); k = low(bs, 36); f = low((root + 7) % 12, k); o = k + 12; ps = [k, k, o, k, f, k] if i % 2 == 0 else [k, k, f, k, o, f]; ps[5] = None if r.random() < .3 else ps[5]
        for j, q in enumerate(ps):
            if q: sp.play([(b + j * .5, .4, q)], .55 + (.12 if j == 0 else .06 if j == 3 else -.05), 0, accent=0)
            if q and j in (0, 3, 4) and i >= 10: s2.play([(b + j * .5, .4, q + 12)], .45, 0, accent=0)
        bf.play([(b, .5, k if k < 48 else k - 12)] + ([(b + 1.5, .5, k if k < 48 else k - 12)] if i % 2 else []), .55, 0)
    T = S.part('timpani', .1, .55, -5, slack=7, swell=sw); [T.play([(b, 1, 38 if chord(c)[0] in (2, 5, 10) else 45 if chord(c)[0] in (9, 0, 7) else 38)] + ([(b + 2, .5, 45), (b + 2.5, .5, 45)] if i % 5 == 4 else [(b + 1.5, .5, 38)] if i % 4 == 2 else []), .5 if i % 10 else .66, 0) for i, (b, d, c) in enumerate(ch) if i % 2 == 0 or i % 5 == 4]
    tv = S.part('trem_violas', -.15, .45, -9, swell=sw); V = voices(ch, 3, 50, 70); tw = S.part('trem_violins', -.5, .5, -11, swell=sw)
    for a in range(10, 50, 10): tv.play(tie(ch[a:a + 10], [v[2] for v in V[a:a + 10]], 6), .5, .14); tw.play(tie(ch[a:a + 10], [v[1] for v in V[a:a + 10]], 6), .46, .14)
    S.part('basses', .6, .5, -5, swell=sw).play(tie_(basses(ch, 28), 6), .48, .08); mo = shift(line('d3:4 e3:2 | a3:4 g3:2 | d3:2 e3:2 f3:2 | c3:6 | c3:3 g3:3'), 0); mo = [(b, d, k) for b, d, k in line('d3:2 e3:1 | a3:2 g3:1 | d3:1 e3:1 f3:1 | c3:3')]
    for a, n, g in ((30, 'horn', 0), (90, 'horn', 0), (120, 'trombone', -2), (120, 'horn', -1)): S.part(n, .45 if n == 'horn' else .3, .55, g, swell=sw).play(shift(mo, a), .60, .14)
    S.part('horn', .5, .6, -1, swell=sw).play(shift(line('bb3:2 a3:1 | a3:1 g3:1 f3:1 | d3:1 f3:1 bb3:1 | g3:3 | a3:2 g3:1 | e3:3'), 132), .58, .16, .4); S.part('violins', -.45, .4, -5, swell=sw).play(shift(line('r:3 | c5:1 b4:1 c5:1 | r:3 | c5:1 a4:1 c5:1 | r:3 | c5:1 a4:1 f4:1 | r:3 | e5:3 | c5:2 b4:1 | c5:3'), 60), .56, .1); return S


def storm():
    S = Song('music_storm', 48, 4, 20, True, sway=.015, air=-8.5); C = 'Dm Bb/D Gm/D Dm/F Bb Gm F/A C/G Gm Am'.split(); ch = [(i * 8, 8, c) for i, c in enumerate(C)]; wave = [(0, .55)] + [q for i in range(10) for q in ((i * 8 + 3.4 + (i % 3) * .5, [1.0, .9, 1.12, .95, 1.15, 1.0, 1.1, .95, 1.05, .9][i]), (i * 8 + 7.6, .55))] + [(80, .55)]; wave2 = [(0, .8)] + [q for i in range(10) for q in ((i * 8 + 2, .55), (i * 8 + 6, 1.08))] + [(80, .8)]
    strings(S, ch, .52, (), ('violins2', 'violas', 'celli'), 48, 69, gain=-7, swell=wave, most=8, arc=.05); V = voices(ch, 3, 57, 77); [S.part(n, p, .5, g, swell=wave2).play(tie(ch, [v[i] for v in V], 8), .46, .04) for n, p, g, i in (('trem_violins', -.55, -12, 0), ('trem_violas', .25, -10, 1), ('trem_celli', .5, -10, 2))]
    h = S.part('horn', .45, .75, -2); h2 = S.part('horn', .6, .78, -3); [(h.play([(b, d, 45)], v, .12), h2.play([(b + .04, d, 38)], v, .12)) for b, d, v in ((12, 5, .60), (44, 5, .66))]; S.part('horn', .35, .55, -5).play(line('d3:4 e3:2 a3:2 g3:4', 24), .5, .14); S.part('horn', .35, .55, -5).play(line('d3:4 f3:2 bb3:5 g3:3', 60), .5, .16); S.part('trombone', .3, .7, -9).play([(32, 7, 46), (40, 7, 43), (56, 7, 43), (72, 7, 45)], .42, .14)
    T = S.part('timpani', .05, .65, -8, slack=5); r = np.random.default_rng(4)
    for at, k in ((14, 38), (30, 41), (46, 43), (62, 43), (78, 45)):
        n = 26; [T.play([(at - 2.0 + i * 2.0 / n + r.normal() * .008, .3, k)], .18 + .40 * np.sin(np.pi * (i + 1) / (n + 1)) ** 1.3 * (1 + .1 * r.normal()), 0, accent=0) for i in range(n)]
    S.part('piano', 0, .4, -6, width=.8).play([(0, 4, 26), (0, 4, 38), (16, 4, 31), (32, 4, 34), (40, 4, 31), (64, 4, 31), (72, 4, 33)], .5, 0, hold=9); return S


def secret():
    S = Song('music_secret', 54, 3, 28, False, [(40, 1.), (60, .97), (78, .85)], 'stone', 7, sway=.025, air=-8.5); C = 'Dm Dm Bb Bb Gm Gm Am Am Dm Am7/C Bb F/A Gm Gm Am Am Dm Dm Bb F/A Bb Gm C F Bb Gm Dm Dm'.split(); ch = [(i * 3, 3, c) for i, c in enumerate(C)]
    K = S.part('celesta', .3, .35, -4, slack=12); q = arp(ch, [None, 2, None, 4, 3, None], 62, .5); r = np.random.default_rng(9); q = [n for n in q if (int(n[0] // 3) % 4 != 3 or n[0] % 3 < 1) and r.random() < .82 and not 24 <= n[0] < 30]; K.play([n for n in q if n[0] < 24], .42, .1, hold=2.5); K.play([n for n in q if 24 <= n[0] < 60], .44, .12, hold=2.5); K.play([n for n in q if n[0] >= 60], .38, .08, .2, hold=2.5)
    v = S.part('viola', -.2, .32, -1); v.play(line('d4:2 e4:1 | a4:2 g4:1 | f4:3', 24), .46, .16); v.play(line('d4:1 f4:1 g4:1 | e4:4', 39), .42, .12); v.play(line('d4:2 f4:1 | bb4:2 a4:1 | g4:1 a4:1 e4:1 | f4:3', 60), .5, .18, .5)
    P = S.part('piano', -.05, .4, -3, width=.7); P.play([(0, 3, 38), (7.5, 3, 69), (12, 3, 43), (18, 3, 45), (22, 3, 76), (30, 3, 46), (36, 3, 43), (45, 3, 45), (48, 3, 38), (54, 3, 46), (72, 3, 46), (75, 3, 43), (78, 3, 38), (80, 3, 69), (81, 3, 74)], .34, .05, hold=6)
    sw = [(0, .45), (12, .85), (24, .75), (40, 1.0), (54, .85), (66, 1.1), (78, .7), (84, .35)]; strings(S, ch[2:], .32, line('d4:2 e4:1 | a4:2 g4:1 | f4:3', 24) + line('d4:1 f4:1 g4:1 | e4:4', 39) + line('d4:2 f4:1 | bb4:2 a4:1 | g4:1 a4:1 e4:1 | f4:3', 60), ('violins2', 'violas'), 53, 69, -9, swell=sw, low_oct=False, dist=.6); S.part('bell', .5, .85, -14).play([(27, 3, 69), (72, 3, 65)], .3, 0); S.part('pizz_low', .4, .45, -4).play([(b, .5, k) for b, k in ((10, 50), (16.5, 43), (20, 45), (46.5, 52), (52, 50), (58, 45))], .36, .05); return S


def nat(n): return 29 + 12 * np.log2(n)                                        # the natural notes of an alphorn in F: only what a tube without holes can give, the 11th between b flat and b
def horncall(text, at=0.):
    out = []
    for w in text.replace('|', ' ').split():
        n, d = w.split(':')
        if n != 'r': out.append((at, float(d), float(nat(int(n)))))
        at += float(d)
    return out
def climb():
    S = Song('music_climb', 60, 3, 25, False, [(24, 1.), (30, 1.03), (66, 1.), (75, .85)], tail=6, sway=.03); c1 = horncall('6:1 8:2 | 9:1 12:2.5'); c2 = horncall('11:.5 10:.5 9:1 | 10:.5 9:.5 8:1 6:3', 6.5); a1 = horncall('6:1 8:2 | 9:1 12:2.5', 14); a2 = horncall('10:.7 9:.8 8:3.5', 20.3)
    A = S.part('horn', -.25, .35, 0, 'valley', 14); A.play(c1, .60, .16).play(c2, .56, .16, .3); S.part('horn', .7, .95, -9, 'valley', 14, detune=-6).play(a1, .42, .14).play(a2, .4, .14, .3); A.play(horncall('8:1 9:1 12:2 | 11:1 12:.5 10:1.5 | 9:1 10:.5 8:2.5', 57), .52, .16, .3); S.part('horn', .7, .95, -11, 'valley', 14, detune=-6).play(horncall('9:1 10:.5 8:3', 67.5), .36, .12, .3)
    C = 'F F/A Bb F/A Gm F Bb C Dm Am7/C Bb C F Bb/F F F'.split(); ch = [(27 + i * 3, 3, c) for i, c in enumerate(C)]; m = line('c5:2 d5:1 | f5:2 e5:1 | d5:1 c5:1 bb4:1 | a4:3 | bb4:2 a4:1 | c5:2 a4:1 | f4:1 g4:1 bb4:1 | g4:3 | d5:2 e5:1 | c5:2 a4:1', 27); sw = [(24, .3), (33, .8), (42, 1.0), (51, 1.12), (60, .95), (70, .6), (75, .4)]
    strings(S, ch, .44, m, ('violins2', 'violas'), 53, 69, -5, swell=sw); S.part('violins', -.45, .35, -2, swell=sw).play(m[:8], .55, .14).play(m[8:], .58, .14, .5); S.part('strings' if False else 'violas', .1, .5, -9, swell=[(9, .3), (15, .8), (24, .8), (28, .6)]).play([(9, 6, 53), (15, 6, 53), (21, 6, 53)], .4, .05); S.part('celli', .4, .5, -8, swell=[(9, .3), (15, .8), (24, .8), (28, .6)]).play([(12, 6, 41), (18, 9, 41)], .42, .05); S.part('harp', .35, .3, -2, swell=sw).play(arp(ch[4:14], [0, 1, 2, 3, 4, 3], 53, .5, 41, None, .2), .42, .08, hold=2.5); return S


def carriage():
    S = Song('music_carriage', 52, 3, 29, False, [(3, 1.), (12, .97), (15, 1.02), (26, .93), (33, 1.), (45, 1.04), (55, .96), (57, 1.), (78, .92), (87, .75)], tail=6, sway=.03)
    c = S.part('cello', -.08, .18, 1, slack=12); a = line(A1 + A2, 3, -12); c.play(a[:4], .46, .12).play(a[4:8], .44, .14, .5).play(a[8:], .54, .2, .35); hA = [(b + 3, d, q) for b, d, q in span(hA1 + ' ' + hA2)]
    P = S.part('felt', .1, .22, 3, slack=13, width=.8); P2 = S.part('piano', .1, .22, -5, slack=13, width=.8); r = np.random.default_rng(2)
    def comp(ch, tune, v, thin):
        V = voices(ch, 3, 55, 74, tune)
        for i, ((b, d, q), x) in enumerate(zip(ch, V)):
            bs = low(chord(q)[0], 34); P.play([(b, 1, bs)], v + .02, 0, hold=3.2)
            for j, (o, k) in enumerate(((1, x[2]), (1.5, x[1]), (2, x[0]))):
                if thin and (i % 4 == 3 and j or r.random() < .16): continue
                P.play([(b + o, 1, k)], v - .02 * j + .02 * r.normal(), 0, accent=0, hold=2.6)
    P.play([(0, 1, 38), (1, 1, 57), (2, 1, 62)], .34, .03, hold=4); comp(hA, a, .34, True); P2.play(line('c5:1 d5:1 f5:1 | e5:3', 27), .36, .06, hold=4); P.play([(27, 1, 41), (28, 1, 57), (30, 1, 45), (31, 1, 60), (32, 1, 64)], .32, .03, hold=4)
    b = line(B, 33, -12); hBx = [(q + 33, d, x) for q, d, x in span(hB)]; c.play(b[:6], .54, .16).play(b[6:], .58, .18, .55); comp(hBx, b, .36, False); sw = [(33, .4), (42, .8), (51, 1.05), (57, .85), (66, 1.1), (75, .9), (87, .3)]; strings(S, hBx, .36, b, ('violins', 'violins2', 'violas'), 57, 79, -8, swell=sw)
    z = line(A1 + A3, 57, -12); hz = [(q + 57, d, x) for q, d, x in span(hA1 + ' ' + hA3)]; c.play(z[:8], .60, .18, .45).play(z[8:], .56, .22, .3); comp(hz, z, .36, False); vl = line('f4:3 | c4:3 | f4:2 e4:1 | f4:3 | f4:2 d4:1 | d4:2 f4:1 | e4:2 c4:1 | a3:3', 57); S.part('viola', -.3, .3, -5).play(vl, .42, .14); strings(S, hz, .38, z + vl, ('violins', 'violins2'), 62, 81, -9, swell=sw, low_oct=True); strings(S, [(81, 6, 'Dm')], .26, (), ('violins2', 'violas'), 57, 70, -11, swell=sw, low_oct=False); P.play([(81, 1, 38), (82, 1, 57), (83, 1, 62), (84, 1, 64), (85, 2, 69)], .30, .02, hold=5); return S


def water():
    S = Song('music_water', 96, 4, 32, True, sway=0.); C = 'Dm Dm Bb Bb Gm Gm Am Am Dm Dm F/C F/C Bb Gm Am Am'.split(); ch = [(i * 8, 8, c) for i, c in enumerate(C)]; r = np.random.default_rng(21); sp = S.part('spiccato', .3, .3, -1, slack=5); hi = S.part('violas_fast', -.1, .4, -8, slack=7, width=.5); pb = S.part('pizz_bass', .55, .35, -1, slack=6); T = S.part('timpani', .1, .6, -7, slack=6); dens = [[0, 2, 4, 6], [0, 1.5, 2, 4, 5.5, 6], [0, 1, 1.5, 2, 3, 4, 5, 5.5, 6, 7], [i * .5 for i in range(16)]]
    for i, (b, d, c) in enumerate(ch):
        bs, pcs, root = chord(c); k = low(bs, 38); f = low((root + 7) % 12, 45); t = low([p for p in pcs if p not in (root, (root + 7) % 12)][0], 50); n = min(3, i // 4); g = dens[n]
        for h in (0, 4) if n < 1 else (0,):
            pass
        for j, o in enumerate(g): sp.play([(b + o, .35, [k, f, k + 12, f, t, f][j % 6] if o % 2 else k)], .56 - .03 * n + (.10 if o % 4 == 0 else .03 if o % 2 == 0 else -.04), 0, accent=0)
        if n >= 1: [hi.play([(b + o + .25 * (n > 2), .22, [f + 12, t + 12, f + 12, k + 24][j % 4])], .42 + .05 * (o % 2 == 0) - .02 * n, 0, legato=False, accent=0) for j, o in enumerate([1, 3, 5, 7] if n == 1 else [.5, 2.5, 3.5, 4.5, 6.5, 7.5] if n == 2 else [q * .5 for q in range(16) if q % 4 != 3])]
        pb.play([(b, .5, k - 12 if k >= 40 else k), (b + 4, .5, k - 12 if k >= 40 else k)] + ([(b + 7, .5, f - 12)] if n else []), .55, 0); T.play([(b, 1, 38 if bs in (2, 5, 10) else 45 if bs in (9, 0) else 43)] + ([(b + 5.5, .5, 38), (b + 6, 1, 38)] if n > 1 else []), .46 - .03 * n, 0)
    sw = [(0, .55), (4, .85), (30, .9), (32, .7), (40, 1.), (62, 1.05), (64, .75), (76, 1.08), (95, 1.0), (97, .8), (112, 1.1), (124, 1.1), (128, .55)]; strings(S, ch, .44, (), ('violins', 'violins2', 'violas'), 53, 77, -8, swell=sw, most=8); S.part('horn', .5, .6, -5).play(line('d3:4 e3:4 a3:6 g3:2', 40), .5, .14); S.part('horn', .5, .6, -5).play(line('d3:4 f3:4 | c4:4 a3:4 | f3:4 a3:4', 64), .5, .14); S.part('violins', -.5, .35, -4).play(line('d5:3 e5:1 a5:3 g5:1 | a5:6 r:2 | f5:3 g5:1 d5:4 | bb4:3 a4:1 g4:4 | e5:8 | c5:4 a4:4', 80)[:14], .5, .12); return S


def bridge():
    S = Song('music_bridge', 72, 3, 42, False, [(10, 1.), (24, 1.02), (33, .97), (36, 1.03), (58, .98), (60, 1.02), (81, .94), (84, 1.0), (105, .93), (110, .95), (126, .72)], tail=6, sway=.015); H1 = 'F Bb/F F C'.split(); cd = 'Bb C F Bb/F F F'.split(); C = H1 + (hA1 + ' ' + hA2 + ' ' + hA1 + ' ' + hA2 + ' ' + hB + ' ' + hA1 + ' ' + hA2).split() + cd; ch = [(i * 3, 3, c) for i, c in enumerate(C)]; assert len(C) == 42
    grow = [(0, .4), (12, .7), (30, .85), (36, .9), (57, 1.0), (60, .9), (78, 1.05), (84, 1.12), (105, 1.15), (114, .95), (126, .45)]; H = S.part('harp', .45, .25, 0, slack=7, swell=grow); H.play(arp(ch[:36], [0, 1, 2, 3, 4, 3], 50, .5, 38, np.random.default_rng(5), .12), .48, .05, accent=.08, hold=2.4); H.play(arp(ch[36:40], [0, 2, 3, 4, 5, None], 53, .5, 41), .46, .05, hold=3); H.play([(120, 1, 53), (120.5, 1, 60), (121, 1, 65), (121.5, 1, 69), (122, 2, 72), (123, 3, 77)], .42, hold=5)
    m1 = line(A1 + A2, 12, 0); S.part('horn', .3, .4, 1).play([(b, d, k) for b, d, k in m1][:8], .56, .14).play(m1[8:], .60, .16, .45); m2 = line(A1 + A2, 36, 12); S.part('violins', -.45, .3, 1).play(m2[:8], .58, .14).play(m2[8:], .62, .16, .45); mb_ = line(B, 60, 0); S.part('clarinet', .05, .3, -1).play(mb_[:6], .54, .14); S.part('flute', -.1, .35, -3).play([(b, d, k + 12) for b, d, k in mb_][:6], .48, .12); S.part('violins2', -.3, .32, -1).play(mb_[6:], .60, .16, .6); S.part('cello', -.1, .25, -3).play([(b, d, k - 12) for b, d, k in mb_][6:], .56, .16, .6)
    m4 = line(A1 + A2, 84, 12); S.part('violins', -.45, .28, 3).play(m4[:8], .70, .12).play(m4[8:], .74, .14, .5); S.part('horn', .3, .4, 2).play([(b, d, k - 12) for b, d, k in m4][:8], .70, .12).play([(b, d, k - 12) for b, d, k in m4][8:], .74, .14, .5); S.part('horn', .42, .45, -1).play([(b, d, k - 12) for b, d, k in m4], .66, .1); S.part('trombone', .5, .6, -6).play(tie_(basses(ch[28:36], 41), 3), .6, .1); S.part('flute', -.1, .4, -4).play(m4, .6, .1)
    for a, e, t, nm, lo, hi, g in ((0, 12, m1, ('violins', 'violins2', 'violas'), 53, 77, -8), (12, 20, m2, ('violins2', 'violas'), 53, 72, -6), (20, 28, mb_, ('violins', 'violas'), 53, 74, -6), (28, 36, m4, ('violins2', 'violas', 'clarinet'), 53, 76, -4), (36, 42, (), ('violins', 'violins2', 'violas'), 57, 79, -5)): strings(S, ch[a:e], .46, t, nm, lo, hi, g, swell=grow)
    S.part('bell', -.35, .7, -8).play([(84, 3, 62), (96, 3, 70), (105, 3, 65), (114, 3, 65), (120, 3, 65)], .5, 0); S.part('timpani', .1, .6, -6).play([(84, 1, 38), (90, 1, 46), (95, .5, 45), (96, 1, 46), (102, 1, 48), (105, 1, 41), (113, .5, 48), (114, 1, 41)], .55, 0); S.part('clarinet', .05, .35, -3).play(line('d5:2 c5:1 | bb4:1 c5:1 e5:1 | f5:3 | r:3 | r:2 c5:1 | f5:4', 108), .5, .12, .3); S.part('horn', .35, .6, -6).play([(108, 3, 58), (111, 3, 60), (114, 6, 57), (120, 5, 57)], .42, .12, .3); return S


def choice():
    S = Song('music_choice', 54, 3, 21, True, sway=.02); C = 'Dm9 Bbmaj7 F/A Gm7 Dm/F Bb Asus4'.split(); ch = [(i * 9, 9, c) for i, c in enumerate(C)]; sw = [(0, .65)] + [q for i in range(7) for q in ((i * 9 + 4.5, [1., .9, 1.1, .95, 1.15, .95, .85][i]), (i * 9 + 8.7, .62))] + [(63, .65)]
    strings(S, ch, .40, (), ('violins', 'violins2', 'violas'), 57, 79, -6, swell=sw, most=9, low_oct=False, dist=.55); P = S.part('felt', .05, .22, 2, slack=16, width=.8); P.play([(1, 2, 74), (5.5, 2, 72), (10, 2, 69), (14, 2, 77), (19, 2, 72), (21, 1, 69), (28, 2, 74), (32.5, 2, 70), (37, 2, 69), (41, 1, 74), (42, 1, 76), (43, 3, 81), (47, 2, 77), (51, 2, 74), (56, 2, 69), (59, 3, 64)], .32, .10, .65, hold=6); P.play([(0, 3, 38), (18, 3, 45), (36, 3, 41), (54, 3, 45)], .27, .02, hold=8); S.part('cello', -.1, .3, -5).play(line('d3:2 e3:1 | a3:3 g3:2', 36.0), .36, .12); return S


def credits():
    S = Song('music_credits', 72, 3, 22, False, [(0, .97), (20, 1.), (24, .95), (27, 1.), (45, .95), (48, .97), (57, .9), (66, .75)], tail=5, sway=.012); C = (hA1 + ' ' + hA2 + ' ' + hA1 + ' Bb Gm C F Bb Gm7 C F Bb/F F').split(); ch = [(i * 3, 3, c) for i, c in enumerate(C)]; assert len(C) == 22
    g = [(0, .8), (12, .95), (21, 1.0), (24, .72), (36, .95), (45, 1.05), (54, .85), (66, .4)]; m = line(A1 + A2, 0, 12); q = line(A1 + A2, 24); S.part('violins', -.45, .3, 2, swell=g).play(m[:8], .66, .14).play(m[8:], .70, .16, .45); S.part('horn', .3, .4, 1, swell=g).play([(b, d, k - 12) for b, d, k in m][:8], .66, .14).play([(b, d, k - 12) for b, d, k in m][8:], .70, .16, .45); S.part('flute', -.1, .4, -5, swell=g).play(m, .56, .1)
    S.part('cello', -.1, .22, 0).play([(b, d, k - 12) for b, d, k in q][:8], .56, .16).play([(b, d, k - 12) for b, d, k in q][8:], .60, .18, .4); S.part('clarinet', .1, .3, -4).play(q[8:], .48, .14, .4); e = line('d5:2 bb4:1 | bb4:1 a4:1 g4:1 | e4:1 g4:1 bb4:1 | a4:3 | r:3 | c5:3', 48); S.part('violins', -.45, .3, -2, swell=[(48, 1), (66, .7)]).play(e, .54, .14, .3)
    strings(S, ch[:8], .50, m, ('violins2', 'violas', 'clarinet'), 53, 76, -5, swell=g); strings(S, ch[8:16], .42, q, ('violins2', 'violas'), 57, 76, -7, swell=g); strings(S, ch[16:], .40, e, ('violins2', 'violas'), 53, 70, -7, swell=g); S.part('trombone', .5, .6, -8, swell=g).play(basses(ch[:8], 41), .56, .1); H = S.part('harp', .45, .25, -1, swell=g); H.play(arp(ch[:20], [0, 1, 2, 3, 4, 3], 50, .5, 38, None, .1), .5, .05, hold=2.4); H.play([(60, 1, 53), (60.5, 1, 58), (61, 1, 65), (61.5, 1, 70), (63, 1, 65), (63.6, 1, 72), (64.2, 2, 77)], .4, hold=5)
    S.part('timpani', .1, .6, -6).play([(0, 1, 38), (6, 1, 46), (11, .5, 45), (12, 1, 46), (18, 1, 48), (21, 1, 41), (57, 1, 41)], .55, 0); S.part('bell', -.35, .7, -8).play([(0, 3, 62), (21, 3, 65), (57, 3, 65), (63, 3, 65)], .45, 0); S.part('horn', .35, .6, -6).play([(48, 3, 58), (51, 3, 58), (54, 3, 60), (57, 3, 57), (60, 3, 58), (63, 4, 57)], .42, .12, .3); S.part('piano', 0, .2, -2).play([(b, 2, low(chord(c)[0], 34)) for b, d, c in ch[8:]], .4, .05, hold=3); return S


def valley_1():
    S = Song('music_valley_1', 58, 3, 21, False, [(30, 1.), (63, .8)], tail=7, sway=.04); H = S.part('harp', .2, .55, 0, slack=15); C = 'F Bb/F F Dm Bb F/A C C F'.split(); q = []
    for b, k in ((0, 'f3 c4 a4 d5'), (6, 'bb3 f4 d5'), (12, 'a3 f4 c5 g5'), (20, 'd3 a3 f4 e5'), (27, 'd5 e5 a5 g5'), (34, 'bb2 f3 d4 a4'), (41, 'a2 c4 f4 c5'), (48, 'c3 g3 e4 bb4'), (54, 'a4 g4'), (57, 'f3 c4 f4 a4 c5')): ks = k.split(); st = 1. if b in (27, 54) else .5; H.play([(b + i * st, 1, key(x)) for i, x in enumerate(ks)], .42, .10, hold=5)
    sw = [(0, .3), (12, .8), (30, 1.), (45, .9), (63, .3)]; S.part('violins', -.4, .7, -11, swell=sw).play([(6, 9, 77), (15, 9, 76), (27, 9, 74), (39, 9, 72), (51, 9, 72)], .34, .08); S.part('violas', .3, .7, -10, swell=sw).play([(9, 9, 65), (18, 9, 65), (30, 9, 62), (39, 9, 65), (48, 6, 64), (54, 7, 65)], .34, .08); return S
def valley_2():
    S = Song('music_valley_2', 54, 3, 22, False, [(33, 1.), (66, .8)], tail=7, sway=.04); P = S.part('felt', 0, .4, 3, slack=16, width=.9); m = line('d5:2 e5:1 | a5:3 | r:3 | r:1 g5:1 f5:1 | e5:3 | r:3 | d5:2 f5:1 | bb5:3 | r:1 a5:2 | r:3 | g5:1 a5:1 e5:1 | f5:3 | r:3 | r:3 | a4:2 c5:1 | g4:3 | r:3 | f4:2 g4:1 | a4:3'); P.play(m, .38, .14, hold=5); P.play([(0, 1, 38), (1, 1, 57), (3, 1, 36), (4, 1, 57), (5, 1, 64), (9, 1, 34), (10, 1, 53), (12, 1, 33), (13, 1, 57), (14, 1, 60), (18, 1, 34), (19, 1, 53), (21, 1, 31), (22, 1, 55), (23, 1, 62), (27, 1, 38), (30, 1, 36), (31, 1, 55), (33, 1, 41), (34, 1, 53), (35, 1, 57), (42, 1, 41), (43, 1, 57), (45, 1, 40), (46, 1, 55), (47, 1, 60), (51, 1, 34), (52, 1, 53), (54, 1, 41), (55, 1, 53), (56, 1, 60), (60, 1, 29), (61, 1, 65)], .30, .08, hold=4.5); S.part('violas', .2, .7, -13, swell=[(18, .3), (30, 1), (45, .9), (62, .3)]).play([(18, 9, 62), (27, 6, 62), (33, 9, 60), (42, 9, 60), (51, 9, 60)], .34, .08); return S
def valley_3():
    S = Song('music_valley_3', 56, 3, 24, False, None, 'valley', 9, sway=.05); A = S.part('horn', -.35, .8, 0, 'valley', 18); q = S.part('horn', .6, 1., -8, 'valley', 18, detune=5)
    for b, t, v in ((0, '6:1 8:3', .5), (7, '8:1 9:1 10:3.5', .52), (15, '12:1.5 11:.5 10:1 9:1 8:3', .54), (34, '6:1 8:2 9:1 12:3.5', .52), (45, '10:1 9:1 8:1.5 6:3.5', .46), (62, '8:1 9:1 8:4', .4)): A.play(horncall(t, b), v, .16, .5)
    for b, t in ((26, '9:1 10:1 8:4'), (54, '6:1 8:1 6:4')): q.play(horncall(t, b), .36, .12)
    return S
def found():
    S = Song('music_found', 80, 3, 1, False, tail=2.75); S.part('harp', .2, .3, 2).play([(0, 1, 69), (.55, 1, 76)], .5, 0, hold=4); S.part('violins', -.35, .5, -8, swell=[(0, .5), (1.5, 1.), (3.2, .6)]).play([(.2, 2.9, 74)], .4, .04); S.part('violas', .25, .5, -10, swell=[(0, .5), (1.5, 1.), (3.2, .6)]).play([(.2, 2.9, 62)], .38, .04); return S


def band():
    S = Song('music_band', 115.2, 4, 48, True, room='out', mono=True, sway=.006); R = np.random.default_rng(6)
    IN = line('f4:1 bb4:1 d5:1 f5:1 | eb5:1.5 d5:.5 c5:2 | bb4:1 c5:.5 d5:.5 c5:1 a4:1 | f4:2 r:2'); a1 = line('d5:1 bb4:.5 c5:.5 d5:1 f5:1 | d5:1.5 c5:.5 bb4:2 | c5:1 a4:.5 bb4:.5 c5:1 eb5:1 | d5:3 r:1 | eb5:1 c5:.5 d5:.5 eb5:1 g5:1 | f5:1.5 d5:.5 bb4:2 | c5:1 d5:.5 c5:.5 bb4:1 g4:1 | a4:1 bb4:.5 c5:.5 f4:2'); a2 = a1[:24 - 1]; a2 = [n for n in a1 if n[0] < 24] + line('c5:1 d5:.5 c5:.5 a4:1 f4:1 | bb4:2.5 r:1.5', 24)
    b = line('g3:1 bb3:1 d4:1.5 c4:.5 | bb3:1 a3:1 g3:2 | f#3:1 a3:1 c4:1.5 bb3:.5 | a3:1 bb3:1 g3:2 | eb4:1 d4:.5 c4:.5 bb3:1 g3:1 | f3:1 bb3:1 d4:2 | c4:1 eb4:.5 d4:.5 c4:1 a3:1 | bb3:3 r:1'); ans = line('r:4 | r:2 d5:.5 d5:.5 d5:1 | r:4 | r:2 bb4:.5 bb4:.5 bb4:1 | r:4 | r:2 f5:.5 f5:.5 f5:1 | r:4 | r:1 d5:1 bb4:1 r:1'); tr = line('eb4:2 f4:2 | bb4:3 ab4:1 | g4:1 ab4:1 f4:1 g4:1 | eb4:4 | f4:2 g4:2 | c5:3 bb4:1 | ab4:1 bb4:1 g4:1 ab4:1 | f4:4 | eb4:2 f4:2 | bb4:3 ab4:1 | g4:1 ab4:1 bb4:1 c5:1 | db5:4 | c5:2 ab4:2 | g4:1 bb4:1 eb5:2 | d5:1 c5:.5 bb4:.5 ab4:1 f4:1 | eb4:3 r:1'); lk = line('f4:1 bb4:1 d5:1 f5:1 | eb5:1.5 d5:.5 c5:2 | a4:1 c5:1 eb5:1.5 d5:.5 | c5:2 f4:1 r:1')
    C = 'Bb F7 F7 F7 Bb Bb F7 Bb Eb Bb/F C7 F7 Bb Bb F7 Bb Eb Bb/F F7 Bb Gm Gm D7 Gm Eb Bb/F F7 Bb Eb Ab Bb7 Eb Bb7 Ab Bb7 Bb7 Eb Ab Eb Bbm/Eb Ab Eb Bb7 Eb Bb F7 F7 F7'.split(); assert len(C) == 48; ch = [(i * 4, 4, c) for i, c in enumerate(C)]
    tun = IN + shift(a1, 16) + shift(a2, 48); play = lambda n, notes, v, g, det, sl, sh=.86, up=0, arc=.08: S.part(n, 0, .15, g, slack=sl, detune=det, width=0).play([(x, d, k + up) for x, d, k in notes], v, arc, short=1., legato=None if sh > .95 else False) if sh >= 1 else S.part(n, 0, .15, g, slack=sl, detune=det, width=0).play([(x, d * (sh if d < 2 else .93), k + up) for x, d, k in notes], v, arc, legato=False)
    allm = tun + shift(ans, 80) + shift(lk, 176); play('trumpet', allm, .62, 0, 6, 13); play('trumpet', allm, .58, -2, -9, 17); play('clarinet', [n for n in tun if n[0] >= 16], .56, -4, 11, 15, up=12); play('clarinet', shift(tr, 112), .56, -1, 8, 14, 1.0, up=12); play('clarinet', shift(tr, 112), .52, -4, -10, 18, 1.0)
    play('trombone', shift(b, 80), .68, 3, -5, 14, .9); play('trombone', shift(b, 80), .64, 1, 9, 17, .9); eu = [(112 + x, d, k) for x, d, k in line('eb3:4 | f3:2 ab3:2 | bb3:2 d4:2 | bb3:4 | d4:2 bb3:2 | ab3:2 c4:2 | d4:2 bb3:2 | ab3:4 | g3:4 | ab3:2 c4:2 | bb3:2 eb4:2 | db4:4 | c4:2 eb4:2 | bb3:4 | ab3:2 d4:2 | bb3:3 r:1')]; play('trombone', eu, .42, -4, 4, 16, 1.0); third = [(x, d, k - (3 if (k % 12) in (2, 0, 5, 7) else 4)) for x, d, k in shift(a2, 48)]
    V = voices(ch, 3, 53, 70, tun); hs = [S.part('horn', 0, .2, -5, slack=14, detune=q, width=0) for q in (5, -7, 9)]; sn = S.part('snare', 0, .15, -9, slack=7, width=0); bd = S.part('bassdrum', 0, .2, -3, slack=8, width=0); tu = S.part('tuba', 0, .2, 0, slack=11, width=0); tu.play([(132, 32 - .12, 39)], .60, .05, .5)                              # the long note of the tuba in the middle is the tunnel: eight bars on one breath
    for i, (x, d, c) in enumerate(ch):
        bs, pcs, rt = chord(c); k = low(bs, 34); f = low((rt + 7) % 12, 34); trio = 28 <= i < 44; v = .44 if trio else .56
        if i < 4: tu.play([(x, .9, k), (x + 2, .9, k)], .6, 0, legato=False)
        elif not 33 <= i < 41: tu.play([(x, .85, k), (x + 2, .85, f if f != k else k)], v + .04, 0, legato=False)
        if i >= 4: [h.play([(x + o, .5, V[i][j]) for o in (1, 3)], v - .06, 0, legato=False, accent=0) for j, h in enumerate(hs)]
        else: [h.play([(x, 1.8, V[i][j]), (x + 2, 1.7, V[i][j])], .5, 0, legato=False) for j, h in enumerate(hs)]
        quiet = 33 <= i < 41; bd.play([(x, 1, 60), (x + 2, 1, 60)], (.36 if trio else .56) * (.8 if quiet else 1), 0); pat = [(1, .5), (3, .5)] if trio else [(0, .5), (1, .62), (1.5, .4), (2, .45), (3, .62), (3.5, .45)] if i % 4 != 3 else [(0, .5), (.5, .4), (1, .6), (2, .5), (2.5, .42), (2.75, .42), (3, .62), (3.5, .5)]; sn.play([(x + o, .3, 60)for o, _ in pat], .5 if trio else .58, 0, accent=0)
        if quiet: sn.notes = [n for n in sn.notes if not x <= n['b'] < x + 4]
    for i in range(28): sn.play([(188 + i / 7, .2, 60)], .26 + .010 * i + .02 * R.normal(), 0, accent=0)
    return S


PIECES = dict(music_title=(title, 'loop: the menu. The theme of the lost carriage: piano alone, then cello, then slow strings'), music_morning=(morning, 'chapter 1, after waking: harp like wheels on the rail, clarinet, strings, more and more light'), music_tunnel=(tunnel, 'low strings, one bell, the first four notes of the theme: something of 1974 is found'), music_village=(village, 'chapter 2, walking in the village: dulcimer, zither, clarinet, plucked strings, an accordion far back'), music_road=(road, 'loop: chapter 3, driving. 60 bars of 1.5 s, the same bars and chords as music_chase'), music_chase=(chase, 'loop: the silver car follows. 50 bars of 1.5 s, start it together with music_road'), music_storm=(storm, 'loop: chapter 4 on the lake: long low chords, tremolo, a horn like a ship'), music_secret=(secret, 'searching quietly in the boathouse and the gallery: celesta, viola, stone room'), music_climb=(climb, 'chapter 5, the way up behind the waterfall: an alphorn calls, another answers, then strings'), music_carriage=(carriage, 'chapter 6, the lost carriage stands there: the theme very slowly, solo cello and piano'), music_water=(water, 'loop: chapter 6, the water rises: a pulse that gets tighter, not louder'), music_bridge=(bridge, 'chapter 7, out into the evening sun: the theme in full, horn, strings, harp, bell'), music_choice=(choice, 'loop: chapter 7, standing before Nelly: held strings, single piano notes'), music_credits=(credits, 'the last picture and the names: the theme for everybody, ends calmly'), music_valley_1=(valley_1, 'the open valley: a harp far away'), music_valley_2=(valley_2, 'the open valley: a soft piano, single notes'), music_valley_3=(valley_3, 'the open valley: an alphorn far away and its answer from the other side'), music_found=(found, 'a clue or a letter is found: two harp notes and a held string'), music_band=(band, 'loop: the brass band of the village plays its march Six One Four, outdoors, mono'))


def make(names):
    os.makedirs(OUT, exist_ok=True); os.makedirs(mu_bank.WORK, exist_ok=True); mu_bank.fetch()
    for n in names: S = PIECES[n][0](); w = S.master(); write(os.path.join(OUT, n + '.flac'), w); np.savez_compressed(os.path.join(mu_bank.WORK, n + '.npz'), log=np.array([(i, *l) for i, p in enumerate(S.parts) for l in getattr(p, 'log', [])]), names=[p.name for p in S.parts], length=S.length); print(f"{n:16s} {len(w) / SR:6.1f} s, music {S.length:6.2f} s, {len(S.parts)} parts, {sum(len(p.notes) for p in S.parts)} notes; tilt {S.tilt:.1f}; loudest:", ', '.join(f'{k} {v:.0f}' for k, v in sorted(S.levels.items(), key=lambda q: -q[1])[:7]), flush=True)
    listing()
def listing():
    """the entries of the music in sounds/sounds.json. The other sounds there belong to sounds.py and voices.py"""
    J = [dict(name=n, file=f'music/{n}.flac', loop=q[1].startswith('loop'), gain=1.0, about=q[1]) for n, q in PIECES.items()]; f = os.path.join(os.path.dirname(OUT), 'sounds.json'); old = json.load(open(f))['sounds']
    k = next((i for i, s in enumerate(old) if s['name'].startswith('voice_')), len(old)); rest = lambda q: [s for s in q if not s['name'].startswith('music_')]
    with open(f + '.new', 'w') as o: o.write('{ "sounds": [\n' + ',\n'.join('  ' + json.dumps(s) for s in rest(old[:k]) + J + rest(old[k:])) + '\n] }\n')
    os.replace(f + '.new', f)


if __name__ == '__main__':
    do = sys.argv[1] if len(sys.argv) > 1 else 'table'; names = [n if n.startswith('music_') else 'music_' + n for n in sys.argv[2:]] if do in ('make', 'check') and len(sys.argv) > 2 else list(PIECES)
    if do == 'make': make(names)
    elif do == 'fetch': mu_bank.fetch()
    elif do == 'wav': os.makedirs(sys.argv[2], exist_ok=True); [subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(OUT, n + '.flac'), os.path.join(sys.argv[2], n + '.wav')], check=True) for n in PIECES]
    else: import mu_check; dict(check=mu_check.check, table=mu_check.table, preview=mu_check.preview, notes=mu_check.notes)[do](names)
