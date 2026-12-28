"""furniture and equipment of the station: the plan of the tunnel, lending list, clocks and their hands, benches, luggage cart, bell, lamps, signs, timetables, coffee table, flowers
Models that hang on a wall look along +y, away from the wall. Models that belong to one place only are built in the frame of the station"""
from st_station_kit import *; from st_station_house import inner,IU,CTR,PRIV,fr
PIC={}
def pic(n):
    if n not in PIC: PIC[n]=picture('st_pic_'+n,n)
    return PIC[n]
def own(n,mk):
    if n not in MAT: hi.setdefault(n,max(hi.values())+1); NAME[hi[n]]=n; MAT[n]=mk()
    return n
def side(x=0.): return Fr((x,0,0),(-1.,0,0))                                          # frame across the x axis: u = y
FRONT=Fr((0,0,0),(0,1.,0))                                                            # looks along +y; u = x, so the viewer's left is +x
def bar(K,f,P,w,t,m='iron',o=0.,b=.002,a=None):
    """a flat bar along a line (u,z) in the plane of a frame: w wide across the plane, t thick"""
    P=np.asarray(P,float); d=np.gradient(P,axis=0); d/=np.linalg.norm(d,axis=1,keepdims=True); nn=np.stack([-d[:,1],d[:,0]],1); h,k=w/2,t/2; b=min(b,h*.9,k*.9); S=np.array([(-h+b,-k),(h-b,-k),(h,-k+b),(h,k-b),(h-b,k),(-h+b,k),(-h,k-b),(-h,-k+b)]); n=len(P); V=np.zeros((n,8,3)); V[...,0]=P[:,None,0]+nn[:,None,0]*S[None,:,1]; V[...,2]=P[:,None,1]+nn[:,None,1]*S[None,:,1]; V[...,1]=o+S[None,:,0]; i=np.arange((n-1)*8); r,c=divmod(i,8); e=(c+1)%8; j=np.arange(8); q=np.concatenate([np.stack([r*8+c,r*8+e,(r+1)*8+e,(r+1)*8+c],1),np.stack([(j+1)%8,j,np.full(8,n*8),np.full(8,n*8)],1),np.stack([(n-1)*8+j,(n-1)*8+(j+1)%8,np.full(8,n*8+1),np.full(8,n*8+1)],1)]); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; V=np.concatenate([V.reshape(-1,3),[[P[0,0],o,P[0,1]],[P[-1,0],o,P[-1,1]]]]); tc=np.concatenate([np.stack([np.repeat(s,8),np.tile(S[:,0],n),np.tile(S[:,1],n)],1),np.zeros((2,3))]); K.add(f.pts(V),q,m,a,tc=tc+[house.g.uniform(0,60),house.g.uniform(0,60),0])
def spiral(c,r0,r1,a0,a1,n=26): t=np.linspace(0,1,n); a=a0+(a1-a0)*t; r=r0+(r1-r0)*t; return np.c_[c[0]+r*np.cos(a),c[1]+r*np.sin(a)]
def quads2(K,f,P,o,m,a=.5):
    """flat pieces on a face, whatever way round their points are given; P (n,4,2)"""
    P=np.asarray(P,float); x,z=P[...,0],P[...,1]; A=(x*np.roll(z,-1,1)-np.roll(x,-1,1)*z).sum(1); P=np.where((A>0)[:,None,None],P[:,::-1],P); n=len(P); K.add(f.pts(np.c_[P[...,0].ravel(),np.full(n*4,o),P[...,1].ravel()]),np.arange(n*4).reshape(-1,4),m,a)
def ring(K,f,r0,r1,o,m,n=96): a=np.arange(n+1)*2*np.pi/n; e=np.c_[np.cos(a),np.sin(a)]; quads2(K,f,np.stack([e[:-1]*r0,e[:-1]*r1,e[1:]*r1,e[1:]*r0],1),o,m)
def pin(K,p,d,r=.0055,m='shine'): K.lathe(np.asarray(p,float),d,[(-.001,r*.9),(.0008,r),(.0024,r*.86),(.0037,r*.5),(.0041,0)],16,m)
# ---- the plan of the tunnel: nine sheets, seven is missing
PY,PZ=10.10,1.92; PW,PH=.84,.594; QX,QZ=.93,.69
def field(n): i,j=(n-1)%3,(n-1)//3; return (1-i)*QX,(1-j)*QZ                          # middle of a sheet in the frame of the board
def plan(c):
    seed(101); K=HK(); f=inner('W').at(IU('W',PY),PZ); w,h=3*QX+.045,3*QZ+.045; r=house.g; own('back_',lambda:plain('st_backing',(.255,.205,.130),.9,var=.22,scale=9.,bump=.12))
    for u in(-w/2-.012,w/2+.012): bx(K,f,(u,.030,0),(.030,.062,h+.05),.003,'oak')
    for z in(-h/2-.012,h/2+.012): bx(K,f,(0,.030,z),(w+.05,.062,.030),.003,'oak')
    bx(K,f,(0,.0585,0),(w-.01,.015,h-.01),0,'back_',.4); L=np.array([(-w/2-.030,-h/2-.030),(w/2+.030,-h/2-.030),(w/2+.030,h/2+.030),(-w/2-.030,h/2+.030)]); mold(K,f,L,[(0,.030),(0,.074),(.005,.084),(.014,.088),(.030,.088),(.038,.082),(.046,.080),(.053,.072),(.053,.060)],'oak')
    for z in(-QZ/2,QZ/2): bx(K,f,(0,.072,z),(w-.045,.014,.045),.0035,'oak')
    for u in(-QX/2,QX/2): [bx(K,f,(u,.0715,k*QZ),(.045,.013,QZ-.046),.0035,'oak') for k in(-1,0,1)]
    own('ink_',lambda:MAT['black'])
    for n in range(1,10):
        u,z=field(n); q=z-QZ/2 if n<7 else -h/2-.030+.022; o=.0792 if n<7 else .0882; bx(K,f,(u,o+.0006,q),(.058,.0014,.026),.0005,'shine'); words(K,f,str(n),.0155,u,q-.0078,o+.0015,'ink_'); [screw(K,f.p(u+d,o+.0008,q),f.un,.0022,'shine') for d in(-.0235,.0235)]
        P=f.p(u+PW/2,.0665,z-PH/2); cs=[f.p(u+a*(PW/2-.013),.0672,z+b*(PH/2-.013)) for a in(-1,1) for b in(-1,1)]
        if n!=7: card(c,'sheet_%d'%n,P,-f.ux*PW,(0,0,PH),pic('sheet_%d'%n),wave=.0011,n=(15,11),curl=.0016,seed_=n)
        else:
            fan(K,f,[(u-PW/2,z-PH/2),(u+PW/2,z-PH/2),(u+PW/2,z+PH/2),(u-PW/2,z+PH/2)],.0663,'pale'); m_=15; t=np.linspace(0,1,m_); T=np.c_[.074*(1-t)+r.normal(0,.0016,m_)*(t*(1-t)*4),-.055*t+r.normal(0,.0019,m_)*(t*(1-t)*4)]+np.outer(np.sin(t*np.pi),[-.012,.009]); V=np.vstack([[0,0],T]); q_=np.array([[0,i+1,i+2] for i in range(m_-1)]); lift=np.hypot(V[:,0],V[:,1])*.075; X=np.array([f.p(u+PW/2-x,.0669+l,z+PH/2+y) for (x,y),l in zip(V,lift)]); mesh('torn_corner',X,q_[:,::-1],mat=pic('sheet_8'),uv=np.c_[V[:,0]/PW,1+V[:,1]/PH],coll=c)      # a corner was left behind under its pin
        [pin(K,p,f.un) for p in cs]
    hz=h/2+.030; bx(K,f,(0,.045,hz+.085),(1.34,.050,.150),.006,'oak'); mold(K,f,np.array([(-.67,hz+.010),(.67,hz+.010),(.67,hz+.160),(-.67,hz+.160)]),[(0,.060),(0,.076),(.006,.082),(.014,.082),(.020,.073),(.020,.066)],'oak'); own('plate_',lambda:plain('st_plate',(.016,.055,.034),.66,spec=.30,var=.12,scale=14.)); bx(K,f,(0,.071,hz+.085),(1.30,.004,.110),.001,'plate_'); own('matt_',lambda:plain('st_matt_cream',(.56,.52,.40),.70,spec=.30,var=.08,scale=20.)); words(K,f,'TUNNEL I',.052,.27,hz+.059,.0735,'matt_',space=1.25); words(K,f,'1942',.052,-.42,hz+.059,.0735,'matt_',space=1.2)
    own('tube_',lambda:glow('st_tube',(1.,.84,.62),7.)); zc=hz+.300; oc=.40                                                                       # a lamp over the whole width
    for u in(-.62,.62): K.tube(f.pts(bend(np.array([(u,.045,hz+.150),(u,.060,zc+.045),(u,oc-.045,zc+.075),(u,oc,zc+.036)]),.07,7)),.0085,14,m='shine'); K.lathe(f.p(u,.045,hz+.150),(0,0,1),[(0,.020),(.006,.020),(.012,.011)],20,'shine')
    a=np.linspace(math.radians(-28),math.radians(196),17); 
    for rr,m,fl in((.046,'green',1),(.0445,'enamw',0)): X=np.array([[f.p(u,oc+rr*math.cos(b),zc+rr*math.sin(b)) for b in a] for u in np.linspace(-1.02,1.02,3)]); gr(K,X,m,.5,flip=not fl)
    for u in(-1.02,1.02): L_=[(oc+.046*math.cos(b),zc+.046*math.sin(b)) for b in a]; prism(K,f,L_,'u',(u,0,0),.003,'green',.5)
    K.cyl(f.p(-.99,oc,zc+.010),f.p(.99,oc,zc+.010),.0125,20,m='tube_'); [K.cyl(f.p(s*.985,oc,zc+.010),f.p(s*1.015,oc,zc+.010),.0145,20,m='tin') for s in(-1,1)]
    fin(c,'plan_board',K)
