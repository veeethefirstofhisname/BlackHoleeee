"""what stands beside the roads: guard posts with their pipes, kilometre stones, warning signs, snow poles, bus stops. Zero point: the ground; a sign looks along +y"""
from st_signs_kit import *; from st_signs_mat import I; from st_signs_rail import ring,onpipe,panel; import st_signs_art as art
ZR=(.40,.82); SPAN=2.5                                                                # heights of the two pipes over the ground, distance of the posts
def post(i):
    """concrete post with two holes for the pipes. i: 0 1 good ones, 2 3 old with moss, 4 leans and has lost a corner, 5 struck by a car: the iron comes out"""
    def f(K):
        g=K.g; w=.165; h=(1.05,1.04,1.02,1.05,1.03,1.00)[i]; wear=(.010,.012,.020,.024,.034,.030)[i]; stone(K,rr(w,w),-.62,h,I.conc,taper=.10,top='pyramid',hs=.030,h=.0165,seed=30+i,rough=.0016+.0006*i,wear=wear,edge=.014,r=.018,moss=(.35,.45,.85,.95,.75,.55)[i],a=g.random(),lean=(0,.008,-.012,.010,.045,-.02)[i],
          rust=[(s*.083+(0,.008,-.012,.010,.045,-.02)[i]*z,0,z-.02,.030,(.16,.2,.34,.30,.4,.45)[i],(.6,.5,.95,.8,1.,1.)[i]) for z in ZR for s in(-1,1)]); v,q,n,uv,m,a,c,w_,tc=K.L[0]
        if i>=4:                                                                      # a corner has gone, the rods can be seen
            o=np.array([.08,.08,h-.04]) if i==4 else np.array([-.08,.085,.52]); d=np.linalg.norm((v-o)*[1,1,.42 if i==4 else .30],axis=1); r=(.085 if i==4 else .075)*(1+.35*vn(v,.05,77,2)); k=np.clip(1-d/r,0,1); s=np.sign(o[0]); v=v-np.c_[s*k*.075,k*.075,0*k]; K.L[0]=(v,q,n,uv,m,a,np.where(k>0,.25,c),w_,tc)
            x=.052*np.sign(o[0]); zz=(h-.30,h-.045) if i==4 else (.34,.72); K.tube([(x,.052,zz[0]-.05),(x*1.04,.056,sum(zz)/2),(x*(1.0 if i==4 else 1.5),.055 if i==4 else .085,zz[1])],.0065,10,I.rust)
            if i==5: K.tube([(x,.052,.45),(x*.3,.070,.455),(-x*.6,.054,.45)],.0035,8,I.rust)
    return f
def rails(i):
    """two pipes from post to post, SPAN long, along +y. 0 rust, 1 with a joint and rests of white paint, 2 bent by a car"""
    def f(K):
        g=K.g
        for z in ZR:
            t=np.linspace(0,1,40); b=(.0,.004,.085 if z>.6 else .055)[i]; P=np.c_[-b*np.exp(-((t-.56)/.16)**2)+.002*np.sin(t*7+z*9),t*SPAN,z-.004*np.sin(t*np.pi)-.35*b*np.exp(-((t-.56)/.18)**2)]; r=np.full(40,.0245); r*=1-.10*np.exp(-((t-.56)/.05)**2)*(i==2); K.tube(P,r,20,(I.rust,I.white,I.rust)[i],ends='flat',c=.55+.4*np.clip(vn(P,.12,int(z*50)+i),0,1))
            if i==1: K.lathe((P[14][0],P[14][1]-.06,P[14][2]),(0,1,0),[(0,.0255),(.002,.0315),(.118,.0315),(.120,.0255)],20,I.galv,.002); K.many([P[14]+[0,s*.035,.0315] for s in(-1,1)],[(0,0,1)],bolt(.008,.007),m=I.rust)
    return f
def rail_stub(K):
    """the last bit of the pipes behind the end post, closed with caps"""
    for z in ZR: K.tube([(0,0,z),(0,.16,z)],.0245,20,I.rust,ends='flat'); K.lathe((0,.145,z),(0,1,0),[(0,.0285),(.022,.0285),(.030,.018),(.031,0)],20,I.iron,.003)
