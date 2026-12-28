"""the panorama coach of today for the game. Outside, windows and seats are the ones of the film (glacier-line/blender/b_coach.py); new are the openings in the end walls with floor plates and rubber walls in the bellows,
the vestibules, steps, and everything that moves as a model of its own. Written to b3d/lib/coach.blend, every top collection becomes game/pkg/<name>.glm:
  coach             body and inside                                                   zero point: middle of the coach, top of the rails
  coach_bogie       frame, springs, brakes                                            middle of the bogie, top of the rails
  coach_wheels      one axle with two wheels, turns around x                          middle of the axle
  coach_side_door   entrance door of the right side at y +DC; turned by 180 degrees the one of the left side at y -DC      (0, DC, 0)
  coach_end_door    one half of the glass door in the end wall, the other half is the same model turned by 180 degrees      middle of the half, foot
  coach_inner_door  glass door between saloon and vestibule                           middle of the leaf, foot
Started by b3d/py/b_coach.py. NAME=_test writes lib/coach_test.blend instead"""
import sys; sys.path[:0]=[__file__.rsplit('/',1)[0],'/tmp/claude-0/s/952884577171/scratchpad/b3d/py']
from st_coach_kit import *; import st_coach_kit as KT
def coll(n): c=bpy.data.collections.new(n); assert c.name==n; bpy.context.scene.collection.children.link(c); return c
reset(); C=coll('coach'); g=np.random.default_rng(18)
def cloth(name,tx,scale,col=(1,1,1),sat=1.,val=1.,rough=.9,sheen=.4):
    m,t=material(name); P=OBJ(t); c=t('HueSaturation',{'Saturation':sat,'Value':val,'Color':tex(t,tx,'diff',P,scale,True,.25)}); c=t.mix(1,c,col,'MULTIPLY'); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':rough,'Sheen Weight':sheen,'Sheen Roughness':.4,'Normal':t('Bump',{'Height':tex(t,tx,'disp',P,scale,True,.25),'Strength':.45,'Distance':.0022})})); return m
def shell_mat(name):
    """moulded plastic: fine grain, finger marks, a little scuffing"""
    m,t=material(name); P=OBJ(t); a=noise(t,P,6.,6.,.62); b=noise(t,t('Mapping',{0:P,3:(1.,1.,.25)}),34.,5.,.7); c=t.mix(t.ramp(a,[(.35,0),(.72,1)]),(.088,.092,.097),(.112,.117,.122)); c=t.mix(t.math('MULTIPLY',t.ramp(b,[(.62,0),(.74,1)]),.22),c,(.20,.20,.20)); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':t.math('ADD',.40,t.math('MULTIPLY',a,.24)),'Specular IOR Level':.42,'Normal':t('Bump',{'Height':t.math('ADD',noise(t,P,1500.,2.),t.math('MULTIPLY',noise(t,P,420.,3.),.8)),'Strength':.22,'Distance':.0005})})); return m
import glob
have={os.path.basename(p) for p in glob.glob(A+'textures/*')}; pick=lambda *n:next((x for x in n if x in have),None)
fab=pick('velour_velvet','poly_wool_herringbone'); lea=pick('fabric_leather_01','fabric_leather_02','brown_leather','leather_red_02','leather_white'); print('fabrics',fab,lea)
MN=['white','red','black','roof','rubber','chrome','under','galv','spring','tyre','lettering','pane','rpane','wall','ceiling','floor','fabric','leather','shell','table','led','alu','bellows','cable','yellow','glasspane','side','wood','edge','green','mat']
MT=[paint('coach_white',(.56,.63,.67),.26,.7,dirt=.22,z0=.6,z1=1.9),paint('coach_red',(.52,.012,.010),.26,.7,dirt=.28,z0=.5,z1=1.6),plain('frit',(.010,.011,.012),.10,coat=.9),paint('coach_roof',(.50,.53,.54),.42,.1,dirt=.75,z0=3.2,z1=4.2,dust=(.17,.15,.13),streak=.4),plain('rubber',(.012,.012,.012),.55,spec=.35),steel('chrome',(.70,.70,.69),.16),grime('under'),steel('galv_part',(.46,.47,.47),.42),grime('spring',(.10,.105,.11),amt=.22,rough=.42,metal=.3),steel('tyre',(.42,.40,.38),.34),plain('lettering',(.80,.79,.76),.45),pane('side_glass',(.66,.78,.72),1.0,.012),pane('roof_glass',(.44,.55,.58),1.10,.02),plain('wall_panel',(.52,.50,.45),.5,var=.04),plain('ceiling_panel',(.66,.66,.63),.5),plain('carpet',(.055,.060,.070),.95,bump=.5,scale=400.,var=.25),cloth('seat_fabric',fab,13.,(.30,.40,.66),.6,.75,sheen=.18),cloth('seat_leather',lea or 'brown_leather',3.,(.50,.12,.10),.9,.9,.45,.1),shell_mat('seat_shell'),plain('table_top',(.40,.27,.16),.28,coat=.4,var=.2,scale=60.),glow('led',(1.,.93,.82),10.),steel('alu',(.62,.63,.63),.35),plain('bellows',(.020,.020,.021),.7),plain('hose',(.018,.018,.018),.48),plain('yellow',(.62,.42,.02),.5),pane('door_glass',(.92,.96,.95),.8,.02)]
import seats as ST
MT+=[ST.side_mat('seat_side'),ST.wood_mat('table_wood','white_oak_veneer'),plain('table_edge',(.020,.019,.018),.42,spec=.4),plain('push_green',(.012,.26,.075),.30,coat=.5),plain('carpet_woven.001',(.050,.053,.056),.50,var=.42,scale=3400.,spec=.4)]
MT[MN.index('floor')]=cloth('carpet_woven','dirty_carpet',2.2,(.78,.92,1.35),.45,1.15,.95,.10); MT[MN.index('fabric')]=ST.moq_mat('seat_moquette'); MT[MN.index('leather')]=ST.leather_mat('seat_red_leather')
MI={n:i for i,n in enumerate(MN)}; MI['redplain'],MI['ink'],MI['redink']=MI['red'],MI['rubber'],MI['red']; mi=MI.__getitem__; KT.use(mi); K=Kit()
LC=18.2; H=LC/2; pr=bend([(1.300,.60),(1.345,1.05),(1.345,2.985),(.80,3.500),(0,3.590)],.0,2);
def fil(P,R,n=9):
    Q=[np.array(P[0])]
    for a,b,c,r in zip(P[:-2],P[1:-1],P[2:],R): a,b,c=map(np.array,(a,b,c)); u,w=(a-b)/np.linalg.norm(a-b),(c-b)/np.linalg.norm(c-b); k=r; Q+=[(b+u*k)*(1-t)**2+2*b*t*(1-t)+(b+w*k)*t*t for t in np.linspace(0,1,n)]
    return np.array(Q+[np.array(P[-1])])
pr=fil([(1.300,.60),(1.345,1.05),(1.345,2.99),(.80,3.505),(0,3.590)],[.12,.10,.22]); x_=np.linspace(.55,0,12)[1:]; pr=np.concatenate([pr[:-1],[(.55,3.59-.10625*.55)],np.stack([x_,3.59-.10625*.55+.10625/1.1*(.55**2-x_**2)],1)]); d=np.r_[0,np.cumsum(np.hypot(*np.diff(pr,axis=0).T))]; VM=d[-1]
vz=lambda z:float(np.interp(z,pr[:,1],d)); YT=H-.80
def prof(v): return np.interp(v,d,pr[:,0]),np.interp(v,d,pr[:,1])
def skin(sd,off=0.,o=(0.,0.,0.)):
    def f(U):
        y=sd*U[:,0]; x,z=prof(U[:,1]); t=np.clip((np.abs(y)-YT)/.80,0,1); t=t*t*(3-2*t)*.35+t*.65; x=x*(1-.125*t); z=z-np.clip(z-2.7,0,1)*.13*t; return np.stack([sd*x,y,z],1)-o
    return Skin(f)
