#!/usr/bin/env python3
"""The list of the movements: which piece of which recording, what is done with it."""
import numpy as np, mv_lib as M, mv_solve as V, mv_hand as A
from mv_lib import N, REST, rad, rot, qmul, qinv, slerp, smooth, X, Y, Z, norm
M.CAL.update({k: np.array(v) for k, v in dict(lhip=(.9997, .0266, 0, 0), lowerback=(.9981, .0611, 0, 0), upperback=(.9989, .0481, 0, 0), thorax=(.9992, .0387, 0, 0), lowerneck=(.9982, -.0592, 0, 0), upperneck=(.9971, .0757, 0, 0), head=(.9898, .1428, 0, 0), lclavicle=(.9992, .0387, 0, 0), rclavicle=(.9992, .0387, 0, 0)).items()})
AHEAD, UPPER, ONCE = 2, 4, 8
CLIPS = {}
def clip(name, flags, text, src):
    def d(f): CLIPS[name] = (f, flags, text, src); return f
    return d
def make(n): f, fl, t, s = CLIPS[n]; m = f(); return m, fl, t, s
def level(m, head=0., chest=0.):
    """take away what a recorded person always had: head down, chest forward (degrees that are given back)"""
    if chest: A.bend(m, ['spine_01', 'spine_03', 'spine_04'], X(rad(chest/3)))
    if head: A.bend(m, ['neck_01', 'neck_02', 'head'], X(rad(head/3)))
    return m
def period(m):
    y = M.yaw(M.mean(m.Q[:, 0])); d = rot(Z(-y), m.ank['_l']-m.ank['_r'])[:, 1]; d = d-d.mean(); r = np.correlate(d, d, 'full')[len(d)-1:]/np.arange(len(d), 0, -1); lo = 14; k = lo + int(np.argmax(r[lo:max(lo+1, int(len(d)*.75))])); return k
def steps(rec, t0=0, t1=None, cycles=1, sigma=.9, flip=False, rate=1., blend=8, head=0., chest=0., vmax=.5, hmax=.04, reach=.9965, change=None, lo=None, hi=None, to='ahead', keep=.4, arms=(7., 13.)):
    m = V.grab(rec, t0, t1, sigma, flip, rate); p = period(m)*cycles; c, a, b = V.seam(m, lo or int(p*.9), hi or int(p*1.1)+2, blend, 1); m = V.close(m, a, b, blend, True, to); level(m, head, chest)
    if keep < 1: A.upright(m, keep, min(keep, .25))
    if arms: A.hang(m, arms, (0., 6.) if arms[1] < 20 else None); A.clear(m)
    if change: change(m)
    V.contacts(m, vmax, hmax); m = V.turn_into_phase(m); m.rolls = True; return V.finish(m, reach)
