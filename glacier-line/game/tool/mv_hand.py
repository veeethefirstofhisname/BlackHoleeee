#!/usr/bin/env python3
"""Arms to points, hands that lie on things, people who sit: laid over recorded trunks, heads and weight shifts."""
import numpy as np, mv_lib as M, mv_solve as V
from mv_lib import N, REST, rad, rot, qmul, qinv, slerp, smooth, X, Y, Z, norm
def hand_turn(S, fingers, palm):
    """turn of the hand whose fingers and palm look into these directions"""
    d, h, f = M.AX['arm'+S]; th0 = np.array([0, 1., 0]) - f*f[1]; fd = norm(np.asarray(fingers, float)); pn = np.asarray(palm, float); fd, pn = np.broadcast_arrays(fd, pn); pn = norm(pn - fd*(fd*pn).sum(-1, keepdims=True)); th = np.cross(fd, pn) if S == '_r' else np.cross(pn, fd)
    return qmul(M.frame(th, -fd), qinv(M.frame(th0, -f)))
def arm(m, S, goal, out, fingers=None, palm=None, w=1., shrug=.22, soft=None):
    """the wrist goes to goal [T,3], the elbow points towards out; w [T] 0: recording, 1: goal. fingers and palm: directions of the hand (none: as the arm carries it)"""
    T = m.T; P = M.places(m.pel, m.Q); w = np.broadcast_to(np.asarray(w, float), (T,)); g = np.broadcast_to(np.asarray(goal, float), (T, 3)); c, u, l, h = (N[b+S] for b in ('clavicle', 'upperarm', 'lowerarm', 'hand')); g = P[:, h]*(1-w)[:, None] + g*w[:, None]; o0 = P[:, l]-(P[:, u]+P[:, h])/2; o0 = norm(o0)*(1-w)[:, None] + norm(np.broadcast_to(np.asarray(out, float), (T, 3)))*w[:, None]
    # the shoulder goes a little with the hand
    r0 = rot(m.Q[:, N['spine_05']], REST[l]-REST[u]); sw = M.between(r0, g-P[:, u]); an = M.angle(sw); ka = rad(30)*np.tanh(shrug*an*np.clip(an/1.2, 0, 1)/rad(30)); m.Q[:, c] = qmul(M.power(sw, w*ka/np.maximum(an, 1e-6)), m.Q[:, c]); P = M.places(m.pel, m.Q)
    was = m.Q[:, l].copy(); m.Q[:, u], m.Q[:, l] = V.two(P[:, u], g, m.Q[:, u], m.Q[:, l], REST[l]-REST[u], REST[h]-REST[l], M.AX['arm'+S][1], .995, o0)
    mi = float((np.linalg.norm(M.places(m.pel, m.Q)[:, h]-g, axis=1)*w).max())*1000; m.miss = dict(getattr(m, 'miss', {})); m.miss[S] = round(mi, 1)
    carried = qmul(m.Q[:, l], qmul(qinv(was), m.Q[:, h])); m.Q[:, h] = carried if fingers is None else slerp(carried, np.broadcast_to(hand_turn(S, fingers, palm), carried.shape), w)
    return m
def chest(m, p, k=1.):
    """a point given in person space at rest, carried by the chest (k 1) or fixed in space (k 0)"""
    i = N['spine_04']; P = M.places(m.pel, m.Q); a = P[:, i] + rot(m.Q[:, i], np.asarray(p, float)-REST[i]); return a*k + np.asarray(p, float)*(1-k)
def carry(m, d, k=1.):
    d = np.asarray(d, float); return norm(rot(m.Q[:, N['spine_04']], d)*k + d*(1-k))
def keys(T, *kv, loop=False):
    """soft course through (time 0..1, value) pairs; values numbers or vectors"""
    from scipy.interpolate import PchipInterpolator as I
    t = np.array([a for a, _ in kv], float); v = np.array([np.atleast_1d(b) for _, b in kv], float); u = np.arange(T)/(T if loop else max(1, T-1))
    if loop: t = np.concatenate([t-1, t, t+1]); v = np.concatenate([v, v, v])
    r = I(t, v, axis=0)(np.clip(u, t[0], t[-1])); return r[:, 0] if r.shape[1] == 1 else r
