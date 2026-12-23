"""The baby's head: a fixed-topology sculpt with working eyelids, lips and a set of facial shape keys.

The base form is a smooth distance field. The skin mesh is stitched from three structured patches
(two eyes and a mouth, each a polar grid whose inner ring is the lid or lip margin) and a Delaunay
fill over the rest of the skull. Every expression is a function from the rest positions to posed
positions, so skin, lashes, brows, gums and tongue all move together.

Head space: +X is the baby's left, -Y is forward, +Z is up, the skull radius is about 1.
"""
from math import cos, pi, sin, tau

import numpy as np
from scipy.spatial import Delaunay

from . import sdf
from .geo import A, M, ball, catmull, grid, join, lathe, lerp, ramp, rot, smooth01, tube, unit
from .sdf import smax, smin

EYE = A(.392, -.600, -.075)   # left eyeball centre (mirrored for the right)
RE = .292                    # eyeball radius
RL = RE + .022               # lid outer radius
C0 = A(0, -.05, -.05)        # projection centre of the skull
JAW = A(0, -.02, -.10)       # jaw hinge
MZ = -.500                   # height of the closed mouth
MW = .142                    # half width of the closed mouth
NA, NT = 184, 60             # samples around and across an eye patch
MA, MT = 144, 46             # samples around and across the mouth patch


def head_sdf(p):
    x, y, z = p
    ax = np.abs(x)
    q = (ax, y, z)
    d = sdf.ellipsoid(p, (0, .10, .24), (1.00, 1.04, .98))
    d = smin(d, sdf.ellipsoid(p, (0, -.34, .38), (.80, .60, .60)), .22)        # forehead
    d = smin(d, sdf.ellipsoid(p, (0, -.24, -.26), (.84, .66, .60)), .28)       # face mass
    d = smin(d, sdf.ellipsoid(q, (.500, -.480, -.400), (.425, .420, .375)), .15)  # cheeks
    d = smin(d, sdf.ellipsoid(p, (0, -.610, -.735), (.190, .205, .150)), .15)  # chin
    d = smin(d, sdf.ellipsoid(p, (0, -.24, -.74), (.44, .42, .20)), .16)       # soft double chin
    d = smax(d, -sdf.ellipsoid(q, (.395, -1.080, -.050), (.245, .205, .200)), .16)  # eye sockets
    d = smin(d, sdf.ellipsoid(p, (0, -.800, -.49), (.25, .160, .165)), .13)    # muzzle
    d = smin(d, sdf.capsule(p, (0, -.830, -.02), (0, -.930, -.215), .050, .068), .12)  # bridge
    d = smin(d, sdf.ellipsoid(p, (0, -.968, -.245), (.088, .086, .076)), .06)  # nose tip
    d = smin(d, sdf.ellipsoid(q, (.080, -.918, -.264), (.047, .060, .044)), .05)  # nostril wings
    d = smax(d, -sdf.ellipsoid(q, (.043, -.975, -.318), (.021, .036, .020)), .020)  # nostrils
    d = smax(d, -sdf.capsule(p, (0, -.985, -.355), (0, -.980, -.425), .013, .017), .035)  # philtrum
    d = smax(d, -sdf.ellipsoid(p, (0, -.985, -.638), (.12, .05, .026)), .06)   # fold under the lip
    return d


def _eye(s):
    return EYE * (s, 1, 1)


def _ray(fn, o, d, r0, n=48):
    """March outward from inside the head to the skin."""
    r = np.full(len(d), r0)
    for _ in range(n):
        p = o + d * r[:, None]
        r = np.clip(r - fn((p[:, 0], p[:, 1], p[:, 2])) * .85, r0 * .8, 1.2)
    return r


def eye_dir(th, ph, s):
    """Direction for azimuth th (towards the temple) and elevation ph."""
    return np.stack([s * np.sin(th) * np.cos(ph), -np.cos(th) * np.cos(ph), np.sin(ph)], -1)


TC, TW = .105, .745          # lid corners: centre and half width in azimuth


def _arch(th):
    return np.sqrt(np.clip(1 - ((th - TC) / TW) ** 2, 0, 1))


def lid_line(th, upper, o):
    """Elevation of a lid margin for openness o (0 closed, 1 open)."""
    a = _arch(th)
    corner = -.105 - .07 * (th - TC) / TW
    closed = corner - .235 * a ** 1.6
    if upper:
        op = corner + .650 * a ** .92 + .03 * a * (th - TC) / TW
    else:
        op = corner - .345 * a ** 1.15
    return lerp(closed, op, o)


_A = np.arange(NA) * tau / NA
_TH = TC + TW * np.cos(_A)
_UP = np.sin(_A) >= 0
_BX = np.where(np.cos(_A) > 0, 1.12, .835)
_BY = np.where(np.sin(_A) > 0, .93, .84)
_B = np.stack([_BX * np.sign(np.cos(_A)) * np.abs(np.cos(_A)) ** .92, _BY * np.sign(np.sin(_A)) * np.abs(np.sin(_A)) ** .92], 1)
_T = np.linspace(0, 1, NT) ** 1.18


