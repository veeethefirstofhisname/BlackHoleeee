"""the small white chapel on the other shore and the cottage that has grown on to it: whitewash, shingles, a bell turret, a yellow umbrella beside the door, a bench above the lake"""
from st_huts_kit import *
from st_houses_ruedi import opening
def turret(K,x,y,zb,s=.44,h=1.15):
    """a square turret on the ridge, open under its roof, with the bell"""
    f4=[Fr((x+s*d[0],y+s*d[1],0),d) for d in(E_,W_,S_,N_)]
    for f in f4: boards(K,f,-s-.02,s+.02,zb-.75,lambda u:zb+.42,(),'shingle' if 0 else 'oldwood',(.09,.13),.020,0.,False,.003); bx(K,f,(0,.034,zb+.43),(2*s+.12,.055,.06),.006,'oldwood')
    for a in(-1,1):
        for b in(-1,1): K.box((x+a*(s-.055),y+b*(s-.055),zb+h/2+.05),(.11,.11,h+.1),None,.008,'trim')
    for f in f4: 
        P=np.array([(-s+.05,zb+h+.02),(-s+.05,zb+h-.32)]+[(q,zb+h-.32+.24*math.sqrt(max(1-(q/(s-.05))**2,0))) for q in np.linspace(-s+.06,s-.06,13)]+[(s-.05,zb+h-.32),(s-.05,zb+h+.02)]); plate(K,f,P[::-1],-.055,-.015,'trim',.003)
    zt=zb+h; K.box((x,y,zt+.05),(2*s+.16,2*s+.16,.10),None,.010,'trim'); p=math.radians(63); ov=.20; hf=s+ov
    for d in(E_,W_,S_,N_):
        f=Slope((x+d[0]*hf,y+d[1]*hf,zt+.06),d,p); S=hf/math.cos(p); K.add(f.pts([(-hf,.004,0),(hf,.004,0),(0,.004,S)]),[[1,0,2,2]],'dark'); shingles(K,f,-hf,hf,-.03,lambda u:max(S*(1-abs(u)/hf)+.01,0),(),'shingle',.10,.22,.007); K.box(f.p(0,-.012,.05),(2*hf-.02,.022,.10),f.R,.003,'trim')
        for sg in(-1,1): a_=f.p(sg*hf,.012,0); b_=f.p(0,.012,S)
        K.tube(np.array([f.p(hf,.015,-.02),f.p(0,.015,S)]),.022,10,m='zinc')
    zp=zt+.06+hf*math.tan(p); K.lathe((x,y,zp-.10),(0,0,1),[(0,.045),(.08,.030),(.10,.030),(.12,.055),(.17,.075),(.22,.055),(.24,.020),(.26,.012)],24,'copper'); K.box((x,y,zp+.40),(.020,.020,.62),None,.003,'iron'); K.box((x,y,zp+.52),(.020,.34,.020),None,.003,'iron'); [K.lathe((x,y+s_*.17,zp+.52),(0,s_,0),[(0,.010),(.006,.022),(.02,.022),(.026,0)],14,'iron') for s_ in(-1,1)]; K.lathe((x,y,zp+.71),(0,0,1),[(0,.010),(.006,.022),(.02,.022),(.026,0)],14,'iron')
    zc=zt-.18; K.box((x,y,zc),(.10,2*s-.12,.10),None,.008,'trim'); pr=[(0,.0),(0,.045),(.015,.075),(.05,.098),(.12,.110),(.20,.122),(.27,.150),(.315,.190),(.335,.200),(.338,.190),(.31,.176),(.25,.135),(.10,.095),(.03,.06),(.028,0)]; K.lathe((x,y,zc-.10),(0,0,-1),pr,48,'brass'); K.lathe((x,y,zc-.10),(0,0,-1),[(.292,.1725),(.296,.176),(.302,.1805),(.306,.184)],48,'brass'); [K.box((x+q,y,zc-.05),(.018,.05,.13),None,.003,'iron') for q in(-.035,.035)]; K.cyl((x,y,zc-.14),(x+.015,y,zc-.42),.012,12,m='iron'); K.lathe((x+.015,y,zc-.40),(0,0,-1),[(0,.0),(.01,.022),(.04,.030),(.07,.018),(.075,0)],18,'iron')
    return zt
