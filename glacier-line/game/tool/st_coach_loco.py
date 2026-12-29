"""the red engine 614 for the game. Its outside is the one of the film (glacier-line/blender/b_loco.py); the cabs are new (st_coach_cab.py) and everything that moves is a model of its own.
Written to b3d/lib/loco.blend, every top collection becomes game/pkg/<name>.glm:
  loco              body with both cabs                                                zero point: middle of the engine, top of the rails
  loco_bogie        frame, springs, brakes                                             middle of the bogie, top of the rails
  loco_wheels       one axle with two wheels, turns around x                           middle of the axle
  loco_panto_low    lower arm of the collector, points along +y                        lower hinge
  loco_panto_top    upper arm, points along +y                                         knee
  loco_panto_head   the two carbon strips, always level                                upper hinge
  loco_wiper_left, loco_wiper_right     hang down at rest, swing around y              pivot
  loco_lever_power, loco_lever_brake, loco_lever_air     stand upright, turn around x  hinge under the desk
  loco_reverser     handle that points forwards, turns around z                        foot
  loco_handbrake    wheel on the rear wall, looks along +y, turns around y             hub on the wall
  loco_needle, loco_needle_speed        point upwards, turn around y                   middle of the dial
Started by b3d/py/b_loco.py. NAME=_test writes lib/loco_test.blend instead"""
import sys; sys.path[:0]=[__file__.rsplit('/',1)[0],'/tmp/claude-0/s/952884577171/scratchpad/b3d/py']
from st_coach_kit import *; import st_coach_kit as KT
def coll(n): c=bpy.data.collections.new(n); assert c.name==n; bpy.context.scene.collection.children.link(c); return c
def own(name,K,M=None,sharp=32):
    """a kit built in the place where it stands on the engine (M) becomes a model with its zero point there"""
    rightway(K); a=K.arrays(); M=at4(0,0,0) if M is None else M; a['v']=((a['v'].astype(float)-M[:,3])@M[:,:3]).astype(np.float32); c=coll(name); kitmesh(name+'_parts',a,MT,c,sharp=sharp); print('MODEL',name,'triangles',int((a['q'][:,3]!=a['q'][:,2]).sum()+len(a['q'])),flush=True); return c
def roofmetal(name):
    """bare metal paint of the roofs: soft sheen, soot from the collectors, rubbed spots"""
    m,t=material(name); P=OBJ(t); n=noise(t,P,2.1,8.,.66); st=noise(t,t('Mapping',{0:P,3:(5.,.9,5.)}),1.,7.,.65); f=noise(t,P,34.,4.,.7); d=t.math('ADD',t.math('MULTIPLY',t.ramp(n,[(.40,0),(.72,1)]),.55),t.math('MULTIPLY',t.ramp(st,[(.50,0),(.74,1)]),.45),clamp=True); c=t.mix(d,t.mix(t.ramp(f,[(.35,0),(.7,1)]),(.50,.50,.495),(.62,.62,.61)),(.115,.098,.082)); c=t.mix(t.math('MULTIPLY',t.ramp(noise(t,P,11.,3.),[(.70,0),(.73,1)]),.5),c,(.06,.05,.042))
    t.surf(t('BsdfPrincipled',{'Base Color':c,'Metallic':t.math('SUBTRACT',.80,t.math('MULTIPLY',d,.6)),'Roughness':t.math('ADD',.34,t.math('MULTIPLY',d,.34)),'Normal':t('Bump',{'Height':t.math('ADD',n,t.math('MULTIPLY',f,.25)),'Strength':.10,'Distance':.02})})); return m
def headlamp(name):
    """mirror of a burning lamp: 'a' grows towards the filament"""
    m,t=material(name); a=ATT(t,'a'); e=t('Emission',{'Color':t.ramp(a,[(0,(1.,.50,.18)),(.5,(1.,.68,.34)),(1,(1.,.86,.62))]),'Strength':t.ramp(a,[(0,.10),(.45,.75),(.80,3.2),(1,16.)]) if False else t.math('ADD',.10,t.math('MULTIPLY',t.math('POWER',a,3.2),15.))}); g=t('BsdfGlossy',{'Color':(.86,.84,.78,1),'Roughness':.12}); t.surf(t('AddShader',{0:e,1:t('MixShader',{0:t.math('POWER',a,3.),1:g,2:t('BsdfGlossy',{'Color':(0,0,0,1),'Roughness':.5})})})); return m          # solid black: a transparent one became a hole in the game
def inner(name):
    """cab walls in pale green, the machine room behind them in the dark"""
    m,t=material(name); y=t('SeparateXYZ',{0:OBJ(t)}).outputs[1]; k=t.math('GREATER_THAN',t.math('ABSOLUTE',y),4.030); t.surf(t('BsdfPrincipled',{'Base Color':t.mix(k,(.012,.012,.013),(.285,.335,.280)),'Roughness':.55})); return m
reset(); C=coll('loco'); g=np.random.default_rng(614)
MN=['red','white','grey','roof','rubber','chrome','under','galv','spring','frame','dark','porcelain','pane','lens','bulb','cablamp','tail','cab','desk','seat','black','gold','blue','tyre','cable','lettering','blind','paper','brass','tyrgrey','panel','floor','ceiling','wrinkle','green','yellow','sheet','coffee','redink']
MT=[paint('loco_red',(.46,.0050,.0066),.22,.90,dirt=.30,z0=1.0,z1=2.1,streak=.30,dust=(.105,.040,.028),chips=.24,fade=.20,chip=(.36,.15,.12),wave=.0050,bugs=1.),paint('loco_white',(.60,.59,.555),dirt=.60,z0=.9,z1=1.6,streak=.5,dust=(.13,.095,.065),chips=.5,chip=(.16,.10,.07),wave=.003),paint('loco_grey',(.027,.030,.035),.40,.30,dirt=.50,z0=.1,z1=1.25,dust=(.088,.073,.058),streak=.70,chips=.60,fade=.55,chip=(.095,.082,.068),wave=.004),roofmetal('loco_roof'),plain('rubber',(.012,.012,.012),.55,spec=.35),steel('chrome',(.70,.70,.69),.16),grime('under',(.028,.029,.031),(.120,.088,.060),amt=.46,rough=.55,metal=.20),steel('galv_part',(.46,.47,.47),.42),grime('spring',(.046,.049,.053),(.120,.092,.066),amt=.42,rough=.44,metal=.30),paint('roof_frame',(.50,.46,.36),.5,.0,dirt=.62,z0=3.3,z1=4.2,dust=(.15,.105,.07),streak=.5),plain('grille',(.085,.066,.050),.7,.25,var=.35,scale=40.),glazed('insulator',(.19,.17,.155)),pane('cab_glass',(.74,.84,.80),1.25),pane('lens',(.97,.97,.95),film=.02),headlamp('bulb'),plain('cab_lamp',(.55,.55,.52),.5),plain('tail',(.20,.004,.004),.12,coat=.8),inner('cab_wall'),plain('desk',(.07,.085,.08),.5),plain('driver_seat',(.09,.045,.025),.8),plain('black_paint',(.015,.015,.016),.35),plain('gold',(.62,.33,.018),.42,var=.25,scale=60.),plain('blue',(.010,.10,.36),.4),steel('tyre',(.42,.40,.38),.34),plain('hose',(.018,.018,.018),.48),plain('lettering',(.80,.79,.76),.45),plain('blind',(.035,.12,.075),.7),plain('paper',(.62,.60,.48),.8),steel('brass',(.70,.50,.22),.3),grime('collector',(.020,.021,.023),(.10,.085,.07),amt=.16,rough=.34,metal=.55),
    # inside of the cab. The names begin like old ones on purpose: looks.py keeps cab_wall, desk and paper dry in the rain. .001 panels, .002 floor, .003 ceiling, .004 yellow, .005 green buttons, .006 coffee; desk.001 wrinkle paint; tail.001 red ink
    plain('cab_wall.001',(.405,.415,.365),.42,coat=.15,var=.03),plain('cab_wall.002',(.040,.043,.045),.62,bump=.35,scale=900.,var=.30),plain('cab_wall.003',(.56,.56,.52),.60),plain('desk.001',(.0125,.0125,.0130),.60,bump=.70,scale=1500.,spec=.45),plain('cab_wall.005',(.012,.26,.075),.30,coat=.5),plain('cab_wall.004',(.62,.42,.02),.5),plain('paper.001',(.68,.67,.62),.45,coat=.2),plain('cab_wall.006',(.020,.009,.004),.12,coat=.6),plain('tail.001',(.42,.014,.012),.75,spec=.3)]
