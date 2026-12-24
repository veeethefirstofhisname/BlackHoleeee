import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from skin import *
reset(); C=bpy.data.collections.new('coach'); bpy.context.scene.collection.children.link(C); g=np.random.default_rng(18)
def cloth(name,tx,scale,col=(1,1,1),sat=1.,val=1.,rough=.9,sheen=.4):
    m,t=material(name); P=OBJ(t); c=t('HueSaturation',{'Saturation':sat,'Value':val,'Color':tex(t,tx,'diff',P,scale,True,.25)}); c=t.mix(1,c,col,'MULTIPLY'); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':rough,'Sheen Weight':sheen,'Sheen Roughness':.4,'Normal':t('Bump',{'Height':tex(t,tx,'disp',P,scale,True,.25),'Strength':.45,'Distance':.0022})})); return m
def shell_mat(name):
    """moulded plastic: fine grain, finger marks, a little scuffing"""
    m,t=material(name); P=OBJ(t); a=noise(t,P,6.,6.,.62); b=noise(t,t('Mapping',{0:P,3:(1.,1.,.25)}),34.,5.,.7); c=t.mix(t.ramp(a,[(.35,0),(.72,1)]),(.088,.092,.097),(.112,.117,.122)); c=t.mix(t.math('MULTIPLY',t.ramp(b,[(.62,0),(.74,1)]),.22),c,(.20,.20,.20)); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':t.math('ADD',.40,t.math('MULTIPLY',a,.24)),'Specular IOR Level':.42,'Normal':t('Bump',{'Height':t.math('ADD',noise(t,P,1500.,2.),t.math('MULTIPLY',noise(t,P,420.,3.),.8)),'Strength':.22,'Distance':.0005})})); return m
import glob
have={os.path.basename(p) for p in glob.glob(A+'textures/*')}; pick=lambda *n:next((x for x in n if x in have),None)
fab=pick('velour_velvet','poly_wool_herringbone'); lea=pick('fabric_leather_01','fabric_leather_02','brown_leather','leather_red_02','leather_white'); print('fabrics',fab,lea)
MN=['white','red','black','roof','rubber','chrome','under','galv','spring','tyre','lettering','pane','rpane','wall','ceiling','floor','fabric','leather','shell','table','led','alu','bellows','cable','yellow','glasspane','side','wood','edge']
MT=[paint('coach_white',(.56,.63,.67),.26,.7,dirt=.22,z0=.6,z1=1.9),paint('coach_red',(.52,.012,.010),.26,.7,dirt=.28,z0=.5,z1=1.6),plain('frit',(.010,.011,.012),.10,coat=.9),paint('coach_roof',(.50,.53,.54),.42,.1,dirt=.75,z0=3.2,z1=4.2,dust=(.17,.15,.13),streak=.4),plain('rubber',(.012,.012,.012),.55,spec=.35),steel('chrome',(.70,.70,.69),.16),grime('under'),steel('galv_part',(.46,.47,.47),.42),grime('spring',(.10,.105,.11),amt=.22,rough=.42,metal=.3),steel('tyre',(.42,.40,.38),.34),plain('lettering',(.80,.79,.76),.45),pane('side_glass',(.66,.78,.72),1.0,.012),pane('roof_glass',(.44,.55,.58),1.10,.02),plain('wall_panel',(.52,.50,.45),.5,var=.04),plain('ceiling_panel',(.66,.66,.63),.5),plain('carpet',(.055,.060,.070),.95,bump=.5,scale=400.,var=.25),cloth('seat_fabric',fab,13.,(.30,.40,.66),.6,.75,sheen=.18),cloth('seat_leather',lea or 'brown_leather',3.,(.50,.12,.10),.9,.9,.45,.1),shell_mat('seat_shell'),plain('table_top',(.40,.27,.16),.28,coat=.4,var=.2,scale=60.),glow('led',(1.,.93,.82),10.),steel('alu',(.62,.63,.63),.35),plain('bellows',(.020,.020,.021),.7),plain('hose',(.018,.018,.018),.48),plain('yellow',(.62,.42,.02),.5),pane('door_glass',(.92,.96,.95),.8,.02)]
NEW=not os.environ.get('LIGHT')                                                          # the light version for far away and for Unreal keeps the simple seats
import seats as ST
MT+=[ST.side_mat('seat_side'),ST.wood_mat('table_wood','white_oak_veneer'),plain('table_edge',(.020,.019,.018),.42,spec=.4)]
if NEW: MT[MN.index('floor')]=cloth('carpet_woven','dirty_carpet',2.2,(.78,.92,1.35),.45,1.15,.95,.10); MT[MN.index('fabric')]=ST.moq_mat('seat_moquette'); MT[MN.index('leather')]=ST.leather_mat('seat_red_leather')
MI={n:i for i,n in enumerate(MN)}; mi=MI.__getitem__; K=Kit()
LC=18.2; H=LC/2; pr=bend([(1.300,.60),(1.345,1.05),(1.345,2.985),(.80,3.500),(0,3.590)],.0,2); 
def fil(P,R,n=9):
    Q=[np.array(P[0])]
    for a,b,c,r in zip(P[:-2],P[1:-1],P[2:],R): a,b,c=map(np.array,(a,b,c)); u,w=(a-b)/np.linalg.norm(a-b),(c-b)/np.linalg.norm(c-b); k=r; Q+=[(b+u*k)*(1-t)**2+2*b*t*(1-t)+(b+w*k)*t*t for t in np.linspace(0,1,n)]
    return np.array(Q+[np.array(P[-1])])
