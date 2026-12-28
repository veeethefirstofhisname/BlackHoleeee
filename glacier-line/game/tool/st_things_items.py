"""what one is given and carries: letters, envelopes, keys, map, photograph, pay list, lamp. Zero point in the middle, lying flat, seen from above with the upper edge to +y"""
from st_things_shape import *
from st_things_rail import print_
FOLD=dict(l01=dict(h=[.5],v=[.42]),l03=dict(h=[.33,.655]),l04=dict(h=[.33,.655]),l05=dict(h=[.33,.655]),l07=dict(h=[.33,.655]),l22=dict(h=[.33,.655]),l12=dict(h=[.34,.67]),l18=dict(h=[.5]),l19=dict(h=[.5]))
def letter(K,i):
    """the open sheet with its folds"""
    n='l%02d'%i; f=FOLD.get(n,dict(h=[.5],v=[.5])); back={'l12':'l12b','l07':'blank2'}.get(n,'blank'); paper(K,n,back,z=folds(**f,d=.0035,curl=.0016,seed=i),n=(25,33))
    if n=='l08':                                                                         # three hundred francs lie on the letter, fanned out
        for k in range(3): a=-16+13*k; K.push(rot((0,0,1),a),(.004+.010*k,-.058+.006*k,.0048+.0009*k)); paper(K,'note%d'%(k+1),z=folds(h=[.5],v=[.5],d=.0016,seed=k+3),n=(17,9)); K.pop()
    if n=='l21': K.push(rot((0,0,1),4),(.058,-.012,-.0034)); paper(K,'l21b','blank',z=folds(h=[.5],v=[.5],d=.003,seed=3),n=(17,25)); K.pop()
def envelope(K,i):
    """front with address and stamp, behind it the flaps. The big ones are thicker"""
    n='e%02d'%i; s,q,(w,h)=pic.R[n]; g=np.random.default_rng(i)
    if i==12: paper(K,n,'l12b',z=folds(h=[.5],d=.0010,seed=2),n=(17,13),th=.0011); K.box((0,-h/2+.0009,.0002),(w*.99,.0020,.0014),m=SHEET['letters_3'],r=.0006) if 0 else None; return
    t=.0021 if w>.2 else .0015 if i!=20 else .0125; X,Y=np.meshgrid(np.linspace(-1,1,17),np.linspace(-1,1,13)); b=(1-X**6)*(1-Y**6); up=t*(.52*b*(1+.10*np.sin(2.1*X+i)*np.cos(1.7*Y)))+.00022; lift=.0010*(np.maximum(X*(1 if i%2 else -1),0)*np.maximum(Y*(1 if i%3 else -1),0))**3; e=np.where((np.abs(X)>.985)|(np.abs(Y)>.985),.70,.5)
    K.grid(np.stack([X*w/2,Y*h/2,up+lift],-1),np.stack([q[0]+(X+1)/2*(q[2]-q[0]),q[1]+(Y+1)/2*(q[3]-q[1])],-1),SHEET[s],.5,e)
    # the paper of the back: the same sheet, taken from the empty lower left of the front
    ub=lambda x,y:np.stack([q[0]+(q[2]-q[0])*(.05+.32*(x/w+.5)),q[1]+(q[3]-q[1])*(.05+.33*(y/h+.5))],-1) if i not in(3,7,9,15,20,22) else np.stack([q[0]+(q[2]-q[0])*(.42+.30*(x/w+.5)),q[1]+(q[3]-q[1])*(.03+.15*(y/h+.5))],-1)
    dn=-(up-.0002)-.0002; K.grid(np.stack([X*w/2,Y*h/2,dn+lift],-1),ub(X*w/2,Y*h/2),SHEET[s],.5,e,flip=True)
    zb=lambda x,y:-(t*.52*(1-(2*x/w)**6)*(1-(2*y/h)**6))-.0002
    def flap(P,off,r=.006):
        Q,N,_=fil(P,r,4); Q=Q if area(Q)>0 else Q[::-1]; v,f=fill(Q,h=.012); v=v; z=zb(np.clip(v[:,0],-w/2,w/2),np.clip(v[:,1],-h/2,h/2))-off; from scipy.spatial import cKDTree; d=cKDTree(Q).query(v)[0]; z=z-.0003*np.clip(1-d/.004,0,1)*0; K.add(np.c_[v,z],f[:,::-1],(0,0,-1.),ub(v[:,0],v[:,1]),SHEET[s],.62,np.where(d<.0012,.75,.5)); k=len(Q); zz=zb(np.clip(Q[:,0],-w/2,w/2),np.clip(Q[:,1],-h/2,h/2)); a=np.arange(k); K.add(np.concatenate([np.c_[Q,zz-off],np.c_[Q,zz+.0001]]),np.stack([a,(a+1)%k,k+(a+1)%k,k+a],1)[:,::-1],None,ub(np.r_[Q[:,0],Q[:,0]],np.r_[Q[:,1],Q[:,1]]),SHEET[s],.5,.6)
    if w>.2: flap([(-w/2+.001,h/2-.0005),(-w/2+.014,h/2-.036),(w/2-.014,h/2-.036),(w/2-.001,h/2-.0005)],.0007); flap([(-.008,-h/2+.002),(.008,-h/2+.002),(.008,h/2-.030),(-.008,h/2-.030)],.0003,.001)
    else: m_=.10*h; flap([(-w/2+.001,-h/2+.0008),(w/2-.001,-h/2+.0008),(w*.10,-h*.04),(-w*.10,-h*.04)],.0004,.012); flap([(-w/2+.0015,h/2-.0005),(-w*.07,-h*.10),(w*.07,-h*.10),(w/2-.0015,h/2-.0005)],.0008,.014)
    if i==22: K.lathe((0,-h*.02+h/2-.034,zb(0,.02)-.0007),(0,0,-1),[(0,.0135),(.0012,.0130),(.0020,.0095),(.0014,.0085),(.0016,0)],26,I.red,.0008)
