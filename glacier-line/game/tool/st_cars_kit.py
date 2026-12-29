"""shapes for the insides of the cars, made outside of Blender (numpy, numba): bodies described by their distance function, so that every edge has a radius, every joint a gap
and every seam a real groove; small mechanical parts come from geo.Kit. A model is written to geo/cars_<name>.npz, st_cars.py turns that into a library."""
import sys,os,math,time,ctypes; sys.dont_write_bytecode=True; B='/tmp/claude-0/s/952884577171/scratchpad/b3d/'; H=os.path.dirname(os.path.abspath(__file__))+'/'; sys.path[:0]=[B+'py',H]
import numpy as np,numba as nb,meshoptimizer as mo
from geo import Kit
from scipy.interpolate import CubicSpline,PchipInterpolator
A=np.asarray; TAU=2*math.pi
def nrm(v): v=A(v,float); return v/np.linalg.norm(v,axis=-1,keepdims=True)
# ------------------------------------------------ distance functions. P: (n,3)
def smin(a,b,k): h=np.maximum(k-np.abs(a-b),0)/k; return np.minimum(a,b)-h*h*k*.25
def smax(a,b,k): return -smin(-a,-b,k)
def ss(x,a,b): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def L(P,c,R=None):
    """points seen from the place c with the axes R (columns)"""
    Q=P-A(c,float); return Q if R is None else Q@A(R,float)
def box(P,c,half,r=.003,R=None):
    q=np.abs(L(P,c,R))-(A(half,float)-r); return np.linalg.norm(np.maximum(q,0),axis=1)+np.minimum(q.max(1),0)-r
def rr2(x,y,hx,hy,r): a,b=np.abs(x)-hx+r,np.abs(y)-hy+r; return np.hypot(np.maximum(a,0),np.maximum(b,0))+np.minimum(np.maximum(a,b),0)-r
def ext(d2,w,h,r=.002):
    """a flat figure with the distance d2 pulled to both sides by h along w, its edges rounded by r"""
    a,b=d2+r,np.abs(w)-h+r; return np.minimum(np.maximum(a,b),0)+np.hypot(np.maximum(a,0),np.maximum(b,0))-r
def caps(P,a,b,r,r1=None):
    a,b=A(a,float),A(b,float); d=b-a; t=np.clip((P-a)@d/(d@d),0,1); return np.linalg.norm(P-a-t[:,None]*d,axis=1)-(r if r1 is None else r+(r1-r)*t)
def cyl(P,c,n,rad,h,r=.002):
    n=nrm(n); q=P-A(c,float); w=q@n; return ext(np.linalg.norm(q-w[:,None]*n,axis=1)-rad,w,h,r)
@nb.njit(cache=True,fastmath=True)
def _poly(x,y,V):
    n=len(V); o=np.empty(len(x))
    for i in range(len(x)):
        d=1e18; s=1.
        j=n-1
        for k in range(n):
            ex,ey=V[j,0]-V[k,0],V[j,1]-V[k,1]; wx,wy=x[i]-V[k,0],y[i]-V[k,1]; t=(wx*ex+wy*ey)/(ex*ex+ey*ey+1e-18); t=min(max(t,0.),1.); bx,by=wx-ex*t,wy-ey*t; d=min(d,bx*bx+by*by)
            a=y[i]>=V[k,1]; b=y[i]<V[j,1]; c=ex*wy>ey*wx
            if (a and b and c) or (not a and not b and not c): s=-s
            j=k
        o[i]=s*math.sqrt(d)
    return o
def poly(x,y,V): return _poly(np.ascontiguousarray(x,float),np.ascontiguousarray(y,float),np.ascontiguousarray(V,float))
@nb.njit(cache=True,fastmath=True)
def _line(P,V):
    """distance to a polyline and how far along it"""
    n=len(V); o=np.empty(len(P)); u=np.empty(len(P))
    for i in range(len(P)):
        d=1e18; s=0.; at=0.
        for k in range(n-1):
            ex,ey,ez=V[k+1,0]-V[k,0],V[k+1,1]-V[k,1],V[k+1,2]-V[k,2]; q=ex*ex+ey*ey+ez*ez+1e-18; wx,wy,wz=P[i,0]-V[k,0],P[i,1]-V[k,1],P[i,2]-V[k,2]; t=min(max((wx*ex+wy*ey+wz*ez)/q,0.),1.); e=(wx-t*ex)**2+(wy-t*ey)**2+(wz-t*ez)**2; l=math.sqrt(q)
            if e<d: d=e; at=s+t*l
            s+=l
        o[i]=math.sqrt(d); u[i]=at
    return o,u
