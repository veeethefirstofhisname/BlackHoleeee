"""the closed upper end of the railway: wall, gate, buffer stop, lamps, board, telephone, sleepers; and the ends of the railing of the great bridge.
Frame of the wall: zero = middle of the track, top of the rails, front of the wall; +y looks downhill to the train, so that who stands before it has x on his left"""
from st_signs_kit import *; from st_signs_mat import I
R_,ZC=2.63,2.92; GW,GH,GL=1.66,3.92,.035                                              # the wall: radius and height of the vault; half width, top and bottom of the opening for the gate
HIN=(.62,2.02,3.36)                                                                   # heights of the hinges
def fbm1(x,seed,s): return vn(np.c_[np.ravel(x),np.zeros(np.size(x)),np.zeros(np.size(x))+.37],s,seed,3).reshape(np.shape(x))
def wall(K):
    g=np.random.default_rng(5); bz=[-1.55]                                            # concrete poured into a form of boards
    while bz[-1]<R_+ZC+.1: bz.append(bz[-1]+g.uniform(.125,.185))
    zs=np.unique(np.round(np.concatenate([[b-.0025,b+.0025] for b in bz]+[np.linspace(a+.0025,b-.0025,6)[1:-1] for a,b in zip(bz[:-1],bz[1:])]+[[GH,GL,GH-.02,GL+.02]]),4)); zs=zs[np.r_[True,np.diff(zs)>.0016]]; jx={i:np.sort(g.uniform(-2.7,2.7,g.integers(1,4))) for i in range(len(bz))}
    xs=np.unique(np.round(np.r_[np.arange(-2.72,2.73,.034),GW,-GW],4)); X,Z=np.meshgrid(xs,zs); bi=np.clip(np.searchsorted(bz,Z)-1,0,len(bz)-2); of=g.normal(0,.0022,(len(bz),5)); seg=np.array([[np.searchsorted(jx[b],x) for b,x in zip(r,q)] for r,q in zip(bi,X)]); Y=of[bi,seg]; tl=g.normal(0,.0016,(len(bz),5)); bc=np.array(bz)[bi]+.075; Y=Y+tl[bi,seg]*(Z-bc)/.075
    lip=np.min(np.abs(Z[...,None]-np.array(bz)),-1)<.004; Y=Y+np.where(lip,-.0035+.006*np.clip(vn(np.stack([X,Z,X*0],-1),.21,3,2),-.3,1),0)
    P3=np.stack([X,Z,0*X],-1); Y+=vn(P3,.9,2)*.006+vn(P3,.035,4,2)*.0007+vn(np.stack([X*.5,Z*7,X*0],-1),.05,8)*.0005
    for z in(1.92,3.74): n=np.clip(vn(np.stack([X*1.,Z*0+z,X*0],-1),.33,int(z*10),2)+.25,0,1); d=np.exp(-((Z-z+.05*n)/.045)**2)*n; Y-=d*(.010+.012*np.clip(vn(P3,.028,6,2),0,1))          # where one day of pouring ends the stones show
    rim=np.maximum(np.abs(X)-GW,Z-GH); ch=np.clip(vn(P3,.13,12,2)-.22,0,1); Y-=np.where(rim<.075,ch*.05*np.clip(1-rim/.075,0,1),0)                                 # broken edges of the opening
    ties=[(x,z) for x in(-2.18,2.18) for z in(.45,1.5,2.6,3.6)]+[(x,z) for x in(-.85,.85) for z in(4.42,5.0)]
    for x,z in ties: q=np.hypot(X-x,Z-z); Y-=.014*np.clip(1.25-q/.022,0,1)
    keep=np.hypot(np.where(np.abs(X)<R_,0,np.abs(X)-R_),0)<.09; Rr=np.where(Z>ZC,np.hypot(X,Z-ZC),np.abs(X)); r,c=np.meshgrid(np.arange(len(zs)-1),np.arange(len(xs)-1),indexing='ij'); cen=lambda A:(A[:-1,:-1]+A[1:,1:])/2; ok=(cen(Rr)<R_+.055)&~((np.abs(cen(X))<GW)&(cen(Z)<GH)&(cen(Z)>GL)); a=(r*len(xs)+c)[ok]; f=np.stack([a,a+len(xs),a+len(xs)+1,a+1],1)                  # looks to +y
    cv=.5+.4*(np.min(np.abs(Z[...,None]-np.array(bz)),-1)<.005)*-1*.35-.22*np.clip(-(Y+.004)/.012,0,1)
    K.add(np.stack([X,Y,Z],-1).reshape(-1,3),f,None,None,I.concd,.5,cv.ravel())
    K.LAY[len(K.L)-1]=dict(round=False,moss=.12,damp=.02,z0=-.9,foot=-.9,rust=[(s*(GW+.05),0,z,.05,1.4,.95) for s in(-1,1) for z in HIN]+[(x,0,z,.016,.42,.9) for x,z in ties]+[(-2.02,0,3.02,.045,.95,.7),(-.72,0,4.16,.02,.5,.8),(.72,0,4.16,.02,.5,.8),(.0,0,4.86,.06,.65,.75)],
      runs=[(-1.95,-1.,5.0,.12,.55),(-1.15,3.9,5.3,.09,.50),(.42,3.9,5.5,.16,.72),(1.30,3.9,5.2,.07,.45),(2.12,-1.,4.6,.17,.80),(2.45,-1.,3.6,.12,.62),(-2.45,-1.,3.9,.10,.6)])
    # the reveal of the opening, 14 cm deep, and the threshold with grooves for the rails
    for s in(-1,1): K.box((s*(GW+.02),-.085,(GH+GL)/2),(.05,.17,GH-GL+.05),r=.006,m=I.concd,a=.5,seg=1); K.LAY[len(K.L)-1]=dict(moss=.1,damp=.25,rust=[(s*(GW-.005),0,z,.05,1.2,.9) for z in HIN])
    K.box((0,-.085,GH+.02),(2*GW+.09,.17,.05),r=.006,m=I.concd,a=.5); K.LAY[len(K.L)-1]=dict(moss=.0,damp=.4)
    for x0,x1 in((-1.72,-.605),(-.455,.455),(.605,1.72)): stone(K,rr(x1-x0,.56,c=((x0+x1)/2,-.13)),-.62,-.012,I.concd,seed=int(x0*10)+60,wear=.012,edge=.018,r=.02,h=.05,moss=.25,damp=.35)
    # iron where the conductor and the cables go through
    K.plate(rr(.44,.40,.02),.010,(0,.002,5.02),*FR,m=I.iron); [K.many([(x,.012,5.02+z)],[(0,1,0)],bolt(.013,.010),m=I.rust) for x in(-.18,.18) for z in(-.16,.16)]; K.box((0,.012,5.02),(.17,.012,.26),r=.004,m=I.rubber)
    for z,r in((1.46,.021),(1.60,.027),(1.74,.021)): K.lathe((-2.545,-.004,z-.010),(0,1,0),[(0,r+.034),(.006,r+.034),(.016,r+.016),(.030,r+.003),(.030,r-.004)],24,I.concd,.004); K.LAY[len(K.L)-1]=dict(moss=0,damp=.2)
