"""the ride: puts the parts of ride.py together. The landscape between two rendered pictures is carried to its place point by point, by its true distance; the coach round the camera stays; masts and wires fly past.
args: name(coach|window) tag [first last] [workers=2 only= out= outside=1]"""
import sys,os,glob,time,math; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__))); os.environ.setdefault('OIDN_T','1'); os.environ.setdefault('NUMBA_NUM_THREADS','1')
import numpy as np,cv2,numba as nb; from multiprocessing import Pool
from dark import *; from layout import *; import oidn
cv2.setNumThreads(1); FAR=3e4
import fence
def basis(name,f): e,y,p,_=ridecam(name,f); y,p=np.radians(y),np.radians(p); F=np.array([np.sin(y)*np.cos(p),np.cos(y)*np.cos(p),np.sin(p)]); R_=np.array([np.cos(y),-np.sin(y),0.]); return np.asarray(e,float),F,R_,np.cross(R_,F)
def ontrain(name,f):
    """the same camera as the train sees it: the line is a circle here, so the train turns about its centre"""
    q=RIDES[name]; w=-q['v']*(f-q['still'])/R; c,s=np.cos(w),np.sin(w); M=np.array([[c,-s,0],[s,c,0],[0,0,1.]]); C=np.array([CC[0],CC[1],0.]); e,F,R_,U=basis(name,f); return M@(e-C)+C,M@F,M@R_,M@U
def both(name,f): return np.stack([np.stack(basis(name,f)),np.stack(ontrain(name,f))])
@nb.njit(cache=True,fastmath=True)
def splat(Z,K,A0,A1,VL,FL,ZB,DX,DY,KB):
    """every point of one picture goes to its place in the other; the nearest wins. K: 1 belongs to the train, 0 stands in the land, 2 is running water; VL how far the water runs meanwhile"""
    H,W=Z.shape; a=np.empty((2,3,3)); t=np.empty((2,3)); wv=np.empty((3,3))
    for g in range(2):
        d=A0[g,0]-A1[g,0]
        for i,j in enumerate((2,3,1)):                                                  # right, up, forward
            t[g,i]=d@A1[g,j]; a[g,i,0]=A0[g,2]@A1[g,j]; a[g,i,1]=A0[g,3]@A1[g,j]; a[g,i,2]=A0[g,1]@A1[g,j]
    for i,j in enumerate((2,3,1)): wv[i]=A1[0,j]
    still=np.abs(t[1]).max()<1e-9 and np.abs(a[1,0,0]-1)<1e-12 and np.abs(a[1,1,1]-1)<1e-12
    for y in range(H):
        dy=(H/2-y-.5)/FL
        for x in range(W):
            z=Z[y,x]; k=K[y,x]
            if z<=0: continue
            if k==1 and still: u=float(x); v=float(y); zz=z; s=.5
            else:
                g=1 if k==1 else 0; dx=(x+.5-W/2)/FL; r=t[g,0]+z*(a[g,0,0]*dx+a[g,0,1]*dy+a[g,0,2]); q=t[g,1]+z*(a[g,1,0]*dx+a[g,1,1]*dy+a[g,1,2]); zz=t[g,2]+z*(a[g,2,0]*dx+a[g,2,1]*dy+a[g,2,2])
                if k==2: r+=wv[0,0]*VL[y,x,0]+wv[0,1]*VL[y,x,1]+wv[0,2]*VL[y,x,2]; q+=wv[1,0]*VL[y,x,0]+wv[1,1]*VL[y,x,1]+wv[1,2]*VL[y,x,2]
                if zz<.3: continue
                u=W/2+FL*r/zz-.5; v=H/2-FL*q/zz-.5; s=min(.5*z/zz+.12,1.6)
            y0=max(int(np.ceil(v-s)),0); y1=min(int(np.floor(v+s)),H-1); x0=max(int(np.ceil(u-s)),0); x1=min(int(np.floor(u+s)),W-1)
            for j in range(y0,y1+1):
                for i in range(x0,x1+1):
                    if zz<ZB[j,i]-1e-4*zz: ZB[j,i]=zz; DX[j,i]=u-x; DY[j,i]=v-y; KB[j,i]=k
@nb.njit(cache=True)
def tidy(ZB,DX,DY,KB):
    """single points that shine through a nearer surface take the way of their neighbours"""
    H,W=ZB.shape; O=ZB.copy()
    for y in range(1,H-1):
        for x in range(1,W-1):
            q=np.sort(O[y-1:y+2,x-1:x+2].copy().ravel()); m=q[3]
            if O[y,x]>m*1.03+.05:                                                       # a hole: at least four of the points round it are nearer
                b=1e18; jj=y; ii=x
                for j in range(y-1,y+2):
                    for i in range(x-1,x+2):
                        e=abs(O[j,i]-m)
                        if e<b: b=e; jj=j; ii=i
                ZB[y,x]=O[jj,ii]; DX[y,x]=DX[jj,ii]; DY[y,x]=DY[jj,ii]; KB[y,x]=KB[jj,ii]
@nb.njit(cache=True)
def fatten(Z,K,V):
    """the soft rim of a near thing goes with the near thing, not with what lies behind it"""
    H,W=Z.shape; OZ=Z.copy(); OK=K.copy(); M=np.zeros((H,W),np.uint8)
    for y in range(H):
        for x in range(W):
            b=OZ[y,x]*.94-.15; jj=-1; ii=x
            for j in range(max(y-1,0),min(y+2,H)):
                for i in range(max(x-1,0),min(x+2,W)):
                    if OZ[j,i]<b: b=OZ[j,i]; jj=j; ii=i
            if jj>=0:
                Z[y,x]=OZ[jj,ii]; K[y,x]=OK[jj,ii]; M[y,x]=1
                for c in range(3): V[y,x,c]=V[jj,ii,c] if OK[jj,ii]==2 else 0.
    return M
