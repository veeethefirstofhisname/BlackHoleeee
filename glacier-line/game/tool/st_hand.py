"""what the people of the village hold in their hands: telephone (dark and with the camera on), paperback, newspaper, a hiker's stick, a walking pole, a fishing rod with its line and float, a football, a cup of coffee.
Models look along +y, right +x, up +z. Where a hand takes hold stands beside every shape and in core/gl_hands.h, which moves them. Shapes: st_things_kit.py; materials: st_things_mat.py (the same graphs); pictures: st_hand_art.py.
Books and newspapers are two halves that turn about the spine: their zero point is the spine at half the height, reading side +z, so closed halves touch and open ones lie beside each other"""
import sys; sys.path.insert(0,__file__.rsplit('/',1)[0]); from st_lib import *
TX=B+'assets/tx/st_hand_'; PIC=('front','back','inside_l','inside_r','cover','cover_back','page_0','page_1','screen')
MAT='case glass lens steel dark cork foam alu lime hazel iron brass blank thread red white line front back inside_l inside_r cover cover_back page_0 page_1 pages'.split(); N={n:i for i,n in enumerate(MAT)}
def library():
    from st_things_mat import metal,stuff,glow
    q=lambda n,*a,**k:metal('ha_'+n,*a,**{**dict(up=.10,film=.04,grime=.35),**k})
    q('case',(.030,.050,.054),.58,0.,0.,.10,chips=.20,chip=(.075,.095,.098),chipm=0.,grain=.00006,gs=1400.,spec=.4); q('glass',(.0075,.0078,.0085),.055,0.,1.,.04,chips=0.,film=.012,up=.02,grime=.1,spec=.6,scr=.25); q('lens',(.010,.011,.018),.03,0.,1.,.05,chips=0.,film=0.,up=0.,grime=0.,spec=.9)
    q('steel',(.52,.52,.51),.24,1.,0.,.05,chips=.1,chip=(.6,.6,.58),chipm=1.); q('dark',(.022,.022,.024),.36,0.,.2,.08,chips=.14,chip=(.09,.09,.09),chipm=0.); q('foam',(.030,.030,.032),.90,0.,0.,.12,chips=.10,chip=(.07,.07,.07),chipm=0.,grain=.0003,gs=700.,spec=.25)
    q('alu',(.36,.37,.385),.30,1.,.2,.06,chips=.2,chip=(.6,.6,.6),chipm=1.); q('lime',(.42,.50,.07),.34,0.,.4,.06,chips=.25,chip=(.55,.55,.54),chipm=.9); q('iron',(.18,.17,.16),.48,.9,0.,.14,chips=.4,chip=(.40,.39,.37),chipm=1.,rust=.10); q('brass',(.58,.40,.16),.36,1.,0.,.12,chips=.3,chip=(.75,.55,.25),chipm=1.,grime=.9)
    q('blank',(.012,.020,.016),.16,0.,.8,.06,chips=.06,chip=(.05,.05,.05),chipm=0.); q('thread',(.16,.035,.020),.25,0.,.7,.06,chips=0.); q('red',(.62,.045,.018),.26,0.,.6,.05,chips=.08); q('white',(.74,.72,.67),.30,0.,.5,.05,chips=.08); q('line',(.55,.60,.58),.22,0.,.3,.02,chips=0.,film=0.,up=0.)
    s=lambda n,*a,**k:stuff('ha_'+n,*a,**k)
    s('hazel','okoume_veneer',.6,(.40,.27,.165),.70,.55,.22,.42,.45,.30,.7,.45,(9.,520.),(.44,.32,.20),.60,(.035,.022,.014),.60,9.,.10,.03); s('cork','fine_grained_wood',.10,(1.,.80,.56),.85,.95,.06,.78,.3,0.,.8,.10,(40.,40.),(.62,.46,.30),.3,(.10,.065,.04),.45,14.,.08,.03)
    for n in('front','back','inside_l','inside_r','page_0','page_1'): s(n,TX+n+'.png',(1.,1.),(1,1,1),1.,1.,0.,.82,.25,0.,0.,.02,(60.,60.),(.66,.60,.48),.10,(.30,.24,.16),.04,7.,.02,.0)
    for n in('cover','cover_back'): s(n,TX+n+'.png',(1.,1.),(1,1,1),1.,1.,0.,.36,.45,.30,0.,.02,(60.,60.),(.80,.76,.68),.75,(.10,.085,.07),.12,9.,.03,.01)
    s('pages',TX+'page_edge.png',(.05,.010),(1,1,1),1.,1.,.02,.85,.25,0.,0.,.05,(60.,60.),(.66,.58,.44),.2,(.30,.23,.14),.15,9.,.03,.01)
    m,t=material('ha_screen'); i=t('TexImage'); i.image=bpy.data.images.load(TX+'screen.png',check_existing=True); i.image.colorspace_settings.name='sRGB'; t.t.links.new(t('UVMap').outputs[0],i.inputs[0]); t.surf(t('Emission',{0:i.outputs[0],1:.42})); return [bpy.data.materials['ha_'+n] for n in MAT]+[m,*borrow('table','china','coffee')]
