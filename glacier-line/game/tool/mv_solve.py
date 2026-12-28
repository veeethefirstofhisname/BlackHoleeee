#!/usr/bin/env python3
"""From a recorded piece to a clean movement: straight ahead, seam closed, feet that stand, legs and arms solved."""
import numpy as np, mv_lib as M
from mv_lib import N, REST, rad, rot, qmul, qinv, slerp, smooth, smoothq, yaw, Z, X, norm, axang, between
FPS = 30.
ANK = {S: REST[N['foot'+S]] for S in ('_l', '_r')}; BALL = {S: REST[N['ball'+S]] for S in ('_l', '_r')}
class Move:
    """pel [T,3] pelvis, Q [T,25,4], ank/fq {side: [T,3], [T,4]} feet that are wanted, con [T,4] contacts; way metres and turn radians per loop"""
    def __init__(s, pel, Q, ank, fq, tq, loop, way=0., turn=0., con=None, to=(0., 1., 0.)): s.to = to; s.pel, s.Q, s.ank, s.fq, s.tq, s.loop, s.way, s.turn, s.con = pel, Q, ank, fq, tq, loop, way, turn, con
    T = property(lambda s: len(s.pel))

def grab(rec, t0=0., t1=None, sigma=1.0, flip=False, rate=1.):
    """recording -> our bones in the world of the recording, our size, ground at 0, feet level when they stand"""
    P, Q = M.recording(rec, t0, t1, FPS/rate); O = M.fit(P, Q); k = M.size(rec); hip = (P[:, 1]+P[:, 6])/2*k
    pel = hip - rot(O[:, 0], (REST[N['thigh_l']]+REST[N['thigh_r']])/2 - REST[0]); ank = {}; fq = {}; tq = {}; lift = []
    for S, a, b in (('_l', 3, 4), ('_r', 8, 9)):
        A = P[:, a]*k; B = P[:, b]*k; v = np.maximum(np.linalg.norm(np.gradient(smooth(A, 1), axis=0), axis=1), np.linalg.norm(np.gradient(smooth(B, 1), axis=0), axis=1))*FPS
        ok = v <= max(np.percentile(v, 8), min(.12, np.percentile(v, 40))); lowb = np.percentile(B[ok, 2], 30); ok &= B[:, 2] < lowb+.04
        q = O[:, N['foot'+S]]; qn = qmul(Z(-yaw(q)), q); m = M.mean(qn[ok])
        for _ in range(3):      # flat is what most still pictures agree on
            d = M.angle(qmul(qn[ok], qinv(m))); m = M.mean(qn[ok][d <= max(np.median(d), .01)])
        q = qmul(q, qinv(m)); t = O[:, N['ball'+S]]; tn = M.mean(qmul(Z(-yaw(t)), t)[ok]); t = qmul(t, qinv(tn)); h = np.median(A[ok, 2]) - ANK[S][2]; ank[S] = A - [0, 0, h]; lift.append(h); fq[S] = q; tq[S] = t
    pel = pel - [0, 0, np.mean(lift)]
    if flip:
        pel, O = M.mirror(pel, O); mm = np.array([1., 1, -1, -1]); ank = {'_l': ank['_r']*[-1, 1, 1], '_r': ank['_l']*[-1, 1, 1]}; fq = {'_l': fq['_r']*mm, '_r': fq['_l']*mm}; tq = {'_l': tq['_r']*mm, '_r': tq['_l']*mm}
    O = np.stack([smoothq(O[:, i], sigma) for i in range(25)], 1); pel = smooth(pel, sigma); f = min(sigma, .8)
    return Move(pel, O, {S: smooth(ank[S], f) for S in ank}, {S: smoothq(fq[S], f) for S in fq}, {S: smoothq(tq[S], f) for S in tq}, False)

def cut(m, a, b):
    return Move(m.pel[a:b], m.Q[a:b], {S: m.ank[S][a:b] for S in m.ank}, {S: m.fq[S][a:b] for S in m.fq}, {S: m.tq[S][a:b] for S in m.tq}, m.loop, m.way, m.turn, None if m.con is None else m.con[a:b])
