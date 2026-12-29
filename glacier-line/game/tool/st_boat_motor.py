"""the outboard motor (about 1965, eight horse powers, of no maker), in three pieces that move: what is screwed to the transom, the motor that turns on the pin of the steering, the screw.
Zero of clamp and motor: the pin of the steering, z = 0 at the height of the boat's keel, +y to the bow. Zero of the screw: its own middle, it turns around y"""
from st_boat_hull import *
from st_things_shape import chain,link
def loft(K,X,m,a=None,c=.5,w=0.,ends=(True,True),uv=1.):
    """rings of points (rows, around) closed around: exact normals, no seam to be seen; ends closed flat"""
    X=np.asarray(X,float); r,k=X.shape[:2]; du=np.roll(X,-1,1)-np.roll(X,1,1); dv=np.gradient(X,axis=0); N=unit(np.cross(du,dv)); cen=X.mean(1,keepdims=True); s=np.sign(((X-cen)*N).sum(-1).mean()); N=N*s; X2=np.concatenate([X,X[:,:1]],1); N2=np.concatenate([N,N[:,:1]],1); a=K.g.random() if a is None else a
    c=np.concatenate([c,c[:,:1]],1) if np.ndim(c)==2 else c; w=np.concatenate([w,w[:,:1]],1) if np.ndim(w)==2 else w; K.grid(X2,None,m,a,c,w,n=N2.reshape(-1,3))
    for e,d in((0,-1),(-1,1)):
        if not ends[e]: continue
        p=X[e]; q=p.mean(0); n=unit(q-X[1 if e==0 else -2].mean(0)); i=np.arange(k); K.add(np.concatenate([p,[q]]),np.stack([i,(i+1)%k,np.full(k,k)],1),n,None,m,a,.5,0.)
def egg(cx,cy,z,wx,wy,n=3.,k=64,front=1.,rear=1.):
    """a ring: superellipse with half axes wx, wy; front, rear: how square it is there"""
    t=np.linspace(0,2*np.pi,k+1)[:-1]; c,s=np.cos(t),np.sin(t); e=2./n; return np.stack([cx+wx*np.sign(c)*np.abs(c)**e,cy+wy*np.sign(s)*np.abs(s)**e,np.full(k,z)],1)
def hood_shell(z): 
    """half width, half length, middle of the hood at the height z"""
    q=np.clip((z-.715)/.305,0,1); return float(np.interp(q,[0,.12,.45,.72,.88,1],[.118,.124,.127,.121,.106,.070])),float(np.interp(q,[0,.12,.45,.72,.88,1],[.176,.183,.186,.177,.158,.112])),-.055+.0*q
