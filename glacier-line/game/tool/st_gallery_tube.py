"""the tube of the gallery behind the iron door, metre 10 to its opening in the hidden siding: blasted rock, concrete cast against boards, a vault of masonry, the floor with its ditch and puddles, the side chamber.
u metre, n to the right, h above the line of the floor; meshes come out in the frame MG (zero at 130,210,260, not turned)"""
from st_gallery_base import *
SEC=[(8.8,24.,'cast'),(24.,47.,'rock'),(47.,66.,'sets'),(66.,92.,'rock'),(92.,116.,'stone'),(116.,146.,'rock'),(146.,170.,'cast'),(170.,196.,'arches'),(196.,228.,'rock'),(228.,256.,'sets'),(256.,288.,'rock'),(288.,310.35,'cast')]
CUT=[8.8,24.,47.,66.,92.,116.,146.,170.,196.,228.,256.,288.,310.35]                     # the gallery is handed over in twelve models
GAUGE=.30                                                                                # half the gauge of the old rails
class Prof:
    """clear outline across the gallery: half width w, upright up to a, top at H; s runs from the left foot (b below the floor) over the roof to the right foot"""
    def __init__(s,w,a,H,b=.35):
        t=np.linspace(np.pi,0,361); A_=np.stack([w*np.cos(t),a+(H-a)*np.sin(t)],1); P=np.concatenate([[(-w,-b)],A_,[(w,-b)]]); s.w,s.a,s.H,s.b=w,a,H,b; s.d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; s.P=P; s.S=float(s.d[-1]); q=np.linspace(0,s.S,1201); s.q=q; T=np.gradient(np.stack([np.interp(q,s.d,P[:,i]) for i in(0,1)],1),axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); s.N=np.stack([-T[:,1],T[:,0]],1); s.D=np.stack([np.interp(q,s.d,P[:,i]) for i in(0,1)],1); s.tree=cKDTree(s.D)
    def __call__(s,q): q=np.asarray(q,float); return np.interp(q,s.d,s.P[:,0]),np.interp(q,s.d,s.P[:,1]),np.interp(q,s.q,s.N[:,0]),np.interp(q,s.q,s.N[:,1])
    def at(s,h,right=True): """place on the outline at a height of the walls"""; return s.S-(h+s.b) if right else h+s.b
    def dist(s,n,h):
        """signed distance (outside positive) of points across the gallery; there is no floor"""
        n,h=np.asarray(n,float),np.asarray(h,float); d,_=s.tree.query(np.stack([n.ravel(),np.maximum(h.ravel(),-s.b)],1)); top=s.a+(s.H-s.a)*np.sqrt(np.clip(1-(n/s.w)**2,0,1)); return np.where((np.abs(n)<s.w)&(h<top),-1.,1.)*d.reshape(n.shape)
ROCK,CASTP,VAULT=Prof(1.00,1.15,2.22),Prof(1.08,1.32,2.32),Prof(1.07,1.28,2.36)
SETP=Prof(1.17,1.62,2.46)                                                                  # room for the timber sets
def _wider():
    q=np.linspace(0,ROCK.S,241); n,h,a,b=ROCK(q); t=np.linspace(0,1.2,241); D=SETP.dist(n[:,None]+a[:,None]*t,h[:,None]+b[:,None]*t); e=np.array([t[np.flatnonzero(d<0)[-1]] if (d<0).any() else 0. for d in D]); e=np.convolve(np.pad(e,4,mode='edge'),np.ones(9)/9,'valid'); return q,e
_WQ,_WE=_wider(); TIMBER=((47.,66.),(228.,256.))
def wider(u,s):
    u=np.asarray(u,float); k=0*u
    for a,b in TIMBER: k=np.maximum(k,ss(a-.1,a+.75,u)*ss(b+.1,b-.75,u))
    return k*np.interp(s,_WQ,_WE)
def surf(pr,u,s,off=0.):
    """points and directions (into the rock) of a lining or of the clear profile"""
    u,s=np.broadcast_arrays(np.asarray(u,float),np.asarray(s,float)); n,h,a,b=pr(s); r=WAY.right(u); N=r*a[...,None]+Z3*b[...,None]; return G(u,n,h)+N*np.asarray(off)[...,None] if np.ndim(off) else G(u,n,h)+N*off,N
