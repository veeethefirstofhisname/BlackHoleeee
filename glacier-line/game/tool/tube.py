"""inside of the mountain, as pieces of 4 m that fit together in any order: blasted rock, masonry, a refuge niche, the ring between them, and the stone portal at both ends.
x along the track (0..4), y to the left, z up from the top of the rails
tube.py [names]   writes game/pkg/mod/*.glm"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); from stone import *; from scipy.spatial import cKDTree
L4=4.; HW,ZS,ZF=2.60,2.95,-.88; WV=ZS-ZF; WA=np.pi*HW; WT=2*WV+WA                    # half width, spring line, floor; way around the inside from the floor on the right to the floor on the left
def ring(w,off=0.):
    """place on the inside (y,z) and the direction into the free space; off = further out"""
    w=np.asarray(w,float); a=np.clip((w-WV)/HW,0,np.pi); y=-(HW+off)*np.cos(a); z=np.where(w<WV,ZF+w,np.where(w>WV+WA,ZF+WT-w,ZS+(HW+off)*np.sin(a))); return y,z,np.cos(a),-np.sin(a)
def facets(P,cell,seed):
    """broken faces: the space is cut into blocks, every block breaks at its own depth and with its own tilt. Returns depth and nearness of a crack"""
    g=np.random.default_rng(seed); lo=np.floor(P.min(0)/cell)-1; n=(np.ceil(P.max(0)/cell)+2-lo).astype(int); q=np.stack(np.meshgrid(*[np.arange(k) for k in n],indexing='ij'),-1).reshape(-1,3)+lo+g.uniform(0,1,(int(np.prod(n)),3)); q*=cell; d,i=cKDTree(q).query(P,k=2); u=g.normal(size=q.shape); u/=np.linalg.norm(u,axis=1,keepdims=True); r=g.uniform(-1,1,len(q)); j=i[:,0]; return r[j]*.5+((P-q[j])*u[j]).sum(1)/cell*.9,np.clip(1-(d[:,1]-d[:,0])/(cell*.10),0,1)
def rockface(x,w,seed):
    """depth of the blasted rock behind the clear profile"""
    y,z,ny,nz=ring(w); P=np.stack([x,y,z],-1)+np.array([seed*37.,seed*11.,seed*5.]); a,c1=facets(P*[.75,1,1],.95,seed); b,c2=facets(P*[.8,1,1],.40,seed+50); c,c3=facets(P,.17,seed+90); r=.30+a*.24+b*.105+c*.032+fbm(P[:,0],P[:,1],P[:,2],scale=.09,oct=4,seed=seed)*.018+fbm(P[:,0],P[:,1],P[:,2],scale=2.6,oct=2,seed=seed+7)*.16; return np.maximum(r,.045+.02*b),np.clip(c1*.9+c2*.55,0,1)
def write(name,parts,step=.0005,at=(0,0,0),err=.004,lib='game'):
    """parts: [(material, v, f, layers)]"""
    V,N,C,F,Q=[],[],[],[],[]; nv=nt=0
    for m,v,f,l,e in parts:
        v=np.asarray(v,float); f=np.asarray(f,np.int64); A,B,D=(v[f[:,i]] for i in(0,1,2)); fn=np.cross(B-A,D-A); no=np.zeros_like(v); [np.add.at(no,f[:,i],fn) for i in(0,1,2)]; no/=np.linalg.norm(no,axis=1,keepdims=True)+1e-12
        if e: out=np.empty(f.size,np.uint32); rr=np.zeros(1,np.float32); c=mo.simplify_with_attributes(out,f.astype(np.uint32).reshape(-1).copy(),v.astype(np.float32),np.c_[no,l].astype(np.float32).copy(),np.r_[np.full(3,.006),np.full(l.shape[1],.02)].astype(np.float32),target_index_count=0,target_error=e,options=mo.SIMPLIFY_LOCK_BORDER|mo.SIMPLIFY_ERROR_ABSOLUTE,result_error=rr); f=out[:c].reshape(-1,3)
        u=np.unique(f); r=np.zeros(len(v),np.int64); r[u]=np.arange(len(u)); V.append(v[u]); N.append(no[u]); C.append(l[u]); F.append(r[f]+nv); Q.append([m,nt,len(f)]); nv+=len(u); nt+=len(f)
    v,n,c,f=map(np.concatenate,(V,N,C,F)); by=glm.write(OUT+name+'.glm',v-np.array(at),n,c.astype(np.float32),f,Q,step=step,cstep=[1/1024.]*2+[1/255.,1.,1/64.]+[1/255.]*3,name=name,lib=lib,kind='solid',at=[float(a) for a in at]); print('%-14s triangles %6d %4d kB'%(name,nt,by/1000),[(q[0],q[2]) for q in Q]); return nt
def grid(nx,ny,flip=False): i=np.arange((nx-1)*(ny-1)); r,c=divmod(i,ny-1); a=r*ny+c; f=np.concatenate([np.stack([a,a+1,a+ny+1],1),np.stack([a,a+ny+1,a+ny],1)]); return f[:,::-1] if flip else f
def lay(n,**k): L=np.zeros((n,8)); [L.__setitem__((slice(None),dict(a=2,sid=3,tone=4,cr=5,cav=6,wet=7)[q]),v) for q,v in k.items()]; return L
def ground(seed,damp):
    """floor: rubble and mud, a ditch with water on the right side"""
    x=np.linspace(-.12,L4+.12,54); y=np.linspace(-3.05,3.05,70); X,Y=np.meshgrid(x,y,indexing='ij'); e=ss(0,.7,np.minimum(X,L4-X)); n=lambda s,sd,o=3:fbm(X.ravel()+seed*31*0,Y.ravel(),np.full(X.size,sd*3.),scale=s,oct=o,seed=sd).reshape(X.shape); v=n(.55,seed+3)*e+n(.55,400)*(1-e)*0; f_=(n(.10,seed+5,3)*.022+np.abs(n(.17,seed+6,2))*.03)*e; dt=np.exp(-((Y+2.28)/.20)**2); Z=-.86+v*.05+f_-dt*.17; w=np.clip(dt*1.6+damp*(.35+n(.8,seed+9)*e),0,1); P=np.stack([X,Y,Z],-1).reshape(-1,3); return ('tunnel_rock',P,grid(54,70,True),lay(len(P),tone=.35,wet=w.ravel(),cr=np.clip(.25-f_*6,0,1).ravel()),.004)
def trough(s):
    """concrete channel for the cables with loose lids: the way to walk"""
    box(s,-.004,L4+.004,2.08,2.54,-.95,-.425,r=.006,kind=1,boss=.004,cell=.22); x=np.arange(0,L4-.01,.5)
    for i,a in enumerate(x):
        dz=s.g.normal(0,.0035); box(s,a+.006,a+.494,2.05+s.g.normal(0,.004),2.565,-.420+dz,-.350+dz,r=.007,kind=1,boss=.003,cell=.12)
def stones_of(s,tone=None):
    """collected stones -> parts for write()"""
    v=np.concatenate(s.V); f=np.concatenate(s.F); k=np.concatenate(s.K); sid=np.concatenate(s.S); tn=np.concatenate(s.T); soot=np.clip(ss(1.6,5.2,v[:,2])*.85+.18,0,1); w=s.damp(v) if hasattr(s,'damp') else 0.; L=lay(len(v),sid=sid,tone=tn,a=(sid*.61803)%1,cav=soot,wet=w); out=[]
    for j,m in enumerate(('lining_stone','concrete')):
        if (k==j).any(): out.append((m,v,f[k==j],L,.004))
    if s.CV: cv=np.concatenate(s.CV); cf=np.array(s.CF).reshape(-1,3); out.append(('lining_stone',cv,cf,lay(len(cv),sid=7.,tone=-2.2,cav=np.clip(ss(1.6,5.2,cv[:,2])*.85+.3,0,1)),0))
    return out
def rock(name,seed,damp):
    nx,nw=int(L4/.085)+1,int(WT/.085)+1; x=np.r_[-.16,np.linspace(0,L4,nx),L4+.16]; w=np.linspace(0,WT,nw); X,W=np.meshgrid(x,w,indexing='ij'); q=X.ravel(); u=W.ravel(); xe=np.clip(q,0,L4); r,c=rockface(xe,u,seed); r0,c0=rockface(np.zeros(len(u)),u,3); e=ss(0,.85,np.minimum(xe,L4-xe)); r=r*e+r0*(1-e); c=c*e+c0*(1-e); y,z,ny,nz=ring(u); P=np.stack([q,y-ny*r,z-nz*r],-1); d=fbm(q*.6,u*.9,np.full(len(u),seed*9.),scale=1.3,oct=3,seed=seed+20); wt=np.clip((damp-.35+d*1.3)*e+.12*(1-e),0,1); so=np.clip(ss(2.2,5.4,z)*.8+.12+.25*d,0,1)
    s=Stones(seed+300); trough(s); return write(name,[('tunnel_rock',P,grid(len(x),nw),lay(len(P),tone=so,cr=c,wet=wt),.006),ground(seed,damp)]+stones_of(s))
ROWS=39; LV=np.linspace(0,WT,ROWS+1)
def arch_fun(x,w): x,w=np.broadcast_arrays(np.asarray(x,float),np.asarray(w,float)); y,z,ny,nz=ring(w); return np.stack([x,y,z],-1),np.stack([np.zeros(x.shape),ny,nz],-1)
def lining(name,seed,damp,niche=False):
    """masonry, stone by stone"""
    s=Stones(seed,cell=.085); g=s.g; o=g.uniform(0,90,3); s.damp=lambda v:np.clip(damp-.25+1.2*fbm(v[:,0]+o[0],v[:,1]+o[1],v[:,2]*.35+o[2],scale=.9,oct=3,seed=77),0,1); N0,N1,NB,NT=1.42,2.62,-.30,1.72
    for i in range(ROWS):
        a,b=TOOTH[i%3],L4+TOOTH[i%3]; w0,w1=LV[i],LV[i+1]; bs=.030 if (w1<WV+.4 or w0>WV+WA-.4) else .016; seg=[(a,b)]
        if niche and ZF+w0<NT+.24 and ZF+w1>NB+.02 and w1<WV: seg=[(a,N0),(N1,b)]
        for c,d in seg:
            x=s.cuts(c,d,.45,.95,off=.45*(i%2))
            for j in range(len(x)-1): s.emit(arch_fun,((x[j],w0),(x[j+1],w0),(x[j+1],w1),(x[j],w1)),boss=bs,gap=.008,size=(x[j+1]-x[j],w1-w0))
    if niche:                                                                       # refuge: jambs, lintel, back wall, floor
        y=-HW; D=.85; z=np.linspace(NB,NT,7)
        for i in range(6): [box(s,xa,xb,y-D,y+.035,z[i]+.004,z[i+1]-.004,r=.014,kind=0,boss=.018,cell=.10) for xa,xb in((N0-.24-.06*(i%2),N0+.03),(N1-.03,N1+.24+.06*(1-i%2)))]
        box(s,N0-.32,N1+.32,y-D,y+.055,NT,NT+.27,r=.016,kind=0,boss=.016,cell=.10); box(s,N0-.02,N1+.02,y-D,y+.045,NB-.20,NB,r=.014,kind=0,boss=.012,cell=.10); f=plane(y-D+.06,1)
        for i in range(5):
            zz=np.linspace(NB,NT,6); x=s.cuts(N0-.05,N1+.05,.35,.7,off=.4*(i%2)); [s.emit(f,((p,zz[i]),(q,zz[i]),(q,zz[i+1]),(p,zz[i+1])),boss=.03) for p,q in zip(x[:-1],x[1:])]
    trough(s); return write(name,stones_of(s)+[ground(seed,damp)])
def rib(name,seed):
    """ring of dressed stones where masonry ends: both ends and the inside"""
    s=Stones(seed,cell=.07); T,B=.62,.52; IN=HW-.05; m=17; an=np.linspace(0,np.pi,m+1)
    def f(w,a):
        """w: over the front (out to in), along the inside, over the back"""
        w,a=np.broadcast_arrays(np.asarray(w,float),np.asarray(a,float)); r=IN+np.where(w<B,B-w,np.where(w>B+T,w-B-T,0.)); x=np.where(w<B,0.,np.where(w>B+T,T,w-B)); up=a<0; dn=a>np.pi; ca=np.where(up,1.,np.where(dn,-1.,np.cos(a))); sa=np.where(up|dn,0.,np.sin(a)); z=ZS+r*sa+np.where(up,a,np.where(dn,np.pi-a,0.)); p=np.stack([x-T/2,-r*ca,z],-1); rad=np.stack([np.zeros(a.shape),ca,-sa],-1); fr=np.array([-1.,0.,0.]); N=np.where((w<B-1e-6)[...,None],fr,np.where((w>B+T+1e-6)[...,None],-fr,rad)); e=np.abs(w-B)<1e-5; N=np.where(e[...,None],fr+rad,N); e=np.abs(w-B-T)<1e-5; return p,np.where(e[...,None],-fr+rad,N)
    J=[(-WV+i*WV/9,-WV+(i+1)*WV/9) for i in range(9)]; A=J+list(zip(an[:-1],an[1:]))+[(np.pi+WV-b,np.pi+WV-a) for a,b in J[::-1]]
    for i,(a0,a1) in enumerate(A): h=(a1-a0) if (a1<=0 or a0>=np.pi) else (IN+.2)*(a1-a0); t=s.g.normal()*.6+.3; M=B+T*(.42 if i%2 else .58); s.emit(f,((0,a0),(M,a0),(M,a1),(0,a1)),corner=B,boss=.018,tone=t,size=(M,h)); s.emit(f,((M,a0),(2*B+T,a0),(2*B+T,a1),(M,a1)),corner=B+T,boss=.018,tone=t,size=(2*B+T-M,h))
    return write(name,stones_of(s))
def portal(name,seed,W=5.3,top=8.1,old=False):
    """the wall around the mouth, x = 0 is the face of the wall, +x looks out of the mountain"""
    s=Stones(seed,cell=.06); g=s.g; RG=.72; re=HW+RG; ZB=-1.35; n=int(round((top-ZB)/.43)); lv=np.linspace(top,ZB,n+1); lv[1:-1]+=g.uniform(-.03,.03,n-1); face=lambda u,v:(lambda u,v:(np.stack([np.zeros(u.shape),u,v],-1),np.broadcast_to(np.array([1.,0,0]),u.shape+(3,))))(*np.broadcast_arrays(np.asarray(u,float),np.asarray(v,float)))
    half=lambda z:re if z<=ZS else np.sqrt(max(re*re-(z-ZS)**2,0.))
    for i in range(n):
        z1,z0=lv[i],lv[i+1]; h0,h1=half(z0),half(z1)
        if h0==0 and h1==0: iv=[((-W,-W),(W,W))]
        elif h1==0:
            x=np.linspace(-h0,h0,max(int(round(2*h0/.6)),2)+1)
            for a,b in zip(x[:-1],x[1:]): zz=ZS+np.sqrt(max(re*re-max(abs(a),abs(b))**2,0))-.03; s.emit(face,((a,min(zz,z1-.06)),(b,min(zz,z1-.06)),(b,z1),(a,z1)),boss=.05)
            iv=[((-W,-W),(-h0,-h0)),((h0,h0),(W,W))]
        else: iv=[((-W,-W),(-h0,-h1)),((h0,h1),(W,W))]
        for (l0,l1),(r0,r1) in iv:
            x=s.cuts(max(l0,l1),min(r0,r1),.5,1.05,off=.5*(i%2))
            for j in range(len(x)-1):
                q=[x[j],x[j+1],x[j+1],x[j]]
                if j==0: q[0],q[3]=l0,l1
                if j==len(x)-2: q[1],q[2]=r0,r1
                s.emit(face,((q[0],z0),(q[1],z0),(q[2],z1),(q[3],z1)),boss=.055)
    # wedge stones and jambs turn the corner into the tunnel; the middle one stands out
    m=21; an=np.linspace(0,np.pi,m+1)
    def f(w,a):
        w,a=np.broadcast_arrays(np.asarray(w,float),np.asarray(a,float)); fr=w<RG; r=HW+np.where(fr,RG-w,0.); x=np.where(fr,.10,.10-(w-RG)); up=a<0; dn=a>np.pi; ca=np.where(up,1.,np.where(dn,-1.,np.cos(a))); sa=np.where(up|dn,0.,np.sin(a)); z=ZS+r*sa+np.where(up,a,np.where(dn,np.pi-a,0.)); p=np.stack([x,r*ca,z],-1); rad=np.stack([np.zeros(a.shape),-ca,-sa],-1); f_=np.array([1.,0,0]); N=np.where((w<RG-1e-6)[...,None],f_,rad); return p,np.where((np.abs(w-RG)<1e-4)[...,None],f_+rad,N)
    J=[(-WV-.4+i*(WV+.4)/9,-WV-.4+(i+1)*(WV+.4)/9) for i in range(9)]; A=J+list(zip(an[:-1],an[1:]))+[(np.pi+WV+.4-b,np.pi+WV+.4-a) for a,b in ([(-x1,-x0) for x0,x1 in[(-q1,-q0) for q0,q1 in J]])]
    A=J+list(zip(an[:-1],an[1:]))+[(np.pi-b,np.pi-a) for a,b in J]
    for i,(a0,a1) in enumerate(A): e=.62 if i%2 else 1.0; h=(a1-a0) if (a1<=0 or a0>=np.pi) else (HW+.3)*(a1-a0); s.emit(f,((0,a0),(RG+e,a0),(RG+e,a1),(0,a1)),corner=RG,boss=.030,tone=g.normal()*.7+.35,size=(RG+e,h))
    box(s,-.35,.26,-.26,.26,ZS+HW-.02,ZS+HW+1.02,r=.02,kind=0,boss=.02,cell=.07,tone=.6)
    for sg in(-1,1):                                                                # pillars at both sides
        z=ZB
        while z<top-.02:
            h=min(g.uniform(.44,.56),top-z)
            if top-z-h<.25: h=top-z
            box(s,-.30,.24,sg*(W-.42)-.46,sg*(W-.42)+.46,z+.004,z+h-.004,r=.02,kind=0,boss=.035,cell=.07); z+=h
    y=-W-.12; 
    while y<W+.12-.01:                                                              # cornice, and the wall above it
        l=g.uniform(1.,1.45); l=W+.12-y if W+.12-y-l<.6 else l; box(s,-.42,.40,y+.005,y+l-.005,top,top+.27,r=.022,kind=1,boss=.014,cell=.08); y+=l
    k=np.concatenate(s.K); v,n_,L,ff,pp=s.save(name,err=.003); return len(ff)
if __name__=='__main__':
    J={'tube_rock_%d'%i:(lambda k,a:rock(k,a[0],a[1]),(4+i,d)) for i,d in enumerate((.10,.30,.55,.05,.20,.42))}; J.update({'tube_lining_%d'%i:(lambda k,a:lining(k,a[0],a[1]),(200+i,d)) for i,d in enumerate((.10,.45,.0,.28))}); J.update({'tube_niche_%d'%i:(lambda k,a:lining(k,a[0],a[1],True),(210+i,d)) for i,d in enumerate((.10,.40))}); J.update({'tube_rib_%d'%i:(rib,220+i) for i in(0,1)}); J.update({'portal_%d'%i:(portal,230+i) for i in(0,1)})
    for k,(f,a) in J.items():
        if len(sys.argv)<2 or any(k.startswith(p) for p in sys.argv[1:]): f(k,a)