def gate(K):
    """two leaves of riveted sheet on strap hinges, held together by a chain"""
    g=K.g; z0,z1=GL+.012,GH-.015; W=GW-.022; Y=-.075
    for s in(-1,1):
        ang=.8 if s>0 else -.35; R=rot((0,0,1),ang*s); piv=np.array([s*W,Y,0]); K.push(R,piv-R@piv)                              # they have sunk a little: not in one plane any more
        x=lambda u:s*(W-u)                                                            # u from the hinge to the middle
        for i,(za,zb) in enumerate(((z0,1.36),(1.33,2.70),(2.67,z1))):               # three plates that overlap
            xs=np.linspace(0,W-.012,42); zz=np.linspace(za,zb,36); X,Z=np.meshgrid(xs,zz); q=np.stack([X*s,Z,X*0+i],-1); pan=np.abs(np.sin(X/(W)*np.pi*2))*np.abs(np.sin((Z-za)/(zb-za)*np.pi)); D=Y+(.0035 if i==1 else 0)+vn(q,.55,11+i)*.008*pan+vn(q,.17,31+i)*.002*pan
            if i==0: d=np.hypot(X-1.05,Z-.62); D-=.030*np.exp(-(d/.16)**2)            # somebody has hit it
            e=np.minimum.reduce([X,W-.012-X,Z-za,zb-Z]); K.add(np.stack([x(X),D,Z],-1).reshape(-1,3),(lambda a:np.stack([a,a+1,a+43,a+42],1))((np.arange(35)[:,None]*42+np.arange(41)).ravel())[:,::1 if s<0 else -1],None,None,I.green,.3+.2*i,(.5+.35*np.clip(1-e/.012,0,1)).ravel()); K.between((x(0),D.min()-.006,za),(x(W-.012),D.min()-.003,zb),m=I.rust,r=.001)
        fl=lambda p0,p1,w,t=.009,m=I.green,o=.0045:K.bar(fil(rr(w,t),.0015,2),np.asarray(p0)+[0,o,0],np.asarray(p1)+[0,o,0],up=(0,1,0),m=m,cap=.0015)
        F=.013; V=[]                                                                  # frame, bars and the rows of rivets
        for u in(.030,W-.045): fl((x(u),Y+F-.006,z0),(x(u),Y+F-.006,z1),.062); V+=[(x(u),Y+F+.0035,z) for z in np.arange(z0+.05,z1-.02,.098)]
        for z in(z0+.034,1.345,2.685,z1-.034): fl((x(.0),Y+F-.004,z),(x(W-.012),Y+F-.004,z),.066); V+=[(x(u),Y+F+.0055,z+(.016*(-1)**j if 1<z<3 else 0)) for j,u in enumerate(np.arange(.095,W-.08,.074))]
        a,b=np.array([x(.07),Y+F+.004,z0+.09]),np.array([x(W-.09),Y+F+.004,1.29]); fl(a,b,.050,.008); a2,b2=np.array([x(.07),Y+F+.004,1.42]),np.array([x(W-.09),Y+F+.004,2.62]); fl(a2,b2,.050,.008)
        for p,q in((a,b),(a2,b2)): V+=[p+(q-p)*t+[0,.0085,0] for t in(.03,.35,.65,.97)]
        for z in HIN:                                                                 # strap hinges, forged, on pins in the wall
            L=1.02; u=np.linspace(0,L,26); w=np.interp(u,[0,.75*L,L*.93,L],[.074,.050,.058,.010]); P=np.c_[x(u+.02),np.full(26,Y+F+.013),np.full(26,z)]; K.grid(np.stack([np.c_[x(u+.02),np.full(26,Y+F+yy),z+w*v] for v,yy in((-.5,.004),(-.5,.0125),(-.44,.0140),(.44,.0140),(.5,.0125),(.5,.004))],0)[:, ::-1 if s>0 else 1],m=I.iron,c=np.repeat([.6,.95,.7,.7,.95,.6],26))
            V+=[(x(q),Y+F+.0135,z) for q in(.16,.36,.56,.76,.92)]; K.cyl((x(-.004),Y+.034,z-.085),(x(-.004),Y+.034,z+.085),.021,20,m=I.iron,e=.003); K.cyl((x(-.004),Y+.034,z-.115),(x(-.004),Y+.034,z+.118),.011,14,m=I.rust,e=.003)
        K.many(V,[(0,1,0)],rivet(.0125,.0075,12),m=I.green,size=g.uniform(.93,1.05,len(V)))
        for z in(1.86,2.06): K.tube([(x(W-.085)-.05*s*0,Y+F+.004,z-.05),(x(W-.085),Y+F+.045,z-.045),(x(W-.085),Y+F+.045,z+.045),(x(W-.085),Y+F+.004,z+.05)][:4],.0085,12,I.iron)          # the eyes for the chain
        for k in range(6): zz=3.02+.052*k; K.between((x(.42),Y+.004,zz),(x(1.02),Y+.0075,zz+.022),m=I.black,r=.001); K.grid(np.stack([np.c_[np.linspace(x(.41),x(1.03),12),np.full(12,Y+yy),np.full(12,zz+q)] for q,yy in((.040,.004),(.034,.020),(.012,.026),(.006,.022))],0),m=I.green,flip=s<0,c=.8)     # slots for the air
        K.pop()
    c=.045; K.between((-.034,Y+.018,z0+.02),(.034,Y+.028,z1-.02),m=I.green,r=.002); K.many([(0,Y+.028,z) for z in np.arange(z0+.12,z1-.05,.21)],[(0,1,0)],rivet(.0125,.0075,12),m=I.green)            # the bar over the gap
    t=np.linspace(0,1,40); y=Y+.066; e=np.array([(-.10,y,1.95),(.10,y+.004,1.99),(.105,y+.02,1.90),(-.02,y+.030,1.80),(-.115,y+.018,1.90),(-.095,y,2.05),(.085,y+.012,2.10),(.115,y+.02,2.02)]); from skin import spl
    chain(K,spl(e,60),I.iron,.0085,.040,.030); chain(K,spl([(.115,y+.02,2.02),(.135,y+.022,1.78),(.13,y+.018,1.50),(.137,y+.012,1.34)],30),I.rust,.0085,.040,.030)                                             # its end hangs down
    K.push(rot((0,1,0),9),(-.02,y+.040,1.705)); K.plate(rr(.068,.060,.012,c=(0,0)),.026,(0,-.013,0),*FR,m=I.brass,r=.004); K.tube(np.array([(-.021,0,.028),(-.021,0,.060),(-.015,0,.076),(0,0,.082),(.015,0,.076),(.021,0,.060),(.021,0,.028)]),.0052,12,I.head); K.lathe((0,.013,-.006),(0,1,0),[(0,.010),(.0012,.010),(.0012,.003),(.0004,.003),(.0004,0)],18,I.black); K.pop()
    words(K,'NO ENTRY',.105,(-.86,Y+.0125,2.31),I.white,sx=.92,space=1.06,off=.0065)
