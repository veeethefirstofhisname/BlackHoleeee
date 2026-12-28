"""the kitchen of the Demirs behind their open front door: range, sink, dresser with plates, a table with bench under the windows"""
from st_houses_kit import *
from st_houses_room import casing,cushion,coat,blossom
from st_houses_hotel import drape
from st_houses_small import loaf_round
R4=lambda a,b,c,d:np.array([(a,c),(b,c),(b,d),(a,d)],float)
XM=(DX0+DX1)/2; WI=(.86,1.12,1.12)                                                    # windows: width, height of the sill, height
FS=lambda:Fr((0,KY0,0),(0,1,0)); FN=lambda:Fr((0,KY1,0),(0,-1,0)); FW=lambda:Fr((KX0,0,0),(1,0,0)); FE=lambda:Fr((KX1,0,0),(-1,0,0))
WIN=[(FS,-4.45),(FN,4.30),(FN,1.90),(FW,1.55),(FW,-1.35)]
def shell(c):
    """floor, walls, ceiling with its beams"""
    g=seed(57); K=HK(); z0,z1=DF,KC; w,zw,h=WI; K.box(((KX0+KX1)/2,0,z0-.045),(KX1-KX0+.3,KY1-KY0+.3,.02),None,0,'dark'); y=KY0
    while y<KY1-.02:
        b=min(g.uniform(.150,.205),KY1-y); b=KY1-y if KY1-y-b<.06 else b; x=KX0
        for q in(KX0+g.uniform(1.0,3.2),KX1): K.box(((x+q)/2,y+b/2,z0-.015+g.normal(0,.0006)),(q-x-.0025,b-.003,.030),rot('u',g.normal(0,.002)),.0035,'floor'); [screw(K,(xx,y+s*b,z0+.0006),(0,0,1),.0035,'dark') for xx in(x+.03,q-.03) for s in(.25,.75)]; x=q
        y+=b
    K.box((-2.3,(DY0+KY0)/2+.01,z0-.015),(.96,.40,.030),None,.004,'oak'); dl=np.array(arch(.96,DF-.10,2.14,.05))+[-2.3,0]; a,b,zd=1.50,2.30,z0+2.0
    H={}; [H.setdefault(f,[]).append(np.array(arch(w,zw,h,.05))+[u,0]) for f,u in WIN]
    sheet(K,FS(),R4(KX0,KX1,z0-.13,z1+.04),H[FS]+[dl],'panel',h=.6); sheet(K,FN(),R4(-KX1,-KX0,z0-.03,z1+.04),H[FN],'panel',h=.6); sheet(K,FW(),R4(-KY1,-KY0,z0-.03,z1+.04),H[FW],'panel',h=.6); e=FE(); sheet(K,e,R4(KY0,KY1,z0-.03,z1+.04),[R4(a,b,z0,zd)],'panel',h=.6)
    for f,u in WIN: f=f(); casing(K,f,np.array(arch(w,zw,h,.05))+[u,0],w=.068,closed=True); bx(K,f,(u,.036,zw-.012),(w+.18,.118,.026),.007,'wallp')
    casing(K,FS(),np.vstack([dl[1:],dl[:1]]),w=.085); cheek(K,e,R4(a,b,z0,zd),0.,-.09,'wallp',skip=(0,)); casing(K,e,[(b,z0),(b,zd),(a,zd),(a,z0)],w=.088,o=.0); leaf(K,Fr(e.p(a+.006,-.018,z0+.008),e.un),b-a-.012,zd-z0-.014,.040,False,'wallp',.90); bx(K,e.at((a+b)/2,z0),(0,-.075,.99),(b-a,.004,1.98),0,'dark')
    for f,p,q in((FS(),KX0,-2.89),(FS(),-1.71,KX1),(FN(),-KX1,-KX0),(FW(),-KY1,-KY0),(e,KY0,a-.09),(e,b+.09,KY1)): bx(K,f,((p+q)/2,.009,z0+.050),(q-p,.018,.100),.004,'wallp')
    n=int((KX1-KX0)/.158); d=(KX1-KX0)/n; [K.box((KX0+(i+.5)*d,0,KC+.022+g.normal(0,.0008)),(d-.003,KY1-KY0+.1,.020),None,.004,'ceil') for i in range(n)]; K.box(((KX0+KX1)/2,0,KC+.045),(KX1-KX0+.2,KY1-KY0+.2,.01),None,0,'dark')
    for y in np.linspace(KY0+.45,KY1-.45,6): K.box(((KX0+KX1)/2,y,KC-.055),(KX1-KX0+.06,.15,.155),rot('u',g.normal(0,.004)),.012,'trim')
    fin(c,'shell',K); K=HK()
    for f,u in WIN: f=f(); s_=.47; K.cyl(f.p(u-s_-.03,.055,zw+h+.05),f.p(u+s_+.03,.055,zw+h+.05),.006,10,m='shine'); [K.lathe(f.p(u+t*(s_+.03),.055,zw+h+.05),f.ux*t,[(0,.006),(.004,.012),(.016,.013),(.022,.006),(.023,0)],14,m='shine') for t in(-1,1)]; [drape(K,f,u+t*.24-.23,u+t*.24+.23,zw+h-.33,zw+h+.055,.055,4,amp=.020) for t in(-1,1)]
    fin(c,'valances',K); return c