def wander(T, seed, size, slow=1.2, dim=3, loop=True):
    """a small aimless course in space, the same every time; slow: seconds"""
    r = np.random.default_rng(seed).normal(size=(T, dim)); a = smooth(r, slow*V.FPS*.6, loop); return a/np.maximum(a.std(0), 1e-9)*size
def bend(m, names, turn):
    """turn a part of the trunk and all it carries (arms, neck, head) by one more turn in its own place; legs stay"""
    for i, n in enumerate(names):
        k = N[n]; chain = [j for j in range(25) if j == k or any(p == k for p in up(j))]; q = turn if np.ndim(turn) == 1 or len(np.shape(turn)) == 2 else turn[i]
        a = m.Q[:, k]; w = qmul(qmul(a, q), qinv(a))
        for j in chain: m.Q[:, j] = qmul(w, m.Q[:, j])
    return m
def up(j):
    r = []
    while M.PARENT[j] >= 0: j = M.PARENT[j]; r.append(j)
    return r
def gaze(m, q, w=1.):
    """the head looks along the turn q [T,4] in person space, the neck goes with it"""
    a = m.Q[:, N['spine_05']]; h = slerp(m.Q[:, N['head']], np.broadcast_to(q, (m.T, 4)), np.broadcast_to(np.asarray(w, float), (m.T,))); m.Q[:, N['head']] = h; m.Q[:, N['neck_01']] = slerp(a, h, .33); m.Q[:, N['neck_02']] = slerp(a, h, .67); return m
SPINE = ['spine_01', 'spine_02', 'spine_03', 'spine_04', 'spine_05']
def seated(m, seat=.45, lean=4., tilt=14., feet=((-.13, .33), (.12, .30)), spread=(9, 8), damp=.45, lap=((-.075, .265), (.085, .245)), gest=True, toes=8, headk=1., seedw=0):
    """somebody who was recorded standing sits: trunk, head and hands go on living, damped; pelvis on the seat, feet on the floor. lean: how far the chest leans back (degrees)"""
    T = m.T; Qo = m.Q.copy(); Po = M.places(m.pel, Qo); dev = Qo[:, 0]; hd = M.yaw(M.mean(dev)); fix = Z(-hd); Qo = qmul(np.broadcast_to(fix, (T, 25, 4)), Qo); Po = rot(np.broadcast_to(fix, (T, 25, 4)), Po-m.pel[:, None]); I = np.array([1., 0, 0, 0]); av = M.mean(Qo[:, 0]); pd = M.power(qmul(Qo[:, 0], qinv(av)), damp*.5)
    m.Q = Qo.copy(); m.Q[:, 0] = qmul(pd, X(rad(tilt))); base = [tilt*.72+lean*.2, tilt*.45+lean*.4, tilt*.2+lean*.6, lean*.85-2, lean-7]
    for i, n in enumerate(SPINE): k = N[n]; r = qmul(Qo[:, k], qinv(M.mean(Qo[:, k]))); m.Q[:, k] = qmul(M.power(r, damp + .1*i), X(rad(base[i])))
    m.pel = np.array([0, 0, seat+.098]) + (m.pel-m.pel.mean(0))*[.12, .1, 0]
    q5 = m.Q[:, N['spine_05']]; ch = qmul(q5, qinv(Qo[:, N['spine_05']])); hd_ = Qo[:, N['head']]; hm = M.mean(hd_); lev = slerp(hm, Z(M.yaw(hm)*.3), .8); gaze(m, qmul(M.power(qmul(hd_, qinv(hm)), headk), lev))
    for S, k in (('_l', 0), ('_r', 1)):
        for b in ('clavicle', 'upperarm', 'lowerarm', 'hand'): m.Q[:, N[b+S]] = qmul(ch, Qo[:, N[b+S]])
    P = M.places(m.pel, m.Q); s0 = Po[:, N['spine_05']]
    for S, k, sg in (('_l', 0, -1), ('_r', 1, 1)):
        hz = Po[:, N['hand'+S]]-s0; up_ = hz[:, 2]; g = P[:, N['hand'+S]].copy(); floor = seat+.215; g[:, 2] = np.maximum(g[:, 2], floor); g[:, 1] = np.maximum(g[:, 1], .16)
        w = 1-M.ease((up_+.40)/.16) if gest else np.ones(T); w = smooth(w, 3, m.loop); lx, ly = lap[k]; L = np.array([lx, ly, seat+.185]) + wander(T, 11+k+seedw, [.004, .006, .0015], 2.5)
        G = L*w[:, None] + g*(1-w)[:, None]; arm(m, S, G, norm(np.array([sg*.75, -.55, -.35])), w=1., shrug=.05); hq = hand_turn(S, norm(np.array([-sg*.42, .88, -.10])), np.array([-sg*.1, .05, -1.])); m.Q[:, N['hand'+S]] = slerp(m.Q[:, N['hand'+S]], np.broadcast_to(hq, (T, 4)), w)
    a_ = {}; m.ank = {}; m.fq = {}; m.tq = {}
    for S, k, sg in (('_l', 0, -1), ('_r', 1, 1)):
        fx, fy = feet[k]; m.ank[S] = np.tile([fx, fy, REST[N['foot'+S], 2]], (T, 1)); q = Z(-sg*rad(toes-6)); m.fq[S] = np.tile(q, (T, 1)); m.tq[S] = m.fq[S].copy(); q = Z(-sg*rad(spread[k])); m.Q[:, N['thigh'+S]] = qmul(q, X(rad(80))); m.Q[:, N['calf'+S]] = q
    m.con = np.ones((T, 4), bool); m.extra = dict(seat=round(seat, 3)); return m
