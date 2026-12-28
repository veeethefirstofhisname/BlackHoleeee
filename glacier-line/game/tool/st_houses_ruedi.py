"""Ruedi's house from outside, and the garden around it. The living room is in st_houses_room.py"""
from st_houses_kit import *
S_=lambda z=0.:Fr((0,-RY,z),(0,-1,0)); N_F=lambda z=0.:Fr((0,RY,z),(0,1,0)); W_F=lambda z=0.:Fr((-RX,0,z),(-1,0,0)); E_F=lambda z=0.:Fr((RX,0,z),(1,0,0))
SIDE=dict(S=S_,N=N_F,W=W_F,E=E_F); UU=lambda s,q:-q if s in 'SE' else q                  # place along a wall -> u of its frame
RIDGE=RZR
def boards(K,f,u0,u1,z0,top,holes=(),m='log',w=(.13,.19),th=.026,o=.0,strip_=True,gap=.004,low=None):
    """upright boards with strips over the joints, cut out around the windows; top: height as a function of u"""
    g=house.g; u=u0; J=[]
    while u<u1-.03:
        b=min(g.uniform(*w),u1-u); b=u1-u if u1-u-b<.07 else b; uc=u+b/2; hi_z=min(top(u+.004),top(u+b-.004)); a0=z0 if low is None else low(uc); cut=[(h[2],h[3]) for h in holes if h[0]<uc+b/2-.01 and h[1]>uc-b/2+.01]; z=a0+g.normal(0,.002)
        for p,q in sorted(cut)+[(hi_z,hi_z)]:
            if p-z>.05:
                t0,t1=top(u+gap/2),top(u+b-gap/2)
                if q==hi_z==p and abs(t0-t1)>.01: prism(K,f,[(u+gap/2,z),(u+b-gap/2,z),(u+b-gap/2,t1),(u+gap/2,t0)],'o',(0,o+th/2+g.normal(0,.0015),0),th,m)
                else: bx(K,f,(uc,o+th/2+g.normal(0,.0015),(z+p)/2),(b-gap,th,p-z),.003,m)
            z=max(z,q)
        J.append(u); u+=b
    if strip_:
        for u in J[1:]:
            z=z0 if low is None else low(u); t=top(u)-.012; cut=[(h[2],h[3]) for h in holes if h[0]<u+.02 and h[1]>u-.02]
            for p,q in sorted(cut)+[(t,t)]:
                if p-z>.05: bx(K,f,(u,o+th+.009,(z+p)/2),(.046,.019,p-z),.003,m)
                z=max(z,q)
def shutter(K,f,u,z,w,h,side,m='shutter',half=.42,open_=4.):
    """a shutter folded back beside its window: frame, slats above, a panel below, hinges and holder"""
    g=house.g; an=math.radians(open_+g.uniform(-1.5,3))*(-side); H_=f.p(u,.020,z); f3=Fr(H_,f.un); f3.R=f.R@rot('z',an); f3.ux=f3.R[:,0]; f3.un=f3.R[:,1]; s=side; zl=h*half
    for e in(.032,w-.032): bx(K,f3,(s*e,.016,h/2),(.064,.032,h),.004,m)
    for q in(.040,zl,h-.036): bx(K,f3,(s*w/2,.016,q),(w-.120,.030,.074),.004,m)
    n=int((h-zl-.12)/.031)
    for i in range(n): bx(K,f3,(s*w/2,.016,zl+.055+i*.031),(w-.124,.036,.0065),.0015,m,tilt=rot('u',.62))
    fielded(K,f3,[(min(s*.064,s*(w-.064)),.077),(max(s*.064,s*(w-.064)),.077),(max(s*.064,s*(w-.064)),zl-.037),(min(s*.064,s*(w-.064)),zl-.037)],.010,.022,.035,m)
    for q in(.16,h-.16): bx(K,f3,(s*.10,.0345,q),(.22,.005,.030),.001,'iron'); K.cyl(f3.p(-s*.004,.026,q-.04),f3.p(-s*.004,.026,q+.04),.0085,10,m='iron'); [screw(K,f3.p(s*x,.037,q),f3.un,.0045,'iron') for x in(.05,.12,.19)]
    K.tube(f.pts([(u+s*w*.86,.004,z-.05),(u+s*w*.86,.055,z-.055),(u+s*w*.86,.062,z+.012)]),.0055,8,m='iron')