def kmstone(n):
    def f(K):
        w,d,h=.27,.19,.66; stone(K,rr(w,d),-.45,h,I.gran,taper=.06,top='dome',hs=.050,h=.019,seed=n+90,rough=.0035,wear=.018,edge=.020,r=.030,moss=.75,lean=K.g.normal(0,.018)); L=K.L[0][0]; from skin import text2d; from scipy.spatial import cKDTree
        for s in(1,-1):
            for t,cap,z in((str(n),.155,.44),('km',.055,.265)): v,q,b=text2d(t,cap); v=v-[b/2,cap/2]; p=np.c_[-s*v[:,0],np.zeros(len(v)),v[:,1]+z]; m=L[:,1]*s>0; D,i=cKDTree(L[m][:,[0,2]]).query(p[:,[0,2]],k=3); W=1/np.maximum(D,1e-5); p[:,1]=(L[m][:,1][i]*W).sum(1)/W.sum(1)+s*.0018; K.add(p,q,(0,s,0),v,I.black,.3,.55+.25*np.clip(vn(np.c_[v,0*v[:,:1]],.05,n),0,1))
    return f
# ---- warning signs: a triangle with a red rim, 70 cm
S3=.70
def tri(s,r,n=7):
    h=s*math.sqrt(3)/2; return fil([(-s/2,-h/3),(s/2,-h/3),(0,2*h/3)],r,n)[0]
def thick(P,w):
    P=np.asarray(P,float); t=np.gradient(P,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True); n=np.c_[-t[:,1],t[:,0]]; w=np.broadcast_to(w,len(P))[:,None]; return np.concatenate([P-n*w/2,(P+n*w/2)[::-1]])
def arrow(P,w,a):
    """a bent arrow: thick line and head"""
    P=np.asarray(P,float); d=unit(P[-1]-P[-2]); n=np.array([-d[1],d[0]]); return [thick(P,w),np.array([P[-1]-n*a*.62-d*.001,P[-1]+d*a,P[-1]+n*a*.62-d*.001])]
def symbol(k):
    from skin import spl
    if k in('bend_r','bend_l'):
        s=1 if k=='bend_r' else -1; q=arrow([(-.055*s,-.165),(-.055*s,-.10),(-.055*s,-.045)]+[(-.055*s+.075*s*(1-math.cos(t)),-.045+.075*math.sin(t)) for t in np.linspace(0,1.0,8)[1:]]+[(.028*s,.052)],.040,.075); return q if s>0 else [x[::-1] for x in q]
    if k=='zig': return arrow(spl([(-.045,-.165),(-.045,-.11),(-.02,-.075),(.03,-.045),(.045,-.01),(.02,.03),(.0,.06)],26),.036,.065)
    if k=='narrow': return [thick(spl([(-.085,-.165),(-.082,-.09),(-.045,-.03),(-.04,.09)],20),.028),thick(spl([(.085,-.165),(.082,-.09),(.045,-.03),(.04,.09)],20),.028)]
    if k=='steep': return [np.array([(-.17,-.165),(.17,-.165),(-.10,.035)])]
    g=np.random.default_rng(4); Q=[np.array([(-.17,-.165),(-.06,-.165),(-.075,-.10),(-.10,-.06),(-.098,-.0),(-.125,.045)])]
    for x,z,r in((-.02,-.01,.026),(.035,-.075,.030),(.03,.045,.020),(.085,-.14,.028),(.0,-.145,.018)): a=np.sort(g.uniform(0,2*np.pi,7)); Q.append(np.c_[x+r*np.cos(np.linspace(0,2*np.pi,7,endpoint=False)+.4)*g.uniform(.8,1.15,7),z+r*np.sin(np.linspace(0,2*np.pi,7,endpoint=False)+.4)*g.uniform(.8,1.15,7)])
    return Q
