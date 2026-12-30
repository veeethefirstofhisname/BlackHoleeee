"""Raster UV packer: drops each island into the lowest free gap of a strip, then squares the sheet."""
import numba
import numpy as np


@numba.njit(cache=True)
def _find(occ, py, px, h, w, y0, lim):
    """Lowest, then leftmost spot from row y0 where none of the mask's cells is taken. The mask is a cell list, likeliest clashes first."""
    W, n = occ.shape[1], len(py)
    for y in range(y0, lim - h + 1):
        x = 0
        while x <= W - w:
            hit = -1
            for k in range(n):
                if occ[y + py[k], x + px[k]]:
                    hit = k
                    break
            if hit < 0:
                return y, x
            x += 1
    return -1, -1


def _cells(m):
    """Mask cells ordered so a clash is met early: corners and rim before the middle."""
    y, x = np.nonzero(m)
    h, w = m.shape
    d = np.maximum(np.abs(y - (h - 1) / 2) / max(h, 1), np.abs(x - (w - 1) / 2) / max(w, 1))
    k = np.argsort(-d, kind='stable')
    return y[k].astype(np.int64), x[k].astype(np.int64)


def _raster(tris, res, pad):
    """Conservative coverage mask of triangles given in cell units."""
    lo = np.floor(tris.reshape(-1, 2).min(0)) - pad
    hi = np.ceil(tris.reshape(-1, 2).max(0)) + pad
    w, h = (hi - lo).astype(int) + 1
    m = np.zeros((h, w), dtype=bool)
    # sample edges and interiors densely enough for one-cell coverage
    t = tris - lo
    e = np.stack([t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]], 1)
    n = np.clip(np.ceil(np.abs(e).max((1, 2))).astype(int) + 1, 1, 400)
    for k in np.unique(n):
        s = t[n == k]
        g = np.linspace(0, 1, k + 1)
        a, b = np.meshgrid(g, g, indexing='ij')
        ok = a + b <= 1 + 1e-9
        a, b = a[ok], b[ok]
        p = s[:, 0, None] + a[None, :, None] * (s[:, 1] - s[:, 0])[:, None] + b[None, :, None] * (s[:, 2] - s[:, 0])[:, None]
        q = np.floor(p).astype(int).reshape(-1, 2)
        m[np.clip(q[:, 1], 0, h - 1), np.clip(q[:, 0], 0, w - 1)] = True
    for _ in range(pad):
        g = m.copy()
        g[1:] |= m[:-1]; g[:-1] |= m[1:]; g[:, 1:] |= m[:, :-1]; g[:, :-1] |= m[:, 1:]
        m = g
    return m, lo


def pack(tris, isl, n, cells=420, pad=1, fill=.74):
    while True:
        try:
            return _pack(tris, isl, n, cells, pad, fill)
        except OverflowError:                              # one island is larger than the sheet: shrink everything a little
            fill *= .86


def _pack(tris, isl, n, cells, pad, fill):
    """tris: (T,3,2) uv triangles; isl: island per triangle. Returns per-island (rot, offset), scale."""
    a = tris[:, 1] - tris[:, 0]
    b = tris[:, 2] - tris[:, 0]
    area = np.bincount(isl, np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) / 2, n)
    order_t = np.argsort(isl, kind='stable')
    cut = np.searchsorted(isl[order_t], np.arange(n + 1))
    unit = np.sqrt(area.sum() / fill) / cells              # uv units per cell
    items = []
    for i in range(n):
        t = tris[order_t[cut[i]:cut[i + 1]]] / unit
        if not len(t):
            items.append(None)
            continue
        m, lo = _raster(t, cells, pad)
        items.append((m, lo))
    H = cells * 6
    occ = np.zeros((H, cells), dtype=np.uint8)
    rot = np.zeros(n, dtype=int)
    off = np.zeros((n, 2))
    top = 0
    size = np.array([0 if it is None else max(it[0].shape) * 1000 + it[0].size for it in items])
    order = np.argsort(size)[::-1]
    tiny = [i for i in order if items[i] is not None and max(items[i][0].shape) <= 5]
    skip = set(tiny) if len(tiny) > 400 else set()                 # thousands of crumbs are dropped in bulk afterwards
    seen = {}                                                       # smaller pieces never fit below where an equal one last failed
    for i in order:
        if items[i] is None or i in skip:
            continue
        best = None
        for r in (0, 1):
            m = items[i][0] if r == 0 else np.rot90(items[i][0])
            h, w = m.shape
            if w > cells or h > H:
                continue
            full = m.all()
            y0 = seen.get((h, w), 0) if full else 0
            y, x = _find(occ, *_cells(m), h, w, y0, min(H, top + h + 1))
            if y < 0:
                continue
            if full:
                seen[h, w] = y
            k = (max(top, y + h), y + h, x)
            if best is None or k < best[0]:
                best = (k, r, x, y, m)
        if best is None:
            raise OverflowError('island wider than the sheet')
        _, r, x, y, m = best
        h, w = m.shape
        occ[y:y + h, x:x + w] |= m
        top = max(top, y + h)
        rot[i] = r
        off[i] = x, y
    if skip:
        classes = {}
        for i in tiny:
            h, w = items[i][0].shape
            r = int(h > w)
            classes.setdefault((min(h, w), max(h, w)), []).append((i, r))
        for (h, w), L in sorted(classes.items(), key=lambda q: -q[0][0] * q[0][1]):
            k = 0
            while k < len(L):                                       # every free block on a lattice of this size, lowest rows first
                lim = min(H, max(top, h) // h * h + h * (1 + len(L[k:]) // max(1, cells // w)))
                o = occ[:lim // h * h, :cells // w * w]
                free = np.argwhere(o.reshape(lim // h, h, cells // w, w).max((1, 3)) < .5)
                if not len(free):
                    raise OverflowError('sheet full')
                for (yy, xx), (i, r) in zip(free, L[k:]):
                    occ[yy * h:yy * h + h, xx * w:xx * w + w] = 1
                    rot[i], off[i] = r, (xx * w, yy * h)
                    top = max(top, yy * h + h)
                k += min(len(free), len(L) - k)
    side = max(top, cells)
    use = area.sum() / unit ** 2 / side ** 2
    # next guess for `fill`: what this layout achieved over the rows it really used
    return items, rot, off, unit, side, min(.95, area.sum() / unit ** 2 / (cells * max(top, 1))), use


def apply(uv, isl_of_uv, items, rot, off, unit, side):
    lo = np.array([it[1] if it is not None else (0, 0) for it in items], float)
    width = np.array([it[0].shape[1] if it is not None else 0 for it in items], float)
    i = isl_of_uv
    p = uv / unit - lo[i]
    q = np.stack([p[:, 1], width[i] - p[:, 0]], 1)              # np.rot90: counter-clockwise in image rows
    return (np.where(rot[i][:, None] == 1, q, p) + off[i]) / side