MI={n:i for i,n in enumerate(MN)}; MI['redplain'],MI['ink']=MI['tail'],MI['rubber']; mi=MI.__getitem__; KT.use(mi)
W,RC,F,ZB,R1=1.325,.40,6.15,2.28,9.; ZR,ZW,ZG=3.36,1.30,1.185                     # red top, white band
sa=(W-RC)/(R1-RC); al=np.arcsin(sa); L1=R1*al; L2=RC*(np.pi/2-al); y1=F-R1*(1-np.cos(al)); ys=y1-RC*np.cos(al); UT=2*(L1+L2)+2*ys; US=L1+L2-ys+0.; D0=ys-(L1+L2)*-1   # u on the side = s + L1+L2+ys-F
us=lambda s:L1+L2+ys-F+s
def setback(z): return .15*.04*np.log1p(np.exp(np.clip((z-ZB)/.04,-50,50)))
def plan(u,W=W,RC=RC,F=F,ye=None):
    a=np.abs(u); sg=np.sign(u)+(u==0); rear=(a>UT/2) if ye is None else np.zeros(len(a),bool); a=np.where(rear,UT-a,a); sa=(W-RC)/(R1-RC); al_=np.arcsin(sa); yk=F-R1*(1-np.cos(al_)); yc=yk-RC*np.cos(al_)
    fr=a<L1; th=np.where(fr,a/L1*al_,np.minimum(al_+(a-L1)/L2*(np.pi/2-al_),np.pi/2)); x=np.where(fr,R1*np.sin(th),(W-RC)+RC*np.sin(th)); y=np.where(fr,F-R1+R1*np.cos(th),yc+RC*np.cos(th)); side=a>L1+L2; q=a-L1-L2
    y=np.where(side,yc-q if ye is None else yc-q*(yc-ye)/(ys-ye),y); s=np.where(rear,-1.,1.); return -sg*x,y*s,np.cos(th)*s
def body(U): x,y,ny=plan(U[:,0]); return np.stack([x,y-setback(U[:,1])*ny,U[:,1]],1)
S=Skin(body); K=Kit()
BLK=seal(.030,.014,.004)
def window(loop,depth=.022,m='pane',rub=True,inner=None):
    S.rim(K,loop,0,-.05,mi('rubber')); 
    if rub: S.gasket(K,loop,BLK,mi('rubber'))
    S.surface('pane',loop,[MT[mi(m)]],C,h=.06,off=-.0126)   # .6 mm behind the back of its rubber, both lay in one plane
holes=[]; panes=[]
for e in(0,1):
    q=(lambda a:a) if e==0 else (lambda a:UT-a)
    for sg in(-1,1):
        def R(u0,v0,u1,v1,r): a,b=sorted((sg*q(u0),sg*q(u1))); return rrect(a,v0,b,v1,r)
        w=[R(.095,2.315,.985,3.315,.115),R(1.060,2.335,1.530,3.310,.10)]; panes+=w; holes+=w; holes.append(R(us(.80),1.335,us(1.52),3.245,.045))
SIDE={-1:[(us(2.45),us(3.65)),(us(8.10),us(9.20))],1:[(us(3.1),us(4.2)),(us(7.6),us(8.8))]}
for sg in(-1,1):
    for a,b in SIDE[sg]: l=rrect(*((a,2.42,b,3.265) if sg<0 else (-b,2.42,-a,3.265)),.075); panes.append(l); holes.append(l)
S.surface('shell',rrect(-UT,ZG,UT,ZR),[MT[0],MT[1]],C,holes=holes,regions=[rrect(-UT,ZG,UT,ZW)],h=.055)
S.surface('lining',rrect(-UT,1.25,UT,3.34),[MT[mi('cab')]],C,holes=holes,h=.09,off=-.05)
for l in panes: window(l); S.gasket(K,l,[(-.005,-.046),(.020,-.046),(.0225,-.0515),(.018,-.0575),(.003,-.0585),(-.005,-.0550)],mi('rubber'))
for z,h0,hh in((ZG-.008,.010,.016),(ZR+.004,.008,.014)):       # drip edge and roof joint
    u=np.linspace(-UT,UT,900); P=S.P(np.stack([u,np.full(900,z)],1)); N=S.N(np.stack([u,np.full(900,min(z,ZR-.01))],1)); pr=np.array([(-.02,-hh/2),(h0,-hh/2),(h0,hh/2),(-.02,hh/2)]); K.sweep(pr,[(p,n,np.array([0,0,1.])) for p,n in zip(P,N)],m=mi('galv' if z<2 else 'roof'))
# doors with rails, handle, window; mirror shields
for e in(0,1):
    for sg in(-1,1):
        q=(lambda a:sg*us(a)) if e==0 else (lambda a:sg*(UT-us(a)))
        def R(s0,v0,s1,v1,r): a,b=sorted((q(s0),q(s1))); return rrect(a,v0,b,v1,r)
        lp=R(.80,1.335,1.52,3.245,.045); S.rim(K,lp,0,-.053,mi('red')); wl=R(.93,2.42,1.39,3.10,.07); S.surface('door',R(.803,1.338,1.517,3.242,.045),[MT[0]],C,holes=[wl],h=.08,off=-.034); S.gasket(K,wl,seal(.028,-.034+.014,.004),mi('rubber')); S.rim(K,wl,-.034,-.07,mi('rubber')); S.surface('pane',wl,[MT[mi('pane')]],C,h=.1,off=-.045); S.gasket(K,R(.835,1.37,1.485,3.21,.05),[(-.004,-.036),(.004,-.036),(.004,-.030),(-.004,-.030)],mi('red'))
        # its inner side: lining, frame round the window, lock with its handle, rail, seal towards the wall
        S.gasket(K,lp,[(-.026,-.0475),(.022,-.0475),(.024,-.0520),(.020,-.0560),(-.012,-.0580),(-.022,-.0545)],mi('rubber')); li=R(.815,1.350,1.505,3.230,.040); S.surface('door_in',li,[MT[mi('panel')]],C,holes=[wl],h=.08,off=-.064); S.rim(K,li,-.036,-.064,mi('panel')); S.gasket(K,wl,[(-.004,-.0630),(.028,-.0630),(.030,-.0670),(.026,-.0710),(.0,-.0710),(-.004,-.0690)],mi('chrome')); S.gasket(K,R(.850,1.400,1.470,2.330,.030),[(-.004,-.0635),(.004,-.0635),(.0025,-.0655),(-.0025,-.0655)],mi('panel'))
        # fi: a place on the lining seen from inside: point, right, up, towards the cab
        def fi(a,z): p,Rm=S.frame(q(a),z); n=-Rm[:,1]; up=Z-n*n[2]; up/=np.linalg.norm(up); return p+n*.064,np.cross(up,n),up,n
        p,ex,up,n=fi(1.420,2.300); plate(K,p,ex,.075,.190,.022,'black',.008,ez=up); K.lathe(p+n*.022,n,[(0,.021),(.006,.021),(.008,.012),(.030,.0105)],28,mi('chrome')); e_=S.at(q(1.300),2.30,0)-S.at(q(1.420),2.30,0); e_/=np.linalg.norm(e_); K.tube(bend([p+n*.030,p+n*.052,p+n*.052+e_*.125],.016,7),.0088,16,mi('chrome')); plate(K,p+n*.022-up*.055,ex,.018,.030,.004,'chrome',.004,ez=up); K.box(p+n*.0262-up*.055,(.0022,.0008,.011),np.stack([ex,n,up],1),m=mi('dark')); [screw(K,p+n*.022+ex*a_+up*b_,n,.0036) for a_ in(-.029,.029) for b_ in(-.086,.086)]
        a_,b_=S.at(q(.905),2.46,-.064),S.at(q(1.36),2.46,-.064); grab(K,a_,b_,n,.0105,'chrome',.050); p,ex,up,n=fi(1.16,3.165); plate(K,p,ex,.300,.052,.0016,'black',.004,ez=up); label(K,'OPEN ONLY WHEN THE TRAIN STANDS',p+n*.0016,ex,.0108,'lettering',ez=up)
        for z in(1.46,2.02): K.box(S.at(q(.832),z,-.066),(.030,.014,.085),S.frame(q(.832),z)[1],.004,mi('black'))
        # pocket for papers, open at the top, with an old newspaper and a folder in it
        p,ex,up,n=fi(1.16,1.620); B_=np.stack([ex,n,up],1); plate(K,p-up*.02,ex,.420,.240,.004,'panel',.012,ez=up); K.box(p+n*.028-up*.06,(.42,.004,.17),B_,bev=.0015,m=mi('black')); [K.box(p+n*.014+ex*x_*.208-up*.06,(.004,.028,.17),B_,bev=.0015,m=mi('black')) for x_ in(-1,1)]; K.box(p+n*.014-up*.143,(.42,.030,.004),B_,bev=.0015,m=mi('black'))
        for x_,z_,w_,h_,o_,t_,c_ in((-.070,.000,.215,.250,.0105,.0050,'sheet'),(.085,-.012,.170,.230,.0190,.0026,'blue')): a_=math.radians(-1.6 if c_=='sheet' else 1.1); r_,u_=ex*math.cos(a_)+up*math.sin(a_),up*math.cos(a_)-ex*math.sin(a_); K.box(p+n*o_+ex*x_+up*z_,(w_,t_,h_),np.stack([r_,n,u_],1),bev=.0008,m=mi(c_))
        for s,z0,z1 in((.735,1.36,2.66),(1.60,1.36,2.98)): K.tube(bend([S.at(q(s),z0,0),S.at(q(s),z0,.065),S.at(q(s),z1,.065),S.at(q(s),z1,0)],.045),.0135,10,mi('chrome')); [K.lathe(S.at(q(s),z,-.002),S.N([[q(s),z]])[0],[(0,.03),(.008,.03),(.012,.02),(.012,.0)],14,mi('chrome')) for z in(z0,z1)]
        p,Rm=S.frame(q(1.40),1.93); K.lathe(p-Rm[:,1]*.034,Rm[:,1],[(0,.028),(.012,.028),(.016,.014),(.05,.012),(.05,0)],16,mi('chrome')); K.box(p+Rm[:,1]*.018,(.024,.014,.15),Rm,.005,mi('chrome'))
        # shield panel on two bars
        l=R(.52,2.41,1.165,3.155,.085); T=Skin(lambda U:S.P(U)+S.N(U)*.105); 
        if True:
            T.surface('shield_panel',l,[MT[0]],C,h=.1); T.surface('shield_panel',l,[MT[mi('chrome')]],C,h=.1,off=-.028); T.rim(K,l,0,-.028,mi('red')); T.gasket(K,l,[(.006*np.cos(a),-.014+.018*np.sin(a)) for a in np.linspace(0,2*np.pi,8,endpoint=False)],mi('red'))
            pa,pb=S.at(q(.49),2.28,.075),S.at(q(.49),3.31,.075); K.cyl(pa,pb,.013,10,m=mi('red'))
            for z in(2.33,2.62,2.95,3.25): K.box(S.at(q(.49),z,.036),(.03,.075,.035),S.frame(q(.49),z)[1],.004,mi('red'))
            for z in(2.50,3.055): K.cyl(S.at(q(.49),z,.105),S.at(q(1.13),z,.122),.014,10,m=mi('red'))