def unit(K,f,u0,u1,drawer=True):
    """one element of the kitchen: carcass, plinth, door of a frame with its field, drawer above"""
    w=u1-u0; bx(K,f,((u0+u1)/2,-.275,.49),(w,.55,.78),.002,'cream2'); bx(K,f,((u0+u1)/2,-.29,.05),(w,.50,.10),0,'dark'); zt=.690 if drawer else .845; G_=.0025
    q=R4(u0+G_,u1-G_,.115,zt); plate(K,f,q,.001,.019,'cream2',.003); I=grow(q,.070); mold(K,f,I,[(-.006,.0185),(-.003,.0235),(.004,.0235),(.010,.0185)],'cream2'); fielded(K,f,grow(I,.012),.0188,.0245,.022,'cream2')
    kn=lambda u,z,m='china':K.lathe(f.p(u,.018,z),f.un,[(0,.009),(.008,.007),(.013,.013),(.020,.0155),(.026,.012),(.0285,0)],22,m); kn(u1-.036,zt-.10)
    if drawer: q=R4(u0+G_,u1-G_,zt+.006,.866); plate(K,f,q,.001,.019,'cream2',.003); kn((u0+u1)/2,(zt+.872)/2)
def plate_(K,p,d,r=.125,m='china'): K.lathe(p,d,[(0,0),(0,r*.42),(.004,r*.46),(.007,r*.62),(.019,r*.985),(.021,r),(.0195,r*.985),(.010,r*.64),(.0065,r*.45),(.006,0)],44,m)
def mug(K,p,a,m='china'): K.lathe(p,(0,0,1),[(0,0),(0,.034),(.004,.037),(.078,.040),(.080,.0385),(.076,.036),(.008,.034),(.006,0)],30,m); t=np.linspace(-1.25,1.25,12); K.tube([(p[0]+(.036+.024*math.cos(q))*math.cos(a),p[1]+(.036+.024*math.cos(q))*math.sin(a),p[2]+.040+.026*math.sin(q)) for q in t],.0048,8,m=m)
def kitchen(c):
    """what stands along the walls"""
    g=seed(58); K=HK(); z=DF; f=Fr((0,KY1-.585,z),(0,-1,0)); xs,rx=-4.30,-3.10; wt=.923
    # ---- sink under the left window, range between the windows, cupboards on the right
    e0,e1=-KX0,3.545; w=(e0-e1); u=[e1,-xs-.31,-xs+.31,e0-.002]; [unit(K,f,a,b,i!=1) for i,(a,b) in enumerate(zip(u[:-1],u[1:]))]; unit(K,f,1.27,1.96); unit(K,f,1.963,2.655)
    top=lambda x0,x1,y0,y1:K.box(((x0+x1)/2,(y0+y1)/2,z+wt-.020),(x1-x0,y1-y0,.040),None,.006,'larch'); yf=KY1-.610; top(KX0+.001,xs-.312,yf,KY1); top(xs+.312,-3.525,yf,KY1); top(xs-.310,xs+.310,KY1-.105,KY1); top(-2.675,KX1-.001,yf,KY1); [K.box(((a+b)/2,KY1-.009,z+wt+.045),(b-a,.018,.090),None,.003,'larch') for a,b in((KX0,-3.525),(-2.675,KX1))]
    sy0,sy1=yf-.030,KY1-.107; bt,sh,t=z+wt+.006,.235,.030                              # the sink of white fireclay
    for lo,hi_ in(((xs-.308,sy0,bt-sh),(xs+.308,sy0+t,bt)),((xs-.308,sy1-t,bt-sh),(xs+.308,sy1,bt)),((xs-.308,sy0+.004,bt-sh),(xs-.308+t,sy1-.004,bt)),((xs+.308-t,sy0+.004,bt-sh),(xs+.308,sy1-.004,bt)),((xs-.304,sy0+.004,bt-sh),(xs+.304,sy1-.004,bt-sh+t))): lo,hi_=np.array(lo),np.array(hi_); K.box((lo+hi_)/2,hi_-lo,None,.010,'china')
    K.lathe((xs,(sy0+sy1)/2,bt-sh+t),(0,0,1),[(0,.034),(.002,.034),(.003,.028),(.0015,.012),(.0015,0)],28,'shine'); yb=KY1-.055; K.lathe((xs,yb,z+wt),(0,0,1),[(0,.027),(.006,.027),(.010,.017),(.05,.015),(.052,0)],24,'shine'); K.tube(spl(np.array([[xs,yb,z+wt+.04],[xs,yb,z+wt+.22],[xs,yb-.05,z+wt+.275],[xs,yb-.15,z+wt+.262],[xs,yb-.185,z+wt+.205]]),26),.0105,14,m='shine')
    for s in(-1,1): p=np.array([xs+s*.085,yb,z+wt]); K.lathe(p,(0,0,1),[(0,.020),(.005,.020),(.010,.012),(.050,.011),(.056,.016),(.064,.014),(.068,0)],20,'shine'); [K.cyl(p+[-.030*math.cos(q),-.030*math.sin(q),.058],p+[.030*math.cos(q),.030*math.sin(q),.058],.0045,8,m='china') for q in(.3+s,1.87+s)]
    # the range of white enamel with its black top, rings, doors, rail, pipe
    fr=Fr((rx,KY1-.600,z),(0,-1,0)); K.box((rx,KY1-.305,z+.480),(.800,.580,.760),None,.012,'enamw'); K.box((rx,KY1-.300,z+.050),(.76,.50,.10),None,.004,'black'); K.box((rx,KY1-.305,z+.884),(.835,.625,.044),None,.008,'black')
    for x,y,r in((-.20,.10,.115),(.13,.12,.090),(.14,-.13,.070),(-.20,-.15,.060)): [K.lathe((rx+x,KY1-.305-y,z+.9055),(0,0,1),[(0,q+.004),(.0022,q+.003),(.0026,q-.004),(0,q-.005)],40,'iron') for q in(r,r*.62)]; K.lathe((rx+x,KY1-.305-y,z+.906),(0,0,1),[(0,r*.60),(.0018,r*.59),(.0018,0)],36,'iron')
    door=lambda q,m='enamw':(plate(K,fr,R4(*q),.004,.028,m,.007),mold(K,fr,R4(*q),[(-.004,.004),(-.004,.012),(.004,.012),(.004,.004)],'shine')); door((-.365,.055,.20,.66)); door((.095,.365,.42,.66),'black'); door((.095,.365,.20,.39)); bx(K,fr,(-.155,.030,.735),(.40,.005,.055),.002,'shine')
    for q0,q1,zz in((-.30,-.01,.612),(.150,.310,.622),(.150,.310,.350)): K.tube(bend(fr.pts([(q0,.028,zz),(q0,.062,zz),(q1,.062,zz),(q1,.028,zz)]),.016,5),.0068,10,m='shine')
    K.cyl(fr.p(-.40,.075,.815),fr.p(.40,.075,.815),.0095,14,m='shine'); [K.tube(bend(fr.pts([(s*.36,.0,.835),(s*.36,.075,.835),(s*.36,.075,.815)]),.012,4),.0065,8,m='shine') for s in(-1,1)]; [K.lathe(fr.p(u,.028,.735),fr.un,[(0,.017),(.006,.017),(.010,.014),(.024,.013),(.026,0)],20,'black') for u in(.14,.23,.32)]
    n,m=13,15; X=np.array([[fr.p(-.16+.26*i/(n-1),.087+.004*math.sin(i*1.1)+.007*math.sin(i*.6+j*.2)*j/m,.826-.42*j/(m-1)) for i in range(n)] for j in range(m)]); gr(K,X,'linen2',.5); gr(K,X-[0,.0,.0]-fr.un*.0025,'linen2',.5,True); X=np.array([[fr.p(-.16+.26*i/(n-1),.075+.0125*math.sin(q),.815+.0125*math.cos(q)) for i in range(n)] for q in np.linspace(-1.6,1.6,8)]); gr(K,X,'linen2',.5); gr(K,X,'linen2',.5,True)
    px,py=rx+.285,KY1-.115; K.lathe((px,py,z+.906),(0,0,1),[(0,.085),(.012,.085),(.020,.066)],28,'black'); K.cyl((px,py,z+.90),(px,py,KC+.03),.0585,30,m='black'); K.lathe((px,py,KC+.010),(0,0,-1),[(0,.10),(.006,.10),(.012,.066),(.014,.058)],28,'black'); K.lathe((px,py,z+1.32),(0,0,1),[(0,.0585),(.001,.0625),(.022,.0625),(.023,.0585)],30,'black')
    # kettle and pan
    p=np.array([rx-.17,KY1-.42,z+.910]); K.lathe(p,(0,0,1),[(0,0),(0,.088),(.006,.100),(.060,.106),(.105,.088),(.135,.050),(.142,.046),(.146,.048),(.152,.030),(.158,.010),(.170,.012),(.178,.008),(.180,0)],44,'redp'); K.tube(spl(np.array([p+[-.095,0,.060],p+[-.135,0,.085],p+[-.150,0,.125],p+[-.172,0,.140]]),12),.0125,14,m='redp'); q=np.linspace(-1.25,1.25,17); K.tube([p+[.0+.080*math.sin(t),0,.120+.105*math.cos(t)] for t in q],.0055,10,m='black')
    p=np.array([rx+.13,KY1-.19,z+.910]); K.lathe(p,(0,0,1),[(0,0),(0,.075),(.004,.080),(.085,.084),(.087,.086),(.088,.083),(.006,.077),(.005,0)],40,'steel'); K.tube(bend([p+[-.03,-.078,.070],p+[-.06,-.155,.082],p+[-.105,-.265,.086]],.03,4),.008,10,m='black')
    # on the worktop: board with bread, jars, plates, wooden spoons, sponge
    K.box((-2.20,KY1-.36,z+wt+.010),(.36,.24,.020),rot('u',0)@np.array([[math.cos(.2),-math.sin(.2),0],[math.sin(.2),math.cos(.2),0],[0,0,1]]),.005,'wallp'); loaf_round(K,-2.24,KY1-.36,z+wt+.020,.105,g,3)
    for x,h_,r in((-1.62,.155,.045),(-1.51,.120,.040),(-1.41,.185,.045)): K.lathe((x,KY1-.13,z+wt),(0,0,1),[(0,0),(0,r*.92),(.006,r),(h_*.78,r),(h_*.88,r*.72),(h_*.90,r*.80),(h_,r*.80),(h_,0)],30,'green2' if h_>.15 else 'pale')
    p=np.array([-3.66,KY1-.17,z+wt]); K.lathe(p,(0,0,1),[(0,0),(0,.045),(.004,.050),(.13,.056),(.134,.053),(.128,.049),(.01,.044),(.01,0)],30,'pale')
    for i in range(6): t=i*1.05+.3; q0=p+[.022*math.cos(t),.022*math.sin(t),.012]; q1=p+[.062*math.cos(t),.055*math.sin(t),.245+.03*math.sin(i*2.1)]; K.cyl(q0,q1,.0042,8,m='larch'); d=(q1-q0)/np.linalg.norm(q1-q0); K.lathe(q1-d*.012,d,[(0,.004),(.014,.016),(.036,.021),(.056,.014),(.062,0)],14,'larch')
    [plate_(K,(-5.05,KY1-.24,z+wt+.0095*i),(0,0,1),.118) for i in range(6)]; K.box((-4.80,KY1-.075,z+wt+.016),(.085,.055,.030),None,.007,'buoy')
    # ---- the dresser on the other wall, plates and cups on its shelves
    e=Fr((KX1-.43,0,z),(-1,0,0)); y0,y1=-1.25,.25; ym=(y0+y1)/2; up=Fr((KX1,ym,z),(-1,0,0)); [unit(K,e,a,b) for a,b in((y0,ym-.001),(ym+.001,y1))]; K.box((KX1-.225,ym,z+.905),(.470,y1-y0+.05,.034),None,.007,'larch')
    for s in(-1,1): plate(K,Fr((KX1,ym+s*(y1-y0-.05)/2,z),(0,s,0)),np.array([(0,.922),(.24,.922),(.245,1.05),(.20,1.16),(.20,1.93),(0,1.93)])*[(-1)*s if False else (1 if s<0 else -1),1] if s<0 else np.array([(0,.922),(0,1.93),(-.20,1.93),(-.20,1.16),(-.245,1.05),(-.24,.922)]),-.011,.011,'cream2',.003)
    bx(K,up,(0,.006,1.43),(y1-y0-.07,.010,1.02),0,'cream2'); [bx(K,up,(0,.105,zz),(y1-y0-.07,.185,.020),.003,'cream2') for zz in(1.24,1.56)]; bx(K,up,(0,.115,1.94),(y1-y0+.06,.260,.030),.008,'cream2'); [bx(K,up,(0,.196,zz+.026),(y1-y0-.07,.012,.030),.003,'cream2') for zz in(1.24,1.56)]
    for zz,r in((1.251,.120),(1.571,.108)):
        for i in range(5): t=math.radians(12+g.uniform(-1.5,1.5)); p=up.p(-.54+.27*i+g.normal(0,.006),.055,zz+.002); plate_(K,p+np.array([0,0,r*math.cos(t)]),up.un*math.cos(t)+np.array([0,0,math.sin(t)]),r)
    for i in range(7): mug(K,up.p(-.57+.19*i,.115,.922),g.uniform(2.2,4.),('china','bluep')[i%3==1])
    [mug(K,up.p(-.50+.17*i,.12,1.955),g.uniform(2.2,4.)) for i in range(3)]; K.lathe(up.p(.42,.13,1.955),(0,0,1),[(0,0),(0,.075),(.006,.080),(.10,.140),(.104,.142),(.106,.138),(.010,.074),(.010,0)],40,'pale')
    # ---- coats on their hooks beside the door to the stairs
    f=FE(); zh=z+1.74; bx(K,f,(.90,.012,zh),(.86,.022,.095),.004,'wallp')
    for u in(.56,.79,1.02,1.25): K.tube(bend(f.pts([(u,.020,zh+.005),(u,.075,zh+.0),(u,.092,zh+.045)]),.018,5),.0052,8,m='shine'); K.lathe(f.p(u,.022,zh+.004),f.un,[(0,.017),(.003,.017),(.005,.010)],16,'shine')
    coat(K,f,.63,zh-.015); fin(c,'kitchen',K); return c