def relaxed(m):
    """arms that hang: turns of the four arm bones against the chest"""
    r = {}
    for S, k in (('_l', -1), ('_r', 1)):
        u = qmul(Y(k*rad(19)), X(rad(-1))); e = qmul(u, M.axang(M.AX['arm'+S][1], rad(9))); r['clavicle'+S] = np.array([1., 0, 0, 0]); r['upperarm'+S] = u; r['lowerarm'+S] = e; r['hand'+S] = qmul(e, M.axang(M.AX['arm'+S][2], -k*rad(12)))
    return r
def calm(m, k, own=.6):
    """gestures smaller (k 1 as recorded, 0 arms hang); own: how much of the way this person lets the arms hang stays"""
    q5 = m.Q[:, N['spine_05']]; ref = relaxed(m); P = M.places(m.pel, m.Q); low = np.maximum(P[:, N['hand_l'], 2]-P[:, 0, 2], P[:, N['hand_r'], 2]-P[:, 0, 2]); sel = low < np.percentile(low, 25)
    for b, r in ref.items():
        rel = qmul(qinv(q5), m.Q[:, N[b]]); h = slerp(r, M.mean(rel[sel]), own); m.Q[:, N[b]] = qmul(q5, slerp(np.broadcast_to(h, rel.shape), rel, k))
    return m