def chapel_(c):
    g=house.g; K=HK(); xm,ym=(CX0+CX1)/2,(CY0+CY1)/2; hx,hy=(CX1-CX0)/2,(CY1-CY0)/2; t=math.tan(CP); zr=CE+hy*t; E=Fr((CX1,ym,0),E_); W=Fr((CX0,ym,0),W_); S=Fr((xm,CY0,0),S_); N=Fr((xm,CY1,0),N_); z0=.10; DW,DH=1.10,1.62
    door=np.array(arch(DW,z0-.10,DH+.0,DW/2-.001,16)); eye=np.stack([.30*np.cos(np.linspace(0,2*np.pi,41)[:-1]),3.18+.30*np.sin(np.linspace(0,2*np.pi,41)[:-1])],1); gable_=[(-hy,z0),(hy,z0),(hy,CE),(0,zr),(-hy,CE)]
    sheet(K,E,gable_,[door,eye],'white',h=.5); sheet(K,W,gable_,[],'white',h=.6); wz,wh,ww=1.35,1.05,.62; w_=np.array(arch(ww,wz,wh,ww/2-.001,14)); us=[-1.0,1.05]
    for f,u_ in((S,us),(N,[])): sheet(K,f,R4(-hx,hx,z0,CE+.05),[w_+[u,0] for u in u_],'white',h=.6)
    for u in us:
        f=S.at(u,0.); cheek(K,f,w_,0.,-.24,'white'); window2(K,f,ww,wz,wh,ww/2-.001,o=-.20,m='trim',rows=4,leaf=1,handle=False,fr=.040,st=.034); house.room(K,f.at(0,wz-.1,-.30),ww+.2,wh+.6,.8); mold(K,f,w_,[(-.11,-.002),(-.11,.014),(-.10,.020),(.0,.020),(.004,.014),(.004,-.002)],'sand'); bx(K,f,(0,.045,wz-.035),(ww+.30,.11,.07),.008,'sand')
    cheek(K,E,eye,0.,-.24,'white'); mold(K,E,eye,[(-.12,-.002),(-.12,.014),(-.11,.022),(.0,.022),(.005,.014),(.005,-.002)],'sand'); fan(K,E,grow(eye,-.0),-.20,'glass'); [bx(K,E,(0,-.19,3.18),(.60,.02,.026),.002,'trim',tilt=rot('o',a)) for a in(0,math.pi/2,math.pi/4,-math.pi/4)]; mold(K,E,eye,[(0,-.215),(.035,-.215),(.035,-.175),(0,-.175)],'trim'); house.room(K,E.at(0,2.8,-.30),.9,.8,.8)
    # the door: two leaves of old oak with iron bands, stone around it, a lantern, a rope of roses never mind the season
    cheek(K,E,door,0.,-.30,'white',skip=(0,)); d2=door.copy(); d2[:2,1]=z0-.02; mold(K,E,d2,[(-.17,-.002),(-.17,.020),(-.155,.032),(-.02,.032),(.006,.020),(.006,-.25),(-.0,-.25)],'sand',closed=False) if 0 else [bx(K,E,(s*(DW/2+.075),.012,z0+(z1+z2)/2),(.17-.03*(i%2),.050,z2-z1-.006),.010,'sand') for s in(-1,1) for i,(z1,z2) in enumerate(((0,.42),(.42,.80),(.80,1.20),(1.20,1.515)))]
    n=9; R0,R1=DW/2-.006,DW/2+.17; zc=z0-.10+DH+0.
    for i in range(n): a,b=np.pi*(i+.012)/n,np.pi*(i+1-.012)/n; q=np.linspace(a,b,6); P=np.vstack([np.stack([R0*np.cos(q),zc+R0*np.sin(q)],1),np.stack([(R1+.03*(i==4))*np.cos(q[::-1]),zc+(R1+.03*(i==4))*np.sin(q[::-1])],1)]); plate(K,E,P,-.02,.037+.008*(i==4),'sand',.008)
    for s in(-1,1):
        half=clip(door,0,0,s); L=grow(half,.004); plate(K,E,L,-.215,-.170,'log' if 0 else 'sunburnt',.004); 
        for k in range(4): u=s*(.02+(k+.5)*.13); P=clip(clip(grow(half,.018),0,u-.062,1),0,u+.062,-1); len(P)>2 and plate(K,E,P,-.172,-.156+g.normal(0,.001),'oak2' if 0 else 'log',.004)
        for z in(.50,1.45): bx(K,E,(s*.30,-.150,z),(.46,.008,.042),.002,'iron'); [K.lathe(E.p(s*(.10+k*.13),-.147,z),E.un,[(0,.011),(.005,.009),(.008,0)],10,'iron') for k in range(4)]
    p=E.p(.075,-.150,1.05); K.lathe(p,E.un,[(0,.030),(.004,.030),(.006,.020),(.008,0)],20,'iron'); a=np.linspace(0,2*np.pi,30); K.tube(np.stack([np.full(30,p[0]+.018),p[1]+.042*np.sin(a),p[2]-.040+.042*np.cos(a)],1)[:-1],.006,10,m='iron',close=True); bx(K,E,(-.06,-.150,1.00),(.045,.006,.14),.002,'iron'); bx(K,E,(0,-.24,.10),(DW,.20,.05),.006,'sand')
    gable(K,-ym,CX0-.28,CX1+.42,CE,hy,CP,.34,'shingle',ex=.115,ln=.32,M=ALONGX(),purl=(0.,),raf=.6)
    f=E; [prism(K,f,[(0,CE-.42),(.05,CE-.42),(.30,CE-.10),(.30,CE-.04),(0,CE-.04)],'u',(s*(hy-.08),0,0),.10,'trim') for s in(-1,1)]
    turret(K,CX1-.86,ym,zr+.35); 
    # rope of the bell comes out beside the door
    q=E.p(-.98,.05,2.62); K.lathe(q-[.06,0,0],(1,0,0),[(0,.022),(.03,.022),(.035,.015),(.036,0)],16,'iron'); K.tube(spl([q-[.05,0,0],q+[.01,0,-.01],q+[.02,0,-.20],q+[.025,.005,-1.25]],24),.0105,8,m='canvasg'); K.lathe(q+[.025,.005,-1.22],(0,0,-1),[(0,.0),(.0,.012),(.02,.020),(.05,.020),(.07,.010),(.09,.012),(.095,0)],14,'larch')
    fin(c,'chapel',K); stones(c,'chapel')
