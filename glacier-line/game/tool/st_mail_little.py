"""the small things of the mail carriage: letters, books, stamps, stove, strongbox, crates, lamps, mugs. Most of them stand at the origin of their own axes (x right, y away or up, z towards the eye or up) and are put down with K.push"""
from st_mail_in import *
def rz(d): return rot((0,0,1),d)
def env(K,i,w=.162,h=.114,th=.0016,bow=0.,n=7,k=4,back=None,a=None,wet=0.):
    """a letter, lying in x,y with its address up"""
    X,Y=np.meshgrid(np.linspace(-1,1,n),np.linspace(-1,1,k)); p=(1-X**4)*(1-Y**4); b=bow*(1-X**2) if np.isscalar(bow) else bow(X,Y); a=K.g.random() if a is None else a; c=np.where((np.abs(X)>.99)|(np.abs(Y)>.99),.66,.5)
    for sg,r in((1,pic.R['letter%d'%i]),(-1,pic.R['letter%d'%(14+i%3 if back is None else back)])): u=(X+1)/2 if sg>0 else (1-X)/2; K.grid(np.stack([X*w/2,Y*h/2,b+sg*(th*.5*p+.00008)],-1),np.stack([r[0]+u*(r[2]-r[0]),r[1]+(Y+1)/2*(r[3]-r[1])],-1),I.paper,a,c,wet,flip=sg<0)
def pile(K,ids,th=.0018,jit=(.004,2.),tie=False,size=(.162,.114),n=5,wet=0.):
    """letters on one another, with or without a string around; gives the height"""
    z=0.; g=K.g
    for i in ids: t=th*g.uniform(.6,1.7); K.push(rz(g.normal(0,jit[1])),(g.normal(0,jit[0]),g.normal(0,jit[0]),z+t/2)); env(K,i,size[0]*g.uniform(.94,1.03),size[1]*g.uniform(.92,1.04),t,g.normal(0,.0007),n,3,wet=wet); K.pop(); z+=t
    if tie:
        w,h=size[0]/2+.004,size[1]/2+.004; o=.0016
        for ax in(0,1): q=fil([(-(w if ax==0 else h),-o),((w if ax==0 else h),-o),((w if ax==0 else h),z+o),(-(w if ax==0 else h),z+o)],.004,3)[0]; q=q+K.g.normal(0,.0002,q.shape); K.tube(np.stack([q[:,0],0*q[:,0]+.003,q[:,1]],1) if ax==0 else np.stack([0*q[:,0]-.002,q[:,0],q[:,1]],1),.00095,6,I.strap,close=True)
        for s in(1,-1): K.tube(curve([(0,.001,z+o),(s*.016,.010,z+o+.006),(s*.030,.004+.006*s,z+o+.003),(s*.017,-.005,z+o+.003),(0,.001,z+o+.0012)],20),.00095,6,I.strap); K.tube(curve([(0,.001,z+o+.001),(s*.012,-.012,z+o+.003),(s*.026,-.024,z+o-.0005)],12),.00095,6,I.strap)
    return z
def cells(K,S):
    """what was sorted already: some cells are full, some empty, the lower ones best filled"""
    g=np.random.default_rng(1402)
    for j in range(S['nz']):
        for i in range(S['nx']):
            n=S['names'][j*S['nx']+i]; p=.62 if n<16 else .34 if n<47 else .10
            if g.random()>p: continue
            y=S['y0']+S['q']*(i+.5); z=S['z0']+j*S['h']+.0004; R,t=W('TL',y,z,S['x1']-.012)
            if g.random()<.30:                                                           # a few letters stand and lean back: one can read them
                k=int(g.integers(1,6)); K.push(R,t)
                for q in range(k): K.push(rot((1,0,0),float(g.uniform(66,76)))@rz(g.normal(0,1.5)),(g.normal(0,.008),.050+.0035*q+.012*g.random(),.0565)); env(K,int(g.integers(0,14)),.158,.110,.0014,g.normal(0,.0012),5,3); K.pop()
                K.pop()
            else: k=int(min(1+g.gamma(1.7,3.2),26)); K.push(R@rz(g.normal(0,2.)),t+R@np.array([g.normal(0,.007),.062+.02*g.random(),0])); pile(K,g.integers(0,19,k),.0021,(.0045,1.6),False,(.160,.112),4); K.pop()
def scatter(K):
    """letters on the table as the hands left them, and what fell down"""
    zt=1.8504; g=np.random.default_rng(77); put_=lambda y,x,yaw,z=zt:K.push(W('TL',0,0,0)[0]@rz(yaw),(x,y,z))
    for y,yaw,ids,tie in((-2.92,4,g.integers(0,14,22),True),(-2.70,-7,g.integers(0,14,16),True),(-2.50,86,g.integers(0,14,9),False)): put_(y,-.745,yaw); pile(K,ids,.0019,(.0012 if tie else .006,.7 if tie else 5.),tie); K.pop()
    lay=[(-2.18,-.760,-12),(-2.10,-.700,21),(-1.98,-.790,3),(-1.93,-.715,-31),(-1.80,-.752,9),(-1.71,-.698,-4),(-1.62,-.775,38),(-1.55,-.71,-15),(-1.86,-.770,64),(-2.02,-.74,100)]
    for q,(y,x,yaw) in enumerate(lay): put_(y,x,yaw,zt+.0006+.0011*q); env(K,(q*3+1)%14,.162*g.uniform(.95,1.03),.114*g.uniform(.95,1.03),.0017,g.uniform(.0004,.0032),9,5); K.pop()
    [(put_(y,x,yaw,zt+.0012),env(K,17+i,.148,.105,.0004,.0022,9,3,14),K.pop()) for i,(y,x,yaw) in enumerate(((-1.43,-.735,-18),(-1.36,-.70,12)))]
    for y,x,yaw,i,dn in((-2.42,-.36,24,6,0),(-1.62,-.43,-38,7,1),(-1.38,-.30,70,1,1),(-.92,-.47,12,12,0),(-2.02,-.50,-80,9,0),(-1.02,.42,-25,3,0),(-2.80,.35,48,11,1),(1.62,-.33,15,2,1)): K.push(W('TL',0,0,0)[0]@rz(yaw)@rot((1,0,0),180*dn),(x,y,FL+(.0024 if dn else .0012))); env(K,i,.162,.114,.0012,.0010 if dn else .0030*g.random(),9,5,wet=.0); K.pop()      # half of them fell on their address
def twine(K,p,r=.040):
    """a ball of string"""
    n=1500; t=np.linspace(0,1,n); a=t*2*np.pi*64; g=np.random.default_rng(9); b=t*2*np.pi*3.7; tilt=.55+.75*t; e1=np.stack([np.cos(b),np.sin(b),0*b],1); e2=np.stack([-np.sin(b)*np.cos(tilt),np.cos(b)*np.cos(tilt),np.sin(tilt)],1); rr=r*(.90+.10*np.sqrt(t))+.0008*np.sin(a*.37); P=(e1*np.cos(a)[:,None]+e2*np.sin(a)[:,None])*rr[:,None]; K.tube(P+np.asarray(p)+[0,0,r],.0011,5,I.strap); K.lathe(np.asarray(p,float)+[0,0,r-.034],(0,0,1),[(0,0),(.006,.02),(.034,.0355),(.062,.02),(.068,0)],20,I.strap,.01); q=np.asarray(p,float); K.tube(curve([q+[r*.7,-.01,r*.5],q+[r*1.15,-.02,.004],q+[r*1.9,.01,.0012],q+[r*2.6,-.04,.0012],q+[r*3.6,-.03,.0012],q+[r*4.1,-.075,.0012]],40),.0011,5,I.strap)
def pencil(K,p,yaw,L=.125,m=None,tilt=0.):
    R=rz(yaw)@rot((0,1,0),90+tilt); K.push(R,p); K.lathe((0,0,.012),(0,0,1),[(0,.0032),(L-.012,.0036),(L-.012,0)],6,I.red if m is None else m,.0004); K.lathe((0,0,0),(0,0,1),[(.0025,.0009),(.0135,.0035)],12,I.pine); K.lathe((0,0,0),(0,0,1),[(0,0),(.0004,.0004),(.0032,.0011)],8,I.coal); K.pop()
def candle(K,p,h=.034,r=.011,holder=True,seed=1):
    """a stub, burnt down, in an enamelled dish"""
    g=np.random.default_rng(seed); p=np.asarray(p,float)
    if holder:
        K.lathe(p,(0,0,1),[(.0,.0),(.0,.052),(.010,.066),(.0175,.071),(.0190,.0705),(.0120,.063),(.0030,.050),(.0026,.0)],56,I.enamel,.0015,w=.35); K.lathe(p+[0,0,.0024],(0,0,1),[(0,.0162),(.016,.0162),(.0175,.0152),(.0165,.0135),(.001,.0130)],32,I.enamel,.0012); K.tube(np.array([p+[.071+.0145*(1-math.cos(t)),.0130*math.sin(t),.013] for t in np.linspace(.35,2*np.pi-.35,20)]),.0026,10,I.enamel); p=p+[0,0,.0026]
    a=np.linspace(0,2*np.pi,25); zz=np.linspace(0,1,9); A,Z=np.meshgrid(a,zz); q=.0010*np.sin(A*3+seed)+.0008*np.sin(A*5+2*seed); R_=r*(1+.10*(1-Z)**4)+q*(1-Z)+.0011*np.maximum(np.sin(A*2+seed*1.7),0)**3*(1-Z**2); top=h*(1+.12*np.sin(A+seed)); K.grid(np.stack([p[0]+R_*np.cos(A),p[1]+R_*np.sin(A),p[2]+top*Z],-1),None,I.wax,.5,np.where(Z>.9,.8,.5),.6)
    T=np.array([[r*k,h*(1+.12*math.sin(b+seed)*k)-.0035*(1-k**2)] for k in(1.,.75,.4,0.) for b in a]).reshape(4,25,2); K.grid(np.stack([p[0]+T[...,0]*np.cos(a),p[1]+T[...,0]*np.sin(a),p[2]+T[...,1]],-1),None,I.wax,.5,.4,.6); K.tube(curve([p+[0,0,h-.005],p+[.0006,0,h+.003],p+[.0028,.001,h+.0075]],8),.0008,6,I.coal)
