"""the generator of 1951: an upright petrol engine with a flywheel, cooled by water from an old drum, a belt to the dynamo, tank, exhaust and a board of slate with the instruments. Imported by st_boathouse.py (only in Blender).
Zero point as for the building. Everything one can use or that turns is a model of its own: st_boathouse.py says where it sits"""
from st_boathouse_kit import *
BX,BY_,BZ=-3.06,1.90,1.22; CZ=BZ+.50; FX=-2.72; RF=.29                           # middle of the engine, top of the base, height of the crankshaft, plane and radius of the flywheel
DY,DZ,RP=3.02,1.418,.070                                                        # axis of the dynamo, radius of its pulley
TANK=(-3.52,.92,2.62); TAP=(-3.47,.92,2.375); CHOKE=(-3.715,2.86,2.03); BOARD=(-3.655,3.50,2.27); DRUM=(-3.42,.16,1.48); EXY=1.90; EXZ=2.95
# materials of the kits
GREEN,BLACK,STEEL,BRASS,COPPER,ALU,RUST,CLOTH,RUBBER,SLATE,CHINA,DRUMP=range(12)
class MK(Kit):
    """a kit for iron: every part knows how much it is rubbed (cav > .5) or dirty (cav < .5) and how greasy (wet)"""
    def __init__(s): super().__init__(); s.C=[]; s.W=[]
    def add(s,v,q,m=None,a=None,uv=None): n=s.n; super().add(v,q,m,float(G.random()) if a is None else a,uv); s.C.append(np.full(s.n-n,.5)); s.W.append(np.zeros(s.n-n)); return s
    def mark(s,cav=None,wet=None,k=1):
        for i in range(len(s.V)-k,len(s.V)):
            for L,x in((s.C,cav),(s.W,wet)):
                if x is not None: L[i]=np.array([x(p) for p in s.V[i]]) if callable(x) else np.broadcast_to(np.asarray(x,float),len(s.V[i])).copy()
        return s
    def into(s,k,R=np.eye(3),t=(0,0,0)):
        for v,q,qm,a,c,w in zip(k.V,k.Q,k.QM,k.A,k.C,k.W): s.V.append(v@np.asarray(R).T+np.asarray(t)); s.A.append(a); s.C.append(c); s.W.append(w)
        s.Q.append(np.concatenate(k.Q)+s.n); s.QM.append(np.concatenate(k.QM)); s.n+=k.n; return s
def mkm(c,name,K,mats,crease=38.,grease=None):
    d=K.arrays(); v=d['v'].astype(float); w=np.concatenate(K.W); w=w if grease is None else np.clip(w+np.array([grease(p) for p in v]),0,1); return emit(c,name,v,d['q'],mats,d['m'],None,dict(a=d['a'],cav=np.concatenate(K.C),wet=w),crease=crease)
def soften(P,c=.0015,wear=.82,sup=.006,sign=1.):
    """a profile (k,d) gets round corners: points and how much each is rubbed. The first two columns decide which corners stick out"""
    P=np.asarray(P,float); o=[P[0]]; w=[.5]
    for A,B,C in zip(P[:-2],P[1:-1],P[2:]):
        u,v=A-B,C-B; lu,lv=np.linalg.norm(u[:2]),np.linalg.norm(v[:2])
        if lu<1e-6 or lv<1e-6: o.append(B); w.append(.5); continue
        cs=(u[:2]@v[:2])/lu/lv
        if cs<-.985: o.append(B); w.append(.5); continue
        t=min(c,.42*lu,.42*lv); s=min(sup,.46*lu,.46*lv); s=max(s,t*1.01); cr=(B[0]-A[0])*(C[1]-B[1])-(B[1]-A[1])*(C[0]-B[0]); e=wear if cr*sign<0 else .22
        o+=[B+u/lu*s,B+u/lu*t,.25*(B+u/lu*t)+.5*B+.25*(B+v/lv*t),B+v/lv*t,B+v/lv*s]; w+=[.5,(e+.5)/2,e,(e+.5)/2,.5]
    o.append(P[-1]); w.append(.5); return np.array(o),np.array(w)
def lath(K,p,d,prof,n=32,m=0,c=.0015,wear=.82,a=None,wet=None):
    """turned part with soft edges; prof: (distance along d, radius)"""
    P,w=soften(prof,c,wear); K.lathe(p,d,P,n,m,a); K.mark(cav=np.repeat(w,n),wet=wet); return K
def rrect(w,h,r,q=5):
    """rounded rectangle, counter clockwise"""
    r=min(r,w/2*.999,h/2*.999); t=np.linspace(0,np.pi/2,q+1); o=[]
    for i,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))): a=t+i*np.pi/2; o.append(np.stack([sx*(w/2-r)+r*np.cos(a),sy*(h/2-r)+r*np.sin(a)],1))
    return np.concatenate(o)
def cast(K,o,S,m=0,c=.004,q=5,ax=np.eye(3),wear=.72,cap=True,a=None,wet=None):
    """a cast body: S = list of (height, width, depth, corner radius); ax: columns = width, depth, height"""
    S=[tuple(map(float,q)) for q in S]
    if cap: e=lambda q:(q[0],q[1]-min(.020,q[1]*.4),q[2]-min(.020,q[2]*.4),max(q[3]-.008,.001)); S=[e(S[0]),*S,e(S[-1])]
    S=np.asarray(S,float); T=np.c_[S[:,0],(S[:,1]+S[:,2])/4,S[:,1],S[:,2],S[:,3]]; T,w=soften(T,c,wear,.012); R=[]
    for z,_,w_,d_,r_ in T: p=rrect(w_,d_,r_,q); R.append(np.asarray(o)+p[:,:1]*ax[:,0]+p[:,1:]*ax[:,1]+z*ax[:,2])
    k,n=len(R),len(R[0]); v=np.concatenate(R); i=np.arange((k-1)*n); r,b=divmod(i,n); f=[np.stack([r*n+b,r*n+(b+1)%n,(r+1)*n+(b+1)%n,(r+1)*n+b],1)]; cv=np.repeat(w,n)
    if cap: j=np.arange(n); v=np.concatenate([v,[R[0].mean(0),R[-1].mean(0)]]); f+=[np.stack([(j+1)%n,j,np.full(n,k*n),np.full(n,k*n)],1),np.stack([(k-1)*n+j,(k-1)*n+(j+1)%n,np.full(n,k*n+1),np.full(n,k*n+1)],1)]; cv=np.r_[cv,.5,.5]
    f=np.concatenate(f)
    if np.linalg.det(ax)<0: tri=f[:,2]==f[:,3]; f=np.where(tri[:,None],f[:,[1,0,2,2]],f[:,::-1])
    K.add(v,f,m,a); K.mark(cav=cv,wet=wet); return K
def bolt(K,p,n,r=.006,m=STEEL,washer=True,stud=.0,g=None):
    """hexagonal head with washer; stud: how far the thread sticks out of the nut"""
    p=np.asarray(p,float); n=unit(n); g=G.uniform(0,1.05) if g is None else g; t=0.
    if washer: K.lathe(p-n*.001,n,[(0,r*2.1),(.0022,r*2.1),(.0026,r*2.),(.0026,r*.8)],16,m); t=.0016; K.mark(cav=.55)
    u=unit(np.cross(n,[0,0,1.] if abs(n[2])<.9 else [1.,0,0])); w=np.cross(n,u); k=np.arange(6)*np.pi/3+g; ring=lambda q,h:p+n*(t+h)+(np.cos(k)[:,None]*u+np.sin(k)[:,None]*w)*q; h=r*1.35; v=np.concatenate([ring(r*1.75,0),ring(r*1.75,h*.86),ring(r*1.52,h),[p+n*(t+h)]]); j=np.arange(6); e=(j+1)%6; K.add(v,np.concatenate([np.stack([j,e,6+e,6+j],1),np.stack([6+j,6+e,12+e,12+j],1),np.stack([12+j,12+e,np.full(6,18),np.full(6,18)],1)]),m); K.mark(cav=np.r_[np.full(6,.3),np.full(6,.85),np.full(6,.7),.5])
    if stud: K.lathe(p+n*(t+h-.001),n,[(0,r),(stud,r),(stud+r*.2,r*.8),(stud+r*.2,0)],12,m)
    return K
