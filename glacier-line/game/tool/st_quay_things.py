"""what people have put on the quay and in front of their houses, one function per model. Models look along +y, x to the right; zero = the foot on the ground"""
from st_quay_mat import *; from st_houses_small import bush; from st_houses_room import blossom
_rot=rot; rot=lambda ax,a:_rot({'x':'u','y':'o'}.get(ax,ax),a)
X_,Y_,Z_=np.eye(3); TH={}; cs=lambda a:np.array([math.cos(a),math.sin(a),0.])
def own(n,*v):
    def w(fn):
        if v: [TH.__setitem__('%s_%d'%(n,i),lambda c,x=x,i=i:fn(c,x,i)) for i,x in enumerate(v)]
        else: TH[n]=fn
        return fn
    return w
def models(): return TH
def flatbar(K,P,w,t,m,side=X_):
    """a flat iron along the points P, its broad side across `side`"""
    P=np.asarray(P,float); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); s=np.asarray(side,float); K.sweep([(-w/2+.001,-t/2),(w/2-.001,-t/2),(w/2,-t/2+.001),(w/2,t/2-.001),(w/2-.001,t/2),(-w/2+.001,t/2),(-w/2,t/2-.001),(-w/2,-t/2+.001)],[(p,s,np.cross(d,s)) for p,d in zip(P,T)],hi[m]); q=len(P)*8; b=len(K.V)-1; v=K.V[b]
    for e in(0,len(P)-1): K.add(v[e*8:e*8+8],[[7-j for j in(0,1,2,3)],[7-j for j in(3,4,5,6)],[7-j for j in(6,7,0,3)]] if e else [[0,1,2,3],[3,4,5,6],[6,7,0,3]],m)
def bolt(K,p,d,r=.009,m='q_iron'): K.lathe(p,d,[(-.002,r*1.6),(.002,r*1.6),(.003,r),(.009,r),(.010,r*.8),(.0102,0)],6,m)
def ropeline(K,P,r=.011,n=8,strands=3,pitch=.055,m='q_rope'):
    """a laid rope: strands that wind round each other"""
    P=np.asarray(P,float); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; k=max(int(d[-1]/(pitch/7)),4); u=np.linspace(0,d[-1],k); Q=np.stack([np.interp(u,d,P[:,i]) for i in range(3)],1); T=np.gradient(Q,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True)+1e-9; e=np.cross(T,Z_); bad=np.linalg.norm(e,axis=1)<.2; e[bad]=np.cross(T[bad],X_); e/=np.linalg.norm(e,axis=1,keepdims=True); f=np.cross(T,e)
    for s in range(strands): a=u/pitch*2*np.pi+s*2*np.pi/strands; K.tube(Q+(e*np.cos(a)[:,None]+f*np.sin(a)[:,None])*r*.52,r*.56,5,m,a=.5)
def sag(a,b,s,n=30): a,b=np.asarray(a,float),np.asarray(b,float); t=np.linspace(0,1,n); P=a+(b-a)*t[:,None]; P[:,2]-=4*s*t*(1-t); return P
def pose(c,asset,**k): return scan(c,asset,**k)
# ================================================================ benches, bins, tubs
@own('bench','new','old')
def bench(c,kind,i):
    g=seed(20+i); K=HK(); L=1.92; m='q_red' if not i else 'q_red'; S=[(.235,.440,6),(.162,.452,2),(.089,.452,-1),(.016,.446,-4),(-.057,.437,-8)]; Bk=[(-.170,.560,-104),(-.196,.668,-104),(-.222,.776,-105),(-.250,.872,-107)]
    for j,(y,z,an) in enumerate(S+Bk):
        R=rot('x',math.radians(an))@rot('y',g.normal(0,.0022)); wd=.066 if j<5 else .076; K.box((g.normal(0,.002),y,z),(L+g.normal(0,.002),wd,.034),R,.008,m if not(i and j==6) else 'fence',a=g.random())
        for x in(-.70,.70): K.lathe(np.array([x,y,z])+R[:,2]*.0165,R[:,2],[(-.001,.011),(.001,.011),(.0045,.007),(.0055,0)],12,'galv' if 'galv' in hi else 'steel')
    for x in(-.70,.70):                                                               # cast feet: one curved piece, ribbed, with claws
        for P,w,t in(((.285,.0),(.262,.09),(.215,.21),(.205,.33),(.255,.415)),.046,.018),(((-.315,.0),(-.268,.09),(-.170,.22),(-.128,.34),(-.140,.43),(-.182,.56),(-.215,.70),(-.262,.905)),.046,.018),(((.262,.424),(.10,.434),(-.06,.418),(-.150,.40)),.046,.016),(((.215,.21),(.10,.262),(-.04,.262),(-.166,.225)),.034,.013): flatbar(K,np.c_[np.full(26,x),spl(np.array(P),26)],w,t,'q_cast')
        for y in(.285,-.315): K.box((x,y,.012),(.075,.10,.024),None,.008,'q_cast'); bolt(K,(x,y+.028*(1 if y>0 else -1),.022),Z_,.008)
    fin(c,'bench',K)
@own('bin')
def bin_(c):
    seed(24); K=HK(); K.lathe((0,-.20,-.05),Z_,[(0,.032),(.05,.032),(.055,.030),(1.12,.030),(1.13,.022),(1.14,0)],24,'galvanised' if 'galvanised' in hi else 'zinc'); K.lathe((0,0,.34),Z_,[(.015,0),(.0,.02),(0,.165),(.012,.176),(.50,.188),(.505,.194),(.515,.194),(.52,.188),(.52,.180),(.06,.170),(.05,0)],56,'q_green'); [K.lathe((0,0,z),Z_,[(-.012,.186),(-.010,.192),(.010,.192),(.012,.186)],56,'q_green') for z in(.46,.70)]
    a=np.linspace(-.08,np.pi+.08,25); X=[]
    for r,zz in((.0,.255),(.08,.245),(.15,.205),(.192,.14),(.205,.06)): X.append(np.stack([r*np.cos(np.linspace(0,2*np.pi,57)),r*np.sin(np.linspace(0,2*np.pi,57)),np.full(57,.90+zz)],1))
    K.grid(np.array(X),'q_green'); K.grid(np.array(X)*[.985,.985,1]-[0,0,.004],'dark',flip=True)
    for sd in(-1,1): flatbar(K,[(sd*.19,-.02,.80),(sd*.200,-.02,.90),(sd*.203,-.02,.97)],.03,.004,'q_green',side=Y_)
    for z in(.42,.78): flatbar(K,[(0,-.17,z),(0,-.232,z)],.05,.005,'zinc'); 
    K.box((.05,.03,.84),(.12,.15,.02),rot('x',.5),.004,'paper'); K.box((-.06,-.04,.83),(.10,.16,.05),rot('z',.6)@rot('y',.4),.01,'redp'); K.box((.02,-.09,.835),(.16,.07,.06),rot('z',-.4),.012,'paper'); fin(c,'bin',K)
@own('tub','petal','petal2','daisy')
def tub(c,m,i):
    g=seed(30+i); K=HK(); r0,r1,h=.23,.285,.40; n=20
    for j in range(n):
        a0,a1=2*np.pi*j/n+.008,2*np.pi*(j+1)/n-.008; P=[]
        for z,q in((0,r0),(.12,(r0+r1)/2+.016),(.27,r1+.006),(h+g.normal(0,.004),r1)): P.append([[q*math.cos(a),q*math.sin(a),z] for a in np.linspace(a0,a1,4)])
        P=np.array(P); al=g.random(); K.grid(P,'q_pile',np.full(P.shape[:2],al),flip=True); I=P*[.90,.90,1]; K.grid(np.stack([P[-1],I[-1]]),'q_pile',np.full((2,4),al),flip=True); K.grid(I[1:],'q_pile',np.full((3,4),al))
    for z,q in((.07,r0+.026),(.30,r1+.008)): K.lathe((0,0,z),Z_,[(-.018,q-.004),(-.016,q),(.016,q+.003),(.018,q-.001)],48,'q_iron')
    a=np.linspace(0,2*np.pi,25); K.grid(np.stack([np.stack([r*np.cos(a),r*np.sin(a),h-.05+.012*np.sin(3*a+r*40)],1) for r in(.001,.12,.262)]),'soil',flip=True); bush(K,0,0,h-.03,.30,.30,g,m,nl=640,nf=60 if m!='daisy' else 80,lf=.024)
    for j in range(5): a_=g.uniform(0,6.28); bush(K,.24*math.cos(a_),.24*math.sin(a_),h-.10,.14,.16,g,m,nl=120,nf=11,lf=.022)
    fin(c,'tub',K)