def ribbon(K,P,w,m,z=.0002,c=.5):
    """a flat stroke along points in local x,y"""
    P=np.asarray(P,float); T=np.gradient(P,axis=0); T/=np.maximum(np.linalg.norm(T,axis=1),1e-9)[:,None]; n=np.stack([-T[:,1],T[:,0]],1)*np.broadcast_to(np.asarray(w)/2,(len(P),))[:,None]; k=len(P); i=np.arange(k-1); K.add(np.c_[np.concatenate([P-n,P+n]),np.full(2*k,z)],np.stack([i,i+1,k+i+1,k+i],1),(0,0,1),None,m,.5,c)
def scribble(K,txt,x,y,h,w,m,seed=1,slant=.05,z=.0002,wild=1.):
    """letters scratched or written on a thing: the strokes of the hand in st_mail_pic"""
    g=np.random.default_rng(seed); X=x
    for ch in txt:
        if ch==' ': X+=h*.55; continue
        ad,S=pic.G[ch]; s=h*(1+g.normal(0,.05)); dy=g.normal(0,.05*wild)*h; tl=slant+g.normal(0,.04*wild)
        for P in S: q=pic.curve(P,max(len(P)*5,8)); q=q+g.normal(0,.012*wild,q.shape); ribbon(K,np.stack([X+(q[:,0]+q[:,1]*tl)*s,y+dy+q[:,1]*s],1),w*(.6+.5*np.sin(np.linspace(.3,2.9,len(q)))),m,z)
        X+=ad*s*1.12
    return X
# ---- glass and metal on tables
def jar(K,G,p):
    """a jam jar with dried flowers: somebody brings new ones every year"""
    p=np.asarray(p,float); G.lathe(p,(0,0,1),[(.0,0),(.0,.033),(.004,.036),(.080,.036),(.090,.030),(.104,.030),(.106,.0285),(.104,.0275),(.090,.0275),(.080,.0335),(.006,.0335),(.004,0)],40,ix('window_glass'),.0025); [K.tube(ringat(p+[0,0,z],(0,0,1),.0308,36),.0007,5,I.worn,close=True) for z in(.094,.099)]; g=np.random.default_rng(3)
    for i in range(11):
        a=g.uniform(0,6.28); q=g.uniform(.006,.022); e=p+[math.cos(a)*(.035+.055*g.random()),math.sin(a)*(.035+.055*g.random()),.17+.09*g.random()]; b=p+[-math.cos(a)*q,-math.sin(a)*q,.006]; S=curve([b,p+[math.cos(a)*.020,math.sin(a)*.020,.095],e+[0,0,.0]],16); K.tube(S,np.linspace(.0009,.0006,16),5,I.dry); d=unit(S[-1]-S[-3]+[0,0,-.006*g.random()]); F=frame(d); n=int(g.integers(9,15)); r=g.uniform(.011,.019)
        for t in range(n):
            w=2*np.pi*t/n+g.normal(0,.12); up=g.uniform(-.1,.75); R=F@rz(math.degrees(w)); u=np.linspace(0,1,5); wd=np.array([.12,.55,.62,.42,.05])*r*.55; L=np.stack([r*u*math.cos(up)-.002*np.sin(u*5+t),0*u,r*u*math.sin(up)-.006*u**2+.002*np.sin(u*7+i)],1); X=np.stack([L-[0,1,0]*wd[:,None],L+[0,0,.0012],L+[0,1,0]*wd[:,None]],0); K.grid(X@R.T+S[-1],None,I.dry,None,.5,.4)
        K.lathe(S[-1]-d*.004,d,[(0,0),(0,.0022),(.004,.0040),(.007,.0030),(.008,0)],10,I.dry,.001)
        for t in range(int(g.integers(1,4))): s=S[int(g.integers(5,12))]; w=g.uniform(0,6.28); u=np.linspace(0,1,6); wd=np.array([.05,.5,.8,.6,.3,.02])*.0045; q=np.stack([math.cos(w)*u*.030,math.sin(w)*u*.030,.012*u-.018*u**2],1); nn=np.array([-math.sin(w),math.cos(w),0]); K.grid(np.stack([s+q-nn*wd[:,None],s+q+[0,0,.0008],s+q+nn*wd[:,None]],0),None,I.dry,None,.5)
def mug(K,p,yaw=0.,m=None,seed=1,lie=None):
    """an enamelled mug with a blue rim and the ring of the last coffee"""
    m=I.enamel if m is None else m; K.push(rz(yaw) if lie is None else lie,p); K.lathe((0,0,0),(0,0,1),[(.0015,0),(.0015,.034),(0,.0365),(.002,.0385),(.076,.0410),(.0785,.0420),(.0800,.0412),(.0785,.0400),(.004,.0375),(.0028,.034),(.0028,0)],56,m,.0012,w=.3); K.tube(ringat((0,0,.0785),(0,0,1),.0412,56),.0014,8,I.enamelb,close=True,w=.4,c=.9); K.lathe((0,0,.0030),(0,0,1),[(.0002,.0345),(0,0)],32,I.coal,0.,w=.6); K.tube(ringat((0,0,.0135),(0,0,1),.03765,48),.0006,5,I.coal,close=True); H=curve([(.0405,0,.066),(.058,0,.068),(.0665,0,.052),(.062,0,.030),(.0392,0,.017)],26); K.sweep(rect(.0115,.0030,.0012),H,(1,0,.3),m=I.enamelb,w=.5,cap=.0008); K.pop()
def thermos(K,p,yaw=0.):
    p=np.asarray(p,float); K.lathe(p,(0,0,1),[(0,0),(0,.040),(.003,.0435),(.012,.0435),(.0125,.0425),(.205,.0425),(.2055,.0440),(.214,.0440),(.2145,.0425),(.228,.036),(.234,.032),(.240,.032)],64,I.hammer,.002,w=.35); K.lathe(p,(0,0,1),[(-.0002,.0436),(.0,.0442),(.0125,.0442),(.0130,.0430)],64,I.alu,.0008); K.lathe(p,(0,0,1),[(.205,.0430),(.2052,.0447),(.2145,.0447),(.2150,.0430)],64,I.alu,.0008); K.lathe(p+[0,0,.236],(0,0,1),[(0,.0305),(0,.0362),(.0025,.0372),(.050,.0352),(.0545,.0325),(.0560,.024),(.0565,0)],64,I.alu,.0022,w=.5); [K.lathe(p+[0,0,.236+z],(0,0,1),[(0,.0366),(.0009,.0374),(.0018,.0366)],64,I.alu,.0004) for z in(.006,.010,.014)]
    R=rz(yaw); K.sweep(rect(.012,.0035,.0014),[p+R@np.array(q) for q in((.0425,0,.176),(.064,0,.172),(.071,0,.150),(.071,0,.090),(.064,0,.068),(.0425,0,.064))],R@np.array([1.,0,0]),m=I.coal,w=.6)
def scale(K,p,yaw=0.):
    """letter scales with two pans"""
    K.push(rz(yaw),p); wood(K,(-.110,-.058,0),(.110,.058,.022),I.varnish,0,.004); K.box((0,-.0585,.011),(.070,.002,.014),m=I.oak,r=.0008); K.lathe((0,-.0600,.011),(0,-1,0),[(0,.004),(.004,.005),(.007,.003),(.0075,0)],14,I.brass,.001)
    K.lathe((0,0,.022),(0,0,1),[(0,.026),(.004,.026),(.010,.010),(.040,.008),(.050,.012),(.058,.008),(.092,.007),(.096,.010),(.100,.010),(.104,.0)],28,I.brass,.002); d=5.; B=lambda x,z:(x*math.cos(math.radians(d)),0,z+x*math.sin(math.radians(d))); [K.sweep(rect(.006,.009,.0012),[B(-.082,z),B(0,z+.002),B(.082,z)],(0,0,1),m=I.brass) for z in(.106,.052)]
    for s,m in((1,I.brass),(-1,I.brass)): q=np.array(B(s*.078,.106)); K.rod(q-[0,0,.058],q+[0,0,.014],.0028,10,I.brass); K.lathe(q+[0,0,.014],(0,0,1),[(0,0),(0,.034),(.0014,.044),(.0060,.0465),(.0066,.0458),(.0024,.0435),(.0014,.034),(.0014,0)],40,I.brass,.0008,w=.4)
    K.lathe(np.array(B(-.078,.106))+[.006,.004,.0156],(0,0,1),[(0,0),(0,.011),(.018,.011),(.020,.0070),(.023,.0050),(.026,.0070),(.029,.0055),(.030,0)],20,I.brass,.0012); K.rod((0,-.004,.108),(0,-.004,.150),.0010,6,I.black); K.pop()