def turnall(m, h):
    """turn everything by the angles h[T] against the heading; the way is laid out again along the new direction"""
    h = np.broadcast_to(np.asarray(h, float), (m.T,)); q = Z(-h); v = np.gradient(m.pel, axis=0) if m.T > 1 else m.pel*0; d = np.diff(m.pel, axis=0); hm = (h[1:]+h[:-1])/2; p = np.concatenate([np.zeros((1, 3)), np.cumsum(rot(Z(-hm), d), 0)]) + rot(q[0], m.pel[0])
    ank = {S: rot(q, m.ank[S]-m.pel) + p for S in m.ank}
    for S in ank: ank[S][:, 2] = m.ank[S][:, 2]
    p[:, 2] = m.pel[:, 2]; return Move(p, qmul(q[:, None], m.Q), ank, {S: qmul(q, m.fq[S]) for S in m.fq}, {S: qmul(q, m.tq[S]) for S in m.tq}, m.loop, m.way, m.turn)

W_ = np.array([3, 1, 1, 1, 1, 2, .5, .5, 1.5, .5, 1.5, 1.2, .4, .5, 1.5, 1.2, .4, 2, 2, .7, .2, 2, 2, .7, .2])
def seam(m, lo, hi, blend=8, step=2, still=False):
    """where a loop closes best: first and last picture (lo..hi pictures long)"""
    T = m.T; best = (1e9, 0, 0); Q = m.Q; y = yaw(Q[:, 0]); Qn = qmul(Z(-y)[:, None], Q); w = np.gradient(Qn, axis=0)*5; f = np.concatenate([rot(Z(-y), m.ank[S]-m.pel) for S in m.ank], 1); e = []
    for a in range(0, T-lo-blend, step):
        b = np.arange(a+lo, min(a+hi, T-blend), step)
        if not len(b): break
        d = np.minimum(np.abs(Qn[b]-Qn[a]), np.abs(Qn[b]+Qn[a])); c = (np.linalg.norm(d, axis=-1)*W_).sum(1) + (np.linalg.norm(w[b]-w[a], axis=-1)*W_).sum(1)*.5 + 6*np.linalg.norm(f[b]-f[a], axis=1) + 6*abs(m.pel[b, 2]-m.pel[a, 2])
        if still: c = c + 25*sum(np.linalg.norm(m.ank[S][b]-m.ank[S][a], axis=1) for S in m.ank)
        i = int(np.argmin(c)); best = min(best, (float(c[i]), a, int(b[i])))
    return best
TO = dict(ahead=(0., 1., 0.), back=(0., 1., 0.), left=(-1., 0., 0.), right=(1., 0., 0.), up=(0., 0., 1.))
def close(m, a, b, blend=8, ahead=True, to='ahead'):
    """the pictures a..b become a loop: heading and drift taken out, the first pictures come out of the ones behind the end"""
    n = b-a; k = min(blend, m.T-b); s = cut(m, a, b+k); h0 = yaw(M.mean(s.Q[:n, 0])); dy = float(np.remainder(yaw(s.Q[n, 0]) - yaw(s.Q[0, 0]) + np.pi, 2*np.pi) - np.pi)
    y = np.unwrap(yaw(s.Q[:, 0])); dy = y[n]-y[0] if abs(y[n]-y[0]) > np.pi else dy; u = np.arange(s.T)/n; s = turnall(s, y[0] + dy*u if abs(dy) > .6 else h0 + dy*(u-.5)); D = s.pel[n]-s.pel[0]
    if abs(dy) > .6: s = turnall(s, yaw(M.mean(s.Q[:n, 0])))
    elif ahead:
        h = np.arctan2(-D[0], D[1]) - dict(ahead=0, back=np.pi, left=np.pi/2, right=-np.pi/2)[to]; s = turnall(s, h if np.hypot(*D[:2]) > .3 else 0.); D = s.pel[n]-s.pel[0]
    dr = D[None]*u[:, None]; s.pel = s.pel-dr
    for S in s.ank: s.ank[S] = s.ank[S]-dr*[1, 1, 0]
    w = 1-M.ease((np.arange(k)+.5)/k)                                        # 1: picture behind the end, 0: picture of the start
    mixp = lambda x: np.concatenate([x[:k]*(1-w)[:, None] + x[n:n+k]*w[:, None], x[k:n]]); mixq = lambda x: np.concatenate([slerp(x[:k], x[n:n+k], np.broadcast_to(w.reshape((-1,)+(1,)*(x.ndim-2)), x[:k].shape[:-1])), x[k:n]])
    c = np.array([s.pel[:n, 0].mean(), s.pel[:n, 1].mean(), 0]); off = np.array([REST[0, 0], REST[0, 1], 0])
    r = Move(mixp(s.pel)-c+off, mixq(s.Q), {S: mixp(s.ank[S])-c+off for S in s.ank}, {S: mixq(s.fq[S]) for S in s.fq}, {S: mixq(s.tq[S]) for S in s.tq}, True, float(D @ np.array(TO[to])) if abs(dy) < .6 else 0., dy if abs(dy) >= .6 else 0.); r.to = TO[to]; return r

