"""what lies on the ground of the station: the platform in four pieces, the loading dock with the goods shed, slabs around the house, railings"""
from st_station_kit import *; from st_station_house import roofx
def bumps(x,y): return .0032*np.sin(x*1.13+y*2.1)+.0026*np.sin(x*.47-y*1.3+2)+.0018*np.sin(x*2.9+y*.7+1)
def rail_pipe(K,P,post=1.75,h=1.02,m='grey',mid=(.55,),foot=True,closed=()):
    """a railing of round pipes over a polyline on the ground"""
    P=np.asarray(P,float); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; at_=lambda s:np.array([np.interp(s,d,P[:,i]) for i in range(3)]); up=np.array([0,0,1.])
    S=sorted({0.,d[-1],*d[1:-1],*[a+(b-a)*k/max(int(math.ceil((b-a)/post)),1) for a,b in zip(d[:-1],d[1:]) for k in range(max(int(math.ceil((b-a)/post)),1)+1)]}); Q=bend(P,.12,6) if len(P)>2 else P; K.tube(Q+up*h,.0215,20,m=m)
    for z in mid: K.tube(Q+up*z,.0170,16,m=m)
    for s in S:
        p=at_(s); K.cyl(p-up*.02,p+up*h,.0215,20,m=m); K.lathe(p,up,[(-.01,.075),(.010,.075),(.013,.070),(.016,.034),(.040,.030),(.044,.0215)],28,m) if foot else None
        for z in (*mid,h): K.lathe(p+up*(z-.030),up,[(0,.0215),(.002,.0275),(.058,.0275),(.060,.0215)] if z<h else [(0,.0215),(.002,.0275),(.050,.0275),(.056,.0262),(.060,.0215),(.0625,.0120),(.0632,0)],20,m)
        if foot: [K.lathe(p+[.054*math.cos(a),.054*math.sin(a),.010],up,[(0,.010),(.007,.010),(.009,.006),(.010,0)],6,'steel') for a in(.8,2.37,3.94,5.51)]
def tar(K,P,w=.034,m='joint'):
    """a seam filled with tar, poured by hand: never quite straight, never quite as wide"""
    P=np.asarray(P,float); d=P[1]-P[0]; L=np.linalg.norm(d); d/=L; n_=np.array([-d[1],d[0]]); n=max(int(L/.045),2); s=np.linspace(0,L,n+1); r=house.g; wob=np.cumsum(r.normal(0,.0016,n+1)); wob-=np.linspace(wob[0],wob[-1],n+1); wl,wr=(w/2*(1+.30*np.convolve(r.normal(0,1.3,n+5),np.ones(5)/5,'valid')) for _ in(0,1)); X=np.zeros((n+1,4,3))
    for k,(o,z) in enumerate(((wl,.0012),(wl*.55,.0052),(-wr*.55,.0052),(-wr,.0012))): p=P[0]+s[:,None]*d+(wob+o)[:,None]*n_; X[:,k]=np.c_[p,bumps(p[:,0],p[:,1])+z]
    gr(K,X,m,.5)
def asphalt_(K,xa,xb):
    nx=max(int((xb-xa)/.22),2); xs=np.linspace(xa,xb,nx+1); ts=np.linspace(0,1,13); bk=np.where(xs>XE+.06,2.62,np.where(xs<XW-RW+.4,3.33,back(xs))); y=(EDGE+.335)+(bk-EDGE-.335)[None]*ts[:,None]; X=np.broadcast_to(xs,y.shape); z=ramp(X)+bumps(X,y)*np.clip(ts*8,0,1)[:,None]*np.clip((1-ts)*8,0,1)[:,None]*(1.) - .0*y; gr(K,np.stack([X,y,z],-1),'asph',.5)
