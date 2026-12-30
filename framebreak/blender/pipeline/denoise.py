"""Intel Open Image Denoise on a baked sheet, guided by its colour and normal passes (pip install oidn)."""
import ctypes

import numpy as np
import oidn


def denoise(color, albedo=None, normal=None):
    lib = getattr(oidn, '__lib_oidn')
    lib.oidnSetFilter1b.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_bool]
    lib.oidnSetFilter1b.restype = None
    h, w = color.shape[:2]
    dev = oidn.NewDevice()
    oidn.CommitDevice(dev)
    f = oidn.NewFilter(dev, 'RT')
    c = np.ascontiguousarray(color[..., :3], np.float32)
    out = np.zeros_like(c)
    keep = [c, out]
    oidn.SetSharedFilterImage(f, 'color', c, oidn.FORMAT_FLOAT3, w, h)
    for name, a in (('albedo', albedo), ('normal', normal)):
        if a is not None:
            a = np.ascontiguousarray(a[..., :3], np.float32)
            keep.append(a)
            oidn.SetSharedFilterImage(f, name, a, oidn.FORMAT_FLOAT3, w, h)
    oidn.SetSharedFilterImage(f, 'output', out, oidn.FORMAT_FLOAT3, w, h)
    lib.oidnSetFilter1b(f, b'hdr', True)
    oidn.CommitFilter(f)
    oidn.ExecuteFilter(f)
    if err := oidn.GetDeviceError(dev):
        raise RuntimeError(f'oidn error {err}')
    oidn.ReleaseFilter(f)
    oidn.ReleaseDevice(dev)
    return out
