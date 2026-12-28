"""outside of the mountain: flat stones on both banks, stones in the stream, log steps and marks of the footpath, the ledge hacked into the great cliff with its rings, pins, boards and rope, the hollow behind the waterfall. Places are points of the valley, meshes come out around the zero points MO (ledge) and MA (hollow)"""
from st_gallery_base import *
from st_gallery_wood import Wood
import st_gallery_data as DA
import st_gallery_tube as TB
MA=move(56.,123.,262.); LU=DA.LEDGE[:,0]; _sm=lambda a:np.convolve(np.pad(a,1,mode='edge'),[.25,.5,.25],'valid'); _ENV=_sm(DA.LEDGE[:,1]); _WALL=DA.LEDGE[:,2:6]; _DROP=DA.LEDGE[:,6:11]
UA,UE=-1.15,62.6                                                                         # where the ledge begins and ends (metres of path_ledge)
GAPS=((6.05,8.15),(26.0,28.5),(59.2,61.2))                                               # here the rock has gone: boards on pins
bell=lambda u,a,w:np.exp(-((np.asarray(u,float)-a)/w)**2)
def centre(u):
    """how far the middle of the ledge lies from path_ledge, towards the cliff"""
    u=np.asarray(u,float); return np.interp(u,LU,_ENV)-.45-.30*ss(3.8,2.4,u)-.38*bell(u,21.,1.2)-.12*bell(u,33.,1.)-.10*bell(u,29.,1.)
_zu=np.r_[UA,-.4,0,1,2,3,4,np.arange(5,66.5,.5)]; _zz=np.r_[237.75,238.35,238.70,239.72,240.50,241.05,241.58,LEDGE.p(np.arange(5,66.5,.5))[:,2]]
slope_line=lambda u:np.interp(u,_zu,_zz)
def _stairs():
    """edges of the steps: metre where each begins, its height"""
    g=np.random.default_rng(21); u=UA; z=float(slope_line(UA)); U_,Z_=[u],[z]
    while u<UE+1:
        s=max(float(slope_line(u+.5)-slope_line(u))/.5,.05); r=g.uniform(.14,.22) if s<.5 else g.uniform(.21,.26); u2=u+.02
        while slope_line(u2)-z<r and u2<UE+1.5: u2+=.01
        u=u2; z=float(slope_line(u)); U_.append(u); Z_.append(z)
    U_,Z_=np.array(U_),np.array(Z_); k=int(np.searchsorted(U_,2.3)); n=round((Z_[k]-Z_[0])/.172); z=Z_[0]+(Z_[k]-Z_[0])*(np.arange(n)+np.r_[0.,g.uniform(-.09,.09,n-1)])/n; f=np.arange(UA,3.,.002)      # the steep beginning: low steps close together, so that nobody gets caught beside the middle
    return np.r_[np.interp(z,slope_line(f),f),U_[k:]],np.r_[z,Z_[k:]]
SU,SZ=_stairs()
def tread(u):
    """height of the ledge at a metre, step by step"""
    u=np.asarray(u,float); k=np.clip(np.searchsorted(SU,u,side='right')-1,0,len(SU)-1); d=u-SU[k]; a=SZ[k]; b=SZ[np.maximum(k-1,0)]; return b+(a-b)*ss(-.001,.05,d)+.05*np.clip(d,0,1.2)
def gap(u):
    u=np.asarray(u,float); r=0*u
    for a,b in GAPS: r=np.maximum(r,ss(a,a+.30,u)*ss(b,b-.30,u))
    return r
def LP(u,r,z):
    """valley point: metre of path_ledge, distance towards the cliff, height"""
    u,r,z=np.broadcast_arrays(np.asarray(u,float),np.asarray(r,float),np.asarray(z,float)); P=LEDGE.p(u)+_R(u)*r[...,None]; P[...,2]=z; return P
def _R(u): u=np.asarray(u,float); return -LEDGE.right(u)*np.sign((-LEDGE.right(20.))@np.array([1.,0,0]))
def floorz(u,r):
    """height of the ledge at any point of it"""
    u=np.asarray(u,float); q=LP(u,r,0.); f=lambda s,sd,o=3:fbm(q[...,0].ravel(),q[...,1].ravel(),0*q[...,0].ravel(),scale=s,oct=o,seed=sd).reshape(u.shape); uw=u+.09*f(.6,501); return tread(uw)+.030*f(.55,502)+.012*f(.13,503)+.02*ss(.1,.5,r-centre(u))-gap(u+.12*f(.5,504))*(1.25+.5*f(.7,505)),q
