"""the guard hut of 1943 at the mountain lake: boards, shingles with stones on them, one room as tidy as in the army; the yard with raked gravel; the front of a small bunker, concrete that looks like rock, in a mound of grass"""
from st_huts_kit import *
XM,YM=(FX0+FX1)/2,(FY0+FY1)/2; HX,HY=(FX1-FX0)/2,(FY1-FY0)/2; TP=math.tan(FP); ZR=FE+HY*TP; CE=2.36
STOVE=(-5.28,-.62)
def house_(c):
    g=house.g; K=HK(); E=Fr((FX1,YM,0),E_); W=Fr((FX0,YM,0),W_); S=Fr((XM,FY0,0),S_); N=Fr((XM,FY1,0),N_); z0=.13; ud=-(FDY-YM); gab=lambda u:ZR-abs(u)*TP-.03; ev=lambda u:FE+.05; w2=FWW/2
    hd=(ud-FDW/2,ud+FDW/2,z0-.05,FF+FDH); us=-(FWS-XM); un=FWN-XM; q=lambda u:(u-w2,u+w2,FWZ,FWZ+FWH)
    for f,hw,top,hs in((E,HY,gab,[hd]),(W,HY,gab,[]),(S,HX+.026,ev,[q(us)]),(N,HX+.026,ev,[q(un)])): walls(K,f,-hw,hw,z0,top,hs,FT,'oldwood','larch',zi=FF-.02,topi=lambda u:CE+.03,e=FT if f in(S,N) else 0.)
    for f,hw in((E,HY),(W,HY)): [bx(K,f,(s*(hw+.004),.036,(z0+FE)/2),(.13,.030,FE-z0),.005,'oldwood') for s in(-1,1)]; bx(K,f,(0,.050,FE+.03),(2*HY+.02,.030,.15),.005,'oldwood')
    bx(K,E,(0,.034,.10),(2*HY+.10,.030,.09),.004,'oldwood')
    for f,u in((S,us),(N,un)):                                                          # windows that open to the inside, shutters painted green once, held by hooks
        window2(K,f.at(u,0.),FWW-.064,FWZ+.028,FWH-.060,.001,o=-.045,m='larch',rows=2); bx(K,f,(u,.060,FWZ-.010),(FWW+.20,.09,.026),.005,'oldwood')
        for s in(-1,1):
            f3=Fr(f.p(u+s*(FWW/2+.055),.062,FWZ-.01),f.un); f3.R=f.R@rot('z',math.radians(3.)*-s); f3.ux=f3.R[:,0]; f3.un=f3.R[:,1]; n=3; ww=(FWW/2+.03)/n
            [bx(K,f3,(s*(i+.5)*ww,.013,FWH/2+.02),(ww-.003,.024,FWH+.05),.003,'hsteel') for i in range(n)]; [bx(K,f3,(s*n*ww/2,.034,z),(n*ww-.04,.020,.075),.003,'hsteel') for z in(.16,FWH-.12)]; [bx(K,f3,(s*.12,.048,z),(.28,.005,.030),.001,'rust') for z in(.16,FWH-.12)]
    K.box((XM,YM,FF-.06),(FX1-FX0-2*FT+.02,FY1-FY0-2*FT+.02,.09),None,0,'dark')          # floor of scrubbed boards, ceiling, skirting
    y=FY0+FT-.01
    while y<FY1-FT: w=min(g.uniform(.15,.20),FY1-FT+.01-y); K.box((XM,y+w/2,FF-.011+g.normal(0,.0006)),(FX1-FX0-2*FT+.03,w-.004,.022),None,.002,'paleo'); y+=w
    y=FY0+FT-.02
    while y<FY1-FT: w=min(g.uniform(.13,.17),FY1-FT+.02-y); K.box((XM,y+w/2,CE+.012),(FX1-FX0-2*FT+.06,w-.003,.022),None,.002,'larch'); y+=w
    for x in(-4.75,-3.05): K.box((x,YM,CE-.065),(.11,FY1-FY0-2*FT+.05,.15),None,.008,'larch')
    [bx(K,back(f,FT),(0 if hw_<9 else 0,.010+.0,FF+.035),(2*hw_-2*FT,.018,.07),.003,'larch') for f,hw_ in((W,HY),(S,HX),(N,HX))]; bx(K,back(E,FT),((FDY-YM+FDW/2+HY-FT)/2,.010,FF+.035),(HY-FT-(FDY-YM)-FDW/2-.05,.018,.07),.003,'larch'); bx(K,back(E,FT),((FDY-YM-FDW/2-HY+FT)/2,.010,FF+.035),(HY-FT+(FDY-YM)-FDW/2-.05,.018,.07),.003,'larch')
    K.box((FX1-FT/2+.02,FDY,FF+.004),(FT+.10,FDW-.06,.034),None,.006,'paleo')              # threshold, worn
    zr=gable(K,-YM,FX0-.55,FX1+1.15,FE,HY,FP,.55,'shingle',ex=.15,ln=.46,M=ALONGX(),th=.013)
    for x,s in((FX1+1.02,1),):                                                          # the front of the roof is carried by two struts
        for y in(FY0+.06,FY1-.06): p,q_=np.array([FX1+.05,y,FE-.75]),np.array([FX1+.92,y,FE-.02]); L=np.linalg.norm(q_-p); d=(q_-p)/L; R=np.stack([np.cross([0,1.,0],d),[0,1.,0],d],1); K.box((p+q_)/2,(.085,.085,L+.05),R,.008,'trim'); K.box((FX1+.045,y,FE-.52),(.07,.10,.62),None,.008,'trim')
    for sg in(-1,1):                                                                     # stones on the roof, held by a pole: the wind up here
        for zz in(.62,1.75):
            f=Slope((XM+.3,YM+sg*(HY+.55),FE-.55*TP),(0,sg,0),FP); K.cyl(f.p(-2.75,.205,zz-.13),f.p(2.75,.200,zz-.12),.036,12,r1=.030,m='oldwood')
            for u in np.arange(-2.45,2.5,.62): p=f.p(u+g.normal(0,.10),.235,zz+.02+g.normal(0,.02)); boulder(K,p,(g.uniform(.12,.17),g.uniform(.10,.14),.15),g,n=20,squash=.75)
    x,y=STOVE; zt=FE+(HY-abs(y-YM))*TP+.17; K.cyl((x,y,zt-.35),(x,y,zt+.95),.062,28,m='sooty'); [K.lathe((x,y,zt+z),(0,0,1),[(0,.0625),(.004,.068),(.016,.068),(.020,.0625)],28,'sooty') for z in(.30,.62)]; K.lathe((x,y,zt+.93),(0,0,1),[(0,.062),(.05,.062),(.07,.115),(.075,.118),(.16,.02),(.165,0)],28,'sooty'); [K.box((x+.075*math.cos(a),y+.075*math.sin(a),zt+1.0),(.014,.004,.12),rot('z',a),.001,'rust') for a in(0,2.1,4.2)]
    f=Slope((x,y-.30,zt-.045-.30*TP),(0,-1,0),FP); K.box(f.p(0,.02,.36),(.46,.006,.62),f.R,.001,'tin'); K.lathe((x,y,zt-.08),(0,0,1),[(0,.13),(.10,.075),(.14,.066),(.15,.063)],28,'tin')
    plankdoor(K,(FX1+.085,FDY+FDW/2+.005,FF+.01),-79.,FDW-.03,FDH-.05,'hsteel',1); hk=np.array([FX1+.05,FDY+FDW/2+.80,1.55]); K.tube(bend(np.array([hk,hk+[.10,.0,.02],hk+[.13,.02,-.05]]),.02,4),.005,8,m='iron')
    # bench at the wall, number of the post, insulators and the wire to the bunker
    f=E.at(-(-.42-YM),0.); [bx(K,f,(0,.10+i*.13,.455),(1.50,.122,.042),.010,'paleo') for i in range(3)]; [bx(K,f,(s*.58,.22,.22),(.06,.34,.44),.010,'oldwood') for s in(-1,1)]; [bx(K,f,(0,.05,.70+i*.13),(1.50,.030,.10),.008,'paleo') for i in range(1)]; bx(K,f,(0,.22,.16),(1.12,.05,.09),.006,'oldwood')
    p0=E.p(-(FY1-.30-YM),.05,FE+.28); wire=[p0+[.06,0,.03]]
    for p in(p0,): K.tube(bend(np.array([p,p+[.07,0,0],p+[.07,0,.07]]),.02,4),.006,8,m='iron'); K.lathe(p+[.07,0,.05],(0,0,1),[(0,.014),(.01,.026),(.028,.026),(.034,.017),(.042,.017),(.050,.025),(.066,.021),(.074,.008),(.076,0)],24,'china')
    b=E.at(-(3.02-YM),0.); K2=K                                                          # field telephone in its box beside the door, the lid is a small roof
    z=1.12; [bx(K,b,(s*.17,.13,z+.20),(.018,.20,.42),.002,'hsteel') for s in(-1,1)]; bx(K,b,(0,.035,z+.20),(.34,.012,.42),.001,'hsteel'); bx(K,b,(0,.13,z),(.36,.20,.018),.002,'hsteel'); bx(K,b,(0,.145,z+.425),(.42,.27,.016),.002,'hsteel',tilt=rot('u',-.16))
    p=b.p(.0,.125,z+.009); K.box(p+[0,0,.075],(.125,.235,.15),None,.010,'leath'); K.box(p+[0,0,.158],(.130,.240,.018),None,.006,'leath'); [K.box(p+[.064,q_,.10],(.003,.022,.12),None,.001,'canvasg') for q_ in(-.075,.075)]; [K.box(p+[.067,q_,.11],(.004,.030,.022),None,.001,'shine') for q_ in(-.075,.075)]
    hs=p+np.array([.0,0,.183]); K.lathe(hs-[0,.085,0],(0,1,0),[(0,0),(.0,.013),(.17,.013),(.17,0)],18,'black'); [K.lathe(hs+[0,s*.085,-.012],(.15,s*.10,-1.),[(-.018,.0),(-.018,.018),(-.004,.026),(.010,.029),(.014,.027),(.012,.0)],24,'black') for s in(-1,1)]; K.tube(bend(np.array([p+[.0,-.119,.10],p+[.0,-.150,.10],p+[.02,-.150,.06],p+[.02,-.175,.06]]),.008,4),.0045,8,m='steel'); K.lathe(p+[.02,-.170,.06],(0,-1,0),[(0,.007),(.004,.010),(.030,.009),(.034,0)],14,'dark')
    t=np.linspace(0,1,22); a_=hs+[.02,.085,0]; K.tube(np.stack([a_[0]+.03*np.sin(t*np.pi),a_[1]+.06*np.sin(t*3.1)-.03*t,a_[2]-.02-.17*np.sin(t*np.pi*.62)],1),.0032,8,m='canvasg'); K.tube(bend(np.array([b.p(.10,.045,z+.40),b.p(.10,.045,z+.95),p0+[.03,-.02,-.05],p0+[.07,0,.04]]),.04,4),.0035,8,m='black')
    m_=p0+[.07,0,.075]; e_=np.array([BKX0+1.0,BKY+.02,BKH-.02]); t=np.linspace(0,1,60); P=m_+(e_-m_)*t[:,None]; P[:,2]-=.38*4*t*(1-t); 
    K.tube(P,.0028,6,m='black')
    fin(c,'house',K); stones(c,'fort'); bd=E.at(-(.40-YM),0.); K=HK(); w,h=.62,.62*.76; f=Fr((FX1+.055,.42,1.62),E_); bx(K,f,(0,-.004,0),(w+.03,.010,h+.03),.001,'slate'); [bx(K,f,(0,.004,s*(h/2+.018)),(w+.080,.022,.040),.003,'larch') for s in(-1,1)]; [bx(K,f,(s*(w/2+.018),.004,0),(.040,.022,h+.0),.003,'larch') for s in(-1,1)]; bx(K,f,(0,.030,-h/2-.045),(w*.6,.055,.012),.002,'larch'); bx(K,f,(.08,.036,-h/2-.026),(.10,.030,.026),.006,'flour'); [K.cyl(f.p(u,.028,-h/2-.034),f.p(u+.05,.034,-h/2-.034),.0055,10,m='chalkw') for u in(-.12,-.04)]
    fin(c,'board',K); picc(c,'chalk','board',f.p(w/2,.0035,-h/2),(0,w,0),(0,0,h),n=(3,3)); f=Fr((FX1+.069,FDY,FE+.03),E_); K=HK(); bx(K,f,(0,.002,0),(.45,.006,.125),.001,'enamw'); [pin(K,f,s*.20,.005,0) for s in(-1,1)]; fin(c,'plate',K); picc(c,'post','post',f.p(.21,.0058,-.055),(0,.42,0),(0,0,.110),n=(2,2))