def stampers(K,p):
    """a turning stand with rubber stamps, ink pad beside it"""
    p=np.asarray(p,float); K.lathe(p,(0,0,1),[(0,0),(0,.050),(.006,.052),(.012,.044),(.016,.010),(.125,.006),(.128,.010),(.136,.011),(.142,.006),(.143,0)],36,I.iron,.003); K.tube(ringat(p+[0,0,.108],(0,0,1),.047,48),.0024,8,I.iron,close=True); [K.rod(p+[0,0,.108],p+[.047*math.cos(a),.047*math.sin(a),.108],.0020,6,I.iron) for a in np.arange(3)*2.0944]
    for i in range(6):
        if i==4: continue
        a=i*math.pi/3+.35; stamper(K,p+[.056*math.cos(a),.056*math.sin(a),.040+.003*(i%3)],.020 if i%2 else .015)
    stamper(K,p+[.135,-.055,0.],.018,rot((1,0,0),88)@rz(30)); K.push(rz(12),p+[.155,.045,0]); K.between((-.060,-.040,0),(.060,.040,.013),m=I.black,r=.004,seg=2); K.between((-.0585,-.0385,.0122),(.0585,.0385,.0165),m=I.enamelb,r=.0028,seg=2,w=.3); K.pop()
def stamper(K,p,r,R=None): K.push(R,p); K.box((0,0,.0025),(r*2.2,r*1.3,.005),m=I.coal,r=.0008); K.box((0,0,.009),(r*2.25,r*1.35,.008),m=I.brass,r=.001); K.lathe((0,0,.013),(0,0,1),[(0,.006),(.006,.007),(.016,.0065),(.030,.0125),(.044,.0145),(.056,.010),(.060,0)],24,I.oak,.003,w=.6); K.pop()
def book(K,p,yaw,size=(.235,.31,.030),m=None,R=None):
    """a closed book: covers of cloth, round back, pages"""
    w,h,t=size; m=I.cover if m is None else m; K.push(rz(yaw) if R is None else R,p); K.between((-w/2+.002,-h/2+.004,.0025),(w/2-.004,h/2-.004,t-.0025),m=I.pages,r=.0012); [K.between((-w/2,-h/2,z),(w/2,h/2,z+.0028),m=m,r=.0011,w=.2) for z in(0,t-.0028)]; a=np.linspace(-np.pi/2,np.pi/2,9); L=np.array([[(-w/2+.002-.0065*math.cos(q),y,t/2+(t/2)*math.sin(q)) for q in a] for y in(-h/2,h/2)]); K.grid(L,None,m,.5,.8); K.pop()
def ledger(K,p,yaw):
    """the book of registered letters lies open"""
    K.push(rz(yaw),p); w,h=.215,.253; t=.013; [K.between((s*.002,-h/2-.006,0),(s*(w+.007),h/2+.006,.0032),m=I.cover2,r=.0012) for s in(1,-1)]
    for s in(1,-1):
        u=np.linspace(0,1,17); z=.0034+t*(1-np.exp(-u*9.))*(1-.18*u**2)+.0012*np.sin(u*7+s); x=s*w*u*(1-.012*np.exp(-u*6)); r0=pic.R['ledger']
        if s>0: Y=np.array([-1,0,1.]); X_,Y_=np.meshgrid(u,Y); K.grid(np.stack([np.tile(x,(3,1)),Y_*h/2,np.tile(z,(3,1))],-1),np.stack([r0[0]+X_*(r0[2]-r0[0]),r0[1]+(Y_+1)/2*(r0[3]-r0[1])],-1),I.sheet,.5,np.where(X_<.06,.12,.5),.35)
        else:
            H0=(r0[3]-r0[1]); a,b=r0[1]+H0*(20/776),r0[1]+H0*((20+224)/776); e=np.array([0,.0730,.1460,.2190,h])-h/2
            for y0,y1 in zip(e[:-1],e[1:]): X_,Y_=np.meshgrid(u,np.array([0,1.])); f=(y1-y0)/.0730; K.grid(np.stack([np.tile(x,(2,1)),y0+Y_*(y1-y0),np.tile(z,(2,1))],-1),np.stack([r0[2]-X_*(r0[2]-r0[0]),a+Y_*(b-a)*f],-1),I.sheet,.5,np.where(X_<.06,.12,.5),.35,flip=True)
        q=np.concatenate([np.stack([x,z],1)[1:],[[x[-1],.0032],[x[1],.0032]]]); T=ears(q); e1,e2=q[T[:,1]]-q[T[:,0]],q[T[:,2]]-q[T[:,0]]; T=np.where((e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0]>0)[:,None],T,T[:,::-1]); [K.add(np.stack([q[:,0],np.full(len(q),yy),q[:,1]],1),T if yy<0 else T[:,::-1],(0,np.sign(yy),0),q,I.pages,.5) for yy in(-h/2,h/2)]; K.between((s*(w-.0008),-h/2,.0032),(s*(w+.0002),h/2,z[-1]-.0002),m=I.pages,r=.0002)
    K.pop()
