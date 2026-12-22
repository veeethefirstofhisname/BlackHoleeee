"""turns the finished strips of a picture planned in n parts into strips of the same picture planned in 2n parts. args: out/name.exr n"""
import sys,os,numpy as np,OpenEXR
p,n=sys.argv[1],int(sys.argv[2]); ov=32; H=2148; hd={'compression':OpenEXR.ZIP_COMPRESSION,'type':OpenEXR.scanlineimage}; T=[]
for i in range(n):
    f=p[:-4]+f'_s{i}.exr'
    if not os.path.exists(f): continue
    e=OpenEXR.File(f,separate_channels=True); d={}
    for q in e.parts: d.update({k:np.array(v.pixels) for k,v in q.channels.items()})
    a0=max(H*i//n-(ov if i else 0),0); h=d[list(d)[0]].shape[0]; assert h==min(H*(i+1)//n+ov,H)-a0,(h,a0)
    for j in(2*i,2*i+1):
        a,b=max(H*j//(2*n)-ov,0),min(H*(j+1)//(2*n)+ov,H); g=p[:-4]+f'_t{j}.exr'; OpenEXR.File(dict(hd),{k:np.ascontiguousarray(v[a-a0:b-a0]) for k,v in d.items()}).write(g); T.append((g,p[:-4]+f'_s{j}.exr',a,b))
    os.remove(f)
for g,o,a,b in T: os.rename(g,o); print('strip',o.split('/')[-1],'rows',a,b)
