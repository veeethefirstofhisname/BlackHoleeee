#!/usr/bin/env python3
"""What moves.py needs: turns, the rest skeleton of tool/PEOPLE.md section 2, the recordings, legs, feet, seams.
Person space: metres, x right, y ahead, z up. Turns are quaternions w x y z here, x y z w in the file."""
import os, numpy as np
WORK = os.environ.get('GL_WORK', '/tmp/claude-0/s/952884577171/scratchpad/b3d')
CMU = WORK + '/dl/cmu/cmu_2020.h5'
rad = np.radians

# ---- turns
def qmul(a, b):
    w, x, y, z = np.moveaxis(np.asarray(a, float), -1, 0); W, X, Y, Z = np.moveaxis(np.asarray(b, float), -1, 0)
    return np.stack([w*W-x*X-y*Y-z*Z, w*X+x*W+y*Z-z*Y, w*Y-x*Z+y*W+z*X, w*Z+x*Y-y*X+z*W], -1)
def qinv(q): return np.asarray(q) * np.array([1., -1, -1, -1])
def norm(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def rot(q, v):
    q = np.asarray(q, float); u = q[..., 1:]; v = np.broadcast_to(v, np.broadcast_shapes(np.shape(v), u.shape))
    return v + 2*np.cross(u, np.cross(u, v) + q[..., :1]*v)
def axang(ax, a):
    a = np.asarray(a, float)[..., None]/2; return np.concatenate([np.cos(a), np.sin(a)*norm(np.asarray(ax, float))], -1)
def X(a): return axang([1, 0, 0], a)
def Y(a): return axang([0, 1, 0], a)
def Z(a): return axang([0, 0, 1], a)
def between(a, b):
    a, b = np.broadcast_arrays(norm(np.asarray(a, float)), norm(np.asarray(b, float))); w = 1 + (a*b).sum(-1, keepdims=True); return norm(np.concatenate([np.maximum(w, 1e-9), np.cross(a, b)], -1))
def frame(x, y):
    """turn that takes the axes x and y to these two directions (y exactly, x as near as possible)"""
    y = norm(np.asarray(y, float)); x = np.asarray(x, float); x = norm(x - y*(x*y).sum(-1, keepdims=True)); z = np.cross(x, y); from scipy.spatial.transform import Rotation as R
    q = R.from_matrix(np.stack([x, y, z], -1).reshape(-1, 3, 3)).as_quat().reshape(x.shape[:-1] + (4,)); return q[..., [3, 0, 1, 2]]
def same(q):
    """one sign along the first axis"""
    q = np.array(q, float); s = np.where((q[1:]*q[:-1]).sum(-1) < 0, -1., 1.); q[1:] *= np.cumprod(s, 0)[..., None]; return q
def slerp(a, b, u):
    a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float)); d = (a*b).sum(-1, keepdims=True); b = np.where(d < 0, -b, b); d = np.clip(np.abs(d), 0, 1); th = np.arccos(d); s = np.sin(th)
    u = np.asarray(u, float); u = u[..., None] if u.ndim else u; ok = s > 1e-5; s = np.where(ok, s, 1); return norm(np.where(ok, np.sin((1-u)*th)/s, 1-u)*a + np.where(ok, np.sin(u*th)/s, u)*b)
def power(q, u): return slerp(np.array([1., 0, 0, 0]), q, u)
def angle(q): return 2*np.arctan2(np.linalg.norm(q[..., 1:], axis=-1), np.abs(q[..., 0]))
def yaw(q):
    """the part of a turn that goes round the upright axis (heading of 'ahead')"""
    f = rot(q, np.array([0., 1, 0])); return np.arctan2(-f[..., 0], f[..., 1])
def mean(q, axis=0):
    q = np.moveaxis(np.asarray(q, float), axis, 0); m = np.einsum('t...i,t...j->...ij', q, q); return np.linalg.eigh(m)[1][..., -1]
def smooth(a, s, loop=False):
    from scipy.ndimage import gaussian_filter1d as g; return np.asarray(a, float) if s <= 0 else g(np.asarray(a, float), s, axis=0, mode='wrap' if loop else 'nearest')