# cab roofs
ye=4.13
def roofskin(U):
    ph=U[:,1]*np.pi/2; k=1-np.cos(ph); x,y,ny=plan(U[:,0],W-.47*k,RC+.34*k,F-.72*k,ye); return np.stack([x,y-setback(ZR)*ny*(1-.0*k),ZR+.36*np.sin(ph)],1)
T=Skin(roofskin); ue=L1+L2+ys-ye
nu,nw=150,14; uu=np.linspace(-ue,ue,nu); ww=np.linspace(0,1,nw); U=np.stack(np.meshgrid(uu,ww),-1).reshape(-1,2); P=T.P(U); N=T.N(np.stack([U[:,0],np.clip(U[:,1],.004,.996)],1))
for s in(1,-1):
    f=np.array([1.,s,1.]); fl_=lambda A:(A*f).reshape(nw,nu,3)[:,::s].reshape(-1,3); o=mesh('cab_roof',fl_(P),grid=(nw,nu),mat=MT[mi('roof')],coll=C); o.data.normals_split_custom_set_from_vertices(fl_(N)); top=(P[-nu:]*f)[::s]; n=nu; ce=np.array([[0,s*5.0,ZR+.363]]); i=np.arange(n-1); mesh('cab_top',np.concatenate([top,ce]),np.concatenate([np.stack([i,i+1,np.full(n-1,n)],1),[[n-1,0,n]]]),mat=MT[mi('roof')],coll=C)
    # closing wall towards the grilles
    j=np.arange(nw); lf=P.reshape(nw,nu,3)[:,0]*f; rt=P.reshape(nw,nu,3)[:,-1]*f; pl=np.concatenate([lf,rt[::-1]])[::s]; c=pl.mean(0)[None]; n=len(pl); i=np.arange(n); mesh('cab_back',np.concatenate([pl,c]),np.stack([i,(i+1)%n,np.full(n,n)],1),mat=MT[mi('roof')],coll=C,smooth=False)
# grille section
X0,Z0,X1,Z1=1.300,3.375,.905,3.745; sl=np.array([X0-X1,Z1-Z0]); LL=np.hypot(*sl); 
K.box((0,0,Z1-.02),(2*X1+.02,2*ye,.04),m=mi('roof')); K.box((0,0,ZR+.005),(2*W-.02,2*ye,.012),m=mi('roof'))
for sd in(-1,1):
    a=np.array([0,1.,0]); up=np.array([-sd*(X0-X1),0,Z1-Z0])/LL; nn=np.array([sd*(Z1-Z0),0,(X0-X1)])/LL; Rm=np.stack([a,nn,up],1); O=np.array([sd*X0,0,Z0]); at=lambda y,q,o=0.:O+a*y+up*q+nn*o
    for y0,y1,n,mid in((1.95,ye-.02,3,0),(-1.30,1.95,6,1),(-ye+.02,-1.30,4,0)):
        w=(y1-y0)/n; K.box(at((y0+y1)/2,LL/2,-.045),(y1-y0,.01,LL),Rm,m=mi('dark'))
        if mid:
            K.box(at((y0+y1)/2,LL*.76,-.006),(y1-y0,.03,LL*.46),Rm,.004,mi('frame')); K.box(at((y0+y1)/2,.025,-.006),(y1-y0,.03,.05),Rm,.004,mi('frame'))
            for i in range(n+1): K.box(at(y0+w*i,LL*.30,-.006),(.085,.03,LL*.5),Rm,.004,mi('frame'))
            for i in range(n):
                for z in np.linspace(.07,LL*.5,9): K.box(at(y0+w*(i+.5),z,-.028),(w-.08,.022,.004),Rm@np.array([[1,0,0],[0,.8,-.6],[0,.6,.8]]),m=mi('dark'))
        else:
            for i in range(n):
                c=y0+w*(i+.5); 
                for zz,h in((.022,.044),(LL-.022,.044)): K.box(at(c,zz,.006),(w-.012,.034,h),Rm,.005,mi('frame'))
                for u in(-1,1): K.box(at(c+u*(w/2-.028),LL/2,.006),(.044,.034,LL-.09),Rm,.005,mi('frame'))
                for z in np.linspace(.055,LL-.055,21): K.box(at(c,z,-.020),(w-.10,.020,.0035),Rm@np.array([[1,0,0],[0,.8,-.6],[0,.6,.8]]),m=mi('dark'))
                for u in(-.32,.32): K.box(at(c+u*w,.0,.018),(.05,.03,.06),Rm,.005,mi('frame')); K.cyl(at(c+u*w,LL-.02,.02),at(c+u*w,LL-.02,.034),.010,8,m=mi('galv'))
        for yy in(y0,y1): K.box(at(yy,LL/2,-.0),(.022,.06,LL+.01),Rm,.004,mi('frame'))
    # pipes and cable duct along the edge
    for x,z,r in((X1+.03,Z1+.035,.015),(X1-.03,Z1+.030,.011),(X1-.085,Z1+.035,.017)): yy=np.linspace(-ye+.1,ye-.1,60); K.tube(np.stack([np.full(60,sd*x),yy,z+.004*np.sin(yy*2.1+x*40)],1),r,8,mi('under'))
    for y in np.arange(-3.9,4.,.65): K.box((sd*(X1-.03),y,Z1+.02),(.17,.035,.035),bev=.004,m=mi('frame'))
def insul(p,h,r=.055,n=5,m='porcelain',d=(0,0,1)):
    pr=[(0,r*.55)]; 
    for i in range(n): x=h*(i+.5)/n; w=h/n; pr+=[(x-w*.36,r*.48),(x-w*.12,r),(x+w*.10,r*.96),(x+w*.32,r*.48)]
    K.lathe(p,d,pr+[(h,r*.55)],18,mi(m)); K.cyl(np.asarray(p)+np.asarray(d)*(h-.004),np.asarray(p)+np.asarray(d)*(h+.018),r*.62,12,m=mi('galv'))