# ================================================================ the harbour
@own('ring')
def ring(c):
    """iron ring in the wall: zero = the face of the wall, +y to the water"""
    seed(40); K=HK(); K.box((0,.004,0),(.13,.014,.13),rot('y',.08),.006,'q_iron'); K.tube([(0,.0,.012),(0,.045,.022),(0,.066,.0),(0,.045,-.022),(0,.0,-.012)] if 0 else spl([(-.0,.0,.026),(0,.045,.026),(0,.068,0),(0,.045,-.026),(0,.0,-.026)],22),.012,12,'q_iron'); a=np.linspace(0,2*np.pi,41)[:-1]; K.tube(np.stack([.078*np.cos(a),.058+.012*np.sin(a),-.066+.078*np.sin(a)],1),.0105,12,'q_iron',close=True); [bolt(K,(x,.010,z),Y_,.008) for x in(-.045,.045) for z in(-.045,.045)]; fin(c,'ring',K)
@own('ironladder')
def ironladder(c):
    """ladder down the wall: zero = the edge of the blocks at the level of the water, handles above the quay"""
    seed(41); K=HK(); y=.10
    for sd in(-1,1):
        x=sd*.21; K.tube(spl([(x,-.34,1.31),(x,-.33,1.62),(x,-.20,1.86),(x,.0,1.90),(x,y,1.74),(x,y,1.4),(x,y,1.0),(x,y+.02,.3),(x,y+.05,-.5),(x,y+.07,-1.0)],70),.0185,16,'q_iron'); K.lathe((x,-.34,1.300),Z_,[(0,.05),(.008,.05),(.012,.03)],20,'q_iron')
        for z in(.85,.05,-.75): flatbar(K,[(x,y+.03,z),(x,y-.09-(.1 if z<1 else 0)*0,z)],.04,.010,'q_iron')
    for j,z in enumerate(np.arange(-.92,1.30,.28)): yy=y+.028*(1.02-z) if z<1 else y; K.tube([(-.21,yy,z),(.21,yy,z)],.013,14,'q_iron')
    fin(c,'ladder',K)
@own('pile',(.115,2.05,0),(.125,1.88,1),(.108,1.96,2))
def pile(c,q,i):
    """oak pile rammed in front of the wall: zero = level of the water"""
    r,top,k=q; g=seed(44+i); K=HK(); n=40; Z=np.r_[np.linspace(-1.9,top-.05,54),top-.02,top-.004]; a=np.linspace(0,2*np.pi,n+1); X=[]; f=g.uniform(0,6,6)
    for z in Z: e=1-.55*np.clip((z-(top-.05))/.05,0,1)**2*.35; ck=.10*np.exp(-((a-2.2-.12*np.sin(z*2+f[0]))/.05)**2)+.07*np.exp(-((a-4.6-.1*np.sin(z*3+f[1]))/.04)**2); rr=r*e*(1+.03*np.sin(2*a+f[2]+z*.6)+.012*np.sin(5*a+f[3]+z*3)-.10*np.exp(-((z-.12)/.22)**2)-ck*(z>.2)*np.clip((z-.2),0,1)); X.append(np.stack([rr*np.cos(a)+.02*np.sin(z*.8+f[4]),rr*np.sin(a),np.full(n+1,z)],1))
    X=np.array(X); X[:,-1]=X[:,0]; al=np.clip(.7-.6*np.exp(-np.clip(Z-.05,0,9)/.18),0,1)[:,None]*np.ones(n+1); K.grid(X,'q_pile',al,flip=True); K.add(np.vstack([X[-1][:-1],[X[-1].mean(0)+[0,0,.006]]]),[[j,(j+1)%n,n,n] for j in range(n)],'cut',.4,tc=np.vstack([X[-1][:-1]-X[-1].mean(0),[[0,0,0]]]))
    if k!=1: K.lathe((.02*math.sin(top*.8+f[4]),0,top-.14),Z_,[(-.025,r*.98),(-.022,r*1.05),(.022,r*1.04),(.025,r*.97)],48,'q_iron')
    if k==2: P=[]; t=np.linspace(0,6*np.pi,160); P=np.stack([(r+.013)*np.cos(t),(r+.013)*np.sin(t),top-.50+t*.0042],1); ropeline(K,P,.012)
    m='rubber'; fin(c,'pile',K)
@own('bollard',0,1,2)
def bollard(c,k,i):
    seed(48+i); K=HK(); K.lathe((0,0,-.12),Z_,[(0,.19),(.12,.19),(.138,.186),(.146,.172),(.150,.150),(.165,.128),(.20,.112),(.33,.098),(.40,.100),(.432,.120),(.446,.150),(.462,.168),(.486,.170),(.506,.156),(.522,.118),(.530,.06),(.532,0)],72,'q_cast' if k!=1 else 'q_green'); K.tube([(-.165,0,.250),(.165,0,.250)],.022,18,'q_cast'); [K.lathe((s*.165,0,.25),(s,0,0),[(0,.022),(.002,.030),(.016,.032),(.024,.024),(.026,0)],20,'q_cast') for s in(-1,1)]; [bolt(K,.158*cs(a)+[0,0,.024],Z_,.011) for a in np.arange(4)*np.pi/2+.78]
    if k==2: t=np.linspace(0,7*np.pi,260); ropeline(K,np.stack([(.115+.004*np.sin(t*3.1))*np.cos(t),(.115+.004*np.cos(t*2.3))*np.sin(t),.075+t*.0043],1),.013)
    fin(c,'bollard',K)
@own('coil','flat','heap')
def coil_(c,kind,i):
    g=seed(52+i); K=HK()
    if i==0: t=np.linspace(0,16*np.pi,700); r=.05+t*.0052; P=np.stack([r*np.cos(t),r*np.sin(t),.014+.0015*np.sin(t*5)],1); e=P[-1]; P=np.vstack([P,spl([e,e+[.10,.22,0],e+[.42,.30,0],e+[.60,.55,.0]],60)[1:]])
    else: t=np.linspace(0,22*np.pi,1100); r=.21+.035*np.sin(t*.23)+.02*np.sin(t*1.7); P=np.stack([r*np.cos(t)+.025*np.sin(t*.31),r*np.sin(t)+.02*np.cos(t*.27),.014+t*.0021+.012*np.sin(t*.9)],1); e=P[-1]; P=np.vstack([P,spl([e,e+[.08,.10,.0],e+[.20,.16,-.06],e+[.30,.30,-e[2]+.014]],50)[1:]])
    ropeline(K,P,.0135); fin(c,'coil',K)
@own('lifering')
def lifering(c):
    seed(56); K=HK(); K.box((0,-.05,.90),(.09,.09,2.10),None,.008,'q_white'); K.box((0,-.05,1.965),(.13,.13,.03),None,.006,'q_white'); K.box((0,.005,1.42),(.80,.022,.86),None,.006,'q_white'); R=.29; a=np.linspace(0,2*np.pi,97)
    for j in range(4):
        for a0,a1,m in((j*np.pi/2-.20,j*np.pi/2+.20,'q_hyd'),(j*np.pi/2+.20,(j+1)*np.pi/2-.20,'q_white')): t=np.linspace(a0,a1,22); K.tube(np.stack([R*np.cos(t),np.full(22,.085),1.42+R*np.sin(t)],1),.066 if m=='q_white' else .068,24,m)
    P=[]; 
    for j in range(4): t=np.linspace(j*np.pi/2,(j+1)*np.pi/2,26); q=np.sin((t-j*np.pi/2)*2); P.append(np.stack([(R+.072+.05*q)*np.cos(t),np.full(26,.10),1.42+(R+.072+.05*q)*np.sin(t)-.03*q],1))
    ropeline(K,np.concatenate(P),.007); K.tube([(0,.0,1.70),(0,.17,1.70),(0,.18,1.735)],.010,12,'q_iron'); t=np.linspace(0,10*np.pi,330); ropeline(K,np.stack([.30+.075*np.cos(t)*(1+.1*np.sin(t*.4)),.045+t*.0012,1.10+.14*np.sin(t)],1),.006); K.tube([(.30,.0,1.235),(.30,.11,1.235),(.30,.12,1.265)],.007,10,'q_iron'); fin(c,'lifering',K)
