"""what stands beside the rails: the light signal and the line telephone. Front to +y, x to the right when one looks at the back, zero point: rail level under the mast (signal), the middle of the box (telephone)"""
from st_things_shape import *
HEAD=3.20                                                                                # the middle of the lights above the rails
LAMPS=dict(green=.30,red=.0,yellow=-.30); FY=.128                                         # how high above the middle, and how far in front of the mast the glass lies
MX=.40                                                                                   # the head does not hang over its mast but beside it, nearer to the track
def stadium(w,h,r,n=10): return fil([(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)],r,n)[0]
def signal(K,foot):
    """a light signal: foot 'console' on the side of a bridge or 'ground'"""
    X=np.array([1.,0,0]); Z=np.array([0,0,1.]); Y=np.array([0,1.,0]); c=np.array([0,FY,HEAD]); z0=-1.05 if foot=='console' else -.70; mx=-MX
    # mast: a rolled steel beam, its feet welded on a plate, hot galvanised and painted grey long ago
    hb=fil([(-.06,-.06),(.06,-.06),(.06,-.052),(.004,-.052),(.004,.052),(.06,.052),(.06,.06),(-.06,.06),(-.06,.052),(-.004,.052),(-.004,-.052),(-.06,-.052)],.0022,2); K.bar(hb,(mx,0,z0),(mx,0,4.32),(0,1,0),m=I.grey); K.box((mx,0,z0+.010),(.30,.30,.020),m=I.galv,r=.002)
    for sx in(-1,1): K.plate([(0,0),(.085,0),(0,.13)],.008,(mx+sx*.004-.004+(0 if sx>0 else 0),0+.060,z0+.020),(0,1,0),(0,0,1),m=I.grey); K.plate([(0,0),(.085,0),(0,.13)],.008,(mx+.004,-.060,z0+.020),(0,-1,0),(0,0,1),m=I.grey)
    bolts(K,[(mx+a*.115,b*.115,z0+.020) for a in(-1,1) for b in(-1,1)],(0,0,1),.018,.014); [K.cyl((mx+a*.115,b*.115,z0-.01),(mx+a*.115,b*.115,z0+.060),.0095,10,m=I.galv) for a in(-1,1) for b in(-1,1)]
    K.box((mx,0,4.325),(.135,.135,.006),m=I.galv,r=.001)
    if foot=='console':                                                                  # two brackets bolted to the masonry under the coping, 0.22 m of air between stone and mast
        u=fil([(-.03,-.05),(.03,-.05),(.03,-.043),(-.023,-.043),(-.023,.043),(.03,.043),(.03,.05),(-.03,.05)],.002,2)
        for s in(-1,1): y=s*.135; K.bar(u,(WALL,y,z0-.052),(mx-.17,y,z0-.052),(0,0,1),m=I.grey); K.bar(u,(WALL,y,z0-.80),(mx-.13,y,z0-.105),(0,1,0),m=I.grey); K.box((WALL-.012,y,z0-.42),(.016,.13,1.02),m=I.galv,r=.002); bolts(K,[(WALL-.020,y+q*.045,z0-.42+p) for q in(-1,1) for p in(-.46,-.18,.10,.44)],(-1,0,0),.015,.012)
        K.box((WALL+.012,0,z0-.42),(.036,.46,1.10),m=I.concrete,r=.008,ins=.02)             # the bed of mortar behind the plates
        K.box((mx-.02,0,z0-.106),(.05,.34,.008),m=I.grey,r=.001)
    else:
        K.box((mx,0,-.95),(.62,.62,.50),m=I.concrete,r=.018,ins=.03)
    # the head: black shield with a white line round its edge, a box behind it, lamps under hoods
    W,H,R_=.56,1.14,.20; O=c+[0,-.030,0]; K.plate(stadium(W,H,R_)*[1,1],.0045,O,-X,Z,m=I.black,r=.0012); Q=stadium(W-.012,H-.012,R_-.006); q=stadium(W-.052,H-.052,R_-.026)
    n=len(Q); F=O+Y*.0052; V=np.concatenate([Q,q]); i=np.arange(n); K.add(F-V[:,:1]*X+V[:,1:]*Z,np.stack([i,(i+1)%n,n+(i+1)%n,n+i],1),Y,V,I.enamel,.5,.55)
    K.box(O+[0,-.078,0],(.40,.150,.98),m=I.black,r=.012,seg=2); K.box(O+[0,-.158,.02],(.36,.012,.90),m=I.black,r=.004); bolts(K,[O+[a*.155,-.164,.02+b] for a in(-1,1) for b in(-.40,.40)],(0,-1,0),.009,.007); [K.cyl(O+[.186,-.155,b],O+[.186,-.155,b+.09],.008,12,m=I.galv) for b in(-.36,.30)]
    for z in(.40,-.36): K.box(O+[-MX/2-.02,-.090,z],(MX-.08,.05,.05),m=I.grey,r=.003); K.box(O+[mx,-.090+.0,z],(.155,.012,.10),m=I.galv,r=.002) if 0 else None; bolts(K,[O+[mx+a*.045+0,-.03,z] for a in(-1,1)],(0,1,0),.010,.008) if 0 else None
    for z in(.40,-.36):                                                                  # clamps round the mast
        for s in(-1,1): K.box((mx,s*.066,HEAD+z),(.17,.010,.055),m=I.galv,r=.002); bolts(K,[(mx+a*.072,s*.071,HEAD+z) for a in(-1,1)],(0,s,0),.010,.008)
    for nme,z in LAMPS.items():
        p=c+[0,0,z]; K.lathe(p-Y*.030,Y,[(0,.108),(.010,.108),(.010,.100),(.024,.100),(.030,.094),(.030,.086),(.022,.084)],48,I.black,.0015); lens(K,p,I.lens)
        # the hood: a piece of tube, longer above
        t=np.radians(np.linspace(-42,222,45)); L=.055+.205*np.clip((np.sin(t)+.55)/1.55,0,1)**.75; r=.1015; ring_=lambda rr,l:np.stack([p[0]+rr*np.cos(t),p[1]-.012+l,p[2]+rr*np.sin(t)],-1); K.grid(np.stack([ring_(r,0*t),ring_(r,L*.5),ring_(r,L)]),None,I.black,flip=True,c=np.array([[.4]*45,[.5]*45,[.85]*45])); K.grid(np.stack([ring_(r-.0016,0*t),ring_(r-.0016,L*.5),ring_(r-.0016,L)]),None,I.black,flip=False); K.tube(ring_(r-.0008,L),.0011,6,I.black,c=.85)
    # name of the signal on a white plate, telephone mark under it
    pl=(mx,.066,2.02); K.plate([(-.075,-.06),(.075,-.06),(.075,.06),(-.075,.06)],.0018,pl,-X,Z,cr=.006,m=I.enamel); print_(K,'plate_sig',(mx,.0688,2.02),(.142,.1136),-X,Z); bolts(K,[(mx+a*.066,.0680,2.02+b*.051) for a in(-1,1) for b in(-1,1)],(0,1,0),.0045,.003,m=I.galv,washer=False,thread=0)
    # cables in a tube along the mast, terminal box at its foot
    K.tube(bend([O+[-.10,-.150,-.44],O+[-.10,-.155,-.66],(mx+.035,-.085,HEAD-.95),(mx+.035,-.085,.62)],.10,8),.0125,14,I.rubber); K.box((mx+.0,-.135,.42),(.22,.13,.34),m=I.grey,r=.008,seg=2); K.box((mx+.0,-.203,.42),(.20,.010,.32),m=I.grey,r=.004); K.lathe((mx+.075,-.208,.42),(0,-1,0),[(0,.013),(.006,.013),(.008,.011),(.008,0)],20,I.brass,.001); K.box((mx+.075,-.2165,.42),(.004,.003,.013),m=I.black,r=.0005)
    [K.tube(bend([(mx+x,-.135,.26),(mx+x,-.135,z0+.16),(mx+x*.7,-.10,z0+.03),(mx+x*.7,-.085,z0-(.02 if foot!='console' else -.03))],.05,6),.0105,12,I.rubber) for x in(-.06,0,.06)]; [K.cyl((mx+x,-.135,.262),(mx+x,-.135,.225),.017,6,m=I.brass) for x in(-.06,0,.06)]
    # ladder on the back, with a hoop to hold on
    ys=-.36; [K.cyl((mx+s*.17,ys,z0+.35),(mx+s*.17,ys,4.05),.0125,14,m=I.galv) for s in(-1,1)]; [K.cyl((mx-.17,ys,z),(mx+.17,ys,z),.0095,10,m=I.galv,e=.0003) for z in np.arange(z0+.50,4.0,.28)]; [K.box((mx+s*.111,-.212,z),(.030,.330,.006),R=rot((0,0,1),s*22.),m=I.galv,r=.001) for s in(-1,1) for z in(.10,1.55,2.62,3.90)]
    a=np.radians(np.linspace(0,180,25)); [K.tube(np.stack([mx+.17*np.cos(a),ys-.42*np.sin(a),0*a+z],1),.0075,8,I.galv) for z in(2.55,3.20,3.85)]; [K.cyl((mx+.17*math.cos(q),ys-.42*math.sin(q),2.55),(mx+.17*math.cos(q),ys-.42*math.sin(q),3.85),.006,8,m=I.galv) for q in np.radians((40,90,140))]
    K.box((mx,ys-.0,1.95),(.40,.10,.0),m=I.galv) if 0 else None
