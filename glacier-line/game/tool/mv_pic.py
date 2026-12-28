#!/usr/bin/env python3
"""A simple figure for looking at movements: thick limbs in soft light, left blue, right orange, a nose, thumbs. sheet() lays many clips under each other."""
import numpy as np, cv2, mv_lib as M
N = M.N
LIMB = [('pelvis', 'spine_02', .125), ('spine_02', 'spine_04', .125), ('spine_04', 'neck_01', .12), ('neck_01', 'head', .05), ('clavicle_l', 'upperarm_l', .05), ('clavicle_r', 'upperarm_r', .05)]
for S in ('_l', '_r'): LIMB += [('thigh'+S, 'calf'+S, .07), ('calf'+S, 'foot'+S, .05), ('foot'+S, 'ball'+S, .04), ('upperarm'+S, 'lowerarm'+S, .045), ('lowerarm'+S, 'hand'+S, .036)]
COL = dict(l=(200, 130, 60), r=(50, 120, 225), m=(120, 125, 120))
def figure(P, Q, view=0., px=150, hgt=1.95, cx=0., low=-.08, wide=None, tilt=.12):
    """one picture (px high) of a person seen from the front (view 0), its right side (90) ... ; P [25,3], Q [25,4]"""
    w = wide or int(px*.72); ss = 3; im = np.full((px*ss, w*ss, 3), 238, np.uint8); a = M.rad(view); k = px*ss/(hgt-low)
    r = np.array([-np.cos(a), np.sin(a), 0]); f = np.array([-np.sin(a), -np.cos(a), 0])     # to the right of the picture, into the picture
    def pr(p): p = np.asarray(p, float); d = p @ f; return np.array([w*ss/2 + (p @ r - cx)*k, px*ss - (p[2]-low + tilt*d)*k]), d
    def pt(v): return tuple(int(x) for x in np.clip(v, -9999, 9999))
    g0 = pr([0, 0, 0])[0]
    for q in range(-6, 7):
        for A, B in (([q*.25, -1.5, 0], [q*.25, 1.5, 0]), ([-1.5, q*.25, 0], [1.5, q*.25, 0])): cv2.line(im, pt(pr(A)[0]), pt(pr(B)[0]), (222, 222, 222), 1)
    jobs = []
    def limb(A, B, rad_, c):
        a_, da = pr(A); b_, db = pr(B); jobs.append(((da+db)/2, a_, b_, max(1, int(rad_*k)), c))
    for n, m, t in LIMB: limb(P[N[n]], P[N[m]], t, COL[n[-1]] if n[-2:] in ('_l', '_r') else COL['m'])
    limb(P[N['thigh_l']], P[N['thigh_r']], .1, COL['m']); hd = P[N['head']]; hq = Q[N['head']]; limb(hd + M.rot(hq, [0, .02, .07]), hd + M.rot(hq, [0, .035, .13]), .085, (150, 175, 205)); limb(hd + M.rot(hq, [0, .1, .06]), hd + M.rot(hq, [0, .145, .055]), .018, (60, 60, 200))
    for S, s in (('_l', -1), ('_r', 1)):
        p = P[N['hand'+S]]; q = Q[N['hand'+S]]; d, h, f_ = M.AX['arm'+S]; th = np.array([0, 1., 0]) - f_*f_[1]; limb(p, p + M.rot(q, f_*.09), .036, (150, 175, 205)); limb(p + M.rot(q, f_*.09), p + M.rot(q, f_*.165), .024, (150, 175, 205)); limb(p + M.rot(q, f_*.02+th*.03), p + M.rot(q, f_*.07+th*.075), .014, (40, 40, 160))
        b = P[N['ball'+S]]; q = Q[N['ball'+S]]; o = M.rot(M.Z(-s*M.rad(6)), [0, .06, 0]); limb(b, b + M.rot(q, o), .032, COL[S[1]]); f0 = P[N['foot'+S]]; limb(f0, f0 + M.rot(Q[N['foot'+S]], [0, -.035, -.045]), .035, COL[S[1]])
    for d, a_, b_, t, c in sorted(jobs, key=lambda j: -j[0]):
        for e, sh in ((0, .62), (.28, .88), (.55, 1.12)): cc = tuple(int(min(255, x*sh)) for x in c); o = np.array([-t*e*.5, -t*e*.5]); cv2.line(im, pt(a_+o), pt(b_+o), cc, max(1, int(2*t*(1-e))), cv2.LINE_AA)
    return cv2.resize(im, (w, px), interpolation=cv2.INTER_AREA)
def sheet(rows, path, px=130, text=130):
    """rows: list of (name, list of pictures, list of small texts)"""
    n = max(len(r[1]) for r in rows); w = rows[0][1][0].shape[1]; im = np.full((len(rows)*(px+4), text+n*(w+2), 3), 255, np.uint8)
    for i, (name, pics, tx) in enumerate(rows):
        y = i*(px+4)
        for j, l in enumerate(name.split('|')): cv2.putText(im, l, (3, y+16+j*15), cv2.FONT_HERSHEY_SIMPLEX, .42, (0, 0, 0), 1, cv2.LINE_AA)
        for j, p in enumerate(pics):
            im[y:y+px, text+j*(w+2):text+j*(w+2)+w] = p
            if j < len(tx): cv2.putText(im, tx[j], (text+j*(w+2)+2, y+11), cv2.FONT_HERSHEY_SIMPLEX, .36, (90, 90, 90), 1, cv2.LINE_AA)
    cv2.imwrite(path, im)