@own('crane')
def crane(c):
    """a small hand crane for boats and fish: column of cast iron, jib of angle iron, winch with a crank"""
    seed(58); K=HK(); K.lathe((0,0,0),Z_,[(0,.0),(0,.30),(.03,.30),(.045,.285),(.06,.17),(.12,.135),(.30,.12),(1.9,.092),(1.93,.115),(1.98,.115),(2.0,.09),(2.10,.05),(2.14,0)],48,'q_cast'); [bolt(K,.245*cs(a)+[0,0,.03],Z_,.016) for a in np.arange(6)*np.pi/3]
    B0=np.array([0,.10,.78]); T=np.array([0,1.95,2.62]); 
    for sd in(-1,1): o=np.array([sd*.055,0,0]); flatbar(K,np.linspace(B0+o,T+o,12),.055,.008,'q_green',side=np.cross(X_,(T-B0)/np.linalg.norm(T-B0))); flatbar(K,np.linspace(B0+o*1.1,T+o*1.1,12),.045,.008,'q_green'); flatbar(K,np.linspace([sd*.055,.06,1.93],T+o+[0,-.1,.02],10),.04,.010,'q_iron'); flatbar(K,np.linspace([sd*.055,.10,1.93],[sd*.055,.95,1.68],8),.035,.008,'q_iron')
    for q in np.linspace(.12,.88,6): p=B0+(T-B0)*q; K.tube([p-[.055,0,0],p+[.055,0,0]],.010,10,'q_green')
    K.lathe(T+[-.035,0,0],X_,[(0,0),(0,.105),(.006,.110),(.020,.092),(.035,.086),(.050,.092),(.064,.110),(.070,.105),(.07,0)],48,'q_cast'); K.tube([T-[.09,0,0],T+[.09,0,0]],.014,14,'q_iron')
    W=np.array([0,-.02,1.05])+[0,.17,0]; K.lathe(W+[-.10,0,0],X_,[(0,.0),(0,.10),(.008,.10),(.010,.062),(.19,.062),(.192,.10),(.20,.10),(.20,0)],40,'q_cast'); n=44; t=np.arange(4*n)*2*np.pi/(4*n); rr=np.where((np.arange(4*n)%4)<2,.205,.186); f=Fr(W+[.15,0,0],X_); plate(K,f,np.c_[rr*np.cos(t),rr*np.sin(t)],-.013,.013,'q_iron',.002); t=np.arange(40)*2*np.pi/40; rr=np.where((np.arange(40)%4)<2,.058,.040); f=Fr(W+[.15,.12,.215],X_); plate(K,f,np.c_[rr*np.cos(t),rr*np.sin(t)],-.016,.016,'q_iron',.002)
    q=W+[0,.12,.215]; K.tube([q-[.14,0,0],q+[.26,0,0]],.015,14,'q_iron'); flatbar(K,np.linspace(q+[.25,0,0],q+[.25,.10,-.26],6),.035,.012,'q_iron',side=np.array([0,.93,.36])); K.lathe(q+[.25,.10,-.26],X_,[(0,.0),(0,.012),(.02,.017),(.10,.019),(.12,.012),(.122,0)],20,'oldwood')
    for sd in(-1,1): flatbar(K,np.linspace([sd*.115,-.02,1.02],W+[sd*.115,.19,.24],8),.07,.012,'q_cast')
    H_=T+[0,.108,-1.02]; P=[W+[0,.06,.03],T+[0,-.10,.05]]; K.tube([W+[0,-.02,.06],T+[0,-.06,.09],T+[0,.02,.108],T+[0,.09,.05],T+[0,.108,-.05]],.0055,8,'q_iron')
    z=T[2]-.05
    k=0
    while z>H_[2]+.08:                                                                 # chain of links
        L=[]; t=np.linspace(0,2*np.pi,17)[:-1]; v=np.stack([.011*np.cos(t),0*t,.019*np.sin(t)+np.sign(np.sin(t))*.006],1); v=v if k%2 else v[:,[1,0,2]]; K.tube(v+[0,T[1]+.108,z],.0036,6,'q_iron',close=True); z-=.037; k+=1
    p=np.array([0,T[1]+.108,z]); K.lathe(p,-Z_,[(0,.0),(0,.02),(.012,.036),(.05,.040),(.075,.022),(.08,0)],24,'q_iron'); K.tube(spl([p-[0,0,.07],p-[0,0,.12],p+[0,.045,-.17],p+[0,.03,-.225],p+[0,-.03,-.225],p+[0,-.05,-.18]],40),np.linspace(.013,.006,40),12,'q_iron'); fin(c,'crane',K)
@own('drydock')
def drydock(c):
    """a rowing boat upside down on two trestles; one side has its new blue, the other is still in grey primer"""
    g=seed(60); from house import rowboat; k,_=rowboat(4.8,1.55,.55); R=np.diag([1.,-1.,-1.]); d=k.arrays(); K=HK(); h=1.36; lim=d['v'][:,2]; keep_=[]; NMh={v_:n for n,v_ in hi.items()}
    q=d['q']; m=d['m']; v=d['v']; mid=v[q].mean(1); oar=((m==hi['board'])&(mid[:,2]>.50))|(m==hi['iron']); ok=~oar; q,m,mid=q[ok],m[ok],mid[ok]; m=np.where(m==hi['shutter'],hi['q_white'],m); hull=m==hi['paint']; m=np.where(hull,np.where((mid[:,0]<0)&(mid[:,1]>-.9+.25*np.sin(mid[:,2]*9)),hi['q_primer'],hi['q_hull']),m)
    for u in np.unique(m): qq=q[m==u]; w,j=np.unique(qq,return_inverse=True); K.add((v[w]@R.T)+[0,0,h],j.reshape(qq.shape),int(u),.5,tc=v[w][:,[1,0,2]])
    K.box((0,0,h-.005),(.035,4.0,.05),None,.008,'q_hull')
    for y in(-1.25,1.30):
        K.box((0,y,.755),(1.55,.09,.10),rot('z',g.normal(0,.03)),.008,'oldwood')
        for sx in(-1,1):
            for sy in(-1,1): a=np.array([sx*.60,y+sy*.03,.72]); b=np.array([sx*.72,y+sy*.30,.0]); u=(b-a)/np.linalg.norm(b-a); w=np.cross(u,X_); w/=np.linalg.norm(w); K.box((a+b)/2,(.075,.045,np.linalg.norm(b-a)),np.stack([np.cross(w,u),w,u],1)*[1,1,1],.005,'oldwood')
            K.box((sx*.66,y,.34),(.03,.40,.07),None,.004,'oldwood')
        K.box((0,y,.815),(1.10,.10,.03),None,.01,'soil' if 0 else 'cloth')
    for x,y,rz in((-.9,.4,.3),(-1.15,-.55,-.2),(.85,-.1,.1)): n=13; X,Y=np.meshgrid(np.linspace(-.30,.30,n),np.linspace(-.40,.40,n)); z=.004+.006*np.abs(np.sin(X*9+rz)*np.sin(Y*7)); c_,s_=math.cos(rz),math.sin(rz); K.grid(np.stack([X*c_-Y*s_+x,X*s_+Y*c_+y,z],-1),'paper')
    def pot(x,y,r,hh,m,full): K.lathe((x,y,.006),Z_,[(0,0),(0,r),(.004,r*1.02),(hh-.006,r*1.02),(hh,r*1.05),(hh+.004,r),(hh-.02 if full else .02,r*.97),(hh-.021 if full else .02,0)],40,'zinc'); K.lathe((x,y,.006),Z_,[(hh*.2,r*1.024),(hh*.85,r*1.026)],40,'paper'); full and K.lathe((x,y,.006),Z_,[(hh-.019,r*.968),(hh-.018,0)],40,m); K.tube(spl([(x-r,y,hh),(x-r*.9,y+r*.9,hh*.75),(x,y+r*1.35,hh*.6),(x+r*.9,y+r*.9,hh*.75),(x+r,y,hh)],24),.0018,6,'steel')
    pot(-.95,.45,.085,.19,'q_hull',True); pot(-1.12,.22,.055,.12,'q_white',True); pot(-1.20,-.60,.085,.19,'q_primer',True); K.lathe((-.95+.08,.45,.215),(-1,.12,.05),[(0,.0),(0,.013),(.06,.011),(.12,.014),(.17,.018),(.172,0)],16,'oldwood'); K.box((-1.055,.462,.225),(.05,.045,.016),rot('z',-.1),.003,'steel'); K.box((-1.095,.467,.226),(.045,.044,.020),rot('z',-.1),.006,'q_hull')
    fin(c,'drydock',K); pose(c,'folding_wooden_stool',at=(-1.55,-1.2,0),turn=35)
    K=HK(); K.box((.0,2.62,.52),(.34,.012,.17),rot('x',-.04),.003,'q_white'); fin(c,'sign',K); card(c,'wet',(.165,2.629,.445),(-.33,0,0),(0,0.006,.15),MAT['q_pic_signs'],uv=(.752,.62,.998,.88)); K=HK(); ropeline(K,[(-.12,2.62,.60),(-.05,2.52,.78),(.0,2.42,.86)],.003); ropeline(K,[(.12,2.62,.60),(.05,2.52,.78),(.0,2.42,.86)],.003); fin(c,'string',K)