def warn(k):
    def f(K):
        g=K.g; K.SCREW=I.rust; z=2.02; onpipe(K,z+.40,(z-.12,z+.16),lean=(g.normal(0,.035),g.normal(0,.03)),bow=g.normal(0,.014)); o=(0,.0425,z); panel(K,tri(S3,.045),z,I.white,[(0,.16+.10),(0,-.155-.02)],chips=[(g.uniform(-.25,.25),-.19,.018),(.12,.12,.013)]); ring(K,tri(S3-.018,.038),tri(S3-.20,.012),o,I.red)
        for q in symbol(k):
            v,q_=fill(q,h=.03); K.add(np.c_[-v[:,0],np.full(len(v),.0425),v[:,1]+z],q_,(0,1,0),v,I.black,0.,.5)
        if k=='steep': words(K,'14 %',.055,(-.055,.0432,z+.022),I.black)
        if k=='narrow': K.box((0,.038,z-.36),(.44,.003,.20),r=.0012,m=I.white); words(K,'2.3 m',.085,(0,.0400,z-.36),I.black); clamp(K,(0,0,z-.36),.030,I.zinc,I.rust)
    return f
def snowpole(i):
    """a stripped young larch with rings of paint, put into the ground every autumn, never taken out again"""
    def f(K):
        g=K.g; h=(2.55,2.35,2.62,1.72)[i]; n=46; t=np.linspace(0,1,n); z=-.5+(h+.5)*t; le=((.05,.02),(-.13,.05),(.02,-.10),(.16,.09))[i]; P=np.c_[le[0]*t*t+.012*np.sin(t*5+i),le[1]*t*t+.010*np.sin(t*4+2*i),z]; r=(.034-.010*t)*(1+.05*vn(P,.10,i+3)); red=(z>h-.95)&(z<=h-.62)|(z>h-.32); a=np.arange(16); an=np.linspace(0,2*np.pi,17)
        V=np.stack([P[:,None,0]+(r[:,None]*np.cos(an)),P[:,None,1]+(r[:,None]*np.sin(an)),np.repeat(z[:,None],17,1)],-1); V+=((vn(V,.03,i)*.0012)[...,None])*np.stack([np.cos(an),np.sin(an),0*an],-1)[None]
        for lo,hi,m in((-.5,h-.95,I.pole),(h-.95,h-.62,I.red),(h-.62,h-.32,I.white),(h-.32,h,I.red)):
            zz=np.linspace(lo,hi,max(int((hi-lo)/.045),4)); w=np.stack([np.stack([np.interp(zz,z,V[:,j,k]) for j in range(17)],1) for k in range(3)],-1); o=0 if m==I.pole else .0006; w=w+np.stack([np.cos(an),np.sin(an),0*an],-1)[None]*o; K.grid(w,m=m,c=.5+.45*np.clip(vn(w,.06,i+9,2)-.05,0,1),uv=np.stack([np.broadcast_to(zz[:,None],w.shape[:2]),np.broadcast_to(an*.03,w.shape[:2])],-1))
        e=V[-1]; K.add(np.concatenate([e[:16],e[:16].mean(0)[None]]),[[j,(j+1)%16,16,16] for j in range(16)],(0,0,1),None,I.pole if i==3 else I.red,.5,.8)
        for _ in range(4): k=g.integers(8,36); q=g.uniform(0,6.28); d=np.array([math.cos(q),math.sin(q),.3]); K.lathe(P[k]+d*r[k]*.7,d,[(0,.012),(.010,.009),(.014,.006),(.015,0)],10,I.pole,.002)
    return f
# ---- bus stops: the shelter stands with its open side to +y, zero: middle of the floor's front edge
def paper(K,n,c,w,h,X=FR[0],Y=FR[1],k=10,wave=.003,seed=1):
    u0,v0,u1,v1=art.uv(n); a,b=np.meshgrid(np.linspace(0,1,k),np.linspace(0,1,k)); X,Y,c=(np.asarray(q,float) for q in(X,Y,c)); Z=np.cross(X,Y); d=vn(np.stack([a*w,b*h,0*a+seed],-1),.12,seed,2)*wave; V=c+((a-.5)*w)[...,None]*X+((b-.5)*h)[...,None]*Y+(d+wave)[...,None]*Z; K.grid(V,uv=np.stack([u0+(u1-u0)*a,v0+(v1-v0)*b],-1),m=I.table,a=.5)