WB=[-6.40+i*1.60 for i in range(9)]            # joints between panes, along the coach from the front (u grows to the rear on the left flank)
sill,knee,top=vz(1.815),vz(2.955),float(np.interp(-.86,-pr[:,0],d)); k2=knee+.075
OFF=.35
pan=[]
for i in range(8): a,b=WB[i]+OFF+.018,WB[i+1]+OFF-.018; pan.append((rrect(a,sill,b,knee,.022,4),rrect(a,k2,b,top,.022,4)))
FL=1.02; DC=7.43                                                                      # floor; middle of the entrance door along the coach: right side at +DC, left side at -DC (there the rules let people in and out)
dw=rrect(DC-.295,vz(1.87),DC+.105,vz(2.83),.055)                                      # window of the entrance door
dl,dh=rrect(DC-.40,vz(.98),DC+.40,vz(2.98),.05),rrect(DC-.405,vz(.98)-.005,DC+.405,vz(2.98)+.005,.055); DI=(DC-.375,DC+.375,vz(1.0),vz(2.95))          # leaf, hole in the outer wall, clear opening
band=np.array([(WB[0]+OFF-.06,sill-.055),(WB[-1]+OFF+.06,sill-.055),(WB[-1]+OFF+.06,top+.05),(WB[0]+OFF-.06,top+.05)])
vb=vz(1.045)
cw=lambda q:np.array(q)                                                               # profiles go outwards on the upper side and come back below
for sd in(-1,1):
    S=skin(sd); e=lambda s:-H+s     # u measured from the leading end of this flank
    q=lambda s:(-H+s)
    cut=lambda c,w=0.:[(c-1.42,.0),(c-1.18,vz(.86)),(c+1.18+w,vz(.86)),(c+1.42+w,.0)]          # over the bogies; wider where the steps hang
    ou=[(-H,0)]+cut(-6.5)+cut(6.5,.24)+[(H,0),(H,VM),(-H,VM)]; ou=np.array(ou)
    red=[rrect(-H-.1,-.1,H+.1,vb)]; endA=np.array([(-H-.1,vb-.01),(-H+1.42,vb-.01),(-H+1.86,knee),(-H+1.80,k2),(-H+1.10,VM),(-H+1.10,VM+.1),(-H-.1,VM+.1)]); endB=np.array([(H+.1,vb-.01),(H+.1,VM+.1),(H-1.10,VM+.1),(H-1.10,VM),(H-1.25,k2),(H-1.18,knee),(H-.86,vb-.01)])
    fl=np.array([(.42,3.02),(.05,2.29),(.05,1.82),(.90,1.73),(1.07,2.47),(.97,2.51),(1.04,3.00)]); fl=np.stack([fl[:,0],[vz(z) for z in fl[:,1]]],1); fA=fl*[1,1]+[-H,0]; fB=(fl*[-.62,1]+[H,0])[::-1]
    S.surface('body',ou,[MT[0],MT[1],MT[1],MT[1],MT[0],MT[0],MT[2],MT[3]],C,holes=[p for q_ in pan for p in q_]+[dh],regions=[*red,endA,endB,fA,fB,band,rrect(-H+1.16,top+.12,H-1.16,VM+.1)],h=.075)
    S.surface('body_in',np.array([(-H+.1,DI[2]),(DI[0],DI[2]),(DI[0],DI[3]),(DI[1],DI[3]),(DI[1],DI[2]),(H-.1,DI[2]),(H-.1,VM),(-H+.1,VM)]),[MT[mi('wall')],MT[mi('ceiling')]],C,holes=[p for q_ in pan for p in q_],regions=[rrect(-H,vz(3.40),H,VM+.1)],h=.12,off=-.060)
    for lo,hi in pan:
        S.surface('pane',lo,[MT[mi('pane')]],C,h=.10,off=-.002); S.surface('pane',hi,[MT[mi('rpane')]],C,h=.06,off=-.002)
        for l in(lo,hi): S.rim(K,l,-.001,-.062,mi('rubber'),h=.08); S.gasket(K,l,[(.002,-.001),(-.012,-.0015),(-.012,-.006),(.002,-.006)],mi('rubber'),h=.08)
    # frame of the entrance door: rebate with its rubber, clear opening, frame inside, steps
    di=rrect(DI[0],DI[2],DI[1],DI[3]); S.rim(K,dh,0,-.050,mi('rubber'),h=.06); S.surface('rebate',dh,[MT[mi('rubber')]],C,holes=[di],h=.10,off=-.050); S.rim(K,di,-.050,-.062,mi('alu'),h=.10); S.gasket(K,di,[(-.001,-.0595),(.036,-.0595),(.038,-.066),(.034,-.071),(.002,-.071),(-.001,-.068)],mi('alu'),h=.10); S.gasket(K,di,[(-.004,-.046),(.006,-.046),(.006,-.0505),(-.004,-.0505)],mi('rubber'),h=.10)
    for x_ in(DC-.355,DC+.355): K.box((sd*1.235,sd*x_,.695),(.17,.010,.335),bev=.003,m=mi('galv')); [K.lathe((sd*q_,sd*(x_+(.005 if x_>DC else -.005)),.835),(0,sd*(1 if x_>DC else -1),0),[(0,.011),(.007,.011),(.007,0)],6,mi('chrome')) for q_ in(1.185,1.285)]
    for z_,x0,x1 in((.80,1.150,1.352),(.555,1.165,1.352)):                             # two steps of folded sheet with ribs and a yellow edge
        K.box((sd*(x0+x1)/2,sd*DC,z_),(x1-x0,.70,.022),bev=.003,m=mi('galv')); [K.box((sd*(x0+.018+k_*.0225),sd*DC,z_+.0125),(.007,.66,.006),bev=.0015,m=mi('galv')) for k_ in range(int((x1-x0-.03)/.0225))]; K.box((sd*(x1-.004),sd*DC,z_+.002),(.012,.70,.030),bev=.003,m=mi('yellow'))
    # joints, lettering
    for u in np.arange(-H+3.4,H-3.0,2.1): S.gasket(K,np.array([(u,.02),(u+.003,.02),(u+.02,vb-.02),(u+.017,vb-.02)]),[(-.002,.0003),(.002,.0003),(.002,.0012),(-.002,.0012)],mi('rubber'),h=.2)
    S.box(K,-.9-1.5,vz(.84),(.14,.012,.19),.003,.004,mi('yellow')); L=mi('lettering')
    for b,c,du,z in(('Ap 6141',.085,4.0,.86),('GL  50 85',.05,4.0,.76),('24 t',.045,4.60,.76),('18,2 m',.045,4.84,.76)): v,f,w=text2d(b,c,BOLD if c>.06 else REG,.92); S.decal(K,v,f,(du-.4,vz(z)),.0012,L)
    v,f,w=text2d('GLACIER LINE',.135,BOLD,.98,1.05); S.decal(K,v,f,(-w/2-.1,vz(1.33)),.0012,mi('red'))
    v,f,w=text2d('1',.20,BOLD,1.); S.decal(K,v,f,(6.924-w/2,vz(2.45)),.0012,mi('black'))
# end walls: opening in the middle, black field round it, bellows
OW,OH=.45,2.98; Y1,Y0=H,8.985                                                         # half width and top of the opening; outer and inner side of the wall
v_=np.linspace(DI[2],VM,70); _in={}
def inner(y):
    """outline of the inside at the place y: x and z from the floor to the middle of the ceiling"""
    y=round(float(y),4)
    if y not in _in: S=skin(1); U=np.stack([np.full(70,y),v_],1); p=S.P(U)-S.N(U)*.060; _in[y]=p[:,[0,2]]
    return _in[y]