@own('crates','plastic','wood')
def crates(c,kind,i):
    g=seed(62+i); K=HK()
    if i==0:
        for x,y,z,rz,m in((0,0,0,.05,'q_blue'),(.01,.015,.165,-.03,'q_blue'),(-.01,0,.33,.10,'q_grey'),(.68,.08,0,-.22,'q_blue'),(.70,.05,.165,-.12,'q_blue')):
            R=rot('z',rz); o=np.array([x,y,z]); L,W,H_=.60,.40,.17; P=lambda *q:o+R@np.array(q); K.box(P(0,0,.012),(L-.03,W-.03,.016),R,.004,m)
            for sx in(-1,1):
                for zz,hh in((.045,.05),(.150,.04)): K.box(P(sx*(L/2-.012),0,zz),(.014,W-.03,hh),R,.004,m)
                for k in range(5): K.box(P(sx*(L/2-.012),(k-2)*.088,.095),(.012,.026,.10),R,.003,m) if k!=2 else None
            for sy in(-1,1):
                for zz,hh in((.045,.05),(.150,.04)): K.box(P(0,sy*(W/2-.012),zz),(L-.03,.014,hh),R,.004,m)
                for k in range(8): K.box(P((k-3.5)*.074,sy*(W/2-.012),.095),(.022,.012,.10),R,.003,m)
            K.box(P(0,0,.168),(L,W,.004),R,.001,m) if 0 else [K.box(P(0,sy*(W/2-.004),.166),(L,.022,.010),R,.004,m) for sy in(-1,1)]+[K.box(P(sx*(L/2-.004),0,.166),(.022,W,.010),R,.004,m) for sx in(-1,1)]
        fin(c,'crates',K); pose(c,'wooden_bucket_02',at=(.30,-.42,0),turn=20) if 0 else None
    else:
        fin_=[pose(c,'wooden_crate_01',at=(0,0,0),turn=8),pose(c,'wooden_crate_01',at=(.02,.01,.345),turn=-6),pose(c,'wooden_crate_02',at=(.62,.10,0),turn=24)]
@own('nets')
def nets(c):
    """nets hung up to dry on two beams between posts"""
    g=seed(66); K=HK(); L=4.6; top=2.05
    for x in(-L/2,0,L/2):
        P=np.array([[x+g.normal(0,.02),g.normal(0,.02),-.2],[x,0,top+.12]]); K.cyl(P[0],P[1],.055,18,r1=.045,m=hi['q_pile'],a=g.random()); 
        if x: K.cyl((x*1.0,.9,.0),(x,.03,1.35),.035,14,r1=.03,m=hi['q_pile'],a=g.random())
    K.tube(spl([(-L/2-.2,.05,top),(-1.1,.052,top-.015),(1.2,.05,top+.01),(L/2+.2,.05,top-.01)],24),.034,14,'q_pile',a=.4)
    for x in(-L/2,0,L/2): t=np.linspace(0,5*np.pi,60); ropeline(K,np.stack([x+.012*np.sin(t*.3)+.0*t,.03+.085*np.cos(t),top+.07*np.sin(t)+0*t],1)+np.linspace(-.02,.02,60)[:,None]*X_,.006)
    for x0,x1,dr,m in((-2.15,-.15,1.62,'nett'),(.2,2.1,1.35,'nett')):
        for sd in(-1,1):
            n=int((x1-x0)/.030); k=int(dr/.050); s=np.linspace(0,1,n+1); X=np.zeros((k+1,n+1,3)); f=g.uniform(0,6,6)
            for i,v in enumerate(np.linspace(0,1,k+1)): fold=.055*(1+.6*v)*np.sin(s*2*np.pi*4.3+f[2]+.9*v+.4*np.sin(s*9)); cx=x0+(x1-x0)*(.5+(s-.5)*(1-.14*v)); X[i]=np.stack([cx+.02*np.sin(v*7+s*20),.05+sd*(.045+.05*np.sin(v*np.pi*.5))+fold*sd*min(1,v*6+.2),top+.036*np.exp(-v*18)-dr*v*(1-.06*np.sin(s*7+f[3]+sd))],1)
            V,Q,b=[],[],0
            for d_ in(1,-1):
                for j0 in range(-k,n+1,2):
                    i=np.arange(k+1); j=j0+i if d_>0 else j0+k-i; ok=(j>=0)&(j<=n)
                    if ok.sum()<2: continue
                    P=X[i[ok],j[ok]]; T=np.gradient(P,axis=0); w=np.cross(T,[0,1.,.25]); w/=np.linalg.norm(w,axis=1,keepdims=True)+1e-9; q=len(P); V.append(np.concatenate([P-w*.0014,P+w*.0014])); a=np.arange(q-1); Q.append(np.stack([a,a+1,q+a+1,q+a],1)+b); b+=2*q
            K.add(np.concatenate(V),np.concatenate(Q),m); [K.lathe(X[-1,j]-[.011,0,0],X_,[(0,.002),(.002,.0065),(.020,.0065),(.022,.002)],8,'grey') for j in range(0,n+1,7)]; K.tube(X[-1,::2],.0032,6,'q_rope')
        [K.lathe((x,.05,top+.045),(1,.1,.1),[(-.045,0),(-.043,.022),(-.03,.034),(.03,.034),(.043,.022),(.045,0)],20,'buoy') for x in np.arange(x0+.15,x1,.42)]
    fin(c,'nets',K)
@own('bikes','teal','black')
def bikes(c,n,i):
    """a bicycle on its stand, from the library of the garden things"""
    with bpy.data.libraries.load(ROOT+'lib/props.blend',link=False) as (a,b): b.objects=['bike_'+n]
    o=b.objects[0]; c.objects.link(o)
@own('rack')
def rack(c):
    seed(70); K=HK()
    for x in np.linspace(-.9,.9,5): t=np.linspace(0,np.pi,24); K.tube(np.vstack([[(x,-.20,.0)],np.stack([np.full(24,x),-.20*np.cos(t),.40+.16*np.sin(t)],1),[(x,.20,.0)]]),.014,14,'zinc')
    for y in(-.20,.20): K.box((0,y,.012),(2.1,.05,.012),None,.003,'zinc'); [bolt(K,(x,y,.017),Z_,.008) for x in(-1.0,1.0)]
    fin(c,'rack',K)
# ================================================================ boards, post box, hydrant, covers
def roofed(K,w,z,m='shingle',d=.34):
    for sd in(-1,1): a=math.radians(28); R=rot('x',-sd*a); [K.box((0,sd*(.04+.085*k)*1.0,z+.16-.049*k-.02),(w,.115,.018),R,.004,m,a=house.g.random()) for k in range(3)]
@own('shipboard')
def shipboard(c):
    seed(74); K=HK(); [K.box((x,0,1.0),(.09,.09,2.24),None,.008,'q_pile') for x in(-.52,.52)]; K.box((0,.02,1.50),(.98,.03,1.24),None,.004,'oldwood'); [K.box((0,.045,z),(1.0,.045,.06),None,.006,'q_white') for z in(.89,2.11)]; [K.box((x,.045,1.50),(.06,.045,1.18),None,.006,'q_white') for x in(-.47,.47)]; roofed(K,1.32,2.13); fin(c,'board',K); card(c,'ship',(.40,.037,.93),(-.80,0,0),(0,0,1.14),MAT['q_pic_ship'],wave=.0012); K=HK(); [K.lathe((x,.040,z),Y_,[(0,.006),(.002,.005),(.003,0)],12,'shine') for x in(-.385,.385) for z in(.945,2.055)]; fin(c,'pins',K)
@own('mapboard')
def mapboard(c):
    """map of the village under glass on two posts, leaning back a little"""
    seed(75); K=HK(); [K.lathe((x,0,-.1),Z_,[(0,.03),(1.98,.03),(1.99,.022),(2.0,0)],24,'q_green') for x in(-.80,.80)]; K.box((0,.02,1.42),(1.56,.05,1.24),None,.010,'q_green'); K.box((0,.046,1.42),(1.46,.004,1.14),None,.001,'q_white'); [K.box((0,.064,z),(1.56,.036,.05),None,.008,'q_green') for z in(.825,2.015)]; [K.box((x,.064,1.42),(.05,.036,1.15),None,.008,'q_green') for x in(-.755,.755)]; fin(c,'case',K); card(c,'plan',(.70,.050,.905),(-1.40,0,0),(0,0,1.04),MAT['q_pic_plan'],wave=.0008); K=HK(); quad_=np.array([(.735,.070,.85),(-.735,.070,.85),(-.735,.070,1.99),(.735,.070,1.99)]); K.add(quad_,[[0,1,2,3]],'glass',.5); fin(c,'pane',K); K=HK(); [K.lathe((x,.083,1.42),Y_,[(0,.012),(.004,.012),(.006,.009),(.007,0)],16,'shine') for x in(-.755,)]; fin(c,'lock',K)