def lending(c):
    """the lending list on its board, right of the plan"""
    seed(103); K=HK(); f=inner('W').at(IU('W',12.10),1.80); bx(K,f,(0,.012,0),(.340,.008,.485),.003,'oak'); card(c,'lending_list',f.p(.1485,.0168,-.222),-f.ux*.297,(0,0,.42),pic('list'),wave=.0009,n=(9,13),curl=.004,seed_=3)
    bx(K,f,(0,.020,.200),(.120,.007,.030),.002,'tin'); bx(K,f,(0,.0255,.206),(.100,.006,.046),.003,'tin'); K.cyl(f.p(-.045,.026,.224),f.p(.045,.026,.224),.0052,14,m='tin'); K.tube(f.pts([(-.012,.012,.236),(-.010,.012,.256),(0,.012,.262),(.010,.012,.256),(.012,.012,.236)]),.0018,8,m='tin'); K.lathe(f.p(0,0,.262),f.un,[(0,.002),(.020,.002),(.020,.0045),(.0215,.004),(.022,0)],12,'steel')
    p=np.array([(-.045,.026,.215),(-.120,.024,.10),(-.176,.018,-.05),(-.190,.016,-.20),(-.186,.015,-.245)]); K.tube(f.pts(spl(p,22)),.0011,6,m='rope'); own('pencil_',lambda:plain('st_pencil',(.42,.030,.022),.36,coat=.4)); e=f.p(-.186,.015,-.245); K.cyl(e,e+np.array([0,0,-.115]),.0036,6,m='pencil_'); K.lathe(e+np.array([0,0,-.115]),(0,0,-1),[(0,.0036),(.014,.0011),(.018,0)],10,'wickr')
    fin(c,'lending_board',K)
# ---- clocks
ROMAN=['XII','I','II','III','IIII','V','VI','VII','VIII','IX','X','XI']
def dialface(K,f,r):
    """white enamel with a ring of minutes and Roman numbers, as clockmakers painted it around 1910"""
    a=np.arange(96)*2*np.pi/96; fan(K,f,np.c_[np.cos(a),np.sin(a)]*r,0,'enamw'); ring(K,f,r*.947,r*.957,.0004,'black'); ring(K,f,r*.880,r*.888,.0004,'black'); th=np.arange(60)*math.pi/30; e=np.c_[-np.sin(th),np.cos(th)]; t=np.c_[-np.cos(th),-np.sin(th)]; w=np.where(np.arange(60)%5==0,.0052,.0017)[:,None]*r/.285; quads2(K,f,np.stack([e*r*.888-t*w,e*r*.947-t*w,e*r*.947+t*w,e*r*.888+t*w],1),.0005,'black')
    H_=.168*r; T_,t_=.030*r,.0085*r; W_={'I':.052*r,'V':.120*r,'X':.120*r}; y0=.675*r
    for h,txt in enumerate(ROMAN):
        th=h*math.pi/6; e=np.array([-math.sin(th),math.cos(th)]); t=np.array([-math.cos(th),-math.sin(th)]); x=-sum(W_[k] for k in txt)/2; Q=[]
        def seg(x0,x1,w): Q.append([t*(x0-w/2)+e*y0,t*(x0+w/2)+e*y0,t*(x1+w/2)+e*(y0+H_),t*(x1-w/2)+e*(y0+H_)])
        def ser(xc,w,top): y=y0+(H_ if top else 0); Q.append([t*(xc-w/2)+e*(y-t_*.6),t*(xc+w/2)+e*(y-t_*.6),t*(xc+w/2)+e*(y+t_*.6),t*(xc-w/2)+e*(y+t_*.6)])
        for k in txt:
            w=W_[k]; xc=x+w/2
            if k=='I': seg(xc,xc,T_); ser(xc,w*.92,1); ser(xc,w*.92,0)
            elif k=='V': seg(xc,x+w*.20,T_); seg(xc+T_*.2,x+w*.82,t_*1.3); ser(x+w*.20,w*.42,1); ser(x+w*.82,w*.34,1)
            else: seg(x+w*.80,x+w*.20,T_); seg(x+w*.20,x+w*.80,t_*1.3); [ser(x+w*q,w*.40,b) for q in(.20,.80) for b in(0,1)]
            x+=w
        quads2(K,f,np.array(Q),.0005+.0001*0,'black')