WALL=-.07                                                                                # x of the stone of the bridge, seen from the head: the head hangs over the coping
def print_(K,name,O,size,X,Y,off=.0009,back=False):
    """a printed picture on a flat place"""
    s,q,sz=pic.R[name]; w,h=size; X,Y=unit(X),unit(Y); Z=np.cross(X,Y); O=np.asarray(O,float)+Z*off; K.add([O-X*w/2-Y*h/2,O+X*w/2-Y*h/2,O+X*w/2+Y*h/2,O-X*w/2+Y*h/2],[[0,1,2,3]],Z,[(q[0],q[1]),(q[2],q[1]),(q[2],q[3]),(q[0],q[3])],SHEET[s],.5,.5)
def lens(K,p,m,lift=0.):
    """the glass of a lamp: rings of a step lens"""
    P=[(-.004+lift,.0)]; r=0.; prof=[(.012+lift,0),(.011+lift,.016)]
    for k in range(6): a=.018+k*.0112; prof+=[(.0065+lift-.0004*k,a),(.0105+lift-.0010*k,a+.0085)]
    prof+=[(.002+lift,.0865)]; K.lathe(np.asarray(p,float),(0,1,0),prof[::-1],48,m,0. if 0 else .0008,seg=2,c=[.5])
def glow(K,name): lens(K,(0,FY,HEAD+LAMPS[name]),getattr(I,'glow_'+name),.0012)
# ---- the telephone
def phone_box(K):
    """hangs on its own post on the outside of the railing: a cast box, hammered paint, open to the track (+y). Zero point: the middle of the box. The coping lies at -1.384, the railing ends at -.30"""
    W,H,D=.30,.44,.19; w,h=W/2,H/2; t=.007; y0,y1=-D/2,D/2
    # post: a steel tube bolted under the coping
    K.cyl((0,-.205,-2.24),(0,-.205,.40),.030,28,m=I.grey); K.lathe((0,-.205,.40),(0,0,1),[(0,.030),(.0,.033),(.006,.033),(.012,.024),(.014,0)],28,I.galv,.002)
    for z in(-1.80,-2.12): K.box((0,-.100,z),(.15,.215,.012),m=I.galv,r=.002); K.lathe((0,-.205,z-.016),(0,0,1),[(0,.031),(0,.043),(.032,.043),(.032,.031)],28,I.galv,.002); K.plate([(0,0),(.17,0),(0,.09)],.008,(.004,.008,z-.006),(0,-1,0),(0,0,-1),m=I.galv)
    K.box((0,.012,-1.96),(.20,.014,.46),m=I.galv,r=.002); K.box((0,.048,-1.96),(.25,.060,.52),m=I.concrete,r=.008,ins=.02); bolts(K,[(a*.075,.004,-1.96+b) for a in(-1,1) for b in(-.20,0,.20)],(0,-1,0),.013,.010)
    for z in(.13,-.13): K.lathe((0,-.205,z-.014),(0,0,1),[(0,.031),(0,.038),(.028,.038),(.028,.031)],28,I.galv,.002); K.box((0,-.130,z),(.09,.075,.028),m=I.galv,r=.003); bolts(K,[(a*.052,-.205,z) for a in(-1,1)],(0,1,0),.007,.005) if 0 else None
    # the box: back and four walls, thick, round; its edge carries a rubber lip
    K.box((0,y0+t/2,0),(W,t,H),m=I.hammer,r=.003); ring2=lambda e,r:fil([(-w+e,-h+e),(w-e,-h+e),(w-e,h-e),(-w+e,h-e)],r,5); A,N1,C1=ring2(0,.022); B_,N2,_=ring2(t,.015); n=len(A); X3=lambda Q,y:np.stack([Q[:,0],np.full(len(Q),y),Q[:,1]],1); N3=lambda N:np.stack([N[:,0],0*N[:,0],N[:,1]],1); i=np.arange(n); j=(i+1)%n
    yf=y1-.022; per=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.concatenate([A,A[:1]]),axis=0),axis=1))][:n]
    for Q,N,y_a,y_b,out in((A,N1,y0+.004,yf-.002,1),(B_,N2,y0+t,yf,-1)): V=np.concatenate([X3(Q,y_a),X3(Q,y_b)]); M=np.concatenate([N3(N)*out]*2); f=np.stack([i,j,n+j,n+i],1); K.add(V,f[:,::-1] if out>0 else f,M,np.c_[np.r_[per,per],V[:,1]],I.hammer,.4,np.r_[np.full(n,.5),np.full(n,.75 if out>0 else .5)] if out>0 else np.full(2*n,.42))
    V=np.concatenate([X3(A,yf-.002),X3(A-N1*.002,yf),X3(B_,yf)]); M=np.concatenate([N3(N1),np.tile((0,1.,0),(n,1)),np.tile((0,1.,0),(n,1))]); F=np.concatenate([np.stack([k*n+i,k*n+j,(k+1)*n+j,(k+1)*n+i],1)[:,::-1] for k in(0,1)]); K.add(V,F,M,V[:,[0,2]],I.hammer,.4,.8)
    K.sweep(rect(.005,.007,.002),X3((A*2+B_*1)/3,yf+.002),np.tile((0,1.,0),(n,1)),m=I.rubber,close=True,cap=None)
    # little roof, drip edge, hinges on the left (seen from the track: right), eye for the lock
    K.sweep(fil([(-.120,.0),(.128,.0),(.128,-.010),(.1265,-.010),(.1265,.0018),(-.120,.0018)],.0006,1),[(w+.018,0,h+.012),(-w-.018,0,h+.012)],(0,0,1),m=I.hammer); K.box((0,-.02,h+.006),(W-.03,.12,.012),m=I.hammer,r=.003)
    for z in(-.14,.14): K.cyl((w+.004,yf+.004,z-.022),(w+.004,yf+.004,z+.022),.0062,14,m=I.steel); K.box((w-.008,yf-.004,z),(.022,.008,.040),m=I.hammer,r=.002)
    # inside: black plate with speaking capsule, crank, signal lamp, hook, instruction
    K.box((0,y0+.030,0),(W-.030,.046,H-.030),m=I.black,r=.006,seg=2); yp=y0+.053; print_(K,'plate_tel',(-.028,yp,.128),(.172,.122),(-1,0,0),(0,0,1)); screws(K,[(-.028+a*.092,yp,.128+b*.066) for a in(-1,1) for b in(-1,1)],(0,1,0),.0035)
    K.lathe((-.082,yp,-.150),(0,1,0),[(0,.026),(.010,.026),(.012,.024),(.012,.004),(.030,.0035),(.030,0)],32,I.lacq,.001); K.sweep(rect(.011,.0045,.0018),curve_([(-.082,yp+.026,-.150),(-.070,yp+.030,-.122),(-.052,yp+.031,-.092)]),(0,1,0),m=I.steel); K.lathe((-.052,yp+.030,-.092),(0,1,0),[(0,.005),(.004,.005),(.006,.010),(.022,.0115),(.030,.009),(.032,0)],24,I.lacq,.002)
    K.lathe((-.020,yp,-.030),(0,1,0),[(0,.013),(.004,.013),(.005,.011),(.005,.0)],24,I.chrome,.0006); K.lathe((-.020,yp+.004,-.030),(0,1,0),[(0,.009),(.006,.0085),(.010,.004),(.0105,0)],24,I.lens,.001)
    for z in(.100,-.060): K.box((.090,yp+.004,z),(.046,.008,.018),m=I.steel,r=.002); [K.tube(bend([(.090+s*.019,yp+.004,z),(.090+s*.019,yp+.030,z),(.090+s*.019,yp+.040,z+.014)],.008,5),.0035,10,I.steel) for s in(-1,1)]
    # cable below: the piece that comes out of the box, and the piece that comes up the post; between them a clean cut
    g=(-.075,-.045,-h); K.cyl((g[0],g[1],-h-.030),(g[0],g[1],-h+.004),.0175,6,m=I.brass,e=.002); K.lathe((g[0],g[1],-h-.046),(0,0,1),[(0,.0115),(0,.0145),(.016,.0145),(.016,.012)],24,I.brass,.001)
    up=curve_([(g[0],g[1],-h-.020),(g[0]-.002,g[1]+.001,-h-.085),(g[0]+.010,g[1]-.004,-h-.140),(g[0]+.024,g[1]-.010,-h-.176)],24); cable_end(K,up)
    lo=curve_([(.0,-.172,-2.20),(.0,-.172,-1.70),(.0,-.170,-1.20),(-.004,-.168,-.80),(-.020,-.140,-.60),(-.048,-.075,-.498),(-.054,-.050,-.450)],40); cable_end(K,lo); [K.lathe((0,-.172 if z<-.9 else -.169,z-.006),(0,0,1),[(0,.0105),(0,.0135),(.012,.0135),(.012,.0105)],16,I.galv,.001) for z in(-1.60,-1.18,-.84)]; [K.lathe((0,-.205,z-.005),(0,0,1),[(0,.0302),(0,.0318),(.010,.0318),(.010,.0302)],28,I.galv,.0005) for z in(-1.60,-1.18,-.84)]
