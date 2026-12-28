"""Looks at what core/gl_body.h makes of a person: rows of small pictures of a figure of capsules (left side blue, right side red), or the face from close by. No Blender.
  python bodyview.py OUT.png SCENE [SCENE ...] [--from 1] [--to 3] [--n 12] [--view side|front|half|top] [--face] [--seed 1] [--tall 1.75] [--px 230] [--video OUT.mp4]
scenes: every name in scene() of core/test/test_body.cpp (walk1.4, walk4.5, start, turn, circle, back, side, look, ask, listen, behind, sit, car, lever, crouch, sneak, swim, tread, jump, stairs, slope, stand)
and every movement of data/moves.bin that one can do standing (read, wave, point_r, ...)."""
import argparse, os, subprocess, sys, tempfile
import cv2, numpy as np
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); CORE = H + '/core'
SIDE = ['eye', 'lid_up', 'lid_low', 'brow_in', 'brow_out', 'cheek', 'lip_corner', 'clavicle', 'shoulder_half', 'upperarm', 'upperarm_twist_01', 'elbow_half', 'lowerarm', 'lowerarm_twist_01', 'lowerarm_twist_02', 'hand', 'thumb_01', 'thumb_02', 'thumb_03'] + [f + e for f in ('index', 'middle', 'ring', 'pinky') for e in ('_metacarpal', '_01', '_02', '_03')] + ['thigh', 'hip_half', 'thigh_twist_01', 'knee_half', 'calf', 'calf_twist_01', 'foot', 'ball']
NAMES = ['root', 'pelvis', 'spine_01', 'spine_02', 'spine_03', 'spine_04', 'spine_05', 'neck_01', 'neck_02', 'head', 'jaw', 'tongue', 'lip_up', 'lip_low'] + [n + '_l' for n in SIDE] + [n + '_r' for n in SIDE]; IX = {n: i for i, n in enumerate(NAMES)}

def build(tmp):
    """the test program can write a scene"""
    exe = tmp + '/test_body'; subprocess.run(['g++', '-std=c++17', '-O2', '-I' + CORE, '-I' + CORE + '/test', '-o', exe, CORE + '/test/test_body.cpp', '-pthread'], check=True); return exe
def read(exe, scene, seconds, seed, tall):
    """rest places, and for every picture (60 a second) place and yaw of the person, places and turns of the bones in the world"""
    f = exe + '.bin'; subprocess.run([exe, 'dump', scene, f, str(seconds), str(seed), str(tall)], check=True, env={**os.environ, 'GL_DATA': os.environ.get('GL_DATA', H + '/data/')}); a = np.fromfile(f, '<f4').astype(float); n, nb = int(a[0]), int(a[1]); assert nb == len(NAMES)
    rest = a[2:2 + 4 * nb].reshape(nb, 4); d = a[2 + 4 * nb:].reshape(n, 5 + 7 * nb); P, Q = d[:, 5:].reshape(n, nb, 7)[..., :3], d[:, 5:].reshape(n, nb, 7)[..., 3:]; yaw = d[:, 3]; s, c = np.sin(yaw), np.cos(yaw); Z = np.zeros((n, 3, 3)); Z[:, 0, 0] = c; Z[:, 0, 1] = s; Z[:, 1, 0] = -s; Z[:, 1, 1] = c; Z[:, 2, 2] = 1
    w, x, y, z = np.moveaxis(Q, -1, 0); R = np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1).reshape(n, nb, 3, 3)
    return dict(rest=rest[:, 1:], at=d[:, :3], yaw=yaw, blink=d[:, 4], P=np.einsum('nij,nbj->nbi', Z, P) + d[:, None, :3], R=np.einsum('nij,nbjk->nbik', Z, R))