def ledge(u0,u1,du=.040):
    """the shelf with the broken rock below it: v,f,layers (tone cr cav wet), around MO"""
    u=np.linspace(u0,u1,int((u1-u0)/du)+1); c=centre(u); e=c-.50+.10*fbm(u,0*u,0*u,scale=1.1,oct=3,seed=511)+.05*fbm(u,0*u,0*u+3,scale=.22,oct=2,seed=512); D=np.array([np.interp(u,LU,_DROP[:,k]) for k in(2,3,4)]).max(0); D=np.clip(D-(LEDGE.p(u)[:,2]-tread(u)),.4,6.)+.9; inn=np.interp(u,LU,np.maximum(_WALL[:,0],.2))+.45+.55; nf,nd=int(1.0+2.2/.042),84; tf=np.linspace(1,0,nf); td=np.linspace(0,1,nd+1)[1:]**1.12
    U_=np.repeat(u[:,None],nf+nd,1); R_=np.empty_like(U_); Z_=np.empty_like(U_); R_[:,:nf]=e[:,None]+(c+inn-e)[:,None]*tf; z,_=floorz(U_[:,:nf],R_[:,:nf]); ed=ss(.10,0,R_[:,:nf]-e[:,None]); Z_[:,:nf]=z-.045*ed; dd=td*D[:,None]; R_[:,nf:]=e[:,None]-.02-.075*dd; Z_[:,nf:]=Z_[:,nf-1:nf]-dd; w=np.concatenate([0*ed+.10*ed,ss(0,.42,dd)],1)
    P=LP(U_,R_,Z_); q=P.reshape(-1,3); b,k=bedded(q,5,1.); k=k.reshape(U_.shape); out=-_R(U_); d=(b.reshape(U_.shape)*1.05+.10)*w; P=P+out*d[...,None]; P[...,2]+=.05*b.reshape(U_.shape)*(1-w)*(U_*0+1)*.5; v=P.reshape(-1,3); f=gridf(len(u),nf+nd); f=facing(v,f,np.concatenate([np.tile(Z3,(len(u),nf,1)),out[:,nf:]],1).reshape(-1,3)); near=ss(52.,60.,U_.ravel()); fl=np.concatenate([np.ones((len(u),nf)),0*dd],1).ravel(); ff=lambda s,sd,o=4:fbm(q[:,0],q[:,1],q[:,2],scale=s,oct=o,seed=sd)
    L=np.stack([np.clip(.15+1.3*ff(1.9,521)-.25*fl,-1.2,1.3),np.clip(ss(.45,1.,k.ravel())*(.35+1.1*ff(.8,522)),0,1),np.clip(.9*b*w.ravel()+.35*fl*0,-1,1),np.clip(near*.9+.35*ff(1.4,523)+.12,0,1)],1); return thin(v-MO[:,3],f,L,.0062,wl=.012)
def _third(k): e=np.linspace(UA,UE+.6,4); return e[k-1],e[k]
def trodden(k):
    """earth and grit that boots have carried onto the steps: a thin ragged sheet in the middle of every tread. v,f,layers (tone wet a), around MO"""
    a,b=_third(k); u=np.arange(a,b,.030); x=np.linspace(-.46,.46,32); U_,X=np.meshgrid(u,x,indexing='ij'); c=centre(u)[:,None]+.10*fbm(u,0*u,0*u,scale=1.7,oct=2,seed=531)[:,None]; z,q=floorz(U_,c+X); F=lambda s,sd,o=4:fbm(q[...,0].ravel(),q[...,1].ravel(),0*q[...,0].ravel(),scale=s,oct=o,seed=sd).reshape(U_.shape)
    e=.012; up=(floorz(U_+e,c+X)[0]-floorz(U_-e,c+X)[0])/(2*e); g=.245+.20*F(.55,532)+.12*F(.12,533)-np.abs(X)-.55*np.clip(np.abs(up)-.35,0,1.2)-9*gap(U_)-.45*np.clip(F(1.3,534)-.18,0,1); lift=.003+.016*np.clip(g/.16,0,1)+.004*F(.05,535,3); P=LP(U_,c+X,z+lift-.012*(g<=0)); v=P.reshape(-1,3); f=facing(v,gridf(len(u),len(x)),np.tile(Z3,(len(v),1))); L=np.stack([np.clip(.22+.8*F(.4,536),0,1),np.clip(.42+.4*ss(52.,60.,U_)+.35*F(.9,537),0,.80),np.clip(.42+.5*F(.6,538),0,1)],-1).reshape(-1,3); v,f,L,_=cut(v-MO[:,3],f,L,g.ravel()); return thin(v,f,L,.0035,wl=.010)