def buffer(K):
    """a buffer stop as the railway builds it from its own old rails: two bent rails bolted to the track, struts behind, a beam of oak before them"""
    H=.94; X=.532; g=K.g
    for s in(-1,1):
        t=np.linspace(0,1,10); arc=[(s*X,-1.42+.0,-.003)]; P=np.array([(s*X,-1.55,.002),(s*X,-.30,.004)]+[(s*X,-.30+.30*math.sin(q),.004+.30*(1-math.cos(q))) for q in np.linspace(0,np.pi/2,9)[1:]]+[(s*X,0,H+.26)]); railbar(K,P,I.rust,up=np.array([(0,0,1.)]*2+[(0,-math.sin(q),math.cos(q)) for q in np.linspace(0,np.pi/2,9)[1:]]+[(0,-1.,0)]))          # bent upwards, its head looks to the wall
        a,b=np.array([s*X,-1.47,.145]),np.array([s*X,-.135,H+.08]); d=unit(b-a); railbar(K,[a,b],I.rust,up=np.cross(d,(1.,0,0))*-1 if np.cross(d,(1.,0,0))[2]<0 else np.cross(d,(1.,0,0)),s=.92)                # the strut
        for y in(-1.36,-.98,-.52):                                                    # clamps that hold it on the rail of the track
            for q in(-1,1): K.box((s*X+q*.071,y,.022),(.060,.105,.075),r=.006,m=I.iron); K.many([(s*X+q*.101,y,.022)],[(q,0,0)],bolt(.018,.014,thread=.016),m=I.rust)
        K.box((s*X,-.150,H+.02),(.112,.012,.20),r=.002,m=I.iron); K.box((s*X,-1.42,.150),(.13,.24,.014),r=.003,m=I.rust); K.many([(s*X+q*.045,-1.42+w,.157) for q in(-1,1) for w in(-.08,.08)],[(0,0,1)],bolt(.017,.013,thread=.012),m=I.rust)
        # the pads of the beam: iron plate, old rubber
        K.lathe((s*.62*0+s*X,.263,H),(0,1,0),[(0,.150),(.014,.150),(.014,.062),(.014,.0)],48,I.iron,.004); K.lathe((s*X,.277,H),(0,1,0),[(0,.118),(.052,.126),(.074,.110),(.074,0)],48,I.rubber,.012,c=[.3,.6,.9,.8])
        for q in(-1,1):
            for z in(-.085,.085): K.many([(s*X+q*.045,-.030-.0,H+z)],[(0,-1,0)],bolt(.018,.014,thread=.022),m=I.rust)
            K.many([(s*X+q*.115,.277,H)],[(0,1,0)],bolt(.016,.012),m=I.rust)
    bl=2.36; K.box((0,.140,H),(bl,.245,.265),r=.016,m=I.beam,a=.35,ins=.02,seg=2,g=0)
    for x in(-1.13,1.13): K.sweep(fil(rr(.050,.006),.001,2),[(x,.140+.128*a,H+.138*b) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))],(1,0,0),m=I.iron,close=True)               # bands against splitting
    for i,(u,w) in enumerate(((-.96,.006),(.88,.004),(1.05,.005))): K.add([(u,.2636,H-.12),(u+w,.2636,H-.12),(u+w*1.6,.2636,H+.02),(u+w*.2,.2636,H+.128),(u-w*.6,.2636,H+.03)],[[4,3,2,1],[4,1,0,0]],(0,1,0),None,I.black,0,.1)
    # the board on top: red and white
    BZ=H+.268; bw_=2.10; bh=.235
    for s in(-1,1): K.bar(fil(rr(.045,.008),.001,2),(s*.72,.055,H+.10),(s*.72,.055,BZ+.09),up=(0,1,0),m=I.iron); K.many([(s*.72,.0800,H+.19),(s*.72,.0800,BZ+.055)],[(0,1,0)],bolt(.012,.008),m=I.rust)
    n=7; e=np.linspace(-bw_/2,bw_/2,n+1); sl=.060; K.plate(rr(bw_,bh,.004),.022,(0,.060,BZ),*FR,m=I.board,r=.003,g=0)
    for i in range(n):
        a,b=e[i],e[i+1]; q=np.array([(a+(sl if i else 0),-bh/2+.002),(b+(sl if i<n-1 else 0),-bh/2+.002),(b-(sl if i<n-1 else 0),bh/2-.002),(a-(sl if i else 0),bh/2-.002)]); q[:,0]=np.clip(q[:,0],-bw_/2+.002,bw_/2-.002); v,f=fill(q,h=.016); d=np.minimum(bh/2-np.abs(v[:,1]),bw_/2-np.abs(v[:,0])); u=vn(np.c_[v[:,0]*.35,v[:,1]*4,v[:,0]*0+i],.09,3,3); c=.5+.42*np.clip(1-d/.02,0,1)+.35*np.clip(u-.25,0,1); K.add(np.c_[-v[:,0],np.full(len(v),.0826),v[:,1]+BZ],f,(0,1,0),v,I.red if i%2==0 else I.white,.4,c)
    K.many([(x,.0826,BZ) for x in(-.95,.95,-.35,.35)],[(0,1,0)],bolt(.010,.006),m=I.rust)
    # the foot of the lamp
    K.box((0,.075,BZ+bh/2+.004),(.14,.12,.008),r=.002,m=I.iron); K.cyl((0,.075,BZ+bh/2),(0,.075,BZ+bh/2+.055),.018,18,m=I.black)
    # the ballast is heaped up between the rails: a few old wedges of wood and a hem shoe
    for s in(-1,1): K.push(rot((0,0,1),s*7),(s*.27,-.75+.2*s,-.10)); K.add(*(lambda v,f:(v,f))(np.array([(-.05,-.16,0),(.05,-.16,0),(.05,.16,0),(-.05,.16,0),(-.05,-.16,.11),(.05,-.16,.11),(.05,.16,.012),(-.05,.16,.012)]),[[0,3,2,1],[4,5,6,7],[0,1,5,4],[2,3,7,6],[1,2,6,5],[0,4,7,3]]),m=I.beam,c=.45); K.pop()