def glassdisc(K,f,r,o,n=96): a=np.arange(n)*2*np.pi/n; fan(K,f,np.c_[np.cos(a),np.sin(a)]*r,o,'glass')
def clock(c):
    """the clock over the platform, with a face to both sides; zero in its middle. The hands are models of their own"""
    seed(105); K=HK(); K.lathe((0,0,0),(0,1,0),[(-.078,.287),(-.097,.289),(-.107,.300),(-.106,.316),(-.096,.329),(-.074,.334),(-.066,.340),(-.050,.342),(-.040,.336),(.040,.336),(.050,.342),(.066,.340),(.074,.334),(.096,.329),(.106,.316),(.107,.300),(.097,.289),(.078,.287)],128,'green')
    for sg in(-1,1): f=Fr((0,sg*.078,0),(0,sg*1.,0)); dialface(K,f,.288); glassdisc(K,f,.289,.0215); K.lathe((0,sg*.0775,0),(0,sg,0),[(0,.009),(.0165,.009),(.0165,0)],24,'black')
    K.lathe((0,0,.332),(0,0,1),[(0,.052),(.014,.052),(.022,.040),(.034,.030),(.046,.024),(.060,.022),(.066,.028),(.074,.028),(.080,.021),(.235,.019),(.245,.030),(.254,.030),(.262,.052),(.280,.056),(.288,.056),(.288,0)],32,'green'); K.box((0,0,.624),(.20,.13,.012),None,.003,'green'); [K.lathe((x,y,.618),(0,0,-1),[(0,.010),(.007,.010),(.009,.007),(.010,0)],6,'steel') for x in(-.08,.08) for y in(-.045,.045)]
    for sg in(-1,1):                                                                  # two scrolls of flat iron beside the pipe
        P=np.vstack([spiral((.110,.385),.010,.036,math.pi*2.6,math.pi*.35),spl([(.142,.412),(.110,.470),(.055,.520),(.030,.575)],14)[1:]]); f=Fr((0,0,0),(0,sg*1.,0)); bar(K,f,P,.016,.0045,'green'); K.lathe(f.p(.110,-.010,.385),f.un,[(0,.0),(0,.010),(.004,.012),(.016,.012),(.020,.010),(.020,0)],18,'green')
    fin(c,'clock_body',K)
def clock_wall(c):
    """the same clock with one face, for a wall"""
    seed(106); K=HK(); K.lathe((0,0,0),(0,1,0),[(0,.334),(.012,.338),(.026,.340),(.036,.334),(.060,.334),(.066,.342),(.080,.340),(.094,.330),(.104,.316),(.105,.300),(.095,.289),(.076,.287)],128,'green'); f=Fr((0,.076,0),(0,1.,0)); dialface(K,f,.288); glassdisc(K,f,.289,.0215); K.lathe((0,.0755,0),(0,1,0),[(0,.009),(.0165,.009),(.0165,0)],24,'black'); fin(c,'clock_body',K)
def hand(L_,stem,leaf,tail,hub):
    """outline of a hand with a leaf near its tip, counter-clockwise in (u,z), zero at the axle"""
    R=[(0,-tail),(stem*1.9,-tail+.006),(stem*2.2,-tail+.016),(stem*1.1,-tail*.55),(stem,-hub*.98)]; R+=[(hub*math.sin(b),-hub*math.cos(b)) for b in np.linspace(.36,math.pi-.36,12)]; R+=[(stem,hub*.98),(stem*.82,leaf*.62),(stem*.75,leaf-.012)]; k=(L_-leaf); R+=[(stem*1.4,leaf),(k*.24,leaf+k*.10),(k*.30,leaf+k*.24),(k*.25,leaf+k*.42),(k*.13,leaf+k*.60),(k*.055,leaf+k*.80),(.0009,L_)]; R=np.array(R); return np.vstack([R,(R[1:]*[-1,1])[::-1]])
def hand_hour(c): seed(107); K=HK(); plate(K,FRONT,hand(.178,.0052,.098,.052,.0170),-.0011,.0011,'black',.0004); K.lathe((0,-.0011,0),(0,1,0),[(0,.0125),(.0042,.0125),(.0042,0)],24,'black'); fin(c,'hour',K)
def hand_minute(c): seed(108); K=HK(); plate(K,FRONT,hand(.258,.0040,.182,.074,.0140),-.0010,.0010,'black',.0004); K.lathe((0,-.0010,0),(0,1,0),[(0,.0105),(.0040,.0105),(.0052,.0075),(.0056,0)],24,'shine'); fin(c,'minute',K)
# ---- benches
SEAT=[(.292,.392),(.272,.424),(.232,.443),(.17,.446),(.08,.438),(-.02,.429),(-.105,.430),(-.160,.446),(-.193,.482),(-.212,.545),(-.230,.640),(-.250,.740),(-.273,.832),(-.300,.872)]
def bench(c,L=1.90,wood='lath_'):
    """bench of laths on cast iron legs; one sits on it looking along +y"""
    seed(109); K=HK(); own('lath_',lambda:oak('st_lath',(.066,.034,.016),(.232,.136,.068),coat=.16,rough=.55,wear=.72)); r=house.g; P=spl(SEAT,400); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; at_=lambda s:np.array([np.interp(s,d,P[:,i]) for i in(0,1)]); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); tn=lambda s:np.array([np.interp(s,d,T[:,i]) for i in(0,1)]); n=16; X=(-L/2+.17,0.,L/2-.17)
    for i in range(n):
        s=.020+i*(d[-1]-.040)/(n-1); p,t=at_(s),tn(s); R=np.stack([[1,0,0],[0,*t],[0,-t[1],t[0]]],1).astype(float); R[:,2]*=-1; R[:,1]*=-1; K.box((r.normal(0,.0012),p[0],p[1]),(L+r.normal(0,.0015),.0465 if i not in(0,n-1) else .042,.021),R,.0055,wood); [K.lathe(np.array([x,p[0],p[1]])+R[:,2]*.0098,R[:,2],[(0,.0072),(.0012,.0072),(.0032,.0048),(.0038,0)],14,'steel') for x in X]
    nn=np.stack([T[:,1],-T[:,0]],1); nn=nn if nn[120,1]<0 else -nn; back=P+nn*.0155
    for x in X:
        f=side(x); bar(K,f,back[4:-4:9],.044,.009,'grey',b=.002); fl=spl([(.262,.400),(.262,.330),(.226,.235),(.214,.130),(.250,.040),(.300,.012)],26); bl=spl([(-.214,.520),(-.203,.420),(-.196,.330),(-.226,.200),(-.300,.075),(-.372,.012)],28); bar(K,f,fl,.044,.013,'grey'); bar(K,f,bl,.044,.013,'grey')
        bar(K,f,spl([(.222,.205),(.130,.300),(0,.335),(-.120,.305),(-.216,.232)],24),.030,.010,'grey'); bar(K,f,spl([(.240,.360),(.120,.388),(0,.398),(-.110,.392),(-.196,.370)],18),.030,.008,'grey')
        for y,z in((.300,.006),(-.372,.006)): K.box((x,y,z),(.066,.090,.012),None,.004,'grey'); K.lathe((x,y+(.014 if y>0 else -.014),.012),(0,0,1),[(0,.011),(.007,.011),(.009,.007),(.010,0)],6,'steel')
        if x!=0: arm=spl([(-.236,.655),(-.120,.668),(.020,.664),(.150,.650),(.232,.612),(.250,.540),(.232,.450)],34); bar(K,f,arm,.036,.009,'grey'); q=arm[4:21]; V=[]; pl=np.c_[q[:,0],q[:,1]+.0165]; bar(K,f,pl,.052,.024,wood,b=.008); K.lathe((x,.232,.450),(0,0,1),[(-.02,.012),(-.02,.0),],10,'grey')
    fin(c,'bench',K)