def case(K,c,w,h,n,X=FR[0],Y=FR[1]):
    """a flat show case behind glass"""
    X,Y,c=(np.asarray(q,float) for q in(X,Y,c)); Z=np.cross(X,Y); R=np.stack([X,Z,Y],1); K.box(c+Z*.008,(w+.05,.016,h+.05),R,r=.002,m=I.board)
    for s in(-1,1): K.box(c+X*s*(w/2+.018)+Z*.026,(.040,.052,h+.075),R,r=.004,m=I.wood); K.box(c+Y*s*(h/2+.018)+Z*.026,(w,.052,.040),R,r=.004,m=I.wood)
    paper(K,n,c+Z*.017,w-.02,h-.02,X,Y); K.add([c+X*a*w/2+Y*b*h/2+Z*.038 for a,b in((-1,-1),(1,-1),(1,1),(-1,1))],[[0,1,2,3]],Z,None,I.glass,0.); K.cyl(c+X*(w/2+.018)+Z*.052,c+X*(w/2+.018)+Z*.055,.006,12,m=I.brass)
def shelter(k):
    """k 0: at the quay, larch boards, roof of corrugated iron; 1: at the lake road, smaller, older, on a low wall of concrete, roof of old iron too"""
    def f(K):
        g=K.g; W,D,HF,HB=((3.9,1.65,2.52,2.16),(2.9,1.50,2.42,2.10))[k]; T=.13; wd=(I.board,I.plank)[k]; zt=lambda y:HF+(HF-HB)/D*y                     # y from 0 (front) to -D
        stone(K,rr(W+.34,D+.36,c=(0,-D/2+.02)),-.62,.055,I.conc,h=.060,seed=6+k,rough=.004,wear=.02,edge=.02,r=.05,moss=.30,rust=())
        if k: [stone(K,rr(a,b,c=(x,y)),.05,.46,I.conc,h=.035,seed=9+i,rough=.004,wear=.02,edge=.014,r=.012,moss=.55) for i,(a,b,x,y) in enumerate(((W,.15,0,-D+.075),(.15,D-.17,-W/2+.075,-D/2-.075+.0),(.15,D-.17,W/2-.075,-D/2-.075)))]
        lo=.055 if not k else .48
        for x in(-1,1):
            for y in(-.07,-D+.07): z0=.055 if (y>-.1 or not k) else lo; K.box((x*(W/2-.07),y,(z0+zt(y)-.02)/2),(T,T,zt(y)-.02-z0),r=.008,m=(I.wood,I.post)[k],g=2,ins=.012,seg=2); z0<.1 and K.box((x*(W/2-.07),y,.07),(.17,.17,.012),r=.002,m=I.iron)
            K.sweep(fil(rr(.075,.12),.006,2),[(x*(W/2-.07),.18,zt(.18)+.04),(x*(W/2-.07),-D-.14,zt(-D-.14)+.04)],m=(I.wood,I.post)[k])
            b=np.array([(x*(W/2-.07),-.12,zt(0)-.42),(x*(W/2-.07)*1.,-.50,zt(-.4)-.02)]); K.sweep(fil(rr(.055,.075),.005,2),b,(1,0,0),m=(I.wood,I.post)[k]); b=np.array([(x*(W/2-.13),-.07,zt(0)-.46),(x*(W/2-.55),-.07,zt(0)-.04)]); K.sweep(fil(rr(.055,.075),.005,2),b,(0,1,0),m=(I.wood,I.post)[k])
        for y in(-.07,-D+.07): K.box((0,y,zt(y)-.065),(W,.09,.13),r=.007,m=(I.wood,I.post)[k],g=0,ins=.01)
        for y in np.linspace(.10,-D-.06,4): K.box((0,y,zt(y)+.125),(W+.34,.06,.045),r=.004,m=(I.wood,I.post)[k],g=0)
        def wall(p,q,z0,top,hole=None):
            """upright boards with a gap of a few millimetres and laths behind; hole: (u0,u1,z0,z1) a window"""
            p,q=np.array(p),np.array(q); L=np.linalg.norm(q-p); d=(q-p)/L; n=np.array([d[1],-d[0]]); u=0.
            while u<L-.03:
                w=min(g.uniform(.115,.165),L-u); c=p+d*(u+w/2); t=top(c[1]); R=np.array([[d[0],n[0],0],[d[1],n[1],0],[0,0,1.]]); a=g.random(); sp=[(z0+g.uniform(0,.012),t)] if hole is None or u+w<hole[0] or u>hole[1] else [(z0,hole[2]),(hole[3],t)]
                for z,z_ in sp: K.box((c[0]+n[0]*g.normal(0,.0015),c[1]+n[1]*g.normal(0,.0015),(z+z_)/2),(w-g.uniform(.002,.007),.022,z_-z),R@rot((0,1,0),g.normal(0,.12)),r=.0025,m=wd,a=a,g=2,ins=.006)
                for zz in(z0+.25,(z0+t)/2+.1,t-.20):
                    if hole is None or not(u+w>hole[0] and u<hole[1] and hole[2]-.02<zz<hole[3]+.02): s=1; K.many([(c[0]+n[0]*.0115,c[1]+n[1]*.0115,zz+g.normal(0,.006))],[(n[0],n[1],0)],rivet(.0035,.0012,8),m=I.rust)
                u+=w
            if hole is not None:
                a,b=p+d*hole[0],p+d*hole[1]; m_=(a+b)/2
                for z in(hole[2],hole[3]): K.box((*m_,z),(hole[1]-hole[0]+.08,.07,.045),R,r=.004,m=(I.wood,I.post)[k],g=0)
                for c in(a,b): K.box((*c,(hole[2]+hole[3])/2),(.045,.07,hole[3]-hole[2]),R,r=.004,m=(I.wood,I.post)[k],g=2)
                A=[(*a,hole[2]),(*b,hole[2]),(*b,hole[3]),(*a,hole[3])]; K.add(A,[[0,1,2,3]],None,None,I.glass,0.)
        yb=-D+.02; wall((W/2-.02,yb),(-W/2+.02,yb),lo,lambda y:zt(-D+.02)-.02); sd=lambda x,s:wall(*((( x,-.14),(x,-D+.05)) if s>0 else ((x,-D+.05),(x,-.14))),lo,lambda y:zt(y)-.02,(.42,1.08,1.18,1.76) if not k else None); sd(W/2-.02,-1 if 0 else 1); sd(-W/2+.02,-1)
        for z in(lo+.30,(lo+HB)/2+.12,HB-.22): K.box((0,-D+.055,z),(W-.26,.045,.075),r=.004,m=(I.wood,I.post)[k],g=0)                   # laths inside
        # roof: sheets of corrugated iron with rust from the nails
        wx=np.linspace(-W/2-.24,W/2+.24,int((W+.48)/.0095)); ys=np.linspace(.30,-D-.26,26); X,Y=np.meshgrid(wx,ys); sh=np.floor((X+W/2+.24)/.84); wv=.0095*np.sin(X*2*np.pi/.076); Zz=np.vectorize(zt)(Y)+.158+wv+.0022*((sh%2))+vn(np.stack([X,Y,0*X],-1),.45,5+k)*.006
        for m_,o,fl in((I.galv if not k else I.rust,.0,False),(I.zinc,-.0014,True)): K.grid(np.stack([X,Y,Zz+o],-1),m=m_,flip=not fl,a=.4,c=(.5+.35*np.clip(vn(np.stack([X*3,Y,0*X],-1),.25,8),0,1)*(np.abs(Y-.30)<.4)))
        N=[(x,y,zt(y)+.158+.0095) for y in np.linspace(.10,-D-.06,4) for x in np.arange(-W/2-.24+.019,W/2+.22,.076*3)]; K.many(N,[(0,.14,1)],bolt(.007,.005,thread=0),m=I.rust)
        for x in(-1,1): K.box((x*(W/2+.245),-D/2+.02,(zt(.3)+zt(-D-.26))/2+.135),(.022,D+.56,.115),rot((1,0,0),math.degrees(math.atan((HF-HB)/D))),r=.003,m=(I.wood,I.plank)[k],g=1)
        gy=-D-.31; t=np.radians(np.linspace(180,360,13)); P=np.c_[gy+.052*np.cos(t),zt(-D-.26)+.120+.052*np.sin(t)]; xs=np.linspace(-W/2-.27,W/2+.27,20); [K.grid(np.stack([np.repeat(xs[:,None],13,1),np.repeat(P[None,:,0],20,0)*1.,np.repeat(P[None,:,1],20,0)-.018*(xs[:,None]/W+.5)-o],-1),m=I.zinc,flip=fl) for o,fl in((0,True),(.0012,False))]          # gutter and its pipe
        K.tube(TK.bend([(W/2+.12,gy,zt(-D-.26)+.05),(W/2+.12,gy,zt(-D-.26)-.05),(W/2+.12,-D-.06,zt(-D-.26)-.20),(W/2+.12,-D-.06,.10),(W/2+.12,-D-.16,.04)],.05),.030,18,I.zinc)
        # bench along the back wall
        y0=-D+.15; L=W-.62 if not k else W-.60
        for x in np.linspace(-L/2+.2,L/2-.2,3): K.box((x,y0+.19,.255),(.075,.34,.40),r=.006,m=I.wood if not k else I.conc,g=2)
        for j in range(4): K.box((0,y0+.055+j*.098,.475),(L,.086,.036),r=.007,m=(I.wood,I.post)[k],a=g.random(),g=0,ins=.010,seg=2)
        for j in range(2): K.box((0,y0-.055+.012*j,.72+j*.13),(L,.026,.095),r=.006,m=(I.wood,I.post)[k],a=g.random(),g=0,ins=.010,seg=2)
        # what hangs on the wall
        case(K,(-.62 if not k else -.45,-D+.095,1.50),.50,.70,'table'); case(K,(.12 if not k else .30,-D+.095,1.50),.50,.70,'notice') if not k else paper(K,'notice',(.40,-D+.086,1.48),.34,.47,wave=.006,seed=3)
        if not k: case(K,(1.12,-D+.095,1.55),1.05,.31,'plan')
        K.SCREW=I.rust; board(K,rr(1.10,.20),(0,.02+.012,HF-.075),I.enamb,I.black,th=.0018,screws=[(s*.51,0) for s in(-1,1)],h=.014,chips=[(.53,-.08,.02),(-.30,.095,.010)],cr=.01); words(K,'BUS STOP',.105,(0,.0345,HF-.075),I.enam,space=1.1); K.box((0,.0,HF-.075),(1.0,.062,.16),r=.004,m=I.wood)
        # leaves, stubs and dirt in the corners
        for i in range(26 if k else 16): x=g.uniform(-W/2+.2,W/2-.2); y=-D+.12+abs(g.normal(0,.18)); leaf(K,(x,y,.060+(.0 if not k else .0)+.004*g.random()),g)
    return f