SCREEN,CHINA,COFFEE=len(MAT),len(MAT)+1,len(MAT)+2
def rr(w,h,r,cx=0,cy=0,n=7): return [(cx+sx*(w/2-r)+r*math.cos(t),cy+sy*(h/2-r)+r*math.sin(t)) for sx,sy,a in((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)) for t in np.radians(np.linspace(a,a+90,n))]
def phone(K,on=False):
    """71 x 149 mm of glass in a case. Zero point in the middle, glass +z, top +y. Hands: at the long edges (x = +-.037) or, held across, at the short ones (y = +-.077)"""
    w,h=.0762,.1545; K.plate(rr(w,h,.0125),.0100,O=(0,0,-.0052),r=.0028,m=N['case'],seg=4)
    ring=rr(w-.0006,h-.0006,.0122); hole=rr(.0700,.1484,.0095); K.plate(ring,.0012,O=(0,0,.0046),holes=[hole],r=.0005,m=N['case']); K.plate(rr(.0698,.1482,.0094),.0006,O=(0,0,.0046),r=.0003,m=N['glass'],w=1.)
    if on: K.add([(x,y,.00535) for x,y in rr(.0668,.1450,.0070)],[[0,i,i+1,i+1] for i in range(1,27)],(0,0,1),uv=[(x/.0668+.5,y/.1450+.5) for x,y in rr(.0668,.1450,.0070)],m=SCREEN)
    K.lathe((0,.0672,.00520),(0,0,1),[(0,.0019),(.00006,.0017),(.00006,0)],18,N['lens'])                                                        # eye of the camera in front
    K.push(rot((0,1,0),180)); K.plate(rr(.0300,.0330,.008,-.0175,.0545),.0016,O=(0,0,.0050),r=.0008,m=N['glass'])
    for x,y,r in((-.0250,.0625,.0062),(-.0250,.0465,.0062),(-.0105,.0545,.0052)): K.lathe((x,y,.0064),(0,0,1),[(0,r+.0008),(.0014,r+.0008),(.0014,r-.0002),(.0008,r-.0006)],30,N['steel'],.0002); K.lathe((x,y,.0069),(0,0,1),[(0,r-.0003),(.0002,r-.0004),(.0002,0)],24,N['lens'],w=1.)
    K.lathe((-.0105,.0660,.0064),(0,0,1),[(0,.0022),(.0002,.0020),(.0002,0)],16,N['white']); K.pop()
    for y,l in((.030,.0110),(.004,.0085),(.018,.0085)): K.box((.0384 if l>.01 else -.0384,y,-.0002),(.0016,l*2 if l>.01 else l*1.5,.0030),r=.0007,m=N['case'],ce=.7)
    K.box((0,-.0771,-.0002),(.0092,.0010,.0030),r=.0004,m=N['dark']); [K.box((s*(.014+.0032*i),-.0772,-.0002),(.0014,.0008,.0014),r=.0003,m=N['dark']) for s in(-1,1) for i in range(4)]