def clear(m, a=(.215, .175), h=(.222, .165)):
    """hands and forearms stay out of the trunk, the hips and their clothes"""
    T = m.T
    for S, k in (('_l', -1), ('_r', 1)):
        for _ in range(2):
            P = M.places(m.pel, m.Q); w = P[:, N['hand'+S]]; mv = np.zeros((T, 3)); tip = w + rot(m.Q[:, N['hand'+S]], M.AX['arm'+S][2]*.09); mid = (w+P[:, N['lowerarm'+S]])/2
            for b, (ax, ay), lo, hi, cy in (('spine_04', a, -.16, .28, .012), ('pelvis', h, -.24, .12, -.02)):
                for p, f in ((w, 1.), (tip, 1.), (mid, 1.6)):
                    L = rot(qinv(m.Q[:, N[b]]), p-P[:, N[b]]) + [0, REST[N[b], 1]-cy, 0]; s = np.hypot(L[:, 0]/ax, L[:, 1]/ay); g = (L[:, 2] > lo) & (L[:, 2] < hi) & (s < 1); d = np.zeros((T, 3)); x = np.where(np.abs(L[:, 0]) < .02, k*.02, L[:, 0]); d[:, 0] = x*(1/np.maximum(s, .3)-1); d[:, 1] = L[:, 1]*(1/np.maximum(s, .3)-1); d = rot(m.Q[:, N[b]], d*g[:, None]*f); big = np.linalg.norm(d, axis=1) > np.linalg.norm(mv, axis=1); mv[big] = d[big]
            if np.linalg.norm(mv, axis=1).max() < .002: break
            from scipy.ndimage import maximum_filter1d as mx
            md = 'wrap' if m.loop else 'nearest'; n = np.linalg.norm(mv, axis=1); e = smooth(mx(n, 7, mode=md), 2.5, m.loop); dr = smooth(mv, 3, m.loop); mv = norm(dr)*e[:, None]*(n.max() > 0); o = P[:, N['lowerarm'+S]] - (P[:, N['upperarm'+S]]+w)/2; arm(m, S, w+mv, norm(o)+np.array([k*.25, 0, 0]), shrug=0)
    return m
def stretch(m, T):
    """the same movement in another number of pictures"""
    n = m.T; t = np.arange(T)*n/T if m.loop else np.linspace(0, n-1, T); i = np.floor(t).astype(int); u = t-i; j = (i+1) % n if m.loop else np.minimum(i+1, n-1); fp = lambda x: x[i]*(1-u)[:, None]+x[j]*u[:, None]; fq = lambda x: slerp(x[i], x[j], np.broadcast_to(u.reshape((-1,)+(1,)*(x.ndim-2)), x[i].shape[:-1]))
    return V.Move(fp(m.pel), fq(m.Q), {S: fp(m.ank[S]) for S in m.ank}, {S: fq(m.fq[S]) for S in m.fq}, {S: fq(m.tq[S]) for S in m.tq}, m.loop, m.way, m.turn, None if m.con is None else m.con[i])
def lean(m, deg, back=None):
    """the trunk leans ahead (degrees, number or course) from hips and back; the hips go back so that the person does not fall; eyes stay level by two thirds"""
    d = np.broadcast_to(np.asarray(deg, float), (m.T,)); h = m.Q[:, N['head']].copy(); q = lambda k: X(-rad(d*k))
    bend(m, ['pelvis'], q(.5)); bend(m, ['spine_01'], q(.15)); bend(m, ['spine_03'], q(.2)); bend(m, ['spine_04'], q(.15)); gaze(m, qmul(X(-rad(d*.33)), h)); b = d*.0042 if back is None else np.broadcast_to(back, (m.T,)); m.pel = m.pel - np.stack([0*b, b, b*b*.8], -1); return m
def nod(m, deg):
    """head down (degrees, number or course)"""
    d = np.broadcast_to(np.asarray(deg, float), (m.T,)); return gaze(m, qmul(m.Q[:, N['head']], X(-rad(d))))
def footing(m, l, r, ql=0., qr=0., tl=0., tr=0.):
    """feet to places: ankle (x, y) of the left and right foot, turned out by ql, qr degrees, heels lifted by tl, tr degrees (they stand on the ball then)"""
    m.con = np.ones((m.T, 4), bool); m.ank, m.fq, m.tq = {}, {}, {}
    for S, p, q, t, k in (('_l', l, ql, tl, -1), ('_r', r, qr, tr, 1)):
        z = Z(-k*rad(q-6)); f = qmul(z, X(-rad(t))); a = np.array([p[0], p[1], REST[N['foot'+S], 2]])
        if t > 0: J = a + rot(z, V.BALL[S]-V.ANK[S]); a = J - rot(f, V.BALL[S]-V.ANK[S]); m.con[:, 0 if k < 0 else 2] = False
        m.ank[S] = np.tile(a, (m.T, 1)); m.fq[S] = np.tile(f, (m.T, 1)); m.tq[S] = np.tile(z, (m.T, 1))
    return m
