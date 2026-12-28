"""what all parts of the package siding share: the main line and the siding as smooth curves, the zero points of the models, broken rock as a field, cutting and thinning of meshes.
Directions as everywhere: ahead = downhill = growing metres, right, up = square to the rails. n = metres to the right of a track, h = metres above the top of its rails"""
import os,time,glob; os.environ.setdefault('NUMBA_CACHE_DIR','/tmp/claude-0/s/952884577171/scratchpad/nbcache')
from st_lib import *
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
import numba as nb, meshoptimizer as mo, ctypes as ct
_f=mo.simplifier.lib.meshopt_simplifyWithAttributes; _u,_p=ct.c_size_t,ct.POINTER; _f.argtypes=[_p(ct.c_uint),_p(ct.c_uint),_u,_p(ct.c_float),_u,_u,_p(ct.c_float),_u,_p(ct.c_float),_u,_p(ct.c_ubyte),_u,ct.c_float,ct.c_uint,_p(ct.c_float)]; _f.restype=_u      # the wrapper forgets the types
from noise import fbm, ridged, ss, _h
import geo
def _box_repaired():
    """in geo.py the twelve slanted edges of Kit.box look inwards. Blender draws both sides and hides it, the game would leave the edges open. They are turned here, as long as geo.py is as it is"""
    K=geo.Kit(); K.box((0,0,0),(1,1,1),bev=.1); v,q=np.asarray(K.V[0]),np.asarray(K.Q[0]); n=np.cross(v[q[:,1]]-v[q[:,0]],v[q[:,2]]-v[q[:,0]]); wrong=(n*v[q].mean(1)).sum(1)<0
    if not wrong.any(): return
    old=geo.Kit.box
    def box(s,c,size,R=None,bev=0.,m=None,a=None):
        old(s,c,size,R,bev,m,a); q=s.Q[-1]
        if len(q)==len(wrong): t=wrong&(q[:,2]!=q[:,3]); q=q.copy(); q[t]=q[t][:,::-1]; s.Q[-1]=q
        return s
    geo.Kit.box=box
_box_repaired()
WORK='/tmp/claude-0/s/952884577171/scratchpad/work/st_siding/'                        # only for results that take long; everything is made again when it is gone
SLOPE=.0650; POINTS,SIDE_,RADIUS=254.,7.,85.; U0,U1=252.3739,300.3602                  # start and end of the cave: where the tunnel pieces before and after it end
def aside(u): T=2*np.sqrt(SIDE_*RADIUS); t=np.clip((np.asarray(u,float)-POINTS)/T,0,1); return SIDE_*np.where(t<.5,2*t*t,1-2*(1-t)**2)       # metres from the main line to the siding, as in lines.py
class Way:
    """a line of the game as a smooth curve"""
    def __init__(s,name): x,p=line(name); k=(x>236)&(x<352); s.x=x[k]; s.c=CubicSpline(x[k],p[k],axis=0); s.end=s.x[-1]
    def p(s,u): u=np.asarray(u,float); e=np.minimum(u,s.end); return s.c(e)+s.c(e,1)*(u-e)[...,None]
    def ahead(s,u): d=s.c(np.minimum(np.asarray(u,float),s.end),1); return d/np.linalg.norm(d,axis=-1,keepdims=True)
    def right(s,u): d=s.ahead(u); r=np.stack([d[...,1],-d[...,0],0*d[...,0]],-1); return r/np.linalg.norm(r,axis=-1,keepdims=True)
    def up(s,u): return np.cross(s.right(u),s.ahead(u))
    def __call__(s,u,n=0.,h=0.): u,n,h=np.broadcast_arrays(np.asarray(u,float),np.asarray(n,float),np.asarray(h,float)); return s.p(u)+s.right(u)*n[...,None]+s.up(u)*h[...,None]
    def M(s,u,n=0.,h=0.,yaw=0.,level=False):
        """place and axes at one metre, 3x4"""
        r,d=s.right(u),s.ahead(u)
        if level: d=np.array([-r[1],r[0],0.])
        w=np.radians(yaw); z=np.cross(r,d); return np.c_[np.stack([r*np.cos(w)-d*np.sin(w),d*np.cos(w)+r*np.sin(w),z],1),s.p(u)+r*n+z*h]