def table(c):
    """table and bench under the windows, laid for coffee"""
    g=seed(59); K=HK(); z=DF; x,y,a,b=-4.30,-.85,.84,1.80
    for i in range(5): K.box((x-a/2+(i+.5)*a/5,y,z+.745+g.normal(0,.0004)),(a/5-.0015,b,.034),None,.004,'wallp')
    [K.box((x+s*(a/2-.055),y,z+.675),(.024,b-.19,.105),None,.003,'wallp') for s in(-1,1)]; [K.box((x,y+s*(b/2-.075),z+.675),(a-.13,.024,.105),None,.003,'wallp') for s in(-1,1)]
    for s in(-1,1):
        for t in(-1,1): p=np.array([x+s*(a/2-.065),y+t*(b/2-.085),z]); K.box(p+[0,0,.665],(.074,.074,.130),None,.004,'wallp'); K.lathe(p,(0,0,1),[(0,0),(0,.020),(.02,.024),(.12,.031),(.36,.036),(.52,.031),(.56,.026),(.570,.036),(.582,.036),(.590,.030),(.604,.034)],28,'wallp')
    y0,y1=-2.25,.40; K.box((KX0+.225,(y0+y1)/2,z+.435),(.42,y1-y0,.036),None,.008,'wallp'); [K.box((KX0+.215,q,z+.21),(.36,.036,.42),None,.005,'wallp') for q in(y0+.16,(y0+y1)/2,y1-.16)]; K.box((KX0+.38,(y0+y1)/2,z+.375),(.024,y1-y0-.10,.085),None,.004,'wallp')
    for zz in(.66,.84): K.box((KX0+.035,(y0+y1)/2,z+zz),(.026,y1-y0,.100),None,.006,'wallp')
    [K.box((KX0+.030,q,z+.67),(.034,.055,.46),None,.004,'wallp') for q in(y0+.25,(y0+y1)/2,y1-.25)]; [cushion(K,(KX0+.24,q,z+.476),(.37,1.15),.045,'linen3',.03) for q in(-1.62,-.24)]
    zt=z+.762; r=lambda p,L,m,n=36:K.lathe((*p,zt),(0,0,1),L,n,m)
    r((x-.05,y+.05),[(0,0),(0,.062),(.006,.070),(.045,.082),(.105,.076),(.165,.050),(.180,.050),(.184,.053),(.190,.040),(.202,.012),(.214,.014),(.224,.009),(.226,0)],'bluep',44); p=np.array([x-.05,y+.05,zt]); K.tube(spl(np.array([p+[.070,0,.055],p+[.110,.0,.085],p+[.118,0,.135],p+[.148,0,.168]]),12),.0115,12,m='bluep'); K.tube(spl(np.array([p+[-.052,0,.165],p+[-.115,0,.170],p+[-.125,0,.100],p+[-.078,0,.045]]),14),.0065,10,m='bluep')
    for dx,dy in((.23,-.42),(-.24,-.40),(.24,.42)): plate_(K,(x+dx,y+dy,zt),(0,0,1),.095); mug(K,(x+dx*.55+.03,y+dy+.17,zt),g.uniform(0,6))
    q=np.array([x+.12,y+.36,zt]); K.lathe(q,(0,0,1),[(0,0),(0,.036),(.006,.040),(.05,.030),(.11,.021),(.150,.025),(.152,.022),(.11,.017),(.008,.034)],30,'glass2')
    for i in range(9): t=i*2.4; e=q+np.array([.075*math.cos(t),.075*math.sin(t),.27+.05*math.sin(i*1.7)]); K.tube(spl(np.array([q+[0,0,.02],q+[.012*math.cos(t),.012*math.sin(t),.15],e]),9),.0013,5,m='stem'); blossom(K,e,np.array([math.cos(t)*.5,math.sin(t)*.5,.8]),'daisy',g)
    fin(c,'table',K); scan(c,'painted_wooden_chair_01',(-3.58,-1.28,z),turn=-96.); scan(c,'painted_wooden_chair_01',(-3.60,-.42,z),turn=-83.); scan(c,'wicker_basket_01',(-1.53,.70,z),turn=30.); return c
JOBS=dict(demir_room=shell,demir_kitchen=kitchen,demir_table=table)