def bee_box(K):
    """the little box of the queen bee: a block of lime wood with three drilled chambers, wire gauze, and a corner gnawed through from the inside"""
    L,W,H=.078,.032,.017; x=np.linspace(-L/2,L/2,60); K.box((0,0,-H/2+.0024),(L,W,.0048),m=I.pine,r=.0012); cx=(-.024,0.,.024); ring_=[(c+.0115*math.cos(t),.0115*math.sin(t)) for c in cx for t in np.arange(32)*2*np.pi/32]; hs=[ring_[i*32:(i+1)*32] for i in range(3)]
    g=np.random.default_rng(3); bite=[(L/2,-W/2+.0135),(L/2-.0022,-W/2+.0120),(L/2-.0040,-W/2+.0122),(L/2-.0062,-W/2+.0098),(L/2-.0058,-W/2+.0074),(L/2-.0086,-W/2+.0060),(L/2-.0080,-W/2+.0036),(L/2-.0108,-W/2+.0024),(L/2-.0118,-W/2)]; K.plate([(-L/2,-W/2)]+bite[::-1]+[(L/2,W/2),(-L/2,W/2)],H-.0048,(0,0,-H/2+.0048),holes=hs,m=I.pine,r=.0006,cr=.0004)
    [K.tube([(-L/2+.004,y,H/2+.0003),(L/2-.012,y,H/2+.0003)],.00022,5,I.brass) for y in np.arange(-W/2+.003,W/2-.002,.0022)]; [K.tube([(q,-W/2+.003,H/2+.0006),(q,W/2-.003,H/2+.0006)],.00022,5,I.brass) for q in np.arange(-L/2+.004,L/2-.012,.0022)]
    for q,y in((-L/2+.004,-.010),(-L/2+.004,.010),(L/2-.013,.010),(-.012,.0135),(.012,-.0135)): K.lathe((q,y,H/2+.0004),(0,0,1),[(0,.0019),(.0004,.0016),(.0006,0)],10,I.steel)
    P=[(L/2-.004+g.normal(0,.004),-W/2+.002+g.normal(0,.004),-H/2-.0001+.0003*g.random()) for _ in range(0)]
