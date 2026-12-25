"""a part of a large picture as a part of the picture half as wide: light is averaged, distance and object numbers are taken from one of the four points.
args: part4k.exr out.exr"""
import sys,numpy as np,OpenEXR
d={}
for q in OpenEXR.File(sys.argv[1],separate_channels=True).parts: d.update({k:v.pixels for k,v in q.channels.items()})
o={}
for k,v in d.items():
    h,w=v.shape; h-=h%2; v=v[v.shape[0]-h:]                                              # counted from the bottom, as the renderer does
    if 'Depth' in k or 'Index' in k: o[k]=np.ascontiguousarray(v[1::2,1::2])
    else: a=v.astype(np.float32); o[k]=((a[::2,::2]+a[1::2,::2]+a[::2,1::2]+a[1::2,1::2])/4).astype(v.dtype)
n=(len(o),next(iter(o.values())).shape); OpenEXR.File({'compression':OpenEXR.ZIP_COMPRESSION,'type':OpenEXR.scanlineimage},o).write(sys.argv[2]); print(sys.argv[2],'channels and size',n)
