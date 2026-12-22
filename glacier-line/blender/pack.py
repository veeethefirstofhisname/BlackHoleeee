"""a real hiking backpack: sagging fabric, lid, buckled straps, zips, stretch pockets, bottle.
local frame: x across the back, y away from the wearer, z up; origin in the middle of the bag. parts carry material numbers m0+0 main cloth, +1 dark cloth, +2 webbing, +3 plastic buckles, +4 bottle, +5 zip teeth, +6 label"""
import numpy as np
from scipy.ndimage import gaussian_filter,map_coordinates,maximum_filter
sp=lambda x,e:np.sign(x)*np.abs(x)**e
def quads(nv,nu,close=True):
    i=np.arange((nv-1)*(nu if close else nu-1)); r,k=divmod(i,nu if close else nu-1); k1=(k+1)%nu if close else k+1; return np.stack([r*nu+k,r*nu+k1,(r+1)*nu+k1,(r+1)*nu+k],1)
def even(f,a,b,n):
    """parameter values that lie evenly along a curve"""
    q=np.linspace(a,b,40001); x,y=f(q); d=np.r_[0,np.cumsum(np.hypot(np.diff(x),np.diff(y)))]; return np.interp(np.linspace(0,d[-1],n),d,q)
def rough(g,shape,sy,sx):
    a=gaussian_filter(g.normal(0,1,shape),(sy,sx),mode=('nearest','wrap')); return a/a.std()
def shell(g,c,hw,out,inn,hz,p=3.6,pz=7.,nu=170,nv=110,wr=.0030,gather=None,tilt=0.):
    """closed cloth body. hw, out, inn: half width and depths as functions of the height (-1..1)"""
    u=even(lambda q:(.148*sp(np.cos(q),2/p),np.where(np.sin(q)>0,.10,.08)*sp(np.sin(q),2/p)),-np.pi,np.pi,nu+1)[:-1]; v=even(lambda q:(.12*np.abs(np.cos(q))**(2/pz),hz*sp(np.sin(q),2/pz)),-np.pi/2,np.pi/2,nv); U,W=np.meshgrid(u,v); t=sp(np.sin(W),2/pz); e=np.abs(np.cos(W))**(2/pz); X=hw(t)*sp(np.cos(U),2/p)*e; D=np.where(np.sin(U)>0,out(t),inn(t)); Y=D*sp(np.sin(U),2/p)*e; Z=hz*t; P=np.stack([X,Y,Z],-1)
    dx=np.roll(P,-1,1)-np.roll(P,1,1); dz=np.gradient(P,axis=0); N=np.cross(dx,dz); N/=np.linalg.norm(N,axis=-1,keepdims=True)+1e-9
    fr=np.clip(np.sin(U)*1.6,0,1)
    k=rough(g,U.shape,1.6,9.)*.62+rough(g,U.shape,3.4,3.4)*.55+rough(g,U.shape,.9,4.)*.22; d=wr*k*(.45+.55*fr)
    if gather is not None: d=d+gather(X,Z,t)*(rough(g,U.shape,16.,1.5)*.0034)
    P=P+N*(d*np.minimum(e*1.6,1))[...,None]; P[...,2]+=tilt*P[...,1]; return P+np.asarray(c)
class Front:
    """outermost cloth seen from behind the wearer, to lay straps and pockets on"""
    def __init__(s,n=260): s.g=np.full((n*2,n),-9.); s.n=n; s.w=.22; s.h=.44
    def add(s,P,Q):
        V=P.reshape(-1,3)[Q]; 
        for a in np.linspace(0,1,8):
            for b in np.linspace(0,1,8):
                q=(V[:,0]*(1-a)+V[:,1]*a)*(1-b)+(V[:,3]*(1-a)+V[:,2]*a)*b; j=((q[:,0]/s.w+1)/2*(s.n-1)).round().astype(int); i=((q[:,2]/s.h+1)/2*(2*s.n-1)).round().astype(int); ok=(i>=0)&(i<2*s.n)&(j>=0)&(j<s.n); np.maximum.at(s.g,(i[ok],j[ok]),q[ok,1])
    def __call__(s,x,z):
        if np.ndim(x)==0: return float(s(np.array([x]),np.array([z]))[0])
        g=s.g
        for _ in range(4): g=np.where(g<-8,maximum_filter(g,5),g)                       # close the gaps between the samples
        g=np.where(g<-8,.05,g); return map_coordinates(g,[(np.asarray(z)/s.h+1)/2*(2*s.n-1),(np.asarray(x)/s.w+1)/2*(s.n-1)],order=1,mode='nearest')