_tab=lambda *q:(np.array(q[::2],float),np.array(q[1::2],float))
ROUGH=_tab(24,.95,46,1.0,48,1.0,65,1.0,67,.95,92,1.0,116,1.05,146,1.10,170,.92,196,.90,228,.95,230,1.18,254,1.18,257,1.0,288,.95); BIG=_tab(24,.2,46,.3,48,.6,65,.6,67,.2,92,.3,116,.6,146,.5,170,.1,196,.2,226,.4,230,.95,254,.95,257,.3,288,.2); WET=_tab(10,.10,24,.20,34,.42,47,.22,66,.36,80,.22,92,.40,104,.62,116,.72,130,.95,146,.90,170,.70,182,.45,196,.40,210,.62,228,.40,242,.66,256,.45,272,.30,288,.36,300,.55,312,.62)
_g=np.random.default_rng(41); ROUNDS=20.+np.r_[0,np.cumsum(_g.uniform(1.10,1.48,240))]; ROUNDS=ROUNDS[ROUNDS<296]
def lookout(u): u=np.asarray(u,float); k=np.clip(np.searchsorted(ROUNDS,u,side='right')-1,0,len(ROUNDS)-2); return .015+.125*np.clip((u-ROUNDS[k])/(ROUNDS[k+1]-ROUNDS[k]),0,1)**1.15        # every round of holes was drilled a little outwards
def _holes():
    """the outer holes of every round that are still to be seen as half a pipe in the rock, and the straight line on which each lies: (from, to, place on the outline, its slant, depth there at the start, change of depth per metre). Only where the rock broke right along the hole"""
    g=np.random.default_rng(43); H_=[]
    for a,b in zip(ROUNDS[:-1],ROUNDS[1:]):
        s=.55+g.uniform(0,.2)
        while s<ROCK.S-.5:
            if g.random()<.62: x0=0. if g.random()<.6 else g.uniform(0,.45); x1=min(x0+g.uniform(.35,1.),1.); H_.append((a+(b-a)*x0+.01,a+(b-a)*x1-.01,s,g.normal(0,.03)))
            s+=g.uniform(.38,.56)
    H_=np.array(H_); t=np.linspace(0,1,17); U_=H_[:,:1]+(H_[:,1:2]-H_[:,:1])*t; S_=H_[:,2:3]+H_[:,3:4]*(U_-H_[:,:1]); P,_=surf(ROCK,U_.ravel(),S_.ravel()); R,_=_depth(P,U_.ravel(),S_.ravel(),ROCK,False,U_.shape); out=[]
    for (a,b,s,sl),u,r in zip(H_,U_,R):
        k=np.median(r); m=np.abs(r-k)<.085
        if m.sum()<7: continue
        c,d=np.polyfit(u[m]-a,r[m],1); c=np.clip(c,-.05,.22); d=np.median(r[m]-c*(u[m]-a)); m=np.abs(r-(d+c*(u-a)))<.055
        if m.sum()<7: continue
        i=np.flatnonzero(m); j=np.split(i,np.flatnonzero(np.diff(i)>1)+1); j=max(j,key=len)
        if len(j)<5: continue
        out.append((u[j[0]],u[j[-1]],s+sl*(u[j[0]]-a),sl,d+c*(u[j[0]]-a)+.008,c))
    return out
_HO=[]
def holes():
    if not _HO: _HO.append(_holes())
    return _HO[0]
def depth(u,s,pr=ROCK,grooves=True):
    """how far the broken rock lies behind the clear profile, and its cracks"""
    u,s=np.broadcast_arrays(np.asarray(u,float),np.asarray(s,float)); sh=u.shape; u,s=u.ravel(),s.ravel(); P,_=surf(pr,u,s); return _depth(P,u,s,pr,grooves,sh)