def panto(y0,h,dr,L=1.55,U=1.76,off=-.18,tip=False,zs=0.,move=False):
    """single arm collector on four insulators; dr = direction in which the knee points. move: arms and head become models"""
    zb=Z1+.225; m,c=mi('tyrgrey'),mi('galv'); J=(Kit(),Kit(),Kit()) if move else (K,K,K); lo,up,he=J
    for x in(-.48,.48):
        for y in(-.42,.42): insul((x,y0+y,Z1+zs),.20-zs)
        K.box((x,y0,zb+.02),(.055,1.02,.045),bev=.006,m=m)
    for y in(-.42,.42): K.box((0,y0+y,zb+.02),(1.02,.055,.045),bev=.006,m=m)
    A=np.array([0,y0+dr*-.36,zb+.09]); top=np.array([0,y0+dr*off,h-.115]); d=top-A; D=np.linalg.norm(d); D=min(D,L+U-.02); ca=(L*L+D*D-U*U)/(2*L*D); an=np.arctan2(d[2],d[1]*dr)-np.arccos(np.clip(ca,-1,1)); B=A+np.array([0,dr*np.cos(an)*L,np.sin(an)*L]); a2=np.arctan2(top[2]-B[2],(top[1]-B[1])*-dr)
    lo.cyl(A+[-.40,0,0],A+[.40,0,0],.034,28,m=m); lo.cyl(A,B,.045,28,r1=.036,m=m); lo.cyl(B+[-.17,0,0],B+[.17,0,0],.030,24,m=m); lo.box(B,(.12,.10,.10),bev=.02,m=m)
    if move:
        for x in(-1,1): K.box(A+[x*.415,0,-.030],(.030,.085,.115),bev=.006,m=m); K.lathe(A+[x*.430,0,0],(x,0,0),[(0,.034),(.012,.034),(.014,.018),(.022,.018),(.022,0)],24,c); lo.box(A+[x*.30,-dr*.020,.030],(.036,.090,.080),bev=.008,m=m); up.lathe(B+[x*.172,0,0],(x,0,0),[(0,.034),(.010,.034),(.012,.016),(.020,.016),(.020,0)],22,c)          # bearings
    for x in(-1,1): up.cyl(B+[x*.13,0,0],top+[x*.46,0,0],.019,20,r1=.015,m=m); K.cyl(A+[x*.30,dr*.16,.02],A+[x*.30,dr*.58,-.015],.032,20,m=c); K.cyl(A+[x*.30,0,.0],A+[x*.30,dr*.18,.02],.016,14,m=m)
    lo.cyl(A+[.11,dr*.30,-.03],B+[.09,dr*.085,-.075],.013,14,m=m); up.cyl(B+[0,-dr*.05,.05],top+[0,dr*.05,-.02],.008,12,m=m); (up if move else K).cyl(top+[-.50,0,0],top+[.50,0,0],.017,18,m=m)
    for q in(-.18,.18):
        x=np.linspace(-1,1,41); X=x*.93; Zz=-np.clip(np.abs(x)-.60,0,1)**1.55*1.05; pp=np.stack([X,np.full(41,top[1]+q),h-.018+Zz],1); he.tube(pp,.014,14,m); he.box((0,top[1]+q,h-.013),(1.06,.040,.024),bev=.004,m=mi('dark')); 
        for u in(-1,1): he.cyl(top+[u*.46,0,0],(u*.46,top[1]+q,h-.035),.010,12,m=m); he.cyl((u*.46,top[1]+q,h-.10),(u*.46,top[1]+q,h-.03),.018,20,m=c)
    for u in(-1,1): he.cyl((u*.46,top[1]-.18,h-.05),(u*.46,top[1]+.18,h-.05),.009,12,m=m)
    if move: [he.lathe(top+[u*.485,0,0],(u,0,0),[(0,0),(0,.026),(.016,.026),(.019,.014),(.019,0)],20,c) for u in(-1,1)]; [he.box((x,top[1]+q,h-.0015),(.004,.0405,.0035),m=c) for q in(-.18,.18) for x in(-.35,0.,.35)]          # joints between the pieces of carbon
    if tip:                                                                          # painted guard on the folded knee, as on the real engine
        K.lathe(B+[-.095,dr*.075,.012],(1,0,0),[(0,0),(0,.070),(.010,.080),(.088,.080),(.088,.083)],24,mi('red')); K.lathe(B+[-.007,dr*.075,.012],(1,0,0),[(0,.083),(.070,.080),(.090,.069),(.092,0)],24,mi('gold')); K.cyl(B+[-.14,0,0],B+[.14,0,0],.040,14,m=m)
    fl=spl([A+[.2,0,.02],A+[.24,dr*.25,.10],A*.4+B*.6+[.10,0,.09],B+[.12,0,.05]],24); lo.tube(fl,.008,10,mi('brass'))
    if move:
        y1,y2=(0,180) if dr>0 else (180,0); d1,d2=math.degrees(an),math.degrees(a2); print('PANTO hinge',A.round(4).tolist(),'knee',B.round(4).tolist(),'top',top.round(4).tolist(),'angles',round(d1,3),round(d2,3)); own('loco_panto_low',lo,at4(*A,y1,d1)); own('loco_panto_top',up,at4(*B,y2,d2)); own('loco_panto_head',he,at4(*top))
panto(4.60,Z1+.225+.09+.018+.115,1,off=-.571,tip=True,zs=-.022); panto(-2.60,5.95,-1,move=True)
# high voltage gear between the collectors
for x in(-.27,.27):
    for y in np.arange(-1.7,1.9,.7): insul((x,y,Z1),.17,.045,4)
    yy=np.linspace(-1.9,2.0,24); K.tube(np.stack([np.full(24,x),yy,np.full(24,Z1+.20)],1),.014,8,mi('brass' if x>0 else 'under'))
K.box((0,.35,Z1+.10),(.62,.95,.20),bev=.02,m=mi('roof')); insul((-.10,.20,Z1+.20),.30,.075,6); insul((.12,.52,Z1+.20),.30,.075,6); K.cyl((-.10,.20,Z1+.53),(.12,.52,Z1+.53),.026,10,m=mi('galv')); K.box((0,-.95,Z1+.09),(.55,.50,.18),bev=.025,m=mi('frame')); insul((0,-.95,Z1+.18),.24,.065,5); K.tube(spl([(0,-.95,Z1+.44),(.1,-.5,Z1+.56),(.12,.1,Z1+.60),(.12,.52,Z1+.55)],20),.009,6,mi('brass'))
K.box((.45,1.55,Z1+.07),(.34,.5,.14),bev=.02,m=mi('roof')); K.cyl((-.52,-.2,Z1+.08),(-.52,1.1,Z1+.08),.07,18,m=mi('under'))
for x in(-.62,.62): K.box((x,0,Z1+.012),(.24,2*ye-.6,.018),m=mi('frame'))
def lampmirror(o,lat,n,hw,hh,dp,nu=40,nv=12,r0=.16):
    """wide lamp: a dished mirror with rounded corners, brightest around the filament"""
    t=np.arange(nu)*2*np.pi/nu; up=np.array([0,0,1.]); V=[]; A_=[]
    for j,q in enumerate(np.linspace(0,1,nv)):
        p=2.+3.5*q; c_,s_=np.cos(t),np.sin(t); r=(np.abs(c_)**p+np.abs(s_)**p)**(-1/p); V.append(o+lat*(r*c_*hw*q)[:,None]+up*(r*s_*hh*q)[:,None]-n*(dp*(1-q**2))); A_.append(np.full(nu,np.exp(-(q/.40)**2)*.95+.18*np.exp(-(q/.9)**2)))
    i=np.arange(nu); Q=np.concatenate([np.stack([j*nu+i,j*nu+(i+1)%nu,(j+1)*nu+(i+1)%nu,(j+1)*nu+i],1) for j in range(nv-1)]); tw=np.dot(np.cross(lat,up),n)>0; Q=Q[:,::-1] if tw else Q; K.add(np.concatenate(V),Q,mi('bulb'),a=np.clip(np.concatenate(A_),0,1)); K.add(np.concatenate(V)-n*.0025,Q[:,::-1],mi('black'))   # its black back stands 2.5 mm behind the mirror: in the film both lay in one place
    p=5.5; c_,s_=np.cos(t),np.sin(t); r=(np.abs(c_)**p+np.abs(s_)**p)**(-1/p); ring=[(o+lat*(r*c_*(hw+w))[:,None]+up*(r*s_*(hh+w))[:,None]+n*z) for w,z in((0,0),(.008,.004),(.012,-.01))]; K.add(np.concatenate(ring),np.concatenate([np.stack([j*nu+i,j*nu+(i+1)%nu,(j+1)*nu+(i+1)%nu,(j+1)*nu+i],1) for j in(0,1)]),mi('chrome'))
