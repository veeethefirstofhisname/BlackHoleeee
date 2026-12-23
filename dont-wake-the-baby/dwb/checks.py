"""Production checks that do not need a render: camera clearance, sight lines and the baby's safety."""
import numpy as np

from . import babybody as B
from . import bedding, disaster, director, timeline as TL
from .geo import A, unit


def boxes_at(film, f, T):
    """Centres, rotations and half extents of every prop as staged on film frame f."""
    st, sim = film.st, film.sim
    n = len(sim.names)
    P, R, H = np.zeros((n, 3)), np.zeros((n, 3, 3)), np.zeros((n, 3))
    for k, i in sim.idx.items():
        if k in st.props:
            p = st.props[k]
            H[i] = p.half
            if p.kind == 'string' or k == 'loop_stand':   # hollow or hair-thin: their boxes are mostly air
                H[i] = 0
            X = None
            for (a, b), table in film.dressing:
                if a <= f < b and k in table:
                    X = table[k](T, f / 30.) if callable(table[k]) else table[k]
            if X is None:
                if T >= TL.TC and T >= sim.trel[i] and k in sim.track:
                    c, m = sim.body(k, T)
                    P[i], R[i] = c, m
                    continue
                X = sim.tower_pose(k, f / 30.) if k in sim.tower_rel and T > TL.TC else p.X
            P[i], R[i] = X[:3, 3] + X[:3, :3] @ p.off, X[:3, :3]
        else:
            R[i] = np.eye(3)
            P[i] = (0, 0, -50)
    return P, R, H


def cameras(film, step=3, shots=None, clear=.12):
    """List frames whose lens is inside or touching something, or whose subject is hidden."""
    out = []
    names = film.sim.names
    for s in TL.SHOTS[:-1]:
        if shots and s.name[:2] not in shots:
            continue
        for f in range(s.f0, s.f1, step):
            T = s.T(f)
            m, d = director.solve(s, f, T, film.X)
            eye = d['eye']
            P, R, H = boxes_at(film, f, T)
            q = np.einsum('nji,nj->ni', R, eye - P)
            gap = np.linalg.norm(np.maximum(np.abs(q) - H, 0), axis=1)
            gap[H[:, 0] == 0] = 9
            i = int(gap.argmin())
            c, W = film.X.pose(T)
            caps = bedding.body_capsules(W)
            hc = film.X.head(T)
            g2 = np.linalg.norm(eye - hc) - 1.25
            for a in caps:
                ab = a[3:6] - a[:3]
                t = np.clip((eye - a[:3]) @ ab / (ab @ ab + 1e-9), 0, 1)
                g2 = min(g2, np.linalg.norm(eye - a[:3] - ab * t) - a[6])
            # sight line to the focus point
            D = -m[:3, 2]
            L = d['focus'] * .85
            o = q
            dl = np.einsum('nji,j->ni', R, D)
            with np.errstate(divide='ignore', invalid='ignore'):
                t1, t2 = (-H - o) / dl, (H - o) / dl
            lo, hi = np.nanmax(np.minimum(t1, t2), 1), np.nanmin(np.maximum(t1, t2), 1)
            hit = (hi > np.maximum(lo, 0)) & (lo < L) & (H[:, 0] > 0)
            block = [(names[j], round(float(max(lo[j], 0)), 2)) for j in np.nonzero(hit)[0]]
            block.sort(key=lambda b: b[1])
            if gap[i] < clear or g2 < clear or (block and block[0][1] < .35 * L):
                out.append((s.name, f, names[i], round(float(gap[i]), 2), round(float(g2), 2), block[:2]))
    return out


def safety(film, step=.05):
    """Smallest gap between any released body and the baby's head or torso, over the whole disaster."""
    sim, X = film.sim, film.X
    half = np.array([film.st.props[k].half if k in film.st.props else ((.40, .30, .74) if k == 'robot' else (.555, .245, .185)) for k in sim.names])
    best = dict(head=(9.,), torso=(9.,))
    for sec in np.arange(28, 52, step):
        T = TL.film_to_story(sec)
        i = min(int((T - sim.T[0]) * 120), len(sim.T) - 1)
        hc = X.head(T)
        W = X.pose(T)[1]
        up = W['head'][:3, 2]
        caps = [('head', np.concatenate([hc - up * .15, hc + up * .18, [1.24, 1.20]]))]
        P = sim.pos[i]
        near = np.nonzero((np.linalg.norm(P - hc, axis=1) < 3.6) & (sim.trel <= T))[0]
        for k in near:
            if sim.pin[k] == 3:
                continue
            for part, c in caps:
                q = c[:3] + (c[3:6] - c[:3]) * np.linspace(0, 1, 7)[:, None]
                l = (q - P[k]) @ disaster.q2m(sim.quat[i, k].astype(float))
                g = (np.linalg.norm(l - np.clip(l, -half[k], half[k]), axis=1) - np.linspace(c[6], c[7], 7)).min()
                if g < best[part][0]:
                    best[part] = (round(float(g), 3), sim.names[k], round(float(sec), 2))
    return best
