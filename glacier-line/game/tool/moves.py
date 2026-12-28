#!/usr/bin/env python3
"""The movements of the people: recordings of real people -> data/moves.bin and data/moves.json (tool/PEOPLE.md, sections 2, 3 and 7).

  moves.py                 make everything (all clips in mv_clips.py) and write both files
  moves.py walk_1 run      only these are made anew, the others stay as they are in the file
  moves.py --look out.jpg [--n 16] [--view 30] [--px 150] names...     clips of the file as rows of pictures
  moves.py --check         read the file back and measure every clip
Needs the working folder (GL_WORK) with dl/cmu/cmu_2020.h5; mv_lib.py turns and skeleton, mv_solve.py seams, feet and legs, mv_hand.py arms and sitting, mv_clips.py the list, mv_pic.py pictures."""
import sys, os, struct, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mv_lib as M, mv_solve as V
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); BIN, JS = H+'/data/moves.bin', H+'/data/moves.json'
LOOP, AHEAD, UPPER, ONCE = 1, 2, 4, 8
def write(clips):
    """clips: {name: dict(pel, Q, con, fps, flags, way)}"""
    out = b'GLV1' + struct.pack('<I', len(M.BONES)) + b''.join(n.encode().ljust(32, b'\0') for n in M.BONES) + struct.pack('<%db' % len(M.PARENT), *M.PARENT) + struct.pack('<I', len(clips)); first = 0; fr = []
    for n, c in clips.items():
        T = len(c['pel']); out += n.encode().ljust(32, b'\0') + struct.pack('<IfIfI', T, c['fps'], c['flags'], c['way'], first); first += T; bits = (c['con'].astype(int) * [1, 2, 4, 8]).sum(1); Q = np.round(M.norm(c['Q'])[..., [1, 2, 3, 0]]*32767).astype('<i2'); p = np.round(c['pel']*16384).clip(-32767, 32767).astype('<i2')
        a = np.zeros((T, 4 + 4*len(M.BONES)), '<i2'); a[:, :3] = p; a[:, 3] = bits; a[:, 4:] = Q.reshape(T, -1); fr.append(a.tobytes())
    tmp = BIN+'.new'; open(tmp, 'wb').write(out + b''.join(fr)); os.replace(tmp, BIN)
def read(path=BIN):
    b = open(path, 'rb').read(); assert b[:4] == b'GLV1'; o = 4; nb, = struct.unpack_from('<I', b, o); o += 4; names = [b[o+32*i:o+32*i+32].rstrip(b'\0').decode() for i in range(nb)]; o += 32*nb; par = struct.unpack_from('<%db' % nb, b, o); o += nb; assert names == M.BONES and list(par) == M.PARENT
    nc, = struct.unpack_from('<I', b, o); o += 4; hd = []
    for i in range(nc): hd.append((b[o:o+32].rstrip(b'\0').decode(),) + struct.unpack_from('<IfIfI', b, o+32)); o += 52
    a = np.frombuffer(b, '<i2', offset=o).reshape(-1, 4+4*nb); assert len(a) == sum(h[1] for h in hd); C = {}
    for n, T, fps, fl, way, first in hd: x = a[first:first+T]; C[n] = dict(pel=x[:, :3]/16384., con=(x[:, 3:4].astype('<u2') >> np.arange(4) & 1).astype(bool), Q=M.norm(x[:, 4:].reshape(T, nb, 4)[..., [3, 0, 1, 2]]/32767.), fps=fps, flags=fl, way=way)
    return C
def as_move(c, turn=0., to='ahead'):
    m = V.Move(c['pel']*M.PH + M.REST[0], c['Q'], {}, {}, {}, bool(c['flags'] & LOOP), c['way']*M.PH, turn, c['con'], V.TO[to]); m.pos = M.places(m.pel, m.Q); return m
def make(names, old, info):
    import mv_clips; todo = names or list(mv_clips.CLIPS)
    for n in todo:
        m, flags, text, src = mv_clips.make(n); m = V.finish(m) if not hasattr(m, 'pos') else m; r = V.numbers(m); old[n] = dict(pel=(m.pel-M.REST[0])/M.PH, Q=m.Q, con=m.con, fps=V.FPS, flags=flags | (LOOP if m.loop else 0), way=m.way/M.PH if m.loop else 0.)
        i = info[n] = dict(shows=text, source=src, seconds=round(m.T/V.FPS, 2), way=round(m.way/M.PH if m.loop else 0., 4), speed_at_1m=round(m.way/M.PH/(m.T/V.FPS), 3) if m.loop else 0., numbers=r)
        if m.turn: i['turn_degrees'] = round(float(np.degrees(m.turn)), 2)
        t = [k for k, v in V.TO.items() if tuple(v) == tuple(m.to) and k != 'back'][0]
        if t != 'ahead': i['to'] = t
        if hasattr(m, 'extra'): i.update(m.extra)
        print('%-13s %5.2f s way %5.2f turn %4.0f %s' % (n, m.T/V.FPS, m.way, np.degrees(m.turn), json.dumps(r) + (' MISS %s' % m.miss if max(getattr(m, 'miss', {'': 0}).values()) > 4 else '')), flush=True)
    order = [n for n in mv_clips.CLIPS if n in old]; return {n: old[n] for n in order}, {n: info[n] for n in order}
