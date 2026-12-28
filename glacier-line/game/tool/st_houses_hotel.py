"""the Grauholz hotel by the lake: large, white and too new for the village. Concrete slabs, larch slats, much glass, a terrace on a wall above the water.
The storeys are built from a few bays (3.6 m wide) that stand many times. In a bay the outside is -y, zero = middle of the bay on the outer face, height = top of the floor slab"""
from st_houses_kit import *
R4=lambda a,b,c,d:np.array([(a,c),(b,c),(b,d),(a,d)],float)
SL=.30                                                                               # thickness of the floor slabs
def frame_metal(K,f,L,o,w=.055,d=.075,m='metal'): mold(K,f,L,[(0,o-d/2),(w-.004,o-d/2),(w,o-d/2+.004),(w,o+d/2-.004),(w-.004,o+d/2),(0,o+d/2)],m)
def pane_(K,f,L,o,t=.0012): fan(K,f,L,o,'glass',tilt=t)
def drape(K,f,u0,u1,z0,z1,o,n=9,m='curt',amp=.035):
    k=max(int(n*8),16); t=np.linspace(0,1,k+1); ph=house.g.uniform(0,6); X=np.zeros((4,k+1,3))
    for i,z in enumerate(np.linspace(z1,z0,4)): X[i]=f.pts(np.stack([u0+(u1-u0)*t,o+amp*np.sin(2*np.pi*n*t+ph+.3*np.sin(5*t+i*.4))*(.8+.2*i/3),np.full(k+1,z)],1))
    gr(K,X,m,.5); 
def slats(K,f,u0,u1,z0,z1,o,m='larch',w=.045,gap=.035,th=.032):
    n=int((u1-u0+gap)/(w+gap)); s=(u1-u0-n*w)/max(n-1,1)
    for i in range(n): bx(K,f,(u0+w/2+i*(w+s),o,(z0+z1)/2+house.g.normal(0,.0015)),(w,th,z1-z0),.003,m)
def interior(K,f,w,h,d,lamp=True,m='white'):
    """a hotel room behind the glass: floor, walls, ceiling, a bed with a headboard, a lamp"""
    a,b=-w/2,w/2; y0,y1=-.20,-d; P=lambda *q:f.pts(np.array(q,float)); 
    for q,mm in(([(a,y1,0),(b,y1,0),(b,y1,h),(a,y1,h)],m),([(a,y0,0),(a,y1,0),(a,y1,h),(a,y0,h)],m),([(b,y1,0),(b,y0,0),(b,y0,h),(b,y1,h)],m),([(a,y0,.003),(b,y0,.003),(b,y1,.003),(a,y1,.003)],'floor'),([(a,y1,h-.003),(b,y1,h-.003),(b,y0,h-.003),(a,y0,h-.003)],'white')): V=P(*q); n=np.cross(V[1]-V[0],V[2]-V[0]); c=f.p(0,(y0+y1)/2,h/2); K.add(V,[[0,1,2,3]] if n@(c-V[0])>0 else [[3,2,1,0]],mm,.5)
    bx(K,f,(w*.08,y1+1.05,.28),(1.7,2.0,.30),.03,'cloth'); bx(K,f,(w*.08,y1+.75,.46),(1.72,1.4,.09),.03,'cloth'); [bx(K,f,(w*.08+s*.42,y1+1.75,.50),(.66,.40,.13),.05,'cloth') for s in(-1,1)] if 0 else [bx(K,f,(w*.08+s*.42,y1+.28,.56),(.66,.40,.14),.05,'cloth') for s in(-1,1)]; bx(K,f,(w*.08,y1+.04,.62),(2.5,.06,1.05),.006,'larch')
    if lamp: K.cyl(f.p(-w*.34,y1+.35,h),f.p(-w*.34,y1+.35,1.45),.004,6,m='dark'); K.lathe(f.p(-w*.34,y1+.35,1.30),(0,0,1),[(0,.0),(.0,.11),(.02,.125),(.15,.125),(.17,.10),(.171,0)],24,'opal2')
def rail_glass(K,f,u0,u1,o,z=.0,h=1.02,n=2):
    """balustrade of glass panes in a base rail, a round steel rail on top"""
    bx(K,f,((u0+u1)/2,o,z+.055),(u1-u0,.060,.11),.004,'metal'); l=(u1-u0)/n
    for i in range(n): a,b=u0+i*l+.008,u0+(i+1)*l-.008; [K.add(f.pts([(a,o+q,z+.10),(b,o+q,z+.10),(b,o+q,z+h-.02),(a,o+q,z+h-.02)]),[[3,2,1,0]] if q>0 else [[0,1,2,3]],'glass',.5) for q in(.006,-.006)]; [bx(K,f,(u,o,z+(h+.08)/2),(.002,.0115,h-.12),0,'glassedge') for u in(a,b)]
    K.cyl(f.p(u0,o,z+h),f.p(u1,o,z+h),.021,16,m='chrome')
