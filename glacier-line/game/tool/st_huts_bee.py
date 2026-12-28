"""the bee house: a wooden house on stones, the fronts of twelve hives in twelve paints with a sign each so that every people finds home, landing boards with bees on them; table with honey, tools, boxes, meadow"""
from st_huts_kit import *
def bee_(K,p,a,g,s=1.):
    p=np.asarray(p,float); d=np.array([math.cos(a),math.sin(a),0]); K.lathe(p+[0,0,.0032]-d*.0068*s,d,[(0,0),(.002*s,.0022*s),(.0048*s,.0027*s),(.0075*s,.0012*s)],7,'honeyg'); K.lathe(p+[0,0,.0034],d,[(0,.0010),(.0014,.0024*s),(.0034,.0022*s),(.0042,.0011),(.0048,.0017*s),(.0066,.0012),(.0068,0)],7,'black')
def sign(K,f,u,z,k,m):
    s=.052; q=np.linspace(0,2*np.pi,25)[:-1]; P={0:np.stack([s*np.cos(q),s*np.sin(q)],1),1:np.array([(-s,-s),(s,-s),(s,s),(-s,s)])*.86,2:np.array([(-s*1.1,-s*.8),(s*1.1,-s*.8),(0,s*1.05)]),3:np.array([(0,-s*1.2),(s*1.2,0),(0,s*1.2),(-s*1.2,0)]),4:np.array([(-s*1.2,-s*.35),(s*1.2,-s*.35),(s*1.2,s*.35),(-s*1.2,s*.35)]),5:np.stack([(s*(.62+.42*(np.arange(12)%2==0)))*np.cos(np.arange(12)*np.pi/6),(s*(.62+.42*(np.arange(12)%2==0)))*np.sin(np.arange(12)*np.pi/6)],1)}[k%6]; plate(K,f,P+[u,z],.0125,.0150,m,.0006)