@nb.njit(cache=True)
def extend(ZB,DX,DY,KB,n):
    """places nobody has seen are filled from the farther side"""
    H,W=ZB.shape; G=np.zeros((H,W),np.uint8)
    for it in range(n):
        O=ZB.copy(); some=False
        for y in range(H):
            for x in range(W):
                if O[y,x]<1e8: continue
                b=-1.; jj=y; ii=x
                for j in range(max(y-1,0),min(y+2,H)):
                    for i in range(max(x-1,0),min(x+2,W)):
                        if O[j,i]<1e8 and O[j,i]>b: b=O[j,i]; jj=j; ii=i
                if b>0: ZB[y,x]=b; DX[y,x]=DX[jj,ii]; DY[y,x]=DY[jj,ii]; KB[y,x]=KB[jj,ii]; G[y,x]=1; some=True
        if not some: break
    return G
@nb.njit(cache=True)
def widest(dx,dy,b):
    """the longest way among all things whose streak can reach a block of b by b points"""
    H,W=dx.shape; h=(H+b-1)//b; w=(W+b-1)//b; bx=np.zeros((h,w),np.float32); by=np.zeros((h,w),np.float32); L=np.zeros((h,w),np.float32)
    for y in range(H):
        for x in range(W):
            l=dx[y,x]*dx[y,x]+dy[y,x]*dy[y,x]
            if l>L[y//b,x//b]: L[y//b,x//b]=l; bx[y//b,x//b]=dx[y,x]; by[y//b,x//b]=dy[y,x]
    ox,oy,O=bx.copy(),by.copy(),L.copy()
    for j in range(h):
        for i in range(w):
            l=np.sqrt(L[j,i])
            if l<1: continue
            r=int(np.ceil((l/2+b)/b))
            for jj in range(max(j-r,0),min(j+r+1,h)):
                for ii in range(max(i-r,0),min(i+r+1,w)):
                    if L[j,i]>O[jj,ii]: O[jj,ii]=L[j,i]; ox[jj,ii]=bx[j,i]; oy[jj,ii]=by[j,i]
    return ox,oy
@nb.njit(cache=True,fastmath=True)
def sweep(X,Z,dx,dy,mx,my):
    """the open shutter: for every moment of it the nearest thing that stands at this point then. So a branch close by draws a soft streak over what lies behind it. dx, dy: way of every point while the shutter is open"""
    H,W,C=X.shape; O=np.empty_like(X); NB=32; zb=np.empty(NB); wb=np.empty(NB); cb=np.empty((NB,C)); hole=np.empty(C); s_=np.empty(C)
    for y in range(H):
        for x in range(W):
            L=np.sqrt(mx[y,x]**2+my[y,x]**2)
            if L<.7:
                for c in range(C): O[y,x,c]=X[y,x,c]
                continue
            ux=mx[y,x]/L; uy=my[y,x]/L; n=int(np.ceil(L/2))+1; st=1.
            if n>48: st=n/48.; n=48
            T=min(NB,max(6,int(L)+1)); z0=Z[y,x]; hd=1e9
            for k in range(T): zb[k]=1e30; wb[k]=0.
            for i in range(-n,n+1):
                d=i*st; px=int(np.floor(x+ux*d+.5)); py=int(np.floor(y+uy*d+.5))
                if px<0: px=0
                elif px>=W: px=W-1
                if py<0: py=0
                elif py>=H: py=H-1
                z=Z[py,px]; v=dx[py,px]*ux+dy[py,px]*uy
                if z>z0*1.06+.05 and abs(d)<hd:                                         # what lies behind, for moments when the thing itself has gone
                    hd=abs(d)
                    for c in range(C): hole[c]=X[py,px,c]
                if abs(v)<st: 
                    if abs(d)>.5*st+1e-6: continue
                    a=0; b=T
                else:
                    t=-d/v+.5; h=.5*st/abs(v); a=int(np.floor((t-h)*T+.5)); b=int(np.floor((t+h)*T+.5))
                    if b<=a: a=int(np.floor(t*T)); b=a+1
                    if a<0: a=0
                    if b>T: b=T
                for k in range(a,b):
                    if z<zb[k]*.97-.02:
                        zb[k]=z; wb[k]=1.
                        for c in range(C): cb[k,c]=X[py,px,c]
                    elif z<=zb[k]*1.03+.02:
                        wb[k]+=1.
                        for c in range(C): cb[k,c]+=X[py,px,c]
            m=0
            for c in range(C): s_[c]=0.
            for k in range(T):
                if wb[k]>0:
                    m+=1
                    for c in range(C): s_[c]+=cb[k,c]/wb[k]
                elif hd<1e8:
                    m+=1
                    for c in range(C): s_[c]+=hole[c]
            for c in range(C): O[y,x,c]=s_[c]/m if m>0 else X[y,x,c]
    return O
def halo(Z,K,r):
    """empty sky close to a thing goes with the thing: wires, twigs and rods stay whole"""
    sky=Z>=FAR
    if not sky.any() or sky.all(): return Z,K
    d,l=cv2.distanceTransformWithLabels(sky.astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); ix=np.zeros(l.max()+1,np.int64); on=~sky; ix[l[on]]=np.flatnonzero(on); j=ix[l]; m=sky&(d<=r); return np.where(m,Z.ravel()[j],Z).astype(np.float32),np.where(m,K.ravel()[j],K).astype(np.int8)
def calm(A):
    """how much of the land shines through the panes and past a thin wire: the renderer cleans the colours only, this share keeps its grain. The same cleaner does it here (only inside the workers, never before they start)"""
    A=np.clip(A,0,1).astype(np.float32); fl=cv2.blur(((A>.004)&(A<.996)).astype(np.float32),(3,3)); return np.where(fl<.01,A,np.clip(oidn.clean(A),0,1)).astype(np.float32)
def quiet(Z):
    """behind glass the distance of a point is one single try: the pane, a seat, the far wall. Next to each other they would go different ways and leave dots and torn edges. Between two rendered pictures the inside shifts by less than a point against the pane, so there the distance runs evenly from one side of the window to the other"""
    k=Z.shape[1]/1920; A=np.minimum(Z,4e4); M=cv2.medianBlur(A,5); odd=(np.abs(A-M)>.012*np.minimum(A,M)+.02)&(Z<FAR); n=int(11*k)|1; many=(cv2.blur(odd.astype(np.float32),(n,n))>.08).astype(np.uint8); m=cv2.dilate(many,np.ones((n,n),np.uint8))>0
    for _ in range(2): M=cv2.medianBlur(M,5)
    w=(m&(Z<FAR)&(M<3.9e4)).astype(np.float32); g=lambda X,r:cv2.GaussianBlur(X,(0,0),r*k); S=g(M*w,7.)/np.maximum(g(w,7.),1e-4); u=w*np.clip(2*g(w,2.5)-1,0,1)
    return np.where(w>0,Z*(1-u)+S*u,Z).astype(np.float32)
class Ride:
    def __init__(s,name,tag):
        s.name=name; s.V=V=VIEWS[name]; s.dir=B+f'out/mo/{tag}/'; s.kv={k:num(v) for k,v in (x.split('=',1) for x in open(B+'looks/'+name).read().split() if '=' in x)}
        s.keys=sorted(int(os.path.basename(p)[1:5]) for p in glob.glob(s.dir+'w[0-9][0-9][0-9][0-9].exr')); s.trains=sorted(int(os.path.basename(p)[1:5]) for p in glob.glob(s.dir+'v[0-9][0-9][0-9][0-9].exr')); s.C={}; a,b=np.radians(V.get('sun',152)),np.radians(V.get('el',37)); s.L=np.array([np.sin(a)*np.cos(b),np.cos(a)*np.cos(b),np.sin(b)]); q=rd(s.dir+f'w{s.keys[0]:04d}.exr'); s.H,s.W=q[pick(q,'Combined.A')].shape; s.FL=s.W/2/np.tan(np.radians(V['fov']/2)); s.yy,s.xx=np.mgrid[0:s.H,0:s.W].astype(np.float32); s.S={}; s.T=None; s.sleeper=.62
        p=s.dir+'mask.png'; m=cv2.imread(p,0) if os.path.exists(p) else None; s.hid=None if m is None else cv2.dilate((cv2.resize(m,(s.W,s.H),interpolation=cv2.INTER_NEAREST)>127).astype(np.uint8),np.ones((5,5),np.uint8))>0      # behind the own coach nothing was rendered: that is unknown, not sky
        p=s.dir+'k0000.exr'; s.SKY=np.stack([rd(p)[pick(rd(p),f'Combined.{c}')] for c in 'RGB'],-1).astype(np.float32) if os.path.exists(p) else None
        q=sorted(glob.glob(s.dir+'t[0-9]*.exr'))
        if q: P=rd(q[0]); s.T=np.clip(s.big(np.stack([P[pick(P,f'Combined.{c}')] for c in 'RGB'],-1).astype(np.float32)),0,1)
        s.alive=None
        if q and name!='fly':                                                             # who sits where: index and distance come with the picture of the panes
            from alive import Alive
            nn=lambda A:cv2.resize(A.astype(np.float32),(s.W,s.H),interpolation=cv2.INTER_NEAREST); s.alive=Alive(nn(P[[k for k in P if 'Index' in k][0]]),nn(P[[k for k in P if k.endswith('Depth.Z')][0]]),s.FL,mm=9. if name=='coach' else 7.,heads=s.dir+'heads.npz' if os.path.exists(s.dir+'heads.npz') else None,plan=name,T=s.T); print('people who move',len(s.alive.P))
        s.masts=sorted(int(os.path.basename(p)[1:5]) for p in glob.glob(s.dir+'m[0-9][0-9][0-9][0-9].exr')); s.seat={g:sorted(int(os.path.basename(p)[1:5]) for p in glob.glob(s.dir+g+'[0-9][0-9][0-9][0-9].exr')) for g in 'sruq'}
        s.UF={}; s.UM=None; q=sorted(glob.glob(s.dir+'p[0-9]*.exr')); s.PC=None              # where a pane is seen, in full size
        if q: P=rd(q[0]); m=np.clip(P[pick(P,'Combined.R')].astype(np.float32),0,1); s.PC=s.big(cv2.medianBlur(m,3) if m.shape[1]>3000 else m)[...,None]
        if len(s.seat['u'])>2:                                                              # the most sun every point gets during the ride
            for k in s.seat['u']: q=s.layer('u',k)[...,:3]; s.UM=q.copy() if s.UM is None else np.maximum(s.UM,q)
            s.UM=s.UM+.012
    def running(s,g,Z,ix):
        """how fast the water runs at every point, metres per picture"""
        if not hasattr(s,'wt'):
            from scipy.spatial import cKDTree
            q=np.load(B+'geo/water.npz'); v=q['vel']; f=q['fall'][::2]; m=(f[:,1:]+f[:,:-1])/2; d=np.diff(f,axis=1); d=d/np.maximum(np.linalg.norm(d,axis=-1,keepdims=True),1e-6); sp=np.clip(np.sqrt(2+2*9.81*np.maximum(f[:,:1,2]-m[...,2],0)),1.5,9.)[...,None]; s.wt=(cKDTree(v[:,2:4]),np.c_[v[:,:2],-.06*np.hypot(v[:,0],v[:,1])]/25,cKDTree(m.reshape(-1,3)),(d*sp).reshape(-1,3)/25)
        o=np.zeros((*Z.shape,3),np.float32); w=(ix==7)&(Z<FAR)
        if w.any():
            e,F,R_,U=basis(s.name,g); D=F+R_*((s.xx[w]+.5-s.W/2)/s.FL)[:,None]+U*((s.H/2-s.yy[w]-.5)/s.FL)[:,None]; P=e+D*Z[w][:,None]; r,i=s.wt[0].query(P[:,:2],distance_upper_bound=2.5); v=np.where(np.isfinite(r)[:,None],s.wt[1][np.minimum(i,len(s.wt[1])-1)],0); r,i=s.wt[2].query(P,distance_upper_bound=1.1); k=np.isfinite(r); v[k]=s.wt[3][i[k]]; o[w]=v
        return o
    def big(s,A): return A if A.shape[:2]==(s.H,s.W) else cv2.resize(A,(s.W,s.H),interpolation=cv2.INTER_LINEAR)
    def wagon(s,g):
        """one rendered picture of the train alone; every point of it goes with the train, also what shines through its panes"""
        if ('v',g) not in s.C:
            P=rd(s.dir+f'v{g:04d}.exr'); zk=[k for k in P if k.endswith('Depth.Z') or k.endswith('Depth.V')][0]; C=np.stack([P[pick(P,f'Combined.{c}')] for c in 'RGBA'],-1).astype(np.float32); C[...,3]=calm(C[...,3]); on=(C[...,3]>.02)&(P[zk]>0)&(P[zk]<FAR); d,l=cv2.distanceTransformWithLabels((~on).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); ix=np.zeros(l.max()+1,np.int64); ix[l[on]]=np.flatnonzero(on); Z=np.where(d<60*s.W/1920,P[zk].ravel()[ix[l]],FAR).astype(np.float32); Z=quiet(Z); K=np.ones(Z.shape,np.int8); v=np.zeros((*Z.shape,3),np.float32); m=fatten(Z,K,v).astype(np.float32); s.C={k:q for k,q in list(s.C.items())[-5:]}; s.C['v',g]=dict(C=C,Z=Z,K=K,m=m,v=v)
        return s.C['v',g]
    def seen(s,C):
        """what lies behind the own coach takes the colour of the nearest ground beside it"""
        if s.hid is None: return C
        if not hasattr(s,'hj'): d,l=cv2.distanceTransformWithLabels(s.hid.astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); on=~s.hid; ix=np.zeros(l.max()+1,np.int64); ix[l[on]]=np.flatnonzero(on); s.hj=ix[l].ravel()
        return C.reshape(-1,C.shape[-1])[s.hj].reshape(C.shape)
    def key(s,g):
        """one rendered picture of the land: light, coverage, haze distance, leaves; place in depth; what goes with the camera"""
        if isinstance(g,tuple): return s.wagon(g[1])
        if g not in s.C:
            P=rd(s.dir+f'w{g:04d}.exr'); A=np.clip(P[pick(P,'Combined.A')],0,1); zk=[k for k in P if k.endswith('Depth.Z') or k.endswith('Depth.V')][0]; mk=[k for k in P if 'Mist' in k][0]; ix=np.round(P[[k for k in P if 'Index' in k][0]]).astype(np.int16); Z=np.where((A>.35)&(P[zk]<FAR),P[zk],FAR).astype(np.float32); M=np.clip((P[mk]-(1-A))/np.maximum(A,.02),0,1)*60.; M=np.where(A>.03,M,0); far_=cv2.dilate(np.minimum(Z,6e4),np.ones((5,5),np.uint8)); M=np.where(far_<1200,Z/1000.,M); M=cv2.medianBlur(cv2.medianBlur(M.astype(np.float32),5),5)
            C=np.stack([P[pick(P,f'Combined.{c}')] for c in 'RGB']+[A,M,(ix==9).astype(np.float32),(ix==8).astype(np.float32)],-1).astype(np.float32); C=s.seen(C); Z=np.where(P[zk]>0,Z,FAR); v=s.running(g,Z,ix) if (ix==7).any() else np.zeros((*Z.shape,3),np.float32); K=np.where((ix==5)&(Z<FAR),1,np.where((ix==7)&(Z<FAR),2,0)).astype(np.int8); Z,K=halo(Z,K,max(2.,4.5*s.W/1920)); mixed=fatten(Z,K,v).astype(np.float32); Z=Z if s.hid is None else np.where(s.hid,0,Z).astype(np.float32); s.C={k:q for k,q in list(s.C.items())[-5:]}; s.C[g]=dict(C=C,Z=Z,K=K,m=mixed,v=v)
            q=s.dir+f'b{g:04d}.exr'
            if os.path.exists(q):                                                           # the same land without the train; what the train takes from its light is the shadow
                P=rd(q); C2=np.stack([P[pick(P,f'Combined.{c}')] for c in 'RGBA'],-1).astype(np.float32); v_=(cv2.erode((C2[...,3]>.5).astype(np.uint8),np.ones((3,3),np.uint8))).astype(np.float32); C2,v_=s.seen(C2),s.seen(v_[...,None])[...,0]; 
                s.C[g]['bare']=C2[...,:3]; s.C[g]['bare_a']=v_; s.C[g]['shadow']=s.shadow(g,C[...,:3]*v_[...,None],C2[...,:3]*v_[...,None],v_,Z)
        return s.C[g]
    def carry(s,g,f):
        Q=s.key(g); g=g[1] if isinstance(g,tuple) else g; H,W=Q['Z'].shape; ZB=np.full((H,W),1e9,np.float32); DX,DY=np.zeros((2,H,W),np.float32); KB=np.zeros((H,W),np.int8); FL=s.FL; splat(Q['Z'].astype(np.float64),Q['K'],both(s.name,g),both(s.name,f),Q['v'].astype(np.float64)*(f-g),FL,ZB,DX,DY,KB); tidy(ZB,DX,DY,KB); G=extend(ZB,DX,DY,KB,max(6,int((40 if s.hid is None else 90)*W/1920))); on=(ZB<1e8)&(G==0); yy,xx=np.mgrid[0:H,0:W].astype(np.float32); mx,my=xx-DX,yy-DY
        if (abs(f-g)<1e-6): return s.shaded(Q['C'],Q['bare'],Q['bare_a'],Q['Z'],Q['K'],f)[0] if 'bare' in Q else Q['C'],Q['Z'],np.ones((H,W),np.float32),Q['K']
        R_=cv2.remap(Q['C'],mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT_101) if Q['C'].shape[-1]<=4 else np.dstack([cv2.remap(Q['C'][...,:4],mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT_101),cv2.remap(Q['C'][...,4:],mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)]); mi=cv2.remap(Q['m'],mx,my,cv2.INTER_LINEAR); w=np.where(on,1.,np.where(G>0,.003,0.))*(1-.5*np.clip(mi,0,1)); w=np.where((mx<-.5)|(my<-.5)|(mx>W-.5)|(my>H-.5),.002*w,w)      # past the edge of the picture: mirrored, not stretched
        if s.hid is not None: R_[ZB>1e8]=np.float32((.012,.012,.012,1.,0,0,0))[:R_.shape[-1]]                     # what no picture has seen is dark: it lies under the coaches
        if 'bare' in Q: R_,ok=s.shaded(R_,cv2.remap(Q['bare'],mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT_101),cv2.remap(Q['bare_a'],mx,my,cv2.INTER_LINEAR),ZB,KB,f); w=w*(.04+.96*ok)
        return np.maximum(R_,0),ZB,w.astype(np.float32),KB
    def shadow(s,g,C,B_,v,Z):
        """what the train leaves of the light on the deck in key picture g, averaged along the track over the distance of two sleepers: they run through underneath, their pattern must not stand still in the shadow. Once ahead and once back: the side that is more even counts, so the shadow of the nose and the light between two coaches keep their edge"""
        o=np.zeros((*v.shape,4),np.float32); y,x=np.flatnonzero((v>0).any(1)),np.flatnonzero((v>0).any(0))
        if not len(y): return o
        k=s.W/1920; y0,y1,x0,x1=max(y[0]-3,0),y[-1]+4,max(x[0]-3,0),x[-1]+4; sl=np.s_[y0:y1,x0:x1]; bl=lambda A:cv2.GaussianBlur(A,(0,0),1.2*k); C,B_,w=bl(C[sl]),bl(B_[sl]),bl(v[sl]); e,F,X_,U=basis(s.name,g); z=np.where((Z[sl]>0)&(Z[sl]<200),Z[sl],1e3).astype(np.float64)[...,None]; P=e+(F+X_*((s.xx[sl]+.5-s.W/2)/s.FL)[...,None]+U*((s.H/2-s.yy[sl]-.5)/s.FL)[...,None])*z-[*CC,0]; h=B_.shape[:2]; I=lambda A:cv2.cvtColor(A,cv2.COLOR_RGB2GRAY); A,V,n=[],[],np.zeros(h,np.float32)
        for side in(-1,1):
            c0,b0=np.zeros((*h,3),np.float32),np.zeros((*h,3),np.float32); s0,s1,s2=np.zeros((3,*h),np.float32)
            for q in side*np.arange(7)/6.*s.sleeper:
                c,i=np.cos(q/R),np.sin(q/R); D=np.stack([P[...,0]*c-P[...,1]*i+CC[0],P[...,0]*i+P[...,1]*c+CC[1],P[...,2]],-1)-e; zz=np.maximum(D@F,.2); m=((s.W/2+s.FL*(D@X_)/zz-.5-x0).astype(np.float32),(s.H/2-s.FL*(D@U)/zz-.5-y0).astype(np.float32)); t=lambda A:cv2.remap(A,*m,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=(0,0,0,0)); c1,b1=t(C),t(B_); g_=I(b1); r_=np.clip((I(c1)+.002)/(g_+.002),0,1.5); c0+=c1; b0+=b1; s0+=g_; s1+=g_*r_; s2+=g_*r_*r_; n+=t(w)
            A.append(np.clip((c0+.004)/(b0+.004),0,1.8)); V.append(np.maximum(s2/np.maximum(s0,1e-4)-(s1/np.maximum(s0,1e-4))**2,0)+np.where(s0>1e-3,.0015,9.))
        u=(V[0]**2/(V[0]**2+V[1]**2))[...,None]; o[sl]=np.dstack([A[0]*(1-u)+A[1]*u,np.clip(n/4.,0,1)]); return o
    def shaded(s,C,B_,v,Z,K,f):
        """the shadow of the train is where the train is now, not where it was in the key picture: on the deck of the bridge the land without the train (B_, seen where v) times the shadow, which stands still beside the train. Also returns where that worked (1) or was not needed (1)"""
        a,m=both(s.name,f); y0,y1=np.flatnonzero((v>.02).any(1))[[0,-1]] if (v>.02).any() else (0,-1); o=np.ones(Z.shape,np.float32)
        if y1<y0: return C,o
        sl=np.s_[y0:y1+1]; z=np.where((Z[sl]<1e8)&(Z[sl]>0),Z[sl],1e4).astype(np.float64); rx,ry=(s.xx[sl]+.5-s.W/2)/s.FL,((s.H/2-s.yy[sl]-.5)/s.FL); ray=lambda q,i:q[0,i]+(q[1,i]+q[2,i]*rx+q[3,i]*ry)*z
        X,Y,h=ray(a,0),ray(a,1),ray(a,2); n=np.abs(np.hypot(X-CC[0],Y-CC[1])-R); on=(np.clip((3.15-n)/.3,0,1)*np.clip((1.3-np.abs(h-RZ+.2))/.3,0,1)*(K[sl]!=1)*(np.hypot(X-CC[0],Y-CC[1])>1)).astype(np.float32)
        if on.max()<=0: return C,o
        T_=np.stack([ray(m,0),ray(m,1),ray(m,2)],-1); lo=[k for k in s.keys if k<=f+1e-6]; hi=[k for k in s.keys if k>=f-1e-6]; g0=lo[-1] if lo else hi[0]; g1=hi[0] if hi else lo[-1]; t=0. if g0==g1 else (f-g0)/(g1-g0); S=0.; N=0.
        for g,q in((g0,1-t),(g1,t)):
            if q<1e-6: continue
            k=s.key(g).get('shadow')
            if k is None: continue
            b=both(s.name,g)[1]
            if np.abs(b-m).max()<1e-7: G=k[sl]
            else: d=T_-b[0]; zz=np.maximum(d@b[1],.2); G=cv2.remap(k,(s.W/2+s.FL*(d@b[2])/zz-.5).astype(np.float32),(s.H/2-s.FL*(d@b[3])/zz-.5).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=(0,0,0,0))
            e=q*G[...,3:]; S=S+G[...,:3]*e; N=N+e
        if isinstance(N,float): return C,o
        ok=np.clip(N[...,0]*1.6-.3,0,1)*np.clip(v[sl]*1.6-.3,0,1); k=(on*ok)[...,None]; C=C.copy(); C[sl][...,:3]=C[sl][...,:3]*(1-k)+np.maximum(B_[sl],0)*(S/np.maximum(N,1e-4))*k; o[sl]=1-on*(1-ok); return C,o
    def land(s,f,own=False):
        """land and coaches ahead (own: the train alone) as the camera of picture f sees them"""
        q_=s.trains if own else s.keys; lo=[k for k in q_ if k<=f+1e-6]; hi=[k for k in q_ if k>=f-1e-6]; a=lo[-1] if lo else hi[0]; b=hi[0] if hi else lo[-1]
        T_=(lambda k:('v',k)) if own else (lambda k:k)
        if a==b and abs(f-a)<1e-6: C,Z,_,K=s.carry(T_(a),f); return C,Z,K
        A,za,wa,ka=s.carry(T_(a),f)
        if a==b: return A,za,ka
        B_,zb,wb,kb=s.carry(T_(b),f); t=(f-a)/(b-a); wa=wa*(1-t)+1e-6*(wa>0); wb=wb*t+1e-6*(wb>0); near=np.abs(za-zb)<.05*np.minimum(za,zb)+.1; fa=~near&(za>zb)&(wb>1e-5); fb=~near&(zb>za)&(wa>1e-5); wa=np.where(fa,wa*.04,wa); wb=np.where(fb,wb*.04,wb); n=wa+wb; h=n<1e-7
        if h.any(): wa=np.where(h,1.,wa); n=np.where(h,1.,n)
        k=wa>=wb; return (A*wa[...,None]+B_*wb[...,None])/n[...,None],np.where(k,za,zb),np.where(k,ka,kb)
    def air(s,C,f):
        """haze and sky, as in the darkroom"""
        k=s.kv; A=C[...,3:4]; c=C[...,:3]; wm=C[...,6:7]>.5; c=np.where(wm,c/np.maximum(A,.25),c); A=np.where(wm,1.,A); d=C[...,4:5]; T=np.exp(-d*np.array([.0150,.0205,.0330])*.62); X=c*T+A*np.array(k.get('air',(.47,.60,.80)))*.80*(1-T)
        if s.SKY is not None:
            e,F,R_,U=basis(s.name,f); D=F+R_*((s.xx+.5-s.W/2)/s.FL)[...,None]+U*((s.H/2-s.yy-.5)/s.FL)[...,None]; az=np.degrees(np.arctan2(D[...,0],D[...,1]))+.012*f; el=np.degrees(np.arctan2(D[...,2],np.hypot(D[...,0],D[...,1]))); h,w=s.SKY.shape[:2]; sky=cv2.remap(s.SKY,((az+100)/200*w-.5).astype(np.float32),((75-el)/90*h-.5).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
            l=lum(sky); ss_=k.get('skysat',1.3); sk=k.get('skyk',.86); sky=np.maximum(l+(sky-l)*(1+(ss_-1)*(1-ss(.7,1.6,l))),0)*(sk+(1-sk)*ss(.7,1.6,l))*(1+(np.array(k.get('skytint',(1.,1.,1.)))-1)*(1-ss(.9,1.8,l))); X=X+(1-A)*sky
        return X.astype(np.float32)
    def smear(s,X,Z,K,f):
        """the shutter stays open for half a picture: the land runs past, what goes with the camera does not"""
        Z=np.where(Z>0,Z,1e9 if s.hid is None else Z.ravel()[s.hj].reshape(Z.shape))      # behind the own coach: as far away as the ground beside it
        a,b,m=both(s.name,f-.25),both(s.name,f+.25),both(s.name,f); rx,ry=((s.xx+.5-s.W/2)/s.FL)[...,None],((s.H/2-s.yy-.5)/s.FL)[...,None]; dx,dy=np.zeros((2,s.H,s.W),np.float32); go=(K!=1).astype(np.float32); Z=Z[...,None].astype(np.float64)
        for g,w in((0,go>0),(1,go==0)):
            if not w.any() or (g==1 and np.abs(a[1]-b[1]).max()<1e-9): continue
            P=m[g,0]+(m[g,1]+m[g,2]*rx[w]+m[g,3]*ry[w])*Z[w]; uv=[]
            for q_ in(a[g],b[g]): q=P-q_[0]; z=np.maximum(q@q_[1],.2); uv.append((s.FL*(q@q_[2])/z,-s.FL*(q@q_[3])/z))
            dx[w]=uv[1][0]-uv[0][0]; dy[w]=uv[1][1]-uv[0][1]
        ox,oy=widest(dx,dy,16); h,w=ox.shape
        g=lambda A:cv2.resize(A,(w*16,h*16),interpolation=cv2.INTER_LINEAR)[:s.H,:s.W]; return sweep(X.astype(np.float32),Z[...,0].astype(np.float32),dx,dy,g(ox),g(oy))
    def layer(s,g,k):
        n=f'{g}{k:04d}'
        if n not in s.S: P=rd(s.dir+n+'.exr'); s.S={q:v for q,v in list(s.S.items())[-4:]}; s.S[n]=np.stack([P[pick(P,f'Combined.{c}')] for c in 'RGBA'],-1).astype(np.float32)
        return s.big(s.S[n])
    def between(s,g,f):
        """slow changes of the light in the coach"""
        K=s.seat[g]
        if not K: return None
        lo=[k for k in K if k<=f]; hi=[k for k in K if k>=f]; a=lo[-1] if lo else hi[0]; b=hi[0] if hi else lo[-1]
        if a==b: return s.mirrored(a,b,0.) if g=='q' and s.PC is not None else s.layer(g,a)
        t=(f-a)/(b-a); return s.mirrored(a,b,t) if g=='q' and (b-a>1 or s.PC is not None) else s.layer(g,a)*(1-t)+s.layer(g,b)*t
    def sunlit(s,f):
        """the sun in the coach between two rendered pictures: the edges of light and shadow glide on, cloth and skin under them stay where they are"""
        K=s.seat['u']; lo=[k for k in K if k<=f]; hi=[k for k in K if k>=f]
        if s.UM is None or not lo or not hi or lo[-1]==hi[0]: return s.between('u',f)
        a,b=lo[-1],hi[0]; t=(f-a)/(b-a)
        if (a,b) not in s.UF:                                                           # share of the full sun at every point, and where its edges go
            A,B_=[s.layer('u',k)[...,:3]/s.UM for k in(a,b)]; L=lambda X:(np.clip(cv2.GaussianBlur(lum(X)[...,0],(0,0),1.*s.W/1920)**.6,0,1)*255).astype(np.uint8); d=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); d.setFinestScale(1); w=lambda X,Y:cv2.GaussianBlur(d.calc(L(X),L(Y),None),(0,0),3.*s.W/1920); s.UF={(a,b):(A,B_,w(A,B_),w(B_,A))}
        A,B_,u,v=s.UF[a,b]; W=lambda X,g,k:cv2.remap(X,s.xx-g[...,0]*k,s.yy-g[...,1]*k,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); return ((W(A,u,t)*(1-t)+W(B_,v,1-t)*t)*s.UM).astype(np.float32)
    def room(s,f):
        """the inside of the coach without the sun: one very clean picture (fine_r.exr) carries every detail, the few others only tell how the light changes"""
        p=s.dir+'fine_r.exr'; X=s.between('r',f)
        if X is None or not os.path.exists(p): return X
        if not hasattr(s,'FI'):
            P=rd(p); q=np.stack([P[pick(P,f'Combined.{c}')] for c in 'RGBA'],-1).astype(np.float32); s.FI=q if q.shape[:2]==(s.H,s.W) else cv2.resize(q,(s.W,s.H),interpolation=cv2.INTER_AREA); k=RIDES[s.name]['still']; g=lambda A:cv2.GaussianBlur(A[...,:3],(0,0),7.*s.W/1920); s.FB=g(s.FI); s.F0=g(s.between('r',k)); s.FG=g
        w=np.clip((s.FG(X)+2e-3)/(s.F0+2e-3),.25,4.); return np.dstack([s.FI[...,:3]*w,s.FI[...,3]]).astype(np.float32)
    def mirrored(s,a,b,t):
        """the mirror image in the panes between two rendered ones: the panes stay where they are, the picture in them glides on"""
        def raw(k): P=rd(s.dir+f'q{k:04d}.exr'); return np.stack([P[pick(P,f'Combined.{c}')] for c in 'RGB'],-1).astype(np.float32)
        def fill(X,m):
            """the picture goes on behind frames and posts"""
            o=X*m[...,None]; O=np.zeros_like(X); W_=np.zeros_like(m)
            for q in(1.,3.,8.,20.,50.): g=cv2.GaussianBlur(m,(0,0),q); c=cv2.GaussianBlur(o,(0,0),q)/np.maximum(g,1e-4)[...,None]; k=(W_<.5)&(g>.02); O[k]=c[k]; W_[k]=1.
            return o+O*(1-m[...,None])
        if not hasattr(s,'MI'):
            q=sorted(int(os.path.basename(p)[1:5]) for p in glob.glob(s.dir+'q[0-9]*.exr')); I=[raw(k).max(-1) for k in q[::max(1,len(q)//6)]]; hi=np.max(I,0); on=(hi>2e-4).astype(np.uint8); s.MI=cv2.erode(on,np.ones((3,3),np.uint8)).astype(np.float32)
            s.MU=None
            if s.PC is not None:          # how much of every small pixel is pane, seen through the renderer's own filter (Blackman-Harris, 1.5 pixels wide): a pixel half on the frame then gives its full colour, only with less weight
                h,w=on.shape; r=s.W/w; n=int(math.ceil(.75*r)); x=np.arange(-n,n+1)/(1.5*r)+.5; e=np.where((x>0)&(x<1),.35875-.48829*np.cos(2*np.pi*x)+.14128*np.cos(4*np.pi*x)-.01168*np.cos(6*np.pi*x),0.); e=(e/e.sum()).astype(np.float32)
                c=cv2.sepFilter2D(s.PC[...,0],-1,e,e,borderType=cv2.BORDER_REPLICATE); X,Y=np.meshgrid(((np.arange(w)+.5)*r-.5).astype(np.float32),((np.arange(h)+.5)*s.H/h-.5).astype(np.float32)); c=np.clip(cv2.remap(c,X,Y,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE),0,1); s.MU=1/np.maximum(c,.5)[...,None]; s.MI=(np.clip((c-.55)/.4,0,1)**2).astype(np.float32)
            av=np.mean([raw(k) for k in q[::max(1,len(q)//6)]],0); s.MC=np.clip(av.max(-1)/np.maximum(fill(av,s.MI).max(-1),1e-5),0,1)*(cv2.dilate(on,np.ones((3,3),np.uint8))>0); s.MC=np.where(s.MI>0,1.,s.MC).astype(np.float32); s.MF={}
        if (a,b) not in s.MF:
            U=1. if s.MU is None else s.MU; A,B_=fill(raw(a)*U,s.MI),fill(raw(b)*U,s.MI); L=lambda X:(np.clip(np.log1p(lum(X)[...,0]*400)/6.,0,1)*255).astype(np.uint8); d=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); d.setFinestScale(0); s.MF={(a,b):(A,B_,cv2.GaussianBlur(d.calc(L(A),L(B_),None),(0,0),2.),cv2.GaussianBlur(d.calc(L(B_),L(A),None),(0,0),2.))}
        A,B_,u,v=s.MF[a,b]; h,w=A.shape[:2]; yy,xx=np.mgrid[0:h,0:w].astype(np.float32); W=lambda X,g,k:cv2.remap(X,xx-g[...,0]*k,yy-g[...,1]*k,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); X=np.maximum(W(A,u,t)*(1-t)+W(B_,v,1-t)*t,0) if a!=b else A
        if s.PC is not None: return np.dstack([np.maximum(cv2.resize(X,(s.W,s.H),interpolation=cv2.INTER_CUBIC),0)*s.PC,np.ones((s.H,s.W),np.float32)]).astype(np.float32)
        X=X*s.MC[...,None]; return s.big(np.dstack([X,np.ones((h,w),np.float32)]).astype(np.float32))
    def mast(s,f):
        """masts and wires: the nearest rendered picture of them, carried to this moment by their own distance"""
        if not s.masts: return None
        g=min(s.masts,key=lambda k:abs(k-f)); P=rd(s.dir+f'm{g:04d}.exr'); zk=[k for k in P if k.endswith('Depth.Z') or k.endswith('Depth.V')][0]; C=np.stack([P[pick(P,f'Combined.{c}')] for c in 'RGBA'],-1).astype(np.float32); C[...,3]=calm(C[...,3]); C=s.big(C); Z=P[zk]; Z=Z if Z.shape==(s.H,s.W) else cv2.resize(Z,(s.W,s.H),interpolation=cv2.INTER_NEAREST); on=(Z<FAR)&(C[...,3]>.02)
        if not on.any(): return None
        def spread(on,*A):
            d,l=cv2.distanceTransformWithLabels((~on).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); ix=np.zeros(l.max()+1,np.int64); ix[l[on]]=np.flatnonzero(on); j=ix[l]; return [np.where(d<14,a.ravel()[j],b) for a,b in A]
        if g==f: return C,spread(on,(Z,1e9))[0]
        ZB=np.full(Z.shape,1e9,np.float32); DX,DY=np.zeros((2,*Z.shape),np.float32); KB=np.zeros(Z.shape,np.int8); splat(np.where(on,Z,0).astype(np.float64),KB*0,both(s.name,g),both(s.name,f),np.zeros((*Z.shape,3)),s.FL,ZB,DX,DY,KB); on=ZB<1e8
        if not on.any(): return None
        z,dx,dy=spread(on,(ZB,1e9),(DX,0.),(DY,0.)); O=cv2.remap(C,(s.xx-dx).astype(np.float32),(s.yy-dy).astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT); return np.where((z<1e8)[...,None],np.maximum(O,0),0).astype(np.float32),z
    def jolt(s,A,f):
        """the coach runs on real rails: what is outside trembles a little against the window"""
        t=f/25.; k=s.W/1920; w=2*np.pi*t; x=.55*np.sin(w*.62+.3)+.30*np.sin(w*1.9+1.)+.16*np.sin(w*4.3+2.); y=.70*np.sin(w*1.17+.8)+.42*np.sin(w*2.7+.2)+.22*np.sin(w*6.1+1.4); a=np.radians(.035)*np.sin(w*.62+.9); g=1.004; c,q=np.cos(a)*g,np.sin(a)*g; u,v=s.W/2,s.H/2
        return cv2.warpAffine(A,np.float32([[c,-q,u-c*u+q*v+x*1.1*k],[q,c,v-q*u-c*v+y*1.1*k]]),(s.W,s.H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    def frame(s,f,outside=False):
        C,Z,K=s.land(f); X=s.smear(s.air(C,f),Z,K,f); gr=C[...,5]; m=s.mast(f)
        if s.trains:                                                                        # the train comes over the land, wherever nothing of the land stands before it
            C,z,_=s.land(f,own=True); T=np.exp(-np.minimum(z,3e3)[...,None]/1000*np.array([.0150,.0205,.0330])*.62); C=np.dstack([C[...,:3]*T+C[...,3:4]*np.array(s.kv.get('air',(.47,.60,.80)))*.80*(1-T),C[...,3]]).astype(np.float32); front=cv2.GaussianBlur(np.clip((Z-z)/(.02*z+.1)+1.,0,1).astype(np.float32),(0,0),.6)[...,None]; C=s.smear(C*front,z,np.ones(z.shape,np.int8),f); a=np.clip(C[...,3:4],0,1); X=X*(1-a)+C[...,:3]; gr=gr*(1-a[...,0]); Z=np.where(a[...,0]>.5,z,Z)
        if m is not None and s.name=='fly': m=fence.part(basis,s.name,f,*m,Z,s.FL)[:2]                 # posts before the train and masts behind it can share a point of the picture
        if m is not None: M,z=m; front=cv2.GaussianBlur(np.clip((Z-z)/(.02*z+.1)+.5,0,1).astype(np.float32),(0,0),.6)[...,None]; a=np.clip(M[...,3:4],0,1)*front; X=X*(1-a)+M[...,:3]*front; gr=gr*(1-a[...,0])
        if s.V.get('fstop'): X=cv2.GaussianBlur(X,(0,0),.62*s.W/1920)
        r=s.between('s',f) if s.seat['s'] else s.room(f); u=s.sunlit(f)
        if s.name!='fly': X,gr=s.jolt(X,f),s.jolt(gr,f)
        G_=s.between('q',f)                                                                 # what the outer side of the panes mirrors: it lies over the people
        if not outside and r is not None:
            I_=r[...,:3]+(u[...,:3] if u is not None else 0); T=s.T
            if s.alive is not None: Q=s.alive.move(np.dstack([I_,T]),f/25.); I_,T=Q[...,:3],Q[...,3:6]
            X=I_+T*X+(G_[...,:3] if G_ is not None else 0.); gr=gr*T.mean(-1)
        S={'Combined.R':X[...,0],'Combined.G':X[...,1],'Combined.B':X[...,2],'Combined.A':np.ones((s.H,s.W),np.float32),'Mist':np.zeros((s.H,s.W),np.float32),'Depth.Z':np.ones((s.H,s.W),np.float32)}
        Y,_=compose(S,None,s.V.get('ev',.72),.62,**{k:v for k,v in s.kv.items() if k not in GK+DK}); return develop(Y,seed=f,leaves=cv2.GaussianBlur(np.clip(gr,0,1),(0,0),.6),**{k:v for k,v in s.kv.items() if k in GK+DK})
_S=None
def _one(q): f,o,out=q; t=time.time(); Y=_S.frame(f,out); cv2.imwrite(o+f'{f:04d}.jpg',(Y[...,::-1]*255+.5).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,97]); return f,time.time()-t
if __name__=='__main__':
    a=sys.argv[1:]; kv={k:v for k,v in (x.split('=',1) for x in a if '=' in x)}; a=[x for x in a if '=' not in x]; name,tag=a[:2]; f0,f1=(int(a[2]),int(a[3])) if len(a)>3 else (0,RIDES[name]['n']); O=B+'out/cut/'+kv.get('out',name)+'/'; os.makedirs(O,exist_ok=True); t=time.time(); _S=Ride(name,tag); F=[int(q) for q in kv['only'].split(',')] if 'only' in kv else [f for f in range(f0,f1) if not ('new' in kv and os.path.exists(O+f'{f:04d}.jpg'))]; print('ready',round(time.time()-t,1),'keys',len(_S.keys),{k:len(v) for k,v in _S.seat.items()},flush=True)
    with Pool(int(kv.get('workers',2))) as p:
        for i,(f,d) in enumerate(p.imap_unordered(_one,[(f,O,'outside' in kv) for f in F])): i%25==0 and print('frame',f,round(d,1),'s',flush=True)
    print('DONE',name,len(F),round(time.time()-t,1),'s')