def bay_lake(kind):
    def fn(c):
        g=seed(90+kind); K=HK(); f=Fr((0,0,0),(0,-1,0)); W=OB; H_=OH-SL; b=1.55
        bx(K,f,(0,b/2-.15,-SL/2),(W-.004,b+.30,SL),.010,'conc'); bx(K,f,(0,b/2,.012),(W-.02,b-.06,.024),.002,'gran')   # slab, tiles on the balcony
        bx(K,f,(0,b-.03,-SL-.012),(W-.02,.02,.030),.002,'metal')                       # drip edge
        # screen of larch between two balconies, on the left edge of every bay
        fs=Fr((W/2-.028,0,0),(1,0,0)); slats(K,fs,.02 if fs.ux[1]<0 else -b+.10,b-.10 if fs.ux[1]<0 else -.02,.03,H_-.02,0.,w=.060,gap=.022,th=.040); [bx(K,fs,((b-.06)/2*(1 if fs.ux[1]<0 else -1),0,z),(b-.14,.030,.050),.003,'metal') for z in(.055,H_*.5,H_-.05)]
        # wall: larch boards on the right third, sliding doors for the rest
        ud0,ud1=-W/2+.16,W/2-1.10; zt=2.36; sheet(K,f,R4(-W/2,W/2,-.002,H_),[R4(ud0,ud1,-.002,zt)],'white',o=-.02,h=.8); cheek(K,f,R4(ud0,ud1,0,zt),-.02,-.22,'white',skip=(0,)); n=6
        for i in range(n): bx(K,f,(ud1+.06+(i+.5)*(W/2-ud1-.10)/n,.004,H_/2),((W/2-ud1-.10)/n-.006,.026,H_-.03),.003,'larch')
        L=R4(ud0,ud1,.0,zt); frame_metal(K,f,L,-.10); m_=(ud0+ud1)/2; op=(.0,.42,.0)[kind]
        for j,(a,b_) in enumerate(((ud0+.05,m_+.04),(m_-.04-op,ud1-.05-op))): q=R4(a,b_,.045,zt-.05); o=-.085 if j else -.125; frame_metal(K,f,q,o,.060,.036); pane_(K,f,grow(q,.058),o); K.cyl(f.p((a+.03) if j else (b_-.03),o+.030,.95),f.p((a+.03) if j else (b_-.03),o+.030,1.25),.008,10,m='chrome')
        interior(K,f,W-.12,H_,3.4,lamp=kind!=1)
        w1,w2=((.75,.80),(.45,.55),(1.12,1.10))[kind]; drape(K,f,ud0+.02,ud0+w1,.04,zt+.10,-.30,int(w1*9)); drape(K,f,ud1-w2,ud1-.0,.04,zt+.10,-.30,int(w2*9))
        rail_glass(K,f,-W/2+.01,W/2-.05,b-.05,.0,1.04,2)
        if kind==0: chair(K,f,-.95,.85,2.6); chair(K,f,.35,.80,3.7); table(K,f,-.30,.80,.26,.46)
        if kind==1: chair(K,f,-.60,.75,3.1); towel(K,f,.55,b-.05,1.04,g)
        # light in the ceiling of the balcony
        K.lathe(f.p(0,.75,OH-SL-.0),(0,0,-1),[(0,.075),(.010,.075),(.012,.060),(.0125,0)],24,'chrome'); K.lathe(f.p(0,.75,OH-SL-.0128),(0,0,-1),[(0,.055),(.0006,0)],20,'opal2')
        fin(c,'bay',K)
    return fn
def chair(K,f,u,o,a,m='seat'):
    """a garden chair: steel tube, seat and back of woven cord"""
    P0=f.p(u,o,0.02); R=rot('z',a); Q=lambda *p:P0+R@np.array(p,float)
    for s in(-1,1): K.tube(bend(np.array([Q(s*.27,.25,0),Q(s*.27,.23,.42),Q(s*.27,-.22,.40),Q(s*.27,-.30,0)]),.05,5),.011,10,m='metal'); K.tube(bend(np.array([Q(s*.27,.23,.42),Q(s*.27,.23,.64),Q(s*.27,-.24,.66),Q(s*.25,-.34,.82)]),.05,5),.011,10,m='metal')
    K.tube(bend(np.array([Q(-.27,-.22,.40),Q(-.25,-.34,.84),Q(.25,-.34,.84),Q(.27,-.22,.40)]),.05,5),.011,10,m='metal'); K.tube(np.array([Q(-.27,.23,.42),Q(.27,.23,.42)]),.011,10,m='metal')
    t=np.linspace(0,1,9); X=np.array([[Q(x,.235-.455*q,.424-.02*q-.018*math.sin(q*math.pi)*(1-(x/.27)**2)) for x in np.linspace(-.265,.265,9)] for q in t]); gr(K,X,m,.5,True); gr(K,X-[0,0,.008],m,.5); X=np.array([[Q(x*(1-.05*q),-.235-.105*q-.02*math.sin(q*math.pi)*(1-(x/.27)**2),.42+.41*q) for x in np.linspace(-.262,.262,9)] for q in t]); gr(K,X,m,.5,True); gr(K,X-R@np.array([0,.008,0]),m,.5)
def table(K,f,u,o,r,h):
    p=f.p(u,o,.02); K.lathe(p,(0,0,1),[(0,0),(0,r*.72),(.010,r*.72),(.014,.03),(.02,.022),(h-.02,.022),(h-.018,r*.5),(h-.012,r*.5),(h-.010,r-.004),(h-.006,r),(h+.004,r),(h+.008,r-.004),(h+.008,0)],40,'metal')
def towel(K,f,u,o,z,g):
    n=25; s=np.linspace(-1,1,n); q=np.linspace(0,1,24); X=[]
    for t in q: d=(t-.45)*1.15; X.append([f.p(u+.26*x+.006*math.sin(d*9),o+(.026 if d>0 else -.026)*min(1,abs(d)*12)+.010*math.sin(x*6+d*4)*min(abs(d)*3,1),z+.030-abs(d)) for x in s])
    X=np.array(X); gr(K,X,'awn',.5); gr(K,X*1.,'awn',.5,True)
def bay_land(kind):
    def fn(c):
        g=seed(120+kind); K=HK(); f=Fr((0,0,0),(0,-1,0)); W=OB; H_=OH-SL; bx(K,f,(0,-.14,-SL/2),(W-.004,.34,SL),.008,'conc'); w,z0,z1=1.60,.22,2.36; u=-.55; L=R4(u-w/2,u+w/2,z0,z1); sheet(K,f,R4(-W/2,W/2,-.002,H_),[L],'white',o=0,h=.8); cheek(K,f,L,0,-.24,'white'); frame_metal(K,f,L,-.13,.050); m_=u+w*.16
        for j,q in enumerate((R4(u-w/2+.046,m_,z0+.046,z1-.046),R4(m_,u+w/2-.046,z0+.046,z1-.046))): (frame_metal(K,f,q,-.125,.055,.05),pane_(K,f,grow(q,.052),-.125)) 
        bx(K,f,(u,-.03,z0-.012),(w+.02,.20,.022),.003,'metal',tilt=rot('u',-.05)); slats(K,f,u+w/2+.05,u+w/2+.62,z0,z1,.022,w=.050,gap=.024); [K.cyl(f.p(u-w/2+.01,.0,z),f.p(u+w/2-.01,.0,z),.008,8,m='metal') for z in(z0+.35,z0+.55,z0+.75)]
        interior(K,f,W-.12,H_,3.0,lamp=kind==0); w1,w2=((.42,.45),(.80,.78))[kind]; drape(K,f,u-w/2,u-w/2+w1,.05,z1+.1,-.33,int(w1*9)); drape(K,f,u+w/2-w2,u+w/2,.05,z1+.1,-.33,int(w2*9)); fin(c,'bay',K)
    return fn