def half(K,side,w,h,thick,Z,inn,out,edge,nx,ny,layers,cover=0.):
    """one half of a book or a newspaper. Z(x from the spine, y): how far the reading side lies behind the plane z = 0"""
    x=np.linspace(0,1,nx)**1.35*w; y=np.linspace(-h/2,h/2,ny); X,Y=np.meshgrid(x,y); z=Z(X,Y); ux=X/w; v=(Y+h/2)/h; flip=side<0
    top=np.stack([side*X,Y,z],-1); K.grid(top,np.stack([ux if side>0 else 1-ux,v],-1),m=inn,a=.5,flip=flip)
    for i in range(1,layers):                                                          # the sheets below: each lies a little beside the other
        d=-thick*i/layers; e=1+.0035*math.sin(i*2.3); K.grid(np.stack([side*X*e,Y+.0007*math.sin(i*4.1),z+d*(1+.18*np.sin(X*31+i)*(X/w))],-1),np.stack([ux if side>0 else 1-ux,v],-1),m=inn,a=.5,flip=flip)
    g=1+cover; bot=np.stack([side*X*g,Y*g,z-thick-(.0004 if cover else 0)],-1); K.grid(bot,np.stack([1-ux if side>0 else ux,v],-1),m=out,a=.5,flip=not flip,c=np.where((X>w*.985)|(np.abs(Y)>h*.493),.9,.5))
    if edge is not None:                                                               # a block of pages: its cut edges, and the cover bent round to the spine
        for q,fl in((np.s_[0,:],False),(np.s_[-1,:],True),(np.s_[:,-1],False)):
            a=top[q]; b=a.copy(); b[:,2]-=thick; l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(a,axis=0),axis=1))]; K.grid(np.stack([b,a]),np.stack([np.stack([l,0*l],-1),np.stack([l,0*l+thick],-1)]),m=edge,a=.5,flip=fl!=flip)
        a=top[:,0]; b=a.copy(); b[:,2]-=thick+.0004; b[:,1]*=g; K.grid(np.stack([b,a]),np.stack([np.stack([np.full(ny,.01),v[:,0]],-1),np.stack([np.full(ny,.03),v[:,0]],-1)]),m=out,a=.5,flip=not flip)
        r=bot.copy(); r[...,2]+=.00035; K.grid(r,np.stack([ux*0+.02,v*0+.02],-1),m=edge,a=.5,flip=flip)
def book_z(x,y): return -.0008-.0062*np.exp(-x/.0085)-.0026*(x/.108)**2-.0016*np.clip((x/.108-.55)/.45,0,1)**2*np.clip(y/.089,-1,1)
def paper_z(s):
    g=np.random.default_rng(4+s); P=g.uniform(-1,1,(7,4))
    def f(x,y):
        t=x/.290; u=y/.210; z=-.0008-.0018*np.exp(-x/.020)-.016*np.sin(math.pi*t)*(.55+.45*u)-.058*np.clip((u-.05)/.95,0,1)**1.8*(.35+.65*t)-.020*np.clip((-u-.25)/.75,0,1)**2; z-=.0045*(1-np.exp(-np.abs(y)/.010))*np.exp(-np.abs(y)/.05)
        return z-.0011*sum(np.maximum(0,np.sin(x*(14+9*a)+y*(11*b)+9*c)*np.sin(y*(13+8*d)+x*7*a+5*b)) for a,b,c,d in P)*(.3+.7*t)
    return f
def book(K,side):
    """a paperback of 108 x 178 mm, open at the middle. Hands: outer edge, x = +-.111, a little below the middle"""
    half(K,side,.108,.178,.0088,book_z,N['page_0'] if side<0 else N['page_1'],N['cover'] if side<0 else N['cover_back'],N['pages'],46,40,1,.010)
def paper(K,side):
    """the newspaper, 290 x 420 mm closed. Hands: outer edge, x = +-.288, y = -.03"""
    half(K,side,.290,.420,.0026,paper_z(side),N['inside_l'] if side<0 else N['inside_r'],N['front'] if side<0 else N['back'],None,56,80,4)