ABOUT = {
 'what': 'Movements of the people of the game. Format: tool/PEOPLE.md section 3. Made by tool/moves.py.',
 'source': 'The recordings were obtained from the motion capture database of Carnegie Mellon University (mocap.cs.cmu.edu), created with funding from NSF EIA-0196217; taken from the version prepared for dm_control by DeepMind (cmu_2020). Free for every use.',
 'how': ['turn(bone) = Q(bone) in person space; place(bone) = place(parent) + Q(parent) * (rest(bone) - rest(parent)); place(pelvis) = rest(pelvis) + pelvis * rest height of the pelvis + (0, way * share of the loop, 0) * rest height',
         'way: metres per loop of a person whose pelvis is 1 m above the ground at rest; speed of a clip = way * rest height / seconds',
         'loops of steps (flag 2) begin when the left heel comes down; the right heel comes down near the middle',
         'turn_degrees: clips that turn on the spot turn by so much per loop to the left; this turn is taken out of the pictures and has to be added by the one who plays them',
         'sit clips: the point 0 is on the ground below the pelvis, seat is the height of the seat (top of the cushion under the person) in metres for the rest skeleton below; sit_down ends and stand_up begins there, both have the standing person ahead of the seat by stand_ahead',
         'lowerarm carries only the bend of the elbow, the hand carries the whole turning of the palm: share the twist over lowerarm_twist_01 and _02',
         'way goes ahead (y) unless to says something else: back (way is negative, along y), left, right (along x), up (along z)', 'swim and tread_water: the point 0 lies on the surface of the water, the body hangs below it; climb: 0 is the foot of the piece of ladder that is climbed in one loop, the contacts tell which foot stands on a rung; fall: 0 is where the ground would be under a standing person', 'numbers: slide mm that a standing foot moves in one loop, deep mm that a heel or ball is under the ground (says nothing for swim, tread_water and climb), seam and most: largest turn of a bone in degrees from the last picture to the first and from one picture to the next, at: which bone', 'made: this clip or its arms were laid by hand over a recording, because nobody recorded it']}
def dump(info):
    rest = {n: [round(float(x), 4) for x in p] for n, p in zip(M.BONES, M.REST)}; J = dict(ABOUT, rest=dict(height=M.HEIGHT, pelvis_height=round(M.PH, 4), places=rest, heel_l=np.round(M.HEEL['_l'], 4).tolist(), ball_ground_l=np.round(M.SOLE['_l'], 4).tolist(), note='rest pose of section 2: arms 30 degrees out, elbows bent by 12, toes out by 6'), clips=info)
    s = json.dumps(J, ensure_ascii=False, indent=1); open(JS+'.new', 'w').write(s); os.replace(JS+'.new', JS)
def look(out, names, n=16, view=30., px=150, wide=None):
    import mv_pic as P; C = read(); I = json.load(open(JS))['clips']; rows = []
    for k in names or list(C):
        v = view
        if ':' in k: k, v = k.split(':'); v = float(v)
        c = C[k]; m = as_move(c); T = m.T; z = m.pos[:, 0, 2].mean(); m.pos = m.pos + [0, 0, 1. if -.5 < z < 0 else 1.5 if z < -.5 else 0]; ii = np.linspace(0, T, n, endpoint=False).astype(int) if m.loop else np.linspace(0, T-1, n).astype(int); rows.append((k+'|%.1f s|%s %.2f' % (T/c['fps'], 'loop' if m.loop else 'once', c['way']), [P.figure(m.pos[i], m.Q[i], v, px, wide=wide) for i in ii], ['%.1f' % (i/c['fps']) for i in ii]))
    P.sheet(rows, out, px, 100)
if __name__ == '__main__':
    a = sys.argv[1:]; opt = {}
    while '--n' in a or '--view' in a or '--px' in a or '--wide' in a:
        for k in ('--n', '--view', '--px', '--wide'):
            if k in a: i = a.index(k); opt[k[2:]] = float(a[i+1]) if k == '--view' else int(a[i+1]); del a[i:i+2]
    if a and a[0] == '--look': look(a[1], a[2:], **opt)
    elif a and a[0] == '--check':
        C = read(); I = json.load(open(JS))['clips']
        for k, c in C.items(): print('%-13s %4d %2d way %.3f %s' % (k, len(c['pel']), c['flags'], c['way'], json.dumps(V.numbers(as_move(c, M.rad(I[k].get('turn_degrees', 0)), I[k].get('to', 'ahead'))))))
        print(len(C), 'clips', sum(len(c['pel']) for c in C.values()), 'pictures', os.path.getsize(BIN), 'bytes')
    else:
        old = read() if a and os.path.exists(BIN) else {}; info = json.load(open(JS))['clips'] if old else {}; C, info = make(a, old, info); write(C); dump(info); print(len(C), 'clips', os.path.getsize(BIN), 'bytes')