RAIL,SIDE=Way('rail'),Way('siding')
MC,MG,MT=RAIL.M(276.,level=True),SIDE.M(300.,level=True),SIDE.M(322.,level=True)       # zero points of the models: cave and points, gate, tunnel of the siding. All are plumb
def back(M,p): M=np.asarray(M,float); return (np.asarray(p,float)-M[:,3])@M[:,:3]       # a point of the valley seen from M
def inv(M,N): M,N=np.asarray(M,float),np.asarray(N,float); return np.c_[M[:,:3].T@N[:,:3],back(M,N[:,3])]                                   # the frame N seen from M
def metre(p,way=RAIL,it=6):
    """nearest metre, right, up of points of the valley"""
    p=np.asarray(p,float); u=np.clip(np.interp(p[...,1],way.p(way.x)[:,1],way.x),way.x[0],way.end)
    for _ in range(it): u=u+((p-way.p(u))*way.ahead(u)).sum(-1)
    q=p-way.p(u); return u,(q*way.right(u)).sum(-1),(q*way.up(u)).sum(-1)
# ---- the profile and the broken face of the tunnel pieces (the same numbers as in tube.py, because my rock ends in theirs)
HW,ZS,ZF=2.60,2.95,-.88; WV=ZS-ZF; WA=np.pi*HW; WT=2*WV+WA
def ring(w,off=0.): w=np.asarray(w,float); a=np.clip((w-WV)/HW,0,np.pi); y=-(HW+off)*np.cos(a); z=np.where(w<WV,ZF+w,np.where(w>WV+WA,ZF+WT-w,ZS+(HW+off)*np.sin(a))); return y,z,np.cos(a),-np.sin(a)
def _facets(P,cell,seed): g=np.random.default_rng(seed); lo=np.floor(P.min(0)/cell)-1; n=(np.ceil(P.max(0)/cell)+2-lo).astype(int); q=np.stack(np.meshgrid(*[np.arange(k) for k in n],indexing='ij'),-1).reshape(-1,3)+lo+g.uniform(0,1,(int(np.prod(n)),3)); q*=cell; d,i=cKDTree(q).query(P,k=2); u=g.normal(size=q.shape); u/=np.linalg.norm(u,axis=1,keepdims=True); r=g.uniform(-1,1,len(q)); j=i[:,0]; return r[j]*.5+((P-q[j])*u[j]).sum(1)/cell*.9,np.clip(1-(d[:,1]-d[:,0])/(cell*.10),0,1)
def rockface(x,w,seed): y,z,ny,nz=ring(w); P=np.stack([x,y,z],-1)+np.array([seed*37.,seed*11.,seed*5.]); a,c1=_facets(P*[.75,1,1],.95,seed); b,c2=_facets(P*[.8,1,1],.40,seed+50); c,c3=_facets(P,.17,seed+90); r=.30+a*.24+b*.105+c*.032+fbm(P[:,0],P[:,1],P[:,2],scale=.09,oct=4,seed=seed)*.018+fbm(P[:,0],P[:,1],P[:,2],scale=2.6,oct=2,seed=seed+7)*.16; return np.maximum(r,.045+.02*b),np.clip(c1*.9+c2*.55,0,1)
# ---- blocks: rock breaks along three sets of joints, so neighbouring faces lie at the same few angles
JOINTS=np.array([(.16,.30,.94),(.93,.25,-.10),(-.28,.95,.12),(.55,-.60,.45)]); JOINTS/=np.linalg.norm(JOINTS,axis=1,keepdims=True)
@nb.njit(cache=True)
def _blocks(X,Y,Z,seed,J,jit):
    n=X.size; D=np.empty(n,np.float32); C=np.empty(n,np.float32); I=np.empty(n,np.float32); m=len(J)
    for i in range(n):
        x,y,z=X[i],Y[i],Z[i]; a=int(np.floor(x)); b=int(np.floor(y)); c=int(np.floor(z)); d1=9.; d2=9.; h1=0; vx=vy=vz=0.
        for p in range(-1,2):
            for q in range(-1,2):
                for r in range(-1,2):
                    h=_h(a+p,b+q,c+r,seed); ex=x-(a+p+(h&1023)/1023.); ey=y-(b+q+((h>>10)&1023)/1023.); ez=z-(c+r+((h>>20)&1023)/1023.); d=ex*ex+ey*ey+ez*ez
                    if d<d1: d2=d1; d1=d; h1=h; vx,vy,vz=ex,ey,ez
                    elif d<d2: d2=d
        k=_h(h1&0xffff,h1>>16,7,seed+3); g=J[k%m]; s=1. if (k>>8)&1 else -1.; jx=((k>>9)&127)/127.-.5; jy=((k>>16)&127)/127.-.5; jz=((k>>23)&127)/127.-.5
        D[i]=((k&1023)/1023.-.5)+(vx*(g[0]*s+jx*jit)+vy*(g[1]*s+jy*jit)+vz*(g[2]*s+jz*jit))*.9; C[i]=max(0.,1.-(np.sqrt(d2)-np.sqrt(d1))/.10); I[i]=(k&0xffff)/65535.
    return D,C,I