# ---- the stove and its neighbours
STOVE=(-.80,2.10)
def stove(K):
    """a round stove of cast iron on its sheet, the pipe through the roof"""
    x,y=STOVE; z=FL; m=I.iron
    K.between((-XI+.004,y-.46,z),(x+.46,y+.44,z+.0024),m=I.tin,r=.001); K.many(np.concatenate([row((x-.38,q,z+.0024),(x+.45,q,z+.0024),.055) for q in(y-.452,y+.432)]+[row((x+.452,y-.45,z+.0024),(x+.452,y+.43,z+.0024),.055)]),(0,0,1),rivet(.0040,.0014,8),m=I.brass)
    R,t=W('L',y,0,.028); K.push(R,t); i0=len(K.L); K.plate(rrect(-.42,FL+.10,.42,FL+1.52,.02,4),.0012,r=.0004,m=I.tin,h=.045)
    def soot(v,c): q=v-[0,y,FL]; n=.5+.5*np.sin(q[:,1]*17+2.2*np.sin(q[:,2]*5.3))*np.sin(q[:,2]*11+1.7*np.sin(q[:,1]*9)); return c-.30*np.exp(-(q[:,1]/.17)**2)*np.clip((q[:,2]-.55)/.35,0,1)*(.55+.45*n)-.20*np.exp(-np.maximum(q[:,2]-.10,0)/.10)*(.4+.6*n)-.10*n*np.clip((q[:,2]-1.1)/.4,0,1)
    tune(K,i0,c=soot); K.tube(np.c_[rrect(-.42,FL+.10,.42,FL+1.52,.02,4),np.full(16,.0008)],.0026,8,I.tin,close=True); [(K.cyl((sx*.37,zz,-.028),(sx*.37,zz,0),.0095,16,m=I.enamel),K.many([(sx*.37,zz,.0012)],(0,0,1),BOLTS,m=I.worn)) for sx in(1,-1) for zz in(FL+.16,FL+.81,FL+1.46)]; K.pop()
    for a in np.radians([45,135,225,315]):                                               # curved feet
        d=np.array([math.cos(a),math.sin(a),0]); c=np.array([x,y,z]); K.sweep(rect(.034,.020,.006),[c+d*.130+[0,0,.150],c+d*.168+[0,0,.120],c+d*.172+[0,0,.070],c+d*.186+[0,0,.022],c+d*.205+[0,0,.008]],d,m=m,size=[1.3,1.2,.95,.9,1.15]); K.lathe(c+d*.205+[0,0,.0024],(0,0,1),[(0,0),(0,.026),(.006,.024),(.012,.010),(.012,0)],18,m,.003)
    K.lathe((x,y,z),(0,0,1),[(.135,0),(.135,.150),(.140,.178),(.158,.182),(.166,.176),(.172,.160),(.300,.157),(.304,.164),(.316,.168),(.328,.164),(.332,.157),(.560,.150),(.566,.158),(.578,.162),(.590,.158),(.596,.150),(.690,.146),(.700,.150),(.704,.186),(.710,.192),(.722,.192),(.728,.186),(.728,.10)],88,m,.0035)
    [K.box((x+.1575*math.cos(a),y+.1575*math.sin(a),z+.236),(.010,.012,.118),rz(math.degrees(a)),r=.003,m=m) for a in np.radians(np.arange(0,360,15)) if not (-.62<a<.62 or a>5.66)]
    # top plate with two rings and a lid
    K.lathe((x,y,z+.728),(0,0,1),[(0,.186),(.0,0)],64,m,.001); X0=x+.054; K.lathe((X0,y,z+.728),(0,0,1),[(-.001,.0835),(.0003,.0835),(.0003,.0800),(.0022,.0795),(.0022,.0560),(.0008,.0555),(.0008,.0535),(.0026,.0530),(.0026,0)],64,m,.0004,c=[.0,.0,.1,.9,.5,.1,.1,.9,.5]); K.box((X0+.012,y+.022,z+.7307),(.034,.009,.0014),rz(30),r=.0005,m=I.coal)
    # fire door, ash door, air slides: they look to the room (+x)
    def door(z0,h,wd):
        a=np.linspace(-wd,wd,15); r=.158; X=np.array([[(x+(r+o)*math.cos(q),y+(r+o)*math.sin(q),zz) for q in a] for o,zz in((.000,z0),(.013,z0),(.016,z0+.004),(.016,z0+h-.004),(.013,z0+h),(.000,z0+h))]); K.grid(X,None,m,.5,np.repeat([[.3],[.8],[.95],[.95],[.8],[.3]],15,1)); [K.grid(np.array([[(x+(r+o)*math.cos(q),y+(r+o)*math.sin(q),zz) for zz in(z0,z0+h)] for o in((.016,0.) if s<0 else (0.,.016))]),None,m,.5,.7) for s,q in((-1,-wd),(1,wd))]
        for zz in(z0+.022,z0+h-.022): q=-wd-.03; K.cyl((x+(r+.010)*math.cos(q),y+(r+.010)*math.sin(q),zz-.016),(x+(r+.010)*math.cos(q),y+(r+.010)*math.sin(q),zz+.016),.0075,14,m=m)
        q=wd-.07; e=np.array([math.cos(q),math.sin(q),0]); b=np.array([x,y,z0+h/2])+e*(r+.016); K.lathe(b,e,[(0,.011),(.006,.011),(.010,.006),(.030,.006)],16,m,.001); K.lathe(b+e*.030,(math.sin(q)*.2+.0,-.15,-1),[(-.012,0),(-.012,.007),(.030,.0085),(.050,.010),(.058,.007),(.059,0)],20,I.steel,.003,w=.8)
    door(z+.345,.170,.56); door(z+.195,.075,.48); K.lathe((x+.174,y-.02,z+.430),(1,0,0),[(0,0),(0,.030),(.004,.032),(.008,.024),(.010,0)],28,m,.002); [K.box((x+.1845,y-.02+.0165*math.cos(a),z+.430+.0165*math.sin(a)),(.002,.007,.012),rot((1,0,0),math.degrees(a)-90),r=.0008,m=I.coal) for a in np.arange(6)*math.pi/3]
    K.sweep(rect(.026,.010,.004),[(x+.20*math.cos(a),y+.20*math.sin(a),z+.705) for a in np.linspace(-1.15,1.15,24)],(0,0,1),m=I.steel,w=.5); [K.rod((x+.185*math.cos(a),y+.185*math.sin(a),z+.705),(x+.20*math.cos(a),y+.20*math.sin(a),z+.705),.005,8,m) for a in(-1.0,0,1.0)]
    # pipe: starts at the back of the top plate, two pieces, damper, collar at the ceiling
    px=x-.108; K.lathe((px,y,z+.726),(0,0,1),[(0,.074),(.006,.074),(.012,.066),(.050,.0625),(.052,.0585)],44,m,.002); z0=z+1.300; w=np.radians([0,15,30,45]); sl=.050; ln=(x-px-2*sl*(math.sin(w[1])+math.sin(w[2])))/math.sin(w[3])
    Q=[np.array([px,y,z+.74]),np.array([px,y,z0])]; [Q.append(Q[-1]+l*np.array([math.sin(a),0,math.cos(a)])) for a,l in((w[1],sl),(w[2],sl),(w[3],ln),(w[2],sl),(w[1],sl))]; Q.append(np.array([x,y,ceilz(x)+.05])); Q=np.array(Q); T=unit(np.diff(Q,axis=0))   # two elbows, each folded together of four pieces of sheet
    a_=np.linspace(0,2*np.pi,45); F=[frame(t) for t in T]
    for i,(p,q) in enumerate(zip(Q[:-1],Q[1:])):
        n0=unit(T[i]+T[i-1]) if i else T[i]; n1=unit(T[i]+T[i+1]) if i<len(T)-1 else T[i]; e1=np.array([0,1.,0]); e2=np.cross(T[i],e1); C=.0560*(np.cos(a_)[:,None]*e1+np.sin(a_)[:,None]*e2); cut=lambda o,n:o+C-T[i]*((C@n)/(T[i]@n))[:,None]; A_,B_=cut(p,n0),cut(q,n1); k=max(int(np.linalg.norm(q-p)/.08),1); X=np.array([A_+(B_-A_)*t for t in np.linspace(0,1,k+1)]); K.grid(X,np.stack(np.meshgrid(a_*.056,np.linspace(0,1,k+1)*np.linalg.norm(q-p)),-1),I.tinb,.5,np.full(X.shape[:2],.5),n=np.broadcast_to(C/.056,(k+1,45,3)).reshape(-1,3))
        if 0<i: rg=(cut(p,n0)-p)*1.022+p; K.tube(rg[:-1],.0019,8,I.tinb,close=True)                                                       # the folded seam
    
    for zz,xx in((z+1.05,px),(z+1.66,x),(z+1.98,x)): K.lathe((xx,y,zz),(0,0,1),[(-.018,.0562),(-.016,.0585),(.010,.0590),(.012,.0600),(.016,.0600),(.018,.0562)],44,I.tinb,.0012)
    K.rod((px,y-.075,z+.95),(px,y+.062,z+.95),.0032,8,I.steel); q=np.linspace(0,1,110); K.tube(np.stack([px+(.0085-.003*q**6)*np.cos(q*50),y-.066-.040*q,z+.95+(.0085-.003*q**6)*np.sin(q*50)],1),.0016,6,I.steel); n=np.interp(x,AP[:,0],AN[:,0]); K.lathe((x-.008,y,ceilz(x)+.004),(n*.6,0,1),[(0,.0580),(-.004,.060),(-.004,.108),(.002,.112),(.010,.112)],48,I.tinb,.002)
def woodbox(K):
    y0,y1,x0,x1=2.60,3.16,-XI+.002,-.80; h=.36
    for i in range(3): z=FL+.002+i*.119; [wood(K,(x0,y,z),(x1,y+.017,z+.1175),I.raw,0) for y in(y0,y1-.017)]; wood(K,(x1-.017,y0+.0172,z),(x1,y1-.0172,z+.1175-.0*(i==2)),I.raw,1); wood(K,(x0,y0+.0172,z),(x0+.014,y1-.0172,z+.1175),I.raw,1)
    [wood(K,(x1-.055,y,FL),(x1-.018,y+.030,FL+.35),I.raw,2) for y in(y0+.018,y1-.048)]; K.many(np.array([(x1,y,FL+.03+i*.119+d) for i in range(3) for d in(0,.06) for y in(y0+.03,y1-.03)]),(1,0,0),NAIL,m=I.rusty); g=np.random.default_rng(17); q=[]
    for i in range(15): r=i//4; q.append((-1.16+.10*(i%4)+.05*(r%2)+g.normal(0,.008),(y0+y1)/2+g.normal(0,.014),FL+.10+.085*r,g.uniform(-9,9),g.uniform(0,360)))
    for xx,yy,zz,yaw,tw in q:
        if xx>x1-.06: continue
        L=.455+g.normal(0,.02); log(K,(xx,yy,zz),rz(yaw)@frame((0,1,0))@rz(tw),L,g.uniform(.052,.066),g)
    for i in range(4): log(K,(x1+.085+.05*i,2.66+.045*i,FL+.022+.030*(i%2)),rz(g.uniform(-30,30))@frame((.3,1,0)),.30,.026,g)
def log(K,p,R,L,r,g):
    """split wood: two flat sides that follow the grain, one side with bark"""
    a=np.radians(np.linspace(-50,50,9)); P=np.concatenate([[(-.34*r,0)],np.stack([np.cos(a),np.sin(a)],1)*r]); P=P*[1,g.uniform(.8,1.15)]; n=9; zz=np.linspace(-L/2,L/2,n); k=len(P); V=np.array([[(P[j,0]*(1+.06*math.sin(z*9+j)),P[j,1]*(1+.05*math.sin(z*13+j*2))+.004*math.sin(z*7),z) for j in range(k)] for z in zz]); K.push(R,p); o=g.random(2)*2; per=np.linspace(0,.16,k)
    K.grid(V[:,:2],np.stack(np.meshgrid(zz+o[0],per[:2]+o[1],indexing='ij'),-1),I.pine,None,.5); K.grid(V[:,1:],np.stack(np.meshgrid(zz+o[0],per[1:]+o[1],indexing='ij'),-1),I.bark,None,.5); K.grid(V[:,[k-1,0]],np.stack(np.meshgrid(zz+o[0],per[:2]+o[1]+.3,indexing='ij'),-1),I.pine,None,.5); f=ears(P)
    for e,s in((0,-1),(n-1,1)): K.add(V[e],f if s>0 else f[:,::-1],(0,0,s),P*.8+o,I.pine,.9,.35)
    K.pop()
def scuttle(K,p,yaw=0.):
    """coal scuttle with a shovel"""
    K.push(rz(yaw),p); a=np.linspace(0,2*np.pi,49); zz=np.linspace(0,1,7); A,Z=np.meshgrid(a,zz); lip=np.clip(np.cos(A),0,1)**2; R_=.095+.045*Z; X=np.stack([R_*np.cos(A)*(1+.35*lip*Z),R_*np.sin(A)*.92,.012+.25*Z*(1+.18*lip)-.02*Z*(1-lip)],-1); K.grid(X,None,I.tinb,.5,np.where(Z>.95,.9,.5)); K.grid(X[::-1]*[.985,.985,1],None,I.tinb,.5,.3); K.tube(X[-1][:-1],.0038,8,I.tinb,close=True,c=.8); K.lathe((0,0,0),(0,0,1),[(0,0),(0,.085),(.014,.092),(.016,.0)],40,I.tinb,.002); g=np.random.default_rng(2)
    for i in range(34): r=.10*math.sqrt(g.random()); t=g.uniform(0,6.28); s=g.uniform(.014,.030); K.box((r*math.cos(t),r*math.sin(t)*.9,.165+.02*g.random()-r*.12),(s*1.3,s,s*.9),rot(g.normal(size=3),g.uniform(0,360)),r=s*.18,m=I.coal)
    K.tube(curve([(0,.128,.235),(0,.105,.335),(0,0,.372),(0,-.105,.335),(0,-.128,.235)],24),.0042,10,I.tinb,w=.4); K.lathe((0,-.045,.372),(0,1,0),[(0,.0045),(0,.010),(.09,.010),(.09,.0045)],16,I.oak,.002,w=.8); K.pop()