pr=fil([(1.300,.60),(1.345,1.05),(1.345,2.99),(.80,3.505),(0,3.590)],[.12,.10,.22]); x_=np.linspace(.55,0,12)[1:]; pr=np.concatenate([pr[:-1],[(.55,3.59-.10625*.55)],np.stack([x_,3.59-.10625*.55+.10625/1.1*(.55**2-x_**2)],1)]); d=np.r_[0,np.cumsum(np.hypot(*np.diff(pr,axis=0).T))]; VM=d[-1]
vz=lambda z:float(np.interp(z,pr[:,1],d)); YT=H-.80
def prof(v): return np.interp(v,d,pr[:,0]),np.interp(v,d,pr[:,1])
def skin(sd,off=0.):
    def f(U):
        y=sd*U[:,0]; x,z=prof(U[:,1]); t=np.clip((np.abs(y)-YT)/.80,0,1); t=t*t*(3-2*t)*.35+t*.65; x=x*(1-.125*t); z=z-np.clip(z-2.7,0,1)*.13*t; return np.stack([sd*x,y,z],1)
    return Skin(f)
WB=[-6.40+i*1.60 for i in range(9)]            # joints between panes, along the coach from the front (u grows to the rear on the left flank)
sill,knee,top=vz(1.815),vz(2.955),float(np.interp(-.86,-pr[:,0],d)); k2=knee+.075
OFF=.35
pan=[]
for i in range(8): a,b=WB[i]+OFF+.018,WB[i+1]+OFF-.018; pan.append((rrect(a,sill,b,knee,.022,4),rrect(a,k2,b,top,.022,4)))
dw=rrect(H-2.315,vz(1.87),H-1.915,vz(2.83),.055)          # window of the entrance door
band=np.array([(WB[0]+OFF-.06,sill-.055),(WB[-1]+OFF+.06,sill-.055),(WB[-1]+OFF+.06,top+.05),(WB[0]+OFF-.06,top+.05)])
vb=vz(1.045)
for sd in(-1,1):
    S=skin(sd); e=lambda s:-H+s     # u measured from the leading end of this flank
    q=lambda s:(-H+s)
    cut=lambda c:[(c-1.42,.0),(c-1.18,vz(.86)),(c+1.18,vz(.86)),(c+1.42,.0)]
    ou=[(-H,0)]+cut(-6.5)+cut(6.5)+[(H,0),(H,VM),(-H,VM)]; ou=np.array(ou)
    red=[rrect(-H-.1,-.1,H+.1,vb)]; endA=np.array([(-H-.1,vb-.01),(-H+1.42,vb-.01),(-H+1.86,knee),(-H+1.80,k2),(-H+1.10,VM),(-H+1.10,VM+.1),(-H-.1,VM+.1)]); endB=np.array([(H+.1,vb-.01),(H+.1,VM+.1),(H-1.10,VM+.1),(H-1.10,VM),(H-1.25,k2),(H-1.18,knee),(H-.86,vb-.01)])
    fl=np.array([(.42,3.02),(.05,2.29),(.05,1.82),(.90,1.73),(1.07,2.47),(.97,2.51),(1.04,3.00)]); fl=np.stack([fl[:,0],[vz(z) for z in fl[:,1]]],1); fA=fl*[1,1]+[-H,0]; fB=(fl*[-.62,1]+[H,0])[::-1]
    S.surface('body',ou,[MT[0],MT[1],MT[1],MT[1],MT[0],MT[0],MT[2],MT[3]],C,holes=[p for q_ in pan for p in q_]+[dw],regions=[*red,endA,endB,fA,fB,band,rrect(-H+1.16,top+.12,H-1.16,VM+.1)],h=.075)
    S.surface('body_in',np.array([(-H+.1,vz(1.02)),(H-.1,vz(1.02)),(H-.1,VM),(-H+.1,VM)]),[MT[mi('wall')],MT[mi('ceiling')]],C,holes=[p for q_ in pan for p in q_]+[dw],regions=[rrect(-H,vz(3.40),H,VM+.1)],h=.12,off=-.060)
    for lo,hi in pan:
        S.surface('pane',lo,[MT[mi('pane')]],C,h=.10,off=-.002); S.surface('pane',hi,[MT[mi('rpane')]],C,h=.06,off=-.002)
        for l in(lo,hi): S.rim(K,l,-.001,-.062,mi('rubber'),h=.08); S.gasket(K,l,[(.002,-.001),(-.012,-.0015),(-.012,-.006),(.002,-.006)],mi('rubber'),h=.08)
    S.surface('pane',dw,[MT[mi('pane')]],C,h=.08,off=-.003); S.rim(K,dw,-.001,-.062,mi('rubber'),h=.05); S.gasket(K,dw,[(-.020,.0022),(-.006,.0034),(.012,.0030),(.016,.0002),(.016,-.006),(-.020,-.006)],mi('rubber'),h=.04)
    # joints, door outline, handles, lettering
    for l in(rrect(H-2.42,vz(.98),H-1.62,vz(2.98),.05),): S.gasket(K,l,[(-.004,.0005),(.004,.0005),(.004,.002),(-.004,.002)],mi('rubber'),h=.08); S.box(K,H-1.74,vz(1.95),(.05,.02,.22),.012,.006,mi('chrome')); S.box(K,H-1.74,vz(2.25),(.055,.012,.055),.005,.005,mi('yellow')); K.box((sd*1.25,sd*(H-2.02),.80),(.22,.72,.025),bev=.003,m=mi('galv'))
    for u in np.arange(-H+3.4,H-3.0,2.1): S.gasket(K,np.array([(u,.02),(u+.003,.02),(u+.02,vb-.02),(u+.017,vb-.02)]),[(-.002,.0003),(.002,.0003),(.002,.0012),(-.002,.0012)],mi('rubber'),h=.2)
    S.box(K,-.9-1.5,vz(.84),(.14,.012,.19),.003,.004,mi('yellow')); L=mi('lettering')
    for b,c,du,z in(('Api 1311',.085,4.0,.86),('RhB  50 85',.05,4.0,.76),('24 t',.045,4.60,.76),('18,2 m',.045,4.84,.76)): v,f,w=text2d(b,c,BOLD if c>.06 else REG,.92); S.decal(K,v,f,(du-.4,vz(z)),.0012,L)
    v,f,w=text2d('GLACIER LINE',.135,BOLD,.98,1.05); S.decal(K,v,f,(-w/2-.1,vz(1.33)),.0012,mi('red'))
    v,f,w=text2d('1',.20,BOLD,1.); S.decal(K,v,f,(H-1.45,vz(2.45)),.0012,mi('black'))