LZ=.94+.268+.1175+.055                                                                # where the lamp stands on the board
def lamp_red(K):
    """an old tail lamp: black sheet iron, red lens to the train"""
    K.SCREW=I.rust; K.lathe((0,.075,LZ),(0,0,1),[(0,0),(0,.082),(.012,.084),(.018,.076),(.165,.076),(.170,.084),(.180,.084),(.205,.060),(.215,.048),(.245,.048),(.250,.062),(.258,.060),(.268,0)],40,I.black,.003); K.lathe((0,.147,LZ+.092),(0,1,0),[(-.012,.066),(.010,.066),(.014,.063),(.014,.058)],40,I.brass,.002)
    K.tube([(-.055,.075,LZ+.25),(-.060,.075,LZ+.300),(-.035,.075,LZ+.335),(.035,.075,LZ+.335),(.060,.075,LZ+.300),(.055,.075,LZ+.25)],.0045,10,I.iron); K.tube([(.05,.02,LZ+.02),(.06,-.05,LZ-.02),(.08,-.09,LZ-.12),(.14,-.10,LZ-.26),(.30,-.11,LZ-.42),(.48,-.13,LZ-.70),(.42,-.55,LZ-1.25),(.40,-1.6,LZ-1.47)],.0055,8,I.rubber)