def crumbs(k):
    """splinters of limestone in the corner between ledge and cliff: v,f,layers (a edge cav wet)"""
    a,b=_third(k); g=np.random.default_rng(540+k); n=int((b-a)*11); u=g.uniform(a,b,n); m=g.random(n)<.72; r=np.where(m,centre(u)+np.abs(g.normal(.42,.10,n)),centre(u)+g.uniform(-.42,.40,n)); ok=(gap(u)<.02)&(np.abs(tread(u+.05)-tread(u-.05))<.06); u,r=u[ok],r[ok]; z,_=floorz(u,r); n=len(u); return scatter(stone_pool(),LP(u,r,z+.006)-MO[:,3],g.uniform(.30,1.15,n)*np.where(g.random(n)<.08,1.9,1.),g,np.stack([g.uniform(.72,.98,n),0*u,g.uniform(.15,.6,n),np.clip(ss(52,60,u)+.1,0,1)],1),.8)
def planks(only=None):
    """boards over the three gaps, with cleats where it is steep; the iron bars below them. Wood, kit of irons (around MO), solid boxes (a,b,width: line of the walking surface)"""
    W_,I=Wood(31),Kit(); g=W_.g; path=[]
    for gi,(a,b) in enumerate(GAPS):
        if only is not None and gi!=only: continue
        u=np.array([a-.42,b+.42]); c=centre(np.linspace(a,b,9)).mean(); z=np.array([float(tread(u[0]-.05)),float(tread(u[1]+.02))])+.045; A_,B_=LP(u[0],c,z[0]),LP(u[1],c,z[1]); t=(B_-A_)/np.linalg.norm(B_-A_); s=np.cross(t,Z3); s/=np.linalg.norm(s); up=np.cross(s,t); sl=t[2]
        for i,o in enumerate((-.265,.0,.262)): e0,e1=g.uniform(-.12,.12,2); th=g.uniform(.040,.050); W_.beam(A_+s*o+t*e0+up*g.uniform(-.006,.004)-MO[:,3],B_+s*(o+g.normal(0,.012))+t*e1-MO[:,3],g.uniform(.225,.255),th,up,.005,1.2,.30,.30+.5*(a>50),.05,.18,-.018,.03)
        n=int((b-a)/.42)
        if sl>.25: [W_.beam(A_+(B_-A_)*q-s*.36+up*.045-MO[:,3],A_+(B_-A_)*q+s*.36+up*.045-MO[:,3],.055,.040,up,.004,1.,.4,.35) for q in np.linspace(.14,.86,n)]
        for q in(.20,.5,.80):                                                            # bars driven into the rock
            m=A_+(B_-A_)*q-up*.045; R=_R(a+(b-a)*q); p0=m-R*.52+[0,0,.02]; p1=m+R*1.9-[0,0,.30]; pipe(I,np.array([p0-MO[:,3],p0+R*.03-MO[:,3],m-MO[:,3],p1-MO[:,3]]),.0145,12,0,.1); pipe(I,np.array([p0-MO[:,3]+[0,0,-.01],p0-MO[:,3]+[0,0,.075]]),.0145,12,0,.1)
        path.append((A_,B_,s))
        for q in(.06,.94): [bolt(I,A_+(B_-A_)*q+s*o+up*.024-MO[:,3],up,.004,.006,0,.009) for o in(-.33,-.2,-.06,.06,.2,.33)]
    return W_,I,path
# ---- rings, pins, rope
def ring(big=True):
    """iron ring on its plate, or a pin with an eye. x right along the wall, y into the rock, z up; the zero point lies on the rock"""
    K=Kit(); t=np.linspace(0,2*np.pi,49)
    if not big: pipe(K,[(0,.22,.03),(0,.0,.0),(0,-.075,-.012)],.0115,14,0,.15,wob=.0012); c=np.array([0,-.103,-.016]); pipe(K,np.stack([0*t[:-6],np.cos(t[:-6]-.6)*.030,np.sin(t[:-6]-.6)*.030],1)+c,.0085,12,0,.5); K.cyl((0,.012,.0),(0,-.010,.0),.030,18,m=0); return right_out(K)
    K.box((0,-.001,.01),(.17,.022,.21),bev=.004,m=0,a=.05); [bolt(K,(x,-.012,z),(0,-1,0),.0095,.026,0,.0175,.1) for x in(-.058,.058) for z in(-.07,.09)]; pipe(K,[(-.036,.05,.03),(-.036,-.030,.03),(-.034,-.055,.028),(-.022,-.074,.026),(0,-.081,.026),(.022,-.074,.026),(.034,-.055,.028),(.036,-.030,.03),(.036,.05,.03)],.0115,14,0,.25)
    c=np.array([0,-.066,-.066]); q=np.radians(12.); pipe(K,np.stack([np.cos(t)*.092,-np.sin(t)*.092*math.sin(q)*-1.,np.sin(t)*.092*math.cos(q)],1)+c+[0,-.012,0],.0118,16,0,.45,(False,False),.0010); return right_out(K)