def ring_of(K,p,n,R,k,r=.006,m=STEEL,g0=0.,**q):
    n=unit(n); u=unit(np.cross(n,[0,0,1.] if abs(n[2])<.9 else [1.,0,0])); w=np.cross(n,u); [bolt(K,np.asarray(p)+(math.cos(g0+i*2*math.pi/k)*u+math.sin(g0+i*2*math.pi/k)*w)*R,n,r,m,**q) for i in range(k)]
def way(P,r=.05,k=7):
    """a line with round corners"""
    P=[np.asarray(p,float) for p in P]; o=[P[0]]
    for A,B,C in zip(P[:-2],P[1:-1],P[2:]):
        u,v=unit(A-B),unit(C-B); t=min(r,.48*np.linalg.norm(A-B),.48*np.linalg.norm(C-B)); a,b=B+u*t,B+v*t; o+=[(1-s)**2*a+2*s*(1-s)*B+s*s*b for s in np.linspace(0,1,k)]
    o.append(P[-1]); return np.array(o)
def even(P,d):
    P=np.asarray(P,float); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; t=np.linspace(0,s[-1],max(int(s[-1]/d),2)+1); return np.stack([np.interp(t,s,P[:,i]) for i in range(3)],1)
def curve(P,d=.02):
    """a soft line through points (cable, hose)"""
    P=np.asarray(P,float); Q=np.concatenate([[2*P[0]-P[1]],P,[2*P[-1]-P[-2]]]); o=[]
    for i in range(len(P)-1):
        a,b,c,e=Q[i:i+4]; t=np.linspace(0,1,14,endpoint=False)[:,None]; o.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-e)*t**2+(3*b-a-3*c+e)*t**3))
    return even(np.concatenate([*o,P[-1:]]),d)
def pipe(K,P,r,m=BLACK,n=20,bend=.05,soc=(),wet=None):
    """an iron pipe; soc: at which corners a threaded elbow sits"""
    K.tube(way(P,bend),r,n,m); K.mark(cav=.55,wet=wet); P=[np.asarray(p,float) for p in P]
    for i in soc:
        A,B,C=P[i-1:i+2]; u,v=unit(A-B),unit(C-B); t=bend*.95; Q=way([B+u*t*1.15,B,B+v*t*1.15],bend*.95); K.tube(Q,r*1.28,n,m)
        for w in(u,v): lath(K,B+w*t*.82,w,[(0,r*1.05),(0,r*1.52),(r*.75,r*1.52),(r*.75,r*1.0)],n,m,.0012)
    return K
def flange(K,p,d,r,m=BLACK,R=None,k=4,th=.009,two=True):
    """two discs with bolts, where pipes meet"""
    d=unit(d); R=R or r*2.3
    for s in((1,-1) if two else (1,)): lath(K,np.asarray(p)+d*(.0008 if s>0 else -.0008),d*s,[(0,r),(0,R),(th,R),(th,r*1.02)],28,m,.0012)
    ring_of(K,np.asarray(p)+d*(th+.0008),d,R*.76,k,.0045,g0=.6,stud=.006)
def wrap(K,P,r,pitch=.042,amp=.0022,m=CLOTH,n=22):
    """a pipe wound with cloth tape"""
    P=even(P,.0045); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); u=unit(np.cross(T[0],[0,0,1.] if abs(T[0][2])<.9 else [1.,0,0])); t=np.arange(n)*2*np.pi/n; s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; V=[]; cv=[]
    for i,(p,d) in enumerate(zip(P,T)): u=unit(u-d*(u@d)); w=np.cross(d,u); f=np.mod(s[i]/pitch+t/6.2832,1.); rr=r+amp*(1-f)+.0006*np.sin(t*3+s[i]*60); V.append(p+(np.cos(t)[:,None]*u+np.sin(t)[:,None]*w)*rr[:,None]); cv.append(np.where(f>.86,.1,.5))
    k=len(P); i=np.arange((k-1)*n); a,b=divmod(i,n); K.add(np.concatenate(V),np.stack([a*n+b,a*n+(b+1)%n,(a+1)*n+(b+1)%n,(a+1)*n+b],1),m); K.mark(cav=np.concatenate(cv))
def coil(K,p0,p1,R,r,turns,m=STEEL,n=8):
    p0,p1=np.asarray(p0,float),np.asarray(p1,float); d=p1-p0; e=unit(d); u=unit(np.cross(e,[0,0,1.] if abs(e[2])<.9 else [1.,0,0])); w=np.cross(e,u); t=np.linspace(0,1,int(turns*14)+1); K.tube(p0+t[:,None]*d+(np.cos(t*turns*6.2832)[:,None]*u+np.sin(t*turns*6.2832)[:,None]*w)*R,r,n,m); K.mark(cav=.6)
def plate(c,name,p,n,up,w,h,mat,uv=(0,0,1,1),bow=0.):
    """a flat sign, card or dial with a picture: middle, direction it looks to, up, size, part of the picture (u0,v0,u1,v1)"""
    n=unit(n); up=unit(np.asarray(up,float)-n*(np.asarray(up,float)@n)); r=np.cross(up,n); k=9 if bow else 2; X=[];T=[]; u0,v0,u1,v1=uv
    for j in range(k):
        for i in range(k): a,b=i/(k-1),j/(k-1); X.append(np.asarray(p)+r*(a-.5)*w+up*(b-.5)*h+n*bow*((a-.5)**2*2.6+(b-.5)**2*1.7+math.sin(a*5+b*3)*.12)); T.append((u0+(u1-u0)*a,v0+(v1-v0)*b))
    f=np.array([(j*k+i,j*k+i+1,(j+1)*k+i+1,(j+1)*k+i) for j in range(k-1) for i in range(k-1)]); return emit(c,name,np.array(X),f,[mat],None,np.array(T)[f],crease=180)
def disc(c,name,p,n,up,r,mat,uv=(0,0,1,1),k=48):
    """a round picture (dial)"""
    n=unit(n); up=unit(np.asarray(up,float)-n*(np.asarray(up,float)@n)); e=np.cross(up,n); t=np.arange(k)*2*np.pi/k; v=np.concatenate([[p],np.asarray(p)+r*(np.cos(t)[:,None]*e+np.sin(t)[:,None]*up)]); u0,v0,u1,v1=uv; q=np.concatenate([[(.5,.5)],np.stack([.5+.5*np.cos(t),.5+.5*np.sin(t)],1)]); q=np.stack([u0+(u1-u0)*q[:,0],v0+(v1-v0)*q[:,1]],1); f=np.array([(0,1+i,1+(i+1)%k) for i in range(k)]); f4=np.concatenate([f,f[:,2:]],1); return emit(c,name,v,f4,[mat],None,q[f4],crease=180)
def pane(c,name,p,n,r,glass,k=40):
    """a round pane of glass"""
    n=unit(n); u=unit(np.cross(n,[0,0,1.] if abs(n[2])<.9 else [1.,0,0])); w=np.cross(n,u); t=np.arange(k)*2*np.pi/k; v=np.concatenate([[np.asarray(p)+n*r*.03],np.asarray(p)+r*(np.cos(t)[:,None]*u+np.sin(t)[:,None]*w)]); return emit(c,name,v,np.array([(0,1+i,1+(i+1)%k) for i in range(k)]),[glass],crease=180)
MATS={}                                                                            # made once: the props use the same ones
def hull_mats(end=''):
    """the metals of the machine. end: added to the names, for parts that stand in the rain"""
    if end not in MATS: MATS[end]=hull_mats_(end)
    return MATS[end]