# end walls and bellows
for s in(1,-1):
    y=s*H; t=1.; x=pr[:,0]*(1-.125); z=pr[:,1]-np.clip(pr[:,1]-2.7,0,1)*.13; pl=np.concatenate([np.stack([-x,z],1),np.stack([x,z],1)[::-1][1:]])[::-1]; E=Skin(lambda U,s=s,y=y:np.stack([-s*U[:,0],np.full(len(U),y),U[:,1]],1)); E.surface('end',pl,[MT[1],MT[2]],C,regions=[rrect(-.62,1.0,.62,3.12,.06)],h=.2); E.surface('end_in',pl*[.94,.97]+[0,.06],[MT[mi('wall')]],C,h=.3,off=-.08)
    for i in range(7): o=.02+i*.048; l=rrect(-.56+.02*(i%2),1.04,.56-.02*(i%2),3.05,.10); E.gasket(K,l,[(-.05,o),(.0,o+.012),(.05,o+.024),(.0,o+.036),(-.05,o+.048)],mi('bellows'),h=.15)
    for x_ in(-.95,.95): K.box((x_,s*(H+.03),1.62),(.10,.06,.16),bev=.012,m=mi('under')); K.tube(spl([(x_,s*(H+.06),1.56),(x_,s*(H+.16),1.42),(x_*.9,s*(H+.30),1.36),(x_*.85,s*(H+.36),1.38)],18),.018,8,mi('cable')); K.lathe((x_,s*(H-.005),1.12),(0,s,0),[(0,.07),(.03,.07),(.04,.055),(.045,0)],20,mi('black'))
    K.cyl((0,s*(H-.3),.70),(0,s*(H+.34),.70),.06,14,m=mi('under')); K.box((0,s*(H+.02),.70),(.4,.06,.36),bev=.02,m=mi('under'))