def hood(K):
    m=I; Z=np.r_[.715,.718,.724,.740,.760,.780,.800,.820,.832,.836,.842,.846,.870,.895,.920,.940,.958,.974,.988,1.000,1.009,1.015,1.019,1.021]; g=np.random.default_rng(6); R=[]; C=[]; k=96
    dent=[(g.uniform(0,2*np.pi),g.uniform(.76,.96),g.uniform(.02,.045),g.uniform(.0015,.0045)) for _ in range(9)]
    for i,z in enumerate(Z):
        a,b,c=hood_shell(min(z,1.0)); s=1.
        if z>1.0: s=math.sqrt(max(1-((z-1.0)/.0215)**2,.0)); 
        x=egg(0,c,z,a*(1. if z<=1. else .35+.65*s),b*(1. if z<=1. else .35+.65*s),3.1,k); t=np.arange(k)*2*np.pi/k; o=np.zeros(k)
        if .834<=z<=.844: o-=.0028                                                          # a groove pressed all around
        for q,h,r,d in dent: o-=d*np.exp(-((np.angle(np.exp(1j*(t-q)))*.15/r)**2+((z-h)/r)**2))
        n=x-[0,c,z]; n=n/np.linalg.norm(n,axis=1,keepdims=True); R.append(x+n*o[:,None]); C.append(np.full(k,.92 if z in(.715,.718) or .99<z<1.012 else .1 if .834<=z<=.844 else .5))
    loft(K,R,m.hood,.5,np.array(C),0.,(False,True))
    # the rubber on which it sits, the cast tray under it
    r=egg(0,-.055,.7135,.1165,.1745,3.1,k); K.tube(r,.0045,8,m.rubber,close=True); T=[]
    for z,f in((.640,.42),(.648,.50),(.664,.74),(.684,.95),(.690,1.0),(.706,1.0),(.710,.985)): T.append(egg(0,-.055-.02*(1-f),z,.120*f,.178*f,3.1,k))
    loft(K,T,m.cast,.3,np.array([[.5]*k,[.5]*k,[.4]*k,[.4]*k,[.9]*k,[.9]*k,[.6]*k]),0.,(True,True))
    f=lambda ang,z:(lambda x,c:x[int(round(ang/360*k))%k])(egg(0,-.055,z,*hood_shell(z)[:2],3.1,k),0)
    # starter: a cast lid on the top with louvres, its nozzle at the front
    K.lathe((0,-.045,1.012),(0,0,1),[(0,.088),(.012,.087),(.022,.080),(.031,.060),(.0345,.035),(.0345,0)],48,m.cast,.004,c=[.3,.9,.7,.7,.6,.5]); [K.box((.066*math.cos(t),-.045+.066*math.sin(t),1.0345),(.026,.0055,.006),rot((0,0,1),math.degrees(t))@rot((0,1,0),24),r=.002,m=m.black) for t in np.linspace(0,2*np.pi,19)[:-1]]; K.lathe((0,-.045,1.046),(0,0,1),[(0,.017),(.003,.016),(.004,0)],20,m.steel,.001); K.many([(.079*math.cos(t),-.045+.079*math.sin(t),1.033) for t in(.5,2.6,4.7)],(0,0,1),screw(.006,m.steel))
    K.lathe((0,.118,.800),(0,1,0),[(0,.030),(.010,.029),(.016,.024),(.024,.0135),(.026,.0085),(.012,.0060),(.012,0)],28,m.cast,.0015); K.many([(.022*math.cos(t),.129,.800+.022*math.sin(t)) for t in(.8,2.35,3.9,5.5)],(0,1,0),screw(.0034,m.steel))
    # choke, stop, latches, handle to carry it, cap of the tank, cooling slits
    K.lathe((-.062,.120,.775),(0,1,0),[(0,.010),(.004,.010),(.006,.0045),(.022,.0045),(.022,.012),(.026,.0135),(.036,.0125),(.038,0)],20,m.black,.0012); K.lathe((.062,.120,.775),(0,1,0),[(0,.0125),(.005,.0120),(.006,.009),(.014,.0088),(.016,0)],20,m.knob,.0012)
    for s in(1,-1):
        x=.121*s; K.box((x+.005*s,-.055,.722),(.006,.030,.050),r=.0025,m=m.chrome); K.tube([(x+.009*s,-.070,.708),(x+.013*s,-.070,.735),(x+.013*s,-.040,.735),(x+.009*s,-.040,.708)],.0020,8,m.steel)
        for j in range(6): z=.862+.0125*j; a,b,_=hood_shell(z); K.push(rot((0,1,0),-s*30),(s*(a+.0006),-.105,z)); K.box((0,0,0),(.0065,.085,.0022),r=.0010,m=m.hood,a=.5); K.pop(); K.box((s*(a-.0005),-.105,z-.0045),(.002,.082,.0035),r=.0005,m=m.black)
    K.tube(bend([(.055,-.232,.752),(.055,-.268,.760),(-.055,-.268,.760),(-.055,-.232,.752)],.020,6),.0075,12,m.cast,c=.62)
    K.push(rot((1,0,0),16),(0,-.176,.988)); K.lathe((0,0,-.012),(0,0,1),[(0,.026),(.010,.026),(.013,.024),(.013,.030),(.027,.0295),(.030,.026),(.030,0)],30,m.alu,.0015); [K.box((.0296*math.cos(t),.0296*math.sin(t),.008),(.004,.0035,.012),rot((0,0,1),math.degrees(t)),r=.0012,m=m.alu) for t in np.linspace(0,2*np.pi,13)[:-1]]; K.lathe((0,0,.018),(0,0,1),[(0,.0032),(.003,.003),(.004,0)],10,m.black); K.pop()
    from st_things_shape import label
    a,_,_=hood_shell(.79); [label(K,'8 HP',.024,(s*(a+.0012),.030,.785),(0,s,0),(0,0,1),m.letterw,.0006) for s in(1,-1)]; label(K,'CHOKE',.0055,(-.062,.1315,.752),(-1,0,0),(0,0,1),m.letterw,.0004); label(K,'STOP',.0055,(.062,.1315,.752),(-1,0,0),(0,0,1),m.letterw,.0004)