def smoothq(q, s, loop=False):
    q = same(q)
    if loop and s > 0:      # the last picture may have the other sign than the first
        n = len(q); return norm(smooth(same(np.concatenate([q, q, q])), s)[n:2*n])
    return norm(smooth(q, s))
def ease(u): u = np.clip(u, 0, 1); return u*u*(3-2*u)

# ---- the skeleton
BONES = ['pelvis', 'spine_01', 'spine_02', 'spine_03', 'spine_04', 'spine_05', 'neck_01', 'neck_02', 'head',
         'clavicle_l', 'upperarm_l', 'lowerarm_l', 'hand_l', 'clavicle_r', 'upperarm_r', 'lowerarm_r', 'hand_r',
         'thigh_l', 'calf_l', 'foot_l', 'ball_l', 'thigh_r', 'calf_r', 'foot_r', 'ball_r']
PARENT = [-1, 0, 1, 2, 3, 4, 5, 6, 7, 5, 9, 10, 11, 5, 13, 14, 15, 0, 17, 18, 19, 0, 21, 22, 23]
N = {n: i for i, n in enumerate(BONES)}
HEIGHT = 1.74
def rest_pose():
    """rest places (metres) from the joints of the MakeHuman base body (rig.default of MPFB, CC0), scaled to 1.74 m and set as section 2 tells"""
    s = HEIGHT/1.6659; sole = -.8168; J = {}
    mid = dict(pelvis=(-.013, .056), spine_01=(.0, .096), spine_02=(.022, .136), spine_03=(.010, .202), spine_04=(.008, .277), spine_05=(.019, .421), neck_01=(-.005, .596), neck_02=(-.022, .645), head=(-.044, .697))
    mid['spine_01'] = (.012, .098); base = .013*0
    for n, (y, z) in mid.items(): J[n] = np.array([0, -y*s, (z-sole)*s])
    d30, e = rad(30), rad(12); limb = lambda a, b: s*np.linalg.norm(np.subtract(a, b))
    ua = limb((.170, -.019, .502), (.331, -.020, .322)); la = limb((.331, -.020, .322), (.453, -.183, .197)); th = limb((.101, -.005, .048), (.142, -.037, -.343)); ca = limb((.142, -.037, -.343), (.181, -.023, -.749))
    H = {}
    for S, k in (('_l', -1), ('_r', 1)):
        J['clavicle'+S] = np.array([k*.023*s, .022*s, (.525-sole)*s]); sh = J['upperarm'+S] = np.array([k*.170*s, .019*s, (.502-sole)*s])
        d = np.array([k*np.sin(d30), 0, -np.cos(d30)]); hinge = np.cross(d, [0, 1, 0]); f = rot(axang(hinge, e), d)
        J['lowerarm'+S] = sh + ua*d; J['hand'+S] = J['lowerarm'+S] + la*f; H['arm'+S] = (d, hinge, f)
        ank = np.array([k*.10, -.045, (-.749-sole)*s]); hip = np.array([k*.101*s, -.034, 0]); r = (th+ca)*np.cos(rad(2.5)); hip[2] = ank[2] + np.sqrt(r*r - (hip[0]-ank[0])**2 - (hip[1]-ank[1])**2)
        t = ank - hip; D = np.linalg.norm(t); c = (th*th + D*D - ca*ca)/(2*th*D); out = rot(Z(-k*rad(6)), np.array([0., 1, 0])); u = t/D; w = norm(out - u*(out@u)); J['thigh'+S] = hip
        J['calf'+S] = hip + th*(c*u + np.sqrt(max(0, 1-c*c))*w); J['foot'+S] = ank; J['ball'+S] = ank + rot(Z(-k*rad(6)), np.array([0, .150-.023, 0])*s) + [0, 0, (-.7925+.749)*s]
        H['leg'+S] = (norm(J['calf'+S]-hip), np.cross([0, 0, 1.], out), norm(ank-J['calf'+S]))
    dz = J['thigh_l'][2] - (.048-sole)*s            # the trunk stands on the legs
    for n in J:
        if not any(n.startswith(q) for q in ('thigh', 'calf', 'foot', 'ball')): J[n] = J[n] + [0, 0, dz]
    return np.array([J[n] for n in BONES]), H