# roof: welded seams and the covers of the air conditioning lie on the curve of the roof
va=np.linspace(top+.075,VM,12); xa,za=prof(va); RX,RZ_=np.r_[-xa,xa[::-1][1:]],np.r_[za,za[::-1][1:]]
def over(x,y,h):
    """point at height h over the roof skin"""
    x,y,h=np.broadcast_arrays(np.asarray(x,float),np.asarray(y,float),np.asarray(h,float)); dz=np.gradient(RZ_,RX); g=np.interp(x,RX,dz); l=np.sqrt(1+g*g); return np.stack([x-g/l*h,y,np.interp(x,RX,RZ_)+h/l],-1)
for yy in np.arange(-5.6,5.7,1.6):
    w_,h_=np.meshgrid([-.016,-.012,-.004,.004,.012,.016],RX); k_=np.tile([-.002,.0025,.0050,.0050,.0025,-.002],(len(RX),1)); k_[[0,-1]]=-.004; K.grid(over(h_,yy+w_,k_),m=mi('roof'))          # the ends run into the roof
for s_ in(1,-1):
    A,B,R_=.60,.78,.10; a_=np.r_[-A,-A+.004,-A+.012,-A+.026,-A+.045,np.linspace(-A+.075,A-.075,17),A-.045,A-.026,A-.012,A-.004,A]; b_=np.r_[-B,-B+.004,-B+.012,-B+.026,-B+.045,np.linspace(-B+.075,B-.075,15),B-.045,B-.026,B-.012,B-.004,B]
    X_,Y_=np.meshgrid(a_,b_); qx,qy=np.abs(X_)-(A-R_),np.abs(Y_)-(B-R_); e_=R_-np.where((qx>0)&(qy>0),np.hypot(qx,qy),np.maximum(qx,qy)); t_=np.clip(e_/.045,0,1); h=np.where(e_<=0,-.004,.004+.046*np.sqrt(np.clip(1-(1-t_)**2,0,1)))          # rounded edge all round
    K.grid(over(X_,s_*7.28+Y_,h),m=mi('roof'))
    for x in np.linspace(-.40,.40,17): K.grid(over(np.array([[x-.013,x+.013]]*9),(s_*7.28+np.linspace(-.60,.60,9))[:,None],.0508),m=mi('under'))          # slots of the grille
    for x in(-.52,.52):
        for y in(-.66,0,.66): c=over(x,s_*7.28+y,.049); K.lathe(c,(0,0,1),[(0,.009),(.003,.009),(.0042,.007),(.0042,0)],12,mi('chrome'))          # screws