def hang(a,b,sag,n):
    t=np.linspace(0,1,n)[:,None]; p=np.asarray(a)*(1-t)+np.asarray(b)*t; p[:,2]-=(4*sag*t*(1-t))[:,0]; return p
def anchors():
    """(kind: 1 ring 0 pin, metre, place on the rock (3), direction out of the rock (3)) for all irons that hold the rope"""
    return getattr(DA,'PINS',np.zeros((0,8)))
def frame(p,n):
    """axes of an iron on the rock: x along the wall, y into the rock (level), z up"""
    y=-np.array([n[0],n[1],0.]); y/=np.linalg.norm(y); return np.c_[np.stack([np.cross(y,Z3),y,Z3],1),p]
def rope(k):
    """piece of the fixed rope: 1 from the start to the first ring, 2 to the second, 3 to the third and on to the end. Points around MO and the radius .0055"""
    A_=anchors(); i=np.flatnonzero(A_[:,0]>0); e=[0,*i[1:],len(A_)-1] if A_[0,0]>0 else [0,*i,len(A_)-1]; g=np.random.default_rng(70+k); a,b=(e[0],i[0]) if k==1 else (i[0],i[1]) if k==2 else (i[1],len(A_)-1); eye=lambda j:times(frame(A_[j,2:5],A_[j,5:8]),(0,-.103,-.016)) if A_[j,0]==0 else times(frame(A_[j,2:5],A_[j,5:8]),(0,-.082,-.158)); K=Kit(); P=[]
    for j in range(a,b):
        p,q=eye(j),eye(j+1); l=np.linalg.norm(q-p); m=max(int(l/.09),4); P.append(hang(p,q,min(.035*l,.24),m)[:-1])
    P.append(eye(b)[None]); P=np.concatenate(P)-MO[:,3]; k_=np.ones(5)/5; Q=np.pad(P,((2,2),(0,0)),mode='edge'); P=np.stack([np.convolve(Q[:,c],k_,'valid') for c in range(3)],1); pipe(K,P,.0056,12,0,0.)
    for j in((a,b) if k==1 else (b,) if k==2 else (i[2],b)):                               # knots: four tight turns and a loose end
        M=frame(A_[j,2:5],A_[j,5:8]); t=np.linspace(0,8*np.pi,90); c=eye(j)-MO[:,3]; R=M[:,:3]; h=np.stack([(t/(8*np.pi)-.5)*.050,np.cos(t)*.0175,np.sin(t)*.0175],1); tail=np.array([[.030,.016,-.01],[.034,.012,-.05],[.030,-.004,-.12],[.036,-.010,-.21],[.030,-.012,-.27]]); pipe(K,np.concatenate([h,tail])@R.T+c,.0056,10,0,0.)
    return right_out(K)
# ---- the hollow behind the water
ELC,ELR=np.array([56.6,123.2,262.35]),np.array([5.1,5.5,3.85]); E0,ED=np.array([52.42,125.95]),np.array([.90,-.436])
def clear(P,u,n,h):
    """distance to the clear outline of the hollow and the beginning of the gallery (outside positive). P points of the valley, u n h the same beside the gallery"""
    q=(P-ELC)/ELR; k0=np.linalg.norm(q,axis=-1)+1e-6; k1=np.linalg.norm(q/ELR,axis=-1)+1e-6; d=k0*(k0-1)/k1; t=np.maximum(TB.ROCK.dist(n,h),1.4-u); return smin(d,t,.55)
def bite(P,N,d):
    """how much deeper the broken rock lies than the clear outline, and its cracks"""
    b,k=bedded(P-N*d[:,None],9,1.); return np.clip(.17+.80*b,-.12,.62),k