# front and rear faces
def face(e,front):
    u=(lambda a:a) if e==0 else (lambda a:(UT+a if a<=0 else -UT+a)); q=lambda a,z,o=0.:S.at(u(a),z,o); fr=lambda a,z:S.frame(u(a),z); red,ch,bl=mi('red'),mi('chrome'),mi('rubber'); yd=1 if e==0 else -1
    # handrail below the windscreens
    for z in(2.262,): 
        aa=np.linspace(-1.02,1.02,40); K.tube([q(a,z,.048) for a in aa],.011,8,red); [K.cyl(q(a,z,0),q(a,z,.048),.009,8,m=red) for a in(-1.02,-.5,0.,.5,1.02)]
    # lamps: red shroud, black bezel, lamp and tail light behind clear glass
    for sg in(-1,1):
        p,Rm=fr(sg*.865,1.66); n=np.array([0,yd,0.]); n=n/np.linalg.norm(n); lat=Rm[:,0]; lat=lat-n*(lat@n); lat/=np.linalg.norm(lat); R2=np.stack([lat,n,np.cross(lat,n)],1); c=p+n*.035
        K.box(c-n*.085+lat*sg*.03,(.47,.20,.285),R2,.035,red); ZZ=Skin(lambda U,c=c,l=lat,n=n:c+n*.095+l*U[:,:1]+np.array([0,0,1.])*U[:,1:]); o=rrect(-.195,-.118,.195,.118,.035); i=rrect(-.172,-.094,.172,.094,.024); ZZ.surface('bezel',o,[MT[mi('black')]],C,holes=[i],h=.06); ZZ.rim(K,o,0,-.085,mi('black')); ZZ.rim(K,i,0,-.075,mi('black')); ZZ.gasket(K,rrect(-.186,-.108,.186,.108,.03),seal(.018,.010),mi('black')); ZZ.surface('lens',i,[MT[mi('lens')]],C,h=.1,off=-.010); ZZ.surface('lampback',i,[MT[mi('dark')]],C,h=.1,off=-.072)
        a=c+n*.095-lat*sg*.052; lampmirror(a-n*.012,lat,n,.114,.086,.058)
        b=c+n*.095+lat*sg*.119; R3=np.stack([lat,n,np.array([0,0,1.])],1); K.box(b-n*.040,(.086,.030,.164),R3,.014,mi('tail')); K.box(b-n*.024-lat*sg*.0,(.070,.006,.146),R3,.002,mi('tail'))
    # roof lamp
    p=np.array([0,yd*5.80,3.545]); K.lathe(p,(0,yd,0),[(0,.090),(.20,.100),(.235,.108),(.250,.106),(.250,.090),(.244,.084)],32,mi('galv')); lampmirror(p+[0,yd*.236,0],np.array([yd,0,0.]),np.array([0,yd,0.]),.080,.080,.070); K.lathe(p+[0,yd*.236,0],(0,yd,0),[(0,.088),(.008,.050),(.011,0)],24,mi('lens')); K.box(p+[0,yd*.05,-.11],(.24,.30,.09),bev=.02,m=mi('roof'))
    K.lathe((-.05,yd*5.35,3.70),(0,0,1),[(0,.075),(.07,.075),(.085,.065),(.09,0)],20,mi('white')); K.lathe((.28,yd*5.05,3.76),(0,yd,.02),[(0,.02),(.12,.024),(.20,.04),(.26,.075),(.27,.075)],20,ch); K.box((.28,yd*5.06,3.74),(.05,.10,.05),bev=.005,m=mi('galv'))
    if not front: return
    # coat of arms
    zc=1.935; fz=lambda U:S.P(np.stack([U[:,0],U[:,1]+zc],1))+S.N(np.stack([U[:,0],U[:,1]+zc],1))*.034; Q=Skin(fz); t=np.linspace(0,1,9); sh=np.concatenate([np.stack([-.212+t*.424,.268+.018*np.sin(np.pi*t)],1),np.stack([.212*np.cos(t[1:]*np.pi/2)**.62,.268-.10-(.448)*np.sin(t[1:]*np.pi/2)**1.0*1.0],1)]); lft=sh[9:-1][::-1]*[-1,1]; sh=np.concatenate([sh,lft])[::-1]
    # own arms of the line: white mountain and golden sun on blue, below them the ice river, blue on gold
    ym=-.062; hill=np.array([(-.26,ym),(-.26,.012),(-.150,.088),(-.105,.046),(-.015,.192),(.030,.122),(.055,.144),(.125,.060),(.150,.080),(.26,-.010),(.26,ym)]); low=np.array([(-.26,-.33),(-.26,ym),(.26,ym),(.26,-.33)])
    Q.surface('arms',sh,[MT[mi('blue')],MT[mi('lettering')],MT[mi('gold')]],C,regions=[hill[::-1],low[::-1]],h=.05)
    def patch(P,c,off=.0010): v,f,_=cdt(np.asarray(P,float),h=.030); Q.decal(K,v,f,(0,0),off,mi(c))
    for P_ in([(-.015,.190),(.029,.121),(.040,.050),(.012,.004),(.032,ym),(-.022,ym),(-.010,.012),(-.034,.072)],[(.055,.142),(.124,.060),(.104,.004),(.122,ym),(.074,ym),(.068,.012),(.045,.074)],[(-.150,.086),(-.106,.046),(-.121,-.006),(-.100,ym),(-.146,ym),(-.151,.002),(-.165,.048)]): patch(P_[::-1],'grey')
    wd=lambda y:.212*max(1-((.168-y)/.448)**2,0)**.31                                    # half the width of the shield at this height
    for y_ in(-.112,-.170,-.226):                                                        # three waves, each from edge to edge
        L_=[]
        for dy_ in(-.0122,.0122):
            wv=lambda x:y_+dy_+.0095*np.sin(x*62.); e_=[-wd(y_),wd(y_)]
            for _ in range(30): e_=[-wd(wv(e_[0])),wd(wv(e_[1]))]
            x_=np.linspace(*e_,48); L_.append(np.stack([x_,wv(x_)],1))
        patch(np.concatenate([L_[0],L_[1][::-1]]),'blue')
    v,f=stroke2d([(-wd(ym),ym),(0,ym),(wd(ym),ym)],.007,60); Q.decal(K,v,f,(0,0),.0016,mi('black')); a=np.linspace(0,2*np.pi,49)[:-1]; o_=np.array([.112,.198]); patch(o_+.030*np.stack([np.cos(a),np.sin(a)],1),'gold')
    for w_ in np.arange(12)*np.pi/6: e,g_=np.array([np.cos(w_),np.sin(w_)]),np.array([-np.sin(w_),np.cos(w_)]); patch([o_+e*.0365+g_*.0050,o_+e*.0365-g_*.0050,o_+e*.0530],'gold')
    Q.rim(K,sh,0,-.034,mi('galv')); Q.gasket(K,sh,[(.007*np.cos(a),.007*np.sin(a)) for a in np.linspace(0,2*np.pi,8,endpoint=False)],mi('galv'),h=.04)
    v,f,w=text2d('614',.232,BOLD,sx=1.0,space=.98); S.decal(K,v,f,(.455,1.925),.002,mi('lettering'))
    # sockets beside the shield
    for sg in(-1,1):
        p,Rm=fr(sg*.355,2.05); K.box(p+Rm[:,1]*.02,(.15,.05,.25),Rm,.012,red); K.lathe(p+Rm[:,1]*.10-Rm[:,2]*.10,Rm[:,2],[(0,.0),(0,.058),(.01,.064),(.19,.064),(.20,.05),(.20,0)],20,red); K.box(p+Rm[:,1]*.075+Rm[:,2]*.085,(.145,.11,.045),Rm,.012,red); K.box(p+Rm[:,1]*.06-Rm[:,0]*sg*.09,(.055,.045,.055),Rm,.010,red); K.lathe(p+Rm[:,1]*.165-Rm[:,2]*.0,Rm[:,1],[(0,.030),(.006,.030),(.010,.018),(.010,0)],14,mi('black')); [K.cyl(p+Rm[:,1]*.04+Rm[:,0]*x+Rm[:,2]*z,p+Rm[:,1]*.054+Rm[:,0]*x+Rm[:,2]*z,.009,6,m=red) for x in(-.06,.06) for z in(-.108,.108)]
    p,Rm=fr(-.275,1.60); K.lathe(p,Rm[:,1],[(0,.115),(.02,.115),(.026,.092),(.10,.092),(.108,.10),(.128,.10),(.140,.085),(.144,0)],26,red); K.box(p+Rm[:,1]*.07-Rm[:,0]*.13-Rm[:,2]*.03,(.10,.04,.05),Rm,.010,red); K.box(p+Rm[:,1]*.05+Rm[:,2]*.115,(.09,.08,.045),Rm,.010,red)
    p,Rm=fr(.487,1.715); K.box(p+Rm[:,1]*.03,(.085,.06,.135),Rm,.008,mi('galv')); K.box(p+Rm[:,1]*.068,(.035,.02,.09),Rm,.004,ch); p,Rm=fr(.18,1.63); K.box(p+Rm[:,1]*.012,(.05,.024,.05),Rm,.005,red); K.tube([p+Rm[:,1]*.03+Rm[:,0]*.05+Rm[:,2]*.03,p+Rm[:,1]*.035,p+Rm[:,1]*.03-Rm[:,2]*.075],.008,8,ch)
    p,Rm=fr(.0,2.50); K.lathe(p+Rm[:,1]*.012-Rm[:,2]*.055,Rm[:,2],[(0,0),(.006,.012),(.02,.016),(.09,.016),(.104,.012),(.11,0)],14,mi('white'))
    # jumper cable hanging in a loop on the left of the picture
    p,Rm=fr(-.655,2.10); up=Rm[:,2]; K.box(p+Rm[:,1]*.05+up*.13,(.13,.10,.06),Rm,.012,red); K.lathe(p+Rm[:,1]*.115-up*.16,up,[(0,.03),(.0,.052),(.03,.058),(.05,.048),(.19,.044),(.20,.060),(.225,.060),(.235,.050),(.30,.050),(.32,.035),(.32,0)],20,red); K.tube(spl([q(-.655,1.95,.115),q(-.69,1.84,.13),q(-.84,1.66,.20),q(-1.02,1.44,.24),q(-1.09,1.24,.24),q(-.99,1.125,.24),q(-.82,1.12,.20),q(-.72,1.20,.14),q(-.67,1.30,.07)],70),.021,12,mi('cable'))
    # brake pipes: red cocks, black hoses, steel sleeves
    for a,b,zz in((-.690,-.640,.93),(-.545,-.500,.90),(.335,.385,.92),(.470,.560,.99)):
        p,Rm=fr(a,1.375); o=Rm[:,1]; up=Rm[:,2]; K.box(p+o*.03,(.075,.06,.075),Rm,.014,red); K.lathe(p+o*.05,o,[(0,.026),(.05,.026),(.055,.034),(.085,.034),(.09,.02),(.09,0)],14,red); K.cyl(p+o*.03+up*.03,p+o*.03+up*.085,.016,10,m=red); K.tube(bend([p+o*.05+up*.075,p+o*.06+up*.105+Rm[:,0]*.03,p+o*.075+up*.10+Rm[:,0]*.125],.03),.009,8,mi('galv')); 
        H=spl([p+o*.115-up*.0,p+o*.165-up*.035,p+o*.205-up*.16,q(a*.6+b*.4,1.10,.20),S.at(u(b),1.19,.14)-[0,0,1.19-zz-.06],S.at(u(b),1.19,.06)-[0,0,1.19-zz]],44); K.tube(H,.021,12,mi('cable')); K.tube(H[:7],.0245,12,mi('galv')); K.tube(H[-6:],.0245,12,mi('galv')); e_=H[-1]; K.lathe(e_-o*.10,o,[(0,.042),(.05,.042),(.06,.03),(.10,.03)],14,red if a>.4 or a<-.6 else mi('under'))
    for a,z0,z1,r in((.645,1.14,1.40,.044),(.765,1.17,1.45,.060)): p,Rm=fr(a,1.30); o=Rm[:,1]; K.lathe(p+o*.085-[0,0,1.30-z0],(0,0,1),[(0,0),(0,r*.8),(.012,r),(z1-z0-.05,r),(z1-z0-.045,r*1.15),(z1-z0-.02,r*1.15),(z1-z0,r*.6),(z1-z0,0)],20,red); K.box(p+o*.04,(.10,.08,.08),Rm,.012,red); K.cyl(p+o*.085-[0,0,1.30-z0],p+o*.085-[0,0,1.30-z0+.07],.014,8,m=mi('under'))
    p,Rm=fr(.56,1.24); K.box(p+Rm[:,1]*.03,(.26,.05,.06),Rm,.012,red); p,Rm=fr(-.60,1.26); K.box(p+Rm[:,1]*.03,(.28,.05,.06),Rm,.012,red)