def opening(K,sd,q,w=WW,z=WZ,h=WH,rise=.06,real=False,T=RT,curt=None,shut='shutter',sill='sand',rows=3,wall='plaster'):
    """a window in a plastered wall: reveals, painted band, sill, shutters; behind it a dark room, if it is not that of the living room"""
    f=SIDE[sd]() if isinstance(sd,str) else sd; u=UU(sd,q) if isinstance(sd,str) else q; f=f.at(u,0.); L=arch(w,z,h,rise); cheek(K,f,L,0.,-.17,wall); window2(K,f,w,z,h,rise,o=-.14,rows=rows)
    bx(K,f,(0,.015,z-.035),(w+.16,.33,.070),.010,sill); L2=arch(w,z,h,rise,e=.10); L2[:2,1]=z
    if shut: [shutter(K,f,s*(w/2+.055),z+.01,w/2+.02,h+rise*.4,s,shut) for s in(-1,1)]
    if real: cheek(K,f,L,-.20,-T,'wallp',skip=(0,)); bx(K,f,(0,-(T+.20)/2-.02,z-.018),(w+.12,T-.20+.10,.036),.006,'wallp')
    else: f2=f.at(0,z,-.10); curtain(K,f2,w,h+.02,curt or house.g.choice(['drape','cafe','both'])); room(K,f2,w,h,d=1.05)