def skin_field(s):
    e = _eye(s)
    return lambda p: smin(head_sdf(p), sdf.sphere(p, e, RL), .050)


def skin_all(p):
    """The whole skin: the skull with both lid globes swelling under it."""
    return smin(smin(head_sdf(p), sdf.sphere(p, _eye(1), RL), .050), sdf.sphere(p, _eye(-1), RL), .050)


def _nose_line(z):
    """How close to the midline an eye patch may come: clear of the bridge, wider around the nose wings."""
    return .050 + .150 * np.exp(-((z + .235) / .115) ** 2)


def _keep_off_midline(B):
    """Pull the outer ring back so patches never meet on the bridge or ride up the side of the nose."""
    M0 = np.stack([_TH, np.where(_UP, lid_line(_TH, True, 0.), lid_line(_TH, False, 0.))], 1)
    lo, hi = np.zeros(NA), np.ones(NA)
    f = skin_field(1)
    for _ in range(18):
        k = np.where(hi == 1, 1., (lo + hi) / 2) if _ == 0 else (lo + hi) / 2
        q = M0 + (B - M0) * k[:, None]
        d = eye_dir(q[:, 0], q[:, 1], 1)
        p = _eye(1) + d * _ray(f, _eye(1), d, .20)[:, None]
        good = p[:, 0] > _nose_line(p[:, 2])
        lo = np.where(good, k, lo)
        hi = np.where(good, hi, k)
        if _ == 0:
            lo = np.where(good, 1., 0.)
    # shrink to the tightest neighbour, then smooth, so the ring stays an even curve
    from scipy.ndimage import gaussian_filter1d, minimum_filter1d
    k = gaussian_filter1d(minimum_filter1d(lo, 15, mode='wrap'), 4.5, mode='wrap')
    return M0 + (B - M0) * k[:, None]


_B = _keep_off_midline(_B)


def eye_patch(s, o):
    """Positions (NA, NT + 2, 3) of an eye patch; the two extra rings form the wet lid edge."""
    m = np.where(_UP, lid_line(_TH, True, o), lid_line(_TH, False, o))
    M0 = np.stack([_TH, m], 1)
    P = M0[:, None] + (_B - M0)[:, None] * _T[None, :, None]
    th, ph = P[..., 0], P[..., 1]
    d = eye_dir(th, ph, s).reshape(-1, 3)
    e = _eye(s)
    r = _ray(skin_field(s), e, d, .20).reshape(NA, NT)
    up = _UP[:, None]
    gap = ph - m[:, None]
    # crease above the open lid, soft fold when shut, slight pouch under the eye
    # (relief fades out past the corners and before the seam with the rest of the face)
    arch = np.clip(1 - ((th - TC) / (TW * 1.35)) ** 2, 0, 1) ** 2 * (1 - ramp(_T[None], .62, .95))
    r = r - np.where(up, .030 * o * np.exp(-((gap - .135) / .042) ** 2) * arch, 0)
    r = r + np.where(up, .014 * o * np.exp(-((gap - .27) / .10) ** 2) * arch, 0)
    r = r - np.where(up, .007 * (1 - o) * np.exp(-((ph - .40) / .05) ** 2) * arch, 0)
    r = r + np.where(~up, .010 * np.exp(-((gap + .16) / .09) ** 2) * arch, 0)
    # margins ride on the globe, but rise with the skin into the corners, where the lids meet and never part
    corner = 1 - ramp(np.abs(np.sin(_A)), .10, .62)[:, None]
    r = RL + (r - RL) * lerp(ramp(_T[None], .0, .30), 1., corner)
    r = r + .0050 * np.exp(-(_T[None] / .05) ** 2)  # rounded lid rim
    V = e + eye_dir(th, ph, s) * r[..., None]
    dm = eye_dir(M0[:, 0], M0[:, 1], s)
    r1 = e + dm * (RL * .5 + RE * .5)
    r2 = e + dm * (RE + .0015)
    return np.concatenate([r2[:, None], r1[:, None], V], 1)


# ---------------------------------------------------------------- mouth

_MA = np.arange(MA) * tau / MA
KB = 20  # rings across the lip roll


def front_y(x, z):
    """Depth of the face skin at (x, z) seen from the front."""
    p = np.stack([np.broadcast_to(x, np.shape(z)).ravel(), np.full(np.size(z), -1.25), np.ravel(z)], 1)
    for _ in range(70):
        p[:, 1] += head_sdf((p[:, 0], p[:, 1], p[:, 2])) * .8
    return p[:, 1].reshape(np.shape(z))