def room_(c):
    """one man has lived here for fifty years, and there could be an inspection today"""
    g=house.g; z=FF; K=HK(); W=back(Fr((FX0,YM,0),W_),FT); S=back(Fr((XM,FY0,0),S_),FT); N=back(Fr((XM,FY1,0),N_),FT); E=back(Fr((FX1,YM,0),E_),FT); x0,x1,y0,y1=FX0+FT,FX1-FT,FY0+FT,FY1-FT
    # ---- bed: iron frame, straw mattress, the blanket pulled as tight as a drum with the white sheet folded over
    bx0,bx1,by0,by1=x0+.06,x0+.86,y1-2.02,y1-.06; xm=(bx0+bx1)/2; bw_=bx1-bx0
    for y,h in((by0,.72),(by1,.98)):
        K.tube(bend(np.array([(bx0,y,z),(bx0,y,z+h),(bx1,y,z+h),(bx1,y,z)]),.09,7),.0155,16,m='hsteel'); [K.cyl((x,y,z+.30),(x,y,z+h-.012),.007,10,m='hsteel') for x in np.linspace(bx0+.14,bx1-.14,4)]; K.cyl((bx0,y,z+.30),(bx1,y,z+.30),.012,12,m='hsteel'); [K.lathe((x,y,z),(0,0,1),[(0,.020),(.025,.022),(.03,.017)],14,'black') for x in(bx0,bx1)]
    for x in(bx0,bx1): K.box((x,(by0+by1)/2,z+.30),(.006,by1-by0,.045),None,.001,'hsteel')
    n,m=33,61; u=np.linspace(-1,1,n); v=np.linspace(0,1,m); U,V=np.meshgrid(u,v); hw=bw_/2+.012; prof=np.clip((1-np.abs(U))/.16,0,1); hz=z+.33+.150*np.sqrt(np.clip(1-(1-prof)**2,0,1))+.012*np.cos(U*1.5)+.0025*np.sin(V*23+U*3)*np.sin(U*7); drop=np.abs(U)>.985; X=np.stack([xm+U*hw,by0+.02+(by1-by0-.04)*V,hz],-1); X[np.abs(U)>.999,2]=z+.19; gr(K,X,'blanket',.5)
    for s in(-1,1): X=np.array([[(xm+s*(hw+.002*math.sin(q*31)),by0+.02+(by1-by0-.04)*q,zz) for zz in np.linspace(z+.335,z+.17,5)] for q in np.linspace(0,1,40)]); gr(K,X,'blanket',.5,s<0)
    X=np.array([[(xm+q*hw*.985,by0+.020-.004*(1-abs(q)),zz) for q in np.linspace(-1,1,12)] for zz in np.linspace(z+.18,z+.45,6)]); gr(K,X,'blanket',.45,False); X=X.copy(); X[...,1]=by1-.018; gr(K,X,'sheetw',.5,True)
    t=(V>.0); L0,L1=.735,.800; yy=lambda q:by0+.02+(by1-by0-.04)*q; v2=np.linspace(L0,L1,9); U2,V2=np.meshgrid(u,v2); h2=z+.33+.150*np.sqrt(np.clip(1-(1-np.clip((1-np.abs(U2))/.16,0,1))**2,0,1))+.012*np.cos(U2*1.5)+.0075*np.sin((V2-L0)/(L1-L0)*np.pi)**.4; X=np.stack([xm+U2*(hw+.004),yy(V2),h2],-1); X[np.abs(U2)>.999,2]=z+.18; gr(K,X,'sheetw',.5); cushion(K,(xm,by1-.24,z+.462),(.66,.38),.10,'sheetw',sag=.02)
    X=np.array([[(xm+s*.20*(1-.10*abs(t_)),by0+.27+.21*t_,z+.500+.034*(1-t_*t_)**.5+.010*(1-s*s)) for s in np.linspace(-1,1,14)] for t_ in np.linspace(-1,1,14)]); cushion(K,(xm,by0+.30,z+.525),(.52,.34),.055,'blanket',sag=0.); cushion(K,(xm,by0+.30,z+.567),(.50,.325),.045,'blanket',sag=0.)                # second blanket, folded
    # ---- under the bed: a chest with its number, boots side by side
    K.box((xm+.05,by0+.62,z+.145),(.52,.76,.25),None,.006,'hsteel'); [K.box((bx1-.075,by0+.62+q,z+.17),(.012,.05,.055),None,.002,'iron') for q in(-.22,.22)]
    # ---- shelf above the bed with razor, mugs, tin; hooks with coat, helmet, bag
    f=W.at(1.35,0.); bx(K,f,(0,.115,1.62),(1.25,.23,.024),.003,'larch'); [prism(K,f,[(0,1.42),(.02,1.42),(.20,1.60),(.20,1.612),(0,1.612)],'u',(s*.48,0,0),.026,'larch') for s in(-1,1)]; q=lambda u,o,h=1.632:f.p(u,o,h); mugh(K,q(-.45,.12),.8); mugh(K,q(-.33,.12),.8); K.lathe(q(-.16,.12),(0,0,1),[(0,0),(0,.062),(.004,.064),(.13,.064),(.134,.066),(.150,.066),(.153,.055),(.158,.012),(.168,.012),(.172,0)],32,'tin')
    [K.box(q(.06+i*.036+g.normal(0,.001),.10,1.632+.105+.01*(i%3)),(.150,.031,.21+.02*(i%3)),np.eye(3),.003,('leath','redbrown','hsteel','loden','leath')[i]) for i in range(5)]; K.lathe(q(.44,.13),(0,0,1),[(0,0),(0,.036),(.09,.036),(.092,.034),(.088,.033),(.004,.032),(.004,0)],24,'glass'); K.cyl(q(.43,.12,1.637),q(.45,.14,1.80),.0045,8,m='white2')
    f=W.at(-.42,0.); bx(K,f,(0,.012,1.74),(.95,.024,.11),.004,'larch')
    for u in(-.36,-.12,.12,.36): K.tube(bend(f.pts([(u,.024,1.755),(u,.075,1.745),(u,.092,1.790)]),.02,4),.006,10,m='iron'); K.lathe(f.p(u,.092,1.788),(0,0,1),[(0,.006),(.004,.010),(.012,.009),(.015,0)],14,'iron')
    coat(K,f,-.12,1.74); d=np.linspace(0,np.pi/2,14); hc=f.p(.12,.135,1.735); prof=[(-.012,.142),(-.010,.146),(.0,.140)]+[(.165*math.sin(a),.128*math.cos(a)**.55+.0001) for a in d[1:]]; K.lathe(hc-f.un*.04,f.un*.55+np.array([0,0,.83]),prof,40,'hsteel')      # helmet
    b=f.p(.36,.075,1.40); K.box(b,(.10,.30,.24),None,.022,'canvasg'); K.box(b+[.055,0,.03],(.014,.31,.17),None,.006,'canvasg'); K.tube(bend(np.array([b+[0,-.13,.11],f.p(.36,.092,1.79),b+[0,.13,.11]]),.03,4),.008,8,m='canvasg'); [K.box(b+[.064,s*.08,-.06],(.006,.02,.05),None,.001,'leath') for s in(-1,1)]
    # ---- stove on a sheet of tin, wood beside it as in the picture book
    x,y=STOVE; K.box((x,y+.03,z+.0015),(.86,.98,.003),None,0,'tin'); K.cyl((x,y,z+.84),(x,y,CE+.03),.060,28,m='sooty'); K.lathe((x,y,CE-.012),(0,0,1),[(0,.061),(0,.13),(.008,.13),(.010,.061)],28,'tin'); [K.lathe((x,y,z+h),(0,0,1),[(0,.0605),(.004,.066),(.016,.066),(.020,.0605)],28,'sooty') for h in(1.15,1.60)]
    stack(K,Fr((x0+.02,y0+.62,z+.005),(1.,0,0)),-.72 if 0 else -1.0,-.62,.46,.30,g) if 0 else stack(K,Fr((-4.66,y0+.02,z+.003),(0,1.,0)),-.16,.22,.55,.30,g)
    # ---- table under the window, set for one; watch book, telephone wire, pencil on a string
    tx,ty=-3.35,y0+.36; K.box((tx,ty,z+.745),(1.10,.62,.030),None,.004,'paleo'); [K.box((tx+a*.48,ty+b_*.24,z+.365),(.055,.055,.73),None,.005,'larch') for a in(-1,1) for b_ in(-1,1)]; [K.box((tx,ty+b_*.24,z+.68),(.92,.022,.10),None,.003,'larch') for b_ in(-1,1)]; [K.box((tx+a*.48,ty,z+.68),(.022,.44,.10),None,.003,'larch') for a in(-1,1)]; top=z+.760
    K.box((tx+.12,ty+.12,top+.008),(.30,.215,.014),rot('z',.04),.002,'redbrown'); mugh(K,(tx+.42,ty+.10,top),1.2); K.lathe((tx+.43,ty-.12,top),(0,0,1),[(0,0),(0,.075),(.004,.082),(.020,.112),(.023,.113),(.021,.110),(.006,.078),(.005,0)],36,'enamw'); K.box((tx+.30,ty-.10,top+.002),(.010,.19,.003),rot('z',.05),.001,'chrome'); K.cyl((tx-.06,ty+.02,top+.004),(tx-.04,ty+.19,top+.004),.0036,8,m='yellowc')
    # ---- locker, broom, calendar of the orders at the wall
    lx,ly=x1-.24,y1-.33; K.box((lx,ly,z+.93),(.46,.60,1.80),None,.006,'hsteel'); fl=Fr((lx-.23,ly,z),W_); [bx(K,fl,(s*.145,.006,.94),(.282,.014,1.70),.004,'hsteel') for s in(-1,1)]; [bx(K,fl,(s*.145,.014,1.55+i*.03),(.16,.004,.008),0,'dark') for s in(-1,1) for i in range(4)]; bx(K,fl,(.018,.022,.98),(.014,.018,.11),.003,'iron'); K.box((lx-.02,ly+.02,z+1.845),(.34,.44,.03),None,.004,'larch'); K.box((lx,ly,z+1.95),(.30,.42,.18),None,.010,'leath')
    K.lathe((XM,YM-.45,CE-.075),(0,0,-1),[(0,.0),(0,.012),(.02,.012),(.022,.004),(.35,.004)],10,'iron')
    fin(c,'things',K); yaw=math.atan2(.30*math.sin(.04),1); picc(c,'log','log',(tx+.12-.095,ty+.12-.10+.0,top+.0158),(.150,.006,0),(-.008,.198,0),n=(5,5),wave=.0006); f=N.at(.62,0.); picc(c,'orders','order',f.p(-(0)+.12 if f.ux[0]<0 else -.12,.003,1.42),(.24 if f.ux[0]*1>0 else -.24,0,0),(0,0,.266),n=(4,4),wave=.002)
    scan(c,'barrel_stove',(x,y+.02,z+.003),turn=90.,only=r'^barrel_stove$'); scan(c,'vintage_oil_lamp',(XM,YM-.45,CE-.075-.35-.47),turn=20.); scan(c,'wooden_stool_01',(-3.45,-.32,z),turn=12.); scan(c,'wooden_broom',(x1-.10,-.55,z),turn=90.) if 0 else None; scan(c,'rubber_boots',(bx1-.12,by0+1.45,z),turn=-90.,only='^rubber_boots_[lr]_LOD0$'); scan(c,'vintage_binocular',(-3.72,y0+.22,top),turn=30.)