def hw(y,z=1.5): p=inner(y); return float(np.interp(z,p[:,1],p[:,0]))                  # half width of the inside
def zc(x,y): p=inner(y)[::-1]; return float(np.interp(abs(x),p[:,0],p[:,1]))           # height of the ceiling skin
for s in(1,-1):
    y=s*H; x=pr[:,0]*(1-.125); z=pr[:,1]-np.clip(pr[:,1]-2.7,0,1)*.13; pl=np.concatenate([np.stack([-x,z],1),np.stack([x,z],1)[::-1][1:]])[::-1]; E=Skin(lambda U,s=s,y=y:np.stack([-s*U[:,0],np.full(len(U),y),U[:,1]],1)); E.surface('end',pl,[MT[1],MT[2]],C,holes=[rrect(-OW-.012,1.0,OW+.012,OH+.012)],regions=[rrect(-.62,.94,.62,3.12,.06)],h=.2)
    p=inner(Y0)+[.012,0]; p[-1,0]=0; I_=Skin(lambda U,s=s:np.stack([s*U[:,0],np.full(len(U),s*Y0),U[:,1]],1)); I_.surface('end_in',np.concatenate([[(OW,1.0)],p,(p*[-1,1])[::-1][1:],[(-OW,1.0),(-OW,OH),(OW,OH)]]),[MT[mi('wall')]],C,h=.2)
    for i in range(7): o=.02+i*.048; l=rrect(-.56+.02*(i%2),.952,.56-.02*(i%2),3.05,.10); E.gasket(K,l,[(-.05,o),(.0,o+.012),(.05,o+.024),(.0,o+.036),(-.05,o+.048)],mi('bellows'),h=.15)
    E.gasket(K,rrect(-.548,.940,.548,3.062,.11),[(-.030,.3560),(.030,.3560),(.030,.3400),(-.030,.3400)],mi('under'),h=.15)                      # steel ring that couples to the next coach
    for x_ in(-.95,.95): K.box((x_,s*(H+.03),1.62),(.10,.06,.16),bev=.012,m=mi('under')); K.tube(spl([(x_,s*(H+.06),1.56),(x_,s*(H+.16),1.42),(x_*.9,s*(H+.30),1.36),(x_*.85,s*(H+.36),1.38)],18),.018,8,mi('cable')); K.lathe((x_,s*(H-.005),1.12),(0,s,0),[(0,.07),(.03,.07),(.04,.055),(.045,0)],20,mi('black'))
    K.cyl((0,s*(H-.3),.70),(0,s*(H+.34),.70),.06,14,m=mi('under')); K.box((0,s*(H+.02),.70),(.4,.06,.36),bev=.02,m=mi('under'))
# roof: welded seams and the covers of the air conditioning lie on the curve of the roof
va=np.linspace(top+.075,VM,12); xa,za=prof(va); RX,RZ_=np.r_[-xa,xa[::-1][1:]],np.r_[za,za[::-1][1:]]
def over(x,y,h):
    """point at height h over the roof skin"""
    x,y,h=np.broadcast_arrays(np.asarray(x,float),np.asarray(y,float),np.asarray(h,float)); dz=np.gradient(RZ_,RX); g=np.interp(x,RX,dz); l=np.sqrt(1+g*g); return np.stack([x-g/l*h,y,np.interp(x,RX,RZ_)+h/l],-1)