def mouth_patch():
    """Rest (closed, relaxed) lips: rings from the inner lip over the roll out to the muzzle."""
    c, s = np.cos(_MA), np.sin(_MA)
    up = s >= 0
    x = MW * np.sign(c) * np.abs(c) ** .9
    u = x / MW
    line = MZ + .016 * u ** 2 - .006 * np.exp(-(u / .25) ** 2)
    body = np.abs(s) ** .55
    ru = .0335 * (1 - .24 * np.exp(-(u / .16) ** 2) + .12 * np.exp(-((np.abs(u) - .36) / .2) ** 2))
    rl = .0440 * (1 + .10 * np.exp(-(u / .4) ** 2))
    r = np.where(up, ru, rl) * (.30 + .70 * body)
    n = unit(np.stack([c * .45, s], 1))
    cz = line + np.where(up, 1, -1) * r * .93 * np.abs(s) ** .35
    cx = x + n[:, 0] * r * .6
    yc = front_y(cx, cz) + r * .10
    beta = np.radians(np.linspace(-75, 152, KB))
    P = np.zeros((MA, MT, 3))
    for j, b in enumerate(beta):
        P[:, j, 0] = cx - np.cos(b) * n[:, 0] * r
        P[:, j, 2] = cz - np.cos(b) * n[:, 1] * r
        P[:, j, 1] = yc - np.sin(b) * r
    ring = np.stack([.375 * np.sign(c) * np.abs(c) ** .95, MZ + np.where(up, .150, .205) * s], 1)
    e = P[:, KB - 1]
    for j in range(KB, MT):
        t = (j - KB + 1) / (MT - KB)
        w = t ** 1.25
        xz = e[:, [0, 2]] * (1 - w) + ring * w
        y = front_y(xz[:, 0], xz[:, 1])
        dy = e[:, 1] - front_y(e[:, 0], e[:, 2])
        P[:, j, 0], P[:, j, 2] = xz[:, 0], xz[:, 1]
        P[:, j, 1] = y + dy * np.exp(-(t / .22) ** 1.5)
    return P


# ---------------------------------------------------------------- assembly

def stereo(d):
    return np.stack([d[:, 0] / (1 - d[:, 1]), d[:, 2] / (1 - d[:, 1])], 1)


def in_poly(p, poly):
    return sdf.poly2(p[:, 0], p[:, 1], poly) < 0


def fib(n):
    i = np.arange(n) + .5
    z = 1 - 2 * i / n
    a = pi * (1 + 5 ** .5) * i
    r = np.sqrt(1 - z * z)
    return np.stack([r * np.cos(a), z, r * np.sin(a)], 1)


