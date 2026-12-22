"""Content-addressed cache for generated meshes, keyed by the source code that produced them."""
import hashlib
import inspect
import os

import numpy as np

from . import geo

ROOT = os.path.join(os.environ.get('DWB_BUILD', os.path.join(os.path.dirname(os.path.dirname(__file__)), 'build')), 'cache')


def _key(name, deps):
    h = hashlib.sha1(name.encode())
    for d in deps:
        if hasattr(d, '__file__'):
            h.update(open(d.__file__, 'rb').read())
        elif callable(d):
            h.update(inspect.getsource(d).encode())
        else:
            h.update(repr(d).encode())
    return h.hexdigest()[:16]


def mesh(name, deps, fn):
    """Return fn() (an M, or a dict of them), reusing the cached copy when the inputs are unchanged."""
    os.makedirs(ROOT, exist_ok=True)
    path = os.path.join(ROOT, f'{name}-{_key(name, deps)}.npz')
    if os.path.exists(path):
        return _load(path)
    r = fn()
    _store(path, r)
    return r


def _store(path, r):
    d = {}
    for k, m in (r.items() if isinstance(r, dict) else [('', r)]):
        if isinstance(m, geo.M):
            d.update({f'{k}|v': m.v.astype(np.float32), f'{k}|t': m.t.astype(np.int32), f'{k}|q': m.q.astype(np.int32),
                      f'{k}|tuv': m.tuv.astype(np.float32), f'{k}|quv': m.quv.astype(np.float32),
                      f'{k}|tm': np.array([geo.mat_name(i) for i in m.tm]) if len(m.tm) else np.array([], 'U1'),
                      f'{k}|qm': np.array([geo.mat_name(i) for i in m.qm]) if len(m.qm) else np.array([], 'U1')})
            if m.n is not None:
                d[f'{k}|n'] = m.n.astype(np.float32)
            for a, v in m.attr.items():
                d[f'{k}|attr:{a}'] = v.astype(np.float32)
        else:
            d[f'{k}|raw'] = np.asarray(m)
    d['dict'] = np.array(isinstance(r, dict))
    tmp = path + f'.{os.getpid()}.tmp.npz'
    np.savez(tmp, **d)
    os.replace(tmp, path)


def _ids(names):
    if not len(names):
        return np.zeros(0, int)
    u, inv = np.unique(names, return_inverse=True)
    return np.array([geo.mid(str(x)) for x in u])[inv.ravel()]


def _load(path):
    z = np.load(path)
    out = {}
    for f in z.files:
        if '|' not in f:
            continue
        k, a = f.split('|', 1)
        if a == 'raw':
            out[k] = z[f]
            continue
        m = out.setdefault(k, geo.M())
        if a.startswith('attr:'):
            m.attr[a[5:]] = z[f].astype(float)
        elif a in ('tm', 'qm'):
            setattr(m, a, _ids(z[f]))
        else:
            v = z[f]
            setattr(m, a, v.astype(int) if a in 'tq' else v.astype(float))
    return out if bool(z['dict']) else out['']


def warm(jobs):
    """Fill missing cache entries in parallel worker processes. jobs are zero-argument callables."""
    import multiprocessing as mp
    ps = [mp.get_context('fork').Process(target=j) for j in jobs]
    for p in ps:
        p.start()
    for p in ps:
        p.join()