def cottage_(c):
    g=house.g; K=HK(); x0,x1,y0,y1=CH0,CH1,CY1,CH2; xm,ym=(x0+x1)/2,(y0+y1)/2; hx,hy=(x1-x0)/2,(y1-y0)/2; t=math.tan(CHP); zr=CHE+hx*t; E=Fr((x1,ym,0),E_); W=Fr((x0,ym,0),W_); N=Fr((xm,y1,0),N_); z0=.10; U=lambda y:-(y-ym); dw,dh=.92,1.96; ud=U(CHD)
    door=np.array(arch(dw,z0-.02,dh+.02,.06))+[ud,0]; we=[(U(2.18),.80),(U(3.62),.80)]; wh,wz=1.02,.98; H=[door]
    for u,w in we: H.append(np.array(arch(w,wz,wh,.05))+[u,0]); opening(K,E,u,w,wz,wh,rise=.05,T=.35,shut='hive2',sill='sand',rows=3,wall='white')
    sheet(K,E,R4(-hy,hy,z0,CHE+.04),H,'white',h=.5); wn=np.array(arch(.62,1.10,.80,.04))+[.30,0]; opening(K,N,.30,.62,1.10,.80,rise=.04,T=.35,shut=None,sill='sand',rows=2,wall='white'); sheet(K,N,R4(-hx,hx,z0,CHE-.10),[wn],'white',h=.5); sheet(K,W,R4(-hy,hy,z0,CHE+.04),[],'white',h=.7)
    boards(K,N.at(0,0,.010),-hx-.03,hx+.03,CHE-.16,lambda u:zr-abs(u)*t-.03,[(-.30,.30,CHE+.32,CHE+1.0)],'sunburnt'); window(K,N.at(0,CHE+.37,.03),.42,.52,1,2,.08,None,False); bx(K,N,(0,.032,CHE-.17),(2*hx+.12,.05,.10),.006,'trim')
    f=E.at(ud,0.); d0=np.array(arch(dw,z0-.02,dh+.02,.06)); cheek(K,f,d0,0.,-.22,'white',skip=(0,)); [bx(K,f,(s*(dw/2-.025),-.16,z0+dh/2),(.050,.09,dh),.005,'larch') for s in(-1,1)]; bx(K,f,(0,-.16,z0+dh+.02),(dw,.09,.06),.005,'larch'); bx(K,f,(0,-.10,z0-.005),(dw,.26,.05),.012,'sand')
    lf=Fr(np.array([x1-.150,CHD+dw/2-.052,z0+.024]),E_); K2=HK(); leaf(K2,lf,dw-.104,dh-.035,.044,True,'hive2',.95); K.V+=K2.V; K.Q+=[q+K.n for q in K2.Q]; K.QM+=K2.QM; K.A+=K2.A; K.T+=K2.T; K.n+=K2.n; house.room(K,f.at(0,z0,-.30),dw+.3,dh+.1,1.0)
    # small roof of three boards over the door, name, lantern, boot scraper
    prism(K,f,[(0,2.36),(0,2.33),(.62,2.20),(.62,2.23)],'u',(0,0,0),1.35,'trim') if 0 else None
    gable(K,xm,y0+.02,y1+.62,CHE,hx,CHP,.52,'shingle',ex=.13,ln=.36,purl=(0.,1.),raf=.62); lantern(K,f,-.74,1.98); bx(K,f,(.72,.010,1.50),(.215,.010,.074),.002,'larch')
    x,y=xm-.55,ym+.95; zc=CHE+(hx-.55)*t+.1; K.box((x,y,zc+.45),(.46,.46,1.5),None,.02,'white'); K.box((x,y,zc+1.22),(.56,.56,.07),None,.014,'step'); [K.box((x+a*.17,y+b*.17,zc+1.34),(.09,.09,.18),None,.005,'cap') for a in(-1,1) for b in(-1,1)]; K.box((x,y,zc+1.46),(.62,.62,.06),None,.014,'step'); K.box((x,y,zc-.02),(.50,.50,.34),None,.002,'zinc')
    fin(c,'house',K); p=f.p(.72,.0158,1.468); picc(c,'name','name',p-np.array([0,.095,0]),(0,.19,0),(0,0,.061),n=(2,2))
