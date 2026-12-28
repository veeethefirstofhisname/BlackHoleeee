"""what all parts of the package gallery share: the axis of the gallery as a smooth curve, the zero points of the models, broken rock as a field, skins of fields, cutting and thinning of meshes, concrete that was cast against boards.
u = metre along the gallery, n = metres to the right of its middle, h = metres above its floor line; cross sections are plumb"""
import os,time,glob; os.environ.setdefault('NUMBA_CACHE_DIR','/tmp/claude-0/s/952884577171/scratchpad/nbcache')
from st_lib import *
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
import numba as nb, meshoptimizer as mo, ctypes as ct
_f=mo.simplifier.lib.meshopt_simplifyWithAttributes; _u,_p=ct.c_size_t,ct.POINTER; _f.argtypes=[_p(ct.c_uint),_p(ct.c_uint),_u,_p(ct.c_float),_u,_u,_p(ct.c_float),_u,_p(ct.c_float),_u,_p(ct.c_ubyte),_u,ct.c_float,ct.c_uint,_p(ct.c_float)]; _f.restype=_u      # the wrapper forgets the types
from noise import fbm, ridged, ss, _h
import geo; from geo import Kit
def _box_repaired():
    """in geo.py the twelve slanted edges of Kit.box look inwards. They are turned here, as long as geo.py is as it is"""
    K=Kit(); K.box((0,0,0),(1,1,1),bev=.1); v,q=np.asarray(K.V[0]),np.asarray(K.Q[0]); n=np.cross(v[q[:,1]]-v[q[:,0]],v[q[:,2]]-v[q[:,0]]); wrong=(n*v[q].mean(1)).sum(1)<0
    if not wrong.any(): return
    old=Kit.box
    def box(s,c,size,R=None,bev=0.,m=None,a=None):
        old(s,c,size,R,bev,m,a); q=s.Q[-1]
        if len(q)==len(wrong): t=wrong&(q[:,2]!=q[:,3]); q=q.copy(); q[t]=q[t][:,::-1]; s.Q[-1]=q
        return s
    Kit.box=box
_box_repaired()
WORK='/tmp/claude-0/s/952884577171/scratchpad/work/st_gallery/kept/'                 # only for results that take long; everything is made again when it is gone
Z3=np.array([0.,0.,1.])
class Way:
    """a line of the game as a smooth curve; frames are plumb"""
    def __init__(s,name,skip=2): x,p=line(name); i=np.unique(np.r_[np.arange(0,len(x),skip),len(x)-1]); s.x=x[i]; s.c=CubicSpline(x[i],p[i],axis=0); s.a,s.b=float(x[0]),float(x[-1])
    def p(s,u): u=np.asarray(u,float); e=np.clip(u,s.a,s.b); return s.c(e)+s.c(e,1)*(u-e)[...,None]
    def slope(s,u): return s.c(np.clip(np.asarray(u,float),s.a,s.b),1)
    def ahead(s,u): d=s.slope(u).copy(); d[...,2]=0; return d/np.linalg.norm(d,axis=-1,keepdims=True)
    def right(s,u): d=s.ahead(u); return np.stack([d[...,1],-d[...,0],0*d[...,0]],-1)
    def __call__(s,u,n=0.,h=0.): u,n,h=np.broadcast_arrays(np.asarray(u,float),np.asarray(n,float),np.asarray(h,float)); q=s.p(u)+s.right(u)*n[...,None]; q[...,2]+=h; return q
    def M(s,u,n=0.,h=0.,yaw=0.):
        """place and axes (right, ahead, up) at one metre, 3x4. yaw turns to the right"""
        r,d=s.right(u),s.ahead(u); w=np.radians(yaw); return np.c_[np.stack([r*np.cos(w)-d*np.sin(w),d*np.cos(w)+r*np.sin(w),Z3],1),s(u,n,h)]
    def find(s,p,it=6):
        """metre, right, height above the line of points of the valley"""
        p=np.asarray(p,float); k=np.arange(s.a,s.b+.5,1.); q=s.p(k); u=k[cKDTree(q[:,:2]).query(p[...,:2])[1]].astype(float)
        for _ in range(it): d=s.slope(u); d2=d[...,:2]; u=u+((p[...,:2]-s.p(u)[...,:2])*d2).sum(-1)/(d2*d2).sum(-1)
        q=p-s.p(u); return u,(q*s.right(u)).sum(-1),q[...,2]