def hull_mats_(end):
    return [metal('bh_green_paint'+end,(.047,.074,.056),.50,.44,dust=.85,grease=.12,scale=.75,bumpy=2.2),metal('bh_black'+end,(.024,.022,.021),.56,.50,dust=.8,scale=.7,bumpy=2.),metal('bh_steel'+end,(.27,.255,.235),.42,.42,bare=.9,dust=.6,grease=.12,scale=.6),metal('bh_brass'+end,(.36,.26,.11),.02,.40,bare=1.,dust=.6,chip=(.58,.43,.19),scale=.5),metal('bh_copper'+end,(.27,.135,.075),-.1,.46,bare=1.,dust=.5,chip=(.55,.28,.16),scale=.5),
            metal('bh_alu'+end,(.27,.27,.26),.05,.60,bare=.7,dust=.8,grease=.22,chip=(.50,.50,.49),scale=.6,bumpy=2.),metal('bh_exhaust'+end,(.10,.060,.040),1.,.7,dust=.5,scale=1.),metal('bh_lagging'+end,(.27,.235,.18),-.7,.95,dust=.6,grease=.10,chip=(.36,.32,.25),scale=.6,spec=.15),metal('bh_rubber'+end,(.024,.022,.020),-.9,.60,dust=.85,chip=(.040,.037,.033),spec=.35),metal('bh_slate'+end,(.036,.038,.041),-1.,.44,dust=.55,chip=(.060,.062,.064),scale=.5),metal('bh_porcelain'+end,(.55,.53,.47),-1.,.18,dust=.5,chip=(.60,.58,.52),spec=.55),metal('bh_drum'+end,(.030,.055,.075),.78,.50,dust=.7,scale=1.2)]
def rough_box(lo,hi,step=.06,r=.018,amp=.0035,chip=.02,seed=3):
    """a cast block of concrete: round worn edges, some of them broken off. Gives v, f, how much at the edge"""
    from mathutils import noise as mn
    lo,hi=np.asarray(lo,float),np.asarray(hi,float); V=[];F=[];n0=0
    for ax in range(3):
        u,w=[(1,2),(2,0),(0,1)][ax]; a=[np.unique(np.r_[lo[k],lo[k]+r*np.array([.3,.6,1.]),np.linspace(lo[k]+r,hi[k]-r,max(int((hi[k]-lo[k])/step),2)+1),hi[k]-r*np.array([1.,.6,.3]),hi[k]]) for k in(u,w)]
        for s in(0,1):
            U,Wm=np.meshgrid(*a); X=np.zeros(U.shape+(3,)); X[...,u]=U; X[...,w]=Wm; X[...,ax]=hi[ax] if s else lo[ax]; i=np.arange(U.size).reshape(U.shape); f=np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4); F.append((f if s else f[:,::-1])+n0); V.append(X.reshape(-1,3)); n0+=U.size
    v=np.concatenate(V); f=np.concatenate(F); key=np.round(v*2e4).astype(np.int64); _,ix,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); v=v[ix]; f=inv.ravel()[f]; f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])]
    c=np.clip(v,lo+r,hi-r); d=v-c; l=np.linalg.norm(d,axis=1,keepdims=True); e=(np.abs(d)>1e-9).sum(1)>=2; nr=d/np.maximum(l,1e-9); v=c+nr*r; edge=np.zeros(len(v)); g=np.stack([np.minimum(v-lo,hi-v)],0)[0]; two=np.sort(g,1)[:,1]; edge=np.clip(1-two/.05,0,1); o=np.array([amp*mn.noise(p*4.)+amp*.6*mn.noise(p*17.)-chip*max(0,mn.noise(p*3.1+__import__('mathutils').Vector((seed,seed,0)))-.18)*x*2.2-(.004*max(0,mn.noise(p*23.)) if x>.3 else 0) for p,x in zip([__import__('mathutils').Vector(q) for q in v],edge)]); return v+nr*o[:,None],f,edge
def belt_line(n=60):
    """the flat belt around flywheel and pulley, seen along x: places (y,z), running round"""
    A,B=np.array([BY_,CZ]),np.array([DY,DZ]); R1,R2=RF+.0028,RP+.0028; d=B-A; L=np.linalg.norm(d); ph=math.atan2(d[1],d[0]); th=math.acos((R1-R2)/L); P=[]
    for t in np.linspace(ph+th,ph-th+2*math.pi,n): P.append(A+R1*np.array([math.cos(t),math.sin(t)]))
    a,b=P[-1],B+R2*np.array([math.cos(ph-th),math.sin(ph-th)]); P+=[a+(b-a)*s+np.array([0,-.006*math.sin(math.pi*s)]) for s in np.linspace(0,1,14)[1:-1]]
    for t in np.linspace(ph-th,ph+th,26): P.append(B+R2*np.array([math.cos(t),math.sin(t)]))
    a,b=P[-1],P[0]; P+=[a+(b-a)*s+np.array([0,-.017*math.sin(math.pi*s)]) for s in np.linspace(0,1,14)[1:-1]]; return np.array(P)
def flywheel(c,M,blur=None):
    """zero point: middle of the wheel, axis x, +x looks into the room. With the shaft end and the claw for the crank. blur (a material): how it looks at ten turns a second, when the eye no longer sees the spokes"""
    K=MK(); X=np.array([1.,0,0]); w=.047
    lath(K,(0,0,0),X,[(-w+.006,RF-.040),(-w,RF-.034),(-w,RF),(w,RF),(w,RF-.034),(w-.006,RF-.040),(-w+.006,RF-.040)],96,GREEN,.0035,.9); K.C[-1]=np.where(np.abs(np.linalg.norm(K.V[-1][:,1:],axis=1)-RF)<.002,1.,K.C[-1])           # where the belt runs the paint is gone
    lath(K,(0,0,0),X,[(-.060,.021),(-.060,.046),(-.030,.056),(.030,.056),(.062,.044),(.062,.021)],48,GREEN,.004)
    if blur:
        t=np.linspace(0,2*np.pi,73); q=np.linspace(.040,RF-.034,15); X_=np.array([[(.004+.010*e,a*math.cos(b),a*math.sin(b)) for b in t] for e in(-1,1) for a in q]); i=np.arange(15*73).reshape(15,73); f=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4); f=np.concatenate([f,f+15*73]); uv=np.array([[((a-.040)/(RF-.074)*.98+.01,b/6.2832*.98+.01) for b in t] for e in(-1,1) for a in q]).reshape(-1,2); emit(c,'blur',X_.reshape(-1,3),f,[blur],None,uv[f],crease=180)
    for i in range(0 if blur else 6):                                              # spokes, oval, thicker at the hub
        t=i*math.pi/3+.35; d=np.array([0,math.cos(t),math.sin(t)]); e=np.cross(X,d); R=[]; r=np.linspace(.040,RF-.036,9)
        for q in r: f=(q-.04)/(RF-.076); a_=.0125+.004*(1-f)+.006*max(0,(f-.85)/.15)**2+.006*max(0,(.15-f)/.15)**2; b_=.021-.006*f+.008*max(0,(f-.85)/.15)**2+.008*max(0,(.15-f)/.15)**2; k=np.arange(20)*2*np.pi/20; R.append(d*q+np.cos(k)[:,None]*e*b_+np.sin(k)[:,None]*X*a_)
        v=np.concatenate(R); j=np.arange(8*20); a,b=divmod(j,20); K.add(v,np.stack([a*20+b,(a+1)*20+b,(a+1)*20+(b+1)%20,a*20+(b+1)%20],1) if np.cross(e,X)@d<0 else  np.stack([a*20+b,a*20+(b+1)%20,(a+1)*20+(b+1)%20,(a+1)*20+b],1),GREEN,.3)
    lath(K,(0,0,0),X,[(-.105,.0),(-.105,.021),(.098,.021),(.100,.019),(.100,0)],32,STEEL,.0015); K.box((.066,0,.0235),(.030,.008,.012),None,.0012,STEEL)                                   # shaft and key
    lath(K,(.066,0,0),X,[(0,.021),(0,.031),(.026,.031),(.026,.021)],36,STEEL,.0015,.9)                          # collar with the two teeth of the claw
    for s in(() if blur else (0,math.pi)):
        t=np.linspace(0,1.35,9)+s; h=.026+np.linspace(.013,.0,9); y,z=np.cos(t),np.sin(t); v=np.concatenate([np.stack([.066+0*t+.024,r*y,r*z],1) for r in(.0215,.0305)]+[np.stack([.066+h,r*y,r*z],1) for r in(.0215,.0305)]); n=9; i=np.arange(n-1); K.add(v,np.concatenate([np.stack([n+i,n+i+1,3*n+i+1,3*n+i],1),np.stack([i+1,i,2*n+i,2*n+i+1],1),np.stack([2*n+i,3*n+i,3*n+i+1,2*n+i+1],1),[[n,3*n,2*n,0]]]),STEEL); K.mark(cav=.85)
    bolt(K,(.012,.0,.0560),(0,0,1),.005,STEEL,False)
    mkm(c,'wheel',K,M,grease=lambda p:float(np.clip(1.-np.hypot(p[1],p[2])/.10,0,1))*.8)