def zf(x,y):
    """floor of the hollow: steps up from the ledge, then level, wet, a little hollow in the middle"""
    x,y=np.broadcast_arrays(np.asarray(x,float),np.asarray(y,float)); sh=x.shape; x,y=x.ravel(),y.ravel(); f=lambda s,sd,o=3:fbm(x,y,0*x,scale=s,oct=o,seed=sd); s=(x-E0[0])*ED[0]+(y-E0[1])*ED[1]+.10*f(.6,531); z0=float(tread(UE-.2)); n=3; r=(261.985-z0)/n; z=z0+r*(ss(.50,.56,s)+ss(1.06,1.12,s)+ss(1.62,1.68,s)); u,a,_=WAY.find(np.stack([x,y,0*x],1)); t=ss(2.2,4.5,u); z=z*(1-t)+(WAY.p(u)[:,2]-.004)*t; return (z+(.030*f(.9,532)+.016*f(.28,533)+.007*f(.07,534,4))*(1-.6*t)-.035*ss(1.8,2.6,s)*np.exp(-(a/.55)**2)*(1-t)).reshape(sh)
@nb.njit(cache=True)
def _first(Y,Z,v,f,y0,z0,st,ny,nz,far):
    """smallest x of the triangles at the places y,z"""
    cnt=np.zeros(ny*nz+1,np.int64); lo=np.empty((len(f),4),np.int64)
    for t in range(len(f)):
        a,b,c=v[f[t,0]],v[f[t,1]],v[f[t,2]]; lo[t,0]=max(int((min(a[1],b[1],c[1])-y0)/st),0); lo[t,1]=min(int((max(a[1],b[1],c[1])-y0)/st),ny-1); lo[t,2]=max(int((min(a[2],b[2],c[2])-z0)/st),0); lo[t,3]=min(int((max(a[2],b[2],c[2])-z0)/st),nz-1)
        for i in range(lo[t,0],lo[t,1]+1):
            for j in range(lo[t,2],lo[t,3]+1): cnt[i*nz+j+1]+=1
    s=np.cumsum(cnt); p=s.copy(); T=np.empty(s[-1],np.int64)
    for t in range(len(f)):
        for i in range(lo[t,0],lo[t,1]+1):
            for j in range(lo[t,2],lo[t,3]+1): T[p[i*nz+j]]=t; p[i*nz+j]+=1
    o=np.full(len(Y),far)
    for q in range(len(Y)):
        i=int((Y[q]-y0)/st); j=int((Z[q]-z0)/st)
        if i<0 or j<0 or i>=ny or j>=nz: continue
        for w in range(s[i*nz+j],s[i*nz+j+1]):
            a,b,c=v[f[T[w],0]],v[f[T[w],1]],v[f[T[w],2]]; d=(b[1]-a[1])*(c[2]-a[2])-(c[1]-a[1])*(b[2]-a[2])
            if abs(d)<1e-12: continue
            m=((Y[q]-a[1])*(c[2]-a[2])-(c[1]-a[1])*(Z[q]-a[2]))/d; n=((b[1]-a[1])*(Z[q]-a[2])-(Y[q]-a[1])*(b[2]-a[2]))/d
            if m>=-1e-6 and n>=-1e-6 and m+n<=1+2e-6: x=a[0]+m*(b[0]-a[0])+n*(c[0]-a[0]); o[q]=min(o[q],x)
    return o
def face(y,z):
    """x of the untouched cliff, seen from the west"""
    v,f=DA.CLIFF; y,z=np.broadcast_arrays(np.asarray(y,float),np.asarray(z,float)); return _first(y.ravel().copy(),z.ravel().copy(),v,f,113.,257.,.25,80,56,1e3).reshape(y.shape)
def field(P,N=None):
    """> 0 rock, < 0 air, for points of the valley, with the broken surface; the same for the hollow and for the hole in the cliff"""
    u,n,h=WAY.find(P); d=clear(P,u,n,h)
    if N is None: e=.02; N=np.stack([clear(P+np.eye(3)[i]*e,*WAY.find(P+np.eye(3)[i]*e))-clear(P-np.eye(3)[i]*e,*WAY.find(P-np.eye(3)[i]*e)) for i in range(3)],1); N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-9
    near=np.flatnonzero((d>-.3)&(d<.9)); r=np.full(len(P),.4); k=np.zeros(len(P)); r[near],k[near]=bite(P[near],N[near],d[near]); return d-r,k