def solids(D, i, k):
    """spheres (place, radius, colour) that fill the figure"""
    P, R, rest = D['P'][i], D['R'][i], D['rest']; out = []; g, b, r = (185, 188, 190), (205, 150, 90), (90, 110, 215)
    def rod(a, c, r0, r1, col, n=9):
        for u in np.linspace(0, 1, n): out.append((a + (c - a) * u, (r0 + (r1 - r0) * u) * k, col))
    def off(n, v): j = IX[n]; return P[j] + R[j] @ (np.array(v) * k)
    for a, c, r0, r1 in (('pelvis', 'spine_01', .115, .11), ('spine_01', 'spine_03', .11, .115), ('spine_03', 'spine_05', .115, .115), ('neck_01', 'head', .055, .055)): rod(P[IX[a]], P[IX[c]], r0, r1, g)
    for x in (-.07, .07): rod(off('spine_04', (x, 0, 0)), off('spine_05', (x * 1.3, 0, .05)), .09, .075, g, 5); rod(off('pelvis', (x, -.01, 0)), off('pelvis', (x, -.02, .05)), .10, .10, g, 3)
    rod(off('head', (0, .015, .07)), off('head', (0, -.005, .10)), .085, .092, (165, 190, 215), 4); rod(off('jaw', (0, .03, -.035)), off('jaw', (0, .06, -.06)), .042, .03, (165, 190, 215), 4); out.append((off('head', (0, .112, .02)), .014 * k, (130, 160, 200)))
    for s, col in (('_l', b), ('_r', r)):
        q = lambda n: P[IX[n + s]]; dark = tuple(int(v * .75) for v in col); skin = tuple(int(v * .5 + 95) for v in col)
        rod(q('clavicle'), q('upperarm'), .05, .055, col); rod(q('upperarm'), q('lowerarm'), .05, .04, col); rod(q('lowerarm'), q('hand'), .04, .028, col); rod(q('hand'), q('middle_01'), .028, .024, skin, 5)
        for f in ('index', 'middle', 'ring', 'pinky', 'thumb'):
            c = [q(f + e) for e in ('_01', '_02', '_03')]; j = IX[f + '_03' + s]; j2 = IX[f + '_02' + s]; tip = c[2] + R[j] @ (rest[j] - rest[j2]) * .8; rod(q('hand'), c[0], .014, .011, skin, 6)
            for u, v in ((c[0], c[1]), (c[1], c[2]), (c[2], tip)): rod(u, v, .010, .008, skin, 6)
        rod(q('thigh'), q('calf'), .078, .055, col, 14); rod(q('calf'), q('foot'), .055, .038, col, 14); j = IX['foot' + s]; heel = P[j] + R[j] @ (np.array([0, -.035, -.052]) * k); ball = q('ball') + R[IX['ball' + s]] @ (np.array([0, 0, .008]) * k); toe = ball + R[IX['ball' + s]] @ (np.array([0, .065, 0]) * k)
        rod(q('foot'), heel, .036, .030, dark, 4); rod(heel, ball, .030, .032, dark); rod(q('foot'), ball, .034, .032, dark, 6); rod(ball, toe, .030, .022, dark, 5)
    return out
def look(view, yaw):
    a = {'side': 90, 'front': 180, 'half': 145, 'back': 0, 'top': 0}[view]; h = np.radians(a) + yaw; f = np.array([np.sin(h), np.cos(h), 0.]); r = np.array([np.cos(h), -np.sin(h), 0.]); u = np.array([0, 0, 1.])       # the camera looks along f
    if view == 'top': f, r, u = np.array([0, 0, -1.]), np.array([np.cos(yaw), -np.sin(yaw), 0]), np.array([np.sin(yaw), np.cos(yaw), 0])
    return r, u, f