def pulley(c,M):
    K=MK(); X=np.array([1.,0,0]); w=.048; lath(K,(0,0,0),X,[(-w,RP-.012),(-w,RP-.0015),(0,RP),(w,RP-.0015),(w,RP-.012),(w-.022,RP-.014),(w-.022,.024),(w-.004,.022),(w-.004,.012),(w+.012,.012),(w+.012,0)],64,STEEL,.0015,.9); K.lathe((0,0,0),-X,[(w-.002,.0),(w-.002,RP-.012)],64,BLACK); mkm(c,'pulley',K,M)
def crank(c,M,W):
    """the starting handle. Zero point: on the axis at the end of the claw, +x looks into the room"""
    K=MK(); X=np.array([1.,0,0]); d=np.array([0,.50,-.866]); e=np.cross(X,d); L=.192
    lath(K,(0,0,0),X,[(-.026,.0205),(-.026,.0305),(.030,.0305),(.034,.027),(.034,.0145),(.116,.0145),(.116,.0235),(.146,.0235),(.150,.020),(.150,0)],36,STEEL,.002,.92); [K.box((-.034,s*.026*math.cos(.7),s*.026*math.sin(.7)),(.016,.011,.013),rotx(.7),.0015,STEEL) for s in(-1,1)]; [K.mark(cav=.85,k=2)]
    R=[]; r=np.linspace(0,1,12); k=np.arange(20)*2*np.pi/20                        # forged arm, bent out a little
    for f in r: p=d*L*f+X*(.131+.012*f*f*(3-2*f)); a_,b_=.0125-.0015*f,.0195-.0045*f; R.append(p+np.sign(np.cos(k))[:,None]*np.abs(np.cos(k))[:,None]**.6*e*b_+np.sign(np.sin(k))[:,None]*np.abs(np.sin(k))[:,None]**.6*X*a_)
    v=np.concatenate(R); a,b=divmod(np.arange(11*20),20); q=np.stack([a*20+b,a*20+(b+1)%20,(a+1)*20+(b+1)%20,(a+1)*20+b],1); q=q if np.cross(e,X)@d>0 else q[:,::-1]; K.add(v,q,STEEL,.5); K.mark(cav=lambda p:.62)
    g=d*L+X*.095; lath(K,g,X,[(.028,0),(.030,.018),(.052,.0195),(.064,.0145),(.066,.0085),(.196,.0085),(.196,.0125),(.203,.0125),(.206,.009),(.206,0)],28,STEEL,.002,.9); mkm(c,'crank',K,M,grease=lambda p:.25)
    P=PK({0:'rough_wood'}); P.pole(g+X*.069,g+X*.193,.0155,.0155,0,28,.012,.0002,0,cr=.75,prof=lambda x:.86+.22*math.sin(math.pi*min(max(x,0),1))**.7,round_=.003); puk(c,'grip',P,[W])
def rotx(a): c,s=math.cos(a),math.sin(a); return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def roty(a): c,s=math.cos(a),math.sin(a); return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def rotz(a): c,s=math.cos(a),math.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1]])
def tap_lever(c,M):
    """the handle of the fuel tap: zero point on the axis of the plug, axis x towards the room; closed it lies across, open it hangs down"""
    K=MK(); X=np.array([1.,0,0]); lath(K,(0,0,0),X,[(0,0),(0,.0065),(.010,.0065),(.013,.0045),(.013,0)],20,BRASS,.0008,.9); R=[]; k=np.arange(16)*2*np.pi/16
    for f in np.linspace(0,1,11): p=np.array([.006+.010*f*f,-.004+.060*f,0]); h=.0045+.0052*np.clip((f-.35)/.65,0,1)**1.2*(1-.6*np.clip((f-.93)/.07,0,1)); t=.0030-.0004*f; R.append(p+np.cos(k)[:,None]*np.array([0,0,1.])*h+np.sin(k)[:,None]*X*t)
    v=np.concatenate([*R,[R[0].mean(0),R[-1].mean(0)]]); a,b=divmod(np.arange(10*16),16); j=np.arange(16); K.add(v,np.concatenate([np.stack([a*16+b,(a+1)*16+b,(a+1)*16+(b+1)%16,a*16+(b+1)%16],1),np.stack([160+(j+1)%16,160+j,np.full(16,177),np.full(16,177)],1)]),BRASS); K.mark(cav=.8); mkm(c,'lever',K,M,crease=60)
def choke_knob(c,M):
    """the knob of the choke: zero point where the rod leaves the plate, +x looks into the room"""
    K=MK(); X=np.array([1.,0,0]); K.cyl((-.075,0,0),(.020,0,0),.0042,20,m=STEEL)
    p=np.array([(0,.0076),(.0025,.0086),(.0075,.0086),(.0105,.0100),(.0132,.0140),(.0165,.0185),(.0205,.0212),(.0250,.0218),(.0292,.0205),(.0326,.0172),(.0348,.0122),(.0360,.0062),(.0363,.0006)]); t=np.linspace(0,1,len(p)); u=np.linspace(0,1,34); i=np.clip((u*(len(p)-1)).astype(int),0,len(p)-2); f=(u*(len(p)-1)-i)[:,None]; q=lambda j:p[np.clip(j,0,len(p)-1)]; a,b,c_,d=q(i-1),q(i),q(i+1),q(i+2); s=b+.5*f*(c_-a+f*(2*a-5*b+4*c_-d+f*(3*(b-c_)+d-a)))                      # a soft curve through these points: turned and polished
    K.lathe((.012,0,0),X,[(0,0),(0,.0070),*map(tuple,np.c_[s[:,0],np.maximum(s[:,1],.0004)])],48,RUBBER); K.mark(cav=.62); mkm(c,'knob',K,M)
def needle(c,M):
    """of volt meter and ampere meter: zero point on its axis, axis x; it points up and to the left where nothing is measured"""
    K=MK(); a=math.radians(45); d=np.array([0,-math.sin(a),math.cos(a)]); e=np.array([0,math.cos(a),math.sin(a)]); v=np.array([d*-.014-e*.0016,d*-.014+e*.0016,d*.028+e*.0011,d*.040+e*.0030,d*.0475,d*.040-e*.0030,d*.028-e*.0011]); v=np.concatenate([v,v+[.0006,0,0]]); n=7; i=np.arange(n); K.add(v,np.concatenate([[[7,8,9,13],[13,9,10,12],[10,11,12,12]],np.stack([i,(i+1)%n,n+(i+1)%n,n+i],1)]),RUBBER,.5); lath(K,(0,0,0),(1,0,0),[(0,.0045),(.002,.0045),(.0028,.003),(.0028,0)],18,RUBBER,.0004); mkm(c,'needle',K,M,crease=20)