def hollow(vox=.055,lip=.05):
    """walls and roof of the hollow up to the concrete at metre 6.1, clipped to what lies behind the cliff. v,f,layers (tone cr cav wet), around MA"""
    lo,n,_=lattice((50.4,115.6,260.1),(64.6,130.6,267.6),vox); x,y,z=(lo[i]+np.arange(n[i])*vox for i in range(3)); X,Y=np.meshgrid(x,y,indexing='ij'); u,a,_=WAY.find(np.c_[X.ravel(),Y.ravel(),0*X.ravel()]); zl=WAY.p(u)[:,2]; F=np.empty(n,np.float32)
    for k,q in enumerate(z): F[:,:,k]=clear(np.c_[X.ravel(),Y.ravel(),np.full(X.size,q)],u,a,q-zl).reshape(n[:2])
    g=np.stack(np.gradient(F,vox),-1).reshape(-1,3); near=np.flatnonzero((F.ravel()>-.32)&(F.ravel()<.95)); i=near//n[2]; P=np.c_[X.ravel()[i],Y.ravel()[i],z[near%n[2]]]; N=g[near]; N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-9; f0=F.ravel()[near]; r,_=bite(P,N,f0); W_=F.ravel()-.4; W_[near]=f0-r; del g; v,f=nets(-W_.reshape(n),lo,vox); f=grown(v,f,3000); v,f,_=tidy(v,f,np.zeros((len(v),1)))
    u,a,h=WAY.find(v); xf=face(v[:,1],v[:,2]); g=np.minimum(np.minimum(np.where(xf>900,1.,v[:,0]-xf+lip),6.45-u),v[:,2]-(zf(v[:,0],v[:,1])-.30)); v,f,L,_=cut(v,f,np.c_[u,a,h],g); f=grown(v,f,2500); v,f,L=tidy(v,f,L); no=normals(v,f); _,k=bedded(v+no*.0,9,1.); ff=lambda s,sd,o=4,zz=1.:fbm(v[:,0],v[:,1],v[:,2]*zz,scale=s,oct=o,seed=sd); b=ff(.35,541,3)
    lay=np.stack([np.clip(-.20+1.2*ff(1.7,542),-1.2,1.2),np.clip(ss(.45,1.,k)*(.45+ff(.7,543)),0,1),np.clip(.9*b,-1,1),np.clip(.80+.8*ff(1.2,544,4,.4)-.35*ss(3.,6.,L[:,0]),0,1)],1); return thin(v-MA[:,3],f,lay,.0052,wl=.012)
def floor_seen(x,y):
    """the floor of the hollow with the broken surface of its rock"""
    z=zf(x,y); q=np.stack([np.ravel(x),np.ravel(y),np.ravel(z)],1); b,_,_=blocks(q+[0,0,.13],.46,57,.30,(1.3,1.,.5),soft=.03); c,_,_=blocks(q,.15,58,.45,(1.2,1.,.6),soft=.012); u,_,_=WAY.find(q); return z+(np.clip(b,-.8,.8)*.024+np.clip(c,-.8,.8)*.009).reshape(np.shape(z))*(1-ss(2.2,4.0,u)).reshape(np.shape(z))
