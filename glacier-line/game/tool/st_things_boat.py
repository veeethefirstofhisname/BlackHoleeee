"""the motor of the old boat. In the axes of the boat (x right, y to the bow, z up), so that it is put on motor_boat at 0,0,0: the board at the back stands from y=-2.418 to -2.382, its edge at z=.64"""
from st_things_shape import *
from st_things_rail import print_
CY=-2.500; CZ=.70                                                                        # the middle of the crank shaft, and where the engine stands on its leg
def loft(K,L,m,a=None,c=.5,cap0=False,cap1=False,flip=False,tc=None):
    """a skin over closed lines with the same number of points"""
    X=np.asarray(L,float); r,n=X.shape[:2]; X2=np.concatenate([X,X[:,:1]],1); per=np.linalg.norm(np.diff(X2,axis=1),axis=2); u=np.c_[np.zeros(r),np.cumsum(per,1)]; mid=u[r//2]; v=np.r_[0,np.cumsum(np.linalg.norm(np.diff(X.mean(1),axis=0),axis=1)+np.abs(np.diff(X.std(1).sum(1)))*.6)]; uv=np.stack([np.tile(mid,(r,1)),np.repeat(v[:,None],n+1,1)],-1)
    dU=np.roll(X,-1,1)-np.roll(X,1,1); dV=np.gradient(X,axis=0); N=unit(np.cross(dU,dV)); N=-N if flip else N; N2=np.concatenate([N,N[:,:1]],1); K.grid(X2,uv,m,.5 if a is None else a,c if np.ndim(c)==0 else np.repeat(np.asarray(c)[:,None],n+1,1),n=N2.reshape(-1,3),flip=flip)
    for on,i in((cap0,0),(cap1,-1)):
        if on:
            P=X[i]; q=P.mean(0); k=len(P); nn=unit(np.cross(dU[i],dV[i]).mean(0)*0+(q-X[1 if i==0 else -2].mean(0))); f=np.array([[j,(j+1)%k,k,k] for j in range(k)]); g=np.cross(P[1]-P[0],q-P[0]); f=f[:,[1,0,2,3]] if g@nn<0 else f; K.add(np.r_[P,[q]],f,nn,None,m,.5 if a is None else a)
def egg(w,l0,l1,z,cy=CY,n=48,p=2.6):
    """a line round the engine: w half width, l0 back and l1 front half length"""
    t=np.arange(n)*2*np.pi/n; c,s=np.cos(t),np.sin(t); f=lambda q:np.sign(q)*np.abs(q)**(2/p); return np.stack([w*f(c),cy+np.where(s>0,l1,l0)*f(s),np.full(n,z) if np.isscalar(z) else z],1)
def motor(K):
    """leg, clamp, tiller and the engine under the cover"""
    # clamp over the board of the boat
    for s in(-1,1):
        x=s*.070; K.plate([(-2.448,.42),(-2.424,.42),(-2.424,.655),(-2.376,.655),(-2.376,.50),(-2.350,.50),(-2.336,.53),(-2.336,.668),(-2.350,.686),(-2.448,.686)],.018,(x-.009,0,0),(0,1,0),(0,0,1),cr=.006,m=I.cast); p=(x,-2.336,.565); K.cyl((x,-2.378,.545),(x,-2.262,.545),.0078,16,m=I.steel); K.lathe((x,-2.380,.545),(0,-1,0),[(-.006,.0),(-.006,.018),(.0,.020),(.002,.020),(.002,0)],24,I.steel,.001); K.cyl((x,-2.352,.545),(x,-2.326,.545),.0135,20,m=I.cast)
        for q in(-1,1): K.box((x+q*.017,-2.262,.545),(.026,.0055,.015),m=I.chrome,r=.0025,R=rot((0,1,0),35*s))
        K.lathe((x,-2.262,.545),(0,1,0),[(0,.0105),(.006,.010),(.009,.006),(.009,0)],18,I.chrome,.001)
    K.box((0,-2.437,.62),(.160,.020,.075),m=I.cast,r=.006,seg=2); K.box((0,-2.437,.45),(.160,.018,.045),m=I.cast,r=.005,seg=2); K.cyl((-.098,-2.440,.665),(.098,-2.440,.665),.011,20,m=I.steel); [K.lathe((s*.098,-2.440,.665),(s,0,0),[(0,.017),(.009,.017),(.011,.014),(.011,0)],6,I.steel,.001) for s in(-1,1)]
    # swivel, leg, plate against spray, gear case, fin, screw
    K.lathe((0,-2.470,.36),(0,0,1),[(0,.0),(0,.026),(.05,.030),(.27,.030),(.30,.034),(.325,.034),(.325,0)],32,I.cast,.003); K.box((0,-2.452,.55),(.06,.035,.20),m=I.cast,r=.008,seg=2)
    foil=lambda w,l,z,cy,n=36:(lambda t:np.stack([w*np.sin(t)*(1+.35*np.cos(t)),cy+l*np.cos(t),np.full(n,z)],1))(np.arange(n)*2*np.pi/n)
    lg=[(.052,.085,.70,-2.512),(.050,.083,.66,-2.512),(.034,.066,.60,-2.515),(.028,.060,.30,-2.520),(.026,.060,.02,-2.525),(.027,.066,-.06,-2.530),(.030,.090,-.10,-2.540)]; loft(K,[foil(w,l,z,cy)[::-1] for w,l,z,cy in lg],I.cast,flip=True)
    pl=[(.056*math.sin(t),-2.598+.112*math.cos(t)) for t in np.linspace(0,2*np.pi,41)[:-1]]; pl=pl if area(np.array(pl))>0 else pl[::-1]; K.plate(pl,.006,(0,0,-.105),m=I.cast,r=.002); K.plate([(x*.82,(y+2.598)*.70-2.540) for x,y in pl],.004,(0,0,.030),m=I.cast,r=.0015)
    loft(K,[foil(w,l,z,cy)[::-1] for w,l,z,cy in((.028,.088,-.095,-2.545),(.024,.070,-.150,-2.545),(.026,.075,-.190,-2.545))],I.cast,flip=True); K.lathe((0,-2.420,-.220),(0,-1,0),[(0,0),(.006,.013),(.022,.024),(.055,.034),(.110,.037),(.165,.034),(.200,.030),(.204,.028),(.204,0)],36,I.cast,.004); K.plate([(-2.56,-.250),(-2.500,-.345),(-2.585,-.360),(-2.612,-.250)],.007,(-.0035,0,0),(0,1,0),(0,0,1),cr=.010,m=I.cast,r=.003)
    hub=-2.655; K.lathe((0,-2.622,-.220),(0,-1,0),[(0,0),(0,.026),(.062,.024),(.070,.018),(.084,.008),(.086,0)],28,I.alu,.004)
    for k in range(3):
        U,V=np.meshgrid(np.linspace(0,1,14),np.linspace(-1,1,11)); r=.020+U*.082; ch=.041*np.sin(np.pi*(.16+.76*U))**.7; pit=np.arctan2(.17/(2*np.pi),r); an=V*ch*np.cos(pit)/np.maximum(r,.030)*.52+.25*U; yy=hub+V*ch*np.sin(pit)*.52; th=.0022*(1-V**2)*(1-.6*U)+.0004
        for sg in(1,-1): R=rot((0,1,0),120*k); P=np.stack([r*np.cos(an),yy+sg*th,r*np.sin(an)],-1)@R.T+[0,0,-.220]; K.grid(P,None,I.alu,flip=sg>0,c=np.where((np.abs(V)>.9)|(U>.95),.85,.5))
    # pan under the engine
    loft(K,[egg(w,a,b,z) for w,a,b,z in((.050,.080,.080,.655),(.105,.140,.130,.675),(.140,.182,.166,.700),(.150,.196,.180,.722),(.150,.196,.180,.734),(.144,.190,.174,.7345))],I.cast,cap0=True); K.add(egg(.144,.190,.174,.7345),ears(egg(.144,.190,.174,.7345)[:,:2]),(0,0,1),None,I.cast,.4,.3); K.tube(egg(.1465,.1925,.1765,.7365),.0032,8,I.rubber,close=True)
    # engine: block, cylinder with fins lying backwards, carburettor, fly wheel with its rope drum, tank, plug
    K.lathe((0,CY+.02,.735),(0,0,1),[(0,.060),(.10,.060),(.105,.052),(.105,0)],36,I.cast,.004); K.box((0,CY-.055,.785),(.085,.10,.075),m=I.cast,r=.008,seg=2); [K.box((0,CY-.085-.0085*i,.785),(.112,.0030,.098),m=I.cast,r=.0010) for i in range(9)]; K.box((0,CY-.165,.785),(.10,.016,.088),m=I.alu,r=.004,seg=2); bolts(K,[(a*.036,CY-.173,.785+b*.032) for a in(-1,1) for b in(-1,1)],(0,-1,0),.0068,.006)
    K.cyl((.020,CY-.172,.800),(.020,CY-.190,.800),.0075,6,m=I.steel); K.cyl((.020,CY-.180,.800),(.020,CY-.186,.800),.0065,16,m=I.enamel); K.tube(bend([(.020,CY-.186,.800),(.045,CY-.183,.815),(.095,CY-.120,.830),(.098,CY-.02,.845),(.070,CY+.03,.850)],.03,6),.0034,10,I.rubber)
    K.box((.085,CY+.035,.785),(.045,.060,.055),m=I.alu,r=.006,seg=2); K.cyl((.085,CY+.035,.728),(.085,CY+.035,.760),.020,24,m=I.brass); K.lathe((.107,CY+.035,.790),(1,0,0),[(0,.020),(.016,.020),(.018,.017),(.004,.016),(.004,0)],24,I.alu,.001); K.tube(bend([(.085,CY+.035,.735),(.105,CY+.085,.738),(.040,CY+.125,.742),(-.075,CY+.105,.760)],.02,6),.0035,10,I.rubber)
    K.lathe((0,CY+.02,.842),(0,0,1),[(0,.0),(0,.088),(.004,.094),(.026,.094),(.030,.090),(.030,.050),(.034,.046),(.034,.0)],56,I.alu,.0015); [K.box((math.cos(a)*.070,CY+.02+math.sin(a)*.070,.876),(.003,.030,.012),R=rot((0,0,1),math.degrees(a)-60),m=I.alu,r=.0008) for a in np.arange(14)*2*np.pi/14]; K.lathe((0,CY+.02,.874),(0,0,1),[(0,.044),(.004,.050),(.006,.050),(.010,.040),(.020,.040),(.024,.050),(.026,.050),(.028,.046),(.028,0)],48,I.steel,.001); K.tube(np.stack([.0405*np.cos(t:=np.linspace(0,2*np.pi*3.6,110)),CY+.02+.0405*np.sin(t),.8875+.0022*np.linspace(0,3.6,110)-.0010],1),.0022,6,I.strap); bolts(K,[(0,CY+.02,.902)],(0,0,1),.014,.010)
    loft(K,[[(x*(1-e/.05),CY-.075+(y)*(1-e/.05),z) for x,y in fil([(-.105,-.055),(.105,-.055),(.105,.045),(-.105,.045)],.022,4)[0]] for z,e in((.838,.006),(.843,.0),(.905,.0),(.912,.004),(.914,.010))],I.red,cap0=True,cap1=True); K.lathe((-.055,CY-.082,.913),(0,0,1),[(0,.017),(.010,.017),(.012,.015),(.012,0)],24,I.lacq,.001)
    # steering bar with its rubber grip, comes forward into the boat
    K.sweep(fil([(-.013,-.011),(.013,-.011),(.013,.011),(-.013,.011)],.005,3),bend([(-.03,CY+.115,.700),(-.045,CY+.220,.712),(-.060,CY+.560,.775)],.06,6),(0,0,1),m=I.cast,cap=.003); K.tube([(-.060,CY+.555,.774),(-.0635,CY+.650,.790)],.0150,20,I.rubber); [K.lathe(np.array((-.060,CY+.560,.7750))+unit(np.array((-.0035,.095,.016)))*q,unit(np.array((-.0035,.095,.016))),[(0,.0148),(.0012,.0168),(.0036,.0168),(.0048,.0148)],20,I.rubber) for q in np.arange(.006,.090,.0085)]
    K.cyl((.075,CY+.160,.700),(.075,CY+.196,.700),.0045,12,m=I.steel); K.lathe((.075,CY+.196,.700),(0,1,0),[(0,.012),(.007,.012),(.009,.009),(.009,0)],20,I.red,.0015)
def cover(K):
    """the painted cover: a shell of 1974 with a white line and a grille; in front the hole where the cord comes out"""
    L=[(.1535,.200,.184,.7365,0),(.1550,.2015,.1855,.744,0),(.1560,.203,.187,.80,0),(.1550,.202,.185,.872,0),(.1505,.197,.180,.920,.003),(.139,.184,.167,.958,.010),(.115,.158,.142,.982,.016),(.075,.110,.098,.996,.020),(.030,.045,.040,1.001,.022)]
    P=[egg(w,a,b,z) for w,a,b,z,_ in L]
    for q,l in zip(P,L): q[:,2]+=l[4]*np.clip((q[:,1]-CY)/.18,-1,1)
    from scipy.interpolate import CubicSpline; k=np.r_[0,np.cumsum([np.linalg.norm(b-a,axis=1).mean() for a,b in zip(P[:-1],P[1:])])]; f=CubicSpline(k,np.array(P)); s=np.unique(np.r_[0,.004,np.linspace(.012,k[-1],26)]); X=f(s); loft(K,X,I.blue,a=.5,c=np.r_[.95,.8,np.full(len(s)-2,.5)],cap1=True); loft(K,X[:12]*[.985,1,1]+[0,CY*0,0],I.black,a=.5,flip=True)
    # white line all round, name on both sides, louvres at the back
    line_=lambda z0,z1,m,o:loft(K,np.array([(lambda e:e+unit((e-[0,CY,0])*[1,1,0])*o)(f(np.interp(z,X[:,:,2].mean(1),s))) for z in np.linspace(z0,z1,3)]),m,a=.5); line_(.768,.780,I.enamel,.0007); line_(.784,.787,I.red,.0007)
    for sg in(-1,1): U,V=np.meshgrid(np.linspace(-1,1,9),np.linspace(-1,1,4)); y=CY-.010+U*.070*sg; z=.845+V*.025; e=f(np.interp(.845,X[:,:,2].mean(1),s)); xs=np.interp(np.abs(y-CY),np.sort(np.abs(e[(e[:,0]>0)&(e[:,1]<=CY),1]-CY)),np.sort(e[(e[:,0]>0)&(e[:,1]<=CY),0])[::-1]); _,q,_=pic.R['motor']; K.grid(np.stack([sg*(np.maximum(xs,.10)+.0012-.0014*np.maximum(V,0)),y,z],-1),np.stack([q[0]+(U+1)/2*(q[2]-q[0]),q[1]+(V+1)/2*(q[3]-q[1])],-1),I.docs,.5,.5)
    for i in range(6): z=.805+.0145*i; K.box((0,CY-.2025+.0006*i,z),(.105,.008,.0085),R=rot((1,0,0),24),m=I.black,r=.0015)
    yf=CY+.186; K.lathe((0,yf-.004,.800),(0,1,-.02),[(0,.0),(0,.0215),(.006,.0225),(.010,.0195),(.010,.0085),(.004,.0060),(.004,.0)],32,I.black,.0012)
    for a in(-1,1): K.box((a*.157,CY,.752),(.008,.050,.030),m=I.chrome,r=.003,seg=2); K.box((a*.1625,CY,.742),(.004,.030,.014),m=I.chrome,r=.0015)
def pull(K):
    """the grip of the cord. Zero point: the hole in the cover; the cord goes back into it"""
    K.tube([(0,-.300,.004),(0,-.020,0),(0,.016,.0)],.0024,8,I.strap); w=.052; Q=[(x,.027+.004*math.cos(x/w*1.4),0) for x in np.linspace(-w,w,15)]; K.sweep(fil([(-.0095,-.0085),(.0095,-.0085),(.0095,.0085),(-.0095,.0085)],.006,4),Q,(0,0,1),m=I.lacq,size=1+.18*np.cos(np.linspace(-1.5,1.5,15)),cap=.005); K.lathe((0,.012,0),(0,1,0),[(0,.0045),(.004,.0085),(.010,.0095),(.012,0)],20,I.lacq,.001)