# underframe and bogies
K.box((0,0,.90),(2.45,LC-1.9,.16),m=mi('under')); K.box((0,0,.90),(1.9,LC-.2,.16),m=mi('under')); [K.box((sd*.78,y,.56),(.75,l,.50),bev=.025,m=mi('under')) for sd,y,l in((-1,1.9,2.4),(1,1.6,1.9),(-1,-1.8,1.8),(1,-1.9,2.6))]; K.cyl((-.3,3.9,.60),(-.3,2.4,.60),.17,20,m=mi('under'))
def bogie(yc):
    m,sp=mi('under'),mi('spring'); r=.375
    for a in(-.9,.9):
        y=yc+a; K.cyl((-.84,y,r),(.84,y,r),.065,16,m=m); 
        for sd in(-1,1): P=[(0,0),(0,.11),(.03,.13),(.035,.28),(0,.32),(0,.400),(.016,.405),(.028,.392),(.034,.378),(.10,.372),(.128,.366),(.132,.360),(.132,.325),(.10,.31),(.085,.28),(.08,.13),(.12,.11),(.12,0)]; K.lathe((sd*.47,y,r),(sd,0,0),P[:5],36,m); K.lathe((sd*.47,y,r),(sd,0,0),P[4:14],48,mi('tyre')); K.lathe((sd*.47,y,r),(sd,0,0),P[13:],36,m); K.box((sd*.90,y,r),(.20,.22,.22),bev=.03,m=m); K.lathe((sd*.99,y,r),(sd,0,0),[(0,.095),(.02,.095),(.05,.07),(.06,0)],20,m); [K.tube(*coil((sd*.90,y+d_),r+.06,r+.26,.052,.011,4.5,18),8,sp) for d_ in(-.17,.17)]; s2=np.sign(a); K.box((sd*.58,y+s2*.46,r+.06),(.09,.05,.26),bev=.012,m=m)
    for sd in(-1,1):
        o=np.array([(-1.28,.60),(-1.2,.50),(-.62,.50),(-.42,.34),(.42,.34),(.62,.50),(1.2,.50),(1.28,.60),(1.28,.68),(1.0,.72),(-1.0,.72),(-1.28,.68)]); B=Skin(lambda U,sd=sd:np.stack([np.full(len(U),sd*.90),yc+sd*U[:,0],U[:,1]],1)); B.surface('bframe',o,[MT[m]],C,h=.2,off=.03); B.surface('bframe',o,[MT[m]],C,h=.2,off=-.03); B.rim(K,o,.03,-.03,m)
        K.lathe((sd*.92,yc,.42),(0,0,1),[(0,.12),(.03,.17),(.08,.14),(.12,.17),(.17,.14),(.21,.17),(.27,.17),(.40,.15)],24,mi('bellows')); K.cyl((sd*1.05,yc+.30,.40),(sd*1.05,yc+.30,.86),.03,12,m=mi('galv')); K.box((sd*1.05,yc+.02,.42),(.07,.5,.06),bev=.01,m=mi('yellow' if 0 else 'under'))
    K.box((0,yc,.52),(1.7,.4,.18),bev=.03,m=m)
