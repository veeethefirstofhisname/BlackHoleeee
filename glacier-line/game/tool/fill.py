"""fill.py [look OUT.jpg | bank | plants | stones]
Beside the cliff of the great bridge the ground of the film had two deep trenches with flat walls, because no camera ever looked there. This closes them: between their rims the hillside is stretched like a skin and gets ribs and hollows.
Writes valley/fill.npz (H heights, K how much of them), which ground.py lays into the ground. After it, for the box of each trench: tiles.py make, crag.py make, then track.py holes.
bank: the shores of the film's water at the foot of the great bridge, where the water stood up to 3.7 m higher than the ground beside it: gravel up to its edge. Writes valley/bank.npz (also G, how much of it is gravel), to run after every new make().
stones: the boulders on that shore come up with it (always from b3d/keep/stream_before_bank.npz).
plants: trees and bushes in the closed trenches come up with the ground, after that and after every forest.py; can be run again at any time"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); from ground import *; import glm,os; from numba import njit
PK=W0+'b3d/game/pkg/'; X0,Y0,X1,Y1=24.,-60.,220.,276.; ST=1.
# rims of the trenches, a few metres outside their walls
NORTH=np.array([(51,186),(57,197),(66,206.5),(76,216.5),(88,225.5),(98,232.5),(110,237),(122,240),(135,242.5),(150,244),(160,242.5),(168,238.5),(177,232),(183,224),(188,214),(188,207),(176,204.5),(160,201.5),(145,198),(130,195.5),(118,193),(108,190),(98,185.5),(90,181),(83,176),(77,172),(70,170.5),(64,171),(59,176),(54,182)],np.float32)
SOUTH=np.array([(111,16),(114,8),(119,0),(124,-7),(131,-13.5),(139,-18.5),(148,-22.5),(157,-23.5),(165,-21),(172,-16),(177.5,-10),(175,-5),(169,2),(162,10),(155,18),(149,26),(144,34),(140,39),(134,39),(131,31),(130,25),(124,21.5),(117,19)],np.float32)
@njit(cache=True)
def ras(P,F,Z,x0,y0,st):
    """highest point of the triangles in every cell"""
    h,w=Z.shape
    for f in range(len(F)):
        a,b,c=P[F[f,0]],P[F[f,1]],P[F[f,2]]; ax,ay=(a[0]-x0)/st-.5,(a[1]-y0)/st-.5; bx,by=(b[0]-x0)/st-.5,(b[1]-y0)/st-.5; cx,cy=(c[0]-x0)/st-.5,(c[1]-y0)/st-.5; d=(bx-ax)*(cy-ay)-(cx-ax)*(by-ay)
        if abs(d)<1e-12: continue
        for j in range(max(int(np.ceil(min(ay,by,cy))),0),min(int(np.floor(max(ay,by,cy))),h-1)+1):
            for i in range(max(int(np.ceil(min(ax,bx,cx))),0),min(int(np.floor(max(ax,bx,cx))),w-1)+1):
                u=((i-ax)*(cy-ay)-(cx-ax)*(j-ay))/d; v=((bx-ax)*(j-ay)-(i-ax)*(by-ay))/d
                if u>=-1e-6 and v>=-1e-6 and u+v<=1.000001: Z[j,i]=max(Z[j,i],a[2]+u*(b[2]-a[2])+v*(c[2]-a[2]))
def skin(B,free,T):
    """a plate under tension over the free cells; T: beyond this many cells it hangs like a skin"""
    import scipy.sparse as sp; from scipy.sparse.linalg import spsolve
    h,w=B.shape; idx=-np.ones((h,w),np.int64); idx[free]=np.arange(free.sum()); N=int(free.sum()); l2=1/T**2; I,J=np.nonzero(free); rows,cols,vals=[],[],[]; rhs=np.zeros(N)
    for a,b,c in [(0,0,20+4*l2)]+[(a,b,-8-l2) for a,b in((1,0),(-1,0),(0,1),(0,-1))]+[(a,b,2) for a,b in((1,1),(1,-1),(-1,1),(-1,-1))]+[(a,b,1) for a,b in((2,0),(-2,0),(0,2),(0,-2))]:
        ii,jj=I+a,J+b; g=idx[ii,jj]; o=g>=0; rows.append(np.nonzero(o)[0]); cols.append(g[o]); vals.append(np.full(o.sum(),float(c))); rhs[~o]-=c*B[ii[~o],jj[~o]]
    R=B.copy(); R[free]=spsolve(sp.csc_matrix((np.concatenate(vals),(np.concatenate(rows),np.concatenate(cols))),shape=(N,N)),rhs); return R
def rim(v,f,lock):
    """corners on the outer edge of a water surface: open edges that hang together over more than 25 m, not the boulders in it"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    e=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),1); u,n=np.unique(e,axis=0,return_counts=True); u=u[n==1]; b,i=np.unique(u,return_inverse=True); i=i.reshape(-1,2); k,part=connected_components(coo_matrix((np.ones(len(i)),(i[:,0],i[:,1])),(len(b),len(b))),directed=False); far=np.bincount(part[i[:,0]],np.linalg.norm(v[u[:,0]]-v[u[:,1]],axis=1),k); b=b[far[part]>25]; return b[~lock[b]]