def yard_(c):
    """gravel raked every morning, an edge of white stones, the pole without its flag, wood stacked to the centimetre"""
    g=house.g; x0,x1,y0,y1=FX1+.06,6.35,-4.30,3.75; xs=np.unique(np.r_[np.arange(x0,x1,.30),x1]); ys=np.arange(y0,y1+.001,.0115); X,Y=np.meshgrid(xs,ys); from scipy.ndimage import gaussian_filter as gf
    lo=gf(g.normal(0,1,X.shape),(26,2)); lo/=lo.std(); amp=.0052*np.clip(.75+.30*lo,.15,1.3); foot=np.exp(-((X-.3)/1.5)**2-((Y-.35)/.75)**2)+np.exp(-((X-2.8)/3.)**2-((Y-1.75)/.55)**2); amp=amp*(1-.72*np.clip(foot,0,1)); ph=Y*2*np.pi/.052+.35*lo+1.2*np.sin(X*.55); ed=np.minimum(np.minimum(X-x0+.4,x1-X),np.minimum(Y-y0,y1-Y)); gz=ground('fort',X,Y); Z=gz+.022+amp*np.sin(ph)+.004*lo-.05*np.clip(1-ed/.12,0,1)
    turf(c,'gravel',np.stack([X,Y,Z],-1),mead=.0,quay=1.,path=0.)
    K=HK(); P=[(x0+.02,y1),(3.9,y1)]; R_=[(BKX0-.9,y0+.2),(x0+.1,y0+.2)]
    for a,b in(((x0+.02,y1),(6.3,y1)),((6.3,2.0),(6.3,y0+.35)),((x0+.02,y0+.1),(x0+.9,y0+.1))):
        a,b=np.array(a),np.array(b); L=np.linalg.norm(b-a); s=0
        while s<L: p=a+(b-a)*s/L+g.normal(0,.012,2); q=g.uniform(.075,.115); boulder(K,(*p,G('fort',*p)+.02),(q,q*g.uniform(.8,1.1),q*.85),g,'whitew',n=16); s+=q*2.05
    x,y=POLE; zg=G('fort',x,y); K.box((x,y,zg+.06),(.42,.42,.32),None,.018,'conc'); K.lathe((x,y,zg+.20),(0,0,1),[(0,.058),(.02,.058),(.02,.050),(3.5,.043),(7.2,.028),(7.22,.045),(7.25,.050),(7.29,.045),(7.32,.020),(7.33,0)],32,'white3' if 0 else 'hive4'); [K.box((x+s*.075,y,zg+.42),(.012,.09,.60),None,.002,'iron') for s in(-1,1)]; [K.cyl((x-.10,y,zg+z),(x+.10,y,zg+z),.010,12,m='iron') for z in(.28,.60)]
    K.box((x,y-.065,zg+1.25),(.020,.030,.05),None,.003,'iron'); K.box((x,y-.080,zg+1.25),(.018,.016,.16),None,.005,'iron'); t=np.linspace(0,1,40); [K.tube(np.stack([x+.012*s+.010*np.sin(t*5+s)*(1-t),y-.062-.03*np.sin(t*np.pi)*(.6+.4*s),zg+1.30+5.95*t],1),.0042,6,m='rope') for s in(-1,1)]; rope_coil(K,(x,y-.095,zg+1.13),.075,4,.0045,axis=1,g=g)
    f=Fr((.55,y1+.62,0),S_); zb=G('fort',.55,y1+.5)+.09; [K.box((u,y1+.45,zb-.05),(.09,.62,.10),None,.008,'oldwood') for u in(-1.05,.0,1.05,2.1)]; h=stack(K,Fr((.55,y1+.62,zb),S_),-1.62,1.62,1.15,.36,g); [K.cyl((.55+u,y1+o,zb-.3),(.55+u,y1+o+.0,zb+1.45),.038,14,r1=.034,m='oldwood') for u in(-1.69,1.69) for o in(.30,.60)]
    for i in range(16): u=-1.85+i*.247; K.box((.55+u+.0,y1+.45,zb+1.40),(.232,.80,.020),rot('u',.0) if 0 else rot('u',.10),.003,'oldwood')
    K.cyl((-1.2,-3.30,G('fort',-1.2,-3.3)-.02),(-1.2,-3.30,.50),.235,40,r1=.215,m='bark',cap=False); K.lathe((-1.2,-3.30,.498),(0,0,1),[(0,.216),(.004,.208),(.004,0)],40,'larch',.5); [K.box((-1.2+g.uniform(-.7,.7),-3.3+g.uniform(-.55,.55),.035),(.035,.007,.05),rot('z',g.uniform(0,3)),.001,'fresh') for _ in range(18)]
    K.cyl((FX1-.55,FY0-.16,.045),(FX1-.48,FY0-.055,1.62),.0145,14,r1=.013,m='larch'); K.box((FX1-.55,FY0-.17,.05),(.62,.045,.035),None,.005,'larch'); [K.cyl((FX1-.55+u,FY0-.17,.045),(FX1-.55+u,FY0-.19,-.0),.006,8,m='larch') for u in np.linspace(-.28,.28,13)]
    stack(K,Fr((XM,FY0-.05,G('fort',XM,FY0-.2)+.06),S_),.25-.0,1.92,.88,.33,g); stack(K,Fr((XM,FY0-.05,G('fort',XM,FY0-.2)+.06),S_),-1.15,.23,.72,.33,g); [K.box((XM-u,FY0-.22,.03),(.08,.34,.08),None,.006,'oldwood') for u in(-1.0,-.3,.4,1.1,1.8)]
    fin(c,'things',K); scan(c,'wooden_axe',(-1.2,-3.27,.42),axis=[[1,0,0],[0,.94,-.34],[0,.34,.94]]); scan(c,'watering_can_metal_01',(-1.55,2.55,.03),turn=15); scan(c,'wooden_bucket_01',(-1.52,3.25,.03),turn=40)