def generator(c,M,base,leather,glass,pics,W):
    """all that does not move"""
    K=MK(); X,Y,Z=np.eye(3); o=lambda x,y,z:np.array([BX+x,BY_+y,BZ+z])
    # crank case with foot, doors and bearings
    cast(K,o(0,0,0),[(0,.355,.555,.03),(.026,.355,.555,.03),(.032,.285,.47,.045),(.075,.272,.45,.055),(.30,.272,.45,.055),(.50,.262,.43,.075),(.585,.236,.33,.075),(.60,.262,.352,.075),(.622,.262,.352,.075)],GREEN,.005)
    for sx in(-1,1):
        for sy in(-1,1): bolt(K,o(sx*.150,sy*.245,.026),Z,.0085,STEEL,stud=.022)
    for s in(1,-1):
        lath(K,o(s*.128,0,.50),X*s,[(0,.128),(.014,.128),(.020,.118),(.030,.112),(.034,.062),(.066,.056),(.074,.050),(.074,.020)],56,GREEN,.004,wet=lambda p:.35); ring_of(K,o(s*.142+s*.0,0,.50),X*s,.120-.001,8,.0055,g0=.39)
    lath(K,o(.128+.074,0,.50),X,[(-.004,.036),(.008,.036),(.008,.0215)],32,STEEL,.001,wet=.9)
    for s in(1,-1):                                                                # doors at both ends with a rounded frame
        A=np.stack([X,Z,Y*s],1); cast(K,o(0,s*.222,.205),[(0,.205,.255,.04),(.010,.205,.255,.04),(.014,.180,.230,.03),(.017,.175,.225,.03)],GREEN,.003,ax=A)
        for a in(-1,1):
            for b in(-1,0,1): bolt(K,o(a*.0905,s*.232,.205+b*.105),Y*s,.005)
    lath(K,o(.085,-.232,.125),-Y,[(0,.017),(.006,.017),(.012,.013),(.030,.013),(.034,.0165),(.044,.0165),(.046,.013),(.046,0)],24,BRASS,.0012); K.tube(way([o(.02,.236,.10),o(.02,.262,.10),o(.02,.262,.055)],.012),.0085,14,BRASS); lath(K,o(.02,.262,.055),-Z,[(0,.0085),(0,.012),(.014,.012),(.014,0)],6,BRASS,.0008)
    K.tube(curve([o(-.05,.235,.30),o(-.05,.262,.32),o(-.05,.268,.42)],.01),.0048,12,STEEL); t=np.linspace(0,6.283,21)[:-1]; K.tube(o(-.05,.268,.432)+np.stack([0*t,.013*np.sin(t),.013*np.cos(t)],1),.0026,10,STEEL,close=True)                                                    # dip stick
    # cylinder in its water jacket, head, cover of the rockers
    cast(K,o(0,0,.622),[(0,.262,.290,.06),(.018,.262,.290,.06),(.023,.226,.246,.075),(.055,.222,.240,.078),(.255,.222,.240,.078),(.275,.236,.250,.07),(.306,.236,.250,.07)],GREEN,.004); [bolt(K,o(sx*.113,sy*.128,.640),Z,.0065,STEEL,stud=.010) for sx in(-1,1) for sy in(-1,1)]
    cast(K,o(0,0,.928),[(0,.240,.254,.06),(.0025,.240,.254,.06)],COPPER,.0005); cast(K,o(0,0,.9305),[(0,.238,.252,.065),(.078,.238,.252,.065),(.086,.226,.240,.06)],GREEN,.005)
    for a,b in((-.095,-.095),(-.095,0),(-.095,.095),(.095,-.095),(.095,0),(.095,.095)): bolt(K,o(a,b,1.0165),Z,.0075,STEEL,stud=.014)
    cast(K,o(0,0,1.0165),[(0,.150,.212,.05),(.006,.150,.212,.05),(.010,.138,.200,.05),(.052,.132,.194,.05),(.074,.100,.160,.045),(.078,.06,.12,.03)],ALU,.006)
    for s in(-1,1): lath(K,o(0,s*.045,1.0905),Z,[(0,.012),(.004,.012),(.006,.009),(.012,.0135),(.022,.0135),(.026,.010),(.026,0)],20,BRASS,.0012,.95)
    lath(K,o(0,0,1.0905),Z,[(0,.013),(.004,.017),(.024,.017),(.028,.012),(.028,0)],24,BLACK,.002)                      # breather
    # spark plug and its cable to the magneto
    q=unit([.0,-.80,.60]); p=o(.055,-.122,.985); lath(K,p,q,[(0,.0125),(.006,.0125)],6,STEEL,.0008); lath(K,p+q*.006,q,[(0,.0095),(.004,.0095),(.006,.0068),(.030,.0052),(.032,.0040),(.038,.0040),(.040,0)],20,CHINA,.0006); lath(K,p+q*.040,q,[(0,.0052),(.012,.0060),(.020,.0050),(.022,0)],16,RUBBER,.001)
    mg=o(.0,-.330,.345); K.tube(curve([p+q*.058,p+q*.090+[0,-.01,.01],o(.050,-.275,.86),o(.035,-.330,.62),mg+[.02,0,.135]],.012),.0042,12,RUBBER); K.mark(cav=.6)
    # magneto on its bracket, driven from the gear case
    lath(K,o(0,-.222,.500),-Y,[(0,.0),(0,.112),(.020,.112),(.030,.100),(.034,.060),(.036,0)],44,GREEN,.004); ring_of(K,o(0,-.243,.500),-Y,.104,6,.0045,g0=.2); lath(K,o(0,-.222,.345),-Y,[(0,.052),(.034,.052),(.044,.045),(.050,.045)],36,GREEN,.003)
    cast(K,mg+[0,0,-.052],[(0,.092,.120,.012),(.008,.092,.120,.012),(.010,.080,.110,.030),(.070,.080,.110,.035),(.092,.058,.092,.028)],ALU,.003); lath(K,mg+[.02,0,.038],Z,[(0,.027),(.012,.027),(.050,.020),(.056,.012),(.086,.0085),(.092,.0085),(.092,0)],28,RUBBER,.002); lath(K,mg+[0,-.055,-.012],-Y,[(0,.034),(.010,.034),(.014,.030),(.017,.012),(.024,.010),(.024,0)],32,BRASS,.001)
    for s in(-1,1): K.box(mg+[s*.043,0,-.008],(.0065,.026,.100),None,.0012,STEEL)
    K.box(o(0,-.300,.283),(.105,.150,.012),None,.002,GREEN); K.box(o(0,-.245,.235),(.075,.012,.100),None,.002,GREEN)
    # inlet, carburettor with float, oil bath filter for the air
    A=np.stack([X,Z,Y],1); cy=.205; cz=.955
    lath(K,o(0,.122,.978),Y,[(0,.040),(.008,.040),(.010,.020),(.045,.019)],28,GREEN,.002); [bolt(K,o(0,.130,.978+s*.030),Y,.0045) for s in(-1,1)]; K.tube(way([o(0,.150,.978),o(0,cy,.978),o(0,cy,.915)],.036),.019,20,GREEN)
    lath(K,o(0,cy,.925),-Z,[(0,.019),(0,.034),(.008,.034),(.010,.023),(.055,.022),(.060,.027),(.075,.027),(.078,.020),(.086,.018),(.092,.010),(.092,0)],32,ALU,.0016); [bolt(K,o(s*.026,cy,.917),-Z,.0040,washer=False) for s in(-1,1)]
    lath(K,o(-.055,cy+.012,.905),-Z,[(0,0),(0,.026),(.006,.028),(.012,.0255),(.060,.0245),(.066,.018),(.070,0)],30,ALU,.0016); lath(K,o(-.055,cy+.012,.905),Z,[(0,.010),(.006,.009),(.006,.0035),(.012,.0035),(.012,0)],16,BRASS,.0008); K.cyl(o(-.055,cy+.012,.862),o(0,cy,.862),.009,14,m=ALU); K.cyl(o(-.02,cy,.888),o(.040,cy,.888),.0035,12,m=STEEL); K.box(o(.041,cy+.010,.888),(.003,.034,.008),None,.0006,STEEL)
    lath(K,o(0,cy+.022,.888),Y,[(0,.0235),(.030,.0235),(.034,.027),(.046,.027)],28,ALU,.0012); K.tube(way([o(0,cy+.066,.888),o(0,cy+.125,.888),o(0,cy+.125,.93)],.03),.0215,20,BLACK); fz=o(0,cy+.125,.925); lath(K,fz,Z,[(0,.024),(.004,.060),(.012,.064),(.055,.064),(.058,.066),(.062,.066),(.065,.064),(.112,.064),(.120,.058),(.126,.030),(.130,.012),(.137,.012),(.139,0)],44,BLACK,.002); [K.box(fz+[s*.0655,0,.060],(.006,.012,.045),None,.0012,STEEL) for s in(-1,1)]
    K.tube(curve([o(.044,cy+.02,.888),o(.075,cy-.02,.80),o(.095,.135,.62),o(.105,.10,.565)],.015),.0028,8,STEEL); lath(K,o(.100,.10,.545),Z,[(0,.012),(.014,.012),(.018,.006),(.030,.006),(.030,0)],18,BRASS,.0008)                                       # rod of the governor
    # water: jacket, pipes to the drum, a cock at the lowest point
    zu,zl=.835,.665
    for z in(zu,zl): lath(K,o(0,-.119,z),-Y,[(0,.036),(.012,.036),(.014,.026),(.020,.026)],28,GREEN,.002); [bolt(K,o(s*.029,-.131,z),-Y,.0042) for s in(-1,1)]
    dr=np.array(DRUM); wa=[o(0,-.135,zu),o(0,-.40,zu+.006),np.array([-3.21,.98,BZ+zu+.03]),np.array([-3.27,.70,BZ+zu+.045]),np.array([-3.30,.455,BZ+zu+.045]),np.array([-3.34,.40,BZ+zu+.045])]; pipe(K,wa,.0215,BLACK,20,.07); wb=[o(0,-.135,zl),o(0,-.52,zl),np.array([-3.10,1.38,BZ+.44]),np.array([-3.30,1.05,BZ+.40]),np.array([-3.30,.455,BZ+.40]),np.array([-3.34,.40,BZ+.40])]; pipe(K,wb,.0215,BLACK,20,.06)
    flange(K,o(0,-.33,zu+.0045),Y,.0215); flange(K,o(0,-.30,zl),Y,.0215); flange(K,np.array([-3.30,.80,BZ+.40]),Y,.0215)
    cp=np.array([-3.30,.93,BZ+.40]); lath(K,cp,-Z,[(.016,.013),(.030,.013),(.034,.009),(.060,.009),(.060,.0055),(.085,.0055)],18,BRASS,.0008); K.box(cp+[0,0,-.046],(.012,.050,.007),None,.0012,BRASS)
    drum(K,dr,(-3.30,.445,BZ+zu+.045),(-3.30,.445,BZ+.40))
    P=PK({0:'rough_wood'}); [P.bar(*((dr+np.array([-.36,s*.19,-.40+.16*i]),dr+np.array([.36,s*.19,-.40+.16*i])) if i%2==0 else (dr+np.array([s*.19,-.36,-.40+.16*i]),dr+np.array([s*.19,.36,-.40+.16*i]))),.225,.157,(0,0,1),0,bev=.010,seg=.12,rough=.004,bow=.004,cr=.55) for i in range(3) for s in(-1,1)]; puk(c,'sleepers',P,[W])
    # exhaust: flange, pipe wound with cloth, through the wall
    lath(K,o(-.120,0,.972),-X,[(0,.046),(.010,.046),(.012,.028),(.030,.027)],28,RUST,.002); [bolt(K,o(-.130,s*.036,.972),-X,.005,RUST,stud=.008) for s in(-1,1)]; P=way([o(-.145,0,.972),(-3.42,EXY,BZ+.972),(-3.42,EXY,EXZ),(-3.86,EXY,EXZ)],.085,9); K.tube(even(P,.012),.0265,22,RUST); K.mark(cav=.5); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; Q=even(P,.01); wrap(K,Q[6:int(len(Q)*.70)],.0325); lath(K,(-3.735,EXY,EXZ),-X,[(-.012,.0275),(-.012,.034),(0,.036),(.002,.092),(.006,.094),(.010,.094)],40,RUST,.0015); K.box((-3.60,EXY,2.60),(.36,.030,.005),None,.001,BLACK); lath(K,(-3.42,EXY,2.588),Z,[(0,.036),(0,.040),(.024,.040),(.024,.036)],24,BLACK,.0008)
    # tank on two brackets, tap with a glass bowl, pipe of copper with a loop
    tx,ty,tz=TANK; rt=.150; L=.29; lath(K,(tx,ty-L,tz),Y,[(-.028,0),(-.026,.05),(-.016,.10),(0,rt-.012),(.004,rt+.0015),(.016,rt+.0015),(.018,rt),(2*L-.018,rt),(2*L-.016,rt+.0015),(2*L-.004,rt+.0015),(2*L,rt-.012),(2*L+.016,.10),(2*L+.026,.05),(2*L+.028,0)],64,GREEN,.0015,.8)
    for y in(ty-.18,ty+.18):
        K.box((-3.785,y,tz-.12),(.008,.045,.46),None,.0015,BLACK); K.box((-3.60,y,tz-rt-.010),(.37,.045,.008),None,.0015,BLACK); a,b=np.array([-3.775,y,tz-.34]),np.array([-3.45,y,tz-rt-.016]); K.box((a+b)/2,(np.linalg.norm(b-a),.008,.032),roty(-math.atan2(b[2]-a[2],b[0]-a[0])),.0012,BLACK); t=np.linspace(math.radians(-90),math.radians(270),49)[:-1]; ring=np.stack([tx+(rt+.0022)*np.cos(t),0*t+y,tz+(rt+.0022)*np.sin(t)],1); K.sweep([(-.014,-.0012),(.014,-.0012),(.014,.0012),(-.014,.0012)],[(p,Y,unit(p-[tx,y,tz])) for p in np.concatenate([ring,ring[:1]])],BLACK); [bolt(K,(-3.780,y,z),X,.006) for z in(tz+.07,tz-.31)]
    lath(K,(tx+.02,ty-.10,tz+rt-.004),Z,[(0,.030),(.010,.030),(.014,.026),(.014,.034),(.034,.034),(.038,.030),(.038,0)],24,BRASS,.0015,.95); K.tube(way([(tx,ty+.12,tz+rt-.004),(tx,ty+.12,tz+rt+.05),(tx+.045,ty+.12,tz+rt+.05),(tx+.045,ty+.12,tz+rt+.02)],.016),.006,12,COPPER)
    gx=tx+rt+.016; [lath(K,(tx+rt*.86,ty+.225,tz+z),X,[(0,.013),(.018,.012),(.040,.012),(.040,0)],16,BRASS,.001) for z in(-.085,.085)]; K.cyl((gx+.004,ty+.225,tz-.085),(gx+.004,ty+.225,tz+.085),.0062,14,m=RUBBER); [lath(K,(gx+.004,ty+.225,tz+z),Z*s,[(0,.0085),(.012,.0085),(.012,.0062)],16,BRASS,.0006) for z,s in((-.080,1),(.080,-1))]
    ax,ay,az=TAP; lath(K,(ax,ay,tz-rt+.004),-Z,[(0,.018),(.008,.018),(.010,.0125),(.024,.0125),(.024,.0095)],6,BRASS,.0008); lath(K,(ax,ay,tz-rt-.018),-Z,[(0,.0095),(tz-rt-.018-az,.0095)],18,BRASS,.0005); lath(K,(ax-.016,ay,az),X,[(-.006,0),(-.006,.010),(0,.0125),(.024,.0125),(.032,.0085),(.036,.0085),(.036,0)],24,BRASS,.0010); lath(K,(ax,ay,az-.010),-Z,[(0,.0095),(.020,.0095),(.024,.014),(.030,.0275),(.036,.0290),(.043,.0290),(.043,.0240)],30,BRASS,.0010); lath(K,(ax,ay,az-.106),-Z,[(-.004,.0),(-.004,.0135),(.003,.0135),(.006,.009),(.014,.009),(.014,0)],20,BRASS,.0008); K.tube(np.array([(ax-.030,ay,az-.040),(ax-.0335,ay,az-.075),(ax-.031,ay,az-.112),(ax,ay,az-.121),(ax+.031,ay,az-.112),(ax+.0335,ay,az-.075),(ax+.030,ay,az-.040)]),.0016,8,STEEL)
    k=28; t=np.arange(k)*2*np.pi/k; pr=[(-.052,.0238),(-.058,.0265),(-.092,.0262),(-.100,.0215),(-.1035,.012),(-.1040,0.)]; v=np.concatenate([np.stack([ax+r*np.cos(t),ay+r*np.sin(t),0*t+az+h],1) for h,r in pr]); a_,b_=divmod(np.arange(5*k),k); emit(c,'bowl',v,np.stack([a_*k+b_,(a_+1)*k+b_,(a_+1)*k+(b_+1)%k,a_*k+(b_+1)%k],1),[glass],crease=180); lath(K,(ax,ay,az-.103),Z,[(0,0),(0,.020),(.007,.0245),(.016,.0252),(.016,0)],24,RUBBER,.0006)
    xw=-3.742; zw=2.045; co=way([(ax-.008,ay+.012,az-.030),(ax-.008,ay+.060,az-.030),(ax-.008,ay+.060,zw+.010),(xw,ay+.060,zw+.010),(xw,ay+.16,zw+.002),(xw,2.128,zw+.004),(-3.520,2.134,zw+.030),(-3.300,2.128,zw+.060)],.030,8); t=np.linspace(0,2*math.pi,34); lo=np.stack([-3.300+.034*np.sin(t),2.128-.0095*t/6.283,zw+.094-.034*np.cos(t)],1); cu=curve([(-3.29,2.1185,zw+.0605),(-3.215,2.117,zw+.076),(BX-.055-.030,BY_+cy+.012,BZ+.866)],.010); K.tube(np.concatenate([even(co,.012),lo[1:],cu[1:]]),.0040,10,COPPER); [clip(K,(xw,q,zw+.003),d=(0,1,0),r=.0040) for q in(1.13,1.52,1.95)]; K.mark(cav=.6); lath(K,(ax-.008,ay+.006,az-.030),(0,1,.0),[(0,.0065),(.016,.0065),(.016,.004)],6,BRASS,.0005)
    # belt, dynamo on its rails
    B2=belt_line(); X0=np.stack([np.full(len(B2),FX),B2[:,0],B2[:,1]],1); T=np.roll(X0,-1,0)-np.roll(X0,1,0); T/=np.linalg.norm(T,axis=1,keepdims=True); up=np.cross(T,X); w=.0385; v=np.concatenate([X0+X*a+up*b for a,b in((-w,-.0026),(w,-.0026),(w+.0006,0),(w,.0026),(-w,.0026),(-w-.0006,0))]); n=len(X0); i=np.arange(n); f=np.concatenate([np.stack([j*n+i,j*n+(i+1)%n,((j+1)%6)*n+(i+1)%n,((j+1)%6)*n+i],1) for j in range(6)]); emit(c,'belt',v,f,[leather],None,None,dict(a=np.full(6*n,.37),cav=np.repeat([.60,.60,.95,.60,.60,.95],n),wet=np.full(6*n,.10)),crease=30)
    dynamo(K,X,Y,Z)
    board(K,c,X,Y,Z,pics,glass)
    # choke: iron plate on the wall, cable to the carburettor
    hx,hy,hz=CHOKE; K.box((hx-.004,hy,hz),(.006,.135,.200),None,.0015,BLACK); [lath(K,(hx-.10,hy+a*.052,hz+b*.085),X,[(0,.008),(.096,.008)],14,STEEL,.0005) for a in(-1,1) for b in(-1,1)]; [bolt(K,(hx-.001,hy+a*.052,hz+b*.085),X,.0045,g=.3*a+b) for a in(-1,1) for b in(-1,1)]; lath(K,(hx-.001,hy,hz),X,[(0,.016),(.005,.016),(.008,.0105),(.013,.0105),(.013,.0045)],6,BRASS,.0008); K.tube(curve([(hx-.008,hy,hz),(hx-.050,hy,hz),(hx-.066,hy-.05,hz-.03),(hx-.050,hy-.22,hz-.17),(-3.62,2.42,1.87),(-3.40,2.26,1.96),(-3.18,2.21,2.08),(BX+.028,BY_+cy+.045,BZ+.862),(BX+.040,BY_+cy+.020,BZ+.880)],.014),.0036,10,RUBBER); K.mark(cav=.62)
    mkm(c,'engine',K,M,grease=lambda p:float(np.clip(1.15-abs(p[1]-BY_)/.36-max(p[2]-BZ,0)/.42,0,.85))*(p[0]<-2.5)*(abs(p[0]-BX)<.33))
    # bracket in which the shaft of the crank runs
    cx=-2.533; cast(K,(cx,BY_,BZ),[(0,.075,.27,.012),(.011,.075,.27,.012),(.014,.062,.255,.010)],GREEN,.002); [bolt(K,(cx,BY_+s*.110,BZ+.013),Z,.0062,STEEL,stud=.012) for s in(-1,1)]; lath(K,(cx,BY_,CZ),X,[(-.017,.0155),(-.017,.0265),(.017,.0265),(.017,.0155)],32,GREEN,.002,.85,wet=lambda p:.8); lath(K,(cx,BY_,CZ+.0255),Z,[(0,.006),(.006,.006),(.008,.0085),(.016,.0085),(.018,0)],14,BRASS,.0006)
    for s in(-1,1): p0,p1=np.array([cx,BY_+s*.095,BZ+.012]),np.array([cx,BY_+s*.012,CZ-.022]); d=unit(p1-p0); q=np.cross(X,d); cast(K,p0,[(0,.034,.012,.003),(np.linalg.norm(p1-p0),.026,.012,.003)],GREEN,.0015,q=3,ax=np.stack([q,X*np.sign(np.linalg.det(np.stack([q,X,d],1))),d],1))
    K.box((cx,BY_,BZ+.235),(.010,.125,.030),None,.0015,GREEN)
    # its base of concrete, black with oil
    v,f,e=rough_box((-3.86,.52,.90),(-2.44,3.44,BZ)); oil=np.array([float(np.clip(1.25-math.hypot((p[0]+3.02)/.52,(p[1]-1.95)/.62),0,1))+.7*float(np.clip(1.-math.hypot((p[0]+3.0)/.30,(p[1]-3.0)/.28),0,1)) for p in v]); emit(c,'base',v,f,[base],None,None,dict(a=0*e,sid=0*e+.5,cav=.5-.35*e,wet=np.clip(oil,0,1)),crease=60)