WAY=Way('path_gallery'); LEDGE=Way('path_ledge')
move=lambda x,y,z: np.c_[np.eye(3),[x,y,z]]
MG=move(130.,210.,260.); MO=move(50.,150.,250.); MP=move(22.,222.,228.); MS=move(-5.,258.,214.)            # zero points of the models: gallery with the hollow, ledge, footpath, stones in the stream. None is turned
def back(M,p): M=np.asarray(M,float); return (np.asarray(p,float)-M[:,3])@M[:,:3]       # a point of the valley seen from M
def inv(M,N): M,N=np.asarray(M,float),np.asarray(N,float); return np.c_[M[:,:3].T@N[:,:3],back(M,N[:,3])]                                   # the frame N seen from M
def G(u,n=0.,h=0.): return WAY(u,n,h)-MG[:,3]                                            # a point of the gallery in the frame of its models
# ---- broken rock: neighbouring faces lie at the same few angles
JOINTS=np.array([(.16,.30,.94),(.93,.25,-.10),(-.28,.95,.12),(.55,-.60,.45)]); JOINTS/=np.linalg.norm(JOINTS,axis=1,keepdims=True)
BEDS=np.array([(.10,.06,.99),(.10,.06,.99),(.97,.20,-.08),(-.22,.97,.04)]); BEDS/=np.linalg.norm(BEDS,axis=1,keepdims=True)          # limestone: beds that lie nearly flat, two sets of cracks across them
@nb.njit(cache=True)
def _offset(h1,vx,vy,vz,seed,J,jit):
    k=_h(h1&0xffff,h1>>16,7,seed+3); g=J[k%len(J)]; s=1. if (k>>8)&1 else -1.; jx=((k>>9)&127)/127.-.5; jy=((k>>16)&127)/127.-.5; jz=((k>>23)&127)/127.-.5
    return ((k&1023)/1023.-.5)+(vx*(g[0]*s+jx*jit)+vy*(g[1]*s+jy*jit)+vz*(g[2]*s+jz*jit))*.9,(k&0xffff)/65535.
@nb.njit(cache=True)
def _blocks(X,Y,Z,seed,J,jit,wid):
    n=X.size; D=np.empty(n,np.float32); C=np.empty(n,np.float32); I=np.empty(n,np.float32)
    for i in range(n):
        x,y,z=X[i],Y[i],Z[i]; a=int(np.floor(x)); b=int(np.floor(y)); c=int(np.floor(z)); d1=9.; d2=9.; h1=0; h2=0; vx=vy=vz=0.; wx=wy=wz=0.
        for p in range(-1,2):
            for q in range(-1,2):
                for r in range(-1,2):
                    h=_h(a+p,b+q,c+r,seed); ex=x-(a+p+(h&1023)/1023.); ey=y-(b+q+((h>>10)&1023)/1023.); ez=z-(c+r+((h>>20)&1023)/1023.); d=ex*ex+ey*ey+ez*ez
                    if d<d1: d2=d1; h2=h1; wx,wy,wz=vx,vy,vz; d1=d; h1=h; vx,vy,vz=ex,ey,ez
                    elif d<d2: d2=d; h2=h; wx,wy,wz=ex,ey,ez
        o,I[i]=_offset(h1,vx,vy,vz,seed,J,jit); g=np.sqrt(d2)-np.sqrt(d1); C[i]=max(0.,1.-g/.10); t=g/wid
        if t<1.: o2,_=_offset(h2,wx,wy,wz,seed,J,jit); t=.5+.5*t*t*(3-2*t); o=o*t+o2*(1-t)                   # over the border one face runs into the other, so that it can be drawn without teeth
        D[i]=o
    return D,C,I
def blocks(P,cell,seed,jit=.5,stretch=(1,1,1),J=JOINTS,soft=.05):
    """(offset about -.9 to .9, nearness of a crack, number of the block). soft: metres in which one face runs into the next"""
    Q=np.asarray(P,np.float64)/cell/np.asarray(stretch); return _blocks(Q[:,0].copy(),Q[:,1].copy(),Q[:,2].copy(),seed,J,jit,soft/cell)
