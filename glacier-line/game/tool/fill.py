"""fill.py [look OUT.jpg | plants]
Beside the cliff of the great bridge the ground of the film had two deep trenches with flat walls, because no camera ever looked there. This closes them: between their rims the hillside is stretched like a skin and gets ribs and hollows.
Writes valley/fill.npz (H heights, K how much of them), which ground.py lays into the ground. After it, for the box of each trench: tiles.py make, crag.py make, then track.py holes.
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
    sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); sys.modules.pop('roads',None); from roads import height; hg=height(); q=np.load(V+'fill.npz'); w=Grid(q['K'],float(q['x0']),float(q['y0']),float(q['st'])); p=W0+'b3d/game/place/forest.npz'; d=dict(np.load(p,allow_pickle=True)); x,y,z=(d[k].astype(float) for k in 'xyz'); k=np.flatnonzero((x>X0+4)&(x<X1-4)&(y>Y0+4)&(y<Y1-4)); k=k[w(x[k],y[k])>.02]
    g=hg(x[k],y[k]); e=.7; slope=np.hypot(hg(x[k]+e,y[k])-hg(x[k]-e,y[k]),hg(x[k],y[k]+e)-hg(x[k],y[k]-e))/(2*e); big=np.array([str(d['names'][i]).startswith(('trees','broad')) for i in d['kind'][k]]); off=~np.isfinite(g)|~np.isfinite(slope)|(slope>np.where(big,1.15,1.9)); up=np.abs(g-z[k])>.25; z[k[~off]]=g[~off]-np.where(big[~off],.12,.05)
    d['z']=z.astype(d['z'].dtype); n=len(x); keep=np.ones(n,bool); keep[k[off]]=False; d={a:(b[keep] if b.ndim and len(b)==n else b) for a,b in d.items()}; np.savez(p[:-4]+'.new.npz',**d); os.replace(p[:-4]+'.new.npz',p); print('plants in the closed trenches',len(k),'moved',int((up&~off).sum()),'taken away because it is too steep',int(off.sum()))
if __name__=='__main__': look(sys.argv[2]) if sys.argv[1:2]==['look'] else plants() if sys.argv[1:2]==['plants'] else make()