def leaf(K,c,g,s=None):
    s=s or g.uniform(.022,.042); t=np.linspace(0,1,7); w=np.sin(t*np.pi)**.8*.36; cu=g.uniform(.1,.5); P=[]
    for q in(-1,0,1): P.append(np.c_[(t-.5),q*w,cu*(abs(q)*.35*w/.36+(t-.5)**2*1.2)])
    K.push(rot((0,0,1),g.uniform(0,360))@rot((1,0,0),g.normal(0,14)),c); K.grid(np.stack(P)*s*2,m=I.board,a=g.random(),c=.6,flip=False); K.grid(np.stack(P)*s*2-[0,0,.0004],m=I.board,a=g.random(),c=.4,flip=True); K.pop()
def busflag(K):
    """the sign at the edge of the road: blue disc, yellow board with the number of the line, small timetable"""
    K.SCREW=I.rust; onpipe(K,2.72,(2.30,2.52,1.98),lean=(.025,.0)); panel(K,rr(.42,.42),2.42,I.blue,[(0,.11),(0,-.11)],cr=.035,chips=[(-.19,-.18,.018)]); q=[rr(.27,.15,.022,c=(0,.030)),]; [K.add(np.c_[-v[:,0],np.full(len(v),.0425),v[:,1]+2.42],f,(0,1,0),v,I.white,0.,.5) for q_ in q for v,f in[fill(q_,h=.03)]]
    K.add(*(lambda v:(np.c_[-v[:,0],np.full(4,.0430),v[:,1]+2.42],[[0,1,2,3]]))(rr(.225,.060,0,c=(0,.058))),(0,1,0),None,I.blue,0.,.5); [K.add(np.c_[-v[:,0],np.full(len(v),.0430),v[:,1]+2.42],f,(0,1,0),v,I.black if 0 else I.white,0.,.5) for x in(-.08,.08) for v,f in[fill(ngon(.026,24,c=(x,-.052)),h=.02)]]; words(K,'BUS',.052,(0,.0428,2.42-.128),I.white)
    panel(K,rr(.42,.17),2.06,I.yellow,[(-.17,0),(.17,0)],cr=.02); words(K,'LAKE BUS 1',.050,(0,.0427,2.06),I.black,w=.30); [clamp(K,(0,0,z),.030,I.zinc,I.rust) for z in(2.06,)]