class Head:
    """Rest geometry plus everything needed to evaluate a pose."""

    def __init__(self, n_front=46000, n_back=6000):
        eyes = {s: eye_patch(s, 0.) for s in (1, -1)}
        mouth = mouth_patch()
        rings = [eyes[1][:, -1], eyes[-1][:, -1], mouth[:, -1]]
        dirs = [unit(r - C0) for r in rings]
        polys = [stereo(d) for d in dirs]
        f, b = fib(n_front), fib(n_back)
        front = np.arccos(np.clip(-f[:, 1], -1, 1))
        backa = np.arccos(np.clip(-b[:, 1], -1, 1))
        lim = radians_mix(f)
        limb = radians_mix(b)
        d = np.concatenate([f[front < lim], b[(backa >= limb) & (backa < 3.05)]])
        uv = stereo(d)
        keep = np.ones(len(d), bool)
        for pl in polys:
            keep &= sdf.poly2(uv[:, 0], uv[:, 1], pl) > .006
        d = d[keep]
        # radial projection of the fill points
        o = C0 + d * 1.6
        for _ in range(70):
            o -= d * (skin_all((o[:, 0], o[:, 1], o[:, 2])) * .85)[:, None]
        fill = o
        alld = np.concatenate([d] + dirs)
        P2 = stereo(alld)
        tri = Delaunay(P2).simplices
        cen = P2[tri].mean(1)
        ok = np.ones(len(tri), bool)
        for pl in polys:
            ok &= ~in_poly(cen, pl)
        a, bb, c = (P2[tri[:, i]] for i in range(3))
        L = np.max([np.linalg.norm(a - bb, axis=1), np.linalg.norm(bb - c, axis=1), np.linalg.norm(c - a, axis=1)], 0)
        ok &= L < 8
        tri = tri[ok]
        cr = (P2[tri[:, 1], 0] - P2[tri[:, 0], 0]) * (P2[tri[:, 2], 1] - P2[tri[:, 0], 1]) - \
             (P2[tri[:, 1], 1] - P2[tri[:, 0], 1]) * (P2[tri[:, 2], 0] - P2[tri[:, 0], 0])
        tri[cr < 0] = tri[cr < 0][:, ::-1]
        nf = len(d)
        self.nf = nf
        self.V0 = [fill, eyes[1].reshape(-1, 3), eyes[-1].reshape(-1, 3), mouth.reshape(-1, 3)]
        ne = NT + 2
        off = np.cumsum([0] + [len(v) for v in self.V0])
        self.off = off
        # remap ring vertices of the Delaunay fill onto the patches
        remap = np.arange(nf + 2 * NA + MA)
        remap[nf:nf + NA] = off[1] + np.arange(NA) * ne + ne - 1
        remap[nf + NA:nf + 2 * NA] = off[2] + np.arange(NA) * ne + ne - 1
        remap[nf + 2 * NA:] = off[3] + np.arange(MA) * MT + MT - 1
        tri = remap[tri]
        q = []
        for k, (na, nt, fl) in enumerate(((NA, ne, False), (NA, ne, True), (MA, MT, False))):
            i, j = np.meshgrid(np.arange(na), np.arange(nt - 1), indexing='ij')
            i, j = i.ravel(), j.ravel()
            i1 = (i + 1) % na
            f4 = np.stack([i * nt + j, i * nt + j + 1, i1 * nt + j + 1, i1 * nt + j], 1) + off[k + 1]
            q.append(f4[:, ::-1] if fl else f4)
        self.tri, self.quad = tri, np.concatenate(q)
        self.rest = np.concatenate(self.V0)
        self.wj = self._jaw_weights()
        self.color = self._paint()

    # -- weights and fields

    def _jaw_weights(self):
        w = jaw_field(self.rest)
        ma = np.repeat(_MA, MT)
        t = np.tile(np.arange(MT), MA)
        s = np.sin(ma)
        lip = np.where(s >= 0, .44 * (1 - np.abs(s) ** .9), .44 + .56 * np.abs(s) ** .8)
        k = smooth01((t - KB + 1) / (MT - KB))
        i = slice(self.off[3], self.off[4])
        w[i] = lip * (1 - k) + w[i] * k
        return w

    def _paint(self):
        """Vertex colour: base skin with blush, lid and lip tints (scene-linear)."""
        P = self.rest
        ax = np.abs(P[:, 0])
        base = np.array([.900, .560, .405])
        c = np.tile(base, (len(P), 1))

        def tint(col, w):
            nonlocal c
            w = np.clip(w, 0, 1)[:, None]
            c = c * (1 - w) + np.array(col) * w
        front = ramp(-P[:, 1], .1, .5)
        g = lambda x, y, z, rx, rz: np.exp(-((ax - x) / rx) ** 2 - ((P[:, 2] - z) / rz) ** 2) * front
        tint([.900, .300, .215], .66 * g(.54, 0, -.38, .24, .20))     # cheeks
        tint([.900, .330, .235], .58 * g(0, 0, -.245, .10, .085))      # nose
        tint([.880, .380, .280], .40 * g(0, 0, -.74, .18, .10))       # chin
        tint([.930, .610, .455], .45 * g(0, 0, .45, .55, .32))        # forehead
        for k, s in ((1, 1), (2, -1)):
            i = slice(self.off[k], self.off[k + 1])
            t = np.tile(np.concatenate([[0, 0], _T]), NA)
            w = np.zeros(len(P))
            w[i] = .42 * np.exp(-(t / .42) ** 2)
            tint([.870, .390, .310], w)
            w[i] = .55 * np.exp(-(t / .035) ** 2)
            tint([.560, .160, .125], w)
        i = slice(self.off[3], self.off[4])
        t = np.tile(np.arange(MT), MA)
        s = np.repeat(np.sin(_MA), MT)
        w = np.zeros(len(P))
        w[i] = .80 * (1 - ramp(t, KB - 6, KB + 3)) * (.55 + .45 * np.abs(s) ** .4)
        tint([.800, .215, .190], w)
        w[i] = .8 * (1 - ramp(t, 0, 6))
        tint([.420, .060, .055], w)
        return c

    # -- posing

    def pose(self, **k):
        """Posed skin positions. Keys: openL, openR and the expression amounts used by deform()."""
        P = self.rest.copy()
        for i, s, key in ((1, 1, 'openL'), (2, -1, 'openR')):
            o = k.get(key, 0.)
            if o:
                P[self.off[i]:self.off[i + 1]] = eye_patch(s, o).reshape(-1, 3)
        return deform(P, self.rest, self.wj, k)

    def mesh(self):
        m = M(self.rest, self.tri, self.quad, 'baby_skin')
        m.attr['skin'] = self.color
        return m


def radians_mix(d):
    """Dense sampling covers the face and falls back to coarse sampling behind the ears."""
    return 1.45 + .15 * d[:, 2]


def jaw_field(P):
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    ax = np.abs(x)
    v = 1 - ramp(z, -.64 + .10 * ramp(ax, .1, .5), -.44 + .20 * ramp(ax, .15, .6))
    side = 1 - ramp(ax, .30, .85)
    back = ramp(-y, -.15, .45)
    under = 1 - .55 * ramp(-z, .74, .95)
    return v * (.35 + .65 * side) * back * under