def drum(K,o,p1,p2):
    """the old oil drum with the cooling water, on a pile of sleepers"""
    x,y,z=o; r=.285; h=.86; P=[(.006,0),(.006,r-.004),(0,r+.004),(.010,r+.005),(.014,r)]
    for q in(.285,.575): P+=[(q-.022,r),(q-.010,r+.0085),(q,r+.011),(q+.010,r+.0085),(q+.022,r)]
    P+=[(h-.016,r),(h-.010,r+.005),(h-.002,r+.006),(h,r+.002),(h-.004,r-.003),(h-.05,r-.004),(.70*h,r-.004)]; lath(K,(x,y,z),(0,0,1),P,72,DRUMP,.002,.7); lath(K,(x,y,z),(0,0,1),[(h-.075,r-.003),(h-.075,0)],48,RUBBER,.0005,wet=1.)
    for p in(p1,p2):
        d=unit([p[0]-x,p[1]-y,0]); q=np.array([x,y,0])+d*(r-.004); lath(K,(q[0],q[1],p[2]),d,[(0,.040),(.010,.040),(.012,.030),(.024,.030),(.024,.0215)],26,BLACK,.0015); ring_of(K,(q[0]+d[0]*.010,q[1]+d[1]*.010,p[2]),d,.034,4,.0035,washer=False)