def lying(X,m):
    """grid that looks upwards"""
    c=(np.asarray(X).shape[0]//2,np.asarray(X).shape[1]//2); d=np.cross(X[c[0]-1,c[1]]-X[c[0]-1,c[1]-1],X[c[0],c[1]-1]-X[c[0]-1,c[1]-1])[2]; K.grid(X,m=mi(m),flip=bool(d<0))
for yy in np.arange(-5.6,5.7,1.6):
    w_,h_=np.meshgrid([-.016,-.012,-.004,.004,.012,.016],RX); k_=np.tile([-.002,.0025,.0050,.0050,.0025,-.002],(len(RX),1)); k_[[0,-1]]=-.004; lying(over(h_,yy+w_,k_),'roof')          # the ends run into the roof
for s_ in(1,-1):
    A,B,R_=.60,.78,.10; a_=np.r_[-A,-A+.004,-A+.012,-A+.026,-A+.045,np.linspace(-A+.075,A-.075,17),A-.045,A-.026,A-.012,A-.004,A]; b_=np.r_[-B,-B+.004,-B+.012,-B+.026,-B+.045,np.linspace(-B+.075,B-.075,15),B-.045,B-.026,B-.012,B-.004,B]
    GX,GY=np.meshgrid(a_,b_); qx,qy=np.abs(GX)-(A-R_),np.abs(GY)-(B-R_); e_=R_-np.where((qx>0)&(qy>0),np.hypot(qx,qy),np.maximum(qx,qy)); t_=np.clip(e_/.045,0,1); h=np.where(e_<=0,-.004,.004+.046*np.sqrt(np.clip(1-(1-t_)**2,0,1)))          # rounded edge all round
    lying(over(GX,s_*7.28+GY,h),'roof')
    for x in np.linspace(-.40,.40,17): lying(over(np.array([[x-.013,x+.013]]*9),(s_*7.28+np.linspace(-.60,.60,9))[:,None],.0508),'under')          # slots of the grille
    for x in(-.52,.52):
        for y in(-.66,0,.66): c=over(x,s_*7.28+y,.049); K.lathe(c,(0,0,1),[(0,.009),(.003,.009),(.0042,.007),(.0042,0)],12,mi('chrome'))          # screws
# underframe
K.box((0,0,.90),(2.45,LC-1.9,.16),m=mi('under')); K.box((0,0,.90),(1.9,LC-.2,.16),m=mi('under')); [K.box((sd*.78,y,.56),(.75,l,.50),bev=.025,m=mi('under')) for sd,y,l in((-1,1.9,2.4),(1,1.6,1.9),(-1,-1.8,1.8),(1,-1.9,2.6))]; K.cyl((-.3,3.9,.60),(-.3,2.4,.60),.17,20,m=mi('under'))
# ---- the vestibules. Written for the front one (y > 0, door on the right); the rear one is the same turned by 180 degrees. kind 0: rack for luggage opposite the door, kind 1: toilet
def vestibule(kind):
    Q=Kit(); y=np.linspace(6.755,9.02,40); w=np.array([hw(q,1.04)+.004 for q in y]); w=np.where((y>DC-.38)&(y<DC+.38),np.maximum(w,1.293),w); P=np.concatenate([np.c_[w,y],np.c_[-w,y][::-1]]); v,f=poly2d(P); Q.add(np.c_[v,np.full(len(v),FL+.0015)],f,mi('mat')); Q.box((0,8.60,FL-.03),(2.2,.84,.05),m=mi('under'))
    al,wa,ru,bl=mi('alu'),mi('wall'),mi('rubber'),mi('black')
    Q.box((0,6.78,FL+.002),(.81,.075,.006),bev=.002,m=al); [Q.box((0,6.78+e_,FL+.0055),(.79,.004,.003),bev=.001,m=al) for e_ in(-.024,-.012,.012,.024)]          # door sill to the saloon
    Q.box((1.232,DC,FL+.0025),(.120,.750,.007),bev=.002,m=al); [Q.box((1.190+i*.014,DC,FL+.0065),(.005,.735,.003),bev=.001,m=al) for i in range(8)]; Q.box((1.150,DC,FL+.0022),(.036,.750,.005),bev=.001,m=mi('yellow'))
    # skirting
    def skirt(y0,y1,sg): u=np.linspace(y0,y1,max(int((y1-y0)/.12),2)); Q.sweep([(0.,0.),(.0,.085),(-.004,.090),(-.010,.085),(-.012,.0)],[((sg*hw(q,1.06),q,FL),(sg*1.,0,0),(0,0,1.)) for q in u],m=al,cap=True)
    skirt(6.806,DC-.42,1); skirt(DC+.42,7.965,1); (skirt(6.806,8.985,-1) if kind==0 else skirt(8.26,8.985,-1))
    # ceiling behind the flat part, lamp
    Q.add([(-.73,8.195,3.4568),(.73,8.195,3.4568),(.73,8.99,3.330),(-.73,8.99,3.330)],[[3,2,1,0]],mi('ceiling')); Q.box((0,7.52,3.4530),(.150,1.040,.014),bev=.005,m=al); Q.box((0,7.52,3.4452),(.052,.94,.006),bev=.002,m=mi('led')); [screw(Q,(e_*.055,7.52+f_*.49,3.446),(0,0,-1)) for e_ in(-1,1) for f_ in(-1,1)]
    p=inner(8.98); path=[(e_*q[0],8.978,q[1]) for e_ in(1,) for q in p[2:]]+[(-q[0],8.978,q[1]) for q in p[2:][::-1][1:]]; Q.tube(path,.009,8,al)          # corner strip where walls and end wall meet
    # ---- end wall: frame, jambs with the slot for the leaves, rubber fingers, drive above the door
    for sx in(-1,1):
        Q.box((sx*(OW+.030),Y0-.009,(FL+OH)/2+.02),(.060,.020,OH-FL+.10),bev=.004,m=al); Q.box((sx*(OW+.006),9.0015,(FL+OH)/2),(.014,.037,OH-FL+.03),bev=.002,m=al); Q.box((sx*(OW+.006),9.0825,(FL+OH)/2),(.014,.043,OH-FL+.03),bev=.002,m=al); Q.box((sx*(OW+.012),9.1005,(FL+OH)/2),(.034,.010,OH-FL+.05),bev=.002,m=al)
        for yy in(9.0212,9.0602): Q.box((sx*(OW-.0005),yy,(FL+OH)/2),(.0045,.0050,OH-FL),bev=.001,m=ru)
        [screw(Q,(sx*(OW+.044),Y0-.019,z),(0,-1,0)) for z in np.linspace(FL+.12,OH-.10,6)]
    Q.box((0,Y0-.009,OH+.030),(2*OW-.0005,.020,.060),bev=.004,m=al); Q.box((0,9.0015,OH+.006),(2*OW+.02,.037,.014),bev=.002,m=al); Q.box((0,9.0825,OH+.006),(2*OW+.02,.043,.014),bev=.002,m=al); Q.box((0,9.041,OH+.030),(2*OW+.05,.050,.012),m=bl)
    Q.box((0,9.0425,FL-.002),(2*OW+.02,.122,.010),bev=.002,m=al); [Q.box((0,yy,FL+.0035),(2*OW,.005,.003),bev=.001,m=al) for yy in(8.995,9.007,9.076,9.088)]; Q.box((0,9.041,FL+.0032),(2*OW,.010,.004),m=bl)
    prism(Q,[(.52,0),(.52,.105),(.505,.125),(-.505,.125),(-.52,.105),(-.52,0)],(0,Y0-.075,OH+.062),(1,0,0),(0,0,1),(0,1,0),.075,'wall'); Q.box((0,Y0-.0755,OH+.125),(1.02,.0015,.003),m=bl); Q.lathe((0,Y0-.074,OH+.100),(0,-1,0),[(0,.021),(.004,.021),(.011,.015),(.014,.0)],28,bl); [screw(Q,(e_*.48,Y0-.0755,OH+.088),(0,-1,0)) for e_ in(-1,1)]
    label(Q,'NEXT COACH',(-.30,Y0-.0755,OH+.093),(1,0,0),.020,'black'); label(Q,'NO SMOKING',(.30,Y0-.0755,OH+.093),(1,0,0),.020,'black')
    # button that opens it, on both sides of the door frame a finger wide
    o=np.array([.60,Y0,2.02]); plate(Q,o,(1,0,0),.074,.120,.007,'alu',.012); Q.lathe(o+[0,-.006,.018],(0,-1,0),[(0,.0255),(.003,.0255),(.004,.022)],32,mi('chrome')); Q.lathe(o+[0,-.006,.018],(0,-1,0),[(.001,.0212),(.0052,.0212),(.0066,.0185),(.0068,0)],32,mi('green')); label(Q,'OPEN',o+[0,-.0072,-.036],(1,0,0),.0105,'black')
    # ---- beside the entrance door: control panel, emergency release, grab bars, cover of the drive above it
    x=hw(6.89); o=np.array([x-.001,6.892,2.10]); ex=np.array([0,-1.,0]); nn=np.array([-1.,0,0]); plate(Q,o,ex,.094,.300,.008,'alu',.010); c=o+[-.0085,0,-.075]; Q.lathe(c,nn,[(0,.030),(.004,.030),(.0055,.026)],36,mi('chrome')); Q.lathe(c,nn,[(.001,.0255),(.0060,.0255),(.0078,.0225),(.0080,0)],36,mi('green')); label(Q,'OPEN',c+[0,0,-.046],ex,.0125,'black'); c=o+[-.0085,0,.020]; Q.lathe(c,nn,[(0,.0185),(.004,.0185),(.0052,.0165)],28,mi('chrome')); Q.lathe(c,nn,[(.001,.0162),(.0056,.0162),(.0070,.0140),(.0071,0)],28,mi('red')); label(Q,'CLOSE',c+[0,0,-.031],ex,.0095,'black')
    for i in range(5):
        for j in range(5):
            if abs(i-2)+abs(j-2)<4: Q.lathe(o+[-.0078,(i-2)*.0085,.095+(j-2)*.0085],nn,[(.0008,.0026),(.0007,0)],8,bl)
    [screw(Q,o+[-.0080,e_*.039,f_*.141],nn) for e_ in(-1,1) for f_ in(-1,1)]
    o=np.array([x-.001,6.892,2.42]); plate(Q,o,ex,.094,.190,.030,'red',.010); plate(Q,o+[-.030,0,.016],ex,.070,.110,.0008,'black',.006); Q.box(o+[-.040,0,.022],(.016,.018,.090),bev=.005,m=mi('chrome')); Q.cyl(o+[-.031,0,.058],o+[-.052,0,.058],.012,20,m=mi('chrome')); label(Q,'EMERGENCY',o+[-.0302,0,-.062],ex,.0088,'lettering'); label(Q,'RELEASE',o+[-.0302,0,-.078],ex,.0088,'lettering')
    for yy in(DC-.450,DC+.455): x=hw(yy); grab(Q,(x,yy,1.86),(x,yy,2.66),(-1,0,0))
    P=[(1.283,2.965),(1.290,2.985),(1.250,3.040),(1.165,3.120),(1.078,3.205),(1.060,3.195),(1.060,3.045),(1.078,3.018),(1.130,2.966)]; prism(Q,P,(0,DC-.47,0),(1,0,0),(0,0,1),(0,1,0),.94,'wall'); [screw(Q,(1.0605,DC+e_,3.12),(-1,0,0)) for e_ in(-.40,0,.40)]; label(Q,'MIND THE STEP',(1.0600,DC,3.085),ex,.022,'black')
    # ---- cupboard for the electric things behind the door
    y0,y1,x0=7.972,8.984,.650; P=inner(y0)+[.008,0]; k=P[:,0]>x0; P=np.concatenate([[(x0,FL)],P[k],[(x0,zc(x0,y0)+.008)]]); v,f=poly2d(P); f=np.asarray(f); Q.add(np.c_[v[:,0],np.full(len(v),y0),v[:,1]],f,wa); yy=np.linspace(y0,y1,12); Q.grid(np.stack([np.stack([np.full(12,x0),yy,np.full(12,FL)],1),np.stack([np.full(12,x0),yy,[zc(x0,q)+.004 for q in yy]],1)]),m=bl,flip=True); Q.box((x0-.004,y0-.004,(FL+zc(x0,y0))/2),(.026,.026,zc(x0,y0)-FL),bev=.006,m=al)
    def leaf(z0,z1,ya,yb,m='wall'): plate(Q,(x0-.0005,(ya+yb)/2,(z0+z1)/2),ex,yb-ya,z1-z0,.016,m,.010,back=.004)
    ya,yb=y0+.012,y1-.012; leaf(FL+.105,FL+.500,ya,yb); leaf(FL+.504,2.830,ya,yb); leaf(2.834,3.285,ya,yb); Q.box((x0-.004,(ya+yb)/2,FL+.050),(.010,yb-ya,.096),bev=.002,m=al)
    for i in range(9): z=FL+.165+i*.034; Q.box((x0-.0170,(ya+yb)/2,z),(.004,.70,.016),bev=.0015,m=bl); Q.box((x0-.0200,(ya+yb)/2,z+.007),(.010,.71,.004),np.array([[.88,0,.48],[0,1,0],[-.48,0,.88]]),bev=.001,m=wa)          # louvre
    for z in(1.70,2.45,3.06): c=np.array([x0-.0165,ya+.045,z]); Q.lathe(c,nn,[(0,.0125),(.0018,.0125),(.0026,.0110),(.0012,.0072),(-.004,.0060)],28,mi('chrome')); Q.box(c+[.001,0,0],(.004,.0075,.0075),m=bl)          # square keys
    [Q.cyl((x0-.010,yb-.004,z),(x0-.010,yb-.004,z+.060),.0065,12,m=mi('chrome')) for z in(1.62,2.12,2.68,2.90,3.16)]
    for z,a_,b_ in((2.62,'AIR CONDITIONING','LIGHTING   DOORS'),): plate(Q,(x0-.0165,(ya+yb)/2,z),ex,.300,.070,.0014,'lettering',.004); label(Q,a_,(x0-.0181,(ya+yb)/2,z+.014),ex,.0155,'black'); label(Q,b_,(x0-.0181,(ya+yb)/2,z-.015),ex,.0125,'black',font=REG)
    lightning(Q,(x0-.0165,(ya+yb)/2,2.745),ex,Z,.062)
    # ---- bin and fire extinguisher beside the end door
    b0,b1,yb_=-1.085,-.560,8.700; Q.box(((b0+b1)/2,(yb_+Y0)/2,FL+.50),(b1-b0,Y0-yb_,.98),bev=.010,m=wa); Q.box(((b0+b1)/2,(yb_+Y0)/2,FL+.999),(b1-b0+.016,Y0-yb_+.008,.022),bev=.007,m=mi('edge')); Q.box(((b0+b1)/2,yb_+.004,FL+.055),(b1-b0-.004,.010,.09),bev=.002,m=al)
    for i,t in enumerate(('PAPER','WASTE')):
        cx=b0+(b1-b0)*(.27+.46*i); plate(Q,(cx,yb_,FL+.430),(1,0,0),.225,.600,.010,'wall',.008,back=.004); plate(Q,(cx,yb_-.010,FL+.815),(1,0,0),.200,.120,.004,'alu',.012); plate(Q,(cx,yb_-.0138,FL+.815),(1,0,0),.172,.092,.0012,'black',.008); plate(Q,(cx,yb_-.0140,FL+.818),(1,0,0),.166,.080,.0050,'alu',.006); Q.box((cx,yb_-.022,FL+.788),(.120,.008,.008),bev=.003,m=mi('chrome')); label(Q,t,(cx,yb_-.0104,FL+.690),(1,0,0),.0150,'black'); Q.lathe((cx+.085,yb_-.010,FL+.43),(0,-1,0),[(0,.0105),(.0016,.0105),(.0022,.0092),(.0010,.006),(-.004,.005)],24,mi('chrome'))
    extinguisher(Q,at4(-.830,Y0,2.180)); firesign(Q,(-.830,Y0,2.80),(1,0,0))
    # ---- notice of the last day on the back of the partition
    o=np.array([.86,6.8055,2.42]); ex2=np.array([-1.,0,0]); plate(Q,o,ex2,.445,.600,.0145,'alu',.006); plate(Q,o+[0,.0146,0],ex2,.420,.575,.0004,'lettering',.001); b=lambda z,h,m,w=.420,x=0.:Q.box(o+[-x,.0152,z],(w,.0006,h),m=mi(m)); b(.215,.145,'red'); label(Q,'LAST DAY',o+[0,.0156,.222],ex2,.054,'lettering'); label(Q,'OF  THE  OLD  LINE',o+[0,.0156,.168],ex2,.0165,'lettering',space=1.1)
    for i,(t,c,fo) in enumerate((('This train is the last one.',.0205,BOLD),('Tonight the tunnel is closed for good.',.0150,REG),('From tomorrow please take the bus.',.0150,REG),('Thank you for travelling with us.',.0150,REG))): label(Q,t,o+[0,.0156,[.092,.040,.008,-.024][i]],ex2,c,'black',font=fo)
    M_=np.array([(-.20,-.215),(.20,-.215),(.20,-.165),(.135,-.120),(.095,-.140),(.030,-.070),(-.015,-.112),(-.050,-.092),(-.115,-.150),(-.16,-.128),(-.20,-.160)]); v,f=poly2d(M_); Q.add(o+[0,.0154,0]+v[:,:1]*ex2+v[:,1:2]*Z,f,mi('side')); W_=np.array([(.030,-.070),(-.015,-.112),(.004,-.108),(.018,-.118),(.034,-.104),(.056,-.112),(.066,-.106)]); v,f=poly2d(W_); Q.add(o+[0,.0157,0]+v[:,:1]*ex2+v[:,1:2]*Z,f,mi('lettering')); label(Q,'GLACIER LINE',o+[0,.0156,-.250],ex2,.0200,'red',space=1.05)
    if kind==0:                                                                      # rack for luggage: two shelves of steel tube, a rail in front of each, a mat below
        xa,xb,ya,yb=-1.250,-.640,6.870,8.300; T=.0135
        for yy in(ya,(ya+yb)/2,yb): Q.cyl((xb,yy,FL),(xb,yy,3.02),T,20,m=al); Q.tube(bend([(xb,yy,3.00),(xb,yy,3.10),(xa+.09,yy,3.10)],.07,8),T,20,al); Q.lathe((xb,yy,FL),(0,0,1),[(0,.034),(.004,.034),(.007,.030),(.010,T)],28,al); [Q.lathe((-hw(yy,z)-.001,yy,z),(1,0,0),[(0,.026),(.005,.026),(.007,T),(.05,T)],24,al) for z in(1.64,2.28)]
        for z in(1.64,2.28):
            [Q.cyl((-hw(yy,z)+.02,yy,z),(xb,yy,z),.0105,16,m=al) for yy in(ya,(ya+yb)/2,yb)]; [Q.cyl((x_,ya,z+.0105),(x_,yb,z+.0105),.0062,12,m=al) for x_ in np.linspace(xa+.03,xb-.055,9)]; Q.cyl((xb,ya,z+.095),(xb,yb,z+.095),.0085,16,m=al); Q.cyl((xb,ya,z),(xb,yb,z),.0105,16,m=al)
        Q.box((xb+.004,(ya+yb)/2,FL+.05),(.012,yb-ya,.10),bev=.003,m=al); plate(Q,(xb+.012,(ya+yb)/2,2.375),(0,1,0),.34,.060,.004,'lettering',.006); label(Q,'LUGGAGE',(xb+.0162,(ya+yb)/2,2.375),(0,1,0),.0270,'black',space=1.08)
    else:                                                                            # toilet: a cabin with a round corner
        xf,ye,r=-.520,8.250,.070; a=np.linspace(0,np.pi/2,9); pt=[(xf,q) for q in np.linspace(6.80,ye-r,14)]+[(xf-r+r*np.cos(t),ye-r+r*np.sin(t)) for t in a[1:]]+[(q,ye) for q in np.linspace(xf-r,-hw(ye,1.5)-.004,26)[1:]]; zt=[zc(q[0],min(q[1],ye))+.006 for q in pt]; Q.grid(np.stack([[(*q,FL) for q in pt],[(*q,t) for q,t in zip(pt,zt)]]),m=wa,flip=True)
        q=np.array(pt); t=np.gradient(q,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True); no=np.c_[t[:,1],-t[:,0],np.zeros(len(q))]; no*=np.sign((no[0]*[1,0,0]).sum()); Q.sweep([(0.,0.),(.0,.100),(.004,.105),(.0095,.100),(.0105,.0)],[((*p_,FL),n_,Z) for p_,n_ in zip(q,no)],m=al)
        yc,wd,z0,z1=7.440,.640,FL+.012,FL+1.975; ey=np.array([0,1.,0]); o=np.array([xf,yc,(z0+z1)/2]); plate(Q,o,ey,wd+.110,z1-z0+.058,.014,'alu',.060); plate(Q,o+[.0135,0,-.004],ey,wd+.012,z1-z0+.010,.0012,'black',.040); plate(Q,o+[.010,0,-.002],ey,wd,z1-z0,.013,'wood',.036,edge='edge')
        c=o+[.0230,wd/2-.070,.055]; Q.lathe(c,X_,[(0,.0260),(.006,.0260),(.0085,.0235),(.0085,.0110),(.030,.0100)],32,mi('chrome')); Q.tube(bend([c+[.020,0,0],c+[.052,0,0],c+[.052,-.125,0]],.022,8),.0098,18,mi('chrome')); c=c+[0,0,.115]; Q.lathe(c,X_,[(0,.0290),(.004,.0290),(.006,.0265),(.006,.0205),(.0045,.0205)],36,mi('chrome'))
        a=np.linspace(0,np.pi,17); [Q.add(np.concatenate([[c+[.0050,0,0]],np.stack([np.full(17,c[0]+.0050),c[1]+.0204*np.cos(a),c[2]+k_*.0204*np.sin(a)],1)]),np.array([[0,i+1,i+2] if k_>0 else [0,i+2,i+1] for i in range(16)]),mi(m)) for k_,m in((1,'green'),(-1,'lettering'))]
        plate(Q,o+[.0232,0,.640],ey,.150,.150,.0020,'lettering',.010); label(Q,'WC',o+[.0254,0,.640],ey,.070,'black')
        for i in range(8): z=z0+.095+i*.026; Q.box((xf+.0240,yc,z),(.004,.330,.012),bev=.001,m=bl); Q.box((xf+.0262,yc,z+.006),(.010,.340,.0035),np.array([[.88,0,-.48],[0,1,0],[.48,0,.88]]),bev=.001,m=mi('edge'))
        grab(Q,(xf,7.93,1.80),(xf,7.93,2.55),(1,0,0),m='alu')
    return Q
def passage(s):
    """floor plate and rubber walls inside the bellows. The rear end of a coach lies over the front end of the next one, so that nothing opens in a bend"""
    Q=Kit(); front=s>0; al=mi('alu'); w,zt,x,zd,y1=(.468,FL-.004,.486,2.996,9.502) if front else (.452,FL+.008,.471,2.984,9.518)
    Q.box((0,(9.095+y1)/2,zt-.004),(2*w,y1-9.095,.008),bev=.003,m=al); Q.cyl((-w,9.098,zt-.001),(w,9.098,zt-.001),.0085,14,m=mi('galv')); [Q.cyl((q-.028,9.098,zt-.001),(q+.028,9.098,zt-.001),.0105,14,m=mi('galv')) for q in np.linspace(-w+.08,w-.08,5)]
    X,Y=np.meshgrid(np.arange(-w+.022,w-.012,.030),np.arange(9.135,y1-.018,.030)); X,Y=X.ravel(),Y.ravel(); k=(np.round((X+w)/.030)+np.round(Y/.030)).astype(int)%2; a=np.where(k==0,np.pi/4,-np.pi/4); L_,B_=.0135,.0042; c_,s_=np.cos(a),np.sin(a)          # raised drops of the chequer plate
    V=np.stack([np.stack([X+u*L_*c_-v*B_*s_,Y+u*L_*s_+v*B_*c_,np.full(len(X),zt+h)],1) for u,v,h in((-1,0,-.0004),(0,-1,-.0004),(1,0,-.0004),(0,1,-.0004),(-.52,0,.0015),(.52,0,.0015))],1).reshape(-1,3); i=np.arange(len(X))[:,None]*6; Q.add(V,np.concatenate([i+np.array([[0,1,5,4]]),i+np.array([[2,3,4,5]])]),al); Q.add(V,np.concatenate([i+np.array([[1,2,5]]),i+np.array([[3,0,4]])]),al)
    r=.075; t=np.linspace(0,np.pi/2,7); P=np.array([(x,FL-.05),(x,1.6),(x,2.2)]+[(x-r+r*np.cos(q),zd-r+r*np.sin(q)) for q in t]); P=np.concatenate([P,(P*[-1,1])[::-1]]); N=np.gradient(P,axis=0); N/=np.linalg.norm(N,axis=1,keepdims=True); N=np.stack([N[:,1],-N[:,0]],1); yy=np.linspace(9.100,y1,19); am=np.where(np.arange(19)%2,.0045,-.0045); am[[0,-1]]=0
    V=np.array([[(p[0]+n[0]*q,y,p[1]+n[1]*q) for p,n in zip(P,N)] for y,q in zip(yy,am)]); Q.grid(V,m=mi('bellows')); Q.tube([(p[0],y1-.004,p[1]) for p in P],.0055,8,mi('rubber')); [Q.sweep([(0,-.010),(.0045,-.010),(.0055,0),(.0045,.010),(0,.010)],[((p[0]-n[0]*.0055,9.112,p[1]-n[1]*.0055),(-n[0],0,-n[1]),(0,1.,0)) for p,n in zip(P,N)],m=al)]
    return Q
for s,kind in((1,0),(-1,1)): K.xform(vestibule(kind),R2(s),(0,0,0)); K.xform(passage(s),R2(s),(0,0,0))
# ---- saloon
K.box((0,0,FL-.02),(2.60,13.52,.04),m=mi('floor')); K.box((0,0,3.470),(1.42,16.4,.026),bev=.01,m=mi("ceiling"))
for x in(-.62,.62): K.box((x,0,3.452),(.07,13.2,.018),m=mi('led')); K.box((x,0,3.456),(.12,13.3,.014),bev=.004,m=mi('alu'))
for x in(-.25,.25): K.box((x,0,3.455),(.30,13.2,.012),bev=.004,m=mi('ceiling'))
for yy in np.arange(-6.05,6.7,1.60): K.lathe((0,yy,3.458),(0,0,-1),[(0,.05),(.004,.05),(.006,.035),(.004,.03),(.004,0)],18,mi('alu'))
NR=10
for i in range(8):
    y0=-(WB[i]+.80)
    for sx in(-1,1):
        for f in(1,-1):
            for x in(.52,1.005): NR+=1; ST.seat(K,mi,sx*x,y0-f*.545,f,NR)
            for x in(.275,.765): ST.arm(K,mi,sx*x,y0-f*.545,f)
            ST.legs(K,mi,sx,y0-f*.545,f)
        ST.table(K,mi,sx*.80,y0)
for sx in(-1,1): K.box((sx*1.262,0,FL+.755),(.10,13.3,.035),bev=.012,m=mi('wall')); K.box((sx*1.245,0,FL+.12),(.10,13.3,.20),bev=.01,m=mi('alu'));
def partition():
    """wall between saloon and vestibule at y 6.78, front end. Its right half is hollow: the glass door slides into it"""
    Q=Kit(); PW=np.array([(.45,FL),(1.27,FL),(1.27,2.93),(.80,3.40),(.45,3.42)])
    for sx in(-1,1):
        for o_ in(-.025,.025): v,f=poly2d(PW); f=np.asarray(f); Q.add(np.stack([sx*v[:,0],np.full(len(v),6.78+o_),v[:,1]],1),f if sx*o_<0 else f[:,::-1],mi('wall'))
        n_=len(PW); i_=np.arange(n_)[(1 if sx>0 else 0):]; i_=np.arange(n_-1) if sx>0 else np.arange(n_); Q.add(np.concatenate([np.c_[sx*PW[:,0],np.full(n_,6.755),PW[:,1]],np.c_[sx*PW[:,0],np.full(n_,6.805),PW[:,1]]]),np.stack([i_,(i_+1)%n_,n_+(i_+1)%n_,n_+i_],1),mi('wall'))
        [Q.box((sx*.43,6.78+e_,FL+1.05),(.05,.0235,2.10),bev=.006,m=mi('alu')) for e_ in(-.02325,.02325)]; Q.box((sx*(.4295 if sx<0 else .4295),6.78,FL+1.05),(.044,.024,2.10),m=mi('rubber')) if sx<0 else [Q.box((.4055,6.78+e_,FL+1.05),(.004,.0035,2.08),bev=.001,m=mi('rubber')) for e_ in(-.0098,.0098)]; Q.box((sx*.86,6.74,FL+1.55),(.56,.012,.40),bev=.004,m=mi('table'))
    Q.box((0,6.78,FL+2.24),(.92,.07,.29),bev=.01,m=mi('wall')); [Q.box((0,6.78+e_,FL+2.083),(.81,.0235,.028),bev=.004,m=mi('alu')) for e_ in(-.02325,.02325)]; Q.box((0,6.78,FL+2.093),(.81,.026,.006),m=mi('black'))
    Q.box((0,6.735,FL+2.22),(.55,.02,.12),bev=.003,m=mi('black')); label(Q,'Next stop:  Station',(0,6.7225,FL+2.222),(1,0,0),.040,'led',font=REG,off=.0004)
    return Q
for s in(1,-1): K.xform(partition(),R2(s),(0,0,0))
a_=K.arrays(); v_=a_['v']; q_=a_['q']; e_=np.abs(v_[:,1])>6.9; t_=np.clip((np.abs(v_[:,1])-YT)/.80,0,1); t_=t_*t_*(3-2*t_)*.35+t_*.65; z0_=v_[:,2]+np.clip(v_[:,2]-2.7,0,1)*.13*t_; xs_=np.interp(z0_,pr[:,1],pr[:,0])*(1-.125*t_)
for n_ in('floor','ceiling','wall','under','led','alu','table','mat','shell','rubber','wood','lettering','chrome'):
    k_=np.zeros(len(v_),bool); k_[q_[a_['m']==mi(n_)].ravel()]=True; b_=k_&e_&(np.abs(v_[:,1])<H)&(v_[:,2]>.99)&(np.abs(v_[:,0])>xs_-.004); b_.any() and print('sticks out',n_,int(b_.sum()),np.round(v_[b_][:4],2).tolist())
def done(name,K,c,sharp=36):
    if K.V: print('TURNED',name,rightway(K),'bodies that stood inside out'); kitmesh(name+'_parts',K.arrays(),MT,c,sharp=sharp)
    dg=bpy.context.evaluated_depsgraph_get(); print('MODEL',name,'triangles',sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in c.objects),flush=True)