def house_(c):
    g=house.g; K=HK(); x0,x1,y0,y1=BX0,BX1,BY0,BY1; xm,ym=(x0+x1)/2,(y0+y1)/2; hx,hy=(x1-x0)/2,(y1-y0)/2; t=math.tan(BP); zr=BE+hy*t; S=Fr((xm,y0,0),S_); N=Fr((xm,y1,0),N_); E=Fr((x1,ym,0),E_); W=Fr((x0,ym,0),W_); z0=.32; gab=lambda u:zr-abs(u)*t-.03
    for x in(x0+.18,xm-1.0,xm+1.0,x1-.18):                                              # it stands on field stones, air passes below
        for y in(y0+.16,y1-.16): zg=G('bee',x,y); boulder(K,(x,y,zg+.06),(.24,.21,.22),g,'mossy',n=30,rough=.10); K.box((x,y,.225),(.30,.30,.03),None,.006,'slate')
    for y in(y0+.12,ym,y1-.12): K.box((xm,y,.30),(x1-x0+.06,.16,.15),None,.010,'oldwood')
    K.box((xm,ym,.395),(x1-x0-.02,y1-y0-.02,.04),None,0,'oldwood')
    n=6; pw=(x1-x0-.62)/n; hw,hh=pw-.115,.47; rows=(.60,1.30); H=[]
    for r in rows:
        for i in range(n): u=-(x1-x0)/2+.31+(i+.5)*pw; H.append((u,r))
    boards(K,S,-hx-.01,hx+.01,.40,lambda u:BE+.02,[(u-hw/2,u+hw/2,z,z+hh) for u,z in H],'sunburnt',(.13,.20),.024,0.,False,.004)
    boards(K,N,-hx-.01,hx+.01,.40,lambda u:BE+.02,[],'oldwood',(.14,.22),.024,0.,True,.004); dw,dh=.80,1.72; boards(K,E,-hy-.02,hy+.02,.40,gab,[(-dw/2,dw/2,.40,.42+dh)],'sunburnt',(.13,.20),.024,0.,True,.004); boards(K,W,-hy-.02,hy+.02,.40,gab,[(-.30,.30,1.15,1.75)],'oldwood',(.13,.20),.024,0.,True,.004)
    for f,h_ in((S,hx),(N,hx),(E,hy),(W,hy)): sheet(K,f,R4(-h_+.03,h_-.03,.36,BE),[],'dark',o=-.05,h=.6)
    for f in(E,W): bx(K,f,(0,.036,BE-.02),(2*hy+.06,.03,.12),.005,'oldwood'); [bx(K,f,(s*(hy+.010),.040,(BE+.4)/2),(.10,.032,BE-.4),.004,'oldwood') for s in(-1,1)]
    window(K,W.at(0,1.15,.028),.52,.60,1,2,.07,None,False)
    cols=['hive0','hive1','hive2','hive3','hive4','hive5','hive4','hive2','hive5','hive0','hive3','hive1']; sg=['whitew','whitew','hive4','hive1','hive0','hive4','hive1','hive0','hive1','hive4','hive4','hive4']
    for k,((u,z),m) in enumerate(zip(H,cols)):
        f=S.at(u,z,-.010); zz=0; hs=[.150,.165,.155]
        for j,h in enumerate(hs): bx(K,f,(0,g.normal(0,.0008),zz+h/2),(hw-.006,.022,h-.003),.002,m); zz+=h
        for s in(-1,1): bx(K,f,(s*(hw/2+.022),.030,hh/2),(.050,.034,hh+.10),.004,'sunburnt')
        bx(K,f,(0,.040,hh+.030),(hw+.10,.060,.028),.004,'sunburnt',tilt=rot('u',-.16)); bx(K,f,(0,.0108,.030),(.34,.004,.016),.0006,'dark'); [bx(K,f,(s*.205,.016,.034),(.075,.010,.034),.002,'zinc') for s in(-1,1)]
        bx(K,f,(0,.078,.004),(hw-.04,.145,.018),.003,m,tilt=rot('u',.22)); [prism(K,f,[(.012,-.075),(.012,-.010),(.125,-.034)],'u',(s*(hw/2-.10),0,0),.018,'sunburnt') for s in(-1,1)]; sign(K,f,0.,.305,k,sg[k]); K.lathe(f.p(hw/2-.055,.011,hh/2+.02),f.un,[(0,.011),(.006,.010),(.010,.013),(.020,.011),(.022,0)],14,'larch')
        for _ in range(int(g.integers(4,13))): q=f.p(g.normal(0,.10),g.uniform(.02,.135),0); q[2]=z+.0145-.22*((S.p(0,0,0)[1]-.0-q[1])-.068); bee_(K,q,g.uniform(0,6.3),g)
    for r in(rows[0]-.115,rows[1]-.125,rows[1]+hh+.12): bx(K,S,(0,.036,r),(x1-x0+.02,.030,.085),.005,'oldwood')
    f=E.at(0,.42); nb=5; w=(dw-.02)/nb; [bx(K,f,(-dw/2+.01+w*(i+.5),.000,dh/2),(w-.004,.026,dh-.012),.003,'hive2') for i in range(nb)]; [bx(K,f,(0,.024,z),(dw-.10,.022,.10),.003,'hive2') for z in(.26,dh-.28)]; bx(K,f,(0,.024,dh/2),(.10,.022,1.32),.003,'hive2',tilt=rot('o',-.42)); [bx(K,f,(-dw/2+.20,.037,z),(.34,.005,.032),.001,'iron') for z in(.26,dh-.28)]; K.lathe(f.p(dw/2-.10,.014,.90),f.un,[(0,.026),(.004,.026),(.006,.010),(.030,.010),(.034,.024),(.050,.022),(.054,0)],20,'iron'); [bx(K,f,(s*(dw/2+.045),.040,dh/2),(.085,.030,dh+.02),.004,'oldwood') for s in(-1,1)]; bx(K,f,(0,.040,dh+.055),(dw+.18,.030,.09),.004,'oldwood')
    K.box((x1+.42,ym,.19),(.44,.95,.05),None,.010,'oldwood'); [K.box((x1+.42,ym+s*.36,.08),(.40,.07,.20),None,.006,'oldwood') for s in(-1,1)]
    gable(K,-ym,x0-.42,x1+.42,BE,hy,BP,.64,'shingle',ex=.14,ln=.40,M=ALONGX(),purl=(0.,),raf=.72)
    p=E.at(-.78,0.); K.tube(bend(p.pts([(0,.03,1.62),(0,.09,1.60),(0,.105,1.65)]),.02,4),.005,8,m='iron'); q=p.p(0,.095,1.56); d=np.linspace(0,np.pi/2,12); K.lathe(q,(.96,0,.28),[(0,.185),(.004,.190),(.010,.172),(.012,.100)]+[(.012+.105*math.sin(a),.098*math.cos(a)**.45+.0001) for a in d[1:]],40,'straw2')   # hat with veil
    a=np.linspace(0,2*np.pi,41); X=np.array([np.stack([q[0]+.02+(.060+.03*(1-h))*np.cos(a)*(1+.10*np.sin(5*a)),q[1]+(.17-.05*h)*np.sin(a)*(1+.08*np.sin(7*a)),np.full(41,q[2]-.05-.42*h)],1) for h in np.linspace(0,1,9)]); X[...,0]=np.maximum(X[...,0],x1+.035); gr(K,X,'canvasg',.8)
    fin(c,'house',K,40)