def _depth(P,u,s,pr,grooves,sh):
    r,c=broken(P,3,1.,np.interp(u,*BIG)); r=r*np.interp(u,*ROUGH)+lookout(u)+.012*c*c
    if pr is ROCK: r=r+wider(u,s)
    if grooves:
        lo,hi=u.min(),u.max()
        for a,b,q,sl,d,sd in holes():
            if b<lo or a>hi: continue
            i=np.flatnonzero((u>=a)&(u<=b)&(np.abs(s-q)<.11))
            if len(i): x=s[i]-q-sl*(u[i]-a); e=ss(0,.05,np.minimum(u[i]-a,b-u[i])); w=np.exp(-(np.abs(x)/.040)**3)*e; k=d+sd*(u[i]-a); r[i]=r[i]*(1-w)+k*w+np.sqrt(np.maximum(.0185**2-x*x,0))*(e>.3); c[i]*=1-w
    n,h,_,_=pr(s); foot=ss(.55,-.05,h)*(s*0+1); r=r*(1-.45*foot); return np.maximum(r,.03).reshape(sh),c.reshape(sh)
def look(P,u,h,c,seed=0):
    """layers of the rock (cr tone wet cav)"""
    f=lambda s,sd,o=4,z=1.:fbm(P[:,0],P[:,1],P[:,2]*z,scale=s,oct=o,seed=sd+seed); b=np.interp(u,*WET); w=np.clip(b+.75*f(1.6,71,4,.35)+.25*ss(1.2,2.2,h)*(b-.2),0,1); k=np.clip(ss(.10,.42,f(1.1,73,4,.30)+.35*(b-.5))*ss(.35,.8,b)*1.1,0,1); return np.stack([np.clip(ss(.45,1.,c)*(.45+.9*f(.7,74)),0,1),np.clip(.46+.62*f(2.4,75)+.25*f(.5,76),0,1),w,k*ss(-.2,.5,h)],1)
def rock(u0,u1,ds=.0135,du=.027,lip=.05,err=.0062):
    """a length of blasted tube. Its ends reach a little into the neighbours"""
    V=[]; m=max(int(np.ceil((u1-u0)/6.5)),1); e=np.linspace(u0-lip,u1+lip,m+1); s=np.linspace(0,ROCK.S,int(ROCK.S/ds)+1)
    for a,b in zip(e[:-1],e[1:]):
        x=np.linspace(a,b,int((b-a)/du)+1); k=ROUNDS[(ROUNDS>a+.02)&(ROUNDS<b-.02)]; x=np.sort(np.r_[x[np.abs(x[:,None]-k[None]).min(1)>.009] if len(k) else x,k-.004,k+.004]); U_,S_=np.meshgrid(x,s,indexing='ij'); u,q=U_.ravel(),S_.ravel(); P,N=surf(ROCK,u,q); r,c=_depth(P,u,q,ROCK,True,(len(u),)); v=P+N*r[:,None]; h=ROCK(q)[1]; f=gridf(len(x),len(s)); f=facing(v,f,-N); V.append(thin(v,f,look(v,u,h,c),err,wn=.005,wl=.011))
    return join(V)
