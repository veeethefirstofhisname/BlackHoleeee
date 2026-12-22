"""Rigid-body solver for controlled destruction.

Bodies are oriented boxes. They stay kinematic until something releases them: a scheduled failure,
a limb or car touching them, or a hard enough knock from other debris. Released bodies feel
gravity, drag, contact with the set (a height field plus solid boxes), contact with each other,
and the yawn's wind field. Capsules around the baby are an absolute keep-out volume.
"""
import numba
import numpy as np

GRAV = 42.      # lighter than life: miniature debris then falls with the weight of a disaster film
J = numba.njit(fastmath=True, cache=True)


@J
def q2m(q, m):
    w, x, y, z = q
    m[0, 0], m[0, 1], m[0, 2] = 1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)
    m[1, 0], m[1, 1], m[1, 2] = 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)
    m[2, 0], m[2, 1], m[2, 2] = 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)


@J
def noise3(x, y, z, k):
    return np.sin(1.7 * x + 2.3 * np.sin(1.3 * y + k) + k) * np.cos(1.9 * z + 1.1 * np.sin(1.6 * x) + 2 * k)


@J
def height(H, x0, y0, s, x, y):
    u, v = (x - x0) / s, (y - y0) / s
    nx, ny = H.shape
    if u < 0 or v < 0 or u >= nx - 1 or v >= ny - 1:
        return -5.6
    i, j = int(u), int(v)
    a, b = u - i, v - j
    # nearest-lowest across cliffs so bodies do not climb vertical faces
    h00, h10, h01, h11 = H[i, j], H[i + 1, j], H[i, j + 1], H[i + 1, j + 1]
    lo, hi = min(h00, h10, h01, h11), max(h00, h10, h01, h11)
    if hi - lo > .8:
        return h00 if (a < .5 and b < .5) else (h10 if b < .5 else (h01 if a < .5 else h11))
    return (h00 * (1 - a) + h10 * a) * (1 - b) + (h01 * (1 - a) + h11 * a) * b


@J
def impulse(k, P, V, O, R, im, iI, half, r0, r1, r2, n0, n1, n2, pen, e, mu, vx, vy, vz, dt):
    """Resolve one contact at offset r with normal n against a surface moving at (vx, vy, vz). Returns impulse size."""
    w0, w1, w2 = O[k]
    u0 = V[k, 0] + w1 * r2 - w2 * r1 - vx
    u1 = V[k, 1] + w2 * r0 - w0 * r2 - vy
    u2 = V[k, 2] + w0 * r1 - w1 * r0 - vz
    un = u0 * n0 + u1 * n1 + u2 * n2
    corr = min(max(pen - .004, 0.) * .22 / dt, 2.4)
    # effective mass along the normal
    c0, c1, c2 = r1 * n2 - r2 * n1, r2 * n0 - r0 * n2, r0 * n1 - r1 * n0
    m = R[k]
    s = 0.
    for a in range(3):
        d = m[0, a] * c0 + m[1, a] * c1 + m[2, a] * c2
        s += d * d * iI[k, a]
    K = im[k] + s
    if K <= 0:
        return 0.
    bounce = e if un < -2.5 else 0.
    jn = (-(1 + bounce) * un + corr) / K
    if jn <= 0:
        return 0.
    t0, t1, t2 = u0 - un * n0, u1 - un * n1, u2 - un * n2
    tl = np.sqrt(t0 * t0 + t1 * t1 + t2 * t2)
    jx, jy, jz = jn * n0, jn * n1, jn * n2
    if tl > 1e-6:
        jt = min(mu * jn, tl / K)
        jx -= jt * t0 / tl
        jy -= jt * t1 / tl
        jz -= jt * t2 / tl
    V[k, 0] += jx * im[k]
    V[k, 1] += jy * im[k]
    V[k, 2] += jz * im[k]
    c0, c1, c2 = r1 * jz - r2 * jy, r2 * jx - r0 * jz, r0 * jy - r1 * jx
    for a in range(3):
        d = (m[0, a] * c0 + m[1, a] * c1 + m[2, a] * c2) * iI[k, a]
        O[k, 0] += m[0, a] * d
        O[k, 1] += m[1, a] * d
        O[k, 2] += m[2, a] * d
    return jn