def outside(c):
    g=seed(611); K=HK(); L0=.24; F=S_(); B_f=N_F(); hd=(RDW,RF,RDH)
    H=dict(S=[],N=[],W=[],E=[])
    for sd in 'SNWE':
        for q in RWIN[sd]:
            w,h=(.78,WH) if (sd,q)==('S',3.45) else (WW,WH); H[sd].append(np.array(arch(w,WZ,h,.06))+[UU(sd,q),0]); opening(K,sd,q,w,WZ,h,real=q in STUBE[sd])
    dl=np.array(arch(RDW,RF-.10,RDH+.10,.06)); H['S'].append(dl+[-RDX,0]); ZT=RU-.02
    for sd,hw in(('S',RX),('N',RX),('W',RY),('E',RY)): sheet(K,SIDE[sd](),[(-hw,L0),(hw,L0),(hw,ZT),(-hw,ZT)],H[sd],'plaster',h=.6)
    f=F.at(-RDX,0.); cheek(K,f,dl,0.,-.16,'plaster',skip=(0,)); cheek(K,f,dl,-.16,-RT,'panel',skip=(0,))
    # painted dark band at the corners of the plaster: corner stones only as paint, as on small railway houses
    # ---- boards of the upper floor
    t=math.tan(RP); topg=lambda u:RZR-abs(u)*t-.035; tops=lambda u:RHE-.02; ub=[(-.82-.40,-.82+.40,3.62,4.72),(.82-.40,.82+.40,3.62,4.72)]; ho=[(a-.10,b+.10,c_-.03,d+.10) for a,b,c_,d in ub]
    for f_ in(F,B_f): boards(K,f_.at(0,0,.012),-RX-.04,RX+.04,ZT-.06,topg,ho if f_ is F else [(-.50,.50,3.59,4.72)]); [window(K,f_.at((a+b)/2,c_,.03),b-a,d-c_,2,3,.10,None,False) for a,b,c_,d in(ub if f_ is F else [(-.40,.40,3.62,4.62)])]
    for a,b,c_,d in ub: u=(a+b)/2; [shutter(K,F.at(0,0,.058),u+s*(.40+.11),3.62,.40,1.10,s) for s in((-1,) if u<0 else (1,))]
    for f_ in(W_F(),E_F()): boards(K,f_.at(0,0,.012),-RY-.03,RY+.03,ZT-.06,tops)
    for f_,hw in((F,RX),(B_f,RX),(W_F(),RY),(E_F(),RY)):                                 # moulding below the boards that lets the rain drip
        prism(K,f_,[(-.01,ZT-.13),(.075,ZT-.13),(.085,ZT-.115),(.085,ZT-.075),(.030,ZT-.045),(-.01,ZT-.045)],'u',(0,0,0),2*hw+.17,'trim')
        [bx(K,f_,(s*(hw+.035),.030,(ZT+RHE)/2-.03),(.13,.05,RHE-ZT+.02),.006,'trim') for s in(-1,1)]
    prism(K,F,[(-.01,4.93),(.060,4.93),(.075,4.95),(.045,5.03),(-.01,5.05)],'u',(0,0,0),2*(RZR-5.0)/t-.16,'trim')
    k0=len(K.V); roof(K,2*RX,2*RY,RHE,RP,RVF,RVB,RVE,deco=False,purl=(0,.5,1.),z0=.1); chimney(K,-.60,.75,RHE+(RX-.60)*t+.16,1.15,.56)
    # ---- the door, open, its frame and the little roof above it
    f=F.at(-RDX,0.); w,z,h=RDW,RF,RDH
    for s in(-1,1): bx(K,f,(s*(w/2-.030),-.215,z+h/2),(.060,.090,h),.006,'door'); bx(K,f,(s*(w/2-.012),-.262,z+h/2),(.024,.05,h),.003,'door')
    bx(K,f,(0,-.215,z+h-.03),(w,.090,.060),.006,'door'); plate(K,f,arch(w,z+h-.06,.06,.06)[2:],-.18,-.25,'door'); a=math.radians(97); O=np.array([RDX+w/2-.055,-RY+.235,z+.012]); ux=np.array([-math.cos(a),math.sin(a),0.]); un=np.cross([0,0,1.],ux); fl=Fr(O,un); leaf(K,fl,w-.11,h-.075,.046,True,'door',.92)
    bx(K,f,(0,-.21,z+.006),(w-.12,.10,.012),.003,'shine')                                # brass threshold
    hz=2.94; ho=.98; sl=math.tan(math.radians(24)); hw=.95; f=F.at(-RDX,0.,.04)
    for s in(-1,1):
        prism(K,f,[(0,hz-.10-.78),(.075,hz-.10-.78),(.075,hz-.03),(0,hz-.0)],'u',(s*(hw-.16),0,0),.085,'trim'); prism(K,f,[(0,hz-.13),(ho-.12,hz-.13-(ho-.12)*sl),(ho-.10,hz-.05-(ho-.12)*sl),(0,hz-.03)],'u',(s*(hw-.16),0,0),.085,'trim')
        q=np.linspace(0,1,9); a_=np.array([(.06,hz-.76),(ho-.20,hz-.19-(ho-.2)*sl)]); m_=a_[0]+(a_[1]-a_[0])*q[:,None]; bow=np.sin(q*np.pi)*.10; m_=m_+np.stack([bow*.6,-bow*.6],1)*-1; d=np.gradient(m_,axis=0); d/=np.linalg.norm(d,axis=1,keepdims=True); n_=np.stack([-d[:,1],d[:,0]],1)*.036; prism(K,f,np.vstack([m_-n_,(m_+n_)[::-1]]),'u',(s*(hw-.16),0,0),.075,'trim')
    es=np.array([0,1.,sl]); es/=np.linalg.norm(es); eu=np.array([1.,0,0]); en=np.cross(eu,es); S=ho/es[1]; P0=np.array([RDX-hw,-RY-.04-ho,hz-ho*sl]); Rm=np.stack([eu,es,en],1); nb=7
    for i in range(nb): K.box(P0+eu*hw+es*(i+.5)*S/nb+en*.010,(2*hw,S/nb-.004,.022),Rm,.003,'board')
    K.box(P0+eu*hw-es*.012+en*.03,(2*hw+.02,.024,.11),Rm,.004,'trim'); [K.box(P0+eu*(hw+s*(hw+.012))+es*S/2+en*.03,(.024,S+.02,.12),Rm,.004,'trim') for s in(-1,1)]; tiles(K,P0+en*.030,eu,es,en,2*hw,S); prism(K,F.at(-RDX,0),[(.066,hz+.19),(.074,hz+.19),(.078,hz+.108),(.20,hz+.056),(.20,hz+.049),(.070,hz+.100)],'u',(0,0,0),2*hw+.07,'zinc')
    lantern(K,F.at(0,0,.0),-RDX-.80,2.30); 
    # number of the house, bell, boot scraper
    f=F.at(-RDX+.80,1.95); plate(K,f,[(-.085,-.06),(.085,-.06),(.085,.06),(-.085,.06)],0.,.006,'bluep'); words(K,f,'17',.070,0,-.036,.0066,'enamw'); [screw(K,f.p(s*.073,.006,0),f.un,.004) for s in(-1,1)]
    f=F.at(-RDX+.66,1.42); K.lathe(f.p(0,0,0),f.un,[(0,.032),(.006,.032),(.010,.026),(.012,.012),(.018,.012),(.021,.008),(.022,0)],24,'shine')
    p=np.array([RDX-.70,-RY-.42,.318]); [K.box(p+[s*.13,0,.05],(.012,.05,.10),None,.002,'iron') for s in(-1,1)]; K.box(p+[0,0,.095],(.27,.005,.040),None,.001,'iron')
    # bench below the windows, wood under the eaves
    f=F.at(1.62,0,.06); bl=1.75
    for s in(-1,1): bx(K,f,(s*(bl/2-.22),.25,.20),(.065,.36,.40),.008,'oldwood'); bx(K,f,(s*(bl/2-.22),.045,.62),(.060,.040,.46),.006,'oldwood')
    bx(K,f,(0,.24,.29),(bl-.40,.05,.09),.006,'oldwood'); [bx(K,f,(g.normal(0,.004),.115+i*.118,.422+g.normal(0,.0015)),(bl,.110,.036),.006,'oldwood') for i in range(3)]; [bx(K,f,(g.normal(0,.004),.078,.62+i*.145),(bl,.026,.112),.005,'oldwood') for i in range(2)]
    woodpile(K,E_F().at(0,.02,.05),-1.15,1.25,1.02,.36); fe=E_F().at(0,0,.05); bx(K,fe,(.05,.20,1.22),(2.6,.52,.025),.004,'oldwood',tilt=rot('u',-.12)); [bx(K,fe,(u,.20,1.17),(.05,.46,.05),.004,'oldwood',tilt=rot('u',-.12)) for u in(-1.1,1.2)]
    # tap with a bucket below it is a scan in the garden; pipe of the tap
    fw=W_F(); K.tube(bend(fw.pts([(-.35,.02,.30),(-.35,.05,.30),(-.35,.05,.86),(-.35,.14,.86),(-.35,.14,.80)]),.04,5),.011,12,m='brass'); K.cyl(fw.p(-.35,.10,.875),fw.p(-.35,.10,.905),.006,10,m='brass'); K.cyl(fw.p(-.385,.10,.905),fw.p(-.315,.10,.905),.006,10,m='brass')
    fin(c,'house',K); stones(c,'ruedi'); return c