REST, AX = rest_pose()
OFF = np.array([REST[i] - (REST[p] if p >= 0 else 0) for i, p in enumerate(PARENT)])
PH = REST[0, 2]                                     # height of the pelvis at rest
HEEL = {S: np.array([REST[N['foot'+S], 0], 0, 0]) + rot(Z(-k*rad(6)), np.array([0, -.105, 0.])) + [0, REST[N['foot'+S], 1]+.05, 0] for S, k in (('_l', -1), ('_r', 1))}   # where the heel touches the ground
SOLE = {S: np.array([REST[N['ball'+S], 0], REST[N['ball'+S], 1], 0]) for S in ('_l', '_r')}      # under the ball of the foot
def places(pel, Q):
    """pel [T,3] place of the pelvis, Q [T,nb,4] -> places [T,nb,3]"""
    P = np.zeros(Q.shape[:2] + (3,)); P[:, 0] = pel
    for i, p in enumerate(PARENT):
        if p >= 0: P[:, i] = P[:, p] + rot(Q[:, p], OFF[i])
    return P

# ---- the recordings. Bodies of the file: the first one of the model is left out, one more stands in front of the face
SRC = {n: i for i, n in enumerate('lhip lfemur ltibia lfoot ltoes rhip rfemur rtibia rfoot rtoes lowerback upperback thorax lowerneck upperneck head face lclavicle lhumerus lradius lwrist lhand lfingers lthumb rclavicle rhumerus rradius rwrist rhand rfingers rthumb'.split())}
_f = None
def recording(name, t0=0, t1=None, fps=30.):
    """places and turns of a recording between two times, at 30 pictures a second. x right, y ahead (of the world), z up"""
    global _f; import h5py
    if _f is None: _f = h5py.File(CMU, 'r')
    g = _f['CMU_'+name+'/walkers/walker_0']; n = g['body_positions'].shape[1]; dt = .03; t1 = (n-1)*dt if t1 is None else min(t1, (n-1)*dt); a = max(0, int(t0/dt)-3); b = min(n, int(t1/dt)+5)
    P = g['body_positions'][:, a:b].T.reshape(-1, 31, 3); Q = same(norm(g['body_quaternions'][:, a:b].T.reshape(-1, 31, 4))); t = (np.arange(int(round((t1-t0)*fps))) / fps + t0)/dt - a; t = np.clip(t, 0, len(P)-1.001); i = t.astype(int); u = t-i
    return P[i]*(1-u)[:, None, None] + P[i+1]*u[:, None, None], slerp(Q[i], Q[i+1], np.repeat(u[:, None], 31, 1))
_M = np.array([[-1., 0, 0], [0, 0, 1], [0, 1, 0]])   # axes of the recorded body (x left, y up, z ahead) in person space
from scipy.spatial.transform import Rotation as _R
UP = _R.from_matrix(_M).as_quat()[[3, 0, 1, 2]]
def _ref():
    """turn of every recorded body when a person stands in the rest pose"""
    R = {n: UP for n in ('lhip', 'lowerback', 'upperback', 'thorax', 'lowerneck', 'upperneck', 'head')}; R['lclavicle'] = R['rclavicle'] = UP
    for s, S, k in (('l', '_l', -1), ('r', '_r', 1)):
        d, h, f = AX['arm'+S]; R[s+'humerus'] = frame(h, -d); R[s+'radius'] = frame(h, -f)
        # hand: fingers along -y of the body, thumb along -x (left) or +x (right) of the body, in the rest pose ahead, palm to the thigh
        th = np.array([0, 1., 0]) - f*f[1]; R[s+'hand'] = frame(k*th, -f)
        d, h, f = AX['leg'+S]; R[s+'femur'] = frame(h, -d); R[s+'tibia'] = frame(h, -f)
        fd = rot(Z(-k*rad(6)), np.array([0., 1, 0])); a = np.array([0, -.156372, -.0227756]); R[s+'foot'] = qmul(between(rot(frame(h, -fd), a) , fd), frame(h, -fd)); R[s+'toes'] = R[s+'foot']
    return R