def bench_hall(c,L=1.72):
    """heavy oak bench of the waiting hall"""
    seed(110); K=HK(); o=[(-.262,0),(-.170,0),(-.150,.050),(-.060,.075),(.060,.075),(.150,.050),(.170,0),(.250,0),(.250,.360),(.262,.440),(.268,.585)]; o+=[(.232+.036*math.cos(a),.622+.036*math.sin(a)) for a in np.linspace(-.6,math.pi*.95,9)]; o+=[(.150,.628),(.020,.622),(-.070,.628),(-.125,.665),(-.152,.740),(-.172,.860),(-.190,.960)]; o+=[(-.226+.036*math.cos(a),.985+.036*math.sin(a)) for a in np.linspace(.2,math.pi*1.02,8)]; o+=[(-.262,.900)]
    for x in(-L/2+.022,L/2-.022): plate(K,side(x),o,-.022,.022,'oak',.005); q=[(-.190,.150),(.190,.150),(.190,.345),(-.190,.345)]; [mold(K,Fr((x,0,0),(s*1.,0,0)),(np.array(q) if s<0 else np.array(q)*[-1,1][::1])[::(1 if s<0 else -1)],[(0,.0215),(.012,.0215),(.009,.028),(.003,.030),(0,.027)],'oak') for s in(-1,1)]
    for i in range(3): R=rot('u',math.radians(3.2-i*.8)); K.box((0,.170-i*.150,.436-i*.0055),(L-.044,.146,.028),R,.007,'oak')
    K.box((0,.222,.372),(L-.044,.022,.100),None,.004,'oak'); K.box((0,-.200,.365),(L-.044,.022,.090),None,.004,'oak'); K.box((0,0,.180),(L-.044,.060,.030),None,.005,'oak')
    a=math.radians(-9.5); R=rot('u',-a); f=Fr((0,-.166,.455),(0,1.,0)); f.R=np.stack([f.ux,R@f.un,R@np.array([0,0,1.])],1); w=L-.044; bx(K,f,(0,-.013,.055),(w,.026,.110),.004,'oak'); bx(K,f,(0,-.013,.500),(w,.026,.085),.005,'oak'); n=4; e=(w-.07)/n
    for i in range(n+1): bx(K,f,(-w/2+.035+i*e,-.013,.283),(.070,.026,.352),.004,'oak')
    for i in range(n): u=-w/2+.035+(i+.5)*e; bx(K,f,(u,-.015,.283),(e-.068,.010,.352),0,'oak'); L_=np.array([(u-e/2+.035,.110),(u+e/2-.035,.110),(u+e/2-.035,.457),(u-e/2+.035,.457)]); mold(K,f,L_,[(0,-.001),(.012,-.006),(.014,-.011),(0,-.012)],'oak')
    K.box((0,-.250,1.005),(w+.02,.052,.030),R,.012,'oak'); fin(c,'bench_hall',K)
# ---- luggage cart
def wheel(K,p,r,w,n,wood,iron,ax=(1.,0,0)):
    p=np.asarray(p,float); ax=np.asarray(ax,float); h=w/2; K.lathe(p,ax,[(-h,r-.011),(-h,r-.002),(-h+.002,r),(h-.002,r),(h,r-.002),(h,r-.011),(-h,r-.011)],64,iron); K.lathe(p,ax,[(-h*.92,r-.058),(-h*.92,r-.011),(h*.92,r-.011),(h*.92,r-.058),(h*.70,r-.066),(-h*.70,r-.066),(-h*.92,r-.058)],64,wood); K.lathe(p,ax,[(-.075,.0),(-.075,.028),(-.060,.036),(-.034,.046),(-.030,.052),(.030,.052),(.034,.046),(.060,.036),(.075,.028),(.075,0)],28,iron)
    u=np.cross(ax,[0,0,1.]); v=np.array([0,0,1.])
    for i in range(n): a=i*2*np.pi/n+.1; d=u*math.cos(a)+v*math.sin(a); K.lathe(p+d*.045,d,[(0,.016),(.04,.0185),((r-.11)*.55,.0135),(r-.108,.016)],10,wood)
def cart(c):
    """luggage cart of the platform, loaded. Zero in the middle of the ground, its handle looks along +y"""
    seed(111); K=HK(); L,W_=1.72,.84; z=.470; [K.box((x,0,z-.062),(.062,L,.092),None,.006,'shedd') for x in(-.30,.30)]; [K.box((0,y,z-.055),(W_-.02,.060,.076),None,.006,'shedd') for y in(-L/2+.03,-.38,.38,L/2-.03)]; n=7; w=W_/n
    for i in range(n): K.box((-W_/2+(i+.5)*w,house.g.normal(0,.002),z+.002),(w-.004,L+house.g.normal(0,.003),.030),None,.004,'grey_w'); [screw(K,(-W_/2+(i+.5)*w+q,y,z+.0165),(0,0,1),.0050) for y in(-L/2+.03,-.38,.38,L/2-.03) for q in(-.028,.028)]
    for y in(-L/2-.002,L/2+.002): K.box((0,y,z-.012),(W_+.01,.006,.075),None,.002,'iron')
    K.cyl((-.535,0,.262),(.535,0,.262),.017,20,m='steel'); [wheel(K,(s*.475,0,.262),.262,.046,10,'shedd','iron') for s in(-1,1)]; [K.box((s*.30,0,.335),(.050,.110,.150),None,.008,'iron') for s in(-1,1)]; [K.lathe((s*.552,0,.262),(s,0,0),[(0,.024),(.010,.024),(.014,.016),(.016,0)],8,'steel') for s in(-1,1)]
    for y,zg in((-.70,0.),(.70,.012)): K.lathe((0,y,.095+zg),(1.,0,0),[(-.018,.0),(-.018,.022),(-.010,.024),(-.006,.030),(-.005,.066),(-.012,.074),(-.018,.078),(-.018,.092),(-.015,.095),(.015,.095),(.018,.092),(.018,.078),(.012,.074),(.005,.066),(.006,.030),(.010,.024),(.018,.022),(.018,0)],40,'iron'); [K.box((s*.034,y,.225+zg),(.008,.052,.250),None,.002,'iron') for s in(-1,1)]; K.lathe((0,y,.345+zg),(0,0,1),[(0,.060),(.012,.060),(.016,.045),(.040,.045)],24,'iron'); K.cyl((-.05,y,.095+zg),(.05,y,.095+zg),.008,12,m='steel')
    for y,h in((-L/2+.035,.62),(L/2-.035,.46)):                                      # upright ends with rails
        for x in(-W_/2+.05,W_/2-.05): K.box((x,y,z+h/2),(.046,.042,h+.02),None,.005,'shedd'); K.box((x,y-(.026 if y<0 else -.026),z-.02),(.050,.007,.16),None,.002,'iron')
        for k in np.linspace(.13,h-.03,4 if h>.5 else 3): K.box((0,y+(.030 if y<0 else -.030),z+k),(W_-.02,.020,.062),None,.004,'shedd'); [K.lathe((x,y+(.041 if y<0 else -.041),z+k),(0,1 if y<0 else -1,0),[(0,.009),(.003,.008),(.004,0)],14,'iron') for x in(-W_/2+.05,W_/2-.05)]
    P=bend(np.array([(-.17,L/2+.01,z-.06),(-.13,L/2+.16,z+.12),(-.10,L/2+.34,z+.50),(-.19,L/2+.40,z+.56)]),.06,7); [K.tube(P*[s,1,1],.0125,14,m='iron') for s in(-1,1)]; K.tube(np.array([(-.25,L/2+.40,z+.56),(.25,L/2+.40,z+.56)]),.0165,18,m='oak'); [K.box((s*.17,L/2+.005,z-.06),(.05,.03,.07),None,.004,'iron') for s in(-1,1)]
    fin(c,'cart',K); d=z+.017; scan(c,'vintage_suitcase',(.02,-.60,d),turn=4.,only='_01_'); scan(c,'vintage_suitcase',(-.03,-.34,d),turn=-3.,only='_02_'); scan(c,'wicker_basket_01',(.17,.36,d),turn=24,size=1.12); scan(c,'wooden_crate_01',(-.20,.30,d),turn=83,size=.62)