def _g(P, x, z, rx, rz):
    return np.exp(-((np.abs(P[:, 0]) - x) / rx) ** 2 - ((P[:, 2] - z) / rz) ** 2) * ramp(-P[:, 1], .1, .5)


def deform(P, R, wj, k):
    """Apply expressions to points P whose rest positions are R and whose jaw weight is wj."""
    P = P.copy()
    g = lambda *a: _g(R, *a)
    sx = np.sign(R[:, 0]) * ramp(np.abs(R[:, 0]), 0, .05)

    def add(dx, dy, dz, w):
        P[:, 0] += dx * sx * w
        P[:, 1] += dy * w
        P[:, 2] += dz * w
    v = k.get('browUp', 0)
    if v:
        add(0, .004, .105 * v, g(.38, .27, .30, .16))
        add(0, 0, .045 * v, g(0, .55, .5, .15))
    v = k.get('browSad', 0)   # inner corners up, outer down
    if v:
        add(-.02 * v, -.018 * v, .105 * v, g(.14, .24, .13, .13))
        add(0, 0, -.045 * v, g(.55, .21, .14, .13))
    v = k.get('browDown', 0)
    if v:
        add(-.045 * v, -.020 * v, -.085 * v, g(.25, .24, .20, .13))
    v = k.get('squeeze', 0)   # eyes screwed shut, cheeks bunched
    if v:
        add(-.01 * v, -.050 * v, .085 * v, g(.44, -.34, .26, .13))
        add(-.030 * v, -.012 * v, -.070 * v, g(.33, .21, .26, .12))
        add(0, .022 * v, .012 * v, g(0, .02, .07, .07))
        crow = np.cos(np.arctan2(R[:, 2] + .08, np.abs(R[:, 0]) - .52) * 9) * g(.71, -.08, .09, .13)
        P[:, 1] += .012 * v * crow
    v = k.get('smile', 0)
    if v:
        add(.060 * v, .022 * v, .060 * v, g(.165, MZ, .10, .075))
        add(.018 * v, -.034 * v, .055 * v, g(.48, -.37, .22, .15))
    v = k.get('frown', 0)
    if v:
        add(.030 * v, .010 * v, -.062 * v, g(.165, MZ, .09, .08))
        add(0, -.030 * v, .026 * v, g(0, MZ - .055, .13, .045))
        add(0, -.018 * v, .012 * v, g(0, -.74, .15, .08))
    v = k.get('wide', 0)
    if v:
        add(.095 * v, .035 * v, .010 * v, g(.17, MZ, .12, .16))
        add(.030 * v, -.020 * v, .020 * v, g(.46, -.42, .2, .16))
    v = k.get('pucker', 0)
    if v:
        add(-.050 * v, -.045 * v, 0, g(.14, MZ, .13, .11))
        add(0, -.040 * v, 0, g(0, MZ, .13, .11))
    v = k.get('lipUp', 0)
    if v:
        up = np.clip(1 - wj / .44, 0, 1)     # everything that hangs from the upper lip, inside and out
        add(0, -.010 * v, .065 * v, g(0, MZ + .04, .17, .07) * up)
    v = k.get('puff', 0)
    if v:
        add(.075 * v, -.055 * v, 0, g(.50, -.45, .26, .22))
    v = k.get('nose', 0)      # wrinkled, flared nose
    if v:
        add(.020 * v, -.004 * v, .030 * v, g(.08, -.265, .055, .055))
        add(0, 0, .022 * v, g(0, -.24, .09, .08))
        P[:, 1] += .009 * v * np.cos((R[:, 2] + .04) * 95) * np.exp(-(R[:, 0] / .10) ** 2 - ((R[:, 2] + .04) / .10) ** 2) * ramp(-R[:, 1], .6, .8)
    v = k.get('jaw', 0)       # opening angle in units of 32 degrees
    if v:
        th = np.radians(32) * v * wj
        y, z = P[:, 1] - JAW[1], P[:, 2] - JAW[2]
        c, s = np.cos(th), np.sin(th)
        P[:, 1] = JAW[1] + y * c - z * s
        P[:, 2] = JAW[2] + y * s + z * c
        # corners draw in and cheeks lengthen as the mouth opens
        w = g(.17, MZ - .12 * v, .11, .20)
        add(-.018 * v, .02 * v, 0, w)
        add(-.030 * v, .012 * v, -.030 * v, g(.42, -.42, .2, .22))
    return P


# ---------------------------------------------------------------- features