def leg(K):
    m=I; k=40; S=[]
    for z,wx,fy,ry in((.655,.046,.040,.085),(.630,.040,.030,.075),(.590,.031,.020,.062),(.500,.027,.016,.056),(.300,.0255,.015,.056),(.120,.0245,.015,.058),(.060,.0235,.018,.062),(.020,.022,.022,.074),(-.020,.0205,.026,.080),(-.060,.019,.030,.080),(-.110,.019,.034,.078),(-.150,.022,.040,.075)):
        t=np.linspace(0,2*np.pi,k+1)[:-1]; c,s=np.cos(t),np.sin(t); y=np.where(s>0,fy*s,ry*s); S.append(np.stack([wx*c*np.where(s<0,1-.35*s*s,1),-.075+y,np.full(k,z)],1))
    P=np.array(S); q=np.linspace(0,len(P)-1,46); lo=np.floor(q).astype(int).clip(0,len(P)-2); f=(q-lo)[:,None,None]; f=f; X=P[lo]*(1-f)+P[lo+1]*f; loft(K,X,m.cast,.35,.5,0.,(False,False))
    # joints of the castings with their bolts
    for z,n in((.600,4),(.075,4)): j=int(np.argmin(np.abs(X[:,0,2]-z))); r=X[j]; c=r.mean(0); R=c+(r-c)*[1.22,1.16,1]; K.plate(R[:,:2],.012,(0,0,z-.006),(1,0,0),(0,1,0),r=.002,m=m.cast,h=9.); K.many([(c[0]+dx*(.026),c[1]+dy*.040,z-.0065) for dx in(-1,1) for dy in(-1,1)],(0,0,-1),bolt_(m.steel))
    # the plate over the screw, torpedo with the gears, fin, zinc
    t=np.linspace(0,np.pi,15); o=np.r_[[(.030,.000)],[(.030+.056*ss(q,0,1),-.045-.21*q) for q in np.linspace(.1,1,7)],np.c_[.086*np.cos(t),-.262-.030*np.sin(t)][1:-1],[(-.030-.056*ss(q,0,1),-.045-.21*q) for q in np.linspace(1,.1,7)],[(-.030,.000)]]; o=np.array(o); o=o if area(o)>0 else o[::-1]; K.plate(o,.0075,(0,0,-.012),(1,0,0),(0,1,0),r=.0025,cr=.012,m=m.cast)
    K.lathe((0,.000,-.180),(0,-1,0),[(0,0),(.004,.010),(.018,.0225),(.045,.0305),(.080,.0335),(.120,.0335),(.150,.0300),(.158,.0275),(.158,0)],30,m.cast,.002); K.plate([(-.150,-.02),(-.155,-.075),(-.130,-.118),(-.095,-.125),(-.060,-.085),(-.035,-.02)],.007,(-.0035,0,-.185),(0,1,0),(0,0,1),r=.0025,cr=.012,m=m.cast); K.box((0,-.225,-.022),(.012,.040,.022),r=.003,m=m.zinc); K.many([(s*.0335,-.085,-.180) for s in(1,-1)],(0,0,-1),screw(.004,m.steel))
    for s in(1,-1):
        for j in range(5): K.box((s*.0212,-.070-.004*j,-.060-.011*j),(.004,.030,.0045),r=.0012,m=m.black)
    # cooling water comes out at the back, a wet line under it
    K.lathe((0,-.128,.420),(0,-1,0),[(0,.0100),(.006,.0095),(.012,.0062),(.016,.0058),(.016,.0036),(.006,.0034),(.006,0)],18,m.alu,.001); K.box((0,-.1335,.300),(.010,.0012,.20),r=.0004,m=m.oil)
    # arms to the pin
    for z in(.600,.345):
        K.plate([(-.020,-.060),(.020,-.060),(.024,-.010),(.0285,.006),(.020,.024),(0,.0305),(-.020,.024),(-.0285,.006),(-.024,-.010)],.030,(0,0,z-.015 if z>.5 else z-.028),(1,0,0),(0,1,0),r=.004,cr=.008,m=m.cast); K.lathe((0,0,z+.015 if z>.5 else z-.028),(0,0,1 if z>.5 else -1),[(0,.013),(.008,.013),(.009,.008),(.013,.007),(.014,0)],6 if z<.5 else 20,m.steel,.001)
    K.cyl((0,0,.32),(0,0,.60),.011,16,m=m.steel)