def lamp_red_glow(K): K.lathe((0,.147,LZ+.092),(0,1,0),[(.002,.058),(.012,.050),(.019,.032),(.022,0)],40,I.glow_red,0)
WL=(-2.02,3.10)                                                                       # the lamp on the wall
def lamp_wall(K):
    """enamelled shade on a bent pipe, a yellowed glass in a wire cage"""
    x,z=WL; K.lathe((x,-.004,z),(0,1,0),[(0,.062),(.010,.062),(.018,.050),(.026,.020),(.030,0)],32,I.iron,.003); K.many([(x+.044*math.cos(a),.010,z+.044*math.sin(a)) for a in(.5,2.6,4.7)],[(0,1,0)],bolt(.010,.007),m=I.rust)
    P=[(x,.0,z),(x,.10,z+.02),(x,.22,z+.10),(x,.32,z+.11),(x,.38,z+.05),(x,.385,z-.02)]; from skin import spl; K.tube(spl(P,26),.0125,14,I.iron); c=(x,.385,z-.02); K.lathe(c,(0,0,-1),[(-.004,.030),(.045,.034),(.055,.050),(.085,.100),(.112,.176),(.118,.178),(.114,.170),(.088,.094),(.060,.040),(.060,0)],48,I.grey,.002,c=[.5,.5,.6,.6,.9,1.,.7,.5,.4])
    K.lathe(c,(0,0,-1),[(.060,0),(.060,.036),(.100,.036),(.100,0)],28,I.black,.003); K.lathe(c,(0,0,-1),[(.092,.048),(.108,.048),(.108,.040)],32,I.iron,.002)
    for a in np.arange(4)*np.pi/2+.4: K.tube([(x+r*math.cos(a),.385+r*math.sin(a),z-.02-d) for d,r in((.10,.047),(.15,.060),(.20,.058),(.235,.038),(.248,.0))],.0021,8,I.iron)
    for d,r in((.15,.060),(.20,.058)): t=np.linspace(0,2*np.pi,40,endpoint=False); K.tube(np.c_[x+r*np.cos(t),.385+r*np.sin(t),np.full(40,z-.02-d)],.0019,8,I.iron,close=True)
    q=[(x,.0135,z-.06),(x,.0135,z-.9),(x-.02,.0135,z-1.32),(x-.38,.0135,z-1.36),(x-.50,.0135,z-1.36)]; K.tube(TK.bend(q,.06),.0085,12,I.iron)                    # its cable goes down in a pipe to the others
    for zz in(z-.30,z-.75,z-1.15): K.between((x-.024,-.002,zz-.009),(x+.024,.0235,zz+.009),m=I.iron,r=.002)