def paper_shut(K):
    """the same newspaper as it lies on a bench, closed, the title up. Lies on z = 0, top +y, the spine at -x. Hand: free edge, (.136,-.03,.004)"""
    w,h=.290,.420
    for i in range(6):
        x=np.linspace(0,1,34); y=np.linspace(0,1,44); X,Y=np.meshgrid(x,y); up=.0009*(i+1)+(.0011*i)*np.exp(-(1-X)/.12)*(.6+.4*np.sin(Y*7+i))+.0007*(np.sin(X*9+i*.4)*np.sin(Y*8+1)+1)+(.0035*np.exp(-((Y-.5)/.03)**2)*(i/5))+.010*(i/5)**2*np.clip((X-.70)/.30,0,1)**2*np.clip((.30-Y)/.30,0,1)
        P=np.stack([(X-.5)*w+.0022*math.sin(i*2.1)*X,(Y-.5)*h+.0018*math.sin(i*3.3),up],-1); uv=np.stack([X,Y],-1); K.grid(P,uv,m=N['front' if i==5 else 'inside_r'],a=.5,c=np.where((X>.985)|(Y<.012)|(Y>.988),.85,.5)); K.grid(P-[0,0,.0004],np.stack([1-X,Y],-1),m=N['back' if i==0 else 'inside_l'],a=.5,flip=True)
def stick(K):
    """hazel wood with a bent handle, an iron tip and three little plates of places where it has been. 91 cm; stands on its tip. Hand: on top of the handle, (0,-.045,.901), along y"""
    g=np.random.default_rng(2); z=np.linspace(.05,.846,60); L=[(.0022*math.sin(q*7.)+.0010*math.sin(q*23),.0018*math.cos(q*6.),q) for q in z]; R=.0480; e=np.array(L[-1])*[1,1,0]; L+=[(e[0]*(1-t/180),e[1]*(1-t/180)-R+R*math.cos(math.radians(t)),.852+R*math.sin(math.radians(t))) for t in np.arange(6,181,6)]+[(0,-2*R,.852-q) for q in(.010,.020,.030)]; L=np.array(L)
    r=np.interp(L[:,2],[.05,.85],[.0088,.0112]); r[60:]=.0114; r+=sum(.0011*np.exp(-((np.arange(len(L))-k)/1.1)**2) for k in(9,21,30,41,52))+g.normal(0,.00010,len(L)); K.tube(L,r,20,N['hazel'],c=.55)
    for k,a in((9,.8),(21,3.6),(30,5.2),(41,2.0),(52,4.4)): p=L[k]; K.lathe(p+[.0085*math.cos(a),.0085*math.sin(a),0],(math.cos(a),math.sin(a),.35),[(0,.0052),(.0020,.0044),(.0028,.0026),(.0026,0)],14,N['hazel'],.0006,a=.0)      # where twigs were cut away
    K.lathe((0,0,0),(0,0,1),[(0,.0012),(.010,.0042),(.0125,.0044),(.0125,.0072),(.060,.0101),(.0605,.0088)],28,N['iron'],.0004)
    for h,t in((.560,0),(.608,1),(.652,2)):
        c=np.interp(h,L[:60,2],L[:60,0]),np.interp(h,L[:60,2],L[:60,1]); rr_=np.interp(h,[.05,.85],[.0088,.0112])+.0004; H_=.0165; a0=math.pi/2; T=np.linspace(-1,1,15); U,V=np.meshgrid(T,T); f=np.sqrt(np.maximum(1-V**2/2,0)),np.sqrt(np.maximum(1-U**2/2,0)); A,Bz=U*f[0],V*f[1]; ph=a0+A*.95; rel=.0004*np.clip(1-np.abs(A+.25)*2.2-(Bz+.45)*.9,0,1)+.0004*np.clip(1-np.abs(A-.30)*2.4-(Bz+.45)*1.2,0,1); q=rr_+.0005+rel+.0005*(np.hypot(A,Bz)>.90)
        K.grid(np.stack([c[0]+q*np.cos(ph),c[1]+q*np.sin(ph),h+Bz*H_],-1),m=N['brass' if t!=1 else 'steel'],c=.45+.5*(rel>.0002),flip=True); [K.lathe((c[0]+q*0+(rr_+.0004)*math.cos(a0),c[1]+(rr_+.0004)*math.sin(a0),h+s*.0140),(0,1,0),[(0,.0014),(.0007,.0011),(.0010,0)],10,N['brass']) for s in(-1,1) for q in(0,)]