def platform(c,xa,xb,extra=None):
    seed(int(xa*7+500)); K=HK(); asphalt_(K,xa,xb); r=house.g; L=lambda x0,x1:np.arange(x0,x1,1.6)
    for x0 in np.arange(xa,xb-.01,1.6):                                               # tar in the joint behind the edge stones, ribs of the safety line
        x1=min(x0+1.6,xb); xm=(x0+x1)/2; z0,z1=float(ramp(x0)),float(ramp(x1)); p=math.atan2(z1-z0,x1-x0); R=np.array([[math.cos(p),0,-math.sin(p)],[0,1,0],[math.sin(p),0,math.cos(p)]]); l=math.hypot(x1-x0,z1-z0); K.box((xm,EDGE+.343,(z0+z1)/2-.004),(l,.024,.014),R,.003,'joint')
        if XW-RW+.3<xm<XE+RE-.3:
            for k in range(4):
                a,b=(r.uniform(0,.03),r.uniform(0,.03)) if r.random()<.25 else (0,0); K.box((xm+(a-b)/2,2.17+.062*k+r.normal(0,.0008),(z0+z1)/2+.0015+float(bumps(xm,2.2))*.6),(l-.004-a-b,.034,.0085),R,.0022,'line')
    for x in(-36.4,-24.6,-3.4,13.3,22.7,40.2):                                       # drains, covers, a patch where a cable was laid
        if xa<x<xb:
            y=3.05 if x<-21 else 3.62; K.box((x,y,-.001),(.40,.40,.016),None,.005,'conc'); K.box((x,y,.0035),(.32,.32,.012),None,.003,'iron'); K.box((x,y,.0102),(.272,.272,.002),None,0,'dark'); [K.box((x+u,y,.0105),(.012,.272,.008),None,.002,'iron') for u in np.linspace(-.125,.125,9)]; K.box((x,y,.0105),(.272,.014,.008),None,.002,'iron')
    for x,w,y0,y1 in((-30.2,.52,1.86,3.68),(6.1,.46,1.86,4.58),(18.9,1.7,2.55,4.1),(35.6,.52,1.86,4.4)):
        if xa<x<xb: X,Y=np.meshgrid(np.linspace(x-w/2,x+w/2,5),np.linspace(y0,y1,11)); gr(K,np.stack([X,Y,bumps(X,Y)+.0042],-1),'asph',.2); [tar(K,q) for q in(((x-w/2,y0),(x-w/2,y1)),((x+w/2,y0),(x+w/2,y1)),((x-w/2-.01,y0),(x+w/2+.01,y0)),((x-w/2-.01,y1),(x+w/2+.01,y1)))]
    for x,y in((-20.2,3.35),(9.9,4.2),(25.4,4.05),(-39.0,3.1)):
        if xa<x<xb: K.box((x,y,.002),(.68,.46,.014),None,.004,'iron'); K.box((x,y,.0055),(.60,.38,.014),None,.004,'conc'); [K.lathe((x+a,y,.0125),(0,0,1),[(0,.018),(.0015,.018),(.0015,.012),(-.006,.012),(-.006,0)],20,'iron') for a in(-.22,.22)]
    for x,y in MASTS:
        if xa<x<xb: K.box((x,y,.012),(.50,.50,.075),None,.016,'conc'); K.box((x,y,.052),(.21,.21,.012),None,.004,'joint')
    if extra: extra(K,c)
    fin(c,c.name+'_floor',K); sel=lambda p:(p[:,0]>=xa)&(p[:,0]<xb); [stones(c,n,sel) for n in('edge','face')]; return K