def stay(rec, t0, t1, lo=8., hi=14., sigma=1.4, flip=False, blend=24, head=0., chest=0., still=True, rate=1., vmax=.12, always=True):
    """standing: both feet stand all the time (always) or step now and then"""
    m = V.grab(rec, t0, t1, sigma, flip, rate); blend = min(blend, m.T//5); hi = min(hi, m.T/V.FPS - blend/V.FPS - .1); lo = min(lo, hi-.2); c, a, b = V.seam(m, int(lo*V.FPS), int(hi*V.FPS)+1, blend, 2, still); m = V.close(m, a, b, blend, False); level(m, head, chest); mid(m); V.contacts(m, vmax, .05, always); return m
def mid(m):
    """the point 0 lies between the feet"""
    d = (m.ank['_l']+m.ank['_r'])/2; d = d.mean(0) - (REST[N['foot_l']]+REST[N['foot_r']])/2; d[2] = 0; m.pel = m.pel-d
    for S in m.ank: m.ank[S] = m.ank[S]-d
    return m
def src(r, a=None, b=None): return 'CMU %s%s' % (r.replace('_', '/'), '' if a is None else ' %.1f-%.1f s' % (a, b))

def base(rec, t0, t1, k=None, lo=8., hi=13., **o):
    """recorded standing as the ground for something laid by hand; k: gestures so big (None: as they are)"""
    m = stay(rec, t0, t1, lo, hi, **o)
    A.upright(m, .35, .2, True)
    if k is not None: A.calm(m, k, .3 if k < .4 else .6)
    return A.tall(A.hang(m))
def done(m, reach=.9985, clear=True):
    if clear: A.clear(m)
    return V.finish(m, reach)
def once(m, sec, frm=0.):
    """a loop is played once in so many seconds, slower or not: only its life is used"""
    n = int(sec*V.FPS); i = (np.arange(n) + int(frm*V.FPS)) % m.T; r = V.Move(m.pel[i], m.Q[i].copy(), {S: m.ank[S][i] for S in m.ank}, {S: m.fq[S][i] for S in m.fq}, {S: m.tq[S][i] for S in m.tq}, False, con=m.con[i]); return r
def loopto(m, sec): return A.stretch(m, int(round(sec*V.FPS)))
HAND = ' (laid by hand over a recording)'
# ---- standing
@clip('stand_1', 0, 'stands and waits, the weight goes slowly from leg to leg, the head wanders', src('077_02', 0, 15.5))
def _(): return done(base('077_02', 0, 15.5, 1., 9, 14))
@clip('stand_2', 0, 'stands relaxed, small shifts, arms hang', src('032_03', 0, 14)+', gestures taken out')
def _(): return done(base('032_03', 0, 14, .10, 9, 13))
@clip('stand_3', 0, 'stands, upright, looks ahead', src('031_01', 0, 17)+', gestures taken out')
def _(): return done(base('031_01', 0, 17, .08, 9, 13))
@clip('stand_4', 0, 'stands with the weight on one leg, one hand moves now and then', src('027_02', 0, 16)+', gestures small, feet closer')
def _():
    m = base('027_02', 0, 16, .22, 9, 13); narrow(m, .27); return done(A.tall(m))
def narrow(m, w):
    """feet not further apart than w metres"""
    l, r = m.ank['_l'], m.ank['_r']; d = l-r; n = np.hypot(d[:, 0], d[:, 1]).mean()
    if n > w: e = d*[1, 1, 0]*(1-w/n)/2; m.ank['_l'] = l-e; m.ank['_r'] = r+e; mid(m); m.pel[:, 0] *= .8
    return m
@clip('look_around', 0, 'stands and looks to both sides and behind', src('082_08', 0, 9.3))
def _(): return done(A.both_sides(base('082_08', 0, 9.3, None, 6.5, 9)))
@clip('listen_1', 0, 'listens, hands folded in front, small nods', src('041_11', 13.5, 25.9)+HAND)
def _():
    m = base('041_11', 13.5, 25.9, .06, 8, 12, flip=True); folded(m); return done(nods(m, ((.12, 7), (.17, 5), (.55, 6), (.6, 3), (.82, 4))), clear=False)
def nods(m, at, side=0.):
    u = np.arange(m.T)/m.T; d = sum(a*np.exp(-((np.remainder(u-c+.5, 1)-.5)*m.T/V.FPS/.16)**2) for c, a in at); A.nod(m, d)
    if side: A.gaze(m, qmul(Y(np.full(m.T, rad(side))), m.Q[:, N['head']]))
    return m
def folded(m, z=.995, y=.185):
    w = A.wander(m.T, 5, [.004, .003, .003], 2.)
    for S, k in (('_l', -1), ('_r', 1)):
        p = np.array([k*.075, y+(.0 if k < 0 else .035), z+(.0 if k < 0 else .012)]); A.arm(m, S, A.chest(m, p, .8)+w, A.carry(m, (k*.62, -.6, -.5)), A.carry(m, (-k*.80, .12, -.52)), A.carry(m, (-k*.35, -.93, .1)))
    return m
@clip('listen_2', 0, 'listens with the head a little to the side, arms hang', src('040_12', 57, 70)+', gestures small')
def _(): return done(nods(base('040_12', 56, 70, .12, 8, 12), ((.2, 5), (.24, 5), (.7, 6)), 6.))
@clip('talk_1', 0, 'talks, both hands speak calmly, then rest', src('041_10', 2, 12.8))
def _(): return done(base('041_10', 2, 12.8, .72, 8, 10.5))
@clip('talk_2', 0, 'tells something, hands open and close in front of the body', src('031_01', 4, 17.5))
def _(): return done(base('031_01', 4, 24, .75, 10, 14))
@clip('talk_3', 0, 'explains, the right hand counts', src('015_04', 80, 93.5))
def _(): return done(base('015_04', 80, 95.5, .62, 9, 14))
@clip('talk_4', 0, 'talks, the left hand shows', src('040_12', 42, 56))
def _(): return done(base('040_12', 42, 56, .72, 8, 13))
@clip('talk_5', 0, 'talks fast and close, hands small', src('032_03', 18, 27))
def _(): return done(base('032_03', 6, 15, .7, 6, 8.5))
@clip('talk_6', 0, 'talks, a big gesture, then calm', src('041_11', 2, 9.2))
def _(): return done(base('041_11', 13.5, 25.9, .75, 8, 12))
def point(S, k):
    m = once(base('031_01', 0, 17, .08, 9, 13), 3.2, 1.); T = m.T; e = A.keys(T, (0, 0.), (.08, 0.), (.33, 1.), (.68, 1.), (.93, 0.), (1, 0.)); d = norm(np.array([k*.32, .93, .04])); sh = A.places_of(m, 'upperarm'+S)
    p = sh + d*.488 + [0, 0, .01]; f = A.keys(T, (0, 0.), (.3, 0.), (.38, 1.), (.5, .6), (.62, 1.), (1, 1.)); g = p + d*.008*f[:, None]; h = A.places_of(m, 'hand'+S); arc = h*(1-e)[:, None] + g*e[:, None] - d*(np.sin(np.pi*e)*.10)[:, None]
    A.gaze(m, np.broadcast_to(Z(-k*rad(16)), (T, 4)), A.keys(T, (0, 0.), (.2, .8), (.75, .8), (1, 0.))); A.arm(m, S, arc, (k*.5, -.3, -.8), d, (-k*.55, 0, -.8), np.clip(e*2.2, 0, 1)); m.extra = dict(points_to=[round(float(x), 3) for x in d]); return done(m, clear=False)
@clip('point_l', ONCE, 'points ahead with the left arm and looks there', src('031_01')+HAND)
def _(): return point('_l', -1)
@clip('point_r', ONCE, 'points ahead with the right arm and looks there', src('031_01')+HAND)
def _(): return point('_r', 1)
@clip('wave', ONCE, 'lifts the right hand and waves three times', src('032_03', 0, 14)+HAND)
def _():
    m = once(base('032_03', 0, 14, .1, 9, 13), 3.0, 2.); T = m.T; t = np.arange(T)/V.FPS; e = A.keys(T, (0, 0.), (.06, 0.), (.26, 1.), (.76, 1.), (.97, 0.), (1, 0.)); w = 1.7*np.sin(2*np.pi*(t-.7)*1.6)*np.clip((t-.62)/.2, 0, 1)*np.clip((2.35-t)/.25, 0, 1); lag = np.sin(2*np.pi*(t-.76)*1.6)*np.clip((t-.62)/.2, 0, 1)*np.clip((2.35-t)/.25, 0, 1)
    g = np.stack([.335+.055*w, 0*t+.20, 1.50-.012*w*w], 1); h = A.places_of(m, 'hand_r'); arc = h*(1-e)[:, None]+g*e[:, None]+np.array([.03, .10, 0])*np.sin(np.pi*e)[:, None]; f = sweep(e, norm(np.stack([.10+.42*lag, 0*t+.10, 0*t+1.], 1))); A.arm(m, '_r', arc, (.55, -.25, -.8), f, norm(np.array([-1., .1, 0])*(1-e)[:, None]+np.array([-.1, 1., -.08])*e[:, None]), np.clip(e*4, 0, 1)); return done(m, clear=False)
@clip('arms_crossed', 0, 'stands with crossed arms, weight on one leg', src('077_02', 0, 15.5)+HAND)
def _():
    m = base('077_02', 0, 15.5, .3, 9, 14); T = m.T; w = A.wander(T, 7, [.004, .003, .004], 2.5); A.arm(m, '_l', A.chest(m, (.105, .150, 1.135))+w, A.carry(m, (-.55, .05, -.8)), A.carry(m, (.93, -.25, .16)), A.carry(m, (-.2, -.95, -.05)), shrug=.35)
    A.arm(m, '_r', A.chest(m, (-.095, .215, 1.165))+w, A.carry(m, (.55, .1, -.8)), A.carry(m, (-.90, -.10, .38)), A.carry(m, (-.1, -1., -.05)), shrug=.35); return done(m, clear=False)
@clip('hands_hips', 0, 'stands with both hands on the hips', src('040_10', 0, 6)+HAND)
def _():
    m = base('041_11', 13.5, 25.9, .15, 8, 12); P = 'pelvis'
    for S, k in (('_l', -1), ('_r', 1)):
        q = m.Q[:, 0]; g = m.pel + rot(q, np.array([k*.235, -.035, 1.045])-REST[0]); A.arm(m, S, g, rot(q, np.array([k*.9, -.42, .05])), rot(q, norm(np.array([-k*.42, .80, -.42]))), rot(q, np.array([-k*.9, -.35, -.1])), shrug=.1)
    return done(m, clear=False)
@clip('lean_rail', 0, 'leans on a rail with both forearms and looks into the distance', src('077_02', 0, 15.5)+HAND)
def _():
    m = base('077_02', 0, 15.5, .3, 9, 14); m.pel[:, :2] = m.pel[:, :2].mean(0) + (m.pel[:, :2]-m.pel[:, :2].mean(0))*.4; A.lean(m, 27., .075); w = A.wander(m.T, 3, [.003, .003, .0005], 3.)
    for S, k in (('_l', -1), ('_r', 1)): A.arm(m, S, np.array([k*.065, .57+.02*k, 1.105+.02*(k > 0)])+w, (k*.75, -.15, -.65), (-k*.86, .42, -.28), (-k*.25, -.2, -.95), shrug=.5)
    m.extra = dict(rail=dict(top=1.05, ahead=.42)); return done(m, clear=False)
@clip('read', 0, 'reads a paper held in both hands, turns the head along the lines', src('041_11', 14, 26)+HAND)
def _():
    m = base('032_03', 0, 14, .1, 9, 13); T = m.T; u = np.arange(T)/T; saw = np.remainder(u*7, 1); A.nod(m, 27+2.5*np.sin(2*np.pi*u)); A.gaze(m, qmul(Z(-rad(3.2)*(np.where(saw < .85, saw/.85, (1-saw)/.15)*2-1)), m.Q[:, N['head']])); w = A.wander(T, 9, [.004, .005, .006], 2.)
    for S, k in (('_l', -1), ('_r', 1)): A.arm(m, S, A.chest(m, (k*.125, .30, 1.13), .7)+w, (k*.55, -.35, -.75), (-k*.30, .70, .62), (-k*.80, .25, .1))
    m.extra = dict(paper=dict(middle=[0, .40, 1.24], size=[.21, .30])); return done(m, clear=False)
@clip('phone', 0, 'telephones, the phone at the right ear, the other hand speaks a little', src('040_12', 42, 56)+HAND)
def _():
    m = base('040_12', 42, 56, .5, 8, 13); q = m.Q[:, N['head']]; P = M.places(m.pel, m.Q); g = P[:, N['head']] + rot(q, np.array([.118, .062, -.055])); A.arm(m, '_r', g, A.carry(m, (.62, .25, -.74)), rot(q, norm(np.array([-.12, -.20, .97]))), rot(q, np.array([-1., .12, -.12])), shrug=.4); A.clear(m); return done(m, clear=False)
@clip('photo', 0, 'takes a photograph, the camera at the eye, small corrections', src('077_02', 0, 15.5)+HAND)
def _():
    m = loopto(base('077_02', 0, 15.5, .2, 6, 9, blend=16), 7.); h = m.Q[:, N['head']]; a = M.mean(h); A.gaze(m, qmul(M.power(qmul(h, qinv(a)), .25), Z(M.yaw(a)*.1))); q = m.Q[:, N['head']]; P = M.places(m.pel, m.Q); w = A.wander(m.T, 21, [.002, .002, .002], 1.)
    for S, k in (('_l', -1), ('_r', 1)): c = np.array([.092, .165, .035]) if k > 0 else np.array([-.055, .175, -.035]); A.arm(m, S, P[:, N['head']]+rot(q, c)+w, A.carry(m, (k*.42, .15, -.9)), rot(q, norm(np.array([-k*.35, .62, .70 if k > 0 else .45]))), rot(q, np.array([-k*.75, .35, -.1]) if k > 0 else np.array([.55, .1, .85])), shrug=.4)
    m.extra = dict(camera=dict(from_head=[.02, .20, .085])); return done(m, clear=False)
@clip('work_table', 0, 'stands at a table 0.90 m high and works with both hands', src('032_03', 0, 14)+HAND)
def _():
    m = base('032_03', 0, 14, .1, 9, 13); T = m.T; A.lean(m, 13.); A.nod(m, 22+A.wander(T, 4, [2.5], 2., 1)[:, 0]); t = 2*np.pi*np.arange(T)/T; a, b = A.wander(T, 31, [.045, .034, .008], .75), A.wander(T, 32, [.022, .022, .004], 1.4)
    A.arm(m, '_r', np.array([.13, .365, 1.005])+a, (.7, -.45, -.5), (-.45, .82, -.35), (-.35, .0, -.93)); A.arm(m, '_l', np.array([-.13, .37, 1.0])+b, (-.7, -.45, -.5), (.55, .78, -.30), (.35, .05, -.93)); m.extra = dict(table=dict(top=.90, near=.20)); return done(m, clear=False)
@clip('kneel_work', 0, 'kneels on the right knee and works on something low ahead', src('032_03', 0, 14)+HAND)
def _():
    m = base('032_03', 0, 14, .1, 9, 13); T = m.T; m.pel = (m.pel-m.pel.mean(0))*.5+[.0, -.03, .475]; A.lean(m, 32., 0.); A.nod(m, 24+A.wander(T, 5, [2.], 2., 1)[:, 0]); A.footing(m, (-.13, .30), (.135, -.36), 6, 2, 0, 52); m.Q[:, N['thigh_r']] = X(rad(8)); m.Q[:, N['calf_r']] = X(rad(-70)); m.Q[:, N['thigh_l']] = qmul(Z(rad(10)), X(rad(80))); m.Q[:, N['calf_l']] = Z(rad(10)); a, b = A.wander(T, 41, [.045, .035, .02], .7), A.wander(T, 42, [.015, .015, .01], 1.5)
    A.arm(m, '_r', np.array([.10, .45, .52])+a, (.75, -.35, -.45), (-.35, .80, -.45), (-.5, -.1, -.85)); A.arm(m, '_l', np.array([-.12, .45, .49])+b, (-.8, -.2, -.3), (.45, .75, -.45), (.6, 0, -.8)); m.extra = dict(work=dict(at=[0, .57, .47])); return done(m, clear=False)
def bow(m, e, drop, deg, back=.02):
    """bend and sink with the course e (0..1)"""
    A.lean(m, deg*e, back*e); m.pel = m.pel - np.stack([0*e, 0*e, drop*e], -1); return m
@clip('pick_up', ONCE, 'picks something up from the ground with the right hand and looks at it', src('031_01', 0, 17)+HAND)
def _():
    m = once(base('031_01', 0, 17, .08, 9, 13), 2.8, 3.); T = m.T; e = A.keys(T, (0, 0.), (.05, .02), (.40, 1.), (.50, 1.), (.84, 0.), (1, 0.)); A.footing(m, (-.115, .10), (.12, -.14), 8, 10); m.con[:] = True; h = A.places_of(m, 'hand_r'); bow(m, e, .47, 64., .04); l = A.keys(T, (0, 0.), (.4, 26.), (.55, 24.), (.8, 30.), (1, 0.)); A.nod(m, l*.6); w = A.keys(T, (0, 0.), (.10, .0), (.38, 1.), (.90, 1.), (1, .85)); g = A.keys(T, (0, (.27, .02, .88)), (.10, (.27, .06, .85)), (.40, (.12, .42, .20)), (.49, (.12, .42, .195)), (.62, (.15, .42, .55)), (.80, (.15, .33, 1.13)), (.93, (.15, .31, 1.12)), (1, (.18, .27, 1.05)))
    tl = A.keys(T, (0, 0.), (.15, 0.), (.38, 30.), (.52, 30.), (.72, 0.), (1, 0.)); lift(m, '_r', tl); f = A.keys(T, (0, (0, .1, -1.)), (.38, (-.1, .35, -.93)), (.5, (-.1, .35, -.93)), (.8, (-.35, .85, .35)), (1, (-.35, .85, .2))); pn = A.keys(T, (0, (-1., 0, 0)), (.38, (-.5, -.7, -.4)), (.5, (-.5, -.7, -.4)), (.8, (-.75, .1, .6)), (1, (-.85, .1, .4)))
    A.arm(m, '_r', g, (.7, -.5, -.3), f, pn, w); q = A.keys(T, (0, 0.), (.12, 0.), (.4, 1.), (.52, 1.), (.75, 0.), (1, 0.)); A.arm(m, '_l', np.array([-.18, .30, .60]), (-.8, -.4, .1), (.25, .75, -.6), (.2, -.4, -.9), q); m.extra = dict(thing=dict(at=[.10, .47, .03], grasp=round(.45*T/V.FPS, 2))); return done(m, clear=False)
def lift(m, S, deg):
    """the heel of a standing foot comes up by these degrees, the ball stays"""
    f = m.fq[S].copy(); J = m.ank[S]+rot(f, V.BALL[S]-V.ANK[S]); f = qmul(f, X(-rad(deg))); m.ank[S] = J-rot(f, V.BALL[S]-V.ANK[S]); m.fq[S] = f; m.con[:, 0 if S == '_l' else 2] &= deg < .5; return m
def sweep(e, last, mid=(.15, 1., -.1)):
    """the fingers go from hanging down over ahead to their last direction"""
    e = np.asarray(e)[:, None]; return norm(np.array([0, .12, -1.])*(1-e)**1.5+np.array(mid)*np.sin(np.pi*e)*.9+np.asarray(last)*e**1.5)
def hand_over(m, course, palm0, palm1, out=(.6, -.35, -.7)):
    """the right hand goes out to somebody and back"""
    T = m.T; e = A.keys(T, *course); h = A.places_of(m, 'hand_r'); g = np.array([.10, .47, 1.12]); arc = h*(1-e)[:, None]+g*e[:, None]+np.array([.02, .03, .02])*np.sin(np.pi*e)[:, None]; A.lean(m, 7*e); f = norm(np.array([-.04, .3, -.95])*(1-e)[:, None]+np.array([-.12, .98, .10])*e[:, None]); A.arm(m, '_r', arc, out, f, A.keys(T, (0, palm0), (.35, palm1), (1, palm1)), M.ease(e*1.7)); A.nod(m, 10*e); m.extra = dict(hand=dict(at=[.08, .60, 1.13], from_s=round(.36*T/V.FPS, 2), to_s=round(.62*T/V.FPS, 2))); return done(m, clear=False)
@clip('give', ONCE, 'holds something out with the right hand, palm up, waits, takes the hand back', src('032_03', 0, 14)+HAND)
def _(): return hand_over(once(base('032_03', 0, 14, .1, 9, 13), 2.8, 4.), ((0, 0.), (.06, 0.), (.36, 1.), (.62, 1.), (.92, 0.), (1, 0.)), (-1., 0, 0), (-.45, .0, .9))
@clip('take', ONCE, 'reaches out with the right hand, takes something, draws it to the chest', src('031_01', 0, 17)+HAND)
def _():
    m = once(base('031_01', 0, 17, .08, 9, 13), 2.6, 5.); T = m.T; e = A.keys(T, (0, 0.), (.06, 0.), (.38, 1.), (.52, 1.), (.82, .5), (1, .5)); h = A.places_of(m, 'hand_r'); g = A.keys(T, (0, (.27, .05, .88)), (.05, (.27, .05, .88)), (.38, (.09, .475, 1.13)), (.50, (.09, .475, 1.13)), (.80, (.13, .28, 1.12)), (1, (.13, .27, 1.11))); w = A.keys(T, (0, 0.), (.12, .6), (.2, 1.), (1, 1.)); A.lean(m, 7*np.where(np.arange(T)/T > .5, np.maximum(0, 2*e-1), e)); A.nod(m, A.keys(T, (0, 0.), (.3, 12.), (.6, 14.), (.85, 20.), (1, 14.))); f = A.keys(T, (0, (0, .2, -1.)), (.36, (-.12, 1., .05)), (.55, (-.12, 1., .05)), (.85, (-.45, .85, .25)), (1, (-.45, .85, .25))); A.arm(m, '_r', g, (.65, -.4, -.65), f, A.keys(T, (0, (-1., 0, 0)), (.36, (-.98, 0, -.15)), (.8, (-.8, 0, .5)), (1, (-.8, 0, .5))), w); m.extra = dict(hand=dict(at=[.07, .60, 1.13], grasp=round(.45*T/V.FPS, 2))); return done(m, clear=False)
@clip('pull_lever', ONCE, 'takes a big lever with both hands, leans back and pulls it over with the whole body', src('032_03', 0, 14)+HAND)
def _():
    m = once(base('032_03', 0, 14, .1, 9, 13), 3.4, 1.); T = m.T; A.footing(m, (-.13, .16), (.15, -.17), 8, 22); p = A.keys(T, (0, 0.), (.30, 0.), (.40, .10), (.66, 1.), (.80, 1.), (1, 1.)); l = A.keys(T, (0, 0.), (.22, 14.), (.32, 12.), (.42, -4.), (.60, -17.), (.75, -8.), (1, 2.)); y = A.keys(T, (0, 0.), (.22, .055), (.32, .05), (.45, -.04), (.64, -.13), (.78, -.10), (1, -.04)); s = A.keys(T, (0, 0.), (.25, .03), (.42, .10), (.62, .13), (.8, .06), (1, .02)); A.lean(m, l, 0.); m.pel = m.pel+np.stack([0*y, y, -s], -1)
    a = rad(24)-p*rad(50); R = .98; piv = np.array([.05, .20, .12]); g = piv+R*np.stack([0*a, np.sin(a), np.cos(a)], 1); d = np.stack([0*a, np.sin(a), np.cos(a)], 1); w = A.keys(T, (0, 0.), (.04, 0.), (.24, 1.), (.84, 1.), (1, .0)); n = np.stack([0*a, np.cos(a), -np.sin(a)], 1)
    for S, k, o in (('_l', -1, -.045), ('_r', 1, .045)): A.arm(m, S, g+d*o-n*.055+[k*.075, 0, 0], (k*.7, -.45, -.5), norm(n*.42+np.array([-k*.88, 0, 0])), n-d*.15, w, shrug=.4)
    A.nod(m, 8.); m.extra = dict(lever=dict(turns_round=[.05, .20, .12], long=.98, from_degrees=24, to_degrees=-26, grasp_s=round(.24*T/V.FPS, 2), pull_s=[round(.33*T/V.FPS, 2), round(.66*T/V.FPS, 2)], leave_s=round(.84*T/V.FPS, 2))); return done(m, clear=False)
@clip('crank', 0, 'turns a crank with both hands, the back works with them', src('032_03', 0, 14)+HAND)
def _():
    m = loopto(base('032_03', 0, 14, .08, 6, 9), 3.2); T = m.T; u = np.arange(T)/T; a = 2*np.pi*2*u+.22*np.sin(2*np.pi*2*u-1.0); A.footing(m, (-.14, .13), (.16, -.14), 8, 18); c = np.array([0, .43, 1.02]); r = .16; g = c+r*np.stack([0*a, np.sin(a), np.cos(a)], 1); A.lean(m, 14+8*np.sin(a), .03); m.pel = m.pel+np.stack([.008*np.sin(a/2), .035*np.sin(a), .022*np.cos(a)-.035], 1); A.nod(m, 14.)
    for S, k in (('_l', -1), ('_r', 1)): A.arm(m, S, g+[k*.06, -.075, .0], (k*.75, -.35, -.5), (-k*.55, .82, -.12), (0, .15, -.98), shrug=.35)
    m.extra = dict(crank=dict(middle=c.tolist(), radius=r, turns=2, axis='x', begins='top', goes='ahead and down')); return done(m, clear=False)
@clip('turn_wheel', 0, 'turns a big upright wheel hand over hand', src('031_01', 0, 17)+HAND)
def _():
    m = loopto(base('031_01', 0, 17, .08, 6, 9), 3.2); T = m.T; u = np.arange(T)/T; c = np.array([0, .44, 1.15]); r = .21; A.footing(m, (-.15, .10), (.16, -.10), 8, 14)
    def hand(ph):   # half of the time on the rim, half of the time back in front of it
        v = np.remainder(u+ph, 1); on = v < .56; s = np.where(on, v/.56, (v-.56)/.44); e = M.ease(s); return on, np.where(on, s, 1-e), np.where(on, 0, np.sin(np.pi*s))
    tw = 0
    for S, k, ph in (('_l', -1, .5), ('_r', 1, 0.)):
        on, s, off = hand(ph); a = rad(62)-s*rad(104) if k > 0 else rad(180+62)-s*rad(104); p = c+r*np.stack([np.cos(a), 0*a, np.sin(a)], 1); t = np.stack([-np.sin(a), 0*a, np.cos(a)], 1); rd = np.stack([np.cos(a), 0*a, np.sin(a)], 1); g = p+np.array([0, -.085, 0])-np.array([0, .065, 0])*off[:, None]+rd*.012; g = V.smooth(g, 1.5, True); A.arm(m, S, g, (k*.75, -.3, -.6), norm(np.array([0, .90, 0])-rd*.42*1.), norm(-rd*.75+np.array([0, -.30, 0])), shrug=.35); tw = tw+(s-.5)*k*on
    m.extra = dict(wheel=dict(middle=c.tolist(), radius=r, axis='y', turns_degrees_per_loop=round(-104*1.786, 1))); return done(m, clear=False)
@clip('knock', ONCE, 'knocks three times at a door and waits', src('032_03', 0, 14)+HAND)
def _():
    m = once(base('032_03', 0, 14, .1, 9, 13), 2.8, 6.); T = m.T; t = np.arange(T)/V.FPS; e = A.keys(T, (0, 0.), (.05, 0.), (.24, 1.), (.62, 1.), (.88, 0.), (1, 0.)); k = sum(np.exp(-((t-c)/.065)**2) for c in (.92, 1.17, 1.42)); h = A.places_of(m, 'hand_r'); g = np.stack([0*t+.13, .335+0.05*k, 1.40-.01*k], 1); arc = h*(1-e)[:, None]+g*e[:, None]+np.array([.03, .06, 0])*np.sin(np.pi*e)[:, None]; f = sweep(e, norm(np.stack([0*t-.20, .36+.34*k, 0*t+.88], 1))); A.arm(m, '_r', arc, (.6, -.15, -.8), f, norm(np.array([-1., .1, 0])*(1-e)[:, None]+np.array([-.55, .80, -.1])*e[:, None]), np.clip(e*4, 0, 1)); m.extra = dict(door=dict(ahead=.47, height=1.47, knocks_s=[.92, 1.17, 1.42])); return done(m, clear=False)
# ---- going
@clip('walk_1', AHEAD, 'a man walks, even and unhurried', src('035_28'))
def _(): return steps('035_28')
@clip('walk_2', AHEAD, 'a woman walks, narrow track, hips swing a little', src('038_01'))
def _(): return steps('038_01')
@clip('walk_brisk', AHEAD, 'walks briskly, arms swing', src('008_01'))
def _(): return steps('008_01')
@clip('walk_slow', AHEAD, 'walks slowly', src('037_01'))
def _(): return steps('037_01')
@clip('stroll', AHEAD, 'strolls and looks about', src('132_40', 2, 7))
def _(): return steps('132_40', 1.6, 6.9, 2)
@clip('walk_old', AHEAD, 'an old person walks: short steps, bent back, feet hardly lifted', src('016_34')+', back bent')
def _(): return steps('016_34', 0, 2.2, change=old, keep=.8)
def old(m):
    A.bend(m, ['pelvis'], X(rad(-4))); A.bend(m, ['spine_02', 'spine_03', 'spine_04', 'spine_05'], X(rad(-6))); A.bend(m, ['neck_01', 'neck_02', 'head'], X(rad(5.5))); m.pel = m.pel-[0, .035, .028]; m.way *= .74
    for S in m.ank: c = m.ank[S][:, 1].mean(); m.ank[S][:, 1] = c+(m.ank[S][:, 1]-c)*.74; z = REST[N['foot'+S], 2]; m.ank[S][:, 2] = z+(m.ank[S][:, 2]-z)*.72; m.fq[S] = qmul(Z(M.yaw(m.fq[S])), M.power(qmul(Z(-M.yaw(m.fq[S])), m.fq[S]), .72))
    A.clear(m); r = A.stretch(m, int(m.T*1.06)); m.__dict__.update(r.__dict__)
@clip('jog', AHEAD, 'jogs lightly', src('016_35'))
def _(): return steps('016_35', sigma=.6, vmax=1.1, hmax=.05, blend=6, keep=.8, arms=(10., 24.))
@clip('run', AHEAD, 'runs', src('009_01'))
def _(): return steps('009_01', sigma=.6, vmax=1.2, hmax=.05, blend=5, keep=.8, arms=(10., 24.))
@clip('walk_back', 0, 'walks backwards', src('069_34', 5.3, 7.4))
def _(): return steps('069_34', 5.2, 8.2, to='back')
@clip('step_left', 0, 'steps to the left', src('069_42', .3, 4))
def _(): return steps('069_42', .5, 4.1, to='left', vmax=.3)
@clip('step_right', 0, 'steps to the right', src('069_48', .3, 3))
def _(): return steps('069_48', .3, 3., to='right', vmax=.3)
@clip('turn_left', 0, 'turns on the spot to the left with small steps', src('069_39', 4, 6.4))
def _(): return steps('069_39', 3.9, 6.6, lo=34, hi=62, vmax=.35, blend=10)
@clip('turn_right', 0, 'turns on the spot to the right with small steps', src('069_41', 4, 6.3)+', mirrored')
def _(): return steps('069_41', 3.9, 6.6, lo=34, hi=62, vmax=.35, blend=10, flip=True)
@clip('crouch', 0, 'crouches low and keeps watch', src('077_03', 4, 16.4)+', made lower')
def _():
    m = stay('077_03', 3.5, 16.4, 7, 11); m.pel = m.pel-[0, .03, .20]; return done(m)
@clip('crouch_walk', AHEAD, 'goes bent low, carefully', src('037_01')+', hips lowered, trunk bent')
def _():
    def c(m):
        A.lean(m, 34., .03); m.pel = m.pel-[0, 0, .15]
        for S, k in (('_l', -1), ('_r', 1)): A.arm(m, S, A.places_of(m, 'hand'+S)+[k*.02, .14, .04], (k*.5, -.5, -.7), shrug=.15)
        for S in m.ank: z = REST[N['foot'+S], 2]; m.ank[S][:, 2] = z+(m.ank[S][:, 2]-z)*.8; y = M.yaw(m.fq[S]); m.fq[S] = qmul(Z(y), M.power(qmul(Z(-y), m.fq[S]), .8)); u = m.ank[S][:, 1].mean(); m.ank[S][:, 1] = u+(m.ank[S][:, 1]-u)*.82
        m.way *= .82; r = A.stretch(m, int(m.T*1.08)); m.__dict__.update(r.__dict__)
    return steps('037_01', change=c)
@clip('carry', AHEAD, 'walks and carries something in front of the body with both hands', src('037_01')+', arms laid by hand')
def _():
    def c(m):
        A.lean(m, -4., 0.)
        for S, k in (('_l', -1), ('_r', 1)): A.arm(m, S, A.chest(m, (k*.17, .33, 1.03), .8), A.carry(m, (k*.6, -.6, -.5)), A.carry(m, (-k*.35, .92, .05)), A.carry(m, (-k*.75, .1, .6)))
    r = steps('037_01', change=c); r.extra = dict(load=dict(middle=[0, .42, 1.03], wide=.32)); return r

# ---- sitting
SIT = ', sitting laid by hand'
@clip('sit_1', 0, 'sits upright, hands in the lap, looks about now and then', src('077_02', 0, 15.5)+SIT)
def _(): return V.finish(A.seated(base('077_02', 0, 15.5, .1, 9, 14)))
@clip('sit_2', 0, 'leans back, one foot further ahead, hands on the thighs', src('032_03', 0, 14)+SIT)
def _(): return V.finish(A.seated(base('032_03', 0, 14, .1, 9, 13), lean=11, tilt=20, feet=((-.14, .47), (.13, .27)), spread=(12, 14), lap=((-.13, .27), (.14, .24)), seedw=10))
@clip('sit_3', 0, 'sits bent ahead, forearms on the thighs, hands together', src('031_01', 0, 17)+SIT)
def _():
    m = A.seated(base('031_01', 0, 17, .08, 9, 13), lean=-19, tilt=-2, feet=((-.17, .30), (.17, .33)), spread=(16, 17)); w = A.wander(m.T, 77, [.004, .004, .002], 2.); A.nod(m, 6.)
    for S, k in (('_l', -1), ('_r', 1)): A.arm(m, S, np.array([k*.060, .47+.03*(k > 0), .655+.018*(k > 0)])+w, (k*.85, -.25, -.4), (-k*.72, .55, -.42), (-k*.3, -.45, -.85), shrug=.5)
    return V.finish(m)
@clip('sit_4', 0, 'sits with feet close, looks around in the room', src('082_08', 0, 9.3)+SIT)
def _(): return V.finish(A.seated(A.both_sides(base('082_08', 0, 9.3, .2, 6.5, 9)), lean=2, feet=((-.08, .28), (.08, .30)), spread=(4, 4), lap=((-.05, .25), (.07, .23)), damp=.6, seedw=20))
@clip('sit_talk_1', 0, 'sits and talks, hands leave the lap and come back', src('041_10', 2, 12.8)+SIT)
def _(): return V.finish(A.seated(base('041_10', 2, 12.8, .8, 8, 10.5), damp=.6, lap=((-.075, .26), (.085, .24)), seedw=30))
@clip('sit_talk_2', 0, 'sits and tells something with both hands', src('031_01', 4, 24)+SIT)
def _(): return V.finish(A.seated(base('031_01', 4, 24, .8, 10, 14), lean=8, tilt=17, feet=((-.12, .40), (.14, .29)), damp=.6, lap=((-.08, .24), (.09, .22)), seedw=40))
@clip('sit_talk_3', 0, 'sits a little ahead and explains with the right hand', src('015_04', 80, 95.5)+SIT)
def _(): return V.finish(A.seated(base('015_04', 80, 95.5, .7, 9, 14), lean=-5, tilt=8, feet=((-.14, .33), (.15, .31)), damp=.6, seedw=50))
@clip('sit_window', 0, 'sits and looks out of the window on the left, the forearm on the sill', src('077_02', 0, 15.5)+SIT)
def _():
    m = A.seated(base('077_02', 0, 15.5, .1, 9, 14), lean=7, tilt=17, seedw=60); A.bend(m, ['spine_02', 'spine_04'], Z(rad(7))); h = m.Q[:, N['head']]; A.gaze(m, qmul(Z(rad(38)), h)); w = A.wander(m.T, 61, [.002, .003, .001], 3.); A.arm(m, '_l', np.array([-.36, .30, .775])+w, (-.65, -.6, -.45), (.25, .95, -.12), (.15, -.05, -1.), shrug=.5); L = np.array([.06, .28, .635]); A.arm(m, '_r', L+w, (.75, -.55, -.35), shrug=.1); m.extra['sill'] = dict(height=.74, side=-.36); return V.finish(m)
@clip('sit_read', 0, 'sits and reads a paper held in both hands', src('032_03', 0, 14)+SIT)
def _():
    m = A.seated(base('032_03', 0, 14, .1, 9, 13), lean=8, tilt=18, seedw=70); T = m.T; u = np.arange(T)/T; saw = np.remainder(u*6, 1); A.nod(m, 25+2*np.sin(2*np.pi*u)); A.gaze(m, qmul(Z(-rad(3.)*(np.where(saw < .85, saw/.85, (1-saw)/.15)*2-1)), m.Q[:, N['head']])); w = A.wander(T, 71, [.003, .004, .004], 2.)
    for S, k in (('_l', -1), ('_r', 1)): A.arm(m, S, np.array([k*.125, .29, .80])+w, (k*.62, -.45, -.65), (-k*.28, .68, .66), (-k*.80, .25, .1))
    m.extra['paper'] = dict(middle=[0, .38, .92], size=[.21, .30]); return V.finish(m)
@clip('sit_sleep', 0, 'sleeps sitting, the head has sunk to the chest and to a side', 'by hand')
def _():
    m = A.seated(base('031_01', 0, 17, .05, 9, 13), lean=15, tilt=22, feet=((-.13, .45), (.15, .41)), spread=(14, 16), damp=.05, lap=((-.09, .22), (.10, .20)), headk=.05, seedw=80); T = m.T; m = loopto(m, 9.); T = m.T; b = np.sin(2*np.pi*np.arange(T)/T*2); e = np.zeros(4); m.extra = dict(seat=.45)
    A.bend(m, ['spine_04'], X(rad(.7*b))); A.gaze(m, qmul(qmul(Z(rad(9)), Y(rad(11))), X(-rad(27-.9*b)))); return V.finish(m)
def change_seat(down, sec, peak):
    st = base('032_03', 0, 14, .1, 9, 13); si = A.seated(base('077_02', 0, 15.5, .1, 9, 14)); T = int(sec*V.FPS); feet = ((-.13, .33), (.12, .30)); A.footing(st, (-.13, .33), (.12, .30), 8, 8); f0 = (V.ANK['_l']+V.ANK['_r'])/2; off = np.array([-.005, .315, 0])-f0*[1, 1, 0]; st.pel = st.pel+off
    i = np.arange(T); a = V.Move(st.pel[i], st.Q[i].copy(), {S: st.ank[S][i] for S in st.ank}, {S: st.fq[S][i] for S in st.fq}, {S: st.tq[S][i] for S in st.tq}, False, con=st.con[i]); b = V.cut(si, 0, T) if si.T >= T else si; u = i/(T-1.)
    if not down: u = u[::-1]
    # hips go back first, then down; the chest goes ahead over the feet
    e = A.keys(T, (0, 0.), (.08, 0.), (.30, .16), (.55, .62), (.78, .98), (.86, 1.), (1, 1.)); y = A.keys(T, (0, 0.), (.06, .0), (.30, .42), (.55, .82), (.80, 1.), (1, 1.)); l = A.keys(T, (0, 0.), (.08, 2.), (.45, peak*.95), (.60, peak), (.82, peak*.35), (1, 0.)); q = A.keys(T, (0, 0.), (.10, 0.), (.90, 1.), (1, 1.)); w = A.keys(T, (0, 0.), (.16, 0.), (.50, 1.), (1, 1.)); g = A.keys(T, (0, 0.), (.50, 0.), (.92, 1.), (1, 1.))
    if not down: e, y, l, q, w, g = (x[::-1] for x in (e, y, l, q, w, g))
    m = a; hl = {S: A.places_of(b, 'hand'+S) for S in ('_l', '_r')}; hq = {S: b.Q[:, N['hand'+S]].copy() for S in ('_l', '_r')}; m.Q = slerp(a.Q, b.Q, np.broadcast_to(q[:, None], (T, 25))); m.pel = np.stack([a.pel[:, 0]*(1-e)+b.pel[:, 0]*e, a.pel[:, 1]*(1-y)+b.pel[:, 1]*y, a.pel[:, 2]*(1-e)+b.pel[:, 2]*e], 1); A.lean(m, l, 0.)
    for S, k in (('_l', -1), ('_r', 1)):
        P = M.places(m.pel, m.Q); kn = P[:, N['calf'+S]]; t = P[:, N['thigh'+S]]*.42+np.array([k*.13, .33+.10, .52])*.58+[k*.015, -.02, .11]; goal = t*(1-g)[:, None]+hl[S]*g[:, None]; A.arm(m, S, goal, (k*.7, -.65, -.2), w=w, shrug=.1); m.Q[:, N['hand'+S]] = slerp(m.Q[:, N['hand'+S]], hq[S], w)
    m.extra = dict(seat=.45, stand_ahead=round(float(off[1]), 3)); return V.finish(m)
@clip('sit_down', ONCE, 'sits down: hips back, chest ahead, hands to the thighs', 'by hand between stand_2 and sit_1')
def _(): return change_seat(True, 2.1, 34.)
@clip('stand_up', ONCE, 'stands up: chest ahead, hands push off the thighs', 'by hand between sit_1 and stand_2')
def _(): return change_seat(False, 1.8, 38.)
# ---- work that nobody recorded
def rim(c, r, up, deg):
    u = norm(np.array(up, float)); a = np.radians(deg); return np.array(c)+r*(np.cos(a)[..., None]*np.array([1., 0, 0])+np.sin(a)[..., None]*u)
def wheel(m, c, r, up, l, rr, seed, much):
    """both hands on a steering wheel that is never quite still"""
    T = m.T; th = A.wander(T, seed, [much], 1.6, 1)[:, 0]; n = np.cross([1., 0, 0], norm(np.array(up, float)))
    for S, k, a in (('_l', -1, l), ('_r', 1, rr)): t = rim((0, 0, 0), 1., up, np.full(T, a)+th+90); d = rim((0, 0, 0), 1., up, np.full(T, a)+th); A.arm(m, S, rim(c, r, up, np.full(T, a)+th)+d*.015-t*k*0+n*0-np.array([0, .078, 0])+[0, 0, -.012], (k*.62, -.35, -.72), norm(np.array([0, .82, 0])+t*k*.42-d*.22), -d*.8+np.array([0, .1, -.35]), shrug=.35)
    m.extra['wheel'] = dict(middle=list(c), radius=r, up=[round(float(x), 3) for x in norm(np.array(up, float))], turns_degrees=round(much, 1)); return m
@clip('drive_car', 0, 'drives a car, both hands on the wheel, looks at the road, now and then into a mirror', src('077_02', 0, 15.5)+SIT)
def _():
    m = A.seated(base('077_02', 0, 15.5, .1, 9, 14), seat=.30, lean=17, tilt=24, damp=.25, spread=(10, 12), headk=.55); A.pedal(m, '_l', -.17, .67, 28); A.pedal(m, '_r', .07, .66, 40); return V.finish(wheel(m, (0, .43, .745), .185, (0, .45, .90), 165., 15., 5, 3.2))
@clip('drive_bus', 0, 'drives a bus: upright, big flat wheel', src('031_01', 0, 17)+SIT)
def _():
    m = A.seated(base('031_01', 0, 17, .08, 9, 13), seat=.48, lean=8, tilt=17, damp=.3, spread=(14, 15), headk=.7); T = m.T; A.pedal(m, '_l', -.20, .42, 12); A.pedal(m, '_r', .16, .43, 24); h = m.Q[:, N['head']]; u = np.arange(T)/T; A.gaze(m, qmul(Z(rad(34*np.exp(-((u-.30)/.045)**2)-30*np.exp(-((u-.72)/.04)**2))), h)); return V.finish(wheel(m, (0, .415, .835), .225, (0, .82, .57), 158., 22., 8, 5.))
@clip('drive_train', 0, 'sits in the cab, the right hand on the lever, the left on the desk, looks ahead along the line', src('032_03', 0, 14)+SIT)
def _():
    m = A.seated(base('032_03', 0, 14, .1, 9, 13), seat=.50, lean=6, tilt=16, damp=.3, headk=.6, feet=((-.14, .40), (.14, .36)), seedw=90); T = m.T; u = np.arange(T)/T; p = A.keys(T, (0, 0.), (.45, 0.), (.52, 1.), (.90, 1.), (.97, 0.), (1, 0.)); g = np.array([.30, .355, .845])+np.stack([0*p, .035*p, -.004*p], 1); A.arm(m, '_r', g, (.6, -.55, -.55), (-.25, .82, -.42), (-.12, -.25, -.95), shrug=.3); w = A.wander(T, 91, [.003, .003, .0], 2.5); A.arm(m, '_l', np.array([-.22, .385, .825])+w, (-.7, -.5, -.45), (.12, .97, -.14), (.05, -.1, -1.), shrug=.3)
    A.nod(m, 13*np.exp(-((u-.52)/.06)**2)); m.extra.update(lever=dict(knob=[.28, .43, .80], goes=.035), desk=dict(top=.80, near=.31)); return V.finish(m)
@clip('row', 0, 'rows with two oars: long reach, pull with the back, hands down and away', 'by hand')
def _():
    m = loopto(A.seated(base('031_01', 0, 17, .05, 9, 13), seat=.28, damp=.1, headk=.3), 3.0); T = m.T; m.extra = dict(seat=.28); u = np.arange(T)/T; l = cyc(T, (0, 1.), (.12, .60), (.32, -.42), (.42, -.55), (.56, -.10), (.84, .92)); q0 = m.Q.copy()
    for n, k in zip(['pelvis']+A.SPINE, (13., 17., 20., 23., 25., 27.)): m.Q[:, N[n]] = X(-rad(k*l+2))
    A.gaze(m, X(-rad(9*l+2))); h = cyc(T, (0, .735), (.10, .685), (.22, .50), (.34, .27), (.42, .215), (.50, .26), (.62, .45), (.74, .60), (.90, .725)); z = cyc(T, (0, .70), (.04, .735), (.20, .73), (.38, .72), (.45, .665), (.55, .63), (.80, .615), (.93, .64)); x = cyc(T, (0, .17), (.2, .16), (.42, .115), (.6, .13), (.86, .17))
    for S, k in (('_l', -1), ('_r', 1)): A.arm(m, S, np.stack([k*x, h, z], 1), np.stack([0*x+k*.62, 0*x-.55, 0*x-.45], 1), norm(np.stack([0*x-k*.25, 0*x+.92, 0*x-.12], 1)), (0, -.05, -1.), shrug=.5)
    A.pedal(m, '_l', -.12, .57, 38, z=.0); A.pedal(m, '_r', .12, .57, 38, z=.0); m.extra['oars'] = dict(grip_at_catch=[.17, .815, .69], pull=[0, .40], back=[.45, .95]); return V.finish(m)
def cyc(T, *kv): return A.keys(T, *kv, loop=True)
@clip('tiller', 0, 'sits in the stern, the right hand on the tiller beside the body, looks ahead', src('077_02', 0, 15.5)+SIT)
def _():
    m = A.seated(base('077_02', 0, 15.5, .1, 9, 14), seat=.36, lean=3, tilt=13, damp=.35, headk=.8, feet=((-.16, .40), (.10, .36)), seedw=100); T = m.T; A.bend(m, ['spine_02', 'spine_04'], Z(-rad(5))); w = A.wander(T, 101, [.028, .006, .002], 1.8); A.arm(m, '_r', np.array([.43, .06, .66])+w, (.45, -.6, -.65), (.12, .84, -.52), (-.35, -.3, -.88), shrug=.3); m.extra['tiller'] = dict(grip=[.44, .14, .61], swings=.03); return V.finish(m)
def free(m):
    """no ground: the legs are solved to where the feet are wanted, nothing is held"""
    m.con = np.zeros((m.T, 4), bool); V.legs(m); V.wrists(m)
    for i in range(25): m.Q[:, i] = M.same(m.Q[:, i])
    m.pos = M.places(m.pel, m.Q); return m
def still(sec, rec='031_01', a=0, b=17):
    m = loopto(base(rec, a, b, .05, 9, 13), sec); I = np.array([1., 0, 0, 0])
    for n in A.TRUNK: q = m.Q[:, N[n]]; m.Q[:, N[n]] = M.power(q, .15)
    m.pel = np.tile(M.REST[0], (m.T, 1)); return m
@clip('tread_water', 0, 'keeps the head above water: arms scull, legs turn in turn', 'by hand; the point 0 is on the surface of the water')
def _():
    m = still(2.4); T = m.T; u = 2*np.pi*np.arange(T)/T; I = {}
    for n in A.TRUNK[:6]: m.Q[:, N[n]] = X(-rad(9+1.5*np.sin(2*u)))
    A.gaze(m, X(rad(3+1.5*np.sin(2*u))))
    for S, k, p in (('_l', -1, 0.), ('_r', 1, np.pi)):
        s = np.sin(2*u+p*0+.4*k); A.arm(m, S, np.stack([k*(.42+.13*s), .30+.03*np.cos(2*u), 1.15+.035*np.cos(4*u+k)], 1), (k*.55, -.6, -.55), norm(np.stack([k*(.45+.35*s), .85+0*s, -.12+0*s], 1)), norm(np.stack([-k*.45*np.cos(2*u+.4*k), 0*s, -1+0*s], 1)), shrug=.4)
        a = 2*u+p; m.ank[S] = np.stack([k*(.20+.12*np.sin(a)), -.10+.17*np.cos(a), .27+.10*np.sin(a-.9)], 1); m.fq[S] = qmul(Z(-k*rad(14+16*np.sin(a))), X(-rad(24+20*np.cos(a+.6)))); m.tq[S] = m.fq[S].copy(); q = Z(-k*rad(34)); m.Q[:, N['thigh'+S]] = qmul(q, X(rad(50))); m.Q[:, N['calf'+S]] = q
    m.pel = m.pel+np.stack([.008*np.sin(u), .01*np.cos(2*u), .018*np.sin(2*u+.6)], 1)-[0, 0, 1.515]
    for S in m.ank: m.ank[S] = m.ank[S]-[0, 0, 1.515]
    return free(m)
@clip('swim', AHEAD, 'breast stroke, the head comes up to breathe', 'by hand; the point 0 is on the surface of the water, ahead is where the head is')
def _():
    m = still(2.1); T = m.T; up = cyc(T, (0, 0.), (.12, .05), (.30, .7), (.42, 1.), (.56, .6), (.70, .1), (.85, 0.))
    for S, k in (('_l', -1), ('_r', 1)):
        g = np.stack([k*cyc(T, (0, .05), (.10, .09), (.24, .36), (.36, .32), (.46, .13), (.58, .06), (.75, .05)), cyc(T, (0, .06), (.10, .09), (.24, .16), (.36, .27), (.46, .25), (.58, .16), (.75, .07)), cyc(T, (0, 1.93), (.10, 1.90), (.24, 1.64), (.36, 1.36), (.46, 1.38), (.58, 1.68), (.75, 1.92))], 1)
        f = np.stack([-k*cyc(T, (0, .05), (.12, -.35), (.28, -.05), (.42, .55), (.58, .1), (.75, .05)), cyc(T, (0, .02), (.12, .15), (.28, .55), (.42, .30), (.58, .1), (.75, .02)), cyc(T, (0, 1.), (.12, .9), (.28, .75), (.42, .8), (.58, 1.), (.75, 1.))], 1); pn = np.stack([k*cyc(T, (0, .05), (.12, .6), (.28, .1), (.42, -.7), (.58, -.2), (.75, 0.)), cyc(T, (0, 1.), (.12, .8), (.28, .5), (.42, .5), (.58, 1.), (.75, 1.)), cyc(T, (0, .0), (.12, -.2), (.28, -.8), (.42, -.3), (.58, 0.), (.75, 0.))], 1); A.arm(m, S, g, (k*.85, -.05, .1), norm(f), pn, shrug=.75)
        m.ank[S] = np.stack([k*cyc(T, (0, .06), (.30, .08), (.48, .17), (.58, .25), (.68, .36), (.80, .16), (.90, .06)), cyc(T, (0, -.06), (.30, -.09), (.48, -.33), (.58, -.34), (.68, -.17), (.80, -.05), (.90, -.05)), cyc(T, (0, .085), (.30, .13), (.48, .44), (.58, .50), (.68, .33), (.80, .13), (.90, .085))], 1); t = cyc(T, (0, 62.), (.30, 58.), (.48, 25.), (.58, -12.), (.68, 0.), (.80, 40.), (.90, 62.)); o = cyc(T, (0, 4.), (.30, 6.), (.48, 25.), (.58, 55.), (.68, 40.), (.80, 10.), (.90, 4.)); m.fq[S] = qmul(Z(-k*rad(o)), X(-rad(t))); m.tq[S] = m.fq[S].copy(); w = cyc(T, (0, 8.), (.35, 10.), (.58, 40.), (.72, 25.), (.9, 8.)); q = Z(-k*rad(w)); m.Q[:, N['thigh'+S]] = q; m.Q[:, N['calf'+S]] = q
    for i in range(9, 17): m.Q[:, i] = M.smoothq(m.Q[:, i], 1.3, True)
    free(m); R = X(-rad(82-13*up)); m.Q = qmul(R[:, None], m.Q); m.pel = np.stack([0*up, .02*np.sin(2*np.pi*(np.arange(T)/T-.75)), -.16-.035*up], 1)
    hp = 82-13*up; A.gaze(m, X(-rad(hp-(26+38*up)))); m.way = 1.25; m.loop = True; m.pos = M.places(m.pel, m.Q); return m
@clip('fall', 0, 'falls through the air: arms out for balance, legs search for the ground', 'by hand')
def _():
    m = still(1.2); T = m.T; u = 2*np.pi*np.arange(T)/T; m.pel = m.pel+[0, 0, .05]
    for n, a in zip(A.TRUNK[:6], (6, 9, 12, 14, 16, 18)): m.Q[:, N[n]] = qmul(Z(rad(4*np.sin(u))), X(-rad(a+2*np.sin(u))))
    A.gaze(m, X(-rad(24+0*u)))
    for S, k, p in (('_l', -1, 0.), ('_r', 1, 2.2)): A.arm(m, S, np.stack([k*(.50+.04*np.sin(u+p)), .20+.11*np.cos(u+p), 1.44+.12*np.sin(u+p)], 1), (k*.2, -.6, -.8), norm(np.stack([k*.75+0*u, .45+.2*np.cos(u+p), .10+.3*np.sin(u+p)], 1)), (0, .15, -1.), shrug=.7); m.ank[S] = np.stack([k*.15+0*u, .02+.13*np.sin(u+p*1.2), .24+.06*np.cos(u+p*1.2)], 1); m.fq[S] = qmul(Z(-k*rad(6)), X(-rad(24+7*np.sin(u+p)))); m.tq[S] = m.fq[S].copy(); q = Z(-k*rad(10)); m.Q[:, N['thigh'+S]] = q; m.Q[:, N['calf'+S]] = q
    return free(m)
def landing(rec, t0, t1, deeper=0., ahead=0.):
    m = V.grab(rec, t0, t1, .7); m = V.turnall(m, M.yaw(M.mean(m.Q[:, 0]))); d = (m.ank['_l'][-6:]+m.ank['_r'][-6:]).mean(0)/2-(REST[N['foot_l']]+REST[N['foot_r']])/2; d[2] = 0; m.pel = m.pel-d
    for S in m.ank: m.ank[S] = m.ank[S]-d
    A.upright(m, .6, .4); V.contacts(m, .6, .035); c = m.con; i = max(int(np.argmax(c.any(1)))-1, 0)
    for j in range(4): on = np.where(c[:, j])[0]; c[on[0] if len(on) else 0:, j] = True
    T = m.T; e = A.keys(T, (0, 0.), (max(.02, i/T), 0.), (min(.9, i/T+.16), 1.), (min(.95, i/T+.34), .8), (1, 0.)); A.lean(m, ahead*e, .05*e*(ahead > 0)); m.pel = m.pel-np.stack([0*e, 0*e, deeper*e], 1); A.hang(m, (9., 16.)); return done(m)
@clip('land_soft', ONCE, 'lands on both feet and gives way in the knees', src('016_01', 1.33, 2.5))
def _(): return landing('016_01', 1.33, 2.5)
@clip('land_hard', ONCE, 'lands hard, goes deep into the knees, stands up again', src('013_11', 2.38, 3.4)+', made deeper')
def _(): return landing('013_11', 2.38, 3.4, .16, 24.)
@clip('climb', 0, 'climbs a ladder, right hand with left foot, then the other two', 'by hand; rungs .30 m apart, way goes up')
def _():
    m = still(2.4); T = m.T; u = np.arange(T)/T; m.to = V.TO['up']; m.way = .60; on = np.ones((T, 4), bool); w = 2*np.pi*u
    for n, a in zip(A.TRUNK[:6], (7, 5, 3, 1, 0, -1)): m.Q[:, N[n]] = qmul(qmul(Z(rad(5*np.sin(w))), Y(rad(3*np.cos(w)))), X(-rad(a)))
    A.gaze(m, qmul(Z(rad(4*np.sin(w))), X(rad(16+3*np.sin(2*w)))))
    m.pel = m.pel+np.stack([.028*np.cos(w-.5), 0*u-.105+.012*np.cos(2*w), -.045+.014*np.sin(2*w)], 1)
    def limb(ph, dur=.36):
        s = np.remainder(u-ph, 1); sw = s < dur; e = M.ease(np.clip(s/dur, 0, 1)); return sw, np.where(sw, .6*e-.6*s, .6*(1-s)), np.where(sw, np.sin(np.pi*np.clip(s/dur, 0, 1)), 0)
    for S, k, pf, ph in (('_l', -1, .04, .50), ('_r', 1, .54, .0)):
        sw, z, o = limb(pf); m.ank[S] = np.stack([0*u+k*.10, .165-.10*o, .071+z], 1); m.fq[S] = qmul(np.tile(Z(-k*rad(3)), (T, 1)), X(-rad(6+16*o))); m.tq[S] = m.fq[S].copy(); on[:, 1 if k < 0 else 3] = ~sw; on[:, 0 if k < 0 else 2] = False; q = Z(-k*rad(16)); m.Q[:, N['thigh'+S]] = q; m.Q[:, N['calf'+S]] = q
        sw, z, o = limb(ph, .32); A.arm(m, S, np.stack([0*u+k*.19, .235-.07*o, 1.36+z], 1), (k*.55, -.35, -.8), norm(np.array([-k*.15, .85, .45])), (0, .35, -.8), shrug=.6)
    free(m); m.con = on; m.extra = dict(ladder=dict(ahead=.30, rung=.30, foot_radius=.0)); return m