def pole(K):
    """a light walking pole: two tubes, a clamp, cork, a strap. 1.17 m. Hand: round the cork at (0,0,1.085), along z"""
    K.lathe((0,0,0),(0,0,1),[(0,.0010),(.004,.0026),(.018,.0032),(.018,.0052),(.070,.0062),(.0705,.0050)],24,N['iron'],.0004); K.lathe((0,0,.048),(0,0,1),[(0,.0064),(.004,.012),(.0045,.0255),(.0065,.0262),(.0080,.0255),(.0075,.013),(.012,.0072)],40,N['dark'],.0006)
    K.lathe((0,0,.066),(0,0,1),[(0,.0060),(.55,.0070)],28,N['alu']); K.lathe((0,0,.600),(0,0,1),[(0,.0078),(0,.0088),(.42,.0088)],28,N['alu'],.0004); [K.lathe((0,0,z0),(0,0,1),[(0,.0070+k),(0,.00725+k),(l,.00725+k),(l,.0070+k)],28,N['lime']) for z0,l,k in((.300,.060,0.),(.366,.008,0.),(.820,.070,.00175),(.896,.008,.00175))]
    K.lathe((0,0,.588),(0,0,1),[(0,.0080),(.002,.0118),(.030,.0118),(.034,.0092)],30,N['dark'],.0008); K.box((.0135,0,.603),(.0050,.0150,.0230),r=.0018,m=N['dark']); K.rod((0,-.0125,.603),(.013,-.0125,.603),.0022,12,N['steel'])
    z=np.array([1.012,1.018,1.040,1.052,1.070,1.082,1.100,1.112,1.128,1.140]); r=np.array([.0118,.0142,.0148,.0160,.0144,.0152,.0146,.0160,.0168,.0166]); from scipy.interpolate import CubicSpline as CS; Z=np.linspace(z[0],z[-1],46); K.lathe((0,0,0),(0,0,1),[(1.0119,.0090)]+list(zip(Z,CS(z,r)(Z)))+[(1.1405,.0100)],36,N['cork'],0.)
    K.lathe((0,0,.900),(0,0,1),[(.0115,.0090),(.012,.0122),(.110,.0128),(.1115,.0095)],32,N['foam'],.0012); K.lathe((0,0,1.139),(0,0,1),[(0,.0150),(.003,.0186),(.014,.0192),(.024,.0150),(.029,.0070),(.030,0)],36,N['dark'],.0015)
    s=line([(0,-.012,1.150),(.004,-.040,1.120),(.010,-.066,1.060),(.012,-.062,1.012),(.004,-.046,1.004),(-.007,-.040,1.030),(-.008,-.030,1.090),(-.002,-.012,1.146)],60); K.sweep(rect(.018,.0014,.0005),s,up=np.cross(np.gradient(s,axis=0),[1,.0,.12]),m=N['foam'],cap=None)