# ---- bell
def bell(c):
    seed(112); K=HK(); f=FRONT; K.box((0,.004,0),(.075,.008,.210),None,.003,'iron'); [K.lathe((0,.008,z),(0,1,0),[(0,.012),(.007,.012),(.009,.008),(.010,0)],6,'steel') for z in(-.082,.082)]; g_=side(0); bar(K,g_,spl([(.006,.060),(.080,.082),(.170,.080),(.225,.056)],20),.030,.011,'iron'); bar(K,g_,spl([(.006,-.070),(.050,-.050),(.100,.010),(.135,.070)],20),.022,.009,'iron'); bar(K,g_,spiral((.200,.052),.007,.030,math.pi*2.4,-.2,26),.018,.006,'iron')
    p=np.array([0,.170,.052]); K.tube(np.array([p+[0,-.016,.022],p+[0,-.018,-.006],p+[0,0,-.022],p+[0,.018,-.006],p+[0,.016,.022]]),.0055,12,m='iron'); K.lathe(p+[0,0,-.016],(0,0,-1),[(0,0),(0,.013),(.010,.017),(.018,.032),(.026,.052),(.040,.064),(.070,.071),(.110,.079),(.140,.090),(.166,.108),(.186,.126),(.194,.129),(.194,.122),(.170,.100),(.130,.080),(.060,.064),(.035,.050),(.030,.0)],64,'shine'); K.lathe(p+[0,0,-.016],(0,0,-1),[(.148,.0955),(.151,.0985),(.154,.0998)],64,'shine')
    q=p+[0,0,-.045]; K.cyl(q,q+[.012,0,-.135],.0045,10,m='iron'); K.lathe(q+[.012,0,-.150],(0,0,-1),[(-.022,0),(-.018,.012),(-.006,.021),(.006,.021),(.018,.012),(.022,0)],20,'iron'); rp=spl(np.array([q+[.012,0,-.170],q+[.013,.002,-.30],q+[.010,.004,-.46],q+[.012,.003,-.60]]),24); a=np.linspace(0,1,24); K.tube(rp,.0055,10,m='rope'); e=rp[-1]; K.lathe(e,(0,0,-1),[(-.028,.0055),(-.020,.013),(-.008,.0165),(.006,.0165),(.018,.0125),(.024,.0062),(.070,.0085),(.110,.0105),(.112,0)],18,'rope'); fin(c,'bell',K)
# ---- lamps
def shade(K,p,r=.21,m='green'):
    """enamelled shade with its bulb, p = top of the shade"""
    p=np.asarray(p,float); dn=(0,0,-1); K.lathe(p,dn,[(-.045,.0),(-.045,.030),(-.038,.036),(.010,.040),(.018,.052),(.030,.080),(.056,.130),(.088,r*.86),(.106,r*.975),(.116,r),(.122,r),(.124,r*.985)],72,m); K.lathe(p,dn,[(.1245,r*.985),(.118,r*.985),(.108,r*.955),(.090,r*.835),(.060,.124),(.036,.074),(.026,.046),(.026,0)],72,'enamw'); K.lathe(p,dn,[(.026,.0),(.026,.019),(.052,.019),(.060,.0165),(.060,0)],24,'cream'); K.lathe(p,dn,[(.058,.0135),(.070,.0155),(.084,.0255),(.100,.0300),(.114,.0275),(.125,.0180),(.130,.0070),(.1310,0)],28,'glow')
def lamp(c):
    """lamp on a short pipe under the roof; zero where it is screwed on. It shines from .47 below that"""
    seed(113); K=HK(); K.lathe((0,0,0),(0,0,-1),[(0,0),(0,.052),(.010,.052),(.018,.040),(.026,.016),(.030,.0105),(.330,.0105)],28,'black'); shade(K,(0,0,-.345)); fin(c,'lamp',K)
def post(c):
    """cast iron post of the platform with one arm (+y); zero on the ground. It shines from (0,.78,3.74)"""
    seed(114); K=HK(); up=(0,0,1); K.lathe((0,0,0),up,[(0,0),(0,.150),(.030,.150),(.040,.138),(.060,.128),(.100,.118),(.420,.104),(.440,.114),(.462,.114),(.480,.096),(.520,.078),(.560,.066),(1.050,.056),(1.070,.066),(1.095,.068),(1.115,.056),(1.160,.050),(3.360,.036),(3.376,.050),(3.400,.052),(3.420,.040),(3.520,.034),(3.540,.044),(3.560,.044),(3.580,.030),(3.640,.026),(3.690,.012),(3.715,.018),(3.735,.018),(3.752,.0)],48,'black')
    for i in range(12): a=i*np.pi/6+.13; d=np.array([math.cos(a),math.sin(a),0]); K.tube(np.array([d*.0535+[0,0,1.18],d*.0445+[0,0,2.2],d*.0345+[0,0,3.345]]),.0058,8,m='black')             # ribs of the shaft
    [K.lathe((.122*math.cos(a),.122*math.sin(a),.030),up,[(0,.013),(.010,.013),(.013,.009),(.014,0)],6,'steel') for a in(.8,2.37,3.94,5.51)]; f=Fr((0,-.1185,.250),(0,-1.,0)); bx(K,f,(0,-.004,0),(.110,.010,.210),.004,'black'); K.lathe(f.p(0,.001,.075),f.un,[(0,.008),(.004,.007),(.005,0)],14,'steel')
    P=spl(np.array([(0,.020,3.46),(0,.100,3.74),(0,.300,3.955),(0,.560,4.010),(0,.740,3.955),(0,.780,3.885)]),34); K.tube(P,np.linspace(.0165,.0135,34),18,m='black'); g_=side(0); bar(K,g_,spl([(.030,3.250),(.170,3.420),(.200,3.620),(.180,3.800)],24),.014,.007,'black'); bar(K,g_,spiral((.255,3.780),.012,.062,math.pi*2.75,math.pi*.92,34),.014,.006,'black'); shade(K,(0,.780,3.870),.225,'green'); fin(c,'lamp_post',K)
def pendant(c):
    """lamp of the hall: brass rod with a globe of opal glass; zero at the ceiling. It shines from .92 below"""
    seed(115); K=HK(); dn=(0,0,-1); K.lathe((0,0,0),dn,[(0,0),(0,.070),(.008,.070),(.016,.056),(.030,.030),(.050,.016),(.058,.009),(.360,.009),(.366,.016),(.380,.018),(.394,.016),(.400,.009),(.700,.009),(.708,.020),(.722,.030),(.740,.052),(.748,.074),(.762,.078),(.782,.078),(.784,.074)],40,'shine'); a=np.linspace(.50,math.pi,22); K.lathe((0,0,-.920),dn,[(-.160*math.cos(b),.160*math.sin(b)) for b in a],56,'opal'); [K.lathe((.078*math.cos(b),.078*math.sin(b),-.772),(math.cos(b),math.sin(b),0),[(0,.0045),(.006,.0045),(.006,.008),(.012,.008),(.013,0)],12,'shine') for b in(.3,2.4,4.5)]; K.lathe((0,0,-1.080),dn,[(-.002,.012),(.004,.012),(.010,.006),(.022,.007),(.030,.0)],20,'shine'); fin(c,'pendant',K)
def wall_lamp(c):
    """the same shade on an arm; zero on the wall, the arm along +y. It shines from (0,.50,-.215)"""
    seed(122); K=HK(); K.lathe((0,0,0),(0,1,0),[(0,0),(0,.062),(.010,.062),(.018,.050),(.030,.024),(.034,.014)],32,'black'); K.tube(bend(np.array([(0,.020,0),(0,.300,.150),(0,.500,.130),(0,.500,-.070)]),.13,10),.0125,16,m='black'); bar(K,side(0),spl([(.012,-.055),(.120,-.030),(.200,.030),(.236,.105)],18),.014,.006,'black'); [K.lathe((.046*math.cos(a),.010,.046*math.sin(a)),(0,1,0),[(0,.0065),(.004,.0062),(.0052,0)],12,'steel') for a in(.8,2.37,3.94,5.51)]; shade(K,(0,.500,-.100)); fin(c,'wall_lamp',K)
