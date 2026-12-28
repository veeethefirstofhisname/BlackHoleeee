"""roads as the ground knows them, and what stands beside them: used to find free places. The result of ways() is kept in b3d/geo/st_signs_ways.npz (delete it after roads were changed)"""
from st_lib import *
from scipy.spatial import cKDTree
CACHE=B+'geo/st_signs_ways.npz'; ROADS=('gorge','forest','ridge','east','west','hill','station')
def ways():
    if not os.path.exists(CACHE):
        from roads import height; from ground import Net,base2; N=Net(base2()); H_=height(); q={}
        for n in ROADS:
            l=N.ways[n]; k=np.unique(np.searchsorted(l.s,np.arange(0,l.s[-1],1.))); k=k[k<len(l.s)]; R=l.right()[k]; P=l.P[k]; q[n+'_s']=l.s[k]; q[n+'_P']=P; q[n+'_R']=R; q[n+'_k']=np.gradient(np.unwrap(np.arctan2(l.t[k][:,1],l.t[k][:,0])))
            q[n+'_hw']=np.stack([l.hw[k]+l.ext[j][k] for j in(0,1)]); br=l.bridge[k].astype(bool) if hasattr(l,'bridge') else np.zeros(len(k),bool); q[n+'_br']=br; q[n+'_wall']=l.wall[:,k]
            O=np.r_[0.,.3,.6,.9,1.2,1.6,2.1,2.7,3.5,4.5,6.]; Z=np.zeros((2,len(k),len(O)))
            for j,sg in((0,1.),(1,-1.)): X=P[:,None,:2]+R[:,None]*sg*(q[n+'_hw'][j][:,None]+O[None])[...,None]; Z[j]=H_(X[...,0].ravel(),X[...,1].ravel()).reshape(len(k),-1)
            q[n+'_z']=Z; q[n+'_o']=O
        np.savez(CACHE,**q)
    return np.load(CACHE)
def tree(name,pat):
    q=np.load(PL+name+'.npz'); a=[q[k].reshape(-1,3,4)[:,:,3] for k in q.files if any(p in k for p in pat)]; return cKDTree(np.concatenate(a))
# ---- what is there already, as triangles, to ask with rays and for free ground
import glm
_M={}
def mesh(n):
    if n not in _M: H,v,_,_,f=glm.read(PK+n.replace('__','/')+'.glm'); _M[n]=(v.astype(np.float64)+np.array(H.get('at',[0,0,0]),float),f.astype(np.int64))
    return _M[n]
def around(lists,c,r,big=60.,skip=()):
    """triangles (n,3,3) of everything placed by the lists within r metres of c"""
    T=[]; c=np.asarray(c,float)
    for l in lists:
        q=np.load(PL+l+'.npz')
        for k in q.files:
            if any(s in k for s in skip) or not os.path.exists(PK+k.replace('__','/')+'.glm'): continue
            a=q[k].reshape(-1,3,4); m=np.linalg.norm(a[:,:2,3]-c[:2],axis=1)<(r+12 if len(a)>3 else r+big)
            for M in a[m]:
                v,f=mesh(k); w=v@M[:,:3].T+M[:,3]; t=w[f]; b=(np.abs(t.mean(1)[:,:2]-c[:2])<r).all(1); T.append(t[b])
    return np.concatenate(T) if T else np.zeros((0,3,3))
def ray(T,o,d,far=9.):
    """nearest hit of one ray with the triangles T: distance or inf"""
    a,e,g=T[:,0],T[:,1]-T[:,0],T[:,2]-T[:,0]; h=np.cross(d,g); q=(e*h).sum(1); ok=np.abs(q)>1e-12; q=np.where(ok,q,1); s=o-a; u=(s*h).sum(1)/q; x=np.cross(s,e); v=(x*d).sum(1)/q; t=(g*x).sum(1)/q; m=ok&(u>=-1e-6)&(v>=-1e-6)&(u+v<=1+1e-6)&(t>1e-4)&(t<far); return t[m].min() if m.any() else np.inf
def flat(T,M,w,h,far=6.,n=5):
    """distances from the plane of M (3x4: x across, y towards the viewer, z up) backwards (-y) to what is behind a board w x h, on a grid n x n"""
    return np.array([ray(T,times(M,(x,0,z)),-M[:,1]/np.linalg.norm(M[:,1]),far) for x in np.linspace(-w/2,w/2,n) for z in np.linspace(-h/2,h/2,n)])
def taken(lists,c,r,step=.1,lo=.12,hi=3.,H_=None):
    """picture of the ground around c: True where something of the lists stands between lo and hi above the ground. One model after the other, so it needs little memory"""
    n=int(2*r/step); G=np.zeros((n,n),bool); c=np.asarray(c,float)[:2]; a=(np.arange(n)+.5)*step-r; X,Y=np.meshgrid(c[0]+a,c[1]+a,indexing='ij'); GZ=H_(X.ravel(),Y.ravel()).reshape(n,n)
    for l in lists:
        q=np.load(PL+l+'.npz')
        for k in q.files:
            if not os.path.exists(PK+k.replace('__','/')+'.glm') or any(w in k for w in('pebble','sett','gutter','ballast','_glass','mod__wall')): continue
            a=q[k].reshape(-1,3,4); a=a[np.linalg.norm(a[:,:2,3]-c,axis=1)<(r*1.42+12 if len(a)>3 else r+60)]
            if not len(a): continue
            H,v,_,_,f=glm.read(PK+k.replace('__','/')+'.glm'); v=v+np.array(H.get('at',[0,0,0]),np.float32); f=f.astype(np.int64)
            for M in a:
                w=(v@M[:,:3].T.astype(np.float32)).astype(np.float64)+M[:,3]; m=(np.abs(w[:,:2]-c)<r+1).all(1); g=f[m[f].any(1)]
                for t0 in range(0,len(g),200000):
                    t=w[g[t0:t0+200000]]
                    for b in((1,0,0),(0,1,0),(0,0,1),(.5,.5,0),(0,.5,.5),(.5,0,.5),(.34,.33,.33)):
                        x=b[0]*t[:,0]+b[1]*t[:,1]+b[2]*t[:,2]; i=((x[:,:2]-c+r)/step).astype(int); o=((x[:,:2]-c+r)>=0).all(1)&(i<n).all(1); x,i=x[o],i[o]; z=x[:,2]-GZ[i[:,0],i[:,1]]; o=(z>lo)&(z<hi); G[i[o][:,0],i[o][:,1]]=True
    return G
TUN=[(-1252,1,1),(-1037,2,0),(-954,2,1),(-568,3,0),(-445,3,1),(0,4,0),(836,4,1),(931,5,0),(1072,5,1),(1149,6,0),(1511,6,1),(1541,7,0),(1571,7,1),(1726,8,0),(1808,8,1),(2788,9,0),(3522,9,1),(3653,10,0),(3691,10,1),(4548,11,0)]        # metre of the mouth, number, 1: the lower end