def lamp_wall_glow(K): x,z=WL; K.lathe((x,.385,z-.02),(0,0,-1),[(.100,.030),(.120,.044),(.155,.050),(.195,.047),(.222,.030),(.232,0)],36,I.glow_lamp,.004)
def end_board(K):
    """END OF LINE, enamel on iron, one corner has been hit by a stone"""
    K.SCREW=I.rust; w,h=1.62,.36; z=4.32; S=[(s*(w/2-.045),t*(h/2-.045)) for s in(-1,1) for t in(-1,1)]; board(K,rr(w,h),(0,.020,z),I.enam,I.black,th=.0018,screws=S,h=.012,dome=.002,edge=.009,chips=[(.735,-.150,.026),(.71,-.165,.014),(-.42,.172,.013),(-.795,.02,.012),(.18,-.176,.010)],cr=.012)
    F=.0016
    def dom(u,v): return .002*(1-(u/(w/2))**2)*(1-(v/(h/2))**2)
    from skin import text2d; v,f,b=text2d('END OF LINE',.165,space=1.10); v=v-[b/2,.0825]; q=v*[1.30/b if b>1.30 else 1.,1.]
    K.add(np.c_[-q[:,0],.020+.0018+.0009+dom(q[:,0],q[:,1]),z+q[:,1]],f,(0,1,0),q,I.black,0.,.5)
    o=np.concatenate([[a+(b-a)*t for t in np.linspace(0,1,24,endpoint=False)] for a,b in zip(rr(w-.045,h-.045),np.roll(rr(w-.045,h-.045),-1,0))]); i_=o*[(w-.066)/(w-.045),(h-.066)/(h-.045)]; k=len(o); a=np.arange(k); b=(a+1)%k; V=np.concatenate([o,i_]); K.add(np.c_[-V[:,0],.0223+dom(V[:,0],V[:,1]),z+V[:,1]],np.stack([a,b,k+b,k+a],1),(0,1,0),V,I.black,0.,.5)
    for s in(-1,1): K.between((s*.62-.02,-.004,z-.15),(s*.62+.02,.018,z+.15),m=I.iron,r=.002)