def poker(K):
    y=2.52; R,t=W('L',y,2.02,.001); K.push(R,t); K.box((0,.02,.006),(.030,.050,.012),r=.003,m=I.varnish); K.tube(curve([(0,.02,.010),(0,.014,.030),(0,.022,.040)],8),.0028,8,I.iron); K.tube(bend([(0,.010,.026),(0,-.52,.022),(0,-.56,.030),(.004,-.565,.052)],.02,5),.0052,10,I.iron); K.tube(np.array([(.018*math.sin(q),.028-.018*math.cos(q)+.0,.027) for q in np.linspace(0,2*np.pi,24)[:-1]]),.0052,10,I.steel,close=True,w=.8,c=.8); K.pop()
def kettle(K,p,yaw=0.):
    """an enamelled can for coffee"""
    K.push(rz(yaw),p); K.lathe((0,0,0),(0,0,1),[(0,0),(0,.066),(.004,.072),(.050,.070),(.115,.052),(.145,.046),(.150,.049),(.153,.048),(.150,.044)],64,I.enamelb,.003,w=.2); K.lathe((0,0,.149),(0,0,1),[(0,.047),(.003,.047),(.010,.036),(.017,.012),(.018,.006),(.024,.006),(.028,.0105),(.035,.009),(.037,0)],48,I.enamelb,.002,w=.3); S=curve([(.058,0,.060),(.088,0,.082),(.100,0,.115),(.120,0,.146)],18); K.tube(S,np.linspace(.0155,.0072,18),20,I.enamelb,ends=None); e=unit(S[-1]-S[-2]); K.tube(ringat(S[-1],e,.0069,20),.0009,6,I.enamelb,close=True,c=.9); K.lathe(S[-1]-e*.003,e,[(0,.0070),(0,0)],20,I.coal,0.); K.sweep(rect(.016,.0045,.0018),curve([(-.047,0,.136),(-.080,0,.140),(-.098,0,.108),(-.092,0,.066),(-.069,0,.044)],24),(-1,0,.2),m=I.enamelb,w=.7); K.pop()
# ---- iron, boxes, crates
def strongbox(K):
    """the steel chest without its lid; stands with its back to the wall, y -4.66 to -3.94, on a frame"""
    x0,x1,y0,y1,z0,z1=BOX; t=.006; m=I.grey
    for x in(x0+.02,x1-.02): [K.sweep(Lp(.045,.006),[(x,y,FL),(x,y,z0)],(1 if x>-.9 else -1,0,0),m=I.black) for y in(y0+.025,y1-.025)]
    for y in(y0+.012,y1-.012): K.between((x0,y-.004,z0-.040),(x1,y+.004,z0),m=I.black,r=.0015)
    for x in(x0+.004,x1-.004): K.between((x-.004,y0,z0-.040),(x+.004,y1,z0),m=I.black,r=.0015);
    K.between((x0,y0,z0),(x1,y1,z0+t),m=m,r=.002); P=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
    for (a,b) in(((x0,y0),(x1,y0+t)),((x0,y1-t),(x1,y1)),((x0,y0+t),(x0+t,y1-t)),((x1-t,y0+t),(x1,y1-t))): K.between((*a,z0),(*b,z1),m=m,r=.0018)
    for x,sx in((x0,-1),(x1,1)):                                                         # corner angles and bands with rivets
        for y,sy in((y0,-1),(y1,1)):
            K.between((x+sx*.0045,y+sy*.0045,z0),(x-sx*.040,y,z1-.002),m=m,r=.0012); K.between((x+sx*.0045,y+sy*.0045,z0),(x,y-sy*.040,z1-.002),m=m,r=.0012); K.many(row((x-sx*.022,y+sy*.0045,z0),(x-sx*.022,y+sy*.0045,z1),.052),(0,sy,0),RIV,m=m); K.many(row((x+sx*.0045,y-sy*.022,z0),(x+sx*.0045,y-sy*.022,z1),.052),(sx,0,0),RIV,m=m)
    for z in(z0+.024,z1-.026): K.between((x1,y0+.04,z-.020),(x1+.0045,y1-.04,z+.020),m=m,r=.0012); K.many(row((x1+.0045,y0+.06,z),(x1+.0045,y1-.06,z),.06),(1,0,0),RIV,m=m); [K.between((x0+.04,y,z-.020),(x1-.04,y+s*.0045,z+.020),m=m,r=.0012) for y,s in((y0,-1),(y1,1))]
    yc=(y0+y1)/2; F=np.array([[0,0,1],[1,0,0],[0,1,0]],float); K.push(F,(x1+.0045,yc,z1-.150)); K.plate(rr(.115,.150,.012,4),.005,r=.0015,m=I.black,w=.6); K.many([(sx*.044,sy*.060,.005) for sx in(1,-1) for sy in(1,-1)],(0,0,1),RIVB,m=I.black,size=.7); K.lathe((0,-.012,.005),(0,0,1),[(0,.021),(.003,.021),(.005,.015),(.0052,0)],32,I.brass,.001,w=.8); K.box((0,-.020,.0105),(.0035,.013,.001),m=I.coal,r=.0003); K.cyl((0,-.010,.0102),(0,-.010,.0108),.0033,12,m=I.coal)
    K.rod((0,-.0125,.004),(0,-.0125,.046),.0032,12,I.steel); K.push(rot((0,1,0),64),(0,-.0125,.046)); K.plate([(-.010,-.012),(.010,-.012),(.014,.0),(.010,.012),(-.010,.012),(-.014,0)],.0030,(0,0,-.0015),(0,0,1),(0,1,0),holes=[[(-.006,-.006),(.006,-.006),(.006,.006),(-.006,.006)]],r=.0008,cr=.004,hr=.003,m=I.steel,w=.5); K.pop(); K.tube(ringat((.002,-.034,.050),(1,.2,0),.0165,28),.0013,6,I.steel,close=True); K.push(rz(4),(.004,-.088,.0515)); slip(K,'tag',.062,.029,0.,.002); K.pop(); K.pop()
    for s,y in((-1,y0),(1,y1)):                                                          # drop handles at the ends
        K.push(np.array([[-s,0,0],[0,0,s],[0,1,0]],float),((x0+x1)/2,y+s*.0002,z0+.235)); [(K.box((q*.062,.0,.006),(.028,.050,.012),r=.003,m=I.black),K.many([(q*.062,w,.012) for w in(-.017,.017)],(0,0,1),RIV,m=I.black)) for q in(1,-1)]; K.tube(bend([(-.062,.0,.014),(-.062,-.050,.018),(.062,-.050,.018),(.062,.0,.014)],.018,6),.0065,14,I.worn,w=.6); K.pop()
    text(K,'PAY',.060,F,np.array([x1+.0001,y1-.150,z0+.110]),I.cream,off=.0012); text(K,'GLACIER LINE',.022,F,np.array([x1+.0001,y1-.150,z0+.072]),I.cream,off=.0012); [K.cyl((x0-.002,yc+s*.20-.045,z1+.002),(x0-.002,yc+s*.20+.045,z1+.002),.0085,16,m=I.steel) for s in(1,-1)]
    # inside: bare metal, a strip of a paper band in a corner, dust where the bundles stood
    K.between((x0+.03,y0+.03,z0+t),(x1-.03,y1-.03,z0+t+.0012),m=I.lino,r=.0004); K.push(rz(78),(x1-.10,y0+.13,z0+t+.0028)); slip(K,'band',.21,.0235,0.,lambda X,Y:.004*np.abs(X)**1.5,n=13); K.pop()
BOX=(-1.150,-.700,-4.66,-3.94,1.290,1.690)                                                 # x, y, z of the strongbox without its lid
def strongbox_lid(K):
    """closed: zero point in the middle of its hinge, x to the room"""
    x0,x1,y0,y1,z0,z1=BOX; w=x1-x0; h=(y1-y0)/2; m=I.grey; K.between((-.002,-h-.008,.002),(w+.008,h+.008,.0085),m=m,r=.0022);
    for lo,hi in(((w+.003,-h-.008,-.036),(w+.008,h+.008,.006)),((.012,-h-.008,-.036),(w+.006,-h-.003,.006)),((.012,h+.003,-.036),(w+.006,h+.008,.006))): K.between(lo,hi,m=m,r=.0016)
    for y in(-h+.045,h-.045,0): K.between((.0,y-.022,.0085),(w+.006,y+.022,.0125),m=m,r=.0012); K.many(row((.02,y-.0,.0125),(w-.01,y,.0125),.062),(0,0,1),RIV,m=m)
    K.box((w+.0125,0,-.030),(.008,.046,.070),m=I.black,r=.002,w=.8); K.tube(bend([(w+.017,-.016,-.048),(w+.030,-.016,-.050),(w+.030,.016,-.050),(w+.017,.016,-.048)],.008,5),.0035,10,I.worn); K.lathe((w*.5,0,.0125),(0,0,1),[(0,.030),(.003,.030),(.004,.0)],32,I.brass,.001); [K.cyl((0,s*.20-.13*0+.046*0-.044+.09*q,.0),(0,s*.20-.044+.09*q+.0*1+.0001,.0),.0001,3,m=I.steel) for s in() for q in()]
    [K.box((.034,s*.20,.0105),(.075,.070,.004),m=I.black,r=.0012) for s in(1,-1)]