done('coach',K,C)
# ---- what moves
def bogie(c):
    """two axles 1.8 m apart; frame of plates, coil springs over the axle boxes, air springs under the body, brake blocks, dampers, pipes"""
    K=Kit(); m,sp,ga=mi('under'),mi('spring'),mi('galv'); r=.375
    for a in(-.9,.9):
        s2=np.sign(a)
        for sd in(-1,1):
            K.box((sd*.90,a,r),(.20,.22,.22),bev=.03,m=m); K.lathe((sd*.99,a,r),(sd,0,0),[(0,.095),(.02,.095),(.05,.07),(.06,0)],36,m); [K.lathe((sd*1.004,a+.079*np.cos(b),r+.079*np.sin(b)),(sd,0,0),[(0,.0095),(.010,.0095),(.010,0)],6,ga) for b in np.arange(6)*np.pi/3+.5]
            for d_ in(-.17,.17):
                K.tube(*coil((sd*.90,a+d_),r+.06,r+.26,.052,.011,4.5,26),12,sp); K.lathe((sd*.90,a+d_,r+.035),(0,0,1),[(0,0),(0,.072),(.016,.072),(.020,.066),(.024,.030),(.024,0)],28,m); K.lathe((sd*.90,a+d_,r+.258),(0,0,1),[(0,0),(0,.066),(.018,.070),(.024,.070),(.024,0)],28,m); K.cyl((sd*.90,a+d_,r+.04),(sd*.90,a+d_,r+.27),.020,14,m=m)
                K.box((sd*.90,a+d_*.92,r+.012),(.16,.16,.042),bev=.010,m=m)
            K.cyl((sd*1.012,a-s2*.105,r-.045),(sd*1.012,a-s2*.105,r+.150),.019,16,m=m); K.cyl((sd*1.012,a-s2*.105,r+.110),(sd*1.012,a-s2*.105,r+.330),.0145,16,m=ga); [K.lathe((sd*.985,a-s2*.105,z),(sd,0,0),[(0,.026),(.048,.026),(.052,.020),(.052,0)],18,m) for z in(r-.045,r+.330)]          # damper
            K.box((sd*.53,a+s2*.415,r+.045),(.082,.040,.230),bev=.010,m=m); K.box((sd*.53,a+s2*.442,r+.045),(.060,.030,.150),bev=.008,m=m); K.cyl((sd*.47,a+s2*.445,r+.045),(sd*.72,a+s2*.445,r+.045),.017,14,m=ga); K.box((sd*.655,a+s2*.448,r+.175),(.030,.032,.300),bev=.006,m=m); K.cyl((sd*.60,a+s2*.448,r+.315),(sd*.70,a+s2*.448,r+.315),.018,14,m=ga)          # brake block on its hanger
            K.tube(spl([(sd*1.040,a+.03,r+.04),(sd*1.075,a+s2*-.05,r+.13),(sd*1.045,a-s2*.20,r+.24),(sd*.955,a-s2*.32,r+.30)],20),.0085,10,mi('cable')); K.lathe((sd*1.035,a+.03,r+.04),(sd,0,0),[(0,.017),(.012,.017),(.015,.012),(.015,0)],16,ga)          # earth cable
        K.cyl((-.66,a+s2*.448,r-.045),(.66,a+s2*.448,r-.045),.021,16,m=m)
    for sd in(-1,1):
        o=np.array([(-1.28,.60),(-1.2,.50),(-.62,.50),(-.42,.34),(.42,.34),(.62,.50),(1.2,.50),(1.28,.60),(1.28,.68),(1.0,.72),(-1.0,.72),(-1.28,.68)]); ho=[np.stack([x0+.062*np.cos(q),.585+.052*np.sin(q)],1) for x0 in(-.31,.31) for q in[np.linspace(0,2*np.pi,28,endpoint=False)]]
        B=Skin(lambda U,sd=sd:np.stack([np.full(len(U),sd*.90),sd*U[:,0],U[:,1]],1)); B.surface('bframe',o,[MT[m]],c,holes=ho,h=.2,off=.03); B.surface('bframe',o,[MT[m]],c,holes=ho,h=.2,off=-.03); B.rim(K,o[::-1],.03,-.03,m); [B.rim(K,q,.03,-.03,m) for q in ho]; B.gasket(K,o,[(-.018,.0295),(-.006,.036),(.006,.036),(.006,-.036),(-.006,-.036),(-.018,-.0295)],m,h=.2)          # edge of the flange
        [B.box(K,u,v,(.026,.012,.026),.034,.004,ga) for u in(-1.17,-1.06,1.06,1.17) for v in(.565,.655)]; [K.box((sd*.905,u,.44),(.070,.018,.130),bev=.004,m=m) for u in(-.50,.50)]
        K.lathe((sd*.92,0,.42),(0,0,1),[(0,.12),(.03,.17),(.08,.14),(.12,.17),(.17,.14),(.21,.17),(.27,.17),(.40,.15)],48,mi('bellows')); K.lathe((sd*.92,0,.395),(0,0,1),[(0,0),(0,.150),(.020,.156),(.028,.150),(.028,0)],40,m); K.lathe((sd*.92,0,.805),(0,0,1),[(0,0),(0,.150),(.018,.150),(.018,0)],40,m)          # air spring
        K.cyl((sd*1.05,.30,.36),(sd*1.05,.30,.62),.0285,20,m=m); K.cyl((sd*1.05,.30,.58),(sd*1.05,.30,.86),.0200,20,m=ga); K.lathe((sd*1.05,.30,.60),(0,0,1),[(0,.0285),(.004,.034),(.022,.034),(.026,.0205)],24,m); [K.lathe((sd*1.015,.30,z),(sd,0,0),[(0,.034),(.070,.034),(.074,.028),(.074,0)],22,m) for z in(.355,.855)]; K.box((sd*1.05,.02,.42),(.07,.5,.06),bev=.01,m=m)
        K.tube(spl([(sd*.80,-.32,.72),(sd*.98,-.36,.70),(sd*1.03,-.33,.62),(sd*1.02,-.20,.52),(sd*.94,-.10,.45)],26),.0115,12,mi('cable')); K.tube(bend([(sd*.955,-1.10,.695),(sd*.955,-.55,.735),(sd*.955,.55,.735),(sd*.955,1.10,.695)],.12,8),.0075,10,ga); [K.box((sd*.950,u,.728),(.018,.022,.028),bev=.003,m=m) for u in(-.42,0,.42)]
        plate(K,(sd*.9312,-.78*sd,.640),(0,sd,0),.120,.060,.0020,'alu',.004)
    K.box((0,0,.52),(1.7,.4,.18),bev=.03,m=m); K.cyl((-.86,-.33,.60),(.86,-.33,.60),.048,24,m=m); K.cyl((-.86,.33,.60),(.86,.33,.60),.048,24,m=m); [K.lathe((x,s2*.36,.56),(0,s2,0),[(0,.092),(.13,.092),(.142,.080),(.142,.030),(.20,.026),(.20,0)],28,m) for x,s2 in((-.36,1),(.36,-1))]          # cross tubes, brake cylinders
    [K.tube(spl([(x*.36,s2*.44,.65),(x*.40,s2*.40,.74),(x*.30,s2*.15,.76),(0,0,.74)],20),.0095,10,mi('cable')) for x,s2 in((-1,1),(1,-1))]
    done('coach_bogie',K,c,34)