@J
def run(P, Q, V, O, half, im, iI, area, mu, rest, tough, trel, vrel, orel, pin, H, hx, hy, hs, boxes, caps, ncap, movers, mrad, wind, T0, dt, nstep, every,
        outP, outQ, hit, htime, minsafe):
    """Advance the world. All arrays are documented in Sim.solve()."""
    n = len(P)
    R = np.zeros((n, 3, 3))
    for k in range(n):
        q2m(Q[k], R[k])
    act = np.zeros(n, numba.boolean)
    still = np.zeros(n)
    rad = np.sqrt((half ** 2).sum(1))
    sg = np.array([[a, b, c] for a in (-1., 1.) for b in (-1., 1.) for c in (-1., 1.)])
    G = GRAV
    nf = 0
    for st in range(nstep):
        T = T0 + st * dt
        # ---- releases
        for k in range(n):
            if not act[k] and T >= trel[k]:
                act[k] = True
                still[k] = 0
                for a in range(3):
                    V[k, a] += vrel[k, a]
                    O[k, a] += orel[k, a]
        ft = min(st * dt * 120., len(caps) - 1.001)
        fi = int(ft)
        w1 = ft - fi
        # ---- limb and car contacts release what they touch
        for m in range(movers.shape[1]):
            c0 = movers[fi, m, 0] * (1 - w1) + movers[fi + 1, m, 0] * w1
            c1 = movers[fi, m, 1] * (1 - w1) + movers[fi + 1, m, 1] * w1
            c2 = movers[fi, m, 2] * (1 - w1) + movers[fi + 1, m, 2] * w1
            if c2 < -50:
                continue
            v0 = (movers[fi + 1, m, 0] - movers[fi, m, 0]) * 120.
            v1 = (movers[fi + 1, m, 1] - movers[fi, m, 1]) * 120.
            v2 = (movers[fi + 1, m, 2] - movers[fi, m, 2]) * 120.
            if v0 * v0 + v1 * v1 + v2 * v2 > 6e3:
                continue
            for k in range(n):
                if pin[k] >= 2:
                    continue
                d0, d1, d2 = c0 - P[k, 0], c1 - P[k, 1], c2 - P[k, 2]
                if d0 * d0 + d1 * d1 + d2 * d2 > (rad[k] + mrad[m]) ** 2:
                    continue
                l = [0., 0., 0.]
                s = 0.
                for a in range(3):
                    q = R[k, 0, a] * d0 + R[k, 1, a] * d1 + R[k, 2, a] * d2
                    e = min(max(q, -half[k, a]), half[k, a])
                    l[a] = q - e
                    s += l[a] ** 2
                if s < mrad[m] ** 2 and s > 1e-12:
                    s = np.sqrt(s)
                    n0 = -(R[k, 0, 0] * l[0] + R[k, 0, 1] * l[1] + R[k, 0, 2] * l[2]) / s
                    n1 = -(R[k, 1, 0] * l[0] + R[k, 1, 1] * l[1] + R[k, 1, 2] * l[2]) / s
                    n2 = -(R[k, 2, 0] * l[0] + R[k, 2, 1] * l[1] + R[k, 2, 2] * l[2]) / s
                    if not act[k]:
                        act[k] = True
                        trel[k] = T
                    still[k] = 0
                    r0, r1, r2 = c0 + n0 * mrad[m] - P[k, 0], c1 + n1 * mrad[m] - P[k, 1], c2 + n2 * mrad[m] - P[k, 2]
                    jn = impulse(k, P, V, O, R, im, iI, half, r0, r1, r2, n0, n1, n2, mrad[m] - s, .1, .3, v0, v1, v2, dt)
                    if jn > hit[k]:
                        hit[k], htime[k] = jn, T
        # ---- forces
        gust = wind[fi] * (1 - w1) + wind[fi + 1] * w1
        amp, front, mx, my, mz, dx, dy, dz = gust[0], gust[1], gust[2], gust[3], gust[4], gust[5], gust[6], gust[7]
        for k in range(n):
            blow = 0.
            if amp > .01 and pin[k] < 2:
                r0, r1, r2 = P[k, 0] - mx, P[k, 1] - my, P[k, 2] - mz
                r = np.sqrt(r0 * r0 + r1 * r1 + r2 * r2) + 1e-6
                if r < front:
                    ca = (r0 * dx + r1 * dy + r2 * dz) / r
                    cone = np.exp(-((1 - ca) / .42) ** 2) if ca > -.2 else 0.
                    fall = 1. / (1. + (r / 11.) ** 2) * min((front - r) / 1.2, 1.)
                    U = amp * cone * fall
                    if U > .5:
                        g = .30 * U
                        kk = k * .37
                        ux = r0 / r * U + g * noise3(P[k, 0], P[k, 1], T * 5, kk)
                        uy = r1 / r * U + g * noise3(P[k, 1], P[k, 2], T * 5, kk + 2.)
                        uz = r2 / r * U + .30 * U + g * noise3(P[k, 2], P[k, 0], T * 5, kk + 4.)
                        c = .5 * .055 * area[k] * im[k]
                        e0, e1, e2 = ux - V[k, 0], uy - V[k, 1], uz - V[k, 2]
                        el = np.sqrt(e0 * e0 + e1 * e1 + e2 * e2)
                        blow = c * el * el
                        if not act[k] and blow > tough[k]:
                            act[k] = True
                            trel[k] = T
                        if act[k]:
                            still[k] = 0
                            f = min(c * el * dt, .30)
                            V[k, 0] += e0 * f
                            V[k, 1] += e1 * f
                            V[k, 2] += e2 * f
                            tq = min(blow * .010 / max(rad[k], .2), 9.) * dt * 6.
                            O[k, 0] += tq * (.8 + noise3(kk, T, P[k, 0], 1.))
                            O[k, 1] += tq * noise3(T, kk, P[k, 1], 2.)
                            O[k, 2] += tq * noise3(P[k, 2], T, kk, 3.)
            if act[k]:
                V[k, 2] -= G * dt
                d = 1 - .25 * dt - min(area[k] * im[k] * .0018 * np.sqrt(V[k, 0] ** 2 + V[k, 1] ** 2 + V[k, 2] ** 2) * dt, .2)
                for a in range(3):
                    V[k, a] *= d
                    O[k, a] *= 1 - .9 * dt
                    O[k, a] = min(max(O[k, a], -34.), 34.)
        # ---- contacts, two passes
        for it in range(2):
            for k in range(n):
                if not act[k] or still[k] > .45:
                    continue
                for c in range(8):
                    r0 = R[k, 0, 0] * sg[c, 0] * half[k, 0] + R[k, 0, 1] * sg[c, 1] * half[k, 1] + R[k, 0, 2] * sg[c, 2] * half[k, 2]
                    r1 = R[k, 1, 0] * sg[c, 0] * half[k, 0] + R[k, 1, 1] * sg[c, 1] * half[k, 1] + R[k, 1, 2] * sg[c, 2] * half[k, 2]
                    r2 = R[k, 2, 0] * sg[c, 0] * half[k, 0] + R[k, 2, 1] * sg[c, 1] * half[k, 1] + R[k, 2, 2] * sg[c, 2] * half[k, 2]
                    x, y, z = P[k, 0] + r0, P[k, 1] + r1, P[k, 2] + r2
                    h = height(H, hx, hy, hs, x, y)
                    if z < h and h - z < .75:
                        gx = (height(H, hx, hy, hs, x + .12, y) - height(H, hx, hy, hs, x - .12, y)) / .24
                        gy = (height(H, hx, hy, hs, x, y + .12) - height(H, hx, hy, hs, x, y - .12)) / .24
                        if abs(gx) > 1.6 or abs(gy) > 1.6:
                            gx, gy = 0., 0.
                        l = 1 / np.sqrt(gx * gx + gy * gy + 1)
                        impulse(k, P, V, O, R, im, iI, half, r0, r1, r2, -gx * l, -gy * l, l, (h - z) * l, rest[k], mu[k], 0., 0., 0., dt)
                    elif z < h:            # side of the bed or a cabinet: shed outwards
                        V[k, 0] += (.6 if x > 0 else -.6)
                    for b in range(len(boxes)):
                        B = boxes[b]
                        e0, e1, e2 = x - B[0], y - B[1], z - B[2]
                        a0, a1, a2 = B[3] - abs(e0), B[4] - abs(e1), B[5] - abs(e2)
                        if a0 > 0 and a1 > 0 and a2 > 0 and min(a0, a1, a2) < .7:
                            if a2 <= a0 and a2 <= a1:
                                impulse(k, P, V, O, R, im, iI, half, r0, r1, r2, 0., 0., 1. if e2 > 0 else -1., a2, rest[k], mu[k], 0., 0., 0., dt)
                            elif a0 <= a1:
                                impulse(k, P, V, O, R, im, iI, half, r0, r1, r2, 1. if e0 > 0 else -1., 0., 0., a0, rest[k], mu[k], 0., 0., 0., dt)
                            else:
                                impulse(k, P, V, O, R, im, iI, half, r0, r1, r2, 0., 1. if e1 > 0 else -1., 0., a1, rest[k], mu[k], 0., 0., 0., dt)
            # body against body: corners of one inside the box of the other
            for i in range(n):
                for j in range(n):
                    if i == j or not (act[i] or act[j]) or pin[i] >= 2 and pin[j] >= 2 or pin[i] == 3 or pin[j] == 3:
                        continue
                    if (still[i] > .45 or not act[i]) and (still[j] > .45 or not act[j]):
                        continue
                    d0, d1, d2 = P[i, 0] - P[j, 0], P[i, 1] - P[j, 1], P[i, 2] - P[j, 2]
                    if abs(d0) + abs(d1) > 5. or d0 * d0 + d1 * d1 + d2 * d2 > (rad[i] + rad[j]) ** 2:
                        continue
                    for c in range(8):
                        r0 = R[i, 0, 0] * sg[c, 0] * half[i, 0] + R[i, 0, 1] * sg[c, 1] * half[i, 1] + R[i, 0, 2] * sg[c, 2] * half[i, 2]
                        r1 = R[i, 1, 0] * sg[c, 0] * half[i, 0] + R[i, 1, 1] * sg[c, 1] * half[i, 1] + R[i, 1, 2] * sg[c, 2] * half[i, 2]
                        r2 = R[i, 2, 0] * sg[c, 0] * half[i, 0] + R[i, 2, 1] * sg[c, 1] * half[i, 1] + R[i, 2, 2] * sg[c, 2] * half[i, 2]
                        e0, e1, e2 = d0 + r0, d1 + r1, d2 + r2
                        q0 = R[j, 0, 0] * e0 + R[j, 1, 0] * e1 + R[j, 2, 0] * e2
                        q1 = R[j, 0, 1] * e0 + R[j, 1, 1] * e1 + R[j, 2, 1] * e2
                        q2 = R[j, 0, 2] * e0 + R[j, 1, 2] * e1 + R[j, 2, 2] * e2
                        a0, a1, a2 = half[j, 0] - abs(q0), half[j, 1] - abs(q1), half[j, 2] - abs(q2)
                        if a0 <= 0 or a1 <= 0 or a2 <= 0:
                            continue
                        if a2 <= a0 and a2 <= a1:
                            s, ax, pen = (1. if q2 > 0 else -1.), 2, a2
                        elif a0 <= a1:
                            s, ax, pen = (1. if q0 > 0 else -1.), 0, a0
                        else:
                            s, ax, pen = (1. if q1 > 0 else -1.), 1, a1
                        n0, n1, n2 = R[j, 0, ax] * s, R[j, 1, ax] * s, R[j, 2, ax] * s
                        s0, s1, s2 = d0 + r0, d1 + r1, d2 + r2           # lever on j
                        v0 = V[j, 0] + O[j, 1] * s2 - O[j, 2] * s1
                        v1 = V[j, 1] + O[j, 2] * s0 - O[j, 0] * s2
                        v2 = V[j, 2] + O[j, 0] * s1 - O[j, 1] * s0
                        pen = min(pen, .06)
                        if act[i]:
                            f = 1. if not act[j] else im[i] / (im[i] + im[j])
                            jn = impulse(i, P, V, O, R, im, iI, half, r0, r1, r2, n0, n1, n2, pen * f, rest[i], mu[i], v0 * (1 - f) if act[j] else 0., v1 * (1 - f) if act[j] else 0., v2 * (1 - f) if act[j] else 0., dt)
                            if jn > hit[i]:
                                hit[i], htime[i] = jn, T
                            if not act[j]:
                                if pin[j] < 1 and jn > tough[j] * .012:      # knocked loose by debris
                                    act[j] = True
                                    trel[j] = T
                                    V[j, 0] -= n0 * jn * im[j] * .5
                                    V[j, 1] -= n1 * jn * im[j] * .5
                            else:
                                still[j] = 0 if jn > .02 else still[j]
                                V[j, 0] -= n0 * jn * im[j] * f * .9
                                V[j, 1] -= n1 * jn * im[j] * f * .9
                                V[j, 2] -= n2 * jn * im[j] * f * .9
        # ---- the keep-out volume around the baby
        for k in range(n):
            if not act[k] or pin[k] == 3:
                continue
            for m in range(ncap):
                C0, C1 = caps[fi, m], caps[fi + 1, m]
                a0, a1, a2 = C0[0] * (1 - w1) + C1[0] * w1, C0[1] * (1 - w1) + C1[1] * w1, C0[2] * (1 - w1) + C1[2] * w1
                b0, b1, b2 = C0[3] * (1 - w1) + C1[3] * w1 - a0, C0[4] * (1 - w1) + C1[4] * w1 - a1, C0[5] * (1 - w1) + C1[5] * w1 - a2
                t = ((P[k, 0] - a0) * b0 + (P[k, 1] - a1) * b1 + (P[k, 2] - a2) * b2) / (b0 * b0 + b1 * b1 + b2 * b2 + 1e-9)
                t = min(max(t, 0.), 1.)
                d0, d1, d2 = P[k, 0] - a0 - b0 * t, P[k, 1] - a1 - b1 * t, P[k, 2] - a2 - b2 * t
                l = np.sqrt(d0 * d0 + d1 * d1 + d2 * d2) + 1e-9
                d0, d1, d2 = d0 / l, d1 / l, d2 / l
                # support of the box towards the capsule
                sup = 0.
                for a in range(3):
                    sup += abs(R[k, 0, a] * d0 + R[k, 1, a] * d1 + R[k, 2, a] * d2) * half[k, a]
                gap = l - sup - (C0[6] * (1 - t) + C0[7] * t)
                if gap < minsafe[m]:
                    minsafe[m] = gap
                want = .30
                if gap < want:
                    f = (want - gap) / want
                    vn = V[k, 0] * d0 + V[k, 1] * d1 + V[k, 2] * d2
                    if vn < 2.5 * f:
                        a = 2.5 * f - vn
                        V[k, 0] += d0 * a
                        V[k, 1] += d1 * a
                        V[k, 2] += d2 * a
                    if gap < .06:
                        P[k, 0] += d0 * (.06 - gap)
                        P[k, 1] += d1 * (.06 - gap)
                        P[k, 2] += d2 * (.06 - gap)
        # ---- integrate
        for k in range(n):
            if not act[k] or still[k] > .45:
                if act[k] and amp <= .01:
                    V[k] = 0.
                    O[k] = 0.
                    # wake again if support moved away
                    if st % 24 == 0:
                        h = height(H, hx, hy, hs, P[k, 0], P[k, 1])
                        if P[k, 2] - h > rad[k] * 1.15 + .3:
                            still[k] = 0
                continue
            sp = np.sqrt(V[k, 0] ** 2 + V[k, 1] ** 2 + V[k, 2] ** 2)
            lim = 30. if amp <= .01 else 38.
            if sp > lim:
                for a in range(3):
                    V[k, a] *= lim / sp
            e = V[k, 0] ** 2 + V[k, 1] ** 2 + V[k, 2] ** 2 + .15 * (O[k, 0] ** 2 + O[k, 1] ** 2 + O[k, 2] ** 2)
            still[k] = still[k] + dt if e < .55 else max(still[k] - 4 * dt, 0.)
            for a in range(3):
                P[k, a] += V[k, a] * dt
            w, x, y, z = Q[k]
            a, b, c = O[k, 0] * dt * .5, O[k, 1] * dt * .5, O[k, 2] * dt * .5
            q0, q1, q2, q3 = w - a * x - b * y - c * z, x + a * w + b * z - c * y, y + b * w + c * x - a * z, z + c * w + a * y - b * x
            l = 1 / np.sqrt(q0 * q0 + q1 * q1 + q2 * q2 + q3 * q3)
            Q[k, 0], Q[k, 1], Q[k, 2], Q[k, 3] = q0 * l, q1 * l, q2 * l, q3 * l
            q2m(Q[k], R[k])
        if st % every == 0 and nf < len(outP):
            outP[nf] = P
            outQ[nf] = Q
            nf += 1
    return nf