def line(P,V): return _line(np.ascontiguousarray(P,float),np.ascontiguousarray(V,float))
def groove(d,g,w,deep,k=.002):
    """a joint of the width w along the sheet g=0, `deep` into the body, with rounded shoulders"""
    return smax(d,np.minimum(w/2-np.abs(g),d+deep),k)
def soft(d,g,w,deep): return d+deep*np.exp(-(g/w)**2)                                  # a seam that pulls the cover in
def spl(P,n=60):
    P=A(P,float); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; return CubicSpline(d,P)(np.linspace(0,d[-1],n))
def curve(x,y): f=PchipInterpolator(A(x,float),A(y,float),extrapolate=False); a,b,ya,yb=x[0],x[-1],y[0],y[-1]; return lambda t:np.where(t<=a,ya,np.where(t>=b,yb,np.nan_to_num(f(np.clip(t,a,b)))))
def rnd(P,seed=0):
    """smooth noise, about -1 to 1, one wave per unit"""
    r=np.random.RandomState(seed); o=0.
    for _ in range(6): k=r.normal(size=3); k*=TAU*r.uniform(.6,1.4)/np.linalg.norm(k); o=o+np.sin(P@k+r.uniform(0,TAU))
    return o/2.6
def frame(n,up=(0,0,1)):
    """axes on a plane that looks to n: columns = to the right for somebody who looks at it, into the plane, up"""
    n=nrm(n); u=nrm(A(up,float)-n*(n@A(up,float))); return np.stack([np.cross(-n,u),-n,u],1)
# ------------------------------------------------ from the distance to a skin
@nb.njit(cache=True)
def _nets(D,h,lo):
    X,Y,Z=D.shape; I=np.full((X-1,Y-1,Z-1),-1,np.int32); V=[]; T=[]
    for i in range(X-1):
        for j in range(Y-1):
            for k in range(Z-1):
                n=0; sx=sy=sz=0.; s0=D[i,j,k]<0; same=True
                for a in range(2):
                    for b in range(2):
                        for c in range(2):
                            if (D[i+a,j+b,k+c]<0)!=s0: same=False
                if same: continue
                for a in range(2):
                    for b in range(2):
                        p,q=D[i,j+a,k+b],D[i+1,j+a,k+b]
                        if (p<0)!=(q<0): sx+=p/(p-q); sy+=a; sz+=b; n+=1
                        p,q=D[i+a,j,k+b],D[i+a,j+1,k+b]
                        if (p<0)!=(q<0): sy+=p/(p-q); sx+=a; sz+=b; n+=1
                        p,q=D[i+a,j+b,k],D[i+a,j+b,k+1]
                        if (p<0)!=(q<0): sz+=p/(p-q); sx+=a; sy+=b; n+=1
                I[i,j,k]=len(V); V.append((lo[0]+(i+sx/n)*h,lo[1]+(j+sy/n)*h,lo[2]+(k+sz/n)*h))
    def quad(a,b,c,d,flip):
        if a<0 or b<0 or c<0 or d<0: return
        if flip: a,b,c,d=d,c,b,a
        e=sum([(V[a][m]-V[c][m])**2 for m in range(3)]); f=sum([(V[b][m]-V[d][m])**2 for m in range(3)])
        if e<=f: T.append((a,b,c)); T.append((a,c,d))
        else: T.append((a,b,d)); T.append((b,c,d))
    for i in range(1,X-1):
        for j in range(1,Y-1):
            for k in range(1,Z-1):
                s=D[i,j,k]<0
                if s!=(D[i+1,j,k]<0): quad(I[i,j-1,k-1],I[i,j,k-1],I[i,j,k],I[i,j-1,k],not s)
                if s!=(D[i,j+1,k]<0): quad(I[i-1,j,k-1],I[i-1,j,k],I[i,j,k],I[i,j,k-1],not s)
                if s!=(D[i,j,k+1]<0): quad(I[i-1,j-1,k],I[i,j-1,k],I[i,j,k],I[i-1,j,k],not s)
    return V,T