def bin_(c): scan(c,'metal_trash_can',(0,0,0),only='^metal_trash_can(_handle_left|_handle_right|_lid)?$')
# ---- signs, timetables
def plaque(K,f,w,h,txt,cap,back='enamb',fore='enamw',line_=True,sp=1.12,th=.022,sc=((-1,1),(1,1),(-1,-1),(1,-1))):
    """enamelled sheet with its edges folded back, f = middle of its back"""
    bx(K,f,(0,th/2,0),(w,th,h),.006,back,.5); o=th+.0005
    if line_: a,b,e,t=w/2-.020,h/2-.020,.0,.0085; quads2(K,f,[[(-a,b-t),(a,b-t),(a,b),(-a,b)],[(-a,-b),(a,-b),(a,-b+t),(-a,-b+t)],[(-a,-b+t),(-a+t,-b+t),(-a+t,b-t),(-a,b-t)],[(a-t,-b+t),(a,-b+t),(a,b-t),(a-t,b-t)]],o,fore)
    k=min(1.,(w-.20)/text2d(txt,cap,BOLD,space=sp)[2]); cap*=k; words(K,f,txt,cap,0,-cap/2,o,fore,space=sp); [screw(K,f.p(sx*(w/2-.038),th+.0002,sz*(h/2-.045)),f.un,.0075) for sx,sz in sc]
def name(c): seed(116); K=HK(); plaque(K,FRONT,2.40,.42,'LAKE STATION',.205,sc=((-1,1),(1,1),(-1,-1),(1,-1))); fin(c,'name',K)
def name_post(c):
    """name of the station on two posts, to be read from both sides; zero on the ground"""
    seed(117); K=HK()
    for x in(-.84,.84): K.cyl((x,0,-.02),(x,0,2.70),.030,28,m='grey'); K.lathe((x,0,2.70),(0,0,1),[(0,.034),(.012,.034),(.020,.026),(.034,.016),(.038,0)],24,'grey'); K.lathe((x,0,0),(0,0,1),[(-.01,.095),(.012,.095),(.015,.088),(.018,.048),(.060,.040),(.066,.030)],32,'grey'); [K.lathe((x+.070*math.cos(a),.070*math.sin(a),.012),(0,0,1),[(0,.012),(.009,.012),(.012,0)],6,'steel') for a in(.8,2.37,3.94,5.51)]; [K.box((x,0,z),(.074,.090,.030),None,.004,'grey') for z in(2.16,2.52)]
    for s in(-1,1): plaque(K,Fr((0,s*.034,2.34),(0,s*1.,0)),2.10,.44,'LAKE STATION',.175)
    fin(c,'name_post',K)
def case(c,K,f,n,w,h,glass=True,m='oak',wave=.0006,b=.044,deep=.046):
    """a framed picture behind glass; f = middle on the wall"""
    bx(K,f,(0,.006,0),(w+.03,.012,h+.03),0,'pale' if n not in('departures',) else 'pale',.5); L=np.array([(-w/2-b,-h/2-b),(w/2+b,-h/2-b),(w/2+b,h/2+b),(-w/2-b,h/2+b)]); mold(K,f,L,[(0,0),(0,deep-.010),(.006,deep-.002),(.014,deep),(.026,deep-.004),(b-.008,deep-.014),(b+.004,deep-.018),(b+.004,.004)],m); card(c,'print_'+n,f.p(w/2,.0125,-h/2),-f.ux*w,(0,0,h),pic(n),wave=wave,n=(7,9),seed_=len(n)); glass and fan(K,f,[(-w/2-.002,-h/2-.002),(w/2+.002,-h/2-.002),(w/2+.002,h/2+.002),(-w/2-.002,h/2+.002)],deep-.020,'glass',tilt=.001)
def prints(c):
    """what hangs on the outer walls"""
    seed(118); K=HK(); S=fr('S'); u=lambda x:U('S',x)
    case(c,K,S.at(u(-3.135),1.60),'departures',.420,.594,b=.034); case(c,K,S.at(u(-2.415),1.60),'arrivals',.420,.594,b=.034); case(c,K,S.at(u(-.18),1.43),'notice',.420,.297,glass=False,m='beam',b=.022,deep=.022)
    N=fr('N'); own('lett_',lambda:MAT['black']); words(K,N,'STATION',.30,U('N',AX),3.46,.050,'lett_',space=1.28,th=.022); case(c,K,N.at(U('N',.06),1.86),'poster_lake',.594,.840,m='deckb'); case(c,K,N.at(U('N',2.94),1.86),'departures',.594,.840)
    f=fr('W').at(U('W',10.95),1.95); bx(K,f,(0,.004,0),(.34,.008,.11),.002,'enamb'); words(K,f,'PRIVATE',.044,0,-.022,.0085,'enamw',space=1.12); [screw(K,f.p(d,.0082,0),f.un,.005) for d in(-.155,.155)]
    x,y=-6.05,3.62; z=2.62                                                           # number of the platform, under its roof
    for s in(-1,1): f=Fr((x+s*.013,y,z),(s*1.,0,0)); bx(K,f,(0,-.0065,0),(.40,.013,.40),.004,'enamb'); words(K,f,'1',.26,0,-.13,.0005,'enamw')
    for d in(-.15,.15): K.cyl((x,y+d,z+.20),(x,y+d,float(canopy(y))-.11),.006,12,m='iron')
    b=Fr((X0,9.95,1.55),(-1.,0,0)); bx(K,b,(0,.075,0),(.42,.150,.62),.008,'grey'); bx(K,b,(0,.153,0),(.38,.008,.58),.003,'grey'); [bx(K,b,(-.196,.150,q),(.02,.02,.07),.004,'iron') for q in(-.2,.2)]; K.lathe(b.p(.15,.157,0),b.un,[(0,.012),(.010,.012),(.012,.009),(.013,0)],18,'steel'); [K.tube(np.array([b.p(q,.05,-.31),b.p(q,.05,-1.50)]),.016,14,m='grey') for q in(-.10,.02)]; K.tube(np.array([b.p(.05,.05,.31),b.p(.05,.05,2.3)]),.013,14,m='grey')     # box of the electric supply
    fin(c,'prints',K)
def hall_things(c):
    """what stands and hangs in the hall"""
    seed(119); K=HK(); S,N=inner('S'),inner('N'); case(c,K,S.at(IU('S',-.02),2.20),'poster_ice',.640,.905); case(c,K,S.at(IU('S',3.02),2.20),'poster_lake',.640,.905); case(c,K,N.at(IU('N',-.02),2.20),'poster_last',.594,.840); case(c,K,N.at(IU('N',3.02),2.20),'arrivals',.594,.840)
    for y,d in((HY0+.62,1),(HY1-.62,-1)): K.box((AX,y,FLOOR+.009),(1.36,.78,.020),None,.006,'mat_' if own('mat_',lambda:plain('st_mat',(.110,.070,.032),.95,bump=.9,scale=150.,var=.35)) else '')
    K.box((4.415,12.425,FLOOR+.003),(1.31,1.34,.006),None,.002,'iron'); p=np.array([4.821,12.426,0]); e=np.array([1.,0,0]); z=np.array([0,0,1.]); xb=HX1-.22                                  # sheet of iron under the stove; its pipe goes up and through an elbow of five pieces into the chimney
    t=np.linspace(0,np.pi/2,5); P_=np.vstack([[p+z*2.46,p+z*2.80],[p+z*2.80+(e*(1-math.cos(a))+z*math.sin(a))*.145 for a in t[1:]],[np.array([xb+.02,p[1],2.945])]]); K.tube(P_,.0985,30,m='black'); [K.lathe(p+z*h,z,[(0,.0985),(0,.1095),(.004,.1115),(.022,.1115),(.026,.1095),(.026,.0985)],32,'black') for h in(2.516,2.772)]; K.lathe(np.array([xb-.034,p[1],2.945]),e,[(0,.0985),(0,.1080),(.020,.1080),(.024,.1200),(.027,.1560),(.034,.1580)],36,'black')
    fin(c,'hall_small',K); scan(c,'scandinavian_masonry_heater',(4.338,12.53,FLOOR+.006),turn=-90.)