def bin_(K):
    """a bin of galvanised sheet that hangs on a post"""
    pipe(K,0,0,-.4,1.02,.024,I.galv); stone(K,ngon(.13,16),-.4,.02,I.conc,top='dome',hs=.02,h=.03,wear=.015,rough=.005,r=0.,moss=.8); c=(0,.19,.38); K.lathe(c,(0,0,1),[(0,0),(0,.138),(.030,.142),(.034,.146),(.44,.160),(.446,.165),(.456,.163),(.456,.156),(.44,.154),(.04,.138),(.04,0)],48,I.galv,.002); K.lathe((0,.19,.88),(0,0,1),[(0,0),(0,.168),(.004,.172),(.020,.168),(.045,.10),(.050,0)],48,I.galv,.003)
    for s in(-1,1): K.between((s*.150-.006,.17,.80),(s*.150+.006,.21,.89),m=I.galv,r=.002)
    for z in(.48,.74): K.between((-.05,.018,z-.015),(.05,.05,z+.015),m=I.iron,r=.002)
    g=K.g
    for i in range(5): K.push(rot((0,0,1),g.uniform(0,360))@rot((1,0,0),g.uniform(-30,30)),(g.uniform(-.07,.07),.19+g.uniform(-.07,.07),.80)); X,Y=np.meshgrid(np.linspace(-.05,.05,9),np.linspace(-.04,.04,8)); Z=vn(np.stack([X,Y,X*0+i],-1),.022,i,2)*.016; [K.grid(np.stack([X,Y,Z+o],-1),m=(I.cream,I.white,I.board)[i%3],flip=fl) for o,fl in((0,False),(-.0005,True))]; K.pop()
def models():
    S={'post_%s'%'abcdef'[i]:post(i) for i in range(6)}; S.update({'guard_%s'%'abc'[i]:rails(i) for i in range(3)}); S['guard_stub']=rail_stub; S.update({'kmstone_%d'%n:kmstone(n) for n in(1,2,3,4)}); S.update({'road_'+k:warn(k) for k in('bend_r','bend_l','zig','narrow','steep','rocks')}); S.update({'snowpole_%s'%'abcd'[i]:snowpole(i) for i in range(4)}); S.update(bus_shelter_a=shelter(0),bus_shelter_b=shelter(1),bus_flag=busflag,bus_bin=bin_); return S