def bolt_(m):
    k=MK(1); k.lathe((0,0,0),(0,0,1),[(0,.0052),(.004,.0050),(.0045,0)],6,m,.0006); return k
def tiller(K):
    """root at the tray, pipe of iron, grip of rubber, and a grey plastic pipe with tape around that makes it longer. The hand is at GRIP"""
    m=I; a,b=np.array(ROOT),np.array(GRIP); d=unit(b-a); at=lambda s:a+d*s; L=float(np.linalg.norm(b-a)); K.push(None,(0,0,0)); K.box(a-d*.02+[0,0,-.004],(.036,.075,.036),r=.008,m=m.cast,seg=2); K.cyl(a+[-.024,.005,0],a+[.024,.005,0],.0125,20,m=m.steel); K.pop()
    K.cyl(at(.0),at(.40),.0125,20,m=m.steel); K.lathe(at(.20),d,[(0,.0128),(.004,.0175),(.115,.0180),(.120,.0165),(.120,.0128)],24,m.rubber,.002); [K.tube([at(.215+.0105*j)+(np.cross(d,[0,0,1.])*math.cos(t)+np.cross(d,np.cross(d,[0,0,1.]))*math.sin(t))*.0180 for t in np.linspace(0,2*np.pi,19)[:-1]],.0014,6,m.rubber,close=True) for j in range(9)]
    g=np.random.default_rng(3); K.lathe(at(.285),d,[(0,.0200),(.001,.0228),(L+.060-.285,.0228),(L+.060-.285,.0195),(L+.030-.285,.0190),(L+.030-.285,0)],26,m.pipe,.001,c=[.5,.9,.6,.9,.2,.1],w=lambda v:.8*np.exp(-((((v-b)@d)/.06)**2)))
    u=unit(np.cross(d,[0,0,1.])); v=np.cross(d,u)                                          # tape, wound over and over, with an end that has come loose
    for s0,s1,r0 in((.262,.345,.0205),(.405,.452,.0232)):
        n=int((s1-s0)/.0135)
        for j in range(n): s=s0+j*.0135; r=r0+(.0026 if s>.283 and s0<.3 else 0)+g.uniform(0,.0007); q=g.normal(0,.0008); K.lathe(at(s+q),unit(d+u*g.normal(0,.05)+v*g.normal(0,.05)),[(0,r-.0012),(.0006,r),(.0180,r+.0003),(.0186,r-.0012)],24,m.tape,.0004)
    p=at(.452); E=np.array([p-u*.0+v*.0245*q for q in(1,)])[0]; K.sweep(rect(.017,.0006,.0002),np.array([E,E+[.004,.0,-.010],E+[.010,.003,-.020],E+[.013,.004,-.032]]),d,m.tape,cap=None)
