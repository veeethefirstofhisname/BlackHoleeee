"""Raster UV packer: drops each island into the lowest free gap of a strip, then squares the sheet."""
import numpy as np
from scipy.signal import oaconvolve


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
    occ = np.zeros((H, cells), dtype=np.float32)
    rot = np.zeros(n, dtype=int)
    off = np.zeros((n, 2))
    top = 0
    size = [0 if it is None else max(it[0].shape) * 1000 + it[0].size for it in items]
    for i in np.argsort(size)[::-1]:
        if items[i] is None:
            continue
        best = None
        for r in (0, 1):
            m = items[i][0] if r == 0 else np.rot90(items[i][0])
            h, w = m.shape
            if w > cells or h > H:
                continue
            lim = max(h, min(H, top + h + 1))
            o = occ[:lim]
            if m.mean() > .82 or m.size < 60:
                s = np.pad(o.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
                c = s[h:, w:] - s[:-h, w:] - s[h:, :-w] + s[:-h, :-w]
            else:
                c = oaconvolve(o, m[::-1, ::-1].astype(np.float32), mode='valid')
            free = c < .5
            rows = np.nonzero(free.any(1))[0]
            if not len(rows):
                continue
            y = rows[0]
            x = int(np.argmax(free[y]))
            k = (max(top, y + h), y + h, x)
            if best is None or k < best[0]:
                best = (k, r, x, y, m)
        if best is None:
            raise OverflowError('island wider than the sheet')
        _, r, x, y, m = best
        h, w = m.shape
        occ[y:y + h, x:x + w] += m
        top = max(top, y + h)
        rot[i] = r
        off[i] = x, y
    side = max(top, cells)
    use = area.sum() / unit ** 2 / side ** 2
    # next guess for `fill`: what this layout achieved over the rows it really used
    return items, rot, off, unit, side, min(.95, area.sum() / unit ** 2 / (cells * max(top, 1))), use


def apply(uv, isl_of_uv, items, rot, off, unit, side):
    out = np.empty_like(uv)
    for i, it in enumerate(items):
        if it is None:
            continue
        s = isl_of_uv == i
        if not s.any():
            continue
        m, lo = it
        p = uv[s] / unit - lo
        if rot[i]:                       # np.rot90 (counter-clockwise in image rows)
            p = np.stack([p[:, 1], m.shape[1] - p[:, 0]], 1)
        out[s] = (p + off[i]) / side
    return out