def crate(K,size,region,seed=1,lid=True,m=None):
    """a transport crate of rough boards, printed with a stencil: foot in the middle of the origin, front looks to -y"""
    X,Y,Z=size; g=np.random.default_rng(seed); th=.015; r=.0025; n=max(int(round(Z/.125)),2); h=Z/n; r0=pic.R.get(region); i0=len(K.L)
    def bd(lo,hi,ax): K.between(np.asarray(lo)+g.normal(0,.0006,3)*[0,1,0],hi,m=I.crate,g=ax,r=r,ins=.012,v0=g.random()*2,u0=g.random()*2)
    for i in range(n):
        z0,z1=i*h+.0012,(i+1)*h-.0012; bd((-X/2,-Y/2,z0),(X/2,-Y/2+th,z1),0); bd((-X/2,Y/2-th,z0),(X/2,Y/2,z1),0); bd((-X/2,-Y/2+th+.0005,z0),(-X/2+th,Y/2-th-.0005,z1),1); bd((X/2-th,-Y/2+th+.0005,z0),(X/2,Y/2-th-.0005,z1),1)
    for s in(1,-1):
        for z in(.034,Z-.034): bd((s*X/2,-Y/2+.002,z-.032),(s*(X/2+.017),Y/2-.002,z+.032),1)
        for y in(-Y/2+.034,Y/2-.034): bd((s*X/2,y-.030,.068),(s*(X/2+.017),y+.030,Z-.068),2)
    k=max(int(round(Y/.12)),2); [bd((-X/2-.017,-Y/2+j*Y/k+.001,Z),(X/2+.017,-Y/2+(j+1)*Y/k-.001,Z+th),0) for j in range(k)] if lid else None; bd((-X/2+th,-Y/2+th,.001),(X/2-th,Y/2-th,th),0)
    N=np.array([(sx*(X/2-.020),sy*Y/2,(i+q)*h) for i in range(n) for q in(.25,.75) for sx in(1,-1) for sy in(1,-1)]); K.many(N,np.stack([0*N[:,0],np.sign(N[:,1]),0*N[:,0]],1),NAIL,m=I.rusty); lid and K.many([(sx*X/2,-Y/2+(j+q)*Y/k,Z+th) for j in range(k) for q in(.25,.75) for sx in(1,-1)],(0,0,1),NAIL,m=I.rusty)
    if r0 is None: return
    asp=(r0[2]-r0[0])/(r0[3]-r0[1]); w=min(X*.88,Z*.86*asp); hh=w/asp                    # the stencil on the front
    def tc(v,M=np.asarray(K.R if K.R is not None else E3),t=np.asarray(K.t)): p=(v-t)@M; f=p[:,1]<-Y/2+.004; u=np.clip(p[:,0]/w+.5,0,1); q=np.clip((p[:,2]-Z/2)/hh+.5,0,1); on=f; return np.stack([np.where(on,r0[0]+u*(r0[2]-r0[0]),.002),np.where(on,r0[1]+q*(r0[3]-r0[1]),.998),0*u],1)
    for i in range(i0,len(K.L)): pass
    ink2(K,i0,tc)
def ink2(K,i0,f):
    """like ink, but only for materials that have a printed picture"""
    off=sum(len(l[0]) for l in K.L[:i0])
    for i in range(i0,len(K.L)):
        v,q,n,uv,m,a,c,w,tc=K.L[i]
        if m[0] in(I.crate,I.canvas): K.L[i]=(v,q,n,uv,m,a,c,w,f(v)[q-off])
        off+=len(v)
def parcel(K,size,seed=1,label=None):
    """brown paper, folded ends, string"""
    X,Y,Z=size; g=np.random.default_rng(seed); K.box((0,0,Z/2),(X,Y,Z),r=.007,seg=2,g=0,ins=.02,m=I.kraft,ce=.6); V=K.L[-1][0]; K.L[-1]=(V+.0011*np.sin(V[:,[1,2,0]]*g.uniform(18,34,3)+V[:,[2,0,1]]*g.uniform(14,30,3)+g.uniform(0,6.28,3)),*K.L[-1][1:])
    for s in(1,-1):                                                                      # triangles of the folded paper at the ends
        for q in(1,-1): z=Z/2+q*Z*.5; P=[(s*(X/2+.0012),-Y*.5+.006,z-q*.004),(s*(X/2+.0012),Y*.5-.006,z-q*.004),(s*(X/2+.0020),0,Z/2+q*.004)]; K.add(P,[[0,1,2]] if s*q<0 else [[1,0,2]],(s,0,0),[(0,0),(Y,0),(Y/2,Z/2)],I.kraft,.35)
    o=.0012
    for ax,L,q in((0,X,Y*.06),(1,Y,-X*.05),(1,Y,X*.27)): c=fil([(-L/2-o,-o),(L/2+o,-o),(L/2+o,Z+o),(-L/2-o,Z+o)],.006,3)[0]; K.tube(np.stack([c[:,0],0*c[:,0]+q,c[:,1]],1) if ax==0 else np.stack([0*c[:,0]+q,c[:,0],c[:,1]],1),.0013,6,I.strap,close=True)
    K.lathe((-X*.05,Y*.06,Z+.001),(0,0,1),[(0,.004),(.004,.0045),(.006,0)],10,I.strap,.002)
    if label is not None: K.push(rz(g.normal(0,4)),(X*.12,-Y*.22,Z+.0008)); slip(K,label,.115,.115*.705,0.,.0004); K.pop()
def suitcase(K,p,yaw,R=None):
    """her suitcase, packed and never opened again: pressed card, leather corners"""
    K.push(rz(yaw) if R is None else R,p); X,Y,Z=.54,.155,.36; K.between((-X/2,-Y/2,.006),(X/2,Y/2,Z),m=I.card,r=.016,seg=2,ins=.03,ce=.8); K.tube(np.array([(a,-Y/2+.050,b) for a,b in rrect(-X/2-.0005,.0055,X/2+.0005,Z+.0005,.016,5)]),.0032,8,I.leather,close=True,c=.8)
    for sx in(1,-1):
        for z in(.006,Z):
            for y in(-Y/2,Y/2): K.box((sx*(X/2-.026),y*.985,z+(.026 if z<.1 else -.026)),(.058,.0055+.150*0,.058),r=.0025,m=I.leather,ce=.9)
    for sx in(.17,-.17): K.box((sx,-Y/2+.044,Z+.0015),(.042,.026,.0035),r=.0012,m=I.brass); K.box((sx,-Y/2+.030,Z+.0040),(.026,.030,.0030),r=.0012,m=I.brass,w=.3)
    [K.tube(np.array([(q*.066,-Y/2+.050+.009*math.cos(t),Z+.006+.009*math.sin(t)) for t in np.linspace(0,2*np.pi,15)[:-1]]),.0020,8,I.brass,close=True) for q in(1,-1)]; K.tube(curve([(-.066,-Y/2+.050,Z+.013),(-.050,-Y/2+.050,Z+.029),(0,-Y/2+.050,Z+.036),(.050,-Y/2+.050,Z+.029),(.066,-Y/2+.050,Z+.013)],20),.0085,14,I.leather,w=.4,c=.75)
    K.push(np.array([[1,0,0],[0,0,-1],[0,1,0]],float)@rz(-8),(.105,-Y/2-.0015,Z-.072)); K.box((0,0,.0006),(.085,.045,.0012),r=.0005,m=I.kraft); scribble(K,'A. Rieder',-.034,-.006,.0068,.0009,I.coal,5,.18,.0014); K.pop(); K.tube(curve([(.066,-Y/2+.040,Z+.004),(.085,-Y/2+.004,Z-.004),(.105,-Y/2-.0015,Z-.052)],10),.0009,5,I.strap); K.pop()
def skis(K):
    """a pair of wooden skis with cable bindings, for the doctor of camp one"""
    for i,(x,y,l,tz) in enumerate(((-1.105,-5.93,2.02,2.),(-1.020,-5.90,2.02,-1.5))):
        n=44; t=np.linspace(0,1,n); up=np.clip((t-.86)/.14,0,1); z=l*t; b=.17*up**2.2; w=.038*(1-.10*np.sin(t*np.pi))*np.where(up<.55,1,np.sqrt(np.clip(1-((up-.55)/.47)**2,0,1))); th=.007+.007*np.sin(np.clip(t,0,1)*np.pi)**.7; K.push(rot((1,0,0),7.)@rz(tz),(x,y,FL+.004)); s_=np.array([-1,-.55,0,.55,1.])
        F=np.array([[(a*w[k],-b[k]-(.0006 if abs(a)<.2 else 0),z[k]-b[k]*.5) for a in s_] for k in range(n)]); Bk=F+np.array([0,1,0])*th[:,None,None]; K.grid(F,None,I.varnish,.4,.5,flip=False); K.grid(Bk,None,I.varnish,.4,.5,flip=True); [K.grid(np.stack([F[:,j],Bk[:,j]],1),None,I.varnish,.4,.8,flip=j==0) for j in(0,4)]
        K.box((0,.018,.93),(.072,.010,.24),r=.002,m=I.worn); [K.box((sx*.040,.034,1.00),(.004,.036,.075),r=.0012,m=I.worn) for sx in(1,-1)]; K.tube(curve([(-.042,.040,1.02),(-.045,.050,.86),(-.030,.062,.72),(0,.066,.685),(.030,.062,.72),(.045,.050,.86),(.042,.040,1.02)],40),.0028,8,I.rusty); K.sweep(rect(.022,.0025,.0008),curve([(-.040,.034,1.0),(-.030,.074,1.0),(.030,.074,1.0),(.040,.034,1.0)],14),(0,0,1),m=I.leather); K.pop()
    K.sweep(rect(.024,.003,.001),np.array([(-1.0625+.092*math.cos(a),-5.765+.040*math.sin(a),2.18) for a in np.linspace(0,2*np.pi,33)[:-1]]),(0,0,1),m=I.leather,close=True,cap=None)