def phone(K):
    """the line telephone in the niche: a box of cast iron with its door, bell and handset. Zero: middle of its back at the wall; it looks along +y"""
    K.SCREW=I.rust; K.plate(rr(.30,.42,.020),.012,(0,0,0),*FR,m=I.wood,r=.004,g=1); K.box((0,.070,-.01),(.23,.118,.33),r=.010,m=I.black,seg=3,ins=.01); K.plate(rr(.216,.316,.012),.010,(0,.128,-.01),*FR,m=I.black,r=.004); K.box((.118,.128,.07),(.020,.016,.045),r=.003,m=I.iron); K.box((.118,.128,-.09),(.020,.016,.045),r=.003,m=I.iron)
    board(K,rr(.150,.060),(0,.1385,.085),I.enam,I.black,th=.0012,screws=[(-.064,0),(.064,0)],h=.006,edge=.004,cr=.006); words(K,'LINE PHONE',.0165,(0,.1398,.085),I.black,w=.105)
    for s in(-1,1): K.lathe((s*.052,.062,.170),(0,0,1),[(0,.0),(.0,.010),(.012,.010),(.012,.040),(.020,.038),(.032,.026),(.038,.008),(.040,0)],32,I.brass,.002)
    K.cyl((0,.062,.166),(0,.062,.196),.006,12,m=I.iron); K.lathe((.121,.062,-.03),(1,0,0),[(0,.018),(.010,.018),(.010,.008),(.026,.008),(.026,0)],20,I.iron,.002); K.tube([(.145,.062,-.03),(.149,.062,-.045),(.149,.062,-.078)],.0048,10,I.iron); K.cyl((.146,.062,-.078),(.182,.062,-.078),.0085,16,m=I.board)
    K.tube([(-.118,.062,.055),(-.150,.062,.050),(-.166,.078,.052),(-.166,.095,.066)],.0050,10,I.brass); K.tube([(-.150,.062,.050),(-.166,.046,.052),(-.166,.030,.066)],.0050,10,I.brass)
    K.push(rot((1,0,0),4),(-.166,.062,.055)); K.tube([(0,0,-.17),(0,.002,-.06),(0,.002,.02),(0,0,.045)],[.0125,.0155,.0155,.013],20,I.black); K.lathe((0,-.004,.036),(0,-.35,1),[(0,.013),(.012,.030),(.030,.031),(.034,.024),(.030,0)],28,I.black,.003); K.lathe((0,-.006,-.160),(0,-.85,-.5),[(0,.012),(.020,.018),(.042,.030),(.047,.029),(.040,0)],28,I.black,.003); K.pop()
    from skin import spl; K.tube(spl([(-.166,.060,-.115),(-.175,.075,-.21),(-.13,.085,-.31),(-.06,.075,-.30),(-.03,.066,-.20),(-.03,.066,-.172)],40),.0042,10,I.rubber); K.tube([(.0,.03,-.17),(.0,.022,-.32),(.0,.018,-.95)],.009,12,I.iron)