def broken(P,seed=3,size=1.,big=0.):
    """how deep a blasted face lies behind its clear profile at the points P (metres), and its cracks. size: how rough; big: 0..1 adds blocks of two metres"""
    o=np.array([seed*37.,seed*11.,seed*5.]); x,y,z=P[:,0],P[:,1],P[:,2]; Q=P+o+np.stack([fbm(x,y,z,scale=.8,oct=2,seed=seed+k)*.13+fbm(x,y,z,scale=.22,oct=2,seed=seed+k+4)*.035 for k in(31,32,33)],1); a,c1,_=blocks(Q,1.02,seed,.75,(1.2,1,.95)); b,c2,i2=blocks(Q,.43,seed+50,1.25,soft=.022); c,c3,i3=blocks(Q,.185,seed+90,1.7,soft=.012); e_,_,_=blocks(Q,.082,seed+140,1.5,(1.3,1.1,.8),soft=.007); m=ss(-.25,.30,fbm(x,y,z,scale=.9,oct=2,seed=seed+12))        # m: some faces broke smooth, others into splinters
    r=.27+a*.235+b*.088*(.55+.75*m)+c*.032*(.30+1.0*m)+e_*.0085*(.35+.9*m)+fbm(x,y,z,scale=.10,oct=4,seed=seed)*.010+np.abs(fbm(x,y,z,scale=.26,oct=3,seed=seed+15))*.030+fbm(x,y,z,scale=2.6,oct=2,seed=seed+7)*.15; k=np.clip(c1*.9+c2*.55+c3*.15*m,0,1)
    if np.any(big): e,c4,_=blocks(Q,2.1,seed+120,.7,(1.3,1,.8)); r=r+e*.24*big; k=np.maximum(k,c4*np.broadcast_to(big,k.shape))
    return np.maximum(r*size,.040+.02*b),k
def bedded(P,seed=5,size=1.):
    """limestone that was not blasted but broke along its beds and cracks: (offset about -.35 to .35, cracks). For P in metres of the valley"""
    o=np.array([seed*31.,seed*17.,0.]); Q=P+o+np.stack([fbm(P[:,0],P[:,1],P[:,2],scale=1.4,oct=2,seed=seed+k)*.16 for k in(41,42,43)],1); a,c1,_=blocks(Q,.85,seed,.18,(1.5,1.4,.55),BEDS,.06); b,c2,_=blocks(Q,.36,seed+60,.28,(1.5,1.4,.55),BEDS,.045); c,c3,_=blocks(Q,.13,seed+80,.5,(1.4,1.3,.7),BEDS,.026)
    return (a*.27+b*.115+c*.030+fbm(P[:,0],P[:,1],P[:,2],scale=.10,oct=4,seed=seed)*.014+fbm(P[:,0],P[:,1],P[:,2],scale=3.,oct=2,seed=seed+9)*.16)*size,np.clip(c1*.9+c2*.6+c3*.25,0,1)
# ---- skins of fields
@nb.njit(cache=True)
def _nets(F,lx,ly,lz,h):
    nx,ny,nz=F.shape; I=np.full((nx-1,ny-1,nz-1),-1,np.int32); n=0
    for i in range(nx-1):
        for j in range(ny-1):
            for k in range(nz-1):
                s=0
                for a in range(2):
                    for b in range(2):
                        for c in range(2): s+=F[i+a,j+b,k+c]>0
                if 0<s<8: I[i,j,k]=n; n+=1
    V=np.empty((n,3),np.float64); m=0
    for i in range(nx-1):
        for j in range(ny-1):
            for k in range(nz-1):
                q=I[i,j,k]
                if q<0: continue
                x=y=z=0.; t=0
                for a in range(2):
                    for b in range(2):
                        for c in range(2):
                            f0=F[i+a,j+b,k+c]
                            if a==0:
                                f1=F[i+1,j+b,k+c]
                                if (f0>0)!=(f1>0): x+=f0/(f0-f1); y+=b; z+=c; t+=1
                            if b==0:
                                f1=F[i+a,j+1,k+c]
                                if (f0>0)!=(f1>0): x+=a; y+=f0/(f0-f1); z+=c; t+=1
                            if c==0:
                                f1=F[i+a,j+b,k+1]
                                if (f0>0)!=(f1>0): x+=a; y+=b; z+=f0/(f0-f1); t+=1
                V[q,0]=lx+(i+x/t)*h; V[q,1]=ly+(j+y/t)*h; V[q,2]=lz+(k+z/t)*h
    Q=np.empty((3*n+8,4),np.int32)
    for i in range(1,nx-1):
        for j in range(1,ny-1):
            for k in range(1,nz-1):
                f0=F[i,j,k]>0
                for ax in range(3):
                    f1=F[i+(ax==0),j+(ax==1),k+(ax==2)]>0
                    if f0==f1: continue
                    if ax==0: a,b,c,d=I[i,j-1,k-1],I[i,j,k-1],I[i,j,k],I[i,j-1,k]
                    elif ax==1: a,b,c,d=I[i-1,j,k-1],I[i-1,j,k],I[i,j,k],I[i,j,k-1]
                    else: a,b,c,d=I[i-1,j-1,k],I[i,j-1,k],I[i,j,k],I[i-1,j,k]
                    if min(a,b,c,d)<0: continue
                    if f0: a,b,c,d=d,c,b,a
                    if m>=len(Q): return V,Q[:0]
                    Q[m,0]=a; Q[m,1]=b; Q[m,2]=c; Q[m,3]=d; m+=1
    return V,Q[:m]
