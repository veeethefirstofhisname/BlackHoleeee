"""Original score: a lullaby, a racing march in D, a calamity in D minor and a very small fanfare.

Sections are placed at exact film seconds, so downbeats land on the cuts, the flag, the jump, the
crash, the silence and the leap.
"""
import numpy as np

from . import synth as S
from .synth import Bus

N = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)


def m(n):
    """'F#5' to a MIDI number."""
    k = N[n[0]]
    i = 1
    if n[1] in '#b':
        k += 1 if n[1] == '#' else -1
        i = 2
    return 12 * (int(n[i:]) + 1) + k


def line(txt):
    """'D5:1.5 A4:.5 -:1' to (beat, dur, note) triples."""
    b, out = 0., []
    for w in txt.split():
        n, d = w.split(':')
        d = float(d)
        if n != '-':
            out.append((b, d, m(n)))
        b += d
    return out


LULL = 'A5:1 F#5:.5 A5:1 D6:.5 C#6:1 B5:.5 A5:1.5 G5:1 E5:.5 G5:1 B5:.5 A5:1 F#5:.5 D5:1.5'
THEME_A = 'D5:1.5 A4:.5 D5:.5 E5:.5 F#5:1 G5:.5 F#5:.5 E5:.5 D5:.5 E5:1 A4:1 D5:1.5 A4:.5 D5:.5 E5:.5 F#5:1 A5:1 G5:.5 F#5:.5 E5:.5 C#5:.5 D5:1'
THEME_B = 'A5:1 B5:.5 A5:.5 F#5:1 D5:1 G5:.75 A5:.25 B5:.5 G5:.5 A5:1 F#5:1 D6:2'
CHASE = 'D5:.5 D5:.5 F5:.5 E5:.5 D5:.5 A4:.5 D5:1 F5:.5 F5:.5 A5:.5 G5:.5 F5:.5 E5:.5 C#5:1 D5:.5 F5:.5 A5:.5 D6:1 C6:.5 Bb5:.5 A5:.5 G5:.5 F5:.5 E5:.5 C#5:.5 D5:1 A5:1'