def blocks(P,cell,seed,jit=.5,stretch=(1,1,1),J=JOINTS):
    """(offset about -.9 to .9, nearness of a crack, number of the block)"""
    Q=np.asarray(P,np.float64)/cell/np.asarray(stretch); return _blocks(Q[:,0].copy(),Q[:,1].copy(),Q[:,2].copy(),seed,J,jit)
def broken(P,seed=3,big=0.,fine=1.):
    """how deep a blasted face lies behind its clear profile at the points P (metres, valley or model), and its cracks. big: 0..1 adds blocks of two metres"""
    o=np.array([seed*37.,seed*11.,seed*5.]); Q=P+o+np.stack([fbm(P[:,0],P[:,1],P[:,2],scale=.8,oct=2,seed=seed+k)*.10 for k in(31,32,33)],1); a,c1,_=blocks(Q,.95,seed,.45,(1.25,1,.9)); b,c2,_=blocks(Q,.42,seed+50,.6); c,c3,_=blocks(Q,.17,seed+90,.8)
    r=.30+a*.26+b*.115*fine+c*.036*fine+fbm(P[:,0],P[:,1],P[:,2],scale=.09,oct=4,seed=seed)*.018+fbm(P[:,0],P[:,1],P[:,2],scale=2.6,oct=2,seed=seed+7)*.15; k=np.clip(c1*.9+c2*.6+c3*.2,0,1)
    if np.any(big): e,c4,_=blocks(Q,2.1,seed+120,.35,(1.3,1,.8)); r=r+e*.24*big; k=np.maximum(k,c4*np.broadcast_to(big,k.shape))
    return np.maximum(r,.045+.02*b),k