# ---- keys
def cutkey(K,teeth,L,w,th,m,x0=.0):
    """a key blade along -y with its cuts and its milled groove"""
    g=np.random.default_rng(teeth); n=9; e=[]; y=-.006
    for i in range(n): d=[0,.0008,.0016,.0024,.0012][g.integers(0,5)]; e+=[(w/2-d,y),(w/2-d,y-.0011)]; y-=(L-.012)/n
    P=[(-w/2,.004),(-w/2,-L+.003),(-w/2+.003,-L),(w/2-.0035,-L+.0015)]+e[::-1]+[(w/2,.004)]; P=np.array(P)+[x0,0]; K.plate(P if area(P)>0 else P[::-1],th,(0,0,-th/2),m=m,r=.0003,cr=.0002); [K.box((x0-w*.12,-L/2+.002,s*th/2),(w*.20,L-.010,.0003),m=I.black,r=.0001) for s in(-1,1)]
def ringof(K,r,p,R=np.eye(3),d=.0009,m=None):
    t=np.linspace(0,4*np.pi,72); K.tube((np.stack([r*np.cos(t),r*np.sin(t),(t/(4*np.pi)-.5)*2*d],1))@np.asarray(R).T+p,d,8,I.chrome if m is None else m)
def car_key(K):
    """the key of the blue car of the café: black grip without a name, and a tag of leather with a coffee bean punched into it"""
    K.push(rot((0,0,1),8),(.004,.0,.0042)); K.plate(fil([(-.0125,.0),(.0125,.0),(.0135,.016),(.010,.040),(-.010,.040),(-.0135,.016)],.006,5)[0],.0070,(0,0,-.0035),holes=[[(-.0035,.033),(.0035,.033),(.0035,.0355),(-.0035,.0355)]],hr=.0012,m=I.rubber,r=.0016,seg=4); K.box((0,.014,.0036),(.0135,.0165,.0005),m=I.lacq,r=.0002); K.box((0,.014,-.0036),(.0135,.0165,.0005),m=I.lacq,r=.0002); cutkey(K,7,.043,.0088,.0021,I.chrome); K.pop()
    c=np.array((-.004,.0465,.0036)); ringof(K,.0125,c+[0,.002,0],rot((1,0,0),7)); g=[(-.0135,0),(.0135,0),(.0155,.030),(.0115,.052),(-.0115,.052),(-.0155,.030)]; K.push(rot((0,0,1),-28),(.0065,.0500,.0020)); K.plate(g,.0030,(0,0,-.0010),holes=[[(.0032*math.cos(t),.006+.0032*math.sin(t)) for t in np.arange(20)*2*np.pi/20]],cr=.006,m=I.leather,r=.0010,seg=4); t=np.linspace(0,2*np.pi,40)[:-1]; K.add(np.c_[.0058*np.cos(t),.030+.0085*np.sin(t),0*t+.00215],ears(np.c_[.0058*np.cos(t),.030+.0085*np.sin(t)]),(0,0,1),None,I.black,.5,.3); q=np.linspace(-1,1,14); K.tube(np.c_[.0012*np.sin(q*2.6),.030+.0072*q,0*q+.0022],.0005,5,I.leather); n=54; o=fil([(p[0]*.86,.0025+(p[1]-.026)*.93+.0235) for p in g],.0055,6)[0]; d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.concatenate([o,o[:1]]),axis=0),axis=1))]; o=np.concatenate([o,o[:1]]); s=np.linspace(0,d[-1],n+1)[:-1]; P=np.stack([np.interp(s,d,o[:,0]),np.interp(s,d,o[:,1])],1); T=unit(np.roll(P,-1,0)-P); [K.tube([(*(p-t_*.0009),.0021),(*(p+t_*.0009),.0021)],.00042,5,I.strap) for p,t_ in zip(P,T)]; K.pop()
