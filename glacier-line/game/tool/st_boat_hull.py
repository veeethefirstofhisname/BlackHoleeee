"""the wooden boats, plank by plank: clinker built, every plank a body of its own with round edges, copper rivets through every lap, ribs bent in steam, stem, keel, transom, wales, benches, knees, floor. Bow = +y, z = 0 under the keel, metres.
The outline is that of the boats of the film (py/house.py rowboat), because lake, solids and rules were made for it: L long, B wide, H high in the middle"""
from st_things_kit import *
from scipy.interpolate import PchipInterpolator
try: from st_boat_mat import I
except Exception:                                                                         # without Blender only the lines of the hull are asked for
    class I: pass
def ss(x,a,b): t=np.clip((np.asarray(x,float)-a)/(b-a),0,1); return t*t*(3-2*t)
class Hull:
    def __init__(s,L,B,H,N=9,t=.012):
        s.L,s.B,s.H,s.N,s.t=L,B,H,N,t; w=np.r_[1.25,1.05,np.ones(N-4),1.0,1.22]; w=w if len(w)==N else np.r_[1.25,np.ones(N-2),1.22]; s.cut=np.r_[0,np.cumsum(w)/w.sum()]
        q=np.array([(0,0),(.20,.010),(.42,.034),(.58,.074),(.70,.135),(.80,.225),(.875,.335),(.94,.50),(.985,.75),(1.,1.)]); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q*[1,.75],axis=0),axis=1))]; s.px,s.pz=PchipInterpolator(d/d[-1],q[:,0]),PchipInterpolator(d/d[-1],q[:,1])
    def u(s,y): return np.clip((s.L/2-np.asarray(y,float))/s.L,0,1)
    def hb(s,y): u=s.u(y); return np.maximum(s.B/2*np.where(u<.55,1-(1-np.minimum(u/.55,1))**2.1,1-.24*(np.maximum(u-.55,0)/.45)**1.8),.016)
    def sheer(s,y): u=s.u(y); return s.H+.24*(1-u)**2.6+.08*u**2.5
    def keel(s,y): u=s.u(y); return .022+.20*(np.maximum(.115-u,0)/.115)**1.6
    def sec(s,y,k=241):
        """the section at y: how far along it (metres), x, z"""
        g=np.linspace(0,1,k); h=float(s.hb(y)); x=.016+(h-.016)*s.px(g); z=float(s.keel(y))+(float(s.sheer(y))-float(s.keel(y)))*s.pz(g); return np.r_[0,np.cumsum(np.hypot(np.diff(x),np.diff(z)))],x,z
    def half(s,y,z,inside=0.):
        """half the breadth at y and height z, less `inside`"""
        y=np.atleast_1d(np.asarray(y,float)); z=np.broadcast_to(np.asarray(z,float),y.shape); o=np.array([(lambda q:np.interp(c,q[2],q[1],left=0.,right=q[1][-1]))(s.sec(b)) for b,c in zip(y,z)])-inside; return np.maximum(o,0) if len(o)>1 else max(float(o[0]),0.)
    def pt(s,y,arc,off):
        """points on the section (arc as a share of its length, 0 keel to 1 top), `off` metres outwards; and the direction outwards"""
        d,x,z=s.sec(y); a=np.asarray(arc)*d[-1]; e=.004; X=lambda q:np.stack([np.interp(q,d,x),np.interp(q,d,z)],-1); lo,hi=np.clip(a-e,0,d[-1]),np.clip(a+e,0,d[-1]); T=unit(X(hi)-X(lo)); N=np.stack([T[...,1],-T[...,0]],-1); P=X(a)+(a-np.clip(a,0,d[-1]))[...,None]*T+N*np.asarray(off)[...,None]; return P,N,T,d[-1]
    def lap(s,y,k,m,t):
        """inner face of plank k across its width: arc in metres from its lower edge lap to its upper one"""
        pass
def loops(H,k,ys,lap=.021):
    """the two faces of plank k with their round edges at every station: outer strip and inner strip, points (stations, m, 2) as x,z with directions"""
    r=.0028; O,In=[],[]
    for y in ys:
        tip=H.L/2-y; t=H.t*(.40+.60*float(ss(tip,0,.22))); st=max(t*float(ss(tip,.03,.45)),.0016); d=H.sec(y)[0][-1]; a0,a1=H.cut[k]*d,H.cut[k+1]*d; lp=lap*min(1,(a1-a0)/.075) if k else 0.; lo,hi=a0-lp,a1
        din=lambda a:np.zeros_like(a) if k==0 else st*(1-np.clip((a-a0)/max(a1-a0-lp,1e-3),0,1))
        rr=min(r,t*.42); A=np.r_[lo+rr*(1-np.sin(np.radians([90,60,30]))),np.linspace(lo+rr,hi-rr,5),hi-rr*(1-np.sin(np.radians([30,60,90])))]; e=np.r_[rr*(1-np.cos(np.radians([90,60,30]))),np.zeros(5),rr*(1-np.cos(np.radians([30,60,90])))]
        lean=np.r_[np.radians([-90,-60,-30]),np.zeros(5),np.radians([30,60,90])]
        for side,S in((1,O),(-1,In)):
            off=din(A)+(t-e if side>0 else e); P,N,T,_=H.pt(y,A/d,off); S.append((P,N*side*np.cos(lean)[:,None]+T*np.sin(lean)[:,None],A-lo))
    return O,In