@own('postbox')
def postbox(c):
    seed(76); K=HK(); K.lathe((0,-.02,-.05),Z_,[(0,.04),(.92,.04)],24,'q_grey'); K.box((0,0,1.18),(.42,.28,.62),None,.018,'q_yellow'); K.box((0,.02,1.505),(.45,.33,.035),rot('x',-.10),.012,'q_yellow'); K.box((0,.146,1.36),(.31,.016,.045),None,.006,'q_yellow'); K.box((0,.1435,1.352),(.27,.010,.018),None,.001,'dark'); K.box((0,.162,1.385),(.33,.040,.006),rot('x',-.4),.002,'q_yellow'); K.box((0,.143,1.08),(.34,.008,.36),None,.003,'q_yellow'); K.lathe((.13,.146,1.10),Y_,[(0,.014),(.004,.014),(.005,.0)],20,'steel'); fin(c,'box',K); card(c,'times',(.09,.1485,.99),(-.17,0,0),(0,0,.17),MAT['q_pic_signs'],uv=(.252,.502,.498,.998))
@own('hydrant')
def hydrant(c):
    seed(77); K=HK(); K.lathe((0,0,-.03),Z_,[(0,.0),(0,.15),(.05,.15),(.058,.14),(.062,.095),(.10,.082),(.62,.080),(.64,.10),(.70,.105),(.80,.105),(.83,.095),(.86,.112),(.885,.112),(.90,.10),(.955,.070),(.985,.045),(.99,.030),(1.05,.030),(1.055,.02),(1.056,0)],48,'q_hyd'); [bolt(K,.122*cs(a)+[0,0,.025],Z_,.010) for a in np.arange(8)*np.pi/4]
    for d in(X_,-X_): K.lathe(np.array([0,0,.72])+d*.08,d,[(0,.055),(.04,.052),(.045,.066),(.06,.068),(.065,.060),(.085,.060),(.090,.066),(.115,.066),(.12,.055),(.122,0)],36,'q_hyd' if d[0]>0 else 'zinc'); [K.box(np.array([0,0,.72])+d*.182+rot('x',a)@np.array([0,.066,0]),(.022,.022,.022),rot('x',a),.004,'zinc') for a in(0,np.pi)]; K.tube(sag(np.array([0,.06,.86])+d*.04,np.array([0,.055,.735])+d*.185,.04),.003,6,'zinc')
    fin(c,'hydrant',K)
@own('hplate')
def hplate(c): seed(78); K=HK(); K.lathe((0,-.02,-.05),Z_,[(0,.024),(2.05,.024),(2.06,0)],20,'zinc'); K.box((0,.01,1.86),(.20,.006,.25),None,.002,'q_hyd'); fin(c,'post',K); card(c,'plate',(.095,.0145,1.74),(-.19,0,0),(0,0,.24),MAT['q_pic_signs'],uv=(.004,.504,.246,.998))
def rose_cover(K,R,z,m='q_iron'):
    K.lathe((0,0,0),Z_,[(-.04,R+.035),(z,R+.035),(z,R+.004),(z-.006,R+.002),(z-.006,R),(z,R-.003),(z-.002,0)],72,m)
    for r in np.arange(.05,R-.02,.042):
        n=max(int(2*np.pi*r/.05),5)
        for j in range(n): a=2*np.pi*(j+.5*(int(r/.042)%2))/n; K.box((r*math.cos(a),r*math.sin(a),z+.0010),(.024,.024,.006),rot('z',a),.0018,m)
    [K.lathe((s*(R-.07),0,z-.003),Z_,[(0,.016),(.0045,.016),(.0045,.010),(.002,.009),(.002,0)],16,'dark') for s in(-1,1)]
@own('manhole')
def manhole(c): seed(79); K=HK(); rose_cover(K,.31,.010,'q_cast'); fin(c,'manhole',K)
def grid_iron(K,w,l,z,n,bar_=.018,m='q_cast',x0=0.,y0=0.):
    for s in(-1,1): K.box((x0+s*(w/2-.02),y0,z-.02),(.04,l,.05),None,.004,m); K.box((x0,y0+s*(l/2-.02),z-.02),(w-.082,.04,.05),None,.004,m)
    for y in np.linspace(-l/2+.05,l/2-.05,n): K.box((x0,y0+y,z-.018),(w-.06,bar_,.042),None,.004,m)
@own('gully')
def gully(c): seed(80); K=HK(); grid_iron(K,.42,.42,.010,9); K.box((0,0,-.03),(.40,.40,.004),None,0,'dark'); g=house.g; litter(K,g,.17,14,z=-.004,hole=0.); fin(c,'gully',K)
def litter(K,g,R,n,z=.0,hole=.2,butts=3,box=False):
    """dead leaves and cigarette ends"""
    for _ in range(n):
        a=g.uniform(0,6.28); r=math.sqrt(g.uniform(hole**2,R**2)); s=g.uniform(.022,.050); th=g.uniform(0,6.28); u=np.linspace(-1,1,7); w=np.array([.0,.52,.80,.86,.66,.34,.0])*.62; cu=g.uniform(.15,.7)*s; P=[]; 
        for k in(-1,0,1): P.append(np.stack([u*s,k*w*s,z+.004+cu*(u**2)*.8+cu*.6*np.abs(k)*w],1))
        X=np.array(P)@rot('z',th).T+[r*math.cos(a),r*math.sin(a),0]; K.grid(X,'q_leafy',np.full(X.shape[:2],g.random())); K.grid(X-[0,0,.0006],'q_leafy',np.full(X.shape[:2],g.random()),flip=True)
    for _ in range(butts): a=g.uniform(0,6.28); r=math.sqrt(g.uniform(hole**2,R**2)); d=cs(g.uniform(0,6.28)); p=np.array([r*math.cos(a),r*math.sin(a),z+.0045]); K.lathe(p,d,[(0,0),(0,.0037),(.018,.0038),(.0182,0)],10,'q_filter'); K.lathe(p+d*.018,d,[(0,.0036),(.010,.0034),(.013,.002),(.013,0)],10,'q_butt')
@own('grate','a','b')
def grate(c,k,i):
    """cast grate round the foot of a tree: two halves, 1.36 m, hole .54; earth below it"""
    g=seed(82+i); K=HK(); W=1.36; z=.012; ro=.27
    for sd in(-1,1):
        for y in(-1,1): K.box((sd*(W/4+.002),y*(W/2-.03),z-.016),(W/2-.008,.055,.045),None,.004,'q_cast')
        K.box((sd*(W/2-.0275),0,z-.016),(.055,W-.10,.045),None,.004,'q_cast'); [K.box((sd*.020,y*(W/4+ro/2),z-.016),(.028,W/2-ro-.02,.045),None,.004,'q_cast') for y in(-1,1)]
        t=np.linspace(-np.pi/2+.07,np.pi/2-.07,30); f=[((ro+.015)*np.array([sd*math.cos(a),math.sin(a),0])+[0,0,z-.016],np.array([sd*math.cos(a),math.sin(a),0]),Z_) for a in t]; K.sweep([(-.015,-.022),(.015,-.022),(.015,.022),(-.015,.022)] if sd<0 else [(-.015,.022),(.015,.022),(.015,-.022),(-.015,-.022)],f,hi['q_cast'])
        for a in np.radians(np.arange(-84,85,8.4 if i==0 else 8.4)):
            d=np.array([sd*math.cos(a),math.sin(a),0]); e=(W/2-.05)/max(abs(d[0]),abs(d[1])); L=e-ro-.02; K.box(d*(ro+.02+L/2)+[0,0,z-.018],(L,.017,.040),rot('z',math.atan2(d[1],d[0])),.003,'q_cast')
        for rr in(.42,.55): t2=np.linspace(-np.pi/2+.05,np.pi/2-.05,40); K.tube(np.stack([sd*rr*np.cos(t2),rr*np.sin(t2),np.full(40,z-.016)],1),.009,8,'q_cast')
    n=26; X,Y=np.meshgrid(np.linspace(-W/2+.01,W/2-.01,n),np.linspace(-W/2+.01,W/2-.01,n)); r=np.hypot(X,Y); Zz=-.006+.030*np.clip(1-r/.33,0,1)**.8+.005*np.sin(X*23+i)*np.sin(Y*19); K.grid(np.stack([X,Y,Zz],-1),'soil'); litter(K,g,.62,70 if i else 46,z=.010,hole=.2,butts=5); litter(K,g,.30,26,z=.022,hole=.19,butts=4); K.box((.36,-.31,z+.006),(.05,.075,.012),rot('z',.7),.003,'redp') if i else None; fin(c,'grate',K)