def dynamo(K,X,Y,Z):
    o=lambda x,y,z:np.array([x,DY+y,z]); x0,x1=-3.312,-2.837; mid=(x0+x1)/2; r=.128
    for x in(mid-.095,mid+.095):                                                    # rails with a screw to tighten the belt
        cast(K,o(x,0,BZ),[(0,.060,.46,.008),(.010,.060,.46,.008),(.013,.044,.45,.006),(.036,.044,.45,.006)],BLACK,.002); K.cyl(o(x,.145,BZ+.050),o(x,.232,BZ+.050),.0062,14,m=STEEL); K.box(o(x,.215,BZ+.045),(.030,.014,.034),None,.002,BLACK); bolt(K,o(x,.232,BZ+.050),Y,.0062,washer=False); [bolt(K,o(x,s*.205,BZ+.013),Z,.006) for s in(-1,)]
        [bolt(K,o(x,s*.100,BZ+.054),Z,.007,stud=.010) for s in(-1,1)]
    cast(K,o(mid,0,BZ+.036),[(0,.275,.255,.012),(.016,.275,.255,.012),(.019,.255,.18,.012),(.055,.235,.125,.012),(.085,.225,.115,.012)],GREEN,.003)
    lath(K,o(x0,0,DZ),X,[(0,0),(0,.030),(.004,.050),(.010,.052),(.014,r-.040),(.030,r-.010),(.046,r),(.090,r),(.092,r+.006),(.383,r+.006),(.385,r),(.420,r),(.440,r-.014),(.452,r-.045),(.456,.050),(.468,.046),(.475,.030),(.475,.014)],72,GREEN,.003,.75)
    lath(K,o(x0+.050,0,DZ),X,[(0,r+.0005),(0,r+.0025),(.038,r+.0025),(.038,r+.0005)],64,BLACK,.0006); K.box(o(x0+.069,-.075,DZ+.118),(.030,.030,.014),rotx(.55),.002,STEEL); K.cyl(o(x0+.069,-.110,DZ+.100),o(x0+.069,-.045,DZ+.140),.0035,10,m=STEEL)                 # band over the brushes
    for i in range(12): t=i*math.pi/6+.2; d=np.array([0,math.cos(t),math.sin(t)]); lath(K,o(x1-.030,0,DZ)+d*(r-.030),unit(X*.82+d*.57),[(0,.0125),(.0035,.0125),(.0035,.0088),(.001,.0082),(.001,0)],14,GREEN,.0006); lath(K,o(x1-.030,0,DZ)+d*(r-.030),unit(X*.82+d*.57),[(.0012,.0084),(.0013,0)],14,RUBBER,.0003)
    for s in(0,1): ring_of(K,o(x0+.028 if s==0 else x1-.017,0,DZ),-X if s==0 else X,r-.018,4,.0048,g0=.78)
    K.cyl(o(x1,0,DZ),o(FX-.030,0,DZ),.0125,24,m=STEEL); K.mark(cav=.8); lath(K,o(mid+.07,0,DZ+r+.004),Z,[(0,.016),(.006,.016),(.010,.009),(.014,.008)],18,STEEL,.0008); t=np.linspace(0,6.283,25)[:-1]; K.tube(o(mid+.07,0,DZ+r+.036)+np.stack([.020*np.cos(t),0*t,.020*np.sin(t)],1),.0062,12,STEEL,close=True)
    cast(K,o(mid-.055,.0,DZ+r-.004),[(0,.110,.090,.012),(.040,.110,.090,.012),(.042,.116,.096,.012),(.052,.116,.096,.012),(.055,.110,.090,.012)],GREEN,.002); [bolt(K,o(mid-.055+a*.046,b*.036,DZ+r+.051),Z,.003,washer=False) for a in(-1,1) for b in(-1,1)]
    a=o(mid-.055,.046,DZ+r+.020); lath(K,a,Y,[(0,.015),(.012,.015),(.012,.0115)],6,BRASS,.0006); pipe(K,[a+[0,.008,0],a+[0,.150,0],(-3.700,DY+.20,DZ+r+.020),(-3.700,DY+.20,BOARD[2]-.330)],.0105,BLACK,16,.055); [clip(K,(-3.700,DY+.20,z)) for z in(1.72,1.88)]