# ---- the side chamber: one skin over gallery, neck and room
CH=80.2; NECK=(1.08,2.12); ROOM=(2.35,2.62,-1.95,-5.75)                                 # its metre; neck: half width, height; room: half width, height, from, to
def chamber(h_=.042,u0=74.6,u1=85.9,ends=.07):
    """gallery between metre 74.6 and 85.9 with the room on its left"""
    P0=WAY([u0-.5,u1+.5,CH],[0,0,-6.9],0)-MG[:,3]; lo=np.r_[P0[:,:2].min(0)-1.9,G(CH)[2]-.62]; hi=np.r_[P0[:,:2].max(0)+1.9,G(CH)[2]+3.65]; lo,n,_=lattice(lo,hi,h_); x,y,z=(lo[i]+np.arange(n[i])*h_ for i in range(3)); X,Y=np.meshgrid(x,y,indexing='ij'); u,a,_=WAY.find(np.c_[X.ravel()+MG[0,3],Y.ravel()+MG[1,3],np.zeros(X.size)]); zl=WAY.p(u)[:,2]-MG[2,3]; F=np.empty(n,np.float32); xu=u-CH
    for k,q in enumerate(z): h=q-zl; F[:,:,k]=_room(xu,a,h).reshape(n[:2])
    g=np.stack(np.gradient(F,h_),-1).reshape(-1,3); near=np.flatnonzero((F.ravel()>-.06)&(F.ravel()<1.25)&np.repeat(((u>u0-.45)&(u<u1+.45)).reshape(n[:2]).ravel(),n[2])); i2=near//n[2]; k=near%n[2]; Q=np.c_[X.ravel()[i2],Y.ravel()[i2],z[k]]; N=g[near]; N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-9; f0=F.ravel()[near]; r,c=broken(Q-N*f0[:,None],3,1.,np.interp(u[i2],*BIG)); inside=ss(-1.1,-1.9,a[i2]); r=r*np.interp(u[i2],*ROUGH)+lookout(u[i2])*(1-inside)+.06*inside; hh=z[k]-zl[i2]; r=np.maximum(r*(1-.45*ss(.55,-.05,hh)),.03); W=F.copy().ravel()-.45; W[near]=f0-r; v,f=nets(-W.reshape(n),lo,h_)
    U_,A_,H_=WAY.find(v+MG[:,3]); f=f[(H_[f].min(1)>-.42)]; V=np.c_[v,U_,A_,H_]; g_=np.minimum(U_-(u0-ends),(u1+ends)-U_); v,f,L,_=cut(v,f,np.c_[U_,A_,H_],g_); f=f[~((np.abs(L[f,1]).min(1)>6.8))]; f=grown(v,f,4000); v,f,L=tidy(v,f,L); _,c=broken(v,3,1.,.2); lay=look(v,L[:,0],L[:,2],c); lay[:,2]=np.clip(lay[:,2]-.10*ss(-1.5,-2.5,L[:,1]),0,1); return thin(v,f,lay,.0055,wn=.005,wl=.011)
def _room(xu,a,h):
    """distance to the clear outline of gallery, neck and room together (outside positive)"""
    t=ROCK.dist(a,h); x=np.abs(xu); nk=np.maximum(np.maximum(x-NECK[0],h-(NECK[1]-.42*(x/NECK[0])**2)),np.maximum(a+.3,ROOM[2]-.6-a)); rm=np.maximum(np.maximum(x-ROOM[0],h-(ROOM[1]-.55*(x/ROOM[0])**2)),np.maximum(a-ROOM[2],ROOM[3]-a)); return smin(smin(t,nk,.22),rm,.30)
# ---- linings
def cast(u0,u1,seed,ties=True):
    """concrete vault with the marks of its boards; layers a tone cr cav wet"""
    pr=CASTP; fun=lambda s,t:(lambda q:(q[0],-q[1]))(surf(pr,s,t)); v,f,L,U=boards(fun,u0,u1,.05,pr.S-.05,seed,(.095,.150),3.0,.16,([.62,1.45,pr.S-.62,pr.S-1.45,pr.S/2-.55,pr.S/2+.55],1.0) if ties else None); u,n,h=WAY.find(v+MG[:,3]); return v,f,soil(v,u,n,h,L),U
def soil(v,u,n,h,L,more=0.):
    """dirt and wet of eighty years on concrete"""
    f=lambda s,sd,o=4,z=1.:fbm(v[:,0],v[:,1],v[:,2]*z,scale=s,oct=o,seed=sd); L=L.copy(); b=np.interp(u,*WET); L[:,1]=np.clip(L[:,1]+more+.06+.42*np.clip(f(1.2,311),-.2,1)+.55*(1-ss(-.15,.30,h+.20*f(.7,312))),0,1); L[:,4]=np.clip(b*.75+.9*f(1.15,313,4,.18)+.18*ss(1.5,2.2,h),0,1); return L