def bank():
    """the shores of the film's water at the foot of the great bridge (stream metre 3428 to 3708): the ground comes up to the water's edge as gravel. On the left between 3480 and 3528, where a deep pit was, it goes on up into the hillside"""
    import torrent as S; from scipy.ndimage import gaussian_filter1d; st=.5; x0,y0,x1,y1=-48.,12.,96.,312.; w,h=int((x1-x0)/st),int((y1-y0)/st)
    G=Ground(); G.bank=None; X,Y,L,_,_=G.patch(x0+st/2,y0+st/2,w,h,st); q=S.film(); f=S.calm(q); cs=q['s'][f].mean(1); f=f[(cs>S.CUT[0]-.12)&(cs<S.CUT[1]+.12)]; f=np.concatenate([f[:,[0,1,2]],f[:,[0,2,3]]]); v=np.stack([q['x'],q['y'],q['z']],-1); b=rim(v,f,(q['s']<S.CUT[0]+.4)|(q['s']>S.CUT[1]-.4))
    k=cKDTree(v[b,:2]); near_=k.query_ball_point(v[b,:2],1.1); lv=np.array([np.percentile(v[b[i],2],35) for i in near_]); u,P,t,r=S.axis(); a=np.arange(3420.,3720.); m=q['dep']>.2; s,z=q['s'][m],q['z'][m]; lm=np.array([np.median(z[np.abs(s-c)<1.]) if (np.abs(s-c)<1.).any() else np.nan for c in a]); lm=np.interp(a,a[np.isfinite(lm)],lm[np.isfinite(lm)]); lm=gaussian_filter1d(lm,1.6,mode='nearest'); d,i=cKDTree(P[:,:2]).query(v[b,:2]); lv=np.where(d<8,np.minimum(lv,np.interp(u[i],a,lm)+.32),lv); near_=k.query_ball_point(v[b,:2],2.2); lv=np.array([np.median(lv[i]) for i in near_]); R=np.full((h,w),-1e4)
    for c in sorted(os.listdir(PK)):
        if c.startswith('rock_') and c.endswith('.glm'): H_,p_,_,_,t_=glm.read(PK+c); ras(p_.astype(float)+np.array(H_.get('at') or [0,0,0]),np.asarray(t_).reshape(-1,3).astype(np.int64),R,x0,y0,st)
    W=np.full((h,w),-1e4); ras(v,f,W,x0,y0,st); wet=gaussian_filter((W>-1e3).astype(float),.6)>.5                                                        # level of the edge without its splashes; what lies under the water
    d,i=k.query(np.c_[X.ravel(),Y.ravel()],k=6,distance_upper_bound=16.); ok=np.isfinite(d); g=np.where(ok,1/np.maximum(d,.15)**2,0); e=((g*np.where(ok,lv[np.minimum(i,len(lv)-1)],0)).sum(1)/np.maximum(g.sum(1),1e-9)).reshape(X.shape); d=np.where(ok[:,0],d[:,0],99.).reshape(X.shape); n=fbm(X,Y,scale=5,oct=4,seed=694)
    T=np.where(wet,e-.02-.75*d,e+.05-.10*np.maximum(d-.8,0)-.55*np.maximum(d-5.5-n*3,0)+n*.22*ss(.4,2.,d)); T=np.where(d<15,T,-1e4)
    j=(u>3410)&(u<3730); u,P,r=u[j],P[j],r[j]; dm,i=cKDTree(P[:,:2]).query(np.c_[X.ravel(),Y.ravel()]); o=-((np.c_[X.ravel(),Y.ravel()]-P[i,:2])*r[i]).sum(1).reshape(X.shape); s=u[i].reshape(X.shape); dm=dm.reshape(X.shape)
    p=ss(3478,3490,s)*(1-ss(3517,3530,s)); N=fbm(X,Y,scale=6,oct=4,seed=693); Q=np.interp(s,a,lm)+np.interp(o,[0,4.2,5.2,6.2,8,11,16,22,30],[-9,-.95,-.20,.42,.78,1.10,1.5,2.1,3.0])+N*.55*ss(5.,8.,o)-(1-p)*7.; B0=np.maximum(L,R); much=(T-B0>2.9)&(T>-1e3); print('left as it is, because the water stands more than 2.9 m higher there: %d m2, middle %s'%(much.sum()*st*st,(X[much].mean().round(1),Y[much].mean().round(1)) if much.any() else '')); T=np.where(much|(R>T-.3),-1e4,T); T=np.maximum(T,np.where((o>0)&(dm<30)&~wet&(s>3470)&(s<3540),Q,-1e4)); ends=ss(3429.5,3434.,s)*(1-ss(3701.,3706.,s))
    has=T>L-3; T=np.where(T>-1e3,T,L-3); T=np.where(has,T,L-3); T=gaussian_filter(T,1.); F=np.maximum(smax(L,T,.18),L); F=np.where(F-L>.18*.26,F,L); K=ss(0,.12,F-L)*ends; K[:4]=K[-4:]=0; K[:,:4]=K[:,-4:]=0; gr=(1-ss(1.,3.4,np.where(wet,0,d)+n*2.2))*(d<8); gr=np.maximum(gr,(1-ss(6.5,10.5,o+N*4.))*(K>0)*p); gr[:4]=gr[-4:]=0; gr[:,:4]=gr[:,-4:]=0; gr=gaussian_filter(gr*ends,.7)
    np.savez_compressed(V+'bank.npz',H=F.astype(np.float32),K=K.astype(np.float32),G=gr.astype(np.float32),old=L.astype(np.float32),x0=x0,y0=y0,st=st); up=(F-L)*K; print('shore of the stream: raised %d m2, up to %.1f m, median %.2f m; gravel %d m2'%((up>.03).sum()*st*st,up.max(),np.median(up[up>.03]),(gr>.5).sum()*st*st)); g=Grid((L+up).astype(np.float32),x0,y0,st)(v[b,0],v[b,1]); print('water edge above the ground now: 5 %% %.2f, half %.2f, 95 %% %.2f, most %.2f'%(*np.percentile(v[b,2]-g,[5,50,95]),(v[b,2]-g).max()))