def pale(K,p,h,ang,w=.074,th=.020,m='fence'):
    """a pale of the fence with a pointed head; p foot, ang direction of the fence"""
    g=house.g; f=Fr(p,(-math.sin(ang),math.cos(ang),0.)); f.R=f.R@rot('o',g.normal(0,.012))@rot('u',g.normal(0,.010)); h=h+g.normal(0,.008); prism(K,f,[(-w/2,0),(w/2,0),(w/2,h-.055),(0,h),(-w/2,h-.055)],'o',(0,th/2,0),th,m)
def fence(K,P,name='ruedi',h=.92,m='fence',pitch=.128,post=1.9):
    """a fence of pales that follows the ground"""
    g=house.g; P=np.asarray(P,float); d=np.diff(P,axis=0); l=np.linalg.norm(d,axis=1)
    for a,b,L in zip(P[:-1],P[1:],l):
        u=(b-a)/L; ang=math.atan2(u[1],u[0]); n=max(int(round(L/post)),1); q=np.linspace(0,L,n+1); Z=lambda t:float(ground(name,*(a+u*t))); nn=np.array([-u[1],u[0]])
        for t in q: p=a+u*t-nn*.055; z=Z(t); f=Fr((*p,z),(-nn[0],-nn[1],0)); f.R=f.R@rot('o',g.normal(0,.014)); prism(K,f,[(-.05,-.3),(.05,-.3),(.05,h+.02),(0,h+.075),(-.05,h+.02)],'o',(0,0,0),.095,m)
        for t0,t1 in zip(q[:-1],q[1:]):
            for zz in(.24,.70): p0,p1=[np.array([*(a+u*t-nn*(.024)),Z(t)+zz+g.normal(0,.006)]) for t in(t0+.0,t1)]; r=p1-p0; ln=np.linalg.norm(r); r/=ln; K.box((p0+p1)/2,(ln-.004,.040,.070),np.stack([r,[*nn,0],np.cross(r,[*nn,0])],1),.004,m)
        for t in np.arange(pitch/2,L,pitch):
            if g.random()>.012: p=a+u*t; pale(K,(p[0],p[1],Z(t)+.05),h-.05,ang,m=m)