LEVEL=261.977
def hollow_things():
    """what lies on the floor of the hollow: (broken rock at the foot of the walls and splinters: v,f,layers a edge cav wet), (mud with puddles: v,f,layers tone wet a). The way to the iron door stays free"""
    from st_gallery_holes import inside
    g=np.random.default_rng(560); R_,S_=rocks(),rocks_small(); out=[]; W_=np.array([(51.9,126.6),(53.6,125.4),(55.5,124.3),(57.8,123.),(60.2,123.),(62.,123.8)]); x=np.arange(52.6,61.8,.07); y=np.arange(117.0,129.4,.07); X,Y=np.meshgrid(x,y,indexing='ij'); Z=floor_seen(X,Y); d=inside(np.stack([X,Y,Z+.22],-1).reshape(-1,3)).reshape(X.shape)
    way=np.full(X.shape,9.)
    for a,b in zip(W_[:-1],W_[1:]): e=b-a; t=np.clip(((X-a[0])*e[0]+(Y-a[1])*e[1])/(e@e),0,1); way=np.minimum(way,np.hypot(X-a[0]-t*e[0],Y-a[1]-t*e[1]))
    xf=face(Y,Z); ok=(X-xf>.10)&(xf<900)&(d<-.02)&(way>.80); near=ok&(d>-.55); i=np.flatnonzero(near.ravel()); w=np.exp(3.2*d.ravel()[i]); pick=g.choice(i,size=95,replace=False,p=w/w.sum())
    for k in pick: r=float(np.clip(g.lognormal(-2.25,.50),.05,.30)); put_rock(out,R_ if r>.17 else S_,g,(X.ravel()[k],Y.ravel()[k],Z.ravel()[k]),r,1.,.30,(g.uniform(.25,.75),0.,g.uniform(.25,.7),g.uniform(.35,.95)))
    i=np.flatnonzero(((X-xf>.05)&(xf<900)&(d<-.01)).ravel()); w=np.exp(2.6*d.ravel()[i])+.05; pick=g.choice(i,size=620,replace=False,p=w/w.sum()); out.append(scatter(stone_pool(),np.c_[X.ravel()[pick],Y.ravel()[pick],Z.ravel()[pick]+.004],g.uniform(.30,1.4,620),g,np.stack([g.uniform(.25,.85,620),0*pick,g.uniform(.2,.7,620),g.uniform(.4,1.,620)],1),.7)); v,f,L=join(out)
    st=.026; x=np.arange(55.2,61.9,st); y=np.arange(118.4,127.6,st); X,Y=np.meshgrid(x,y,indexing='ij'); z=floor_seen(X,Y); q=np.c_[X.ravel(),Y.ravel(),0*z.ravel()]; F=lambda s,sd,o=4:fbm(q[:,0],q[:,1],q[:,2],scale=s,oct=o,seed=sd).reshape(X.shape); u,_,_=WAY.find(np.c_[q[:,:2],z.ravel()]); u=u.reshape(X.shape); sd=(X-E0[0])*ED[0]+(Y-E0[1])*ED[1]; m=LEVEL+.0012+.004*F(.12,561)-z; m=np.minimum(m,np.minimum((3.0-u)*.1,(sd-2.2)*.1)); e=X-face(Y,z); m=np.minimum(m,np.where(e<-900,1.,(e-.14)*.1)); wa=z<LEVEL; P=np.stack([X,Y,np.where(wa,LEVEL,z+.004+.006*np.clip(m/.02,0,1))],-1).reshape(-1,3); l=np.stack([np.clip(.20+.7*F(.4,562),0,1),np.where(wa,1.,.79),np.clip(.10+.25*F(.5,564),0,1)],-1).reshape(-1,3); p,t,l,_=cut(P,facing(P,gridf(len(x),len(y)),np.tile(Z3,(len(P),1))),l,m.ravel()); p,t,l=thin(p-MA[:,3],t,l,.0022,wl=.02); return (v-MA[:,3],f,L),(p,t,l)
def hollow_floor(st=.034):
    """floor and steps; layers of the gallery rock (cr tone wet cav), around MA"""
    x=np.arange(51.2,64.0,st); y=np.arange(116.6,129.6,st); X,Y=np.meshgrid(x,y,indexing='ij'); z=floor_seen(X,Y); xf=face(Y,z); u,a,_=WAY.find(np.c_[X.ravel(),Y.ravel(),z.ravel()]); z=z-.016*ss(6.0,6.07,u).reshape(z.shape); g=np.minimum(np.where(xf>900,1.,X-xf+.05).ravel(),6.22-u); end=(X-E0[0])*ED[0]+(Y-E0[1])*ED[1]; g=np.maximum(g,np.minimum(np.minimum(end.ravel()+.35,1.),.62-np.abs((X-E0[0])*-ED[1]+(Y-E0[1])*ED[0]).ravel())); v=np.c_[X.ravel(),Y.ravel(),z.ravel()]; q=v; ff=lambda s,sd,o=4:fbm(q[:,0],q[:,1],0*q[:,0],scale=s,oct=o,seed=sd); _,k=bedded(v,9,1.); L=np.stack([np.clip(ss(.5,1.,k)*.7,0,1),np.clip(.42+.6*ff(1.4,551),0,1),np.clip(.95+.4*ff(.8,552),0,1),np.clip(.6*ff(1.,553)-.1,0,1)],1); v,f,L,_=cut(v,facing(v,gridf(len(x),len(y)),Z3),L,g); return thin(v-MA[:,3],f,L,.0034)
# ---- stones at the stream
def layout():
    """all flat stones on which one crosses the stream: x, y, height of the top, half length across the way, half length along it, direction of the way, water there (0: none), green slime 0..1, kind (0 on the bank, 1 in the water)"""
    g=np.random.default_rng(90); out=[]; S_=DA.STONES; q=np.concatenate([DA.STEPS_NEAR[:1,:2],S_[:,:2],DA.STEPS_FAR[:1,:2]])
    for i,(x,y,z,w,wa) in enumerate(DA.STEPS_NEAR[::-1]): out.append((x,y,max(z,wa+.10),g.uniform(.38,.50),g.uniform(.30,.36),w,wa,0.,0))
    for i,(x,y,wa,bed) in enumerate(S_): d=q[i+2]-q[i]; out.append((x,y,max(wa+.19+g.uniform(0,.05),bed+.22),g.uniform(.54,.70),g.uniform(.42,.49),math.degrees(math.atan2(*d)),wa,(.0,.75,.1,.0,.85,.15,.65,.1)[i%8],1))
    for i,(x,y,z,w,wa) in enumerate(DA.STEPS_FAR): out.append((x,y,max(z,wa+.10 if wa>0 else 0),g.uniform(.38,.50),g.uniform(.30,.38),w,wa,.35 if 0<i<5 else 0.,0))
    out=np.array(out); d=np.hypot(*np.diff(out[:,:2],axis=0).T); d=np.minimum(np.r_[9.,d],np.r_[d,9.]); m=out[:,8]==0; out[m,4]=np.minimum(out[m,4],np.maximum(.22,.92*d[m]))   # no step reaches under the one after the next
    out[:,2]+=DA.RISE; return out