OCY=(OY0+OY1)/2; OD=OY1-OY0; OT=OG+ON*OH                                              # middle of its depth, depth, height of the roof slab
def ends(c):
    """the closed end of the house, all storeys: concrete with the marks of the boards, one strip of tall windows. Zero: middle of its depth, outside -y, height as the house"""
    g=seed(4); K=HK(); f=Fr((0,0,0),(0,-1,0)); w2=OD/2; h0,h1=-.6,OT; ws=[R4(-.55,.55,OG+i*OH+.10,OG+i*OH+2.45) for i in range(ON)]; sheet(K,f,R4(-w2,w2,h0,h1),ws,'conc',h=.8)
    for q in ws: cheek(K,f,q,0,-.26,'conc'); frame_metal(K,f,q,-.13,.05); pane_(K,f,grow(q,.05),-.13); f2=f.at(0,q[0,1],-.1); drape(K,f,-.5,-.1,q[0,1]+.03,q[2,1],-.32,4); room(K,f2,1.1,2.3,1.6)
    for i in range(ON+1): z=OG+i*OH-SL; bx(K,f,(0,.0,z),(OD,.022,.012),0,'dark'); bx(K,f,(0,.002,z+SL),(OD,.022,.012),0,'dark')
    for u in(-w2+1.8,-w2+4.0,w2-4.0,w2-1.8): 
        for z in np.arange(.55,h1-.3,1.4): K.lathe(f.p(u,.0005,z),f.un,[(.001,.018),(-.010,.016),(-.012,0)],14,'dark')
    slats(K,f,.62,1.30,OG+.1,OT-.45,.05,w=.055,gap=.03); [bx(K,f,(.96,.025,z),(.74,.030,.05),.003,'metal') for z in np.arange(OG+.5,OT-.5,1.35)]; K.tube(bend(f.pts([(w2-.35,.06,OT-.1),(w2-.35,.06,.3),(w2-.35,.16,.1)]),.05,5),.045,18,m='zinc'); [bx(K,f,(w2-.35,.035,z),(.12,.07,.03),.004,'zinc') for z in(2.,4.6,7.2,9.8)]; fin(c,'end',K)