def jeep_key(K):
    """the key of the green jeep: worn steel head, on a piece of baler twine with a bell of the smallest calf"""
    K.push(rot((0,0,1),-14),(-.004,0,.0015)); t=np.linspace(-.25*np.pi,1.25*np.pi,28); K.plate(np.concatenate([np.stack([.0125*np.cos(t),.016+.0125*np.sin(t)],1),[(-.0044,.002),(.0044,.002)]]),.0022,(0,0,-.0011),holes=[[(.0036*math.cos(q),.0215+.0036*math.sin(q)) for q in np.arange(20)*2*np.pi/20]],m=I.steel,r=.0005); cutkey(K,3,.040,.0082,.0021,I.steel); K.pop()
    a=np.array((-.004,.0215,.0020)); P=line([a+[.0015,-.0045,.0018],a+[.004,.002,.0030],a+[.012,.018,.0012],a+[.004,.036,.0012],a+[-.012,.046,.0014],a+[-.022,.036,.0012],a+[-.010,.018,.0013],a+[-.001,.004,.0030],a+[-.0010,-.0045,-.0012]],80); [K.tube(P+.0011*np.stack([np.cos(q:=np.linspace(0,60,80)+o),np.sin(q),.5*np.sin(q)],1)*[1,1,.55],.0011,6,I.strap) for o in(0,2.1,4.2)]
    c=np.array((-.018,.071,.0135)); d=unit((.25,-1,.08)); prof=[(0,.0),(.0,.0060),(.003,.0085),(.013,.0100),(.021,.0125),(.0235,.0136),(.0232,.0124),(.0205,.0112),(.012,.0088),(.004,.0072),(.0035,0)]; K.lathe(c-d*.0235*0,-d,prof,36,I.brass,.0006); t=np.linspace(0,np.pi,14); X=frame(d)[:,0]; K.tube(c+X*(.0042*np.cos(t))[:,None]+d*(.0058*np.sin(t))[:,None],.0011,8,I.brass); K.tube([c-d*.004,c-d*.0225],.0007,6,I.iron); K.lathe(c-d*.0205,-d,[(0,0),(.001,.0022),(.0035,.0030),(.006,.0020),(.007,0)],14,I.iron)
def siding_key(K):
    """an old key with a bit, on a chain round the neck: post seven"""
    K.tube([(0,.012,.0035),(0,-.050,.0035)],.0034,18,I.steel); K.lathe((0,.011,.0035),(0,-1,0),[(0,.0036),(.001,.0054),(.003,.0058),(.005,.0044),(.0062,.0054),(.0085,.0050),(.010,.0034)],24,I.steel); K.lathe((0,-.049,.0035),(0,-1,0),[(0,.0034),(.004,.0033),(.005,0)],16,I.steel); K.plate([(.002,-.046),(.0155,-.046),(.0155,-.0415),(.0110,-.0415),(.0110,-.0390),(.0155,-.0390),(.0155,-.0330),(.0095,-.0330),(.0095,-.0305),(.002,-.0305)],.0034,(0,0,.0018),m=I.steel,r=.0004)
    t=np.linspace(0,2*np.pi,49)[:-1]; K.tube(np.stack([.0125*np.sin(t)*(1+.12*np.cos(t)),.0235+.0125*np.cos(t),0*t+.0035],1),.0027,12,I.steel,close=True); P=line([(0,.034,.0035),(.020,.046,.0014),(.038,.020,.0014),(.034,-.022,.0014),(.050,-.050,.0014),(.020,-.066,.0014),(-.026,-.060,.0014),(-.040,-.020,.0014),(-.030,.026,.0014),(-.010,.044,.0014),(0,.034,.0036)],300); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; s=np.arange(0,d[-1],.0030); Q=np.stack([np.interp(s,d,P[:,i]) for i in range(3)],1); b=MK(1); b.lathe((0,0,-.0011),(0,0,1),[(0,0),(.0003,.0007),(.0011,.0011),(.0019,.0007),(.0022,0)],8,I.steel); K.many(Q,(0,0,1),b)
    K.push(rot((0,0,1),-20),(-.030,-.052,.0012)); K.plate([(-.013,-.009),(.013,-.009),(.013,.009),(-.013,.009)],.0010,cr=.004,m=I.brass,r=.0003); label(K,'POST 7',.0050,(0,0,.0010),(1,0,0),(0,1,0),I.black,.0002); K.pop()
def map_sheet(K):
    """sheet seven of the plan with the siding: folded twice each way, taken out of its drawer"""
    paper(K,'map','map_back',z=folds(h=[.5],v=[.25,.5,.75],d=.0065,curl=.004,seed=7),n=(41,25))