def runs(c, loop):
    """pieces where c is true as (first, one behind the last); in a loop they may go over the end"""
    T = len(c)
    if c.all(): return [(0, T)]
    if not c.any(): return []
    k = int(np.argmin(c)) if loop else 0; d = np.r_[False, np.roll(c, -k) if loop else c, False].astype(int); d = np.diff(d); return [(int(a)+k, int(b)+k) for a, b in zip(np.where(d == 1)[0], np.where(d == -1)[0])]
def tidy(c, loop, gap=3, least=3):
    c = c.copy()
    for a, b in runs(~c, loop):
        if b-a <= gap and not c.all(): c[np.arange(a, b) % len(c)] = True
    for a, b in runs(c, loop):
        if b-a < least: c[np.arange(a, b) % len(c)] = False
    return c
def carried(m, S):
    """places of heel and ball as the recording has them, and how fast they go over the ground"""
    T = m.T; u = np.arange(T)/T; H = m.ank[S] + rot(m.fq[S], M.HEEL[S]-ANK[S]); B = m.ank[S] + rot(m.fq[S], BALL[S]-ANK[S]); out = []
    for p in (H, B):
        w = world(m, p, np.arange(T)); q = np.concatenate([world(m, p[-3:], np.arange(-3, 0)), w, world(m, p[:3], np.arange(T, T+3))]) if m.loop else np.concatenate([w[:1]]*3 + [w] + [w[-1:]]*3); out.append(np.linalg.norm(smooth(np.gradient(q, axis=0), .7)[3:-3], axis=1)*FPS)
    return H, B, out[0], out[1]
def world(m, p, t):
    u = np.asarray(t, float)/m.T; return rot(Z(m.turn*u), p) + (m.way*u)[..., None]*np.array(m.to)
def person(m, p, t):
    u = np.asarray(t, float)/m.T; return rot(Z(-m.turn*u), p - (m.way*u)[..., None]*np.array(m.to))
def contacts(m, vmax=.35, hmax=.035, always=False):
    c = np.zeros((m.T, 4), bool)
    for i, S in enumerate(('_l', '_r')):
        H, B, vh, vb = carried(m, S); c[:, 2*i] = tidy((vh < vmax) & (H[:, 2] < hmax), m.loop); c[:, 2*i+1] = tidy((vb < vmax) & (B[:, 2] < BALL[S][2]+hmax*.8), m.loop)
    if always: c[:] = True
    m.con = c; return m