REF = _ref()
CAL = {}          # mean turn of the trunk of people who stand quietly, set by moves.py from the recordings
def _put(H, h, q):
    """turn of the trunk at height h (0 pelvis .. 1 neck) between the four recorded parts"""
    k = np.searchsorted(H, h) - 1; k = min(max(k, 0), len(H)-2); return slerp(q[k], q[k+1], np.clip((h-H[k])/(H[k+1]-H[k]), 0, 1))
def fit(P, Q, trunk=None):
    """recorded bodies -> turns of our bones [T,25,4] in the world of the recording"""
    T = len(P); O = np.zeros((T, 25, 4)); g = lambda n: qmul(qmul(Q[:, SRC[n]], qinv(REF[n])), CAL.get(n, np.array([1., 0, 0, 0])))
    tr = [g(n) for n in ('lhip', 'lowerback', 'upperback', 'thorax')]; O[:, 0] = tr[0]; Hs = [-.08, .17, .5, .83]
    for n, h in (('spine_01', .08), ('spine_02', .21), ('spine_03', .34), ('spine_04', .55), ('spine_05', .83)): O[:, N[n]] = _put(Hs, h, tr)
    O[:, N['neck_01']] = g('lowerneck'); O[:, N['neck_02']] = g('upperneck'); O[:, N['head']] = g('head')
    for s, S in (('l', '_l'), ('r', '_r')):
        for a, b in (('clavicle', 'clavicle'), ('humerus', 'upperarm'), ('radius', 'lowerarm'), ('hand', 'hand'), ('femur', 'thigh'), ('tibia', 'calf'), ('foot', 'foot'), ('toes', 'ball')): O[:, N[b+S]] = g(s+a)
    return O
SCALE = (np.linalg.norm(REST[N['calf_l']]-REST[N['thigh_l']]) + np.linalg.norm(REST[N['foot_l']]-REST[N['calf_l']]))/(2*.49883)   # our leg to the leg of the recorded model
LEGS = {"001": 0.969, "002": 0.979, "005": 0.984, "006": 0.966, "007": 0.987, "008": 0.987, "009": 0.979, "010": 0.975, "013": 0.975, "014": 0.969, "015": 0.976, "016": 0.978, "017": 0.972, "024": 0.984, "025": 0.944, "026": 0.987, "027": 0.987, "029": 0.977, "031": 0.984, "032": 0.987, "035": 0.976, "036": 0.98, "037": 0.987, "038": 0.984, "039": 0.975, "040": 0.973, "041": 0.964, "045": 0.983, "046": 0.982, "047": 0.981, "049": 0.979, "056": 0.962, "060": 0.983, "061": 0.971, "069": 0.981, "075": 0.984, "076": 0.986, "077": 0.977, "078": 0.949, "082": 0.976, "083": 0.986, "086": 0.968, "090": 0.987, "091": 0.982, "104": 0.987, "105": 0.984, "107": 0.987, "108": 0.972, "114": 0.968, "118": 0.976, "120": 0.982, "124": 0.97, "127": 0.959, "128": 0.956, "132": 0.979, "133": 0.984, "139": 0.977, "140": 0.939, "143": 0.975}
# the recorded model has one size; smaller people were fitted into it with bent knees. So long were their straight legs in it: everybody is brought to our size
def size(rec): return SCALE*.997/LEGS[rec[:3]]
def mirror(pel, Q):
    """left and right exchanged"""
    m = [N[n[:-2]+('_r' if n.endswith('_l') else '_l')] if n[-2:] in ('_l', '_r') else i for i, n in enumerate(BONES)]; return pel*[-1, 1, 1], Q[:, m]*np.array([1., 1, -1, -1])