def endface(u,pr,out=.62,back_=False,seed=0,rough=.012,inner=None):
    """the end of a lining, seen from the rock next to it: a ring across the gallery. back_: it looks back to the smaller metres. Gives v,f,(a tone cr cav wet),uv"""
    s=np.linspace(.05,pr.S-.05,190); k=np.r_[0,.012,.05,np.linspace(.12,out,6)]; S_,K=np.meshgrid(s,k,indexing='ij'); P,N=surf(pr,u,S_.ravel()); d=WAY.ahead(u)*(-1 if back_ else 1); e=np.where(K.ravel()<.006,-.013,0.)*1.; v=P+N*(K.ravel()-(0. if inner is None else inner))[:,None]; v=v+d*(e+rough*fbm(v[:,0],v[:,1],v[:,2],scale=.35,oct=4,seed=91+seed)*(K.ravel()>.02))[:,None]; f=facing(v,gridf(len(s),len(k)),d); h=pr(S_.ravel())[1]; L=np.stack([.5+0*h,.25+.5*(1-ss(-.1,.4,h)),np.where(K.ravel()<.006,.35,0),0*h,.3+0*h],1); return v,f,L,np.stack([K.ravel(),S_.ravel()],1)
def masonry(u0,u1,seed=61):
    """a vault of rough stones, stone by stone, and the mortar behind them. Two lists of (v,f,layers sid tone a cav wet)"""
    pr=VAULT; g=np.random.default_rng(seed); T=[.06]
    while T[-1]<pr.S-.30: T.append(T[-1]+g.uniform(.185,.285))
    T=np.array(T); T=.06+(T-.06)*(pr.S-.12)/(T[-1]-.06); V,F,L=[],[],[]; m=0; sid=1
    for i,(a,b) in enumerate(zip(T[:-1],T[1:])):
        x=u0-g.uniform(0,.35)
        while x<u1:
            w=g.uniform(.30,.68); xa,xb=max(x,u0),min(x+w,u1); x+=w; sid+=1
            if xb-xa<.10: continue
            gap=.0065; ex=lambda l:np.r_[0,.004,.012,.026,np.linspace(.05,l-.05,max(int((l-.10)/.026),2)),l-.026,l-.012,l-.004,l]; p,q=ex(xb-xa-2*gap),ex(b-a-2*gap); X,Y=np.meshgrid(p,q,indexing='ij'); lx,ly=p[-1],q[-1]; X_,Y_=X+xa+gap,Y+a+gap; ed=np.minimum(np.minimum(X,lx-X),np.minimum(Y,ly-Y)); un=fbm(X_.ravel(),Y_.ravel(),0*X_.ravel()+sid*.77,scale=.30,oct=3,seed=seed+1).reshape(X.shape)*.022
            zz=0*X_.ravel()+sid*3.1; F_=lambda s_,o_,k_:fbm(X_.ravel(),Y_.ravel(),zz,scale=s_,oct=o_,seed=seed+k_).reshape(X.shape); rel=-(g.uniform(.004,.034)*ss(-.002,.014,ed+.010*F_(.06,2,5))+F_(.13,4,2)*.024*ss(0,.022,ed)-np.abs(F_(.075,3,7))*.020*ss(0,.016,ed)+g.normal(0,.055)*(X-lx/2)+g.normal(0,.055)*(Y-ly/2)+g.normal(0,.004)); rel=rel+.050*(ed<=0)+.0045*(ed<.006); P,N=surf(pr,(X_+un*(1-ss(.0,.07,ed))).ravel(),(Y_+un[::-1,::-1]*(1-ss(.0,.07,ed))).ravel(),rel.ravel()); f=gridf(len(p),len(q)); f=facing(P,f,-N); t=np.clip(g.normal(-.35,.55),-1.6,1.1); V.append(P); F.append(f+m); L.append(np.tile([sid,t,(sid*.61803)%1,0,0],(len(P),1))); m+=len(P)
    v,f,L=np.concatenate(V),np.concatenate(F),np.concatenate(L); s=np.linspace(.03,pr.S-.03,int(pr.S/.034)); x=np.linspace(u0,u1,int((u1-u0)/.034)); X,S_=np.meshgrid(x,s,indexing='ij'); P,N=surf(pr,X.ravel(),S_.ravel()); P=P+N*(.0105+.010*fbm(P[:,0],P[:,1],P[:,2],scale=.10,oct=4,seed=seed+3))[:,None]; f2=facing(P,gridf(len(x),len(s)),-N); out=[]
    for a,b,l in((v,f,L),(P,f2,np.tile([7.,-1.6,0,0,0],(len(P),1)))): u,n,h=WAY.find(a+MG[:,3]); l=np.asarray(l,float); l[:,3]=np.clip(.12+.30*fbm(a[:,0],a[:,1],a[:,2],scale=1.2,oct=3,seed=64)+.45*(1-ss(-.1,.35,h)),0,1); l[:,4]=np.clip(np.interp(u,*WET)*.9+.8*fbm(a[:,0],a[:,1],a[:,2]*.2,scale=1.0,oct=4,seed=65),0,1); out.append((a,b,l))
    a,b,l=out[0]; l2=np.c_[l[:,0]/400.,l[:,1:]]; w,f_,l2=thin(a,b,l2,.0016,wn=.004); l2[:,0]=np.round(l2[:,0]*400.); return (w,f_,l2),thin(*out[1],.003)