def wiper(name,a0,a1,z1,b0,b1,uc):
    """one arm with its blade on the glass; hangs down at rest. Turns around the normal of the window"""
    Q=Kit(); P0=T.P([[a0,.13]])[0]+np.array([0,.05,.0]); E=S.at(a1,z1,.075); s=np.array([.024,0,0]); bl,ch=mi('rubber'),mi('chrome'); n=S.N([[uc,2.80]])[0]; yaw,pit=math.degrees(math.atan2(n[0],n[1])),math.degrees(math.asin(n[2]))
    Q.lathe(P0-n*.030,n,[(0,.030),(.040,.028),(.060,.018),(.060,0)],28,mi('black')); Q.lathe(P0+n*.030,n,[(0,.0085),(.012,.0085),(.012,0)],6,ch); Q.tube([P0+s,E+s*.35],.0055,12,ch); Q.tube([P0-s,E-s*.35],.0055,12,ch); Q.box(E,(.05,.03,.03),bev=.005,m=mi('black')); zz=np.linspace(b0,b1,14)
    # the pane lies 12 mm behind the skin; the lip is 4 mm above it at rest and touches it in the middle of the swing
    Q.tube([S.at(a1,z,.012) for z in zz],.0065,8,bl); [Q.sweep([(-.0011,-.018),(.0011,-.018),(.0011,0),(-.0011,0)],[(S.at(a1,z,.010),(1.,0,0),S.N([[a1,z]])[0]) for z in zz],m=bl)]; Q.tube([S.at(a1,z,.028) for z in np.linspace(b0-.04,b1+.04,8)],.0045,10,mi('black')); Q.cyl(E,S.at(a1,z1,.022),.006,10,m=mi('black')); [Q.box(S.at(a1,z,.021),(.008,.018,.014),bev=.002,m=mi('black')) for z in(b0-.06,(b0+b1)/2,b1+.06)]
    for s_ in(1,-1): f=np.array([s_,s_,1.]); K.lathe((P0-n*.055)*f,n*f,[(0,.040),(.024,.040),(.028,.034),(.028,0)],28,mi('black'))          # its bearing stays on the body
    print('WIPER',name,'place',P0.round(4).tolist(),'yaw',round(yaw,3),'pitch',round(pit,3)); own(name,Q,at4(*P0,yaw,pit))
wiper('loco_wiper_right',-.40,-.165,2.84,3.13,2.56,-.54); wiper('loco_wiper_left',.665,.26,2.86,3.17,2.46,.54)
face(0,True); face(1,False)
# aprons: folded grey plates at both ends, snow plough, side sills
gr=mi('grey')
def fold(pts,z0,z1,t=.012,m=gr,lean=0.):
    P=np.asarray(pts,float); n=len(P); V=[]; d=np.gradient(P,axis=0); nn=np.stack([-d[:,1],d[:,0]],1); nn/=np.linalg.norm(nn,axis=1,keepdims=True)
    for z,o in((z0,lean),(z1,0)): V+= [np.c_[P+nn*o,np.full(n,z)]]
    a=np.concatenate(V); b=a.copy(); b[:,:2]-=np.tile(nn,(2,1))*t; i=np.arange(n-1); q=np.stack([i,i+1,n+i+1,n+i],1); m2=2*n; e=np.concatenate([np.stack([i,i+1,m2+i+1,m2+i],1),np.stack([n+i,n+i+1,m2+n+i+1,m2+n+i],1)]); Vv=np.concatenate([a,b]); [K.add(Vv[qq].reshape(-1,3),np.arange(4)[None],m) for qq in np.concatenate([q,q+m2,e])]
for s in(1,-1):
    f=np.array([1,s]); fr_=np.array([(1.305,F-.95),(1.305,F-.40),(1.00,F-.075),(0.45,F-.030),(-.45,F-.030),(-1.00,F-.075),(-1.305,F-.40),(-1.305,F-.95)])*f; fold(fr_,.60,1.180); pl=np.array([(1.20,F-.62),(.98,F-.22),(.0,F-.06),(-.98,F-.22),(-1.20,F-.62)])*f; fold(pl,.155,.59,.014,lean=0.); K.box((0,s*(F-.30),.60),(2.3,.5,.02),m=gr)
    for x in(-1.16,1.16): K.box((x,s*(F-.62),.375),(.02,.10,.43),m=gr)
    # buffer plate with shaft, hooks and links
    zb=.715; yb=F-.03; K.box((0,s*(yb+.02),zb),(.42,.05,.40),bev=.012,m=mi('under')); [K.cyl((x,s*(yb+.04),zb+z),(x,s*(yb+.065),zb+z),.02,6,m=mi('under')) for x in(-.17,.17) for z in(-.15,.15)]; K.lathe((0,s*yb,zb),(0,s,0),[(0,.12),(.08,.12),(.10,.09),(.22,.085),(.24,.068),(.47,.068)],24,mi('under')); K.lathe((0,s*(yb+.26),zb),(0,s,0),[(0,.066),(.2,.066)],24,mi('chrome'))
    BP=Skin(lambda U,s=s:np.stack([U[:,0]*(-s),s*(yb+.50-U[:,0]**2*.18),zb+U[:,1]],1)); o=np.array([(-.29,-.17),(-.26,-.20),(.10,-.20),(.12,-.17),(.12,-.115),(.27,-.115),(.29,-.09),(.29,.10),(.27,.125),(.255,.18),(.23,.20),(-.26,.20),(-.29,.17)]); BP.surface('buffer',o,[MT[mi('under')]],C,h=.05); BP.surface('buffer',o,[MT[mi('under')]],C,h=.05,off=-.028); BP.rim(K,o,0,-.028,gr); BP.gasket(K,o,[(.006*np.cos(a),-.014+.017*np.sin(a)) for a in np.linspace(0,2*np.pi,8,endpoint=False)],mi('under'))
    for x in(-.42,.42):
        c=np.array([x,s*(yb+.05),.735]); K.box(c,(.16,.06,.12),bev=.012,m=mi('under')); K.lathe(c+[-.09,s*.055,0],(1,0,0),[(0,0),(0,.026),(.18,.026),(.18,0)],14,mi('galv'))
        for d in(-.055,.055): K.tube(spl([c+[d,s*.055,.0],c+[d*1.15,s*.075,-.10],c+[d*.9,s*.07,-.22],c+[d*.5,s*.06,-.30]],16),.017,10,mi('galv'))
        K.cyl(c+[-.085,s*.06,-.30],c+[.085,s*.06,-.30],.021,12,m=mi('galv')); K.cyl(c+[.0,s*.06,-.30],c+[.13,s*.075,-.275],.010,8,m=mi('galv'))
    for a in(-.75,.80): K.box((a*-s,s*(F-.030),1.10),(.075,.05,.045),bev=.008,m=mi('galv'))