def places_of(m, bone): return M.places(m.pel, m.Q)[:, N[bone]].copy()
TRUNK = ['pelvis'] + SPINE + ['neck_01', 'neck_02', 'head']
def upright(m, keep=.35, head=None, stand=False):
    """what a recorded person did all the time (bent back, head down, leaning to a side: also the marks on the suit were never quite right) stays only by this share; the movement itself stays whole"""
    y = M.yaw(M.mean(m.Q[:, 0])); f = Z(-y); q5 = m.Q[:, N['spine_05']].copy(); head = keep if head is None else head
    for n in TRUNK:
        q = m.Q[:, N[n]]; mu = M.mean(qmul(f, q)); mz = Z(M.yaw(mu)); tilt = qmul(qinv(mz), mu); k = head if n in ('head', 'neck_02') else keep; m.Q[:, N[n]] = qmul(q, qmul(qinv(tilt), M.power(tilt, k)))
    ch = qmul(m.Q[:, N['spine_05']], qinv(q5))
    for S in ('_l', '_r'):
        for b in ('clavicle', 'upperarm', 'lowerarm', 'hand'): m.Q[:, N[b+S]] = qmul(ch, m.Q[:, N[b+S]])
    if stand:
        c = (m.ank['_l']+m.ank['_r']).mean(0)/2; r = (REST[N['foot_l']]+REST[N['foot_r']])/2; d = (m.pel.mean(0)-c)-(REST[0]-r); d[2] = 0; m.pel = m.pel-d*(1-max(keep, .45))
    return m
def hang(m, want=(9., 14.), ahead=(2., 9.), inward=(4., 22.), most=35.):
    """Arms that hang. The marks on arms tell badly how the upper arm is turned round itself and how the hand sits on the forearm: when the arm hangs, elbows bend ahead and a little
    inward (inward: least and most degrees), hands go on in the line of the forearm, arms stand want degrees off the body and ahead degrees before it on average. Raised arms stay as recorded."""
    q5 = m.Q[:, N['spine_05']]; med = lambda x, s: float(np.median(x[s])); fit = lambda v, r: np.clip(np.clip(v, *r)-v, -most, most)
    def turn(S, names, t):
        for b in names: m.Q[:, N[b+S]] = qmul(t, m.Q[:, N[b+S]])
    for S, k in (('_l', -1), ('_r', 1)):
        U, L, Hh = (N[b+S] for b in ('upperarm', 'lowerarm', 'hand')); ax = M.AX['arm'+S]; loc = lambda v: rot(qinv(q5), v); d = loc(rot(m.Q[:, U], ax[0])); low = d[:, 2] < -.6
        if low.sum() < 5: continue
        w = smooth(M.ease((-d[:, 2]-.35)/.45), 2, m.loop)
        # which way the elbow bends, seen along the upper arm: 0 straight ahead, positive inward
        f = loc(rot(m.Q[:, L], ax[2])); e = f-d*(f*d).sum(1, keepdims=True); bent = np.linalg.norm(e, axis=1); fw = np.array([0, 1., 0])-d*d[:, 1:2]; fw = norm(fw); iw = np.cross(fw, d)*1.; iw = np.where((iw[:, :1]*-k) > 0, iw, -iw); phi = np.degrees(np.arctan2((e*iw).sum(1), (e*fw).sum(1))); ok = low & (bent > .15) & (np.abs(phi) < 100) & (np.linalg.norm(f-d, axis=1) < 1.0)
        if ok.sum() > 5:
            c = np.clip(np.clip(med(phi, ok), *inward)-med(phi, ok), -70, 70); sg = np.sign((np.cross(d, fw)*iw).sum(1)); ax_ = rot(m.Q[:, U], ax[0]); turn(S, ('upperarm', 'lowerarm', 'hand'), M.axang(ax_, rad(c)*sg*w*np.clip(1.6-bent, 0, 1)))
        # hand on the forearm
        rel = qmul(qinv(m.Q[:, L]), m.Q[:, Hh]); mu = M.mean(rel[low]); fv = rot(mu, ax[2]); sw = M.between(ax[2], fv); tw = qmul(qinv(sw), mu); ta = 2*np.arctan2(tw[1:]@ax[2], tw[0]); ta = np.degrees(np.remainder(ta+np.pi, 2*np.pi)-np.pi); aim = -k*np.clip(-k*ta, -5., 38.); goal = M.axang(ax[2], rad(aim)); goal = qmul(M.power(sw, .2), goal); m.Q[:, Hh] = qmul(m.Q[:, L], slerp(rel, qmul(rel, qmul(qinv(mu), goal)), .35+.65*w))
        # away from the body, before it
        P = M.places(m.pel, m.Q); v = loc(P[:, Hh]-P[:, U]); a = np.degrees(np.arctan2(k*v[:, 0], -v[:, 2])); g = np.degrees(np.arctan2(v[:, 1], -v[:, 2])); lo = low & (v[:, 2] < -.3)
        if lo.sum() < 5: continue
        ca = fit(med(a, lo), want); cg = fit(med(g, lo), ahead) if ahead else 0.; w = smooth(M.ease((-v[:, 2]-.12)/.25), 2, m.loop); t = qmul(q5, qmul(qmul(Y(-k*rad(ca*w)), X(rad(cg*w))), qinv(q5))); turn(S, ('upperarm', 'lowerarm', 'hand'), t)
    return m