def crescent(K,q,a,R=.062,rm=.0245,nt=97,nk=20):
    """a crescent roll: the layers of the rolled dough lie on each other like steps from the middle to the tips"""
    t=np.linspace(-1,1,nt); f=np.arange(nk)*2*np.pi/nk; P=np.c_[R*np.sin(t*1.25),R*np.cos(t*1.25)-R*.7,.010*(1-t*t)]; T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); N=np.cross(T,[0,0,1.]); N/=np.linalg.norm(N,axis=1,keepdims=True); U=np.cross(N,T)
    b=rm*(1-np.abs(t)**2.1)**.75+.0035; b[[0,-1]]=.0004; s=(np.abs(t)[:,None]*3.3+.42+.15*np.cos(f)[None]+.05*np.sin(f*2+a)[None])%1.; h=(.21*np.minimum(s/.32,1)**.7*(1-.22*s)-.05)*(1-np.abs(t)**5)[:,None]; r=b[:,None]*(1+h)
    v=P[:,None]+r[...,None]*(np.cos(f)[None,:,None]*N[:,None]+.88*np.sin(f)[None,:,None]*U[:,None]); v[...,2]=np.maximum(v[...,2],-.0185); v=v.reshape(-1,3); i,j=np.meshgrid(np.arange(nt-1),np.arange(nk),indexing='ij'); i,j=i.ravel(),j.ravel(); q4=np.stack([i*nk+j,i*nk+(j+1)%nk,(i+1)*nk+(j+1)%nk,(i+1)*nk+j],1)
    if (v[q4[:,0]]*np.cross(v[q4[:,1]],v[q4[:,2]])).sum()<0: q4=q4[:,::-1]
    c,s_=math.cos(a),math.sin(a); K.add(v@np.array([[c,s_,0],[-s_,c,0],[0,0,1]])+q,q4,'bread_',.5)
def coffee(c):
    """the table with coffee for everybody; zero on the ground, one stands before it at -y"""
    seed(120); K=HK(); r=house.g; W_,D_,Z_=1.50,.72,.755; rr=.03; n=[60,28]; per=[]                       # cloth: flat on top, falls in folds
    e=rrect(-W_/2,-D_/2,W_/2,D_/2,rr,6); e=dense(np.asarray(e,float),.018); d=np.roll(e,-1,0)-np.roll(e,1,0); d/=np.linalg.norm(d,axis=1,keepdims=True); o=np.stack([d[:,1],-d[:,0]],1); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(e,axis=0),axis=1))]; T_=s[-1]; cn=np.array([(a,b) for a in(-W_/2,W_/2) for b in(-D_/2,D_/2)]); dc=np.min(np.linalg.norm(e[:,None]-cn[None],axis=2),1); k=np.exp(-(dc/.085)**2); m=13; t=np.linspace(0,1,m); wv=(.55*np.sin(s*2*np.pi*round(T_/.34)/T_+.6)+.45*np.sin(s*2*np.pi*round(T_/.21)/T_+2.)+.25*np.sin(s*2*np.pi*round(T_/.55)/T_)); drop=.300+.105*k+.006*np.sin(s*2*np.pi*3/T_)
    V=[np.c_[e,np.full(len(e),Z_)]]
    for j,q in enumerate(t[1:]): out=.010+.020*q**.6+(.017*q**1.2)*(wv+1)*(1-k*.4)+.055*k*q**.8; V.append(np.c_[e+o*out[:,None],Z_-.004-drop*q])
    V=np.array(V); L_=len(e); i=np.arange((m-1)*L_); a,b=divmod(i,L_); q=np.stack([a*L_+b,(a+1)*L_+b,(a+1)*L_+(b+1)%L_,a*L_+(b+1)%L_],1); v,f,_=cdt(e,h=.06); K.add(V.reshape(-1,3),q,'cloth',.5); K.add(np.c_[v,np.full(len(v),Z_)+.0008*np.sin(v[:,0]*9)*np.sin(v[:,1]*13)],f,'cloth',.5)
    for x in(-W_/2+.06,W_/2-.06):
        for y in(-D_/2+.06,D_/2-.06): turned(K,(x,y,0),(x,y,Z_-.02),[(0,.018),(.03,.024),(.10,.020),(.55,.030),(.62,.036),(.66,.026),(.70,.036),(.74,.030),(1.,.030)],20,'oak')
    K.box((0,0,Z_-.018),(W_-.03,D_-.03,.030),None,.004,'oak')
    def cup(x,y,full=True,turn=0.):
        z=Z_+.001; K.lathe((x,y,z),(0,0,1),[(0,0),(0,.030),(.003,.032),(.006,.050),(.013,.072),(.015,.073),(.0145,.070),(.008,.046),(.006,.026),(.006,0)],48,'china'); K.lathe((x,y,z+.006),(0,0,1),[(0,0),(0,.022),(.004,.024),(.010,.033),(.028,.0405),(.054,.0420),(.0565,.0415),(.055,.0402),(.030,.0382),(.012,.030),(.008,0)],48,'china'); full and K.lathe((x,y,z+.006),(0,0,1),[(.046,.0398),(.0462,.036),(.0460,0)],40,'coffee'); a=turn; d=np.array([math.cos(a),math.sin(a),0]); K.tube(spl(np.array([[x,y,z+.050]+d*.0405-[0,0,0],[x,y,z+.054]+d*.060,[x,y,z+.036]+d*.066,[x,y,z+.020]+d*.036]),14),.0032,10,m='china'); b=turn+1.9; h=np.array([math.cos(b),math.sin(b),0]); P=np.array([[x,y,z+.0165]+h*l for l in(.030,.048,.066,.096)]); K.tube(P,[.0014,.0012,.0014,.0022],8,m='chrome'); K.lathe(P[0]+[0,0,.0004],(0,0,1),[(-.001,.0085),(.0006,.0095),(.0002,.006),(-.0006,0)],20,'chrome')
    for x,y,fl in((-.18,-.22,1),(-.02,-.24,1),(.14,-.21,1),(-.10,-.06,0),(.06,-.07,0),(.22,-.05,0),(.30,-.20,1)): cup(x,y,bool(fl),r.uniform(0,6.28))
    own('bread_',lambda:plain('st_bread',(.37,.150,.040),.50,coat=.15,var=.80,scale=30.,bump=.45)); own('steel_',lambda:MAT['tin']); K.lathe((-.50,-.10,Z_+.001),(0,0,1),[(0,0),(0,.095),(.004,.105),(.016,.150),(.020,.152),(.017,.146),(.008,.100),(.006,0)],56,'china')
    for i in range(7):                                                                # croissants
        a=r.uniform(0,6.28) if i>3 else i*1.57+.4; q=np.array([-.50,-.10,Z_+(.030 if i<4 else .068)])+[*(np.array([math.cos(a+1.3),math.sin(a+1.3)])*(.072 if i<4 else .030)),0]; crescent(K,q,a)
    [K.box((.55+r.normal(0,.002),-.16+r.normal(0,.002),Z_+.002+i*.0021),(.165,.165,.0018),rot('z',r.normal(.1,.03)),0,'cloth') for i in range(9)]
    K.lathe((.36,.12,Z_),(0,0,1),[(0,0),(0,.034),(.004,.040),(.030,.050),(.052,.046),(.056,.050),(.060,.049),(.054,.043),(.030,.046),(.008,.034),(.008,0)],40,'china'); [K.box((.36+r.normal(0,.016),.12+r.normal(0,.016),Z_+.046+r.uniform(-.006,.008)),(.017,.017,.012),rot('z',r.uniform(0,3))@rot('u',r.normal(0,.4)),.001,'cloth') for _ in range(14)]
    for sg in(1,-1):                                                                  # a folded card
        an=math.radians(14.); x,y=.60,.175; n_=np.array([0,-math.cos(an)*sg,math.sin(an)]); f=Fr((x,y,Z_+.160),n_); f.R=np.stack([np.array([-sg*1.,0,0]),n_,np.cross(np.array([-sg*1.,0,0]),n_)],1); h=.158/math.cos(an); K.add(f.pts([(-.118,.0006,-h),(.118,.0006,-h),(.118,.0006,0),(-.118,.0006,0)]),[[3,2,1,0]],'card_' if own('card_',lambda:plain('st_card',(.70,.66,.55),.75,var=.06,scale=9.)) else '',.5); K.add(f.pts([(-.118,0,-h),(.118,0,-h),(.118,0,0),(-.118,0,0)]),[[0,1,2,3]],'card_',.5)
        if sg>0: own('ink_',lambda:MAT['black']); words(K,f,'COFFEE',.034,0,-.062,.0010,'ink_',space=1.12); words(K,f,'on the house today',.0165,0,-.103,.0010,'ink_',space=1.02); quads2(K,f,[[(-.085,-.0765),(.085,-.0765),(.085,-.0750),(-.085,-.0750)]],.0010,'red'); words(K,f,'last day of the old line',.0105,0,-.132,.0010,'ink_',space=1.05)
    fin(c,'coffee_table',K); scan(c,'pot_enamel_01',(-.20,.14,Z_+.002),turn=35.,size=1.05); scan(c,'modified_thermos',(.10,.18,Z_+.002),turn=20.)