# ---- footpath
def footsteps(rise=.215):
    """log steps where the footpath is steep: x,y,height of the tread, direction uphill. Between the far bank and the ledge"""
    p=DA.PATH; k=np.ones(7)/7; q=np.pad(p,((3,3),(0,0)),mode='edge'); q=np.stack([np.convolve(q[:,i],k,'valid') for i in range(3)],1); l=np.r_[0,np.cumsum(np.hypot(*np.diff(q[:,:2],axis=0).T))]; t=np.arange(0,l[-1],.05); q=np.stack([np.interp(t,l,q[:,i]) for i in range(3)],1); hm=np.maximum.accumulate(q[:,2]); z0=hm[0]; out=[]; last=-9.
    for i in range(len(t)):
        a,b=max(i-20,0),min(i+20,len(t)-1); sl=(hm[b]-hm[a])/(t[b]-t[a]+1e-9)
        if sl>.30 and hm[i]-z0>=rise and t[i]-last>.24: d=q[b,:2]-q[a,:2]; out.append((*q[i,:2],hm[i]+.05,math.degrees(math.atan2(*d)))); z0=hm[i]; last=t[i]
        elif sl<=.30: z0=max(z0,hm[i]-rise*.6)
    return np.array(out)
def logstep(i):
    """one step: a log held by two stakes, trodden earth behind it. x right, y uphill, z=0 is the tread. Wood, (v,f,layers of the floor)"""
    W_=Wood(80+i); g=W_.g; r=g.uniform(.062,.078); w=g.uniform(.46,.56); W_.log((-w,0,-r+.004),(w,.02,-r+g.uniform(-.004,.012)),r,r*.92,20,.02,0.,.45,.25); [W_.log((x,-r-.030,-.42),(x+g.normal(0,.01),-r-.030+g.normal(0,.01),.020+g.uniform(-.01,.035)),.027,.024,12,.01,0.,.4,.2,step=.11) for x in(-w*.70,w*.66)]
    x=np.linspace(-.62,.62,44); y=np.linspace(-.05,.66,28); X,Y=np.meshgrid(x,y,indexing='ij'); q=(X+i*7.,Y,0*X); f=lambda s,sd:fbm(q[0].ravel(),q[1].ravel(),q[2].ravel(),scale=s,oct=4,seed=sd).reshape(X.shape); e=np.maximum(ss(.36,.60,np.abs(X)+.05*f(.2,561)),ss(.34,.64,Y+.05*f(.2,562))); z=-.018+.02*f(.3,563)+.008*f(.06,564)-.016*np.exp(-(X/.2)**2)-.42*e**1.5; v=np.stack([X,Y,z],-1).reshape(-1,3); L=np.stack([np.clip(.45+.9*f(.35,565),0,1),np.clip(.25+.5*f(.4,566),0,.7),np.clip(.6+.5*f(.3,567),0,1)],-1).reshape(-1,3); return W_,(v,facing(v,gridf(44,28),Z3),L)
def path_marks(): """places of the stones with the red and white mark beside the footpath: x,y,z of the foot, yaw (the painted side looks down the way)"""; p=DA.PATH; l=np.r_[0,np.cumsum(np.hypot(*np.diff(p[:,:2],axis=0).T))]; at_=lambda s:np.array([np.interp(s,l,p[:,i]) for i in range(3)]); out=[]; \
    [out.append((*(at_(s)+np.r_[np.array([(at_(s+1)-at_(s-1))[1],-(at_(s+1)-at_(s-1))[0]])/np.linalg.norm((at_(s+1)-at_(s-1))[:2])*side*.95,0.])[:3],math.degrees(math.atan2(*(at_(s+1)-at_(s-1))[:2]))+side*24.)) for s,side in((3.5,1),(24.,-1),(47.,1),(66.,-1),(80.,1))]; return np.array(out)