def nets(F,lo,h):
    """the skin where the field F (points lo + index*h) changes its sign, seen from the side where F is positive. Gives points and triangles, every four sided cell cut along its shorter diagonal"""
    V,Q=_nets(np.asarray(F,np.float32),float(lo[0]),float(lo[1]),float(lo[2]),float(h)); Q=Q.astype(np.int64); d1=np.linalg.norm(V[Q[:,0]]-V[Q[:,2]],axis=1); d2=np.linalg.norm(V[Q[:,1]]-V[Q[:,3]],axis=1); s=d1<=d2; return V,np.concatenate([np.where(s[:,None],Q[:,[0,1,2]],Q[:,[0,1,3]]),np.where(s[:,None],Q[:,[0,2,3]],Q[:,[1,2,3]])])
def lattice(lo,hi,h): lo=np.asarray(lo,float); n=np.ceil((np.asarray(hi,float)-lo)/h).astype(int)+1; return lo,tuple(n),lambda I:lo+np.stack(np.unravel_index(I,tuple(n)),-1)*h
smin=lambda a,b,k: np.minimum(a,b)-np.maximum(k-np.abs(a-b),0)**2/(4*k)                  # the smaller one, with a round corner of the size k
# ---- meshes: triangles with layers
def normals(v,f): A_,B_,C=(v[f[:,i]] for i in(0,1,2)); fn=np.cross(B_-A_,C-A_); n=np.stack([np.bincount(f.ravel(),np.repeat(fn[:,k],3),len(v)) for k in(0,1,2)],1); return n/(np.linalg.norm(n,axis=1,keepdims=True)+1e-12)
def tidy(v,f,L): u=np.unique(f); r=np.zeros(len(v),np.int64); r[u]=np.arange(len(u)); return v[u],r[f],L[u]
def pieces(v,f):
    """number of the closed or open piece to which every triangle belongs"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    E=np.concatenate([f[:,[0,1]],f[:,[1,2]]]); N=len(v); _,l=connected_components(coo_matrix((np.ones(len(E)),(E[:,0],E[:,1])),shape=(N,N)),directed=False); return l[f[:,0]]
def grown(v,f,least=60):
    """without crumbs"""
    l=pieces(v,f); n=np.bincount(l); return f[n[l]>=least]
def thin(v,f,L,err=.005,wn=.006,wl=.02,lock=True):
    """fewer triangles where nothing is lost (metres of error). wl: weight of the layers, one number or one for each"""
    n=normals(v,f); out=np.empty(f.size,np.uint32); rr=np.zeros(1,np.float32); o=mo.SIMPLIFY_ERROR_ABSOLUTE|(mo.SIMPLIFY_LOCK_BORDER if lock else 0); L=np.asarray(L,float).reshape(len(v),-1); c=mo.simplify_with_attributes(out,f.astype(np.uint32).reshape(-1).copy(),v.astype(np.float32),np.c_[n,L].astype(np.float32).copy(),np.r_[np.full(3,wn),np.broadcast_to(np.asarray(wl,float),L.shape[1])].astype(np.float32),target_index_count=0,target_error=err,options=o,result_error=rr); return tidy(v,out[:c].reshape(-1,3).astype(np.int64),L)
def cut(v,f,L,g):
    """keeps the side where g (one number per point) is positive; triangles across the border are cut exactly there. Gives points, triangles, layers and the points on the new edge"""
    v,f,L,g=np.asarray(v,float),np.asarray(f,np.int64),np.asarray(L,float).reshape(len(v),-1),np.where(np.abs(g)<1e-7,1e-7,np.asarray(g,float)); s=g[f]>0; k=s.sum(1); F=[f[k==3]]; V=[v]; A_=[L]; m=len(v); edge=np.zeros(0,int); q=f[(k==1)|(k==2)]; t=s[(k==1)|(k==2)]
    if len(q):
        one=t.sum(1)==1; odd=np.where(one,t.argmax(1),(~t).argmax(1)); i=np.arange(len(q)); a,b,c=q[i,odd],q[i,(odd+1)%3],q[i,(odd+2)%3]; E=np.sort(np.concatenate([np.c_[a,b],np.c_[a,c]]),1); key=E[:,0]*m+E[:,1]; u,ix,iv=np.unique(key,return_index=True,return_inverse=True); p,r=E[ix,0],E[ix,1]; w=(g[p]/(g[p]-g[r]))[:,None]; V.append(v[p]*(1-w)+v[r]*w); A_.append(L[p]*(1-w)+L[r]*w); edge=m+np.arange(len(u)); ab,ac=m+iv[:len(q)],m+iv[len(q):]
        F+=[np.stack([a,ab,ac],1)[one],np.stack([ab,b,c],1)[~one],np.stack([ab,c,ac],1)[~one]]
    v,f,L=np.concatenate(V),np.concatenate(F),np.concatenate(A_); u=np.unique(f); r=np.full(len(v),-1); r[u]=np.arange(len(u)); e=r[edge]; return v[u],r[f],L[u],e[e>=0]
def gridf(nx,ny,flip=False): i=np.arange((nx-1)*(ny-1)); r,c=divmod(i,ny-1); a=r*ny+c; f=np.concatenate([np.stack([a,a+1,a+ny+1],1),np.stack([a,a+ny+1,a+ny],1)]); return f[:,::-1] if flip else f
def facing(v,f,want):
    """turns the whole mesh so that it looks along want (3,) or (points,3) on average"""
    n=normals(v,f); return f if (n*want).sum(1).mean()>0 else f[:,::-1]
def join(parts):
    """several (v,f,L) become one"""
    n=0; V,F,A_=[],[],[]
    for v,f,L in parts: V.append(v); F.append(f+n); A_.append(L); n+=len(v)
    return np.concatenate(V),np.concatenate(F),np.concatenate(A_)
def kept(name,make,*src):
    """a result that takes long: made once for every state of the functions it depends on"""
    import hashlib,pickle,inspect; h=hashlib.md5(''.join(q if isinstance(q,str) else repr(q) if isinstance(q,(int,float,tuple)) else inspect.getsource(q) for q in src).encode()).hexdigest()[:12]; p=WORK+'%s_%s.pkl'%(name,h)
    if os.path.exists(p): return pickle.load(open(p,'rb'))
    r=make()
    if os.path.isdir(WORK): [os.remove(q) for q in glob.glob(WORK+name+'_????????????.pkl')]; pickle.dump(r,open(p+'.new','wb'),4); os.replace(p+'.new',p)
    return r
# ---- concrete that was cast against rough boards
def boards(fun,s0,s1,t0,t1,seed,w=(.105,.155),sect=4.25,step=.16,ties=None,fin=.0026,rough=1.,s_joint=None):
    """a surface of boards that run along s: fun(s,t) -> (places, directions out of the concrete). Every board of every section is a strip of its own: seams where the mortar ran out, boards not quite level, joints between the sections.
    ties: (list of t, distance in s) of the holes where the forms were tied, rust runs from them. Gives points, triangles, layers (a tone cr cav wet) and texture places (across, along)"""
    g=np.random.default_rng(seed); T=[t0]
    while T[-1]<t1-w[0]*.9: T.append(min(T[-1]+g.uniform(*w),t1))
    if t1-T[-1]>1e-6: T[-1]=t1
    T=np.array(T); nb_=len(T)-1; J=s_joint if s_joint is not None else np.linspace(s0,s1,max(int(round((s1-s0)/sect)),1)+1); V,F,L,UV=[],[],[],[]; n=0; lv=g.normal(0,1.,(len(J)-1,nb_)); lv+=np.roll(lv,1,1)*.4
    for j,(a,b) in enumerate(zip(J[:-1],J[1:])):
        s=np.linspace(a,b,max(int((b-a)/step),2)+1); s=np.r_[a,a+.007,s[1:-1],b-.007,b]
        if ties: c=np.arange(a+ties[1]*.5,b-.1,ties[1]); s=np.unique(np.round(np.concatenate([s,*[c+q for q in(-.055,-.018,.0,.018,.055)]]),4))
        m=len(s); e=np.clip(np.minimum(s-a,b-s)/.007,0,1); off=(lv[j]*.0011+g.normal(0,.0022))*rough
        for k in range(nb_):
            p,q=T[k],T[k+1]; h=min(.0065,(q-p)*.2); t=np.array([p,p+h,q-h,q]); S_,T_=np.meshgrid(s,t,indexing='ij'); P,N=fun(S_.ravel(),T_.ravel()); up=lambda x,i:fin*np.clip(fbm(x*1.,x*0+T[i]*7.3,0.,scale=.45,oct=4,seed=seed%97+5)*2.2+.35,-.35,1.5)
            d=np.stack([up(s,k),off[k]*e,off[k]*e,up(s,k+1)],1)+(fbm(s*1.,s*0+k*3.1,0.,scale=.8,oct=2,seed=seed%89+1)*.0016*rough)[:,None]*np.array([0,1.,1.,0])-((1-e)*.0055)[:,None]; big=fbm(P[:,0],P[:,1],P[:,2],scale=1.5,oct=3,seed=seed%83+2)*.007*rough; V.append(P+N*(d.ravel()+big)[:,None])
            f=gridf(m,4); c0=np.zeros((m,4)); c0[:,[0,3]]=np.clip(.42-np.stack([up(s,k),up(s,k+1)],1)/fin*.9,0,.8); c0=np.maximum(c0,(1-e)[:,None]*.85); rust=np.zeros((m,4))
            if ties:
                for y in ties[0]:
                    if p<y+.02 and q>y-1.1: r_=1-ss(0,1.05,np.clip(y-t,-1,2)); r_=np.where(t>y+.05,0,r_); near=np.exp(-((((s[:,None]-c[None])/.020)**2).min(1) if len(c) else 9+0*s)); st_=np.array([g.random(len(c))]); w_=np.interp(s,c,st_[0]) if len(c) else 0*s; rust=np.maximum(rust,(near*(w_>.25))[:,None]*r_[None])
            F.append(f+n); L.append(np.stack([np.full(4*m,np.clip(.5+.22*g.normal(),0,1)),0*S_.ravel(),c0.ravel(),rust.ravel(),0*S_.ravel()],1)); UV.append(np.stack([T_.ravel()-p+g.uniform(0,3),S_.ravel()-a+g.uniform(0,3)],1)); n+=4*m
    v,f,L,UV=np.concatenate(V),np.concatenate(F),np.concatenate(L),np.concatenate(UV); P,N=fun(np.array([(s0+s1)/2]),np.array([(t0+t1)/2])); i=np.linalg.norm(v[f].mean(1)-P,axis=1).argmin(); fn=np.cross(v[f[i,1]]-v[f[i,0]],v[f[i,2]]-v[f[i,0]]); f=f if fn@N[0]>0 else f[:,::-1]; return v,f,L,UV
def chamfer(path,out,into,c=.016,seed=0,st=.05):
    """the broken-off edge where two walls of concrete meet: path (k,3), out (k,3) or (3,): away from the opening in the first wall, into: into its depth. Covers the joint on both sides. Gives points, triangles, layers (a tone cr cav wet), texture places"""
    p=np.asarray(path,float); o=np.broadcast_to(np.asarray(out,float),p.shape); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; q=np.unique(np.concatenate([d,np.arange(0,d[-1],st)])); P=np.stack([np.interp(q,d,p[:,i]) for i in range(3)],1); O_=np.stack([np.interp(q,d,o[:,i]) for i in range(3)],1); i=np.asarray(into,float); w=fbm(P[:,0],P[:,1],P[:,2],scale=.16,oct=3,seed=501+seed); chip=np.clip(fbm(P[:,0],P[:,1],P[:,2],scale=.45,oct=2,seed=502+seed)*3.4-.9,0,1)*.018; a=(c*(1+.22*w)+chip)[:,None]; b=(c*(1-.22*w)+.7*chip)[:,None]
    R_=[P+O_*(a+.012)+i*.006,P+O_*a-i*.0028,P+(O_*a+i*b)*.42,P-O_*.0028+i*b,P+O_*.006+i*(b+.012)]; V=np.concatenate(R_); m=len(P); f=gridf(5,m); g=normals(V,f); f=f if (g*(-np.tile(O_,(5,1))-i)).sum(1).mean()>0 else f[:,::-1]; k=np.repeat([.2,.55,.1,.55,.2],m)*(1-.5*np.tile(chip>.004,5)); L=np.stack([.5+0*k,.05+0*k,k,0*k,0*k],1); return V,f,L,np.stack([np.repeat([0,.012,.024,.036,.048],m),np.tile(q,5)],1)
def flat(O,X,Y):
    """a plane for boards(): boards along X, across Y; it looks along X x Y"""
    O,X,Y=(np.asarray(q,float) for q in(O,X,Y)); N=np.cross(X,Y); return lambda s,t:(O+np.asarray(s)[:,None]*X+np.asarray(t)[:,None]*Y,np.broadcast_to(N,(len(s),3)))
# ---- kits of faces
def orient(K,want):
    """turns every face of a kit so that it looks along want(middle, direction) -> wished direction"""
    o=0
    for i,(v,q) in enumerate(zip(K.V,K.Q)):
        p=v[q-o]; n=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])+np.cross(p[:,2]-p[:,0],p[:,3]-p[:,0]); n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-12; bad=(n*want(p.mean(1),n)).sum(1)<0; t=q[:,2]==q[:,3]; r=q[:,::-1].copy(); r[t]=np.stack([q[t,2],q[t,1],q[t,0],q[t,0]],1); q=q.copy(); q[bad]=r[bad]; K.Q[i]=q; o+=len(v)
    return K
def right_out(K):
    """turns the faces of every closed part outwards"""
    o=0
    for i,(v,q) in enumerate(zip(K.V,K.Q)):
        p=v-v.mean(0); a,b,c,d=(p[q[:,k]-o] for k in range(4)); o+=len(v)
        if (np.cross(b-a,c-a)*a).sum()+(np.cross(c-a,d-a)*a).sum()<0: t=q[:,2]==q[:,3]; r=q[:,::-1].copy(); r[t]=np.stack([q[t,2],q[t,1],q[t,0],q[t,0]],1); K.Q[i]=r
    return K
def loft(K,S,m=0,a=None,caps=(True,True)):
    """sections (n,k,3), each a closed outline with the same number of points; the ends are closed with a fan"""
    S=np.asarray(S,float); n,k=S.shape[:2]; i=np.arange((n-1)*k); r,c=divmod(i,k); q=np.stack([r*k+c,r*k+(c+1)%k,(r+1)*k+(c+1)%k,(r+1)*k+c],1); v=S.reshape(-1,3); aa=np.zeros(n*k) if a is None else np.tile(np.asarray(a,float),n) if np.ndim(a)==1 and len(a)==k else np.full(n*k,float(a)) if np.ndim(a)==0 else np.asarray(a,float).ravel(); Q=[q]; j=np.arange(1,k-1); T=np.stack([0*j,j,j+1,j+1],1)
    if caps[0]: Q.append(T[:,[0,2,1,1]])
    if caps[1]: Q.append(T+(n-1)*k)
    K.add(v,np.concatenate(Q),m,aa); return K
def frames(P): P=np.asarray(P,float); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); X=np.cross(T,Z3); X/=np.linalg.norm(X,axis=1,keepdims=True)+1e-12; return T,X
def pipe(K,P,r,n=16,m=0,a=0.,caps=(True,True),wob=0.,seed=0):
    """a round bar or rope along the points P. r: a number or one per point; the frame is carried along without twisting"""
    P=np.asarray(P,float); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True)+1e-12; x=np.cross(T[0],Z3 if abs(T[0,2])<.9 else [1.,0,0]); x/=np.linalg.norm(x); r=np.broadcast_to(np.asarray(r,float),len(P)); w=np.linspace(0,2*np.pi,n,endpoint=False); S=[]
    for i in range(len(P)):
        x=x-T[i]*(x@T[i]); x/=np.linalg.norm(x); y=np.cross(T[i],x); S.append(P[i]+(np.cos(w)[:,None]*x+np.sin(w)[:,None]*y)*r[i])
    S=np.array(S)
    if wob: q=S.reshape(-1,3); S=S+((S-P[:,None])/np.maximum(r,1e-6)[:,None,None])*(fbm(q[:,0],q[:,1],q[:,2],scale=.12,oct=3,seed=seed)*wob).reshape(len(P),n,1)
    return loft(K,S,m,a,caps)
def bolt(K,p,d,r=.011,l=.030,m=0,head=.019,a=0.):
    """a bolt with its six sided nut that sticks out along d"""
    p,d=np.asarray(p,float),np.asarray(d,float); d=d/np.linalg.norm(d); K.cyl(p,p+d*l,r,10,m=m,a=a); K.cyl(p,p+d*l*.55,head,6,m=m,a=a)
def tri_kit(K):
    """a kit as triangles: points, triangles, layer a, number of the material of every triangle"""
    v=np.concatenate(K.V); q=np.concatenate(K.Q); a=np.concatenate(K.A); m=np.concatenate(K.QM); t=q[:,2]!=q[:,3]; return v,np.concatenate([q[:,:3],q[t][:,[0,2,3]]]),a,np.concatenate([m,m[t]])
# ---- loose stones
def stone_pool(k=600):
    """whole stones out of the ballast of the main line: (corners, triangles) around their own middle"""
    def make():
        import glm; out=[]; H_,v,n,c,f=glm.read(PK+'ballast_1.glm'); q=np.round(v/.0004).astype(np.int64); _,ix,w=np.unique(q,axis=0,return_index=True,return_inverse=True); g=w.ravel()[f]; v=v[ix].astype(float); l=pieces(v,g); o=np.argsort(l,kind='stable'); g=g[o]; l=l[o]; st=np.flatnonzero(np.r_[True,l[1:]!=l[:-1],True])
        for a,b in zip(st[:-1],st[1:]):
            t=g[a:b]; E=np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),1)
            if len(t)<20 or len(t)>44 or (np.unique(E,axis=0,return_counts=True)[1]!=2).any(): continue
            u,i=np.unique(t,return_inverse=True); p=v[u]; p=p-p.mean(0); i=i.reshape(-1,3); vol=(np.cross(p[i[:,1]]-p[i[:,0]],p[i[:,2]]-p[i[:,0]])*p[i[:,0]]).sum(); out.append((p,i if vol>0 else i[:,::-1]))
        rg=np.random.default_rng(5); return [out[i] for i in rg.permutation(len(out))[:k]]
    return kept('stones%d'%k,make,stone_pool)
def scatter(pool,P,size,g,L,flat=0.):
    """stones at the points P, turned at random; L (n,k) layers per stone. Gives v,f,layers"""
    n=len(P); i=g.integers(len(pool),size=n); q=g.normal(size=(n,4)); q[:,1:3]*=1-flat; q/=np.linalg.norm(q,axis=1,keepdims=True); w,x,y,z=q.T; R=np.stack([1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w),2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)],1).reshape(-1,3,3); V,F,A_=[],[],[]; m=0; size=np.broadcast_to(size,n)
    for j in range(n): v,f=pool[i[j]]; V.append(v@R[j].T*size[j]+P[j]); F.append(f+m); A_.append(np.repeat(L[j:j+1],len(v),0)); m+=len(v)
    return np.concatenate(V),np.concatenate(F),np.concatenate(A_)
def _ball(lev):
    """a ball of triangles without Blender"""
    t=(1+5**.5)/2; v=np.array([(-1,t,0),(1,t,0),(-1,-t,0),(1,-t,0),(0,-1,t),(0,1,t),(0,-1,-t),(0,1,-t),(t,0,-1),(t,0,1),(-t,0,-1),(-t,0,1)],float); f=np.array([(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]); v/=np.linalg.norm(v,axis=1,keepdims=True)
    for _ in range(lev):
        E=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),1); u,ix=np.unique(E[:,0]*len(v)+E[:,1],return_inverse=True); a,b=divmod(u,len(v)); w=v[a]+v[b]; w/=np.linalg.norm(w,axis=1,keepdims=True); i=len(v)+ix.reshape(3,-1).T; v=np.concatenate([v,w]); f=np.concatenate([np.stack([f[:,0],i[:,0],i[:,2]],1),np.stack([i[:,0],f[:,1],i[:,1]],1),np.stack([i[:,2],i[:,1],f[:,2]],1),i])
    return v,f
def boulder(seed,flat=.8,lev=5,err=.0036):
    """a piece of blasted rock, about one metre long: a body cut by a dozen planes, with a broken skin"""
    g=np.random.default_rng(seed); d,f=_ball(lev); J=np.concatenate([JOINTS[g.integers(4,size=7)]*g.choice([-1,1],7)[:,None]+g.normal(0,.22,(7,3)),g.normal(size=(8,3))]); J/=np.linalg.norm(J,axis=1,keepdims=True); h=np.r_[g.uniform(.30,.50,7),g.uniform(.36,.62,8)]; q=d@J.T; r=np.where(q>.05,h/np.maximum(q,.05),9.).min(1); r=np.minimum(r,.62); v=d*r[:,None]; v=v*np.array([1.,g.uniform(.62,.92),g.uniform(.45,.78)*flat/.8]); o=v+seed*7.3; n=normals(v,f); v=v+n*((ridged(o[:,0],o[:,1],o[:,2],scale=.42,oct=5,seed=88)-.45)*.030+fbm(o[:,0],o[:,1],o[:,2],scale=.10,oct=4,seed=89)*.016)[:,None]; v,f,_=thin(v,f,np.zeros((len(v),1)),err,lock=False); return v,f
def rocks(): return kept('rocks',lambda:[boulder(700+i) for i in range(26)],boulder)
def rocks_small(e=.0085):
    """the same pieces with fewer triangles, for what is smaller than a hand is long"""
    return kept('rocks_small',lambda:[thin(v,f,np.zeros((len(v),1)),e)[:2] for v,f in rocks()],boulder)
def put_rock(parts,R_,g,p,size,flat=1.,sink=.18,L=(.3,0.,.4,.3)):
    """one piece of rock lying at p, sunk a little into the ground"""
    v,f=R_[g.integers(len(R_))]; t=g.uniform(0,2*np.pi); c,s=math.cos(t),math.sin(t); ax=g.normal(0,.22,2); M=np.array([[c,-s,ax[0]],[s,c,ax[1]],[-ax[0]*c-ax[1]*s,ax[0]*s-ax[1]*c,1.]]); q,_=np.linalg.qr(M); q*=np.sign(np.diag(_)); w=v*size*np.array([1,1,flat])@q.T; lo=w[:,2].min(); w=w+np.asarray(p)+[0,0,-lo-sink*size*.4]; parts.append((w,f,np.tile(np.asarray(L,float),(len(w),1)))); return w