def lettuce(K,x,y,z,r,g,dark=False):
    """a head of salad or a cabbage: bowl-shaped, crinkled leaves around a heart"""
    for ring,(n,s,t) in enumerate(((7,1.,.30),(6,.80,.75),(5,.58,1.15),(4,.38,1.42))):
        for i in range(n):
            a=i*2*np.pi/n+ring*.5+g.normal(0,.15); L_=r*s*g.uniform(.85,1.12); u=np.linspace(0,1,7); v=np.linspace(-1,1,7); U,V=np.meshgrid(u,v,indexing='ij'); wid=L_*.50*np.sin(np.clip(U*.88+.12,0,1)*np.pi*.80)**.7; el=t+.5*U*(1 if ring else .3)-(.55*U**2 if ring==0 else 0); rr=np.cumsum(np.cos(el)*L_/6,0); hh=np.cumsum(np.sin(el)*L_/6,0); cr=.055*L_*np.sin(V*9+a*7+U*6)*np.abs(V)**1.5; lat=V*wid; cup=.30*wid*V**2; X=np.stack([x+np.cos(a)*(rr-cup*np.sin(t))-np.sin(a)*lat,y+np.sin(a)*(rr-cup*np.sin(t))+np.cos(a)*lat,z+hh+cup*np.cos(t)+cr],-1); gr(K,X,'leaf',np.clip((.30 if dark else .62)+.10*ring+g.normal(0,.05),0,1))