def rod(K):
    """2.4 m with its reel below. Zero point: the seat of the reel, where the right hand holds; +y to the tip, which stands at (0,2.060,-.062). Left hand: the crank at (-.062,.012,-.075)"""
    L=lambda y:np.array([0.,y,-.062*max(0,(y-.1)/1.96)**2.6]); K.lathe((0,-.340,0),(0,1,0),[(0,0),(.001,.0120),(.016,.0128),(.018,.0118),(.160,.0112),(.215,.0098)],32,N['cork'],.0015); K.lathe((0,-.352,0),(0,1,0),[(0,0),(.001,.0100),(.013,.0118),(.014,.0095)],28,N['dark'],.0012); K.lathe((0,-.126,0),(0,1,0),[(0,.0095),(.002,.0112),(.030,.0108),(.050,.0098),(.140,.0100),(.170,.0112),(.196,.0112),(.198,.0092)],32,N['dark'],.0010); K.lathe((0,.071,0),(0,1,0),[(0,.0095),(.004,.0116),(.040,.0110),(.066,.0066)],30,N['cork'],.0015)
    y=np.r_[np.linspace(.12,2.06,70)]; K.tube([L(q) for q in y],np.interp(y,[.12,1.0,2.06],[.0056,.0031,.0009]),14,N['blank']); K.lathe(L(1.04)-[0,.012,0],(0,1,0),[(0,.0032),(.001,.0040),(.026,.0040),(.027,.0031)],20,N['steel'],.0004)
    eyes=[(.46,.0135,.030),(.80,.0090,.021),(1.10,.0066,.015),(1.36,.0050,.011),(1.60,.0038,.0085),(1.84,.0030,.0066),(2.056,.0024,.0032)]; way=[(0,.062,-.076)]
    for q,r,d in eyes:
        c=L(q)-[0,0,d]; t=np.linspace(0,2*math.pi,25)[:-1]; K.tube([c+[r*math.cos(a),0,r*math.sin(a)] for a in t],.00075,8,N['steel'],close=True); way.append(tuple(c-[0,0,r*.55])); b=np.interp(q,[.12,1.0,2.06],[.0056,.0031,.0009])
        if q<2: [K.rod(L(q+s*.018)-[0,0,b],c+[0,0,r],.0008,8,N['steel']) for s in(-1,1)]; [K.lathe(L(q+s*.020)-[0,.007,0],(0,1,0),[(0,b*.96),(.0015,b+.0006),(.0125,b+.0006),(.014,b*.96)],16,N['thread'],.0003) for s in(-1,1)]
    K.tube(line(way,120),.00022,6,N['line'])
    K.box((0,.012,-.0125),(.010,.064,.0040),r=.0018,m=N['steel']); K.tube(bend([(0,.004,-.012),(0,.000,-.040),(0,-.004,-.062)],.02,8),.0048,14,N['dark']); K.lathe((0,-.036,-.076),(0,1,0),[(0,0),(.002,.012),(.016,.0205),(.050,.0215),(.056,.0200)],40,N['dark'],.0030); K.lathe((0,.022,-.076),(0,1,0),[(0,.0200),(.002,.0226),(.012,.0230),(.014,.0165),(.032,.0168),(.034,.0205),(.038,.0205),(.040,.0120),(.046,.0100),(.0475,0)],44,N['steel'],.0008); K.lathe((0,.0365,-.076),(0,1,0),[(0,.0166),(.001,.0184),(.0170,.0186),(.0175,.0166)],40,N['line'],.0008)
    t=np.radians(np.linspace(0,180,30)); K.tube([(.0235*math.cos(a),.040+.027*math.sin(a),-.076+.006*math.sin(a)) for a in t],.0011,8,N['steel']); K.rod((-.018,-.012,-.076),(-.040,-.012,-.076),.0032,14,N['steel']); K.tube(bend([(-.040,-.012,-.076),(-.043,-.012,-.076),(-.048,.018,-.075)],.004,5),.0028,12,N['steel']); K.lathe((-.046,.018,-.075),(-1,0,0),[(0,.0030),(.003,.0068),(.012,.0088),(.026,.0080),(.031,.0050),(.032,0)],26,N['foam'],.0014)
def cup(K):
    """a cafe cup with coffee, 60 mm high, stands on z = 0. The handle looks to +x. Hand: at the handle (.052,0,.033), along z"""
    K.lathe((0,0,0),(0,0,1),[(.0022,0),(.0022,.0200),(0,.0212),(0,.0236),(.0040,.0262),(.014,.0318),(.032,.0384),(.0600,.0418),(.0612,.0411),(.0600,.0394),(.034,.0360),(.015,.0290),(.0065,.0210),(.0055,0)],64,CHINA,.0010); K.lathe((0,0,.0465),(0,0,1),[(0,.0394),(.0002,.0386),(0,.0370),(0,0)],48,COFFEE)
    s=line([(.0375,0,.0490),(.0480,0,.0520),(.0600,0,.0450),(.0605,0,.0310),(.0520,0,.0205),(.0335,0,.0172)],40); K.sweep(fil([(.0036*math.cos(a),.0022*math.sin(a)) for a in np.arange(12)*math.pi/6],0,1),s,up=(0,1,0),m=CHINA,cap=.0006)