# ---- the floor
_KIND=lambda u:np.interp(u,*_tab(10,.18,23.9,.18,24.1,1.,91.9,1.,92.1,.35,115.9,.35,116.1,1.,145.9,1.,146.1,.2,169.9,.2,170.1,.95,287.9,.95,288.1,.2,311,.2))
def _pools():
    """puddles: metre, right, half length, half width, height of the water above the zero point"""
    g=np.random.default_rng(47); out=[]; u=12.
    while u<262:
        u+=g.uniform(.8,3.3)*(1. if u<108 or u>150 else 2.); sl=abs(float(WAY.slope(u)[2])); R=g.uniform(.22,.62)
        if sl>.045: R*=.55
        n=g.choice([g.uniform(-.75,-.35),g.uniform(-.2,.2),g.uniform(-.75,.5)]); out.append((u,n,R*g.uniform(1.0,1.6),R*g.uniform(.55,.9),float(WAY.p(u)[2])-MG[2,3]-.010-.55*sl*R))
    return out
POOLS=_pools(); DITCH=.80
def ground(u,n,fine=True,water=True):
    """height of the floor above its line, and its layers (tone wet a)"""
    u,n=np.broadcast_arrays(np.asarray(u,float),np.asarray(n,float)); sh=u.shape; u,n=u.ravel(),n.ravel(); q=G(u,n); f=lambda s,sd,o=3:fbm(q[:,0],q[:,1],0*u,scale=s,oct=o,seed=sd); k=_KIND(u); h=f(.95,201)*.030*(.4+.6*k)-.004; rubble=ss(.72,1.45,np.abs(n)+.10*f(.6,205)); h=h+rubble*(.13*k+.01)*(1+1.2*f(.5,206)); nd=DITCH+.035*f(2.2,207)*k; dd=np.abs(n-nd); dt=ss(.185,.075,dd+.02*f(.3,208)*k); block=ss(.25,.45,f(1.7,209))*k*.55; h=h-.165*dt*(1-block); h=h+.035*ss(112.,122.,u)*ss(150.,139.,u)-.012*np.exp(-(n/.18)**2)
    lz=WAY.p(u)[:,2]-MG[2,3]; wet=np.clip(np.interp(u,*WET)*.55+.10+.55*f(1.5,210,4),0,.74); tone=np.clip(.34+.85*f(1.9,211)+.35*rubble*k+.25*(k<.5),0,1); a=np.clip(.5+.7*f(1.3,212),0,1)
    if fine: h=h+f(.24,202)*.017+np.abs(f(.10,203,4))*.013+f(.035,204,2)*.0035
    W=np.full(len(u),-1.)
    for uc,nc,ru,rn,zw in POOLS:
        i=np.flatnonzero((np.abs(u-uc)<ru*1.3)&(np.abs(n-nc)<rn*1.4))
        if not len(i): continue
        r=np.hypot((u[i]-uc)/ru,(n[i]-nc)/rn)+.35*fbm(q[i,0],q[i,1],0*i,scale=.35,oct=3,seed=213); h[i]=h[i]-.034*np.clip(1.15-r*r,0,1); deep=np.minimum(zw-lz[i]-h[i],(1.30-r)*.05)
        if water: h[i]=np.where(deep>0,zw-lz[i],h[i])
        W[i]=np.maximum(W[i],deep); wet[i]=np.maximum(wet[i],.70*ss(1.35,1.0,r))
    st=-.118+.0022*fbm(q[:,0]*1.,q[:,1],0*u,scale=.16,oct=2,seed=214); und=np.minimum(st-h,(dt-.3)*.05)
    if water: h=np.where(und>0,st,h)
    W=np.maximum(W,und); wet=np.maximum(np.minimum(np.maximum(wet,.72*dt),.74),np.clip(.87+W*12.,0,1)); return h.reshape(sh),np.stack([tone,wet,a],1).reshape(sh+(3,))