def eyeball():
    """Sclera with a recessed iris, plus a clear cornea; looks along -Y."""
    ai = .565                                    # iris edge angle
    a = np.linspace(pi, ai, 60)
    sc = np.stack([RE * np.sin(a), RE * np.cos(a)], 1)
    ri, zi = sc[-1]
    prof = np.concatenate([sc, [(ri * .985, zi - .008)]])
    sclera = lathe(prof[::-1] * (1, 1), 96, 'eye_white', cap=False)
    # iris: shallow cone, radial UV for the painted fibres
    k = np.linspace(0, 1, 26)
    n = 128
    ang = np.arange(n) * tau / n
    r = lerp(ri * .985, ri * .40, k)
    z = zi - .008 - .030 * np.sin(k * pi * .5)
    P = np.stack([np.outer(np.cos(ang), r), np.outer(np.sin(ang), r), np.broadcast_to(z, (n, len(z)))], -1)
    iris = grid(P, cu=True, mat='iris')
    pupil = lathe([(ri * .42, z[-1] + .001), (ri * .40, z[-1] - .03), (0, z[-1] - .035)], 64, 'pupil', cap=False)
    # cornea: a cap with a tighter radius blended into the globe
    t = np.linspace(0, 1, 30)
    rc = t * ri * 1.03
    zc = np.sqrt(np.maximum(RE ** 2 - rc ** 2, 0)) + .0004 + .0135 * (1 - t ** 2) ** 1.6
    cornea = lathe(np.stack([rc, zc], 1)[::-1], 96, 'cornea', cap=False)
    m = join([sclera, iris, pupil, cornea])
    # orient every shell outward, then turn +Z to -Y
    return fix_out(m).rx(pi / 2)


def fix_out(m):
    """Flip faces whose normal points towards the axis origin."""
    for f, uv in (('t', 'tuv'), ('q', 'quv')):
        F = getattr(m, f)
        if not len(F):
            continue
        a, b, c = m.v[F[:, 0]], m.v[F[:, 1]], m.v[F[:, 2]]
        n = np.cross(b - a, c - a)
        cen = m.v[F].mean(1)
        fl = (n * cen).sum(1) < 0
        G, U = F.copy(), getattr(m, uv).copy()
        G[fl], U[fl] = F[fl][:, ::-1], getattr(m, uv)[fl][:, ::-1]
        setattr(m, f, G)
        setattr(m, uv, U)
    return m


def lash_specs(seed=4):
    """(side, azimuth, upper, length, sweep, random) for each eyelash."""
    rng = np.random.default_rng(seed)
    out = []
    for s in (1, -1):
        for up, n in ((True, 46), (False, 22)):
            for i in range(n):
                u = (i + .5) / n * 2 - 1 + rng.uniform(-.3, .3) / n
                th = TC + TW * u * .965
                if u < (-.84 if up else -.5) or u > .90:     # none in the corners, where the skin folds over the roots
                    continue
                L = (.068 + .046 * ramp(u, -.5, .85)) * (1 if up else .42) * rng.uniform(.84, 1.12)
                out.append((s, th, up, L, u, rng.uniform(-1, 1)))
    return out


def lashes(o, specs, sides=5, seg=7, thick=.0036):
    """Lash geometry for lid openness o = (left, right). Topology is the same for every pose."""
    ms = []
    for (s, th, up, L, u, j) in specs:
        op = o[0] if s > 0 else o[1]
        ph = lid_line(np.array([th]), up, op)[0]
        d = eye_dir(th, ph, s)
        root = _eye(s) + d * (RL + .003)
        tang = eye_dir(th, ph + (-.05 if up else -.05), s) - d
        down = unit(tang)
        side = unit(np.cross(d, down)) * s
        t = np.linspace(0, 1, seg)[:, None]
        fan = (u * .55 + j * .08)
        if up:   # sweep forward and down when shut, up and out when open
            curl = lerp(.25, -1.15, op)
            fwd = lerp(.62, .85, op)
            dirn = unit(d * fwd + down * lerp(.80, -.10, op) - side * 0 + _side(s) * fan * .8)
            path = root + dirn * L * t + unit(-down) * (L * .42 * (-curl)) * t ** 2 * (1 if op > .5 else 1)
        else:
            dirn = unit(d * .75 + down * .7 + _side(s) * fan * .7)
            path = root + dirn * L * t + down * L * -.12 * t ** 2
        r = thick * (1 if up else .62) * (1 - t[:, 0] ** 1.6 * .93)
        ms.append(tube(path, r, sides, 'lash', round_caps=False, up=(.3, .2, 1)))
    return join(ms)


def _side(s):
    return A(s, .25, 0)


def surface_point(x, z, off=0.):
    y = front_y(np.atleast_1d(x), np.atleast_1d(z))
    return np.column_stack([np.atleast_1d(x), y - off, np.atleast_1d(z)])