def band(P,N,w,th=.0022):
    """flat strap along the points P with outward direction N"""
    P,N=np.asarray(P,float),np.asarray(N,float); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True)+1e-12; N=N-T*(N*T).sum(1,keepdims=True); N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-12; S=np.cross(T,N); a=[(-1,-1),(1,-1),(1,1),(-1,1)]; V=np.stack([P+S*(w/2*x)+N*(th/2*y) for x,y in a],1); n=len(P); return V.reshape(-1,3),np.concatenate([quads(n,4),[[3,2,1,0],[4*n-4,4*n-3,4*n-2,4*n-1]]])
def smooth_path(P,n=48):
    from scipy.interpolate import CubicSpline; P=np.asarray(P,float); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; return CubicSpline(d,P)(np.linspace(0,d[-1],n))
def backpack(K,c,R,m0,seed=1,bottle=True):
    g=np.random.default_rng(seed); c=np.asarray(c,float); R=np.asarray(R,float); put=lambda V,Q,m:K.add(np.asarray(V).reshape(-1,3)@R.T+c,Q,m0+m); F=Front(); w3=lambda p:np.asarray(p,float)@R.T+c
    def cloth(P,m=0,split=None):
        nv,nu=P.shape[:2]; Q=quads(nv,nu); F.add(P,Q)
        if split is None: put(P,Q,m)
        else: z=P.reshape(-1,3)[Q][...,2].mean(1); put(P,Q[z>=split],m); put(P,Q[z<split],1)
    strap=lambda P,N,w,m=2,th=.0022:put(*band(P,N,w,th),m)
    press=lambda X:sum(np.exp(-((X-q)/.017)**2) for q in(-.068,.068))
    # main bag: fuller below, drawn together under the lid, held in by the two straps
    hw=lambda t:.148-.016*np.clip(t-.1,0,1)**2-.010*np.clip(-t-.55,0,1); out=lambda t:.092+.020*np.exp(-((t+.35)/.55)**2)-.012*np.clip(t,0,1); inn=lambda t:.080+0*t
    B=shell(g,(0,0,-.01),hw,out,inn,.245,wr=.0034,gather=lambda X,Z,t:np.clip((t-.05)/.75,0,1)**1.3*1.5); y=B[...,1]; B[...,1]-=np.where(y>.02,.0065*press(B[...,0])*np.clip((B[...,2]+.10)/.06,0,1),0); cloth(B,0,split=-.182)
    # lid
    L=shell(g,(0,.010,.252),lambda t:.153-.012*np.clip(t,0,1)**2,lambda t:.108-.010*np.clip(t,0,1)**2,lambda t:.080+0*t,.050,p=3.4,pz=3.2,nv=64,wr=.0036,tilt=-.17); cloth(L,0)
    e_=lambda s,z,k:np.stack([k*.153*sp(np.cos(s),2/3.4),.010+k*np.where(np.sin(s)>0,.108,.080)*sp(np.sin(s),2/3.4),np.full_like(s,z)],1)
    s=np.linspace(-np.pi,np.pi,120,endpoint=False); q=e_(s,.222,.985); q[:,2]-=.17*(q[:,1]-.010); K.tube(w3(q),.0024,8,m=m0+1,close=True)
    s=np.linspace(.42,np.pi-.42,60); q=e_(s,.247,1.003); q[:,2]-=.17*(q[:,1]-.010); n=np.stack([np.cos(s)*.4,np.sin(s),0*s],1); strap(q,n,.0085,1,.0030); strap(q+n*.0012,n,.0032,5,.0030)
    a=q[4]; K.cyl(w3(a+[0,.002,0]),w3(a+[0,.004,-.010]),.0016,8,m=m0+3); K.tube(w3(smooth_path([a+[0,.004,-.010],a+[.001,.006,-.022],a+[-.001,.005,-.036]],10)),.0013,6,m=m0+2)
    # front pocket with piping, zip and a small label
    px=np.linspace(-1,1,64); PX,PZ=np.meshgrid(px,px); H=.040*np.clip((1-np.abs(PX)**4.5)*(1-np.abs(PZ)**5),0,1)**.42*(1+.10*PZ*-1); xw=.106-.008*(PZ+1)/2; X=xw*PX; Z=-.112+.098*PZ; Y0=gaussian_filter(F(X,Z),2.2); k_=(rough(g,X.shape,2.,6.)*.6+rough(g,X.shape,4.,4.)*.5)*.0022; Y=Y0-.004+H+k_*np.clip(H/.02,0,1); P=np.stack([X,Y,Z],-1); Q=quads(64,64,False)[:,::-1]; put(P,Q,0); F.add(P,Q)
    b=np.linspace(-np.pi,np.pi,110,endpoint=False); bx,bz=.985*sp(np.cos(b),2/5.),.985*sp(np.sin(b),2/5.); x=(.106-.008*(bz+1)/2)*bx; z=-.112+.098*bz; K.tube(w3(np.stack([x,F(x*.985,z)*0+map_coordinates(Y0,[(bz+1)/2*63,(bx+1)/2*63],order=1)+.0045,z],1)),.0022,8,m=m0+1,close=True)
    x=np.linspace(-.080,.080,50); z=-.040-.006*(x/.08)**2; q=np.stack([x,F(x,z)+.0012,z],1); n=np.tile([0,1.,.35],(50,1)); strap(q,n,.0085,1,.003); strap(q+[0,.0012,0],n,.0032,5,.003); a=q[45]; K.cyl(w3(a+[0,.002,0]),w3(a+[0,.004,-.010]),.0016,8,m=m0+3); K.tube(w3(smooth_path([a+[0,.004,-.010],a+[-.001,.006,-.022],a+[.002,.005,-.038]],10)),.0013,6,m=m0+2)
    V,Q=[],[]; x=np.linspace(-.019,.019,8); z=np.linspace(-.007,.007,4); XX,ZZ=np.meshgrid(x,z); put(np.stack([XX,F(XX,ZZ-.115)+.0012,ZZ-.115],-1),quads(4,8,False)[:,::-1],6)
    # the two long straps from the lid down to the pocket, with buckles and loose ends
    for sx in(-1,1):
        z=np.linspace(.232,-.018,44); x=np.full(44,sx*.068); y=gaussian_filter(F(x,z),1.6)+.0030; q=np.stack([x,y,z],1); n=np.tile([0,1.,0],(44,1)); strap(q,n,.020)
        z=.098+.012*sx; y=float(F(sx*.068,z)); K.box(w3([sx*.068,y+.0085,z]),(.031,.009,.040),R,.0034,m0+3); K.box(w3([sx*.068,y+.0085,z-.030]),(.027,.007,.016),R,.0026,m0+3)
        q=smooth_path([[sx*.068,y+.010,z-.034],[sx*.070,y+.016,z-.060],[sx*.066,y+.010,z-.095],[sx*.071,y+.013,z-.128]],26); strap(q,np.tile([sx*.1,1.,.1],(26,1)),.019)
    # side compression straps
    def side(sx,z,a0,a1,off=.0028,n=26):
        a=np.linspace(a0,a1,n); t=(z+.01)/.245; dp=np.where(np.sin(a)>0,out(t),inn(t)); q=np.stack([sx*hw(t)*sp(np.cos(a),2/3.6),dp*sp(np.sin(a),2/3.6),z+.010*np.sin(a*1.3)],1); nn=np.stack([sx*np.cos(a),np.sin(a),0*a],1); return q+nn*off,nn
    for sx in(-1,1):
        for z in(.110,-.052):
            q,n=side(sx,z,-.75,1.15); strap(q,n,.018); i=17; f=np.cross([0,0,1.],n[i]); RR=R@np.stack([f,n[i],[0,0,1.]],1); K.box(w3(q[i]+n[i]*.005),(.030,.008,.028),RR,.003,m0+3)
        # stretch pocket and what is in it
        yy=np.linspace(-1,1,30); zz=np.linspace(-1,1,26); YY,ZZ=np.meshgrid(yy,zz); full=bottle and sx>0; h=(.066 if full else .016)*np.clip((1-np.abs(YY)**3)*(1-np.clip(-ZZ,0,1)**6),0,1)**.5; t=(-.150+.065*ZZ+.01)/.245; X=sx*(hw(t)-.004+h+rough(g,YY.shape,2.,3.)*.0011); P=np.stack([X,.012+.062*YY,-.150+.065*ZZ],-1); Q=quads(26,30,False); put(P,Q if sx>0 else Q[:,::-1],1); q=P[-1]; K.tube(w3(q),.0030,8,m=m0+2)
        if full:
            b=np.array([sx*(.148+.026),.012,0.]); prof=[(0,.0),(.002,.031),(.010,.0345),(.150,.0345),(.168,.031),(.182,.021),(.196,.019)]; K.lathe(w3(b+[0,0,-.205]),R@np.array([0,0,1.]),prof,36,m0+4); K.lathe(w3(b+[0,0,-.011]),R@np.array([0,0,1.]),[(0,.0215),(.004,.0230),(.022,.0230),(.026,.021),(.026,0)],30,m0+3); a=np.linspace(-.15,np.pi+.15,16); K.tube(w3(b+np.stack([.015*np.cos(a),0*a,.014+.020*np.sin(a)],1)),.0022,8,m=m0+3)
    # carrying loop, load lifters
    q=smooth_path([[-.030,-.074,.262],[-.027,-.078,.296],[0,-.079,.308],[.027,-.078,.296],[.030,-.074,.262]],26); strap(q,np.tile([0,1.,.2],(26,1)),.018,2,.004)
    # bottom loops for a mat
    for sx in(-1,1): z=np.linspace(-.205,-.245,12); q=np.stack([np.full(12,sx*.082),F(np.full(12,sx*.082),np.full(12,-.20))+.004-.35*np.clip(-.215-z,0,1),z],1); strap(q,np.tile([0,1.,-.4],(12,1)),.018)