def both_sides(m):
    """after a look to one side the same look to the other: the trunk mirrored about its middle, the legs go on as before"""
    T = m.T; mm = np.array([1., 1, -1, -1]); q5 = m.Q[:, N['spine_05']]; Q2 = m.Q.copy()
    for n in TRUNK[1:]: mu = M.mean(m.Q[:, N[n]]); dv = qmul(m.Q[:, N[n]], qinv(mu)); dv = qmul(dv, qinv(dv[0])); Q2[:, N[n]] = qmul(dv*mm, np.broadcast_to(m.Q[0, N[n]], (T, 4)))
    ch = qmul(Q2[:, N['spine_05']], qinv(q5))
    for S in ('_l', '_r'):
        for b in ('clavicle', 'upperarm', 'lowerarm', 'hand'): Q2[:, N[b+S]] = qmul(ch, m.Q[:, N[b+S]])
    c = lambda x: np.concatenate([x, x]); return V.Move(c(m.pel), np.concatenate([m.Q, Q2]), {S: c(m.ank[S]) for S in m.ank}, {S: c(m.fq[S]) for S in m.fq}, {S: c(m.tq[S]) for S in m.tq}, True, con=c(m.con))
def pedal(m, S, x, y, deg, out=8., z=0.):
    """the heel stands at (x, y) on the floor, the foot points up by deg"""
    k = -1 if S == '_l' else 1; q = qmul(Z(-k*rad(out-6)), X(rad(deg))); h = np.array([x, y, z]); m.ank[S] = np.tile(h-rot(q, M.HEEL[S]-V.ANK[S]), (m.T, 1)); m.fq[S] = np.tile(q, (m.T, 1)); m.tq[S] = m.fq[S].copy(); m.con[:, 1 if k < 0 else 3] = False; return m
def tall(m, share=.998, most=.05):
    """a standing person stands tall: the pelvis comes up (or down) until the straighter leg is nearly straight most of the time"""
    d = []
    for S in ('_l', '_r'): h = m.pel+rot(m.Q[:, 0], REST[N['thigh'+S]]-REST[0]); v = h-m.ank[S]; L = sum(V.LEG[S])*share; d.append(np.sqrt(np.maximum(L*L-v[:, 0]**2-v[:, 1]**2, .01))-v[:, 2])
    dz = np.clip(np.percentile(np.minimum(*d), 20), -most, most); m.pel = m.pel+[0, 0, dz]; return m