def floor(u0,u1,lip=.0,room=False):
    """the skin of the floor; layers tone wet a"""
    x=np.linspace(u0-lip,u1+lip,int((u1-u0)/.030)+1); w=1.80 if _KIND((u0+u1)/2)>.5 else 1.14; n=np.unique(np.r_[np.arange(-w,w+.01,.031),np.arange(DITCH-.24,DITCH+.24,.014)]); X,N=np.meshgrid(x,n,indexing='ij'); h,L=ground(X,N); v=G(X,N,h).reshape(-1,3); f=facing(v,gridf(len(x),len(n)),np.array([0,0,1.])); return thin(v,f,L.reshape(-1,3),.0030,wn=.004,wl=[.015,.05,.015])
def room_floor():
    """the floor of the side chamber"""
    x=np.arange(-3.05,3.06,.032); n=np.arange(-6.6,-1.0,.032); X,N=np.meshgrid(x,n,indexing='ij'); u,a=X.ravel()+CH,N.ravel(); q=G(u,a); f=lambda s,sd,o=3:fbm(q[:,0],q[:,1],0*u,scale=s,oct=o,seed=sd); z0=float(WAY.p(CH)[2])-MG[2,3]; edge=np.maximum(np.abs(X.ravel())-ROOM[0]+.35,ROOM[3]+.35-a); t=ss(-1.0,-1.75,a); h0,_=ground(u,a); hz=G(u,a)[:,2]+h0; z1=z0-.004+f(.95,221)*.026+f(.24,222)*.015+np.abs(f(.10,223,4))*.011+.13*ss(-.1,.55,edge+.2*f(.5,224)); z=hz*(1-t)+z1*t+.0015*t; v=np.c_[q[:,:2],z]; L=np.stack([np.clip(.55+.8*f(1.7,225),0,1),np.clip(.18+.5*f(1.4,226),0,.7),np.clip(.55+.6*f(1.2,227),0,1)],1); k=a<-1.02; g_=gridf(len(x),len(n)); return thin(v,facing(v,g_,np.array([0,0,1.])),L,.0030,wn=.004,wl=.03)
# ---- the end at the hidden siding
GP=np.array([196.0,389.4,270.12]); GY=28.; GW,GH=1.50,2.15; SIDE=Way('siding'); GD=np.array([math.sin(math.radians(GY)),math.cos(math.radians(GY)),0.]); GR=np.array([GD[1],-GD[0],0.])
def doorway(off=0.):
    """outline of the opening in the wall of the siding: (to the right, up), from the right foot over the arch to the left foot"""
    r=GW/2+off; h=GH-GW/2*.92; t=np.linspace(0,np.pi,49); return np.concatenate([[(r,-.30)],np.stack([r*np.cos(t),h+(GW/2*.92+off)*np.sin(t)],1),[(-r,-.30)]])