def stones():
    """the boulders on the raised shore come up with it"""
    import shutil; p=W0+'b3d/game/place/stream.npz'; k=W0+'b3d/keep/stream_before_bank.npz'; os.path.exists(k) or shutil.copy2(p,k); q=np.load(V+'bank.npz'); up=Grid(((q['H']-q['old'])*q['K']).astype(np.float32),float(q['x0']),float(q['y0']),float(q['st'])); d=dict(np.load(k)); n=0
    for a,M in d.items(): z=up(M[:,0,3].astype(float),M[:,1,3].astype(float)); n+=int((z>.05).sum()); M[:,2,3]+=z
    np.savez(p[:-4]+'.new.npz',**d); os.replace(p[:-4]+'.new.npz',p); print('boulders lifted with the new shore',n); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); sys.modules.pop('roads',None); import settle; settle.boulders()          # the ground is not level: what hangs in the air now comes down to it or reaches it
def make():
    G=Ground(); G.fill=None; w,h=int((X1-X0)/ST),int((Y1-Y0)/ST); X,Y,L,_,_=G.patch(X0+ST/2,Y0+ST/2,w,h,ST); R=np.full((h,w),-1e4)
    for f in sorted(os.listdir(PK)):
        if f.startswith('rock_') and f.endswith('.glm'): H,v,n,c,t=glm.read(PK+f); ras(v.astype(float)+np.array(H.get('at') or [0,0,0]),np.asarray(t).reshape(-1,3).astype(np.int64),R,X0,Y0,ST)
    q=np.maximum(inpoly(NORTH,X,Y),inpoly(SOUTH,X,Y)); free=q>0; B=np.maximum(L,np.where(R>-1e3,R-.6,-1e4)); B=np.where(free,B,gaussian_filter(np.where(free,L,B),.8)); F=skin(B,free,9.); rk=R>-1e3
    W=fbm(X,Y,scale=24,oct=3,seed=691)*9; rib=(ridged(X+W,Y-W,scale=26,oct=4,seed=692)-.45)*7.5*ss(3,15,q); F=np.where(free,F+rib+rough(X,Y,F,ST)*ss(0,8,q),L); F=np.where(free&rk,np.minimum(F,R-.8),F); g=gaussian_filter(F,.8); F=np.where(free,g,F); K=ss(-3.,0.,q); K[:3]=K[-3:]=0; K[:,:3]=K[:,-3:]=0
    np.savez_compressed(V+'fill.npz',H=F.astype(np.float32),K=K.astype(np.float32),old=L.astype(np.float32),rock=R.astype(np.float32),x0=X0,y0=Y0,st=ST); print('filled',int(free.sum()),'m2, up to %.1f m, lowered at most %.1f m'%((F-L)[free].max(),(L-F)[free].max()))