def planks(K,H,mo,mi,wo=None,wi=None,seam=None,skip=()):
    """all planks of both sides"""
    ys=np.r_[np.linspace(-H.L/2-.018,H.L/2-.60,36),H.L/2-.60*(1-np.linspace(0,1,19)[1:])**1.35]
    for k in range(H.N):
        O,In=loops(H,k,ys); ce=np.r_[.95,1.,.80,.5,.5,.5,.40,.18,.10,.10,.10]; ci=np.r_[.08,.08,.10,.18,.45,.5,.5,.55,.8,.95,.9]
        ce=ce if k<H.N-1 else np.r_[ce[:6],.5,.4,.4,.5,.5]
        for sd in(1,-1):
            a=K.g.random(); u0,v0=K.g.random(2)*4
            for S,m,c,w,fl in((O,mo,ce,wo,sd<0),(In,mi,ci,wi,sd>0)):
                X=np.array([np.stack([sd*p[:,0],np.full(len(p),y),p[:,1]],1) for (p,_,_),y in zip(S,ys)]); N=np.array([np.stack([sd*n[:,0],0*n[:,0],n[:,1]],1) for _,n,_ in S]); dy=np.gradient(X,ys,axis=0); N=unit(N-dy*((N*dy).sum(-1,keepdims=True)/(dy*dy).sum(-1,keepdims=True))); U=np.stack([np.broadcast_to(ys[:,None],X.shape[:2])+u0,np.array([q for _,_,q in S])+v0],-1)
                K.grid(X,U,m,a,np.tile(c,(len(ys),1)),0. if w is None else w(X.reshape(-1,3)),flip=fl,n=N.reshape(-1,3))
            for i,s_ in((0,-1),(-1,1)):                                                     # end grain at the transom and at the stem
                p,q=O[i][0],In[i][0]; m=len(p); v=np.concatenate([p,q]); V=np.stack([sd*v[:,0],np.full(2*m,ys[i]),v[:,1]],1); j=np.arange(m-1); f=np.stack([j,j+1,m+j+1,m+j],1); f=f if (s_*sd)<0 else f[:,::-1]; K.add(V,f,(0,s_,0),np.c_[v*[.3,1]],mo,a,.8 if i==0 else .2,.3)
def rivet_head(m): k=MK(1); k.lathe((0,0,0),(0,0,1),[(-.0010,.0056),(.0007,.0050),(.0016,.0030),(.0019,0)],8,m,c=[.35,.9,1.,1.]); return k
def rove(m): k=MK(1); k.lathe((0,0,0),(0,0,1),[(-.0008,.0068),(.0009,.0060),(.0024,.0029),(.0044,.0025),(.0046,0)],8,m,c=[.2,.7,.4,.9,1.]); return k
def rib_line(H,y,off,top=.985,n=27,hog=.0):
    """from one gunwale down over the keel to the other, off metres outwards of the inner edges of the planks (minus: inside)"""
    g=np.linspace(.0,top,n)[1:]; P,N,_,_=H.pt(y,g,np.full(len(g),off)); P=np.c_[P,g]; k0=float(H.keel(y))-off+hog; lift=hog*(1-ss(P[:,0],.045,.12)); R=np.stack([P[:,0],np.full(len(P),y),P[:,1]+lift],1); Nn=np.stack([N[:,0],0*N[:,0],N[:,1]],1); L=R[::-1]*[-1,1,1]; Ln=Nn[::-1]*[-1,1,1]; mid=np.array([[0,y,k0]]); return np.concatenate([L,mid,R]),np.concatenate([Ln,[[0,0,-1.]],Nn])
def ribs(K,H,ys,m,copper,out,w=.024,h=.012,floor=None):
    """bent ribs, and the rivets through every lap at each of them and twice between them"""
    hd,rv=rivet_head(out),rove(copper); hp,hn,rp,rn=[],[],[],[]
    for y in ys:
        P,N=rib_line(H,y,-h/2-.0005,hog=.016); K.sweep(rect(w,h,.0032),P,N,m,cap=.0015,w=lambda v:.0*v[:,2])
    allys=np.sort(np.r_[ys,(ys[1:]*2+ys[:-1])/3,(ys[1:]+2*ys[:-1])/3,[ys[-1]+.09,ys[-1]+.18]] if H.L>4.5 else np.r_[ys,(ys[1:]+ys[:-1])/2,[ys[-1]+.135]])
    for y in allys:
        if y>H.L/2-.06: continue
        at=np.min(np.abs(ys-y))<1e-6; d=H.sec(y)[0][-1]; tip=H.L/2-y; t=H.t*(.40+.60*float(ss(tip,0,.22))); st=max(t*float(ss(tip,.03,.45)),.0016)
        for k in range(1,H.N):
            w_=(H.cut[k+1]-H.cut[k])*d; lp=.021*min(1,w_/.075); a=(H.cut[k]*d-lp*.5)/d; jit=K.g.normal(0,.0025)
            P,N,_,_=H.pt(y,np.array([a]),np.array([t+st+.0002])); Q,M,_,_=H.pt(y,np.array([a]),np.array([-h-.0005 if at else .0]))
            for sd in(1,-1): hp.append((sd*P[0,0],y+jit,P[0,1])); hn.append((sd*N[0,0],0,N[0,1])); rp.append((sd*Q[0,0],y+jit,Q[0,1])); rn.append((-sd*M[0,0],0,-M[0,1]))
        if at:                                                                                  # through the keel and the sheer strake
            for sd in(1,-1): Q,M,_,_=H.pt(y,np.array([.965]),np.array([-h-.0005])); rp.append((sd*Q[0,0],y,Q[0,1])); rn.append((-sd*M[0,0],0,-M[0,1]))
    K.many(hp,hn,hd); K.many(rp,rn,rv)