def garden_(c):
    g=house.g; K=HK(); Gz=lambda x,y:G('chapel',x,y)
    # flowers: boxes under the windows, a rose on wires between them, a bed along the wall, pots at the door
    for y in(2.18,3.62):
        x=CH1+.15; z=.86; K.box((x,y,z),(.20,.90,.16),None,.006,'sunburnt'); K.box((x,y,z+.072),(.165,.86,.02),None,0,'soil'); [K.box((CH1+.10,y+s*.32,z-.10),(.20,.018,.03),None,.002,'iron') for s in(-1,1)]
        for i in range(6): bush(K,x+.02,y-.36+i*.145,z+.07,.13,.20,g,'petal2' if i%3==1 else 'petal',150,16,.020); 
        for i in range(5): bush(K,x+.10,y-.33+i*.165,z-.02,.09,.11,g,'petal',70,9,.018)
    x=CH1; rose=[(x+.05,1.26,.05),(x+.06,1.30,.7),(x+.05,1.25,1.4),(x+.06,1.30,1.95),(x+.07,1.7,2.10),(x+.07,2.9,2.13),(x+.07,3.9,2.11),(x+.07,4.4,2.02)]; P=spl(rose,80); K.tube(P,np.linspace(.018,.006,80),10,m='stem'); two=[(x+.07,1.22,.05),(x+.07,1.21,.8),(x+.05,1.23,1.6),(x+.06,1.18,2.06),(x+.07,.62,2.155),(x+.07,-.2,2.14),(x+.07,-.75,2.08)]; P2=spl(two,70); K.tube(P2,np.linspace(.015,.005,70),10,m='stem')
    for p in np.vstack([P[22:],P2[28:]]):
        for _ in range(3): d=g.normal(0,1,3)*[.03,.07,.05]; r=g.uniform(.045,.075); z=min(p[2]+d[2]-r*.6,2.17-r*1.05-.84*(abs(d[0])+r)*.6); bush(K,p[0]+abs(d[0])+.01,p[1]+d[1],z,r,r,g,'petal2',24,int(g.random()<.5)*2,.020)
    for i in range(20): x=-1.5+i*.40; y=CWY+.62+g.normal(0,.05); (x>1.4 and x<4.2) or bush(K,x,y,Gz(x,y)-.02,g.uniform(.16,.24),g.uniform(.20,.42),g,('daisy','petal2','petal','daisy')[int(g.integers(0,4))],190,26,.022)
    for (x,y,r,h),m in zip(((CH1+.36,-.30,.13,.22),(CH1+.33,-.68,.10,.17),(CH1+.30,1.86,.11,.19)),('petal','petal2','daisy')): zb=.0; K.lathe((x,y,zb),(0,0,1),[(0,0),(0,r*.72),(h*.84,r*.96),(h*.85,r*1.08),(h,r*1.10),(h,r*.98),(h-.03,r*.95)],36,'tile'); K.lathe((x,y,zb+h-.03),(0,0,1),[(0,r*.96),(.004,0)],24,'soil'); bush(K,x,y,zb+h-.02,r*1.5,r*2.0,g,m,230,34,.021)
    # the bench, silver from the sun, where one looks over the lake
    f=Fr((2.75,-3.35,0),S_); z=G('chapel',2.75,-3.6); [bx(K,f,(0,.02+i*.125,z+.455+.012*(i==2)*-1),(1.82,.115,.040),.010,'oldwood') for i in range(4)]; [bx(K,f,(0,-.075-.05*i,z+.66+.155*i),(1.82,.030,.125),.008,'oldwood',tilt=rot('u',.20)) for i in range(2)]
    for s in(-1,1): bx(K,f,(s*.68,.40,z+.20),(.075,.075,.47),.008,'oldwood'); bx(K,f,(s*.68,-.055,z+.42),(.075,.060,.88),.008,'oldwood',tilt=rot('u',.12)); bx(K,f,(s*.68,.19,z+.40),(.060,.46,.075),.006,'oldwood')
    # wood under the eaves at the north side, a barrel for the rain, a fence end
    N=Fr(((CH0+CH1)/2,CH2,0),N_); stack(K,N.at(0,.06,.03),-1.75,-.45,1.35,.34,g); [K.box((x_,CH2+.2,.03),(.08,.40,.07),None,.004,'oldwood') for x_ in(-5.9,-5.2,-4.9)]
    fin(c,'things',K,40); scan(c,'wooden_barrels_01',(CH1+.10,CH2+.42,G('chapel',CH1+.1,CH2+.4)-.01),turn=30.,only='_01$|_a$|01_0?1') if 0 else None; scan(c,'watering_can_metal_01',(CH1+.42,2.70,0.),turn=110.); scan(c,'wicker_basket_01',(3.40,-3.60,z+.476),turn=25.); scan(c,'wooden_bucket_02',(CH1+.45,CH2-.10,-.01),turn=30.)
    # trodden path from the corner of the yard to both doors, with flat stones
    xs=np.arange(-2.1,7.0,.11); ys=np.arange(-4.7,5.9,.11); X,Y=np.meshgrid(xs,ys); way=lambda P:np.min([(lambda A,B_,t_:np.hypot(X-A[0]-t_*(B_[0]-A[0]),Y-A[1]-t_*(B_[1]-A[1])))(a,b,np.clip(((X-a[0])*(b[0]-a[0])+(Y-a[1])*(b[1]-a[1]))/((b[0]-a[0])**2+(b[1]-a[1])**2),0,1)) for a,b in zip(P[:-1],P[1:])],0); from scipy.ndimage import gaussian_filter as gf
    d=np.minimum(way([(7.6,5.7),(4.6,3.5),(1.2,1.0),(-1.9,.62)]),way([(1.4,1.1),(-.4,-1.8),(-1.6,-2.9)])); d=np.minimum(d,way([(1.,.6),(2.6,-2.6)])+.25); d=d+.12*gf(g.normal(0,1,X.shape),4)*4; on_=np.clip((1.05-d)/.42,0,1); Z=ground('chapel',X,Y)+np.where(d<1.35,.016-.030*np.clip((d-.8)/.4,0,1)+.004*gf(g.normal(0,1,X.shape),2)*4,np.nan); turf(c,'path',np.stack([X,Y,Z],-1),mead=1-on_,quay=on_*.85,path=on_*.3)