def feet(m, ease=3, pivot=rad(14)):
    """feet that stand get one place and one direction; between two steps the difference is carried over softly"""
    T = m.T
    for i, S in enumerate(('_l', '_r')):
        ch, cb = m.con[:, 2*i], m.con[:, 2*i+1]; c = ch | cb; y0 = np.unwrap(yaw(m.fq[S])); tilt = qmul(Z(-y0), m.fq[S]); flat = (ch & cb).astype(float); w = np.zeros(T)
        for k in range(-ease, ease+1): s = np.roll(flat, k); s = s if m.loop else np.where((np.arange(T)-k < 0) | (np.arange(T)-k >= T), 0, s); w = np.maximum(w, s*M.ease(1-abs(k)/(ease+1)))
        if getattr(m, 'rolls', False):      # a step rolls over heel, sole and ball as recorded: only the few degrees round flat are taken out, so the sole lies on the ground and the heel leaves it softly
            pt = np.arcsin(np.clip(rot(tilt, np.array([0, 1., 0]))[:, 2], -1, 1)); side = qmul(X(-pt), tilt); near = (flat > 0) & (np.abs(pt) < rad(9)); pt = pt - (np.clip(np.median(pt[near]), -rad(5), rad(5)) if near.any() else 0)*np.exp(-(pt/rad(25))**2)
            dz = rad(3.6); pt = pt - dz*np.tanh(pt/dz); tilt = qmul(X(pt), slerp(side, np.array([1., 0, 0, 0]), w)); on = c.copy(); ch[:] = on & (pt > -rad(.8)); cb[:] = on & (pt < rad(.8)); heel = pt > 0
        else: tilt = slerp(tilt, np.array([1., 0, 0, 0]), w); heel = ~cb
        ankw = m.ank[S].copy(); dp = np.zeros((T, 3)); dy = np.zeros(T); known = np.zeros(T, bool)
        for a, b in runs(c, m.loop):
            tt = np.arange(a, b); ii = tt % T; yw = np.unwrap(y0[ii] + m.turn*tt/T); fl = (ch & cb)[ii]; sel = fl if fl.sum() > 2 else np.ones(len(ii), bool); ya = np.median(yw[sel]); yy = np.full(len(ii), ya)
            if np.ptp(yw[sel]) > pivot: yy = smooth(yw, 2); ch[ii] = False; cb[ii] = True; heel[ii] = False
            q = qmul(Z(yy), tilt[ii]); bw = world(m, ankw[ii], tt) + rot(q, BALL[S]-ANK[S]); cbi = cb[ii]; J = np.median(bw[sel & cbi] if (sel & cbi).any() else bw[sel], 0); J[2] = BALL[S][2]; hr = M.HEEL[S]-BALL[S]; Hh = J + rot(Z(ya), hr); pb = J - rot(q, BALL[S]-ANK[S]); ph = Hh - rot(q, M.HEEL[S]-ANK[S])
            p = np.where(heel[ii][:, None], ph, pb); p[:, 2] += np.maximum(0, -(p+rot(q, M.HEEL[S]-ANK[S]))[:, 2]); pp = person(m, p, tt); dp[ii] = pp - ankw[ii]; dy[ii] = yy - m.turn*tt/T - np.unwrap(y0[ii]); known[ii] = True
        if known.any() and not known.all():
            for a, b in runs(~known, m.loop):
                tt = np.arange(a, b); lft = (a-1) % T if (m.loop or a > 0) else None; rgt = b % T if (m.loop or b < T) else None; u = M.ease((tt-a+1)/(b-a+1))[:, None]
                L = dp[lft] if lft is not None else dp[rgt]; R = dp[rgt] if rgt is not None else dp[lft]; Ly = dy[lft] if lft is not None else dy[rgt]; Ry = dy[rgt] if rgt is not None else dy[lft]; dp[tt % T] = L*(1-u)+R*u; dy[tt % T] = (Ly*(1-u)+Ry*u)[:, 0]
        fq = qmul(Z(y0+dy), tilt)
        if np.linalg.norm(m.way)/T*FPS > 1.9: fq = slerp(fq, smoothq(fq, 1.8, m.loop), smooth((~c).astype(float), 1., m.loop)*(~c))       # marks on running shoes shake
        m.fq[S] = fq; p = ankw+dp; low = np.minimum((p + rot(m.fq[S], M.HEEL[S]-ANK[S]))[:, 2], (p + rot(m.fq[S], BALL[S]-ANK[S]))[:, 2]-BALL[S][2]); up = np.maximum(0, .004-low)*(~c)
        if (up > 0).any(): up = np.maximum(up, smooth(up, 1.5, m.loop)*1.6)*(~c); p[:, 2] += up
        m.ank[S] = p; t = m.tq[S]; rel = smoothq(qmul(qinv(m.fq[S]), t), 1.2, m.loop);      # toes lie on the ground while the ball stands, then they come back softly
        wb = cb.astype(float)
        late = 10 if np.linalg.norm(m.way)/T*FPS > 1.9 else 6
        for k in range(1, late): r_ = np.roll(cb, k).astype(float); r_ = r_ if m.loop else np.where(np.arange(T) < k, 0, r_); l_ = np.roll(cb, -min(k, 3)).astype(float); l_ = l_ if m.loop else np.where(np.arange(T) >= T-min(k, 3), 0, l_); wb = np.maximum(wb, np.maximum(r_*(1-M.ease(k/late)), l_*(1-M.ease(min(k, 3)/4))))
        up = lambda q: np.arcsin(np.clip(rot(q, np.array([0, 1., 0]))[:, 2], -1, 1)); fl = -up(m.fq[S]); th = np.clip(fl, -rad(12), rad(52))*wb + np.clip(up(rel)*.5, -rad(8), rad(12))*(1-wb)       # toes are a hinge: only up and down
        th = smooth(th, .9, m.loop); lie = cb & (np.abs(fl) < rad(6)); th = np.where(lie, fl, th); m.tq[S] = qmul(m.fq[S], X(th))
        m.con[:, 2*i], m.con[:, 2*i+1] = ch, cb
    return m