def bucket(K,p,yaw=0.,hung=True):
    """a red bucket with sand against fire"""
    K.push(rz(yaw),p); K.lathe((0,0,0),(0,0,1),[(.006,0),(.006,.090),(0,.092),(0,.096),(.010,.097),(.235,.128),(.240,.132),(.245,.130),(.240,.1255),(.012,.0935),(.012,0)],56,I.red,.002); K.lathe((0,0,0),(0,0,1),[(.198,.1205),(.203,.08),(.209,.03),(.207,0)],40,I.sand,.01); [(K.box((sx*.128,0,.215),(.006,.036,.040),r=.0015,m=I.red),K.many([(sx*.1312,0,.205)],(sx,0,0),RIV,m=I.red)) for sx in(1,-1)]
    zt=.36 if hung else .16; K.tube(curve([(-.131,0,.226),(-.124,0 if hung else .06,.29 if hung else .245),(0,0 if hung else .125,zt),(.124,0 if hung else .06,.29 if hung else .245),(.131,0,.226)],30),.0036,8,I.worn); K.lathe((-.045,0 if hung else .125,zt),(1,0,0),[(0,.0045),(0,.0095),(.09,.0095),(.09,.0045)],14,I.oak,.002) if hung else None; K.pop();
# ---- light
def lamp(K,G,y):
    """a lamp under the ceiling: enamelled shade, bulb"""
    z=ceilz(0); K.lathe((0,y,z),(0,0,-1),[(0,0),(0,.052),(.012,.050),(.022,.034),(.030,.019),(.060,.018)],36,I.enamelg,.003); K.lathe((0,y,z-.045),(0,0,-1),[(0,.0185),(.004,.030),(.024,.034),(.046,.080),(.066,.128),(.072,.1335),(.0745,.1325),(.0725,.1280)],72,I.enamelg,.002); K.lathe((0,y,z-.045),(0,0,-1),[(.0725,.1280),(.0660,.1262),(.047,.078),(.0258,.032),(.0250,.0)],72,I.enamel,.002); K.lathe((0,y,z-.0695),(0,0,-1),[(0,0),(0,.0165),(.026,.0165),(.027,.0135),(.029,.0135)],28,I.brass,.001)
    G.lathe((0,y,z-.098),(0,0,-1),BULB,36,ix('window_glass')); K.lathe((0,y,z-.098),(0,0,-1),[(0,.0040),(.012,.0034),(.028,.0026),(.030,0)],10,I.enamel,.001); K.tube(np.array([(.012*math.cos(a),y+.012*math.sin(a),z-.139) for a in np.linspace(.4,5.9,24)]),.00035,4,I.steel)
BULB=[(0,.0130),(.010,.0135),(.022,.0190),(.036,.0268),(.048,.0298),(.060,.0290),(.070,.0225),(.0755,.0120),(.0775,0)]
def glow(K): K.lathe((0,0,0),(0,0,-1),[(a+.0012,max(r-.0022,0)) for a,r in BULB[1:-1]]+[(.0750,0)],32,ix('lamp_glow'))
# ---- things of their own, taken along or opened by the story
def lunchbox(K):
    """the tin of a foreman: aluminium, dented, his name scratched into the lid. Zero point: middle of its foot"""
    m=I.alu; X,Y=.196,.128; g=np.random.default_rng(5); o=rrect(-X/2,-Y/2,X/2,Y/2,.030,8); n=len(o); t=np.roll(o,-1,0)-np.roll(o,1,0); nn=unit(np.stack([t[:,1],-t[:,0]],1)); R_=[(-.0045,.0),(-.0012,.0012),(0,.0045),(.0012,.054),(.0030,.0555),(.0030,.0600)]; V=np.array([[(*(p+q*d),z) for p,q in zip(o,nn)] for d,z in R_]); V=np.concatenate([V,V[:,:1]],1); dent=lambda P:P-np.stack([P[...,0]*0,np.sign(P[...,1])*.0035*np.exp(-((P[...,0]-.045)/.022)**2-((P[...,2]-.030)/.014)**2)*(P[...,1]<0),P[...,2]*0],-1); K.grid(dent(V),None,m,.5,np.repeat([[.5],[.8],[.8],[.5],[.7],[.7]],n+1,1),flip=True); K.add(np.c_[o+nn*-.0045,np.zeros(n)],ears(o)[:,::-1],(0,0,-1),o,m,.5)
    L=[(.0022,.0545),(.0040,.0548),(.0042,.0560),(.0040,.0705),(.0026,.0725),(-.0030,.0735),(-.0060,.0728),(-.0100,.0728),(-.0130,.0738)]; V=np.array([[(*(p+q*d),z) for p,q in zip(o,nn)] for d,z in L]); V=np.concatenate([V,V[:,:1]],1); K.grid(V,None,m,.5,np.repeat([[.3],[.7],[.8],[.7],[.95],[.8],[.4],[.4],[.7]],n+1,1),flip=True); q=o+nn*-.0130; p2,tri=fill(q,h=.012); sag=.0011*np.sin(p2[:,0]*31+1)*np.cos(p2[:,1]*37)-.0016*np.exp(-((p2[:,0]+.03)/.03)**2-((p2[:,1]-.02)/.02)**2); K.add(np.c_[p2,.0738+sag*np.clip(1-np.maximum(np.abs(p2[:,0])/(X/2-.013),np.abs(p2[:,1])/(Y/2-.013))**6,0,1)],tri,None,p2,m,.5,.5)
    K.push(None,(0,0,.0742)); scribble(K,'O. KOBEL',-.062,-.009,.0105,.0011,I.coal,31,.03,.0006,1.6); scribble(K,'31',.052,-.046,.0060,.0008,I.coal,32,.03,.0006); K.pop()
    for s in(1,-1):                                                                      # clips and the wire handle
        K.box((s*(X/2+.0035),0,.050),(.0022,.030,.030),r=.0008,m=I.steel,w=.5); K.tube(bend([(s*(X/2+.0050),-.012,.042),(s*(X/2+.0075),-.012,.066),(s*(X/2-.002),-.012,.0755),(s*(X/2-.002),.012,.0755),(s*(X/2+.0075),.012,.066),(s*(X/2+.0050),.012,.042)],.005,4),.0013,8,I.steel); K.box((s*(X/2+.0050),0,.045),(.0012,.022,.008),r=.0004,m=I.steel)
    H=curve([(-X/2-.0050,.0,.036),(-X/2-.012,-.035,.030),(-X/2+.030,-Y/2-.020,.016),(0,-Y/2-.024,.010),(X/2-.030,-Y/2-.020,.016),(X/2+.012,-.035,.030),(X/2+.0050,0,.036)],40); K.tube(H,.0017,8,I.steel); K.lathe((-.040,-Y/2-.0236,.0102),(1,0,0),[(0,.0025),(0,.0058),(.08,.0058),(.08,.0025)],14,I.oak,.0015,w=.6)
def crossword(K):
    """the newspaper of 13 February, folded, the puzzle upwards, the paper band as a bookmark. Zero point: middle of its foot"""
    w,h=.292,.226; u0,v0,u1,v1=pic.R['news']; vm=v1-(v1-v0)*.517; X,Y=np.meshgrid(np.linspace(-1,1,13),np.linspace(-1,1,11)); f=lambda k:.0016+.0021*k+.0011*np.sin(X*2.1+k)*np.cos(Y*1.7+k*2)+.0045*np.clip(X,0,1)**3*np.clip(Y,0,1)**2*(k>2)
    for k,(name,a,b) in enumerate((('newsback',0,1),('newsback',0,1),('newsback',0,1),('news',0,1))):
        r=(u0,vm,u1,v1) if name=='news' else pic.R[name]; K.grid(np.stack([X*w/2+.0012*(k%2)-.0006*k,Y*h/2+.0010*((k*3)%2),f(k)],-1),np.stack([r[0]+(X+1)/2*(r[2]-r[0]),r[1]+(Y+1)/2*(r[3]-r[1])],-1),I.sheet,.5,np.where((np.abs(X)>.99)|(np.abs(Y)>.99),.62,.5),.25)
    z=f(3); a=np.linspace(-np.pi/2,np.pi/2,7); K.grid(np.array([[(x*w/2,-h/2-.0042*math.cos(q),.0045+.0040*math.sin(q)) for x in np.linspace(-1,1,9)] for q in a]),np.stack(np.meshgrid(np.linspace(u0+.004,u1-.004,9),np.linspace(vm-.004,vm,7)),-1),I.sheet,.5,.7)
    K.push(rz(97),(.030,.082,.0098)); slip(K,'band',.215,.0239,0.,lambda X,Y:.0010*np.sin(X*3)+.0035*np.clip(X,0,1)**2,n=17); K.pop(); pencil(K,(.045,-.062,.0128),158,.118,I.red)