def umbrella_(c):
    """a yellow umbrella, rolled and buttoned, standing on its tip. Zero = the tip"""
    K=HK(); n=65; z=np.linspace(0,1,40); a=np.linspace(0,2*np.pi,n); prof=np.interp(z,[0,.03,.18,.55,.86,.95,1.],[.012,.017,.027,.036,.041,.033,.030]); X=[]
    for q,r in zip(z,prof): pl=8; ph=a*pl+q*2.2; w=r*(1+.20*np.cos(ph)+.10*np.cos(2*ph+.6)*q); aa=a+q*1.6; X.append(np.stack([w*np.cos(aa),w*np.sin(aa),np.full(n,.075+.60*q)+.010*np.cos(ph)*(q>.97)],1))
    gr(K,np.array(X),'yellowc',.5); gr(K,np.array([X[-1],X[-1]*[.45,.45,1]-[0,0,.03]]),'yellowc',.4); K.lathe((0,0,0),(0,0,1),[(0,0),(0,.0040),(.004,.0052),(.055,.0056),(.075,.0075),(.082,.0145),(.086,.0135)],20,'chrome'); K.cyl((0,0,.05),(0,0,.80),.0048,14,m='chrome')
    zb=.075+.60*.62; r=.0425; K.lathe((0,0,zb),(0,0,1),[(-.012,r),(-.0115,r+.0022),(.0115,r+.0022),(.012,r)],40,'yellowc',.35); K.lathe((r+.001,0,zb),(1,0,0),[(0,.0085),(.0035,.0075),(.004,0)],16,'shine')
    for k in range(8): t=2*np.pi*k/8+1.6; K.cyl((.030*math.cos(t),.030*math.sin(t),.672),(.0305*math.cos(t),.0305*math.sin(t),.690),.0021,8,m='chrome')
    P=[(0,0,.775),(0,0,.86)]+[(.040-.040*math.cos(q),0,.86+.040*math.sin(q)) for q in np.linspace(.15,np.pi,16)]+[(.080,0,.835)]; K.lathe((0,0,.770),(0,0,1),[(0,.0055),(.002,.0100),(.018,.0100),(.020,.009)],20,'shine'); K.tube(np.array(P),.0092,16,m='oak'); fin(c,'umbrella',K,50)
JOBS=dict(hut_chapel=chapel_,hut_chapel_cottage=cottage_,hut_chapel_garden=garden_,hut_umbrella=umbrella_)