def yard_(c):
    g=house.g; K=HK(); Gz=lambda x,y:G('bee',x,y)
    # the table: honey of this year, a cloth, the box for the money
    tx,ty=BTX,BTY; zt=.76; K.box((tx,ty,zt-.016),(1.25,.66,.032),None,.005,'paleo'); [K.box((tx+a*.55,ty+b*.26,zt/2-.02),(.055,.055,zt-.02),None,.005,'oldwood') for a in(-1,1) for b in(-1,1)]; [K.box((tx,ty+b*.26,zt-.08),(1.06,.022,.09),None,.003,'oldwood') for b in(-1,1)]; [K.box((tx+a*.55,ty,zt-.08),(.022,.48,.09),None,.003,'oldwood') for a in(-1,1)]
    J=[]
    for i,(u,v) in enumerate([(-.42,.17),(-.31,.18),(-.20,.165),(-.09,.18),(-.37,.06),(-.255,.055),(-.145,.065)]+[(-.31,.12),(-.20,.115)]):
        z=zt+(.112 if i>6 else 0); p=(tx+u,ty+v,z); r=.039; K.lathe(p,(0,0,1),[(0,0),(0,r-.004),(.004,r),(.082,r),(.092,r-.006),(.097,r-.007),(.110,r-.007)],36,'glass'); K.lathe(p,(0,0,1),[(.003,0),(.003,r-.005),(.006,r-.0022),(.081,r-.0022),(.084,0)],32,'honeyg' if i%4 else 'wax'); K.lathe(p,(0,0,1),[(.0965,r-.004),(.0965,r-.0035),(.112,r-.0035),(.1135,r-.005),(.1125,0)],36,'gold' if i%3 else 'whitew'); J.append(p)
    K.box((tx+.36,ty+.12,zt+.045),(.17,.12,.09),None,.003,'hive4'); K.box((tx+.36,ty+.12,zt+.092),(.176,.126,.008),None,.002,'hive4'); K.box((tx+.36,ty+.12,zt+.0965),(.045,.005,.0012),None,0,'dark')
    K.box((tx+.20,ty-.17,zt+.006),(.30,.20,.012),None,.004,'larch'); X=np.array([[(tx+.20+u,ty-.17+v,zt+.012+h) for u in np.linspace(-.10,.10,24)] for v,h in((-.052,0.),(-.054,.020),(.052,.020),(.050,0.))]); gr(K,X,'comb',.4); K.lathe((tx+.02,ty-.18,zt),(0,0,1),[(0,0),(0,.05),(.005,.055),(.045,.07),(.048,.068),(.012,.05),(.010,0)],32,'china'); K.cyl((tx+.03,ty-.17,zt+.02),(tx+.12,ty-.10,zt+.12),.0045,10,m='larch'); [K.lathe(np.array([tx+.03,ty-.17,zt+.02])+np.array([.09,.07,.10])*q,(.09,.07,.10),[(0,.004),(.001,.013),(.004,.013),(.005,.004)],14,'larch') for q in(.0,.07,.14,.21)]
    fin(c,'table',K,40)
    for i,(x,y,z) in enumerate(J):
        if i in(0,1,7): continue
        w=.058; card(c,'jar%d'%i,(x-w/2,y-.0405,z+.018),(w,0,0),(0,0,w*.62),MAT['hu_pic'],uv=cards('honey'),n=(7,2),bend=0.) if 0 else picc(c,'jar%d'%i,'honey',(x-w/2,y-.0402,z+.020),(w,0,0),(0,0,w*.58),n=(2,2))
    K=HK()
    def zarge(x,y,z,a,m,w=.52,d=.42,h=.235,lid=False):
        R=rot('z',a); P=lambda u,v,q:np.array([x,y,z+q])+R@[u,v,0]
        for s in(-1,1): K.box(P(0,s*(d/2-.011),h/2),(w,.022,h-.004),R,.002,m); K.box(P(s*(w/2-.011),0,h/2),(.022,d-.044,h-.004),R,.002,m); K.box(P(s*(w/2+.002),0,h*.66),(.012,.11,.030),R,.004,m); K.box(P(s*(w/2+.0005),0,h*.66-.018),(.004,.09,.018),R,.001,'dark')
        if lid: K.box(P(0,0,h+.012),(w+.05,d+.05,.026),R,.004,'zinc')
        else: [K.box(P(u,0,h-.022),(.026,d-.052,.020),R,.002,'larch') for u in np.linspace(-w/2+.05,w/2-.05,10)]; K.box(P(0,0,h-.05),(w-.05,d-.05,.004),R,0,'comb')
    x,y=-3.75,2.85; zg=Gz(x,y); [K.box((x,y+s*.16,zg+.035),(.56,.07,.07),None,.005,'oldwood') for s in(-1,1)]; [zarge(x+g.normal(0,.006),y+g.normal(0,.006),zg+.07+.236*i,g.normal(0,.03),('larch','hive4','larch','sunburnt')[i],lid=i==3) for i in range(4)]
    x,y=-3.80,2.15; zg=Gz(x,y); zarge(x,y,zg+.01,.35,'larch'); 
    x,y=x-.0,3.55; zg=Gz(x,y); [zarge(x+g.normal(0,.01),y+.12,zg+.01+.236*i,g.normal(0,.04),('sunburnt','larch')[i]) for i in range(2)]
    # smoker on the box, brush, hive tool
    x,y,zb=-3.60,2.22,Gz(-3.8,2.15)+.245; K.lathe((x,y,zb),(0,0,1),[(0,0),(0,.050),(.004,.052),(.17,.052),(.172,.055),(.178,.055),(.180,.052),(.215,.036),(.235,.018)],36,'tin'); d=np.array([.55,-.55,.62]); d/=np.linalg.norm(d); K.lathe(np.array([x,y,zb+.205]),d,[(0,.028),(.05,.017),(.085,.011),(.0855,.009),(.05,.012)],24,'tin'); R=rot('z',.7); q=np.array([x,y,zb+.10])+R@[-.105,0,0]; [K.box(q+R@[u,0,0],(.008,.10,.17),R,.002,'larch') for u in(-.045,.035)]; [K.box(q+R@[-.030+i*.0165,0,0],(.012,.088-.012*(i%2),.155-.012*(i%2)),R,.004,'leath') for i in range(4)]
    K.box((-3.98,2.10,zb+.004),(.20,.030,.005),rot('z',.5),.001,'rust'); K.box((-3.93,2.02,zb+.012),(.17,.020,.018),rot('z',-.4),.004,'larch'); [K.cyl((-3.93+u*.92+.002,2.02-u*.39,zb+.012),(-3.93+u*.92-.024,2.02-u*.39-.058,zb+.010+g.normal(0,.003)),.0011,4,m='bristle' if 0 else 'straw2') for u in np.linspace(-.02,.085,30)]
    # drinking place for the bees: a stone basin with pebbles
    x,y=-2.2,-3.3; zg=Gz(x,y); K.lathe((x,y,zg-.06),(0,0,1),[(0,0),(0,.30),(.05,.335),(.21,.34),(.225,.325),(.225,.265),(.21,.25),(.13,.20),(.12,0)],40,'step'); K.lathe((x,y,zg-.06),(0,0,1),[(.185,.2415),(.185,0)],32,'waterq' if 0 else 'glass'); [boulder(K,(x+g.uniform(-.15,.15),y+g.uniform(-.15,.15),zg+.085),(.04,.035,.045),g,'mossy',n=12) for _ in range(9)]; [bee_(K,(x+.29*math.cos(a),y+.29*math.sin(a),zg+.165),a+3,g) for a in(.4,1.9,2.2,4.0)]
    f_=[(-4.6,-2.6),(-4.6,1.2)]; 
    fin(c,'things',K,40); scan(c,'wooden_stool_01',(tx+.95,ty+.10,Gz(tx+.95,ty)),turn=20.); scan(c,'wooden_bucket_01',(-3.55,1.45,Gz(-3.55,1.45)-.01),turn=70.); scan(c,'wooden_crate_01',(3.35,2.65,Gz(3.35,2.65)),turn=8.,size=.9)