def bunker_(c):
    g=house.g; from scipy.ndimage import gaussian_filter1d as g1,gaussian_filter as gf; K=HK(); a,b=BKX0,BKX1; y=BKY
    P=np.array([(a-.33,y+.02),(a-.74,y+1.34),(a-.42,y+1.46),(a,y),(b,y),(b+.42,y+1.46),(b+.74,y+1.34),(b+.33,y+.02)]); d=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; doors=(1.15,2.10,-.05,1.93); sl=[(2.92,3.72,1.26,1.50),(4.25,5.05,1.26,1.50)]; ho=[doors]+sl; U0=d[3]-a                    # u=x+U0 on the front
    us=np.unique(np.round(np.r_[np.arange(0,d[-1],.026),[h[k]+U0 for h in ho for k in(0,1)],d[-1]],4)); us=us[np.r_[True,np.diff(us)>.006]]; zl=np.unique(np.round(np.r_[np.arange(-.30,2.0,.026),[h[k] for h in ho for k in(2,3)]],4)); zl=zl[np.r_[True,np.diff(zl)>.006]]; zu=np.linspace(2.0,1.,2)
    for h in ho: 
        for k in(0,1): us[np.argmin(abs(us-h[k]-U0))]=h[k]+U0
        for k in(2,3): zl[np.argmin(abs(zl-h[k]))]=h[k]
    x_=np.interp(us,d,P[:,0]); y_=np.interp(us,d,P[:,1]); sm=lambda q:g1(q,3.2); x_,y_=sm(x_),sm(y_); tx,ty=np.gradient(x_),np.gradient(y_); l=np.hypot(tx,ty); nx,ny=ty/l*1.,-tx/l; nx,ny=-nx,-ny                                                # outwards = to +y on the front
    top=np.interp(us,[0,d[1],d[2],d[3],d[3]+.5,d[4]-.5,d[4],d[5],d[6],d[-1]],[2.2,.42,.38,2.22,BKH+.05,BKH-.02,2.15,.36,.40,2.1]); r=g1(g.normal(0,1,len(us)),9); top+=.16*r/np.abs(r).max()*np.clip(top-.3,0,1); k=(zl+.3)/2.3; nz=22; Z=np.vstack([np.tile(zl[:,None],(1,len(us))),2.0+(np.linspace(0,1,nz+1)[1:,None])*(np.maximum(top,2.02)-2.0)]); Z=np.where(Z>top,np.nan,Z)
    lowtop=top<2.02
    for j in np.flatnonzero(lowtop): zc=Z[:,j]; ok=zc<=top[j]; n=np.flatnonzero(ok).max(); Z[n+1:,j]=np.nan; Z[n,j]=top[j]
    U=np.tile(us,(len(Z),1)); zz=np.nan_to_num(Z,nan=9.); q=np.stack([np.interp(us,us,x_)[None]*np.ones(U.shape),y_[None]*np.ones(U.shape),np.minimum(zz,2.6)],-1); F=lambda s,k:gf(np.random.default_rng(k).normal(0,1,U.shape),s,mode='nearest'); N1=lambda s,k:(lambda w:w/w.std())(F(s,k)); w=.060*np.abs(N1((13,17),1))+.030*np.abs(N1((6,8),2))+.010*N1((2.2,2.6),3)+.045*N1((26,34),4); w-=w.mean()
    near=np.ones(U.shape)
    for h in ho: dx=np.maximum(np.maximum(h[0]+U0-U,U-h[1]-U0),0); dz=np.maximum(np.maximum(h[2]-zz,zz-h[3]),0); near=np.minimum(near,np.clip((np.hypot(dx,dz)-.02)/.17,0,1))
    w=w*near+.012*near*N1((1.2,1.2),5)*.25; X=q+np.stack([nx[None]*w,ny[None]*w,0*w],-1); X[...,2]=Z; mid=lambda A:(A[:-1,:-1]+A[1:,1:])/2; cu,cz=mid(U)-U0,mid(np.where(np.isnan(Z),9,Z))
    rust=np.zeros(U.shape)
    for x0_,z0_,s,L in((1.15,1.75,.05,1.2),(1.17,.42,.04,.5),(2.06,1.05,.05,.8),*[(h[0]+t*(h[1]-h[0]),h[2],.030+.03*(t>.5),.75) for h in sl for t in(.04,.33,.61,.95)],(3.9,2.3,.09,.9),(.7,2.2,.12,1.4)): rust=np.maximum(rust,np.exp(-((U-U0-x0_)/s)**2)*np.where(zz<=z0_,np.exp(-(z0_-zz)/L),0)*.95)
    n_,m_=U.shape; i=np.arange((n_-1)*(m_-1)); rr,cc=divmod(i,m_-1); A0=rr*m_+cc; Fq=np.stack([A0,A0+m_,A0+m_+1,A0+1],1); ok=np.isfinite(Z).ravel()[Fq].all(1); cuv,czv=cu.ravel(),cz.ravel()
    for h in ho: ok&=~((cuv>h[0])&(cuv<h[1])&(czv>h[2])&(czv<h[3]))
    v=np.nan_to_num(X.reshape(-1,3)); fq=Fq[ok]; nn=np.cross(v[fq[:,1]]-v[fq[:,0]],v[fq[:,3]]-v[fq[:,0]]); fr=fq[np.abs(cuv[ok]-3.3)<1.]; s_=np.cross(v[fr[:,1]]-v[fr[:,0]],v[fr[:,3]]-v[fr[:,0]])[:,1].sum(); fq=fq if s_>0 else fq[:,::-1]; u_=np.unique(fq); re_=np.zeros(len(v),int); re_[u_]=np.arange(len(u_)); K.add(v[u_],re_[fq],'rockp',rust.ravel()[u_])
    # the edge on top and the backs of the wings, down into the grass
    T=[]; jt=[np.flatnonzero(np.isfinite(Z[:,j])).max() for j in range(m_)]; e0=np.array([X[jt[j],j] for j in range(m_)]); L=[e0]
    for o,dz in((.05,.035),(.14,.05),(.26,.03),(.42,-.10),(.50,-.35)): L.append(e0-np.stack([nx,ny,0*nx],1)*o*np.where((us>d[1]-.02)&(us<d[2]+.02),.25,1.)[:,None]+[0,0,dz]+np.stack([0*nx,0*nx,.03*g1(g.normal(0,1,m_),4)],1)); 
    gr(K,np.array(L),'rockp',.05,s_>0 and True)
    f=Fr((0,y,0),N_); 
    for h in sl:                                                                         # slits in steps, dark behind
        w0,w1,z0_,z1_=h; lp=R4(w0,w1,z0_,z1_); o=0.; fr_=lp
        for k_ in range(3): nx_=grow(fr_,.0 if k_==0 else .001); cheek(K,f,fr_,o+.02*(k_==0),o-.16,'rockp',.30); i2=np.array([(fr_[:,0].min()+.075,fr_[:,1].min()+.028),(fr_[:,0].max()-.075,fr_[:,1].min()+.028),(fr_[:,0].max()-.075,fr_[:,1].max()-.028),(fr_[:,0].min()+.075,fr_[:,1].max()-.028)]); sheet(K,f,fr_,[i2],'rockp',o=o-.16,h=.2,a=.28); fr_=i2; o-=.16
        cheek(K,f,fr_,o,o-.30,'dark',.3); fan(K,f,fr_,o-.30,'dark'); [K.cyl(f.p(u,o-.05,fr_[0,1]),f.p(u,o-.05,fr_[2,1]),.009,10,m='rust') for u in np.linspace(fr_[0,0]+.09,fr_[1,0]-.09,5)]
    lp=R4(*doors); cheek(K,f,lp,.03,-.42,'rockp',.22); D=f.at((doors[0]+doors[1])/2,0.,-.36); w_=doors[1]-doors[0]; [bx(K,D,(s*(w_/2-.03),.0,.95),(.06,.10,1.98),.004,'rust') for s in(-1,1)]; bx(K,D,(0,0,1.90),(w_,.10,.06),.004,'rust'); bx(K,D,(0,-.03,.96),(w_-.10,.05,1.86),.006,'hsteel')
    [bx(K,D,(0,.004,z),(w_-.14,.016,.09),.003,'hsteel') for z in(.13,.95,1.78)]; [bx(K,D,(s*(w_/2-.115),.004,.95),(.09,.014,1.70),.003,'hsteel') for s in(-1,1)]
    for z in np.arange(.10,1.86,.115): [K.lathe(D.p(s*(w_/2-.115),.010,z),D.un,[(0,.0125),(.004,.0115),(.008,.007),(.0095,0)],12,'hsteel') for s in(-1,1)]
    for u in np.arange(-w_/2+.21,w_/2-.2,.115): [K.lathe(D.p(u,.011,z),D.un,[(0,.0125),(.004,.0115),(.008,.007),(.0095,0)],12,'hsteel') for z in(.13,.95,1.78)]
    for z in(.40,1.52): bx(K,D,(w_/2-.16,.022,z),(.30,.020,.075),.004,'rust'); K.cyl(D.p(w_/2-.045,.040,z-.075),D.p(w_/2-.045,.040,z+.075),.022,20,m='rust')
    h_=D.p(-.20,.015,1.12); K.lathe(h_,D.un,[(0,.045),(.012,.045),(.014,.022),(.055,.020),(.060,0)],24,'iron'); K.tube(bend(np.array([h_+D.un*.045+D.ux*q_ for q_ in(-.15,0,.15)]),.01,3),.012,12,m='iron'); [K.lathe(h_+D.un*.045+D.ux*q_*.15,D.ux*q_,[(0,.012),(.004,.019),(.022,.019),(.028,0)],16,'iron') for q_ in(-1,1)]; bx(K,D,(.10,.012,1.36),(.17,.012,.10),.003,'hsteel'); [bx(K,D,(.10,.021,1.335+i*.024),(.13,.008,.008),.001,'dark') for i in range(3)]
    p=D.p(-w_/2+.26,.030,.93); K.box(p+[0,.012,-.03],(.055,.024,.060),None,.006,'shine'); K.tube(bend(np.array([p+[-.018,.012,0],p+[-.018,.012,.045],p+[.018,.012,.045],p+[.018,.012,0]]),.014,5),.0045,8,m='chrome')
    K.box((1.62,y+.10,.02),(1.12,1.25,.05),None,.012,'conc'); q0=np.array([1.35,y+.03,2.33]); K.tube(bend(np.array([q0,q0+[0,.10,0],q0+[0,.10,.07]]),.02,4),.006,8,m='iron'); K.lathe(q0+[0,.10,.05],(0,0,1),[(0,.014),(.01,.026),(.028,.026),(.034,.017),(.042,.017),(.050,.025),(.066,.021),(.074,0)],20,'china')
    gx=np.arange(-3.4,9.3,.14); gy=np.arange(-11.,-2.2,.14); gy=gy-gy[np.argmin(abs(gy-(y-.20)))]+(y-.20); X,Y=np.meshgrid(gx,gy); Z=mound(X,Y)+.02*gf(g.normal(0,1,X.shape),1.5)/.19; ins=(Y>y-.18)&(X>a-.52-.29*np.clip(Y-y,0,9))&(X<b+.52+.29*np.clip(Y-y,0,9))&(Y<y+1.50); 
    from scipy.spatial import cKDTree; from scipy.ndimage import distance_transform_edt as edt; T_=cKDTree(e0[:,:2]); lim=lambda px,py:(lambda q:e0[q[1],2]+.05+.42*np.maximum(q[0]-.45,0)+.10*np.clip(q[0],0,.45))(T_.query(np.stack([px,py],-1))); gd=ground('fort',X,Y); Z=np.minimum(Z,np.maximum(lim(X,Y),gd-.10))
    dd,(ii,jj)=edt(ins,return_indices=True); ring_=ins&(dd<1.5); X=np.where(ring_,X[ii,jj]+.25*(X-X[ii,jj]),X); Y=np.where(ring_,Y[ii,jj]+.25*(Y-Y[ii,jj]),Y); Z=np.where(ring_,Z[ii,jj]-np.where((X>.9)&(X<5.2),.30,.65),Z); Z=np.where(ins&~ring_,np.nan,Z)          # the sod hangs over the edge
    turf(c,'mound',np.stack([X,Y,Z],-1),mead=1.,rock=np.clip(gf(g.normal(0,1,X.shape),3)*5-.9,0,.5))
    for i in range(26):                                                                  # rocks that have come down, half in the grass
        x=g.uniform(-2.9,8.7); yy=g.uniform(-9.5,-3.0); 
        if BKX0-.8<x<BKX1+.8 and yy>y-.45: continue
        s=g.uniform(.12,.42)
        if T_.query((x,yy))[0]<s+.55: continue
        boulder(K,(x,yy,min(float(mound(x,yy)),max(float(lim(x,yy)),G('fort',x,yy)))-.12*s),(s,s*g.uniform(.7,1.),s*.8),g,n=30)
    for x,yy,s in((a-.95,y+1.75,.36),(a-.55,y+1.80,.20),(b+.95,y+1.70,.40),(b+.50,y+1.85,.19),(b+1.35,y+1.2,.24)): boulder(K,(x,yy,G('fort',x,yy)+.06),(s,s*.85,s*.8),g,n=36)
    fin(c,'front',K,40); D=f.at(1.625,0.,-.36); picc(c,'post','post',D.p(.17,.0125,1.56) if D.ux[0]<0 else D.p(-.17,.0125,1.56),(-.34 if D.ux[0]>0 else -.34,0,0),(0,0,.091),n=(2,2))
def tuft(k):
    W=[[('grass_medium_02','_e$'),('grass_medium_02','_c$'),('grass_medium_02','_a$')],[('grass_medium_02','_d$'),('grass_medium_02','_e$'),('dandelion_01','_d_LOD0')],[('weed_plant_02','_c_LOD0'),('grass_medium_02','_b$'),('grass_medium_02','_a$')]][k]
    def f(c):
        g=house.g
        for i in range(7): a,o=W[i%3]; q=g.uniform(0,.26); t=g.uniform(0,6.28); scan(c,a,(q*math.cos(t),q*math.sin(t),-.012),turn=g.uniform(0,360),only=o,size=g.uniform(.9,1.45)*(1.35 if a[:5]=='grass' else 1.1))
    return f
JOBS=dict(hut_fort_house=house_,hut_fort_room=room_,hut_fort_yard=yard_,hut_fort_bunker=bunker_,hut_tuft_0=tuft(0),hut_tuft_1=tuft(1),hut_tuft_2=tuft(2))