def clip(K,p,d=(0,0,1),n=(1,0,0),r=.0105,m=STEEL,gap=.012):
    """a saddle that holds a pipe or cable on the wall"""
    p=np.asarray(p,float); d,n=unit(d),unit(n); s=np.cross(d,n); t=np.linspace(0,math.pi,11); P=[p+s*(r+.018)-n*r,p+s*(r+.0012)-n*r]+[p+s*(r+.0012)*math.cos(x)+n*(r+.0012)*math.sin(x) for x in t]+[p-s*(r+.0012)-n*r,p-s*(r+.018)-n*r]; F=[]
    for i,q in enumerate(P): a=P[max(i-1,0)]; b=P[min(i+1,len(P)-1)]; F.append((q,d,unit(np.cross(d,unit(b-a)))))
    K.sweep([(-.007,-.0008),(.007,-.0008),(.007,.0008),(-.007,.0008)],F,m); K.mark(cav=.65); [bolt(K,p+s*(r+.012)*q-n*(r-.0008),n,.0025,m,washer=False) for q in(-1,1)]
def board(K,c,X,Y,Z,pics,glass):
    """the slate with volt meter, ampere meter, switch and fuses"""
    x,y,z=BOARD; w,h=.60,.70; o=lambda a,b,d=0.:np.array([x+d,y+a,z+b])
    v,f,e=rough_box((x-.024,y-w/2,z-h/2),(x,y+w/2,z+h/2),.12,.0035,.0004,.004); K.add(v,f,SLATE,.4); K.mark(cav=.5+.3*e)
    for s in(-1,1): K.box(o(s*.245,0,-.041),(.034,.005,h+.10),None,.0008,BLACK); K.box(o(s*.245+s*.017,0,-.045),(.040,.005,h+.10),None,.0008,BLACK); [K.box(o(s*.245,b,-.085),(.115,.034,.005),None,.0008,BLACK) for b in(-.30,.30)]; [bolt(K,o(s*.245,b,0),X,.0055,BRASS,stud=.004) for b in(-.305,.305)]
    for s,k in((-1,0),(1,1)):                                                        # the two instruments
        p=o(s*.150,.190); lath(K,p,X,[(0,.078),(.004,.078),(.008,.071),(.040,.069),(.046,.0715),(.050,.0675),(.050,.0625),(.0405,.0615)],64,RUBBER,.0022,.85); lath(K,p+X*.0385,X,[(0,.0640),(.0105,.0640),(.0135,.0610),(.0125,.0585),(.0,.0585)],64,BRASS,.0008,.9); disc(c,'dial%d'%k,p+X*.0395,X,Z,.0585,pics['dials'],(.0+.5*k,.5,.5+.5*k,1.)); pane(c,'glass%d'%k,p+X*.0480,X,.0590,glass); [bolt(K,p+Y*.0735*math.cos(t)+Z*.0735*math.sin(t),X,.0022,BRASS,washer=False) for t in(.78,2.36,3.93,5.5)]; [K.tube(curve([p+[-.03,q,-.02],p+[-.05,q,-.05],p+[-.05,q*2,-.16]],.02),.003,8,RUBBER) for q in(-.02,.02)]
    p=o(0,.235); lath(K,p,X,[(0,.024),(.006,.024),(.008,.018),(.022,.017),(.024,.0145)],30,CHINA,.0012)                                  # socket of the little lamp (its bulb: st_boathouse_props.py)
    # switch with two knives and a handle
    q=lambda a,b,d:o(a-.02,b-.015,d)
    for s in(-1,1):
        a=s*.036; [K.box(q(a,b,.004),(.008,.026,.046),None,.0012,BRASS) for b in(-.085,.085)]; [K.box(q(a+t*.0062,-.085,.024),(.034,.0028,.022),None,.0008,COPPER) for t in(-1,1)]; [K.box(q(a+t*.0052,.088,.022),(.030,.0022,.030),None,.0008,COPPER) for t in(-1,1)]; K.box(q(a,.008,.030),(.018,.0052,.205),None,.0010,COPPER); K.mark(cav=.85); K.cyl(q(a-.012,-.085,.028),q(a+.012,-.085,.028),.0042,12,m=STEEL); [bolt(K,q(a,b,.008),X,.0035,BRASS,washer=False) for b in(-.100,.100)]
    K.box(q(0,.108,.030),(.022,.100,.014),None,.003,RUBBER); lath(K,q(0,.108,.041),X,[(0,.008),(.010,.0075),(.016,.013),(.040,.0145),(.052,.011),(.056,0)],24,RUBBER,.002,.9)
    for i in range(4):                                                               # fuses of porcelain
        p=o(-.205+i*.082,-.225); cast(K,p,[(0,.058,.076,.012),(.012,.058,.076,.012),(.020,.050,.066,.014)],CHINA,.002,ax=np.stack([Y,Z,X],1)); lath(K,p+X*.018,X,[(0,.0205),(.012,.0205),(.014,.0185),(.030,.0175),(.036,.014),(.038,.008),(.036,.007),(.036,0)],28,CHINA,.0012); [bolt(K,p+Z*s*.031+X*.012,X,.0026,BRASS,washer=False) for s in(-1,1)]
    p=o(.190,-.165); lath(K,p,X,[(0,.052),(.004,.052),(.006,.049)],48,RUBBER,.0008); [lath(K,p+Y*.062*math.cos(t)+Z*.062*math.sin(t),X,[(0,.0052),(.004,.0052),(.0052,.0035),(.0055,0)],14,BRASS,.0006,.95) for t in np.linspace(math.radians(215),math.radians(-35),13)]; lath(K,p+X*.006,X,[(0,.012),(.012,.012),(.014,.034),(.030,.034),(.034,.028),(.036,.0)],20,RUBBER,.002,.9); K.box(p+X*.010+unit(Y*-.5+Z*.85)*.036,(.0035,.058,.009),rotx(math.atan2(.85,-.5)),.0006,COPPER)
    for i,(a,t) in enumerate(((-.20,.0),(-.12,.015),(.08,.0))): pipe(K,[o(a,.30,-.070),o(a,.42,-.090),(-3.775,y+a,z+.52),(-3.775,y+a,4.36)],.0095,BLACK,14,.04); [clip(K,(-3.775,y+a,q),r=.0095) for q in(2.95,3.33)]