def west(c):
    def more(K,c):
        x=np.linspace(-44.2,-20.9,90); v=np.linspace(0,1,9); r=house.g; X,V=np.meshgrid(x,v); Y=back(X)+.40+V*1.75; Z=.655+V*.20+.030*np.sin(X*1.7+V*5)+.018*np.sin(X*4.1-V*9)+r.normal(0,.007,X.shape); gr(K,np.stack([X,Y,Z],-1),'soil',.5); x=np.linspace(-44.15,-20.95,90); gr(K,np.stack([np.stack([x,back(x)+d,np.full(90,.618)],-1) for d in(.03,.22,.46)]),'mortar',.5); n=680; px=r.uniform(-43.6,-21.,n); pv=r.uniform(0,1,n)**1.4                    # earth behind the wall, and broken stones that have rolled down
        t=(1+5**.5)/2; iv=np.array([(-1,t,0),(1,t,0),(-1,-t,0),(1,-t,0),(0,-1,t),(0,1,t),(0,-1,-t),(0,1,-t),(t,0,-1),(t,0,1),(-t,0,-1),(-t,0,1)],float); iv/=np.linalg.norm(iv[0]); it=[(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]; mid={}; P=list(iv); T_=[]
        def m_(a,b):
            k=(min(a,b),max(a,b))
            if k not in mid: q=P[a]+P[b]; P.append(q/np.linalg.norm(q)); mid[k]=len(P)-1
            return mid[k]
        for a,b,d in it: x_,y_,z_=m_(a,b),m_(b,d),m_(d,a); T_+=[(a,x_,z_),(b,y_,x_),(d,z_,y_),(x_,y_,z_)]
        fine=[]; mid={}; one=(np.array(P),np.array(T_))
        for a,b,d in T_: x_,y_,z_=m_(a,b),m_(b,d),m_(d,a); fine+=[(a,x_,z_),(b,y_,x_),(d,z_,y_),(x_,y_,z_)]
        two=(np.array(P),np.array(fine))
        for i in range(n):                                                             # every stone is broken along its own planes and lies on its flat side
            s=float(np.clip(r.lognormal(-3.25,.60),.014,.135)); P,T_=two if s>.055 else one; m=int(r.integers(9,15)); N=r.normal(0,1,(m,3)); N/=np.linalg.norm(N,axis=1,keepdims=True); D_=r.uniform(.60,1.02,m); rho=np.minimum((D_/np.maximum(P@N.T,1e-3)).min(1),1.2)*(1+r.normal(0,.012,len(P))); q=P*rho[:,None]*[1.,r.uniform(.62,.95),r.uniform(.42,.72)]; w=rot('z',r.uniform(0,6.3))@rot('u',r.normal(0,.16))@rot('o',r.normal(0,.16)); q=q@w.T*s; yb=float(back(px[i]))+.44+pv[i]*1.5; zb=.655+(yb-float(back(px[i]))-.40)/1.75*.20; K.add(q+[px[i],yb,zb+s*r.uniform(.05,.30)],T_,'rubb',r.random())
        rail_pipe(K,[(-42.94,2.68,float(ramp(-42.94))),(-42.94,3.28,float(ramp(-42.94)))],post=.6)
    platform(c,-46.,-21.,more); stones(c,'west')
def middle(c):
    def more(K,c):
        r=house.g
        for k,y in enumerate((4.665,4.775)):                                             # two rows of small granite stones between the asphalt of the platform and of the square
            x=-7.42+(k%2)*.05
            while x<10.: w=r.uniform(.094,.112); K.box((x+w/2,y+r.normal(0,.002),-.026+r.normal(0,.0016)),(w-.009,.100,.066),np.array(rot('u',r.normal(0,.012))),.011,'gran'); x+=w
        K.box((1.26,4.72,-.012),(17.46,.25,.016),None,.002,'joint')
    platform(c,-21.,10.,more)
def east(c):
    def more(K,c):
        r=house.g
        for k,y in enumerate((4.665,4.775)):
            x=10.+(k%2)*.05
            while x<30.72: w=r.uniform(.094,.112); K.box((x+w/2,y+r.normal(0,.002),-.026+r.normal(0,.0016)),(w-.009,.100,.066),np.array(rot('u',r.normal(0,.012))),.011,'gran'); x+=w
        K.box((20.36,4.72,-.012),(20.8,.25,.016),None,.002,'joint')
    platform(c,10.,31.,more)
def far_end(c):
    def more(K,c):
        rail_pipe(K,[(30.50,5.02,-.02),(31.25,4.37,.012),(XE-.02,4.37,.012),(XE-.02,2.72,.012)],post=1.78); x=np.array([XE+.12,XE+RE-.05]); rail_pipe(K,[(XE+.14,2.54,float(ramp(XE+.14))),(XE+RE-.06,2.54,float(ramp(XE+RE-.06)))],post=1.5)
        P=np.array([(XE+RE+.02,2.54,LOW),(XE+RE+.02+4*TREAD,2.54,LOW-NS*RISE+.0)]); K.tube(np.array([P[0]+[0,0,1.02],P[1]+[0,0,.98]]),.0215,20,m='grey'); K.cyl(P[1]+[-.06,0,-.05],P[1]+[-.06,0,.985],.0215,20,m='grey')
    platform(c,31.,54.,more); stones(c,'deck')
def dock(c):
    """goods shed on its dock"""
    seed(61); K=HK(); d=.42; [K.box((x,y,DZ-.085),(a,b_,.030),None,0,'mortar') for x,y,a,b_ in(((DX0+DX1)/2,DY0+.40,DX1-DX0-.10,.68),((DX0+DX1)/2,DY1-.40,DX1-DX0-.10,.68),(DX0+.40,(DY0+DY1)/2,.68,DY1-DY0-.10),(DX1-.40,(DY0+DY1)/2,.68,DY1-DY0-.10))]          # bed of mortar under the joints of the edge stones
    X,Y=np.meshgrid(np.linspace(DX0+d-.02,DX1-d+.02,40),np.linspace(DY0+d-.02,DY1-d+.02,20)); gr(K,np.stack([X,Y,DZ-.004+bumps(X,Y)*.8],-1),'conc',.5); K.box(((DX0+DX1)/2,DY0-.045,.425),(DX1-DX0-.30,.105,.150),None,.012,'beam'); [K.lathe((x,DY0-.098,.425),(0,-1,0),[(0,.022),(.006,.022),(.012,.015),(.014,0)],6,'steel') for x in np.arange(DX0+.45,DX1-.2,1.45)]
    r=house.g; zt=lambda y:SHE+((SY1-SY0)/2-abs(y-(SY0+SY1)/2))*math.tan(SP)-.02; ym=(SY0+SY1)/2; w_=.172; zb=DZ+.16
    def clad(f,u0,u1,top,holes=()):
        """upright boards with narrow strips over the joints; each board has aged by itself"""
        n=max(int(round((u1-u0)/w_)),1); w=(u1-u0)/n
        for i in range(n):
            a,b=u0+i*w,u0+(i+1)*w; m_=(a+b)/2; iv=[(zb-r.uniform(0,.012),None)]; hs=sorted([h for h in holes if h[0]<m_<h[1]],key=lambda h:h[2]); z=iv[0][0]; j=r.normal(0,.002)
            for h in hs+[None]:
                if h is None:
                    if min(top(a),top(b))>z+.03: plate(K,f,[(a+.0015,z),(b-.0015,z),(b-.0015,top(b)),(a+.0015,top(a))] if not(a<uc<b) else [(a+.0015,z),(b-.0015,z),(b-.0015,top(b)),(uc,top(uc)),(a+.0015,top(a))],.0+j,.022+j,'grey_w',.0028)
                elif h[2]-z>.03: plate(K,f,[(a+.0015,z),(b-.0015,z),(b-.0015,h[2]),(a+.0015,h[2])],.0+j,.022+j,'grey_w',.0028); z=h[3]
                else: z=h[3]
            if i:
                z=zb; hs=sorted([h for h in holes if h[0]-.02<a<h[1]+.02],key=lambda h:h[2])
                for h in hs+[None]:
                    e=h[2] if h else top(a)-.015
                    if e-z>.04: bx(K,f,(a,.031+j,(z+e)/2),(.048,.018,e-z),.004,'grey_w')
                    if h: z=h[3]
    for s,(O,un,a,b) in dict(S=((0,SY0,0),(0,-1,0),SX0,SX1),N=((0,SY1,0),(0,1,0),SX0,SX1),E=((SX1,0,0),(1,0,0),SY0,SY1),W=((SX0,0,0),(-1,0,0),SY0,SY1)).items():
        f=Fr(O,un); u0,u1=sorted((U(s,a),U(s,b))); uc=U(s,ym) if s in 'EW' else 1e9; top=(lambda u:zt(u*(-1 if s=='E' else 1))) if s in 'EW' else (lambda u:SHE-.02); H_=[]; door=None
        if s in 'SN': door=U(s,-15.2); H_=[(door-1.10,door+1.10,zb-.1,DZ+2.52)]+[(U(s,x)-.36,U(s,x)+.36,DZ+2.10,DZ+2.62) for x in(-18.4,-11.4)]
        clad(f,u0,u1,top,H_); bx(K,f,((u0+u1)/2,.018,DZ+.075),(u1-u0+.10,.13,.150),.010,'beam'); [bx(K,f,(u,.014,(DZ+.15+SHE)/2),(.17,.085,SHE-DZ-.17),.010,'beam') for u in(u0+.05,u1-.05)]
        if s in 'EW': bx(K,f,(uc,.045,SHE-.06),(SY1-SY0+.1,.09,.18),.012,'beam')
        if door is not None:
            q=(door-1.10,door+1.10); g_=f.at(door,DZ+.045,.052); W=2.36; H2=2.56; n=13
            for i in range(n): bx(K,g_,(-W/2+(i+.5)*W/n,.0,H2/2),(W/n-.002,.026,H2),.0035,'shedd')
            for z in(.16,H2/2,H2-.16): bx(K,g_,(0,.026,z),(W-.04,.028,.16),.005,'shedd')
            for z0,z1 in((.24,H2/2-.08),(H2/2+.08,H2-.24)): L_=math.hypot(W-.2,z1-z0); an=math.atan2(z1-z0,W-.2); bx(K,g_,(0,.025,(z0+z1)/2),(L_-.06,.026,.13),.005,'shedd',tilt=rot('o',-an))
            bx(K,f,(door+.62,.105,DZ+2.70),(3.72,.012,.075),.002,'iron'); [K.cyl(f.p(door+u,.022,DZ+2.70),f.p(door+u,.112,DZ+2.70),.011,12,m='iron') for u in(-1.1,-.2,.7,1.6,2.4)]
            for u in(-.82,.82): bx(K,f,(door+u,.118,DZ+2.56),(.07,.010,.36),.002,'iron'); K.lathe(f.p(door+u,.088,DZ+2.755),f.un,[(0,0),(0,.058),(.008,.062),(.012,.050),(.026,.050),(.030,.062),(.038,.058),(.038,0)],28,'iron')
            bx(K,f,(door-1.02,.095,DZ+1.15),(.035,.014,.30),.004,'iron'); K.tube(bend(np.array([f.p(door-1.02,.10,DZ+1.05),f.p(door-1.02,.145,DZ+1.05),f.p(door-1.02,.145,DZ+1.25),f.p(door-1.02,.10,DZ+1.25)]),.025,5),.008,12,m='iron'); bx(K,f,(door,.05,DZ+.02),(2.6,.05,.03),.004,'iron')
            for x in(-18.4,-11.4):
                u=U(s,x); L=np.array([(u-.36,DZ+2.10),(u+.36,DZ+2.10),(u+.36,DZ+2.62),(u-.36,DZ+2.62)]); mold(K,f,L,[(-.06,.02),(.045,-.04),(.045,-.002),(.02,.03),(-.055,.045)],'beam'); I=grow(L,.044); fan(K,f,I,-.020,'glass',tilt=.004); [bx(K,f,(u+x_,-.018,DZ+2.36),(.018,.024,.44),.003,'beam') for x_ in(-.105,.105)]; bx(K,f,(u,-.018,DZ+2.36),(.64,.024,.018),.003,'beam'); fan(K,f,grow(L,-.02),-.16,'dark'); 
            u=door-2.0*(1 if s=='S' else -1); u=U(s,-12.55 if s=='S' else -17.6); bx(K,f,(u,.050,DZ+2.06),(1.10,.016,.27),.003,'enamb'); words(K,f,'GOODS',.140,u,DZ+1.99,.0587,'enamw',space=1.15); [screw(K,f.p(u+a,.0585,DZ+2.06+b),f.un,.006) for a in(-.51,.51) for b in(-.10,.10)]
    scan(c,'wooden_barrels_01',(-19.20,4.62,DZ),turn=12.,only='barrel01'); scan(c,'wooden_barrels_01',(-18.40,4.72,DZ),turn=-50.,only='barrel02'); o=scan(c,'wooden_crate_02',(-11.95,4.62,DZ),turn=5.); scan(c,'wooden_crate_01',(-11.98,4.60,reach(o,DZ)-.002),turn=-9.); scan(c,'hand_truck',(-13.05,4.94,DZ),turn=0.)
    fin(c,'station_shed',K); stones(c,'dock'); roofx(c,'station_shed_roof',SX0,SX1,ym,(SY1-SY0)/2,SHE,SP,1.28,.95,snow=True,purl=(0,.5,1.),down=(SX1-.35,),z0=DZ,seed_=8)
def around(c):
    """granite slabs around the house, posts and pipes where the square ends"""
    seed(71); K=HK(); r=house.g
    def field(x0,x1,y0,y1,along='x'):
        l,w=.60,.38; a0,a1,b0,b1=(x0,x1,y0,y1) if along=='x' else (y0,y1,x0,x1); nr=max(int(round((b1-b0)/w)),1); w=(b1-b0)/nr
        for j in range(nr):
            a=a0; first=True
            while a<a1-.02:
                e=min(a+(l*(.5 if j%2 and first else 1.))*r.uniform(.94,1.06),a1); e=a1 if a1-e<.16 else e; first=False; cx,cy=(a+e)/2,b0+(j+.5)*w; s=(e-a-.007,w-.007,.075); q=(cx,cy) if along=='x' else (cy,cx); K.box((*q,-.0195+r.normal(0,.0012)),s if along=='x' else (s[1],s[0],s[2]),rot('u',r.normal(0,.0022)),.0075,'gran'); a=e
    field(X0-.85,BX0-.075,4.86,Y0-.075); field(BX1+.075,X1+.85,4.86,Y0-.075); field(BX0-.075,BX1+.075,4.835,4.84+0) if False else None; field(X0-.85,X1+.85,Y1+.075,Y1+1.22); field(X0-.85,X0-.075,Y0-.075,Y1+.075,'y'); field(X1+.075,X1+.85,Y0-.075,Y1+.075,'y'); K.box(((X0+X1)/2,(4.84+Y1+1.24)/2,-.012),(X1-X0+1.74,Y1+1.24-4.84,.016),None,.004,'joint')
    y=np.linspace(5.25,20.6,8)
    for z in(.42,.84): [K.cyl((30.35,a+.10,z),(30.35,b-.10,z),.0215,20,m='grey') for a,b in zip(y[:-1],y[1:])]
    fin(c,'station_slabs',K); stones(c,'posts')
JOBS=dict(west=(west,'station_platform_west'),middle=(middle,'station_platform_mid'),east=(east,'station_platform_east'),end=(far_end,'station_platform_end'),goods=(dock,'station_goods'),around=(around,'station_square'))