def brows(seed=5, n=210):
    """Soft short hairs along an arc above each eye."""
    rng = np.random.default_rng(seed)
    ms = []
    for s in (1, -1):
        for i in range(n):
            u = rng.random() ** .9
            w = (1 - .72 * u ** 1.4) * (.55 + .45 * ramp(u, 0, .12))
            x = .205 + .40 * u
            z = .272 + .080 * np.sin(u * pi * .78 + .25) - .035 * u + rng.normal(0, .016) * w
            a = lerp(1.05, -.32, u ** .7) + rng.normal(0, .12)
            L = (.085 - .02 * u) * rng.uniform(.75, 1.1)
            xs = x + np.linspace(0, 1, 4) * L * cos(a)
            zs = z + np.linspace(0, 1, 4) * L * sin(a) - .012 * np.linspace(0, 1, 4) ** 2
            p = surface_point(xs * s, zs)
            p[:, 1] -= .003 + .006 * np.sin(np.linspace(0, 1, 4) * pi * .8)
            ms.append(tube(p, .0042 * np.array([.7, 1, .7, .12]), 3, 'brow', round_caps=False))
    return join(ms)


def ear():
    """Left ear (+X side) in head space."""
    def f(p):
        x, y, z = p
        c, s = cos(.50), sin(.50)
        u, w = (x - .945) * c + (y - .10) * s, -(x - .945) * s + (y - .10) * c  # flare outwards
        t = .16
        w, zz = w * cos(t) - (z + .04) * sin(t), w * sin(t) + (z + .04) * cos(t)
        q = (u, w, zz)
        d = sdf.ellipsoid(q, (.0, .0, .02), (.070, .175, .225))
        d = smin(d, sdf.ellipsoid(q, (.0, -.045, -.185), (.050, .080, .075)), .05)
        d = smax(d, -sdf.ellipsoid(q, (.085, -.01, .035), (.070, .118, .160)), .030)
        ringd = sdf.ellipsoid(q, (.018, .035, .04), (.030, .070, .105))
        d = smin(d, ringd, .035)
        d = smax(d, -sdf.ellipsoid(q, (.070, -.075, -.01), (.055, .040, .060)), .03)
        return d
    m = sdf.polygonise(f, (.80, -.16, -.34), (1.16, .36, .26), .011, 'baby_skin')
    k = np.exp(-((m.v[:, 0] - 1.02) / .08) ** 2)[:, None]
    m.attr['skin'] = np.array([.900, .520, .375]) * (1 - .5 * k) + np.array([.90, .32, .23]) * .5 * k
    return m


def mouth_inside():
    """Cavity, gums, two milk teeth and a tongue, with jaw weights stored as an attribute."""
    ms = []
    c, s = np.cos(_MA), np.sin(_MA)
    lip = mouth_patch()[:, 0]
    rings = []
    for t in np.linspace(0, 1, 12):
        grow = 1 + .55 * np.sin(min(t * 1.6, 1) * pi / 2)
        ctr = A(0, lip[:, 1].mean() + .52 * t, MZ - .02 * t)
        shrink = np.sqrt(max(1 - max(t - .55, 0) ** 2 / .2025, 0))
        r = np.stack([lip[:, 0] * grow * shrink, np.full(MA, 0.), np.sign(s) * np.abs(s) ** .7 * (.004 + .075 * np.sin(t * pi) ** .7) * (1 if t else 0)], 1)
        rings.append(ctr + r if t else lip)
    P = np.stack(rings, 1)
    m = grid(P, cu=True, mat='mouth')
    w = np.repeat(np.where(s >= 0, .44 * (1 - np.abs(s) ** .9), .44 + .56 * np.abs(s) ** .8), 12)
    m.attr['jaw'] = w
    ms.append(m)
    a = np.linspace(pi * 1.08, pi * 1.92, 24)
    for up in (1, 0):
        g = np.stack([.185 * np.cos(a), (-.565 if up else -.60) + .235 * np.sin(a), np.full(24, MZ + (.098 if up else -.055))], 1)
        t = tube(g, .034 if up else .040, 14, 'gum', up=(0, 0, 1))
        t = t.at(0, 0, 0)
        t.attr['jaw'] = np.full(len(t.v), 0. if up else 1.)
        ms.append(t)
    for x in (-.031, .031):
        t = ball(1, 18, 'tooth', sz=(.027, .017, .040)).at(x, -.822, MZ - .020)
        t.attr['jaw'] = np.ones(len(t.v))
        ms.append(t)
    t = np.linspace(0, 1, 22)
    path = np.stack([np.zeros(22), lerp(-.30, -.760, t), MZ - .085 + .050 * np.sin(t * pi * .85)], 1)
    b = 20
    ang = np.arange(b) * tau / b
    wd = .118 * np.sqrt(np.clip(1 - (np.clip(t - .55, 0, 1) / .46) ** 2.4, .0005, 1))
    P = path[:, None] + np.stack([np.cos(ang) * wd[:, None], 0 * wd[:, None] * ang, np.sin(ang) * .40 * wd[:, None] - .012 * np.exp(-(np.cos(ang) / .25) ** 2) * (np.sin(ang) > 0)], -1)
    g = grid(P, cv=True, mat='tongue')
    g.attr['jaw'] = np.full(len(g.v), .93)
    ms.append(fix_side(g, path.mean(0)))
    return join(ms)