def curve_(P,n=24): return line(P,n)
def cable_end(K,P,r=.0105):
    """a cable that somebody went through with one good cut: black skin, a ring of lead, seven cores in colours, bright copper in each"""
    K.tube(P,r,20,I.rubber,ends='flat'); e=P[-1]; t=unit(P[-1]-P[-2]); s=unit(np.cross(t,(0,0,1.) if abs(t[2])<.9 else (1.,0,0))); u=np.cross(t,s); disc=lambda c,rr,m,off:K.lathe(c,t,[(-.0015,rr),(off,rr),(off,0)],20,m,.0001); disc(e,r*.90,I.lens,.0003); disc(e,r*.82,I.steel,.0005); disc(e,r*.70,I.kraft,.0007)
    for i in range(7):
        a=i*2*math.pi/6; c=e+(s*math.cos(a)+u*math.sin(a))*(0 if i==6 else r*.46); disc(c,r*.215,(I.red,I.cream,I.blue,I.enamel,I.greenp,I.red,I.lacq)[i],.0011); disc(c,r*.115,I.copper,.0015)
def phone_door(K):
    """the lid, hinged on its right edge (seen from the track: left). Zero point: the hinge"""
    W,H=.30,.44; w,h=W/2,H/2; cx=-w-.004; prof=fil([(cx-w,-h),(cx+w,-h),(cx+w,h),(cx-w,h)],.022,5)
    Q,N,C=prof; n=len(Q); i=np.arange(n); j=(i+1)%n; lay=[(0.,0),(0.,.014),(.0035,.0185),(.010,.0205),(.020,.021)]; V=[];M=[]
    for e,y in lay: V.append(np.stack([Q[:,0]-N[:,0]*e,np.full(n,y),Q[:,1]-N[:,1]*e],1))
    for (e,y),k in zip(lay,(0,.0,.6,.93,1.)): M.append(unit(np.stack([N[:,0]*(1-k),np.full(n,k),N[:,1]*(1-k)],1)))
    F=np.concatenate([np.stack([k*n+i,k*n+j,(k+1)*n+j,(k+1)*n+i],1)[:,::-1] for k in range(4)]); K.add(np.concatenate(V),F,np.concatenate(M),np.concatenate(V)[:,[0,2]],I.hammer,.45,np.concatenate([[.5]*n,[.7]*n,[.95]*n,[.7]*n,[.5]*n]))
    tri=ears(V[-1][:,[0,2]]); K.add(V[-1],tri[:,::-1],(0,1,0),V[-1][:,[0,2]],I.hammer,.45); inn=np.stack([Q[:,0]-N[:,0]*.004,np.full(n,.002),Q[:,1]-N[:,1]*.004],1); K.add(inn,ears(inn[:,[0,2]]),(0,-1,0),inn[:,[0,2]],I.hammer,.45); K.add(np.concatenate([V[0],inn]),np.stack([i,j,n+j,n+i],1),None,None,I.hammer,.45)
    hs=[(math.cos(a)*.016,math.sin(a)*.016) for a in np.arange(20)*2*np.pi/20]; label(K,'TELEPHONE',.022,(cx,.0210,.115),(-1,0,0),(0,0,1),I.enamel)
    # the white plate with the T of all line telephones, and the turning catch
    K.plate([(-.046,-.054),(.046,-.054),(.046,.054),(-.046,.054)],.0014,(cx,.0206,.022),(-1,0,0),(0,0,1),cr=.008,m=I.enamel,r=.0005); label(K,'T',.092,(cx,.0220,.022),(-1,0,0),(0,0,1),I.black,.0004); screws(K,[(cx+a*.037,.0220,.022+b*.045) for a in(-1,1) for b in(-1,1)],(0,1,0),.0030)
    p=(cx-w+.030,.0205,-.02); K.lathe(p,(0,1,0),[(0,.017),(.005,.017),(.007,.014),(.012,.009),(.012,0)],28,I.chrome,.001); K.box((p[0]+.0,.036,p[2]),(.013,.010,.058),m=I.chrome,r=.004,seg=2); [K.box((.0-.012,.012,z),(.030,.005,.040),m=I.steel,r=.0015) for z in(-.14,.14)]