LEG = {S: (np.linalg.norm(REST[N['calf'+S]]-REST[N['thigh'+S]]), np.linalg.norm(REST[N['foot'+S]]-REST[N['calf'+S]])) for S in ('_l', '_r')}
def two(root, goal, qa, qb, ra, rb, hinge, keep=.9985, out=None):
    """two bones to a point. ra, rb: the bones at rest, hinge: rest direction round which the lower one bends; keeps the plane the recording had (or bends towards out)"""
    la, lb = np.linalg.norm(ra), np.linalg.norm(rb); d = goal-root; D = np.linalg.norm(d, axis=-1); D = np.clip(D, abs(la-lb)+.02, (la+lb)*keep); u = norm(d)
    if out is None: h = rot(qa, hinge)
    else: h = np.cross(np.broadcast_to(norm(np.asarray(out, float)), u.shape), u)
    h = norm(h - u*(h*u).sum(-1, keepdims=True)); ca = np.clip((la*la+D*D-lb*lb)/(2*la*D), -1, 1); w = np.cross(h, u)       # h, u, w: w is where the lower bone comes from
    A = u*ca[..., None] - w*np.sqrt(1-ca**2)[..., None]; B = norm(u*D[..., None] - A*la); rA = norm(ra); rB = norm(rb); hr = norm(hinge)
    f = lambda b, b0: qmul(M.frame(h, b), qinv(M.frame(hr, b0))); return f(A, rA), f(B, rB)
def legs(m, reach=.9985):
    """hips stay, feet stay: knees follow. Where a leg would be too short the pelvis sinks a little"""
    drop = np.zeros(m.T)
    for S in ('_l', '_r'):
        h = m.pel + rot(m.Q[:, 0], REST[N['thigh'+S]]-REST[0]); d = m.ank[S]-h; L = sum(LEG[S])*reach; hh = np.hypot(d[:, 0], d[:, 1]); drop = np.maximum(drop, -d[:, 2] - np.sqrt(np.maximum(L*L-hh*hh, .01)))
    if (drop > 0).any():
        from scipy.ndimage import maximum_filter1d as mx; md = 'wrap' if m.loop else 'nearest'; d = np.maximum(drop, 0); d = smooth(mx(d, 5, mode=md), 1.6, m.loop); m.pel = m.pel - np.stack([0*d, 0*d, d], -1)
    for S in ('_l', '_r'):
        h = m.pel + rot(m.Q[:, 0], REST[N['thigh'+S]]-REST[0]); i, j = N['thigh'+S], N['calf'+S]; m.Q[:, i], m.Q[:, j] = two(h, m.ank[S], m.Q[:, i], m.Q[:, j], REST[j]-REST[i], REST[N['foot'+S]]-REST[j], M.AX['leg'+S][1]); m.Q[:, N['foot'+S]] = m.fq[S]; m.Q[:, N['ball'+S]] = m.tq[S]
    return m
