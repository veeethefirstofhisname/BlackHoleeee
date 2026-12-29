"""relief.py WHO …: does a garment show small round bumps at the chest that come from the body below? Only numbers: the front of the clothes as a map of heights (raw data), without everything wider than 5 cm; the strongest pair of small round hills left and right of the middle, in mm, beside what the rest of the chest has"""
import sys,os,json,numpy as np; sys.dont_write_bytecode=True
from scipy.ndimage import gaussian_filter as G
from numba import njit
B='/tmp/claude-0/s/952884577171/scratchpad/b3d/out/'; h=.002
@njit(cache=True)
def paint(v,f,x0,z0,M,N):
    for t in range(len(f)):
        a,b,c=v[f[t,0]],v[f[t,1]],v[f[t,2]]; d=(b[0]-a[0])*(c[2]-a[2])-(c[0]-a[0])*(b[2]-a[2])
        if abs(d)<1e-14: continue
        i0=max(int((min(a[0],b[0],c[0])-x0)/h),0); i1=min(int((max(a[0],b[0],c[0])-x0)/h)+1,N-1); j0=max(int((min(a[2],b[2],c[2])-z0)/h),0); j1=min(int((max(a[2],b[2],c[2])-z0)/h)+1,M.shape[0]-1)
        for j in range(j0,j1+1):
            for i in range(i0,i1+1):
                x=x0+i*h; z=z0+j*h; u=((x-a[0])*(c[2]-a[2])-(c[0]-a[0])*(z-a[2]))/d; w=((b[0]-a[0])*(z-a[2])-(x-a[0])*(b[2]-a[2]))/d
                if u>=-1e-6 and w>=-1e-6 and u+w<=1+1e-6:
                    y=a[1]+u*(b[1]-a[1])+w*(c[1]-a[1])
                    if y>M[j,i]: M[j,i]=y
for w in sys.argv[1:]:
    R=B+'raw21/%s/'%w; R=R if os.path.exists(R+'raw.npz') else B+'fg_%s/'%w
    if not os.path.exists(R+'raw.npz'): print(w,'no raw data'); continue
    J=json.load(open(R+'raw.json')); Z=np.load(R+'raw.npz'); K=[k for k in J['slots'] if k.startswith('cloth')]; V=[(Z[k+'|v'].astype(float),Z[k+'|lv'][Z[k+'|tl']]) for k in K]; top=max(v[:,2].max() for v,_ in V); jo=J.get('joints') or {}; zs=None
    for k,q in jo.items():
        if 'upperarm01' in k or 'upperarm_l' in k: zs=(q[0] if isinstance(q[0],list) else q)[2]
    zs=zs or top-.09; x0,z0=-.17,zs-.30; N,Mz=171,136; M=np.full((Mz,N),-9.); [paint(v,f.astype(np.int64),x0,z0,M,N) for v,f in V]; ok=M>-5; y=np.where(ok,M,0.); s0=.045/h; lo=G(y,s0)/np.maximum(G(ok.astype(float),s0),1e-6); d=np.where(ok,M-lo,0.)*1000; xg=np.abs(x0+np.arange(N)*h); zg=z0+np.arange(Mz)*h; a=(xg[None]>.095)&(xg[None]<.148)&(zg[:,None]<zs-.125)&(zg[:,None]>zs-.190); rest=(xg[None]<.148)&(zg[:,None]<zs-.10)&(zg[:,None]>zs-.26)&~a; out=[]
    for sg in(.005,.008,.012):
        r=G(d,sg/h); xx=np.gradient(np.gradient(r,axis=1),axis=1)*(sg/h)**2; zz=np.gradient(np.gradient(r,axis=0),axis=0)*(sg/h)**2; b=G(np.maximum(np.minimum(-xx,-zz),0),1.); m=np.sqrt(b*b[:,::-1]); g=np.where(a,m,0); j,i=np.unravel_index(g.argmax(),g.shape); one=np.where(a,b,0).max(); out.append('%d mm: pair %.2f one %.2f (rest %.2f) at %.3f,%.3f'%(round(sg*1000),g.max(),one,np.percentile(b[rest],99),xg[i],zs-zg[j]))
    if os.environ.get('MAP'):
        for sd in(1,-1):
            r=G(d,.003/h); jj=((zs-(.165+np.arange(-.036,.037,.006))[::1])-z0)/h; ii=((sd*.125+np.arange(-.036,.037,.006))-x0)/h; print(w,'side',sd,'heights in tenths of a millimetre, every 6 mm around x %.3f, .165 below the shoulder'%(sd*.125)); [print('   '+' '.join('%4d'%round(10*r[min(max(int(round(j)),0),Mz-1),min(max(int(round(i)),0),N-1)]) for i in ii)) for j in jj]
    print('%-11s '%w+' | '.join(out))