def photo_1974(K):
    """the print itself, a little curled, with its white edge; on the back a stamp and a date"""
    paper(K,'night','night_back',z=lambda X,Y:.0052*(X**2*.75+.25*Y**2)+.0006*X*Y-.0024,n=(25,19),th=.0004)
def pay_list(K): paper(K,'pay','blank',z=folds(h=[.33,.66],v=[],d=.004,curl=.002,seed=5),n=(21,29))
def paper_band(K,name='band_loose'):
    """a band as it falls out of the watch: still bent where it went round the notes"""
    s,q,(w,h)=pic.R[name]; U,V=np.meshgrid(np.linspace(-1,1,49),np.linspace(-1,1,3)); z=.0060*np.exp(-((U+.57)/.05)**2)+.0045*np.exp(-((U-.75)/.05)**2)+.0050*np.abs(U)**3+.0008*np.sin(9*U); P=np.stack([U*w/2,V*h/2,z],-1)
    for sg in(1,-1): f=pic.R['tape'][1]; uv=np.stack([q[0]+(U+1)/2*(q[2]-q[0]),q[1]+(V+1)/2*(q[3]-q[1])],-1) if sg>0 else np.stack([f[0]+(U+1)/2*(f[2]-f[0]),f[1]+(V+1)/2*(f[3]-f[1])],-1); K.grid(P+[0,0,sg*.0001],uv,I.docs,.5,np.where(np.abs(V)>.9,.64,.5),flip=sg<0)
def bundle(K,n=100,name='band_house'):
    """one hundred notes of one hundred francs with the band round them"""
    w,h,t=.170,.088,.0118; g=np.random.default_rng(6); N=26
    for i in range(N): z=t*(i+.5)/N; dx,dy=g.normal(0,.00035,2); s,q,_=pic.R['bellnote']; b=t/N; x0,x1,y0,y1=-w/2+dx,w/2+dx,-h/2+dy,h/2+dy; K.box((dx,dy,z),(w,h,b*.92),m=I.kraft if 0 else I.docs,r=.00008,tc=None) if 0 else None; sag_=lambda x:.0010*(1-(2*x/w)**2)
    # the stack: pages at the sides, a note above and below, pulled in by the band
    X=np.linspace(-1,1,33); top=lambda x:t/2*(1+.10*np.abs(x)**2.2)-.0011*np.exp(-(x/.17)**2); 
    for sg in(1,-1): U,V=np.meshgrid(X,np.linspace(-1,1,5)); s,q,_=pic.R['bellnote']; P=np.stack([U*w/2,V*h/2,t/2+sg*top(U)],-1); u=(U+1)/2 if sg>0 else (1-U)/2; K.grid(P,np.stack([q[0]+u*(q[2]-q[0]),q[1]+(V+1)/2*(q[3]-q[1])],-1),I.docs,.5,.5,flip=sg<0)
    f=pic.R['pages'][1]
    for sg in(1,-1):
        U,V=np.meshgrid(X,np.linspace(-1,1,N*2+1)); jag=np.repeat(g.normal(0,.00030,N*2+1)[:,None],33,1); K.grid(np.stack([U*w/2,sg*(h/2)+jag*sg,t/2+V*top(U)],-1),np.stack([f[0]+(U+1)/2*(f[2]-f[0]),f[1]+(V+1)/2*(f[3]-f[1])],-1),I.docs,.5,.5,flip=sg>0); U,V=np.meshgrid(np.linspace(-1,1,9),np.linspace(-1,1,N*2+1)); jag=np.repeat(g.normal(0,.00030,N*2+1)[:,None],9,1); K.grid(np.stack([sg*w/2+jag*sg,U*h/2,t/2+V*top(1.)],-1),np.stack([f[0]+(U+1)/2*.5*(f[2]-f[0]),f[1]+(V+1)/2*(f[3]-f[1])],-1),I.docs,.5,.5,flip=sg<0)
    s,q,(L,bw)=pic.R[name]; o,_,_=fil([(-h/2-.0004,-.0004),(h/2+.0004,-.0004),(h/2+.0004,t-.0018+.0006),(-h/2-.0004,t-.0018+.0006)],.0010,2); o=np.concatenate([o,o[:1]]); c=t/2+(o[:,1]-t/2+.0)*.94; c=np.where(o[:,1]>t/2,t-.0008,.0010-.0002); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.c_[o[:,0],c],axis=0),axis=1))]; st=(d-(h/2+.0004)*1.0)/d[-1]; bx=np.array([-bw/2,bw/2]); P=np.stack([np.stack([np.full(len(o),b),o[:,0],c],1) for b in bx],1); v=(d/d[-1])%1; 
    uv=np.stack([np.stack([q[0]+np.clip((d/d[-1]*.95+.40)%1.0001,0,1)*(q[2]-q[0]),np.full(len(o),q[1]+(q[3]-q[1])*k)],1) for k in(0,1)],1); K.grid(P,uv,I.docs,.5,.62,flip=True)