def wheels(c):
    """one axle: wheels in one piece, polished where they run, paint marks that show whether the tyre has moved"""
    K=Kit(); m=mi('under'); K.cyl((-.84,0,0),(.84,0,0),.065,32,m=m)
    for sd in(-1,1):
        P=[(0,0),(0,.11),(.03,.13),(.035,.28),(0,.32),(0,.400),(.016,.405),(.028,.392),(.034,.378),(.10,.372),(.128,.366),(.132,.360),(.132,.325),(.10,.31),(.085,.28),(.08,.13),(.12,.11),(.12,0)]; K.lathe((sd*.47,0,0),(sd,0,0),P[:5],72,m); K.lathe((sd*.47,0,0),(sd,0,0),P[4:14],96,mi('tyre')); K.lathe((sd*.47,0,0),(sd,0,0),P[13:],72,m)
        K.lathe((sd*.25,0,0),(sd,0,0),[(0,.10),(0,.235),(.018,.238),(.020,.225),(.034,.225),(.036,.238),(.054,.235),(.054,.10)],64,mi('tyre')); K.lathe((sd*.235,0,0),(sd,0,0),[(0,.066),(0,.105),(.085,.105),(.085,.066)],40,m); [K.lathe((sd*.553,.105*np.cos(b),.105*np.sin(b)),(sd,0,0),[(0,.0085),(.008,.0085),(.008,0)],6,mi('galv')) for b in np.arange(8)*np.pi/4]          # brake disc, bolts
        for b in(.35,.35+np.pi/2,.35+np.pi,.35+1.5*np.pi):
            y,z=np.cos(b),np.sin(b); t=np.array([0,-z,y])*.011; q=[np.array([sd*(.47+x),y*q_,z*q_]) for x,q_ in((.1326,.3600),(.1326,.3255),(.1012,.3105),(.0862,.2805),(.0846,.2500))]; [K.add([a-t,a+t,b_+t,b_-t],[[0,1,2,3] if sd>0 else [3,2,1,0]],mi('lettering')) for a,b_ in zip(q[:-1],q[1:])]
    done('coach_wheels',K,c,34)