def garden(c):
    g=seed(33); K=HK(); G=lambda x,y:float(ground('ruedi',x,y)); x0,x1=RST['x0']-.16,RST['x1']+.16; y=FENCE_Y
    fence(K,[(-FENCE_X,y),(x0,y)]); fence(K,[(x1,y),(FENCE_X,y)]); fence(K,[(-FENCE_X,3.4),(-FENCE_X,y)]); fence(K,[(FENCE_X,y),(FENCE_X,3.4)])
    # gate, left open towards the house
    a=math.radians(14); O=np.array([x1-.06,y+.06]); u=np.array([-math.cos(a)*-1,math.sin(a)]); W_=x1-x0-.16; z=G(*O)+.07
    for zz in(.20,.66): p=np.array([*(O+u*W_/2),z+zz]); K.box(p,(W_,.036,.075),np.stack([[*u,0],[-u[1],u[0],0],[0,0,1.]],1),.004,'fence')
    d=np.array([W_,0,.46]); q=np.linalg.norm(d); r=np.array([*(u*d[0]/q),d[2]/q]); nn=np.array([-u[1],u[0],0]); K.box(np.array([*(O+u*W_/2),z+.43]),(q-.05,.030,.066),np.stack([r,nn,np.cross(r,nn)],1),.004,'fence')
    for t in np.arange(.05,W_,.128): p=O+u*t+nn[:2]*.020; pale(K,(p[0],p[1],z),.86,math.atan2(u[1],u[0]))
    for zz in(.20,.66): p=np.array([*(O+u*.14-nn[:2]*.021),z+zz]); K.box(p,(.30,.006,.030),np.stack([[*u,0],nn,[0,0,1.]],1),.001,'iron')
    # letter box on the post beside the gate
    f=Fr((x1+.42,y-.075,G(x1+.42,y)),(0,-1,0)); bx(K,f,(0,-.0,.52),(.085,.085,1.14),.006,'fence'); w,h,dp=.36,.27,.15
    bx(K,f,(0,.045+dp/2,1.02),(w,dp,h),.012,'zinc'); prism(K,f,[(.02,1.155),(.045+dp+.035,1.135),(.045+dp+.035,1.142),(.02,1.195)],'u',(0,0,0),w+.05,'zinc'); bx(K,f,(0,.045+dp+.002,1.09),(.25,.006,.032),.002,'dark'); bx(K,f,(0,.045+dp+.010,1.105),(.265,.014,.040),.003,'zinc',tilt=rot('u',.35)); bx(K,f,(0,.045+dp+.003,.985),(w-.06,.006,.15),.003,'zinc'); K.lathe(f.p(.12,.045+dp+.006,.99),f.un,[(0,.010),(.004,.010),(.006,.006),(.0065,0)],14,'shine')
    card(c,'box_name',f.p(.085,.045+dp+.0075,.950),-f.ux*0+np.array([.13,0,0]),(0,0,.039),MAT['pic'],uv=cards()['box_ruedi']) if 0 else card(c,'box_name',f.p(.125,.045+dp+.0075,.950),(.13,0,0),(0,0,.039),MAT['pic'],uv=cards()['box_ruedi'])
    # bed of vegetables in a frame of boards, beans on poles
    bx0,bx1,by0,by1=-6.55,-5.15,-4.7,.6
    for a,b in(((bx0,by0),(bx1,by0)),((bx0,by1),(bx1,by1)),((bx0,by0),(bx0,by1)),((bx1,by0),(bx1,by1))): m=(np.array(a)+b)/2; s=np.abs(np.array(b)-a)+.035; K.box((*m,G(*m)+.07),(*np.maximum(s,.035),.24),None,.005,'oldwood')
    xs,ys=np.linspace(bx0,bx1,16),np.linspace(by0,by1,56); X,Y=np.meshgrid(xs,ys); Z=ground('ruedi',X,Y)+.13+.022*np.cos((X-bx0)/(bx1-bx0)*2*np.pi*3)*-1+g.normal(0,.007,X.shape); gr(K,np.stack([X,Y,Z],-1),'soil')
    for j,x in enumerate((bx0+.24,bx0+.70,bx0+1.16)):
        for yy in np.arange(by0+.25,by1-1.9,.33 if j!=1 else .40): lettuce(K,x+g.normal(0,.02),yy+g.normal(0,.02),G(x,yy)+.135,g.uniform(.12,.17)*(1.25 if j==1 else 1.),g,j==1)
    for yy in np.arange(by1-1.45,by1-.1,.42):
        for x,s in((bx0+.35,1),(bx1-.35,-1)):
            p0=np.array([x,yy,G(x,yy)+.05]); p1=np.array([(bx0+bx1)/2-s*.10,yy+g.normal(0,.03),G(x,yy)+2.02]); K.cyl(p0,p1,.013,9,r1=.009,m='oldwood'); t=np.linspace(0,.96,60); w=t*2*np.pi*4.5+g.uniform(0,6); v=p0+(p1-p0)*t[:,None]+np.stack([np.cos(w),np.sin(w),0*w],1)*.022; K.tube(v,.0035,5,m='stem')
            for i in range(66):
                k=g.integers(2,60); a=g.uniform(0,6.28); q=v[k]+np.array([math.cos(a),math.sin(a),0])*g.uniform(.03,.10); n_=np.array([math.cos(a),math.sin(a),.8]); n_/=np.linalg.norm(n_); e=np.cross(n_,[0,0,1.]); e/=np.linalg.norm(e); d_=np.cross(e,n_); r=g.uniform(.030,.055)*(1.15-.5*t[k]); A=np.linspace(0,2*np.pi,9)[:-1]; pr=np.stack([np.sin(A)*.72,-np.cos(A)*(1+.25*(np.cos(A)>0))],1); V=np.vstack([q+r*(pr[:,:1]*e+pr[:,1:]*d_)+n_*(.18*r*np.abs(pr[:,:1])),q]); i_=np.arange(8); K.add(V,np.stack([i_,(i_+1)%8,np.full(8,8),np.full(8,8)],1),'leaf',float(np.clip(g.normal(.45,.15),0,1)))
    p=(bx0+bx1)/2; K.cyl((p,by1-1.6,G(p,by1)+1.93),(p,by1-.0,G(p,by1)+1.94),.012,9,m='oldwood')
    # flowers along the wall: low bushes of the same plants, laid by the game's own things (see place)
    fin(c,'garden',K); return c