def flowers(kind):
    def f(c):
        """a patch of the meadow in flower, half a metre; is set down many times"""
        g=house.g; K=HK(); cols=[('daisy','petal'),('petal2','daisy'),('yellowc','whitew')][kind]
        for i in range(30):
            q=.42*math.sqrt(g.random()); t=g.uniform(0,6.28); x,y=q*math.cos(t),q*math.sin(t); h=g.uniform(.20,.46); l=g.normal(0,.05,2); K.tube(np.array([(x,y,-.02),(x+l[0]*.3,y+l[1]*.3,h*.5),(x+l[0],y+l[1],h)]),np.array([.0022,.0018,.0013]),5,m='stem'); p=np.array([x+l[0],y+l[1],h]); m=cols[int(g.random()<.4)]; d=np.array([g.normal(0,.35),g.normal(0,.35),1.]); d/=np.linalg.norm(d); a=np.cross(d,[1.,0,0]); a/=np.linalg.norm(a); b=np.cross(d,a); R_=g.uniform(.011,.019); n=11 if kind!=1 else 7
            for k in range(n): w=2*np.pi*k/n+g.normal(0,.06); e=a*math.cos(w)+b*math.sin(w); s=np.cross(d,e); K.add([p+e*R_*.25-s*R_*.08,p+e*R_*.25+s*R_*.08,p+e*R_*.8+s*R_*.24+d*R_*.10,p+e*R_*1.08+d*R_*.02,p+e*R_*.8-s*R_*.24+d*R_*.10],[[0,1,2,4],[4,2,3,3]],m)
            K.lathe(p-d*.001,d,[(0,R_*.30),(R_*.18,R_*.26),(R_*.26,0)],10,'gold' if 0 else 'straw2')
            for _ in range(2): z=g.uniform(.15,.7)*h; w=g.uniform(0,6.28); e=np.array([math.cos(w),math.sin(w),.55]); s=np.array([-math.sin(w),math.cos(w),0]); q0=np.array([x+l[0]*z/h*.6,y+l[1]*z/h*.6,z]); L=g.uniform(.03,.06); K.add([q0,q0+e*L*.5+s*L*.12,q0+e*L,q0+e*L*.5-s*L*.12],[[0,1,2,3]],'leaf')
        fin(c,'flowers',K); scan(c,('grass_medium_02','grass_medium_02','grass_medium_02')[kind],(0,0,-.01),turn=70.*kind,only=('_c$','_a$','_d$')[kind],size=1.3); scan(c,'grass_medium_02',(.2,-.15,-.01),turn=200.,only='_e$',size=1.3); scan(c,'grass_medium_02',(-.22,.12,-.01),turn=20.,only='_e$',size=1.2)
    return f
JOBS=dict(hut_bee_house=house_,hut_bee_yard=yard_,hut_flower_0=flowers(0),hut_flower_1=flowers(1),hut_flower_2=flowers(2))