def slab(K,ys,xl,xr,ztop,th,m,r=.004,a=None,w=0.,cut=.004,wear=True,ce=.95):
    """a board along y whose two sides may follow the hull; ztop: number or one for every station"""
    ys=np.asarray(ys,float); xl,xr=np.broadcast_to(xl,ys.shape).astype(float),np.broadcast_to(xr,ys.shape).astype(float); zt=np.broadcast_to(ztop,ys.shape).astype(float); ok=xr-xl>max(3*r,.012)
    if ok.sum()<2: return
    i0,i1=np.where(ok)[0][[0,-1]]; ys,xl,xr,zt=ys[i0:i1+1],xl[i0:i1+1],xr[i0:i1+1],zt[i0:i1+1]; an=np.radians([0,30,60,90]); S,Cc=np.sin(an),np.cos(an); a=K.g.random() if a is None else a; u0,v0=K.g.random(2)*4; R=[]; N=[]
    k=5
    for y,l,h,z in zip(ys,xl,xr,zt):
        top=[(q,z) for q in np.linspace(h-r,l+r,k)]; P=[(h-r+r*c,z-r+r*s) for s,c in zip(S,Cc)]+top[1:-1]+[(l+r-r*s,z-r+r*c) for s,c in zip(S,Cc)]+[(l+r-r*c,z-th+r-r*s) for s,c in zip(S,Cc)]+[(h-r+r*s,z-th+r-r*c) for s,c in zip(S,Cc)]; R.append(P)
    nn=[(c,s) for s,c in zip(S,Cc)]+[(0,1)]*(k-2)+[(-s,c) for s,c in zip(S,Cc)]+[(-c,-s) for s,c in zip(S,Cc)]+[(s,-c) for s,c in zip(S,Cc)]; cc=np.r_[.7,1,1,.72,np.full(k-2,.5),.72,1,1,.7,.3,.3,.3,.3,.3,.3,.3,.3]; cc=np.where(cc>.6,.5+(cc-.5)*ce,cc)
    R=np.array(R+[]); j=len(nn); R=np.concatenate([R,R[:,:1]],1); nn=np.array(nn+[nn[0]]); cc=np.r_[cc,cc[0]]; X=np.stack([R[:,:,0],np.broadcast_to(ys[:,None],R.shape[:2]),R[:,:,1]],-1); per=np.r_[0,np.cumsum(np.linalg.norm(np.diff(R[len(R)//2],axis=0),axis=1))]; uv=np.stack([np.broadcast_to(ys[:,None],R.shape[:2])+u0,np.broadcast_to(per,R.shape[:2])+v0],-1); NN=np.broadcast_to(np.stack([nn[:,0],0*nn[:,0],nn[:,1]],1),X.shape)
    dy=np.gradient(X,ys,axis=0); NN=unit(NN-dy*((NN*dy).sum(-1,keepdims=True)/(dy*dy).sum(-1,keepdims=True)))
    K.grid(X,uv,m,a,np.tile(cc,(len(ys),1)),w(X.reshape(-1,3)) if callable(w) else w,n=NN.reshape(-1,3))
    for e,s_ in((0,-1),(-1,1)):
        P=R[e][:-1]; c=P.mean(0); Q=c+(P-c)*(1-.0*cut); V=np.stack([np.r_[Q[:,0],c[0]],np.full(j+1,ys[e]),np.r_[Q[:,1],c[1]]],1); i=np.arange(j); f=np.stack([i,(i+1)%j,np.full(j,j),np.full(j,j)],1); f=f if s_>0 else f[:,[1,0,2,3]]; g=np.cross(V[f[0,1]]-V[f[0,0]],V[j]-V[f[0,0]]); f=f if g[1]*s_>0 else f[:,[1,0,2,3]]; K.add(V,f,(0,s_,0),V[:,[0,2]]*[.25,1]+[u0,v0],m,a,.62,0.)
def wales(K,H,m,iron,seat=()):
    """the strakes on both sides of the upper edge, and a half round iron where the jetty rubs"""
    ys=np.r_[np.linspace(-H.L/2-.022,H.L/2-.5,34),H.L/2-.5*(1-np.linspace(0,1,17)[1:])**1.3-.004]; x=H.hb(ys); z=H.sheer(ys)+.018; rub=lambda v:.55*np.exp(-((v[:,1]+.4)/.9)**2)*ss(v[:,2]-H.sheer(v[:,1]),.004,.02)
    for sd in(1,-1):
        o=H.t*(.40+.60*ss(H.L/2-ys,0,.22)); wd=.022*(.55+.45*ss(H.L/2-ys,0,.3)); inn=.021*ss(H.L/2-ys,.055,.075); a,b=x+o,x+o+wd
        for l,h,t in((a,b,.042),(x-.013-inn,x-.013,.034)):
            q=inn>.012 if h is not a and l is not a else np.ones(len(ys),bool); slab(K,ys[q],np.where(sd>0,l,-h)[q],np.where(sd>0,h,-l)[q],z[q],t,m,.005,w=rub)
        # spacers between plank and inner strake sit where the ribs are; the iron
        P=np.stack([sd*(x+o+wd+.0005),ys,z-.022],1); T=unit(np.gradient(P,axis=0)); K.sweep(fil([(-.0004,-.009),(.0055,-.0055),(.0070,0),(.0055,.0055),(-.0004,.009)],.002,2),P[:-1],np.array([(0,0,1.)]*(len(P)-1)),iron,cap=.001) if sd>0 else K.sweep(fil([(.0004,.009),(-.0055,.0055),(-.0070,0),(-.0055,-.0055),(.0004,-.009)],.002,2),P[:-1],np.array([(0,0,1.)]*(len(P)-1)),iron,cap=.001)
        sy=np.arange(-H.L/2+.10,H.L/2-.12,.27); sx=np.interp(sy,ys,P[:,0]); sz=np.interp(sy,ys,P[:,2]); K.many(np.stack([sx+sd*.0068,sy,sz],1),np.array([(sd,0,0)]*len(sy)),screw(.0036,iron))
def stem(K,H,m,iron,top=.075):
    """stem, its iron band with the ring, keel and hog"""
    Y=H.L/2; f=lambda a:(np.array([(Y-.62+.62*math.sin(q)+.034*math.sin(q)**2,.0+.30*(1-math.cos(q))) for q in np.linspace(0,math.pi/2,14)])); F=f(0); zt=float(H.sheer(Y))+top; outer=np.concatenate([F,[(Y+.036,.45),(Y+.040,zt-.02),(Y+.030,zt)]]); inner=np.array([(Y-.052,zt),(Y-.052,.42),(Y-.085,.29),(Y-.17,.155),(Y-.32,.075),(Y-.62,.036)]); poly=np.concatenate([outer,inner])
    K.plate(poly,.034,(-.017,0,0),(0,1,0),(0,0,1),r=.004,cr=np.r_[np.zeros(len(F)),.02,.008,.012,.006,.03,.03,.03,.03,0],m=m,g=0,seg=3)
    B=np.concatenate([F[2:],[(Y+.036,.45),(Y+.040,zt-.02)]]); B=line(np.stack([0*B[:,0],B[:,0]+.0,B[:,1]],1),40); T=unit(np.gradient(B,axis=0)); N=np.stack([0*T[:,0],T[:,2],-T[:,1]],1); K.sweep(fil([(-.0115,-.001),(.0115,-.001),(.0095,.0032),(0,.0046),(-.0095,.0032)],.001,2),B+N*.0005,N,iron,cap=.0015); bz=B[3::5]+N[3::5]*.0044; K.many(bz,N[3::5],screw(.0042,iron))
    e=np.array([0,Y+.040,.56]); K.lathe(e,(0,1,0),[(0,.0),(0,.016),(.004,.016),(.006,.008),(.018,.0075),(.018,0)],20,iron,.001); K.tube([(0,Y+.052+.013*math.cos(t),.56+.013*math.sin(t)) for t in np.linspace(0,2*np.pi,19)[:-1]],.0042,10,iron,close=True); K.tube([(.036*math.sin(t),Y+.066+.0045*math.cos(t),.527+.036*math.cos(t)) for t in np.linspace(0,2*np.pi,33)[:-1]],.0052,12,iron,close=True)
    ya,yb=-H.L/2-.016,Y-.60; slab(K,np.linspace(ya,yb,24),-.0185,.0185,.026,.026,m,.004); ys=np.linspace(-H.L/2+.022,Y-.34,30); slab(K,ys,-.044,.044,H.keel(ys)+.0165,.0165,m,.003)
def transom(K,H,mo,mi,oak,y0,edge=None,wo=None):
    """one thick board; edge: height of its middle, where a motor hangs"""
    y=-H.L/2; d,x,z=H.sec(y); i=np.linspace(0,len(x)-1,40).astype(int); zt=float(H.sheer(y))+.012; e=zt+.004 if edge is None else edge; R=np.stack([x[i]-.0010,z[i]],1); R[-1,1]=zt; mid=[(q,zt+(e-zt)*float(1-ss(abs(q),.17,.40))) for q in np.linspace(R[-1,0],-R[-1,0],25)[1:-1]]; poly=np.concatenate([R[1:],mid,R[1:][::-1]*[-1,1]]); th=.036
    from st_things_kit import fill
    q,n,c=fil(poly,0,2); 
    K.plate(poly,th,(0,y0+th,0),(1,0,0),(0,0,1),r=.004,m=mo,g=0,seg=2,back=False,a=.5)
    # the inner face with its own varnish
    t=fill(q-n*.004,h=9.); pts=q-n*.004; pts,t=t if isinstance(t,tuple) else (pts,t); K.add(np.stack([pts[:,0],np.full(len(pts),y0+th+.0004),pts[:,1]],1),t[:,::-1],(0,1,0),pts+[.7,.3],mi,.4,.5,0.)
def knee(K,H,y,ztop,sd,m,arm=.17,up=None,th=.028):
    """a grown knee between bench and side"""
    zt=float(H.sheer(y))-.02 if up is None else up; zz=np.linspace(ztop+.002,zt,7); x=np.array([H.half(y,q) for q in zz])-.0145; inn=x[0]-arm; P=[(x[0]-.0,zz[0])]+[(a,b) for a,b in zip(x[1:],zz[1:])]+[(x[-1]-.026,zt),(x[-1]-.040,zz[0]+(zt-zz[0])*.55),(x[0]-.060,zz[0]+.052),(x[0]-.105,zz[0]+.030),(inn,zz[0]+.020),(inn,zz[0])]; P=np.array(P); P=P if area(P)>0 else P[::-1]
    if sd>0: K.plate(P,th,(0,y+th/2,0),(1,0,0),(0,0,1),r=.0045,cr=.012,m=m,g=1,seg=3)
    else: Q=(P*[-1,1])[::-1]; K.plate(Q,th,(0,y+th/2,0),(1,0,0),(0,0,1),r=.0045,cr=.012,m=m,g=1,seg=3)
def bench(K,H,y,z,depth,m,oak,copper,post=True,knees=True,th=.030,x0=None,worn=((0,),)):
    """a thwart: board, stringer below, knees, a turned post"""
    h=H.half(y,z-th*.5)-.0145; h=min(h,H.half(y-depth/2,z-th*.5)-.0145,H.half(y+depth/2,z-th*.5)-.0145); w=lambda v:.95*np.max([np.exp(-((v[:,0]-q[0])/.20)**2-((v[:,1]-y)/(depth*.55))**4) for q in worn],axis=0)*ss(v[:,2],z-.006,z-.001)
    K.box((0,y,z-th/2),(2*h,depth,th),r=.007,m=m,g=0,seg=2,w=w,ins=.02)
    if knees: [knee(K,H,y+dy,z,sd,oak) for sd in(1,-1) for dy in((-.055,.055) if depth>.24 else (0,))]
    if post: K.lathe((0,y,float(H.keel(y))+.034),(0,0,1),[(0,0),(0,.030),(.02,.031),(.03,.022),(.10,.027),(z-th-float(H.keel(y))-.075,.021),(z-th-float(H.keel(y))-.060,.029),(z-th-float(H.keel(y))-.034,.029),(z-th-float(H.keel(y))-.034,0)],28,oak,.003)
    for sd in(1,-1): K.many([(sd*(h-.03),y-depth*.3,z+.0001),(sd*(h-.03),y+depth*.3,z+.0001)],(0,0,1),rivet_head(copper))
def riser(K,H,ya,yb,z,m,copper):
    ys=np.linspace(ya,yb,26); x=np.array([H.half(q,z-.02) for q in ys])-.0145
    for sd in(1,-1): l,h=x-.017,x; slab(K,ys,np.where(sd>0,l,-h),np.where(sd>0,h,-l),z,.042,m,.004)
def grating(K,H,ya,yb,z,m,oak,x0=.50,w_=.086,gap=.013,th=.015,feet=(),every=.46,copper=None):
    """the boards one stands on, lying on cross bearers; feet: where shoes have worn them"""
    n=int((2*x0+gap)/(w_+gap)); t=n*(w_+gap)-gap; ys=np.linspace(ya,yb,40); lim=H.half(ys,z-th,.026); wf=lambda v:np.minimum(np.sum([np.exp(-((v[:,0]-fx)**2/.10**2+(v[:,1]-fy)**2/.20**2)) for fx,fy in feet],axis=0)+.18,1)*ss(v[:,2],z-.006,z-.001) if len(feet) else .2; by=np.arange(ya+.14,yb-.05,every); nails=[]
    for i in range(n):
        l=-t/2+i*(w_+gap); r=l+w_; e=K.g.uniform(-.006,.006,2); y2=ys.copy(); y2[0]+=e[0]; y2[-1]+=e[1]; dz=K.g.normal(0,.0009); xl,xr=np.maximum(l,-lim),np.minimum(r,lim); slab(K,y2,xl,xr,z+dz,th,m,.0035,w=wf); nails+=[(max(l,-H.half(q,z-th,.026))+.02 if s<0 else min(r,H.half(q,z-th,.026))-.02,q,z+dz) for q in by for s in(-1,1) if min(r,H.half(q,z-th,.026))-max(l,-H.half(q,z-th,.026))>.06]
    for q in by: h=min(x0,H.half(q,z-th-.03,.024)); K.box((0,q,z-th-.0155),(2*h,.042,.030),r=.003,m=m,g=0)
    K.many(nails,(0,0,1),rivet_head(copper if copper is not None else oak))
def rowlock(m,rope=None):
    """a horned rowlock; zero: the middle of the loom that lies in it, pin downwards"""
    k=MK(3); t=np.radians(np.linspace(-62,242,33)); P=np.stack([.0300*np.cos(-t+math.pi*0),0*t,.0300*np.sin(-t)],1); P=np.stack([.0305*np.cos(np.radians(np.linspace(-218,38,33))),np.zeros(33),.0305*np.sin(np.radians(np.linspace(-218,38,33)))],1); P[0]+=[-.006,0,.012]; P[-1]+=[.006,0,.012]; r=.0062+.0018*np.sin(np.linspace(0,np.pi,33)); r[[0,-1]]=.0072; k.tube(P,r,12,m,c=.62); k.lathe((0,0,-.034),(0,0,-1),[(-.006,0),(-.004,.012),(.006,.0125),(.014,.0085),(.020,.0066),(.090,.0062),(.093,.004),(.093,0)],20,m,.0015); return k
def socket(K,p,oak,m,sd,block=0.):
    """oak pad on the wale with a bronze plate and its tube"""
    p=np.asarray(p,float); h=.022+block; K.box(p-[sd*.012,0,h/2],(.062,.170,h),r=.006,m=oak,g=1,seg=2); K.plate([(-.021,-.050),(.021,-.050),(.021,.050),(-.021,.050)],.004,p-[sd*.004,0,0],(1,0,0),(0,1,0),holes=[ring(18,.0085)],cr=.014,m=m); K.lathe(p-[sd*.004,0,.058],(0,0,1),[(0,.0075),(0,.012),(.060,.012),(.0635,.0095),(.0635,.0075)],20,m,.001); K.many([p+[-sd*.004+a*.0,b*.037,.0041] for a in(1,) for b in(-1,1)],(0,0,1),screw(.0042,m))
def cleat(K,p,yaw,m,size=1.):
    R=rot((0,0,1),yaw); p=np.asarray(p,float); s=size; K.push(R*s,p); K.tube(line([(0,-.072,.034),(0,-.045,.0315),(0,0,.030),(0,.045,.0315),(0,.072,.034)],25),.0085-.0035*np.abs(np.linspace(-1,1,25))**2.5,14,m,c=.65); [K.lathe((0,q*.022,0),(0,0,1),[(0,0),(0,.015),(.004,.0145),(.012,.0085),(.030,.0085),(.030,0)],18,m,.0012) for q in(-1,1)]; K.box((0,0,.003),(.026,.090,.006),r=.0025,m=m); K.many([(0,q*.037,.0062) for q in(-1,1)],(0,0,1),screw(.0042,m)); K.pop()
def fairlead(K,p,yaw,m):
    K.push(rot((0,0,1),yaw),p); K.box((0,0,.004),(.030,.110,.008),r=.003,m=m); P=lambda s:[(0,s*.046,.006),(0,s*.045,.020),(0,s*.034,.034),(0,s*.014,.040),(0,s*.006,.038)]; [K.tube(line(P(s),16),np.linspace(.010,.0065,16),12,m,c=.62) for s in(-1,1)]; K.many([(0,q*.048,.0082) for q in(-1,1)],(0,0,1),screw(.004,m)); K.pop()
def lettering(K,txt,cap,F,m,font='/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf',sx=1.,seed=3,space=1.05,off=.0011):
    """painted letters: F(x,y) gives the place on the boat and the direction outwards. A hand has drawn them: none is exactly like the other"""
    from skin import text2d
    g=np.random.default_rng(seed); x=0.
    for ch in txt:
        if ch==' ': x+=cap*.42; continue
        v,f,w=text2d(ch,cap,font,sx,1.,5); v=np.asarray(v,float); w=np.ptp(v[:,0]); c=v.mean(0); v=(v-c)@rot((0,0,1),g.normal(0,.9))[:2,:2].T*(1+g.normal(0,.018,2))+c; v[:,1]+=g.normal(0,cap*.012); v[:,0]+=.04*0; p=np.c_[x+v[:,0]-v[:,0].min(),v[:,1]]; P,N=F(p); K.add(P+N*off,f,N,p,m,.5,.5); x+=w+cap*.14*space
    return x
def orient(K):
    """every face looks where its corners say"""
    d=np.concatenate([l[0] for l in K.L]); o=0; bad=0
    for i,(v,q,n,uv,m,a,c,w,tc) in enumerate(K.L):
        q=q.copy(); l=q-o; o+=len(v); g=np.cross(v[l[:,1]]-v[l[:,0]],v[l[:,2]]-v[l[:,0]])+np.cross(v[l[:,2]]-v[l[:,0]],v[l[:,3]]-v[l[:,0]]); f=(g*n[l].mean(1)).sum(1)<-1e-14
        if not f.any(): continue
        bad+=int(f.sum()); uv=np.array(uv); tr=f&(q[:,2]==q[:,3]); qu=f&~tr; ix=np.array([3,2,1,0]); jx=np.array([1,0,2,2])
        for A in((q,uv) if tc is None else (q,uv,tc)): A[qu]=A[qu][:,ix]; A[tr]=A[tr][:,jx]
        K.L[i]=(v,q,n,uv,m,a,c,w,tc)
    return bad
def side(H,k,sd,y0,z0=.5,fwd=1):
    """a place to write on plank k: F(x,y) for lettering. y0: where the text begins; it runs so that one can read it from outside; z0: which part of the plank's width is the foot of the letters"""
    def one(y,b):
        d=H.sec(y)[0][-1]; a0,a1=H.cut[k]*d,H.cut[k+1]*d; lp=.021*min(1,(a1-a0)/.075); a=a0+(a1-a0)*z0+b; tip=H.L/2-y; t=H.t*(.40+.60*float(ss(tip,0,.22))); st=max(t*float(ss(tip,.03,.45)),.0016); o=st*(1-np.clip((a-a0)/(a1-a0-lp),0,1))+t; P,_,_,_=H.pt(y,np.array([a/d]),np.array([o])); return np.array([sd*P[0,0],y,P[0,1]])
    def F(p):
        y=y0+sd*p[:,0]; P=np.array([one(a,b) for a,b in zip(y,p[:,1])]); e=.004; T=np.array([one(a+e,b)-one(a-e,b) for a,b in zip(y,p[:,1])]); U=np.array([one(a,b+e)-one(a,b-e) for a,b in zip(y,p[:,1])]); N=unit(np.cross(T,U)); return P,N*np.sign(N[:,:1]*sd)
    return F
def quarter(K,H,sd,m,y=None,arm=.24,z=None,copper=0):
    """a flat knee in the corner of transom and side"""
    y=-H.L/2+.018 if y is None else y; ys=np.linspace(y,y+arm*1.25,7); z=float(H.sheer(y))+.018 if z is None else z; x=H.half(ys,z-.03)-.0135; P=[(x[0]-arm,y)]+[(a,b) for a,b in zip(x,ys)]+[(x[-1]-.022,ys[-1]),(x[3]-.055,ys[3]),(x[1]-.085,ys[1]+.012),(x[0]-arm,y+.026)]; P=np.array(P)*[sd,1]; P=P if area(P)>0 else P[::-1]
    K.plate(P,.026,(0,0,z-.026),(1,0,0),(0,1,0),r=.004,cr=.012,m=m,g=1 if sd>0 else 0); K.many([(sd*(x[2]-.03),ys[2],z+.0002),(sd*(x[0]-.09),y+.03,z+.0002),(sd*(x[0]-arm+.04),y+.013,z+.0002)],(0,0,1),rivet_head(copper))
def putty(K,H,m):
    for sd in(1,-1):
        d,x,z=H.sec(-H.L/2); i=np.linspace(2,len(x)-3,40).astype(int); P,N,_,_=H.pt(-H.L/2,d[i]/d[-1],np.full(40,.0005)); K.tube(np.stack([sd*P[:,0],np.full(40,-H.L/2-.0185),P[:,1]],1),.0022+.0007*np.sin(np.arange(40)*2.3)+K.g.normal(0,.0003,40),6,m)
        y=H.L/2-.0005; g=np.linspace(.03,.985,40); P,_,_,_=H.pt(y,g,np.full(40,.0055)); K.tube(np.stack([sd*np.maximum(P[:,0],.0185),np.full(40,y+.001),P[:,1]],1),.0026+K.g.normal(0,.0003,40),6,m)
def foredeck(K,H,ya,m,mb,oak,bronze,copper):
    """a short deck with a locker under it"""
    yb=H.L/2-.055; top=lambda y:H.sheer(y)-.030; ys=np.r_[np.linspace(ya,yb-.12,18),np.linspace(yb-.12,yb,9)[1:]]; lim=np.maximum(H.half(ys,top(ys)-.02,.0135)-.034,.0); w=.088; g=.003; n=9; wr=lambda v:.55*np.exp(-((v[:,0]/.18)**2+((v[:,1]-ya-.1)/.14)**2))*ss(v[:,2]-top(v[:,1]),-.006,-.001)
    for i in range(n):
        c=(i-(n-1)/2)*(w+g); cr=lambda x:.012*(1-(x/.42)**2); slab(K,ys,np.maximum(c-w/2,-lim),np.minimum(c+w/2,lim),top(ys)+float(cr(c)),.016,m,.0025,w=wr)
    z=float(top(ya)); h=float(H.half(ya,z-.05,.0135)); K.box((0,ya+.012,z-.010),(2*h-.03,.024,.052),r=.006,m=oak,g=0,seg=2,w=lambda v:.5*np.exp(-(v[:,0]/.2)**2)); zt=z-.036
    xs=np.linspace(-h+.012,h-.012,7); door=(xs[2]+.002,xs[4]-.002)                                                         # boards of the bulkhead; the middle ones are a door
    for a,b in zip(xs[:-1],xs[1:]):
        xx=np.linspace(a+.0012,b-.0012,5); foot=[]
        for x in xx:
            zz=np.linspace(.05,zt,60); hh=H.half(np.full(60,ya+.02),zz,.0135); foot.append(zz[np.argmax(hh>=abs(x))])
        isd=a>door[0]-.01 and b<door[1]+.01; f=np.array(foot); f=np.maximum(f,.235) if isd else f; P=np.array([(x,q) for x,q in zip(xx,f)]+[(xx[-1],zt),(xx[0],zt)]); K.plate(P,.013,(0,ya+.026-(.0025 if isd else 0),0),(1,0,0),(0,0,1),r=.0025,m=mb,g=1,w=.25 if isd else .1)
    yd=ya+.0105
    for z_ in(zt-.05,.29): K.box((0,yd-.0045,z_),(door[1]-door[0]-.02,.010,.034),r=.003,m=mb,g=0,w=.3); K.many([(q,yd-.0095,z_) for q in np.linspace(door[0]+.03,door[1]-.03,4)],(0,-1,0),rivet_head(copper))
    for z_ in(zt-.05,.29): K.box((door[0]-.012,yd-.001,z_),(.062,.003,.020),r=.001,m=bronze); K.tube([(door[0]-.001,yd-.004,z_-.012),(door[0]-.001,yd-.004,z_+.012)],.0042,10,bronze,ends='flat')
    K.push(rot((0,1,0),12),(door[1]-.006,yd-.004,(zt+.24)/2)); K.box((0,-.004,0),(.012,.008,.058),r=.0035,m=bronze); K.many([(0,-.0082,0)],(0,-1,0),screw(.0045,bronze)); K.pop(); K.tube([(.0+.021*math.cos(t),yd-.006-.006*math.sin(t)*0,.34+.021*math.sin(t)) for t in np.linspace(0,2*np.pi,25)[:-1]],.0032,8,bronze,close=True); K.lathe((0,yd,.361),(0,-1,0),[(0,0),(0,.010),(.003,.010),(.010,.005),(.012,0)],16,bronze,.001)
def hangrope(K,a,b,m,sag=.04,r=.0026,n=18,side_=(0,0)):
    a,b=np.asarray(a,float),np.asarray(b,float); t=np.linspace(0,1,n)[:,None]; P=a+(b-a)*t-np.array([0,0,1.])*sag*4*t*(1-t)+np.r_[np.asarray(side_,float),0]*4*t*(1-t); K.tube(P,r,8,m); return P
def plug(K,p,d,bronze,rope):
    p=np.asarray(p,float); K.lathe(p,d,[(0,0),(0,.024),(.003,.024),(.0045,.017),(.010,.0155),(.016,.0145),(.017,0)],24,bronze,.001); q=p+np.asarray(d)*.017; K.tube([q+np.array([.009*math.cos(t),0,.009*math.sin(t)+.009]) for t in np.linspace(0,2*np.pi,19)[:-1]],.0016,8,bronze,close=True); K.many([p+np.array([.0195*math.cos(t),0,.0195*math.sin(t)])+np.asarray(d)*.0032 for t in(.8,2.9,5.)],d,screw(.0032,bronze))
RIBS=lambda H:np.arange(-H.L/2+.20,H.L/2-.20,.272)
def boat_b():
    """motor boat: white over blue over red, varnish inside"""
    H=Hull(4.80,1.55,.55); K=MK(41); m=I
    foot=lambda v:np.clip(.75*np.exp(-((v[:,2]-.17)/.05)**2)*np.exp(-((v[:,1]+1.2)/.45)**2)+.30*np.exp(-((v[:,1]-.6)/.4)**2),0,.8)
    out=lambda v:.28*ss(v[:,2],.45,.62)*np.exp(-((v[:,1]+.5)/1.1)**2)+.30*ss(v[:,1],2.0,2.4)*ss(v[:,2],.1,.4)
    planks(K,H,m.hull_b,m.in_b,out,foot); ribs(K,H,RIBS(H),m.rib_b,m.copper,m.hull_b); stem(K,H,m.oak_b,m.iron); transom(K,H,m.hull_b,m.in_b,m.oak_b,-2.418); wales(K,H,m.oak_b,m.iron); putty(K,H,m.putty)
    riser(K,H,-1.86,.34,.428,m.oak_b,m.copper); riser(K,H,.80,1.20,.468,m.oak_b,m.copper)
    bench(K,H,-1.63,.46,.26,m.seat_b,m.oak_b,m.copper,post=False,worn=((-.32,),(.25,))); bench(K,H,.10,.46,.28,m.seat_b,m.oak_b,m.copper,worn=((-.34,),(.34,))); bench(K,H,1.0,.50,.26,m.seat_b,m.oak_b,m.copper,worn=((0,),)); [K.box((s*.16,-1.63+q*.09,.30),(.030,.026,.262),r=.004,m=m.oak_b) for s in(1,-1) for q in(1,-1)]
    grating(K,H,-2.30,.70,.16,m.floor,m.oak_b,feet=[(-.32,-1.12),(-.22,-.98),(.32,-1.10),(-.36,.62),(.34,.60),(-.30,-.45),(0,-.6)],copper=m.zinc); grating(K,H,.735,1.70,.20,m.floor,m.oak_b,x0=.44,feet=[(.1,1.48),(-.1,1.5)],copper=m.zinc)
    foredeck(K,H,1.72,m.seat_b,m.in_b,m.oak_b,m.bronze,m.copper); [quarter(K,H,s,m.oak_b,copper=m.copper) for s in(1,-1)]
    # where the motor hangs: a block outside, a plate of zinc inside, two irons that carry its pull into the keel
    K.box((0,-2.4275,.555),(.25,.021,.17),r=.005,m=m.oak_b,g=0,seg=2,w=.5); K.box((0,-2.3745,.565),(.24,.016,.15),r=.004,m=m.oak_b,g=0,seg=2,w=.4)
    for s in(1,-1):
        P=bend([(s*.17,-2.3785,.60),(s*.17,-2.3785,.075),(s*.11,-2.10,.060)],.03,6); K.sweep(rect(.032,.0045,.0012),P,np.array([(0,1.,0)]*4+[(0,.7,.7)]*2+[(0,.2,1.)]*2)[:len(P)] if len(P)==8 else (0,1,0),m.iron); K.many([(s*.17,-2.376,z) for z in(.57,.40,.24)],(0,1,0),screw(.0060,m.iron))
    plug(K,(-.13,-2.418,.115),(0,-1,0),m.bronze,m.rope); plug(K,(-.13,-2.382,.115),(0,1,0),m.bronze,m.rope); hangrope(K,(-.13,-2.362,.13),(-.17,-2.374,.40),m.line,.0,.0016)
    # rowlocks
    for s in(1,-1):
        y=-.22; p=np.array([s*(float(H.hb(y))+.008),y,float(H.sheer(y))+.018+.040]); socket(K,p,m.oak_b,m.bronze,s,.018)
        if s>0: K.copy(rowlock(m.bronze),rot((0,0,1),14),p+[-s*.004,0,.034])
        else: a=p+[.030,.03,-.045]; K.copy(rowlock(m.bronze),rot((0,1,0),172)@rot((0,0,1),40),(p[0]+.075,y+.035,.415)); hangrope(K,a,(p[0]+.080,y+.035,.455),m.rope,.0,.0026)
    q=float(H.sheer(-2.28))+.018; cleat(K,(-.50,-2.335,q),78,m.bronze); fairlead(K,(.565,-2.24,float(H.sheer(-2.24))+.0185),-8,m.bronze); cleat(K,(0,2.02,float(H.sheer(2.02))-.018),0,m.bronze,1.15); y=2.12; fairlead(K,(float(H.hb(y))+.008,y,float(H.sheer(y))+.018),28,m.bronze)
    [lettering(K,'BE 0614',.074,side(H,H.N-1,s,1.30 if s>0 else 1.86,.20),m.letter,seed=5+s) for s in(1,-1)]; lettering(K,'ANNELI',.062,lambda p:(np.c_[p[:,0]*1.08-.545,np.full(len(p),-2.418),.435+p[:,1]-.02*p[:,0]],np.tile((0,-1.,0),(len(p),1))),m.letter,'/usr/share/fonts/truetype/freefont/FreeSerifBoldItalic.ttf',1.1,11,1.3)
    return K
def boat_a(green=False):
    """rowing boat: blue outside, light grey inside, no motor"""
    H=Hull(4.30,1.45,.52); K=MK(63 if green else 62); m=I; mo,mi=(m.hull_g,m.in_g) if green else (m.hull_a,m.in_a)
    foot=lambda v:np.clip(.6*np.exp(-((v[:,2]-.17)/.06)**2)*np.exp(-((v[:,1]+.9)/.6)**2),0,.8); out=lambda v:.30*ss(v[:,2],.42,.6)*np.exp(-((v[:,1]+.4)/1.0)**2)+.30*ss(v[:,1],1.8,2.15)*ss(v[:,2],.1,.4)
    planks(K,H,mo,mi,out,foot); ribs(K,H,RIBS(H),mi,m.copper,mo); stem(K,H,m.oak_b,m.iron,.06); transom(K,H,mo,mi,m.oak_b,-2.168); wales(K,H,m.oak_b,m.iron); putty(K,H,m.putty)
    riser(K,H,-2.06,.34,.428,mi,m.copper); riser(K,H,.80,1.20,.468,mi,m.copper)
    bench(K,H,-1.38,.46,.26,m.seat_b,mi,m.copper,worn=((0,),)); bench(K,H,.10,.46,.28,m.seat_b,mi,m.copper,worn=((-.34,),(.34,))); bench(K,H,1.0,.50,.24,m.seat_b,mi,m.copper,worn=((0,),)); bench(K,H,-1.985,.46,.25,m.seat_b,mi,m.copper,post=False,knees=False,worn=((.1,),))
    K.plate([(-.33,.52),(.33,.52),(.29,.78),(.12,.825),(-.12,.825),(-.29,.78)],.020,(0,-2.128,-.045),(1,0,0),(0,0,1),r=.005,cr=.03,m=m.oak_b,g=0,w=.4)
    grating(K,H,-2.00,.70,.16,m.floor,mi,x0=.44,feet=[(-.14,-.86),(.14,-.86),(-.36,.60),(.34,.58),(0,-.4)],copper=m.zinc); grating(K,H,.735,1.62,.20,m.floor,mi,x0=.34,feet=[(.1,1.45),(-.1,1.45)],copper=m.zinc); [quarter(K,H,s,m.oak_b,copper=m.copper) for s in(1,-1)]
    ys=np.linspace(1.66,2.09,10); x=H.half(ys,.64,.013); z=float(H.sheer(1.9))+.012; P=np.concatenate([np.c_[x,ys],np.c_[-x[::-1],ys[::-1]],[(-x[0]*.45,1.80),(0,1.86),(x[0]*.45,1.80)]]); K.plate(P,.024,(0,0,z-.024),(1,0,0),(0,1,0),r=.004,cr=.006,m=m.oak_b,g=1); K.box((0,-.78,.183),(.62,.045,.045),r=.007,m=m.floor,g=0,w=.8)
    for s in(1,-1): y=-.88; p=np.array([s*.705,y,.626]); socket(K,p,m.oak_b,m.bronze,s,.023); K.copy(rowlock(m.bronze),rot((0,0,1),s*6),p+[-s*.004,0,.034])
    cleat(K,(0,1.98,z),0,m.bronze); cleat(K,(-.44,-2.10,float(H.sheer(-2.10))+.018),80,m.bronze); [lettering(K,'BE 2731' if green else 'BE 2287',.068,side(H,H.N-1,s,1.10 if s>0 else 1.62,.20),m.letterw,seed=15+s) for s in(1,-1)]; plug(K,(-.12,-2.168,.11),(0,-1,0),m.bronze,m.rope); plug(K,(-.12,-2.132,.11),(0,1,0),m.bronze,m.rope)
    return K