NW=[.0015]                                                          # how much a wrong direction counts against a wrong place (metres)
def thin(out,i,p,n,err):
    """fewer triangles, places wrong by at most err metres (the wrapper of meshoptimizer passes sizes of the wrong width, so the call is made here)"""
    from meshoptimizer.simplifier import lib; F,S,U=ctypes.POINTER(ctypes.c_float),ctypes.c_size_t,ctypes.POINTER(ctypes.c_uint); w=np.full(3,NW[0]/np.ptp(p,0).max(),np.float32); f=lib.meshopt_simplifyWithAttributes; f.restype=S; a=lambda x,t:x.ctypes.data_as(t)
    return f(a(out,U),a(i,U),S(len(i)),a(p,F),S(len(p)),S(12),a(n,F),S(12),a(w,F),S(3),ctypes.POINTER(ctypes.c_ubyte)(),S(0),ctypes.c_float(err),ctypes.c_uint(4|8),F())
def ev(fn,P,n=250000): return np.concatenate([np.asarray(fn(P[i:i+n]),float) for i in range(0,len(P),n)]) if len(P) else np.zeros(0)
def grad(fn,P,e): return np.stack([ev(fn,P+d)-ev(fn,P-d) for d in np.eye(3)*e],1)/(2*e)
def skin(fn,lo,hi,h,err=.00012,cav=.007,keep=None):
    """the surface fn=0 inside a box: points, directions, triangles and how deep in a hollow each point lies"""
    lo,hi=A(lo,float)-2.3*h,A(hi,float)+2.3*h; N=8; nb_=np.maximum(np.ceil((hi-lo)/(h*N)).astype(int),1); D=np.empty(nb_*N+1,np.float32); G=np.stack(np.meshgrid(*[np.arange(k) for k in nb_],indexing='ij'),-1).reshape(-1,3); c=ev(fn,lo+(G+.5)*N*h); far=1.5*N*h*math.sqrt(3)/2
    big=np.repeat(np.repeat(np.repeat(np.where(c<0,-1.,1.).reshape(nb_),N,0),N,1),N,2); D[...]=1; D[:-1,:-1,:-1]=big; act=G[np.abs(c)<far]; o=np.stack(np.meshgrid(*[np.arange(N+1)]*3,indexing='ij'),-1).reshape(-1,3)
    for s in range(0,len(act),400): g=(act[s:s+400,None]*N+o).reshape(-1,3); D[g[:,0],g[:,1],g[:,2]]=ev(fn,lo+g*h)
    V,T=_nets(D,h,lo); assert len(T),'nothing there'; V,T=np.array(V),np.array(T,np.int64); P=V.copy()
    for _ in range(4):
        d=ev(fn,P); g=grad(fn,P,h*.12); s=np.clip(d/np.maximum(np.linalg.norm(g,axis=1),.3),-.5*h,.5*h); P=P-s[:,None]*g/np.maximum(np.linalg.norm(g,axis=1),1e-6)[:,None]; m=P-V; l=np.linalg.norm(m,axis=1); P=V+m*np.minimum(1,.8*h/np.maximum(l,1e-9))[:,None]
    n=nrm(grad(fn,P,max(h*.12,.00012))+1e-12); i=T.reshape(-1).astype(np.uint32); out=np.zeros(len(i),np.uint32)
    if err: k=thin(out,i,P.astype(np.float32).copy(),n.astype(np.float32).copy(),float(err)); i=out[:k]
    u,r=np.unique(i,return_inverse=True); P,n=P[u],n[u]; T=r.reshape(-1,3); q=np.clip(1-ev(fn,P+n*cav)/cav,0,1); q=np.maximum(q,.8*np.clip(1-ev(fn,P+n*3*cav)/(3*cav),0,1))
    if type(keep) is tuple:                                                              # (function, level): only what lies above the level, and the edge exactly on it: whoever drops whole triangles leaves an edge of teeth
        f,l=keep; d=ev(f,P)-l; T=T[(d[T]>0).any(1)]; b=d<0; g=grad(f,P[b],h*.12); P[b]-=(d[b]/np.maximum((g*g).sum(1),.25))[:,None]*g; u,r=np.unique(T,return_inverse=True); P,n,q,T=P[u],n[u],q[u],r.reshape(-1,3)
    elif keep is not None: k=keep(P[T].mean(1)); T=T[k]; u,r=np.unique(T,return_inverse=True); P,n,q,T=P[u],n[u],q[u],r.reshape(-1,3)
    return P,n,T,q