for yc in(6.5,-6.5): bogie(yc)
# interior
FL=1.02; K.box((0,0,FL-.02),(2.60,16.5,.04),m=mi('floor')); [K.box((0,s_*8.56,FL-.02),(2.24,.62,.04),m=mi('floor')) for s_ in(1,-1)]; K.box((0,0,3.470),(1.42,16.4,.026),bev=.01,m=mi("ceiling"))
for x in(-.62,.62): K.box((x,0,3.452),(.07,13.2,.018),m=mi('led')); K.box((x,0,3.456),(.12,13.3,.014),bev=.004,m=mi('alu'))
for x in(-.25,.25): K.box((x,0,3.455),(.30,13.2,.012),bev=.004,m=mi('ceiling'))
for yy in np.arange(-6.05,6.7,1.60): K.lathe((0,yy,3.458),(0,0,-1),[(0,.05),(.004,.05),(.006,.035),(.004,.03),(.004,0)],18,mi('alu'))
def sq(c,s,R=np.eye(3),p=4.,m=0,nu=26 if os.environ.get('LIGHT') else 56,nv=13 if os.environ.get('LIGHT') else 29):
    u=np.linspace(-np.pi,np.pi,nu,endpoint=False); v=np.linspace(-np.pi/2,np.pi/2,nv); pw=lambda x:np.sign(x)*np.abs(x)**(2/p); U,V=np.meshgrid(u,v); X=np.stack([s[0]*pw(np.cos(V))*pw(np.cos(U)),s[1]*pw(np.cos(V))*pw(np.sin(U)),s[2]*pw(np.sin(V))],-1)@np.asarray(R).T+np.asarray(c); i=np.arange((nv-1)*nu); r,k=divmod(i,nu); return X.reshape(-1,3),np.stack([r*nu+k,r*nu+(k+1)%nu,(r+1)*nu+(k+1)%nu,(r+1)*nu+k],1),m
def rotx(a): c,s=np.cos(a),np.sin(a); return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def seat(K,x,y,f):
    """f=+1 looks towards +Y"""
    M=np.diag([1,f,1.]); 
    def add(c,s,R=np.eye(3),p=4.,m='fabric'): v,q,m=sq(c,s,R,p,mi(m)); v=v*[1,f,1]+[x,y,FL]; K.add(v,q if f>0 else q[:,::-1],m)
    add((0,.03,.405),(.232,.255,.075),rotx(.06),5); add((0,-.238,.76),(.236,.064,.338),rotx(.20),5); add((-.192,-.222,.782),(.057,.080,.316),rotx(.20),3.8); add((.192,-.222,.782),(.057,.080,.316),rotx(.20),3.8); add((0,-.315,1.16),(.165,.055,.105),rotx(.16),4,'leather'); add((0,-.300,.70),(.233,.030,.47),rotx(.20),7,'shell'); add((0,.02,.335),(.225,.24,.03),np.eye(3),7,'shell')
    if os.environ.get('LIGHT'): return
    seat.n+=1; R=rotx(.20); c0=np.array([0,-.238,.76]); o_=R.T@(np.array([.192,-.222,.782])-c0); zz=np.linspace(-.285,.292,60); lo,hi=np.full(60,.1352),np.full(60,.192)
    yc=lambda a:.064*np.clip(1-np.abs(a/.236)**5-np.abs(zz/.338)**5,0,1)**.2; yw=lambda a:o_[1]+.080*np.clip(1-np.abs((a-.192)/.057)**3.8-np.abs((zz-o_[2])/.316)**3.8,0,1)**(1/3.8)
    for _ in range(40): mi_=(lo+hi)/2; g_=yc(mi_)>yw(mi_); lo,hi=np.where(g_,mi_,lo),np.where(g_,hi,mi_)
    y_=np.maximum(yc(lo),yw(lo))+.0012; y_[:3]-=[.016,.008,.003]; y_[-3:]-=[.003,.008,.016]
    for sx_ in((-1,1) if f>0 else ()): add((sx_*.2505,-.2550,.735),(.0075,.031,.335),np.eye(3),7.,'shell')          # cover strip where two seats stand back to back
    for sx_ in(-1,1):                                                                # welt cord in the joint between back and side cushion
        P_=(np.stack([sx_*(lo-.001),y_,zz],1)@R.T+c0)*[1,f,1]+[x,y,FL]; T_=np.gradient(P_,axis=0); T_/=np.linalg.norm(T_,axis=1,keepdims=True); a_=np.cross(T_,[0,f*1.,0]); a_/=np.linalg.norm(a_,axis=1,keepdims=True); q_=np.linspace(0,2*np.pi,8,endpoint=False); K.sweep([(.0046*np.cos(w),.0046*np.sin(w)) for w in q_],[(p_,a1,np.cross(t1,a1)) for p_,a1,t1 in zip(P_,a_,T_)],m=mi('leather'))
    def on(a,b,off): a,b=np.asarray(a,float),np.asarray(b,float); q=np.clip(1-np.abs(a/.233)**7-np.abs(b/.47)**7,0,1)**(1/7); return (np.stack([a,-(.030*q+off),b],-1)@R.T+[0,-.300,.70])*[1,f,1]+[x,y,FL]
    th=np.linspace(0,2*np.pi,96,endpoint=False); sg=lambda c,e:np.sign(c)*np.abs(c)**e; px,pz=.196*sg(np.cos(th),.22),.425*sg(np.sin(th),.13); tx,tz=np.gradient(px),np.gradient(pz); l=np.hypot(tx,tz)+1e-9; nx,nz=tz/l,-tx/l; i=np.arange(96); K.add(np.concatenate([on(px-nx*.0011,pz-nz*.0011,.0004),on(px+nx*.0011,pz+nz*.0011,.0004)]),np.stack([i,(i+1)%96,96+(i+1)%96,96+i],1),mi('black'))          # joint of the moulding
    for sx_ in(-1,1):
        for zz in(-.385,.30): c=on(sx_*.150,zz,0.); n_=(R@np.array([0,-1.,0]))*[1,f,1]; K.lathe(c-n_*.001,n_,[(0,.0062),(.0022,.0062),(.0030,.0050),(.0022,.0026),(.0022,0)],14,mi('chrome'))          # screws
    v,q,w=text2d(str(10+seat.n),.0185,BOLD,1.,res=3); u=(v[:,0]-w/2)*f; K.add(on(u,v[:,1]+.335-.009,.0034),q,mi('black')); b=np.array([(-.030,-.017),(.030,-.017),(.030,.017),(-.030,.017)]); K.add(np.concatenate([on(b[:,0],b[:,1]+.335,.0028),on(b[:,0],b[:,1]+.335,0.)]),[[0,1,2,3],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]],mi('lettering'))          # seat number