for sd in(-1,1):
    e=F-.95; prof=[(e,.60),(e-.10,.60),(e-.36,.80),(e-.36,.80)]; X=sd*1.305
    # sill plate with the wheel cut-outs and step recess
    ol=np.array([(-e,.60),(-e+.10,.60),(-e+.36,.815),(e-.36,.815),(e-.10,.60),(e,.60),(e,1.18),(-e,1.18)]); SL=Skin(lambda U,X=X,sd=sd:np.stack([np.full(len(U),X),U[:,0]*sd*1.,U[:,1]],1)); hs=[]
    for s in(1,-1): y=s*(F-1.16); hs.append(rrect(y-.20,.93,y+.20,1.085,.012))
    ol2=ol if sd>0 else ol; SL.surface('sill',ol2,[MT[gr]],C,holes=hs,h=.12); SL.surface('sill_in',ol2,[MT[gr]],C,holes=hs,h=.3,off=-.014); SL.rim(K,ol2,0,-.014,gr)
    for h_ in hs: SL.rim(K,h_,0,-.16,gr); SL.surface('step_back',h_,[MT[mi('dark')]],C,h=.2,off=-.16); y=h_[:,0].mean(); K.box((sd*1.24,sd*y,.945),(.17,.38,.022),bev=.003,m=mi('galv'))
    for s,w,z0,z1 in((.62,.26,.99,1.25),(4.56,.17,.97,1.24),(7.0,.17,.97,1.24),(11.6,.17,.97,1.24)):
        y=F-s; K.box((sd*1.318,y,(z0+z1)/2),(.02,w,z1-z0),bev=.012,m=gr); K.lathe((sd*1.326,y+.03,z1-.06),(sd,0,0),[(0,.026),(.006,.026),(.007,.014),(.004,.010),(.004,0)],16,mi('galv')); [K.cyl((sd*1.326,y+d,z0+.025),(sd*1.334,y+d,z0+.025),.012,8,m=gr) for d in(-w*.3,w*.3)]
    for s in(1,-1):
        y=s*(F-1.16)
        for q in(-1,1): K.box((sd*1.215,y+q*.205,.50),(.035,.030,.62),bev=.004,m=mi('under'))
        for z_ in(.225,.505,.760): K.box((sd*1.225,y,z_),(.150,.40,.022),bev=.004,m=mi('galv')); K.box((sd*1.145,y,z_+.05),(.012,.40,.09),m=mi('under'))
    K.box((sd*1.309,F-5.95,1.03),(.012,.66,.11),bev=.004,m=mi('galv')); K.box((sd*1.309,F-1.16,1.235),(.012,.36,.085),bev=.003,m=mi('brass'))
    # battery box, air tanks, brackets under the frame
    K.box((sd*1.06,F-5.72,.50),(.42,1.42,.50),bev=.018,m=gr); K.box((sd*1.275,F-5.72,.50),(.012,1.30,.40),bev=.004,m=gr); [K.box((sd*1.284,F-5.72+y,.66),(.02,.05,.07),bev=.005,m=mi('galv')) for y in(-.5,.5)]; K.cyl((sd*.95,F-7.0,.55),(sd*.95,F-7.0-.9,.55),.17,24,m=mi('under'))
    for s in(4.7,6.75,7.95): K.tube(spl([(sd*1.15,F-s,.82),(sd*1.17,F-s-.06,.62),(sd*1.12,F-s-.20,.50),(sd*1.05,F-s-.34,.62)],20),.016,8,mi('cable'))
# lettering on both flanks
for sd in(-1,1):
    q=(lambda s:us(s)) if sd<0 else (lambda s:-(us(s))); L=mi('lettering')
    def txt(b,s,z,cap,font=BOLD,sx=1.,sp=1.,m=L,skin=S,anchor=None): v,f,w=text2d(b,cap,font,sx,sp); S.decal(K,v,f,((us(s) if sd<0 else -us(s)-(w if anchor is None else anchor)),z),.002,m); return w
    if sd<0:
        s0=2.17
        def pg(P_,m=L): v,f=poly2d(np.array(P_)); S.decal(K,v,f,(us(s0),1.715),.002,m)
        s_L=s0
    else:
        s0=5.2+.0
        def pg(P_,m=L): v,f=poly2d(np.array(P_)); S.decal(K,v,f,(-us(s0),1.715),.002,m)
    pg([(0,0),(.80,0),(.845,.055),(.0,.055)]); pg([(.30,.262),(1.02,.262),(1.02,.205),(.335,.205),(.255,.095),(.17,.095)][::-1]); pg([(.80,.095),(1.02,.095),(1.02,.165),(.755,.165)])
    v,f,w=text2d('GL',.092,BOLD,1.30); S.decal(K,v,f,((us(s0) if sd<0 else -us(s0))+.335,1.715+.098),.002,L)
    v,f,w=text2d('Glacier Line',.262,BOLD,.68,.99); S.decal(K,v,f,((us(s0) if sd<0 else -us(s0))+1.16,1.715),.002,L)
    v,f,w=text2d('Edelweiss',.225,REG,.66,1.0); S.decal(K,v,f,((us(6.93)) if sd<0 else -us(6.55),3.0),.002,L); v,f,w=text2d('614',.27,BOLD,.62); S.decal(K,v,f,((us(9.70)) if sd<0 else -us(9.70)-w,2.955),.002,L)
    # small crest
    cx=(us(6.55) if sd<0 else -us(6.75)); Q=Skin(lambda U,cx=cx:S.P(U+[cx,3.03])+S.N(U+[cx,3.03])*.004); t=np.linspace(0,1,8); r=np.concatenate([np.array([[-.155,.235],[.155,.235]]),np.stack([.155*np.cos(t[1:]*np.pi/2)**.6,.06-.295*np.sin(t[1:]*np.pi/2)],1)]); r=np.concatenate([r,r[2:-1][::-1]*[-1,1]])[::-1]; Q.surface('crest',r,[MT[mi('blue')],MT[mi('lettering')],MT[mi('gold')]],C,regions=[np.array([(-.17,-.08),(-.045,.095),(.005,.030),(.055,.075),(.17,-.075),(.17,-.105),(-.17,-.11)]),np.array([(.055+.034*np.cos(a),.165+.034*np.sin(a)) for a in np.linspace(0,2*np.pi,20,endpoint=False)])],h=.05); Q.gasket(K,r,[(.005,0),(0,.005),(-.005,0),(0,-.005)],L,h=.05)
    y0=(9.25 if sd<0 else 10.4)
    for k,(b,c,dx,dz) in enumerate((('GL 4/4  614',.050,0,0),('GL',.036,.62,0),('50 t',.034,0,-.075),('12,96 m',.030,.24,-.075),('100 km/h',.030,0,-.130),('REV  12.03.24',.026,.30,-.130))): v,f,w=text2d(b,c,REG if k else BOLD,.9); SL2=Skin(lambda U,sd=sd:np.stack([np.full(len(U),sd*1.305),-U[:,0]*(-sd),U[:,1]],1)); y=F-y0; SL2.decal(K,v,f,((-(y) if sd<0 else y)+dx,1.06+dz),.002 if sd<0 else -.002,L)