def look(out):
    q=np.load(V+'fill.npz'); ims=[]; f=6
    for Z in(np.maximum(q['old'],q['rock']),np.maximum(q['H']*q['K']+q['old']*(1-q['K']),q['rock'])):
        z=cv2.resize(Z,None,fx=f,fy=f,interpolation=cv2.INTER_CUBIC); n=np.stack([-np.gradient(z,axis=1)*f,-np.gradient(z,axis=0)*f,np.ones_like(z)],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True); im=np.repeat((np.clip(.3+.8*(n*np.array([-.55,.45,.70])).sum(-1),0,1)*230)[...,None],3,2)
        for st,col in((5,(200,60,0)),(25,(0,0,255))): l=np.floor(z/st); e=(l!=np.roll(l,1,0))|(l!=np.roll(l,1,1)); im[e]=im[e]*.4+np.array(col)*.6
        ims.append(np.uint8(im.clip(0,255))[::-1])
    cv2.imwrite(out,np.hstack(ims))
def plants():
    sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); sys.modules.pop('roads',None); from roads import height; hg=height(); Q=[np.load(V+n) for n in('fill.npz','bank.npz') if os.path.exists(V+n)]; W_=[Grid(q['K'],float(q['x0']),float(q['y0']),float(q['st'])) for q in Q]; w=lambda x,y: np.max([k(x,y)*((x>float(q['x0'])+2)&(x<float(q['x0'])+q['K'].shape[1]*float(q['st'])-2)&(y>float(q['y0'])+2)&(y<float(q['y0'])+q['K'].shape[0]*float(q['st'])-2)) for k,q in zip(W_,Q)],0); p=W0+'b3d/game/place/forest.npz'; d=dict(np.load(p,allow_pickle=True)); x,y,z=(d[k].astype(float) for k in 'xyz'); k=np.flatnonzero((x>-60)&(x<X1)&(y>Y0)&(y<330)); k=k[w(x[k],y[k])>.02]
    g=hg(x[k],y[k]); e=.7; slope=np.hypot(hg(x[k]+e,y[k])-hg(x[k]-e,y[k]),hg(x[k],y[k]+e)-hg(x[k],y[k]-e))/(2*e); big=np.array([str(d['names'][i]).startswith(('trees','broad')) for i in d['kind'][k]]); off=~np.isfinite(g)|~np.isfinite(slope)|(slope>np.where(big,1.15,1.9)); up=np.abs(g-z[k])>.25; z[k[~off]]=g[~off]-np.where(big[~off],.12,.05)
    d['z']=z.astype(d['z'].dtype); n=len(x); keep=np.ones(n,bool); keep[k[off]]=False; d={a:(b[keep] if b.ndim and len(b)==n else b) for a,b in d.items()}; np.savez(p[:-4]+'.new.npz',**d); os.replace(p[:-4]+'.new.npz',p); print('plants in the closed trenches',len(k),'moved',int((up&~off).sum()),'taken away because it is too steep',int(off.sum()))
if __name__=='__main__': look(sys.argv[2]) if sys.argv[1:2]==['look'] else plants() if sys.argv[1:2]==['plants'] else stones() if sys.argv[1:2]==['stones'] else bank() if sys.argv[1:2]==['bank'] else make()