def handset(K):
    """old black receiver. Zero point: its middle, the ear pieces to +y, the ear up (+z)"""
    A=np.linspace(-1,1,33); P=np.stack([0*A,.012-.020*(1-A**2)**.5*0+.018*A**2-.012,A*.078],1); K.sweep(fil([(-.0115,-.010),(.0115,-.010),(.0115,.010),(-.0115,.010)],.007,4),P,(0,1,0),m=I.lacq,size=1+.18*np.abs(A)**3,cap=.004)
    for s in(1,-1):
        d=unit((0,1,-s*.18)); c=np.array([0,.004,s*.083]); K.lathe(c-d*.010,d,[(0,0),(0,.012),(.006,.019),(.016,.0255),(.030,.0275),(.036,.0275),(.039,.0255),(.037,.018),(.0345,0)],40,I.lacq,.003)
        for q,rr in((1,0.),(6,.008),(10,.0145)): [K.lathe(c+d*(.0262+.0012*(rr/.0145))+rot(d,360*i/q)@(unit(np.cross(d,(1,0,0)))*rr),d,[(0,.0016),(.0005,.0014),(.0005,0)],8,I.rubber) for i in range(q)]
    K.cyl((0,-.002,-.112),(0,.000,-.098),.0055,12,m=I.rubber)
def cord(K):
    """the coiled cord from the receiver on its hooks down into the plate"""
    P=line([(.090,-.018,-.118),(.093,-.012,-.150),(.080,-.012,-.176),(.045,-.012,-.184),(.018,-.014,-.150),(.022,-.022,-.112)],900); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; T=unit(np.gradient(P,axis=0)); u=unit(np.cross(T,(0,1.,0))); v=np.cross(T,u); a=d/.0052*2*np.pi; r=.0052*np.clip(np.minimum(d,d[-1]-d)/.010,.0,1)[:,None]; K.tube(P+u*np.cos(a)[:,None]*r+v*np.sin(a)[:,None]*r,.0019,6,I.rubber)