def paylist(K):
    """the typed list, folded twice and opened again. Zero point: its middle"""
    w,h=.187,.2645; u0,v0,u1,v1=pic.R['paylist']; X,Y=np.meshgrid(np.linspace(-1,1,9),np.linspace(-1,1,25)); t=(Y+1)*1.5; tri=np.abs((t+.0)%2-1); Z=.0012+.0085*(1-tri)*(.8+.3*X)+.0010*np.sin(X*3+Y*2); K.grid(np.stack([X*w/2,Y*h/2,Z],-1),np.stack([u0+(X+1)/2*(u1-u0),v0+(Y+1)/2*(v1-v0)],-1),I.sheet,.5,np.where((np.abs(X)>.99)|(np.abs(Y)>.99),.62,.5),.5)
def flags(K):
    """two signal flags, rolled up, in their holder of sheet metal on the wall uphill"""
    R,t=W('F',-.36,1.36); K.push(R,t); K.box((0,.13,.0012),(.150,.250,.0018),r=.0008,m=I.tinb); K.many([(x,y,.0021) for x in(-.062,.062) for y in(.02,.24)],(0,0,1),SCR,m=I.steel); g=np.random.default_rng(31)
    for x,tl,m,h in((-.036,-2.2,I.cover2,.745),(.037,3.1,I.rag,.722)):
        K.lathe((x,.006,.034),(0,1,0),[(0,0),(0,.0290),(.003,.0300),(.236,.0305),(.240,.0325),(.245,.0325),(.247,.0305),(.244,.0292),(.012,.0285),(.012,0)],40,I.tinb,.0006); K.push(rot((0,0,1),tl)@rot((1,0,0),2.),(x*1.05,.020,.034)); K.lathe((0,0,0),(0,1,0),[(0,0),(0,.0085),(.01,.0095),(h-.02,.0095),(h-.008,.0125),(h,.0110),(h+.003,0)],20,I.oak,.002,w=.35)
        b=np.linspace(0,2*np.pi,61); z=np.linspace(.020,.560,28); A,Z=np.meshgrid(b,z); q=(Z-.02)/.54; r0=.0170+.0065*np.sin(np.pi*np.clip(q*1.12,0,1))**.7+.0015*np.sin(q*9+x*50); r=r0+.0040*A/(2*np.pi)+.0011*np.sin(A*3+q*11)+.0008*np.sin(A*7-q*23); X=np.stack([r*np.cos(A),Z+.004*np.sin(A)*(q>.96),r*np.sin(A)],-1); K.grid(X,np.stack([A*.022,Z],-1),m,.5,.5+.25*(np.sin(A*3+q*11)>.5),0.,flip=True); e=X[-1]; K.grid(np.stack([e,e*[.45,1,.45]+[0,.0015,0]]),None,m,.5,.35,flip=True); K.tube(np.stack([X[:,0],X[:,-1]],1).mean(1)+[.0006,0,0],.0014,6,m)
        yy=.30+.05*(x>0); i=int((yy-.02)/.54*27); K.tube(X[i][:-1]*[1.05,1,1.05],.0021,7,I.strap,close=True); K.tube(curve([X[i][8]*[1.06,1,1.06],X[i][8]*[1.2,1,1.2]+[.004,-.02,.004],X[i][8]*[1.12,1,1.12]+[.002,-.060,.004]],10),.0018,6,I.strap); K.pop()
    K.pop()
def scans(c):
    """things of the time from the scans of Poly Haven (CC0), as models of their own inside the goods"""
    ax=lambda *q:np.array(q,float).T; g=lambda yaw,*k:rz(yaw)@(k[0] if k else E3)
    scan(c,'Lantern_01',(1.00,3.13,1.5005),35.,tint=(.80,.78,.74)); scan(c,'wooden_broom',(1.105,2.62,FL),axis=rot((0,1,0),7.)@rz(90),tint=(.80,.76,.70))
    scan(c,'small_oil_can_01',(.93,5.78,FL+.001),160.,tint=(.85,.85,.85)); scan(c,'round_spectacles',(-.835,4.135,1.8511),axis=rz(112)@rot((0,1,0),-6)@rot((1,0,0),1)); scan(c,'rusted_spade_01',(-1.02,5.76,FL+.001),axis=rot((1,0,0),8.)); [scan(c,'rubber_boots',(x,y,FL+.0005),a,tint=(.44,.35,.36),only=w) for x,y,a,w in((-.405,5.265,171.,'dirty_l'),(-.535,5.285,183.,'dirt_r'))]
def dress(K,G,S):
    """everything small, put where people left it. S: what sorting() gave back"""
    P=lambda R=None,t=(0,0,0):K.push(R,t); zt=1.8505; zd=1.8425; zb=1.5005; zs=2.2555
    cells(K,S); scatter(K); twine(K,(-.705,-1.27,zt)); jar(K,G,(-.80,-1.05,zt)); candle(K,(-.715,-.93,zt),.041,.0105,True,2)
    ledger(K,(-.895,4.03,zd),90); stampers(K,(-1.075,3.67,zd)); scale(K,(-1.05,4.44,zd),84); mug(K,(-.80,4.42,zd),200,None,3); pencil(K,(-.855,4.10,zd+.0165),62,.13,I.enamelb); [(P(rz(90+a),(x,y,zd+.0008+.0016*i)),env(K,n,.162,.114,.0016,.002),K.pop()) for i,(x,y,a,n) in enumerate(((-.80,3.70,8,0),(-.815,3.725,-14,8)))]
    mug(K,(.63,5.425,zs),-60); mug(K,(.745,5.418,zs),-100); mug(K,(.86,5.43,zs),-75,I.enamelg); thermos(K,(1.105,3.47,zb),150); K.lathe((1.00,5.43,zs),(0,0,1),[(0,0),(0,.040),(.002,.0415),(.108,.0415),(.110,.0425),(.112,.0415),(.112,.0395),(.004,.0395),(.004,0)],48,I.tin,.0008)
    K.rod((1.005,5.44,zs+.005),(1.040,5.40,zs+.165),.0020,8,I.alu); K.lathe((1.0405,5.3995,zs+.166),(.2,-.25,.95),[(0,0),(.004,.010),(.018,.013),(.034,.009),(.040,0)],16,I.alu,.003)
    stove(K); woodbox(K); scuttle(K,(-1.005,1.715,FL+.0026),200); poker(K); kettle(K,(STOVE[0]+.054,STOVE[1],FL+.7322),-28); [lamp(K,G,y) for y in LAMPS]
    # where she slept: suitcase, mug, candle ends, the stump of the pencil on the rail, her pass in the crack
    suitcase(K,(-1.105,-.215,FL),90); mug(K,(-.455,1.13,FL+.0003),20,None,5); [candle(K,(x,y,FL),h,.0105,False,q) for q,(x,y,h) in enumerate(((-.44,1.345,.017),(-.475,1.41,.009),(-.425,1.425,.026)))]; pencil(K,(-XI+.0165,1.325,1.9885),88,.052,I.red)
    R,t=W('L',1.488,UP0+RW+.0325,.0075); P(R@rot((1,0,0),-9)@rz(-2.5),t); slip(K,'pass',.0985,.0695,.0004,bow=lambda X,Y:.0032*(1-np.abs(X))+.0006*np.sin(Y*3),n=11); slip(K,'pass',.0985,.0695,-.0004,bow=lambda X,Y:.0032*(1-np.abs(X))+.0006*np.sin(Y*3),n=11,m=I.kraft); K.pop()
    # the cage
    flags(K); strongbox(K); skis(K); a=rz(180); o=np.array([.15,-6.089,FL])
    for (c,s,tw),r,q in zip(CRATES,('crate0','crate2','crate3'),(3,4,5)): P(a@rz(tw),o+a@np.array(c)); crate(K,s,r,q); K.pop()
    for (x,y,z),s,r,tw,q in(((.915,-5.24,FL),(.56,.42,.35),'crate4',-88,6),((.930,-5.21,FL+.366),(.46,.36,.29),'crate1',-94,7)): P(rz(tw),(x,y,z)); crate(K,s,r,q); K.pop()
    for (x,y,z),s,tw,q,l in(((.985,-4.70,FL),(.40,.28,.20),-86,1,'letter19'),((1.00,-4.69,FL+.2015),(.31,.22,.13),-97,2,'letter2'),((.975,-4.71,FL+.333),(.22,.16,.09),-80,3,'letter7'),((.955,-5.20,FL+.366+.3055),(.33,.25,.12),-83,4,'letter12')): P(rz(tw),(x,y,z)); parcel(K,s,q,l); K.pop()
    R,t=W('R',2.26,2.412); P(R,t); bighook(K,(0,0,0)); K.pop(); bucket(K,(XI-.089,2.26,2.399-.363),90)
    [book(K,p,yw,s,m) for p,yw,s,m in(((-1.00,5.27,2.1445),86,(.205,.29,.034),None),((-1.005,5.275,2.1785),81,(.18,.25,.022),I.cover2))]
LAMPS=(-1.90,3.30); CRATES=(((-.42,-.05,0),(.68,.44,.385),3.),((.34,.0,0),(.62,.46,.445),-4.),((-.05,-.02,.462),(.70,.40,.325),6.))