def body(D, i, view, px, yaw):
    """one picture; lines on the ground stay with the world"""
    W, S = px, px / 1.05 * .52; Ht = int(px * 1.12); im = np.full((Ht, W, 3), 246, np.uint8); r, u, f = look(view, yaw); o = D['at'][i]; ground = Ht - int(.10 * S * 1.6)
    def to(p): d = p - o; return W / 2 + (d @ r) * S, (ground if view != 'top' else Ht / 2) - (d @ u) * S
    if view != 'top':
        cv2.line(im, (0, ground), (W, ground), (170, 170, 170), 1)
        for m in range(-3, 4):
            t = np.round(o @ r / .5) * .5 + m * .5 - o @ r; x = int(W / 2 + t * S); cv2.line(im, (x, ground), (x, ground + 6), (90, 90, 90), 1)
    for p, rad, col in sorted(solids(D, i, D['rest'][IX['head'], 2] / 1.59), key=lambda q: -(q[0] @ f)):
        x, y = to(p); s = 16; R_ = rad * S; c = (int(x * s), int(y * s)); cv2.circle(im, c, int(R_ * s), tuple(int(v * .70) for v in col), -1, cv2.LINE_AA, 4); cv2.circle(im, (int((x - .18 * R_) * s), int((y - .22 * R_) * s)), int(.74 * R_ * s), col, -1, cv2.LINE_AA, 4)
    return im
def head(D, i, px, yaw):
    """the face from the front: skull, brows, eyes behind their lids, mouth"""
    P, R, rest = D['P'][i], D['R'][i], D['rest']; k = rest[IX['head'], 2] / 1.59; r, u, f = look('front', yaw); o = P[IX['head']] + np.array([0, 0, .035 * k]); S = px / .25; im = np.full((px, px, 3), 246, np.uint8); s = 16
    to = lambda p: (int((px / 2 + ((p - o) @ r) * S) * s), int((px / 2 - ((p - o) @ u) * S) * s)); at = lambda n, v: P[IX[n]] + R[IX[n]] @ (np.array(v) * k)
    def shape(pts, col, line=None):
        q = np.array([to(p) for p in pts], np.int32); cv2.fillPoly(im, [q], col, cv2.LINE_AA, 4)
        if line: cv2.polylines(im, [q], True, line, 1, cv2.LINE_AA, 4)
    a = np.linspace(0, 2 * np.pi, 40); skull = [at('head', (.072 * np.sin(t), .02, .055 + .10 * np.cos(t))) for t in a]; jaw = [at('jaw', (.060 * np.sin(t), .04, -.040 + .055 * np.cos(t))) for t in a]; shape(jaw, (170, 195, 225)); shape(skull, (175, 200, 228)); shape([at('head', (.045 * np.sin(t), .06, -.01 + .05 * np.cos(t))) for t in a], (172, 197, 226))
    for q in ('_l', '_r'):
        c = P[IX['eye' + q]]; hd = R[IX['head']]; w = np.linspace(-1.15, 1.15, 13); lid = lambda n, h: [c + R[IX[n + q]] @ (np.array([np.sin(t), np.cos(t) * np.cos(h * np.cos(t * 1.36)), np.cos(t) * np.sin(h * np.cos(t * 1.36))]) * .0125 * k) for t in w]; up, lo = lid('lid_up', .36), lid('lid_low', -.30); gap = np.mean([(a_ - b_) @ hd[:, 2] for a_, b_ in zip(up[4:9], lo[4:9])])
        if gap > .0006 * k:
            mask = np.zeros((px, px), np.uint8); cv2.fillPoly(mask, [np.array([to(p) for p in up + lo[::-1]], np.int32)], 255, cv2.LINE_AA, 4); e = im.copy(); e[:] = (238, 240, 242); g = c + R[IX['eye' + q]] @ np.array([0, .0115 * k, 0]); cv2.circle(e, to(g), int(.0062 * k * S * s), (120, 95, 60), -1, cv2.LINE_AA, 4); cv2.circle(e, to(g), int(.0026 * k * S * s), (20, 20, 20), -1, cv2.LINE_AA, 4); m = mask[..., None] / 255.; im[:] = (im * (1 - m) + e * m).astype(np.uint8)
        cv2.polylines(im, [np.array([to(p) for p in up], np.int32)], False, (50, 60, 80), 2, cv2.LINE_AA, 4); cv2.polylines(im, [np.array([to(p) for p in lo], np.int32)], False, (110, 130, 160), 1, cv2.LINE_AA, 4); bi, bo = P[IX['brow_in' + q]], P[IX['brow_out' + q]]; cv2.polylines(im, [np.array([to(bi), to((bi + bo) / 2 + np.array([0, 0, .003 * k])), to(bo)], np.int32)], False, (60, 80, 110), 4, cv2.LINE_AA, 4)
        ch = P[IX['cheek' + q]]; cv2.circle(im, to(ch), int(.004 * S * s), (165, 180, 225), -1, cv2.LINE_AA, 4)
    cl, cr, up, lo = P[IX['lip_corner_l']], P[IX['lip_corner_r']], P[IX['lip_up']], P[IX['lip_low']]; z = np.array([0, 0, .001]); mid = (cl + cr) / 2; bez = lambda a_, m_, b_: [(1 - t) ** 2 * a_ + 2 * t * (1 - t) * (2 * m_ - (a_ + b_) / 2) + t * t * b_ for t in np.linspace(0, 1, 12)]
    seam = (rest[IX['lip_up'], 2] - rest[IX['lip_low'], 2]) / 2; iu, il = up - np.array([0, 0, seam]), lo + np.array([0, 0, seam]); shape(bez(cl, up + 2 * z * k, cr) + bez(cr, lo - 3 * z * k, cl), (125, 130, 205)); shape(bez(cl, iu, cr) + bez(cr, il, cl), (45, 30, 70)); cv2.polylines(im, [np.array([to(p) for p in bez(cl, (iu + il) / 2, cr)], np.int32)], False, (60, 50, 110), 1, cv2.LINE_AA, 4); n = at('head', (0, .12, .012)); cv2.ellipse(im, (n0 := to(n)), (int(.012 * k * S * s), int(.007 * k * S * s)), 0, 0, 180, (130, 155, 195), 1, cv2.LINE_AA, 4); return im