def stand(c):
    """board with two leaves that stands on the platform; one reads it from both sides (+y and -y); zero on the ground"""
    seed(123); K=HK(); w,h,b=.700,1.120,.050; an=math.radians(13.); own('chain_',lambda:MAT['iron'])
    for sg in(1,-1):
        n_=np.array([0,math.cos(an)*sg,math.sin(an)]); ux=np.array([sg*1.,0,0]); f=Fr((0,sg*.012,h*math.cos(an)+.012),n_); f.R=np.stack([ux,n_,np.array([0,-math.sin(an)*sg,math.cos(an)])],1); f.R[:,0]=np.cross(f.R[:,1],f.R[:,2])
        for u in(-w/2+b/2,w/2-b/2): bx(K,f,(u,-.0125,-h/2),(b,.025,h),.004,'shedd')
        for z,q in((-b/2,b),(-h+.135,b)): bx(K,f,(0,-.0125,z),(w-2*b,.025,q),.004,'shedd')
        bx(K,f,(0,-.0170,-.510),(w-2*b+.01,.008,.940),0,'shedd'); pw,ph=.560,.792; card(c,'print_stand_%d'%(sg>0),f.p(pw/2,-.0124,-.075-ph),-f.R[:,0]*pw,f.R[:,2]*ph,pic('poster_last'),wave=.0007,n=(7,9),seed_=7+sg); [K.lathe(f.p(x,-.0122,z),f.R[:,1],[(0,.006),(.0012,.0055),(.0022,.003),(.0026,0)],12,'steel') for x in(-pw/2+.02,pw/2-.02) for z in(-.095,-.075-ph+.02)]
    for x in(-.24,.24): K.cyl((x-.035,0,h*math.cos(an)+.013),(x+.035,0,h*math.cos(an)+.013),.0065,14,m='iron'); y0=(h-.42)*math.sin(an)+.0; t=np.linspace(-1,1,21); K.tube(np.c_[np.full(21,x*1.22),t*y0,.43+.05*t*t],.0030,8,m='chain_')
    fin(c,'stand',K)
def flower(n):
    def mk(c): seed(200+n); fin(c,'flowers',geranium(40+n*7))
    return mk
def bunting(c):
    """small flags for the last day of the old line, along the edge of the roof"""
    seed(121); K=HK(); r=house.g; [own('flag%d_'%i,lambda col=col,i=i:plain('st_flag_%d'%i,col,.85,var=.10,scale=60.)) for i,col in enumerate(((.42,.022,.018),(.72,.70,.64),(.030,.115,.060),(.62,.40,.045)))]; X=np.linspace(CX0+.06,CX1-.06,7); y0=CY0-.052; z0=2.90; k=0
    for a,b in zip(X[:-1],X[1:]):
        t=np.linspace(0,1,41); P=np.c_[a+(b-a)*t,np.full(41,y0),z0-.15*(1-(2*t-1)**2)]; K.tube(P,.0022,6,m='rope'); K.lathe((a,y0+.022,z0+.004),(0,-1,0),[(0,.0035),(.030,.0035),(.030,.007),(.032,0)],10,'steel'); n=int((b-a)/.235); d=(b-a)/n
        for i in range(n):
            x0,x1=a+(i+.13)*d,a+(i+.87)*d; zz=lambda x:z0-.15*(1-(2*(x-a)/(b-a)-1)**2); f0,f1=r.uniform(-.5,.5),r.uniform(-.035,.035); G_=np.zeros((7,5,3))
            for j in range(7):
                for l in range(5): q=j/6; s=l/4; x=x0+(x1-x0)*(.5+(s-.5)*(1-q)); G_[j,l]=(x+f1*q*.4,y0+.012*math.sin(q*2.6+f0*3+s*1.8)*q+f1*q,zz(x)*(1-q)+(zz((x0+x1)/2)-.215)*q)
            gr(K,G_,'flag%d_'%(k%4),.5,flip=True); k+=1
    K.lathe((X[-1],y0+.022,z0+.004),(0,-1,0),[(0,.0035),(.030,.0035),(.030,.007),(.032,0)],10,'steel'); fin(c,'bunting',K)
WEEDS=[('weed_plant_02','_a_LOD0'),('weed_plant_02','_c_LOD0'),('weed_plant_02','_e_LOD0'),('dandelion_01','_d_LOD0'),('grass_medium_02','_a$'),('grass_medium_02','_c$'),('grass_medium_02','_e$')]          # what grows behind the wall and at the foot of the fence
def weed(k): return lambda c:scan(c,WEEDS[k][0],(0,0,0),only=WEEDS[k][1])
JOBS=dict(plan=(plan,'station_plan'),list=(lending,'station_list'),clock=(clock,'station_clock'),clockwall=(clock_wall,'station_clock_wall'),hour=(hand_hour,'station_clock_hour'),minute=(hand_minute,'station_clock_minute'),bench=(bench,'station_bench'),benchhall=(bench_hall,'station_bench_hall'),cart=(cart,'station_cart'),bell=(bell,'station_bell'),lamp=(lamp,'station_lamp'),post=(post,'station_post'),pendant=(pendant,'station_pendant'),name=(name,'station_name'),namepost=(name_post,'station_name_post'),prints=(prints,'station_prints'),hallthings=(hall_things,'station_hall_things'),coffee=(coffee,'station_coffee'),flower0=(flower(0),'station_flowers_0'),flower1=(flower(1),'station_flowers_1'),bunting=(bunting,'station_bunting'),walllamp=(wall_lamp,'station_wall_lamp'),bin=(bin_,'station_bin'),stand=(stand,'station_stand'),**{'weed%d'%k:(weed(k),'station_weed_%d'%k) for k in range(7)})