# ---- meshes: triangles with layers
def normals(v,f): A,B_,C=(v[f[:,i]] for i in(0,1,2)); fn=np.cross(B_-A,C-A); n=np.stack([np.bincount(f.ravel(),np.repeat(fn[:,k],3),len(v)) for k in(0,1,2)],1); return n/(np.linalg.norm(n,axis=1,keepdims=True)+1e-12)
def tidy(v,f,L): u=np.unique(f); r=np.zeros(len(v),np.int64); r[u]=np.arange(len(u)); return v[u],r[f],L[u]
def grown(v,f):
    """without the closed crumbs that hang free in the air or are shut up in the rock"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    E=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]).astype(np.int64); N=len(v); m,l=connected_components(coo_matrix((np.ones(len(E)),(E[:,0],E[:,1])),shape=(N,N)),directed=False); free=~np.isin(E[:,0]*N+E[:,1],E[:,1]*N+E[:,0]); big=np.bincount(l[f[:,0]],minlength=m); ok=np.zeros(m,bool); ok[l[E[free][:,0]]]=True; ok&=big>40; ok[big.argmax()]=True; return f[ok[l[f[:,0]]]]
def thin(v,f,L,err=.005,wn=.006,wl=.02,lock=True):
    """fewer triangles where nothing is lost (metres of error)"""
    n=normals(v,f); out=np.empty(f.size,np.uint32); rr=np.zeros(1,np.float32); o=mo.SIMPLIFY_ERROR_ABSOLUTE|(mo.SIMPLIFY_LOCK_BORDER if lock else 0); c=mo.simplify_with_attributes(out,f.astype(np.uint32).reshape(-1).copy(),v.astype(np.float32),np.c_[n,L].astype(np.float32).copy(),np.r_[np.full(3,wn),np.full(L.shape[1],wl)].astype(np.float32),target_index_count=0,target_error=err,options=o,result_error=rr); return tidy(v,out[:c].reshape(-1,3).astype(np.int64),L)
def cut(v,f,L,g):
    """keeps the side where g (one number per point) is positive; triangles across the border are cut exactly there. Gives points, triangles, layers and the points on the new edge"""
    v,f,L,g=np.asarray(v,float),np.asarray(f,np.int64),np.asarray(L,float).reshape(len(v),-1),np.where(np.abs(g)<1e-7,1e-7,np.asarray(g,float)); s=g[f]>0; k=s.sum(1); F=[f[k==3]]; V=[v]; A=[L]; m=len(v); edge=np.zeros(0,int); q=f[(k==1)|(k==2)]; t=s[(k==1)|(k==2)]
    if len(q):
        one=t.sum(1)==1; odd=np.where(one,t.argmax(1),(~t).argmax(1)); i=np.arange(len(q)); a,b,c=q[i,odd],q[i,(odd+1)%3],q[i,(odd+2)%3]; E=np.sort(np.concatenate([np.c_[a,b],np.c_[a,c]]),1); key=E[:,0]*m+E[:,1]; u,ix,iv=np.unique(key,return_index=True,return_inverse=True); p,r=E[ix,0],E[ix,1]; w=(g[p]/(g[p]-g[r]))[:,None]; V.append(v[p]*(1-w)+v[r]*w); A.append(L[p]*(1-w)+L[r]*w); edge=m+np.arange(len(u)); ab,ac=m+iv[:len(q)],m+iv[len(q):]
        F+=[np.stack([a,ab,ac],1)[one],np.stack([ab,b,c],1)[~one],np.stack([ab,c,ac],1)[~one]]
    v,f,L=np.concatenate(V),np.concatenate(F),np.concatenate(A); u=np.unique(f); r=np.full(len(v),-1); r[u]=np.arange(len(u)); e=r[edge]; return v[u],r[f],L[u],e[e>=0]
def rim(f):
    """edges that belong to one triangle only, in the direction of that triangle"""
    E=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]); k=np.sort(E,1); key=k[:,0]*(f.max()+1)+k[:,1]; _,ix,n=np.unique(key,return_index=True,return_counts=True); return E[ix[n==1]]
def gridf(nx,ny,flip=False): i=np.arange((nx-1)*(ny-1)); r,c=divmod(i,ny-1); a=r*ny+c; f=np.concatenate([np.stack([a,a+1,a+ny+1],1),np.stack([a,a+ny+1,a+ny],1)]); return f[:,::-1] if flip else f
def join(parts):
    """several (v,f,L) become one"""
    n=0; V,F,A=[],[],[]
    for v,f,L in parts: V.append(v); F.append(f+n); A.append(L); n+=len(v)
    return np.concatenate(V),np.concatenate(F),np.concatenate(A)
def kept(name,make,*src):
    """a result that takes long: made once for every state of the functions it depends on"""
    import hashlib,pickle,inspect; h=hashlib.md5(''.join(q if isinstance(q,str) else repr(q) if isinstance(q,(int,float,tuple)) else inspect.getsource(q) for q in src).encode()).hexdigest()[:12]; p=WORK+'%s_%s.pkl'%(name,h)
    if os.path.exists(p): return pickle.load(open(p,'rb'))
    r=make()
    if os.path.isdir(WORK): [os.remove(q) for q in glob.glob(WORK+name+'_*.pkl')]; pickle.dump(r,open(p,'wb'),4)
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
    R_=[P+O_*(a+.012)+i*.006,P+O_*a-i*.0028,P+(O_*a+i*b)*.42+i*.001*0,P-O_*.0028+i*b,P+O_*.006+i*(b+.012)]; V=np.concatenate(R_); m=len(P); f=gridf(5,m); n=np.zeros((len(V),3)); g=normals(V,f); f=f if (g*(-np.tile(O_,(5,1))-i)).sum(1).mean()>0 else f[:,::-1]; k=np.repeat([.2,.55,.1,.55,.2],m)*(1-.5*np.tile(chip>.004,5)); L=np.stack([.5+0*k,.05+0*k,k,0*k,0*k],1); return V,f,L,np.stack([np.repeat([0,.012,.024,.036,.048],m),np.tile(q,5)],1)
def flat(O,X,Y):
    """a plane for boards(): boards along X, across Y; it looks along X x Y"""
    O,X,Y=(np.asarray(q,float) for q in(O,X,Y)); N=np.cross(X,Y); return lambda s,t:(O+np.asarray(s)[:,None]*X+np.asarray(t)[:,None]*Y,np.broadcast_to(N,(len(s),3)))
def orient(K,want):
    """turns every face of a kit so that it looks along want(middle, direction) -> wished direction"""
    o=0
    for i,(v,q) in enumerate(zip(K.V,K.Q)):
        p=v[q-o]; n=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])+np.cross(p[:,2]-p[:,0],p[:,3]-p[:,0]); n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-12; bad=(n*want(p.mean(1),n)).sum(1)<0; t=q[:,2]==q[:,3]; r=q[:,::-1].copy(); r[t]=np.stack([q[t,2],q[t,1],q[t,0],q[t,0]],1); q=q.copy(); q[bad]=r[bad]; K.Q[i]=q; o+=len(v)
    return K