def to_side(q,n): """points of the valley moved along the gallery into the plane n metres beside the siding"""; _,m,_=SIDE.find(q); d=GD@SIDE.right(336.6); return q+GD*((n-m)/d)[:,None]
BULK=310.35                                                                              # the wall across the gallery in which the last passage begins
def passage():
    """the last piece: passage of 1.5 x 2.15 m to the siding, the wall in which it begins, its broken edge. Three times (v,f,(a tone cr cav wet),uv)"""
    d=WAY.ahead(BULK); r=WAY.right(BULK); O=WAY(BULK); p=doorway(); e=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; q=np.linspace(0,e[-1],96); p=np.stack([np.interp(q,e,p[:,i]) for i in(0,1)],1); W=GP+GR*p[:,:1]+Z3*p[:,1:]; A_=W+GD*(((O-W)@d)/(GD@d))[:,None]; E=to_side(W,-2.88); n=12; S=np.array([A_*(1-t)+E*t for t in np.linspace(0,1,n)]); v=S.reshape(-1,3)-MG[:,3]; f=gridf(n,96); mid=np.repeat(S.mean(1),96,0)-MG[:,3]; f=facing(v,f,mid-v); no=normals(v,f); ln=np.linalg.norm(S-S[:1],axis=2).ravel(); en=np.minimum(ln,np.linalg.norm(S-S[-1:],axis=2).ravel()); v=v+no*(fbm(v[:,0],v[:,1],v[:,2],scale=.35,oct=4,seed=333)*.010*ss(0,.1,en))[:,None]
    # the wall: a ring of quads between this outline and the profile of the vault
    a=np.stack([(A_-O)@r,A_[:,2]-O[2]],1); s=np.linspace(CASTP.S-.02,.02,96); bn,bh,_,_=CASTP(s); b=np.stack([bn*1.02,bh+.02*(bh>1)],1); k=np.r_[0,.04,np.linspace(.12,1,14)]; Q=a[None]*(1-k[:,None,None])+b[None]*k[:,None,None]; w=O-MG[:,3]+r*Q[...,0].reshape(-1,1)+Z3*Q[...,1].reshape(-1,1); g=facing(w,gridf(len(k),96),-d); w=w-d*((fbm(w[:,0],w[:,1],w[:,2],scale=.45,oct=4,seed=334)*.008)*np.repeat(k>0,96))[:,None]; lay=lambda x,t:np.stack([.45+0*t,.18+0*t,0*t,0*t,0*t],1); u_,n_,h_=WAY.find(v+MG[:,3]); u2,n2,h2=WAY.find(w+MG[:,3]); X=Q.reshape(-1,2)
    ed=chamfer(A_-MG[:,3],np.stack([p[:,0]*0+GR[i]*np.sign(p[:,0])*(p[:,1]<GH-GW/2*.92)+np.where(p[:,1]<GH-GW/2*.92,0,(p[:,0]*GR[i]+Z3[i]*(p[:,1]-(GH-GW/2*.92)))/np.maximum(np.hypot(p[:,0],p[:,1]-(GH-GW/2*.92)),.1)) for i in range(3)],1),GD,.016,5); u3,n3,h3=WAY.find(ed[0]+MG[:,3])
    return [(v,f,soil(v,u_,n_,h_,lay(v,ln)),np.stack([np.tile(q,n),ln],1)),(w,g,soil(w,u2,n2,h2,lay(w,X[:,0])),X[:,::-1]+3.),(ed[0],ed[1],soil(ed[0],u3,n3,h3,ed[2]),ed[3])]
# ---- finding the finished wall: for pins, lamps, marks
def wall(u,h,right=True,pr=None):
    """place on the finished wall of the gallery at a metre and a height, and the direction away from it"""
    pr=pr or lining_of(u); s=pr.at(h,right);
    if h>pr.a: q=np.linspace(0,pr.S,2400); n_,h_,_,_=pr(q); k=(n_>0)==right; s=q[k][np.abs(h_[k]-h).argmin()]
    r=float(depth(np.array([u]),np.array([s]),pr)[0][0]) if pr is ROCK else 0.; P,N=surf(pr,u,s,r); return P,-N,s,r
def lining_of(u):
    for a,b,k in SEC:
        if a<=u<b: return CASTP if k=='cast' else VAULT if k=='stone' else ROCK
    return CASTP