# bogies
def wheels(name):
    """one axle: two spoked discs with tyres, white marks across tyre and disc show whether the tyre has moved"""
    K=Kit(); m=mi('under'); K.cyl((-.86,0,0),(.86,0,0),.075,32,m=m); K.lathe((-.26,0,0),(1,0,0),[(0,.078),(0,.150),(.03,.165),(.10,.165),(.13,.150),(.13,.078)],48,m)
    for sd in(-1,1):
        x=sd*.47; pr=[(0,.0),(0,.13),(.03,.16),(.035,.40),(.0,.455),(.0,.560),(.016,.565),(.028,.552),(.034,.538),(.10,.532),(.128,.526),(.132,.520),(.132,.470),(.10,.445),(.085,.40),(.080,.17),(.11,.14),(.13,.12),(.13,0)]; K.lathe((x,0,0),(sd,0,0),pr[:5],72,m); K.lathe((x,0,0),(sd,0,0),pr[4:14],108,mi('tyre')); K.lathe((x,0,0),(sd,0,0),pr[13:],72,m)
        [K.lathe((x+sd*.0815,.285*np.cos(b),.285*np.sin(b)),(sd,0,0),[(0,.052),(.004,.052),(.010,.044),(.010,.036),(-.002,.034)],26,m) for b in np.arange(6)*np.pi/3+.2]; [K.lathe((x+sd*.110,.120*np.cos(b),.120*np.sin(b)),(sd,0,0),[(0,.010),(.014,.010),(.014,0)],6,mi('galv')) for b in np.arange(8)*np.pi/4]
        for b in(.35,.35+np.pi/2,.35+np.pi,.35+1.5*np.pi):
            y,z=np.cos(b),np.sin(b); w=np.array([0,-z,y])*.013; q=[np.array([sd*(.47+x_),y*q_,z*q_]) for x_,q_ in((.1326,.5200),(.1326,.4705),(.1012,.4455),(.0863,.4005),(.0850,.3700))]; [K.add([e-w,e+w,f+w,f-w],[[0,1,2,3] if sd>0 else [3,2,1,0]],mi('lettering')) for e,f in zip(q[:-1],q[1:])]
    own(name,K)
def bogie(name):
    K=Kit(); C=coll(name); yc=0.; m,sp=mi('under'),mi('spring')
    K.box((0,yc,.55),(1.0,.5,.34),bev=.03,m=m); [K.cyl((-.35,yc+a*.62,.52),(.35,yc+a*.62,.52),.26,40,m=m) for a in(-1,1)]
    for sd in(-1,1):
        X=sd*.90; o=np.array([(-1.78,.70),(-1.70,.60),(-1.36,.60),(-1.30,.74),(-1.00,.74),(-.94,.56),(-.62,.36),(.62,.36),(.94,.56),(1.00,.74),(1.30,.74),(1.36,.60),(1.70,.60),(1.78,.70),(1.78,.80),(1.40,.92),(-1.40,.92),(-1.78,.80)]); BS=Skin(lambda U,X=X,sd=sd:np.stack([np.full(len(U),X),yc+sd*U[:,0],U[:,1]],1)); BS.surface('bframe',o,[MT[m]],C,h=.2,off=.035); BS.surface('bframe',o,[MT[m]],C,h=.2,off=-.035); BS.rim(K,o,.035,-.035,m); BS.gasket(K,o,[(.0,-.05),(.012,-.05),(.012,.05),(.0,.05)],m,h=.2)
        for a in(-1.15,1.15):
            y=yc+a; K.box((sd*.93,y,.535),(.20,.26,.28),bev=.03,m=m); K.lathe((sd*1.03,y,.535),(sd,0,0),[(0,.125),(.02,.125),(.035,.10),(.07,.095),(.082,.08),(.086,0)],48,m); [K.cyl((sd*1.05,y+.105*np.cos(b),.535+.105*np.sin(b)),(sd*1.066,y+.105*np.cos(b),.535+.105*np.sin(b)),.010,6,m=mi('galv')) for b in np.arange(8)*np.pi/4+.3]
            for d in(-.20,.20): c=(sd*.93,y+d); p,r=coil(c,.42,.73,.062,.013,5.5,28); K.tube(p,r,12,sp); K.cyl((*c,.40),(*c,.425),.085,32,m=m); K.cyl((*c,.725),(*c,.75),.085,32,m=m); K.cyl((*c,.40),(*c,.75),.02,8,m=m)
            s2=np.sign(a); K.box((sd*.72,y+s2*.60,.52),(.09,.05,.30),bev=.012,m=m); K.tube(spl([(sd*.60,y+s2*.66,.66),(sd*.56,y+s2*.64,.40),(sd*.53,y+s2*.60,.13)],14),.016,8,m); K.box((sd*.60,y+s2*.70,.76),(.26,.22,.24),bev=.03,m=m)
            K.tube(spl([(sd*1.05,y,.62),(sd*1.10,y-s2*.12,.74),(sd*1.05,y-s2*.30,.84)],14),.010,6,mi('cable'))
        # the big pair of coil springs that carry the body
        for d in(-.215,.215): c=(sd*1.135,yc+d); p,r=coil(c,.300,.800,.118,.0215,6.6,36); K.tube(p,r,18,sp); K.cyl((*c,.255),(*c,.300),.150,48,m=sp); K.cyl((*c,.795),(*c,.84),.150,48,m=sp); K.cyl((*c,.30),(*c,.80),.055,14,m=m)
        K.box((sd*1.135,yc,.235),(.31,.80,.055),bev=.012,m=m); K.box((sd*1.02,yc,.33),(.10,.62,.16),bev=.012,m=m); K.cyl((sd*1.20,yc,.26),(sd*1.20,yc,.56),.036,14,m=sp); K.cyl((sd*1.20,yc,.54),(sd*1.20,yc,.84),.028,14,m=mi('galv')); K.box((sd*1.10,yc,.84),(.36,.84,.05),bev=.01,m=m)
        TB=Skin(lambda U,sd=sd:np.stack([np.full(len(U),sd*1.20),yc-.66+sd*U[:,0],.62+U[:,1]],1)); to=np.array([(-.03,-.22),(.03,-.22),(.10,.20),(-.10,.20)]); ho=[np.array([(-.05,.15),(.0,.05),(.05,.15)])[::-1]*[1,1],np.array([(-.022,-.02),(.0,-.16),(.022,-.02)])]; TB.surface('bracket',to,[MT[m]],C,holes=ho,h=.2); TB.rim(K,to,0,-.03,m)
        K.lathe((sd*1.09,yc-.80,.46),(sd,0,0),[(0,.085),(.04,.085),(.05,.05),(.09,.045),(.09,0)],20,m); K.cyl((sd*1.10,yc-.80,.46),(sd*1.10,yc-.68,.24),.020,8,m=m); K.cyl((sd*1.08,yc+.55,.60),(sd*1.08,yc+1.05,.58),.045,14,m=m); K.cyl((sd*1.08,yc+.95,.58),(sd*1.08,yc+1.2,.575),.022,10,m=mi('galv'))
    rightway(K); kitmesh(name+'_parts',K.arrays(),MT,C,sharp=32); print('MODEL',name,'triangles',sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in C.objects),flush=True)
bogie('loco_bogie'); wheels('loco_wheels')
for s in(1,-1):
    for sd in(-1,1):
        y=s*(F-1.16); [K.box((sd*1.20,y,z),(.20,.36,.020),bev=.003,m=mi('galv')) for z in(.60,.24)]; [K.box((sd*1.20,y+d,.46),(.16,.012,.68),m=gr) for d in(-.185,.185)]; K.box((sd*1.05,s*(F-.72),.40),(.26,.20,.36),bev=.02,m=gr)
K.box((0,0,.93),(2.2,2*(F-.9),.16),m=mi('under')); K.box((0,0,1.13),(2.55,2*F-.8,.02),m=mi('dark'))
# cabs: both are the same, turned by half a circle
import st_coach_cab as CAB
CQ,models,places=CAB.build(S,us,MT,F); [K.xform(CQ,R2(s),(0,0,0)) for s in(1,-1)]
fl0=np.linspace(-us(2.112),us(2.112),161); fl0=np.stack([fl0,np.full(161,1.325)],1); fl0=(S.P(fl0)-S.N(fl0)*.052)[:,:2]
for s in(1,-1): K.box((0,s*4.02,2.32),(2.52,.04,2.05),m=mi('cab')); prism(K,fl0*s,(0,0,1.310),(1,0,0),(0,1,0),(0,0,1),.030,'dark')          # the slab under the floor follows the round corners of the shell
[own(n,q,M) for n,(q,M) in models.items()]; [print('PLACE',*p) for p in places]
K.box((0,0,2.3),(1.2,7.6,2.0),m=mi('under'))
print('TURNED',rightway(K),'bodies that stood inside out'); kitmesh('loco_parts',K.arrays(),MT,C,sharp=32); print('MODEL loco triangles',sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in C.objects),flush=True)
for l in list(bpy.data.libraries): bpy.data.libraries.remove(l)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'lib/loco'+os.environ.get('NAME','')+'.blend'); print('SAVED loco'+os.environ.get('NAME',''),flush=True)