def shapes():
    return dict(hand_phone=phone,hand_phone_on=lambda K:phone(K,True),hand_book=lambda K:book(K,-1),hand_book_2=lambda K:book(K,1),hand_paper=lambda K:paper(K,-1),hand_paper_2=lambda K:paper(K,1),hand_paper_shut=paper_shut,hand_stick=stick,hand_pole=pole,hand_rod=rod,hand_cup=cup,
     hand_line=lambda K:K.rod((0,0,0),(0,0,-1),.00016,6,N['line']),
     hand_float=lambda K:(K.lathe((0,0,-.045),(0,0,1),[(0,.0010),(.018,.0014),(.024,.0050),(.040,.0088),(.0448,.0090)],24,N['white'],.0008),K.lathe((0,0,-.0002),(0,0,1),[(0,.0090),(.010,.0074),(.018,.0030),(.022,.0014),(.044,.0011),(.0445,0)],24,N['red'],.0008)))
def build():
    global rot,rect,line,bend,fil
    import st_things_kit as kit; rot,rect,line,bend,fil=kit.rot,kit.rect,kit.line,kit.bend,kit.fil; PY=B+'venv/bin/python'; art=H+'st_hand_art.py'
    if not all(os.path.exists(TX+n+'.png') for n in PIC): subprocess.run([PY,'-W','ignore',art],check=True)
    if not os.path.exists(TX+'page_edge.png'): subprocess.run([PY,'-c',"import numpy as np;from PIL import Image;g=np.random.default_rng(1);a=np.clip(g.normal(.0,.10,(128,1))+g.normal(0,.03,(128,256)),-.3,.3);Image.fromarray((np.clip(np.array([.78,.72,.60])*(1+a[...,None]),0,1)*255).astype('uint8')).save('%s')"%(TX+'page_edge.png')],check=True)
    if not os.path.exists(B+'assets/models/hand_football/hand_football.blend'):
        f=B+'assets/models/dirty_football/dirty_football.blend'; os.path.exists(f) or subprocess.run([PY,B+'py/phget.py','models','2k','dirty_football'],check=True)
        with bpy.data.libraries.load(f,link=False) as (a,b): b.objects=list(a.objects)
        o=max((o for o in b.objects if o and o.type=='MESH'),key=lambda o:len(o.data.polygons)); m=o.data; m.calc_loop_triangles(); n=len(m.loop_triangles); L=np.zeros(3*n,int); m.loop_triangles.foreach_get('loops',L); vi=np.zeros(3*n,int); m.loop_triangles.foreach_get('vertices',vi); v=np.zeros(3*len(m.vertices)); m.vertices.foreach_get('co',v); u=np.zeros(2*len(m.loops)); m.uv_layers.active.data.foreach_get('uv',u); np.savez(TX+'ball.npz',p=v.reshape(-1,3)[vi],uv=u.reshape(-1,2)[L]); [bpy.data.objects.remove(o) for o in list(b.objects) if o]; subprocess.run([PY,'-W','ignore',art,'football:'+TX+'ball.npz'],check=True)
    M=library()
    for i,(n,f) in enumerate(shapes().items()): K=kit.MK(60+i); f(K); kit.put(model(n),n,K,M); v=np.concatenate([l[0] for l in K.L]); print('  %-18s %7d faces  %s %s'%(n,sum(len(l[1]) for l in K.L),np.round(v.min(0),4).tolist(),np.round(v.max(0),4).tolist()),flush=True)
    o=scan(model('hand_ball'),'hand_football',(0,0,-.110)); print('  hand_ball',tuple(o.dimensions))                                                        # zero point in the middle
def place(b):
    for n in list(shapes())+['hand_ball']: b.model(n,'thing',[])
    b.slots(dry=['ha_'+n for n in('front','back','inside_l','inside_r','cover','cover_back','page_0','page_1','pages')],lamp=['ha_screen'])
    b.J['pictures'].update({'st_hand_front':'front page of the invented newspaper Valley Post, written and set for this game, with our own pictures of the valley','st_hand_back':'its last page: weather, small notices, a crossword','st_hand_inside_l':'its inner pages','st_hand_inside_r':'its inner pages','st_hand_cover':'cover of an invented novel, A Lamp at Elm Pass, a print made from our own picture of the village','st_hand_cover_back':'the back of that book','st_hand_page_0':'printed lines without letters','st_hand_page_1':'printed lines without letters','st_hand_page_edge':'cut edges of pages','st_hand_screen':'what the camera of the telephone shows: our own picture of the lake, nothing written','dirty_football_diff_2k':'a used football, scan of Poly Haven (CC0), painted black and white'})
if __name__=='__main__': run('hand',build,place)