bogie(coll('coach_bogie')); wheels(coll('coach_wheels'))
def side_door(c):
    """the leaf of the entrance door with the same skin as the body, so paint and dirt go on without a step"""
    K=Kit(); S=skin(1,o=(0.,DC,0.)); ru,al=mi('rubber'),mi('alu'); S.surface('leaf',dl,[MT[0],MT[1]],c,holes=[dw],regions=[rrect(DC-1,-.1,DC+1,vb)],h=.06); S.rim(K,dl[::-1],0,-.012,al,h=.06); S.gasket(K,dl,[(-.008,-.0100),(.0030,-.0115),(.0046,-.0200),(.0046,-.0330),(.0020,-.0440),(-.008,-.0460)],ru,h=.05); S.surface('leaf_in',dl,[MT[mi('wall')]],c,holes=[dw],h=.08,off=-.0455)
    S.surface('pane',dw,[MT[mi('pane')]],c,h=.08,off=-.003); S.surface('pane',dw,[MT[mi('pane')]],c,h=.08,off=-.040); S.rim(K,dw,-.001,-.046,ru,h=.05); S.gasket(K,dw,[(-.020,.0022),(-.006,.0034),(.012,.0030),(.016,.0002),(.016,-.006),(-.020,-.006)],ru,h=.04); S.gasket(K,dw,[(-.020,-.0400),(.016,-.0400),(.016,-.0460),(.012,-.0490),(-.006,-.0495),(-.020,-.0475)],ru,h=.04)
    S.box(K,DC+.28,vz(1.95),(.05,.02,.22),.012,.006,mi('chrome')); S.box(K,DC+.28,vz(2.25),(.055,.012,.055),.005,.005,mi('yellow')); p,R=S.frame(DC+.28,vz(2.25)); K.lathe(p+R[:,1]*.010,R[:,1],[(0,.0205),(.004,.0205),(.0055,.0180),(.0058,0)],30,mi('green'))
    p0,R=S.frame(DC+.28,vz(1.90)); p1,_=S.frame(DC+.28,vz(2.38)); n=-R[:,1]; grab(K,p0+n*.0455,p1+n*.0455,n,.0125,'chrome',.052); ex=-R[:,0]
    p,q=S.frame(DC,vz(1.031))[0],S.frame(DC,vz(1.199))[0]; e=(q-p)/np.linalg.norm(q-p); m_=n-e*(n@e); m_/=np.linalg.norm(m_); p=(p+q)/2; plate(K,p+m_*.0455,ex,.740,.168,.0022,'alu',.004,ez=e); [screw(K,p+m_*.0477+ex*a+e*b,m_) for a in(-.35,0,.35) for b in(-.070,.070)]   # kick plate, leaning with the wall
    p,_=S.frame(DC-.095,vz(1.790)); plate(K,p+n*.0452,ex,.250,.046,.0014,'lettering',.006,ez=R[:,2]); label(K,'DO NOT LEAN ON THE DOOR',p+n*.0466,ex,.0105,'black',ez=R[:,2])
    for z in(1.30,2.55): p,_=S.frame(DC-.392,vz(z)); K.box(p+n*.030,(.024,.014,.110),R,bev=.003,m=al)
    done('coach_side_door',K,c)
