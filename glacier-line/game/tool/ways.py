"""railway, roads and paths of the game: smooth lines through chosen places, with radius, slope and earthwork.   ways.py report|map"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); from land import *; import scipy.sparse as sp; from scipy.sparse.linalg import spsolve
def curve(W,lam=1.,h=4.,fix=None,it=3,w=None):
    """smoothest line near the places W (x,y); fix: (first points, last points) that stay exactly as they are; h distance of the points"""
    W=np.asarray(W,float)[:,:2]; P=resample(np.c_[W,np.zeros(len(W))],h)[:,:2] if len(W)>3 else np.stack([np.interp(np.arange(0,along(W)[-1]+h,h),along(W),W[:,a]) for a in(0,1)],-1); w=np.ones(len(W)) if w is None else np.asarray(w,float)
    A0,A1=(np.zeros((0,2)),np.zeros((0,2))) if fix is None else fix
    for _ in range(it):
        s=along(P); n=max(12,int(round(s[-1]/h))+1); Q=np.stack([np.interp(np.linspace(0,s[-1],n),s,P[:,a]) for a in(0,1)],-1); k=[]; i=0
        for q in W: d=np.hypot(*(Q[i:]-q).T); m=int(np.argmin(np.where(np.arange(len(d))*h<1.9*(np.hypot(*(q-W[max(0,len(k)-1)]))+40)+h,d,1e9)))+i; k.append(m); i=m
        N=len(A0)+n+len(A1); k=np.array(k)+len(A0); D3=sp.diags([-1,3,-3,1],[0,1,2,3],shape=(N-3,N))/h**2.5; C=sp.csr_matrix((np.sqrt(w*lam)*1e-3,(np.arange(len(k)),k)),shape=(len(k),N)); M=(D3.T@D3+C.T@C).tolil() if False else (D3.T@D3+C.T@C).tocsr(); R=C.T@(W*(np.sqrt(w*lam)*1e-3)[:,None]); f=np.r_[np.arange(len(A0)),np.arange(N-len(A1),N)].astype(int); v=np.vstack([A0,A1]); fr=np.setdiff1d(np.arange(N),f); X=np.zeros((N,2)); X[f]=v; r=R-(M[:,f]@v if len(f) else 0)
        for a in(0,1): X[fr,a]=spsolve(M[fr][:,fr].tocsc(),r[fr,a])
        P=X[len(A0):N-len(A1)] if len(A1) else X[len(A0):]
    return X
def bends(P):
    t=np.gradient(P,axis=0); a=np.unwrap(np.arctan2(t[:,1],t[:,0])); s=along(P); return np.gradient(a,s)
def envelope(s,g,G):
    """height with a slope of at most G that stays as near to the ground as possible"""
    lo,hi=g.copy(),g.copy(); ds=np.diff(s)*(G if np.ndim(G)==0 else .5*(G[1:]+G[:-1]))
    for i in range(1,len(s)): lo[i]=min(lo[i],lo[i-1]+ds[i-1]); hi[i]=max(hi[i],hi[i-1]-ds[i-1])
    for i in range(len(s)-2,-1,-1): lo[i]=min(lo[i],lo[i+1]+ds[i]); hi[i]=max(hi[i],hi[i+1]-ds[i])
    return .5*(lo+hi)
def soft(s,z,L):
    n=max(3,int(L/np.median(np.diff(s)))|1); k=np.hanning(n+2)[1:-1]; k/=k.sum(); p=np.r_[2*z[0]-z[n//2:0:-1],z,2*z[-1]-z[-2:-n//2-1:-1]]; return np.convolve(p,k,'valid')[:len(z)]
def base2(): q=np.load(V+'base2.npz'); return Grid(q['a'],float(q['x0']),float(q['y0']),float(q['st']))
# ------------------------------------------------------------------ the railway, from the upper tunnel down to the village.  d (old) = 0 at the tunnel mouth of the bridge
def _ring(cx,cy,r,a0,a1,n): t=np.radians(np.linspace(a0,a1,n)); return [(cx+r*np.cos(a),cy+r*np.sin(a)) for a in t]
UP=[(150,-214),(214,-268),(292,-316),(378,-352),(458,-400),(532,-470),(592,-556),(640,-644),(696,-730),(768,-802),(850,-866)]                    # above the bridge, away from it
DOWN=[(146,170),(196,212),(216,280),(212,350),(196,440),(170,560),(138,690),(102,820),(80,930),(74,1040),(82,1140),(64,1240),(32,1340),(12,1450),(12,1560),(28,1660),(60,1764),(114,1860),(200,1928),(300,1942),(396,1912),(480,1858),(566,1824),(660,1822),(760,1802),(850,1776)]
LOOP=_ring(880,1660,112,78,-122,7)
LOW=[(740,1684),(660,1782),(574,1908),(480,2004),(376,2070),(276,2130),(196,2214),(118,2296),(36,2348),(-50,2376),(-140,2385),(-200,2387),(-262,2389),(-330,2391),(-420,2393),(-500,2395)]
LA=1.2
STATION=(-128.,-262.)                                                          # platform between these x
class Rail:
    """x = metres downhill from the tunnel mouth at the bridge (negative: above it), P points, z height of the rails, k bends"""
    def __init__(s,G=None,h=4.,tune=10):
        d=np.arange(-12,372,h); f,_,_=rail(d); s.f=f; s.h=h; up=np.array(UP,float); dn=np.array(DOWN+LOOP+LOW,float); s.lay(up,dn); nl=len(LOOP)
        if G is None: return
        nd=len(DOWN); on=np.r_[np.arange(15,nd),np.arange(nd+nl+2,nd+nl+7)]          # places on open ground, moved until the ground has the height of the rail
        for _ in range(tune):
            for W,idx,bed in((up,range(3,len(up)-2),.6),(dn,on,.6)):
                for i in idx:
                    j=int(np.argmin(np.hypot(*(s.P-W[i]).T))); a,b=s.P[max(j-3,0)],s.P[min(j+3,len(s.P)-1)]; t=(b-a)/np.hypot(*(b-a)); n=np.array([t[1],-t[0]]); g=G(*(s.P[j]+n*np.array([-9,0,9])[:,None]).T); q=(g[2]-g[0])/18; e=s.z[j]+bed-g.mean(); W[i]+=n*np.clip(e/(q if abs(q)>.12 else np.copysign(.12,q)),-6,6)*.6
            for W,W0 in((up,np.array(UP,float)),(dn,np.array(DOWN+LOOP+LOW,float))): o=W-W0; q=o.copy(); q[1:-1]=.25*o[:-2]+.5*o[1:-1]+.25*o[2:]; W[:]=W0+q        # neighbours move together
            s.lay(up,dn)
        s.W=(up,dn)
    def lay(s,up,dn):
        f,h=s.f,s.h; u=curve(up,LA,h,(f[-4:],np.zeros((0,2))),w=np.r_[.3,np.ones(len(up)-1)])[4:]; w=np.ones(len(dn)); w[:2]=.15; v=curve(dn,LA,h,(f[3::-1],np.zeros((0,2))),w=w)[4:]; P=np.vstack([u[::-1],f[::-1],v]); s.i0=len(u)+len(f)-1-int(12/h); s.P=P; s.s=along(P); x=s.s-s.s[s.i0]; s.x=x; s.k=bends(P); st=int(np.argmin(np.where(x>3500,np.abs(P[:,0]-150),1e9))); s.foot=x[st]
        z=np.full(len(x),RZ); t=x<-250; z[t]=RZ+(-250-x[t])*.012; a=x>40; z[a]=np.maximum(RZ-(x[a]-40)*(RZ-26.)/(s.foot-40),26.); s.grade=(RZ-26.)/(s.foot-40); s.z=soft(x,z,70.); s.z[(x>-215)&(x<5)]=RZ
    def at(s,x): return np.stack([np.interp(x,s.x,s.P[:,0]),np.interp(x,s.x,s.P[:,1]),np.interp(x,s.x,s.z)],-1)
if __name__=='__main__':
    G=base2(); t0=time.time(); r=Rail(G); print('tuned',round(time.time()-t0,1),'s'); g=G(r.P[:,0],r.P[:,1]); np.savez(V+'rail.npz',P=r.P,x=r.x,z=r.z,k=r.k); print('length',int(r.s[-1]),'from the bridge to the end',int(r.x[-1]),'grade %.1f'%(r.grade*1000)); R=1/np.maximum(np.abs(r.k),1e-6); print('smallest radius',R[8:-8].min().round(0),'at',r.x[8:-8][np.argmin(R[8:-8])].round())
    for i in range(0,len(r.x),14): print('%6d  %5d %5d  rail %6.1f  ground %6.1f  %+6.1f  R %5d'%(r.x[i],*r.P[i],r.z[i],g[i],g[i]-r.z[i],min(R[i],9999)))
    if sys.argv[1]=='map':
        import landmap as M,PIL.Image as I; L=[(np.load(V+'stream.npy'),(0,60,255),1),(r.P,(220,0,0),2),(np.array(VI.SHORE)+[DX,DY],(255,0,255),1)]+[(np.array(q[1])+[DX,DY],(120,0,120),1) for q in VI.LANES.values()]
        for n,b in(('a',(-420,1600,1150,2560,.98)),('b',(-300,0,900,1600,.95)),('c',(-100,-1000,1100,200,1.1))):
            im,P=M.draw(G,*b,L); 
            for x in range(-1300,5000,100): i=int(np.argmin(abs(r.x-x))); cv2.circle(im,P(*r.P[i]),3,(220,0,0),-1); cv2.putText(im,'%d/%d'%(x,r.z[i]),(P(*r.P[i])[0]+4,P(*r.P[i])[1]+10),0,.32,(160,0,0),1,cv2.LINE_AA)
            I.fromarray(im).save(DEM+'w_%s.jpg'%n,quality=90)