def signal(c):
    """the arm of the old signal of the lake station, which he saved from the scrap: wooden post, arm of enamelled sheet, two coloured glasses, ladder irons"""
    g=seed(8); K=HK(); H_=3.35; z=-.4
    prism(K,Fr((0,0,0),(0,-1,0)),[(-.075,z),(.075,z),(.062,H_),(-.062,H_)],'o',(0,0,0),.140,'fence'); K.lathe((0,0,H_),(0,0,1),[(-.02,.100),(.0,.108),(.02,.100),(.05,.050),(.09,.030),(.12,.034),(.16,.038),(.20,.026),(.215,0)],20,'iron'); f=Fr((0,-.070,0),(0,-1,0)); zc=2.92
    for q in(.55,.90,1.25,1.60,1.95): [K.tube(bend(np.array([[s*.055,0,q],[s*.235,0,q],[s*.235,0,q+.045]]),.02,4),.008,8,m='iron') for s in((-1,) if int(q*20)%2 else (1,))]
    K.lathe(f.p(0,0,zc),f.un,[(0,.060),(.012,.060),(.014,.030),(.050,.030),(.052,.042),(.066,.042),(.070,.020),(.071,0)],24,'iron'); f=f.at(0,zc,.040); an=math.radians(8); f.R=f.R@rot('o',an)
    P=[(-.03,-.075),(-.98,-.100),(-1.04,-.100),(-1.04,.100),(-.98,.100),(-.03,.075)]; plate(K,f,P[::-1],0.,.0045,'redp',.0015); plate(K,f,[(-.90,-.094),(-.78,-.090),(-.78,.090),(-.90,.094)],.0045,.0055,'enamw',.0005); [bx(K,f,(-.52,-.006,q),(1.0,.012,.018),.002,'iron') for q in(-.055,.055)]
    for q,m in((.125,'redg'),(-.115,'greeng')):                                           # the glasses in their iron ring, beyond the axle
        C=f.p(.135,0,q); a=np.linspace(0,2*np.pi,33)[:-1]; ring=np.array([f.p(.135+.088*math.cos(b),.002,q+.088*math.sin(b)) for b in a]); K.tube(ring,.0095,10,m='iron',close=True); fan(K,f,[(.135+.084*math.cos(b),q+.084*math.sin(b)) for b in a],.002,m,1,.5); fan(K,f,[(.135+.084*math.cos(b),q+.084*math.sin(b)) for b in a],-.001,m,-1,.5)
    plate(K,f,[(-.02,-.04),(.06,-.05),(.06,.06),(-.02,.04)],-.002,.006,'iron'); K.tube(f.pts([(.02,-.012,.02),(.10,-.012,.0),(.16,-.02,-.30)]),.006,8,m='iron'); K.cyl((.115,-.075,.6),(.13,-.085,2.62),.0055,8,m='iron'); bx(K,Fr((0,-.07,0),(0,-1,0)),(0,.02,.62),(.10,.05,.12),.006,'iron')
    # flowers have climbed up its foot
    for i in range(240):
        t=g.random()**1.4; a=g.uniform(0,6.28); q=np.array([math.cos(a)*(.10+.13*(1-t)*g.random()),math.sin(a)*(.10+.13*(1-t)*g.random()),t*1.55]); n_=np.array([math.cos(a),math.sin(a),.5]); n_/=np.linalg.norm(n_); e=np.cross(n_,[0,0,1.]); e/=np.linalg.norm(e); d_=np.cross(e,n_); r=g.uniform(.022,.042); A=np.linspace(0,2*np.pi,9)[:-1]; pr=np.stack([np.sin(A)*.8,-np.cos(A)*(1+.2*(np.cos(A)>0))],1); V=np.vstack([q+r*(pr[:,:1]*e+pr[:,1:]*d_)+n_*(.2*r*np.abs(pr[:,:1])),q]); i_=np.arange(8); K.add(V,np.stack([i_,(i_+1)%8,np.full(8,8),np.full(8,8)],1),'leaf' if g.random()<.90 else 'petal2',float(np.clip(g.normal(.4,.15),0,1)))
    [K.tube(spl(np.array([[.09*math.cos(a+t*5),.09*math.sin(a+t*5),t*1.5] for t in np.linspace(0,1,7)]),30),.0035,6,m='stem') for a in(0,2.1,4.2)]
    fin(c,'signal',K); return c
JOBS=dict(ruedi_house=outside,ruedi_garden=garden,ruedi_signal=signal)