def sleepers(K):
    """a pile of worn sleepers, some short rails and a crate for screws, left behind before the wall. Along y; zero: middle of its foot"""
    g=np.random.default_rng(9); z=.075; n=0
    for q in range(3): K.box((0,-.75+.75*q,.045),(.52,.10,.09),r=.006,m=I.post,a=g.random(),g=0,ins=.01)
    z=.09
    for lay in range(4):
        for j in range(2 if lay<3 else 1):
            w,h=g.uniform(.215,.24),g.uniform(.14,.155); L=g.uniform(1.86,2.05); c=np.array([(j-.5)*.255+g.normal(0,.010) if lay<3 else -.05,g.normal(0,.05),z+.0775]); R=rot((0,0,1),g.normal(0,1.6 if lay<3 else 4.))@rot((0,1,0),g.normal(0,.5)); K.box(c,(w,L,h),R,r=.012,m=I.beam,a=g.uniform(.15,.85),ins=.014,seg=2,g=1)
            for s in(-1,1): p=c+R@np.array([0,s*.53,h/2]); K.box(p+R@np.array([0,0,.001]),(.17,.30,.004),R,r=.001,m=I.rust); [K.lathe(p+R@np.array([u*.05,t*.09,0]),R[:,2],[(-.01,.013),(.0032,.013),(.0032,.007),(-.02,.006),(-.02,0)],14,I.black,.001) for u,t in((-1,-1),(1,1))]       # where the plates of the rail were
        z+=.156
    railbar(K,[(.40,-.82,0),(.40,.95,0)],I.rust); K.push(rot((0,0,1),1.5)@rot((0,1,0),180),(.395,0,.269)); railbar(K,[(0,-.60,0),(0,.62,0)],I.rust); K.pop()
    c=np.array([.03,1.36,0]); W,L,Hh=.36,.50,.26                                      # the crate
    for s in(-1,1): [K.box(c+[s*(W/2-.009),0,.045+.082*k],(.018,L,.076),r=.002,m=I.plank,g=1) for k in range(3)]; [K.box(c+[0,s*(L/2-.009),.045+.082*k],(W-.04,.018,.076),r=.002,m=I.plank,g=0) for k in range(3)]
    K.box(c+[0,0,.02],(W-.02,L-.02,.016),r=.002,m=I.plank)
    for i in range(46): q=c+np.r_[g.uniform(-.13,.13),g.uniform(-.19,.19),.045+.055*g.random()+.02]; d=unit(np.r_[g.normal(0,1,2),g.normal(0,.28)]); K.cyl(q-d*.055,q+d*.045,.0095,10,m=I.rust); K.lathe(q+d*.045,d,[(0,.019),(.008,.019),(.013,.010),(.024,.010),(.024,0)],8,I.rust,.001)
def rail_end(K):
    """the railing of the bridge ends properly: the hand rail bends down into the ground, the two lower rails are welded to it. Zero: end of the old rails, height of the top of the track; it goes on along +y"""
    G=I.galv; r=.0242; t=np.linspace(0,np.pi/2,14); P=[(0,-.10,.390),(0,.20,.390)]+[(0,.20+.16*math.sin(q),.390-.16+.16*math.cos(q)) for q in t[1:]]+[(0,.36,z) for z in np.linspace(.15,-1.15,8)]; K.tube(P,r,28,G,ends='flat')
    for z in(.030,-.320): K.tube([(0,-.10,z),(0,.338,z)],.0172,24,G,ends='flat'); K.lathe((0,.325,z),(0,1,0),[(0,.017),(.006,.0215),(.014,.0245),(.016,.022)],24,G,.002,c=[.3,.3]); K.lathe((0,-.11,z),(0,1,0),[(0,.0175),(0,.0225),(.075,.0225),(.075,.0175)],24,G,.002); K.many([(0,-.075,z+.0225),(0,-.055+.0,z+.0225)][:1],[(0,0,1)],bolt(.007,.006),m=I.iron)
    K.lathe((0,-.11,.390),(0,1,0),[(0,.0245),(0,.030),(.085,.030),(.085,.0245)],28,G,.002); K.many([(0,-.07,.420)],[(0,0,1)],bolt(.008,.007),m=I.iron)
    stone(K,rr(.34,.36,c=(0,.36)),-1.10,-.765,I.conc,seed=4,wear=.012,r=.03,edge=.03,top='dome',hs=.028,moss=.75,rust=[(0,.36,-.735,.05,.16,.9)],rough=.005)