@own('treeseat')
def treeseat(c):
    """a seat round a tree: six sides, laths of old wood"""
    g=seed(86); K=HK(); 
    for k in range(6):
        a=k*np.pi/3; R=rot('z',a); f=lambda x,y,z:R@np.array([x,y,z],float)
        for j,r in enumerate((.50,.585,.67,.755)): L=2*r*math.tan(np.pi/6)-.008; K.box(f(0,r,.455+g.normal(0,.0015)),(L,.076,.034),R,.007,'larch' if 0 else 'fence',a=g.random())
        b=rot('z',a+np.pi/6); q=lambda x,y,z:b@np.array([x,y,z],float); K.box(q(0,.70,.41),(.055,.44,.055),b,.006,'q_pile'); K.box(q(0,.80,.18),(.075,.075,.46),b,.008,'q_pile'); K.box(q(0,.545,.18),(.07,.07,.46),b,.008,'q_pile')
    litter(K,g,.72,14,z=.474,hole=.52,butts=0); fin(c,'seat',K)
# ================================================================ the fountain
@own('fountain')
def fountain(c):
    seed(90); laid(c,'trough',('q_block',)); K=HK(); a=.0
    quad_=np.array([(-.98,-.27,.495),(.98,-.27,.495),(.98,.27,.495),(-.98,.27,.495)]); X,Y=np.meshgrid(np.linspace(-.985,.985,60),np.linspace(-.262,.262,20)); r=np.hypot(X+.62,Y-.02); Zz=.492+.0035*np.exp(-r*3.2)*np.sin(r*62); K.grid(np.stack([X,Y,Zz],-1),'water'); fin(c,'water',K)
    K=HK(); [K.box((x,0,.578),(.032,.80,.014),None,.003,'q_iron') for x in(.18,.52)]; o=len(K.V)
    P=spl([(-.62,.50,1.12),(-.62,.36,1.13),(-.62,.16,1.12),(-.62,.06,1.07)],24); K.tube(P,.017,18,'copper'); K.lathe((-.62,.485,1.12),(0,-1,0),[(0,.045),(.006,.045),(.012,.03),(.03,.024)],28,'copper'); t=np.linspace(0,1,16); K.tube(np.stack([np.full(16,-.62)+.002*np.sin(t*20),.055-.05*t,1.065-.57*t**1.0],1),np.linspace(.0085,.0065,16),12,'water'); K.tube([(.90,0,.40),(.90,0,.525)],.022,18,'copper'); fin(c,'spout',K); z=_pillar(c)
def _pillar(c): o=laid(c,'pillar',('q_block',)); o.location=(-.62,.655,0); bpy.context.view_layer.update(); o.data.transform(o.matrix_basis); o.matrix_basis.identity(); return o
# ================================================================ at the houses
@own('letterbox','q_pic_signs','grey','green')
def letterbox(c,k,i):
    seed(94+i); K=HK(); m=('q_grey','zinc','q_green')[i]; K.box((0,-.02,.45),(.05,.05,1.1),None,.006,'zinc' if i<2 else 'q_pile'); K.box((0,.02,1.13),(.27,.34,.30),None,.010,m); K.box((0,.03,1.292),(.30,.39,.020),rot('x',-.06),.006,m); K.box((0,.02,.88),(.27,.34,.17),None,.008,m); K.box((0,.193,1.225),(.22,.008,.050),None,.002,m); K.box((0,.195,1.195),(.20,.012,.006),None,.001,'dark'); K.box((0,.1925,1.09),(.23,.005,.17),None,.002,m); K.lathe((.09,.195,1.06),Y_,[(0,.008),(.003,.008),(.004,0)],14,'steel'); fin(c,'box',K); card(c,'name',(.075,.1965,1.105),(-.15,0,0),(0,0,.045),MAT['q_pic_signs'],uv=(.25*i+.01,.17,.25*i+.24,.33)); card(c,'ads',(.075,.1965,1.03),(-.15,0,0),(0,0,.028),MAT['q_pic_signs'],uv=(.755,.20,.995,.30)) if i<2 else None
@own('logs',1.9,2.7)
def logs(c,L,i):
    seed(98+i); K=HK(); f=Fr((0,-.42,.05),(0,1,0)); woodpile(K,f,-L/2,L/2,1.10+.2*i,.42); [K.box((0,y,.03),(L,.07,.06),None,.005,'q_pile') for y in(-.32,-.08)]; h=1.48+.2*i; n=int(L/.22)
    for j in range(n+1): K.box((-L/2+j*L/n,-.16,h+house.g.normal(0,.003)),(L/n+.05,.72,.018),rot('x',-.13)@rot('y',.10*(1 if j%2 else -1)*0),.004,'q_pile',a=house.g.random())
    [K.box((x,-.38,h/2),(.07,.07,h),None,.006,'q_pile') for x in(-L/2-.04,L/2+.04)]; [K.box((x,.02,h/2-.05),(.07,.07,h-.1),None,.006,'q_pile') for x in(-L/2-.04,L/2+.04)]; fin(c,'logs',K)