HALL_X=(-13.8,-8.4,-2.6,3.2,9.0,13.8); HALL_Y=(.4,3.4)                                # lamps in the ceiling of the hall
def ground_(c):
    """the ground floor: the hall behind glass, with the reception, the bar and the seats at the lake"""
    g=seed(5); K=HK(); X=OX; H_=OG-SL; fl=OF; T=.30; F=Fr((0,OY0,0),(0,-1,0)); L_=Fr((0,OY1,0),(0,1,0))
    K.box((0,OCY,-.30),(2*X,OD,.60),None,.01,'conc'); K.box((0,OCY,OG-SL/2),(2*X,OD,SL),None,.008,'conc'); n=30; m=10          # floor plate, slab above; large tiles
    for i in range(n):
        for j in range(m): K.box((-X+.25+(i+.5)*(2*X-.5)/n,OY0+.2+(j+.5)*(OD-.4)/m,fl-.012+g.normal(0,.0003)),((2*X-.5)/n-.003,(OD-.4)/m-.003,.024),None,.0008,'slate')
    K.box((0,OCY,H_-.03),(2*X-.5,OD-.4,.02),None,0,'white')
    # lake side: ten bays of glass from floor to ceiling, columns of concrete inside
    xs=np.linspace(-X,X,11)
    for a,b in zip(xs[:-1],xs[1:]):
        q=R4(a+.02,b-.02,fl,H_-.03); frame_metal(K,L_,q,-.12,.055,.12); m_=(a+b)/2
        for j,(u0,u1) in enumerate(((a+.06,m_+.03),(a+.10,m_+.07) if abs(a)<.01 else (m_-.03,b-.06))): r=R4(u0,u1,fl+.05,H_-.08); o=-.10-.05*j; frame_metal(K,L_,r,o,.062,.040); pane_(K,L_,grow(r,.06),o)
    for x in HALL_X:
        for y in HALL_Y: K.lathe((x,y,H_-.040),(0,0,-1),[(0,.105),(.004,.107),(.010,.104),(.011,.088),(.004,.084)],32,'metal'); K.lathe((x,y,H_-.044),(0,0,-1),[(0,.085),(.0012,0)],28,'opal2')
    for x in xs[1:-1]: K.cyl((x,OY1-.85,fl),(x,OY1-.85,H_-.04),.17,40,m='conc')
    # land side: white wall with a long window, and the entrance in the middle under its canopy
    ex=1.9; W=[R4(u-1.35,u+1.35,1.05,2.75) for u in(-15.6,-12.0,-8.4,8.4,12.0,15.6)]; D_=R4(-ex,ex,fl,2.85); D_[:2,1]=-.10; sheet(K,F,R4(-X,X,-.25,H_+.0),W+[D_],'white',h=.8); bx(K,F,(0,.012,.0),(2*X,.03,.5),.004,'conc') if 0 else [bx(K,F,(s*(X+ex)/2,.012,.02),(X-ex,.03,.44),.004,'conc') for s in(-1,1)]
    for q in W: cheek(K,F,q,0,-.26,'white'); frame_metal(K,F,q,-.13); r=grow(q,.05); m_=q[:2,0].mean(); [ (frame_metal(K,F,R4(a_,b_,1.10,2.70),-.13,.05,.05),pane_(K,F,R4(a_+.05,b_-.05,1.15,2.65),-.13)) for a_,b_ in((q[0,0]+.05,m_),(m_,q[1,0]-.05))]; bx(K,F,(m_,-.03,1.035),(2.72,.22,.022),.003,'metal')
    sheet(K,F,R4(-6.13,6.13,fl,H_-.03),[D_],'white',o=-T,h=.8,out=-1)
    for q in W: u=q[:2,0].mean(); f2=F.at(u,1.05,-.16); room(K,f2,2.7,1.7,1.5); [bx(K,f2,(0,-.10,.06+i*.050),(2.62,.034,.0025),0,'pale',tilt=rot('u',.62)) for i in range(33 if u<0 else 20)] if abs(u)<13 else drape(K,F.at(u,0),-1.33,1.33,1.07,2.74,-.30,22)
    cheek(K,F,D_,0,-T,'white',skip=(0,)); frame_metal(K,F,R4(-ex,ex,fl,2.85),-.16,.06,.10)
    for a,b,o in((-ex+.06,-.93,-.15),(.93,ex-.06,-.15),(-ex+.09,-.90,-.20),(.90,ex-.09,-.20)): r=R4(a,b,fl+.012,2.45); frame_metal(K,F,r,o,.055,.040); pane_(K,F,grow(r,.053),o)
    bx(K,F,(0,-.17,2.50),(2*ex-.1,.16,.09),.004,'metal'); pane_(K,F,R4(-ex+.06,ex-.06,2.55,2.80),-.17); [K.cyl(F.p(s*.965,-.165,.95),F.p(s*.965,-.165,1.65),.013,14,m='chrome') for s in(-1,1)]
    K.box((0,OY0-1.0,.040),(4.6,1.9,.05),None,.006,'slate'); K.box((0,OY0-.75,.070),(2.3,.95,.022),None,.002,'dark')
    # canopy: a thin plate of dark metal on two leaning posts, larch below, light in it
    K.box((0,OY0-1.55,3.02),(6.4,3.3,.11),None,.008,'metal'); [K.box((0,OY0-.10-i*.146,2.952),(6.2,.120,.026),None,.003,'larch') for i in range(22)]; [K.cyl((s*2.75,OY0-2.7,.02),(s*2.55,OY0-2.5,2.96),.045,24,m='metal') for s in(-1,1)]; [K.lathe((x,OY0-1.6,2.938),(0,0,-1),[(0,.060),(.004,.060),(.0045,.045),(.005,0)],24,'opal2') for x in(-1.8,0.,1.8)]
    # ---- the hall inside: back wall of larch between hall and kitchen, reception, bar, stairs of the house as a dark opening
    yb=-2.2
    for a,b in((-X+.3,-6.2),(6.2,X-.3)): K.box(((a+b)/2,yb,(fl+H_)/2),(b-a,.16,H_-fl),None,0,'white'); fw=Fr(((a+b)/2,yb+.09,0),(0,1,0)); slats(K,fw,-(b-a)/2+.05,(b-a)/2-.05,fl+.02,H_-.06,.012,w=.075,gap=.022,th=.022)
    for x in(-X+.16,X-.16): K.box((x,OCY,(fl+H_)/2),(.06,OD-.5,H_-fl),None,0,'white')
    for a in(-6.2,6.2): K.box((a,(OY0+yb)/2+.1,(fl+H_)/2),(.14,yb-OY0-.1,H_-fl),None,.004,'white')
    f=Fr((4.0,-1.25,fl),(0,1,0)) if 0 else Fr((4.55,-4.3,fl),(-1,0,0))                  # reception on the right of the entrance, looking across the hall
    bx(K,f,(0,-.28,.53),(3.2,.56,1.06),.006,'larch'); slats(K,f,-1.6,1.6,.06,1.02,.012,w=.030,gap=.016,th=.022); bx(K,f,(0,-.24,1.085),(3.36,.74,.05),.006,'slate'); bx(K,f,(0,-1.52,1.45),(3.2,.05,2.5),0,'larch2' if 0 else 'larch'); 
    for i in range(5):
        for j in range(4): u,z=-1.2+i*.32,1.35+j*.24; bx(K,f,(u,-1.44,z),(.30,.12,.012),.001,'oak'); K.lathe(f.p(u,-1.40,z+.10),f.un,[(0,.010),(.004,.010),(.006,0)],10,'shine'); (j*5+i)%3 and K.box(f.p(u,-1.39,z+.055),(.004,.022,.070),f.R@rot('z',1.57),.002,'shine')
    K.lathe(f.p(.7,-.16,1.11),(0,0,1),[(0,.040),(.008,.042),(.012,.036),(.028,.026),(.038,.010),(.044,.010),(.050,0)],24,'shine'); bx(K,f,(-.45,-.30,1.128),(.36,.26,.030),.004,'leath'); bx(K,f,(-.95,-.36,1.34),(.50,.030,.32),.004,'dark'); K.cyl(f.p(-.95,-.38,1.11),f.p(-.95,-.38,1.25),.015,12,m='metal')
    [ (K.cyl(f.p(u,-.24,H_-fl-.03),f.p(u,-.24,2.02),.003,6,m='dark'),K.lathe(f.p(u,-.24,1.86),(0,0,1),[(0,.0),(0,.075),(.004,.082),(.10,.082),(.14,.055),(.16,.02),(.165,0)],28,'opal2')) for u in(-1.,0.,1.)]
    # bar at the left end: counter, shelves of bottles, stools
    f=Fr((-15.9,1.0,fl),(1,0,0)); bx(K,f,(0,.0,.54),(4.4,.52,1.08),.006,'larch'); slats(K,f,-2.2,2.2,.06,1.04,.275,w=.030,gap=.016,th=.022); bx(K,f,(0,.06,1.105),(4.56,.72,.05),.006,'slate'); K.cyl(f.p(-2.2,.42,.22),f.p(2.2,.42,.22),.018,14,m='shine')
    for z in(1.32,1.72,2.12):
        bx(K,f,(0,-1.55,z),(4.0,.24,.026),.003,'oak')
        for u in np.arange(-1.9,1.92,.105):
            if g.random()<.86: h=g.uniform(.22,.31); r=g.uniform(.030,.041); mm=('green2','oak','glass2','green2','dark')[int(g.integers(5))]; K.lathe(f.p(u+g.normal(0,.008),-1.55+g.normal(0,.02),z+.013),(0,0,1),[(0,0),(0,r),(h*.58,r),(h*.72,r*.42),(h*.97,r*.36),(h,r*.40),(h+.004,0)],14,mm); K.lathe(f.p(u,-1.55,z+.05),(0,0,1),[(0,r+.0008),(.08,r+.0008)],14,'pale') if 0 else None
    for u in np.linspace(-1.8,1.8,5): p=f.p(u,.85,0); K.lathe(p,(0,0,1),[(0,0),(0,.20),(.010,.20),(.016,.03),(.70,.024),(.705,.10),(.71,.17),(.745,.180),(.765,.165),(.768,0)],28,'metal'); K.lathe(p+[0,0,.712],(0,0,1),[(0,.172),(.030,.184),(.052,.170),(.056,0)],28,'leath')
    # a glass case: the beginning of his museum, the largest place on the wall still empty, with its lamp
    f=Fr((9.5,yb+.12,fl),(0,1,0)); bx(K,f,(-1.6,.26,.40),(1.3,.46,.80),.005,'slate'); L=R4(-1.6-.64,-1.6+.64,.80,1.75); 
    for o,out in((.48,1),(.04,-1)): fan(K,f,L,o,'glass',out)
    for u in(-2.24,-.96): f2=Fr(f.p(u,.26,0),f.ux*np.sign(u+1.6)); fan(K,f2,R4(-.22,.22,.80,1.75),0,'glass')
    bx(K,f,(-1.6,.26,1.755),(1.3,.46,.014),.002,'metal'); bx(K,f,(-1.6,.26,1.20),(1.22,.38,.010),0,'glassedge')
    for i,(u,w,h) in enumerate(((.25,.62,.44),(1.25,.44,.58),(3.6,.50,.38))): mold(K,f.at(u,1.62,.02),R4(-w/2,w/2,-h/2,h/2),[(0,.004),(0,.022),(-.02,.022),(-.02,0),(0,0)],'black'); fan(K,f.at(u,1.62,.02),R4(-w/2,w/2,-h/2,h/2),.010,'pale')
    K.tube(bend(f.pts([(2.45,.02,2.36),(2.45,.30,2.36)]),.03,4),.008,8,m='shine'); K.cyl(f.p(2.15,.30,2.35),f.p(2.75,.30,2.35),.018,14,m='shine'); K.cyl(f.p(2.45,.02,2.02),f.p(2.45,.045,2.02),.004,8,m='shine')
    for x,y,a,b in((-2.6,1.2,3.3,2.7),(2.0,1.35,2.2,2.9)): K.box((x,y,fl+.005),(a,b,.010),None,.003,'linen3'); [K.box((x+s*(a/2-.09),y,fl+.0062),(.05,b-.16,.010),None,.002,'navy') for s in(-1,1)]; [K.box((x,y+s*(b/2-.09),fl+.0062),(a-.14,.05,.010),None,.002,'navy') for s in(-1,1)]
    for a,b in((-X+.30,-X+1.25),(X-1.25,X-.30),(-7.55,-6.85),(6.85,7.55)): drape(K,L_,a,b,fl+.02,H_-.05,-.36,int((b-a)*9))
    for u,z in((-12.6,1.62),(-10.2,1.62)): fw=Fr((0,yb+.12,fl),(0,1,0)).at(u,z,.02); w,h=1.5,1.0; mold(K,fw,R4(-w/2,w/2,-h/2,h/2),[(0,.004),(0,.030),(-.018,.030),(-.018,0),(0,0)],'black'); fan(K,fw,R4(-w/2,w/2,-h/2,h/2),.012,'pale')
    for x,y in((-5.4,-1.2),(5.5,4.6)):                                                 # pots of the plants
        K.lathe((x,y,fl),(0,0,1),[(0,0),(0,.150),(.010,.158),(.40,.205),(.42,.207),(.425,.200),(.42,.192),(.375,.186)],40,'pale'); K.lathe((x,y,fl),(0,0,1),[(.372,.188),(.380,.10),(.376,0)],24,'soil')
    fin(c,'ground',K)
    for u,i in((-12.6,4),(-10.2,5)): fw=Fr((0,yb+.12,fl),(0,1,0)).at(u,1.62,.02); card(c,'large%d'%i,fw.p(.62,.0135,-.40),-fw.ux*1.24,(0,0,.80),MAT['photo'],uv=((i%3)/3+.012,1-(i//3)*.5-.335,(i%3+1)/3-.012,1-(i//3)*.5-.015),n=(2,2))
    C=cards(); f=Fr((9.5,yb+.12,fl),(0,1,0))
    for u,w,h,i in((.25,.52,.36,1),(1.25,.34,.24,2),(3.6,.40,.28,3)): card(c,'photo%d'%i,f.p(u+w/2,.0315,1.62-h/2),-f.ux*w,(0,0,h),MAT['photo'],uv=((i%3)/3,1-(i//3)*.5-.35,(i%3+1)/3,1-(i//3)*.5),n=(2,2))
    for x,y,t in((-3.6,1.2,90),(-1.6,1.2,-90)): scan(c,'sofa_02',(x,y,fl+.012),turn=t)
    for x,y,t in((1.5,2.1,-60),(1.5,.6,-115)): scan(c,'modern_arm_chair_01',(x,y,fl+.012),turn=t)
    scan(c,'modern_coffee_table_01',(-2.6,1.2,fl+.012),turn=90.); [scan(c,'pachira_aquatica_01',(x,y,fl+.36),turn=t,only=q) for x,y,t,q in((-5.4,-1.2,20.,r'_a$'),(5.5,4.6,130.,r'_c$'))]; return c
def top_(c):
    """the storey on the roof, set back, the roof plate that floats above it, parapet, railings, what stands on roofs"""
    g=seed(6); K=HK(); z=OT; x0,x1,y0,y1=-14.4,12.6,OY0+1.9,OY1-2.2; h=2.75; K.box((0,OCY,z-SL/2),(2*OX,OD,SL),None,.008,'conc'); K.box((0,OCY,z+.02),(2*OX-.5,OD-.5,.05),None,0,'gravel')
    for f,a,b in((Fr((0,OY0,z),(0,-1,0)),-OX,OX),(Fr((0,OY1,z),(0,1,0)),-OX,OX),(Fr((-OX,0,z),(-1,0,0)),OY0,OY1),(Fr((OX,0,z),(1,0,0)),-OY1,-OY0)): bx(K,f,((a+b)/2,-.13,.12),(b-a,.26,.30),.006,'white'); bx(K,f,((a+b)/2,-.12,.285),(b-a+.06,.36,.035),.004,'metal'); (lambda n:[rail_glass(K,f,a+.2+i*(b-a-.4)/n,a+.2+(i+1)*(b-a-.4)/n,-.20,.29,.80,2) for i in range(n)])(10 if b-a>20 else 3)
    xm,ym=(x0+x1)/2,(y0+y1)/2
    for f,a,b in((Fr((0,y1,z+.05),(0,1,0)),x0,x1),(Fr((x0,0,z+.05),(-1,0,0)),y0,y1),(Fr((x1,0,z+.05),(1,0,0)),-y1,-y0)):
        n=max(int(round((b-a)/2.7)),1)
        for i in range(n): p,q=a+i*(b-a)/n,a+(i+1)*(b-a)/n; r=R4(p+.01,q-.01,0,h-.02); frame_metal(K,f,r,-.05,.055,.09); pane_(K,f,grow(r,.05),-.05); k=g.random(); k<.75 and drape(K,f,p+.06,p+.06+.9*k+.2,.02,h-.05,-.28,8)
    f=Fr((0,y0,z+.05),(0,-1,0)); bx(K,f,(-xm,-.1,h/2),(x1-x0,.2,h),.004,'white'); n=int((x1-x0)/.145); [bx(K,f,(-x1+(i+.5)*(x1-x0)/n,.014,h/2),((x1-x0)/n-.006,.026,h-.04),.003,'larch') for i in range(n)]
    K.box((xm,ym,z+.06),(x1-x0-.1,y1-y0-.1,.03),None,0,'floor'); K.box((xm,ym-1.,z+.05+h/2),(x1-x0-.3,.10,h),None,0,'white'); [K.box((x,ym+.6,z+.05+h/2),(.10,y1-ym-1.0,h),None,0,'white') for x in np.linspace(x0,x1,6)[1:-1]]
    zt=z+.05+h; K.box((xm,ym+.25,zt+.11),(x1-x0+2.6,y1-y0+3.0,.20),None,.010,'metal'); K.box((xm,ym+.25,zt+.012),(x1-x0+2.3,y1-y0+2.7,.02),None,0,'larch'); [K.box((xm,ym+.25-(y1-y0+2.7)/2+(i+.5)*.15,zt+.0),(x1-x0+2.3,.138,.018),None,.002,'larch') for i in range(int((y1-y0+2.7)/.15))]; n=48; [K.box((x0-1.3+(i+.5)*(x1-x0+2.6)/n,ym+.25,zt+.225),(.022,y1-y0+2.96,.035),None,.003,'metal') for i in range(n)]
    K.box((x0+4.5,ym-.6,zt+1.0),(3.0,2.6,1.6),None,.010,'conc'); K.box((x0+4.5,ym-.6,zt+1.83),(3.2,2.8,.06),None,.006,'metal')
    for x,y,r,h_ in((5.5,-.8,.14,.9),(6.4,-.9,.10,.7),(8.8,.2,.18,.8)): K.lathe((x,y,zt+.2),(0,0,1),[(0,r*1.5),(.03,r*1.4),(.10,r),(h_,r),(h_,r*1.5),(h_+.06,r*1.6),(h_+.14,r*.8),(h_+.16,0)],28,'zinc')
    K.cyl((x0+4.5,ym-.6,zt+1.8),(x0+4.5,ym-.6,zt+4.6),.025,12,m='metal'); [K.cyl((x0+4.5-l,ym-.6,zt+q),(x0+4.5+l,ym-.6,zt+q),.008,8,m='metal') for l,q in((.5,3.4),(.42,3.65),(.34,3.9))]; fin(c,'top',K)
def sign(c):
    """letters of brushed metal on the edge of the roof towards the lake, and beside the entrance. Zero: the house"""
    K=HK(); f=Fr((0,OY1+.02,0),(0,1,0)); z=OT+.36; w=words(K,f,'GRAUHOLZ',1.15,0,z,.10,'white2',font=BOLD,space=1.18,th=.10); [K.cyl(f.p(u,.05,z+q),f.p(u,-.24,z+q),.012,8,m='metal') for u in np.linspace(-w/2+.3,w/2-.3,14) for q in(.08,)]; bx(K,f,(0,.05,z-.028),(w+.3,.05,.05),.004,'metal'); bx(K,f,(0,.02,z+.55),(w-.4,.03,.04),.003,'metal')
    f=Fr((0,OY0-3.18,0),(0,-1,0)); w=words(K,f,'HOTEL GRAUHOLZ',.34,0,3.10,.030,'white2',font=BOLD,space=1.16,th=.03); bx(K,f,(0,.02,3.09),(w+.2,.025,.02),.002,'metal'); fin(c,'sign',K)
SX=(9.6,12.8)                                                                        # steps from the terrace to the lawn
def terrace(c):
    """slabs of stone on a wall of concrete towards the lake, balustrade of glass, steps, troughs with grasses"""
    g=seed(7); K=HK(); G=lambda x,y:float(ground('hotel',x,y)); X,y0,y1=TE_X,OY1+.02,TE_Y; z=OF-.02; nx,ny=26,5
    for i in range(nx):
        for j in range(ny): dx,dy=2*X/nx,(y1-y0)/ny; K.box((-X+(i+.5)*dx,y0+(j+.5)*dy,z-.02+g.normal(0,.0008)),(dx-.007,dy-.007,.040),None,.003,'gran')
    K.box((0,(y0+y1)/2,z-.06),(2*X-.02,y1-y0-.02,.04),None,0,'dark'); xs=np.linspace(-X,X,14); m=len(xs)
    def wall(P0,P1,un):
        P0,P1=np.array(P0,float),np.array(P1,float); L=np.linalg.norm(P1-P0); u=(P1-P0)/L; n=max(int(round(L/3.0)),1)
        for i in range(n):
            a,b=P0+u*L*i/n,P0+u*L*(i+1)/n; p=(a+b)/2; zg=min(G(*a),G(*b),G(*p))-.35; f=Fr((*p,0),(*un,0)); hh=z-.04-zg; bx(K,f,(0,-.14,zg+hh/2),(L/n-.012,.28,hh),.012,'conc'); [K.lathe(f.p(du,.0005,zz),f.un,[(.001,.018),(-.010,.016),(-.012,0)],14,'dark') for du in(-.75,.75) for zz in np.arange(z-.55,zg+.4,-1.1)]
            K.cyl(f.p(L/n/2-.4,.05,zg+.62+.25),f.p(L/n/2-.4,-.05,zg+.64+.25),.028,14,m='dark') if i%2 else None
        f=Fr((*((P0+P1)/2),0),(*un,0)); bx(K,f,(0,-.13,z-.005),(L+.04,.36,.075),.010,'conc')
    wall((-X,y1),(X,y1),(0,1)); wall((X,y0+2.6),(X,y1),(1,0)); wall((-X,y0+2.6),(-X,y1),(-1,0))
    f=Fr((0,y1-.10,z+.03),(0,1,0)); 
    for a,b in((-X+.05,SX[0]-.05),(SX[1]+.05,X-.05)): n=max(int(round((b-a)/1.5)),1); q=(-1 if f.ux[0]<0 else 1); u=sorted((a*q,b*q)); rail_glass(K,f,u[0],u[1],0,.0,1.05,n)
    for s in(-1,1): fs=Fr((s*(X-.10),0,z+.03),(s,0,0)); q=1 if fs.ux[1]>0 else -1; u=sorted((q*(y0+2.7),q*(y1-.1))); rail_glass(K,fs,u[0],u[1],0,.0,1.05,3)
    # steps down to the lawn
    x0,x1=SX; k=0; zz=z
    while zz-G((x0+x1)/2,y1+.33*(k+1))>.10 and k<18: k+=1; zz-=.165; K.box(((x0+x1)/2,y1+.33*(k-.5)+.01,zz-.20),(x1-x0-.02,.355,.44),None,.010,'conc')
    for s,x in((-1,x0),(1,x1)):
        L=k*.33; P=[np.array([x-s*.0,y1-.1,z+1.0]),np.array([x,y1+.05,z+1.0]),np.array([x,y1+L+.05,zz+1.0]),np.array([x,y1+L+.25,zz+1.0])]; K.tube(bend(np.array(P),.08,5),.021,16,m='chrome'); [K.cyl((x,y1+q,z-.165*q/.33-.10),(x,y1+q,z-.165*q/.33+.98),.018,14,m='chrome') for q in np.linspace(.15,L-.1,4)]; K.box((x+s*.06,y1+L/2,z-.42*0-.165*L/.33/2-.16),(.12,L*1.0,.30),np.eye(3)@rot('u',-math.atan(.5)),.01,'conc')
    # troughs of dark metal with grasses and lavender between the tables
    for x,y,l in((-15.5,12.55,2.4),(-6.2,12.55,2.4),(3.1,12.55,2.4),(17.3,12.55,2.4)):
        K.box((x,y,z+.27),(l,.46,.50),None,.008,'metal'); K.box((x,y,z+.505),(l-.06,.40,.03),None,0,'soil')
        for i in range(150):
            p=np.array([x+g.uniform(-l/2+.08,l/2-.08),y+g.uniform(-.17,.17),z+.51]); a=g.uniform(0,6.28); h=g.uniform(.25,.62); b=g.uniform(.04,.26); q=np.linspace(0,1,6)[:,None]; C=p+np.array([math.cos(a),math.sin(a),0])*b*q**1.8+np.array([0,0,1.])*h*q*(1-.18*q*b/.26); w=np.array([-math.sin(a),math.cos(a),0])*.0035*(1-q**2*.9); V=np.concatenate([C-w,C+w]); j=np.arange(5); K.add(V,np.stack([j,j+1,6+j+1,6+j],1),'leaf',float(g.uniform(.3,.95)))
            if i%4==0: K.lathe(C[-1],C[-1]-C[-2],[(0,.002),(.010,.006),(.050,.006),(.070,0)],6,'petal2',.3)
    fin(c,'terrace',K)
def set_(c):
    """a table with four chairs. Zero: the floor below its middle"""
    seed(8); K=HK(); f=Fr((0,0,-.02),(0,-1,0)); table(K,f,0,0,.42,.74); [chair(K,f,.82*math.sin(a),.82*math.cos(a),-a+e) for a,e in((.1,.1),(1.65,-.12),(3.2,.05),(4.75,.2))]
    K.lathe((.10,.06,.7285+.02),(0,0,1),[(0,0),(0,.030),(.05,.033),(.055,.030),(.05,.027),(.006,.026)],20,'glass'); K.lathe((-.1,-.05,.748),(0,0,1),[(0,0),(0,.045),(.022,.055),(.026,.053),(.004,.042),(.004,0)],24,'china'); fin(c,'set',K); card(c,'menu',(.05,-.24,.7495),(.105,.05,.0),(-.07*.6,.15*.6,.10),MAT['pic'],uv=cards()['menu'],n=(2,2))
def dining(c):
    """a table of the hall with four chairs, laid for nobody. Zero: the floor below its middle"""
    g=seed(18); K=HK(); f=Fr((0,0,-.02),(0,-1,0)); p=np.array([0,0,0.]); K.lathe(p,(0,0,1),[(0,0),(0,.27),(.010,.275),(.020,.26),(.030,.05),(.06,.035),(.70,.035),(.715,.20),(.724,.20)],40,'metal'); K.lathe(p+[0,0,.724],(0,0,1),[(0,0),(0,.43),(.006,.44),(.026,.44),(.032,.434),(.032,0)],64,'oak'); [chair(K,f,.80*math.sin(a),.80*math.cos(a),-a+e,'leath') for a,e in((.8,.05),(2.35,-.08),(3.95,.04),(5.5,-.05))]
    K.lathe((.02,.03,.756),(0,0,1),[(0,0),(0,.026),(.004,.030),(.06,.022),(.105,.013),(.150,.014),(.152,.012),(.105,.010),(.06,.019),(.006,.026)],24,'china'); K.tube(spl(np.array([[.02,.03,.80],[.022,.03,.92],[.035,.022,1.03]]),9),.0016,5,m='stem')
    from st_houses_room import blossom
    blossom(K,np.array([.035,.022,1.03]),np.array([.3,-.2,1.]),'daisy',g); [K.lathe((.26*math.cos(a),.26*math.sin(a),.756),(0,0,1),[(0,0),(0,.05),(.004,.052),(.010,.092),(.012,.093),(.011,.088),(.005,.05),(.005,0)],40,'china') for a in(-.77,.80,2.4,3.95)]; fin(c,'dining',K)
def parasol(open_):
    def fn(c):
        seed(9); K=HK(); K.lathe((0,0,0),(0,0,1),[(0,0),(0,.30),(.05,.30),(.07,.27),(.075,.045),(.22,.045),(.23,.034),(.24,.026)],36,'conc'); K.cyl((0,0,.2),(0,0,2.62),.024,18,m='larch'); K.lathe((0,0,2.60),(0,0,1),[(0,.030),(.05,.030),(.075,.018),(.11,.014),(.125,0)],16,'shine'); n=8; 
        if open_:
            r=1.55; a=np.arange(n+1)*2*np.pi/n; m=7; q=np.linspace(0,1,9)
            for i in range(n):
                X=np.zeros((9,m,3)); 
                for j,t in enumerate(np.linspace(0,1,m)): e=np.array([math.cos(a[i]),math.sin(a[i])])*(1-t)+np.array([math.cos(a[i+1]),math.sin(a[i+1])])*t; sg=1-4*t*(1-t); X[:,j,:2]=np.outer(q*r,e)*(1-.03*(1-sg)*q[:,None]); X[:,j,2]=2.62-.62*q**1.12-.035*(1-sg)*q
                gr(K,X,'curt',.5,True); gr(K,X-[0,0,.0015],'curt',.5); V=np.stack([X[-1],X[-1]-[0,0,.17]]); V[1,:,2]-=.012*np.sin(np.linspace(0,np.pi*2,m)); gr(K,V,'curt',.5); gr(K,V*[.999,.999,1],'curt',.5,True)
                d=np.array([math.cos(a[i]),math.sin(a[i])]); K.tube(np.array([[*(d*r*t),2.605-.62*t**1.12-.012] for t in np.linspace(.02,1,9)]),.007,6,m='larch'); K.cyl((*(d*.03),1.95),(*(d*r*.5),2.605-.62*.5**1.12-.02),.006,6,m='larch')
            K.lathe((0,0,1.90),(0,0,1),[(0,.026),(.0,.045),(.07,.045),(.07,.026)],18,'larch')
        else:
            z=np.linspace(0,1,20); a=np.linspace(0,2*np.pi,65); X=np.array([[((.045+.085*np.sin(np.clip(t*1.15,0,1)*np.pi*.75))*(1+.28*np.cos(8*b+t*.6))*math.cos(b),(.045+.085*np.sin(np.clip(t*1.15,0,1)*np.pi*.75))*(1+.28*np.cos(8*b+t*.6))*math.sin(b),2.60-1.45*t) for b in a] for t in z]); gr(K,X,'curt',.5,True); K.tube(np.array([[.125*math.cos(b),.125*math.sin(b),1.72+.01*math.sin(b)] for b in np.linspace(0,2*np.pi,25)[:-1]]),.012,6,m='curt',close=True)
        fin(c,'parasol',K)
    return fn
def forecourt(c):
    """before the entrance: planters, bollard lamps, flag masts, bicycle stand, sign with an arrow at the road side"""
    g=seed(10); K=HK(); G=lambda x,y:float(ground('hotel',x,y))
    for x in(-3.6,3.6):
        z=G(x,OY0-1.6); K.box((x,OY0-1.6,z+.33),(.80,.80,.68),None,.010,'metal'); K.box((x,OY0-1.6,z+.655),(.72,.72,.03),None,0,'soil'); n=2600; d=g.normal(0,1,(n,3)); d/=np.linalg.norm(d,axis=1)[:,None]; p=np.array([x,OY0-1.6,z+1.10])+d*.44*g.uniform(.93,1.02,(n,1)); u=np.cross(d+g.normal(0,.5,(n,3)),g.normal(0,1,(n,3))); u/=np.linalg.norm(u,axis=1)[:,None]; w=np.cross(d,u); s=g.uniform(.009,.015,(n,1)); V=np.stack([p-u*s*1.4,p+w*s,p+u*s*1.4,p-w*s],1).reshape(-1,3); i=np.arange(n)[:,None]*4; K.add(V,i+np.arange(4)[None],'leaf',np.repeat(g.uniform(.05,.45,n),4)); a=np.linspace(0,np.pi,13); K.lathe((x,OY0-1.6,z+1.10),(0,0,1),[(-.40*math.cos(q),.40*math.sin(q)) for q in a],24,'dgreen'); K.cyl((x,OY0-1.6,z+.65),(x,OY0-1.6,z+.80),.022,10,m='oldwood')
    for x,y in((-9.,-8.3),(-14.,-8.3),(9.,-8.3),(14.,-8.3),(19.,-8.4)): z=G(x,y); K.box((x,y,z+.36),(.13,.13,.78),None,.006,'metal'); K.box((x,y,z+.80),(.13,.13,.06),None,.004,'metal'); K.box((x,y,z+.755),(.11,.11,.035),None,0,'opal2')
    for i,x in enumerate((-17.5,-16.2,-14.9)):
        y=-9.6; z=G(x,y); K.lathe((x,y,z-.2),(0,0,1),[(0,.16),(.23,.16),(.24,.06),(.26,.050),(3.,.044),(7.6,.028),(7.62,.045),(7.70,.045),(7.74,0)],20,'white2'); n,m=25,17; s,t=np.meshgrid(np.linspace(0,1,n),np.linspace(0,1,m)); W_,H_=1.25,2.4; X=np.stack([x+.05+s*W_*(.80-.10*t)+.02*np.sin(t*5),y+.13*np.sin(s*7+t*2.4+i*1.7)*s,z+7.35-t*H_-.30*s*s-.05*np.sin(s*5+i)],-1); mm=('redp','white3','bluep')[i]; gr(K,X,mm,.5); gr(K,X,mm,.5,True)
    x,y=20.3,-10.2; z=G(x,y); [K.box((x+s*.62,y,z+.85),(.07,.07,2.1),None,.004,'metal') for s in(-1,1)]; f=Fr((x,y-.0,z),(math.sin(.9),-math.cos(.9),0)) if 0 else Fr((x,y-.04,z),(0,-1,0)); bx(K,f,(0,.01,1.45),(1.36,.045,.62),.006,'metal'); words(K,f,'HOTEL',.105,0,1.56,.034,'white2',space=1.1); words(K,f,'GRAUHOLZ',.145,0,1.30,.034,'white2',space=1.06); fb=Fr((x,y+.04,z),(0,1,0)); words(K,fb,'GRAUHOLZ',.145,0,1.36,.0135,'white2',space=1.06)
    for i in range(5): x=6.2+i*.75; z=G(x,-7.9); K.tube(bend(np.array([[x,-7.55,z-.1],[x,-7.55,z+.80],[x,-8.15,z+.80],[x,-8.15,z-.1]]),.10,6),.021,14,m='chrome')
    fin(c,'forecourt',K)
def drive(c):
    """the way from the quay road: gravel on the slope, the same material as the ground of the valley"""
    P=np.array([[17.,-7.2],[22.,-9.2],[28.,-12.4],[34.,-15.4],[39.,-17.6],[41.6,-18.6]]); t=np.linspace(0,1,70); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; C=np.stack([np.interp(t*d[-1],d,P[:,i]) for i in(0,1)],1)
    for _ in range(40): C[1:-1]=(C[:-2]+2*C[1:-1]+C[2:])/4
    T=np.gradient(C,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; N=np.stack([-T[:,1],T[:,0]],1); s=np.linspace(-1,1,17); w=1.75; e=np.array([ .02*math.sin(k*.7)+.09*math.sin(k*.23) for k in range(70)]); X=C[:,None]+N[:,None]*(s[None,:,None]*(w+e[:,None,None])); z=ground('hotel',X[...,0],X[...,1]); zs=z.copy()
    for _ in range(3): zs[1:-1]=(zs[:-2]+2*zs[1:-1]+zs[2:])/4
    zz=np.maximum(z,zs)+.030*(1-np.abs(s)**6)[None]-.012*(np.abs(s)>.999); V=np.concatenate([X,zz[...,None]],-1).reshape(-1,3); i=np.arange(69*16); r,q=divmod(i,16); gm=bpy.data.materials.get('ground_game') or borrow('game','ground_game'); ed=np.broadcast_to(np.clip((1-np.abs(s))/.18,0,1),(70,17)).ravel(); o=mesh('drive',V,np.stack([r*17+q,r*17+q+1,(r+1)*17+q+1,(r+1)*17+q],1)[:,::-1],mat=gm,coll=c,attrs=dict(gravel=.35+.65*ed,mead=(1-ed)*.65,path=0*ed)); o.data.shade_smooth()
    float(o.data.polygons[0].normal[2])<0 and o.data.flip_normals()
JOBS=dict(hotel_lake_a=bay_lake(0),hotel_lake_b=bay_lake(1),hotel_lake_c=bay_lake(2),hotel_land_a=bay_land(0),hotel_land_b=bay_land(1),hotel_end=ends,hotel_ground=ground_,hotel_top=top_,hotel_sign=sign,hotel_terrace=terrace,hotel_set=set_,hotel_dining=dining,hotel_parasol=parasol(True),hotel_parasol_shut=parasol(False),hotel_forecourt=forecourt,hotel_drive=drive)