class Model:
    """one model of the game: skins (with their own directions), kits and flat pictures"""
    def __init__(s,name): s.name=name; s.S=[]; s.mats=[]; s.K=Kit(); s.flat=[]; s.t=time.time()
    def m(s,n): s.mats.append(n) if n not in s.mats else None; return s.mats.index(n)
    def body(s,fn,lo,hi,h,mat,wear=None,err=.00012,cav=.007,keep=None,both=False,say=''):
        """wear: function of points and directions, 0 to 1, how much hands and shoes have polished it. both: also mirrored to the other side (x -> -x)"""
        if mat in('gloss','satin','chrome','bakelite'): err=err*.25                     # what mirrors shows every bend
        old=NW[0]; NW[0]=old*(6 if mat in('gloss','satin','chrome','bakelite') else 1); P,n,T,q=skin(fn,lo,hi,h,err,cav,keep); NW[0]=old; a=np.zeros(len(P)) if wear is None else np.clip(wear(P,n),0,1); s.S.append((P,n,T,a,q,s.m(mat)))
        if both: s.S.append((P*[-1,1,1],n*[-1,1,1],T[:,::-1],a,q,s.m(mat)))
        print('  %-10s %-14s %-12s %7d triangles %5.1f s'%(s.name,say,mat,len(T)*(2 if both else 1),time.time()-s.t),flush=True); return fn
    def pic(s,o,R,w,h,uv,mat,off=.0004,n=1,bow=0.):
        """a print: o its middle, R axes as frame() gives them, uv = u0,v0,u1,v1 in the picture (from its upper left corner, 0 to 1)"""
        x,z=np.meshgrid(np.linspace(-.5,.5,n+1),np.linspace(-.5,.5,n+1)); R=A(R,float); p=A(o,float)+x.reshape(-1,1)*w*R[:,0]+z.reshape(-1,1)*h*R[:,2]-R[:,1]*(off+bow*(1-4*x.reshape(-1,1)**2)); u=np.stack([uv[0]+(x.ravel()+.5)*(uv[2]-uv[0]),1-(uv[3]+(z.ravel()+.5)*(uv[1]-uv[3]))],1); i=np.arange(n*(n+1)).reshape(n,n+1)[:,:-1].ravel(); q=np.stack([i,i+1,i+n+2,i+n+1],1); s.flat.append((p,q,u,s.m(mat)))
    def disc(s,o,R,r,uvc,uvr,mat,off=.0004,n=64):
        """a round print: uvc its middle in the picture, uvr its radius there (u, v)"""
        R=A(R,float); t=np.arange(n)*TAU/n; p=np.concatenate([[[0,0]],np.stack([np.sin(t),np.cos(t)],1)]); v=A(o,float)+p[:,:1]*r*R[:,0]+p[:,1:]*r*R[:,2]-R[:,1]*off; u=np.stack([uvc[0]+p[:,0]*uvr[0],1-(uvc[1]-p[:,1]*uvr[1])],1); i=np.arange(n); s.flat.append((v,np.stack([np.zeros(n,int),1+(i+1)%n,1+i,1+i],1),u,s.m(mat)))
    def stitch(s,P,N,mat='thread',step=.0062,long=.0046,r=.00045,sink=.0002):
        """a row of stitches along the points P with the directions N of the surface: every one dives in at both ends"""
        P,N=A(P,float),nrm(N); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; k=int(d[-1]/step); m=s.m(mat); f=lambda X,t:np.stack([np.interp(t,d,X[:,j]) for j in range(3)],-1); w=np.array([-.5,-.42,-.2,.2,.42,.5]); hgt=np.array([-.0012,.0002,.0006,.0006,.0002,-.0012])-sink
        for i in range(k): t=(i+.5)*d[-1]/k+w*long; s.K.tube(f(P,t)+f(N,t)*hgt[:,None],r,6,m)
    def save(s):
        d={}; off=0; V,N,T,a,q,M=[],[],[],[],[],[]
        for P,n,t,wa,cv,m in s.S: V.append(P); N.append(n); T.append(t+off); a.append(wa); q.append(cv); M.append(np.full(len(t),m)); off+=len(P)
        if V: d.update(sv=np.concatenate(V).astype(np.float32),sn=np.concatenate(N).astype(np.float32),st=np.concatenate(T).astype(np.int32),sa=np.concatenate(a).astype(np.float32),sc=np.concatenate(q).astype(np.float32),sm=np.concatenate(M).astype(np.int32))
        if s.K.V:
            from st_cars_turn import rightway; rightway(s.K); k=s.K.arrays(); d.update({'k'+x:k[x] for x in 'vqma'})
        if s.flat: o=np.cumsum([0]+[len(f[0]) for f in s.flat]); d.update(fv=np.concatenate([f[0] for f in s.flat]).astype(np.float32),fq=np.concatenate([f[1]+o[i] for i,f in enumerate(s.flat)]).astype(np.int32),fu=np.concatenate([f[2] for f in s.flat]).astype(np.float32),fm=np.concatenate([np.full(len(f[1]),f[3]) for f in s.flat]).astype(np.int32))
        os.makedirs(B+'geo',exist_ok=True); np.savez(B+'geo/cars_%s.npz'%s.name,mats=np.array(s.mats),**d); print('MODEL %-22s skins %7d  kit %7d triangles  %.0f s'%(s.name,sum(len(x[2]) for x in s.S),2*sum(len(x) for x in s.K.Q),time.time()-s.t),flush=True)