def fix_side(m, c):
    a, b, d = m.v[m.q[:, 0]], m.v[m.q[:, 1]], m.v[m.q[:, 2]]
    if (np.cross(b - a, d - a) * (m.v[m.q].mean(1) - c)).sum() < 0:
        m.q, m.quv = m.q[:, ::-1], m.quv[:, ::-1]
    return m


def hair(seed=7, n=13000, seg=9):
    """Fine baby hair: strands comb out from a crown whorl, clump, and lift into a tuft on top.

    Returns strand points (n, seg, 3), radii (n, seg) and a per-strand random value.
    """
    rng = np.random.default_rng(seed)
    d = fib(40000)
    d = d[rng.permutation(len(d))]
    crown = unit(A(.12, .52, .84))
    az = np.arctan2(d[:, 0], -d[:, 1])
    # hairline: high over the forehead, dipping behind the ears
    line = np.interp(np.abs(az), [0, .45, .95, 1.35, 1.75, 2.3, pi], [.80, .75, .57, .28, .12, -.28, -.42])
    line = line + .03 * np.sin(az * 9) + rng.normal(0, .035, len(d))
    ok = d[:, 2] > line
    d = d[ok][:n]
    n = len(d)
    # clumps
    nc = 900
    cl = d[rng.integers(0, n, nc)]
    ci = np.argmax(d @ cl.T, 1)
    o = C0 + d * 1.6
    for _ in range(60):
        o -= d * (head_sdf((o[:, 0], o[:, 1], o[:, 2])) * .85)[:, None]

    def flow(p, nr):
        r = unit(p - C0)
        t = crown - r * (r @ crown)[:, None]
        away = -unit(t)
        swirl = np.cross(r, away)
        v = away + .55 * swirl
        fr = ramp(-r[:, 1], .25, .75)[:, None]
        v = v + A(.55, 0, .25) * fr    # wisps swept to the baby's left
        return unit(v - r * (v * r).sum(1, keepdims=True))
    nrm = unit(o - C0)
    L = (.20 + .12 * rng.random(n)) * (1 - .40 * ramp(-d[:, 2], -.25, .35)) * (.85 + .15 * ramp(-d[:, 1], -.2, .8))
    tuft = np.exp(-(np.arccos(np.clip(d @ unit(A(.03, -.18, .98)), -1, 1)) / .27) ** 2)
    L = L * (1 + 1.55 * tuft)
    clr = rng.normal(0, 1, (nc, 3))
    P = np.zeros((n, seg, 3))
    P[:, 0] = o - nrm * .012
    v = unit(flow(o, None) * .75 + nrm * (.62 + 1.1 * tuft[:, None]) + clr[ci] * .13 + rng.normal(0, .10, (n, 3)))
    p = P[:, 0].copy()
    for j in range(1, seg):
        t = j / (seg - 1)
        want = flow(p, None)
        grav = A(0, 0, -.16) * (1 - tuft[:, None])
        curl = np.cross(unit(p - C0), v) * (tuft[:, None] * .60)
        v = unit(v * .74 + want * (.32 - .12 * tuft[:, None]) + grav * t + curl * t + A(0, -.30, .10) * tuft[:, None] * t)
        p = p + v * (L / (seg - 1))[:, None]
        # keep strands just off the scalp
        dd = head_sdf((p[:, 0], p[:, 1], p[:, 2]))
        lift = .012 + .055 * t * (1 - .5 * t)
        r = unit(p - C0)
        p = p + r * np.maximum(lift - dd, 0)[:, None]
        P[:, j] = p
    # draw strands towards their clump guide
    guide = np.zeros((nc, seg, 3))
    cnt = np.bincount(ci, minlength=nc)
    for k in range(3):
        for j in range(seg):
            guide[:, j, k] = np.bincount(ci, P[:, j, k], nc) / np.maximum(cnt, 1)
    t = np.linspace(0, 1, seg)[None, :, None]
    P = lerp(P, guide[ci], .50 * t ** 1.4)
    R = .0043 * (1 - np.linspace(0, 1, seg) ** 2.2 * .90)[None] * rng.uniform(.75, 1.2, (n, 1))
    return P, R, np.clip(.5 + .16 * clr[ci, 0] + rng.normal(0, .10, n), 0, 1)


KEYS = dict(
    openL1=dict(openL=.34), openL2=dict(openL=.68), openL3=dict(openL=1.), openL4=dict(openL=1.16),
    openR1=dict(openR=.34), openR2=dict(openR=.68), openR3=dict(openR=1.), openR4=dict(openR=1.16),
    jaw1=dict(jaw=.5), jaw2=dict(jaw=1.), browUp=dict(browUp=1), browSad=dict(browSad=1), browDown=dict(browDown=1),
    squeeze=dict(squeeze=1), smile=dict(smile=1), frown=dict(frown=1), wide=dict(wide=1), pucker=dict(pucker=1),
    lipUp=dict(lipUp=1), puff=dict(puff=1), nose=dict(nose=1))
