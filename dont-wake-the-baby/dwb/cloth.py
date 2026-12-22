"""Position-based cloth draping over capsules and the mattress, compiled with numba."""
import numba
import numpy as np


@numba.njit(fastmath=True, cache=True)
def _solve(P, V, W, nx, ny, dx, dy, caps, steps, dt, iters, thick, bend, grav, fric, damp, floor):
    n = nx * ny
    Q = P.copy()
    diag = np.sqrt(dx * dx + dy * dy)
    offs = ((1, 0, dx, 1.), (0, 1, dy, 1.), (1, 1, diag, .35), (1, -1, diag, .35), (2, 0, 2 * dx, bend), (0, 2, 2 * dy, bend),
            (4, 0, 4 * dx, bend * .5), (0, 4, 4 * dy, bend * .5))
    for st in range(steps):
        for i in range(n):
            if W[i] > 0:
                V[i, 2] -= grav * dt
                for k in range(3):
                    V[i, k] *= damp
                    Q[i, k] = P[i, k] + V[i, k] * dt
            else:
                for k in range(3):
                    Q[i, k] = P[i, k]
        for it in range(iters):
            for (ox, oy, L, s) in offs:
                if s <= 0:
                    continue
                for i in range(nx - ox):
                    for j in range(max(0, -oy), ny - max(0, oy)):
                        a = i * ny + j
                        b = (i + ox) * ny + j + oy
                        wa, wb = W[a], W[b]
                        if wa + wb == 0:
                            continue
                        d0, d1, d2 = Q[b, 0] - Q[a, 0], Q[b, 1] - Q[a, 1], Q[b, 2] - Q[a, 2]
                        l = np.sqrt(d0 * d0 + d1 * d1 + d2 * d2) + 1e-9
                        if ox + abs(oy) > 1 and l > L and ox != 1:
                            continue            # bending springs only push apart
                        c = (l - L) / l / (wa + wb) * s
                        Q[a, 0] += d0 * c * wa
                        Q[a, 1] += d1 * c * wa
                        Q[a, 2] += d2 * c * wa
                        Q[b, 0] -= d0 * c * wb
                        Q[b, 1] -= d1 * c * wb
                        Q[b, 2] -= d2 * c * wb
            for i in range(n):
                if W[i] == 0:
                    continue
                x, y, z = Q[i]
                hit = False
                if z < floor + thick:
                    z = floor + thick
                    hit = True
                for m in range(len(caps)):
                    c = caps[m]
                    ab0, ab1, ab2 = c[3] - c[0], c[4] - c[1], c[5] - c[2]
                    t = ((x - c[0]) * ab0 + (y - c[1]) * ab1 + (z - c[2]) * ab2) / (ab0 * ab0 + ab1 * ab1 + ab2 * ab2 + 1e-9)
                    t = min(max(t, 0.), 1.)
                    d0, d1, d2 = x - c[0] - ab0 * t, y - c[1] - ab1 * t, z - c[2] - ab2 * t
                    r = c[6] + (c[7] - c[6]) * t + thick
                    l = np.sqrt(d0 * d0 + d1 * d1 + d2 * d2) + 1e-9
                    if l < r:
                        x += d0 / l * (r - l)
                        y += d1 / l * (r - l)
                        z += d2 / l * (r - l)
                        hit = True
                if hit:
                    x += (P[i, 0] - x) * fric
                    y += (P[i, 1] - y) * fric
                Q[i, 0], Q[i, 1], Q[i, 2] = x, y, z
        for i in range(n):
            if W[i] > 0:
                for k in range(3):
                    V[i, k] = (Q[i, k] - P[i, k]) / dt
                    P[i, k] = Q[i, k]


def drape(P, dx, dy, caps, steps=160, iters=10, thick=.07, bend=.25, grav=9., fric=.25, damp=.97, pins=None, dt=1 / 40, floor=0.):
    """Relax an (nx, ny, 3) cloth over capsules given as rows (a, b, ra, rb). pins is a boolean mask."""
    nx, ny = P.shape[:2]
    p = P.reshape(-1, 3).astype(np.float64).copy()
    w = np.ones(nx * ny)
    if pins is not None:
        w[pins.ravel()] = 0
    _solve(p, np.zeros_like(p), w, nx, ny, dx, dy, np.asarray(caps, np.float64), steps, dt, iters, thick, bend, grav, fric, damp, floor)
    return p.reshape(nx, ny, 3)