# ------------------------------------------------ small parts that every car needs (into a kit)
def knob(K,p,n,r,h,m,ribs=0,mark=None,R=None):
    """a turning knob that stands h high on the plane at p; ribs along its side; mark: material of the line on it"""
    n=nrm(n); K.lathe(p,n,[(0,r*1.06),(h*.12,r*1.06),(h*.2,r),(h*.86,r*.95),(h*.95,r*.91),(h,r*.82),(h*.985,r*.6),(h*.98,0)],48,m)
    F=frame(n) if R is None else A(R)
    for i in range(ribs): a=i*TAU/ribs; e=F[:,0]*math.sin(a)+F[:,2]*math.cos(a); K.box(A(p)+n*h*.52+e*r*.975,(r*TAU/ribs*.45,.0012,h*.62),np.stack([np.cross(n,e),e,n],1),bev=.0004,m=m)
    if mark is not None: K.box(A(p)+n*(h*.985+.0002)+F[:,2]*r*.58,(r*.10,r*.5,.0008),np.stack([F[:,0],F[:,2],n],1),m=mark)
def screwhead(K,p,n,r=.0032,m=0,a=.4,slot='cross',dark=None):
    n=nrm(n); K.lathe(p,n,[(-.0005,r),(r*.10,r),(r*.32,r*.86),(r*.46,r*.55),(r*.5,0)],18,m); F=frame(n); e=F[:,0]*math.cos(a)+F[:,2]*math.sin(a); f=np.cross(n,e); d=m if dark is None else dark
    for u,w in(((e,f),(f,e)) if slot=='cross' else ((e,f),)): K.box(A(p)+n*r*.44,(r*1.05,r*.22,r*.16),np.stack([u,w,n],1),m=d)
def nut(K,p,n,r,h,m): n=nrm(n); K.cyl(A(p),A(p)+n*h,r,6,m=m)
def rows(lo,hi,n): return np.linspace(lo,hi,n)
def slat(K,c,R,w,d,t,m,bev=None): K.box(c,(w,d,t),R,bev=t*.45 if bev is None else bev,m=m)
def shade(fn,P,N,far=.03): return np.clip(1-ev(fn,P+N*far)/far,0,1)