def end_door(c):
    """one half: x -.235 .. .235, it meets the other half at +x. Aluminium frame, glass, rubber edge"""
    K=Kit(); al,ru=mi('alu'),mi('rubber'); h0,h1,t=.010,1.984,.030
    for x in(-.2125,.2095): K.box((x,0,(h0+h1)/2),(.045 if x<0 else .042,t,h1-h0),bev=.0035,m=al)
    K.box((-.0015,0,h1-.035),(.381,t-.0006,.070),bev=.003,m=al); K.box((-.0015,0,h0+.065),(.381,t-.0006,.130),bev=.003,m=al); K.box((-.0015,0,(h0+h1)/2+.030),(.386,.0080,h1-h0-.194),m=mi('glasspane'))
    for sy in(-1,1):
        L=rrect(-.1900,h0+.130,.1885,h1-.070); F=Skin(lambda U,sy=sy:np.stack([-sy*U[:,0],np.full(len(U),sy*.0040),U[:,1]],1)); L=L*[-sy,1]; L=L if sy<0 else L[::-1]; F.gasket(K,L,[(-.0070,.0002),(-.0055,.0050),(.0,.0092),(.0012,.0092),(.0012,.0)],ru,h=.4)          # rubber round the glass
        for z in(.93,1.46): dots(K,-.180,.180,sy*.0046,z,-sy)
        o=np.array([.2095,sy*t/2,1.02]); ex=np.array([-sy*1.,0,0]); plate(K,o,ex,.026,.150,.0012,'chrome',.012); plate(K,o+[0,sy*.0012,0],ex,.017,.130,.0002,'black',.008); [screw(K,(x,sy*t/2,z),(0,sy,0),.0036) for x in(-.2125,.2095) for z in(.075,1.950)]
    K.sweep([(-.0015,-.0125),(.0040,-.0110),(.0062,-.0045),(.0062,.0045),(.0040,.0110),(-.0015,.0125)],[((.2290,0,z),(1.,0,0),(0,1.,0)) for z in(h0,h1)],m=ru)
    K.box((-.02,0,h1+.006),(.34,.012,.016),bev=.002,m=mi('galv')); K.box((-.02,0,h0-.003),(.30,.0085,.010),bev=.002,m=ru)
    done('coach_end_door',K,c)
def inner_door(c):
    """one sheet of glass, x -.415 .. .415, runs to +x into the hollow wall"""
    K=Kit(); K.box((0,0,1.040),(.830,.010,2.056),bev=.0012,m=mi('glasspane')); [K.box((x,0,2.070),(.090,.017,.030),bev=.003,m=mi('alu')) for x in(-.30,.30)]; K.box((0,0,.0075),(.830,.0135,.012),bev=.002,m=mi('rubber')); K.box((-.4155,0,1.040),(.0045,.0125,2.052),bev=.001,m=mi('rubber'))
    for sy in(-1,1):
        n=np.array([0,sy*1.,0]); K.lathe((-.345,sy*.005,.985),n,[(0,.0330),(.0034,.0330),(.0042,.0315),(.0042,.0262),(.0010,.0250)],48,mi('chrome')); ex=np.array([-sy*1.,0,0])
        for z in(.93,1.46): dots(K,-.400,.400,sy*.0054,z,-sy)
        label(K,'1',(.0,sy*.0052,1.205),ex,.105,'lettering',off=.0003)
    done('coach_inner_door',K,c)
side_door(coll('coach_side_door')); end_door(coll('coach_end_door')); inner_door(coll('coach_inner_door'))
for l in list(bpy.data.libraries): bpy.data.libraries.remove(l)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'lib/coach'+os.environ.get('NAME','')+'.blend'); print('SAVED coach'+os.environ.get('NAME',''),flush=True)