def hand_lamp(K):
    """the strong hand lamp of the driver, cold white: aluminium body, handle above, big lens in front (+y), a lever behind the thumb. Lies along y, zero point: the middle of the body"""
    r=.034; K.lathe((0,-.075,0),(0,1,0),[(0,0),(0,r*.90),(.005,r),(.022,r),(.024,r*.955),(.030,r*.955),(.032,r),(.096,r),(.100,r*.955),(.106,r*.955),(.110,r*1.02),(.128,r*1.42),(.146,r*1.56),(.166,r*1.60),(.170,r*1.56),(.170,r*1.40),(.163,r*1.38)],72,I.alu,.0012,seg=3)
    for k in range(12): a=k*math.pi/6; K.cyl((.0545*math.cos(a),.070,.0545*math.sin(a)),(.0545*math.cos(a),.0885,.0545*math.sin(a)),.0042,12,m=I.rubber)
    K.lathe((0,.088,0),(0,-1,0),[(0,r*1.385),(.012,r*1.20),(.026,r*.80),(.036,r*.36),(.038,r*.10),(.038,0)],56,I.chrome,.002); [K.lathe((.0108*math.cos(a),.0565,.0108*math.sin(a)),(0,1,0),[(0,.0042),(.0016,.0040),(.0030,.0024),(.0034,0)],18,I.enamel,.0006) for a in np.arange(4)*np.pi/2]
    K.lathe((0,.0885,0),(0,1,0),[(0,0),(0,r*1.375),(.0022,r*1.375),(.0030,r*1.0),(.0036,0)][::1],56,I.glass,.0004); K.tube(np.stack([r*1.47*np.cos(t:=np.linspace(0,2*np.pi,57)[:-1]),0*t+.0935,r*1.47*np.sin(t)],1),.0038,12,I.rubber,close=True)
    H=bend([(0,-.062,r-.004),(0,-.062,r+.046),(0,.030,r+.046),(0,.052,r-.002)],.022,8); K.sweep(fil([(-.011,-.0075),(.011,-.0075),(.011,.0075),(-.011,.0075)],.005,4),H,(0,1,.01),m=I.rubber,cap=.003); [K.box((0,y,r+.0540),(.018,.0032,.0022),m=I.rubber,r=.0008) for y in np.arange(-.036,.016,.0072)]
    K.box((0,.034,r+.050),(.0125,.020,.008),R=rot((1,0,0),-24),m=I.red,r=.0025,seg=2); K.lathe((0,-.075,0),(0,-1,0),[(0,r*.74),(.004,r*.74),(.0055,r*.68),(.0055,0)],48,I.black,.001); [K.cyl((x,-.0785,0),(x,-.0825,0),.0035,14,m=I.brass) for x in(-.010,.010)]; ringof(K,.013,np.array((0,-.082,.020)),rot((0,1,0),90),.0011,I.steel); K.box((0,-.082,.007),(.010,.005,.007),m=I.alu,r=.001)
    label(K,'614',.011,(r*1.0005,.0,0),(0,1,0),(0,0,1),I.enamel,.0004)
def hand_lamp_glow(K):
    """its light when it burns"""
    r=.034; K.lathe((0,.0905,0),(0,1,0),[(0,r*1.33),(.0014,r*1.0),(.0020,0)],48,I.glow_lamp); 