seat.n=0
NR=10
for i in range(8 if NEW else 0):
    y0=-(WB[i]+.80)
    for sx in(-1,1):
        for f in(1,-1):
            for x in(.52,1.005): NR+=1; ST.seat(K,mi,sx*x,y0-f*.545,f,NR)
            for x in(.275,.765): ST.arm(K,mi,sx*x,y0-f*.545,f)
            ST.legs(K,mi,sx,y0-f*.545,f)
        ST.table(K,mi,sx*.80,y0)
for i in range(0 if NEW else 8):
    y0=-(WB[i]+.80+0)   # bay centre; the panes are shifted by OFF on both flanks in opposite directions
    for sx in(-1,1):
        for x in(.52,1.005):
            for f in(1,-1): seat(K,sx*x,y0-f*.545,f)
        for f in(1,-1):
            for x in(.275,.765): K.box((sx*x,y0-f*.52,FL+.60),(.045,.30,.035),bev=.014,m=mi('leather')); K.box((sx*x,y0-f*.66,FL+.50),(.03,.05,.20),bev=.008,m=mi('shell'))
            K.box((sx*.76,y0-f*.60,FL+.17),(.62,.06,.05),bev=.01,m=mi('alu')); [K.box((sx*x,y0-f*.60,FL+.16),(.045,.30,.32),bev=.012,m=mi('alu')) for x in(.52,1.0)]
        K.box((sx*.80,y0,FL+.725),(.90,.50,.028),bev=.010,m=mi('table')); K.box((sx*.80,y0,FL+.708),(.86,.46,.02),m=mi('alu')); K.box((sx*1.10,y0,FL+.36),(.06,.09,.70),bev=.015,m=mi('alu'))
