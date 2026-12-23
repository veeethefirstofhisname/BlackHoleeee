"""the denoiser that comes with Blender, used straight from numpy: clean(img, hdr) for one or three channels"""
import ctypes as C, numpy as np, os
_L=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/blender-5.2.6-linux-x64/lib/'
_o=None
def _lib():
    global _o
    if _o: return _o
    f=sorted(q for q in os.listdir(_L) if q.startswith('libOpenImageDenoise.so'))[-1]
    for q in sorted(os.listdir(_L)):
        if q.startswith('libtbb.so'): C.CDLL(_L+q,mode=C.RTLD_GLOBAL)
    l=C.CDLL(_L+f,mode=C.RTLD_GLOBAL); V,S,I=C.c_void_p,C.c_char_p,C.c_int; Z=C.c_size_t
    for n,r,a in(('oidnNewDevice',V,[I]),('oidnCommitDevice',None,[V]),('oidnSetDeviceInt',None,[V,S,I]),('oidnNewFilter',V,[V,S]),('oidnSetSharedFilterImage',None,[V,S,V,I,Z,Z,Z,Z,Z]),('oidnSetFilterBool',None,[V,S,C.c_bool]),('oidnCommitFilter',None,[V]),('oidnExecuteFilter',None,[V]),('oidnReleaseFilter',None,[V]),('oidnGetDeviceError',I,[V,C.POINTER(S)])): q=getattr(l,n); q.restype,q.argtypes=r,a
    d=l.oidnNewDevice(1); l.oidnSetDeviceInt(d,b'numThreads',int(os.environ.get('OIDN_T','2'))); l.oidnCommitDevice(d); _o=(l,d); return _o
def clean(im,hdr=False,quality=None):
    l,d=_lib(); one=im.ndim==2; A=np.ascontiguousarray(np.repeat(im[...,None],3,-1) if one else im,np.float32); O=np.empty_like(A); h,w=A.shape[:2]; f=l.oidnNewFilter(d,b'RT')
    for n,q in((b'color',A),(b'output',O)): l.oidnSetSharedFilterImage(f,n,q.ctypes.data,3,w,h,0,0,0)
    l.oidnSetFilterBool(f,b'hdr',hdr); l.oidnCommitFilter(f); l.oidnExecuteFilter(f); e=C.c_char_p(); k=l.oidnGetDeviceError(d,C.byref(e)); l.oidnReleaseFilter(f)
    if k: raise RuntimeError(e.value)
    return O[...,0] if one else O
if __name__=='__main__':
    import time; g=np.random.default_rng(1); a=np.zeros((500,500),np.float32); a[:,250:]=.8; b=np.clip(a+g.normal(0,.1,a.shape),0,1).astype(np.float32); t=time.time(); o=clean(b); print('noise before',np.abs(b-a).mean(),'after',np.abs(o-a).mean(),round(time.time()-t,2),'s'); t=time.time(); clean(b); print(round(time.time()-t,2),'s')