@own('rose','petal','petal2','green')
def rose(c,m,i):
    """climbing roses (0, 1) and a vine (2) on wires in front of a wall: zero = foot of the wall, the wall is at y 0"""
    g=seed(102+i); K=HK(); W=1.7; H_=2.35
    for z in(.75,1.35,1.95,2.45): K.tube([(-W/2-.1,.055,z),(W/2+.1,.055,z)],.0016,6,'zinc'); [K.tube([(x,0,z),(x,.06,z)],.004,8,'q_iron') for x in(-W/2-.1,0,W/2+.1)]
    S=[]; 
    for b in range(7 if i<2 else 5):
        x=g.normal(0,.07); P=[(x,.10,-.05)]; an=(b-(3 if i<2 else 2))/3.4; L=g.uniform(.8,1.05)*H_
        for k in range(1,9): t=k/8; P.append((x+an*W*.55*t**1.2+g.normal(0,.035),.07+g.normal(0,.018),t*L*(1-.12*abs(an))))
        P=spl(np.array(P),60); K.tube(P,np.linspace(.016 if i<2 else .022,.0035,60),8,'bark' if 'bark' in hi else 'stem'); S.append(P)
        for _ in range(6): j=int(g.integers(14,56)); q=P[j]; d=np.array([g.normal(0,1),.25,g.uniform(-.2,.9)]); d/=np.linalg.norm(d); s=spl([q,q+d*.14+[0,.02,.02],q+d*g.uniform(.2,.38)+[0,.06,-.03]],16); K.tube(s,np.linspace(.0045,.0018,16),5,'stem'); S.append(s)
    for P in S:
        n=int(len(P)*(4.2 if i<2 else 2.8))
        for _ in range(n):
            q=P[int(g.integers(3,len(P)))]; 
            if q[2]<.25: continue
            d=np.array([g.normal(0,.7),g.uniform(.2,1.2),g.normal(.15,.6)]); d/=np.linalg.norm(d); p=q+d*g.uniform(.02,.17)*[1.3,.7,1.]; n_=np.array([g.normal(0,.35),1.,g.uniform(0,.7)]); n_/=np.linalg.norm(n_); u=np.cross(n_,[g.normal(0,.5),0,1]); u/=np.linalg.norm(u); w=np.cross(n_,u); s=g.uniform(.018,.031) if i<2 else g.uniform(.030,.062); al=float(np.clip(.45+g.normal(0,.2),0,1))
            K.add([p-u*s,p-u*s*.25+w*s*.62-n_*s*.12,p+u*s-n_*s*.3,p-u*s*.25-w*s*.62-n_*s*.12,p-u*s*.15],[[0,4,1,1],[1,4,2,2],[2,4,3,3],[3,4,0,0]],'leaf',al)
        if i<2:
            for _ in range(int(len(P)*.12)+(g.random()<.5)):
                q=P[int(g.integers(len(P)//3,len(P)))]
                if q[2]<.5: continue
                d=np.array([g.normal(0,.4),1.,g.normal(.2,.4)]); d/=np.linalg.norm(d); o=q+d*g.uniform(.06,.12); e=np.cross(d,Z_); e/=np.linalg.norm(e); f=np.cross(d,e); R_=g.uniform(.030,.046)
                for lay_,(rr,hh,np_) in enumerate(((1.,.10,6),(.78,.30,5),(.50,.46,4),(.26,.55,3))):
                    for k in range(np_): t=2*np.pi*(k+.5*lay_)/np_+g.normal(0,.1); a=[e*math.cos(t+x)+f*math.sin(t+x) for x in(-.55,0,.55)]; K.add([o+d*R_*(hh-.25),o+a[0]*R_*rr*.75+d*R_*hh,o+a[1]*R_*rr*1.08+d*R_*(hh+.04),o+a[2]*R_*rr*.75+d*R_*hh],[[0,1,2,2],[0,2,3,3]],m,float(g.uniform(.2,.9)))
    fin(c,'rose',K)
@own('fence',0,1,2)
def fence(c,k,i):
    """a panel of a garden fence, 1.92 m, posts at its left end; y 0 = the front"""
    g=seed(110+i); K=HK(); L=1.92; K.box((-L/2,-.055,.36),(.09,.09,1.26),rot('y',g.normal(0,.012)),.008,'fence')
    for z in(.26,.74): K.box((0,-.030,z),(L,.034,.070),rot('y',g.normal(0,.003)),.005,'fence')
    n=14
    for j in range(n):
        if i==1 and j==9: continue
        x=-L/2+(j+.5)*L/n; h=.94+g.normal(0,.008); w=.082; R=rot('y',g.normal(0,.008)+(.10 if i==2 and j==5 else 0)); f=Fr((x,.0,.05),(0,1,0)); P=[(-w/2,0),(w/2,0),(w/2,h-.07),(w*.30,h-.02),(0,h),(-w*.30,h-.02),(-w/2,h-.07)]; f.R=f.R@R; plate(K,f,P,-.011,.011,'fence',.003); [K.lathe(f.p(0,.011,z-.05),Y_,[(0,.004),(.0012,.003),(.0014,0)],8,'q_iron') for z in(.26,.74)]
    fin(c,'fence',K)
@own('gate')
def gate(c):
    g=seed(114); K=HK(); [K.box((x,-.055,.46),(.12,.12,1.46),None,.010,'fence') for x in(-.58,.58)]; [K.lathe((x,-.055,1.19),Z_,[(0,.055),(.02,.050),(.03,.03),(.06,.045),(.09,.045),(.12,.025),(.125,0)],24,'fence') for x in(-.58,.58)]; q=len(K.V)
    for z in(.24,.78): K.box((0,-.03,z),(1.0,.034,.075),None,.005,'fence')
    d=math.atan2(.54,.96); K.box((0,-.031,.51),(1.06,.030,.070),rot('y',-d),.005,'fence')
    for j in range(8): x=-.44+j*.126; h=.90+.10*math.cos((x)*3.1); f=Fr((x,0,.07),(0,1,0)); plate(K,f,[(-.041,0),(.041,0),(.041,h-.06),(0,h),(-.041,h-.06)],-.011,.011,'fence',.003)
    a=.45; R=rot('z',a); o=np.array([-.52,-.02,0])
    for i in range(q,len(K.V)): K.V[i]=(K.V[i]-o)@R.T+o
    [flatbar(K,(np.array([[-.55,.012,z],[-.2,.012,z]])-o)@R.T+o,.035,.005,'q_iron',side=Z_) for z in(.24,.78)]; K.box((.52,.01,.80),(.05,.02,.08),None,.004,'q_iron'); fin(c,'gate',K)
@own('scraper')
def scraper(c): seed(116); K=HK(); [flatbar(K,np.c_[np.full(14,x),np.zeros(14),spl([(0,.0),(.005,.10),(.03,.17),(0,.20),(-.02,.17)],14)[:,1]]+np.c_[np.zeros(14),spl([(0,.0),(.0,.10),(.03,.17),(0,.20),(-.02,.17)],14)[:,0],np.zeros(14)],.03,.008,'q_iron') for x in(-.17,.17)]; K.box((0,0,.115),(.34,.006,.045),None,.001,'q_iron'); fin(c,'scraper',K)
@own('household')
def household(c): pose(c,'wooden_bucket_01',at=(0,0,0),turn=10); pose(c,'wooden_broom',at=(.42,-.10,0),turn=80) if 0 else None; pose(c,'watering_can_metal_01',at=(.46,.05,0),turn=50)
@own('gardenladder')
def gardenladder(c): pose(c,'wooden_ladder_02',at=(0,0,0))
@own('pots')
def pots(c):
    g=seed(118); K=HK()
    for x,y,r,h,m,z in((0,0,.15,.26,'petal',.0),(.34,.05,.11,.19,'daisy',0),(-.30,.08,.12,.21,'petal2',0)): K.lathe((x,y,0),Z_,[(0,0),(0,r*.68),(.004,r*.70),(h-.045,r*.94),(h-.044,r*1.04),(h-.003,r*1.08),(h,r*1.05),(h,r*.96),(h-.03,r*.92),(h-.032,0)],48,'copper' if 0 else 'sand'); bush(K,x,y,h-.03,r*1.5,r*1.6,g,m,nl=int(1700*r),nf=int(170*r),lf=.020)
    fin(c,'pots',K)
@own('tuft',(('grass_medium_02','_a$'),('grass_medium_02','_c$'),('weed_plant_02','_a_LOD0')),(('grass_medium_02','_e$'),('grass_medium_02','_a$'),('grass_medium_02','_c$')),(('dandelion_01','_d_LOD0'),('grass_medium_02','_e$'),('weed_plant_02','_c_LOD0')))
def tuft(c,W_,i):
    """what grows in the joint behind a kerb: a few plants in a row along x"""
    g=seed(150+i)
    for k in range(7): a,o=W_[k%3] if k!=2 or i!=1 else W_[0]; scan(c,a,(g.uniform(-.17,.17),g.normal(0,.014),-.004),turn=g.uniform(0,360),only=o,size=g.uniform(.8,1.35)*(1.5 if a[:5]=='grass' else .85))
@own('jettystep')
def jettystep(c):
    """two steps of oak from the quay down to the jetty: zero = boards of the jetty, +y to the lake, the blocks of the edge begin at y -.02"""
    g=seed(120); K=HK()
    for k,(z,y0,y1) in enumerate(((.385,0,.33),(.19,.33,.66))):
        for j in range(2): K.box((0,y0+(j+.5)*(y1-y0)/2,z-.022),(1.86,(y1-y0)/2-.006,.044),rot('y',g.normal(0,.001)),.007,'q_pile',a=.55+.3*g.random())
        K.box((0,y1-.03,z/2-.022),(1.80,.036,z-.044),None,.005,'q_pile',a=.3)
        for x in(-.93,.93): K.box((x,(y0+y1)/2,z/2-.006),(.045,y1-y0,z-.012),None,.006,'q_pile',a=.35)
    fin(c,'steps',K)
@own('boulder',(.95,.70,.62),(.70,.62,.45),(1.25,.85,.70),(.48,.40,.33))
def boulder(c,d,i): laid(c,'boulder_%d'%i,('q_wall',))
@own('stairrail')
def stairrail(c):
    """hand rail of the stairs, on the lake side: zero as the stairs"""
    seed(122); K=HK(); y=1.26; P=[(.10,y,1.15),(.10,y,1.98),(.22,y,2.04),(1.5,y,1.42),(2.75,y,.80),(2.82,y,.70),(2.82,y,-.42)]; K.tube(np.vstack([[P[0]],[(.10,y,1.86)],spl([(.10,y,1.90),(.115,y,1.985),(.20,y,2.03),(.34,y,1.97)],10),[(1.5,y,1.40)],spl([(2.62,y,.86),(2.76,y,.77),(2.82,y,.62)],8),[(2.82,y,-.42)]]),.021,18,'zinc'); K.tube([(1.45,y,.20),(1.45,y,1.44)],.018,16,'zinc'); fin(c,'rail',K)
# ================================================================ sailing boats with their sails down
@own('sail',(7.6,2.4,(.70,.70,.68)),(6.4,2.1,(.02,.06,.18)))
def sail(c,q,i):
    """the sailing boats of the lake at rest: sails taken down, boom under its blue cover, a tent over the cockpit, fenders. Bow at -y like the pictures of the other boats, zero = level of the water"""
    L,B_,col=q; g=seed(130+i); K=HK(); hull='q_white' if not i else 'q_navy'; n=61; y=np.linspace(-L/2,L/2,n); u=(y+L/2)/L; hb=B_/2*np.where(u<.6,1-(1-np.minimum(u/.6,1))**1.9,1-.30*(np.maximum(u-.6,0)/.4)**1.7); hb[0]=.02; sh=.78+.30*(1-u)**2.2
    pr=spl([(0,-.45),(.30,-.40),(.62,-.28),(.86,-.05),(.955,.30),(.99,.70),(1.,1.)],22)
    P=lambda a,b,j:(hb[j]*a,y[j],b*sh[j] if b>0 else b*(1-.6*abs(2*u[j]-1)**2))
    for sd in(-1,1):
        X=np.array([[(sd*P(a,b,j)[0],*P(a,b,j)[1:]) for a,b in pr] for j in range(n)]); kk=16; K.grid(X[:,:kk],'q_low',flip=sd>0) if 0 else None; K.grid(X,hull,flip=sd>0); K.tube(np.array([(sd*(hb[j]+.004),y[j],sh[j]-.09) for j in range(1,n)]),.011,8,'q_white' if i else 'bluep'); K.sweep([(-.022,-.02),(.024,-.02),(.030,0),(.022,.022),(-.022,.022)],[(np.array([sd*hb[j],y[j],sh[j]+.012]),np.array([1.,0,0]),Z_) for j in range(n)],m=hi['larch'])
    K.sweep([(-.024,-.02),(.024,-.02),(.012,.022),(-.012,.022)],[(np.array([0,-L/2-.002-.010*z,z]),np.array([1.,0,0]),np.array([0,-1.,0])) for z in np.linspace(sh[0]+.02,-.34,12)],hi['larch'])
    W0_,W1=int(n*.56),int(n*.93); dk=lambda j,s:np.array([s*hb[j]*.985,y[j],sh[j]+.012+.045*(1-s*s)])                                  # deck, planked, with a cockpit
    S=np.linspace(-1,1,13); cw=.60
    for j in range(n-1):
        for a,b in zip(S[:-1],S[1:]):
            if W0_<=j<W1 and a>=-cw and b<=cw: continue
            K.add([dk(j,a),dk(j,b),dk(j+1,b),dk(j+1,a)],[[0,1,2,3]],'larch',.35+.1*((a>0)^(j%2)),tc=[(p[1],p[0],0) for p in(dk(j,a),dk(j,b),dk(j+1,b),dk(j+1,a))])
    tr=np.array([(s*hb[-1],y[-1],0.) for s in np.linspace(-1,1,9)]); K.add([(-hb[-1],y[-1],sh[-1]),(hb[-1],y[-1],sh[-1]),*[(s*hb[-1]*pr[k,0],y[-1],pr[k,1]*sh[-1] if pr[k,1]>0 else pr[k,1]*.4) for s,k in((1,14),(1,8),(1,4),(-1,4),(-1,8),(-1,14))]],[[1,0,7,2],[2,7,6,3],[3,6,5,4]],hull)
    ck=[(dk(j,-cw),dk(j,cw)) for j in range(W0_,W1+1)]; lo=.22
    for s,fl in((0,False),(1,True)): A=np.array([[p[s]+[0,0,.05],p[s]*[1,1,0]+[0,0,lo]] for p in ck]); K.grid(A,'larch',flip=fl)
    for j,fl in((W0_,True),(W1,False)): a,b=dk(j,-cw),dk(j,cw); K.add([a+[0,0,.05],b+[0,0,.05],[b[0],b[1],lo],[a[0],a[1],lo]],[[0,1,2,3]] if fl else [[3,2,1,0]],'larch')
    K.grid(np.array([[[p[0][0],p[0][1],lo],[p[1][0],p[1][1],lo]] for p in ck]),'deck',flip=False); [K.box((s*(hb[W1-4]*cw-.16),(y[W0_]+y[W1])/2,.50),(.30,y[W1]-y[W0_]-.04,.03),None,.006,'larch') for s in(-1,1)]
    K.box((0,y[int(n*.40)],sh[int(n*.4)]+.16),(B_*.46,L*.27,.26),None,.07,'q_white'); [K.box((s*(B_*.23+.002),y[int(n*.40)],sh[int(n*.4)]+.17),(.012,L*.15,.10),None,.004,'dark') for s in(-1,1)]; K.box((0,y[int(n*.40)]-.1,sh[int(n*.4)]+.31),(.52,.56,.05),None,.012,'larch')
    my=-.75; H_=L*1.26; K.cyl((0,my,.78),(0,my,H_),.052,24,r1=.036,m=hi['zinc']); by=min(my+L*.46,L/2-.25); a0,a1=np.array([0,my+.08,1.62]),np.array([0,by,1.66]); K.cyl(a0,a1,.036,20,m=hi['zinc'])
    t=np.linspace(0,1,60); r=(.045+.085*np.sin(np.pi*np.clip(t*.92+.08,0,1))**.6)*(1-.35*t); A=np.linspace(0,2*np.pi,33); V=[]                       # the sail rolled up under its cover, laced below
    for s,q_ in zip(t,r): cc=a0+(a1-a0)*(-.01+1.02*s)+[0,0,.055+q_*.35]; w=1+.07*np.sin(s*46+3*np.sin(A))+.04*np.sin(s*90+A*2); V.append(np.stack([cc[0]+q_*.72*w*np.cos(A),np.full(33,cc[1]),cc[2]+q_*1.05*w*np.sin(A)-.02*(np.sin(A)<0)],1))
    V=np.array(V); V[:,-1]=V[:,0]; K.grid(V,'q_cover',flip=False); [K.add(np.vstack([V[e][:-1],[V[e].mean(0)]]),[[(k+1)%32,k,32,32] if e else [k,(k+1)%32,32,32] for k in range(32)],'q_cover') for e in(0,-1)]; [ropeline(K,np.stack([.0*A+(.05+.10*0)*0+V[int(s*59)][:,0]*1.04,V[int(s*59)][:,1],V[int(s*59)][:,2]+(V[int(s*59)][:,2]-V[int(s*59)][:,2].mean())*.04],1),.0035,pitch=.03) for s in np.linspace(.06,.95,9)]
    b0,b1=my+.75,min(by+.25,L/2-.10); nn=26; T=[]                                          # tent over the boom
    for s in np.linspace(0,1,nn): yy=b0+(b1-b0)*s; j=int(np.argmin(abs(y-yy))); ridge=np.array([0,yy,1.80+.05*np.sin(s*np.pi)-.03*np.sin(s*np.pi*4)**2]); row=[]
    for s in np.linspace(0,1,nn):
        yy=b0+(b1-b0)*s; jj=np.interp(yy,y,hb); zz=np.interp(yy,y,sh); row=[]
        for v in np.linspace(-1,1,29): k=abs(v); row.append(((jj+.03)*np.sign(v)*k**.92,yy,1.86-(1.86-zz-.03)*k**1.12-.055*np.sin(np.pi*k)*(1+.5*np.cos(s*np.pi*8))+.008*np.sin(s*37+v*9)))
        T.append(row)
    T=np.array(T); T[...,2]=np.where(np.abs(T[...,0])<.02,T[...,2],T[...,2]); K.grid(T,'q_tent'); K.grid(T-[0,0,.004],'q_tent',flip=True)
    if 1: [ropeline(K,[(sd*np.interp(yy,y,hb)*1.02,yy,np.interp(yy,y,sh)+.03),(sd*(np.interp(yy,y,hb)+.012),yy,np.interp(yy,y,sh)-.10)],.003,pitch=.03) for sd in(-1,1) for yy in np.linspace(b0+.1,b1-.1,8)]
    for p in((0,-L/2+.08,sh[0]+.02),(B_/2*.95,my+.45,.95),(-B_/2*.95,my+.45,.95),(0,L/2-.05,.95)): K.cyl((0,my,H_-.06),p,.0032,8,m=hi['steel'])
    [K.cyl((s*.42,my,H_*.62),(0,my,H_*.62),.012,10,m=hi['zinc']) for s in(-1,1)]; [K.cyl((s*B_/2*.93,my-.05,.95),(s*.42,my,H_*.62),.0028,8,m=hi['steel']) for s in(-1,1)]; [K.tube(sag((s*.03,my-.055,1.0),(s*.03,my-.05,H_-.1),.0),.0035,6,'q_rope') for s in(-1,1)]
    for sd,ys in((-1,(.28,.50,.74)),(1,(.32,.70))):                                         # fenders
        for q_ in ys: j=int(q_*n); x=sd*(hb[j]+.085); z0=sh[j]-.18; K.lathe((x,y[j],z0),-Z_,[(0,.0),(.0,.018),(.03,.022),(.05,.060),(.10,.080),(.40,.080),(.45,.060),(.47,.022),(.49,.018),(.49,0)],28,'q_white' if q_!=ys[1] else 'q_hull'); ropeline(K,[(sd*(hb[j]-.01),y[j],sh[j]+.045),(sd*(hb[j]+.035),y[j],sh[j]+.03),(x,y[j],z0)],.005,pitch=.035)
    for yy,s in((-L/2+.55,0),(L/2-.35,-1),(L/2-.35,1)): x=s*(np.interp(yy,y,hb)-.10); z=np.interp(yy,y,sh)+.055; [K.box((x,yy+d,z+.012),(.022,.022,.03),None,.004,'steel') for d in(-.03,.03)]; K.tube(spl([(x,yy-.10,z+.040),(x,yy,z+.030),(x,yy+.10,z+.040)],12),.010,10,'steel')
    fin(c,'boat',K)
@own('mooring_a')
def mooring_a(c): moor(c,0)
@own('mooring_b')
def mooring_b(c): moor(c,1)
def moor(c,i):
    """lines of the two boats, measured outside (st_quay_yard.py writes them down)"""
    K=HK(); seed(140+i)
    for a,b,s in json.load(open(B+'geo/st_quay_lines.json'))[i]: P=sag(a,b,s,40); ropeline(K,P,.0095,pitch=.05); t=np.linspace(0,4*np.pi,50); ropeline(K,np.stack([b[0]+.018*np.cos(t),b[1]+.018*np.sin(t)*.6,b[2]-.01+t*.003],1),.0095,pitch=.05)
    fin(c,'lines',K)