def wrists(m, most=rad(62)):
    """hands do not bend further against the arm than a wrist can"""
    for S in ('_l', '_r'):
        a, h = m.Q[:, N['lowerarm'+S]], m.Q[:, N['hand'+S]]; r = qmul(qinv(a), h); f = M.AX['arm'+S][2]; d = rot(r, f); sw = between(np.broadcast_to(f, d.shape), d); tw = qmul(qinv(sw), r); an = M.angle(sw); k = np.where(an > most*.8, (most*.8 + most*.2*np.tanh((an-most*.8)/(most*.2)))/np.maximum(an, 1e-6), 1.); m.Q[:, N['hand'+S]] = qmul(a, qmul(M.power(sw, k), tw))
    return m
def finish(m, reach=.9985):
    feet(m); legs(m, reach); wrists(m)
    for i in range(25): m.Q[:, i] = M.same(m.Q[:, i])
    m.pos = M.places(m.pel, m.Q); return m
def turn_into_phase(m):
    """a loop of steps begins where the left heel comes down"""
    c = m.con[:, 0] | m.con[:, 1]; r = runs(c, True)
    if not r or c.all(): return m
    return roll(m, max(r, key=lambda x: x[1]-x[0])[0] % m.T)
def roll(m, k):
    f = lambda x: np.concatenate([x[k:], x[:k]]); return Move(f(m.pel), f(m.Q), {S: f(m.ank[S]) for S in m.ank}, {S: f(m.fq[S]) for S in m.fq}, {S: f(m.tq[S]) for S in m.tq}, True, m.way, m.turn, f(m.con), m.to)
def numbers(m):
    """what the rules ask for: slide of standing feet (mm per loop), depth under the ground (mm), jump at the seam and between pictures (degrees), knees and elbows"""
    P, Q, T = m.pos, m.Q, m.T; r = {}; sl = 0.; low = 0.
    for i, S in enumerate(('_l', '_r')):
        f, b = P[:, N['foot'+S]], P[:, N['ball'+S]]; H = f + rot(Q[:, N['foot'+S]], M.HEEL[S]-ANK[S]); low = min(low, H[:, 2].min(), (b[:, 2]-BALL[S][2]).min())
        for c, p in ((m.con[:, 2*i], H), (m.con[:, 2*i+1], b)):
            for a, e in runs(c, m.loop):
                w = world(m, p[np.arange(a, e) % T], np.arange(a, e)); sl = max(sl, float(np.linalg.norm(np.ptp(w, axis=0)))) if e-a > 1 else sl
    j = np.degrees(M.angle(qmul(np.roll(Q, -1, 0), qinv(Q)))); r['slide'] = round(sl*1000, 1); r['deep'] = round(-low*1000, 1); jm = np.median(np.sort(j[:-1], 0)[-max(2, T//20):], 0)
    r['seam'] = round(float(j[-1].max()), 1) if m.loop else 0; r['most'] = round(float(j[:-1].max()), 1); r['at'] = M.BONES[int(j[:-1].max(0).argmax())]; r['pelvis_jump'] = round(float(np.linalg.norm(m.pel[0]-m.pel[-1]))*1000, 1) if m.loop else 0; g = lambda a, b, ra, rb: np.degrees(np.arccos(np.clip((norm(rot(Q[:, N[a]], ra))*norm(rot(Q[:, N[b]], rb))).sum(1), -1, 1)))
    kn = np.concatenate([g('thigh'+S, 'calf'+S, M.AX['leg'+S][0], M.AX['leg'+S][2]) for S in ('_l', '_r')]); el = np.concatenate([g('upperarm'+S, 'lowerarm'+S, M.AX['arm'+S][0], M.AX['arm'+S][2]) for S in ('_l', '_r')]); r['knee'] = [int(kn.min()), int(kn.max())]; r['elbow'] = [int(el.min()), int(el.max())]; return r