ROOT=(.062,.108,.690); GRIP=(.100,.840,.785)
def clamp():
    """what is screwed to the boat and does not turn"""
    K=MK(52); m=I
    for s in(1,-1):
        P=[(-.012,.350),(.016,.350),(.0205,.420),(.0205,.6525),(.0965,.6525),(.0965,.500),(.128,.500),(.140,.530),(.140,.655),(.120,.688),(.010,.688),(-.012,.660)]; P=np.array(P); P=P if area(P)>0 else P[::-1]; K.plate(P,.013,(s*.078-.0065,0,0),(0,1,0),(0,0,1),r=.003,cr=.012,m=m.cast)
        K.lathe((s*.078,.0975,.545),(0,1,0),[(0,0),(0,.0215),(.004,.0220),(.008,.0150),(.011,.0085),(.012,.0078),(.030,.0078)],24,m.steel,.0012); K.lathe((s*.078,.139,.545),(0,1,0),[(0,.0145),(.010,.014),(.011,.0078)],20,m.cast,.001)
        for j in range(16): K.lathe((s*.078,.151+j*.0026,.545),(0,1,0),[(0,.0066),(.0013,.0079),(.0026,.0066)],14,m.steel)
        q=np.array([s*.078,.200,.545]); K.lathe(q-[0,.010,0],(0,1,0),[(0,.0066),(0,.0095),(.020,.0095),(.021,0)],18,m.steel,.0012); e=rot((0,1,0),35 if s>0 else -62)@np.array([.047,0,0]); K.tube([q-e,q+e],.0046,10,m.steel); [K.lathe(q+e*f*1.0,f*e,[(-.004,0),(-.004,.0072),(.004,.0072),(.0055,0)],14,m.steel,.0015) for f in(1,-1)]
    K.cyl((-.0715,.006,.625),(.0715,.006,.625),.0105,18,m=m.steel); K.box((0,.010,.665),(.150,.022,.030),r=.005,m=m.cast); K.lathe((0,0,.352),(0,0,1),[(0,.0128),(0,.0205),(.012,.0215),(.200,.0205),(.212,.0225),(.228,.0225),(.228,.0128)],26,m.cast,.002); K.lathe((.021,0,.47),(1,0,0),[(0,.004),(.004,.0038),(.005,.0025),(.009,.0028),(.010,0)],10,m.steel)
    for z in(.40,.545): K.box((0,.006,z),(.144,.018,.040),r=.005,m=m.cast)
    a=np.array([-.052,.137,.655]); b=np.array([-.168,.0800,.520]); L=[a+[0,.004,-.004],a+[-.02,.012,-.07],a+[-.07,.010,-.115],b+[.012,.010,-.012],b]; chain(K,line(L,60),.0165,m=m.zinc,L=.0245,w=.0150,d=.0036,n=6,k=10); K.lathe(b-[0,.002,0],(0,1,0),[(-.002,.013),(.002,.013),(.003,.004),(.004,0)],16,m.zinc,.001); K.tube([b+np.array([.009*math.cos(t),.0045,.009*math.sin(t)]) for t in np.linspace(0,2*np.pi,19)[:-1]],.0026,8,m.zinc,close=True)
    return K
def motor():
    K=MK(51); hood(K); leg(K); tiller(K); m=I
    K.tube(line([(-.10,.105,.700),(-.125,.150,.690),(-.150,.190,.640)],14),.0045,8,m.rubber); K.lathe((-.10,.095,.700),(-.3,1,0),[(0,.010),(.012,.010),(.014,.007),(.020,.0065),(.020,0)],14,m.alu,.001)
    K.box((.128,-.02,.680),(.010,.030,.022),r=.003,m=m.cast); K.tube([(.134,-.02,.680),(.142,-.018,.700),(.146,-.006,.760)],.0045,10,m.steel); K.lathe((.146,-.006,.758),(0.03,.2,1),[(0,.005),(.004,.0105),(.016,.0125),(.024,.009),(.026,0)],18,m.black,.001)
    return K
def screw_():
    K=MK(53); m=I; k=28; P=.205; Rr=np.linspace(.020,.112,26); sgn=1.
    for b in range(3):
        X=[]
        for r in Rr:
            q=(r-.020)/.092; ch=.085*(math.sin(math.pi*(.17+.83*q)**.9)**.55 if q<.999 else .10)+.004; ch=ch*(1-.0*q); th=.0062*(1-q)+.0017; be=math.atan2(P,2*np.pi*max(r,.03)); t=np.linspace(0,2*np.pi,k+1)[:-1]; u=np.cos(t)*ch/2; v=np.sin(t)*th/2*np.sqrt(np.clip(1.02-np.cos(t)**2*.72,0,1))+.045*ch*(1-np.cos(t)**2); rake=.010*q; skew=-.16*q*q; ang=(u*math.cos(be)-v*math.sin(be))/max(r,.012)+skew; y=(u*math.sin(be)+v*math.cos(be))*sgn-rake; X.append(np.stack([r*np.cos(ang+b*2*np.pi/3),y,r*np.sin(ang+b*2*np.pi/3)],1))
        loft(K,X,m.alu,.2+.1*b,np.array([np.where(np.abs(np.cos(np.linspace(0,2*np.pi,k+1)[:-1]))>.96,1.,.55) if i<25 else np.ones(k) for i in range(26)]),0.,(False,True))
    K.lathe((0,.036,0),(0,-1,0),[(0,.012),(0,.0265),(.004,.0275),(.050,.0270),(.070,.0225),(.074,.018),(.074,.0)],30,m.alu,.0015); K.lathe((0,-.036,0),(0,-1,0),[(0,.0145),(.010,.0140),(.022,.0085),(.026,0)],6,m.steel,.0012); K.tube([(-.014,-.050,0),(.014,-.050,0)],.0016,6,m.steel); return K
MODELS=dict(boat_clamp=clamp,boat_motor=motor,boat_screw=screw_)