def main():
    p = argparse.ArgumentParser(); p.add_argument('out'); p.add_argument('scenes', nargs='+'); p.add_argument('--from', dest='a', type=float, default=1); p.add_argument('--to', dest='b', type=float, default=3); p.add_argument('--n', type=int, default=12); p.add_argument('--view', default='side'); p.add_argument('--face', action='store_true'); p.add_argument('--seed', type=int, default=1); p.add_argument('--tall', type=float, default=1.75); p.add_argument('--px', type=int, default=190); p.add_argument('--video'); q = p.parse_args(); rows = []; seen = []
    with tempfile.TemporaryDirectory() as tmp:
        exe = build(tmp)
        for s in q.scenes:
            view = q.view; name = s
            if ':' in s: name, view = s.split(':')
            D = read(exe, name, q.b + .1, q.seed, q.tall); seen.append((name, view, D)); yaw = D['yaw'][0]; row = []
            for t in np.linspace(q.a, q.b, q.n, endpoint=False): i = min(int(t * 60), len(D['P']) - 1); im = head(D, i, q.px, yaw) if q.face else body(D, i, view, q.px, yaw); cv2.putText(im, f'{t:.2f}', (4, 12), 0, .38, (90, 90, 90), 1, cv2.LINE_AA); row.append(im)
            r = np.hstack(row); cv2.putText(r, name, (4, r.shape[0] - 5), 0, .42, (0, 0, 0), 1, cv2.LINE_AA); rows.append(r)
    cv2.imwrite(q.out, np.vstack(rows)); print(q.out, np.vstack(rows).shape)
    if q.video:
        n = min(len(D['P']) for _, _, D in seen); f = lambda i: np.hstack([head(D, i, q.px * 2, D['yaw'][0]) if q.face else body(D, i, v, q.px * 2, D['yaw'][0]) for _, v, D in seen]); h, w = f(0).shape[:2]; o = cv2.VideoWriter(q.video, cv2.VideoWriter_fourcc(*'mp4v'), 30, (w, h)); [o.write(f(i)) for i in range(0, n, 2)]; o.release()
if __name__ == '__main__': main()