def compose(cue):
    b = Bus(60.)
    btn, launch, land, gust, _ = cue['marks']
    add = b.add

    def lull(t0, beat, inst='box', v=.6, tr=0, n=99, pan=.1, send=.5):
        for i, (q, d, k) in enumerate(line(LULL)):
            if i < n:
                add(S.mallet(k + tr, 2.2, v, inst), t0 + q * beat, 1., pan, send)

    def pad(t, d, notes, v=.45, inst=S.strings, send=.45, **k):
        for i, n in enumerate(notes):
            add(inst(m(n), d, v, seed=i, **k), t, 1., (i / max(len(notes) - 1, 1) - .5) * 1.1, send)

    def ost(t0, beat, chords, v=.55, sub=2, bright=1.):
        """Spiccato ostinato: one chord symbol list per beat."""
        for i, ch in enumerate(chords):
            for j in range(sub):
                k = ch[(i * sub + j) % len(ch)]
                add(S.strings(k, beat / sub * .7, v * (1. if j == 0 else .75), True, seed=i * 5 + j, bright=bright), t0 + (i + j / sub) * beat, 1., -.45 + .15 * (j % 2), .22)

    def melody(t0, beat, txt, inst, v, tr=0, pan=0., send=.3, stacc=.92, upto=99., **k):
        for q, d, n in line(txt):
            if q < upto:
                add(inst(n + tr, d * beat * stacc, v, **k), t0 + q * beat, 1., pan, send)

    D, G, A, Bm, Em = [62, 66, 69, 66], [62, 67, 71, 67], [61, 64, 69, 64], [62, 66, 71, 66], [64, 67, 71, 67]
    Dm, Gm, A7, Bb = [62, 65, 69, 65], [62, 67, 70, 67], [61, 64, 69, 67], [62, 65, 70, 65]

    # ---- 0.0 nursery
    lull(.15, .30, 'box', .50, 0, 9)
    pad(.0, 2.8, ('D4', 'A4', 'F#5'), .20)
    for i in range(6):
        add(S.pizz(m(('D3', 'A3', 'F#3', 'A3', 'E3', 'A3')[i]), .5, .35 + .06 * i), 1.35 + i * .25, 1., -.3, .3)
    # ---- 2.8 the grid: dominant pedal, rolls, three clicks, breath
    for i in range(int(2.05 / .052)):
        u = i / (2.05 / .052)
        add(S.snare(.10 + .42 * u ** 1.6, .10, i % 5), 2.85 + i * .052, 1., .1, .25)
    for i in range(18):
        add(S.timp(m('A2'), .5, .12 + .42 * (i / 17) ** 1.5), 2.85 + i * .115, 1., -.15, .35)
    pad(2.8, 2.05, ('A3', 'E4', 'A4', 'C#5'), .34)
    for i, t in enumerate((3.95, 4.30, 4.65)):
        add(S.block(1150, .55), t, 1., .2, .3)
        add(S.brass(m('A4'), .10, .45), t, 1., .2, .3)
    add(S.swell(1.2, .8), 3.78, 1., 0, .3)
    # ---- 5.0 race: twelve beats to the lip of the jump
    q = 3.5 / 12
    t0 = 5.0
    add(S.cymbal(1., 2.6), t0, 1., 0, .4)
    add(S.kick(1.), t0, 1., 0, .2)
    pad(t0, .35, ('D3', 'A3', 'D4', 'F#4', 'A4'), .9, S.brass)
    ost(t0, q, [D] * 4 + [G, G, A, A] + [D, D, A, A], .62)
    melody(t0, q, THEME_A, S.brass, .80, 0, .25, upto=12.)
    melody(t0, q, THEME_A, S.mallet, .42, 12, .45, .3, upto=12., kind='xylo')
    melody(t0, q, THEME_A, S.flute, .28, 12, .5, upto=12.)
    bass = ['D2', 'A2', 'D2', 'F#2', 'G2', 'D3', 'A2', 'E2', 'D2', 'A2', 'A2', 'E2']
    for i in range(12):
        add(S.pizz(m(bass[i]) + 12, .4, .85), t0 + i * q, 1., -.2, .15)
        add(S.brass(m(bass[i]) + 12, q * .5, .42, True), t0 + i * q, 1., -.25, .2)
        add(S.snare(.62 if i % 2 else .22, .12, i), t0 + i * q, 1., .05, .18)
        add(S.snare(.20, .06, i + 3), t0 + (i + .5) * q, 1., .05, .18)
        add(S.snare(.24, .06, i + 5), t0 + (i + .75) * q, 1., .05, .18)
        add(S.hat(.6), t0 + (i + .5) * q, 1., .4, .1)
        if i % 4 == 0:
            add(S.kick(.7), t0 + i * q, 1., 0, .1)
    add(S.cymbal(.55, 1.4, 2), 6.1, 1., .3, .35)
    for i in range(10):       # up and over the loop
        add(S.harp(62 + [0, 4, 7, 12, 16, 19, 24, 19, 16, 12][i], .7, .35), 6.72 + i * .062, 1., -.6 + i * .12, .4)
    # ---- 8.5 the jump hangs in the air
    j = 8.5
    add(S.swell(.7, .9, 3), j - .7, 1., 0, .3)
    add(S.timp(m('D2'), 1.8, .8), j, 1., 0, .5)
    pad(j, 2.25, ('D4', 'A4', 'C#5', 'F#5'), .42)
    pad(j + .05, 2.2, ('D5', 'F#5', 'A5'), .40, S.choir, .7)
    for i in range(22):
        add(S.harp(50 + [0, 4, 7, 11, 12, 16, 19, 23][i % 8] + 12 * (i // 8), 1.6, .30 + .01 * i), j + .06 + i * .058, 1., -.8 + i * .075, .55)
    lull(j + .45, .24, 'glock', .30, 12, 7, .3, .7)
    for t in (.5, 1.0, 1.5, 1.95):
        add(S.timp(m('D2'), .8, .28), j + t, 1., 0, .4)
    add(S.swell(.8, .9, 4), j + 1.5, 1., 0, .3)
    # ---- 10.8 four beats flat out along the headboard
    q = .325
    t0 = 10.8
    add(S.cymbal(.8, 1.6, 21), t0, 1., .2, .35)
    ost(t0, q, [Bm, Bm, G, A], .66, 4, 1.15)
    melody(t0, q, 'B4:.5 D5:.5 F#5:.5 B5:.5 A5:.5 G5:.5 F#5:.25 E5:.25 C#5:.5', S.brass, .78, 0, .2)
    melody(t0, q, 'B4:.5 D5:.5 F#5:.5 B5:.5 A5:.5 G5:.5 F#5:.25 E5:.25 C#5:.5', S.flute, .3, 12, .5)
    for i in range(4):
        add(S.brass(m(('B1', 'B1', 'G1', 'A1')[i]) + 12, q * .6, .5, True), t0 + i * q, 1., -.25, .2)
        add(S.taiko(.7, 84), t0 + i * q, 1., 0, .2)
        for k in range(4):
            add(S.snare(.24 + .07 * i, .07, i + k), t0 + (i + k / 4) * q, 1., .05, .18)
    add(S.swell(.7, .9, 22), 11.4, 1., 0, .3)
    # ---- 12.1 the whole circuit, full orchestra
    q = .29
    t0 = 12.1
    add(S.cymbal(1., 2.8, 5), t0, 1., 0, .45)
    add(S.kick(1.), t0, 1., 0, .2)
    ost(t0, q, [D, D, Bm, Bm, G, G, A, A, D, D], .66, 2, 1.2)
    melody(t0, q, THEME_B, S.brass, .92, 0, .2)
    melody(t0, q, THEME_B, S.brass, .55, -12, -.3)
    melody(t0, q, THEME_B, S.strings, .55, 12, -.4)
    melody(t0, q, THEME_B, S.mallet, .34, 12, .5, .4, kind='glock')
    for i, (c, k) in enumerate((('D3', 'D2'), ('D3', 'A2'), ('B2', 'B1'), ('F#3', 'F#2'), ('G2', 'G2'), ('D3', 'D2'), ('A2', 'A2'), ('E3', 'E2'), ('D3', 'D2'), ('A2', 'A2'))):
        add(S.brass(m(c), q * .7, .5, True), t0 + i * q, 1., -.3, .25)
        add(S.timp(m(k), .6, .5 if i % 2 == 0 else .3), t0 + i * q, 1., -.1, .3)
        add(S.snare(.6 if i % 2 else .3, .13, i), t0 + i * q, 1., .05, .2)
        add(S.snare(.25, .06, i + 2), t0 + (i + .5) * q, 1., .05, .2)
        add(S.hat(.55), t0 + (i + .5) * q, 1., .4, .1)
    add(S.cymbal(.5, 1.2, 6), 13.5, 1., -.3, .35)
    # ---- 15.0 on tiptoe across the blanket
    q = .28
    t0 = 15.0
    pad(t0, 1.35, ('D3', 'A3'), .42)
    pad(t0 + 1.4, 1.35, ('Bb2', 'F3', 'D4'), .42)
    for i in range(10):
        k = ['D3', 'F3', 'A3', 'F3', 'D3', 'Bb2', 'D3', 'F3', 'E3', 'A2'][i]
        add(S.pizz(m(k), .4, .8), t0 + i * q, 1., -.2, .25)
        add(S.pizz(m(k) + 12, .3, .45), t0 + (i + .5) * q, 1., .3, .25)
        add(S.hat(.35), t0 + (i + .5) * q, 1., .4, .1)
    melody(t0 + .05, q, 'D4:.5 -:.5 F4:.5 E4:.5 D4:1 A3:1 -:.5 Bb3:.5 D4:.5 F4:.5 E4:1 C#4:1', S.reed, .55, -12, -.35, .3, .7, dark=True)
    lull(16.62, .25, 'box', .34, 0, 6, .35, .6)
    # ---- 17.8 door to door: the line climbs by step to the crash
    q = .30
    t0 = 17.8
    ost(t0, q, [Dm, Dm, [63, 67, 70, 67], [64, 68, 71, 68], [65, 69, 72, 69], [67, 70, 74, 70], [69, 73, 76, 73]], .70, 4, 1.25)
    for i, k in enumerate(('D5', 'D5', 'Eb5', 'E5', 'F5', 'G5', 'A5')):
        add(S.brass(m(k), q * .8, .55 + .06 * i), t0 + i * q, 1., .2, .25)
        add(S.brass(m(k) - 12, q * .8, .5 + .05 * i), t0 + i * q, 1., -.2, .25)
        add(S.taiko(.5 + .07 * i), t0 + i * q, 1., 0, .2)
        for j in range(4):
            add(S.snare(.16 + .05 * i, .06, i + j), t0 + (i + j / 4) * q, 1., .05, .2)
    add(S.swell(1.1, 1., 8), 18.8, 1., 0, .3)
    # ---- 19.9 crash, then a tower that cannot decide
    add(S.cymbal(1.2, 2., 9, .8), 19.9, 1., 0, .4)
    add(S.taiko(1.3, 60), 19.9, 1., 0, .3)
    for k in ('D3', 'Eb3', 'A3', 'Bb3', 'E4', 'F4'):
        add(S.brass(m(k), .45, .85), 19.9, 1., np.random.default_rng(m(k)).uniform(-.5, .5), .35)
    n = int(1.0 * S.SR)
    t = np.arange(n) / S.SR
    sl = 76 + 5.5 * np.sin(t * 5.6 - .6) * np.clip(t / .3, 0, 1) + 3 * t        # slide whistle follows the sway
    p = np.cumsum(S.hz(sl)) / S.SR * 2 * np.pi
    add((np.sin(p) + .15 * np.sin(2 * p)) * S.adsr(n, .05, .1, .9, .12) * .15, 20.22, 1., .2, .4)
    for i in range(16):
        add(S.strings(m('A4') + (i % 2), .05, .32, True, i), 20.2 + i * .055, 1., -.4, .3)
    # ---- the piano goes off: brute-force cheerfulness
    s16 = .0725
    tune = 'C6 E6 G6 E6 C6 E6 G6 C7 A6 G6 E6 G6 F6 D6 B5 G5 C6 E6 G6 E6 A6 F6 D6 B5 C6'.split()
    for i, k in enumerate(tune):
        t = btn + .02 + i * s16
        if t < 22.93:
            add(S.lead(m(k), s16 * .95, .95), t, 1., .15, .12)
            add(S.mallet(m(k), .3, .8, 'toy'), t, 1., .25, .15)
            if i % 2 == 0:
                add(S.lead(m('C4') + (0, 7, 5, 7)[(i // 2) % 4], s16 * 1.4, .7), t, 1., -.1, .1)
                add(S.snare(.35, .06, i), t, 1., .1, .1)
    # ---- 23.0 to 26.8: nothing at all. The silence is the joke.
    # ---- 26.8 the giant's theme
    for i, (k, d) in enumerate((('D2', .5), ('Eb2', .25), ('D2', .5), ('F2', .5), ('E2', .55))):
        t = 26.85 + [0, .5, .78, 1.25, 1.72][i]
        for o in (0, 12):
            add(S.brass(m(k) + o, d, .72 + .05 * i, True), t, 1., -.25 + .5 * (o > 0), .45)
        add(S.timp(m(k), 1., .75), t, 1., 0, .4)
        add(S.strings(m(k) + 12, d, .7), t, 1., .3, .4)
    # ---- 29.0 the stretch: a cluster that keeps opening
    for i in range(9):
        k = m('D3') + i * 3
        add(S.strings(k, 2.05 - i * .14, .30 + .035 * i, seed=i), 29.05 + i * .14, 1., -.8 + i * .2, .4)
    add(S.swell(1.3, 1., 14), 29.05, 1., 0, .3)
    add(S.cymbal(1.1, 2.2, 15, .85), 30.36, 1., .2, .4)
    add(S.taiko(1.3, 55), 30.36, 1., 0, .35)
    for k in ('D2', 'Ab2', 'D3', 'Eb3', 'A3'):
        add(S.brass(m(k), .7, .9, m(k) < 45), 30.36, 1., 0, .4)
    # ---- 31.2 chase: sixteen beats in the minor to the leap
    q = (launch - 31.2) / 16
    t0 = 31.2
    ost(t0, q, [Dm] * 4 + [Gm, Gm, A7, A7] + [Bb, Bb, Gm, Gm] + [A7, A7, A7, A7], .74, 4, 1.3)
    melody(t0, q, CHASE, S.brass, .88, 0, .2, .28, .85, 16.)
    melody(t0, q, CHASE, S.strings, .5, 12, -.45, .3, .85, 16.)
    melody(t0, q, CHASE, S.mallet, .35, 12, .5, .3, upto=16., kind='xylo')
    for i in range(16):
        add(S.taiko(.95 if i % 4 == 0 else .55, 70 if i % 2 == 0 else 96), t0 + i * q, 1., -.2 + .4 * (i % 2), .22)
        add(S.taiko(.4, 110), t0 + (i + .5) * q, 1., .3, .2)
        add(S.snare(.6 if i % 2 else .3, .11, i), t0 + i * q, 1., .05, .18)
        for j in (1, 2, 3):
            add(S.snare(.16, .05, i + j), t0 + (i + j / 4) * q, 1., .05, .15)
        k = m(['D2', 'D2', 'F2', 'D2', 'G2', 'G2', 'A2', 'A2', 'Bb2', 'Bb2', 'G2', 'G2', 'A2', 'A2', 'A2', 'A2'][i])
        add(S.brass(k, q * .55, .62, True), t0 + i * q, 1., -.3, .22)
        if i % 4 == 0:
            add(S.cymbal(.6, 1., 20 + i), t0 + i * q, 1., .35, .3)
    # ---- the leap: time opens for three quarters of a second
    add(S.cymbal(1., 1.6, 30), launch, 1., 0, .5)
    for i in range(14):
        add(S.harp(62 + [0, 4, 7, 12][i % 4] + 12 * (i // 4), 1., .42), launch + .02 + i * .042, 1., -.7 + .1 * i, .55)
    pad(launch, .72, ('D4', 'F#4', 'A4', 'D5'), .5, S.choir, .7)
    add(S.taiko(1.35, 50), land, 1., 0, .35)
    add(S.cymbal(1., 1.8, 31, .8), land, 1., 0, .4)
    pad(land, .30, ('D3', 'A3', 'D4', 'F4'), .9, S.brass)
    for i in range(7):         # running out of road
        add(S.taiko(.7 - .08 * i, 80), land + .28 + i * (.13 + .022 * i), 1., .1, .25)
        add(S.pizz(m('D4') - i, .4, .7), land + .28 + i * (.13 + .022 * i), 1., -.2, .25)
    # ---- 37.4 two bars of dread from the bassoon
    melody(37.55, .26, 'D3:.5 -:.5 C#3:.5 -:.5 D3:.5 F3:.5 E3:1.4', S.reed, .55, 0, -.25, .35, .75, dark=True)
    for t in (37.55, 37.81, 38.07):
        add(S.pizz(m('D2') + 12, .5, .6), t, 1., -.2, .3)
    # ---- 38.6 the inhale
    n = int(2.05 * S.SR)
    t = np.arange(n) / S.SR
    for i in range(6):
        f = S.hz(50 + i * 5 + 22 * (t / 2.05) ** 2.2)
        x = S.svf(S.saw(f, i * .17), 500 + 5000 * (t / 2.05) ** 2, .8, 0)
        add(x * (t / 2.05) ** 1.6 * .06, 38.66, 1., -.7 + i * .28, .4)
    add(S.swell(1.9, 1.1, 16), gust - 1.9, 1., 0, .3)
    # ---- 40.7 hurricane
    for i, (ch, d) in enumerate(((('D2', 'A2', 'D3', 'F3', 'Bb3', 'D4'), 1.10), (('Bb1', 'F2', 'D3', 'G3', 'Bb3', 'E4'), 1.12))):
        t = gust + i * 1.14
        for j, k in enumerate(ch):
            add(S.brass(m(k), d, .9, m(k) < 48), t, 1., -.5 + j * .2, .45)
            add(S.choir(m(k) + 12, d, .8, 'ah', j), t, 1., .5 - j * .2, .6)
        add(S.taiko(1.3, 48), t, 1., 0, .4)
        add(S.cymbal(1.1, 2.4, 33 + i, .8), t, 1., 0, .45)
        for j in range(8):
            add(S.timp(m('D2') if i == 0 else m('Bb1'), .4, .45), t + j * .138, 1., 0, .3)
    # ---- 43.0 slow motion: the lullaby again, very far away
    add(S.kick(1., 40, 1.4), 43.0, 1., 0, .6)
    lull(43.15, .335, 'box', .62, 0, 12, 0., .9)
    pad(43.0, 3.0, ('D3', 'A3', 'F#4', 'A4'), .34, S.strings, .7)
    pad(43.1, 2.9, ('F#5', 'A5'), .26, S.choir, .9, vowel='oo')
    for t in (43.6, 43.82, 44.7, 44.92, 45.8):
        add(S.kick(.5, 42, .5), t, 1., 0, .3)
    # ---- 46.2 the cry: a sympathetic slide
    for i, (a, z, t, d) in enumerate(((74, 69, 46.5, .5), (74, 67, 47.1, .75))):
        n = int(d * S.SR)
        f = S.hz(np.linspace(a, z, n) + .25 * np.sin(np.arange(n) / S.SR * 34))
        x = S.svf(S.saw(f, 0), np.full(n, 2600.), .8, 0)
        add(x * S.adsr(n, .05, .1, .9, .15) * .12, t, 1., -.35, .5)
    # ---- 48.0 peace
    lull(48.25, .36, 'box', .46, 0, 10, .1, .7)
    for t, d, ch in ((48.1, 1.9, ('D3', 'A3', 'F#4', 'A4')), (49.95, 1.0, ('G3', 'B3', 'D4', 'G4')), (50.95, 1.6, ('D3', 'A3', 'D4', 'F#4'))):
        pad(t, d, ch, .30, S.strings, .55)
    # ---- 51.8 the theme, limping home
    for i, (b_, d, k) in enumerate(line('D4:1.5 A3:.5 D4:.5 E4:.5 F#4:1 G4:.5 F#4:.5 E4:.5')):
        t = 52.0 + b_ * .47 + (.07 if i % 2 else 0)
        add(S.reed(k, d * .47 * .7, .42), t, 1., .2, .35)
    for i in range(7):
        add(S.pizz(m(('D3', 'A3', 'D3', 'A3', 'G3', 'D3', 'A3')[i]), .5, .5), 52.0 + i * .47 + (.06 if i % 2 else 0), 1., -.25, .35)
    # ---- 56.35 the smallest fanfare in the world
    f = 56.95
    for i in range(12):
        add(S.snare(.10 + .02 * i, .05, i), f - .55 + i * .045, .8, .1, .2)
    for b_, d, k in line('D5:.33 D5:.33 D5:.34 F#5:1 D5:.5 F#5:.5 A5:2.2'):
        for o, g in ((0, .8), (-5 if k != 81 else -3, .5)):
            add(S.hp(S.brass(k + o, d * .235, .75), 420) * .9, f + b_ * .235, g, .25, .3)
        add(S.mallet(k + 12, 1.2, .35, 'glock'), f + b_ * .235, 1., .4, .4)
    add(S.cymbal(.55, 1.6, 41, 1.2), f + 3 * .235 + .001, .8, .2, .35)
    add(S.timp(m('D3'), 1., .6), f + 3 * .235, 1., -.1, .35)
    add(S.cymbal(.6, 1.4, 42, 1.2), f + 3.2 * .235 + .235 * .8, .5, .2, .35)
    # ---- after the cut to black
    add(S.mallet(m('A5'), 2., .34, 'box'), 59.12, 1., .1, .9)
    add(S.mallet(m('D6'), 2., .34, 'box'), 59.42, 1., .1, .9)
    return b