for sx in(-1,1): K.box((sx*1.262,0,FL+.755),(.10,13.3,.035),bev=.012,m=mi('wall')); K.box((sx*1.245,0,FL+.12),(.10,13.3,.20),bev=.01,m=mi('alu')); 
for s in(1,-1):
    PW=np.array([(.45,FL),(1.27,FL),(1.27,2.93),(.80,3.40),(.45,3.42)])
    for sx in(-1,1):
        for o_ in(-.025,.025): v,f=poly2d(PW if 1 else PW); K.add(np.stack([sx*v[:,0],np.full(len(v),s*6.78+o_),v[:,1]],1),f,mi('wall'))
        n_=len(PW); i_=np.arange(n_); K.add(np.concatenate([np.c_[sx*PW[:,0],np.full(n_,s*6.78-.025),PW[:,1]],np.c_[sx*PW[:,0],np.full(n_,s*6.78+.025),PW[:,1]]]),np.stack([i_,(i_+1)%n_,n_+(i_+1)%n_,n_+i_],1),mi('wall'))
        K.box((sx*.43,s*6.78,FL+1.05),(.05,.07,2.10),bev=.01,m=mi('alu')); K.box((sx*.86,s*6.74,FL+1.55),(.56,.012,.40),bev=.004,m=mi('table'))
    K.box((0,s*6.78,FL+2.24),(.92,.07,.30),bev=.01,m=mi('wall')); K.box((0,s*6.78,FL+1.04),(.82,.012,2.04),m=mi('glasspane')); K.cyl((.33,s*6.75,FL+.85),(.33,s*6.75,FL+1.25),.012,10,m=mi('chrome')); K.box((0,s*6.735,FL+2.22),(.55,.02,.12),bev=.003,m=mi('black')); v,f,w=text2d('Tirano   15:06' if s>0 else 'St. Moritz   15:06',.045,REG); v3=np.stack([(v[:,0]-w/2)*(-s*-1 if s<0 else -1)*(1 if s>0 else 1)*1.,np.full(len(v),s*6.722),FL+2.20+v[:,1]],1); v3[:,0]=(v[:,0]-w/2)*(1 if s>0 else -1); K.add(v3,f,mi('led'))
a_=K.arrays(); v_=a_['v']; q_=a_['q']; e_=np.abs(v_[:,1])>6.9; t_=np.clip((np.abs(v_[:,1])-YT)/.80,0,1); t_=t_*t_*(3-2*t_)*.35+t_*.65; z0_=v_[:,2]+np.clip(v_[:,2]-2.7,0,1)*.13*t_; xs_=np.interp(z0_,pr[:,1],pr[:,0])*(1-.125*t_)
for n_ in('floor','ceiling','wall','under','led','alu','table'):
    k_=np.zeros(len(v_),bool); k_[q_[a_['m']==mi(n_)].ravel()]=True; b_=k_&e_&(np.abs(v_[:,1])<H)&(v_[:,2]>.75)&(np.abs(v_[:,0])>xs_-.004); print('sticks out',n_,int(b_.sum()),np.round(v_[b_][:4],2).tolist())
o=kitmesh('coach_parts',a_,MT,C,sharp=36); print('coach',len(o.data.vertices),len(o.data.polygons))
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'lib/coach'+('_light' if os.environ.get('LIGHT') else os.environ.get('NAME',''))+'.blend')
if 'test' in args():
    cycles(1000,680,24,threads=int(args()[2]) if len(args())>2 else 4,bounces=(10,4,4,8,32)); world(az=328); m,t=material('g'); t.surf(t('BsdfPrincipled',{'Base Color':(.10,.09,.07,1),'Roughness':1.})); bpy.ops.mesh.primitive_plane_add(size=300,location=(0,0,-.15)); bpy.context.object.data.materials.append(m)
    V={'a':((-4.6,H+4.6,1.95),(-1.3,H-6.5,1.95),52),'i':((.0,-6.3,FL+1.62),(.0,3.0,FL+1.02),80),'t':((-9,H+9,9.),(0,0,2.4),58),'w':((-4.4,-1.2,2.55),(-1.3,-8.2,2.45),52),'r':((-3.2,-H-3.2,6.2),(0,-6.6,3.4),46),'e':((-3.4,-H-2.6,1.9),(-1.2,-7.4,1.9),50)}
    for k in args()[1]: e,a_,fv=V[k]; camera(e,a_,fov=fv); render(OUT+f'coach_{k}.jpg')
